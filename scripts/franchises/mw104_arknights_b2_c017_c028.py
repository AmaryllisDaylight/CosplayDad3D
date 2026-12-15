#!/usr/bin/env python3
"""
MW_104 Arknights & Arknights: Endfield Cosplay Accessories Engine — Batch 2 (`C017`–`C028`)
==========================================================================================
Wave 4 Worker 4H — 100% Zero-Tripo, Watertight 2-Manifold Procedural CAD Suite
for `@CosplayDad3D` (`MW_104_Arknights_Endfield_Accessories`).

12 Canonical Arknights & Arknights: Endfield Operators:
  C017 Skadi the Corrupting Heart (Abyssal Hunters / Aegir)
  C018 Surtr (Rhodes Island - Sarkaz)
  C019 Kal'tsit (Rhodes Island Medical Director)
  C020 Ch'en (Lungmen Guard Department)
  C021 Mostima (Laterano / Penguin Logistics - Floating Sankta Halo)
  C022 Thorns (Iberia - Rhodes Island)
  C023 Nearl the Radiant Knight (Kazimierz)
  C024 Specter the Unchained (Abyssal Hunters)
  C025 Phantom (Crimson Troupe - Mannequin-Fitted Half-Face Opera Mask)
  C026 Mudrock (Sarkaz - Heavy Armor Hardware)
  C027 Eyjafjalla (Leithanien Volcanologist)
  C028 Chen Qianyu & Angelina (Arknights: Endfield)
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

import build123d as bd
import manifold3d as mf
import numpy as np
from PIL import Image, ImageDraw
from scipy.interpolate import CubicSpline
from scipy.spatial import cKDTree
import trimesh

SCRIPT_DIR = Path(__file__).resolve().parent
for _p in (SCRIPT_DIR, SCRIPT_DIR.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from cosplay_halo_and_laurel_primitives import (
    build_halo_headband_mount_clip,
    build_halo_ring_element,
)
from cosplay_ref_puller import CharacterRefQuery, pull_series_references
from cosplay_series_engine import (
    audit_series_distinctness,
    build123d_to_manifold,
    get_series_root,
    rebuild_series_index,
    run_series_character_build,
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
# 1. Local Precision CAD Primitives & Sculpting Helpers (Zero Flat-Padding!)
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


def _symmetrize_x(m: mf.Manifold) -> mf.Manifold:
    """Enforce exact X=0 symmetry by grounding + keeping centered symmetric bbox."""
    bb = m.bounding_box()
    return m.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])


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


def _subdiv_poly(pts: np.ndarray, max_edge: float = 2.5) -> np.ndarray:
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


def _mirror_poly_L(pts_L: np.ndarray) -> np.ndarray:
    """Turn X <= 0 half-contour (top-to-bottom) into a closed CCW symmetric polygon."""
    arr = np.asarray(pts_L, dtype=np.float64).copy()
    arr[:, 0] = -np.abs(arr[:, 0])
    arr[np.abs(arr[:, 0]) < 1e-4, 0] = 0.0
    right = [[-p[0], p[1]] for p in arr[::-1] if abs(p[0]) > 1e-4]
    full = np.vstack([arr, np.asarray(right, dtype=np.float64)]) if right else arr
    cleaned = [full[0]]
    for p in full[1:]:
        if float(np.hypot(p[0] - cleaned[-1][0], p[1] - cleaned[-1][1])) > 1e-3:
            cleaned.append(p)
    if len(cleaned) > 2 and float(np.hypot(cleaned[0][0] - cleaned[-1][0], cleaned[0][1] - cleaned[-1][1])) < 1e-3:
        cleaned.pop()
    return _ccw(np.asarray(cleaned, dtype=np.float64))


def _bev_poly(
    pts: np.ndarray,
    z_thick: float = 5.5,
    bevel: float = 0.95,
    z_base: float = 0.0,
    bot_bevel: float = 0.28,
    peak_add: float = 0.0,
    name: str = "bev_poly",
) -> mf.Manifold:
    outer = _ccw(pts)
    b = max(0.18, min(float(bevel), 0.44 * z_thick))
    bb = max(0.0, min(float(bot_bevel), 0.45 * b))
    r_top = _offset_in(outer, b)
    c = outer.mean(axis=0)
    if bb > 0.05:
        r_bot = _offset_in(outer, bb)
        return make_prism_from_rings(
            [r_bot, outer, outer, r_top],
            [z_base, z_base + bb, z_base + z_thick - b, z_base + z_thick],
            close_bot_pt=[float(c[0]), float(c[1]), z_base],
            close_top_pt=[float(c[0]), float(c[1]), z_base + z_thick + peak_add],
            name=name,
        )
    return make_prism_from_rings(
        [outer, outer, r_top],
        [z_base, z_base + z_thick - b, z_base + z_thick],
        close_bot_pt=[float(c[0]), float(c[1]), z_base],
        close_top_pt=[float(c[0]), float(c[1]), z_base + z_thick + peak_add],
        name=name,
    )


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
    """Pre-slotted underside elastic/strap bridge adding exact +1 genus with 0 front breakthrough."""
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
    return apply_recessed_stitch_tunnel(
        m, cx=cx, cy=cy,
        bar_width=5.6 if wide else 4.0,
        bar_thick=1.25,
        tunnel_w=9.2 if wide else 6.8,
        tunnel_h=2.05,
        pocket_len=3.0,
        axis="x",
    )


def _faceted_spike(
    r0: float, r1: float, ang_deg: float, half_w: float = 4.2, z_thick: float = 5.0, z_peak: float = 7.4, z_base: float = 0.0
) -> mf.Manifold:
    L = r1 - r0
    sgn = 1.0 if L > 0 else -1.0
    rm = r0 + 0.28 * L
    poly = _ccw(np.array([
        [r0 - 1.2 * sgn, -0.62 * half_w], [rm, -half_w], [r1, -0.75],
        [r1, 0.75], [rm, half_w], [r0 - 1.2 * sgn, 0.62 * half_w],
    ], dtype=np.float64))
    top = _ccw(np.array([
        [r0 - 0.6 * sgn, -0.25 * half_w], [rm, -0.30 * half_w], [r1 - 1.2 * sgn, -0.25],
        [r1 - 1.2 * sgn, 0.25], [rm, 0.30 * half_w], [r0 - 0.6 * sgn, 0.25 * half_w],
    ], dtype=np.float64))
    cx = r0 + 0.32 * L
    m = make_prism_from_rings(
        [poly, poly, top],
        [z_base, z_base + max(1.8, 0.48 * z_thick), z_base + z_peak],
        close_bot_pt=[cx, 0.0, z_base],
        close_top_pt=[cx, 0.0, z_base + z_peak + 0.2],
        name="spike",
    )
    return m.rotate([0.0, 0.0, ang_deg])


def _bd_chamfered_plate(pts_2d: list[tuple[float, float]], z_thick: float, top_ch: float = 1.2, bot_ch: float = 0.4, name: str = "bd_plate") -> mf.Manifold:
    """Build crisp OpenCascade chamfered armor plate via build123d -> watertight manifold3d."""
    with bd.BuildPart() as bp:
        with bd.BuildSketch():
            bd.Polygon(*pts_2d, align=None)
        bd.extrude(amount=float(z_thick))
        try:
            bd.chamfer(bp.edges().filter_by(lambda e: abs(e.center().Z - z_thick) < 0.05), length=float(top_ch))
        except Exception:
            pass
        try:
            if bot_ch > 0.05:
                bd.chamfer(bp.edges().filter_by(lambda e: abs(e.center().Z) < 0.05), length=float(bot_ch))
        except Exception:
            pass
    return build123d_to_manifold(bp, tolerance=0.04, angular_tolerance=0.12, name=name)


def _ribbon_pair_from_centerline(
    pts_xy: np.ndarray, hw_arr: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Compute smooth offset Left/Right paired boundary curves from a 2D centerline + half-width array."""
    P = np.asarray(pts_xy, dtype=np.float64)
    hw = np.asarray(hw_arr, dtype=np.float64)
    N = len(P)
    L, R = np.zeros_like(P), np.zeros_like(P)
    for i in range(N):
        if i == 0:
            t = P[1] - P[0]
        elif i == N - 1:
            t = P[-1] - P[-2]
        else:
            t = P[i + 1] - P[i - 1]
        tl = max(float(np.hypot(t[0], t[1])), 1e-9)
        nx, ny = -t[1] / tl, t[0] / tl
        L[i] = [P[i, 0] + hw[i] * nx, P[i, 1] + hw[i] * ny]
        R[i] = [P[i, 0] - hw[i] * nx, P[i, 1] - hw[i] * ny]
    return L, R


# ---------------------------------------------------------------------------
# 2. Canonical Reference Queries (C017–C028) + Clean Alpha-Stripe Flattener
# ---------------------------------------------------------------------------
def build_ref_queries() -> list[CharacterRefQuery]:
    """Strict canonical default outfits ONLY (zero swimsuits, skins, size charts, or DokiDoki tier cards)."""
    return [
        CharacterRefQuery(
            code="C017", slug="Skadi_Corrupting_Heart", name="Skadi the Corrupting Heart (Abyssal Hunters / Aegir)",
            search_terms=["skadi_corrupting_heart_wiki_only"],
            wiki_titles=["File:Skadi the Corrupting Heart.png", "File:Skadi the Corrupting Heart Elite 2.png"],
        ),
        CharacterRefQuery(
            code="C018", slug="Surtr", name="Surtr (Rhodes Island - Sarkaz)",
            search_terms=["surtr_wiki_only"],
            wiki_titles=["File:Surtr.png", "File:Surtr Elite 2.png"],
        ),
        CharacterRefQuery(
            code="C019", slug="Kaltsit", name="Kal'tsit (Rhodes Island Medical Director)",
            search_terms=["kaltsit_wiki_only"],
            wiki_titles=["File:Kal'tsit.png", "File:Kal'tsit Elite 2.png"],
        ),
        CharacterRefQuery(
            code="C020", slug="Chen", name="Ch'en (Lungmen Guard Department)",
            search_terms=["chen_lgd_wiki_only"],
            wiki_titles=["File:Ch'en.png", "File:Ch'en Elite 2.png"],
        ),
        CharacterRefQuery(
            code="C021", slug="Mostima", name="Mostima (Laterano / Penguin Logistics)",
            search_terms=["mostima_wiki_only"],
            wiki_titles=["File:Mostima.png", "File:Mostima Elite 2.png"],
        ),
        CharacterRefQuery(
            code="C022", slug="Thorns", name="Thorns (Iberia - Rhodes Island)",
            search_terms=["thorns_wiki_only"],
            wiki_titles=["File:Thorns.png", "File:Thorns Elite 2.png"],
        ),
        CharacterRefQuery(
            code="C023", slug="Nearl_Radiant_Knight", name="Nearl the Radiant Knight (Kazimierz)",
            search_terms=["nearl_radiant_wiki_only"],
            wiki_titles=["File:Nearl the Radiant Knight.png", "File:Nearl the Radiant Knight Elite 2.png"],
        ),
        CharacterRefQuery(
            code="C024", slug="Specter_Unchained", name="Specter the Unchained (Abyssal Hunters)",
            search_terms=["specter_unchained_wiki_only"],
            wiki_titles=["File:Specter the Unchained.png", "File:Specter the Unchained Elite 2.png"],
        ),
        CharacterRefQuery(
            code="C025", slug="Phantom", name="Phantom (Crimson Troupe)",
            search_terms=["phantom_crimson_wiki_only"],
            wiki_titles=["File:Phantom.png", "File:Phantom Elite 2.png"],
        ),
        CharacterRefQuery(
            code="C026", slug="Mudrock", name="Mudrock (Sarkaz - Heavy Armor Hardware)",
            search_terms=["mudrock_wiki_only"],
            wiki_titles=["File:Mudrock.png", "File:Mudrock Elite 2.png"],
        ),
        CharacterRefQuery(
            code="C027", slug="Eyjafjalla", name="Eyjafjalla (Leithanien Volcanologist)",
            search_terms=["eyjafjalla_wiki_only"],
            wiki_titles=["File:Eyjafjalla.png", "File:Eyjafjalla Elite 2.png"],
        ),
        CharacterRefQuery(
            code="C028", slug="ChenQianyu_Angelina", name="Chen Qianyu & Angelina (Arknights: Endfield)",
            search_terms=["chen_qianyu_angelina_wiki_only"],
            wiki_titles=[],
            direct_urls=[
                ("endfield_chen_qianyu", "https://endfield.wiki.gg/images/Chen_Qianyu_Splash_Art.png?ca5b05"),
                ("endfield_gilberta_angelina", "https://endfield.wiki.gg/images/Gilberta_Splash_Art.png?fd690c"),
                ("endfield_angelina_beta", "https://endfield.wiki.gg/images/Angelina.png?d9bfef"),
            ],
        ),
    ]


def _flatten_alpha_and_rebuild_proof(ref_results: dict[str, dict], proof_out: Path) -> None:
    """Alpha-composite RGBA wiki PNGs inside C017–C028 onto clean light studio backdrop."""
    bg_rgb = (238, 241, 246)
    tiles: list[tuple[str, Path]] = []

    for code in sorted(ref_results):
        entry = ref_results[code]
        if entry.get("status") != "FOUND":
            continue
        ref_dir = Path(entry["folder"]) / "01_Reference_Photos"
        for sm in entry.get("images", []):
            p = ref_dir / sm["file"]
            if not p.exists():
                continue
            with Image.open(p) as im:
                if im.mode in ("RGBA", "LA", "PA") or "transparency" in im.info:
                    rgba = im.convert("RGBA")
                    bg = Image.new("RGB", rgba.size, bg_rgb)
                    bg.paste(rgba, mask=rgba.split()[3])
                    bg.save(p, format="PNG", optimize=True)
        for sm in entry.get("images", [])[:2]:
            p = ref_dir / sm["file"]
            if p.exists():
                tiles.append((f"{code} {entry['slug']} | {sm['source']} ({sm['w']}x{sm['h']})", p))

    if not tiles:
        return
    cols = 4
    rows = (len(tiles) + cols - 1) // cols
    tw, th = 320, 320
    hdr = 42
    canvas = Image.new("RGB", (cols * tw, hdr + rows * th), (18, 20, 26))
    draw = ImageDraw.Draw(canvas)
    draw.rectangle([0, 0, cols * tw, hdr - 1], fill=(32, 36, 52))
    draw.text(
        (12, 12),
        f"MW_104 Batch 2 (C017-C028) Canonical Reference Proof | {len(ref_results)} Found | Alpha-Composited Clean",
        fill=(255, 232, 128),
    )
    for i, (lbl, imp) in enumerate(tiles):
        r, c = divmod(i, cols)
        with Image.open(imp) as im0:
            im = im0.convert("RGB")
        im.thumbnail((tw - 10, th - 26), Image.Resampling.LANCZOS)
        canvas.paste(im, (c * tw + (tw - im.width) // 2, hdr + r * th + 22 + (th - 26 - im.height) // 2))
        draw.text((c * tw + 6, hdr + r * th + 4), lbl[:44], fill=(255, 232, 120))
    proof_out.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(proof_out, quality=90)
    print(f"  [PROOF CLEAN] Rebuilt alpha-composited 1280px contact sheet: {proof_out}", flush=True)


def pull_b2_references(codes: set[str] | None = None) -> dict[str, dict]:
    queries = build_ref_queries()
    if codes:
        queries = [q for q in queries if q.code in codes]
    proof_out = Path(tempfile.gettempdir()) / "mw104_b2_refs_proof.png"
    res = pull_series_references(SERIES_CODE, queries, proof_out=proof_out, max_imgs_per_char=4)
    _flatten_alpha_and_rebuild_proof(res, proof_out)
    return res


# ===========================================================================
# C017 — Skadi the Corrupting Heart (Abyssal Hunters / Aegir)
# ===========================================================================
def _c017_abyssal_coral_tiara() -> mf.Manifold:
    """H01: Curved Abyssal Sea-Crown & Red-Coral Filigree Tiara (158 mm head-arc)."""
    half_w = 79.0
    xs = np.linspace(-half_w, half_w, 15)
    ys = 11.0 * np.cos(0.5 * math.pi * xs / half_w)
    hw_b = 5.0 - 1.5 * np.abs(xs / half_w)
    band = clip_flat_back_mm(build_sculpted_ribbon_mm(
        np.column_stack([xs, ys - hw_b]),
        np.column_stack([xs, ys + hw_b]),
        prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.4, z_rim_out=5.6, z_floor=4.0),
        n_s=92, n_u=24, z_base=-0.8, name="skadi_band",
    ))

    # Sweeping secondary Abyssal sea-wave arch rising symmetrically from temples to center spire
    wave_ctr = np.array([[6.0, 18.0], [22.0, 30.0], [42.0, 26.0], [60.0, 15.0], [74.0, 4.0]])
    wL, wR = _ribbon_pair_from_centerline(wave_ctr, np.array([3.2, 3.6, 3.0, 2.5, 2.0]))
    wave_r = clip_flat_back_mm(build_sculpted_ribbon_mm(
        wL, wR, prof_baroque_keel(z_foot=1.8, z_peak_fn=lambda s: 6.4 - 1.6 * s, sharpness=0.64),
        n_s=64, n_u=22, z_base=-0.8, name="skadi_wave_r",
    ))

    # Branching organic Red-Coral filigree antler spires erupting from the wave crest!
    c1_pts = np.array([[10.0, 14.0], [16.0, 32.0], [12.0, 46.0], [18.0, 56.0]])
    c1L, c1R = _ribbon_pair_from_centerline(c1_pts, np.array([3.6, 3.0, 2.2, 1.1]))
    coral1 = clip_flat_back_mm(build_sculpted_ribbon_mm(
        c1L, c1R, prof_baroque_keel(z_foot=1.8, z_peak_fn=lambda s: 6.8 - 2.0 * s, sharpness=0.58),
        n_s=48, n_u=20, z_base=-0.8, min_tip_w_mm=1.6, name="coral1",
    ))
    c2_pts = np.array([[28.0, 16.0], [34.0, 33.0], [44.0, 43.0], [42.0, 51.0]])
    c2L, c2R = _ribbon_pair_from_centerline(c2_pts, np.array([3.2, 2.6, 2.0, 1.0]))
    coral2 = clip_flat_back_mm(build_sculpted_ribbon_mm(
        c2L, c2R, prof_baroque_keel(z_foot=1.8, z_peak_fn=lambda s: 6.2 - 1.8 * s, sharpness=0.58),
        n_s=44, n_u=18, z_base=-0.8, min_tip_w_mm=1.6, name="coral2",
    ))
    c3_pts = np.array([[15.0, 30.0], [26.0, 39.0], [24.0, 48.0]])
    c3L, c3R = _ribbon_pair_from_centerline(c3_pts, np.array([2.5, 2.0, 1.0]))
    coral3 = clip_flat_back_mm(build_sculpted_ribbon_mm(
        c3L, c3R, prof_baroque_keel(z_foot=1.8, z_peak_fn=lambda s: 5.8 - 1.5 * s, sharpness=0.55),
        n_s=36, n_u=16, z_base=-0.8, min_tip_w_mm=1.5, name="coral3",
    ))
    strut_r = _bev_bar((48.0, 7.0), (46.0, 22.0), width=3.4, z_thick=4.6, bevel=0.65)
    # Central towering sea-drop lancet crest & abyssal coral gem bezel
    spire_pts = np.array([[0.0, 12.0], [0.0, 34.0], [0.0, 62.0]])
    spL = np.array([[-7.0, 12.0], [-5.2, 34.0], [-1.2, 62.0]])
    spR = np.array([[7.0, 12.0], [5.2, 34.0], [1.2, 62.0]])
    center_spire = clip_flat_back_mm(build_sculpted_ribbon_mm(
        spL, spR, prof_baroque_keel(z_foot=2.0, z_peak_fn=lambda s: 7.4 - 1.8 * s, sharpness=0.72),
        n_s=52, n_u=22, z_base=-0.8, min_tip_w_mm=1.8, name="skadi_spire",
    ))
    bez = make_beveled_diamond_bezel_mm(0.0, 20.0, 10.5, 14.5, 7.4, 10.4, 4.2, 6.2, z_base=0.0, z_skirt=2.4, z_ridge=7.6, z_groove=4.8)
    gem = make_faceted_diamond_gem_mm(0.0, 20.0, 4.2, 6.2, z_base=2.8, z_girdle=6.0, z_apex=9.2)
    pearls = union_all([
        make_domed_bead_mm(bx, 11.0 * math.cos(0.5 * math.pi * bx / half_w), 2.8, 2.8, z_base=0.0, z_foot=3.6, z_peak=6.6, n_ang=22, n_rad=8)
        for bx in (-58.0, -38.0, -18.0, 18.0, 38.0, 58.0)
    ] + [
        make_domed_bead_mm(sx * 32.0, 27.5, 2.5, 2.5, z_base=1.0, z_foot=4.2, z_peak=6.8, n_ang=20, n_rad=7)
        for sx in (-1.0, 1.0)
    ])

    flat = clip_flat_back_mm(band + mirror_x_union(wave_r + coral1 + coral2 + coral3 + strut_r) + center_spire + bez + gem + pearls)
    xb = 50.0
    yb = 11.0 * math.cos(0.5 * math.pi * xb / half_w)
    brs = [
        _clean_bridge(0.0, 11.0, 10.4, 2.6, 8.8, "y"),
        _clean_bridge(-xb, yb, 10.4, 2.6, 8.8, "y"),
        _clean_bridge(xb, yb, 10.4, 2.6, 8.8, "y"),
    ]
    return apply_mw99_dome_wrap(flat + union_all(brs), r_horiz=80.5, r_vert=135.0, bridges=None, max_edge_mm=2.1)


def _c017_aegir_shell_brooch() -> mf.Manifold:
    """H02: Deep-Fluted Openwork Fan Aegir Sea-Shell & Curling Coral-Tendril Brooch (118 x 82 mm)."""
    # Dramatic deeply scalloped 7-flute upper sea-shell fan tapering down to a slender 18 mm hinged base!
    pts_shell: list[tuple[float, float]] = []
    n_fan = 75
    for i in range(n_fan):
        t = i / float(n_fan - 1)
        ang = math.radians(14.0 + 152.0 * t)
        # Deep dramatic scalloped sea-shell lobes (0.18 radial scallop depth breaks solid oval completely!)
        wave = 0.86 + 0.19 * abs(math.sin(7.0 * math.pi * t))
        rx = 56.0 * wave
        ry = 48.0 * wave
        pts_shell.append((rx * math.cos(ang), -12.0 + ry * math.sin(ang)))
    pts_shell.extend([
        (-22.0, -16.0), (-12.0, -28.0), (-16.0, -37.0), (-8.0, -40.0),
        (0.0, -36.0),
        (8.0, -40.0), (16.0, -37.0), (12.0, -28.0), (22.0, -16.0),
    ])
    outer = _ccw(np.asarray(pts_shell, dtype=np.float64))
    base = _bev_poly(outer, z_thick=6.0, bevel=1.35, name="skadi_shell_b")

    # 7 proud radiating C^2 sculpted sea-shell fan flutes fanning from narrow lower hinge (0, -28)!
    flutes: list[mf.Manifold] = []
    for k in range(-3, 4):
        deg = 90.0 + k * 21.5
        rad = math.radians(deg)
        r_len = 60.0 - 2.2 * abs(k)
        c_pts = np.array([
            [0.0, -26.0],
            [0.48 * r_len * math.cos(rad), -26.0 + 0.48 * r_len * math.sin(rad)],
            [r_len * math.cos(rad), -26.0 + r_len * math.sin(rad)],
        ])
        fL, fR = _ribbon_pair_from_centerline(c_pts, np.array([2.0, 4.4, 3.6]))
        flutes.append(clip_flat_back_mm(build_sculpted_ribbon_mm(
            fL, fR, prof_baroque_keel(z_foot=4.0, z_peak_fn=lambda s: 7.4 + 1.4 * math.sin(s * math.pi), sharpness=0.52),
            n_s=36, n_u=16, z_base=2.2, name=f"shell_flute_{k}",
        )))

    # Sweeping openwork C^2 curling coral wave-scroll ears arching WIDE outside the tapered base (creating pierced side bays!)
    w_ctr = np.array([[10.0, -34.0], [32.0, -34.0], [50.0, -18.0], [58.0, 0.0], [44.0, 12.0]])
    wL, wR = _ribbon_pair_from_centerline(w_ctr, np.array([3.2, 4.0, 4.2, 3.6, 2.4]))
    waves = mirror_x_union(clip_flat_back_mm(build_sculpted_ribbon_mm(
        wL, wR, prof_concave_fluted_band(z_foot=2.2, z_rim_in=8.2, z_rim_out=8.4, z_floor=6.0),
        n_s=60, n_u=22, z_base=-0.4, name="shell_wave",
    )))
    bez = make_beveled_diamond_bezel_mm(0.0, -2.0, 14.0, 18.5, 9.8, 13.4, 5.6, 8.0, z_base=2.4, z_skirt=5.4, z_ridge=10.2, z_groove=6.8)
    gem = make_faceted_diamond_gem_mm(0.0, -2.0, 5.4, 7.8, z_base=4.8, z_girdle=8.6, z_apex=12.0)
    pearls = mirror_x_union(union_all([
        make_domed_bead_mm(px, py, 2.6, 2.6, z_base=2.6, z_foot=6.0, z_peak=8.4, n_ang=20, n_rad=7)
        for (px, py) in [(18.0, 29.0), (35.0, 20.0), (49.0, -18.0), (14.0, -34.0)]
    ]))
    eye = make_jump_ring_eyelet(0.0, -40.5, outer_r=5.4, hole_r=2.5, z_base=0.0, z_top=4.6, bevel=0.7)
    full = clip_flat_back(union_all([base, waves, bez, gem, pearls, eye] + flutes), 0.0)
    full = add_flat_brooch_rig_mm(full, brooch_xy=(0.0, 2.0), brooch_len=28.0, magnets_xy=[(0.0, 18.0, 8.2), (0.0, -14.0, 8.2)])
    return _symmetrize_x(full)


def _c017_baroque_corset_buckle() -> mf.Manifold:
    """H03: Openwork Baroque Bow-Ribbon Corset Clasp (134 x 76 mm) with pierced bow loops & swallowtail ribbons."""
    # Sculpted openwork baroque ribbon-bow silhouette (pinched center knot, huge pierced bow loops + dangling notched tails!)
    # Upper & lower C^2 concave-fluted bow-loop frames wrapping open negative-space bow windows
    top_bow = np.array([[6.0, 11.0], [28.0, 32.0], [56.0, 34.0], [66.0, 14.0], [56.0, -6.0], [28.0, -8.0], [6.0, -4.0]])
    tbL, tbR = _ribbon_pair_from_centerline(top_bow, np.array([4.4, 5.2, 5.6, 5.2, 5.0, 4.6, 4.0]))
    bow_loop = clip_flat_back_mm(build_sculpted_ribbon_mm(
        tbL, tbR, prof_concave_fluted_band(z_foot=2.2, z_rim_in=7.8, z_rim_out=8.0, z_floor=5.8),
        n_s=76, n_u=24, z_base=-0.4, name="skadi_bow_loop",
    ))
    # Inner bow pleat bar giving satin-ribbon pass-through structure inside each pierced loop
    pleat = _bev_bar((18.0, 11.0), (54.0, 14.0), width=4.6, z_thick=5.8, bevel=0.9)
    # Graceful dangling notched swallowtail corset ribbon tails sweeping down & outward to Y=-38 mm!
    tail_c = np.array([[8.0, -6.0], [22.0, -18.0], [36.0, -34.0]])
    tlL, tlR = _ribbon_pair_from_centerline(tail_c, np.array([5.4, 7.6, 8.8]))
    tail_r = clip_flat_back_mm(build_sculpted_ribbon_mm(
        tlL, tlR, prof_acanthus_blade(z_foot_L=2.2, z_foot_R=2.2, z_peak_fn=lambda s: 7.4 - 1.4 * s),
        n_s=44, n_u=20, z_base=-0.4, name="skadi_bow_tail",
    ))
    # Swallowtail V-notch cut at bottom tip of each ribbon tail
    notch = _bev_poly(np.array([[30.0, -35.0], [42.0, -39.0], [40.0, -29.0]]), z_thick=12.0, bevel=0.3, z_base=-1.0)
    wings = mirror_x_union(bow_loop + pleat + (tail_r - notch))

    # Central sculpted corset knot escutcheon housing central diamond bezel + rear magnet pocket!
    knot_outer = _mirror_poly_L(np.array([[0.0, 21.0], [-16.0, 16.0], [-19.0, 0.0], [-16.0, -16.0], [0.0, -21.0]]))
    knot_hub = _bev_poly(knot_outer, z_thick=7.0, bevel=1.4, name="skadi_knot")
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 14.5, 19.0, 10.2, 13.8, 5.8, 8.4, z_base=2.4, z_skirt=5.6, z_ridge=10.6, z_groove=7.0)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.6, 8.2, z_base=4.8, z_girdle=8.8, z_apex=12.2)
    pearls = mirror_x_union(
        make_domed_bead_mm(61.0, 14.0, 3.0, 3.0, z_base=2.5, z_foot=6.2, z_peak=8.8, n_ang=22, n_rad=7)
        + make_domed_bead_mm(32.0, 32.0, 2.6, 2.6, z_base=2.5, z_foot=6.2, z_peak=8.6, n_ang=20, n_rad=7)
        + make_domed_bead_mm(22.0, -20.0, 2.6, 2.6, z_base=2.5, z_foot=5.8, z_peak=8.2, n_ang=20, n_rad=7)
    )
    full = clip_flat_back(wings + knot_hub + bez + gem + pearls, 0.0)
    full = apply_magnet_pocket(full, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _symmetrize_x(full)


def _c017_coral_drop_earring() -> mf.Manifold:
    """P01: Branching 3-tine Abyssal Coral Drop Earring (24 x 46 mm)."""
    ctr = _bev_bar((0.0, 14.0), (0.0, -16.0), width=4.6, z_thick=4.4, bevel=0.75)
    tine_r = _bev_bar((0.0, 4.0), (9.5, -9.0), width=3.8, z_thick=4.2, bevel=0.7) + _bev_bar((0.0, -4.0), (7.5, -18.0), width=3.4, z_thick=4.0, bevel=0.65)
    gem = make_faceted_diamond_gem_mm(0.0, 2.0, 4.6, 6.8, z_base=1.8, z_girdle=4.2, z_apex=6.6)
    pearls = (
        make_domed_bead_mm(0.0, -17.5, 2.8, 2.8, z_base=0.0, z_foot=3.2, z_peak=5.6, n_ang=20, n_rad=7)
        + mirror_x_union(make_domed_bead_mm(9.5, -10.0, 2.4, 2.4, z_base=0.0, z_foot=3.0, z_peak=5.2, n_ang=18, n_rad=6))
    )
    eye = make_jump_ring_eyelet(0.0, 18.5, outer_r=4.2, hole_r=1.9, z_base=0.0, z_top=3.8, bevel=0.55)
    return _symmetrize_x(clip_flat_back(ctr + mirror_x_union(tine_r) + gem + pearls + eye, 0.0))


def _c017_baroque_dress_clasp() -> mf.Manifold:
    """P02: Scalloped Abyssal Baroque Gown Clasp (44 x 26 mm) with flush Z=0 stitch tunnel."""
    outer = _mirror_poly_L(np.array([
        [0.0, 13.0], [-12.0, 10.5], [-20.0, 12.0], [-22.0, 0.0],
        [-20.0, -12.0], [-12.0, -10.5], [0.0, -13.0],
    ]))
    base = _bev_poly(outer, z_thick=5.4, bevel=1.1, name="skadi_clasp")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.2, 8.2, z_base=2.5, z_girdle=5.2, z_apex=7.4)
    beads = mirror_x_union(make_domed_bead_mm(14.5, 0.0, 3.0, 3.0, z_base=2.0, z_foot=5.0, z_peak=6.8, n_ang=20, n_rad=6))
    full = clip_flat_back(base + gem + beads, 0.0)
    full = apply_recessed_stitch_tunnel(full, cx=0.0, cy=0.0, bar_width=3.6, bar_thick=1.35, tunnel_w=2.6, tunnel_h=1.6, pocket_len=3.2, axis="x")
    return _symmetrize_x(full)


def _c017_pearl_bodice_stud() -> mf.Manifold:
    """P03: 6-Petal Abyssal Coral Cup Pearl Stud (18 x 18 mm) with flush stitch tunnel."""
    ang = np.linspace(0.0, 2.0 * math.pi, 36, endpoint=False)
    r_p = 8.4 + 1.0 * np.cos(6.0 * ang)
    cup = _bev_poly(np.column_stack([r_p * np.cos(ang), r_p * np.sin(ang)]), z_thick=4.6, bevel=0.85, name="skadi_stud_cup")
    pearl = make_domed_bead_mm(0.0, 0.0, 5.4, 5.4, z_base=2.0, z_foot=4.4, z_peak=7.6, n_ang=28, n_rad=10)
    full = clip_flat_back(cup + pearl, 0.0)
    full = apply_recessed_stitch_tunnel(full, cx=0.0, cy=0.0, bar_width=2.8, bar_thick=1.25, tunnel_w=2.2, tunnel_h=1.45, pocket_len=2.4, axis="x")
    return _symmetrize_x(full)


def _c017_abyssal_back_corset_crest() -> mf.Manifold:
    """H04: Sweeping Openwork Crescent-Wave & Wing-Bow Back Corset Crest (148 x 68 mm)."""
    # Dramatic wide openwork Abyssal tsunami wave-scroll wings sweeping out to X=±74 mm!
    w_up = np.array([[10.0, 6.0], [30.0, 20.0], [54.0, 28.0], [72.0, 18.0], [64.0, 2.0]])
    wuL, wuR = _ribbon_pair_from_centerline(w_up, np.array([4.4, 5.2, 4.8, 3.6, 2.2]))
    wave_hi = clip_flat_back_mm(build_sculpted_ribbon_mm(
        wuL, wuR, prof_concave_fluted_band(z_foot=2.2, z_rim_in=8.4, z_rim_out=8.6, z_floor=6.2),
        n_s=64, n_u=22, z_base=-0.4, name="skadi_h04_wu",
    ))
    w_lo = np.array([[10.0, -8.0], [32.0, -16.0], [56.0, -12.0], [68.0, -24.0]])
    wlL, wlR = _ribbon_pair_from_centerline(w_lo, np.array([3.8, 4.4, 3.6, 1.8]))
    wave_lo = clip_flat_back_mm(build_sculpted_ribbon_mm(
        wlL, wlR, prof_acanthus_blade(z_foot_L=2.2, z_foot_R=2.2, z_peak_fn=lambda s: 8.2 - 2.0 * s),
        n_s=52, n_u=20, z_base=-0.4, min_tip_w_mm=1.8, name="skadi_h04_wl",
    ))
    strut = _bev_bar((46.0, 22.0), (48.0, -14.0), width=4.8, z_thick=5.8, bevel=0.85)
    waves = mirror_x_union(wave_hi + wave_lo + strut)

    # Central solid Abyssal diamond-wave hub + downward coral dagger spear!
    hub_poly = _mirror_poly_L(np.array([[0.0, 28.0], [-20.0, 18.0], [-26.0, 0.0], [-18.0, -18.0], [0.0, -34.0]]))
    hub = _bev_poly(hub_poly, z_thick=6.4, bevel=1.4, name="skadi_h04_hub")
    star = make_radial_star_mm(0.0, 2.0, 8, 22.0, 14.5, 8.0, z_base=2.8, z_skirt=6.0, z_valley=8.0, z_apex=11.0)
    bez = make_beveled_diamond_bezel_mm(0.0, 2.0, 11.5, 16.0, 8.0, 11.4, 4.4, 6.6, z_base=3.0, z_skirt=6.4, z_ridge=10.6, z_groove=7.4)
    gem = make_faceted_diamond_gem_mm(0.0, 2.0, 4.4, 6.4, z_base=5.4, z_girdle=9.0, z_apex=12.4)
    pearls = mirror_x_union(
        make_domed_bead_mm(54.0, 24.0, 3.0, 3.0, z_base=2.2, z_foot=6.4, z_peak=8.8, n_ang=20, n_rad=7)
        + make_domed_bead_mm(46.0, -13.0, 2.8, 2.8, z_base=2.2, z_foot=6.2, z_peak=8.6, n_ang=20, n_rad=7)
    )
    full = clip_flat_back(waves + hub + star + bez + gem + pearls, 0.0)
    full = add_flat_brooch_rig_mm(full, brooch_xy=(0.0, 2.0), brooch_len=28.0, magnets_xy=[(0.0, 16.0, 8.2), (0.0, -14.0, 8.2)])
    return _symmetrize_x(full)


