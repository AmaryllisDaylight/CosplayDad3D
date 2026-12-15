#!/usr/bin/env python3
"""
MW_101 Honkai: Star Rail — Batch 4 (C037–C048, 12 MORE Popular HSR Characters)
==============================================================================
Wave 5 Worker 5D museum-grade zero-Tripo procedural cosplay accessory kits
for `@CosplayDad3D` (`manifold3d` + `build123d` + `scipy` + `numpy`).

Strict Zero-Collision Boundaries:
  - Builds ONLY `C037`–`C048` inside `MW_101_Honkai_Star_Rail_Accessories`.
  - Never modifies `C001`–`C036`, `MW_100`, any `MW_XXAL_*` folder, or shared
    Phase 1 modules (`cosplay_series_engine.py`, `cosplay_ref_puller.py`, etc.).
  - Zero `refine_to_length()` flat-face subdivision padding on heroes; every
    Hero achieves `>= 2,000` genuine tris + `uniq_normals >= 600` (or `t/f<=10`)
    via C^2 spline ribbons, fluted rings, cupped petals/wings, revolved bells/
    cylinders, pierced openwork, deep paint V-grooves, and 2-axis curvature.
  - Full 48-character (`C001`–`C048`) 2D XY silhouette IoU (< 0.72 inter, < 0.65
    intra) + 3D Chamfer separation + zero cross-character STL SHA-256 duplicates.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import io
import json
import math
import re
import shutil
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

import build123d as bd
import manifold3d as mf
import numpy as np
from PIL import Image, ImageDraw
from scipy.spatial import cKDTree
import trimesh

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
    _offset_polygon_inward,
    _subdivide_polygon,
    build_laurel_leaf_blade,
)
from cosplay_ref_puller import (
    HTTP_HEADERS,
    MIN_IMAGE_BYTES,
    MIN_IMAGE_DIM,
    WIKI_HEADERS,
    CharacterRefQuery,
    fetch_shopify_collection_catalog,
    fetch_wiki_canonical_images,
    score_and_filter_product,
)
from cosplay_series_engine import (
    STAGE_DIRS,
    assert_writable_series_path,
    atomic_write_text,
    audit_character_pack,
    audit_series_distinctness,
    build123d_to_manifold,
    get_series_config,
    get_series_root,
    rebuild_series_index,
    run_series_character_build,
)
from cosplay_techwear_and_tactical_primitives import (
    _beveled_poly,
    _beveled_slot_cutter,
    _chamfered_box,
    _gear_polygon,
    _hex_bolt_boss,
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


# ---------------------------------------------------------------------------
# 0. Shared High-Resolution Sculpting Primitives (Batch 4)
# ---------------------------------------------------------------------------
def _regular_poly(
    n: int, rx: float, ry: float | None = None, phase_deg: float = 0.0, cx: float = 0.0, cy: float = 0.0
) -> np.ndarray:
    ry_v = rx if ry is None else float(ry)
    ang = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False) + math.radians(phase_deg)
    return _ensure_ccw(np.column_stack([cx + rx * np.cos(ang), cy + ry_v * np.sin(ang)]))


def _rounded_rect_poly(w: float, h: float, r: float, n_corner: int = 6, cx: float = 0.0, cy: float = 0.0) -> np.ndarray:
    hw, hh = 0.5 * w, 0.5 * h
    rc = min(r, hw * 0.45, hh * 0.45)
    pts = []
    corners = [
        (hw - rc, hh - rc, 0.0, 0.5 * math.pi),
        (-hw + rc, hh - rc, 0.5 * math.pi, math.pi),
        (-hw + rc, -hh + rc, math.pi, 1.5 * math.pi),
        (hw - rc, -hh + rc, 1.5 * math.pi, 2.0 * math.pi),
    ]
    for ccx, ccy, a0, a1 in corners:
        for a in np.linspace(a0, a1, n_corner, endpoint=False):
            pts.append((cx + ccx + rc * math.cos(a), cy + ccy + rc * math.sin(a)))
    return _ensure_ccw(np.asarray(pts, dtype=np.float64))


def _ribbon_from_centerline(
    pts_xy: list[tuple[float, float]] | np.ndarray,
    half_widths: list[float] | np.ndarray | float,
    profile_fn,
    n_s: int = 72,
    n_u: int = 24,
    z_base: float = -1.2,
    min_tip_w_mm: float = 0.9,
    name: str = "b4_ribbon",
) -> mf.Manifold:
    """Build a C^2 sculpted ribbon directly from centerline + per-station half-widths."""
    P = np.asarray(pts_xy, dtype=np.float64)
    N = len(P)
    hw = np.full(N, float(half_widths)) if np.ndim(half_widths) == 0 else np.asarray(half_widths, dtype=np.float64)
    L_pts = np.zeros_like(P)
    R_pts = np.zeros_like(P)
    for i in range(N):
        t = (P[1] - P[0]) if i == 0 else ((P[-1] - P[-2]) if i == N - 1 else (P[i + 1] - P[i - 1]))
        ln = max(float(np.hypot(t[0], t[1])), 1e-9)
        nx, ny = -t[1] / ln, t[0] / ln
        L_pts[i] = [P[i, 0] + hw[i] * nx, P[i, 1] + hw[i] * ny]
        R_pts[i] = [P[i, 0] - hw[i] * nx, P[i, 1] - hw[i] * ny]
    return clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            L_pts, R_pts, profile_fn,
            n_s=n_s, n_u=n_u, z_base=z_base, min_tip_w_mm=min_tip_w_mm, name=name,
        )
    )


def _sculpted_petal(
    length: float,
    width: float,
    z_foot: float = 1.6,
    z_peak: float = 6.4,
    cup_dip: float = 0.14,
    notch_tip: bool = False,
    n_s: int = 36,
    n_u: int = 18,
    z_bottom: float = 0.0,
) -> mf.Manifold:
    """Sculpted cupped rose/lotus/feather petal pointing along +Y from Y=0 to Y=length."""
    s_c = np.array([0.0, 0.16, 0.38, 0.62, 0.84, 0.96, 1.0])
    wf = (
        np.array([0.24, 0.72, 1.00, 0.96, 0.70, 0.36, 0.16])
        if notch_tip
        else np.array([0.22, 0.72, 1.00, 0.88, 0.56, 0.24, 0.08])
    )
    hw = 0.5 * width
    L_p = np.column_stack([-hw * wf, s_c * length])
    R_p = np.column_stack([hw * wf, s_c * length])

    def _prof(s: float, u: np.ndarray, w_mm: float) -> np.ndarray:
        env = (0.86 + 0.14 * math.sin(min(s * 1.15, 1.0) * math.pi * 0.85)) * (1.0 - 0.18 * (s ** 1.8))
        d = np.abs(2.0 * u - 1.0)
        arch = np.power(np.maximum(0.0, 1.0 - d * d), 0.52)
        rim = 0.42 * np.exp(-np.power((d - 0.78) / 0.16, 2.0))
        bowl = -cup_dip * np.exp(-np.power(d / 0.42, 2.0)) * math.sin(s * math.pi)
        keel = (0.36 if cup_dip <= 0.02 else 0.14) * np.exp(-np.power(d / 0.24, 1.8))
        h_raw = np.maximum(0.0, 0.74 * arch + keel + rim + bowl)
        h_max = max(float(np.max(h_raw)), 1e-6)
        h = np.clip(h_raw / h_max, 0.0, 1.0)
        return z_foot + (z_peak - z_foot) * env * h

    zb_build = z_bottom - 1.0 if z_bottom > 0.0 else -1.0
    sol = build_sculpted_ribbon_mm(L_p, R_p, _prof, n_s=n_s, n_u=n_u, z_base=zb_build, min_tip_w_mm=1.0, name="petal")
    if z_bottom > 0.0:
        return clip_flat_back(sol, z_min=z_bottom)
    return clip_flat_back_mm(sol)


def _sculpted_feather(
    length: float,
    width: float,
    bend_x: float = 4.0,
    z_foot: float = 1.8,
    z_peak: float = 7.4,
    n_s: int = 44,
    n_u: int = 20,
) -> mf.Manifold:
    """Curved sweeping avian/raptor/angel feather with raised central rachis keel."""
    s_c = np.linspace(0.0, 1.0, 7)
    xs = bend_x * (s_c ** 1.65)
    ys = length * s_c
    hws = 0.5 * width * np.array([0.32, 0.86, 1.00, 0.92, 0.72, 0.40, 0.12])
    pts = np.column_stack([xs, ys])
    return _ribbon_from_centerline(
        pts, hws,
        prof_baroque_keel(
            z_foot=z_foot,
            z_peak_fn=lambda s: z_peak * (0.85 + 0.20 * math.sin(s * math.pi)) * (1.0 - 0.25 * (s ** 2)),
            sharpness=0.62,
        ),
        n_s=n_s, n_u=n_u, min_tip_w_mm=1.1, name="feather",
    )


def _beveled_ring_ribbon(
    rx_in: float, ry_in: float, rx_out: float, ry_out: float,
    z_foot: float = 2.0, z_rim: float = 7.0, z_floor: float = 5.0, n_seg: int = 72,
    cx: float = 0.0, cy: float = 0.0, name: str = "ring_rib",
) -> mf.Manifold:
    """Seamless closed concave-fluted oval or circular ring ribbon."""
    ang = np.linspace(0.0, 2.0 * math.pi, n_seg, endpoint=False)
    ca, sa = np.cos(ang), np.sin(ang)
    inner = np.column_stack([cx + rx_in * ca, cy + ry_in * sa])
    outer = np.column_stack([cx + rx_out * ca, cy + ry_out * sa])
    return clip_flat_back_mm(
        build_closed_ring_ribbon_mm(
            inner, outer,
            prof_concave_fluted_band(z_foot=z_foot, z_rim_in=z_rim, z_rim_out=z_rim + 0.25, z_floor=z_floor),
            n_u=22, z_base=-1.0, name=name,
        )
    )


def _sculpted_cloud_curl(
    cx: float, cy: float, scale: float = 1.0, flip_x: bool = False, z_foot: float = 2.0, z_peak: float = 6.8
) -> mf.Manifold:
    """Xianzhou auspicious ruyi cloud-scroll spiral using a C^2 ribbon + domed spiral eye."""
    pts = [
        (0.0, 0.0), (8.5, 2.5), (15.5, 9.0), (14.0, 17.0), (6.5, 19.5), (1.0, 15.0), (4.5, 10.2),
    ]
    hws = [3.0, 3.3, 3.2, 2.8, 2.5, 2.2, 1.9]
    arr = np.asarray(pts, dtype=np.float64) * scale
    if flip_x:
        arr[:, 0] = -arr[:, 0]
    arr[:, 0] += cx
    arr[:, 1] += cy
    rib = _ribbon_from_centerline(
        arr, [w * scale for w in hws],
        prof_concave_fluted_band(z_foot=z_foot, z_rim_in=z_peak, z_rim_out=z_peak + 0.3, z_floor=z_peak - 1.5),
        n_s=48, n_u=18, name="cloud_curl",
    )
    eye_x = cx + (-5.8 if flip_x else 5.8) * scale
    eye_y = cy + 12.2 * scale
    bead = make_domed_bead_mm(
        eye_x, eye_y, 2.6 * scale, 2.6 * scale,
        z_base=0.0, z_foot=z_foot + 1.0, z_peak=z_peak + 0.8, n_ang=20, n_rad=7,
    )
    return rib + bead


def _sculpted_half_cylinder_tube(
    cx: float, cy_bot: float, length: float, radius: float,
    z_foot: float = 1.8, z_peak: float = 9.0, n_s: int = 36, n_u: int = 22,
    collar_fracs: tuple[float, ...] = (0.14, 0.86), collar_add: float = 1.1,
    rot_deg: float = 0.0, name: str = "half_cyl",
) -> mf.Manifold:
    """High-res sculpted half-barrel tube (for pistons, firecrackers, key shafts, bell tubes)."""
    s_c = np.linspace(0.0, 1.0, 9)
    L_p = np.column_stack([np.full_like(s_c, -radius), s_c * length])
    R_p = np.column_stack([np.full_like(s_c, radius), s_c * length])

    def _prof(s: float, u: np.ndarray, w_mm: float) -> np.ndarray:
        d = 2.0 * u - 1.0
        arch = np.sqrt(np.maximum(0.0, 1.0 - np.clip(d * d, 0.0, 0.999)))
        band = 0.0
        for cf in collar_fracs:
            band += collar_add * math.exp(-((s - cf) / 0.055) ** 2)
        return z_foot + (z_peak - z_foot + band) * arch

    sol = clip_flat_back_mm(
        build_sculpted_ribbon_mm(L_p, R_p, _prof, n_s=n_s, n_u=n_u, z_base=-1.0, min_tip_w_mm=1.2, name=name)
    )
    if abs(rot_deg) > 1e-6:
        sol = sol.rotate([0.0, 0.0, rot_deg])
    return sol.translate([cx, cy_bot, 0.0])


def _sculpted_bell(
    cx: float, cy: float, r_top: float = 5.5, r_mouth: float = 11.5, h_len: float = 18.0,
    z_foot: float = 1.8, z_peak: float = 9.2, n_s: int = 34, n_u: int = 20, name: str = "bell",
) -> mf.Manifold:
    """Sculpted fluted chime/temple bell hanging down from (cx, cy) along -Y."""
    s_c = np.array([0.0, 0.14, 0.35, 0.62, 0.85, 0.95, 1.0])
    rw = np.array([
        r_top * 0.65, r_top, r_top * 1.15, 0.5 * (r_top + r_mouth), r_mouth * 0.92, r_mouth * 1.05, r_mouth * 0.96
    ])
    L_p = np.column_stack([-rw, -s_c * h_len])
    R_p = np.column_stack([rw, -s_c * h_len])

    def _prof(s: float, u: np.ndarray, w_mm: float) -> np.ndarray:
        d = 2.0 * u - 1.0
        arch = np.sqrt(np.maximum(0.0, 1.0 - np.clip(d * d, 0.0, 0.998)))
        lip = 1.0 * math.exp(-((s - 0.92) / 0.07) ** 2) + 0.7 * math.exp(-((s - 0.18) / 0.08) ** 2)
        flute = -0.35 * np.cos(d * 3.0 * math.pi) * math.sin(s * math.pi)
        return z_foot + (z_peak - z_foot + lip + flute) * arch

    body = clip_flat_back_mm(
        build_sculpted_ribbon_mm(L_p, R_p, _prof, n_s=n_s, n_u=n_u, z_base=-1.0, min_tip_w_mm=1.2, name=name)
    )
    clapper = make_domed_bead_mm(0.0, -h_len - 1.2, 3.0, 3.2, z_base=0.0, z_foot=2.2, z_peak=6.6, n_ang=20, n_rad=7)
    crown = make_domed_bead_mm(0.0, 0.8, r_top * 0.65, 3.2, z_base=0.0, z_foot=2.4, z_peak=7.0, n_ang=20, n_rad=7)
    return (body + clapper + crown).translate([cx, cy, 0.0])


def _wrap_with_clean_bridges(
    m_flat: mf.Manifold,
    r_horiz: float,
    r_vert: float | None,
    bridge_specs: list[tuple[float, float, float, float, float, str]],
    max_edge_mm: float = 1.8,
    base_embed: float = 1.4,
) -> mf.Manifold:
    """Attach sleek zero-breakthrough underside bridges and wrap via MW_99 orthonormal parallel frame."""
    brs = [
        _make_clean_underside_bridge(cx, cy, tw, th, ln, ax, base_embed=base_embed)
        for (cx, cy, tw, th, ln, ax) in bridge_specs
    ]
    combined = union_all([m_flat] + brs)
    return apply_mw99_dome_wrap(combined, r_horiz=r_horiz, r_vert=r_vert, bridges=None, max_edge_mm=max_edge_mm)


# ---------------------------------------------------------------------------
# 1. Canonical Reference Queries & Hygiene-Enforced Puller (C037–C048)
# ---------------------------------------------------------------------------
REF_URL_DENY_TOKENS: tuple[str, ...] = (
    "nrsrssr",
    "rsrssr",
    "size_chart",
    "sizechart",
    "673e47920eb040bbcd6fb9f1e04f3ab8",
    "f73b87a4c65dd96e1bdaacfee1fa040c",
)

REF_QUERIES: list[CharacterRefQuery] = [
    CharacterRefQuery(
        code="C037",
        slug="Tribbie",
        name="Tribbie (Amphoreus — Demigod of Passage)",
        search_terms=["tribbie_canonical_wiki"],
        extra_deny=["shoes", "wig", "doujin"],
        wiki_titles=[
            "File:Character Tribbie Splash Art.png",
            "File:Character Tribbie Game.png",
            "File:Character Tribbie Introduction.png",
            "File:Character Tribbie Portrait.png",
        ],
    ),
    CharacterRefQuery(
        code="C038",
        slug="Argenti",
        name="Argenti (Knights of Beauty — Idrila)",
        search_terms=["argenti_canonical_wiki"],
        extra_deny=["shoes", "wig", "doujin"],
        wiki_titles=[
            "File:Character Reference Sheet Argenti.jpg",
            "File:Character Argenti Splash Art.png",
            "File:Character Argenti Game.png",
            "File:Character Argenti Introduction.png",
        ],
    ),
    CharacterRefQuery(
        code="C039",
        slug="Jade",
        name="Jade (IPC — Ten Stonehearts)",
        search_terms=["jade_canonical_wiki"],
        extra_deny=["shoes", "wig", "doujin"],
        wiki_titles=[
            "File:Character Reference Sheet Jade.jpg",
            "File:Character Jade Splash Art.png",
            "File:Character Jade Game.png",
            "File:Character Jade Introduction.png",
        ],
    ),
    CharacterRefQuery(
        code="C040",
        slug="Luocha",
        name="Luocha (Travelling Merchant — Xianzhou)",
        search_terms=["luocha_canonical_wiki"],
        extra_deny=["shoes", "wig", "doujin"],
        wiki_titles=[
            "File:Character Reference Sheet Luocha.jpg",
            "File:Character Luocha Splash Art.png",
            "File:Character Luocha Game.png",
            "File:Character Luocha Introduction.png",
        ],
    ),
    CharacterRefQuery(
        code="C041",
        slug="Huohuo",
        name="Huohuo (Ten-Lords Commission)",
        search_terms=["huohuo_canonical_wiki"],
        extra_deny=["shoes", "wig", "flag", "banner", "doujin"],
        wiki_titles=[
            "File:Character Reference Sheet Huohuo 1.jpg",
            "File:Character Reference Sheet Huohuo 2.jpg",
            "File:Character Huohuo Splash Art.png",
            "File:Character Huohuo Game.png",
            "File:Character Huohuo Introduction.png",
        ],
    ),
    CharacterRefQuery(
        code="C042",
        slug="Gallagher",
        name="Gallagher (Penacony — Bloodhound Family)",
        search_terms=["gallagher"],
        extra_deny=["shoes", "wig", "doujin"],
        wiki_titles=[
            "File:Character Reference Sheet Gallagher.jpg",
            "File:Character Gallagher Splash Art.png",
            "File:Character Gallagher Game.png",
        ],
    ),
    CharacterRefQuery(
        code="C043",
        slug="Gepard",
        name="Gepard (Belobog — Silvermane Guards Captain)",
        search_terms=["gepard_canonical_wiki"],
        extra_deny=["shoes", "wig", "doujin"],
        wiki_titles=[
            "File:Character Reference Sheet Gepard.jpg",
            "File:Character Gepard Splash Art.png",
            "File:Character Gepard Game.png",
            "File:Character Gepard Portrait.png",
        ],
    ),
    CharacterRefQuery(
        code="C044",
        slug="Clara_And_Svarog",
        name="Clara & Svarog (Belobog — Underworld)",
        search_terms=["clara_svarog_canonical_wiki"],
        extra_deny=["shoes", "wig", "doujin"],
        wiki_titles=[
            "File:Character Reference Sheet Clara.jpg",
            "File:Character Clara Splash Art.png",
            "File:Character Clara Game.png",
            "File:NPC Svarog.png",
            "File:Enemy Svarog.png",
        ],
    ),
    CharacterRefQuery(
        code="C045",
        slug="Yanqing",
        name="Yanqing (Xianzhou — Cloud Knights Lieutenant)",
        search_terms=["yanqing", "yan qing"],
        extra_deny=["shoes", "wig", "doujin"],
        wiki_titles=[
            "File:Character Reference Sheet Yanqing.jpg",
            "File:Character Yanqing Splash Art.png",
            "File:Character Yanqing Game.png",
        ],
    ),
    CharacterRefQuery(
        code="C046",
        slug="Moze",
        name="Moze (Xianzhou Yaoqing — Shadow Guard)",
        search_terms=["moze_canonical_wiki"],
        extra_deny=["shoes", "wig", "doujin"],
        wiki_titles=[
            "File:Character Moze Splash Art.png",
            "File:Character Moze Game.png",
            "File:Character Moze Introduction.png",
            "File:Character Moze Portrait.png",
        ],
    ),
    CharacterRefQuery(
        code="C047",
        slug="Sampo_And_Guinaifen",
        name="Sampo & Guinaifen (Masked Fools & Xianzhou)",
        search_terms=["sampo_guinaifen_canonical_wiki"],
        extra_deny=["shoes", "wig", "doujin"],
        wiki_titles=[
            "File:Character Reference Sheet Sampo.jpg",
            "File:Character Reference Sheet Guinaifen.jpg",
            "File:Character Sampo Splash Art.png",
            "File:Character Guinaifen Splash Art.png",
            "File:Character Sampo Game.png",
            "File:Character Guinaifen Game.png",
        ],
    ),
    CharacterRefQuery(
        code="C048",
        slug="Rappa",
        name="Rappa (Galaxy Rangers — Dazzling Ninja)",
        search_terms=["rappa"],
        extra_deny=["shoes", "wig", "doujin"],
        wiki_titles=[
            "File:Character Rappa Splash Art.png",
            "File:Character Rappa Game.png",
            "File:Character Rappa Introduction.png",
        ],
    ),
]


def _download_clean_rgb_jpg_ram(url: str, headers: dict[str, str], timeout: int = 25) -> tuple[bytes, int, int] | None:
    ul = url.lower()
    if any(tok in ul for tok in REF_URL_DENY_TOKENS):
        return None
    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
    except Exception:
        return None
    if len(raw) < MIN_IMAGE_BYTES:
        return None
    try:
        with Image.open(io.BytesIO(raw)) as im:
            im.load()
            w, h = im.size
            if min(w, h) < MIN_IMAGE_DIM or h > w * 3.2:
                return None
            if im.mode in ("RGBA", "LA", "PA") or (im.mode == "P" and "transparency" in im.info):
                rgba = im.convert("RGBA")
                bg = Image.new("RGB", rgba.size, (242, 244, 248))
                bg.paste(rgba, mask=rgba.split()[3])
                rgb = bg
            else:
                rgb = im.convert("RGB")
            buf = io.BytesIO()
            rgb.save(buf, format="JPEG", quality=93)
            out = buf.getvalue()
            if len(out) < MIN_IMAGE_BYTES:
                return None
            return (out, w, h)
    except Exception:
        return None


def pull_all_b4_references(codes: list[str] | None = None) -> list[Path]:
    cfg = get_series_config("MW_101")
    series_root = get_series_root(cfg)
    assert_writable_series_path(series_root)
    api_url = cfg.wiki_apis[0]

    catalog_products: list[dict] = []
    for h in cfg.dd_handles:
        catalog_products.extend(fetch_shopify_collection_catalog("dokidoki", h))
    for h in cfg.uw_handles:
        catalog_products.extend(fetch_shopify_collection_catalog("uwowo", h))

    code_set = {c.upper() for c in codes} if codes else None
    for q in REF_QUERIES:
        if code_set and q.code not in code_set:
            continue
        candidates: list[tuple[str, str, str, dict[str, str]]] = []
        selected_products_meta: list[dict] = []

        w_imgs = fetch_wiki_canonical_images(api_url, q.wiki_titles, max_images=6, allow_keywords=q.allow_keywords)
        for fn, u in w_imgs:
            kind = re.sub(r"[^a-z0-9_]+", "_", Path(fn).stem.lower())[:34] or "wiki"
            candidates.append(("wiki", kind, u, WIKI_HEADERS))

        scored: list[tuple[int, str, dict]] = []
        for prod in catalog_products:
            sc, reason = score_and_filter_product(prod, q)
            if sc >= 60:
                scored.append((sc, reason, prod))
        scored.sort(key=lambda t: (-t[0], t[2].get("title", "")))
        for sc, tier, prod in scored[:1]:
            selected_products_meta.append({
                "store": prod["store"], "tier": tier, "score": sc,
                "title": prod["title"], "url": prod["url"],
            })
            for idx_g, u in enumerate(prod.get("gallery_images", [])[:5], start=1):
                candidates.append((tier, f"gallery_{idx_g}", u, HTTP_HEADERS))

        verified_ram: list[dict] = []
        seen_sha: set[str] = set()
        seen_url: set[str] = set()
        for src_tag, kind, url, hdrs in candidates:
            if len(verified_ram) >= 6:
                break
            if url in seen_url:
                continue
            seen_url.add(url)
            dl = _download_clean_rgb_jpg_ram(url, hdrs)
            if dl is None:
                continue
            data, w, h = dl
            sha = hashlib.sha256(data).hexdigest()
            if sha in seen_sha:
                continue
            seen_sha.add(sha)
            idx_num = len(verified_ram) + 1
            slug_l = re.sub(r"[^a-z0-9]+", "_", q.slug.lower()).strip("_")
            fname = f"{idx_num:02d}_{slug_l}_{src_tag}_{kind}.jpg"
            verified_ram.append({
                "file": fname, "bytes": data, "source": src_tag, "kind": kind,
                "w": w, "h": h, "kb": round(len(data) / 1024.0, 1), "sha256": sha, "url": url,
            })

        if not verified_ram:
            raise RuntimeError(f"Failed to verify canonical references for {q.code} {q.slug}")

        char_dir = series_root / f"{q.code}_{q.slug}_Accessories"
        assert_writable_series_path(char_dir)
        for sd in STAGE_DIRS:
            (char_dir / sd).mkdir(parents=True, exist_ok=True)
        ref_dir = char_dir / "01_Reference_Photos"
        for old_p in list(ref_dir.iterdir()):
            if old_p.is_file() and old_p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp"):
                old_p.unlink()

        saved_meta = []
        for item in verified_ram:
            (ref_dir / item["file"]).write_bytes(item["bytes"])
            saved_meta.append({k: item[k] for k in ("file", "source", "kind", "w", "h", "kb", "sha256", "url")})

        meta_json = {
            "code": f"{cfg.series_code}-{q.code}",
            "series_code": cfg.series_code,
            "game": cfg.game_name,
            "character": q.name,
            "slug": q.slug,
            "allow_keywords": list(q.allow_keywords),
            "product_title": (
                selected_products_meta[0]["title"]
                if selected_products_meta
                else f"Official {cfg.game_name} Wiki Canonical References ({q.name})"
            ),
            "product_url": selected_products_meta[0]["url"] if selected_products_meta else api_url,
            "selected_products": selected_products_meta,
            "fetched_at": datetime.datetime.now().isoformat(timespec="seconds"),
            "images": saved_meta,
        }
        atomic_write_text(ref_dir / "reference_sources.json", json.dumps(meta_json, indent=2))
        print(f"  [REF OK] {q.code} {q.slug:20s} -> {len(saved_meta)} clean canonical RGB JPGs", flush=True)

    return build_all_refs_audit_sheets()


def build_all_refs_audit_sheets() -> list[Path]:
    series_root = get_series_root("MW_101")
    all_tiles: list[tuple[str, Image.Image]] = []
    for q in REF_QUERIES:
        ref_dir = series_root / f"{q.code}_{q.slug}_Accessories" / "01_Reference_Photos"
        if not ref_dir.exists():
            continue
        imgs = sorted(p for p in ref_dir.iterdir() if p.is_file() and p.suffix.lower() in (".jpg", ".jpeg", ".png"))
        for ip in imgs:
            im = Image.open(ip).convert("RGB")
            w, h = im.size
            if h > w * 2.2:
                n_bands = max(2, int(math.ceil(h / (w * 1.4))))
                bh = h // n_bands
                for bi in range(n_bands):
                    band = im.crop((0, bi * bh, w, min(h, (bi + 1) * bh)))
                    all_tiles.append((f"{q.code} {ip.name[:22]} [B{bi+1}/{n_bands}] {w}x{h}", band))
            else:
                all_tiles.append((f"{q.code} {ip.name[:28]} ({w}x{h})", im))

    out_sheets: list[Path] = []
    per_sheet = 24
    for si in range(0, len(all_tiles), per_sheet):
        chunk = all_tiles[si : si + per_sheet]
        cols = 6
        rows = (len(chunk) + cols - 1) // cols
        tw, th = 240, 260
        hdr = 38
        canvas = Image.new("RGB", (cols * tw, hdr + rows * th), (242, 244, 248))
        draw = ImageDraw.Draw(canvas)
        draw.rectangle([0, 0, canvas.width, hdr], fill=(28, 34, 48))
        sheet_idx = si // per_sheet + 1
        draw.text(
            (12, 11),
            f"MW_101 Batch 4 (C037-C048) ALL References Hygiene Audit Sheet {sheet_idx} ({len(chunk)} tiles)",
            fill=(255, 224, 120),
        )
        for idx, (lbl, im) in enumerate(chunk):
            r, c = divmod(idx, cols)
            x0, y0 = c * tw, hdr + r * th
            draw.rectangle([x0 + 2, y0 + 2, x0 + tw - 2, y0 + th - 2], fill=(250, 251, 253), outline=(185, 192, 204), width=1)
            draw.text((x0 + 6, y0 + 5), lbl[:38], fill=(24, 28, 38))
            im_c = im.copy()
            im_c.thumbnail((tw - 10, th - 28), Image.Resampling.LANCZOS)
            canvas.paste(im_c, (x0 + (tw - im_c.width) // 2, y0 + 22 + (th - 28 - im_c.height) // 2))
        out_p = Path(tempfile.gettempdir()) / f"mw101_b4_refs_audit_{sheet_idx}.jpg"
        canvas.save(out_p, quality=88)
        out_sheets.append(out_p)
    return out_sheets


# ===========================================================================
# C037 — Tribbie (Amphoreus — Demigod of Passage)
# ===========================================================================
def _c037_h01_janus_gate_key_hairpin() -> mf.Manifold:
    """Tribbie's iconic tall antique Golden Janus-Gate Skeleton Key hairpin crest."""
    # Upper pierced trefoil Amphoreus gate bow (3 interlocking fluted rings!)
    top_loop = _beveled_ring_ribbon(10.0, 10.0, 15.8, 15.8, z_foot=2.0, z_rim=7.8, z_floor=5.4, n_seg=60, cx=0.0, cy=38.0, name="tr_k_tl")
    side_loop_r = _beveled_ring_ribbon(8.2, 8.2, 13.6, 13.6, z_foot=2.0, z_rim=7.6, z_floor=5.2, n_seg=56, cx=13.5, cy=25.5, name="tr_k_sr")
    bow_hub = _beveled_poly(_regular_poly(8, 11.5, 11.5, phase_deg=22.5, cy=24.0), z_thick=6.2, bevel=1.3, name="tr_k_hub")
    bow_gem = make_faceted_diamond_gem_mm(0.0, 24.0, 5.2, 7.6, z_base=4.2, z_girdle=7.8, z_apex=11.0)
    # Sculpted vertical fluted key shaft + stepped collar rings
    shaft = _sculpted_half_cylinder_tube(
        0.0, -52.0, 72.0, 4.6, z_foot=1.8, z_peak=8.2, n_s=44, n_u=22,
        collar_fracs=(0.18, 0.56, 0.88), collar_add=1.4, name="tr_k_sh",
    )
    # Symmetric ornate stepped double-ward Janus key teeth jutting out near bottom (-Y)!
    ward_bar_r = _beveled_bar_2d((2.0, -40.0), (24.0, -40.0), width=7.0, z_thick=6.2, bevel=1.0)
    tooth_outer_r = _beveled_bar_2d((21.5, -48.0), (21.5, -28.0), width=5.6, z_thick=6.8, bevel=1.0)
    tooth_mid_r = _beveled_bar_2d((13.0, -47.0), (13.0, -33.0), width=5.0, z_thick=6.4, bevel=0.9)
    # Top 4-pt passage star crowning the trefoil bow + bottom finial bead
    crown_star = make_orthogonal_4pt_star_mm(0.0, 55.5, 9.5, 11.0, 7.5, 3.6, 3.6, z_base=0.0, z_skirt=2.4, z_valley=4.6, z_apex=9.2)
    bot_finial = make_domed_bead_mm(0.0, -54.0, 5.2, 6.4, z_base=0.0, z_foot=2.4, z_peak=7.6, n_ang=24, n_rad=8)
    beads_r = union_all([
        make_domed_bead_mm(px, py, 2.4, 2.4, z_base=2.0, z_foot=5.8, z_peak=8.4, n_ang=18, n_rad=6)
        for (px, py) in [(13.5, 38.0), (25.5, 25.5), (21.5, -27.5)]
    ])

    solid = clip_flat_back_mm(
        top_loop + mirror_x_union(side_loop_r + ward_bar_r + tooth_outer_r + tooth_mid_r + beads_r)
        + bow_hub + bow_gem + shaft + crown_star + bot_finial
    )
    solid = add_flat_brooch_rig_mm(
        solid,
        hair_clip_xy=(0.0, 24.0),
        stitches_xy=[(0.0, 12.0), (0.0, -18.0)],
    )
    return _ground_manifold(solid)


def _c037_h02_winged_star_collar_brooch() -> mf.Manifold:
    """Tribbie's triumphant upward-swept V-winged Amphoreus Star & Passage-Spire collar brooch."""
    # Sweeping 3-feather wings angled boldly UPWARD into an open V-victory span (`+32 deg` upward!)
    f1 = _sculpted_feather(58.0, 12.8, bend_x=6.0, z_foot=2.0, z_peak=8.2, n_s=44, n_u=20).rotate([0.0, 0.0, -44.0]).translate([8.0, 6.0, 0.0])
    f2 = _sculpted_feather(48.0, 11.4, bend_x=4.5, z_foot=2.0, z_peak=7.6, n_s=40, n_u=18).rotate([0.0, 0.0, -64.0]).translate([8.0, 0.0, 0.0])
    f3 = _sculpted_feather(34.0, 10.0, bend_x=3.5, z_foot=2.0, z_peak=7.0, n_s=36, n_u=18).rotate([0.0, 0.0, -86.0]).translate([8.0, -6.0, 0.0])
    wing_arch_r = _ribbon_from_centerline(
        [(6.0, 10.0), (22.0, 26.0), (42.0, 42.0), (54.0, 50.0)],
        [3.8, 4.4, 3.6, 1.8],
        prof_concave_fluted_band(z_foot=2.2, z_rim_in=8.2, z_rim_out=8.5, z_floor=6.0),
        n_s=54, n_u=20, name="tr_ws_arc",
    )
    # Central stepped octagonal star pad + crisp 4-pt star + descending Amphoreus passage-key drop spire (-Y)!
    pad = _beveled_poly(_regular_poly(24, 16.5, 16.5), z_thick=5.8, bevel=1.2, name="tr_ws_pad")
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 20.0, 24.0, 38.0, 7.2, 7.6, z_base=0.0, z_skirt=2.6, z_valley=5.4, z_apex=9.8)
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 11.5, 13.5, 8.2, 9.8, 4.6, 5.8, z_base=3.6, z_skirt=6.6, z_ridge=10.6, z_groove=7.2)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.4, 5.6, z_base=5.6, z_girdle=8.8, z_apex=12.4)
    # Hanging chain eyelets on lower spire & wing roots
    eyelets = union_all([
        make_jump_ring_eyelet(0.0, -40.5, outer_r=4.6, hole_r=2.1, z_base=0.0, z_top=4.8, bevel=0.7, n_seg=30),
        make_jump_ring_eyelet(-22.0, -14.0, outer_r=4.0, hole_r=1.9, z_base=0.0, z_top=4.6, bevel=0.7, n_seg=28),
        make_jump_ring_eyelet(22.0, -14.0, outer_r=4.0, hole_r=1.9, z_base=0.0, z_top=4.6, bevel=0.7, n_seg=28),
    ])
    eye_ties = mirror_x_union(_beveled_bar_2d((10.0, -6.0), (20.0, -12.0), width=4.4, z_thick=5.0, bevel=0.7))

    solid = clip_flat_back_mm(mirror_x_union(f1 + f2 + f3 + wing_arch_r) + pad + star + bez + gem + eyelets + eye_ties)
    solid = add_flat_brooch_rig_mm(
        solid,
        brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="x",
        magnets_xy=[(0.0, 0.0, 8.2)],
        stitches_xy=[(-18.0, 4.0), (18.0, 4.0)],
    )
    return _ground_manifold(solid)


