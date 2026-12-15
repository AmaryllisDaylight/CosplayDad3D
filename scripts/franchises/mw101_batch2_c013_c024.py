#!/usr/bin/env python3
"""
MW_101 Honkai: Star Rail — Batch 2 (C013–C024, 12 Characters)
=============================================================
Worker 1B museum-grade zero-Tripo procedural cosplay accessory kits
for `@CosplayDad3D` (`manifold3d` + `build123d` + `scipy` + `numpy`).

Strict Zero-Collision Boundaries:
  - Builds ONLY `C013`–`C024` inside `MW_101_Honkai_Star_Rail_Accessories`.
  - Passes `rebuild_series_index_after=False` (Audit Gate 1 rebuilds shared root index).
  - Never touches `C001`–`C012`, `MW_100`, or any `MW_XXAL_*` folder.
"""

from __future__ import annotations

import argparse
import math
import sys
import tempfile
from pathlib import Path
from typing import Callable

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
    _offset_polygon_inward,
    _subdivide_polygon,
    build_crescent_moon_tiara,
    build_curved_laurel_crown,
    build_laurel_leaf_blade,
    build_mannequin_fitted_mask_shell,
)
from cosplay_ref_puller import CharacterRefQuery, pull_series_references
from cosplay_series_engine import (
    build123d_to_manifold,
    get_series_root,
    run_series_character_build,
)
from cosplay_techwear_and_tactical_primitives import (
    _beveled_poly,
    _beveled_slot_cutter,
    _chamfered_box,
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
# 0. Shared Local Sculpting Helpers (High-Res Jewelry / Heraldic / Floral)
# ---------------------------------------------------------------------------
def _rot2d(pts: np.ndarray, deg: float) -> np.ndarray:
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    arr = np.asarray(pts, dtype=np.float64)
    return np.column_stack([c * arr[:, 0] - s * arr[:, 1], s * arr[:, 0] + c * arr[:, 1]])


def _regular_poly(n: int, rx: float, ry: float | None = None, phase_deg: float = 0.0, cx: float = 0.0, cy: float = 0.0) -> np.ndarray:
    ry_v = rx if ry is None else float(ry)
    ang = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False) + math.radians(phase_deg)
    return _ensure_ccw(np.column_stack([cx + rx * np.cos(ang), cy + ry_v * np.sin(ang)]))


def _ribbon_from_centerline(
    pts_xy: list[tuple[float, float]] | np.ndarray,
    half_widths: list[float] | np.ndarray | float,
    profile_fn,
    n_s: int = 72,
    n_u: int = 24,
    z_base: float = -1.2,
    min_tip_w_mm: float = 0.9,
    name: str = "ctr_ribbon",
) -> mf.Manifold:
    """Build a C^2 sculpted ribbon directly from a centerline + per-station half-widths."""
    P = np.asarray(pts_xy, dtype=np.float64)
    N = len(P)
    hw = np.full(N, float(half_widths)) if np.ndim(half_widths) == 0 else np.asarray(half_widths, dtype=np.float64)
    L_pts = np.zeros_like(P)
    R_pts = np.zeros_like(P)
    for i in range(N):
        if i == 0:
            t = P[1] - P[0]
        elif i == N - 1:
            t = P[-1] - P[-2]
        else:
            t = P[i + 1] - P[i - 1]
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


def _sculpted_petal_drop(
    length: float,
    width: float,
    z_foot: float = 1.6,
    z_peak: float = 6.0,
    cup_dip: float = 0.0,
    notch_tip: bool = False,
    n_s: int = 44,
    n_u: int = 24,
) -> mf.Manifold:
    """Sculpted floral/lotus/plum petal pointing along +Y from Y=0 to Y=length."""
    s_c = np.array([0.0, 0.16, 0.38, 0.62, 0.84, 0.96, 1.0])
    if notch_tip:
        wf = np.array([0.24, 0.72, 1.00, 0.96, 0.68, 0.34, 0.14])
    else:
        wf = np.array([0.22, 0.70, 1.00, 0.86, 0.54, 0.22, 0.08])
    hw = 0.5 * width
    L_p = np.column_stack([-hw * wf, s_c * length])
    R_p = np.column_stack([hw * wf, s_c * length])

    def _prof(s: float, u: np.ndarray, w_mm: float) -> np.ndarray:
        env = 0.78 + 0.22 * math.sin(min(s * 1.1, 1.0) * math.pi * 0.88)
        env *= (1.0 - 0.24 * (s ** 1.8))
        d = np.abs(2.0 * u - 1.0)
        arch = np.power(np.maximum(0.0, 1.0 - d * d), 0.62)
        rim = 0.26 * np.exp(-np.power((d - 0.82) / 0.14, 2.0))
        bowl = -cup_dip * np.exp(-np.power(d / 0.45, 2.0)) * math.sin(s * math.pi)
        keel = (0.35 if cup_dip <= 0.0 else 0.10) * np.exp(-np.power(d / 0.25, 1.8))
        h = np.clip(0.55 * arch + keel + rim + bowl, 0.0, 1.15)
        return z_foot + (z_peak - z_foot) * env * h

    return clip_flat_back_mm(
        build_sculpted_ribbon_mm(L_p, R_p, _prof, n_s=n_s, n_u=n_u, z_base=-1.0, min_tip_w_mm=1.0, name="petal")
    )


def _pointed_gothic_arch_poly(half_w: float, h_bot: float, h_spring: float, h_apex: float, n_arc: int = 16) -> np.ndarray:
    """Crisp gothic pointed-arch 2D CCW polygon with clean 1.4 mm keystone apex (zero inward-offset self-intersection)."""
    pts: list[tuple[float, float]] = [
        (-0.84 * half_w, h_bot),
        (0.84 * half_w, h_bot),
        (half_w, h_bot + 0.14 * (h_spring - h_bot)),
        (half_w, h_spring),
    ]
    tip_hw = max(0.8, 0.06 * half_w)
    for i in range(1, n_arc + 1):
        t = i / float(n_arc)
        # Clean pointed gothic curve converging to +tip_hw at apex (no 0-deg cusp fold!)
        x = tip_hw + (half_w - tip_hw) * ((1.0 - t) ** 1.15)
        y = h_spring + (h_apex - h_spring) * math.sin(0.5 * math.pi * t)
        pts.append((x, y))
    for i in range(n_arc, -1, -1):
        t = i / float(n_arc)
        x = -(tip_hw + (half_w - tip_hw) * ((1.0 - t) ** 1.15))
        y = h_spring + (h_apex - h_spring) * math.sin(0.5 * math.pi * t)
        pts.append((x, y))
    pts.append((-half_w, h_bot + 0.14 * (h_spring - h_bot)))
    return _ensure_ccw(np.asarray(pts, dtype=np.float64))


def _wrap_with_clean_bridges(
    m_flat: mf.Manifold,
    r_horiz: float,
    r_vert: float | None,
    bridge_specs: list[tuple[float, float, float, float, float, str]],
    max_edge_mm: float = 2.0,
    base_embed: float = 1.5,
) -> mf.Manifold:
    """Attach sleek zero-breakthrough underside bridges and wrap via MW_99 orthonormal parallel frame."""
    brs = [
        _make_clean_underside_bridge(cx, cy, tw, th, ln, ax, base_embed=base_embed)
        for (cx, cy, tw, th, ln, ax) in bridge_specs
    ]
    combined = union_all([m_flat] + brs)
    return apply_mw99_dome_wrap(combined, r_horiz=r_horiz, r_vert=r_vert, bridges=None, max_edge_mm=max_edge_mm)


# ---------------------------------------------------------------------------
# 1. Canonical Reference Queries (C013–C024)
# ---------------------------------------------------------------------------
REF_QUERIES: list[CharacterRefQuery] = [
    CharacterRefQuery(
        code="C013",
        slug="Black_Swan",
        name="Black Swan (Garden of Recollection)",
        search_terms=["black swan"],
        allow_keywords=["halloween"],  # Uwowo SEO suffix on canonical default costume (confirmed-uwowo-honkai-star-rail-black-swan-cosplay-costume)
        extra_deny=["fanart", "nun", "doujin"],
        wiki_titles=["Black Swan", "Black Swan/Media"],
    ),
    CharacterRefQuery(
        code="C014",
        slug="Sparkle",
        name="Sparkle (Masked Fools)",
        search_terms=["hanabi", "sparkle"],
        extra_deny=[
            "sparxie", "planarcadia", "candy", "little cat", "boss",
            "doujin", "fanart", "fictitious", "showtime", "sp",
        ],
        wiki_titles=["Sparkle", "Sparkle/Media"],
    ),
    CharacterRefQuery(
        code="C015",
        slug="Boothill",
        name="Boothill (Galaxy Ranger)",
        search_terms=["boothill"],
        extra_deny=["doujin", "coat"],
        wiki_titles=["Boothill", "Boothill/Media"],
    ),
    CharacterRefQuery(
        code="C016",
        slug="Blade",
        name="Blade (Stellaron Hunters)",
        search_terms=["blade"],
        extra_deny=[
            "mortenax", "planarcadia", "sp", "goodme", "doujin",
            "antiquity", "little cat", "jing yuan", "jingyuan", "kafka",
        ],
        wiki_titles=["Blade", "Blade/Media"],
    ),
    CharacterRefQuery(
        code="C017",
        slug="Dan_Heng_Imbibitor_Lunae",
        name="Dan Heng · Imbibitor Lunae (Xianzhou Luofu)",
        search_terms=["imbibitor lunae"],
        extra_deny=["little cat", "permansor", "terrae", "dan feng"],
        wiki_titles=["Dan Heng • Imbibitor Lunae", "Dan Heng • Imbibitor Lunae/Media"],
    ),
    CharacterRefQuery(
        code="C018",
        slug="Cipher",
        name="Cipher (Amphoreus)",
        search_terms=["cipher"],
        extra_deny=["doujin", "fanart"],
        wiki_titles=["Cipher", "Cipher/Media"],
    ),
    CharacterRefQuery(
        code="C019",
        slug="Hysilens",
        name="Hysilens (Amphoreus)",
        search_terms=["hysilens"],
        extra_deny=["doujin", "fanart"],
        wiki_titles=["Hysilens", "Hysilens/Media"],
    ),
    CharacterRefQuery(
        code="C020",
        slug="Hyacine",
        name="Hyacine (Amphoreus)",
        search_terms=["hyacine"],
        extra_deny=["doujin", "fanart"],
        wiki_titles=["Hyacine", "Hyacine/Media"],
    ),
    CharacterRefQuery(
        code="C021",
        slug="Cyrene",
        name="Cyrene (Amphoreus)",
        search_terms=["cyrene"],
        extra_deny=["anta", "sport", "gym", "doujin", "fanart"],
        wiki_titles=["Cyrene", "Cyrene/Media"],
    ),
    CharacterRefQuery(
        code="C022",
        slug="Dr_Ratio",
        name="Dr. Ratio (Intelligentsia Guild)",
        search_terms=["dr. ratio", "dr ratio"],
        extra_deny=["itabag", "ita bag", "tie", "doujin", "fanart"],
        wiki_titles=["Dr. Ratio", "Dr. Ratio/Media"],
    ),
    CharacterRefQuery(
        code="C023",
        slug="Ruan_Mei",
        name="Ruan Mei (Genius Society)",
        search_terms=["ruan mei"],
        extra_deny=[
            "plumblossom", "plumfall", "doujin", "fanart",
            "new skin", "letter", "melody",
        ],
        wiki_titles=["Ruan Mei", "Ruan Mei/Media"],
    ),
    CharacterRefQuery(
        code="C024",
        slug="Trailblazer_Stelle_Caelus",
        name="Trailblazer (Stelle & Caelus · Astral Express)",
        search_terms=["trailblazer stelle", "trailblazer caelus"],
        extra_deny=[
            "vim and vigor", "vim", "vigor", "doujin", "world travel",
            "little cat", "planarcadia", "elation", "fanart",
        ],
        wiki_titles=["Trailblazer", "Trailblazer/Media"],
    ),
]


# ===========================================================================
# C013 — BLACK SWAN (Garden of Recollection)
# ===========================================================================
def _c013_h01_veil_crown_tiara() -> mf.Manifold:
    """Curved gothic stained-glass veil-crown tiara wrapped onto adult head dome."""
    half_w = 84.0
    xs = np.linspace(-half_w, half_w, 17)
    ys = 12.0 * np.cos(0.5 * math.pi * xs / half_w)
    hw_b = 6.2 - 1.2 * np.abs(xs / half_w)
    brow_band = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            np.column_stack([xs, ys - hw_b]),
            np.column_stack([xs, ys + hw_b]),
            prof_concave_fluted_band(z_foot=2.0, z_rim_in=5.4, z_rim_out=5.6, z_floor=4.0),
            n_s=100, n_u=26, z_base=-1.0, name="bs_tiara_band",
        )
    )

    parts: list[mf.Manifold] = [brow_band]

    # Central gothic stained-glass rose/quatrefoil cathedral crest
    cy_c = 30.0
    arch_o = _pointed_gothic_arch_poly(22.0, 6.0, 26.0, 56.0, n_arc=16)
    arch_frame = _beveled_frame_from_poly(arch_o, ring_w=4.4, z_thick=5.8, bevel=0.85, name="bs_center_arch")
    parts.append(arch_frame)
    # Recessed cathedral backing pane for stained-glass quatrefoil mullion contrast
    arch_pane = _beveled_polygon_prism(_offset_polygon_inward(arch_o, 2.2), z_thick=3.4, bevel=0.4, name="bs_center_pane")
    parts.append(arch_pane)
    # Iconic 4-petal stained-glass violet quatrefoil centered inside cathedral arch
    for deg in (0.0, 90.0, 180.0, 270.0):
        pet = _sculpted_petal_drop(13.5, 9.0, z_foot=2.6, z_peak=6.2, cup_dip=0.18, n_s=32, n_u=18)
        parts.append(pet.rotate([0.0, 0.0, deg]).translate([0.0, cy_c - 2.0, 0.0]))
    parts.append(make_beveled_diamond_bezel_mm(0.0, cy_c - 2.0, 8.2, 10.6, 5.8, 7.6, 3.2, 4.4, z_base=0.0, z_skirt=2.4, z_ridge=6.8, z_groove=4.4))
    parts.append(make_faceted_diamond_gem_mm(0.0, cy_c - 2.0, 3.1, 4.3, z_base=3.0, z_girdle=5.6, z_apex=8.2))
    # Cathedral spire cross-finial crowning the apex
    parts.append(make_orthogonal_4pt_star_mm(0.0, 56.0, 6.2, 10.5, 6.8, 2.2, 2.2, z_base=0.0, z_skirt=2.0, z_valley=4.8, z_apex=7.2))

    # Flanking gothic ogee stained-glass lancet arches & veil-drop finials (mirrored L/R)
    right_parts: list[mf.Manifold] = []
    # Upper sweeping gothic flying-buttress scroll from central arch out to temples
    buttress = _ribbon_from_centerline(
        [(16.5, 36.0), (32.0, 38.5), (48.0, 30.0), (64.0, 17.0), (79.0, 4.0)],
        [3.4, 3.2, 3.0, 2.6, 2.2],
        prof_baroque_keel(z_foot=1.8, z_peak_fn=5.4, sharpness=0.62),
        n_s=64, n_u=22, name="bs_buttress",
    )
    right_parts.append(buttress)
    # Secondary gothic lancet window on each side (X = 35 mm, welded deeply into brow_band & buttress!)
    side_arch = _pointed_gothic_arch_poly(11.5, 4.0, 18.0, 38.5, n_arc=12).copy()
    side_arch[:, 0] += 35.0
    right_parts.append(_beveled_frame_from_poly(side_arch, ring_w=3.4, z_thick=5.2, bevel=0.7, name="bs_side_arch"))
    right_parts.append(_beveled_polygon_prism(_offset_polygon_inward(side_arch, 1.8), z_thick=3.0, bevel=0.35, name="bs_side_pane"))
    right_parts.append(make_faceted_diamond_gem_mm(35.0, 20.0, 4.4, 7.6, z_base=2.2, z_girdle=4.8, z_apex=6.8))
    # Outer temple lancet drop & fleur finial (X = 58.5 mm)
    right_parts.append(_beveled_bar_2d((58.5, 3.0), (58.5, 22.0), width=4.2, z_thick=4.8, bevel=0.7))
    right_parts.append(make_beveled_diamond_bezel_mm(58.5, 13.5, 6.4, 9.2, 4.4, 6.4, 2.4, 3.6, z_base=0.0, z_skirt=2.0, z_ridge=5.6, z_groove=3.6))
    right_parts.append(make_faceted_diamond_gem_mm(58.5, 13.5, 2.3, 3.5, z_base=2.4, z_girdle=4.6, z_apex=6.6))
    # Hanging gothic brow-veil pearl drops anchored deeply into brow_band
    for bx, by_d, r_d in [(22.0, 2.0, 2.6), (48.0, -1.5, 2.4), (71.0, -4.0, 2.2)]:
        right_parts.append(_beveled_bar_2d((bx, by_d + 9.0), (bx, by_d), width=3.4, z_thick=4.2, bevel=0.6))
        right_parts.append(make_domed_bead_mm(bx, by_d, r_d, r_d * 1.25, z_base=0.0, z_foot=2.0, z_peak=5.6, n_ang=22, n_rad=8))
    # Cathedral crocket pearls seated cleanly on the flying-buttress ridge
    for px, py in [(25.0, 38.0), (43.0, 33.0), (64.0, 17.0)]:
        right_parts.append(make_domed_bead_mm(px, py, 2.8, 2.8, z_base=0.0, z_foot=2.4, z_peak=6.0, n_ang=20, n_rad=7))

    parts.append(mirror_x_union(union_all(right_parts)))
    flat = clip_flat_back_mm(union_all(parts))
    bridges = [
        (0.0, 12.0, 10.4, 2.6, 8.4, "y"),
        (-52.0, 6.7, 10.4, 2.6, 8.4, "y"),
        (52.0, 6.7, 10.4, 2.6, 8.4, "y"),
    ]
    return apply_mw99_dome_wrap(flat, r_horiz=80.5, r_vert=135.0, bridges=bridges, max_edge_mm=2.1)


def _c013_h02_baroque_chest_brooch() -> mf.Manifold:
    """Baroque diamond-bezel stained-glass quatrefoil chest brooch."""
    # Back diamond filigree base shield
    base_d = np.array([
        [0.0, 41.0], [-14.0, 22.0], [-33.0, 4.0], [-20.0, -18.0],
        [0.0, -43.0], [20.0, -18.0], [33.0, 4.0], [14.0, 22.0],
    ], dtype=np.float64)
    plaque = _beveled_polygon_prism(_subdivide_polygon(base_d, 4.0), z_thick=5.2, bevel=1.35, name="bs_brooch_plaque")
    # Recessed gothic enamel bay
    bay = _beveled_poly(_offset_polygon_inward(base_d, 4.2), z_thick=2.4, bevel=0.5, z_base=3.7, bot_bevel=0.0, name="bs_brooch_bay")

    # Sweeping baroque C^2 outer filigree wings + cathedral crown
    w_up = _ribbon_from_centerline(
        [(5.0, 34.0), (19.0, 26.0), (33.5, 11.0), (26.0, -6.0), (11.0, -16.0)],
        [3.4, 3.8, 3.5, 2.8, 2.2],
        prof_baroque_keel(z_foot=2.4, z_peak_fn=7.4, sharpness=0.65),
        n_s=64, n_u=24, name="bs_wing_up",
    )
    w_lo = _ribbon_from_centerline(
        [(6.0, -39.0), (18.0, -25.0), (27.0, -11.0), (17.0, -3.0)],
        [2.4, 3.2, 3.0, 2.4],
        prof_acanthus_blade(z_foot_L=2.2, z_foot_R=2.2, z_peak_fn=7.0),
        n_s=48, n_u=22, name="bs_wing_lo",
    )
    scrolls = mirror_x_union(w_up + w_lo)

    # 4-petal stained-glass violet quatrefoil raised inside recessed enamel bay
    petals = []
    for deg in (0.0, 90.0, 180.0, 270.0):
        pet = _sculpted_petal_drop(20.5, 13.0, z_foot=3.2, z_peak=7.2, cup_dip=0.22, n_s=36, n_u=20)
        petals.append(pet.rotate([0.0, 0.0, deg]).translate([0.0, 0.0, 0.0]))

    # Deep V-groove baroque diamond bezel + towering central faceted amethyst gem
    bezel = make_beveled_diamond_bezel_mm(0.0, 0.0, 13.5, 18.5, 9.8, 13.6, 5.8, 8.2, z_base=0.0, z_skirt=3.6, z_ridge=8.6, z_groove=5.4)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.6, 8.0, z_base=4.2, z_girdle=7.0, z_apex=10.8)
    # Upper spire diamond + lower teardrop pendant finial + flanking pearl studs
    top_star = make_orthogonal_4pt_star_mm(0.0, 35.0, 6.2, 9.6, 7.2, 2.2, 2.2, z_base=0.0, z_skirt=2.4, z_valley=5.6, z_apex=8.2)
    bot_gem = make_faceted_diamond_gem_mm(0.0, -32.0, 4.6, 8.8, z_base=0.0, z_girdle=5.2, z_apex=8.4)
    beads_r = union_all([
        make_domed_bead_mm(px, py, 2.8, 2.8, z_base=2.0, z_foot=4.8, z_peak=7.8, n_ang=22, n_rad=8)
        for (px, py) in [(26.5, 8.5), (17.5, 22.0), (16.5, -19.5)]
    ])

    solid = clip_flat_back_mm((plaque - bay) + scrolls + union_all(petals) + bezel + gem + top_star + bot_gem + mirror_x_union(beads_r))
    solid = add_flat_brooch_rig_mm(
        solid,
        brooch_xy=(0.0, 0.0), brooch_len=26.0, brooch_axis="x",
        magnets_xy=[(0.0, 0.0, 8.2)],
        stitches_xy=[(0.0, 18.0), (0.0, -18.0)],
    )
    return _ground_manifold(solid)


def _c013_h03_curved_tarot_belt_plaque() -> mf.Manifold:
    """Curved gothic tarot-frame waist belt plaque (1-axis torso wrap with webbing bridges)."""
    hw, hh = 46.0, 29.0
    # Ornate pointed-octagonal gothic tarot frame
    outer = _subdivide_polygon(np.array([
        [-hw + 9.0, -hh], [hw - 9.0, -hh], [hw, -hh + 10.0], [hw + 4.0, 0.0],
        [hw, hh - 10.0], [hw - 9.0, hh], [-hw + 9.0, hh], [-hw, hh - 10.0],
        [-hw - 4.0, 0.0], [-hw, -hh + 10.0],
    ], dtype=np.float64), max_edge=3.0)
    plaque = _beveled_poly(outer, z_thick=5.8, bevel=1.5, bot_bevel=0.35, name="bs_tarot_base")
    # Recessed tarot card interior bay
    inner = _offset_polygon_inward(outer, 6.2)
    bay_cut = _beveled_poly(inner, z_thick=2.6, bevel=0.6, z_base=4.0, bot_bevel=0.0, name="bs_tarot_bay")
    # Inner stepped filigree tarot border frame
    f_o = _offset_polygon_inward(outer, 7.6)
    f_i = _offset_polygon_inward(outer, 10.4)
    in_ring = make_beveled_frame_ring(f_o, 0.5 * (f_o + f_i), f_i, z_base=3.2, z_outer_lip=4.4, z_ridge=6.2, z_inner_lip=4.4, name="bs_tarot_inring")

    # Central 8-point divination tarot star + faceted diamond core
    c_star = make_radial_star_mm(0.0, 0.0, 8, 17.0, 11.2, 6.0, z_base=3.2, z_skirt=4.4, z_valley=5.8, z_apex=8.2)
    c_gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.2, 7.2, z_base=4.2, z_girdle=6.8, z_apex=9.4)
    # Flanking gothic crescent-moon arcs framing the tarot star (mirrored L/R)
    ang_m = np.linspace(math.radians(-70.0), math.radians(70.0), 11)
    c_pts = [(22.0 + 11.0 * math.cos(a), 11.0 * math.sin(a)) for a in ang_m]
    c_hw = [2.6 * math.cos(a) + 0.7 for a in ang_m]
    moon_r = _ribbon_from_centerline(c_pts, c_hw, prof_baroque_keel(z_foot=3.6, z_peak_fn=6.8, sharpness=0.65), n_s=44, n_u=18, name="bs_tarot_moon")
    # Corner baroque diamond bosses + perimeter gothic studs
    corners_r = union_all([
        make_faceted_diamond_gem_mm(35.0, sy, 3.8, 5.0, z_base=3.0, z_girdle=5.8, z_apex=7.8) for sy in (-16.0, 16.0)
    ] + [
        make_domed_bead_mm(42.0, 0.0, 3.2, 3.2, z_base=3.0, z_foot=5.2, z_peak=7.6, n_ang=22, n_rad=7),
        make_domed_bead_mm(18.0, 24.0, 2.2, 2.2, z_base=3.0, z_foot=5.2, z_peak=7.0, n_ang=18, n_rad=6),
        make_domed_bead_mm(18.0, -24.0, 2.2, 2.2, z_base=3.0, z_foot=5.2, z_peak=7.0, n_ang=18, n_rad=6),
    ])

    flat = clip_flat_back_mm((plaque - bay_cut) + in_ring + c_star + c_gem + mirror_x_union(moon_r + corners_r))
    bridges = [
        (-28.0, 0.0, 16.0, 3.2, 11.0, "x"),
        (28.0, 0.0, 16.0, 3.2, 11.0, "x"),
    ]
    return _wrap_with_clean_bridges(flat, r_horiz=165.0, r_vert=None, bridge_specs=bridges, max_edge_mm=2.2)


def _c013_p01_tarot_belt_charm() -> mf.Manifold:
    """Miniature pointed-arch gothic tarot belt charm with top jump-ring & rear magnet."""
    arch = _pointed_gothic_arch_poly(12.0, -18.0, 6.0, 20.0, n_arc=12)
    base = _beveled_poly(arch, z_thick=4.2, bevel=1.0, bot_bevel=0.3, name="bs_charm_base")
    bay = _beveled_poly(_offset_polygon_inward(arch, 2.8), z_thick=1.6, bevel=0.35, z_base=3.1, bot_bevel=0.0, name="bs_charm_bay")
    star = make_orthogonal_4pt_star_mm(0.0, -1.0, 6.2, 9.8, 9.8, 2.2, 2.2, z_base=2.4, z_skirt=3.3, z_valley=4.4, z_apex=5.8)
    eye = make_jump_ring_eyelet(0.0, 21.8, outer_r=4.2, hole_r=2.0, z_base=0.0, z_top=3.8, bevel=0.6, n_seg=32)
    beads = mirror_x_union(make_domed_bead_mm(7.2, -12.5, 1.6, 1.6, z_base=2.0, z_foot=3.8, z_peak=5.0, n_ang=16, n_rad=5))
    solid = clip_flat_back((base - bay) + star + eye + beads, z_min=0.0)
    solid = apply_magnet_pocket(solid, 0.0, -3.0, dia=6.2, depth=1.85)
    return _ground_manifold(solid)


def _c013_p02_corset_chain_clasp() -> mf.Manifold:
    """Gothic quatrefoil stained-glass corset chain clasp with twin side chain eyelets."""
    parts = [
        _sculpted_petal_drop(12.5, 8.6, z_foot=1.8, z_peak=4.8, cup_dip=0.14, n_s=28, n_u=16).rotate([0.0, 0.0, d])
        for d in (0.0, 90.0, 180.0, 270.0)
    ]
    core = make_beveled_diamond_bezel_mm(0.0, 0.0, 7.2, 7.2, 5.0, 5.0, 2.8, 2.8, z_base=0.0, z_skirt=2.0, z_ridge=5.4, z_groove=3.6)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 2.7, 2.7, z_base=2.4, z_girdle=4.4, z_apex=6.4)
    eyes = mirror_x_union(make_jump_ring_eyelet(13.6, 0.0, outer_r=3.6, hole_r=1.7, z_base=0.0, z_top=3.4, bevel=0.5, n_seg=28))
    solid = clip_flat_back(union_all(parts + [core, gem, eyes]), z_min=0.0)
    solid = apply_recessed_stitch_tunnel(solid, 0.0, 0.0, bar_width=3.2, bar_thick=1.35, tunnel_w=2.4, tunnel_h=1.45, pocket_len=2.4, axis="x")
    return _ground_manifold(solid)


def _c013_p03_veil_hairpin() -> mf.Manifold:
    """Gothic cathedral stained-glass veil hairpin ornament with flush hair-clip tunnel."""
    arch = _pointed_gothic_arch_poly(13.5, -20.0, 4.0, 24.0, n_arc=14)
    base = _beveled_poly(arch, z_thick=4.8, bevel=1.1, bot_bevel=0.3, name="bs_pin_base")
    bay = _beveled_poly(_offset_polygon_inward(arch, 3.0), z_thick=1.5, bevel=0.35, z_base=3.7, bot_bevel=0.0, name="bs_pin_bay")
    petals = [
        _sculpted_petal_drop(9.0, 6.2, z_foot=3.0, z_peak=5.6, n_s=24, n_u=14).rotate([0.0, 0.0, d]).translate([0.0, -2.0, 0.0])
        for d in (0.0, 90.0, 180.0, 270.0)
    ]
    gem = make_faceted_diamond_gem_mm(0.0, -2.0, 3.2, 4.6, z_base=3.2, z_girdle=5.2, z_apex=7.2)
    crown = make_domed_bead_mm(0.0, 23.0, 2.8, 2.8, z_base=0.0, z_foot=2.6, z_peak=5.6, n_ang=20, n_rad=7)
    solid = clip_flat_back((base - bay) + union_all(petals) + gem + crown, z_min=0.0)
    solid = add_flat_brooch_rig_mm(solid, hair_clip_xy=(0.0, -4.0))
    return _ground_manifold(solid)


def _c013_h04_throat_choker_crest() -> mf.Manifold:
    """Black Swan's iconic gothic stained-glass throat choker plaque with 4-petal rose & spearhead."""
    # Bold arched gothic collar choker shield (64 x 76 mm)
    outer = np.array([
        [0.0, 34.0], [22.0, 28.0], [32.0, 12.0], [26.0, -8.0],
        [14.0, -24.0], [0.0, -40.0], [-14.0, -24.0], [-26.0, -8.0],
        [-32.0, 12.0], [-22.0, 28.0],
    ], dtype=np.float64)
    base = _beveled_poly(_subdivide_polygon(outer, 3.5), z_thick=5.8, bevel=1.4, name="bs_choker_base")
    bay = _beveled_poly(_offset_polygon_inward(outer, 5.2), z_thick=2.0, bevel=0.45, z_base=4.2, bot_bevel=0.0, name="bs_choker_bay")
    # Stained-glass cathedral 4-petal violet rose raised inside collar crest
    petals = [
        _sculpted_petal_drop(18.0, 11.5, z_foot=3.2, z_peak=7.2, cup_dip=0.20, n_s=32, n_u=18).rotate([0.0, 0.0, d]).translate([0.0, 6.0, 0.0])
        for d in (0.0, 90.0, 180.0, 270.0)
    ]
    scroll_r = _ribbon_from_centerline(
        [(14.0, 25.0), (28.0, 14.0), (22.0, -8.0), (8.0, -26.0)],
        [2.8, 3.4, 3.0, 2.2],
        prof_baroque_keel(z_foot=3.4, z_peak_fn=7.6, sharpness=0.66),
        n_s=44, n_u=18, name="bs_choker_scr",
    )
    gem = make_faceted_diamond_gem_mm(0.0, 6.0, 5.4, 7.6, z_base=4.0, z_girdle=7.0, z_apex=10.4)
    spear = make_faceted_diamond_gem_mm(0.0, -24.0, 4.6, 10.5, z_base=3.0, z_girdle=6.2, z_apex=8.8)
    solid = clip_flat_back_mm((base - bay) + union_all(petals) + mirror_x_union(scroll_r) + gem + spear)
    solid = add_flat_brooch_rig_mm(
        solid,
        brooch_xy=(0.0, 4.0), brooch_len=26.0, brooch_axis="x",
        magnets_xy=[(0.0, 4.0, 8.2)],
        stitches_xy=[(0.0, 20.0), (0.0, -16.0)],
    )
    return _ground_manifold(solid)


def _c013_p04_glove_cuff_buckle() -> mf.Manifold:
    """Gothic stained-glass glove cuff diamond buckle with beveled strap slots."""
    base = _beveled_poly(
        np.array([[-24.0, -16.0], [24.0, -16.0], [28.0, 0.0], [24.0, 16.0], [-24.0, 16.0], [-28.0, 0.0]], dtype=np.float64),
        z_thick=5.8, bevel=1.3, name="bs_glove_buck",
    )
    s_r = _beveled_slot_cutter(5.2, 18.0, 0.0, 5.8, flare=0.7, cx=16.5, cy=0.0)
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 10.2, 13.0, 7.2, 9.2, 4.0, 5.2, z_base=2.0, z_skirt=4.0, z_ridge=7.4, z_groove=5.0)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 3.8, 5.0, z_base=3.6, z_girdle=6.0, z_apex=8.4)
    beads = mirror_x_union(make_domed_bead_mm(23.0, 9.0, 2.0, 2.0, z_base=2.0, z_foot=5.0, z_peak=6.6, n_ang=16, n_rad=6) + make_domed_bead_mm(23.0, -9.0, 2.0, 2.0, z_base=2.0, z_foot=5.0, z_peak=6.6, n_ang=16, n_rad=6))
    solid = clip_flat_back((base - mirror_x_union(s_r)) + bez + gem + beads, z_min=0.0)
    return _ground_manifold(solid)


def _c013_p05_thigh_garter_buckle() -> mf.Manifold:
    """Chamfered gothic thigh-garter strap frame buckle with quatrefoil corner studs."""
    base = _chamfered_box(50.0, 32.0, 6.0, bevel=1.3, cx=0.0, cy=0.0, z0=0.0)
    s_l = _beveled_slot_cutter(6.0, 20.0, 0.0, 6.0, flare=0.75, cx=-15.5, cy=0.0)
    s_r = _beveled_slot_cutter(6.0, 20.0, 0.0, 6.0, flare=0.75, cx=15.5, cy=0.0)
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 9.6, 12.0, 12.0, 3.4, 3.4, z_base=2.4, z_skirt=5.0, z_valley=6.4, z_apex=8.2)
    rivs = union_all([
        make_domed_bead_mm(sx * 20.5, sy * 11.0, 2.0, 2.0, z_base=2.0, z_foot=5.2, z_peak=6.8, n_ang=16, n_rad=6)
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)
    ])
    solid = clip_flat_back((base - (s_l + s_r)) + star + rivs, z_min=0.0)
    return _ground_manifold(solid)