def _c017_abyssal_hem_plaque() -> mf.Manifold:
    """P04: Swept Crescent Abyssal Coral Gown Hem Crest (74 x 34 mm) with flush stitch tunnels."""
    outer = _mirror_poly_L(np.array([
        [0.0, 12.0], [-16.0, 10.0], [-30.0, 17.0], [-37.0, 6.0],
        [-30.0, -8.0], [-14.0, -14.0], [0.0, -17.0],
    ]))
    base = _bev_poly(outer, z_thick=5.8, bevel=1.2, name="skadi_hem")
    frame = _ring_frame_poly(outer, 4.0, 2.0, 5.2, 7.2, "skadi_hem_f")
    gem = make_faceted_diamond_gem_mm(0.0, -1.0, 7.8, 10.2, z_base=3.0, z_girdle=5.8, z_apex=8.8)
    pearls = mirror_x_union(make_domed_bead_mm(22.0, 2.0, 3.0, 3.0, z_base=2.5, z_foot=5.6, z_peak=8.0, n_ang=20, n_rad=7) + make_domed_bead_mm(30.0, 11.0, 2.4, 2.4, z_base=2.5, z_foot=5.6, z_peak=7.6, n_ang=18, n_rad=6))
    full = clip_flat_back(base + frame + gem + pearls, 0.0)
    full = apply_recessed_stitch_tunnel(full, cx=-18.0, cy=-1.0, bar_width=3.4, bar_thick=1.3, tunnel_w=2.4, tunnel_h=1.55, pocket_len=3.0, axis="x")
    full = apply_recessed_stitch_tunnel(full, cx=18.0, cy=-1.0, bar_width=3.4, bar_thick=1.3, tunnel_w=2.4, tunnel_h=1.55, pocket_len=3.0, axis="x")
    return _symmetrize_x(full)


def build_c017_spec() -> dict:
    return {
        "code": "C017", "slug": "Skadi_Corrupting_Heart", "name": "Skadi the Corrupting Heart (Abyssal Hunters / Aegir)",
        "palette": ["#C8283C", "#E2C16B"],
        "plate_groups": [("main", "Abyssal Crimson Coral & Tiara", "#C8283C", 1), ("accent", "Aegir Baroque Gold Pearls & Clasps", "#E2C16B", 2)],
        "parts": [
            {"id": "H01", "slug": "Curved_Abyssal_Coral_Filigree_Tiara", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Head Sea-Crown / Veil Tiara", "mount": "3 pre-slotted MW_66 underside hair-clip bridges", "plate_group": "main", "builder": _c017_abyssal_coral_tiara},
            {"id": "H02", "slug": "Scalloped_Aegir_SeaShell_Brooch", "qty": 1, "hero": True, "symmetric": True, "zone": "Chest Bodice Centerpiece", "mount": "Rear 28mm brooch bay + twin Ø8x2mm magnets + drop eyelet", "plate_group": "accent", "builder": _c017_aegir_shell_brooch},
            {"id": "H03", "slug": "Baroque_Ribbon_Corset_Buckle", "qty": 1, "hero": True, "symmetric": True, "zone": "Waist Corset Sash", "mount": "Twin beveled 32mm ribbon slots + rear Ø8x2mm magnet pocket", "plate_group": "main", "builder": _c017_baroque_corset_buckle},
            {"id": "H04", "slug": "Abyssal_BackCorset_Wave_Crest", "qty": 1, "hero": True, "symmetric": True, "zone": "Back Gown Bow Centerpiece", "mount": "Rear 30mm brooch bay + twin Ø8x2mm magnet pockets", "plate_group": "accent", "builder": _c017_abyssal_back_corset_crest},
            {"id": "P01", "slug": "Abyssal_Coral_Drop_Earrings", "qty": 2, "symmetric": True, "zone": "Earrings", "mount": "Reinforced top ear-hook jump ring eyelet", "plate_group": "main", "builder": _c017_coral_drop_earring},
            {"id": "P02", "slug": "Baroque_Gown_Ribbon_Clasps", "qty": 4, "symmetric": True, "zone": "Dress Ribbon Trim", "mount": "Flush Z=0 recessed sew-in stitch tunnel", "plate_group": "accent", "builder": _c017_baroque_dress_clasp},
            {"id": "P03", "slug": "Aegir_Pearl_Bodice_Studs", "qty": 8, "symmetric": True, "zone": "Corset & Skirt Pearls", "mount": "Flush Z=0 recessed sew-in stitch tunnel", "plate_group": "accent", "builder": _c017_pearl_bodice_stud},
            {"id": "P04", "slug": "Abyssal_Coral_Hem_Plaques", "qty": 2, "symmetric": True, "zone": "Crimson Gown Hem Trim", "mount": "Twin flush Z=0 recessed sew-in stitch tunnels", "plate_group": "main", "builder": _c017_abyssal_hem_plaque},
        ],
    }


# ===========================================================================
# C018 — Surtr (Rhodes Island — Sarkaz)
# ===========================================================================
def _c018_fiery_sword_belt_buckle() -> mf.Manifold:
    """H01: Openwork Laevatein Cruciform Sword-Cross & Flame-Horn Belt Buckle (96 x 96 mm)."""
    # Dramatic tall cruciform Laevatein flame-sword frame with 2 huge pierced open belt-tongue windows!
    # Outer horned flame crossguard bars + tall gothic sword vertical pillar
    cross_frame = _mirror_poly_L(np.array([
        [0.0, 22.0], [-20.0, 20.0], [-42.0, 25.0], [-48.0, 12.0],
        [-45.0, 0.0], [-48.0, -12.0], [-42.0, -25.0], [-20.0, -20.0], [0.0, -22.0],
    ]))
    frame = _bd_chamfered_plate([tuple(p) for p in cross_frame], z_thick=7.2, top_ch=1.4, bot_ch=0.4, name="surtr_cross_f")
    # Enlarged 16 x 30 mm open gothic belt windows leaving dramatic openwork frame silhouette!
    wins = mirror_x_union(_bev_slot(15.5, 29.0, 0.0, 7.2, flare=0.85, cx=28.0, cy=0.0))
    body = frame - wins

    # Towering Laevatein vertical sword-blade & demonic pommel spine spanning Y = -48..+48 mm!
    blade_L = np.array([[-11.0, 16.0], [-8.5, 32.0], [-2.0, 48.0]])
    blade_R = np.column_stack([-blade_L[:, 0], blade_L[:, 1]])
    top_blade = clip_flat_back_mm(build_sculpted_ribbon_mm(
        blade_L, blade_R, prof_baroque_keel(z_foot=2.4, z_peak_fn=lambda s: 9.8 - 2.8 * s, sharpness=0.76),
        n_s=44, n_u=20, z_base=-0.4, min_tip_w_mm=2.2, name="surtr_top_blade",
    ))
    bot_blade = top_blade.mirror([0.0, 1.0, 0.0])

    # Sweeping C^2 molten-flame Sarkaz horn tongues erupting diagonally from the crossguard!
    f1_c = np.array([[10.0, 14.0], [26.0, 22.0], [42.0, 32.0], [49.0, 18.0]])
    f1L, f1R = _ribbon_pair_from_centerline(f1_c, np.array([3.8, 4.4, 3.6, 1.6]))
    fl_up = clip_flat_back_mm(build_sculpted_ribbon_mm(
        f1L, f1R, prof_acanthus_blade(z_foot_L=2.6, z_foot_R=2.6, z_peak_fn=lambda s: 9.6 - 2.2 * s, ridge_u=0.45),
        n_s=52, n_u=22, z_base=0.0, min_tip_w_mm=1.8, name="surtr_flame",
    ))
    flames = mirror_x_union(fl_up + fl_up.mirror([0.0, 1.0, 0.0]))
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 14.5, 20.0, 10.2, 14.4, 5.8, 8.6, z_base=2.8, z_skirt=6.0, z_ridge=11.0, z_groove=7.4)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.6, 8.4, z_base=5.2, z_girdle=9.2, z_apex=12.6)
    bolts = mirror_x_union(_hex_bolt(41.5, 0.0, 2.5, 4.0, 8.2) + make_domed_bead_mm(0.0, 26.0, 2.8, 2.8, z_base=3.5, z_foot=7.4, z_peak=9.8, n_ang=20, n_rad=7) + make_domed_bead_mm(0.0, -26.0, 2.8, 2.8, z_base=3.5, z_foot=7.4, z_peak=9.8, n_ang=20, n_rad=7))
    full = clip_flat_back(body + top_blade + bot_blade + flames + bez + gem + bolts, 0.0)
    full = apply_magnet_pocket(full, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _symmetrize_x(full)


def _c018_asym_crimson_collar_clamp() -> mf.Manifold:
    """H02: Diagonal Z-Slashed Openwork Sarkaz Flame-Claw Collar Clamp (114 x 72 mm, asymmetric)."""
    # Dramatic diagonal Z-slashed fiery-claw silhouette sweeping from lower-left (-54, -28) up to horned flame-crest (+56, +36)!
    pts = np.array([
        [-54.0, -26.0], [-22.0, -32.0], [6.0, -18.0], [26.0, -24.0],
        [44.0, -6.0], [28.0, 6.0], [56.0, 28.0], [42.0, 38.0],
        [14.0, 26.0], [-4.0, 34.0], [-18.0, 12.0], [-44.0, 6.0],
        [-56.0, -12.0],
    ], dtype=np.float64)
    base = _bev_poly(pts, z_thick=6.6, bevel=1.35, name="surtr_col")
    # Slashed diagonal strap slot on lower-left + pierced triangular Sarkaz flame-window on upper-right!
    slot = _bev_slot(6.6, 20.0, 0.0, 6.8, flare=0.85, cx=-38.0, cy=-12.0).rotate([0.0, 0.0, 22.0])
    flame_win = _bev_slot(16.0, 11.0, 0.0, 6.8, flare=0.75, cx=24.0, cy=14.0).rotate([0.0, 0.0, 28.0])
    # 3 sweeping asymmetrical C^2 molten-flame acanthus tongues licking diagonally across the jagged Z-claw!
    r1_c = np.array([[-36.0, -22.0], [-12.0, -14.0], [16.0, 4.0], [48.0, 30.0]])
    r1L, r1R = _ribbon_pair_from_centerline(r1_c, np.array([3.6, 4.6, 4.2, 2.0]))
    rib1 = clip_flat_back_mm(build_sculpted_ribbon_mm(
        r1L, r1R, prof_acanthus_blade(z_foot_L=4.2, z_foot_R=4.2, z_peak_fn=lambda s: 9.8 - 1.8 * s),
        n_s=64, n_u=22, z_base=2.2, min_tip_w_mm=1.8, name="surtr_slash1",
    ))
    r2_c = np.array([[-24.0, 0.0], [-4.0, 24.0], [22.0, 24.0], [44.0, 34.0]])
    r2L, r2R = _ribbon_pair_from_centerline(r2_c, np.array([3.0, 3.8, 3.4, 1.8]))
    rib2 = clip_flat_back_mm(build_sculpted_ribbon_mm(
        r2L, r2R, prof_concave_fluted_band(z_foot=4.2, z_rim_in=8.8, z_rim_out=9.0, z_floor=6.6),
        n_s=56, n_u=20, z_base=2.2, name="surtr_slash2",
    ))
    r3_c = np.array([[-18.0, -24.0], [6.0, -14.0], [26.0, -18.0], [40.0, -4.0]])
    r3L, r3R = _ribbon_pair_from_centerline(r3_c, np.array([3.2, 3.8, 3.4, 1.8]))
    rib3 = clip_flat_back_mm(build_sculpted_ribbon_mm(
        r3L, r3R, prof_baroque_keel(z_foot=4.2, z_peak_fn=lambda s: 9.2 - 1.6 * s, sharpness=0.68),
        n_s=52, n_u=20, z_base=2.2, min_tip_w_mm=1.8, name="surtr_slash3",
    ))
    bez = make_beveled_diamond_bezel_mm(-4.0, -4.0, 12.0, 15.5, 8.4, 11.0, 4.8, 6.4, z_base=2.4, z_skirt=5.4, z_ridge=10.2, z_groove=6.8, rot_deg=-32.0)
    gem = make_faceted_diamond_gem_mm(-4.0, -4.0, 4.6, 6.2, z_base=4.8, z_girdle=8.4, z_apex=11.8, rot_deg=-32.0)
    bolts = (
        _hex_bolt(-22.0, -6.0, 2.4, 3.5, 7.8) + _hex_bolt(24.0, -14.0, 2.4, 3.5, 7.8)
        + make_domed_bead_mm(-6.0, 20.0, 2.5, 2.5, z_base=3.0, z_foot=6.2, z_peak=8.6, n_ang=20, n_rad=7)
        + make_domed_bead_mm(38.0, 26.0, 2.5, 2.5, z_base=3.0, z_foot=6.2, z_peak=8.6, n_ang=20, n_rad=7)
    )
    full = clip_flat_back((base - slot - flame_win) + rib1 + rib2 + rib3 + bez + gem + bolts, 0.0)
    full = apply_click_in_clip_slot(full, cx=4.0, cy=4.0, tang_w=6.4, tang_h=2.25, slot_depth_y=12.0, z_floor=1.35, open_dir="+y")
    full = apply_magnet_pocket(full, cx=-12.0, cy=-12.0, dia=8.2, depth=2.0)
    return _ground(full, True)


def _c018_spiked_biker_wrist_guard() -> mf.Manifold:
    """H03: Curved Pierced X-Frame Bat-Wing Spiked Sarkaz Biker Wrist Guard (136 x 82 mm flat -> flared X-bracer)."""
    # Dramatic swept X-wing / bat-wing gothic biker cuff silhouette (deeply pinched center waist + flared ±68mm corner wings!)
    outer = _subdiv_poly(_mirror_poly_L(np.array([
        [0.0, 22.0], [-20.0, 18.0], [-48.0, 41.0], [-68.0, 28.0],
        [-50.0, 0.0], [-68.0, -28.0], [-48.0, -41.0], [-20.0, -18.0], [0.0, -22.0],
    ])), 2.4)
    plate = _bev_poly(outer, z_thick=5.8, bevel=1.35, name="surtr_cuff")
    # 4 huge pierced gothic flame-window cutouts separating the flared bat-wing tips from the central spike spine!
    vents = mirror_x_union(
        _bev_slot(18.0, 14.0, 0.0, 6.2, flare=0.8, cx=38.0, cy=18.0).rotate([0.0, 0.0, 22.0])
        + _bev_slot(18.0, 14.0, 0.0, 6.2, flare=0.8, cx=38.0, cy=-18.0).rotate([0.0, 0.0, -22.0])
    )
    body = plate - vents
    # Sweeping C^2 Laevatein bat-wing flame flange rails along top & bottom flared X-edges!
    r_pts = np.array([[-62.0, 26.0], [-46.0, 35.0], [-20.0, 14.0], [0.0, 18.0], [20.0, 14.0], [46.0, 35.0], [62.0, 26.0]])
    rL, rR = _ribbon_pair_from_centerline(r_pts, np.array([2.8, 3.8, 3.2, 3.8, 3.2, 3.8, 2.8]))
    rail_top = clip_flat_back_mm(build_sculpted_ribbon_mm(
        rL, rR, prof_concave_fluted_band(z_foot=3.6, z_rim_in=8.0, z_rim_out=8.2, z_floor=5.8),
        n_s=76, n_u=20, z_base=0.6, name="surtr_cuff_rail",
    ))
    rails = rail_top + rail_top.mirror([0.0, 1.0, 0.0])
    # 3 bold towering Sarkaz biker pyramid spikes marching along central spine!
    spikes = union_all([
        make_beveled_diamond_bezel_mm(sx, 0.0, 11.5, 13.0, 8.0, 9.2, 4.6, 5.4, z_base=1.5, z_skirt=5.2, z_ridge=8.8, z_groove=6.4)
        + make_faceted_diamond_gem_mm(sx, 0.0, 6.6, 7.6, z_base=4.2, z_girdle=7.6, z_apex=17.8 if sx == 0.0 else 15.0)
        for sx in (-33.0, 0.0, 33.0)
    ])
    bolts = mirror_x_union(_hex_bolt(58.0, 24.0, 2.3, 3.0, 6.8) + _hex_bolt(58.0, -24.0, 2.3, 3.0, 6.8))
    flat = clip_flat_back_mm(body + rails + spikes + bolts)
    brs = [_clean_bridge(-38.0, 0.0, 12.0, 2.8, 10.0, "y"), _clean_bridge(38.0, 0.0, 12.0, 2.8, 10.0, "y")]
    return apply_mw99_dome_wrap(flat + union_all(brs), r_horiz=44.5, r_vert=220.0, bridges=None, max_edge_mm=2.0)


def _c018_gothic_jacket_buckle() -> mf.Manifold:
    """P01: Sharp Horned Gothic Jacket Strap Buckle (38 x 46 mm)."""
    outer = _mirror_poly_L(np.array([
        [0.0, 23.0], [-14.0, 20.0], [-19.0, 12.0], [-16.0, 0.0],
        [-19.0, -12.0], [-14.0, -20.0], [0.0, -23.0],
    ]))
    base = _bev_poly(outer, z_thick=7.0, bevel=1.2, name="surtr_jb")
    s1 = _bev_slot(22.0, 6.0, 0.0, 7.0, flare=0.8, cx=0.0, cy=10.0)
    s2 = _bev_slot(22.0, 6.0, 0.0, 7.0, flare=0.8, cx=0.0, cy=-10.0)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.2, 3.2, z_base=3.0, z_girdle=6.4, z_apex=8.4)
    rivs = mirror_x_union(
        make_domed_bead_mm(13.5, 10.0, 2.0, 2.0, z_base=3.5, z_foot=6.6, z_peak=8.2, n_ang=18, n_rad=6)
        + make_domed_bead_mm(13.5, -10.0, 2.0, 2.0, z_base=3.5, z_foot=6.6, z_peak=8.2, n_ang=18, n_rad=6)
    )
    return _symmetrize_x(clip_flat_back((base - s1 - s2) + gem + rivs, 0.0))


def _c018_chain_belt_clip() -> mf.Manifold:
    """P02: Sarkaz Diamond-Spine Chain Belt Clip (24 x 46 mm)."""
    outer = _mirror_poly_L(np.array([[0.0, 16.0], [-11.5, 4.0], [-9.5, -10.0], [0.0, -16.0]]))
    body = _bev_poly(outer, z_thick=5.4, bevel=1.0, name="surtr_clip")
    spine = make_faceted_diamond_gem_mm(0.0, 0.0, 4.8, 10.5, z_base=2.0, z_girdle=5.2, z_apex=7.6)
    e_top = make_jump_ring_eyelet(0.0, 18.5, outer_r=5.0, hole_r=2.3, z_base=0.0, z_top=4.6, bevel=0.65)
    e_bot = make_jump_ring_eyelet(0.0, -18.5, outer_r=5.0, hole_r=2.3, z_base=0.0, z_top=4.6, bevel=0.65)
    return _symmetrize_x(clip_flat_back(body + spine + e_top + e_bot, 0.0))


def _c018_fiery_diamond_hairpin() -> mf.Manifold:
    """P03: Elongated Gothic Fiery Diamond Hairpin (58 x 22 mm) with MW_66 hair-clip tunnel."""
    outer = _mirror_poly_L(np.array([[0.0, 11.0], [-14.0, 8.0], [-29.0, 0.0], [-14.0, -8.0], [0.0, -11.0]]))
    base = _bev_poly(outer, z_thick=5.4, bevel=1.1, name="surtr_hp")
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 12.0, 8.6, 8.6, 6.0, 4.6, 3.2, z_base=2.2, z_skirt=4.6, z_ridge=7.4, z_groove=5.4)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.5, 3.1, z_base=3.8, z_girdle=6.2, z_apex=8.2)
    full = clip_flat_back(base + bez + gem, 0.0)
    full = _hair_clip_tunnel(full, cx=0.0, cy=0.0, wide=True)
    return _symmetrize_x(full)


def _c018_sarkaz_skirt_armor_plate() -> mf.Manifold:
    """P04: Jagged Sarkaz Fiery-Hem Coat/Skirt Armor Plate (62 x 34 mm) with flush stitch tunnels."""
    outer = _mirror_poly_L(np.array([[0.0, 17.0], [-16.0, 14.0], [-31.0, 16.0], [-25.0, 0.0], [-31.0, -14.0], [-14.0, -15.0], [0.0, -17.0]]))
    base = _bev_poly(outer, z_thick=6.2, bevel=1.2, name="surtr_splate")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 7.6, 10.2, z_base=3.0, z_girdle=6.2, z_apex=9.4)
    studs = mirror_x_union(make_faceted_diamond_gem_mm(18.0, 0.0, 4.6, 6.2, z_base=3.0, z_girdle=6.0, z_apex=8.6))
    full = clip_flat_back(base + gem + studs, 0.0)
    full = apply_recessed_stitch_tunnel(full, cx=-15.0, cy=0.0, bar_width=3.4, bar_thick=1.3, tunnel_w=2.4, tunnel_h=1.55, pocket_len=3.0, axis="x")
    full = apply_recessed_stitch_tunnel(full, cx=15.0, cy=0.0, bar_width=3.4, bar_thick=1.3, tunnel_w=2.4, tunnel_h=1.55, pocket_len=3.0, axis="x")
    return _symmetrize_x(full)


def build_c018_spec() -> dict:
    return {
        "code": "C018", "slug": "Surtr", "name": "Surtr (Rhodes Island - Sarkaz)",
        "palette": ["#C82C2A", "#26252C"],
        "plate_groups": [("main", "Laevatein Crimson Flame Hardware", "#C82C2A", 1), ("accent", "Sarkaz Obsidian Biker Armor & Clips", "#26252C", 2)],
        "parts": [
            {"id": "H01", "slug": "Fiery_Sword_Geometric_Belt_Buckle", "qty": 1, "hero": True, "symmetric": True, "zone": "Waist Belt Centerpiece", "mount": "Twin beveled 32mm belt slots + rear Ø8x2mm magnet pocket", "plate_group": "main", "builder": _c018_fiery_sword_belt_buckle},
            {"id": "H02", "slug": "Asymmetrical_Crimson_Collar_Clamp", "qty": 1, "hero": True, "symmetric": False, "zone": "Jacket Collar Strap", "mount": "Beveled 20mm strap slot + collar clip slot + Ø8x2mm magnet", "plate_group": "main", "builder": _c018_asym_crimson_collar_clamp},
            {"id": "H03", "slug": "Curved_Spiked_Sarkaz_Wrist_Guard", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Wrists / Biker Cuffs", "mount": "2 pre-slotted 12mm underside elastic cuff bridges", "plate_group": "accent", "builder": _c018_spiked_biker_wrist_guard},
            {"id": "P01", "slug": "Gothic_Jacket_Strap_Buckles", "qty": 4, "symmetric": True, "zone": "Jacket & Sleeve Straps", "mount": "Twin beveled 22mm webbing strap slots", "plate_group": "accent", "builder": _c018_gothic_jacket_buckle},
            {"id": "P02", "slug": "Sarkaz_Chain_Belt_Clips", "qty": 4, "symmetric": True, "zone": "Waist Chain Anchors", "mount": "Dual reinforced closed jump-ring eyelets", "plate_group": "accent", "builder": _c018_chain_belt_clip},
            {"id": "P03", "slug": "Fiery_Diamond_Hairpins", "qty": 2, "symmetric": True, "zone": "Hair / Side Locks", "mount": "Flush Z=0 MW_66 hair-clip pass-through tunnel", "plate_group": "main", "builder": _c018_fiery_diamond_hairpin},
            {"id": "P04", "slug": "Sarkaz_Skirt_Armor_Plates", "qty": 2, "symmetric": True, "zone": "Gothic Dress Hem Trim", "mount": "Twin flush Z=0 recessed sew-in stitch tunnels", "plate_group": "accent", "builder": _c018_sarkaz_skirt_armor_plate},
        ],
    }


# ===========================================================================
# C019 — Kal'tsit (Rhodes Island Medical Director)
# ===========================================================================
def _c019_mon3tr_spine_choker() -> mf.Manifold:
    """H01: Curved Mon3tr Spine-Vertebrae Collar Choker & Med-Unit Clasp (128 x 44 mm -> curved neck wrap)."""
    xs = np.linspace(-62.0, 62.0, 15)
    ys = 5.5 * np.cos(0.5 * math.pi * xs / 62.0)
    hw = 9.0 - 2.0 * np.abs(xs / 62.0)
    base_band = clip_flat_back_mm(build_sculpted_ribbon_mm(
        np.column_stack([xs, ys - hw]),
        np.column_stack([xs, ys + hw]),
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=5.2, z_rim_out=5.2, z_floor=3.8),
        n_s=84, n_u=22, z_base=-0.6, name="mon3tr_band",
    ))

    # 5 interlocking faceted crystalline Mon3tr dorsal vertebrae carapace plates along choker!
    verts_plates: list[mf.Manifold] = []
    for vx in (-44.0, -22.0, 0.0, 22.0, 44.0):
        sc = 1.15 if vx == 0.0 else (0.94 if abs(vx) == 22.0 else 0.78)
        vy = 5.5 * math.cos(0.5 * math.pi * vx / 62.0)
        v_poly = np.array([
            [0.0, 19.0 * sc], [-9.5 * sc, 10.5 * sc], [-11.5 * sc, -4.0 * sc],
            [-6.0 * sc, -17.0 * sc], [0.0, -13.5 * sc],
            [6.0 * sc, -17.0 * sc], [11.5 * sc, -4.0 * sc], [9.5 * sc, 10.5 * sc],
        ], dtype=np.float64)
        vp = _bev_poly(v_poly, z_thick=7.6 if vx == 0.0 else 6.6, bevel=1.4, peak_add=1.2, name="mon3tr_v").translate([vx, vy, 0.0])
        keel = make_faceted_diamond_gem_mm(vx, vy + 1.0, 4.4 * sc, 11.5 * sc, z_base=3.0, z_girdle=6.4, z_apex=10.6 if vx == 0.0 else 9.0)
        verts_plates.extend([vp, keel])

    # Central Rhodes Medical bio-lock bezel + dramatic pendant Mon3tr sternum dorsal-spine tail drooping to Y=-44 mm!
    tail_L = np.array([[-11.0, -10.0], [-14.0, -24.0], [-8.5, -38.0], [-1.8, -50.0]])
    tail_R = np.column_stack([-tail_L[:, 0], tail_L[:, 1]])
    sternum_tail = clip_flat_back_mm(build_sculpted_ribbon_mm(
        tail_L, tail_R, prof_baroque_keel(z_foot=2.2, z_peak_fn=lambda s: 9.0 - 2.6 * s, sharpness=0.76),
        n_s=48, n_u=20, z_base=-0.6, min_tip_w_mm=2.0, name="mon3tr_sternum",
    ))
    tail_ribs = mirror_x_union(
        _faceted_spike(6.0, 23.0, -26.0, half_w=4.4, z_thick=5.8, z_peak=8.6).translate([2.0, -22.0, 0.0])
    )
    bez = make_beveled_diamond_bezel_mm(0.0, 5.5, 11.0, 14.5, 7.6, 10.4, 4.2, 6.0, z_base=2.0, z_skirt=6.2, z_ridge=10.4, z_groove=7.4)
    tail_gem = make_faceted_diamond_gem_mm(0.0, -24.0, 4.6, 8.0, z_base=3.8, z_girdle=7.6, z_apex=10.8)
    bolts = mirror_x_union(_hex_bolt(33.0, 3.0, 2.0, 3.0, 6.4) + _hex_bolt(54.0, 0.5, 2.0, 3.0, 6.0))
    flat = clip_flat_back_mm(union_all([base_band, sternum_tail, tail_ribs, bez, tail_gem, bolts] + verts_plates))
    brs = [_clean_bridge(-42.0, 2.0, 11.0, 2.8, 9.6, "y"), _clean_bridge(42.0, 2.0, 11.0, 2.8, 9.6, "y")]
    return apply_mw99_dome_wrap(flat + union_all(brs), r_horiz=68.0, r_vert=180.0, bridges=None, max_edge_mm=2.1)


def _c019_medical_director_hex_badge() -> mf.Manifold:
    """H02: Pierced Cruciform Rhodes Island Chief Medical Officer Cross & Caduceus Badge (92 x 92 mm)."""
    # True bold cruciform Greek/Rhodes Medical Cross silhouette (slim 26 mm arms spanning ±46 mm -> deep 33 x 33 mm corner cutouts!)
    outer = _mirror_poly_L(np.array([
        [0.0, 46.0], [-12.0, 46.0], [-14.0, 38.0], [-14.0, 14.0],
        [-38.0, 14.0], [-46.0, 12.0], [-46.0, -12.0], [-38.0, -14.0],
        [-14.0, -14.0], [-14.0, -38.0], [-12.0, -46.0], [0.0, -46.0],
    ]))
    plaque = _bd_chamfered_plate([tuple(p) for p in outer], z_thick=6.8, top_ch=1.35, bot_ch=0.4, name="kal_cross_b")
    # Recessed tactical cross channel grooves + 4 pierced end-arm strap vent holes!
    arm_v_bay = _cbox(16.0, 74.0, 2.4, bevel=0.5, cx=0.0, cy=0.0, z0=5.0)
    arm_h_bay = _cbox(74.0, 16.0, 2.4, bevel=0.5, cx=0.0, cy=0.0, z0=5.0)
    arm_holes = (
        mirror_x_union(mf.Manifold.cylinder(10.0, 3.6, 4.0, circular_segments=24).translate([36.0, 0.0, -1.0]))
        + mf.Manifold.cylinder(10.0, 3.6, 4.0, circular_segments=24).translate([0.0, 36.0, -1.0])
        + mf.Manifold.cylinder(10.0, 3.6, 4.0, circular_segments=24).translate([0.0, -36.0, -1.0])
    )
    body = plaque - arm_v_bay - arm_h_bay - arm_holes

    # Sculpted C^2 double-helix medical Caduceus scroll arcs entwining the vertical medical cross!
    h1_c = np.array([[0.0, 29.0], [10.5, 18.0], [0.0, 6.0], [-10.5, -6.0], [0.0, -18.0], [8.5, -28.0]])
    h1L, h1R = _ribbon_pair_from_centerline(h1_c, np.array([2.2, 2.8, 3.0, 3.0, 2.8, 2.2]))
    hel1 = clip_flat_back_mm(build_sculpted_ribbon_mm(
        h1L, h1R, prof_baroque_keel(z_foot=4.2, z_peak_fn=8.4, sharpness=0.60),
        n_s=72, n_u=20, z_base=2.8, name="kal_helix",
    ))
    helix = hel1 + hel1.mirror([1.0, 0.0, 0.0])
    # Horizontal sculpted bio-wing bars spanning left/right cross arms
    w_c = np.array([[10.0, 0.0], [20.0, 5.2], [29.0, 0.0], [20.0, -5.2], [10.0, 0.0]])
    w_bars = mirror_x_union(_bev_poly(w_c, z_thick=4.2, bevel=0.85, z_base=4.4, name="kal_hbar"))
    # Central faceted Mon3tr bio-crystal core + 4 cross-arm hex socket bolts!
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 12.5, 12.5, 8.8, 8.8, 4.8, 4.8, z_base=3.2, z_skirt=6.0, z_ridge=10.2, z_groove=7.0)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.6, 4.6, z_base=5.2, z_girdle=8.6, z_apex=11.6)
    rivs = mirror_x_union(
        make_domed_bead_mm(22.0, 9.0, 2.0, 2.0, z_base=4.0, z_foot=6.4, z_peak=8.0, n_ang=18, n_rad=6)
        + make_domed_bead_mm(22.0, -9.0, 2.0, 2.0, z_base=4.0, z_foot=6.4, z_peak=8.0, n_ang=18, n_rad=6)
    )
    full = clip_flat_back(body + helix + w_bars + bez + gem + rivs, 0.0)
    full = add_flat_brooch_rig_mm(full, brooch_xy=(0.0, 0.0), brooch_len=28.0, magnets_xy=[(0.0, 18.0, 8.2), (0.0, -18.0, 8.2)])
    return _symmetrize_x(full)


def _c019_surgical_thigh_buckle() -> mf.Manifold:
    """H03: Curved Wide H-Winged Surgical Utility Thigh Holster Rig (132 x 92 mm flat -> wide H-beam thigh rig)."""
    # Wide H-beam Rhodes surgical thigh harness (±66mm upper/lower strap wings, deeply pinched ±32mm mid-waist!)
    outer = _subdiv_poly(_mirror_poly_L(np.array([
        [0.0, 46.0], [-56.0, 46.0], [-66.0, 38.0], [-66.0, 24.0],
        [-48.0, 20.0], [-32.0, 16.0], [-32.0, -16.0], [-48.0, -20.0],
        [-66.0, -24.0], [-66.0, -38.0], [-56.0, -46.0], [0.0, -46.0],
    ])), 2.4)
    plate = _bev_poly(outer, z_thick=6.4, bevel=1.4, name="kal_thigh")
    # 4 wide beveled tactical webbing strap slots on the wide upper/lower H-wings + recessed central medical bay!
    s_tb = mirror_x_union(
        _bev_slot(26.0, 7.2, 0.0, 6.8, flare=0.8, cx=42.0, cy=34.0)
        + _bev_slot(26.0, 7.2, 0.0, 6.8, flare=0.8, cx=42.0, cy=-34.0)
    )
    bay = _cbox(40.0, 40.0, 2.6, bevel=0.65, cx=0.0, cy=0.0, z0=4.5)
    body = plate - s_tb - bay
    # Twin solid flat-bottomed Mon3tr bio-ampoule barrels fused cleanly along side waist (ZERO trapped overhangs!)
    ang_a = np.linspace(0.0, math.pi, 20)
    arch_prof = np.vstack([
        np.column_stack([4.8 * np.cos(ang_a), 4.2 + 4.8 * np.sin(ang_a)]),
        np.array([[-4.8, 0.0], [4.8, 0.0]]),
    ])
    vial_d = mf.Manifold.extrude(mf.CrossSection([_ccw(arch_prof)]), 36.0).rotate([90.0, 0.0, 0.0]).translate([30.0, 18.0, 0.0])
    amp_bar = mirror_x_union(
        vial_d
        + _cbox(12.0, 6.4, 9.6, bevel=0.75, cx=29.5, cy=10.5, z0=0.0)
        + _cbox(12.0, 6.4, 9.6, bevel=0.75, cx=29.5, cy=-10.5, z0=0.0)
    )
    # Sculpted C^2 Mon3tr surgical clamp arches framing central Rhodes Medical Cross!
    r_c = np.array([[-24.0, 25.0], [0.0, 31.0], [24.0, 25.0]])
    rL, rR = _ribbon_pair_from_centerline(r_c, np.array([3.2, 4.0, 3.2]))
    rib_hi = clip_flat_back_mm(build_sculpted_ribbon_mm(
        rL, rR, prof_concave_fluted_band(z_foot=4.2, z_rim_in=8.8, z_rim_out=9.0, z_floor=6.6),
        n_s=48, n_u=20, z_base=1.2, name="kal_t_rib",
    ))
    ribs = rib_hi + rib_hi.mirror([0.0, 1.0, 0.0])
    cross = _cbox(8.8, 28.0, 4.4, bevel=0.85, cx=0.0, cy=0.0, z0=4.2) + _cbox(26.0, 8.8, 4.4, bevel=0.85, cx=0.0, cy=0.0, z0=4.2)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.2, 4.2, z_base=6.0, z_girdle=8.6, z_apex=10.8)
    bolts = mirror_x_union(_hex_bolt(18.0, 36.0, 2.3, 3.5, 7.6) + _hex_bolt(18.0, -36.0, 2.3, 3.5, 7.6) + _hex_bolt(59.5, 34.0, 2.1, 3.5, 7.4) + _hex_bolt(59.5, -34.0, 2.1, 3.5, 7.4))
    flat = clip_flat_back_mm(body + amp_bar + ribs + cross + gem + bolts)
    brs = [_clean_bridge(0.0, 20.0, 14.0, 2.8, 10.5, "x"), _clean_bridge(0.0, -20.0, 14.0, 2.8, 10.5, "x")]
    return apply_mw99_dome_wrap(flat + union_all(brs), r_horiz=78.0, r_vert=220.0, bridges=None, max_edge_mm=2.0)


def _c019_labcoat_pocket_clip() -> mf.Manifold:
    """P01: Rhodes Medical Lab-Coat Tactical Pocket Clip (46 x 19 mm) with rear collar pinch slot."""
    outer = _mirror_poly_L(np.array([[0.0, 9.5], [-19.0, 9.5], [-23.0, 5.0], [-23.0, -5.0], [-19.0, -9.5], [0.0, -9.5]]))
    base = _bev_poly(outer, z_thick=5.4, bevel=1.0, name="kal_pclip")
    grooves = mirror_x_union(_cbox(10.0, 2.4, 1.6, bevel=0.35, cx=12.5, cy=3.0, z0=4.2) + _cbox(10.0, 2.4, 1.6, bevel=0.35, cx=12.5, cy=-3.0, z0=4.2))
    cross = _cbox(3.4, 9.5, 2.2, bevel=0.4, cx=0.0, cy=0.0, z0=4.6) + _cbox(9.5, 3.4, 2.2, bevel=0.4, cx=0.0, cy=0.0, z0=4.6)
    full = clip_flat_back((base - grooves) + cross, 0.0)
    full = apply_recessed_stitch_tunnel(full, cx=0.0, cy=0.0, bar_width=3.6, bar_thick=1.3, tunnel_w=2.6, tunnel_h=1.55, pocket_len=3.2, axis="x")
    return _symmetrize_x(full)