def _c037_h03_double_bow_medallion() -> mf.Manifold:
    """Tribbie's sculpted crimson-and-gold double-tiered ribbon bow with forked swallowtail ribbons."""
    # Upper wide pierced butterfly bow loop (right side, mirrored across X=0!)
    upper_loop_r = _ribbon_from_centerline(
        [(4.0, 5.0), (22.0, 24.0), (46.0, 28.0), (50.0, 10.0), (34.0, -2.0), (6.0, 0.0)],
        [4.2, 6.0, 6.8, 6.2, 5.4, 4.0],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=8.2, z_rim_out=8.5, z_floor=5.6),
        n_s=72, n_u=22, name="tr_bw_up",
    )
    # Lower secondary bow loop
    lower_loop_r = _ribbon_from_centerline(
        [(5.0, -2.0), (26.0, -4.0), (44.0, -14.0), (32.0, -24.0), (10.0, -14.0)],
        [3.8, 5.0, 5.6, 4.8, 3.6],
        prof_baroque_keel(z_foot=2.0, z_peak_fn=lambda s: 6.4 + 1.8 * math.sin(s * math.pi), sharpness=0.65),
        n_s=58, n_u=20, name="tr_bw_lo",
    )
    # Sweeping forked swallowtail ribbon tail descending at +28 deg
    tail_r = _ribbon_from_centerline(
        [(7.0, -10.0), (15.0, -28.0), (24.0, -46.0), (30.0, -56.0)],
        [4.6, 6.2, 7.2, 5.6],
        prof_concave_fluted_band(z_foot=1.8, z_rim_in=7.0, z_rim_out=7.2, z_floor=4.8),
        n_s=48, n_u=20, name="tr_bw_tl",
    )
    # Deep V-notch cutout at tip of swallowtail ribbon!
    notch_r = _beveled_poly(
        _ensure_ccw(np.array([[22.0, -64.0], [38.0, -64.0], [28.0, -48.0]], dtype=np.float64)),
        z_thick=14.0, bevel=0.1, z_base=-2.0, name="tr_bw_nt",
    )
    tail_cut_r = tail_r - notch_r

    # Pinched faceted gold bow-knot centerpiece with domed crimson cabochon
    knot = _beveled_poly(_regular_poly(8, 15.0, 13.5, phase_deg=22.5), z_thick=7.6, bevel=1.6, name="tr_bw_kn")
    knot_rim = _beveled_ring_ribbon(7.6, 6.6, 12.6, 11.2, z_foot=4.4, z_rim=9.4, z_floor=7.6, n_seg=48, name="tr_bw_kr")
    cab = make_domed_bead_mm(0.0, 0.0, 7.0, 6.0, z_base=4.0, z_foot=7.4, z_peak=11.4, n_ang=32, n_rad=10)

    solid = clip_flat_back_mm(mirror_x_union(upper_loop_r + lower_loop_r + tail_cut_r) + knot + knot_rim + cab)
    solid = add_flat_brooch_rig_mm(
        solid,
        brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="x",
        magnets_xy=[(0.0, 0.0, 8.2)],
        stitches_xy=[(-20.0, -34.0), (20.0, -34.0)],
    )
    return _ground_manifold(solid)


def _c037_h04_greek_key_chime_waist() -> mf.Manifold:
    """Tribbie's pierced scalloped Greek-key meander arch & 3-chime waist ornament."""
    # Stepped Greek-key meander top lintel crossbar
    top_bar = _beveled_bar_2d((-44.0, 32.0), (44.0, 32.0), width=11.0, z_thick=6.6, bevel=1.2)
    meander_r = union_all([
        _beveled_bar_2d((x0, y0), (x1, y1), width=3.4, z_thick=8.2, bevel=0.6)
        for (x0, y0, x1, y1) in [
            (6.0, 34.5, 18.0, 34.5), (18.0, 34.5, 18.0, 29.5), (18.0, 29.5, 11.0, 29.5),
            (24.0, 34.5, 36.0, 34.5), (36.0, 34.5, 36.0, 29.5), (36.0, 29.5, 29.0, 29.5),
        ]
    ])
    # Sweeping scalloped semicircular Amphoreus passage arch beneath the crossbar
    arch_pts = [(38.0 * math.cos(a), 26.0 - 24.0 * math.sin(a)) for a in np.linspace(0.0, math.pi, 15)]
    arch = _ribbon_from_centerline(
        arch_pts,
        [5.6 + 1.4 * abs(math.sin(t * 4.0 * math.pi)) for t in np.linspace(0.0, 1.0, 15)],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=7.6, z_rim_out=8.0, z_floor=5.4),
        n_s=76, n_u=22, name="tr_gk_arc",
    )
    # 3 suspended fluted golden bell chimes hanging on rigid monolithic drop rods!
    rods = union_all([
        _beveled_bar_2d((0.0, 30.0), (0.0, -24.0), width=4.6, z_thick=5.8, bevel=0.8),
        _beveled_bar_2d((-28.0, 30.0), (-28.0, -14.0), width=4.4, z_thick=5.6, bevel=0.8),
        _beveled_bar_2d((28.0, 30.0), (28.0, -14.0), width=4.4, z_thick=5.6, bevel=0.8),
    ])
    bell_c = _sculpted_bell(0.0, -22.0, r_top=6.2, r_mouth=13.0, h_len=24.0, z_foot=1.8, z_peak=9.6, name="tr_bl_c")
    bell_r = _sculpted_bell(28.0, -12.0, r_top=5.2, r_mouth=10.6, h_len=19.0, z_foot=1.8, z_peak=8.6, name="tr_bl_r")
    top_eye = make_jump_ring_eyelet(0.0, 42.5, outer_r=6.8, hole_r=3.2, z_base=0.0, z_top=5.4, bevel=0.8, n_seg=34)
    center_star = make_orthogonal_4pt_star_mm(0.0, 32.0, 10.5, 11.5, 10.5, 3.8, 3.8, z_base=3.0, z_skirt=6.6, z_valley=7.6, z_apex=10.8)

    solid = clip_flat_back_mm(top_bar + mirror_x_union(meander_r + bell_r) + arch + rods + bell_c + top_eye + center_star)
    solid = add_flat_brooch_rig_mm(
        solid,
        magnets_xy=[(0.0, 32.0, 8.2)],
        stitches_xy=[(-28.0, 32.0), (28.0, 32.0)],
    )
    return _ground_manifold(solid)


def _c037_p01_star_ribbon_hair_clip() -> mf.Manifold:
    """Tribbie's 5-point puffy Amphoreus star hair clip with curling ribbon tail."""
    star = make_radial_star_mm(0.0, 4.0, 5, 17.5, 17.5, 8.2, z_base=0.0, z_skirt=2.4, z_valley=4.8, z_apex=8.6, phase_deg=90.0)
    rib = _ribbon_from_centerline([(-4.0, -4.0), (10.0, -10.0), (24.0, -4.0)], [3.6, 4.4, 2.2], prof_concave_fluted_band(2.0, 6.2, 6.4, 4.6), n_s=36, n_u=16, name="tr_p1_r")
    pad = _beveled_poly(_regular_poly(24, 10.5, 10.5, cy=3.0), z_thick=4.8, bevel=0.9, name="tr_p1_p")
    solid = clip_flat_back_mm(star + rib + pad)
    solid = add_flat_brooch_rig_mm(solid, hair_clip_xy=(0.0, 3.0))
    return _ground_manifold(solid)


def _c037_p02_passage_gate_collar_pin() -> mf.Manifold:
    """Tribbie's miniature pierced Amphoreus archway collar pin."""
    arch = _beveled_ring_ribbon(7.5, 9.5, 13.0, 15.0, z_foot=2.0, z_rim=6.2, z_floor=4.6, n_seg=48, name="tr_p2_a")
    base = _beveled_bar_2d((-13.0, -12.0), (13.0, -12.0), width=7.5, z_thick=5.4, bevel=0.9)
    mid = _beveled_poly(_regular_poly(20, 9.5, 9.5), z_thick=4.8, bevel=0.8, name="tr_p2_m")
    bead = make_domed_bead_mm(0.0, 0.0, 4.8, 5.6, z_base=2.4, z_foot=5.2, z_peak=8.2, n_ang=22, n_rad=7)
    solid = clip_flat_back_mm(arch + base + mid + bead)
    solid = apply_click_in_clip_slot(solid, 0.0, 0.0, tang_w=6.4, tang_h=2.2, slot_depth_y=11.0, z_floor=1.2, open_dir="-y")
    return _ground_manifold(solid)


def _c037_p03_chime_bell_tassel_finial() -> mf.Manifold:
    """Tribbie's sculpted golden bell-cap tassel finial with dual eyelets."""
    bell = _sculpted_bell(0.0, 9.0, r_top=5.4, r_mouth=11.2, h_len=19.0, z_foot=1.8, z_peak=8.0, n_s=28, n_u=16, name="tr_p3_b")
    e_top = make_jump_ring_eyelet(0.0, 13.5, outer_r=4.2, hole_r=2.0, z_base=0.0, z_top=4.4, bevel=0.65, n_seg=28)
    e_bot = make_jump_ring_eyelet(0.0, -14.2, outer_r=4.0, hole_r=1.8, z_base=0.0, z_top=4.2, bevel=0.65, n_seg=28)
    solid = clip_flat_back_mm(bell + e_top + e_bot)
    solid = apply_magnet_pocket(solid, 0.0, 0.0, dia=6.2, depth=1.9)
    return _ground_manifold(solid)


def _c037_p04_greek_meander_sleeve_button() -> mf.Manifold:
    """Tribbie's stepped square meander-border cuff button with central proud 4-pt star."""
    base = _beveled_poly(_rounded_rect_poly(24.0, 24.0, 4.0), z_thick=5.0, bevel=1.0, name="tr_p4_b")
    # _beveled_frame_from_poly uses additive height: z_top = z_base + z_thick = 2.5 + 3.9 = 6.4mm (< 8.8mm star!)
    rim = _beveled_frame_from_poly(_rounded_rect_poly(21.0, 21.0, 3.0), ring_w=3.2, z_thick=3.9, bevel=0.7, z_base=2.5, name="tr_p4_r")
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 7.6, 7.6, 7.6, 2.8, 2.8, z_base=2.5, z_skirt=5.4, z_valley=6.4, z_apex=8.8)
    solid = clip_flat_back_mm(base + rim + star)
    solid = apply_magnet_pocket(solid, 0.0, 0.0, dia=6.2, depth=1.9)
    return _ground_manifold(solid)


def build_c037_spec() -> dict:
    return {
        "code": "C037",
        "slug": "Tribbie",
        "name": "Tribbie (Amphoreus — Demigod of Passage)",
        "palette": ["#E0B44A", "#C42E38"],
        "notes": "Canonical Amphoreus Demigod of Passage kit featuring Tribbie's pierced trefoil Janus-Gate skeleton key hairpin crest, 3-tier feathered winged-star collar brooch, sculpted double-tiered swallowtail bow centerpiece, and Greek-key meander 3-chime waist arch, plus starry hair clips, passage-gate collar pins, chime bell finials, and meander cuff buttons.",
        "flagged": [],
        "parts": [
            {"id": "H01", "slug": "Janus_Gate_Key_Hairpin_Crest", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Hair Crest Ornament", "mount": "Dead-flat Z=0 MW_66 hair-clip tunnel + 2x flush stitch tunnels", "plate_group": "main",
             "builder": _c037_h01_janus_gate_key_hairpin},
            {"id": "H02", "slug": "Winged_Star_Collar_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Front Collar Center", "mount": "28mm brooch pin bay + Ø8x2mm magnet + 2x stitch tunnels + 3x eyelets", "plate_group": "main",
             "builder": _c037_h02_winged_star_collar_brooch},
            {"id": "H03", "slug": "Crimson_Gold_Double_Bow_Medallion", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Chest / Waist Bow Centerpiece", "mount": "28mm brooch pin bay + Ø8x2mm magnet + 2x flush stitch tunnels", "plate_group": "accent",
             "builder": _c037_h03_double_bow_medallion},
            {"id": "H04", "slug": "Greek_Key_Chime_Waist_Ornament", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Waist Chime Gallery", "mount": "Top suspension eyelet + Ø8x2mm magnet + 2x flush stitch tunnels", "plate_group": "main",
             "builder": _c037_h04_greek_key_chime_waist},
            {"id": "P01", "slug": "Star_Ribbon_Hair_Clip", "qty": 2, "hero": False, "curved": False, "symmetric": False,
             "zone": "Side Hair Clips (L/R)", "mount": "Dead-flat Z=0 MW_66 hair-clip tunnel", "plate_group": "main",
             "builder": _c037_p01_star_ribbon_hair_clip},
            {"id": "P02", "slug": "Passage_Gate_Collar_Pin", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Collar Tips (L/R)", "mount": "Hidden rear click-in collar pinch-clip slot", "plate_group": "accent",
             "builder": _c037_p02_passage_gate_collar_pin},
            {"id": "P03", "slug": "Chime_Bell_Tassel_Finial", "qty": 4, "hero": False, "curved": False, "symmetric": True,
             "zone": "Hem & Ribbon Tassels", "mount": "Top/bottom eyelets + flush Ø6x2mm rear magnet pocket", "plate_group": "main",
             "builder": _c037_p03_chime_bell_tassel_finial},
            {"id": "P04", "slug": "Greek_Meander_Sleeve_Button", "qty": 4, "hero": False, "curved": False, "symmetric": True,
             "zone": "Sleeve Cuffs & Straps", "mount": "Flush Ø6x2mm rear magnet pocket", "plate_group": "accent",
             "builder": _c037_p04_greek_meander_sleeve_button},
        ],
    }


# ===========================================================================
# C038 — Argenti (Knights of Beauty — Idrila)
# ===========================================================================
def _c038_h01_rose_crest_breastplate_curved() -> mf.Manifold:
    """Argenti's curved gothic lancet breastplate medallion with 12-petal Idrila rose & 4 lance wings."""
    # Elongated gothic lancet cathedral shield frame with sharp top & bottom spears
    lancet_pts = _subdivide_polygon(np.array([
        [0.0, 62.0], [-20.0, 40.0], [-30.0, 14.0], [-26.0, -24.0],
        [-14.0, -48.0], [0.0, -64.0], [14.0, -48.0], [26.0, -24.0],
        [30.0, 14.0], [20.0, 40.0],
    ], dtype=np.float64), max_edge=4.0)
    plate = _beveled_poly(lancet_pts, z_thick=5.4, bevel=1.3, bot_bevel=0.3, name="ag_bp_pl")
    # 4 dramatic flared gothic lance-wing finials jutting diagonally off the breastplate corners!
    wing_up_r = _ribbon_from_centerline(
        [(18.0, 22.0), (38.0, 38.0), (52.0, 50.0)],
        [5.4, 6.2, 1.8],
        prof_baroque_keel(z_foot=2.0, z_peak_fn=lambda s: 8.6 - 2.4 * s, sharpness=0.72),
        n_s=44, n_u=18, name="ag_bp_wu",
    )
    wing_lo_r = _ribbon_from_centerline(
        [(18.0, -18.0), (36.0, -34.0), (48.0, -44.0)],
        [4.8, 5.2, 1.6],
        prof_baroque_keel(z_foot=2.0, z_peak_fn=lambda s: 8.0 - 2.2 * s, sharpness=0.72),
        n_s=40, n_u=18, name="ag_bp_wl",
    )
    # 12-petal multi-tiered sculpted crimson Idrila rose blossom standing +3.6–5.6mm PROUD above the 5.4mm plate!
    outer_petals = union_all([
        _sculpted_petal(25.0, 15.8, z_foot=4.8, z_peak=9.2, cup_dip=0.22, n_s=26, n_u=16, z_bottom=4.0).translate([0.0, 2.2, 0.0]).rotate([0.0, 0.0, k * 60.0 + 30.0])
        for k in range(6)
    ])
    inner_petals = union_all([
        _sculpted_petal(16.5, 11.8, z_foot=6.4, z_peak=11.2, cup_dip=0.26, n_s=24, n_u=16, z_bottom=4.4).translate([0.0, 1.2, 0.0]).rotate([0.0, 0.0, k * 60.0])
        for k in range(6)
    ])
    rose_bud = make_domed_bead_mm(0.0, 0.0, 6.4, 6.4, z_base=5.0, z_foot=8.8, z_peak=13.2, n_ang=28, n_rad=9)
    # Upper & lower gothic pointed lancet spine ridges framing the rose without cutting across its petals!
    spine_up = _beveled_bar_2d((0.0, 20.0), (0.0, 52.0), width=5.6, z_thick=8.2, bevel=1.2)
    spine_lo = _beveled_bar_2d((0.0, -54.0), (0.0, -20.0), width=5.6, z_thick=8.2, bevel=1.2)
    flat = clip_flat_back_mm(plate + mirror_x_union(wing_up_r + wing_lo_r) + outer_petals + inner_petals + rose_bud + spine_up + spine_lo)
    bridges = [
        (0.0, 28.0, 14.0, 2.8, 10.0, "y"),
        (-16.0, -14.0, 12.0, 2.8, 10.0, "y"),
        (16.0, -14.0, 12.0, 2.8, 10.0, "y"),
    ]
    return _wrap_with_clean_bridges(flat, r_horiz=148.0, r_vert=240.0, bridge_specs=bridges, max_edge_mm=1.8)


def _c038_h02_thorny_vine_cape_clasp_curved() -> mf.Manifold:
    """Argenti's curved wide double-S thorny briar-vine knightly cape clasp."""
    # Sweeping undulating S-curve thorny vine ribbons left & right
    vine_up_r = _ribbon_from_centerline(
        [(6.0, 4.0), (24.0, 18.0), (44.0, 12.0), (62.0, 24.0)],
        [4.8, 5.2, 4.6, 2.0],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=7.8, z_rim_out=8.2, z_floor=5.6),
        n_s=58, n_u=20, name="ag_cp_vu",
    )
    vine_lo_r = _ribbon_from_centerline(
        [(6.0, -4.0), (26.0, -14.0), (48.0, -6.0), (60.0, -18.0)],
        [4.6, 5.0, 4.2, 1.8],
        prof_baroque_keel(z_foot=2.0, z_peak_fn=lambda s: 7.4 - 1.6 * s, sharpness=0.68),
        n_s=54, n_u=20, name="ag_cp_vl",
    )
    # 4 pairs of sharp sculpted rose thorns jutting dramatically off the briar vines!
    thorns_r = union_all([
        _faceted_radial_spike(0.0, 13.5, ang, 3.8, z_thick=5.8, z_peak=7.8).translate([tx, ty, 0.0])
        for (tx, ty, ang) in [(22.0, 17.0, 72.0), (44.0, 13.0, 50.0), (26.0, -13.0, -68.0), (48.0, -7.0, -45.0)]
    ])
    # Twin side mini rose buds + central crowned two-tier 12-petal gothic rose boss standing +4.0mm PROUD!
    side_bud_r = union_all([
        _sculpted_petal(11.0, 8.0, z_foot=4.6, z_peak=9.0, cup_dip=0.20, n_s=20, n_u=14).rotate([0.0, 0.0, k * 72.0]).translate([36.0, 3.0, 0.0])
        for k in range(5)
    ])
    ctr_pad = _beveled_poly(_regular_poly(24, 17.5, 19.0), z_thick=5.2, bevel=1.2, name="ag_cp_pd")
    ctr_petals = union_all([
        _sculpted_petal(17.5, 12.0, z_foot=4.8, z_peak=9.4, cup_dip=0.22, n_s=22, n_u=16, z_bottom=3.8).translate([0.0, 1.4, 0.0]).rotate([0.0, 0.0, k * 60.0])
        for k in range(6)
    ])
    ctr_inner = union_all([
        _sculpted_petal(11.0, 8.2, z_foot=6.2, z_peak=11.0, cup_dip=0.24, n_s=20, n_u=14, z_bottom=4.2).translate([0.0, 0.8, 0.0]).rotate([0.0, 0.0, k * 60.0 + 30.0])
        for k in range(6)
    ])
    ctr_gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.8, 6.4, z_base=6.0, z_girdle=9.8, z_apex=13.2)
    flat = clip_flat_back_mm(mirror_x_union(vine_up_r + vine_lo_r + thorns_r + side_bud_r) + ctr_pad + ctr_petals + ctr_inner + ctr_gem)
    bridges = [(-32.0, 2.0, 12.0, 2.8, 9.6, "y"), (32.0, 2.0, 12.0, 2.8, 9.6, "y")]
    return _wrap_with_clean_bridges(flat, r_horiz=115.0, r_vert=180.0, bridge_specs=bridges, max_edge_mm=1.8)


def _c038_h03_idrila_stained_glass_belt_buckle() -> mf.Manifold:
    """Argenti's pierced gothic stained-glass rose window octagon belt buckle."""
    # Flanked heavy gothic tracery side webbing bars + pierced rose-window mandala center!
    outer_ring = _beveled_ring_ribbon(23.5, 23.5, 32.0, 32.0, z_foot=2.0, z_rim=8.2, z_floor=5.8, n_seg=72, name="ag_bk_or")
    # 8 gothic rose-window mullion spokes radiating from central sculpted rose boss
    spokes = union_all([
        _beveled_bar_2d(
            (10.0 * math.cos(k * math.pi / 4.0), 10.0 * math.sin(k * math.pi / 4.0)),
            (29.0 * math.cos(k * math.pi / 4.0), 29.0 * math.sin(k * math.pi / 4.0)),
            width=4.0, z_thick=6.6, bevel=0.8,
        )
        for k in range(8)
    ])
    # Pointed gothic arched side belt-loop brackets on left & right (creating wide pierced webbing slots!)
    side_arch_r = _ribbon_from_centerline(
        [(24.0, 24.0), (44.0, 22.0), (54.0, 0.0), (44.0, -22.0), (24.0, -24.0)],
        [4.8, 5.2, 5.8, 5.2, 4.8],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=7.6, z_rim_out=8.0, z_floor=5.4),
        n_s=54, n_u=20, name="ag_bk_sa",
    )
    # Central raised two-tier 10-petal Idrila rose boss standing +4.0–5.4mm PROUD above the 5.2mm disc!
    ctr_disc = _beveled_poly(_regular_poly(24, 13.5), z_thick=5.2, bevel=1.1, name="ag_bk_cd")
    ctr_rose = union_all([
        _sculpted_petal(14.5, 9.8, z_foot=4.8, z_peak=9.4, cup_dip=0.22, n_s=22, n_u=14, z_bottom=3.8).translate([0.0, 1.2, 0.0]).rotate([0.0, 0.0, k * 72.0])
        for k in range(5)
    ])
    ctr_rose_in = union_all([
        _sculpted_petal(9.5, 7.0, z_foot=6.2, z_peak=10.8, cup_dip=0.24, n_s=20, n_u=14, z_bottom=4.2).translate([0.0, 0.6, 0.0]).rotate([0.0, 0.0, k * 72.0 + 36.0])
        for k in range(5)
    ])
    ctr_bud = make_domed_bead_mm(0.0, 0.0, 4.4, 4.4, z_base=5.0, z_foot=8.6, z_peak=12.4, n_ang=22, n_rad=7)
    finials = union_all([
        _faceted_radial_spike(28.0, 39.5, ang, 5.4, z_thick=6.2, z_peak=8.8)
        for ang in (90.0, -90.0)
    ])

    solid = clip_flat_back_mm(outer_ring + spokes + mirror_x_union(side_arch_r) + ctr_disc + ctr_rose + ctr_rose_in + ctr_bud + finials)
    solid = add_flat_brooch_rig_mm(solid, magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(-28.0, 0.0), (28.0, 0.0)])
    return _ground_manifold(solid)


def _c038_h04_fluted_gauntlet_wrist_cuff_curved() -> mf.Manifold:
    """Argenti's curved pierced Gothic cathedral-arch knight gauntlet wrist cuff with flared bell wings."""
    # Openwork gothic gauntlet frame: tall pointed spear spine + sweeping flared bell-cuff arches leaving 2 huge lancet windows!
    outer_rib_r = _ribbon_from_centerline(
        [(0.0, 62.0), (18.0, 44.0), (46.0, 34.0), (32.0, 0.0), (44.0, -34.0), (16.0, -44.0), (0.0, -60.0)],
        [5.2, 5.8, 6.2, 5.8, 6.0, 5.6, 4.8],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=8.4, z_rim_out=8.8, z_floor=5.8),
        n_s=72, n_u=22, name="ag_gn_or",
    )
    # Cross-mullion wrist strap bar & central gothic rose-vine spine creating 4 pierced cathedral lancet apertures!
    spine = _beveled_bar_2d((0.0, -56.0), (0.0, 58.0), width=10.4, z_thick=8.6, bevel=1.5)
    wrist_bar = _beveled_bar_2d((-34.0, 0.0), (34.0, 0.0), width=11.0, z_thick=7.4, bevel=1.3)
    # Flared gothic fleur-de-lis side guard spears jutting outward at top & bottom corners!
    wing_up_r = _sculpted_petal(26.0, 11.2, z_foot=2.2, z_peak=8.6, cup_dip=0.14, n_s=24, n_u=14).rotate([0.0, 0.0, -56.0]).translate([36.0, 30.0, 0.0])
    wing_lo_r = _sculpted_petal(22.0, 10.2, z_foot=2.2, z_peak=8.2, cup_dip=0.14, n_s=22, n_u=14).rotate([0.0, 0.0, -124.0]).translate([34.0, -30.0, 0.0])
    knuckle_gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.0, 11.4, z_base=5.2, z_girdle=9.0, z_apex=12.6)
    flat = clip_flat_back_mm(mirror_x_union(outer_rib_r + wing_up_r + wing_lo_r) + spine + wrist_bar + knuckle_gem)
    bridges = [(0.0, 26.0, 10.0, 2.8, 9.6, "y"), (0.0, -26.0, 10.0, 2.8, 9.6, "y")]
    return _wrap_with_clean_bridges(flat, r_horiz=48.0, r_vert=None, bridge_specs=bridges, max_edge_mm=1.8)


def _c038_p01_rose_thorn_mantle_stud() -> mf.Manifold:
    """Argenti's 5-petal miniature crimson rose stud with thorny triangular calyx collar."""
    calyx = make_radial_star_mm(0.0, 0.0, 5, 14.5, 14.5, 7.2, z_base=0.0, z_skirt=2.2, z_valley=4.0, z_apex=6.4, phase_deg=54.0)
    petals = union_all([
        _sculpted_petal(10.5, 7.8, z_foot=2.6, z_peak=7.6, cup_dip=0.20, n_s=18, n_u=12).rotate([0.0, 0.0, k * 72.0])
        for k in range(5)
    ])
    bud = make_domed_bead_mm(0.0, 0.0, 3.8, 3.8, z_base=3.0, z_foot=6.2, z_peak=9.2, n_ang=20, n_rad=7)
    solid = clip_flat_back_mm(calyx + petals + bud)
    solid = apply_magnet_pocket(solid, 0.0, 0.0, dia=6.2, depth=1.9)
    return _ground_manifold(solid)


def _c038_p02_knight_cross_lance_collar_pin() -> mf.Manifold:
    """Argenti's gothic cross-hilted miniature lance badge collar pin."""
    blade = _beveled_poly(_ensure_ccw(np.array([[0.0, 22.0], [-5.2, 6.0], [-4.4, -18.0], [4.4, -18.0], [5.2, 6.0]], dtype=np.float64)), z_thick=6.2, bevel=1.2, center_peak_add=1.4, name="ag_p2_b")
    guard = _beveled_bar_2d((-13.0, -4.0), (13.0, -4.0), width=5.2, z_thick=5.8, bevel=0.9)
    pad = _beveled_poly(_regular_poly(8, 10.5, 11.5, phase_deg=22.5, cy=-3.0), z_thick=4.8, bevel=0.8, name="ag_p2_p")
    gem = make_faceted_diamond_gem_mm(0.0, -4.0, 3.8, 5.2, z_base=3.2, z_girdle=6.2, z_apex=8.8)
    solid = clip_flat_back_mm(blade + guard + pad + gem)
    solid = apply_click_in_clip_slot(solid, 0.0, -2.0, tang_w=6.4, tang_h=2.2, slot_depth_y=11.0, z_floor=1.2, open_dir="-y")
    return _ground_manifold(solid)


def _c038_p03_gothic_pointed_strap_tip() -> mf.Manifold:
    """Argenti's fluted lancet knight strap chape tip with gothic trefoil relief."""
    poly = _ensure_ccw(np.array([[-11.0, 14.0], [-11.0, -4.0], [0.0, -20.0], [11.0, -4.0], [11.0, 14.0]], dtype=np.float64))
    body = _beveled_poly(poly, z_thick=5.6, bevel=1.2, name="ag_p3_b")
    ridge = _beveled_bar_2d((0.0, -14.0), (0.0, 11.0), width=4.6, z_thick=7.4, bevel=1.0)
    beads = union_all([make_domed_bead_mm(px, 8.0, 2.4, 2.4, z_base=3.0, z_foot=5.8, z_peak=7.8, n_ang=16, n_rad=6) for px in (-6.5, 6.5)])
    solid = clip_flat_back_mm(body + ridge + beads)
    solid = apply_recessed_stitch_tunnel(solid, 0.0, 2.0, axis="x")
    return _ground_manifold(solid)


def _c038_p04_beauty_crest_chain_anchor() -> mf.Manifold:
    """Argenti's beveled gothic shield chain anchor with twin jump-ring eyelets."""
    shield = _beveled_poly(_ensure_ccw(np.array([[-12.0, 12.0], [-11.0, -4.0], [0.0, -16.0], [11.0, -4.0], [12.0, 12.0]], dtype=np.float64)), z_thick=5.6, bevel=1.2, name="ag_p4_s")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.6, 6.8, z_base=3.2, z_girdle=6.4, z_apex=9.4)
    eyes = mirror_x_union(make_jump_ring_eyelet(15.2, 2.0, outer_r=4.4, hole_r=2.1, z_base=0.0, z_top=4.6, bevel=0.7, n_seg=28))
    solid = clip_flat_back_mm(shield + gem + eyes)
    solid = apply_magnet_pocket(solid, 0.0, 0.0, dia=8.2, depth=1.95)
    return _ground_manifold(solid)


def build_c038_spec() -> dict:
    return {
        "code": "C038",
        "slug": "Argenti",
        "name": "Argenti (Knights of Beauty — Idrila)",
        "palette": ["#D4DCE6", "#A81C2C"],
        "notes": "Canonical Knights of Beauty gothic plate armor kit featuring Argenti's curved lancet breastplate 12-petal Idrila rose medallion, curved double-S thorny-vine knightly cape clasp, pierced gothic stained-glass rose belt buckle, and curved fluted lancet gauntlet cuffs, plus rose-thorn mantle studs, cross-lance collar pins, pointed strap chapes, and chain anchors.",
        "flagged": [],
        "parts": [
            {"id": "H01", "slug": "Rose_Crest_Breastplate_Medallion_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
             "zone": "Center Breastplate Chest Armor", "mount": "3x Hidden 12-14mm underside chest strap bridges", "plate_group": "accent",
             "builder": _c038_h01_rose_crest_breastplate_curved},
            {"id": "H02", "slug": "Thorny_Vine_Knight_Cape_Clasp_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
             "zone": "Collarbone / Mantle Cape Clasp", "mount": "2x Hidden 12mm underside cape strap bridges", "plate_group": "main",
             "builder": _c038_h02_thorny_vine_cape_clasp_curved},
            {"id": "H03", "slug": "Idrila_Stained_Glass_Rose_Belt_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Front Armor Waist Belt", "mount": "Dual pierced gothic belt bars + Ø8x2mm magnet + 2x stitch tunnels", "plate_group": "main",
             "builder": _c038_h03_idrila_stained_glass_belt_buckle},
            {"id": "H04", "slug": "Fluted_Silver_Gauntlet_Wrist_Cuff_Curved", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
             "zone": "Forearm Knight Gauntlets (L/R)", "mount": "2x Hidden 16mm underside forearm strap bridges", "plate_group": "main",
             "builder": _c038_h04_fluted_gauntlet_wrist_cuff_curved},
            {"id": "P01", "slug": "Rose_Thorn_Mantle_Stud", "qty": 4, "hero": False, "curved": False, "symmetric": True,
             "zone": "Mantle & Shoulder Trim", "mount": "Flush Ø6x2mm rear magnet pocket", "plate_group": "accent",
             "builder": _c038_p01_rose_thorn_mantle_stud},
            {"id": "P02", "slug": "Knight_Cross_Lance_Collar_Pin", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Armor Collar Lapels (L/R)", "mount": "Hidden rear click-in collar pinch-clip slot", "plate_group": "main",
             "builder": _c038_p02_knight_cross_lance_collar_pin},
            {"id": "P03", "slug": "Gothic_Pointed_Armor_Strap_Tip", "qty": 4, "hero": False, "curved": False, "symmetric": True,
             "zone": "Belt & Pauldron Strap Ends", "mount": "Flush Z=0 rear stitch tunnel", "plate_group": "main",
             "builder": _c038_p03_gothic_pointed_strap_tip},
            {"id": "P04", "slug": "Beauty_Crest_Cape_Chain_Anchor", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Cape Swag Chain Anchors (L/R)", "mount": "Dual side eyelets + flush Ø8x2mm rear magnet pocket", "plate_group": "accent",
             "builder": _c038_p04_beauty_crest_chain_anchor},
        ],
    }