def build_c013_spec() -> dict:
    return {
        "code": "C013",
        "slug": "Black_Swan",
        "name": "Black Swan (Garden of Recollection)",
        "palette": ["#C8A458", "#3D2B56"],
        "notes": "Canonical Garden of Recollection cathedral veil-crown, stained-glass quatrefoil chest brooch, throat choker crest & tarot belt kit.",
        "parts": [
            {"id": "H01", "slug": "Veil_Crown_Tiara_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
             "zone": "Head / Veil Crown", "mount": "3x Pre-slotted MW_66 wig-clip bridges + 6x closed eyelets", "plate_group": "main",
             "builder": _c013_h01_veil_crown_tiara},
            {"id": "H02", "slug": "Baroque_Diamond_Chest_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Center Chest / Bodice", "mount": "26mm brooch pin bay + Ø8x2mm magnet pocket + 2x stitch tunnels", "plate_group": "main",
             "builder": _c013_h02_baroque_chest_brooch},
            {"id": "H03", "slug": "Gothic_Tarot_Belt_Plaque_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
             "zone": "Front Waist Belt", "mount": "2x Hidden 16mm rear belt-webbing bridges", "plate_group": "main",
             "builder": _c013_h03_curved_tarot_belt_plaque},
            {"id": "H04", "slug": "Stained_Glass_Throat_Choker_Crest", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Neck / Throat Collar", "mount": "26mm brooch pin bay + Ø8x2mm magnet pocket + 2x stitch tunnels", "plate_group": "accent",
             "builder": _c013_h04_throat_choker_crest},
            {"id": "P01", "slug": "Tarot_Belt_Charm", "qty": 4, "hero": False, "curved": False, "symmetric": True,
             "zone": "Waist Belt Drops", "mount": "Top jump-ring eyelet + flush Ø6x2mm rear magnet pocket", "plate_group": "accent",
             "builder": _c013_p01_tarot_belt_charm},
            {"id": "P02", "slug": "Corset_Chain_Clasp", "qty": 4, "hero": False, "curved": False, "symmetric": True,
             "zone": "Corset Lacing & Hip Chains", "mount": "Twin side chain eyelets + flush Z=0 stitch tunnel", "plate_group": "main",
             "builder": _c013_p02_corset_chain_clasp},
            {"id": "P03", "slug": "Stained_Glass_Veil_Hairpin", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Head Veil Clips (L/R)", "mount": "Flush MW_66 rear hair-clip pass-through tunnel", "plate_group": "accent",
             "builder": _c013_p03_veil_hairpin},
            {"id": "P04", "slug": "Glove_Cuff_Gothic_Buckle", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Long Glove Cuffs (L/R)", "mount": "Twin integrated beveled 18mm cuff-strap slots", "plate_group": "main",
             "builder": _c013_p04_glove_cuff_buckle},
            {"id": "P05", "slug": "Thigh_Garter_Gothic_Buckle", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Thigh Garters (L/R)", "mount": "Twin integrated beveled 20mm garter-strap slots", "plate_group": "accent",
             "builder": _c013_p05_thigh_garter_buckle},
        ],
    }


# ===========================================================================
# C014 — SPARKLE (Masked Fools)
# ===========================================================================
def _c014_kitsune_mask(with_rig: bool) -> mf.Manifold:
    """Mannequin-fitted Kitsune half-mask (exact +2 genus lock between Rigged & Clean!)."""
    # Left half-contour (X <= 0) from crown center -> pointed fox ear -> whiskered cheek -> tapered fox muzzle
    outer_L = np.array([
        [0.0, 44.0],
        [-17.0, 46.0],
        [-30.0, 62.0],
        [-46.0, 88.0],   # crisp tall kitsune fox ear apex!
        [-58.0, 64.0],
        [-64.0, 38.0],
        [-76.0, 14.0],   # upper cheek temple
        [-80.0, -8.0],   # flared cheek whisker tuft
        [-70.0, -24.0],
        [-52.0, -36.0],
        [-24.0, -48.0],
        [0.0, -56.0],    # tapered fox muzzle chin
    ], dtype=np.float64)

    # Sleek upturned almond kitsune eye slit centered at X = +32 mm (IPD = 64 mm!)
    eye_R = np.array([
        [17.5, 4.0],
        [27.0, 10.5],
        [41.5, 13.5],
        [47.5, 9.0],
        [39.5, 1.0],
        [26.5, -1.0],
    ], dtype=np.float64)

    # Custom sculpted kitsune relief features (deep lacquer paint grooves!)
    t = 5.0
    reliefs: list[mf.Manifold] = []
    # 1. Raised inner-ear triangular framing ridges (3 crisp beveled bars -> zero acute-apex offset pinch!)
    ear_ridge_r = union_all([
        _beveled_bar_2d((32.0, 49.0), (45.0, 75.0), width=3.2, z_thick=t + 1.8, bevel=0.7, z_base=0.5),
        _beveled_bar_2d((52.0, 50.5), (45.0, 75.0), width=3.2, z_thick=t + 1.8, bevel=0.7, z_base=0.5),
        _beveled_bar_2d((32.0, 49.0), (52.0, 50.5), width=3.2, z_thick=t + 1.6, bevel=0.7, z_base=0.5),
    ])
    # 2. Upturned kitsune eyeliner & kumadori flame-brow scroll above eyes
    brow_r = _ribbon_from_centerline(
        [(13.0, 12.5), (27.0, 19.5), (45.0, 23.0), (61.0, 16.5), (69.0, 7.5)],
        [1.8, 2.8, 3.0, 2.4, 1.4],
        prof_baroque_keel(z_foot=t - 0.6, z_peak_fn=t + 2.1, sharpness=0.68),
        n_s=48, n_u=18, z_base=0.4, name="sp_brow_scroll",
    )
    # 3. Cheek whisker lacquer paint-groove ridges (2 sweeping strokes per cheek!)
    wh1_r = _ribbon_from_centerline(
        [(32.0, -14.0), (49.0, -10.5), (66.0, -14.0)],
        [1.5, 2.0, 1.2],
        prof_baroque_keel(z_foot=t - 0.6, z_peak_fn=t + 1.5, sharpness=0.65),
        n_s=32, n_u=14, z_base=0.4, name="sp_whisker1",
    )
    wh2_r = _ribbon_from_centerline(
        [(28.0, -25.0), (45.0, -23.0), (59.0, -26.0)],
        [1.4, 1.8, 1.1],
        prof_baroque_keel(z_foot=t - 0.6, z_peak_fn=t + 1.4, sharpness=0.65),
        n_s=32, n_u=14, z_base=0.4, name="sp_whisker2",
    )
    reliefs.append(mirror_x_union(ear_ridge_r + brow_r + wh1_r + wh2_r))

    # 4. Sculpted central fox nose bridge keel + forehead crimson sakura-flame crest + fox nose diamond!
    nose_keel = _ribbon_from_centerline(
        [(0.0, 18.0), (0.0, -2.0), (0.0, -22.0), (0.0, -40.0)],
        [4.8, 6.2, 5.2, 2.8],
        prof_baroque_keel(z_foot=t - 0.5, z_peak_fn=t + 3.2, sharpness=0.60),
        n_s=40, n_u=20, z_base=0.4, name="sp_nose_keel",
    )
    forehead_crest = make_orthogonal_4pt_star_mm(0.0, 30.0, 9.5, 11.5, 9.5, 3.0, 3.0, z_base=0.5, z_skirt=t - 0.3, z_valley=t + 0.7, z_apex=t + 2.4)
    nose_tip = make_faceted_diamond_gem_mm(0.0, -41.5, 5.5, 4.4, z_base=0.5, z_girdle=t + 1.4, z_apex=t + 3.0)
    reliefs.extend([nose_keel, forehead_crest, nose_tip])

    # Clean build123d chamfered Kitsune mask shell with 2 open eye cutouts (0.00 mm² SI, exact +2 bridge genus!)
    import build123d as _bd
    from cosplay_techwear_and_tactical_primitives import _bd_to_manifold as _bd2mf
    right_pts = [(-float(x), float(y)) for (x, y) in reversed(outer_L[1:-1])]
    mask_poly = _ensure_ccw(np.vstack([outer_L, np.array(right_pts, dtype=np.float64)]))
    eye_L = np.column_stack([-eye_R[:, 0], eye_R[:, 1]])
    with _bd.BuildPart() as _bp_sp:
        with _bd.BuildSketch(_bd.Plane.XY):
            _bd.Polygon(*[(float(p[0]), float(p[1])) for p in mask_poly], align=None)
        _bd.extrude(amount=t)
        _te_sp = _bp_sp.edges().filter_by(lambda e: abs(e.center().Z - t) < 1e-3)
        _bd.chamfer(_te_sp, length=1.05)
    shell_m = _bd2mf(_bp_sp.part, tol=0.04, ang_tol=0.15, name="sparkle_shell")
    eye_cut_r = mf.CrossSection([_ensure_ccw(eye_R).tolist()]).extrude(t + 6.0).translate([0.0, 0.0, -3.0])
    eye_cut_l = mf.CrossSection([_ensure_ccw(eye_L).tolist()]).extrude(t + 6.0).translate([0.0, 0.0, -3.0])
    flat = clip_flat_back_mm((shell_m + union_all(reliefs)) - eye_cut_r - eye_cut_l)
    if with_rig:
        brs = [
            _make_clean_underside_bridge(-62.0, -6.0, tun_w=10.4, tun_h=2.8, length=9.6, axis="y", base_embed=1.4),
            _make_clean_underside_bridge(62.0, -6.0, tun_w=10.4, tun_h=2.8, length=9.6, axis="y", base_embed=1.4),
        ]
        flat = union_all([flat] + brs)
    return apply_mw99_dome_wrap(flat, r_horiz=78.5, r_vert=128.0, bridges=None, max_edge_mm=2.0)


def _c014_h02_hanafuda_hairpin_crest() -> mf.Manifold:
    """Sparkle's ornate Hanafuda bow-fan & sakura hairpin crest plaque."""
    parts: list[mf.Manifold] = []
    # Billowing pleated Edo ribbon wings (mirrored L/R)
    wing_up = _ribbon_from_centerline(
        [(6.0, 8.0), (19.0, 21.0), (35.0, 22.0), (39.0, 6.0), (22.0, -2.0)],
        [5.5, 7.6, 8.2, 6.2, 4.5],
        prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.8, z_rim_out=6.0, z_floor=4.3),
        n_s=64, n_u=24, name="sp_bow_up",
    )
    wing_tail = _ribbon_from_centerline(
        [(9.0, -6.0), (22.0, -19.0), (31.0, -34.0)],
        [5.0, 6.4, 4.2],
        prof_acanthus_blade(z_foot_L=1.8, z_foot_R=1.8, z_peak_fn=5.4),
        n_s=44, n_u=20, name="sp_bow_tail",
    )
    tail_eye = make_jump_ring_eyelet(30.5, -35.5, outer_r=3.8, hole_r=1.8, z_base=0.0, z_top=3.6, bevel=0.55, n_seg=28)
    parts.append(mirror_x_union(wing_up + wing_tail + tail_eye))

    # Central framed Hanafuda card plaque (28 x 44 mm) with recessed red-sun & 5-petal blossom!
    card = _chamfered_box(28.0, 44.0, 6.4, bevel=1.2, cx=0.0, cy=3.0, z0=0.0)
    card_bay = _chamfered_box(21.6, 37.6, 2.2, bevel=0.45, cx=0.0, cy=3.0, z0=4.8)
    parts.append(card - card_bay)
    # Raised rising-sun disc + 5 sculpted camellia/hanafuda petals inside card bay
    sun = make_domed_bead_mm(0.0, 12.5, 6.2, 6.2, z_base=4.0, z_foot=5.4, z_peak=7.0, n_ang=28, n_rad=8)
    blos = [
        _sculpted_petal_drop(9.2, 5.8, z_foot=4.2, z_peak=7.2, notch_tip=True, n_s=24, n_u=14)
        .rotate([0.0, 0.0, k * 72.0])
        .translate([0.0, -3.5, 0.0])
        for k in range(5)
    ]
    ctr_gem = make_domed_bead_mm(0.0, -3.5, 2.8, 2.8, z_base=4.5, z_foot=6.8, z_peak=8.4, n_ang=22, n_rad=7)
    parts.extend([sun, ctr_gem] + blos)

    solid = clip_flat_back_mm(union_all(parts))
    solid = add_flat_brooch_rig_mm(solid, magnets_xy=[(0.0, 12.0, 8.2)], hair_clip_xy=(0.0, -3.0))
    return _ground_manifold(solid)


def _c014_h03_obi_knot_medallion() -> mf.Manifold:
    """Ornate braided Mizuhiki/Agemaki obi knot centerpiece with 8-petal corolla & drop eyelets."""
    # Central braided trefoil-loop ribbon arches (mirrored L/R)
    loop_out = _ribbon_from_centerline(
        [(0.0, 12.0), (14.0, 23.0), (34.0, 22.0), (44.0, 6.0), (36.0, -14.0), (18.0, -16.0), (0.0, -6.0)],
        [4.8, 5.4, 5.8, 5.6, 5.2, 4.8, 4.6],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=6.4, z_rim_out=6.6, z_floor=4.8),
        n_s=72, n_u=24, name="sp_obi_loop",
    )
    tail_r = _ribbon_from_centerline(
        [(16.0, -12.0), (26.0, -25.0), (34.0, -33.0)],
        [4.2, 4.6, 3.2],
        prof_baroque_keel(z_foot=1.8, z_peak_fn=5.8, sharpness=0.6),
        n_s=36, n_u=18, name="sp_obi_tail",
    )
    eye_r = make_jump_ring_eyelet(35.0, -34.0, outer_r=4.2, hole_r=2.0, z_base=0.0, z_top=3.8, bevel=0.6, n_seg=32)
    base_pad = _beveled_poly(_regular_poly(32, 24.0, 20.0), z_thick=5.4, bevel=1.4, name="sp_obi_pad")

    # 8-petal gold floral corolla + crimson diamond bezel core
    petals = [
        _sculpted_petal_drop(19.0, 9.6, z_foot=2.8, z_peak=7.2, cup_dip=0.16, n_s=28, n_u=16).rotate([0.0, 0.0, k * 45.0])
        for k in range(8)
    ]
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 11.2, 13.0, 7.8, 9.2, 4.4, 5.2, z_base=0.0, z_skirt=3.4, z_ridge=8.4, z_groove=5.8)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.3, 5.1, z_base=4.2, z_girdle=7.0, z_apex=10.2)
    eye_c = make_jump_ring_eyelet(0.0, -22.5, outer_r=4.2, hole_r=2.0, z_base=0.0, z_top=4.0, bevel=0.6, n_seg=32)

    solid = clip_flat_back_mm(mirror_x_union(loop_out + tail_r + eye_r) + base_pad + union_all(petals) + bez + gem + eye_c)
    solid = add_flat_brooch_rig_mm(
        solid,
        brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="x",
        magnets_xy=[(-14.0, 0.0, 8.2), (14.0, 0.0, 8.2)],
        stitches_xy=[(0.0, 12.0), (0.0, -12.0)],
    )
    return _ground_manifold(solid)


def _c014_p01_bell_tassel_drop() -> mf.Manifold:
    """Japanese Suzu shrine-bell relief pendant drop with acoustic cross-slit & rear magnet."""
    bell = make_domed_bead_mm(0.0, 0.0, 11.8, 12.5, z_base=0.0, z_foot=2.6, z_peak=7.2, n_ang=36, n_rad=12)
    rib = _chamfered_box(25.2, 3.6, 6.2, bevel=0.75, cx=0.0, cy=0.5, z0=0.0)
    # Recessed lower acoustic slit & mouth cut
    slit_v = _chamfered_box(2.4, 9.5, 2.2, bevel=0.35, cx=0.0, cy=-6.5, z0=5.2)
    slit_h = _chamfered_box(13.0, 2.2, 2.2, bevel=0.35, cx=0.0, cy=-8.5, z0=4.8)
    eye_t = make_jump_ring_eyelet(0.0, 14.5, outer_r=4.2, hole_r=2.0, z_base=0.0, z_top=4.0, bevel=0.6, n_seg=32)
    eye_b = make_jump_ring_eyelet(0.0, -14.2, outer_r=3.4, hole_r=1.5, z_base=0.0, z_top=3.4, bevel=0.5, n_seg=28)
    solid = clip_flat_back(((bell + rib) - (slit_v + slit_h)) + eye_t + eye_b, z_min=0.0)
    solid = apply_magnet_pocket(solid, 0.0, 1.0, dia=6.2, depth=1.9)
    return _ground_manifold(solid)


def _c014_p02_hair_ribbon_clip() -> mf.Manifold:
    """Twin-wing kanzashi butterfly-bow hair clip with flush rear hair-clip tunnel."""
    wing_r = _ribbon_from_centerline(
        [(2.0, 0.0), (11.0, 9.5), (21.5, 7.0), (20.5, -5.5), (10.0, -8.5), (2.0, 0.0)],
        [3.6, 5.0, 4.6, 4.4, 4.2, 3.6],
        prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.2, z_rim_out=5.4, z_floor=3.9),
        n_s=48, n_u=20, name="sp_clip_wing",
    )
    pad = _chamfered_box(20.0, 14.0, 4.8, bevel=1.0, cx=0.0, cy=0.0, z0=0.0)
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 6.2, 7.6, 4.2, 5.4, 2.2, 2.8, z_base=0.0, z_skirt=2.4, z_ridge=6.2, z_groove=4.2)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 2.2, 2.8, z_base=3.0, z_girdle=5.0, z_apex=7.0)
    solid = clip_flat_back(mirror_x_union(wing_r) + pad + bez + gem, z_min=0.0)
    solid = add_flat_brooch_rig_mm(solid, hair_clip_xy=(0.0, 0.0))
    return _ground_manifold(solid)


def _c014_p03_sandal_stud() -> mf.Manifold:
    """4-petal Hanafuda gold-frame diamond sandal & collar stud."""
    petals = [
        _sculpted_petal_drop(10.8, 7.2, z_foot=1.8, z_peak=4.8, notch_tip=True, n_s=24, n_u=14).rotate([0.0, 0.0, d])
        for d in (45.0, 135.0, 225.0, 315.0)
    ]
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.4, 4.4, z_base=0.0, z_girdle=4.4, z_apex=6.4)
    solid = clip_flat_back(union_all(petals + [gem]), z_min=0.0)
    solid = apply_recessed_stitch_tunnel(solid, 0.0, 0.0, bar_width=3.0, bar_thick=1.3, tunnel_w=2.3, tunnel_h=1.4, pocket_len=2.2, axis="x")
    return _ground_manifold(solid)


def _c014_p04_kimono_sleeve_clip() -> mf.Manifold:
    """Sparkle fox-fire fan kimono sleeve-tie clasp with rear magnet & stitch tunnel."""
    rays = [
        _sculpted_petal_drop(20.0 - 1.5 * abs(k), 7.4, z_foot=1.8, z_peak=5.6, notch_tip=True, n_s=24, n_u=14).rotate([0.0, 0.0, k * 24.0]).translate([0.0, -6.0, 0.0])
        for k in range(-2, 3)
    ]
    pad = _beveled_poly(_regular_poly(24, 18.0, 12.0, cy=-3.0), z_thick=4.8, bevel=1.0, name="sp_slv_pad")
    gem = make_faceted_diamond_gem_mm(0.0, -2.0, 5.2, 6.4, z_base=2.2, z_girdle=5.2, z_apex=7.6)
    solid = clip_flat_back(union_all(rays) + pad + gem, z_min=0.0)
    solid = apply_magnet_pocket(solid, 0.0, -3.0, dia=8.2, depth=1.95)
    return _ground_manifold(solid)


def build_c014_spec() -> dict:
    return {
        "code": "C014",
        "slug": "Sparkle",
        "name": "Sparkle (Masked Fools)",
        "palette": ["#D9383A", "#F2EFEA"],
        "notes": "Canonical Masked Fools kit featuring mannequin-fitted Kitsune half-mask (exact +2 genus Rigged & Clean pair), Hanafuda hairpin, and obi knot centerpiece.",
        "parts": [
            {"id": "H01a", "slug": "Kitsune_Side_Mask_Rigged", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
             "expected_n_bridges": 2, "zone": "Head / Side-Head Mask (Rigged)", "mount": "2x Pre-slotted underside elastic temple bridges (+2 genus lock)", "plate_group": "accent",
             "builder": lambda: _c014_kitsune_mask(with_rig=True)},
            {"id": "H01b", "slug": "Kitsune_Side_Mask_Clean", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
             "optional_clean": True, "zone": "Head / Side-Head Mask (Clean Unrigged)", "mount": "Clean smooth concave shell (optional display / custom padding)", "plate_group": "accent",
             "builder": lambda: _c014_kitsune_mask(with_rig=False)},
            {"id": "H02", "slug": "Hanafuda_Hairpin_Crest", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Twin-Tail Hairpiece", "mount": "Flush MW_66 hair-clip tunnel + Ø8x2mm magnet pocket", "plate_group": "main",
             "builder": _c014_h02_hanafuda_hairpin_crest},
            {"id": "H03", "slug": "Ornate_Obi_Knot_Medallion", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Rear Obi Bow Center", "mount": "28mm brooch bay + 2x Ø8x2mm magnets + 2x stitch tunnels", "plate_group": "main",
             "builder": _c014_h03_obi_knot_medallion},
            {"id": "P01", "slug": "Suzu_Bell_Tassel_Drop", "qty": 4, "hero": False, "curved": False, "symmetric": True,
             "zone": "Obi & Hair Tassel Ends", "mount": "Top & bottom eyelets + flush Ø6x2mm rear magnet pocket", "plate_group": "main",
             "builder": _c014_p01_bell_tassel_drop},
            {"id": "P02", "slug": "Hair_Ribbon_Clip", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Side Hair Ribbons (L/R)", "mount": "Flush MW_66 rear hair-clip pass-through tunnel", "plate_group": "main",
             "builder": _c014_p02_hair_ribbon_clip},
            {"id": "P03", "slug": "Hanafuda_Sandal_Stud", "qty": 6, "hero": False, "curved": False, "symmetric": True,
             "zone": "Sandals & Collar Trim", "mount": "Flush Z=0 sew-in stitch tunnel", "plate_group": "accent",
             "builder": _c014_p03_sandal_stud},
            {"id": "P04", "slug": "Kimono_Sleeve_Fan_Clasp", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Detachable Furisode Sleeves (L/R)", "mount": "Flush Ø8x2mm rear magnet pocket", "plate_group": "main",
             "builder": _c014_p04_kimono_sleeve_clip},
        ],
    }


# ===========================================================================
# C015 — BOOTHILL (Galaxy Ranger)
# ===========================================================================
def _c015_h01_sheriff_star_badge() -> mf.Manifold:
    """Faceted 6-point Galaxy Ranger sheriff-star chest badge with revolver-wheel bezel."""
    # Stepped octagonal/revolver-cylinder base halo ring
    ang = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
    ro = np.column_stack([31.5 * np.cos(ang), 31.5 * np.sin(ang)])
    ri = np.column_stack([22.5 * np.cos(ang), 22.5 * np.sin(ang)])
    ring = make_beveled_frame_ring(ro, 0.5 * (ro + ri), ri, z_base=0.0, z_outer_lip=2.4, z_ridge=6.2, z_inner_lip=3.0, name="bh_star_ring")
    # Solid inner mechanical disc
    disc = _beveled_poly(_regular_poly(36, 25.0), z_thick=5.2, bevel=1.1, name="bh_star_disc")
    bay = mf.Manifold.cylinder(2.2, 16.5, 17.5, circular_segments=36).translate([0.0, 0.0, 3.8])

    # Commanding razor-sharp 6-point faceted sheriff star!
    star = make_radial_star_mm(0.0, 0.0, 6, 38.0, 38.0, 17.5, z_base=0.0, z_skirt=2.4, z_valley=5.6, z_apex=9.2, phase_deg=90.0, name="bh_6pt_star")
    # 6 domed sheriff-badge ball tips + 6 revolver-cylinder rivets between arms!
    tips = []
    for k in range(6):
        a = math.radians(90.0 + k * 60.0)
        tips.append(make_domed_bead_mm(37.5 * math.cos(a), 37.5 * math.sin(a), 3.6, 3.6, z_base=0.0, z_foot=2.4, z_peak=6.6, n_ang=24, n_rad=8))
        am = math.radians(120.0 + k * 60.0)
        tips.append(_hex_bolt_boss(27.0 * math.cos(am), 27.0 * math.sin(am), 2.3, 3.0, 6.8))

    # Central Galaxy Ranger stepped hexagonal bezel & faceted diamond
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 11.0, 14.5, 7.6, 10.2, 4.2, 5.8, z_base=3.0, z_skirt=4.8, z_ridge=9.6, z_groove=6.8)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.0, 5.6, z_base=5.0, z_girdle=7.8, z_apex=11.0)

    solid = clip_flat_back_mm((disc - bay) + ring + star + union_all(tips) + bez + gem)
    solid = add_flat_brooch_rig_mm(
        solid,
        brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="x",
        magnets_xy=[(0.0, 0.0, 8.2)],
        stitches_xy=[(0.0, 16.0), (0.0, -16.0)],
    )
    return _ground_manifold(solid)


def _c015_h02_cyber_collar_gorget() -> mf.Manifold:
    """Curved cybernetic jaw-collar gorget rim wrapped onto neck/collarbone curvature."""
    half_w = 84.0
    xs = np.linspace(-half_w, half_w, 17)
    ys = -14.0 * np.cos(0.5 * math.pi * xs / half_w)  # dips down at throat center (-Y), sweeps up toward jaw/ears (+Y)!
    hw_main = 12.5 - 3.0 * np.abs(xs / half_w)
    band = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            np.column_stack([xs, ys - hw_main]),
            np.column_stack([xs, ys + hw_main]),
            prof_concave_fluted_band(z_foot=2.4, z_rim_in=6.8, z_rim_out=7.0, z_floor=5.0),
            n_s=96, n_u=26, z_base=-1.0, name="bh_collar_band",
        )
    )
    # Central mechanical throat piston housing + chevron grille
    throat = _beveled_poly(
        np.array([[-16.0, -24.0], [16.0, -24.0], [21.0, -10.0], [13.0, 2.0], [-13.0, 2.0], [-21.0, -10.0]], dtype=np.float64),
        z_thick=8.4, bevel=1.8, name="bh_throat_hub",
    )
    vent_cuts = union_all([
        _chamfered_box(16.0 - 2.0 * i, 2.2, 2.6, bevel=0.35, cx=0.0, cy=-18.0 + 4.8 * i, z0=6.6)
        for i in range(3)
    ])
    # Sweeping cheek armor ribs, mechanical vent fins, and socket hex bolts (mirrored L/R)
    cheek_r = _ribbon_from_centerline(
        [(18.0, -14.0), (42.0, -8.5), (66.0, -1.0), (80.0, 6.0)],
        [4.2, 4.6, 3.8, 2.6],
        prof_baroque_keel(z_foot=3.2, z_peak_fn=8.2, sharpness=0.72),
        n_s=52, n_u=20, name="bh_cheek_rib",
    )
    lugs_r = []
    for lx in (28.0, 44.0, 60.0, 74.0):
        ly = -14.0 * math.cos(0.5 * math.pi * lx / half_w)
        lugs_r.append(_chamfered_box(7.5, 19.0 - 0.05 * lx, 7.2, bevel=1.1, cx=lx, cy=ly, z0=0.0))
        lugs_r.append(_hex_bolt_boss(lx, ly + 5.0, 2.3, 4.0, 8.2))
        lugs_r.append(_hex_bolt_boss(lx, ly - 5.0, 2.3, 4.0, 8.2))

    # Central throat sheriff star emblem
    c_star = make_radial_star_mm(0.0, -12.0, 6, 8.5, 8.5, 4.0, z_base=4.0, z_skirt=6.4, z_valley=7.8, z_apex=9.8)
    flat = clip_flat_back_mm(band + (throat - vent_cuts) + c_star + mirror_x_union(cheek_r + union_all(lugs_r)))

    bridges = [
        (0.0, -14.0, 12.0, 2.8, 9.6, "y"),
        (-52.0, -7.5, 12.0, 2.8, 9.6, "y"),
        (52.0, -7.5, 12.0, 2.8, 9.6, "y"),
    ]
    return _wrap_with_clean_bridges(flat, r_horiz=76.0, r_vert=None, bridge_specs=bridges, max_edge_mm=2.2)


def _c015_h03_western_bullet_buckle() -> mf.Manifold:
    """Ornate curved western bullet-buckle belt plate with 6-point star & twin cartridges."""
    hw, hh = 54.0, 34.0
    outer = _subdivide_polygon(np.array([
        [-hw + 12.0, -hh], [hw - 12.0, -hh], [hw, -hh + 11.0], [hw, hh - 11.0],
        [hw - 12.0, hh], [-hw + 12.0, hh], [-hw, hh - 11.0], [-hw, -hh + 11.0],
    ], dtype=np.float64), max_edge=3.0)
    plate = _beveled_poly(outer, z_thick=6.8, bevel=1.6, bot_bevel=0.4, name="bh_buck_plate")
    bay = _beveled_poly(_offset_polygon_inward(outer, 7.2), z_thick=2.6, bevel=0.6, z_base=4.8, bot_bevel=0.0, name="bh_buck_bay")

    # Rope-twist pearl border around outer perimeter!
    beads = []
    for k in range(28):
        t = k / 28.0
        a = 2.0 * math.pi * t
        # Approximate rounded-rectangle perimeter
        ca, sa = math.cos(a), math.sin(a)
        px = (hw - 4.2) * np.sign(ca) * (abs(ca) ** 0.55)
        py = (hh - 4.2) * np.sign(sa) * (abs(sa) ** 0.55)
        beads.append(make_domed_bead_mm(float(px), float(py), 2.1, 2.1, z_base=3.0, z_foot=6.2, z_peak=7.9, n_ang=16, n_rad=5))

    # Central proud 6-point marshal star
    star = make_radial_star_mm(0.0, 0.0, 6, 22.5, 22.5, 10.5, z_base=3.6, z_skirt=5.4, z_valley=7.6, z_apex=10.6, phase_deg=90.0)
    # Twin flanking sculpted revolver cartridges (bullet relief cylinders with ogive tips & extractor rims!)
    bullet_prof = np.array([
        [0.0, -18.0], [5.8, -18.0], [5.8, -15.8], [4.6, -15.0], [5.2, -13.5],
        [5.2, 4.5], [4.6, 5.2], [4.6, 10.5], [3.2, 14.8], [1.4, 17.6], [0.0, 18.4],
    ], dtype=np.float64)
    bullet_full = mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(bullet_prof)]), circular_segments=32)
    # Half-round bullet relief resting on bay floor (rotated along Y, clipped at Z >= 3.5)
    bullet_r = bullet_full.rotate([-90.0, 0.0, 0.0]).translate([30.5, 0.0, 4.8])
    # Corner western scroll filigree + corner hex bolts
    scroll_r = _ribbon_from_centerline(
        [(16.0, 21.0), (28.0, 23.5), (41.0, 17.5)],
        [2.4, 2.8, 2.0],
        prof_baroque_keel(z_foot=4.2, z_peak_fn=7.8, sharpness=0.65),
        n_s=32, n_u=16, name="bh_buck_scr",
    )
    bolts_r = _hex_bolt_boss(42.5, 20.5, 2.6, 3.0, 8.0) + _hex_bolt_boss(42.5, -20.5, 2.6, 3.0, 8.0)

    flat = clip_flat_back_mm((plate - bay) + union_all(beads) + star + mirror_x_union(bullet_r + scroll_r + scroll_r.mirror([0.0, 1.0, 0.0]) + bolts_r))
    bridges = [
        (-33.0, 0.0, 26.0, 3.6, 11.5, "x"),
        (33.0, 0.0, 26.0, 3.6, 11.5, "x"),
    ]
    return _wrap_with_clean_bridges(flat, r_horiz=170.0, r_vert=None, bridge_specs=bridges, max_edge_mm=2.2)


def _c015_p01_boot_spur() -> mf.Manifold:
    """Monolithic western cyborg boot spur with U-yoke, bevel strap slots & 8-pt rowel."""
    # U-shaped heel yoke hugging heel (center of heel at Y = +20, shank extending toward -Y!)
    ang = np.linspace(math.radians(-18.0), math.radians(198.0), 21)
    yoke_pts = [(33.0 * math.cos(a), 14.0 - 30.0 * math.sin(a)) for a in ang]
    yoke = _ribbon_from_centerline(
        yoke_pts, 6.2,
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=6.8, z_rim_out=6.8, z_floor=5.4),
        n_s=72, n_u=22, name="bh_spur_yoke",
    )
    # Strap-slot end bosses at both tips of U-yoke (X ~ ±33, Y ~ +23)
    tip_r = _chamfered_box(13.0, 18.0, 6.8, bevel=1.1, cx=31.5, cy=24.0, z0=0.0)
    tip_slot_r = _beveled_slot_cutter(4.4, 12.0, 0.0, 6.8, flare=0.7, cx=31.5, cy=24.0)
    # Rear heel shank & 8-point beveled rowel star wheel
    shank = _chamfered_box(10.0, 24.0, 6.6, bevel=1.3, cx=0.0, cy=-24.0, z0=0.0)
    rowel = make_radial_star_mm(0.0, -37.0, 8, 13.5, 11.5, 6.2, z_base=0.0, z_skirt=2.4, z_valley=5.0, z_apex=7.4, phase_deg=0.0)
    axle = _hex_bolt_boss(0.0, -37.0, 3.0, 4.0, 8.2)
    bolts = mirror_x_union(_hex_bolt_boss(25.0, -4.0, 2.2, 4.0, 7.8))
    solid = clip_flat_back(yoke + mirror_x_union(tip_r - tip_slot_r) + shank + rowel + axle + bolts, z_min=0.0)
    return _ground_manifold(solid)


def _c015_p02_jacket_star_stud() -> mf.Manifold:
    """5-point western revolver-cylinder jacket star stud with flush Z=0 stitch tunnel."""
    disc = _beveled_poly(_regular_poly(20, 12.8), z_thick=4.2, bevel=0.9, name="bh_stud_disc")
    star = make_radial_star_mm(0.0, 0.0, 5, 11.8, 11.8, 5.2, z_base=1.8, z_skirt=3.8, z_valley=5.0, z_apex=6.8, phase_deg=90.0)
    solid = clip_flat_back(disc + star, z_min=0.0)
    solid = apply_recessed_stitch_tunnel(solid, 0.0, 0.0, bar_width=3.2, bar_thick=1.35, tunnel_w=2.4, tunnel_h=1.45, pocket_len=2.4, axis="x")
    return _ground_manifold(solid)


def _c015_p03_holster_strap_keeper() -> mf.Manifold:
    """Chamfered tactical-western holster strap keeper with twin beveled strap slots."""
    base = _chamfered_box(46.0, 24.0, 7.2, bevel=1.2, cx=0.0, cy=0.0, z0=0.0)
    s1 = _beveled_slot_cutter(27.0, 5.0, 0.0, 7.2, flare=0.75, cx=0.0, cy=6.4)
    s2 = _beveled_slot_cutter(27.0, 5.0, 0.0, 7.2, flare=0.75, cx=0.0, cy=-6.4)
    groove = _chamfered_box(22.0, 2.6, 1.8, bevel=0.35, cx=0.0, cy=0.0, z0=6.1)
    bolts = mirror_x_union(_hex_bolt_boss(18.0, 0.0, 2.3, 4.0, 7.8))
    solid = clip_flat_back((base - (s1 + s2 + groove)) + bolts, z_min=0.0)
    return _ground_manifold(solid)