def _c019_medical_id_card_frame() -> mf.Manifold:
    """P02: Bespoke Rhodes Medical Director Horizontal CR80 ID Frame (102 x 82 mm) with Mon3tr corner armor."""
    W, H, Z = 102.0, 82.0, 6.2
    hw, hh = 0.5 * W, 0.5 * H
    outer = _mirror_poly_L(np.array([
        [0.0, hh], [-26.0, hh], [-34.0, hh - 7.0], [-hw, hh - 9.0],
        [-hw, -hh + 10.0], [-hw + 10.0, -hh], [0.0, -hh],
    ]))
    body = _bd_chamfered_plate([tuple(p) for p in outer], z_thick=Z, top_ch=1.2, bot_ch=0.4, name="kal_id")
    # Recessed horizontal CR80 card bay (86.8 x 54.8 mm) shifted slightly down to leave reinforced top medical header!
    bay = _cbox(87.0, 55.0, 4.4, bevel=0.7, cx=0.0, cy=-5.5, z0=2.2)
    lanyard = _bev_slot(18.0, 4.4, 0.0, Z, flare=0.75, cx=0.0, cy=hh - 7.5)
    rear_push = _bev_slot(16.0, 14.0, 0.0, 2.8, flare=0.5, cx=0.0, cy=-6.0)
    # Medical cross header relief flanking lanyard slot + 4 corner hex bolts
    crosses = mirror_x_union(
        _cbox(2.8, 7.6, 2.0, bevel=0.35, cx=22.0, cy=hh - 7.5, z0=Z - 0.8)
        + _cbox(7.6, 2.8, 2.0, bevel=0.35, cx=22.0, cy=hh - 7.5, z0=Z - 0.8)
    )
    bolts = mirror_x_union(_hex_bolt(hw - 4.6, hh - 13.0, 2.0, Z - 2.0, Z + 0.45) + _hex_bolt(hw - 6.0, -hh + 6.0, 2.0, Z - 2.0, Z + 0.45))
    return _symmetrize_x(clip_flat_back((body - bay - lanyard - rear_push) + crosses + bolts, 0.0))


def _c019_medical_zip_pull() -> mf.Manifold:
    """P03: Hexagonal Medical Coat Zip-Pull (20 x 43 mm) with raised bio-cross grip."""
    outer = _mirror_poly_L(np.array([[0.0, 15.0], [-6.5, 11.0], [-10.0, -2.0], [-7.5, -18.0], [0.0, -21.5]]))
    body = _bev_poly(outer, z_thick=4.4, bevel=0.85, name="kal_zip")
    bay = _cbox(11.0, 15.0, 1.4, bevel=0.35, cx=0.0, cy=-4.0, z0=3.4)
    cross = _cbox(2.6, 10.5, 1.8, bevel=0.3, cx=0.0, cy=-4.0, z0=3.2) + _cbox(8.5, 2.6, 1.8, bevel=0.3, cx=0.0, cy=-4.0, z0=3.2)
    eye = make_jump_ring_eyelet(0.0, 17.0, outer_r=4.6, hole_r=2.1, z_base=0.0, z_top=4.2, bevel=0.6)
    return _symmetrize_x(clip_flat_back((body - bay) + cross + eye, 0.0))


def _c019_medkit_belt_plate() -> mf.Manifold:
    """P04: Stepped Notched H-Bar Rhodes Medical Belt Plate (74 x 28 mm) with flush stitch tunnels."""
    outer = _mirror_poly_L(np.array([
        [0.0, 11.0], [-18.0, 11.0], [-22.0, 14.0], [-34.0, 14.0], [-37.0, 8.0],
        [-37.0, -8.0], [-34.0, -14.0], [-22.0, -14.0], [-18.0, -11.0], [0.0, -11.0],
    ]))
    base = _bev_poly(outer, z_thick=6.2, bevel=1.15, name="kal_mplate")
    bay = _cbox(30.0, 14.0, 1.8, bevel=0.45, cx=0.0, cy=0.0, z0=4.9)
    cross = _cbox(4.6, 12.0, 2.8, bevel=0.45, cx=0.0, cy=0.0, z0=4.4) + _cbox(12.0, 4.6, 2.8, bevel=0.45, cx=0.0, cy=0.0, z0=4.4)
    bolts = mirror_x_union(_hex_bolt(28.0, 6.5, 2.0, 3.5, 6.8) + _hex_bolt(28.0, -6.5, 2.0, 3.5, 6.8))
    full = clip_flat_back((base - bay) + cross + bolts, 0.0)
    full = apply_recessed_stitch_tunnel(full, cx=-22.0, cy=0.0, bar_width=3.4, bar_thick=1.3, tunnel_w=2.4, tunnel_h=1.55, pocket_len=3.0, axis="x")
    full = apply_recessed_stitch_tunnel(full, cx=22.0, cy=0.0, bar_width=3.4, bar_thick=1.3, tunnel_w=2.4, tunnel_h=1.55, pocket_len=3.0, axis="x")
    return _symmetrize_x(full)


def build_c019_spec() -> dict:
    return {
        "code": "C019", "slug": "Kaltsit", "name": "Kal'tsit (Rhodes Island Medical Director)",
        "palette": ["#A8C848", "#262A30"],
        "plate_groups": [("main", "Mon3tr Bio-Lime Spine & Med Hardware", "#A8C848", 1), ("accent", "Rhodes Tactical Matte Charcoal Gear", "#262A30", 2)],
        "parts": [
            {"id": "H01", "slug": "Curved_Mon3tr_Spine_Collar_Choker", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Neck Choker / Med-Unit Clasp", "mount": "2 pre-slotted 11mm underside elastic neck bridges", "plate_group": "main", "builder": _c019_mon3tr_spine_choker},
            {"id": "H02", "slug": "Rhodes_Medical_Director_Hex_Badge", "qty": 1, "hero": True, "symmetric": True, "zone": "Lab-Coat Chest Crest", "mount": "Rear 28mm brooch bay + twin Ø8x2mm magnet pockets", "plate_group": "main", "builder": _c019_medical_director_hex_badge},
            {"id": "H03", "slug": "Curved_Surgical_Thigh_Strap_Buckle", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Thigh Utility Harness", "mount": "Twin 25mm strap slots + 2 underside 14mm strap bridges", "plate_group": "accent", "builder": _c019_surgical_thigh_buckle},
            {"id": "P01", "slug": "LabCoat_Tactical_Pocket_Clips", "qty": 4, "symmetric": True, "zone": "Coat Pockets & Lapels", "mount": "Flush Z=0 recessed sew-in stitch tunnel", "plate_group": "accent", "builder": _c019_labcoat_pocket_clip},
            {"id": "P02", "slug": "Rhodes_Medical_ID_Card_Frame", "qty": 1, "symmetric": True, "zone": "Lanyard / Chest ID (CR80)", "mount": "Top beveled 18mm lanyard slot + rear thumb push-slot", "plate_group": "accent", "builder": _c019_medical_id_card_frame},
            {"id": "P03", "slug": "Medical_Coat_Zip_Pulls", "qty": 4, "symmetric": True, "zone": "Coat Zippers", "mount": "Reinforced top zipper jump-ring eyelet", "plate_group": "main", "builder": _c019_medical_zip_pull},
            {"id": "P04", "slug": "Rhodes_MedKit_Belt_Plates", "qty": 2, "symmetric": True, "zone": "Waist Medical Pouch Trim", "mount": "Twin flush Z=0 recessed sew-in stitch tunnels", "plate_group": "accent", "builder": _c019_medkit_belt_plate},
        ],
    }


# ===========================================================================
# C020 — Ch'en (Lungmen Guard Department)
# ===========================================================================
def _c020_lgd_dragon_shoulder_guard() -> mf.Manifold:
    """H01: Curved Twin-Tier Yan Pagoda-Eave Dragon Shoulder Guard (148 x 82 mm flat -> upturned dragon-horn pauldron)."""
    # Stepped twin-tier Yan pagoda-eave roof silhouette with sharp upturned dragon-horn roof corners at (±74, +41 mm)!
    outer = _subdiv_poly(_mirror_poly_L(np.array([
        [0.0, 26.0], [-28.0, 28.0], [-56.0, 34.0], [-74.0, 41.0],
        [-64.0, 14.0], [-48.0, 6.0], [-60.0, -6.0], [-44.0, -22.0],
        [-22.0, -28.0], [0.0, -41.0],
    ])), 2.4)
    base = _bev_poly(outer, z_thick=5.2, bevel=1.3, name="chen_shldr")
    # Stepped upper pagoda roof eave tier (top at z_base=0.8 + z_thick=5.8 = 6.6 mm, proud +1.4 mm!)
    tier2_p = _subdiv_poly(_mirror_poly_L(np.array([
        [0.0, 24.0], [-28.0, 26.0], [-52.0, 30.0], [-64.0, 34.0],
        [-52.0, 12.0], [-28.0, 8.0], [0.0, 6.0],
    ])), 2.4)
    tier2 = _bev_poly(tier2_p, z_thick=5.8, bevel=1.25, z_base=0.8, name="chen_t2")
    # Twin pierced diagonal dragon-scale vent cutouts flanking central emblem on lower eave!
    vents = mirror_x_union(
        _bev_slot(18.0, 9.5, 0.0, 8.0, flare=0.75, cx=33.0, cy=-8.0).rotate([0.0, 0.0, 18.0])
    )
    body = (base + tier2) - vents

    # Proud (+3.2 mm!) C^2 upturned Yan pagoda-roof dragon-cloud crest ridge sweeping along upper eaves!
    sc_c = np.array([[6.0, 22.0], [28.0, 24.0], [52.0, 28.0], [67.0, 35.0]])
    sL, sR = _ribbon_pair_from_centerline(sc_c, np.array([3.6, 4.4, 4.2, 2.2]))
    cloud = mirror_x_union(clip_flat_back_mm(build_sculpted_ribbon_mm(
        sL, sR, prof_concave_fluted_band(z_foot=5.4, z_rim_in=10.6, z_rim_out=10.8, z_floor=8.4),
        n_s=56, n_u=22, z_base=2.0, name="chen_cloud",
    )))
    # Lower stepped dragon-scale chevron rib converging proudly on bottom pennant keel!
    ch_c = np.array([[-42.0, -18.0], [-20.0, -24.0], [0.0, -34.0], [20.0, -24.0], [42.0, -18.0]])
    cL, cR = _ribbon_pair_from_centerline(ch_c, np.array([2.8, 3.6, 4.2, 3.6, 2.8]))
    chev = clip_flat_back_mm(build_sculpted_ribbon_mm(
        cL, cR, prof_baroque_keel(z_foot=4.2, z_peak_fn=9.6, sharpness=0.70),
        n_s=56, n_u=20, z_base=1.5, name="chen_chev",
    ))
    star = make_radial_star_mm(0.0, 4.0, 8, 19.0, 12.5, 6.8, z_base=3.8, z_skirt=7.2, z_valley=9.4, z_apex=12.6)
    gem = make_faceted_diamond_gem_mm(0.0, 4.0, 5.2, 7.2, z_base=7.2, z_girdle=10.8, z_apex=14.0)
    bolts = mirror_x_union(_hex_bolt(54.0, 19.0, 2.4, 4.5, 8.6) + _hex_bolt(48.0, -10.0, 2.4, 3.5, 7.4))
    flat = clip_flat_back_mm(body + cloud + chev + star + gem + bolts)
    brs = [_clean_bridge(-36.0, 16.0, 12.0, 2.8, 10.5, "y"), _clean_bridge(36.0, 16.0, 12.0, 2.8, 10.5, "y")]
    return apply_mw99_dome_wrap(flat + union_all(brs), r_horiz=76.0, r_vert=128.0, bridges=None, max_edge_mm=2.1)


def _c020_lgd_officer_chest_badge() -> mf.Manifold:
    """H02: Openwork Swept 3-Feather Winged LGD Superintendent Police Star Insignia (128 x 76 mm)."""
    # True pierced openwork 3-feather separated Yan dragon-wing plumes flaring out to X=±64 mm + towering 7-pt police star!
    # Solid central star-shield hub cleanly supporting rear brooch bay & twin Ø8x2mm magnets!
    hub = _bev_poly(_reg_poly(7, 23.0, 23.0, 90.0), z_thick=6.2, bevel=1.3, name="chen_star_hub").translate([0.0, 4.0, 0.0])
    star_back = make_radial_star_mm(0.0, 6.0, 7, 36.0, 29.0, 16.5, z_base=0.0, z_skirt=3.2, z_valley=6.4, z_apex=9.6, phase_deg=90.0)

    # 3 distinct separated C^2 swept dragon-wing feather blades per side with wide open air gaps between feathers!
    plumes_r: list[mf.Manifold] = []
    for p_pts, hws in [
        (np.array([[14.0, 16.0], [38.0, 28.0], [64.0, 24.0]]), np.array([4.6, 5.4, 2.0])),
        (np.array([[16.0, 4.0], [38.0, 8.0], [58.0, 2.0]]), np.array([4.4, 4.8, 1.8])),
        (np.array([[14.0, -8.0], [34.0, -10.0], [49.0, -18.0]]), np.array([4.0, 4.4, 1.8])),
    ]:
        pL, pR = _ribbon_pair_from_centerline(p_pts, hws)
        plumes_r.append(clip_flat_back_mm(build_sculpted_ribbon_mm(
            pL, pR, prof_acanthus_blade(z_foot_L=2.2, z_foot_R=2.2, z_peak_fn=lambda s: 8.6 - 2.0 * s),
            n_s=48, n_u=20, z_base=-0.4, min_tip_w_mm=1.8, name="lgd_plume",
        )))
    # Vertical wing-shoulder bridge strut linking the 3 open feathers neatly at X=±26 mm
    w_strut = _bev_bar((26.0, 22.0), (26.0, -10.0), width=5.0, z_thick=5.6, bevel=0.85)
    plumes = mirror_x_union(union_all(plumes_r) + w_strut)
    # Sculpted lower ceremonial banner ribbon scroll dipping to Y=-34 mm
    ban_c = np.array([[-26.0, -24.0], [0.0, -32.0], [26.0, -24.0]])
    bL, bR = _ribbon_pair_from_centerline(ban_c, np.array([3.4, 4.2, 3.4]))
    banner = clip_flat_back_mm(build_sculpted_ribbon_mm(
        bL, bR, prof_concave_fluted_band(z_foot=2.2, z_rim_in=7.6, z_rim_out=7.8, z_floor=5.6),
        n_s=48, n_u=18, z_base=-0.4, name="lgd_banner",
    )) + _bev_bar((0.0, -12.0), (0.0, -31.0), width=7.2, z_thick=5.8, bevel=0.95)
    bez = make_beveled_diamond_bezel_mm(0.0, 6.0, 11.5, 14.5, 8.2, 10.4, 4.6, 6.2, z_base=3.2, z_skirt=6.4, z_ridge=10.6, z_groove=7.4)
    gem = make_faceted_diamond_gem_mm(0.0, 6.0, 4.5, 6.0, z_base=5.8, z_girdle=9.2, z_apex=12.4)
    rivs = mirror_x_union(make_domed_bead_mm(38.0, 24.0, 2.6, 2.6, z_base=2.5, z_foot=5.8, z_peak=8.2, n_ang=18, n_rad=6) + make_domed_bead_mm(36.0, 6.0, 2.4, 2.4, z_base=2.5, z_foot=5.8, z_peak=8.0, n_ang=18, n_rad=6))
    full = clip_flat_back(hub + star_back + plumes + banner + bez + gem + rivs, 0.0)
    full = add_flat_brooch_rig_mm(full, brooch_xy=(0.0, 4.0), brooch_len=26.0, magnets_xy=[(0.0, 17.0, 6.2), (0.0, -10.0, 6.2)])
    return _symmetrize_x(full)


def _c020_chixiao_sword_knot_buckle() -> mf.Manifold:
    """H03: Openwork Yan Pan-Chang Endless-Knot Chi Xiao Tsuba Belt Buckle (92 x 88 mm)."""
    # Authentic pierced 4-window Yan Pan-Chang endless-knot diamond-within-square openwork frame!
    # Outer diamond endless-knot ring (R=45mm rotated 45 deg, pierced center + 4 corner loops!)
    dm_o = _mirror_poly_L(np.array([
        [0.0, 44.0], [-16.0, 36.0], [-28.0, 28.0], [-46.0, 16.0],
        [-46.0, -16.0], [-28.0, -28.0], [-16.0, -36.0], [0.0, -44.0],
    ]))
    frame = _bev_poly(dm_o, z_thick=6.8, bevel=1.4, name="chen_knot_f")
    # 4 pierced Pan-Chang knot corner windows + 2 vertical 30mm belt-strap slots on outer ears!
    win_q = _bev_slot(13.0, 13.0, 0.0, 7.0, flare=0.75, cx=16.0, cy=18.5).rotate([0.0, 0.0, 45.0])
    wins = mirror_x_union(win_q + win_q.mirror([0.0, 1.0, 0.0]))
    slots = mirror_x_union(_bev_slot(6.6, 28.0, 0.0, 7.0, flare=0.8, cx=36.5, cy=0.0))
    body = frame - wins - slots

    # Interlaced sculpted C^2 Pan-Chang endless-knot ribbons weaving diagonally across the pierced tsuba!
    k1_c = np.array([[-26.0, 24.0], [-10.0, 10.0], [10.0, -10.0], [26.0, -24.0]])
    k1L, k1R = _ribbon_pair_from_centerline(k1_c, np.array([3.4, 4.2, 4.2, 3.4]))
    knot1 = clip_flat_back_mm(build_sculpted_ribbon_mm(
        k1L, k1R, prof_concave_fluted_band(z_foot=4.2, z_rim_in=8.8, z_rim_out=9.0, z_floor=6.6),
        n_s=56, n_u=22, z_base=2.2, name="chixiao_k1",
    ))
    knot = knot1 + knot1.mirror([1.0, 0.0, 0.0])
    # Top & bottom Yan cloud-scroll corner finials framing the endless knot
    fin_c = np.array([[-16.0, 30.0], [0.0, 39.0], [16.0, 30.0]])
    fL, fR = _ribbon_pair_from_centerline(fin_c, np.array([3.0, 3.8, 3.0]))
    fin_top = clip_flat_back_mm(build_sculpted_ribbon_mm(
        fL, fR, prof_baroque_keel(z_foot=4.2, z_peak_fn=8.8, sharpness=0.66),
        n_s=40, n_u=18, z_base=2.2, name="chixiao_fin",
    ))
    fins = fin_top + fin_top.mirror([0.0, 1.0, 0.0])
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 15.0, 19.0, 10.6, 13.8, 6.0, 8.0, z_base=2.5, z_skirt=5.6, z_ridge=10.4, z_groove=6.8)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.8, 7.8, z_base=4.8, z_girdle=8.8, z_apex=12.0)
    bolts = mirror_x_union(_hex_bolt(42.5, 11.0, 2.2, 4.0, 7.6) + _hex_bolt(42.5, -11.0, 2.2, 4.0, 7.6))
    full = clip_flat_back(body + knot + fins + bez + gem + bolts, 0.0)
    full = apply_magnet_pocket(full, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _symmetrize_x(full)


def _c020_lgd_collar_tab() -> mf.Manifold:
    """P01: LGD Superintendent Collar Rank Tabs (48 x 24 mm) with 3 rank pips & collar pinch slot."""
    outer = _mirror_poly_L(np.array([[0.0, 12.0], [-20.0, 12.0], [-24.0, 0.0], [-20.0, -12.0], [0.0, -12.0]]))
    base = _bev_poly(outer, z_thick=5.8, bevel=1.1, name="lgd_tab")
    frame = _ring_frame_poly(outer, 3.2, 2.0, 5.2, 6.8, "lgd_tab_f")
    pips = union_all([make_faceted_diamond_gem_mm(px, 0.0, 3.6, 5.2, z_base=3.0, z_girdle=5.8, z_apex=8.2) for px in (-11.5, 0.0, 11.5)])
    rivs = mirror_x_union(make_domed_bead_mm(18.0, 7.0, 1.8, 1.8, z_base=3.0, z_foot=5.8, z_peak=7.2, n_ang=18, n_rad=6) + make_domed_bead_mm(18.0, -7.0, 1.8, 1.8, z_base=3.0, z_foot=5.8, z_peak=7.2, n_ang=18, n_rad=6))
    full = clip_flat_back(base + frame + pips + rivs, 0.0)
    full = apply_click_in_clip_slot(full, cx=0.0, cy=0.0, tang_w=6.2, tang_h=2.2, slot_depth_y=10.0, z_floor=1.3, open_dir="+y")
    return _symmetrize_x(full)


def _c020_tactical_cobra_keeper() -> mf.Manifold:
    """P02: Chamfered LGD Tactical Strap Keeper Loop (39 x 19 mm, custom double-groove)."""
    outer = _cbox(39.0, 19.0, 11.4, bevel=1.3, cx=0.0, cy=0.0, z0=0.0)
    pass_slot = _bev_slot(28.0, 22.0, 2.2, 7.6, flare=0.6, cx=0.0, cy=0.0)
    # Recessed twin tactical grip flutes on top bar + flanking hex micro-rivets
    g1 = _cbox(20.0, 2.2, 1.5, bevel=0.3, cx=0.0, cy=4.2, z0=10.3)
    g2 = _cbox(20.0, 2.2, 1.5, bevel=0.3, cx=0.0, cy=-4.2, z0=10.3)
    studs = mirror_x_union(make_domed_bead_mm(13.5, 0.0, 2.1, 2.1, z_base=8.5, z_foot=11.0, z_peak=12.4, n_ang=18, n_rad=6))
    return _symmetrize_x(clip_flat_back((outer - pass_slot - g1 - g2) + studs, 0.0))


def _c020_lungmen_hairband_clip() -> mf.Manifold:
    """P03: Sculpted Dragon-Scale Twin-Wing Hairband Clip (54 x 22 mm) with MW_66 hair-clip tunnel."""
    outer = _mirror_poly_L(np.array([[0.0, 11.0], [-12.0, 9.0], [-27.0, 10.5], [-23.0, 0.0], [-27.0, -10.5], [-12.0, -9.0], [0.0, -11.0]]))
    base = _bev_poly(outer, z_thick=5.4, bevel=1.0, name="chen_hclip")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.2, 6.8, z_base=2.5, z_girdle=5.4, z_apex=7.8)
    ribs = mirror_x_union(_bev_bar((8.0, 0.0), (22.0, 5.0), width=3.0, z_thick=6.2, bevel=0.55) + _bev_bar((8.0, 0.0), (22.0, -5.0), width=3.0, z_thick=6.2, bevel=0.55))
    full = clip_flat_back(base + gem + ribs, 0.0)
    full = _hair_clip_tunnel(full, cx=0.0, cy=0.0, wide=True)
    return _symmetrize_x(full)


def _c020_lgd_duty_belt_plate() -> mf.Manifold:
    """P04: Tall Vertical LGD Duty Belt Drop Shield Plate (38 x 68 mm) with cloud chevrons & flush stitch tunnels."""
    outer = _mirror_poly_L(np.array([
        [0.0, 34.0], [-14.0, 31.0], [-19.0, 18.0], [-17.0, -14.0], [-11.0, -26.0], [0.0, -34.0],
    ]))
    base = _bev_poly(outer, z_thick=6.2, bevel=1.2, name="chen_bplate")
    star = make_radial_star_mm(0.0, 4.0, 8, 12.0, 8.2, 4.6, z_base=3.0, z_skirt=5.8, z_valley=7.0, z_apex=9.2)
    bars = _bev_bar((-10.0, -14.0), (0.0, -22.0), width=3.2, z_thick=7.0, bevel=0.55) + _bev_bar((10.0, -14.0), (0.0, -22.0), width=3.2, z_thick=7.0, bevel=0.55) + _hex_bolt(0.0, 24.0, 2.2, 3.5, 7.2)
    full = clip_flat_back(base + star + bars, 0.0)
    full = apply_recessed_stitch_tunnel(full, cx=0.0, cy=14.0, bar_width=3.4, bar_thick=1.3, tunnel_w=2.4, tunnel_h=1.55, pocket_len=3.0, axis="y")
    full = apply_recessed_stitch_tunnel(full, cx=0.0, cy=-14.0, bar_width=3.4, bar_thick=1.3, tunnel_w=2.4, tunnel_h=1.55, pocket_len=3.0, axis="y")
    return _symmetrize_x(full)


def build_c020_spec() -> dict:
    return {
        "code": "C020", "slug": "Chen", "name": "Ch'en (Lungmen Guard Department)",
        "palette": ["#D8B24C", "#1E2842"],
        "plate_groups": [("main", "LGD Superintendent Gold Badges & Clasp", "#D8B24C", 1), ("accent", "Lungmen Tactical Navy Armor & Keepers", "#1E2842", 2)],
        "parts": [
            {"id": "H01", "slug": "Curved_LGD_DragonShield_Shoulder_Guard", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Uniform Shoulders", "mount": "2 pre-slotted 12mm underside elastic shoulder bridges", "plate_group": "accent", "builder": _c020_lgd_dragon_shoulder_guard},
            {"id": "H02", "slug": "LGD_Superintendent_Officer_Chest_Badge", "qty": 1, "hero": True, "symmetric": True, "zone": "Uniform Breast Badge", "mount": "Rear 28mm brooch bay + twin Ø8x2mm magnet pockets", "plate_group": "main", "builder": _c020_lgd_officer_chest_badge},
            {"id": "H03", "slug": "ChiXiao_Crimson_SwordKnot_Belt_Buckle", "qty": 1, "hero": True, "symmetric": True, "zone": "Duty Belt Centerpiece", "mount": "Twin beveled 32mm belt slots + rear Ø8x2mm magnet pocket", "plate_group": "main", "builder": _c020_chixiao_sword_knot_buckle},
            {"id": "P01", "slug": "LGD_Superintendent_Collar_Tabs", "qty": 2, "symmetric": True, "zone": "Uniform Collar Points", "mount": "Hidden rear click-in collar pinch-clip slot", "plate_group": "main", "builder": _c020_lgd_collar_tab},
            {"id": "P02", "slug": "Tactical_Cobra_Strap_Keepers", "qty": 4, "symmetric": True, "zone": "Duty Belt & Holster Straps", "mount": "Slip-on beveled 28mm strap tunnel", "plate_group": "accent", "builder": _c020_tactical_cobra_keeper},
            {"id": "P03", "slug": "Lungmen_Hairband_Clips", "qty": 2, "symmetric": True, "zone": "Twin-Tail Hair Ribbon Hardware", "mount": "Flush Z=0 MW_66 hair-clip pass-through tunnel", "plate_group": "main", "builder": _c020_lungmen_hairband_clip},
            {"id": "P04", "slug": "LGD_Duty_Belt_Armor_Plates", "qty": 2, "symmetric": True, "zone": "Duty Belt Side Plates", "mount": "Twin flush Z=0 recessed sew-in stitch tunnels", "plate_group": "accent", "builder": _c020_lgd_duty_belt_plate},
        ],
        "flagged": [
            {
                "name": "Curved Lungmen Dragon Horns",
                "print_qty": 2,
                "ref_file": "01_chen_wiki_wiki_Ch_en.jpg",
                "crop_frac": (0.30, 0.00, 0.78, 0.22),
                "reason": "Organic double-curved black-and-crimson Lungmen dragon horns require dedicated organic sculpting / head-band fitting rather than parametric hardware extrusion (Zero Tripo rule).",
            },
        ],
    }


# ===========================================================================
# C021 — Mostima (Laterano / Penguin Logistics — Floating Sankta Halo!)
# ===========================================================================
def _c021_mostima_fractured_sankta_halo() -> mf.Manifold:
    """
    H01: Floating Blue-Crystal Fractured Laterano Sankta Halo (~196 x 202 mm, <= 224 mm).
    100% bespoke fractured double-crescent crystal silhouette (totally distinct from C006 Exusiai & C007 Virtuosa!)
    with bottom-integrated reinforced Ø3.25 mm teardrop acrylic rod socket boss.
    """
    R = 82.0
    Z = 4.8
    bev = 0.82
    parts: list[mf.Manifold] = []

    # 1. Iconic Sweeping Fractured Outer Double-Crescent Arcs (C^2 sculpted ribbons tapering to crystal shards!)
    # Upper-right sweeping crescent (from +18 deg to +82 deg) & lower-right crescent (from -84 deg to -18 deg), mirrored L/R!
    def _crescent_arc(deg_a: float, deg_b: float, r_base: float, hw_max: float, r_flare: float, name: str) -> mf.Manifold:
        angs = np.linspace(math.radians(deg_a), math.radians(deg_b), 11)
        t = np.linspace(0.0, 1.0, len(angs))
        r_arr = r_base + r_flare * np.sin(t * math.pi)
        hw_arr = 1.6 + hw_max * np.power(np.sin(t * math.pi), 0.72)
        cL = np.column_stack([(r_arr - hw_arr) * np.cos(angs), (r_arr - hw_arr) * np.sin(angs)])
        cR = np.column_stack([(r_arr + hw_arr) * np.cos(angs), (r_arr + hw_arr) * np.sin(angs)])
        return clip_flat_back_mm(build_sculpted_ribbon_mm(
            cL, cR,
            prof_baroque_keel(z_foot=1.8, z_peak_fn=lambda s: Z + 1.8 * math.sin(s * math.pi), sharpness=0.72),
            n_s=52, n_u=20, z_base=-0.6, min_tip_w_mm=1.8, name=name,
        ))

    up_cres = _crescent_arc(12.0, 82.0, 0.87 * R, 5.2, 6.5, "mostima_up_c")
    lo_cres = _crescent_arc(-82.0, -14.0, 0.85 * R, 4.6, 5.0, "mostima_lo_c")
    parts.append(mirror_x_union(up_cres + lo_cres))

    # 2. Inner Continuous Structural Chrono Ring (tying all fractured crescents & crystal shards into 1 monolithic island!)
    parts.append(build_halo_ring_element(0.61 * R, 0.68 * R, Z, bev, n_seg=96))
    # Secondary broken inner chrono-arc accents
    parts.append(build_halo_ring_element(0.45 * R, 0.50 * R, Z - 0.3, bev * 0.85, n_seg=80, arc_gaps=[(64.0, 116.0), (244.0, 296.0)]))

    # 3. 10 Faceted Chrono-Crystal Shards & Structural Light-Struts bridging fractured gaps!
    for deg in (0.0, 32.0, 62.0, 118.0, 148.0, 180.0, 212.0, 242.0, 298.0, 328.0):
        rad = math.radians(deg)
        ca, sa = math.cos(rad), math.sin(rad)
        r_start = 0.46 * R if deg in (0.0, 32.0, 148.0, 180.0, 212.0, 328.0) else 0.63 * R
        r_end = 0.96 * R if deg in (0.0, 180.0) else 0.90 * R
        parts.append(_bev_bar((r_start * ca, r_start * sa), (r_end * ca, r_end * sa), width=3.8, z_thick=Z - 0.1, bevel=0.65, extend=0.8))
        # Faceted sapphire crystal shard floating at outer break / node!
        if deg in (0.0, 180.0):
            parts.append(_faceted_spike(0.64 * R, 1.02 * R, deg, half_w=6.2, z_thick=Z, z_peak=Z + 2.0))
        elif deg in (62.0, 118.0, 242.0, 298.0):
            parts.append(make_faceted_diamond_gem_mm(0.79 * R * ca, 0.79 * R * sa, 5.4, 8.8, z_base=0.0, z_girdle=Z - 0.2, z_apex=Z + 2.2, rot_deg=deg - 90.0))
        else:
            parts.append(make_domed_bead_mm(0.645 * R * ca, 0.645 * R * sa, 3.0, 3.0, z_base=0.0, z_foot=Z - 0.2, z_peak=Z + 1.5, n_ang=22, n_rad=8))

    # 4. Iconic Split-Crown Faceted Blue-Crystal Diamond hovering at 12 o'clock (+Y)
    parts.append(_bev_bar((0.0, 0.63 * R), (0.0, 0.98 * R), width=5.6, z_thick=Z + 0.2, bevel=0.75))
    parts.append(make_beveled_diamond_bezel_mm(0.0, 0.87 * R, 12.5, 18.0, 8.8, 12.8, 4.8, 7.2, z_base=0.0, z_skirt=2.4, z_ridge=Z + 1.8, z_groove=Z - 0.2))
    parts.append(make_faceted_diamond_gem_mm(0.0, 0.87 * R, 4.8, 7.2, z_base=2.0, z_girdle=Z + 0.6, z_apex=Z + 3.0))

    # 5. Bottom-integrated reinforced Ø3.25 mm teardrop rod socket boss anchored cleanly at -Y!
    y_attach = -0.84 * R
    parts.append(_bev_bar((0.0, -0.63 * R), (0.0, y_attach - 2.0), width=7.2, z_thick=Z + 0.4, bevel=0.8))
    parts.append(_bev_bar((-15.0, y_attach + 1.5), (15.0, y_attach + 1.5), width=5.8, z_thick=Z + 0.6, bevel=0.8))
    z_boss = 8.4
    y_bot = y_attach - 6.0
    y_top = y_bot + 17.0
    boss_pts = np.array([[-9.0, y_top], [-6.2, y_bot + 1.5], [-4.8, y_bot], [4.8, y_bot], [6.2, y_bot + 1.5], [9.0, y_top]], dtype=np.float64)
    parts.append(_bev_poly(boss_pts, z_thick=z_boss, bevel=1.3, name="mostima_rod_boss"))

    # Teardrop Ø3.25 mm horizontal bore along +Y (zero overhang sag!)
    r_rod = 1.625
    zc = 0.50 * z_boss
    ang_b = np.linspace(0.0, 2.0 * math.pi, 32, endpoint=False)
    bore_2d = []
    for a in ang_b:
        bx = r_rod * math.cos(a)
        bz = zc + r_rod * math.sin(a)
        if math.sin(a) > 0.72:
            bz = zc + r_rod + 0.22 * r_rod * (1.0 - abs(bx) / (0.72 * r_rod + 1e-6))
        bore_2d.append((bx, bz))
    bore = (
        mf.Manifold.extrude(mf.CrossSection([_ccw(np.asarray(bore_2d))]), 16.5)
        .rotate([90.0, 0.0, 0.0])
        .translate([0.0, y_bot + 14.5, 0.0])
    )
    cone = mf.Manifold.cylinder(2.2, r_rod + 0.9, r_rod, circular_segments=28).rotate([-90.0, 0.0, 0.0]).translate([0.0, y_bot - 0.5, zc])

    halo = clip_flat_back(union_all(parts) - (bore + cone), 0.0)
    bb = halo.bounding_box()
    max_xy = max(bb[3] - bb[0], bb[4] - bb[1])
    if max_xy > 222.0:
        s = 221.0 / max_xy
        halo = halo.scale([s, s, 1.0])
    return _symmetrize_x(halo)


def _c021_chrono_hourglass_brooch() -> mf.Manifold:
    """H02: Sculpted Chrono-Lock Hourglass Cloak Brooch (74 x 96 mm)."""
    # Sculpted baroque hourglass outer frame + twin C^2 chrono-scroll wings!
    outer = _mirror_poly_L(np.array([
        [0.0, 46.0], [-24.0, 44.0], [-30.0, 34.0], [-14.0, 8.0],
        [-10.0, 0.0], [-14.0, -8.0], [-30.0, -34.0], [-24.0, -44.0], [0.0, -46.0],
    ]))
    base = _bev_poly(outer, z_thick=6.4, bevel=1.4, name="mostima_hg_b")
    # Sweeping C^2 side chrono-arc scrolls embracing the pinched hourglass waist!
    arc_c = np.array([[18.0, 38.0], [34.0, 22.0], [32.0, 0.0], [34.0, -22.0], [18.0, -38.0]])
    aL, aR = _ribbon_pair_from_centerline(arc_c, np.array([3.2, 3.8, 4.2, 3.8, 3.2]))
    arcs = mirror_x_union(clip_flat_back_mm(build_sculpted_ribbon_mm(
        aL, aR, prof_concave_fluted_band(z_foot=2.4, z_rim_in=8.2, z_rim_out=8.4, z_floor=6.0),
        n_s=64, n_u=22, z_base=-0.5, name="mostima_hg_arc",
    )))
    # Top & bottom sculpted pyramidal sand-glass crystal chambers + central time-nexus star!
    bulb_up = make_beveled_diamond_bezel_mm(0.0, 22.0, 15.0, 16.5, 10.6, 11.8, 5.8, 6.8, z_base=2.2, z_skirt=5.4, z_ridge=9.6, z_groove=6.6) + make_faceted_diamond_gem_mm(0.0, 22.0, 5.6, 6.6, z_base=4.5, z_girdle=8.0, z_apex=11.0)
    bulb_dn = bulb_up.mirror([0.0, 1.0, 0.0])
    nexus = make_orthogonal_4pt_star_mm(0.0, 0.0, 24.0, 11.0, 11.0, 4.5, 4.5, z_base=2.5, z_skirt=5.8, z_valley=8.0, z_apex=11.6)
    beads = mirror_x_union(
        make_domed_bead_mm(25.0, 38.0, 2.8, 2.8, z_base=2.0, z_foot=6.2, z_peak=8.6, n_ang=22, n_rad=7)
        + make_domed_bead_mm(25.0, -38.0, 2.8, 2.8, z_base=2.0, z_foot=6.2, z_peak=8.6, n_ang=22, n_rad=7)
    )
    eye = make_jump_ring_eyelet(0.0, -49.0, outer_r=5.2, hole_r=2.4, z_base=0.0, z_top=4.6, bevel=0.7)
    full = clip_flat_back(base + arcs + bulb_up + bulb_dn + nexus + beads + eye, 0.0)
    full = add_flat_brooch_rig_mm(full, brooch_xy=(0.0, 0.0), brooch_len=28.0, magnets_xy=[(0.0, 20.0, 8.2), (0.0, -20.0, 8.2)])
    return _symmetrize_x(full)


def _c021_curved_hood_collar_clasp() -> mf.Manifold:
    """H03: Curved Deep-V Sweeping Cowl-Hood Collar Clasp (146 x 66 mm flat -> U-draped collar yoke)."""
    # Sweeping deep-V horseshoe cowl-collar drape wrapping the collarbone with an open upper neck bay!
    v_c = np.array([[-70.0, 24.0], [-44.0, 4.0], [-18.0, -12.0], [0.0, -16.0], [18.0, -12.0], [44.0, 4.0], [70.0, 24.0]])
    vL, vR = _ribbon_pair_from_centerline(v_c, np.array([5.5, 8.5, 10.5, 11.5, 10.5, 8.5, 5.5]))
    drape = clip_flat_back_mm(build_sculpted_ribbon_mm(
        vL, vR, prof_concave_fluted_band(z_foot=2.0, z_rim_in=6.8, z_rim_out=7.0, z_floor=5.0),
        n_s=84, n_u=24, z_base=-0.6, name="most_v_drape",
    ))
    # Secondary outer chrono-wing scroll arms sweeping downward from temple tips!
    w_c = np.array([[22.0, -16.0], [46.0, -6.0], [64.0, 10.0]])
    wL, wR = _ribbon_pair_from_centerline(w_c, np.array([3.6, 4.2, 2.4]))
    wings = mirror_x_union(clip_flat_back_mm(build_sculpted_ribbon_mm(
        wL, wR, prof_baroque_keel(z_foot=2.0, z_peak_fn=7.6, sharpness=0.66),
        n_s=44, n_u=18, z_base=-0.6, min_tip_w_mm=1.8, name="most_h_wing",
    )))
    # Central pointed chrono-keyhole pendant drop at V-apex (0, -16) extending down to -38!
    drop_pts = np.array([[0.0, -2.0], [-14.0, -16.0], [-9.0, -30.0], [0.0, -38.0], [9.0, -30.0], [14.0, -16.0]])
    drop_base = _bev_poly(drop_pts, z_thick=6.4, bevel=1.35, name="most_vdrop")
    bez = make_beveled_diamond_bezel_mm(0.0, -17.0, 12.0, 16.5, 8.4, 11.8, 4.6, 6.6, z_base=2.0, z_skirt=5.2, z_ridge=9.6, z_groove=6.6)
    gem = make_faceted_diamond_gem_mm(0.0, -17.0, 4.5, 6.4, z_base=4.2, z_girdle=7.8, z_apex=10.8)
    studs = mirror_x_union(
        make_domed_bead_mm(44.0, 4.0, 3.2, 3.2, z_base=2.0, z_foot=6.2, z_peak=8.8, n_ang=22, n_rad=8)
        + make_domed_bead_mm(64.0, 19.0, 2.8, 2.8, z_base=1.5, z_foot=5.8, z_peak=8.2, n_ang=20, n_rad=7)
    )
    flat = clip_flat_back_mm(drape + wings + drop_base + bez + gem + studs)
    brs = [_clean_bridge(-48.0, 7.0, 11.0, 2.8, 9.6, "y"), _clean_bridge(48.0, 7.0, 11.0, 2.8, 9.6, "y")]
    return apply_mw99_dome_wrap(flat + union_all(brs), r_horiz=76.0, r_vert=160.0, bridges=None, max_edge_mm=2.0)


def _c021_chrono_wing_shoulder_crest() -> mf.Manifold:
    """H04: Curved Pierced Openwork Split-Wing Laterano Chrono-Cloak Epaulet (132 x 92 mm flat -> feathered shoulder)."""
    # Sweeping upper concave-fluted cloak arch spanning X=-66..+66 mm with 3 radiating separated feather plumes below!
    arch_c = np.array([[-64.0, 14.0], [-42.0, 34.0], [-18.0, 42.0], [0.0, 45.0], [18.0, 42.0], [42.0, 34.0], [64.0, 14.0]])
    aL, aR = _ribbon_pair_from_centerline(arch_c, np.array([3.2, 6.4, 7.6, 8.6, 7.6, 6.4, 3.2]))
    arch = clip_flat_back_mm(build_sculpted_ribbon_mm(
        aL, aR, prof_concave_fluted_band(z_foot=2.0, z_rim_in=7.4, z_rim_out=7.6, z_floor=5.4),
        n_s=84, n_u=22, z_base=-0.6, name="most_arch",
    ))
    # 3 dramatic radiating separated C^2 chrono-wing feathers per side leaving open negative-space crescent bays!
    feathers_r: list[mf.Manifold] = []
    for f_pts, hws in [
        (np.array([[36.0, 32.0], [52.0, 12.0], [64.0, -14.0]]), np.array([4.6, 5.0, 1.8])),
        (np.array([[22.0, 34.0], [34.0, 4.0], [44.0, -30.0]]), np.array([4.8, 5.2, 1.8])),
        (np.array([[10.0, 32.0], [16.0, -4.0], [22.0, -44.0]]), np.array([4.4, 4.6, 1.8])),
    ]:
        fL, fR = _ribbon_pair_from_centerline(f_pts, hws)
        feathers_r.append(clip_flat_back_mm(build_sculpted_ribbon_mm(
            fL, fR, prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=lambda s: 8.2 - 2.2 * s),
            n_s=48, n_u=20, z_base=-0.6, min_tip_w_mm=1.8, name="most_f",
        )))
    # Lower horizontal chrono-key arc tying feathers into an open gothic key-slot window!
    tie_c = np.array([[16.0, -16.0], [34.0, -8.0], [52.0, -4.0]])
    tL, tR = _ribbon_pair_from_centerline(tie_c, np.array([3.2, 3.4, 2.8]))
    tie_r = clip_flat_back_mm(build_sculpted_ribbon_mm(
        tL, tR, prof_baroque_keel(z_foot=2.0, z_peak_fn=6.8, sharpness=0.60),
        n_s=36, n_u=16, z_base=-0.6, name="most_tie",
    ))
    # Central 4-pt Laterano star medallion perched at crown of the split-wing cloak arch!
    hub = _bev_poly(_reg_poly(8, 17.0, 19.0, 22.5), z_thick=6.0, bevel=1.3, name="most_sh_hub").translate([0.0, 22.0, 0.0])
    star = make_orthogonal_4pt_star_mm(0.0, 22.0, 18.0, 24.0, 22.0, 5.2, 5.2, z_base=2.6, z_skirt=5.6, z_valley=8.0, z_apex=11.4)
    gem = make_faceted_diamond_gem_mm(0.0, 22.0, 5.2, 7.6, z_base=5.4, z_girdle=9.2, z_apex=12.4)
    beads = mirror_x_union(make_domed_bead_mm(34.0, 32.0, 2.8, 2.8, z_base=2.0, z_foot=6.4, z_peak=8.8, n_ang=20, n_rad=7) + make_domed_bead_mm(34.0, -8.0, 2.6, 2.6, z_base=2.0, z_foot=5.8, z_peak=8.2, n_ang=20, n_rad=7))
    flat = clip_flat_back_mm(arch + mirror_x_union(union_all(feathers_r) + tie_r) + hub + star + gem + beads)
    brs = [_clean_bridge(-34.0, 31.0, 11.0, 2.8, 9.6, "y"), _clean_bridge(34.0, 31.0, 11.0, 2.8, 9.6, "y")]
    return apply_mw99_dome_wrap(flat + union_all(brs), r_horiz=76.0, r_vert=132.0, bridges=None, max_edge_mm=2.0)