# ===========================================================================
# C039 — Jade (IPC — Ten Stonehearts)
# ===========================================================================
def _c039_h01_twin_serpent_hat_brooch() -> mf.Manifold:
    """Jade's coiled twin-serpent caduceus wide-brim hat brooch with central emerald apple."""
    # Two dramatic intertwined S-curved C^2 serpents coiled symmetrically left & right with pierced windows!
    serpent_r = _ribbon_from_centerline(
        [(2.0, -36.0), (26.0, -34.0), (48.0, -14.0), (54.0, 12.0), (38.0, 36.0), (16.0, 34.0), (8.0, 20.0)],
        [3.4, 4.8, 5.8, 6.2, 5.6, 5.4, 4.4],
        prof_baroque_keel(z_foot=2.0, z_peak_fn=lambda s: 6.4 + 2.8 * math.sin(s * math.pi), sharpness=0.62),
        n_s=78, n_u=22, name="jd_ht_sr",
    )
    # Flared viper hood crest & horned head welded directly into the serpent neck at (24, 34)!
    hood_r = _sculpted_petal(20.0, 12.5, z_foot=2.2, z_peak=8.6, cup_dip=0.14, n_s=24, n_u=14).rotate([0.0, 0.0, -34.0]).translate([24.0, 32.0, 0.0])
    tail_flick_r = _ribbon_from_centerline(
        [(20.0, -34.0), (44.0, -40.0), (58.0, -28.0)],
        [3.8, 3.4, 1.4],
        prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=7.2),
        n_s=36, n_u=16, name="jd_ht_tl",
    )
    # Central Art-Deco pierced vertical bar + horizontal tie + bezel + faceted emerald apple gem
    v_bar = _beveled_bar_2d((0.0, -38.0), (0.0, 34.0), width=9.0, z_thick=6.2, bevel=1.1)
    h_tie = _beveled_bar_2d((-52.0, 0.0), (52.0, 0.0), width=6.6, z_thick=5.6, bevel=0.9)
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 15.0, 21.0, 10.6, 15.5, 6.2, 9.6, z_base=2.8, z_skirt=6.0, z_ridge=10.2, z_groove=6.8)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.8, 9.2, z_base=4.8, z_girdle=8.4, z_apex=12.4)
    eyes_r = make_domed_bead_mm(13.0, 29.0, 2.8, 2.8, z_base=2.4, z_foot=6.4, z_peak=9.4, n_ang=18, n_rad=6)

    solid = clip_flat_back_mm(mirror_x_union(serpent_r + hood_r + tail_flick_r + eyes_r) + v_bar + h_tie + bez + gem)
    solid = add_flat_brooch_rig_mm(
        solid,
        brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="x",
        magnets_xy=[(0.0, 0.0, 8.2)],
        stitches_xy=[(0.0, 24.0), (0.0, -24.0)],
    )
    return _ground_manifold(solid)


def _c039_h02_ipc_stoneheart_emerald_brooch() -> mf.Manifold:
    """Jade's vertical Art-Deco stepped skyscraper IPC Stoneheart emerald chest brooch."""
    # Dramatic stepped tall Art-Deco sunburst/lozenge spire with pierced side fan rays
    spire_poly = _ensure_ccw(np.array([
        [0.0, 58.0], [-12.0, 42.0], [-12.0, 30.0], [-28.0, 14.0], [-36.0, 0.0],
        [-28.0, -14.0], [-14.0, -32.0], [-14.0, -44.0], [0.0, -56.0],
        [14.0, -44.0], [14.0, -32.0], [28.0, -14.0], [36.0, 0.0],
        [28.0, 14.0], [12.0, 30.0], [12.0, 42.0],
    ], dtype=np.float64))
    outer_frame = _beveled_frame_from_poly(spire_poly, ring_w=7.4, z_thick=6.8, bevel=1.3, name="jd_st_fr")
    # Pierced diagonal Art-Deco geometric strut fan bars inside the frame
    struts_r = union_all([
        _beveled_bar_2d((8.0, 10.0), (26.0, 10.0), width=4.2, z_thick=6.2, bevel=0.8),
        _beveled_bar_2d((8.0, -10.0), (26.0, -10.0), width=4.2, z_thick=6.2, bevel=0.8),
        _beveled_bar_2d((0.0, -46.0), (0.0, 48.0), width=7.2, z_thick=6.4, bevel=1.0),
    ])
    # Sculpted curved Art-Deco chevron wing ears left & right
    ear_r = _ribbon_from_centerline(
        [(24.0, 24.0), (38.0, 16.0), (42.0, 0.0), (38.0, -16.0), (24.0, -24.0)],
        [3.4, 4.4, 4.8, 4.4, 3.4],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=8.0, z_rim_out=8.4, z_floor=5.8),
        n_s=52, n_u=20, name="jd_st_er",
    )
    # Central stepped emerald-cut Stoneheart bezel + deep V-groove faceted emerald
    ctr_pad = _beveled_poly(_regular_poly(8, 17.5, 24.0, phase_deg=22.5), z_thick=6.2, bevel=1.2, name="jd_st_cp")
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 14.5, 22.0, 10.5, 16.5, 6.2, 10.4, z_base=3.4, z_skirt=6.6, z_ridge=10.8, z_groove=7.2, corner_chamfer=0.22)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.8, 10.0, z_base=5.4, z_girdle=9.0, z_apex=13.0)
    # Triple bottom chain-drop eyelets
    eyelets = union_all([
        make_jump_ring_eyelet(ex, -58.5 if ex == 0.0 else -47.0, outer_r=4.2, hole_r=2.0, z_base=0.0, z_top=4.6, bevel=0.7, n_seg=30)
        for ex in (-16.0, 0.0, 16.0)
    ])

    solid = clip_flat_back_mm(outer_frame + mirror_x_union(struts_r + ear_r) + ctr_pad + bez + gem + eyelets)
    solid = add_flat_brooch_rig_mm(
        solid,
        brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="y",
        magnets_xy=[(0.0, 0.0, 8.2)],
        stitches_xy=[(0.0, 32.0), (0.0, -32.0)],
    )
    return _ground_manifold(solid)


def _c039_h03_viper_choker_clasp_curved() -> mf.Manifold:
    """Jade's ultra-wide undulating sinusoidal coiled viper-scale curved choker clasp."""
    # Ultra-wide 3.1:1 sinusoidal serpent-body collar band with upturned coiled tail tips!
    body_r = _ribbon_from_centerline(
        [(0.0, 0.0), (18.0, 6.0), (36.0, -6.0), (54.0, 5.0), (66.0, 18.0)],
        [7.6, 6.8, 6.0, 4.6, 2.0],
        prof_baroque_keel(z_foot=2.0, z_peak_fn=lambda s: 8.2 - 2.6 * s, sharpness=0.68),
        n_s=64, n_u=22, name="jd_ck_bd",
    )
    # Overlapping diamond viper scale chevrons along the curved collar
    scales_r = union_all([
        make_faceted_diamond_gem_mm(sx, sy, 3.8, 5.4, z_base=3.0, z_girdle=6.6, z_apex=9.2, rot_deg=rot)
        for (sx, sy, rot) in [(16.0, 5.2, 18.0), (28.0, 0.0, -28.0), (40.0, -4.5, 22.0), (52.0, 4.0, 45.0)]
    ])
    # Central forked viper-head emerald clasp boss
    head = _beveled_poly(_ensure_ccw(np.array([[0.0, 18.0], [-14.0, 4.0], [-9.0, -16.0], [0.0, -22.0], [9.0, -16.0], [14.0, 4.0]], dtype=np.float64)), z_thick=6.4, bevel=1.3, name="jd_ck_hd")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.4, 9.0, z_base=4.2, z_girdle=8.0, z_apex=11.6)
    flat = clip_flat_back_mm(mirror_x_union(body_r + scales_r) + head + gem)
    bridges = [(-26.0, 1.0, 10.5, 2.6, 8.8, "y"), (26.0, 1.0, 10.5, 2.6, 8.8, "y")]
    return _wrap_with_clean_bridges(flat, r_horiz=68.0, r_vert=None, bridge_specs=bridges, max_edge_mm=1.8)


def _c039_h04_art_deco_fang_cuff_curved() -> mf.Manifold:
    """Jade's dramatic curved Art-Deco winged twin-fang openwork wrist cuff bracelet."""
    # Distinct swept diamond-wing fang bangle: slim `±10mm` wrist tips flaring into tall curving horned fangs (`±42mm` at center)!
    top_fang_r = _ribbon_from_centerline(
        [(54.0, 8.0), (34.0, 14.0), (18.0, 38.0), (4.0, 26.0)],
        [3.4, 4.6, 5.2, 4.4],
        prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=8.8),
        n_s=52, n_u=20, name="jd_cf_tf",
    )
    bot_fang_r = top_fang_r.scale([1.0, -1.0, 1.0])
    # Slim outer curving wrist rail connecting top & bottom fangs with giant pierced diamond side cutouts!
    mid_rail_r = _ribbon_from_centerline(
        [(10.0, 0.0), (32.0, 4.0), (54.0, 0.0)],
        [4.2, 4.6, 5.0],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=7.6, z_rim_out=8.0, z_floor=5.4),
        n_s=42, n_u=18, name="jd_cf_mr",
    )
    tip_cap_r = _beveled_bar_2d((53.0, -10.0), (53.0, 10.0), width=6.4, z_thick=6.2, bevel=1.0)
    ctr_pad = _beveled_poly(_regular_poly(4, 15.0, 34.0, phase_deg=0.0), z_thick=6.2, bevel=1.2, name="jd_cf_cp")
    ctr_gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.2, 13.4, z_base=4.4, z_girdle=8.4, z_apex=12.4)
    flat = clip_flat_back_mm(mirror_x_union(top_fang_r + bot_fang_r + mid_rail_r + tip_cap_r) + ctr_pad + ctr_gem)
    bridges = [(-44.0, 0.0, 10.0, 2.8, 9.0, "y"), (44.0, 0.0, 10.0, 2.8, 9.0, "y")]
    return _wrap_with_clean_bridges(flat, r_horiz=44.0, r_vert=None, bridge_specs=bridges, max_edge_mm=1.8)


def _c039_p01_serpent_scale_earring_drop() -> mf.Manifold:
    """Jade's elongated emerald-cut drop pendant with curled gold tail & top eyelet."""
    body = _beveled_poly(_regular_poly(8, 9.5, 16.0, phase_deg=22.5), z_thick=5.4, bevel=1.2, name="jd_p1_b")
    gem = make_faceted_diamond_gem_mm(0.0, 1.0, 4.6, 8.8, z_base=3.0, z_girdle=6.2, z_apex=9.2)
    tail = _ribbon_from_centerline([(0.0, -10.0), (6.0, -18.0), (0.0, -25.0)], [3.6, 3.0, 1.4], prof_baroque_keel(1.8, 5.6), n_s=28, n_u=14, name="jd_p1_t")
    eye = make_jump_ring_eyelet(0.0, 16.2, outer_r=4.2, hole_r=1.9, z_base=0.0, z_top=4.6, bevel=0.65, n_seg=28)
    solid = clip_flat_back_mm(body + gem + tail + eye)
    solid = apply_magnet_pocket(solid, 0.0, 1.0, dia=6.2, depth=1.9)
    return _ground_manifold(solid)


def _c039_p02_ipc_cornerstone_lapel_pin() -> mf.Manifold:
    """Jade's stepped Art-Deco hexagon Stoneheart lapel pin with fluted oval bezel."""
    base = _beveled_poly(_regular_poly(6, 14.5, 17.5, phase_deg=90.0), z_thick=5.4, bevel=1.1, name="jd_p2_b")
    ring = _beveled_ring_ribbon(7.2, 9.8, 11.2, 13.8, z_foot=3.0, z_rim=8.0, z_floor=6.0, n_seg=44, name="jd_p2_r")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.4, 6.8, z_base=4.2, z_girdle=7.0, z_apex=9.8)
    beads = union_all([make_domed_bead_mm(0.0, py, 2.4, 2.4, z_base=3.0, z_foot=5.8, z_peak=8.2, n_ang=18, n_rad=6) for py in (-14.5, 14.5)])
    solid = clip_flat_back_mm(base + ring + gem + beads)
    solid = apply_click_in_clip_slot(solid, 0.0, 0.0, tang_w=6.4, tang_h=2.2, slot_depth_y=11.0, z_floor=1.2, open_dir="-y")
    return _ground_manifold(solid)


def _c039_p03_art_deco_hatband_slide() -> mf.Manifold:
    """Jade's pierced trapezoid Art-Deco hatband ribbon slide with sunburst ribs."""
    poly = _ensure_ccw(np.array([[-16.0, 11.0], [-12.0, -11.0], [12.0, -11.0], [16.0, 11.0]], dtype=np.float64))
    frame = _beveled_frame_from_poly(poly, ring_w=5.2, z_thick=5.8, bevel=1.0, name="jd_p3_f")
    bar = _beveled_bar_2d((0.0, -10.0), (0.0, 10.0), width=6.4, z_thick=6.2, bevel=0.9)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 3.4, 5.4, z_base=3.4, z_girdle=6.6, z_apex=9.0)
    solid = clip_flat_back_mm(frame + bar + gem)
    solid = apply_recessed_stitch_tunnel(solid, 0.0, 0.0, axis="y")
    return _ground_manifold(solid)


def _c039_p04_viper_fang_chain_clasp() -> mf.Manifold:
    """Jade's curved beveled viper-fang chain clasp with dual eyelets."""
    fang = _ribbon_from_centerline([(-14.0, -4.0), (0.0, 6.0), (14.0, -4.0)], [2.8, 5.8, 2.8], prof_baroque_keel(2.0, 6.8), n_s=36, n_u=16, name="jd_p4_f")
    pad = _beveled_poly(_regular_poly(16, 8.2, 8.2, cy=2.0), z_thick=5.0, bevel=0.9, name="jd_p4_p")
    eyes = mirror_x_union(make_jump_ring_eyelet(15.5, -4.5, outer_r=4.0, hole_r=1.9, z_base=0.0, z_top=4.4, bevel=0.65, n_seg=26))
    solid = clip_flat_back_mm(fang + pad + eyes)
    solid = apply_magnet_pocket(solid, 0.0, 2.0, dia=6.2, depth=1.9)
    return _ground_manifold(solid)


def build_c039_spec() -> dict:
    return {
        "code": "C039",
        "slug": "Jade",
        "name": "Jade (IPC — Ten Stonehearts)",
        "palette": ["#2B8E5C", "#D6AF4A"],
        "notes": "Canonical IPC Ten Stonehearts kit featuring Jade's coiled twin-serpent wide-brim hat brooch, vertical Art-Deco emerald Stoneheart chest brooch, ultra-wide curved viper-scale choker clasp, and curved Art-Deco pierced twin-fang wrist cuffs, plus serpent-scale drop earrings, Cornerstone lapel pins, hatband ribbon slides, and viper-fang chain clasps.",
        "flagged": [],
        "parts": [
            {"id": "H01", "slug": "Twin_Serpent_Hat_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Wide-Brim Hat Front Crest", "mount": "28mm brooch pin bay + Ø8x2mm magnet + 2x flush stitch tunnels", "plate_group": "accent",
             "builder": _c039_h01_twin_serpent_hat_brooch},
            {"id": "H02", "slug": "IPC_Stoneheart_Emerald_Chest_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Center Chest / Lapel Jabot", "mount": "28mm brooch pin bay + Ø8x2mm magnet + 2x stitch tunnels + 3x eyelets", "plate_group": "main",
             "builder": _c039_h02_ipc_stoneheart_emerald_brooch},
            {"id": "H03", "slug": "Coiled_Viper_Choker_Clasp_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
             "zone": "Neck Choker Centerpiece", "mount": "2x Hidden 10.5mm underside neck-ribbon bridges", "plate_group": "accent",
             "builder": _c039_h03_viper_choker_clasp_curved},
            {"id": "H04", "slug": "Art_Deco_Serpent_Fang_Cuff_Curved", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
             "zone": "Forearm / Wrist Cuffs (L/R)", "mount": "2x Hidden 12mm underside wrist strap bridges", "plate_group": "accent",
             "builder": _c039_h04_art_deco_fang_cuff_curved},
            {"id": "P01", "slug": "Serpent_Scale_Earring_Drop", "qty": 2, "hero": False, "curved": False, "symmetric": False,
             "zone": "Drop Earrings / Hat Charms (L/R)", "mount": "Top eyelet + flush Ø6x2mm rear magnet pocket", "plate_group": "main",
             "builder": _c039_p01_serpent_scale_earring_drop},
            {"id": "P02", "slug": "IPC_Cornerstone_Lapel_Pin", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Collar / Coat Lapels (L/R)", "mount": "Hidden rear click-in collar pinch-clip slot", "plate_group": "main",
             "builder": _c039_p02_ipc_cornerstone_lapel_pin},
            {"id": "P03", "slug": "Art_Deco_Hatband_Buckle_Slide", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Hatband & Waist Ribbon Slides", "mount": "Flush Z=0 rear stitch tunnel", "plate_group": "accent",
             "builder": _c039_p03_art_deco_hatband_slide},
            {"id": "P04", "slug": "Viper_Fang_Chain_Clasp", "qty": 4, "hero": False, "curved": False, "symmetric": True,
             "zone": "Coat Chain Swag Anchors", "mount": "Dual side eyelets + flush Ø6x2mm rear magnet pocket", "plate_group": "accent",
             "builder": _c039_p04_viper_fang_chain_clasp},
        ],
    }


# ===========================================================================
# C040 — Luocha (Travelling Merchant — Xianzhou)
# ===========================================================================
def _c040_h01_coiled_vine_mantle_clasp() -> mf.Manifold:
    """Luocha's pierced baroque coiled-vine & lily gold filigree chest mantle clasp."""
    # Sweeping double-scroll openwork botanical acanthus vines spiraling out symmetrically
    vine_a_r = _ribbon_from_centerline(
        [(8.0, 6.0), (24.0, 26.0), (46.0, 34.0), (60.0, 18.0), (50.0, 2.0), (36.0, 12.0)],
        [4.4, 4.8, 4.6, 4.2, 3.6, 2.6],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=7.8, z_rim_out=8.2, z_floor=5.4),
        n_s=72, n_u=20, name="lc_mn_va",
    )
    vine_b_r = _ribbon_from_centerline(
        [(8.0, -6.0), (26.0, -24.0), (48.0, -28.0), (56.0, -14.0), (40.0, -8.0)],
        [4.2, 4.6, 4.4, 3.8, 2.6],
        prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=7.8),
        n_s=62, n_u=18, name="lc_mn_vb",
    )
    # Sculpted gothic lily petals crowning top & bottom + faceted emerald heart
    lily_top = union_all([
        _sculpted_petal(20.0, 10.6, z_foot=2.4, z_peak=8.6, cup_dip=0.16, n_s=24, n_u=14).rotate([0.0, 0.0, deg]).translate([0.0, 12.0, 0.0])
        for deg in (-36.0, 0.0, 36.0)
    ])
    lily_bot = _sculpted_petal(24.0, 13.0, z_foot=2.2, z_peak=8.2, cup_dip=0.16, n_s=26, n_u=14).rotate([0.0, 0.0, 180.0]).translate([0.0, -8.0, 0.0])
    ctr_pad = _beveled_poly(_regular_poly(24, 16.5, 19.5), z_thick=6.2, bevel=1.3, name="lc_mn_cp")
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 12.5, 16.5, 8.8, 12.0, 5.0, 7.2, z_base=3.2, z_skirt=6.4, z_ridge=10.2, z_groove=6.8)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.8, 6.8, z_base=5.2, z_girdle=8.6, z_apex=12.0)
    beads_r = union_all([
        make_domed_bead_mm(px, py, 3.2, 3.2, z_base=1.8, z_foot=5.8, z_peak=8.8, n_ang=18, n_rad=6)
        for (px, py) in [(36.0, 12.0), (40.0, -8.0)]
    ])

    solid = clip_flat_back_mm(mirror_x_union(vine_a_r + vine_b_r + beads_r) + lily_top + lily_bot + ctr_pad + bez + gem)
    solid = add_flat_brooch_rig_mm(
        solid,
        brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="x",
        magnets_xy=[(0.0, 0.0, 8.2)],
        stitches_xy=[(0.0, 22.0), (0.0, -22.0)],
    )
    return _ground_manifold(solid)


def _c040_h02_coffin_key_gothic_cross() -> mf.Manifold:
    """Luocha's tall coffin-key gothic patonce cross medallion & chain fob."""
    # Tall flared gothic cross beams with stepped beveled profiles + trefoil arm finials!
    v_beam = _beveled_bar_2d((0.0, -56.0), (0.0, 50.0), width=11.0, z_thick=6.8, bevel=1.3)
    h_beam = _beveled_bar_2d((-34.0, 12.0), (34.0, 12.0), width=10.4, z_thick=6.8, bevel=1.3)
    # Pierced hexagonal coffin-reliquary frame fused diagonally around the cross heart!
    coffin_poly = _ensure_ccw(np.array([
        [0.0, 36.0], [-19.0, 22.0], [-15.0, -28.0], [0.0, -40.0], [15.0, -28.0], [19.0, 22.0]
    ], dtype=np.float64))
    coffin_frame = _beveled_frame_from_poly(coffin_poly, ring_w=5.2, z_thick=7.4, bevel=1.1, name="lc_cr_cf")
    # Flared patonce trefoil petals at left, right, and top cross tips
    tip_r = union_all([
        _sculpted_petal(11.0, 8.0, z_foot=2.2, z_peak=8.0, cup_dip=0.14, n_s=18, n_u=12).rotate([0.0, 0.0, deg]).translate([30.0, 12.0, 0.0])
        for deg in (-60.0, -90.0, -120.0)
    ])
    tip_t = union_all([
        _sculpted_petal(11.0, 8.0, z_foot=2.2, z_peak=8.0, cup_dip=0.14, n_s=18, n_u=12).rotate([0.0, 0.0, deg]).translate([0.0, 46.0, 0.0])
        for deg in (-32.0, 0.0, 32.0)
    ])
    # Ornate gothic coffin-key double teeth at the foot (-Y)!
    key_tooth_r = _beveled_bar_2d((4.0, -48.0), (17.0, -48.0), width=6.0, z_thick=6.2, bevel=0.9) + _beveled_bar_2d((14.0, -54.0), (14.0, -40.0), width=4.8, z_thick=6.6, bevel=0.8)
    # Central amber-gold faceted reliquary cross gem + top bail ring
    ctr_gem = make_faceted_diamond_gem_mm(0.0, 12.0, 6.2, 9.6, z_base=4.2, z_girdle=8.2, z_apex=12.0)
    top_bail = make_jump_ring_eyelet(0.0, 61.5, outer_r=6.8, hole_r=3.2, z_base=0.0, z_top=5.4, bevel=0.8, n_seg=34)

    solid = clip_flat_back_mm(v_beam + h_beam + coffin_frame + mirror_x_union(tip_r + key_tooth_r) + tip_t + ctr_gem + top_bail)
    solid = add_flat_brooch_rig_mm(solid, magnets_xy=[(0.0, 12.0, 8.2)], stitches_xy=[(0.0, -18.0), (0.0, 34.0)])
    return _ground_manifold(solid)


def _c040_h03_gold_braid_shoulder_curved() -> mf.Manifold:
    """Luocha's asymmetric curved gold-braid & acanthus shoulder mantle ornament."""
    # Strongly ASYMMETRIC swept aristocratic shoulder mantle silhouette curving from neck (-X/+Y) to outer arm (+X/-Y)!
    braid_1 = _ribbon_from_centerline(
        [(-48.0, 36.0), (-22.0, 26.0), (8.0, 10.0), (34.0, -10.0), (50.0, -34.0)],
        [5.4, 7.6, 8.8, 7.8, 4.4],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=8.4, z_rim_out=8.8, z_floor=5.8),
        n_s=80, n_u=22, name="lc_sh_b1",
    )
    braid_2 = _ribbon_from_centerline(
        [(-34.0, 14.0), (-8.0, 2.0), (16.0, -16.0), (32.0, -40.0)],
        [4.6, 6.4, 6.2, 3.6],
        prof_baroque_keel(z_foot=2.0, z_peak_fn=lambda s: 8.0 - 1.6 * s, sharpness=0.65),
        n_s=64, n_u=20, name="lc_sh_b2",
    )
    # 3 staggered scalloped acanthus drop tabs fanning cleanly DOWNWARD & OUTWARD (>=75% exposed!) below braid_2!
    drops = union_all([
        _sculpted_petal(26.0, 13.8, z_foot=2.4, z_peak=8.8, cup_dip=0.18, n_s=28, n_u=16).rotate([0.0, 0.0, deg]).translate([dx, dy, 0.0])
        for (dx, dy, deg) in [(-24.0, 8.0, 148.0), (-2.0, -4.0, 156.0), (18.0, -22.0, 164.0)]
    ])
    # Sculpted emerald crest boss near upper-left collarbone anchor + decorative rope beads
    crest_pad = _beveled_poly(_regular_poly(24, 15.0, 15.0, cx=-18.0, cy=20.0), z_thick=6.4, bevel=1.3, name="lc_sh_cp")
    crest_gem = make_faceted_diamond_gem_mm(-18.0, 20.0, 5.6, 8.2, z_base=4.2, z_girdle=8.4, z_apex=12.0, rot_deg=-25.0)
    beads = union_all([
        make_domed_bead_mm(px, py, 2.8, 2.8, z_base=3.0, z_foot=7.0, z_peak=9.8, n_ang=18, n_rad=6)
        for (px, py) in [(-36.0, 30.0), (2.0, 12.0), (22.0, -4.0), (40.0, -22.0)]
    ])
    flat = clip_flat_back_mm(braid_1 + braid_2 + drops + crest_pad + crest_gem + beads)
    bridges = [
        (-22.0, 20.0, 12.0, 2.8, 9.6, "y"),
        (10.0, 4.0, 12.0, 2.8, 9.6, "y"),
        (34.0, -16.0, 12.0, 2.8, 9.6, "y"),
    ]
    return _wrap_with_clean_bridges(flat, r_horiz=96.0, r_vert=145.0, bridge_specs=bridges, max_edge_mm=1.8)


def _c040_h04_amber_cabochon_belt_buckle() -> mf.Manifold:
    """Luocha's pierced gothic reliquary-arch amber cabochon waist belt buckle with hanging tassel loop."""
    # Distinct compact-span pierced gothic belt loops (`±46mm`) flanking a tall vertical amber reliquary arch (`y=-52..+50`)!
    arch_r = _ribbon_from_centerline(
        [(10.0, 14.0), (34.0, 20.0), (46.0, 0.0), (34.0, -20.0), (10.0, -14.0)],
        [4.6, 5.0, 5.2, 5.0, 4.6],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=8.0, z_rim_out=8.4, z_floor=5.6),
        n_s=58, n_u=20, name="lc_bk_ar",
    )
    # Tall vertical gothic spire finial at +Y and hanging baroque tassel ring at -Y!
    fin_top = union_all([
        _sculpted_petal(28.0, 11.4, z_foot=2.2, z_peak=8.8, cup_dip=0.14, n_s=24, n_u=14).rotate([0.0, 0.0, deg]).translate([0.0, 22.0, 0.0])
        for deg in (-32.0, 0.0, 32.0)
    ])
    bot_drop = _sculpted_petal(22.0, 12.0, z_foot=2.2, z_peak=8.4, cup_dip=0.14, n_s=22, n_u=14).rotate([0.0, 0.0, 180.0]).translate([0.0, -20.0, 0.0])
    bot_eye = make_jump_ring_eyelet(0.0, -45.5, outer_r=6.4, hole_r=3.0, z_base=0.0, z_top=5.2, bevel=0.8, n_seg=34)
    dividers = mirror_x_union(_beveled_bar_2d((22.0, -18.0), (22.0, 18.0), width=5.6, z_thick=6.8, bevel=1.0))
    ctr_pad = _beveled_poly(_regular_poly(24, 19.5, 25.0), z_thick=6.2, bevel=1.2, name="lc_bk_cp")
    cab_ring = _beveled_ring_ribbon(10.5, 15.0, 15.8, 20.5, z_foot=4.2, z_rim=9.4, z_floor=7.4, n_seg=56, name="lc_bk_cr")
    cab = make_domed_bead_mm(0.0, 0.0, 10.2, 14.6, z_base=4.2, z_foot=7.8, z_peak=12.6, n_ang=36, n_rad=10)
    prongs = union_all([
        _faceted_radial_spike(10.0, 18.5, ang, 3.2, z_thick=8.8, z_peak=10.6)
        for ang in (42.0, 138.0, 222.0, 318.0)
    ])

    solid = clip_flat_back_mm(mirror_x_union(arch_r) + fin_top + bot_drop + bot_eye + dividers + ctr_pad + cab_ring + cab + prongs)
    solid = add_flat_brooch_rig_mm(solid, magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(-22.0, 0.0), (22.0, 0.0)])
    return _ground_manifold(solid)


def _c040_p01_gothic_vine_collar_tip() -> mf.Manifold:
    """Luocha's swept triangular gothic vine collar tip with domed emerald bead."""
    poly = _ensure_ccw(np.array([[0.0, 18.0], [-14.0, -14.0], [14.0, -14.0]], dtype=np.float64))
    base = _beveled_poly(poly, z_thick=5.4, bevel=1.1, name="lc_p1_b")
    vine_r = _ribbon_from_centerline([(0.0, 12.0), (8.0, 0.0), (11.0, -10.0)], [2.6, 3.0, 2.2], prof_baroque_keel(2.8, 7.2), n_s=26, n_u=14, name="lc_p1_v")
    bead = make_domed_bead_mm(0.0, -4.0, 4.4, 5.6, z_base=2.8, z_foot=5.8, z_peak=8.8, n_ang=22, n_rad=7)
    solid = clip_flat_back_mm(base + mirror_x_union(vine_r) + bead)
    solid = apply_click_in_clip_slot(solid, 0.0, -2.0, tang_w=6.4, tang_h=2.2, slot_depth_y=11.0, z_floor=1.2, open_dir="-y")
    return _ground_manifold(solid)


def _c040_p02_coffin_reliquary_chain_fob() -> mf.Manifold:
    """Luocha's miniature beveled hexagonal coffin charm with raised gothic cross."""
    coffin = _ensure_ccw(np.array([[0.0, 17.0], [-10.0, 9.0], [-7.5, -15.0], [0.0, -18.0], [7.5, -15.0], [10.0, 9.0]], dtype=np.float64))
    body = _beveled_poly(coffin, z_thick=5.6, bevel=1.2, name="lc_p2_b")
    cross = _beveled_bar_2d((0.0, -12.0), (0.0, 12.0), width=3.4, z_thick=7.4, bevel=0.7) + _beveled_bar_2d((-6.5, 4.0), (6.5, 4.0), width=3.2, z_thick=7.4, bevel=0.7)
    e_top = make_jump_ring_eyelet(0.0, 19.5, outer_r=3.8, hole_r=1.8, z_base=0.0, z_top=4.4, bevel=0.6, n_seg=26)
    e_bot = make_jump_ring_eyelet(0.0, -20.5, outer_r=3.6, hole_r=1.7, z_base=0.0, z_top=4.2, bevel=0.6, n_seg=26)
    solid = clip_flat_back_mm(body + cross + e_top + e_bot)
    solid = apply_magnet_pocket(solid, 0.0, 0.0, dia=6.2, depth=1.9)
    return _ground_manifold(solid)


def _c040_p03_merchant_coat_frogging_toggle() -> mf.Manifold:
    """Luocha's elongated baroque coat-button toggle bar with fluted collar rings."""
    bar = _sculpted_half_cylinder_tube(0.0, -19.0, 38.0, 5.2, z_foot=1.8, z_peak=7.6, n_s=32, n_u=18, collar_fracs=(0.22, 0.50, 0.78), collar_add=1.2, name="lc_p3_b").rotate([0.0, 0.0, 90.0])
    caps = mirror_x_union(make_domed_bead_mm(19.5, 0.0, 4.6, 5.0, z_base=0.0, z_foot=2.2, z_peak=6.6, n_ang=18, n_rad=6))
    solid = clip_flat_back_mm(bar + caps)
    solid = apply_recessed_stitch_tunnel(solid, 0.0, 0.0, axis="x")
    return _ground_manifold(solid)


def _c040_p04_emerald_leaf_cuff_stud() -> mf.Manifold:
    """Luocha's sculpted proud twin-leaf diamond cufflink stud with faceted emerald core."""
    pad = _beveled_poly(_regular_poly(20, 9.5, 11.5), z_thick=4.6, bevel=0.9, name="lc_p4_p")
    leaves = union_all([
        _sculpted_petal(14.8, 9.6, z_foot=4.2, z_peak=7.8, cup_dip=0.14, n_s=22, n_u=14, z_bottom=3.4).rotate([0.0, 0.0, deg])
        for deg in (0.0, 180.0)
    ])
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.2, 6.2, z_base=4.2, z_girdle=7.6, z_apex=10.6)
    solid = clip_flat_back_mm(leaves + pad + gem)
    solid = apply_magnet_pocket(solid, 0.0, 0.0, dia=6.2, depth=1.9)
    return _ground_manifold(solid)


def build_c040_spec() -> dict:
    return {
        "code": "C040",
        "slug": "Luocha",
        "name": "Luocha (Travelling Merchant — Xianzhou)",
        "palette": ["#DEC068", "#2B6E5C"],
        "notes": "Canonical Travelling Merchant kit featuring Luocha's pierced baroque coiled-vine gold filigree chest mantle clasp, tall coffin-key gothic cross medallion & chain fob, asymmetric curved gold-braid shoulder drape ornament, and horizontal coffin-frame amber cabochon belt buckle, plus gothic vine collar tips, reliquary chain fobs, coat frogging toggles, and emerald leaf cuff studs.",
        "flagged": [],
        "parts": [
            {"id": "H01", "slug": "Coiled_Vine_Filigree_Mantle_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Upper Chest Mantle Clasp", "mount": "28mm brooch pin bay + Ø8x2mm magnet + 2x flush stitch tunnels", "plate_group": "main",
             "builder": _c040_h01_coiled_vine_mantle_clasp},
            {"id": "H02", "slug": "Coffin_Key_Gothic_Cross_Medallion", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Chest / Waist Reliquary Pendant", "mount": "Top suspension bail + Ø8x2mm magnet + 2x flush stitch tunnels", "plate_group": "main",
             "builder": _c040_h02_coffin_key_gothic_cross},
            {"id": "H03", "slug": "Gold_Braid_Shoulder_Ornament_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": False,
             "zone": "Asymmetric Right Shoulder Drape", "mount": "3x Hidden 12mm underside shoulder strap bridges", "plate_group": "main",
             "builder": _c040_h03_gold_braid_shoulder_curved},
            {"id": "H04", "slug": "Amber_Cabochon_Waist_Belt_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Front Coat Waist Belt", "mount": "Dual pierced coffin belt slots + Ø8x2mm magnet + 2x stitch tunnels", "plate_group": "accent",
             "builder": _c040_h04_amber_cabochon_belt_buckle},
            {"id": "P01", "slug": "Gothic_Vine_Collar_Tip", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Coat Collar Lapels (L/R)", "mount": "Hidden rear click-in collar pinch-clip slot", "plate_group": "main",
             "builder": _c040_p01_gothic_vine_collar_tip},
            {"id": "P02", "slug": "Coffin_Reliquary_Chain_Fob", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Belt & Sash Hanging Chains", "mount": "Top/bottom eyelets + flush Ø6x2mm rear magnet pocket", "plate_group": "accent",
             "builder": _c040_p02_coffin_reliquary_chain_fob},
            {"id": "P03", "slug": "Merchant_Coat_Frogging_Toggle", "qty": 4, "hero": False, "curved": False, "symmetric": True,
             "zone": "Front Coat Closures", "mount": "Flush Z=0 rear stitch tunnel", "plate_group": "main",
             "builder": _c040_p03_merchant_coat_frogging_toggle},
            {"id": "P04", "slug": "Emerald_Leaf_Cuff_Stud", "qty": 4, "hero": False, "curved": False, "symmetric": True,
             "zone": "Sleeve Cuffs & Gloves", "mount": "Flush Ø6x2mm rear magnet pocket", "plate_group": "accent",
             "builder": _c040_p04_emerald_leaf_cuff_stud},
        ],
    }