def _c015_h04_hatband_crest_medallion() -> mf.Manifold:
    """Curved Galaxy Ranger cowboy-hatband winged revolver-star crest medallion."""
    wing_r = _ribbon_from_centerline(
        [(12.0, 2.0), (26.0, 12.0), (42.0, 15.0), (46.0, 2.0), (32.0, -8.0), (14.0, -6.0)],
        [4.2, 5.0, 4.4, 3.6, 3.6, 4.0],
        prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=7.2),
        n_s=52, n_u=20, name="bh_hat_w",
    )
    shield = _beveled_poly(_regular_poly(8, 22.0, 24.0, phase_deg=22.5), z_thick=6.0, bevel=1.4, name="bh_hat_sh")
    star = make_radial_star_mm(0.0, 0.0, 6, 17.5, 17.5, 8.2, z_base=2.6, z_skirt=4.8, z_valley=6.8, z_apex=9.8, phase_deg=90.0)
    bolts = mirror_x_union(_hex_bolt_boss(26.0, 9.0, 2.5, 2.0, 7.6))
    flat = clip_flat_back_mm(mirror_x_union(wing_r) + shield + star + bolts)
    bridges = [(-22.0, 0.0, 14.0, 3.0, 10.0, "x"), (22.0, 0.0, 14.0, 3.0, 10.0, "x")]
    return _wrap_with_clean_bridges(flat, r_horiz=92.0, r_vert=None, bridge_specs=bridges, max_edge_mm=2.1)


def _c015_p04_shoulder_epaulette_plate() -> mf.Manifold:
    """Notched cyber-cowboy shoulder trim armor plate with hex bolts & twin rear magnets."""
    pts = np.array([
        [-28.0, -16.0], [28.0, -16.0], [32.0, -4.0], [24.0, 18.0], [0.0, 22.0], [-24.0, 18.0], [-32.0, -4.0]
    ], dtype=np.float64)
    base = _beveled_poly(pts, z_thick=5.8, bevel=1.4, name="bh_epaulette")
    bay = _chamfered_box(34.0, 14.0, 2.0, bevel=0.45, cx=0.0, cy=-1.0, z0=4.2)
    star = make_radial_star_mm(0.0, -1.0, 6, 10.0, 10.0, 4.6, z_base=3.0, z_skirt=4.6, z_valley=6.0, z_apex=7.8)
    bolts = mirror_x_union(_hex_bolt_boss(21.0, -4.0, 2.4, 3.0, 6.8) + _hex_bolt_boss(16.0, 11.0, 2.2, 3.0, 6.6))
    solid = clip_flat_back((base - bay) + star + bolts, z_min=0.0)
    solid = apply_magnet_pocket(solid, -14.0, 0.0, dia=8.2, depth=1.95)
    solid = apply_magnet_pocket(solid, 14.0, 0.0, dia=8.2, depth=1.95)
    return _ground_manifold(solid)


def build_c015_spec() -> dict:
    return {
        "code": "C015",
        "slug": "Boothill",
        "name": "Boothill (Galaxy Ranger)",
        "palette": ["#C4CBD6", "#C89B42"],
        "notes": "Canonical Galaxy Ranger cyborg-gunslinger kit with 6-point sheriff star badge, curved jaw-collar gorget, western bullet-buckle, hatband crest & twin boot spurs.",
        "parts": [
            {"id": "H01", "slug": "Galaxy_Ranger_Sheriff_Star_Badge", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Left Chest / Marshal Star", "mount": "28mm brooch pin bay + Ø8x2mm magnet pocket + 2x stitch tunnels", "plate_group": "accent",
             "builder": _c015_h01_sheriff_star_badge},
            {"id": "H02", "slug": "Cyber_Jaw_Collar_Gorget_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
             "zone": "Neck / Collarbone Gorget", "mount": "3x Hidden 12mm underside collar-strap bridges", "plate_group": "main",
             "builder": _c015_h02_cyber_collar_gorget},
            {"id": "H03", "slug": "Western_Bullet_Belt_Buckle_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
             "zone": "Center Waist Belt", "mount": "2x Hidden 26mm heavy belt-webbing bridges", "plate_group": "accent",
             "builder": _c015_h03_western_bullet_buckle},
            {"id": "H04", "slug": "Ranger_Hatband_Crest_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
             "zone": "Cowboy Hat Front Crown", "mount": "2x Hidden 14mm underside hatband-strap bridges", "plate_group": "accent",
             "builder": _c015_h04_hatband_crest_medallion},
            {"id": "P01", "slug": "Western_Boot_Spur", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Boot Heels (L/R)", "mount": "Twin integrated beveled 12mm heel-strap slots", "plate_group": "main",
             "builder": _c015_p01_boot_spur},
            {"id": "P02", "slug": "Jacket_Star_Stud", "qty": 6, "hero": False, "curved": False, "symmetric": True,
             "zone": "Jacket Lapel & Holster Trim", "mount": "Flush Z=0 sew-in stitch tunnel", "plate_group": "accent",
             "builder": _c015_p02_jacket_star_stud},
            {"id": "P03", "slug": "Holster_Strap_Keeper", "qty": 4, "hero": False, "curved": False, "symmetric": True,
             "zone": "Thigh Holster & Belt Webbing", "mount": "Twin beveled 26mm webbing pass-through slots", "plate_group": "main",
             "builder": _c015_p03_holster_strap_keeper},
            {"id": "P04", "slug": "Shoulder_Epaulette_Plate", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Jacket Shoulders (L/R)", "mount": "2x Flush Ø8x2mm rear magnet pockets", "plate_group": "main",
             "builder": _c015_p04_shoulder_epaulette_plate},
        ],
    }


# ===========================================================================
# C016 — BLADE (Stellaron Hunters)
# ===========================================================================
def _c016_h01_spider_lily_chest_clasp() -> mf.Manifold:
    """Sculpted spider-lily (Higanbana) filigree & Xianzhou figure-8 cord chest clasp."""
    parts: list[mf.Manifold] = []
    # Continuous Xianzhou dark-gold figure-8 interlocking knot loops (from DokiDoki-SR reference!)
    knot_top = _ribbon_from_centerline(
        [(0.0, 2.0), (14.0, 12.0), (18.0, 26.0), (9.0, 36.0), (0.0, 38.0)],
        [3.6, 3.8, 3.6, 3.4, 3.4],
        prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.4, z_rim_out=5.4, z_floor=4.1),
        n_s=52, n_u=20, name="bl_knot_top",
    )
    knot_bot = _ribbon_from_centerline(
        [(0.0, -2.0), (16.0, -14.0), (20.0, -29.0), (10.0, -40.0), (0.0, -42.0)],
        [3.6, 3.8, 3.6, 3.4, 3.4],
        prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.4, z_rim_out=5.4, z_floor=4.1),
        n_s=52, n_u=20, name="bl_knot_bot",
    )
    # Sweeping recurved spider-lily (lycoris) razor-blade petals fanning symmetrically left & right!
    pet_specs = [
        ([(4.0, 6.0), (18.0, 18.0), (34.0, 28.0), (41.0, 22.0)], [3.6, 4.6, 3.2, 1.4]),
        ([(4.0, 1.0), (21.0, 6.0), (37.0, 4.0), (42.0, -5.0)], [3.6, 4.4, 3.0, 1.3]),
        ([(4.0, -5.0), (19.0, -10.0), (33.0, -18.0), (36.0, -28.0)], [3.4, 4.2, 2.8, 1.2]),
    ]
    pet_r = []
    for idx, (pts, hws) in enumerate(pet_specs):
        pet_r.append(_ribbon_from_centerline(pts, hws, prof_acanthus_blade(z_foot_L=1.8, z_foot_R=1.8, z_peak_fn=7.2 - 0.3 * idx), n_s=48, n_u=20, name=f"bl_pet_{idx}"))
    parts.append(mirror_x_union(knot_top + knot_bot + union_all(pet_r)))

    # Central crimson spider-lily gem cluster & faceted kite bezel
    pad = _beveled_poly(_regular_poly(24, 16.5, 22.0), z_thick=5.4, bevel=1.2, name="bl_clasp_pad")
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 11.5, 16.5, 8.2, 11.8, 4.6, 6.8, z_base=0.0, z_skirt=3.2, z_ridge=8.2, z_groove=5.4)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.5, 6.6, z_base=4.0, z_girdle=6.8, z_apex=10.4)
    beads = mirror_x_union(
        make_domed_bead_mm(12.5, 7.0, 3.2, 3.2, z_base=0.0, z_foot=3.2, z_peak=7.2, n_ang=22, n_rad=8)
        + make_domed_bead_mm(12.5, -7.0, 3.2, 3.2, z_base=0.0, z_foot=3.2, z_peak=7.2, n_ang=22, n_rad=8)
    )
    eye_b = make_jump_ring_eyelet(0.0, -45.0, outer_r=4.2, hole_r=2.0, z_base=0.0, z_top=4.0, bevel=0.6, n_seg=32)

    solid = clip_flat_back_mm(union_all(parts) + pad + bez + gem + beads + eye_b)
    solid = add_flat_brooch_rig_mm(
        solid,
        brooch_xy=(0.0, 0.0), brooch_len=26.0, brooch_axis="y",
        magnets_xy=[(0.0, 0.0, 8.2)],
        stitches_xy=[(0.0, 26.0), (0.0, -26.0)],
    )
    return _ground_manifold(solid)


def _c016_h02_curved_xianzhou_bracer() -> mf.Manifold:
    """Curved Xianzhou segmented forearm bracer guard wrapped onto forearm curvature."""
    # Tapered forearm armor guard silhouette (wider at elbow +Y, narrower at wrist -Y)
    outer = _subdivide_polygon(np.array([
        [-38.0, -64.0], [38.0, -64.0], [46.0, -28.0], [54.0, 24.0],
        [48.0, 62.0], [22.0, 72.0], [0.0, 66.0], [-22.0, 72.0],
        [-48.0, 62.0], [-54.0, 24.0], [-46.0, -28.0],
    ], dtype=np.float64), max_edge=3.2)
    base = _beveled_poly(outer, z_thick=5.0, bevel=1.3, bot_bevel=0.35, name="bl_bracer_base")

    # 3 overlapping stepped segmented lamel armor plates!
    lamels: list[mf.Manifold] = []
    for idx, (y0, y1, hw_lo, hw_hi, zt) in enumerate([
        (-58.0, -18.0, 34.0, 41.0, 6.4),
        (-22.0, 22.0, 41.0, 48.0, 7.2),
        (18.0, 60.0, 46.0, 44.0, 8.0),
    ]):
        lp = _subdivide_polygon(np.array([
            [-hw_lo, y0 + 6.0], [0.0, y0], [hw_lo, y0 + 6.0],
            [hw_hi, y1 - 5.0], [0.0, y1 + 4.0], [-hw_hi, y1 - 5.0],
        ], dtype=np.float64), max_edge=3.5)
        lamels.append(_beveled_poly(lp, z_thick=zt, bevel=1.4, z_base=0.0, bot_bevel=0.0, name=f"bl_lam_{idx}"))

    # Raised fractured-blade dorsal spine keel + central spider-lily diamond bezel
    spine = _ribbon_from_centerline(
        [(0.0, -56.0), (0.0, -14.0), (0.0, 24.0), (0.0, 62.0)],
        [4.2, 6.2, 6.8, 4.8],
        prof_baroque_keel(z_foot=4.8, z_peak_fn=10.2, sharpness=0.72),
        n_s=64, n_u=22, name="bl_bracer_spine",
    )
    bez = make_beveled_diamond_bezel_mm(0.0, 6.0, 12.0, 18.0, 8.5, 13.0, 4.8, 7.6, z_base=3.0, z_skirt=6.0, z_ridge=10.6, z_groove=7.8)
    gem = make_faceted_diamond_gem_mm(0.0, 6.0, 4.6, 7.4, z_base=6.0, z_girdle=9.0, z_apex=12.0)

    # Flanking gold trim scroll ribs + corner rivets (mirrored L/R)
    trim_r = _ribbon_from_centerline(
        [(31.0, -52.0), (38.0, -12.0), (43.0, 26.0), (37.0, 56.0)],
        [3.0, 3.4, 3.4, 2.8],
        prof_baroque_keel(z_foot=4.2, z_peak_fn=8.8, sharpness=0.65),
        n_s=52, n_u=18, name="bl_bracer_trim",
    )
    rivs_r = union_all([
        make_faceted_diamond_gem_mm(rx, ry, 3.2, 4.8, z_base=4.0, z_girdle=7.6, z_apex=9.8)
        for (rx, ry) in [(26.0, -34.0), (30.0, 4.0), (28.0, 42.0)]
    ])

    flat = clip_flat_back_mm(base + union_all(lamels) + spine + bez + gem + mirror_x_union(trim_r + rivs_r))
    # 4 pre-slotted underside 16mm elastic forearm-strap bridges (2 upper, 2 lower)!
    bridges = [
        (-28.0, -38.0, 16.0, 3.0, 10.5, "x"),
        (28.0, -38.0, 16.0, 3.0, 10.5, "x"),
        (-34.0, 34.0, 16.0, 3.0, 10.5, "x"),
        (34.0, 34.0, 16.0, 3.0, 10.5, "x"),
    ]
    return _wrap_with_clean_bridges(flat, r_horiz=54.0, r_vert=None, bridge_specs=bridges, max_edge_mm=1.6)


def _c016_h03_jagged_jade_waist_medallion() -> mf.Manifold:
    """Jagged Xianzhou sword-guard bronze & jade waist medallion with recessed stamen bay."""
    # Angular jagged bronze outer shield with 4 sweeping blade-tip barbs
    outer = np.array([
        [0.0, 42.0], [11.0, 31.0], [26.0, 34.0], [24.0, 18.0],
        [36.0, 6.0], [28.0, -10.0], [32.0, -28.0], [16.0, -26.0],
        [0.0, -44.0], [-16.0, -26.0], [-32.0, -28.0], [-28.0, -10.0],
        [-36.0, 6.0], [-24.0, 18.0], [-26.0, 34.0], [-11.0, 31.0],
    ], dtype=np.float64)
    frame = _beveled_poly(outer, z_thick=6.2, bevel=1.5, bot_bevel=0.35, name="bl_med_frame")
    # Recessed circular jade disc interior bay
    jade_cut = mf.Manifold.cylinder(2.6, 20.5, 21.8, circular_segments=48).translate([0.0, 0.0, 4.2])
    # Raised inner circular gold bezel ring around jade field
    ang = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
    ro = np.column_stack([22.8 * np.cos(ang), 22.8 * np.sin(ang)])
    ri = np.column_stack([18.4 * np.cos(ang), 18.4 * np.sin(ang)])
    ring = make_beveled_frame_ring(ro, 0.5 * (ro + ri), ri, z_base=3.0, z_outer_lip=5.2, z_ridge=7.6, z_inner_lip=4.8, name="bl_med_ring")
    # 8 bronze armor rivets studded around jagged outer frame
    rivs = union_all([
        make_domed_bead_mm(px, py, 2.3, 2.3, z_base=2.0, z_foot=5.4, z_peak=7.6, n_ang=20, n_rad=7)
        for (px, py) in [(0.0, 32.0), (0.0, -33.0), (27.5, 5.5), (-27.5, 5.5), (21.0, 26.5), (-21.0, 26.5), (23.0, -22.0), (-23.0, -22.0)]
    ])
    # Carved 6-ray spider-lily emblem + central faceted crimson diamond inside jade bay
    rays = make_radial_star_mm(0.0, 0.0, 6, 17.2, 13.0, 5.8, z_base=3.4, z_skirt=4.8, z_valley=5.8, z_apex=8.2, phase_deg=90.0)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.4, 7.6, z_base=4.2, z_girdle=7.0, z_apex=10.2)
    # Top belt-hanger eyelet & bottom tassel eyelet
    eye_t = make_jump_ring_eyelet(0.0, 43.0, outer_r=5.4, hole_r=2.6, z_base=0.0, z_top=4.6, bevel=0.75, n_seg=36)
    eye_b = make_jump_ring_eyelet(0.0, -45.0, outer_r=4.6, hole_r=2.2, z_base=0.0, z_top=4.4, bevel=0.7, n_seg=32)

    solid = clip_flat_back_mm((frame - jade_cut) + ring + rivs + rays + gem + eye_t + eye_b)
    solid = add_flat_brooch_rig_mm(
        solid,
        brooch_xy=(0.0, 0.0), brooch_len=26.0, brooch_axis="x",
        magnets_xy=[(0.0, 0.0, 8.2)],
        stitches_xy=[(0.0, 18.0), (0.0, -18.0)],
    )
    return _ground_manifold(solid)


def _c016_p01_collar_frog() -> mf.Manifold:
    """Xianzhou sculpted cloud-frog coat button clasp with twin flush stitch tunnels."""
    coil_r = _ribbon_from_centerline(
        [(2.0, 0.0), (11.0, 9.0), (21.0, 6.5), (22.0, -4.5), (12.0, -8.5), (3.0, -2.0)],
        [2.8, 3.2, 3.0, 2.8, 2.8, 2.8],
        prof_baroque_keel(z_foot=1.8, z_peak_fn=5.2, sharpness=0.58),
        n_s=48, n_u=18, name="bl_frog_coil",
    )
    bar = _chamfered_box(36.0, 8.5, 4.4, bevel=0.9, cx=0.0, cy=0.0, z0=0.0)
    btn = make_domed_bead_mm(0.0, 0.0, 5.6, 5.6, z_base=0.0, z_foot=3.2, z_peak=6.6, n_ang=26, n_rad=9)
    solid = clip_flat_back(mirror_x_union(coil_r) + bar + btn, z_min=0.0)
    solid = apply_recessed_stitch_tunnel(solid, -11.0, 0.0, bar_width=3.0, bar_thick=1.35, tunnel_w=2.3, tunnel_h=1.4, pocket_len=2.2, axis="x")
    solid = apply_recessed_stitch_tunnel(solid, 11.0, 0.0, bar_width=3.0, bar_thick=1.35, tunnel_w=2.3, tunnel_h=1.4, pocket_len=2.2, axis="x")
    return _ground_manifold(solid)


def _c016_p02_diamond_coat_stud() -> mf.Manifold:
    """Sharp beveled kite-lozenge bronze lapel stud with flush Z=0 stitch tunnel."""
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 10.5, 16.5, 7.2, 11.6, 3.8, 6.4, z_base=0.0, z_skirt=2.0, z_ridge=5.2, z_groove=3.4)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 3.6, 6.2, z_base=2.2, z_girdle=4.4, z_apex=6.6)
    beads = union_all([
        make_domed_bead_mm(px, py, 1.8, 1.8, z_base=1.5, z_foot=4.2, z_peak=6.0, n_ang=16, n_rad=6)
        for (px, py) in [(0.0, 11.6), (0.0, -11.6), (7.2, 0.0), (-7.2, 0.0)]
    ])
    solid = clip_flat_back(bez + gem + beads, z_min=0.0)
    solid = apply_recessed_stitch_tunnel(solid, 0.0, 0.0, bar_width=3.0, bar_thick=1.35, tunnel_w=2.3, tunnel_h=1.45, pocket_len=2.2, axis="y")
    return _ground_manifold(solid)


def _c016_p03_jade_tassel_drop() -> mf.Manifold:
    """Pointed Xianzhou sword-hilt jade tassel drop with cloud cap & rear magnet."""
    blade = _beveled_poly(
        np.array([[0.0, -21.0], [-10.0, -5.0], [-11.5, 9.0], [0.0, 15.0], [11.5, 9.0], [10.0, -5.0]], dtype=np.float64),
        z_thick=4.6, bevel=1.2, center_peak_add=0.7, name="bl_jade_drop",
    )
    cap = _chamfered_box(24.0, 6.4, 5.6, bevel=0.95, cx=0.0, cy=10.5, z0=0.0)
    eye_t = make_jump_ring_eyelet(0.0, 16.8, outer_r=4.0, hole_r=1.9, z_base=0.0, z_top=4.0, bevel=0.6, n_seg=32)
    eye_b = make_jump_ring_eyelet(0.0, -22.2, outer_r=3.4, hole_r=1.5, z_base=0.0, z_top=3.6, bevel=0.5, n_seg=28)
    solid = clip_flat_back(blade + cap + eye_t + eye_b, z_min=0.0)
    solid = apply_magnet_pocket(solid, 0.0, -1.0, dia=6.2, depth=1.9)
    return _ground_manifold(solid)


def _c016_h04_crimson_sash_clasp() -> mf.Manifold:
    """Blade sculpted narrow curved Xianzhou segmented coat-tail spear clasp with spider-lily barbs."""
    # Dramatic slender vertical Xianzhou spear-lance silhouette (~46 x 138 mm, 1:3.0 aspect, arched coat-tail curve!)
    outer = _subdivide_polygon(np.array([
        [-11.5, 62.0], [11.5, 62.0], [17.0, 46.0], [12.0, 24.0],
        [15.5, 2.0], [11.0, -20.0], [14.0, -40.0], [8.5, -56.0],
        [0.0, -70.0], [-8.5, -56.0], [-14.0, -40.0], [-11.0, -20.0],
        [-15.5, 2.0], [-12.0, 24.0], [-17.0, 46.0],
    ], dtype=np.float64), max_edge=3.0)
    base = _beveled_poly(outer, z_thick=5.4, bevel=1.35, bot_bevel=0.35, name="bl_ct_base")

    # 4 cascading stepped angular Xianzhou chevron armor lamels down the coat-tail lance!
    lamels = []
    for idx, (y_top, y_bot, w_t, w_b, zt) in enumerate([
        (58.0, 32.0, 13.5, 11.5, 7.2),
        (35.0, 6.0, 12.5, 13.5, 7.8),
        (9.0, -22.0, 12.5, 10.5, 7.6),
        (-19.0, -52.0, 11.5, 6.5, 7.2),
    ]):
        lp = np.array([
            [-w_t, y_top], [0.0, y_top + 4.5], [w_t, y_top],
            [w_b, y_bot + 4.5], [0.0, y_bot - 4.5], [-w_b, y_bot + 4.5],
        ], dtype=np.float64)
        lamels.append(_beveled_poly(lp, z_thick=zt, bevel=1.25, z_base=0.0, bot_bevel=0.0, name=f"bl_ct_l{idx}"))

    # Sweeping jagged recurved spider-lily stamen barbs flaring cleanly at 3 armor tiers!
    barb_up = _ribbon_from_centerline(
        [(7.0, 45.0), (16.5, 49.5), (22.5, 38.0), (19.0, 26.0)],
        [2.9, 3.2, 2.4, 1.2], prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=8.4),
        n_s=44, n_u=18, z_base=0.0, name="bl_ct_bup",
    )
    barb_mid = _ribbon_from_centerline(
        [(7.0, 4.0), (17.5, 0.0), (21.5, -13.0), (16.5, -24.5)],
        [2.7, 3.0, 2.3, 1.2], prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=8.0),
        n_s=44, n_u=18, z_base=0.0, name="bl_ct_bmid",
    )
    barb_lo = _ribbon_from_centerline(
        [(6.0, -34.0), (14.5, -39.0), (16.5, -50.0), (10.0, -60.0)],
        [2.5, 2.7, 2.0, 1.1], prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=7.6),
        n_s=40, n_u=18, z_base=0.0, name="bl_ct_blo",
    )
    # Towering full-length fractured-blade dorsal spine keel + elongated crimson kite gem!
    spine = _ribbon_from_centerline(
        [(0.0, 58.0), (0.0, 22.0), (0.0, -16.0), (0.0, -46.0), (0.0, -66.5)],
        [3.3, 4.5, 4.1, 3.0, 1.5], prof_baroque_keel(z_foot=4.2, z_peak_fn=10.4, sharpness=0.74),
        n_s=64, n_u=20, z_base=0.0, name="bl_ct_spine",
    )
    bez = make_beveled_diamond_bezel_mm(0.0, 18.0, 8.2, 18.5, 5.8, 13.4, 3.2, 7.8, z_base=2.4, z_skirt=5.4, z_ridge=10.6, z_groove=7.2)
    gem = make_faceted_diamond_gem_mm(0.0, 18.0, 3.1, 7.6, z_base=4.8, z_girdle=8.8, z_apex=12.6)
    rivs = mirror_x_union(
        make_domed_bead_mm(9.0, 47.0, 2.0, 2.0, z_base=3.0, z_foot=6.8, z_peak=8.6, n_ang=18, n_rad=6)
        + make_domed_bead_mm(9.0, -9.0, 2.0, 2.0, z_base=3.0, z_foot=6.8, z_peak=8.6, n_ang=18, n_rad=6)
        + make_domed_bead_mm(7.0, -37.0, 1.8, 1.8, z_base=3.0, z_foot=6.6, z_peak=8.2, n_ang=18, n_rad=6)
    )
    eye_t = make_jump_ring_eyelet(0.0, 64.5, outer_r=4.6, hole_r=2.2, z_base=0.0, z_top=4.6, bevel=0.7, n_seg=32)

    flat = clip_flat_back_mm(base + union_all(lamels) + mirror_x_union(barb_up + barb_mid + barb_lo) + spine + bez + gem + rivs + eye_t)
    # Ergonomic hip/coat-tail arch curve + 2 symmetric hidden underside strap/ribbon stabilizer bridges!
    bridges = [
        (0.0, 34.0, 11.0, 2.8, 8.5, "x"),
        (0.0, -24.0, 11.0, 2.8, 8.5, "x"),
    ]
    return _wrap_with_clean_bridges(flat, r_horiz=110.0, r_vert=155.0, bridge_specs=bridges, max_edge_mm=1.6)


def _c016_p04_cuff_scale_guard() -> mf.Manifold:
    """Xianzhou layered dragon-scale sleeve cuff guard with twin rear magnets."""
    pts = np.array([
        [-26.0, -14.0], [26.0, -14.0], [28.0, 4.0], [16.0, 17.0], [0.0, 13.0], [-16.0, 17.0], [-28.0, 4.0]
    ], dtype=np.float64)
    base = _beveled_poly(pts, z_thick=5.2, bevel=1.3, name="bl_cuff_g")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 7.6, 9.6, z_base=2.2, z_girdle=5.6, z_apex=8.2)
    rivs = mirror_x_union(make_domed_bead_mm(17.5, 2.0, 2.4, 2.4, z_base=2.0, z_foot=4.8, z_peak=6.6, n_ang=18, n_rad=6))
    solid = clip_flat_back(base + gem + rivs, z_min=0.0)
    solid = apply_magnet_pocket(solid, -13.0, -1.0, dia=8.2, depth=1.95)
    solid = apply_magnet_pocket(solid, 13.0, -1.0, dia=8.2, depth=1.95)
    return _ground_manifold(solid)


def build_c016_spec() -> dict:
    return {
        "code": "C016",
        "slug": "Blade",
        "name": "Blade (Stellaron Hunters)",
        "palette": ["#B89448", "#6B1C24"],
        "notes": "Canonical Stellaron Hunter kit with Higanbana spider-lily chest clasp, curved 3-lamel Xianzhou bracer guard, jagged jade waist medallion & curved segmented coat-tail spear armor clasp.",
        "parts": [
            {"id": "H01", "slug": "Spider_Lily_Filigree_Chest_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Front Chest / Lapel Center", "mount": "26mm brooch pin bay + Ø8x2mm magnet pocket + 2x stitch tunnels", "plate_group": "accent",
             "builder": _c016_h01_spider_lily_chest_clasp},
            {"id": "H02", "slug": "Xianzhou_Forearm_Bracer_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
             "zone": "Left Forearm Guard", "mount": "4x Hidden 16mm underside elastic forearm-strap bridges", "plate_group": "main",
             "builder": _c016_h02_curved_xianzhou_bracer},
            {"id": "H03", "slug": "Jagged_Jade_Waist_Medallion", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Waist Sash Center", "mount": "Top/bottom eyelets + 26mm brooch bay + Ø8x2mm magnet pocket", "plate_group": "main",
             "builder": _c016_h03_jagged_jade_waist_medallion},
            {"id": "H04", "slug": "Coat_Tail_Armor_Clasp_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
             "zone": "Rear Coat-Tail Armor Sash", "mount": "Top eyelet + 2x hidden underside coat-tail strap bridges", "plate_group": "accent",
             "builder": _c016_h04_crimson_sash_clasp},
            {"id": "P01", "slug": "Coat_Collar_Frog", "qty": 4, "hero": False, "curved": False, "symmetric": True,
             "zone": "Coat Placket & Collar", "mount": "Twin flush Z=0 sew-in stitch tunnels", "plate_group": "main",
             "builder": _c016_p01_collar_frog},
            {"id": "P02", "slug": "Diamond_Coat_Stud", "qty": 6, "hero": False, "curved": False, "symmetric": True,
             "zone": "Coat Hem & Cuff Trim", "mount": "Flush Z=0 sew-in stitch tunnel", "plate_group": "accent",
             "builder": _c016_p02_diamond_coat_stud},
            {"id": "P03", "slug": "Jade_Tassel_Drop", "qty": 4, "hero": False, "curved": False, "symmetric": True,
             "zone": "Waist & Sword-Cord Tassels", "mount": "Top/bottom eyelets + flush Ø6x2mm rear magnet pocket", "plate_group": "accent",
             "builder": _c016_p03_jade_tassel_drop},
            {"id": "P04", "slug": "Cuff_Scale_Guard", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Right Sleeve Cuff & Collar", "mount": "2x Flush Ø8x2mm rear magnet pockets", "plate_group": "main",
             "builder": _c016_p04_cuff_scale_guard},
        ],
    }


# ===========================================================================
# C017 — DAN HENG · IMBIBITOR LUNAE (Xianzhou Luofu)
# ===========================================================================
def _c017_h01_lotus_scroll_chest_crest() -> mf.Manifold:
    """Pierced Vidyadhara lotus-scroll chest crest with faceted dragon-pearl center."""
    parts: list[mf.Manifold] = []
    # Open pierced lotus-cloud outer frame (sweeping C^2 dragon-cloud scrolls!)
    scroll_r = _ribbon_from_centerline(
        [(0.0, -34.0), (16.0, -28.0), (34.0, -14.0), (42.0, 6.0), (30.0, 26.0), (14.0, 32.0), (0.0, 38.0)],
        [3.6, 4.2, 4.6, 4.2, 3.8, 3.6, 3.8],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=6.2, z_rim_out=6.4, z_floor=4.6),
        n_s=72, n_u=24, name="dh_chest_scroll",
    )
    # Inner lotus petals blooming symmetrically upward & outward
    pet_r = union_all([
        _sculpted_petal_drop(28.0, 14.0, z_foot=2.0, z_peak=7.2, cup_dip=0.20, n_s=36, n_u=20).rotate([0.0, 0.0, ang]).translate([0.0, -6.0, 0.0])
        for ang in (-24.0, -56.0, -118.0)
    ])
    parts.append(mirror_x_union(scroll_r + pet_r))
    # Central towering lotus crown petal + solid central core plate for rear mounts
    parts.append(_sculpted_petal_drop(34.0, 15.5, z_foot=2.2, z_peak=7.6, cup_dip=0.18, n_s=40, n_u=20).translate([0.0, -4.0, 0.0]))
    parts.append(_beveled_poly(_regular_poly(24, 21.0, 18.0), z_thick=5.4, bevel=1.2, name="dh_core_pad"))
    # Deep V-groove dragon-pearl bezel & faceted turquoise gem
    parts.append(make_beveled_diamond_bezel_mm(0.0, 0.0, 13.0, 17.0, 9.2, 12.2, 5.2, 7.2, z_base=0.0, z_skirt=3.2, z_ridge=8.6, z_groove=5.8))
    parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 5.1, 7.0, z_base=4.2, z_girdle=7.2, z_apex=11.0))
    # Lower tassel-drop eyelet + flanking cloud pearls
    parts.append(make_jump_ring_eyelet(0.0, -39.5, outer_r=4.6, hole_r=2.2, z_base=0.0, z_top=4.2, bevel=0.65, n_seg=32))
    parts.append(mirror_x_union(make_domed_bead_mm(32.5, 22.0, 3.4, 3.4, z_base=0.0, z_foot=3.2, z_peak=7.2, n_ang=22, n_rad=8)))

    solid = clip_flat_back_mm(union_all(parts))
    solid = add_flat_brooch_rig_mm(
        solid,
        brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="x",
        magnets_xy=[(0.0, 0.0, 8.2)],
        stitches_xy=[(0.0, 15.0), (0.0, -15.0)],
    )
    return _ground_manifold(solid)


def _c017_h02_curved_cloud_forearm_cuff() -> mf.Manifold:
    """Curved Xianzhou auspicious cloud forearm cuff wrapped onto forearm curvature."""
    hw, hh = 57.0, 44.0
    # Solid curved cuff backing with scalloped top & bottom cloud borders (offset BEFORE subdividing to prevent corner pinch!)
    outer_raw = np.array([
        [-hw, -hh + 8.0], [-28.0, -hh], [0.0, -hh - 4.0], [28.0, -hh], [hw, -hh + 8.0],
        [hw, hh - 8.0], [28.0, hh], [0.0, hh + 6.0], [-28.0, hh], [-hw, hh - 8.0],
    ], dtype=np.float64)
    outer = _subdivide_polygon(outer_raw, max_edge=3.2)
    cuff = _beveled_poly(outer, z_thick=5.2, bevel=1.35, bot_bevel=0.35, name="dh_cuff_base")
    # Recessed teal enamel field (clean 6.0 mm rim offset on raw polygon first, then subdivided!)
    bay_poly = _subdivide_polygon(_offset_polygon_inward(outer_raw, 6.0), max_edge=3.2)
    bay = _beveled_poly(bay_poly, z_thick=2.0, bevel=0.5, z_base=3.8, bot_bevel=0.0, name="dh_cuff_bay")

    # Swirling C^2 Xianzhou cloud scrolls cleanly framed inside the enamel bay (mirrored L/R)
    c_up = _ribbon_from_centerline(
        [(15.0, 22.0), (28.0, 26.5), (42.5, 20.5), (44.0, 10.0), (33.0, 6.5)],
        [3.0, 3.6, 3.4, 2.8, 2.2],
        prof_baroque_keel(z_foot=3.2, z_peak_fn=7.6, sharpness=0.62),
        n_s=52, n_u=20, z_base=0.0, name="dh_cloud_up",
    )
    c_lo = _ribbon_from_centerline(
        [(15.0, -22.0), (28.0, -26.5), (42.5, -20.5), (44.0, -10.0), (33.0, -6.5)],
        [3.0, 3.6, 3.4, 2.8, 2.2],
        prof_baroque_keel(z_foot=3.2, z_peak_fn=7.6, sharpness=0.62),
        n_s=52, n_u=20, z_base=0.0, name="dh_cloud_lo",
    )
    beads_r = union_all([
        make_domed_bead_mm(px, py, 2.6, 2.6, z_base=1.5, z_foot=4.2, z_peak=7.4, n_ang=20, n_rad=7)
        for (px, py) in [(26.0, 14.0), (26.0, -14.0), (39.0, 0.0)]
    ])

    # Central hexagonal jade bezel + faceted dragon-gem centerpiece
    hex_o = _regular_poly(6, 17.5, 20.5, phase_deg=90.0)
    hex_i = _regular_poly(6, 12.0, 14.5, phase_deg=90.0)
    hex_ring = make_beveled_frame_ring(hex_o, 0.5 * (hex_o + hex_i), hex_i, z_base=2.8, z_outer_lip=5.2, z_ridge=8.2, z_inner_lip=5.2, name="dh_cuff_hex")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 7.6, 11.2, z_base=3.4, z_girdle=6.6, z_apex=9.8)

    flat = clip_flat_back_mm((cuff - bay) + mirror_x_union(c_up + c_lo + beads_r) + hex_ring + gem)
    bridges = [
        (-36.0, 0.0, 16.0, 3.0, 11.0, "x"),
        (36.0, 0.0, 16.0, 3.0, 11.0, "x"),
    ]
    return _wrap_with_clean_bridges(flat, r_horiz=49.0, r_vert=None, bridge_specs=bridges, max_edge_mm=2.2)