def _c021_chrono_sash_medallion() -> mf.Manifold:
    """H05: Pierced Openwork Skeleton Clock-Gear & 4-Cardinal Crystal-Pointer Medallion (100 x 100 mm)."""
    # Hollow fluted outer skeleton-clock bezel ring (R_in=29, R_out=36 mm) with 4 open clockwork quadrants!
    ang = np.linspace(0.0, 2.0 * math.pi, 72, endpoint=False)
    r_in = np.column_stack([29.0 * np.cos(ang), 29.0 * np.sin(ang)])
    r_out = np.column_stack([36.5 * np.cos(ang), 36.5 * np.sin(ang)])
    outer_ring = clip_flat_back_mm(build_closed_ring_ribbon_mm(
        r_in, r_out, prof_concave_fluted_band(z_foot=2.0, z_rim_in=7.2, z_rim_out=7.4, z_floor=5.2),
        n_u=24, z_base=-0.4, name="most_sk_ring",
    ))
    # 4 protruding cardinal 12/3/6/9 sapphire crystal clock-pointer spires reaching R = 50 mm!
    spires = union_all([
        _faceted_spike(31.0, 50.0, deg, half_w=6.8, z_thick=6.2, z_peak=9.2)
        for deg in (0.0, 90.0, 180.0, 270.0)
    ])
    # 8 small Roman-hour gear teeth around the open clock ring + 4 gothic skeleton cross-spokes!
    hour_ticks = union_all([
        _cbox(5.6, 2.8, 5.4, bevel=0.55, cx=38.0, cy=0.0, z0=0.0).rotate([0.0, 0.0, deg])
        for deg in (30.0, 60.0, 120.0, 150.0, 210.0, 240.0, 300.0, 330.0)
    ])
    spokes = union_all([
        _bev_bar((0.0, 0.0), (33.0 * math.cos(math.radians(deg)), 33.0 * math.sin(math.radians(deg))), width=5.4, z_thick=6.2, bevel=0.95)
        for deg in (0.0, 90.0, 180.0, 270.0)
    ])
    # Twin symmetrical C^2 crescent chrono-arc hands weaving inside the open skeleton clock face!
    c_c = np.array([[10.0, 21.0], [21.0, 12.0], [23.0, 0.0], [21.0, -12.0], [10.0, -21.0]])
    cL, cR = _ribbon_pair_from_centerline(c_c, np.array([2.4, 3.2, 3.4, 3.2, 2.4]))
    arcs = mirror_x_union(clip_flat_back_mm(build_sculpted_ribbon_mm(
        cL, cR, prof_baroque_keel(z_foot=2.0, z_peak_fn=7.8, sharpness=0.66),
        n_s=52, n_u=20, z_base=-0.4, name="most_marc",
    )))
    # Solid central clockwork hub (R=17.5mm) cleanly housing rear 28mm brooch bay + twin Ø6x2mm magnets!
    hub = _bev_poly(_reg_poly(32, 17.5, 17.5), z_thick=6.4, bevel=1.2, name="most_hub")
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 12.0, 15.5, 8.4, 11.0, 4.6, 6.4, z_base=2.6, z_skirt=5.6, z_ridge=10.2, z_groove=6.8)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.5, 6.2, z_base=5.0, z_girdle=8.8, z_apex=12.0)
    full = clip_flat_back(outer_ring + spires + hour_ticks + spokes + arcs + hub + bez + gem, 0.0)
    full = add_flat_brooch_rig_mm(full, brooch_xy=(0.0, 0.0), brooch_len=26.0, magnets_xy=[(0.0, 10.5, 6.2), (0.0, -10.5, 6.2)])
    return _symmetrize_x(full)


def _c021_twin_key_charm() -> mf.Manifold:
    """P02: Ornate Black-Lock & White-Key Skeleton Key Charm (24 x 58 mm)."""
    # Quatrefoil beveled key bow + fluted shaft + geometric double-bit key teeth!
    bow = _ring_frame_poly(_reg_poly(8, 12.0, 12.0, 22.5), 4.2, 0.0, 2.2, 5.4, "key_bow").translate([0.0, 14.0, 0.0])
    shaft = _bev_bar((0.0, 4.0), (0.0, -25.0), width=5.0, z_thick=4.8, bevel=0.85)
    collar = _cbox(10.0, 4.2, 5.4, bevel=0.7, cx=0.0, cy=1.5, z0=0.0)
    bit1 = _cbox(16.0, 4.4, 4.6, bevel=0.7, cx=0.0, cy=-15.5, z0=0.0)
    bit2 = _cbox(12.0, 4.2, 4.6, bevel=0.7, cx=0.0, cy=-22.5, z0=0.0)
    gem = make_faceted_diamond_gem_mm(0.0, 14.0, 3.4, 3.4, z_base=0.0, z_girdle=3.4, z_apex=5.6) + _bev_bar((-10.0, 14.0), (10.0, 14.0), width=3.0, z_thick=4.2, bevel=0.55)
    eye = make_jump_ring_eyelet(0.0, 28.0, outer_r=4.6, hole_r=2.1, z_base=0.0, z_top=4.2, bevel=0.6)
    return _symmetrize_x(clip_flat_back(bow + shaft + collar + bit1 + bit2 + gem + eye, 0.0))


def _c021_chrono_cufflink() -> mf.Manifold:
    """P03: Elongated Gothic Hourglass-Diamond Laterano Chrono Cufflink (20 x 32 mm) with flush stitch tunnel."""
    outer = _mirror_poly_L(np.array([[0.0, 16.0], [-10.0, 8.0], [-7.5, 0.0], [-10.0, -8.0], [0.0, -16.0]]))
    base = _bev_poly(outer, z_thick=5.4, bevel=1.0, name="most_cuff")
    bay = mf.Manifold.cylinder(2.2, 6.2, 6.6, circular_segments=28).translate([0.0, 0.0, 4.1])
    h1 = _bev_bar((0.0, 0.0), (4.6, 3.6), width=2.0, z_thick=5.8, bevel=0.35, extend=0.4, z_base=3.4)
    h2 = _bev_bar((0.0, 0.0), (-3.2, 4.4), width=2.0, z_thick=5.8, bevel=0.35, extend=0.4, z_base=3.4)
    hub = make_domed_bead_mm(0.0, 0.0, 2.2, 2.2, z_base=3.4, z_foot=5.4, z_peak=6.8, n_ang=20, n_rad=7)
    full = clip_flat_back((base - bay) + h1 + h2 + hub, 0.0)
    full = apply_recessed_stitch_tunnel(full, cx=0.0, cy=0.0, bar_width=3.2, bar_thick=1.3, tunnel_w=2.4, tunnel_h=1.55, pocket_len=2.8, axis="x")
    return _ground(full, True)


def _c021_penguin_belt_clip() -> mf.Manifold:
    """P04: Penguin Logistics Courier Belt Clip (36 x 44 mm) with beveled 20mm webbing slot."""
    outer = _mirror_poly_L(np.array([[0.0, 22.0], [-14.0, 22.0], [-18.0, 14.0], [-18.0, -14.0], [-12.0, -22.0], [0.0, -22.0]]))
    base = _bev_poly(outer, z_thick=6.8, bevel=1.2, name="most_bclip")
    slot = _bev_slot(21.0, 6.2, 0.0, 6.8, flare=0.8, cx=0.0, cy=11.0)
    bay = _cbox(20.0, 14.0, 1.8, bevel=0.45, cx=0.0, cy=-7.0, z0=5.6)
    star = make_orthogonal_4pt_star_mm(0.0, -7.0, 7.5, 6.5, 6.5, 2.4, 2.4, z_base=4.4, z_skirt=5.6, z_valley=6.8, z_apex=8.2)
    return _symmetrize_x(clip_flat_back((base - slot - bay) + star, 0.0))


def build_c021_spec() -> dict:
    return {
        "code": "C021", "slug": "Mostima", "name": "Mostima (Laterano / Penguin Logistics)",
        "palette": ["#4AA4E8", "#262838"],
        "plate_groups": [("main", "Sapphire Chrono-Crystal Halo & Brooch", "#4AA4E8", 1), ("accent", "Laterano Obsidian Hardware & Headband Clip", "#262838", 2)],
        "parts": [
            {"id": "H01", "slug": "Floating_Fractured_Sankta_Halo", "qty": 1, "hero": True, "is_halo": True, "infill_override": "100%", "symmetric": True, "zone": "Head Floating Halo (<=224mm)", "mount": "Bottom-integrated Ø3.25mm teardrop acrylic rod socket", "plate_group": "main", "builder": _c021_mostima_fractured_sankta_halo},
            {"id": "H02", "slug": "ChronoLock_Hourglass_Cloak_Brooch", "qty": 1, "hero": True, "symmetric": True, "zone": "Cloak Chest Clasp", "mount": "Rear 28mm brooch bay + twin Ø8x2mm magnets + drop eyelet", "plate_group": "main", "builder": _c021_chrono_hourglass_brooch},
            {"id": "H03", "slug": "Curved_Hood_Collar_Clasp", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Hood Cowl Collar", "mount": "2 pre-slotted 12mm underside elastic collar bridges", "plate_group": "accent", "builder": _c021_curved_hood_collar_clasp},
            {"id": "H04", "slug": "Curved_ChronoWing_Shoulder_Crest", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Cloak Shoulders", "mount": "2 pre-slotted 12mm underside elastic shoulder bridges", "plate_group": "main", "builder": _c021_chrono_wing_shoulder_crest},
            {"id": "H05", "slug": "BlackLock_ChronoDial_Waist_Medallion", "qty": 1, "hero": True, "symmetric": True, "zone": "Waist Coat Sash", "mount": "Rear 26mm brooch bay + twin Ø6x2mm magnet pockets", "plate_group": "accent", "builder": _c021_chrono_sash_medallion},
            {"id": "P01", "slug": "Halo_Headband_Mount_Clip", "qty": 1, "infill_override": "100%", "shared_utility": True, "zone": "Wig Headband Adapter (Ø3mm rod)", "mount": "Snap-on 12mm headband C-clip + 12-deg Ø3.25mm rod tower", "plate_group": "accent", "builder": lambda: build_halo_headband_mount_clip(12.0, 2.8, 3.25, 12.0)},
            {"id": "P02", "slug": "BlackLock_WhiteKey_Charms", "qty": 2, "symmetric": True, "zone": "Cloak / Staff Key Pendants", "mount": "Reinforced top chain jump-ring eyelet", "plate_group": "main", "builder": _c021_twin_key_charm},
            {"id": "P03", "slug": "Laterano_Chrono_Cufflinks", "qty": 2, "symmetric": False, "zone": "Coat Cuffs", "mount": "Flush Z=0 recessed sew-in stitch tunnel", "plate_group": "accent", "builder": _c021_chrono_cufflink},
            {"id": "P04", "slug": "Penguin_Courier_Belt_Clips", "qty": 4, "symmetric": True, "zone": "Courier Coat & Bag Straps", "mount": "Beveled 21mm webbing strap slot", "plate_group": "accent", "builder": _c021_penguin_belt_clip},
        ],
    }


# ===========================================================================
# C022 — Thorns (Iberia — Rhodes Island)
# ===========================================================================
def _c022_sea_urchin_shoulder_clasp() -> mf.Manifold:
    """H01: Curved Open-Ray 10-Spike Iberian Destreza Sea-Urchin Shoulder Starburst (128 x 116 mm flat -> curved shoulder)."""
    # Dramatic spiky openwork sea-urchin silhouette (ZERO convex oval backing!)
    # Sculpted seamless C^2 fluted Destreza guard ring + 10 bold faceted spikes radiating far outward!
    ang_r = np.linspace(0.0, 2.0 * math.pi, 72, endpoint=False)
    r_in = np.column_stack([22.0 * np.cos(ang_r), 20.0 * np.sin(ang_r)])
    r_out = np.column_stack([31.0 * np.cos(ang_r), 28.0 * np.sin(ang_r)])
    ring = clip_flat_back_mm(build_closed_ring_ribbon_mm(
        r_in, r_out, prof_concave_fluted_band(z_foot=2.0, z_rim_in=7.0, z_rim_out=7.2, z_floor=5.0),
        n_u=24, z_base=-0.6, name="thorns_ring",
    ))
    # Central solid beveled core plate tying the spikes cleanly
    core = _bev_poly(_reg_poly(10, 25.0, 23.0, 90.0), z_thick=5.8, bevel=1.3, name="thorns_core")
    # 10 towering alternating long/short faceted sea-urchin spikes projecting out to R=58mm (packs x2 cleanly on 1 plate!)
    spikes = union_all([
        _faceted_spike(18.0, 58.0 if k % 2 == 0 else 43.0, 90.0 + k * 36.0, half_w=6.8 if k % 2 == 0 else 5.2, z_thick=5.8, z_peak=9.0 if k % 2 == 0 else 7.6)
        for k in range(10)
    ])
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 14.0, 14.0, 9.8, 9.8, 5.4, 5.4, z_base=2.2, z_skirt=5.8, z_ridge=10.6, z_groove=7.4)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.2, 5.2, z_base=4.8, z_girdle=9.0, z_apex=12.6)
    beads = union_all([
        make_domed_bead_mm(26.5 * math.cos(math.radians(90.0 + k * 36.0)), 24.0 * math.sin(math.radians(90.0 + k * 36.0)), 2.8, 2.8, z_base=2.5, z_foot=6.2, z_peak=8.8, n_ang=20, n_rad=7)
        for k in range(10)
    ])
    flat = clip_flat_back_mm(ring + core + spikes + bez + gem + beads)
    brs = [_clean_bridge(-18.0, 0.0, 11.0, 2.8, 9.6, "y"), _clean_bridge(18.0, 0.0, 11.0, 2.8, 9.6, "y")]
    return apply_mw99_dome_wrap(flat + union_all(brs), r_horiz=76.0, r_vert=128.0, bridges=None, max_edge_mm=2.0)


def _c022_alchemy_vial_waist_buckle() -> mf.Manifold:
    """H02: Open Tubular Destreza Alchemy Vial-Cage Waist Rack (132 x 58 mm) with 3 protruding 3D ampoule vials."""
    # Slim open tubular laboratory rack — ZERO solid rectangular backing! Rounded bottle bottoms & corked necks
    # protrude boldly above & below the twin curved brass clamp rails with open air gaps between all 3 vials!
    # 3 sculpted 3D full-height alchemy toxin ampoule vials (Y = -28..+29 mm) with solid flat-backed cradles!
    v_prof = np.array([
        [0.0, -26.0], [6.0, -26.0], [7.8, -22.0], [7.8, -4.0], [8.6, -2.2], [8.6, 2.2],
        [7.8, 4.0], [7.8, 15.0], [4.6, 19.0], [5.4, 21.0], [5.4, 24.5], [4.0, 27.5], [0.0, 27.5],
    ], dtype=np.float64)
    vial_unit = clip_flat_back(
        mf.Manifold.revolve(mf.CrossSection([_ccw(v_prof)]), circular_segments=32).rotate([-90.0, 0.0, 0.0]).translate([0.0, 0.0, 4.6]),
        0.0,
    )
    vials = union_all([vial_unit.translate([vx, 0.0, 0.0]) for vx in (-23.0, 0.0, 23.0)])

    # Twin slender C^2 concave-fluted brass clamping rails arching cleanly across all 3 vials at Y = ±11 mm!
    rail_c = np.array([[-48.0, 13.0], [-23.0, 11.5], [0.0, 10.5], [23.0, 11.5], [48.0, 13.0]])
    rL, rR = _ribbon_pair_from_centerline(rail_c, np.array([3.6, 4.2, 4.4, 4.2, 3.6]))
    rail_hi = clip_flat_back_mm(build_sculpted_ribbon_mm(
        rL, rR, prof_concave_fluted_band(z_foot=2.4, z_rim_in=14.4, z_rim_out=14.6, z_floor=12.0),
        n_s=72, n_u=22, z_base=-0.4, name="vial_rail_hi",
    ))
    rail_lo = rail_hi.mirror([0.0, 1.0, 0.0])
    # Slanted open stirrup belt-loop ears at X = ±45..66 mm!
    ear_outer = _ccw(np.array([
        [43.0, 17.5], [61.0, 14.0], [66.0, 0.0], [61.0, -14.0], [43.0, -17.5],
    ]))
    ear_r = _bev_poly(ear_outer, z_thick=7.4, bevel=1.3, name="vial_ear") - _bev_slot(7.6, 22.0, 0.0, 7.6, flare=0.8, cx=54.0, cy=0.0)
    ears = mirror_x_union(ear_r)
    bolts = mirror_x_union(_hex_bolt(45.5, 11.5, 2.3, 4.5, 11.0) + _hex_bolt(45.5, -11.5, 2.3, 4.5, 11.0) + _hex_bolt(62.5, 0.0, 2.3, 4.0, 8.2))
    full = clip_flat_back(vials + rail_hi + rail_lo + ears + bolts, 0.0)
    full = apply_magnet_pocket(full, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _symmetrize_x(full)


def _c022_seasalt_diamond_collar_brooch() -> mf.Manifold:
    """H03: Spiky Asymmetric Openwork Iberian Halite Crystal-Cluster Collar Brooch (70 x 108 mm, asymmetric)."""
    # Pierced openwork Destreza thorn-ring frame (R_in=15, R_out=22.5 mm) pierced by 7 jagged asymmetric halite crystal spires!
    ang = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
    r_in = np.column_stack([15.5 * np.cos(ang), 19.5 * np.sin(ang)])
    r_out = np.column_stack([22.5 * np.cos(ang), 26.5 * np.sin(ang)])
    ring = clip_flat_back_mm(build_closed_ring_ribbon_mm(
        r_in, r_out, prof_concave_fluted_band(z_foot=2.0, z_rim_in=7.2, z_rim_out=7.4, z_floor=5.2),
        n_u=22, z_base=-0.4, name="thorns_c_ring",
    ))
    # Central solid crystal matrix hub housing brooch bay + magnets cleanly (offset to preserve open ring voids!)
    hub = _bev_poly(_reg_poly(6, 15.0, 19.0, 90.0), z_thick=6.0, bevel=1.2, name="thorns_c_hub")

    def _halite_spire(cx: float, cy: float, w_c: float, h_c: float, rot_deg: float, z_pk: float) -> mf.Manifold:
        p0 = _ccw(np.array([
            [0.0, h_c], [-0.5 * w_c, 0.66 * h_c], [-0.46 * w_c, -0.18 * h_c],
            [0.0, -0.32 * h_c], [0.46 * w_c, -0.18 * h_c], [0.5 * w_c, 0.66 * h_c],
        ], dtype=np.float64))
        pt = _ccw(np.array([
            [0.0, 0.85 * h_c], [-0.22 * w_c, 0.60 * h_c], [-0.20 * w_c, -0.08 * h_c],
            [0.0, -0.16 * h_c], [0.20 * w_c, -0.08 * h_c], [0.22 * w_c, 0.60 * h_c],
        ], dtype=np.float64))
        m = make_prism_from_rings([p0, p0, pt], [0.0, 3.2, z_pk], close_bot_pt=[0.0, 0.25 * h_c, 0.0], close_top_pt=[0.0, 0.30 * h_c, z_pk + 1.0], name="halite")
        return m.rotate([0.0, 0.0, rot_deg]).translate([cx, cy, 0.0])

    # 7 jagged asymmetric faceted Iberian sea-salt crystal prisms erupting boldly outward up to Y=+56 / -52 mm!
    crystals = union_all([
        _halite_spire(0.0, 4.0, 14.5, 52.0, -8.0, 10.6),
        _halite_spire(-4.0, -6.0, 13.0, 46.0, 168.0, 9.8),
        _halite_spire(8.0, 8.0, 11.5, 38.0, -44.0, 9.2),
        _halite_spire(-9.0, 6.0, 11.0, 34.0, 34.0, 8.8),
        _halite_spire(10.0, -8.0, 10.5, 34.0, -132.0, 8.6),
        _halite_spire(-10.0, -10.0, 9.8, 30.0, 128.0, 8.2),
        _halite_spire(12.0, 2.0, 9.0, 26.0, -82.0, 8.0),
    ])
    # Winding C^2 Destreza thorny vine ribbon curling asymmetrically around the crystal cluster!
    th_c = np.array([[-24.0, -22.0], [-20.0, 6.0], [-4.0, 26.0], [20.0, 18.0], [26.0, -12.0]])
    tL, tR = _ribbon_pair_from_centerline(th_c, np.array([2.2, 3.2, 3.6, 3.2, 2.0]))
    vine = clip_flat_back_mm(build_sculpted_ribbon_mm(
        tL, tR, prof_acanthus_blade(z_foot_L=2.2, z_foot_R=2.2, z_peak_fn=8.8),
        n_s=64, n_u=20, z_base=-0.4, min_tip_w_mm=1.6, name="thorns_vine",
    ))
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.4, 9.8, z_base=5.0, z_girdle=9.4, z_apex=13.2, rot_deg=-8.0)
    full = clip_flat_back(ring + hub + crystals + vine + gem, 0.0)
    full = add_flat_brooch_rig_mm(full, brooch_xy=(0.0, 0.0), brooch_len=24.0, magnets_xy=[(0.0, 14.0, 6.2), (0.0, -14.0, 6.2)])
    return _ground(full, True)


def _c022_leather_belt_dring() -> mf.Manifold:
    """P01: Heavy Iberian Octagonal Belt D-Ring (38 x 35 mm)."""
    outer = _mirror_poly_L(np.array([[0.0, 17.5], [-16.0, 17.5], [-19.0, 8.0], [-19.0, -6.0], [-11.0, -17.5], [0.0, -17.5]]))
    base = _bev_poly(outer, z_thick=6.6, bevel=1.2, name="thorns_dring")
    cut = _bev_slot(24.0, 17.0, 0.0, 6.6, flare=0.85, cx=0.0, cy=1.5)
    spike = make_faceted_diamond_gem_mm(0.0, -13.5, 4.4, 3.2, z_base=3.0, z_girdle=6.4, z_apex=8.2)
    return _symmetrize_x(clip_flat_back((base - cut) + spike, 0.0))


def _c022_fencer_cuff_clasp() -> mf.Manifold:
    """P02: Tapered Iberian Fencer Cuff Clasp (46 x 22 mm) with 3 spine thorns & flush stitch tunnel."""
    outer = _mirror_poly_L(np.array([[0.0, 11.0], [-16.0, 9.5], [-23.0, 0.0], [-16.0, -9.5], [0.0, -11.0]]))
    base = _bev_poly(outer, z_thick=5.4, bevel=1.0, name="thorns_cuff")
    thorns = union_all([make_faceted_diamond_gem_mm(tx, 0.0, 4.2, 5.8, z_base=2.5, z_girdle=5.2, z_apex=8.0) for tx in (-11.0, 0.0, 11.0)])
    full = clip_flat_back(base + thorns, 0.0)
    full = apply_recessed_stitch_tunnel(full, cx=0.0, cy=0.0, bar_width=3.6, bar_thick=1.35, tunnel_w=2.6, tunnel_h=1.6, pocket_len=3.2, axis="x")
    return _symmetrize_x(full)


def _c022_sea_urchin_stud() -> mf.Manifold:
    """P03: 6-Spike Faceted Sea-Urchin Coat Stud (19 x 19 mm) with flush stitch tunnel."""
    star = make_radial_star_mm(0.0, 0.0, 6, 9.5, 9.5, 5.2, z_base=0.0, z_skirt=2.4, z_valley=4.6, z_apex=8.0, phase_deg=90.0)
    full = clip_flat_back(star, 0.0)
    full = apply_recessed_stitch_tunnel(full, cx=0.0, cy=0.0, bar_width=2.8, bar_thick=1.25, tunnel_w=2.2, tunnel_h=1.45, pocket_len=2.2, axis="x")
    return _symmetrize_x(full)


def _c022_destreza_sash_plaque() -> mf.Manifold:
    """P04: Bold Iberian Pointed-Lozenge Waist Sash Armor Plaque (78 x 44 mm) with flush stitch tunnels."""
    outer = _mirror_poly_L(np.array([[0.0, 22.0], [-22.0, 17.0], [-39.0, 0.0], [-22.0, -17.0], [0.0, -22.0]]))
    base = _bev_poly(outer, z_thick=6.4, bevel=1.25, name="thorns_sash")
    star = make_radial_star_mm(0.0, 0.0, 6, 16.5, 11.5, 6.2, z_base=3.0, z_skirt=5.8, z_valley=7.4, z_apex=10.2, phase_deg=90.0)
    rivs = mirror_x_union(make_domed_bead_mm(25.0, 0.0, 3.0, 3.0, z_base=2.5, z_foot=6.2, z_peak=8.6, n_ang=20, n_rad=7))
    full = clip_flat_back(base + star + rivs, 0.0)
    full = apply_recessed_stitch_tunnel(full, cx=-18.0, cy=0.0, bar_width=3.4, bar_thick=1.3, tunnel_w=2.4, tunnel_h=1.55, pocket_len=3.0, axis="x")
    full = apply_recessed_stitch_tunnel(full, cx=18.0, cy=0.0, bar_width=3.4, bar_thick=1.3, tunnel_w=2.4, tunnel_h=1.55, pocket_len=3.0, axis="x")
    return _symmetrize_x(full)


def _c022_destreza_rapier_sash_clasp() -> mf.Manifold:
    """H04: Pierced Iberian Destreza Swept-Hilt Rapier Guard Sash Clasp (122 x 48 mm)."""
    # Dramatic swept-hilt fencer rapier knuckle-bow & quillions (pierced crescent basket-hilt silhouette!)
    bow_hi = np.array([[-58.0, 2.0], [-36.0, 18.0], [-14.0, 22.0], [14.0, 22.0], [36.0, 18.0], [58.0, 2.0]])
    bL, bR = _ribbon_pair_from_centerline(bow_hi, np.array([2.4, 3.8, 4.2, 4.2, 3.8, 2.4]))
    knuckle_hi = clip_flat_back_mm(build_sculpted_ribbon_mm(
        bL, bR, prof_concave_fluted_band(z_foot=2.0, z_rim_in=7.6, z_rim_out=7.8, z_floor=5.6),
        n_s=72, n_u=22, z_base=-0.4, name="thorns_rap_hi",
    ))
    # Lower swept parrying quillion bar curving sharply down to twin needle-tips at (±56, -16 mm)!
    q_c = np.array([[-56.0, -14.0], [-32.0, -8.0], [0.0, -4.0], [32.0, -8.0], [56.0, -14.0]])
    qL, qR = _ribbon_pair_from_centerline(q_c, np.array([2.2, 3.6, 4.4, 3.6, 2.2]))
    quillion = clip_flat_back_mm(build_sculpted_ribbon_mm(
        qL, qR, prof_baroque_keel(z_foot=2.0, z_peak_fn=7.8, sharpness=0.72),
        n_s=64, n_u=20, z_base=-0.4, name="thorns_rap_q",
    ))
    struts = mirror_x_union(
        _bev_bar((28.0, 17.0), (24.0, -8.0), width=4.6, z_thick=5.8, bevel=0.8)
        + _faceted_spike(-3.0, 18.0, -48.0, half_w=4.4, z_thick=5.6, z_peak=8.2).translate([24.0, -8.0, 0.0])
    )
    # Central solid Destreza shield boss (36 x 34 mm) housing rear 26mm brooch bay + twin Ø6x2mm magnets!
    hub = _bev_poly(_reg_poly(6, 17.0, 19.0, 90.0), z_thick=6.4, bevel=1.3, name="thorns_rap_hub").translate([0.0, 4.0, 0.0])
    star = make_radial_star_mm(0.0, 4.0, 6, 19.0, 13.0, 7.2, z_base=2.8, z_skirt=5.8, z_valley=7.6, z_apex=10.8, phase_deg=90.0)
    gem = make_faceted_diamond_gem_mm(0.0, 4.0, 4.8, 7.4, z_base=5.4, z_girdle=9.0, z_apex=12.4)
    beads = mirror_x_union(make_domed_bead_mm(34.0, 16.0, 2.6, 2.6, z_base=2.2, z_foot=6.0, z_peak=8.4, n_ang=20, n_rad=7) + make_domed_bead_mm(54.0, 2.0, 2.4, 2.4, z_base=1.8, z_foot=5.2, z_peak=7.6, n_ang=18, n_rad=6))
    full = clip_flat_back(knuckle_hi + quillion + struts + hub + star + gem + beads, 0.0)
    full = add_flat_brooch_rig_mm(full, brooch_xy=(0.0, 4.0), brooch_len=24.0, magnets_xy=[(0.0, 15.0, 6.2), (0.0, -6.5, 6.2)])
    return _symmetrize_x(full)