# ===========================================================================
# C041 — Huohuo (Ten-Lords Commission)
# ===========================================================================
def _c041_h01_judge_hat_talisman_twin_bell() -> mf.Manifold:
    """Huohuo's asymmetric Ten-Lords judge-hat talisman badge & twin-bell hair clip."""
    # Left side: vertical stepped Ten-Lords paper talisman seal plaque with notched ribbon bottom & engraved glyph zigzags!
    tal_poly = _ensure_ccw(np.array([
        [-42.0, 36.0], [-42.0, -48.0], [-24.0, -38.0], [-6.0, -48.0], [-6.0, 36.0]
    ], dtype=np.float64))
    talisman = _beveled_poly(tal_poly, z_thick=5.8, bevel=1.1, name="hh_tl_pl")
    # _beveled_frame_from_poly uses additive height: z_top = 3.0 + 4.0 = 7.0mm (clean +1.2mm border below 9.0mm glyph!)
    tal_rim = _beveled_frame_from_poly(_rounded_rect_poly(30.0, 68.0, 2.5, cx=-24.0, cy=-2.0), ring_w=3.2, z_thick=4.0, bevel=0.7, z_base=3.0, name="hh_tl_rm")
    # Raised Taoist talisman calligraphic zigzag stroke motif standing +2.0mm PROUD above tal_rim!
    glyph = _ribbon_from_centerline(
        [(-24.0, 24.0), (-15.0, 14.0), (-33.0, 4.0), (-15.0, -8.0), (-32.0, -20.0), (-24.0, -30.0)],
        [2.4, 2.6, 2.6, 2.6, 2.4, 2.0],
        prof_baroque_keel(z_foot=5.2, z_peak_fn=9.0, sharpness=0.72),
        n_s=58, n_u=16, name="hh_tl_gl",
    )
    # Top cloud-scroll hat-crest yoke sweeping from talisman over to the right twin bells!
    yoke = _ribbon_from_centerline(
        [(-34.0, 36.0), (-12.0, 46.0), (14.0, 42.0), (36.0, 28.0)],
        [4.8, 6.2, 5.4, 3.8],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=8.2, z_rim_out=8.5, z_floor=5.8),
        n_s=54, n_u=20, name="hh_tl_yk",
    )
    # Two staggered hanging spherical/fluted Xianzhou jingle bells on the right (+X) connected via rigid drop cords!
    cord_1 = _beveled_bar_2d((16.0, 42.0), (16.0, 12.0), width=4.6, z_thick=5.6, bevel=0.8)
    cord_2 = _beveled_bar_2d((34.0, 30.0), (34.0, -6.0), width=4.6, z_thick=5.6, bevel=0.8)
    bell_1 = make_domed_bead_mm(16.0, 6.0, 11.5, 11.5, z_base=0.0, z_foot=2.4, z_peak=10.6, n_ang=32, n_rad=10)
    bell_2 = make_domed_bead_mm(34.0, -12.0, 12.5, 12.5, z_base=0.0, z_foot=2.4, z_peak=11.0, n_ang=32, n_rad=10)
    # Curved arched equatorial collar bands riding +1.2mm PROUD across the bell domes + lower-hemisphere mouth slits!
    b1_band = _ribbon_from_centerline(
        [(4.6, 6.0), (10.3, 6.0), (16.0, 6.0), (21.7, 6.0), (27.4, 6.0)],
        [2.0, 2.2, 2.3, 2.2, 2.0],
        prof_baroque_keel(z_foot=3.2, z_peak_fn=lambda s: 5.6 + 6.8 * math.sin(s * math.pi), sharpness=0.65),
        n_s=44, n_u=16, name="hh_b1_bd",
    )
    b2_band = _ribbon_from_centerline(
        [(21.6, -12.0), (27.8, -12.0), (34.0, -12.0), (40.2, -12.0), (46.4, -12.0)],
        [2.0, 2.2, 2.3, 2.2, 2.0],
        prof_baroque_keel(z_foot=3.2, z_peak_fn=lambda s: 5.8 + 7.0 * math.sin(s * math.pi), sharpness=0.65),
        n_s=44, n_u=16, name="hh_b2_bd",
    )
    slit_1 = _beveled_bar_2d((16.0, -4.0), (16.0, 2.2), width=2.2, z_thick=6.0, bevel=0.3, z_base=6.8)
    slit_2 = _beveled_bar_2d((34.0, -23.0), (34.0, -16.2), width=2.2, z_thick=6.0, bevel=0.3, z_base=7.0)
    crown_gem = make_faceted_diamond_gem_mm(-24.0, 38.0, 4.8, 6.8, z_base=4.2, z_girdle=7.8, z_apex=10.8)

    solid = clip_flat_back_mm((talisman + tal_rim + glyph + yoke + cord_1 + cord_2 + bell_1 + bell_2 + b1_band + b2_band + crown_gem) - slit_1 - slit_2)
    solid = add_flat_brooch_rig_mm(
        solid,
        hair_clip_xy=(-24.0, 4.0),
        magnets_xy=[(-24.0, -20.0, 8.2)],
        stitches_xy=[(16.0, 6.0)],
    )
    return _ground_manifold(solid)


def _c041_h02_cloud_scroll_jade_collar_lock() -> mf.Manifold:
    """Huohuo's pierced Xianzhou Changming-Suo longevity jade collar lock with tall shackle & 3 hanging bells."""
    # Tall classic Chinese longevity-lock arched top shackle loop with wide open pierced neck-arch!
    shackle = _ribbon_from_centerline(
        [(-30.0, 4.0), (-28.0, 36.0), (0.0, 50.0), (28.0, 36.0), (30.0, 4.0)],
        [5.0, 5.2, 5.6, 5.2, 5.0],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=7.8, z_rim_out=8.2, z_floor=5.4),
        n_s=72, n_u=22, name="hh_lk_sh",
    )
    # Scalloped ruyi-cloud lock body beneath the shackle
    lock_poly = _subdivide_polygon(np.array([
        [-48.0, 6.0], [-56.0, -8.0], [-42.0, -24.0], [-18.0, -28.0], [0.0, -32.0],
        [18.0, -28.0], [42.0, -24.0], [56.0, -8.0], [48.0, 6.0], [26.0, 10.0], [-26.0, 10.0]
    ], dtype=np.float64), max_edge=4.0)
    lock_body = _beveled_poly(lock_poly, z_thick=6.0, bevel=1.3, name="hh_lk_bd")
    cloud_r = _sculpted_cloud_curl(18.0, -22.0, scale=1.22, flip_x=False, z_foot=3.2, z_peak=8.6)
    bez = make_beveled_diamond_bezel_mm(0.0, -10.0, 13.0, 16.5, 9.2, 12.0, 5.2, 7.2, z_base=3.4, z_skirt=6.6, z_ridge=10.2, z_groove=7.0)
    gem = make_faceted_diamond_gem_mm(0.0, -10.0, 5.0, 6.8, z_base=5.2, z_girdle=8.6, z_apex=12.0)
    # 3 suspended sculpted golden longevity-lock bell drops below (-Y) creating iconic multi-drop silhouette!
    bell_rods = union_all([
        _beveled_bar_2d((bx, -26.0), (bx, by), width=4.4, z_thick=5.4, bevel=0.8)
        for (bx, by) in [(-30.0, -40.0), (0.0, -46.0), (30.0, -40.0)]
    ])
    bell_c = make_domed_bead_mm(0.0, -52.0, 8.8, 8.8, z_base=0.0, z_foot=2.4, z_peak=9.2, n_ang=26, n_rad=8)
    bell_s = mirror_x_union(make_domed_bead_mm(30.0, -46.0, 7.6, 7.6, z_base=0.0, z_foot=2.4, z_peak=8.4, n_ang=24, n_rad=8))

    solid = clip_flat_back_mm(shackle + lock_body + mirror_x_union(cloud_r) + bez + gem + bell_rods + bell_c + bell_s)
    solid = add_flat_brooch_rig_mm(
        solid,
        brooch_xy=(0.0, -10.0), brooch_len=28.0, brooch_axis="x",
        magnets_xy=[(0.0, -10.0, 8.2)],
        stitches_xy=[(-28.0, -8.0), (28.0, -8.0)],
    )
    return _ground_manifold(solid)


def _c041_h03_spirit_incense_burner_fob() -> mf.Manifold:
    """Huohuo's sculpted tripod spirit-banner incense burner pendant fob."""
    # Unmistakable tripod bronze incense censer silhouette with rising ghost-flame spire & dragon-ear handles!
    # Bulbous ribbed bronze censer bowl
    bowl_poly = _subdivide_polygon(np.array([
        [-24.0, 14.0], [-30.0, -4.0], [-24.0, -22.0], [0.0, -28.0], [24.0, -22.0], [30.0, -4.0], [24.0, 14.0]
    ], dtype=np.float64), max_edge=3.6)
    bowl = _beveled_poly(bowl_poly, z_thick=7.6, bevel=2.0, center_peak_add=2.2, name="hh_cn_bw")
    lip = _beveled_bar_2d((-28.0, 14.0), (28.0, 14.0), width=7.6, z_thick=8.6, bevel=1.4)
    # Twin curved dragon-ear side handles (pierced loops!)
    ear_r = _ribbon_from_centerline(
        [(24.0, 14.0), (38.0, 22.0), (42.0, 4.0), (36.0, -10.0), (24.0, -8.0)],
        [3.6, 4.2, 4.0, 3.8, 3.4],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=7.6, z_rim_out=8.0, z_floor=5.4),
        n_s=48, n_u=18, name="hh_cn_er",
    )
    # Rising pierced heliobus flame-wisp spire crowning the censer lid (+Y)
    flame_c = _sculpted_petal(32.0, 16.0, z_foot=2.2, z_peak=9.2, cup_dip=0.12, n_s=32, n_u=16).translate([0.0, 16.0, 0.0])
    flame_r = _ribbon_from_centerline(
        [(10.0, 16.0), (22.0, 30.0), (14.0, 48.0), (4.0, 56.0)],
        [3.4, 4.0, 3.2, 1.4],
        prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=8.2),
        n_s=44, n_u=18, name="hh_cn_fr",
    )
    # 3 flared tripod feet + suspended jade ring eyelet at bottom (-Y)
    foot_c = _beveled_bar_2d((0.0, -24.0), (0.0, -44.0), width=7.2, z_thick=6.8, bevel=1.1)
    foot_r = _beveled_bar_2d((16.0, -20.0), (26.0, -42.0), width=6.6, z_thick=6.6, bevel=1.1)
    bot_ring = _beveled_ring_ribbon(6.8, 6.8, 12.2, 12.2, z_foot=1.8, z_rim=6.6, z_floor=4.6, n_seg=48, cy=-50.0, name="hh_cn_br")
    top_eye = make_jump_ring_eyelet(0.0, 56.0, outer_r=5.8, hole_r=2.8, z_base=0.0, z_top=5.0, bevel=0.75, n_seg=32)
    gem = make_faceted_diamond_gem_mm(0.0, -4.0, 5.6, 8.0, z_base=5.8, z_girdle=9.4, z_apex=12.6)

    solid = clip_flat_back_mm(bowl + lip + mirror_x_union(ear_r + flame_r + foot_r) + flame_c + foot_c + bot_ring + top_eye + gem)
    solid = add_flat_brooch_rig_mm(solid, magnets_xy=[(0.0, -4.0, 8.2)], stitches_xy=[(-14.0, -4.0), (14.0, -4.0)])
    return _ground_manifold(solid)


def _c041_h04_judge_robe_jade_knot_clasp() -> mf.Manifold:
    """Huohuo's pierced Ten-Lords interlocking Pan-Chang Chinese endless-knot waist clasp."""
    # Open-lattice Pan-Chang Chinese knot frame: 4 sweeping outer corner ear loops + diamond cross-lattice!
    ear_tr = _beveled_ring_ribbon(7.6, 7.6, 13.4, 13.4, z_foot=2.0, z_rim=7.8, z_floor=5.4, n_seg=48, cx=28.0, cy=28.0, name="hh_kn_tr")
    ear_br = _beveled_ring_ribbon(7.6, 7.6, 13.4, 13.4, z_foot=2.0, z_rim=7.8, z_floor=5.4, n_seg=48, cx=28.0, cy=-28.0, name="hh_kn_br")
    # Interlocking diagonal braided lattice bars creating true pierced Panchang negative-space windows!
    bars = union_all([
        _beveled_bar_2d((-32.0, 16.0), (16.0, -32.0), width=5.6, z_thick=6.8, bevel=1.0),
        _beveled_bar_2d((-16.0, 32.0), (32.0, -16.0), width=5.6, z_thick=6.8, bevel=1.0),
        _beveled_bar_2d((-32.0, -16.0), (16.0, 32.0), width=5.6, z_thick=6.8, bevel=1.0),
        _beveled_bar_2d((-16.0, -32.0), (32.0, 16.0), width=5.6, z_thick=6.8, bevel=1.0),
        _beveled_bar_2d((-24.0, 28.0), (24.0, 28.0), width=5.2, z_thick=6.4, bevel=0.9),
        _beveled_bar_2d((-24.0, -28.0), (24.0, -28.0), width=5.2, z_thick=6.4, bevel=0.9),
    ])
    # Central carved Ten-Lords square jade seal plaque + faceted spirit bead
    seal = _beveled_poly(_rounded_rect_poly(24.0, 24.0, 3.0), z_thick=7.4, bevel=1.3, name="hh_kn_sl")
    seal_gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.8, 5.8, z_base=5.0, z_girdle=8.6, z_apex=11.6)
    eyelets = union_all([
        make_jump_ring_eyelet(ex, -44.5, outer_r=4.4, hole_r=2.0, z_base=0.0, z_top=4.6, bevel=0.7, n_seg=30)
        for ex in (-28.0, 28.0)
    ])

    solid = clip_flat_back_mm(mirror_x_union(ear_tr + ear_br) + bars + seal + seal_gem + eyelets)
    solid = add_flat_brooch_rig_mm(
        solid,
        brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="x",
        magnets_xy=[(0.0, 0.0, 8.2)],
        stitches_xy=[(0.0, 28.0), (0.0, -28.0)],
    )
    return _ground_manifold(solid)


def _c041_p01_talisman_tag_charm() -> mf.Manifold:
    """Huohuo's miniature notched Ten-Lords paper talisman charm with zigzag glyph."""
    poly = _ensure_ccw(np.array([[-9.5, 16.0], [-9.5, -16.0], [0.0, -11.0], [9.5, -16.0], [9.5, 16.0]], dtype=np.float64))
    body = _beveled_poly(poly, z_thick=5.2, bevel=1.0, name="hh_p1_b")
    glyph = _ribbon_from_centerline([(0.0, 11.0), (5.0, 4.0), (-5.0, -2.0), (4.0, -8.0)], [1.8, 1.8, 1.8, 1.6], prof_baroque_keel(3.6, 7.2), n_s=32, n_u=14, name="hh_p1_g")
    eye = make_jump_ring_eyelet(0.0, 18.8, outer_r=3.8, hole_r=1.8, z_base=0.0, z_top=4.4, bevel=0.6, n_seg=26)
    solid = clip_flat_back_mm(body + glyph + eye)
    solid = apply_magnet_pocket(solid, 0.0, 2.0, dia=6.2, depth=1.9)
    return _ground_manifold(solid)


def _c041_p02_spirit_jingle_bell_finial() -> mf.Manifold:
    """Huohuo's hemispherical split-mouth Xianzhou golden jingle bell tassel cap with proud arched equator band."""
    dome = make_domed_bead_mm(0.0, 0.0, 11.5, 11.5, z_base=0.0, z_foot=2.4, z_peak=9.8, n_ang=32, n_rad=10)
    band = _ribbon_from_centerline(
        [(-11.4, 0.0), (-5.7, 0.0), (0.0, 0.0), (5.7, 0.0), (11.4, 0.0)],
        [1.9, 2.1, 2.2, 2.1, 1.9],
        prof_baroque_keel(z_foot=3.0, z_peak_fn=lambda s: 5.2 + 6.4 * math.sin(s * math.pi), sharpness=0.65),
        n_s=40, n_u=16, name="hh_p2_bd",
    )
    eye = make_jump_ring_eyelet(0.0, 13.8, outer_r=4.0, hole_r=1.9, z_base=0.0, z_top=4.4, bevel=0.65, n_seg=28)
    slit = _beveled_bar_2d((0.0, -10.0), (0.0, -3.5), width=2.0, z_thick=5.5, bevel=0.2, z_base=6.4)
    solid = clip_flat_back_mm((dome + band + eye) - slit)
    solid = apply_magnet_pocket(solid, 0.0, 0.0, dia=6.2, depth=1.9)
    return _ground_manifold(solid)


def _c041_p03_ten_lords_collar_cloud_pin() -> mf.Manifold:
    """Huohuo's compact ruyi-cloud judge collar lapel clasp."""
    c_r = _sculpted_cloud_curl(2.5, -8.0, scale=0.84, flip_x=False, z_foot=2.0, z_peak=6.6)
    pad = _beveled_poly(_regular_poly(16, 13.5, 11.5), z_thick=5.2, bevel=1.0, name="hh_p3_p")
    bead = make_domed_bead_mm(0.0, 1.5, 4.4, 5.2, z_base=2.8, z_foot=5.8, z_peak=8.4, n_ang=20, n_rad=7)
    solid = clip_flat_back_mm(pad + mirror_x_union(c_r) + bead)
    solid = apply_click_in_clip_slot(solid, 0.0, 0.0, tang_w=6.4, tang_h=2.2, slot_depth_y=11.0, z_floor=1.2, open_dir="-y")
    return _ground_manifold(solid)


def _c041_p04_judge_sash_knot_button() -> mf.Manifold:
    """Huohuo's carved circular jade coin-knot button with flush central square aperture relief."""
    ring = _beveled_ring_ribbon(6.2, 6.2, 12.8, 12.8, z_foot=2.0, z_rim=6.6, z_floor=4.8, n_seg=48, name="hh_p4_r")
    back = _beveled_poly(_regular_poly(32, 11.8), z_thick=4.4, bevel=0.8, name="hh_p4_b")
    # _beveled_frame_from_poly uses additive height: z_top = 2.4 + 3.8 = 6.2mm (flush inside 6.6mm coin ring!)
    sq = _beveled_frame_from_poly(_rounded_rect_poly(10.0, 10.0, 1.2), ring_w=2.4, z_thick=3.8, bevel=0.5, z_base=2.4, name="hh_p4_s")
    solid = clip_flat_back_mm(ring + back + sq)
    solid = apply_recessed_stitch_tunnel(solid, 0.0, 0.0, axis="x")
    return _ground_manifold(solid)


def build_c041_spec() -> dict:
    return {
        "code": "C041",
        "slug": "Huohuo",
        "name": "Huohuo (Ten-Lords Commission)",
        "palette": ["#5AC49A", "#E2BA52"],
        "notes": "Canonical Ten-Lords Commission kit featuring Huohuo's asymmetric judge-hat talisman seal & twin-bell hair clip, pierced Changming-Suo cloud-scroll jade collar lock, sculpted tripod ghost-flame incense burner pendant fob, and open-lattice Pan-Chang Chinese knot waist clasp, plus talisman charms, split-mouth jingle bells, cloud collar clasps, and jade coin buttons. Organic Foxian ears and ghostly heliobus Mr. Tail are cleanly flagged for soft-craft / manual sculpt.",
        "flagged": [
            {
                "name": "Huohuo Foxian Fluffy Ears",
                "print_qty": 1,
                "ref_file": "01_huohuo_wiki_character_reference_sheet_huohuo_1.jpg",
                "reason": "Soft fur-lined sage-green Foxian canine/fox ears with layered hair tufts — soft-craft faux fur rather than rigid FDM (0 Tripo).",
                "crop_frac": (0.06, 0.08, 0.25, 0.26),
            },
            {
                "name": "Mr. Tail Ghostly Spirit Tail",
                "print_qty": 1,
                "ref_file": "02_huohuo_wiki_character_reference_sheet_huohuo_2.jpg",
                "reason": "Organic wispy translucent teal heliobus ghost-flame fox tail with expressive spirit faces — cleanly flagged rather than rigid FDM or clear resin (0 Tripo).",
                "crop_frac": (0.16, 0.16, 0.84, 0.59),
            },
        ],
        "parts": [
            {"id": "H01", "slug": "Judge_Hat_Talisman_Twin_Bell_Clip", "qty": 1, "hero": True, "curved": False, "symmetric": False,
             "zone": "Judge Hat Side Talisman & Bells", "mount": "Dead-flat Z=0 MW_66 hair-clip tunnel + Ø8x2mm magnet + stitch tunnel", "plate_group": "accent",
             "builder": _c041_h01_judge_hat_talisman_twin_bell},
            {"id": "H02", "slug": "Cloud_Scroll_Jade_Collar_Lock", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Front Collar Longevity Lock", "mount": "28mm brooch pin bay + Ø8x2mm magnet + 2x stitch tunnels + 3x eyelets", "plate_group": "main",
             "builder": _c041_h02_cloud_scroll_jade_collar_lock},
            {"id": "H03", "slug": "Spirit_Incense_Burner_Pendant_Fob", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Waist Spirit-Banner Censer Fob", "mount": "Top suspension eyelet + bottom ring + Ø8x2mm magnet + 2x stitch tunnels", "plate_group": "accent",
             "builder": _c041_h03_spirit_incense_burner_fob},
            {"id": "H04", "slug": "Judge_Robe_Jade_Knot_Waist_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Pleated Robe Waist Sash Clasp", "mount": "28mm brooch pin bay + Ø8x2mm magnet + 2x stitch tunnels + 2x eyelets", "plate_group": "main",
             "builder": _c041_h04_judge_robe_jade_knot_clasp},
            {"id": "P01", "slug": "Talisman_Tag_Charm", "qty": 2, "hero": False, "curved": False, "symmetric": False,
             "zone": "Hat & Belt Hanging Tags", "mount": "Top eyelet + flush Ø6x2mm rear magnet pocket", "plate_group": "accent",
             "builder": _c041_p01_talisman_tag_charm},
            {"id": "P02", "slug": "Spirit_Jingle_Bell_Finial", "qty": 4, "hero": False, "curved": False, "symmetric": True,
             "zone": "Sleeve & Waist Bell Tassels", "mount": "Top eyelet + flush Ø6x2mm rear magnet pocket", "plate_group": "accent",
             "builder": _c041_p02_spirit_jingle_bell_finial},
            {"id": "P03", "slug": "Ten_Lords_Collar_Cloud_Pin", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Judge Robe Collar Tips (L/R)", "mount": "Hidden rear click-in collar pinch-clip slot", "plate_group": "main",
             "builder": _c041_p03_ten_lords_collar_cloud_pin},
            {"id": "P04", "slug": "Judge_Sash_Knot_Button", "qty": 4, "hero": False, "curved": False, "symmetric": True,
             "zone": "Robe Closures & Sash Trim", "mount": "Flush Z=0 rear stitch tunnel", "plate_group": "main",
             "builder": _c041_p04_judge_sash_knot_button},
        ],
    }


# ===========================================================================
# C042 — Gallagher (Penacony — Bloodhound Family)
# ===========================================================================
def _c042_h01_bloodhound_family_lapel_badge() -> mf.Manifold:
    """Gallagher's Bloodhound Family brass hound-crest & Penacony half-cog lapel badge."""
    # Upper Penacony 7-tooth semicircular clockwork gear halo crowning tall pointed hound ears!
    gear_arc_pts = [(36.0 * math.cos(a), 14.0 + 36.0 * math.sin(a)) for a in np.linspace(0.05 * math.pi, 0.95 * math.pi, 13)]
    gear_arc = _ribbon_from_centerline(
        gear_arc_pts, 4.6,
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=7.6, z_rim_out=8.0, z_floor=5.4),
        n_s=58, n_u=20, name="gl_bh_ga",
    )
    teeth = union_all([
        _faceted_radial_spike(36.0, 45.5, deg, 4.0, z_thick=6.2, z_peak=8.2).translate([0.0, 14.0, 0.0])
        for deg in np.linspace(22.0, 158.0, 7)
    ])
    # Bold angular Art-Deco Bloodhound pointed-ear & jagged jaw chevron crest
    ear_r = _ribbon_from_centerline(
        [(10.0, 16.0), (24.0, 46.0), (34.0, 12.0), (26.0, -14.0)],
        [4.2, 5.2, 5.0, 3.8],
        prof_baroque_keel(z_foot=2.0, z_peak_fn=lambda s: 7.4 + 1.8 * math.sin(s * math.pi), sharpness=0.72),
        n_s=54, n_u=18, name="gl_bh_er",
    )
    # Central stepped hound-snout chevron shield + spiked collar bar + scrolled bottom banner!
    snout = _beveled_poly(_ensure_ccw(np.array([
        [0.0, 26.0], [-18.0, 12.0], [-14.0, -18.0], [0.0, -34.0], [14.0, -18.0], [18.0, 12.0]
    ], dtype=np.float64)), z_thick=6.8, bevel=1.4, center_peak_add=1.6, name="gl_bh_sn")
    collar_bar = _beveled_bar_2d((-34.0, -24.0), (34.0, -24.0), width=8.6, z_thick=7.4, bevel=1.2)
    banner_r = _ribbon_from_centerline(
        [(0.0, -30.0), (20.0, -38.0), (42.0, -34.0)],
        [5.6, 5.2, 3.2],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=7.2, z_rim_out=7.6, z_floor=5.2),
        n_s=36, n_u=16, name="gl_bh_bn",
    )
    studs = union_all([
        _faceted_radial_spike(0.0, 6.2, -90.0, 3.0, z_thick=7.8, z_peak=10.2).translate([sx, -24.0, 0.0])
        for sx in (-20.0, -10.0, 0.0, 10.0, 20.0)
    ])
    eye_r = make_faceted_diamond_gem_mm(8.0, 8.0, 3.2, 4.8, z_base=5.2, z_girdle=8.4, z_apex=10.8, rot_deg=-20.0)

    solid = clip_flat_back_mm(gear_arc + teeth + mirror_x_union(ear_r + banner_r + eye_r) + snout + collar_bar + studs)
    solid = add_flat_brooch_rig_mm(
        solid,
        brooch_xy=(0.0, -4.0), brooch_len=28.0, brooch_axis="x",
        magnets_xy=[(0.0, -4.0, 8.2)],
        stitches_xy=[(0.0, 18.0), (0.0, -26.0)],
    )
    return _ground_manifold(solid)


def _c042_h02_bartender_pocket_watch_medallion() -> mf.Manifold:
    """Gallagher's Penacony Art-Deco bartender brass pocket-watch & chain-clasp medallion."""
    # Unmistakable classic pocket-watch silhouette: knurled top stem + wide pierced oval bow ring + stepped dial!
    dial_back = _beveled_poly(_regular_poly(64, 38.0), z_thick=5.8, bevel=1.3, name="gl_pw_bk")
    bezel = _beveled_ring_ribbon(29.5, 29.5, 40.0, 40.0, z_foot=2.2, z_rim=9.4, z_floor=6.6, n_seg=72, name="gl_pw_bz")
    # Tall knurled winding stem neck + crown knob + wide pierced pocket-watch bow ring (+Y)
    stem = _sculpted_half_cylinder_tube(0.0, 34.0, 18.0, 6.0, z_foot=2.0, z_peak=8.8, n_s=24, n_u=18, collar_fracs=(0.35, 0.72), collar_add=1.4, name="gl_pw_st")
    bow = _beveled_ring_ribbon(10.5, 11.5, 16.5, 17.5, z_foot=2.0, z_rim=7.8, z_floor=5.4, n_seg=56, cx=0.0, cy=61.0, name="gl_pw_bw")
    # 12 raised Art-Deco Roman/bar hour pips + crisp sculpted watch hands at 10:10!
    pips = union_all([
        _beveled_bar_2d(
            (22.0 * math.cos(k * math.pi / 6.0), 22.0 * math.sin(k * math.pi / 6.0)),
            (28.5 * math.cos(k * math.pi / 6.0), 28.5 * math.sin(k * math.pi / 6.0)),
            width=3.2 if k % 3 == 0 else 2.2, z_thick=8.0 if k % 3 == 0 else 7.4, bevel=0.5,
        )
        for k in range(12)
    ])
    hour_hand = _beveled_bar_2d((0.0, 0.0), (-15.0, 10.0), width=4.0, z_thick=9.2, bevel=0.8)
    min_hand = _beveled_bar_2d((0.0, 0.0), (20.0, 14.0), width=3.2, z_thick=9.6, bevel=0.7)
    cap_pin = make_domed_bead_mm(0.0, 0.0, 4.6, 4.6, z_base=4.0, z_foot=8.2, z_peak=11.4, n_ang=24, n_rad=8)
    # Twin side watch-chain attachment lugs + bottom Bloodhound finial lug
    side_eyes = mirror_x_union(make_jump_ring_eyelet(42.5, -8.0, outer_r=4.8, hole_r=2.2, z_base=0.0, z_top=5.0, bevel=0.75, n_seg=30))
    bot_lug = _faceted_radial_spike(36.0, 47.0, -90.0, 6.2, z_thick=6.2, z_peak=8.4)

    solid = clip_flat_back_mm(dial_back + bezel + stem + bow + pips + hour_hand + min_hand + cap_pin + side_eyes + bot_lug)
    solid = add_flat_brooch_rig_mm(
        solid,
        brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="x",
        magnets_xy=[(0.0, 0.0, 8.2)],
        stitches_xy=[(0.0, 20.0), (0.0, -20.0)],
    )
    return _ground_manifold(solid)


def _c042_h03_double_claw_harness_buckle() -> mf.Manifold:
    """Gallagher's rugged western-noir double-claw leather harness belt buckle."""
    # Notched industrial roller-buckle frame with TWO sculpted sweeping claw-prongs across pierced strap windows!
    outer_poly = _ensure_ccw(np.array([
        [-54.0, 26.0], [-44.0, 36.0], [44.0, 36.0], [54.0, 26.0],
        [54.0, -26.0], [44.0, -36.0], [-44.0, -36.0], [-54.0, -26.0],
    ], dtype=np.float64))
    frame = _beveled_frame_from_poly(outer_poly, ring_w=10.8, z_thick=7.8, bevel=1.5, name="gl_bk_fr")
    # Heavy knurled roller sleeve bar on left side (-X) + center prong-pivot post
    roller = _sculpted_half_cylinder_tube(-48.5, -28.0, 56.0, 6.2, z_foot=2.0, z_peak=10.6, n_s=36, n_u=20, collar_fracs=(0.18, 0.50, 0.82), collar_add=1.1, name="gl_bk_rl")
    mid_post = _beveled_bar_2d((8.0, -32.0), (8.0, 32.0), width=8.6, z_thick=7.6, bevel=1.2)
    # TWO bold sculpted sweeping brawler claw-prongs bridging cleanly from mid_post to left roller bar!
    claw_up = _ribbon_from_centerline(
        [(10.0, 13.0), (-12.0, 15.0), (-32.0, 13.5), (-48.0, 11.0)],
        [4.2, 4.6, 3.6, 2.4],
        prof_baroque_keel(z_foot=3.0, z_peak_fn=lambda s: 9.8 - 1.8 * s, sharpness=0.72),
        n_s=44, n_u=18, name="gl_bk_cu",
    )
    claw_lo = claw_up.scale([1.0, -1.0, 1.0])
    # 4 corner industrial hex bolt bosses + decorative side grip lugs
    bolts = union_all([
        _hex_bolt_boss(bx, by, 4.6, z_base=4.2, z_top=9.6)
        for (bx, by) in [(-44.0, 28.0), (44.0, 28.0), (-44.0, -28.0), (44.0, -28.0)]
    ])
    side_lugs = mirror_x_union(_beveled_bar_2d((52.0, -12.0), (60.0, -12.0), width=8.0, z_thick=6.4, bevel=1.0) + _beveled_bar_2d((52.0, 12.0), (60.0, 12.0), width=8.0, z_thick=6.4, bevel=1.0))

    solid = clip_flat_back_mm(frame + roller + mid_post + claw_up + claw_lo + bolts + side_lugs)
    solid = add_flat_brooch_rig_mm(solid, magnets_xy=[(8.0, 0.0, 8.2)], stitches_xy=[(8.0, 22.0), (8.0, -22.0)])
    return _ground_manifold(solid)


def _c042_h04_studded_brawler_cuff_curved() -> mf.Manifold:
    """Gallagher's curved open-sided twin-belt X-harness studded brawler wrist cuff."""
    # True open-sided X-harness brawler cuff: NO outer vertical frame walls! Huge open C-notches on BOTH left & right flanks!
    strap_up = _beveled_poly(_subdivide_polygon(_rounded_rect_poly(116.0, 16.0, 5.0, cy=34.0), max_edge=4.0), z_thick=5.6, bevel=1.2, bot_bevel=0.3, name="gl_cf_up")
    strap_lo = strap_up.scale([1.0, -1.0, 1.0])
    # Diagonal X-harness leather crossover straps meeting at the central Bloodhound buckle plate!
    x_strap_r = _ribbon_from_centerline(
        [(-34.0, -34.0), (0.0, 0.0), (34.0, 34.0)],
        [6.4, 7.2, 6.4],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=7.8, z_rim_out=8.2, z_floor=5.6),
        n_s=52, n_u=18, name="gl_cf_xr",
    )
    # Central proportional brass Bloodhound buckle clasp (z_top = 2.8 + 5.8 = 8.6mm, 2.0mm BELOW the 10.6mm studs!)
    mid_buck = _beveled_frame_from_poly(_subdivide_polygon(_rounded_rect_poly(24.0, 44.0, 3.0), max_edge=4.0), ring_w=5.0, z_thick=5.8, bevel=1.0, z_base=2.8, name="gl_cf_mb")
    mid_pin = mirror_x_union(_beveled_bar_2d((0.0, 0.0), (9.0, 0.0), width=4.6, z_thick=8.4, bevel=0.8))
    studs = union_all([
        make_faceted_diamond_gem_mm(sx, sy, 4.4, 4.4, z_base=3.4, z_girdle=6.2, z_apex=10.6, rot_deg=45.0)
        for sy in (-34.0, 34.0) for sx in (-46.0, -24.0, 0.0, 24.0, 46.0)
    ])
    flat = clip_flat_back_mm(strap_up + strap_lo + mirror_x_union(x_strap_r) + mid_buck + mid_pin + studs)
    bridges = [(0.0, 34.0, 14.0, 2.8, 9.6, "y"), (0.0, -34.0, 14.0, 2.8, 9.6, "y")]
    return _wrap_with_clean_bridges(flat, r_horiz=46.0, r_vert=None, bridge_specs=bridges, max_edge_mm=1.8)


def _c042_p01_vest_fob_chain_anchor() -> mf.Manifold:
    """Gallagher's Art-Deco stepped diamond vest-button chain anchor."""
    base = _beveled_poly(_regular_poly(8, 12.5, 14.5, phase_deg=22.5), z_thick=5.4, bevel=1.1, name="gl_p1_b")
    gem = make_faceted_diamond_gem_mm(0.0, 1.0, 4.6, 6.2, z_base=3.0, z_girdle=6.2, z_apex=8.8)
    eye = make_jump_ring_eyelet(0.0, -16.5, outer_r=4.2, hole_r=2.0, z_base=0.0, z_top=4.6, bevel=0.7, n_seg=28)
    solid = clip_flat_back_mm(base + gem + eye)
    solid = apply_magnet_pocket(solid, 0.0, 1.0, dia=6.2, depth=1.9)
    return _ground_manifold(solid)