def _c017_h03_double_ring_jade_medallion() -> mf.Manifold:
    """Double concentric Xianzhou Bi-disc jade waist medallion with ruyi bridges & triple eyelets."""
    ang = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
    # Outer gilded bronze ring (R = 32..39 mm)
    ro1 = np.column_stack([39.0 * np.cos(ang), 39.0 * np.sin(ang)])
    ri1 = np.column_stack([31.5 * np.cos(ang), 31.5 * np.sin(ang)])
    ring_out = make_beveled_frame_ring(ro1, 0.5 * (ro1 + ri1), ri1, z_base=0.0, z_outer_lip=2.6, z_ridge=6.8, z_inner_lip=2.6, name="dh_bi_out")
    # Inner celadon jade Bi-disc ring (R = 17..25 mm)
    ro2 = np.column_stack([24.8 * np.cos(ang), 24.8 * np.sin(ang)])
    ri2 = np.column_stack([16.8 * np.cos(ang), 16.8 * np.sin(ang)])
    ring_in = make_beveled_frame_ring(ro2, 0.5 * (ro2 + ri2), ri2, z_base=0.0, z_outer_lip=2.4, z_ridge=6.4, z_inner_lip=2.4, name="dh_bi_in")

    parts: list[mf.Manifold] = [ring_out, ring_in]
    # 4 cardinal ruyi-cloud struts bridging outer ring -> inner ring -> central diamond hub!
    for deg in (0.0, 90.0, 180.0, 270.0):
        rad = math.radians(deg)
        ca, sa = math.cos(rad), math.sin(rad)
        parts.append(_beveled_bar_2d((10.0 * ca, 10.0 * sa), (36.5 * ca, 36.5 * sa), width=5.6, z_thick=5.8, bevel=0.85))
        parts.append(make_domed_bead_mm(35.2 * ca, 35.2 * sa, 3.6, 3.6, z_base=0.0, z_foot=3.6, z_peak=7.8, n_ang=22, n_rad=8))
    # 4 diagonal scroll spokes bridging outer & inner rings
    for deg in (45.0, 135.0, 225.0, 315.0):
        rad = math.radians(deg)
        ca, sa = math.cos(rad), math.sin(rad)
        parts.append(_beveled_bar_2d((22.0 * ca, 22.0 * sa), (35.0 * ca, 35.0 * sa), width=3.8, z_thick=5.2, bevel=0.7))

    # Central suspended dragon-lotus diamond hub
    parts.append(make_beveled_diamond_bezel_mm(0.0, 0.0, 12.5, 14.5, 8.8, 10.4, 5.0, 6.0, z_base=0.0, z_skirt=2.8, z_ridge=7.6, z_groove=5.0))
    parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 4.9, 5.9, z_base=3.4, z_girdle=6.4, z_apex=9.4))

    # Top crown suspender clasp + bottom triple tassel eyelets
    parts.append(make_jump_ring_eyelet(0.0, 43.2, outer_r=5.8, hole_r=2.8, z_base=0.0, z_top=5.0, bevel=0.8, n_seg=36))
    parts.append(make_jump_ring_eyelet(0.0, -43.0, outer_r=4.6, hole_r=2.2, z_base=0.0, z_top=4.6, bevel=0.7, n_seg=32))
    parts.append(mirror_x_union(make_jump_ring_eyelet(19.0, -38.5, outer_r=4.2, hole_r=1.9, z_base=0.0, z_top=4.4, bevel=0.65, n_seg=30)))

    solid = clip_flat_back_mm(union_all(parts))
    # Twin flush rear Ø6.2mm magnet pockets inside cardinal hub + bottom pad
    solid = apply_magnet_pocket(solid, 0.0, 0.0, dia=8.2, depth=2.0)
    solid = apply_magnet_pocket(solid, 0.0, 35.2, dia=6.2, depth=1.9)
    solid = apply_magnet_pocket(solid, 0.0, -35.2, dia=6.2, depth=1.9)
    return _ground_manifold(solid)


def _c017_p01_collar_cloud_pin() -> mf.Manifold:
    """Xianzhou cloud-scroll collar tip plaque with rear click-in collar clip slot."""
    scroll_r = _ribbon_from_centerline(
        [(0.0, -14.0), (11.0, -9.0), (16.5, 3.0), (10.5, 13.5), (0.0, 14.5)],
        [3.6, 4.2, 4.0, 3.6, 3.6],
        prof_baroque_keel(z_foot=1.8, z_peak_fn=5.4, sharpness=0.62),
        n_s=44, n_u=18, name="dh_col_scr",
    )
    pad = _beveled_poly(_regular_poly(16, 13.0, 13.0), z_thick=4.8, bevel=1.0, name="dh_col_pad")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.4, 6.2, z_base=2.4, z_girdle=5.2, z_apex=7.4)
    solid = clip_flat_back(mirror_x_union(scroll_r) + pad + gem, z_min=0.0)
    solid = apply_click_in_clip_slot(solid, 0.0, -4.0, tang_w=6.2, tang_h=2.2, slot_depth_y=11.0, z_floor=1.2, open_dir="+y")
    return _ground_manifold(solid)


def _c017_p02_gold_waist_chain_link() -> mf.Manifold:
    """Elongated Xianzhou cloud-filigree waist chain link with twin oversized jump-ring eyelets."""
    pts = np.array([
        [0.0, 18.0], [9.5, 9.5], [11.0, 0.0], [9.5, -9.5],
        [0.0, -18.0], [-9.5, -9.5], [-11.0, 0.0], [-9.5, 9.5],
    ], dtype=np.float64)
    body = _beveled_poly(pts, z_thick=4.6, bevel=1.1, name="dh_link_body")
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 7.2, 10.5, 5.0, 7.4, 2.8, 4.2, z_base=0.0, z_skirt=2.4, z_ridge=5.8, z_groove=3.8)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 2.7, 4.0, z_base=2.6, z_girdle=4.8, z_apex=6.8)
    eye_t = make_jump_ring_eyelet(0.0, 21.0, outer_r=5.0, hole_r=2.6, z_base=0.0, z_top=4.2, bevel=0.65, n_seg=32)
    eye_b = make_jump_ring_eyelet(0.0, -21.0, outer_r=5.0, hole_r=2.6, z_base=0.0, z_top=4.2, bevel=0.65, n_seg=32)
    solid = clip_flat_back(body + bez + gem + eye_t + eye_b, z_min=0.0)
    return _ground_manifold(solid)


def _c017_p03_tassel_bell() -> mf.Manifold:
    """Lotus-capped Xianzhou hanging jade-bell finial with rear magnet pocket."""
    dome = make_domed_bead_mm(0.0, 2.0, 10.5, 11.5, z_base=0.0, z_foot=2.4, z_peak=6.8, n_ang=32, n_rad=10)
    skirt = _beveled_poly(
        np.array([[-11.2, -10.0], [-5.5, -13.5], [0.0, -10.5], [5.5, -13.5], [11.2, -10.0], [10.0, 0.0], [-10.0, 0.0]], dtype=np.float64),
        z_thick=5.4, bevel=1.0, name="dh_bell_skirt",
    )
    eye_t = make_jump_ring_eyelet(0.0, 15.0, outer_r=4.0, hole_r=1.9, z_base=0.0, z_top=4.0, bevel=0.6, n_seg=32)
    eye_b = make_jump_ring_eyelet(0.0, -12.4, outer_r=3.2, hole_r=1.4, z_base=0.0, z_top=3.4, bevel=0.5, n_seg=28)
    solid = clip_flat_back(dome + skirt + eye_t + eye_b, z_min=0.0)
    solid = apply_magnet_pocket(solid, 0.0, 0.0, dia=6.2, depth=1.9)
    return _ground_manifold(solid)


def _c017_h04_back_knot_plaque() -> mf.Manifold:
    """Vidyadhara auspicious cloud-scroll back-cape spine clasp."""
    s_r = _ribbon_from_centerline(
        [(8.0, 22.0), (26.0, 26.0), (40.0, 10.0), (36.0, -14.0), (20.0, -24.0), (8.0, -16.0)],
        [3.8, 4.4, 4.2, 4.0, 3.8, 3.6],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=6.2, z_rim_out=6.4, z_floor=4.6),
        n_s=60, n_u=22, name="dh_bk_scr",
    )
    pad = _beveled_poly(_regular_poly(6, 23.0, 25.0, phase_deg=90.0), z_thick=5.8, bevel=1.3, name="dh_bk_pad")
    lotus = [_sculpted_petal_drop(17.5, 10.2, z_foot=3.2, z_peak=7.6, cup_dip=0.18, n_s=28, n_u=16).rotate([0.0, 0.0, k * 60.0]) for k in range(6)]
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.4, 7.6, z_base=4.0, z_girdle=7.0, z_apex=10.4)
    solid = clip_flat_back_mm(mirror_x_union(s_r) + pad + union_all(lotus) + gem)
    solid = add_flat_brooch_rig_mm(solid, brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(0.0, 15.0), (0.0, -15.0)])
    return _ground_manifold(solid)


def _c017_p04_jade_hem_plaque() -> mf.Manifold:
    """Vidyadhara lotus-jade coat hem plaque with twin rear magnets."""
    pts = _regular_poly(6, 22.0, 24.0, phase_deg=90.0)
    base = _beveled_poly(pts, z_thick=5.0, bevel=1.2, name="dh_hem_base")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 8.2, 11.4, z_base=2.2, z_girdle=5.4, z_apex=8.0)
    eye = make_jump_ring_eyelet(0.0, 25.5, outer_r=4.2, hole_r=2.0, z_base=0.0, z_top=4.2, bevel=0.6, n_seg=30)
    solid = clip_flat_back(base + gem + eye, z_min=0.0)
    solid = apply_magnet_pocket(solid, 0.0, 0.0, dia=8.2, depth=1.95)
    return _ground_manifold(solid)


def build_c017_spec() -> dict:
    return {
        "code": "C017",
        "slug": "Dan_Heng_Imbibitor_Lunae",
        "name": "Dan Heng · Imbibitor Lunae (Xianzhou Luofu)",
        "palette": ["#D6B25E", "#1F8A78"],
        "notes": "Canonical High Elder Vidyadhara kit with pierced lotus-scroll chest crest, curved Xianzhou cloud forearm cuff, double-ring Bi-disc jade waist medallion & back-cape clasp. Organic bifurcated dragon horns cleanly flagged for manual sculpt (0 Tripo).",
        "flagged": [
            {
                "name": "Crystalline Turquoise Dragon Horns (L/R Pair)",
                "print_qty": 2,
                "reason": "Organic 3D bifurcated Vidyadhara dragon antlers with sweeping tapered coral branches and translucent jade tip transition — flagged for manual ZBrush/Blender sculpt rather than parametric approximation (0 Tripo).",
                "crop_frac": (0.28, 0.02, 0.72, 0.34),
            }
        ],
        "parts": [
            {"id": "H01", "slug": "Pierced_Lotus_Scroll_Chest_Crest", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Center Chest / Collarbone", "mount": "28mm brooch pin bay + Ø8x2mm magnet pocket + 2x stitch tunnels", "plate_group": "main",
             "builder": _c017_h01_lotus_scroll_chest_crest},
            {"id": "H02", "slug": "Xianzhou_Cloud_Forearm_Cuff_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
             "zone": "Forearm Cuff Guard", "mount": "2x Hidden 16mm underside elastic strap bridges", "plate_group": "main",
             "builder": _c017_h02_curved_cloud_forearm_cuff},
            {"id": "H03", "slug": "Double_Ring_Jade_Waist_Medallion", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Front Waist Sash", "mount": "Top belt eyelet + 3x tassel eyelets + 3x flush rear magnet pockets", "plate_group": "accent",
             "builder": _c017_h03_double_ring_jade_medallion},
            {"id": "H04", "slug": "Cloud_Scroll_Back_Spine_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Upper Back Cape Bridge", "mount": "28mm brooch pin bay + Ø8x2mm magnet + 2x stitch tunnels", "plate_group": "main",
             "builder": _c017_h04_back_knot_plaque},
            {"id": "P01", "slug": "Xianzhou_Collar_Cloud_Pin", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Jacket Collar Tips (L/R)", "mount": "Hidden rear click-in collar pinch-clip slot", "plate_group": "main",
             "builder": _c017_p01_collar_cloud_pin},
            {"id": "P02", "slug": "Gold_Waist_Chain_Link", "qty": 6, "hero": False, "curved": False, "symmetric": True,
             "zone": "Draping Waist Chain", "mount": "Twin oversized Ø5.2mm jump-ring chain eyelets", "plate_group": "main",
             "builder": _c017_p02_gold_waist_chain_link},
            {"id": "P03", "slug": "Lotus_Tassel_Bell", "qty": 4, "hero": False, "curved": False, "symmetric": True,
             "zone": "Waist & Sleeve Tassels", "mount": "Top/bottom eyelets + flush Ø6x2mm rear magnet pocket", "plate_group": "accent",
             "builder": _c017_p03_tassel_bell},
            {"id": "P04", "slug": "Jade_Coat_Hem_Plaque", "qty": 4, "hero": False, "curved": False, "symmetric": True,
             "zone": "Coat Hem & Sash Tail", "mount": "Top eyelet + flush Ø8x2mm rear magnet pocket", "plate_group": "accent",
             "builder": _c017_p04_jade_hem_plaque},
        ],
    }


# ===========================================================================
# C018 — CIPHER (Amphoreus)
# ===========================================================================
def _c018_h01_cat_eye_coin_brooch() -> mf.Manifold:
    """Cipher's Amphoreus cat-eye & ancient drachma coin-scroll chest brooch."""
    # Stepped circular gold coin medallion base with beaded Greek edge
    disc = _beveled_poly(_regular_poly(48, 29.0), z_thick=5.4, bevel=1.3, name="ci_coin_disc")
    bay = mf.Manifold.cylinder(2.0, 22.0, 23.2, circular_segments=48).translate([0.0, 0.0, 3.8])
    beads = [
        make_domed_bead_mm(25.8 * math.cos(k * math.pi / 10.0), 25.8 * math.sin(k * math.pi / 10.0), 1.7, 1.7, z_base=3.0, z_foot=5.0, z_peak=6.4, n_ang=14, n_rad=5)
        for k in range(20)
    ]

    # Sweeping feline-ear scroll wings flaring outward from the coin frame (mirrored L/R)
    wing_r = _ribbon_from_centerline(
        [(10.0, 24.0), (24.0, 31.0), (38.0, 22.0), (36.0, 4.0), (26.0, -14.0)],
        [3.2, 4.0, 3.8, 3.2, 2.4],
        prof_acanthus_blade(z_foot_L=1.8, z_foot_R=1.8, z_peak_fn=7.2),
        n_s=56, n_u=22, name="ci_wing",
    )
    # Iconic horizontal almond cat-eye bezel + vertical feline slit-pupil gem!
    ang_e = np.linspace(0.0, 2.0 * math.pi, 40, endpoint=False)
    ex_o = 22.5 * np.cos(ang_e)
    ey_o = 12.8 * np.sin(ang_e) * (0.72 + 0.28 * np.abs(np.sin(ang_e)))
    ex_i = 16.5 * np.cos(ang_e)
    ey_i = 8.4 * np.sin(ang_e) * (0.72 + 0.28 * np.abs(np.sin(ang_e)))
    eye_o = _ensure_ccw(np.column_stack([ex_o, ey_o]))
    eye_i = _ensure_ccw(np.column_stack([ex_i, ey_i]))
    eye_ring = make_beveled_frame_ring(eye_o, 0.5 * (eye_o + eye_i), eye_i, z_base=2.8, z_outer_lip=5.2, z_ridge=8.2, z_inner_lip=5.2, name="ci_eye_ring")
    iris = make_domed_bead_mm(0.0, 0.0, 12.5, 7.6, z_base=3.2, z_foot=4.8, z_peak=7.6, n_ang=32, n_rad=9)
    pupil = make_faceted_diamond_gem_mm(0.0, 0.0, 2.8, 7.2, z_base=4.5, z_girdle=7.4, z_apex=9.8)
    eye_b = make_jump_ring_eyelet(0.0, -32.2, outer_r=4.6, hole_r=2.2, z_base=0.0, z_top=4.4, bevel=0.7, n_seg=32)

    solid = clip_flat_back_mm((disc - bay) + union_all(beads) + mirror_x_union(wing_r) + eye_ring + iris + pupil + eye_b)
    solid = add_flat_brooch_rig_mm(
        solid,
        brooch_xy=(0.0, 0.0), brooch_len=26.0, brooch_axis="x",
        magnets_xy=[(0.0, 0.0, 8.2)],
        stitches_xy=[(0.0, 16.0), (0.0, -16.0)],
    )
    return _ground_manifold(solid)


def _c018_h02_curved_thigh_harness_buckle() -> mf.Manifold:
    """Curved Amphoreus feline thigh-harness buckle with pierced strap arms & sunburst coin."""
    hw, hh = 47.0, 31.0
    outer = _subdivide_polygon(np.array([
        [-hw + 10.0, -hh + 6.0], [-20.0, -hh], [0.0, -hh - 4.0], [20.0, -hh],
        [hw - 10.0, -hh + 6.0], [hw, -10.0], [hw, 10.0],
        [hw - 10.0, hh - 6.0], [20.0, hh], [0.0, hh + 4.0], [-20.0, hh], [-hw + 10.0, hh - 6.0],
        [-hw, 10.0], [-hw, -10.0],
    ], dtype=np.float64), max_edge=3.0)
    plate = _beveled_poly(outer, z_thick=6.2, bevel=1.5, bot_bevel=0.35, name="ci_thigh_base")
    # Pierced side webbing accent slots on left & right wings
    slot_r = _beveled_slot_cutter(6.0, 22.0, 0.0, 6.4, flare=0.7, cx=36.0, cy=0.0)
    # Cat-claw diagonal filigree bevels framing central medallion
    claw_r = _ribbon_from_centerline(
        [(16.0, 24.0), (28.0, 16.0), (28.0, -16.0), (16.0, -24.0)],
        [3.4, 3.8, 3.8, 3.4],
        prof_baroque_keel(z_foot=3.6, z_peak_fn=8.2, sharpness=0.68),
        n_s=48, n_u=20, name="ci_thigh_claw",
    )
    # Central raised sunburst coin medallion
    coin_bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 18.0, 22.0, 13.0, 16.0, 7.6, 9.6, z_base=2.4, z_skirt=4.8, z_ridge=8.6, z_groove=6.0)
    star = make_radial_star_mm(0.0, 0.0, 8, 12.0, 8.2, 4.4, z_base=4.2, z_skirt=6.0, z_valley=7.4, z_apex=9.8)
    studs_r = make_domed_bead_mm(42.0, 14.0, 2.2, 2.2, z_base=3.0, z_foot=5.6, z_peak=7.2, n_ang=18, n_rad=6) + make_domed_bead_mm(42.0, -14.0, 2.2, 2.2, z_base=3.0, z_foot=5.6, z_peak=7.2, n_ang=18, n_rad=6)

    flat = clip_flat_back_mm((plate - mirror_x_union(slot_r)) + mirror_x_union(claw_r + studs_r) + coin_bez + star)
    bridges = [
        (-22.0, 0.0, 20.0, 3.2, 10.5, "x"),
        (22.0, 0.0, 20.0, 3.2, 10.5, "x"),
    ]
    return _wrap_with_clean_bridges(flat, r_horiz=96.0, r_vert=None, bridge_specs=bridges, max_edge_mm=1.6)


def _c018_h03_coin_crescent_hairpin() -> mf.Manifold:
    """Cipher's iconic golden crescent-moon & stamped Amphoreus star-coin hairpin."""
    # Bold faceted asymmetrical C^2 crescent moon opening toward upper-right!
    ang = np.linspace(math.radians(-128.0), math.radians(128.0), 15)
    r_c = 23.5
    c_pts = []
    c_hw = []
    for a in ang:
        s = abs(a) / math.radians(128.0)
        th = math.radians(155.0) + a  # belly toward lower-left, horns opening upper-right
        c_pts.append((r_c * math.cos(th), r_c * math.sin(th)))
        c_hw.append(6.6 * (1.0 - 0.78 * (s ** 1.4)) + 1.0)
    crescent = _ribbon_from_centerline(
        c_pts, c_hw,
        prof_baroque_keel(z_foot=2.0, z_peak_fn=lambda s: 5.4 + 2.6 * math.sin(s * math.pi), sharpness=0.70),
        n_s=72, n_u=24, name="ci_crescent",
    )
    # Stamped Amphoreus star-coin cradled snugly inside the crescent!
    cx_m, cy_m = 6.5, 3.5
    coin = _beveled_poly(_regular_poly(36, 13.5, cx=cx_m, cy=cy_m), z_thick=5.8, bevel=1.2, name="ci_hp_coin")
    coin_bay = mf.Manifold.cylinder(2.0, 9.6, 10.4, circular_segments=32).translate([cx_m, cy_m, 4.4])
    coin_star = make_orthogonal_4pt_star_mm(cx_m, cy_m, 7.6, 8.8, 8.8, 2.6, 2.6, z_base=3.4, z_skirt=4.6, z_valley=5.8, z_apex=7.6)
    # Structural golden bar tying coin cleanly to crescent belly (monolithic 1-island!)
    tie1 = _beveled_bar_2d((-18.0, -7.5), (cx_m, cy_m), width=6.0, z_thick=5.0, bevel=0.8)
    tie2 = _beveled_bar_2d((-6.0, 21.0), (cx_m, cy_m), width=4.6, z_thick=4.8, bevel=0.7)
    beads = union_all([
        make_domed_bead_mm(-19.5, 11.5, 2.4, 2.4, z_base=0.0, z_foot=3.2, z_peak=6.6, n_ang=20, n_rad=7),
        make_domed_bead_mm(-21.0, -9.5, 2.6, 2.6, z_base=0.0, z_foot=3.2, z_peak=6.8, n_ang=20, n_rad=7),
    ])

    solid = clip_flat_back_mm(crescent + (coin - coin_bay) + coin_star + tie1 + tie2 + beads)
    solid = add_flat_brooch_rig_mm(solid, hair_clip_xy=(cx_m, cy_m))
    return _ground_manifold(solid)


def _c018_p01_choker_charm() -> mf.Manifold:
    """Cipher cat-eye choker charm with top bail & rear magnet pocket."""
    ang = np.linspace(0.0, 2.0 * math.pi, 36, endpoint=False)
    o = _ensure_ccw(np.column_stack([18.5 * np.cos(ang), 12.0 * np.sin(ang)]))
    base = _beveled_poly(o, z_thick=4.8, bevel=1.2, name="ci_choker_base")
    iris = make_domed_bead_mm(0.0, 0.0, 11.5, 7.0, z_base=2.2, z_foot=4.4, z_peak=6.8, n_ang=28, n_rad=8)
    pupil = make_faceted_diamond_gem_mm(0.0, 0.0, 2.4, 6.2, z_base=3.8, z_girdle=6.4, z_apex=8.2)
    eye = make_jump_ring_eyelet(0.0, 14.5, outer_r=4.2, hole_r=2.0, z_base=0.0, z_top=4.0, bevel=0.6, n_seg=32)
    solid = clip_flat_back(base + iris + pupil + eye, z_min=0.0)
    solid = apply_magnet_pocket(solid, 0.0, 0.0, dia=6.2, depth=1.9)
    return _ground_manifold(solid)


def _c018_p02_coin_belt_drop() -> mf.Manifold:
    """Stamped Amphoreus ancient gold coin belt drop with top eyelet & rear magnet."""
    coin = _beveled_poly(_regular_poly(36, 14.0), z_thick=4.4, bevel=1.0, name="ci_drop_coin")
    bay = mf.Manifold.cylinder(1.6, 10.2, 11.0, circular_segments=32).translate([0.0, 0.0, 3.2])
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 7.8, 7.8, 7.8, 2.5, 2.5, z_base=2.6, z_skirt=3.5, z_valley=4.4, z_apex=5.8)
    eye = make_jump_ring_eyelet(0.0, 16.5, outer_r=3.8, hole_r=1.8, z_base=0.0, z_top=3.8, bevel=0.55, n_seg=28)
    solid = clip_flat_back((coin - bay) + star + eye, z_min=0.0)
    solid = apply_magnet_pocket(solid, 0.0, 0.0, dia=6.2, depth=1.85)
    return _ground_manifold(solid)


def _c018_p03_boot_clip() -> mf.Manifold:
    """Pointed Amphoreus chevron boot-cuff clip with flush rear stitch tunnel."""
    pts = np.array([
        [0.0, 15.0], [15.5, 4.0], [13.0, -11.0], [0.0, -15.0], [-13.0, -11.0], [-15.5, 4.0]
    ], dtype=np.float64)
    base = _beveled_poly(pts, z_thick=4.8, bevel=1.2, center_peak_add=0.8, name="ci_boot_clip")
    gem = make_faceted_diamond_gem_mm(0.0, 1.0, 4.8, 7.2, z_base=2.2, z_girdle=5.2, z_apex=7.4)
    studs = union_all([
        make_domed_bead_mm(px, py, 2.0, 2.0, z_base=2.0, z_foot=4.4, z_peak=6.2, n_ang=18, n_rad=6)
        for (px, py) in [(-10.5, 2.0), (10.5, 2.0), (0.0, -10.5)]
    ])
    solid = clip_flat_back(base + gem + studs, z_min=0.0)
    solid = apply_recessed_stitch_tunnel(solid, 0.0, -1.0, bar_width=3.2, bar_thick=1.35, tunnel_w=2.4, tunnel_h=1.45, pocket_len=2.4, axis="x")
    return _ground_manifold(solid)


def _c018_h04_hood_cloak_clasp() -> mf.Manifold:
    """Cipher wide curved cat-paw & double-coin articulated Amphoreus hip-harness buckle (~116x56 mm)."""
    parts: list[mf.Manifold] = []
    # 1. Wide horizontal notched feline hip-harness frame with integrated twin 22mm belt webbing slots!
    wing_poly = _subdivide_polygon(np.array([
        [-52.0, -14.0], [52.0, -14.0], [58.0, 0.0], [51.0, 15.0],
        [28.0, 12.0], [0.0, 15.0], [-28.0, 12.0], [-51.0, 15.0], [-58.0, 0.0],
    ], dtype=np.float64), max_edge=3.0)
    harness = _beveled_poly(wing_poly, z_thick=5.8, bevel=1.35, bot_bevel=0.35, name="ci_hip_bar")
    slot_l = _beveled_slot_cutter(6.2, 21.0, -1.0, 6.8, flare=0.85, cx=-44.5, cy=0.0)
    slot_r = _beveled_slot_cutter(6.2, 21.0, -1.0, 6.8, flare=0.85, cx=44.5, cy=0.0)
    parts.append(harness - (slot_l + slot_r))

    # 2. Central sculpted 3-lobed feline metacarpal cat-paw pad with recessed Amphoreus star-coin!
    ang = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
    r_paw = 17.5 + 2.6 * np.cos(3.0 * (ang - 0.5 * math.pi)) + 1.4 * np.cos(2.0 * ang)
    paw_o = _ensure_ccw(np.column_stack([1.18 * r_paw * np.cos(ang), -2.5 + 0.92 * r_paw * np.sin(ang)]))
    main_pad = _beveled_poly(paw_o, z_thick=7.4, bevel=1.5, bot_bevel=0.0, name="ci_paw_main")
    paw_bay = mf.Manifold.cylinder(2.4, 11.8, 12.8, circular_segments=44).translate([0.0, -2.5, 5.4])
    paw_star = make_radial_star_mm(0.0, -2.5, 6, 11.0, 7.8, 4.0, z_base=4.0, z_skirt=5.8, z_valley=7.4, z_apex=10.2, phase_deg=90.0)
    paw_gem = make_domed_bead_mm(0.0, -2.5, 4.2, 4.2, z_base=5.0, z_foot=8.0, z_peak=11.0, n_ang=24, n_rad=8)
    parts.extend([main_pad - paw_bay, paw_star, paw_gem])

    # 3. 4 Iconic arched feline toe-bean pads crowning the upper paw contour (solidly bridged, zero floating islands!)
    toe_specs = [
        (8.5, 20.5, 6.2, 8.2, -12.0),   # inner upper toe
        (21.5, 13.5, 5.8, 7.6, -34.0),  # outer flank toe
    ]
    toes_r = []
    for (tx, ty, rx, ry, rot) in toe_specs:
        toes_r.append(_beveled_bar_2d((0.52 * tx, 0.25 * ty), (tx, ty), width=7.4, z_thick=5.6, bevel=0.9))
        t_poly = _rot2d(_regular_poly(28, rx, ry), rot)
        t_poly[:, 0] += tx; t_poly[:, 1] += ty
        toes_r.append(_beveled_poly(t_poly, z_thick=6.6, bevel=1.2, name="ci_toe_bez"))
        bean = make_domed_bead_mm(0.0, 0.0, rx * 0.70, ry * 0.70, z_base=3.0, z_foot=5.8, z_peak=9.2, n_ang=24, n_rad=8).rotate([0.0, 0.0, rot]).translate([tx, ty, 0.0])
        toes_r.append(bean)
        ang_c = math.radians(90.0 + rot)
        cx_c, cy_c = tx + (ry + 1.4) * math.cos(ang_c), ty + (ry + 1.4) * math.sin(ang_c)
        toes_r.append(make_faceted_diamond_gem_mm(cx_c, cy_c, 2.0, 3.4, z_base=0.0, z_girdle=4.6, z_apex=6.8, rot_deg=rot))

    # 4. Twin flanking Amphoreus ancient coin-medallion hip-drops + solidly fused chain eyelets!
    coin_x, coin_y = 30.0, -14.5
    coin_bridge = _beveled_bar_2d((24.0, -4.0), (coin_x, coin_y), width=9.0, z_thick=5.4, bevel=0.9)
    coin_body = _beveled_poly(_regular_poly(36, 11.5, cx=coin_x, cy=coin_y), z_thick=6.4, bevel=1.2, name="ci_hip_coin")
    coin_bay = mf.Manifold.cylinder(2.0, 7.6, 8.4, circular_segments=32).translate([coin_x, coin_y, 4.7])
    coin_star = make_orthogonal_4pt_star_mm(coin_x, coin_y, 6.8, 6.8, 6.8, 2.2, 2.2, z_base=3.4, z_skirt=4.8, z_valley=6.0, z_apex=8.2)
    # Overlap eyelet cleanly into lower rim of coin (coin_y - 11.5 = -26.0 -> eyelet at -27.5 with outer_r=4.2 overlaps 2.7mm!)
    coin_eye = make_jump_ring_eyelet(coin_x, coin_y - 12.8, outer_r=4.2, hole_r=2.0, z_base=0.0, z_top=4.4, bevel=0.65, n_seg=30)
    # Outer hip-harness cat-ear claw studs framing belt slots
    ear_stud = make_faceted_diamond_gem_mm(53.0, 0.0, 3.2, 5.4, z_base=2.2, z_girdle=5.6, z_apex=8.2)
    parts.append(mirror_x_union(union_all(toes_r) + coin_bridge + (coin_body - coin_bay) + coin_star + coin_eye + ear_stud))
    # Central lower chain eyelet solidly bridged into the notched bottom of the cat-paw pad (zero gap!)
    parts.append(_beveled_bar_2d((0.0, -9.0), (0.0, -20.5), width=7.2, z_thick=4.6, bevel=0.8))
    parts.append(make_jump_ring_eyelet(0.0, -21.0, outer_r=4.6, hole_r=2.2, z_base=0.0, z_top=4.6, bevel=0.7, n_seg=32))

    flat = clip_flat_back_mm(union_all(parts))
    # Ergonomic hip-hugging curve + twin hidden underside strap/ribbon stabilizer bridges behind harness bar!
    bridges = [
        (-28.0, 2.0, 12.0, 2.8, 9.0, "y"),
        (28.0, 2.0, 12.0, 2.8, 9.0, "y"),
    ]
    return _wrap_with_clean_bridges(flat, r_horiz=165.0, r_vert=420.0, bridge_specs=bridges, max_edge_mm=2.0)


def _c018_p04_emblem_coin_badge() -> mf.Manifold:
    """Round blue/gold Amphoreus circular emblem medallion (from Cipher's DokiDoki-SR flat-lay!)."""
    disc = _beveled_poly(_regular_poly(40, 18.5), z_thick=5.2, bevel=1.2, name="ci_em_disc")
    bay = mf.Manifold.cylinder(1.8, 13.6, 14.5, circular_segments=36).translate([0.0, 0.0, 3.8])
    star = make_radial_star_mm(0.0, 0.0, 6, 11.2, 8.4, 4.2, z_base=3.0, z_skirt=4.4, z_valley=5.6, z_apex=7.4)
    solid = clip_flat_back((disc - bay) + star, z_min=0.0)
    solid = apply_magnet_pocket(solid, 0.0, 0.0, dia=8.2, depth=1.95)
    return _ground_manifold(solid)


def build_c018_spec() -> dict:
    return {
        "code": "C018",
        "slug": "Cipher",
        "name": "Cipher (Amphoreus)",
        "palette": ["#D8B154", "#28334A"],
        "notes": "Canonical Amphoreus kit matching DokiDoki-SR hardware flat-lay: cat-eye coin-scroll chest brooch, curved thigh-harness buckle, twin crescent-coin hairpins & curved cat-paw double-coin hip-harness buckle.",
        "parts": [
            {"id": "H01", "slug": "Cat_Eye_Coin_Scroll_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Center Chest", "mount": "26mm brooch pin bay + Ø8x2mm magnet pocket + 2x stitch tunnels", "plate_group": "main",
             "builder": _c018_h01_cat_eye_coin_brooch},
            {"id": "H02", "slug": "Amphoreus_Thigh_Harness_Buckle_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
             "zone": "Thigh Harness Strap", "mount": "2x Hidden 20mm underside thigh-strap bridges", "plate_group": "main",
             "builder": _c018_h02_curved_thigh_harness_buckle},
            {"id": "H03", "slug": "Coin_Crescent_Hairpin", "qty": 2, "hero": True, "curved": False, "symmetric": False,
             "zone": "Side Hair / Hood Trim (L/R)", "mount": "Flush MW_66 rear hair-clip pass-through tunnel", "plate_group": "main",
             "builder": _c018_h03_coin_crescent_hairpin},
            {"id": "H04", "slug": "Cat_Paw_Coin_Hip_Buckle_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
             "zone": "Hip Belt / Harness Pendant Buckle", "mount": "Twin 21mm belt webbing slots + 3x chain eyelets + 2x hidden underside bridges", "plate_group": "main",
             "builder": _c018_h04_hood_cloak_clasp},
            {"id": "P01", "slug": "Cat_Eye_Choker_Charm", "qty": 1, "hero": False, "curved": False, "symmetric": True,
             "zone": "Neck Choker Center", "mount": "Top choker bail eyelet + flush Ø6x2mm rear magnet pocket", "plate_group": "accent",
             "builder": _c018_p01_choker_charm},
            {"id": "P02", "slug": "Amphoreus_Coin_Belt_Drop", "qty": 6, "hero": False, "curved": False, "symmetric": True,
             "zone": "Hip Belt Coin Chain", "mount": "Top jump-ring eyelet + flush Ø6x2mm rear magnet pocket", "plate_group": "main",
             "builder": _c018_p02_coin_belt_drop},
            {"id": "P03", "slug": "Chevron_Boot_Clip", "qty": 4, "hero": False, "curved": False, "symmetric": True,
             "zone": "Greave & Boot Cuffs", "mount": "Flush Z=0 sew-in stitch tunnel", "plate_group": "accent",
             "builder": _c018_p03_boot_clip},
            {"id": "P04", "slug": "Amphoreus_Emblem_Medallion", "qty": 4, "hero": False, "curved": False, "symmetric": True,
             "zone": "Cape & Belt Trim Studs", "mount": "Flush Ø8x2mm rear magnet pocket", "plate_group": "accent",
             "builder": _c018_p04_emblem_coin_badge},
        ],
    }