def build_c022_spec() -> dict:
    return {
        "code": "C022", "slug": "Thorns", "name": "Thorns (Iberia - Rhodes Island)",
        "palette": ["#D6B85A", "#282C34"],
        "plate_groups": [("main", "Iberian Destreza Brass & Alchemy Hardware", "#D6B85A", 1), ("accent", "Sea-Urchin Charcoal Straps & Studs", "#282C34", 2)],
        "parts": [
            {"id": "H01", "slug": "Curved_Destreza_SeaUrchin_Shoulder_Clasp", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Coat Shoulders", "mount": "2 pre-slotted 12mm underside elastic shoulder bridges", "plate_group": "main", "builder": _c022_sea_urchin_shoulder_clasp},
            {"id": "H02", "slug": "Alchemy_VialRack_Waist_Buckle", "qty": 1, "hero": True, "symmetric": True, "zone": "Waist Alchemy Harness", "mount": "Twin beveled 22mm stirrup belt slots + rear Ø8x2mm magnet pocket", "plate_group": "accent", "builder": _c022_alchemy_vial_waist_buckle},
            {"id": "H03", "slug": "SeaSalt_Diamond_Collar_Brooch", "qty": 1, "hero": True, "symmetric": False, "zone": "Coat Collar Centerpiece", "mount": "Rear 24mm brooch bay + twin Ø6x2mm magnet pockets", "plate_group": "accent", "builder": _c022_seasalt_diamond_collar_brooch},
            {"id": "H04", "slug": "Destreza_Rapier_Guard_Sash_Clasp", "qty": 1, "hero": True, "symmetric": True, "zone": "Coat Chest Sash Clasp", "mount": "Rear 24mm brooch bay + twin Ø6x2mm magnet pockets", "plate_group": "main", "builder": _c022_destreza_rapier_sash_clasp},
            {"id": "P01", "slug": "Tactical_Leather_Belt_DRings", "qty": 4, "symmetric": True, "zone": "Waist & Thigh Leather Belts", "mount": "Beveled 24mm flat strap bar + open D-ring", "plate_group": "accent", "builder": _c022_leather_belt_dring},
            {"id": "P02", "slug": "Iberian_Fencer_Cuff_Clasps", "qty": 2, "symmetric": True, "zone": "Coat Sleeve Cuffs", "mount": "Flush Z=0 recessed sew-in stitch tunnel", "plate_group": "main", "builder": _c022_fencer_cuff_clasp},
            {"id": "P03", "slug": "SeaUrchin_Geometric_Studs", "qty": 8, "symmetric": True, "zone": "Coat Trim & Belt Studs", "mount": "Flush Z=0 recessed sew-in stitch tunnel", "plate_group": "accent", "builder": _c022_sea_urchin_stud},
            {"id": "P04", "slug": "Destreza_Waist_Sash_Plaques", "qty": 2, "symmetric": True, "zone": "Coat Waist Sash Armor", "mount": "Twin flush Z=0 recessed sew-in stitch tunnels", "plate_group": "accent", "builder": _c022_destreza_sash_plaque},
        ],
    }


# ===========================================================================
# C023 — Nearl the Radiant Knight (Kazimierz)
# ===========================================================================
def _c023_radiant_knight_pauldron() -> mf.Manifold:
    """H01: Curved Pierced Flared-Wing Kazimierz Radiant-Sun Knight Pauldron (164 x 122 mm flat -> horned-crown winged pauldron)."""
    # Dramatic horned-crown Pegasus wing-lame silhouette: deep upper collar U-notch down to (0, +18) flanked by
    # tall soaring lance-wing shoulders at (±46, +62 mm), sweeping out to notched wingtips (±82 mm) & piercing feather slits!
    # NOTE: _bev_poly top = z_base + z_thick! Thin crisp lames (tops 3.8 / 4.8 / 5.8 mm) keep vol <= 56 cm3 & relief +6 mm proud!
    outer = _subdiv_poly(_mirror_poly_L(np.array([
        [0.0, 18.0], [-18.0, 28.0], [-44.0, 58.0], [-74.0, 40.0],
        [-80.0, 14.0], [-62.0, -4.0], [-72.0, -22.0], [-48.0, -34.0],
        [-44.0, -46.0], [-20.0, -50.0], [0.0, -64.0],
    ])), 2.6)
    lame1 = _bev_poly(outer, z_thick=3.8, bevel=1.1, z_base=0.0, name="nearl_l1")  # Top = 3.8 mm

    # Mid articulated notched Pegasus-wing lame (star-shaped around centroid -> 0 self-intersections, top = 4.8 mm!)
    lame2_p = _subdiv_poly(_mirror_poly_L(np.array([
        [0.0, 16.0], [-16.0, 24.0], [-38.0, 46.0], [-64.0, 26.0],
        [-50.0, 2.0], [-54.0, -14.0], [-26.0, -24.0], [0.0, -36.0],
    ])), 2.6)
    lame2 = _bev_poly(lame2_p, z_thick=4.0, bevel=1.1, z_base=0.8, name="nearl_l2")  # Top = 4.8 mm

    # Upper articulated crown wing-lame (star-shaped around centroid -> 0 self-intersections, top = 5.8 mm!)
    lame3_p = _subdiv_poly(_mirror_poly_L(np.array([
        [0.0, 14.0], [-14.0, 20.0], [-28.0, 32.0], [-42.0, 14.0],
        [-26.0, -4.0], [0.0, -16.0],
    ])), 2.6)
    lame3 = _bev_poly(lame3_p, z_thick=4.2, bevel=1.1, z_base=1.6, name="nearl_l3")  # Top = 5.8 mm

    # 4 crisp closed pierced gothic feather-vent windows strictly inside solid wing lames (0 edge grazing, ultra-lightweight!)
    wing_slits = mirror_x_union(
        _bev_slot(18.0, 9.5, 0.0, 8.0, flare=0.65, cx=46.0, cy=28.0).rotate([0.0, 0.0, -28.0])
        + _bev_slot(20.0, 10.0, 0.0, 8.0, flare=0.65, cx=38.0, cy=-18.0).rotate([0.0, 0.0, 20.0])
    )
    lames = (lame1 + lame2 + lame3) - wing_slits

    # 3 proud C^2 gilded Pegasus wing-feathers sweeping boldly ABOVE every stepped lame (feet sunk 0.4mm below lame tops -> zero coplanar creases!)
    w1_c = np.array([[10.0, 18.0], [28.0, 34.0], [44.0, 52.0], [70.0, 36.0]])
    w1L, w1R = _ribbon_pair_from_centerline(w1_c, np.array([3.4, 4.4, 4.2, 2.2]))
    wing1 = clip_flat_back_mm(build_sculpted_ribbon_mm(
        w1L, w1R, prof_acanthus_blade(z_foot_L=4.4, z_foot_R=4.4, z_peak_fn=lambda s: 10.6 - 2.4 * s),
        n_s=56, n_u=20, z_base=1.8, min_tip_w_mm=1.8, name="nearl_w1",
    ))
    w2_c = np.array([[14.0, 2.0], [38.0, 8.0], [58.0, 10.0], [74.0, 13.0]])
    w2L, w2R = _ribbon_pair_from_centerline(w2_c, np.array([3.2, 3.8, 3.6, 2.0]))
    wing2 = clip_flat_back_mm(build_sculpted_ribbon_mm(
        w2L, w2R, prof_acanthus_blade(z_foot_L=3.4, z_foot_R=3.4, z_peak_fn=lambda s: 9.2 - 2.2 * s),
        n_s=48, n_u=18, z_base=1.4, min_tip_w_mm=1.8, name="nearl_w2",
    ))
    w3_c = np.array([[8.0, -32.0], [24.0, -40.0], [42.0, -44.0]])
    w3L, w3R = _ribbon_pair_from_centerline(w3_c, np.array([3.2, 3.6, 1.8]))
    wing3 = clip_flat_back_mm(build_sculpted_ribbon_mm(
        w3L, w3R, prof_concave_fluted_band(z_foot=2.6, z_rim_in=7.8, z_rim_out=8.0, z_floor=5.6),
        n_s=44, n_u=18, z_base=0.8, name="nearl_w3",
    ))
    wings = mirror_x_union(wing1 + wing2 + wing3)

    # Towering proud 8-ray faceted Kazimierz Radiant-Sun apex crest (+6.4 mm above lame3!) + solar gem + crisp rivets!
    sun = make_radial_star_mm(0.0, 0.0, 8, 22.0, 14.5, 8.0, z_base=3.4, z_skirt=6.6, z_valley=9.0, z_apex=12.4)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.4, 7.2, z_base=7.4, z_girdle=10.8, z_apex=14.0)
    rivs = mirror_x_union(
        make_domed_bead_mm(24.0, 18.0, 2.8, 2.8, z_base=3.0, z_foot=5.8, z_peak=8.6, n_ang=20, n_rad=7)
        + make_domed_bead_mm(58.0, -18.0, 2.8, 2.8, z_base=2.5, z_foot=4.8, z_peak=7.6, n_ang=20, n_rad=7)
        + make_domed_bead_mm(16.0, -46.0, 2.8, 2.8, z_base=1.8, z_foot=3.8, z_peak=6.6, n_ang=20, n_rad=7)
        + make_domed_bead_mm(42.0, 46.0, 2.6, 2.6, z_base=2.5, z_foot=4.8, z_peak=7.6, n_ang=20, n_rad=7)
    )
    flat = clip_flat_back_mm(lames + wings + sun + gem + rivs)
    brs = [_clean_bridge(-24.0, 0.0, 14.0, 2.8, 10.5, "y"), _clean_bridge(24.0, 0.0, 14.0, 2.8, 10.5, "y")]
    return apply_mw99_dome_wrap(flat + union_all(brs), r_horiz=70.0, r_vert=112.0, bridges=None, max_edge_mm=1.85)


def _c023_pegasus_sun_gorget_brooch() -> mf.Manifold:
    """H02: Bold 12-Ray Pegasus Sun-Crest Chest Gorget Brooch (94 x 86 mm)."""
    # Dramatic 12-ray alternating long/short Radiant Sunburst backing!
    sun = make_radial_star_mm(0.0, 4.0, 12, 42.0, 31.0, 20.0, z_base=0.0, z_skirt=2.6, z_valley=5.6, z_apex=8.6, phase_deg=90.0)
    # Central solid disc reinforcement backing the rear brooch bay cleanly
    hub = mf.Manifold.cylinder(5.8, 22.0, 20.5, circular_segments=48).translate([0.0, 4.0, 0.0])

    # Sweeping C^2 sculpted Pegasus twin-wing filigree embracing the lower sunburst!
    w1_c = np.array([[6.0, -14.0], [24.0, -18.0], [42.0, -4.0], [46.0, 18.0]])
    w1L, w1R = _ribbon_pair_from_centerline(w1_c, np.array([4.4, 5.2, 4.4, 2.0]))
    pw1 = clip_flat_back_mm(build_sculpted_ribbon_mm(
        w1L, w1R, prof_acanthus_blade(z_foot_L=2.6, z_foot_R=2.6, z_peak_fn=lambda s: 9.8 - 2.4 * s),
        n_s=56, n_u=22, z_base=-0.4, min_tip_w_mm=1.8, name="nearl_pw1",
    ))
    w2_c = np.array([[8.0, -24.0], [26.0, -26.0], [38.0, -14.0]])
    w2L, w2R = _ribbon_pair_from_centerline(w2_c, np.array([3.6, 4.0, 1.8]))
    pw2 = clip_flat_back_mm(build_sculpted_ribbon_mm(
        w2L, w2R, prof_baroque_keel(z_foot=2.4, z_peak_fn=lambda s: 8.6 - 2.0 * s, sharpness=0.62),
        n_s=44, n_u=18, z_base=-0.4, min_tip_w_mm=1.6, name="nearl_pw2",
    ))
    wings = mirror_x_union(pw1 + pw2)
    bez = make_beveled_diamond_bezel_mm(0.0, 4.0, 15.0, 18.5, 10.6, 13.4, 6.0, 7.8, z_base=2.0, z_skirt=5.6, z_ridge=10.6, z_groove=7.2)
    gem = make_faceted_diamond_gem_mm(0.0, 4.0, 5.8, 7.6, z_base=4.8, z_girdle=9.0, z_apex=12.4)
    pearls = union_all([
        make_domed_bead_mm(22.0 * math.cos(math.radians(a)), 4.0 + 22.0 * math.sin(math.radians(a)), 2.5, 2.5, z_base=2.5, z_foot=6.4, z_peak=8.8, n_ang=20, n_rad=7)
        for a in range(0, 360, 45)
    ])
    full = clip_flat_back(sun + hub + wings + bez + gem + pearls, 0.0)
    full = add_flat_brooch_rig_mm(full, brooch_xy=(0.0, 4.0), brooch_len=30.0, magnets_xy=[(0.0, 17.0, 8.2), (0.0, -9.0, 8.2)])
    return _symmetrize_x(full)


def _c023_tournament_greave_plaque() -> mf.Manifold:
    """H03: Curved Winged Gothic Tournament Knee-Cop Poleyn (132 x 116 mm flat -> compact winged hourglass knee armor)."""
    # Dramatic pinched hourglass Gothic poleyn (±19 mm waist, ±66 mm flared scalloped knee-wings, ±58 mm lance tips — nests x2 cleanly on 1 plate!)
    outer = _subdiv_poly(_mirror_poly_L(np.array([
        [0.0, 58.0], [-16.0, 40.0], [-19.0, 22.0], [-49.0, 19.0],
        [-66.0, 9.0], [-58.0, 0.0], [-66.0, -9.0], [-49.0, -19.0],
        [-19.0, -22.0], [-16.0, -40.0], [0.0, -58.0],
    ])), 2.6)
    base = _bev_poly(outer, z_thick=5.8, bevel=1.4, name="nearl_greave")
    # Enlarged pierced gothic armor-vent cutouts centered inside each lateral knee-fan wing!
    wing_vents = mirror_x_union(_bev_slot(20.0, 14.0, 0.0, 6.2, flare=0.8, cx=40.0, cy=0.0))
    body = base - wing_vents

    # Sweeping C^2 gilded lateral knee-wing fan flutes + upper/lower gothic cuisse borders!
    b_c = np.array([[7.0, 44.0], [16.0, 22.0], [44.0, 15.0], [60.0, 7.0]])
    bL, bR = _ribbon_pair_from_centerline(b_c, np.array([2.6, 3.4, 3.6, 2.2]))
    b_quad = clip_flat_back_mm(build_sculpted_ribbon_mm(
        bL, bR, prof_concave_fluted_band(z_foot=4.0, z_rim_in=8.8, z_rim_out=9.0, z_floor=6.6),
        n_s=52, n_u=20, z_base=1.0, name="nearl_gr_b",
    ))
    borders = mirror_x_union(b_quad + b_quad.mirror([0.0, 1.0, 0.0]))
    # Sharp vertical dorsal knight-lance keel spine running full 106mm height + proud sunburst knee boss!
    k_c = np.array([[0.0, 52.0], [0.0, 16.0], [0.0, -16.0], [0.0, -52.0]])
    kL, kR = _ribbon_pair_from_centerline(k_c, np.array([2.2, 6.4, 6.4, 2.2]))
    keel = clip_flat_back_mm(build_sculpted_ribbon_mm(
        kL, kR, prof_baroque_keel(z_foot=4.2, z_peak_fn=lambda s: 10.2 + 2.4 * math.sin(s * math.pi), sharpness=0.78),
        n_s=56, n_u=20, z_base=1.0, min_tip_w_mm=2.2, name="nearl_keel",
    ))
    sun = make_radial_star_mm(0.0, 0.0, 8, 20.5, 13.0, 7.6, z_base=3.0, z_skirt=6.2, z_valley=8.4, z_apex=12.2)
    rivs = mirror_x_union(
        make_domed_bead_mm(56.0, 0.0, 2.6, 2.6, z_base=2.5, z_foot=5.8, z_peak=8.4, n_ang=20, n_rad=7)
        + make_domed_bead_mm(12.0, 33.0, 2.5, 2.5, z_base=2.5, z_foot=5.8, z_peak=8.4, n_ang=20, n_rad=7)
        + make_domed_bead_mm(12.0, -33.0, 2.5, 2.5, z_base=2.5, z_foot=5.8, z_peak=8.4, n_ang=20, n_rad=7)
    )
    flat = clip_flat_back_mm(body + borders + keel + sun + rivs)
    brs = [_clean_bridge(0.0, 23.0, 14.0, 2.8, 10.5, "x"), _clean_bridge(0.0, -23.0, 14.0, 2.8, 10.5, "x")]
    return apply_mw99_dome_wrap(flat + union_all(brs), r_horiz=50.0, r_vert=140.0, bridges=None, max_edge_mm=2.2)


def _c023_knightly_cape_wing_clasp() -> mf.Manifold:
    """P01: Feathered Pegasus-Wing Cloak Clasp (54 x 32 mm) with collar clip slot + magnet."""
    outer = _mirror_poly_L(np.array([
        [0.0, 16.0], [-14.0, 13.0], [-27.0, 15.0], [-24.0, 3.0],
        [-27.0, -6.0], [-16.0, -14.0], [0.0, -16.0],
    ]))
    base = _bev_poly(outer, z_thick=5.8, bevel=1.1, name="nearl_cape")
    plumes = mirror_x_union(
        _bev_bar((6.0, 6.0), (22.0, 10.0), width=3.4, z_thick=6.8, bevel=0.6)
        + _bev_bar((6.0, -2.0), (21.0, -4.0), width=3.2, z_thick=6.6, bevel=0.6)
    )
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.4, 7.6, z_base=2.8, z_girdle=5.8, z_apex=8.6)
    full = clip_flat_back(base + plumes + gem, 0.0)
    full = apply_click_in_clip_slot(full, cx=0.0, cy=2.0, tang_w=6.2, tang_h=2.2, slot_depth_y=11.0, z_floor=1.3, open_dir="+y")
    full = apply_magnet_pocket(full, cx=0.0, cy=-6.0, dia=8.2, depth=1.9)
    return _symmetrize_x(full)


def _c023_tournament_belt_buckle() -> mf.Manifold:
    """P02: Kazimierz Arched-Crest Tournament Belt Buckle (56 x 44 mm) with twin 28mm strap slots."""
    outer = _mirror_poly_L(np.array([
        [0.0, 22.0], [-16.0, 19.0], [-28.0, 15.0], [-28.0, -15.0], [-16.0, -19.0], [0.0, -22.0],
    ]))
    base = _bev_poly(outer, z_thick=7.0, bevel=1.25, name="nearl_tbuck")
    slots = mirror_x_union(_bev_slot(6.4, 28.0, 0.0, 7.0, flare=0.8, cx=16.5, cy=0.0))
    sun = make_radial_star_mm(0.0, 0.0, 8, 10.5, 7.2, 4.2, z_base=3.0, z_skirt=6.2, z_valley=7.4, z_apex=9.4)
    return _symmetrize_x(clip_flat_back((base - slots) + sun, 0.0))


def _c023_radiant_armor_rivet() -> mf.Manifold:
    """P03: Fluted 8-Petal Solar-Rose Armor Rivet (20 x 20 mm) with flush stitch tunnel."""
    ang = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
    r_p = 9.0 + 1.0 * np.cos(8.0 * ang)
    base = _bev_poly(np.column_stack([r_p * np.cos(ang), r_p * np.sin(ang)]), z_thick=4.6, bevel=0.85, name="nearl_riv")
    dome = make_domed_bead_mm(0.0, 0.0, 5.8, 5.8, z_base=2.0, z_foot=4.5, z_peak=7.8, n_ang=28, n_rad=9)
    full = clip_flat_back(base + dome, 0.0)
    full = apply_recessed_stitch_tunnel(full, cx=0.0, cy=0.0, bar_width=2.8, bar_thick=1.25, tunnel_w=2.2, tunnel_h=1.45, pocket_len=2.5, axis="x")
    return _symmetrize_x(full)


def _c023_radiant_gauntlet_plate() -> mf.Manifold:
    """P04: Tall Flared Heraldic Pegasus-Lance Gauntlet Fin Plaque (52 x 48 mm) with flush stitch tunnels."""
    outer = _mirror_poly_L(np.array([
        [0.0, 24.0], [-14.0, 16.0], [-26.0, 21.0], [-22.0, 0.0], [-16.0, -16.0], [0.0, -24.0],
    ]))
    base = _bev_poly(outer, z_thick=6.2, bevel=1.2, name="nearl_gplate")
    sun = make_radial_star_mm(0.0, 2.0, 8, 12.5, 8.5, 4.8, z_base=3.0, z_skirt=5.8, z_valley=7.2, z_apex=9.4)
    plumes = mirror_x_union(_bev_bar((8.0, 8.0), (21.0, 15.0), width=3.2, z_thick=7.0, bevel=0.6))
    full = clip_flat_back(base + sun + plumes, 0.0)
    full = apply_recessed_stitch_tunnel(full, cx=0.0, cy=12.0, bar_width=3.4, bar_thick=1.3, tunnel_w=2.4, tunnel_h=1.55, pocket_len=3.0, axis="y")
    full = apply_recessed_stitch_tunnel(full, cx=0.0, cy=-12.0, bar_width=3.4, bar_thick=1.3, tunnel_w=2.4, tunnel_h=1.55, pocket_len=3.0, axis="y")
    return _symmetrize_x(full)


def build_c023_spec() -> dict:
    return {
        "code": "C023", "slug": "Nearl_Radiant_Knight", "name": "Nearl the Radiant Knight (Kazimierz)",
        "palette": ["#ECC654", "#E6E8EE"],
        "plate_groups": [("main", "Radiant Solar Gold Armor & Sunburst", "#ECC654", 1), ("accent", "Kazimierz Ivory Paladin Plaques & Rivets", "#E6E8EE", 2)],
        "parts": [
            {"id": "H01", "slug": "Curved_Kazimierz_Radiant_Pauldron", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Knight Coat Shoulders", "mount": "2 pre-slotted 14mm underside elastic shoulder bridges", "plate_group": "main", "builder": _c023_radiant_knight_pauldron},
            {"id": "H02", "slug": "Pegasus_12Ray_SunCrest_Gorget_Brooch", "qty": 1, "hero": True, "symmetric": True, "zone": "Chest Gorget Centerpiece", "mount": "Rear 30mm brooch bay + twin Ø8x2mm magnet pockets", "plate_group": "main", "builder": _c023_pegasus_sun_gorget_brooch},
            {"id": "H03", "slug": "Curved_Tournament_Greave_Plaque", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Knee / Greave Armor", "mount": "2 pre-slotted 14mm underside elastic strap bridges", "plate_group": "accent", "builder": _c023_tournament_greave_plaque},
            {"id": "P01", "slug": "Knightly_Cape_Wing_Clasps", "qty": 2, "symmetric": True, "zone": "Paladin Cape Collar", "mount": "Hidden rear collar clip slot + Ø8x2mm magnet pocket", "plate_group": "main", "builder": _c023_knightly_cape_wing_clasp},
            {"id": "P02", "slug": "Kazimierz_Tournament_Belt_Buckles", "qty": 2, "symmetric": True, "zone": "Waist & Coat Belts", "mount": "Twin beveled 28mm belt strap slots", "plate_group": "main", "builder": _c023_tournament_belt_buckle},
            {"id": "P03", "slug": "Radiant_Solar_Armor_Rivets", "qty": 8, "symmetric": True, "zone": "Coat & Gauntlet Armor Trim", "mount": "Flush Z=0 recessed sew-in stitch tunnel", "plate_group": "accent", "builder": _c023_radiant_armor_rivet},
            {"id": "P04", "slug": "Radiant_Gauntlet_Cuff_Plaques", "qty": 2, "symmetric": True, "zone": "Paladin Gauntlet Cuffs", "mount": "Twin flush Z=0 recessed sew-in stitch tunnels", "plate_group": "accent", "builder": _c023_radiant_gauntlet_plate},
        ],
    }


# ===========================================================================
# C024 — Specter the Unchained (Abyssal Hunters)
# ===========================================================================
def _c024_gothic_sharkfin_hair_crown() -> mf.Manifold:
    """H01: Curved Gothic Nun-Veil Shark-Fin Hair Crown (164 x 70 mm flat -> curved head wrap)."""
    half_w = 82.0
    xs = np.linspace(-half_w, half_w, 15)
    ys = 10.0 * np.cos(0.5 * math.pi * xs / half_w)
    hw = 5.2 - 1.5 * np.abs(xs / half_w)
    band = clip_flat_back_mm(build_sculpted_ribbon_mm(
        np.column_stack([xs, ys - hw]),
        np.column_stack([xs, ys + hw]),
        prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.4, z_rim_out=5.6, z_floor=4.0),
        n_s=92, n_u=24, z_base=-0.8, name="spec_band",
    ))

    # Sweeping openwork gothic cathedral-veil arches rising to flanking shark-fin crests!
    a1_c = np.array([[8.0, 14.0], [24.0, 34.0], [44.0, 36.0], [62.0, 20.0], [76.0, 4.0]])
    a1L, a1R = _ribbon_pair_from_centerline(a1_c, np.array([3.2, 3.8, 3.4, 2.8, 2.0]))
    arch_r = clip_flat_back_mm(build_sculpted_ribbon_mm(
        a1L, a1R, prof_baroque_keel(z_foot=1.8, z_peak_fn=lambda s: 6.4 - 1.4 * s, sharpness=0.66),
        n_s=64, n_u=22, z_base=-0.8, name="spec_arch",
    ))
    # Pointed shark-fin gothic lancet struts linking inner band to upper veil arch!
    fin_c = np.array([[36.0, 10.0], [40.0, 32.0], [52.0, 46.0]])
    fL, fR = _ribbon_pair_from_centerline(fin_c, np.array([4.0, 3.6, 1.4]))
    side_fin = clip_flat_back_mm(build_sculpted_ribbon_mm(
        fL, fR, prof_acanthus_blade(z_foot_L=1.8, z_foot_R=1.8, z_peak_fn=lambda s: 6.8 - 2.0 * s),
        n_s=44, n_u=18, z_base=-0.8, min_tip_w_mm=1.8, name="spec_sfin",
    ))
    strut_r = _bev_bar((22.0, 10.0), (24.0, 33.0), width=3.8, z_thick=4.8, bevel=0.7) + _bev_bar((58.0, 6.0), (60.0, 20.0), width=3.6, z_thick=4.6, bevel=0.65)

    # Towering central Abyssal dorsal shark-fin gothic lancet spire!
    c_L = np.array([[-11.0, 10.0], [-14.0, 28.0], [-7.5, 48.0], [-1.4, 66.0]])
    c_R = np.column_stack([-c_L[:, 0], c_L[:, 1]])
    spire = clip_flat_back_mm(build_sculpted_ribbon_mm(
        c_L, c_R, prof_baroque_keel(z_foot=2.0, z_peak_fn=lambda s: 8.0 - 2.2 * s, sharpness=0.76),
        n_s=56, n_u=24, z_base=-0.8, min_tip_w_mm=1.8, name="spec_cspire",
    ))
    cross = make_orthogonal_4pt_star_mm(0.0, 26.0, 12.0, 18.0, 14.0, 3.8, 3.8, z_base=2.0, z_skirt=5.0, z_valley=7.2, z_apex=10.2)
    beads = union_all([
        make_domed_bead_mm(bx, 10.0 * math.cos(0.5 * math.pi * bx / half_w), 2.7, 2.7, z_base=0.0, z_foot=3.8, z_peak=6.6, n_ang=20, n_rad=7)
        for bx in (-64.0, -44.0, -24.0, 24.0, 44.0, 64.0)
    ])
    flat = clip_flat_back_mm(band + mirror_x_union(arch_r + side_fin + strut_r) + spire + cross + beads)
    xb = 52.0
    yb = 10.0 * math.cos(0.5 * math.pi * xb / half_w)
    brs = [
        _clean_bridge(0.0, 10.0, 10.4, 2.6, 8.8, "y"),
        _clean_bridge(-xb, yb, 10.4, 2.6, 8.8, "y"),
        _clean_bridge(xb, yb, 10.4, 2.6, 8.8, "y"),
    ]
    return apply_mw99_dome_wrap(flat + union_all(brs), r_horiz=80.5, r_vert=132.0, bridges=None, max_edge_mm=2.1)


def _c024_abyssal_sawwheel_medallion() -> mf.Manifold:
    """H02: Deep-Tooth Pierced Abyssal 12-Blade Gothic Saw-Wheel Chest Medallion (94 x 94 mm)."""
    R = 47.0
    # 12 aggressive deep-cut gothic saw-wheel teeth (0.68*R valley -> 1.00*R tip) with con-safe blunted bevels!
    pts = []
    n_teeth = 12
    step = 2.0 * math.pi / n_teeth
    for k in range(n_teeth):
        a0 = k * step
        a1 = a0 + 0.34 * step
        a2 = a0 + 0.50 * step
        a3 = a0 + 0.66 * step
        pts.append((0.68 * R * math.cos(a0), 0.68 * R * math.sin(a0)))
        pts.append((0.96 * R * math.cos(a1), 0.96 * R * math.sin(a1)))
        pts.append((1.00 * R * math.cos(a2), 1.00 * R * math.sin(a2)))
        pts.append((0.96 * R * math.cos(a3), 0.96 * R * math.sin(a3)))
    wheel = _bev_poly(np.asarray(pts), z_thick=6.2, bevel=1.25, name="spec_saw")

    # 6 bold enlarged pierced gothic lancet rose-window cutouts between spokes (keeps center hub solid for brooch bay!)
    cuts = []
    for k in range(6):
        ang = math.radians(k * 60.0 + 30.0)
        ca, sa = math.cos(ang), math.sin(ang)
        hole = mf.Manifold.cylinder(10.0, 6.2, 7.0, circular_segments=28).translate([24.0 * ca, 24.0 * sa, -1.0])
        cuts.append(hole)
    body = wheel - union_all(cuts)

    # Seamless C^2 concave-fluted baroque inner ring ribbon + 6 radial spoke ribs!
    ang_r = np.linspace(0.0, 2.0 * math.pi, 72, endpoint=False)
    r_in_pts = np.column_stack([29.0 * np.cos(ang_r), 29.0 * np.sin(ang_r)])
    r_out_pts = np.column_stack([34.5 * np.cos(ang_r), 34.5 * np.sin(ang_r)])
    fluted_ring = clip_flat_back_mm(build_closed_ring_ribbon_mm(
        r_in_pts, r_out_pts, prof_concave_fluted_band(z_foot=4.0, z_rim_in=8.2, z_rim_out=8.4, z_floor=6.2),
        n_u=24, z_base=2.0, name="spec_ring",
    ))
    spokes = union_all([
        _bev_bar((0.0, 0.0), (31.5 * math.cos(math.radians(k * 60.0)), 31.5 * math.sin(math.radians(k * 60.0))), width=4.8, z_thick=7.4, bevel=0.85)
        for k in range(6)
    ])
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 13.5, 13.5, 9.6, 9.6, 5.4, 5.4, z_base=2.2, z_skirt=5.4, z_ridge=9.8, z_groove=6.8)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.2, 5.2, z_base=4.6, z_girdle=8.4, z_apex=11.6)
    rivs = union_all([
        make_domed_bead_mm(31.8 * math.cos(math.radians(k * 60.0)), 31.8 * math.sin(math.radians(k * 60.0)), 2.5, 2.5, z_base=3.0, z_foot=6.8, z_peak=9.0, n_ang=20, n_rad=7)
        for k in range(6)
    ])
    full = clip_flat_back(body + fluted_ring + spokes + bez + gem + rivs, 0.0)
    full = add_flat_brooch_rig_mm(full, brooch_xy=(0.0, 0.0), brooch_len=28.0, magnets_xy=[(0.0, 11.5, 8.2), (0.0, -11.5, 8.2)])
    return _symmetrize_x(full)


def _c024_baroque_iron_waist_clasp() -> mf.Manifold:
    """H03: Wide Pierced Twin-Crescent Abyssal Shark-Jaw Chain Clasp (140 x 46 mm) with heavy chain eyelets."""
    # Ultra-wide pierced openwork twin-crescent iron-jaw chain clasp (ZERO solid rectangular slab!)
    # Sculpted opposing C^2 barbed iron crescent jaws embracing open 26 x 18 mm gothic windows!
    jaw_hi = np.array([[12.0, 14.0], [34.0, 22.0], [56.0, 16.0], [64.0, 0.0]])
    jL, jR = _ribbon_pair_from_centerline(jaw_hi, np.array([3.8, 4.6, 4.4, 3.6]))
    arch_q = clip_flat_back_mm(build_sculpted_ribbon_mm(
        jL, jR, prof_concave_fluted_band(z_foot=2.0, z_rim_in=7.6, z_rim_out=7.8, z_floor=5.6),
        n_s=56, n_u=22, z_base=-0.4, name="spec_jaw",
    ))
    # Shark-fin outer barb fangs flaring off top/bottom of each crescent jaw!
    fang_q = _faceted_spike(18.0, 32.0, 26.0, half_w=4.4, z_thick=5.8, z_peak=8.2).translate([22.0, 8.0, 0.0])
    jaws = mirror_x_union(arch_q + arch_q.mirror([0.0, 1.0, 0.0]) + fang_q + fang_q.mirror([0.0, 1.0, 0.0]))
    # Slender pierced horizontal shark-spine bridge linking center saw-cog cleanly to outer chain eyelets!
    cross_bar = _bev_bar((-62.0, 0.0), (62.0, 0.0), width=6.0, z_thick=6.0, bevel=1.0)
    # Central solid Abyssal 8-tooth mini saw-cog hub (R=22 mm) housing brooch bay & twin Ø6x2mm magnets!
    hub = _bev_poly(_reg_poly(16, 17.5, 19.0), z_thick=6.2, bevel=1.2, name="spec_w_hub")
    cog = make_radial_star_mm(0.0, 0.0, 8, 23.0, 18.0, 11.5, z_base=2.0, z_skirt=5.8, z_valley=8.0, z_apex=10.8)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.0, 8.2, z_base=5.4, z_girdle=9.0, z_apex=12.0)
    # Twin heavy outer chain-attachment eyelets at X = ±64.5 mm!
    eyelets = mirror_x_union(make_jump_ring_eyelet(64.5, 0.0, outer_r=7.0, hole_r=3.3, z_base=0.0, z_top=5.6, bevel=0.85, n_seg=36))
    studs = mirror_x_union(make_domed_bead_mm(42.0, 0.0, 3.2, 3.2, z_base=2.5, z_foot=5.8, z_peak=8.6, n_ang=22, n_rad=8))
    full = clip_flat_back(jaws + cross_bar + hub + cog + gem + eyelets + studs, 0.0)
    full = add_flat_brooch_rig_mm(full, brooch_xy=(0.0, 0.0), brooch_len=26.0, magnets_xy=[(0.0, 11.5, 6.2), (0.0, -11.5, 6.2)])
    return _symmetrize_x(full)


def _c024_gothic_corset_eyelet() -> mf.Manifold:
    """P01: Ornate Gothic Quatrefoil Corset Lacing Eyelet (23 x 23 mm, Ø8.5mm lacing bore)."""
    ang = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
    r_o = 10.6 + 1.1 * np.cos(4.0 * ang)
    outer = np.column_stack([r_o * np.cos(ang), r_o * np.sin(ang)])
    inner = np.column_stack([4.3 * np.cos(ang), 4.3 * np.sin(ang)])
    return _symmetrize_x(clip_flat_back(make_beveled_frame_ring(outer, 0.5 * (outer + inner), inner, z_base=0.0, z_outer_lip=2.2, z_ridge=5.4, z_inner_lip=2.2, name="spec_eye"), 0.0))


def _c024_abyssal_chain_link() -> mf.Manifold:
    """P02: Heavy Barbed-Oval Abyssal Iron Chain Link (25 x 46 mm)."""
    outer = _mirror_poly_L(np.array([
        [0.0, 23.0], [-9.5, 19.0], [-12.5, 8.0], [-10.0, 0.0],
        [-12.5, -8.0], [-9.5, -19.0], [0.0, -23.0],
    ]))
    frame = _ring_frame_poly(outer, 5.2, 0.0, 2.4, 6.8, "spec_link")
    barbs = mirror_x_union(
        make_faceted_diamond_gem_mm(10.5, 0.0, 3.0, 5.0, z_base=0.0, z_girdle=4.4, z_apex=7.4)
        + make_domed_bead_mm(9.2, 11.0, 2.0, 2.0, z_base=2.5, z_foot=5.8, z_peak=7.6, n_ang=18, n_rad=6)
        + make_domed_bead_mm(9.2, -11.0, 2.0, 2.0, z_base=2.5, z_foot=5.8, z_peak=7.6, n_ang=18, n_rad=6)
    )
    return _symmetrize_x(clip_flat_back(frame + barbs, 0.0))


def _c024_nun_veil_ribbon_finial() -> mf.Manifold:
    """P03: Pointed Gothic Shark-Tooth Nun-Veil Ribbon Finial (26 x 52 mm) with 14mm ribbon slot."""
    outer = _mirror_poly_L(np.array([[0.0, 24.0], [-13.0, 24.0], [-12.0, 6.0], [-8.0, -14.0], [0.0, -28.0]]))
    base = _bev_poly(outer, z_thick=5.6, bevel=1.1, name="spec_fin")
    slot = _bev_slot(14.5, 4.8, 0.0, 5.6, flare=0.75, cx=0.0, cy=17.5)
    keel = make_faceted_diamond_gem_mm(0.0, -5.0, 5.4, 15.0, z_base=2.5, z_girdle=5.4, z_apex=8.4)
    pearls = (
        make_domed_bead_mm(0.0, -24.0, 2.6, 2.6, z_base=1.5, z_foot=4.6, z_peak=7.0, n_ang=20, n_rad=7)
        + mirror_x_union(make_domed_bead_mm(8.0, 8.0, 2.0, 2.0, z_base=2.5, z_foot=5.2, z_peak=7.0, n_ang=18, n_rad=6))
    )
    return _symmetrize_x(clip_flat_back((base - slot) + keel + pearls, 0.0))


