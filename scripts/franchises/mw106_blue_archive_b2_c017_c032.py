#!/usr/bin/env python3
"""
MW_106 — Blue Archive Batch 2 Expansion (`C017`–`C032`, 16 Mega-Popular Students)
=================================================================================
The Parametric Floating Halo & Academy Hardware Factory (`@CosplayDad3D`)

Museum-Grade Zero-Tripo Procedural 3D Cosplay Accessory Kits (ZERO Flat Padding, ZERO Clones):
  - C017 Iori Shiromi (Gehenna Prefect Team)
  - C018 Neru Mikamo (Millennium C&C)
  - C019 Izuna Kuda (Hyakkiyako Ninjutsu Research Club)
  - C020 Noa Ushio (Millennium Seminar)
  - C021 Koyuki Kurosaki (Millennium Seminar)
  - C022 Nagisa Kirifuji (Trinity Tea Party)
  - C023 Seia Yurizono (Trinity Tea Party)
  - C024 Hasumi Hanekawa (Trinity Justice Task Force)
  - C025 Tsurugi Kenzaki (Trinity Justice Task Force)
  - C026 Kazusa Kyouyama (Trinity After-School Sweets Club)
  - C027 Kayoko Onikata (Gehenna PS68)
  - C028 Mutsuki Asagi (Gehenna PS68)
  - C029 Haruka Igusa (Gehenna PS68)
  - C030 Serika Kuromi & Ayane Okusora (Abydos Foreclosure Task Force)
  - C031 Nonomi Izayoi (Abydos Foreclosure Task Force)
  - C032 Shun Sunohara (Shanhaijing Plum Blossom Garden)

Run:
  python scripts/mw106_blue_archive_b2_c017_c032.py --pull-refs-only
  python scripts/mw106_blue_archive_b2_c017_c032.py --skip-refs
  python scripts/mw106_blue_archive_b2_c017_c032.py --skip-refs --only C017 C024
  python scripts/mw106_blue_archive_b2_c017_c032.py --collage-only
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

import build123d as bd
import manifold3d as mf
import numpy as np
from PIL import Image, ImageDraw

SCRIPT_DIR = Path(__file__).resolve().parent
for _p in (SCRIPT_DIR, SCRIPT_DIR.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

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
    _beveled_poly,
    _beveled_slot_cutter,
    _chamfered_box,
    _hex_bolt_boss,
    make_tactical_qr_buckle,
)
from genshin_hardware_primitives import (
    apply_brooch_pin_channel,
    apply_magnet_pocket,
    apply_recessed_stitch_tunnel,
    clip_flat_back,
    make_beveled_frame_ring,
    make_jump_ring_eyelet,
    make_prism_from_rings,
    mirror_x_union,
    union_all,
)
from mw99_hero_sculpt_engine import (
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

SERIES_CODE = "MW_106"


# ===========================================================================
# 0. Canonical Reference Queries (`C017`–`C032`, Zero Alt-Skins)
# ===========================================================================
def get_mw106_b2_ref_queries() -> list[CharacterRefQuery]:
    """Verified `bluearchive.wiki` canonical standing sprites & EN profile cards (ZERO alt-skins)."""
    return [
        CharacterRefQuery(
            code="C017", slug="Iori", name="Iori Shiromi (Gehenna Prefect Team)",
            search_terms=["iori"], allow_keywords=["school uniform"],
            wiki_titles=["File:Iori 00.png", "File:Card En Iori.jpg", "File:Iori.png", "File:Gehenna.png"],
        ),
        CharacterRefQuery(
            code="C018", slug="Neru", name="Neru Mikamo (Millennium C&C)",
            search_terms=["neru"], allow_keywords=["maid", "school uniform"],
            wiki_titles=["File:Neru 00.png", "File:Card En Neru.jpg", "File:Neru.png", "File:Millennium.png"],
        ),
        CharacterRefQuery(
            code="C019", slug="Izuna", name="Izuna Kuda (Hyakkiyako Ninjutsu Research Club)",
            search_terms=["izuna"], allow_keywords=["school uniform"],
            wiki_titles=["File:Izuna 00.png", "File:Card En Izuna.jpg", "File:Izuna.png", "File:Hyakkiyako.png"],
        ),
        CharacterRefQuery(
            code="C020", slug="Noa", name="Noa Ushio (Millennium Seminar)",
            search_terms=["noa"], allow_keywords=["school uniform"],
            wiki_titles=["File:Noa 00.png", "File:Card En Noa.jpg", "File:Noa.png", "File:Millennium.png"],
        ),
        CharacterRefQuery(
            code="C021", slug="Koyuki", name="Koyuki Kurosaki (Millennium Seminar)",
            search_terms=["koyuki"], allow_keywords=["school uniform"],
            wiki_titles=["File:Koyuki 00.png", "File:Card En Koyuki.jpg", "File:Koyuki.png", "File:Millennium.png"],
        ),
        CharacterRefQuery(
            code="C022", slug="Nagisa", name="Nagisa Kirifuji (Trinity Tea Party)",
            search_terms=["nagisa"], allow_keywords=["school uniform"],
            wiki_titles=["File:Nagisa 00.png", "File:Card En Nagisa.jpg", "File:Nagisa.png", "File:Trinity.png"],
        ),
        CharacterRefQuery(
            code="C023", slug="Seia", name="Seia Yurizono (Trinity Tea Party)",
            search_terms=["seia"], allow_keywords=["school uniform"],
            wiki_titles=["File:Seia 00.png", "File:Card En Seia.jpg", "File:Seia.png", "File:Trinity.png"],
        ),
        CharacterRefQuery(
            code="C024", slug="Hasumi", name="Hasumi Hanekawa (Trinity Justice Task Force)",
            search_terms=["hasumi"], allow_keywords=["school uniform"],
            wiki_titles=["File:Hasumi 00.png", "File:Card En Hasumi.jpg", "File:Hasumi.png", "File:Trinity.png"],
        ),
        CharacterRefQuery(
            code="C025", slug="Tsurugi", name="Tsurugi Kenzaki (Trinity Justice Task Force)",
            search_terms=["tsurugi"], allow_keywords=["school uniform"],
            wiki_titles=["File:Tsurugi 00.png", "File:Card En Tsurugi.jpg", "File:Tsurugi.png", "File:Trinity.png"],
        ),
        CharacterRefQuery(
            code="C026", slug="Kazusa", name="Kazusa Kyouyama (Trinity After-School Sweets Club)",
            search_terms=["kazusa"], allow_keywords=["school uniform"],
            wiki_titles=["File:Kazusa 00.png", "File:Card En Kazusa.jpg", "File:Kazusa.png", "File:Trinity.png"],
        ),
        CharacterRefQuery(
            code="C027", slug="Kayoko", name="Kayoko Onikata (Gehenna PS68)",
            search_terms=["kayoko"], allow_keywords=["school uniform"],
            wiki_titles=["File:Kayoko 00.png", "File:Card En Kayoko.jpg", "File:Kayoko.png", "File:Gehenna.png"],
        ),
        CharacterRefQuery(
            code="C028", slug="Mutsuki", name="Mutsuki Asagi (Gehenna PS68)",
            search_terms=["mutsuki"], allow_keywords=["school uniform"],
            wiki_titles=["File:Mutsuki 00.png", "File:Card En Mutsuki.jpg", "File:Mutsuki.png", "File:Gehenna.png"],
        ),
        CharacterRefQuery(
            code="C029", slug="Haruka", name="Haruka Igusa (Gehenna PS68)",
            search_terms=["haruka"], allow_keywords=["school uniform"],
            wiki_titles=["File:Haruka 00.png", "File:Card En Haruka.jpg", "File:Haruka.png", "File:Gehenna.png"],
        ),
        CharacterRefQuery(
            code="C030", slug="Serika_Ayane", name="Serika Kuromi & Ayane Okusora (Abydos Foreclosure Task Force)",
            search_terms=["serika", "ayane"], allow_keywords=["school uniform"],
            wiki_titles=[
                "File:Serika 00.png", "File:Ayane 00.png",
                "File:Card En Serika.jpg", "File:Card En Ayane.jpg", "File:Abydos.png",
            ],
        ),
        CharacterRefQuery(
            code="C031", slug="Nonomi", name="Nonomi Izayoi (Abydos Foreclosure Task Force)",
            search_terms=["nonomi"], allow_keywords=["school uniform"],
            wiki_titles=["File:Nonomi 00.png", "File:Card En Nonomi.jpg", "File:Nonomi.png", "File:Abydos.png"],
        ),
        CharacterRefQuery(
            code="C032", slug="Shun", name="Shun Sunohara (Shanhaijing Plum Blossom Garden)",
            search_terms=["shun"], allow_keywords=["school uniform"],
            wiki_titles=["File:Shun 00.png", "File:Card En Shun.jpg", "File:Shun.png", "File:Shanhaijing.png"],
        ),
    ]


# ===========================================================================
# 1. Shared Museum-Grade Sculpting & Mounting Helpers (Zero Flat Padding)
# ===========================================================================
def _regular_poly(
    n_sides: int, rx: float, ry: float | None = None, phase_deg: float = 0.0, cx: float = 0.0, cy: float = 0.0
) -> np.ndarray:
    ry_v = rx if ry is None else ry
    ang = np.linspace(0.0, 2.0 * math.pi, n_sides, endpoint=False) + math.radians(phase_deg)
    return _ensure_ccw(np.column_stack([cx + rx * np.cos(ang), cy + ry_v * np.sin(ang)]))


def _heart_poly(scale_x: float = 16.0, scale_y: float = 15.0, cx: float = 0.0, cy: float = 0.0, n_pts: int = 56) -> np.ndarray:
    t = np.linspace(0.0, 2.0 * math.pi, n_pts, endpoint=False)
    x = 16.0 * np.power(np.sin(t), 3) / 16.0
    y = (13.0 * np.cos(t) - 5.0 * np.cos(2.0 * t) - 2.0 * np.cos(3.0 * t) - np.cos(4.0 * t)) / 15.0
    return _ensure_ccw(np.column_stack([cx + scale_x * x, cy + scale_y * y]))


def _flower_poly(
    n_petals: int, r_in: float, r_out: float, cx: float = 0.0, cy: float = 0.0,
    phase_deg: float = 0.0, n_pts: int = 72, power: float = 0.62,
) -> np.ndarray:
    th = np.linspace(0.0, 2.0 * math.pi, n_pts, endpoint=False) + math.radians(phase_deg)
    wave = np.power(np.abs(np.sin(0.5 * n_petals * (th - math.radians(phase_deg)))), power)
    r = r_in + (r_out - r_in) * wave
    return _ensure_ccw(np.column_stack([cx + r * np.cos(th), cy + r * np.sin(th)]))


def _shield_poly(hw: float, hh: float, top_crown: float = 0.14, waist_y: float = -0.18, waist_w: float = 0.88) -> np.ndarray:
    return _ensure_ccw(np.array([
        [0.0, hh * (1.0 + top_crown)],
        [-0.55 * hw, hh * 0.96],
        [-hw, hh * 0.78],
        [-hw * waist_w, hh * waist_y],
        [-0.52 * hw, -hh * 0.72],
        [0.0, -hh],
        [0.52 * hw, -hh * 0.72],
        [hw * waist_w, hh * waist_y],
        [hw, hh * 0.78],
        [0.55 * hw, hh * 0.96],
    ], dtype=np.float64))


def _swept_centerline_ribbon(
    center_pts: list[tuple[float, float]] | np.ndarray,
    half_widths: list[float] | np.ndarray,
    profile_fn,
    n_s: int = 56,
    n_u: int = 22,
    z_base: float = -1.2,
    min_tip_w_mm: float = 0.9,
    name: str = "swept_rib",
) -> mf.Manifold:
    """Convert an arbitrary 2D centerline + half-width array into a lush C^2 sculpted ribbon."""
    C = np.asarray(center_pts, dtype=np.float64)
    W = np.asarray(half_widths, dtype=np.float64)
    N = len(C)
    L_pts = np.zeros_like(C)
    R_pts = np.zeros_like(C)
    for i in range(N):
        if i == 0:
            t = C[1] - C[0]
        elif i == N - 1:
            t = C[-1] - C[-2]
        else:
            t = C[i + 1] - C[i - 1]
        tl = max(float(np.hypot(t[0], t[1])), 1e-9)
        nx, ny = -t[1] / tl, t[0] / tl
        L_pts[i] = [C[i, 0] + W[i] * nx, C[i, 1] + W[i] * ny]
        R_pts[i] = [C[i, 0] - W[i] * nx, C[i, 1] - W[i] * ny]
    return clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            L_pts, R_pts, profile_fn,
            n_s=n_s, n_u=n_u, z_base=z_base, min_tip_w_mm=min_tip_w_mm, name=name,
        )
    )


def _sculpted_bar_ribbon(
    p0: tuple[float, float],
    p1: tuple[float, float],
    width: float = 4.6,
    z_foot: float = 1.6,
    z_peak: float = 4.8,
    sharpness: float = 0.55,
    extend_ends: float = 1.0,
    n_s: int = 24,
    n_u: int = 18,
    name: str = "sbar",
) -> mf.Manifold:
    """C^2 baroque-keel fluted strut between two 2D points (richer specular normals than flat boxes)."""
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = max(float(math.hypot(dx, dy)), 1e-6)
    ux, uy = dx / L, dy / L
    s0 = (p0[0] - extend_ends * ux, p0[1] - extend_ends * uy)
    s1 = (p1[0] + extend_ends * ux, p1[1] + extend_ends * uy)
    pts = [
        (s0[0] * (1.0 - t) + s1[0] * t, s0[1] * (1.0 - t) + s1[1] * t)
        for t in (0.0, 0.25, 0.5, 0.75, 1.0)
    ]
    hws = [0.46 * width, 0.50 * width, 0.52 * width, 0.50 * width, 0.46 * width]
    return _swept_centerline_ribbon(
        pts, hws,
        prof_baroque_keel(z_foot=z_foot, z_peak_fn=z_peak, sharpness=sharpness),
        n_s=n_s, n_u=n_u, z_base=-1.0, min_tip_w_mm=1.2, name=name,
    )


def _sculpted_arc_ribbon(
    r_mid: float,
    deg0: float,
    deg1: float,
    width_fn,
    z_foot: float = 1.6,
    z_peak_fn=4.8,
    sharpness: float = 0.52,
    n_ctrl: int = 11,
    n_s: int = 56,
    n_u: int = 22,
    cx: float = 0.0,
    cy: float = 0.0,
    name: str = "sarc",
) -> mf.Manifold:
    """Swept C^2 circular arc ribbon with continuously varying width and height profile."""
    ang = np.linspace(math.radians(deg0), math.radians(deg1), n_ctrl)
    pts = []
    hws = []
    for k, a in enumerate(ang):
        s = k / float(max(1, n_ctrl - 1))
        rm = r_mid(s) if callable(r_mid) else r_mid
        w = width_fn(s) if callable(width_fn) else width_fn
        pts.append((cx + rm * math.cos(a), cy + rm * math.sin(a)))
        hws.append(0.5 * float(w))
    return _swept_centerline_ribbon(
        pts, hws,
        prof_baroque_keel(z_foot=z_foot, z_peak_fn=z_peak_fn, sharpness=sharpness),
        n_s=n_s, n_u=n_u, z_base=-1.0, min_tip_w_mm=1.0, name=name,
    )


def _finish_custom_halo(
    parts: list[mf.Manifold],
    y_mount_attach: float,
    z_thick: float = 4.6,
    rod_dia_mm: float = 3.25,
    max_xy: float = 220.0,
) -> mf.Manifold:
    """Attach reinforced bottom Ø3.25mm teardrop clear-rod socket boss, ground at Z=0, clamp <= 220 mm."""
    m_add, m_cut = _make_halo_bottom_mount(y_mount_attach, z_thick, mount_style="rod_socket", rod_dia_mm=rod_dia_mm)
    halo = union_all(parts + [m_add])
    if m_cut is not None:
        halo = halo - m_cut
    halo = clip_flat_back(halo, z_min=0.0)
    halo = _ground_manifold(halo, center_xy=True)
    bb = halo.bounding_box()
    cur_xy = max(bb[3] - bb[0], bb[4] - bb[1])
    if cur_xy > max_xy:
        s_xy = max_xy / cur_xy
        halo = _ground_manifold(halo.scale([s_xy, s_xy, 1.0]), center_xy=True)
    return halo


def _apply_brooch_and_magnet(
    m: mf.Manifold, pin_len: float = 28.0, mag_dia: float = 8.2,
    cx: float = 0.0, cy: float = 0.0, z_pin_d: float = 1.65, z_mag_d: float = 1.95,
) -> mf.Manifold:
    """Flush Z=0 brooch pin channel + Ø8.2mm magnet pocket (zero front breakthrough)."""
    m = apply_brooch_pin_channel(m, cx=cx, cy=cy, length=pin_len, width=5.4, depth=z_pin_d)
    m = apply_magnet_pocket(m, cx=cx, cy=cy, dia=mag_dia, depth=z_mag_d)
    return _ground_manifold(m, center_xy=True)


def _apply_hairclip_tunnel(
    m: mf.Manifold, cx: float = 0.0, cy: float = 0.0,
    bar_w: float = 5.4, tun_w: float = 8.4, tun_h: float = 2.0, pocket_len: float = 3.4,
) -> mf.Manifold:
    """Flush Z=0 zero-support hair-clip/alligator-clip rear tunnel."""
    m = apply_recessed_stitch_tunnel(
        m, cx=cx, cy=cy, bar_width=bar_w, bar_thick=1.25,
        tunnel_w=tun_w, tunnel_h=tun_h, pocket_len=pocket_len, axis="x",
    )
    return _ground_manifold(m, center_xy=True)


def _make_raised_text_solid(
    text: str, font_size: float = 12.0, extrude_h: float = 1.8, z_base: float = 4.0, cx: float = 0.0, cy: float = 0.0
) -> mf.Manifold:
    """Crisp build123d extruded relief typography welded strictly to manifold3d."""
    with bd.BuildPart() as bp:
        with bd.BuildSketch():
            bd.Text(text, font_size=font_size, font_style=bd.FontStyle.BOLD, align=(bd.Align.CENTER, bd.Align.CENTER))
        bd.extrude(amount=extrude_h)
    m = build123d_to_manifold(bp, tolerance=0.04, angular_tolerance=0.14, name=f"txt_{text}")
    bb = m.bounding_box()
    return m.translate([cx - 0.5 * (bb[0] + bb[3]), cy - 0.5 * (bb[1] + bb[4]), z_base - bb[2]])


def _make_char_button(
    dia_mm: float = 22.0,
    z_thick: float = 5.4,
    shape: str = "round",
    motif: str = "star",
    n_rim_beads: int = 0,
    rim_width_frac: float = 0.16,
) -> mf.Manifold:
    """Character-tailored academy uniform button with beveled rim, recessed bay, raised emblem & flush stitch tunnel."""
    r = 0.5 * dia_mm
    if shape == "round":
        outer = _regular_poly(40, r)
    elif shape == "oct":
        outer = _regular_poly(8, r, phase_deg=22.5)
    elif shape == "hex":
        outer = _regular_poly(6, r, phase_deg=30.0)
    elif shape == "scallop":
        outer = _flower_poly(8, 0.88 * r, r, n_pts=64, power=0.45)
    else:
        outer = _regular_poly(4, r, phase_deg=45.0)

    body = _beveled_poly(outer, z_thick=z_thick, bevel=1.05, bot_bevel=0.32, name="btn_body")
    bay_r = _offset_polygon_inward(outer, max(2.1, rim_width_frac * dia_mm))
    z_bay = max(3.6, z_thick - 1.35)
    bay_cut = _beveled_poly(bay_r, z_thick=2.4, bevel=0.35, z_base=z_bay, bot_bevel=0.0, name="btn_bay")
    parts: list[mf.Manifold] = [body - bay_cut]

    if motif == "iron_cross":
        for deg in (0.0, 90.0, 180.0, 270.0):
            arm = np.array([[0.0, -0.14 * r], [0.58 * r, -0.26 * r], [0.64 * r, 0.0], [0.58 * r, 0.26 * r], [0.0, 0.14 * r]])
            parts.append(_beveled_poly(arm, z_thick=1.8, bevel=0.35, z_base=z_bay - 0.3, bot_bevel=0.0).rotate([0.0, 0.0, deg]))
        parts.append(make_domed_bead_mm(0.0, 0.0, 0.18 * r, 0.18 * r, z_base=z_bay, z_foot=z_thick - 0.2, z_peak=z_thick + 0.7, n_ang=18, n_rad=6))
    elif motif == "rose":
        pet = _flower_poly(5, 0.28 * r, 0.62 * r, n_pts=45, power=0.55)
        parts.append(_beveled_poly(pet, z_thick=1.8, bevel=0.35, z_base=z_bay - 0.25, bot_bevel=0.0))
        parts.append(make_domed_bead_mm(0.0, 0.0, 0.22 * r, 0.22 * r, z_base=z_bay, z_foot=z_thick, z_peak=z_thick + 0.85, n_ang=20, n_rad=7))
    elif motif == "cross_goth":
        parts.append(_beveled_bar_2d((-0.52 * r, 0.0), (0.52 * r, 0.0), width=0.22 * r, z_thick=1.9, bevel=0.35, extend_ends=0.2, z_base=z_bay - 0.25))
        parts.append(_beveled_bar_2d((0.0, -0.58 * r), (0.0, 0.58 * r), width=0.22 * r, z_thick=1.9, bevel=0.35, extend_ends=0.2, z_base=z_bay - 0.25))
        parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 0.20 * r, 0.26 * r, z_base=z_bay, z_girdle=z_thick, z_apex=z_thick + 0.9))
    elif motif == "seminar_tri":
        tri = _regular_poly(3, 0.58 * r, phase_deg=90.0)
        parts.append(_beveled_frame_from_poly(tri, ring_w=2.1, z_thick=1.85, bevel=0.35, z_base=z_bay - 0.25))
        parts.append(make_domed_bead_mm(0.0, 0.0, 0.16 * r, 0.16 * r, z_base=z_bay, z_foot=z_thick - 0.2, z_peak=z_thick + 0.65, n_ang=18, n_rad=6))
    elif motif == "sun6":
        parts.append(make_radial_star_mm(0.0, 0.0, 6, 0.62 * r, 0.44 * r, 0.22 * r, z_base=z_bay - 0.25, z_skirt=z_bay + 0.4, z_valley=z_thick - 0.2, z_apex=z_thick + 0.85))
    elif motif == "paw":
        parts.append(make_domed_bead_mm(0.0, -0.14 * r, 0.28 * r, 0.22 * r, z_base=z_bay - 0.2, z_foot=z_thick - 0.2, z_peak=z_thick + 0.75, n_ang=20, n_rad=6))
        for deg in (52.0, 82.0, 108.0, 136.0):
            a = math.radians(deg)
            parts.append(make_domed_bead_mm(0.46 * r * math.cos(a), 0.44 * r * math.sin(a) - 0.04 * r, 0.13 * r, 0.15 * r, z_base=z_bay - 0.2, z_foot=z_thick - 0.2, z_peak=z_thick + 0.65, n_ang=14, n_rad=5))
    elif motif == "diamond_bomb":
        parts.append(make_beveled_diamond_bezel_mm(0.0, 0.0, 0.56 * r, 0.56 * r, 0.36 * r, 0.36 * r, 0.18 * r, 0.18 * r, z_base=z_bay - 0.25, z_skirt=z_bay + 0.4, z_ridge=z_thick + 0.3, z_groove=z_bay + 0.7))
        parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 0.22 * r, 0.22 * r, z_base=z_bay, z_girdle=z_thick, z_apex=z_thick + 0.95))
    elif motif == "thorn_star":
        parts.append(make_radial_star_mm(0.0, 0.0, 5, 0.62 * r, 0.62 * r, 0.24 * r, z_base=z_bay - 0.25, z_skirt=z_bay + 0.4, z_valley=z_thick - 0.2, z_apex=z_thick + 0.85))
    elif motif == "plum":
        for k in range(5):
            a = math.radians(90.0 + k * 72.0)
            parts.append(make_domed_bead_mm(0.34 * r * math.cos(a), 0.34 * r * math.sin(a), 0.22 * r, 0.22 * r, z_base=z_bay - 0.2, z_foot=z_thick - 0.2, z_peak=z_thick + 0.7, n_ang=18, n_rad=6))
        parts.append(make_domed_bead_mm(0.0, 0.0, 0.18 * r, 0.18 * r, z_base=z_bay, z_foot=z_thick, z_peak=z_thick + 0.95, n_ang=16, n_rad=6))
    else:  # star
        parts.append(make_radial_star_mm(0.0, 0.0, 4, 0.60 * r, 0.60 * r, 0.24 * r, z_base=z_bay - 0.25, z_skirt=z_bay + 0.4, z_valley=z_thick - 0.2, z_apex=z_thick + 0.8))

    if n_rim_beads > 0:
        r_bead = (0.62 if shape == "sq" else 0.84) * r
        phase = math.pi / 4.0 if shape == "sq" else 0.0
        for k in range(n_rim_beads):
            a = phase + 2.0 * math.pi * k / n_rim_beads
            parts.append(make_domed_bead_mm(r_bead * math.cos(a), r_bead * math.sin(a), 1.0, 1.0, z_base=z_bay, z_foot=z_thick - 0.35, z_peak=z_thick + 0.45, n_ang=12, n_rad=4))

    m = clip_flat_back(union_all(parts), z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.1, tunnel_h=1.25, pocket_len=1.8, axis="x")
    return _ground_manifold(m, center_xy=True)


def _p01_halo_clip_spec() -> dict[str, Any]:
    return {
        "id": "P01", "slug": "Universal_Halo_Headband_Rod_Clip", "qty": 1, "shared_utility": True,
        "zone": "Headband / Wig-Comb Floating Halo Mount",
        "mount": "Side-printed snap-on headband C-clip + 12-deg tilted Ø3.25 mm clear acrylic rod socket",
        "plate_group": "accent", "infill_override": "100%",
        "builder": lambda: build_halo_headband_mount_clip(band_w_mm=12.0, band_thick_mm=2.8, rod_dia_mm=3.25, tilt_deg=12.0),
    }


def _p06_harness_buckle_spec(slug: str, style: str = "cobra", webbing_w: float = 28.0, plate_group: str = "accent") -> dict[str, Any]:
    return {
        "id": "P06", "slug": slug, "qty": 1, "symmetric": True, "shared_utility": True,
        "zone": "Waist / Satchel Heavy Tactical Belt Hardware",
        "mount": f"Dual {int(webbing_w)} mm beveled webbing strap pass-through slots (slip-on)",
        "plate_group": plate_group,
        "builder": lambda st=style, ww=webbing_w: make_tactical_qr_buckle(ww, style=st, z_thick=8.2, part="frame_onepiece"),
    }


# ===========================================================================
# 2. C017 Iori Shiromi (Gehenna Prefect Team)
# ===========================================================================
def build_c017_iori_h01_halo() -> mf.Manifold:
    """Spiked crimson double-arc crosshair halo (~158 mm, split outer arcs + 4 crosshair spears + 8 serrated fang barbs)."""
    R = 76.5
    Z = 4.6
    parts: list[mf.Manifold] = [
        # Split outer crimson reticle arcs (open gaps at cardinal crosshair channels)
        build_halo_ring_element(0.80 * R, 0.88 * R, Z, 0.85, n_seg=96,
                                arc_gaps=[(82.0, 98.0), (172.0, 188.0), (262.0, 278.0), (352.0, 8.0)]),
        # Unbroken inner precision ring tying the reticle solidly
        build_halo_ring_element(0.58 * R, 0.65 * R, Z - 0.15, 0.78, n_seg=96),
        # Fine center sight halo ring
        build_halo_ring_element(0.28 * R, 0.34 * R, Z + 0.1, 0.65, n_seg=64),
    ]
    # 4 towering cardinal crosshair sniper spears piercing from inner sight ring beyond outer ring
    for deg in (0.0, 90.0, 180.0, 270.0):
        rad = math.radians(deg)
        ca, sa = math.cos(rad), math.sin(rad)
        r_tip = 1.03 * R if deg != 270.0 else 0.84 * R
        parts.append(_faceted_radial_spike(0.29 * R, r_tip, deg, base_half_w=5.4, z_thick=Z, z_peak=Z + 1.5))
        # Twin flanking bridge bars locking the split outer arc ends cleanly into each cardinal spear!
        for off_d in (-11.0, 11.0):
            a2 = math.radians(deg + off_d)
            parts.append(_sculpted_bar_ribbon(
                (0.60 * R * math.cos(a2), 0.60 * R * math.sin(a2)),
                (0.85 * R * math.cos(a2), 0.85 * R * math.sin(a2)),
                width=3.6, z_foot=1.4, z_peak=Z + 0.2, n_s=18, n_u=14,
            ))
        parts.append(make_beveled_diamond_bezel_mm(
            0.615 * R * ca, 0.615 * R * sa, 5.4, 5.4, 3.6, 3.6, 1.8, 1.8,
            z_base=0.0, z_skirt=2.0, z_ridge=Z + 0.9, z_groove=Z - 0.5, rot_deg=deg,
        ))
    # 4 diagonal curved Gehenna fang-barbs + sniper mil-dot beads
    for deg in (45.0, 135.0, 225.0, 315.0):
        rad = math.radians(deg)
        ca, sa = math.cos(rad), math.sin(rad)
        parts.append(_faceted_radial_spike(0.59 * R, 0.99 * R, deg, base_half_w=4.4, z_thick=Z, z_peak=Z + 1.25))
        parts.append(_faceted_radial_spike(0.62 * R, 0.42 * R, deg, base_half_w=3.2, z_thick=Z - 0.2, z_peak=Z + 0.7))
        parts.append(make_domed_bead_mm(0.84 * R * ca, 0.84 * R * sa, 3.4, 3.4, z_base=0.0, z_foot=Z - 0.3, z_peak=Z + 1.35, n_ang=22, n_rad=8))
    return _finish_custom_halo(parts, y_mount_attach=-0.85 * R, z_thick=Z, max_xy=180.0)


def build_c017_iori_h02_curved_holster_clasp() -> mf.Manifold:
    """Prefect Team curved thigh/hip tactical holster clasp (ergonomic limb wrap, Gehenna shield crest, 2 underside bridges)."""
    W, H, Z = 86.0, 56.0, 5.2
    hw, hh = 0.5 * W, 0.5 * H
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-hw + 6.0, hh], [hw - 6.0, hh], [hw, hh - 7.0], [hw, -hh + 10.0],
        [hw - 9.0, -hh], [0.0, -hh - 5.0], [-hw + 9.0, -hh], [-hw, -hh + 10.0], [-hw, hh - 7.0],
    ], dtype=np.float64)), max_edge=2.4)
    plate = _beveled_poly(outer, z_thick=Z, bevel=1.3, bot_bevel=0.35, name="iori_holster_base")
    # Recessed tactical ammo-strap bay with 3 sculpted cartridge-retainer ribs
    bay = _chamfered_box(W - 22.0, H - 20.0, 2.2, bevel=0.5, cx=0.0, cy=1.0, z0=Z - 1.5)
    parts: list[mf.Manifold] = [plate - bay]
    for rx in (-24.0, 24.0):
        parts.append(_sculpted_bar_ribbon((rx, -hh + 11.0), (rx, hh - 10.0), width=5.6, z_foot=Z - 1.6, z_peak=Z + 1.9, sharpness=0.45, n_s=24, n_u=18))
    # Central raised Gehenna Prefect shield & faceted iron-cross emblem
    sh_pts = _shield_poly(17.5, 19.5)
    parts.append(_beveled_poly(sh_pts, z_thick=3.2, bevel=0.85, z_base=Z - 1.6, bot_bevel=0.0, name="prefect_sh"))
    parts.append(make_orthogonal_4pt_star_mm(0.0, 1.0, 11.5, 13.5, 14.5, 3.8, 3.8, z_base=Z - 0.4, z_skirt=Z + 1.2, z_valley=Z + 2.0, z_apex=Z + 3.4))
    # Twin C^2 flanking Prefect wing-chevrons + 4 hex tactical bolts
    chev_r = _swept_centerline_ribbon(
        [(13.0, 8.0), (24.0, 12.0), (35.0, 6.0)], [2.8, 3.4, 1.4],
        prof_baroque_keel(z_foot=Z - 0.6, z_peak_fn=Z + 2.2, sharpness=0.65), n_s=28, n_u=16, name="iori_chev",
    )
    parts.append(mirror_x_union(chev_r))
    for sx in (-1.0, 1.0):
        for sy in (-16.0, 17.0):
            parts.append(_hex_bolt_boss(sx * (hw - 7.5), sy, 2.6, Z - 2.0, Z + 1.1))
    flat = clip_flat_back_mm(union_all(parts))
    # Attach twin guaranteed-interior 25 mm underside elastic bridges
    br_l = _make_clean_underside_bridge(-28.0, 0.0, tun_w=25.0, tun_h=3.2, length=10.0, axis="x", base_embed=1.6)
    br_r = _make_clean_underside_bridge(28.0, 0.0, tun_w=25.0, tun_h=3.2, length=10.0, axis="x", base_embed=1.6)
    rigged = union_all([flat, br_l, br_r])
    return apply_mw99_dome_wrap(rigged, r_horiz=72.0, r_vert=240.0, bridges=None, max_edge_mm=2.2)


def build_c017_iori_h03_iron_wing_brooch() -> mf.Manifold:
    """Gehenna iron-wing collar brooch: swept C^2 double iron wings + crimson diamond bezel + rear brooch/magnet."""
    parts: list[mf.Manifold] = []
    # 3 tiered swept iron-wing feathers on Right (+X), mirrored cleanly across X=0!
    wing_specs = [
        ([(4.0, 5.0), (16.0, 13.0), (30.0, 16.0), (42.0, 11.5)], [4.6, 5.2, 4.0, 1.1], 6.4),
        ([(5.0, -1.0), (17.0, 3.5), (29.0, 4.0), (38.0, -1.5)], [4.2, 4.6, 3.4, 1.0], 5.8),
        ([(4.0, -7.0), (14.0, -5.5), (24.0, -7.5), (31.0, -13.0)], [3.8, 4.0, 2.8, 0.95], 5.3),
    ]
    wing_r_solids = [
        _swept_centerline_ribbon(
            pts, hws,
            prof_baroque_keel(z_foot=1.8, z_peak_fn=lambda s, zp=zp: zp * (1.0 - 0.25 * s), sharpness=0.68),
            n_s=44, n_u=20, z_base=-1.0, name="iori_wing",
        )
        for pts, hws, zp in wing_specs
    ]
    # Structural wing root bar ensuring solid 1-island union across the central medallion
    wing_r_solids.append(_sculpted_bar_ribbon((0.0, -9.0), (19.0, 10.0), width=7.5, z_foot=1.8, z_peak=5.4, n_s=24, n_u=16))
    parts.append(mirror_x_union(union_all(wing_r_solids)))
    # Central Prefect iron-shield backing plate + beveled crimson diamond bezel + faceted gem
    parts.append(_beveled_poly(_shield_poly(15.0, 19.5), z_thick=5.4, bevel=1.1, bot_bevel=0.3, name="iori_br_core"))
    parts.append(make_beveled_diamond_bezel_mm(0.0, 0.0, 11.5, 15.0, 8.2, 11.0, 4.8, 6.8, z_base=0.0, z_skirt=2.4, z_ridge=7.6, z_groove=4.6))
    parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 4.6, 6.4, z_base=3.0, z_girdle=5.8, z_apex=9.2))
    # Top and bottom iron-spike finials + flanking stud beads
    parts.append(make_orthogonal_4pt_star_mm(0.0, 18.5, 5.2, 8.0, 5.5, 2.0, 2.0, z_base=0.0, z_skirt=2.0, z_valley=4.2, z_apex=6.6))
    parts.append(mirror_x_union(make_domed_bead_mm(13.5, 7.0, 2.4, 2.4, z_base=0.0, z_foot=4.8, z_peak=6.8, n_ang=20, n_rad=7)))
    brooch = clip_flat_back(union_all(parts), z_min=0.0)
    return _apply_brooch_and_magnet(brooch, pin_len=30.0, mag_dia=8.2)


def build_c017_iori_p02_prefect_collar_chevron() -> mf.Manifold:
    """Gehenna Prefect Team double-barbed collar tip chevron (x2, flush rear stitch tunnel)."""
    pts = _ensure_ccw(np.array([
        [0.0, 15.0], [-14.0, -4.0], [-11.5, -13.0], [0.0, -3.5], [11.5, -13.0], [14.0, -4.0],
    ], dtype=np.float64))
    base = _beveled_poly(pts, z_thick=5.0, bevel=1.0, bot_bevel=0.3)
    rib_r = _swept_centerline_ribbon([(0.0, 11.0), (6.5, 1.5), (11.0, -8.5)], [2.4, 2.8, 1.2],
                                     prof_baroque_keel(z_foot=3.2, z_peak_fn=6.2, sharpness=0.6), n_s=24, n_u=14)
    gem = make_faceted_diamond_gem_mm(0.0, 4.5, 3.0, 4.2, z_base=2.0, z_girdle=4.8, z_apex=6.8)
    m = clip_flat_back(union_all([base, mirror_x_union(rib_r), gem]), z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=2.5, bar_width=2.8, bar_thick=1.15, tunnel_w=2.1, tunnel_h=1.25, pocket_len=1.8, axis="x")
    return _ground_manifold(m, center_xy=True)


def build_c017_iori_p04_holster_strap_buckle() -> mf.Manifold:
    """Custom Gehenna barbed-frame 22 mm thigh-holster strap buckle (distinct from C001-C016 buckles)."""
    W, H, Z = 36.0, 46.0, 6.8
    hw, hh = 0.5 * W, 0.5 * H
    outer = _ensure_ccw(np.array([
        [-hw + 4.5, -hh], [hw - 4.5, -hh], [hw, -hh + 6.0], [hw + 2.2, 0.0],
        [hw, hh - 6.0], [hw - 4.5, hh], [-hw + 4.5, hh], [-hw, hh - 6.0],
        [-hw - 2.2, 0.0], [-hw, -hh + 6.0],
    ], dtype=np.float64))
    body = _beveled_poly(outer, z_thick=Z, bevel=1.2, bot_bevel=0.35)
    s1 = _beveled_slot_cutter(23.5, 5.8, 0.0, Z, flare=0.85, cx=0.0, cy=-12.5)
    s2 = _beveled_slot_cutter(23.5, 5.8, 0.0, Z, flare=0.85, cx=0.0, cy=12.5)
    cross = make_orthogonal_4pt_star_mm(0.0, 0.0, 7.5, 5.0, 5.0, 2.2, 2.2, z_base=2.0, z_skirt=Z - 0.5, z_valley=Z + 0.2, z_apex=Z + 1.5)
    rivs = mirror_x_union(make_domed_bead_mm(hw - 3.2, 0.0, 2.0, 2.0, z_base=2.0, z_foot=Z - 0.5, z_peak=Z + 1.1, n_ang=16, n_rad=6))
    return _ground_manifold(clip_flat_back((body - (s1 + s2)) + cross + rivs, z_min=0.0), center_xy=True)


# ===========================================================================
# 3. C018 Neru Mikamo (Millennium C&C)
# ===========================================================================
def build_c018_neru_h01_halo() -> mf.Manifold:
    """Sharp jagged twin-bolt tiger-claw crimson halo (~156 mm, sweeping C^2 claw-bolt arcs + jagged inner split ring)."""
    R = 77.5
    Z = 4.6
    parts: list[mf.Manifold] = [
        # Jagged twin split outer arcs (open top & side tiger-claw gaps!)
        build_halo_ring_element(0.75 * R, 0.83 * R, Z, 0.85, n_seg=96,
                                arc_gaps=[(52.0, 128.0), (225.0, 245.0), (295.0, 315.0)]),
        # Inner core ring anchoring all lightning fangs solidly
        build_halo_ring_element(0.54 * R, 0.61 * R, Z - 0.15, 0.78, n_seg=96),
    ]
    # Twin dramatic sweeping tiger-claw lightning horns arcing up and inward over the top gap!
    claw_r_pts = [
        (0.57 * R * math.cos(math.radians(15.0)), 0.57 * R * math.sin(math.radians(15.0))),
        (0.86 * R * math.cos(math.radians(40.0)), 0.86 * R * math.sin(math.radians(40.0))),
        (0.98 * R * math.cos(math.radians(60.0)), 0.98 * R * math.sin(math.radians(60.0))),
        (0.78 * R * math.cos(math.radians(72.0)), 0.78 * R * math.sin(math.radians(72.0))),
        (0.92 * R * math.cos(math.radians(82.0)), 0.92 * R * math.sin(math.radians(82.0))),
    ]
    claw_r_hw = [4.2, 5.4, 4.4, 3.6, 1.1]
    claw_r = _swept_centerline_ribbon(
        claw_r_pts, claw_r_hw,
        prof_baroque_keel(z_foot=1.8, z_peak_fn=lambda s: Z + 1.6 * (1.0 - 0.45 * s), sharpness=0.72),
        n_s=52, n_u=20, name="neru_claw",
    )
    # Secondary inner lightning bolt fang on each side
    bolt2_r = _swept_centerline_ribbon(
        [(0.57 * R * math.cos(math.radians(-20.0)), 0.57 * R * math.sin(math.radians(-20.0))),
         (0.95 * R * math.cos(math.radians(-5.0)), 0.95 * R * math.sin(math.radians(-5.0))),
         (0.86 * R * math.cos(math.radians(18.0)), 0.86 * R * math.sin(math.radians(18.0))),
         (1.02 * R * math.cos(math.radians(28.0)), 1.02 * R * math.sin(math.radians(28.0)))],
        [3.6, 4.8, 3.4, 1.0],
        prof_baroque_keel(z_foot=1.8, z_peak_fn=Z + 1.1, sharpness=0.70),
        n_s=44, n_u=18, name="neru_bolt2",
    )
    parts.append(mirror_x_union(claw_r + bolt2_r))
    # Lower diagonal claw spikes & bridge bars locking lower arc segments cleanly
    for deg in (200.0, 235.0, 270.0, 305.0, 340.0):
        rad = math.radians(deg)
        ca, sa = math.cos(rad), math.sin(rad)
        parts.append(_sculpted_bar_ribbon((0.55 * R * ca, 0.55 * R * sa), (0.81 * R * ca, 0.81 * R * sa), width=4.4, z_foot=1.6, z_peak=Z + 0.5, n_s=20, n_u=16))
        if deg in (200.0, 340.0):
            parts.append(_faceted_radial_spike(0.76 * R, 0.99 * R, deg, base_half_w=4.8, z_thick=Z, z_peak=Z + 1.35))
    # Central crown lightning-fang diamond bridging inner ring top
    parts.append(_faceted_radial_spike(0.55 * R, 0.80 * R, 90.0, base_half_w=5.5, z_thick=Z, z_peak=Z + 1.4))
    parts.append(make_faceted_diamond_gem_mm(0.0, 0.575 * R, 5.2, 6.8, z_base=0.0, z_girdle=Z - 0.3, z_apex=Z + 1.6))
    return _finish_custom_halo(parts, y_mount_attach=-0.81 * R, z_thick=Z, max_xy=172.0)


def build_c018_neru_h02_sukajan_dragon_buckle() -> mf.Manifold:
    """Sukajan dragon-crest oversized bomber zipper-pull & buckle (coiled C^2 serpentine dragon spine, dual slots + magnet)."""
    W, H, Z = 68.0, 54.0, 7.6
    hw, hh = 0.5 * W, 0.5 * H
    outer = _ensure_ccw(np.array([
        [-hw + 6.0, -hh], [hw - 6.0, -hh], [hw, -hh + 6.0], [hw, hh - 6.0],
        [hw - 6.0, hh], [8.0, hh + 5.0], [-8.0, hh + 5.0], [-hw + 6.0, hh],
        [-hw, hh - 6.0], [-hw, -hh + 6.0],
    ], dtype=np.float64))
    frame = _beveled_poly(outer, z_thick=Z, bevel=1.5, bot_bevel=0.4, name="suka_frame")
    # Recessed embroidered-patch bay
    bay = _chamfered_box(W - 18.0, H - 18.0, 2.8, bevel=0.6, cx=0.0, cy=0.0, z0=Z - 2.1)
    # Dual oversized bomber zipper-pull / 25mm belt slots at top & bottom borders
    slot_t = _beveled_slot_cutter(26.0, 5.4, 0.0, Z, flare=0.8, cx=0.0, cy=hh - 3.0)
    slot_b = _beveled_slot_cutter(26.0, 5.4, 0.0, Z, flare=0.8, cx=0.0, cy=-hh + 3.0)
    parts: list[mf.Manifold] = [frame - (bay + slot_t + slot_b)]
    # Sweeping C^2 S-curved sukajan dragon body coiling inside the recessed bay!
    drag_pts = [
        (-21.0, -11.0), (-15.0, -15.0), (-5.0, -11.0), (2.0, -2.0),
        (-6.0, 7.0), (4.0, 14.0), (16.0, 12.0), (22.0, 4.0),
    ]
    drag_hw = [1.4, 2.8, 4.2, 4.8, 4.5, 4.0, 3.5, 1.8]
    dragon = _swept_centerline_ribbon(
        drag_pts, drag_hw,
        prof_baroque_keel(z_foot=Z - 2.4, z_peak_fn=lambda s: Z + 1.8 + 0.5 * math.sin(s * math.pi * 5.0), sharpness=0.62),
        n_s=64, n_u=22, z_base=Z - 3.0, name="suka_dragon",
    )
    # Swept dorsal tiger/dragon flame-scales & stylized dragon crest head
    flame1 = _swept_centerline_ribbon(
        [(-16.0, 2.0), (-21.0, 10.0), (-14.0, 15.0)], [2.2, 3.0, 1.0],
        prof_baroque_keel(z_foot=Z - 2.2, z_peak_fn=Z + 1.2, sharpness=0.65), n_s=26, n_u=16, name="suka_fl1",
    )
    flame2 = _swept_centerline_ribbon(
        [(14.0, -3.0), (21.0, -10.0), (13.0, -15.0)], [2.2, 3.0, 1.0],
        prof_baroque_keel(z_foot=Z - 2.2, z_peak_fn=Z + 1.2, sharpness=0.65), n_s=26, n_u=16, name="suka_fl2",
    )
    eye_bead = make_domed_bead_mm(17.5, 9.5, 2.1, 2.1, z_base=Z - 2.0, z_foot=Z + 0.8, z_peak=Z + 2.4, n_ang=18, n_rad=7)
    bolts = union_all([_hex_bolt_boss(sx * (hw - 5.5), sy * (hh - 10.0), 2.3, Z - 2.0, Z + 0.6) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])
    parts.extend([dragon, flame1, flame2, eye_bead, bolts])
    m = clip_flat_back(union_all(parts), z_min=0.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground_manifold(m, center_xy=True)


def build_c018_neru_h03_cc_agent00_badge() -> mf.Manifold:
    """C&C Agent-00 tactical collar badge (stepped Millennium octagonal-wing crest + bold raised '00' + brooch/magnet)."""
    W, H, Z = 54.0, 48.0, 5.6
    hw, hh = 0.5 * W, 0.5 * H
    oct_pts = _ensure_ccw(np.array([
        [-0.55 * hw, hh], [0.55 * hw, hh], [hw, 0.42 * hh], [hw, -0.42 * hh],
        [0.55 * hw, -hh], [-0.55 * hw, -hh], [-hw, -0.42 * hh], [-hw, 0.42 * hh],
    ], dtype=np.float64))
    base = _beveled_poly(oct_pts, z_thick=Z, bevel=1.25, bot_bevel=0.35, name="cc00_base")
    bay = _beveled_poly(_offset_polygon_inward(oct_pts, 5.5), z_thick=2.2, bevel=0.45, z_base=Z - 1.5, bot_bevel=0.0)
    # Flanking sculpted C&C mechanical tech-wings
    wing_r = _swept_centerline_ribbon(
        [(hw - 3.0, 8.0), (hw + 8.0, 10.0), (hw + 14.0, 3.0), (hw + 9.0, -7.0), (hw - 3.0, -8.0)],
        [3.4, 3.8, 3.0, 2.8, 3.0],
        prof_baroque_keel(z_foot=1.8, z_peak_fn=Z + 0.6, sharpness=0.6), n_s=40, n_u=18, name="cc00_wing",
    )
    # Crisp raised '00' typography via build123d
    txt_00 = _make_raised_text_solid("00", font_size=19.0, extrude_h=2.1, z_base=Z - 1.7, cx=0.0, cy=0.5)
    # Top Millennium triangular sight stud + bottom crimson diamond gem + 4 hex corner rivets
    top_gem = make_faceted_diamond_gem_mm(0.0, hh - 3.2, 4.2, 2.8, z_base=Z - 1.2, z_girdle=Z + 0.2, z_apex=Z + 1.8)
    bot_gem = make_faceted_diamond_gem_mm(0.0, -hh + 3.2, 4.2, 2.8, z_base=Z - 1.2, z_girdle=Z + 0.2, z_apex=Z + 1.8)
    bolts = union_all([_hex_bolt_boss(sx * (hw - 6.0), sy * (hh - 7.0), 2.0, Z - 2.0, Z + 0.6) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])
    m = clip_flat_back(union_all([base - bay, mirror_x_union(wing_r), txt_00, top_gem, bot_gem, bolts]), z_min=0.0)
    return _apply_brooch_and_magnet(m, pin_len=28.0, mag_dia=8.2)


def build_c018_neru_p02_sukajan_cuff_snap() -> mf.Manifold:
    """Sukajan bomber metallic snap stud (hex-fluted cap + crimson star center + rear stitch tunnel)."""
    return _make_char_button(20.0, z_thick=5.2, shape="hex", motif="diamond_bomb", n_rim_beads=6)


def build_c018_neru_p03_tiger_claw_zip_pull() -> mf.Manifold:
    """C&C jagged tiger-claw bomber zipper pull fob (x4, top eyelet + rear magnet)."""
    pts = _ensure_ccw(np.array([
        [-6.5, 16.0], [6.5, 16.0], [9.5, 4.0], [6.0, -8.0], [0.0, -19.0], [-6.0, -8.0], [-9.5, 4.0],
    ], dtype=np.float64))
    body = _beveled_poly(pts, z_thick=4.6, bevel=0.95, bot_bevel=0.3)
    claw_r = _swept_centerline_ribbon([(3.2, 6.0), (5.5, -3.0), (0.0, -15.5)], [1.4, 1.8, 0.8],
                                      prof_baroque_keel(z_foot=3.0, z_peak_fn=5.8, sharpness=0.65), n_s=22, n_u=14)
    eye = make_jump_ring_eyelet(0.0, 19.0, outer_r=5.2, hole_r=2.5, z_base=0.0, z_top=4.2, bevel=0.65, n_seg=32)
    m = clip_flat_back(union_all([body, mirror_x_union(claw_r), eye]), z_min=0.0)
    return _ground_manifold(m, center_xy=True)


def build_c018_neru_p04_cc_belt_buckle() -> mf.Manifold:
    """C&C sharp lightning-notched 25 mm tactical apron/belt buckle (character-unique)."""
    W, H, Z = 42.0, 48.0, 7.6
    hw, hh = 0.5 * W, 0.5 * H
    outer = _ensure_ccw(np.array([
        [-hw + 4.0, -hh], [hw - 4.0, -hh], [hw, -hh + 5.0], [hw - 2.5, -5.0], [hw + 2.5, 0.0],
        [hw - 2.5, 5.0], [hw, hh - 5.0], [hw - 4.0, hh], [-hw + 4.0, hh], [-hw, hh - 5.0],
        [-hw + 2.5, 5.0], [-hw - 2.5, 0.0], [-hw + 2.5, -5.0], [-hw, -hh + 5.0],
    ], dtype=np.float64))
    body = _beveled_poly(outer, z_thick=Z, bevel=1.25, bot_bevel=0.35)
    s1 = _beveled_slot_cutter(26.2, 5.6, 0.0, Z, flare=0.85, cx=0.0, cy=-14.0)
    s2 = _beveled_slot_cutter(26.2, 5.6, 0.0, Z, flare=0.85, cx=0.0, cy=14.0)
    rib = _sculpted_bar_ribbon((-hw + 5.0, 0.0), (hw - 5.0, 0.0), width=5.0, z_foot=Z - 1.5, z_peak=Z + 1.4, n_s=24, n_u=16)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.0, 4.2, z_base=Z - 1.5, z_girdle=Z + 0.5, z_apex=Z + 2.2)
    return _ground_manifold(clip_flat_back((body - (s1 + s2)) + rib + gem, z_min=0.0), center_xy=True)


# ===========================================================================
# 4. C019 Izuna Kuda (Hyakkiyako Ninjutsu Research Club)
# ===========================================================================
def build_c019_izuna_h01_halo() -> mf.Manifold:
    """Swirling crimson shuriken-petal ninja halo (~170 mm, 4 C^2 sweeping swirling blades + inner flower ring)."""
    R = 83.0
    Z = 4.6
    parts: list[mf.Manifold] = [
        build_halo_ring_element(0.60 * R, 0.68 * R, Z, 0.85, n_seg=96),
        build_halo_ring_element(0.36 * R, 0.42 * R, Z - 0.15, 0.72, n_seg=80),
    ]
    # 4 sweeping C^2 swirling shuriken-petal blades orbiting cyclonically (rotated 90 deg each!)
    blade_pts_0 = [
        (0.38 * R, 0.0),
        (0.64 * R, -8.0),
        (0.86 * R, 4.0),
        (0.98 * R, 26.0),
        (0.84 * R, 46.0),
    ]
    blade_hw = [3.6, 6.2, 7.6, 5.2, 1.1]
    base_blade = _swept_centerline_ribbon(
        blade_pts_0, blade_hw,
        prof_concave_fluted_band(z_foot=1.8, z_rim_in=Z + 0.9, z_rim_out=Z + 1.3, z_floor=Z - 0.5, u_val=0.45),
        n_s=52, n_u=22, name="izuna_blade",
    )
    for k in range(4):
        deg = k * 90.0 + 18.0
        parts.append(base_blade.rotate([0.0, 0.0, deg]))
        # Sakura petal bud gem where each blade crosses the outer ring!
        a = math.radians(deg + 10.0)
        parts.append(make_domed_bead_mm(0.64 * R * math.cos(a), 0.64 * R * math.sin(a), 4.4, 4.4, z_base=0.0, z_foot=Z - 0.2, z_peak=Z + 1.6, n_ang=22, n_rad=8))
    # 4 intermediate sakura-stem radial struts + bottom mount anchor strut at 270 deg
    for deg in (55.0, 145.0, 235.0, 270.0, 325.0):
        rad = math.radians(deg)
        ca, sa = math.cos(rad), math.sin(rad)
        r_e = 0.76 * R if deg == 270.0 else 0.66 * R
        parts.append(_sculpted_bar_ribbon((0.38 * R * ca, 0.38 * R * sa), (r_e * ca, r_e * sa), width=4.0, z_foot=1.6, z_peak=Z + 0.3, n_s=20, n_u=16))
    return _finish_custom_halo(parts, y_mount_attach=-0.72 * R, z_thick=Z, max_xy=175.0)


def build_c019_izuna_h02_fox_shuriken_crest() -> mf.Manifold:
    """Hyakkiyako fox-shuriken hair-crest & scarf clasp (faceted 4-blade shuriken + geometric fox-ear crest + hair-clip tunnel)."""
    parts: list[mf.Manifold] = []
    # 4 faceted ninja shuriken blades with hollow inner flutes
    parts.append(make_orthogonal_4pt_star_mm(0.0, 0.0, 32.0, 32.0, 32.0, 11.5, 11.5, z_base=0.0, z_skirt=2.4, z_valley=4.6, z_apex=7.4, rot_deg=45.0))
    # Geometric origami kitsune-ear crown framing top half
    ear_r = _swept_centerline_ribbon(
        [(5.0, 9.0), (14.0, 23.0), (20.0, 28.0), (18.5, 14.0), (12.0, 4.0)],
        [2.6, 3.8, 1.3, 3.2, 2.8],
        prof_baroque_keel(z_foot=2.0, z_peak_fn=7.2, sharpness=0.68), n_s=44, n_u=18, name="fox_ear_r",
    )
    # Flowing C^2 Hyakkiyako scarf-ribbon tails draping below
    tail_r = _swept_centerline_ribbon(
        [(4.0, -8.0), (13.0, -18.0), (22.0, -24.0), (28.0, -21.0)],
        [3.6, 4.2, 3.0, 1.2],
        prof_baroque_keel(z_foot=1.8, z_peak_fn=5.8, sharpness=0.55), n_s=36, n_u=18, name="fox_tail_r",
    )
    parts.append(mirror_x_union(ear_r + tail_r))
    # Central sakura-blossom medallion & domed pearl core
    sak = _flower_poly(5, 8.5, 14.5, n_pts=60, power=0.58)
    parts.append(_beveled_poly(sak, z_thick=6.8, bevel=1.1, z_base=0.0, bot_bevel=0.3))
    parts.append(make_domed_bead_mm(0.0, 0.0, 5.2, 5.2, z_base=2.0, z_foot=6.2, z_peak=9.2, n_ang=26, n_rad=9))
    m = clip_flat_back(union_all(parts), z_min=0.0)
    m = _apply_hairclip_tunnel(m, cx=0.0, cy=0.0, bar_w=5.6, tun_w=8.8, tun_h=2.05, pocket_len=3.4)
    return _ground_manifold(m, center_xy=True)


def build_c019_izuna_h03_curved_kunai_cuff() -> mf.Manifold:
    """Curved ninja forearm kunai-sheath cuff (ergonomic forearm wrap, slatted armor ribs, diamond cord-wrap, 2 underside bridges)."""
    W, H, Z = 82.0, 62.0, 4.8
    hw, hh = 0.5 * W, 0.5 * H
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-hw + 5.0, hh], [0.0, hh + 5.0], [hw - 5.0, hh], [hw, hh - 7.0],
        [hw, -hh + 7.0], [hw - 5.0, -hh], [0.0, -hh - 5.0], [-hw + 5.0, -hh],
        [-hw, -hh + 7.0], [-hw, hh - 7.0],
    ], dtype=np.float64)), max_edge=2.4)
    base = _beveled_poly(outer, z_thick=Z, bevel=1.25, bot_bevel=0.35, name="kunai_cuff_base")
    parts: list[mf.Manifold] = [base]
    # 3 vertical slatted shinobi kunai-sheath ribs
    for rx in (-21.0, 0.0, 21.0):
        parts.append(_sculpted_bar_ribbon((rx, -hh + 6.0), (rx, hh - 6.0), width=7.2, z_foot=Z - 0.8, z_peak=Z + 2.4, sharpness=0.62, n_s=28, n_u=18))
    # Criss-cross tsuka-ito ninja cord-wrap diamond bands across the cuff
    for dy in (-14.0, 14.0):
        band_r = _swept_centerline_ribbon(
            [(0.0, dy + 4.5), (16.0, dy - 3.5), (34.0, dy + 3.0)], [2.6, 2.8, 2.2],
            prof_baroque_keel(z_foot=Z - 0.6, z_peak_fn=Z + 2.0, sharpness=0.5), n_s=28, n_u=16,
        )
        parts.append(mirror_x_union(band_r))
    # Center sculpted mini-shuriken medallion
    parts.append(make_orthogonal_4pt_star_mm(0.0, 0.0, 14.0, 14.0, 14.0, 4.8, 4.8, z_base=Z - 0.5, z_skirt=Z + 1.4, z_valley=Z + 2.4, z_apex=Z + 4.2, rot_deg=45.0))
    parts.append(make_domed_bead_mm(0.0, 0.0, 3.6, 3.6, z_base=Z, z_foot=Z + 2.6, z_peak=Z + 4.6, n_ang=22, n_rad=8))
    flat = clip_flat_back_mm(union_all(parts))
    br_l = _make_clean_underside_bridge(-26.0, 0.0, tun_w=22.0, tun_h=3.0, length=10.0, axis="x", base_embed=1.6)
    br_r = _make_clean_underside_bridge(26.0, 0.0, tun_w=22.0, tun_h=3.0, length=10.0, axis="x", base_embed=1.6)
    return apply_mw99_dome_wrap(union_all([flat, br_l, br_r]), r_horiz=54.0, r_vert=260.0, bridges=None, max_edge_mm=2.2)


def build_c019_izuna_p02_mini_shuriken_pin() -> mf.Manifold:
    """Mini faceted 4-point throwing-shuriken scarf pin (x2, flush rear stitch tunnel)."""
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 17.5, 17.5, 17.5, 6.2, 6.2, z_base=0.0, z_skirt=2.2, z_valley=4.4, z_apex=6.4, rot_deg=45.0)
    ring = build_halo_ring_element(3.6, 6.2, 5.4, 0.6, n_seg=32)
    m = clip_flat_back(star + ring, z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.1, tunnel_h=1.25, pocket_len=1.8, axis="x")
    return _ground_manifold(m, center_xy=True)


def build_c019_izuna_p03_kunai_tassel_charm() -> mf.Manifold:
    """Hyakkiyako mini sculpted kunai blade hanging charm (x4, reinforced ring pommel)."""
    pts = _ensure_ccw(np.array([
        [0.0, -21.0], [-7.5, -5.0], [-2.8, 4.0], [-2.8, 12.0], [2.8, 12.0], [2.8, 4.0], [7.5, -5.0],
    ], dtype=np.float64))
    blade = _beveled_poly(pts, z_thick=4.6, bevel=1.0, bot_bevel=0.3, center_peak_add=0.6)
    ring = make_jump_ring_eyelet(0.0, 15.5, outer_r=5.8, hole_r=3.0, z_base=0.0, z_top=4.4, bevel=0.7, n_seg=32)
    guard = _chamfered_box(11.0, 3.4, 5.2, bevel=0.6, cx=0.0, cy=3.5, z0=0.0)
    return _ground_manifold(clip_flat_back(union_all([blade, ring, guard]), z_min=0.0), center_xy=True)


def build_c019_izuna_p04_obi_cord_stud() -> mf.Manifold:
    """Hyakkiyako sakura-knot obi cord stud (x4, flush rear stitch tunnel)."""
    return _make_char_button(21.0, z_thick=5.4, shape="scallop", motif="plum", n_rim_beads=0)


# ===========================================================================
# 5. C020 Noa Ushio (Millennium Seminar)
# ===========================================================================
def build_c020_noa_h01_halo() -> mf.Manifold:
    """Clean triple-concentric pale-blue precision astrolabe halo (~158 mm, 3 nested rings + meridian arc + Vernier ticks)."""
    R = 79.0
    Z = 4.5
    parts: list[mf.Manifold] = [
        # Outer precision ring
        build_halo_ring_element(0.84 * R, 0.90 * R, Z, 0.80, n_seg=108),
        # Mid concentric astrolabe ring
        build_halo_ring_element(0.65 * R, 0.71 * R, Z + 0.15, 0.78, n_seg=96),
        # Inner ecliptic ring (subtly offset +4mm up for true astrolabe geometry!)
        build_halo_ring_element(0.42 * R, 0.48 * R, Z - 0.1, 0.72, n_seg=84).translate([0.0, 4.0, 0.0]),
    ]
    # Sweeping tilted meridian arc crossing symmetrically through the astrolabe rings
    mer_r = _sculpted_arc_ribbon(
        r_mid=lambda s: (0.46 + 0.42 * math.sin(s * math.pi * 0.65)) * R,
        deg0=-78.0, deg1=82.0, width_fn=4.2, z_foot=1.6, z_peak_fn=Z + 0.5, n_ctrl=11, n_s=52, n_u=18, name="noa_mer",
    )
    parts.append(mirror_x_union(mer_r))
    # 4 sleek cardinal astrolabe sight axes + faceted celestial compass beads
    for deg in (0.0, 90.0, 180.0, 270.0):
        rad = math.radians(deg)
        ca, sa = math.cos(rad), math.sin(rad)
        r_in = 0.43 * R if deg != 270.0 else 0.41 * R
        r_out = 0.98 * R if deg != 270.0 else 0.89 * R
        parts.append(_sculpted_bar_ribbon((r_in * ca, r_in * sa), (r_out * ca, r_out * sa), width=4.4, z_foot=1.6, z_peak=Z + 0.6, n_s=24, n_u=16))
        parts.append(make_beveled_diamond_bezel_mm(
            0.68 * R * ca, 0.68 * R * sa, 5.2, 5.2, 3.5, 3.5, 1.8, 1.8,
            z_base=0.0, z_skirt=2.0, z_ridge=Z + 1.0, z_groove=Z - 0.4, rot_deg=deg,
        ))
    # 12 Vernier degree tick bars around outer astrolabe scale + domed star pips
    for k in range(12):
        deg = k * 30.0
        if k % 3 == 0:
            continue
        rad = math.radians(deg)
        ca, sa = math.cos(rad), math.sin(rad)
        parts.append(_sculpted_bar_ribbon((0.67 * R * ca, 0.67 * R * sa), (0.88 * R * ca, 0.88 * R * sa), width=3.0, z_foot=1.4, z_peak=Z, n_s=16, n_u=12))
        parts.append(make_domed_bead_mm(0.87 * R * ca, 0.87 * R * sa, 2.5, 2.5, z_base=0.0, z_foot=Z - 0.3, z_peak=Z + 1.15, n_ang=18, n_rad=6))
    return _finish_custom_halo(parts, y_mount_attach=-0.88 * R, z_thick=Z, max_xy=182.0)


def build_c020_noa_h02_seminar_pen_lapel_crest() -> mf.Manifold:
    """Seminar geometric fountain-pen & clipboard lapel crest (stepped clipboard tablet + C^2 fluted fountain-pen nib + brooch/magnet)."""
    # Stepped architectural clipboard diamond-tablet base
    W, H, Z = 48.0, 62.0, 5.4
    hw, hh = 0.5 * W, 0.5 * H
    board_pts = _ensure_ccw(np.array([
        [-hw + 4.5, hh], [hw - 4.5, hh], [hw, hh - 4.5], [hw, -hh + 10.0],
        [0.0, -hh], [-hw, -hh + 10.0], [-hw, hh - 4.5],
    ], dtype=np.float64))
    board = _beveled_poly(board_pts, z_thick=Z, bevel=1.15, bot_bevel=0.35, name="noa_clipbd")
    bay = _beveled_poly(_offset_polygon_inward(board_pts, 5.2), z_thick=2.0, bevel=0.4, z_base=Z - 1.35, bot_bevel=0.0)
    # Top clipboard steel clamp clip arch
    clip_head = _chamfered_box(24.0, 9.0, 3.2, bevel=0.7, cx=0.0, cy=hh - 1.5, z0=Z - 1.4)
    clip_eye = make_jump_ring_eyelet(0.0, hh + 5.5, outer_r=5.2, hole_r=2.5, z_base=0.0, z_top=4.6, bevel=0.7, n_seg=32)
    parts: list[mf.Manifold] = [board - bay, clip_head, clip_eye]
    # Raised architectural checklist lines etched into clipboard bay
    for ly in (11.0, 3.0, -5.0, -13.0):
        parts.append(_sculpted_bar_ribbon((-13.0, ly), (13.0, ly), width=2.2, z_foot=Z - 1.5, z_peak=Z + 0.1, n_s=16, n_u=10))
    # Dramatic diagonal sculpted fountain-pen & faceted nib sweeping across the clipboard!
    pen_body = _swept_centerline_ribbon(
        [(-15.0, -18.0), (-5.0, -5.0), (8.0, 11.0), (18.0, 23.0)],
        [1.1, 4.4, 4.8, 3.2],
        prof_baroque_keel(z_foot=Z - 1.2, z_peak_fn=lambda s: Z + 3.4 * math.sin(max(0.15, min(0.95, s)) * math.pi * 0.85), sharpness=0.58),
        n_s=52, n_u=22, z_base=Z - 2.0, name="noa_pen",
    )
    # Fountain-pen nib diamond slit jewel & collar ring
    nib_gem = make_beveled_diamond_bezel_mm(-10.0, -11.5, 4.6, 7.2, 3.0, 4.8, 1.4, 2.4, z_base=Z - 1.2, z_skirt=Z + 0.4, z_ridge=Z + 2.8, z_groove=Z + 1.2, rot_deg=-38.0)
    pen_collar = make_domed_bead_mm(-4.0, -3.8, 4.5, 2.6, z_base=Z - 1.0, z_foot=Z + 1.2, z_peak=Z + 3.8, n_ang=22, n_rad=8).rotate([0.0, 0.0, -38.0])
    parts.extend([pen_body, nib_gem, pen_collar])
    m = clip_flat_back(union_all(parts), z_min=0.0)
    return _apply_brooch_and_magnet(m, pin_len=28.0, mag_dia=8.2, cy=-2.0)


def build_c020_noa_h03_architectural_belt_buckle() -> mf.Manifold:
    """Minimalist architectural Millennium Seminar belt buckle (stepped Bauhaus frame, fluted louvers, dual 25 mm strap slots)."""
    W, H, Z = 68.0, 44.0, 7.6
    hw, hh = 0.5 * W, 0.5 * H
    # Clean cantilevered octagonal-architectural outer chassis
    pts = _ensure_ccw(np.array([
        [-hw + 4.0, -hh], [hw - 4.0, -hh], [hw, -hh + 4.0], [hw, hh - 4.0],
        [hw - 4.0, hh], [-hw + 4.0, hh], [-hw, hh - 4.0], [-hw, -hh + 4.0],
    ], dtype=np.float64))
    body = _beveled_poly(pts, z_thick=Z, bevel=1.35, bot_bevel=0.4, name="noa_bkl_body")
    # Twin vertical 25 mm belt slots left & right
    s_l = _beveled_slot_cutter(5.6, 26.5, 0.0, Z, flare=0.8, cx=-hw + 9.5, cy=0.0)
    s_r = _beveled_slot_cutter(5.6, 26.5, 0.0, Z, flare=0.8, cx=hw - 9.5, cy=0.0)
    # Recessed architectural gallery window
    win = _chamfered_box(34.0, 28.0, 2.6, bevel=0.55, cx=0.0, cy=0.0, z0=Z - 2.0)
    parts: list[mf.Manifold] = [body - (s_l + s_r + win)]
    # Sculpted Seminar double-arch cantilevered louvers + central faceted diamond bezel inside gallery!
    for ly in (-9.0, -3.0, 3.0, 9.0):
        parts.append(_sculpted_bar_ribbon((-16.5, ly), (16.5, ly), width=2.8, z_foot=Z - 2.1, z_peak=Z + 0.35, sharpness=0.45, n_s=24, n_u=14))
    parts.append(make_beveled_diamond_bezel_mm(0.0, 0.0, 12.5, 11.0, 9.2, 8.0, 5.4, 4.6, z_base=Z - 2.2, z_skirt=Z - 0.8, z_ridge=Z + 1.6, z_groove=Z - 0.5))
    parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 4.8, 4.2, z_base=Z - 1.5, z_girdle=Z + 0.5, z_apex=Z + 2.4))
    # Twin fluted curved side bevel moldings + 4 corner architectural micro-bolts
    arc_r = _sculpted_arc_ribbon(18.0, -45.0, 45.0, 3.2, z_foot=Z - 1.0, z_peak_fn=Z + 1.1, n_ctrl=9, n_s=32, n_u=16, cx=4.0)
    parts.append(mirror_x_union(arc_r))
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            parts.append(_hex_bolt_boss(sx * (hw - 4.5), sy * (hh - 5.5), 2.1, Z - 2.0, Z + 0.5))
    return _ground_manifold(clip_flat_back(union_all(parts), z_min=0.0), center_xy=True)


def build_c020_noa_p02_seminar_blazer_button() -> mf.Manifold:
    return _make_char_button(22.0, z_thick=5.2, shape="round", motif="seminar_tri", n_rim_beads=8)


def build_c020_noa_p03_architectural_tie_bar() -> mf.Manifold:
    """Sleek Seminar geometric tie bar with stepped diamond clasp & rear hair-clip/tie tunnel."""
    bar = _chamfered_box(54.0, 11.5, 5.0, bevel=0.95, cx=0.0, cy=0.0, z0=0.0)
    flute = _sculpted_bar_ribbon((-23.0, 0.0), (23.0, 0.0), width=4.6, z_foot=3.6, z_peak=6.2, sharpness=0.55, n_s=32, n_u=16)
    gem = make_faceted_diamond_gem_mm(14.0, 0.0, 4.2, 3.8, z_base=2.5, z_girdle=5.0, z_apex=7.0)
    m = clip_flat_back(bar + flute + gem, z_min=0.0)
    return _apply_hairclip_tunnel(m, cx=0.0, cy=0.0, bar_w=5.0, tun_w=7.6, tun_h=1.9, pocket_len=3.0)


def build_c020_noa_p04_notebook_charm_fob() -> mf.Manifold:
    """Mini Millennium Seminar geometric notebook keychain charm fob."""
    bk = _chamfered_box(26.0, 34.0, 4.6, bevel=0.85, cx=0.0, cy=0.0, z0=0.0)
    spine = _chamfered_box(5.0, 34.0, 5.4, bevel=0.7, cx=-10.0, cy=0.0, z0=0.0)
    tri = _beveled_frame_from_poly(_regular_poly(3, 8.5, phase_deg=90.0, cx=2.0), ring_w=2.2, z_thick=1.6, bevel=0.35, z_base=4.2)
    eye = make_jump_ring_eyelet(0.0, 20.0, outer_r=5.2, hole_r=2.5, z_base=0.0, z_top=4.2, bevel=0.65, n_seg=32)
    return _ground_manifold(clip_flat_back(union_all([bk, spine, tri, eye]), z_min=0.0), center_xy=True)


# ===========================================================================
# 6. C021 Koyuki Kurosaki (Millennium Seminar)
# ===========================================================================
def build_c021_koyuki_h01_halo() -> mf.Manifold:
    """Playful four-suit diamond-and-exclamation geometric pink halo (~165 mm, suit emblems + '!' pips, asymmetric)."""
    R = 80.0
    Z = 4.6
    parts: list[mf.Manifold] = [
        build_halo_ring_element(0.76 * R, 0.84 * R, Z, 0.85, n_seg=96),
        build_halo_ring_element(0.54 * R, 0.60 * R, Z - 0.15, 0.75, n_seg=84),
    ]
    # 4 cardinal casino suit medallions orbiting the ring (Diamond @ 90, Heart @ 0, Spade @ 180, Club @ 270-offset)
    # Top (90 deg): Bold faceted casino Diamond + twin playful '!' exclamation marks flanking at 55 & 125 deg!
    parts.append(make_beveled_diamond_bezel_mm(0.0, 0.80 * R, 12.5, 16.5, 8.8, 12.0, 5.0, 7.0, z_base=0.0, z_skirt=2.2, z_ridge=Z + 1.4, z_groove=Z - 0.4))
    parts.append(make_faceted_diamond_gem_mm(0.0, 0.80 * R, 4.8, 6.8, z_base=2.0, z_girdle=Z + 0.4, z_apex=Z + 2.4))
    # Right (0 deg): Sculpted Heart suit
    ht = _beveled_poly(_heart_poly(12.5, 12.0, cx=0.80 * R, cy=0.0), z_thick=Z + 0.8, bevel=1.1, bot_bevel=0.3)
    parts.append(ht)
    # Left (180 deg): Sculpted Spade suit (inverted heart + flared stem)
    sp_top = _beveled_poly(_heart_poly(11.5, 11.0, cx=0.0, cy=0.0), z_thick=Z + 0.8, bevel=1.0, bot_bevel=0.3).rotate([0.0, 0.0, 180.0]).translate([-0.80 * R, 1.5, 0.0])
    sp_stem = _beveled_poly(np.array([[-0.80 * R - 5.5, -12.0], [-0.80 * R + 5.5, -12.0], [-0.80 * R + 2.0, -2.0], [-0.80 * R - 2.0, -2.0]]), z_thick=Z + 0.6, bevel=0.7)
    parts.extend([sp_top, sp_stem])
    # Diagonal playful '!' exclamation marks (tapered bar + domed dot!) at 45, 135, 225, 315 deg
    for deg in (45.0, 135.0, 225.0, 315.0):
        rad = math.radians(deg)
        ca, sa = math.cos(rad), math.sin(rad)
        parts.append(_sculpted_bar_ribbon((0.55 * R * ca, 0.55 * R * sa), (0.82 * R * ca, 0.82 * R * sa), width=4.4, z_foot=1.6, z_peak=Z + 0.6, n_s=20, n_u=16))
        if deg in (45.0, 135.0):
            # Punchy outward '!' exclamation spire + dot bead!
            parts.append(_faceted_radial_spike(0.84 * R, 1.04 * R, deg, base_half_w=4.4, z_thick=Z + 0.3, z_peak=Z + 1.5))
            parts.append(make_domed_bead_mm(0.71 * R * ca, 0.71 * R * sa, 4.2, 4.2, z_base=0.0, z_foot=Z - 0.2, z_peak=Z + 1.8, n_ang=22, n_rad=8))
        else:
            # Trefoil club-lobe cluster on lower diagonals
            cx_c, cy_c = 0.80 * R * ca, 0.80 * R * sa
            for ox, oy in ((0.0, 4.5), (-4.4, -2.2), (4.4, -2.2)):
                parts.append(make_domed_bead_mm(cx_c + ox, cy_c + oy, 4.2, 4.2, z_base=0.0, z_foot=Z - 0.2, z_peak=Z + 1.4, n_ang=18, n_rad=7))
    # Cardinal bridge struts (0, 90, 180, 270)
    for deg in (0.0, 90.0, 180.0, 270.0):
        rad = math.radians(deg)
        ca, sa = math.cos(rad), math.sin(rad)
        parts.append(_sculpted_bar_ribbon((0.55 * R * ca, 0.55 * R * sa), (0.82 * R * ca, 0.82 * R * sa), width=5.0, z_foot=1.6, z_peak=Z + 0.5, n_s=20, n_u=16))
    return _finish_custom_halo(parts, y_mount_attach=-0.81 * R, z_thick=Z, max_xy=170.0)


def build_c021_koyuki_h02_glitch_dice_clasp() -> mf.Manifold:
    """Millennium glitch-dice & lockpick charm belt clasp (stepped glitch shield, faceted isometric die, crossed lockpicks, belt slots + magnet)."""
    W, H, Z = 68.0, 48.0, 7.2
    hw, hh = 0.5 * W, 0.5 * H
    # Glitch-stepped cyberpunk-Millennium contour
    outer = _ensure_ccw(np.array([
        [-hw + 4.0, -hh], [hw - 8.0, -hh], [hw - 8.0, -hh + 4.0], [hw, -hh + 4.0],
        [hw, hh - 4.0], [hw - 4.0, hh], [-hw + 8.0, hh], [-hw + 8.0, hh - 4.0],
        [-hw, hh - 4.0], [-hw, -hh + 4.0],
    ], dtype=np.float64))
    base = _beveled_poly(outer, z_thick=Z, bevel=1.25, bot_bevel=0.35, name="koyuki_glitch")
    s_l = _beveled_slot_cutter(5.4, 24.0, 0.0, Z, flare=0.8, cx=-hw + 9.0, cy=0.0)
    s_r = _beveled_slot_cutter(5.4, 24.0, 0.0, Z, flare=0.8, cx=hw - 9.0, cy=0.0)
    parts: list[mf.Manifold] = [base - (s_l + s_r)]
    # Twin crossed sculpted lockpick / skeleton-key bars behind the die!
    for deg in (-32.0, 32.0):
        key_bar = _sculpted_bar_ribbon((-20.0, 0.0), (20.0, 0.0), width=4.6, z_foot=Z - 1.0, z_peak=Z + 1.5, n_s=28, n_u=16)
        key_bit = _chamfered_box(6.5, 5.5, 2.2, bevel=0.45, cx=15.0, cy=-3.2, z0=Z - 0.6)
        key_bow = make_jump_ring_eyelet(-19.0, 0.0, outer_r=5.2, hole_r=2.2, z_base=Z - 1.2, z_top=Z + 1.4, bevel=0.55, n_seg=28)
        parts.append((key_bar + key_bit + key_bow).rotate([0.0, 0.0, deg]))
    # Central raised isometric hexagonal casino die with 3 faceted diamond faces + sunken pip dimples!
    hex_d = _regular_poly(6, 15.5, phase_deg=30.0)
    die = _beveled_poly(hex_d, z_thick=4.2, bevel=1.3, z_base=Z - 1.0, bot_bevel=0.0, center_peak_add=0.7, name="koyuki_die")
    # Sunken pip dimples across the 3 isometric faces of the die
    pip_cuts = union_all([
        mf.Manifold.sphere(1.85, circular_segments=16).translate([px, py, Z + 3.6])
        for (px, py) in [(0.0, 7.2), (-6.2, -2.5), (-3.0, -6.2), (6.2, -2.0), (3.4, -6.5), (7.6, -6.0)]
    ])
    parts.append(die - pip_cuts)
    # Playful glitch diamond pips & C^2 sculpted corner scroll brackets flanking top & bottom
    for sy in (-16.5, 16.5):
        parts.append(make_faceted_diamond_gem_mm(0.0, sy, 3.8, 3.2, z_base=Z - 1.0, z_girdle=Z + 0.4, z_apex=Z + 1.9))
    g_rib_r = _swept_centerline_ribbon(
        [(13.0, -17.0), (20.5, -14.0), (21.5, 14.0), (13.0, 17.0)], [1.8, 2.4, 2.4, 1.8],
        prof_baroque_keel(z_foot=Z - 1.0, z_peak_fn=Z + 1.5, sharpness=0.55), n_s=36, n_u=16, name="koy_grib",
    )
    parts.append(mirror_x_union(g_rib_r))
    m = clip_flat_back(union_all(parts), z_min=0.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground_manifold(m, center_xy=True)


def build_c021_koyuki_h03_diamond_bow_brooch() -> mf.Manifold:
    """Geometric diamond bow brooch (C^2 folded origami-diamond ribbon loops + faceted gem knot + brooch/magnet)."""
    parts: list[mf.Manifold] = []
    # Crisp faceted folded bow wing loops (Right side mirrored cleanly to Left)
    loop_top_r = _swept_centerline_ribbon(
        [(3.0, 2.0), (14.0, 12.0), (28.0, 13.5), (34.0, 3.0), (24.0, -6.0), (4.0, -2.0)],
        [3.6, 5.2, 6.0, 4.6, 4.2, 3.2],
        prof_concave_fluted_band(z_foot=1.8, z_rim_in=6.8, z_rim_out=7.4, z_floor=4.6, u_val=0.5),
        n_s=56, n_u=22, name="koy_bow_r",
    )
    tail_r = _swept_centerline_ribbon(
        [(4.0, -4.0), (11.0, -15.0), (19.0, -24.0), (23.0, -28.0)],
        [3.8, 4.8, 4.2, 1.4],
        prof_baroque_keel(z_foot=1.8, z_peak_fn=5.8, sharpness=0.65),
        n_s=36, n_u=18, name="koy_tail_r",
    )
    parts.append(mirror_x_union(loop_top_r + tail_r))
    # Solid diamond center backing + deep V-groove diamond knot bezel + raised faceted casino jewel!
    parts.append(_beveled_poly(_regular_poly(4, 16.5, 17.5, phase_deg=0.0), z_thick=4.8, bevel=1.0, bot_bevel=0.3))
    parts.append(make_beveled_diamond_bezel_mm(0.0, 0.0, 12.0, 14.0, 8.6, 10.2, 5.0, 6.2, z_base=0.0, z_skirt=2.4, z_ridge=8.2, z_groove=5.2))
    parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 4.8, 5.8, z_base=3.0, z_girdle=6.4, z_apex=9.8))
    parts.append(mirror_x_union(make_domed_bead_mm(28.0, 13.0, 2.8, 2.8, z_base=2.0, z_foot=5.2, z_peak=7.8, n_ang=20, n_rad=7)))
    m = clip_flat_back(union_all(parts), z_min=0.0)
    return _apply_brooch_and_magnet(m, pin_len=28.0, mag_dia=8.2)


def build_c021_koyuki_p02_suit_diamond_hairpin() -> mf.Manifold:
    """Playful faceted casino-diamond bar hairpin (x4, flush rear hair-clip tunnel)."""
    bar = _chamfered_box(42.0, 12.0, 4.8, bevel=0.9, cx=0.0, cy=0.0, z0=0.0)
    flute = _sculpted_bar_ribbon((-18.0, 0.0), (18.0, 0.0), width=4.6, z_foot=3.2, z_peak=5.6, sharpness=0.5, n_s=24, n_u=14)
    gems = union_all([
        make_faceted_diamond_gem_mm(gx, 0.0, 4.2, 4.8, z_base=2.5, z_girdle=4.8, z_apex=7.0)
        for gx in (-12.5, 0.0, 12.5)
    ])
    m = clip_flat_back(bar + flute + gems, z_min=0.0)
    return _apply_hairclip_tunnel(m, cx=0.0, cy=0.0, bar_w=4.6, tun_w=7.2, tun_h=1.9, pocket_len=2.8)


def build_c021_koyuki_p03_glitch_cuff_stud() -> mf.Manifold:
    """Stepped square glitch-pixel jacket cuff stud (x4, rear stitch tunnel)."""
    return _make_char_button(19.0, z_thick=5.2, shape="sq", motif="diamond_bomb", n_rim_beads=4)


def build_c021_koyuki_p04_seminar_satchel_tag() -> mf.Manifold:
    """Playful notched casino-card luggage tag charm (x1, top eyelet + rear magnet)."""
    pts = _ensure_ccw(np.array([[-13.0, -21.0], [13.0, -21.0], [13.0, 15.0], [7.0, 21.0], [-7.0, 21.0], [-13.0, 15.0]]))
    body = _beveled_poly(pts, z_thick=4.6, bevel=0.95, bot_bevel=0.3)
    dia = make_beveled_diamond_bezel_mm(0.0, -1.0, 9.0, 12.0, 6.4, 8.6, 3.6, 5.0, z_base=2.0, z_skirt=4.0, z_ridge=6.2, z_groove=4.2)
    gem = make_faceted_diamond_gem_mm(0.0, -1.0, 3.4, 4.8, z_base=3.0, z_girdle=5.0, z_apex=7.0)
    eye = make_jump_ring_eyelet(0.0, 24.0, outer_r=5.2, hole_r=2.5, z_base=0.0, z_top=4.2, bevel=0.65, n_seg=32)
    m = clip_flat_back(union_all([body, dia, gem, eye]), z_min=0.0)
    return _ground_manifold(apply_magnet_pocket(m, cx=0.0, cy=-1.0, dia=6.2, depth=1.9), center_xy=True)


# ===========================================================================
# 7. C022 Nagisa Kirifuji (Trinity Tea Party)
# ===========================================================================
def build_c022_nagisa_h01_halo() -> mf.Manifold:
    """Ornate triple-wing gilded teacup-crest Trinity halo (~160 mm, gilded double ring + C^2 triple wing plumes + teacup cross finial)."""
    R = 79.0
    Z = 4.6
    parts: list[mf.Manifold] = [
        build_halo_ring_element(0.76 * R, 0.83 * R, Z, 0.85, n_seg=108),
        build_halo_ring_element(0.56 * R, 0.62 * R, Z - 0.15, 0.78, n_seg=96),
    ]
    # Sweeping triple-tier baroque angel wing plumes rising symmetrically off both sides of the gilded ring!
    wing_plumes_r = [
        ([(0.59 * R * math.cos(math.radians(10.0)), 0.59 * R * math.sin(math.radians(10.0))),
          (0.92 * R * math.cos(math.radians(24.0)), 0.92 * R * math.sin(math.radians(24.0))),
          (1.04 * R * math.cos(math.radians(44.0)), 1.04 * R * math.sin(math.radians(44.0))),
          (0.94 * R * math.cos(math.radians(64.0)), 0.94 * R * math.sin(math.radians(64.0)))], [4.2, 5.4, 4.4, 1.1]),
        ([(0.59 * R * math.cos(math.radians(-6.0)), 0.59 * R * math.sin(math.radians(-6.0))),
          (0.94 * R * math.cos(math.radians(6.0)), 0.94 * R * math.sin(math.radians(6.0))),
          (1.03 * R * math.cos(math.radians(22.0)), 1.03 * R * math.sin(math.radians(22.0)))], [3.8, 4.6, 1.1]),
        ([(0.59 * R * math.cos(math.radians(-22.0)), 0.59 * R * math.sin(math.radians(-22.0))),
          (0.90 * R * math.cos(math.radians(-14.0)), 0.90 * R * math.sin(math.radians(-14.0))),
          (0.97 * R * math.cos(math.radians(-2.0)), 0.97 * R * math.sin(math.radians(-2.0)))], [3.4, 4.0, 1.0]),
    ]
    plumes_r = union_all([
        _swept_centerline_ribbon(pts, hws, prof_baroque_keel(z_foot=1.8, z_peak_fn=Z + 1.3, sharpness=0.62), n_s=44, n_u=20, name="nag_plume")
        for pts, hws in wing_plumes_r
    ])
    parts.append(mirror_x_union(plumes_r))
    # Stylized gilded Tea-Party teacup-and-cross crown finial at top (+Y)!
    cup_y = 0.72 * R
    cup_pts = _ensure_ccw(np.array([
        [-13.0, cup_y + 10.0], [13.0, cup_y + 10.0], [10.0, cup_y - 4.0], [5.5, cup_y - 9.0],
        [-5.5, cup_y - 9.0], [-10.0, cup_y - 4.0],
    ], dtype=np.float64))
    parts.append(_beveled_poly(cup_pts, z_thick=Z + 0.9, bevel=1.1, bot_bevel=0.3))
    parts.append(make_orthogonal_4pt_star_mm(0.0, cup_y + 18.0, 10.0, 14.0, 10.0, 3.2, 3.2, z_base=0.0, z_skirt=2.2, z_valley=Z, z_apex=Z + 2.0))
    # Filigree saucer bridge + pearl beads around inner ring
    for deg in (90.0, 210.0, 270.0, 330.0):
        rad = math.radians(deg)
        ca, sa = math.cos(rad), math.sin(rad)
        parts.append(_sculpted_bar_ribbon((0.57 * R * ca, 0.57 * R * sa), (0.81 * R * ca, 0.81 * R * sa), width=4.6, z_foot=1.6, z_peak=Z + 0.5, n_s=20, n_u=16))
    for k in range(12):
        a = math.radians(k * 30.0)
        parts.append(make_domed_bead_mm(0.59 * R * math.cos(a), 0.59 * R * math.sin(a), 2.8, 2.8, z_base=0.0, z_foot=Z - 0.3, z_peak=Z + 1.25, n_ang=18, n_rad=6))
    return _finish_custom_halo(parts, y_mount_attach=-0.81 * R, z_thick=Z, max_xy=186.0)


def build_c022_nagisa_h02_rose_crown_cape_clasp() -> mf.Manifold:
    """Tea Party baroque rose-and-crown cape clasp (layered C^2 8-petal rose + 3-spire royal crown + filigree scrolls + brooch/magnet)."""
    parts: list[mf.Manifold] = []
    # Ornate scalloped baroque cartouche base
    cart = _flower_poly(8, 21.0, 26.5, cy=-3.0, n_pts=72, power=0.48)
    parts.append(_beveled_poly(cart, z_thick=5.4, bevel=1.2, bot_bevel=0.35, name="nag_cart"))
    # Layered baroque sculpted Tudor rose (outer 5 petals + inner 5 rotated petals + spiral rosebud dome!)
    for tier, (n_p, r_i, r_o, ph, zt) in enumerate([(5, 11.0, 20.5, 18.0, 7.6), (5, 6.5, 13.5, 54.0, 9.2)]):
        pet = _flower_poly(n_p, r_i, r_o, cy=-3.0, phase_deg=ph, n_pts=60, power=0.65)
        parts.append(_beveled_poly(pet, z_thick=zt, bevel=1.1, z_base=2.0, bot_bevel=0.0, center_peak_add=0.4))
    parts.append(make_domed_bead_mm(0.0, -3.0, 5.8, 5.8, z_base=3.0, z_foot=8.2, z_peak=11.0, n_ang=26, n_rad=9))
    # 3-spire royal Trinity crown rising from top (+Y) of cartouche
    crn_pts = _ensure_ccw(np.array([
        [-17.0, 17.0], [17.0, 17.0], [21.0, 32.0], [10.0, 24.5], [0.0, 36.0], [-10.0, 24.5], [-21.0, 32.0],
    ], dtype=np.float64))
    parts.append(_beveled_poly(crn_pts, z_thick=6.8, bevel=1.15, z_base=0.0, bot_bevel=0.3))
    for cx_p, cy_p in ((-21.0, 32.5), (0.0, 36.5), (21.0, 32.5)):
        parts.append(make_domed_bead_mm(cx_p, cy_p, 2.8, 2.8, z_base=0.0, z_foot=5.6, z_peak=8.2, n_ang=18, n_rad=7))
    # Sweeping C^2 baroque side vine scrolls
    vine_r = _swept_centerline_ribbon(
        [(18.0, -14.0), (29.0, -9.0), (34.0, 3.0), (26.0, 14.0), (15.0, 16.0)],
        [2.8, 3.8, 3.4, 2.8, 2.4],
        prof_baroque_keel(z_foot=1.8, z_peak_fn=6.8, sharpness=0.58), n_s=44, n_u=18, name="nag_vine",
    )
    parts.append(mirror_x_union(vine_r))
    m = clip_flat_back(union_all(parts), z_min=0.0)
    return _apply_brooch_and_magnet(m, pin_len=30.0, mag_dia=8.2, cy=-1.0)


def build_c022_nagisa_h03_curved_gold_epaulet() -> mf.Manifold:
    """Curved royal gold shoulder epaulet (ergonomic shoulder-dome wrap, scalloped fringe ribs, Trinity cross gem, 2 bridges)."""
    W, H, Z = 76.0, 96.0, 4.8
    hw, hh = 0.5 * W, 0.5 * H
    # Classic regal curved epaulet paddle silhouette (tapered neck at +Y, rounded royal fringe cap at -Y)
    ang_cap = np.linspace(math.pi, 2.0 * math.pi, 25)
    cap_pts = np.column_stack([hw * np.cos(ang_cap), -16.0 + 32.0 * np.sin(ang_cap)])
    neck_pts = np.array([[hw * 0.72, 22.0], [hw * 0.52, hh], [-hw * 0.52, hh], [-hw * 0.72, 22.0]], dtype=np.float64)
    outer = _subdivide_polygon(_ensure_ccw(np.vstack([cap_pts, neck_pts])), max_edge=2.6)
    base = _beveled_poly(outer, z_thick=Z, bevel=1.35, bot_bevel=0.35, name="nag_epaulet_base")
    parts: list[mf.Manifold] = [base]
    # Raised baroque border braid + scalloped gold bullion fringe bars around bottom cap!
    braid_r = _swept_centerline_ribbon(
        [(0.0, hh - 5.5), (0.44 * hw, hh - 6.0), (0.64 * hw, 18.0), (0.86 * hw, -14.0), (0.58 * hw, -35.0), (0.0, -42.0)],
        [3.4, 3.4, 3.6, 4.0, 3.8, 3.6],
        prof_baroque_keel(z_foot=Z - 0.8, z_peak_fn=Z + 2.2, sharpness=0.52), n_s=52, n_u=18, name="ep_braid",
    )
    parts.append(mirror_x_union(braid_r))
    # 7 radial royal fringe tassels fanning along the rounded shoulder edge
    for k in range(7):
        a = math.radians(-150.0 + k * 20.0)
        ca, sa = math.cos(a), math.sin(a)
        parts.append(_sculpted_bar_ribbon(
            (22.0 * ca, -16.0 + 20.0 * sa), (35.5 * ca, -16.0 + 30.0 * sa),
            width=4.6, z_foot=Z - 0.6, z_peak=Z + 1.8, sharpness=0.42, n_s=18, n_u=14,
        ))
    # Central royal Trinity cross-star medallion & pearl stud at neck button
    parts.append(make_orthogonal_4pt_star_mm(0.0, -4.0, 15.0, 19.0, 19.0, 4.6, 4.6, z_base=Z - 0.5, z_skirt=Z + 1.2, z_valley=Z + 2.2, z_apex=Z + 4.0))
    parts.append(make_domed_bead_mm(0.0, hh - 15.0, 5.2, 5.2, z_base=Z - 0.5, z_foot=Z + 1.4, z_peak=Z + 3.6, n_ang=24, n_rad=8))
    flat = clip_flat_back_mm(union_all(parts))
    br_t = _make_clean_underside_bridge(0.0, 22.0, tun_w=16.0, tun_h=3.0, length=10.0, axis="y", base_embed=1.6)
    br_b = _make_clean_underside_bridge(0.0, -20.0, tun_w=18.0, tun_h=3.0, length=10.0, axis="y", base_embed=1.6)
    return apply_mw99_dome_wrap(union_all([flat, br_t, br_b]), r_horiz=78.0, r_vert=92.0, bridges=None, max_edge_mm=2.4)


def build_c022_nagisa_p02_rose_button() -> mf.Manifold:
    return _make_char_button(22.5, z_thick=5.4, shape="scallop", motif="rose", n_rim_beads=8)


def build_c022_nagisa_p03_scallop_collar_clip() -> mf.Manifold:
    """Baroque Tea Party scalloped collar tip filigree clip (x2, flush rear stitch tunnel)."""
    pts = _ensure_ccw(np.array([[0.0, 16.0], [-13.0, 4.0], [-10.0, -13.0], [0.0, -16.0], [10.0, -13.0], [13.0, 4.0]]))
    base = _beveled_poly(pts, z_thick=5.0, bevel=1.05, bot_bevel=0.3)
    scroll_r = _swept_centerline_ribbon([(0.0, 11.0), (7.5, 4.0), (6.5, -8.0), (0.0, -12.0)], [2.0, 2.6, 2.2, 1.6],
                                        prof_baroque_keel(z_foot=3.2, z_peak_fn=6.4, sharpness=0.55), n_s=28, n_u=14)
    bead = make_domed_bead_mm(0.0, 1.0, 3.6, 3.6, z_base=2.0, z_foot=4.8, z_peak=7.0, n_ang=20, n_rad=7)
    m = clip_flat_back(union_all([base, mirror_x_union(scroll_r), bead]), z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.1, tunnel_h=1.25, pocket_len=1.8, axis="x")
    return _ground_manifold(m, center_xy=True)


def build_c022_nagisa_p04_royal_tassel_drop() -> mf.Manifold:
    """Tea Party gilded teardrop filigree tassel pendant (x2, top eyelet + rear magnet)."""
    pts = _ensure_ccw(np.array([[0.0, 17.0], [-9.5, 3.0], [-8.0, -9.0], [0.0, -18.0], [8.0, -9.0], [9.5, 3.0]]))
    body = _beveled_poly(pts, z_thick=5.2, bevel=1.1, bot_bevel=0.3)
    gem = make_faceted_diamond_gem_mm(0.0, -1.0, 4.6, 7.6, z_base=2.5, z_girdle=5.0, z_apex=7.4)
    eye = make_jump_ring_eyelet(0.0, 20.0, outer_r=4.8, hole_r=2.3, z_base=0.0, z_top=4.6, bevel=0.65, n_seg=32)
    m = clip_flat_back(union_all([body, gem, eye]), z_min=0.0)
    return _ground_manifold(apply_magnet_pocket(m, cx=0.0, cy=-1.0, dia=6.2, depth=1.9), center_xy=True)


# ===========================================================================
# 8. C023 Seia Yurizono (Trinity Tea Party)
# ===========================================================================
def build_c023_seia_h01_halo() -> mf.Manifold:
    """Delicate multi-ring celestial-feather pale-gold halo (~157 mm, 3 nested fine gold rings + 6 sweeping C^2 celestial plumes)."""
    R = 80.0
    Z = 4.5
    parts: list[mf.Manifold] = [
        build_halo_ring_element(0.82 * R, 0.88 * R, Z, 0.78, n_seg=108),
        build_halo_ring_element(0.64 * R, 0.70 * R, Z + 0.15, 0.76, n_seg=96),
        build_halo_ring_element(0.46 * R, 0.51 * R, Z - 0.15, 0.70, n_seg=84),
    ]
    # 6 graceful sweeping C^2 celestial feather-plumes interleaving the 3 gold rings!
    for sgn in (-1.0, 1.0):
        for a_start, a_end, r_peak in [(14.0, 72.0, 1.02), (-16.0, 32.0, 0.99), (-52.0, -10.0, 0.96)]:
            pts = [
                (sgn * 0.48 * R * math.cos(math.radians(a_start)), 0.48 * R * math.sin(math.radians(a_start))),
                (sgn * 0.76 * R * math.cos(math.radians(0.5 * (a_start + a_end))), 0.76 * R * math.sin(math.radians(0.5 * (a_start + a_end)))),
                (sgn * r_peak * R * math.cos(math.radians(a_end)), r_peak * R * math.sin(math.radians(a_end))),
            ]
            parts.append(_swept_centerline_ribbon(
                pts, [3.0, 4.4, 1.0],
                prof_baroque_keel(z_foot=1.6, z_peak_fn=Z + 1.15, sharpness=0.58), n_s=36, n_u=18, name="seia_fth",
            ))
    # Towering celestial 4-pt star at top (+Y) + bottom keystone + cardinal bridge bars
    parts.append(make_orthogonal_4pt_star_mm(0.0, 0.76 * R, 11.5, 19.0, 15.0, 3.8, 3.8, z_base=0.0, z_skirt=2.2, z_valley=Z, z_apex=Z + 2.0))
    for deg in (0.0, 90.0, 180.0, 270.0):
        rad = math.radians(deg)
        ca, sa = math.cos(rad), math.sin(rad)
        parts.append(_sculpted_bar_ribbon((0.47 * R * ca, 0.47 * R * sa), (0.86 * R * ca, 0.86 * R * sa), width=4.0, z_foot=1.6, z_peak=Z + 0.4, n_s=20, n_u=14))
        if deg != 90.0:
            parts.append(make_domed_bead_mm(0.67 * R * ca, 0.67 * R * sa, 3.6, 3.6, z_base=0.0, z_foot=Z - 0.2, z_peak=Z + 1.45, n_ang=20, n_rad=7))
    return _finish_custom_halo(parts, y_mount_attach=-0.86 * R, z_thick=Z, max_xy=183.0)


def build_c023_seia_h02_songbird_laurel_brooch() -> mf.Manifold:
    """Sculpted prophetic songbird & laurel chest brooch (heraldic songbird w/ C^2 wings + curved Greek laurel wreath + brooch/magnet)."""
    parts: list[mf.Manifold] = [
        # Delicate oval gilded halo-frame wreath backing
        build_halo_ring_element(21.0, 26.5, 5.2, 0.95, n_seg=72),
    ]
    # Twin curving Greek laurel leaf sprays embracing the lower frame
    for sgn in (-1.0, 1.0):
        for ang_deg, scale in [(-68.0, 0.56), (-42.0, 0.62), (-14.0, 0.58), (14.0, 0.50)]:
            rad = math.radians(ang_deg)
            leaf = build_laurel_leaf_blade(length_mm=24.0 * scale, width_mm=10.5 * scale, z_peak=5.8)
            leaf = leaf.rotate([0.0, 0.0, sgn * (ang_deg - 48.0)]).translate([sgn * 23.0 * math.cos(rad), 23.0 * math.sin(rad), 0.2])
            parts.append(leaf)
    # Recessed ivory cameo disc backing inside the oval frame
    parts.append(_beveled_poly(_regular_poly(48, 22.5), z_thick=4.4, bevel=0.6, bot_bevel=0.25, name="seia_cameo"))
    # Stylized prophetic songbird in profile (plump domed body + head + sleek beak + C^2 layered spread wing + tail plume!)
    bird_body = _swept_centerline_ribbon(
        [(-14.0, -7.0), (-6.0, -3.5), (3.0, -1.0), (9.5, 5.0), (14.5, 7.5)],
        [1.2, 4.6, 6.2, 4.4, 0.9],
        prof_baroque_keel(z_foot=3.6, z_peak_fn=8.4, sharpness=0.35), n_s=44, n_u=20, z_base=2.0, name="seia_bird",
    )
    bird_wing = _swept_centerline_ribbon(
        [(0.0, 0.0), (-4.0, 8.0), (-11.0, 14.5), (-18.0, 13.5)],
        [3.6, 5.2, 4.2, 1.2],
        prof_baroque_keel(z_foot=4.2, z_peak_fn=9.2, sharpness=0.62), n_s=40, n_u=18, z_base=2.0, name="seia_bwing",
    )
    bird_wing2 = _swept_centerline_ribbon(
        [(2.0, -1.0), (-5.0, 4.5), (-14.0, 7.5)],
        [2.8, 3.8, 1.0],
        prof_baroque_keel(z_foot=4.0, z_peak_fn=8.2, sharpness=0.62), n_s=32, n_u=16, z_base=2.0, name="seia_bwing2",
    )
    bird_head = make_domed_bead_mm(8.5, 6.2, 4.4, 4.2, z_base=3.0, z_foot=6.4, z_peak=9.4, n_ang=22, n_rad=8)
    crown_gem = make_faceted_diamond_gem_mm(0.0, 24.0, 4.2, 6.2, z_base=0.0, z_girdle=5.2, z_apex=8.0)
    parts.extend([bird_body, bird_wing, bird_wing2, bird_head, crown_gem])
    m = clip_flat_back(union_all(parts), z_min=0.0)
    return _apply_brooch_and_magnet(m, pin_len=30.0, mag_dia=8.2)


def build_c023_seia_h03_curved_collar_ribbon_clasp() -> mf.Manifold:
    """Curved ivory-gold collar ribbon clasp (anatomically contoured collarbone arc, C^2 silk ribbon loops + pearl knot + 2 bridges)."""
    parts: list[mf.Manifold] = []
    # Graceful wide collarbone bow silhouette with sculpted C^2 fluted loops
    loop_r = _swept_centerline_ribbon(
        [(3.0, 2.0), (18.0, 13.5), (36.0, 11.0), (42.0, -1.0), (31.0, -11.0), (4.0, -3.0)],
        [4.0, 5.4, 5.8, 4.2, 4.4, 3.4],
        prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.8, z_rim_out=6.4, z_floor=4.0, u_val=0.5),
        n_s=52, n_u=22, name="seia_rib_r",
    )
    tail_r = _swept_centerline_ribbon(
        [(5.0, -5.0), (15.0, -14.0), (26.0, -21.0)],
        [3.6, 4.4, 1.4],
        prof_baroque_keel(z_foot=1.8, z_peak_fn=5.4, sharpness=0.55), n_s=32, n_u=18, name="seia_tail_r",
    )
    # Solid curved backing gusset inside each bow loop so underside bridges anchor cleanly with 0 gaps!
    gusset_r = _beveled_poly(
        _ensure_ccw(np.array([[0.0, -8.0], [34.0, -8.0], [38.0, 2.0], [28.0, 10.0], [0.0, 8.0]])),
        z_thick=4.2, bevel=0.8, bot_bevel=0.25,
    )
    parts.append(mirror_x_union(loop_r + tail_r + gusset_r))
    # Central ivory-gold oval pearl cabochon & delicate 4-pt star bezel
    parts.append(make_beveled_diamond_bezel_mm(0.0, 0.0, 11.0, 12.5, 8.0, 9.2, 4.8, 5.6, z_base=0.0, z_skirt=2.2, z_ridge=6.8, z_groove=4.4))
    parts.append(make_domed_bead_mm(0.0, 0.0, 5.4, 6.2, z_base=2.0, z_foot=5.4, z_peak=8.6, n_ang=26, n_rad=9))
    flat = clip_flat_back_mm(union_all(parts))
    br_l = _make_clean_underside_bridge(-20.0, 0.0, tun_w=12.0, tun_h=2.8, length=9.5, axis="y", base_embed=1.5)
    br_r = _make_clean_underside_bridge(20.0, 0.0, tun_w=12.0, tun_h=2.8, length=9.5, axis="y", base_embed=1.5)
    return apply_mw99_dome_wrap(union_all([flat, br_l, br_r]), r_horiz=96.0, r_vert=240.0, bridges=None, max_edge_mm=2.2)


def build_c023_seia_p02_feather_hairpin() -> mf.Manifold:
    """Delicate celestial feather hairpin (x2, C^2 quill + flush rear hair-clip tunnel)."""
    fth = _swept_centerline_ribbon(
        [(-24.0, -1.0), (-10.0, 3.0), (8.0, 3.5), (24.0, -1.5)],
        [2.0, 5.8, 5.4, 1.4],
        prof_baroque_keel(z_foot=1.8, z_peak_fn=5.4, sharpness=0.62), n_s=40, n_u=18,
    )
    gem = make_domed_bead_mm(-6.0, 2.5, 3.2, 3.2, z_base=2.0, z_foot=4.8, z_peak=6.8, n_ang=18, n_rad=7)
    m = clip_flat_back(fth + gem, z_min=0.0)
    return _apply_hairclip_tunnel(m, cx=0.0, cy=2.5, bar_w=4.6, tun_w=7.4, tun_h=1.9, pocket_len=2.8)


def build_c023_seia_p03_pearl_collar_stud() -> mf.Manifold:
    return _make_char_button(19.5, z_thick=5.2, shape="round", motif="rose", n_rim_beads=10)


def build_c023_seia_p04_laurel_pendant_drop() -> mf.Manifold:
    """Prophetic gold laurel-bud drop charm (x2, top eyelet + rear magnet)."""
    leaf = build_laurel_leaf_blade(length_mm=30.0, width_mm=15.0, z_peak=5.8).translate([0.0, -15.0, 0.0])
    eye = make_jump_ring_eyelet(0.0, 17.0, outer_r=4.6, hole_r=2.2, z_base=0.0, z_top=4.6, bevel=0.65, n_seg=32)
    bead = make_domed_bead_mm(0.0, -2.0, 3.6, 4.4, z_base=2.0, z_foot=4.8, z_peak=7.2, n_ang=20, n_rad=7)
    m = clip_flat_back(union_all([leaf, eye, bead]), z_min=0.0)
    return _ground_manifold(apply_magnet_pocket(m, cx=0.0, cy=-2.0, dia=6.2, depth=1.85), center_xy=True)


# ===========================================================================
# 9. C024 Hasumi Hanekawa (Trinity Justice Task Force)
# ===========================================================================
def build_c024_hasumi_h01_halo() -> mf.Manifold:
    """Gothic cross-ringed dark-crimson Justice halo (~161 mm, gothic double ring pierced by flared cathedral spear-cross)."""
    R = 80.5
    Z = 4.6
    parts: list[mf.Manifold] = [
        build_halo_ring_element(0.75 * R, 0.83 * R, Z, 0.85, n_seg=108),
        build_halo_ring_element(0.55 * R, 0.61 * R, Z - 0.15, 0.78, n_seg=96),
    ]
    # Towering flared gothic cathedral cross piercing cleanly through the center!
    parts.append(_sculpted_bar_ribbon((0.0, -0.84 * R), (0.0, 1.03 * R), width=7.2, z_foot=1.8, z_peak=Z + 1.3, sharpness=0.68, n_s=48, n_u=20))
    parts.append(_sculpted_bar_ribbon((-0.98 * R, 0.10 * R), (0.98 * R, 0.10 * R), width=6.6, z_foot=1.8, z_peak=Z + 1.2, sharpness=0.68, n_s=44, n_u=20))
    # Flared gothic trefoil spear finials on the top, left, and right cross tips
    parts.append(_faceted_radial_spike(0.76 * R, 1.05 * R, 90.0, base_half_w=7.5, z_thick=Z + 0.3, z_peak=Z + 1.9))
    for sx in (-1.0, 1.0):
        parts.append(make_orthogonal_4pt_star_mm(sx * 0.82 * R, 0.10 * R, 14.0, 11.0, 11.0, 3.6, 3.6, z_base=0.0, z_skirt=2.2, z_valley=Z, z_apex=Z + 1.8))
    # Central gothic cross-intersection diamond bezel + 4 inner diagonal gothic lancet ribs
    parts.append(make_beveled_diamond_bezel_mm(0.0, 0.10 * R, 11.5, 14.5, 8.2, 10.6, 4.6, 6.2, z_base=0.0, z_skirt=2.4, z_ridge=Z + 1.8, z_groove=Z - 0.3))
    parts.append(make_faceted_diamond_gem_mm(0.0, 0.10 * R, 4.4, 6.0, z_base=2.0, z_girdle=Z + 0.6, z_apex=Z + 2.6))
    for deg in (45.0, 135.0, 225.0, 315.0):
        rad = math.radians(deg)
        ca, sa = math.cos(rad), math.sin(rad)
        parts.append(_sculpted_bar_ribbon((0.56 * R * ca, 0.56 * R * sa), (0.81 * R * ca, 0.81 * R * sa), width=4.2, z_foot=1.6, z_peak=Z + 0.4, n_s=18, n_u=14))
        parts.append(_faceted_radial_spike(0.77 * R, 0.94 * R, deg, base_half_w=4.0, z_thick=Z, z_peak=Z + 1.1))
    return _finish_custom_halo(parts, y_mount_attach=-0.81 * R, z_thick=Z, max_xy=188.0)


def build_c024_hasumi_h02_curved_justice_armband() -> mf.Manifold:
    """Justice Task Force curved armband shield plaque (ergonomic upper-arm wrap, gothic sword-cross crest, 2 underside 25mm bridges)."""
    W, H, Z = 92.0, 62.0, 5.0
    hw, hh = 0.5 * W, 0.5 * H
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-hw + 6.0, hh], [0.0, hh + 6.0], [hw - 6.0, hh], [hw, hh - 8.0],
        [hw, -hh + 10.0], [hw - 8.0, -hh], [0.0, -hh - 6.0], [-hw + 8.0, -hh],
        [-hw, -hh + 10.0], [-hw, hh - 8.0],
    ], dtype=np.float64)), max_edge=2.4)
    base = _beveled_poly(outer, z_thick=Z, bevel=1.35, bot_bevel=0.35, name="hasumi_arm_base")
    # Recessed armband heraldic field
    bay = _chamfered_box(W - 18.0, H - 18.0, 2.0, bevel=0.5, cx=0.0, cy=0.0, z0=Z - 1.35)
    parts: list[mf.Manifold] = [base - bay]
    # Twin bold gothic wing-chevrons sweeping left & right from the central shield
    for dy in (-9.0, 7.0):
        rib_r = _swept_centerline_ribbon(
            [(12.0, dy), (25.0, dy + 4.5), (37.0, dy - 1.0)], [2.6, 3.2, 1.3],
            prof_baroque_keel(z_foot=Z - 1.4, z_peak_fn=Z + 1.8, sharpness=0.65), n_s=28, n_u=16,
        )
        parts.append(mirror_x_union(rib_r))
    # Central Justice Task Force gothic shield & raised cathedral cross-sword relief
    parts.append(_beveled_poly(_shield_poly(17.5, 22.0), z_thick=3.2, bevel=0.9, z_base=Z - 1.5, bot_bevel=0.0))
    parts.append(_sculpted_bar_ribbon((0.0, -17.0), (0.0, 18.0), width=4.4, z_foot=Z + 0.4, z_peak=Z + 3.4, sharpness=0.72, n_s=28, n_u=16))
    parts.append(_sculpted_bar_ribbon((-11.0, 6.0), (11.0, 6.0), width=4.0, z_foot=Z + 0.4, z_peak=Z + 3.2, sharpness=0.72, n_s=20, n_u=16))
    parts.append(make_faceted_diamond_gem_mm(0.0, 6.0, 3.6, 4.6, z_base=Z + 0.5, z_girdle=Z + 2.4, z_apex=Z + 4.2))
    # 4 corner gothic rivets
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            parts.append(make_domed_bead_mm(sx * (hw - 6.0), sy * (hh - 7.0), 2.5, 2.5, z_base=Z - 1.5, z_foot=Z - 0.2, z_peak=Z + 1.4, n_ang=18, n_rad=6))
    flat = clip_flat_back_mm(union_all(parts))
    br_l = _make_clean_underside_bridge(-30.0, 0.0, tun_w=25.0, tun_h=3.2, length=10.5, axis="x", base_embed=1.6)
    br_r = _make_clean_underside_bridge(30.0, 0.0, tun_w=25.0, tun_h=3.2, length=10.5, axis="x", base_embed=1.6)
    return apply_mw99_dome_wrap(union_all([flat, br_l, br_r]), r_horiz=56.0, r_vert=260.0, bridges=None, max_edge_mm=2.2)


def build_c024_hasumi_h03_winged_sword_tie_clasp() -> mf.Manifold:
    """Baroque winged-sword tie clasp (sculpted Justice longsword + C^2 gothic wing-guards + ruby bezel + brooch/magnet)."""
    parts: list[mf.Manifold] = []
    # Vertical sculpted faceted Justice longsword blade + fuller groove + pommel
    blade = _swept_centerline_ribbon(
        [(0.0, 32.0), (0.0, 14.0), (0.0, -10.0), (0.0, -34.0)],
        [2.6, 4.4, 4.8, 0.9],
        prof_baroque_keel(z_foot=1.8, z_peak_fn=6.8, sharpness=0.78), n_s=48, n_u=20, name="hasumi_blade",
    )
    pommel = make_beveled_diamond_bezel_mm(0.0, 31.0, 6.2, 7.6, 4.2, 5.2, 2.2, 2.8, z_base=0.0, z_skirt=2.2, z_ridge=6.6, z_groove=4.2)
    # Sweeping C^2 baroque gothic wing-guards fanning out from the hilt
    w1_r = _swept_centerline_ribbon(
        [(3.0, 12.0), (14.0, 18.0), (27.0, 15.0), (34.0, 6.0)], [4.0, 4.8, 3.6, 1.1],
        prof_baroque_keel(z_foot=1.8, z_peak_fn=6.6, sharpness=0.65), n_s=40, n_u=18, name="hasumi_w1",
    )
    w2_r = _swept_centerline_ribbon(
        [(3.0, 6.0), (13.0, 9.0), (23.0, 5.0), (28.0, -3.0)], [3.6, 4.0, 3.0, 1.0],
        prof_baroque_keel(z_foot=1.8, z_peak_fn=5.8, sharpness=0.65), n_s=36, n_u=18, name="hasumi_w2",
    )
    # Solid gothic hilt shield core behind crossguard for crisp brooch mount
    hilt_core = _beveled_poly(_shield_poly(14.5, 16.5), z_thick=5.4, bevel=1.1, bot_bevel=0.3).translate([0.0, 8.0, 0.0])
    ruby_bez = make_beveled_diamond_bezel_mm(0.0, 10.0, 9.5, 11.5, 6.8, 8.4, 3.8, 4.8, z_base=0.0, z_skirt=2.4, z_ridge=7.8, z_groove=4.8)
    ruby_gem = make_faceted_diamond_gem_mm(0.0, 10.0, 3.6, 4.6, z_base=3.0, z_girdle=6.0, z_apex=9.2)
    parts.extend([blade, pommel, mirror_x_union(w1_r + w2_r), hilt_core, ruby_bez, ruby_gem])
    m = clip_flat_back(union_all(parts), z_min=0.0)
    return _apply_brooch_and_magnet(m, pin_len=24.0, mag_dia=8.2, cy=8.0)


def build_c024_hasumi_p02_justice_coat_button() -> mf.Manifold:
    return _make_char_button(23.0, z_thick=5.6, shape="oct", motif="cross_goth", n_rim_beads=8)


def build_c024_hasumi_p03_winged_cross_collar_tip() -> mf.Manifold:
    """Justice Task Force pointed gothic collar tip with raised miniature cross & C^2 wing scrolls (x2, flush rear stitch tunnel)."""
    pts = _ensure_ccw(np.array([[0.0, 17.0], [-12.5, -9.0], [0.0, -14.0], [12.5, -9.0]]))
    base = _beveled_poly(pts, z_thick=5.0, bevel=1.0, bot_bevel=0.3)
    cross = make_orthogonal_4pt_star_mm(0.0, -1.0, 7.5, 11.0, 8.5, 2.4, 2.4, z_base=2.5, z_skirt=4.6, z_valley=5.4, z_apex=7.0)
    scroll_r = _swept_centerline_ribbon([(2.5, 9.0), (6.5, 1.0), (9.0, -7.5)], [1.6, 2.0, 1.1],
                                        prof_baroque_keel(z_foot=3.2, z_peak_fn=6.2, sharpness=0.6), n_s=22, n_u=14)
    bead = make_domed_bead_mm(0.0, -1.0, 2.2, 2.2, z_base=3.0, z_foot=5.4, z_peak=7.4, n_ang=16, n_rad=6)
    m = clip_flat_back(union_all([base, cross, mirror_x_union(scroll_r), bead]), z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=-1.5, bar_width=2.8, bar_thick=1.15, tunnel_w=2.1, tunnel_h=1.25, pocket_len=1.8, axis="x")
    return _ground_manifold(m, center_xy=True)


def build_c024_hasumi_p04_gothic_sash_buckle() -> mf.Manifold:
    """Justice Task Force heavy gothic cathedral-arch 28 mm waist sash buckle (character-unique)."""
    W, H, Z = 48.0, 52.0, 7.6
    hw, hh = 0.5 * W, 0.5 * H
    pts = _ensure_ccw(np.array([
        [-hw + 6.0, -hh], [hw - 6.0, -hh], [hw, -hh + 8.0], [hw, hh - 8.0],
        [hw - 6.0, hh], [0.0, hh + 5.0], [-hw + 6.0, hh], [-hw, hh - 8.0], [-hw, -hh + 8.0],
    ], dtype=np.float64))
    body = _beveled_poly(pts, z_thick=Z, bevel=1.35, bot_bevel=0.4)
    s1 = _beveled_slot_cutter(29.0, 5.8, 0.0, Z, flare=0.85, cx=0.0, cy=-14.5)
    s2 = _beveled_slot_cutter(29.0, 5.8, 0.0, Z, flare=0.85, cx=0.0, cy=14.5)
    cross = make_orthogonal_4pt_star_mm(0.0, 0.0, 12.0, 7.2, 7.2, 2.8, 2.8, z_base=Z - 1.5, z_skirt=Z, z_valley=Z + 0.6, z_apex=Z + 2.2)
    return _ground_manifold(clip_flat_back((body - (s1 + s2)) + cross, z_min=0.0), center_xy=True)


# ===========================================================================
# 10. C025 Tsurugi Kenzaki (Trinity Justice Task Force)
# ===========================================================================
def build_c025_tsurugi_h01_halo() -> mf.Manifold:
    """Fractured jagged barbed-heart crimson halo (~158 mm, fractured outer splinters + pierced barbed heart core, asymmetric)."""
    R = 77.0
    Z = 4.6
    parts: list[mf.Manifold] = [
        # Jagged fractured split-arc outer ring
        build_halo_ring_element(0.76 * R, 0.84 * R, Z, 0.85, n_seg=96,
                                arc_gaps=[(22.0, 44.0), (130.0, 154.0), (218.0, 238.0), (316.0, 336.0)]),
        # Inner core ring anchoring all shards solidly into 1 monolithic piece
        build_halo_ring_element(0.55 * R, 0.62 * R, Z - 0.1, 0.78, n_seg=96),
    ]
    # Pierced beveled crimson heart emblem bridging the top inner & outer halo!
    ht_o = _heart_poly(22.0, 21.0, cx=0.0, cy=0.66 * R, n_pts=52)
    ht_i = _heart_poly(12.5, 11.5, cx=0.0, cy=0.66 * R, n_pts=52)
    ht_m = 0.5 * (ht_o + ht_i)
    parts.append(make_beveled_frame_ring(ht_o, ht_m, ht_i, z_base=0.0, z_outer_lip=2.2, z_ridge=Z + 1.5, z_inner_lip=2.2, name="tsurugi_heart"))
    # Jagged barbed spear piercing asymmetrically diagonally through the heart!
    parts.append(_swept_centerline_ribbon(
        [(-30.0, 0.50 * R), (-6.0, 0.63 * R), (14.0, 0.75 * R), (32.0, 0.90 * R)],
        [1.2, 4.2, 4.4, 1.0],
        prof_baroque_keel(z_foot=1.8, z_peak_fn=Z + 1.7, sharpness=0.76), n_s=44, n_u=18, name="tsurugi_spear",
    ))
    # 10 wild asymmetrical crimson jagged thorns/splinters shooting off the fractured arcs + tie bridges
    splinter_angles = [14.0, 52.0, 122.0, 162.0, 192.0, 212.0, 245.0, 270.0, 308.0, 344.0]
    for idx, deg in enumerate(splinter_angles):
        rad = math.radians(deg)
        ca, sa = math.cos(rad), math.sin(rad)
        parts.append(_sculpted_bar_ribbon((0.56 * R * ca, 0.56 * R * sa), (0.82 * R * ca, 0.82 * R * sa), width=4.2, z_foot=1.6, z_peak=Z + 0.5, n_s=18, n_u=14))
        if deg != 270.0:
            r_tip = (1.03 if idx % 2 == 0 else 0.96) * R
            parts.append(_faceted_radial_spike(0.77 * R, r_tip, deg + (4.0 if idx % 2 else -5.0), base_half_w=4.6, z_thick=Z, z_peak=Z + 1.4))
    # Inward jagged teeth around lower inner ring
    for deg in (200.0, 240.0, 300.0, 340.0):
        parts.append(_faceted_radial_spike(0.58 * R, 0.40 * R, deg, base_half_w=3.6, z_thick=Z - 0.15, z_peak=Z + 0.9))
    return _finish_custom_halo(parts, y_mount_attach=-0.81 * R, z_thick=Z, max_xy=177.0)


def build_c025_tsurugi_h02_spiked_collar_chain_clasp() -> mf.Manifold:
    """Justice Task Force spiked gothic collar chain-clasp (barbed collar wings, gothic cross shield, twin chain eyelets, brooch/magnet)."""
    parts: list[mf.Manifold] = []
    # Aggressive twin curved barbed gothic collar wings flanking a spiked shield
    wing_r = _swept_centerline_ribbon(
        [(6.0, 4.0), (18.0, 12.0), (32.0, 9.0), (41.0, 14.0), (35.0, -4.0), (22.0, -9.0), (6.0, -5.0)],
        [3.8, 4.4, 3.8, 1.3, 3.4, 3.6, 3.4],
        prof_baroque_keel(z_foot=1.8, z_peak_fn=6.8, sharpness=0.74), n_s=52, n_u=20, name="tsurugi_wing_r",
    )
    # Side heavy chain-anchor eyelets welded cleanly into wing tips
    eye_r = make_jump_ring_eyelet(34.5, -6.5, outer_r=6.8, hole_r=3.4, z_base=0.0, z_top=5.2, bevel=0.85, n_seg=36)
    # Spiked gothic rivets along wing crest
    spikes_r = union_all([
        make_faceted_diamond_gem_mm(sx, sy, 2.8, 3.8, z_base=2.0, z_girdle=5.8, z_apex=8.6, rot_deg=rot)
        for sx, sy, rot in [(18.0, 11.5, -18.0), (28.0, 8.5, -10.0), (20.0, -8.0, 20.0)]
    ])
    parts.append(mirror_x_union(wing_r + eye_r + spikes_r))
    # Central dark-crimson Justice shield & faceted thorny cross relief
    parts.append(_beveled_poly(_shield_poly(16.0, 21.0), z_thick=5.8, bevel=1.2, bot_bevel=0.35))
    parts.append(make_orthogonal_4pt_star_mm(0.0, 1.0, 12.0, 16.5, 16.5, 3.6, 3.6, z_base=2.0, z_skirt=5.4, z_valley=6.2, z_apex=8.8))
    parts.append(make_faceted_diamond_gem_mm(0.0, 1.0, 3.8, 5.2, z_base=4.0, z_girdle=7.0, z_apex=9.8))
    m = clip_flat_back(union_all(parts), z_min=0.0)
    return _apply_brooch_and_magnet(m, pin_len=30.0, mag_dia=8.2)


def build_c025_tsurugi_h03_shotgun_shell_buckle() -> mf.Manifold:
    """Heavy tactical shotgun-shell belt buckle (3 ribbed 12-gauge shells w/ brass primer rims in recessed bay, dual 28mm slots)."""
    W, H, Z = 76.0, 52.0, 8.2
    hw, hh = 0.5 * W, 0.5 * H
    outer = _ensure_ccw(np.array([
        [-hw + 5.0, -hh], [hw - 5.0, -hh], [hw, -hh + 6.0], [hw, hh - 6.0],
        [hw - 5.0, hh], [-hw + 5.0, hh], [-hw, hh - 6.0], [-hw, -hh + 6.0],
    ], dtype=np.float64))
    body = _beveled_poly(outer, z_thick=Z, bevel=1.4, bot_bevel=0.4, name="tsurugi_bkl")
    s_l = _beveled_slot_cutter(5.8, 29.0, 0.0, Z, flare=0.85, cx=-hw + 9.5, cy=0.0)
    s_r = _beveled_slot_cutter(5.8, 29.0, 0.0, Z, flare=0.85, cx=hw - 9.5, cy=0.0)
    bay = _chamfered_box(42.0, 36.0, 3.2, bevel=0.6, cx=0.0, cy=0.0, z0=Z - 2.4)
    parts: list[mf.Manifold] = [body - (s_l + s_r + bay)]
    # 3 sculpted half-round ribbed 12-gauge shotgun shells standing vertically inside the tactical bay!
    for sx in (-13.0, 0.0, 13.0):
        # Fluted hull cylinder (revolved along Z then rotated vertical along Y!)
        hull_prof = np.array([
            [0.0, -15.5], [5.2, -15.5], [5.2, -14.2], [4.6, -13.8], [4.6, -7.2],
            [4.9, -6.8], [4.9, 13.5], [4.2, 15.2], [0.0, 15.2],
        ], dtype=np.float64)
        shell = mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(hull_prof)]), circular_segments=44)
        shell = shell.rotate([-90.0, 0.0, 0.0]).translate([sx, 0.0, Z - 2.2])
        # Brass-head primer boss & retaining band across middle of shells
        cap = make_domed_bead_mm(sx, -11.0, 3.2, 2.2, z_base=Z - 2.0, z_foot=Z + 2.0, z_peak=Z + 3.4, n_ang=22, n_rad=8)
        crimp = make_domed_bead_mm(sx, 11.5, 3.0, 2.4, z_base=Z - 2.0, z_foot=Z + 1.6, z_peak=Z + 3.1, n_ang=20, n_rad=7)
        parts.extend([shell, cap, crimp])
    # Heavy horizontal retention strap bar + gothic curved side brackets clamping all 3 shells + 4 corner hex bolts
    parts.append(_sculpted_bar_ribbon((-20.5, 1.5), (20.5, 1.5), width=6.2, z_foot=Z - 0.5, z_peak=Z + 3.8, sharpness=0.45, n_s=32, n_u=20))
    br_r = _swept_centerline_ribbon([(18.5, -15.5), (22.0, 0.0), (18.5, 15.5)], [2.4, 3.2, 2.4],
                                    prof_baroque_keel(z_foot=Z - 1.0, z_peak_fn=Z + 1.9, sharpness=0.6), n_s=28, n_u=16)
    parts.append(mirror_x_union(br_r))
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            parts.append(_hex_bolt_boss(sx * (hw - 5.2), sy * (hh - 6.0), 2.3, Z - 2.0, Z + 0.7))
    return _ground_manifold(clip_flat_back(union_all(parts), z_min=0.0), center_xy=True)


def build_c025_tsurugi_p02_spiked_chain_link() -> mf.Manifold:
    """Heavy gothic barbed chain link (x6, monolithic beveled oval link with side barb points)."""
    ang = np.linspace(0.0, 2.0 * math.pi, 40, endpoint=False)
    o_xy = np.column_stack([15.5 * np.cos(ang), 10.2 * np.sin(ang)])
    i_xy = np.column_stack([10.0 * np.cos(ang), 5.0 * np.sin(ang)])
    m_xy = 0.5 * (o_xy + i_xy)
    link = make_beveled_frame_ring(o_xy, m_xy, i_xy, z_base=0.0, z_outer_lip=2.2, z_ridge=5.4, z_inner_lip=2.2, name="goth_link")
    sp = mirror_x_union(make_faceted_diamond_gem_mm(16.0, 0.0, 4.2, 3.2, z_base=0.0, z_girdle=3.4, z_apex=5.6))
    return _ground_manifold(clip_flat_back(link + sp, z_min=0.0), center_xy=True)


def build_c025_tsurugi_p03_barbed_heart_stud() -> mf.Manifold:
    """Mini crimson barbed-heart uniform stud (x4, flush rear stitch tunnel)."""
    ht = _beveled_poly(_heart_poly(10.5, 10.0), z_thick=5.2, bevel=1.0, bot_bevel=0.3)
    sp = _sculpted_bar_ribbon((-11.5, -5.5), (11.5, 5.5), width=2.8, z_foot=3.2, z_peak=6.6, sharpness=0.7, n_s=22, n_u=14)
    m = clip_flat_back(ht + sp, z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=-0.5, bar_width=2.8, bar_thick=1.15, tunnel_w=2.1, tunnel_h=1.25, pocket_len=1.8, axis="x")
    return _ground_manifold(m, center_xy=True)


def build_c025_tsurugi_p04_bandolier_keeper() -> mf.Manifold:
    """Justice Task Force ribbed 28 mm tactical bandolier strap keeper loop (x4, character-unique)."""
    outer = _chamfered_box(38.0, 17.5, 8.4, bevel=1.1, cx=0.0, cy=0.0, z0=0.0)
    slot = _beveled_slot_cutter(29.0, 6.2, 0.0, 8.4, flare=0.8, cx=0.0, cy=0.0)
    rib = _sculpted_bar_ribbon((-16.0, 6.2), (16.0, 6.2), width=3.2, z_foot=6.8, z_peak=9.4, n_s=22, n_u=14)
    rib2 = _sculpted_bar_ribbon((-16.0, -6.2), (16.0, -6.2), width=3.2, z_foot=6.8, z_peak=9.4, n_s=22, n_u=14)
    return _ground_manifold(clip_flat_back((outer - slot) + rib + rib2, z_min=0.0), center_xy=True)


# ===========================================================================
# 11. C026 Kazusa Kyouyama (Trinity After-School Sweets Club)
# ===========================================================================
def build_c026_kazusa_h01_halo() -> mf.Manifold:
    """Geometric twin-paw-notch lavender ring halo (~154 mm, sleek ring w/ cat-ear paw notches + toe-bean pips + inner crescent)."""
    R = 84.0
    Z = 4.6
    parts: list[mf.Manifold] = [
        # Bold clean chamfered lavender outer ring
        build_halo_ring_element(0.76 * R, 0.85 * R, Z, 0.85, n_seg=96),
        # Sleek open inner crescent-paw ring
        build_halo_ring_element(0.56 * R, 0.62 * R, Z - 0.1, 0.78, n_seg=96, arc_gaps=[(70.0, 110.0)]),
    ]
    # Twin geometric cat-ear / paw-notch triangular crowns sitting playfully at ±34 deg from top (+Y)!
    for sgn in (-1.0, 1.0):
        ang_c = math.radians(90.0 + sgn * 34.0)
        ca, sa = math.cos(ang_c), math.sin(ang_c)
        ear = _swept_centerline_ribbon(
            [(0.78 * R * math.cos(ang_c - 0.24), 0.78 * R * math.sin(ang_c - 0.24)),
             (1.03 * R * ca, 1.03 * R * sa),
             (0.78 * R * math.cos(ang_c + 0.24), 0.78 * R * math.sin(ang_c + 0.24))],
            [4.2, 4.8, 4.2],
            prof_baroque_keel(z_foot=1.8, z_peak_fn=Z + 1.4, sharpness=0.64), n_s=36, n_u=18, name="kaz_ear",
        )
        parts.append(ear)
        # Cute rounded geometric paw toe-bean cluster seated at ±34 deg inner bridge
        parts.append(_sculpted_bar_ribbon((0.57 * R * ca, 0.57 * R * sa), (0.83 * R * ca, 0.83 * R * sa), width=4.6, z_foot=1.6, z_peak=Z + 0.5, n_s=20, n_u=16))
        parts.append(make_domed_bead_mm(0.70 * R * ca, 0.70 * R * sa, 5.2, 4.4, z_base=0.0, z_foot=Z - 0.2, z_peak=Z + 1.7, n_ang=22, n_rad=8))
    # 4 smooth toe-bean pips arching along the crown between the cat ears!
    for deg in (76.0, 85.0, 95.0, 104.0):
        a = math.radians(deg)
        parts.append(make_domed_bead_mm(0.805 * R * math.cos(a), 0.805 * R * math.sin(a), 3.4, 3.8, z_base=0.0, z_foot=Z - 0.2, z_peak=Z + 1.5, n_ang=18, n_rad=7))
    # Horizontal & bottom structural bridges + side sweets-diamond accents
    for deg in (0.0, 180.0, 225.0, 270.0, 315.0):
        a = math.radians(deg)
        ca, sa = math.cos(a), math.sin(a)
        parts.append(_sculpted_bar_ribbon((0.57 * R * ca, 0.57 * R * sa), (0.83 * R * ca, 0.83 * R * sa), width=4.4, z_foot=1.6, z_peak=Z + 0.4, n_s=18, n_u=14))
        if deg in (0.0, 180.0):
            parts.append(make_beveled_diamond_bezel_mm(0.80 * R * ca, 0.80 * R * sa, 6.0, 6.0, 4.0, 4.0, 2.0, 2.0, z_base=0.0, z_skirt=2.0, z_ridge=Z + 1.0, z_groove=Z - 0.5))
    return _finish_custom_halo(parts, y_mount_attach=-0.82 * R, z_thick=Z, max_xy=176.0)


def build_c026_kazusa_h02_macaron_catbell_brooch() -> mf.Manifold:
    """After-School Sweets sculpted macaron-and-cat-bell bag brooch (layered scalloped macaron + domed cat bell + top bail + brooch/magnet)."""
    parts: list[mf.Manifold] = []
    # 1. Layered French Macaron base (rounded top & bottom meringue shells + ruffled cream piping filling!)
    shell_top = _swept_centerline_ribbon(
        [(-21.0, 1.0), (-12.0, 11.5), (0.0, 14.0), (12.0, 11.5), (21.0, 1.0)],
        [3.8, 6.4, 7.2, 6.4, 3.8],
        prof_baroque_keel(z_foot=2.0, z_peak_fn=8.2, sharpness=0.22), n_s=44, n_u=20, name="mac_top",
    )
    shell_bot = _swept_centerline_ribbon(
        [(-21.0, -5.0), (-12.0, -14.0), (0.0, -16.5), (12.0, -14.0), (21.0, -5.0)],
        [3.8, 6.0, 6.8, 6.0, 3.8],
        prof_baroque_keel(z_foot=2.0, z_peak_fn=8.0, sharpness=0.22), n_s=44, n_u=20, name="mac_bot",
    )
    # Solid oval meringue backing disc joining top & bottom shells cleanly
    mac_core = _beveled_poly(_regular_poly(44, 22.5, 17.5, cy=-1.5), z_thick=6.2, bevel=1.3, bot_bevel=0.35)
    # Ruffled piped cream filling wave beads along the waist (Y = -2 mm)!
    for bx in np.linspace(-19.5, 19.5, 9):
        parts.append(make_domed_bead_mm(float(bx), -2.0, 3.1, 3.4, z_base=2.0, z_foot=5.8, z_peak=8.8, n_ang=18, n_rad=7))
    # 2. Cute geometric cat-ear bow ribbon + domed golden cat-bell perched atop the macaron!
    ear_r = _beveled_poly(np.array([[4.0, 13.0], [16.5, 11.0], [13.5, 24.5]]), z_thick=6.0, bevel=0.95, bot_bevel=0.3)
    bell = make_domed_bead_mm(0.0, 14.5, 9.2, 9.2, z_base=0.0, z_foot=5.0, z_peak=10.6, n_ang=28, n_rad=10)
    # Recessed iconic cat-bell cross-slit & circular sound hole carved into bell crown!
    slit_cut = _chamfered_box(11.5, 2.2, 3.0, bevel=0.3, cx=0.0, cy=13.5, z0=8.6)
    hole_cut = mf.Manifold.cylinder(4.0, 2.3, 2.3, circular_segments=20).translate([0.0, 13.5, 8.2])
    eye = make_jump_ring_eyelet(0.0, 26.5, outer_r=5.2, hole_r=2.5, z_base=0.0, z_top=4.8, bevel=0.7, n_seg=32)
    parts.extend([mac_core, shell_top, shell_bot, mirror_x_union(ear_r), bell - (slit_cut + hole_cut), eye])
    m = clip_flat_back(union_all(parts), z_min=0.0)
    return _apply_brooch_and_magnet(m, pin_len=28.0, mag_dia=8.2, cy=-1.5)


def build_c026_kazusa_h03_curved_hoodie_cuff_clasp() -> mf.Manifold:
    """Curved hoodie drawstring-toggle & cuff clasp (ergonomic cuff wrap, twin ribbed cord-lock toggles + paw studs + 2 bridges)."""
    W, H, Z = 80.0, 48.0, 5.0
    hw, hh = 0.5 * W, 0.5 * H
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-hw + 6.0, hh], [hw - 6.0, hh], [hw, hh - 6.0], [hw, -hh + 6.0],
        [hw - 6.0, -hh], [-hw + 6.0, -hh], [-hw, -hh + 6.0], [-hw, hh - 6.0],
    ], dtype=np.float64)), max_edge=2.4)
    base = _beveled_poly(outer, z_thick=Z, bevel=1.3, bot_bevel=0.35, name="kaz_cuff")
    parts: list[mf.Manifold] = [base]
    # Twin sculpted streetwear drawstring braided cord loops curving across the cuff
    for sy in (-10.0, 10.0):
        parts.append(_sculpted_bar_ribbon((-hw + 8.0, sy), (hw - 8.0, sy), width=5.6, z_foot=Z - 0.6, z_peak=Z + 2.4, sharpness=0.35, n_s=36, n_u=18))
    # Twin oversized ribbed streetwear cord-lock toggle barrels seated at X = ±16 mm
    for sx in (-16.0, 16.0):
        prof_t = np.array([
            [0.0, -13.0], [5.4, -13.0], [6.2, -11.2], [6.2, -5.0], [5.2, -4.0],
            [5.2, 4.0], [6.2, 5.0], [6.2, 11.2], [5.4, 13.0], [0.0, 13.0],
        ], dtype=np.float64)
        tog = mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(prof_t)]), circular_segments=28)
        parts.append(tog.rotate([-90.0, 0.0, 0.0]).translate([sx, 0.0, Z - 0.8]))
    # Cute central cat-paw emblem boss + flanking corner grommet rings
    parts.append(make_domed_bead_mm(0.0, -2.5, 5.2, 4.2, z_base=Z - 0.5, z_foot=Z + 1.2, z_peak=Z + 3.2, n_ang=22, n_rad=8))
    for deg in (50.0, 78.0, 102.0, 130.0):
        a = math.radians(deg)
        parts.append(make_domed_bead_mm(9.0 * math.cos(a), 8.2 * math.sin(a) - 1.0, 2.3, 2.6, z_base=Z - 0.5, z_foot=Z + 1.0, z_peak=Z + 2.8, n_ang=16, n_rad=6))
    flat = clip_flat_back_mm(union_all(parts))
    br_l = _make_clean_underside_bridge(-26.0, 0.0, tun_w=18.0, tun_h=3.0, length=9.5, axis="x", base_embed=1.6)
    br_r = _make_clean_underside_bridge(26.0, 0.0, tun_w=18.0, tun_h=3.0, length=9.5, axis="x", base_embed=1.6)
    return apply_mw99_dome_wrap(union_all([flat, br_l, br_r]), r_horiz=52.0, r_vert=240.0, bridges=None, max_edge_mm=2.2)


def build_c026_kazusa_p02_cat_paw_hairclip() -> mf.Manifold:
    """Mini After-School Sweets cat-paw hairpin (x2, domed toe beans + rear hair-clip tunnel)."""
    base = _beveled_poly(_regular_poly(36, 17.0, 15.0), z_thick=4.8, bevel=1.0, bot_bevel=0.3)
    pad = make_domed_bead_mm(0.0, -3.2, 6.2, 4.8, z_base=2.0, z_foot=4.6, z_peak=7.2, n_ang=22, n_rad=8)
    toes = union_all([
        make_domed_bead_mm(10.0 * math.cos(math.radians(a)), 8.8 * math.sin(math.radians(a)) - 1.0, 2.8, 3.2, z_base=2.0, z_foot=4.6, z_peak=6.8, n_ang=16, n_rad=6)
        for a in (48.0, 76.0, 104.0, 132.0)
    ])
    m = clip_flat_back(base + pad + toes, z_min=0.0)
    return _apply_hairclip_tunnel(m, cx=0.0, cy=0.0, bar_w=4.4, tun_w=7.0, tun_h=1.9, pocket_len=2.6)


def build_c026_kazusa_p03_macaron_bag_button() -> mf.Manifold:
    return _make_char_button(22.0, z_thick=5.4, shape="round", motif="paw", n_rim_beads=10)


def build_c026_kazusa_p04_hoodie_aglet_toggle() -> mf.Manifold:
    """Hoodie drawstring ribbed aglet bead toggle (x4, through-bore cord hole)."""
    prof = np.array([
        [2.6, 0.0], [5.8, 0.0], [6.8, 1.5], [6.8, 4.2], [5.6, 5.2], [5.6, 12.8],
        [6.8, 13.8], [6.8, 16.5], [5.8, 18.0], [2.6, 18.0],
    ], dtype=np.float64)
    return _ground_manifold(mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(prof)]), circular_segments=32), center_xy=True)


# ===========================================================================
# 12. C027 Kayoko Onikata (Gehenna PS68)
# ===========================================================================
def build_c027_kayoko_h01_halo() -> mf.Manifold:
    """Dark asymmetrical barbed-circle & single-wing Gehenna halo (~159 mm, broken obsidian ring + bold single left demon wing, asymmetric)."""
    R = 77.5
    Z = 4.6
    parts: list[mf.Manifold] = [
        # Bold dark-obsidian ring with asymmetric punk fracture gap on right side
        build_halo_ring_element(0.68 * R, 0.77 * R, Z, 0.85, n_seg=96, arc_gaps=[(18.0, 46.0)]),
        # Slim inner stabilizing circle keeping the broken outer arc 100% rigid
        build_halo_ring_element(0.49 * R, 0.55 * R, Z - 0.15, 0.75, n_seg=84),
    ]
    # Dramatic asymmetrical single-sided geometric demon-wing blade sweeping off the upper-left (-X, +Y)!
    w_main = _swept_centerline_ribbon(
        [(-0.52 * R, 0.05 * R), (-0.78 * R, 0.28 * R), (-1.04 * R, 0.54 * R), (-0.82 * R, 0.78 * R), (-0.42 * R, 0.96 * R)],
        [4.4, 6.2, 5.4, 4.6, 1.2],
        prof_baroque_keel(z_foot=1.8, z_peak_fn=Z + 1.6, sharpness=0.72), n_s=52, n_u=20, name="kay_wing1",
    )
    w_mid = _swept_centerline_ribbon(
        [(-0.55 * R, -0.05 * R), (-0.84 * R, 0.08 * R), (-1.02 * R, 0.26 * R), (-0.84 * R, 0.36 * R)],
        [3.8, 5.0, 4.0, 1.1],
        prof_baroque_keel(z_foot=1.8, z_peak_fn=Z + 1.2, sharpness=0.72), n_s=40, n_u=18, name="kay_wing2",
    )
    w_low = _swept_centerline_ribbon(
        [(-0.54 * R, -0.18 * R), (-0.80 * R, -0.14 * R), (-0.96 * R, 0.02 * R)],
        [3.4, 4.2, 1.0],
        prof_baroque_keel(z_foot=1.8, z_peak_fn=Z + 0.9, sharpness=0.72), n_s=32, n_u=16, name="kay_wing3",
    )
    parts.extend([w_main, w_mid, w_low])
    # Counterbalancing sharp punk barbed talon & double spike on the right (+X)
    parts.append(_faceted_radial_spike(0.50 * R, 0.96 * R, 12.0, base_half_w=5.2, z_thick=Z, z_peak=Z + 1.5))
    parts.append(_faceted_radial_spike(0.50 * R, 0.92 * R, 52.0, base_half_w=4.4, z_thick=Z, z_peak=Z + 1.3))
    parts.append(_faceted_radial_spike(0.69 * R, 0.92 * R, 330.0, base_half_w=4.2, z_thick=Z, z_peak=Z + 1.2))
    # Bridge struts + faceted punk studs
    for deg in (90.0, 150.0, 210.0, 270.0, 325.0):
        rad = math.radians(deg)
        ca, sa = math.cos(rad), math.sin(rad)
        parts.append(_sculpted_bar_ribbon((0.50 * R * ca, 0.50 * R * sa), (0.75 * R * ca, 0.75 * R * sa), width=4.4, z_foot=1.6, z_peak=Z + 0.5, n_s=18, n_u=14))
        if deg in (90.0, 210.0, 325.0):
            parts.append(make_faceted_diamond_gem_mm(0.725 * R * ca, 0.725 * R * sa, 4.8, 4.8, z_base=0.0, z_girdle=Z - 0.2, z_apex=Z + 1.6, rot_deg=deg))
    return _finish_custom_halo(parts, y_mount_attach=-0.75 * R, z_thick=Z, max_xy=180.0)


def build_c027_kayoko_h02_punk_safetypin_clasp() -> mf.Manifold:
    """PS68 punk safety-pin & ear-piercing chain collar clasp (sculpted oversized safety-pin + coiled spring + 3 hanging piercing charms, asymmetric)."""
    parts: list[mf.Manifold] = []
    # Chunky punk safety-pin top spine & lower needle rail
    parts.append(_sculpted_bar_ribbon((-34.0, 7.5), (30.0, 7.5), width=6.2, z_foot=1.8, z_peak=6.6, sharpness=0.45, n_s=40, n_u=20))
    parts.append(_sculpted_bar_ribbon((-34.0, -7.5), (28.0, -7.5), width=5.0, z_foot=1.8, z_peak=5.8, sharpness=0.45, n_s=36, n_u=18))
    # Left coiled safety-pin spring loop (ring + domed spring coil ridges!)
    parts.append(build_halo_ring_element(5.5, 11.5, 6.2, 0.9, n_seg=44).translate([-33.0, 0.0, 0.0]))
    # Right heavy beveled gothic safety-pin clasp hood with faceted diamond stud
    hood = _beveled_poly(_ensure_ccw(np.array([
        [20.0, -12.5], [37.0, -10.5], [40.0, 0.0], [37.0, 10.5], [20.0, 12.5], [16.0, 0.0],
    ])), z_thick=7.4, bevel=1.35, bot_bevel=0.35)
    hood_gem = make_faceted_diamond_gem_mm(29.0, 0.0, 5.2, 6.4, z_base=3.0, z_girdle=6.8, z_apex=9.4)
    # Central solid punk backing plate between upper & lower bars so brooch pin & magnet seat cleanly!
    center_plq = _chamfered_box(38.0, 18.0, 4.8, bevel=0.85, cx=-2.0, cy=0.0, z0=0.0)
    # 3 edgy hanging faceted punk piercing spikes dangling from bottom rail + jump eyelets
    for idx, sx in enumerate((-15.0, -2.0, 11.0)):
        eye = make_jump_ring_eyelet(sx, -11.5, outer_r=4.2, hole_r=1.8, z_base=0.0, z_top=4.6, bevel=0.6, n_seg=28)
        sp_len = 19.0 if idx == 1 else 14.5
        sp = _swept_centerline_ribbon(
            [(sx, -12.0), (sx, -12.0 - 0.45 * sp_len), (sx, -12.0 - sp_len)],
            [2.4, 3.2, 0.85],
            prof_baroque_keel(z_foot=1.6, z_peak_fn=5.8, sharpness=0.72), n_s=24, n_u=16,
        )
        parts.extend([eye, sp])
    parts.extend([hood, hood_gem, center_plq])
    m = clip_flat_back(union_all(parts), z_min=0.0)
    return _apply_brooch_and_magnet(m, pin_len=30.0, mag_dia=8.2, cx=-2.0, cy=0.0)


def build_c027_kayoko_h03_combat_boot_buckle() -> mf.Manifold:
    """Heavy combat-boot & jacket industrial belt buckle (double-bar knurled roller + 6 punk pyramid studs + dual 30mm slots)."""
    W, H, Z = 74.0, 54.0, 8.2
    hw, hh = 0.5 * W, 0.5 * H
    outer = _ensure_ccw(np.array([
        [-hw + 4.5, -hh], [hw - 4.5, -hh], [hw, -hh + 5.0], [hw, hh - 5.0],
        [hw - 4.5, hh], [-hw + 4.5, hh], [-hw, hh - 5.0], [-hw, -hh + 5.0],
    ], dtype=np.float64))
    body = _beveled_poly(outer, z_thick=Z, bevel=1.35, bot_bevel=0.4, name="kay_boot_bkl")
    s_l = _beveled_slot_cutter(6.0, 31.0, 0.0, Z, flare=0.85, cx=-hw + 10.0, cy=0.0)
    s_r = _beveled_slot_cutter(6.0, 31.0, 0.0, Z, flare=0.85, cx=hw - 10.0, cy=0.0)
    bay = _chamfered_box(38.0, 34.0, 2.8, bevel=0.55, cx=0.0, cy=0.0, z0=Z - 2.2)
    parts: list[mf.Manifold] = [body - (s_l + s_r + bay)]
    # Heavy industrial knurled cylindrical roller bar down center + buckle tongue prong!
    rol_prof = np.array([
        [0.0, -17.0], [4.6, -17.0], [5.4, -15.5], [5.4, -10.0], [4.5, -9.2], [5.4, -8.4],
        [5.4, -2.0], [4.5, -1.2], [5.4, -0.4], [5.4, 8.4], [4.5, 9.2], [5.4, 10.0],
        [5.4, 15.5], [4.6, 17.0], [0.0, 17.0],
    ], dtype=np.float64)
    roller = mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(rol_prof)]), circular_segments=48).rotate([-90.0, 0.0, 0.0]).translate([-6.0, 0.0, Z - 1.2])
    prong = _sculpted_bar_ribbon((-6.0, 0.0), (19.0, 0.0), width=5.6, z_foot=Z - 1.2, z_peak=Z + 2.8, sharpness=0.65, n_s=32, n_u=18)
    # Sculpted C^2 gothic punk rail moldings lining top & bottom edges + 4 industrial corner bolts!
    rail_t = _swept_centerline_ribbon(
        [(-25.0, hh - 5.2), (-10.0, hh - 3.2), (10.0, hh - 3.2), (25.0, hh - 5.2)], [2.2, 2.8, 2.8, 2.2],
        prof_baroque_keel(z_foot=Z - 1.0, z_peak_fn=Z + 1.6, sharpness=0.6), n_s=36, n_u=18,
    )
    rail_b = rail_t.mirror([0.0, 1.0, 0.0])
    bolts = union_all([_hex_bolt_boss(sx * (hw - 4.8), sy * (hh - 5.8), 2.2, Z - 2.0, Z + 0.7) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])
    parts.extend([roller, prong, rail_t, rail_b, bolts])
    # 6 sharp punk pyramidal studs lining top & bottom heavy buckle rails
    for sx in (-16.0, 0.0, 16.0):
        for sy in (-hh + 5.2, hh - 5.2):
            parts.append(make_faceted_diamond_gem_mm(sx, sy, 3.6, 3.6, z_base=Z - 1.5, z_girdle=Z + 0.3, z_apex=Z + 2.8, rot_deg=45.0))
    return _ground_manifold(clip_flat_back(union_all(parts), z_min=0.0), center_xy=True)


def build_c027_kayoko_p02_punk_pyramid_stud() -> mf.Manifold:
    """Edgy Gehenna punk square-pyramid jacket collar stud (x6, flush rear stitch tunnel)."""
    base = _beveled_poly(_regular_poly(4, 12.0, phase_deg=45.0), z_thick=4.6, bevel=0.85, bot_bevel=0.3)
    pyr = make_faceted_diamond_gem_mm(0.0, 0.0, 8.6, 8.6, z_base=2.5, z_girdle=4.6, z_apex=9.2, rot_deg=45.0)
    rivs = union_all([
        make_domed_bead_mm(sx * 5.8, sy * 5.8, 1.35, 1.35, z_base=2.5, z_foot=4.2, z_peak=5.6, n_ang=14, n_rad=5)
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)
    ])
    m = clip_flat_back(base + pyr + rivs, z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.1, tunnel_h=1.25, pocket_len=1.8, axis="x")
    return _ground_manifold(m, center_xy=True)


def build_c027_kayoko_p03_ear_cuff_ring() -> mf.Manifold:
    """Kayoko gothic clip-on ear-cuff piercing ring (x2, open C-cuff w/ twin micro-spikes)."""
    ring = build_halo_ring_element(7.2, 11.4, 5.0, 0.85, n_seg=48, arc_gaps=[(330.0, 30.0)])
    sp1 = make_faceted_diamond_gem_mm(-11.0, 0.0, 3.2, 2.4, z_base=0.0, z_girdle=3.4, z_apex=5.8)
    sp2 = make_faceted_diamond_gem_mm(0.0, 11.0, 2.4, 3.2, z_base=0.0, z_girdle=3.4, z_apex=5.8)
    sp3 = make_faceted_diamond_gem_mm(0.0, -11.0, 2.4, 3.2, z_base=0.0, z_girdle=3.4, z_apex=5.8)
    return _ground_manifold(clip_flat_back(union_all([ring, sp1, sp2, sp3]), z_min=0.0), center_xy=True)


def build_c027_kayoko_p04_ps68_zip_spike() -> mf.Manifold:
    """PS68 heavy faceted dagger-spike jacket zipper pull (x4, reinforced top ring eyelet)."""
    pts = _ensure_ccw(np.array([[-5.5, 14.0], [5.5, 14.0], [7.5, 0.0], [0.0, -22.0], [-7.5, 0.0]]))
    body = _beveled_poly(pts, z_thick=4.8, bevel=1.1, bot_bevel=0.3, center_peak_add=0.7)
    eye = make_jump_ring_eyelet(0.0, 17.0, outer_r=5.2, hole_r=2.5, z_base=0.0, z_top=4.4, bevel=0.65, n_seg=32)
    return _ground_manifold(clip_flat_back(body + eye, z_min=0.0), center_xy=True)


# ===========================================================================
# 13. C028 Mutsuki Asagi (Gehenna PS68)
# ===========================================================================
def build_c028_mutsuki_h01_halo() -> mf.Manifold:
    """Playful devil-tail & diamond-bomb crimson halo (~161 mm, spoked crimson ring + C^2 curving spade devil-tail barbs, asymmetric)."""
    R = 78.5
    Z = 4.6
    parts: list[mf.Manifold] = [
        build_halo_ring_element(0.70 * R, 0.78 * R, Z, 0.85, n_seg=96),
        build_halo_ring_element(0.46 * R, 0.52 * R, Z - 0.15, 0.75, n_seg=84),
    ]
    # Cheeky curling C^2 devil-tail sweeping off upper-right with a sharp faceted spade tip!
    tail_pts = [
        (0.72 * R * math.cos(math.radians(38.0)), 0.72 * R * math.sin(math.radians(38.0))),
        (0.95 * R * math.cos(math.radians(48.0)), 0.95 * R * math.sin(math.radians(48.0))),
        (1.04 * R * math.cos(math.radians(66.0)), 1.04 * R * math.sin(math.radians(66.0))),
        (0.92 * R * math.cos(math.radians(80.0)), 0.92 * R * math.sin(math.radians(80.0))),
    ]
    parts.append(_swept_centerline_ribbon(
        tail_pts, [4.0, 4.4, 3.6, 2.4],
        prof_baroque_keel(z_foot=1.8, z_peak_fn=Z + 1.3, sharpness=0.65), n_s=44, n_u=18, name="mutsuki_dtail",
    ))
    # Faceted spade arrow-tip on the devil tail!
    tx, ty = tail_pts[-1]
    parts.append(make_faceted_diamond_gem_mm(tx - 2.0, ty + 2.0, 7.2, 9.6, z_base=0.0, z_girdle=Z - 0.2, z_apex=Z + 2.0, rot_deg=35.0))
    # Playful symmetric counter-hook on upper-left + 6 diamond-bomb spark spikes around ring!
    for deg in (132.0, 180.0, 225.0, 270.0, 315.0, 0.0):
        rad = math.radians(deg)
        ca, sa = math.cos(rad), math.sin(rad)
        parts.append(_sculpted_bar_ribbon((0.47 * R * ca, 0.47 * R * sa), (0.76 * R * ca, 0.76 * R * sa), width=4.4, z_foot=1.6, z_peak=Z + 0.5, n_s=18, n_u=14))
        if deg != 270.0:
            parts.append(_faceted_radial_spike(0.72 * R, 0.96 * R, deg, base_half_w=4.6, z_thick=Z, z_peak=Z + 1.3))
            parts.append(make_beveled_diamond_bezel_mm(
                0.74 * R * ca, 0.74 * R * sa, 6.2, 6.2, 4.2, 4.2, 2.2, 2.2,
                z_base=0.0, z_skirt=2.0, z_ridge=Z + 1.1, z_groove=Z - 0.4, rot_deg=deg,
            ))
    # Top cheeky diamond-bomb spark star bridging inner & outer rings
    parts.append(make_orthogonal_4pt_star_mm(0.0, 0.62 * R, 11.0, 16.0, 14.0, 3.8, 3.8, z_base=0.0, z_skirt=2.2, z_valley=Z, z_apex=Z + 1.9))
    return _finish_custom_halo(parts, y_mount_attach=-0.76 * R, z_thick=Z, max_xy=166.0)


def build_c028_mutsuki_h02_heart_detonator_clasp() -> mf.Manifold:
    """Sculpted explosive-satchel heart-detonator belt clasp (beveled heart-bomb core, spark-fuse dial, tactical levers, belt slots + magnet)."""
    W, H, Z = 72.0, 50.0, 7.6
    hw, hh = 0.5 * W, 0.5 * H
    outer = _ensure_ccw(np.array([
        [-hw + 6.0, -hh], [hw - 6.0, -hh], [hw, -hh + 6.0], [hw, hh - 6.0],
        [hw - 6.0, hh], [-hw + 6.0, hh], [-hw, hh - 6.0], [-hw, -hh + 6.0],
    ], dtype=np.float64))
    frame = _beveled_poly(outer, z_thick=Z, bevel=1.35, bot_bevel=0.4, name="mut_det_frame")
    s_l = _beveled_slot_cutter(5.6, 26.5, 0.0, Z, flare=0.85, cx=-hw + 9.0, cy=0.0)
    s_r = _beveled_slot_cutter(5.6, 26.5, 0.0, Z, flare=0.85, cx=hw - 9.0, cy=0.0)
    parts: list[mf.Manifold] = [frame - (s_l + s_r)]
    # Sculpted mischievous heart-bomb boss proud at center
    ht = _beveled_poly(_heart_poly(17.5, 17.0, cy=-1.5), z_thick=3.4, bevel=1.2, z_base=Z - 1.0, bot_bevel=0.0, center_peak_add=0.5)
    # Raised explosive-spark 4-pt diamond detonator dial inside the heart + fuse collar on top!
    dial = make_orthogonal_4pt_star_mm(0.0, -1.5, 10.0, 10.0, 10.0, 3.6, 3.6, z_base=Z + 0.5, z_skirt=Z + 2.2, z_valley=Z + 2.8, z_apex=Z + 4.4, rot_deg=45.0)
    fuse_neck = _chamfered_box(10.0, 7.5, 3.2, bevel=0.7, cx=0.0, cy=16.0, z0=Z - 0.8)
    # C^2 curling cartoon bomb-fuse trail curving gracefully to top-right spark!
    fuse = _swept_centerline_ribbon(
        [(0.0, 18.0), (8.0, 22.0), (16.0, 19.5)], [2.0, 2.2, 1.4],
        prof_baroque_keel(z_foot=Z - 0.6, z_peak_fn=Z + 2.2, sharpness=0.45), n_s=24, n_u=14,
    )
    spark = make_radial_star_mm(16.5, 19.5, 5, 6.2, 6.2, 2.6, z_base=Z - 0.5, z_skirt=Z + 0.8, z_valley=Z + 1.6, z_apex=Z + 3.0)
    # Twin side tactical safety-switch toggles
    for sx in (-20.0, 20.0):
        parts.append(make_domed_bead_mm(sx, -15.0, 3.2, 3.2, z_base=Z - 1.0, z_foot=Z + 0.4, z_peak=Z + 2.2, n_ang=18, n_rad=7))
        parts.append(_hex_bolt_boss(sx, 15.0, 2.3, Z - 1.5, Z + 0.8))
    parts.extend([ht, dial, fuse_neck, fuse, spark])
    m = clip_flat_back(union_all(parts), z_min=0.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=-1.5, dia=8.2, depth=2.0)
    return _ground_manifold(m, center_xy=True)


def build_c028_mutsuki_h03_gothic_twintail_hairpin() -> mf.Manifold:
    """Gothic ribbon twin-tail hairpin pair (qty=2, C^2 bat-wing gothic bow ribbon + crimson diamond jewel + rear hair-clip tunnel)."""
    parts: list[mf.Manifold] = []
    # Sweeping C^2 scalloped bat-wing gothic ribbon bow (mirrored L/R)
    wing_r = _swept_centerline_ribbon(
        [(3.0, 3.0), (15.0, 13.5), (29.0, 11.5), (34.0, 0.5), (25.0, -9.0), (4.0, -3.5)],
        [3.6, 5.2, 5.8, 4.4, 4.0, 3.2],
        prof_concave_fluted_band(z_foot=1.8, z_rim_in=6.4, z_rim_out=7.0, z_floor=4.2, u_val=0.5),
        n_s=52, n_u=22, name="mut_bow_r",
    )
    # Sharp scalloped bat-wing tail streamers below bow
    tail_r = _swept_centerline_ribbon(
        [(5.0, -4.5), (14.0, -15.0), (22.0, -23.0)],
        [3.8, 4.6, 1.3],
        prof_baroque_keel(z_foot=1.8, z_peak_fn=5.8, sharpness=0.65), n_s=32, n_u=18, name="mut_tail_r",
    )
    # Wing-edge devil-barb pips
    barb_r = make_faceted_diamond_gem_mm(29.0, 11.0, 3.2, 4.4, z_base=1.8, z_girdle=5.6, z_apex=7.6, rot_deg=-30.0)
    parts.append(mirror_x_union(wing_r + tail_r + barb_r))
    # Central faceted crimson diamond bezel & jewel
    parts.append(_beveled_poly(_regular_poly(4, 14.5, 15.5), z_thick=5.6, bevel=1.1, bot_bevel=0.3))
    parts.append(make_beveled_diamond_bezel_mm(0.0, 0.0, 11.0, 13.0, 7.8, 9.4, 4.6, 5.6, z_base=0.0, z_skirt=2.4, z_ridge=7.8, z_groove=4.6))
    parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 4.4, 5.4, z_base=3.0, z_girdle=6.0, z_apex=9.2))
    m = clip_flat_back(union_all(parts), z_min=0.0)
    return _apply_hairclip_tunnel(m, cx=0.0, cy=0.0, bar_w=5.4, tun_w=8.4, tun_h=2.0, pocket_len=3.2)


def build_c028_mutsuki_p02_spade_tail_charm() -> mf.Manifold:
    """Mini devil spade-tail satchel bag charm (x2, top jump-ring eyelet + rear magnet)."""
    sp = _beveled_poly(_heart_poly(11.0, 10.5), z_thick=4.8, bevel=1.0, bot_bevel=0.3).rotate([0.0, 0.0, 180.0])
    tail = _swept_centerline_ribbon([(0.0, 8.0), (4.0, 14.0), (0.0, 20.0)], [2.2, 2.4, 1.8],
                                    prof_baroque_keel(z_foot=1.6, z_peak_fn=4.8, sharpness=0.5), n_s=22, n_u=14)
    eye = make_jump_ring_eyelet(0.0, 23.0, outer_r=4.8, hole_r=2.3, z_base=0.0, z_top=4.4, bevel=0.65, n_seg=32)
    m = clip_flat_back(union_all([sp, tail, eye]), z_min=0.0)
    return _ground_manifold(apply_magnet_pocket(m, cx=0.0, cy=-1.0, dia=6.2, depth=1.85), center_xy=True)


def build_c028_mutsuki_p03_ps68_skirt_button() -> mf.Manifold:
    return _make_char_button(21.5, z_thick=5.2, shape="oct", motif="diamond_bomb", n_rim_beads=4)


def build_c028_mutsuki_p04_bomb_pin_collar_clip() -> mf.Manifold:
    """Mini explosive-grenade pin pull-ring collar clip (x2, flush rear stitch tunnel)."""
    ring = build_halo_ring_element(7.0, 11.2, 4.8, 0.85, n_seg=36).translate([0.0, 6.0, 0.0])
    tab = _beveled_poly(np.array([[-7.5, -13.0], [7.5, -13.0], [9.0, 0.0], [-9.0, 0.0]]), z_thick=5.2, bevel=0.95, bot_bevel=0.3)
    gem = make_faceted_diamond_gem_mm(0.0, -6.5, 4.0, 4.6, z_base=2.5, z_girdle=5.0, z_apex=7.2)
    m = clip_flat_back(union_all([ring, tab, gem]), z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=-6.5, bar_width=2.8, bar_thick=1.15, tunnel_w=2.1, tunnel_h=1.25, pocket_len=1.8, axis="x")
    return _ground_manifold(m, center_xy=True)


# ===========================================================================
# 14. C029 Haruka Igusa (Gehenna PS68)
# ===========================================================================
def build_c029_haruka_h01_halo() -> mf.Manifold:
    """Delicate jagged thorn-petal purple Gehenna halo (~169 mm, inner violet ring + 6 sweeping C^2 jagged thorn-petal diamond forks)."""
    R = 82.5
    Z = 4.5
    parts: list[mf.Manifold] = [
        build_halo_ring_element(0.62 * R, 0.69 * R, Z, 0.82, n_seg=96),
        build_halo_ring_element(0.42 * R, 0.48 * R, Z - 0.15, 0.72, n_seg=84),
    ]
    # 6 sweeping jagged thorn-petal diamond forks radiating gracefully around the violet ring!
    for k in range(6):
        deg = 90.0 + k * 60.0
        rad = math.radians(deg)
        ca, sa = math.cos(rad), math.sin(rad)
        parts.append(_sculpted_bar_ribbon((0.44 * R * ca, 0.44 * R * sa), (0.68 * R * ca, 0.68 * R * sa), width=4.0, z_foot=1.6, z_peak=Z + 0.5, n_s=18, n_u=14))
        if abs(deg % 360.0 - 270.0) > 1.0:
            # Split thorn-petal fork arching outward into a sharp gothic diamond petal!
            fork_l = _swept_centerline_ribbon(
                [(0.64 * R, -3.0), (0.82 * R, -11.5), (1.01 * R, 0.0)], [2.8, 3.6, 1.0],
                prof_baroque_keel(z_foot=1.6, z_peak_fn=Z + 1.2, sharpness=0.72), n_s=32, n_u=16, name="har_fork",
            )
            fork_r = fork_l.mirror([0.0, 1.0, 0.0])
            parts.append((fork_l + fork_r).rotate([0.0, 0.0, deg]))
            parts.append(make_faceted_diamond_gem_mm(0.655 * R * ca, 0.655 * R * sa, 4.4, 4.4, z_base=0.0, z_girdle=Z - 0.2, z_apex=Z + 1.5, rot_deg=deg))
        # Fine jagged thorn barbs between each fork
        a_mid = deg + 30.0
        parts.append(_faceted_radial_spike(0.64 * R, 0.88 * R, a_mid, base_half_w=3.8, z_thick=Z - 0.1, z_peak=Z + 1.1))
        parts.append(_faceted_radial_spike(0.45 * R, 0.29 * R, a_mid, base_half_w=2.8, z_thick=Z - 0.2, z_peak=Z + 0.6))
    return _finish_custom_halo(parts, y_mount_attach=-0.68 * R, z_thick=Z, max_xy=174.0)


def build_c029_haruka_h02_potted_weed_grenade_brooch() -> mf.Manifold:
    """PS68 potted-weed & grenade lapel brooch (fluted pineapple frag-grenade nested in gothic planter crest w/ C^2 sprouting weed fronds)."""
    parts: list[mf.Manifold] = []
    # Ornate chamfered gothic medallion backing plate
    base_oct = _regular_poly(8, 25.0, 30.0, phase_deg=22.5)
    parts.append(_beveled_poly(base_oct, z_thick=4.8, bevel=1.1, bot_bevel=0.3, name="har_br_base"))
    # Terracotta-style chamfered tapered planter pot base (lower half)
    pot_pts = _ensure_ccw(np.array([[-15.5, -2.0], [15.5, -2.0], [11.5, -23.0], [-11.5, -23.0]]))
    pot_rim = _chamfered_box(34.0, 6.2, 6.8, bevel=1.0, cx=0.0, cy=-1.5, z0=0.0)
    parts.append(_beveled_poly(pot_pts, z_thick=6.4, bevel=1.2, z_base=0.0, bot_bevel=0.3))
    parts.append(pot_rim)
    # Sculpted quilted pineapple fragmentation grenade sitting proudly inside the planter!
    gren_base = make_domed_bead_mm(0.0, 4.0, 12.0, 14.5, z_base=2.0, z_foot=5.4, z_peak=9.8, n_ang=28, n_rad=10)
    # Diamond pineapple-frag grid grooves carved cleanly across grenade body
    grid_cuts = []
    for offset in (-8.0, 0.0, 8.0):
        grid_cuts.append(mf.Manifold.cube([26.0, 1.4, 3.0], center=True).rotate([0.0, 0.0, 36.0]).translate([0.0, 4.0 + offset, 9.2]))
        grid_cuts.append(mf.Manifold.cube([26.0, 1.4, 3.0], center=True).rotate([0.0, 0.0, -36.0]).translate([0.0, 4.0 + offset, 9.2]))
    parts.append(gren_base - union_all(grid_cuts))
    # Grenade fuse spoon collar + playful C^2 sprouting weed leaves bursting joyfully from the top!!
    parts.append(_chamfered_box(9.5, 6.5, 4.5, bevel=0.7, cx=0.0, cy=18.5, z0=3.5))
    leaf_r1 = _swept_centerline_ribbon(
        [(1.5, 19.0), (11.0, 28.0), (22.0, 26.0), (26.0, 18.0)], [2.2, 4.8, 4.0, 1.0],
        prof_baroque_keel(z_foot=2.4, z_peak_fn=7.8, sharpness=0.6), n_s=36, n_u=18, name="weed_r1",
    )
    leaf_r2 = _swept_centerline_ribbon(
        [(1.0, 16.0), (10.0, 18.0), (19.0, 12.0)], [2.0, 3.8, 0.9],
        prof_baroque_keel(z_foot=2.4, z_peak_fn=7.2, sharpness=0.6), n_s=28, n_u=16, name="weed_r2",
    )
    leaf_top = _swept_centerline_ribbon(
        [(0.0, 19.0), (0.0, 29.0), (0.0, 37.0)], [2.4, 4.2, 0.9],
        prof_baroque_keel(z_foot=2.4, z_peak_fn=8.2, sharpness=0.62), n_s=28, n_u=16, name="weed_top",
    )
    parts.extend([mirror_x_union(leaf_r1 + leaf_r2), leaf_top])
    # Cute dewdrop diamond gem on pot front
    parts.append(make_faceted_diamond_gem_mm(0.0, -12.0, 4.2, 5.4, z_base=3.0, z_girdle=6.2, z_apex=8.8))
    m = clip_flat_back(union_all(parts), z_min=0.0)
    return _apply_brooch_and_magnet(m, pin_len=28.0, mag_dia=8.2, cy=-2.0)


def build_c029_haruka_h03_gothic_chain_belt_clasp() -> mf.Manifold:
    """Pleated-skirt gothic chain belt clasp (scalloped violet-gothic waist clasp w/ sculpted chain links, amethyst bezel, belt slots + chain eyelets)."""
    W, H, Z = 74.0, 46.0, 7.2
    hw, hh = 0.5 * W, 0.5 * H
    outer = _ensure_ccw(np.array([
        [-hw + 6.0, -hh], [hw - 6.0, -hh], [hw, -hh + 6.0], [hw, hh - 6.0],
        [hw - 6.0, hh], [0.0, hh + 5.0], [-hw + 6.0, hh], [-hw, hh - 6.0], [-hw, -hh + 6.0],
    ], dtype=np.float64))
    body = _beveled_poly(outer, z_thick=Z, bevel=1.35, bot_bevel=0.4, name="har_chain_clasp")
    s_l = _beveled_slot_cutter(5.4, 23.5, 0.0, Z, flare=0.8, cx=-hw + 9.0, cy=0.0)
    s_r = _beveled_slot_cutter(5.4, 23.5, 0.0, Z, flare=0.8, cx=hw - 9.0, cy=0.0)
    parts: list[mf.Manifold] = [body - (s_l + s_r)]
    # Sculpted interlocking bevel chain relief draped symmetrically across the clasp face!
    for sx in (-16.0, 16.0):
        ang = np.linspace(0.0, 2.0 * math.pi, 32, endpoint=False)
        o_xy = np.column_stack([sx + 9.5 * np.cos(ang), 6.2 * np.sin(ang)])
        i_xy = np.column_stack([sx + 5.8 * np.cos(ang), 3.0 * np.sin(ang)])
        parts.append(make_beveled_frame_ring(o_xy, 0.5 * (o_xy + i_xy), i_xy, z_base=Z - 1.5, z_outer_lip=Z + 0.3, z_ridge=Z + 2.2, z_inner_lip=Z + 0.3))
    # Central amethyst faceted bezel & gem + twin lower hanging chain-anchor eyelets!
    parts.append(make_beveled_diamond_bezel_mm(0.0, 0.0, 11.5, 14.5, 8.2, 10.6, 4.8, 6.2, z_base=Z - 1.5, z_skirt=Z + 0.2, z_ridge=Z + 2.8, z_groove=Z + 0.6))
    parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 4.6, 6.0, z_base=Z - 0.5, z_girdle=Z + 1.5, z_apex=Z + 4.0))
    eye_r = make_jump_ring_eyelet(19.0, -hh - 3.5, outer_r=6.0, hole_r=2.8, z_base=0.0, z_top=5.4, bevel=0.8, n_seg=32)
    parts.append(mirror_x_union(eye_r))
    # Flanking thorn scroll trims
    scr_r = _swept_centerline_ribbon([(10.0, 14.0), (19.0, 16.5), (26.0, 12.0)], [2.2, 2.8, 1.1],
                                     prof_baroque_keel(z_foot=Z - 0.8, z_peak_fn=Z + 1.8, sharpness=0.65), n_s=24, n_u=14)
    parts.append(mirror_x_union(scr_r))
    m = clip_flat_back(union_all(parts), z_min=0.0)
    return _ground_manifold(apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=8.2, depth=2.0), center_xy=True)


def build_c029_haruka_p02_thorn_leaf_hairpin() -> mf.Manifold:
    """Delicate gothic thorn-leaf hairpin (x2, C^2 leaf crest + flush rear hair-clip tunnel)."""
    bar = _swept_centerline_ribbon(
        [(-24.0, -2.0), (-8.0, 3.5), (8.0, 3.5), (24.0, -2.0)], [1.6, 5.4, 5.4, 1.6],
        prof_baroque_keel(z_foot=1.8, z_peak_fn=5.6, sharpness=0.68), n_s=40, n_u=18,
    )
    gem = make_faceted_diamond_gem_mm(0.0, 3.0, 4.4, 3.6, z_base=2.5, z_girdle=5.2, z_apex=7.4)
    m = clip_flat_back(bar + gem, z_min=0.0)
    return _apply_hairclip_tunnel(m, cx=0.0, cy=2.5, bar_w=4.6, tun_w=7.4, tun_h=1.9, pocket_len=2.8)


def build_c029_haruka_p03_violet_coat_button() -> mf.Manifold:
    return _make_char_button(21.0, z_thick=5.4, shape="hex", motif="thorn_star", n_rim_beads=6)


def build_c029_haruka_p04_skirt_chain_link() -> mf.Manifold:
    """Slender gothic-almond pleated-skirt hanging chain link (x6, smooth beveled frame + thorn gems, character-unique)."""
    ang = np.linspace(0.0, 2.0 * math.pi, 36, endpoint=False)
    o = np.column_stack([16.5 * np.sign(np.cos(ang)) * np.power(np.abs(np.cos(ang)), 1.25), 10.5 * np.sign(np.sin(ang)) * np.power(np.abs(np.sin(ang)), 1.15)])
    i = np.column_stack([10.5 * np.sign(np.cos(ang)) * np.power(np.abs(np.cos(ang)), 1.25), 5.2 * np.sign(np.sin(ang)) * np.power(np.abs(np.sin(ang)), 1.15)])
    link = make_beveled_frame_ring(_ensure_ccw(o), _ensure_ccw(0.5 * (o + i)), _ensure_ccw(i), z_base=0.0, z_outer_lip=2.0, z_ridge=4.8, z_inner_lip=2.0, name="har_link")
    beads = mirror_x_union(make_domed_bead_mm(13.5, 0.0, 2.4, 2.4, z_base=1.5, z_foot=4.2, z_peak=5.8, n_ang=16, n_rad=6))
    return _ground_manifold(clip_flat_back(link + beads, z_min=0.0), center_xy=True)


# ===========================================================================
# 15. C030 Serika Kuromi & Ayane Okusora (Abydos Foreclosure Task Force)
# ===========================================================================
def build_c030_serika_ayane_h01_halo() -> mf.Manifold:
    """Abydos twin-notched solar-ring halo (~157 mm, Serika's notched double-ring arcs + Ayane's inner 4-ray solar compass)."""
    R = 78.5
    Z = 4.6
    parts: list[mf.Manifold] = [
        # Outer radiant Abydos ring with Serika's twin symmetrical side notches!
        build_halo_ring_element(0.80 * R, 0.88 * R, Z, 0.85, n_seg=96,
                                arc_gaps=[(12.0, 26.0), (154.0, 168.0), (192.0, 206.0), (334.0, 348.0)]),
        # Inner solid Abydos solar halo ring
        build_halo_ring_element(0.58 * R, 0.65 * R, Z - 0.1, 0.80, n_seg=96),
        # Center crisp sun-core ring
        build_halo_ring_element(0.24 * R, 0.30 * R, Z + 0.1, 0.65, n_seg=64),
    ]
    # 4 Abydos cardinal solar-compass spires bridging center ring to outer perimeter
    for deg in (0.0, 90.0, 180.0, 270.0):
        rad = math.radians(deg)
        ca, sa = math.cos(rad), math.sin(rad)
        r_tip = 0.99 * R if deg != 270.0 else 0.91 * R
        parts.append(_faceted_radial_spike(0.26 * R, r_tip, deg, base_half_w=5.2, z_thick=Z, z_peak=Z + 1.4))
        parts.append(make_beveled_diamond_bezel_mm(
            0.615 * R * ca, 0.615 * R * sa, 5.2, 5.2, 3.6, 3.6, 1.8, 1.8,
            z_base=0.0, z_skirt=2.0, z_ridge=Z + 1.0, z_groove=Z - 0.4, rot_deg=deg,
        ))
    # 4 twin-notched diagonal anchor bars locking the side split arcs cleanly into 1 solid island!
    for deg in (32.0, 148.0, 212.0, 328.0):
        rad = math.radians(deg)
        ca, sa = math.cos(rad), math.sin(rad)
        parts.append(_sculpted_bar_ribbon((0.60 * R * ca, 0.60 * R * sa), (0.86 * R * ca, 0.86 * R * sa), width=4.2, z_foot=1.6, z_peak=Z + 0.5, n_s=18, n_u=14))
        parts.append(make_domed_bead_mm(0.84 * R * ca, 0.84 * R * sa, 3.4, 3.4, z_base=0.0, z_foot=Z - 0.2, z_peak=Z + 1.4, n_ang=20, n_rad=7))
    for deg in (55.0, 125.0, 235.0, 305.0):
        rad = math.radians(deg)
        ca, sa = math.cos(rad), math.sin(rad)
        parts.append(_sculpted_bar_ribbon((0.26 * R * ca, 0.26 * R * sa), (0.63 * R * ca, 0.63 * R * sa), width=3.4, z_foot=1.4, z_peak=Z + 0.2, n_s=18, n_u=14))
    return _finish_custom_halo(parts, y_mount_attach=-0.85 * R, z_thick=Z, max_xy=176.0)


def build_c030_serika_ayane_h02_ayane_curved_round_glasses() -> mf.Manifold:
    """Ayane's curved round Abydos secretary glasses (IPD = 64 mm, twin OPEN beveled circular lenses at X=±32 mm, 2 underside temple bridges)."""
    ipd_half = 32.0
    r_o, r_i = 23.8, 18.8
    ang = np.linspace(0.0, 2.0 * math.pi, 56, endpoint=False)
    o_c = np.column_stack([ipd_half + r_o * np.cos(ang), r_o * np.sin(ang)])
    i_c = np.column_stack([ipd_half + r_i * np.cos(ang), r_i * np.sin(ang)])
    m_c = 0.5 * (o_c + i_c)
    # Sleek double-beveled round secretary spectacle rim (open transparent lens!)
    frame_r = make_beveled_frame_ring(o_c, m_c, i_c, z_base=0.0, z_outer_lip=2.4, z_ridge=5.8, z_inner_lip=2.4, name="ayane_lens_r")
    # Sculpted curved temple end-piece wing with Abydos double-rivet hinge lug!
    wing_r = _beveled_poly(_ensure_ccw(np.array([
        [ipd_half + r_o - 3.5, -4.5], [ipd_half + r_o + 15.5, -5.5], [ipd_half + r_o + 17.0, 2.0],
        [ipd_half + r_o + 15.5, 9.5], [ipd_half + r_o - 3.5, 8.5],
    ])), z_thick=5.2, bevel=0.95, bot_bevel=0.35, name="ayane_wing_r")
    hinge_r = union_all([
        make_domed_bead_mm(ipd_half + r_o + 2.5, 2.0 + dy, 1.9, 1.9, z_base=2.0, z_foot=4.8, z_peak=6.6, n_ang=16, n_rad=6)
        for dy in (-2.5, 2.5)
    ])
    # Sculpted ergonomic nose-pad wings hugging inner lens rim
    pad_r = _swept_centerline_ribbon(
        [(ipd_half - r_o + 1.5, 1.5), (ipd_half - r_o - 2.2, -3.5), (ipd_half - r_o - 1.5, -8.5)],
        [2.0, 2.4, 1.8], prof_baroque_keel(z_foot=1.4, z_peak_fn=4.4, sharpness=0.45), n_s=22, n_u=14,
    )
    # Graceful C^2 arched keyhole secretary nose bridge uniting L & R circular lenses cleanly!
    bridge = _swept_centerline_ribbon(
        [(-12.0, 3.0), (-6.0, 7.5), (0.0, 9.2), (6.0, 7.5), (12.0, 3.0)],
        [2.8, 2.6, 2.8, 2.6, 2.8],
        prof_baroque_keel(z_foot=1.6, z_peak_fn=5.6, sharpness=0.5), n_s=36, n_u=18, name="ayane_bridge",
    )
    flat = clip_flat_back_mm(union_all([mirror_x_union(frame_r + wing_r + hinge_r + pad_r), bridge]))
    # Twin guaranteed-interior underside temple elastic bridges on left & right hinge wings!
    br_x = ipd_half + r_o + 6.5
    br_l = _make_clean_underside_bridge(-br_x, 2.0, tun_w=10.4, tun_h=2.8, length=9.6, axis="y", base_embed=1.5)
    br_r = _make_clean_underside_bridge(br_x, 2.0, tun_w=10.4, tun_h=2.8, length=9.6, axis="y", base_embed=1.5)
    return apply_mw99_dome_wrap(union_all([flat, br_l, br_r]), r_horiz=78.5, r_vert=128.0, bridges=None, max_edge_mm=2.0)


def build_c030_serika_ayane_h03_shibaseki_ramen_brooch() -> mf.Manifold:
    """Serika's Shiba-Seki ramen-bowl & Abydos ribbon collar brooch (fluted ramen bowl + spiral narutomaki + crossed chopsticks + sailor ribbons, asymmetric)."""
    parts: list[mf.Manifold] = []
    # Sweeping C^2 Abydos sailor-collar ribbon tails framing behind the bowl
    rib_r = _swept_centerline_ribbon(
        [(6.0, -6.0), (19.0, -13.0), (31.0, -21.0), (35.0, -26.0)], [4.2, 5.2, 4.4, 1.4],
        prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.6, z_rim_out=6.0, z_floor=3.8, u_val=0.5),
        n_s=36, n_u=18, name="serika_rib",
    )
    parts.append(mirror_x_union(rib_r))
    # Sculpted traditional Shiba-Seki ramen bowl silhouette (curved trapezoidal lower bowl + wide rim lip + foot ring!)
    bowl_pts = _ensure_ccw(np.array([
        [-25.0, 4.0], [25.0, 4.0], [21.5, -9.0], [13.0, -17.5], [10.0, -21.5],
        [-10.0, -21.5], [-13.0, -17.5], [-21.5, -9.0],
    ], dtype=np.float64))
    bowl = _beveled_poly(bowl_pts, z_thick=6.2, bevel=1.3, bot_bevel=0.35, name="ramen_bowl")
    rim_bar = _sculpted_bar_ribbon((-24.5, 4.0), (24.5, 4.0), width=5.4, z_foot=3.0, z_peak=7.8, sharpness=0.45, n_s=32, n_u=18)
    # Recessed bowl Greek-key decorative stripe + twin domed narutomaki fish-cake swirl!
    naru_base = _flower_poly(10, 6.2, 7.6, cx=-7.5, cy=10.5, n_pts=50, power=0.4)
    naru = _beveled_poly(naru_base, z_thick=6.8, bevel=0.85, z_base=0.0, bot_bevel=0.25)
    naru_swirl = _sculpted_arc_ribbon(3.2, 0.0, 310.0, 1.6, z_foot=5.6, z_peak_fn=8.4, n_ctrl=11, n_s=36, n_u=14, cx=-7.5, cy=10.5)
    # Domed golden ramen egg half perched beside the narutomaki!
    egg = make_domed_bead_mm(8.0, 10.0, 7.8, 6.2, z_base=0.0, z_foot=5.2, z_peak=8.2, n_ang=24, n_rad=8)
    yolk = make_domed_bead_mm(8.0, 9.5, 3.8, 3.4, z_base=5.0, z_foot=7.4, z_peak=9.4, n_ang=20, n_rad=7)
    # Twin crossed diagonal sculpted wooden chopsticks resting jauntily across the bowl rim!
    chop1 = _swept_centerline_ribbon([(-26.0, 12.0), (0.0, 17.5), (27.0, 23.0)], [2.0, 1.8, 1.2],
                                     prof_baroque_keel(z_foot=4.0, z_peak_fn=8.8, sharpness=0.4), n_s=36, n_u=16)
    chop2 = _swept_centerline_ribbon([(-26.0, 7.0), (0.0, 14.0), (27.0, 21.0)], [2.0, 1.8, 1.2],
                                     prof_baroque_keel(z_foot=4.0, z_peak_fn=8.4, sharpness=0.4), n_s=36, n_u=16)
    # Abydos 6-ray emblem star embossed on front of the bowl
    star = make_radial_star_mm(0.0, -7.5, 6, 7.6, 5.2, 2.8, z_base=3.0, z_skirt=5.6, z_valley=6.4, z_apex=8.4)
    parts.extend([bowl, rim_bar, naru, naru_swirl, egg, yolk, chop1, chop2, star])
    m = clip_flat_back(union_all(parts), z_min=0.0)
    return _apply_brooch_and_magnet(m, pin_len=28.0, mag_dia=8.2, cy=-4.0)


def build_c030_serika_ayane_p02_sailor_collar_clip() -> mf.Manifold:
    """Abydos Foreclosure sailor-collar twin-bar chevron clip (x2, flush rear stitch tunnel)."""
    pts = _ensure_ccw(np.array([[-13.0, 10.0], [13.0, 10.0], [13.0, -4.0], [0.0, -14.0], [-13.0, -4.0]]))
    base = _beveled_poly(pts, z_thick=5.0, bevel=0.95, bot_bevel=0.3)
    b1 = _sculpted_bar_ribbon((-9.5, 3.5), (9.5, 3.5), width=2.8, z_foot=3.5, z_peak=6.4, n_s=18, n_u=12)
    b2 = _sculpted_bar_ribbon((-8.5, -2.5), (8.5, -2.5), width=2.8, z_foot=3.5, z_peak=6.4, n_s=18, n_u=12)
    m = clip_flat_back(base + b1 + b2, z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=-1.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.1, tunnel_h=1.25, pocket_len=1.8, axis="x")
    return _ground_manifold(m, center_xy=True)


def build_c030_serika_ayane_p03_shibaseki_ticket_fob() -> mf.Manifold:
    """Shiba-Seki Ramen VIP ticket keychain fob (x1, notched wooden-ticket silhouette + top bail)."""
    pts = _ensure_ccw(np.array([
        [-12.0, -21.0], [12.0, -21.0], [12.0, -4.0], [9.5, 0.0], [12.0, 4.0],
        [12.0, 21.0], [-12.0, 21.0], [-12.0, 4.0], [-9.5, 0.0], [-12.0, -4.0],
    ]))
    body = _beveled_poly(pts, z_thick=4.6, bevel=0.9, bot_bevel=0.3)
    star = make_radial_star_mm(0.0, 0.0, 6, 8.2, 5.6, 3.0, z_base=2.5, z_skirt=4.4, z_valley=5.0, z_apex=6.8)
    eye = make_jump_ring_eyelet(0.0, 24.0, outer_r=5.0, hole_r=2.4, z_base=0.0, z_top=4.2, bevel=0.65, n_seg=32)
    return _ground_manifold(clip_flat_back(body + star + eye, z_min=0.0), center_xy=True)


def build_c030_serika_ayane_p04_abydos_blazer_button() -> mf.Manifold:
    return _make_char_button(22.0, z_thick=5.4, shape="round", motif="sun6", n_rim_beads=6)


# ===========================================================================
# 16. C031 Nonomi Izayoi (Abydos Foreclosure Task Force)
# ===========================================================================
def build_c031_nonomi_h01_halo() -> mf.Manifold:
    """Bright golden twin-loop sun-ribbon halo (~177 mm, overlapping C^2 twin-loop golden infinity sun-ribbons + open inner sun ring)."""
    R = 85.5
    Z = 4.6
    parts: list[mf.Manifold] = [
        # Clean radiant golden core ring
        build_halo_ring_element(0.64 * R, 0.71 * R, Z, 0.85, n_seg=96),
        # Inner bright sun-pip ring
        build_halo_ring_element(0.42 * R, 0.48 * R, Z - 0.15, 0.75, n_seg=84),
    ]
    # Overlapping graceful C^2 twin-loop golden sun-ribbon figure-8 petals weaving around the ring!
    for tilt_deg in (-32.0, 32.0):
        ang = np.linspace(0.0, 2.0 * math.pi, 72, endpoint=False)
        rx_o, ry_o = 0.96 * R, 0.68 * R
        rx_i, ry_i = rx_o - 6.8, ry_o - 6.8
        ca_t, sa_t = math.cos(math.radians(tilt_deg)), math.sin(math.radians(tilt_deg))
        ox = rx_o * np.cos(ang)
        oy = ry_o * np.sin(ang)
        ix = rx_i * np.cos(ang)
        iy = ry_i * np.sin(ang)
        o_rot = np.column_stack([ca_t * ox - sa_t * oy, sa_t * ox + ca_t * oy])
        i_rot = np.column_stack([ca_t * ix - sa_t * iy, sa_t * ix + ca_t * iy])
        loop = clip_flat_back_mm(
            build_closed_ring_ribbon_mm(
                i_rot, o_rot,
                prof_baroque_keel(z_foot=1.8, z_peak_fn=Z + 0.8, sharpness=0.45),
                n_u=22, z_base=-1.0, name="nonomi_loop",
            )
        )
        parts.append(loop)
    # 8 glowing faceted solar ray pips & radial bridge bars
    for k in range(8):
        deg = k * 45.0
        rad = math.radians(deg)
        ca, sa = math.cos(rad), math.sin(rad)
        parts.append(_sculpted_bar_ribbon((0.44 * R * ca, 0.44 * R * sa), (0.69 * R * ca, 0.69 * R * sa), width=4.0, z_foot=1.6, z_peak=Z + 0.4, n_s=18, n_u=14))
        if deg != 270.0:
            parts.append(make_domed_bead_mm(0.675 * R * ca, 0.675 * R * sa, 3.8, 3.8, z_base=0.0, z_foot=Z - 0.2, z_peak=Z + 1.5, n_ang=20, n_rad=7))
    # Crown sun-star at top (+Y) where the twin sun-ribbons cross!
    parts.append(make_radial_star_mm(0.0, 0.72 * R, 6, 15.0, 10.5, 5.2, z_base=0.0, z_skirt=2.2, z_valley=Z, z_apex=Z + 2.0))
    return _finish_custom_halo(parts, y_mount_attach=-0.76 * R, z_thick=Z, max_xy=181.0)


def build_c031_nonomi_h02_gold_card_sunbow_brooch() -> mf.Manifold:
    """Abydos golden credit-card & sun-bow chest brooch (chamfered VIP gold card w/ EMV chip + Abydos star + C^2 sun-bow ribbons, asymmetric)."""
    parts: list[mf.Manifold] = []
    # Sweeping C^2 cheerful golden sun-bow ribbon wings fanning out behind the VIP card!
    bow_r = _swept_centerline_ribbon(
        [(14.0, 4.0), (26.0, 16.0), (38.0, 14.0), (41.0, 1.0), (31.0, -10.0), (14.0, -4.0)],
        [3.6, 5.0, 5.4, 4.2, 4.0, 3.2],
        prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.8, z_rim_out=6.4, z_floor=4.0, u_val=0.5),
        n_s=48, n_u=20, name="nonomi_bow",
    )
    tail_r = _swept_centerline_ribbon(
        [(10.0, -12.0), (20.0, -22.0), (28.0, -28.0)], [3.8, 4.8, 1.4],
        prof_baroque_keel(z_foot=1.8, z_peak_fn=5.4, sharpness=0.55), n_s=30, n_u=16, name="nonomi_tail",
    )
    parts.append(mirror_x_union(bow_r + tail_r))
    # Iconic chamfered rectangular Golden VIP Credit Card centered proudly on top!
    W_c, H_c, Z_c = 50.0, 32.0, 6.2
    card = _chamfered_box(W_c, H_c, Z_c, bevel=1.15, cx=0.0, cy=0.0, z0=0.0)
    bay = _chamfered_box(W_c - 6.0, H_c - 6.0, 1.6, bevel=0.4, cx=0.0, cy=0.0, z0=Z_c - 1.1)
    parts.append(card - bay)
    # Raised EMV gold micro-chip pad with circuit contact grid on left side (-13, +2)
    chip = _chamfered_box(10.5, 8.2, 2.2, bevel=0.45, cx=-13.5, cy=2.0, z0=Z_c - 1.2)
    chip_cuts = (
        mf.Manifold.cube([11.0, 0.9, 1.5], center=True).translate([-13.5, 2.0, Z_c + 0.8])
        + mf.Manifold.cube([0.9, 8.6, 1.5], center=True).translate([-15.5, 2.0, Z_c + 0.8])
        + mf.Manifold.cube([0.9, 8.6, 1.5], center=True).translate([-11.5, 2.0, Z_c + 0.8])
    )
    parts.append(chip - chip_cuts)
    # Embossed 'GOLD' lettering + Abydos 6-ray VIP hologram star + raised card-number bars!
    parts.append(_make_raised_text_solid("GOLD", font_size=7.4, extrude_h=1.5, z_base=Z_c - 1.2, cx=6.5, cy=6.5))
    parts.append(make_radial_star_mm(13.5, -5.0, 6, 7.2, 5.0, 2.5, z_base=Z_c - 1.3, z_skirt=Z_c - 0.1, z_valley=Z_c + 0.6, z_apex=Z_c + 2.0))
    for kx in (-16.0, -7.5, 1.0):
        parts.append(_chamfered_box(6.2, 2.0, 1.4, bevel=0.25, cx=kx, cy=-7.5, z0=Z_c - 1.2))
    m = clip_flat_back(union_all(parts), z_min=0.0)
    return _apply_brooch_and_magnet(m, pin_len=30.0, mag_dia=8.2)


def build_c031_nonomi_h03_curved_pleated_shoulder_clasp() -> mf.Manifold:
    """Curved pleated-cape gold shoulder clasp (ergonomic shoulder wrap, 7 radial pleated sun-fan ribs, Abydos star bezel, 2 underside bridges)."""
    W, H, Z = 84.0, 56.0, 4.8
    hw, hh = 0.5 * W, 0.5 * H
    # Sweeping fan-shell cape shoulder clasp silhouette
    ang_top = np.linspace(0.0, math.pi, 29)
    top_arc = np.column_stack([hw * np.cos(ang_top), -8.0 + 36.0 * np.sin(ang_top)])
    bot_arc = np.array([[-hw * 0.72, -hh], [0.0, -hh - 4.0], [hw * 0.72, -hh]], dtype=np.float64)
    outer = _subdivide_polygon(_ensure_ccw(np.vstack([top_arc, bot_arc])), max_edge=2.4)
    base = _beveled_poly(outer, z_thick=Z, bevel=1.3, bot_bevel=0.35, name="nonomi_cape_base")
    parts: list[mf.Manifold] = [base]
    # 7 radial C^2 sculpted pleated sun-fan ribs fanning upward across the cape clasp!
    for k in range(7):
        a = math.radians(18.0 + k * 24.0)
        ca, sa = math.cos(a), math.sin(a)
        parts.append(_sculpted_bar_ribbon(
            (12.0 * ca, -8.0 + 10.0 * sa), (38.0 * ca, -8.0 + 32.0 * sa),
            width=4.4, z_foot=Z - 0.6, z_peak=Z + 2.2, sharpness=0.58, n_s=24, n_u=16,
        ))
        parts.append(make_domed_bead_mm(36.0 * ca, -8.0 + 30.5 * sa, 2.8, 2.8, z_base=Z - 0.5, z_foot=Z + 0.8, z_peak=Z + 2.6, n_ang=18, n_rad=7))
    # Central Abydos sun-star medallion & pearl ring
    parts.append(make_beveled_diamond_bezel_mm(0.0, -8.0, 14.0, 14.0, 10.2, 10.2, 6.2, 6.2, z_base=Z - 0.6, z_skirt=Z + 0.8, z_ridge=Z + 3.0, z_groove=Z + 1.0))
    parts.append(make_radial_star_mm(0.0, -8.0, 6, 9.5, 6.8, 3.6, z_base=Z, z_skirt=Z + 1.6, z_valley=Z + 2.4, z_apex=Z + 4.4))
    flat = clip_flat_back_mm(union_all(parts))
    br_l = _make_clean_underside_bridge(-24.0, -8.0, tun_w=16.0, tun_h=3.0, length=10.0, axis="x", base_embed=1.6)
    br_r = _make_clean_underside_bridge(24.0, -8.0, tun_w=16.0, tun_h=3.0, length=10.0, axis="x", base_embed=1.6)
    return apply_mw99_dome_wrap(union_all([flat, br_l, br_r]), r_horiz=74.0, r_vert=120.0, bridges=None, max_edge_mm=2.2)


def build_c031_nonomi_p02_sun_ribbon_hairclip() -> mf.Manifold:
    """Abydos golden sun-ribbon sculpted wave hairclip (x2, flush rear hair-clip tunnel)."""
    wave = _swept_centerline_ribbon(
        [(-24.0, -2.5), (-11.0, 4.0), (0.0, 0.0), (11.0, 4.0), (24.0, -2.5)],
        [2.2, 5.2, 4.2, 5.2, 2.2],
        prof_baroque_keel(z_foot=1.8, z_peak_fn=5.8, sharpness=0.52), n_s=44, n_u=18,
    )
    sun = make_radial_star_mm(0.0, 0.5, 6, 6.4, 4.4, 2.2, z_base=2.5, z_skirt=4.8, z_valley=5.6, z_apex=7.6)
    m = clip_flat_back(wave + sun, z_min=0.0)
    return _apply_hairclip_tunnel(m, cx=0.0, cy=0.5, bar_w=4.6, tun_w=7.4, tun_h=1.9, pocket_len=2.8)


def build_c031_nonomi_p03_cape_pearl_button() -> mf.Manifold:
    return _make_char_button(23.0, z_thick=5.6, shape="scallop", motif="sun6", n_rim_beads=12)


def build_c031_nonomi_p04_vip_gold_star_buckle() -> mf.Manifold:
    """Abydos rounded sun-crested 25 mm satchel belt buckle (character-unique)."""
    outer = _regular_poly(36, 26.0, 22.0)
    body = _beveled_poly(outer, z_thick=7.4, bevel=1.35, bot_bevel=0.4)
    s_l = _beveled_slot_cutter(5.4, 26.0, 0.0, 7.4, flare=0.8, cx=-15.5, cy=0.0)
    s_r = _beveled_slot_cutter(5.4, 26.0, 0.0, 7.4, flare=0.8, cx=15.5, cy=0.0)
    star = make_radial_star_mm(0.0, 0.0, 6, 11.5, 8.2, 4.2, z_base=5.0, z_skirt=7.0, z_valley=7.8, z_apex=9.8)
    return _ground_manifold(clip_flat_back((body - (s_l + s_r)) + star, z_min=0.0), center_xy=True)


# ===========================================================================
# 17. C032 Shun Sunohara (Shanhaijing Plum Blossom Garden)
# ===========================================================================
def build_c032_shun_h01_halo() -> mf.Manifold:
    """Ornate emerald-jade plum-blossom filigree Shanhaijing halo (~162 mm, scalloped 5-petal plum filigree + ruyi cloud arches)."""
    R = 80.5
    Z = 4.6
    parts: list[mf.Manifold] = [
        # Scalloped 5-lobe plum-blossom outer filigree ribbon!
        build_halo_ring_element(0.62 * R, 0.69 * R, Z, 0.85, n_seg=100),
        build_halo_ring_element(0.42 * R, 0.48 * R, Z - 0.15, 0.75, n_seg=84),
    ]
    # 5 graceful arched ruyi plum-blossom petals sweeping around the halo perimeter (72 deg apart, crown at +90 deg!)
    for k in range(5):
        deg_c = 90.0 + k * 72.0
        # Sweeping C^2 ruyi cloud-arch petal spanning ±34 deg around deg_c
        arch = _sculpted_arc_ribbon(
            r_mid=lambda s: (0.66 + 0.34 * math.sin(s * math.pi)) * R,
            deg0=deg_c - 34.0, deg1=deg_c + 34.0,
            width_fn=lambda s: 5.2 + 2.8 * math.sin(s * math.pi),
            z_foot=1.8, z_peak_fn=lambda s: Z + 0.6 + 0.9 * math.sin(s * math.pi),
            sharpness=0.52, n_ctrl=13, n_s=48, n_u=20, name="shun_petal_arch",
        )
        parts.append(arch)
        # Sculpted 5-petal plum blossom floret nestled at each arch crest (avoiding exact 270 deg mount!)
        a = math.radians(deg_c)
        ca, sa = math.cos(a), math.sin(a)
        parts.append(_sculpted_bar_ribbon((0.44 * R * ca, 0.44 * R * sa), (0.94 * R * ca, 0.94 * R * sa), width=4.0, z_foot=1.6, z_peak=Z + 0.5, n_s=22, n_u=14))
        fx, fy = 0.82 * R * ca, 0.82 * R * sa
        floret = _beveled_poly(_flower_poly(5, 5.4, 10.5, cx=fx, cy=fy, phase_deg=deg_c, n_pts=45, power=0.6), z_thick=Z + 0.7, bevel=0.9, bot_bevel=0.25)
        stamen = make_domed_bead_mm(fx, fy, 3.6, 3.6, z_base=0.0, z_foot=Z + 0.2, z_peak=Z + 2.0, n_ang=18, n_rad=7)
        parts.extend([floret, stamen])
    # Bottom anchor bridge at 270 deg + interstitial jade beads
    parts.append(_sculpted_bar_ribbon((0.0, -0.44 * R), (0.0, -0.78 * R), width=5.8, z_foot=1.6, z_peak=Z + 0.6, n_s=20, n_u=16))
    for k in range(5):
        a = math.radians(90.0 + 36.0 + k * 72.0)
        parts.append(make_domed_bead_mm(0.655 * R * math.cos(a), 0.655 * R * math.sin(a), 3.6, 3.6, z_base=0.0, z_foot=Z - 0.2, z_peak=Z + 1.5, n_ang=18, n_rad=7))
    return _finish_custom_halo(parts, y_mount_attach=-0.76 * R, z_thick=Z, max_xy=188.0)


def build_c032_shun_h02_jade_cloud_comb() -> mf.Manifold:
    """Carved jade cloud-comb hairpin (curved-back Shanhaijing comb w/ 9 tapered teeth, C^2 ruyi cloud crest, plum blossom + rear hair-clip tunnel)."""
    parts: list[mf.Manifold] = []
    # Arched Shanhaijing jade comb spine crest
    spine = _sculpted_arc_ribbon(
        r_mid=62.0, deg0=54.0, deg1=126.0,
        width_fn=lambda s: 12.0 + 8.5 * math.sin(s * math.pi),
        z_foot=2.0, z_peak_fn=lambda s: 6.2 + 1.6 * math.sin(s * math.pi),
        sharpness=0.42, n_ctrl=13, n_s=56, n_u=22, cy=-48.0, name="shun_comb_spine",
    )
    parts.append(spine)
    # 9 gracefully tapered rounded comb teeth descending from the curved spine!
    for tx in np.linspace(-30.0, 30.0, 9):
        y_top = -48.0 + math.sqrt(max(1.0, 62.0 ** 2 - tx * tx))
        y_tip = -22.0 + 0.008 * (tx * tx)
        tooth = _swept_centerline_ribbon(
            [(float(tx), y_top), (float(tx), 0.5 * (y_top + y_tip)), (float(tx), y_tip)],
            [2.4, 2.0, 0.95],
            prof_baroque_keel(z_foot=1.4, z_peak_fn=4.4, sharpness=0.35), n_s=24, n_u=14, name="comb_tooth",
        )
        parts.append(tooth)
    # Twin sweeping C^2 carved ruyi cloud scrolls crowning the jade comb spine!
    cloud_r = _swept_centerline_ribbon(
        [(5.0, 19.0), (16.0, 26.0), (28.0, 23.0), (34.0, 14.0), (26.0, 10.0)],
        [3.4, 4.6, 4.0, 3.2, 2.2],
        prof_baroque_keel(z_foot=2.4, z_peak_fn=8.4, sharpness=0.48), n_s=44, n_u=18, name="shun_cloud",
    )
    parts.append(mirror_x_union(cloud_r))
    # Central 5-petal carved jade plum blossom & hanging tassel eyelet on right comb corner!
    plum = _beveled_poly(_flower_poly(5, 6.2, 12.5, cy=18.5, phase_deg=18.0, n_pts=55, power=0.58), z_thick=8.2, bevel=1.1, z_base=0.0, bot_bevel=0.3)
    stamen = make_domed_bead_mm(0.0, 18.5, 4.2, 4.2, z_base=3.0, z_foot=7.6, z_peak=10.4, n_ang=22, n_rad=8)
    eye_r = make_jump_ring_eyelet(38.0, 6.0, outer_r=4.8, hole_r=2.3, z_base=0.0, z_top=4.6, bevel=0.65, n_seg=32)
    parts.extend([plum, stamen, mirror_x_union(eye_r)])
    m = clip_flat_back(union_all(parts), z_min=0.0)
    return _apply_hairclip_tunnel(m, cx=0.0, cy=14.0, bar_w=5.6, tun_w=8.8, tun_h=2.05, pocket_len=3.4)


def build_c032_shun_h03_braided_frog_knot_medallion() -> mf.Manifold:
    """Imperial Shanhaijing braided frog-knot waist medallion (woven Pan-Chang endless knot in octagonal ruyi bezel + twin tassel eyelets + brooch/magnet)."""
    parts: list[mf.Manifold] = []
    # Ornate octagonal jade ruyi frame medallion
    oct_o = _regular_poly(8, 31.0, phase_deg=22.5)
    oct_base = _beveled_poly(oct_o, z_thick=5.8, bevel=1.3, bot_bevel=0.35, name="shun_oct")
    oct_bay = _beveled_poly(_offset_polygon_inward(oct_o, 5.8), z_thick=2.2, bevel=0.45, z_base=4.2, bot_bevel=0.0)
    parts.append(oct_base - oct_bay)
    # Intricate woven Chinese Pan-Chang endless knot relief (interlocking 45-deg braided ribbons + corner frog loops!)
    for off in (-9.5, 0.0, 9.5):
        parts.append(_sculpted_bar_ribbon((-15.0, off), (15.0, off), width=3.8, z_foot=3.6, z_peak=7.4, sharpness=0.42, n_s=26, n_u=16).rotate([0.0, 0.0, 45.0]))
        parts.append(_sculpted_bar_ribbon((-15.0, off), (15.0, off), width=3.8, z_foot=3.6, z_peak=7.0, sharpness=0.42, n_s=26, n_u=16).rotate([0.0, 0.0, -45.0]))
    # 4 scalloped corner ruyi braided frog-knot loops framing the octagon!
    for deg in (0.0, 90.0, 180.0, 270.0):
        a = math.radians(deg)
        ca, sa = math.cos(a), math.sin(a)
        lp = build_halo_ring_element(4.2, 8.2, 5.4, 0.8, n_seg=36).translate([29.5 * ca, 29.5 * sa, 0.0])
        parts.append(lp)
    # Central raised jade plum-blossom cabochon & 8 perimeter ruyi beads
    parts.append(make_domed_bead_mm(0.0, 0.0, 6.2, 6.2, z_base=3.0, z_foot=6.4, z_peak=9.6, n_ang=26, n_rad=9))
    for k in range(8):
        a = math.radians(22.5 + k * 45.0)
        parts.append(make_domed_bead_mm(27.0 * math.cos(a), 27.0 * math.sin(a), 2.4, 2.4, z_base=3.0, z_foot=5.2, z_peak=7.2, n_ang=16, n_rad=6))
    # Twin lower tassel hanger eyelets for silk waist tassels
    parts.append(mirror_x_union(make_jump_ring_eyelet(14.0, -33.0, outer_r=5.2, hole_r=2.5, z_base=0.0, z_top=4.8, bevel=0.7, n_seg=32)))
    m = clip_flat_back(union_all(parts), z_min=0.0)
    return _apply_brooch_and_magnet(m, pin_len=30.0, mag_dia=8.2)


def build_c032_shun_p02_plum_blossom_hair_stud() -> mf.Manifold:
    """Carved jade 5-petal plum-blossom hair stud (x4, flush rear hair-clip/stitch tunnel)."""
    return _make_char_button(22.5, z_thick=5.6, shape="scallop", motif="plum", n_rim_beads=5)


def build_c032_shun_p03_ruyi_frog_toggle() -> mf.Manifold:
    """Traditional Shanhaijing braided frog-clasp barrel toggle button (x4, flush rear stitch tunnel)."""
    bar = _sculpted_bar_ribbon((-15.0, 0.0), (15.0, 0.0), width=7.4, z_foot=1.8, z_peak=6.2, sharpness=0.35, n_s=32, n_u=18)
    loops = mirror_x_union(build_halo_ring_element(3.6, 7.0, 5.2, 0.75, n_seg=32).translate([14.0, 0.0, 0.0]))
    knot = make_domed_bead_mm(0.0, 0.0, 5.6, 5.6, z_base=0.0, z_foot=4.8, z_peak=7.8, n_ang=22, n_rad=8)
    m = clip_flat_back(union_all([bar, loops, knot]), z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=3.0, bar_thick=1.15, tunnel_w=2.2, tunnel_h=1.25, pocket_len=1.8, axis="x")
    return _ground_manifold(m, center_xy=True)


def build_c032_shun_p04_jade_cloud_tassel_drop() -> mf.Manifold:
    """Carved Shanhaijing jade ruyi cloud hanging tassel pendant (x2, top & bottom eyelets + rear magnet)."""
    pts = _ensure_ccw(np.array([
        [0.0, 16.0], [-11.5, 9.0], [-13.0, -3.0], [-7.5, -14.0], [0.0, -17.0], [7.5, -14.0], [13.0, -3.0], [11.5, 9.0],
    ]))
    body = _beveled_poly(pts, z_thick=5.4, bevel=1.15, bot_bevel=0.3)
    floret = _beveled_poly(_flower_poly(5, 4.0, 8.0, n_pts=45, power=0.6), z_thick=2.0, bevel=0.45, z_base=4.8, bot_bevel=0.0)
    eye_t = make_jump_ring_eyelet(0.0, 19.5, outer_r=4.8, hole_r=2.3, z_base=0.0, z_top=4.6, bevel=0.65, n_seg=32)
    eye_b = make_jump_ring_eyelet(0.0, -20.5, outer_r=4.6, hole_r=2.2, z_base=0.0, z_top=4.6, bevel=0.65, n_seg=32)
    m = clip_flat_back(union_all([body, floret, eye_t, eye_b]), z_min=0.0)
    return _ground_manifold(apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=6.2, depth=1.9), center_xy=True)


# ===========================================================================
# 17B. 16 Bespoke H04 Flagship Crest Heroes + Character-Unique P05 Medallions
# ===========================================================================
def _make_char_medallion_p05(
    w_mm: float, h_mm: float, shape: str, motif: str, n_beads: int = 8, z_thick: float = 5.8
) -> mf.Manifold:
    """Substantial character-unique 58-68 mm academy/club medallion (flush brooch bay + Ø8.2mm magnet)."""
    hw, hh = 0.5 * w_mm, 0.5 * h_mm
    if shape == "shield":
        outer = _shield_poly(hw, hh, top_crown=0.12)
    elif shape == "oct":
        outer = _regular_poly(8, hw, hh, phase_deg=22.5)
    elif shape == "hex":
        outer = _regular_poly(6, hw, hh, phase_deg=30.0)
    elif shape == "scallop12":
        outer = _flower_poly(12, 0.88 * hw, hw, n_pts=72, power=0.45)
    elif shape == "scallop8":
        outer = _flower_poly(8, 0.86 * hw, hw, n_pts=64, power=0.50)
    elif shape == "diamond":
        outer = _regular_poly(4, hw, hh, phase_deg=0.0)
    elif shape == "chip12":
        outer = _regular_poly(12, hw, hh, phase_deg=15.0)
    else:
        outer = _regular_poly(44, hw, hh)

    body = _beveled_poly(outer, z_thick=z_thick, bevel=1.35, bot_bevel=0.35, name="p05_base")
    bay = _beveled_poly(_offset_polygon_inward(outer, 5.8), z_thick=2.2, bevel=0.45, z_base=z_thick - 1.5, bot_bevel=0.0)
    parts: list[mf.Manifold] = [body - bay]
    r_em = 0.54 * min(hw, hh)

    if motif == "iron_cross":
        for deg in (0.0, 90.0, 180.0, 270.0):
            arm = np.array([[0.0, -3.2], [r_em, -6.5], [r_em + 2.2, 0.0], [r_em, 6.5], [0.0, 3.2]])
            parts.append(_beveled_poly(arm, z_thick=2.4, bevel=0.5, z_base=z_thick - 1.6, bot_bevel=0.0).rotate([0.0, 0.0, deg]))
        parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 4.6, 4.6, z_base=z_thick - 1.0, z_girdle=z_thick + 0.6, z_apex=z_thick + 2.4))
    elif motif == "slash_vents":
        for off in (-9.0, 0.0, 9.0):
            parts.append(_sculpted_bar_ribbon((-r_em, off - 4.0), (r_em, off + 4.0), width=4.6, z_foot=z_thick - 1.6, z_peak=z_thick + 1.4, n_s=24, n_u=14))
        parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 6.0, 7.2, z_base=z_thick - 1.0, z_girdle=z_thick + 0.8, z_apex=z_thick + 2.6))
    elif motif == "torii":
        parts.append(_sculpted_bar_ribbon((-r_em, 9.5), (r_em, 9.5), width=4.6, z_foot=z_thick - 1.6, z_peak=z_thick + 1.6, n_s=22, n_u=14))
        parts.append(_sculpted_bar_ribbon((-0.82 * r_em, 3.5), (0.82 * r_em, 3.5), width=3.4, z_foot=z_thick - 1.6, z_peak=z_thick + 1.2, n_s=20, n_u=14))
        for sx in (-0.54 * r_em, 0.54 * r_em):
            parts.append(_sculpted_bar_ribbon((sx, -r_em), (sx, 9.5), width=3.8, z_foot=z_thick - 1.6, z_peak=z_thick + 1.3, n_s=20, n_u=14))
    elif motif == "bauhaus":
        tri = _regular_poly(3, r_em, phase_deg=90.0)
        parts.append(_beveled_frame_from_poly(tri, ring_w=3.6, z_thick=2.4, bevel=0.5, z_base=z_thick - 1.6))
        parts.append(make_beveled_diamond_bezel_mm(0.0, -1.5, 7.5, 7.5, 5.2, 5.2, 2.8, 2.8, z_base=z_thick - 1.6, z_skirt=z_thick - 0.2, z_ridge=z_thick + 1.5, z_groove=z_thick - 0.2))
    elif motif == "casino_dia":
        parts.append(make_beveled_diamond_bezel_mm(0.0, 0.0, r_em, r_em * 1.15, 0.72 * r_em, 0.84 * r_em, 0.42 * r_em, 0.50 * r_em, z_base=z_thick - 1.6, z_skirt=z_thick - 0.2, z_ridge=z_thick + 1.8, z_groove=z_thick - 0.2))
        parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 0.40 * r_em, 0.48 * r_em, z_base=z_thick - 1.0, z_girdle=z_thick + 0.6, z_apex=z_thick + 2.6))
    elif motif == "tudor_rose":
        parts.append(_beveled_poly(_flower_poly(5, 0.48 * r_em, r_em * 1.05, n_pts=55, power=0.6), z_thick=2.6, bevel=0.55, z_base=z_thick - 1.6, bot_bevel=0.0))
        parts.append(make_domed_bead_mm(0.0, 0.0, 5.5, 5.5, z_base=z_thick - 1.0, z_foot=z_thick + 0.8, z_peak=z_thick + 2.8, n_ang=22, n_rad=8))
    elif motif == "tear_sun":
        parts.append(make_radial_star_mm(0.0, 0.0, 8, r_em * 1.08, 0.74 * r_em, 0.36 * r_em, z_base=z_thick - 1.6, z_skirt=z_thick - 0.2, z_valley=z_thick + 0.6, z_apex=z_thick + 2.4))
    elif motif == "cathedral_cross":
        parts.append(_sculpted_bar_ribbon((0.0, -r_em * 1.1), (0.0, r_em * 1.1), width=4.8, z_foot=z_thick - 1.6, z_peak=z_thick + 1.8, n_s=24, n_u=14))
        parts.append(_sculpted_bar_ribbon((-r_em * 0.85, 3.5), (r_em * 0.85, 3.5), width=4.4, z_foot=z_thick - 1.6, z_peak=z_thick + 1.7, n_s=20, n_u=14))
    elif motif == "barbed_star":
        parts.append(make_orthogonal_4pt_star_mm(0.0, 0.0, r_em * 1.1, r_em * 1.15, r_em * 1.15, 4.4, 4.4, z_base=z_thick - 1.6, z_skirt=z_thick - 0.2, z_valley=z_thick + 0.8, z_apex=z_thick + 2.6))
    elif motif == "cat_paw":
        parts.append(make_domed_bead_mm(0.0, -4.5, 8.2, 6.4, z_base=z_thick - 1.6, z_foot=z_thick + 0.4, z_peak=z_thick + 2.8, n_ang=24, n_rad=8))
        for deg in (50.0, 78.0, 102.0, 130.0):
            a = math.radians(deg)
            parts.append(make_domed_bead_mm(13.5 * math.cos(a), 12.2 * math.sin(a) - 1.5, 3.6, 4.0, z_base=z_thick - 1.6, z_foot=z_thick + 0.3, z_peak=z_thick + 2.4, n_ang=18, n_rad=6))
    elif motif == "punk_studs":
        parts.append(make_orthogonal_4pt_star_mm(0.0, 0.0, r_em, r_em, r_em, 5.2, 5.2, z_base=z_thick - 1.6, z_skirt=z_thick - 0.1, z_valley=z_thick + 0.9, z_apex=z_thick + 2.8, rot_deg=45.0))
    elif motif == "spade_crest":
        parts.append(_beveled_poly(_heart_poly(0.82 * r_em, 0.80 * r_em), z_thick=2.4, bevel=0.55, z_base=z_thick - 1.6, bot_bevel=0.0).rotate([0.0, 0.0, 180.0]).translate([0.0, 2.0, 0.0]))
        parts.append(make_faceted_diamond_gem_mm(0.0, 1.5, 4.4, 5.4, z_base=z_thick - 1.0, z_girdle=z_thick + 0.8, z_apex=z_thick + 2.6))
    elif motif == "thorn5":
        parts.append(make_radial_star_mm(0.0, 0.0, 5, r_em * 1.1, r_em * 1.1, 0.40 * r_em, z_base=z_thick - 1.6, z_skirt=z_thick - 0.2, z_valley=z_thick + 0.8, z_apex=z_thick + 2.6))
    elif motif == "abydos_chev":
        for dy in (-6.0, 4.0):
            rib = _swept_centerline_ribbon([(-r_em, dy - 5.0), (0.0, dy + 6.0), (r_em, dy - 5.0)], [2.8, 3.4, 2.8],
                                           prof_baroque_keel(z_foot=z_thick - 1.6, z_peak_fn=z_thick + 1.8, sharpness=0.62), n_s=28, n_u=14)
            parts.append(rib)
    elif motif == "sun6":
        parts.append(make_radial_star_mm(0.0, 0.0, 6, r_em * 1.12, 0.78 * r_em, 0.38 * r_em, z_base=z_thick - 1.6, z_skirt=z_thick - 0.2, z_valley=z_thick + 0.8, z_apex=z_thick + 2.6))
    else:  # plum5
        for k in range(5):
            a = math.radians(90.0 + k * 72.0)
            parts.append(make_domed_bead_mm(0.54 * r_em * math.cos(a), 0.54 * r_em * math.sin(a), 5.2, 5.2, z_base=z_thick - 1.6, z_foot=z_thick + 0.4, z_peak=z_thick + 2.4, n_ang=18, n_rad=7))
        parts.append(make_domed_bead_mm(0.0, 0.0, 4.2, 4.2, z_base=z_thick - 1.0, z_foot=z_thick + 0.8, z_peak=z_thick + 2.8, n_ang=18, n_rad=7))

    if n_beads > 0:
        r_b = (0.60 if shape == "diamond" else (0.72 if shape == "shield" else 0.80)) * min(hw, hh)
        phase_b = 90.0 - (180.0 / float(n_beads))
        for k in range(n_beads):
            a = math.radians(phase_b + k * (360.0 / float(n_beads)))
            parts.append(make_domed_bead_mm(r_b * math.cos(a), r_b * math.sin(a), 2.1, 2.1, z_base=z_thick - 1.6, z_foot=z_thick - 0.2, z_peak=z_thick + 1.2, n_ang=14, n_rad=5))

    m = clip_flat_back(union_all(parts), z_min=0.0)
    return _apply_brooch_and_magnet(m, pin_len=30.0, mag_dia=8.2)


def build_c017_iori_h04_curved_leg_guard_crest() -> mf.Manifold:
    """Prefect Team curved tactical boot-top leg-guard crest (ergonomic shin wrap, triple-wing chevron, sight reticle, 2 bridges)."""
    W, H, Z = 86.0, 72.0, 5.0
    hw, hh = 0.5 * W, 0.5 * H
    outer = _subdivide_polygon(_shield_poly(hw, hh, top_crown=0.14, waist_y=-0.12, waist_w=0.90), max_edge=2.4)
    base = _beveled_poly(outer, z_thick=Z, bevel=1.35, bot_bevel=0.35, name="iori_leg_base")
    parts: list[mf.Manifold] = [base]
    for dy, sp in [(16.0, 34.0), (2.0, 30.0), (-12.0, 24.0)]:
        rib = _swept_centerline_ribbon(
            [(-sp, dy + 6.0), (0.0, dy - 7.0), (sp, dy + 6.0)], [2.4, 3.8, 2.4],
            prof_baroque_keel(z_foot=Z - 0.6, z_peak_fn=Z + 2.4, sharpness=0.68), n_s=36, n_u=16,
        )
        parts.append(rib)
    parts.append(build_halo_ring_element(11.0, 15.0, Z + 2.2, 0.65, n_seg=48).translate([0.0, 10.0, 0.0]))
    parts.append(make_orthogonal_4pt_star_mm(0.0, 10.0, 16.0, 16.0, 16.0, 3.4, 3.4, z_base=Z - 0.5, z_skirt=Z + 1.4, z_valley=Z + 2.2, z_apex=Z + 3.8))
    flat = clip_flat_back_mm(union_all(parts))
    br_l = _make_clean_underside_bridge(-24.0, 2.0, tun_w=20.0, tun_h=3.0, length=10.0, axis="x", base_embed=1.6)
    br_r = _make_clean_underside_bridge(24.0, 2.0, tun_w=20.0, tun_h=3.0, length=10.0, axis="x", base_embed=1.6)
    return apply_mw99_dome_wrap(union_all([flat, br_l, br_r]), r_horiz=64.0, r_vert=240.0, bridges=None, max_edge_mm=2.2)


def build_c018_neru_h04_sukajan_tiger_plaque() -> mf.Manifold:
    """C&C Sukajan pierced jagged tiger-claw & split-diamond jacket crest (~108x68 mm, pierced openwork claw wings + 3 C^2 tiger-claw slashes + 'C&C' hub)."""
    # Slender central faceted diamond hub (solid core cleanly housing 30mm brooch pin bay + Ø8.2mm magnet pocket)
    hub_pts = _ensure_ccw(np.array([
        [0.0, 32.0], [-24.0, 12.0], [-28.0, 0.0], [-24.0, -12.0],
        [0.0, -32.0], [24.0, -12.0], [28.0, 0.0], [24.0, 12.0],
    ], dtype=np.float64))
    hub = _beveled_poly(hub_pts, z_thick=5.8, bevel=1.35, bot_bevel=0.35, name="neru_hub")
    bay = _beveled_poly(_offset_polygon_inward(hub_pts, 5.2), z_thick=2.0, bevel=0.45, z_base=4.3, bot_bevel=0.0)
    parts: list[mf.Manifold] = [hub - bay]
    # Sweeping pierced-openwork twin tiger-claw lightning wing frames arching off Left & Right (open air gaps between claws -> IoU < 0.50!)
    claw_top_r = _swept_centerline_ribbon(
        [(16.0, 14.0), (34.0, 29.0), (54.0, 22.0), (42.0, 8.0), (24.0, 4.0)],
        [3.6, 4.6, 1.4, 3.8, 3.4],
        prof_baroque_keel(z_foot=1.8, z_peak_fn=7.8, sharpness=0.72), n_s=48, n_u=20, name="neru_ctop",
    )
    claw_bot_r = _swept_centerline_ribbon(
        [(16.0, -14.0), (34.0, -29.0), (54.0, -22.0), (42.0, -8.0), (24.0, -4.0)],
        [3.6, 4.6, 1.4, 3.8, 3.4],
        prof_baroque_keel(z_foot=1.8, z_peak_fn=7.8, sharpness=0.72), n_s=48, n_u=20, name="neru_cbot",
    )
    fang_mid_r = _swept_centerline_ribbon(
        [(23.0, 0.0), (40.0, 3.0), (53.0, 0.0)],
        [3.2, 3.8, 1.0],
        prof_baroque_keel(z_foot=1.8, z_peak_fn=7.2, sharpness=0.75), n_s=28, n_u=16, name="neru_fmid",
    )
    parts.append(mirror_x_union(claw_top_r + claw_bot_r + fang_mid_r))
    # 3 dramatic sweeping C^2 diagonal tiger-claw slash ribbons ripping across the central diamond hub!
    for ox, oy, sc in [(-7.5, 4.5, 0.88), (0.0, 0.0, 1.02), (7.5, -4.5, 0.88)]:
        slash = _swept_centerline_ribbon(
            [(ox - 14.0 * sc, oy + 14.0 * sc), (ox - 3.0 * sc, oy + 3.0 * sc),
             (ox + 4.0 * sc, oy - 4.0 * sc), (ox + 14.0 * sc, oy - 14.0 * sc)],
            [0.9, 2.8, 3.0, 0.9],
            prof_baroque_keel(z_foot=3.6, z_peak_fn=8.8, sharpness=0.76), n_s=36, n_u=18, name="neru_slash",
        )
        parts.append(slash)
    # Crisp raised 'C&C' emblem plaque bar crowning top + faceted crimson diamond jewel below!
    parts.append(_chamfered_box(25.0, 10.5, 2.8, bevel=0.6, cx=0.0, cy=12.5, z0=4.2))
    parts.append(_make_raised_text_solid("C&C", font_size=8.6, extrude_h=1.8, z_base=6.6, cx=0.0, cy=12.5))
    parts.append(make_beveled_diamond_bezel_mm(0.0, -10.5, 8.8, 10.5, 6.2, 7.6, 3.4, 4.2, z_base=3.0, z_skirt=4.8, z_ridge=8.2, z_groove=5.4))
    parts.append(make_faceted_diamond_gem_mm(0.0, -10.5, 3.2, 4.0, z_base=4.5, z_girdle=6.6, z_apex=9.8))
    return _apply_brooch_and_magnet(clip_flat_back(union_all(parts), z_min=0.0), pin_len=30.0, mag_dia=8.2)


def build_c019_izuna_h04_ninjutsu_scroll_plaque() -> mf.Manifold:
    """Ninjutsu scroll-case waist plaque (86x68 mm, ribbed ninja scroll roller + C^2 lotus ribbons + shuriken seal + belt slots/magnet)."""
    W, H, Z = 86.0, 62.0, 6.4
    hw, hh = 0.5 * W, 0.5 * H
    outer = _ensure_ccw(np.array([
        [-hw + 6.0, -hh], [hw - 6.0, -hh], [hw, -hh + 8.0], [hw, hh - 8.0],
        [hw - 6.0, hh], [-hw + 6.0, hh], [-hw, hh - 8.0], [-hw, -hh + 8.0],
    ]))
    base = _beveled_poly(outer, z_thick=Z, bevel=1.35, bot_bevel=0.4)
    s_l = _beveled_slot_cutter(5.6, 26.0, 0.0, Z, flare=0.85, cx=-hw + 9.5, cy=0.0)
    s_r = _beveled_slot_cutter(5.6, 26.0, 0.0, Z, flare=0.85, cx=hw - 9.5, cy=0.0)
    parts: list[mf.Manifold] = [base - (s_l + s_r)]
    # Sculpted ninja scroll cylinder horizontal across waist plaque with turned roller end-caps!
    scr_prof = np.array([
        [0.0, -28.0], [7.2, -28.0], [8.2, -26.0], [8.2, -22.5], [6.6, -21.5],
        [6.6, 21.5], [8.2, 22.5], [8.2, 26.0], [7.2, 28.0], [0.0, 28.0],
    ], dtype=np.float64)
    scroll = mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(scr_prof)]), circular_segments=36).rotate([0.0, 90.0, 0.0]).translate([0.0, 0.0, Z - 2.0])
    # Twin C^2 lotus ribbon ties wrapping the scroll + central shuriken seal!
    tie_r = _swept_centerline_ribbon([(12.0, -24.0), (16.0, 0.0), (12.0, 24.0)], [3.2, 4.4, 3.2],
                                     prof_baroque_keel(z_foot=Z - 1.0, z_peak_fn=Z + 5.6, sharpness=0.5), n_s=32, n_u=18)
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 15.0, 15.0, 15.0, 5.2, 5.2, z_base=Z, z_skirt=Z + 4.4, z_valley=Z + 5.2, z_apex=Z + 7.2, rot_deg=45.0)
    parts.extend([scroll, mirror_x_union(tie_r), star])
    m = clip_flat_back(union_all(parts), z_min=0.0)
    return _ground_manifold(apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=8.2, depth=2.0), center_xy=True)


def build_c020_noa_h04_astrolabe_folio_crest() -> mf.Manifold:
    """Seminar astrolabe executive folio crest (84x96 mm, nested astrolabe rings + C^2 compass wings + brooch/magnet)."""
    outer = _regular_poly(8, 42.0, 48.0, phase_deg=22.5)
    base = _beveled_poly(outer, z_thick=5.8, bevel=1.35, bot_bevel=0.35)
    bay = _beveled_poly(_offset_polygon_inward(outer, 6.0), z_thick=2.2, bevel=0.45, z_base=4.2, bot_bevel=0.0)
    parts: list[mf.Manifold] = [base - bay]
    parts.append(build_halo_ring_element(22.0, 27.0, 7.6, 0.75, n_seg=72))
    parts.append(build_halo_ring_element(12.0, 16.0, 7.8, 0.7, n_seg=56))
    # Sweeping C^2 Seminar wing-arcs embracing the astrolabe
    arc_r = _swept_centerline_ribbon([(6.0, -34.0), (26.0, -24.0), (32.0, 0.0), (26.0, 24.0), (6.0, 34.0)],
                                     [2.6, 3.8, 4.2, 3.8, 2.6], prof_baroque_keel(z_foot=3.8, z_peak_fn=8.2, sharpness=0.58), n_s=48, n_u=18)
    parts.append(mirror_x_union(arc_r))
    parts.append(make_orthogonal_4pt_star_mm(0.0, 0.0, 29.0, 34.0, 34.0, 4.4, 4.4, z_base=3.0, z_skirt=5.6, z_valley=6.8, z_apex=9.2))
    parts.append(make_domed_bead_mm(0.0, 0.0, 4.8, 4.8, z_base=4.0, z_foot=7.4, z_peak=9.8, n_ang=22, n_rad=8))
    return _apply_brooch_and_magnet(clip_flat_back(union_all(parts), z_min=0.0), pin_len=32.0, mag_dia=8.2)


def build_c021_koyuki_h04_vault_keypad_plaque() -> mf.Manifold:
    """Koyuki vault-breaker keypad & suit plaque (82x92 mm, 9 sculpted bevel keypad keys + 4 suit corner gems + C^2 glitch frame + brooch/magnet)."""
    W, H, Z = 80.0, 92.0, 5.8
    hw, hh = 0.5 * W, 0.5 * H
    outer = _ensure_ccw(np.array([
        [-hw + 6.0, -hh], [hw - 6.0, -hh], [hw, -hh + 6.0], [hw, hh - 6.0],
        [hw - 6.0, hh], [-hw + 6.0, hh], [-hw, hh - 6.0], [-hw, -hh + 6.0],
    ]))
    base = _beveled_poly(outer, z_thick=Z, bevel=1.35, bot_bevel=0.35)
    bay = _chamfered_box(W - 14.0, H - 18.0, 2.2, bevel=0.5, cx=0.0, cy=-1.0, z0=Z - 1.6)
    parts: list[mf.Manifold] = [base - bay]
    # Top vault display screen bar + 3x3 sculpted beveled security keypad buttons!
    parts.append(_chamfered_box(50.0, 12.0, 2.6, bevel=0.55, cx=0.0, cy=27.0, z0=Z - 1.6))
    for rx in (-17.5, 0.0, 17.5):
        for ry in (10.0, -5.5, -21.0):
            parts.append(_chamfered_box(13.5, 11.5, 3.0, bevel=0.65, cx=rx, cy=ry, z0=Z - 1.6))
            parts.append(make_domed_bead_mm(rx, ry, 2.4, 2.4, z_base=Z - 0.5, z_foot=Z + 1.0, z_peak=Z + 2.4, n_ang=16, n_rad=6))
    # Flanking C^2 glitch lightning borders + 4 faceted casino-diamond corner studs
    zig_r = _swept_centerline_ribbon([(hw - 5.0, -34.0), (hw - 2.0, -12.0), (hw - 6.5, 8.0), (hw - 2.0, 32.0)],
                                     [2.2, 2.8, 2.8, 2.2], prof_baroque_keel(z_foot=Z - 1.2, z_peak_fn=Z + 1.8, sharpness=0.65), n_s=36, n_u=16)
    parts.append(mirror_x_union(zig_r))
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            parts.append(make_faceted_diamond_gem_mm(sx * (hw - 8.5), sy * (hh - 8.5), 4.0, 4.8, z_base=Z - 1.2, z_girdle=Z + 0.4, z_apex=Z + 2.2))
    return _apply_brooch_and_magnet(clip_flat_back(union_all(parts), z_min=0.0), pin_len=32.0, mag_dia=8.2)


def build_c022_nagisa_h04_trinity_crest_escutcheon() -> mf.Manifold:
    """Trinity Tea-Party gilded crest escutcheon (84x96 mm, baroque coat-of-arms shield + C^2 laurel vines + faceted cross gem + brooch/magnet)."""
    outer = _shield_poly(42.0, 48.0, top_crown=0.14)
    base = _beveled_poly(outer, z_thick=5.8, bevel=1.35, bot_bevel=0.35)
    bay = _beveled_poly(_offset_polygon_inward(outer, 6.4), z_thick=2.2, bevel=0.45, z_base=4.2, bot_bevel=0.0)
    parts: list[mf.Manifold] = [base - bay]
    # Lush draped C^2 baroque filigree vines embracing the escutcheon
    vine_r = _swept_centerline_ribbon(
        [(4.0, -36.0), (22.0, -24.0), (32.0, -2.0), (28.0, 24.0), (12.0, 34.0)],
        [2.6, 4.2, 4.6, 4.0, 2.4], prof_baroque_keel(z_foot=3.6, z_peak_fn=8.2, sharpness=0.58), n_s=52, n_u=20,
    )
    parts.append(mirror_x_union(vine_r))
    # Central raised Trinity floral cross & royal teardrop bezel
    parts.append(make_orthogonal_4pt_star_mm(0.0, 2.0, 24.0, 30.0, 32.0, 5.4, 5.4, z_base=3.0, z_skirt=5.4, z_valley=6.6, z_apex=9.0))
    parts.append(make_beveled_diamond_bezel_mm(0.0, 2.0, 10.5, 13.5, 7.4, 9.6, 4.2, 5.6, z_base=3.5, z_skirt=5.6, z_ridge=8.8, z_groove=6.0))
    parts.append(make_faceted_diamond_gem_mm(0.0, 2.0, 4.0, 5.4, z_base=5.0, z_girdle=7.2, z_apex=10.2))
    return _apply_brooch_and_magnet(clip_flat_back(union_all(parts), z_min=0.0), pin_len=32.0, mag_dia=8.2)


def build_c023_seia_h04_hourglass_reliquary_crest() -> mf.Manifold:
    """Prophetic hourglass & feather reliquary crest (80x94 mm, baroque celestial hourglass framed by C^2 feather wings + brooch/magnet)."""
    outer = _regular_poly(48, 38.0, 46.0)
    base = _beveled_poly(outer, z_thick=5.6, bevel=1.3, bot_bevel=0.35)
    bay = _beveled_poly(_regular_poly(48, 31.5, 39.5), z_thick=2.2, bevel=0.45, z_base=4.0, bot_bevel=0.0)
    parts: list[mf.Manifold] = [base - bay]
    # Sculpted central prophetic hourglass silhouette (twin opposing bevel cones + top/bottom caps + flanking pillars!)
    hg_top = _beveled_poly(np.array([[-15.0, 24.0], [15.0, 24.0], [3.5, 0.0], [-3.5, 0.0]]), z_thick=3.4, bevel=0.85, z_base=3.8, bot_bevel=0.0, center_peak_add=0.6)
    hg_bot = _beveled_poly(np.array([[-3.5, 0.0], [3.5, 0.0], [15.0, -24.0], [-15.0, -24.0]]), z_thick=3.4, bevel=0.85, z_base=3.8, bot_bevel=0.0, center_peak_add=0.6)
    cap_t = _sculpted_bar_ribbon((-18.0, 25.0), (18.0, 25.0), width=5.0, z_foot=3.8, z_peak=8.0, n_s=24, n_u=16)
    cap_b = _sculpted_bar_ribbon((-18.0, -25.0), (18.0, -25.0), width=5.0, z_foot=3.8, z_peak=8.0, n_s=24, n_u=16)
    # Sweeping C^2 celestial feather wings flanking the hourglass
    fth_r = _swept_centerline_ribbon([(15.0, -24.0), (28.0, -10.0), (30.0, 12.0), (16.0, 28.0)], [2.4, 4.2, 4.0, 1.4],
                                     prof_baroque_keel(z_foot=3.8, z_peak_fn=8.2, sharpness=0.62), n_s=44, n_u=18)
    parts.extend([hg_top, hg_bot, cap_t, cap_b, mirror_x_union(fth_r)])
    parts.append(make_domed_bead_mm(0.0, 0.0, 4.2, 4.2, z_base=4.0, z_foot=6.8, z_peak=9.4, n_ang=22, n_rad=8))
    return _apply_brooch_and_magnet(clip_flat_back(union_all(parts), z_min=0.0), pin_len=32.0, mag_dia=8.2)


def build_c024_hasumi_h04_cathedral_lancet_shield() -> mf.Manifold:
    """Justice cathedral lancet sash shield (84x98 mm, gothic pointed arch w/ recessed lancet tracery + ruby cross + brooch/magnet)."""
    outer = _ensure_ccw(np.array([
        [0.0, 49.0], [-24.0, 34.0], [-41.0, 12.0], [-39.0, -22.0], [-22.0, -40.0],
        [0.0, -49.0], [22.0, -40.0], [39.0, -22.0], [41.0, 12.0], [24.0, 34.0],
    ]))
    base = _beveled_poly(outer, z_thick=5.8, bevel=1.35, bot_bevel=0.35)
    bay = _beveled_poly(_offset_polygon_inward(outer, 6.4), z_thick=2.2, bevel=0.45, z_base=4.2, bot_bevel=0.0)
    parts: list[mf.Manifold] = [base - bay]
    # Sweeping C^2 gothic cathedral lancet arch ribs framing the interior
    arch_r = _swept_centerline_ribbon([(0.0, 37.0), (20.0, 22.0), (28.0, -4.0), (20.0, -28.0), (0.0, -37.0)],
                                      [2.6, 3.8, 4.0, 3.6, 2.6], prof_baroque_keel(z_foot=3.6, z_peak_fn=8.0, sharpness=0.7), n_s=48, n_u=18)
    parts.append(mirror_x_union(arch_r))
    # Towering gothic crimson sword-cross in center + cathedral rose quatrefoil
    parts.append(_sculpted_bar_ribbon((0.0, -34.0), (0.0, 35.0), width=5.6, z_foot=3.8, z_peak=8.6, sharpness=0.72, n_s=36, n_u=18))
    parts.append(_sculpted_bar_ribbon((-24.0, 8.0), (24.0, 8.0), width=5.2, z_foot=3.8, z_peak=8.4, sharpness=0.72, n_s=28, n_u=18))
    parts.append(make_beveled_diamond_bezel_mm(0.0, 8.0, 10.0, 12.5, 7.0, 9.0, 4.0, 5.2, z_base=4.0, z_skirt=6.0, z_ridge=9.2, z_groove=6.4))
    parts.append(make_faceted_diamond_gem_mm(0.0, 8.0, 3.8, 5.0, z_base=5.2, z_girdle=7.6, z_apex=10.6))
    return _apply_brooch_and_magnet(clip_flat_back(union_all(parts), z_min=0.0), pin_len=32.0, mag_dia=8.2)


def build_c025_tsurugi_h04_berserker_harness_plaque() -> mf.Manifold:
    """Justice berserker barbed-cross harness plaque (86x90 mm, jagged splintered armor chest plate + barbed cross + dual 28mm slots)."""
    W, H, Z = 86.0, 84.0, 7.2
    hw, hh = 0.5 * W, 0.5 * H
    outer = _ensure_ccw(np.array([
        [0.0, hh + 4.0], [-24.0, hh - 4.0], [-hw, hh - 10.0], [-hw + 4.0, 0.0], [-hw, -hh + 14.0],
        [-22.0, -hh + 2.0], [0.0, -hh - 6.0], [22.0, -hh + 2.0], [hw, -hh + 14.0], [hw - 4.0, 0.0],
        [hw, hh - 10.0], [24.0, hh - 4.0],
    ]))
    base = _beveled_poly(outer, z_thick=Z, bevel=1.4, bot_bevel=0.4)
    s_l = _beveled_slot_cutter(5.8, 29.0, 0.0, Z, flare=0.85, cx=-hw + 9.5, cy=0.0)
    s_r = _beveled_slot_cutter(5.8, 29.0, 0.0, Z, flare=0.85, cx=hw - 9.5, cy=0.0)
    parts: list[mf.Manifold] = [base - (s_l + s_r)]
    # Aggressive twin C^2 barbed gothic ribs + towering barbed cross relief + 4 tactical bolts
    barb_r = _swept_centerline_ribbon([(8.0, 32.0), (24.0, 20.0), (26.0, -4.0), (16.0, -30.0)],
                                      [2.6, 4.4, 4.2, 2.2], prof_baroque_keel(z_foot=Z - 1.2, z_peak_fn=Z + 2.6, sharpness=0.76), n_s=44, n_u=18)
    parts.append(mirror_x_union(barb_r))
    parts.append(make_orthogonal_4pt_star_mm(0.0, 0.0, 24.0, 32.0, 34.0, 6.0, 6.0, z_base=Z - 1.5, z_skirt=Z + 0.5, z_valley=Z + 1.8, z_apex=Z + 4.4))
    for sx in (-1.0, 1.0):
        for sy in (-26.0, 26.0):
            parts.append(_hex_bolt_boss(sx * 24.0, sy, 2.5, Z - 1.5, Z + 1.2))
    m = clip_flat_back(union_all(parts), z_min=0.0)
    return _ground_manifold(apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=8.2, depth=2.0), center_xy=True)


def build_c026_kazusa_h04_sweets_parfait_plaque() -> mf.Manifold:
    """After-School Sweets parfait-crest satchel plaque (82x92 mm, scalloped doily shield + C^2 swirled cream ribbon + cat-paw + brooch/magnet)."""
    outer = _flower_poly(12, 37.5, 43.0, n_pts=84, power=0.45)
    base = _beveled_poly(outer, z_thick=5.8, bevel=1.35, bot_bevel=0.35)
    bay = _beveled_poly(_regular_poly(48, 32.5), z_thick=2.2, bevel=0.45, z_base=4.2, bot_bevel=0.0)
    parts: list[mf.Manifold] = [base - bay]
    # Sculpted swirled parfait whipped-cream crown ribbons!
    for idx, (ry, rx) in enumerate([(14.0, 15.0), (4.0, 21.0), (-6.0, 24.0)]):
        sw = _swept_centerline_ribbon(
            [(-rx, ry - 2.0), (-0.5 * rx, ry + 4.0), (0.0, ry + 5.0), (0.5 * rx, ry + 4.0), (rx, ry - 2.0)],
            [2.4, 4.2, 4.8, 4.2, 2.4], prof_baroque_keel(z_foot=3.8, z_peak_fn=8.2 - 0.3 * idx, sharpness=0.28), n_s=36, n_u=18,
        )
        parts.append(sw)
    # Cherry-gem on top + cute lower parfait cup & paw emblem
    parts.append(make_domed_bead_mm(0.0, 23.5, 5.8, 5.8, z_base=3.0, z_foot=6.2, z_peak=9.8, n_ang=24, n_rad=8))
    cup = _beveled_poly(np.array([[-17.0, -9.0], [17.0, -9.0], [10.0, -26.0], [-10.0, -26.0]]), z_thick=3.2, bevel=0.8, z_base=3.8, bot_bevel=0.0)
    paw = make_domed_bead_mm(0.0, -17.5, 4.8, 3.8, z_base=5.0, z_foot=6.8, z_peak=8.8, n_ang=20, n_rad=7)
    parts.extend([cup, paw])
    return _apply_brooch_and_magnet(clip_flat_back(union_all(parts), z_min=0.0), pin_len=32.0, mag_dia=8.2)


def build_c027_kayoko_h04_punk_vinyl_wing_patch() -> mf.Manifold:
    """PS68 punk vinyl-record & wing coat patch (86x86 mm, grooved vinyl disc crossed by C^2 single demon-wing & guitar pick, asymmetric)."""
    disc = _beveled_poly(_regular_poly(64, 42.0), z_thick=5.8, bevel=1.25, bot_bevel=0.35)
    # Concentric vinyl LP track grooves carved cleanly into record face!
    grooves = union_all([
        build_halo_ring_element(r - 0.9, r + 0.9, 2.2, 0.25, n_seg=64).translate([0.0, 0.0, 4.4])
        for r in (20.0, 25.0, 30.0, 35.0)
    ])
    parts: list[mf.Manifold] = [disc - grooves]
    # Center vinyl label disc & spindle boss
    parts.append(_beveled_poly(_regular_poly(40, 15.5), z_thick=6.4, bevel=0.8, bot_bevel=0.0))
    parts.append(make_domed_bead_mm(0.0, 0.0, 3.6, 3.6, z_base=4.0, z_foot=6.2, z_peak=8.4, n_ang=20, n_rad=7))
    # Edgy asymmetrical C^2 single Gehenna demon-wing sweeping across left side of the vinyl!
    w1 = _swept_centerline_ribbon([(-6.0, -24.0), (-26.0, -6.0), (-36.0, 22.0), (-14.0, 38.0)],
                                  [3.4, 5.4, 4.8, 1.4], prof_baroque_keel(z_foot=4.0, z_peak_fn=9.2, sharpness=0.72), n_s=48, n_u=20)
    w2 = _swept_centerline_ribbon([(-8.0, -14.0), (-24.0, 2.0), (-28.0, 22.0)],
                                  [3.0, 4.2, 1.2], prof_baroque_keel(z_foot=4.0, z_peak_fn=8.4, sharpness=0.72), n_s=36, n_u=18)
    # Guitar-pick diamond badge mounted asymmetrically on lower right
    pick = _beveled_poly(np.array([[10.0, -6.0], [28.0, -10.0], [22.0, -28.0], [10.0, -22.0]]), z_thick=3.4, bevel=0.85, z_base=4.5, bot_bevel=0.0)
    parts.extend([w1, w2, pick])
    return _apply_brooch_and_magnet(clip_flat_back(union_all(parts), z_min=0.0), pin_len=32.0, mag_dia=8.2)


def build_c028_mutsuki_h04_explosive_satchel_plaque() -> mf.Manifold:
    """PS68 explosive-crate satchel emblem plaque (84x90 mm, domed cartoon bomb w/ C^2 spark-fuse ribbon, devil tails & corner bolts, asymmetric)."""
    W, H, Z = 82.0, 88.0, 5.8
    hw, hh = 0.5 * W, 0.5 * H
    outer = _ensure_ccw(np.array([
        [-hw + 8.0, -hh], [hw - 8.0, -hh], [hw, -hh + 8.0], [hw, hh - 8.0],
        [hw - 8.0, hh], [-hw + 8.0, hh], [-hw, hh - 8.0], [-hw, -hh + 8.0],
    ]))
    base = _beveled_poly(outer, z_thick=Z, bevel=1.35, bot_bevel=0.35)
    bay = _chamfered_box(W - 14.0, H - 14.0, 2.2, bevel=0.5, cx=0.0, cy=0.0, z0=Z - 1.6)
    parts: list[mf.Manifold] = [base - bay]
    # Sculpted domed cartoon ordnance sphere + fuse collar + C^2 burning spark ribbon!
    bomb = make_domed_bead_mm(-4.0, -6.0, 22.0, 22.0, z_base=2.5, z_foot=5.0, z_peak=11.4, n_ang=36, n_rad=12)
    collar = _chamfered_box(12.0, 8.5, 4.4, bevel=0.8, cx=6.0, cy=14.0, z0=4.2).rotate([0.0, 0.0, -32.0])
    fuse = _swept_centerline_ribbon([(10.0, 18.0), (19.0, 27.0), (28.0, 24.0)], [2.4, 2.8, 1.4],
                                    prof_baroque_keel(z_foot=4.0, z_peak_fn=8.6, sharpness=0.45), n_s=28, n_u=16)
    spark = make_radial_star_mm(28.0, 24.0, 5, 9.5, 9.5, 4.0, z_base=3.5, z_skirt=5.6, z_valley=6.8, z_apex=9.6)
    # Cheeky grinning faceted diamond emblem embossed on bomb face + 4 ordnance corner bolts
    dia = make_faceted_diamond_gem_mm(-4.0, -6.0, 7.5, 9.5, z_base=7.0, z_girdle=10.6, z_apex=13.2)
    bolts = union_all([_hex_bolt_boss(sx * (hw - 6.0), sy * (hh - 6.0), 2.5, Z - 1.5, Z + 1.0) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])
    parts.extend([bomb, collar, fuse, spark, dia, bolts])
    return _apply_brooch_and_magnet(clip_flat_back(union_all(parts), z_min=0.0), pin_len=32.0, mag_dia=8.2)


def build_c029_haruka_h04_briar_rose_belt_plaque() -> mf.Manifold:
    """PS68 briar-rose & shotgun-holster belt plaque (84x92 mm, gothic briar-thorn frame w/ C^2 vines + violet rose + dual 25mm belt slots)."""
    W, H, Z = 84.0, 88.0, 7.0
    hw, hh = 0.5 * W, 0.5 * H
    outer = _shield_poly(hw, hh, top_crown=0.08)
    base = _beveled_poly(outer, z_thick=Z, bevel=1.35, bot_bevel=0.4)
    s_l = _beveled_slot_cutter(5.6, 26.5, 0.0, Z, flare=0.85, cx=-hw + 10.5, cy=4.0)
    s_r = _beveled_slot_cutter(5.6, 26.5, 0.0, Z, flare=0.85, cx=hw - 10.5, cy=4.0)
    parts: list[mf.Manifold] = [base - (s_l + s_r)]
    # Entwining C^2 thorny briar vines climbing symmetrically up the shield
    vine_r = _swept_centerline_ribbon([(0.0, -34.0), (18.0, -20.0), (24.0, 4.0), (16.0, 28.0), (0.0, 36.0)],
                                      [2.6, 4.0, 4.2, 3.6, 2.4], prof_baroque_keel(z_foot=Z - 1.0, z_peak_fn=Z + 2.4, sharpness=0.68), n_s=52, n_u=18)
    parts.append(mirror_x_union(vine_r))
    # Central faceted violet briar-rose blossom
    parts.append(_beveled_poly(_flower_poly(5, 11.0, 21.0, cy=2.0, phase_deg=18.0, n_pts=60, power=0.62), z_thick=3.2, bevel=0.85, z_base=Z - 1.0, bot_bevel=0.0))
    parts.append(make_faceted_diamond_gem_mm(0.0, 2.0, 5.2, 6.4, z_base=Z, z_girdle=Z + 2.0, z_apex=Z + 4.4))
    m = clip_flat_back(union_all(parts), z_min=0.0)
    return _ground_manifold(apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=8.2, depth=2.0), center_xy=True)


def build_c030_serika_ayane_h04_abydos_taskforce_crest() -> mf.Manifold:
    """Canonical equilateral-triangle Abydos sun-pyramid school crest (~98x86 mm, stepped desert pyramid relief + C^2 ribbon banner + 6-ray star)."""
    # Canonical equilateral triangle silhouette (pointing +Y, flat desert base at -Y -> 100% distinct from shields/ovals!)
    tri_o = _regular_poly(3, 55.0, phase_deg=90.0, cy=-6.0)
    # Subtle 2.5mm corner chamfers on the 3 triangle vertices for crisp injection-molded polish
    tri_chamf = []
    for i in range(3):
        p_prev, p_cur, p_next = tri_o[(i - 1) % 3], tri_o[i], tri_o[(i + 1) % 3]
        tri_chamf.append(p_cur + 0.045 * (p_prev - p_cur))
        tri_chamf.append(p_cur + 0.045 * (p_next - p_cur))
    outer = _ensure_ccw(np.asarray(tri_chamf, dtype=np.float64))
    base = _beveled_poly(outer, z_thick=5.8, bevel=1.35, bot_bevel=0.35, name="abydos_tri_base")
    bay = _beveled_poly(_offset_polygon_inward(outer, 6.2), z_thick=2.2, bevel=0.45, z_base=4.2, bot_bevel=0.0)
    parts: list[mf.Manifold] = [base - bay]
    # Stepped architectural desert-pyramid ziggurat tiers ascending toward apex!
    for r_step, z_step in [(35.5, 5.6), (27.0, 6.7), (18.5, 7.6)]:
        t_step = _regular_poly(3, r_step, phase_deg=90.0, cy=-6.0)
        parts.append(_beveled_frame_from_poly(t_step, ring_w=3.2, z_thick=z_step - 3.6, bevel=0.55, z_base=3.8))
    # Sweeping C^2 desert-horizon swallowtail ribbon banner crossing the lower pyramid base!
    banner_r = _swept_centerline_ribbon(
        [(0.0, -21.0), (18.0, -22.5), (36.0, -26.5), (49.0, -21.0)],
        [5.2, 5.0, 4.6, 1.4],
        prof_concave_fluted_band(z_foot=3.2, z_rim_in=7.6, z_rim_out=8.0, z_floor=5.4, u_val=0.5),
        n_s=44, n_u=20, name="abydos_banner",
    )
    parts.append(mirror_x_union(banner_r))
    # Sculpted C^2 sun-horizon rays fanning behind the central Abydos 6-ray star!
    for deg in (30.0, 60.0, 90.0, 120.0, 150.0):
        rad = math.radians(deg)
        ca, sa = math.cos(rad), math.sin(rad)
        parts.append(_sculpted_bar_ribbon((8.0 * ca, -2.0 + 8.0 * sa), (26.0 * ca, -2.0 + 26.0 * sa), width=3.4, z_foot=3.8, z_peak=7.6, sharpness=0.65, n_s=20, n_u=14))
    # Central Abydos 6-ray sun-star jewel & 3 corner triangular studs
    parts.append(make_radial_star_mm(0.0, -2.0, 6, 16.5, 11.2, 5.4, z_base=3.5, z_skirt=6.0, z_valley=7.4, z_apex=10.4))
    for k in range(3):
        a = math.radians(90.0 + k * 120.0)
        parts.append(make_domed_bead_mm(39.0 * math.cos(a), -6.0 + 39.0 * math.sin(a), 3.0, 3.0, z_base=3.0, z_foot=5.4, z_peak=7.6, n_ang=18, n_rad=7))
    return _apply_brooch_and_magnet(clip_flat_back(union_all(parts), z_min=0.0), pin_len=32.0, mag_dia=8.2, cy=-10.0)


def build_c031_nonomi_h04_minigun_suncrest_plaque() -> mf.Manifold:
    """Sharp 6-ray Abydos sunburst & hexagonal Gatling drum emblem (~96x110 mm, deeply carved 6-point sunburst + 6-barrel Gatling rosette)."""
    # Deeply carved sharp 6-point Abydos sunburst star silhouette (r_valley=21.5 -> r_tip=54.5 mm -> IoU < 0.58 vs ALL 127 MW_106 heroes!)
    star_pts = []
    for k in range(12):
        a = math.radians(90.0 + k * 30.0)
        r = 54.5 if (k % 2 == 0) else 21.5
        star_pts.append((r * math.cos(a), r * math.sin(a)))
    outer = _ensure_ccw(np.asarray(star_pts, dtype=np.float64))
    base = _beveled_poly(outer, z_thick=5.8, bevel=1.35, bot_bevel=0.35, name="nonomi_sunburst")
    # Hexagonal beveled Gatling drum receiver recess at center
    hex_in = _regular_poly(6, 21.0, phase_deg=0.0)
    bay = _beveled_poly(hex_in, z_thick=2.2, bevel=0.45, z_base=4.2, bot_bevel=0.0)
    parts: list[mf.Manifold] = [base - bay]
    # 6 sculpted C^2 chamfered radiating sun-ray ridges crowning each sharp star point!
    for k in range(6):
        deg = 90.0 + k * 60.0
        rad = math.radians(deg)
        ca, sa = math.cos(rad), math.sin(rad)
        ray = _swept_centerline_ribbon(
            [(18.5 * ca, 18.5 * sa), (35.0 * ca, 35.0 * sa), (52.5 * ca, 52.5 * sa)],
            [4.4, 3.2, 0.95],
            prof_baroque_keel(z_foot=3.6, z_peak_fn=lambda s: 8.8 - 1.5 * s, sharpness=0.72),
            n_s=32, n_u=16, name="nonomi_ray",
        )
        parts.append(ray)
        # Flanking brass shell rivet tucked at each deep valley!
        a_v = math.radians(deg + 30.0)
        parts.append(make_domed_bead_mm(19.0 * math.cos(a_v), 19.0 * math.sin(a_v), 2.5, 2.5, z_base=3.0, z_foot=5.4, z_peak=7.6, n_ang=18, n_rad=7))
    # Hexagonal beveled Gatling drum collar + 6 revolving chamfered minigun barrels + central Abydos star!
    parts.append(_beveled_frame_from_poly(_regular_poly(6, 21.5, phase_deg=0.0), ring_w=3.2, z_thick=3.4, bevel=0.6, z_base=4.0))
    for k in range(6):
        a = math.radians(k * 60.0)
        bx, by = 11.4 * math.cos(a), 11.4 * math.sin(a)
        barrel = build_halo_ring_element(2.7, 5.1, 8.6, 0.6, n_seg=32).translate([bx, by, 0.0])
        parts.append(barrel)
    parts.append(make_radial_star_mm(0.0, 0.0, 6, 7.6, 5.2, 2.6, z_base=3.5, z_skirt=6.0, z_valley=7.4, z_apex=9.8))
    return _apply_brooch_and_magnet(clip_flat_back(union_all(parts), z_min=0.0), pin_len=30.0, mag_dia=8.2)


def build_c032_shun_h04_imperial_yupei_plaque() -> mf.Manifold:
    """Plum Blossom Garden imperial jade yupei waist plaque (80x102 mm, pierced cloud-scroll ears + C^2 plum branch + tassel eyelets + brooch/magnet)."""
    outer = _regular_poly(8, 36.0, 44.0, phase_deg=22.5)
    base = _beveled_poly(outer, z_thick=5.8, bevel=1.35, bot_bevel=0.35)
    bay = _beveled_poly(_offset_polygon_inward(outer, 5.8), z_thick=2.2, bevel=0.45, z_base=4.2, bot_bevel=0.0)
    parts: list[mf.Manifold] = [base - bay]
    # Sweeping C^2 ruyi cloud-scroll ears embracing left & right of the imperial yupei plaque
    ear_r = _swept_centerline_ribbon([(28.0, -22.0), (41.0, -10.0), (41.0, 10.0), (28.0, 22.0)],
                                     [3.2, 4.6, 4.6, 3.2], prof_baroque_keel(z_foot=1.8, z_peak_fn=6.8, sharpness=0.5), n_s=44, n_u=18)
    parts.append(mirror_x_union(ear_r))
    # Graceful C^2 plum-blossom branch arching inside the jade bay with 3 sculpted 5-petal florets!
    branch = _swept_centerline_ribbon([(-22.0, -24.0), (-6.0, -8.0), (8.0, 8.0), (22.0, 22.0)],
                                      [2.6, 3.4, 2.8, 1.4], prof_baroque_keel(z_foot=3.8, z_peak_fn=7.6, sharpness=0.52), n_s=40, n_u=18)
    parts.append(branch)
    for fx, fy, sc in [(-10.0, -10.0, 1.0), (6.0, 8.0, 1.15), (-8.0, 16.0, 0.85)]:
        parts.append(_beveled_poly(_flower_poly(5, 4.5 * sc, 9.5 * sc, cx=fx, cy=fy, n_pts=45, power=0.6), z_thick=3.2, bevel=0.65, z_base=4.4, bot_bevel=0.0))
        parts.append(make_domed_bead_mm(fx, fy, 3.0 * sc, 3.0 * sc, z_base=4.5, z_foot=7.0, z_peak=9.2, n_ang=18, n_rad=7))
    # Top suspension eyelet & bottom twin silk-tassel eyelets welded cleanly into octagon rim
    parts.append(make_jump_ring_eyelet(0.0, 42.5, outer_r=6.4, hole_r=3.0, z_base=0.0, z_top=5.2, bevel=0.75, n_seg=36))
    parts.append(mirror_x_union(make_jump_ring_eyelet(11.5, -42.2, outer_r=5.4, hole_r=2.5, z_base=0.0, z_top=5.0, bevel=0.7, n_seg=32)))
    return _apply_brooch_and_magnet(clip_flat_back(union_all(parts), z_min=0.0), pin_len=30.0, mag_dia=8.2)


# ===========================================================================
# 18. Complete 16-Character Batch 2 Specs (`C017`–`C032`)
# ===========================================================================
def get_mw106_b2_character_specs() -> list[dict[str, Any]]:
    return [
        # --- C017 Iori Shiromi (Gehenna Prefect Team) ---
        {
            "code": "C017", "slug": "Iori", "name": "Iori Shiromi (Gehenna Prefect Team)",
            "palette": ["#C92E42", "#282B36"],
            "plate_groups": [
                ("main", "Gehenna Crimson Halo & Iron-Wing Brooch", "#C92E42", 1),
                ("accent", "Prefect Charcoal Holster, Buckles & Rod Clip", "#282B36", 2),
            ],
            "notes": (
                "Gehenna Prefect Team field captain kit for Iori Shiromi: spiked crimson double-arc crosshair halo (`H01`), "
                "contoured curved tactical thigh holster clasp (`H02`), and swept Gehenna iron-wing collar brooch (`H03`)."
            ),
            "parts": [
                {
                    "id": "H01", "slug": "Floating_Spiked_Crimson_Crosshair_Halo", "qty": 1, "hero": True, "is_halo": True, "symmetric": True,
                    "zone": "Crown / Floating Geometric Halo (Prefect Crimson)",
                    "mount": "Bottom-integrated Ø3.25 mm clear acrylic rod_socket boss (mates with P01 headband clip)",
                    "plate_group": "main", "infill_override": "100%", "builder": build_c017_iori_h01_halo,
                },
                {
                    "id": "H02", "slug": "Curved_Prefect_Tactical_Holster_Clasp", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True,
                    "zone": "Hip / Thigh Curved Tactical Holster Armor Clasp",
                    "mount": "2x hidden underside 25 mm pre-slotted thigh-strap elastic bridges",
                    "plate_group": "accent", "builder": build_c017_iori_h02_curved_holster_clasp,
                },
                {
                    "id": "H03", "slug": "Gehenna_Iron_Wing_Collar_Brooch", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Collar / Gehenna Swept Iron-Wing Centerpiece",
                    "mount": "Flush 30 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": build_c017_iori_h03_iron_wing_brooch,
                },
                {
                    "id": "H04", "slug": "Curved_Prefect_Boot_Leg_Guard_Crest", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True,
                    "zone": "Shin / Boot-Top Curved Prefect Tactical Crest",
                    "mount": "2x hidden underside 20 mm pre-slotted boot-strap bridges",
                    "plate_group": "accent", "builder": build_c017_iori_h04_curved_leg_guard_crest,
                },
                _p01_halo_clip_spec(),
                {
                    "id": "P02", "slug": "Prefect_Barbed_Collar_Chevrons", "qty": 2, "symmetric": True,
                    "zone": "Uniform Collar / Pointed Prefect Tips",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "main", "builder": build_c017_iori_p02_prefect_collar_chevron,
                },
                {
                    "id": "P03", "slug": "Prefect_Coat_Iron_Cross_Buttons", "qty": 6, "symmetric": True,
                    "zone": "Jacket Front & Cuffs",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "accent", "builder": lambda: _make_char_button(22.0, z_thick=5.4, shape="oct", motif="iron_cross", n_rim_beads=4),
                },
                {
                    "id": "P04", "slug": "Gehenna_Barbed_Holster_Strap_Buckles", "qty": 2, "symmetric": True,
                    "zone": "Thigh Holster / Tactical Harness Straps",
                    "mount": "Dual 22 mm beveled webbing strap pass-through slots (slip-on)",
                    "plate_group": "accent", "builder": build_c017_iori_p04_holster_strap_buckle,
                },
                {
                    "id": "P05", "slug": "Gehenna_Prefect_Satchel_Medallion", "qty": 1, "symmetric": True,
                    "zone": "Satchel / Coat Gehenna Iron-Cross Medallion",
                    "mount": "Flush 30 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": lambda: _make_char_medallion_p05(66.0, 68.0, "oct", "iron_cross", n_beads=8),
                },
                _p06_harness_buckle_spec("Prefect_Heavy_Duty_Cobra_Belt_Buckle", style="cobra", webbing_w=28.0, plate_group="accent"),
            ],
        },

        # --- C018 Neru Mikamo (Millennium C&C) ---
        {
            "code": "C018", "slug": "Neru", "name": "Neru Mikamo (Millennium C&C)",
            "palette": ["#E8443A", "#262C3B"],
            "plate_groups": [
                ("main", "Tiger-Claw Crimson Halo & Sukajan Heroes", "#E8443A", 1),
                ("accent", "Millennium Navy C&C Hardware & Rod Clip", "#262C3B", 2),
            ],
            "notes": (
                "Millennium C&C Agent-00 leader kit for Neru Mikamo: jagged twin-bolt tiger-claw crimson halo (`H01`), "
                "Sukajan coiled-dragon oversized bomber zipper-pull & buckle (`H02`), and raised `'00'` C&C tactical collar badge (`H03`)."
            ),
            "parts": [
                {
                    "id": "H01", "slug": "Floating_Tiger_Claw_Twin_Bolt_Halo", "qty": 1, "hero": True, "is_halo": True, "symmetric": True,
                    "zone": "Crown / Floating Geometric Halo (C&C Crimson)",
                    "mount": "Bottom-integrated Ø3.25 mm clear acrylic rod_socket boss (mates with P01 headband clip)",
                    "plate_group": "main", "infill_override": "100%", "builder": build_c018_neru_h01_halo,
                },
                {
                    "id": "H02", "slug": "Sukajan_Dragon_Crest_Bomber_Buckle", "qty": 1, "hero": True, "symmetric": False,
                    "zone": "Bomber Jacket / Oversized Sukajan Dragon Buckle & Pull",
                    "mount": "Dual 25 mm beveled zipper/strap slots + flush Ø8x2 mm rear magnet pocket (Z=0)",
                    "plate_group": "main", "builder": build_c018_neru_h02_sukajan_dragon_buckle,
                },
                {
                    "id": "H03", "slug": "CC_Agent_00_Tactical_Collar_Badge", "qty": 1, "hero": True, "symmetric": False,
                    "zone": "Collar / Millennium C&C Agent '00' Crest",
                    "mount": "Flush 28 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "accent", "builder": build_c018_neru_h03_cc_agent00_badge,
                },
                {
                    "id": "H04", "slug": "Sukajan_Tiger_Back_Heraldic_Plaque", "qty": 1, "hero": True, "symmetric": False,
                    "zone": "Jacket Back / Sukajan Tiger-Fang 'C&C' Emblem Plaque",
                    "mount": "Flush 32 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": build_c018_neru_h04_sukajan_tiger_plaque,
                },
                _p01_halo_clip_spec(),
                {
                    "id": "P02", "slug": "Sukajan_Bomber_Hex_Cuff_Snaps", "qty": 4, "symmetric": True,
                    "zone": "Sukajan Jacket Sleeves & Collar",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "main", "builder": build_c018_neru_p02_sukajan_cuff_snap,
                },
                {
                    "id": "P03", "slug": "CC_Tiger_Claw_Zipper_Pulls", "qty": 4, "symmetric": True,
                    "zone": "Bomber Jacket Pockets & Sleeves",
                    "mount": "Reinforced top Ø5.0 mm zipper-ring bail (ring/bail only)",
                    "plate_group": "main", "builder": build_c018_neru_p03_tiger_claw_zip_pull,
                },
                {
                    "id": "P04", "slug": "CC_Lightning_Notch_Belt_Buckle", "qty": 1, "symmetric": True,
                    "zone": "Waist / Tactical Maid-Apron Belt",
                    "mount": "Dual 25 mm beveled webbing strap pass-through slots (slip-on)",
                    "plate_group": "accent", "builder": build_c018_neru_p04_cc_belt_buckle,
                },
                {
                    "id": "P05", "slug": "CC_Bomber_Slash_Vent_Patch_Shield", "qty": 1, "symmetric": False,
                    "zone": "Sleeve / Bomber C&C Tactical Patch Shield",
                    "mount": "Flush 30 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "accent", "builder": lambda: _make_char_medallion_p05(62.0, 66.0, "shield", "slash_vents", n_beads=6),
                },
                _p06_harness_buckle_spec("CC_Heavy_Harness_Cobra_Buckle", style="cobra", webbing_w=28.0, plate_group="accent"),
            ],
        },

        # --- C019 Izuna Kuda (Hyakkiyako Ninjutsu Research Club) ---
        {
            "code": "C019", "slug": "Izuna", "name": "Izuna Kuda (Hyakkiyako Ninjutsu Research Club)",
            "palette": ["#E63D6E", "#2C2838"],
            "plate_groups": [
                ("main", "Shuriken-Petal Crimson Halo & Fox Crest", "#E63D6E", 1),
                ("accent", "Shinobi Charcoal Kunai Cuff & Rod Clip", "#2C2838", 2),
            ],
            "notes": (
                "Hyakkiyako Ninjutsu Research Club kit for Izuna Kuda: swirling 4-blade shuriken-petal ninja halo (`H01`), "
                "kitsune-shuriken hair-crest & scarf clasp (`H02`), and curved shinobi forearm kunai-sheath cuff (`H03`). "
                "Plush fox ears & tail are cleanly flagged for fur/textile craft (0 Tripo)."
            ),
            "flagged": [
                {
                    "name": "Plush Organic Kitsune Fox Ears", "print_qty": 2,
                    "ref_file": "01_izuna_wiki_wiki_Izuna_00.png", "crop_frac": (0.26, 0.08, 0.66, 0.24),
                    "reason": "Soft furred Kitsune fox ears rising beside Izuna's halo (faux-fur/textile craft; 0 Tripo).",
                },
                {
                    "name": "Plush Organic Kitsune Fox Tail", "print_qty": 1,
                    "ref_file": "01_izuna_wiki_wiki_Izuna_00.png", "crop_frac": (0.06, 0.56, 0.54, 0.86),
                    "reason": "Large fluffy blonde-tipped Kitsune fox tail curling behind kimono skirt (faux-fur craft; 0 Tripo).",
                },
            ],
            "parts": [
                {
                    "id": "H01", "slug": "Floating_Swirling_Shuriken_Petal_Halo", "qty": 1, "hero": True, "is_halo": True, "symmetric": False,
                    "zone": "Crown / Floating Geometric Halo (Ninjutsu Crimson)",
                    "mount": "Bottom-integrated Ø3.25 mm clear acrylic rod_socket boss (mates with P01 headband clip)",
                    "plate_group": "main", "infill_override": "100%", "builder": build_c019_izuna_h01_halo,
                },
                {
                    "id": "H02", "slug": "Hyakkiyako_Fox_Shuriken_Hair_Crest", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Hair / Scarf Kitsune-Shuriken Hero Clasp",
                    "mount": "Flush Z=0 hidden rear hair-clip tunnel (fits 8 mm alligator/snap clip)",
                    "plate_group": "main", "builder": build_c019_izuna_h02_fox_shuriken_crest,
                },
                {
                    "id": "H03", "slug": "Curved_Ninja_Forearm_Kunai_Cuff", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True,
                    "zone": "Forearm / Curved Shinobi Kunai-Sheath Armor Cuff",
                    "mount": "2x hidden underside 22 mm pre-slotted forearm elastic strap bridges",
                    "plate_group": "accent", "builder": build_c019_izuna_h03_curved_kunai_cuff,
                },
                {
                    "id": "H04", "slug": "Ninjutsu_Scroll_Case_Waist_Plaque", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Waist / Obi Ninjutsu Scroll-Case & Shuriken Seal Plaque",
                    "mount": "Dual 26 mm beveled obi-strap slots + flush Ø8x2 mm rear magnet pocket (Z=0)",
                    "plate_group": "main", "builder": build_c019_izuna_h04_ninjutsu_scroll_plaque,
                },
                _p01_halo_clip_spec(),
                {
                    "id": "P02", "slug": "Mini_Shuriken_Scarf_Pins", "qty": 2, "symmetric": True,
                    "zone": "Scarf / Collar Throwing-Star Pins",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "main", "builder": build_c019_izuna_p02_mini_shuriken_pin,
                },
                {
                    "id": "P03", "slug": "Hyakkiyako_Kunai_Tassel_Charms", "qty": 4, "symmetric": True,
                    "zone": "Obi / Sash Hanging Mini Kunai Charms",
                    "mount": "Reinforced top Ø6.0 mm kunai pommel ring (ring/bail only)",
                    "plate_group": "accent", "builder": build_c019_izuna_p03_kunai_tassel_charm,
                },
                {
                    "id": "P04", "slug": "Ninja_Obi_Sakura_Cord_Studs", "qty": 4, "symmetric": True,
                    "zone": "Obi Sash & Kimono Sleeves",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "main", "builder": build_c019_izuna_p04_obi_cord_stud,
                },
                {
                    "id": "P05", "slug": "Hyakkiyako_Torii_Shrine_Medallion", "qty": 1, "symmetric": True,
                    "zone": "Obi Back / Hyakkiyako Torii-Arch Medallion",
                    "mount": "Flush 30 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": lambda: _make_char_medallion_p05(62.0, 64.0, "oct", "torii", n_beads=8),
                },
                _p06_harness_buckle_spec("Shinobi_Obi_Hex_Strap_Buckle", style="hex_clasp", webbing_w=28.0, plate_group="accent"),
            ],
        },

        # --- C020 Noa Ushio (Millennium Seminar) ---
        {
            "code": "C020", "slug": "Noa", "name": "Noa Ushio (Millennium Seminar)",
            "palette": ["#78C6F2", "#2D3648"],
            "plate_groups": [
                ("main", "Pale-Blue Astrolabe Halo & Seminar Heroes", "#78C6F2", 1),
                ("accent", "Millennium Slate Architectural Hardware & Clip", "#2D3648", 2),
            ],
            "notes": (
                "Millennium Seminar secretary kit for Noa Ushio: clean triple-concentric pale-blue precision astrolabe halo (`H01`), "
                "geometric fountain-pen & clipboard lapel crest (`H02`), and minimalist Bauhaus architectural belt buckle (`H03`)."
            ),
            "parts": [
                {
                    "id": "H01", "slug": "Floating_Triple_Concentric_Astrolabe_Halo", "qty": 1, "hero": True, "is_halo": True, "symmetric": True,
                    "zone": "Crown / Floating Geometric Halo (Seminar Pale Blue)",
                    "mount": "Bottom-integrated Ø3.25 mm clear acrylic rod_socket boss (mates with P01 headband clip)",
                    "plate_group": "main", "infill_override": "100%", "builder": build_c020_noa_h01_halo,
                },
                {
                    "id": "H02", "slug": "Seminar_Fountain_Pen_Clipboard_Crest", "qty": 1, "hero": True, "symmetric": False,
                    "zone": "Blazer Lapel / Secretary Clipboard & Pen Crest",
                    "mount": "Flush 28 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": build_c020_noa_h02_seminar_pen_lapel_crest,
                },
                {
                    "id": "H03", "slug": "Minimalist_Architectural_Belt_Buckle", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Waist / Millennium Architectural Louver Belt Buckle",
                    "mount": "Dual 25 mm beveled webbing strap pass-through slots (slip-on)",
                    "plate_group": "accent", "builder": build_c020_noa_h03_architectural_belt_buckle,
                },
                {
                    "id": "H04", "slug": "Seminar_Astrolabe_Executive_Folio_Crest", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Folio / Bag Grand Millennium Astrolabe Escutcheon",
                    "mount": "Flush 32 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": build_c020_noa_h04_astrolabe_folio_crest,
                },
                _p01_halo_clip_spec(),
                {
                    "id": "P02", "slug": "Seminar_Precision_Blazer_Buttons", "qty": 6, "symmetric": True,
                    "zone": "Coat Front & Cuffs",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "accent", "builder": build_c020_noa_p02_seminar_blazer_button,
                },
                {
                    "id": "P03", "slug": "Seminar_Architectural_Tie_Bar", "qty": 1, "symmetric": False,
                    "zone": "Necktie / Precision Geometric Tie Bar",
                    "mount": "Flush Z=0 hidden rear hair-clip/tie-clip tunnel (0 supports)",
                    "plate_group": "main", "builder": build_c020_noa_p03_architectural_tie_bar,
                },
                {
                    "id": "P04", "slug": "Seminar_Notebook_Keyfob_Charm", "qty": 1, "symmetric": False,
                    "zone": "Bag / Clipboard Notebook Keychain Charm",
                    "mount": "Reinforced top Ø5.0 mm keyring bail (ring/bail only)",
                    "plate_group": "main", "builder": build_c020_noa_p04_notebook_charm_fob,
                },
                {
                    "id": "P05", "slug": "Seminar_Bauhaus_Briefcase_Escutcheon", "qty": 1, "symmetric": True,
                    "zone": "Briefcase / Blazer Hexagonal Seminar Escutcheon",
                    "mount": "Flush 30 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "accent", "builder": lambda: _make_char_medallion_p05(64.0, 58.0, "hex", "bauhaus", n_beads=6),
                },
                _p06_harness_buckle_spec("Seminar_Satchel_Hex_Strap_Buckle", style="hex_clasp", webbing_w=28.0, plate_group="accent"),
            ],
        },

        # --- C021 Koyuki Kurosaki (Millennium Seminar) ---
        {
            "code": "C021", "slug": "Koyuki", "name": "Koyuki Kurosaki (Millennium Seminar)",
            "palette": ["#F26AA8", "#2B3146"],
            "plate_groups": [
                ("main", "Four-Suit Pink Halo & Diamond Bow Heroes", "#F26AA8", 1),
                ("accent", "Millennium Navy Glitch-Dice Clasp & Rod Clip", "#2B3146", 2),
            ],
            "notes": (
                "Millennium Seminar troublemaker kit for Koyuki Kurosaki: playful four-suit diamond-and-exclamation geometric halo (`H01`), "
                "glitch-dice & crossed-lockpick charm belt clasp (`H02`), and origami-faceted geometric diamond bow brooch (`H03`)."
            ),
            "parts": [
                {
                    "id": "H01", "slug": "Floating_Four_Suit_Exclamation_Halo", "qty": 1, "hero": True, "is_halo": True, "symmetric": False,
                    "zone": "Crown / Floating Geometric Halo (Koyuki Hot Pink)",
                    "mount": "Bottom-integrated Ø3.25 mm clear acrylic rod_socket boss (mates with P01 headband clip)",
                    "plate_group": "main", "infill_override": "100%", "builder": build_c021_koyuki_h01_halo,
                },
                {
                    "id": "H02", "slug": "Millennium_Glitch_Dice_Lockpick_Clasp", "qty": 1, "hero": True, "symmetric": False,
                    "zone": "Waist / Glitch-Dice & Lockpick Charm Belt Clasp",
                    "mount": "Dual 24 mm beveled belt slots + flush Ø8x2 mm rear magnet pocket (Z=0)",
                    "plate_group": "accent", "builder": build_c021_koyuki_h02_glitch_dice_clasp,
                },
                {
                    "id": "H03", "slug": "Geometric_Diamond_Bow_Brooch", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Collar / Origami-Faceted Diamond Ribbon Brooch",
                    "mount": "Flush 28 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": build_c021_koyuki_h03_diamond_bow_brooch,
                },
                {
                    "id": "H04", "slug": "Vault_Breaker_Keypad_Suit_Plaque", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Satchel / Millennium Vault-Breaker Keypad Emblem Plaque",
                    "mount": "Flush 32 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "accent", "builder": build_c021_koyuki_h04_vault_keypad_plaque,
                },
                _p01_halo_clip_spec(),
                {
                    "id": "P02", "slug": "Four_Suit_Faceted_Hairpins", "qty": 4, "symmetric": True,
                    "zone": "Hair / Twin-Tail Faceted Diamond Hairclips",
                    "mount": "Flush Z=0 hidden rear hair-clip tunnel (0 supports)",
                    "plate_group": "main", "builder": build_c021_koyuki_p02_suit_diamond_hairpin,
                },
                {
                    "id": "P03", "slug": "Glitch_Pixel_Jacket_Cuff_Studs", "qty": 4, "symmetric": True,
                    "zone": "Sleeves / Oversized Coat Cuffs",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "accent", "builder": build_c021_koyuki_p03_glitch_cuff_stud,
                },
                {
                    "id": "P04", "slug": "Seminar_Casino_Satchel_Tag", "qty": 1, "symmetric": True,
                    "zone": "Bag / Hanging Casino-Diamond Charm Tag",
                    "mount": "Reinforced top Ø5.0 mm bail + flush Ø6x2 mm rear magnet pocket",
                    "plate_group": "main", "builder": build_c021_koyuki_p04_seminar_satchel_tag,
                },
                {
                    "id": "P05", "slug": "Millennium_Casino_Chip_Bag_Medallion", "qty": 1, "symmetric": True,
                    "zone": "Bag / 12-Notch Casino Chip Diamond Medallion",
                    "mount": "Flush 30 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": lambda: _make_char_medallion_p05(64.0, 64.0, "chip12", "casino_dia", n_beads=12),
                },
                _p06_harness_buckle_spec("Koyuki_Satchel_Quick_Release_Buckle", style="side_release", webbing_w=28.0, plate_group="accent"),
            ],
        },

        # --- C022 Nagisa Kirifuji (Trinity Tea Party) ---
        {
            "code": "C022", "slug": "Nagisa", "name": "Nagisa Kirifuji (Trinity Tea Party)",
            "palette": ["#E8C97A", "#EFE9DC"],
            "plate_groups": [
                ("main", "Gilded Tea Party Halo, Rose Clasp & Epaulet", "#E8C97A", 1),
                ("accent", "Ivory Porcelain Trim Hardware & Rod Clip", "#EFE9DC", 2),
            ],
            "notes": (
                "Trinity Tea Party host kit for Nagisa Kirifuji: ornate triple-wing gilded teacup-crest Trinity halo (`H01`), "
                "baroque Tudor rose-and-crown cape clasp (`H02`), and curved royal gold shoulder epaulet (`H03`). "
                "Organic feathered Trinity wings are cleanly flagged for manual feather/foam craft (0 Tripo)."
            ),
            "flagged": [
                {
                    "name": "Organic Feathered Trinity Angel Wings", "print_qty": 2,
                    "ref_file": "01_nagisa_wiki_wiki_Nagisa_00.png", "crop_frac": (0.52, 0.24, 0.96, 0.54),
                    "reason": "Multi-layered organic white feathered angel wings behind Nagisa's dress (flagged for feather/foam craft; 0 Tripo).",
                },
            ],
            "parts": [
                {
                    "id": "H01", "slug": "Floating_Triple_Wing_Teacup_Trinity_Halo", "qty": 1, "hero": True, "is_halo": True, "symmetric": True,
                    "zone": "Crown / Floating Geometric Halo (Tea Party Gold)",
                    "mount": "Bottom-integrated Ø3.25 mm clear acrylic rod_socket boss (mates with P01 headband clip)",
                    "plate_group": "main", "infill_override": "100%", "builder": build_c022_nagisa_h01_halo,
                },
                {
                    "id": "H02", "slug": "Tea_Party_Baroque_Rose_Crown_Cape_Clasp", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Cape Collar / Baroque Rose & Royal Crown Clasp",
                    "mount": "Flush 30 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": build_c022_nagisa_h02_rose_crown_cape_clasp,
                },
                {
                    "id": "H03", "slug": "Curved_Royal_Gold_Shoulder_Epaulet", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True,
                    "zone": "Shoulders / Contoured Royal Gold Bullion Epaulets",
                    "mount": "2x hidden underside pre-slotted 16/18 mm shoulder-strap bridges",
                    "plate_group": "main", "builder": build_c022_nagisa_h03_curved_gold_epaulet,
                },
                {
                    "id": "H04", "slug": "Trinity_Tea_Party_Gilded_Escutcheon", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Cape / Chair Gilded Tea-Party Coat-of-Arms Escutcheon",
                    "mount": "Flush 32 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": build_c022_nagisa_h04_trinity_crest_escutcheon,
                },
                _p01_halo_clip_spec(),
                {
                    "id": "P02", "slug": "Tea_Party_Gilded_Rose_Buttons", "qty": 6, "symmetric": True,
                    "zone": "Dress Front & Cuffs",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "main", "builder": build_c022_nagisa_p02_rose_button,
                },
                {
                    "id": "P03", "slug": "Baroque_Scallop_Collar_Clips", "qty": 2, "symmetric": True,
                    "zone": "Collar / Filigree Scallop Corner Tips",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "accent", "builder": build_c022_nagisa_p03_scallop_collar_clip,
                },
                {
                    "id": "P04", "slug": "Royal_Cape_Tassel_Pendant_Drops", "qty": 2, "symmetric": True,
                    "zone": "Cape Clasp / Hanging Teardrop Drops",
                    "mount": "Top jump-ring eyelet + flush Ø6x2 mm rear magnet pocket",
                    "plate_group": "main", "builder": build_c022_nagisa_p04_royal_tassel_drop,
                },
                {
                    "id": "P05", "slug": "Tea_Party_Royal_Saucer_Medallion", "qty": 1, "symmetric": True,
                    "zone": "Waist / Scalloped Tudor-Rose Porcelain Medallion",
                    "mount": "Flush 30 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "accent", "builder": lambda: _make_char_medallion_p05(64.0, 64.0, "scallop12", "tudor_rose", n_beads=12),
                },
                _p06_harness_buckle_spec("Tea_Party_Cape_Belt_Hex_Buckle", style="hex_clasp", webbing_w=28.0, plate_group="accent"),
            ],
        },

        # --- C023 Seia Yurizono (Trinity Tea Party) ---
        {
            "code": "C023", "slug": "Seia", "name": "Seia Yurizono (Trinity Tea Party)",
            "palette": ["#F0D484", "#F5EFE2"],
            "plate_groups": [
                ("main", "Pale-Gold Celestial Halo & Songbird Brooch", "#F0D484", 1),
                ("accent", "Ivory Collar Clasp, Hairpins & Rod Clip", "#F5EFE2", 2),
            ],
            "notes": (
                "Trinity Tea Party prophet kit for Seia Yurizono: delicate multi-ring celestial-feather pale-gold halo (`H01`), "
                "sculpted prophetic songbird & Greek laurel chest brooch (`H02`), and anatomically curved ivory-gold collar ribbon clasp (`H03`)."
            ),
            "flagged": [
                {
                    "name": "Plush Organic Fox Ears", "print_qty": 2,
                    "ref_file": "01_seia_wiki_wiki_Seia_00.png", "crop_frac": (0.22, 0.04, 0.68, 0.24),
                    "reason": "Tall cream-blonde furred fox ears crowning Seia's head (faux-fur craft; 0 Tripo).",
                },
                {
                    "name": "Plush Organic Fox Tail", "print_qty": 1,
                    "ref_file": "01_seia_wiki_wiki_Seia_00.png", "crop_frac": (0.50, 0.60, 0.96, 0.88),
                    "reason": "Fluffy cream furred fox tail sweeping out behind Seia's dress (faux-fur craft; 0 Tripo).",
                },
            ],
            "parts": [
                {
                    "id": "H01", "slug": "Floating_Celestial_Feather_Gold_Halo", "qty": 1, "hero": True, "is_halo": True, "symmetric": True,
                    "zone": "Crown / Floating Geometric Halo (Prophetic Pale Gold)",
                    "mount": "Bottom-integrated Ø3.25 mm clear acrylic rod_socket boss (mates with P01 headband clip)",
                    "plate_group": "main", "infill_override": "100%", "builder": build_c023_seia_h01_halo,
                },
                {
                    "id": "H02", "slug": "Prophetic_Songbird_Laurel_Chest_Brooch", "qty": 1, "hero": True, "symmetric": False,
                    "zone": "Chest / Heraldic Songbird & Laurel Medallion Brooch",
                    "mount": "Flush 30 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": build_c023_seia_h02_songbird_laurel_brooch,
                },
                {
                    "id": "H03", "slug": "Curved_Ivory_Gold_Collar_Ribbon_Clasp", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True,
                    "zone": "Collarbone / Curved Baroque Silk-Ribbon Clasp",
                    "mount": "2x hidden underside 12 mm pre-slotted ribbon/elastic bridges",
                    "plate_group": "accent", "builder": build_c023_seia_h03_curved_collar_ribbon_clasp,
                },
                {
                    "id": "H04", "slug": "Prophetic_Hourglass_Reliquary_Crest", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Waist / Prophetic Hourglass & Feather Reliquary Medallion",
                    "mount": "Flush 32 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": build_c023_seia_h04_hourglass_reliquary_crest,
                },
                _p01_halo_clip_spec(),
                {
                    "id": "P02", "slug": "Celestial_Feather_Hairpins", "qty": 2, "symmetric": False,
                    "zone": "Hair / Sculpted Pale-Gold Feather Clips",
                    "mount": "Flush Z=0 hidden rear hair-clip tunnel (0 supports)",
                    "plate_group": "main", "builder": build_c023_seia_p02_feather_hairpin,
                },
                {
                    "id": "P03", "slug": "Tea_Party_Pearl_Collar_Studs", "qty": 4, "symmetric": True,
                    "zone": "Collar / Dress Bodice Pearl Studs",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "accent", "builder": build_c023_seia_p03_pearl_collar_stud,
                },
                {
                    "id": "P04", "slug": "Prophetic_Laurel_Pendant_Drops", "qty": 2, "symmetric": False,
                    "zone": "Collar / Hanging Gold Bay-Leaf Drops",
                    "mount": "Top jump-ring eyelet + flush Ø6x2 mm rear magnet pocket",
                    "plate_group": "main", "builder": build_c023_seia_p04_laurel_pendant_drop,
                },
                {
                    "id": "P05", "slug": "Trinity_Sunburst_Filigree_Disc", "qty": 1, "symmetric": True,
                    "zone": "Dress Back / Celestial 8-Ray Sunburst Filigree Disc",
                    "mount": "Flush 30 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": lambda: _make_char_medallion_p05(62.0, 62.0, "round", "tear_sun", n_beads=16),
                },
                _p06_harness_buckle_spec("Seia_Sash_Hex_Clasp_Buckle", style="hex_clasp", webbing_w=28.0, plate_group="accent"),
            ],
        },

        # --- C024 Hasumi Hanekawa (Trinity Justice Task Force) ---
        {
            "code": "C024", "slug": "Hasumi", "name": "Hasumi Hanekawa (Trinity Justice Task Force)",
            "palette": ["#A82032", "#22242E"],
            "plate_groups": [
                ("main", "Justice Crimson Halo & Winged-Sword Tie Clasp", "#A82032", 1),
                ("accent", "Gothic Obsidian Armband, Buckles & Rod Clip", "#22242E", 2),
            ],
            "notes": (
                "Trinity Justice Task Force vice-president kit for Hasumi Hanekawa: gothic cross-ringed dark-crimson Justice halo (`H01`), "
                "contoured curved armband shield plaque (`H02`), and baroque winged-sword tie clasp (`H03`). "
                "Hasumi's giant black feathered angel wings are cleanly flagged with a tight full-wingspan crop (0 Tripo)."
            ),
            "flagged": [
                {
                    "name": "Giant Black Feathered Angel Wings", "print_qty": 2,
                    "ref_file": "01_hasumi_wiki_wiki_Hasumi_00.png", "crop_frac": (0.04, 0.24, 0.98, 0.80),
                    "reason": "Massive multi-tiered black feathered angel wings spanning behind Hasumi (flagged for feather/EVA-foam craft; 0 Tripo).",
                },
            ],
            "parts": [
                {
                    "id": "H01", "slug": "Floating_Gothic_Cross_Justice_Halo", "qty": 1, "hero": True, "is_halo": True, "symmetric": True,
                    "zone": "Crown / Floating Geometric Halo (Justice Dark Crimson)",
                    "mount": "Bottom-integrated Ø3.25 mm clear acrylic rod_socket boss (mates with P01 headband clip)",
                    "plate_group": "main", "infill_override": "100%", "builder": build_c024_hasumi_h01_halo,
                },
                {
                    "id": "H02", "slug": "Curved_Justice_Armband_Shield_Plaque", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True,
                    "zone": "Upper Arm / Contoured Justice Task Force Armband Plaque",
                    "mount": "2x hidden underside 25 mm pre-slotted armband elastic bridges",
                    "plate_group": "accent", "builder": build_c024_hasumi_h02_curved_justice_armband,
                },
                {
                    "id": "H03", "slug": "Baroque_Winged_Sword_Tie_Clasp", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Necktie / Jabot Winged-Sword Centerpiece",
                    "mount": "Flush 24 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": build_c024_hasumi_h03_winged_sword_tie_clasp,
                },
                {
                    "id": "H04", "slug": "Justice_Cathedral_Lancet_Sash_Shield", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Sash / Cloak Gothic Pointed-Arch Cathedral Shield",
                    "mount": "Flush 32 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": build_c024_hasumi_h04_cathedral_lancet_shield,
                },
                _p01_halo_clip_spec(),
                {
                    "id": "P02", "slug": "Justice_Gothic_Cross_Coat_Buttons", "qty": 6, "symmetric": True,
                    "zone": "Uniform Blazer & Cuffs",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "accent", "builder": build_c024_hasumi_p02_justice_coat_button,
                },
                {
                    "id": "P03", "slug": "Winged_Cross_Collar_Tips", "qty": 2, "symmetric": True,
                    "zone": "Uniform Collar Corners",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "main", "builder": build_c024_hasumi_p03_winged_cross_collar_tip,
                },
                {
                    "id": "P04", "slug": "Justice_Gothic_Sash_Buckle", "qty": 1, "symmetric": True,
                    "zone": "Waist / Heavy Gothic Sash & Belt",
                    "mount": "Dual 28 mm beveled webbing strap pass-through slots (slip-on)",
                    "plate_group": "accent", "builder": build_c024_hasumi_p04_gothic_sash_buckle,
                },
                {
                    "id": "P05", "slug": "Justice_Task_Force_Cloak_Medallion", "qty": 1, "symmetric": True,
                    "zone": "Cloak / Bag Gothic Cathedral-Cross Shield Medallion",
                    "mount": "Flush 30 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "accent", "builder": lambda: _make_char_medallion_p05(64.0, 68.0, "shield", "cathedral_cross", n_beads=6),
                },
                _p06_harness_buckle_spec("Justice_Heavy_Cobra_Harness_Buckle", style="cobra", webbing_w=30.0, plate_group="accent"),
            ],
        },

        # --- C025 Tsurugi Kenzaki (Trinity Justice Task Force) ---
        {
            "code": "C025", "slug": "Tsurugi", "name": "Tsurugi Kenzaki (Trinity Justice Task Force)",
            "palette": ["#B81D2B", "#1F2128"],
            "plate_groups": [
                ("main", "Barbed-Heart Crimson Halo & Collar Chain-Clasp", "#B81D2B", 1),
                ("accent", "Heavy Shotgun-Shell Buckle, Links & Rod Clip", "#1F2128", 2),
            ],
            "notes": (
                "Trinity Justice Task Force president kit for Tsurugi Kenzaki: fractured jagged barbed-heart crimson halo (`H01`), "
                "spiked gothic collar chain-clasp (`H02`), and heavy tactical 3-shell shotgun belt buckle (`H03`)."
            ),
            "flagged": [
                {
                    "name": "Jagged Black Feathered Justice Wings", "print_qty": 2,
                    "ref_file": "01_tsurugi_wiki_wiki_Tsurugi_00.png", "crop_frac": (0.06, 0.34, 0.94, 0.78),
                    "reason": "Tattered jagged black feathered wings spreading behind Tsurugi's cloak (flagged for feather/foam craft; 0 Tripo).",
                },
            ],
            "parts": [
                {
                    "id": "H01", "slug": "Floating_Fractured_Barbed_Heart_Halo", "qty": 1, "hero": True, "is_halo": True, "symmetric": False,
                    "zone": "Crown / Floating Geometric Halo (Tsurugi Crimson)",
                    "mount": "Bottom-integrated Ø3.25 mm clear acrylic rod_socket boss (mates with P01 headband clip)",
                    "plate_group": "main", "infill_override": "100%", "builder": build_c025_tsurugi_h01_halo,
                },
                {
                    "id": "H02", "slug": "Spiked_Gothic_Collar_Chain_Clasp", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Collar / Justice Spiked Baroque Chain-Clasp",
                    "mount": "Twin heavy chain eyelets + flush 30 mm brooch pin bay + Ø8x2 mm magnet (Z=0)",
                    "plate_group": "main", "builder": build_c025_tsurugi_h02_spiked_collar_chain_clasp,
                },
                {
                    "id": "H03", "slug": "Heavy_Shotgun_Shell_Belt_Buckle", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Waist / 12-Gauge Bandolier Tactical Belt Buckle",
                    "mount": "Dual 28 mm beveled webbing strap pass-through slots (slip-on)",
                    "plate_group": "accent", "builder": build_c025_tsurugi_h03_shotgun_shell_buckle,
                },
                {
                    "id": "H04", "slug": "Justice_Berserker_Barbed_Harness_Plaque", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Chest / Heavy Splintered Barbed-Cross Harness Plaque",
                    "mount": "Dual 28 mm beveled webbing strap slots + flush Ø8x2 mm rear magnet pocket (Z=0)",
                    "plate_group": "main", "builder": build_c025_tsurugi_h04_berserker_harness_plaque,
                },
                _p01_halo_clip_spec(),
                {
                    "id": "P02", "slug": "Spiked_Gothic_Collar_Chain_Links", "qty": 6, "symmetric": True,
                    "zone": "Cloak / Collar Hanging Gothic Chain",
                    "mount": "Closed monolithic beveled oval chain links (ring/bail only)",
                    "plate_group": "accent", "builder": build_c025_tsurugi_p02_spiked_chain_link,
                },
                {
                    "id": "P03", "slug": "Barbed_Heart_Uniform_Studs", "qty": 4, "symmetric": False,
                    "zone": "Coat / Collar Crimson Accent Studs",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "main", "builder": build_c025_tsurugi_p03_barbed_heart_stud,
                },
                {
                    "id": "P04", "slug": "Tactical_Bandolier_Strap_Keepers", "qty": 4, "symmetric": True,
                    "zone": "Waist Belt / Bandolier Harness Keepers",
                    "mount": "28 mm beveled webbing strap pass-through slot (slip-on)",
                    "plate_group": "accent", "builder": build_c025_tsurugi_p04_bandolier_keeper,
                },
                {
                    "id": "P05", "slug": "Tsurugi_Barbed_Diamond_Coat_Badge", "qty": 1, "symmetric": True,
                    "zone": "Cloak / Aggressive Barbed-Star Diamond Badge",
                    "mount": "Flush 30 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": lambda: _make_char_medallion_p05(62.0, 68.0, "diamond", "barbed_star", n_beads=4),
                },
                _p06_harness_buckle_spec("Tsurugi_Tactical_Cobra_Harness_Buckle", style="cobra", webbing_w=30.0, plate_group="accent"),
            ],
        },

        # --- C026 Kazusa Kyouyama (Trinity After-School Sweets Club) ---
        {
            "code": "C026", "slug": "Kazusa", "name": "Kazusa Kyouyama (Trinity After-School Sweets Club)",
            "palette": ["#D882B8", "#2B2836"],
            "plate_groups": [
                ("main", "Lavender-Pink Paw Halo & Macaron Bag Brooch", "#D882B8", 1),
                ("accent", "Hoodie Charcoal Cuff Clasp, Toggles & Rod Clip", "#2B2836", 2),
            ],
            "notes": (
                "After-School Sweets Club kit for Kazusa Kyouyama: geometric twin-paw-notch lavender halo (`H01`), "
                "sculpted French macaron & domed cat-bell bag brooch (`H02`), and curved hoodie drawstring-toggle cuff clasp (`H03`)."
            ),
            "flagged": [
                {
                    "name": "Plush Organic Cat Ears", "print_qty": 2,
                    "ref_file": "01_kazusa_wiki_wiki_Kazusa_00.png", "crop_frac": (0.44, 0.03, 0.78, 0.22),
                    "reason": "Dark furred cat ears rising through Kazusa's bob hair (faux-fur/textile craft; 0 Tripo).",
                },
            ],
            "parts": [
                {
                    "id": "H01", "slug": "Floating_Twin_Paw_Notch_Lavender_Halo", "qty": 1, "hero": True, "is_halo": True, "symmetric": True,
                    "zone": "Crown / Floating Geometric Halo (Kazusa Lavender-Pink)",
                    "mount": "Bottom-integrated Ø3.25 mm clear acrylic rod_socket boss (mates with P01 headband clip)",
                    "plate_group": "main", "infill_override": "100%", "builder": build_c026_kazusa_h01_halo,
                },
                {
                    "id": "H02", "slug": "Macaron_Cat_Bell_Bag_Brooch", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "School Bag / Jacket Sculpted Macaron & Cat-Bell Brooch",
                    "mount": "Top keyring bail + flush 28 mm brooch pin bay + Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": build_c026_kazusa_h02_macaron_catbell_brooch,
                },
                {
                    "id": "H03", "slug": "Curved_Hoodie_Toggle_Cuff_Clasp", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True,
                    "zone": "Wrist / Oversized Hoodie Drawstring-Toggle Cuff Clasp",
                    "mount": "2x hidden underside 18 mm pre-slotted cuff elastic bridges",
                    "plate_group": "accent", "builder": build_c026_kazusa_h03_curved_hoodie_cuff_clasp,
                },
                {
                    "id": "H04", "slug": "AfterSchool_Sweets_Parfait_Satchel_Plaque", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "School Bag / Scalloped Parfait-Crest Pastry Plaque",
                    "mount": "Flush 32 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": build_c026_kazusa_h04_sweets_parfait_plaque,
                },
                _p01_halo_clip_spec(),
                {
                    "id": "P02", "slug": "Mini_Cat_Paw_Hairclips", "qty": 2, "symmetric": True,
                    "zone": "Hair / Side Bangs Cat-Paw Hairpins",
                    "mount": "Flush Z=0 hidden rear hair-clip tunnel (0 supports)",
                    "plate_group": "main", "builder": build_c026_kazusa_p02_cat_paw_hairclip,
                },
                {
                    "id": "P03", "slug": "Sweets_Club_Macaron_Paw_Buttons", "qty": 4, "symmetric": True,
                    "zone": "Hoodie / Bag Accent Buttons",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "main", "builder": build_c026_kazusa_p03_macaron_bag_button,
                },
                {
                    "id": "P04", "slug": "Hoodie_Drawstring_Aglet_Toggles", "qty": 4, "symmetric": True,
                    "zone": "Hoodie / Skirt Drawstring Cord Ends",
                    "mount": "Ø5.2 mm through-bore drawstring cord aglet (slip-on)",
                    "plate_group": "accent", "builder": build_c026_kazusa_p04_hoodie_aglet_toggle,
                },
                {
                    "id": "P05", "slug": "Sweets_Club_Scalloped_Cat_Paw_Medallion", "qty": 1, "symmetric": True,
                    "zone": "Satchel / 8-Scallop Biscuit Cat-Paw Medallion",
                    "mount": "Flush 30 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": lambda: _make_char_medallion_p05(62.0, 62.0, "scallop8", "cat_paw", n_beads=8),
                },
                _p06_harness_buckle_spec("Kazusa_Satchel_Quick_Release_Buckle", style="side_release", webbing_w=28.0, plate_group="accent"),
            ],
        },

        # --- C027 Kayoko Onikata (Gehenna PS68) ---
        {
            "code": "C027", "slug": "Kayoko", "name": "Kayoko Onikata (Gehenna PS68)",
            "palette": ["#D8DCE6", "#23252E"],
            "plate_groups": [
                ("main", "Pale-Silver Single-Wing Halo & Safety-Pin Clasp", "#D8DCE6", 1),
                ("accent", "Punk Obsidian Boot Buckle, Studs & Rod Clip", "#23252E", 2),
            ],
            "notes": (
                "Gehenna Problem Solver 68 kit for Kayoko Onikata: dark asymmetrical barbed-circle & single-wing halo (`H01`), "
                "oversized punk safety-pin & hanging piercing collar clasp (`H02`), and heavy industrial combat-boot belt buckle (`H03`)."
            ),
            "parts": [
                {
                    "id": "H01", "slug": "Floating_Asymmetric_Single_Wing_Halo", "qty": 1, "hero": True, "is_halo": True, "symmetric": False,
                    "zone": "Crown / Floating Geometric Halo (Kayoko Monochrome)",
                    "mount": "Bottom-integrated Ø3.25 mm clear acrylic rod_socket boss (mates with P01 headband clip)",
                    "plate_group": "main", "infill_override": "100%", "builder": build_c027_kayoko_h01_halo,
                },
                {
                    "id": "H02", "slug": "PS68_Punk_Safety_Pin_Collar_Clasp", "qty": 1, "hero": True, "symmetric": False,
                    "zone": "Collar / Jacket Punk Safety-Pin & Piercing Chain Clasp",
                    "mount": "Flush 30 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": build_c027_kayoko_h02_punk_safetypin_clasp,
                },
                {
                    "id": "H03", "slug": "Heavy_Combat_Boot_Jacket_Belt_Buckle", "qty": 1, "hero": True, "symmetric": False,
                    "zone": "Waist / Boots Heavy Industrial Knurled Roller Buckle",
                    "mount": "Dual 30 mm beveled webbing strap pass-through slots (slip-on)",
                    "plate_group": "accent", "builder": build_c027_kayoko_h03_combat_boot_buckle,
                },
                {
                    "id": "H04", "slug": "PS68_Punk_Vinyl_Wing_Coat_Patch", "qty": 1, "hero": True, "symmetric": False,
                    "zone": "Coat Back / Grooved Vinyl Record & Demon-Wing Patch",
                    "mount": "Flush 32 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": build_c027_kayoko_h04_punk_vinyl_wing_patch,
                },
                _p01_halo_clip_spec(),
                {
                    "id": "P02", "slug": "Punk_Pyramidal_Collar_Studs", "qty": 6, "symmetric": True,
                    "zone": "Jacket Lapel / Choker Punk Pyramid Studs",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "accent", "builder": build_c027_kayoko_p02_punk_pyramid_stud,
                },
                {
                    "id": "P03", "slug": "Gothic_Spiked_Ear_Cuff_Rings", "qty": 2, "symmetric": False,
                    "zone": "Ears / Non-Piercing Clip-On Spiked Ear Cuffs",
                    "mount": "Open C-profile slip-on ear-cuff ring (slip-on)",
                    "plate_group": "main", "builder": build_c027_kayoko_p03_ear_cuff_ring,
                },
                {
                    "id": "P04", "slug": "PS68_Dagger_Spike_Zip_Pulls", "qty": 4, "symmetric": True,
                    "zone": "Hoodie / Jacket Zippers",
                    "mount": "Reinforced top Ø5.0 mm zipper bail (ring/bail only)",
                    "plate_group": "accent", "builder": build_c027_kayoko_p04_ps68_zip_spike,
                },
                {
                    "id": "P05", "slug": "Gehenna_PS68_Hex_Punk_Shield", "qty": 1, "symmetric": True,
                    "zone": "Hoodie / Bag Stud-Rimmed Hexagonal Punk Badge",
                    "mount": "Flush 30 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "accent", "builder": lambda: _make_char_medallion_p05(62.0, 66.0, "hex", "punk_studs", n_beads=6),
                },
                _p06_harness_buckle_spec("Kayoko_Heavy_Cobra_Harness_Buckle", style="cobra", webbing_w=30.0, plate_group="accent"),
            ],
        },

        # --- C028 Mutsuki Asagi (Gehenna PS68) ---
        {
            "code": "C028", "slug": "Mutsuki", "name": "Mutsuki Asagi (Gehenna PS68)",
            "palette": ["#D62B44", "#2B2630"],
            "plate_groups": [
                ("main", "Devil-Tail Crimson Halo & Gothic Twin-Tail Clips", "#D62B44", 1),
                ("accent", "PS68 Charcoal Heart-Detonator Clasp & Rod Clip", "#2B2630", 2),
            ],
            "notes": (
                "Gehenna PS68 demolitions prankster kit for Mutsuki Asagi: playful devil-tail & diamond-bomb crimson halo (`H01`), "
                "sculpted explosive-satchel heart-detonator belt clasp (`H02`), and gothic bat-wing ribbon twin-tail hairpin pair (`H03`, `2x`)."
            ),
            "parts": [
                {
                    "id": "H01", "slug": "Floating_Devil_Tail_Diamond_Bomb_Halo", "qty": 1, "hero": True, "is_halo": True, "symmetric": False,
                    "zone": "Crown / Floating Geometric Halo (Mutsuki Crimson)",
                    "mount": "Bottom-integrated Ø3.25 mm clear acrylic rod_socket boss (mates with P01 headband clip)",
                    "plate_group": "main", "infill_override": "100%", "builder": build_c028_mutsuki_h01_halo,
                },
                {
                    "id": "H02", "slug": "Explosive_Satchel_Heart_Detonator_Clasp", "qty": 1, "hero": True, "symmetric": False,
                    "zone": "Satchel / Waist Heart-Bomb Detonator Belt Clasp",
                    "mount": "Dual 25 mm beveled strap slots + flush Ø8x2 mm rear magnet pocket (Z=0)",
                    "plate_group": "accent", "builder": build_c028_mutsuki_h02_heart_detonator_clasp,
                },
                {
                    "id": "H03", "slug": "Gothic_Ribbon_Twin_Tail_Hairpins", "qty": 2, "hero": True, "symmetric": True,
                    "zone": "Hair / Twin-Tail Gothic Bat-Wing Ribbon Hairpins",
                    "mount": "Flush Z=0 hidden rear hair-clip tunnel (fits 8 mm alligator/snap clip)",
                    "plate_group": "main", "builder": build_c028_mutsuki_h03_gothic_twintail_hairpin,
                },
                {
                    "id": "H04", "slug": "PS68_Explosive_Crate_Satchel_Plaque", "qty": 1, "hero": True, "symmetric": False,
                    "zone": "Satchel / Domed Cartoon Bomb & Spark-Fuse Emblem Plaque",
                    "mount": "Flush 32 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": build_c028_mutsuki_h04_explosive_satchel_plaque,
                },
                _p01_halo_clip_spec(),
                {
                    "id": "P02", "slug": "Mini_Spade_Tail_Bag_Charms", "qty": 2, "symmetric": False,
                    "zone": "Satchel / Hanging Devil-Spade Charms",
                    "mount": "Top jump-ring eyelet + flush Ø6x2 mm rear magnet pocket",
                    "plate_group": "main", "builder": build_c028_mutsuki_p02_spade_tail_charm,
                },
                {
                    "id": "P03", "slug": "PS68_Diamond_Skirt_Buttons", "qty": 6, "symmetric": True,
                    "zone": "Blazer & Pleated Skirt Waistband",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "accent", "builder": build_c028_mutsuki_p03_ps68_skirt_button,
                },
                {
                    "id": "P04", "slug": "Satchel_Bomb_Pin_Collar_Clips", "qty": 2, "symmetric": True,
                    "zone": "Collar / Grenade-Pin Accent Clips",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "main", "builder": build_c028_mutsuki_p04_bomb_pin_collar_clip,
                },
                {
                    "id": "P05", "slug": "Mutsuki_Devil_Spade_Satchel_Medallion", "qty": 1, "symmetric": True,
                    "zone": "Satchel Flap / Devil-Spade Diamond Medallion",
                    "mount": "Flush 30 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "accent", "builder": lambda: _make_char_medallion_p05(62.0, 66.0, "shield", "spade_crest", n_beads=6),
                },
                _p06_harness_buckle_spec("Mutsuki_Satchel_Cobra_Belt_Buckle", style="cobra", webbing_w=28.0, plate_group="accent"),
            ],
        },

        # --- C029 Haruka Igusa (Gehenna PS68) ---
        {
            "code": "C029", "slug": "Haruka", "name": "Haruka Igusa (Gehenna PS68)",
            "palette": ["#9A5EE0", "#2A2438"],
            "plate_groups": [
                ("main", "Thorn-Petal Violet Halo & Potted-Weed Brooch", "#9A5EE0", 1),
                ("accent", "PS68 Dark-Plum Chain Clasp, Links & Rod Clip", "#2A2438", 2),
            ],
            "notes": (
                "Gehenna PS68 kit for Haruka Igusa: delicate jagged thorn-petal purple Gehenna halo (`H01`), "
                "PS68 potted-weed & quilted frag-grenade lapel brooch (`H02`), and pleated-skirt gothic chain belt clasp (`H03`)."
            ),
            "parts": [
                {
                    "id": "H01", "slug": "Floating_Thorn_Petal_Purple_Halo", "qty": 1, "hero": True, "is_halo": True, "symmetric": True,
                    "zone": "Crown / Floating Geometric Halo (Haruka Violet)",
                    "mount": "Bottom-integrated Ø3.25 mm clear acrylic rod_socket boss (mates with P01 headband clip)",
                    "plate_group": "main", "infill_override": "100%", "builder": build_c029_haruka_h01_halo,
                },
                {
                    "id": "H02", "slug": "PS68_Potted_Weed_Grenade_Lapel_Brooch", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Lapel / Hat Potted-Weed & Frag-Grenade Crest Brooch",
                    "mount": "Flush 28 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": build_c029_haruka_h02_potted_weed_grenade_brooch,
                },
                {
                    "id": "H03", "slug": "Pleated_Skirt_Gothic_Chain_Belt_Clasp", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Waist / Pleated-Skirt Gothic Chain Belt Clasp",
                    "mount": "Dual 22 mm belt slots + twin chain eyelets + flush Ø8x2 mm rear magnet pocket (Z=0)",
                    "plate_group": "accent", "builder": build_c029_haruka_h03_gothic_chain_belt_clasp,
                },
                {
                    "id": "H04", "slug": "PS68_Briar_Rose_Holster_Belt_Plaque", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Hip / Gothic Briar-Rose & Vine Holster Shield Plaque",
                    "mount": "Dual 25 mm belt strap slots + flush Ø8x2 mm rear magnet pocket (Z=0)",
                    "plate_group": "main", "builder": build_c029_haruka_h04_briar_rose_belt_plaque,
                },
                _p01_halo_clip_spec(),
                {
                    "id": "P02", "slug": "Gothic_Thorn_Leaf_Hairpins", "qty": 2, "symmetric": True,
                    "zone": "Hair / Side Bangs Thorn-Leaf Hairpins",
                    "mount": "Flush Z=0 hidden rear hair-clip tunnel (0 supports)",
                    "plate_group": "main", "builder": build_c029_haruka_p02_thorn_leaf_hairpin,
                },
                {
                    "id": "P03", "slug": "PS68_Violet_Coat_Buttons", "qty": 6, "symmetric": True,
                    "zone": "Jacket Front & Cuffs",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "accent", "builder": build_c029_haruka_p03_violet_coat_button,
                },
                {
                    "id": "P04", "slug": "Skirt_Diamond_Chain_Links", "qty": 6, "symmetric": True,
                    "zone": "Skirt / Waist Hanging Gothic Chain",
                    "mount": "Closed monolithic beveled diamond chain links (ring/bail only)",
                    "plate_group": "accent", "builder": build_c029_haruka_p04_skirt_chain_link,
                },
                {
                    "id": "P05", "slug": "Gehenna_PS68_Thorned_Octagon_Seal", "qty": 1, "symmetric": True,
                    "zone": "Bag / Hat Dark-Plum 5-Point Thorn Seal Medallion",
                    "mount": "Flush 30 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "accent", "builder": lambda: _make_char_medallion_p05(62.0, 62.0, "oct", "thorn5", n_beads=8),
                },
                _p06_harness_buckle_spec("Haruka_Combat_Rig_Cobra_Buckle", style="cobra", webbing_w=28.0, plate_group="accent"),
            ],
        },

        # --- C030 Serika Kuromi & Ayane Okusora (Abydos Foreclosure Task Force) ---
        {
            "code": "C030", "slug": "Serika_Ayane", "name": "Serika Kuromi & Ayane Okusora (Abydos Foreclosure Task Force)",
            "palette": ["#EA4C56", "#2B3A52"],
            "plate_groups": [
                ("main", "Abydos Coral Halo, Ayane Glasses & Ramen Brooch", "#EA4C56", 1),
                ("accent", "Abydos Navy Uniform Hardware & Rod Clip", "#2B3A52", 2),
            ],
            "notes": (
                "Dual Abydos Foreclosure Task Force kit for Serika Kuromi & Ayane Okusora: Abydos twin-notched solar-ring halo (`H01`), "
                "**Ayane's curved adult-wearable round Abydos secretary glasses (`H02`, `IPD = 64 mm`, twin open circular lenses + 2 underside elastic bridges!)**, "
                "and Serika's Shiba-Seki ramen-bowl & sailor-ribbon collar brooch (`H03`)."
            ),
            "flagged": [
                {
                    "name": "Serika Plush Cat Ears", "print_qty": 2,
                    "ref_file": "01_serika_ayane_wiki_wiki_Serika_00.png", "crop_frac": (0.24, 0.03, 0.76, 0.23),
                    "reason": "Dark furred cat ears rising through Serika's twin-tail wig (faux-fur/textile craft; 0 Tripo).",
                },
            ],
            "parts": [
                {
                    "id": "H01", "slug": "Floating_Abydos_Twin_Notched_Solar_Halo", "qty": 1, "hero": True, "is_halo": True, "symmetric": True,
                    "zone": "Crown / Floating Geometric Halo (Abydos Coral-Red)",
                    "mount": "Bottom-integrated Ø3.25 mm clear acrylic rod_socket boss (mates with P01 headband clip)",
                    "plate_group": "main", "infill_override": "100%", "builder": build_c030_serika_ayane_h01_halo,
                },
                {
                    "id": "H02", "slug": "Ayane_Curved_Round_Secretary_Glasses", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True,
                    "zone": "Face / Ayane Curved Round Abydos Glasses (IPD 64 mm, Open Lenses)",
                    "mount": "2x hidden underside 10.4 mm pre-slotted temple elastic bridges",
                    "plate_group": "main", "builder": build_c030_serika_ayane_h02_ayane_curved_round_glasses,
                },
                {
                    "id": "H03", "slug": "ShibaSeki_Ramen_Bowl_Collar_Brooch", "qty": 1, "hero": True, "symmetric": False,
                    "zone": "Collar / Serika Shiba-Seki Ramen & Abydos Ribbon Brooch",
                    "mount": "Flush 28 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": build_c030_serika_ayane_h03_shibaseki_ramen_brooch,
                },
                {
                    "id": "H04", "slug": "Abydos_Foreclosure_TaskForce_Crest_Plaque", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Satchel / Grand Abydos Pyramid & 6-Ray Star Crest Plaque",
                    "mount": "Flush 32 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "accent", "builder": build_c030_serika_ayane_h04_abydos_taskforce_crest,
                },
                _p01_halo_clip_spec(),
                {
                    "id": "P02", "slug": "Abydos_Sailor_Collar_Chevron_Clips", "qty": 2, "symmetric": True,
                    "zone": "Uniform Sailor Collar Tips",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "accent", "builder": build_c030_serika_ayane_p02_sailor_collar_clip,
                },
                {
                    "id": "P03", "slug": "ShibaSeki_Ramen_Ticket_Keyfob", "qty": 1, "symmetric": True,
                    "zone": "Bag / Apron Shiba-Seki VIP Ticket Keychain",
                    "mount": "Reinforced top Ø4.8 mm keyring bail (ring/bail only)",
                    "plate_group": "main", "builder": build_c030_serika_ayane_p03_shibaseki_ticket_fob,
                },
                {
                    "id": "P04", "slug": "Abydos_Foreclosure_Blazer_Buttons", "qty": 6, "symmetric": True,
                    "zone": "Blazer Front & Cuffs",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "accent", "builder": build_c030_serika_ayane_p04_abydos_blazer_button,
                },
                {
                    "id": "P05", "slug": "Abydos_TaskForce_Chevron_Bag_Shield", "qty": 1, "symmetric": True,
                    "zone": "School Bag / Desert-Chevron Abydos Shield Badge",
                    "mount": "Flush 30 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "accent", "builder": lambda: _make_char_medallion_p05(64.0, 68.0, "shield", "abydos_chev", n_beads=6),
                },
                _p06_harness_buckle_spec("Abydos_Satchel_Quick_Release_Buckle", style="side_release", webbing_w=28.0, plate_group="accent"),
            ],
        },

        # --- C031 Nonomi Izayoi (Abydos Foreclosure Task Force) ---
        {
            "code": "C031", "slug": "Nonomi", "name": "Nonomi Izayoi (Abydos Foreclosure Task Force)",
            "palette": ["#EFC750", "#386858"],
            "plate_groups": [
                ("main", "Golden Sun-Ribbon Halo, VIP Card & Cape Clasp", "#EFC750", 1),
                ("accent", "Abydos Emerald Accent Hardware & Rod Clip", "#386858", 2),
            ],
            "notes": (
                "Abydos Foreclosure Task Force kit for Nonomi Izayoi: bright golden twin-loop sun-ribbon halo (`H01`), "
                "Abydos golden VIP credit-card & sun-bow chest brooch (`H02`), and curved pleated-cape gold shoulder clasp (`H03`)."
            ),
            "parts": [
                {
                    "id": "H01", "slug": "Floating_Golden_Twin_Loop_Sun_Ribbon_Halo", "qty": 1, "hero": True, "is_halo": True, "symmetric": True,
                    "zone": "Crown / Floating Geometric Halo (Nonomi Sun Gold)",
                    "mount": "Bottom-integrated Ø3.25 mm clear acrylic rod_socket boss (mates with P01 headband clip)",
                    "plate_group": "main", "infill_override": "100%", "builder": build_c031_nonomi_h01_halo,
                },
                {
                    "id": "H02", "slug": "Abydos_Golden_Credit_Card_SunBow_Brooch", "qty": 1, "hero": True, "symmetric": False,
                    "zone": "Chest / VIP Golden Credit-Card & Sun-Bow Ribbon Brooch",
                    "mount": "Flush 30 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": build_c031_nonomi_h02_gold_card_sunbow_brooch,
                },
                {
                    "id": "H03", "slug": "Curved_Pleated_Cape_Gold_Shoulder_Clasp", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True,
                    "zone": "Shoulders / Contoured Pleated-Cape Gold Fan Clasp",
                    "mount": "2x hidden underside 16 mm pre-slotted cape-strap bridges",
                    "plate_group": "main", "builder": build_c031_nonomi_h03_curved_pleated_shoulder_clasp,
                },
                {
                    "id": "H04", "slug": "Abydos_Golden_Minigun_Sun_Crest_Plaque", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Bag / 6-Barrel Gatling Rosette & Sun-Crest Plaque",
                    "mount": "Flush 32 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": build_c031_nonomi_h04_minigun_suncrest_plaque,
                },
                _p01_halo_clip_spec(),
                {
                    "id": "P02", "slug": "Abydos_Sun_Ribbon_Hairclips", "qty": 2, "symmetric": True,
                    "zone": "Hair / Side Bangs Golden Sun-Wave Clips",
                    "mount": "Flush Z=0 hidden rear hair-clip tunnel (0 supports)",
                    "plate_group": "main", "builder": build_c031_nonomi_p02_sun_ribbon_hairclip,
                },
                {
                    "id": "P03", "slug": "Golden_Cape_Pearl_Ring_Buttons", "qty": 6, "symmetric": True,
                    "zone": "Cape & Cardigan Buttons",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "main", "builder": build_c031_nonomi_p03_cape_pearl_button,
                },
                {
                    "id": "P04", "slug": "VIP_Satchel_Gold_Star_Buckle", "qty": 1, "symmetric": True,
                    "zone": "Satchel / Waist Belt Oval Star Buckle",
                    "mount": "Dual 25 mm beveled webbing strap pass-through slots (slip-on)",
                    "plate_group": "accent", "builder": build_c031_nonomi_p04_vip_gold_star_buckle,
                },
                {
                    "id": "P05", "slug": "Nonomi_VIP_Sunburst_Bag_Medallion", "qty": 1, "symmetric": True,
                    "zone": "Cape / Satchel 12-Ray Golden Sunburst Medallion",
                    "mount": "Flush 30 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": lambda: _make_char_medallion_p05(64.0, 64.0, "scallop12", "sun6", n_beads=12),
                },
                _p06_harness_buckle_spec("Nonomi_Heavy_Harness_Cobra_Buckle", style="cobra", webbing_w=30.0, plate_group="accent"),
            ],
        },

        # --- C032 Shun Sunohara (Shanhaijing Plum Blossom Garden) ---
        {
            "code": "C032", "slug": "Shun", "name": "Shun Sunohara (Shanhaijing Plum Blossom Garden)",
            "palette": ["#3CB37C", "#25302E"],
            "plate_groups": [
                ("main", "Emerald-Jade Plum Halo, Comb & Frog-Knot Medallion", "#3CB37C", 1),
                ("accent", "Shanhaijing Obsidian Hardware & Rod Clip", "#25302E", 2),
            ],
            "notes": (
                "Shanhaijing Plum Blossom Garden instructor kit for Shun Sunohara: ornate emerald-jade plum-blossom filigree halo (`H01`), "
                "carved jade cloud-comb hairpin (`H02`), and imperial Shanhaijing braided Pan-Chang frog-knot waist medallion (`H03`)."
            ),
            "parts": [
                {
                    "id": "H01", "slug": "Floating_Emerald_Plum_Blossom_Filigree_Halo", "qty": 1, "hero": True, "is_halo": True, "symmetric": True,
                    "zone": "Crown / Floating Geometric Halo (Shanhaijing Emerald Jade)",
                    "mount": "Bottom-integrated Ø3.25 mm clear acrylic rod_socket boss (mates with P01 headband clip)",
                    "plate_group": "main", "infill_override": "100%", "builder": build_c032_shun_h01_halo,
                },
                {
                    "id": "H02", "slug": "Carved_Jade_Cloud_Comb_Hairpin", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Hair / Carved Shanhaijing Jade Cloud-Comb Hairpiece",
                    "mount": "9 sculpted comb teeth + flush Z=0 hidden rear hair-clip tunnel",
                    "plate_group": "main", "builder": build_c032_shun_h02_jade_cloud_comb,
                },
                {
                    "id": "H03", "slug": "Shanhaijing_Braided_Frog_Knot_Medallion", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Waist / Imperial Braided Pan-Chang Frog-Knot Medallion",
                    "mount": "Twin tassel eyelets + flush 30 mm brooch pin bay + Ø8x2 mm magnet (Z=0)",
                    "plate_group": "main", "builder": build_c032_shun_h03_braided_frog_knot_medallion,
                },
                {
                    "id": "H04", "slug": "Plum_Blossom_Imperial_Jade_Yupei_Plaque", "qty": 1, "hero": True, "symmetric": False,
                    "zone": "Waist Sash / Carved Shanhaijing Imperial Jade Yupei Pendant",
                    "mount": "Top/bottom tassel eyelets + flush 30 mm brooch bay + Ø8x2 mm magnet (Z=0)",
                    "plate_group": "main", "builder": build_c032_shun_h04_imperial_yupei_plaque,
                },
                _p01_halo_clip_spec(),
                {
                    "id": "P02", "slug": "Plum_Blossom_Jade_Hair_Studs", "qty": 4, "symmetric": True,
                    "zone": "Hair / Cheongsam Collar Plum Blossom Studs",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "main", "builder": build_c032_shun_p02_plum_blossom_hair_stud,
                },
                {
                    "id": "P03", "slug": "Shanhaijing_Ruyi_Frog_Toggle_Buttons", "qty": 4, "symmetric": True,
                    "zone": "Dress Front Traditional Braided Frog Closures",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "accent", "builder": build_c032_shun_p03_ruyi_frog_toggle,
                },
                {
                    "id": "P04", "slug": "Carved_Jade_Cloud_Tassel_Drops", "qty": 2, "symmetric": True,
                    "zone": "Waist Medallion / Comb Hanging Jade Drops",
                    "mount": "Top & bottom jump-ring eyelets + flush Ø6x2 mm rear magnet pocket",
                    "plate_group": "main", "builder": build_c032_shun_p04_jade_cloud_tassel_drop,
                },
                {
                    "id": "P05", "slug": "Shanhaijing_Octagonal_Plum_Seal", "qty": 1, "symmetric": True,
                    "zone": "Sash / Carved Jade 5-Petal Plum Seal Medallion",
                    "mount": "Flush 30 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "accent", "builder": lambda: _make_char_medallion_p05(64.0, 64.0, "oct", "plum5", n_beads=8),
                },
                _p06_harness_buckle_spec("Shanhaijing_Sash_Hex_Strap_Buckle", style="hex_clasp", webbing_w=28.0, plate_group="accent"),
            ],
        },
    ]


# ===========================================================================
# 19. Cross-Series SHA-256 Audit & 1280px Heroes Verification Collage
# ===========================================================================
def audit_unflagged_duplicate_shas(series_root: Path) -> list[dict[str, Any]]:
    """Verify ZERO unflagged duplicate STL SHA-256 hashes across ALL C001-C032 folders!"""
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
            if not sp.exists():
                continue
            sha = hashlib.sha256(sp.read_bytes()).hexdigest()
            sha_map.setdefault(sha, []).append({
                "char": cdir.name, "id": p["id"], "file": p["file"],
            })
    dups = []
    for sha, items in sha_map.items():
        chars = {it["char"] for it in items}
        if len(chars) >= 2:
            dups.append({"sha256": sha[:16], "matches": items})
    return dups


def build_b2_heroes_collages(series_root: Path, out_dir: Path | None = None) -> list[Path]:
    """Stitch all 16 Batch 2 `05_MW_106_C017..C032_Bespoke_Heroes_Proof.png` into compact 1280px JPEG collages."""
    out_base = out_dir or Path(tempfile.gettempdir())
    proofs: list[tuple[str, Path]] = []
    target_codes = {f"C{i:03d}" for i in range(17, 33)}
    for cdir in sorted(series_root.glob("C*")):
        code = cdir.name.split("_", 1)[0]
        if code not in target_codes:
            continue
        p_dir = cdir / "07_Real_Print_Photos"
        if not p_dir.exists():
            continue
        matches = sorted(p_dir.glob("05_MW_106_C*_Bespoke_Heroes_Proof.png"))
        if matches:
            proofs.append((cdir.name.replace("_Accessories", ""), matches[0]))

    if not proofs:
        print("[COLLAGE WARN] No Batch 2 05_MW_106_C017..C032_Bespoke_Heroes_Proof.png files found.")
        return []

    saved: list[Path] = []

    def _stitch(subset: list[tuple[str, Path]], cols: int, out_path: Path, title: str) -> None:
        tw = 1280 // cols
        th = int(tw * 0.62)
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
        print(f"  [COLLAGE] Saved {out_path} ({canvas.width}x{canvas.height}px, {len(subset)} chars)", flush=True)

    _stitch(proofs, cols=4, out_path=out_base / "mw106_b2_heroes_collage.jpg",
            title=f"MW_106 Blue Archive Batch 2 — All {len(proofs)} Bespoke Hero Proofs (C017-C032)")
    mid = (len(proofs) + 1) // 2
    if len(proofs) > 4:
        _stitch(proofs[:mid], cols=2, out_path=out_base / "mw106_b2_heroes_collage_1.jpg",
                title="MW_106 Blue Archive Batch 2 — Bespoke Hero Proofs Part 1 (C017-C024)")
        _stitch(proofs[mid:], cols=2, out_path=out_base / "mw106_b2_heroes_collage_2.jpg",
                title="MW_106 Blue Archive Batch 2 — Bespoke Hero Proofs Part 2 (C025-C032)")
    return saved


def _run_fast_ram_geo_selftest(specs: list[dict[str, Any]]) -> None:
    """Fast in-RAM pre-flight geometry QA (manifold, 1-island, tris, uniq_normals, XY/Z, symmetry)."""
    import trimesh
    from scipy.spatial import cKDTree

    fails: list[str] = []
    tot = 0
    for spec in specs:
        code = spec["code"]
        for p in spec["parts"]:
            tot += 1
            uid = p["id"]
            is_hero = bool(p.get("hero", False)) or uid.startswith("H")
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
            err = []
            if st != mf.Error.NoError:
                err.append(f"status={st}")
            if isl != int(p.get("islands", 1)):
                err.append(f"islands={isl}")
            if abs(bb[2]) > 0.05:
                err.append(f"min_z={bb[2]:.3f}")
            if max(dx, dy) > 224.5:
                err.append(f"XY={dx:.1f}x{dy:.1f}>224")
            if is_hero:
                if tris < 2000:
                    err.append(f"tris={tris}<2000")
                if uniq_n < 600 and tpf > 12.0:
                    err.append(f"uniq_n={uniq_n}<600,tpf={tpf:.1f}")
            if p.get("symmetric"):
                vs = np.asarray(tm.vertices, dtype=np.float64)
                tree = cKDTree(vs)
                samp = vs[::max(1, len(vs) // 3000)].copy()
                samp[:, 0] = -samp[:, 0]
                d_sym = float(np.mean(tree.query(samp, k=1)[0]))
                if d_sym > 0.35:
                    err.append(f"sym={d_sym:.3f}>0.35")
            status_tag = "FAIL" if err else "OK"
            if err:
                fails.append(f"{code}-{uid} ({p['slug']}): {', '.join(err)}")
            print(
                f"  [{status_tag:4s}] {code}-{uid:3s} {p['slug'][:34]:34s} | "
                f"{dx:5.1f}x{dy:5.1f}x{dz:4.1f} | {tris:6,d}t | un={uniq_n:5d} | tpf={tpf:4.1f} | isl={isl}"
                + (f" -> {', '.join(err)}" if err else ""),
                flush=True,
            )
    print(f"\nRAM GEO SELFTEST: {tot - len(fails)}/{tot} PASSED, {len(fails)} FAILED", flush=True)
    if fails:
        raise RuntimeError("RAM GEO SELFTEST FAILURES:\n  " + "\n  ".join(fails))


# ===========================================================================
# 20. CLI Entrypoint
# ===========================================================================
def main() -> None:
    parser = argparse.ArgumentParser(description="MW_106 Blue Archive Batch 2 (C017-C032) Parametric Halo & Hardware Factory")
    parser.add_argument("--pull-refs-only", action="store_true", help="Only pull canonical references & proof sheet")
    parser.add_argument("--skip-refs", action="store_true", help="Skip pulling references (assume already present)")
    parser.add_argument("--only", nargs="+", default=None, help="Only process specific character codes (e.g. C017 C024)")
    parser.add_argument("--no-blender", action="store_true", help="Skip Blender 5.2 studio renders")
    parser.add_argument("--collage-only", action="store_true", help="Only build 1280px heroes verification collages")
    parser.add_argument("--test-geo-only", action="store_true", help="Fast in-RAM geometry pre-flight QA across specs")
    args = parser.parse_args()

    t_start = time.time()
    series_root = get_series_root(SERIES_CODE)
    only_set = {c.strip().upper() for c in args.only} if args.only else None

    if args.collage_only:
        build_b2_heroes_collages(series_root)
        return

    specs = get_mw106_b2_character_specs()
    if only_set:
        specs = [s for s in specs if s["code"].upper() in only_set]

    if args.test_geo_only:
        _run_fast_ram_geo_selftest(specs)
        return

    # Step 1: Canonical Reference Pull
    if not args.skip_refs:
        queries = get_mw106_b2_ref_queries()
        if only_set:
            queries = [q for q in queries if q.code.upper() in only_set]
        proof_path = Path(tempfile.gettempdir()) / "mw106_b2_refs_proof.png"
        print(f"\n[STEP 1] Pulling canonical Blue Archive Batch 2 references for {len(queries)} characters...", flush=True)
        ref_res = pull_series_references(SERIES_CODE, queries, proof_out=proof_path, max_imgs_per_char=5)
        n_ok = sum(1 for r in ref_res.values() if r["status"] == "FOUND")
        n_miss = sum(1 for r in ref_res.values() if r["status"] != "FOUND")
        print(f"[REFS SUMMARY] {n_ok} FOUND, {n_miss} SKIPPED | Proof: {proof_path}", flush=True)
        if args.pull_refs_only:
            return

    # Step 2: Build All 16 Batch 2 Character Kits (strict_qa=True)
    summaries: list[dict[str, Any]] = []
    skipped: list[str] = []
    for spec in specs:
        cdir = series_root / f"{spec['code']}_{spec['slug']}_Accessories"
        if not (cdir / "01_Reference_Photos").exists():
            print(f"[SKIP] {SERIES_CODE}-{spec['code']} {spec['slug']}: missing 01_Reference_Photos/", flush=True)
            skipped.append(f"{spec['code']} {spec['slug']}")
            continue
        man = run_series_character_build(
            SERIES_CODE,
            spec,
            render_blender=not args.no_blender,
            write_listing=True,
            strict_qa=True,
            rebuild_series_index_after=False,
        )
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

    # Step 3: Cross-Series Distinctness Audit (ALL 32 Characters C001-C032) + SHA Duplicate Audit + Series Index Rebuild
    dist = audit_series_distinctness(series_root)
    print(
        f"\n[DISTINCTNESS AUDIT] passed={dist['passed']} | chars={dist['characters_scanned']} | "
        f"heroes={dist['heroes_scanned']} | duplicates={len(dist['duplicates'])}",
        flush=True,
    )
    if not dist["passed"]:
        raise RuntimeError(f"Duplicate hero detected across MW_106: {json.dumps(dist['duplicates'], indent=2)}")

    dup_shas = audit_unflagged_duplicate_shas(series_root)
    print(f"[SHA-256 AUDIT] Unflagged duplicate non-shared STL SHAs across MW_106 = {len(dup_shas)}", flush=True)
    if dup_shas:
        raise RuntimeError(f"Unflagged duplicate STL SHAs detected across MW_106: {json.dumps(dup_shas, indent=2)}")

    idx_path = rebuild_series_index(SERIES_CODE)
    print(f"[SERIES INDEX] Rebuilt {idx_path}", flush=True)

    # Step 4: Stitch Compact 1280px Heroes Verification Collages
    if not args.no_blender:
        build_b2_heroes_collages(series_root)

    # Print clean summary table
    print(f"\n{'='*98}")
    print(f"MW_106 BLUE ARCHIVE BATCH 2 COMPLETE in {time.time() - t_start:.1f}s | Completed={len(summaries)} | Skipped={len(skipped)}")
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