# ===========================================================================
# C019 — HYSILENS (Amphoreus)
# ===========================================================================
def _c019_h01_wave_crest_tiara() -> mf.Manifold:
    """Curved Amphoreus Aegean sea-wave & siren-shell hair tiara wrapped onto adult head dome."""
    half_w = 73.0
    xs = np.linspace(-half_w, half_w, 17)
    ys = 11.0 * np.cos(0.5 * math.pi * xs / half_w)
    hw_b = 5.6 - 1.3 * np.abs(xs / half_w)
    band = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            np.column_stack([xs, ys - hw_b]),
            np.column_stack([xs, ys + hw_b]),
            prof_concave_fluted_band(z_foot=1.9, z_rim_in=5.4, z_rim_out=5.6, z_floor=4.0),
            n_s=96, n_u=24, z_base=-1.0, name="hy_tiara_band",
        )
    )

    parts: list[mf.Manifold] = [band]
    # Central radiating siren-shell fan crest (7 fluted shell rays!) + sapphire diamond gem
    for k in range(-3, 4):
        ang = k * 17.0
        ray_l = 35.0 - 3.4 * abs(k)
        ray = _sculpted_petal_drop(ray_l, 8.6 - 0.5 * abs(k), z_foot=2.0, z_peak=6.6 - 0.25 * abs(k), n_s=32, n_u=16)
        parts.append(ray.rotate([0.0, 0.0, ang]).translate([0.0, 11.0, 0.0]))
    parts.append(make_beveled_diamond_bezel_mm(0.0, 22.0, 8.6, 12.0, 6.0, 8.4, 3.2, 4.6, z_base=0.0, z_skirt=2.4, z_ridge=7.4, z_groove=4.6))
    parts.append(make_faceted_diamond_gem_mm(0.0, 22.0, 3.2, 4.6, z_base=3.2, z_girdle=6.0, z_apex=8.8))

    # Curling C^2 Aegean sea-wave volutes surging symmetrically toward crown (mirrored L/R)
    w1 = _ribbon_from_centerline(
        [(16.0, 12.0), (26.0, 29.0), (42.0, 32.0), (50.0, 21.0), (43.0, 14.0)],
        [3.6, 4.2, 3.8, 3.0, 2.2],
        prof_acanthus_blade(z_foot_L=1.8, z_foot_R=1.8, z_peak_fn=6.0),
        n_s=56, n_u=20, name="hy_wave_1",
    )
    w2 = _ribbon_from_centerline(
        [(43.0, 7.5), (55.0, 19.0), (67.0, 14.5), (70.0, 3.5)],
        [3.2, 3.6, 3.0, 2.2],
        prof_acanthus_blade(z_foot_L=1.8, z_foot_R=1.8, z_peak_fn=5.4),
        n_s=44, n_u=18, name="hy_wave_2",
    )
    # Oceanic sea-pearl droplets nestled cleanly on wave crests & ties
    pearls_r = union_all([
        make_domed_bead_mm(px, py, r, r, z_base=0.0, z_foot=2.4, z_peak=6.2, n_ang=22, n_rad=8)
        for (px, py, r) in [(31.0, 26.5, 3.4), (48.0, 22.5, 3.0), (58.0, 18.0, 2.8), (20.0, 11.5, 2.6)]
    ])
    tie_r = _beveled_bar_2d((31.0, 8.5), (31.0, 28.0), width=4.2, z_thick=4.8, bevel=0.65) + _beveled_bar_2d((49.0, 5.5), (49.0, 21.0), width=3.8, z_thick=4.6, bevel=0.65)

    parts.append(mirror_x_union(w1 + w2 + pearls_r + tie_r))
    flat = clip_flat_back_mm(union_all(parts))
    bridges = [
        (0.0, 11.0, 10.4, 2.6, 8.6, "y"),
        (-45.0, 6.2, 10.4, 2.6, 8.6, "y"),
        (45.0, 6.2, 10.4, 2.6, 8.6, "y"),
    ]
    return apply_mw99_dome_wrap(flat, r_horiz=80.5, r_vert=135.0, bridges=bridges, max_edge_mm=2.1)


def _c019_h02_violin_scroll_brooch() -> mf.Manifold:
    """Asymmetrical baroque violin-scroll & f-hole filigree chest brooch."""
    # Graceful continuous violin scroll & S-curve f-hole body crafted with C^2 ribbons!
    s_curve = _ribbon_from_centerline(
        [(-4.0, 44.0), (10.0, 42.0), (14.0, 31.0), (4.0, 24.0), (-14.0, 14.0),
         (-22.0, -4.0), (-12.0, -24.0), (10.0, -34.0), (20.0, -24.0), (14.0, -12.0)],
        [2.6, 3.6, 4.2, 4.0, 4.6, 5.0, 4.8, 4.2, 3.4, 2.6],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=6.8, z_rim_out=7.0, z_floor=5.1),
        n_s=96, n_u=24, name="hy_violin_scroll",
    )
    # Counter-sweeping filigree wave ribbon framing the teardrop resonator
    c_wave = _ribbon_from_centerline(
        [(-14.0, 26.0), (-26.0, 14.0), (-24.0, -12.0), (-4.0, -36.0), (16.0, -42.0)],
        [2.4, 3.6, 3.8, 3.4, 2.4],
        prof_acanthus_blade(z_foot_L=1.8, z_foot_R=1.8, z_peak_fn=6.4),
        n_s=64, n_u=20, name="hy_violin_counter",
    )
    # Recessed violin-bout resonator plaque backing (also hosts rear brooch bay & magnet!)
    bout_pts = _subdivide_polygon(np.array([
        [-14.0, 20.0], [14.0, 20.0], [22.0, 4.0], [19.0, -18.0],
        [4.0, -32.0], [-14.0, -26.0], [-21.0, -6.0],
    ], dtype=np.float64), max_edge=3.0)
    bout = _beveled_poly(bout_pts, z_thick=4.8, bevel=1.1, name="hy_violin_bout")
    # 4 crisp raised violin string ribs spanning vertically across resonator!
    strings = union_all([
        _beveled_bar_2d((sx, -24.0), (sx, 26.0), width=1.6, z_thick=5.8, bevel=0.32)
        for sx in (-5.4, -1.8, 1.8, 5.4)
    ])
    # Sculpted violin bridge cross-bar + central deep-blue sapphire diamond bezel + scroll finial pearls!
    bridge_bar = _chamfered_box(18.0, 4.2, 7.2, bevel=0.75, cx=0.0, cy=-4.0, z0=2.0)
    bez = make_beveled_diamond_bezel_mm(0.0, 4.0, 10.5, 14.5, 7.4, 10.2, 4.2, 6.0, z_base=2.0, z_skirt=4.0, z_ridge=8.6, z_groove=5.8)
    gem = make_faceted_diamond_gem_mm(0.0, 4.0, 4.0, 5.8, z_base=4.2, z_girdle=7.0, z_apex=10.6)
    volute_bead = make_domed_bead_mm(10.0, 36.0, 4.6, 4.6, z_base=0.0, z_foot=3.2, z_peak=7.6, n_ang=26, n_rad=9)
    low_bead = make_domed_bead_mm(14.0, -23.0, 3.6, 3.6, z_base=0.0, z_foot=3.0, z_peak=6.8, n_ang=22, n_rad=8)
    eye_b = make_jump_ring_eyelet(2.0, -34.5, outer_r=4.2, hole_r=2.0, z_base=0.0, z_top=4.0, bevel=0.6, n_seg=32)

    solid = clip_flat_back_mm(bout + s_curve + c_wave + strings + bridge_bar + bez + gem + volute_bead + low_bead + eye_b)
    solid = add_flat_brooch_rig_mm(
        solid,
        brooch_xy=(0.0, -2.0), brooch_len=26.0, brooch_axis="y",
        magnets_xy=[(0.0, 4.0, 8.2)],
        stitches_xy=[(-10.0, -14.0), (10.0, -14.0)],
    )
    return _ground_manifold(solid)


def _c019_h03_curved_corset_medallion() -> mf.Manifold:
    """Curved scalloped siren-shell & wave corset waist medallion (1-axis torso wrap)."""
    parts: list[mf.Manifold] = []
    # 9-ribbed scalloped Amphoreus seashell fan body!
    for k in range(-4, 5):
        ang = k * 14.5
        rl = 34.0 - 2.4 * abs(k)
        rib = _sculpted_petal_drop(rl, 8.2 - 0.35 * abs(k), z_foot=2.2, z_peak=6.8 - 0.2 * abs(k), n_s=32, n_u=16)
        parts.append(rib.rotate([0.0, 0.0, ang]).translate([0.0, -10.0, 0.0]))
    # Sweeping baroque filigree side-wings extending horizontally to ±48 mm (mirrored L/R)
    wing_r = _ribbon_from_centerline(
        [(14.0, -6.0), (28.0, 6.0), (45.0, 4.0), (47.0, -10.0), (30.0, -16.0)],
        [4.2, 4.8, 4.2, 3.4, 3.0],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=6.2, z_rim_out=6.4, z_floor=4.6),
        n_s=56, n_u=22, name="hy_corset_wing",
    )
    parts.append(mirror_x_union(wing_r))
    # Solid lower scallop base pad + central faceted sapphire teardrop bezel + lower eyelet
    parts.append(_beveled_poly(_regular_poly(28, 28.0, 18.0, cy=-6.0), z_thick=5.2, bevel=1.3, name="hy_corset_pad"))
    parts.append(make_beveled_diamond_bezel_mm(0.0, -4.0, 12.0, 16.0, 8.4, 11.4, 4.6, 6.4, z_base=0.0, z_skirt=3.2, z_ridge=8.4, z_groove=5.6))
    parts.append(make_faceted_diamond_gem_mm(0.0, -4.0, 4.5, 6.2, z_base=4.0, z_girdle=7.0, z_apex=10.4))
    parts.append(make_jump_ring_eyelet(0.0, -28.0, outer_r=4.6, hole_r=2.2, z_base=0.0, z_top=4.2, bevel=0.65, n_seg=32))
    parts.append(mirror_x_union(make_domed_bead_mm(34.0, -4.0, 3.2, 3.2, z_base=0.0, z_foot=3.2, z_peak=7.2, n_ang=22, n_rad=8)))

    flat = clip_flat_back_mm(union_all(parts))
    bridges = [
        (-28.0, -6.0, 14.0, 3.0, 10.0, "x"),
        (28.0, -6.0, 14.0, 3.0, 10.0, "x"),
    ]
    return _wrap_with_clean_bridges(flat, r_horiz=160.0, r_vert=None, bridge_specs=bridges, max_edge_mm=2.2)


def _c019_p01_musical_note_hairpin() -> mf.Manifold:
    """Sculpted eighth-note / wave-flag hairpin with flush rear hair-clip tunnel."""
    stem = _ribbon_from_centerline(
        [(-3.0, -14.0), (-3.0, 6.0), (-3.0, 24.0), (11.0, 17.0), (14.5, 4.0), (7.0, -4.0)],
        [3.4, 3.4, 3.6, 3.8, 3.2, 2.0],
        prof_baroque_keel(z_foot=1.8, z_peak_fn=5.6, sharpness=0.65),
        n_s=56, n_u=20, name="hy_note_stem",
    )
    head = make_domed_bead_mm(-6.0, -15.5, 9.8, 7.6, z_base=0.0, z_foot=2.6, z_peak=6.6, n_ang=28, n_rad=9)
    gem = make_faceted_diamond_gem_mm(-6.0, -15.5, 4.0, 3.2, z_base=3.0, z_girdle=5.8, z_apex=7.6)
    pad = _chamfered_box(16.0, 14.0, 4.8, bevel=0.9, cx=-3.0, cy=-12.0, z0=0.0)
    solid = clip_flat_back(stem + head + gem + pad, z_min=0.0)
    solid = add_flat_brooch_rig_mm(solid, hair_clip_xy=(-3.0, -12.0))
    return _ground_manifold(solid)


def _c019_p02_drapery_wave_clasp() -> mf.Manifold:
    """Scalloped shell-scroll drapery clasp with flush rear magnet & stitch tunnel."""
    rays = [
        _sculpted_petal_drop(16.0 - 1.4 * abs(k), 6.0, z_foot=1.8, z_peak=5.2, n_s=24, n_u=14).rotate([0.0, 0.0, k * 24.0]).translate([0.0, -4.0, 0.0])
        for k in range(-2, 3)
    ]
    pad = _beveled_poly(_regular_poly(20, 16.0, 11.0, cy=-2.0), z_thick=4.6, bevel=1.0, name="hy_drape_pad")
    pearl = make_domed_bead_mm(0.0, -2.0, 5.2, 5.2, z_base=2.0, z_foot=4.2, z_peak=7.0, n_ang=24, n_rad=8)
    solid = clip_flat_back(union_all(rays) + pad + pearl, z_min=0.0)
    solid = apply_magnet_pocket(solid, 0.0, -2.0, dia=6.2, depth=1.9)
    return _ground_manifold(solid)


def _c019_p03_ribbon_finial() -> mf.Manifold:
    """Tapered fluted violin-tailpiece ribbon finial with top eyelet & flush stitch tunnel."""
    pts = np.array([
        [0.0, -18.0], [8.5, -5.0], [9.5, 12.0], [0.0, 15.0], [-9.5, 12.0], [-8.5, -5.0]
    ], dtype=np.float64)
    body = _beveled_poly(pts, z_thick=4.8, bevel=1.1, center_peak_add=0.6, name="hy_finial")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 3.6, 6.2, z_base=2.2, z_girdle=5.0, z_apex=6.8)
    eye = make_jump_ring_eyelet(0.0, 17.5, outer_r=3.8, hole_r=1.8, z_base=0.0, z_top=4.0, bevel=0.55, n_seg=28)
    solid = clip_flat_back(body + gem + eye, z_min=0.0)
    solid = apply_recessed_stitch_tunnel(solid, 0.0, 0.0, bar_width=3.0, bar_thick=1.35, tunnel_w=2.3, tunnel_h=1.45, pocket_len=2.2, axis="y")
    return _ground_manifold(solid)


def _c019_h04_siren_lyre_hair_comb() -> mf.Manifold:
    """Sculpted Amphoreus gilded oceanic lyre-wing rear hairpiece crest."""
    lyre_r = _ribbon_from_centerline(
        [(0.0, -24.0), (18.0, -22.0), (36.0, -6.0), (40.0, 18.0), (26.0, 28.0), (14.0, 20.0)],
        [3.8, 4.4, 4.6, 4.0, 3.2, 2.4],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=6.4, z_rim_out=6.6, z_floor=4.8),
        n_s=64, n_u=22, name="hy_lyre_arm",
    )
    crossbar = _beveled_bar_2d((-34.0, 14.0), (34.0, 14.0), width=5.6, z_thick=5.8, bevel=0.9)
    strings = union_all([_beveled_bar_2d((sx, -18.0), (sx, 14.0), width=2.2, z_thick=5.0, bevel=0.4) for sx in (-12.0, -4.0, 4.0, 12.0)])
    base_pad = _beveled_poly(_regular_poly(24, 24.0, 14.0, cy=-16.0), z_thick=5.6, bevel=1.3, name="hy_lyre_pad")
    gem = make_faceted_diamond_gem_mm(0.0, -14.0, 6.2, 8.6, z_base=3.0, z_girdle=6.8, z_apex=10.2)
    star = make_orthogonal_4pt_star_mm(0.0, 16.0, 9.0, 13.0, 9.0, 3.2, 3.2, z_base=2.2, z_skirt=5.0, z_valley=6.8, z_apex=9.2)
    solid = clip_flat_back_mm(mirror_x_union(lyre_r) + crossbar + strings + base_pad + gem + star)
    solid = add_flat_brooch_rig_mm(solid, hair_clip_xy=(0.0, -16.0), magnets_xy=[(-14.0, -16.0, 8.2), (14.0, -16.0, 8.2)])
    return _ground_manifold(solid)


def _c019_p04_hip_scroll_plaque() -> mf.Manifold:
    """Corset hip wave-scroll filigree plaque with twin rear magnets."""
    w_r = _ribbon_from_centerline(
        [(0.0, 12.0), (14.0, 16.0), (26.0, 6.0), (24.0, -10.0), (10.0, -16.0), (0.0, -12.0)],
        [3.4, 4.0, 3.8, 3.6, 3.4, 3.4],
        prof_baroque_keel(z_foot=2.0, z_peak_fn=6.2, sharpness=0.64),
        n_s=48, n_u=18, name="hy_hip_scr",
    )
    pad = _beveled_poly(_regular_poly(24, 22.0, 14.0), z_thick=4.8, bevel=1.0, name="hy_hip_pad")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.4, 8.2, z_base=2.4, z_girdle=5.8, z_apex=8.4)
    solid = clip_flat_back(mirror_x_union(w_r) + pad + gem, z_min=0.0)
    solid = apply_magnet_pocket(solid, -11.0, 0.0, dia=8.2, depth=1.95)
    solid = apply_magnet_pocket(solid, 11.0, 0.0, dia=8.2, depth=1.95)
    return _ground_manifold(solid)


def _c019_p05_siren_ear_cuff_drop() -> mf.Manifold:
    """Siren pearl & wave-shell shoulder/ear ornament drop with rear magnet."""
    rays = [_sculpted_petal_drop(18.0 - 1.5 * abs(k), 6.2, z_foot=1.8, z_peak=5.2, n_s=24, n_u=14).rotate([0.0, 0.0, k * 22.0]).translate([0.0, 2.0, 0.0]) for k in range(-2, 3)]
    drop = make_domed_bead_mm(0.0, -9.0, 8.5, 11.5, z_base=0.0, z_foot=2.4, z_peak=6.4, n_ang=28, n_rad=9)
    eye = make_jump_ring_eyelet(0.0, 21.0, outer_r=4.0, hole_r=1.9, z_base=0.0, z_top=4.0, bevel=0.6, n_seg=28)
    solid = clip_flat_back(union_all(rays) + drop + eye, z_min=0.0)
    solid = apply_magnet_pocket(solid, 0.0, -7.0, dia=6.2, depth=1.9)
    return _ground_manifold(solid)


def _c019_p06_skirt_hem_medallion() -> mf.Manifold:
    """Aegean scalloped siren-shell & wave skirt hem medallion with twin rear magnets."""
    rays = [_sculpted_petal_drop(28.0 - 1.8 * abs(k), 9.2, z_foot=2.0, z_peak=6.2, n_s=28, n_u=16).rotate([0.0, 0.0, k * 19.0]).translate([0.0, -10.0, 0.0]) for k in range(-3, 4)]
    pad = _beveled_poly(_regular_poly(28, 30.0, 20.0, cy=-4.0), z_thick=5.4, bevel=1.3, name="hy_hem_pad")
    bez = make_beveled_diamond_bezel_mm(0.0, -3.0, 11.0, 14.0, 7.6, 9.8, 4.2, 5.4, z_base=2.0, z_skirt=4.0, z_ridge=7.8, z_groove=5.4)
    gem = make_faceted_diamond_gem_mm(0.0, -3.0, 4.0, 5.2, z_base=3.8, z_girdle=6.4, z_apex=9.2)
    solid = clip_flat_back(union_all(rays) + pad + bez + gem, z_min=0.0)
    solid = apply_magnet_pocket(solid, -15.0, -4.0, dia=8.2, depth=1.95)
    solid = apply_magnet_pocket(solid, 15.0, -4.0, dia=8.2, depth=1.95)
    return _ground_manifold(solid)


def build_c019_spec() -> dict:
    return {
        "code": "C019",
        "slug": "Hysilens",
        "name": "Hysilens (Amphoreus)",
        "palette": ["#D2B46C", "#2A3F6E"],
        "notes": "Canonical Amphoreus oceanic violinist kit with curved Aegean wave-crest tiara, asymmetrical violin-scroll filigree chest brooch, scalloped siren corset medallion & oceanic lyre comb.",
        "parts": [
            {"id": "H01", "slug": "Wave_Crest_Hair_Tiara_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
             "zone": "Head Crown / Tiara", "mount": "3x Pre-slotted MW_66 wig-clip bridges + 6x closed eyelets", "plate_group": "main",
             "builder": _c019_h01_wave_crest_tiara},
            {"id": "H02", "slug": "Violin_Scroll_Filigree_Chest_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": False,
             "zone": "Front Chest / Bodice", "mount": "26mm brooch pin bay + Ø8x2mm magnet pocket + 2x stitch tunnels", "plate_group": "main",
             "builder": _c019_h02_violin_scroll_brooch},
            {"id": "H03", "slug": "Scalloped_Corset_Waist_Medallion_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
             "zone": "Front Corset Waist", "mount": "2x Hidden 14mm underside corset-strap bridges + bottom eyelet", "plate_group": "main",
             "builder": _c019_h03_curved_corset_medallion},
            {"id": "H04", "slug": "Siren_Lyre_Wing_Hair_Comb", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Rear Hairpiece / Updo Comb", "mount": "Flush MW_66 hair-clip tunnel + 2x Ø8x2mm magnet pockets", "plate_group": "main",
             "builder": _c019_h04_siren_lyre_hair_comb},
            {"id": "P01", "slug": "Musical_Note_Hairpin", "qty": 2, "hero": False, "curved": False, "symmetric": False,
             "zone": "Side Hair Accents (L/R)", "mount": "Flush MW_66 rear hair-clip pass-through tunnel", "plate_group": "main",
             "builder": _c019_p01_musical_note_hairpin},
            {"id": "P02", "slug": "Drapery_Wave_Clasp", "qty": 4, "hero": False, "curved": False, "symmetric": True,
             "zone": "Shoulder & Skirt Drapery", "mount": "Flush Ø6x2mm rear magnet pocket", "plate_group": "accent",
             "builder": _c019_p02_drapery_wave_clasp},
            {"id": "P03", "slug": "Ribbon_Tail_Finial", "qty": 4, "hero": False, "curved": False, "symmetric": True,
             "zone": "Hanging Ribbon Ends", "mount": "Top eyelet + flush Z=0 sew-in stitch tunnel", "plate_group": "accent",
             "builder": _c019_p03_ribbon_finial},
            {"id": "P04", "slug": "Corset_Hip_Scroll_Plaque", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Skirt Side Hip Panels (L/R)", "mount": "2x Flush Ø8x2mm rear magnet pockets", "plate_group": "main",
             "builder": _c019_p04_hip_scroll_plaque},
            {"id": "P05", "slug": "Siren_Pearl_Shell_Drop", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Ear / Collar Pearl Drops (L/R)", "mount": "Top eyelet + flush Ø6x2mm rear magnet pocket", "plate_group": "accent",
             "builder": _c019_p05_siren_ear_cuff_drop},
            {"id": "P06", "slug": "Siren_Skirt_Hem_Medallion", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Front & Back Skirt Hem Panels", "mount": "2x Flush Ø8x2mm rear magnet pockets", "plate_group": "main",
             "builder": _c019_p06_skirt_hem_medallion},
        ],
    }


# ===========================================================================
# C020 — HYACINE (Amphoreus)
# ===========================================================================
def _c020_h01_winged_cloud_crown() -> mf.Manifold:
    """Curved angelic winged cloud-crown hairpiece wrapped onto adult head dome."""
    half_w = 72.0
    xs = np.linspace(-half_w, half_w, 17)
    ys = 11.0 * np.cos(0.5 * math.pi * xs / half_w)
    hw_b = 6.0 - 1.1 * np.abs(xs / half_w)
    band = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            np.column_stack([xs, ys - hw_b]),
            np.column_stack([xs, ys + hw_b]),
            prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.2, z_rim_out=5.4, z_floor=4.0),
            n_s=96, n_u=24, z_base=-1.0, name="hc_crown_band",
        )
    )
    parts: list[mf.Manifold] = [band]

    # Twin uplifted multi-feather angel wings sweeping upward from headband (mirrored L/R)
    wing_r_parts: list[mf.Manifold] = []
    feathers = [
        ([(14.0, 12.0), (25.0, 26.0), (39.0, 39.0), (50.0, 44.0)], [3.8, 4.6, 3.8, 1.9]),
        ([(23.0, 10.0), (37.0, 22.0), (53.0, 30.0), (62.0, 31.0)], [3.6, 4.4, 3.6, 1.7]),
        ([(35.0, 8.0), (49.0, 16.0), (62.0, 19.0), (69.0, 15.0)], [3.2, 4.0, 3.2, 1.6]),
    ]
    for idx, (pts, hws) in enumerate(feathers):
        wing_r_parts.append(_ribbon_from_centerline(pts, hws, prof_acanthus_blade(z_foot_L=1.8, z_foot_R=1.8, z_peak_fn=6.0 - 0.25 * idx), n_s=48, n_u=20, name=f"hc_f_{idx}"))
    # Soft cumulus cloud puffs along the wing base!
    for cx_p, cy_p, rad_p in [(18.0, 13.5, 6.4), (27.0, 12.5, 5.6), (35.0, 10.5, 4.8), (48.0, 8.5, 4.0)]:
        wing_r_parts.append(make_domed_bead_mm(cx_p, cy_p, rad_p, rad_p * 0.85, z_base=0.0, z_foot=2.4, z_peak=6.2, n_ang=24, n_rad=8))
    parts.append(mirror_x_union(union_all(wing_r_parts)))

    # Central dawn-star & heart-diamond sky-healer crest
    parts.append(make_orthogonal_4pt_star_mm(0.0, 26.0, 14.5, 22.0, 14.5, 4.8, 4.8, z_base=0.0, z_skirt=2.2, z_valley=5.0, z_apex=8.0))
    parts.append(_beveled_bar_2d((0.0, 9.0), (0.0, 25.0), width=6.0, z_thick=5.2, bevel=0.75))
    parts.append(make_beveled_diamond_bezel_mm(0.0, 13.0, 7.8, 9.6, 5.6, 7.0, 3.0, 3.8, z_base=0.0, z_skirt=2.4, z_ridge=6.8, z_groove=4.4))
    parts.append(make_faceted_diamond_gem_mm(0.0, 13.0, 3.0, 3.8, z_base=3.0, z_girdle=5.6, z_apex=8.0))

    flat = clip_flat_back_mm(union_all(parts))
    bridges = [
        (0.0, 11.0, 10.4, 2.6, 8.0, "y"),
        (-44.0, 6.2, 10.4, 2.6, 8.0, "y"),
        (44.0, 6.2, 10.4, 2.6, 8.0, "y"),
    ]
    return apply_mw99_dome_wrap(flat, r_horiz=80.5, r_vert=135.0, bridges=bridges, max_edge_mm=2.1)


def _c020_h02_winged_medical_key_brooch() -> mf.Manifold:
    """Hyacine's ornate winged medical-key sky-healer chest brooch with lush overlapping feather wings."""
    # Solid stepped inner wing-covert web linking feather roots into a continuous angelic wing silhouette!
    cov_r = _beveled_poly(
        np.array([[8.0, 14.0], [24.0, 22.0], [34.0, 14.0], [28.0, -4.0], [8.0, -6.0]], dtype=np.float64),
        z_thick=5.4, bevel=1.3, name="hc_kw_cov",
    )
    # 4 tightly overlapping lush angel-wing primary feathers (zero spidery gaps!)
    wing_tiers = [
        ([(9.0, 14.0), (22.0, 23.0), (35.0, 25.0), (43.0, 19.0)], [4.8, 5.8, 4.8, 2.2]),
        ([(9.0, 8.5), (23.0, 14.0), (36.0, 14.0), (42.0, 7.5)], [4.6, 5.4, 4.4, 2.0]),
        ([(9.0, 2.5), (22.0, 5.0), (33.0, 3.0), (37.0, -3.5)], [4.2, 4.8, 4.0, 1.9]),
        ([(9.0, -3.0), (19.0, -4.0), (28.0, -9.0), (30.0, -15.5)], [3.8, 4.2, 3.4, 1.7]),
    ]
    w_r = cov_r + union_all([
        _ribbon_from_centerline(pts, hws, prof_acanthus_blade(z_foot_L=2.2, z_foot_R=2.2, z_peak_fn=7.4 - 0.25 * i), n_s=48, n_u=20, name=f"hc_kw_{i}")
        for i, (pts, hws) in enumerate(wing_tiers)
    ])

    # Central healing-key vertical shaft + ornate trefoil key-bit finial + top dawn bow!
    shaft = _beveled_bar_2d((0.0, -34.0), (0.0, 26.0), width=7.2, z_thick=6.2, bevel=1.1)
    bit_r = _beveled_bar_2d((0.0, -24.0), (12.0, -24.0), width=4.8, z_thick=5.6, bevel=0.8) + _beveled_bar_2d((0.0, -31.0), (9.5, -31.0), width=4.4, z_thick=5.4, bevel=0.75)
    hub = _beveled_poly(_regular_poly(24, 16.5, 18.0, cy=8.0), z_thick=6.2, bevel=1.4, name="hc_key_hub")
    cross_v = _chamfered_box(5.8, 20.0, 7.6, bevel=0.85, cx=0.0, cy=8.0, z0=2.0)
    cross_h = _chamfered_box(20.0, 5.8, 7.6, bevel=0.85, cx=0.0, cy=8.0, z0=2.0)
    gem = make_faceted_diamond_gem_mm(0.0, 8.0, 4.8, 6.2, z_base=4.2, z_girdle=7.6, z_apex=10.6)
    crown = make_orthogonal_4pt_star_mm(0.0, 29.0, 8.5, 11.5, 7.5, 3.0, 3.0, z_base=0.0, z_skirt=2.4, z_valley=5.6, z_apex=8.2)
    bot_drop = make_jump_ring_eyelet(0.0, -38.0, outer_r=4.4, hole_r=2.1, z_base=0.0, z_top=4.2, bevel=0.65, n_seg=32)

    solid = clip_flat_back_mm(mirror_x_union(w_r + bit_r) + shaft + hub + cross_v + cross_h + gem + crown + bot_drop)
    solid = add_flat_brooch_rig_mm(
        solid,
        brooch_xy=(0.0, 6.0), brooch_len=26.0, brooch_axis="x",
        magnets_xy=[(0.0, 8.0, 8.2)],
        stitches_xy=[(0.0, -12.0), (0.0, 20.0)],
    )
    return _ground_manifold(solid)


def _c020_h03_scalloped_collar_bow_clasp() -> mf.Manifold:
    """Scalloped capelet collar bow clasp with pleated loops, dawn star & twin ribbon eyelets."""
    loop_r = _ribbon_from_centerline(
        [(4.0, 4.0), (18.0, 17.0), (35.0, 16.0), (38.0, 0.0), (33.0, -14.0), (16.0, -11.0), (4.0, -3.0)],
        [5.2, 6.8, 7.2, 6.8, 6.4, 5.8, 5.0],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=6.2, z_rim_out=6.4, z_floor=4.6),
        n_s=68, n_u=24, name="hc_bow_loop",
    )
    # Scalloped pearl lace trim along outer bow edge
    scallops_r = union_all([
        make_domed_bead_mm(px, py, 3.0, 3.0, z_base=0.0, z_foot=2.6, z_peak=6.0, n_ang=20, n_rad=7)
        for (px, py) in [(24.0, 19.5), (35.5, 14.0), (39.5, 0.0), (34.5, -14.0), (22.0, -14.0)]
    ])
    eye_r = make_jump_ring_eyelet(17.5, -21.0, outer_r=4.2, hole_r=2.0, z_base=0.0, z_top=4.0, bevel=0.6, n_seg=30)

    # Central dawn-star medallion over faceted gem
    pad = _beveled_poly(_regular_poly(24, 15.5, 16.5), z_thick=5.8, bevel=1.3, name="hc_bow_pad")
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 12.5, 14.5, 14.5, 4.4, 4.4, z_base=2.2, z_skirt=4.4, z_valley=6.4, z_apex=8.8)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.2, 5.2, z_base=4.2, z_girdle=7.4, z_apex=10.2)

    solid = clip_flat_back_mm(mirror_x_union(loop_r + scallops_r + eye_r) + pad + star + gem)
    solid = add_flat_brooch_rig_mm(
        solid,
        brooch_xy=(0.0, 0.0), brooch_len=26.0, brooch_axis="x",
        magnets_xy=[(0.0, 0.0, 8.2)],
        stitches_xy=[(-18.0, 0.0), (18.0, 0.0)],
    )
    return _ground_manifold(solid)


def _c020_p01_star_lapel_pin() -> mf.Manifold:
    """4-point dawn-star lapel pin nested in a beaded halo ring."""
    ang = np.linspace(0.0, 2.0 * math.pi, 36, endpoint=False)
    ro = np.column_stack([14.5 * np.cos(ang), 14.5 * np.sin(ang)])
    ri = np.column_stack([10.5 * np.cos(ang), 10.5 * np.sin(ang)])
    ring = make_beveled_frame_ring(ro, 0.5 * (ro + ri), ri, z_base=0.0, z_outer_lip=2.0, z_ridge=4.8, z_inner_lip=2.0, name="hc_pin_ring")
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 14.8, 15.8, 15.8, 4.8, 4.8, z_base=0.0, z_skirt=2.2, z_valley=4.8, z_apex=7.2)
    gem = make_domed_bead_mm(0.0, 0.0, 3.4, 3.4, z_base=3.0, z_foot=5.4, z_peak=7.6, n_ang=20, n_rad=7)
    solid = clip_flat_back(ring + star + gem, z_min=0.0)
    solid = apply_magnet_pocket(solid, 0.0, 0.0, dia=6.2, depth=1.9)
    return _ground_manifold(solid)


def _c020_p02_cuff_clasp() -> mf.Manifold:
    """Miniature winged cloud-scroll sleeve cuff clasp with flush stitch tunnel."""
    wing_r = _ribbon_from_centerline(
        [(3.0, 0.0), (11.0, 6.5), (19.0, 5.0), (17.0, -4.5), (9.0, -6.0)],
        [3.4, 4.2, 3.6, 3.2, 3.0],
        prof_acanthus_blade(z_foot_L=1.8, z_foot_R=1.8, z_peak_fn=5.2),
        n_s=40, n_u=16, name="hc_cuff_w",
    )
    pad = _beveled_poly(_regular_poly(20, 10.0, 9.5), z_thick=4.6, bevel=0.9, name="hc_cuff_pad")
    pearl = make_domed_bead_mm(0.0, 0.0, 4.6, 4.6, z_base=2.0, z_foot=4.2, z_peak=6.8, n_ang=22, n_rad=8)
    solid = clip_flat_back(mirror_x_union(wing_r) + pad + pearl, z_min=0.0)
    solid = apply_recessed_stitch_tunnel(solid, 0.0, 0.0, bar_width=3.0, bar_thick=1.35, tunnel_w=2.3, tunnel_h=1.45, pocket_len=2.2, axis="x")
    return _ground_manifold(solid)