def _c024_abyssal_mantle_clasp() -> mf.Manifold:
    """H04: Curved Wide Openwork Gothic Shark-Wing Mantle Shoulder Arch (146 x 62 mm flat -> curved winged shoulder)."""
    # Wide sweeping gothic twin-crescent shoulder mantle arch with open scalloped lower bay & central shark-fin spire!
    a_c = np.array([[-70.0, -14.0], [-42.0, 4.0], [-16.0, 12.0], [0.0, 14.0], [16.0, 12.0], [42.0, 4.0], [70.0, -14.0]])
    aL, aR = _ribbon_pair_from_centerline(a_c, np.array([4.0, 7.5, 9.5, 11.0, 9.5, 7.5, 4.0]))
    arch = clip_flat_back_mm(build_sculpted_ribbon_mm(
        aL, aR, prof_concave_fluted_band(z_foot=2.0, z_rim_in=7.0, z_rim_out=7.2, z_floor=5.0),
        n_s=84, n_u=24, z_base=-0.6, name="spec_m_arch",
    ))
    # Sweeping lower gothic saw-tooth wing blades flaring outward under the arch!
    w_c = np.array([[14.0, 2.0], [38.0, -8.0], [60.0, -24.0]])
    wL, wR = _ribbon_pair_from_centerline(w_c, np.array([4.8, 5.2, 1.8]))
    wing_lo = clip_flat_back_mm(build_sculpted_ribbon_mm(
        wL, wR, prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=lambda s: 7.8 - 2.0 * s),
        n_s=48, n_u=20, z_base=-0.6, min_tip_w_mm=1.8, name="spec_mw",
    ))
    strut = _bev_bar((38.0, -7.0), (42.0, 5.0), width=4.4, z_thick=5.4, bevel=0.75)
    # Towering central gothic shark-fin lancet spire rising to +38 mm!
    spL = np.array([[-12.0, 4.0], [-9.0, 20.0], [-1.6, 38.0]])
    spR = np.column_stack([-spL[:, 0], spL[:, 1]])
    spire = clip_flat_back_mm(build_sculpted_ribbon_mm(
        spL, spR, prof_baroque_keel(z_foot=2.2, z_peak_fn=lambda s: 9.2 - 2.4 * s, sharpness=0.76),
        n_s=44, n_u=20, z_base=-0.6, min_tip_w_mm=1.8, name="spec_m_sp",
    ))
    cross = make_orthogonal_4pt_star_mm(0.0, 12.0, 18.0, 22.0, 18.0, 5.0, 5.0, z_base=2.2, z_skirt=5.4, z_valley=7.6, z_apex=10.8)
    pearls = mirror_x_union(make_domed_bead_mm(42.0, 4.0, 3.0, 3.0, z_base=2.0, z_foot=6.4, z_peak=8.8, n_ang=20, n_rad=7))
    flat = clip_flat_back_mm(arch + mirror_x_union(wing_lo + strut) + spire + cross + pearls)
    brs = [_clean_bridge(-40.0, 3.0, 11.0, 2.8, 9.6, "y"), _clean_bridge(40.0, 3.0, 11.0, 2.8, 9.6, "y")]
    return apply_mw99_dome_wrap(flat + union_all(brs), r_horiz=82.0, r_vert=145.0, bridges=None, max_edge_mm=2.0)


def _c024_abyssal_cuff_plaque() -> mf.Manifold:
    """P04: Pierced Gothic Quatrefoil Shark-Fang Cuff Plaque (68 x 42 mm) with flush stitch tunnels."""
    outer = _mirror_poly_L(np.array([
        [0.0, 21.0], [-14.0, 14.0], [-28.0, 19.0], [-34.0, 0.0],
        [-28.0, -19.0], [-14.0, -14.0], [0.0, -21.0],
    ]))
    base = _bev_poly(outer, z_thick=6.0, bevel=1.2, name="spec_cplate")
    cuts = mirror_x_union(mf.Manifold.cylinder(9.0, 4.6, 5.2, circular_segments=24).translate([22.0, 0.0, -1.0]))
    cross = make_orthogonal_4pt_star_mm(0.0, 0.0, 13.0, 14.0, 14.0, 3.8, 3.8, z_base=3.0, z_skirt=5.6, z_valley=7.0, z_apex=9.4)
    pearls = mirror_x_union(make_domed_bead_mm(26.0, 12.0, 2.4, 2.4, z_base=2.5, z_foot=5.8, z_peak=8.0, n_ang=20, n_rad=7) + make_domed_bead_mm(26.0, -12.0, 2.4, 2.4, z_base=2.5, z_foot=5.8, z_peak=8.0, n_ang=20, n_rad=7))
    full = clip_flat_back((base - cuts) + cross + pearls, 0.0)
    full = apply_recessed_stitch_tunnel(full, cx=0.0, cy=10.5, bar_width=3.4, bar_thick=1.3, tunnel_w=2.4, tunnel_h=1.55, pocket_len=3.0, axis="y")
    full = apply_recessed_stitch_tunnel(full, cx=0.0, cy=-10.5, bar_width=3.4, bar_thick=1.3, tunnel_w=2.4, tunnel_h=1.55, pocket_len=3.0, axis="y")
    return _symmetrize_x(full)


def build_c024_spec() -> dict:
    return {
        "code": "C024", "slug": "Specter_Unchained", "name": "Specter the Unchained (Abyssal Hunters)",
        "palette": ["#C8D0DC", "#1E2434"],
        "plate_groups": [("main", "Abyssal Pewter Crown & Saw-Wheel Filigree", "#C8D0DC", 1), ("accent", "Gothic Iron Chains & Dress Eyelets", "#1E2434", 2)],
        "parts": [
            {"id": "H01", "slug": "Curved_Gothic_SharkFin_Hair_Crown", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Head Nun-Veil Crown", "mount": "3 pre-slotted MW_66 underside hair-clip bridges", "plate_group": "main", "builder": _c024_gothic_sharkfin_hair_crown},
            {"id": "H02", "slug": "Abyssal_SawWheel_Filigree_Medallion", "qty": 1, "hero": True, "symmetric": True, "zone": "Chest Bodice Medallion", "mount": "Rear 28mm brooch bay + twin Ø8x2mm magnet pockets", "plate_group": "main", "builder": _c024_abyssal_sawwheel_medallion},
            {"id": "H03", "slug": "Baroque_IronChain_Waist_Clasp", "qty": 1, "hero": True, "symmetric": True, "zone": "Waist Heavy Chain Clasp", "mount": "Twin chain eyelets + 26mm brooch bay + twin Ø6x2mm magnets", "plate_group": "accent", "builder": _c024_baroque_iron_waist_clasp},
            {"id": "H04", "slug": "Curved_Abyssal_Mantle_Shoulder_Clasp", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Nun-Veil Mantle Shoulders", "mount": "2 pre-slotted 12mm underside elastic shoulder bridges", "plate_group": "main", "builder": _c024_abyssal_mantle_clasp},
            {"id": "P01", "slug": "Gothic_Dress_Corset_Eyelets", "qty": 8, "symmetric": True, "zone": "Corset Lacing Trim", "mount": "Open Ø8.5mm beveled lacing grommet", "plate_group": "main", "builder": _c024_gothic_corset_eyelet},
            {"id": "P02", "slug": "Heavy_Abyssal_Chain_Links", "qty": 8, "symmetric": True, "zone": "Waist & Skirt Chains", "mount": "Heavy interlocking barbed gothic chain link", "plate_group": "accent", "builder": _c024_abyssal_chain_link},
            {"id": "P03", "slug": "NunVeil_Ribbon_Finials", "qty": 4, "symmetric": True, "zone": "Veil & Gown Ribbon Weights", "mount": "Top beveled 14.5mm satin ribbon slot", "plate_group": "main", "builder": _c024_nun_veil_ribbon_finial},
            {"id": "P04", "slug": "Abyssal_Gown_Cuff_Plaques", "qty": 2, "symmetric": True, "zone": "Gothic Sleeve Cuffs", "mount": "Twin flush Z=0 recessed sew-in stitch tunnels", "plate_group": "accent", "builder": _c024_abyssal_cuff_plaque},
        ],
    }


# ===========================================================================
# C025 — Phantom (Crimson Troupe — Mannequin-Fitted Half-Face Opera Mask!)
# ===========================================================================
def _c025_crimson_troupe_opera_mask(with_rig: bool) -> mf.Manifold:
    """
    H01a (Rigged, exact +2 genus) & H01b (Clean, genus=1):
    Mannequin-fitted asymmetrical Crimson Troupe Half-Face Opera Mask!
      - Covers wearer's Left Half-Face (Viewer's Right, canonical E0 pose; `X in [-16, +82], Y in [-44, +46]`)
      - Single smooth 44-point periodic-spline beveled almond eye aperture strictly centered at `IPD = 64 mm`
        (`X = +32.0 mm, Y = +5.0 mm`, clear `35 x 19 mm` sight window — ZERO eye intrusion!)
      - Sweeping C^2 baroque Crimson Troupe cheek-filigree rose-vine scrolls & sculpted brow!
      - Exact 2-axis Adult Head Mannequin Parallel-Frame wrap (`r_horiz=78.5, r_vert=128.0`)
        preserving nasal center `X = 0` during warp!
      - Rigged adds 2 pre-slotted underside elastic strap bridges (`genus(rigged) == genus(clean) + 2 == 3`)!
    """
    thick = 5.2
    # Sweeping Phantom-of-the-Opera asymmetrical half-mask contour (CCW, smooth S-curve medial theater edge)
    outer_raw = np.array([
        [-10.0, 42.0], [18.0, 46.0], [54.0, 39.0], [76.0, 22.0],
        [82.0, 0.0], [74.0, -24.0], [56.0, -40.0], [32.0, -42.0],
        [16.0, -30.0], [4.0, -16.0], [-8.0, -8.0], [-14.0, 8.0], [-15.0, 26.0],
    ], dtype=np.float64)
    outer_sub = _subdiv_poly(_ccw(outer_raw), max_edge=2.4)
    bev_top = 1.75
    bev_bot = 0.55
    r_bot = _offset_in(outer_sub, bev_bot)
    r_top = _offset_in(outer_sub, bev_top)
    c_xy = outer_sub.mean(axis=0)
    shell = make_prism_from_rings(
        [r_bot, outer_sub, outer_sub, r_top],
        [0.0, bev_bot, thick - bev_top, thick],
        close_bot_pt=[float(c_xy[0]), float(c_xy[1]), 0.0],
        close_top_pt=[float(c_xy[0]), float(c_xy[1]), thick + 0.35],
        name="phantom_shell",
    )

    # Sculpted theatrical eyebrow contour ridge & nose-bridge crest (all strictly clear of eye!)
    brow_c = np.array([[2.0, 22.0], [22.0, 28.0], [46.0, 27.0], [66.0, 18.0]])
    bL, bR = _ribbon_pair_from_centerline(brow_c, np.array([2.6, 3.8, 3.6, 2.2]))
    brow_rib = clip_flat_back_mm(build_sculpted_ribbon_mm(
        bL, bR, prof_baroque_keel(z_foot=thick - 0.8, z_peak_fn=lambda s: thick + 2.6 * math.sin(s * math.pi) + 0.6, sharpness=0.52),
        n_s=48, n_u=20, z_base=0.6, min_tip_w_mm=1.6, name="ph_brow",
    ))

    # Sweeping C^2 baroque Crimson Troupe cheek-filigree scrolls sweeping below & lateral to eye!
    chk1_c = np.array([[10.0, -16.0], [28.0, -28.0], [52.0, -28.0], [68.0, -12.0], [66.0, 6.0]])
    c1L, c1R = _ribbon_pair_from_centerline(chk1_c, np.array([2.2, 3.4, 3.6, 3.2, 2.0]))
    chk1 = clip_flat_back_mm(build_sculpted_ribbon_mm(
        c1L, c1R, prof_concave_fluted_band(z_foot=thick - 0.8, z_rim_in=thick + 2.2, z_rim_out=thick + 2.4, z_floor=thick + 0.8),
        n_s=64, n_u=22, z_base=0.6, name="ph_chk1",
    ))
    chk2_c = np.array([[-4.0, 32.0], [18.0, 38.0], [44.0, 34.0], [62.0, 24.0]])
    c2L, c2R = _ribbon_pair_from_centerline(chk2_c, np.array([2.0, 2.8, 2.6, 1.8]))
    chk2 = clip_flat_back_mm(build_sculpted_ribbon_mm(
        c2L, c2R, prof_baroque_keel(z_foot=thick - 0.8, z_peak_fn=thick + 2.0, sharpness=0.58),
        n_s=48, n_u=18, z_base=0.6, name="ph_chk2",
    ))
    # Sculpted nasal-bridge S-edge molding along medial theatrical curve
    nose_c = np.array([[-8.0, 34.0], [-10.0, 14.0], [-4.0, -4.0], [12.0, -18.0]])
    nL, nR = _ribbon_pair_from_centerline(nose_c, np.array([2.2, 2.8, 2.8, 2.2]))
    nose_rim = clip_flat_back_mm(build_sculpted_ribbon_mm(
        nL, nR, prof_baroque_keel(z_foot=thick - 0.8, z_peak_fn=thick + 2.2, sharpness=0.62),
        n_s=48, n_u=18, z_base=0.6, name="ph_nose",
    ))
    # Crimson Troupe temple rose-teardrop jewel & baroque pearl accents (strictly clear of eye!)
    temple_gem = (
        make_beveled_diamond_bezel_mm(66.0, 6.0, 6.2, 9.5, 4.4, 6.8, 2.4, 3.8, z_base=1.5, z_skirt=thick - 0.5, z_ridge=thick + 2.6, z_groove=thick + 0.8, rot_deg=-15.0)
        + make_faceted_diamond_gem_mm(66.0, 6.0, 2.4, 3.8, z_base=thick - 0.2, z_girdle=thick + 1.6, z_apex=thick + 3.6, rot_deg=-15.0)
    )
    pearls = union_all([
        make_domed_bead_mm(px, py, 2.2, 2.2, z_base=2.0, z_foot=thick - 0.3, z_peak=thick + 1.8, n_ang=18, n_rad=6)
        for (px, py) in [(48.0, -33.0), (32.0, -34.0), (59.0, -24.0), (26.0, 37.5), (44.0, 34.0)]
    ])

    flat = union_all([shell, brow_rib, chk1, chk2, nose_rim, temple_gem, pearls])

    # Single smooth 44-point periodic CubicSpline almond eye aperture strictly centered at IPD=64mm (X = +32.0, Y = +5.0)!
    eye_ctrl = np.array([
        [15.0, 4.5], [22.5, 13.0], [34.0, 14.5], [45.0, 11.0],
        [49.5, 4.0], [44.0, -3.0], [31.5, -4.5], [20.0, -2.5],
    ], dtype=np.float64)
    t_ctrl = np.linspace(0.0, 1.0, len(eye_ctrl) + 1)
    eye_closed = np.vstack([eye_ctrl, eye_ctrl[0]])
    cs_x = CubicSpline(t_ctrl, eye_closed[:, 0], bc_type="periodic")
    cs_y = CubicSpline(t_ctrl, eye_closed[:, 1], bc_type="periodic")
    t_dense = np.linspace(0.0, 1.0, 44, endpoint=False)
    eye_R = _ccw(np.column_stack([cs_x(t_dense), cs_y(t_dense)]))
    eye_c = eye_R.mean(axis=0)
    eye_front = eye_c + 1.12 * (eye_R - eye_c)
    eye_back = eye_c + 1.06 * (eye_R - eye_c)
    eye_cut = make_prism_from_rings(
        [eye_back, eye_R, eye_R, eye_front, eye_front],
        [-1.5, 0.65, thick - 1.1, thick + 0.8, thick + 8.0],
        close_bot_pt=[float(eye_c[0]), float(eye_c[1]), -1.5],
        close_top_pt=[float(eye_c[0]), float(eye_c[1]), thick + 8.0],
        name="phantom_eye_cut",
    )
    flat = clip_flat_back_mm(flat - eye_cut)

    # Exact +2 genus lock: 2 pre-slotted underside elastic strap bridges strictly inside solid temple & lower cheek!
    if with_rig:
        br1 = _clean_bridge(64.5, 14.5, tun_w=10.4, tun_h=2.8, length=9.4, axis="y", embed=1.4)
        br2 = _clean_bridge(52.0, -24.0, tun_w=10.4, tun_h=2.8, length=9.4, axis="y", embed=1.4)
        flat = union_all([flat, br1, br2])

    # Exact 2-axis Adult Head Mannequin Parallel-Frame dome wrap centered on X = 0 nasal axis!
    return apply_mw99_dome_wrap(flat, r_horiz=78.5, r_vert=128.0, bridges=None, max_edge_mm=2.0)


def _c025_rose_dagger_cravat_brooch() -> mf.Manifold:
    """H02: Victorian Gothic Rose-and-Dagger Cravat Brooch (68 x 98 mm)."""
    # Sculpted Victorian stiletto dagger running vertically (+Y hilt/crossguard, -Y blade tip)
    blade_L = np.array([[-5.5, 22.0], [-7.2, 6.0], [-5.2, -24.0], [-1.5, -48.0]])
    blade_R = np.column_stack([-blade_L[:, 0], blade_L[:, 1]])
    blade = clip_flat_back_mm(build_sculpted_ribbon_mm(
        blade_L, blade_R, prof_baroque_keel(z_foot=2.0, z_peak_fn=lambda s: 7.4 - 2.6 * s, sharpness=0.78),
        n_s=56, n_u=20, z_base=-0.4, min_tip_w_mm=2.2, name="ph_blade",
    ))
    hilt = _bev_bar((0.0, 22.0), (0.0, 44.0), width=6.2, z_thick=6.4, bevel=1.1)
    pommel = make_faceted_diamond_gem_mm(0.0, 46.0, 6.5, 7.8, z_base=0.0, z_girdle=4.4, z_apex=8.2)
    # Sweeping Victorian S-scroll crossguard wings!
    cg_c = np.array([[4.0, 24.0], [18.0, 27.0], [32.0, 22.0], [28.0, 14.0]])
    cgL, cgR = _ribbon_pair_from_centerline(cg_c, np.array([3.6, 3.8, 3.2, 2.0]))
    guard = mirror_x_union(clip_flat_back_mm(build_sculpted_ribbon_mm(
        cgL, cgR, prof_concave_fluted_band(z_foot=2.0, z_rim_in=7.0, z_rim_out=7.2, z_floor=5.0),
        n_s=44, n_u=18, z_base=-0.4, name="ph_guard",
    )))

    # Multi-layer sculpted blooming Crimson Troupe Gothic Rose (concentric C^2 curled petal ribbons!)
    rose_base = mf.Manifold.cylinder(5.8, 23.0, 21.5, circular_segments=48).translate([0.0, 2.0, 0.0])
    petals: list[mf.Manifold] = []
    # Outer ring of 6 curved baroque rose petals + inner ring of 5 symmetric petals (phase=90 deg)!
    for ring_idx, (n_pet, r_mid, hw_p, z_pk, phase) in enumerate([
        (6, 17.5, 4.4, 9.2, 30.0),
        (5, 10.5, 3.6, 10.8, 90.0),
    ]):
        for k in range(n_pet):
            a0 = math.radians(phase + k * (360.0 / n_pet) - 24.0)
            a1 = math.radians(phase + k * (360.0 / n_pet) + 24.0)
            angs = np.linspace(a0, a1, 7)
            r_wave = r_mid * (1.0 + 0.14 * np.sin(np.linspace(0.0, math.pi, 7)))
            p_c = np.column_stack([r_wave * np.cos(angs), 2.0 + r_wave * np.sin(angs)])
            pL, pR = _ribbon_pair_from_centerline(p_c, np.full(7, hw_p))
            petals.append(clip_flat_back_mm(build_sculpted_ribbon_mm(
                pL, pR, prof_baroque_keel(z_foot=4.2, z_peak_fn=lambda s, zp=z_pk: zp - 1.2 * abs(2.0 * s - 1.0), sharpness=0.55),
                n_s=28, n_u=16, z_base=2.2, name=f"rose_p_{ring_idx}_{k}",
            )))
    rose_bud = make_domed_bead_mm(0.0, 2.0, 5.4, 5.4, z_base=4.0, z_foot=8.6, z_peak=12.4, n_ang=28, n_rad=10)
    full = clip_flat_back(union_all([blade, hilt, pommel, guard, rose_base, rose_bud] + petals), 0.0)
    full = add_flat_brooch_rig_mm(full, brooch_xy=(0.0, 2.0), brooch_len=28.0, magnets_xy=[(0.0, 14.0, 8.2), (0.0, -10.0, 8.2)])
    return _symmetrize_x(full)


def _c025_opera_cape_chain_clasp() -> mf.Manifold:
    """H03: Openwork Victorian Gothic Bat-Wing / Lyre Opera Cape Clasp (126 x 74 mm) with pierced tracery."""
    # High-swept pierced Victorian gothic bat-wing / theatrical lyre silhouette (ZERO solid rectangular slab!)
    # Upper sweeping gothic lyre-wing arch flaring up to (±38, +37 mm) and out to sharp cloak-wing tip (±63, +12 mm)!
    up_c = np.array([[8.0, 20.0], [28.0, 34.0], [48.0, 30.0], [62.0, 12.0], [48.0, -8.0], [26.0, -20.0], [8.0, -16.0]])
    uL, uR = _ribbon_pair_from_centerline(up_c, np.array([3.6, 4.4, 4.4, 3.8, 4.0, 4.0, 3.4]))
    lyre_r = clip_flat_back_mm(build_sculpted_ribbon_mm(
        uL, uR, prof_concave_fluted_band(z_foot=2.0, z_rim_in=7.6, z_rim_out=7.8, z_floor=5.6),
        n_s=72, n_u=22, z_base=-0.4, name="ph_lyre",
    ))
    # Inner gothic tracery mullion dividing each wing into twin stained-glass lancet cutouts + lower gothic tail-point!
    mull_c = np.array([[12.0, 4.0], [32.0, 12.0], [50.0, 10.0]])
    mL, mR = _ribbon_pair_from_centerline(mull_c, np.array([2.6, 3.2, 2.6]))
    mull_r = clip_flat_back_mm(build_sculpted_ribbon_mm(
        mL, mR, prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=7.8),
        n_s=44, n_u=18, z_base=-0.4, name="ph_mull",
    ))
    tail_r = _faceted_spike(18.0, 42.0, -52.0, half_w=5.2, z_thick=5.8, z_peak=8.4).translate([16.0, -4.0, 0.0])
    wings = mirror_x_union(lyre_r + mull_r + tail_r)

    # Central sculpted theatrical crest spine housing brooch bay + twin Ø6x2mm magnets!
    hub_p = _mirror_poly_L(np.array([[0.0, 32.0], [-14.0, 22.0], [-17.0, 0.0], [-14.0, -22.0], [0.0, -34.0]]))
    hub = _bev_poly(hub_p, z_thick=6.6, bevel=1.35, name="ph_clasp_hub")
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 13.5, 20.0, 9.4, 14.2, 5.2, 8.2, z_base=2.4, z_skirt=5.6, z_ridge=10.4, z_groove=6.8)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.0, 8.0, z_base=4.8, z_girdle=8.8, z_apex=12.0)
    eyelets = mirror_x_union(make_jump_ring_eyelet(57.5, -6.0, outer_r=6.4, hole_r=3.0, z_base=0.0, z_top=5.2, bevel=0.8, n_seg=36))
    beads = mirror_x_union(
        make_domed_bead_mm(32.0, 32.0, 2.8, 2.8, z_base=2.2, z_foot=6.2, z_peak=8.6, n_ang=20, n_rad=7)
        + make_domed_bead_mm(34.0, 12.0, 2.6, 2.6, z_base=2.2, z_foot=6.0, z_peak=8.4, n_ang=20, n_rad=7)
    )
    full = clip_flat_back(wings + hub + bez + gem + eyelets + beads, 0.0)
    full = add_flat_brooch_rig_mm(full, brooch_xy=(0.0, 0.0), brooch_len=26.0, magnets_xy=[(0.0, 14.5, 6.2), (0.0, -14.5, 6.2)])
    return _symmetrize_x(full)


def _c025_victorian_coat_button() -> mf.Manifold:
    """P01: Domed 8-Lobe Baroque Victorian Coat Button (25 x 25 mm) with flush stitch tunnel."""
    ang = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
    r_o = 11.6 + 1.0 * np.cos(8.0 * ang)
    base = _bev_poly(np.column_stack([r_o * np.cos(ang), r_o * np.sin(ang)]), z_thick=5.2, bevel=1.0, name="ph_btn")
    ring = _ring_frame_poly(_reg_poly(32, 9.8, 9.8), 2.4, 2.4, 4.8, 6.6, "ph_btn_r")
    bud = make_domed_bead_mm(0.0, 0.0, 4.8, 4.8, z_base=2.5, z_foot=5.0, z_peak=8.0, n_ang=24, n_rad=8)
    full = clip_flat_back(base + ring + bud, 0.0)
    full = apply_recessed_stitch_tunnel(full, cx=0.0, cy=0.0, bar_width=3.2, bar_thick=1.3, tunnel_w=2.4, tunnel_h=1.55, pocket_len=2.8, axis="x")
    return _symmetrize_x(full)


def _c025_crimson_cufflink() -> mf.Manifold:
    """P02: Faceted Gothic Diamond-Frame Cufflink (21 x 27 mm) with flush stitch tunnel."""
    outer = _mirror_poly_L(np.array([[0.0, 13.5], [-10.5, 5.0], [-10.5, -5.0], [0.0, -13.5]]))
    base = _bev_poly(outer, z_thick=5.4, bevel=1.0, name="ph_cuff")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.2, 7.6, z_base=2.5, z_girdle=5.4, z_apex=8.2)
    pearls = (
        make_domed_bead_mm(0.0, 9.6, 1.8, 1.8, z_base=2.5, z_foot=5.2, z_peak=6.8, n_ang=18, n_rad=6)
        + make_domed_bead_mm(0.0, -9.6, 1.8, 1.8, z_base=2.5, z_foot=5.2, z_peak=6.8, n_ang=18, n_rad=6)
        + mirror_x_union(make_domed_bead_mm(7.2, 0.0, 1.8, 1.8, z_base=2.5, z_foot=5.2, z_peak=6.8, n_ang=18, n_rad=6))
    )
    full = clip_flat_back(base + gem + pearls, 0.0)
    full = apply_recessed_stitch_tunnel(full, cx=0.0, cy=0.0, bar_width=3.0, bar_thick=1.3, tunnel_w=2.3, tunnel_h=1.5, pocket_len=2.5, axis="x")
    return _symmetrize_x(full)


def _c025_opera_belt_buckle() -> mf.Manifold:
    """P03: Arched Victorian Gothic Belt Buckle (70 x 50 mm) with twin 30mm belt slots."""
    outer = _mirror_poly_L(np.array([
        [0.0, 25.0], [-20.0, 21.0], [-35.0, 17.0], [-35.0, -17.0], [-20.0, -21.0], [0.0, -25.0],
    ]))
    base = _bev_poly(outer, z_thick=7.2, bevel=1.35, name="ph_bbuck")
    slots = mirror_x_union(_bev_slot(6.6, 30.0, 0.0, 7.2, flare=0.85, cx=21.5, cy=0.0))
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 7.2, 12.0, z_base=3.0, z_girdle=6.8, z_apex=9.8)
    beads = mirror_x_union(make_domed_bead_mm(30.0, 0.0, 2.6, 2.6, z_base=3.0, z_foot=6.8, z_peak=8.8, n_ang=20, n_rad=7))
    return _symmetrize_x(clip_flat_back((base - slots) + gem + beads, 0.0))