def _c042_p02_bloodhound_collar_bar_clip() -> mf.Manifold:
    """Gallagher's beveled twin-claw necktie/collar bar clip."""
    bar = _beveled_bar_2d((-18.0, 0.0), (18.0, 0.0), width=7.6, z_thick=5.2, bevel=1.0)
    pad = _beveled_poly(_regular_poly(8, 9.5, 9.5, phase_deg=22.5), z_thick=6.0, bevel=1.0, name="gl_p2_p")
    bolts = mirror_x_union(_hex_bolt_boss(13.0, 0.0, 3.0, z_base=3.0, z_top=7.0))
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.0, 4.0, z_base=3.4, z_girdle=6.4, z_apex=8.8)
    solid = clip_flat_back_mm(bar + pad + bolts + gem)
    solid = apply_click_in_clip_slot(solid, 0.0, 0.0, tang_w=6.4, tang_h=2.2, slot_depth_y=11.0, z_floor=1.2, open_dir="-y")
    return _ground_manifold(solid)


def _c042_p03_bartender_waistcoat_button() -> mf.Manifold:
    """Gallagher's fluted domed vintage brass waistcoat button."""
    body = make_domed_bead_mm(0.0, 0.0, 11.8, 11.8, z_base=0.0, z_foot=3.2, z_peak=7.6, n_ang=32, n_rad=9)
    rim = _beveled_ring_ribbon(8.6, 8.6, 12.2, 12.2, z_foot=2.0, z_rim=6.6, z_floor=5.0, n_seg=44, name="gl_p3_r")
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 6.2, 6.2, 6.2, 2.2, 2.2, z_base=4.0, z_skirt=6.6, z_valley=7.2, z_apex=9.2)
    solid = clip_flat_back_mm(body + rim + star)
    solid = apply_recessed_stitch_tunnel(solid, 0.0, 0.0, axis="x")
    return _ground_manifold(solid)


def _c042_p04_harness_hex_rivet_keeper() -> mf.Manifold:
    """Gallagher's chunky beveled leather-harness strap keeper with dual hex rivets."""
    body = _beveled_poly(_rounded_rect_poly(30.0, 12.5, 2.5), z_thick=5.8, bevel=1.1, name="gl_p4_b")
    bolts = mirror_x_union(_hex_bolt_boss(9.5, 0.0, 3.4, z_base=3.6, z_top=7.8))
    solid = clip_flat_back_mm(body + bolts)
    solid = apply_recessed_stitch_tunnel(solid, 0.0, 0.0, axis="x")
    return _ground_manifold(solid)


def build_c042_spec() -> dict:
    return {
        "code": "C042",
        "slug": "Gallagher",
        "name": "Gallagher (Penacony — Bloodhound Family)",
        "palette": ["#C89A42", "#7C1E32"],
        "notes": "Canonical Penacony Bloodhound Family kit featuring Gallagher's brass Bloodhound cog-and-ear lapel badge, Penacony Art-Deco pocket-watch & bow chain medallion, heavy double-claw roller harness belt buckle, and curved notched studded brawler wrist cuffs, plus vest fob chain anchors, collar bar clips, fluted waistcoat buttons, and riveted strap keepers.",
        "flagged": [],
        "parts": [
            {"id": "H01", "slug": "Bloodhound_Family_Lapel_Badge", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Vest Lapel Family Crest", "mount": "28mm brooch pin bay + Ø8x2mm magnet + 2x flush stitch tunnels", "plate_group": "main",
             "builder": _c042_h01_bloodhound_family_lapel_badge},
            {"id": "H02", "slug": "Bartender_Pocket_Watch_Medallion", "qty": 1, "hero": True, "curved": False, "symmetric": False,
             "zone": "Waistcoat Pocket Watch Fob", "mount": "Top bow ring + 2x chain eyelets + 28mm brooch pin bay + Ø8x2mm magnet", "plate_group": "main",
             "builder": _c042_h02_bartender_pocket_watch_medallion},
            {"id": "H03", "slug": "Leather_Harness_Double_Claw_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": False,
             "zone": "Waist / Shoulder Harness Belt", "mount": "Dual pierced harness slots + Ø8x2mm magnet + 2x stitch tunnels", "plate_group": "accent",
             "builder": _c042_h03_double_claw_harness_buckle},
            {"id": "H04", "slug": "Studded_Brawler_Wrist_Cuff_Curved", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
             "zone": "Forearm Brawler Cuffs (L/R)", "mount": "2x Hidden 12mm underside forearm strap bridges", "plate_group": "accent",
             "builder": _c042_h04_studded_brawler_cuff_curved},
            {"id": "P01", "slug": "Brass_Vest_Fob_Chain_Anchor", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Waistcoat Chain Anchors (L/R)", "mount": "Bottom eyelet + flush Ø6x2mm rear magnet pocket", "plate_group": "main",
             "builder": _c042_p01_vest_fob_chain_anchor},
            {"id": "P02", "slug": "Bloodhound_Collar_Bar_Clip", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Shirt Collar & Tie Clasp", "mount": "Hidden rear click-in collar pinch-clip slot", "plate_group": "main",
             "builder": _c042_p02_bloodhound_collar_bar_clip},
            {"id": "P03", "slug": "Bartender_Waistcoat_Button", "qty": 6, "hero": False, "curved": False, "symmetric": True,
             "zone": "Waistcoat Front Closures", "mount": "Flush Z=0 rear stitch tunnel", "plate_group": "main",
             "builder": _c042_p03_bartender_waistcoat_button},
            {"id": "P04", "slug": "Harness_Hex_Rivet_Keeper", "qty": 4, "hero": False, "curved": False, "symmetric": True,
             "zone": "Leather Harness Strap Keepers", "mount": "Flush Z=0 rear stitch tunnel", "plate_group": "accent",
             "builder": _c042_p04_harness_hex_rivet_keeper},
        ],
    }


# ===========================================================================
# C043 — Gepard (Belobog — Silvermane Guards Captain)
# ===========================================================================
def _c043_h01_silvermane_winged_gorget_curved() -> mf.Manifold:
    """Gepard's wide curved Silvermane Guards Captain deep-V winged-shield gorget collar clasp."""
    # Deep sweeping U/V-shaped collar arc (`y=+38` at neck flanks dipping to `y=-40` shield tip!)
    collar_r = _ribbon_from_centerline(
        [(0.0, -14.0), (26.0, -4.0), (54.0, 20.0), (74.0, 42.0)],
        [9.5, 8.8, 7.6, 3.8],
        prof_concave_fluted_band(z_foot=2.2, z_rim_in=8.2, z_rim_out=8.6, z_floor=5.8),
        n_s=62, n_u=22, name="gp_gg_cr",
    )
    wf1 = _sculpted_feather(52.0, 13.0, bend_x=-5.0, z_foot=2.0, z_peak=8.4, n_s=42, n_u=18).rotate([0.0, 0.0, -52.0]).translate([20.0, 4.0, 0.0])
    wf2 = _sculpted_feather(42.0, 11.6, bend_x=-4.0, z_foot=2.0, z_peak=7.8, n_s=38, n_u=18).rotate([0.0, 0.0, -76.0]).translate([18.0, -4.0, 0.0])
    # Central pointed Belobog heater shield extending sharply downward (-Y)
    shield_poly = _ensure_ccw(np.array([
        [-19.0, 12.0], [-18.0, -16.0], [0.0, -42.0], [18.0, -16.0], [19.0, 12.0], [0.0, 18.0]
    ], dtype=np.float64))
    shield = _beveled_poly(_subdivide_polygon(shield_poly, max_edge=4.0), z_thick=6.8, bevel=1.5, center_peak_add=1.8, name="gp_gg_sh")
    frost_star = make_radial_star_mm(0.0, -8.0, 6, 13.0, 10.2, 5.0, z_base=4.2, z_skirt=7.4, z_valley=8.4, z_apex=12.0, phase_deg=90.0)
    rivets_r = union_all([_hex_bolt_boss(rx, ry, 2.8, z_base=3.4, z_top=8.8) for (rx, ry) in [(28.0, -2.0), (52.0, 18.0)]])
    flat = clip_flat_back_mm(mirror_x_union(collar_r + wf1 + wf2 + rivets_r) + shield + frost_star)
    bridges = [
        (0.0, -8.0, 14.0, 2.8, 10.0, "y"),
        (-44.0, 12.0, 12.0, 2.8, 9.6, "y"),
        (44.0, 12.0, 12.0, 2.8, 9.6, "y"),
    ]
    return _wrap_with_clean_bridges(flat, r_horiz=118.0, r_vert=190.0, bridge_specs=bridges, max_edge_mm=1.8)


def _c043_h02_belobog_cog_laurel_epaulet_curved() -> mf.Manifold:
    """Gepard's curved openwork Belobog half-cog crown & pierced laurel officer epaulet with 5 fringe bars."""
    # Openwork Belobog half-cog crown arched over a PIERCED laurel horseshoe frame + 5 dangling fringe bars!
    cog_ring = _beveled_ring_ribbon(22.0, 22.0, 31.0, 31.0, z_foot=2.2, z_rim=8.6, z_floor=6.0, n_seg=64, cy=28.0, name="gp_ep_cg")
    cog_teeth = union_all([
        _faceted_radial_spike(30.0, 42.5, deg, 4.6, z_thick=6.4, z_peak=8.6).translate([0.0, 28.0, 0.0])
        for deg in np.linspace(0.0, 180.0, 9)
    ])
    # Sweeping openwork flanking laurel-stem rails curving down to the officer fringe bar (giant pierced interior!)
    rail_r = _ribbon_from_centerline(
        [(26.0, 24.0), (34.0, 0.0), (38.0, -34.0)],
        [6.2, 6.8, 6.4],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=8.2, z_rim_out=8.6, z_floor=5.8),
        n_s=48, n_u=20, name="gp_ep_rl",
    )
    laurel_r = union_all([
        _sculpted_petal(18.0, 9.4, z_foot=2.4, z_peak=8.4, cup_dip=0.14, n_s=20, n_u=12).rotate([0.0, 0.0, deg]).translate([lx, ly, 0.0])
        for (lx, ly, deg) in [(32.0, 10.0, -28.0), (36.0, -8.0, -38.0), (38.0, -24.0, -48.0)]
    ])
    # Horizontal fringe crossbar + 5 bold widely separated hanging officer tassel bars (-Y)!
    fringe_bar = _beveled_bar_2d((-42.0, -34.0), (42.0, -34.0), width=10.4, z_thick=7.0, bevel=1.3)
    fringe = union_all([
        _sculpted_half_cylinder_tube(fx, -64.0, 30.0, 4.4, z_foot=2.0, z_peak=8.0, n_s=20, n_u=16, collar_fracs=(0.18, 0.82), collar_add=0.9, name=f"gp_fr_{i}")
        for i, fx in enumerate([-36.0, -18.0, 0.0, 18.0, 36.0])
    ])
    # Central vertical strut suspending a raised Belobog frost-star boss inside the pierced wreath!
    v_strut = _beveled_bar_2d((0.0, -34.0), (0.0, 56.0), width=8.6, z_thick=6.8, bevel=1.1)
    ctr_star = make_radial_star_mm(0.0, 4.0, 6, 17.0, 13.0, 6.2, z_base=3.0, z_skirt=6.6, z_valley=7.6, z_apex=11.8, phase_deg=90.0)
    flat = clip_flat_back_mm(cog_ring + cog_teeth + mirror_x_union(rail_r + laurel_r) + fringe_bar + fringe + v_strut + ctr_star)
    bridges = [
        (0.0, 26.0, 12.0, 2.8, 9.6, "y"),
        (-28.0, -34.0, 12.0, 2.8, 9.6, "y"),
        (28.0, -34.0, 12.0, 2.8, 9.6, "y"),
    ]
    return _wrap_with_clean_bridges(flat, r_horiz=82.0, r_vert=118.0, bridge_specs=bridges, max_edge_mm=1.8)


def _c043_h03_silvermane_frost_belt_buckle() -> mf.Manifold:
    """Gepard's pierced Silvermane octagonal frost-crest & laurel-scroll military belt buckle."""
    # Wide pierced octagonal fortress-shield buckle with curved sculpted laurel side arches & high-res fluted bezel!
    outer_poly = _ensure_ccw(np.array([
        [-56.0, 14.0], [-36.0, 34.0], [36.0, 34.0], [56.0, 14.0],
        [56.0, -14.0], [36.0, -34.0], [-36.0, -34.0], [-56.0, -14.0],
    ], dtype=np.float64))
    frame = _beveled_frame_from_poly(outer_poly, ring_w=8.6, z_thick=7.6, bevel=1.5, name="gp_bk_fr")
    bars = mirror_x_union(_beveled_bar_2d((26.0, -30.0), (26.0, 30.0), width=6.6, z_thick=7.4, bevel=1.1))
    # High-res fluted circular Silvermane gear-bezel + sculpted curved laurel side brackets (>5,000 genuine tris!)
    ctr_gear = _beveled_poly(_gear_polygon(12, 20.0, 25.5, tooth_frac=0.45), z_thick=7.2, bevel=1.3, name="gp_bk_cg")
    bezel_ring = _beveled_ring_ribbon(14.5, 14.5, 20.2, 20.2, z_foot=4.2, z_rim=9.4, z_floor=7.0, n_seg=64, name="gp_bk_br")
    frost = make_radial_star_mm(0.0, 0.0, 6, 16.5, 12.2, 5.8, z_base=4.8, z_skirt=8.0, z_valley=9.0, z_apex=12.6, phase_deg=90.0)
    laurel_arc_r = _ribbon_from_centerline(
        [(26.0, 28.0), (48.0, 24.0), (60.0, 0.0), (48.0, -24.0), (26.0, -28.0)],
        [3.6, 4.4, 4.8, 4.4, 3.6],
        prof_concave_fluted_band(z_foot=2.2, z_rim_in=8.2, z_rim_out=8.6, z_floor=5.8),
        n_s=54, n_u=20, name="gp_bk_la",
    )
    bolts = union_all([
        make_domed_bead_mm(bx, by, 4.2, 4.2, z_base=4.0, z_foot=7.4, z_peak=10.2, n_ang=20, n_rad=7)
        for (bx, by) in [(-38.0, 26.0), (38.0, 26.0), (-38.0, -26.0), (38.0, -26.0)]
    ])
    # Pointed top/bottom Belobog fortress crenellation spear finials!
    spears = union_all([_faceted_radial_spike(28.0, 54.0, ang, 7.2, z_thick=6.8, z_peak=9.8) for ang in (90.0, -90.0)])

    solid = clip_flat_back_mm(frame + bars + ctr_gear + bezel_ring + frost + mirror_x_union(laurel_arc_r) + bolts + spears)
    solid = add_flat_brooch_rig_mm(solid, magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(-26.0, 0.0), (26.0, 0.0)])
    return _ground_manifold(solid)


def _c043_h04_riveted_gauntlet_wrist_curved() -> mf.Manifold:
    """Gepard's curved skeletonized 3-band articulated Silvermane Captain vambrace with wide flared elbow wings."""
    # Unmistakable inverted-T flared-wing vambrace with 2 wide pierced ventilation gaps between the 3 steel lames!
    lame_top = _beveled_poly(
        _subdivide_polygon(np.array([
            [0.0, 64.0], [-22.0, 48.0], [-62.0, 40.0], [-56.0, 20.0], [56.0, 20.0], [62.0, 40.0], [22.0, 48.0]
        ], dtype=np.float64), max_edge=3.8),
        z_thick=5.8, bevel=1.3, bot_bevel=0.3, name="gp_gn_t",
    )
    lame_mid = _beveled_poly(
        _subdivide_polygon(np.array([
            [-34.0, 6.0], [-34.0, -8.0], [34.0, -8.0], [34.0, 6.0]
        ], dtype=np.float64), max_edge=3.8),
        z_thick=6.2, bevel=1.3, bot_bevel=0.3, name="gp_gn_m",
    )
    lame_bot = _beveled_poly(
        _subdivide_polygon(np.array([
            [-28.0, -26.0], [-24.0, -54.0], [0.0, -64.0], [24.0, -54.0], [28.0, -26.0]
        ], dtype=np.float64), max_edge=3.8),
        z_thick=5.6, bevel=1.3, bot_bevel=0.3, name="gp_gn_b",
    )
    # Central steel spine bar uniting all 3 lames across the 2 open pierced horizontal wrist slots!
    spine = _beveled_bar_2d((0.0, -56.0), (0.0, 58.0), width=12.4, z_thick=9.0, bevel=1.6)
    rivets = union_all([
        _hex_bolt_boss(rx, ry, 3.8, z_base=4.2, z_top=9.6)
        for (rx, ry) in [(-46.0, 32.0), (46.0, 32.0), (-22.0, -1.0), (22.0, -1.0), (-16.0, -40.0), (16.0, -40.0)]
    ])
    frost_boss = make_radial_star_mm(0.0, 32.0, 6, 13.5, 10.5, 4.8, z_base=5.2, z_skirt=8.6, z_valley=9.4, z_apex=12.8, phase_deg=90.0)
    flat = clip_flat_back_mm(lame_top + lame_mid + lame_bot + spine + rivets + frost_boss)
    bridges = [(0.0, 32.0, 14.0, 3.0, 10.0, "y"), (0.0, -40.0, 14.0, 3.0, 10.0, "y")]
    return _wrap_with_clean_bridges(flat, r_horiz=50.0, r_vert=None, bridge_specs=bridges, max_edge_mm=1.8)


def _c043_p01_silvermane_collar_rank_pip() -> mf.Manifold:
    """Gepard's chamfered double-chevron Silvermane Captain rank pip."""
    base = _beveled_poly(_ensure_ccw(np.array([[0.0, 16.0], [-14.0, 2.0], [-14.0, -14.0], [0.0, -4.0], [14.0, -14.0], [14.0, 2.0]], dtype=np.float64)), z_thick=5.4, bevel=1.1, name="gp_p1_b")
    chev = _beveled_bar_2d((-10.0, -2.0), (0.0, 8.0), width=4.4, z_thick=7.4, bevel=0.8) + _beveled_bar_2d((0.0, 8.0), (10.0, -2.0), width=4.4, z_thick=7.4, bevel=0.8)
    pad = _beveled_poly(_rounded_rect_poly(16.0, 16.0, 2.0, cy=2.0), z_thick=4.8, bevel=0.8, name="gp_p1_p")
    solid = clip_flat_back_mm(base + chev + pad)
    solid = apply_click_in_clip_slot(solid, 0.0, 2.0, tang_w=6.4, tang_h=2.2, slot_depth_y=11.0, z_floor=1.2, open_dir="-y")
    return _ground_manifold(solid)


def _c043_p02_belobog_coat_cog_button() -> mf.Manifold:
    """Gepard's raised 10-tooth Belobog miniature gear coat button."""
    gear = _beveled_poly(_gear_polygon(10, 9.8, 12.8, tooth_frac=0.45), z_thick=5.4, bevel=1.0, name="gp_p2_g")
    hub = _hex_bolt_boss(0.0, 0.0, 5.2, z_base=3.0, z_top=7.6)
    solid = clip_flat_back_mm(gear + hub)
    solid = apply_recessed_stitch_tunnel(solid, 0.0, 0.0, axis="x")
    return _ground_manifold(solid)


def _c043_p03_frost_shield_cape_toggle() -> mf.Manifold:
    """Gepard's faceted heater-shield cape clasp toggle with twin side eyelets."""
    shield = _beveled_poly(_ensure_ccw(np.array([[-12.0, 13.0], [-11.0, -3.0], [0.0, -16.0], [11.0, -3.0], [12.0, 13.0]], dtype=np.float64)), z_thick=5.8, bevel=1.2, name="gp_p3_s")
    star = make_radial_star_mm(0.0, 0.0, 6, 8.2, 6.2, 3.2, z_base=3.4, z_skirt=6.2, z_valley=7.0, z_apex=9.4, phase_deg=90.0)
    eyes = mirror_x_union(make_jump_ring_eyelet(15.2, 2.0, outer_r=4.2, hole_r=2.0, z_base=0.0, z_top=4.6, bevel=0.7, n_seg=28))
    solid = clip_flat_back_mm(shield + star + eyes)
    solid = apply_magnet_pocket(solid, 0.0, 0.0, dia=8.2, depth=1.95)
    return _ground_manifold(solid)


def _c043_p04_boot_armor_strap_buckle() -> mf.Manifold:
    """Gepard's compact armored rectangular boot-strap buckle frame."""
    frame = _beveled_frame_from_poly(_rounded_rect_poly(32.0, 22.0, 3.0), ring_w=5.2, z_thick=5.8, bevel=1.0, name="gp_p4_f")
    pin = _beveled_bar_2d((0.0, -9.0), (0.0, 9.0), width=4.6, z_thick=6.2, bevel=0.8)
    solid = clip_flat_back_mm(frame + pin)
    solid = apply_recessed_stitch_tunnel(solid, 0.0, 0.0, axis="y")
    return _ground_manifold(solid)


def build_c043_spec() -> dict:
    return {
        "code": "C043",
        "slug": "Gepard",
        "name": "Gepard (Belobog — Silvermane Guards Captain)",
        "palette": ["#CBD4E2", "#D4AC4A"],
        "notes": "Canonical Belobog Silvermane Guards Captain armor kit featuring Gepard's curved winged-shield captain gorget clasp, curved Belobog cog-and-laurel officer epaulets, pierced octagonal frost-crest military belt buckle, and curved 3-lame riveted armored gauntlet wrist plates, plus Silvermane chevron collar rank pips, Belobog cog buttons, frost-shield cape toggles, and boot strap buckles.",
        "flagged": [],
        "parts": [
            {"id": "H01", "slug": "Silvermane_Winged_Gorget_Clasp_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
             "zone": "Collarbone Captain Gorget", "mount": "3x Hidden 12-14mm underside collar strap bridges", "plate_group": "main",
             "builder": _c043_h01_silvermane_winged_gorget_curved},
            {"id": "H02", "slug": "Belobog_Cog_Laurel_Epaulet_Curved", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
             "zone": "Officer Shoulder Epaulets (L/R)", "mount": "3x Hidden 12-14mm underside shoulder bridges", "plate_group": "accent",
             "builder": _c043_h02_belobog_cog_laurel_epaulet_curved},
            {"id": "H03", "slug": "Silvermane_Frost_Crest_Belt_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Front Armored Waist Belt", "mount": "Dual pierced belt webbing slots + Ø8x2mm magnet + 2x stitch tunnels", "plate_group": "main",
             "builder": _c043_h03_silvermane_frost_belt_buckle},
            {"id": "H04", "slug": "Riveted_Gauntlet_Wrist_Plate_Curved", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
             "zone": "Forearm Armored Gauntlets (L/R)", "mount": "2x Hidden 16mm underside forearm strap bridges", "plate_group": "main",
             "builder": _c043_h04_riveted_gauntlet_wrist_curved},
            {"id": "P01", "slug": "Silvermane_Collar_Rank_Pip", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Coat Collar Rank Tabs (L/R)", "mount": "Hidden rear click-in collar pinch-clip slot", "plate_group": "accent",
             "builder": _c043_p01_silvermane_collar_rank_pip},
            {"id": "P02", "slug": "Belobog_Coat_Cog_Button", "qty": 6, "hero": False, "curved": False, "symmetric": True,
             "zone": "Officer Coat Front Buttons", "mount": "Flush Z=0 rear stitch tunnel", "plate_group": "accent",
             "builder": _c043_p02_belobog_coat_cog_button},
            {"id": "P03", "slug": "Frost_Shield_Cape_Toggle", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Mantle & Cape Swag Anchors", "mount": "Dual side eyelets + flush Ø8x2mm rear magnet pocket", "plate_group": "main",
             "builder": _c043_p03_frost_shield_cape_toggle},
            {"id": "P04", "slug": "Boot_Armor_Strap_Buckle", "qty": 4, "hero": False, "curved": False, "symmetric": True,
             "zone": "Greave & Boot Harness Straps", "mount": "Flush Z=0 rear stitch tunnel", "plate_group": "main",
             "builder": _c043_p04_boot_armor_strap_buckle},
        ],
    }


# ===========================================================================
# C044 — Clara & Svarog (Belobog — Underworld)
# ===========================================================================
def _c044_h01_svarog_cyclops_visor_badge() -> mf.Manifold:
    """Svarog's iconic tall-horned Belobog automaton crimson-sensor cyclops visor-bar badge."""
    # Exact Svarog silhouette from NPC_Svarog.png: narrow cyclops visor head + TALL twin upright industrial collar-horns + pierced jaw grille!
    hood_poly = _ensure_ccw(np.array([
        [-46.0, 10.0], [-36.0, 24.0], [36.0, 24.0], [46.0, 10.0],
        [42.0, -14.0], [24.0, -22.0], [-24.0, -22.0], [-42.0, -14.0],
    ], dtype=np.float64))
    hood = _beveled_poly(hood_poly, z_thick=7.6, bevel=1.6, name="sv_vs_hd")
    trough = _beveled_slot_cutter(72.0, 14.0, z0=4.6, z1=11.0, flare=1.4, cx=0.0, cy=2.0)
    # TALL iconic Svarog upright industrial armored collar-horns/antennas rising to Y=+62mm!
    horn_r = _ribbon_from_centerline(
        [(36.0, -8.0), (48.0, 12.0), (46.0, 42.0), (32.0, 62.0)],
        [6.4, 7.6, 6.2, 3.2],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=8.8, z_rim_out=9.2, z_floor=6.2),
        n_s=54, n_u=20, name="sv_vs_hr",
    )
    # Pierced lower jaw radiator guard bar beneath the visor!
    jaw_arch = _ribbon_from_centerline(
        [(-34.0, -12.0), (-26.0, -34.0), (0.0, -38.0), (26.0, -34.0), (34.0, -12.0)],
        [4.8, 5.2, 5.6, 5.2, 4.8],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=7.8, z_rim_out=8.2, z_floor=5.4),
        n_s=52, n_u=18, name="sv_vs_jw",
    )
    jaw_ribs = union_all([_beveled_bar_2d((cx, -36.0), (cx, -18.0), width=4.0, z_thick=7.6, bevel=0.7) for cx in (-12.0, 0.0, 12.0)])
    # Glowing crimson concentric cyclops optical sensor-eye nested in the visor trough!
    lens_ring = _beveled_ring_ribbon(8.8, 8.8, 14.2, 14.2, z_foot=3.6, z_rim=9.8, z_floor=7.2, n_seg=64, cy=2.0, name="sv_vs_lr")
    lens_core = make_domed_bead_mm(0.0, 2.0, 8.4, 8.4, z_base=3.8, z_foot=7.4, z_peak=12.4, n_ang=32, n_rad=10)
    brow = _beveled_bar_2d((-34.0, 17.0), (34.0, 17.0), width=8.6, z_thick=9.8, bevel=1.4)
    bolts = union_all([_hex_bolt_boss(bx, by, 3.8, z_base=4.8, z_top=9.8) for (bx, by) in [(-46.0, 14.0), (46.0, 14.0), (-44.0, 38.0), (44.0, 38.0)]])

    solid = clip_flat_back_mm((hood - trough) + mirror_x_union(horn_r) + jaw_arch + jaw_ribs + lens_ring + lens_core + brow + bolts)
    solid = add_flat_brooch_rig_mm(
        solid,
        brooch_xy=(0.0, 2.0), brooch_len=28.0, brooch_axis="x",
        magnets_xy=[(0.0, 2.0, 8.2)],
        stitches_xy=[(-26.0, 2.0), (26.0, 2.0)],
    )
    return _ground_manifold(solid)


def _c044_h02_industrial_hex_gear_toggle() -> mf.Manifold:
    """Clara & Svarog's Belobog Underworld pierced industrial hex-gear coat toggle clasp."""
    # Bold horizontal steampunk toggle silhouette: central 12-tooth pierced spoked gear + twin flanking latch arms!
    gear_outer = _beveled_poly(_gear_polygon(12, 23.0, 31.0, tooth_frac=0.46), z_thick=7.2, bevel=1.3, name="cs_tg_go")
    gear_cut = mf.Manifold.cylinder(14.0, 15.5, 15.5, 48).translate([0.0, 0.0, -2.0])
    gear_spokes = union_all([
        _beveled_bar_2d((0.0, 0.0), (22.0 * math.cos(k * math.pi / 3.0), 22.0 * math.sin(k * math.pi / 3.0)), width=5.0, z_thick=6.6, bevel=0.9)
        for k in range(6)
    ])
    hub_ring = _beveled_ring_ribbon(6.0, 6.0, 11.0, 11.0, z_foot=3.2, z_rim=9.4, z_floor=7.2, n_seg=48, name="cs_tg_hr")
    hub_bolt = _hex_bolt_boss(0.0, 0.0, 6.6, z_base=0.0, z_top=10.6)
    # Twin dramatic industrial horizontal coat-toggle latch bars jutting out left & right (`±58 mm`)!
    arm_r = _sculpted_half_cylinder_tube(0.0, 18.0, 42.0, 6.4, z_foot=2.0, z_peak=8.8, n_s=32, n_u=18, collar_fracs=(0.24, 0.78), collar_add=1.4, name="cs_tg_ar").rotate([0.0, 0.0, -90.0])
    cap_r = _hex_bolt_boss(56.0, 0.0, 8.8, z_base=0.0, z_top=8.6)
    ring_end_r = make_jump_ring_eyelet(64.0, 0.0, outer_r=6.0, hole_r=2.8, z_base=0.0, z_top=5.4, bevel=0.8, n_seg=30)

    solid = clip_flat_back_mm((gear_outer - gear_cut) + gear_spokes + hub_ring + hub_bolt + mirror_x_union(arm_r + cap_r + ring_end_r))
    solid = add_flat_brooch_rig_mm(
        solid,
        brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="x",
        magnets_xy=[(0.0, 0.0, 8.2)],
        stitches_xy=[(-40.0, 0.0), (40.0, 0.0)],
    )
    return _ground_manifold(solid)


def _c044_h03_hydraulic_automaton_shoulder_curved() -> mf.Manifold:
    """Svarog's curved open-truss industrial hydraulic-piston automaton shoulder yoke."""
    # True open-truss automaton exoskeleton shoulder! Giant pierced bay between twin outer hydraulic pistons & center core!
    yoke_top = _beveled_poly(
        _subdivide_polygon(np.array([
            [-58.0, 44.0], [-28.0, 56.0], [-14.0, 38.0], [14.0, 38.0], [28.0, 56.0],
            [58.0, 44.0], [50.0, 18.0], [-50.0, 18.0],
        ], dtype=np.float64), max_edge=3.8),
        z_thick=6.2, bevel=1.3, bot_bevel=0.3, name="sv_sh_yt",
    )
    jaw_bot = _beveled_poly(
        _subdivide_polygon(np.array([
            [-42.0, -24.0], [-32.0, -56.0], [32.0, -56.0], [42.0, -24.0]
        ], dtype=np.float64), max_edge=3.8),
        z_thick=6.0, bevel=1.3, bot_bevel=0.3, name="sv_sh_jb",
    )
    # Twin prominent sculpted hydraulic piston cylinders + protruding twin exhaust smokestacks!
    piston_r = _sculpted_half_cylinder_tube(0.0, -44.0, 88.0, 7.4, z_foot=2.4, z_peak=11.0, n_s=44, n_u=20, collar_fracs=(0.18, 0.46, 0.56, 0.84), collar_add=1.6, name="sv_sh_ps").rotate([0.0, 0.0, 10.0]).translate([36.0, 0.0, 0.0])
    stack_r = _sculpted_half_cylinder_tube(0.0, 36.0, 32.0, 6.0, z_foot=2.0, z_peak=9.2, n_s=24, n_u=16, collar_fracs=(0.25, 0.82), collar_add=1.2, name="sv_sh_st").rotate([0.0, 0.0, -22.0]).translate([44.0, 8.0, 0.0])
    # Central narrow vertical hydraulic actuator rod + turbine ring boss suspended inside the pierced bay!
    ctr_rod = _beveled_bar_2d((0.0, -48.0), (0.0, 32.0), width=9.6, z_thick=7.4, bevel=1.2)
    ctr_ring = _beveled_ring_ribbon(8.0, 8.0, 14.5, 14.5, z_foot=3.2, z_rim=9.8, z_floor=7.0, n_seg=52, cy=-2.0, name="sv_sh_cr")
    bolts = union_all([_hex_bolt_boss(bx, by, 4.2, z_base=4.2, z_top=10.2) for (bx, by) in [(-42.0, 36.0), (42.0, 36.0), (-24.0, -40.0), (24.0, -40.0)]])
    flat = clip_flat_back_mm(yoke_top + jaw_bot + mirror_x_union(piston_r + stack_r) + ctr_rod + ctr_ring + bolts)
    bridges = [
        (-28.0, 32.0, 12.0, 2.8, 9.6, "y"),
        (28.0, 32.0, 12.0, 2.8, 9.6, "y"),
        (0.0, -40.0, 14.0, 2.8, 10.0, "y"),
    ]
    return _wrap_with_clean_bridges(flat, r_horiz=86.0, r_vert=128.0, bridge_specs=bridges, max_edge_mm=1.8)


def _c044_h04_clara_trapezoid_coat_buckle() -> mf.Manifold:
    """Clara's museum-grade sculpted Belobog quilted-coat flared trapezoid industrial strap buckle."""
    # C^2 concave-fluted Belobog trapezoid outer frame rails (`~124 x 86 mm`) with curved double-rim moldings!
    top_rail = _ribbon_from_centerline(
        [(-54.0, 36.0), (-26.0, 39.0), (0.0, 40.0), (26.0, 39.0), (54.0, 36.0)],
        [6.4, 6.8, 7.2, 6.8, 6.4],
        prof_concave_fluted_band(z_foot=2.2, z_rim_in=8.6, z_rim_out=9.0, z_floor=6.2),
        n_s=64, n_u=22, name="cl_bk_tr",
    )
    bot_rail = _ribbon_from_centerline(
        [(-34.0, -40.0), (-16.0, -42.0), (0.0, -42.5), (16.0, -42.0), (34.0, -40.0)],
        [6.2, 6.6, 7.0, 6.6, 6.2],
        prof_concave_fluted_band(z_foot=2.2, z_rim_in=8.6, z_rim_out=9.0, z_floor=6.2),
        n_s=52, n_u=22, name="cl_bk_br",
    )
    side_rail_r = _ribbon_from_centerline(
        [(52.0, 36.0), (47.0, 12.0), (41.0, -14.0), (33.0, -40.0)],
        [6.6, 7.0, 6.8, 6.4],
        prof_concave_fluted_band(z_foot=2.2, z_rim_in=8.6, z_rim_out=9.0, z_floor=6.2),
        n_s=58, n_u=22, name="cl_bk_sr",
    )
    # Sculpted curved Belobog industrial side bumper guards with fluted shoulder ribs (replacing flat quads!)
    bumper_r = _ribbon_from_centerline(
        [(48.0, 26.0), (61.0, 16.0), (58.0, -4.0), (42.0, -14.0)],
        [4.8, 5.8, 5.4, 4.4],
        prof_baroque_keel(z_foot=2.2, z_peak_fn=lambda s: 8.6 + 1.0 * math.sin(s * math.pi), sharpness=0.68),
        n_s=48, n_u=18, name="cl_bk_bm",
    )
    # Fluted cylindrical Belobog gear-roller central crossbar + hinged latch tongue + toothed pivot hub!
    crossbar = _sculpted_half_cylinder_tube(
        0.0, -44.0, 88.0, 7.0, z_foot=2.2, z_peak=9.4, n_s=44, n_u=20,
        collar_fracs=(0.16, 0.34, 0.66, 0.84), collar_add=1.3, name="cl_bk_cb",
    ).rotate([0.0, 0.0, 90.0])
    hub_gear = _beveled_poly(_gear_polygon(10, 10.0, 13.4, tooth_frac=0.46), z_thick=8.2, bevel=1.3, name="cl_bk_hg")
    hub_ring = _beveled_ring_ribbon(5.2, 5.2, 9.6, 9.6, z_foot=4.2, z_rim=10.4, z_floor=8.0, n_seg=48, name="cl_bk_hr")
    tongue = _sculpted_half_cylinder_tube(
        0.0, -40.0, 42.0, 4.8, z_foot=3.2, z_peak=10.8, n_s=32, n_u=18,
        collar_fracs=(0.18, 0.82), collar_add=1.1, name="cl_bk_tg",
    )
    # Sculpted rounded corner stitch-gusset pads + domed Belobog industrial rivet domes!
    corner_rivets_r = union_all([
        make_domed_bead_mm(rx, ry, 5.4, 5.4, z_base=3.0, z_foot=7.8, z_peak=11.4, n_ang=24, n_rad=8)
        for (rx, ry) in [(48.0, 34.0), (31.0, -38.0), (54.0, 6.0)]
    ])
    ctr_cap = make_domed_bead_mm(0.0, 0.0, 5.2, 5.2, z_base=5.0, z_foot=8.8, z_peak=12.2, n_ang=24, n_rad=8)
    # Quilted coat-strap leather stitch ridges along top & bottom rails
    stitch_beads_r = union_all([
        make_domed_bead_mm(sx, sy, 2.4, 2.4, z_base=4.0, z_foot=7.4, z_peak=9.8, n_ang=16, n_rad=6)
        for (sx, sy) in [(16.0, 39.5), (32.0, 38.2), (14.0, -42.0)]
    ])

    solid = clip_flat_back_mm(
        top_rail + bot_rail + mirror_x_union(side_rail_r + bumper_r + corner_rivets_r + stitch_beads_r)
        + crossbar + hub_gear + hub_ring + tongue + ctr_cap
    )
    solid = add_flat_brooch_rig_mm(solid, magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(-24.0, 0.0), (24.0, 0.0)])
    return _ground_manifold(solid)