def _c020_p03_ribbon_bell_drop() -> mf.Manifold:
    """Hyacine capelet miniature golden angel-bell drop with top eyelet & rear magnet."""
    bell = make_domed_bead_mm(0.0, 1.0, 9.5, 10.5, z_base=0.0, z_foot=2.4, z_peak=6.4, n_ang=32, n_rad=10)
    rim = _beveled_poly(
        np.array([[-10.2, -9.5], [-4.5, -12.0], [0.0, -9.5], [4.5, -12.0], [10.2, -9.5], [9.0, -1.0], [-9.0, -1.0]], dtype=np.float64),
        z_thick=5.0, bevel=0.9, name="hc_bell_rim",
    )
    clapper = make_domed_bead_mm(0.0, -12.2, 2.8, 2.8, z_base=0.0, z_foot=2.2, z_peak=4.8, n_ang=20, n_rad=7)
    eye = make_jump_ring_eyelet(0.0, 13.5, outer_r=3.8, hole_r=1.8, z_base=0.0, z_top=3.8, bevel=0.55, n_seg=28)
    solid = clip_flat_back(bell + rim + clapper + eye, z_min=0.0)
    solid = apply_magnet_pocket(solid, 0.0, 0.0, dia=6.2, depth=1.9)
    return _ground_manifold(solid)


def _c020_h04_pegasus_wing_waist_buckle() -> mf.Manifold:
    """Sky-healer lush feathered Pegasus-wing waist buckle cradling an 8-point healing star."""
    # Continuous feathered wing covert backing + 4 tightly layered primary plumes (zero claw gaps!)
    cov_r = _beveled_poly(
        np.array([[10.0, 14.0], [32.0, 21.0], [42.0, 8.0], [34.0, -14.0], [10.0, -12.0]], dtype=np.float64),
        z_thick=5.4, bevel=1.3, name="hc_wb_cov",
    )
    plumes = [
        ([(12.0, 12.0), (26.0, 20.0), (41.0, 20.0), (48.0, 13.0)], [4.8, 5.6, 4.6, 2.2]),
        ([(12.0, 4.5), (27.0, 9.0), (42.0, 7.5), (46.0, 0.5)], [4.6, 5.4, 4.4, 2.0]),
        ([(12.0, -3.0), (26.0, -1.5), (38.0, -4.5), (41.0, -11.0)], [4.2, 4.8, 3.8, 1.8]),
        ([(12.0, -9.5), (23.0, -10.5), (32.0, -15.5), (34.0, -21.0)], [3.8, 4.2, 3.4, 1.7]),
    ]
    w_r = cov_r + union_all([
        _ribbon_from_centerline(pts, hws, prof_acanthus_blade(z_foot_L=2.2, z_foot_R=2.2, z_peak_fn=7.4 - 0.22 * i), n_s=48, n_u=20, name=f"hc_wb_{i}")
        for i, (pts, hws) in enumerate(plumes)
    ])
    pad = _beveled_poly(_regular_poly(28, 22.0, 24.0), z_thick=6.2, bevel=1.4, name="hc_wb_pad")
    star = make_radial_star_mm(0.0, 0.0, 8, 18.5, 13.0, 6.5, z_base=2.4, z_skirt=4.8, z_valley=7.0, z_apex=10.0)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.2, 6.6, z_base=4.2, z_girdle=7.8, z_apex=11.0)
    solid = clip_flat_back_mm(mirror_x_union(w_r) + pad + star + gem)
    solid = add_flat_brooch_rig_mm(solid, brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(0.0, 15.0), (0.0, -15.0)])
    return _ground_manifold(solid)


def _c020_p04_capelet_hem_star_plaque() -> mf.Manifold:
    """Scalloped dawn-star capelet hem plaque with twin rear magnets."""
    pts = _regular_poly(8, 22.0, 18.0, phase_deg=22.5)
    base = _beveled_poly(pts, z_thick=5.0, bevel=1.2, name="hc_hem_base")
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 14.0, 12.5, 12.5, 4.4, 4.4, z_base=2.2, z_skirt=4.4, z_valley=5.8, z_apex=7.8)
    solid = clip_flat_back(base + star, z_min=0.0)
    solid = apply_magnet_pocket(solid, -10.0, 0.0, dia=6.2, depth=1.9)
    solid = apply_magnet_pocket(solid, 10.0, 0.0, dia=6.2, depth=1.9)
    return _ground_manifold(solid)


def _c020_p05_twintail_ribbon_clip() -> mf.Manifold:
    """Cloud-bow twin-tail ribbon clip with flush rear hair-clip tunnel."""
    b_r = _ribbon_from_centerline(
        [(3.0, 0.0), (14.0, 11.0), (25.0, 7.0), (23.0, -7.0), (12.0, -10.0), (3.0, 0.0)],
        [3.8, 5.0, 4.6, 4.4, 4.4, 3.8], prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.4, z_rim_out=5.6, z_floor=4.1),
        n_s=48, n_u=20, name="hc_tt_bow",
    )
    pad = _chamfered_box(22.0, 15.0, 4.8, bevel=1.0, cx=0.0, cy=0.0, z0=0.0)
    gem = make_domed_bead_mm(0.0, 0.0, 5.2, 5.2, z_base=2.0, z_foot=4.6, z_peak=7.2, n_ang=24, n_rad=8)
    solid = clip_flat_back(mirror_x_union(b_r) + pad + gem, z_min=0.0)
    solid = add_flat_brooch_rig_mm(solid, hair_clip_xy=(0.0, 0.0))
    return _ground_manifold(solid)


def _c020_p06_capelet_back_clasp() -> mf.Manifold:
    """Sky-priestess winged cloud-frame capelet back clasp with twin rear magnets."""
    w_r = _ribbon_from_centerline(
        [(8.0, 12.0), (22.0, 20.0), (35.0, 12.0), (32.0, -8.0), (16.0, -16.0)],
        [3.6, 4.4, 3.8, 3.4, 3.0], prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=6.8),
        n_s=48, n_u=18, name="hc_bk_w",
    )
    pad = _beveled_poly(_regular_poly(24, 24.0, 20.0), z_thick=5.4, bevel=1.3, name="hc_bk_pad")
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 16.0, 17.5, 17.5, 5.2, 5.2, z_base=2.2, z_skirt=4.6, z_valley=6.4, z_apex=9.0)
    solid = clip_flat_back(mirror_x_union(w_r) + pad + star, z_min=0.0)
    solid = apply_magnet_pocket(solid, -14.0, 0.0, dia=8.2, depth=1.95)
    solid = apply_magnet_pocket(solid, 14.0, 0.0, dia=8.2, depth=1.95)
    return _ground_manifold(solid)


def build_c020_spec() -> dict:
    return {
        "code": "C020",
        "slug": "Hyacine",
        "name": "Hyacine (Amphoreus)",
        "palette": ["#E2C170", "#E8A2B8"],
        "notes": "Canonical Amphoreus sky-healer kit with curved winged cloud-crown tiara, winged medical-key chest brooch, scalloped collar bow clasp, Pegasus-wing waist buckle & capelet bell drops.",
        "parts": [
            {"id": "H01", "slug": "Winged_Cloud_Crown_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
             "zone": "Head Crown / Hairpiece", "mount": "3x Pre-slotted MW_66 wig-clip bridges + 6x closed eyelets", "plate_group": "main",
             "builder": _c020_h01_winged_cloud_crown},
            {"id": "H02", "slug": "Winged_Medical_Key_Chest_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Center Chest / Capelet", "mount": "26mm brooch pin bay + Ø8x2mm magnet pocket + 2x stitch tunnels", "plate_group": "main",
             "builder": _c020_h02_winged_medical_key_brooch},
            {"id": "H03", "slug": "Scalloped_Collar_Bow_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Collar Bow Centerpiece", "mount": "26mm brooch pin bay + Ø8x2mm magnet + 2x stitch tunnels", "plate_group": "accent",
             "builder": _c020_h03_scalloped_collar_bow_clasp},
            {"id": "H04", "slug": "Pegasus_Wing_Waist_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Front Waist Sash", "mount": "28mm brooch pin bay + Ø8x2mm magnet + 2x stitch tunnels", "plate_group": "main",
             "builder": _c020_h04_pegasus_wing_waist_buckle},
            {"id": "P01", "slug": "Dawn_Star_Lapel_Pin", "qty": 4, "hero": False, "curved": False, "symmetric": True,
             "zone": "Capelet Lapels & Hem", "mount": "Flush Ø6x2mm rear magnet pocket", "plate_group": "main",
             "builder": _c020_p01_star_lapel_pin},
            {"id": "P02", "slug": "Winged_Cuff_Clasp", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Sleeve Cuffs (L/R)", "mount": "Flush Z=0 sew-in stitch tunnel", "plate_group": "main",
             "builder": _c020_p02_cuff_clasp},
            {"id": "P03", "slug": "Capelet_Bell_Drop", "qty": 4, "hero": False, "curved": False, "symmetric": True,
             "zone": "Capelet Corner Ribbons", "mount": "Top eyelet + flush Ø6x2mm rear magnet pocket", "plate_group": "main",
             "builder": _c020_p03_ribbon_bell_drop},
            {"id": "P04", "slug": "Capelet_Hem_Star_Plaque", "qty": 4, "hero": False, "curved": False, "symmetric": True,
             "zone": "Skirt & Capelet Hem Trim", "mount": "2x Flush Ø6x2mm rear magnet pockets", "plate_group": "accent",
             "builder": _c020_p04_capelet_hem_star_plaque},
            {"id": "P05", "slug": "Twintail_Cloud_Ribbon_Clip", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Twin-Tail Hair Clips (L/R)", "mount": "Flush MW_66 rear hair-clip pass-through tunnel", "plate_group": "accent",
             "builder": _c020_p05_twintail_ribbon_clip},
            {"id": "P06", "slug": "Capelet_Back_Cloud_Clasp", "qty": 1, "hero": False, "curved": False, "symmetric": True,
             "zone": "Rear Capelet Collar Anchor", "mount": "2x Flush Ø8x2mm rear magnet pockets", "plate_group": "main",
             "builder": _c020_p06_capelet_back_clasp},
        ],
    }


# ===========================================================================
# C021 — CYRENE (Amphoreus)
# ===========================================================================
def _c021_h01_crescent_star_crown() -> mf.Manifold:
    """Curved 3-tier lunar crescent-star crown built via `build_crescent_moon_tiara`."""
    return build_crescent_moon_tiara(
        arc_w_mm=144.0,
        crescent_dia_mm=48.0,
        n_tiers=3,
        r_horiz=80.5,
        with_rig=True,
    )


def _c021_h02_ceremonial_lunar_cloak_clasp() -> mf.Manifold:
    """Cyrene's dramatic asymmetrical sweeping comet-tail & 4-pt blue star cloak clasp (from DokiDoki-SR flat-lay!)."""
    # 5 sweeping golden C^2 comet tendrils radiating dramatically from the central star hub!
    tendrils = [
        ([(0.0, 4.0), (14.0, 18.0), (26.0, 32.0), (34.0, 40.0)], [4.2, 4.8, 3.2, 1.3]),
        ([(2.0, 0.0), (20.0, 2.0), (36.0, -8.0), (42.0, -24.0)], [4.4, 5.0, 3.6, 1.4]),
        ([(0.0, -4.0), (10.0, -22.0), (18.0, -38.0), (22.0, -48.0)], [4.2, 4.6, 3.2, 1.3]),
        ([(-2.0, -2.0), (-16.0, -14.0), (-26.0, -30.0), (-28.0, -42.0)], [4.0, 4.4, 3.0, 1.3]),
        ([(-4.0, 4.0), (-20.0, 14.0), (-34.0, 12.0), (-38.0, 2.0)], [4.0, 4.4, 3.0, 1.3]),
    ]
    arms = [
        _ribbon_from_centerline(pts, hws, prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=7.6 - 0.25 * i), n_s=52, n_u=20, name=f"cy_arm_{i}")
        for i, (pts, hws) in enumerate(tendrils)
    ]
    # Secondary inner curling lunar crescent cradling the star
    c_arc = _ribbon_from_centerline(
        [(-16.0, 22.0), (-2.0, 24.0), (14.0, 14.0), (18.0, -4.0), (6.0, -18.0)],
        [2.2, 3.6, 4.2, 3.6, 2.2],
        prof_baroque_keel(z_foot=2.2, z_peak_fn=7.4, sharpness=0.68),
        n_s=48, n_u=20, name="cy_inner_cresc",
    )
    # Solid central star base pad + razor-sharp concave 4-point astral crystal bezel!
    pad = _beveled_poly(_regular_poly(24, 17.5), z_thick=5.6, bevel=1.2, name="cy_clasp_pad")
    star_frame = make_orthogonal_4pt_star_mm(0.0, 0.0, 20.0, 24.0, 24.0, 7.6, 7.6, z_base=0.0, z_skirt=3.2, z_valley=6.8, z_apex=9.2)
    star_gem = make_orthogonal_4pt_star_mm(0.0, 0.0, 13.5, 16.5, 16.5, 4.8, 4.8, z_base=3.8, z_skirt=6.6, z_valley=8.4, z_apex=11.4)
    # Accented orbital pearl stars tucked near tendrils
    beads = union_all([
        make_domed_bead_mm(px, py, 2.6, 2.6, z_base=0.0, z_foot=3.0, z_peak=6.6, n_ang=20, n_rad=7)
        for (px, py) in [(18.5, 23.0), (28.0, -2.5), (-24.0, 13.5), (-18.0, -17.0)]
    ])

    solid = clip_flat_back_mm(union_all(arms) + c_arc + pad + star_frame + star_gem + beads)
    solid = add_flat_brooch_rig_mm(
        solid,
        brooch_xy=(0.0, 0.0), brooch_len=26.0, brooch_axis="x",
        magnets_xy=[(0.0, 0.0, 8.2)],
        stitches_xy=[(0.0, 12.0), (0.0, -12.0)],
    )
    return _ground_manifold(solid)


def _c021_h03_star_diamond_waist_medallion() -> mf.Manifold:
    """Faceted concave-sided 4-point star-diamond waist medallion (from Cyrene's DokiDoki-SR flat-lay!)."""
    # Concave-sided baroque astral diamond plaque!
    pts = []
    for k in range(4):
        a0 = math.radians(90.0 + k * 90.0)
        a1 = math.radians(90.0 + (k + 1) * 90.0)
        p0 = np.array([33.0 * math.cos(a0), 38.0 * math.sin(a0)])
        p1 = np.array([33.0 * math.cos(a1), 38.0 * math.sin(a1)])
        amid = 0.5 * (a0 + a1)
        pmid = np.array([17.5 * math.cos(amid), 20.5 * math.sin(amid)])
        for t in np.linspace(0.0, 1.0, 9, endpoint=False):
            # Quadratic Bezier concave arc from p0 -> pmid -> p1
            pt = ((1.0 - t) ** 2) * p0 + 2.0 * (1.0 - t) * t * pmid + (t ** 2) * p1
            pts.append(pt)
    outer = _ensure_ccw(np.asarray(pts, dtype=np.float64))
    plaque = _beveled_poly(outer, z_thick=6.2, bevel=1.5, bot_bevel=0.35, name="cy_waist_plaque")
    bay = _beveled_poly(_offset_polygon_inward(outer, 5.4), z_thick=2.2, bevel=0.5, z_base=4.5, bot_bevel=0.0, name="cy_waist_bay")

    # Proud central 4-point faceted sapphire star + diamond bezel + corner pearls
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 21.5, 25.5, 25.5, 7.6, 7.6, z_base=3.2, z_skirt=5.0, z_valley=7.2, z_apex=10.6)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.2, 7.8, z_base=4.5, z_girdle=8.4, z_apex=11.8)
    pearls = union_all([
        make_domed_bead_mm(px, py, 2.8, 2.8, z_base=2.0, z_foot=5.4, z_peak=8.0, n_ang=20, n_rad=7)
        for (px, py) in [(0.0, 31.0), (0.0, -31.0), (26.5, 0.0), (-26.5, 0.0)]
    ])
    eye_t = make_jump_ring_eyelet(0.0, 41.5, outer_r=4.6, hole_r=2.2, z_base=0.0, z_top=4.6, bevel=0.7, n_seg=32)
    eye_b = make_jump_ring_eyelet(0.0, -41.5, outer_r=4.6, hole_r=2.2, z_base=0.0, z_top=4.6, bevel=0.7, n_seg=32)

    solid = clip_flat_back_mm((plaque - bay) + star + gem + pearls + eye_t + eye_b)
    solid = add_flat_brooch_rig_mm(
        solid,
        brooch_xy=(0.0, 0.0), brooch_len=26.0, brooch_axis="x",
        magnets_xy=[(0.0, 0.0, 8.2)],
        stitches_xy=[(0.0, 14.0), (0.0, -14.0)],
    )
    return _ground_manifold(solid)


def _c021_p01_diamond_trim_stud() -> mf.Manifold:
    """Circular 4-point astral starburst button stud (from Cyrene's DokiDoki-SR flat-lay!)."""
    disc = _beveled_poly(_regular_poly(36, 12.2), z_thick=4.6, bevel=1.0, name="cy_btn_disc")
    bay = mf.Manifold.cylinder(1.6, 8.8, 9.5, circular_segments=32).translate([0.0, 0.0, 3.4])
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 9.8, 9.8, 9.8, 3.0, 3.0, z_base=2.6, z_skirt=3.8, z_valley=5.0, z_apex=6.8)
    solid = clip_flat_back((disc - bay) + star, z_min=0.0)
    solid = apply_recessed_stitch_tunnel(solid, 0.0, 0.0, bar_width=3.0, bar_thick=1.35, tunnel_w=2.3, tunnel_h=1.45, pocket_len=2.2, axis="x")
    return _ground_manifold(solid)


def _c021_p02_lunar_leaf_hairpin() -> mf.Manifold:
    """Sculpted golden feather-leaf sprig hairpin (from Cyrene's DokiDoki-SR flat-lay!)."""
    main_leaf = build_laurel_leaf_blade(length_mm=48.0, width_mm=16.5, z_peak=5.6).translate([0.0, -20.0, 0.0])
    side_l = build_laurel_leaf_blade(length_mm=24.0, width_mm=10.0, z_peak=4.8).rotate([0.0, 0.0, 28.0]).translate([-3.0, -10.0, 0.0])
    side_r = build_laurel_leaf_blade(length_mm=20.0, width_mm=9.2, z_peak=4.8).rotate([0.0, 0.0, -32.0]).translate([3.0, -14.0, 0.0])
    pad = _chamfered_box(15.0, 16.0, 4.6, bevel=0.8, cx=0.0, cy=-4.0, z0=0.0)
    star = make_orthogonal_4pt_star_mm(0.0, -10.0, 5.4, 6.4, 6.4, 2.0, 2.0, z_base=2.2, z_skirt=4.2, z_valley=5.6, z_apex=7.2)
    solid = clip_flat_back(main_leaf + side_l + side_r + pad + star, z_min=0.0)
    solid = add_flat_brooch_rig_mm(solid, hair_clip_xy=(0.0, -4.0))
    return _ground_manifold(solid)


def _c021_p03_astral_cord_finial() -> mf.Manifold:
    """Faceted diamond-cap astral cord finial with top eyelet & flush stitch tunnel."""
    body = _beveled_poly(
        np.array([[0.0, -17.0], [7.8, -3.0], [8.2, 10.0], [0.0, 14.0], [-8.2, 10.0], [-7.8, -3.0]], dtype=np.float64),
        z_thick=4.8, bevel=1.2, center_peak_add=0.7, name="cy_finial",
    )
    cap = _chamfered_box(17.5, 4.4, 5.4, bevel=0.75, cx=0.0, cy=9.0, z0=0.0)
    eye = make_jump_ring_eyelet(0.0, 16.0, outer_r=3.6, hole_r=1.7, z_base=0.0, z_top=4.0, bevel=0.55, n_seg=28)
    solid = clip_flat_back(body + cap + eye, z_min=0.0)
    solid = apply_recessed_stitch_tunnel(solid, 0.0, -1.0, bar_width=2.8, bar_thick=1.35, tunnel_w=2.2, tunnel_h=1.45, pocket_len=2.1, axis="y")
    return _ground_manifold(solid)


def _c021_h04_astral_shoulder_crest() -> mf.Manifold:
    """Cyrene curved openwork crescent-moon & 8-ray celestial astrolabe shoulder fibula (~108x112 mm)."""
    parts: list[mf.Manifold] = []
    # 1. Large openwork stepped outer circular armillary astrolabe degree ring (R = 42.0..50.5 mm!)
    ang64 = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
    ro = np.column_stack([50.5 * np.cos(ang64), 50.5 * np.sin(ang64)])
    ri = np.column_stack([42.0 * np.cos(ang64), 42.0 * np.sin(ang64)])
    ring_out = make_beveled_frame_ring(ro, 0.5 * (ro + ri), ri, z_base=0.0, z_outer_lip=2.6, z_ridge=7.2, z_inner_lip=2.6, name="cy_astro_out")
    parts.append(ring_out)

    # 16 fine astronomical astrolabe degree ticks + 4 dramatic tilted cardinal horizon spires!
    for k in range(16):
        deg = k * 22.5
        rad = math.radians(deg)
        ca, sa = math.cos(rad), math.sin(rad)
        if k % 4 == 1:
            parts.append(_faceted_radial_spike(42.5, 59.5, deg, base_half_w=5.2, z_thick=5.8, z_peak=8.2))
        else:
            parts.append(make_domed_bead_mm(46.2 * ca, 46.2 * sa, 2.2, 2.2, z_base=2.6, z_foot=6.0, z_peak=8.2, n_ang=18, n_rad=6))

    # 2. Slender diagonal ecliptic armillary spokes (true openwork sky cutouts inside!)
    parts.append(_beveled_bar_2d((-46.5, -19.0), (46.5, 19.0), width=5.6, z_thick=5.8, bevel=0.85))
    parts.append(_beveled_bar_2d((-19.0, 46.5), (19.0, -46.5), width=5.2, z_thick=5.6, bevel=0.8))

    # 3. Sculpted eccentric layered C^2 crescent moon sweeping generously around the lower-left interior arc!
    ang_m = np.linspace(math.radians(-122.0), math.radians(122.0), 17)
    c_pts, c_hw = [], []
    for a in ang_m:
        s = abs(a) / math.radians(122.0)
        th = math.radians(215.0) + a
        c_pts.append((30.0 * math.cos(th), 30.0 * math.sin(th)))
        c_hw.append(6.8 * (1.0 - 0.76 * (s ** 1.45)) + 1.05)
    crescent = _ribbon_from_centerline(
        c_pts, c_hw,
        prof_baroque_keel(z_foot=2.4, z_peak_fn=lambda s: 6.4 + 3.0 * math.sin(s * math.pi), sharpness=0.72),
        n_s=68, n_u=22, z_base=0.0, name="cy_astro_cresc",
    )
    parts.append(crescent)

    # 4. Openwork offset 8-ray faceted celestial compass starburst & sapphire gem (no heavy flat backing disc!)
    star8 = make_radial_star_mm(5.5, 3.5, 8, 27.0, 17.5, 8.6, z_base=0.0, z_skirt=4.8, z_valley=7.2, z_apex=11.0, phase_deg=90.0)
    gem = make_faceted_diamond_gem_mm(5.5, 3.5, 5.6, 7.4, z_base=4.5, z_girdle=8.6, z_apex=12.4)
    # Top planetary orb finial + lower chain-drop eyelet
    orb_t = make_domed_bead_mm(0.0, 54.0, 6.0, 6.0, z_base=0.0, z_foot=3.2, z_peak=8.6, n_ang=26, n_rad=9)
    eye_b = make_jump_ring_eyelet(0.0, -54.0, outer_r=4.8, hole_r=2.3, z_base=0.0, z_top=4.6, bevel=0.7, n_seg=32)
    parts.extend([star8, gem, orb_t, eye_b])

    flat = clip_flat_back_mm(union_all(parts))
    # Ergonomic deltoid shoulder dome wrap + 2 hidden underside shoulder-ribbon bridges behind solid outer ring!
    bridges = [
        (-46.0, 0.0, 11.5, 2.8, 7.2, "x"),
        (46.0, 0.0, 11.5, 2.8, 7.2, "x"),
    ]
    return _wrap_with_clean_bridges(flat, r_horiz=90.0, r_vert=140.0, bridge_specs=bridges, max_edge_mm=2.0)


def _c021_p04_sleeve_eclipse_buckle() -> mf.Manifold:
    """Astral sleeve eclipse buckle with twin beveled strap slots & 4-pt star."""
    base = _chamfered_box(48.0, 32.0, 5.8, bevel=1.3, cx=0.0, cy=0.0, z0=0.0)
    s_l = _beveled_slot_cutter(5.6, 20.0, 0.0, 5.8, flare=0.75, cx=-15.5, cy=0.0)
    s_r = _beveled_slot_cutter(5.6, 20.0, 0.0, 5.8, flare=0.75, cx=15.5, cy=0.0)
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 10.0, 12.0, 12.0, 3.6, 3.6, z_base=2.4, z_skirt=4.8, z_valley=6.4, z_apex=8.4)
    solid = clip_flat_back((base - (s_l + s_r)) + star, z_min=0.0)
    return _ground_manifold(solid)


def _c021_p05_hem_crescent_plaque() -> mf.Manifold:
    """Lunar crescent & diamond coat hem plaque with rear magnet pocket."""
    pts = _regular_poly(6, 20.0, 17.5, phase_deg=0.0)
    base = _beveled_poly(pts, z_thick=5.0, bevel=1.2, name="cy_hem_base")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.8, 9.2, z_base=2.2, z_girdle=5.4, z_apex=7.8)
    beads = mirror_x_union(make_domed_bead_mm(13.0, 0.0, 2.4, 2.4, z_base=2.0, z_foot=4.6, z_peak=6.4, n_ang=18, n_rad=6))
    solid = clip_flat_back(base + gem + beads, z_min=0.0)
    solid = apply_magnet_pocket(solid, 0.0, 0.0, dia=8.2, depth=1.95)
    return _ground_manifold(solid)


def _c021_p06_lunar_belt_buckle() -> mf.Manifold:
    """Amphoreus star-diamond ceremonial belt & sash buckle with beveled strap slots."""
    base = _beveled_poly(
        np.array([[-34.0, -22.0], [34.0, -22.0], [38.0, 0.0], [34.0, 22.0], [-34.0, 22.0], [-38.0, 0.0]], dtype=np.float64),
        z_thick=6.2, bevel=1.4, name="cy_belt_buck",
    )
    s_l = _beveled_slot_cutter(6.4, 28.0, 0.0, 6.2, flare=0.8, cx=-22.5, cy=0.0)
    s_r = _beveled_slot_cutter(6.4, 28.0, 0.0, 6.2, flare=0.8, cx=22.5, cy=0.0)
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 14.5, 18.0, 18.0, 4.8, 4.8, z_base=2.4, z_skirt=5.2, z_valley=7.0, z_apex=9.6)
    beads = union_all([make_domed_bead_mm(sx * 30.0, sy * 15.0, 2.2, 2.2, z_base=2.0, z_foot=5.4, z_peak=7.2, n_ang=16, n_rad=6) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])
    solid = clip_flat_back((base - (s_l + s_r)) + star + beads, z_min=0.0)
    return _ground_manifold(solid)


def build_c021_spec() -> dict:
    return {
        "code": "C021",
        "slug": "Cyrene",
        "name": "Cyrene (Amphoreus)",
        "palette": ["#DCC278", "#5064B8"],
        "notes": "Canonical Amphoreus kit featuring 3-tier curved crescent-star crown (`build_crescent_moon_tiara`), asymmetrical comet-tail ceremonial cloak clasp, faceted star-diamond waist medallion & curved openwork lunar astrolabe shoulder fibula.",
        "parts": [
            {"id": "H01", "slug": "Crescent_Star_Crown_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
             "zone": "Head / Lunar Crown", "mount": "3x Pre-slotted MW_66 wig-clip bridges + 6x closed eyelets", "plate_group": "main",
             "builder": _c021_h01_crescent_star_crown},
            {"id": "H02", "slug": "Ceremonial_Lunar_Cloak_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": False,
             "zone": "Front Cloak Collar Clasp", "mount": "26mm brooch pin bay + Ø8x2mm magnet pocket + 2x stitch tunnels", "plate_group": "main",
             "builder": _c021_h02_ceremonial_lunar_cloak_clasp},
            {"id": "H03", "slug": "Star_Diamond_Waist_Medallion", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Waist Sash Center", "mount": "Top/bottom eyelets + 26mm brooch bay + Ø8x2mm magnet", "plate_group": "accent",
             "builder": _c021_h03_star_diamond_waist_medallion},
            {"id": "H04", "slug": "Lunar_Astrolabe_Shoulder_Fibula_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": False,
             "zone": "Left Shoulder Cloak Fibula", "mount": "2x Hidden underside shoulder-strap bridges + lower drop eyelet", "plate_group": "main",
             "builder": _c021_h04_astral_shoulder_crest},
            {"id": "P01", "slug": "Astral_Diamond_Trim_Stud", "qty": 6, "hero": False, "curved": False, "symmetric": True,
             "zone": "Coat Placket & Cuff Buttons", "mount": "Flush Z=0 sew-in stitch tunnel", "plate_group": "main",
             "builder": _c021_p01_diamond_trim_stud},
            {"id": "P02", "slug": "Lunar_Leaf_Hairpin", "qty": 2, "hero": False, "curved": False, "symmetric": False,
             "zone": "Side Hair Clips (L/R)", "mount": "Flush MW_66 rear hair-clip pass-through tunnel", "plate_group": "main",
             "builder": _c021_p02_lunar_leaf_hairpin},
            {"id": "P03", "slug": "Astral_Cord_Finial", "qty": 4, "hero": False, "curved": False, "symmetric": True,
             "zone": "Waist & Sleeve Cord Aglets", "mount": "Top eyelet + flush Z=0 sew-in stitch tunnel", "plate_group": "accent",
             "builder": _c021_p03_astral_cord_finial},
            {"id": "P04", "slug": "Sleeve_Eclipse_Buckle", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Wide Sleeve Cuffs (L/R)", "mount": "Twin integrated beveled 20mm strap slots", "plate_group": "main",
             "builder": _c021_p04_sleeve_eclipse_buckle},
            {"id": "P05", "slug": "Hem_Crescent_Plaque", "qty": 4, "hero": False, "curved": False, "symmetric": True,
             "zone": "Coat & Skirt Hem Trim", "mount": "Flush Ø8x2mm rear magnet pocket", "plate_group": "accent",
             "builder": _c021_p05_hem_crescent_plaque},
            {"id": "P06", "slug": "Lunar_Sash_Star_Buckle", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Hip Belt & Cloak Straps (L/R)", "mount": "Twin integrated beveled 28mm webbing slots", "plate_group": "main",
             "builder": _c021_p06_lunar_belt_buckle},
        ],
    }


# ===========================================================================
# C022 — DR. RATIO (Intelligentsia Guild)
# ===========================================================================
def _c022_h01_greek_laurel_wreath() -> mf.Manifold:
    """Dr. Ratio's iconic asymmetric left-side temple bay-laurel sprig hair-ornament (curved onto adult left temple!)."""
    # Graceful sweeping asymmetrical single-branch stem curving from lower temple root (-46, -12) up-and-back to (+54, +14)!
    stem_pts = [
        (-46.0, -12.0), (-26.0, -5.0), (-4.0, 3.0), (20.0, 9.5), (42.0, 13.0), (54.0, 14.0),
    ]
    stem_hw = [4.4, 4.2, 3.8, 3.2, 2.5, 1.6]
    stem = _ribbon_from_centerline(
        stem_pts, stem_hw,
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=5.4, z_rim_out=5.6, z_floor=4.2),
        n_s=72, n_u=22, z_base=-0.8, name="dr_sprig_stem",
    )
    parts: list[mf.Manifold] = [stem]

    # 7 narrower pointed classical Greek bay-laurel blades fanned organically along the left-temple sprig (matches official turnaround!)
    leaf_specs = [
        # (x, y, length, width, rot_deg, z_peak)
        (-28.0, -4.5, 29.0, 9.6, -42.0, 5.8),   # lower-outer upper blade
        (-22.0, -6.0, 26.0, 8.8, -112.0, 5.5),  # lower-outer underside blade
        (-8.0, 2.0, 32.0, 10.2, -38.0, 6.2),    # mid-upper prominent blade
        (-2.0, 1.0, 27.0, 9.0, -104.0, 5.6),    # mid-lower tucked blade
        (14.0, 8.5, 30.0, 9.4, -44.0, 6.0),     # upper-front sweeping blade
        (20.0, 7.5, 25.0, 8.4, -98.0, 5.4),     # upper-lower blade
        (38.0, 12.0, 28.0, 8.8, -72.0, 5.8),    # leading terminal laurel spear!
    ]
    for idx, (lx, ly, llen, lw, rot, zp) in enumerate(leaf_specs):
        lf = _sculpted_petal_drop(llen, lw, z_foot=1.8, z_peak=zp, cup_dip=0.0, notch_tip=False, n_s=36, n_u=20)
        parts.append(lf.rotate([0.0, 0.0, rot]).translate([lx, ly, 0.0]))

    # Sculpted golden Greek ribbon-knot bow clasp anchoring the temple root (-43, -11)!
    knot_u = _ribbon_from_centerline(
        [(-40.0, -9.0), (-51.0, 1.0), (-61.0, -7.0), (-54.0, -18.0), (-41.0, -14.0)],
        [3.2, 4.0, 3.8, 3.4, 3.0], prof_baroque_keel(z_foot=2.0, z_peak_fn=6.2, sharpness=0.62),
        n_s=48, n_u=18, z_base=-0.5, name="dr_knot_bow",
    )
    knot_tail = _ribbon_from_centerline(
        [(-42.0, -12.0), (-48.0, -24.0), (-55.0, -32.0)],
        [3.4, 3.8, 2.2], prof_acanthus_blade(z_foot_L=1.8, z_foot_R=1.8, z_peak_fn=5.4),
        n_s=32, n_u=16, z_base=-0.5, name="dr_knot_tail",
    )
    root_bez = make_beveled_diamond_bezel_mm(-41.0, -11.0, 7.6, 9.2, 5.4, 6.6, 3.0, 3.8, z_base=0.0, z_skirt=2.6, z_ridge=7.2, z_groove=4.8, rot_deg=-18.0)
    root_gem = make_faceted_diamond_gem_mm(-41.0, -11.0, 2.9, 3.7, z_base=3.0, z_girdle=5.8, z_apex=8.2, rot_deg=-18.0)
    parts.extend([knot_u, knot_tail, root_bez, root_gem])

    # 4 domed golden laurel berries tucked cleanly along the stem forks
    for bx, by in [(-18.0, -2.5), (4.0, 4.8), (24.0, 10.2), (38.0, 12.5)]:
        parts.append(make_domed_bead_mm(bx, by, 2.8, 2.8, z_base=0.0, z_foot=2.8, z_peak=6.6, n_ang=22, n_rad=8))

    flat = clip_flat_back_mm(union_all(parts))
    # 2 sleek underside pre-slotted MW_66 hair-clip bridges hidden cleanly behind the curved sprig stem!
    bridges = [
        (-28.0, -5.5, 10.4, 2.6, 8.2, "y"),
        (16.0, 8.5, 10.4, 2.6, 8.2, "y"),
    ]
    return _wrap_with_clean_bridges(flat, r_horiz=80.5, r_vert=135.0, bridge_specs=bridges, max_edge_mm=2.0)