def build_c025_spec() -> dict:
    return {
        "code": "C025", "slug": "Phantom", "name": "Phantom (Crimson Troupe)",
        "palette": ["#D8D8E0", "#8E1C28"],
        "plate_groups": [("main", "Opera Porcelain Half-Mask & Silver Filigree", "#D8D8E0", 1), ("accent", "Crimson Troupe Rose & Gothic Hardware", "#8E1C28", 2)],
        "parts": [
            {"id": "H01a", "slug": "CrimsonTroupe_Opera_HalfMask_Rigged", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": False, "expected_n_bridges": 2, "zone": "Left Half-Face (Viewer's Right, Canonical E0 Pose, IPD=64mm)", "mount": "2 pre-slotted 10.4mm underside elastic strap bridges (exact +2 genus lock)", "plate_group": "main", "builder": lambda: _c025_crimson_troupe_opera_mask(with_rig=True)},
            {"id": "H01b", "slug": "CrimsonTroupe_Opera_HalfMask_Clean", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": False, "optional_clean": True, "zone": "Left Half-Face (Viewer's Right, Optional Clean Display Shell)", "mount": "Clean flush interior (no bridges; adhesive/spirit-gum optional)", "plate_group": "main", "builder": lambda: _c025_crimson_troupe_opera_mask(with_rig=False)},
            {"id": "H02", "slug": "Victorian_Rose_And_Dagger_Cravat_Brooch", "qty": 1, "hero": True, "symmetric": True, "zone": "Cravat / Collar Centerpiece", "mount": "Rear 28mm brooch bay + twin Ø8x2mm magnet pockets", "plate_group": "accent", "builder": _c025_rose_dagger_cravat_brooch},
            {"id": "H03", "slug": "Opera_Cape_Chain_Clasp", "qty": 1, "hero": True, "symmetric": True, "zone": "Opera Cloak Chain Closure", "mount": "Twin chain eyelets + 26mm brooch bay + twin Ø6x2mm magnets", "plate_group": "main", "builder": _c025_opera_cape_chain_clasp},
            {"id": "P01", "slug": "Baroque_Victorian_Coat_Buttons", "qty": 6, "symmetric": True, "zone": "Tailcoat Front Buttons", "mount": "Flush Z=0 recessed sew-in stitch tunnel", "plate_group": "main", "builder": _c025_victorian_coat_button},
            {"id": "P02", "slug": "Crimson_Troupe_Cufflinks", "qty": 2, "symmetric": True, "zone": "Shirt & Tailcoat Cuffs", "mount": "Flush Z=0 recessed sew-in stitch tunnel", "plate_group": "accent", "builder": _c025_crimson_cufflink},
            {"id": "P03", "slug": "Gothic_Opera_Belt_Buckle", "qty": 1, "symmetric": True, "zone": "Waist Belt", "mount": "Twin beveled 30mm belt strap slots", "plate_group": "accent", "builder": _c025_opera_belt_buckle},
        ],
    }


# ===========================================================================
# C026 — Mudrock (Sarkaz — Heavy EOD Armor Hardware)
# ===========================================================================
def _c026_eod_collar_gorget_clasp() -> mf.Manifold:
    """H01: Curved Massive Horseshoe Heavy EOD Collar-Rim Gorget (182 x 86 mm flat -> deep U-shaped blast collar)."""
    # Deep U-shaped heavy EOD blast-suit collar rim curving around throat/clavicles with open upper neck U-notch!
    u_c = np.array([[-86.0, 34.0], [-66.0, 6.0], [-36.0, -16.0], [0.0, -24.0], [36.0, -16.0], [66.0, 6.0], [86.0, 34.0]])
    uL, uR = _ribbon_pair_from_centerline(u_c, np.array([12.0, 15.0, 17.5, 19.0, 17.5, 15.0, 12.0]))
    rim = clip_flat_back_mm(build_sculpted_ribbon_mm(
        uL, uR, prof_concave_fluted_band(z_foot=2.4, z_rim_in=8.8, z_rim_out=9.2, z_floor=6.8),
        n_s=92, n_u=26, z_base=-0.6, name="mud_u_rim",
    ))
    # Heavy welded reinforcement rib arching along bottom blast-lip
    l_c = np.array([[-64.0, 4.0], [-32.0, -16.0], [0.0, -24.0], [32.0, -16.0], [64.0, 4.0]])
    lL, lR = _ribbon_pair_from_centerline(l_c, np.array([4.4, 5.2, 5.6, 5.2, 4.4]))
    lip_rail = clip_flat_back_mm(build_sculpted_ribbon_mm(
        lL, lR, prof_baroque_keel(z_foot=5.8, z_peak_fn=11.4, sharpness=0.58),
        n_s=68, n_u=20, z_base=2.0, name="mud_lip",
    ))
    # Heavy central EOD cam-lock blast latch block + 8 oversized socket-head hex bolts along U-collar!
    latch = _cbox(34.0, 28.0, 12.0, bevel=1.6, cx=0.0, cy=-24.0, z0=1.2)
    latch_cut = _cbox(18.0, 10.0, 5.5, bevel=0.45, cx=0.0, cy=-24.0, z0=10.6)
    latch_bar = _cbox(14.0, 4.2, 3.0, bevel=0.4, cx=0.0, cy=-24.0, z0=9.6)
    bolts = mirror_x_union(
        _hex_bolt(36.0, -16.0, 3.0, 5.0, 10.6)
        + _hex_bolt(62.0, 4.0, 3.0, 5.0, 10.4)
        + _hex_bolt(78.0, 24.0, 3.0, 5.0, 10.2)
        + _hex_bolt(20.0, -24.0, 2.6, 5.5, 11.4)
    )
    flat = clip_flat_back_mm(rim + lip_rail + (latch - latch_cut) + latch_bar + bolts)
    brs = [_clean_bridge(-62.0, 4.0, 14.0, 3.0, 11.0, "y"), _clean_bridge(62.0, 4.0, 14.0, 3.0, 11.0, "y")]
    return apply_mw99_dome_wrap(flat + union_all(brs), r_horiz=90.0, r_vert=190.0, bridges=None, max_edge_mm=2.2)


def _c026_colossus_chest_harness_buckle() -> mf.Manifold:
    """H02: Cruciform Industrial Colossus 4-Way Chest Harness Hub (112 x 98 mm) with deep corner cutouts."""
    # Deeply notched rugged industrial cross-shaped 4-way EOD harness hub (ZERO solid block overlap!)
    outer = _mirror_poly_L(np.array([
        [0.0, 49.0], [-28.0, 49.0], [-32.0, 38.0], [-26.0, 26.0],
        [-38.0, 26.0], [-56.0, 24.0], [-56.0, -24.0], [-38.0, -26.0],
        [-26.0, -26.0], [-32.0, -38.0], [-28.0, -49.0], [0.0, -49.0],
    ]))
    plate = _bd_chamfered_plate([tuple(p) for p in outer], z_thick=8.6, top_ch=1.6, bot_ch=0.45, name="mud_chest")
    # 4-way enlarged heavy-duty EOD harness webbing strap slots!
    s_lr = mirror_x_union(_bev_slot(9.2, 34.0, 0.0, 8.8, flare=0.95, cx=42.5, cy=0.0))
    s_tb = _bev_slot(36.0, 9.2, 0.0, 8.8, flare=0.95, cx=0.0, cy=36.0) + _bev_slot(36.0, 9.2, 0.0, 8.8, flare=0.95, cx=0.0, cy=-36.0)
    bay = _cbox(44.0, 38.0, 3.0, bevel=0.75, cx=0.0, cy=0.0, z0=6.4)
    body = plate - s_lr - s_tb - bay

    # Twin sculpted C^2 armored blast-bumper roll-bars framing the center shutter bay!
    b_c = np.array([[-26.0, 18.0], [-14.0, 22.5], [14.0, 22.5], [26.0, 18.0]])
    bL, bR = _ribbon_pair_from_centerline(b_c, np.array([3.6, 4.2, 4.2, 3.6]))
    bumper_hi = clip_flat_back_mm(build_sculpted_ribbon_mm(
        bL, bR, prof_concave_fluted_band(z_foot=6.0, z_rim_in=11.4, z_rim_out=11.6, z_floor=9.2),
        n_s=56, n_u=22, z_base=2.8, name="mud_bump",
    ))
    bumpers = bumper_hi + bumper_hi.mirror([0.0, 1.0, 0.0])
    # 4 armored blast-shutter louvers + central Originite hazard octagon core + 6 heavy hex bolts!
    louvers = union_all([_cbox(36.0, 4.2, 3.6, bevel=0.65, cx=0.0, cy=ly, z0=5.8) for ly in (-11.0, -3.7, 3.7, 11.0)])
    core = _bev_poly(_reg_poly(8, 12.5, 12.5, 22.5), z_thick=8.0, bevel=1.5, z_base=3.8, name="mud_core")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.2, 5.2, z_base=8.8, z_girdle=11.6, z_apex=13.8)
    bolts = mirror_x_union(
        _hex_bolt(24.0, 40.0, 2.6, 5.5, 9.6) + _hex_bolt(24.0, -40.0, 2.6, 5.5, 9.6)
        + _hex_bolt(51.5, 14.0, 2.4, 5.5, 9.4) + _hex_bolt(51.5, -14.0, 2.4, 5.5, 9.4)
    )
    full = clip_flat_back(body + bumpers + louvers + core + gem + bolts, 0.0)
    full = apply_magnet_pocket(full, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _symmetrize_x(full)


def _c026_riveted_forearm_armor() -> mf.Manifold:
    """H03: Curved Long Heavy Riveted EOD Forearm Vambrace (88 x 134 mm flat -> elongated forearm armor)."""
    # True elongated lengthwise heavy EOD vambrace with flared elbow & wrist blast-cuff lips!
    outer = _subdiv_poly(_mirror_poly_L(np.array([
        [0.0, 67.0], [-30.0, 65.0], [-44.0, 50.0], [-36.0, 26.0], [-40.0, 0.0],
        [-36.0, -26.0], [-44.0, -50.0], [-30.0, -65.0], [0.0, -67.0],
    ])), 2.6)
    base = _bev_poly(outer, z_thick=7.0, bevel=1.6, name="mud_vambrace")
    # Twin lengthwise recessed hydraulic piston channels flanking central dorsal armor spine
    chans = mirror_x_union(_cbox(14.0, 78.0, 2.8, bevel=0.6, cx=21.0, cy=0.0, z0=5.0))
    body = base - chans

    # Heavy C^2 welded elbow & wrist bumper roll-bars arching across top & bottom ends!
    s_c = np.array([[-36.0, 48.0], [-14.0, 54.0], [14.0, 54.0], [36.0, 48.0]])
    sL, sR = _ribbon_pair_from_centerline(s_c, np.array([3.8, 4.6, 4.6, 3.8]))
    rail_hi = clip_flat_back_mm(build_sculpted_ribbon_mm(
        sL, sR, prof_concave_fluted_band(z_foot=4.8, z_rim_in=10.2, z_rim_out=10.4, z_floor=7.8),
        n_s=56, n_u=22, z_base=1.5, name="mud_v_rail",
    ))
    rails = rail_hi + rail_hi.mirror([0.0, 1.0, 0.0])
    # Central lengthwise welded blast-shield spine + twin piston rods + 8 oversized industrial hex bolts!
    spine = _cbox(20.0, 92.0, 10.2, bevel=1.6, cx=0.0, cy=0.0, z0=1.5)
    pistons = mirror_x_union(mf.Manifold.cylinder(72.0, 3.4, 3.4, circular_segments=20).rotate([-90.0, 0.0, 0.0]).translate([21.0, -36.0, 6.2]))
    bolts = mirror_x_union(union_all([
        _hex_bolt(32.0, by, 2.6, 4.0, 8.4) for by in (-52.0, -24.0, 24.0, 52.0)
    ]))
    flat = clip_flat_back_mm(body + rails + spine + pistons + bolts)
    brs = [_clean_bridge(0.0, 32.0, 16.0, 3.0, 11.5, "x"), _clean_bridge(0.0, -32.0, 16.0, 3.0, 11.5, "x")]
    return apply_mw99_dome_wrap(flat + union_all(brs), r_horiz=48.0, r_vert=260.0, bridges=None, max_edge_mm=2.2)


def _c026_heavy_strap_dring() -> mf.Manifold:
    """P01: Heavy Industrial EOD Webbing D-Ring (46 x 40 mm) with bolted flank lugs."""
    outer = _mirror_poly_L(np.array([[0.0, 20.0], [-20.0, 20.0], [-23.0, 10.0], [-23.0, -10.0], [-15.0, -20.0], [0.0, -20.0]]))
    base = _bev_poly(outer, z_thick=7.6, bevel=1.35, name="mud_dring")
    cut = _bev_slot(28.0, 20.0, 0.0, 7.6, flare=0.9, cx=0.0, cy=1.5)
    bolts = mirror_x_union(_hex_bolt(18.5, 0.0, 2.2, 4.0, 8.2))
    return _symmetrize_x(clip_flat_back((base - cut) + bolts, 0.0))


def _c026_industrial_bolt_stud() -> mf.Manifold:
    """P02: Oversized Flanged Hex Industrial Armor Bolt Stud (22 x 22 mm) with flush stitch tunnel."""
    washer = _bev_poly(_reg_poly(24, 11.0, 11.0), z_thick=4.6, bevel=0.8, name="mud_wash")
    hex_h = _bev_poly(_reg_poly(6, 7.8, 7.8, 0.0), z_thick=8.2, bevel=1.0, z_base=2.2, name="mud_hexh")
    sock = mf.Manifold.extrude(mf.CrossSection([_reg_poly(6, 3.8, 3.8, 0.0)]), 5.0).translate([0.0, 0.0, 7.4])
    full = clip_flat_back((washer + hex_h) - sock, 0.0)
    full = apply_recessed_stitch_tunnel(full, cx=0.0, cy=0.0, bar_width=3.0, bar_thick=1.25, tunnel_w=2.4, tunnel_h=1.5, pocket_len=2.6, axis="x")
    return _symmetrize_x(full)


def _c026_eod_tbar_zip_pull() -> mf.Manifold:
    """P03: Gloved-Hand Heavy T-Bar EOD Blast-Suit Zipper Pull (28 x 46 mm)."""
    stem = _cbox(9.6, 26.0, 5.0, bevel=0.85, cx=0.0, cy=4.0, z0=0.0)
    tbar = _cbox(28.0, 12.0, 6.2, bevel=1.1, cx=0.0, cy=-15.0, z0=0.0)
    grooves = union_all([_cbox(2.2, 8.0, 1.5, bevel=0.3, cx=gx, cy=-15.0, z0=5.2) for gx in (-8.0, -3.0, 3.0, 8.0)])
    eye = make_jump_ring_eyelet(0.0, 18.5, outer_r=5.2, hole_r=2.4, z_base=0.0, z_top=4.6, bevel=0.65)
    return _symmetrize_x(clip_flat_back((stem + tbar - grooves) + eye, 0.0))


def _c026_colossus_kneecap_blast_shield() -> mf.Manifold:
    """H04: Curved Pierced H-Cage Colossus Heavy EOD Kneecap Bumper (148 x 88 mm flat -> industrial blast cage)."""
    # Chunky H-shaped heavy EOD knee bumper with deep top/bottom articulation U-cutouts (±22mm center vs ±44mm outer bumper towers!)
    outer = _subdiv_poly(_mirror_poly_L(np.array([
        [0.0, 23.0], [-22.0, 23.0], [-30.0, 36.0], [-52.0, 44.0],
        [-74.0, 32.0], [-74.0, -32.0], [-52.0, -44.0], [-30.0, -36.0],
        [-22.0, -23.0], [0.0, -23.0],
    ])), 2.5)
    plate = _bev_poly(outer, z_thick=7.0, bevel=1.5, name="mud_knee")
    # Two large pierced industrial blast-vent windows bridged by horizontal hydraulic shock struts!
    vents = mirror_x_union(_bev_slot(22.0, 26.0, 0.0, 7.2, flare=0.85, cx=39.0, cy=0.0))
    body = plate - vents
    # Exposed cylindrical hydraulic shock-absorber bars spanning horizontally across each pierced vent window!
    struts = mirror_x_union(
        mf.Manifold.cylinder(30.0, 3.2, 3.2, circular_segments=20).rotate([0.0, 90.0, 0.0]).translate([24.0, 6.5, 4.6])
        + mf.Manifold.cylinder(30.0, 3.2, 3.2, circular_segments=20).rotate([0.0, 90.0, 0.0]).translate([24.0, -6.5, 4.6])
    )
    # Twin C^2 heavy welded blast-bumper roll-bars crowning the stepped H-towers!
    a_c = np.array([[-66.0, 24.0], [-48.0, 36.0], [-24.0, 18.0], [24.0, 18.0], [48.0, 36.0], [66.0, 24.0]])
    aL, aR = _ribbon_pair_from_centerline(a_c, np.array([3.6, 4.4, 4.0, 4.0, 4.4, 3.6]))
    arch_hi = clip_flat_back_mm(build_sculpted_ribbon_mm(
        aL, aR, prof_concave_fluted_band(z_foot=4.8, z_rim_in=10.6, z_rim_out=10.8, z_floor=8.2),
        n_s=72, n_u=22, z_base=1.5, name="mud_ka",
    ))
    arches = arch_hi + arch_hi.mirror([0.0, 1.0, 0.0])
    # Stepped octagonal hazard blast-shield central boss (top = 1.8 + 8.8 = 10.6 mm, clean!)
    boss = _bev_poly(_reg_poly(8, 22.0, 19.5, 22.5), z_thick=8.8, bevel=1.8, z_base=1.8, name="mud_kboss")
    boss_bay = _cbox(19.0, 12.0, 3.2, bevel=0.5, cx=0.0, cy=0.0, z0=8.2)
    bolts = mirror_x_union(
        _hex_bolt(62.0, 16.0, 2.8, 4.5, 8.6) + _hex_bolt(62.0, -16.0, 2.8, 4.5, 8.6)
        + _hex_bolt(50.0, 34.0, 2.5, 5.0, 9.6) + _hex_bolt(50.0, -34.0, 2.5, 5.0, 9.6)
    )
    flat = clip_flat_back_mm(body + struts + arches + (boss - boss_bay) + bolts)
    brs = [_clean_bridge(-58.0, 0.0, 16.0, 3.0, 11.5, "y"), _clean_bridge(58.0, 0.0, 16.0, 3.0, 11.5, "y")]
    return apply_mw99_dome_wrap(flat + union_all(brs), r_horiz=72.0, r_vert=165.0, bridges=None, max_edge_mm=2.1)


def _c026_colossus_belt_plate() -> mf.Manifold:
    """P04: Heavy Pierced Industrial EOD Blast-Belt Armor Bar (84 x 34 mm) with corner notches & flush stitch tunnels."""
    outer = _mirror_poly_L(np.array([
        [0.0, 17.0], [-22.0, 17.0], [-26.0, 12.0], [-42.0, 12.0],
        [-42.0, -12.0], [-26.0, -12.0], [-22.0, -17.0], [0.0, -17.0],
    ]))
    base = _bev_poly(outer, z_thick=7.4, bevel=1.35, name="mud_bplate")
    slots = mirror_x_union(_bev_slot(7.0, 12.0, 0.0, 7.6, flare=0.7, cx=33.0, cy=0.0))
    bars = union_all([_cbox(28.0, 3.0, 1.8, bevel=0.35, cx=0.0, cy=by, z0=6.2) for by in (-6.5, 0.0, 6.5)])
    bolts = mirror_x_union(_hex_bolt(20.0, 10.0, 2.3, 4.5, 8.2) + _hex_bolt(20.0, -10.0, 2.3, 4.5, 8.2))
    full = clip_flat_back((base - slots - bars) + bolts, 0.0)
    full = apply_recessed_stitch_tunnel(full, cx=-14.0, cy=0.0, bar_width=3.6, bar_thick=1.4, tunnel_w=2.6, tunnel_h=1.65, pocket_len=3.2, axis="x")
    full = apply_recessed_stitch_tunnel(full, cx=14.0, cy=0.0, bar_width=3.6, bar_thick=1.4, tunnel_w=2.6, tunnel_h=1.65, pocket_len=3.2, axis="x")
    return _symmetrize_x(full)


def build_c026_spec() -> dict:
    return {
        "code": "C026", "slug": "Mudrock", "name": "Mudrock (Sarkaz - Heavy Armor Hardware)",
        "palette": ["#8A94A0", "#B8382C"],
        "plate_groups": [("main", "Industrial EOD Gunmetal Armor Plates", "#8A94A0", 1), ("accent", "Colossus Hazard Crimson Latch & Strap Gear", "#B8382C", 2)],
        "parts": [
            {"id": "H01", "slug": "Curved_Heavy_EOD_Collar_Gorget", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Blast-Suit Neck Collar Rim", "mount": "2 pre-slotted 14mm underside heavy strap bridges", "plate_group": "main", "builder": _c026_eod_collar_gorget_clasp},
            {"id": "H02", "slug": "Colossus_4Way_Chest_Harness_Buckle", "qty": 1, "hero": True, "symmetric": True, "zone": "Heavy Chest Rig Harness", "mount": "4-way beveled 34mm strap slots + rear Ø8x2mm magnet pocket", "plate_group": "accent", "builder": _c026_colossus_chest_harness_buckle},
            {"id": "H03", "slug": "Curved_Riveted_Forearm_Armor_Guard", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Heavy Armored Forearms", "mount": "2 pre-slotted 16mm underside heavy strap bridges", "plate_group": "main", "builder": _c026_riveted_forearm_armor},
            {"id": "H04", "slug": "Curved_Colossus_Kneecap_Blast_Shield", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Heavy Armored Knees", "mount": "2 pre-slotted 16mm underside heavy strap bridges", "plate_group": "main", "builder": _c026_colossus_kneecap_blast_shield},
            {"id": "P01", "slug": "Heavy_EOD_Strap_DRings", "qty": 4, "symmetric": True, "zone": "Harness & Pack Straps", "mount": "Heavy beveled 28mm strap D-ring loop", "plate_group": "main", "builder": _c026_heavy_strap_dring},
            {"id": "P02", "slug": "Industrial_Bolt_Armor_Studs", "qty": 8, "symmetric": True, "zone": "Suit Armor Panel Fasteners", "mount": "Flush Z=0 recessed sew-in stitch tunnel", "plate_group": "main", "builder": _c026_industrial_bolt_stud},
            {"id": "P03", "slug": "EOD_Gloved_TBar_Zip_Pulls", "qty": 4, "symmetric": True, "zone": "Heavy Suit Zippers", "mount": "Reinforced top zipper jump-ring eyelet", "plate_group": "accent", "builder": _c026_eod_tbar_zip_pull},
            {"id": "P04", "slug": "Colossus_Armor_Belt_Plates", "qty": 4, "symmetric": True, "zone": "Heavy Waist Blast-Belt Plates", "mount": "Twin flush Z=0 recessed sew-in stitch tunnels", "plate_group": "accent", "builder": _c026_colossus_belt_plate},
        ],
        "flagged": [
            {
                "name": "Full Heavy EOD Suit Helmet",
                "print_qty": 1,
                "ref_file": "01_mudrock_wiki_wiki_Mudrock.jpg",
                "crop_frac": (0.22, 0.00, 0.78, 0.28),
                "reason": "Full multi-panel wearable EOD helmet shell exceeds accessory hardware scope and requires dedicated head-volume helmet CAD & visor fitting.",
            },
            {
                "name": "Twin Curved Sarkaz Horns",
                "print_qty": 2,
                "ref_file": "02_mudrock_wiki_wiki_Mudrock_Elite_2.jpg",
                "crop_frac": (0.36, 0.28, 0.68, 0.56),
                "reason": "Organic curved Sarkaz cranial horns (visible in unmasked E2 form) require organic sculpting rather than parametric extrusion (Zero Tripo rule).",
            },
        ],
    }


# ===========================================================================
# C027 — Eyjafjalla (Leithanien Volcanologist)
# ===========================================================================
def _c027_volcanic_crystal_hairpin_crest() -> mf.Manifold:
    """H01: Curved Leithanien Volcanic-Crystal Scholar Hairpin Crest (114 x 56 mm flat -> curved head wrap)."""
    half_w = 57.0
    xs = np.linspace(-half_w, half_w, 13)
    ys = 9.0 * np.cos(0.5 * math.pi * xs / half_w)
    hw = 5.4 - 1.5 * np.abs(xs / half_w)
    band = clip_flat_back_mm(build_sculpted_ribbon_mm(
        np.column_stack([xs, ys - hw]),
        np.column_stack([xs, ys + hw]),
        prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.4, z_rim_out=5.6, z_floor=4.0),
        n_s=80, n_u=22, z_base=-0.8, name="eyja_band",
    ))

    # Sweeping Leithanien baroque botanical filigree wreath framing the volcanic crystal cluster!
    wr_c = np.array([[10.0, 12.0], [26.0, 22.0], [42.0, 16.0], [52.0, 4.0]])
    wL, wR = _ribbon_pair_from_centerline(wr_c, np.array([3.2, 3.6, 3.0, 2.0]))
    wreath = mirror_x_union(clip_flat_back_mm(build_sculpted_ribbon_mm(
        wL, wR, prof_acanthus_blade(z_foot_L=1.8, z_foot_R=1.8, z_peak_fn=lambda s: 6.8 - 1.6 * s),
        n_s=52, n_u=20, z_base=-0.8, name="eyja_wr",
    )))

    # Cluster of 5 dramatic faceted Leithanien volcanic obsidian/lava crystal prisms erupting from center!
    def _crystal_prism(cx: float, cy: float, w_c: float, h_c: float, rot_deg: float, z_pk: float) -> mf.Manifold:
        c_pts = np.array([[0.0, h_c], [-0.5 * w_c, 0.62 * h_c], [-0.46 * w_c, 0.0], [0.46 * w_c, 0.0], [0.5 * w_c, 0.62 * h_c]], dtype=np.float64)
        c_top = np.array([[0.0, 0.84 * h_c], [-0.22 * w_c, 0.56 * h_c], [-0.20 * w_c, 0.08 * h_c], [0.20 * w_c, 0.08 * h_c], [0.22 * w_c, 0.56 * h_c]], dtype=np.float64)
        p = make_prism_from_rings([c_pts, c_pts, c_top], [0.0, 2.8, z_pk], close_bot_pt=[0.0, 0.4 * h_c, 0.0], close_top_pt=[0.0, 0.45 * h_c, z_pk + 0.8], name="volc_cryst")
        return p.rotate([0.0, 0.0, rot_deg]).translate([cx, cy, 0.0])

    crystals = (
        _crystal_prism(0.0, 6.0, 15.0, 44.0, 0.0, 8.8)
        + mirror_x_union(
            _crystal_prism(10.0, 5.0, 12.0, 34.0, -24.0, 7.6)
            + _crystal_prism(20.0, 3.0, 10.0, 25.0, -48.0, 6.8)
        )
    )
    bez = make_beveled_diamond_bezel_mm(0.0, 14.0, 9.0, 12.0, 6.4, 8.6, 3.6, 5.0, z_base=2.0, z_skirt=5.4, z_ridge=9.6, z_groove=6.8)
    gem = make_faceted_diamond_gem_mm(0.0, 14.0, 3.6, 5.0, z_base=4.5, z_girdle=8.0, z_apex=10.8)
    beads = mirror_x_union(
        make_domed_bead_mm(32.0, 16.0, 2.6, 2.6, z_base=1.5, z_foot=4.6, z_peak=7.2, n_ang=20, n_rad=7)
        + make_domed_bead_mm(44.0, 6.0, 2.5, 2.5, z_base=1.0, z_foot=4.2, z_peak=6.6, n_ang=20, n_rad=7)
    )
    flat = clip_flat_back_mm(band + wreath + crystals + bez + gem + beads)
    brs = [_clean_bridge(-32.0, 5.5, 10.4, 2.6, 8.8, "y"), _clean_bridge(32.0, 5.5, 10.4, 2.6, 8.8, "y")]
    return apply_mw99_dome_wrap(flat + union_all(brs), r_horiz=78.0, r_vert=132.0, bridges=None, max_edge_mm=2.1)


def _c027_geology_compass_cape_brooch() -> mf.Manifold:
    """H02: Openwork Triangular-Trilobe Volcanic Brass Astrolabe & Compass Brooch (100 x 106 mm)."""
    # True pierced triangular-trilobe Leithanien astrolabe frame (3 open sky quadrants + 3 protruding obsidian spires!)
    ang = np.linspace(0.0, 2.0 * math.pi, 72, endpoint=False)
    r_in = np.column_stack([26.0 * np.cos(ang), 26.0 * np.sin(ang)])
    r_out = np.column_stack([32.5 * np.cos(ang), 32.5 * np.sin(ang)])
    gimbal_ring = clip_flat_back_mm(build_closed_ring_ribbon_mm(
        r_in, r_out, prof_concave_fluted_band(z_foot=2.0, z_rim_in=7.2, z_rim_out=7.4, z_floor=5.2),
        n_u=24, z_base=-0.4, name="eyja_gimbal",
    ))
    # 3 sweeping C^2 gothic triangular-trilobe astrolabe arms curving out to 90 deg, 210 deg, 330 deg (R=54 mm!)
    tri_arms: list[mf.Manifold] = []
    for base_deg in (90.0, 210.0, 330.0):
        # Protruding faceted obsidian crystal finial spire at each triangular vertex!
        tri_arms.append(_faceted_spike(27.0, 54.0, base_deg, half_w=7.6, z_thick=6.2, z_peak=9.6))
        # Structural astrolabe spoke linking outer vertex cleanly into central compass hub
        rad = math.radians(base_deg)
        tri_arms.append(_bev_bar((0.0, 0.0), (31.0 * math.cos(rad), 31.0 * math.sin(rad)), width=5.6, z_thick=6.2, bevel=0.95))
    # Sweeping outer triangular gothic ribs linking the 3 vertex spires (forming iconic pierced triangular silhouette!)
    for idx in range(3):
        a0 = math.radians(90.0 + idx * 120.0)
        a1 = math.radians(90.0 + ((idx + 1) % 3) * 120.0)
        p0 = np.array([43.0 * math.cos(a0), 43.0 * math.sin(a0)])
        p1 = np.array([43.0 * math.cos(a1), 43.0 * math.sin(a1)])
        pm = 0.5 * (p0 + p1) * 1.18
        c_pts = np.vstack([p0, pm, p1])
        tL, tR = _ribbon_pair_from_centerline(c_pts, np.array([3.0, 3.8, 3.0]))
        tri_arms.append(clip_flat_back_mm(build_sculpted_ribbon_mm(
            tL, tR, prof_baroque_keel(z_foot=2.0, z_peak_fn=7.4, sharpness=0.64),
            n_s=44, n_u=18, z_base=-0.4, name=f"eyja_tri_{idx}",
        )))

    # 12 delicate degree tick marks on the open gimbal ring + solid central compass hub (R=17.5mm)!
    ticks = union_all([
        _cbox(4.4, 1.8, 2.0, bevel=0.3, cx=29.2, cy=0.0, z0=5.8).rotate([0.0, 0.0, k * 30.0])
        for k in range(12)
    ])
    hub = _bev_poly(_reg_poly(24, 17.5, 17.5), z_thick=6.4, bevel=1.2, name="eyja_hub")
    rose = make_radial_star_mm(0.0, 0.0, 8, 23.0, 14.5, 7.2, z_base=2.6, z_skirt=5.4, z_valley=7.4, z_apex=10.4)
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 10.5, 10.5, 7.4, 7.4, 4.2, 4.2, z_base=3.2, z_skirt=6.0, z_ridge=10.0, z_groove=7.0)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.2, 4.2, z_base=5.2, z_girdle=8.6, z_apex=11.8)
    eye = make_jump_ring_eyelet(0.0, -35.5, outer_r=5.2, hole_r=2.4, z_base=0.0, z_top=4.6, bevel=0.7)
    full = clip_flat_back(union_all([gimbal_ring, ticks, hub, rose, bez, gem, eye] + tri_arms), 0.0)
    full = add_flat_brooch_rig_mm(full, brooch_xy=(0.0, 0.0), brooch_len=26.0, magnets_xy=[(0.0, 11.0, 6.2), (0.0, -11.0, 6.2)])
    return _symmetrize_x(full)


def _c027_scalloped_scholar_waist_buckle() -> mf.Manifold:
    """H03: Openwork Circular Volcanic-Laurel Wreath Cinch Buckle (108 x 54 mm) with open center ring."""
    # True pierced circular brass laurel wreath center ring (R_in=15, R_out=25.5 mm — open center!)
    ang = np.linspace(0.0, 2.0 * math.pi, 72, endpoint=False)
    r_in = np.column_stack([15.0 * np.cos(ang), 15.0 * np.sin(ang)])
    r_out = np.column_stack([25.5 * np.cos(ang), 25.5 * np.sin(ang)])
    wreath_ring = clip_flat_back_mm(build_closed_ring_ribbon_mm(
        r_in, r_out, prof_concave_fluted_band(z_foot=2.2, z_rim_in=7.8, z_rim_out=8.0, z_floor=5.8),
        n_u=24, z_base=-0.4, name="eyja_wring",
    ))
    # Twin open curved volcanic-leaf side belt-stirrup loops spanning X = ±22..54 mm!
    loop_hi = np.array([[20.0, 14.0], [36.0, 19.0], [50.0, 12.0], [53.0, 0.0]])
    lL, lR = _ribbon_pair_from_centerline(loop_hi, np.array([3.6, 4.2, 4.0, 3.6]))
    loop_q = clip_flat_back_mm(build_sculpted_ribbon_mm(
        lL, lR, prof_acanthus_blade(z_foot_L=2.2, z_foot_R=2.2, z_peak_fn=7.8),
        n_s=44, n_u=18, z_base=-0.4, name="eyja_bloop",
    ))
    # Inner vertical belt-keeper tongue bar inside each stirrup loop
    bar_r = _bev_bar((48.0, 12.0), (48.0, -12.0), width=5.6, z_thick=6.4, bevel=1.0)
    loops = mirror_x_union(loop_q + loop_q.mirror([0.0, 1.0, 0.0]) + bar_r)

    # Top & bottom sculpted lava-crystal crown gems perched on the open laurel ring + flanking leaf beads!
    gems = (
        make_faceted_diamond_gem_mm(0.0, 22.0, 6.0, 8.6, z_base=2.2, z_girdle=6.4, z_apex=10.2)
        + make_faceted_diamond_gem_mm(0.0, -22.0, 6.0, 8.6, z_base=2.2, z_girdle=6.4, z_apex=10.2)
    )
    beads = mirror_x_union(
        make_domed_bead_mm(20.5, 0.0, 3.2, 3.2, z_base=2.5, z_foot=6.4, z_peak=9.2, n_ang=22, n_rad=8)
        + make_domed_bead_mm(15.0, 15.0, 2.5, 2.5, z_base=2.5, z_foot=6.2, z_peak=8.4, n_ang=20, n_rad=7)
        + make_domed_bead_mm(15.0, -15.0, 2.5, 2.5, z_base=2.5, z_foot=6.2, z_peak=8.4, n_ang=20, n_rad=7)
    )
    full = clip_flat_back(wreath_ring + loops + gems + beads, 0.0)
    full = apply_magnet_pocket(full, cx=-20.5, cy=0.0, dia=6.2, depth=1.9)
    full = apply_magnet_pocket(full, cx=20.5, cy=0.0, dia=6.2, depth=1.9)
    return _symmetrize_x(full)


def _c027_geological_specimen_tag() -> mf.Manifold:
    """P01: Brass Geological Field-Survey Specimen Tag (28 x 48 mm) with volcano-peak relief & lanyard eyelet."""
    outer = _mirror_poly_L(np.array([[0.0, 22.0], [-11.0, 22.0], [-14.0, 14.0], [-14.0, -16.0], [-8.0, -24.0], [0.0, -24.0]]))
    base = _bev_poly(outer, z_thick=4.6, bevel=0.95, name="eyja_tag")
    bay = _cbox(20.0, 28.0, 1.6, bevel=0.4, cx=0.0, cy=-3.0, z0=3.5)
    # Raised volcanic mountain-peak & survey ruler ticks inside recessed brass field tag!
    peak = _bev_poly(np.array([[-8.0, -11.0], [8.0, -11.0], [3.2, 2.0], [0.0, -1.0], [-3.2, 2.0]]), z_thick=5.4, bevel=0.55, z_base=2.8, name="eyja_peak")
    ticks = union_all([_cbox(12.0 if k == 0 else 8.0, 1.5, 1.5, bevel=0.25, cx=0.0, cy=6.0 + k * 3.2, z0=3.2) for k in range(3)])
    eye = make_jump_ring_eyelet(0.0, 23.0, outer_r=4.8, hole_r=2.2, z_base=0.0, z_top=4.2, bevel=0.6)
    return _symmetrize_x(clip_flat_back((base - bay) + peak + ticks + eye, 0.0))


def _c027_scholar_coat_button() -> mf.Manifold:
    """P02: 6-Petal Volcanic-Flower Scholar Coat Button (23 x 23 mm) with flush stitch tunnel."""
    ang = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
    r_o = 10.6 + 1.0 * np.cos(6.0 * ang)
    base = _bev_poly(np.column_stack([r_o * np.cos(ang), r_o * np.sin(ang)]), z_thick=5.0, bevel=0.95, name="eyja_btn")
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 6.8, 6.8, 6.8, 2.4, 2.4, z_base=2.4, z_skirt=4.8, z_valley=5.8, z_apex=7.6)
    full = clip_flat_back(base + star, 0.0)
    full = apply_recessed_stitch_tunnel(full, cx=0.0, cy=0.0, bar_width=3.0, bar_thick=1.3, tunnel_w=2.4, tunnel_h=1.5, pocket_len=2.6, axis="x")
    return _symmetrize_x(full)


def _c027_volcanic_ribbon_clasp() -> mf.Manifold:
    """P03: Faceted Lava-Crystal Diamond Ribbon Clasp (42 x 22 mm) with flush stitch tunnel."""
    outer = _mirror_poly_L(np.array([[0.0, 11.0], [-12.0, 8.5], [-21.0, 0.0], [-12.0, -8.5], [0.0, -11.0]]))
    base = _bev_poly(outer, z_thick=5.2, bevel=1.0, name="eyja_rclasp")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 7.6, 5.8, z_base=2.4, z_girdle=5.2, z_apex=7.8)
    full = clip_flat_back(base + gem, 0.0)
    full = apply_recessed_stitch_tunnel(full, cx=0.0, cy=0.0, bar_width=3.4, bar_thick=1.3, tunnel_w=2.5, tunnel_h=1.55, pocket_len=3.0, axis="x")
    return _symmetrize_x(full)


def _c027_cape_hem_medallion() -> mf.Manifold:
    """P04: Scalloped Volcanologist Cape Hem Medallion (58 x 36 mm) with compass star & flush stitch tunnels."""
    ang = np.linspace(0.0, 2.0 * math.pi, 56, endpoint=False)
    r_sc = 1.0 + 0.05 * np.cos(10.0 * ang)
    outer = _ccw(np.column_stack([29.0 * r_sc * np.cos(ang), 18.0 * r_sc * np.sin(ang)]))
    base = _bev_poly(outer, z_thick=5.8, bevel=1.15, name="eyja_hmed")
    star = make_radial_star_mm(0.0, 0.0, 8, 13.0, 8.5, 4.6, z_base=2.8, z_skirt=5.4, z_valley=6.8, z_apex=9.2)
    pearls = mirror_x_union(make_domed_bead_mm(20.0, 0.0, 2.6, 2.6, z_base=2.5, z_foot=5.6, z_peak=7.8, n_ang=20, n_rad=7))
    full = clip_flat_back(base + star + pearls, 0.0)
    full = apply_recessed_stitch_tunnel(full, cx=-14.0, cy=0.0, bar_width=3.4, bar_thick=1.3, tunnel_w=2.4, tunnel_h=1.55, pocket_len=3.0, axis="x")
    full = apply_recessed_stitch_tunnel(full, cx=14.0, cy=0.0, bar_width=3.4, bar_thick=1.3, tunnel_w=2.4, tunnel_h=1.55, pocket_len=3.0, axis="x")
    return _symmetrize_x(full)


def build_c027_spec() -> dict:
    return {
        "code": "C027", "slug": "Eyjafjalla", "name": "Eyjafjalla (Leithanien Volcanologist)",
        "palette": ["#E09848", "#463E44"],
        "plate_groups": [("main", "Leithanien Volcanic Brass & Compass Filigree", "#E09848", 1), ("accent", "Obsidian Ash Buckles & Field Tags", "#463E44", 2)],
        "parts": [
            {"id": "H01", "slug": "Curved_Volcanic_Crystal_Hairpin_Crest", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Head Scholar Hair Crest", "mount": "2 pre-slotted MW_66 underside hair-clip bridges", "plate_group": "main", "builder": _c027_volcanic_crystal_hairpin_crest},
            {"id": "H02", "slug": "Geology_Compass_LavaGem_Cape_Brooch", "qty": 1, "hero": True, "symmetric": True, "zone": "Volcanologist Cape Clasp", "mount": "Rear 26mm brooch bay + twin Ø6x2mm magnets + drop eyelet", "plate_group": "main", "builder": _c027_geology_compass_cape_brooch},
            {"id": "H03", "slug": "Scalloped_Gothic_Scholar_Waist_Buckle", "qty": 1, "hero": True, "symmetric": True, "zone": "Dress Waist Belt", "mount": "Twin open belt-stirrup loops + twin rear Ø6x2mm magnet pockets", "plate_group": "accent", "builder": _c027_scalloped_scholar_waist_buckle},
            {"id": "P01", "slug": "Brass_Geological_Specimen_Tags", "qty": 4, "symmetric": True, "zone": "Field Bag & Belt Tags", "mount": "Reinforced top lanyard jump-ring eyelet", "plate_group": "main", "builder": _c027_geological_specimen_tag},
            {"id": "P02", "slug": "Leithanien_Scholar_Coat_Buttons", "qty": 6, "symmetric": True, "zone": "Cape & Coat Front Buttons", "mount": "Flush Z=0 recessed sew-in stitch tunnel", "plate_group": "main", "builder": _c027_scholar_coat_button},
            {"id": "P03", "slug": "Volcanic_Ribbon_Clasps", "qty": 4, "symmetric": True, "zone": "Dress & Cape Ribbon Trim", "mount": "Flush Z=0 recessed sew-in stitch tunnel", "plate_group": "accent", "builder": _c027_volcanic_ribbon_clasp},
            {"id": "P04", "slug": "Leithanien_Cape_Hem_Medallions", "qty": 2, "symmetric": True, "zone": "Cape Lower Hem Trim", "mount": "Twin flush Z=0 recessed sew-in stitch tunnels", "plate_group": "main", "builder": _c027_cape_hem_medallion},
        ],
        "flagged": [
            {
                "name": "Curved Caprinae Ram Horns",
                "print_qty": 2,
                "ref_file": "01_eyjafjalla_wiki_wiki_Eyjafjalla.jpg",
                "crop_frac": (0.22, 0.00, 0.80, 0.24),
                "reason": "Spiraled organic Caprinae ram horns require dedicated 3D organic sculpting & ribbed keratin texturing rather than parametric hardware extrusion (Zero Tripo rule).",
            },
        ],
    }


# ===========================================================================
# C028 — Chen Qianyu & Angelina (Arknights: Endfield)
# ===========================================================================
def _c028_endfield_ribbon_comms_headband() -> mf.Manifold:
    """H01: Curved Endfield Tactical Earpiece & Ribbon-Comms Headband (168 x 58 mm flat -> curved head wrap)."""
    half_w = 84.0
    xs = np.linspace(-half_w, half_w, 15)
    ys = 9.0 * np.cos(0.5 * math.pi * xs / half_w)
    hw = 5.2 - 1.2 * np.abs(xs / half_w)
    band = clip_flat_back_mm(build_sculpted_ribbon_mm(
        np.column_stack([xs, ys - hw]),
        np.column_stack([xs, ys + hw]),
        prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.4, z_rim_out=5.6, z_floor=4.0),
        n_s=92, n_u=24, z_base=-0.8, name="ef28_band",
    ))

    # Chen Qianyu iconic twin angled C^2 tech-ribbon bow wings rising symmetrically from headband!
    rw1_c = np.array([[6.0, 12.0], [26.0, 26.0], [50.0, 34.0], [66.0, 26.0]])
    r1L, r1R = _ribbon_pair_from_centerline(rw1_c, np.array([3.8, 5.2, 5.6, 2.2]))
    rib_wing_up = clip_flat_back_mm(build_sculpted_ribbon_mm(
        r1L, r1R, prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=lambda s: 7.4 - 1.6 * s),
        n_s=56, n_u=22, z_base=-0.6, min_tip_w_mm=1.8, name="ef28_rw1",
    ))
    rw2_c = np.array([[8.0, 7.0], [26.0, 14.0], [44.0, 15.0], [56.0, 8.0]])
    r2L, r2R = _ribbon_pair_from_centerline(rw2_c, np.array([3.0, 3.6, 3.4, 2.0]))
    rib_wing_lo = clip_flat_back_mm(build_sculpted_ribbon_mm(
        r2L, r2R, prof_concave_fluted_band(z_foot=2.0, z_rim_in=6.8, z_rim_out=7.0, z_floor=4.8),
        n_s=48, n_u=20, z_base=-0.6, name="ef28_rw2",
    ))

    # Flanking stepped hexagonal Endfield comms-transceiver ear pods at ±72 mm!
    pod_r = _bev_poly(_reg_poly(6, 15.0, 18.0, 90.0), z_thick=8.2, bevel=1.5, name="ef28_pod").translate([70.0, 2.0, 0.0])
    pod_vent = _cbox(10.0, 12.0, 2.4, bevel=0.4, cx=70.0, cy=2.0, z0=6.6)
    pod_rib = _cbox(8.0, 2.4, 2.0, bevel=0.35, cx=70.0, cy=5.0, z0=6.4) + _cbox(8.0, 2.4, 2.0, bevel=0.35, cx=70.0, cy=-1.0, z0=6.4)
    pod_bolt = _hex_bolt(70.0, 14.0, 2.1, 5.0, 8.8) + _hex_bolt(70.0, -10.0, 2.1, 5.0, 8.8)
    pods = mirror_x_union((pod_r - pod_vent) + pod_rib + pod_bolt + rib_wing_up + rib_wing_lo)

    # Central Endfield faceted cyan telemetry knot diamond
    bez = make_beveled_diamond_bezel_mm(0.0, 11.0, 10.5, 13.5, 7.4, 9.6, 4.0, 5.6, z_base=0.0, z_skirt=3.2, z_ridge=8.2, z_groove=5.4)
    gem = make_faceted_diamond_gem_mm(0.0, 11.0, 4.0, 5.4, z_base=3.0, z_girdle=6.8, z_apex=9.8)
    flat = clip_flat_back_mm(band + pods + bez + gem)
    xb = 66.0
    yb = 9.0 * math.cos(0.5 * math.pi * xb / half_w)
    brs = [
        _clean_bridge(0.0, 9.0, 10.4, 2.6, 8.8, "y"),
        _clean_bridge(-xb, yb, 10.4, 2.6, 8.8, "y"),
        _clean_bridge(xb, yb, 10.4, 2.6, 8.8, "y"),
    ]
    return apply_mw99_dome_wrap(flat + union_all(brs), r_horiz=80.5, r_vert=135.0, bridges=None, max_edge_mm=2.1)


def _c028_endfield_swordwing_chest_badge() -> mf.Manifold:
    """H02: Endfield Industries Chamfered Sword-Wing Chest Badge (92 x 66 mm)."""
    # Crisp chamfered hexagonal Endfield core plate
    core_hex = _reg_poly(6, 28.0, 32.0, 90.0)
    plaque = _bd_chamfered_plate([tuple(p) for p in core_hex], z_thick=7.4, top_ch=1.5, bot_ch=0.4, name="ef28_core")
    bay_in = _offset_in(core_hex, 5.6)
    bay_top = _offset_in(core_hex, 4.4)
    bay_cut = make_prism_from_rings([bay_in, bay_top, bay_top], [4.4, 7.5, 9.6], close_bot_pt=[0, 0, 4.4], close_top_pt=[0, 0, 9.6])
    body = plaque - bay_cut

    # Sweeping 3-blade layered C^2 cyber-sword wings flaring boldly outward to ±46 mm!
    wings_r: list[mf.Manifold] = []
    for (y0, y1, x_tip, hw0, z_pk) in [
        (14.0, 26.0, 46.0, 4.2, 8.8),
        (2.0, 10.0, 44.0, 4.0, 8.4),
        (-10.0, -6.0, 38.0, 3.4, 7.8),
    ]:
        w_c = np.array([[18.0, y0], [32.0, 0.5 * (y0 + y1) + 2.0], [x_tip, y1]])
        wL, wR = _ribbon_pair_from_centerline(w_c, np.array([hw0, 0.88 * hw0, 1.4]))
        wings_r.append(clip_flat_back_mm(build_sculpted_ribbon_mm(
            wL, wR, prof_acanthus_blade(z_foot_L=2.2, z_foot_R=2.2, z_peak_fn=lambda s, zp=z_pk: zp - 1.8 * s),
            n_s=44, n_u=18, z_base=-0.4, min_tip_w_mm=1.6, name="ef28_sw",
        )))
    wings = mirror_x_union(union_all(wings_r))
    # Central vertical Endfield cyber-sword spine & faceted cyan diamond!
    sword = _bev_bar((0.0, -24.0), (0.0, 26.0), width=6.4, z_thick=8.6, bevel=1.2)
    bez = make_beveled_diamond_bezel_mm(0.0, 2.0, 12.5, 16.5, 8.8, 11.8, 4.8, 6.8, z_base=3.0, z_skirt=5.6, z_ridge=10.0, z_groove=7.0)
    gem = make_faceted_diamond_gem_mm(0.0, 2.0, 4.8, 6.6, z_base=5.0, z_girdle=8.6, z_apex=11.6)
    bolts = mirror_x_union(_hex_bolt(20.5, 12.0, 2.1, 4.0, 8.0) + _hex_bolt(20.5, -12.0, 2.1, 4.0, 8.0))
    full = clip_flat_back(body + wings + sword + bez + gem + bolts, 0.0)
    full = add_flat_brooch_rig_mm(full, brooch_xy=(0.0, 0.0), brooch_len=28.0, magnets_xy=[(0.0, 15.0, 8.2), (0.0, -15.0, 8.2)])
    return _symmetrize_x(full)


def _c028_antigrav_tech_forearm_cuff() -> mf.Manifold:
    """H03: Curved Open-Orbit Anti-Gravity Tech Forearm Emitter Cuff (132 x 86 mm flat -> openwork grav emitter)."""
    # Futuristic openwork split-orbit Endfield anti-gravity emitter frame (ZERO generic oval slab!)
    # Sweeping twin outer C^2 toroidal emitter yoke arms curving around an open central grav-ring!
    yoke_c = np.array([[14.0, 36.0], [40.0, 32.0], [60.0, 12.0], [60.0, -12.0], [40.0, -32.0], [14.0, -36.0]])
    yL, yR = _ribbon_pair_from_centerline(yoke_c, np.array([4.8, 6.2, 7.0, 7.0, 6.2, 4.8]))
    yokes = mirror_x_union(clip_flat_back_mm(build_sculpted_ribbon_mm(
        yL, yR, prof_concave_fluted_band(z_foot=2.0, z_rim_in=8.2, z_rim_out=8.4, z_floor=6.0),
        n_s=72, n_u=24, z_base=-0.6, name="ef28_yoke",
    )))
    # Top/bottom sculpted grav-bridge bars + twin horizontal telemetry emitter rails linking center core to outer yokes!
    bars = (
        _bev_bar((-18.0, 35.0), (18.0, 35.0), width=7.2, z_thick=6.8, bevel=1.1)
        + _bev_bar((-18.0, -35.0), (18.0, -35.0), width=7.2, z_thick=6.8, bevel=1.1)
        + _bev_bar((-58.0, 0.0), (58.0, 0.0), width=9.5, z_thick=7.2, bevel=1.2)
        + _bev_bar((0.0, -35.0), (0.0, 35.0), width=8.5, z_thick=7.2, bevel=1.2)
    )
    # Central concentric open anti-gravity emitter ring + glowing cyan grav-core star + side telemetry fins!
    ang_r = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
    o_r = np.column_stack([24.0 * np.cos(ang_r), 24.0 * np.sin(ang_r)])
    i_r = np.column_stack([16.5 * np.cos(ang_r), 16.5 * np.sin(ang_r)])
    orbit = make_beveled_frame_ring(o_r, 0.5 * (o_r + i_r), i_r, z_base=0.0, z_outer_lip=3.2, z_ridge=8.6, z_inner_lip=3.2, name="ef28_orb")
    hub = _bev_poly(_reg_poly(8, 12.0, 12.0, 22.5), z_thick=7.4, bevel=1.2, name="ef28_hub")
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 17.0, 17.0, 17.0, 4.6, 4.6, z_base=2.2, z_skirt=5.6, z_valley=8.0, z_apex=11.4)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.4, 5.4, z_base=5.5, z_girdle=9.0, z_apex=12.4)
    fins = mirror_x_union(
        _bev_bar((54.0, 22.0), (66.0, 32.0), width=5.6, z_thick=6.4, bevel=0.95)
        + _bev_bar((54.0, -22.0), (66.0, -32.0), width=5.6, z_thick=6.4, bevel=0.95)
        + _hex_bolt(58.0, 0.0, 2.5, 3.0, 8.2)
    )
    flat = clip_flat_back_mm(yokes + bars + orbit + hub + star + gem + fins)
    brs = [_clean_bridge(-52.0, 0.0, 12.0, 2.8, 10.0, "y"), _clean_bridge(52.0, 0.0, 12.0, 2.8, 10.0, "y")]
    return apply_mw99_dome_wrap(flat + union_all(brs), r_horiz=48.0, r_vert=215.0, bridges=None, max_edge_mm=2.0)


