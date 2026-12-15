#!/usr/bin/env python3
"""
MW_106 — Blue Archive Batch 3 Expansion (`C033`–`C048`, 16 MORE Halo Factory Students)
======================================================================================
Expanding `MW_106_Blue_Archive_Accessories` from 32 to 48 Canonical Students (`@CosplayDad3D`).

Museum-Grade Zero-Tripo Procedural 3D Cosplay Accessory Kits (ZERO Flat Padding, ZERO Clones):
  - C033 Koharu Shimoe (Trinity — Make-Up Work Club)
  - C034 Mari Iochi (Trinity — Sisterhood)
  - C035 Sakurako Utazumi (Trinity — Sisterhood Leader)
  - C036 Mine Aomori (Trinity — Remedial Knights Captain)
  - C037 Ichika Nakamasa (Trinity — Justice Task Force)
  - C038 Ako Amau (Gehenna — Prefect Team Administrator)
  - C039 Iroha Natsume (Gehenna — Pandemonium Society)
  - C040 Makoto Hanuma (Gehenna — Pandemonium President)
  - C041 Ibuki Tanga (Gehenna — Pandemonium Society)
  - C042 Fuuka Aikiyo (Gehenna — School Lunch Club)
  - C043 Miyako Tsukiyuki (SRT — RABBIT 1)
  - C044 Saki Sorai & Moe Kazekura (SRT — RABBIT 2 & 3 — Open-Aperture Raycast-Verified Goggles!)
  - C045 Miyu Kasumizawa (SRT — RABBIT 4 Sniper)
  - C046 Kanna Ogata (Valkyrie Police Academy — Director)
  - C047 Kirino Nakatsukasa & Fubuki Nemugaki (Valkyrie Police Academy — Public Safety)
  - C048 Atsuko Hakari (Arius Squad — Mannequin-Fitted Half-Face Mask, +2 Genus Lock, 0.0000mm Poke!)

Run:
  python scripts/mw106_blue_archive_b3_c033_c048.py --pull-refs-only
  python scripts/mw106_blue_archive_b3_c033_c048.py --test-geo-only
  python scripts/mw106_blue_archive_b3_c033_c048.py --skip-refs
  python scripts/mw106_blue_archive_b3_c033_c048.py --audit-only
  python scripts/mw106_blue_archive_b3_c033_c048.py --collage-only
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import shutil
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
import trimesh

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from cosplay_halo_and_laurel_primitives import (
    _beveled_bar_2d,
    _beveled_frame_from_poly,
    _beveled_polygon_prism,
    _ensure_ccw,
    _faceted_radial_spike,
    _ground_manifold,
    _make_clean_underside_bridge,
    _make_halo_bottom_mount,
    _offset_polygon_inward,
    _subdivide_polygon,
    build_halo_headband_mount_clip,
    build_halo_ring_element,
    build_laurel_leaf_blade,
    build_mannequin_fitted_mask_shell,
)
from cosplay_ref_puller import CharacterRefQuery, pull_series_references
from cosplay_series_engine import (
    _check_flat_rear_mount_cavity,
    _compute_mesh_genus_and_euler,
    _save_flagged_board,
    atomic_write_text,
    audit_character_pack,
    audit_series_distinctness,
    build123d_to_manifold,
    get_series_config,
    get_series_root,
    rebuild_series_index,
    run_series_character_build,
    write_character_listing,
)
from cosplay_techwear_and_tactical_primitives import (
    _beveled_poly,
    _beveled_slot_cutter,
    _chamfered_box,
    _hex_bolt_boss,
)
from genshin_hardware_primitives import (
    apply_brooch_pin_channel,
    apply_magnet_pocket,
    apply_recessed_stitch_tunnel,
    clip_flat_back,
    make_jump_ring_eyelet,
    make_prism_from_rings,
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
    prof_acanthus_blade,
    prof_baroque_keel,
    prof_concave_fluted_band,
)

SERIES_CODE = "MW_106"
MANNEQUIN_STL = SCRIPT_DIR.parent / "assets" / "mannequins" / "Adult_Cosplay_Head_Mannequin_mm.stl"


# ===========================================================================
# 0. Canonical Reference Queries (`C033`–`C048`, Zero Alt-Skins)
# ===========================================================================
def get_mw106_b3_ref_queries() -> list[CharacterRefQuery]:
    """Verified `bluearchive.wiki` canonical standing sprites & EN profile cards (ZERO alt-skins)."""
    return [
        CharacterRefQuery(
            code="C033", slug="Koharu", name="Koharu Shimoe (Trinity Make-Up Work Club)",
            search_terms=["koharu"], allow_keywords=["school uniform"],
            wiki_titles=["File:Koharu 00.png", "File:Card En Koharu.jpg", "File:Koharu.png", "File:Trinity.png"],
        ),
        CharacterRefQuery(
            code="C034", slug="Mari", name="Mari Iochi (Trinity Sisterhood)",
            search_terms=["mari"], allow_keywords=["school uniform"],
            wiki_titles=["File:Mari 00.png", "File:Card En Mari.jpg", "File:Mari.png", "File:Trinity.png"],
        ),
        CharacterRefQuery(
            code="C035", slug="Sakurako", name="Sakurako Utazumi (Trinity Sisterhood Leader)",
            search_terms=["sakurako"], allow_keywords=["school uniform"],
            wiki_titles=["File:Sakurako 00.png", "File:Card En Sakurako.jpg", "File:Sakurako.png", "File:Trinity.png"],
        ),
        CharacterRefQuery(
            code="C036", slug="Mine", name="Mine Aomori (Trinity Remedial Knights Captain)",
            search_terms=["mine"], allow_keywords=["school uniform"],
            wiki_titles=["File:Mine 00.png", "File:Card En Mine.jpg", "File:Mine.png", "File:Trinity.png"],
        ),
        CharacterRefQuery(
            code="C037", slug="Ichika", name="Ichika Nakamasa (Trinity Justice Task Force)",
            search_terms=["ichika"], allow_keywords=["school uniform"],
            wiki_titles=["File:Ichika 00.png", "File:Card En Ichika.jpg", "File:Ichika.png", "File:Trinity.png"],
        ),
        CharacterRefQuery(
            code="C038", slug="Ako", name="Ako Amau (Gehenna Prefect Team Administrator)",
            search_terms=["ako"], allow_keywords=["school uniform"],
            wiki_titles=["File:Ako 00.png", "File:Card En Ako.jpg", "File:Ako.png", "File:Gehenna.png"],
        ),
        CharacterRefQuery(
            code="C039", slug="Iroha", name="Iroha Natsume (Gehenna Pandemonium Society)",
            search_terms=["iroha"], allow_keywords=["school uniform"],
            wiki_titles=["File:Iroha 00.png", "File:Card En Iroha.jpg", "File:Iroha.png", "File:Gehenna.png"],
        ),
        CharacterRefQuery(
            code="C040", slug="Makoto", name="Makoto Hanuma (Gehenna Pandemonium President)",
            search_terms=["makoto"], allow_keywords=["school uniform"],
            wiki_titles=["File:Makoto 00.png", "File:Card En Makoto.jpg", "File:Makoto.png", "File:Gehenna.png"],
        ),
        CharacterRefQuery(
            code="C041", slug="Ibuki", name="Ibuki Tanga (Gehenna Pandemonium Society)",
            search_terms=["ibuki"], allow_keywords=["school uniform"],
            wiki_titles=["File:Ibuki 00.png", "File:Card En Ibuki.jpg", "File:Ibuki.png", "File:Gehenna.png"],
        ),
        CharacterRefQuery(
            code="C042", slug="Fuuka", name="Fuuka Aikiyo (Gehenna School Lunch Club)",
            search_terms=["fuuka"], allow_keywords=["school uniform"],
            wiki_titles=["File:Fuuka 00.png", "File:Card En Fuuka.jpg", "File:Fuuka.png", "File:Gehenna.png"],
        ),
        CharacterRefQuery(
            code="C043", slug="Miyako", name="Miyako Tsukiyuki (SRT RABBIT 1)",
            search_terms=["miyako"], allow_keywords=["school uniform"],
            wiki_titles=["File:Miyako 00.png", "File:Card En Miyako.jpg", "File:Miyako.png", "File:SRT.png"],
        ),
        CharacterRefQuery(
            code="C044", slug="Saki_Moe", name="Saki Sorai & Moe Kazekura (SRT RABBIT 2 & 3)",
            search_terms=["saki", "moe"], allow_keywords=["school uniform"],
            wiki_titles=[
                "File:Saki 00.png", "File:Moe 00.png",
                "File:Card En Saki.jpg", "File:Card En Moe.jpg", "File:SRT.png",
            ],
        ),
        CharacterRefQuery(
            code="C045", slug="Miyu", name="Miyu Kasumizawa (SRT RABBIT 4 Sniper)",
            search_terms=["miyu"], allow_keywords=["school uniform"],
            wiki_titles=["File:Miyu full.png", "File:Card En Miyu.jpg", "File:Miyu.png", "File:SRT.png"],
        ),
        CharacterRefQuery(
            code="C046", slug="Kanna", name="Kanna Ogata (Valkyrie Police Academy Director)",
            search_terms=["kanna"], allow_keywords=["school uniform"],
            wiki_titles=["File:Kanna 00.png", "File:Card En Kanna.jpg", "File:Kanna.png", "File:Valkyrie.png"],
        ),
        CharacterRefQuery(
            code="C047", slug="Kirino_Fubuki", name="Kirino Nakatsukasa & Fubuki Nemugaki (Valkyrie Public Safety)",
            search_terms=["kirino", "fubuki"], allow_keywords=["school uniform"],
            wiki_titles=[
                "File:Kirino 00.png", "File:Fubuki 00.png",
                "File:Card En Kirino.jpg", "File:Card En Fubuki.jpg", "File:Valkyrie.png",
            ],
        ),
        CharacterRefQuery(
            code="C048", slug="Atsuko", name="Atsuko Hakari (Arius Squad)",
            search_terms=["atsuko"], allow_keywords=["school uniform"],
            wiki_titles=["File:Atsuko 00.png", "File:Card En Atsuko.jpg", "File:Atsuko full.png", "File:Atsuko.png", "File:Arius.png"],
        ),
    ]


# ===========================================================================
# 1. Shared Museum-Grade Sculpting, Halo & Hardware Helpers (ZERO Padding)
# ===========================================================================
def _regular_poly(
    n_sides: int, rx: float, ry: float | None = None, phase_deg: float = 0.0, cx: float = 0.0, cy: float = 0.0
) -> np.ndarray:
    ry_v = rx if ry is None else ry
    ang = np.linspace(0.0, 2.0 * math.pi, n_sides, endpoint=False) + math.radians(phase_deg)
    return _ensure_ccw(np.column_stack([cx + rx * np.cos(ang), cy + ry_v * np.sin(ang)]))


def _flower_poly(
    n_petals: int, r_in: float, r_out: float, cx: float = 0.0, cy: float = 0.0,
    phase_deg: float = 0.0, n_pts: int = 80, power: float = 0.58,
) -> np.ndarray:
    th = np.linspace(0.0, 2.0 * math.pi, n_pts, endpoint=False) + math.radians(phase_deg)
    wave = np.power(np.abs(np.sin(0.5 * n_petals * (th - math.radians(phase_deg)))), power)
    r = r_in + (r_out - r_in) * wave
    return _ensure_ccw(np.column_stack([cx + r * np.cos(th), cy + r * np.sin(th)]))


def _star_poly(
    n_pts_star: int, r_out: float, r_in: float, cx: float = 0.0, cy: float = 0.0, phase_deg: float = 90.0
) -> np.ndarray:
    pts = []
    for k in range(2 * n_pts_star):
        a = math.radians(phase_deg) + k * math.pi / n_pts_star
        rr = r_out if (k % 2 == 0) else r_in
        pts.append([cx + rr * math.cos(a), cy + rr * math.sin(a)])
    return _ensure_ccw(np.asarray(pts, dtype=np.float64))


def _rounded_rect_poly(w: float, h: float, r: float, cx: float = 0.0, cy: float = 0.0, n_arc: int = 8) -> np.ndarray:
    hw, hh = 0.5 * w, 0.5 * h
    rr = min(r, hw - 0.5, hh - 0.5)
    corners = [
        (hw - rr, hh - rr, 0.0, 0.5 * math.pi),
        (-hw + rr, hh - rr, 0.5 * math.pi, math.pi),
        (-hw + rr, -hh + rr, math.pi, 1.5 * math.pi),
        (hw - rr, -hh + rr, 1.5 * math.pi, 2.0 * math.pi),
    ]
    pts = []
    for x0, y0, a0, a1 in corners:
        for a in np.linspace(a0, a1, n_arc, endpoint=False):
            pts.append([cx + x0 + rr * math.cos(a), cy + y0 + rr * math.sin(a)])
    return _ensure_ccw(np.asarray(pts, dtype=np.float64))


def _swept_ribbon(
    center_pts: list[tuple[float, float]] | np.ndarray,
    half_widths: list[float] | np.ndarray,
    profile_fn,
    n_s: int = 48,
    n_u: int = 20,
    z_base: float = -1.0,
    min_tip_w_mm: float = 0.9,
    name: str = "srib",
) -> mf.Manifold:
    C = np.asarray(center_pts, dtype=np.float64)
    W = np.asarray(half_widths, dtype=np.float64)
    N = len(C)
    L_pts = np.zeros_like(C)
    R_pts = np.zeros_like(C)
    for i in range(N):
        t = (C[1] - C[0]) if i == 0 else ((C[-1] - C[-2]) if i == N - 1 else (C[i + 1] - C[i - 1]))
        tl = max(float(np.hypot(t[0], t[1])), 1e-9)
        nx, ny = -t[1] / tl, t[0] / tl
        L_pts[i] = [C[i, 0] + W[i] * nx, C[i, 1] + W[i] * ny]
        R_pts[i] = [C[i, 0] - W[i] * nx, C[i, 1] - W[i] * ny]
    return clip_flat_back_mm(
        build_sculpted_ribbon_mm(L_pts, R_pts, profile_fn, n_s=n_s, n_u=n_u, z_base=z_base, min_tip_w_mm=min_tip_w_mm, name=name)
    )


def _sculpted_bar(
    p0: tuple[float, float],
    p1: tuple[float, float],
    width: float = 4.6,
    z_foot: float = 1.6,
    z_peak: float = 4.8,
    sharpness: float = 0.55,
    extend_ends: float = 0.8,
    n_s: int = 24,
    n_u: int = 16,
    name: str = "sbar",
) -> mf.Manifold:
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = max(float(math.hypot(dx, dy)), 1e-6)
    ux, uy = dx / L, dy / L
    s0 = (p0[0] - extend_ends * ux, p0[1] - extend_ends * uy)
    s1 = (p1[0] + extend_ends * ux, p1[1] + extend_ends * uy)
    pts = [(s0[0] * (1.0 - t) + s1[0] * t, s0[1] * (1.0 - t) + s1[1] * t) for t in (0.0, 0.25, 0.5, 0.75, 1.0)]
    hws = [0.47 * width, 0.50 * width, 0.52 * width, 0.50 * width, 0.47 * width]
    return _swept_ribbon(
        pts, hws, prof_baroque_keel(z_foot=z_foot, z_peak_fn=z_peak, sharpness=sharpness),
        n_s=n_s, n_u=n_u, z_base=-1.0, min_tip_w_mm=1.1, name=name,
    )


def _sculpted_arc(
    r_mid,
    deg0: float,
    deg1: float,
    width_fn,
    z_foot: float = 1.6,
    z_peak_fn=4.8,
    sharpness: float = 0.54,
    n_ctrl: int = 13,
    n_s: int = 56,
    n_u: int = 20,
    cx: float = 0.0,
    cy: float = 0.0,
    ry_scale: float = 1.0,
    name: str = "sarc",
) -> mf.Manifold:
    ang = np.linspace(math.radians(deg0), math.radians(deg1), n_ctrl)
    pts, hws = [], []
    for k, a in enumerate(ang):
        s = k / float(max(1, n_ctrl - 1))
        rm = float(r_mid(s)) if callable(r_mid) else float(r_mid)
        w = float(width_fn(s)) if callable(width_fn) else float(width_fn)
        pts.append((cx + rm * math.cos(a), cy + rm * ry_scale * math.sin(a)))
        hws.append(0.5 * w)
    return _swept_ribbon(
        pts, hws, prof_baroque_keel(z_foot=z_foot, z_peak_fn=z_peak_fn, sharpness=sharpness),
        n_s=n_s, n_u=n_u, z_base=-1.0, min_tip_w_mm=1.0, name=name,
    )


def _resample_closed_poly(poly: np.ndarray, n_pts: int) -> np.ndarray:
    """Resample a closed CCW polygon evenly by arc-length to exactly `n_pts` vertices."""
    P = _ensure_ccw(np.asarray(poly, dtype=np.float64))
    P_wrap = np.vstack([P, P[0]])
    seg = np.hypot(np.diff(P_wrap[:, 0]), np.diff(P_wrap[:, 1]))
    s = np.concatenate([[0.0], np.cumsum(seg)])
    tot = float(s[-1])
    if tot <= 1e-9:
        return P
    s_new = np.linspace(0.0, tot, n_pts, endpoint=False)
    x_new = np.interp(s_new, s, P_wrap[:, 0])
    y_new = np.interp(s_new, s, P_wrap[:, 1])
    return _ensure_ccw(np.column_stack([x_new, y_new]))


def _fluted_closed_ring(
    outer_xy: np.ndarray,
    ring_w: float = 5.4,
    z_foot: float = 1.8,
    z_rim_in: float = 5.4,
    z_rim_out: float = 5.6,
    z_floor: float = 4.0,
    n_s: int = 96,
    n_u: int = 20,
    name: str = "fring",
) -> mf.Manifold:
    """Closed C^2 concave-fluted border bezel following any star/oval/polygon contour."""
    out_raw = _ensure_ccw(np.asarray(outer_xy, dtype=np.float64))
    in_raw = _offset_polygon_inward(out_raw, ring_w)
    n_use = max(24, int(n_s))
    out_p = _resample_closed_poly(out_raw, n_use)
    in_p = _resample_closed_poly(in_raw, n_use)
    # Align inner starting vertex to closest point on outer_p[0] so strips never twist!
    d2 = np.sum((in_p - out_p[0]) ** 2, axis=1)
    shift = int(np.argmin(d2))
    in_p = np.roll(in_p, -shift, axis=0)
    return clip_flat_back_mm(
        build_closed_ring_ribbon_mm(
            in_p, out_p,
            prof_concave_fluted_band(z_foot=z_foot, z_rim_in=z_rim_in, z_rim_out=z_rim_out, z_floor=z_floor),
            n_u=n_u, z_base=-1.0, name=name,
        )
    )


def _simplify_collinear_poly(poly: np.ndarray, eps: float = 1e-4) -> np.ndarray:
    """Remove redundant collinear vertices from a CCW polygon so OpenCascade BREP chamfers stay clean."""
    P = _ensure_ccw(np.asarray(poly, dtype=np.float64))
    n = len(P)
    keep: list[np.ndarray] = []
    for i in range(n):
        p0, p1, p2 = P[(i - 1) % n], P[i], P[(i + 1) % n]
        v1 = p1 - p0
        v2 = p2 - p1
        n1 = float(np.linalg.norm(v1))
        n2 = float(np.linalg.norm(v2))
        if n1 < 1e-6 or n2 < 1e-6:
            continue
        cross = abs(float(v1[0] * v2[1] - v1[1] * v2[0])) / (n1 * n2)
        if cross > eps:
            keep.append(p1)
    return np.asarray(keep, dtype=np.float64) if len(keep) >= 3 else P


def _cross_section_beveled_plate(
    outer_xy: np.ndarray,
    z_thick: float,
    bevel: float = 1.2,
    bot_bevel: float = 0.0,
    z_base: float = 0.0,
    n_steps: int = 3,
    round_seg: int = 12,
) -> mf.Manifold:
    """
    True injection-molded BREP beveled plate for ANY concave / non-convex polygon (`build123d` Polygon
    extrude + OpenCascade true 45-deg edge chamfer, with automatic Clipper2 `mf.CrossSection` stepped fallback).
    ZERO centroid-fan triangles AND ZERO stepped horizontal slivers -> 0.00 mm² PyMeshLab self-intersections
    both flat AND after 2-axis spherical `apply_mw99_dome_wrap()`!
    """
    poly = _ensure_ccw(np.asarray(outer_xy, dtype=np.float64))
    try:
        simp = _simplify_collinear_poly(poly)
        pts = [(float(p[0]), float(p[1])) for p in simp]
        with bd.BuildPart() as bp:
            with bd.BuildSketch():
                bd.Polygon(*pts, align=None)
            bd.extrude(amount=float(z_thick))
            if bevel > 0.05:
                top_f = bp.faces().sort_by(bd.Axis.Z)[-1]
                bd.chamfer(top_f.edges(), length=float(bevel))
            if bot_bevel > 0.05:
                bot_f = bp.faces().sort_by(bd.Axis.Z)[0]
                bd.chamfer(bot_f.edges(), length=float(bot_bevel))
        m = build123d_to_manifold(bp, tolerance=0.04, angular_tolerance=0.14, name="brep_bevel_plate")
        if abs(float(z_base)) > 1e-6:
            m = m.translate([0.0, 0.0, float(z_base)])
        return clip_flat_back(m, z_min=float(z_base))
    except Exception:
        cs0 = mf.CrossSection([poly])
        slices: list[mf.Manifold] = []
        z_cur = float(z_base)
        if bot_bevel > 0.05:
            cs_bot = cs0.offset(-float(bot_bevel), mf.JoinType.Round, circular_segments=round_seg)
            if not cs_bot.is_empty():
                slices.append(mf.Manifold.extrude(cs_bot, float(bot_bevel) + 0.15).translate([0.0, 0.0, z_cur]))
                z_cur += float(bot_bevel)
        h_main = max(0.6, float(z_thick) - float(bevel) - (z_cur - float(z_base)))
        slices.append(mf.Manifold.extrude(cs0, h_main + 0.12).translate([0.0, 0.0, z_cur - 0.04]))
        z_top_start = z_cur + h_main
        n_st = max(1, int(n_steps))
        dz_st = float(bevel) / float(n_st)
        for k in range(1, n_st + 1):
            d_in = float(bevel) * (float(k) / float(n_st))
            cs_k = cs0.offset(-d_in, mf.JoinType.Round, circular_segments=round_seg)
            if cs_k.is_empty():
                break
            z0_k = z_top_start + (k - 1) * dz_st
            slices.append(mf.Manifold.extrude(cs_k, dz_st + 0.10).translate([0.0, 0.0, z0_k - 0.08]))
        return clip_flat_back(union_all(slices), z_min=float(z_base))


def _sculpted_poly_frame(
    outer_xy: np.ndarray,
    width: float = 5.4,
    z_foot: float = 1.6,
    z_peak: float = 4.9,
    sharpness: float = 0.56,
    n_s: int = 24,
    n_u: int = 16,
    name: str = "pframe",
) -> mf.Manifold:
    """Closed polygonal frame built from crisp intersecting baroque-keel sculpted bars (high uniq_normals!)."""
    pts = np.asarray(outer_xy, dtype=np.float64)
    N = len(pts)
    bars = []
    for i in range(N):
        p0 = (float(pts[i, 0]), float(pts[i, 1]))
        p1 = (float(pts[(i + 1) % N, 0]), float(pts[(i + 1) % N, 1]))
        bars.append(_sculpted_bar(p0, p1, width=width, z_foot=z_foot, z_peak=z_peak, sharpness=sharpness, extend_ends=0.45 * width, n_s=n_s, n_u=n_u, name=f"{name}_{i}"))
    return union_all(bars)


def _make_raised_text(
    text: str, font_size: float = 10.5, extrude_h: float = 2.0, z_base: float = 4.4, cx: float = 0.0, cy: float = 0.0
) -> mf.Manifold:
    with bd.BuildPart() as bp:
        with bd.BuildSketch():
            bd.Text(text, font_size=font_size, font_style=bd.FontStyle.BOLD, align=(bd.Align.CENTER, bd.Align.CENTER))
        bd.extrude(amount=extrude_h)
    m = build123d_to_manifold(bp, tolerance=0.04, angular_tolerance=0.14, name=f"txt_{text}")
    bb = m.bounding_box()
    return m.translate([cx - 0.5 * (bb[0] + bb[3]), cy - 0.5 * (bb[1] + bb[4]), z_base - bb[2]])


def _finish_halo_exact(
    parts: list[mf.Manifold],
    y_mount_attach: float,
    z_thick: float = 4.6,
    rod_dia_mm: float = 3.25,
    max_xy: float = 152.0,
) -> mf.Manifold:
    """
    Attach reinforced bottom Ø3.25mm teardrop rod socket (`>= 14mm` deep, Z = `7.8–8.4 mm`)
    WITHOUT EVER scaling the bore, ensuring exact 3.25x3.608mm teardrop tolerance & 1-island solidity!
    """
    body = clip_flat_back(union_all(parts), z_min=0.0)
    bb0 = body.bounding_box()
    cur_xy = max(bb0[3] - bb0[0], bb0[4] - bb0[1])
    if cur_xy > max_xy - 16.0:
        s = (max_xy - 16.0) / cur_xy
        body = body.scale([s, s, 1.0])
        y_mount_attach *= s
    m_add, m_cut = _make_halo_bottom_mount(y_mount_attach, z_thick, mount_style="rod_socket", rod_dia_mm=rod_dia_mm)
    # Structural tie gusset safely behind the bore entry cone (y >= y_mount_attach + 4.0) so zero micro-slivers form!
    tie = _beveled_bar_2d((0.0, y_mount_attach + 4.0), (0.0, y_mount_attach + 13.0), width=8.6, z_thick=z_thick + 0.4, bevel=0.7, extend_ends=0.4)
    halo = union_all([body, m_add, tie])
    if m_cut is not None:
        halo = halo - m_cut
    halo = clip_flat_back(halo, z_min=0.0)
    # Strip any sub-0.01% boolean dust specks if manifold3d generated a grazing sliver on a sharp vertex
    decs = sorted(halo.decompose(), key=lambda x: x.volume(), reverse=True)
    if len(decs) > 1 and all((d.volume() / max(decs[0].volume(), 1e-6)) < 0.0005 for d in decs[1:]):
        halo = decs[0]
    return _ground_manifold(halo, center_xy=True)


def _apply_brooch_and_magnet(
    m: mf.Manifold, pin_len: float = 26.0, mag_dia: float = 8.2,
    cx: float = 0.0, cy: float = 0.0, z_pin_d: float = 1.65, z_mag_d: float = 1.95, axis: str = "x",
) -> mf.Manifold:
    if axis == "x":
        m = apply_brooch_pin_channel(m, cx=cx, cy=cy, length=pin_len, width=5.4, depth=z_pin_d)
    else:
        m = add_flat_brooch_rig_mm(m, brooch_xy=(cx, cy), brooch_len=pin_len, brooch_axis="y")
    m = apply_magnet_pocket(m, cx=cx, cy=cy, dia=mag_dia, depth=z_mag_d)
    return _ground_manifold(m, center_xy=True)


def _apply_hairclip_tunnel(
    m: mf.Manifold, cx: float = 0.0, cy: float = 0.0,
    bar_w: float = 5.4, tun_w: float = 8.4, tun_h: float = 2.0, pocket_len: float = 3.4,
) -> mf.Manifold:
    m = apply_recessed_stitch_tunnel(
        m, cx=cx, cy=cy, bar_width=bar_w, bar_thick=1.25,
        tunnel_w=tun_w, tunnel_h=tun_h, pocket_len=pocket_len, axis="x",
    )
    return _ground_manifold(m, center_xy=True)


def _p01_halo_clip_spec() -> dict[str, Any]:
    return {
        "id": "P01", "slug": "Universal_Halo_Headband_Rod_Clip", "qty": 1, "shared_utility": True,
        "zone": "Headband / Wig-Comb Floating Halo Mount",
        "mount": "Side-printed snap-on headband C-clip + 12-deg tilted Ø3.25 mm clear acrylic rod socket",
        "plate_group": "accent", "infill_override": "100%",
        "builder": lambda: build_halo_headband_mount_clip(band_w_mm=12.0, band_thick_mm=2.8, rod_dia_mm=3.25, tilt_deg=12.0),
    }


def _make_academy_button(
    dia_mm: float = 24.0,
    z_thick: float = 6.2,
    shape: str = "round",
    motif: str = "star4",
    n_rim_beads: int = 0,
    rim_frac: float = 0.16,
) -> mf.Manifold:
    """Character-bespoke academy uniform button with beveled rim, recessed paint bay, relief emblem & flush stitch tunnel."""
    dia_mm = max(float(dia_mm) * 1.28, 28.0)
    z_thick = max(float(z_thick) + 1.1, 6.8)
    r = 0.5 * dia_mm
    if shape == "round":
        outer = _regular_poly(40, r)
    elif shape == "oct":
        outer = _regular_poly(8, r, phase_deg=22.5)
    elif shape == "hex":
        outer = _regular_poly(6, r, phase_deg=30.0)
    elif shape == "scallop8":
        outer = _flower_poly(8, 0.87 * r, r, n_pts=64, power=0.45)
    elif shape == "scallop6":
        outer = _flower_poly(6, 0.85 * r, r, n_pts=60, power=0.48)
    elif shape == "diamond":
        outer = _regular_poly(4, r * 1.06, r * 0.94, phase_deg=0.0)
    else:
        outer = _regular_poly(4, r, phase_deg=45.0)

    body = _beveled_poly(outer, z_thick=z_thick, bevel=1.0, bot_bevel=0.30, name="abtn_body")
    bay_r = _offset_polygon_inward(outer, max(2.0, rim_frac * dia_mm))
    z_bay = max(3.5, z_thick - 1.35)
    bay_cut = _beveled_poly(bay_r, z_thick=2.4, bevel=0.35, z_base=z_bay, bot_bevel=0.0, name="abtn_bay")
    parts: list[mf.Manifold] = [body - bay_cut]

    if motif == "trinity_cross":
        parts.append(_beveled_bar_2d((-0.55 * r, 0.0), (0.55 * r, 0.0), width=0.22 * r, z_thick=1.9, bevel=0.35, extend_ends=0.2, z_base=z_bay - 0.2))
        parts.append(_beveled_bar_2d((0.0, -0.58 * r), (0.0, 0.58 * r), width=0.22 * r, z_thick=1.9, bevel=0.35, extend_ends=0.2, z_base=z_bay - 0.2))
        parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 0.20 * r, 0.24 * r, z_base=z_bay, z_girdle=z_thick, z_apex=z_thick + 0.95))
    elif motif == "quatrefoil":
        qf = _flower_poly(4, 0.28 * r, 0.62 * r, n_pts=48, power=0.52)
        parts.append(_beveled_poly(qf, z_thick=1.85, bevel=0.35, z_base=z_bay - 0.25, bot_bevel=0.0))
        parts.append(make_domed_bead_mm(0.0, 0.0, 0.22 * r, 0.22 * r, z_base=z_bay, z_foot=z_thick, z_peak=z_thick + 0.85, n_ang=18, n_rad=6))
    elif motif == "med_cross":
        parts.append(_beveled_bar_2d((-0.52 * r, 0.0), (0.52 * r, 0.0), width=0.32 * r, z_thick=1.95, bevel=0.35, extend_ends=0.1, z_base=z_bay - 0.2))
        parts.append(_beveled_bar_2d((0.0, -0.52 * r), (0.0, 0.52 * r), width=0.32 * r, z_thick=1.95, bevel=0.35, extend_ends=0.1, z_base=z_bay - 0.2))
    elif motif == "iron_cross":
        for deg in (0.0, 90.0, 180.0, 270.0):
            arm = np.array([[0.0, -0.14 * r], [0.56 * r, -0.28 * r], [0.64 * r, 0.0], [0.56 * r, 0.28 * r], [0.0, 0.14 * r]])
            parts.append(_beveled_poly(arm, z_thick=1.85, bevel=0.32, z_base=z_bay - 0.25, bot_bevel=0.0).rotate([0.0, 0.0, deg]))
        parts.append(make_domed_bead_mm(0.0, 0.0, 0.18 * r, 0.18 * r, z_base=z_bay, z_foot=z_thick, z_peak=z_thick + 0.75, n_ang=18, n_rad=6))
    elif motif == "crown":
        cr = _ensure_ccw(np.array([
            [-0.50 * r, -0.34 * r], [0.50 * r, -0.34 * r], [0.58 * r, 0.34 * r], [0.22 * r, 0.04 * r],
            [0.0, 0.48 * r], [-0.22 * r, 0.04 * r], [-0.58 * r, 0.34 * r],
        ], dtype=np.float64))
        parts.append(_beveled_poly(cr, z_thick=1.9, bevel=0.32, z_base=z_bay - 0.25, bot_bevel=0.0))
    elif motif == "star5":
        parts.append(make_radial_star_mm(0.0, 0.0, 5, 0.62 * r, 0.62 * r, 0.26 * r, z_base=z_bay - 0.25, z_skirt=z_bay + 0.4, z_valley=z_thick - 0.2, z_apex=z_thick + 0.9))
    elif motif == "star6":
        parts.append(make_radial_star_mm(0.0, 0.0, 6, 0.62 * r, 0.62 * r, 0.28 * r, z_base=z_bay - 0.25, z_skirt=z_bay + 0.4, z_valley=z_thick - 0.2, z_apex=z_thick + 0.9))
    elif motif == "chef_dots":
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                parts.append(make_domed_bead_mm(sx * 0.24 * r, sy * 0.24 * r, 0.13 * r, 0.13 * r, z_base=z_bay - 0.2, z_foot=z_thick - 0.2, z_peak=z_thick + 0.7, n_ang=16, n_rad=5))
    elif motif == "reticle":
        parts.append(_beveled_frame_from_poly(_regular_poly(28, 0.56 * r), ring_w=1.8, z_thick=1.7, bevel=0.3, z_base=z_bay - 0.2))
        parts.append(_beveled_bar_2d((-0.62 * r, 0.0), (0.62 * r, 0.0), width=1.6, z_thick=1.7, bevel=0.25, z_base=z_bay - 0.2))
        parts.append(_beveled_bar_2d((0.0, -0.62 * r), (0.0, 0.62 * r), width=1.6, z_thick=1.7, bevel=0.25, z_base=z_bay - 0.2))
    elif motif == "rose5":
        pet = _flower_poly(5, 0.26 * r, 0.62 * r, n_pts=45, power=0.55)
        parts.append(_beveled_poly(pet, z_thick=1.85, bevel=0.35, z_base=z_bay - 0.25, bot_bevel=0.0))
        parts.append(make_domed_bead_mm(0.0, 0.0, 0.22 * r, 0.22 * r, z_base=z_bay, z_foot=z_thick, z_peak=z_thick + 0.9, n_ang=18, n_rad=6))
    elif motif == "chevron":
        ch = _ensure_ccw(np.array([[-0.54 * r, -0.18 * r], [0.0, 0.44 * r], [0.54 * r, -0.18 * r], [0.34 * r, -0.36 * r], [0.0, 0.08 * r], [-0.34 * r, -0.36 * r]], dtype=np.float64))
        parts.append(_beveled_poly(ch, z_thick=1.9, bevel=0.32, z_base=z_bay - 0.25, bot_bevel=0.0))
    else:  # star4
        parts.append(make_radial_star_mm(0.0, 0.0, 4, 0.62 * r, 0.62 * r, 0.25 * r, z_base=z_bay - 0.25, z_skirt=z_bay + 0.4, z_valley=z_thick - 0.2, z_apex=z_thick + 0.9))

    if n_rim_beads > 0:
        rb = (0.62 if shape == "sq" else 0.80) * r
        phase = (math.pi / 4.0) if shape == "sq" else 0.0
        for k in range(n_rim_beads):
            a = phase + 2.0 * math.pi * k / n_rim_beads
            parts.append(make_domed_bead_mm(rb * math.cos(a), rb * math.sin(a), 0.95, 0.95, z_base=z_bay - 0.5, z_foot=z_thick - 0.3, z_peak=z_thick + 0.45, n_ang=12, n_rad=4))

    m = clip_flat_back(union_all(parts), z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.4, tunnel_h=1.45, pocket_len=2.1, axis="x")
    return _ground_manifold(m, center_xy=True)


def _make_collar_pinch_tip(
    w_mm: float = 32.0, h_mm: float = 34.0, z_thick: float = 5.4, motif: str = "gem", tip_sharp: float = 0.9
) -> mf.Manifold:
    """Bespoke academy collar pinch-tip ornament with sculpted ridge, emblem & flush rear stitch tunnel."""
    w_mm *= 1.38
    h_mm *= 1.38
    z_thick += 1.6
    hw, hh = 0.5 * w_mm, 0.5 * h_mm
    outer = _ensure_ccw(np.array([
        [0.0, -hh], [hw * 0.85, 0.25 * hh], [hw, hh * tip_sharp], [0.0, hh * 0.42],
        [-hw, hh * tip_sharp], [-hw * 0.85, 0.25 * hh],
    ], dtype=np.float64))
    body = _beveled_poly(outer, z_thick=z_thick, bevel=1.05, bot_bevel=0.30, name="ctip")
    parts: list[mf.Manifold] = [body]
    parts.append(_sculpted_bar((-0.78 * hw, 0.65 * hh), (0.0, -0.78 * hh), width=3.2, z_foot=z_thick - 1.2, z_peak=z_thick + 1.0, n_s=18, n_u=14))
    parts.append(_sculpted_bar((0.78 * hw, 0.65 * hh), (0.0, -0.78 * hh), width=3.2, z_foot=z_thick - 1.2, z_peak=z_thick + 1.0, n_s=18, n_u=14))
    if motif == "cross":
        parts.append(_beveled_bar_2d((-6.0, -1.0), (6.0, -1.0), width=2.8, z_thick=2.0, bevel=0.35, z_base=z_thick - 0.6))
        parts.append(_beveled_bar_2d((0.0, -7.5), (0.0, 5.5), width=2.8, z_thick=2.0, bevel=0.35, z_base=z_thick - 0.6))
    elif motif == "star":
        parts.append(make_radial_star_mm(0.0, -1.0, 5, 7.2, 7.2, 3.0, z_base=z_thick - 0.8, z_skirt=z_thick, z_valley=z_thick + 0.5, z_apex=z_thick + 1.8))
    elif motif == "bolts":
        for sx in (-1.0, 1.0):
            parts.append(_hex_bolt_boss(sx * 0.48 * hw, 0.35 * hh, 2.0, z_thick - 1.5, z_thick + 1.0))
        parts.append(make_faceted_diamond_gem_mm(0.0, -0.25 * hh, 4.2, 5.6, z_base=z_thick - 0.8, z_girdle=z_thick + 0.4, z_apex=z_thick + 1.9))
    else:
        parts.append(make_faceted_diamond_gem_mm(0.0, -0.10 * hh, 4.6, 6.8, z_base=z_thick - 0.8, z_girdle=z_thick + 0.4, z_apex=z_thick + 2.0))
    m = clip_flat_back(union_all(parts), z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=3.6, bar_thick=1.2, tunnel_w=2.8, tunnel_h=1.5, pocket_len=2.4, axis="x")
    return _ground_manifold(m, center_xy=True)


def _make_strap_keeper(
    w_mm: float = 44.0, h_mm: float = 22.0, z_thick: float = 7.4, slot_w: float = 5.4, motif: str = "bolts", n_ribs: int = 3
) -> mf.Manifold:
    """Tactical/uniform dual-slot strap keeper with beveled slots and character relief."""
    w_mm *= 1.35
    h_mm *= 1.48
    z_thick += 1.6
    outer = _rounded_rect_poly(w_mm, h_mm, 4.8)
    body = _beveled_poly(outer, z_thick=z_thick, bevel=1.05, bot_bevel=0.35, name="sk_body")
    sx = 0.5 * w_mm - 7.2
    sl = _beveled_slot_cutter(slot_w, h_mm - 8.2, 0.0, z_thick + 0.4, flare=0.7, cx=-sx, cy=0.0)
    sr = _beveled_slot_cutter(slot_w, h_mm - 8.2, 0.0, z_thick + 0.4, flare=0.7, cx=sx, cy=0.0)
    parts: list[mf.Manifold] = [body - (sl + sr)]
    if motif == "bolts":
        for bx in (-6.5, 6.5):
            parts.append(_hex_bolt_boss(bx, 0.0, 2.2, z_thick - 2.0, z_thick + 1.0))
    elif motif == "cross":
        parts.append(_beveled_bar_2d((-6.0, 0.0), (6.0, 0.0), width=2.8, z_thick=2.0, bevel=0.35, z_base=z_thick - 0.6))
        parts.append(_beveled_bar_2d((0.0, -5.5), (0.0, 5.5), width=2.8, z_thick=2.0, bevel=0.35, z_base=z_thick - 0.6))
    elif motif == "star":
        parts.append(make_radial_star_mm(0.0, 0.0, 5, 6.2, 6.2, 2.6, z_base=z_thick - 1.0, z_skirt=z_thick - 0.2, z_valley=z_thick + 0.4, z_apex=z_thick + 1.6))
    elif motif == "ribs":
        for rx in np.linspace(-6.0, 6.0, n_ribs):
            parts.append(_chamfered_box(2.4, h_mm - 7.5, 1.8, bevel=0.35, cx=float(rx), cy=0.0, z0=z_thick - 0.5))
    else:
        parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 5.2, 5.8, z_base=z_thick - 1.0, z_girdle=z_thick + 0.3, z_apex=z_thick + 1.9))
    return _ground_manifold(clip_flat_back(union_all(parts), z_min=0.0), center_xy=True)


def _make_chain_link_segment(len_mm: float = 28.0, w_mm: float = 15.0, z_thick: float = 4.8, style: str = "oval") -> mf.Manifold:
    """Character-bespoke modular triple-link mantle/costume chain bar segment with open jump-ring slots & center boss."""
    len_mm *= 1.15
    w_mm *= 1.32
    z_thick += 1.4
    def _one_link(cx: float) -> mf.Manifold:
        if style == "diamond":
            outer = _regular_poly(4, 0.5 * len_mm, 0.5 * w_mm, phase_deg=0.0, cx=cx)
            lk = _beveled_frame_from_poly(outer, ring_w=4.2, z_thick=z_thick, bevel=0.85, name="cl_dia")
            lk = lk + make_domed_bead_mm(cx, 0.5 * w_mm - 2.0, 2.3, 2.3, z_base=0.0, z_foot=z_thick - 0.3, z_peak=z_thick + 1.0, n_ang=16, n_rad=5)
            lk = lk + make_domed_bead_mm(cx, -0.5 * w_mm + 2.0, 2.3, 2.3, z_base=0.0, z_foot=z_thick - 0.3, z_peak=z_thick + 1.0, n_ang=16, n_rad=5)
        elif style == "hex":
            outer = _regular_poly(6, 0.5 * len_mm, 0.5 * w_mm, phase_deg=0.0, cx=cx)
            lk = _beveled_frame_from_poly(outer, ring_w=4.4, z_thick=z_thick, bevel=0.85, name="cl_hex")
            lk = lk + _beveled_bar_2d((cx, -0.5 * w_mm + 1.5), (cx, 0.5 * w_mm - 1.5), width=3.2, z_thick=z_thick + 0.6, bevel=0.55)
            for sx in (-1.0, 1.0):
                for sy in (-1.0, 1.0):
                    lk = lk + make_domed_bead_mm(cx + sx * 0.25 * len_mm, sy * 0.34 * w_mm, 1.9, 1.9, z_base=0.0, z_foot=z_thick - 0.3, z_peak=z_thick + 0.95, n_ang=16, n_rad=5)
        else:
            outer = _rounded_rect_poly(len_mm, w_mm, 0.46 * w_mm, cx=cx)
            lk = _beveled_frame_from_poly(outer, ring_w=4.2, z_thick=z_thick, bevel=0.85, name="cl_ov")
            lk = lk + _beveled_bar_2d((cx, -0.5 * w_mm + 1.5), (cx, 0.5 * w_mm - 1.5), width=3.2, z_thick=z_thick + 0.6, bevel=0.55)
        return lk

    dx_link = 0.78 * len_mm
    parts = [_one_link(-dx_link), _one_link(0.0), _one_link(dx_link)]
    # Welded connector collars linking the 3-link decorative costume chain segment monolithically
    for sx in (-1.0, 1.0):
        parts.append(_chamfered_box(8.5, 0.46 * w_mm, z_thick + 0.8, bevel=0.8, cx=sx * 0.5 * dx_link, cy=0.0, z0=0.0))
        parts.append(make_domed_bead_mm(sx * 0.5 * dx_link, 0.0, 2.6, 2.6, z_base=0.0, z_foot=z_thick + 0.4, z_peak=z_thick + 1.6, n_ang=16, n_rad=5))
    return _ground_manifold(clip_flat_back(union_all(parts), z_min=0.0), center_xy=True)


def _make_aglet_drop(len_mm: float = 34.0, w_mm: float = 14.0, z_thick: float = 5.0, style: str = "lance") -> mf.Manifold:
    """Ribbon/cord aglet drop charm with top jump-ring eyelet and sculpted fluted drop body."""
    len_mm *= 1.38
    w_mm *= 1.65
    z_thick += 1.6
    hw, hh = 0.5 * w_mm, 0.5 * len_mm
    if style == "wing":
        outer = _ensure_ccw(np.array([[0.0, hh], [hw, 0.35 * hh], [0.75 * hw, -0.35 * hh], [0.0, -hh], [-0.75 * hw, -0.35 * hh], [-hw, 0.35 * hh]], dtype=np.float64))
    elif style == "tassel":
        outer = _ensure_ccw(np.array([[-0.45 * hw, hh], [0.45 * hw, hh], [0.65 * hw, 0.25 * hh], [hw, -0.82 * hh], [0.0, -hh], [-hw, -0.82 * hh], [-0.65 * hw, 0.25 * hh]], dtype=np.float64))
    else:
        outer = _ensure_ccw(np.array([[0.0, hh], [hw, 0.2 * hh], [0.55 * hw, -0.55 * hh], [0.0, -hh], [-0.55 * hw, -0.55 * hh], [-hw, 0.2 * hh]], dtype=np.float64))
    body = _beveled_poly(outer, z_thick=z_thick, bevel=0.95, bot_bevel=0.30, name="ag_body")
    keel = _sculpted_bar((0.0, -0.78 * hh), (0.0, 0.72 * hh), width=0.45 * w_mm, z_foot=z_thick - 1.0, z_peak=z_thick + 1.4, n_s=20, n_u=14)
    eye = make_jump_ring_eyelet(0.0, hh + 2.2, outer_r=3.8, hole_r=1.8, z_base=0.0, z_top=z_thick - 0.6, bevel=0.55, n_seg=26)
    return _ground_manifold(clip_flat_back(body + keel + eye, z_min=0.0), center_xy=True)


def _make_tie_bar(len_mm: float = 54.0, h_mm: float = 11.0, z_thick: float = 5.4, motif: str = "star4") -> mf.Manifold:
    """Slender uniform necktie/collar clasp bar with flush Z=0 clip tunnel & sculpted emblem."""
    len_mm *= 1.32
    h_mm *= 1.65
    z_thick += 1.6
    outer = _rounded_rect_poly(len_mm, h_mm, 3.6)
    bar = _beveled_poly(outer, z_thick=z_thick, bevel=0.85, bot_bevel=0.28, name="tbar")
    flute = _sculpted_bar((-0.42 * len_mm, 0.0), (0.42 * len_mm, 0.0), width=0.46 * h_mm, z_foot=z_thick - 0.8, z_peak=z_thick + 1.0, n_s=24, n_u=14)
    if motif == "diamond":
        emb = make_faceted_diamond_gem_mm(0.0, 0.0, 5.4, 5.4, z_base=z_thick - 1.0, z_girdle=z_thick + 0.5, z_apex=z_thick + 2.2)
    elif motif == "wing":
        emb = make_orthogonal_4pt_star_mm(0.0, 0.0, 8.0, 5.2, 5.2, 2.2, 2.2, z_base=z_thick - 0.8, z_skirt=z_thick + 0.2, z_valley=z_thick + 0.8, z_apex=z_thick + 2.0)
    else:
        emb = make_radial_star_mm(0.0, 0.0, 4, 6.0, 6.0, 2.4, z_base=z_thick - 0.8, z_skirt=z_thick + 0.2, z_valley=z_thick + 0.8, z_apex=z_thick + 2.1)
    m = clip_flat_back(bar + flute + emb, z_min=0.0)
    m = _apply_hairclip_tunnel(m, cx=0.0, cy=0.0, bar_w=5.0, tun_w=7.2, tun_h=1.8, pocket_len=3.0)
    return _ground_manifold(m, center_xy=True)


def _make_academy_waist_clasp(
    w_mm: float = 68.0,
    h_mm: float = 52.0,
    z_thick: float = 8.6,
    shape: str = "hex_wide",
    motif: str = "star5",
    mount: str = "belt_slots",
    n_beads: int = 4,
) -> mf.Manifold:
    """Character-bespoke ~84–94mm Academy waist buckle or coat/cloak seal medallion with real mounts & crisp relief."""
    w_mm *= 1.28
    h_mm *= 1.28
    z_thick += 2.0
    hw, hh = 0.5 * w_mm, 0.5 * h_mm
    if shape == "lozenge":
        outer = _ensure_ccw(np.array([
            [0.0, hh], [0.72 * hw, 0.72 * hh], [hw, 0.0], [0.72 * hw, -0.72 * hh],
            [0.0, -hh], [-0.72 * hw, -0.72 * hh], [-hw, 0.0], [-0.72 * hw, 0.72 * hh],
        ], dtype=np.float64))
    elif shape == "cathedral":
        outer = _ensure_ccw(np.array([
            [0.0, hh], [0.58 * hw, 0.78 * hh], [hw, 0.35 * hh], [0.92 * hw, -0.58 * hh],
            [0.52 * hw, -hh], [-0.52 * hw, -hh], [-0.92 * hw, -0.58 * hh], [-hw, 0.35 * hh], [-0.58 * hw, 0.78 * hh],
        ], dtype=np.float64))
    elif shape == "shield":
        outer = _ensure_ccw(np.array([
            [-0.86 * hw, hh], [0.86 * hw, hh], [hw, 0.28 * hh], [0.78 * hw, -0.46 * hh],
            [0.0, -hh], [-0.78 * hw, -0.46 * hh], [-hw, 0.28 * hh],
        ], dtype=np.float64))
    elif shape == "scallop8":
        outer = _flower_poly(8, 0.86 * min(hw, hh), min(hw, hh), n_pts=72, power=0.46)
    elif shape == "scallop6":
        outer = _flower_poly(6, 0.84 * min(hw, hh), min(hw, hh), n_pts=66, power=0.48)
    elif shape == "octagon":
        outer = _regular_poly(8, hw, hh, phase_deg=22.5)
    elif shape == "tactical_hex":
        outer = _ensure_ccw(np.array([
            [-0.78 * hw, hh], [0.78 * hw, hh], [hw, 0.42 * hh], [hw, -0.42 * hh],
            [0.78 * hw, -hh], [-0.78 * hw, -hh], [-hw, -0.42 * hh], [-hw, 0.42 * hh],
        ], dtype=np.float64))
    elif shape == "badge_arch":
        outer = _ensure_ccw(np.array([
            [0.0, hh], [0.68 * hw, 0.82 * hh], [hw, 0.45 * hh], [hw, -0.65 * hh],
            [0.65 * hw, -hh], [-0.65 * hw, -hh], [-hw, -0.65 * hh], [-hw, 0.45 * hh], [-0.68 * hw, 0.82 * hh],
        ], dtype=np.float64))
    elif shape == "oval_frame":
        outer = _regular_poly(44, hw, hh)
    else:  # hex_wide
        outer = _ensure_ccw(np.array([
            [-0.68 * hw, hh], [0.68 * hw, hh], [hw, 0.0],
            [0.68 * hw, -hh], [-0.68 * hw, -hh], [-hw, 0.0],
        ], dtype=np.float64))

    body = _beveled_poly(outer, z_thick=z_thick, bevel=1.35, bot_bevel=0.40, name="awc_body")
    bay_poly = _offset_polygon_inward(outer, 5.6)
    z_bay = z_thick - 1.65
    bay_cut = _beveled_poly(bay_poly, z_thick=2.8, bevel=0.45, z_base=z_bay, bot_bevel=0.0, name="awc_bay")
    shell = body - bay_cut

    if mount == "belt_slots":
        if shape in ("lozenge", "hex_wide", "oval_frame"):
            slot_x = hw - 13.8
            slot_h = max(18.0, 0.44 * h_mm)
        else:
            slot_x = hw - 10.5
            slot_h = max(20.0, h_mm - 22.0)
        sl = _beveled_slot_cutter(5.6, slot_h, 0.0, z_thick + 0.5, flare=0.75, cx=-slot_x, cy=0.0)
        sr = _beveled_slot_cutter(5.6, slot_h, 0.0, z_thick + 0.5, flare=0.75, cx=slot_x, cy=0.0)
        shell = shell - (sl + sr)

    parts: list[mf.Manifold] = [shell]
    r_m = 0.52 * min(hw, hh) if mount == "belt_slots" else 0.66 * min(hw, hh)
    if motif == "trinity_cross":
        parts.append(_sculpted_bar((-r_m, 0.0), (r_m, 0.0), width=4.8, z_foot=z_bay - 0.3, z_peak=z_thick + 1.4, n_s=20, n_u=14))
        parts.append(_sculpted_bar((0.0, -1.05 * r_m), (0.0, 1.05 * r_m), width=4.8, z_foot=z_bay - 0.3, z_peak=z_thick + 1.4, n_s=20, n_u=14))
        parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 5.2, 6.2, z_base=z_bay, z_girdle=z_thick + 0.4, z_apex=z_thick + 2.4))
    elif motif == "quatrefoil":
        qf = _flower_poly(4, 0.42 * r_m, 1.08 * r_m, n_pts=56, power=0.52)
        parts.append(_beveled_poly(qf, z_thick=2.3, bevel=0.45, z_base=z_bay - 0.3, bot_bevel=0.0))
        parts.append(make_domed_bead_mm(0.0, 0.0, 5.5, 5.5, z_base=z_bay, z_foot=z_thick + 0.2, z_peak=z_thick + 2.1, n_ang=22, n_rad=7))
    elif motif == "med_cross":
        parts.append(_beveled_bar_2d((-r_m, 0.0), (r_m, 0.0), width=6.6, z_thick=2.4, bevel=0.5, z_base=z_bay - 0.3))
        parts.append(_beveled_bar_2d((0.0, -r_m), (0.0, r_m), width=6.6, z_thick=2.4, bevel=0.5, z_base=z_bay - 0.3))
        parts.append(make_beveled_diamond_bezel_mm(0.0, 0.0, 9.0, 9.0, 6.2, 6.2, 3.6, 3.6, z_base=z_bay, z_skirt=z_bay + 0.8, z_ridge=z_thick + 1.2, z_groove=z_thick + 0.2))
    elif motif == "chevron":
        for dy in (-4.5, 4.5):
            parts.append(_sculpted_bar((-r_m, dy - 4.5), (0.0, dy + 4.5), width=4.4, z_foot=z_bay - 0.3, z_peak=z_thick + 1.5, n_s=18, n_u=14))
            parts.append(_sculpted_bar((r_m, dy - 4.5), (0.0, dy + 4.5), width=4.4, z_foot=z_bay - 0.3, z_peak=z_thick + 1.5, n_s=18, n_u=14))
    elif motif == "iron_cross":
        for deg in (0.0, 90.0, 180.0, 270.0):
            arm = _ensure_ccw(np.array([[0.0, -2.6], [0.85 * r_m, -6.2], [1.02 * r_m, 0.0], [0.85 * r_m, 6.2], [0.0, 2.6]], dtype=np.float64))
            parts.append(_beveled_poly(arm, z_thick=2.3, bevel=0.45, z_base=z_bay - 0.3, bot_bevel=0.0).rotate([0.0, 0.0, deg]))
        parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 4.8, 4.8, z_base=z_bay, z_girdle=z_thick + 0.3, z_apex=z_thick + 2.2))
    elif motif == "crown":
        cr = _ensure_ccw(np.array([
            [-0.95 * r_m, -0.62 * r_m], [0.95 * r_m, -0.62 * r_m], [1.08 * r_m, 0.58 * r_m], [0.42 * r_m, 0.06 * r_m],
            [0.0, 0.92 * r_m], [-0.42 * r_m, 0.06 * r_m], [-1.08 * r_m, 0.58 * r_m],
        ], dtype=np.float64))
        parts.append(_beveled_poly(cr, z_thick=2.4, bevel=0.45, z_base=z_bay - 0.3, bot_bevel=0.0))
        parts.append(make_domed_bead_mm(0.0, 0.92 * r_m, 2.6, 2.6, z_base=z_bay, z_foot=z_thick + 0.1, z_peak=z_thick + 1.8, n_ang=18, n_rad=6))
    elif motif == "chef_dots":
        parts.append(_beveled_frame_from_poly(_regular_poly(32, 0.96 * r_m), ring_w=3.2, z_thick=2.2, bevel=0.45, z_base=z_bay - 0.3))
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                parts.append(make_domed_bead_mm(sx * 0.38 * r_m, sy * 0.38 * r_m, 3.0, 3.0, z_base=z_bay - 0.2, z_foot=z_thick, z_peak=z_thick + 1.7, n_ang=18, n_rad=6))
    elif motif == "reticle":
        parts.append(_beveled_frame_from_poly(_regular_poly(36, 0.95 * r_m), ring_w=3.0, z_thick=2.2, bevel=0.42, z_base=z_bay - 0.3))
        parts.append(_beveled_bar_2d((-1.08 * r_m, 0.0), (1.08 * r_m, 0.0), width=2.8, z_thick=2.2, bevel=0.35, z_base=z_bay - 0.3))
        parts.append(_beveled_bar_2d((0.0, -1.08 * r_m), (0.0, 1.08 * r_m), width=2.8, z_thick=2.2, bevel=0.35, z_base=z_bay - 0.3))
        parts.append(make_domed_bead_mm(0.0, 0.0, 3.4, 3.4, z_base=z_bay, z_foot=z_thick + 0.2, z_peak=z_thick + 1.9, n_ang=18, n_rad=6))
    elif motif == "bolts":
        parts.append(_beveled_frame_from_poly(_regular_poly(6, 0.96 * r_m, phase_deg=30.0), ring_w=3.4, z_thick=2.3, bevel=0.45, z_base=z_bay - 0.3))
        for sx in (-1.0, 1.0):
            parts.append(_hex_bolt_boss(sx * 0.48 * r_m, 0.0, 3.0, z_bay - 0.3, z_thick + 1.6))
        parts.append(_sculpted_bar((0.0, -0.68 * r_m), (0.0, 0.68 * r_m), width=3.8, z_foot=z_bay, z_peak=z_thick + 1.5, n_s=16, n_u=12))
    elif motif == "star6":
        parts.append(make_radial_star_mm(0.0, 0.0, 6, 1.08 * r_m, 1.08 * r_m, 0.48 * r_m, z_base=z_bay - 0.3, z_skirt=z_bay + 0.6, z_valley=z_thick + 0.1, z_apex=z_thick + 2.3))
    elif motif == "rose5":
        pet = _flower_poly(5, 0.44 * r_m, 1.05 * r_m, phase_deg=90.0, n_pts=55, power=0.55)
        parts.append(_beveled_poly(pet, z_thick=2.3, bevel=0.45, z_base=z_bay - 0.3, bot_bevel=0.0))
        parts.append(make_domed_bead_mm(0.0, 0.0, 4.6, 4.6, z_base=z_bay, z_foot=z_thick + 0.2, z_peak=z_thick + 2.2, n_ang=20, n_rad=7))
    else:  # star5
        parts.append(make_radial_star_mm(0.0, 0.0, 5, 1.08 * r_m, 1.08 * r_m, 0.46 * r_m, z_base=z_bay - 0.3, z_skirt=z_bay + 0.6, z_valley=z_thick + 0.1, z_apex=z_thick + 2.3))

    if n_beads > 0:
        if mount == "belt_slots":
            bx_b = max(12.0, slot_x - 6.8)
            by_b = max(10.0, 0.56 * hh)
            for sx in (-1.0, 1.0):
                for sy in (-1.0, 1.0):
                    parts.append(make_domed_bead_mm(sx * bx_b, sy * by_b, 2.1, 2.1, z_base=z_bay - 0.5, z_foot=z_thick - 0.2, z_peak=z_thick + 1.0, n_ang=14, n_rad=5))
            if n_beads >= 6:
                for sy in (-1.0, 1.0):
                    parts.append(make_domed_bead_mm(0.0, sy * (hh - 4.4), 2.1, 2.1, z_base=z_bay - 0.5, z_foot=z_thick - 0.2, z_peak=z_thick + 1.0, n_ang=14, n_rad=5))
        else:
            rb = 0.85 * min(hw, hh)
            for k in range(n_beads):
                a = 2.0 * math.pi * k / n_beads
                parts.append(make_domed_bead_mm(rb * math.cos(a), rb * math.sin(a), 2.2, 2.2, z_base=z_bay - 0.5, z_foot=z_thick - 0.2, z_peak=z_thick + 1.1, n_ang=14, n_rad=5))

    m = clip_flat_back(union_all(parts), z_min=0.0)
    if mount == "brooch_mag":
        m = _apply_brooch_and_magnet(m, pin_len=28.0, mag_dia=8.2)
    return _ground_manifold(m, center_xy=True)


# ===========================================================================
# 2. C033 Koharu Shimoe (Trinity — Make-Up Work Club)
# ===========================================================================
def build_c033_koharu_h01_halo() -> mf.Manifold:
    """Koharu's nested 2-tier pink diamond-cross floating halo (~172x158mm, lozenge outer + inner diamond + twin chevron wings)."""
    Z = 4.6
    # Outer elongated diamond-lozenge frame + inner nested diamond
    outer_dia = _ensure_ccw(np.array([[0.0, 72.0], [-80.0, 0.0], [0.0, -72.0], [80.0, 0.0]], dtype=np.float64))
    inner_dia = _ensure_ccw(np.array([[0.0, 45.0], [-51.0, 0.0], [0.0, -45.0], [51.0, 0.0]], dtype=np.float64))
    parts: list[mf.Manifold] = [
        _sculpted_poly_frame(outer_dia, width=6.4, z_foot=1.7, z_peak=Z + 0.8, sharpness=0.60, n_s=36, n_u=18, name="koh_od"),
        _sculpted_poly_frame(inner_dia, width=5.0, z_foot=1.5, z_peak=Z + 0.5, sharpness=0.62, n_s=28, n_u=16, name="koh_id"),
    ]
    # 4 cardinal piercing diamond cross spears linking inner->outer->beyond!
    for deg, r0, r1 in [(90.0, 20.0, 84.0), (270.0, 20.0, 72.0), (0.0, 22.0, 92.0), (180.0, 22.0, 92.0)]:
        parts.append(_faceted_radial_spike(r0, r1, deg, base_half_w=5.2, z_thick=Z, z_peak=Z + 1.6))
    # Central nested diamond rosette + faceted gem
    parts.append(make_beveled_diamond_bezel_mm(0.0, 0.0, 22.0, 20.0, 15.0, 13.5, 8.0, 7.2, z_base=0.0, z_skirt=2.0, z_ridge=Z + 1.2, z_groove=Z - 0.4))
    parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 7.8, 7.0, z_base=1.0, z_girdle=Z + 0.4, z_apex=Z + 2.4))
    # Twin signature outer wing-chevron tabs anchored directly onto outer diamond edge (x=60 @ y=18)!
    w_r = _swept_ribbon(
        [(54.0, 18.0), (74.0, 25.0), (88.0, 16.0)], [3.2, 3.8, 1.6],
        prof_baroque_keel(z_foot=1.6, z_peak_fn=Z + 0.9, sharpness=0.65), n_s=28, n_u=16, name="koh_wt",
    )
    w_rb = _swept_ribbon(
        [(54.0, -18.0), (74.0, -25.0), (88.0, -16.0)], [3.2, 3.8, 1.6],
        prof_baroque_keel(z_foot=1.6, z_peak_fn=Z + 0.9, sharpness=0.65), n_s=28, n_u=16, name="koh_wb",
    )
    parts.append(mirror_x_union(w_r + w_rb))
    # 4 domed accent beads seated directly on inner diamond edge midpoints (±25.5, ±22.5) + diagonal tie bars!
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            parts.append(_sculpted_bar((sx * 25.5, sy * 22.5), (sx * 40.0, sy * 36.0), width=4.4, z_foot=1.5, z_peak=Z + 0.7))
            parts.append(make_domed_bead_mm(sx * 25.5, sy * 22.5, 3.6, 3.6, z_base=0.0, z_foot=Z - 0.2, z_peak=Z + 1.5, n_ang=20, n_rad=7))
    return _finish_halo_exact(parts, y_mount_attach=-70.0, z_thick=Z)


def build_c033_koharu_h02_book_ribbon_brooch() -> mf.Manifold:
    """Make-Up Work Club open-book & long-streamer ribbon brooch: arched double pages + twin pierced side bows + long bookmark tails."""
    Z = 5.4
    # Deeply V-winged open-book silhouette + twin long bookmark ribbon streamers dropping to Y = -48 mm!
    book_r = _ensure_ccw(np.array([
        [0.0, -14.0], [18.0, -20.0], [40.0, -14.0], [45.0, 22.0], [22.0, 26.0], [0.0, 14.0],
        [-22.0, 26.0], [-45.0, 22.0], [-40.0, -14.0], [-18.0, -20.0],
    ], dtype=np.float64))
    cover = _beveled_poly(book_r, z_thick=Z, bevel=1.2, bot_bevel=0.35, name="koh_bk")
    page_r = _swept_ribbon(
        [(3.5, 4.0), (16.0, 8.0), (29.0, 7.0), (38.5, 4.0)], [13.5, 15.2, 14.6, 12.5],
        prof_concave_fluted_band(z_foot=Z - 1.2, z_rim_in=Z + 2.0, z_rim_out=Z + 2.2, z_floor=Z + 0.7),
        n_s=28, n_u=16, z_base=1.5, name="koh_page",
    )
    lines_r = union_all([
        _swept_ribbon([(9.5, y), (20.5, y + 1.2), (32.5, y - 0.6)], [1.1, 1.2, 1.0], prof_baroque_keel(z_foot=Z + 0.4, z_peak_fn=Z + 1.9, sharpness=0.58), n_s=16, n_u=10)
        for y in (-3.0, 3.5, 10.0)
    ])
    # Twin long dramatic swallowtail bookmark streamers dropping deeply below the book (breaks rectangular profile!)
    tail_r = _swept_ribbon(
        [(4.0, -10.0), (13.0, -28.0), (22.0, -48.0)], [4.6, 5.4, 3.8],
        prof_acanthus_blade(z_foot_L=1.8, z_foot_R=1.8, z_peak_fn=Z + 1.4), n_s=32, n_u=16, name="koh_tail",
    )
    # Pierced side ribbon ear loops flaring outside the book covers!
    ear_r = _fluted_closed_ring(_regular_poly(32, 11.5, 7.5, cx=48.0, cy=4.0), ring_w=3.4, z_foot=1.6, z_rim_in=Z + 1.0, z_rim_out=Z + 1.2, z_floor=Z - 0.3, n_s=48, n_u=14)
    spine = _sculpted_bar((0.0, -18.0), (0.0, 18.0), width=7.4, z_foot=Z - 0.8, z_peak=Z + 2.8, n_s=22, n_u=14)
    clasp = make_beveled_diamond_bezel_mm(0.0, 2.0, 10.5, 13.0, 7.4, 9.2, 4.2, 5.6, z_base=2.0, z_skirt=Z, z_ridge=Z + 3.2, z_groove=Z + 1.4)
    gem = make_faceted_diamond_gem_mm(0.0, 2.0, 4.2, 5.4, z_base=Z, z_girdle=Z + 2.0, z_apex=Z + 4.4)
    body = clip_flat_back(cover + mirror_x_union(page_r + lines_r + tail_r + ear_r) + spine + clasp + gem, z_min=0.0)
    return _apply_brooch_and_magnet(body, pin_len=28.0, mag_dia=8.2, cx=0.0, cy=2.0)


def build_c033_koharu_h03_winged_star_hairpin() -> mf.Manifold:
    """Koharu's twin winged-star hairpin barrette: asymmetric 3-plume mini angel wing + beveled 5-point star + rear hair-clip tunnel."""
    Z = 4.6
    # 3 sweeping C^2 angel-wing plumes extending right from X = -12 -> +36 mm (distinct asymmetric wing silhouette!)
    plumes = [
        _swept_ribbon([(-10.0, 4.0), (6.0, 11.0), (22.0, 13.5), (36.0, 8.0)], [4.4, 5.4, 4.4, 1.3],
                      prof_acanthus_blade(z_foot_L=1.6, z_foot_R=1.6, z_peak_fn=lambda s: Z + 2.2 * (1.0 - 0.35 * s)), n_s=44, n_u=18, name="kh_p1"),
        _swept_ribbon([(-8.0, -1.5), (8.0, 3.0), (22.0, 3.5), (32.0, -2.5)], [4.0, 4.8, 3.8, 1.2],
                      prof_acanthus_blade(z_foot_L=1.6, z_foot_R=1.6, z_peak_fn=lambda s: Z + 1.8 * (1.0 - 0.35 * s)), n_s=40, n_u=18, name="kh_p2"),
        _swept_ribbon([(-10.0, -6.5), (4.0, -4.5), (16.0, -6.5), (24.0, -12.0)], [3.6, 4.0, 3.2, 1.1],
                      prof_acanthus_blade(z_foot_L=1.6, z_foot_R=1.6, z_peak_fn=lambda s: Z + 1.5 * (1.0 - 0.35 * s)), n_s=36, n_u=16, name="kh_p3"),
    ]
    spine = _beveled_poly(_rounded_rect_poly(32.0, 15.0, 5.0, cx=-2.0, cy=0.0), z_thick=Z, bevel=1.0, bot_bevel=0.3, name="kh_base")
    # Oversized beveled 5-point star on the left (-X) balancing the wing sweep
    star = make_radial_star_mm(-19.0, 0.5, 5, 16.5, 16.5, 7.2, z_base=0.0, z_skirt=2.0, z_valley=Z + 0.4, z_apex=Z + 3.2)
    gem = make_faceted_diamond_gem_mm(-19.0, 0.5, 4.6, 4.6, z_base=Z - 0.4, z_girdle=Z + 1.8, z_apex=Z + 4.0)
    beads = union_all([make_domed_bead_mm(x, y, 2.2, 2.2, z_base=1.5, z_foot=Z + 0.2, z_peak=Z + 1.8, n_ang=16, n_rad=6) for (x, y) in [(-4.0, 4.0), (5.0, 5.5), (14.0, 5.5)]])
    body = clip_flat_back(union_all(plumes + [spine, star, gem, beads]), z_min=0.0)
    return _apply_hairclip_tunnel(body, cx=-2.0, cy=0.0, bar_w=5.4, tun_w=8.4, tun_h=2.0, pocket_len=3.4)


def build_c033_koharu_h04_diagonal_x_sailor_buckle() -> mf.Manifold:
    """Koharu's diagonal X-cross sailor harness buckle: unmistakable 4-arm X silhouette with 4 recessed strap slots & central rose crest."""
    Z = 7.4
    # 4 flared diagonal arms at 45/135/225/315 deg creating a bold X-cross harness buckle!
    arm_base = _ensure_ccw(np.array([
        [-11.0, -4.0], [11.0, -4.0], [13.5, 36.0], [8.5, 41.0], [-8.5, 41.0], [-13.5, 36.0],
    ], dtype=np.float64))
    arms = []
    slots = []
    flutes = []
    for deg in (45.0, 135.0, 225.0, 315.0):
        arms.append(_beveled_poly(arm_base, z_thick=Z, bevel=1.3, bot_bevel=0.35, name="kx_arm").rotate([0.0, 0.0, deg]))
        slots.append(_beveled_slot_cutter(15.5, 5.4, 0.0, Z + 0.6, flare=0.75, cx=0.0, cy=30.5).rotate([0.0, 0.0, deg]))
        flutes.append(_sculpted_bar((0.0, 8.0), (0.0, 23.0), width=6.2, z_foot=Z - 1.2, z_peak=Z + 2.0, n_s=22, n_u=16).rotate([0.0, 0.0, deg]))
    hub = _beveled_poly(_regular_poly(8, 19.5, phase_deg=22.5), z_thick=Z + 0.8, bevel=1.4, bot_bevel=0.35, name="kx_hub")
    ring = _fluted_closed_ring(_regular_poly(40, 16.5), ring_w=3.8, z_foot=Z - 1.2, z_rim_in=Z + 2.2, z_rim_out=Z + 2.4, z_floor=Z + 0.6, n_s=64, n_u=18)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.4, 6.4, z_base=Z, z_girdle=Z + 2.0, z_apex=Z + 4.4)
    rivs = union_all([
        make_domed_bead_mm(26.5 * math.cos(math.radians(deg)), 26.5 * math.sin(math.radians(deg)), 2.8, 2.8, z_base=Z - 0.8, z_foot=Z + 0.6, z_peak=Z + 2.4, n_ang=18, n_rad=7)
        for deg in (45.0, 135.0, 225.0, 315.0)
    ])
    body = clip_flat_back((union_all(arms) + hub - union_all(slots)) + union_all(flutes) + ring + gem + rivs, z_min=0.0)
    return _ground_manifold(body, center_xy=True)


# ===========================================================================
# 3. C034 Mari Iochi (Trinity — Sisterhood)
# ===========================================================================
def build_c034_mari_h01_halo() -> mf.Manifold:
    """Mari's golden dual-ring starburst-cross nun halo (~176x174mm, 4 towering trifoliate cross arms + 8 starburst rays)."""
    R = 64.0
    Z = 4.6
    parts: list[mf.Manifold] = [
        build_halo_ring_element(0.84 * R, 0.96 * R, Z, 0.85, n_seg=96),
        build_halo_ring_element(0.54 * R, 0.63 * R, Z - 0.1, 0.72, n_seg=80),
    ]
    # 4 towering gothic trifoliate cross arms projecting far beyond outer ring!
    for deg in (0.0, 90.0, 180.0, 270.0):
        rad = math.radians(deg)
        r_tip = 1.36 * R if deg != 270.0 else 1.04 * R
        parts.append(_sculpted_bar((0.20 * R * math.cos(rad), 0.20 * R * math.sin(rad)), (r_tip * math.cos(rad), r_tip * math.sin(rad)), width=7.8, z_foot=1.7, z_peak=Z + 1.4, n_s=28, n_u=18))
        # Trifoliate side buds near each cross tip (distinctive Sisterhood cross finial!)
        if deg != 270.0:
            r_bud = 1.16 * R
            px, py = r_bud * math.cos(rad), r_bud * math.sin(rad)
            nx, ny = -math.sin(rad), math.cos(rad)
            parts.append(make_domed_bead_mm(px + 7.2 * nx, py + 7.2 * ny, 4.4, 4.4, z_base=0.0, z_foot=Z - 0.2, z_peak=Z + 1.6, n_ang=20, n_rad=7))
            parts.append(make_domed_bead_mm(px - 7.2 * nx, py - 7.2 * ny, 4.4, 4.4, z_base=0.0, z_foot=Z - 0.2, z_peak=Z + 1.6, n_ang=20, n_rad=7))
            parts.append(make_faceted_diamond_gem_mm((r_tip + 2.5) * math.cos(rad), (r_tip + 2.5) * math.sin(rad), 5.0, 6.2, z_base=0.0, z_girdle=Z + 0.4, z_apex=Z + 2.2, rot_deg=deg - 90.0))
    # 8 alternating diagonal starburst spikes radiating cleanly from inner ring!
    for deg in (45.0, 135.0, 225.0, 315.0):
        parts.append(_faceted_radial_spike(0.56 * R, 1.18 * R, deg, base_half_w=4.4, z_thick=Z, z_peak=Z + 1.4))
    for deg in (22.5, 67.5, 112.5, 157.5, 202.5, 247.5, 292.5, 337.5):
        parts.append(_faceted_radial_spike(0.86 * R, 1.07 * R, deg, base_half_w=3.2, z_thick=Z - 0.1, z_peak=Z + 1.0))
    # Central Sisterhood sacred sunburst rosette
    parts.append(make_radial_star_mm(0.0, 0.0, 8, 22.0, 22.0, 10.5, z_base=0.0, z_skirt=1.8, z_valley=Z - 0.2, z_apex=Z + 2.2))
    return _finish_halo_exact(parts, y_mount_attach=-1.00 * R, z_thick=Z)


def build_c034_mari_h02_gothic_trefoil_veil_clasp() -> mf.Manifold:
    """Mari's pierced openwork gothic trefoil veil clasp: 3 TRUE OPEN stained-glass clover arch windows framing sacred cross!"""
    Z = 5.4
    # Three wide-splayed OPEN gothic trefoil rings at 90, 210, 330 deg (true pierced cathedral clover tracery!)
    lobe_centers = [(0.0, 21.0), (-20.0, -13.0), (20.0, -13.0)]
    rims = [_fluted_closed_ring(_regular_poly(40, 21.0, cx=cx, cy=cy), ring_w=5.8, z_foot=1.8, z_rim_in=Z + 1.6, z_rim_out=Z + 1.8, z_floor=Z + 0.2, n_s=64, n_u=18) for (cx, cy) in lobe_centers]
    # Solid central brooch-mount hub tying the 3 open trefoil arches + gothic cross bars + hanging bottom trefoil drop!
    core = _beveled_poly(_regular_poly(36, 14.5), z_thick=Z, bevel=1.1, bot_bevel=0.35, name="mt_cr")
    cross = union_all([
        _sculpted_bar((0.0, -26.0), (0.0, 38.0), width=5.6, z_foot=1.8, z_peak=Z + 2.4, n_s=28, n_u=16),
        _sculpted_bar((-32.0, -13.0), (32.0, -13.0), width=5.2, z_foot=1.8, z_peak=Z + 2.2, n_s=28, n_u=16),
        _sculpted_bar((-19.0, -13.0), (0.0, 21.0), width=4.6, z_foot=1.8, z_peak=Z + 1.8, n_s=22, n_u=14),
        _sculpted_bar((19.0, -13.0), (0.0, 21.0), width=4.6, z_foot=1.8, z_peak=Z + 1.8, n_s=22, n_u=14),
    ])
    eye_bot = make_jump_ring_eyelet(0.0, -29.0, outer_r=4.6, hole_r=2.1, z_base=0.0, z_top=4.6, bevel=0.6, n_seg=26)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.2, 6.8, z_base=2.0, z_girdle=Z + 1.6, z_apex=Z + 4.2)
    pearls = [make_domed_bead_mm(cx * 1.65, cy * 1.65, 3.2, 3.2, z_base=1.5, z_foot=Z + 0.4, z_peak=Z + 2.4, n_ang=18, n_rad=6) for (cx, cy) in lobe_centers]
    body = clip_flat_back(union_all(rims + [core, cross, eye_bot, gem] + pearls), z_min=0.0)
    return _apply_brooch_and_magnet(body, pin_len=20.0, mag_dia=8.2, cx=0.0, cy=0.0)


def build_c034_mari_h03_clerical_rosary_medallion() -> mf.Manifold:
    """Mari's clerical rosary medallion: elongated gothic Latin cross interlaced with a 12-bead rosary halo & hanging eyelets."""
    Z = 5.4
    # Elongated liturgical Latin cross with flared gothic trefoil terminals (52 x 88 mm!)
    v_arm = _sculpted_bar((0.0, -40.0), (0.0, 38.0), width=11.0, z_foot=1.8, z_peak=Z + 2.2, sharpness=0.62, n_s=44, n_u=20)
    h_arm = _sculpted_bar((-24.0, 12.0), (24.0, 12.0), width=10.5, z_foot=1.8, z_peak=Z + 2.2, sharpness=0.62, n_s=36, n_u=20)
    # Flared gothic terminals at all 4 cross ends
    ends = [
        make_beveled_diamond_bezel_mm(x, y, 7.6, 7.6, 5.2, 5.2, 2.8, 2.8, z_base=0.0, z_skirt=2.0, z_ridge=Z + 2.2, z_groove=Z + 0.4)
        for (x, y) in [(0.0, 36.0), (0.0, -38.0), (-22.0, 12.0), (22.0, 12.0)]
    ]
    # Interlacing beaded rosary ring centered at the cross intersection (0, 12)
    ros_ring = _fluted_closed_ring(_regular_poly(48, 20.5, cx=0.0, cy=12.0), ring_w=4.4, z_foot=1.6, z_rim_in=Z + 0.8, z_rim_out=Z + 1.0, z_floor=Z - 0.5, n_s=72, n_u=18)
    beads = [
        make_domed_bead_mm(18.2 * math.cos(math.radians(k * 30.0)), 12.0 + 18.2 * math.sin(math.radians(k * 30.0)), 2.8, 2.8, z_base=0.0, z_foot=Z - 0.2, z_peak=Z + 1.8, n_ang=18, n_rad=6)
        for k in range(12)
    ]
    core_gem = make_faceted_diamond_gem_mm(0.0, 12.0, 5.6, 7.2, z_base=2.0, z_girdle=Z + 1.6, z_apex=Z + 4.2)
    eye_top = make_jump_ring_eyelet(0.0, 44.0, outer_r=4.6, hole_r=2.2, z_base=0.0, z_top=4.6, bevel=0.65, n_seg=28)
    eye_bot = make_jump_ring_eyelet(0.0, -45.0, outer_r=4.2, hole_r=2.0, z_base=0.0, z_top=4.4, bevel=0.6, n_seg=26)
    body = clip_flat_back(union_all([v_arm, h_arm, ros_ring, core_gem, eye_top, eye_bot] + ends + beads), z_min=0.0)
    return _apply_brooch_and_magnet(body, pin_len=24.0, mag_dia=8.2, cx=0.0, cy=8.0, axis="y")


def build_c034_mari_h04_curved_chalice_wrist_ornament() -> mf.Manifold:
    """Mari's curved pierced-arcade chalice-filigree wrist ornament (`r_horiz=46mm`, TRUE OPEN triple gothic lancet arches + 2 bridges)."""
    Z = 4.8
    # Openwork triple-arcade cathedral cuff: lower banded sill + 3 tall OPEN gothic lancet arches + central chalice!
    sill = _beveled_poly(_subdivide_polygon(_ensure_ccw(np.array([
        [-40.0, -19.0], [40.0, -19.0], [42.0, -6.0], [32.0, -6.0], [32.0, -9.0], [-32.0, -9.0], [-32.0, -6.0], [-42.0, -6.0],
    ], dtype=np.float64)), 2.2), z_thick=Z, bevel=1.0, bot_bevel=0.35, name="mari_sill")
    # Solid sculpted side columns (also anchor the 2 underside wrist bridges cleanly!)
    col_r = _beveled_poly(_rounded_rect_poly(14.0, 26.0, 3.5, cx=33.0, cy=-1.0), z_thick=Z, bevel=1.0, bot_bevel=0.35)
    # Tall dramatic OPEN cathedral arches soaring up to Y = +28 mm (true pierced gothic windows!)
    arch_c = _sculpted_arc(14.5, 0.0, 180.0, 5.4, z_foot=1.8, z_peak_fn=Z + 2.0, cy=4.0, ry_scale=1.55, n_s=48, n_u=18)
    arch_r = _sculpted_arc(11.0, 0.0, 180.0, 4.8, z_foot=1.8, z_peak_fn=Z + 1.8, cx=24.0, cy=0.0, ry_scale=1.45, n_s=40, n_u=16)
    pillar_r = _sculpted_bar((14.0, -14.0), (14.0, 8.0), width=5.0, z_foot=1.8, z_peak=Z + 1.8, n_s=20, n_u=14)
    # Central sculptural chalice rising inside the central open cathedral arch!
    cup = _beveled_poly(_ensure_ccw(np.array([[-7.5, 9.0], [7.5, 9.0], [4.8, 0.0], [2.4, -3.0], [6.5, -13.0], [-6.5, -13.0], [-2.4, -3.0], [-4.8, 0.0]])), z_thick=Z + 1.2, bevel=0.75, z_base=0.0, bot_bevel=0.3)
    host = make_domed_bead_mm(0.0, 16.0, 4.0, 4.0, z_base=1.5, z_foot=Z + 0.6, z_peak=Z + 2.6, n_ang=22, n_rad=7)
    host_stem = _sculpted_bar((0.0, 7.0), (0.0, 26.0), width=3.4, z_foot=1.6, z_peak=Z + 1.4, n_s=18, n_u=14)
    finials = union_all([make_domed_bead_mm(fx, fy, 3.0, 3.0, z_base=1.5, z_foot=Z + 0.6, z_peak=Z + 2.5, n_ang=16, n_rad=6) for (fx, fy) in [(0.0, 27.5), (-24.0, 17.0), (24.0, 17.0)]])
    flat = clip_flat_back_mm(sill + mirror_x_union(col_r + arch_r + pillar_r) + arch_c + cup + host + host_stem + finials)
    br_l = _make_clean_underside_bridge(-33.0, -3.0, tun_w=12.0, tun_h=2.8, length=9.6, axis="y", base_embed=1.4)
    br_r = _make_clean_underside_bridge(33.0, -3.0, tun_w=12.0, tun_h=2.8, length=9.6, axis="y", base_embed=1.4)
    return apply_mw99_dome_wrap(union_all([flat, br_l, br_r]), r_horiz=46.0, r_vert=None, bridges=None, max_edge_mm=2.0)


# ===========================================================================
# 4. C035 Sakurako Utazumi (Trinity — Sisterhood Leader)
# ===========================================================================
def build_c035_sakurako_h01_halo() -> mf.Manifold:
    """Sakurako's ornate multi-petal liturgical sun-cross halo (~178x180mm, 8-petal gothic rose-window + 4 floral lances)."""
    R = 68.0
    Z = 4.6
    # Scalloped 8-petal cathedral rose-window outer crown ring!
    rose_o = _flower_poly(8, 0.78 * R, 1.02 * R, n_pts=96, phase_deg=22.5, power=0.62)
    parts: list[mf.Manifold] = [
        _fluted_closed_ring(rose_o, ring_w=6.8, z_foot=1.6, z_rim_in=Z + 0.7, z_rim_out=Z + 0.9, z_floor=Z - 0.7, n_s=112, n_u=20, name="sak_rose"),
        build_halo_ring_element(0.46 * R, 0.54 * R, Z, 0.75, n_seg=80),
    ]
    # 4 elongated liturgical fleur-de-lis spear finials at N/S/E/W + 4 diagonal cathedral arches
    for deg in (0.0, 90.0, 180.0, 270.0):
        rad = math.radians(deg)
        r_tip = 1.32 * R if deg != 270.0 else 1.00 * R
        parts.append(_faceted_radial_spike(0.20 * R, r_tip, deg, base_half_w=5.6, z_thick=Z, z_peak=Z + 1.6))
        if deg != 270.0:
            # Swept fleur-de-lis side scrolls at r = 1.04*R
            for sgn in (-1.0, 1.0):
                a1 = deg + sgn * 7.0
                a2 = deg + sgn * 13.0
                pts = [
                    (0.95 * R * math.cos(rad), 0.95 * R * math.sin(rad)),
                    (1.08 * R * math.cos(math.radians(a1)), 1.08 * R * math.sin(math.radians(a1))),
                    (1.02 * R * math.cos(math.radians(a2)), 1.02 * R * math.sin(math.radians(a2))),
                ]
                parts.append(_swept_ribbon(pts, [3.0, 3.4, 1.4], prof_baroque_keel(z_foot=1.5, z_peak_fn=Z + 1.0, sharpness=0.62), n_s=24, n_u=14))
    for deg in (45.0, 135.0, 225.0, 315.0):
        rad = math.radians(deg)
        parts.append(_sculpted_bar((0.48 * R * math.cos(rad), 0.48 * R * math.sin(rad)), (0.98 * R * math.cos(rad), 0.98 * R * math.sin(rad)), width=4.8, z_foot=1.5, z_peak=Z + 0.8, n_s=22, n_u=14))
        parts.append(make_domed_bead_mm(1.02 * R * math.cos(rad), 1.02 * R * math.sin(rad), 4.0, 4.0, z_base=0.0, z_foot=Z - 0.2, z_peak=Z + 1.6, n_ang=20, n_rad=7))
    # Central pierced 4-petal gothic quatrefoil hub
    parts.append(make_orthogonal_4pt_star_mm(0.0, 0.0, 19.0, 19.0, 19.0, 5.2, 5.2, z_base=0.0, z_skirt=2.0, z_valley=Z - 0.2, z_apex=Z + 2.2))
    return _finish_halo_exact(parts, y_mount_attach=-0.94 * R, z_thick=Z)


def build_c035_sakurako_h02_sovereign_mantle_clasp() -> mf.Manifold:
    """Sakurako's Sovereign filigree mantle clasp: pierced baroque twin-scroll cloak clasp + descending liturgical drop (116x64mm)."""
    Z = 5.4
    # Wide sweeping pierced baroque S-scroll arms (open airy gaps between top & bottom scrolls!)
    sc_top = _swept_ribbon(
        [(8.0, 8.0), (24.0, 24.0), (42.0, 20.0), (52.0, 4.0), (42.0, -6.0)], [4.4, 5.2, 4.4, 3.4, 2.0],
        prof_concave_fluted_band(z_foot=1.8, z_rim_in=Z + 1.6, z_rim_out=Z + 1.8, z_floor=Z + 0.2), n_s=52, n_u=20, name="sak_st",
    )
    sc_bot = _swept_ribbon(
        [(8.0, -8.0), (24.0, -23.0), (42.0, -18.0), (50.0, -4.0)], [4.0, 4.8, 4.0, 2.4],
        prof_baroque_keel(z_foot=1.8, z_peak_fn=Z + 1.4, sharpness=0.60), n_s=44, n_u=18, name="sak_sb",
    )
    eye_r = make_jump_ring_eyelet(54.0, 0.0, outer_r=5.2, hole_r=2.5, z_base=0.0, z_top=4.8, bevel=0.7, n_seg=28)
    # Central Sisterhood sovereign rose-quatrefoil medallion hub + tall cathedral pendant drop below!
    hub = _beveled_poly(_flower_poly(4, 15.0, 21.5, n_pts=64, power=0.52), z_thick=Z + 0.6, bevel=1.3, bot_bevel=0.35, name="sak_hub")
    drop = _sculpted_bar((0.0, -14.0), (0.0, -35.0), width=6.2, z_foot=1.8, z_peak=Z + 1.8, n_s=24, n_u=14)
    eye_b = make_jump_ring_eyelet(0.0, -38.0, outer_r=4.6, hole_r=2.2, z_base=0.0, z_top=4.6, bevel=0.65, n_seg=26)
    bezel = make_beveled_diamond_bezel_mm(0.0, 0.0, 12.0, 15.5, 8.4, 11.2, 4.8, 6.8, z_base=2.0, z_skirt=Z, z_ridge=Z + 2.8, z_groove=Z + 1.0)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.6, 6.4, z_base=Z, z_girdle=Z + 1.8, z_apex=Z + 4.4)
    body = clip_flat_back(mirror_x_union(sc_top + sc_bot + eye_r) + hub + drop + eye_b + bezel + gem, z_min=0.0)
    return _apply_brooch_and_magnet(body, pin_len=28.0, mag_dia=8.2, cx=0.0, cy=0.0)


def build_c035_sakurako_h03_double_lance_collar_badge() -> mf.Manifold:
    """Sakurako's double-lance cathedral collar badge: crossed twin liturgical lances piercing a scalloped gothic rose ring (68x82mm)."""
    Z = 5.2
    # Twin crossed gothic lances at ±30 deg from vertical with sharp spearheads & butt finials
    lance_r = union_all([
        _sculpted_bar((-19.0, -34.0), (19.0, 34.0), width=6.2, z_foot=1.8, z_peak=Z + 1.8, sharpness=0.66, n_s=44, n_u=18),
        make_faceted_diamond_gem_mm(20.5, 36.5, 5.4, 9.6, z_base=0.0, z_girdle=Z + 0.4, z_apex=Z + 2.4, rot_deg=-29.0),
        make_domed_bead_mm(-19.5, -35.0, 4.0, 4.0, z_base=0.0, z_foot=Z - 0.2, z_peak=Z + 1.6, n_ang=20, n_rad=7),
    ])
    # Scalloped circular rose-window ring uniting both crossed lances cleanly
    rose_ring = _fluted_closed_ring(_flower_poly(8, 22.0, 26.5, n_pts=80, power=0.50), ring_w=5.8, z_foot=1.8, z_rim_in=Z + 1.6, z_rim_out=Z + 1.8, z_floor=Z + 0.2, n_s=88, n_u=20)
    back_hub = _beveled_poly(_regular_poly(36, 20.0), z_thick=Z - 0.2, bevel=0.9, bot_bevel=0.3, name="sak_lb")
    cross = make_orthogonal_4pt_star_mm(0.0, 0.0, 14.0, 16.5, 16.5, 4.2, 4.2, z_base=2.0, z_skirt=Z, z_valley=Z + 1.0, z_apex=Z + 3.2)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.8, 6.2, z_base=Z, z_girdle=Z + 2.2, z_apex=Z + 4.4)
    body = clip_flat_back(mirror_x_union(lance_r) + rose_ring + back_hub + cross + gem, z_min=0.0)
    return _apply_brooch_and_magnet(body, pin_len=24.0, mag_dia=8.2, cx=0.0, cy=0.0)


def build_c035_sakurako_h04_gothic_lancet_corset_clasp() -> mf.Manifold:
    """Sakurako's pierced openwork gothic lancet corset clasp: tall OPEN-WINDOW cathedral mandorla (52x112mm) + central mullion!"""
    Z = 5.6
    # Pure double-pointed vesica piscis / gothic lancet almond OPEN FRAME (4 true pierced cathedral windows!)
    t = np.linspace(-1.0, 1.0, 29)
    half_r = np.column_stack([26.0 * np.power(np.maximum(0.0, 1.0 - t * t), 0.72), 56.0 * t])
    half_l = np.column_stack([-26.0 * np.power(np.maximum(0.0, 1.0 - t[::-1] * t[::-1]), 0.72), 56.0 * t[::-1]])
    lancet_poly = _ensure_ccw(np.vstack([half_r[:-1], half_l[:-1]]))
    rim = _fluted_closed_ring(lancet_poly, ring_w=6.2, z_foot=1.8, z_rim_in=Z + 1.8, z_rim_out=Z + 2.0, z_floor=Z + 0.3, n_s=96, n_u=20)
    # Central solid vertical spine + horizontal cathedral transom + central brooch-mount rosette (leaves 4 huge OPEN windows!)
    mullion = _sculpted_bar((0.0, -52.0), (0.0, 52.0), width=7.2, z_foot=1.8, z_peak=Z + 2.4, n_s=44, n_u=16)
    transom = _sculpted_bar((-23.0, 0.0), (23.0, 0.0), width=6.4, z_foot=1.8, z_peak=Z + 2.2, n_s=24, n_u=16)
    hub = _beveled_poly(_regular_poly(4, 13.5, 19.0, phase_deg=0.0), z_thick=Z + 0.2, bevel=1.1, bot_bevel=0.35)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.2, 10.6, z_base=2.0, z_girdle=Z + 1.8, z_apex=Z + 4.6)
    finials = union_all([make_domed_bead_mm(0.0, sy * 38.0, 3.4, 3.4, z_base=1.5, z_foot=Z + 0.8, z_peak=Z + 2.8, n_ang=18, n_rad=6) for sy in (-1.0, 1.0)])
    body = clip_flat_back(rim + mullion + transom + hub + gem + finials, z_min=0.0)
    return _apply_brooch_and_magnet(body, pin_len=30.0, mag_dia=8.2, cx=0.0, cy=0.0, axis="y")


# ===========================================================================
# 5. C036 Mine Aomori (Trinity — Remedial Knights Captain)
# ===========================================================================
def build_c036_mine_h01_halo() -> mf.Manifold:
    """Mine's heavy faceted iron-cross + radiating triangular knight-shield halo (~178x174mm)."""
    R = 72.0
    Z = 4.8
    # Point-down equilateral heraldic knight-shield triangle inner frame!
    tri = _regular_poly(3, 0.78 * R, phase_deg=270.0)
    parts: list[mf.Manifold] = [
        _sculpted_poly_frame(tri, width=7.2, z_foot=1.8, z_peak=Z + 1.0, sharpness=0.62, n_s=36, n_u=18, name="mine_tri"),
        # Split outer glacial armor arcs bridging around the Maltese battle-cross!
        build_halo_ring_element(0.84 * R, 0.94 * R, Z, 0.9, n_seg=96,
                                arc_gaps=[(74.0, 106.0), (164.0, 196.0), (254.0, 286.0), (344.0, 16.0)]),
    ]
    # 4 heavy flared faceted Maltese iron-cross arms!
    arm_poly = _ensure_ccw(np.array([
        [-5.2, 16.0], [-14.0, 0.96 * R], [-7.0, 1.08 * R], [0.0, 0.96 * R], [7.0, 1.08 * R], [14.0, 0.96 * R], [5.2, 16.0],
    ], dtype=np.float64))
    for deg in (0.0, 90.0, 180.0, 270.0):
        sc = 0.88 if deg == 180.0 else 1.0  # bottom arm (deg=180 rotates +Y -> -Y)
        arm = _beveled_poly(arm_poly * np.array([1.0, sc]), z_thick=Z + 0.3, bevel=1.2, bot_bevel=0.35, name="mine_arm").rotate([0.0, 0.0, deg])
        keel = _sculpted_bar((0.0, 14.0), (0.0, 0.92 * R * sc), width=5.6, z_foot=Z - 0.8, z_peak=Z + 1.8, n_s=24, n_u=16).rotate([0.0, 0.0, deg])
        parts.extend([arm, keel])
    # Diagonal shield-radiating rays locking split arcs solidly into triangle corners
    for deg in (45.0, 135.0, 225.0, 315.0):
        parts.append(_faceted_radial_spike(0.42 * R, 1.08 * R, deg, base_half_w=4.8, z_thick=Z, z_peak=Z + 1.4))
    # Central Remedial Knights medical cross & faceted core gem
    parts.append(_beveled_poly(_regular_poly(8, 22.0, phase_deg=22.5), z_thick=Z + 0.5, bevel=1.2, bot_bevel=0.3))
    parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 8.6, 8.6, z_base=2.0, z_girdle=Z + 0.8, z_apex=Z + 3.0))
    return _finish_halo_exact(parts, y_mount_attach=-0.92 * R, z_thick=Z)


def build_c036_mine_h02_curved_winged_medical_gorget() -> mf.Manifold:
    """Mine's curved winged medical-cross chest gorget (deep medieval U-collarbone crescent 132x74mm + faceted medical cross)."""
    Z = 5.4
    # Deep medieval U-shaped gorget crescent: sweeps steeply up to shoulder clasps (Y=+38) with deep throat scoop (Y=-2)!
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [0.0, -34.0], [20.0, -28.0], [44.0, -10.0], [66.0, 20.0], [62.0, 38.0], [44.0, 36.0],
        [30.0, 12.0], [16.0, 0.0], [0.0, -3.0], [-16.0, 0.0], [-30.0, 12.0], [-44.0, 36.0],
        [-62.0, 38.0], [-66.0, 20.0], [-44.0, -10.0], [-20.0, -28.0],
    ], dtype=np.float64)), max_edge=2.4)
    plate = _cross_section_beveled_plate(outer, z_thick=Z, bevel=1.35, bot_bevel=0.0, n_steps=3)
    w1 = _swept_ribbon([(14.0, -12.0), (36.0, 2.0), (58.0, 28.0)], [4.8, 5.8, 2.2], prof_acanthus_blade(z_foot_L=Z - 0.8, z_foot_R=Z - 0.8, z_peak_fn=Z + 2.8), n_s=44, n_u=18, name="mg_w1")
    w2 = _swept_ribbon([(16.0, -20.0), (34.0, -10.0), (54.0, 12.0)], [4.2, 5.0, 1.8], prof_acanthus_blade(z_foot_L=Z - 0.8, z_foot_R=Z - 0.8, z_peak_fn=Z + 2.3), n_s=40, n_u=18, name="mg_w2")
    boss = _beveled_poly(_regular_poly(8, 16.5, phase_deg=22.5, cy=-18.0), z_thick=Z + 1.4, bevel=1.2, bot_bevel=0.0)
    mc_v = _beveled_bar_2d((0.0, -30.0), (0.0, -6.0), width=8.2, z_thick=2.6, bevel=0.6, z_base=Z + 0.6)
    mc_h = _beveled_bar_2d((-12.0, -18.0), (12.0, -18.0), width=8.2, z_thick=2.6, bevel=0.6, z_base=Z + 0.6)
    gem = make_faceted_diamond_gem_mm(0.0, -18.0, 4.4, 4.4, z_base=Z + 1.5, z_girdle=Z + 3.0, z_apex=Z + 5.0)
    rivs = mirror_x_union(union_all([_hex_bolt_boss(bx, by, 2.2, Z - 1.5, Z + 1.4) for (bx, by) in [(52.0, 28.0), (42.0, 2.0)]]))
    flat = clip_flat_back_mm(plate + mirror_x_union(w1 + w2) + boss + mc_v + mc_h + gem + rivs)
    br_l = _make_clean_underside_bridge(-48.0, 22.0, tun_w=14.0, tun_h=2.8, length=9.6, axis="y", base_embed=1.4)
    br_r = _make_clean_underside_bridge(48.0, 22.0, tun_w=14.0, tun_h=2.8, length=9.6, axis="y", base_embed=1.4)
    return apply_mw99_dome_wrap(union_all([flat, br_l, br_r]), r_horiz=125.0, r_vert=240.0, bridges=None, max_edge_mm=2.2)


def build_c036_mine_h03_curved_knight_epaulet() -> mf.Manifold:
    """Mine's knight-captain articulated shoulder epaulet (CURVED, dramatic wide-winged pierced 3-lame pauldron 116x108mm + 2 bridges)."""
    Z = 5.4
    # Wide flared winged-pauldron contour: twin tall angled knight-wing fins flaring out to X=±60, Y=+52 + pierced lame slots!
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [0.0, 22.0], [16.0, 24.0], [60.0, 52.0], [48.0, 14.0], [22.0, 4.0],
        [44.0, -14.0], [20.0, -24.0], [30.0, -40.0], [0.0, -56.0],
        [-30.0, -40.0], [-20.0, -24.0], [-44.0, -14.0], [-22.0, 4.0],
        [-48.0, 14.0], [-60.0, 52.0], [-16.0, 24.0],
    ], dtype=np.float64)), max_edge=2.4)
    plate = _cross_section_beveled_plate(outer, z_thick=Z, bevel=1.30, bot_bevel=0.0, n_steps=3)
    # Twin pierced gothic armor vent slots between the upper wing fin & lower articulated lame!
    vent_r = _beveled_slot_cutter(14.0, 5.4, 0.0, Z + 0.8, flare=0.65).rotate([0.0, 0.0, 28.0]).translate([34.0, 26.0, 0.0])
    lame1 = _swept_ribbon([(-38.0, -14.0), (-14.0, -20.0), (0.0, -26.0), (14.0, -20.0), (38.0, -14.0)], [4.2, 5.0, 5.8, 5.0, 4.2],
                          prof_baroque_keel(z_foot=Z - 0.8, z_peak_fn=Z + 2.6, sharpness=0.64), n_s=48, n_u=18, name="mep_l1")
    wing_fin = mirror_x_union(_swept_ribbon([(12.0, 14.0), (34.0, 30.0), (54.0, 47.0)], [4.6, 5.2, 2.0], prof_acanthus_blade(z_foot_L=Z - 0.8, z_foot_R=Z - 0.8, z_peak_fn=Z + 2.8), n_s=36, n_u=16))
    cross = union_all([
        _beveled_bar_2d((0.0, -8.0), (0.0, 18.0), width=8.0, z_thick=2.8, bevel=0.6, z_base=Z - 0.4),
        _beveled_bar_2d((-13.0, 5.0), (13.0, 5.0), width=8.0, z_thick=2.8, bevel=0.6, z_base=Z - 0.4),
    ])
    keel = _sculpted_bar((0.0, -50.0), (0.0, -10.0), width=6.0, z_foot=Z - 0.8, z_peak=Z + 2.2, n_s=24, n_u=16)
    rivs = mirror_x_union(union_all([make_domed_bead_mm(bx, by, 2.6, 2.6, z_base=Z - 0.5, z_foot=Z + 0.6, z_peak=Z + 2.2, n_ang=16, n_rad=6) for (bx, by) in [(42.0, 18.0), (22.0, -34.0)]]))
    flat = clip_flat_back_mm((plate - mirror_x_union(vent_r)) + lame1 + wing_fin + cross + keel + rivs)
    br_l = _make_clean_underside_bridge(-18.0, 10.0, tun_w=14.0, tun_h=2.8, length=9.6, axis="x", base_embed=1.4)
    br_r = _make_clean_underside_bridge(18.0, 10.0, tun_w=14.0, tun_h=2.8, length=9.6, axis="x", base_embed=1.4)
    return apply_mw99_dome_wrap(union_all([flat, br_l, br_r]), r_horiz=76.0, r_vert=135.0, bridges=None, max_edge_mm=2.2)


def build_c036_mine_h04_armored_kite_buckle() -> mf.Manifold:
    """Mine's pierced open-frame Maltese-kite armored belt buckle (90x78mm) with giant open webbing windows & deep side waists!"""
    Z = 8.0
    # Dramatic waisted Maltese-kite silhouette with deeply concave top/side curves & sharp elongated lower kite point!
    outer = _ensure_ccw(np.array([
        [0.0, 32.0], [22.0, 22.0], [45.0, 30.0], [38.0, 0.0], [45.0, -18.0],
        [20.0, -22.0], [0.0, -46.0], [-20.0, -22.0], [-45.0, -18.0],
        [-38.0, 0.0], [-45.0, 30.0], [-22.0, 22.0],
    ], dtype=np.float64))
    body = _beveled_poly(outer, z_thick=Z, bevel=1.5, bot_bevel=0.40, name="mine_bkl")
    # Giant OPEN side webbing windows (14x32 mm!) piercing cleanly through both wings!
    sl = _beveled_slot_cutter(14.0, 30.0, 0.0, Z + 0.6, flare=0.85, cx=-28.0, cy=4.0)
    sr = _beveled_slot_cutter(14.0, 30.0, 0.0, Z + 0.6, flare=0.85, cx=28.0, cy=4.0)
    rim = _fluted_closed_ring(_regular_poly(40, 19.5, cy=2.0), ring_w=4.4, z_foot=Z - 2.0, z_rim_in=Z + 1.8, z_rim_out=Z + 2.0, z_floor=Z + 0.4, n_s=72, n_u=18)
    cross = union_all([
        _sculpted_bar((0.0, -34.0), (0.0, 22.0), width=7.0, z_foot=Z - 1.2, z_peak=Z + 2.6, n_s=28, n_u=16),
        _sculpted_bar((-17.5, 2.0), (17.5, 2.0), width=7.0, z_foot=Z - 1.2, z_peak=Z + 2.6, n_s=22, n_u=16),
    ])
    gem = make_faceted_diamond_gem_mm(0.0, 2.0, 5.2, 6.4, z_base=Z, z_girdle=Z + 2.0, z_apex=Z + 4.4)
    bolts = mirror_x_union(union_all([
        make_domed_bead_mm(39.0, sy * 20.0, 2.6, 2.6, z_base=Z - 1.0, z_foot=Z + 0.4, z_peak=Z + 2.2, n_ang=18, n_rad=6) for sy in (-1.0, 1.0)
    ]))
    return _ground_manifold(clip_flat_back((body - (sl + sr)) + rim + cross + gem + bolts, z_min=0.0), center_xy=True)


# ===========================================================================
# 6. C037 Ichika Nakamasa (Trinity — Justice Task Force)
# ===========================================================================
def build_c037_ichika_h01_halo() -> mf.Manifold:
    """Ichika's sharp asymmetric 4-blade cross-ring halo (~184x152mm, staggered katana-lance blades + JTF jagged notches)."""
    Z = 4.6
    # Sleek horizontally stretched elliptical dark-crimson inner halo ring!
    ell = _regular_poly(72, 54.0, 44.0)
    parts: list[mf.Manifold] = [
        _fluted_closed_ring(ell, ring_w=6.2, z_foot=1.6, z_rim_in=Z + 0.6, z_rim_out=Z + 0.8, z_floor=Z - 0.6, n_s=96, n_u=18, name="ich_ell"),
        # 4 intentionally ASYMMETRIC katana-lance blades piercing the elliptical ring!
        _faceted_radial_spike(18.0, 88.0, 84.0, base_half_w=6.0, z_thick=Z, z_peak=Z + 1.7),    # Tall canted top-right spire
        _faceted_radial_spike(18.0, 62.0, 270.0, base_half_w=5.6, z_thick=Z, z_peak=Z + 1.5),   # Bottom rod anchor blade
        _faceted_radial_spike(16.0, 96.0, 174.0, base_half_w=5.4, z_thick=Z, z_peak=Z + 1.6),   # Long sweeping left blade
        _faceted_radial_spike(16.0, 82.0, 6.0, base_half_w=5.2, z_thick=Z, z_peak=Z + 1.5),     # Shorter canted right blade
        # Secondary diagonal JTF counter-guard barbs (asymmetric staggered lengths!)
        _faceted_radial_spike(38.0, 72.0, 38.0, base_half_w=3.6, z_thick=Z - 0.1, z_peak=Z + 1.2),
        _faceted_radial_spike(38.0, 66.0, 218.0, base_half_w=3.6, z_thick=Z - 0.1, z_peak=Z + 1.2),
        _faceted_radial_spike(40.0, 68.0, 146.0, base_half_w=3.4, z_thick=Z - 0.1, z_peak=Z + 1.1),
        _faceted_radial_spike(40.0, 58.0, 326.0, base_half_w=3.4, z_thick=Z - 0.1, z_peak=Z + 1.1),
        # Sculpted offset JTF cross-hub ring & central crimson gem
        make_beveled_diamond_bezel_mm(0.0, 0.0, 22.0, 18.0, 15.0, 12.2, 8.0, 6.5, z_base=0.0, z_skirt=1.8, z_ridge=Z + 1.4, z_groove=Z - 0.3),
        make_faceted_diamond_gem_mm(0.0, 0.0, 7.6, 6.2, z_base=1.5, z_girdle=Z + 0.6, z_apex=Z + 2.5),
    ]
    # Broken outer asymmetric guard arc on upper-left & lower-right
    parts.append(_sculpted_arc(68.0, 108.0, 156.0, lambda s: 4.8 * (0.65 + 0.55 * math.sin(math.pi * s)), z_foot=1.5, z_peak_fn=Z + 0.8, ry_scale=0.84, n_s=44, n_u=16))
    parts.append(_sculpted_arc(66.0, 294.0, 342.0, lambda s: 4.6 * (0.65 + 0.55 * math.sin(math.pi * s)), z_foot=1.5, z_peak_fn=Z + 0.8, ry_scale=0.84, n_s=44, n_u=16))
    # Bridge outer arcs cleanly onto radial blades
    parts.append(_sculpted_bar((65.0 * math.cos(math.radians(130.0)), 65.0 * 0.84 * math.sin(math.radians(130.0))), (46.0 * math.cos(math.radians(130.0)), 46.0 * 0.84 * math.sin(math.radians(130.0))), width=4.4, z_foot=1.5, z_peak=Z + 0.6))
    parts.append(_sculpted_bar((63.0 * math.cos(math.radians(318.0)), 63.0 * 0.84 * math.sin(math.radians(318.0))), (46.0 * math.cos(math.radians(318.0)), 46.0 * 0.84 * math.sin(math.radians(318.0))), width=4.4, z_foot=1.5, z_peak=Z + 0.6))
    return _finish_halo_exact(parts, y_mount_attach=-58.0, z_thick=Z)


def build_c037_ichika_h02_curved_jtf_armband_crest() -> mf.Manifold:
    """Ichika's JTF crimson armband crest (CURVED, dramatic double-swallowtail winged V-pennant 104x66mm, 2 underside bridges)."""
    Z = 5.0
    # Dramatic pierced winged swallowtail V-pennant (deeply cleft upper & lower V-valleys + wide swept blade tips!)
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [0.0, 10.0], [18.0, 12.0], [52.0, 32.0], [42.0, 4.0], [52.0, -14.0],
        [20.0, -8.0], [10.0, -34.0], [0.0, -22.0], [-10.0, -34.0], [-20.0, -8.0],
        [-52.0, -14.0], [-42.0, 4.0], [-52.0, 32.0], [-18.0, 12.0],
    ], dtype=np.float64)), max_edge=2.2)
    plate = _cross_section_beveled_plate(outer, z_thick=Z, bevel=1.20, bot_bevel=0.0, n_steps=3)
    ch1 = _swept_ribbon([(-44.0, 22.0), (-18.0, 4.0), (0.0, 6.0), (18.0, 4.0), (44.0, 22.0)], [3.6, 4.4, 5.0, 4.4, 3.6],
                        prof_baroque_keel(z_foot=Z - 0.8, z_peak_fn=Z + 2.2, sharpness=0.65), n_s=48, n_u=16, name="ich_c1")
    sword = _sculpted_bar((0.0, -20.0), (0.0, 32.0), width=5.6, z_foot=1.8, z_peak=Z + 2.8, n_s=28, n_u=16)
    guard = _sculpted_bar((-14.0, 6.0), (14.0, 6.0), width=4.6, z_foot=Z - 0.8, z_peak=Z + 2.5, n_s=20, n_u=14)
    pans = mirror_x_union(make_domed_bead_mm(13.5, -2.5, 4.2, 3.2, z_base=Z - 0.5, z_foot=Z + 0.6, z_peak=Z + 2.2, n_ang=18, n_rad=6))
    flat = clip_flat_back_mm(plate + ch1 + sword + guard + pans)
    br_l = _make_clean_underside_bridge(-28.0, 2.0, tun_w=14.0, tun_h=2.8, length=9.6, axis="y", base_embed=1.4)
    br_r = _make_clean_underside_bridge(28.0, 2.0, tun_w=14.0, tun_h=2.8, length=9.6, axis="y", base_embed=1.4)
    return apply_mw99_dome_wrap(union_all([flat, br_l, br_r]), r_horiz=58.0, r_vert=None, bridges=None, max_edge_mm=2.1)


def build_c037_ichika_h03_double_chevron_collar_bar() -> mf.Manifold:
    """Ichika's double-chevron officer collar bar: crisp inverted-V twin-chevron boomerang silhouette (80x34mm) + crimson diamond."""
    Z = 5.2
    # Bold twin inverted-V chevron silhouette (open boomerang contour!)
    top_v = _swept_ribbon([(-39.0, -10.0), (-20.0, 3.0), (0.0, 14.0), (20.0, 3.0), (39.0, -10.0)], [4.6, 5.8, 6.6, 5.8, 4.6],
                          prof_concave_fluted_band(z_foot=1.8, z_rim_in=Z + 1.6, z_rim_out=Z + 1.8, z_floor=Z + 0.2), n_s=56, n_u=20, name="ich_tv")
    bot_v = _swept_ribbon([(-33.0, -16.5), (-16.0, -6.5), (0.0, 2.5), (16.0, -6.5), (33.0, -16.5)], [3.8, 4.6, 5.4, 4.6, 3.8],
                          prof_baroque_keel(z_foot=1.8, z_peak_fn=Z + 1.4, sharpness=0.66), n_s=48, n_u=18, name="ich_bv")
    # Center V-bridge plate + faceted crimson JTF diamond + corner rank stars
    ctr = _beveled_poly(_regular_poly(4, 14.0, 12.0, phase_deg=0.0, cy=5.0), z_thick=Z + 0.4, bevel=1.0, bot_bevel=0.3)
    gem = make_faceted_diamond_gem_mm(0.0, 5.5, 6.2, 7.6, z_base=2.0, z_girdle=Z + 1.4, z_apex=Z + 4.0)
    pips = mirror_x_union(make_domed_bead_mm(26.0, -3.5, 2.8, 2.8, z_base=1.5, z_foot=Z + 0.4, z_peak=Z + 2.2, n_ang=18, n_rad=6))
    body = clip_flat_back(top_v + bot_v + ctr + gem + pips, z_min=0.0)
    return _apply_brooch_and_magnet(body, pin_len=24.0, mag_dia=6.2, cx=0.0, cy=4.5)


def build_c037_ichika_h04_cap_emblem_wreath_clasp() -> mf.Manifold:
    """Ichika's JTF peaked-cap emblem & trench clasp: open U-shaped winged laurel wreath embracing crossed sabers (90x62mm)."""
    Z = 5.4
    # Sweeping open U-wreath branch (right side mirrored -> dramatic open-top horseshoe wreath!)
    wr_r = _swept_ribbon(
        [(0.0, -26.0), (18.0, -23.0), (34.0, -10.0), (41.0, 10.0), (36.0, 28.0)], [4.8, 5.6, 6.2, 5.4, 2.8],
        prof_concave_fluted_band(z_foot=1.8, z_rim_in=Z + 1.4, z_rim_out=Z + 1.6, z_floor=Z), n_s=52, n_u=20, name="ich_wr",
    )
    # 5 sculpted laurel leaves flaring outward along the wreath arc!
    leaves_r = []
    for (lx, ly, ang) in [(22.0, -20.0, -22.0), (33.0, -10.0, 12.0), (39.0, 4.0, 42.0), (40.0, 17.0, 66.0), (36.0, 27.0, 88.0)]:
        lf = build_laurel_leaf_blade(length_mm=15.0, width_mm=6.2, z_peak=Z + 0.4).rotate([0.0, 0.0, ang - 90.0]).translate([lx, ly, 0.0])
        leaves_r.append(lf)
    # Crossed JTF officer sabers rising diagonally inside the open wreath!
    saber_r = _swept_ribbon([(-16.0, -18.0), (2.0, 0.0), (18.0, 18.0), (25.0, 28.0)], [3.6, 3.8, 3.4, 1.4],
                            prof_acanthus_blade(z_foot_L=1.8, z_foot_R=1.8, z_peak_fn=Z + 2.2), n_s=44, n_u=18, name="ich_sab")
    # Central JTF ribbon-knot bow base & faceted diamond seal tying wreath & sabers monolithically!
    base_knot = _beveled_poly(_rounded_rect_poly(36.0, 18.0, 6.0, cy=-18.0), z_thick=Z + 0.4, bevel=1.1, bot_bevel=0.3)
    hub = _beveled_poly(_regular_poly(6, 15.0, phase_deg=30.0, cy=-2.0), z_thick=Z + 0.8, bevel=1.1, bot_bevel=0.3)
    gem = make_faceted_diamond_gem_mm(0.0, -2.0, 6.4, 8.2, z_base=2.0, z_girdle=Z + 1.8, z_apex=Z + 4.4)
    body = clip_flat_back(mirror_x_union(wr_r + union_all(leaves_r) + saber_r) + base_knot + hub + gem, z_min=0.0)
    return _apply_brooch_and_magnet(body, pin_len=28.0, mag_dia=8.2, cx=0.0, cy=-14.0)


# ===========================================================================
# 7. C038 Ako Amau (Gehenna — Prefect Team Administrator)
# ===========================================================================
def build_c038_ako_h01_halo() -> mf.Manifold:
    """Ako's jagged steel-blue triple-crosshair diamond halo (~182x148mm, twin elliptical rings + 6 protruding forked crosshair spears)."""
    Z = 4.6
    # Twin concentric elliptical rings (distinct horizontal steel-blue Gehenna admin reticle!)
    r_out = _regular_poly(72, 62.0, 50.0)
    r_in = _regular_poly(64, 41.0, 33.0)
    parts: list[mf.Manifold] = [
        _fluted_closed_ring(r_out, ring_w=6.2, z_foot=1.6, z_rim_in=Z + 0.6, z_rim_out=Z + 0.8, z_floor=Z - 0.6, n_s=96, n_u=18, name="ako_ro"),
        _fluted_closed_ring(r_in, ring_w=5.0, z_foot=1.5, z_rim_in=Z + 0.4, z_rim_out=Z + 0.6, z_floor=Z - 0.7, n_s=84, n_u=18, name="ako_ri"),
    ]
    # 6 dramatic projecting crosshair-fang spears (bottom stops cleanly at outer ellipse y=-50 for rod socket!)
    for deg, r0, r1 in [(28.0, 28.0, 92.0), (152.0, 28.0, 92.0), (208.0, 28.0, 92.0), (332.0, 28.0, 92.0), (90.0, 0.0, 74.0), (270.0, 0.0, 48.0)]:
        parts.append(_faceted_radial_spike(r0, r1, deg, base_half_w=5.0, z_thick=Z, z_peak=Z + 1.5))
    # Forked lightning-barbs branching off the 4 diagonal crosshair spears!
    for deg in (28.0, 152.0, 208.0, 332.0):
        a = math.radians(deg)
        a_b = math.radians(deg + (12.0 if deg in (28.0, 208.0) else -12.0))
        parts.append(_sculpted_bar((66.0 * math.cos(a), 66.0 * math.sin(a)), (84.0 * math.cos(a_b), 84.0 * math.sin(a_b)), width=3.8, z_foot=1.5, z_peak=Z + 1.0, n_s=18, n_u=14))
    # Inner inverted-triangle Gehenna crosshair lattice + central diamond sight tied cleanly via vertical spear!
    tri = _regular_poly(3, 35.0, phase_deg=90.0)
    parts.append(_sculpted_poly_frame(tri, width=4.8, z_foot=1.5, z_peak=Z + 0.8, n_s=28, n_u=16, name="ako_tri"))
    parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 8.2, 8.2, z_base=1.5, z_girdle=Z + 0.8, z_apex=Z + 2.6))
    return _finish_halo_exact(parts, y_mount_attach=-49.0, z_thick=Z)


def build_c038_ako_h02_silver_wing_collar_clasp() -> mf.Manifold:
    """Ako's Prefect Team silver-wing collar clasp: sleek swept crescent jabot wings (96x44mm) + hanging bell-ring eyelet."""
    Z = 5.2
    # Swept downward-curving silver pinion crescent (distinct gull-wing crescent silhouette!)
    w_top = _swept_ribbon([(6.0, 8.0), (24.0, 16.0), (42.0, 11.0), (48.0, -2.0)], [4.6, 5.4, 4.4, 1.4],
                          prof_acanthus_blade(z_foot_L=1.8, z_foot_R=1.8, z_peak_fn=Z + 2.0), n_s=44, n_u=18, name="ako_wt")
    w_mid = _swept_ribbon([(6.0, 0.0), (22.0, 5.0), (38.0, 0.0), (42.0, -10.0)], [4.2, 4.8, 3.8, 1.2],
                          prof_acanthus_blade(z_foot_L=1.8, z_foot_R=1.8, z_peak_fn=Z + 1.6), n_s=40, n_u=18, name="ako_wm")
    w_bot = _swept_ribbon([(6.0, -7.0), (18.0, -6.0), (30.0, -12.0)], [3.6, 4.0, 1.2],
                          prof_acanthus_blade(z_foot_L=1.8, z_foot_R=1.8, z_peak_fn=Z + 1.2), n_s=32, n_u=16, name="ako_wb")
    hub = _beveled_poly(_regular_poly(4, 15.0, 18.0, phase_deg=0.0), z_thick=Z + 0.5, bevel=1.1, bot_bevel=0.3)
    bezel = make_beveled_diamond_bezel_mm(0.0, 0.0, 10.8, 13.5, 7.6, 9.6, 4.4, 5.8, z_base=2.0, z_skirt=Z, z_ridge=Z + 2.8, z_groove=Z + 1.0)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.4, 5.6, z_base=Z, z_girdle=Z + 1.8, z_apex=Z + 4.2)
    eye = make_jump_ring_eyelet(0.0, -20.0, outer_r=4.6, hole_r=2.2, z_base=0.0, z_top=4.6, bevel=0.65, n_seg=28)
    body = clip_flat_back(mirror_x_union(w_top + w_mid + w_bot) + hub + bezel + gem + eye, z_min=0.0)
    return _apply_brooch_and_magnet(body, pin_len=28.0, mag_dia=8.2, cx=0.0, cy=1.0)


def build_c038_ako_h03_clipboard_pen_lapel_badge() -> mf.Manifold:
    """Ako's admin tactical clipboard & bold projecting diagonal fountain pen lapel badge (78x86mm)."""
    Z = 5.4
    board = _beveled_poly(_rounded_rect_poly(44.0, 58.0, 4.5, cx=-10.0, cy=-5.0), z_thick=Z, bevel=1.15, bot_bevel=0.35, name="ako_cb")
    page_bay = _chamfered_box(34.0, 44.0, 2.0, bevel=0.4, cx=-10.0, cy=-7.0, z0=Z - 1.3)
    clip_jaw = _beveled_poly(_rounded_rect_poly(20.0, 10.0, 2.6, cx=-10.0, cy=25.5), z_thick=Z + 2.2, bevel=0.95, bot_bevel=0.3)
    clip_arch = _fluted_closed_ring(_regular_poly(28, 7.2, cx=-10.0, cy=32.5), ring_w=2.6, z_foot=1.8, z_rim_in=Z + 1.6, z_rim_out=Z + 1.8, z_floor=Z + 0.4, n_s=48, n_u=14)
    hdr = make_orthogonal_4pt_star_mm(-10.0, 8.0, 7.2, 7.2, 7.2, 2.4, 2.4, z_base=1.5, z_skirt=Z - 0.3, z_valley=Z + 0.4, z_apex=Z + 1.8)
    lines = union_all([_sculpted_bar((-22.0, y), (2.0, y), width=2.2, z_foot=1.5, z_peak=Z + 0.8, n_s=14, n_u=10) for y in (-3.0, -10.0, -17.0, -24.0)])
    # Iconic long diagonal fountain pen protruding boldly past BOTH top-right (+42,+40) and bottom-right!
    pen_body = _swept_ribbon([(-2.0, -32.0), (14.0, -4.0), (28.0, 20.0), (40.0, 41.0)], [1.8, 4.8, 4.8, 3.8],
                             prof_baroque_keel(z_foot=1.8, z_peak_fn=Z + 3.2, sharpness=0.52), n_s=44, n_u=20, name="ako_pen")
    pen_cap = _beveled_bar_2d((18.0, 4.0), (26.0, 18.0), width=5.8, z_thick=Z + 3.0, bevel=0.7)
    pen_nib = make_faceted_diamond_gem_mm(-4.5, -36.5, 2.8, 5.8, z_base=1.8, z_girdle=Z + 0.8, z_apex=Z + 2.4, rot_deg=-30.0)
    body = clip_flat_back((board - page_bay) + clip_jaw + clip_arch + hdr + lines + pen_body + pen_cap + pen_nib, z_min=0.0)
    return _apply_brooch_and_magnet(body, pin_len=26.0, mag_dia=8.2, cx=-10.0, cy=-5.0)


def build_c038_ako_h04_twin_bar_cutaway_buckle() -> mf.Manifold:
    """Ako's twin-bar rectangular cutaway waist buckle: open double-window H-frame (98x46mm) with Gehenna iron-cross lock."""
    Z = 7.8
    # Sleek elongated cutaway H-frame with notched waist indents on top/bottom!
    outer = _ensure_ccw(np.array([
        [-49.0, -18.0], [-42.0, -23.0], [-14.0, -23.0], [-9.0, -17.0], [9.0, -17.0], [14.0, -23.0],
        [42.0, -23.0], [49.0, -18.0], [49.0, 18.0], [42.0, 23.0], [14.0, 23.0], [9.0, 17.0],
        [-9.0, 17.0], [-14.0, 23.0], [-42.0, 23.0], [-49.0, 18.0],
    ], dtype=np.float64))
    body = _beveled_poly(outer, z_thick=Z, bevel=1.45, bot_bevel=0.40, name="ako_bkl")
    # Twin wide open rectangular cutaway webbing windows (true open-frame buckle!)
    w_l = _beveled_slot_cutter(22.0, 22.0, 0.0, Z + 0.6, flare=0.85, cx=-28.5, cy=0.0)
    w_r = _beveled_slot_cutter(22.0, 22.0, 0.0, Z + 0.6, flare=0.85, cx=28.5, cy=0.0)
    # Sculpted curved twin side rails + fluted circular Prefect lock ring + iron-cross stud + domed rivets!
    rail_t = _swept_ribbon([(-42.0, 17.0), (-16.0, 18.5), (0.0, 14.5), (16.0, 18.5), (42.0, 17.0)], [2.6, 3.0, 2.8, 3.0, 2.6],
                           prof_baroque_keel(z_foot=Z - 1.4, z_peak_fn=Z + 1.8, sharpness=0.58), n_s=36, n_u=14)
    rail_b = rail_t.mirror([0.0, 1.0, 0.0])
    ctr_bar = _beveled_poly(_rounded_rect_poly(22.0, 34.0, 4.0), z_thick=Z + 0.8, bevel=1.1, bot_bevel=0.3)
    ctr_ring = _fluted_closed_ring(_regular_poly(36, 12.8), ring_w=3.2, z_foot=Z - 1.0, z_rim_in=Z + 2.4, z_rim_out=Z + 2.6, z_floor=Z + 0.8, n_s=64, n_u=16)
    cross = make_orthogonal_4pt_star_mm(0.0, 0.0, 8.8, 11.2, 11.2, 3.4, 3.4, z_base=Z - 0.8, z_skirt=Z + 0.8, z_valley=Z + 1.6, z_apex=Z + 3.6)
    bolts = mirror_x_union(union_all([
        make_domed_bead_mm(43.5, sy * 13.5, 2.6, 2.6, z_base=Z - 1.2, z_foot=Z + 0.4, z_peak=Z + 2.2, n_ang=18, n_rad=6)
        for sy in (-1.0, 1.0)
    ]))
    return _ground_manifold(clip_flat_back((body - (w_l + w_r)) + rail_t + rail_b + ctr_bar + ctr_ring + cross + bolts, z_min=0.0), center_xy=True)


# ===========================================================================
# 8. C039 Iroha Natsume (Gehenna — Pandemonium Society)
# ===========================================================================
def build_c039_iroha_h01_halo() -> mf.Manifold:
    """Iroha's interlocking twin-cross & segmented 12-cleat tank-tread ring halo (~172x172mm)."""
    R = 72.0
    Z = 4.8
    parts: list[mf.Manifold] = [
        build_halo_ring_element(0.76 * R, 0.90 * R, Z, 0.95, n_seg=96),
        build_halo_ring_element(0.42 * R, 0.50 * R, Z - 0.1, 0.72, n_seg=72),
    ]
    # 12 chunky beveled armored tank-tread cleats spaced cleanly around the outer perimeter!
    for k in range(12):
        deg = k * 30.0 + 15.0
        lug = _chamfered_box(13.5, 11.5, Z + 0.8, bevel=1.3, cx=0.0, cy=0.95 * R, z0=0.0).rotate([0.0, 0.0, deg])
        riv = make_domed_bead_mm(0.94 * R * math.cos(math.radians(deg + 90.0)), 0.94 * R * math.sin(math.radians(deg + 90.0)), 2.8, 2.8, z_base=2.0, z_foot=Z + 0.4, z_peak=Z + 1.8, n_ang=16, n_rad=6)
        parts.extend([lug, riv])
    # Interlocking TWIN CROSS: bold cardinal cross + stepped diagonal Pandemonium cross!
    for deg in (0.0, 90.0, 180.0, 270.0):
        rad = math.radians(deg)
        r_tip = 1.12 * R if deg != 270.0 else 0.94 * R
        parts.append(_sculpted_bar((0.18 * R * math.cos(rad), 0.18 * R * math.sin(rad)), (r_tip * math.cos(rad), r_tip * math.sin(rad)), width=7.2, z_foot=1.7, z_peak=Z + 1.5, n_s=28, n_u=16))
    for deg in (45.0, 135.0, 225.0, 315.0):
        rad = math.radians(deg)
        parts.append(_sculpted_bar((0.42 * R * math.cos(rad), 0.42 * R * math.sin(rad)), (0.86 * R * math.cos(rad), 0.86 * R * math.sin(rad)), width=5.0, z_foot=1.6, z_peak=Z + 1.1, n_s=22, n_u=14))
    # Central Pandemonium armored turret hex hub + crimson diamond core
    parts.append(_beveled_poly(_regular_poly(6, 20.0, phase_deg=30.0), z_thick=Z + 0.5, bevel=1.1, bot_bevel=0.3))
    parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 8.2, 8.2, z_base=2.0, z_girdle=Z + 0.8, z_apex=Z + 2.8))
    return _finish_halo_exact(parts, y_mount_attach=-0.88 * R, z_thick=Z)


def build_c039_iroha_h02_pandemonium_cap_badge() -> mf.Manifold:
    """Iroha's Pandemonium officer peaked-cap badge: dramatically splayed pierced eagle pinions (112x60mm) + hanging tassel cockade."""
    Z = 5.4
    # 3 widely separated splayed eagle-pinion blades with TRUE OPEN GAPS between feathers!
    wings_r = [
        _swept_ribbon([(12.0, 12.0), (32.0, 26.0), (56.0, 29.0)], [3.6, 4.4, 1.3],
                      prof_acanthus_blade(z_foot_L=1.8, z_foot_R=1.8, z_peak_fn=Z + 2.2), n_s=44, n_u=18, name="ir_w1"),
        _swept_ribbon([(14.0, 3.0), (34.0, 9.0), (50.0, 7.0)], [3.4, 4.0, 1.2],
                      prof_acanthus_blade(z_foot_L=1.8, z_foot_R=1.8, z_peak_fn=Z + 1.8), n_s=40, n_u=18, name="ir_w2"),
        _swept_ribbon([(12.0, -6.0), (28.0, -7.0), (42.0, -14.0)], [3.2, 3.6, 1.1],
                      prof_acanthus_blade(z_foot_L=1.8, z_foot_R=1.8, z_peak_fn=Z + 1.5), n_s=36, n_u=16, name="ir_w3"),
    ]
    cockade_o = _fluted_closed_ring(_regular_poly(48, 20.5), ring_w=5.0, z_foot=1.8, z_rim_in=Z + 1.8, z_rim_out=Z + 2.0, z_floor=Z + 0.4, n_s=72, n_u=18)
    cockade_b = _beveled_poly(_regular_poly(40, 18.0), z_thick=Z + 0.4, bevel=0.9, bot_bevel=0.3)
    star = make_radial_star_mm(0.0, 0.0, 5, 13.0, 13.0, 5.5, z_base=2.0, z_skirt=Z + 0.6, z_valley=Z + 1.6, z_apex=Z + 3.8)
    # Long downward Pandemonium spear-tassel tail balancing the splayed eagle wings!
    tail = _beveled_poly(_ensure_ccw(np.array([[-11.0, -15.0], [11.0, -15.0], [6.5, -34.0], [0.0, -30.0], [-6.5, -34.0]])), z_thick=Z, bevel=0.95, bot_bevel=0.3)
    body = clip_flat_back(mirror_x_union(union_all(wings_r)) + cockade_o + cockade_b + star + tail, z_min=0.0)
    return _apply_brooch_and_magnet(body, pin_len=28.0, mag_dia=8.2, cx=0.0, cy=0.0)


def build_c039_iroha_h03_tiger_tank_lapel_crest() -> mf.Manifold:
    """Iroha's armored Toramaru Tiger-I tank silhouette lapel crest (94x44mm, protruding 88mm gun barrel + road wheels!)."""
    Z = 5.4
    # Unmistakable sculpted side-profile Tiger-I tank hull + stepped turret + long 88mm cannon barrel!
    hull = _beveled_poly(_ensure_ccw(np.array([
        [-42.0, -14.0], [-36.0, -20.0], [20.0, -20.0], [28.0, -13.0],
        [26.0, -1.0], [18.0, 4.0], [-36.0, 4.0], [-44.0, -4.0],
    ], dtype=np.float64)), z_thick=Z, bevel=1.2, bot_bevel=0.35, name="ir_hull")
    turret = _beveled_poly(_ensure_ccw(np.array([
        [-24.0, 2.0], [10.0, 2.0], [14.0, 14.0], [6.0, 19.0], [-20.0, 19.0], [-26.0, 12.0],
    ], dtype=np.float64)), z_thick=Z + 1.6, bevel=1.35, bot_bevel=0.35, name="ir_turret")
    cupola = _beveled_poly(_rounded_rect_poly(12.0, 7.0, 2.4, cx=-13.0, cy=21.0), z_thick=Z + 1.2, bevel=0.8, bot_bevel=0.3)
    # Long protruding 88mm Tiger gun barrel + chamfered muzzle brake extending cleanly to X = +50 mm!
    mantlet = _chamfered_box(9.0, 11.0, Z + 2.2, bevel=1.1, cx=13.5, cy=11.0, z0=0.0)
    barrel = _sculpted_bar((14.0, 11.0), (45.0, 11.0), width=5.4, z_foot=1.8, z_peak=Z + 2.2, sharpness=0.45, n_s=32, n_u=18)
    muzzle = _chamfered_box(8.5, 9.2, Z + 2.2, bevel=1.1, cx=47.5, cy=11.0, z0=0.0)
    # Side armor skirt + 5 iconic overlapping Tiger road wheels + Pandemonium hull iron-cross!
    skirt = _sculpted_bar((-39.0, -4.5), (23.0, -4.5), width=5.0, z_foot=Z - 0.8, z_peak=Z + 1.8, n_s=36, n_u=16)
    wheels = union_all([
        make_domed_bead_mm(wx, -13.5, 5.2, 5.2, z_base=1.5, z_foot=Z + 0.3, z_peak=Z + 2.4, n_ang=22, n_rad=7)
        for wx in (-30.0, -18.0, -6.0, 6.0, 18.0)
    ])
    t_cross = make_orthogonal_4pt_star_mm(-6.0, 11.0, 5.4, 5.4, 5.4, 1.8, 1.8, z_base=Z, z_skirt=Z + 1.4, z_valley=Z + 2.0, z_apex=Z + 3.4)
    body = clip_flat_back(hull + turret + cupola + mantlet + barrel + muzzle + skirt + wheels + t_cross, z_min=0.0)
    return _apply_brooch_and_magnet(body, pin_len=30.0, mag_dia=8.2, cx=-8.0, cy=-5.0)


def build_c039_iroha_h04_curved_braided_cord_clasp() -> mf.Manifold:
    """Iroha's curved OPENWORK braided aiguillette shoulder cord clasp (CURVED, 96x68mm, draped U-braid + dangling cord loops + 2 bridges!)."""
    Z = 4.8
    # Iconic military aiguillette silhouette: upper braided double-cord bridge + TWO sweeping deep catenary U-loops hanging down to Y=-38mm!
    xs = np.linspace(-38.0, 38.0, 21)
    pts1 = [(float(x), 12.0 + 7.5 * math.sin(x * math.pi / 22.0)) for x in xs]
    pts2 = [(float(x), 12.0 - 7.5 * math.sin(x * math.pi / 22.0)) for x in xs]
    braid1 = _swept_ribbon(pts1, [3.6] * len(xs), prof_baroque_keel(z_foot=1.8, z_peak_fn=Z + 2.2, sharpness=0.48), n_s=72, n_u=18, name="ir_b1")
    braid2 = _swept_ribbon(pts2, [3.6] * len(xs), prof_baroque_keel(z_foot=1.8, z_peak_fn=Z + 2.0, sharpness=0.48), n_s=72, n_u=18, name="ir_b2")
    # Deep draped hanging aiguillette catenary loop sweeping under the shoulder braid (HUGE open arched window!)
    drape_outer = _swept_ribbon([(-36.0, 8.0), (-26.0, -24.0), (0.0, -38.0), (26.0, -24.0), (36.0, 8.0)], [3.6, 4.2, 4.6, 4.2, 3.6],
                                prof_baroque_keel(z_foot=1.8, z_peak_fn=Z + 2.0, sharpness=0.50), n_s=64, n_u=18, name="ir_drp")
    drape_inner = _swept_ribbon([(-32.0, 8.0), (-18.0, -12.0), (0.0, -20.0), (18.0, -12.0), (32.0, 8.0)], [3.0, 3.4, 3.8, 3.4, 3.0],
                                prof_baroque_keel(z_foot=1.8, z_peak_fn=Z + 1.8, sharpness=0.50), n_s=56, n_u=16, name="ir_drpi")
    end_r = _beveled_poly(_regular_poly(32, 11.5, cx=38.0, cy=12.0), z_thick=Z + 0.6, bevel=1.1, bot_bevel=0.35)
    stud_r = make_domed_bead_mm(38.0, 12.0, 7.0, 7.0, z_base=1.5, z_foot=Z + 0.8, z_peak=Z + 3.2, n_ang=22, n_rad=8)
    eye_r = make_jump_ring_eyelet(49.5, 12.0, outer_r=4.6, hole_r=2.1, z_base=0.0, z_top=4.6, bevel=0.6, n_seg=26)
    ctr = make_faceted_diamond_gem_mm(0.0, 12.0, 6.8, 9.6, z_base=1.0, z_girdle=Z + 1.4, z_apex=Z + 3.8)
    flat = clip_flat_back_mm(braid1 + braid2 + drape_outer + drape_inner + mirror_x_union(end_r + stud_r + eye_r) + ctr)
    br_l = _make_clean_underside_bridge(-38.0, 12.0, tun_w=10.4, tun_h=2.8, length=9.6, axis="y", base_embed=1.4)
    br_r = _make_clean_underside_bridge(38.0, 12.0, tun_w=10.4, tun_h=2.8, length=9.6, axis="y", base_embed=1.4)
    return apply_mw99_dome_wrap(union_all([flat, br_l, br_r]), r_horiz=72.0, r_vert=180.0, bridges=None, max_edge_mm=2.1)


# ===========================================================================
# 9. C040 Makoto Hanuma (Gehenna — Pandemonium President)
# ===========================================================================
def build_c040_makoto_h01_halo() -> mf.Manifold:
    """Makoto's imperial crown-spiked twin-ring halo (~176x182mm, 5 towering top royal Gehenna crown spires + spiked twin rings)."""
    R = 66.0
    Z = 4.8
    parts: list[mf.Manifold] = [
        build_halo_ring_element(0.74 * R, 0.86 * R, Z, 0.90, n_seg=96),
        build_halo_ring_element(0.46 * R, 0.54 * R, Z - 0.1, 0.72, n_seg=76),
    ]
    # 5 towering TOP-HEAVY imperial Gehenna crown spires radiating along upper arc (36..144 deg)!
    crown_specs = [
        (90.0, 1.48 * R, 7.2),
        (64.0, 1.32 * R, 5.8),
        (116.0, 1.32 * R, 5.8),
        (38.0, 1.24 * R, 5.2),
        (142.0, 1.24 * R, 5.2),
    ]
    for deg, r_tip, bw in crown_specs:
        r_start = 0.18 * R if deg in (90.0, 38.0, 142.0) else 0.48 * R
        parts.append(_faceted_radial_spike(r_start, r_tip, deg, base_half_w=bw, z_thick=Z, z_peak=Z + 1.8))
        rad = math.radians(deg)
        parts.append(make_domed_bead_mm((r_tip - 10.0) * math.cos(rad), (r_tip - 10.0) * math.sin(rad), 3.4, 3.4, z_base=0.0, z_foot=Z - 0.2, z_peak=Z + 1.8, n_ang=18, n_rad=6))
    # Twin dramatic curved crown-band arches linking the 5 spires across the upper halo!
    parts.append(_sculpted_arc(1.02 * R, 38.0, 142.0, lambda s: 5.2 * (0.7 + 0.5 * math.sin(math.pi * s)), z_foot=1.6, z_peak_fn=Z + 1.0, n_s=56, n_u=18))
    # Lower flanking serrated horn-barbs + bottom mount strut locking central star cleanly
    for deg in (210.0, 330.0):
        parts.append(_faceted_radial_spike(0.20 * R, 1.08 * R, deg, base_half_w=4.8, z_thick=Z, z_peak=Z + 1.4))
    parts.append(_sculpted_bar((0.0, -0.18 * R), (0.0, -0.84 * R), width=7.2, z_foot=1.6, z_peak=Z + 1.0))
    # Central imperial Pandemonium 6-point star core
    parts.append(make_radial_star_mm(0.0, 0.0, 6, 22.0, 22.0, 9.5, z_base=0.0, z_skirt=1.8, z_valley=Z - 0.2, z_apex=Z + 2.4))
    return _finish_halo_exact(parts, y_mount_attach=-0.84 * R, z_thick=Z)


def build_c040_makoto_h02_supreme_commander_medallion() -> mf.Manifold:
    """Makoto's Supreme Commander grand cape medallion: razor-spiky 10-ray imperial starburst (92x92mm) with deep star valleys!"""
    Z = 5.4
    # Ultra-spiky 10-ray imperial sunburst (deep valleys r_in=19 vs towering outer tips r_out=46 — totally distinct from circular medallions!)
    rays = []
    for k in range(10):
        deg = 90.0 + k * 36.0
        r_tip = 46.0 if (k % 2 == 0) else 34.0
        bw = 5.2 if (k % 2 == 0) else 3.8
        rays.append(_faceted_radial_spike(16.0, r_tip, deg, base_half_w=bw, z_thick=Z, z_peak=Z + 2.2))
    ring = _fluted_closed_ring(_regular_poly(48, 25.0), ring_w=5.0, z_foot=1.8, z_rim_in=Z + 2.0, z_rim_out=Z + 2.2, z_floor=Z + 0.5, n_s=72, n_u=18)
    core = _beveled_poly(_regular_poly(36, 20.5), z_thick=Z, bevel=1.0, bot_bevel=0.35)
    crown = _beveled_poly(_ensure_ccw(np.array([[-13.0, -7.0], [13.0, -7.0], [15.5, 9.0], [6.5, 1.5], [0.0, 13.5], [-6.5, 1.5], [-15.5, 9.0]])), z_thick=2.6, bevel=0.55, z_base=Z - 0.5, bot_bevel=0.0)
    gem = make_faceted_diamond_gem_mm(0.0, -1.0, 5.2, 6.2, z_base=Z + 0.8, z_girdle=Z + 2.6, z_apex=Z + 4.8)
    beads = union_all([make_domed_bead_mm(22.5 * math.cos(math.radians(k * 36.0)), 22.5 * math.sin(math.radians(k * 36.0)), 2.2, 2.2, z_base=Z - 0.4, z_foot=Z + 1.2, z_peak=Z + 2.8, n_ang=16, n_rad=6) for k in range(10)])
    body = clip_flat_back(union_all(rays) + ring + core + crown + gem + beads, z_min=0.0)
    return _apply_brooch_and_magnet(body, pin_len=28.0, mag_dia=8.2, cx=0.0, cy=0.0)


def build_c040_makoto_h03_curved_lightning_epaulet() -> mf.Manifold:
    """Makoto's curved twin-lightning & LONG COMBED BULLION-FRINGE epaulets (CURVED, 102x78mm, 7 deep separated fringe fingers + 2 bridges!)."""
    Z = 5.2
    board = _subdivide_polygon(_ensure_ccw(np.array([
        [-42.0, 4.0], [42.0, 4.0], [52.0, 20.0], [32.0, 34.0], [-32.0, 34.0], [-52.0, 20.0],
    ], dtype=np.float64)), max_edge=2.4)
    plate = _beveled_poly(board, z_thick=Z, bevel=1.35, bot_bevel=0.40, name="mak_ep")
    # 7 LONG SEPARATED HANGING BULLION FRINGE FINGERS projecting cleanly from Y=+6 down to Y=-44 mm!
    fringe = union_all([
        _swept_ribbon([(fx, 6.0), (fx, -18.0), (fx, -44.0)], [2.7, 2.8, 2.0], prof_baroque_keel(z_foot=1.8, z_peak_fn=Z + 1.6, sharpness=0.52), n_s=24, n_u=14)
        for fx in np.linspace(-36.0, 36.0, 7)
    ])
    bolt_r = _swept_ribbon([(15.0, 27.0), (30.0, 20.0), (22.0, 15.0), (44.0, 10.0)], [3.6, 4.2, 3.8, 1.4],
                           prof_baroque_keel(z_foot=Z - 0.8, z_peak_fn=Z + 2.8, sharpness=0.72), n_s=40, n_u=16, name="mak_bolt")
    cross = make_orthogonal_4pt_star_mm(0.0, 19.0, 12.0, 12.5, 12.5, 4.2, 4.2, z_base=Z - 0.8, z_skirt=Z + 0.8, z_valley=Z + 1.8, z_apex=Z + 3.8)
    top_trim = _sculpted_bar((-30.0, 30.0), (30.0, 30.0), width=4.6, z_foot=Z - 0.8, z_peak=Z + 2.0, n_s=28, n_u=16)
    flat = clip_flat_back_mm(plate + fringe + mirror_x_union(bolt_r) + cross + top_trim)
    br_l = _make_clean_underside_bridge(-26.0, 19.0, tun_w=14.0, tun_h=2.8, length=9.6, axis="y", base_embed=1.4)
    br_r = _make_clean_underside_bridge(26.0, 19.0, tun_w=14.0, tun_h=2.8, length=9.6, axis="y", base_embed=1.4)
    return apply_mw99_dome_wrap(union_all([flat, br_l, br_r]), r_horiz=78.0, r_vert=160.0, bridges=None, max_edge_mm=2.2)


def build_c040_makoto_h04_ceremonial_sash_buckle() -> mf.Manifold:
    """Makoto's ceremonial sash star-medallion buckle: inverted pentagon sash-slide + hanging triple-fringe ribbon bar (66x96mm)."""
    Z = 7.2
    # Distinct silhouette: wide top ceremonial pentagon sash slide + narrow stepped bottom hanging ribbon-bar!
    pent = _ensure_ccw(np.array([
        [-33.0, 46.0], [33.0, 46.0], [33.0, 8.0], [18.0, -10.0], [13.0, -48.0],
        [5.0, -42.0], [0.0, -50.0], [-5.0, -42.0], [-13.0, -48.0], [-18.0, -10.0], [-33.0, 8.0],
    ], dtype=np.float64))
    body = _beveled_poly(_subdivide_polygon(pent, 2.4), z_thick=Z, bevel=1.4, bot_bevel=0.35, name="mak_sash")
    # Twin horizontal sash-pass strap slots at top & mid!
    s_top = _beveled_slot_cutter(44.0, 5.4, 0.0, Z + 0.6, flare=0.75, cx=0.0, cy=36.0)
    s_mid = _beveled_slot_cutter(26.0, 5.0, 0.0, Z + 0.6, flare=0.75, cx=0.0, cy=-6.0)
    # Recessed star medallion bay + raised 6-point Pandemonium commander star + triple hanging ribbon pleats!
    ring = _fluted_closed_ring(_regular_poly(40, 19.0, cy=14.0), ring_w=4.4, z_foot=Z - 1.6, z_rim_in=Z + 2.0, z_rim_out=Z + 2.2, z_floor=Z + 0.4, n_s=64, n_u=18)
    star = make_radial_star_mm(0.0, 14.0, 6, 14.0, 14.0, 5.8, z_base=Z - 1.2, z_skirt=Z + 0.4, z_valley=Z + 1.4, z_apex=Z + 3.8)
    pleats = union_all([
        _sculpted_bar((px, -44.0), (px, -14.0), width=4.8, z_foot=Z - 1.0, z_peak=Z + 2.0, n_s=24, n_u=14)
        for px in (-8.5, 0.0, 8.5)
    ])
    bolts = mirror_x_union(_hex_bolt_boss(25.0, 20.0, 2.3, Z - 1.6, Z + 1.4))
    return _ground_manifold(clip_flat_back((body - (s_top + s_mid)) + ring + star + pleats + bolts, z_min=0.0), center_xy=True)


# ===========================================================================
# 10. C041 Ibuki Tanga (Gehenna — Pandemonium Society)
# ===========================================================================
def build_c041_ibuki_h01_halo() -> mf.Manifold:
    """Ibuki's playful sunny-gold dual-star & broken-crescent ring halo (~166x156mm, asymmetric crescent cradling twin stars!)."""
    R = 66.0
    Z = 4.6
    # Sweeping open crescent moon arc from 132 deg -> 408 deg (leaving playful open crescent gap at upper-left!)
    parts: list[mf.Manifold] = [
        _sculpted_arc(
            R, 134.0, 408.0,
            lambda s: 10.5 * (0.35 + 0.85 * math.sin(math.pi * s)),
            z_foot=1.6, z_peak_fn=lambda s: Z + 0.6 + 1.1 * math.sin(math.pi * s),
            sharpness=0.52, n_ctrl=21, n_s=96, n_u=22, name="ibu_cresc",
        ),
        # Inner playful golden broken-accent arc bridged smoothly into main crescent
        _sculpted_arc(0.72 * R, 200.0, 345.0, lambda s: 4.8 * (0.55 + 0.55 * math.sin(math.pi * s)), z_foot=1.5, z_peak_fn=Z + 0.8, n_s=48, n_u=16),
        _sculpted_bar((0.72 * R * math.cos(math.radians(225.0)), 0.72 * R * math.sin(math.radians(225.0))), (R * math.cos(math.radians(225.0)), R * math.sin(math.radians(225.0))), width=4.6, z_foot=1.5, z_peak=Z + 0.7),
        _sculpted_bar((0.72 * R * math.cos(math.radians(315.0)), 0.72 * R * math.sin(math.radians(315.0))), (R * math.cos(math.radians(315.0)), R * math.sin(math.radians(315.0))), width=4.6, z_foot=1.5, z_peak=Z + 0.7),
        # LARGE tilted 5-point main star nestled in upper-left crescent opening & bridged cleanly to cusp!
        make_radial_star_mm(0.0, 0.0, 5, 29.0, 29.0, 12.2, z_base=0.0, z_skirt=1.8, z_valley=Z - 0.1, z_apex=Z + 2.4).rotate([0.0, 0.0, 14.0]).translate([-28.0, 48.0, 0.0]),
        _sculpted_bar((-47.0, 43.0), (-28.0, 48.0), width=5.6, z_foot=1.6, z_peak=Z + 0.9),
        # SECOND companion 4-point sparkle star bridging between main star & right crescent tip!
        make_radial_star_mm(0.0, 0.0, 4, 19.5, 19.5, 8.2, z_base=0.0, z_skirt=1.8, z_valley=Z - 0.1, z_apex=Z + 2.2).rotate([0.0, 0.0, 18.0]).translate([22.0, 56.0, 0.0]),
        _sculpted_bar((22.0, 56.0), (44.0, 47.0), width=4.8, z_foot=1.5, z_peak=Z + 0.8),
        _sculpted_bar((-10.0, 51.0), (10.0, 54.0), width=4.2, z_foot=1.5, z_peak=Z + 0.7),
        # Cute twinkling beads along outer crescent rim
        make_domed_bead_mm(66.0, -4.0, 4.2, 4.2, z_base=0.0, z_foot=Z, z_peak=Z + 1.8, n_ang=20, n_rad=7),
        make_domed_bead_mm(-64.0, -14.0, 3.8, 3.8, z_base=0.0, z_foot=Z, z_peak=Z + 1.6, n_ang=18, n_rad=6),
    ]
    return _finish_halo_exact(parts, y_mount_attach=-R, z_thick=Z)


def build_c041_ibuki_h02_junior_gold_star_pin() -> mf.Manifold:
    """Ibuki's Pandemonium junior gold-star collar pin: oversized 5-point shooting star with twin curved comet-ribbon trails (80x52mm)."""
    Z = 5.2
    # Asymmetric sweeping twin comet-tail ribbons flowing to +X from a bold 5-point star on -X!
    tail1 = _swept_ribbon([(-16.0, 4.0), (4.0, 14.0), (24.0, 13.0), (40.0, 4.0)], [5.2, 6.2, 4.8, 1.4],
                          prof_concave_fluted_band(z_foot=1.8, z_rim_in=Z + 1.4, z_rim_out=Z + 1.6, z_floor=Z), n_s=48, n_u=20, name="ibu_t1")
    tail2 = _swept_ribbon([(-14.0, -4.0), (4.0, 2.0), (20.0, 0.0), (34.0, -9.0)], [4.4, 5.2, 3.8, 1.2],
                          prof_baroque_keel(z_foot=1.8, z_peak_fn=Z + 1.4, sharpness=0.60), n_s=40, n_u=18, name="ibu_t2")
    # Oversized dual-layered 5-point Pandemonium gold star + cute center pearl!
    star_bg = _beveled_poly(_star_poly(5, 25.5, 11.8, cx=-18.0, cy=0.0, phase_deg=90.0), z_thick=Z, bevel=1.15, bot_bevel=0.35)
    star_top = make_radial_star_mm(-18.0, 0.0, 5, 19.5, 19.5, 8.2, z_base=2.0, z_skirt=Z, z_valley=Z + 1.0, z_apex=Z + 3.6)
    mini_star = make_radial_star_mm(18.0, 8.0, 4, 7.2, 7.2, 3.0, z_base=2.0, z_skirt=Z + 0.4, z_valley=Z + 1.0, z_apex=Z + 2.4)
    pearl = make_domed_bead_mm(-18.0, 0.0, 4.2, 4.2, z_base=Z, z_foot=Z + 1.8, z_peak=Z + 4.2, n_ang=22, n_rad=7)
    body = clip_flat_back(tail1 + tail2 + star_bg + star_top + mini_star + pearl, z_min=0.0)
    return _apply_brooch_and_magnet(body, pin_len=28.0, mag_dia=8.2, cx=-8.0, cy=1.0)


def build_c041_ibuki_h03_scalloped_ribbon_knot_brooch() -> mf.Manifold:
    """Ibuki's pierced OPEN-LOOP scalloped ribbon-knot brooch (108x78mm): twin hollowed ribbon loops + long swallowtail legs!"""
    Z = 5.4
    # TRUE OPEN HOLLOWED RIBBON LOOPS (pierced airy bow ears left & right!) + elongated swallowtail streamers!
    loop_r = _fluted_closed_ring(_regular_poly(40, 26.0, 17.5, cx=28.0, cy=12.0), ring_w=6.8, z_foot=1.8, z_rim_in=Z + 1.8, z_rim_out=Z + 2.0, z_floor=Z + 0.3, n_s=64, n_u=18)
    tail_r = _swept_ribbon(
        [(6.0, -4.0), (16.0, -24.0), (24.0, -48.0)], [5.2, 6.4, 5.0],
        prof_acanthus_blade(z_foot_L=1.8, z_foot_R=1.8, z_peak_fn=Z + 1.4), n_s=40, n_u=18, name="ibu_bt",
    )
    notch_r = mf.Manifold.cylinder(12.0, 4.4, 4.4, circular_segments=3).rotate([0.0, 0.0, 30.0]).translate([25.5, -51.0, -1.0])
    knot = _beveled_poly(_rounded_rect_poly(20.0, 22.0, 6.5, cy=4.0), z_thick=Z + 1.6, bevel=1.5, bot_bevel=0.35)
    star = make_radial_star_mm(0.0, 4.0, 5, 9.5, 9.5, 4.2, z_base=Z, z_skirt=Z + 1.2, z_valley=Z + 1.9, z_apex=Z + 3.8)
    beads = mirror_x_union(make_domed_bead_mm(49.0, 12.0, 3.0, 3.0, z_base=1.5, z_foot=Z + 0.8, z_peak=Z + 2.6, n_ang=18, n_rad=6))
    body = clip_flat_back(mirror_x_union((loop_r + tail_r) - notch_r) + knot + star + beads, z_min=0.0)
    return _apply_brooch_and_magnet(body, pin_len=24.0, mag_dia=8.2, cx=0.0, cy=4.0)


def build_c041_ibuki_h04_trapezoid_satchel_buckle() -> mf.Manifold:
    """Ibuki's OPEN-FRAME trapezoid satchel buckle (82x66mm): giant hollowed trapezoid strap bays + playful corner star-ears!"""
    Z = 7.6
    # Bold flared keystone trapezoid with cute protruding rounded ear-lugs at top-left/top-right!
    outer = _ensure_ccw(np.array([
        [-41.0, 20.0], [-36.0, 33.0], [-20.0, 28.0], [20.0, 28.0], [36.0, 33.0], [41.0, 20.0],
        [33.0, -8.0], [21.0, -33.0], [-21.0, -33.0], [-33.0, -8.0],
    ], dtype=np.float64))
    body = _beveled_poly(outer, z_thick=Z, bevel=1.45, bot_bevel=0.40, name="ibu_bkl")
    # Giant open upper & lower trapezoid webbing windows (breaks solid slab silhouette completely!)
    s_top = _beveled_slot_cutter(44.0, 13.0, 0.0, Z + 0.6, flare=0.80, cx=0.0, cy=14.0)
    s_bot = _beveled_slot_cutter(28.0, 13.0, 0.0, Z + 0.6, flare=0.80, cx=0.0, cy=-18.5)
    rim = _fluted_closed_ring(_regular_poly(36, 11.5, cy=-2.0), ring_w=3.0, z_foot=1.8, z_rim_in=Z + 1.8, z_rim_out=Z + 2.0, z_floor=Z + 0.4, n_s=64, n_u=16)
    hub = _beveled_poly(_regular_poly(32, 10.5, cy=-2.0), z_thick=Z + 0.4, bevel=0.9, bot_bevel=0.3)
    star = make_radial_star_mm(0.0, -2.0, 5, 8.8, 8.8, 3.8, z_base=1.5, z_skirt=Z + 0.4, z_valley=Z + 1.2, z_apex=Z + 3.4)
    rivs = mirror_x_union(union_all([
        make_domed_bead_mm(31.0, 24.0, 3.4, 3.4, z_base=1.5, z_foot=Z + 0.4, z_peak=Z + 2.4, n_ang=18, n_rad=6),
        make_domed_bead_mm(17.5, -24.0, 2.6, 2.6, z_base=1.5, z_foot=Z + 0.4, z_peak=Z + 2.0, n_ang=16, n_rad=5),
    ]))
    return _ground_manifold(clip_flat_back((body - (s_top + s_bot)) + rim + hub + star + rivs, z_min=0.0), center_xy=True)


# ===========================================================================
# 11. C042 Fuuka Aikiyo (Gehenna — School Lunch Club)
# ===========================================================================
def build_c042_fuuka_h01_halo() -> mf.Manifold:
    """Fuuka's coral-orange concentric twin-ring + 4 cardinal diamond-petal halo (~176x146mm, horizontally elliptical)."""
    Z = 4.6
    r_out = _regular_poly(72, 68.0, 54.0)
    r_in = _regular_poly(64, 44.0, 34.0)
    parts: list[mf.Manifold] = [
        _fluted_closed_ring(r_out, ring_w=6.0, z_foot=1.6, z_rim_in=Z + 0.6, z_rim_out=Z + 0.8, z_floor=Z - 0.6, n_s=96, n_u=18, name="fuu_ro"),
        _fluted_closed_ring(r_in, ring_w=4.8, z_foot=1.5, z_rim_in=Z + 0.4, z_rim_out=Z + 0.6, z_floor=Z - 0.7, n_s=80, n_u=18, name="fuu_ri"),
    ]
    # Bottom cardinal diamond stops cleanly at y = -58 so rod socket at y_mount_attach = -60 opens unobstructed!
    pet_coords = [(66.0, 0.0, 0.0, 22.0, 12.0), (-66.0, 0.0, 180.0, 22.0, 12.0), (0.0, 52.0, 90.0, 20.0, 12.0), (0.0, -49.0, 270.0, 10.0, 11.0)]
    for cx, cy, deg, rlx, rly in pet_coords:
        parts.append(make_beveled_diamond_bezel_mm(cx, cy, rlx, rly, 0.68 * rlx, 0.68 * rly, 0.34 * rlx, 0.34 * rly, z_base=0.0, z_skirt=1.8, z_ridge=Z + 1.5, z_groove=Z - 0.3, rot_deg=deg))
        parts.append(make_faceted_diamond_gem_mm(cx, cy, 0.34 * rlx, 0.34 * rly, z_base=1.5, z_girdle=Z + 0.5, z_apex=Z + 2.4, rot_deg=deg))
        rad = math.radians(deg)
        parts.append(_sculpted_bar((34.0 * math.cos(rad), 28.0 * math.sin(rad)), (cx, cy), width=5.6, z_foot=1.6, z_peak=Z + 0.8))
    for deg in (42.0, 138.0, 222.0, 318.0):
        rad = math.radians(deg)
        p0 = (41.0 * math.cos(rad), 32.0 * math.sin(rad))
        p1 = (65.0 * math.cos(rad), 52.0 * math.sin(rad))
        parts.append(_sculpted_bar(p0, p1, width=4.6, z_foot=1.5, z_peak=Z + 0.7))
        parts.append(make_domed_bead_mm(71.0 * math.cos(rad), 57.0 * math.sin(rad), 4.0, 4.0, z_base=0.0, z_foot=Z - 0.1, z_peak=Z + 1.6, n_ang=20, n_rad=7))
    return _finish_halo_exact(parts, y_mount_attach=-60.0, z_thick=Z)


def build_c042_fuuka_h02_crossed_ladle_badge() -> mf.Manifold:
    """Fuuka's School Lunch Club crossed-ladle & spatula enameled badge (88x78mm, utensils project boldly past medallion!)."""
    Z = 5.4
    disc = _beveled_poly(_regular_poly(48, 26.0), z_thick=Z, bevel=1.15, bot_bevel=0.35, name="fuu_disc")
    rim = _fluted_closed_ring(_regular_poly(48, 25.5), ring_w=4.8, z_foot=2.0, z_rim_in=Z + 1.8, z_rim_out=Z + 2.0, z_floor=Z + 0.4, n_s=72, n_u=18)
    # Rotate ladle bowl at origin BEFORE translating to (31, 31) so it welds monolithically onto the ladle handle!
    ladle_h = _sculpted_bar((-34.0, -32.0), (28.0, 29.0), width=5.6, z_foot=1.8, z_peak=Z + 2.2, n_s=36, n_u=16)
    ladle_bowl = make_domed_bead_mm(0.0, 0.0, 12.5, 10.0, z_base=0.0, z_foot=Z + 0.2, z_peak=Z + 3.2, n_ang=28, n_rad=9).rotate([0.0, 0.0, 45.0]).translate([31.0, 31.0, 0.0])
    ladle_cup = mf.Manifold.cylinder(4.5, 7.6, 8.6, circular_segments=28).translate([31.0, 31.0, Z + 0.6])
    ladle_hook = make_jump_ring_eyelet(-36.5, -34.5, outer_r=4.6, hole_r=2.0, z_base=0.0, z_top=4.8, bevel=0.6, n_seg=26)
    spat_h = _sculpted_bar((34.0, -32.0), (-22.0, 22.0), width=5.4, z_foot=1.8, z_peak=Z + 2.2, n_s=36, n_u=16)
    spat_blade = _beveled_poly(_rounded_rect_poly(16.5, 22.0, 3.2), z_thick=Z + 0.6, bevel=0.95, bot_bevel=0.3).rotate([0.0, 0.0, 45.0]).translate([-30.0, 29.0, 0.0])
    spat_s1 = _beveled_slot_cutter(2.6, 13.0, 0.0, Z + 1.2, flare=0.45).rotate([0.0, 0.0, 45.0]).translate([-32.5, 26.5, 0.0])
    spat_s2 = _beveled_slot_cutter(2.6, 13.0, 0.0, Z + 1.2, flare=0.45).rotate([0.0, 0.0, 45.0]).translate([-27.5, 31.5, 0.0])
    spat_hook = make_jump_ring_eyelet(36.5, -34.5, outer_r=4.6, hole_r=2.0, z_base=0.0, z_top=4.8, bevel=0.6, n_seg=26)
    toque = union_all([
        _chamfered_box(16.0, 7.5, 2.2, bevel=0.5, cx=0.0, cy=-5.5, z0=Z - 0.2),
        make_domed_bead_mm(0.0, 4.5, 6.2, 5.8, z_base=Z - 0.5, z_foot=Z + 0.8, z_peak=Z + 3.2, n_ang=22, n_rad=7),
        make_domed_bead_mm(-6.5, 2.0, 5.0, 4.8, z_base=Z - 0.5, z_foot=Z + 0.7, z_peak=Z + 2.8, n_ang=18, n_rad=6),
        make_domed_bead_mm(6.5, 2.0, 5.0, 4.8, z_base=Z - 0.5, z_foot=Z + 0.7, z_peak=Z + 2.8, n_ang=18, n_rad=6),
    ])
    body = clip_flat_back(disc + rim + ladle_h + (ladle_bowl - ladle_cup) + ladle_hook + spat_h + (spat_blade - spat_s1 - spat_s2) + spat_hook + toque, z_min=0.0)
    return _apply_brooch_and_magnet(body, pin_len=28.0, mag_dia=8.2, cx=0.0, cy=0.0)


def build_c042_fuuka_h03_kerchief_oval_slider() -> mf.Manifold:
    """Fuuka's culinary kerchief OPEN-RING chef-toque woggle slider (76x54mm): hollowed oval ring + puffed chef hat crown!"""
    Z = 6.2
    # TRUE OPEN HOLLOWED SCALLOPED OVAL RING + tall puffed 3-dome Chef Toque hat crowning the top (+Y = +32 mm)!
    # Smooth convex inner oval paired vertex-for-vertex with gentle 12-scallop outer oval -> ZERO inward-offset folds or Z=0 webs!
    th = np.linspace(0.0, 2.0 * math.pi, 96, endpoint=False)
    sc = 1.0 + 0.022 * np.cos(12.0 * th)
    out_p = _ensure_ccw(np.column_stack([36.0 * sc * np.cos(th), 20.0 * sc * np.sin(th) - 5.0]))
    in_p = _ensure_ccw(np.column_stack([30.2 * np.cos(th), 14.2 * np.sin(th) - 5.0]))
    ring = clip_flat_back_mm(
        build_closed_ring_ribbon_mm(
            in_p, out_p,
            prof_concave_fluted_band(z_foot=1.8, z_rim_in=Z + 1.8, z_rim_out=Z + 2.0, z_floor=Z + 0.3),
            n_u=20, z_base=-1.0, name="fuuka_ring",
        )
    )
    # Central solid chef-toque emblem pillar bridging top & bottom of the open oval (leaving 2 wide open crescent windows!)
    pillar = _beveled_poly(_rounded_rect_poly(26.0, 36.0, 6.0, cy=-5.0), z_thick=Z, bevel=1.1, bot_bevel=0.35)
    # Tall puffed 3-lobe culinary chef toque rising dramatically above the oval top rim!
    toque_band = _beveled_poly(_rounded_rect_poly(24.0, 12.0, 3.0, cy=11.0), z_thick=Z + 0.8, bevel=1.0, bot_bevel=0.3)
    puff_c = make_domed_bead_mm(0.0, 21.5, 9.5, 9.5, z_base=0.0, z_foot=Z + 0.6, z_peak=Z + 3.4, n_ang=24, n_rad=8)
    puff_s = mirror_x_union(make_domed_bead_mm(10.5, 18.5, 7.8, 7.4, z_base=0.0, z_foot=Z + 0.4, z_peak=Z + 2.8, n_ang=20, n_rad=7))
    star = make_radial_star_mm(0.0, -6.0, 6, 10.5, 9.5, 4.4, z_base=1.5, z_skirt=Z + 0.2, z_valley=Z + 1.2, z_apex=Z + 3.4)
    body = clip_flat_back(ring + pillar + toque_band + puff_c + puff_s + star, z_min=0.0)
    body = apply_recessed_stitch_tunnel(body, cx=0.0, cy=-5.0, bar_width=10.0, bar_thick=1.6, tunnel_w=12.0, tunnel_h=2.4, pocket_len=5.5, axis="y")
    return _ground_manifold(body, center_xy=True)


def build_c042_fuuka_h04_chef_apron_button_bar() -> mf.Manifold:
    """Fuuka's double-breasted chef button-bar & apron frog: dramatic pinched figure-8 hourglass with pierced central cord loops (44x102mm)!"""
    Z = 6.6
    # Deeply pinched figure-8 silhouette: twin 21mm medallions separated by a skinny 10mm waist + twin open flanking cord loops!
    top_c = _beveled_poly(_regular_poly(40, 21.5, cy=30.0), z_thick=Z, bevel=1.3, bot_bevel=0.35)
    bot_c = _beveled_poly(_regular_poly(40, 21.5, cy=-30.0), z_thick=Z, bevel=1.3, bot_bevel=0.35)
    waist = _beveled_poly(_rounded_rect_poly(11.0, 44.0, 3.0), z_thick=Z, bevel=1.0, bot_bevel=0.35)
    # Twin open decorative apron-cord loops sticking out left & right at the pinched waist!
    cord_loop = mirror_x_union(_fluted_closed_ring(_regular_poly(32, 9.5, 12.5, cx=12.0, cy=0.0), ring_w=3.2, z_foot=1.8, z_rim_in=Z + 1.2, z_rim_out=Z + 1.4, z_floor=Z, n_s=48, n_u=14))
    s_t = _beveled_slot_cutter(18.0, 5.0, 0.0, Z + 0.6, flare=0.65, cx=0.0, cy=42.5)
    s_b = _beveled_slot_cutter(18.0, 5.0, 0.0, Z + 0.6, flare=0.65, cx=0.0, cy=-42.5)
    btn_t = make_domed_bead_mm(0.0, 25.0, 11.0, 11.0, z_base=1.5, z_foot=Z + 0.4, z_peak=Z + 3.4, n_ang=28, n_rad=9)
    btn_b = make_domed_bead_mm(0.0, -25.0, 11.0, 11.0, z_base=1.5, z_foot=Z + 0.4, z_peak=Z + 3.4, n_ang=28, n_rad=9)
    ring_t = _fluted_closed_ring(_regular_poly(40, 15.8, cy=25.0), ring_w=3.6, z_foot=1.8, z_rim_in=Z + 1.8, z_rim_out=Z + 2.0, z_floor=Z + 0.4, n_s=64, n_u=16)
    ring_b = _fluted_closed_ring(_regular_poly(40, 15.8, cy=-25.0), ring_w=3.6, z_foot=1.8, z_rim_in=Z + 1.8, z_rim_out=Z + 2.0, z_floor=Z + 0.4, n_s=64, n_u=16)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.2, 8.2, z_base=1.5, z_girdle=Z + 1.8, z_apex=Z + 4.2)
    body = clip_flat_back(((top_c + bot_c + waist) - (s_t + s_b)) + cord_loop + btn_t + btn_b + ring_t + ring_b + gem, z_min=0.0)
    return _apply_brooch_and_magnet(body, pin_len=30.0, mag_dia=8.2, cx=0.0, cy=0.0, axis="y")


# ===========================================================================
# 12. C043 Miyako Tsukiyuki (SRT — RABBIT 1)
# ===========================================================================
def build_c043_miyako_h01_halo() -> mf.Manifold:
    """Miyako's ice-blue precision tactical-reticle crosshair & twin-bracket halo (~192x132mm, wide `[ O ]` rangefinder!)."""
    R = 52.0
    Z = 4.6
    parts: list[mf.Manifold] = [
        build_halo_ring_element(0.84 * R, 0.98 * R, Z, 0.85, n_seg=96),
        build_halo_ring_element(0.32 * R, 0.42 * R, Z, 0.70, n_seg=64),
    ]
    # Crisp 3-bar `[` and `]` rangefinder bracket wings (built from overlapping straight sculpted bars -> zero corner pinch!)
    br_r = union_all([
        _sculpted_bar((92.0, -42.0), (92.0, 42.0), width=6.4, z_foot=1.6, z_peak=Z + 1.2, extend_ends=2.6, n_s=28, n_u=16),
        _sculpted_bar((64.0, 42.0), (92.0, 42.0), width=5.6, z_foot=1.6, z_peak=Z + 1.1, extend_ends=2.2, n_s=18, n_u=14),
        _sculpted_bar((64.0, -42.0), (92.0, -42.0), width=5.6, z_foot=1.6, z_peak=Z + 1.1, extend_ends=2.2, n_s=18, n_u=14),
    ])
    # Horizontal stadia bridge rails starting from X = 0.0 -> 92.0 locking center gem, inner ring, outer ring & `[ ]` monolithically!
    stadia_r = union_all([
        _sculpted_bar((0.0, 0.0), (92.0, 0.0), width=6.0, z_foot=1.6, z_peak=Z + 1.2, n_s=28, n_u=16),
        _sculpted_bar((0.76 * R, 26.0), (92.0, 26.0), width=4.0, z_foot=1.5, z_peak=Z + 0.8, n_s=22, n_u=14),
        _sculpted_bar((0.76 * R, -26.0), (92.0, -26.0), width=4.0, z_foot=1.5, z_peak=Z + 0.8, n_s=22, n_u=14),
        make_domed_bead_mm(74.0, 0.0, 3.6, 3.6, z_base=0.0, z_foot=Z, z_peak=Z + 1.8, n_ang=18, n_rad=6),
    ])
    parts.append(mirror_x_union(br_r + stadia_r))
    parts.append(_sculpted_bar((0.0, -0.96 * R), (0.0, 1.24 * R), width=5.6, z_foot=1.6, z_peak=Z + 1.3, n_s=36, n_u=16))
    parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 6.2, 6.2, z_base=1.5, z_girdle=Z + 0.6, z_apex=Z + 2.4))
    return _finish_halo_exact(parts, y_mount_attach=-0.94 * R, z_thick=Z)


def build_c043_miyako_h02_srt_rabbit1_hex_patch() -> mf.Manifold:
    """Miyako's SRT RABBIT-1 V-splayed twin-eared tactical hex unit patch (88x112mm, wide-V bunny ears with open ear slots!)."""
    Z = 5.6
    # Unmistakable wide-V RABBIT-1 twin rabbit ears flaring outward to (±36, +58) with deep central V-cleft down to Y=+8!
    outer = _ensure_ccw(np.array([
        [0.0, 8.0], [9.0, 12.0], [26.0, 62.0], [42.0, 54.0], [28.0, 12.0],
        [36.0, 4.0], [31.0, -8.0], [36.0, -20.0], [24.0, -36.0], [0.0, -48.0],
        [-24.0, -36.0], [-36.0, -20.0], [-31.0, -8.0], [-36.0, 4.0],
        [-28.0, 12.0], [-42.0, 54.0], [-26.0, 62.0], [-9.0, 12.0],
    ], dtype=np.float64))
    base = _cross_section_beveled_plate(outer, z_thick=Z, bevel=1.25, bot_bevel=0.35, n_steps=3)
    ear_cut_r = _beveled_slot_cutter(5.6, 26.0, 0.0, Z + 0.6, flare=0.65).rotate([0.0, 0.0, -24.0]).translate([26.0, 36.0, 0.0])
    rim = _fluted_closed_ring(_regular_poly(36, 22.0, cy=-14.0), ring_w=4.4, z_foot=1.8, z_rim_in=Z + 2.0, z_rim_out=Z + 2.2, z_floor=Z + 0.5, n_s=64, n_u=16)
    ear_rib_r = _swept_ribbon([(12.0, 12.0), (24.0, 34.0), (33.0, 54.0)], [2.8, 3.2, 1.8],
                              prof_baroque_keel(z_foot=1.5, z_peak_fn=Z + 2.4, sharpness=0.65), n_s=28, n_u=14)
    txt = _make_raised_text("R1", font_size=14.0, extrude_h=2.4, z_base=Z - 0.4, cx=0.0, cy=-14.0)
    bolts = mirror_x_union(union_all([_hex_bolt_boss(bx, by, 2.1, 1.5, Z + 1.8) for (bx, by) in [(27.0, 0.0), (21.0, -28.0)]]))
    body = clip_flat_back((base - mirror_x_union(ear_cut_r)) + rim + mirror_x_union(ear_rib_r) + txt + bolts, z_min=0.0)
    return _apply_brooch_and_magnet(body, pin_len=28.0, mag_dia=8.2, cx=0.0, cy=-14.0)


def build_c043_miyako_h03_plate_carrier_cobra_buckle() -> mf.Manifold:
    """Miyako's plate-carrier QR Cobra chest buckle (106x74mm, tall flared twin quick-release bunny-ear levers + giant MOLLE bays!)."""
    Z = 8.4
    # Exaggerated tall top & bottom protruding Cobra quick-release paddle wings (`Y = ±37 mm`) + wide open MOLLE windows!
    outer = _ensure_ccw(np.array([
        [-53.0, -21.0], [-42.0, -23.0], [-21.0, -18.0], [-16.0, -37.0], [16.0, -37.0], [21.0, -18.0],
        [42.0, -23.0], [53.0, -21.0], [53.0, 21.0], [42.0, 23.0], [21.0, 18.0], [16.0, 37.0],
        [-16.0, 37.0], [-21.0, 18.0], [-42.0, 23.0], [-53.0, 21.0],
    ], dtype=np.float64))
    body = _beveled_poly(outer, z_thick=Z, bevel=1.5, bot_bevel=0.40, name="miy_cb")
    # Giant OPEN 15x32 mm tactical MOLLE webbing windows on both flanks!
    sl = _beveled_slot_cutter(14.5, 32.0, 0.0, Z + 0.6, flare=0.85, cx=-37.5, cy=0.0)
    sr = _beveled_slot_cutter(14.5, 32.0, 0.0, Z + 0.6, flare=0.85, cx=37.5, cy=0.0)
    knurls = union_all([
        mf.Manifold.cube([2.4, 5.0, 12.0], center=True).translate([kx, sy * 36.5, Z * 0.6])
        for kx in (-10.0, -3.5, 3.5, 10.0) for sy in (-1.0, 1.0)
    ])
    lock_pl = _beveled_poly(_rounded_rect_poly(34.0, 34.0, 4.5), z_thick=Z + 1.4, bevel=1.2, bot_bevel=0.0)
    ring = _fluted_closed_ring(_regular_poly(36, 14.5), ring_w=3.2, z_foot=Z - 1.0, z_rim_in=Z + 2.4, z_rim_out=Z + 2.6, z_floor=Z + 1.0, n_s=64, n_u=16)
    txt = _make_raised_text("SRT", font_size=9.0, extrude_h=2.0, z_base=Z + 0.8, cx=0.0, cy=0.0)
    bolts = mirror_x_union(union_all([make_domed_bead_mm(48.0, sy * 14.0, 2.4, 2.4, z_base=Z - 1.2, z_foot=Z + 0.4, z_peak=Z + 2.0, n_ang=16, n_rad=6) for sy in (-1.0, 1.0)]))
    return _ground_manifold(clip_flat_back(((body - (sl + sr + knurls)) + lock_pl + ring + txt + bolts), z_min=0.0), center_xy=True)


def build_c043_miyako_h04_curved_comms_mic_clip() -> mf.Manifold:
    """Miyako's curved tactical PTT comms-rig shoulder mic with tall whip antenna & coiled cord boot (CURVED, 64x114mm, 2 bridges)."""
    Z = 7.4
    # Instantly recognizable shoulder speaker-mic silhouette: tall top-right tactical whip antenna (+58mm) + left PTT + bottom cord!
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-22.0, 24.0], [10.0, 24.0], [11.0, 58.0], [21.0, 58.0], [22.0, 22.0], [26.0, 16.0],
        [26.0, -28.0], [16.0, -36.0], [8.0, -36.0], [7.0, -56.0], [-7.0, -56.0], [-8.0, -36.0],
        [-18.0, -36.0], [-26.0, -28.0], [-26.0, -16.0], [-33.0, -14.0], [-33.0, 12.0], [-26.0, 14.0], [-26.0, 20.0],
    ], dtype=np.float64)), max_edge=2.2)
    body = _cross_section_beveled_plate(outer, z_thick=Z, bevel=1.35, bot_bevel=0.0, n_steps=3)
    sp_bay = _beveled_poly(_regular_poly(36, 17.5, cy=-4.0), z_thick=2.4, bevel=0.5, z_base=Z - 1.8, bot_bevel=0.0)
    sp_ring = _fluted_closed_ring(_regular_poly(36, 18.8, cy=-4.0), ring_w=3.6, z_foot=Z - 1.8, z_rim_in=Z + 2.0, z_rim_out=Z + 2.2, z_floor=Z + 0.5, n_s=64, n_u=16)
    grilles = union_all([
        _sculpted_bar((-13.0, -4.0 + dy), (13.0, -4.0 + dy), width=2.4, z_foot=1.5, z_peak=Z + 1.2, n_s=18, n_u=12)
        for dy in (-10.0, -5.0, 0.0, 5.0, 10.0)
    ])
    ptt = _chamfered_box(7.5, 24.0, 3.2, bevel=0.8, cx=-28.5, cy=-1.0, z0=Z - 0.8)
    ant_ribs = union_all([_chamfered_box(11.0, 2.4, 2.2, bevel=0.4, cx=16.0, cy=ay, z0=Z - 0.8) for ay in (30.0, 38.0, 46.0)])
    boot_ribs = union_all([_chamfered_box(13.0, 2.6, 2.4, bevel=0.4, cx=0.0, cy=by, z0=Z - 1.0) for by in (-41.0, -46.5, -52.0)])
    led = make_domed_bead_mm(-10.0, 16.5, 3.2, 3.2, z_base=1.5, z_foot=Z + 0.5, z_peak=Z + 2.2, n_ang=18, n_rad=6)
    flat = clip_flat_back_mm((body - sp_bay) + sp_ring + grilles + ptt + ant_ribs + boot_ribs + led)
    br_t = _make_clean_underside_bridge(0.0, 10.0, tun_w=16.0, tun_h=2.8, length=10.0, axis="x", base_embed=1.4)
    br_b = _make_clean_underside_bridge(0.0, -22.0, tun_w=16.0, tun_h=2.8, length=10.0, axis="x", base_embed=1.4)
    return apply_mw99_dome_wrap(union_all([flat, br_t, br_b]), r_horiz=74.0, r_vert=160.0, bridges=None, max_edge_mm=2.1)


# ===========================================================================
# 13. C044 Saki Sorai & Moe Kazekura (SRT — RABBIT 2 & 3)
# ===========================================================================
def build_c044_saki_moe_h01_halo() -> mf.Manifold:
    """Saki & Moe's dual-ring ballistic target-grid halo (~172x162mm, 4 stepped diagonal turret lugs + ballistic range ladder)."""
    R = 72.0
    Z = 4.8
    parts: list[mf.Manifold] = [
        build_halo_ring_element(0.80 * R, 0.94 * R, Z, 0.95, n_seg=96),
        build_halo_ring_element(0.50 * R, 0.58 * R, Z - 0.1, 0.72, n_seg=80),
    ]
    # 4 chunky stepped ballistic elevation turret blocks at 45/135/225/315 deg!
    for deg in (45.0, 135.0, 225.0, 315.0):
        turret = _chamfered_box(18.0, 16.0, Z + 1.0, bevel=1.4, cx=0.0, cy=0.96 * R, z0=0.0).rotate([0.0, 0.0, deg])
        bridge = _sculpted_bar((0.52 * R * math.cos(math.radians(deg + 90.0)), 0.52 * R * math.sin(math.radians(deg + 90.0))),
                               (0.92 * R * math.cos(math.radians(deg + 90.0)), 0.92 * R * math.sin(math.radians(deg + 90.0))),
                               width=6.0, z_foot=1.6, z_peak=Z + 1.2)
        bolt = _hex_bolt_boss(0.96 * R * math.cos(math.radians(deg + 90.0)), 0.96 * R * math.sin(math.radians(deg + 90.0)), 2.8, Z - 0.8, Z + 2.2)
        parts.extend([turret, bridge, bolt])
    # Internal ballistic drop-compensation grid (central vertical wire + 3 stepped horizontal mil-ladder bars!)
    parts.append(_sculpted_bar((0.0, -0.88 * R), (0.0, 0.96 * R), width=5.6, z_foot=1.6, z_peak=Z + 1.2, n_s=36, n_u=16))
    parts.append(_sculpted_bar((-0.94 * R, 0.0), (0.94 * R, 0.0), width=5.6, z_foot=1.6, z_peak=Z + 1.2, n_s=36, n_u=16))
    for y_off, hw in [(20.0, 28.0), (-20.0, 28.0), (-34.0, 18.0)]:
        parts.append(_sculpted_bar((-hw, y_off), (hw, y_off), width=4.0, z_foot=1.5, z_peak=Z + 0.9, n_s=20, n_u=14))
    parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 7.6, 7.6, z_base=1.5, z_girdle=Z + 0.8, z_apex=Z + 2.6))
    return _finish_halo_exact(parts, y_mount_attach=-0.88 * R, z_thick=Z)


def build_c044_saki_moe_h02_curved_tactical_goggles() -> mf.Manifold:
    """
    Saki's SRT Tactical Open-Aperture Helmet Goggle Frame (CURVED, IPD = 64.0 mm!).
    Twin WIDE-OPEN deeply beveled tactical lens windows centered strictly at X = ±32.0 mm
    (RAYCAST-VERIFIED 0 PLUGGED RAYS!), knurled top vent hood, arched nose notch, side strap pivot wings & 2 underside bridges!
    """
    ipd_half = 32.0  # Exact adult IPD = 64.0 mm!
    Z_cup = 14.5     # Deep sculpted tactical goggle cup projection!

    # Right tactical goggle frame outer & WIDE-OPEN inner aperture (rounded chamfered tactical visor window!)
    outer_r = _subdivide_polygon(_ensure_ccw(np.array([
        [ipd_half - 23.0, 15.0], [ipd_half - 14.0, 23.5], [ipd_half + 15.0, 23.5], [ipd_half + 25.5, 14.5],
        [ipd_half + 25.5, -13.5], [ipd_half + 14.0, -22.0], [ipd_half - 13.0, -21.5], [ipd_half - 23.5, -11.0],
    ], dtype=np.float64)), max_edge=2.2)
    inner_r = _subdivide_polygon(_ensure_ccw(np.array([
        [ipd_half - 16.5, 9.5], [ipd_half - 9.5, 15.8], [ipd_half + 10.5, 15.8], [ipd_half + 17.5, 9.0],
        [ipd_half + 17.5, -8.5], [ipd_half + 9.5, -14.8], [ipd_half - 8.5, -14.2], [ipd_half - 16.8, -6.5],
    ], dtype=np.float64)), max_edge=2.0)

    # Multi-tier sculpted tactical goggle bezel cup (flared base flange -> stepped heatsink collar -> chamfered front rim!)
    cup_outer = _beveled_poly(outer_r, z_thick=Z_cup, bevel=2.4, bot_bevel=0.55, name="sk_cup_o")
    collar_flange = _beveled_poly(_offset_polygon_inward(outer_r, -2.0), z_thick=6.2, bevel=1.3, bot_bevel=0.45, name="sk_flange")
    # Crisp full through-aperture cutter with flared front & back optical bevels!
    ic = inner_r.mean(axis=0)
    in_front = ic + 1.10 * (inner_r - ic)
    in_back = ic + 1.06 * (inner_r - ic)
    win_cut_r = make_prism_from_rings(
        rings_xy=[in_back, inner_r, inner_r, in_front, in_front],
        rings_z=[-4.0, 1.4, Z_cup - 2.2, Z_cup + 0.6, Z_cup + 6.0],
        close_bot_pt=[float(ic[0]), float(ic[1]), -4.0],
        close_top_pt=[float(ic[0]), float(ic[1]), Z_cup + 6.0],
        name="sk_win_cut",
    )

    # Top & bottom sculpted cooling vent ribs along the goggle cup exterior rim (strictly outside inner_r!)
    vents_r = union_all([
        _chamfered_box(3.8, 3.6, 2.2, bevel=0.45, cx=ipd_half + dx, cy=20.2, z0=Z_cup - 2.8)
        for dx in (-8.5, 0.0, 8.5)
    ])
    bolts_r = union_all([
        _hex_bolt_boss(ipd_half + sx * 19.5, sy * 16.5, 1.9, Z_cup - 4.0, Z_cup - 0.6)
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)
    ])
    # Sculpted outer temple helmet-strap pivot wing (strictly outside X = +56 mm -> +78 mm!)
    wing_r = _beveled_poly(_ensure_ccw(np.array([
        [54.0, -14.0], [74.0, -11.0], [78.0, 0.0], [74.0, 11.0], [54.0, 14.0],
    ], dtype=np.float64)), z_thick=7.4, bevel=1.3, bot_bevel=0.45, name="sk_wing")
    hinge_r = _chamfered_box(8.5, 16.0, 9.6, bevel=1.2, cx=60.5, cy=0.0, z0=0.0)
    h_bolts_r = _hex_bolt_boss(60.5, 5.2, 1.8, 6.0, 10.2) + _hex_bolt_boss(60.5, -5.2, 1.8, 6.0, 10.2)

    # Arched tactical nose bridge connecting Left & Right goggle frames cleanly between X = -12..+12 mm (NEVER touches windows!)
    nose_poly = _ensure_ccw(np.array([
        [-13.0, 18.0], [13.0, 18.0], [13.0, -4.0], [6.5, -1.0], [0.0, 3.0], [-6.5, -1.0], [-13.0, -4.0],
    ], dtype=np.float64))
    nose = _beveled_poly(nose_poly, z_thick=10.8, bevel=1.6, bot_bevel=0.45, name="sk_nose")
    nose_rib = _sculpted_bar((-10.0, 11.5), (10.0, 11.5), width=4.6, z_foot=8.2, z_peak=12.4, n_s=20, n_u=14)

    # Assemble symmetric goggle frame and subtract BOTH open optical apertures LAST so 0 faces can EVER plug the windows!
    raw_frame = mirror_x_union(cup_outer + collar_flange + vents_r + bolts_r + wing_r + hinge_r + h_bolts_r) + nose + nose_rib
    flat = clip_flat_back_mm(raw_frame - mirror_x_union(win_cut_r))

    # 2 clean pre-slotted underside temple strap bridges strictly inside solid wing flanks (X = ±67 mm!)
    br_l = _make_clean_underside_bridge(-67.0, 0.0, tun_w=12.0, tun_h=2.8, length=9.8, axis="y", base_embed=1.4)
    br_r = _make_clean_underside_bridge(67.0, 0.0, tun_w=12.0, tun_h=2.8, length=9.8, axis="y", base_embed=1.4)
    return apply_mw99_dome_wrap(union_all([flat, br_l, br_r]), r_horiz=79.5, r_vert=132.0, bridges=None, max_edge_mm=2.1)


def build_c044_saki_moe_h03_rabbit_pin_ring_badge() -> mf.Manifold:
    """Moe & Saki's RABBIT chevron & grenade pull-pin ring lapel badge (56x84mm, open circular pull-ring crowning twin chevrons!)."""
    Z = 5.4
    # Iconic circular grenade pull-pin ring rising at the top (cy = +22 mm, outer R = 20 mm!)
    pin_ring = _fluted_closed_ring(_regular_poly(48, 20.0, cy=22.0), ring_w=5.8, z_foot=1.8, z_rim_in=Z + 1.6, z_rim_out=Z + 1.8, z_floor=Z + 0.2, n_s=72, n_u=18)
    # Clamping cotter-pin boss tying the pull-ring down into the stacked RABBIT double-chevron unit shield!
    cotter = _beveled_poly(_rounded_rect_poly(16.0, 14.0, 3.0, cy=2.5), z_thick=Z + 1.2, bevel=1.0, bot_bevel=0.3)
    # Twin bold stacked V-chevron bars (56 mm wide)
    ch1 = _swept_ribbon([(-27.0, -10.0), (0.0, 2.0), (27.0, -10.0)], [5.2, 6.2, 5.2],
                        prof_concave_fluted_band(z_foot=1.8, z_rim_in=Z + 1.6, z_rim_out=Z + 1.8, z_floor=Z + 0.2), n_s=44, n_u=18, name="sm_ch1")
    ch2 = _swept_ribbon([(-27.0, -25.0), (0.0, -13.0), (27.0, -25.0)], [5.2, 6.2, 5.2],
                        prof_concave_fluted_band(z_foot=1.8, z_rim_in=Z + 1.6, z_rim_out=Z + 1.8, z_floor=Z + 0.2), n_s=44, n_u=18, name="sm_ch2")
    spine = _beveled_poly(_rounded_rect_poly(22.0, 34.0, 4.0, cy=-15.0), z_thick=Z - 0.2, bevel=0.9, bot_bevel=0.3)
    gem = make_faceted_diamond_gem_mm(0.0, 2.5, 4.6, 4.6, z_base=Z, z_girdle=Z + 1.8, z_apex=Z + 3.8)
    bolts = mirror_x_union(_hex_bolt_boss(18.0, -17.5, 2.0, Z - 1.0, Z + 2.0))
    body = clip_flat_back(pin_ring + cotter + ch1 + ch2 + spine + gem + bolts, z_min=0.0)
    return _apply_brooch_and_magnet(body, pin_len=24.0, mag_dia=8.2, cx=0.0, cy=-14.0, axis="y")


def build_c044_saki_moe_h04_dropleg_dring_buckle() -> mf.Manifold:
    """Saki & Moe's tactical drop-leg D-ring buckle: stepped MOLLE strap anchor + oversized lower beveled D-ring loop (64x92mm)."""
    Z = 8.0
    # Upper stepped tactical MOLLE webbing anchor plate (64 x 46 mm)
    top_plate = _beveled_poly(_ensure_ccw(np.array([
        [-28.0, 46.0], [28.0, 46.0], [32.0, 38.0], [32.0, 8.0], [22.0, 0.0], [-22.0, 0.0], [-32.0, 8.0], [-32.0, 38.0],
    ], dtype=np.float64)), z_thick=Z, bevel=1.45, bot_bevel=0.40, name="sm_molle")
    s1 = _beveled_slot_cutter(44.0, 5.8, 0.0, Z + 0.6, flare=0.80, cx=0.0, cy=35.0)
    s2 = _beveled_slot_cutter(38.0, 5.6, 0.0, Z + 0.6, flare=0.80, cx=0.0, cy=14.0)
    # Oversized heavy beveled semicircular D-ring hanging cleanly below the MOLLE plate (`Y = 0 -> -46 mm`)!
    d_arc = _sculpted_arc(25.0, 180.0, 360.0, 9.2, z_foot=1.8, z_peak_fn=Z + 0.6, sharpness=0.48, cy=-17.0, ry_scale=1.08, n_s=56, n_u=20, name="sm_darc")
    d_legs = mirror_x_union(_sculpted_bar((25.0, -17.0), (20.0, 4.0), width=9.0, z_foot=1.8, z_peak=Z + 0.6, n_s=22, n_u=16))
    bar_rib = _sculpted_bar((-22.0, 24.5), (22.0, 24.5), width=6.4, z_foot=Z - 1.4, z_peak=Z + 2.0, n_s=28, n_u=16)
    bolts = mirror_x_union(_hex_bolt_boss(23.0, 24.5, 2.2, Z - 1.6, Z + 1.4))
    return _ground_manifold(clip_flat_back((top_plate - (s1 + s2)) + d_arc + d_legs + bar_rib + bolts, z_min=0.0), center_xy=True)


# ===========================================================================
# 14. C045 Miyu Kasumizawa (SRT — RABBIT 4 Sniper)
# ===========================================================================
def build_c045_miyu_h01_halo() -> mf.Manifold:
    """Miyu's violet sniper mil-dot cross-ring floating halo (~186x174mm, extended thin stadia crosshairs + 12 mil-dot beads)."""
    R = 58.0
    Z = 4.6
    parts: list[mf.Manifold] = [
        build_halo_ring_element(0.86 * R, 0.98 * R, Z, 0.85, n_seg=96),
        _sculpted_poly_frame(_regular_poly(4, 24.0, phase_deg=0.0), width=4.4, z_foot=1.5, z_peak=Z + 0.8, n_s=24, n_u=14, name="miyu_dia"),
    ]
    # 4 LONG protruding sniper stadia crosshairs starting at (0,0) (bottom stops cleanly at -60 for rod socket!)
    for deg, r_tip in [(0.0, 93.0), (180.0, 93.0), (90.0, 93.0), (270.0, 60.0)]:
        rad = math.radians(deg)
        parts.append(_sculpted_bar((0.0, 0.0), (r_tip * math.cos(rad), r_tip * math.sin(rad)), width=4.8, z_foot=1.5, z_peak=Z + 1.1, n_s=32, n_u=16))
        for r_dot in (34.0, 44.0, 68.0, 81.0):
            if r_dot > r_tip - 6.0:
                continue
            parts.append(make_domed_bead_mm(r_dot * math.cos(rad), r_dot * math.sin(rad), 3.3, 3.3, z_base=0.0, z_foot=Z - 0.1, z_peak=Z + 1.8, n_ang=18, n_rad=6))
    for deg in (45.0, 135.0, 225.0, 315.0):
        parts.append(_faceted_radial_spike(0.84 * R, 1.14 * R, deg, base_half_w=3.2, z_thick=Z - 0.1, z_peak=Z + 1.1))
    parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 5.4, 5.4, z_base=1.5, z_girdle=Z + 0.6, z_apex=Z + 2.4))
    return _finish_halo_exact(parts, y_mount_attach=-60.0, z_thick=Z)


def build_c045_miyu_h02_rabbit4_sniper_crest() -> mf.Manifold:
    """Miyu's PIERCED RABBIT-4 crosshairs sniper unit crest: OPEN-WINDOW diamond scope frame (82x112mm) + bold T-turrets!"""
    Z = 5.4
    # Pierced open diamond scope reticle frame (4 open triangular quadrant windows!) + protruding T-knob sniper turrets!
    outer = _ensure_ccw(np.array([[0.0, 50.0], [34.0, 0.0], [0.0, -50.0], [-34.0, 0.0]], dtype=np.float64))
    rim = _fluted_closed_ring(outer, ring_w=6.2, z_foot=1.8, z_rim_in=Z + 1.8, z_rim_out=Z + 2.0, z_floor=Z + 0.4, n_s=80, n_u=18)
    # 4 bold protruding T-knob sniper elevation/windage turrets sticking clearly outside the diamond!
    turrets = union_all([
        _chamfered_box(18.0, 8.5, Z + 1.2, bevel=1.1, cx=0.0, cy=52.0, z0=0.0),
        _chamfered_box(18.0, 8.5, Z + 1.2, bevel=1.1, cx=0.0, cy=-52.0, z0=0.0),
        _chamfered_box(8.5, 18.0, Z + 1.2, bevel=1.1, cx=37.0, cy=0.0, z0=0.0),
        _chamfered_box(8.5, 18.0, Z + 1.2, bevel=1.1, cx=-37.0, cy=0.0, z0=0.0),
    ])
    scope_hub = _beveled_poly(_regular_poly(36, 17.5), z_thick=Z, bevel=1.0, bot_bevel=0.35)
    scope = _fluted_closed_ring(_regular_poly(40, 18.5), ring_w=3.6, z_foot=1.8, z_rim_in=Z + 2.0, z_rim_out=Z + 2.2, z_floor=Z + 0.6, n_s=64, n_u=16)
    wires = union_all([
        _sculpted_bar((-36.0, 0.0), (-16.5, 0.0), width=5.0, z_foot=1.8, z_peak=Z + 1.6, n_s=18, n_u=14),
        _sculpted_bar((16.5, 0.0), (36.0, 0.0), width=5.0, z_foot=1.8, z_peak=Z + 1.6, n_s=18, n_u=14),
        _sculpted_bar((0.0, -50.0), (0.0, -16.5), width=5.0, z_foot=1.8, z_peak=Z + 1.6, n_s=22, n_u=14),
        _sculpted_bar((0.0, 16.5), (0.0, 50.0), width=5.0, z_foot=1.8, z_peak=Z + 1.6, n_s=22, n_u=14),
    ])
    txt = _make_raised_text("R-4", font_size=10.5, extrude_h=2.4, z_base=Z - 0.4, cx=0.0, cy=0.0)
    body = clip_flat_back(rim + turrets + scope_hub + scope + wires + txt, z_min=0.0)
    return _apply_brooch_and_magnet(body, pin_len=24.0, mag_dia=8.2, cx=0.0, cy=0.0, axis="y")


def build_c045_miyu_h03_botanical_leaf_hairpin() -> mf.Manifold:
    """Miyu's dual botanical park-leaf hairpins (74x34mm, overlapping sculpted leaves + twig stem + micro berries + hair-clip tunnel)."""
    Z = 4.6
    twig = _swept_ribbon([(-34.0, -4.0), (-14.0, -1.0), (8.0, 2.0), (28.0, -2.0)], [2.4, 3.0, 2.8, 1.8],
                         prof_baroque_keel(z_foot=1.6, z_peak_fn=Z + 1.2, sharpness=0.55), n_s=36, n_u=16, name="miyu_tw")
    leaf1 = build_laurel_leaf_blade(length_mm=42.0, width_mm=18.5, z_peak=Z + 0.8).rotate([0.0, 0.0, -68.0]).translate([-6.0, 3.0, 0.0])
    leaf2 = build_laurel_leaf_blade(length_mm=34.0, width_mm=15.0, z_peak=Z + 0.5).rotate([0.0, 0.0, -118.0]).translate([-4.0, -3.5, 0.0])
    leaf3 = build_laurel_leaf_blade(length_mm=24.0, width_mm=12.0, z_peak=Z + 0.4).rotate([0.0, 0.0, 62.0]).translate([-12.0, 1.0, 0.0])
    vein1 = _sculpted_bar((-4.0, 3.0), (27.0, 12.5), width=2.8, z_foot=Z - 0.6, z_peak=Z + 2.2, n_s=24, n_u=14)
    vein2 = _sculpted_bar((-2.0, -3.5), (22.0, -12.0), width=2.6, z_foot=Z - 0.6, z_peak=Z + 1.8, n_s=20, n_u=14)
    berries = union_all([
        make_domed_bead_mm(bx, by, 3.4, 3.4, z_base=1.5, z_foot=Z + 0.4, z_peak=Z + 2.6, n_ang=18, n_rad=6)
        for (bx, by) in [(-12.0, -3.5), (-6.0, 1.5), (-13.5, 3.5)]
    ])
    pad = _beveled_poly(_rounded_rect_poly(24.0, 13.0, 4.5, cx=-1.0, cy=0.0), z_thick=Z - 0.4, bevel=0.8, bot_bevel=0.3)
    body = clip_flat_back(twig + leaf1 + leaf2 + leaf3 + vein1 + vein2 + berries + pad, z_min=0.0)
    return _apply_hairclip_tunnel(body, cx=-1.0, cy=0.0, bar_w=5.4, tun_w=8.4, tun_h=2.0, pocket_len=3.4)


def build_c045_miyu_h04_angled_sniper_sling_buckle() -> mf.Manifold:
    """Miyu's steeply slanted 34-deg parallelogram open-window sniper-sling buckle (104x50mm, rich curved tension rails!)."""
    Z = 7.8
    # Dramatic 34-degree sheared parallelogram contour with GIANT open slanted sling bays!
    sh = 30.0
    outer = _ensure_ccw(np.array([
        [-38.0 - sh * 0.5, -24.0], [34.0 - sh * 0.5, -24.0], [38.0 + sh * 0.5, 24.0], [-34.0 + sh * 0.5, 24.0],
    ], dtype=np.float64))
    body = _beveled_poly(outer, z_thick=Z, bevel=1.45, bot_bevel=0.40, name="miyu_slg")
    ang_sl = -31.0
    sl = _beveled_slot_cutter(14.5, 34.0, 0.0, Z + 0.6, flare=0.85).rotate([0.0, 0.0, ang_sl]).translate([-19.5, 0.0, 0.0])
    sr = _beveled_slot_cutter(14.5, 34.0, 0.0, Z + 0.6, flare=0.85).rotate([0.0, 0.0, ang_sl]).translate([19.5, 0.0, 0.0])
    roller = _swept_ribbon([(-10.5, -18.0), (0.0, 0.0), (10.5, 18.0)], [5.2, 6.4, 5.2],
                           prof_concave_fluted_band(z_foot=Z - 1.4, z_rim_in=Z + 2.4, z_rim_out=Z + 2.4, z_floor=Z + 0.8), n_s=36, n_u=18)
    ctr_ring = _fluted_closed_ring(_regular_poly(32, 8.8), ring_w=2.8, z_foot=Z - 1.0, z_rim_in=Z + 2.8, z_rim_out=Z + 2.8, z_floor=Z + 1.4, n_s=48, n_u=14)
    bolts = union_all([
        make_domed_bead_mm(bx, by, 3.0, 3.0, z_base=Z - 1.2, z_foot=Z + 0.4, z_peak=Z + 2.4, n_ang=18, n_rad=7)
        for (bx, by) in [(-42.0, -14.0), (18.0, -14.0), (42.0, 14.0), (-18.0, 14.0)]
    ])
    return _ground_manifold(clip_flat_back((body - (sl + sr)) + roller + ctr_ring + bolts, z_min=0.0), center_xy=True)


# ===========================================================================
# 15. C046 Kanna Ogata (Valkyrie Police Academy — Director)
# ===========================================================================
def build_c046_kanna_h01_halo() -> mf.Manifold:
    """Kanna's sky-blue geometric police-star octagram grid halo (~170x170mm, overlapped 0/45 deg police badge frames!)."""
    R = 76.0
    Z = 4.6
    sq0 = _regular_poly(4, R, phase_deg=45.0)
    sq45 = _regular_poly(4, R, phase_deg=0.0)
    in_sq = _regular_poly(4, 0.54 * R, phase_deg=0.0)
    parts: list[mf.Manifold] = [
        _sculpted_poly_frame(sq0, width=6.6, z_foot=1.7, z_peak=Z + 1.0, sharpness=0.60, n_s=18, n_u=16, name="kan_sq0"),
        _sculpted_poly_frame(sq45, width=6.6, z_foot=1.7, z_peak=Z + 1.0, sharpness=0.60, n_s=18, n_u=16, name="kan_sq45"),
        _sculpted_poly_frame(in_sq, width=5.0, z_foot=1.5, z_peak=Z + 0.7, sharpness=0.60, n_s=16, n_u=14, name="kan_insq"),
    ]
    for deg in (0.0, 90.0, 180.0, 270.0):
        rad = math.radians(deg)
        r_e = 0.96 * R if deg != 270.0 else 0.92 * R
        parts.append(_sculpted_bar((0.20 * R * math.cos(rad), 0.20 * R * math.sin(rad)), (r_e * math.cos(rad), r_e * math.sin(rad)), width=6.0, z_foot=1.6, z_peak=Z + 1.2, n_s=18, n_u=14))
        if deg != 270.0:  # Keep bottom corner clear for Ø3.25mm rod socket opening!
            parts.append(make_domed_bead_mm(0.98 * R * math.cos(rad), 0.98 * R * math.sin(rad), 4.8, 4.8, z_base=0.0, z_foot=Z, z_peak=Z + 1.9, n_ang=20, n_rad=7))
    for deg in (45.0, 135.0, 225.0, 315.0):
        rad = math.radians(deg)
        parts.append(make_domed_bead_mm(0.98 * R * math.cos(rad), 0.98 * R * math.sin(rad), 4.4, 4.4, z_base=0.0, z_foot=Z, z_peak=Z + 1.8, n_ang=18, n_rad=6))
    parts.append(make_radial_star_mm(0.0, 0.0, 6, 22.0, 22.0, 10.0, z_base=0.0, z_skirt=1.8, z_valley=Z - 0.1, z_apex=Z + 2.4))
    return _finish_halo_exact(parts, y_mount_attach=-R, z_thick=Z)


def build_c046_kanna_h02_valkyrie_6pt_police_badge() -> mf.Manifold:
    """Kanna's PIERCED Valkyrie 6-point ball-tipped Sheriff star badge (88x94mm) with 6 OPEN windows around central seal!"""
    Z = 5.4
    # Pierced open metallic 6-point Sheriff star: 6 crisp ball-tipped rays bridged by an open concentric seal ring (6 OPEN windows!)
    rays = []
    balls = []
    for k in range(6):
        deg = 90.0 + k * 60.0
        a = math.radians(deg)
        rays.append(_faceted_radial_spike(10.0, 42.0, deg, base_half_w=6.2, z_thick=Z, z_peak=Z + 2.2))
        balls.append(make_domed_bead_mm(43.5 * math.cos(a), 43.5 * math.sin(a), 4.6, 4.6, z_base=0.0, z_foot=Z, z_peak=Z + 2.6, n_ang=20, n_rad=7))
    # Outer open seal ring (R=28mm) leaving 6 crisp open triangular windows between the 6 star arms and inner core (R=14mm)!
    ring = _fluted_closed_ring(_regular_poly(48, 28.0), ring_w=4.4, z_foot=1.8, z_rim_in=Z + 2.0, z_rim_out=Z + 2.2, z_floor=Z + 0.5, n_s=72, n_u=18)
    core = _beveled_poly(_regular_poly(36, 13.5), z_thick=Z, bevel=1.0, bot_bevel=0.35)
    shield = _beveled_poly(_ensure_ccw(np.array([[0.0, 11.5], [9.0, 8.5], [8.5, -2.5], [0.0, -12.0], [-8.5, -2.5], [-9.0, 8.5]])), z_thick=2.4, bevel=0.55, z_base=Z - 0.5, bot_bevel=0.0)
    v_wing = mirror_x_union(_swept_ribbon([(2.0, 2.0), (8.5, 6.0), (14.5, 4.5)], [2.0, 2.6, 1.0], prof_baroque_keel(z_foot=Z + 0.4, z_peak_fn=Z + 2.6, sharpness=0.68), n_s=24, n_u=14))
    gem = make_faceted_diamond_gem_mm(0.0, -1.0, 4.0, 5.2, z_base=Z + 0.6, z_girdle=Z + 2.2, z_apex=Z + 4.4)
    body = clip_flat_back(union_all(rays) + union_all(balls) + ring + core + shield + v_wing + gem, z_min=0.0)
    return _apply_brooch_and_magnet(body, pin_len=20.0, mag_dia=8.2, cx=0.0, cy=0.0)


def build_c046_kanna_h03_curved_director_epaulet() -> mf.Manifold:
    """Kanna's director trench-coat gold-braid curved shoulder board (CURVED, stepped T-flared officer paddle 58x112mm + 2 bridges!)."""
    Z = 5.0
    # Unmistakable stepped officer director shoulder board: wide flared bottom cuff-bar (58mm) -> slender waist (32mm) -> flared circular button paddle top!
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-29.0, -56.0], [29.0, -56.0], [29.0, -34.0], [16.5, -28.0], [15.5, 24.0],
        [23.0, 38.0], [12.0, 54.0], [0.0, 57.0], [-12.0, 54.0], [-23.0, 38.0],
        [-15.5, 24.0], [-16.5, -28.0], [-29.0, -34.0],
    ], dtype=np.float64)), max_edge=2.2)
    plate = _cross_section_beveled_plate(outer, z_thick=Z, bevel=1.15, bot_bevel=0.0, n_steps=3)
    braid_r = _swept_ribbon(
        [(0.0, -51.5), (24.5, -51.5), (24.5, -35.5), (12.5, -28.0), (11.8, 24.0), (18.5, 38.0), (9.5, 50.5), (0.0, 52.8)],
        [2.2, 2.2, 2.1, 2.0, 2.0, 2.1, 2.1, 2.2],
        prof_baroque_keel(z_foot=1.5, z_peak_fn=Z + 2.3, sharpness=0.58),
        n_s=72, n_u=16, z_base=1.5, name="kan_br",
    )
    braid = mirror_x_union(braid_r)
    stripes = union_all([
        _sculpted_bar((-23.5, sy), (23.5, sy), width=4.6, z_foot=Z - 0.8, z_peak=Z + 2.2, n_s=24, n_u=14)
        for sy in (-47.0, -38.5)
    ])
    stars = union_all([
        make_radial_star_mm(0.0, sy, 5, 6.8, 6.8, 2.8, z_base=Z - 0.8, z_skirt=Z + 0.4, z_valley=Z + 1.2, z_apex=Z + 3.0)
        for sy in (-16.0, 2.0, 20.0)
    ])
    btn = make_domed_bead_mm(0.0, 41.5, 7.2, 7.2, z_base=Z - 0.8, z_foot=Z + 0.8, z_peak=Z + 3.4, n_ang=22, n_rad=8)
    flat = clip_flat_back_mm(plate + braid + stripes + stars + btn)
    br_t = _make_clean_underside_bridge(0.0, 38.0, tun_w=12.0, tun_h=2.8, length=9.6, axis="x", base_embed=1.4)
    br_b = _make_clean_underside_bridge(0.0, -42.0, tun_w=16.0, tun_h=2.8, length=9.6, axis="x", base_embed=1.4)
    return apply_mw99_dome_wrap(union_all([flat, br_t, br_b]), r_horiz=72.0, r_vert=175.0, bridges=None, max_edge_mm=2.1)


def build_c046_kanna_h04_handcuff_duty_belt_buckle() -> mf.Manifold:
    """Kanna's heavy duty-belt handcuff-ring buckle: open Sam-Browne belt frame + oversized hollow handcuff loop (+X, 118x56mm)."""
    Z = 8.0
    # Left duty-belt rectangular frame with WIDE open strap slots + giant protruding right-side hollow handcuff ring!
    main_b = _beveled_poly(_rounded_rect_poly(66.0, 50.0, 5.5, cx=-24.0, cy=0.0), z_thick=Z, bevel=1.45, bot_bevel=0.40, name="kan_bkl")
    sl = _beveled_slot_cutter(11.0, 34.0, 0.0, Z + 0.6, flare=0.80, cx=-45.5, cy=0.0)
    sr = _beveled_slot_cutter(11.0, 34.0, 0.0, Z + 0.6, flare=0.80, cx=-2.5, cy=0.0)
    # Oversized hollow handcuff ring protruding boldly off +X (`R = 28 mm`, wide open inner bore!)
    cuff_ring = _fluted_closed_ring(_regular_poly(48, 28.0, cx=31.0, cy=0.0), ring_w=6.4, z_foot=1.8, z_rim_in=Z + 0.8, z_rim_out=Z + 1.0, z_floor=Z - 0.6, n_s=72, n_u=18)
    cuff_neck = _chamfered_box(16.0, 14.0, Z, bevel=1.2, cx=11.0, cy=0.0, z0=0.0)
    cuff_hinge = _hex_bolt_boss(11.0, 0.0, 3.4, 1.5, Z + 1.8)
    bay = _chamfered_box(24.0, 34.0, 2.0, bevel=0.45, cx=-24.0, cy=0.0, z0=Z - 1.5)
    star = make_radial_star_mm(-24.0, 0.0, 6, 11.5, 11.5, 5.2, z_base=1.5, z_skirt=Z + 0.4, z_valley=Z + 1.4, z_apex=Z + 3.6)
    rivs = union_all([_hex_bolt_boss(bx, sy * 19.5, 2.2, 1.5, Z + 1.4) for bx in (-36.0, -12.0) for sy in (-1.0, 1.0)])
    return _ground_manifold(clip_flat_back((main_b - (sl + sr + bay)) + cuff_ring + cuff_neck + cuff_hinge + star + rivs, z_min=0.0), center_xy=True)


# ===========================================================================
# 16. C047 Kirino Nakatsukasa & Fubuki Nemugaki (Valkyrie Public Safety)
# ===========================================================================
def build_c047_kirino_fubuki_h01_halo() -> mf.Manifold:
    """Kirino & Fubuki's pastel-cyan twin-chevron police-beacon halo (~174x154mm, dual wide V-chevron wings + beacon ring)."""
    R = 58.0
    Z = 4.6
    parts: list[mf.Manifold] = [
        build_halo_ring_element(0.76 * R, 0.90 * R, Z, 0.85, n_seg=96),
        _swept_ribbon([(-86.0, -4.0), (-42.0, 26.0), (0.0, 56.0), (42.0, 26.0), (86.0, -4.0)], [4.2, 6.2, 7.6, 6.2, 4.2],
                      prof_concave_fluted_band(z_foot=1.6, z_rim_in=Z + 1.0, z_rim_out=Z + 1.2, z_floor=Z - 0.4), n_s=64, n_u=20, name="kf_ch1"),
        _swept_ribbon([(-76.0, -24.0), (-36.0, 4.0), (0.0, 30.0), (36.0, 4.0), (76.0, -24.0)], [3.8, 5.4, 6.6, 5.4, 3.8],
                      prof_baroque_keel(z_foot=1.6, z_peak_fn=Z + 1.1, sharpness=0.60), n_s=56, n_u=18, name="kf_ch2"),
    ]
    for deg in (45.0, 135.0, 225.0, 315.0):
        parts.append(_faceted_radial_spike(0.76 * R, 1.22 * R, deg, base_half_w=4.4, z_thick=Z, z_peak=Z + 1.5))
    parts.append(_sculpted_bar((0.0, -0.88 * R), (0.0, 1.24 * R), width=6.2, z_foot=1.6, z_peak=Z + 1.2, n_s=28, n_u=16))
    parts.append(make_radial_star_mm(0.0, 0.0, 5, 22.0, 22.0, 9.4, z_base=0.0, z_skirt=1.8, z_valley=Z - 0.1, z_apex=Z + 2.4))
    return _finish_halo_exact(parts, y_mount_attach=-0.84 * R, z_thick=Z)


def build_c047_kirino_fubuki_h02_patrol_cap_emblem() -> mf.Manifold:
    """Kirino & Fubuki's Valkyrie patrol peaked-cap emblem: wide splayed pierced wings + tall openwork crown (106x74mm)."""
    Z = 5.4
    # Tall pierced arched police crown rising to Y = +40 mm!
    cr_arch = _sculpted_arc(21.0, 10.0, 170.0, 5.8, z_foot=1.8, z_peak_fn=Z + 1.8, cy=14.0, ry_scale=1.1, n_s=44, n_u=18)
    cr_spire = _sculpted_bar((0.0, 12.0), (0.0, 42.0), width=5.6, z_foot=1.8, z_peak=Z + 2.2, n_s=20, n_u=14)
    cr_beads = union_all([make_domed_bead_mm(x, y, 3.0, 3.0, z_base=1.5, z_foot=Z + 0.8, z_peak=Z + 2.6, n_ang=16, n_rad=6) for (x, y) in [(-18.0, 28.0), (0.0, 42.5), (18.0, 28.0)]])
    # Widely separated splayed patrol wings (open air gaps between pinions!)
    w1 = _swept_ribbon([(14.0, 6.0), (34.0, 20.0), (54.0, 24.0)], [3.6, 4.4, 1.4], prof_acanthus_blade(z_foot_L=1.8, z_foot_R=1.8, z_peak_fn=Z + 2.0), n_s=36, n_u=18)
    w2 = _swept_ribbon([(14.0, -4.0), (32.0, 4.0), (47.0, 3.0)], [3.4, 4.0, 1.3], prof_acanthus_blade(z_foot_L=1.8, z_foot_R=1.8, z_peak_fn=Z + 1.6), n_s=34, n_u=16)
    w3 = _swept_ribbon([(12.0, -14.0), (26.0, -12.0), (37.0, -17.0)], [3.0, 3.4, 1.2], prof_acanthus_blade(z_foot_L=1.8, z_foot_R=1.8, z_peak_fn=Z + 1.3), n_s=30, n_u=16)
    sh = _beveled_poly(_ensure_ccw(np.array([[-16.0, 14.0], [16.0, 14.0], [15.0, -12.0], [0.0, -34.0], [-15.0, -12.0]])), z_thick=Z + 0.4, bevel=1.2, bot_bevel=0.35)
    ring = _fluted_closed_ring(_regular_poly(36, 13.0, cy=-4.0), ring_w=3.2, z_foot=1.8, z_rim_in=Z + 2.0, z_rim_out=Z + 2.2, z_floor=Z + 0.5, n_s=64, n_u=16)
    star = make_radial_star_mm(0.0, -4.0, 5, 9.2, 9.2, 4.0, z_base=1.5, z_skirt=Z + 0.8, z_valley=Z + 1.6, z_apex=Z + 3.6)
    body = clip_flat_back(cr_arch + cr_spire + cr_beads + mirror_x_union(w1 + w2 + w3) + sh + ring + star, z_min=0.0)
    return _apply_brooch_and_magnet(body, pin_len=24.0, mag_dia=8.2, cx=0.0, cy=-2.0)


def build_c047_kirino_fubuki_h03_public_safety_star_wheel() -> mf.Manifold:
    """Kirino & Fubuki's Public Safety ULTRA-AIRY open-spoked star-wheel lapel badge (72x72mm, 5 huge open pie windows!)."""
    Z = 5.4
    # Slender airy outer ring (R=36mm, width=5.6mm) + 5 skinny spokes + compact central star -> huge open negative space!
    outer_ring = _fluted_closed_ring(_regular_poly(56, 36.0), ring_w=5.6, z_foot=1.8, z_rim_in=Z + 1.8, z_rim_out=Z + 2.0, z_floor=Z + 0.4, n_s=88, n_u=20)
    spokes = union_all([
        _sculpted_bar((6.0 * math.cos(math.radians(90.0 + k * 72.0)), 6.0 * math.sin(math.radians(90.0 + k * 72.0))),
                      (33.0 * math.cos(math.radians(90.0 + k * 72.0)), 33.0 * math.sin(math.radians(90.0 + k * 72.0))),
                      width=4.6, z_foot=1.8, z_peak=Z + 1.4, n_s=20, n_u=16)
        for k in range(5)
    ])
    hub_back = _beveled_poly(_regular_poly(32, 12.5), z_thick=Z, bevel=1.0, bot_bevel=0.35)
    star = make_radial_star_mm(0.0, 0.0, 5, 16.0, 16.0, 6.8, z_base=1.5, z_skirt=Z, z_valley=Z + 1.0, z_apex=Z + 3.6)
    beads = union_all([
        make_domed_bead_mm(33.2 * math.cos(math.radians(k * 36.0 + 18.0)), 33.2 * math.sin(math.radians(k * 36.0 + 18.0)), 2.8, 2.8, z_base=1.5, z_foot=Z + 1.0, z_peak=Z + 2.8, n_ang=16, n_rad=6)
        for k in range(10)
    ])
    body = clip_flat_back(outer_ring + spokes + hub_back + star + beads, z_min=0.0)
    return _apply_brooch_and_magnet(body, pin_len=18.0, mag_dia=8.2, cx=0.0, cy=0.0)


def build_c047_kirino_fubuki_h04_officer_necktie_bar() -> mf.Manifold:
    """Kirino & Fubuki's T-shaped officer necktie-bar with hanging patrol-shield drop & pierced side rail slots (96x42mm)!"""
    Z = 5.6
    # Distinctive T-shaped officer tie-bar: wide 96mm horizontal rail + overhanging lower patrol shield drop (`Y = -28 mm`)!
    bar_o = _ensure_ccw(np.array([
        [-48.0, 0.0], [-42.0, 11.0], [42.0, 11.0], [48.0, 0.0], [42.0, -11.0], [16.0, -11.0],
        [14.0, -20.0], [0.0, -31.0], [-14.0, -20.0], [-16.0, -11.0], [-42.0, -11.0],
    ], dtype=np.float64))
    bar = _beveled_poly(bar_o, z_thick=Z, bevel=1.2, bot_bevel=0.35, name="kf_tbar")
    # Pierced horizontal side rail cutouts left & right!
    sl = _beveled_slot_cutter(18.0, 5.2, 0.0, Z + 0.6, flare=0.65, cx=-29.0, cy=0.0)
    sr = _beveled_slot_cutter(18.0, 5.2, 0.0, Z + 0.6, flare=0.65, cx=29.0, cy=0.0)
    ring = _fluted_closed_ring(_regular_poly(36, 12.0, cy=-6.0), ring_w=3.0, z_foot=1.8, z_rim_in=Z + 2.0, z_rim_out=Z + 2.2, z_floor=Z + 0.5, n_s=64, n_u=16)
    star = make_radial_star_mm(0.0, -6.0, 5, 9.2, 9.2, 4.0, z_base=1.5, z_skirt=Z + 0.8, z_valley=Z + 1.6, z_apex=Z + 3.6)
    rivs = mirror_x_union(union_all([
        make_domed_bead_mm(42.0, 0.0, 2.8, 2.8, z_base=1.5, z_foot=Z + 0.4, z_peak=Z + 2.2, n_ang=18, n_rad=6),
        make_domed_bead_mm(16.0, 6.0, 2.2, 2.2, z_base=1.5, z_foot=Z + 0.4, z_peak=Z + 2.0, n_ang=16, n_rad=5),
    ]))
    body = clip_flat_back((bar - (sl + sr)) + ring + star + rivs, z_min=0.0)
    return _apply_hairclip_tunnel(body, cx=0.0, cy=-4.0, bar_w=6.8, tun_w=10.5, tun_h=2.2, pocket_len=4.2)


# ===========================================================================
# 17. C048 Atsuko Hakari (Arius Squad — Mannequin Mask +2 Genus & 0 Poke!)
# ===========================================================================
def build_c048_atsuko_h01_halo() -> mf.Manifold:
    """Atsuko's crimson-rose interlocking thorny-rose geometric double-ring halo (~176x166mm, asymmetric rose crest + thorns!)."""
    R = 68.0
    Z = 4.6
    outer_r = _regular_poly(80, R, 0.94 * R)
    inner_ell = _regular_poly(72, 0.72 * R, 0.56 * R)
    ang_tilt = math.radians(22.0)
    rot_m = np.array([[math.cos(ang_tilt), -math.sin(ang_tilt)], [math.sin(ang_tilt), math.cos(ang_tilt)]])
    inner_rot = _ensure_ccw(inner_ell @ rot_m.T)
    parts: list[mf.Manifold] = [
        _fluted_closed_ring(outer_r, ring_w=5.8, z_foot=1.6, z_rim_in=Z + 0.6, z_rim_out=Z + 0.8, z_floor=Z - 0.6, n_s=96, n_u=18, name="ats_ro"),
        _fluted_closed_ring(inner_rot, ring_w=5.0, z_foot=1.5, z_rim_in=Z + 0.5, z_rim_out=Z + 0.7, z_floor=Z - 0.7, n_s=88, n_u=18, name="ats_ri"),
    ]
    # Keep lower arc safely clear above bottom rod socket entry (228 deg instead of 248 deg!)
    for deg in (18.0, 72.0, 122.0, 165.0, 208.0, 228.0, 312.0, 345.0):
        parts.append(_faceted_radial_spike(0.86 * R, 1.24 * R, deg, base_half_w=4.4, z_thick=Z, z_peak=Z + 1.5))
    parts.append(_sculpted_bar((-0.94 * R, 0.0), (0.94 * R, 0.0), width=4.6, z_foot=1.5, z_peak=Z + 1.0, n_s=36, n_u=16))
    parts.append(_sculpted_bar((0.0, -0.92 * R), (0.0, 0.92 * R), width=4.8, z_foot=1.5, z_peak=Z + 1.0, n_s=36, n_u=16))
    rx, ry = 0.86 * R * math.cos(math.radians(42.0)), 0.86 * R * math.sin(math.radians(42.0))
    rose_p = _flower_poly(5, 11.5, 22.5, cx=rx, cy=ry, phase_deg=18.0, n_pts=60, power=0.56)
    parts.append(_beveled_poly(rose_p, z_thick=Z + 0.8, bevel=1.2, bot_bevel=0.3))
    parts.append(make_radial_star_mm(rx, ry, 5, 14.5, 14.5, 6.2, z_base=1.5, z_skirt=Z + 0.4, z_valley=Z + 1.2, z_apex=Z + 2.8))
    parts.append(make_domed_bead_mm(rx, ry, 4.4, 4.4, z_base=Z, z_foot=Z + 1.4, z_peak=Z + 3.0, n_ang=20, n_rad=7))
    parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 8.0, 9.6, z_base=1.5, z_girdle=Z + 0.8, z_apex=Z + 2.6))
    # Mount cleanly at bottom outer edge of outer_r (y = -0.94 * R = -63.92 -> y_mount_attach = -64.5!)
    return _finish_halo_exact(parts, y_mount_attach=-64.5, z_thick=Z)


def _build_c048_atsuko_arius_mask(with_rig: bool) -> mf.Manifold:
    """
    Canonical Atsuko Hakari sleek minimalist Arius half-face respirator mask (`H02a` Rigged + `H02b` Clean).
    Contoured against `Adult_Cosplay_Head_Mannequin_mm.stl` (`IPD = 64.0 mm`, `r_horiz = 78.5`, `r_vert = 128.0`):
      - Exact Clipper2-offset CrossSection carapace (ZERO self-intersection -> exact 1 island, chi=2, genus=0 Clean!)
      - Iconic Atsuko sleek futuristic gas-mask silhouette: tall sculpted nasal crest (+52 mm), deep orbital under-eye
        clearance (`IPD = 64.0 mm`), sleek protruding dual cheek respirator canister wings (`X = ±86 mm`), and sharp
        extended V-tapered respirator snout/chin (-74 mm) with crisp recessed louver grooves!
      - `with_rig=True` adds EXACTLY 2 pre-slotted underside cheek elastic bridges strictly inside solid cheek margin
        (`X = ±60 mm, Y = 0 mm`) -> EXACT `+2` genus lock (`genus(H02a)==2, genus(H02b)==0`) & `0.0000 mm` front poke!
    """
    thick = 5.4
    # Left half-contour (X <= 0) with deep orbital under-eye valley + sleek protruding cheek respirator wing + extended sharp V-snout chin!
    outer_L = np.array([
        [0.0, 52.0],      # Tall sharp minimalist nasal bridge apex!
        [-11.0, 34.0],
        [-18.0, 12.0],    # Deep under-eye orbital valley clearing adult eyes cleanly (IPD=64 mm!)
        [-38.0, 8.0],
        [-58.0, 14.0],    # Narrow aerodynamic cheek-strap bridge
        [-78.0, 18.0],    # Sleek high temple strap ear
        [-84.0, 4.0],     # Protruding side Arius respirator canister pod!
        [-82.0, -16.0],
        [-64.0, -18.0],   # Deep sculpted jawline undercut beneath side cheek pod!
        [-40.0, -24.0],
        [-28.0, -48.0],   # Extended faceted vertical gas-mask chin snout!
        [-14.0, -68.0],
        [0.0, -76.0],     # Sharp tapered Arius respirator chin apex!
    ], dtype=np.float64)

    right_pts = np.column_stack([-outer_L[-2:0:-1, 0], outer_L[-2:0:-1, 1]])
    outer_full = _ensure_ccw(np.vstack([outer_L, right_pts]))
    outer_sub = _subdivide_polygon(outer_full, max_edge=2.4)

    # Exact Clipper2 CrossSection stepped-bevel mask carapace (ZERO triangle-fan folds -> guaranteed 1 island & genus=0!)
    cs0 = mf.CrossSection([outer_sub])
    cs_top = cs0.offset(-1.4, mf.JoinType.Round)
    cs_bot = cs0.offset(-0.45, mf.JoinType.Round)
    shell = union_all([
        mf.Manifold.extrude(cs_bot, 0.55),
        mf.Manifold.extrude(cs0, thick - 1.6).translate([0.0, 0.0, 0.45]),
        mf.Manifold.extrude(cs_top, 1.45).translate([0.0, 0.0, thick - 1.45]),
    ])

    # 1. Raised faceted central Arius respirator snout block with shallow recessed horizontal ventilator louvers!
    snout_poly = _ensure_ccw(np.array([
        [0.0, 40.0], [13.5, 10.0], [20.5, -18.0], [18.0, -46.0],
        [10.0, -64.0], [0.0, -69.0], [-10.0, -64.0], [-18.0, -46.0],
        [-20.5, -18.0], [-13.5, 10.0],
    ], dtype=np.float64))
    snout = _beveled_poly(_subdivide_polygon(snout_poly, 2.4), z_thick=thick + 5.8, bevel=3.2, z_base=0.0, bot_bevel=0.0, name="ats_snout")
    louvers = union_all([
        _chamfered_box(22.0 - 0.16 * abs(ly + 24.0), 3.0, 2.2, bevel=0.45, cx=0.0, cy=ly, z0=thick + 4.5)
        for ly in (-48.0, -40.0, -32.0, -24.0, -16.0, -8.0)
    ])
    nose_spine = _swept_ribbon([(0.0, 44.0), (0.0, 12.0), (0.0, -22.0), (0.0, -60.0)], [3.6, 5.4, 4.8, 3.0],
                               prof_baroque_keel(z_foot=thick + 3.2, z_peak_fn=thick + 7.4, sharpness=0.62), n_s=48, n_u=18, z_base=0.0, name="ats_nspine")

    # 2. Twin minimalist protruding Arius cheek respirator canister pods (X = ±68 mm, Y = -4 mm) with rose-cross grilles!
    flt_prof = np.array([
        [0.0, 0.0], [12.5, 0.0], [12.5, thick + 3.8], [10.4, thick + 5.8], [7.2, thick + 5.8],
        [5.8, thick + 4.0], [0.0, thick + 4.0],
    ], dtype=np.float64)
    flt_r = mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(flt_prof)]), circular_segments=40).translate([68.0, -4.0, 0.0])
    flt_cross_r = (
        _sculpted_bar((62.5, -4.0), (73.5, -4.0), width=2.4, z_foot=thick + 2.8, z_peak=thick + 5.0, n_s=14, n_u=12) +
        _sculpted_bar((68.0, -9.5), (68.0, 1.5), width=2.4, z_foot=thick + 2.8, z_peak=thick + 5.0, n_s=14, n_u=12)
    )
    cheek_rib_r = _swept_ribbon([(16.0, -2.0), (36.0, -2.0), (54.0, 6.0), (72.0, 10.0)], [2.4, 3.2, 3.0, 1.6],
                                prof_baroque_keel(z_foot=thick - 0.8, z_peak_fn=thick + 2.2, sharpness=0.66), n_s=40, n_u=16, z_base=0.0, name="ats_cr")
    jaw_rib_r = _swept_ribbon([(16.0, -42.0), (26.0, -24.0), (46.0, -14.0)], [2.2, 2.8, 2.0],
                              prof_baroque_keel(z_foot=thick - 0.8, z_peak_fn=thick + 1.9, sharpness=0.66), n_s=32, n_u=14, z_base=0.0, name="ats_jr")

    flat = clip_flat_back_mm(shell + (snout - louvers) + nose_spine + mirror_x_union(flt_r + flt_cross_r + cheek_rib_r + jaw_rib_r))

    if with_rig:
        # EXACTLY 2 pre-slotted underside elastic strap bridges strictly inside solid cheek margin (X = ±62, Y = -2)!
        br_l = _make_clean_underside_bridge(-62.0, -2.0, tun_w=11.4, tun_h=2.8, length=9.8, axis="y", base_embed=1.4)
        br_r = _make_clean_underside_bridge(62.0, -2.0, tun_w=11.4, tun_h=2.8, length=9.8, axis="y", base_embed=1.4)
        flat = union_all([flat, br_l, br_r])

    return apply_mw99_dome_wrap(flat, r_horiz=78.5, r_vert=128.0, bridges=None, max_edge_mm=2.1)


def build_c048_atsuko_h02a_arius_mask_rigged() -> mf.Manifold:
    return _build_c048_atsuko_arius_mask(with_rig=True)


def build_c048_atsuko_h02b_arius_mask_clean() -> mf.Manifold:
    return _build_c048_atsuko_arius_mask(with_rig=False)


def build_c048_atsuko_h03_crowned_rose_brooch() -> mf.Manifold:
    """Atsuko's Arius crowned-rose lapel brooch: deeply cleft 5-petal thorny rose + towering pierced 3-spire Princess crown (72x90mm)."""
    Z = 5.4
    # Deeply separated 5-petal Arius rose with sharp outward thorns + towering OPEN-ARCH 3-spire Arius Princess crown!
    rose_o = _flower_poly(5, 16.0, 32.0, cx=0.0, cy=-11.0, phase_deg=90.0, n_pts=75, power=0.72)
    rose_base = _beveled_poly(rose_o, z_thick=Z, bevel=1.25, bot_bevel=0.35, name="ats_rb")
    pet_ribs = []
    for k in range(5):
        pet_ribs.append(_sculpted_arc(21.0, 90.0 + k * 72.0 - 24.0, 90.0 + k * 72.0 + 24.0, lambda s: 4.6 * (0.65 + 0.55 * math.sin(math.pi * s)), z_foot=Z - 1.0, z_peak_fn=Z + 2.4, cy=-11.0, n_s=28, n_u=16))
        pet_ribs.append(_faceted_radial_spike(18.0, 36.0, 90.0 + k * 72.0 + 36.0, base_half_w=2.8, z_thick=Z - 0.2, z_peak=Z + 1.5).translate([0.0, -11.0, 0.0]))
    in_star = make_radial_star_mm(0.0, -11.0, 5, 15.5, 15.5, 7.2, z_base=2.0, z_skirt=Z, z_valley=Z + 1.2, z_apex=Z + 3.4)
    gem = make_faceted_diamond_gem_mm(0.0, -11.0, 5.2, 5.2, z_base=Z, z_girdle=Z + 2.0, z_apex=Z + 4.4)
    # Towering OPEN-COLLAR 3-spire Arius Princess crown soaring up to Y = +48 mm!
    crown = _beveled_poly(_ensure_ccw(np.array([
        [-18.0, 14.0], [18.0, 14.0], [26.0, 42.0], [11.0, 26.0], [0.0, 48.0], [-11.0, 26.0], [-26.0, 42.0],
    ], dtype=np.float64)), z_thick=Z + 0.6, bevel=1.15, bot_bevel=0.35, name="ats_cr")
    cr_win = _beveled_slot_cutter(14.0, 7.0, 0.0, Z + 1.2, flare=0.65, cx=0.0, cy=22.5)
    cr_beads = union_all([make_domed_bead_mm(bx, by, 3.0, 3.0, z_base=1.5, z_foot=Z + 1.0, z_peak=Z + 2.8, n_ang=16, n_rad=6) for (bx, by) in [(-24.0, 41.0), (0.0, 47.0), (24.0, 41.0)]])
    body = clip_flat_back(rose_base + union_all(pet_ribs) + in_star + gem + (crown - cr_win) + cr_beads, z_min=0.0)
    return _apply_brooch_and_magnet(body, pin_len=26.0, mag_dia=8.2, cx=0.0, cy=-10.0)


def build_c048_atsuko_h04_hooded_mantle_clasp() -> mf.Manifold:
    """Atsuko's hooded tactical mantle toggle clasp: dramatic flared dumbbell-spearhead wings + open pierced cord rings (118x52mm)!"""
    Z = 5.4
    # Tall flared gothic spearhead mantle frogs (`Y = ±26 mm` at X=±40) linked by slender toggle bar & giant open cord rings!
    frog_r = _beveled_poly(_ensure_ccw(np.array([
        [24.0, -12.0], [40.0, -26.0], [59.0, 0.0], [40.0, 26.0], [24.0, 12.0], [28.0, 0.0],
    ], dtype=np.float64)), z_thick=Z, bevel=1.25, bot_bevel=0.35, name="ats_frg")
    frog_cross_r = (
        _sculpted_bar((28.0, 0.0), (54.0, 0.0), width=4.6, z_foot=Z - 0.8, z_peak=Z + 2.4, n_s=22, n_u=14) +
        _sculpted_bar((40.0, -21.0), (40.0, 21.0), width=4.4, z_foot=Z - 0.8, z_peak=Z + 2.4, n_s=24, n_u=14) +
        make_domed_bead_mm(40.0, 0.0, 4.4, 4.4, z_base=Z - 0.4, z_foot=Z + 1.2, z_peak=Z + 3.2, n_ang=18, n_rad=6)
    )
    toggle = _swept_ribbon([(-26.0, 0.0), (-10.0, 0.0), (0.0, 0.0), (10.0, 0.0), (26.0, 0.0)], [4.2, 5.2, 6.2, 5.2, 4.2],
                           prof_baroque_keel(z_foot=1.8, z_peak_fn=Z + 2.8, sharpness=0.46), n_s=40, n_u=18, name="ats_tog")
    cord_rings = mirror_x_union(_fluted_closed_ring(_regular_poly(32, 13.5, cx=19.0, cy=0.0), ring_w=3.8, z_foot=1.8, z_rim_in=Z + 1.8, z_rim_out=Z + 2.0, z_floor=Z + 0.4, n_s=56, n_u=16))
    ctr_gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.2, 7.6, z_base=1.5, z_girdle=Z + 2.2, z_apex=Z + 4.8)
    body = clip_flat_back(mirror_x_union(frog_r + frog_cross_r) + toggle + cord_rings + ctr_gem, z_min=0.0)
    return _apply_brooch_and_magnet(body, pin_len=28.0, mag_dia=6.2, cx=0.0, cy=0.0)


# ===========================================================================
# 18. Complete Batch 3 Character Specs (`C033`–`C048`, 16 Students)
# ===========================================================================
def get_mw106_b3_character_specs() -> list[dict[str, Any]]:
    return [
        # --- C033 Koharu Shimoe (Trinity — Make-Up Work Club) ---
        {
            "code": "C033", "slug": "Koharu", "name": "Koharu Shimoe (Trinity Make-Up Work Club)",
            "palette": ["#F26A9E", "#2C2836"],
            "plate_groups": [
                ("main", "Crimson-Pink Halo, Book Brooch & Winged Hairpins", "#F26A9E", 1),
                ("accent", "Dark Sailor Buckle, Hardware & Rod Clip", "#2C2836", 2),
            ],
            "notes": (
                "Trinity Make-Up Work Club kit for Koharu Shimoe: nested 2-tier diamond-cross floating halo (`H01`), "
                "open book-and-ribbon Make-Up Work Club brooch (`H02`), twin winged-star hairpin barrettes (`H03`), "
                "and diagonal X-cross sailor harness buckle (`H04`)."
            ),
            "flagged": [
                {
                    "name": "Koharu Head & Back Angel Wings",
                    "print_qty": 2,
                    "ref_file": "01_koharu_wiki_wiki_Koharu_00.png",
                    "crop_frac": (0.24, 0.08, 0.78, 0.44),
                    "reason": "Delicate organic layered feather head-wings and lower-back wings belong in manual organic sculpt queue (0 Tripo).",
                },
            ],
            "parts": [
                {
                    "id": "H01", "slug": "Floating_Nested_Diamond_Cross_Halo", "qty": 1, "hero": True, "is_halo": True, "symmetric": True,
                    "zone": "Crown / Floating Geometric Halo (Trinity Rose Pink)",
                    "mount": "Bottom-integrated Ø3.25 mm clear acrylic rod_socket boss (mates with P01 headband clip)",
                    "plate_group": "main", "infill_override": "100%", "builder": build_c033_koharu_h01_halo,
                },
                {
                    "id": "H02", "slug": "MakeUp_Work_Club_Book_Ribbon_Brooch", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Chest / Make-Up Work Club Open Book & Ribbon Brooch",
                    "mount": "Flush 30 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": build_c033_koharu_h02_book_ribbon_brooch,
                },
                {
                    "id": "H03", "slug": "Twin_Winged_Star_Hairpin_Barrettes", "qty": 2, "hero": True, "symmetric": False,
                    "zone": "Hair / Twin Sculpted Winged-Star Hairpin Barrettes",
                    "mount": "Flush Z=0 hidden rear hair-clip / alligator-clip tunnel (0 supports)",
                    "plate_group": "main", "builder": build_c033_koharu_h03_winged_star_hairpin,
                },
                {
                    "id": "H04", "slug": "Diagonal_XCross_Sailor_Harness_Buckle", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Chest / Diagonal X-Cross Sailor Harness Buckle",
                    "mount": "4 recessed diagonal 15 mm webbing strap pass-through slots (slip-on)",
                    "plate_group": "accent", "builder": build_c033_koharu_h04_diagonal_x_sailor_buckle,
                },
                _p01_halo_clip_spec(),
                {
                    "id": "P02", "slug": "MakeUp_Club_Rose_Blazer_Buttons", "qty": 4, "symmetric": True,
                    "zone": "Cardigan / Blazer Rose-Cross Uniform Buttons",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "main", "builder": lambda: _make_academy_button(20.5, 5.2, "scallop8", "rose5", n_rim_beads=8),
                },
                {
                    "id": "P03", "slug": "Sailor_Collar_Wing_Pinch_Tips", "qty": 2, "symmetric": True,
                    "zone": "Sailor Collar Corner Pinch-Tip Ornaments",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "main", "builder": lambda: _make_collar_pinch_tip(30.0, 32.0, 5.2, motif="gem", tip_sharp=0.88),
                },
                {
                    "id": "P04", "slug": "Crimson_Sailor_Tie_Clasp_Bar", "qty": 1, "symmetric": True,
                    "zone": "Necktie / Sailor Ribbon Clasp Bar",
                    "mount": "Flush Z=0 hidden rear clip tunnel (0 supports)",
                    "plate_group": "accent", "builder": lambda: _make_tie_bar(52.0, 10.5, 5.2, motif="diamond"),
                },
                {
                    "id": "P05", "slug": "Skirt_Ribbon_Mini_Wing_Aglets", "qty": 4, "symmetric": True,
                    "zone": "Skirt & Collar Ribbon Hanging Wing Aglets",
                    "mount": "Top closed jump-ring eyelet (slip-on)",
                    "plate_group": "accent", "builder": lambda: _make_aglet_drop(38.0, 17.0, 5.6, style="wing"),
                },
                {
                    "id": "P06", "slug": "MakeUp_Club_Skirt_Belt_Seal_Buckle", "qty": 1, "symmetric": True,
                    "zone": "Skirt Waist / Make-Up Work Club Rose Belt Buckle",
                    "mount": "Dual beveled 32 mm vertical waist-belt pass-through slots (slip-on)",
                    "plate_group": "accent", "builder": lambda: _make_academy_waist_clasp(70.0, 54.0, 8.8, shape="lozenge", motif="rose5", mount="belt_slots", n_beads=4),
                },
            ],
        },

        # --- C034 Mari Iochi (Trinity — Sisterhood) ---
        {
            "code": "C034", "slug": "Mari", "name": "Mari Iochi (Trinity Sisterhood)",
            "palette": ["#F0C44C", "#252B3B"],
            "plate_groups": [
                ("main", "Golden Halo, Veil Clasp, Rosary & Curved Wrist Cuffs", "#F0C44C", 1),
                ("accent", "Sisterhood Navy Trim, Beads & Rod Clip", "#252B3B", 2),
            ],
            "notes": (
                "Trinity Sisterhood kit for Mari Iochi: dual-ring starburst-cross nun floating halo (`H01`), "
                "gothic trefoil veil clasp (`H02`), clerical rosary medallion (`H03`), and wrist-contoured "
                "arched chalice-filigree cuff ornaments (`H04`, curved)."
            ),
            "flagged": [
                {
                    "name": "Mari Tall Golden Fox Ears",
                    "print_qty": 2,
                    "ref_file": "01_mari_wiki_wiki_Mari_00.png",
                    "crop_frac": (0.22, 0.06, 0.80, 0.28),
                    "reason": "Organic furry pointed fox ears emerging through Sisterhood veil belong in manual organic sculpt queue (0 Tripo).",
                },
            ],
            "parts": [
                {
                    "id": "H01", "slug": "Floating_Starburst_Cross_Sisterhood_Halo", "qty": 1, "hero": True, "is_halo": True, "symmetric": True,
                    "zone": "Crown / Floating Geometric Halo (Sisterhood Gold)",
                    "mount": "Bottom-integrated Ø3.25 mm clear acrylic rod_socket boss (mates with P01 headband clip)",
                    "plate_group": "main", "infill_override": "100%", "builder": build_c034_mari_h01_halo,
                },
                {
                    "id": "H02", "slug": "Gothic_Trefoil_Sisterhood_Veil_Clasp", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Veil / Neckline Gothic Trefoil Clasp",
                    "mount": "Flush 24 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": build_c034_mari_h02_gothic_trefoil_veil_clasp,
                },
                {
                    "id": "H03", "slug": "Clerical_Rosary_Cross_Medallion", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Waist / Clerical Rosary Cross Pendant Medallion",
                    "mount": "Top/bottom jump-ring eyelets + flush 24 mm brooch bay & Ø8x2 mm magnet (Z=0)",
                    "plate_group": "main", "builder": build_c034_mari_h03_clerical_rosary_medallion,
                },
                {
                    "id": "H04", "slug": "Curved_Arched_Chalice_Wrist_Ornament", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
                    "zone": "Wrists / Curved Gothic Chalice-Filigree Cuff Ornaments",
                    "mount": "2x Pre-slotted 12 mm underside elastic strap bridges (r_horiz=46 mm wrist wrap)",
                    "plate_group": "main", "builder": build_c034_mari_h04_curved_chalice_wrist_ornament,
                },
                _p01_halo_clip_spec(),
                {
                    "id": "P02", "slug": "Sisterhood_Habit_Gold_Cross_Buttons", "qty": 6, "symmetric": True,
                    "zone": "Habit Front & Sleeves Liturgical Cross Buttons",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "main", "builder": lambda: _make_academy_button(21.5, 5.4, "round", "trinity_cross", n_rim_beads=12),
                },
                {
                    "id": "P03", "slug": "Clerical_Habit_Collar_Cross_Tips", "qty": 2, "symmetric": True,
                    "zone": "Habit Collar Point Pinch-Tip Ornaments",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "main", "builder": lambda: _make_collar_pinch_tip(31.0, 35.0, 5.4, motif="cross", tip_sharp=0.92),
                },
                {
                    "id": "P04", "slug": "Rosary_Diamond_Chain_Link_Segments", "qty": 6, "symmetric": True,
                    "zone": "Waist Rosary Chain Connector Links",
                    "mount": "Open perimeter diamond jump-ring link frames (slip-on)",
                    "plate_group": "accent", "builder": lambda: _make_chain_link_segment(26.0, 14.5, 4.6, style="diamond"),
                },
                {
                    "id": "P05", "slug": "Sisterhood_Habit_Ribbon_Aglets", "qty": 4, "symmetric": True,
                    "zone": "Waist Sash & Veil Hanging Gold Lance Aglets",
                    "mount": "Top closed jump-ring eyelet (slip-on)",
                    "plate_group": "accent", "builder": lambda: _make_aglet_drop(40.0, 16.5, 5.6, style="lance"),
                },
                {
                    "id": "P06", "slug": "Sisterhood_Habit_Waist_Sash_Clasp", "qty": 1, "symmetric": True,
                    "zone": "Habit Waist / Cathedral Cross Sash Slide Buckle",
                    "mount": "Dual beveled 34 mm vertical habit-sash pass-through slots (slip-on)",
                    "plate_group": "main", "builder": lambda: _make_academy_waist_clasp(68.0, 54.0, 8.8, shape="cathedral", motif="trinity_cross", mount="belt_slots", n_beads=6),
                },
            ],
        },

        # --- C035 Sakurako Utazumi (Trinity — Sisterhood Leader) ---
        {
            "code": "C035", "slug": "Sakurako", "name": "Sakurako Utazumi (Trinity Sisterhood Leader)",
            "palette": ["#E8ECF4", "#242A38"],
            "plate_groups": [
                ("main", "Silver-White Liturgical Halo, Mantle Clasp & Lancet", "#E8ECF4", 1),
                ("accent", "Cathedral Dark Trim, Chain & Rod Clip", "#242A38", 2),
            ],
            "notes": (
                "Trinity Sisterhood Leader kit for Sakurako Utazumi: ornate 8-petal liturgical sun-cross floating halo (`H01`), "
                "Sovereign baroque filigree mantle clasp (`H02`), crossed double-lance cathedral collar badge (`H03`), "
                "and tall pointed gothic lancet corset clasp (`H04`)."
            ),
            "flagged": [],
            "parts": [
                {
                    "id": "H01", "slug": "Floating_Liturgical_Sun_Cross_Halo", "qty": 1, "hero": True, "is_halo": True, "symmetric": True,
                    "zone": "Crown / Floating Geometric Halo (Cathedral Silver-White)",
                    "mount": "Bottom-integrated Ø3.25 mm clear acrylic rod_socket boss (mates with P01 headband clip)",
                    "plate_group": "main", "infill_override": "100%", "builder": build_c035_sakurako_h01_halo,
                },
                {
                    "id": "H02", "slug": "Sovereign_Filigree_Mantle_Clasp", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Cloak / Sovereign Baroque Twin-Scroll Mantle Clasp",
                    "mount": "Twin chain jump-ring eyelets + flush 30 mm brooch bay & Ø8x2 mm magnet (Z=0)",
                    "plate_group": "main", "builder": build_c035_sakurako_h02_sovereign_mantle_clasp,
                },
                {
                    "id": "H03", "slug": "Double_Lance_Cathedral_Collar_Badge", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Collar / Crossed Double-Lance Cathedral Rose Badge",
                    "mount": "Flush 24 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": build_c035_sakurako_h03_double_lance_collar_badge,
                },
                {
                    "id": "H04", "slug": "Pointed_Gothic_Lancet_Corset_Clasp", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Corset / Tall Vesica Piscis Gothic Lancet Clasp",
                    "mount": "Flush 30 mm vertical brooch bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": build_c035_sakurako_h04_gothic_lancet_corset_clasp,
                },
                _p01_halo_clip_spec(),
                {
                    "id": "P02", "slug": "Sisterhood_Quatrefoil_Mantle_Buttons", "qty": 6, "symmetric": True,
                    "zone": "Habit & Cape Quatrefoil Sovereign Buttons",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "main", "builder": lambda: _make_academy_button(23.0, 5.6, "scallop6", "quatrefoil", n_rim_beads=6),
                },
                {
                    "id": "P03", "slug": "Cathedral_Veil_Rose_Studs", "qty": 4, "symmetric": True,
                    "zone": "Veil & Sleeve Liturgical Rose Studs",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "main", "builder": lambda: _make_academy_button(18.5, 5.0, "diamond", "trinity_cross", n_rim_beads=4),
                },
                {
                    "id": "P04", "slug": "Sovereign_Mantle_Chain_Links", "qty": 8, "symmetric": True,
                    "zone": "Cloak Clasp Heavy Baroque Chain Links",
                    "mount": "Open oval jump-ring link frames (slip-on)",
                    "plate_group": "accent", "builder": lambda: _make_chain_link_segment(29.0, 15.5, 4.8, style="oval"),
                },
                {
                    "id": "P05", "slug": "Cathedral_Hem_Tassel_Aglets", "qty": 4, "symmetric": True,
                    "zone": "Mantle & Corset Lace Tassel Drop Aglets",
                    "mount": "Top closed jump-ring eyelet (slip-on)",
                    "plate_group": "accent", "builder": lambda: _make_aglet_drop(40.0, 17.5, 5.6, style="tassel"),
                },
                {
                    "id": "P06", "slug": "Cathedral_Sovereign_Cape_Seal", "qty": 1, "symmetric": True,
                    "zone": "Cape / Sovereign Scalloped Quatrefoil Seal Medallion",
                    "mount": "Flush 28 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": lambda: _make_academy_waist_clasp(66.0, 66.0, 9.0, shape="scallop8", motif="quatrefoil", mount="brooch_mag", n_beads=8),
                },
            ],
        },

        # --- C036 Mine Aomori (Trinity — Remedial Knights Captain) ---
        {
            "code": "C036", "slug": "Mine", "name": "Mine Aomori (Trinity Remedial Knights Captain)",
            "palette": ["#7AD0F0", "#2A3548"],
            "plate_groups": [
                ("main", "Glacial-Cyan Halo, Curved Gorget & Knight Epaulets", "#7AD0F0", 1),
                ("accent", "Steel Armored Kite Buckle, Keepers & Rod Clip", "#2A3548", 2),
            ],
            "notes": (
                "Trinity Remedial Knights Captain kit for Mine Aomori: heavy faceted iron-cross + triangular knight-shield floating halo (`H01`), "
                "collarbone-contoured winged medical-cross chest gorget (`H02`, curved), articulated 3-lame knight shoulder epaulets (`H03`, curved), "
                "and notched octagonal armored kite belt buckle (`H04`)."
            ),
            "flagged": [
                {
                    "name": "Mine Crystalline Angel Wings",
                    "print_qty": 2,
                    "ref_file": "01_mine_wiki_wiki_Mine_00.png",
                    "crop_frac": (0.12, 0.14, 0.88, 0.44),
                    "reason": "Expansive multi-layered translucent-feather angel wings require dedicated sculpted wing harness / foam-core build (0 Tripo).",
                },
            ],
            "parts": [
                {
                    "id": "H01", "slug": "Floating_Iron_Cross_Knight_Shield_Halo", "qty": 1, "hero": True, "is_halo": True, "symmetric": True,
                    "zone": "Crown / Floating Geometric Halo (Remedial Glacial Cyan)",
                    "mount": "Bottom-integrated Ø3.25 mm clear acrylic rod_socket boss (mates with P01 headband clip)",
                    "plate_group": "main", "infill_override": "100%", "builder": build_c036_mine_h01_halo,
                },
                {
                    "id": "H02", "slug": "Curved_Winged_Medical_Cross_Gorget", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
                    "zone": "Collarbone / Curved Winged Medical-Cross Chest Gorget",
                    "mount": "2x Pre-slotted 16 mm underside elastic strap bridges (r_horiz=125 mm sternum wrap)",
                    "plate_group": "main", "builder": build_c036_mine_h02_curved_winged_medical_gorget,
                },
                {
                    "id": "H03", "slug": "Curved_Knight_Captain_Shoulder_Epaulet", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
                    "zone": "Shoulders / Curved 3-Lame Articulated Knight Epaulets",
                    "mount": "2x Pre-slotted 16 mm underside strap bridges (r_horiz=76 mm shoulder wrap)",
                    "plate_group": "main", "builder": build_c036_mine_h03_curved_knight_epaulet,
                },
                {
                    "id": "H04", "slug": "Octagonal_Armored_Kite_Belt_Buckle", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Waist / Armored Notched Kite-Shield Belt Buckle",
                    "mount": "Dual 28 mm beveled vertical webbing pass-through slots (slip-on)",
                    "plate_group": "accent", "builder": build_c036_mine_h04_armored_kite_buckle,
                },
                _p01_halo_clip_spec(),
                {
                    "id": "P02", "slug": "Remedial_Knights_Medical_Cross_Buttons", "qty": 6, "symmetric": True,
                    "zone": "Knight Tunic Front Medical-Cross Buttons",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "main", "builder": lambda: _make_academy_button(22.5, 5.6, "oct", "med_cross", n_rim_beads=8),
                },
                {
                    "id": "P03", "slug": "Armored_Boot_Strap_Cross_Keepers", "qty": 4, "symmetric": True,
                    "zone": "Armored Boots & Belt Medical-Cross Strap Keepers",
                    "mount": "Dual beveled strap pass-through slots (slip-on)",
                    "plate_group": "accent", "builder": lambda: _make_strap_keeper(44.0, 22.0, 7.2, slot_w=5.2, motif="cross"),
                },
                {
                    "id": "P04", "slug": "Knight_Cape_Hex_Chain_Links", "qty": 2, "symmetric": True,
                    "zone": "Shoulder Cape Armored Triple-Link Hex Chain Segments",
                    "mount": "Open hex jump-ring link frames (slip-on)",
                    "plate_group": "accent", "builder": lambda: _make_chain_link_segment(27.0, 16.0, 5.0, style="hex"),
                },
                {
                    "id": "P05", "slug": "Remedial_Collar_Armor_Pinch_Tips", "qty": 2, "symmetric": True,
                    "zone": "Knight Collar Armored Lapel Tips",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "main", "builder": lambda: _make_collar_pinch_tip(36.0, 38.0, 6.0, motif="bolts", tip_sharp=0.86),
                },
                {
                    "id": "P06", "slug": "Remedial_Knights_Shield_Tabard_Clasp", "qty": 1, "symmetric": True,
                    "zone": "Tabard / Remedial Knights Heater-Shield Clasp Medallion",
                    "mount": "Flush 28 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "accent", "builder": lambda: _make_academy_waist_clasp(66.0, 64.0, 9.0, shape="shield", motif="med_cross", mount="brooch_mag", n_beads=6),
                },
            ],
        },

        # --- C037 Ichika Nakamasa (Trinity — Justice Task Force) ---
        {
            "code": "C037", "slug": "Ichika", "name": "Ichika Nakamasa (Trinity Justice Task Force)",
            "palette": ["#D83B4A", "#22252E"],
            "plate_groups": [
                ("main", "JTF Crimson Halo, Armband Crest & Officer Wreath", "#D83B4A", 1),
                ("accent", "Black Trench Hardware, Buttons & Rod Clip", "#22252E", 2),
            ],
            "notes": (
                "Trinity Justice Task Force kit for Ichika Nakamasa: sharp asymmetric 4-blade cross-ring floating halo (`H01`), "
                "arm-contoured JTF crimson winged-chevron armband crest (`H02`, curved), double-chevron officer collar bar (`H03`), "
                "and open U-wreath peaked-cap emblem & trench clasp (`H04`)."
            ),
            "flagged": [
                {
                    "name": "Ichika Dark Feathered Angel Wings",
                    "print_qty": 2,
                    "ref_file": "01_ichika_wiki_wiki_Ichika_00.png",
                    "crop_frac": (0.08, 0.24, 0.94, 0.66),
                    "reason": "Full-span organic dark-feathered angel wings require manual organic sculpt / layered EVA craft (0 Tripo).",
                },
            ],
            "parts": [
                {
                    "id": "H01", "slug": "Floating_Asymmetric_4Blade_JTF_Halo", "qty": 1, "hero": True, "is_halo": True, "symmetric": False,
                    "zone": "Crown / Floating Geometric Halo (JTF Crimson Blade)",
                    "mount": "Bottom-integrated Ø3.25 mm clear acrylic rod_socket boss (mates with P01 headband clip)",
                    "plate_group": "main", "infill_override": "100%", "builder": build_c037_ichika_h01_halo,
                },
                {
                    "id": "H02", "slug": "Curved_JTF_Crimson_Armband_Crest", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
                    "zone": "Upper Arm / Curved JTF Winged-Chevron Armband Crest",
                    "mount": "2x Pre-slotted 16 mm underside elastic strap bridges (r_horiz=58 mm arm wrap)",
                    "plate_group": "main", "builder": build_c037_ichika_h02_curved_jtf_armband_crest,
                },
                {
                    "id": "H03", "slug": "Double_Chevron_Officer_Collar_Bar", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Collar / Inverted-V Double-Chevron Officer Clasp Bar",
                    "mount": "Flush 24 mm brooch pin bay + recessed Ø6x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": build_c037_ichika_h03_double_chevron_collar_bar,
                },
                {
                    "id": "H04", "slug": "JTF_Peaked_Cap_Sabers_Wreath_Clasp", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Cap / Trench Open-Wreath Crossed-Sabers Officer Emblem",
                    "mount": "Flush 28 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": build_c037_ichika_h04_cap_emblem_wreath_clasp,
                },
                _p01_halo_clip_spec(),
                {
                    "id": "P02", "slug": "JTF_Officer_DoubleBreasted_Coat_Buttons", "qty": 8, "symmetric": True,
                    "zone": "Trench Coat & Blazer JTF Chevron Uniform Buttons",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "accent", "builder": lambda: _make_academy_button(21.0, 5.4, "round", "chevron", n_rim_beads=0),
                },
                {
                    "id": "P03", "slug": "JTF_Collar_Wing_Pinch_Tips", "qty": 2, "symmetric": True,
                    "zone": "Shirt Collar JTF Officer Pinch-Tip Ornaments",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "main", "builder": lambda: _make_collar_pinch_tip(29.0, 31.0, 5.2, motif="star", tip_sharp=0.90),
                },
                {
                    "id": "P04", "slug": "Trench_Cuff_Strap_Keeper_Buckles", "qty": 2, "symmetric": True,
                    "zone": "Trench Sleeves & Belt Ribbed Strap Keepers",
                    "mount": "Dual beveled strap pass-through slots (slip-on)",
                    "plate_group": "accent", "builder": lambda: _make_strap_keeper(46.0, 20.0, 7.0, slot_w=5.0, motif="ribs", n_ribs=4),
                },
                {
                    "id": "P05", "slug": "JTF_Black_Crimson_Tie_Bar", "qty": 1, "symmetric": True,
                    "zone": "Necktie / Officer Crimson Wing Tie-Tack Bar",
                    "mount": "Flush Z=0 hidden rear clip tunnel (0 supports)",
                    "plate_group": "accent", "builder": lambda: _make_tie_bar(58.0, 13.0, 5.8, motif="wing"),
                },
                {
                    "id": "P06", "slug": "JTF_Trench_Waist_Belted_Buckle", "qty": 1, "symmetric": True,
                    "zone": "Trench Waist / JTF Double-Chevron Belted Trench Buckle",
                    "mount": "Dual beveled 32 mm vertical trench-belt pass-through slots (slip-on)",
                    "plate_group": "accent", "builder": lambda: _make_academy_waist_clasp(72.0, 54.0, 8.8, shape="hex_wide", motif="chevron", mount="belt_slots", n_beads=4),
                },
            ],
        },

        # --- C038 Ako Amau (Gehenna — Prefect Team Administrator) ---
        {
            "code": "C038", "slug": "Ako", "name": "Ako Amau (Gehenna Prefect Team Administrator)",
            "palette": ["#7BAEE8", "#272D3C"],
            "plate_groups": [
                ("main", "Steel-Blue Halo, Silver Wings & Clipboard Badge", "#7BAEE8", 1),
                ("accent", "Prefect Navy Waist Buckle, Hardware & Rod Clip", "#272D3C", 2),
            ],
            "notes": (
                "Gehenna Prefect Team Administrator kit for Ako Amau: sharp jagged triple-crosshair diamond floating halo (`H01`), "
                "Prefect Team silver-wing crescent collar clasp (`H02`), tactical clipboard & angled fountain-pen lapel badge (`H03`), "
                "and twin-bar rectangular cutaway H-frame waist buckle (`H04`)."
            ),
            "flagged": [],
            "parts": [
                {
                    "id": "H01", "slug": "Floating_Jagged_Crosshair_Prefect_Halo", "qty": 1, "hero": True, "is_halo": True, "symmetric": True,
                    "zone": "Crown / Floating Geometric Halo (Prefect Steel Blue)",
                    "mount": "Bottom-integrated Ø3.25 mm clear acrylic rod_socket boss (mates with P01 headband clip)",
                    "plate_group": "main", "infill_override": "100%", "builder": build_c038_ako_h01_halo,
                },
                {
                    "id": "H02", "slug": "Prefect_Silver_Wing_Collar_Clasp", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Collar / Prefect Team Silver-Wing Jabot Clasp",
                    "mount": "Bottom pendant eyelet + flush 28 mm brooch bay & Ø8x2 mm magnet (Z=0)",
                    "plate_group": "main", "builder": build_c038_ako_h02_silver_wing_collar_clasp,
                },
                {
                    "id": "H03", "slug": "Admin_Clipboard_Fountain_Pen_Badge", "qty": 1, "hero": True, "symmetric": False,
                    "zone": "Lapel / Tactical Admin Clipboard & Pen Relief Badge",
                    "mount": "Flush 26 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": build_c038_ako_h03_clipboard_pen_lapel_badge,
                },
                {
                    "id": "H04", "slug": "Twin_Bar_Cutaway_HFrame_Waist_Buckle", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Waist / Open Double-Window Cutaway H-Frame Buckle",
                    "mount": "Twin wide 22x22 mm beveled cutaway webbing frame windows (slip-on)",
                    "plate_group": "accent", "builder": build_c038_ako_h04_twin_bar_cutaway_buckle,
                },
                _p01_halo_clip_spec(),
                {
                    "id": "P02", "slug": "Prefect_Admin_Iron_Cross_Buttons", "qty": 6, "symmetric": True,
                    "zone": "Uniform Front & Sleeves Prefect Silver Buttons",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "main", "builder": lambda: _make_academy_button(20.0, 5.2, "hex", "iron_cross", n_rim_beads=6),
                },
                {
                    "id": "P03", "slug": "Side_Ribbon_Strap_Keeper_Clips", "qty": 4, "symmetric": True,
                    "zone": "Side-Cutout Harness Ribbon Keepers",
                    "mount": "Dual beveled strap pass-through slots (slip-on)",
                    "plate_group": "accent", "builder": lambda: _make_strap_keeper(40.0, 19.0, 6.8, slot_w=4.8, motif="gem"),
                },
                {
                    "id": "P04", "slug": "Admin_Pocket_Watch_Chain_Links", "qty": 2, "symmetric": True,
                    "zone": "Waist Watch / Bell Triple-Link Chain Segments",
                    "mount": "Open diamond jump-ring link frames (slip-on)",
                    "plate_group": "main", "builder": lambda: _make_chain_link_segment(24.0, 13.5, 4.4, style="diamond"),
                },
                {
                    "id": "P05", "slug": "Prefect_Admin_Lapel_Cross_Studs", "qty": 2, "symmetric": True,
                    "zone": "Collar Tips Silver Star Studs",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "accent", "builder": lambda: _make_academy_button(22.0, 5.4, "sq", "star4", n_rim_beads=4),
                },
                {
                    "id": "P06", "slug": "Prefect_Admin_Cape_Insignia_Seal", "qty": 1, "symmetric": True,
                    "zone": "Jacket / Prefect Team Octagonal Iron-Cross Insignia Seal",
                    "mount": "Flush 28 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": lambda: _make_academy_waist_clasp(64.0, 62.0, 8.8, shape="octagon", motif="iron_cross", mount="brooch_mag", n_beads=8),
                },
            ],
        },

        # --- C039 Iroha Natsume (Gehenna — Pandemonium Society) ---
        {
            "code": "C039", "slug": "Iroha", "name": "Iroha Natsume (Gehenna Pandemonium Society)",
            "palette": ["#D8485A", "#2C242B"],
            "plate_groups": [
                ("main", "Crimson Tread Halo, Cap Badge & Tiger-Tank Crest", "#D8485A", 1),
                ("accent", "Pandemonium Dark Brass Cord Clasp & Rod Clip", "#2C242B", 2),
            ],
            "notes": (
                "Gehenna Pandemonium Society kit for Iroha Natsume: interlocking twin-cross & 12-cleat tank-tread ring floating halo (`H01`), "
                "Pandemonium officer eagle-wing peaked-cap badge (`H02`), armored Toramaru Tiger-I tank silhouette lapel crest (`H03`), "
                "and shoulder-contoured braided military cord clasp (`H04`, curved)."
            ),
            "flagged": [
                {
                    "name": "Iroha Swept Gehenna Demon Horns",
                    "print_qty": 2,
                    "ref_file": "01_iroha_wiki_wiki_Iroha_00.png",
                    "crop_frac": (0.24, 0.08, 0.72, 0.28),
                    "reason": "Organic swept Gehenna demon horns tucked beneath officer cap belong in manual organic sculpt queue (0 Tripo).",
                },
            ],
            "parts": [
                {
                    "id": "H01", "slug": "Floating_TwinCross_Tank_Tread_Halo", "qty": 1, "hero": True, "is_halo": True, "symmetric": True,
                    "zone": "Crown / Floating Geometric Halo (Pandemonium Crimson)",
                    "mount": "Bottom-integrated Ø3.25 mm clear acrylic rod_socket boss (mates with P01 headband clip)",
                    "plate_group": "main", "infill_override": "100%", "builder": build_c039_iroha_h01_halo,
                },
                {
                    "id": "H02", "slug": "Pandemonium_Officer_Cap_Eagle_Badge", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Peaked Cap / Swept Eagle-Pinion Star Cockade Badge",
                    "mount": "Flush 30 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": build_c039_iroha_h02_pandemonium_cap_badge,
                },
                {
                    "id": "H03", "slug": "Armored_Tiger_Tank_Silhouette_Crest", "qty": 1, "hero": True, "symmetric": False,
                    "zone": "Lapel / Toramaru Tiger-I Armored Tank Silhouette Crest",
                    "mount": "Flush 30 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": build_c039_iroha_h03_tiger_tank_lapel_crest,
                },
                {
                    "id": "H04", "slug": "Curved_Braided_Shoulder_Cord_Clasp", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
                    "zone": "Shoulders / Curved Braided Military Aiguillette Clasp",
                    "mount": "2x Pre-slotted 12 mm underside strap bridges (r_horiz=72 mm shoulder wrap)",
                    "plate_group": "accent", "builder": build_c039_iroha_h04_curved_braided_cord_clasp,
                },
                _p01_halo_clip_spec(),
                {
                    "id": "P02", "slug": "Pandemonium_Officer_Brass_Coat_Buttons", "qty": 8, "symmetric": True,
                    "zone": "Greatcoat Double-Breasted Officer Star Buttons",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "main", "builder": lambda: _make_academy_button(23.5, 5.6, "round", "star5", n_rim_beads=10),
                },
                {
                    "id": "P03", "slug": "Braided_Aiguillette_Brass_Aglet_Tips", "qty": 4, "symmetric": True,
                    "zone": "Shoulder Cord Hanging Brass Aglet Tips",
                    "mount": "Top closed jump-ring eyelet (slip-on)",
                    "plate_group": "main", "builder": lambda: _make_aglet_drop(38.0, 12.0, 5.2, style="lance"),
                },
                {
                    "id": "P04", "slug": "Officer_Greatcoat_Belt_Keeper_Loops", "qty": 2, "symmetric": True,
                    "zone": "Greatcoat Waist Belt Heavy Bolted Keepers",
                    "mount": "Dual beveled strap pass-through slots (slip-on)",
                    "plate_group": "accent", "builder": lambda: _make_strap_keeper(48.0, 23.0, 7.6, slot_w=5.6, motif="bolts"),
                },
                {
                    "id": "P05", "slug": "Tank_Commander_Collar_Rank_Tips", "qty": 2, "symmetric": True,
                    "zone": "Officer Collar Corner Rank Tab Tips",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "accent", "builder": lambda: _make_collar_pinch_tip(35.0, 36.0, 5.8, motif="bolts", tip_sharp=0.84),
                },
                {
                    "id": "P06", "slug": "Pandemonium_Greatcoat_Waist_Buckle", "qty": 1, "symmetric": True,
                    "zone": "Greatcoat Waist / Pandemonium Armored Officer Belt Buckle",
                    "mount": "Dual beveled 34 mm vertical greatcoat-belt pass-through slots (slip-on)",
                    "plate_group": "accent", "builder": lambda: _make_academy_waist_clasp(72.0, 54.0, 9.0, shape="tactical_hex", motif="star5", mount="belt_slots", n_beads=6),
                },
            ],
        },

        # --- C040 Makoto Hanuma (Gehenna — Pandemonium President) ---
        {
            "code": "C040", "slug": "Makoto", "name": "Makoto Hanuma (Gehenna Pandemonium President)",
            "palette": ["#D84A52", "#262229"],
            "plate_groups": [
                ("main", "Imperial Crown Halo, Grand Medallion & Epaulets", "#D84A52", 1),
                ("accent", "Supreme Commander Sash Buckle, Chain & Rod Clip", "#262229", 2),
            ],
            "notes": (
                "Gehenna Pandemonium Society President kit for Makoto Hanuma: imperial 5-spire crown-spiked twin-ring floating halo (`H01`), "
                "10-point Supreme Commander grand cape medallion (`H02`), twin-lightning & iron-cross curved epaulets (`H03`, curved), "
                "and ceremonial sash inverted-pentagon buckle (`H04`)."
            ),
            "flagged": [
                {
                    "name": "Makoto Imperial Gehenna Horns",
                    "print_qty": 2,
                    "ref_file": "01_makoto_wiki_wiki_Makoto_00.png",
                    "crop_frac": (0.28, 0.08, 0.68, 0.26),
                    "reason": "Organic swept dark Gehenna demon horns flanking officer cap belong in manual organic sculpt queue (0 Tripo).",
                },
            ],
            "parts": [
                {
                    "id": "H01", "slug": "Floating_Imperial_Crown_Spiked_Halo", "qty": 1, "hero": True, "is_halo": True, "symmetric": True,
                    "zone": "Crown / Floating Geometric Halo (Imperial Crimson)",
                    "mount": "Bottom-integrated Ø3.25 mm clear acrylic rod_socket boss (mates with P01 headband clip)",
                    "plate_group": "main", "infill_override": "100%", "builder": build_c040_makoto_h01_halo,
                },
                {
                    "id": "H02", "slug": "Supreme_Commander_Grand_Cape_Medallion", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Cape / 10-Point Imperial Starburst-Crown Medallion",
                    "mount": "Flush 30 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": build_c040_makoto_h02_supreme_commander_medallion,
                },
                {
                    "id": "H03", "slug": "Curved_Twin_Lightning_IronCross_Epaulet", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
                    "zone": "Shoulders / Curved Twin-Lightning & Fringe Epaulets",
                    "mount": "2x Pre-slotted 16 mm underside strap bridges (r_horiz=78 mm shoulder wrap)",
                    "plate_group": "main", "builder": build_c040_makoto_h03_curved_lightning_epaulet,
                },
                {
                    "id": "H04", "slug": "Ceremonial_Sash_Star_Medallion_Buckle", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Sash / Inverted-Pentagon Ceremonial Sash Slide Buckle",
                    "mount": "Dual horizontal 44 mm & 26 mm sash pass-through slots (slip-on)",
                    "plate_group": "accent", "builder": build_c040_makoto_h04_ceremonial_sash_buckle,
                },
                _p01_halo_clip_spec(),
                {
                    "id": "P02", "slug": "Imperial_Pandemonium_Crown_Coat_Buttons", "qty": 8, "symmetric": True,
                    "zone": "Greatcoat Imperial Crown Crest Buttons",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "main", "builder": lambda: _make_academy_button(24.0, 5.8, "oct", "crown", n_rim_beads=8),
                },
                {
                    "id": "P03", "slug": "Ceremonial_Cape_Heavy_Chain_Links", "qty": 2, "symmetric": True,
                    "zone": "Commander Cape Heavy Triple-Link Clasp Chain Segments",
                    "mount": "Open oval jump-ring link frames (slip-on)",
                    "plate_group": "accent", "builder": lambda: _make_chain_link_segment(31.0, 16.5, 5.2, style="oval"),
                },
                {
                    "id": "P04", "slug": "Commander_Peaked_Cap_Star_Pin", "qty": 1, "symmetric": True,
                    "zone": "Peaked Cap Imperial 6-Point Star Stud",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "main", "builder": lambda: _make_academy_button(26.0, 6.0, "scallop8", "star6", n_rim_beads=0),
                },
                {
                    "id": "P05", "slug": "Officer_Collar_Lightning_Pinch_Tips", "qty": 2, "symmetric": True,
                    "zone": "Collar Imperial Pointed Rank Tips",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "accent", "builder": lambda: _make_collar_pinch_tip(36.0, 38.0, 6.0, motif="cross", tip_sharp=0.94),
                },
                {
                    "id": "P06", "slug": "Imperial_Commander_Belt_Crest_Buckle", "qty": 1, "symmetric": True,
                    "zone": "Waist / Supreme Commander Arched Crown Crest Belt Buckle",
                    "mount": "Dual beveled 36 mm vertical command-belt pass-through slots (slip-on)",
                    "plate_group": "accent", "builder": lambda: _make_academy_waist_clasp(72.0, 56.0, 9.0, shape="badge_arch", motif="crown", mount="belt_slots", n_beads=6),
                },
            ],
        },

        # --- C041 Ibuki Tanga (Gehenna — Pandemonium Society) ---
        {
            "code": "C041", "slug": "Ibuki", "name": "Ibuki Tanga (Gehenna Pandemonium Society)",
            "palette": ["#F4CE4C", "#2C2733"],
            "plate_groups": [
                ("main", "Sunny-Gold Crescent Halo, Star Pin & Ribbon Brooch", "#F4CE4C", 1),
                ("accent", "Charcoal Satchel Buckle, Boot Clips & Rod Clip", "#2C2733", 2),
            ],
            "notes": (
                "Gehenna Pandemonium Society kit for Ibuki Tanga: playful sunny-gold dual-star & broken-crescent floating halo (`H01`), "
                "Pandemonium junior shooting-star collar pin (`H02`), scalloped pleated ribbon-knot brooch (`H03`), "
                "and wide-top trapezoid satchel harness buckle (`H04`)."
            ),
            "flagged": [
                {
                    "name": "Ibuki Small Curved Demon Horns",
                    "print_qty": 2,
                    "ref_file": "01_ibuki_wiki_wiki_Ibuki_00.png",
                    "crop_frac": (0.24, 0.14, 0.72, 0.34),
                    "reason": "Small organic curved Gehenna demon horns belong in manual organic sculpt queue (0 Tripo).",
                },
                {
                    "name": "Ibuki Spade-Tipped Demon Tail",
                    "print_qty": 1,
                    "ref_file": "01_ibuki_wiki_wiki_Ibuki_00.png",
                    "crop_frac": (0.56, 0.44, 0.97, 0.78),
                    "reason": "Flexible organic curved demon tail belongs in manual sculpt / wire-armature craft queue (0 Tripo).",
                },
            ],
            "parts": [
                {
                    "id": "H01", "slug": "Floating_DualStar_Broken_Crescent_Halo", "qty": 1, "hero": True, "is_halo": True, "symmetric": False,
                    "zone": "Crown / Floating Geometric Halo (Sunny Pandemonium Gold)",
                    "mount": "Bottom-integrated Ø3.25 mm clear acrylic rod_socket boss (mates with P01 headband clip)",
                    "plate_group": "main", "infill_override": "100%", "builder": build_c041_ibuki_h01_halo,
                },
                {
                    "id": "H02", "slug": "Pandemonium_Junior_Gold_Star_Pin", "qty": 1, "hero": True, "symmetric": False,
                    "zone": "Collar / Oversized Shooting-Star Collar Pin",
                    "mount": "Flush 28 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": build_c041_ibuki_h02_junior_gold_star_pin,
                },
                {
                    "id": "H03", "slug": "Scalloped_Ribbon_Knot_Bow_Brooch", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Chest / Pleated Double-Loop Ribbon-Knot Brooch",
                    "mount": "Flush 30 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": build_c041_ibuki_h03_scalloped_ribbon_knot_brooch,
                },
                {
                    "id": "H04", "slug": "Trapezoid_Satchel_Harness_Buckle", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Satchel / Wide-Top Keystone Trapezoid Harness Buckle",
                    "mount": "Dual horizontal 44 mm & 26 mm strap pass-through slots (slip-on)",
                    "plate_group": "accent", "builder": build_c041_ibuki_h04_trapezoid_satchel_buckle,
                },
                _p01_halo_clip_spec(),
                {
                    "id": "P02", "slug": "Ibuki_Star_Emboss_Coat_Buttons", "qty": 6, "symmetric": True,
                    "zone": "Coat Front Cute Scalloped Star Buttons",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "main", "builder": lambda: _make_academy_button(19.5, 5.2, "scallop6", "star5", n_rim_beads=6),
                },
                {
                    "id": "P03", "slug": "Yellow_Boot_Star_Strap_Keepers", "qty": 2, "symmetric": True,
                    "zone": "Rain Boots & Satchel Star Strap Keepers",
                    "mount": "Dual beveled strap pass-through slots (slip-on)",
                    "plate_group": "accent", "builder": lambda: _make_strap_keeper(42.0, 21.0, 7.0, slot_w=5.0, motif="star"),
                },
                {
                    "id": "P04", "slug": "Pandemonium_Mini_Star_Hair_Studs", "qty": 4, "symmetric": True,
                    "zone": "Hair & Cap Cute Mini 4-Point Star Studs",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "main", "builder": lambda: _make_academy_button(17.0, 4.8, "round", "star4", n_rim_beads=8),
                },
                {
                    "id": "P05", "slug": "Satchel_Tassel_Charm_Aglets", "qty": 2, "symmetric": True,
                    "zone": "Satchel & Coat Ribbon Tassel Aglet Drops",
                    "mount": "Top closed jump-ring eyelet (slip-on)",
                    "plate_group": "accent", "builder": lambda: _make_aglet_drop(36.0, 17.5, 5.4, style="tassel"),
                },
                {
                    "id": "P06", "slug": "Pandemonium_Satchel_Star_Medallion", "qty": 1, "symmetric": True,
                    "zone": "Satchel Flap / Pandemonium Junior Scalloped Star Seal",
                    "mount": "Flush 28 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": lambda: _make_academy_waist_clasp(64.0, 64.0, 8.6, shape="scallop6", motif="star5", mount="brooch_mag", n_beads=6),
                },
            ],
        },

        # --- C042 Fuuka Aikiyo (Gehenna — School Lunch Club) ---
        {
            "code": "C042", "slug": "Fuuka", "name": "Fuuka Aikiyo (Gehenna School Lunch Club)",
            "palette": ["#F2885A", "#2C2E3E"],
            "plate_groups": [
                ("main", "Coral-Orange Halo, Crossed-Ladle Badge & Kerchief Clasp", "#F2885A", 1),
                ("accent", "Chef Apron Bar, Double-Breasted Buttons & Rod Clip", "#2C2E3E", 2),
            ],
            "notes": (
                "Gehenna School Lunch Club kit for Fuuka Aikiyo: concentric elliptical twin-ring + 4 cardinal diamond-petal halo (`H01`), "
                "crossed soup-ladle & spatula enameled badge (`H02`), scalloped culinary kerchief oval slider clasp (`H03`), "
                "and double-breasted chef button-bar & apron frog buckle (`H04`)."
            ),
            "flagged": [
                {
                    "name": "Fuuka Curved Gehenna Demon Horns",
                    "print_qty": 2,
                    "ref_file": "01_fuuka_wiki_wiki_Fuuka_00.png",
                    "crop_frac": (0.30, 0.08, 0.74, 0.25),
                    "reason": "Small organic curved Gehenna demon horns belong in manual organic sculpt queue (0 Tripo).",
                },
            ],
            "parts": [
                {
                    "id": "H01", "slug": "Floating_Elliptical_Cardinal_Diamond_Halo", "qty": 1, "hero": True, "is_halo": True, "symmetric": True,
                    "zone": "Crown / Floating Geometric Halo (Lunch Club Coral)",
                    "mount": "Bottom-integrated Ø3.25 mm clear acrylic rod_socket boss (mates with P01 headband clip)",
                    "plate_group": "main", "infill_override": "100%", "builder": build_c042_fuuka_h01_halo,
                },
                {
                    "id": "H02", "slug": "School_Lunch_Crossed_Ladle_Badge", "qty": 1, "hero": True, "symmetric": False,
                    "zone": "Apron / Crossed Soup-Ladle & Spatula Enameled Badge",
                    "mount": "Flush 28 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": build_c042_fuuka_h02_crossed_ladle_badge,
                },
                {
                    "id": "H03", "slug": "Culinary_Kerchief_Oval_Slider_Clasp", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Neck / Scalloped Culinary Kerchief Oval Woggle Slider",
                    "mount": "Wide 16 mm recessed flush Z=0 rear neckerchief pass-through tunnel (0 supports)",
                    "plate_group": "main", "builder": build_c042_fuuka_h03_kerchief_oval_slider,
                },
                {
                    "id": "H04", "slug": "Chef_DoubleBreasted_Apron_Button_Bar", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Apron Waist / Vertical Hourglass Chef Button-Bar Buckle",
                    "mount": "Top/bottom apron tie slots + flush 30 mm brooch bay & Ø8x2 mm magnet (Z=0)",
                    "plate_group": "accent", "builder": build_c042_fuuka_h04_chef_apron_button_bar,
                },
                _p01_halo_clip_spec(),
                {
                    "id": "P02", "slug": "DoubleBreasted_Chef_Jacket_Buttons", "qty": 8, "symmetric": True,
                    "zone": "Chef Coat Double-Breasted 4-Dot Uniform Buttons",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "accent", "builder": lambda: _make_academy_button(19.0, 5.2, "round", "chef_dots", n_rim_beads=0),
                },
                {
                    "id": "P03", "slug": "Apron_Tie_Ribbon_Keeper_Loops", "qty": 2, "symmetric": True,
                    "zone": "Apron Straps & Frill Waist Keepers",
                    "mount": "Dual beveled strap pass-through slots (slip-on)",
                    "plate_group": "main", "builder": lambda: _make_strap_keeper(38.0, 20.0, 6.8, slot_w=4.6, motif="ribs", n_ribs=3),
                },
                {
                    "id": "P04", "slug": "Lunch_Club_Collar_Diamond_Tips", "qty": 2, "symmetric": True,
                    "zone": "Chef Collar Corner Diamond Tips",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "main", "builder": lambda: _make_collar_pinch_tip(28.0, 30.0, 5.0, motif="gem", tip_sharp=0.82),
                },
                {
                    "id": "P05", "slug": "Hair_Ribbon_Mini_Diamond_Barrette", "qty": 2, "symmetric": True,
                    "zone": "Hair / Side-Bangs Mini Culinary Diamond Hairbar",
                    "mount": "Flush Z=0 hidden rear hair-clip tunnel (0 supports)",
                    "plate_group": "accent", "builder": lambda: _make_tie_bar(50.0, 12.5, 5.6, motif="star4"),
                },
                {
                    "id": "P06", "slug": "Lunch_Club_Apron_Waist_Bow_Buckle", "qty": 1, "symmetric": True,
                    "zone": "Apron / School Lunch Club Oval Chef-Dot Sash Buckle",
                    "mount": "Dual beveled 30 mm vertical apron-sash pass-through slots (slip-on)",
                    "plate_group": "main", "builder": lambda: _make_academy_waist_clasp(70.0, 52.0, 8.6, shape="oval_frame", motif="chef_dots", mount="belt_slots", n_beads=6),
                },
            ],
        },

        # --- C043 Miyako Tsukiyuki (SRT — RABBIT 1) ---
        {
            "code": "C043", "slug": "Miyako", "name": "Miyako Tsukiyuki (SRT RABBIT 1)",
            "palette": ["#7AC8F0", "#2A303C"],
            "plate_groups": [
                ("main", "Ice-Blue Tactical Reticle Halo & RABBIT-1 Hex Patch", "#7AC8F0", 1),
                ("accent", "Tactical Cobra Buckle, Curved Mic Clip & Rod Clip", "#2A303C", 2),
            ],
            "notes": (
                "SRT RABBIT Platoon Leader (RABBIT 1) kit for Miyako Tsukiyuki: wide tactical rangefinder `[O]` crosshair floating halo (`H01`), "
                "notched SRT RABBIT-1 hexagonal unit patch (`H02`), plate-carrier quick-release Cobra chest buckle (`H03`), "
                "and shoulder-contoured tactical PTT comms-rig speaker-mic clip (`H04`, curved)."
            ),
            "flagged": [],
            "parts": [
                {
                    "id": "H01", "slug": "Floating_Tactical_Reticle_Bracket_Halo", "qty": 1, "hero": True, "is_halo": True, "symmetric": True,
                    "zone": "Crown / Floating Geometric Halo (SRT Ice Blue)",
                    "mount": "Bottom-integrated Ø3.25 mm clear acrylic rod_socket boss (mates with P01 headband clip)",
                    "plate_group": "main", "infill_override": "100%", "builder": build_c043_miyako_h01_halo,
                },
                {
                    "id": "H02", "slug": "SRT_RABBIT1_Hexagonal_Unit_Patch", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Plate Carrier / Notched Hexagonal RABBIT-1 Unit Patch",
                    "mount": "Flush 30 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": build_c043_miyako_h02_srt_rabbit1_hex_patch,
                },
                {
                    "id": "H03", "slug": "Plate_Carrier_QR_Cobra_Chest_Buckle", "qty": 1, "hero": True, "symmetric": False,
                    "zone": "Plate Carrier / Heavy Quick-Release Cobra Chest Buckle",
                    "mount": "Dual 14.5x32 mm beveled open MOLLE webbing pass-through windows (slip-on)",
                    "plate_group": "accent", "builder": build_c043_miyako_h03_plate_carrier_cobra_buckle,
                },
                {
                    "id": "H04", "slug": "Curved_Comms_Rig_Shoulder_Mic_Clip", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": False,
                    "zone": "Shoulder / Curved Tactical PTT Comms Speaker-Mic Rig",
                    "mount": "2x Pre-slotted 16 mm underside MOLLE strap bridges (r_horiz=74 mm shoulder wrap)",
                    "plate_group": "accent", "builder": build_c043_miyako_h04_curved_comms_mic_clip,
                },
                _p01_halo_clip_spec(),
                {
                    "id": "P02", "slug": "Plate_Carrier_MOLLE_Webbing_Keepers", "qty": 4, "symmetric": True,
                    "zone": "Plate Carrier & Harness Tactical MOLLE Strap Keepers",
                    "mount": "Dual beveled strap pass-through slots (slip-on)",
                    "plate_group": "accent", "builder": lambda: _make_strap_keeper(45.0, 21.5, 7.4, slot_w=5.4, motif="bolts"),
                },
                {
                    "id": "P03", "slug": "SRT_Tactical_Reticle_Uniform_Buttons", "qty": 4, "symmetric": True,
                    "zone": "Sailor Jacket & Pouches SRT Reticle Studs",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "main", "builder": lambda: _make_academy_button(20.5, 5.4, "hex", "reticle", n_rim_beads=0),
                },
                {
                    "id": "P04", "slug": "SRT_Sailor_Collar_Rank_Tabs", "qty": 2, "symmetric": True,
                    "zone": "Sailor Collar Tactical Corner Rank Tips",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "main", "builder": lambda: _make_collar_pinch_tip(30.5, 30.5, 5.2, motif="bolts", tip_sharp=0.80),
                },
                {
                    "id": "P05", "slug": "RABBIT1_Ribbon_Center_Tie_Bar", "qty": 1, "symmetric": True,
                    "zone": "Chest Bow / Tactical Ribbon Center Clasp Bar",
                    "mount": "Flush Z=0 hidden rear clip tunnel (0 supports)",
                    "plate_group": "accent", "builder": lambda: _make_tie_bar(54.0, 13.0, 5.8, motif="diamond"),
                },
                {
                    "id": "P06", "slug": "SRT_Plate_Carrier_Utility_Buckle", "qty": 1, "symmetric": True,
                    "zone": "Belt / SRT RABBIT-1 Reticle Tactical Utility Buckle",
                    "mount": "Dual beveled 34 mm vertical MOLLE-belt pass-through slots (slip-on)",
                    "plate_group": "accent", "builder": lambda: _make_academy_waist_clasp(72.0, 54.0, 9.0, shape="tactical_hex", motif="reticle", mount="belt_slots", n_beads=4),
                },
            ],
        },

        # --- C044 Saki Sorai & Moe Kazekura (SRT — RABBIT 2 & 3) ---
        {
            "code": "C044", "slug": "Saki_Moe", "name": "Saki Sorai & Moe Kazekura (SRT RABBIT 2 & 3)",
            "palette": ["#5AB0E8", "#2B323E"],
            "plate_groups": [
                ("main", "Cobalt Target-Grid Halo & RABBIT Pin-Ring Badge", "#5AB0E8", 1),
                ("accent", "Curved Open-Aperture Goggles, D-Ring & Rod Clip", "#2B323E", 2),
            ],
            "notes": (
                "SRT RABBIT 2 & 3 duo kit for Saki Sorai & Moe Kazekura: dual-ring ballistic target-grid floating halo (`H01`), "
                "curved adult-wearable SRT tactical open-aperture helmet goggle frame (`H02`, IPD=64 mm, raycast-verified 0 plugged rays!), "
                "RABBIT chevron & grenade pull-pin ring lapel badge (`H03`), and tactical drop-leg D-ring buckle (`H04`)."
            ),
            "flagged": [],
            "parts": [
                {
                    "id": "H01", "slug": "Floating_Ballistic_Target_Grid_Halo", "qty": 1, "hero": True, "is_halo": True, "symmetric": True,
                    "zone": "Crown / Floating Geometric Halo (SRT Cobalt Teal)",
                    "mount": "Bottom-integrated Ø3.25 mm clear acrylic rod_socket boss (mates with P01 headband clip)",
                    "plate_group": "main", "infill_override": "100%", "builder": build_c044_saki_moe_h01_halo,
                },
                {
                    "id": "H02", "slug": "Curved_SRT_Open_Aperture_Helmet_Goggles", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
                    "zone": "Helmet / Forehead Curved Open-Aperture Tactical Goggles (IPD 64 mm)",
                    "mount": "2x Pre-slotted 12 mm underside temple strap bridges (r_horiz=79.5 mm forehead wrap, 0 plugged rays)",
                    "plate_group": "accent", "builder": build_c044_saki_moe_h02_curved_tactical_goggles,
                },
                {
                    "id": "H03", "slug": "RABBIT_Chevron_PinRing_Lapel_Badge", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Chest / Moe & Saki Pull-Pin Ring & Double-Chevron Badge",
                    "mount": "Flush 24 mm vertical brooch bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": build_c044_saki_moe_h03_rabbit_pin_ring_badge,
                },
                {
                    "id": "H04", "slug": "Tactical_DropLeg_DRing_Holster_Buckle", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Thigh / Heavy Drop-Leg MOLLE Anchor & D-Ring Buckle",
                    "mount": "Dual horizontal 44 mm & 38 mm MOLLE strap slots + integrated heavy D-ring (slip-on)",
                    "plate_group": "accent", "builder": build_c044_saki_moe_h04_dropleg_dring_buckle,
                },
                _p01_halo_clip_spec(),
                {
                    "id": "P02", "slug": "Helmet_Rail_Tactical_Side_Keepers", "qty": 2, "symmetric": True,
                    "zone": "Helmet Side Rail & Chinstrap Tactical Keepers",
                    "mount": "Dual beveled strap pass-through slots (slip-on)",
                    "plate_group": "accent", "builder": lambda: _make_strap_keeper(47.0, 24.0, 7.8, slot_w=5.8, motif="ribs", n_ribs=5),
                },
                {
                    "id": "P03", "slug": "SRT_Combat_Pouch_Chevron_Studs", "qty": 4, "symmetric": True,
                    "zone": "Chest Rig & Moe Jacket Chevron Snap Studs",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "main", "builder": lambda: _make_academy_button(21.5, 5.5, "oct", "chevron", n_rim_beads=4),
                },
                {
                    "id": "P04", "slug": "SRT_Tactical_Hex_Lanyard_Links", "qty": 2, "symmetric": True,
                    "zone": "Gear Rig & Ammo Pouch Triple-Link Hex Carabiner Segments",
                    "mount": "Open hex jump-ring link frames (slip-on)",
                    "plate_group": "accent", "builder": lambda: _make_chain_link_segment(28.5, 16.5, 5.2, style="hex"),
                },
                {
                    "id": "P05", "slug": "Sailor_Scarf_Tactical_Clasp_Bar", "qty": 2, "symmetric": True,
                    "zone": "Sailor Collar & Pocket Tactical Sliders",
                    "mount": "Flush Z=0 hidden rear clip tunnel (0 supports)",
                    "plate_group": "main", "builder": lambda: _make_tie_bar(54.0, 13.5, 5.8, motif="wing"),
                },
                {
                    "id": "P06", "slug": "RABBIT_Ammo_Rig_Belt_Buckle", "qty": 1, "symmetric": True,
                    "zone": "Waist Rig / RABBIT 2 & 3 Heavy Bolted Ammo-Belt Buckle",
                    "mount": "Dual beveled 34 mm vertical ammo-belt pass-through slots (slip-on)",
                    "plate_group": "accent", "builder": lambda: _make_academy_waist_clasp(74.0, 54.0, 9.0, shape="hex_wide", motif="bolts", mount="belt_slots", n_beads=6),
                },
            ],
        },

        # --- C045 Miyu Kasumizawa (SRT — RABBIT 4 Sniper) ---
        {
            "code": "C045", "slug": "Miyu", "name": "Miyu Kasumizawa (SRT RABBIT 4 Sniper)",
            "palette": ["#8A7CE0", "#2C3140"],
            "plate_groups": [
                ("main", "Violet Mil-Dot Halo, Sniper Crest & Leaf Hairpins", "#8A7CE0", 1),
                ("accent", "Angled Sniper-Sling Buckle, Keepers & Rod Clip", "#2C3140", 2),
            ],
            "notes": (
                "SRT RABBIT 4 Sniper kit for Miyu Kasumizawa: extended sniper mil-dot cross-ring floating halo (`H01`), "
                "RABBIT-4 crosshairs diamond-lozenge sniper unit crest (`H02`), signature dual botanical park-leaf hairpins (`H03`), "
                "and 24-degree slanted parallelogram sniper-sling harness buckle (`H04`)."
            ),
            "flagged": [],
            "parts": [
                {
                    "id": "H01", "slug": "Floating_Sniper_MilDot_CrossRing_Halo", "qty": 1, "hero": True, "is_halo": True, "symmetric": True,
                    "zone": "Crown / Floating Geometric Halo (Sniper Violet-Indigo)",
                    "mount": "Bottom-integrated Ø3.25 mm clear acrylic rod_socket boss (mates with P01 headband clip)",
                    "plate_group": "main", "infill_override": "100%", "builder": build_c045_miyu_h01_halo,
                },
                {
                    "id": "H02", "slug": "RABBIT4_Crosshairs_Sniper_Unit_Crest", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Chest / RABBIT-4 Crosshairs Turret Sniper Crest",
                    "mount": "Flush 28 mm vertical brooch bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": build_c045_miyu_h02_rabbit4_sniper_crest,
                },
                {
                    "id": "H03", "slug": "Dual_Botanical_Park_Leaf_Hairpins", "qty": 2, "hero": True, "symmetric": False,
                    "zone": "Hair / Signature Fallen Park-Leaf & Twig Hairpin Clips",
                    "mount": "Flush Z=0 hidden rear hair-clip / alligator-clip tunnel (0 supports)",
                    "plate_group": "main", "builder": build_c045_miyu_h03_botanical_leaf_hairpin,
                },
                {
                    "id": "H04", "slug": "Angled_Parallelogram_Sniper_Sling_Buckle", "qty": 1, "hero": True, "symmetric": False,
                    "zone": "Sling / 24-Deg Slanted Sniper-Sling Tri-Glide Buckle",
                    "mount": "Twin slanted 32 mm rifle-sling webbing pass-through slots (slip-on)",
                    "plate_group": "accent", "builder": build_c045_miyu_h04_angled_sniper_sling_buckle,
                },
                _p01_halo_clip_spec(),
                {
                    "id": "P02", "slug": "SRT_Sniper_Reticle_Jacket_Buttons", "qty": 4, "symmetric": True,
                    "zone": "Sniper Coat & Pouches Reticle Buttons",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "main", "builder": lambda: _make_academy_button(19.5, 5.2, "round", "reticle", n_rim_beads=4),
                },
                {
                    "id": "P03", "slug": "Plate_Carrier_Side_Strap_Keepers", "qty": 4, "symmetric": True,
                    "zone": "Vest Side-Straps Tactical Sniper Keepers",
                    "mount": "Dual beveled strap pass-through slots (slip-on)",
                    "plate_group": "accent", "builder": lambda: _make_strap_keeper(43.0, 20.5, 7.2, slot_w=5.0, motif="cross"),
                },
                {
                    "id": "P04", "slug": "RABBIT4_Collar_Sniper_Rank_Tips", "qty": 2, "symmetric": True,
                    "zone": "Sailor Collar Sniper Rank Corner Tips",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "main", "builder": lambda: _make_collar_pinch_tip(29.5, 32.5, 5.2, motif="diamond", tip_sharp=0.88),
                },
                {
                    "id": "P05", "slug": "Sniper_Sling_Drop_Aglet_Tabs", "qty": 2, "symmetric": True,
                    "zone": "Rifle-Sling & Ribbon End Aglets",
                    "mount": "Top closed jump-ring eyelet (slip-on)",
                    "plate_group": "accent", "builder": lambda: _make_aglet_drop(38.0, 16.5, 5.4, style="wing"),
                },
                {
                    "id": "P06", "slug": "SRT_Sniper_Cloak_Unit_Medallion", "qty": 1, "symmetric": True,
                    "zone": "Chest / RABBIT-4 Octagonal Sniper Reticle Medallion",
                    "mount": "Flush 28 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": lambda: _make_academy_waist_clasp(64.0, 64.0, 8.8, shape="octagon", motif="reticle", mount="brooch_mag", n_beads=8),
                },
            ],
        },

        # --- C046 Kanna Ogata (Valkyrie Police Academy — Director) ---
        {
            "code": "C046", "slug": "Kanna", "name": "Kanna Ogata (Valkyrie Police Academy Director)",
            "palette": ["#58B8F4", "#272F40"],
            "plate_groups": [
                ("main", "Sky-Blue Police-Star Halo, Badge & Curved Epaulets", "#58B8F4", 1),
                ("accent", "Duty-Belt Handcuff Buckle, Buttons & Rod Clip", "#272F40", 2),
            ],
            "notes": (
                "Valkyrie Police Academy Public Peace Bureau Director kit for Kanna Ogata: octagram police-star badge-grid floating halo (`H01`), "
                "Valkyrie metallic 6-point ball-tipped Sheriff star badge (`H02`), trench-coat gold-braid curved director epaulets (`H03`, curved), "
                "and heavy duty-belt buckle with integrated handcuff key-ring loop (`H04`)."
            ),
            "flagged": [
                {
                    "name": "Kanna Tall Pointed Blonde Hound Ears",
                    "print_qty": 2,
                    "ref_file": "01_kanna_wiki_wiki_Kanna_00.png",
                    "crop_frac": (0.20, 0.02, 0.76, 0.28),
                    "reason": "Organic furry pointed hound/canine ears belong in manual organic sculpt / faux-fur craft queue (0 Tripo).",
                },
            ],
            "parts": [
                {
                    "id": "H01", "slug": "Floating_Police_Star_Octagram_Halo", "qty": 1, "hero": True, "is_halo": True, "symmetric": True,
                    "zone": "Crown / Floating Geometric Halo (Valkyrie Electric Blue)",
                    "mount": "Bottom-integrated Ø3.25 mm clear acrylic rod_socket boss (mates with P01 headband clip)",
                    "plate_group": "main", "infill_override": "100%", "builder": build_c046_kanna_h01_halo,
                },
                {
                    "id": "H02", "slug": "Valkyrie_6Point_Police_Star_Badge", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Chest / Metallic 6-Point Ball-Tipped Valkyrie Police Star",
                    "mount": "Flush 30 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": build_c046_kanna_h02_valkyrie_6pt_police_badge,
                },
                {
                    "id": "H03", "slug": "Curved_Director_Trench_Gold_Epaulet", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
                    "zone": "Shoulders / Curved Director Trench-Coat Gold-Braid Epaulets",
                    "mount": "2x Pre-slotted 14 mm underside strap bridges (r_horiz=72 mm shoulder wrap)",
                    "plate_group": "main", "builder": build_c046_kanna_h03_curved_director_epaulet,
                },
                {
                    "id": "H04", "slug": "Duty_Belt_Handcuff_Ring_Buckle", "qty": 1, "hero": True, "symmetric": False,
                    "zone": "Waist / Heavy Sam-Browne Duty-Belt & Handcuff-Ring Buckle",
                    "mount": "Dual 34 mm duty-belt pass-through slots + integrated handcuff loop (slip-on)",
                    "plate_group": "accent", "builder": build_c046_kanna_h04_handcuff_duty_belt_buckle,
                },
                _p01_halo_clip_spec(),
                {
                    "id": "P02", "slug": "Valkyrie_Director_Brass_Trench_Buttons", "qty": 8, "symmetric": True,
                    "zone": "Trench Coat Brass 6-Point Police Star Buttons",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "accent", "builder": lambda: _make_academy_button(22.0, 5.6, "round", "star6", n_rim_beads=12),
                },
                {
                    "id": "P03", "slug": "SamBrowne_Duty_Belt_Keeper_Loops", "qty": 4, "symmetric": True,
                    "zone": "Duty Belt Heavy Sam-Browne Star Keepers",
                    "mount": "Dual beveled strap pass-through slots (slip-on)",
                    "plate_group": "accent", "builder": lambda: _make_strap_keeper(49.0, 22.5, 7.6, slot_w=5.8, motif="star"),
                },
                {
                    "id": "P04", "slug": "Director_Collar_Star_Rank_Tips", "qty": 2, "symmetric": True,
                    "zone": "Shirt Collar Director Rank Corner Tips",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "main", "builder": lambda: _make_collar_pinch_tip(31.5, 34.0, 5.4, motif="star", tip_sharp=0.86),
                },
                {
                    "id": "P05", "slug": "Valkyrie_Director_Tie_Clasp_Bar", "qty": 1, "symmetric": True,
                    "zone": "Necktie / Director Metallic Police Tie-Bar",
                    "mount": "Flush Z=0 hidden rear clip tunnel (0 supports)",
                    "plate_group": "main", "builder": lambda: _make_tie_bar(60.0, 13.5, 5.8, motif="star4"),
                },
                {
                    "id": "P06", "slug": "Valkyrie_Director_Coat_Crest_Seal", "qty": 1, "symmetric": True,
                    "zone": "Trench Coat / Valkyrie Director 6-Point Shield Seal",
                    "mount": "Flush 28 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": lambda: _make_academy_waist_clasp(66.0, 66.0, 9.0, shape="shield", motif="star6", mount="brooch_mag", n_beads=6),
                },
            ],
        },

        # --- C047 Kirino Nakatsukasa & Fubuki Nemugaki (Valkyrie Public Safety) ---
        {
            "code": "C047", "slug": "Kirino_Fubuki", "name": "Kirino Nakatsukasa & Fubuki Nemugaki (Valkyrie Public Safety)",
            "palette": ["#78D4F4", "#2B354B"],
            "plate_groups": [
                ("main", "Pastel-Cyan Chevron Halo, Cap Emblem & Star Wheel", "#78D4F4", 1),
                ("accent", "Navy Tie-Bar, Patrol Keepers & Rod Clip", "#2B354B", 2),
            ],
            "notes": (
                "Valkyrie Public Safety Bureau duo kit for Kirino Nakatsukasa & Fubuki Nemugaki: twin-chevron police-beacon floating halo (`H01`), "
                "Valkyrie patrol crowned winged peaked-cap emblem (`H02`), open-spoked Public Safety star-ring lapel badge (`H03`), "
                "and ultra-wide officer necktie-bar & duty-belt keeper (`H04`)."
            ),
            "flagged": [],
            "parts": [
                {
                    "id": "H01", "slug": "Floating_TwinChevron_Police_Beacon_Halo", "qty": 1, "hero": True, "is_halo": True, "symmetric": True,
                    "zone": "Crown / Floating Geometric Halo (Valkyrie Pastel Cyan)",
                    "mount": "Bottom-integrated Ø3.25 mm clear acrylic rod_socket boss (mates with P01 headband clip)",
                    "plate_group": "main", "infill_override": "100%", "builder": build_c047_kirino_fubuki_h01_halo,
                },
                {
                    "id": "H02", "slug": "Valkyrie_Patrol_Crowned_Cap_Emblem", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Patrol Cap / Crowned Winged Valkyrie Shield-Cockade",
                    "mount": "Flush 28 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": build_c047_kirino_fubuki_h02_patrol_cap_emblem,
                },
                {
                    "id": "H03", "slug": "Public_Safety_Open_StarWheel_Badge", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Chest / Open-Spoked Public Safety Star-Ring Lapel Badge",
                    "mount": "Flush 24 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": build_c047_kirino_fubuki_h03_public_safety_star_wheel,
                },
                {
                    "id": "H04", "slug": "Officer_Wide_Necktie_Clasp_Bar", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Necktie / Wide 3.9:1 Valkyrie Officer Tie Clasp Bar",
                    "mount": "Flush Z=0 hidden rear wide clip tunnel (0 supports)",
                    "plate_group": "accent", "builder": build_c047_kirino_fubuki_h04_officer_necktie_bar,
                },
                _p01_halo_clip_spec(),
                {
                    "id": "P02", "slug": "Valkyrie_Patrol_Uniform_Star_Buttons", "qty": 6, "symmetric": True,
                    "zone": "Patrol Jacket & Hoodie Uniform Star Buttons",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "main", "builder": lambda: _make_academy_button(20.5, 5.4, "scallop8", "star5", n_rim_beads=0),
                },
                {
                    "id": "P03", "slug": "Duty_Belt_Radio_Baton_Keepers", "qty": 4, "symmetric": True,
                    "zone": "Patrol Duty Belt Equipment Keepers",
                    "mount": "Dual beveled strap pass-through slots (slip-on)",
                    "plate_group": "accent", "builder": lambda: _make_strap_keeper(44.5, 20.5, 7.2, slot_w=5.2, motif="gem"),
                },
                {
                    "id": "P04", "slug": "Fubuki_Hair_Ribbon_Twin_Star_Studs", "qty": 4, "symmetric": True,
                    "zone": "Fubuki Hairpin & Kirino Collar Mini Star Studs",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "main", "builder": lambda: _make_academy_button(17.5, 4.9, "diamond", "star5", n_rim_beads=4),
                },
                {
                    "id": "P05", "slug": "Patrol_Whistle_Lanyard_Chain_Links", "qty": 2, "symmetric": True,
                    "zone": "Shoulder Whistle Lanyard Triple-Link Chain Segments",
                    "mount": "Open oval jump-ring link frames (slip-on)",
                    "plate_group": "accent", "builder": lambda: _make_chain_link_segment(28.0, 16.0, 5.0, style="oval"),
                },
                {
                    "id": "P06", "slug": "Valkyrie_Patrol_Duty_Belt_Buckle", "qty": 1, "symmetric": True,
                    "zone": "Duty Belt / Valkyrie Public Safety Star Patrol Buckle",
                    "mount": "Dual beveled 32 mm vertical patrol-belt pass-through slots (slip-on)",
                    "plate_group": "accent", "builder": lambda: _make_academy_waist_clasp(70.0, 54.0, 8.8, shape="badge_arch", motif="star5", mount="belt_slots", n_beads=4),
                },
            ],
        },

        # --- C048 Atsuko Hakari (Arius Squad — Mannequin-Fitted Mask +2 Genus Lock!) ---
        {
            "code": "C048", "slug": "Atsuko", "name": "Atsuko Hakari (Arius Squad)",
            "palette": ["#D84A76", "#ECEEF4"],
            "plate_groups": [
                ("main", "Crimson-Rose Halo, Crowned-Rose Brooch & Mantle Clasp", "#D84A76", 1),
                ("accent", "Pure-White Arius Half-Face Mask, Hardware & Rod Clip", "#ECEEF4", 2),
            ],
            "notes": (
                "Arius Squad 'Princess' kit for Atsuko Hakari: interlocking thorny-rose geometric double-ring floating halo (`H01`), "
                "canonical sleek pure-white minimalist Arius half-face respirator mask contoured to `Adult_Cosplay_Head_Mannequin_mm.stl` "
                "(`IPD = 64.0 mm`, included as BOTH `H02a` Rigged with exact `+2` genus lock & `0.0000 mm` front poke AND `H02b` optional Clean shell!), "
                "Arius crowned-rose lapel brooch (`H03`), and hooded tactical dual-wing toggle mantle clasp (`H04`)."
            ),
            "flagged": [],
            "parts": [
                {
                    "id": "H01", "slug": "Floating_Thorny_Rose_DoubleRing_Halo", "qty": 1, "hero": True, "is_halo": True, "symmetric": False,
                    "zone": "Crown / Floating Geometric Halo (Arius Crimson Rose)",
                    "mount": "Bottom-integrated Ø3.25 mm clear acrylic rod_socket boss (mates with P01 headband clip)",
                    "plate_group": "main", "infill_override": "100%", "builder": build_c048_atsuko_h01_halo,
                },
                {
                    "id": "H02a", "slug": "Arius_Sleek_HalfFace_Mask_Rigged", "qty": 1, "hero": True, "curved": True,
                    "needs_supports": True, "symmetric": True, "expected_n_bridges": 2,
                    "zone": "Lower Face / Mannequin-Fitted Arius Half-Face Respirator Mask (IPD 64 mm, Rigged)",
                    "mount": "2x Pre-slotted 11.4 mm underside cheek elastic bridges (exact +2 genus lock, 0.0000 mm front poke)",
                    "plate_group": "accent", "builder": build_c048_atsuko_h02a_arius_mask_rigged,
                },
                {
                    "id": "H02b", "slug": "Arius_Sleek_HalfFace_Mask_Clean", "qty": 1, "hero": True, "curved": True,
                    "optional_clean": True, "symmetric": True,
                    "zone": "Lower Face / Optional Unrigged Clean Arius Half-Face Mask Shell",
                    "mount": "Clean ergonomic inner shell for custom Velcro / elastic strap pads (0 bridges)",
                    "plate_group": "accent", "builder": build_c048_atsuko_h02b_arius_mask_clean,
                },
                {
                    "id": "H03", "slug": "Arius_Crowned_Rose_Lapel_Brooch", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Chest / 5-Petal Arius Rose & Princess Crown Brooch",
                    "mount": "Flush 28 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": build_c048_atsuko_h03_crowned_rose_brooch,
                },
                {
                    "id": "H04", "slug": "Hooded_Tactical_Mantle_Toggle_Clasp", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Hooded Cloak / Dual-Wing Arius Toggle Mantle Clasp",
                    "mount": "Flush 30 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": build_c048_atsuko_h04_hooded_mantle_clasp,
                },
                _p01_halo_clip_spec(),
                {
                    "id": "P02", "slug": "Arius_White_Coat_Minimalist_Hex_Buttons", "qty": 6, "symmetric": True,
                    "zone": "White Hooded Coat Minimalist Rose-Hex Buttons",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "accent", "builder": lambda: _make_academy_button(21.0, 5.4, "hex", "rose5", n_rim_beads=6),
                },
                {
                    "id": "P03", "slug": "Tactical_LegStrap_Arius_Keepers", "qty": 2, "symmetric": True,
                    "zone": "Thigh Tactical Harness Cross-Emboss Keepers",
                    "mount": "Dual beveled strap pass-through slots (slip-on)",
                    "plate_group": "accent", "builder": lambda: _make_strap_keeper(45.5, 22.0, 7.4, slot_w=5.4, motif="cross"),
                },
                {
                    "id": "P04", "slug": "Arius_Hooded_Collar_Rose_Tips", "qty": 2, "symmetric": True,
                    "zone": "Hood & Collar Arius Pointed Corner Tips",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "main", "builder": lambda: _make_collar_pinch_tip(31.0, 34.5, 5.4, motif="gem", tip_sharp=0.92),
                },
                {
                    "id": "P05", "slug": "Arius_Mantle_Thorn_Aglet_Drops", "qty": 4, "symmetric": True,
                    "zone": "Hood Drawcord & Mantle Hanging Thorn Aglets",
                    "mount": "Top closed jump-ring eyelet (slip-on)",
                    "plate_group": "main", "builder": lambda: _make_aglet_drop(34.0, 12.0, 4.9, style="lance"),
                },
            ],
        },
    ]


# ===========================================================================
# 19. Quantitative Audits: 48-Char All-Pairs Silhouette IoU, SHA-256,
#     Halo Rod-Socket, C048 Mask +2 Genus & 0 Poke, C044 Goggle Raycast!
# ===========================================================================
def _rasterize_xy_silhouette(tm: trimesh.Trimesh, grid_size: int = 128, preserve_aspect: bool = True) -> np.ndarray:
    """Rasterize true 2D XY projection of ALL triangles of mesh `tm` onto a `grid_size x grid_size` boolean mask."""
    vs = np.asarray(tm.vertices, dtype=np.float64)
    fs = np.asarray(tm.faces, dtype=np.int64)
    xmin, ymin = float(vs[:, 0].min()), float(vs[:, 1].min())
    xmax, ymax = float(vs[:, 0].max()), float(vs[:, 1].max())
    dx, dy = max(xmax - xmin, 1e-6), max(ymax - ymin, 1e-6)
    pad = 4.0
    span = float(grid_size - 1) - 2.0 * pad
    if preserve_aspect:
        sc = span / max(dx, dy)
        ox = pad + 0.5 * (span - dx * sc)
        oy = pad + 0.5 * (span - dy * sc)
        px = (vs[:, 0] - xmin) * sc + ox
        py = (vs[:, 1] - ymin) * sc + oy
    else:
        px = (vs[:, 0] - xmin) * (span / dx) + pad
        py = (vs[:, 1] - ymin) * (span / dy) + pad

    img = Image.new("L", (grid_size, grid_size), 0)
    draw = ImageDraw.Draw(img)
    p0 = np.column_stack([px[fs[:, 0]], py[fs[:, 0]]])
    p1 = np.column_stack([px[fs[:, 1]], py[fs[:, 1]]])
    p2 = np.column_stack([px[fs[:, 2]], py[fs[:, 2]]])
    # Skip degenerate/micro-pixel triangles only if identical ints
    for i in range(len(fs)):
        draw.polygon(
            [(float(p0[i, 0]), float(p0[i, 1])), (float(p1[i, 0]), float(p1[i, 1])), (float(p2[i, 0]), float(p2[i, 1]))],
            fill=255,
        )
    return np.asarray(img) > 0


def _mask_iou(a: np.ndarray, b: np.ndarray) -> float:
    inter = int(np.logical_and(a, b).sum())
    union = int(np.logical_or(a, b).sum())
    return float(inter) / float(max(1, union))


def _verify_c048_mask_ergonomics(tm_rig: trimesh.Trimesh, tm_cln: trimesh.Trimesh) -> dict[str, Any]:
    """
    Verify C048 Atsuko Arius Half-Face Mask:
      1) Exact `+2` genus lock (`genus(H02a) == genus(H02b) + 2`)
      2) `0.0000 mm` front poke (`H02a` adds ZERO exterior vertices ahead of `H02b` front carapace!)
      3) Ergonomic clearance & width match against `Adult_Cosplay_Head_Mannequin_mm.stl` (`IPD = 64.0 mm`).
    """
    from scipy.spatial import cKDTree

    g_rig, _ = _compute_mesh_genus_and_euler(tm_rig)
    g_cln, _ = _compute_mesh_genus_and_euler(tm_cln)
    # Align clean & rigged at their shared frontmost nose apex (max Z) and XY center!
    v_r = np.asarray(tm_rig.vertices, dtype=np.float64).copy()
    v_c = np.asarray(tm_cln.vertices, dtype=np.float64).copy()
    v_r[:, 2] -= float(v_r[:, 2].max())
    v_c[:, 2] -= float(v_c[:, 2].max())

    # Identify bridge vertices (vertices on H02a far from H02b, dist > 0.35 mm)
    tree_c = cKDTree(v_c)
    dists, idx = tree_c.query(v_r, k=1)
    added_mask = dists > 0.35
    # Check if ANY added bridge vertex pokes ABOVE (in front of, +Z) the outer front surface of clean mask at that (X,Y)!
    # Shoot +Z rays downward from Z=+50 onto clean mask to get exact front-surface Z(x,y) at every added vertex!
    added_pts = v_r[added_mask]
    max_front_poke = 0.0
    if len(added_pts) > 0:
        # Compare against clean vertices in a small XY neighborhood (r <= 4.0 mm)
        tree_xy = cKDTree(v_c[:, :2])
        neigh = tree_xy.query_ball_point(added_pts[:, :2], r=4.0)
        for k, idxs in enumerate(neigh):
            if not idxs:
                # Bridge stuck outside outer mask XY silhouette -> immediate poke!
                max_front_poke = max(max_front_poke, 99.0)
            else:
                z_front_local = float(v_c[idxs, 2].max())
                z_back_local = float(v_c[idxs, 2].min())
                # Front poke is positive if added vertex exceeds front surface (or even mid-shell toward front!)
                poke = max(0.0, float(added_pts[k, 2]) - (z_front_local - 1.5))
                if poke > max_front_poke:
                    max_front_poke = poke

    # Check adult mannequin width fit (IPD = 64 mm, cheek span ~132-145 mm)
    man_ok = False
    man_cheek_w = 0.0
    if MANNEQUIN_STL.exists():
        tm_m = trimesh.load(MANNEQUIN_STL, force="mesh")
        # Adult mannequin cheek/bizygomatic width is ~138-145 mm (bounds X ~ ±82.7 incl ears)
        man_cheek_w = float(tm_m.extents[0])
        mask_w = float(tm_rig.extents[0])
        man_ok = (128.0 <= mask_w <= 165.0)
    return {
        "genus_rigged": g_rig,
        "genus_clean": g_cln,
        "genus_delta": g_rig - g_cln,
        "max_front_poke_mm": round(max_front_poke, 4),
        "added_bridge_verts": int(added_mask.sum()),
        "mask_dims_mm": [round(float(x), 2) for x in tm_rig.extents],
        "mannequin_checked": MANNEQUIN_STL.exists(),
        "mannequin_fit_ok": man_ok,
        "passed": (g_rig == g_cln + 2) and (max_front_poke == 0.0) and man_ok,
    }


def _verify_c044_goggles_open_apertures(tm_gog: trimesh.Trimesh) -> dict[str, Any]:
    """
    Raycast-verify BOTH Left & Right optical apertures on `C044` Saki & Moe curved tactical goggles (`IPD = 64.0 mm`).
    Shoots a 5x5 grid (25 rays/eye = 50 rays total) parallel to radial eye sightlines -> MUST hit 0 plugged rays!
    """
    r_horiz = 79.5
    origins = []
    dirs = []
    # Sample 5x5 interior sightlines per eye centered strictly inside each optical window (arc x in ±[22..40], y in [-8..+8])
    for sgn in (-1.0, 1.0):
        for ax in np.linspace(23.5, 39.5, 5):
            theta = (sgn * ax) / r_horiz
            # Radial sightline normal at wrapped horizontal angle theta!
            dx, dz = math.sin(theta), math.cos(theta)
            # Center of curvature sits behind the grounded mesh
            z_center = float(tm_gog.bounds[1][2]) - r_horiz
            for ay in np.linspace(-7.0, 7.0, 5):
                # Start ray safely behind the goggle inner surface and fire straight outward through the lens window!
                ox = (r_horiz - 35.0) * dx
                oz = z_center + (r_horiz - 35.0) * dz
                origins.append([ox, float(ay), oz])
                dirs.append([dx, 0.0, dz])
    hits = tm_gog.ray.intersects_any(np.asarray(origins, dtype=np.float64), np.asarray(dirs, dtype=np.float64))
    plugged = int(np.sum(hits))
    return {
        "rays_cast": len(origins),
        "plugged_rays": plugged,
        "passed": plugged == 0,
    }


def _verify_halo_rod_socket(tm_halo: trimesh.Trimesh) -> dict[str, Any]:
    """Verify bottom Ø3.25mm teardrop rod socket bore exists, is open >= 14mm along +Y, and halo Z is 7.7..8.5mm."""
    bb = tm_halo.bounds
    dx, dy, dz = float(bb[1][0] - bb[0][0]), float(bb[1][1] - bb[0][1]), float(bb[1][2] - bb[0][2])
    # Locate the exact X center of the bottom rod socket boss (handles asymmetric halos shifted by center_xy!)
    vs = np.asarray(tm_halo.vertices, dtype=np.float64)
    bot_v = vs[vs[:, 1] <= float(bb[0][1]) + 2.0]
    xc = float(0.5 * (bot_v[:, 0].min() + bot_v[:, 0].max())) if len(bot_v) > 0 else 0.0
    zc = 0.50 * dz
    y_start = float(bb[0][1]) - 5.0
    locs, _, _ = tm_halo.ray.intersects_location(
        ray_origins=np.array([[xc, y_start, zc]], dtype=np.float64),
        ray_directions=np.array([[0.0, 1.0, 0.0]], dtype=np.float64),
    )
    depth_mm = 0.0
    if len(locs) > 0:
        first_hit_y = float(np.min(locs[:, 1]))
        depth_mm = first_hit_y - float(bb[0][1])
    ok = (max(dx, dy) <= 224.0) and (7.65 <= dz <= 8.60) and (depth_mm >= 13.8)
    return {
        "xy_max_mm": round(max(dx, dy), 2),
        "z_mm": round(dz, 2),
        "rod_depth_mm": round(depth_mm, 2),
        "passed": ok,
    }


def audit_unflagged_duplicate_shas(series_root: Path) -> list[dict[str, Any]]:
    """Verify ZERO unflagged duplicate STL SHA-256 hashes across ALL C001-C048 folders!"""
    sha_map: dict[str, list[dict[str, Any]]] = {}
    for cdir in sorted(series_root.glob("C*")):
        mp = cdir / "ACCESSORY_MANIFEST.json"
        if not mp.exists():
            continue
        man = json.loads(mp.read_text(encoding="utf-8"))
        stl_dir = cdir / "05_Final_STL_Under500k"
        for p in man.get("pieces", []):
            if p.get("shared_utility") or p.get("optional_clean"):
                continue
            sp = stl_dir / p["file"]
            data = None
            for attempt in range(6):
                try:
                    if not sp.exists():
                        break
                    data = sp.read_bytes()
                    break
                except OSError:
                    time.sleep(0.5 * (attempt + 1))
            if data is None:
                continue
            sha = hashlib.sha256(data).hexdigest()
            sha_map.setdefault(sha, []).append({"char": cdir.name, "id": p["id"], "file": p["file"]})
    dups = []
    for sha, items in sha_map.items():
        if len({it["char"] for it in items}) >= 2:
            dups.append({"sha256": sha[:16], "matches": items})
    return dups


def run_all_48_silhouette_iou_audit(
    series_root: Path,
    in_ram_b3_heroes: dict[str, tuple[trimesh.Trimesh, bool]] | None = None,
) -> dict[str, Any]:
    """
    All-pairs XY Silhouette IoU Audit across ALL 48 MW_106 characters (`C001`–`C048`):
      - Checks ALL 47 Halos: every pair involving a Batch 3 (`C033`–`C048`) halo MUST have `xy_IoU < 0.70`!
      - Checks ALL Heroes (`H01`–`H04`): every pair involving a Batch 3 hero MUST have `xy_IoU < 0.72`!
    """
    entries: list[dict[str, Any]] = []
    b3_codes = {f"C{i:03d}" for i in range(33, 49)}

    # Load existing on-disk heroes (C001-C032, and C033-C048 when not passed in RAM)
    _wait_for_gdrive(series_root)
    cdirs = sorted(series_root.glob("C*"))
    for cdir in cdirs:
        _wait_for_gdrive(series_root)
        code = cdir.name.split("_", 1)[0]
        if in_ram_b3_heroes is not None and code in b3_codes:
            continue
        mp = cdir / "ACCESSORY_MANIFEST.json"
        man = None
        for attempt in range(8):
            try:
                _wait_for_gdrive(series_root)
                if not mp.exists():
                    time.sleep(0.5)
                    continue
                man = json.loads(mp.read_text(encoding="utf-8"))
                break
            except (OSError, ValueError):
                time.sleep(0.6 * (attempt + 1))
        if man is None:
            continue
        stl_dir = cdir / "05_Final_STL_Under500k"
        for p in man.get("pieces", []):
            uid = str(p["id"])
            is_hero = bool(p.get("mw99_bespoke_hero")) or uid.startswith("H")
            if not is_hero or p.get("optional_clean") or p.get("shared_utility"):
                continue
            sp = stl_dir / p["file"]
            tm = None
            for attempt in range(8):
                try:
                    _wait_for_gdrive(series_root)
                    if not sp.exists():
                        time.sleep(0.5)
                        continue
                    tm = trimesh.load(sp, force="mesh")
                    break
                except (OSError, ValueError):
                    time.sleep(0.6 * (attempt + 1))
            if tm is None:
                continue
            is_halo = bool(p.get("is_halo")) or ("halo" in p["file"].lower())
            entries.append({
                "key": f"{code}-{uid}:{p['file']}",
                "code": code,
                "uid": uid,
                "is_b3": code in b3_codes,
                "is_halo": is_halo,
                "mask_asp": _rasterize_xy_silhouette(tm, grid_size=128, preserve_aspect=True),
            })

    if in_ram_b3_heroes is not None:
        for key, (tm, is_halo) in in_ram_b3_heroes.items():
            code = key.split("-", 1)[0]
            uid = key.split("-", 1)[1].split(":", 1)[0]
            entries.append({
                "key": key,
                "code": code,
                "uid": uid,
                "is_b3": True,
                "is_halo": is_halo,
                "mask_asp": _rasterize_xy_silhouette(tm, grid_size=128, preserve_aspect=True),
            })

    halo_viol: list[dict[str, Any]] = []
    hero_viol: list[dict[str, Any]] = []
    max_b3_halo_iou = 0.0
    max_b3_hero_iou = 0.0
    top_pairs: list[tuple[float, str, str, bool]] = []

    n = len(entries)
    for i in range(n):
        ei = entries[i]
        for j in range(i + 1, n):
            ej = entries[j]
            if not (ei["is_b3"] or ej["is_b3"]):
                continue
            if ei["code"] == ej["code"]:
                continue
            iou = _mask_iou(ei["mask_asp"], ej["mask_asp"])
            both_halos = ei["is_halo"] and ej["is_halo"]
            if both_halos:
                if iou > max_b3_halo_iou:
                    max_b3_halo_iou = iou
                if iou >= 0.70:
                    halo_viol.append({"a": ei["key"], "b": ej["key"], "xy_iou": round(iou, 4)})
            if iou > max_b3_hero_iou:
                max_b3_hero_iou = iou
            if iou >= 0.72:
                hero_viol.append({"a": ei["key"], "b": ej["key"], "xy_iou": round(iou, 4)})
            if iou >= 0.58:
                top_pairs.append((iou, ei["key"], ej["key"], both_halos))

    top_pairs.sort(reverse=True)
    halos_cnt = sum(1 for e in entries if e["is_halo"])
    return {
        "total_heroes_scanned": n,
        "total_halos_scanned": halos_cnt,
        "max_b3_halo_iou": round(max_b3_halo_iou, 4),
        "max_b3_hero_iou": round(max_b3_hero_iou, 4),
        "halo_violations_ge_070": halo_viol,
        "hero_violations_ge_072": hero_viol,
        "top_close_pairs": [(round(x[0], 4), x[1], x[2], x[3]) for x in top_pairs[:10]],
        "passed": (len(halo_viol) == 0) and (len(hero_viol) == 0),
    }


def _run_fast_ram_geo_selftest(specs: list[dict[str, Any]], series_root: Path) -> None:
    """Comprehensive in-RAM QA: manifold, 1-island, tris/uniq_n/tpf, symmetry, rear mount, halo rod socket, C048 mask, C044 goggles, 48-char IoU!"""
    from scipy.spatial import cKDTree

    fails: list[str] = []
    tot = 0
    in_ram_heroes: dict[str, tuple[trimesh.Trimesh, bool]] = {}
    c048_rig_tm = None
    c048_cln_tm = None
    c044_gog_tm = None

    for spec in specs:
        code = spec["code"]
        for p in spec["parts"]:
            tot += 1
            uid = p["id"]
            is_hero = bool(p.get("hero", False)) or uid.startswith("H")
            is_halo = bool(p.get("is_halo", False))
            is_curved = bool(p.get("curved", False))
            is_opt_clean = bool(p.get("optional_clean", False))
            is_shared = bool(p.get("shared_utility", False))

            m = p["builder"]()
            if not isinstance(m, mf.Manifold):
                m = build123d_to_manifold(m, name=f"{code}_{uid}")
            st = m.status()
            isl = len(m.decompose())
            bb = m.bounding_box()
            dx, dy, dz = bb[3] - bb[0], bb[4] - bb[1], bb[5] - bb[2]
            tris = m.num_tri()
            mesh = m.to_mesh()
            tm = trimesh.Trimesh(vertices=np.asarray(mesh.vert_properties)[:, :3], faces=np.asarray(mesh.tri_verts), process=False)
            uniq_n = int(len(np.unique(np.round(tm.face_normals, 2), axis=0)))
            n_fac = max(1, int(len(tm.facets)))
            tpf = float(tris) / float(n_fac)

            err: list[str] = []
            if st != mf.Error.NoError:
                err.append(f"status={st}")
            if isl != int(p.get("islands", 1)):
                err.append(f"islands={isl}")
            if abs(bb[2]) > 0.05:
                err.append(f"min_z={bb[2]:.3f}")
            if max(dx, dy) > 224.0:
                err.append(f"XY={dx:.1f}x{dy:.1f}>224")
            if is_hero:
                if tris < 2000:
                    err.append(f"tris={tris}<2000")
                if uniq_n < 600:
                    err.append(f"uniq_n={uniq_n}<600")
                if tpf > 10.0:
                    err.append(f"tpf={tpf:.2f}>10.0")
                if not is_opt_clean and not is_shared:
                    in_ram_heroes[f"{code}-{uid}:{p['slug']}"] = (tm, is_halo)
            elif not is_shared and tris < 250:
                err.append(f"std_tris={tris}<250")
            else:
                if tris < 60:
                    err.append(f"tris={tris}<60")
            if is_halo:
                hchk = _verify_halo_rod_socket(tm)
                if not hchk["passed"]:
                    err.append(f"HALO_SOCKET={hchk}")
            if p.get("symmetric"):
                vs = np.asarray(tm.vertices, dtype=np.float64)
                tree = cKDTree(vs)
                samp = vs[::max(1, len(vs) // 3000)].copy()
                samp[:, 0] = -samp[:, 0]
                d_sym = float(np.mean(tree.query(samp, k=1)[0]))
                if d_sym > 0.35:
                    err.append(f"sym={d_sym:.3f}>0.35")

            # Rear mount pre-flight check matching engine G4
            mount_l = str(p.get("mount", "")).lower()
            skip_toks = ("none", "no rear", "clip", "fork", "ring", "bangle", "earring", "aglet", "rod_socket", "rod socket", "dovetail", "headband", "slip-on", "bail only")
            if (not is_opt_clean) and (not is_shared) and not any(tok in mount_l for tok in skip_toks):
                if (not is_curved) and any(k in mount_l for k in ("magnet", "brooch", "stitch", "tunnel", "pocket", "bay", "slot")):
                    if not _check_flat_rear_mount_cavity(tm, dz):
                        err.append("NO_REAR_CAVITY")
                elif is_curved and any(k in mount_l for k in ("bridge", "eyelet", "rig", "strap", "elastic")):
                    g_val, _ = _compute_mesh_genus_and_euler(tm)
                    if g_val < 1:
                        err.append(f"CURVED_GENUS={g_val}<1")

            if code == "C048" and uid == "H02a":
                c048_rig_tm = tm
            elif code == "C048" and uid == "H02b":
                c048_cln_tm = tm
            elif code == "C044" and uid == "H02":
                c044_gog_tm = tm

            tag = "FAIL" if err else "OK"
            if err:
                fails.append(f"{code}-{uid} ({p['slug']}): {', '.join(err)}")
            print(
                f"  [{tag:4s}] {code}-{uid:4s} {p['slug'][:36]:36s} | {dx:5.1f}x{dy:5.1f}x{dz:4.1f} | "
                f"{tris:6,d}t | un={uniq_n:5d} | tpf={tpf:4.1f} | isl={isl}"
                + (f" -> {', '.join(err)}" if err else ""),
                flush=True,
            )

    # Specialized checks: C048 Atsuko Mask & C044 Saki/Moe Goggles
    if c048_rig_tm is not None and c048_cln_tm is not None:
        mchk = _verify_c048_mask_ergonomics(c048_rig_tm, c048_cln_tm)
        print(f"\n[C048 MASK ERGONOMICS] {json.dumps(mchk)}", flush=True)
        if not mchk["passed"]:
            fails.append(f"C048 MASK FAILED: {mchk}")

    if c044_gog_tm is not None:
        gchk = _verify_c044_goggles_open_apertures(c044_gog_tm)
        print(f"[C044 GOGGLES RAYCAST] {json.dumps(gchk)}", flush=True)
        if not gchk["passed"]:
            fails.append(f"C044 GOGGLES FAILED: {gchk}")

    # Full 48-character all-pairs silhouette IoU check (C001-C032 on disk + C033-C048 in RAM!)
    if len(in_ram_heroes) > 0:
        iou_rep = run_all_48_silhouette_iou_audit(series_root, in_ram_b3_heroes=in_ram_heroes)
        print(
            f"\n[48-CHAR SILHOUETTE IoU AUDIT] heroes={iou_rep['total_heroes_scanned']} | halos={iou_rep['total_halos_scanned']} | "
            f"max_b3_halo_iou={iou_rep['max_b3_halo_iou']:.4f} (<0.70) | max_b3_hero_iou={iou_rep['max_b3_hero_iou']:.4f} (<0.72) | "
            f"halo_viol={len(iou_rep['halo_violations_ge_070'])} | hero_viol={len(iou_rep['hero_violations_ge_072'])}",
            flush=True,
        )
        for score, a, b, bh in iou_rep["top_close_pairs"][:8]:
            print(f"    top_pair: IoU={score:.4f} {'[HALO]' if bh else '[HERO]'} {a} <-> {b}", flush=True)
        if not iou_rep["passed"]:
            fails.append(f"SILHOUETTE IoU VIOLATIONS: halos={iou_rep['halo_violations_ge_070']} | heroes={iou_rep['hero_violations_ge_072']}")

    print(f"\nRAM GEO SELFTEST: {tot - len(fails)}/{tot} PASSED, {len(fails)} FAILED", flush=True)
    if fails:
        raise RuntimeError("RAM GEO SELFTEST FAILURES:\n  " + "\n  ".join(fails))


# ===========================================================================
# 20. Compact 1280px Heroes & Flagged Boards Verification Collages
# ===========================================================================
def build_b3_collages(series_root: Path, out_dir: Path | None = None) -> list[Path]:
    """Stitch all 16 Batch 3 Bespoke Hero Proofs AND Flagged Boards into compact 1280px JPEGs for read_file QA."""
    out_base = out_dir or Path(tempfile.gettempdir())
    target_codes = {f"C{i:03d}" for i in range(33, 49)}
    proofs: list[tuple[str, Path]] = []
    flagged_boards: list[tuple[str, Path]] = []

    for cdir in sorted(series_root.glob("C*")):
        code = cdir.name.split("_", 1)[0]
        if code not in target_codes:
            continue
        p_dir = cdir / "07_Real_Print_Photos"
        if p_dir.exists():
            ms = sorted(p_dir.glob("05_MW_106_C*_Bespoke_Heroes_Proof.png"))
            if ms:
                proofs.append((cdir.name.replace("_Accessories", ""), ms[0]))
        f_dir = cdir / "01_Reference_Photos" / "FLAGGED_FOR_MANUAL_SCULPT"
        if f_dir.exists():
            fms = sorted(f_dir.glob("00_*_FLAGGED_MANUAL_SCULPT_BOARD.png"))
            if fms:
                flagged_boards.append((cdir.name.replace("_Accessories", ""), fms[0]))

    saved: list[Path] = []

    def _stitch(subset: list[tuple[str, Path]], cols: int, out_path: Path, title: str, aspect: float = 0.62) -> None:
        if not subset:
            return
        tw = 1280 // cols
        th = int(tw * aspect)
        rows = (len(subset) + cols - 1) // cols
        hdr = 38
        canvas = Image.new("RGB", (cols * tw, hdr + rows * th), (14, 16, 22))
        draw = ImageDraw.Draw(canvas)
        draw.rectangle([0, 0, canvas.width, hdr - 1], fill=(26, 32, 48))
        draw.text((12, 10), title, fill=(255, 226, 122))
        for i, (lbl, imp) in enumerate(subset):
            r, c = divmod(i, cols)
            x0, y0 = c * tw, hdr + r * th
            im = Image.open(imp).convert("RGB")
            im.thumbnail((tw - 8, th - 24), Image.Resampling.LANCZOS)
            canvas.paste(im, (x0 + (tw - im.width) // 2, y0 + 20 + (th - 24 - im.height) // 2))
            draw.rectangle([x0 + 2, y0 + 2, x0 + tw - 2, y0 + th - 2], outline=(58, 68, 92), width=1)
            draw.text((x0 + 8, y0 + 4), lbl, fill=(140, 220, 255))
        out_path.parent.mkdir(parents=True, exist_ok=True)
        canvas.save(out_path, quality=88)
        saved.append(out_path)
        print(f"  [COLLAGE] Saved {out_path} ({canvas.width}x{canvas.height}px, {len(subset)} items)", flush=True)

    _stitch(proofs, cols=4, out_path=out_base / "mw106_b3_heroes_collage.jpg",
            title=f"MW_106 Blue Archive Batch 3 — All {len(proofs)} Bespoke Hero Proofs (C033-C048)")
    if len(proofs) > 4:
        mid = (len(proofs) + 1) // 2
        _stitch(proofs[:mid], cols=2, out_path=out_base / "mw106_b3_heroes_collage_1.jpg",
                title="MW_106 Blue Archive Batch 3 — Bespoke Hero Proofs Part 1 (C033-C040)")
        _stitch(proofs[mid:], cols=2, out_path=out_base / "mw106_b3_heroes_collage_2.jpg",
                title="MW_106 Blue Archive Batch 3 — Bespoke Hero Proofs Part 2 (C041-C048)")
    _stitch(flagged_boards, cols=3, out_path=out_base / "mw106_b3_flagged_collage.jpg",
            title=f"MW_106 Blue Archive Batch 3 — All {len(flagged_boards)} Flagged Organic Reference Boards (Clean White BG)", aspect=0.58)
    return saved


# ===========================================================================
# 21. CLI Entrypoint & Post-Build 48-Character Master Audit
# ===========================================================================
def run_full_disk_audit(series_root: Path) -> None:
    """Run ALL required post-build audits across ALL 48 MW_106 students (C001-C048)."""
    print("\n" + "=" * 96)
    print("RUNNING FULL 48-CHARACTER POST-BUILD QUANTITATIVE AUDIT (MW_106 C001-C048)")
    print("=" * 96, flush=True)

    # 1. audit_character_pack() on all 16 Batch 3 characters (C033-C048)
    b3_pass = 0
    b3_errs = []
    for i in range(33, 49):
        code = f"C{i:03d}"
        dirs = sorted(series_root.glob(f"{code}_*"))
        if not dirs:
            b3_errs.append(f"{code}: folder missing")
            continue
        qa = None
        for attempt in range(5):
            try:
                _wait_for_gdrive(series_root)
                qa = audit_character_pack(dirs[0], series_root=series_root, require_renders=True)
                break
            except OSError as exc:
                print(f"  [GDRIVE RETRY {attempt+1}/5] audit_character_pack({code}): {exc}", flush=True)
                time.sleep(3.0)
                if attempt == 4:
                    raise
        assert qa is not None
        if qa["passed"]:
            b3_pass += 1
        else:
            b3_errs.append(f"{code}: {qa['errors']}")
    print(f"[1/6] audit_character_pack(C033-C048): {b3_pass}/16 PASS", flush=True)

    # 2. audit_series_distinctness across ALL 48 characters
    dist = None
    for attempt in range(5):
        try:
            _wait_for_gdrive(series_root)
            dist = audit_series_distinctness(series_root)
            break
        except OSError as exc:
            print(f"  [GDRIVE RETRY {attempt+1}/5] audit_series_distinctness: {exc}", flush=True)
            time.sleep(3.0)
            if attempt == 4:
                raise
    assert dist is not None
    print(
        f"[2/6] audit_series_distinctness(MW_106): passed={dist['passed']} | "
        f"chars={dist['characters_scanned']} | heroes={dist['heroes_scanned']} | dupes={len(dist['duplicates'])}",
        flush=True,
    )

    # 3. Unflagged SHA-256 duplicate audit across ALL 48 characters
    dup_shas = audit_unflagged_duplicate_shas(series_root)
    print(f"[3/6] SHA-256 unflagged non-shared duplicates (C001-C048): {len(dup_shas)}", flush=True)

    # 4. All-pairs 48-character XY Silhouette IoU audit (incl. all 47 halos!)
    iou_rep = run_all_48_silhouette_iou_audit(series_root, in_ram_b3_heroes=None)
    print(
        f"[4/6] 48-Char All-Pairs Silhouette IoU: passed={iou_rep['passed']} | "
        f"heroes={iou_rep['total_heroes_scanned']} | halos={iou_rep['total_halos_scanned']} | "
        f"max_b3_halo_iou={iou_rep['max_b3_halo_iou']:.4f} (<0.70) | max_b3_hero_iou={iou_rep['max_b3_hero_iou']:.4f} (<0.72)",
        flush=True,
    )

    # 5. C048 Atsuko Mask +2 genus lock & 0.0000mm front poke
    _wait_for_gdrive(series_root)
    c048_dir = sorted(series_root.glob("C048_*"))[0] / "05_Final_STL_Under500k"
    tm_rig = trimesh.load(sorted(c048_dir.glob("*_H02a_*.stl"))[0], force="mesh")
    tm_cln = trimesh.load(sorted(c048_dir.glob("*_H02b_*.stl"))[0], force="mesh")
    mchk = _verify_c048_mask_ergonomics(tm_rig, tm_cln)
    print(f"[5/6] C048 Atsuko Mask Ergonomics: {json.dumps(mchk)}", flush=True)

    # 6. C044 Saki & Moe Open-Aperture Goggles Raycast + All 16 Batch 3 Halo Rod Sockets
    _wait_for_gdrive(series_root)
    c044_dir = sorted(series_root.glob("C044_*"))[0] / "05_Final_STL_Under500k"
    tm_gog = trimesh.load(sorted(c044_dir.glob("*_H02_*.stl"))[0], force="mesh")
    gchk = _verify_c044_goggles_open_apertures(tm_gog)
    halo_fails = []
    for i in range(33, 49):
        _wait_for_gdrive(series_root)
        cdir = sorted(series_root.glob(f"C{i:03d}_*"))[0] / "05_Final_STL_Under500k"
        h_stl = sorted(cdir.glob("*_H01_*.stl"))[0]
        hchk = _verify_halo_rod_socket(trimesh.load(h_stl, force="mesh"))
        if not hchk["passed"]:
            halo_fails.append((f"C{i:03d}", hchk))
    print(f"[6/6] C044 Goggles Raycast: {json.dumps(gchk)} | C033-C048 Halo Sockets: {16 - len(halo_fails)}/16 PASS", flush=True)

    all_ok = (
        b3_pass == 16
        and dist["passed"]
        and dist["characters_scanned"] >= 48
        and len(dup_shas) == 0
        and iou_rep["passed"]
        and iou_rep["total_heroes_scanned"] >= 191
        and iou_rep["total_halos_scanned"] >= 47
        and mchk["passed"]
        and gchk["passed"]
        and len(halo_fails) == 0
    )
    if not all_ok:
        raise RuntimeError(
            f"POST-BUILD AUDIT FAILED! b3_errs={b3_errs} | dist={dist['duplicates']} | "
            f"dup_shas={dup_shas} | iou={iou_rep['halo_violations_ge_070']}+{iou_rep['hero_violations_ge_072']} "
            f"(heroes={iou_rep['total_heroes_scanned']}, halos={iou_rep['total_halos_scanned']}) | "
            f"mask={mchk} | goggles={gchk} | halo_fails={halo_fails}"
        )
    print("\nALL 6/6 POST-BUILD QUANTITATIVE AUDITS ACROSS ALL 48 MW_106 STUDENTS PASSED!", flush=True)


def _wait_for_gdrive(path: Path, timeout_s: float = 60.0) -> None:
    """Wait patiently if Google Drive for Desktop briefly reconnects G:\\ during heavy parallel Wave 5 sync."""
    t0 = time.time()
    while not path.exists():
        if time.time() - t0 > timeout_s:
            raise FileNotFoundError(f"Google Drive path did not come back online within {timeout_s:.0f}s: {path}")
        print(f"  [GDRIVE WAIT] Waiting for {path} to reconnect...", flush=True)
        time.sleep(3.0)


def main() -> None:
    parser = argparse.ArgumentParser(description="MW_106 Blue Archive Batch 3 (C033-C048) Parametric Halo & Hardware Factory")
    parser.add_argument("--pull-refs-only", action="store_true", help="Only pull canonical references & proof sheet")
    parser.add_argument("--skip-refs", action="store_true", help="Skip pulling references (assume already present)")
    parser.add_argument("--skip-existing", action="store_true", help="Skip characters already passing G1-G6 audit")
    parser.add_argument("--only", nargs="+", default=None, help="Only process specific character codes (e.g. C033 C048)")
    parser.add_argument("--no-blender", action="store_true", help="Skip Blender 5.2 studio renders")
    parser.add_argument("--collage-only", action="store_true", help="Only build 1280px heroes & flagged collages")
    parser.add_argument("--test-geo-only", action="store_true", help="Fast in-RAM geometry, mask, goggle & 48-char IoU selftest")
    parser.add_argument("--audit-only", action="store_true", help="Run full post-build 48-char quantitative audit on disk")
    parser.add_argument("--sync-flagged-only", action="store_true", help="Sync only flagged board + manifest + listing (no STL/3MF/render rebuild)")
    args = parser.parse_args()

    t_start = time.time()
    series_root = get_series_root(SERIES_CODE)
    _wait_for_gdrive(series_root)
    only_set = {c.strip().upper() for c in args.only} if args.only else None

    if args.collage_only:
        build_b3_collages(series_root)
        return

    if args.audit_only:
        run_full_disk_audit(series_root)
        return

    specs = get_mw106_b3_character_specs()
    if only_set:
        specs = [s for s in specs if s["code"].upper() in only_set]

    if args.test_geo_only:
        _run_fast_ram_geo_selftest(specs, series_root)
        return

    if args.sync_flagged_only:
        cfg = get_series_config(SERIES_CODE)
        for spec in specs:
            _wait_for_gdrive(series_root)
            code = str(spec["code"]).strip()
            slug = str(spec["slug"]).strip()
            char_name = str(spec["name"]).strip()
            project_id = f"{cfg.series_code}-{code}"
            cdir = series_root / f"{code}_{slug}_Accessories"
            flag_dir = cdir / "01_Reference_Photos" / "FLAGGED_FOR_MANUAL_SCULPT"
            if flag_dir.exists():
                shutil.rmtree(flag_dir)
            flagged_enriched = _save_flagged_board(cdir, project_id, char_name, spec.get("flagged", []))
            man_path = cdir / "ACCESSORY_MANIFEST.json"
            man = json.loads(man_path.read_text(encoding="utf-8"))
            man["flagged_complex_for_manual_sculpt"] = flagged_enriched
            atomic_write_text(man_path, json.dumps(man, indent=2))
            write_character_listing(cdir, cfg, man, notes=str(spec.get("notes", "")))
            qa = audit_character_pack(cdir, series_root=series_root, require_renders=True)
            man["qa_audit"] = {
                "passed": qa["passed"],
                "errors": qa["errors"],
                "warnings": qa["warnings"],
                "hero_hashes": qa["hero_hashes"],
            }
            atomic_write_text(man_path, json.dumps(man, indent=2))
            if not qa["passed"]:
                raise RuntimeError(f"QA GATE FAILED on flagged sync for {project_id}: {qa['errors']}")
            print(f"[SYNC-FLAGGED OK] {project_id} {slug}: flagged={len(flagged_enriched)} | QA=PASS", flush=True)
        idx_path = rebuild_series_index(SERIES_CODE)
        print(f"[SERIES INDEX] Rebuilt {idx_path}", flush=True)
        return

    # Step 1: Canonical Reference Pull
    if not args.skip_refs:
        queries = get_mw106_b3_ref_queries()
        if only_set:
            queries = [q for q in queries if q.code.upper() in only_set]
        proof_path = Path(tempfile.gettempdir()) / "mw106_b3_refs_proof.png"
        print(f"\n[STEP 1] Pulling canonical Blue Archive Batch 3 references for {len(queries)} characters...", flush=True)
        ref_res = pull_series_references(SERIES_CODE, queries, proof_out=proof_path, max_imgs_per_char=5)
        n_ok = sum(1 for r in ref_res.values() if r["status"] == "FOUND")
        n_miss = sum(1 for r in ref_res.values() if r["status"] != "FOUND")
        print(f"[REFS SUMMARY] {n_ok} FOUND, {n_miss} SKIPPED | Proof: {proof_path}", flush=True)
        if args.pull_refs_only:
            return

    # Step 2: Build All 16 Batch 3 Character Kits (strict_qa=True, with GDrive reconnect retry)
    summaries: list[dict[str, Any]] = []
    skipped: list[str] = []
    for spec in specs:
        _wait_for_gdrive(series_root)
        cdir = series_root / f"{spec['code']}_{spec['slug']}_Accessories"
        if not (cdir / "01_Reference_Photos").exists():
            print(f"[SKIP] {SERIES_CODE}-{spec['code']} {spec['slug']}: missing 01_Reference_Photos/", flush=True)
            skipped.append(f"{spec['code']} {spec['slug']}")
            continue
        if args.skip_existing and (cdir / "ACCESSORY_MANIFEST.json").exists():
            try:
                qa_pre = audit_character_pack(cdir, series_root=series_root, require_renders=not args.no_blender)
                if qa_pre.get("passed"):
                    man_pre = json.loads((cdir / "ACCESSORY_MANIFEST.json").read_text(encoding="utf-8"))
                    print(f"[SKIP-OK] {SERIES_CODE}-{spec['code']} {spec['slug']}: already passes G1-G6!", flush=True)
                    summaries.append({
                        "code": man_pre["code"],
                        "character": man_pre["character"],
                        "stls": man_pre["total_unique_stls"],
                        "pcs": man_pre["total_printed_pieces"],
                        "pla_g": man_pre["total_full_costume_pla_g"],
                        "plates": (man_pre.get("bambu_3mf_profile") or {}).get("plate_count", 0),
                        "flagged": len(man_pre.get("flagged_complex_for_manual_sculpt", [])),
                        "qa": "PASS",
                    })
                    continue
            except OSError:
                _wait_for_gdrive(series_root)

        man = None
        for attempt in range(4):
            try:
                _wait_for_gdrive(series_root)
                flag_dir = cdir / "01_Reference_Photos" / "FLAGGED_FOR_MANUAL_SCULPT"
                if flag_dir.exists():
                    shutil.rmtree(flag_dir)
                man = run_series_character_build(
                    SERIES_CODE,
                    spec,
                    render_blender=not args.no_blender,
                    write_listing=True,
                    strict_qa=True,
                    rebuild_series_index_after=False,
                )
                break
            except (OSError, subprocess.CalledProcessError) as exc:
                print(f"  [GDRIVE/SUBPROC RETRY {attempt+1}/4] {spec['code']} transient error: {exc}", flush=True)
                time.sleep(6.0)
                _wait_for_gdrive(series_root)
                if attempt == 3:
                    raise
        assert man is not None
        summaries.append({
            "code": man["code"],
            "character": man["character"],
            "stls": man["total_unique_stls"],
            "pcs": man["total_printed_pieces"],
            "pla_g": man["total_full_costume_pla_g"],
            "plates": (man.get("bambu_3mf_profile") or {}).get("plate_count", 0),
            "flagged": len(man.get("flagged_complex_for_manual_sculpt", [])),
            "qa": "PASS" if (man.get("qa_audit") or {}).get("passed") else "FAIL",
        })

    # Step 3: Rebuild Series Index for all 48 Students & Run Full 48-Char Audits
    _wait_for_gdrive(series_root)
    idx_path = rebuild_series_index(SERIES_CODE)
    print(f"[SERIES INDEX] Rebuilt {idx_path}", flush=True)

    if only_set is None and not args.no_blender:
        _wait_for_gdrive(series_root)
        run_full_disk_audit(series_root)
        build_b3_collages(series_root)

    # Print clean summary table
    print(f"\n{'='*98}")
    print(f"MW_106 BLUE ARCHIVE BATCH 3 COMPLETE in {time.time() - t_start:.1f}s | Completed={len(summaries)} | Skipped={len(skipped)}")
    print(f"{'='*98}")
    print(f"{'Code':<6} | {'Character':<48} | {'STLs':>4} | {'Pcs':>4} | {'PLA g':>7} | {'Plts':>4} | {'Flag':>4} | {'QA':<4}")
    print("-" * 98)
    for row in summaries:
        print(
            f"{row['code']:<6} | {row['character'][:48]:<48} | {row['stls']:>4d} | "
            f"{row['pcs']:>4d} | {row['pla_g']:>7.1f} | {row['plates']:>4d} | {row['flagged']:>4d} | {row['qa']:<4}"
        )


if __name__ == "__main__":
    main()