def _c022_h02_curved_toga_shoulder_fibula() -> mf.Manifold:
    """Sculptural golden Greek toga shoulder fibula with dramatic stepped owl-brow pediment relief."""
    # Offset BEFORE subdividing for razor-sharp, zero-pinch concentric Greek bevel tiers!
    outer_raw = np.array([
        [0.0, 38.0], [28.0, 30.0], [48.0, 14.0], [42.0, -12.0],
        [24.0, -28.0], [0.0, -38.0], [-24.0, -28.0], [-42.0, -12.0],
        [-48.0, 14.0], [-28.0, 30.0],
    ], dtype=np.float64)
    outer = _subdivide_polygon(outer_raw, max_edge=3.0)
    shield = _beveled_poly(outer, z_thick=6.2, bevel=1.5, bot_bevel=0.35, name="dr_fib_base")
    # Deep high-contrast enamel recess bay (3.6 mm floor vs 6.2 mm rim!)
    bay_poly = _subdivide_polygon(_offset_polygon_inward(outer_raw, 8.5), max_edge=3.0)
    bay = _beveled_poly(bay_poly, z_thick=3.2, bevel=0.6, z_base=3.7, bot_bevel=0.0, name="dr_fib_bay")

    # Proud architectural Greco-Roman owl-brow acanthus wing scrolls soaring 4 mm proud above bay!
    brow_r = _ribbon_from_centerline(
        [(5.0, 29.0), (24.0, 25.0), (40.5, 12.0), (36.0, -9.5), (19.5, -23.0)],
        [3.6, 4.6, 4.2, 3.6, 3.0],
        prof_acanthus_blade(z_foot_L=3.4, z_foot_R=3.4, z_peak_fn=10.2),
        n_s=56, n_u=22, z_base=0.0, name="dr_fib_brow",
    )
    # Pair of crisp proud sculpted laurel plumes flanking the central cobalt gem!
    leaf_up = _sculpted_petal_drop(25.0, 10.5, z_foot=3.2, z_peak=8.8, n_s=32, n_u=18).rotate([0.0, 0.0, -48.0]).translate([8.0, 2.0, 0.0])
    leaf_lo = _sculpted_petal_drop(22.0, 9.5, z_foot=3.2, z_peak=8.4, n_s=32, n_u=18).rotate([0.0, 0.0, -122.0]).translate([8.0, -4.0, 0.0])
    # Bold octagonal scholar's bezel + central 8-pt star & towering cobalt diamond gem!
    star_back = make_radial_star_mm(0.0, 2.0, 8, 22.0, 15.0, 8.5, z_base=2.8, z_skirt=4.8, z_valley=6.8, z_apex=9.2)
    bez = make_beveled_diamond_bezel_mm(0.0, 2.0, 14.5, 19.0, 10.4, 13.8, 6.0, 8.0, z_base=2.6, z_skirt=5.2, z_ridge=10.2, z_groove=7.0)
    gem = make_faceted_diamond_gem_mm(0.0, 2.0, 5.8, 7.8, z_base=4.8, z_girdle=8.4, z_apex=12.4)
    # Corner domed gold boss studs framing the pediment
    studs_r = union_all([
        make_domed_bead_mm(px, py, 2.8, 2.8, z_base=2.0, z_foot=6.2, z_peak=9.2, n_ang=20, n_rad=7)
        for (px, py) in [(26.5, 24.5), (39.5, 11.0), (34.5, -10.0), (19.5, -22.5)]
    ])
    eye_b = make_jump_ring_eyelet(0.0, -41.5, outer_r=4.8, hole_r=2.3, z_base=0.0, z_top=4.6, bevel=0.7, n_seg=32)

    flat = clip_flat_back_mm((shield - bay) + mirror_x_union(brow_r + leaf_up + leaf_lo + studs_r) + star_back + bez + gem + eye_b)
    bridges = [
        (-24.0, 0.0, 14.0, 3.0, 10.5, "x"),
        (24.0, 0.0, 14.0, 3.0, 10.5, "x"),
    ]
    return _wrap_with_clean_bridges(flat, r_horiz=110.0, r_vert=145.0, bridge_specs=bridges, max_edge_mm=2.2)


def _c022_h03_curved_forearm_scroll_cuff() -> mf.Manifold:
    """Curved Greek Doric & Vitruvian wave-scroll forearm cuff wrapped onto forearm curvature."""
    hw, hh = 53.0, 39.0
    outer = _subdivide_polygon(np.array([
        [-hw, -hh + 5.0], [-hw + 6.0, -hh], [hw - 6.0, -hh], [hw, -hh + 5.0],
        [hw, hh - 5.0], [hw - 6.0, hh], [-hw + 6.0, hh], [-hw, hh - 5.0],
    ], dtype=np.float64), max_edge=3.0)
    cuff = _beveled_poly(outer, z_thick=5.6, bevel=1.35, bot_bevel=0.35, name="dr_cuff_base")
    bay = _beveled_poly(_offset_polygon_inward(outer, 7.6), z_thick=2.0, bevel=0.45, z_base=4.0, bot_bevel=0.0, name="dr_cuff_bay")

    # Continuous Greek Vitruvian wave-scroll filigree bands along upper & lower cuff rails!
    xs = np.linspace(16.0, hw - 10.0, 9)
    wave_up = _ribbon_from_centerline(
        [(float(x), 18.0 + 5.0 * math.sin(0.28 * (x - 16.0))) for x in xs],
        2.8, prof_baroque_keel(z_foot=3.4, z_peak_fn=7.4, sharpness=0.65),
        n_s=48, n_u=18, name="dr_wave_up",
    )
    wave_lo = wave_up.mirror([0.0, 1.0, 0.0])
    # Doric vertical triglyph channel ribs at cuff ends + pearl studs
    trig_r = union_all([
        _chamfered_box(3.4, 24.0, 6.8, bevel=0.6, cx=42.0 - 5.5 * k, cy=0.0, z0=2.0) for k in range(2)
    ])
    # Central geometric scholar's diamond badge + faceted cobalt stone
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 16.0, 22.0, 11.4, 15.8, 6.4, 9.2, z_base=2.8, z_skirt=4.8, z_ridge=8.6, z_groove=5.8)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.2, 9.0, z_base=4.2, z_girdle=7.2, z_apex=10.4)

    flat = clip_flat_back_mm((cuff - bay) + mirror_x_union(wave_up + wave_lo + trig_r) + bez + gem)
    bridges = [
        (-34.0, 0.0, 14.0, 3.0, 10.5, "x"),
        (34.0, 0.0, 14.0, 3.0, 10.5, "x"),
    ]
    return _wrap_with_clean_bridges(flat, r_horiz=47.0, r_vert=None, bridge_specs=bridges, max_edge_mm=2.2)


def _c022_p01_guild_chest_badge() -> mf.Manifold:
    """Intelligentsia Guild chamfered shield lapel badge with star-laurel emblem & brooch bay."""
    sh = np.array([
        [-18.0, 23.0], [18.0, 23.0], [21.0, 16.0], [19.5, -4.0],
        [11.5, -17.0], [0.0, -24.0], [-11.5, -17.0], [-19.5, -4.0], [-21.0, 16.0],
    ], dtype=np.float64)
    base = _beveled_poly(sh, z_thick=5.8, bevel=1.35, name="dr_guild_base")
    bay = _beveled_poly(_offset_polygon_inward(sh, 4.4), z_thick=2.0, bevel=0.45, z_base=4.2, bot_bevel=0.0, name="dr_guild_bay")
    star = make_radial_star_mm(0.0, 3.0, 8, 12.0, 8.2, 4.2, z_base=3.4, z_skirt=4.6, z_valley=5.8, z_apex=7.8)
    leaf_r = build_laurel_leaf_blade(length_mm=16.0, width_mm=6.2, z_peak=6.6).rotate([0.0, 0.0, -24.0]).translate([4.5, -15.0, 0.0])
    solid = clip_flat_back((base - bay) + star + mirror_x_union(leaf_r), z_min=0.0)
    solid = add_flat_brooch_rig_mm(solid, brooch_xy=(0.0, 2.0), brooch_len=24.0, brooch_axis="x", magnets_xy=[(0.0, 2.0, 8.2)])
    return _ground_manifold(solid)


def _c022_p02_waist_belt_plaque() -> mf.Manifold:
    """Classical Greek geometric chamfered waist belt plaque with twin rear magnets & stitch tunnel."""
    base = _chamfered_box(44.0, 28.0, 5.4, bevel=1.2, cx=0.0, cy=0.0, z0=0.0)
    bay = _chamfered_box(34.0, 18.0, 2.0, bevel=0.45, cx=0.0, cy=0.0, z0=3.9)
    # Recessed Greek key geometric bars + central diamond
    bar_r = _chamfered_box(10.0, 4.0, 5.6, bevel=0.6, cx=11.0, cy=4.2, z0=2.2) + _chamfered_box(4.0, 10.0, 5.6, bevel=0.6, cx=14.0, cy=-1.0, z0=2.2)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.2, 7.6, z_base=3.0, z_girdle=5.2, z_apex=7.2)
    solid = clip_flat_back((base - bay) + mirror_x_union(bar_r) + gem, z_min=0.0)
    solid = apply_magnet_pocket(solid, -12.0, 0.0, dia=6.2, depth=1.9)
    solid = apply_magnet_pocket(solid, 12.0, 0.0, dia=6.2, depth=1.9)
    solid = apply_recessed_stitch_tunnel(solid, 0.0, 0.0, bar_width=3.0, bar_thick=1.35, tunnel_w=2.3, tunnel_h=1.45, pocket_len=2.2, axis="y")
    return _ground_manifold(solid)


def _c022_p03_collar_clip() -> mf.Manifold:
    """Stepped golden Doric-chevron toga collar pinch clip with rear click-in clip slot."""
    pts = np.array([
        [0.0, 14.0], [16.0, 6.0], [14.0, -10.0], [0.0, -14.0], [-14.0, -10.0], [-16.0, 6.0]
    ], dtype=np.float64)
    base = _beveled_poly(pts, z_thick=5.0, bevel=1.1, name="dr_col_clip")
    bud = _sculpted_petal_drop(16.5, 8.2, z_foot=2.4, z_peak=6.8, n_s=28, n_u=16).translate([0.0, -7.8, 0.0])
    solid = clip_flat_back(base + bud, z_min=0.0)
    solid = apply_click_in_clip_slot(solid, 0.0, -4.0, tang_w=6.2, tang_h=2.2, slot_depth_y=11.0, z_floor=1.2, open_dir="+y")
    return _ground_manifold(solid)


def _c022_h04_scholar_owl_medallion() -> mf.Manifold:
    """Genuine geometric faceted Athenian Owl perched on an architectural Greek Doric keystone plaque."""
    # 1. Stepped architectural Greek Doric keystone plaque (68 mm cornice top -> 48 mm base, 86 mm tall!)
    ks_raw = np.array([
        [-34.0, 42.0], [34.0, 42.0], [36.0, 34.0], [31.0, 30.0],
        [28.0, -18.0], [23.0, -34.0], [0.0, -43.0],
        [-23.0, -34.0], [-28.0, -18.0], [-31.0, 30.0], [-36.0, 34.0],
    ], dtype=np.float64)
    ks_base = _beveled_poly(_subdivide_polygon(ks_raw, 3.2), z_thick=5.6, bevel=1.4, bot_bevel=0.35, name="dr_owl_ks")
    ks_bay = _beveled_poly(_offset_polygon_inward(ks_raw, 5.4), z_thick=2.0, bevel=0.45, z_base=4.0, bot_bevel=0.0, name="dr_owl_bay")
    # Classical pediment cornice cap + 3 vertical Doric triglyph flutes at bottom skirt
    cornice = _chamfered_box(70.0, 7.6, 7.4, bevel=1.2, cx=0.0, cy=38.5, z0=0.0)
    perch_bar = _chamfered_box(42.0, 5.2, 7.6, bevel=0.9, cx=0.0, cy=-23.5, z0=1.5)
    flutes = union_all([_chamfered_box(4.2, 11.0, 6.4, bevel=0.65, cx=fx, cy=-32.0, z0=1.5) for fx in (-12.0, 0.0, 12.0)])
    parts: list[mf.Manifold] = [ks_base - ks_bay, cornice, perch_bar, flutes]

    # 2. Genuine Geometric Faceted Athenian Owl perched proudly in center!
    # 2a. Sculpted faceted owl torso body (oval dome peaking cleanly at Z = 9.4 mm)
    torso = make_domed_bead_mm(0.0, -4.0, 17.5, 21.0, z_base=2.4, z_foot=4.8, z_peak=9.6, n_ang=32, n_rad=10)
    parts.append(torso)
    # 2b. Layered folded owl wing shields hugging both flanks (3 overlapping feather tiers per side!)
    wing_tiers = [
        ([(11.0, 10.0), (22.0, 2.0), (22.5, -14.0), (14.5, -24.0)], [4.2, 4.8, 4.2, 2.2]),
        ([(14.0, 2.0), (24.5, -4.0), (24.0, -18.0), (17.5, -26.0)], [3.6, 4.2, 3.6, 1.8]),
        ([(10.0, -4.0), (18.5, -10.0), (18.0, -21.0), (11.5, -27.0)], [3.4, 3.8, 3.2, 1.7]),
    ]
    wings_r = union_all([
        _ribbon_from_centerline(pts, hws, prof_acanthus_blade(z_foot_L=3.4, z_foot_R=3.4, z_peak_fn=9.8 - 0.35 * i), n_s=44, n_u=18, z_base=1.8, name=f"dr_ow_{i}")
        for i, (pts, hws) in enumerate(wing_tiers)
    ])
    parts.append(mirror_x_union(wings_r))

    # 2c. Sculpted geometric breast-plumage V-chevrons across owl chest
    for idx, cy_v in enumerate((-1.0, -8.5, -15.5)):
        w_v = 11.5 - 1.4 * idx
        v_pts = np.array([
            [0.0, cy_v - 4.0], [-w_v, cy_v + 1.8], [-w_v + 2.6, cy_v + 3.4],
            [0.0, cy_v - 1.2], [w_v - 2.6, cy_v + 3.4], [w_v, cy_v + 1.8],
        ], dtype=np.float64)
        parts.append(_beveled_poly(v_pts, z_thick=2.2, bevel=0.45, z_base=8.2, bot_bevel=0.0, name=f"dr_ov_{idx}"))

    # 2d. Broad horned-owl head + twin sharp swept Athenian ear tufts!
    head = make_domed_bead_mm(0.0, 17.5, 16.5, 13.0, z_base=2.4, z_foot=5.4, z_peak=10.6, n_ang=32, n_rad=10)
    tuft_r = _ribbon_from_centerline(
        [(5.0, 23.0), (13.0, 28.5), (21.5, 35.5)],
        [4.2, 3.8, 1.5], prof_acanthus_blade(z_foot_L=4.4, z_foot_R=4.4, z_peak_fn=10.8),
        n_s=36, n_u=18, z_base=2.0, name="dr_owl_tuft",
    )
    # Swept owl facial brow-V crest joining the ear tufts between the eyes
    brow_r = _ribbon_from_centerline(
        [(0.0, 18.0), (8.0, 23.5), (17.5, 27.5)],
        [2.6, 3.0, 2.2], prof_baroque_keel(z_foot=6.2, z_peak_fn=11.4, sharpness=0.70),
        n_s=32, n_u=16, z_base=3.0, name="dr_owl_brow",
    )
    parts.extend([head, mirror_x_union(tuft_r + brow_r)])

    # 2e. Iconic oversized concentric circular Athenian Owl eyes (spectacle rings + pupils)!
    ang32 = np.linspace(0.0, 2.0 * math.pi, 32, endpoint=False)
    eo = np.column_stack([7.6 + 6.4 * np.cos(ang32), 16.5 + 6.4 * np.sin(ang32)])
    ei = np.column_stack([7.6 + 3.8 * np.cos(ang32), 16.5 + 3.8 * np.sin(ang32)])
    eye_ring_r = make_beveled_frame_ring(eo, 0.5 * (eo + ei), ei, z_base=5.5, z_outer_lip=8.8, z_ridge=11.6, z_inner_lip=8.6, name="dr_owl_eye")
    pupil_r = make_domed_bead_mm(7.6, 16.5, 3.2, 3.2, z_base=6.0, z_foot=9.2, z_peak=11.8, n_ang=22, n_rad=7)
    parts.append(mirror_x_union(eye_ring_r + pupil_r))

    # 2f. Sharp faceted triangular hooked owl beak + twin 3-talon claws gripping the Doric perch!
    beak_pts = np.array([[0.0, 16.5], [-4.2, 13.5], [0.0, 6.2], [4.2, 13.5]], dtype=np.float64)
    beak = _beveled_poly(beak_pts, z_thick=5.8, bevel=1.1, z_base=6.8, bot_bevel=0.0, center_peak_add=0.9, name="dr_owl_beak")
    claws_r = union_all([
        _chamfered_box(2.6, 7.6, 3.4, bevel=0.45, cx=8.5 + dx, cy=-23.5, z0=6.2)
        for dx in (-3.2, 0.0, 3.2)
    ])
    parts.extend([beak, mirror_x_union(claws_r)])

    solid = clip_flat_back_mm(union_all(parts))
    solid = add_flat_brooch_rig_mm(
        solid,
        brooch_xy=(0.0, -2.0), brooch_len=28.0, brooch_axis="x",
        magnets_xy=[(0.0, -2.0, 8.2)],
        stitches_xy=[(0.0, 22.0), (0.0, -28.0)],
    )
    return _ground_manifold(solid)


def _c022_p04_toga_hem_meander_plaque() -> mf.Manifold:
    """Classical Greek meander toga hem corner plaque with twin rear magnets."""
    base = _chamfered_box(54.0, 36.0, 5.4, bevel=1.3, cx=0.0, cy=0.0, z0=0.0)
    bay = _chamfered_box(42.0, 24.0, 2.0, bevel=0.45, cx=0.0, cy=0.0, z0=3.9)
    bars = union_all([_chamfered_box(36.0, 3.6, 2.0, bevel=0.4, cx=0.0, cy=sy, z0=3.8) for sy in (-7.2, 7.2)])
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 10.5, 9.5, 9.5, 3.6, 3.6, z_base=3.0, z_skirt=4.8, z_valley=6.0, z_apex=8.0)
    solid = clip_flat_back((base - bay) + bars + star, z_min=0.0)
    solid = apply_magnet_pocket(solid, -16.0, 0.0, dia=8.2, depth=1.95)
    solid = apply_magnet_pocket(solid, 16.0, 0.0, dia=8.2, depth=1.95)
    return _ground_manifold(solid)


def _c022_p05_toga_drapery_pin() -> mf.Manifold:
    """Golden laurel-bud toga drapery clasp pin with rear brooch bay & magnet."""
    l_r = build_laurel_leaf_blade(length_mm=24.0, width_mm=9.8, z_peak=5.6).rotate([0.0, 0.0, -42.0]).translate([2.0, -4.0, 0.0])
    pad = _beveled_poly(_regular_poly(24, 19.0, 15.0), z_thick=5.2, bevel=1.1, name="dr_drape_pad")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.0, 8.0, z_base=2.6, z_girdle=5.8, z_apex=8.4)
    solid = clip_flat_back(mirror_x_union(l_r) + pad + gem, z_min=0.0)
    solid = apply_magnet_pocket(solid, 0.0, 0.0, dia=8.2, depth=1.95)
    return _ground_manifold(solid)


def _c022_p06_tome_strap_buckle() -> mf.Manifold:
    """Classical Greco-Roman chamfered architectural tome & belt strap buckle with Doric ribs."""
    base = _chamfered_box(76.0, 52.0, 6.8, bevel=1.5, cx=0.0, cy=0.0, z0=0.0)
    s_l = _beveled_slot_cutter(7.2, 34.0, 0.0, 6.8, flare=0.85, cx=-24.0, cy=0.0)
    s_r = _beveled_slot_cutter(7.2, 34.0, 0.0, 6.8, flare=0.85, cx=24.0, cy=0.0)
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 14.5, 19.5, 10.4, 14.2, 5.8, 8.2, z_base=2.4, z_skirt=5.0, z_ridge=8.8, z_groove=6.2)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.6, 8.0, z_base=4.2, z_girdle=7.2, z_apex=10.6)
    bolts = union_all([_hex_bolt_boss(sx * 32.0, sy * 19.0, 2.4, 4.0, 7.6) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])
    solid = clip_flat_back((base - (s_l + s_r)) + bez + gem + bolts, z_min=0.0)
    return _ground_manifold(solid)


def build_c022_spec() -> dict:
    return {
        "code": "C022",
        "slug": "Dr_Ratio",
        "name": "Dr. Ratio (Intelligentsia Guild)",
        "palette": ["#DFB958", "#2B3F72"],
        "notes": "Canonical Intelligentsia Guild kit featuring Dr. Ratio's iconic asymmetric curved left-temple gold bay-laurel sprig, sculpted toga shoulder fibula, Vitruvian forearm cuff & geometric Athenian Owl keystone clasp. Iconic full alabaster portrait bust-head helmet cleanly flagged for manual sculpt (0 Tripo) using official HoYoverse front/side/back bust turnaround.",
        "flagged": [
            {
                "name": "Full Alabaster Sculpted Bust-Head Helmet",
                "print_qty": 1,
                "ref_file": "07_dr_ratio_wiki_official_turnaround_bust.jpg",
                "reason": "Classical Greco-Roman anatomical white plaster portrait bust-head helmet with sculpted curling hair locks, facial anatomy, and removable full-head shell — flagged for manual ZBrush/Blender portrait sculpting rather than parametric CAD (0 Tripo).",
                "crop_frac": (0.858, 0.055, 0.942, 0.345),
            }
        ],
        "parts": [
            {"id": "H01", "slug": "Left_Temple_Laurel_Sprig_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": False,
             "zone": "Left Temple Hairline Ornament", "mount": "2x Pre-slotted MW_66 underside hair-clip bridges", "plate_group": "main",
             "builder": _c022_h01_greek_laurel_wreath},
            {"id": "H02", "slug": "Toga_Shoulder_Fibula_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
             "zone": "Right Shoulder Toga Clasp", "mount": "2x Hidden 14mm underside toga-strap bridges + lower chain eyelet", "plate_group": "main",
             "builder": _c022_h02_curved_toga_shoulder_fibula},
            {"id": "H03", "slug": "Greek_Scroll_Forearm_Cuff_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
             "zone": "Forearm Cuff", "mount": "2x Hidden 14mm underside elastic strap bridges", "plate_group": "main",
             "builder": _c022_h03_curved_forearm_scroll_cuff},
            {"id": "H04", "slug": "Athenian_Owl_Keystone_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Waist / Tome Sash Center", "mount": "28mm brooch pin bay + Ø8x2mm magnet + 2x stitch tunnels", "plate_group": "main",
             "builder": _c022_h04_scholar_owl_medallion},
            {"id": "P01", "slug": "Intelligentsia_Guild_Chest_Badge", "qty": 1, "hero": False, "curved": False, "symmetric": True,
             "zone": "Left Chest Lapel", "mount": "24mm brooch pin bay + Ø8x2mm magnet pocket", "plate_group": "accent",
             "builder": _c022_p01_guild_chest_badge},
            {"id": "P02", "slug": "Greek_Waist_Belt_Plaque", "qty": 4, "hero": False, "curved": False, "symmetric": True,
             "zone": "Waist Sash Belt", "mount": "2x Ø6x2mm rear magnet pockets + flush Z=0 stitch tunnel", "plate_group": "main",
             "builder": _c022_p02_waist_belt_plaque},
            {"id": "P03", "slug": "Doric_Collar_Clip", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Toga Collar Tips (L/R)", "mount": "Hidden rear click-in collar pinch-clip slot", "plate_group": "main",
             "builder": _c022_p03_collar_clip},
            {"id": "P04", "slug": "Toga_Hem_Meander_Plaque", "qty": 4, "hero": False, "curved": False, "symmetric": True,
             "zone": "Toga & Cape Hem Corners", "mount": "2x Flush Ø8x2mm rear magnet pockets", "plate_group": "accent",
             "builder": _c022_p04_toga_hem_meander_plaque},
            {"id": "P05", "slug": "Laurel_Toga_Drapery_Pin", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Left Shoulder & Hip Drapery", "mount": "Flush Ø8x2mm rear magnet pocket", "plate_group": "main",
             "builder": _c022_p05_toga_drapery_pin},
            {"id": "P06", "slug": "Intelligentsia_Tome_Strap_Buckle", "qty": 1, "hero": False, "curved": False, "symmetric": True,
             "zone": "Waist Belt & Tome Carrier Strap", "mount": "Twin integrated beveled 34mm heavy strap slots", "plate_group": "main",
             "builder": _c022_p06_tome_strap_buckle},
        ],
    }


# ===========================================================================
# C023 — RUAN MEI (Genius Society)
# ===========================================================================
def _c023_h01_plum_blossom_hairpin() -> mf.Manifold:
    """Layered 5-petal Meihua plum-blossom filigree hairpin with branch buds & rear hair-clip tunnel."""
    parts: list[mf.Manifold] = []
    cy_b = 12.0
    # Lower outer tier of 5 wide notched sculpted plum petals!
    for k in range(5):
        deg = k * 72.0
        pet = _sculpted_petal_drop(34.0, 23.0, z_foot=2.0, z_peak=6.6, cup_dip=0.28, notch_tip=True, n_s=40, n_u=22)
        parts.append(pet.rotate([0.0, 0.0, deg]).translate([0.0, cy_b, 0.0]))
    # Upper rotated inner tier of 5 delicate raised corolla petals!
    for k in range(5):
        deg = 36.0 + k * 72.0
        pet_in = _sculpted_petal_drop(22.0, 14.5, z_foot=3.4, z_peak=7.8, cup_dip=0.22, notch_tip=True, n_s=32, n_u=18)
        parts.append(pet_in.rotate([0.0, 0.0, deg]).translate([0.0, cy_b, 0.0]))
    # Ring of 5 golden stamen pearls around central faceted celadon-jade pistil!
    for k in range(5):
        a = math.radians(90.0 + k * 72.0)
        parts.append(make_domed_bead_mm(9.5 * math.cos(a), cy_b + 9.5 * math.sin(a), 2.8, 2.8, z_base=3.0, z_foot=6.2, z_peak=8.8, n_ang=22, n_rad=8))
    parts.append(make_domed_bead_mm(0.0, cy_b, 6.2, 6.2, z_base=3.0, z_foot=6.4, z_peak=10.2, n_ang=28, n_rad=10))

    # Symmetrical graceful twin plum-branch tendrils + sprouting plum buds below blossom!
    br_r = _ribbon_from_centerline(
        [(0.0, -6.0), (10.0, -18.0), (22.0, -28.0), (26.0, -37.0)],
        [3.4, 3.2, 2.6, 1.6],
        prof_baroque_keel(z_foot=1.8, z_peak_fn=5.4, sharpness=0.60),
        n_s=44, n_u=18, name="rm_branch",
    )
    bud_r = make_domed_bead_mm(26.0, -37.5, 4.6, 5.4, z_base=0.0, z_foot=2.4, z_peak=6.6, n_ang=24, n_rad=8)
    eye_b = make_jump_ring_eyelet(0.0, -24.0, outer_r=4.2, hole_r=2.0, z_base=0.0, z_top=4.0, bevel=0.6, n_seg=32)
    stem_c = _beveled_bar_2d((0.0, -22.0), (0.0, 2.0), width=5.6, z_thick=5.4, bevel=0.8)
    parts.extend([mirror_x_union(br_r + bud_r), eye_b, stem_c])

    solid = clip_flat_back_mm(union_all(parts))
    solid = add_flat_brooch_rig_mm(solid, hair_clip_xy=(0.0, cy_b), magnets_xy=[(0.0, cy_b - 14.0, 8.2)])
    return _ground_manifold(solid)


def _c023_h02_hexagonal_jade_medallion() -> mf.Manifold:
    """Openwork hexagonal celadon-jade waist medallion with latticework spokes & plum blossom core."""
    hex_o = _regular_poly(6, 36.0, 39.5, phase_deg=90.0)
    hex_in_frame = _beveled_frame_from_poly(hex_o, ring_w=6.8, z_thick=6.2, bevel=1.2, name="rm_hex_out")
    hex_mid_o = _regular_poly(6, 21.5, 24.0, phase_deg=90.0)
    hex_mid_frame = _beveled_frame_from_poly(hex_mid_o, ring_w=4.6, z_thick=6.4, bevel=0.9, name="rm_hex_in")

    parts: list[mf.Manifold] = [hex_in_frame, hex_mid_frame]
    # 6 radial Chinese fretwork lattice spokes linking outer & inner hexagons + corner pearls!
    for k in range(6):
        a = math.radians(90.0 + k * 60.0)
        ca, sa = math.cos(a), math.sin(a)
        parts.append(_beveled_bar_2d((18.0 * ca, 20.0 * sa), (33.5 * ca, 36.5 * sa), width=4.6, z_thick=5.6, bevel=0.75))
        parts.append(make_domed_bead_mm(32.5 * ca, 35.5 * sa, 3.4, 3.4, z_base=0.0, z_foot=3.6, z_peak=7.6, n_ang=22, n_rad=8))
    # Central solid celadon jade inner hex plaque + sculpted 5-petal plum blossom relief!
    parts.append(_beveled_poly(_regular_poly(6, 18.2, 20.2, phase_deg=90.0), z_thick=4.6, bevel=0.8, name="rm_hex_core"))
    for k in range(5):
        pet = _sculpted_petal_drop(14.5, 9.6, z_foot=3.2, z_peak=7.4, cup_dip=0.20, notch_tip=True, n_s=28, n_u=16)
        parts.append(pet.rotate([0.0, 0.0, k * 72.0]))
    parts.append(make_domed_bead_mm(0.0, 0.0, 4.2, 4.2, z_base=3.4, z_foot=6.8, z_peak=9.2, n_ang=24, n_rad=8))

    # Top belt-loop eyelet + bottom triple silk-tassel eyelets!
    parts.append(make_jump_ring_eyelet(0.0, 43.2, outer_r=5.4, hole_r=2.6, z_base=0.0, z_top=4.8, bevel=0.75, n_seg=36))
    parts.append(make_jump_ring_eyelet(0.0, -43.2, outer_r=4.6, hole_r=2.2, z_base=0.0, z_top=4.6, bevel=0.7, n_seg=32))
    parts.append(mirror_x_union(make_jump_ring_eyelet(23.5, -25.0, outer_r=4.0, hole_r=1.8, z_base=0.0, z_top=4.4, bevel=0.65, n_seg=30)))

    solid = clip_flat_back_mm(union_all(parts))
    solid = apply_magnet_pocket(solid, 0.0, 0.0, dia=8.2, depth=2.0)
    solid = apply_recessed_stitch_tunnel(solid, 0.0, 11.5, bar_width=3.0, bar_thick=1.35, tunnel_w=2.3, tunnel_h=1.4, pocket_len=2.1, axis="x")
    solid = apply_recessed_stitch_tunnel(solid, 0.0, -11.5, bar_width=3.0, bar_thick=1.35, tunnel_w=2.3, tunnel_h=1.4, pocket_len=2.1, axis="x")
    return _ground_manifold(solid)


def _c023_h03_curved_collar_cloud_clasp() -> mf.Manifold:
    """Curved collarbone gilded ruyi-cloud & plum-blossom throat clasp."""
    # Symmetrical curling C^2 ruyi-cloud scroll wings spanning ±47 mm!
    cloud_r = _ribbon_from_centerline(
        [(8.0, 2.0), (22.0, 12.0), (38.0, 11.0), (46.0, 0.0), (39.0, -11.0), (25.0, -8.0), (14.0, -2.0)],
        [4.2, 4.8, 4.6, 4.0, 3.8, 3.6, 3.8],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=6.2, z_rim_out=6.4, z_floor=4.6),
        n_s=64, n_u=22, name="rm_col_cloud",
    )
    pad_r = _beveled_poly(
        np.array([[6.0, -10.0], [38.0, -9.0], [44.0, 0.0], [38.0, 9.0], [6.0, 10.0]], dtype=np.float64),
        z_thick=4.6, bevel=0.9, name="rm_col_pad",
    )
    # Central 5-petal plum blossom bezel + faceted celadon cabochon + lower drop eyelet
    blos = [
        _sculpted_petal_drop(16.0, 10.5, z_foot=2.4, z_peak=7.2, cup_dip=0.20, notch_tip=True, n_s=28, n_u=16).rotate([0.0, 0.0, k * 72.0])
        for k in range(5)
    ]
    core = make_domed_bead_mm(0.0, 0.0, 5.8, 5.8, z_base=2.4, z_foot=6.2, z_peak=9.2, n_ang=26, n_rad=9)
    eye_b = make_jump_ring_eyelet(0.0, -13.5, outer_r=4.2, hole_r=2.0, z_base=0.0, z_top=4.0, bevel=0.6, n_seg=32)

    flat = clip_flat_back_mm(mirror_x_union(cloud_r + pad_r) + union_all(blos) + core + eye_b)
    bridges = [
        (-24.0, 0.0, 10.4, 2.8, 9.6, "y"),
        (24.0, 0.0, 10.4, 2.8, 9.6, "y"),
    ]
    return _wrap_with_clean_bridges(flat, r_horiz=95.0, r_vert=None, bridge_specs=bridges, max_edge_mm=2.1)


def _c023_p01_silk_tassel_jade_drop() -> mf.Manifold:
    """Celadon jade teardrop plaque with carved miniature plum blossom & rear magnet."""
    ang = np.linspace(0.0, 2.0 * math.pi, 36, endpoint=False)
    o = _ensure_ccw(np.column_stack([11.0 * np.cos(ang), 17.0 * np.sin(ang) * (1.0 - 0.14 * np.sin(ang))]))
    body = _beveled_poly(o, z_thick=4.6, bevel=1.1, name="rm_drop_jade")
    blos = [
        _sculpted_petal_drop(7.6, 5.0, z_foot=3.2, z_peak=5.8, notch_tip=True, n_s=20, n_u=12).rotate([0.0, 0.0, k * 72.0])
        for k in range(5)
    ]
    eye_t = make_jump_ring_eyelet(0.0, 16.0, outer_r=3.8, hole_r=1.8, z_base=0.0, z_top=3.8, bevel=0.55, n_seg=28)
    eye_b = make_jump_ring_eyelet(0.0, -20.0, outer_r=3.4, hole_r=1.5, z_base=0.0, z_top=3.6, bevel=0.5, n_seg=28)
    solid = clip_flat_back(body + union_all(blos) + eye_t + eye_b, z_min=0.0)
    solid = apply_magnet_pocket(solid, 0.0, -1.0, dia=6.2, depth=1.9)
    return _ground_manifold(solid)


def _c023_p02_sleeve_blossom_pin() -> mf.Manifold:
    """Sculpted 5-petal golden plum-blossom sleeve stud with flush Z=0 stitch tunnel."""
    petals = [
        _sculpted_petal_drop(13.5, 9.2, z_foot=1.8, z_peak=5.2, cup_dip=0.18, notch_tip=True, n_s=24, n_u=14).rotate([0.0, 0.0, k * 72.0])
        for k in range(5)
    ]
    core = make_domed_bead_mm(0.0, 0.0, 4.2, 4.2, z_base=0.0, z_foot=4.2, z_peak=6.8, n_ang=22, n_rad=7)
    solid = clip_flat_back(union_all(petals + [core]), z_min=0.0)
    solid = apply_recessed_stitch_tunnel(solid, 0.0, 0.0, bar_width=3.0, bar_thick=1.35, tunnel_w=2.3, tunnel_h=1.45, pocket_len=2.2, axis="x")
    return _ground_manifold(solid)