def _c044_p01_underworld_coat_hex_button() -> mf.Manifold:
    """Clara's thick chamfered hexagonal Belobog coat button with fluted ring & recessed screw-slot."""
    body = _beveled_poly(_regular_poly(6, 13.8, 13.8, phase_deg=30.0), z_thick=5.8, bevel=1.2, name="cs_p1_b")
    ring = _beveled_ring_ribbon(6.2, 6.2, 10.2, 10.2, z_foot=3.2, z_rim=7.6, z_floor=5.6, n_seg=40, name="cs_p1_r")
    hub = make_domed_bead_mm(0.0, 0.0, 5.6, 5.6, z_base=3.0, z_foot=5.8, z_peak=8.4, n_ang=24, n_rad=7)
    slot = _beveled_slot_cutter(10.0, 2.6, z0=6.2, z1=10.0, flare=0.4)
    solid = clip_flat_back_mm((body + ring + hub) - slot)
    solid = apply_recessed_stitch_tunnel(solid, 0.0, 0.0, axis="x")
    return _ground_manifold(solid)


def _c044_p02_svarog_rivet_collar_clip() -> mf.Manifold:
    """Svarog's miniature riveted trapezoid automaton collar clip with 3 sensor dots."""
    poly = _ensure_ccw(np.array([[-15.0, 12.0], [-11.0, -12.0], [11.0, -12.0], [15.0, 12.0]], dtype=np.float64))
    body = _beveled_poly(poly, z_thick=5.6, bevel=1.1, name="cs_p2_b")
    dots = union_all([make_domed_bead_mm(dx, 2.0, 2.6, 2.6, z_base=3.4, z_foot=5.8, z_peak=8.0, n_ang=16, n_rad=6) for dx in (-7.0, 0.0, 7.0)])
    solid = clip_flat_back_mm(body + dots)
    solid = apply_click_in_clip_slot(solid, 0.0, 0.0, tang_w=6.4, tang_h=2.2, slot_depth_y=11.0, z_floor=1.2, open_dir="-y")
    return _ground_manifold(solid)


def _c044_p03_hood_cord_gear_toggle() -> mf.Manifold:
    """Clara's sculpted 8-tooth mini gear hood-cord stop toggle."""
    gear = _beveled_poly(_gear_polygon(8, 10.0, 13.5, tooth_frac=0.45), z_thick=6.2, bevel=1.1, name="cs_p3_g")
    ring = _beveled_ring_ribbon(4.0, 4.0, 8.2, 8.2, z_foot=3.2, z_rim=8.2, z_floor=6.2, n_seg=36, name="cs_p3_r")
    solid = clip_flat_back_mm(gear + ring)
    solid = apply_magnet_pocket(solid, 0.0, 0.0, dia=6.2, depth=1.9)
    return _ground_manifold(solid)


def _c044_p04_bolt_strap_keeper_bar() -> mf.Manifold:
    """Svarog's chunky industrial bridge strap-keeper with dual hex bolt heads."""
    bar = _beveled_poly(_rounded_rect_poly(34.0, 13.0, 2.5), z_thick=6.0, bevel=1.2, name="cs_p4_b")
    bolts = mirror_x_union(_hex_bolt_boss(11.0, 0.0, 3.8, z_base=3.6, z_top=8.2))
    solid = clip_flat_back_mm(bar + bolts)
    solid = apply_recessed_stitch_tunnel(solid, 0.0, 0.0, axis="x")
    return _ground_manifold(solid)


def build_c044_spec() -> dict:
    return {
        "code": "C044",
        "slug": "Clara_And_Svarog",
        "name": "Clara & Svarog (Belobog — Underworld)",
        "palette": ["#B82630", "#58606E"],
        "notes": "Canonical Belobog Underworld Duo Kit combining Svarog's crimson-sensor cyclops visor-bar badge & curved hydraulic-piston automaton shoulder medallions with Clara's Belobog pierced hex-gear coat toggle clasp & oversized flared trapezoid coat strap buckle, plus hex coat buttons, riveted collar clips, hood cord gear toggles, and bolted strap keepers.",
        "flagged": [],
        "parts": [
            {"id": "H01", "slug": "Svarog_Cyclops_Visor_Bar_Badge", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Svarog Chest / Bag Crest Badge", "mount": "28mm brooch pin bay + Ø8x2mm magnet + 2x flush stitch tunnels", "plate_group": "accent",
             "builder": _c044_h01_svarog_cyclops_visor_badge},
            {"id": "H02", "slug": "Belobog_Hex_Gear_Coat_Toggle_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Clara Coat Front Chest Toggle", "mount": "28mm brooch pin bay + Ø8x2mm magnet + 2x stitch tunnels + 2x eyelets", "plate_group": "accent",
             "builder": _c044_h02_industrial_hex_gear_toggle},
            {"id": "H03", "slug": "Svarog_Hydraulic_Shoulder_Medallion_Curved", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
             "zone": "Svarog Automaton Shoulders (L/R)", "mount": "3x Hidden 12-14mm underside shoulder strap bridges", "plate_group": "accent",
             "builder": _c044_h03_hydraulic_automaton_shoulder_curved},
            {"id": "H04", "slug": "Clara_Oversized_Trapezoid_Coat_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Clara Quilted Coat Front Strap", "mount": "Dual pierced heavy coat strap slots + Ø8x2mm magnet + 2x stitch tunnels", "plate_group": "main",
             "builder": _c044_h04_clara_trapezoid_coat_buckle},
            {"id": "P01", "slug": "Underworld_Coat_Hex_Button", "qty": 4, "hero": False, "curved": False, "symmetric": True,
             "zone": "Clara Coat Front & Sleeve Buttons", "mount": "Flush Z=0 rear stitch tunnel", "plate_group": "main",
             "builder": _c044_p01_underworld_coat_hex_button},
            {"id": "P02", "slug": "Svarog_Rivet_Plate_Collar_Clip", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Coat Collar & Lapel Clips (L/R)", "mount": "Hidden rear click-in collar pinch-clip slot", "plate_group": "accent",
             "builder": _c044_p02_svarog_rivet_collar_clip},
            {"id": "P03", "slug": "Clara_Hood_Cord_Gear_Toggle", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Hood Drawstring Cord Stops", "mount": "Flush Ø6x2mm rear magnet pocket", "plate_group": "main",
             "builder": _c044_p03_hood_cord_gear_toggle},
            {"id": "P04", "slug": "Svarog_Bolt_Strap_Keeper_Bar", "qty": 4, "hero": False, "curved": False, "symmetric": True,
             "zone": "Coat & Harness Strap Keepers", "mount": "Flush Z=0 rear stitch tunnel", "plate_group": "accent",
             "builder": _c044_p04_bolt_strap_keeper_bar},
        ],
    }


# ===========================================================================
# C045 — Yanqing (Xianzhou — Cloud Knights Lieutenant)
# ===========================================================================
def _c045_h01_winged_sword_collar_brooch() -> mf.Manifold:
    """Yanqing's Cloud Knights winged flying-sword collar brooch."""
    # Tall razor-fluted vertical Xianzhou jian flying-sword blade rising cleanly from -52 to +54 mm!
    blade = _beveled_poly(_ensure_ccw(np.array([
        [0.0, 56.0], [-7.2, 34.0], [-6.2, -26.0], [0.0, -50.0], [6.2, -26.0], [7.2, 34.0]
    ], dtype=np.float64)), z_thick=6.8, bevel=1.5, center_peak_add=2.6, name="yq_sw_bl")
    # Sweeping upward-curved twin Xianzhou azure cloud-feather wings fanning out at ±42 deg!
    wing_up_r = _sculpted_feather(52.0, 14.0, bend_x=-8.0, z_foot=2.0, z_peak=8.6, n_s=44, n_u=20).rotate([0.0, 0.0, -52.0]).translate([6.0, 0.0, 0.0])
    wing_lo_r = _sculpted_feather(40.0, 12.2, bend_x=-6.0, z_foot=2.0, z_peak=7.8, n_s=38, n_u=18).rotate([0.0, 0.0, -76.0]).translate([6.0, -8.0, 0.0])
    # Sculpted cloud-scroll crossguard + pommel ring eyelet + faceted azure frost gem at hilt!
    guard_r = _sculpted_cloud_curl(6.0, -24.0, scale=1.05, flip_x=False, z_foot=2.2, z_peak=8.0)
    hilt_pad = _beveled_poly(_regular_poly(8, 14.0, 16.0, phase_deg=22.5, cy=-4.0), z_thick=6.4, bevel=1.3, name="yq_sw_hp")
    gem = make_faceted_diamond_gem_mm(0.0, -4.0, 5.4, 8.6, z_base=4.2, z_girdle=8.4, z_apex=12.4)
    pommel_eye = make_jump_ring_eyelet(0.0, -54.0, outer_r=5.2, hole_r=2.4, z_base=0.0, z_top=4.8, bevel=0.75, n_seg=30)

    solid = clip_flat_back_mm(blade + mirror_x_union(wing_up_r + wing_lo_r + guard_r) + hilt_pad + gem + pommel_eye)
    solid = add_flat_brooch_rig_mm(
        solid,
        brooch_xy=(0.0, -4.0), brooch_len=28.0, brooch_axis="x",
        magnets_xy=[(0.0, -4.0, 8.2)],
        stitches_xy=[(0.0, 22.0), (0.0, -28.0)],
    )
    return _ground_manifold(solid)


def _c045_h02_golden_dragon_tail_hair_clasp() -> mf.Manifold:
    """Yanqing's asymmetric coiling sculpted golden dragon-tail ponytail hair-tie clasp."""
    # Strongly ASYMMETRIC sinuous coiling golden dragon tail sweeping around an open circular ponytail ring!
    tail_spine = _ribbon_from_centerline(
        [(-8.0, -54.0), (-26.0, -34.0), (-24.0, -4.0), (-6.0, 14.0), (16.0, 26.0), (26.0, 48.0), (12.0, 62.0)],
        [2.6, 5.0, 6.6, 7.2, 6.4, 5.2, 2.4],
        prof_baroque_keel(z_foot=2.0, z_peak_fn=lambda s: 6.4 + 2.8 * math.sin(s * math.pi), sharpness=0.68),
        n_s=84, n_u=22, name="yq_dt_sp",
    )
    # Open circular ponytail hair-tie loop overlapping tail_spine deeply on -X (cx=-4.0, cy=-10.0)!
    tie_ring = _beveled_ring_ribbon(13.5, 13.5, 20.8, 20.8, z_foot=2.0, z_rim=7.8, z_floor=5.4, n_seg=60, cx=-4.0, cy=-10.0, name="yq_dt_rg")
    # Flared spiny golden dragon tail-fin fan plumes rooted directly inside the upper spine curve!
    plume_1 = _sculpted_feather(32.0, 11.5, bend_x=-5.0, z_foot=2.0, z_peak=8.2, n_s=34, n_u=16).rotate([0.0, 0.0, 18.0]).translate([20.0, 36.0, 0.0])
    plume_2 = _sculpted_feather(26.0, 10.0, bend_x=4.0, z_foot=2.0, z_peak=7.6, n_s=30, n_u=16).rotate([0.0, 0.0, -28.0]).translate([22.0, 34.0, 0.0])
    dorsal_spines = union_all([
        _faceted_radial_spike(0.0, 12.5, ang, 4.0, z_thick=5.8, z_peak=8.0).translate([sx, sy, 0.0])
        for (sx, sy, ang) in [(-24.0, -18.0, 155.0), (-20.0, 2.0, 135.0), (2.0, 18.0, 115.0)]
    ])
    whisker_bot = _sculpted_cloud_curl(-8.0, -52.0, scale=0.95, flip_x=True, z_foot=2.0, z_peak=7.2)
    gem = make_faceted_diamond_gem_mm(-10.0, 8.0, 4.8, 7.2, z_base=4.2, z_girdle=8.0, z_apex=11.4, rot_deg=-32.0)

    solid = clip_flat_back_mm(tail_spine + tie_ring + plume_1 + plume_2 + dorsal_spines + whisker_bot + gem)
    solid = add_flat_brooch_rig_mm(
        solid,
        hair_clip_xy=(-10.0, 6.0),
        magnets_xy=[(-20.0, -18.0, 8.2)],
        stitches_xy=[(12.0, -10.0)],
    )
    return _ground_manifold(solid)


def _c045_h03_cloud_knight_shoulder_curved() -> mf.Manifold:
    """Yanqing's asymmetric curved Cloud Knight winged-blade pauldron shoulder guard."""
    # Dramatic ASYMMETRIC swept Xianzhou pauldron with razor cloud-fin blade jutting up-right & lamellar feather cascade!
    fin_blade = _ribbon_from_centerline(
        [(-34.0, 14.0), (-6.0, 24.0), (26.0, 38.0), (54.0, 52.0)],
        [7.4, 10.6, 9.6, 2.4],
        prof_acanthus_blade(z_foot_L=2.2, z_foot_R=2.2, z_peak_fn=9.2),
        n_s=68, n_u=22, name="yq_sh_fb",
    )
    lame_1 = _ribbon_from_centerline(
        [(-46.0, -4.0), (-14.0, 6.0), (18.0, 14.0), (44.0, 12.0)],
        [7.6, 10.8, 10.0, 4.8],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=8.2, z_rim_out=8.6, z_floor=5.8),
        n_s=64, n_u=22, name="yq_sh_l1",
    )
    lame_2 = _ribbon_from_centerline(
        [(-44.0, -24.0), (-16.0, -16.0), (14.0, -10.0), (36.0, -14.0)],
        [6.8, 9.4, 8.6, 4.0],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=7.8, z_rim_out=8.2, z_floor=5.6),
        n_s=58, n_u=20, name="yq_sh_l2",
    )
    lame_3 = _ribbon_from_centerline(
        [(-36.0, -42.0), (-14.0, -38.0), (10.0, -34.0), (26.0, -38.0)],
        [5.4, 7.6, 6.8, 3.2],
        prof_baroque_keel(z_foot=2.0, z_peak_fn=lambda s: 7.4 - 1.4 * s, sharpness=0.68),
        n_s=50, n_u=18, name="yq_sh_l3",
    )
    # Sculpted curved armored keel spine connecting all 3 lamellar tiers & upper cloud fin cleanly into ONE solid!
    spine_link = _ribbon_from_centerline(
        [(-8.0, 24.0), (-12.0, 4.0), (-14.0, -18.0), (-12.0, -40.0)],
        [7.8, 8.2, 8.0, 6.8],
        prof_baroque_keel(z_foot=2.2, z_peak_fn=9.0, sharpness=0.68),
        n_s=44, n_u=18, name="yq_sh_lk",
    )
    cloud_crest = _sculpted_cloud_curl(-18.0, 10.0, scale=1.1, flip_x=False, z_foot=3.2, z_peak=8.8)
    gem = make_faceted_diamond_gem_mm(-4.0, 12.0, 6.2, 9.4, z_base=4.8, z_girdle=8.8, z_apex=12.4, rot_deg=-24.0)
    flat = clip_flat_back_mm(fin_blade + lame_1 + lame_2 + lame_3 + spine_link + cloud_crest + gem)
    bridges = [
        (-22.0, 4.0, 12.0, 2.8, 9.6, "y"),
        (14.0, 8.0, 12.0, 2.8, 9.6, "y"),
        (-12.0, -34.0, 12.0, 2.8, 9.6, "y"),
    ]
    return _wrap_with_clean_bridges(flat, r_horiz=84.0, r_vert=125.0, bridge_specs=bridges, max_edge_mm=1.8)


def _c045_h04_xianzhou_cloud_knot_plaque() -> mf.Manifold:
    """Yanqing's pierced Xianzhou interlocking cloud-knot & twin-blade waist plaque."""
    # Wide horizontal pierced openwork cloud-knot belt plaque (`~122 x 74 mm`) with twin cloud ears & kite windows!
    outer_frame_r = _ribbon_from_centerline(
        [(10.0, 22.0), (34.0, 30.0), (54.0, 14.0), (58.0, -6.0), (40.0, -24.0), (12.0, -20.0)],
        [4.6, 5.2, 5.6, 5.0, 4.6, 4.4],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=8.0, z_rim_out=8.4, z_floor=5.6),
        n_s=66, n_u=20, name="yq_wp_fr",
    )
    cloud_ear_r = _sculpted_cloud_curl(34.0, -10.0, scale=1.08, flip_x=False, z_foot=2.0, z_peak=7.8)
    # Cross-bar bridge & central hexagonal Cloud Knight frost emblem
    h_bar = _beveled_bar_2d((-52.0, 0.0), (52.0, 0.0), width=6.4, z_thick=6.2, bevel=1.0)
    ctr_hex = _beveled_poly(_regular_poly(6, 20.0, 26.0, phase_deg=90.0), z_thick=6.8, bevel=1.4, name="yq_wp_hx")
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 13.0, 18.0, 9.2, 13.0, 5.2, 7.6, z_base=3.8, z_skirt=7.0, z_ridge=10.6, z_groove=7.4)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.0, 7.4, z_base=5.6, z_girdle=9.0, z_apex=12.4)
    # 3 bottom tassel suspension eyelets + top belt loop
    eyelets = union_all([
        make_jump_ring_eyelet(ex, -30.0 if ex == 0.0 else -28.0, outer_r=4.2, hole_r=2.0, z_base=0.0, z_top=4.6, bevel=0.7, n_seg=30)
        for ex in (-28.0, 0.0, 28.0)
    ])
    top_crown = _faceted_radial_spike(22.0, 35.0, 90.0, 6.2, z_thick=6.4, z_peak=8.8)

    solid = clip_flat_back_mm(mirror_x_union(outer_frame_r + cloud_ear_r) + h_bar + ctr_hex + bez + gem + eyelets + top_crown)
    solid = add_flat_brooch_rig_mm(
        solid,
        brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="x",
        magnets_xy=[(0.0, 0.0, 8.2)],
        stitches_xy=[(-34.0, 0.0), (34.0, 0.0)],
    )
    return _ground_manifold(solid)


def _c045_p01_flying_sword_hairpin() -> mf.Manifold:
    """Yanqing's sleek miniature double-edged Xianzhou flying-sword hairpin."""
    blade = _beveled_poly(_ensure_ccw(np.array([[28.0, 0.0], [10.0, 5.6], [-24.0, 4.4], [-24.0, -4.4], [10.0, -5.6]], dtype=np.float64)), z_thick=5.8, bevel=1.2, center_peak_add=1.4, name="yq_p1_b")
    guard = _beveled_bar_2d((-12.0, -11.0), (-12.0, 11.0), width=5.0, z_thick=6.2, bevel=0.9)
    pad = _beveled_poly(_rounded_rect_poly(18.0, 11.0, 2.0, cx=-4.0), z_thick=4.8, bevel=0.8, name="yq_p1_p")
    gem = make_faceted_diamond_gem_mm(-12.0, 0.0, 3.6, 4.6, z_base=3.4, z_girdle=6.6, z_apex=8.8)
    solid = clip_flat_back_mm(blade + guard + pad + gem)
    solid = add_flat_brooch_rig_mm(solid, hair_clip_xy=(-4.0, 0.0))
    return _ground_manifold(solid)


def _c045_p02_cloud_knight_collar_tip() -> mf.Manifold:
    """Yanqing's swept ruyi-cloud azure-and-gold collar lapel tip."""
    c_r = _sculpted_cloud_curl(2.0, -9.0, scale=0.86, flip_x=False, z_foot=2.0, z_peak=6.8)
    pad = _beveled_poly(_regular_poly(6, 14.5, 13.0, phase_deg=90.0), z_thick=5.2, bevel=1.0, name="yq_p2_p")
    gem = make_faceted_diamond_gem_mm(0.0, 1.0, 4.2, 5.8, z_base=3.0, z_girdle=6.0, z_apex=8.6)
    solid = clip_flat_back_mm(pad + mirror_x_union(c_r) + gem)
    solid = apply_click_in_clip_slot(solid, 0.0, 0.0, tang_w=6.4, tang_h=2.2, slot_depth_y=11.0, z_floor=1.2, open_dir="-y")
    return _ground_manifold(solid)


def _c045_p03_frost_blade_tassel_cap() -> mf.Manifold:
    """Yanqing's faceted diamond-fluted golden tassel bell cap with dual eyelets."""
    body = _beveled_poly(_ensure_ccw(np.array([[0.0, 14.0], [-10.0, 2.0], [-12.0, -11.0], [0.0, -15.0], [12.0, -11.0], [10.0, 2.0]], dtype=np.float64)), z_thick=6.2, bevel=1.3, center_peak_add=1.6, name="yq_p3_b")
    e_top = make_jump_ring_eyelet(0.0, 16.8, outer_r=4.0, hole_r=1.9, z_base=0.0, z_top=4.4, bevel=0.65, n_seg=28)
    e_bot = make_jump_ring_eyelet(0.0, -17.6, outer_r=3.8, hole_r=1.8, z_base=0.0, z_top=4.2, bevel=0.65, n_seg=28)
    solid = clip_flat_back_mm(body + e_top + e_bot)
    solid = apply_magnet_pocket(solid, 0.0, -1.0, dia=6.2, depth=1.9)
    return _ground_manifold(solid)


def _c045_p04_sleeve_bracer_cloud_stud() -> mf.Manifold:
    """Yanqing's sculpted square-beveled cloud-swirl cuff stud."""
    base = _beveled_poly(_rounded_rect_poly(22.0, 22.0, 4.0), z_thick=5.0, bevel=1.0, name="yq_p4_b")
    ring = _beveled_ring_ribbon(5.2, 5.2, 8.8, 8.8, z_foot=2.8, z_rim=6.8, z_floor=5.2, n_seg=36, name="yq_p4_r")
    bead = make_domed_bead_mm(0.0, 0.0, 4.4, 4.4, z_base=2.8, z_foot=5.4, z_peak=8.2, n_ang=20, n_rad=7)
    solid = clip_flat_back_mm(base + ring + bead)
    solid = apply_magnet_pocket(solid, 0.0, 0.0, dia=6.2, depth=1.9)
    return _ground_manifold(solid)


def build_c045_spec() -> dict:
    return {
        "code": "C045",
        "slug": "Yanqing",
        "name": "Yanqing (Xianzhou — Cloud Knights Lieutenant)",
        "palette": ["#3E9AD8", "#E0B64A"],
        "notes": "Canonical Xianzhou Cloud Knights Lieutenant kit featuring Yanqing's winged flying-sword collar brooch, asymmetric coiling golden dragon-tail ponytail clasp, asymmetric curved winged-blade Cloud Knight shoulder guard, and pierced interlocking cloud-knot waist plaque, plus flying-sword hairpins, cloud collar tips, frost-blade tassel caps, and sleeve bracer studs.",
        "flagged": [],
        "parts": [
            {"id": "H01", "slug": "Cloud_Knights_Winged_Sword_Collar_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Front Robe Collar Crest", "mount": "28mm brooch pin bay + Ø8x2mm magnet + 2x stitch tunnels + pommel eyelet", "plate_group": "accent",
             "builder": _c045_h01_winged_sword_collar_brooch},
            {"id": "H02", "slug": "Golden_Dragon_Tail_Hair_Tie_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": False,
             "zone": "Side Ponytail Hair-Tie Clasp", "mount": "Open ponytail ring + MW_66 hair-clip tunnel + Ø8x2mm magnet", "plate_group": "accent",
             "builder": _c045_h02_golden_dragon_tail_hair_clasp},
            {"id": "H03", "slug": "Cloud_Knight_Shoulder_Guard_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": False,
             "zone": "Asymmetric Left Shoulder Pauldron", "mount": "3x Hidden 12-14mm underside shoulder strap bridges", "plate_group": "main",
             "builder": _c045_h03_cloud_knight_shoulder_curved},
            {"id": "H04", "slug": "Xianzhou_Cloud_Knot_Waist_Plaque", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Front Belt Cloud-Knot Plaque", "mount": "28mm brooch pin bay + Ø8x2mm magnet + 2x stitch tunnels + 3x eyelets", "plate_group": "main",
             "builder": _c045_h04_xianzhou_cloud_knot_plaque},
            {"id": "P01", "slug": "Flying_Sword_Hairpin", "qty": 2, "hero": False, "curved": False, "symmetric": False,
             "zone": "Side Hair Clips (L/R)", "mount": "Dead-flat Z=0 MW_66 hair-clip tunnel", "plate_group": "accent",
             "builder": _c045_p01_flying_sword_hairpin},
            {"id": "P02", "slug": "Cloud_Knight_Collar_Tip", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Robe Collar Lapels (L/R)", "mount": "Hidden rear click-in collar pinch-clip slot", "plate_group": "main",
             "builder": _c045_p02_cloud_knight_collar_tip},
            {"id": "P03", "slug": "Frost_Blade_Tassel_Cap", "qty": 4, "hero": False, "curved": False, "symmetric": True,
             "zone": "Waist & Sword-Knot Silk Tassels", "mount": "Top/bottom eyelets + flush Ø6x2mm rear magnet pocket", "plate_group": "accent",
             "builder": _c045_p03_frost_blade_tassel_cap},
            {"id": "P04", "slug": "Sleeve_Bracer_Cloud_Stud", "qty": 4, "hero": False, "curved": False, "symmetric": True,
             "zone": "Bracer & Cuff Trim Studs", "mount": "Flush Ø6x2mm rear magnet pocket", "plate_group": "main",
             "builder": _c045_p04_sleeve_bracer_cloud_stud},
        ],
    }


# ===========================================================================
# C046 — Moze (Xianzhou Yaoqing — Shadow Guard)
# ===========================================================================
def _c046_h01_crow_beak_hood_clasp() -> mf.Manifold:
    """Moze's sharp asymmetric hooked crow-beak & splayed-feather hood clasp."""
    # Strongly ASYMMETRIC hooked obsidian crow beak sweeping wickedly right (+X) & hooking down!
    beak_up = _ribbon_from_centerline(
        [(-10.0, 12.0), (14.0, 20.0), (42.0, 10.0), (58.0, -14.0)],
        [8.4, 9.2, 6.4, 1.4],
        prof_baroque_keel(z_foot=2.0, z_peak_fn=lambda s: 9.6 - 3.0 * s, sharpness=0.76),
        n_s=62, n_u=20, name="mz_cb_bu",
    )
    beak_lo = _ribbon_from_centerline(
        [(-8.0, -6.0), (12.0, -4.0), (34.0, -14.0)],
        [5.2, 4.6, 1.6],
        prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=7.6),
        n_s=44, n_u=18, name="mz_cb_bl",
    )
    # 3 staggered razor-sharp crow feathers fanning dramatically back-left (-X/+Y & -X/-Y)!
    f1 = _sculpted_feather(52.0, 13.0, bend_x=-6.0, z_foot=2.0, z_peak=8.4, n_s=40, n_u=18).rotate([0.0, 0.0, 44.0]).translate([-8.0, 8.0, 0.0])
    f2 = _sculpted_feather(48.0, 12.0, bend_x=-4.0, z_foot=2.0, z_peak=8.0, n_s=38, n_u=18).rotate([0.0, 0.0, 76.0]).translate([-10.0, 2.0, 0.0])
    f3 = _sculpted_feather(42.0, 11.2, bend_x=4.0, z_foot=2.0, z_peak=7.6, n_s=36, n_u=16).rotate([0.0, 0.0, 114.0]).translate([-8.0, -6.0, 0.0])
    # Sculpted angular crow-skull brow pad + sharp faceted amethyst eye jewel!
    skull_pad = _beveled_poly(_regular_poly(6, 16.5, 14.5, cx=-2.0, cy=4.0), z_thick=6.8, bevel=1.4, name="mz_cb_sp")
    eye_gem = make_faceted_diamond_gem_mm(4.0, 8.0, 4.4, 7.6, z_base=4.8, z_girdle=8.8, z_apex=12.4, rot_deg=-58.0)

    solid = clip_flat_back_mm(beak_up + beak_lo + f1 + f2 + f3 + skull_pad + eye_gem)
    solid = add_flat_brooch_rig_mm(
        solid,
        brooch_xy=(0.0, 4.0), brooch_len=28.0, brooch_axis="x",
        magnets_xy=[(-2.0, 4.0, 8.2)],
        stitches_xy=[(-24.0, 14.0), (24.0, 8.0)],
    )
    return _ground_manifold(solid)


def _c046_h02_twin_dagger_x_crest() -> mf.Manifold:
    """Moze's Shadow Guard crossed twin-dagger X-crest chest medallion."""
    # Unmistakable bold pierced X-silhouette of two long fluted assassin daggers crossed at ±45 deg!
    blade = _beveled_poly(_ensure_ccw(np.array([
        [0.0, 62.0], [-7.2, 40.0], [-5.4, -28.0], [5.4, -28.0], [7.2, 40.0]
    ], dtype=np.float64)), z_thick=6.6, bevel=1.5, center_peak_add=2.4, name="mz_dg_bl")
    guard = _ribbon_from_centerline([(-18.0, -24.0), (0.0, -18.0), (18.0, -24.0)], [2.8, 5.4, 2.8], prof_baroque_keel(2.0, 8.2), n_s=40, n_u=16, name="mz_dg_gd")
    grip = _sculpted_half_cylinder_tube(0.0, -48.0, 26.0, 4.0, z_foot=2.0, z_peak=7.2, n_s=24, n_u=16, collar_fracs=(0.25, 0.75), collar_add=1.0, name="mz_dg_gr")
    pommel = _beveled_ring_ribbon(4.6, 4.6, 9.2, 9.2, z_foot=1.8, z_rim=6.8, z_floor=4.8, n_seg=40, cy=-54.0, name="mz_dg_pm")
    dag_1 = (blade + guard + grip + pommel).rotate([0.0, 0.0, -42.0])
    dag_2 = (blade + guard + grip + pommel).rotate([0.0, 0.0, 42.0])
    # Central Yaoqing Shadow-Seal diamond bezel binding the crossed blades + faceted amethyst core!
    seal_pad = _beveled_poly(_regular_poly(4, 18.0, 24.0, phase_deg=0.0), z_thick=7.4, bevel=1.5, name="mz_dg_sp")
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 14.5, 19.5, 10.2, 14.0, 5.8, 8.2, z_base=4.2, z_skirt=7.6, z_ridge=11.4, z_groove=8.0)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.4, 7.8, z_base=6.0, z_girdle=9.6, z_apex=13.2)

    solid = clip_flat_back_mm(dag_1 + dag_2 + seal_pad + bez + gem)
    solid = add_flat_brooch_rig_mm(
        solid,
        brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="x",
        magnets_xy=[(0.0, 0.0, 8.2)],
        stitches_xy=[(0.0, 16.0), (0.0, -16.0)],
    )
    return _ground_manifold(solid)


def _c046_h03_obsidian_feather_shoulder_curved() -> mf.Manifold:
    """Moze's asymmetric curved jagged 5-feather obsidian shoulder blade-plate."""
    # Dramatic layered 5-feather jagged raptor wing pauldron fanning asymmetrically down the arm!
    f_specs = [
        (68.0, 16.0, -8.0, -112.0, -24.0, 28.0, 9.2),
        (64.0, 15.0, -6.0, -126.0, -20.0, 14.0, 8.8),
        (58.0, 14.0, -5.0, -140.0, -16.0, 0.0, 8.4),
        (52.0, 13.0, -4.0, -154.0, -12.0, -14.0, 8.0),
        (44.0, 11.8, -3.0, -168.0, -8.0, -26.0, 7.6),
    ]
    feathers = union_all([
        _sculpted_feather(ln, w, bend_x=bx, z_foot=2.0, z_peak=zp, n_s=40, n_u=18).rotate([0.0, 0.0, deg]).translate([tx, ty, 0.0])
        for (ln, w, bx, deg, tx, ty, zp) in f_specs
    ])
    # Sculpted jagged lightning-ridge obsidian shoulder spine cap binding all 5 feather roots!
    spine_cap = _ribbon_from_centerline(
        [(-38.0, 42.0), (-24.0, 22.0), (-14.0, -4.0), (-2.0, -30.0)],
        [7.4, 11.2, 10.6, 6.2],
        prof_baroque_keel(z_foot=2.4, z_peak_fn=lambda s: 10.4 - 1.8 * s, sharpness=0.76),
        n_s=58, n_u=22, name="mz_sh_sp",
    )
    lightning_gem = make_faceted_diamond_gem_mm(-20.0, 18.0, 5.2, 9.4, z_base=5.2, z_girdle=9.2, z_apex=12.8, rot_deg=24.0)
    flat = clip_flat_back_mm(feathers + spine_cap + lightning_gem)
    bridges = [
        (-24.0, 22.0, 12.0, 2.8, 9.6, "y"),
        (-16.0, -2.0, 12.0, 2.8, 9.6, "y"),
        (-6.0, -24.0, 12.0, 2.8, 9.6, "y"),
    ]
    return _wrap_with_clean_bridges(flat, r_horiz=82.0, r_vert=122.0, bridge_specs=bridges, max_edge_mm=1.8)