def _c028_endfield_hex_lapel_pin() -> mf.Manifold:
    """P01: Split-Chevron Notched Endfield Hex Lapel Pin (30 x 34 mm) with flush stitch tunnel."""
    outer = _mirror_poly_L(np.array([[0.0, 17.0], [-15.0, 9.0], [-13.0, 0.0], [-15.0, -9.0], [0.0, -17.0]]))
    base = _bev_poly(outer, z_thick=5.6, bevel=1.0, name="ef28_lpin")
    chev = _bev_poly(np.array([[0.0, 9.0], [-8.5, -2.0], [-8.5, -6.5], [0.0, 3.5], [8.5, -6.5], [8.5, -2.0]]), z_thick=7.4, bevel=0.6, z_base=3.0, name="ef28_lchev")
    full = clip_flat_back(base + chev, 0.0)
    full = apply_recessed_stitch_tunnel(full, cx=0.0, cy=0.0, bar_width=3.2, bar_thick=1.3, tunnel_w=2.4, tunnel_h=1.55, pocket_len=2.8, axis="x")
    return _symmetrize_x(full)


def _c028_endfield_belt_keeper() -> mf.Manifold:
    """P02: Faceted Sci-Fi Endfield Tactical Belt Keeper (42 x 18 mm) with telemetry top notches."""
    outer = _cbox(42.0, 18.0, 11.8, bevel=1.4, cx=0.0, cy=0.0, z0=0.0)
    tun = _bev_slot(29.0, 22.0, 2.2, 7.6, flare=0.6, cx=0.0, cy=0.0)
    # Angled central telemetry V-notch + twin side hex micro-studs
    notch = _cbox(12.0, 5.0, 1.8, bevel=0.4, cx=0.0, cy=0.0, z0=10.6)
    studs = mirror_x_union(make_domed_bead_mm(13.0, 0.0, 2.0, 2.0, z_base=9.0, z_foot=11.4, z_peak=12.6, n_ang=18, n_rad=6))
    return _symmetrize_x(clip_flat_back((outer - tun - notch) + studs, 0.0))


def _c028_endfield_lanyard_clip() -> mf.Manifold:
    """P03: Chamfered Endfield Field Lanyard Clasp Fob (28 x 54 mm)."""
    outer = _mirror_poly_L(np.array([[0.0, 27.0], [-14.0, 27.0], [-14.0, 6.0], [-10.0, -14.0], [0.0, -20.0]]))
    base = _bev_poly(outer, z_thick=5.8, bevel=1.05, name="ef28_lan")
    slot = _bev_slot(17.0, 5.0, 0.0, 5.8, flare=0.75, cx=0.0, cy=19.5)
    gem = make_faceted_diamond_gem_mm(0.0, -1.0, 5.8, 8.6, z_base=2.5, z_girdle=5.8, z_apex=8.4)
    hook = make_jump_ring_eyelet(0.0, -23.0, outer_r=6.0, hole_r=2.8, z_base=0.0, z_top=5.0, bevel=0.75, n_seg=36)
    return _symmetrize_x(clip_flat_back((base - slot) + gem + hook, 0.0))


def _c028_endfield_antigrav_waist_buckle() -> mf.Manifold:
    """H04: Asymmetric Diagonal Sci-Fi Endfield Quick-Release Cobra-Latch Buckle (130 x 56 mm, asymmetric)."""
    # Sleek cyberpunk diagonal quick-release cobra-latch with asymmetric pinch-release ears on +X & slanted belt stirrup on -X!
    outer = _ccw(np.array([
        [-64.0, -14.0], [-42.0, -22.0], [10.0, -22.0], [26.0, -28.0], [42.0, -28.0],
        [46.0, -16.0], [64.0, -10.0], [66.0, 8.0], [44.0, 18.0], [34.0, 28.0],
        [14.0, 28.0], [2.0, 20.0], [-48.0, 22.0], [-62.0, 12.0],
    ], dtype=np.float64))
    plate = _bev_poly(outer, z_thick=7.4, bevel=1.45, name="ef28_wbuck")
    # Slanted belt slots (strictly closed inside solid frame walls!) + pierced hexagonal anti-gravity emitter window!
    slot_L = _bev_slot(7.0, 21.0, 0.0, 7.6, flare=0.8, cx=-45.5, cy=0.0).rotate([0.0, 0.0, -10.0])
    slot_R = _bev_slot(7.0, 16.0, 0.0, 7.6, flare=0.8, cx=50.5, cy=-1.5).rotate([0.0, 0.0, -10.0])
    hex_win = mf.Manifold.extrude(mf.CrossSection([_reg_poly(6, 11.5, 11.5, 30.0)]), 12.0).translate([-4.0, 0.0, -1.5])
    bay = _cbox(26.0, 10.0, 2.2, bevel=0.45, cx=24.0, cy=0.0, z0=5.8)
    body = plate - slot_L - slot_R - hex_win - bay

    # Sweeping C^2 Endfield asymmetric grav-field conduit rails hugging the pierced hex core!
    a1_c = np.array([[-32.0, 14.0], [-14.0, 17.5], [10.0, 16.5], [26.0, 22.0], [36.0, 16.0]])
    a1L, a1R = _ribbon_pair_from_centerline(a1_c, np.array([3.2, 3.8, 3.8, 3.6, 2.4]))
    rail_hi = clip_flat_back_mm(build_sculpted_ribbon_mm(
        a1L, a1R, prof_concave_fluted_band(z_foot=4.8, z_rim_in=9.8, z_rim_out=10.0, z_floor=7.4),
        n_s=60, n_u=22, z_base=2.4, name="ef28_rhi",
    ))
    a2_c = np.array([[-32.0, -14.0], [-10.0, -17.0], [16.0, -18.0], [34.0, -23.0], [42.0, -14.0]])
    a2L, a2R = _ribbon_pair_from_centerline(a2_c, np.array([3.2, 3.8, 3.8, 3.6, 2.4]))
    rail_lo = clip_flat_back_mm(build_sculpted_ribbon_mm(
        a2L, a2R, prof_baroque_keel(z_foot=4.8, z_peak_fn=9.8, sharpness=0.66),
        n_s=60, n_u=20, z_base=2.4, name="ef28_rlo",
    ))
    # Hex emitter collar ring + angled quick-release latch paddle + heavy tactical hex bolts!
    hex_collar = _ring_frame_poly(_reg_poly(6, 16.5, 16.5, 30.0), 4.6, 2.6, 7.0, 9.6, "ef28_hcol").translate([-4.0, 0.0, 0.0])
    paddle = _cbox(18.0, 14.0, 4.0, bevel=0.8, cx=24.0, cy=0.0, z0=5.6)
    bolts = (
        _hex_bolt(-34.0, 2.0, 2.4, 4.0, 8.2) + _hex_bolt(34.0, 14.0, 2.2, 4.0, 8.2)
        + _hex_bolt(36.0, -15.0, 2.2, 4.0, 8.2) + _hex_bolt(58.0, -1.0, 2.2, 4.0, 8.0)
    )
    full = clip_flat_back(body + rail_hi + rail_lo + hex_collar + paddle + bolts, 0.0)
    full = apply_magnet_pocket(full, cx=24.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground(full, True)


def _c028_sleeve_telemetry_plate() -> mf.Manifold:
    """P04: Slanted Parallelogram Endfield Telemetry Fin Plate (74 x 30 mm, asymmetric) with flush stitch tunnels."""
    outer = _ccw(np.array([
        [-37.0, -15.0], [22.0, -15.0], [37.0, 5.0], [31.0, 15.0], [-24.0, 15.0], [-37.0, -3.0],
    ], dtype=np.float64))
    base = _bev_poly(outer, z_thick=6.2, bevel=1.15, name="ef28_splate")
    vents = _cbox(12.0, 2.4, 1.8, bevel=0.35, cx=16.0, cy=5.0, z0=4.9) + _cbox(12.0, 2.4, 1.8, bevel=0.35, cx=-16.0, cy=-5.0, z0=4.9)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.4, 8.6, z_base=3.0, z_girdle=6.2, z_apex=8.8, rot_deg=-15.0)
    bolts = _hex_bolt(24.0, 6.0, 2.1, 3.5, 6.8) + _hex_bolt(-24.0, -6.0, 2.1, 3.5, 6.8)
    full = clip_flat_back((base - vents) + gem + bolts, 0.0)
    full = apply_recessed_stitch_tunnel(full, cx=-14.0, cy=0.0, bar_width=3.4, bar_thick=1.3, tunnel_w=2.4, tunnel_h=1.55, pocket_len=3.0, axis="x")
    full = apply_recessed_stitch_tunnel(full, cx=14.0, cy=0.0, bar_width=3.4, bar_thick=1.3, tunnel_w=2.4, tunnel_h=1.55, pocket_len=3.0, axis="x")
    return _ground(full, True)


def build_c028_spec() -> dict:
    return {
        "code": "C028", "slug": "ChenQianyu_Angelina", "name": "Chen Qianyu & Angelina (Arknights: Endfield)",
        "palette": ["#68C4E0", "#262A34"],
        "plate_groups": [("main", "Endfield Cyber-Cyan Comms & Grav Hardware", "#68C4E0", 1), ("accent", "Endfield Tactical Charcoal Badges & Keepers", "#262A34", 2)],
        "parts": [
            {"id": "H01", "slug": "Curved_Endfield_RibbonComms_Headband", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Head Tactical Ribbon-Comms Band", "mount": "3 pre-slotted MW_66 underside hair-clip bridges", "plate_group": "main", "builder": _c028_endfield_ribbon_comms_headband},
            {"id": "H02", "slug": "Endfield_SwordWing_Chest_Badge", "qty": 1, "hero": True, "symmetric": True, "zone": "Uniform Chest Insignia", "mount": "Rear 28mm brooch bay + twin Ø8x2mm magnet pockets", "plate_group": "accent", "builder": _c028_endfield_swordwing_chest_badge},
            {"id": "H03", "slug": "Curved_AntiGravity_Tech_Forearm_Cuff", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Forearms / Anti-Grav Emitter Cuffs", "mount": "2 pre-slotted 12mm underside elastic cuff bridges", "plate_group": "main", "builder": _c028_antigrav_tech_forearm_cuff},
            {"id": "H04", "slug": "Endfield_AntiGrav_Waist_Belt_Buckle", "qty": 1, "hero": True, "symmetric": False, "zone": "Tactical Waist Belt", "mount": "Slanted beveled belt slots + rear Ø8x2mm magnet pocket", "plate_group": "accent", "builder": _c028_endfield_antigrav_waist_buckle},
            {"id": "P01", "slug": "Endfield_Hex_Lapel_Pins", "qty": 4, "symmetric": True, "zone": "Collar & Lapel Pins", "mount": "Flush Z=0 recessed sew-in stitch tunnel", "plate_group": "accent", "builder": _c028_endfield_hex_lapel_pin},
            {"id": "P02", "slug": "Endfield_Tactical_Belt_Keepers", "qty": 4, "symmetric": True, "zone": "Utility Belt Straps", "mount": "Slip-on beveled 29mm strap tunnel", "plate_group": "accent", "builder": _c028_endfield_belt_keeper},
            {"id": "P03", "slug": "Endfield_Field_Lanyard_Clips", "qty": 2, "symmetric": True, "zone": "Lanyard & Harness Attachments", "mount": "Top 17mm webbing slot + lower reinforced hook eyelet", "plate_group": "main", "builder": _c028_endfield_lanyard_clip},
            {"id": "P04", "slug": "Endfield_Sleeve_Telemetry_Plates", "qty": 2, "symmetric": False, "zone": "Jacket Sleeve Trim Plates", "mount": "Twin flush Z=0 recessed sew-in stitch tunnels", "plate_group": "main", "builder": _c028_sleeve_telemetry_plate},
        ],
    }


# ===========================================================================
# 3. Registry, Deep 28-Char Distinctness/SHA/Richness Auditor & Hero Collage
# ===========================================================================
ALL_SPECS = [
    build_c017_spec,
    build_c018_spec,
    build_c019_spec,
    build_c020_spec,
    build_c021_spec,
    build_c022_spec,
    build_c023_spec,
    build_c024_spec,
    build_c025_spec,
    build_c026_spec,
    build_c027_spec,
    build_c028_spec,
]


def _rasterize_xy_filled_masks(tm: trimesh.Trimesh, res_mm: float = 1.0, half_mm: float = 140.0) -> tuple[np.ndarray, np.ndarray]:
    """Exact 1.0 mm filled-triangle 2D XY silhouette rasterization (both centered & bbox-min aligned)."""
    verts = np.asarray(tm.vertices, dtype=np.float64)
    faces = np.asarray(tm.faces, dtype=np.int64)
    bmin = tm.bounds[0]
    bmax = tm.bounds[1]
    ctr = 0.5 * (bmin + bmax)

    # Filter non-degenerate XY projected triangles to keep exact filled projection fast
    vxy = verts[:, :2]
    p0 = vxy[faces[:, 0]]
    p1 = vxy[faces[:, 1]]
    p2 = vxy[faces[:, 2]]
    area2 = np.abs((p1[:, 0] - p0[:, 0]) * (p2[:, 1] - p0[:, 1]) - (p1[:, 1] - p0[:, 1]) * (p2[:, 0] - p0[:, 0]))
    keep = area2 > 1e-3
    p0, p1, p2 = p0[keep], p1[keep], p2[keep]

    sz_c = int(round(2.0 * half_mm / res_mm)) + 1
    im_c = Image.new("1", (sz_c, sz_c), 0)
    dr_c = ImageDraw.Draw(im_c)
    ox_c = half_mm - ctr[0]
    oy_c = half_mm - ctr[1]
    inv = 1.0 / res_mm
    c0x = (p0[:, 0] + ox_c) * inv
    c0y = (p0[:, 1] + oy_c) * inv
    c1x = (p1[:, 0] + ox_c) * inv
    c1y = (p1[:, 1] + oy_c) * inv
    c2x = (p2[:, 0] + ox_c) * inv
    c2y = (p2[:, 1] + oy_c) * inv
    for x0, y0, x1, y1, x2, y2 in zip(c0x, c0y, c1x, c1y, c2x, c2y):
        dr_c.polygon(((x0, y0), (x1, y1), (x2, y2)), fill=1)

    sz_b = int(round(260.0 / res_mm)) + 1
    im_b = Image.new("1", (sz_b, sz_b), 0)
    dr_b = ImageDraw.Draw(im_b)
    b0x = (p0[:, 0] - bmin[0] + 4.0) * inv
    b0y = (p0[:, 1] - bmin[1] + 4.0) * inv
    b1x = (p1[:, 0] - bmin[0] + 4.0) * inv
    b1y = (p1[:, 1] - bmin[1] + 4.0) * inv
    b2x = (p2[:, 0] - bmin[0] + 4.0) * inv
    b2y = (p2[:, 1] - bmin[1] + 4.0) * inv
    for x0, y0, x1, y1, x2, y2 in zip(b0x, b0y, b1x, b1y, b2x, b2y):
        dr_b.polygon(((x0, y0), (x1, y1), (x2, y2)), fill=1)

    return np.asarray(im_c, dtype=bool), np.asarray(im_b, dtype=bool)


def _mesh_surface_sep(tm_a: trimesh.Trimesh, tm_b: trimesh.Trimesh) -> float:
    """Compute centered symmetric mean 3D surface separation (mm) between two meshes."""
    pts_a, _ = trimesh.sample.sample_surface(tm_a, 4000)
    pts_b, _ = trimesh.sample.sample_surface(tm_b, 4000)
    pts_a = np.asarray(pts_a, dtype=np.float64) - 0.5 * (tm_a.bounds[0] + tm_a.bounds[1])
    pts_b = np.asarray(pts_b, dtype=np.float64) - 0.5 * (tm_b.bounds[0] + tm_b.bounds[1])
    da, _ = cKDTree(pts_b).query(pts_a, k=1)
    db, _ = cKDTree(pts_a).query(pts_b, k=1)
    return 0.5 * (float(np.mean(da)) + float(np.mean(db)))


def run_full_mw104_audit(series_root: Path) -> dict[str, Any]:
    """
    Verify across ALL 28 MW_104 characters (C001–C028) & ALL active heroes (flat + curved!):
      1. audit_series_distinctness() -> 0 hero fingerprint duplicates
      2. Zero unflagged duplicate SHA-256 across ALL P* and H* STLs (except shared_utility=True!)
      3. Anti-padding richness check on all C017–C028 heroes (tris >= 2000 AND (uniq_normals >= 600 OR tris/facets <= 10.0))
      4. Exact 1.0 mm filled-triangle 2D XY silhouette IoU (both centered & bbox-min) across ALL active heroes (flat + curved)
         in ALL 28 Operators (C001–C028) -> ASSERT 0 Batch-2-involved pairs have max(IoU_c, IoU_bmin) >= 0.74!
    """
    print("\n" + "=" * 78)
    print("RUNNING FULL 28-CHARACTER MW_104 EXACT 1.0mm FILLED-TRIANGLE AUDIT (ALL HEROES)")
    print("=" * 78, flush=True)

    dist = audit_series_distinctness(series_root)
    print(f"  [G5 DISTINCT] chars={dist['characters_scanned']}, heroes={dist['heroes_scanned']}, dupes={len(dist['duplicates'])}")

    sha_map: dict[str, list[dict[str, Any]]] = {}
    hero_meshes: list[dict[str, Any]] = []
    richness_fails: list[str] = []

    for cdir in sorted(series_root.glob("C*")):
        mp = cdir / "ACCESSORY_MANIFEST.json"
        if not mp.exists():
            continue
        man = json.loads(mp.read_text(encoding="utf-8"))
        code = str(man.get("code", ""))
        pid = str(man.get("project_id", cdir.name))
        stl_dir = cdir / "05_Final_STL_Under500k"
        for p in man.get("pieces", []):
            uid = str(p["id"])
            sp = stl_dir / p["file"]
            if not sp.exists():
                continue
            sha = hashlib.sha256(sp.read_bytes()).hexdigest()
            is_util = bool(p.get("shared_utility", False))
            is_clean = bool(p.get("optional_clean", False))
            if not is_util and not is_clean:
                sha_map.setdefault(sha, []).append({"pid": pid, "id": uid, "file": p["file"]})

            is_hero = bool(p.get("mw99_bespoke_hero")) or uid.startswith("H")
            if is_hero and not is_clean and not is_util:
                tm = trimesh.load(sp, force="mesh")
                tris = int(len(tm.faces))
                uniq_n = int(len(np.unique(np.round(tm.face_normals, 2), axis=0)))
                t_per_f = float(tris) / float(max(1, len(tm.facets)))
                mask_c, mask_b = _rasterize_xy_filled_masks(tm, res_mm=1.0)
                hero_meshes.append({
                    "code": code, "pid": pid, "id": uid, "file": p["file"],
                    "curved": bool(p.get("curved_mw99_style", False)),
                    "tm": tm, "dims": tm.extents.tolist(),
                    "mask_c": mask_c, "mask_b": mask_b,
                    "area_c": int(mask_c.sum()), "area_b": int(mask_b.sum()),
                })
                if code >= "C017":
                    if tris < 2000 or (uniq_n < 600 and t_per_f > 10.0):
                        richness_fails.append(f"{pid}-{uid} ({p['file']}): tris={tris}, uniq_n={uniq_n}, t/f={t_per_f:.1f}")
                    else:
                        print(f"  [G3 RICH OK] {pid}-{uid:4s} | {tris:6,d} tris | uniq_n={uniq_n:5d} | t/f={t_per_f:4.1f}")

    sha_dupes = [
        {"sha": sha[:12], "entries": ents}
        for sha, ents in sha_map.items()
        if len({e["pid"] for e in ents}) >= 2
    ]
    print(f"  [SHA CHECK] Unflagged cross-character STL SHA duplicates: {len(sha_dupes)}")
    for sd in sha_dupes:
        print("    [DUP SHA!]", sd)

    # Exact 1.0 mm filled-triangle 2D XY silhouette IoU across ALL active heroes (flat + curved + cross-type) in C001–C028!
    near_dupes: list[str] = []
    worst_iou = 0.0
    worst_desc = ""
    n_h = len(hero_meshes)
    for i in range(n_h):
        ha = hero_meshes[i]
        for j in range(i + 1, n_h):
            hb = hero_meshes[j]
            if ha["code"] < "C017" and hb["code"] < "C017":
                continue
            if ha["pid"] == hb["pid"]:
                continue
            inter_c = int(np.logical_and(ha["mask_c"], hb["mask_c"]).sum())
            uni_c = ha["area_c"] + hb["area_c"] - inter_c
            iou_c = (inter_c / float(uni_c)) if uni_c else 0.0

            inter_b = int(np.logical_and(ha["mask_b"], hb["mask_b"]).sum())
            uni_b = ha["area_b"] + hb["area_b"] - inter_b
            iou_b = (inter_b / float(uni_b)) if uni_b else 0.0

            iou_max = max(iou_c, iou_b)
            if iou_max > worst_iou:
                worst_iou = iou_max
                worst_desc = f"{ha['pid']}-{ha['id']} vs {hb['pid']}-{hb['id']} (IoU_c={iou_c:.3f}, IoU_bmin={iou_b:.3f})"

            if iou_max >= 0.74:
                sep = _mesh_surface_sep(ha["tm"], hb["tm"])
                tag = "CURVED" if (ha["curved"] and hb["curved"]) else ("FLAT" if (not ha["curved"] and not hb["curved"]) else "CROSS")
                near_dupes.append(
                    f"[{tag}] {ha['pid']}-{ha['id']} vs {hb['pid']}-{hb['id']}: "
                    f"IoU_c={iou_c:.3f}, IoU_bmin={iou_b:.3f}, sep={sep:.2f}mm"
                )
            elif iou_max >= 0.65 and ha["curved"] and hb["curved"]:
                sep = _mesh_surface_sep(ha["tm"], hb["tm"])
                if sep < 4.0:
                    near_dupes.append(
                        f"[CURVED SEP<4] {ha['pid']}-{ha['id']} vs {hb['pid']}-{hb['id']}: "
                        f"IoU_c={iou_c:.3f}, IoU_bmin={iou_b:.3f}, sep={sep:.2f}mm"
                    )
                else:
                    print(f"  [CURVED OK] {ha['pid']}-{ha['id']} vs {hb['pid']}-{hb['id']}: IoU_c={iou_c:.3f}, IoU_bmin={iou_b:.3f}, sep={sep:.2f}mm")

    print(f"  [1mm SILHOUETTE CHECK] Scanned ALL {n_h} active heroes (flat+curved) across C001-C028.")
    print(f"  [1mm WORST B2 PAIR]    max_IoU={worst_iou:.3f} -> {worst_desc}")
    print(f"  [1mm VIOLATIONS >=0.74 or curved sep<4mm@0.65+]: {len(near_dupes)}")
    for nd in near_dupes:
        print("    [OVERLAP FAIL!]", nd)
    print(f"  [G3 CHECK]  Hero richness failures: {len(richness_fails)}")
    for rf in richness_fails:
        print("    [RICH FAIL!]", rf)

    ok = dist["passed"] and len(sha_dupes) == 0 and len(near_dupes) == 0 and len(richness_fails) == 0
    return {
        "passed": ok,
        "distinctness": dist,
        "sha_dupes": sha_dupes,
        "near_dupes": near_dupes,
        "richness_fails": richness_fails,
        "worst_iou": worst_iou,
        "worst_desc": worst_desc,
    }


def build_b2_heroes_collage(series_root: Path, out_jpg: Path) -> Path:
    """Stitch all 12 C017–C028 05_MW_104_C0XX_Bespoke_Heroes_Proof.png into a compact 1280px review collage."""
    boards: list[tuple[str, Path]] = []
    for code_num in range(17, 29):
        code = f"C{code_num:03d}"
        cdirs = list(series_root.glob(f"{code}_*"))
        if not cdirs:
            continue
        p = cdirs[0] / "07_Real_Print_Photos" / f"05_MW_104_{code}_Bespoke_Heroes_Proof.png"
        if p.exists():
            boards.append((cdirs[0].name, p))

    if not boards:
        raise FileNotFoundError("No C017–C028 Bespoke Heroes Proof PNGs found to stitch!")

    cols = 2
    rows = (len(boards) + cols - 1) // cols
    cell_w = 640
    # Resize each hero board proportionally to width=630 keeping exact aspect ratio
    resized: list[Image.Image] = []
    max_h = 0
    for _, bp in boards:
        with Image.open(bp) as im0:
            im = im0.convert("RGB")
        scale = (cell_w - 8) / float(im.width)
        nh = int(round(im.height * scale))
        im_r = im.resize((cell_w - 8, nh), Image.Resampling.LANCZOS)
        resized.append(im_r)
        max_h = max(max_h, nh)

    hdr = 42
    cell_h = max_h + 10
    canvas = Image.new("RGB", (cols * cell_w, hdr + rows * cell_h), (14, 16, 22))
    draw = ImageDraw.Draw(canvas)
    draw.rectangle([0, 0, canvas.width, hdr - 1], fill=(28, 34, 48))
    draw.text(
        (14, 12),
        f"MW_104 Arknights & Endfield Batch 2 (C017-C028) — All {len(boards)} Bespoke Heroes Blender 5.2 Proofs",
        fill=(255, 228, 124),
    )
    for idx, im_r in enumerate(resized):
        r, c = divmod(idx, cols)
        x0 = c * cell_w + 4
        y0 = hdr + r * cell_h + 4
        canvas.paste(im_r, (x0, y0))

    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_jpg, format="JPEG", quality=88)
    print(f"  [COLLAGE OK] Saved 1280px Heroes visual review collage: {out_jpg} ({canvas.width}x{canvas.height})", flush=True)
    return out_jpg


def main() -> None:
    parser = argparse.ArgumentParser(description="MW_104 Arknights & Endfield Batch 2 (C017-C028)")
    parser.add_argument("--pull-refs-only", action="store_true", help="Pull and verify canonical references only")
    parser.add_argument("--skip-refs", action="store_true", help="Skip ref pulling if 01_Reference_Photos already verified")
    parser.add_argument("--no-render", action="store_true", help="Skip Blender renders (fast geometry QA pass)")
    parser.add_argument("--audit-only", action="store_true", help="Run full 28-char audit + rebuild collage only")
    parser.add_argument("--finish", action="store_true", help="Rebuild MW_104 index + run full 28-char audit + collage even with --chars")
    parser.add_argument("--chars", nargs="*", help="Subset of codes e.g. C017 C018")
    args = parser.parse_args()

    code_filter = {c.upper() for c in args.chars} if args.chars else None
    series_root = get_series_root(SERIES_CODE)

    if args.pull_refs_only:
        pull_b2_references(code_filter)
        return

    if args.audit_only:
        rep = run_full_mw104_audit(series_root)
        build_b2_heroes_collage(series_root, Path(tempfile.gettempdir()) / "mw104_b2_heroes_collage.jpg")
        if not rep["passed"]:
            sys.exit(1)
        return

    if not args.skip_refs:
        pull_b2_references(code_filter)

    def _wait_gdrive(max_wait: float = 150.0) -> None:
        t_start = time.time()
        while not series_root.exists():
            if time.time() - t_start > max_wait:
                raise RuntimeError(f"Google Drive root still offline after {max_wait:.0f}s: {series_root}")
            print(f"  [GDRIVE WAIT] Waiting for {series_root} to remount...", flush=True)
            time.sleep(5.0)
        time.sleep(2.0)

    t_all = time.time()
    summaries: list[dict[str, Any]] = []
    for spec_fn in ALL_SPECS:
        spec = spec_fn()
        if code_filter and spec["code"].upper() not in code_filter:
            continue
        man = None
        for attempt in range(1, 7):
            _wait_gdrive()
            try:
                man = run_series_character_build(
                    SERIES_CODE,
                    spec,
                    render_blender=not args.no_render,
                    write_listing=True,
                    strict_qa=True,
                    rebuild_series_index_after=False,
                )
                break
            except (FileNotFoundError, OSError, ValueError, subprocess.CalledProcessError) as exc:
                msg = str(exc)
                if (
                    isinstance(exc, subprocess.CalledProcessError)
                    or "G:\\" in msg or "cannot find the path" in msg
                    or "string is not a file" in msg or not series_root.exists()
                ) and attempt < 6:
                    print(f"  [GDRIVE RETRY {attempt}/5] Transient G: drop on {spec['code']}: {exc}", flush=True)
                    time.sleep(10.0)
                    continue
                raise
        assert man is not None
        b3 = man.get("bambu_3mf_profile") or {}
        summaries.append({
            "code": man["code"],
            "character": man["character"],
            "stls": man["total_unique_stls"],
            "pcs": man["total_printed_pieces"],
            "pla_g": man["total_full_costume_pla_g"],
            "plates": b3.get("plate_count", 0),
            "flagged": len(man.get("flagged_complex_for_manual_sculpt", [])),
        })

    if not code_filter or args.finish:
        for attempt in range(1, 7):
            _wait_gdrive()
            try:
                idx_p = rebuild_series_index(SERIES_CODE)
                print(f"\n[SERIES INDEX UPDATED] {idx_p}", flush=True)
                rep = run_full_mw104_audit(series_root)
                if not args.no_render:
                    build_b2_heroes_collage(series_root, Path(tempfile.gettempdir()) / "mw104_b2_heroes_collage.jpg")
                break
            except (FileNotFoundError, OSError, ValueError) as exc:
                if attempt < 6:
                    print(f"  [GDRIVE RETRY INDEX/AUDIT {attempt}/5] {exc}", flush=True)
                    time.sleep(8.0)
                    continue
                raise
        if not rep["passed"]:
            raise RuntimeError("FULL 28-CHAR MW_104 AUDIT FAILED! See log above.")

    print(f"\nALL DONE in {time.time() - t_all:.1f}s! Built {len(summaries)} operator kits:")
    for s in summaries:
        print(
            f"  {s['code']} | {s['character']:50s} | {s['stls']} STLs | {s['pcs']:2d} pcs | "
            f"{s['pla_g']:6.1f}g | {s['plates']} plates | {s['flagged']} flagged"
        )


if __name__ == "__main__":
    main()