def _c023_p03_hairpin_pearl_bead() -> mf.Manifold:
    """Capped filigree-lantern hairpin pearl ornament with top/bottom eyelets & rear magnet."""
    bead = make_domed_bead_mm(0.0, 0.0, 10.0, 11.0, z_base=0.0, z_foot=2.6, z_peak=6.8, n_ang=32, n_rad=10)
    cap_t = _chamfered_box(13.0, 4.2, 5.4, bevel=0.75, cx=0.0, cy=9.6, z0=0.0)
    cap_b = _chamfered_box(13.0, 4.2, 5.4, bevel=0.75, cx=0.0, cy=-9.6, z0=0.0)
    eye_t = make_jump_ring_eyelet(0.0, 13.8, outer_r=3.4, hole_r=1.6, z_base=0.0, z_top=3.8, bevel=0.55, n_seg=28)
    eye_b = make_jump_ring_eyelet(0.0, -13.8, outer_r=3.4, hole_r=1.6, z_base=0.0, z_top=3.8, bevel=0.55, n_seg=28)
    solid = clip_flat_back(bead + cap_t + cap_b + eye_t + eye_b, z_min=0.0)
    solid = apply_magnet_pocket(solid, 0.0, 0.0, dia=6.2, depth=1.9)
    return _ground_manifold(solid)


def _c023_h04_floral_fan_sash_clasp() -> mf.Manifold:
    """Ruan Mei oriental folding silk-fan & 5-petal plum-blossom back sash clasp."""
    # Classic Chinese folding fan sector (132-deg wide graceful smooth arc, radius 42 mm, pivot at Y = -18 mm!)
    cy_p = -18.0
    ang_arc = np.linspace(math.radians(24.0), math.radians(156.0), 33)
    fan_pts = [(0.0, cy_p)] + [(42.0 * math.cos(a), cy_p + 42.0 * math.sin(a)) for a in ang_arc]
    fan_body = _beveled_poly(_ensure_ccw(np.asarray(fan_pts, dtype=np.float64)), z_thick=5.2, bevel=1.3, name="rm_fan_body")
    # Raised golden scalloped outer arc rim + 9 radial folding-fan bamboo ribs!
    rim_pts = [(40.2 * math.cos(a), cy_p + 40.2 * math.sin(a)) for a in ang_arc[::2]]
    fan_rim = _ribbon_from_centerline(rim_pts, 3.0, prof_baroque_keel(z_foot=3.2, z_peak_fn=7.2, sharpness=0.62), n_s=64, n_u=20, z_base=0.0, name="rm_fan_rim")
    ribs = union_all([
        _beveled_bar_2d((0.0, cy_p + 4.0), (39.0 * math.cos(math.radians(a)), cy_p + 39.0 * math.sin(math.radians(a))), width=2.4, z_thick=6.2, bevel=0.45)
        for a in np.linspace(28.0, 152.0, 9)
    ])
    # Sculpted 5-petal Meihua plum blossom & stamen cluster blooming gracefully on the fan!
    blos = [
        _sculpted_petal_drop(16.5, 11.2, z_foot=3.6, z_peak=8.2, cup_dip=0.22, notch_tip=True, n_s=28, n_u=16).rotate([0.0, 0.0, k * 72.0]).translate([0.0, 4.0, 0.0])
        for k in range(5)
    ]
    core = make_domed_bead_mm(0.0, 4.0, 5.2, 5.2, z_base=3.4, z_foot=7.2, z_peak=10.2, n_ang=26, n_rad=9)
    pivot_cap = make_domed_bead_mm(0.0, cy_p + 3.0, 5.5, 5.5, z_base=0.0, z_foot=4.2, z_peak=7.4, n_ang=24, n_rad=8)
    eye = make_jump_ring_eyelet(0.0, cy_p - 4.5, outer_r=4.6, hole_r=2.2, z_base=0.0, z_top=4.4, bevel=0.65, n_seg=32)

    solid = clip_flat_back_mm(fan_body + fan_rim + ribs + union_all(blos) + core + pivot_cap + eye)
    solid = add_flat_brooch_rig_mm(solid, brooch_xy=(0.0, 4.0), brooch_len=28.0, brooch_axis="x", magnets_xy=[(0.0, 4.0, 8.2)], stitches_xy=[(-16.0, 8.0), (16.0, 8.0)])
    return _ground_manifold(solid)


def _c023_p04_bodice_scroll_clasp() -> mf.Manifold:
    """Celadon jade & gold bodice cloud-scroll clasp with twin rear magnets."""
    s_r = _ribbon_from_centerline(
        [(2.0, 0.0), (13.0, 10.0), (23.0, 6.0), (21.0, -6.0), (11.0, -9.0), (2.0, 0.0)],
        [3.4, 4.2, 3.8, 3.6, 3.6, 3.4], prof_baroque_keel(z_foot=1.8, z_peak_fn=5.8, sharpness=0.62),
        n_s=44, n_u=18, name="rm_bod_scr",
    )
    pad = _beveled_poly(_regular_poly(20, 19.0, 12.0), z_thick=4.8, bevel=1.0, name="rm_bod_pad")
    gem = make_domed_bead_mm(0.0, 0.0, 5.4, 5.4, z_base=2.2, z_foot=4.6, z_peak=7.2, n_ang=24, n_rad=8)
    solid = clip_flat_back(mirror_x_union(s_r) + pad + gem, z_min=0.0)
    solid = apply_magnet_pocket(solid, -10.0, 0.0, dia=6.2, depth=1.9)
    solid = apply_magnet_pocket(solid, 10.0, 0.0, dia=6.2, depth=1.9)
    return _ground_manifold(solid)


def build_c023_spec() -> dict:
    return {
        "code": "C023",
        "slug": "Ruan_Mei",
        "name": "Ruan Mei (Genius Society)",
        "palette": ["#D6B462", "#2C8E82"],
        "notes": "Canonical default Genius Society outfit kit featuring double-layered 5-petal Meihua plum-blossom hairpin, openwork hexagonal celadon-jade waist medallion, curved ruyi-cloud collar clasp & floral-fan sash clasp.",
        "parts": [
            {"id": "H01", "slug": "Plum_Blossom_Filigree_Hairpin", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Hair Bun / Chignon", "mount": "Flush MW_66 hair-clip tunnel + Ø8x2mm magnet pocket", "plate_group": "main",
             "builder": _c023_h01_plum_blossom_hairpin},
            {"id": "H02", "slug": "Hexagonal_Jade_Waist_Medallion", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Front Waist Sash", "mount": "Top eyelet + 3x tassel eyelets + Ø8x2mm magnet + 2x stitch tunnels", "plate_group": "accent",
             "builder": _c023_h02_hexagonal_jade_medallion},
            {"id": "H03", "slug": "Collar_Cloud_Clasp_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
             "zone": "Collarbone / Throat Clasp", "mount": "2x Hidden 10.4mm underside collar-clip bridges + drop eyelet", "plate_group": "main",
             "builder": _c023_h03_curved_collar_cloud_clasp},
            {"id": "H04", "slug": "Floral_Fan_Back_Sash_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Rear Waist Sash", "mount": "28mm brooch pin bay + Ø8x2mm magnet + 2x stitch tunnels", "plate_group": "main",
             "builder": _c023_h04_floral_fan_sash_clasp},
            {"id": "P01", "slug": "Silk_Tassel_Jade_Drop", "qty": 4, "hero": False, "curved": False, "symmetric": True,
             "zone": "Waist & Sleeve Silk Tassels", "mount": "Top/bottom eyelets + flush Ø6x2mm rear magnet pocket", "plate_group": "accent",
             "builder": _c023_p01_silk_tassel_jade_drop},
            {"id": "P02", "slug": "Sleeve_Plum_Blossom_Pin", "qty": 4, "hero": False, "curved": False, "symmetric": True,
             "zone": "Sleeve & Bodice Trim", "mount": "Flush Z=0 sew-in stitch tunnel", "plate_group": "main",
             "builder": _c023_p02_sleeve_blossom_pin},
            {"id": "P03", "slug": "Hairpin_Filigree_Pearl_Bead", "qty": 4, "hero": False, "curved": False, "symmetric": True,
             "zone": "Hairpin Dangles & Tassel Caps", "mount": "Top/bottom wire eyelets + flush Ø6x2mm rear magnet pocket", "plate_group": "accent",
             "builder": _c023_p03_hairpin_pearl_bead},
            {"id": "P04", "slug": "Bodice_Jade_Scroll_Clasp", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Bodice & Shawl Clasps (L/R)", "mount": "2x Flush Ø6x2mm rear magnet pockets", "plate_group": "main",
             "builder": _c023_p04_bodice_scroll_clasp},
        ],
    }


# ===========================================================================
# C024 — TRAILBLAZER (STELLE & CAELUS · ASTRAL EXPRESS)
# ===========================================================================
def _c024_h01_astral_express_ticket_pass() -> mf.Manifold:
    """Iconic gilded Astral Express Train-Ticket Pass lapel badge (precision multi-layer bezel + notches + embossed compass star!)."""
    W, H, Z = 48.0, 94.0, 6.4
    hw, hh = 0.5 * W, 0.5 * H

    # Precision chamfered ticket slab via build123d!
    with bd.BuildPart() as bp:
        with bd.BuildSketch():
            pts = [
                (-hw + 3.5, -hh), (hw - 3.5, -hh), (hw, -hh + 3.5), (hw, hh - 3.5),
                (hw - 3.5, hh), (-hw + 3.5, hh), (-hw, hh - 3.5), (-hw, -hh + 3.5),
            ]
            bd.Polygon(*pts, align=None)
        bd.extrude(amount=Z)
        try:
            bd.chamfer(bp.edges().filter_by(lambda e: abs(e.center().Z - Z) < 0.05), length=1.2)
            bd.chamfer(bp.edges().filter_by(lambda e: abs(e.center().Z) < 0.05), length=0.4)
        except Exception:
            pass
    slab = build123d_to_manifold(bp, tolerance=0.04, angular_tolerance=0.12, name="tb_ticket_slab")

    # Authentic semi-circular railway ticket-punch notches on BOTH sides (at Y = +20 and Y = -18)!
    notch_r = (
        mf.Manifold.cylinder(Z + 4.0, 5.2, 5.2, circular_segments=32).translate([hw + 0.6, 20.0, -1.5])
        + mf.Manifold.cylinder(Z + 4.0, 5.2, 5.2, circular_segments=32).translate([hw + 0.6, -18.0, -1.5])
    )
    slab = slab - mirror_x_union(notch_r)

    # Recessed upper & lower enamel bays (leaving proud gilded horizontal rail-perforation divider bars!)
    bay_top = _chamfered_box(36.0, 21.0, 2.4, bevel=0.45, cx=0.0, cy=32.5, z0=4.7)
    bay_mid = _chamfered_box(32.0, 31.0, 2.4, bevel=0.45, cx=0.0, cy=1.0, z0=4.7)
    bay_bot = _chamfered_box(36.0, 21.0, 2.4, bevel=0.45, cx=0.0, cy=-31.5, z0=4.7)
    body = slab - (bay_top + bay_mid + bay_bot)

    # Crisp raised Astral Express icon relief inside the 3 ticket fields!
    parts: list[mf.Manifold] = [body]
    # 1. Center field: Iconic Astral Express high-res circular rail-compass halo + 12 graduation ticks + 4-pt star!
    ang = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
    ro = np.column_stack([13.2 * np.cos(ang), 1.0 + 13.2 * np.sin(ang)])
    ri = np.column_stack([9.6 * np.cos(ang), 1.0 + 9.6 * np.sin(ang)])
    parts.append(make_beveled_frame_ring(ro, 0.5 * (ro + ri), ri, z_base=4.2, z_outer_lip=5.4, z_ridge=7.4, z_inner_lip=5.4, name="tb_tk_ring"))
    for k in range(12):
        a = k * (math.pi / 6.0)
        parts.append(make_domed_bead_mm(11.4 * math.cos(a), 1.0 + 11.4 * math.sin(a), 1.05, 1.05, z_base=5.0, z_foot=6.8, z_peak=7.9, n_ang=16, n_rad=5))
    parts.append(make_orthogonal_4pt_star_mm(0.0, 1.0, 12.6, 14.8, 14.8, 4.0, 4.0, z_base=4.2, z_skirt=5.6, z_valley=7.2, z_apex=9.4))
    parts.append(make_domed_bead_mm(0.0, 1.0, 3.2, 3.2, z_base=5.2, z_foot=7.8, z_peak=9.8, n_ang=24, n_rad=8))
    # 2. Upper header field: Stylized locomotive grille bars + flanking domed star rivets + corner screws
    for k, y_bar in enumerate((36.5, 32.5, 28.5)):
        w_bar = 26.0 - 4.0 * abs(k - 1)
        parts.append(_chamfered_box(w_bar, 2.2, 2.1, bevel=0.35, cx=0.0, cy=y_bar, z0=4.5))
    parts.append(mirror_x_union(make_domed_bead_mm(14.5, 32.5, 2.0, 2.0, z_base=4.4, z_foot=6.2, z_peak=7.5, n_ang=18, n_rad=6)))
    # 3. Lower ticket stub field: Twin stylized rail-track bars + validation seal + flanking rivets!
    parts.append(_chamfered_box(28.0, 2.2, 2.0, bevel=0.35, cx=0.0, cy=-25.5, z0=4.5))
    parts.append(_chamfered_box(22.0, 2.2, 2.0, bevel=0.35, cx=0.0, cy=-37.5, z0=4.5))
    parts.append(make_beveled_diamond_bezel_mm(0.0, -31.5, 8.6, 4.8, 6.0, 3.4, 3.4, 1.9, z_base=4.3, z_skirt=5.4, z_ridge=7.4, z_groove=5.6))
    parts.append(make_faceted_diamond_gem_mm(0.0, -31.5, 3.2, 1.8, z_base=4.8, z_girdle=6.8, z_apex=8.2))
    parts.append(mirror_x_union(make_domed_bead_mm(13.5, -31.5, 2.0, 2.0, z_base=4.4, z_foot=6.2, z_peak=7.5, n_ang=18, n_rad=6)))
    # 4 corner gilded border hex-bolts + perforation dot rows along both ticket dividers!
    parts.extend([_hex_bolt_boss(sx * 20.4, sy * 43.2, 1.75, 4.4, 7.0) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])
    for dy_p in (20.0, -18.0):
        for px in (-12.0, -6.0, 0.0, 6.0, 12.0):
            parts.append(make_domed_bead_mm(px, dy_p, 1.45, 1.45, z_base=4.8, z_foot=6.1, z_peak=7.3, n_ang=16, n_rad=5))
    # Top lapel-clip hanger bar eyelet
    parts.append(make_jump_ring_eyelet(0.0, hh + 3.2, outer_r=5.2, hole_r=2.5, z_base=0.0, z_top=4.8, bevel=0.75, n_seg=44))

    solid = clip_flat_back_mm(union_all(parts))
    solid = add_flat_brooch_rig_mm(
        solid,
        brooch_xy=(0.0, 1.0), brooch_len=28.0, brooch_axis="y",
        magnets_xy=[(0.0, 28.0, 8.2), (0.0, -28.0, 8.2)],
        stitches_xy=[(-12.0, 1.0), (12.0, 1.0)],
    )
    return _ground_manifold(solid)


def _c024_h02_curved_shoulder_strap_buckle() -> mf.Manifold:
    """Curved Astral Express architectural coat shoulder-strap buckle (from Trailblazer DokiDoki-SR flat-lay!)."""
    hw, hh = 34.0, 39.0
    outer = _subdivide_polygon(np.array([
        [-hw + 6.0, -hh], [hw - 6.0, -hh], [hw, -hh + 8.0], [hw - 2.0, hh - 8.0],
        [hw - 8.0, hh], [-hw + 8.0, hh], [-hw + 2.0, hh - 8.0], [-hw, -hh + 8.0],
    ], dtype=np.float64), max_edge=2.8)
    frame = _beveled_poly(outer, z_thick=7.4, bevel=1.6, bot_bevel=0.4, name="tb_sh_frame")

    # Twin recessed architectural vertical rail bays + top/bottom beveled strap cutout slots!
    bay_r = _chamfered_box(12.5, 48.0, 3.2, bevel=0.6, cx=16.5, cy=0.0, z0=5.0)
    # Central bold interlocking tongue clasp bar with Astral chevron notch
    tongue = _beveled_poly(
        np.array([[-9.5, -34.0], [9.5, -34.0], [11.5, 16.0], [0.0, 34.0], [-11.5, 16.0]], dtype=np.float64),
        z_thick=8.8, bevel=1.5, center_peak_add=0.5, name="tb_sh_tongue",
    )
    chev_cut = _chamfered_box(10.0, 18.0, 2.2, bevel=0.4, cx=0.0, cy=-4.0, z0=7.5)
    # Raised central rail rib + 4 corner tactical socket-head hex bolts!
    rib = _chamfered_box(4.6, 26.0, 2.4, bevel=0.45, cx=0.0, cy=10.0, z0=7.6)
    bolts = union_all([
        _hex_bolt_boss(sx * 24.0, sy, 2.5, 4.0, 8.2) for sx in (-1.0, 1.0) for sy in (-28.0, 28.0)
    ])

    flat = clip_flat_back_mm((frame - mirror_x_union(bay_r)) + (tongue - chev_cut) + rib + bolts)
    bridges = [
        (0.0, 22.0, 24.0, 3.4, 10.5, "y"),
        (0.0, -22.0, 24.0, 3.4, 10.5, "y"),
    ]
    return _wrap_with_clean_bridges(flat, r_horiz=105.0, r_vert=None, bridge_specs=bridges, max_edge_mm=1.7)


def _c024_h03_curved_thigh_strap_clip() -> mf.Manifold:
    """Curved titanium/silver Astral Express diagonal thigh-strap tactical clip."""
    hw, hh = 46.0, 24.0
    outer = _subdivide_polygon(np.array([
        [-hw + 9.0, -hh], [hw - 9.0, -hh], [hw, -hh + 8.0], [hw, hh - 8.0],
        [hw - 9.0, hh], [-hw + 9.0, hh], [-hw, hh - 8.0], [-hw, -hh + 8.0],
    ], dtype=np.float64), max_edge=2.8)
    body = _beveled_poly(outer, z_thick=7.4, bevel=1.6, bot_bevel=0.4, name="tb_th_body")
    # Recessed tactical center window bay + angled side strap-capture notches
    bay = _chamfered_box(44.0, 24.0, 2.8, bevel=0.55, cx=0.0, cy=0.0, z0=5.4)
    # Side knurled thumb-release tabs protruding along ±X
    ear_r = _chamfered_box(7.5, 16.0, 6.2, bevel=0.9, cx=hw + 1.5, cy=0.0, z0=0.4)
    knurls_r = union_all([
        mf.Manifold.cube([3.2, 1.2, 8.0], center=True).translate([hw + 5.2, float(ky), 3.6])
        for ky in (-4.8, -1.6, 1.6, 4.8)
    ])
    # Raised Astral Express twin speed-bars & central compass diamond inside bay + 4 hex bolts!
    bars = union_all([
        _chamfered_box(36.0, 3.2, 2.2, bevel=0.4, cx=0.0, cy=sy, z0=5.0) for sy in (-6.0, 6.0)
    ])
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 8.8, 9.6, 9.6, 3.2, 3.2, z_base=4.8, z_skirt=6.4, z_valley=7.6, z_apex=9.4)
    bolts = union_all([
        _hex_bolt_boss(sx * 33.5, sy, 2.3, 4.0, 8.0) for sx in (-1.0, 1.0) for sy in (-13.5, 13.5)
    ])

    flat = clip_flat_back_mm((body - bay) + mirror_x_union(ear_r - knurls_r) + bars + star + bolts)
    bridges = [
        (-24.0, 0.0, 22.0, 3.4, 10.5, "x"),
        (24.0, 0.0, 22.0, 3.4, 10.5, "x"),
    ]
    return _wrap_with_clean_bridges(flat, r_horiz=96.0, r_vert=None, bridge_specs=bridges, max_edge_mm=1.6)


def _c024_p01_coat_gold_button() -> mf.Manifold:
    """Turned Astral Express chamfered coat button with raised 4-pt compass emblem & flush stitch tunnel."""
    disc = _beveled_poly(_regular_poly(36, 13.0), z_thick=4.8, bevel=1.1, name="tb_btn")
    bay = mf.Manifold.cylinder(1.6, 9.2, 10.0, circular_segments=32).translate([0.0, 0.0, 3.6])
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 8.4, 8.4, 8.4, 2.6, 2.6, z_base=2.8, z_skirt=4.0, z_valley=5.0, z_apex=6.6)
    solid = clip_flat_back((disc - bay) + star, z_min=0.0)
    solid = apply_recessed_stitch_tunnel(solid, 0.0, 0.0, bar_width=3.2, bar_thick=1.35, tunnel_w=2.4, tunnel_h=1.45, pocket_len=2.4, axis="x")
    return _ground_manifold(solid)


def _c024_p02_collar_pinch_tip() -> mf.Manifold:
    """Stepped metallic Astral Express jacket collar pinch tip with click-in clip slot."""
    pts = np.array([
        [0.0, -17.0], [18.0, 4.0], [16.0, 16.0], [0.0, 12.0], [-16.0, 16.0], [-18.0, 4.0]
    ], dtype=np.float64)
    base = _beveled_poly(pts, z_thick=5.2, bevel=1.2, name="tb_col_tip")
    stripe = _chamfered_box(5.6, 22.0, 6.2, bevel=0.8, cx=0.0, cy=-1.0, z0=0.0)
    bolt = _hex_bolt_boss(0.0, 6.0, 2.4, 3.0, 6.8) + mirror_x_union(_hex_bolt_boss(11.0, 6.5, 2.0, 3.0, 6.4))
    solid = clip_flat_back(base + stripe + bolt, z_min=0.0)
    solid = apply_click_in_clip_slot(solid, 0.0, -2.0, tang_w=6.2, tang_h=2.2, slot_depth_y=11.0, z_floor=1.2, open_dir="+y")
    return _ground_manifold(solid)


def _c024_p03_sleeve_strap_keeper() -> mf.Manifold:
    """Chamfered Astral Express sleeve & hem strap keeper loop with beveled webbing slot."""
    base = _chamfered_box(40.0, 20.0, 6.8, bevel=1.2, cx=0.0, cy=0.0, z0=0.0)
    slot = _beveled_slot_cutter(23.0, 6.2, 0.0, 6.8, flare=0.8, cx=0.0, cy=0.0)
    rib = _chamfered_box(36.0, 3.0, 1.8, bevel=0.35, cx=0.0, cy=6.8, z0=5.6) + _chamfered_box(36.0, 3.0, 1.8, bevel=0.35, cx=0.0, cy=-6.8, z0=5.6)
    bolts = mirror_x_union(_hex_bolt_boss(15.5, 0.0, 2.2, 3.6, 7.4))
    solid = clip_flat_back((base - slot) + rib + bolts, z_min=0.0)
    return _ground_manifold(solid)


def _c024_h04_astral_compass_medallion() -> mf.Manifold:
    """Iconic round golden Astral Express pocket-compass belt pendant (from Trailblazer DokiDoki-SR hardware closeup!)."""
    ang = np.linspace(0.0, 2.0 * math.pi, 60, endpoint=False)
    disc = _beveled_poly(_regular_poly(60, 32.0), z_thick=7.4, bevel=1.6, name="tb_cmp_disc")
    bay = mf.Manifold.cylinder(2.6, 23.5, 25.0, circular_segments=56).translate([0.0, 0.0, 5.2])
    # Raised concentric stepped compass bezel + 12 perimeter tick rivets
    ro = np.column_stack([26.8 * np.cos(ang), 26.8 * np.sin(ang)])
    ri = np.column_stack([22.5 * np.cos(ang), 22.5 * np.sin(ang)])
    ring = make_beveled_frame_ring(ro, 0.5 * (ro + ri), ri, z_base=4.0, z_outer_lip=6.6, z_ridge=8.6, z_inner_lip=6.4, name="tb_cmp_ring")
    ticks = union_all([
        make_domed_bead_mm(28.5 * math.cos(k * math.pi / 6.0), 28.5 * math.sin(k * math.pi / 6.0), 1.8, 1.8, z_base=4.0, z_foot=6.8, z_peak=8.2, n_ang=16, n_rad=5)
        for k in range(12)
    ])
    # Iconic Astral Express diagonal twin rail-bar & 4-pt star emblem inside dial!
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 19.5, 21.0, 21.0, 5.8, 5.8, z_base=4.2, z_skirt=5.8, z_valley=7.6, z_apex=10.6)
    gem = make_domed_bead_mm(0.0, 0.0, 6.4, 6.4, z_base=5.0, z_foot=7.8, z_peak=11.0, n_ang=28, n_rad=9)
    # Pocket-watch top crown neck & reinforced chain bail loop
    neck = _chamfered_box(10.0, 10.0, 6.2, bevel=1.0, cx=0.0, cy=33.5, z0=0.0)
    bail = make_jump_ring_eyelet(0.0, 41.5, outer_r=7.0, hole_r=3.4, z_base=0.0, z_top=5.6, bevel=0.9, n_seg=40)
    solid = clip_flat_back_mm((disc - bay) + ring + ticks + star + gem + neck + bail)
    solid = add_flat_brooch_rig_mm(solid, brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(0.0, 16.0), (0.0, -16.0)])
    return _ground_manifold(solid)


def _c024_p04_coat_hem_rail_badge() -> mf.Manifold:
    """Chamfered Astral Express hexagonal coat-hem rail badge with rear magnet pocket."""
    pts = _regular_poly(6, 20.0, 22.0, phase_deg=90.0)
    base = _beveled_poly(pts, z_thick=5.2, bevel=1.2, name="tb_hem_hex")
    bay = _beveled_poly(_offset_polygon_inward(pts, 4.2), z_thick=1.8, bevel=0.4, z_base=3.8, bot_bevel=0.0, name="tb_hem_bay")
    bars = union_all([_chamfered_box(18.0, 3.0, 2.0, bevel=0.35, cx=0.0, cy=sy, z0=3.6) for sy in (-5.0, 0.0, 5.0)])
    solid = clip_flat_back((base - bay) + bars, z_min=0.0)
    solid = apply_magnet_pocket(solid, 0.0, 0.0, dia=8.2, depth=1.95)
    return _ground_manifold(solid)


def build_c024_spec() -> dict:
    return {
        "code": "C024",
        "slug": "Trailblazer_Stelle_Caelus",
        "name": "Trailblazer (Stelle & Caelus · Astral Express)",
        "palette": ["#D8B256", "#303642"],
        "notes": "Canonical Astral Express dual-protagonist kit (Stelle & Caelus) anchored by the iconic gilded Train-Ticket Pass lapel badge, pocket-compass belt medallion, architectural shoulder-strap buckle & curved titanium thigh-strap clip.",
        "parts": [
            {"id": "H01", "slug": "Astral_Express_Ticket_Pass_Badge", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Left Chest Lapel (Iconic Pass)", "mount": "Top clip eyelet + 28mm brooch pin bay + 2x Ø8x2mm magnets + 2x stitch tunnels", "plate_group": "main",
             "builder": _c024_h01_astral_express_ticket_pass},
            {"id": "H02", "slug": "Coat_Shoulder_Strap_Buckle_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
             "zone": "Coat Shoulder Epaulette Strap", "mount": "2x Hidden 24mm underside coat-strap bridges", "plate_group": "main",
             "builder": _c024_h02_curved_shoulder_strap_buckle},
            {"id": "H03", "slug": "Thigh_Strap_Tactical_Clip_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
             "zone": "Thigh Belt Tactical Harness", "mount": "2x Hidden 22mm underside webbing strap bridges", "plate_group": "accent",
             "builder": _c024_h03_curved_thigh_strap_clip},
            {"id": "H04", "slug": "Astral_Compass_Belt_Medallion", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Waist Chain Pocket Medallion", "mount": "Top chain bail + 28mm brooch bay + Ø8x2mm magnet + 2x stitch tunnels", "plate_group": "main",
             "builder": _c024_h04_astral_compass_medallion},
            {"id": "P01", "slug": "Astral_Express_Coat_Button", "qty": 6, "hero": False, "curved": False, "symmetric": True,
             "zone": "Jacket Front & Cuffs", "mount": "Flush Z=0 sew-in shank stitch tunnel", "plate_group": "main",
             "builder": _c024_p01_coat_gold_button},
            {"id": "P02", "slug": "Jacket_Collar_Pinch_Tip", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Coat Collar Points (L/R)", "mount": "Hidden rear click-in collar pinch-clip slot", "plate_group": "main",
             "builder": _c024_p02_collar_pinch_tip},
            {"id": "P03", "slug": "Sleeve_Strap_Keeper", "qty": 4, "hero": False, "curved": False, "symmetric": True,
             "zone": "Sleeve & Hem Straps", "mount": "Integrated beveled 22mm webbing pass-through slot", "plate_group": "accent",
             "builder": _c024_p03_sleeve_strap_keeper},
            {"id": "P04", "slug": "Coat_Hem_Rail_Badge", "qty": 4, "hero": False, "curved": False, "symmetric": True,
             "zone": "Coat Hem & Pocket Trim", "mount": "Flush Ø8x2mm rear magnet pocket", "plate_group": "accent",
             "builder": _c024_p04_coat_hem_rail_badge},
        ],
    }


# ---------------------------------------------------------------------------
# 2. Batch Registry, Visual Collage Stitcher & CLI Entrypoint
# ---------------------------------------------------------------------------
BATCH_SPEC_BUILDERS: dict[str, Callable[[], dict]] = {
    "C013": build_c013_spec,
    "C014": build_c014_spec,
    "C015": build_c015_spec,
    "C016": build_c016_spec,
    "C017": build_c017_spec,
    "C018": build_c018_spec,
    "C019": build_c019_spec,
    "C020": build_c020_spec,
    "C021": build_c021_spec,
    "C022": build_c022_spec,
    "C023": build_c023_spec,
    "C024": build_c024_spec,
}


def stitch_heroes_collage(codes: list[str], out_jpg: Path) -> Path:
    """Stitch all `05_MW_101_C*_Bespoke_Heroes_Proof.png` into ONE compact 1280px visual verification collage."""
    series_root = get_series_root("MW_101")
    panels: list[tuple[str, Path]] = []
    for code in codes:
        matches = sorted(series_root.glob(f"{code}_*/07_Real_Print_Photos/05_MW_101_{code}_Bespoke_Heroes_Proof.png"))
        if matches:
            panels.append((code, matches[0]))

    if not panels:
        raise FileNotFoundError("No 05_MW_101_C*_Bespoke_Heroes_Proof.png renders found to stitch!")

    cols = 2
    rows = (len(panels) + cols - 1) // cols
    cell_w = 640
    # Compute uniform scaled cell height preserving aspect ratio
    sample_im = Image.open(panels[0][1])
    cell_h = int(round(cell_w * sample_im.height / max(sample_im.width, 1)))
    cell_h = max(320, min(cell_h, 420))
    hdr_h = 44

    canvas = Image.new("RGB", (cols * cell_w, hdr_h + rows * cell_h), (14, 16, 22))
    draw = ImageDraw.Draw(canvas)
    draw.rectangle([0, 0, canvas.width, hdr_h], fill=(28, 34, 52))
    draw.text(
        (14, 14),
        f"MW_101 Honkai: Star Rail Batch 2 (C013-C024) — Bespoke Heroes Visual QA Collage ({len(panels)} Characters)",
        fill=(255, 226, 122),
    )

    for idx, (code, p_png) in enumerate(panels):
        r, c = divmod(idx, cols)
        x0, y0 = c * cell_w, hdr_h + r * cell_h
        im = Image.open(p_png).convert("RGB")
        im.thumbnail((cell_w - 8, cell_h - 8), Image.Resampling.LANCZOS)
        canvas.paste(im, (x0 + (cell_w - im.width) // 2, y0 + (cell_h - im.height) // 2))
        draw.rectangle([x0 + 2, y0 + 2, x0 + cell_w - 3, y0 + cell_h - 3], outline=(62, 74, 98), width=1)

    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_jpg, format="JPEG", quality=90)
    print(f"\n[COLLAGE OK] Saved 1280px heroes collage: {out_jpg} ({canvas.width}x{canvas.height} px)", flush=True)
    return out_jpg


def main() -> None:
    parser = argparse.ArgumentParser(description="MW_101 Honkai: Star Rail Batch 2 (C013-C024) Builder")
    parser.add_argument("--refs-only", action="store_true", help="Pull canonical references only")
    parser.add_argument("--chars", type=str, default="", help="Comma-separated codes (e.g. C013,C014); defaults to all C013-C024")
    parser.add_argument("--no-render", action="store_true", help="Skip Blender 5.2 renders (geometry & .3mf QA only)")
    parser.add_argument("--collage-only", action="store_true", help="Only stitch heroes collage from existing renders")
    args = parser.parse_args()

    selected = [c.strip().upper() for c in args.chars.split(",") if c.strip()] if args.chars else list(BATCH_SPEC_BUILDERS.keys())

    if args.refs_only:
        q_sel = [q for q in REF_QUERIES if q.code in selected]
        proof_out = Path(tempfile.gettempdir()) / "mw101_b2_refs_proof.png"
        res = pull_series_references("MW_101", q_sel, proof_out=proof_out, max_imgs_per_char=6)
        found = sum(1 for r in res.values() if r["status"] == "FOUND")
        print(f"\nReference pull complete: {found}/{len(q_sel)} FOUND")
        return

    collage_path = Path(tempfile.gettempdir()) / "mw101_b2_heroes_collage.jpg"
    if args.collage_only:
        stitch_heroes_collage(selected, collage_path)
        return

    summary_rows: list[dict] = []
    for code in selected:
        spec = BATCH_SPEC_BUILDERS[code]()
        manifest = run_series_character_build(
            "MW_101",
            spec,
            render_blender=not args.no_render,
            write_listing=True,
            strict_qa=True,
            rebuild_series_index_after=False,
        )
        b3 = manifest.get("bambu_3mf_profile") or {}
        summary_rows.append({
            "code": code,
            "character": manifest["character"],
            "stls": manifest["total_unique_stls"],
            "pcs": manifest["total_printed_pieces"],
            "pla_g": manifest["total_full_costume_pla_g"],
            "plates": b3.get("plate_count", 0),
            "flagged": len(manifest.get("flagged_complex_for_manual_sculpt", [])),
            "qa": "PASS" if manifest.get("qa_audit", {}).get("passed") else "FAIL",
        })

    print("\n" + "=" * 96)
    print("MW_101 BATCH 2 (C013-C024) COMPLETION SUMMARY")
    print("=" * 96)
    for row in summary_rows:
        print(
            f"  {row['code']} | {row['character']:46s} | STLs={row['stls']} | Pcs={row['pcs']:2d} | "
            f"PLA={row['pla_g']:6.1f}g | 3MF={row['plates']}p | Flag={row['flagged']} | {row['qa']}"
        )

    if not args.no_render and len(summary_rows) > 0:
        stitch_heroes_collage(selected, collage_path)


if __name__ == "__main__":
    main()