def _c046_h04_stealth_multibar_waist_buckle() -> mf.Manifold:
    """Moze's low-profile sleek angular stealth multi-bar geometric waist buckle with sculpted wing ribs."""
    # Ultra-sleek `2.5:1` swept-wing stealth belt buckle built from fluted C^2 chevron ribbons + 3 louver bars (>6,000 genuine tris!)
    top_wing = _ribbon_from_centerline(
        [(-64.0, 0.0), (-44.0, 24.0), (0.0, 22.0), (44.0, 24.0), (64.0, 0.0)],
        [4.2, 5.2, 5.0, 5.2, 4.2],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=8.2, z_rim_out=8.6, z_floor=5.8),
        n_s=72, n_u=20, name="mz_bk_tw",
    )
    bot_wing = top_wing.scale([1.0, -1.0, 1.0])
    posts = mirror_x_union(_beveled_bar_2d((28.0, -22.0), (34.0, 22.0), width=6.4, z_thick=7.2, bevel=1.0))
    louvers = union_all([
        _beveled_bar_2d((-30.0, ly), (30.0, ly), width=4.6, z_thick=8.2, bevel=0.9)
        for ly in (-10.0, 0.0, 10.0)
    ])
    # Sculpted circular stealth lock ring + razor-cut diamond latch + curved crow-fang side spurs!
    ctr_ring = _beveled_ring_ribbon(10.5, 10.5, 16.0, 16.0, z_foot=3.2, z_rim=9.4, z_floor=7.0, n_seg=56, name="mz_bk_cr")
    ctr_latch = _beveled_poly(_ensure_ccw(np.array([[0.0, 26.0], [-14.0, 0.0], [0.0, -26.0], [14.0, 0.0]], dtype=np.float64)), z_thick=8.6, bevel=1.5, name="mz_bk_cl")
    ctr_gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.8, 10.8, z_base=5.8, z_girdle=9.4, z_apex=12.6)
    wing_fang_r = _faceted_radial_spike(52.0, 74.0, 0.0, 7.6, z_thick=6.2, z_peak=8.8)

    solid = clip_flat_back_mm(top_wing + bot_wing + posts + louvers + ctr_ring + ctr_latch + ctr_gem + mirror_x_union(wing_fang_r))
    solid = add_flat_brooch_rig_mm(solid, magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(-28.0, 0.0), (28.0, 0.0)])
    return _ground_manifold(solid)


def _c046_p01_crow_feather_hood_pin() -> mf.Manifold:
    """Moze's sharp asymmetric single beveled crow-feather cloak pin."""
    f = _sculpted_feather(32.0, 11.5, bend_x=4.5, z_foot=2.0, z_peak=7.4, n_s=32, n_u=16).translate([0.0, -15.0, 0.0])
    pad = _beveled_poly(_regular_poly(6, 8.6, 10.6, cy=-2.0), z_thick=4.8, bevel=0.8, name="mz_p1_p")
    solid = clip_flat_back_mm(f + pad)
    solid = apply_click_in_clip_slot(solid, 0.0, -2.0, tang_w=6.4, tang_h=2.2, slot_depth_y=11.0, z_floor=1.2, open_dir="-y")
    return _ground_manifold(solid)


def _c046_p02_shadow_kunai_zipper_pull() -> mf.Manifold:
    """Moze's miniature diamond-section shadow dagger fob with ring pommel eyelet."""
    blade = _beveled_poly(_ensure_ccw(np.array([[0.0, 18.0], [-6.8, 0.0], [0.0, -14.0], [6.8, 0.0]], dtype=np.float64)), z_thick=5.8, bevel=1.2, center_peak_add=1.4, name="mz_p2_b")
    eye = make_jump_ring_eyelet(0.0, -17.5, outer_r=4.6, hole_r=2.2, z_base=0.0, z_top=4.6, bevel=0.7, n_seg=28)
    solid = clip_flat_back_mm(blade + eye)
    solid = apply_magnet_pocket(solid, 0.0, 2.0, dia=6.2, depth=1.9)
    return _ground_manifold(solid)


def _c046_p03_stealth_harness_tri_clip() -> mf.Manifold:
    """Moze's angular triangular tactical strap junction clip with louver ribs."""
    tri = _beveled_poly(_ensure_ccw(np.array([[0.0, 17.0], [-16.0, -13.0], [16.0, -13.0]], dtype=np.float64)), z_thick=5.6, bevel=1.1, name="mz_p3_t")
    ribs = union_all([_beveled_bar_2d((-8.0, ry), (8.0, ry), width=2.8, z_thick=7.4, bevel=0.5) for ry in (-6.0, 0.0, 6.0)])
    solid = clip_flat_back_mm(tri + ribs)
    solid = apply_recessed_stitch_tunnel(solid, 0.0, -2.0, axis="x")
    return _ground_manifold(solid)


def _c046_p04_assassin_cuff_talon_stud() -> mf.Manifold:
    """Moze's curved beveled claw-talon sleeve cuff stud."""
    talon = _ribbon_from_centerline([(-10.0, -10.0), (2.0, 2.0), (12.0, 14.0)], [4.8, 5.4, 1.4], prof_baroque_keel(2.0, 7.6), n_s=30, n_u=16, name="mz_p4_t")
    pad = _beveled_poly(_regular_poly(16, 8.6, 8.6), z_thick=4.8, bevel=0.9, name="mz_p4_p")
    solid = clip_flat_back_mm(talon + pad)
    solid = apply_magnet_pocket(solid, 0.0, 0.0, dia=6.2, depth=1.9)
    return _ground_manifold(solid)


def _c046_p05_shadow_cloak_wing_clasp() -> mf.Manifold:
    """Moze's sleek Yaoqing Shadow Guard winged cloak & wrist strap clasp."""
    wing_r = _ribbon_from_centerline([(4.0, 0.0), (18.0, 10.0), (32.0, 4.0)], [5.2, 6.0, 2.0], prof_baroque_keel(2.0, 8.2), n_s=36, n_u=16, name="mz_p5_w")
    body = _beveled_poly(_ensure_ccw(np.array([[0.0, 18.0], [-22.0, 4.0], [-14.0, -16.0], [14.0, -16.0], [22.0, 4.0]], dtype=np.float64)), z_thick=6.0, bevel=1.3, name="mz_p5_b")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.0, 8.6, z_base=3.8, z_girdle=7.4, z_apex=10.4)
    solid = clip_flat_back_mm(body + mirror_x_union(wing_r) + gem)
    solid = add_flat_brooch_rig_mm(solid, magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(-12.0, -6.0), (12.0, -6.0)])
    return _ground_manifold(solid)


def build_c046_spec() -> dict:
    return {
        "code": "C046",
        "slug": "Moze",
        "name": "Moze (Xianzhou Yaoqing — Shadow Guard)",
        "palette": ["#B8C4DC", "#4A4468"],
        "notes": "Canonical Yaoqing Shadow Guard kit featuring Moze's sharp asymmetric crow-beak hood clasp, Shadow Guard crossed twin-dagger X-crest chest medallion, asymmetric curved 5-feather obsidian shoulder blade-plate, and low-profile stealth multi-bar waist buckle, plus crow-feather hood pins, shadow kunai zipper pulls, triangular harness clips, and talon cuff studs.",
        "flagged": [],
        "parts": [
            {"id": "H01", "slug": "Asymmetric_Crow_Beak_Hood_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": False,
             "zone": "Assassin Hood Front Clasp", "mount": "28mm brooch pin bay + Ø8x2mm magnet + 2x flush stitch tunnels", "plate_group": "accent",
             "builder": _c046_h01_crow_beak_hood_clasp},
            {"id": "H02", "slug": "Shadow_Guard_Twin_Dagger_X_Crest", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Center Chest Harness Emblem", "mount": "28mm brooch pin bay + Ø8x2mm magnet + 2x flush stitch tunnels", "plate_group": "accent",
             "builder": _c046_h02_twin_dagger_x_crest},
            {"id": "H03", "slug": "Obsidian_Feather_Shoulder_Plate_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": False,
             "zone": "Asymmetric Left Shoulder Guard", "mount": "3x Hidden 12mm underside shoulder strap bridges", "plate_group": "main",
             "builder": _c046_h03_obsidian_feather_shoulder_curved},
            {"id": "H04", "slug": "Stealth_Multi_Bar_Geometric_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Stealth Tactical Waist Belt", "mount": "Dual pierced belt webbing slots + Ø8x2mm magnet + 2x stitch tunnels", "plate_group": "main",
             "builder": _c046_h04_stealth_multibar_waist_buckle},
            {"id": "P01", "slug": "Crow_Feather_Hood_Pin", "qty": 2, "hero": False, "curved": False, "symmetric": False,
             "zone": "Hood & Cloak Lapel Pins (L/R)", "mount": "Hidden rear click-in collar pinch-clip slot", "plate_group": "accent",
             "builder": _c046_p01_crow_feather_hood_pin},
            {"id": "P02", "slug": "Shadow_Kunai_Zipper_Pull", "qty": 4, "hero": False, "curved": False, "symmetric": True,
             "zone": "Jacket & Belt Pouch Pulls", "mount": "Ring pommel eyelet + flush Ø6x2mm rear magnet pocket", "plate_group": "accent",
             "builder": _c046_p02_shadow_kunai_zipper_pull},
            {"id": "P03", "slug": "Yaoqing_Stealth_Harness_Tri_Clip", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Chest Harness Junctions (L/R)", "mount": "Flush Z=0 rear stitch tunnel", "plate_group": "main",
             "builder": _c046_p03_stealth_harness_tri_clip},
            {"id": "P04", "slug": "Assassin_Cuff_Talon_Stud", "qty": 4, "hero": False, "curved": False, "symmetric": False,
             "zone": "Glove & Forearm Cuff Studs", "mount": "Flush Ø6x2mm rear magnet pocket", "plate_group": "main",
             "builder": _c046_p04_assassin_cuff_talon_stud},
            {"id": "P05", "slug": "Shadow_Cloak_Wing_Clasp", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Cloak Shoulder & Sleeve Straps (L/R)", "mount": "Flush Ø8x2mm rear magnet + 2x stitch tunnels", "plate_group": "accent",
             "builder": _c046_p05_shadow_cloak_wing_clasp},
        ],
    }


# ===========================================================================
# C047 — Sampo & Guinaifen (Masked Fools & Xianzhou)
# ===========================================================================
def _c047_h01_sampo_rogue_shoulder_curved() -> mf.Manifold:
    """Sampo's asymmetric Belobog rogue sweeping sickle-wing 3-spike curved shoulder guard."""
    # Exact Sampo ref-sheet silhouette: curved rogue shoulder collar arc with 3 widely separated dramatic jutting metal fin spikes!
    collar_arc = _ribbon_from_centerline(
        [(-44.0, 32.0), (-26.0, 10.0), (-20.0, -20.0), (-36.0, -48.0)],
        [8.4, 11.4, 11.0, 7.0],
        prof_concave_fluted_band(z_foot=2.2, z_rim_in=8.8, z_rim_out=9.2, z_floor=6.0),
        n_s=62, n_u=22, name="sm_sh_ca",
    )
    # 3 widely separated razor-curved rogue shoulder wing spikes jutting out asymmetrically to the right (+X)!
    sp1 = _ribbon_from_centerline([(-32.0, 26.0), (4.0, 42.0), (46.0, 58.0)], [7.4, 8.4, 2.2], prof_acanthus_blade(2.2, 2.2, 9.6), n_s=50, n_u=18, name="sm_sh_s1")
    sp2 = _ribbon_from_centerline([(-24.0, 4.0), (16.0, 12.0), (58.0, 4.0)], [7.2, 8.0, 2.2], prof_acanthus_blade(2.2, 2.2, 9.4), n_s=50, n_u=18, name="sm_sh_s2")
    sp3 = _ribbon_from_centerline([(-24.0, -22.0), (10.0, -24.0), (44.0, -44.0)], [6.8, 7.2, 2.0], prof_acanthus_blade(2.2, 2.2, 9.0), n_s=48, n_u=18, name="sm_sh_s3")
    # Slanted armor tie-bar leaving deep pierced triangular vents between the 3 splayed spikes!
    tie = _beveled_bar_2d((-8.0, -24.0), (4.0, 38.0), width=7.6, z_thick=7.4, bevel=1.2)
    bolts = union_all([_hex_bolt_boss(bx, by, 3.8, z_base=4.2, z_top=9.8) for (bx, by) in [(-34.0, 24.0), (-22.0, 0.0), (-24.0, -24.0)]])
    gem = make_faceted_diamond_gem_mm(-16.0, 6.0, 5.8, 9.2, z_base=4.6, z_girdle=8.8, z_apex=12.4, rot_deg=-18.0)
    flat = clip_flat_back_mm(collar_arc + sp1 + sp2 + sp3 + tie + bolts + gem)
    bridges = [
        (-28.0, 20.0, 12.0, 2.8, 9.6, "y"),
        (-16.0, -8.0, 12.0, 2.8, 9.6, "y"),
        (-26.0, -34.0, 12.0, 2.8, 9.6, "y"),
    ]
    return _wrap_with_clean_bridges(flat, r_horiz=84.0, r_vert=124.0, bridge_specs=bridges, max_edge_mm=1.8)


def _c047_h02_masked_fools_jester_brooch() -> mf.Manifold:
    """Sampo's Masked Fools 3-point jester-cap crown, harlequin diamond & coin lapel brooch."""
    # Playful iconic 3-point curling jester-cap crown with 3 domed jingle bells atop a pierced harlequin diamond!
    jester_mid = _ribbon_from_centerline([(0.0, 18.0), (0.0, 46.0)], [6.2, 2.6], prof_baroque_keel(2.0, 8.4), n_s=30, n_u=16, name="sm_jf_jm")
    jester_r = _ribbon_from_centerline(
        [(8.0, 16.0), (28.0, 38.0), (46.0, 36.0), (50.0, 22.0)],
        [5.6, 5.4, 4.2, 2.2],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=8.0, z_rim_out=8.4, z_floor=5.6),
        n_s=50, n_u=18, name="sm_jf_jr",
    )
    bells = union_all([
        make_domed_bead_mm(bx, by, 6.2, 6.2, z_base=0.0, z_foot=2.4, z_peak=9.6, n_ang=24, n_rad=8)
        for (bx, by) in [(0.0, 50.0), (-50.0, 20.0), (50.0, 20.0)]
    ])
    # Pierced harlequin diamond frame + grinning crescent cheek rib + flanking sculpted Belobog coins!
    harl_poly = _ensure_ccw(np.array([[0.0, 24.0], [-34.0, -10.0], [0.0, -48.0], [34.0, -10.0]], dtype=np.float64))
    harl_frame = _beveled_frame_from_poly(harl_poly, ring_w=7.6, z_thick=7.0, bevel=1.4, name="sm_jf_hf")
    grin_pts = [(24.0 * math.cos(a), -12.0 - 16.0 * math.sin(a)) for a in np.linspace(0.08 * math.pi, 0.92 * math.pi, 13)]
    grin = _ribbon_from_centerline(grin_pts, [2.2 + 3.4 * math.sin(t * math.pi) for t in np.linspace(0.0, 1.0, 13)], prof_baroque_keel(2.2, 8.8), n_s=52, n_u=18, name="sm_jf_gr")
    coin_r = _beveled_ring_ribbon(6.5, 6.5, 13.0, 13.0, z_foot=2.0, z_rim=7.8, z_floor=5.4, n_seg=48, cx=34.0, cy=-24.0, name="sm_jf_cn")
    ctr_pad = _beveled_poly(_regular_poly(8, 16.0, 14.0, phase_deg=22.5, cy=-4.0), z_thick=6.2, bevel=1.2, name="sm_jf_cp")
    ctr_gem = make_faceted_diamond_gem_mm(0.0, -4.0, 5.4, 8.4, z_base=4.2, z_girdle=8.0, z_apex=11.6)

    solid = clip_flat_back_mm(jester_mid + mirror_x_union(jester_r + coin_r) + bells + harl_frame + grin + ctr_pad + ctr_gem)
    solid = add_flat_brooch_rig_mm(
        solid,
        brooch_xy=(0.0, -4.0), brooch_len=28.0, brooch_axis="x",
        magnets_xy=[(0.0, -4.0, 8.2)],
        stitches_xy=[(0.0, 16.0), (0.0, -28.0)],
    )
    return _ground_manifold(solid)


def _c047_h03_guinaifen_fiery_gourd_clasp() -> mf.Manifold:
    """Guinaifen's sculpted figure-8 fiery Xianzhou gourd (hulu) & flame-lantern chest clasp."""
    # Unmistakable figure-8 double-bulb auspicious Xianzhou gourd (hulu) cinched at the waist!
    upper_bulb = make_domed_bead_mm(0.0, 22.0, 19.0, 18.0, z_base=0.0, z_foot=3.2, z_peak=9.8, n_ang=40, n_rad=10)
    lower_bulb = make_domed_bead_mm(0.0, -18.0, 27.5, 25.5, z_base=0.0, z_foot=3.2, z_peak=10.8, n_ang=48, n_rad=12)
    # Cinched golden waist-ribbon sash with scalloped bow loops wrapping the gourd neck!
    sash = _beveled_bar_2d((-22.0, 4.0), (22.0, 4.0), width=9.6, z_thick=8.6, bevel=1.4)
    # Sweeping C^2 fiery Xianzhou flame-cloud ribbons licking upward from both flanks of the gourd!
    flame_r = _ribbon_from_centerline(
        [(18.0, -26.0), (38.0, -14.0), (42.0, 10.0), (30.0, 34.0), (14.0, 48.0)],
        [3.6, 4.8, 5.2, 4.0, 1.6],
        prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=8.8),
        n_s=68, n_u=20, name="gn_gd_fl",
    )
    # Sculpted golden lantern crown cap (+Y) + faceted crimson fire-jade belly gem + top/bottom eyelets!
    cap = _beveled_poly(_rounded_rect_poly(18.0, 11.0, 3.0, cy=42.0), z_thick=7.6, bevel=1.3, name="gn_gd_cp")
    belly_bez = make_beveled_diamond_bezel_mm(0.0, -18.0, 12.5, 15.5, 8.8, 11.2, 4.8, 6.4, z_base=5.2, z_skirt=8.6, z_ridge=11.8, z_groove=8.8)
    belly_gem = make_faceted_diamond_gem_mm(0.0, -18.0, 4.6, 6.2, z_base=7.0, z_girdle=10.2, z_apex=13.4)
    e_top = make_jump_ring_eyelet(0.0, 52.0, outer_r=5.6, hole_r=2.6, z_base=0.0, z_top=5.0, bevel=0.75, n_seg=32)
    eyelets_bot = union_all([
        make_jump_ring_eyelet(ex, -46.5 if ex == 0.0 else -40.5, outer_r=4.2, hole_r=2.0, z_base=0.0, z_top=4.6, bevel=0.7, n_seg=30)
        for ex in (-16.0, 0.0, 16.0)
    ])

    solid = clip_flat_back_mm(upper_bulb + lower_bulb + sash + mirror_x_union(flame_r) + cap + belly_bez + belly_gem + e_top + eyelets_bot)
    solid = add_flat_brooch_rig_mm(
        solid,
        brooch_xy=(0.0, -14.0), brooch_len=28.0, brooch_axis="x",
        magnets_xy=[(0.0, -14.0, 8.2)],
        stitches_xy=[(0.0, 22.0), (0.0, -32.0)],
    )
    return _ground_manifold(solid)


def _c047_h04_guinaifen_twin_firecracker_hairpin() -> mf.Manifold:
    """Guinaifen's festive Xianzhou twin-firecracker & cloud-scroll hairpin."""
    # Unmistakable festive street-performer silhouette: cloud-bow topper suspending TWO angled firecracker tubes!
    cloud_r = _sculpted_cloud_curl(4.0, 26.0, scale=1.08, flip_x=False, z_foot=2.0, z_peak=8.2)
    bow_knot = _beveled_poly(_regular_poly(8, 13.5, 12.0, phase_deg=22.5, cy=32.0), z_thick=7.4, bevel=1.4, name="gn_fc_kn")
    knot_gem = make_faceted_diamond_gem_mm(0.0, 32.0, 4.8, 6.6, z_base=4.8, z_girdle=8.4, z_apex=11.6)
    # Two prominent angled cylindrical firecracker tubes hanging cleanly at ±13 deg with gold foil collar bands!
    tube_r = _sculpted_half_cylinder_tube(
        0.0, -46.0, 62.0, 9.2, z_foot=1.8, z_peak=10.6, n_s=44, n_u=22,
        collar_fracs=(0.14, 0.50, 0.86), collar_add=1.4, name="gn_fc_tb",
    ).rotate([0.0, 0.0, 11.0]).translate([14.0, 8.0, 0.0])
    # Sculpted curved braided fuse spark curls rising from the topper + cross-tie bar + twin bottom tassel eyelets!
    fuse_r = _ribbon_from_centerline(
        [(10.0, 40.0), (18.0, 52.0), (8.0, 60.0)],
        [2.6, 2.4, 1.2],
        prof_baroque_keel(2.0, 7.2),
        n_s=32, n_u=14, name="gn_fc_fs",
    )
    tie_bar = _beveled_bar_2d((-18.0, 12.0), (18.0, 12.0), width=7.4, z_thick=6.2, bevel=1.0)
    eye_r = make_jump_ring_eyelet(22.0, -42.0, outer_r=4.8, hole_r=2.2, z_base=0.0, z_top=4.8, bevel=0.75, n_seg=30)

    solid = clip_flat_back_mm(mirror_x_union(cloud_r + tube_r + fuse_r + eye_r) + bow_knot + knot_gem + tie_bar)
    solid = add_flat_brooch_rig_mm(
        solid,
        hair_clip_xy=(0.0, 28.0),
        magnets_xy=[(-14.0, -6.0, 6.2), (14.0, -6.0, 6.2)],
    )
    return _ground_manifold(solid)


def _c047_p01_sampo_rogue_strap_buckle() -> mf.Manifold:
    """Sampo's chamfered asymmetric rogue-harness roller buckle with sculpted roller & brass studs."""
    poly = _ensure_ccw(np.array([[-18.0, 13.0], [-14.0, -13.0], [18.0, -11.0], [16.0, 13.0]], dtype=np.float64))
    frame = _beveled_frame_from_poly(poly, ring_w=5.2, z_thick=5.8, bevel=1.0, name="sg_p1_f")
    roller = _sculpted_half_cylinder_tube(-15.0, -11.0, 22.0, 3.6, z_foot=2.0, z_peak=7.6, n_s=24, n_u=16, collar_fracs=(0.25, 0.75), collar_add=0.7, name="sg_p1_r")
    bar = _beveled_bar_2d((0.0, -11.0), (0.0, 11.0), width=5.4, z_thick=6.4, bevel=0.9)
    studs = union_all([make_domed_bead_mm(13.0, py, 2.4, 2.4, z_base=3.0, z_foot=5.8, z_peak=7.8, n_ang=16, n_rad=6) for py in (-8.5, 8.5)])
    solid = clip_flat_back_mm(frame + roller + bar + studs)
    solid = apply_recessed_stitch_tunnel(solid, 0.0, 0.0, axis="y")
    return _ground_manifold(solid)


def _c047_p02_belobog_shield_coin_charm() -> mf.Manifold:
    """Sampo's notched octagonal Belobog shield coin charm with mask-diamond relief."""
    coin = _beveled_poly(_regular_poly(8, 12.8, 12.8, phase_deg=22.5), z_thick=5.2, bevel=1.0, name="sg_p2_c")
    rim = _beveled_ring_ribbon(8.4, 8.4, 11.6, 11.6, z_foot=3.0, z_rim=6.8, z_floor=5.4, n_seg=36, name="sg_p2_r")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.2, 6.0, z_base=3.2, z_girdle=6.2, z_apex=8.6)
    eye = make_jump_ring_eyelet(0.0, 15.2, outer_r=3.8, hole_r=1.8, z_base=0.0, z_top=4.4, bevel=0.6, n_seg=26)
    solid = clip_flat_back_mm(coin + rim + gem + eye)
    solid = apply_magnet_pocket(solid, 0.0, 0.0, dia=6.2, depth=1.9)
    return _ground_manifold(solid)


def _c047_p03_guinaifen_lantern_collar_pin() -> mf.Manifold:
    """Guinaifen's miniature fluted Chinese lantern & cloud collar pin."""
    body = make_domed_bead_mm(0.0, 0.0, 13.0, 11.2, z_base=0.0, z_foot=2.6, z_peak=8.2, n_ang=32, n_rad=9)
    caps = _beveled_bar_2d((-8.0, 10.0), (8.0, 10.0), width=4.4, z_thick=6.2, bevel=0.8) + _beveled_bar_2d((-8.0, -10.0), (8.0, -10.0), width=4.4, z_thick=6.2, bevel=0.8)
    solid = clip_flat_back_mm(body + caps)
    solid = apply_click_in_clip_slot(solid, 0.0, 0.0, tang_w=6.4, tang_h=2.2, slot_depth_y=11.0, z_floor=1.2, open_dir="-y")
    return _ground_manifold(solid)


def _c047_p04_firecracker_sash_bell_bead() -> mf.Manifold:
    """Guinaifen's fluted festive gold firecracker-drum waist cord finial."""
    drum = _sculpted_half_cylinder_tube(0.0, -12.0, 24.0, 8.6, z_foot=1.8, z_peak=8.6, n_s=28, n_u=18, collar_fracs=(0.18, 0.82), collar_add=1.2, name="sg_p4_d")
    e_top = make_jump_ring_eyelet(0.0, 14.8, outer_r=4.0, hole_r=1.9, z_base=0.0, z_top=4.4, bevel=0.65, n_seg=26)
    e_bot = make_jump_ring_eyelet(0.0, -14.8, outer_r=3.8, hole_r=1.8, z_base=0.0, z_top=4.2, bevel=0.65, n_seg=26)
    solid = clip_flat_back_mm(drum + e_top + e_bot)
    solid = apply_magnet_pocket(solid, 0.0, 0.0, dia=6.2, depth=1.9)
    return _ground_manifold(solid)


def build_c047_spec() -> dict:
    return {
        "code": "C047",
        "slug": "Sampo_And_Guinaifen",
        "name": "Sampo & Guinaifen (Masked Fools & Xianzhou)",
        "palette": ["#D8402C", "#E2B648"],
        "notes": "Canonical Masked Fools & Xianzhou Duo Kit combining Sampo's asymmetric 3-tier spiked-wing Belobog rogue curved shoulder guard & Masked Fools jester-cap lapel brooch with Guinaifen's sculpted figure-8 fiery gourd chest clasp & twin-firecracker festive hairpins, plus rogue strap buckles, Belobog shield coins, lantern collar pins, and firecracker cord beads.",
        "flagged": [],
        "parts": [
            {"id": "H01", "slug": "Sampo_Rogue_Shoulder_Guard_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": False,
             "zone": "Sampo Asymmetric Right Shoulder", "mount": "3x Hidden 12-14mm underside shoulder strap bridges", "plate_group": "accent",
             "builder": _c047_h01_sampo_rogue_shoulder_curved},
            {"id": "H02", "slug": "Sampo_Masked_Fools_Jester_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Sampo Jacket Lapel Crest", "mount": "28mm brooch pin bay + Ø8x2mm magnet + 2x flush stitch tunnels", "plate_group": "accent",
             "builder": _c047_h02_masked_fools_jester_brooch},
            {"id": "H03", "slug": "Guinaifen_Fiery_Gourd_Chest_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Guinaifen Chest / Lantern Sash", "mount": "28mm brooch pin bay + Ø8x2mm magnet + 2x stitch tunnels + 4x eyelets", "plate_group": "main",
             "builder": _c047_h03_guinaifen_fiery_gourd_clasp},
            {"id": "H04", "slug": "Guinaifen_Twin_Firecracker_Hairpin", "qty": 2, "hero": True, "curved": False, "symmetric": True,
             "zone": "Guinaifen Side Hair Ornaments (L/R)", "mount": "MW_66 hair-clip tunnel + 2x Ø6x2mm magnets + 2x tassel eyelets", "plate_group": "main",
             "builder": _c047_h04_guinaifen_twin_firecracker_hairpin},
            {"id": "P01", "slug": "Sampo_Rogue_Leather_Strap_Buckle", "qty": 2, "hero": False, "curved": False, "symmetric": False,
             "zone": "Sampo Harness Straps (L/R)", "mount": "Flush Z=0 rear stitch tunnel", "plate_group": "accent",
             "builder": _c047_p01_sampo_rogue_strap_buckle},
            {"id": "P02", "slug": "Sampo_Belobog_Shield_Coin_Charm", "qty": 4, "hero": False, "curved": False, "symmetric": True,
             "zone": "Sampo Belt & Pouch Coins", "mount": "Top eyelet + flush Ø6x2mm rear magnet pocket", "plate_group": "accent",
             "builder": _c047_p02_belobog_shield_coin_charm},
            {"id": "P03", "slug": "Guinaifen_Lantern_Cloud_Collar_Pin", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Guinaifen Robe Collar Tips (L/R)", "mount": "Hidden rear click-in collar pinch-clip slot", "plate_group": "main",
             "builder": _c047_p03_guinaifen_lantern_collar_pin},
            {"id": "P04", "slug": "Guinaifen_Firecracker_Sash_Bell_Bead", "qty": 4, "hero": False, "curved": False, "symmetric": True,
             "zone": "Guinaifen Waist & Sleeve Tassels", "mount": "Top/bottom eyelets + flush Ø6x2mm rear magnet pocket", "plate_group": "main",
             "builder": _c047_p04_firecracker_sash_bell_bead},
        ],
    }


# ===========================================================================
# C048 — Rappa (Galaxy Rangers — Dazzling Ninja)
# ===========================================================================
def _c048_h01_neon_graffiti_visor_crest() -> mf.Manifold:
    """Rappa's Galaxy Rangers horned neon-graffiti geometric visor-cap crest."""
    # Unmistakable horned cyber-oni visor cap silhouette straight from Rappa's official render!
    brow_poly = _ensure_ccw(np.array([
        [-64.0, -8.0], [-46.0, 12.0], [-20.0, 14.0], [0.0, 4.0], [20.0, 14.0], [46.0, 12.0],
        [64.0, -8.0], [48.0, -24.0], [24.0, -14.0], [0.0, -26.0], [-24.0, -14.0], [-48.0, -24.0],
    ], dtype=np.float64))
    brow = _beveled_poly(brow_poly, z_thick=6.6, bevel=1.3, name="rp_vs_br")
    # Twin dramatic sweeping cyber-oni cap HORNS jutting up-outward at ±38 deg!
    horn_r = _ribbon_from_centerline(
        [(18.0, 8.0), (28.0, 30.0), (42.0, 48.0), (34.0, 58.0)],
        [7.6, 6.8, 4.4, 1.8],
        prof_baroque_keel(z_foot=2.0, z_peak_fn=lambda s: 9.8 - 2.6 * s, sharpness=0.74),
        n_s=52, n_u=20, name="rp_vs_hr",
    )
    # Street-graffiti lightning zigzag relief channels across the brow flanks + Galaxy Ranger cyber-star center!
    zig_r = _ribbon_from_centerline(
        [(16.0, -8.0), (30.0, 4.0), (38.0, -12.0), (54.0, -6.0)],
        [2.8, 3.0, 3.0, 2.0],
        prof_baroque_keel(z_foot=4.6, z_peak_fn=9.6, sharpness=0.72),
        n_s=44, n_u=16, name="rp_vs_zg",
    )
    ctr_star = make_radial_star_mm(0.0, -8.0, 4, 18.0, 14.0, 6.2, z_base=3.4, z_skirt=7.0, z_valley=8.0, z_apex=12.4, phase_deg=45.0)
    horn_rings_r = _beveled_bar_2d((22.0, 22.0), (34.0, 16.0), width=4.6, z_thick=9.2, bevel=0.8)

    solid = clip_flat_back_mm(brow + mirror_x_union(horn_r + zig_r + horn_rings_r) + ctr_star)
    solid = add_flat_brooch_rig_mm(
        solid,
        brooch_xy=(0.0, -6.0), brooch_len=28.0, brooch_axis="x",
        magnets_xy=[(0.0, -6.0, 8.2)],
        stitches_xy=[(-34.0, -6.0), (34.0, -6.0)],
    )
    return _ground_manifold(solid)


def _c048_h02_dazzling_ninja_shuriken_clasp() -> mf.Manifold:
    """Rappa's Dazzling Ninja 4-point con-safe swirled shuriken chest harness clasp."""
    # Unmistakable 4-blade swirled pinwheel shuriken with rounded con-safe 2.8mm blunted tips + pierced hub ring!
    one_blade = _ribbon_from_centerline(
        [(14.0, 6.0), (26.0, 24.0), (38.0, 42.0), (26.0, 50.0)],
        [7.2, 8.6, 5.8, 2.8],
        prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=9.2),
        n_s=54, n_u=20, name="rp_sh_b1",
    )
    # Con-safe rounded tip cap so zero sharp knife points exist on convention floor!
    tip_cap = make_domed_bead_mm(26.0, 50.0, 3.2, 3.2, z_base=0.0, z_foot=2.2, z_peak=6.6, n_ang=20, n_rad=7)
    blade_unit = one_blade + tip_cap
    blades = union_all([blade_unit.rotate([0.0, 0.0, k * 90.0]) for k in range(4)])
    # Pierced central cyber-ring cutout spanned by 4 diagonal spoke ribs & Galaxy Ranger hub star!
    ring = _beveled_ring_ribbon(14.0, 14.0, 22.5, 22.5, z_foot=2.0, z_rim=8.6, z_floor=6.0, n_seg=64, name="rp_sh_rg")
    spokes = union_all([
        _beveled_bar_2d((0.0, 0.0), (19.0 * math.cos(k * math.pi / 2.0 + math.pi / 4.0), 19.0 * math.sin(k * math.pi / 2.0 + math.pi / 4.0)), width=5.6, z_thick=6.8, bevel=1.0)
        for k in range(4)
    ])
    hub = _beveled_poly(_regular_poly(8, 12.5, 12.5, phase_deg=22.5), z_thick=7.4, bevel=1.3, name="rp_sh_hb")
    hub_star = make_radial_star_mm(0.0, 0.0, 4, 10.5, 10.5, 4.2, z_base=4.8, z_skirt=7.8, z_valley=8.6, z_apex=12.0, phase_deg=0.0)

    solid = clip_flat_back_mm(blades + ring + spokes + hub + hub_star)
    solid = add_flat_brooch_rig_mm(
        solid,
        brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="x",
        magnets_xy=[(0.0, 0.0, 8.2)],
        stitches_xy=[(-18.0, 0.0), (18.0, 0.0)],
    )
    return _ground_manifold(solid)


def _c048_h03_boombox_cassette_belt_buckle() -> mf.Manifold:
    """Rappa's cyber-streetwear boombox & cassette-tape belt buckle with tall carry handle, whip antennas & twin open reels."""
    # Unmistakable retro-cyber boombox silhouette: tall open handle + twin diagonal whip antennas + giant pierced 6-spoke reels!
    chassis = _beveled_poly(_rounded_rect_poly(114.0, 50.0, 6.0, cy=-12.0), z_thick=7.6, bevel=1.5, name="rp_bb_ch")
    cut_l = mf.Manifold.cylinder(14.0, 19.5, 19.5, 48).translate([-32.0, -12.0, -2.0])
    cut_r = mf.Manifold.cylinder(14.0, 19.5, 19.5, 48).translate([32.0, -12.0, -2.0])
    reel_ring_r = _beveled_ring_ribbon(16.5, 16.5, 22.0, 22.0, z_foot=3.2, z_rim=9.8, z_floor=7.2, n_seg=56, cx=32.0, cy=-12.0, name="rp_bb_rr")
    reel_spokes_r = union_all([
        _beveled_bar_2d((32.0, -12.0), (32.0 + 19.5 * math.cos(k * math.pi / 3.0), -12.0 + 19.5 * math.sin(k * math.pi / 3.0)), width=3.2, z_thick=6.6, bevel=0.6)
        for k in range(6)
    ])
    reel_hub_r = make_domed_bead_mm(32.0, -12.0, 5.8, 5.8, z_base=0.0, z_foot=4.2, z_peak=9.8, n_ang=24, n_rad=8)
    # Tall open-arch top carry handle bar rising boldly to Y=+42mm (huge open handle window!)
    handle = _ribbon_from_centerline(
        [(-38.0, 12.0), (-34.0, 40.0), (0.0, 42.0), (34.0, 40.0), (38.0, 12.0)],
        [4.8, 5.0, 5.4, 5.0, 4.8],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=8.2, z_rim_out=8.6, z_floor=5.8),
        n_s=64, n_u=20, name="rp_bb_hd",
    )
    # Twin angled boombox radio whip-antennas with domed tips jutting diagonally from upper corners!
    ant_r = _beveled_bar_2d((46.0, 10.0), (68.0, 46.0), width=4.4, z_thick=6.4, bevel=0.8) + make_domed_bead_mm(68.0, 46.0, 4.2, 4.2, z_base=0.0, z_foot=2.6, z_peak=7.6, n_ang=20, n_rad=6)
    eq_bars = union_all([
        _beveled_bar_2d((ex, -28.0), (ex, ey), width=3.6, z_thick=9.8, bevel=0.6)
        for (ex, ey) in [(-8.0, -10.0), (-2.6, 2.0), (2.6, -6.0), (8.0, 6.0)]
    ])
    side_ear_r = _beveled_frame_from_poly(_rounded_rect_poly(14.0, 32.0, 3.0, cx=59.0, cy=-12.0), ring_w=4.4, z_thick=6.6, bevel=0.9, name="rp_bb_se")

    solid = clip_flat_back_mm((chassis - cut_l - cut_r) + mirror_x_union(reel_ring_r + reel_spokes_r + reel_hub_r + ant_r + side_ear_r) + handle + eq_bars)
    solid = add_flat_brooch_rig_mm(solid, magnets_xy=[(0.0, -12.0, 8.2)], stitches_xy=[(-14.0, -30.0), (14.0, -30.0)])
    return _ground_manifold(solid)


def _c048_h04_ninja_techwear_bracer_curved() -> mf.Manifold:
    """Rappa's asymmetric curved open-frame cyber-ninja exoskeleton wrist-bracer with jagged lightning fin."""
    # Bold ASYMMETRIC open-frame exoskeleton forearm bracer with 2 GIANT diagonal pierced tech-vents + overhanging lightning fin!
    outer_frame = _ribbon_from_centerline(
        [(-34.0, 56.0), (16.0, 54.0), (42.0, 20.0), (38.0, -54.0), (-12.0, -54.0), (-40.0, -14.0), (-34.0, 56.0)],
        [7.4, 7.6, 7.8, 7.4, 7.6, 7.4, 7.4],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=8.2, z_rim_out=8.6, z_floor=5.8),
        n_s=84, n_u=20, name="rp_br_fr",
    )
    # Diagonal lightning-bolt armor spine crossing the giant pierced interior & jutting off the upper-right flank!
    bolt_rib = _ribbon_from_centerline(
        [(-30.0, 42.0), (-2.0, 14.0), (22.0, 24.0), (58.0, 42.0)],
        [5.8, 6.8, 6.2, 2.2],
        prof_baroque_keel(z_foot=2.4, z_peak_fn=9.8, sharpness=0.74),
        n_s=52, n_u=18, name="rp_br_lt",
    )
    bolt_lo = _ribbon_from_centerline(
        [(-34.0, -14.0), (2.0, -4.0), (34.0, -44.0)],
        [5.6, 6.4, 5.4],
        prof_baroque_keel(z_foot=2.4, z_peak_fn=9.4, sharpness=0.74),
        n_s=44, n_u=18, name="rp_br_ll",
    )
    bolts = union_all([_hex_bolt_boss(bx, by, 3.8, z_base=4.2, z_top=9.8) for (bx, by) in [(-24.0, 48.0), (14.0, 48.0), (-10.0, -48.0), (30.0, -48.0)]])
    flat = clip_flat_back_mm(outer_frame + bolt_rib + bolt_lo + bolts)
    bridges = [(-8.0, 52.0, 12.0, 2.8, 9.6, "y"), (10.0, -52.0, 12.0, 2.8, 9.6, "y")]
    return _wrap_with_clean_bridges(flat, r_horiz=46.0, r_vert=None, bridge_specs=bridges, max_edge_mm=1.8)


def _c048_p01_cyber_kunai_charm_fob() -> mf.Manifold:
    """Rappa's con-safe rounded-tip miniature cyber-kunai belt charm with finger-ring pommel."""
    blade = _beveled_poly(_ensure_ccw(np.array([[0.0, 16.0], [-8.0, -2.0], [0.0, -10.0], [8.0, -2.0]], dtype=np.float64)), z_thick=5.8, bevel=1.2, center_peak_add=1.4, name="rp_p1_b")
    tip = make_domed_bead_mm(0.0, 15.8, 2.8, 2.8, z_base=0.0, z_foot=2.2, z_peak=5.6, n_ang=16, n_rad=6)
    ring = _beveled_ring_ribbon(4.8, 4.8, 9.2, 9.2, z_foot=1.8, z_rim=6.4, z_floor=4.6, n_seg=36, cy=-16.0, name="rp_p1_r")
    solid = clip_flat_back_mm(blade + tip + ring)
    solid = apply_magnet_pocket(solid, 0.0, 0.0, dia=6.2, depth=1.9)
    return _ground_manifold(solid)


def _c048_p02_graffiti_star_jacket_pin() -> mf.Manifold:
    """Rappa's jagged offset street-graffiti 5-point burst star pin."""
    star = make_radial_star_mm(0.0, 2.0, 5, 16.5, 14.0, 7.2, z_base=0.0, z_skirt=2.6, z_valley=5.0, z_apex=8.8, phase_deg=72.0)
    tail = _beveled_bar_2d((0.0, -4.0), (14.0, -14.0), width=4.6, z_thick=6.2, bevel=0.8)
    pad = _beveled_poly(_regular_poly(20, 9.8, 9.8, cy=1.0), z_thick=4.8, bevel=0.8, name="rp_p2_p")
    solid = clip_flat_back_mm(star + tail + pad)
    solid = apply_click_in_clip_slot(solid, 0.0, 1.0, tang_w=6.4, tang_h=2.2, slot_depth_y=11.0, z_floor=1.2, open_dir="-y")
    return _ground_manifold(solid)


def _c048_p03_techwear_strap_lock_slide() -> mf.Manifold:
    """Rappa's angular chamfered ninja-techwear webbing tri-glide strap slide."""
    frame = _beveled_frame_from_poly(_regular_poly(6, 18.0, 14.0, phase_deg=0.0), ring_w=5.0, z_thick=5.8, bevel=1.0, name="rp_p3_f")
    bar = _beveled_bar_2d((0.0, -11.0), (0.0, 11.0), width=5.6, z_thick=6.4, bevel=0.9)
    solid = clip_flat_back_mm(frame + bar)
    solid = apply_recessed_stitch_tunnel(solid, 0.0, 0.0, axis="y")
    return _ground_manifold(solid)


def _c048_p04_neon_speaker_stud_button() -> mf.Manifold:
    """Rappa's circular stepped cyber-speaker cone jacket stud."""
    ring = _beveled_ring_ribbon(6.6, 6.6, 12.6, 12.6, z_foot=2.0, z_rim=7.0, z_floor=5.0, n_seg=44, name="rp_p4_r")
    back = _beveled_poly(_regular_poly(32, 11.8), z_thick=4.6, bevel=0.8, name="rp_p4_b")
    cone = make_domed_bead_mm(0.0, 0.0, 5.2, 5.2, z_base=2.8, z_foot=5.4, z_peak=8.8, n_ang=24, n_rad=8)
    solid = clip_flat_back_mm(ring + back + cone)
    solid = apply_magnet_pocket(solid, 0.0, 0.0, dia=6.2, depth=1.9)
    return _ground_manifold(solid)


def build_c048_spec() -> dict:
    return {
        "code": "C048",
        "slug": "Rappa",
        "name": "Rappa (Galaxy Rangers — Dazzling Ninja)",
        "palette": ["#E6324A", "#38E098"],
        "notes": "Canonical Galaxy Rangers Dazzling Ninja kit featuring Rappa's horned neon-graffiti geometric visor-cap crest, con-safe 4-point swirled shuriken chest harness clasp, cyber-streetwear boombox & cassette-tape belt buckle, and asymmetric curved ninja techwear wrist-bracers, plus con-safe cyber-kunai charms, graffiti star jacket pins, techwear strap slides, and neon speaker studs.",
        "flagged": [],
        "parts": [
            {"id": "H01", "slug": "Neon_Graffiti_Visor_Cap_Crest", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Visor Cap Front Oni-Horn Crest", "mount": "28mm brooch pin bay + Ø8x2mm magnet + 2x flush stitch tunnels", "plate_group": "main",
             "builder": _c048_h01_neon_graffiti_visor_crest},
            {"id": "H02", "slug": "Dazzling_Ninja_Shuriken_Chest_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": False,
             "zone": "Center Chest Harness Clasp", "mount": "28mm brooch pin bay + Ø8x2mm magnet + 2x flush stitch tunnels", "plate_group": "accent",
             "builder": _c048_h02_dazzling_ninja_shuriken_clasp},
            {"id": "H03", "slug": "Boombox_Cassette_Tape_Belt_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Cyber-Streetwear Waist Belt", "mount": "Side belt-loop ears + Ø8x2mm magnet + 2x flush stitch tunnels", "plate_group": "main",
             "builder": _c048_h03_boombox_cassette_belt_buckle},
            {"id": "H04", "slug": "Ninja_Techwear_Wrist_Bracer_Curved", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": False,
             "zone": "Forearm Techwear Bracers (L/R)", "mount": "2x Hidden 16mm underside forearm strap bridges", "plate_group": "main",
             "builder": _c048_h04_ninja_techwear_bracer_curved},
            {"id": "P01", "slug": "Cyber_Kunai_Charm_Fob", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Belt & Thigh Strap Charms", "mount": "Finger-ring pommel + flush Ø6x2mm rear magnet pocket", "plate_group": "accent",
             "builder": _c048_p01_cyber_kunai_charm_fob},
            {"id": "P02", "slug": "Graffiti_Star_Jacket_Pin", "qty": 2, "hero": False, "curved": False, "symmetric": False,
             "zone": "Cropped Jacket Lapel Pins (L/R)", "mount": "Hidden rear click-in collar pinch-clip slot", "plate_group": "accent",
             "builder": _c048_p02_graffiti_star_jacket_pin},
            {"id": "P03", "slug": "Techwear_Strap_Lock_Slide", "qty": 4, "hero": False, "curved": False, "symmetric": True,
             "zone": "Jacket & Shorts Harness Straps", "mount": "Flush Z=0 rear stitch tunnel", "plate_group": "main",
             "builder": _c048_p03_techwear_strap_lock_slide},
            {"id": "P04", "slug": "Neon_Speaker_Stud_Button", "qty": 4, "hero": False, "curved": False, "symmetric": True,
             "zone": "Jacket Collar & Pocket Studs", "mount": "Flush Ø6x2mm rear magnet pocket", "plate_group": "accent",
             "builder": _c048_p04_neon_speaker_stud_button},
        ],
    }


# ---------------------------------------------------------------------------
# 2. Spec Registry, Fast Geometry + 48-Char XY IoU Preflight & Full Runner
# ---------------------------------------------------------------------------
SPEC_BUILDERS = {
    "C037": build_c037_spec,
    "C038": build_c038_spec,
    "C039": build_c039_spec,
    "C040": build_c040_spec,
    "C041": build_c041_spec,
    "C042": build_c042_spec,
    "C043": build_c043_spec,
    "C044": build_c044_spec,
    "C045": build_c045_spec,
    "C046": build_c046_spec,
    "C047": build_c047_spec,
    "C048": build_c048_spec,
}


def _raster_xy_silhouettes(tm: trimesh.Trimesh, size: int = 128, abs_span_mm: float = 240.0) -> tuple[np.ndarray, np.ndarray]:
    """Return BOTH aspect-preserving normalized XY mask AND absolute-mm centered XY mask."""
    v = np.asarray(tm.vertices[:, :2], dtype=np.float64)
    mn, mx = v.min(axis=0), v.max(axis=0)
    ctr = 0.5 * (mn + mx)
    span = max(float(mx[0] - mn[0]), float(mx[1] - mn[1]), 1e-6)
    faces = np.asarray(tm.faces, dtype=np.int64)

    def _draw(vn: np.ndarray) -> np.ndarray:
        img = Image.new("L", (size, size), 0)
        draw = ImageDraw.Draw(img)
        tris = vn[faces]
        for tri in tris:
            draw.polygon([(float(tri[0, 0]), float(tri[0, 1])), (float(tri[1, 0]), float(tri[1, 1])), (float(tri[2, 0]), float(tri[2, 1]))], fill=1)
        return np.asarray(img, dtype=bool)

    vn_norm = (v - ctr) / span * (size - 8.0) + (size * 0.5)
    vn_abs = (v - ctr) / abs_span_mm * (size - 8.0) + (size * 0.5)
    return _draw(vn_norm), _draw(vn_abs)


def _sample_norm_3d_points(tm: trimesh.Trimesh, n_pts: int = 1024) -> np.ndarray:
    """Uniformly sample normalized 3D surface points (centered, max-extent=1) for 3D Chamfer distance."""
    pts, _ = trimesh.sample.sample_surface(tm, n_pts, seed=42)
    mn, mx = pts.min(axis=0), pts.max(axis=0)
    ctr = 0.5 * (mn + mx)
    span = max(float(np.max(mx - mn)), 1e-6)
    return (pts - ctr) / span


def _chamfer_3d(pts_a: np.ndarray, pts_b: np.ndarray) -> float:
    ta, tb = cKDTree(pts_a), cKDTree(pts_b)
    da, _ = tb.query(pts_a, k=1)
    db, _ = ta.query(pts_b, k=1)
    return float(0.5 * (np.mean(da) + np.mean(db)))


def _load_or_build_c001_c036_cache(size: int = 128) -> list[dict]:
    """Load/build cached XY silhouettes & 3D point samples for existing C001–C036 heroes in %TEMP%."""
    cache_p = Path(tempfile.gettempdir()) / f"mw101_c001_c036_sil_cache_{size}.npz"
    meta_p = Path(tempfile.gettempdir()) / f"mw101_c001_c036_sil_meta_{size}.json"
    if cache_p.exists() and meta_p.exists():
        meta = json.loads(meta_p.read_text(encoding="utf-8"))
        arrs = np.load(cache_p)
        norms = arrs["norms"]
        abss = arrs["abss"]
        pts3 = arrs["pts3"]
        for i, m in enumerate(meta):
            m["mask_norm"] = norms[i]
            m["mask_abs"] = abss[i]
            m["pts3"] = pts3[i]
        return meta

    root = get_series_root("MW_101")
    meta, norms, abss, pts3 = [], [], [], []
    for cdir in sorted(root.glob("C*")):
        mp = cdir / "ACCESSORY_MANIFEST.json"
        if not mp.exists():
            continue
        m = json.loads(mp.read_text(encoding="utf-8"))
        code = str(m["code"])
        if int(code[1:]) > 36:
            continue
        for p in m.get("pieces", []):
            uid = str(p["id"])
            if not (p.get("mw99_bespoke_hero") or uid.startswith("H")) or p.get("optional_clean"):
                continue
            stl_p = cdir / "05_Final_STL_Under500k" / p["file"]
            if not stl_p.exists():
                continue
            tm = trimesh.load(stl_p, force="mesh")
            mn_m, ma_m = _raster_xy_silhouettes(tm, size=size)
            meta.append({"code": code, "uid": uid, "file": p["file"]})
            norms.append(mn_m)
            abss.append(ma_m)
            pts3.append(_sample_norm_3d_points(tm, 768))
    np.savez_compressed(cache_p, norms=np.asarray(norms, dtype=bool), abss=np.asarray(abss, dtype=bool), pts3=np.asarray(pts3, dtype=np.float32))
    meta_p.write_text(json.dumps(meta), encoding="utf-8")
    for i, m in enumerate(meta):
        m["mask_norm"] = norms[i]
        m["mask_abs"] = abss[i]
        m["pts3"] = pts3[i]
    return meta


def _iou_bool(a: np.ndarray, b: np.ndarray) -> float:
    inter = int(np.logical_and(a, b).sum())
    if inter == 0:
        return 0.0
    union = int(np.logical_or(a, b).sum())
    return float(inter) / float(max(union, 1))


def _iou_4rot(a: np.ndarray, b: np.ndarray) -> tuple[float, int]:
    """Max 2D XY silhouette IoU across all 4 cardinal rotations (0/90/180/270 deg)."""
    best_iou, best_deg = 0.0, 0
    for k in range(4):
        br = b if k == 0 else np.rot90(b, k)
        val = _iou_bool(a, br)
        if val > best_iou:
            best_iou, best_deg = val, k * 90
    return best_iou, best_deg


def _sample_real_3d_points(tm: trimesh.Trimesh, n_pts: int = 1500) -> np.ndarray:
    """Uniformly sample XYZ-centered real-mm surface points for real-mm bidirectional Chamfer distance."""
    pts, _ = trimesh.sample.sample_surface(tm, n_pts, seed=42)
    mn, mx = pts.min(axis=0), pts.max(axis=0)
    return (pts - 0.5 * (mn + mx)).astype(np.float32)


def run_geometry_preflight(codes: list[str], check_iou: bool = True) -> bool:
    """Fast local geometry + richness + symmetry + genus + FULL 48-char XY Silhouette IoU preflight."""
    from cosplay_series_engine import _check_flat_rear_mount_cavity, _compute_mesh_genus_and_euler
    from mw99_hero_sculpt_engine import export_strict_hero_stl
    from genshin_hardware_primitives import export_verified_stl

    ok_all = True
    b4_heroes: list[dict] = []

    with tempfile.TemporaryDirectory(prefix="mw101_b4_pre_") as td:
        td_p = Path(td)
        for code in codes:
            spec = SPEC_BUILDERS[code]()
            print(f"\n=== PREFLIGHT {code} ({spec['slug']}) ===", flush=True)
            for pdef in spec["parts"]:
                uid = pdef["id"]
                is_hero = bool(pdef.get("hero", False)) or uid.startswith("H")
                is_curved = bool(pdef.get("curved", False))
                stl_p = td_p / f"{code}_{uid}.stl"
                try:
                    sol = pdef["builder"]()
                    if not isinstance(sol, mf.Manifold):
                        sol = build123d_to_manifold(sol, name=f"{code}_{uid}")
                    rep = export_strict_hero_stl(sol, stl_p, 1) if is_hero else export_verified_stl(sol, stl_p, 1)
                    tm = trimesh.load(stl_p, force="mesh")
                    tris = int(rep["triangles"])
                    bb = tm.bounds
                    dx, dy, dz = bb[1] - bb[0]
                    uniq_n = int(len(np.unique(np.round(tm.face_normals, 2), axis=0)))
                    n_fac = max(1, int(len(tm.facets)))
                    tpf = float(tris) / float(n_fac)
                    errs = []
                    if is_hero:
                        if tris < 2000:
                            errs.append(f"tris={tris}<2000")
                        if uniq_n < 600 or tpf > 12.0:
                            errs.append(f"uniq_n={uniq_n}<600 or t/f={tpf:.1f}>12")
                        if check_iou:
                            mn_m, ma_m = _raster_xy_silhouettes(tm, size=128)
                            b4_heroes.append({
                                "code": code, "uid": uid, "file": pdef["slug"],
                                "mask_norm": mn_m, "mask_abs": ma_m,
                                "pts3": _sample_norm_3d_points(tm, 768),
                            })
                    else:
                        if tris < 250:
                            errs.append(f"tris={tris}<250")
                    if dx > 230.0 or dy > 230.0 or dz < 2.2:
                        errs.append(f"dims={dx:.1f}x{dy:.1f}x{dz:.1f}")
                    if pdef.get("symmetric"):
                        verts = np.asarray(tm.vertices, dtype=np.float64)
                        tree = cKDTree(verts)
                        step = max(1, len(verts) // 3000)
                        s = verts[::step].copy()
                        s[:, 0] = -s[:, 0]
                        dists, _ = tree.query(s, k=1)
                        if float(np.mean(dists)) > 0.35:
                            errs.append(f"sym={float(np.mean(dists)):.3f}>0.35")
                    ml = pdef["mount"].lower()
                    if pdef.get("check_rear_mount", True):
                        if (not is_curved) and any(k in ml for k in ("magnet", "brooch", "stitch", "tunnel", "pocket", "bay", "slot")):
                            if not _check_flat_rear_mount_cavity(tm, dz):
                                errs.append("NO_REAR_CAVITY")
                        elif is_curved and any(k in ml for k in ("bridge", "eyelet", "rig", "strap", "elastic")):
                            g, _ = _compute_mesh_genus_and_euler(tm)
                            if g < 1:
                                errs.append(f"GENUS={g}<1")
                    status = "OK" if not errs else f"FAIL({'; '.join(errs)})"
                    if errs:
                        ok_all = False
                    print(
                        f"  [{status:4s}] {uid:4s} {pdef['slug']:44s} | {dx:5.1f}x{dy:5.1f}x{dz:4.1f} | "
                        f"tris={tris:6,d} | uniq_n={uniq_n:5,d} | t/f={tpf:4.1f}",
                        flush=True,
                    )
                except Exception as exc:
                    ok_all = False
                    print(f"  [ERR ] {uid:4s} {pdef['slug']}: {exc}", flush=True)

    if check_iou and b4_heroes:
        print("\n=== 48-CHARACTER ALL-PAIRS XY SILHOUETTE IoU + 3D SEPARATION CHECK ===", flush=True)
        existing = _load_or_build_c001_c036_cache(size=128)
        all_other = existing + b4_heroes
        inter_viol = []
        intra_viol = []
        worst_per_hero = []
        for idx_a, ha in enumerate(b4_heroes):
            best_inter = (0.0, 0.0, "", "")
            best_intra = (0.0, 0.0, "")
            for hb in all_other:
                if hb is ha:
                    continue
                iou_n = _iou_bool(ha["mask_norm"], hb["mask_norm"])
                iou_a = _iou_bool(ha["mask_abs"], hb["mask_abs"])
                iou_max = max(iou_n, iou_a)
                if hb["code"] == ha["code"]:
                    if iou_max > best_intra[0]:
                        best_intra = (iou_max, iou_n, hb["uid"])
                    if iou_max >= 0.65:
                        c3 = _chamfer_3d(ha["pts3"], hb["pts3"])
                        intra_viol.append((iou_max, iou_n, iou_a, c3, ha["code"], ha["uid"], hb["uid"]))
                else:
                    if iou_max > best_inter[0]:
                        best_inter = (iou_max, iou_n, f"{hb['code']}:{hb['uid']}", hb["file"][:28])
                    if iou_max >= 0.72:
                        c3 = _chamfer_3d(ha["pts3"], hb["pts3"])
                        inter_viol.append((iou_max, iou_n, iou_a, c3, f"{ha['code']}:{ha['uid']}", f"{hb['code']}:{hb['uid']}", hb["file"][:26]))
            worst_per_hero.append((best_inter[0], best_intra[0], f"{ha['code']}:{ha['uid']}", ha["file"][:30], best_inter[2], best_inter[3], best_intra[2]))

        worst_per_hero.sort(reverse=True)
        print(f"Scanned {len(b4_heroes)} Batch-4 Heroes vs {len(existing)} C001-C036 Heroes ({len(all_other)} total):", flush=True)
        print(f"  Inter-character violations (IoU >= 0.72): {len(inter_viol)}", flush=True)
        print(f"  Intra-character violations (IoU >= 0.65): {len(intra_viol)}", flush=True)
        print("  Top 15 highest max-IoU Batch-4 Heroes:", flush=True)
        for row in worst_per_hero[:15]:
            print(f"    {row[2]} ({row[3]:30s}) | max_inter={row[0]:.3f} vs {row[4]} ({row[5]}) | max_intra={row[1]:.3f} vs {row[6]}", flush=True)
        if inter_viol:
            ok_all = False
            inter_viol.sort(reverse=True)
            print("  INTER VIOLATIONS (>= 0.72):", flush=True)
            for v in inter_viol[:20]:
                print(f"    IoU={v[0]:.3f} (norm={v[1]:.3f}, abs={v[2]:.3f}, 3D={v[3]:.3f}) | {v[4]} vs {v[5]} ({v[6]})", flush=True)
        if intra_viol:
            ok_all = False
            intra_viol.sort(reverse=True)
            print("  INTRA VIOLATIONS (>= 0.65):", flush=True)
            for v in intra_viol[:20]:
                print(f"    IoU={v[0]:.3f} (norm={v[1]:.3f}, abs={v[2]:.3f}, 3D={v[3]:.3f}) | {v[4]}:{v[5]} vs {v[6]}", flush=True)

    return ok_all


def audit_all_48_mw101() -> dict:
    """Full 48-character (C001–C048) distinctness, SHA-256, uniq_normals>=600, 4-rot XY IoU (0/90/180/270) & real-mm 3D Chamfer audit."""
    root = get_series_root("MW_101")
    dist = audit_series_distinctness(root)

    sha_map: dict[str, list[str]] = {}
    all_heroes: list[dict] = []
    qa_pass_b4 = 0
    low_norm_b4: list[str] = []
    for cdir in sorted(root.glob("C*")):
        mp = cdir / "ACCESSORY_MANIFEST.json"
        if not mp.exists():
            continue
        m = json.loads(mp.read_text(encoding="utf-8"))
        code = str(m["code"])
        if int(code[1:]) >= 37:
            qa = audit_character_pack(cdir, series_root=root, require_renders=True)
            if qa["passed"]:
                qa_pass_b4 += 1
            else:
                print(f"  [QA FAIL] {code}: {qa['errors']}", flush=True)
        for p in m.get("pieces", []):
            uid = str(p["id"])
            if p.get("shared_utility") or p.get("optional_clean"):
                continue
            stl_p = cdir / "05_Final_STL_Under500k" / p["file"]
            if not stl_p.exists():
                continue
            sha = hashlib.sha256(stl_p.read_bytes()).hexdigest()
            sha_map.setdefault(sha, []).append(f"{code}:{uid}:{p['file']}")
            if p.get("mw99_bespoke_hero") or uid.startswith("H"):
                tm = trimesh.load(stl_p, force="mesh")
                if int(code[1:]) >= 37:
                    un = int(len(np.unique(np.round(tm.face_normals, 2), axis=0)))
                    if un < 600:
                        low_norm_b4.append(f"{code}:{uid}={un}")
                mn_m, ma_m = _raster_xy_silhouettes(tm, size=256, abs_span_mm=256.0)
                all_heroes.append({
                    "code": code, "num": int(code[1:]), "uid": uid, "file": p["file"],
                    "curved": bool(p.get("curved_mw99_style", False)),
                    "mask_norm": mn_m, "mask_abs": ma_m,
                    "pts3_mm": _sample_real_3d_points(tm, 1500),
                })

    dup_shas = {k: v for k, v in sha_map.items() if len({x.split(":")[0] for x in v}) >= 2}

    inter_viol = []
    intra_viol = []
    b4xb4_viol = []
    max_b4_inter_abs = 0.0
    max_b4_intra = 0.0
    max_b4_b4 = 0.0
    for i in range(len(all_heroes)):
        ha = all_heroes[i]
        for j in range(i + 1, len(all_heroes)):
            hb = all_heroes[j]
            if ha["num"] < 37 and hb["num"] < 37:
                continue
            iou_a, deg_a = _iou_4rot(ha["mask_abs"], hb["mask_abs"])
            if ha["code"] == hb["code"]:
                max_b4_intra = max(max_b4_intra, iou_a)
                if iou_a >= 0.65:
                    sep = _chamfer_3d(ha["pts3_mm"], hb["pts3_mm"])
                    intra_viol.append((iou_a, deg_a, sep, f"{ha['code']}:{ha['uid']}", hb["uid"]))
            else:
                max_b4_inter_abs = max(max_b4_inter_abs, iou_a)
                if ha["num"] >= 37 and hb["num"] >= 37:
                    max_b4_b4 = max(max_b4_b4, iou_a)
                    if iou_a >= 0.72:
                        sep = _chamfer_3d(ha["pts3_mm"], hb["pts3_mm"])
                        b4xb4_viol.append((iou_a, deg_a, sep, f"{ha['code']}:{ha['uid']}", f"{hb['code']}:{hb['uid']}"))
                if iou_a >= 0.78:
                    sep = _chamfer_3d(ha["pts3_mm"], hb["pts3_mm"])
                    inter_viol.append((iou_a, deg_a, sep, f"{ha['code']}:{ha['uid']}", f"{hb['code']}:{hb['uid']}"))
                elif ha["curved"] and hb["curved"] and iou_a >= 0.74:
                    sep = _chamfer_3d(ha["pts3_mm"], hb["pts3_mm"])
                    if sep < 4.0:
                        inter_viol.append((iou_a, deg_a, sep, f"{ha['code']}:{ha['uid']}", f"{hb['code']}:{hb['uid']}"))

    print(
        f"\n[48-CHAR MW_101 4-ROT AUDIT] chars={dist['characters_scanned']}, heroes={len(all_heroes)}, "
        f"b4_QA={qa_pass_b4}/12, low_uniqN_b4={len(low_norm_b4)}, dup_heroes={len(dist['duplicates'])}, dup_SHAs={len(dup_shas)}, "
        f"inter_clone_viol={len(inter_viol)} (max_abs_4rot={max_b4_inter_abs:.3f}), "
        f"b4xb4>=0.72={len(b4xb4_viol)} (max={max_b4_b4:.3f}), "
        f"intra>=0.65={len(intra_viol)} (max={max_b4_intra:.3f})",
        flush=True,
    )
    if low_norm_b4:
        print("  LOW uniq_normals (<600):", low_norm_b4, flush=True)
    if inter_viol:
        print("  INTER VIOLATIONS:", inter_viol[:10], flush=True)
    if b4xb4_viol:
        print("  B4xB4 VIOLATIONS:", b4xb4_viol[:10], flush=True)
    if intra_viol:
        print("  INTRA VIOLATIONS:", intra_viol[:10], flush=True)
    return {
        "distinctness": dist,
        "qa_pass_b4": qa_pass_b4,
        "low_norm_b4": low_norm_b4,
        "dup_shas": dup_shas,
        "inter_viol": inter_viol,
        "b4xb4_viol": b4xb4_viol,
        "intra_viol": intra_viol,
        "max_b4_inter": max_b4_inter_abs,
        "max_b4_b4": max_b4_b4,
        "max_b4_intra": max_b4_intra,
        "total_heroes": len(all_heroes),
    }


def compose_heroes_collage(codes: list[str]) -> Path:
    """Stitch all 12 Bespoke Heroes Proof PNGs into a crisp 1280px visual QA collage."""
    root = get_series_root("MW_101")
    out_jpg = Path(tempfile.gettempdir()) / "mw101_b4_heroes_collage.jpg"
    imgs: list[tuple[str, Path]] = []
    for code in codes:
        spec = SPEC_BUILDERS[code]()
        p = root / f"{code}_{spec['slug']}_Accessories" / "07_Real_Print_Photos" / f"05_MW_101_{code}_Bespoke_Heroes_Proof.png"
        if p.exists():
            imgs.append((f"{code} {spec['slug']}", p))
    if not imgs:
        raise RuntimeError("No bespoke hero proof PNGs found to stitch!")

    cols = 2
    rows = (len(imgs) + cols - 1) // cols
    cell_w, cell_h = 640, 380
    header_h = 40
    canvas = Image.new("RGB", (cols * cell_w, header_h + rows * cell_h), (14, 16, 22))
    draw = ImageDraw.Draw(canvas)
    draw.rectangle([0, 0, canvas.width, header_h], fill=(28, 34, 48))
    draw.text((14, 12), f"MW_101 Batch 4 (C037-C048) Bespoke Orthographic Heroes Visual QA Collage ({len(imgs)}/12)", fill=(255, 224, 120))
    for idx, (lbl, ip) in enumerate(imgs):
        r, c = divmod(idx, cols)
        x0, y0 = c * cell_w, header_h + r * cell_h
        im = Image.open(ip).convert("RGB")
        im.thumbnail((cell_w - 8, cell_h - 8), Image.Resampling.LANCZOS)
        canvas.paste(im, (x0 + (cell_w - im.width) // 2, y0 + (cell_h - im.height) // 2))
    canvas.save(out_jpg, quality=90)
    print(f"[COLLAGE] Saved {canvas.width}x{canvas.height} hero QA collage -> {out_jpg}", flush=True)
    return out_jpg


def main() -> None:
    ap = argparse.ArgumentParser(description="MW_101 Honkai: Star Rail Batch 4 (C037-C048)")
    ap.add_argument("--pull-refs", action="store_true", help="Pull canonical references & hygiene audit sheets")
    ap.add_argument("--test-geometry", action="store_true", help="Fast geometry + 48-char XY IoU preflight")
    ap.add_argument("--no-iou", action="store_true", help="Skip XY IoU check during quick single-char geometry test")
    ap.add_argument("--codes", nargs="*", default=None, help="Subset of codes e.g. C037 C038")
    ap.add_argument("--no-blender", action="store_true", help="Skip Blender renders (debug only)")
    ap.add_argument("--rebuild-index", action="store_true", help="Rebuild MW_101 root MODEL_LISTING.md & run full 48-char audit")
    ap.add_argument("--audit-48", action="store_true", help="Run full 48-character audit only")
    ap.add_argument("--collage", action="store_true", help="Compose 1280px hero QA collage")
    args = ap.parse_args()

    codes = [c.upper() for c in args.codes] if args.codes else sorted(SPEC_BUILDERS.keys())

    if args.pull_refs:
        pull_all_b4_references(args.codes)
        return

    if args.test_geometry:
        ok = run_geometry_preflight(codes, check_iou=not args.no_iou)
        sys.exit(0 if ok else 1)

    if args.audit_48:
        aud = audit_all_48_mw101()
        ok = (
            aud["distinctness"]["passed"]
            and aud["qa_pass_b4"] == 12
            and not aud["low_norm_b4"]
            and not aud["dup_shas"]
            and not aud["inter_viol"]
            and not aud["b4xb4_viol"]
            and not aud["intra_viol"]
        )
        sys.exit(0 if ok else 1)

    if args.collage and not args.rebuild_index and args.codes is None:
        compose_heroes_collage(codes)
        return

    for code in codes:
        spec = SPEC_BUILDERS[code]()
        # Retry once if Google DriveFS momentarily hiccups under heavy parallel Wave-5 I/O
        for attempt in range(2):
            try:
                run_series_character_build(
                    "MW_101",
                    spec,
                    render_blender=not args.no_blender,
                    write_listing=True,
                    strict_qa=True,
                    rebuild_series_index_after=False,
                )
                break
            except FileNotFoundError:
                if attempt == 0:
                    print(f"  [DRIVE RETRY] Waiting 5s for Google DriveFS before retrying {code}...", flush=True)
                    time.sleep(5.0)
                else:
                    raise

    if args.rebuild_index or len(codes) == len(SPEC_BUILDERS):
        idx_p = rebuild_series_index("MW_101")
        print(f"\n[INDEX REBUILT] {idx_p}", flush=True)
        aud = audit_all_48_mw101()
        if (
            not aud["distinctness"]["passed"]
            or aud["qa_pass_b4"] != 12
            or aud["low_norm_b4"]
            or aud["dup_shas"]
            or aud["inter_viol"]
            or aud["b4xb4_viol"]
            or aud["intra_viol"]
        ):
            raise RuntimeError("48-character MW_101 audit FAILED!")

    if not args.no_blender:
        compose_heroes_collage(sorted(SPEC_BUILDERS.keys()) if args.rebuild_index else codes)


if __name__ == "__main__":
    main()
