#!/usr/bin/env python3
"""
MW_114 — Hollow Knight & Hollow Knight: Silksong Complete 9-Pack Cosplay Accessory Suite
(`C001`–`C008` Iconic Character Kits + `C009` Top-12 Geometric Charm Pin & Magnet Set)
========================================================================================
Museum-Grade Zero-Tripo Procedural 3D Cosplay CAD Suite (`@CosplayDad3D`) — Team Cherry GREEN!

Strict Engineering Standards:
  - 100% scratch-built parametric CAD (`manifold3d`, `build123d`, `scipy`, `numpy`), 0 Tripo 3D.
  - 100% solid FDM printable (0 clear/resin parts, crisp paint V-grooves, dead-flat Z=0 backs or
    Face-UP +Z 2-axis ergonomic mannequin dome/limb warps fitted to `Adult_Cosplay_Head_Mannequin_mm.stl`).
  - All 7 wearable masks (`C001`–`C006`, `C008`) include an exact `+2` topological genus Rigged
    (`H01a`) + Clean (`H01b`, `optional_clean=True`) pair (`IPD = 64 mm`, twin/six open beveled
    eye apertures, zero exterior cheek poke-through, strictly <= 224.0 mm XY, pairwise distinctness
    >= 4.0 mm).
  - ZERO `refine_to_length()` flat-face subdivision padding: every Hero STL achieves >= 2,000
    genuine triangles and `uniq_normals >= 200` (`tris/coplanar_facets <= 10.0`) strictly through
    real C^2 sculpted ribbons, quarter-round perimeter bevels, fluted bands, faceted gems, domed
    pearls, and anatomical curvature.
  - Strict `0/0/0/0` watertight 2-manifold QA (`strict_qa=True`), CLI-verified native Bambu Studio
    256x256mm multi-plate `.3mf`, Blender 5.2 Complete Catalog & Bespoke Heroes proofs, and
    series index rebuild (`rebuild_series_index("MW_114")`).

Usage:
  python scripts/mw114_hollow_knight_c001_c009.py --pull-refs-only
  python scripts/mw114_hollow_knight_c001_c009.py --geom-check
  python scripts/mw114_hollow_knight_c001_c009.py [--only C001 C002 ...] [--no-render]
  python scripts/mw114_hollow_knight_c001_c009.py --collage-only
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import math
import sys
import tempfile
import time
import urllib.request
from pathlib import Path
from typing import Any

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
    _beveled_bar_2d,
    _beveled_frame_from_poly,
    _beveled_polygon_prism,
    _ensure_ccw,
    _faceted_radial_spike,
    _ground_manifold,
    _make_clean_underside_bridge,
    _offset_polygon_inward,
    _subdivide_polygon,
)
from cosplay_ref_puller import CharacterRefQuery, pull_series_references
from cosplay_series_engine import (
    _check_flat_rear_mount_cavity,
    _compute_mesh_genus_and_euler,
    audit_series_distinctness,
    get_series_root,
    rebuild_series_index,
    run_series_character_build,
)
from cosplay_techwear_and_tactical_primitives import (
    _beveled_poly,
    _beveled_slot_cutter,
    _chamfered_box,
    make_witcher_or_heraldic_medallion,
)
from genshin_hardware_primitives import (
    apply_brooch_pin_channel,
    apply_click_in_clip_slot,
    apply_magnet_pocket,
    apply_recessed_stitch_tunnel,
    build_click_in_collar_pinch_clip,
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
    prof_acanthus_blade,
    prof_baroque_keel,
    prof_concave_fluted_band,
)

SERIES_CODE = "MW_114"


# ===========================================================================
# 0. Canonical Reference Queries (`C001`–`C009`, Official Team Cherry Canon)
# ===========================================================================
def get_mw114_ref_queries() -> list[CharacterRefQuery]:
    return [
        CharacterRefQuery(
            code="C001",
            slug="Hornet",
            name="Hornet (Hollow Knight: Silksong)",
            search_terms=["hornet"],
            wiki_titles=[],
            direct_urls=[
                ("silksong_official", "https://static.tvtropes.org/pmwiki/pub/images/slksng_hornet.png"),
                ("hk_official_boss", "https://raw.githubusercontent.com/zheyuanzhou/Hollow-Knight-Resources/master/HK_Character%20Promotional%20Art/boss_hornet.png"),
                ("hk_official_boss2", "https://raw.githubusercontent.com/zheyuanzhou/Hollow-Knight-Resources/master/HK_Character%20Promotional%20Art/boss_hornet_02.png"),
                ("silksong_banner", "https://images.squarespace-cdn.com/content/v1/606d4bb793879d12d807d4c8/1618988252161-50HJPZWN80NSUEDGDHMT/Hornet_banner_wide-1.jpg"),
            ],
        ),
        CharacterRefQuery(
            code="C002",
            slug="The_Knight",
            name="The Knight (Hollow Knight)",
            search_terms=["knight"],
            wiki_titles=[],
            direct_urls=[
                ("knight_official", "https://raw.githubusercontent.com/zheyuanzhou/Hollow-Knight-Resources/master/HK_Character%20Promotional%20Art/char_knight.png"),
                ("knight_action", "https://raw.githubusercontent.com/zheyuanzhou/Hollow-Knight-Resources/master/HK_Character%20Promotional%20Art/char_knight_action.png"),
                ("hk_cover_art", "https://static.tvtropes.org/pmwiki/pub/images/hollow_knight_2026_cover_art.jpg"),
                ("knight_godmaster", "https://raw.githubusercontent.com/zheyuanzhou/Hollow-Knight-Resources/master/HK_Character%20Promotional%20Art/knight_godmaster.png"),
            ],
        ),
        CharacterRefQuery(
            code="C003",
            slug="Lace",
            name="Lace (Hollow Knight: Silksong)",
            search_terms=["lace"],
            wiki_titles=[],
            direct_urls=[
                ("lace_official", "https://static.tvtropes.org/pmwiki/pub/images/silksong_lace.png"),
                ("fangamer_lace_pin", "https://cdn.shopify.com/s/files/1/0014/1962/files/product_SILK_lace_pin_designview.png?v=1792519397"),
            ],
        ),
        CharacterRefQuery(
            code="C004",
            slug="Troupe_Master_Grimm",
            name="Troupe Master Grimm (Hollow Knight)",
            search_terms=["grimm"],
            wiki_titles=[],
            direct_urls=[
                ("grimm_troupe_official", "https://static.tvtropes.org/pmwiki/pub/images/the_grimm_troupe.png"),
                ("nightmare_king_official", "https://static.tvtropes.org/pmwiki/pub/images/b_nightmare_king.png"),
                ("fangamer_grimm_pin", "https://cdn.shopify.com/s/files/1/0014/1962/products/product_hk_grimm_lapel_designview.png?v=1571159128"),
                ("nightmare_heart_official", "https://static.tvtropes.org/pmwiki/pub/images/hk_nightmares_heart.png"),
            ],
        ),
        CharacterRefQuery(
            code="C005",
            slug="Pure_Vessel",
            name="Pure Vessel / The Hollow Knight (Hollow Knight)",
            search_terms=["pure vessel", "hollow knight"],
            wiki_titles=[],
            direct_urls=[
                ("pure_vessel_official", "https://static.tvtropes.org/pmwiki/pub/images/b_pure_vessel_4.png"),
                ("hollow_knight_official", "https://static.tvtropes.org/pmwiki/pub/images/hk_hollow_knight.png"),
                ("hk_vessels_official", "https://static.tvtropes.org/pmwiki/pub/images/hk_vessels.png"),
            ],
        ),
        CharacterRefQuery(
            code="C006",
            slug="Quirrel",
            name="Quirrel (Hollow Knight)",
            search_terms=["quirrel"],
            wiki_titles=[],
            direct_urls=[
                ("quirrel_official", "https://raw.githubusercontent.com/zheyuanzhou/Hollow-Knight-Resources/master/HK_Character%20Promotional%20Art/npc_quirrel.png"),
                ("fangamer_quirrel_pin", "https://cdn.shopify.com/s/files/1/0014/1962/products/product_HK_quirrel_lapel_designview.png?v=1573057835"),
            ],
        ),
        CharacterRefQuery(
            code="C007",
            slug="Shakra_And_Sherma",
            name="Shakra & Sherma (Hollow Knight: Silksong)",
            search_terms=["shakra", "sherma"],
            wiki_titles=[],
            direct_urls=[
                ("shakra_official", "https://static.tvtropes.org/pmwiki/pub/images/silksong_shakra.png"),
                ("sherma_official", "https://static.tvtropes.org/pmwiki/pub/images/npc_sherma.png"),
                ("fangamer_shakra_pin", "https://cdn.shopify.com/s/files/1/0014/1962/files/product_SILK_shakra_pin_designview.png?v=1792524391"),
                ("fangamer_sherma_pin", "https://cdn.shopify.com/s/files/1/0014/1962/files/product_SILK_sherma_pin_designview.png?v=1792526165"),
            ],
        ),
        CharacterRefQuery(
            code="C008",
            slug="Mantis_Lords",
            name="Mantis Lords / Sisters of Battle (Hollow Knight)",
            search_terms=["mantis lords"],
            wiki_titles=[],
            direct_urls=[
                ("mantis_lords_official", "https://raw.githubusercontent.com/zheyuanzhou/Hollow-Knight-Resources/master/HK_Character%20Promotional%20Art/boss_mantis_lords.png"),
                ("sisters_of_battle", "https://static.tvtropes.org/pmwiki/pub/images/hollow_knight_sisters_of_battle.png"),
            ],
        ),
        CharacterRefQuery(
            code="C009",
            slug="Hallownest_Charm_Collection",
            name="Hallownest Master Charm Collection (Top-12 Pins & Magnets)",
            search_terms=["charms"],
            wiki_titles=[],
            direct_urls=[
                ("fangamer_pin_combo", "https://cdn.shopify.com/s/files/1/0014/1962/products/product_hk_pin_combo_designview_3dff590c-73d0-4849-b892-3eff6c608d74.png?v=1583778871"),
                ("fangamer_bug_pins_s1", "https://cdn.shopify.com/s/files/1/0014/1962/products/product_HK_bug-heads_series1_pinset_designview.png?v=1605338875"),
                ("fangamer_bug_pins_s2", "https://cdn.shopify.com/s/files/1/0014/1962/products/product_HK_bug-heads_series2_pinset_designview.png?v=1605339097"),
            ],
        ),
    ]


# ===========================================================================
# 1. Core Sculpting & Non-Convex Ergonomic Mask CAD Helpers
# ===========================================================================
def _spline_chain(segments: list[tuple[list[tuple[float, float]], int]]) -> np.ndarray:
    """
    Evaluate piecewise C^2 CubicSpline curves meeting cleanly at sharp cusps
    (e.g., horn tips & crown notches). Each item is `(pts, n_samples)`.
    """
    all_pts: list[np.ndarray] = []
    for idx, (pts_raw, n_samp) in enumerate(segments):
        arr = np.asarray(pts_raw, dtype=np.float64)
        if len(arr) == 2:
            t = np.linspace(0.0, 1.0, max(3, int(n_samp)))
            seg = (1.0 - t)[:, None] * arr[0] + t[:, None] * arr[1]
        else:
            diffs = np.diff(arr, axis=0)
            s = np.concatenate([[0.0], np.cumsum(np.hypot(diffs[:, 0], diffs[:, 1]))])
            s /= max(s[-1], 1e-9)
            t = np.linspace(0.0, 1.0, max(5, int(n_samp)))
            seg = np.column_stack([
                CubicSpline(s, arr[:, 0], bc_type="natural")(t),
                CubicSpline(s, arr[:, 1], bc_type="natural")(t),
            ])
        if idx > 0 and len(all_pts) > 0:
            seg = seg[1:]
        all_pts.append(seg)
    return np.vstack(all_pts)


def _mirror_right_contour_to_ccw(right_pts: np.ndarray) -> np.ndarray:
    """
    Mirror a right-side (`X >= 0`, starting on `X=0` at top/notch and ending on `X=0` at chin)
    smooth contour cleanly across `X = 0` into a duplicate-free CCW closed polygon.
    """
    arr = np.asarray(right_pts, dtype=np.float64).copy()
    arr[np.abs(arr[:, 0]) < 1e-3, 0] = 0.0
    left = []
    for p in arr[::-1]:
        if abs(p[0]) > 1e-3:
            left.append([-p[0], p[1]])
    full = np.vstack([arr, np.asarray(left, dtype=np.float64)]) if left else arr
    cleaned = [full[0]]
    for p in full[1:]:
        if float(np.hypot(p[0] - cleaned[-1][0], p[1] - cleaned[-1][1])) > 0.08:
            cleaned.append(p)
    if len(cleaned) > 2 and float(np.hypot(cleaned[0][0] - cleaned[-1][0], cleaned[0][1] - cleaned[-1][1])) < 0.08:
        cleaned.pop()
    return _ensure_ccw(np.asarray(cleaned, dtype=np.float64))


def _build_quarter_round_nonconvex_slab(
    outer_ccw: np.ndarray,
    thick: float = 5.2,
    bev_top: float = 1.9,
    bev_bot: float = 0.55,
    n_top_steps: int = 7,
) -> mf.Manifold:
    """
    Build a 100% self-intersection-free, quarter-round filleted slab from ANY arbitrary
    non-convex 2D CCW polygon (inward-curling horns, forked antlers, scalloped bat wings,
    mantis blades) using Clipper2 `CrossSection.offset(..., JoinType.Round)`.
    """
    cs_full = mf.CrossSection([_ensure_ccw(outer_ccw)])
    slabs: list[mf.Manifold] = []

    # Comfort rear chamfer (Z = 0 .. bev_bot)
    cs_b0 = cs_full.offset(-bev_bot, mf.JoinType.Round)
    cs_b1 = cs_full.offset(-0.42 * bev_bot, mf.JoinType.Round)
    if not cs_b0.is_empty():
        slabs.append(mf.Manifold.extrude(cs_b0, 0.55 * bev_bot + 0.12))
    if not cs_b1.is_empty():
        slabs.append(mf.Manifold.extrude(cs_b1, 0.55 * bev_bot + 0.14).translate([0.0, 0.0, 0.48 * bev_bot]))

    # Core full-contour wall
    z_core_0 = max(0.35, 0.85 * bev_bot)
    z_core_1 = thick - bev_top + 0.12
    slabs.append(mf.Manifold.extrude(cs_full, max(0.8, z_core_1 - z_core_0)).translate([0.0, 0.0, z_core_0]))

    # Smooth quarter-round sculpted exterior bevel (n_top_steps slices along arc)
    z_prev = thick - bev_top
    for k in range(1, n_top_steps + 1):
        frac = k / float(n_top_steps)
        ang = frac * 0.46 * math.pi
        inset = bev_top * (1.0 - math.cos(ang))
        z_hi = (thick - bev_top) + bev_top * math.sin(ang)
        cs_k = cs_full.offset(-inset, mf.JoinType.Round)
        if cs_k.is_empty():
            break
        z_lo = max(z_core_0, z_prev - 0.18)
        slabs.append(mf.Manifold.extrude(cs_k, max(0.22, z_hi - z_lo)).translate([0.0, 0.0, z_lo]))
        z_prev = z_hi

    return union_all(slabs)


def _make_beveled_eye_cutter(
    eye_poly_R: np.ndarray,
    thick: float = 5.2,
    front_flare: float = 1.15,
    back_flare: float = 1.07,
) -> mf.Manifold:
    """Create a symmetrically mirrored 3-tier flared bevel eye-aperture cutter."""
    ep = _ensure_ccw(np.asarray(eye_poly_R, dtype=np.float64))
    if float(ep[:, 0].mean()) < 0.0:
        ep[:, 0] = -ep[:, 0]
        ep = _ensure_ccw(ep)
    c = ep.mean(axis=0)
    e_back = c + back_flare * (ep - c)
    e_front = c + front_flare * (ep - c)
    cut_r = make_prism_from_rings(
        rings_xy=[e_back, ep, ep, e_front, e_front],
        rings_z=[-1.8, 0.65, thick - 1.35, thick + 0.75, thick + 8.5],
        close_bot_pt=[float(c[0]), float(c[1]), -1.8],
        close_top_pt=[float(c[0]), float(c[1]), thick + 8.5],
        name="hk_eye_cut",
    )
    return mirror_x_union(cut_r)


def _ellipse_poly(cx: float, cy: float, rx: float, ry: float, rot_deg: float = 0.0, n_seg: int = 36) -> np.ndarray:
    ang = np.linspace(0.0, 2.0 * math.pi, n_seg, endpoint=False)
    x = rx * np.cos(ang)
    y = ry * np.sin(ang)
    if abs(rot_deg) > 1e-6:
        r = math.radians(rot_deg)
        c, s = math.cos(r), math.sin(r)
        xr = c * x - s * y
        yr = s * x + c * y
        x, y = xr, yr
    return _ensure_ccw(np.column_stack([cx + x, cy + y]))


def _almond_poly(
    cx: float, cy: float, rx: float, ry: float, rot_deg: float = 0.0, pinch: float = 0.35, n_seg: int = 36
) -> np.ndarray:
    """Smooth pointed almond / insectoid eye aperture polygon."""
    ang = np.linspace(0.0, 2.0 * math.pi, n_seg, endpoint=False)
    x = rx * np.cos(ang)
    y = ry * np.sin(ang) * (1.0 - pinch * (np.cos(ang) ** 2))
    if abs(rot_deg) > 1e-6:
        r = math.radians(rot_deg)
        c, s = math.cos(r), math.sin(r)
        xr = c * x - s * y
        yr = s * x + c * y
        x, y = xr, yr
    return _ensure_ccw(np.column_stack([cx + x, cy + y]))


def _centerline_ribbon(
    spine_pts: list[tuple[float, float]],
    half_widths: list[float],
    profile_fn,
    n_s: int = 52,
    n_u: int = 22,
    z_base: float = 0.2,
    min_tip_w_mm: float = 0.9,
    name: str = "spine_rib",
) -> mf.Manifold:
    """Convert a 2D centerline + half-width list into a paired-boundary C^2 sculpted ribbon."""
    pts = np.asarray(spine_pts, dtype=np.float64)
    hw = np.asarray(half_widths, dtype=np.float64)
    assert len(pts) == len(hw) and len(pts) >= 3
    L_pts = np.zeros_like(pts)
    R_pts = np.zeros_like(pts)
    for i in range(len(pts)):
        if i == 0:
            t = pts[1] - pts[0]
        elif i == len(pts) - 1:
            t = pts[-1] - pts[-2]
        else:
            t = pts[i + 1] - pts[i - 1]
        tl = max(float(np.hypot(t[0], t[1])), 1e-9)
        nx, ny = -t[1] / tl, t[0] / tl
        L_pts[i] = [pts[i, 0] + hw[i] * nx, pts[i, 1] + hw[i] * ny]
        R_pts[i] = [pts[i, 0] - hw[i] * nx, pts[i, 1] - hw[i] * ny]
    return clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            L_pts, R_pts, profile_fn,
            n_s=n_s, n_u=n_u, z_base=z_base, min_tip_w_mm=min_tip_w_mm, name=name,
        )
    )


def _beveled_ring_ribbon_circle(
    cx: float, cy: float, r_in: float, r_out: float,
    z_foot: float = 1.6, z_peak: float = 5.4, n_seg: int = 64, n_u: int = 24,
    z_base: float = -0.5, fluted: bool = False, z_floor: float = 3.8, name: str = "ring",
) -> mf.Manifold:
    ang = np.linspace(0.0, 2.0 * math.pi, n_seg, endpoint=False)
    ca, sa = np.cos(ang), np.sin(ang)
    p_in = np.column_stack([cx + r_in * ca, cy + r_in * sa])
    p_out = np.column_stack([cx + r_out * ca, cy + r_out * sa])
    prof = (
        prof_concave_fluted_band(z_foot=z_foot, z_rim_in=z_peak, z_rim_out=z_peak + 0.2, z_floor=z_floor)
        if fluted
        else prof_baroque_keel(z_foot=z_foot, z_peak_fn=z_peak, sharpness=0.55)
    )
    return clip_flat_back_mm(build_closed_ring_ribbon_mm(p_in, p_out, prof, n_u=n_u, z_base=z_base, name=name))


def _apply_standard_charm_back(
    body: mf.Manifold,
    w_mm: float,
    h_mm: float,
    z_floor: float = 4.2,
    brooch_len: float = 25.5,
    mag_dia: float = 8.2,
    cy: float = 0.0,
) -> mf.Manifold:
    """Apply clean Z=0 brooch-pin channel + Ø8x2mm magnet pocket without breaking through."""
    max_d = max(1.4, min(2.05, z_floor - 1.35))
    out = body
    if w_mm >= 36.0:
        out = apply_brooch_pin_channel(out, cx=0.0, cy=cy, length=min(brooch_len, 0.62 * w_mm), width=5.4, depth=min(1.65, max_d))
    out = apply_magnet_pocket(out, cx=0.0, cy=cy, dia=mag_dia if min(w_mm, h_mm) >= 32.0 else 6.2, depth=min(1.95, max_d))
    return out


def _build_hk_mask_shell(
    outer_ccw: np.ndarray,
    eye_polys_R: list[np.ndarray],
    relief_parts: list[mf.Manifold],
    bridge_xy: tuple[float, float],
    thick: float = 5.2,
    r_horiz: float = 84.0,
    r_vert: float = 185.0,
    with_rig: bool = True,
    extra_cuts: list[mf.Manifold] | None = None,
    max_edge_mm: float = 2.6,
) -> mf.Manifold:
    """
    Universal Hollow Knight adult-wearable mannequin-fitted mask builder.
    Guarantees:
      - Exact non-convex perimeter beveling (handles deep horn notches & forked antlers)
      - Exact 3D IPD = 64 mm (flat eye X = ±33.0 mm on r_horiz = 84 mm)
      - Exact `+2` genus lock: `genus(rigged) == genus(clean) + 2`
      - Zero front cheek poke-through (`base_embed = 1.35 mm` into `>= 5.0 mm` wall)
      - Face-UP (`+Z`), grounded at `Z = 0`, strictly <= 224.0 mm XY.
    """
    shell = _build_quarter_round_nonconvex_slab(outer_ccw, thick=thick, bev_top=1.85, bev_bot=0.55, n_top_steps=7)
    flat = union_all([shell] + relief_parts) if relief_parts else shell

    cuts = [_make_beveled_eye_cutter(ep, thick=thick) for ep in eye_polys_R]
    if extra_cuts:
        cuts.extend(extra_cuts)
    if cuts:
        flat = flat - union_all(cuts)

    flat = clip_flat_back_mm(flat)

    if with_rig:
        bx, by = abs(float(bridge_xy[0])), float(bridge_xy[1])
        br_L = _make_clean_underside_bridge(-bx, by, tun_w=10.4, tun_h=2.8, length=9.6, axis="y", base_embed=1.35)
        br_R = _make_clean_underside_bridge(bx, by, tun_w=10.4, tun_h=2.8, length=9.6, axis="y", base_embed=1.35)
        flat = union_all([flat, br_L, br_R])

    return apply_mw99_dome_wrap(flat, r_horiz=r_horiz, r_vert=r_vert, bridges=None, max_edge_mm=max_edge_mm)


# ===========================================================================
# C001 — HORNET (Hollow Knight: Silksong)
# ===========================================================================
def build_c001_hornet_mask(with_rig: bool = True) -> mf.Manifold:
    """Hornet's iconic inverted-crescent twin-spire ergonomic mask (<= 222 mm, IPD=64 mm)."""
    # Right-half silhouette: deep graceful horseshoe-crescent U-bowl rising to tall inward-sweeping sharp spires & smooth tapered chin!
    right_pts = _spline_chain([
        # Deep graceful horseshoe-U crown notch curving smoothly outward then sharp inward to Hornet's iconic tips!
        ([(0.0, 26.0), (16.0, 34.0), (30.0, 66.0), (34.0, 112.0), (20.0, 152.0)], 26),
        # Sweeping sleek outer crescent arc down into Hornet's smooth oval cheeks and compact pointed chin
        ([(20.0, 152.0), (50.0, 118.0), (69.0, 66.0), (74.0, 14.0), (62.0, -30.0), (34.0, -54.0), (0.0, -64.0)], 38),
    ])
    outer = _mirror_right_contour_to_ccw(right_pts)

    # Twin sharply sloped inward-canted almond Void eyes at IPD = 64 mm (X_arc = ±33.0 mm)
    eye_r = _almond_poly(33.0, -4.0, rx=13.5, ry=19.5, rot_deg=18.0, pinch=0.22, n_seg=40)

    # Sculpted dorsal horn-spire keels + smooth brow crest + graceful chin ridge
    spire_keel_r = _centerline_ribbon(
        [(20.0, 24.0), (36.0, 56.0), (46.0, 96.0), (38.0, 128.0), (22.0, 149.0)],
        [9.0, 10.8, 9.6, 6.2, 1.4],
        prof_baroque_keel(z_foot=4.2, z_peak_fn=lambda s: 7.4 - 1.6 * s, sharpness=0.62),
        n_s=52, n_u=22, z_base=0.4, name="hornet_spire_keel",
    )
    cheek_r = _centerline_ribbon(
        [(52.0, 42.0), (62.0, 6.0), (50.0, -28.0), (22.0, -48.0), (3.0, -58.0)],
        [6.4, 7.6, 6.8, 4.8, 2.2],
        prof_baroque_keel(z_foot=4.2, z_peak_fn=6.8, sharpness=0.46),
        n_s=44, n_u=18, z_base=0.4, name="hornet_cheek",
    )
    nose_ridge = _centerline_ribbon(
        [(0.0, 24.0), (0.0, 2.0), (0.0, -28.0), (0.0, -58.0)],
        [6.2, 7.6, 5.8, 2.4],
        prof_baroque_keel(z_foot=4.4, z_peak_fn=7.2, sharpness=0.58),
        n_s=38, n_u=18, z_base=0.4, name="hornet_nose",
    )
    reliefs = [mirror_x_union(spire_keel_r + cheek_r), nose_ridge]
    return _build_hk_mask_shell(
        outer, [eye_r], reliefs, bridge_xy=(56.0, 27.0),
        thick=5.2, r_horiz=84.0, r_vert=205.0, with_rig=with_rig,
    )


def build_c001_hornet_needle_hilt() -> mf.Manifold:
    """H02: Hornet's Needle circular Eye-Pommel & Flared Crossguard Ring (hilt hardware only, zero 1.5m blade!)."""
    parts: list[mf.Manifold] = []
    # Iconic large circular Needle Eye-Pommel ring (top, cy = +40 mm)
    parts.append(_beveled_ring_ribbon_circle(0.0, 40.0, r_in=15.0, r_out=25.5, z_foot=2.2, z_peak=9.2, n_seg=72, n_u=26, fluted=True, z_floor=6.6, name="needle_eye"))
    # Inner decorative bevel fillet collar
    parts.append(_beveled_ring_ribbon_circle(0.0, 40.0, r_in=12.8, r_out=16.0, z_foot=1.8, z_peak=7.0, n_seg=56, n_u=18, name="needle_eye_in"))
    # Tapered ribbed grip shaft (Y = +18 .. -32 mm)
    shaft = _centerline_ribbon(
        [(0.0, 20.0), (0.0, 2.0), (0.0, -16.0), (0.0, -36.0)],
        [7.4, 6.2, 7.0, 9.6],
        prof_baroque_keel(z_foot=2.4, z_peak_fn=9.6, sharpness=0.45),
        n_s=48, n_u=24, z_base=0.0, name="needle_grip",
    )
    parts.append(shaft)
    # 5 silk-cord wrap collar rings along the grip
    for wy in (10.0, 2.0, -6.0, -14.0, -22.0):
        parts.append(_centerline_ribbon(
            [(-8.6, wy), (0.0, wy - 1.4), (8.6, wy)],
            [2.0, 2.3, 2.0],
            prof_baroque_keel(z_foot=2.4, z_peak_fn=10.6, sharpness=0.35),
            n_s=24, n_u=16, z_base=0.0, name="silk_wrap",
        ))
    # Flared sweeping crescent crossguard wings (Y = -36 mm, span ~82 mm)
    guard_r = _centerline_ribbon(
        [(0.0, -35.0), (14.0, -34.0), (28.0, -30.0), (41.0, -22.0)],
        [7.8, 6.6, 5.0, 2.0],
        prof_acanthus_blade(z_foot_L=2.2, z_foot_R=2.2, z_peak_fn=lambda s: 9.8 - 3.6 * s, ridge_u=0.46),
        n_s=44, n_u=22, z_base=0.0, name="needle_guard",
    )
    parts.append(mirror_x_union(guard_r))
    # Pointed blade-collar ferrule boss below crossguard (Y = -36 .. -56 mm)
    ferrule = _centerline_ribbon(
        [(0.0, -32.0), (0.0, -44.0), (0.0, -58.0)],
        [11.0, 8.2, 2.2],
        prof_baroque_keel(z_foot=2.4, z_peak_fn=lambda s: 9.8 - 4.0 * s, sharpness=0.72),
        n_s=36, n_u=22, z_base=0.0, name="needle_ferrule",
    )
    parts.append(ferrule)
    # Center faceted Pharloom silk-diamond bezel & twin guard pearls
    parts.append(make_beveled_diamond_bezel_mm(0.0, -35.0, 7.8, 10.2, 5.4, 7.2, 2.8, 3.8, z_base=0.0, z_skirt=4.0, z_ridge=10.8, z_groove=7.4))
    parts.append(make_faceted_diamond_gem_mm(0.0, -35.0, 2.8, 3.8, z_base=4.0, z_girdle=8.4, z_apex=11.8))
    parts.append(mirror_x_union(make_domed_bead_mm(22.0, -32.0, 3.0, 3.0, z_base=0.0, z_foot=5.8, z_peak=9.8, n_ang=24, n_rad=8)))

    solid = clip_flat_back(union_all(parts), z_min=0.0)
    solid = apply_brooch_pin_channel(solid, cx=0.0, cy=-35.0, length=32.0, width=5.4, depth=1.8)
    solid = apply_magnet_pocket(solid, cx=0.0, cy=-10.0, dia=8.2, depth=2.1)
    solid = apply_magnet_pocket(solid, cx=0.0, cy=-35.0, dia=8.2, depth=2.1)
    return _ground_manifold(solid, center_xy=True)


def build_c001_hornet_weaver_clasp() -> mf.Manifold:
    """H03: Curved red-cloak Weaver-spool fibula chest clasp (2-axis chest dome wrap)."""
    parts: list[mf.Manifold] = []
    # Sweeping symmetrical Weaver silk-strand double-arch fibula ribbons
    arc_top_r = _centerline_ribbon(
        [(0.0, 14.0), (14.0, 24.0), (30.0, 22.0), (44.0, 10.0), (48.0, -2.0)],
        [4.8, 5.2, 4.8, 3.6, 1.8],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=6.8, z_rim_out=7.2, z_floor=5.0),
        n_s=48, n_u=22, z_base=0.0, name="weaver_top",
    )
    arc_bot_r = _centerline_ribbon(
        [(0.0, -14.0), (16.0, -22.0), (32.0, -18.0), (44.0, -6.0), (48.0, 2.0)],
        [4.8, 5.0, 4.4, 3.4, 1.8],
        prof_baroque_keel(z_foot=2.0, z_peak_fn=7.0, sharpness=0.60),
        n_s=48, n_u=22, z_base=0.0, name="weaver_bot",
    )
    mid_bar_r = _centerline_ribbon(
        [(0.0, 0.0), (18.0, 2.0), (36.0, 0.0), (46.0, 0.0)],
        [5.4, 4.6, 3.8, 2.4],
        prof_baroque_keel(z_foot=2.0, z_peak_fn=6.8, sharpness=0.55),
        n_s=36, n_u=18, z_base=0.0, name="weaver_bar",
    )
    # Central woven silk-spool oval medallion & spider-eye jewel triad
    spool_ring = _beveled_ring_ribbon_circle(0.0, 0.0, r_in=12.5, r_out=19.5, z_foot=2.0, z_peak=7.6, n_seg=64, n_u=22, fluted=True, z_floor=5.6, name="weaver_spool")
    spool_core = make_domed_bead_mm(0.0, 0.0, 13.5, 13.5, z_base=0.0, z_foot=3.2, z_peak=8.2, n_ang=40, n_rad=10)
    center_gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.2, 9.4, z_base=4.0, z_girdle=7.8, z_apex=10.6)
    side_beads = mirror_x_union(union_all([
        make_domed_bead_mm(28.0, 22.0, 3.4, 3.4, z_base=0.0, z_foot=4.2, z_peak=8.0, n_ang=22, n_rad=8),
        make_domed_bead_mm(28.0, -19.0, 3.4, 3.4, z_base=0.0, z_foot=4.2, z_peak=8.0, n_ang=22, n_rad=8),
        make_domed_bead_mm(42.0, 0.0, 3.6, 3.6, z_base=0.0, z_foot=4.2, z_peak=8.2, n_ang=24, n_rad=8),
    ]))
    parts.extend([mirror_x_union(arc_top_r + arc_bot_r + mid_bar_r), spool_ring, spool_core, center_gem, side_beads])
    flat = clip_flat_back_mm(union_all(parts))
    br_L = _make_clean_underside_bridge(-28.0, 0.0, tun_w=10.4, tun_h=2.6, length=9.0, axis="y", base_embed=1.4)
    br_R = _make_clean_underside_bridge(28.0, 0.0, tun_w=10.4, tun_h=2.6, length=9.0, axis="y", base_embed=1.4)
    return apply_mw99_dome_wrap(union_all([flat, br_L, br_R]), r_horiz=115.0, r_vert=185.0, bridges=None, max_edge_mm=2.2)


def build_c001_p01_silk_spool_charm() -> mf.Manifold:
    """P01: Pharloom silk-spool belt charm pendant."""
    pts = np.array([
        [-14.5, 20.0], [14.5, 20.0], [16.5, 16.0], [16.5, 12.0], [10.5, 9.0],
        [10.5, -9.0], [16.5, -12.0], [16.5, -16.0], [14.5, -20.0],
        [-14.5, -20.0], [-16.5, -16.0], [-16.5, -12.0], [-10.5, -9.0],
        [-10.5, 9.0], [-16.5, 12.0], [-16.5, 16.0],
    ], dtype=np.float64)
    body = _build_quarter_round_nonconvex_slab(pts, thick=6.4, bev_top=1.3, bev_bot=0.4, n_top_steps=5)
    # Recessed thread wrap grooves across barrel
    grooves = union_all([
        _chamfered_box(22.0, 1.5, 1.8, bevel=0.3, cx=0.0, cy=gy, z0=5.2)
        for gy in (-6.0, -2.0, 2.0, 6.0)
    ])
    eye = make_jump_ring_eyelet(0.0, 23.0, outer_r=5.0, hole_r=2.3, z_base=0.0, z_top=5.6, bevel=0.7, n_seg=32)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.4, 6.2, z_base=3.0, z_girdle=6.2, z_apex=8.2)
    m = clip_flat_back((body - grooves) + eye + gem, z_min=0.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=-14.0, bar_width=3.2, bar_thick=1.25, tunnel_w=2.4, tunnel_h=1.45, pocket_len=2.2, axis="x")
    return _ground_manifold(m, center_xy=True)


def build_c001_p02_cloak_hem_clip() -> mf.Manifold:
    """P02: Crimson-petal beveled cloak hem clip plate with hidden click-in pinch-clip slot."""
    pts = _mirror_right_contour_to_ccw(_spline_chain([
        ([(0.0, 22.0), (10.5, 14.0), (14.5, -4.0), (9.0, -18.0), (0.0, -24.0)], 22),
    ]))
    body = _build_quarter_round_nonconvex_slab(pts, thick=5.8, bev_top=1.3, bev_bot=0.4, n_top_steps=5)
    ridge = _centerline_ribbon(
        [(0.0, 18.0), (0.0, 0.0), (0.0, -19.0)], [4.2, 5.2, 2.4],
        prof_baroque_keel(z_foot=4.8, z_peak_fn=7.6, sharpness=0.68), n_s=28, n_u=16, z_base=0.5, name="hem_ridge",
    )
    m = clip_flat_back(body + ridge, z_min=0.0)
    m = apply_click_in_clip_slot(m, cx=0.0, cy=2.0, tang_w=5.6, tang_h=2.25, slot_depth_y=12.5, z_floor=1.2, open_dir="+y")
    return _ground_manifold(m, center_xy=True)


def build_c001_p03_pharloom_crest_pin() -> mf.Manifold:
    """P03: Pharloom Citadel harp-spire lapel badge."""
    outer = _mirror_right_contour_to_ccw(_spline_chain([
        ([(0.0, 27.0), (16.5, 16.0), (19.5, -2.0), (12.0, -18.0), (0.0, -26.0)], 26),
    ]))
    slab = _build_quarter_round_nonconvex_slab(outer, thick=6.0, bev_top=1.3, bev_bot=0.4, n_top_steps=5)
    inner_cs = mf.CrossSection([outer]).offset(-4.2, mf.JoinType.Round)
    bay = mf.Manifold.extrude(inner_cs, 2.5).translate([0.0, 0.0, 4.4])
    spire = _centerline_ribbon(
        [(0.0, 20.0), (0.0, 0.0), (0.0, -18.0)], [2.0, 3.8, 2.0],
        prof_baroque_keel(z_foot=4.2, z_peak_fn=7.2, sharpness=0.65), n_s=28, n_u=16, z_base=3.0, name="ph_spire",
    )
    harp_r = _centerline_ribbon(
        [(0.0, -14.0), (7.5, -4.0), (10.5, 8.0), (5.0, 16.0)], [2.2, 2.4, 2.2, 1.4],
        prof_baroque_keel(z_foot=4.2, z_peak_fn=6.8, sharpness=0.60), n_s=28, n_u=14, z_base=3.0, name="ph_harp",
    )
    m = clip_flat_back((slab - bay) + spire + mirror_x_union(harp_r), z_min=0.0)
    m = _apply_standard_charm_back(m, 39.0, 53.0, z_floor=4.3, brooch_len=24.0)
    return _ground_manifold(m, center_xy=True)


# ===========================================================================
# C002 — THE KNIGHT (Hollow Knight)
# ===========================================================================
def build_c002_knight_mask(with_rig: bool = True) -> mf.Manifold:
    """The Knight's iconic short, broad, bulbous-rounded Vessel face with twin notched horns (IPD=64 mm, <= 172 mm)."""
    # Iconic compact bulbous rounded-square Vessel mask with chunky outward-notched twin horns!
    right_pts = _spline_chain([
        # Broad flat-rounded Vessel forehead -> chunky inner horn curve -> inner horn tip
        ([(0.0, 44.0), (18.0, 46.0), (32.0, 60.0), (36.0, 88.0), (26.0, 114.0)], 22),
        # Upper outer horn prong curving down into the classic Knight outer U-notch!
        ([(26.0, 114.0), (48.0, 108.0), (58.0, 92.0), (49.0, 80.0)], 16),
        # Lower outer horn prong sweeping into BROAD, rounded chunky Vessel cheeks & wide flat-rounded chin!
        ([(49.0, 80.0), (70.0, 78.0), (82.0, 50.0), (88.0, 12.0), (84.0, -26.0), (58.0, -48.0), (0.0, -54.0)], 38),
    ])
    outer = _mirror_right_contour_to_ccw(right_pts)

    # Iconic large vertical oval Void eyes at IPD = 64 mm (X_arc = ±33.0 mm)
    eye_r = _ellipse_poly(33.0, -4.0, rx=15.4, ry=20.6, rot_deg=0.0, n_seg=44)

    # Sculpted chunky Vessel dome cheeks + horn ridge keels + prominent rounded brow dome
    horn_keel_r = _centerline_ribbon(
        [(30.0, 42.0), (48.0, 62.0), (54.0, 82.0), (44.0, 102.0), (30.0, 111.0)],
        [11.0, 12.0, 9.6, 6.6, 2.0],
        prof_baroque_keel(z_foot=4.2, z_peak_fn=lambda s: 7.8 - 1.2 * s, sharpness=0.38),
        n_s=46, n_u=22, z_base=0.4, name="knight_horn_keel",
    )
    brow_dome = _centerline_ribbon(
        [(-62.0, 26.0), (-30.0, 36.0), (0.0, 39.0), (30.0, 36.0), (62.0, 26.0)],
        [8.5, 10.2, 11.2, 10.2, 8.5],
        prof_baroque_keel(z_foot=4.4, z_peak_fn=7.8, sharpness=0.25),
        n_s=48, n_u=20, z_base=0.4, name="knight_brow",
    )
    cheek_dome_r = _centerline_ribbon(
        [(68.0, 28.0), (75.0, -6.0), (62.0, -34.0), (22.0, -46.0)],
        [8.0, 9.4, 8.2, 5.6],
        prof_baroque_keel(z_foot=4.3, z_peak_fn=7.6, sharpness=0.30),
        n_s=40, n_u=18, z_base=0.4, name="knight_cheek",
    )
    reliefs = [mirror_x_union(horn_keel_r + cheek_dome_r), brow_dome]
    return _build_hk_mask_shell(
        outer, [eye_r], reliefs, bridge_xy=(64.0, -6.0),
        thick=5.4, r_horiz=82.0, r_vert=142.0, with_rig=with_rig,
    )


def build_c002_pure_nail_hilt() -> mf.Manifold:
    """H02: Pure Nail ornate scroll-engraved pommel & guard collar (hilt hardware only, zero blade!)."""
    parts: list[mf.Manifold] = []
    # Ornate Nailsmith tapered scroll pommel cap (top, Y = +30 .. +52 mm)
    pommel_ring = _beveled_ring_ribbon_circle(0.0, 42.0, r_in=6.8, r_out=13.5, z_foot=2.2, z_peak=9.4, n_seg=56, n_u=22, fluted=True, z_floor=6.8, name="pnail_pom")
    pommel_gem = make_domed_bead_mm(0.0, 42.0, 7.5, 7.5, z_base=0.0, z_foot=4.5, z_peak=10.6, n_ang=32, n_rad=10)
    # Fluted fullered grip tang with recessed Hallownest scroll bands
    tang = _centerline_ribbon(
        [(0.0, 32.0), (0.0, 8.0), (0.0, -18.0), (0.0, -48.0)],
        [8.5, 7.6, 12.0, 3.0],
        prof_concave_fluted_band(z_foot=2.4, z_rim_in=9.2, z_rim_out=9.4, z_floor=6.8),
        n_s=52, n_u=24, z_base=0.0, name="pnail_tang",
    )
    # Iconic Pure Nail double-curled spiral filigree crossguard wings!
    scroll_up_r = _centerline_ribbon(
        [(0.0, -10.0), (14.0, -8.0), (28.0, -14.0), (34.0, -24.0), (26.0, -32.0), (18.0, -26.0)],
        [6.4, 5.4, 4.6, 3.8, 3.0, 2.0],
        prof_baroque_keel(z_foot=2.2, z_peak_fn=lambda s: 9.4 - 2.6 * s, sharpness=0.62),
        n_s=52, n_u=22, z_base=0.0, name="pnail_scroll",
    )
    scroll_lo_r = _centerline_ribbon(
        [(4.0, -18.0), (18.0, -24.0), (26.0, -38.0), (12.0, -46.0)],
        [5.2, 4.2, 3.4, 2.0],
        prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=8.2, ridge_u=0.45),
        n_s=40, n_u=20, z_base=0.0, name="pnail_scroll2",
    )
    # Central Pure Nail Soul-diamond bezel + flanking filigree pearls
    bez = make_beveled_diamond_bezel_mm(0.0, -14.0, 9.5, 13.0, 6.6, 9.2, 3.6, 5.0, z_base=0.0, z_skirt=4.0, z_ridge=10.8, z_groove=7.2)
    gem = make_faceted_diamond_gem_mm(0.0, -14.0, 3.6, 5.0, z_base=4.0, z_girdle=8.2, z_apex=12.0)
    pearls = mirror_x_union(union_all([
        make_domed_bead_mm(24.0, -22.0, 3.2, 3.2, z_base=0.0, z_foot=5.4, z_peak=9.4, n_ang=22, n_rad=8),
        make_domed_bead_mm(0.0, 14.0, 3.6, 3.6, z_base=0.0, z_foot=6.2, z_peak=10.2, n_ang=24, n_rad=8),
    ]))
    parts.extend([pommel_ring, pommel_gem, tang, mirror_x_union(scroll_up_r + scroll_lo_r), bez, gem, pearls])
    m = clip_flat_back(union_all(parts), z_min=0.0)
    m = apply_brooch_pin_channel(m, cx=0.0, cy=-14.0, length=32.0, width=5.4, depth=1.8)
    m = apply_magnet_pocket(m, cx=0.0, cy=-14.0, dia=8.2, depth=2.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=14.0, dia=8.2, depth=2.0)
    return _ground_manifold(m, center_xy=True)


def build_c002_hallownest_seal_fibula() -> mf.Manifold:
    """H03: Hallownest Seal bronze cloak fibula built on `make_witcher_or_heraldic_medallion('hallownest_seal')`."""
    core = make_witcher_or_heraldic_medallion(dia_mm=66.0, style="hallownest_seal", z_thick=9.2, mount="none")
    bb = core.bounding_box()
    core = core.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])
    # Enforce razor-exact X=0 symmetry on the core seal before adding symmetric fibula wings
    core_pos_x = core ^ mf.Manifold.cube([120.0, 200.0, 40.0], center=False).translate([0.0, -100.0, -5.0])
    core = mirror_x_union(core_pos_x)

    # Add sculpted Gothic fibula cloak-pin scroll wings flanking the Hallownest Seal!
    wing_r = _centerline_ribbon(
        [(22.0, 10.0), (34.0, 18.0), (46.0, 12.0), (48.0, -4.0), (36.0, -16.0), (22.0, -10.0)],
        [5.2, 4.8, 4.2, 3.8, 4.2, 4.8],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=7.6, z_rim_out=7.8, z_floor=5.4),
        n_s=52, n_u=22, z_base=0.0, name="seal_wing",
    )
    side_stud = mirror_x_union(make_domed_bead_mm(46.5, 4.0, 4.2, 4.2, z_base=0.0, z_foot=4.5, z_peak=9.2, n_ang=26, n_rad=8))
    cap_studs = union_all([
        make_domed_bead_mm(0.0, 35.5, 3.8, 3.8, z_base=0.0, z_foot=4.5, z_peak=9.4, n_ang=24, n_rad=8),
        make_domed_bead_mm(0.0, -35.5, 3.8, 3.8, z_base=0.0, z_foot=4.5, z_peak=9.4, n_ang=24, n_rad=8),
    ])
    m = clip_flat_back(core + mirror_x_union(wing_r) + side_stud + cap_studs, z_min=0.0)
    m = apply_brooch_pin_channel(m, cx=0.0, cy=0.0, length=32.5, width=5.6, depth=1.85)
    m = apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=8.2, depth=2.1)
    m = apply_magnet_pocket(m, cx=-34.0, cy=0.0, dia=6.2, depth=1.9)
    m = apply_magnet_pocket(m, cx=34.0, cy=0.0, dia=6.2, depth=1.9)
    return _ground_manifold(m, center_xy=True)


def build_c002_p01_kings_brand_badge() -> mf.Manifold:
    """P01: King's Brand forked royal emblem lapel badge."""
    outer = _mirror_right_contour_to_ccw(_spline_chain([
        ([(0.0, 26.0), (18.0, 18.0), (21.0, 0.0), (15.0, -18.0), (0.0, -26.0)], 26),
    ]))
    slab = _build_quarter_round_nonconvex_slab(outer, thick=6.0, bev_top=1.3, bev_bot=0.4, n_top_steps=5)
    bay_cs = mf.CrossSection([outer]).offset(-4.0, mf.JoinType.Round)
    bay = mf.Manifold.extrude(bay_cs, 2.4).translate([0.0, 0.0, 4.3])
    # Raised King's Brand forked horns + central spire + crescent cross-bar!
    brand_r = _centerline_ribbon(
        [(0.0, -18.0), (4.5, -6.0), (11.5, 4.0), (13.0, 15.0), (7.5, 19.0)], [2.2, 2.4, 2.2, 2.0, 1.2],
        prof_baroque_keel(z_foot=4.2, z_peak_fn=7.2, sharpness=0.68), n_s=32, n_u=14, z_base=3.0, name="kb_horn",
    )
    brand_mid = _centerline_ribbon(
        [(0.0, 19.0), (0.0, 2.0), (0.0, -18.0)], [1.6, 2.8, 1.8],
        prof_baroque_keel(z_foot=4.2, z_peak_fn=7.5, sharpness=0.70), n_s=28, n_u=14, z_base=3.0, name="kb_mid",
    )
    m = clip_flat_back((slab - bay) + mirror_x_union(brand_r) + brand_mid, z_min=0.0)
    m = _apply_standard_charm_back(m, 42.0, 52.0, z_floor=4.3, brooch_len=25.0)
    return _ground_manifold(m, center_xy=True)


def build_c002_p02_cloak_drape_clasp() -> mf.Manifold:
    """P02: Vessel tattered-leaf cloak drape clasps with flush stitch-bar tunnel."""
    pts = _mirror_right_contour_to_ccw(_spline_chain([
        ([(0.0, 18.0), (14.0, 12.0), (16.5, -2.0), (10.0, -15.0), (0.0, -21.0)], 22),
    ]))
    slab = _build_quarter_round_nonconvex_slab(pts, thick=5.8, bev_top=1.3, bev_bot=0.4, n_top_steps=5)
    swirl = _beveled_ring_ribbon_circle(0.0, 0.0, r_in=5.8, r_out=10.2, z_foot=4.5, z_peak=7.2, n_seg=40, n_u=16, z_base=3.0, name="vessel_ring")
    dot = make_domed_bead_mm(0.0, 0.0, 3.6, 3.6, z_base=3.0, z_foot=5.2, z_peak=7.8, n_ang=22, n_rad=7)
    m = clip_flat_back(slab + swirl + dot, z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=3.6, bar_thick=1.35, tunnel_w=2.6, tunnel_h=1.6, pocket_len=3.0, axis="x")
    return _ground_manifold(m, center_xy=True)


def build_c002_p03_void_heart_stud() -> mf.Manifold:
    """P03: Circular Void-heart collar stud with concentric V-groove & magnet pocket."""
    disc = _beveled_ring_ribbon_circle(0.0, 0.0, r_in=9.0, r_out=15.0, z_foot=1.8, z_peak=6.6, n_seg=48, n_u=20, fluted=True, z_floor=4.8, name="void_rim")
    core = make_domed_bead_mm(0.0, 0.0, 10.5, 10.5, z_base=0.0, z_foot=2.5, z_peak=6.2, n_ang=36, n_rad=9)
    heart = make_faceted_diamond_gem_mm(0.0, 0.0, 5.2, 6.8, z_base=3.0, z_girdle=5.8, z_apex=8.2)
    m = clip_flat_back(disc + core + heart, z_min=0.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=6.2, depth=2.0)
    return _ground_manifold(m, center_xy=True)


# ===========================================================================
# C003 — LACE (Hollow Knight: Silksong)
# ===========================================================================
def build_c003_lace_mask(with_rig: bool = True) -> mf.Manifold:
    """Lace's unmistakable wide sweeping silk-croissant crescent-horn porcelain mask (IPD=64 mm, <= 216 mm)."""
    # Iconic Lace silhouette: HUGE wide horizontal-arching inward-curling croissant horns curving back over brow + petite porcelain face!
    right_pts = _spline_chain([
        # Smooth forehead crown rising WAY OUTWARD, then curling sharply BACK INWARD toward centerline!
        ([(0.0, 36.0), (26.0, 40.0), (50.0, 56.0), (62.0, 82.0), (42.0, 106.0), (10.0, 98.0)], 30),
        # Sweeping wide bulbous outer croissant-curl crest curving way out to X=98mm, then tapering down into Lace's petite smiling chin!
        ([(10.0, 98.0), (48.0, 134.0), (88.0, 118.0), (98.0, 74.0), (88.0, 26.0), (72.0, -16.0), (44.0, -42.0), (0.0, -50.0)], 44),
    ])
    outer = _mirror_right_contour_to_ccw(right_pts)

    # Lace's expressive narrow upturned crescent-smile almond eyes (IPD = 64 mm, X_arc = ±33.0 mm)
    eye_r = _almond_poly(33.0, -2.0, rx=14.5, ry=10.5, rot_deg=14.0, pinch=0.28, n_seg=40)

    # Sculpted wide croissant-horn keels + delicate porcelain cheek flutes + forehead pearl
    cres_keel_r = _centerline_ribbon(
        [(54.0, 38.0), (78.0, 62.0), (84.0, 98.0), (60.0, 120.0), (30.0, 114.0), (13.0, 100.0)],
        [9.5, 11.8, 12.2, 9.6, 5.6, 1.8],
        prof_baroque_keel(z_foot=4.2, z_peak_fn=lambda s: 8.2 - 1.5 * s, sharpness=0.45),
        n_s=58, n_u=22, z_base=0.4, name="lace_horn_keel",
    )
    cheek_flute_r = _centerline_ribbon(
        [(58.0, 22.0), (60.0, -12.0), (42.0, -34.0), (14.0, -44.0)],
        [6.2, 7.2, 6.0, 3.6],
        prof_concave_fluted_band(z_foot=4.3, z_rim_in=7.0, z_rim_out=7.2, z_floor=5.4),
        n_s=40, n_u=20, z_base=0.4, name="lace_cheek",
    )
    forehead_pearl = make_domed_bead_mm(0.0, 26.0, 5.4, 6.8, z_base=2.0, z_foot=4.8, z_peak=8.2, n_ang=28, n_rad=9)
    reliefs = [mirror_x_union(cres_keel_r + cheek_flute_r), forehead_pearl]
    return _build_hk_mask_shell(
        outer, [eye_r], reliefs, bridge_xy=(57.0, -10.0),
        thick=5.2, r_horiz=92.0, r_vert=162.0, with_rig=with_rig,
    )


def build_c003_lace_rapier_hilt() -> mf.Manifold:
    """H02: Lace's gilded needle-rapier filigree basket guard & scroll pommel (hilt hardware only, zero blade!)."""
    parts: list[mf.Manifold] = []
    # Teardrop filigree pommel finial (top, Y = +46 mm)
    parts.append(_beveled_ring_ribbon_circle(0.0, 44.0, r_in=6.0, r_out=11.5, z_foot=2.0, z_peak=8.8, n_seg=48, n_u=20, name="lace_pom"))
    parts.append(make_faceted_diamond_gem_mm(0.0, 44.0, 4.4, 6.2, z_base=1.0, z_girdle=6.4, z_apex=9.8))
    # Slender fluted fencing grip stem
    stem = _centerline_ribbon(
        [(0.0, 36.0), (0.0, 8.0), (0.0, -22.0), (0.0, -52.0)],
        [5.6, 5.0, 8.2, 2.4],
        prof_baroque_keel(z_foot=2.2, z_peak_fn=9.0, sharpness=0.52), n_s=48, n_u=22, z_base=0.0, name="lace_stem",
    )
    # Ornate pierced swept-hilt baroque S-scroll filigree guard loops (left & right!)
    outer_loop_r = _centerline_ribbon(
        [(0.0, -14.0), (18.0, -4.0), (36.0, -12.0), (38.0, -28.0), (22.0, -38.0), (0.0, -32.0)],
        [5.0, 4.4, 4.2, 4.0, 4.2, 4.6],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=8.2, z_rim_out=8.4, z_floor=5.8),
        n_s=56, n_u=22, z_base=0.0, name="lace_basket",
    )
    inner_scroll_r = _centerline_ribbon(
        [(4.0, -20.0), (18.0, -16.0), (26.0, -24.0), (14.0, -30.0)],
        [3.6, 3.4, 3.0, 2.4],
        prof_baroque_keel(z_foot=2.0, z_peak_fn=8.2, sharpness=0.60),
        n_s=36, n_u=18, z_base=0.0, name="lace_inscroll",
    )
    # Gilded rosette pearls & faceted center guard gem
    bez = make_beveled_diamond_bezel_mm(0.0, -22.0, 8.6, 11.2, 5.8, 7.8, 3.0, 4.2, z_base=0.0, z_skirt=4.0, z_ridge=10.2, z_groove=7.0)
    gem = make_faceted_diamond_gem_mm(0.0, -22.0, 3.0, 4.2, z_base=4.0, z_girdle=8.0, z_apex=11.4)
    pearls = mirror_x_union(union_all([
        make_domed_bead_mm(34.0, -20.0, 3.4, 3.4, z_base=0.0, z_foot=5.2, z_peak=9.2, n_ang=24, n_rad=8),
        make_domed_bead_mm(20.0, -8.0, 2.8, 2.8, z_base=0.0, z_foot=5.2, z_peak=8.8, n_ang=22, n_rad=8),
    ]))
    parts.extend([stem, mirror_x_union(outer_loop_r + inner_scroll_r), bez, gem, pearls])
    m = clip_flat_back(union_all(parts), z_min=0.0)
    m = apply_brooch_pin_channel(m, cx=0.0, cy=-22.0, length=32.0, width=5.4, depth=1.8)
    m = apply_magnet_pocket(m, cx=0.0, cy=-22.0, dia=8.2, depth=2.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=10.0, dia=6.2, depth=1.9)
    return _ground_manifold(m, center_xy=True)


def build_c003_lace_silk_bow_brooch() -> mf.Manifold:
    """H03: White-silk pleated baroque bow & gilded pin chest brooch."""
    parts: list[mf.Manifold] = []
    # Upper & lower pleated silk bow wings with concave flute channels!
    bow_up_r = _centerline_ribbon(
        [(0.0, 4.0), (18.0, 18.0), (38.0, 22.0), (48.0, 10.0), (38.0, -2.0), (16.0, -2.0), (0.0, 0.0)],
        [5.5, 7.6, 8.8, 7.8, 6.2, 5.2, 5.0],
        prof_concave_fluted_band(z_foot=2.2, z_rim_in=8.0, z_rim_out=8.4, z_floor=5.4),
        n_s=64, n_u=24, z_base=0.0, name="lace_bow_loop",
    )
    # Flowing notched silk ribbon tail streaming downward-outward
    tail_r = _centerline_ribbon(
        [(4.0, -4.0), (14.0, -14.0), (24.0, -26.0), (28.0, -34.0)],
        [6.4, 7.4, 8.2, 6.6],
        prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=lambda s: 7.4 - 1.8 * s, ridge_u=0.48),
        n_s=44, n_u=22, z_base=0.0, name="lace_tail",
    )
    # Central gilded silk-knot rosette + domed pearl cabochon
    knot = _beveled_ring_ribbon_circle(0.0, 2.0, r_in=7.0, r_out=13.5, z_foot=2.4, z_peak=9.6, n_seg=56, n_u=22, name="bow_knot")
    pearl = make_domed_bead_mm(0.0, 2.0, 8.2, 8.2, z_base=0.0, z_foot=4.5, z_peak=10.8, n_ang=32, n_rad=10)
    parts.extend([mirror_x_union(bow_up_r + tail_r), knot, pearl])
    m = clip_flat_back(union_all(parts), z_min=0.0)
    m = apply_brooch_pin_channel(m, cx=0.0, cy=2.0, length=32.0, width=5.5, depth=1.8)
    m = apply_magnet_pocket(m, cx=-28.0, cy=10.0, dia=8.2, depth=2.0)
    m = apply_magnet_pocket(m, cx=28.0, cy=10.0, dia=8.2, depth=2.0)
    return _ground_manifold(m, center_xy=True)


def build_c003_p01_lace_scallop_clasp() -> mf.Manifold:
    """P01: Pharloom lace-trim fleur-scallop clasps."""
    pts = _mirror_right_contour_to_ccw(_spline_chain([
        ([(0.0, 15.0), (9.0, 12.0), (18.0, 8.0), (17.0, -4.0), (10.0, -13.0), (0.0, -15.0)], 24),
    ]))
    slab = _build_quarter_round_nonconvex_slab(pts, thick=5.6, bev_top=1.2, bev_bot=0.4, n_top_steps=5)
    arch = _centerline_ribbon(
        [(-12.0, 0.0), (0.0, 8.0), (12.0, 0.0)], [2.8, 3.6, 2.8],
        prof_baroque_keel(z_foot=4.4, z_peak_fn=7.0, sharpness=0.58), n_s=28, n_u=16, z_base=3.0, name="lace_arch",
    )
    pearl = make_domed_bead_mm(0.0, -1.0, 3.6, 3.6, z_base=3.0, z_foot=5.0, z_peak=7.8, n_ang=22, n_rad=7)
    m = clip_flat_back(slab + arch + pearl, z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=3.6, bar_thick=1.3, tunnel_w=2.5, tunnel_h=1.55, pocket_len=2.8, axis="x")
    return _ground_manifold(m, center_xy=True)


def build_c003_p02_fencing_cuff_ring() -> mf.Manifold:
    """P02: Curved gilded fencing wrist-cuff trim arch."""
    band = _centerline_ribbon(
        [(-34.0, 0.0), (-17.0, 4.0), (0.0, 6.0), (17.0, 4.0), (34.0, 0.0)],
        [7.5, 9.2, 11.2, 9.2, 7.5],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=5.8, z_rim_out=6.0, z_floor=4.2),
        n_s=52, n_u=22, z_base=0.0, name="cuff_band",
    )
    beads = union_all([
        make_domed_bead_mm(bx, 6.0 * math.cos(bx / 34.0 * 1.1), 2.8, 2.8, z_base=1.0, z_foot=4.5, z_peak=7.2, n_ang=20, n_rad=7)
        for bx in (-22.0, 0.0, 22.0)
    ])
    flat = clip_flat_back_mm(band + beads)
    br_L = _make_clean_underside_bridge(-20.0, 2.5, tun_w=8.4, tun_h=2.4, length=8.0, axis="y", base_embed=1.3)
    br_R = _make_clean_underside_bridge(20.0, 2.5, tun_w=8.4, tun_h=2.4, length=8.0, axis="y", base_embed=1.3)
    return apply_mw99_dome_wrap(union_all([flat, br_L, br_R]), r_horiz=42.0, r_vert=None, bridges=None, max_edge_mm=2.0)


def build_c003_p03_silk_blossom_pin() -> mf.Manifold:
    """P03: 6-petal Citadel silk-blossom lapel pin."""
    ang = np.linspace(0.0, 2.0 * math.pi, 72, endpoint=False)
    r = 17.5 + 3.2 * np.cos(6.0 * ang)
    outer = _ensure_ccw(np.column_stack([r * np.cos(ang), r * np.sin(ang)]))
    base = _build_quarter_round_nonconvex_slab(outer, thick=5.8, bev_top=1.3, bev_bot=0.4, n_top_steps=5)
    petals = []
    for k in range(6):
        a = k * (math.pi / 3.0)
        ca, sa = math.cos(a), math.sin(a)
        petals.append(_centerline_ribbon(
            [(4.0 * ca, 4.0 * sa), (11.5 * ca, 11.5 * sa), (18.2 * ca, 18.2 * sa)],
            [3.2, 4.6, 1.8], prof_baroque_keel(z_foot=4.2, z_peak_fn=7.6, sharpness=0.50), n_s=20, n_u=14, z_base=2.5, name="blos_p",
        ))
    ctr = make_domed_bead_mm(0.0, 0.0, 5.6, 5.6, z_base=2.5, z_foot=5.2, z_peak=8.8, n_ang=28, n_rad=9)
    m = clip_flat_back(union_all([base, ctr] + petals), z_min=0.0)
    m = _apply_standard_charm_back(m, 41.0, 41.0, z_floor=4.3, brooch_len=24.0)
    return _ground_manifold(m, center_xy=True)


# ===========================================================================
# C004 — TROUPE MASTER GRIMM (Hollow Knight)
# ===========================================================================
def build_c004_grimm_mask(with_rig: bool = True) -> mf.Manifold:
    """Troupe Master Grimm's dramatic wide-flaring forked-horn gothic mask with sculpted scarlet tear-streaks (IPD=64 mm, <= 222 mm)."""
    # Dramatic vampire-moth silhouette: WIDE OUTWARD-FLARING forked bat-horns + sharp flared cheekbone spikes + long gothic chin!
    right_pts = _spline_chain([
        # Central gothic forehead widow's peak -> deep crown valley -> inner gothic horn barb
        ([(0.0, 48.0), (18.0, 58.0), (34.0, 88.0), (30.0, 118.0)], 20),
        # Fork valley stepping WAY OUTWARD to sweeping dramatic outer bat-crown horn tip (X=76, Y=144)!
        ([(30.0, 118.0), (50.0, 100.0), (76.0, 144.0)], 20),
        # Sweeping outer horn edge -> dramatic wide jagged cheekbone wing-spike (X=96) -> long tapering gothic vampire chin (Y=-82)!
        ([(76.0, 144.0), (84.0, 90.0), (80.0, 44.0), (96.0, 12.0), (74.0, -26.0), (42.0, -60.0), (0.0, -82.0)], 40),
    ])
    outer = _mirror_right_contour_to_ccw(right_pts)

    # Fierce gothic slanted scarlet-rimmed eye apertures (IPD = 64 mm, X_arc = ±33.0 mm)
    eye_r = _almond_poly(33.0, -2.0, rx=15.0, ry=11.5, rot_deg=22.0, pinch=0.38, n_seg=40)

    # Grimm's iconic vertical jagged SCARLET TEAR-STREAKS above & below each eye (proud paint ridges!)
    streak_top_r = _centerline_ribbon(
        [(36.0, 10.0), (40.0, 34.0), (38.0, 58.0), (30.0, 76.0)],
        [5.4, 4.6, 3.6, 1.5],
        prof_baroque_keel(z_foot=4.6, z_peak_fn=9.2, sharpness=0.78),
        n_s=36, n_u=18, z_base=0.6, name="grimm_streak_top",
    )
    streak_bot_r = _centerline_ribbon(
        [(30.0, -14.0), (28.0, -38.0), (20.0, -60.0), (10.0, -74.0)],
        [5.4, 4.6, 3.2, 1.4],
        prof_baroque_keel(z_foot=4.6, z_peak_fn=9.2, sharpness=0.78),
        n_s=36, n_u=18, z_base=0.6, name="grimm_streak_bot",
    )
    # Tall outward-flaring horn dorsal keels + jagged cheekbone wing ribs
    horn_keel_r = _centerline_ribbon(
        [(46.0, 50.0), (62.0, 82.0), (72.0, 114.0), (74.0, 141.0)],
        [9.5, 10.0, 7.2, 1.6],
        prof_baroque_keel(z_foot=4.4, z_peak_fn=lambda s: 8.8 - 1.6 * s, sharpness=0.74),
        n_s=48, n_u=20, z_base=0.4, name="grimm_horn_keel",
    )
    cheek_wing_r = _centerline_ribbon(
        [(56.0, 16.0), (84.0, 12.0), (66.0, -26.0), (26.0, -60.0)],
        [6.8, 8.2, 6.4, 3.6],
        prof_acanthus_blade(z_foot_L=4.4, z_foot_R=4.4, z_peak_fn=8.4, ridge_u=0.42),
        n_s=40, n_u=18, z_base=0.4, name="grimm_cheek",
    )
    nose_keel = _centerline_ribbon(
        [(0.0, 44.0), (0.0, 2.0), (0.0, -40.0), (0.0, -76.0)],
        [5.6, 6.8, 5.0, 2.0],
        prof_baroque_keel(z_foot=4.6, z_peak_fn=8.8, sharpness=0.78),
        n_s=40, n_u=18, z_base=0.4, name="grimm_nose",
    )
    reliefs = [mirror_x_union(streak_top_r + streak_bot_r + horn_keel_r + cheek_wing_r), nose_keel]
    return _build_hk_mask_shell(
        outer, [eye_r], reliefs, bridge_xy=(62.0, -6.0),
        thick=5.6, r_horiz=90.0, r_vert=225.0, with_rig=with_rig,
    )


def build_c004_grimm_bat_collar_clasp() -> mf.Manifold:
    """H02: Scalloped bat-wing gothic cloak collar clasp (~124 x 66 mm)."""
    # Dramatic scalloped gothic bat-wing silhouette using Clipper2 quarter-round slab + sculpted wing ribs!
    wing_outer_r = _spline_chain([
        ([(0.0, 26.0), (18.0, 22.0), (42.0, 30.0), (62.0, 20.0)], 22),
        # 3 dramatic bat-wing scallop arches underneath!
        ([(62.0, 20.0), (50.0, 4.0), (46.0, -14.0)], 14),
        ([(46.0, -14.0), (34.0, -4.0), (26.0, -24.0)], 14),
        ([(26.0, -24.0), (14.0, -14.0), (0.0, -32.0)], 14),
    ])
    outer = _mirror_right_contour_to_ccw(wing_outer_r)
    slab = _build_quarter_round_nonconvex_slab(outer, thick=6.4, bev_top=1.5, bev_bot=0.4, n_top_steps=6)

    # Raised gothic bat-wing bone-spar ribs radiating from central Nightmare Heart!
    ribs_r = union_all([
        _centerline_ribbon([(6.0, 6.0), (34.0, 18.0), (58.0, 18.0)], [4.2, 3.6, 1.8], prof_baroque_keel(z_foot=5.2, z_peak_fn=9.2, sharpness=0.72), n_s=36, n_u=18, z_base=2.0, name="bat_r1"),
        _centerline_ribbon([(6.0, 2.0), (28.0, -2.0), (44.0, -12.0)], [3.8, 3.2, 1.6], prof_baroque_keel(z_foot=5.2, z_peak_fn=8.8, sharpness=0.72), n_s=32, n_u=16, z_base=2.0, name="bat_r2"),
        _centerline_ribbon([(4.0, -4.0), (16.0, -12.0), (24.0, -22.0)], [3.4, 2.8, 1.5], prof_baroque_keel(z_foot=5.2, z_peak_fn=8.4, sharpness=0.70), n_s=28, n_u=16, z_base=2.0, name="bat_r3"),
    ])
    # Center Nightmare Heart crimson faceted diamond bezel & gem + crown flame spire!
    bez = make_beveled_diamond_bezel_mm(0.0, 2.0, 13.5, 18.5, 9.6, 13.2, 5.4, 7.6, z_base=0.0, z_skirt=4.5, z_ridge=10.6, z_groove=7.2)
    gem = make_faceted_diamond_gem_mm(0.0, 2.0, 5.4, 7.6, z_base=4.0, z_girdle=8.4, z_apex=12.4)
    m = clip_flat_back(slab + mirror_x_union(ribs_r) + bez + gem, z_min=0.0)
    m = apply_brooch_pin_channel(m, cx=0.0, cy=2.0, length=32.5, width=5.6, depth=1.85)
    m = apply_magnet_pocket(m, cx=-30.0, cy=8.0, dia=8.2, depth=2.0)
    m = apply_magnet_pocket(m, cx=30.0, cy=8.0, dia=8.2, depth=2.0)
    return _ground_manifold(m, center_xy=True)


def build_c004_grimmchild_lantern_medallion() -> mf.Manifold:
    """H03: Grimmchild Nightmare-Lantern belt medallion with top bail & sculpted horned Grimmchild flame."""
    outer = _mirror_right_contour_to_ccw(_spline_chain([
        ([(0.0, 38.0), (18.0, 30.0), (31.0, 12.0), (31.0, -14.0), (18.0, -32.0), (0.0, -40.0)], 32),
    ]))
    slab = _build_quarter_round_nonconvex_slab(outer, thick=7.4, bev_top=1.6, bev_bot=0.4, n_top_steps=6)
    bay_cs = mf.CrossSection([outer]).offset(-5.6, mf.JoinType.Round)
    bay = mf.Manifold.extrude(bay_cs, 3.4).translate([0.0, 0.0, 4.8])

    # Sculpted horned Grimmchild crest & rising nightmare flames inside the lantern frame!
    gc_horn_r = _centerline_ribbon(
        [(0.0, -10.0), (9.0, 2.0), (16.0, 14.0), (11.0, 24.0)], [4.6, 4.2, 3.2, 1.4],
        prof_baroque_keel(z_foot=4.6, z_peak_fn=9.2, sharpness=0.72), n_s=36, n_u=18, z_base=3.0, name="gc_horn",
    )
    gc_flame = _centerline_ribbon(
        [(0.0, -26.0), (0.0, -4.0), (0.0, 16.0), (0.0, 28.0)], [3.6, 7.6, 5.2, 1.6],
        prof_baroque_keel(z_foot=4.6, z_peak_fn=9.8, sharpness=0.68), n_s=36, n_u=18, z_base=3.0, name="gc_flame",
    )
    # Lantern gothic cage bars & crimson heart gem
    cage_r = _centerline_ribbon(
        [(18.0, 28.0), (24.0, 0.0), (18.0, -28.0)], [2.8, 3.0, 2.8],
        prof_baroque_keel(z_foot=4.8, z_peak_fn=8.4, sharpness=0.60), n_s=32, n_u=16, z_base=3.0, name="gc_cage",
    )
    eye_cuts = _make_beveled_eye_cutter(_almond_poly(6.8, 4.0, 3.8, 2.4, rot_deg=20.0, n_seg=24), thick=9.0)
    # Keep eye recesses shallow so we don't pierce the rear mount floor!
    eye_rec = mirror_x_union(make_prism_from_rings(
        [_almond_poly(6.8, 4.0, 3.4, 2.1, rot_deg=20.0, n_seg=20), _almond_poly(6.8, 4.0, 4.2, 2.7, rot_deg=20.0, n_seg=20)],
        [6.8, 10.6], name="gc_eye_rec",
    ))
    bail = make_jump_ring_eyelet(0.0, 42.0, outer_r=6.8, hole_r=3.2, z_base=0.0, z_top=6.6, bevel=0.85, n_seg=36)
    pearls = union_all([
        make_domed_bead_mm(25.5 * math.cos(a), 32.0 * math.sin(a), 2.2, 2.2, z_base=4.0, z_foot=6.8, z_peak=8.6, n_ang=18, n_rad=6)
        for a in np.linspace(0.0, 2.0 * math.pi, 10, endpoint=False)
    ])
    m = clip_flat_back((((slab - bay) + mirror_x_union(gc_horn_r + cage_r) + gc_flame + bail + pearls) - eye_rec), z_min=0.0)
    m = _apply_standard_charm_back(m, 62.0, 80.0, z_floor=4.6, brooch_len=30.0)
    return _ground_manifold(m, center_xy=True)


def build_c004_p01_crimson_troupe_button() -> mf.Manifold:
    """P01: Scalloped gothic Troupe cloak button with flame-eye relief & flush stitch tunnel."""
    ang = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
    r = 14.2 + 1.4 * np.cos(8.0 * ang)
    outer = _ensure_ccw(np.column_stack([r * np.cos(ang), r * np.sin(ang)]))
    base = _build_quarter_round_nonconvex_slab(outer, thick=6.0, bev_top=1.2, bev_bot=0.4, n_top_steps=5)
    ring = _beveled_ring_ribbon_circle(0.0, 0.0, r_in=8.2, r_out=11.6, z_foot=4.5, z_peak=7.2, n_seg=44, n_u=16, z_base=3.0, name="btn_ring")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.2, 6.8, z_base=3.0, z_girdle=6.2, z_apex=8.4)
    m = clip_flat_back(base + ring + gem, z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=3.6, bar_thick=1.35, tunnel_w=2.6, tunnel_h=1.55, pocket_len=2.8, axis="x")
    return _ground_manifold(m, center_xy=True)


def build_c004_p02_scarlet_flame_pin() -> mf.Manifold:
    """P02: Twin-tongue Nightmare Flame lapel pin."""
    outer = _mirror_right_contour_to_ccw(_spline_chain([
        ([(0.0, 24.0), (8.0, 12.0), (15.5, 14.0), (16.0, -4.0), (10.0, -18.0), (0.0, -23.0)], 26),
    ]))
    slab = _build_quarter_round_nonconvex_slab(outer, thick=5.8, bev_top=1.3, bev_bot=0.4, n_top_steps=5)
    tongue = _centerline_ribbon(
        [(0.0, -16.0), (0.0, 2.0), (0.0, 20.0)], [4.6, 5.4, 1.8],
        prof_baroque_keel(z_foot=4.4, z_peak_fn=7.8, sharpness=0.72), n_s=28, n_u=16, z_base=3.0, name="flm_t",
    )
    m = clip_flat_back(slab + tongue, z_min=0.0)
    m = apply_brooch_pin_channel(m, cx=0.0, cy=-2.0, length=20.0, width=5.2, depth=1.65)
    m = apply_magnet_pocket(m, cx=0.0, cy=-2.0, dia=8.2, depth=1.95)
    return _ground_manifold(m, center_xy=True)


def build_c004_p03_bat_cuff_clasp() -> mf.Manifold:
    """P03: Scalloped bat-wing gothic sleeve cuff clasp."""
    outer = _mirror_right_contour_to_ccw(_spline_chain([
        ([(0.0, 14.0), (14.0, 12.0), (22.0, 6.0), (18.0, -8.0), (10.0, -6.0), (0.0, -14.0)], 24),
    ]))
    slab = _build_quarter_round_nonconvex_slab(outer, thick=5.8, bev_top=1.2, bev_bot=0.4, n_top_steps=5)
    chev = _centerline_ribbon(
        [(-16.0, 4.0), (0.0, -6.0), (16.0, 4.0)], [2.8, 3.6, 2.8],
        prof_baroque_keel(z_foot=4.5, z_peak_fn=7.4, sharpness=0.70), n_s=28, n_u=16, z_base=3.0, name="bat_chev",
    )
    m = clip_flat_back(slab + chev, z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=1.0, bar_width=3.6, bar_thick=1.35, tunnel_w=2.6, tunnel_h=1.55, pocket_len=2.8, axis="x")
    return _ground_manifold(m, center_xy=True)


# ===========================================================================
# C005 — PURE VESSEL / THE HOLLOW KNIGHT (Hollow Knight)
# ===========================================================================
def build_c005_pure_vessel_mask(with_rig: bool = True) -> mf.Manifold:
    """Pure Vessel's heavy regal jagged multi-tine antler helmet mask (IPD=64 mm, <= 222 mm)."""
    # Iconic Pure Vessel silhouette: heavy cathedral-knightly visor helmet rising into TALL 3-TINE JAGGED ROYAL ANTLERS!
    right_pts = _spline_chain([
        # Deep regal forehead U-notch -> inward-sweeping lower inner antler tine!
        ([(0.0, 38.0), (18.0, 44.0), (30.0, 64.0), (10.0, 86.0)], 16),
        # Step back out -> mid-height tall inward-curling crown tine!
        ([(10.0, 86.0), (38.0, 80.0), (42.0, 114.0), (16.0, 136.0)], 18),
        # Upper fork -> towering outermost royal spire peak!
        ([(16.0, 136.0), (50.0, 124.0), (54.0, 162.0)], 16),
        # Sweeping regal outer antler edge down into heavy chiseled knightly visor cheeks & armored square-tapered chin!
        ([(54.0, 162.0), (80.0, 122.0), (86.0, 70.0), (80.0, 18.0), (68.0, -32.0), (38.0, -64.0), (0.0, -72.0)], 38),
    ])
    outer = _mirror_right_contour_to_ccw(right_pts)

    # Tall regal narrowed knightly almond Void eyes (IPD = 64 mm, X_arc = ±33.0 mm)
    eye_r = _almond_poly(33.0, -6.0, rx=12.8, ry=21.2, rot_deg=8.0, pinch=0.25, n_seg=40)

    # Heavy armored visor brow crest + towering antler spine keels + regal chin plate
    antler_main_r = _centerline_ribbon(
        [(38.0, 38.0), (58.0, 70.0), (68.0, 108.0), (62.0, 138.0), (54.0, 158.0)],
        [10.0, 11.2, 9.6, 6.4, 1.8],
        prof_baroque_keel(z_foot=5.0, z_peak_fn=lambda s: 10.6 - 2.0 * s, sharpness=0.72),
        n_s=50, n_u=22, z_base=0.4, name="pv_antler_main",
    )
    antler_mid_r = _centerline_ribbon(
        [(50.0, 96.0), (38.0, 118.0), (19.0, 134.0)],
        [6.8, 5.0, 1.6],
        prof_baroque_keel(z_foot=5.0, z_peak_fn=9.4, sharpness=0.68),
        n_s=28, n_u=16, z_base=0.4, name="pv_antler_mid",
    )
    visor_brow_r = _centerline_ribbon(
        [(0.0, 26.0), (28.0, 30.0), (60.0, 22.0), (72.0, 6.0)],
        [7.2, 7.6, 6.8, 4.8],
        prof_concave_fluted_band(z_foot=5.2, z_rim_in=10.2, z_rim_out=10.6, z_floor=7.8),
        n_s=36, n_u=18, z_base=0.4, name="pv_brow",
    )
    mandible_keel = _centerline_ribbon(
        [(0.0, 34.0), (0.0, -4.0), (0.0, -40.0), (0.0, -68.0)],
        [6.8, 8.2, 6.4, 2.6],
        prof_baroque_keel(z_foot=5.2, z_peak_fn=10.8, sharpness=0.72),
        n_s=38, n_u=18, z_base=0.4, name="pv_keel",
    )
    reliefs = [mirror_x_union(antler_main_r + antler_mid_r + visor_brow_r), mandible_keel]
    return _build_hk_mask_shell(
        outer, [eye_r], reliefs, bridge_xy=(59.0, -10.0),
        thick=6.2, r_horiz=76.0, r_vert=178.0, with_rig=with_rig,
    )


def build_c005_pure_vessel_pauldron() -> mf.Manifold:
    """H02: Curved pale-metal layered gothic armored shoulder pauldron (2-axis shoulder dome wrap; L+R pair packs on 1 plate!)."""
    # 3 overlapping beveled gothic armor lames + bold central Pale King keel + rivets!
    lame1 = _mirror_right_contour_to_ccw(_spline_chain([
        ([(0.0, 48.0), (38.0, 44.0), (64.0, 22.0), (68.0, 0.0), (40.0, -7.0), (0.0, -14.0)], 30),
    ]))
    lame2 = _mirror_right_contour_to_ccw(_spline_chain([
        ([(0.0, 10.0), (46.0, 5.0), (60.0, -15.0), (48.0, -32.0), (0.0, -38.0)], 28),
    ]))
    lame3 = _mirror_right_contour_to_ccw(_spline_chain([
        ([(0.0, -15.0), (42.0, -20.0), (50.0, -39.0), (30.0, -51.0), (0.0, -54.0)], 26),
    ]))
    s1 = _build_quarter_round_nonconvex_slab(lame1, thick=7.0, bev_top=1.7, bev_bot=0.4, n_top_steps=6)
    s2 = _build_quarter_round_nonconvex_slab(lame2, thick=5.8, bev_top=1.5, bev_bot=0.4, n_top_steps=5)
    s3 = _build_quarter_round_nonconvex_slab(lame3, thick=4.8, bev_top=1.3, bev_bot=0.4, n_top_steps=5)

    # Raised central knightly spine keel + gothic fluted upper rim + armored shoulder rivets!
    spine = _centerline_ribbon(
        [(0.0, 46.0), (0.0, 8.0), (0.0, -24.0), (0.0, -51.0)],
        [7.0, 8.6, 7.0, 3.0],
        prof_baroque_keel(z_foot=4.5, z_peak_fn=10.2, sharpness=0.72), n_s=52, n_u=22, z_base=0.4, name="pv_p_spine",
    )
    rim_r = _centerline_ribbon(
        [(0.0, 44.0), (32.0, 39.0), (57.0, 19.0), (60.0, 2.0)],
        [4.8, 5.0, 4.6, 3.8],
        prof_concave_fluted_band(z_foot=5.0, z_rim_in=8.6, z_rim_out=9.0, z_floor=6.6),
        n_s=40, n_u=20, z_base=0.4, name="pv_p_rim",
    )
    rivets = mirror_x_union(union_all([
        make_domed_bead_mm(46.0, 10.0, 3.2, 3.2, z_base=2.0, z_foot=6.6, z_peak=9.4, n_ang=22, n_rad=8),
        make_domed_bead_mm(40.0, -18.0, 2.8, 2.8, z_base=2.0, z_foot=5.4, z_peak=8.2, n_ang=20, n_rad=7),
        make_domed_bead_mm(28.0, -37.0, 2.6, 2.6, z_base=2.0, z_foot=4.4, z_peak=7.0, n_ang=20, n_rad=7),
    ]))
    flat = clip_flat_back_mm(union_all([s1, s2, s3, spine, mirror_x_union(rim_r), rivets]))
    # 3 hidden underside 25mm strap bridges (top + left + right) -> genus >= 3!
    brs = [
        _make_clean_underside_bridge(0.0, 27.0, tun_w=16.0, tun_h=3.2, length=10.0, axis="x", base_embed=1.4),
        _make_clean_underside_bridge(-36.0, -6.0, tun_w=16.0, tun_h=3.2, length=10.0, axis="y", base_embed=1.4),
        _make_clean_underside_bridge(36.0, -6.0, tun_w=16.0, tun_h=3.2, length=10.0, axis="y", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=96.0, r_vert=150.0, bridges=None, max_edge_mm=2.5)


def build_c005_pale_king_wyrm_clasp() -> mf.Manifold:
    """H03: Pale King 7-spike Wyrm-Seal royal chest clasp (~96 x 68 mm)."""
    parts: list[mf.Manifold] = []
    # Sweeping lower Wyrm cradle arch + 7 iconic radiating Pale King crown spikes!
    cradle = _centerline_ribbon(
        [(-44.0, 8.0), (-26.0, -16.0), (0.0, -26.0), (26.0, -16.0), (44.0, 8.0)],
        [5.2, 7.6, 9.2, 7.6, 5.2],
        prof_concave_fluted_band(z_foot=2.2, z_rim_in=8.2, z_rim_out=8.4, z_floor=5.8),
        n_s=64, n_u=24, z_base=0.0, name="pk_cradle",
    )
    parts.append(cradle)
    # 7 radiating sculpted Pale King crown tines (central tallest, symmetrical flanking tines!)
    tine_specs = [
        (0.0, 34.0, 5.4, 9.8),
        (16.0, 29.0, 4.6, 9.2),
        (30.0, 21.0, 4.0, 8.6),
        (42.0, 12.0, 3.4, 8.0),
    ]
    for tx, ty_tip, w0, zp in tine_specs:
        tine = _centerline_ribbon(
            [(0.55 * tx, -16.0), (0.82 * tx, 4.0), (tx, ty_tip)],
            [w0, 0.78 * w0, 1.3],
            prof_baroque_keel(z_foot=2.2, z_peak_fn=lambda s, z=zp: z - 2.2 * s, sharpness=0.72),
            n_s=36, n_u=18, z_base=0.0, name="pk_tine",
        )
        parts.append(tine if tx == 0.0 else mirror_x_union(tine))
    # Central royal diamond bezel & faceted pale-soul stone + base shield backing
    backing = _beveled_ring_ribbon_circle(0.0, -4.0, r_in=14.0, r_out=22.0, z_foot=2.0, z_peak=7.6, n_seg=56, n_u=20, name="pk_ring")
    bez = make_beveled_diamond_bezel_mm(0.0, -4.0, 11.5, 16.0, 8.2, 11.4, 4.4, 6.2, z_base=0.0, z_skirt=4.0, z_ridge=10.6, z_groove=7.2)
    gem = make_faceted_diamond_gem_mm(0.0, -4.0, 4.4, 6.2, z_base=4.0, z_girdle=8.4, z_apex=12.0)
    parts.extend([backing, bez, gem])
    m = clip_flat_back(union_all(parts), z_min=0.0)
    m = apply_brooch_pin_channel(m, cx=0.0, cy=-4.0, length=32.5, width=5.6, depth=1.85)
    m = apply_magnet_pocket(m, cx=0.0, cy=-4.0, dia=8.2, depth=2.0)
    m = apply_magnet_pocket(m, cx=-24.0, cy=-14.0, dia=6.2, depth=1.9)
    m = apply_magnet_pocket(m, cx=24.0, cy=-14.0, dia=6.2, depth=1.9)
    return _ground_manifold(m, center_xy=True)


def build_c005_p01_white_palace_clasp() -> mf.Manifold:
    """P01: White Palace pointed gothic-arch armored cape clasps."""
    outer = _mirror_right_contour_to_ccw(_spline_chain([
        ([(0.0, 19.0), (16.0, 14.0), (24.0, 0.0), (16.0, -14.0), (0.0, -19.0)], 24),
    ]))
    slab = _build_quarter_round_nonconvex_slab(outer, thick=6.0, bev_top=1.3, bev_bot=0.4, n_top_steps=5)
    chev = _centerline_ribbon(
        [(-16.0, -4.0), (0.0, 10.0), (16.0, -4.0)], [3.0, 3.8, 3.0],
        prof_baroque_keel(z_foot=4.5, z_peak_fn=7.8, sharpness=0.70), n_s=28, n_u=16, z_base=3.0, name="wp_chev",
    )
    gem = make_faceted_diamond_gem_mm(0.0, -4.0, 4.2, 6.2, z_base=3.0, z_girdle=6.4, z_apex=8.4)
    m = clip_flat_back(slab + chev + gem, z_min=0.0)
    m = _apply_standard_charm_back(m, 48.0, 38.0, z_floor=4.4, brooch_len=26.0)
    return _ground_manifold(m, center_xy=True)


def build_c005_p02_seal_chain_link() -> mf.Manifold:
    """P02: Heavy beveled Black Egg Seal gothic-lozenge chain link."""
    ang = np.linspace(0.0, 2.0 * math.pi, 56, endpoint=False)
    # Elongated gothic pointed stadium ring
    ro_x = 14.0 * np.cos(ang)
    ro_y = 21.5 * np.sin(ang) * (1.0 + 0.08 * np.abs(np.sin(ang)))
    ri_x = 8.4 * np.cos(ang)
    ri_y = 14.8 * np.sin(ang)
    p_out = np.column_stack([ro_x, ro_y])
    p_in = np.column_stack([ri_x, ri_y])
    ring = clip_flat_back_mm(build_closed_ring_ribbon_mm(
        p_in, p_out, prof_baroque_keel(z_foot=2.2, z_peak_fn=6.8, sharpness=0.65), n_u=20, z_base=0.0, name="seal_link",
    ))
    studs = mirror_x_union(make_domed_bead_mm(11.2, 0.0, 2.8, 4.4, z_base=0.0, z_foot=4.5, z_peak=7.6, n_ang=20, n_rad=7))
    return _ground_manifold(clip_flat_back(ring + studs, z_min=0.0), center_xy=True)


def build_c005_p03_wrist_guard_plate() -> mf.Manifold:
    """P03: Curved Pale Knight forearm wrist-guard armor plate."""
    outer = _mirror_right_contour_to_ccw(_spline_chain([
        ([(0.0, 27.0), (26.0, 24.0), (38.0, 8.0), (34.0, -18.0), (16.0, -25.0), (0.0, -27.0)], 28),
    ]))
    slab = _build_quarter_round_nonconvex_slab(outer, thick=5.4, bev_top=1.3, bev_bot=0.4, n_top_steps=5)
    keel = _centerline_ribbon(
        [(0.0, 23.0), (0.0, 0.0), (0.0, -23.0)], [4.8, 6.2, 4.2],
        prof_baroque_keel(z_foot=4.4, z_peak_fn=7.8, sharpness=0.70), n_s=32, n_u=18, z_base=0.4, name="wg_keel",
    )
    flat = clip_flat_back_mm(slab + keel)
    br_L = _make_clean_underside_bridge(-24.0, 0.0, tun_w=10.4, tun_h=2.6, length=9.2, axis="y", base_embed=1.3)
    br_R = _make_clean_underside_bridge(24.0, 0.0, tun_w=10.4, tun_h=2.6, length=9.2, axis="y", base_embed=1.3)
    return apply_mw99_dome_wrap(union_all([flat, br_L, br_R]), r_horiz=46.0, r_vert=None, bridges=None, max_edge_mm=2.2)


# ===========================================================================
# C006 — QUIRREL (Hollow Knight)
# ===========================================================================
def build_c006_quirrel_monomon_mask(with_rig: bool = True) -> mf.Manifold:
    """Quirrel's iconic curved Monomon 6-Eye Forehead Mask worn tilted atop the brow (exact +2 genus lock!)."""
    # Classic Monomon the Teacher sleek elongated teardrop-oval dome mask (worn tilted atop Quirrel's brow/headband!)
    right_pts = _spline_chain([
        ([(0.0, 66.0), (36.0, 62.0), (66.0, 42.0), (80.0, 8.0), (74.0, -30.0), (50.0, -58.0), (22.0, -70.0), (0.0, -72.0)], 44),
    ])
    outer = _mirror_right_contour_to_ccw(right_pts)

    # Monomon's iconic 6 symmetrical ocular eyes (3 vertical-curved pairs: upper-outer, mid-large primary at IPD=64mm, lower-inner!)
    eye_mid_r = _ellipse_poly(33.0, 4.0, rx=11.5, ry=15.0, rot_deg=6.0, n_seg=36)      # Large primary pair (IPD=64 mm!)
    eye_top_r = _ellipse_poly(37.0, 34.0, rx=8.0, ry=10.0, rot_deg=-10.0, n_seg=32)    # Upper-outer pair
    eye_bot_r = _ellipse_poly(24.0, -28.0, rx=7.4, ry=9.2, rot_deg=14.0, n_seg=32)     # Lower-inner pair

    # Proud concentric sculpted ocular bezel rings framing all 6 Monomon eyes + archive dorsal ridge!
    def _oval_bezel(cx, cy, rx, ry, rot_deg):
        ep_in = _ellipse_poly(cx, cy, rx + 0.6, ry + 0.6, rot_deg, n_seg=40)
        ep_out = _ellipse_poly(cx, cy, rx + 5.2, ry + 5.2, rot_deg, n_seg=40)
        return clip_flat_back_mm(build_closed_ring_ribbon_mm(
            ep_in, ep_out, prof_baroque_keel(z_foot=4.4, z_peak_fn=7.6, sharpness=0.52), n_u=18, z_base=0.6, name="mono_eye_ring",
        ))

    bez_r = union_all([
        _oval_bezel(33.0, 4.0, 11.5, 15.0, 6.0),
        _oval_bezel(37.0, 34.0, 8.0, 10.0, -10.0),
        _oval_bezel(24.0, -28.0, 7.4, 9.2, 14.0),
    ])
    crest_mid = _centerline_ribbon(
        [(0.0, 58.0), (0.0, 10.0), (0.0, -32.0), (0.0, -64.0)],
        [5.5, 7.2, 5.8, 3.0],
        prof_baroque_keel(z_foot=4.4, z_peak_fn=7.4, sharpness=0.45), n_s=42, n_u=18, z_base=0.4, name="mono_spine",
    )
    rim_r = _centerline_ribbon(
        [(0.0, 60.0), (40.0, 52.0), (68.0, 26.0), (70.0, -16.0), (46.0, -50.0), (0.0, -64.0)],
        [4.8, 5.0, 5.2, 5.0, 4.8, 4.2],
        prof_concave_fluted_band(z_foot=4.2, z_rim_in=6.8, z_rim_out=7.0, z_floor=5.4),
        n_s=52, n_u=18, z_base=0.4, name="mono_rim",
    )
    reliefs = [mirror_x_union(bez_r + rim_r), crest_mid]
    # 6 pierced eyes => genus(clean) = 6, adding 2 temple headband bridges => genus(rigged) = 8 = 6 + 2!
    return _build_hk_mask_shell(
        outer, [eye_mid_r, eye_top_r, eye_bot_r], reliefs, bridge_xy=(58.0, -12.0),
        thick=5.2, r_horiz=82.0, r_vert=128.0, with_rig=with_rig,
    )


def build_c006_quirrel_nail_hilt() -> mf.Manifold:
    """H02: Quirrel's weathered traveler Nail pommel & leather-wrap collar (hilt hardware only, zero blade!)."""
    parts: list[mf.Manifold] = []
    # Hammered ovoid traveler pommel + bottom lanyard eyelet ring
    pom = make_domed_bead_mm(0.0, 38.0, 12.5, 15.0, z_base=0.0, z_foot=3.5, z_peak=9.8, n_ang=36, n_rad=10)
    lanyard = make_jump_ring_eyelet(0.0, 54.0, outer_r=6.4, hole_r=3.0, z_base=0.0, z_top=6.2, bevel=0.8, n_seg=36)
    # Tapered grip core + diagonal crisscross leather wrap bands!
    grip = _centerline_ribbon(
        [(0.0, 32.0), (0.0, 4.0), (0.0, -24.0), (0.0, -48.0)],
        [8.4, 7.6, 10.6, 3.2],
        prof_baroque_keel(z_foot=2.4, z_peak_fn=9.2, sharpness=0.42), n_s=48, n_u=22, z_base=0.0, name="q_grip",
    )
    wraps = []
    for wy in (20.0, 10.0, 0.0, -10.0):
        wraps.append(_centerline_ribbon(
            [(-9.2, wy - 3.0), (0.0, wy), (9.2, wy + 3.0)], [2.4, 2.8, 2.4],
            prof_baroque_keel(z_foot=2.4, z_peak_fn=10.4, sharpness=0.38), n_s=24, n_u=16, z_base=0.0, name="q_wrap",
        ))
        wraps.append(_centerline_ribbon(
            [(-9.2, wy + 3.0), (0.0, wy), (9.2, wy - 3.0)], [2.4, 2.8, 2.4],
            prof_baroque_keel(z_foot=2.4, z_peak_fn=10.4, sharpness=0.38), n_s=24, n_u=16, z_base=0.0, name="q_wrap2",
        ))
    # Forged angular battle-worn crossguard collar
    guard_r = _centerline_ribbon(
        [(0.0, -22.0), (14.0, -23.0), (27.0, -20.0), (31.0, -15.0)],
        [7.4, 6.2, 4.8, 2.4],
        prof_baroque_keel(z_foot=2.4, z_peak_fn=9.6, sharpness=0.62), n_s=36, n_u=18, z_base=0.0, name="q_guard",
    )
    studs = mirror_x_union(make_domed_bead_mm(18.0, -22.0, 3.0, 3.0, z_base=2.0, z_foot=6.2, z_peak=9.8, n_ang=22, n_rad=7))
    parts.extend([pom, lanyard, grip, mirror_x_union(guard_r), studs] + wraps)
    m = clip_flat_back(union_all(parts), z_min=0.0)
    m = apply_brooch_pin_channel(m, cx=0.0, cy=-22.0, length=30.0, width=5.4, depth=1.8)
    m = apply_magnet_pocket(m, cx=0.0, cy=4.0, dia=8.2, depth=2.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=-22.0, dia=8.2, depth=2.0)
    return _ground_manifold(m, center_xy=True)


def build_c006_teachers_archive_brooch() -> mf.Manifold:
    """H03: Fog Canyon Teacher's Archive Monomon tablet cloak brooch (~62 x 84 mm)."""
    outer = _mirror_right_contour_to_ccw(_spline_chain([
        ([(0.0, 42.0), (24.0, 38.0), (31.0, 24.0), (30.0, -24.0), (22.0, -38.0), (0.0, -42.0)], 32),
    ]))
    slab = _build_quarter_round_nonconvex_slab(outer, thick=7.2, bev_top=1.6, bev_bot=0.4, n_top_steps=6)
    bay_cs = mf.CrossSection([outer]).offset(-5.5, mf.JoinType.Round)
    bay = mf.Manifold.extrude(bay_cs, 3.0).translate([0.0, 0.0, 4.8])

    # Sculpted Monomon jellyfish-bell dome + 3 flowing archive tentacles + 6 ocular archive pearls!
    bell = make_domed_bead_mm(0.0, 12.0, 16.5, 14.0, z_base=3.0, z_foot=5.2, z_peak=9.8, n_ang=36, n_rad=10)
    tent_mid = _centerline_ribbon(
        [(0.0, 2.0), (0.0, -14.0), (0.0, -30.0)], [3.6, 3.0, 1.6],
        prof_baroque_keel(z_foot=4.8, z_peak_fn=8.2, sharpness=0.55), n_s=28, n_u=16, z_base=3.0, name="arc_tm",
    )
    tent_r = _centerline_ribbon(
        [(9.0, 4.0), (14.0, -12.0), (10.0, -28.0)], [3.0, 2.6, 1.4],
        prof_baroque_keel(z_foot=4.8, z_peak_fn=7.8, sharpness=0.55), n_s=28, n_u=16, z_base=3.0, name="arc_tr",
    )
    # 6 Monomon archive eyes sculpted in relief across the jellyfish bell!
    eyes_r = union_all([
        make_domed_bead_mm(7.2, 18.0, 2.6, 2.6, z_base=4.0, z_foot=7.8, z_peak=10.2, n_ang=20, n_rad=7),
        make_domed_bead_mm(9.0, 11.5, 3.0, 3.0, z_base=4.0, z_foot=7.8, z_peak=10.6, n_ang=20, n_rad=7),
        make_domed_bead_mm(6.0, 5.5, 2.4, 2.4, z_base=4.0, z_foot=7.6, z_peak=10.0, n_ang=20, n_rad=7),
    ])
    # Inscribed archive tablet rune bars flanking lower half
    rune_r = _centerline_ribbon(
        [(20.0, 26.0), (20.0, 0.0), (20.0, -26.0)], [2.2, 2.2, 2.2],
        prof_baroque_keel(z_foot=4.8, z_peak_fn=7.4, sharpness=0.55), n_s=24, n_u=14, z_base=3.0, name="arc_rune",
    )
    m = clip_flat_back((slab - bay) + bell + tent_mid + mirror_x_union(tent_r + eyes_r + rune_r), z_min=0.0)
    m = _apply_standard_charm_back(m, 62.0, 84.0, z_floor=4.6, brooch_len=32.0)
    return _ground_manifold(m, center_xy=True)


def build_c006_p01_traveler_belt_buckle() -> mf.Manifold:
    """P01: Chunky chamfered traveler's oval-frame leather belt buckle (32mm strap pass-through)."""
    ang = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
    p_out = np.column_stack([34.0 * np.cos(ang), 24.0 * np.sin(ang)])
    p_in = np.column_stack([24.0 * np.cos(ang), 15.5 * np.sin(ang)])
    frame = clip_flat_back_mm(build_closed_ring_ribbon_mm(
        p_in, p_out, prof_concave_fluted_band(z_foot=2.4, z_rim_in=8.2, z_rim_out=8.4, z_floor=6.0), n_u=22, z_base=0.0, name="q_buckle",
    ))
    bar = _chamfered_box(6.2, 36.0, 6.8, bevel=1.0, cx=-6.0, cy=0.0, z0=0.0)
    tongue = _chamfered_box(18.0, 4.4, 3.2, bevel=0.6, cx=4.0, cy=0.0, z0=4.6)
    rivets = union_all([
        make_domed_bead_mm(29.0 * math.cos(a), 19.8 * math.sin(a), 2.4, 2.4, z_base=2.0, z_foot=6.8, z_peak=9.2, n_ang=18, n_rad=6)
        for a in np.linspace(0.0, 2.0 * math.pi, 8, endpoint=False)
    ])
    return _ground_manifold(clip_flat_back(frame + bar + tongue + rivets, z_min=0.0), center_xy=True)


def build_c006_p02_satchel_clasp() -> mf.Manifold:
    """P02: Fog Canyon arched leather satchel clasp plate."""
    outer = _mirror_right_contour_to_ccw(_spline_chain([
        ([(0.0, 17.0), (16.0, 15.0), (21.0, 4.0), (19.0, -14.0), (0.0, -17.0)], 24),
    ]))
    slab = _build_quarter_round_nonconvex_slab(outer, thick=6.0, bev_top=1.3, bev_bot=0.4, n_top_steps=5)
    riv = make_domed_bead_mm(0.0, 2.0, 5.8, 5.8, z_base=3.0, z_foot=5.2, z_peak=8.8, n_ang=26, n_rad=8)
    m = clip_flat_back(slab + riv, z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=-5.0, bar_width=3.6, bar_thick=1.35, tunnel_w=2.6, tunnel_h=1.55, pocket_len=2.8, axis="x")
    return _ground_manifold(m, center_xy=True)


def build_c006_p03_strap_keeper() -> mf.Manifold:
    """P03: Chamfered traveler belt strap keeper loop."""
    outer = _chamfered_box(38.0, 16.0, 11.4, bevel=1.4, cx=0.0, cy=0.0, z0=0.0)
    slot = _beveled_slot_cutter(30.4, 18.0, 2.8, 8.6, flare=0.6, cx=0.0, cy=0.0)
    # Use clean horizontal pass-through bore along Y for strap
    hole = mf.Manifold.cube([30.2, 20.0, 5.4], center=True).translate([0.0, 0.0, 5.7])
    rib = _centerline_ribbon([(-15.0, 0.0), (0.0, 0.0), (15.0, 0.0)], [2.2, 2.6, 2.2], prof_baroque_keel(z_foot=10.5, z_peak_fn=12.4, sharpness=0.55), n_s=24, n_u=14, z_base=9.0, name="keep_r")
    return _ground_manifold(clip_flat_back((outer - hole) + rib, z_min=0.0), center_xy=True)


# ===========================================================================
# C007 — SHAKRA & SHERMA (Hollow Knight: Silksong)
# ===========================================================================
def build_c007_shakra_chakram_armband() -> mf.Manifold:
    """H01: Shakra's curved brass chakram throwing-ring upper-armband (2-axis arm wrap!)."""
    # Concentric double-blade warrior chakram ring with radial nomadic etch-spokes & hammered studs!
    outer_blade = _beveled_ring_ribbon_circle(0.0, 0.0, r_in=38.0, r_out=56.0, z_foot=2.0, z_peak=7.6, n_seg=80, n_u=26, fluted=True, z_floor=5.4, name="chakram_out")
    inner_ring = _beveled_ring_ribbon_circle(0.0, 0.0, r_in=26.0, r_out=34.5, z_foot=2.0, z_peak=7.2, n_seg=72, n_u=22, name="chakram_in")
    # 8 sculpted warrior blade-bridges & raised brass studs tying inner & outer chakram rings!
    spokes = []
    studs = []
    for k in range(8):
        a = k * (math.pi / 4.0)
        ca, sa = math.cos(a), math.sin(a)
        spokes.append(_centerline_ribbon(
            [(28.0 * ca, 28.0 * sa), (36.5 * ca, 36.5 * sa), (46.0 * ca, 46.0 * sa)],
            [4.2, 5.0, 3.6], prof_baroque_keel(z_foot=2.0, z_peak_fn=8.2, sharpness=0.68), n_s=20, n_u=16, z_base=0.0, name="chk_sp",
        ))
        studs.append(make_domed_bead_mm(47.0 * ca, 47.0 * sa, 3.2, 3.2, z_base=1.0, z_foot=5.8, z_peak=9.2, n_ang=22, n_rad=7))
        # Subtle outward warrior notch-fin on the 4 cardinal points
        if k % 2 == 0:
            spokes.append(_faceted_radial_spike(49.0, 61.5, math.degrees(a), base_half_w=5.0, z_thick=5.8, z_peak=7.8))

    flat = clip_flat_back_mm(union_all([outer_blade, inner_ring] + spokes + studs))
    # 2 hidden underside elastic arm-strap bridges tucked cleanly behind solid left/right outer rim!
    br_L = _make_clean_underside_bridge(-46.0, 0.0, tun_w=10.4, tun_h=2.6, length=9.6, axis="y", base_embed=1.4)
    br_R = _make_clean_underside_bridge(46.0, 0.0, tun_w=10.4, tun_h=2.6, length=9.6, axis="y", base_embed=1.4)
    return apply_mw99_dome_wrap(union_all([flat, br_L, br_R]), r_horiz=58.0, r_vert=195.0, bridges=None, max_edge_mm=2.2)


def build_c007_sherma_chime_bell() -> mf.Manifold:
    """H02: Sherma's Pharloom pilgrim chime-bell & striker pendant (dead-flat Z=0, high-domed acoustic moldings!)."""
    # Iconic Sherma stepped cast-bronze pilgrim bell cap + twin acoustic ribs + hanging teardrop striker!
    bell_outer = _mirror_right_contour_to_ccw(_spline_chain([
        ([(0.0, 44.0), (17.0, 42.0), (29.0, 28.0), (35.0, 5.0), (42.0, -16.0), (38.0, -23.0), (0.0, -26.0)], 34),
    ]))
    slab = _build_quarter_round_nonconvex_slab(bell_outer, thick=9.8, bev_top=2.4, bev_bot=0.4, n_top_steps=7)

    # High-domed pilgrim crown cap + 3 concentric acoustic brass molding bands!
    crown = make_domed_bead_mm(0.0, 16.0, 28.0, 24.0, z_base=2.0, z_foot=7.0, z_peak=14.4, n_ang=44, n_rad=12)
    rib1 = _centerline_ribbon([(-31.0, 5.0), (0.0, 0.0), (31.0, 5.0)], [4.2, 5.0, 4.2], prof_baroque_keel(z_foot=7.2, z_peak_fn=13.4, sharpness=0.48), n_s=40, n_u=20, z_base=2.0, name="bell_r1")
    rib2 = _centerline_ribbon([(-37.0, -12.0), (0.0, -18.0), (37.0, -12.0)], [4.4, 5.4, 4.4], prof_concave_fluted_band(z_foot=6.8, z_rim_in=12.4, z_rim_out=12.8, z_floor=9.8), n_s=44, n_u=22, z_base=2.0, name="bell_r2")
    # Hanging clapper striker rod & round bronze chime-bead below the bell mouth!
    rod = _centerline_ribbon([(0.0, -18.0), (0.0, -32.0), (0.0, -42.0)], [5.0, 4.2, 5.0], prof_baroque_keel(z_foot=2.4, z_peak_fn=8.6, sharpness=0.45), n_s=24, n_u=16, z_base=0.0, name="bell_rod")
    clapper = make_domed_bead_mm(0.0, -43.0, 11.2, 11.2, z_base=0.0, z_foot=3.6, z_peak=12.4, n_ang=32, n_rad=10)
    # Top hanging pilgrim bail ring & flanking chime beads
    bail = make_jump_ring_eyelet(0.0, 49.0, outer_r=8.2, hole_r=3.8, z_base=0.0, z_top=8.4, bevel=0.95, n_seg=36)
    flank = mirror_x_union(make_domed_bead_mm(24.0, -4.0, 3.6, 3.6, z_base=3.0, z_foot=9.0, z_peak=12.8, n_ang=22, n_rad=8))

    m = clip_flat_back(union_all([slab, crown, rib1, rib2, rod, clapper, bail, flank]), z_min=0.0)
    m = apply_brooch_pin_channel(m, cx=0.0, cy=4.0, length=32.5, width=5.6, depth=1.85)
    m = apply_magnet_pocket(m, cx=0.0, cy=4.0, dia=8.2, depth=2.1)
    m = apply_magnet_pocket(m, cx=0.0, cy=-16.0, dia=8.2, depth=2.0)
    return _ground_manifold(m, center_xy=True)


def build_c007_shakra_forehead_crest() -> mf.Manifold:
    """H03: Shakra's curved nomadic warrior forehead band crest (2-axis head dome wrap)."""
    band = _centerline_ribbon(
        [(-76.0, -6.0), (-42.0, 4.0), (0.0, 10.0), (42.0, 4.0), (76.0, -6.0)],
        [6.2, 7.6, 9.5, 7.6, 6.2],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=6.4, z_rim_out=6.6, z_floor=4.6),
        n_s=72, n_u=24, z_base=0.0, name="shakra_band",
    )
    # Twin outward-sweeping nomadic warrior crest-wings rising from center brow!
    horn_r = _centerline_ribbon(
        [(0.0, 12.0), (18.0, 22.0), (40.0, 26.0), (58.0, 18.0)],
        [6.4, 5.8, 4.4, 1.8],
        prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=lambda s: 7.4 - 2.0 * s, ridge_u=0.45),
        n_s=44, n_u=20, z_base=0.0, name="shakra_wing",
    )
    # Central mini chakram brow medallion + nomadic chevron pearls!
    ctr_ring = _beveled_ring_ribbon_circle(0.0, 12.0, r_in=8.5, r_out=15.0, z_foot=2.2, z_peak=8.4, n_seg=56, n_u=20, name="shakra_ctr")
    ctr_gem = make_faceted_diamond_gem_mm(0.0, 12.0, 5.2, 7.4, z_base=2.0, z_girdle=6.8, z_apex=9.8)
    studs = mirror_x_union(union_all([
        make_domed_bead_mm(32.0, 6.0, 3.0, 3.0, z_base=1.0, z_foot=5.2, z_peak=8.2, n_ang=20, n_rad=7),
        make_domed_bead_mm(54.0, 0.0, 2.6, 2.6, z_base=1.0, z_foot=4.8, z_peak=7.6, n_ang=20, n_rad=7),
    ]))
    flat = clip_flat_back_mm(union_all([band, mirror_x_union(horn_r), ctr_ring, ctr_gem, studs]))
    brs = [
        _make_clean_underside_bridge(0.0, 10.0, tun_w=10.4, tun_h=2.6, length=8.8, axis="y", base_embed=1.3),
        _make_clean_underside_bridge(-48.0, 2.0, tun_w=10.4, tun_h=2.6, length=8.8, axis="y", base_embed=1.3),
        _make_clean_underside_bridge(48.0, 2.0, tun_w=10.4, tun_h=2.6, length=8.8, axis="y", base_embed=1.3),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=81.0, r_vert=138.0, bridges=None, max_edge_mm=2.2)


def build_c007_p01_pilgrim_robe_clasp() -> mf.Manifold:
    """P01: Brass Pharloom pilgrim robe clasp with chime-ring relief."""
    outer = _mirror_right_contour_to_ccw(_spline_chain([
        ([(0.0, 19.0), (16.0, 16.0), (23.0, 0.0), (16.0, -16.0), (0.0, -19.0)], 26),
    ]))
    slab = _build_quarter_round_nonconvex_slab(outer, thick=6.0, bev_top=1.3, bev_bot=0.4, n_top_steps=5)
    ring = _beveled_ring_ribbon_circle(0.0, 0.0, r_in=7.5, r_out=12.0, z_foot=4.4, z_peak=7.6, n_seg=44, n_u=16, z_base=3.0, name="pilg_ring")
    ctr = make_domed_bead_mm(0.0, 0.0, 4.8, 4.8, z_base=3.0, z_foot=5.2, z_peak=8.4, n_ang=24, n_rad=8)
    m = clip_flat_back(slab + ring + ctr, z_min=0.0)
    m = _apply_standard_charm_back(m, 46.0, 38.0, z_floor=4.3, brooch_len=24.0)
    return _ground_manifold(m, center_xy=True)


def build_c007_p02_chime_bead_charm() -> mf.Manifold:
    """P02: Sherma sculpted mini pilgrim chime-bell charm."""
    outer = _mirror_right_contour_to_ccw(_spline_chain([
        ([(0.0, 12.0), (9.5, 9.0), (12.8, -5.0), (10.5, -10.0), (0.0, -11.0)], 22),
    ]))
    slab = _build_quarter_round_nonconvex_slab(outer, thick=6.2, bev_top=1.4, bev_bot=0.4, n_top_steps=5)
    dome = make_domed_bead_mm(0.0, 1.0, 8.8, 8.0, z_base=2.0, z_foot=4.8, z_peak=8.4, n_ang=28, n_rad=8)
    eye = make_jump_ring_eyelet(0.0, 15.0, outer_r=4.6, hole_r=2.1, z_base=0.0, z_top=5.4, bevel=0.65, n_seg=28)
    drop = make_domed_bead_mm(0.0, -13.0, 3.6, 3.6, z_base=0.0, z_foot=2.6, z_peak=6.4, n_ang=20, n_rad=7)
    m = clip_flat_back(slab + dome + eye + drop, z_min=0.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=6.2, depth=2.0)
    return _ground_manifold(m, center_xy=True)


def build_c007_p03_chakram_belt_ring() -> mf.Manifold:
    """P03: Nomadic brass chakram hanging belt ring."""
    ring = _beveled_ring_ribbon_circle(0.0, 0.0, r_in=14.8, r_out=22.0, z_foot=2.0, z_peak=6.8, n_seg=56, n_u=20, fluted=True, z_floor=5.0, name="chk_belt_r")
    tabs = union_all([
        make_domed_bead_mm(18.5 * math.cos(a), 18.5 * math.sin(a), 2.8, 2.8, z_base=1.0, z_foot=5.2, z_peak=7.8, n_ang=18, n_rad=6)
        for a in (0.0, 0.5 * math.pi, math.pi, 1.5 * math.pi)
    ])
    return _ground_manifold(clip_flat_back(ring + tabs, z_min=0.0), center_xy=True)


def build_c007_p04_cartographer_scroll_buckle() -> mf.Manifold:
    """P04: Shakra's nomadic cartographer map-scroll belt buckle plaque (~72 x 52 mm)."""
    outer = _mirror_right_contour_to_ccw(_spline_chain([
        ([(0.0, 26.0), (26.0, 24.0), (36.0, 12.0), (36.0, -12.0), (26.0, -24.0), (0.0, -26.0)], 30),
    ]))
    slab = _build_quarter_round_nonconvex_slab(outer, thick=7.4, bev_top=1.6, bev_bot=0.4, n_top_steps=6)
    bay_cs = mf.CrossSection([outer]).offset(-5.6, mf.JoinType.Round)
    bay = mf.Manifold.extrude(bay_cs, 3.0).translate([0.0, 0.0, 5.0])
    # Sculpted nomadic compass rose + cartographer scroll bars!
    star = make_radial_star_mm(0.0, 0.0, n_points=8, r_outer_even=18.5, r_outer_odd=12.0, r_valley=5.6, z_base=3.0, z_skirt=5.4, z_valley=7.0, z_apex=10.2)
    rivets = mirror_x_union(union_all([
        make_domed_bead_mm(26.0, 14.0, 2.6, 2.6, z_base=4.0, z_foot=6.8, z_peak=9.0, n_ang=18, n_rad=6),
        make_domed_bead_mm(26.0, -14.0, 2.6, 2.6, z_base=4.0, z_foot=6.8, z_peak=9.0, n_ang=18, n_rad=6),
    ]))
    m = clip_flat_back((slab - bay) + star + rivets, z_min=0.0)
    m = apply_brooch_pin_channel(m, cx=0.0, cy=0.0, length=32.5, width=5.6, depth=1.85)
    m = apply_magnet_pocket(m, cx=-18.0, cy=0.0, dia=8.2, depth=2.0)
    m = apply_magnet_pocket(m, cx=18.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground_manifold(m, center_xy=True)


# ===========================================================================
# C008 — MANTIS LORDS / SISTERS OF BATTLE (Hollow Knight)
# ===========================================================================
def build_c008_mantis_lord_mask(with_rig: bool = True) -> mf.Manifold:
    """Mantis Lords razor-sleek insectoid narrow V-tapered warrior mask with tall parallel twin-blade crown (IPD=64 mm, <= 222 mm)."""
    # Radically distinct silhouette: razor-narrow insectoid mantis carapace (narrow cheeks, sharp V-jaw)
    # crowned by towering ultra-sleek parallel TWIN MANTIS SCYTHE BLADES with deep narrow central slit!
    right_pts = _spline_chain([
        # Deep razor-narrow central crown slit rising vertically up the inner edge of the tall Mantis Crown Blade!
        ([(0.0, 26.0), (4.5, 58.0), (8.0, 112.0), (15.0, 166.0)], 24),
        # Razor-sleek outer mantis-blade edge dropping steeply to narrow angular brow -> needle-narrow insectoid V-jaw!
        ([(15.0, 166.0), (32.0, 126.0), (38.0, 74.0), (62.0, 38.0), (68.0, 6.0), (50.0, -34.0), (20.0, -58.0), (0.0, -68.0)], 38),
    ])
    outer = _mirror_right_contour_to_ccw(right_pts)

    # Predatory high-angled insectoid triangular/almond slanted eyes (IPD = 64 mm -> X_arc = ±33.5 on r_horiz = 72)
    eye_r = _almond_poly(33.5, 0.0, rx=13.5, ry=9.6, rot_deg=28.0, pinch=0.45, n_seg=38)

    # Tall twin mantis-blade dorsal keels + sharp insectoid V-brow armor crest + central mandible spine!
    blade_keel_r = _centerline_ribbon(
        [(14.0, 36.0), (22.0, 78.0), (22.0, 122.0), (15.5, 162.0)],
        [7.2, 7.8, 5.8, 1.4],
        prof_acanthus_blade(z_foot_L=4.2, z_foot_R=4.2, z_peak_fn=lambda s: 8.6 - 1.8 * s, ridge_u=0.38),
        n_s=48, n_u=22, z_base=0.4, name="mantis_blade_keel",
    )
    brow_v_r = _centerline_ribbon(
        [(0.0, 14.0), (24.0, 24.0), (50.0, 30.0), (60.0, 12.0)],
        [5.4, 6.0, 5.2, 3.6],
        prof_baroque_keel(z_foot=4.4, z_peak_fn=8.0, sharpness=0.76),
        n_s=36, n_u=18, z_base=0.4, name="mantis_brow_v",
    )
    jaw_ridge_r = _centerline_ribbon(
        [(56.0, 0.0), (42.0, -32.0), (18.0, -52.0), (2.0, -64.0)],
        [5.0, 5.4, 4.2, 1.8],
        prof_baroque_keel(z_foot=4.3, z_peak_fn=7.4, sharpness=0.70),
        n_s=36, n_u=18, z_base=0.4, name="mantis_jaw",
    )
    mandible_mid = _centerline_ribbon(
        [(0.0, 24.0), (0.0, -6.0), (0.0, -40.0), (0.0, -64.0)],
        [4.8, 6.4, 4.6, 1.8],
        prof_baroque_keel(z_foot=4.4, z_peak_fn=8.4, sharpness=0.80),
        n_s=38, n_u=18, z_base=0.4, name="mantis_mid",
    )
    reliefs = [mirror_x_union(blade_keel_r + brow_v_r + jaw_ridge_r), mandible_mid]
    return _build_hk_mask_shell(
        outer, [eye_r], reliefs, bridge_xy=(44.0, 27.0),
        thick=5.2, r_horiz=72.0, r_vert=235.0, with_rig=with_rig,
    )


def build_c008_mantis_claw_medallion() -> mf.Manifold:
    """H02: Mantis Claw & Mark-of-Pride triple-scythe chest medallion (~86 x 78 mm)."""
    parts: list[mf.Manifold] = []
    # Sweeping outer pair of curved Mantis scythe-blades cradling an armored center honor spear!
    scythe_out_r = _centerline_ribbon(
        [(6.0, -32.0), (26.0, -24.0), (42.0, -2.0), (38.0, 24.0), (20.0, 36.0)],
        [6.4, 7.6, 8.2, 6.0, 1.8],
        prof_acanthus_blade(z_foot_L=2.2, z_foot_R=2.2, z_peak_fn=lambda s: 9.2 - 2.6 * s, ridge_u=0.42),
        n_s=56, n_u=24, z_base=0.0, name="mc_out",
    )
    scythe_in_r = _centerline_ribbon(
        [(4.0, -20.0), (18.0, -8.0), (22.0, 12.0), (12.0, 24.0)],
        [5.0, 5.4, 4.4, 1.6],
        prof_baroque_keel(z_foot=2.2, z_peak_fn=8.6, sharpness=0.72),
        n_s=44, n_u=20, z_base=0.0, name="mc_in",
    )
    center_spear = _centerline_ribbon(
        [(0.0, -34.0), (0.0, -4.0), (0.0, 22.0), (0.0, 38.0)],
        [5.8, 10.2, 7.4, 1.8],
        prof_baroque_keel(z_foot=2.4, z_peak_fn=lambda s: 10.2 - 2.4 * s, sharpness=0.76),
        n_s=48, n_u=22, z_base=0.0, name="mc_spear",
    )
    collar = _centerline_ribbon(
        [(-34.0, -10.0), (0.0, -18.0), (34.0, -10.0)], [4.8, 6.2, 4.8],
        prof_concave_fluted_band(z_foot=2.2, z_rim_in=8.2, z_rim_out=8.4, z_floor=5.8),
        n_s=44, n_u=20, z_base=0.0, name="mc_col",
    )
    bez = make_beveled_diamond_bezel_mm(0.0, -4.0, 9.6, 13.6, 6.8, 9.6, 3.8, 5.4, z_base=0.0, z_skirt=4.0, z_ridge=10.6, z_groove=7.4)
    gem = make_faceted_diamond_gem_mm(0.0, -4.0, 3.8, 5.4, z_base=4.0, z_girdle=8.4, z_apex=12.0)
    parts.extend([mirror_x_union(scythe_out_r + scythe_in_r), center_spear, collar, bez, gem])
    m = clip_flat_back(union_all(parts), z_min=0.0)
    m = apply_brooch_pin_channel(m, cx=0.0, cy=-4.0, length=32.0, width=5.5, depth=1.8)
    m = apply_magnet_pocket(m, cx=0.0, cy=-4.0, dia=8.2, depth=2.0)
    m = apply_magnet_pocket(m, cx=-26.0, cy=-12.0, dia=6.2, depth=1.9)
    m = apply_magnet_pocket(m, cx=26.0, cy=-12.0, dia=6.2, depth=1.9)
    return _ground_manifold(m, center_xy=True)


def build_c008_chitin_shoulder_clasp() -> mf.Manifold:
    """H03: Curved segmented chitin-plate shoulder armor clasp (2-axis shoulder wrap)."""
    p1 = _mirror_right_contour_to_ccw(_spline_chain([
        ([(0.0, 36.0), (34.0, 30.0), (54.0, 12.0), (42.0, -2.0), (0.0, -8.0)], 26),
    ]))
    p2 = _mirror_right_contour_to_ccw(_spline_chain([
        ([(0.0, 8.0), (40.0, 2.0), (48.0, -14.0), (32.0, -24.0), (0.0, -28.0)], 24),
    ]))
    p3 = _mirror_right_contour_to_ccw(_spline_chain([
        ([(0.0, -10.0), (32.0, -16.0), (36.0, -30.0), (16.0, -36.0), (0.0, -38.0)], 22),
    ]))
    s1 = _build_quarter_round_nonconvex_slab(p1, thick=6.4, bev_top=1.5, bev_bot=0.4, n_top_steps=5)
    s2 = _build_quarter_round_nonconvex_slab(p2, thick=5.4, bev_top=1.3, bev_bot=0.4, n_top_steps=5)
    s3 = _build_quarter_round_nonconvex_slab(p3, thick=4.6, bev_top=1.1, bev_bot=0.4, n_top_steps=4)
    keel = _centerline_ribbon(
        [(0.0, 33.0), (0.0, 0.0), (0.0, -34.0)], [5.6, 7.2, 3.0],
        prof_baroque_keel(z_foot=4.2, z_peak_fn=9.2, sharpness=0.76), n_s=44, n_u=20, z_base=0.4, name="ch_keel",
    )
    wing_rib_r = _centerline_ribbon(
        [(6.0, 18.0), (28.0, 16.0), (48.0, 10.0)], [3.6, 3.4, 2.0],
        prof_baroque_keel(z_foot=4.8, z_peak_fn=8.2, sharpness=0.70), n_s=28, n_u=16, z_base=0.4, name="ch_rib",
    )
    flat = clip_flat_back_mm(union_all([s1, s2, s3, keel, mirror_x_union(wing_rib_r)]))
    br_L = _make_clean_underside_bridge(-28.0, 4.0, tun_w=10.4, tun_h=2.6, length=9.2, axis="y", base_embed=1.3)
    br_R = _make_clean_underside_bridge(28.0, 4.0, tun_w=10.4, tun_h=2.6, length=9.2, axis="y", base_embed=1.3)
    return apply_mw99_dome_wrap(union_all([flat, br_L, br_R]), r_horiz=86.0, r_vert=148.0, bridges=None, max_edge_mm=2.2)


def build_c008_p01_lance_collar_ring() -> mf.Manifold:
    """P01: Mantis Village lance & cape collar ring with twin mantis-barb finials."""
    ring = _beveled_ring_ribbon_circle(0.0, 0.0, r_in=15.0, r_out=22.5, z_foot=2.0, z_peak=7.4, n_seg=56, n_u=20, fluted=True, z_floor=5.4, name="m_lring")
    barb_r = _centerline_ribbon(
        [(18.0, -4.0), (26.0, 4.0), (29.0, 14.0)], [4.2, 3.4, 1.4],
        prof_baroque_keel(z_foot=2.0, z_peak_fn=7.6, sharpness=0.72), n_s=24, n_u=16, z_base=0.0, name="m_barb",
    )
    return _ground_manifold(clip_flat_back(ring + mirror_x_union(barb_r), z_min=0.0), center_xy=True)


def build_c008_p02_sisters_cloak_clip() -> mf.Manifold:
    """P02: Tapered mantis-blade cloak hem clip with hidden click-in pinch-clip slot."""
    outer = _mirror_right_contour_to_ccw(_spline_chain([
        ([(0.0, 24.0), (11.5, 12.0), (14.5, -4.0), (8.0, -18.0), (0.0, -24.0)], 24),
    ]))
    slab = _build_quarter_round_nonconvex_slab(outer, thick=5.8, bev_top=1.3, bev_bot=0.4, n_top_steps=5)
    ridge = _centerline_ribbon(
        [(0.0, 20.0), (0.0, 0.0), (0.0, -20.0)], [3.6, 5.2, 2.0],
        prof_baroque_keel(z_foot=4.6, z_peak_fn=7.8, sharpness=0.76), n_s=28, n_u=16, z_base=0.5, name="sis_ridge",
    )
    m = clip_flat_back(slab + ridge, z_min=0.0)
    m = apply_click_in_clip_slot(m, cx=0.0, cy=2.0, tang_w=5.6, tang_h=2.25, slot_depth_y=12.5, z_floor=1.2, open_dir="+y")
    return _ground_manifold(m, center_xy=True)


def build_c008_p03_mantis_honor_crest() -> mf.Manifold:
    """P03: Mantis Tribe honor shield lapel crest."""
    outer = _mirror_right_contour_to_ccw(_spline_chain([
        ([(0.0, 26.0), (18.0, 18.0), (20.0, -2.0), (12.0, -18.0), (0.0, -26.0)], 26),
    ]))
    slab = _build_quarter_round_nonconvex_slab(outer, thick=6.0, bev_top=1.3, bev_bot=0.4, n_top_steps=5)
    bay_cs = mf.CrossSection([outer]).offset(-4.0, mf.JoinType.Round)
    bay = mf.Manifold.extrude(bay_cs, 2.4).translate([0.0, 0.0, 4.3])
    claw_r = _centerline_ribbon(
        [(2.0, -16.0), (11.0, -4.0), (10.0, 12.0), (3.0, 18.0)], [2.4, 2.8, 2.2, 1.2],
        prof_baroque_keel(z_foot=4.2, z_peak_fn=7.4, sharpness=0.70), n_s=28, n_u=14, z_base=3.0, name="mh_claw",
    )
    m = clip_flat_back((slab - bay) + mirror_x_union(claw_r), z_min=0.0)
    m = _apply_standard_charm_back(m, 40.0, 52.0, z_floor=4.3, brooch_len=24.0)
    return _ground_manifold(m, center_xy=True)


# ===========================================================================
# C009 — HALLOWNEST MASTER CHARM COLLECTION (Top-12 Geometric Pins & Magnets)
# ===========================================================================
def build_c009_h01_wayward_compass() -> mf.Manifold:
    """H01: Wayward Compass — 3D layered antique compass rose & cardinal bezel (60 mm)."""
    parts: list[mf.Manifold] = []
    # Base disc + outer fluted compass ring + inner dial ring
    ang = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
    disc = _build_quarter_round_nonconvex_slab(np.column_stack([27.5 * np.cos(ang), 27.5 * np.sin(ang)]), thick=5.2, bev_top=1.0, bev_bot=0.35, n_top_steps=5)
    outer_ring = _beveled_ring_ribbon_circle(0.0, 0.0, r_in=22.5, r_out=29.5, z_foot=2.0, z_peak=7.8, n_seg=72, n_u=22, fluted=True, z_floor=5.6, name="wc_out")
    inner_ring = _beveled_ring_ribbon_circle(0.0, 0.0, r_in=11.0, r_out=15.0, z_foot=4.2, z_peak=7.2, n_seg=56, n_u=18, z_base=2.0, name="wc_in")
    # 8-point alternating faceted compass rose (long cardinal N/E/S/W + diagonal NE/NW/SE/SW needles!)
    rose = make_radial_star_mm(0.0, 0.0, n_points=8, r_outer_even=26.5, r_outer_odd=17.5, r_valley=6.8, z_base=2.0, z_skirt=5.2, z_valley=7.0, z_apex=10.6, phase_deg=90.0, name="wc_rose")
    # Central domed pivot bezel + 16 degree pearls around compass bezel + 4 cardinal spikes
    pivot = make_domed_bead_mm(0.0, 0.0, 5.4, 5.4, z_base=4.0, z_foot=8.2, z_peak=11.4, n_ang=28, n_rad=9)
    pearls = [
        make_domed_bead_mm(26.0 * math.cos(k * math.pi / 8.0), 26.0 * math.sin(k * math.pi / 8.0), 1.8, 1.8, z_base=4.0, z_foot=6.8, z_peak=8.8, n_ang=16, n_rad=6)
        for k in range(16)
    ]
    n_lug = make_jump_ring_eyelet(0.0, 31.8, outer_r=5.2, hole_r=2.3, z_base=0.0, z_top=5.6, bevel=0.7, n_seg=32)
    parts.extend([disc, outer_ring, inner_ring, rose, pivot, n_lug] + pearls)
    m = clip_flat_back(union_all(parts), z_min=0.0)
    m = _apply_standard_charm_back(m, 59.0, 62.0, z_floor=4.6, brooch_len=30.0)
    return _ground_manifold(m, center_xy=True)


def build_c009_h02_kingsoul_voidheart() -> mf.Manifold:
    """H02: Kingsoul / Void Heart — pierced royal Wyrm-wing filigree badge (64 x 58 mm)."""
    parts: list[mf.Manifold] = []
    # Sweeping symmetrical royal Wyrm-wing outer & inner filigree arches cradling central Void/Soul core!
    wing_up_r = _centerline_ribbon(
        [(0.0, -24.0), (16.0, -18.0), (30.0, -2.0), (31.0, 16.0), (18.0, 26.0), (5.0, 20.0)],
        [5.4, 5.8, 5.4, 4.8, 4.0, 2.4],
        prof_concave_fluted_band(z_foot=2.2, z_rim_in=8.2, z_rim_out=8.4, z_floor=5.8),
        n_s=60, n_u=24, z_base=0.0, name="ks_wing_up",
    )
    wing_mid_r = _centerline_ribbon(
        [(0.0, -14.0), (14.0, -6.0), (20.0, 8.0), (10.0, 16.0)],
        [4.4, 4.2, 3.6, 2.2],
        prof_baroque_keel(z_foot=2.2, z_peak_fn=8.4, sharpness=0.65),
        n_s=44, n_u=20, z_base=0.0, name="ks_wing_mid",
    )
    # Central royal pale-king double-teardrop bezel + faceted Void/Soul core stone + twin crown spires!
    core_disc = make_domed_bead_mm(0.0, 0.0, 13.5, 16.5, z_base=0.0, z_foot=3.5, z_peak=7.6, n_ang=40, n_rad=10)
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 11.2, 15.6, 7.8, 11.2, 4.4, 6.4, z_base=0.0, z_skirt=4.0, z_ridge=9.8, z_groove=6.8)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.4, 6.4, z_base=4.0, z_girdle=8.0, z_apex=11.4)
    spire = _centerline_ribbon(
        [(0.0, 14.0), (0.0, 23.0), (0.0, 30.0)], [4.4, 3.4, 1.4],
        prof_baroque_keel(z_foot=2.2, z_peak_fn=8.8, sharpness=0.72), n_s=24, n_u=16, z_base=0.0, name="ks_spire",
    )
    pearls = mirror_x_union(union_all([
        make_domed_bead_mm(25.0, 8.0, 2.8, 2.8, z_base=1.0, z_foot=6.2, z_peak=9.2, n_ang=20, n_rad=7),
        make_domed_bead_mm(22.0, -10.0, 2.6, 2.6, z_base=1.0, z_foot=6.0, z_peak=8.8, n_ang=20, n_rad=7),
    ]))
    parts.extend([mirror_x_union(wing_up_r + wing_mid_r), core_disc, bez, gem, spire, pearls])
    m = clip_flat_back(union_all(parts), z_min=0.0)
    m = _apply_standard_charm_back(m, 62.0, 56.0, z_floor=4.6, brooch_len=30.0)
    return _ground_manifold(m, center_xy=True)


def build_c009_h03_mark_of_pride() -> mf.Manifold:
    """H03: Mark of Pride — faceted triple-blade Mantis honor charm crest (62 x 64 mm)."""
    parts: list[mf.Manifold] = []
    # Iconic triple-blade Mantis badge silhouette (different scale & distinct curved diamond base from C008 H02!)
    ang = np.linspace(0.0, 2.0 * math.pi, 56, endpoint=False)
    hex_base = _build_quarter_round_nonconvex_slab(
        np.column_stack([22.0 * np.cos(ang), 24.0 * np.sin(ang)]), thick=5.4, bev_top=1.2, bev_bot=0.4, n_top_steps=5,
    )
    blade_r = _centerline_ribbon(
        [(6.0, -24.0), (22.0, -14.0), (31.0, 4.0), (22.0, 24.0), (11.0, 30.0)],
        [5.4, 6.2, 6.0, 4.4, 1.5],
        prof_acanthus_blade(z_foot_L=2.2, z_foot_R=2.2, z_peak_fn=lambda s: 9.0 - 2.2 * s, ridge_u=0.42),
        n_s=52, n_u=22, z_base=0.0, name="mop_blade",
    )
    center_lance = _centerline_ribbon(
        [(0.0, -28.0), (0.0, 0.0), (0.0, 20.0), (0.0, 32.0)],
        [5.2, 8.6, 5.8, 1.5],
        prof_baroque_keel(z_foot=2.4, z_peak_fn=lambda s: 9.8 - 2.0 * s, sharpness=0.76),
        n_s=44, n_u=22, z_base=0.0, name="mop_lance",
    )
    ring = _beveled_ring_ribbon_circle(0.0, -4.0, r_in=11.0, r_out=16.5, z_foot=4.0, z_peak=8.2, n_seg=56, n_u=20, z_base=1.0, name="mop_ring")
    gem = make_faceted_diamond_gem_mm(0.0, -4.0, 6.2, 9.2, z_base=3.0, z_girdle=7.6, z_apex=11.2)
    studs = mirror_x_union(make_domed_bead_mm(20.0, -10.0, 3.0, 3.0, z_base=1.0, z_foot=5.8, z_peak=9.0, n_ang=22, n_rad=7))
    parts.extend([hex_base, mirror_x_union(blade_r), center_lance, ring, gem, studs])
    m = clip_flat_back(union_all(parts), z_min=0.0)
    m = _apply_standard_charm_back(m, 62.0, 62.0, z_floor=4.6, brooch_len=30.0)
    return _ground_manifold(m, center_xy=True)


def build_c009_h04_unbreakable_strength() -> mf.Manifold:
    """H04: Unbreakable Strength — faceted ruby-bezel armored heart shield charm (56 x 64 mm)."""
    outer = _mirror_right_contour_to_ccw(_spline_chain([
        ([(0.0, 26.0), (14.0, 32.0), (27.5, 22.0), (28.0, 2.0), (20.0, -18.0), (0.0, -32.0)], 34),
    ]))
    slab = _build_quarter_round_nonconvex_slab(outer, thick=6.4, bev_top=1.5, bev_bot=0.4, n_top_steps=6)
    # Armored gilded carapace claw-plates gripping the faceted ruby heart stone!
    plate_up_r = _centerline_ribbon(
        [(2.0, 24.0), (16.0, 28.0), (24.0, 14.0), (22.0, -4.0)],
        [4.8, 5.2, 5.0, 4.2],
        prof_concave_fluted_band(z_foot=4.6, z_rim_in=9.0, z_rim_out=9.4, z_floor=6.6),
        n_s=44, n_u=22, z_base=2.0, name="us_plate",
    )
    plate_lo_r = _centerline_ribbon(
        [(20.0, -6.0), (14.0, -20.0), (2.0, -28.0)],
        [4.6, 4.2, 3.2],
        prof_baroque_keel(z_foot=4.6, z_peak_fn=8.8, sharpness=0.68),
        n_s=32, n_u=18, z_base=2.0, name="us_plate2",
    )
    # Prominent central multi-tier faceted heart-cut ruby stone + bezel!
    bez = make_beveled_diamond_bezel_mm(0.0, 2.0, 15.0, 19.5, 11.0, 14.5, 6.8, 9.2, z_base=2.0, z_skirt=5.0, z_ridge=10.6, z_groove=7.4)
    ruby = make_faceted_diamond_gem_mm(0.0, 2.0, 6.8, 9.2, z_base=4.0, z_girdle=8.6, z_apex=12.6)
    rivets = mirror_x_union(union_all([
        make_domed_bead_mm(22.0, 18.0, 2.6, 2.6, z_base=4.0, z_foot=7.8, z_peak=10.2, n_ang=20, n_rad=7),
        make_domed_bead_mm(17.0, -14.0, 2.4, 2.4, z_base=4.0, z_foot=7.4, z_peak=9.8, n_ang=20, n_rad=7),
    ]))
    m = clip_flat_back(slab + mirror_x_union(plate_up_r + plate_lo_r) + bez + ruby + rivets, z_min=0.0)
    m = _apply_standard_charm_back(m, 56.0, 64.0, z_floor=4.8, brooch_len=28.0)
    return _ground_manifold(m, center_xy=True)


def build_c009_p01_quick_slash() -> mf.Manifold:
    """P01: Quick Slash — crossed triple crescent nail-slash medallion (50 mm)."""
    ang = np.linspace(0.0, 2.0 * math.pi, 56, endpoint=False)
    base = _build_quarter_round_nonconvex_slab(np.column_stack([24.5 * np.cos(ang), 24.5 * np.sin(ang)]), thick=5.4, bev_top=1.2, bev_bot=0.4, n_top_steps=5)
    rim = _beveled_ring_ribbon_circle(0.0, 0.0, r_in=19.8, r_out=25.2, z_foot=2.0, z_peak=7.2, n_seg=56, n_u=18, name="qs_rim")
    slashes = [
        _centerline_ribbon([(-16.0, y0 - 8.0), (0.0, y0 + 2.0), (16.0, y0 + 9.0)], [2.0, 4.2, 1.4], prof_acanthus_blade(z_foot_L=4.4, z_foot_R=4.4, z_peak_fn=8.2, ridge_u=0.42), n_s=32, n_u=16, z_base=2.5, name="qs_sl")
        for y0 in (-7.0, 0.0, 7.0)
    ]
    m = clip_flat_back(union_all([base, rim] + slashes), z_min=0.0)
    return _ground_manifold(_apply_standard_charm_back(m, 50.0, 50.0, z_floor=4.4), center_xy=True)


def build_c009_p02_shaman_stone() -> mf.Manifold:
    """P02: Shaman Stone — faceted spiral-bezel arcane Snail-Shaman stone (50 mm)."""
    ang = np.linspace(0.0, 2.0 * math.pi, 56, endpoint=False)
    base = _build_quarter_round_nonconvex_slab(np.column_stack([24.0 * np.cos(ang), 24.0 * np.sin(ang)]), thick=5.6, bev_top=1.3, bev_bot=0.4, n_top_steps=5)
    # Sculpted Nautilus spiral shell ribbon winding around the arcane crystal core!
    ts = np.linspace(0.0, 2.2 * math.pi, 22)
    r_sp = 8.0 + 13.5 * (ts / (2.2 * math.pi))
    spiral = _centerline_ribbon(
        [(float(r * math.cos(t)), float(r * math.sin(t))) for r, t in zip(r_sp, ts)],
        [2.4 + 1.8 * (k / 21.0) for k in range(22)],
        prof_baroque_keel(z_foot=4.5, z_peak_fn=8.2, sharpness=0.58), n_s=56, n_u=18, z_base=2.5, name="shaman_sp",
    )
    stone = make_faceted_diamond_gem_mm(0.0, 0.0, 7.2, 9.6, z_base=3.0, z_girdle=7.6, z_apex=10.6)
    m = clip_flat_back(base + spiral + stone, z_min=0.0)
    return _ground_manifold(_apply_standard_charm_back(m, 48.0, 48.0, z_floor=4.4), center_xy=True)


def build_c009_p03_grimmchild() -> mf.Manifold:
    """P03: Grimmchild — horned nightmare-flame charm pin (48 x 54 mm)."""
    outer = _mirror_right_contour_to_ccw(_spline_chain([
        ([(0.0, 14.0), (10.0, 18.0), (17.0, 27.0), (23.0, 12.0), (22.0, -8.0), (14.0, -22.0), (0.0, -27.0)], 30),
    ]))
    slab = _build_quarter_round_nonconvex_slab(outer, thick=5.8, bev_top=1.3, bev_bot=0.4, n_top_steps=5)
    horn_r = _centerline_ribbon([(6.0, 6.0), (14.0, 14.0), (17.0, 24.0)], [3.6, 3.2, 1.4], prof_baroque_keel(z_foot=4.6, z_peak_fn=8.2, sharpness=0.72), n_s=24, n_u=14, z_base=2.5, name="gch_h")
    eye_r = make_faceted_diamond_gem_mm(7.2, 1.0, 4.4, 2.8, z_base=3.0, z_girdle=6.4, z_apex=8.2, rot_deg=18.0)
    flame = _centerline_ribbon([(0.0, -22.0), (0.0, -10.0), (0.0, -2.0)], [3.2, 5.0, 2.4], prof_baroque_keel(z_foot=4.6, z_peak_fn=8.2, sharpness=0.70), n_s=20, n_u=14, z_base=2.5, name="gch_f")
    m = clip_flat_back(slab + mirror_x_union(horn_r + eye_r) + flame, z_min=0.0)
    return _ground_manifold(_apply_standard_charm_back(m, 46.0, 54.0, z_floor=4.4), center_xy=True)


def build_c009_p04_dreamshield() -> mf.Manifold:
    """P04: Dreamshield — layered concentric moth-wing Dreamshield medallion (52 mm)."""
    ang = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
    r = 24.0 + 2.0 * np.cos(8.0 * ang)
    base = _build_quarter_round_nonconvex_slab(np.column_stack([r * np.cos(ang), r * np.sin(ang)]), thick=5.4, bev_top=1.2, bev_bot=0.4, n_top_steps=5)
    ring = _beveled_ring_ribbon_circle(0.0, 0.0, r_in=15.0, r_out=21.5, z_foot=4.4, z_peak=7.6, n_seg=56, n_u=18, fluted=True, z_floor=5.8, z_base=2.5, name="ds_ring")
    star = make_radial_star_mm(0.0, 0.0, n_points=8, r_outer_even=15.5, r_outer_odd=11.0, r_valley=5.8, z_base=2.5, z_skirt=5.2, z_valley=6.8, z_apex=9.6, name="ds_star")
    m = clip_flat_back(base + ring + star, z_min=0.0)
    return _ground_manifold(_apply_standard_charm_back(m, 52.0, 52.0, z_floor=4.4), center_xy=True)


def build_c009_p05_dashmaster() -> mf.Manifold:
    """P05: Dashmaster — hooded skull-arrow geometric badge (48 x 56 mm)."""
    outer = _mirror_right_contour_to_ccw(_spline_chain([
        ([(0.0, 28.0), (19.0, 22.0), (24.0, 4.0), (18.0, -14.0), (0.0, -28.0)], 28),
    ]))
    slab = _build_quarter_round_nonconvex_slab(outer, thick=5.8, bev_top=1.3, bev_bot=0.4, n_top_steps=5)
    hood_r = _centerline_ribbon([(0.0, 22.0), (14.0, 14.0), (17.0, -2.0), (10.0, -16.0)], [3.6, 4.0, 3.8, 2.8], prof_baroque_keel(z_foot=4.6, z_peak_fn=8.2, sharpness=0.65), n_s=32, n_u=16, z_base=2.5, name="dm_hood")
    # Downward triple dash-chevron speed arrows!
    arrows = [
        _centerline_ribbon([(-10.0, ay + 6.0), (0.0, ay), (10.0, ay + 6.0)], [2.2, 2.8, 2.2], prof_baroque_keel(z_foot=4.6, z_peak_fn=8.0, sharpness=0.72), n_s=22, n_u=14, z_base=2.5, name="dm_arr")
        for ay in (-18.0, -9.0)
    ]
    skull = make_domed_bead_mm(0.0, 8.0, 9.5, 9.5, z_base=3.0, z_foot=5.4, z_peak=8.6, n_ang=28, n_rad=8)
    m = clip_flat_back(union_all([slab, mirror_x_union(hood_r), skull] + arrows), z_min=0.0)
    return _ground_manifold(_apply_standard_charm_back(m, 48.0, 56.0, z_floor=4.4), center_xy=True)


def build_c009_p06_soul_catcher() -> mf.Manifold:
    """P06: Soul Catcher — swirling concentric soul-vessel medallion (50 mm)."""
    ang = np.linspace(0.0, 2.0 * math.pi, 56, endpoint=False)
    base = _build_quarter_round_nonconvex_slab(np.column_stack([24.5 * np.cos(ang), 24.5 * np.sin(ang)]), thick=5.6, bev_top=1.3, bev_bot=0.4, n_top_steps=5)
    rim = _beveled_ring_ribbon_circle(0.0, 0.0, r_in=18.5, r_out=24.8, z_foot=2.2, z_peak=7.6, n_seg=56, n_u=18, name="sc_rim")
    # Twin S-swirl soul vortex arms spinning into central Soul drop!
    swirl_arms = []
    for phase in (0.0, math.pi):
        ts = np.linspace(0.0, 1.15 * math.pi, 16)
        pts = [(float((6.0 + 11.5 * (k / 15.0)) * math.cos(t + phase)), float((6.0 + 11.5 * (k / 15.0)) * math.sin(t + phase))) for k, t in enumerate(ts)]
        swirl_arms.append(_centerline_ribbon(pts, [2.2 + 1.4 * (k / 15.0) for k in range(16)], prof_baroque_keel(z_foot=4.5, z_peak_fn=8.0, sharpness=0.58), n_s=36, n_u=16, z_base=2.5, name="sc_sw"))
    drop = make_domed_bead_mm(0.0, 0.0, 6.8, 6.8, z_base=3.0, z_foot=5.4, z_peak=9.2, n_ang=28, n_rad=9)
    m = clip_flat_back(union_all([base, rim, drop] + swirl_arms), z_min=0.0)
    return _ground_manifold(_apply_standard_charm_back(m, 50.0, 50.0, z_floor=4.4), center_xy=True)


def build_c009_p07_unbreakable_heart() -> mf.Manifold:
    """P07: Unbreakable Heart — sculpted armored clasp jaws framing a faceted crimson heart stone (48 x 52 mm)."""
    outer = _mirror_right_contour_to_ccw(_spline_chain([
        ([(0.0, 20.0), (14.0, 26.0), (24.0, 16.0), (23.0, -4.0), (14.0, -18.0), (0.0, -26.0)], 30),
    ]))
    slab = _build_quarter_round_nonconvex_slab(outer, thick=5.8, bev_top=1.3, bev_bot=0.4, n_top_steps=5)
    jaw_r = _centerline_ribbon([(10.0, 20.0), (20.0, 10.0), (19.0, -8.0), (8.0, -20.0)], [3.6, 4.4, 4.0, 2.8], prof_baroque_keel(z_foot=4.6, z_peak_fn=8.4, sharpness=0.65), n_s=32, n_u=16, z_base=2.5, name="uh_jaw")
    heart = make_faceted_diamond_gem_mm(0.0, 2.0, 8.6, 12.2, z_base=3.0, z_girdle=7.4, z_apex=10.6)
    m = clip_flat_back(slab + mirror_x_union(jaw_r) + heart, z_min=0.0)
    return _ground_manifold(_apply_standard_charm_back(m, 48.0, 52.0, z_floor=4.4), center_xy=True)


def build_c009_p08_spell_twister() -> mf.Manifold:
    """P08: Spell Twister — braided arcane twin-helix soul-focus crest (48 x 54 mm)."""
    outer = _mirror_right_contour_to_ccw(_spline_chain([
        ([(0.0, 27.0), (16.0, 22.0), (23.5, 4.0), (18.0, -18.0), (0.0, -27.0)], 28),
    ]))
    slab = _build_quarter_round_nonconvex_slab(outer, thick=5.8, bev_top=1.3, bev_bot=0.4, n_top_steps=5)
    helix_r = _centerline_ribbon([(0.0, -20.0), (14.0, -8.0), (12.0, 10.0), (0.0, 22.0)], [3.2, 3.8, 3.6, 2.4], prof_concave_fluted_band(z_foot=4.5, z_rim_in=8.0, z_rim_out=8.2, z_floor=6.0), n_s=36, n_u=18, z_base=2.5, name="st_hel")
    core = make_orthogonal_4pt_star_mm(0.0, 0.0, 9.5, 13.5, 13.5, 3.4, 3.4, z_base=3.0, z_skirt=5.6, z_valley=7.4, z_apex=10.2)
    m = clip_flat_back(slab + mirror_x_union(helix_r) + core, z_min=0.0)
    return _ground_manifold(_apply_standard_charm_back(m, 48.0, 54.0, z_floor=4.4), center_xy=True)


# ===========================================================================
# 2. Complete Character Pack Specifications (`C001`–`C009`)
# ===========================================================================
def build_all_character_specs() -> list[dict[str, Any]]:
    return [
        # --- C001: Hornet ---
        {
            "code": "C001",
            "slug": "Hornet",
            "name": "Hornet (Hollow Knight: Silksong)",
            "palette": ["#ECEEF2", "#9E2232"],
            "plate_groups": [
                ("main", "Ivory Mask & Needle Hilt Hardware", "#ECEEF2", 1),
                ("accent", "Crimson Cloak Clasp & Trim Hardware", "#9E2232", 2),
            ],
            "companion_prop": "Needle Blade (1.5m excluded per zero-giant-weapons rule; hilt pommel-eye & crossguard ring included!)",
            "notes": (
                "Features adult mannequin-fitted Hornet Twin-Spire Ergonomic Mask (`IPD=64 mm`, twin canted almond eyes, "
                "exact `+2` genus Rigged/Clean pair, <= 224 mm single-plate print!), Needle Eye-Pommel & Crossguard Ring hilt hardware, "
                "2-axis curved Weaver-Spool cloak fibula, and Pharloom belt/cloak trim hardware."
            ),
            "parts": [
                {"id": "H01a", "slug": "Hornet_TwinSpire_Mask_Rigged", "qty": 1, "hero": True, "curved": True, "symmetric": True,
                 "needs_supports": True, "expected_n_bridges": 2, "plate_group": "main",
                 "zone": "Face / Head (Adult Mannequin IPD=64mm)", "mount": "2x hidden underside temple elastic bridges (exact +2 genus)",
                 "builder": lambda: build_c001_hornet_mask(with_rig=True)},
                {"id": "H01b", "slug": "Hornet_TwinSpire_Mask_Clean", "qty": 1, "hero": True, "curved": True, "symmetric": True,
                 "optional_clean": True, "needs_supports": True, "plate_group": "main",
                 "zone": "Face / Head (Optional Clean Display Shell)", "mount": "Clean inner shell (no bridges)",
                 "builder": lambda: build_c001_hornet_mask(with_rig=False)},
                {"id": "H02", "slug": "Needle_PommelEye_Crossguard_Hilt", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "plate_group": "main", "zone": "Hip / Prop Hilt Hardware (Zero 1.5m Blade)", "mount": "Flush 32mm brooch bay + 2x Ø8x2mm magnet pockets",
                 "builder": build_c001_hornet_needle_hilt},
                {"id": "H03", "slug": "Weaver_Spool_Cloak_Fibula_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": True,
                 "needs_supports": True, "plate_group": "accent", "zone": "Upper Chest / Cloak Collar", "mount": "2x hidden underside elastic/stitch bridges",
                 "builder": build_c001_hornet_weaver_clasp},
                {"id": "P01", "slug": "Pharloom_SilkSpool_Belt_Charm", "qty": 2, "curved": False, "symmetric": True,
                 "plate_group": "main", "zone": "Waist / Belt Pendant", "mount": "Top jump-ring bail + Ø8x2mm magnet pocket & stitch tunnel",
                 "builder": build_c001_p01_silk_spool_charm},
                {"id": "P02", "slug": "Crimson_Cloak_Hem_Clip_Plate", "qty": 4, "curved": False, "symmetric": True,
                 "plate_group": "accent", "zone": "Red Cloak Hem Drape", "mount": "Hidden rear click-in collar pinch-clip slot",
                 "builder": build_c001_p02_cloak_hem_clip},
                {"id": "P03", "slug": "Pharloom_Citadel_Crest_Pin", "qty": 1, "curved": False, "symmetric": True,
                 "plate_group": "accent", "zone": "Cloak Lapel / Chest", "mount": "Flush 24mm brooch-pin bay + Ø8x2mm magnet pocket",
                 "builder": build_c001_p03_pharloom_crest_pin},
                {"id": "P04", "slug": "ClickIn_Cloak_Pinch_Clip", "qty": 4, "curved": False, "shared_utility": True,
                 "infill_override": "100%", "plate_group": "accent", "zone": "Cloak Clip Hardware (Pairs with P02)", "mount": "Support-free spring U-clip",
                 "builder": build_click_in_collar_pinch_clip},
            ],
        },
        # --- C002: The Knight ---
        {
            "code": "C002",
            "slug": "The_Knight",
            "name": "The Knight (Hollow Knight)",
            "palette": ["#EEF0F4", "#262D3B"],
            "plate_groups": [
                ("main", "Pale Vessel Mask & Pure Nail Hilt", "#EEF0F4", 1),
                ("accent", "Abyss Slate Cloak & Brand Hardware", "#262D3B", 2),
            ],
            "companion_prop": "Pure Nail Blade (excluded per zero-giant-weapons rule; ornate scroll-engraved pommel & guard collar included!)",
            "notes": (
                "Iconic Classic Vessel Dual-Horn Ergonomic Mask (`IPD=64 mm`, vertical oval Void eyes, notched dual horns, "
                "exact `+2` genus Rigged/Clean pair), Pure Nail scroll-engraved hilt collar, Hallownest Seal bronze cloak fibula, "
                "and King's Brand lapel hardware."
            ),
            "parts": [
                {"id": "H01a", "slug": "Vessel_DualHorn_Mask_Rigged", "qty": 1, "hero": True, "curved": True, "symmetric": True,
                 "needs_supports": True, "expected_n_bridges": 2, "plate_group": "main",
                 "zone": "Face / Head (Adult Mannequin IPD=64mm)", "mount": "2x hidden underside temple elastic bridges (exact +2 genus)",
                 "builder": lambda: build_c002_knight_mask(with_rig=True)},
                {"id": "H01b", "slug": "Vessel_DualHorn_Mask_Clean", "qty": 1, "hero": True, "curved": True, "symmetric": True,
                 "optional_clean": True, "needs_supports": True, "plate_group": "main",
                 "zone": "Face / Head (Optional Clean Display Shell)", "mount": "Clean inner shell (no bridges)",
                 "builder": lambda: build_c002_knight_mask(with_rig=False)},
                {"id": "H02", "slug": "Pure_Nail_Scroll_Pommel_Guard", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "plate_group": "main", "zone": "Back / Prop Hilt Hardware (Zero 1.5m Blade)", "mount": "Flush 32mm brooch bay + 2x Ø8x2mm magnet pockets",
                 "builder": build_c002_pure_nail_hilt},
                {"id": "H03", "slug": "Hallownest_Seal_Bronze_Fibula", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "plate_group": "accent", "zone": "Cloak Collar / Chest Fibula", "mount": "Flush 32mm brooch-pin bay + 3x magnet pockets (Ø8 + 2xØ6)",
                 "builder": build_c002_hallownest_seal_fibula},
                {"id": "P01", "slug": "Kings_Brand_Lapel_Badge", "qty": 1, "curved": False, "symmetric": True,
                 "plate_group": "accent", "zone": "Cloak Lapel / Collar", "mount": "Flush 25mm brooch-pin bay + Ø8x2mm magnet pocket",
                 "builder": build_c002_p01_kings_brand_badge},
                {"id": "P02", "slug": "Vessel_Cloak_Drape_Clasp", "qty": 4, "curved": False, "symmetric": True,
                 "plate_group": "accent", "zone": "Mothwing Cloak Drape", "mount": "Flush Z=0 recessed sew-in stitch-bar tunnel",
                 "builder": build_c002_p02_cloak_drape_clasp},
                {"id": "P03", "slug": "Void_Heart_Collar_Stud", "qty": 2, "curved": False, "symmetric": True,
                 "plate_group": "accent", "zone": "Collar / Shoulder Stud", "mount": "Flush Ø6x2mm neodymium magnet pocket",
                 "builder": build_c002_p03_void_heart_stud},
            ],
        },
        # --- C003: Lace ---
        {
            "code": "C003",
            "slug": "Lace",
            "name": "Lace (Hollow Knight: Silksong)",
            "palette": ["#F2EFEA", "#D4AF4A"],
            "plate_groups": [
                ("main", "Porcelain Pearl Mask & Silk Bow Brooch", "#F2EFEA", 1),
                ("accent", "Gilded Rapier Hilt & Cuff Hardware", "#D4AF4A", 2),
            ],
            "companion_prop": "Gilded Fencing Pin-Rapier (blade excluded; swept-hilt filigree basket guard & pommel included!)",
            "notes": (
                "Features Lace's unmistakable wide-cheeked inward-curling crescent-horn porcelain mask (`IPD=64 mm`, "
                "exact `+2` genus Rigged/Clean pair), gilded needle-rapier filigree basket hilt, pleated silk bow brooch, "
                "and Pharloom lace-trim & curved cuff hardware."
            ),
            "parts": [
                {"id": "H01a", "slug": "Lace_CrescentHorn_Mask_Rigged", "qty": 1, "hero": True, "curved": True, "symmetric": True,
                 "needs_supports": True, "expected_n_bridges": 2, "plate_group": "main",
                 "zone": "Face / Head (Adult Mannequin IPD=64mm)", "mount": "2x hidden underside temple elastic bridges (exact +2 genus)",
                 "builder": lambda: build_c003_lace_mask(with_rig=True)},
                {"id": "H01b", "slug": "Lace_CrescentHorn_Mask_Clean", "qty": 1, "hero": True, "curved": True, "symmetric": True,
                 "optional_clean": True, "needs_supports": True, "plate_group": "main",
                 "zone": "Face / Head (Optional Clean Display Shell)", "mount": "Clean inner shell (no bridges)",
                 "builder": lambda: build_c003_lace_mask(with_rig=False)},
                {"id": "H02", "slug": "Gilded_Rapier_Filigree_Hilt", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "plate_group": "accent", "zone": "Hip / Prop Hilt Hardware (Zero Blade)", "mount": "Flush 32mm brooch bay + 2x magnet pockets (Ø8 + Ø6)",
                 "builder": build_c003_lace_rapier_hilt},
                {"id": "H03", "slug": "White_Silk_Bow_Chest_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "plate_group": "main", "zone": "Chest / Bodice Centerpiece", "mount": "Flush 32mm brooch-pin bay + 2x Ø8x2mm magnet pockets",
                 "builder": build_c003_lace_silk_bow_brooch},
                {"id": "P01", "slug": "Pharloom_LaceTrim_Scallop_Clasp", "qty": 4, "curved": False, "symmetric": True,
                 "plate_group": "main", "zone": "Skirt / Bodice Lace Trim", "mount": "Flush Z=0 recessed sew-in stitch-bar tunnel",
                 "builder": build_c003_p01_lace_scallop_clasp},
                {"id": "P02", "slug": "Gilded_Fencing_Cuff_Ring_Curved", "qty": 2, "curved": True, "symmetric": True,
                 "needs_supports": True, "plate_group": "accent", "zone": "Wrists / Sleeve Cuffs", "mount": "2x hidden underside elastic bridges",
                 "builder": build_c003_p02_fencing_cuff_ring},
                {"id": "P03", "slug": "Citadel_SilkBlossom_Lapel_Pin", "qty": 1, "curved": False, "symmetric": True,
                 "plate_group": "accent", "zone": "Collar / Hair Accent", "mount": "Flush 24mm brooch-pin bay + Ø8x2mm magnet pocket",
                 "builder": build_c003_p03_silk_blossom_pin},
            ],
        },
        # --- C004: Troupe Master Grimm ---
        {
            "code": "C004",
            "slug": "Troupe_Master_Grimm",
            "name": "Troupe Master Grimm (Hollow Knight)",
            "palette": ["#ECEEF2", "#B81D30"],
            "plate_groups": [
                ("main", "Grimm Forked-Horn Mask & Lantern Medallion", "#ECEEF2", 1),
                ("accent", "Scarlet Bat-Wing Collar & Troupe Hardware", "#B81D30", 2),
            ],
            "notes": (
                "Dramatic gothic Troupe Master Grimm Mask featuring tall swept forked horns + raised scarlet eye tear-streaks "
                "(`IPD=64 mm`, exact `+2` genus Rigged/Clean pair), scalloped bat-wing cloak collar clasp, Grimmchild Nightmare-Lantern "
                "belt medallion, and crimson Troupe buttons & flame pins."
            ),
            "parts": [
                {"id": "H01a", "slug": "Grimm_ForkedHorn_Mask_Rigged", "qty": 1, "hero": True, "curved": True, "symmetric": True,
                 "needs_supports": True, "expected_n_bridges": 2, "plate_group": "main",
                 "zone": "Face / Head (Adult Mannequin IPD=64mm)", "mount": "2x hidden underside temple elastic bridges (exact +2 genus)",
                 "builder": lambda: build_c004_grimm_mask(with_rig=True)},
                {"id": "H01b", "slug": "Grimm_ForkedHorn_Mask_Clean", "qty": 1, "hero": True, "curved": True, "symmetric": True,
                 "optional_clean": True, "needs_supports": True, "plate_group": "main",
                 "zone": "Face / Head (Optional Clean Display Shell)", "mount": "Clean inner shell (no bridges)",
                 "builder": lambda: build_c004_grimm_mask(with_rig=False)},
                {"id": "H02", "slug": "Scalloped_BatWing_Collar_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "plate_group": "accent", "zone": "Cloak Collar / Gorget", "mount": "Flush 32mm brooch-pin bay + 2x Ø8x2mm magnet pockets",
                 "builder": build_c004_grimm_bat_collar_clasp},
                {"id": "H03", "slug": "Grimmchild_NightmareLantern_Medallion", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "plate_group": "main", "zone": "Belt / Chest Medallion", "mount": "Top chain bail + 30mm brooch bay & Ø8x2mm magnet pocket",
                 "builder": build_c004_grimmchild_lantern_medallion},
                {"id": "P01", "slug": "Crimson_Troupe_Cloak_Button", "qty": 4, "curved": False, "symmetric": True,
                 "plate_group": "accent", "zone": "Gothic Coat Front", "mount": "Flush Z=0 recessed sew-in stitch-bar tunnel",
                 "builder": build_c004_p01_crimson_troupe_button},
                {"id": "P02", "slug": "Scarlet_Flame_Lapel_Pin", "qty": 2, "curved": False, "symmetric": True,
                 "plate_group": "accent", "zone": "Collar / Coat Lapels", "mount": "Flush 20mm brooch-pin bay + Ø8x2mm magnet pocket",
                 "builder": build_c004_p02_scarlet_flame_pin},
                {"id": "P03", "slug": "Troupe_BatScallop_Cuff_Clasp", "qty": 2, "curved": False, "symmetric": True,
                 "plate_group": "accent", "zone": "Sleeve Cuffs", "mount": "Flush Z=0 recessed sew-in stitch-bar tunnel",
                 "builder": build_c004_p03_bat_cuff_clasp},
            ],
        },
        # --- C005: Pure Vessel / The Hollow Knight ---
        {
            "code": "C005",
            "slug": "Pure_Vessel",
            "name": "Pure Vessel / The Hollow Knight (Hollow Knight)",
            "palette": ["#F0EFEA", "#B8C2D2"],
            "plate_groups": [
                ("main", "Royal Ivory Multi-Tine Mask & Wyrm Clasp", "#F0EFEA", 1),
                ("accent", "Pale Silver Pauldrons, Chains & Cuffs", "#B8C2D2", 2),
            ],
            "notes": (
                "Regal Pure Vessel Jagged Multi-Tine Antler Mask (`IPD=64 mm`, 3-tine forked royal antlers, exact `+2` genus "
                "Rigged/Clean pair), 2-axis curved 3-lame Pale-Metal Armored Shoulder Pauldrons, Pale King 7-spike Wyrm-Seal "
                "chest clasp, Black Egg seal chain links, and curved wrist guard plates."
            ),
            "parts": [
                {"id": "H01a", "slug": "PureVessel_MultiTine_Mask_Rigged", "qty": 1, "hero": True, "curved": True, "symmetric": True,
                 "needs_supports": True, "expected_n_bridges": 2, "plate_group": "main",
                 "zone": "Face / Head (Adult Mannequin IPD=64mm)", "mount": "2x hidden underside temple elastic bridges (exact +2 genus)",
                 "builder": lambda: build_c005_pure_vessel_mask(with_rig=True)},
                {"id": "H01b", "slug": "PureVessel_MultiTine_Mask_Clean", "qty": 1, "hero": True, "curved": True, "symmetric": True,
                 "optional_clean": True, "needs_supports": True, "plate_group": "main",
                 "zone": "Face / Head (Optional Clean Display Shell)", "mount": "Clean inner shell (no bridges)",
                 "builder": lambda: build_c005_pure_vessel_mask(with_rig=False)},
                {"id": "H02", "slug": "PaleMetal_Armored_Pauldron_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": True,
                 "needs_supports": True, "plate_group": "accent", "zone": "Left & Right Shoulders (3-Lame Armor)", "mount": "3x hidden underside 25mm strap bridges",
                 "builder": build_c005_pure_vessel_pauldron},
                {"id": "H03", "slug": "PaleKing_WyrmSeal_Chest_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "plate_group": "main", "zone": "Armor Chest / Cloak Center", "mount": "Flush 32mm brooch bay + 3x magnet pockets (Ø8 + 2xØ6)",
                 "builder": build_c005_pale_king_wyrm_clasp},
                {"id": "P01", "slug": "WhitePalace_Armored_Cloak_Clasp", "qty": 2, "curved": False, "symmetric": True,
                 "plate_group": "main", "zone": "Shoulder Cape Fasteners", "mount": "Flush 26mm brooch-pin bay + Ø8x2mm magnet pocket",
                 "builder": build_c005_p01_white_palace_clasp},
                {"id": "P02", "slug": "BlackEgg_Seal_Chain_Link", "qty": 6, "curved": False, "symmetric": True,
                 "check_rear_mount": False, "plate_group": "accent", "zone": "Armored Cloak Seal Chains", "mount": "Interlocking gothic chain link",
                 "builder": build_c005_p02_seal_chain_link},
                {"id": "P03", "slug": "PaleKnight_Wrist_Guard_Curved", "qty": 2, "curved": True, "symmetric": True,
                 "needs_supports": True, "plate_group": "accent", "zone": "Left & Right Forearms", "mount": "2x hidden underside elastic bridges",
                 "builder": build_c005_p03_wrist_guard_plate},
            ],
        },
        # --- C006: Quirrel ---
        {
            "code": "C006",
            "slug": "Quirrel",
            "name": "Quirrel (Hollow Knight)",
            "palette": ["#E5E0D5", "#3A566B"],
            "plate_groups": [
                ("main", "Monomon 6-Eye Mask & Nail Hilt", "#E5E0D5", 1),
                ("accent", "Fog Canyon Archive Tablet & Belt Hardware", "#3A566B", 2),
            ],
            "notes": (
                "Quirrel's iconic curved Monomon the Teacher 6-Eye Forehead Mask (worn tilted atop brow/headband with all "
                "6 sculpted beveled ocular apertures & exact `+2` genus Rigged/Clean pair: genus 8 vs 6!), weathered traveler Nail "
                "pommel & leather-wrap collar, Teacher's Archive tablet cloak brooch, and adventurer belt/satchel hardware."
            ),
            "parts": [
                {"id": "H01a", "slug": "Monomon_6Eye_Forehead_Mask_Rigged", "qty": 1, "hero": True, "curved": True, "symmetric": True,
                 "needs_supports": True, "expected_n_bridges": 2, "plate_group": "main",
                 "zone": "Forehead / Brow-Tilted Mask (6 Pierced Eyes)", "mount": "2x hidden underside headband bridges (exact +2 genus: 8 vs 6)",
                 "builder": lambda: build_c006_quirrel_monomon_mask(with_rig=True)},
                {"id": "H01b", "slug": "Monomon_6Eye_Forehead_Mask_Clean", "qty": 1, "hero": True, "curved": True, "symmetric": True,
                 "optional_clean": True, "needs_supports": True, "plate_group": "main",
                 "zone": "Forehead / Optional Clean Display Shell", "mount": "Clean inner shell (no bridges)",
                 "builder": lambda: build_c006_quirrel_monomon_mask(with_rig=False)},
                {"id": "H02", "slug": "Quirrel_Weathered_Nail_Hilt", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "plate_group": "main", "zone": "Hip / Prop Hilt Hardware (Zero Blade)", "mount": "Flush 30mm brooch bay + 2x Ø8x2mm magnet pockets",
                 "builder": build_c006_quirrel_nail_hilt},
                {"id": "H03", "slug": "Teachers_Archive_Tablet_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "plate_group": "accent", "zone": "Cloak Collar / Shoulder Fibula", "mount": "Flush 32mm brooch-pin bay + Ø8x2mm magnet pocket",
                 "builder": build_c006_teachers_archive_brooch},
                {"id": "P01", "slug": "Traveler_Leather_Belt_Buckle", "qty": 1, "curved": False, "symmetric": False,
                 "check_rear_mount": False, "plate_group": "accent", "zone": "Waist / Traveler Belt (32mm strap)", "mount": "Webbing pass-through buckle frame",
                 "builder": build_c006_p01_traveler_belt_buckle},
                {"id": "P02", "slug": "FogCanyon_Satchel_Clasp", "qty": 2, "curved": False, "symmetric": True,
                 "plate_group": "accent", "zone": "Crossbody Traveler Satchel", "mount": "Flush Z=0 recessed sew-in stitch-bar tunnel",
                 "builder": build_c006_p02_satchel_clasp},
                {"id": "P03", "slug": "Traveler_Belt_Strap_Keeper", "qty": 4, "curved": False, "symmetric": True,
                 "check_rear_mount": False, "plate_group": "accent", "zone": "Waist Belt Keepers", "mount": "Slip-on 30mm belt loop",
                 "builder": build_c006_p03_strap_keeper},
            ],
        },
        # --- C007: Shakra & Sherma ---
        {
            "code": "C007",
            "slug": "Shakra_And_Sherma",
            "name": "Shakra & Sherma (Hollow Knight: Silksong)",
            "palette": ["#D2A348", "#7E4F32"],
            "plate_groups": [
                ("main", "Burnished Brass Chakram, Bell & Diadem", "#D2A348", 1),
                ("accent", "Pilgrim Ochre Clasps, Beads & Belt Rings", "#7E4F32", 2),
            ],
            "notes": (
                "Dual Silksong companion cosplay kit combining Shakra's 2-axis curved brass chakram upper-armbands & nomadic "
                "forehead warrior band crest with Sherma's iconic Pharloom pilgrim chime-bell & striker pendant, brass robe clasps, "
                "chime bead charms, and nomadic chakram belt rings."
            ),
            "parts": [
                {"id": "H01", "slug": "Shakra_Brass_Chakram_Armband_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": True,
                 "needs_supports": True, "plate_group": "main", "zone": "Upper Arms (2-Axis Limb Wrap)", "mount": "2x hidden underside arm-strap elastic bridges",
                 "builder": build_c007_shakra_chakram_armband},
                {"id": "H02", "slug": "Sherma_Pilgrim_ChimeBell_Pendant", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "plate_group": "main", "zone": "Chest / Pilgrim Tunic Pendant", "mount": "Top hanging bail + 32mm brooch bay & 2x Ø8x2mm magnets",
                 "builder": build_c007_sherma_chime_bell},
                {"id": "H03", "slug": "Shakra_Warrior_Forehead_Crest_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": True,
                 "needs_supports": True, "plate_group": "main", "zone": "Forehead / Headband Diadem", "mount": "3x hidden underside wig/elastic bridges",
                 "builder": build_c007_shakra_forehead_crest},
                {"id": "P01", "slug": "Brass_Pilgrim_Robe_Clasp", "qty": 2, "curved": False, "symmetric": True,
                 "plate_group": "accent", "zone": "Pilgrim Robe / Mantle", "mount": "Flush 24mm brooch-pin bay + Ø8x2mm magnet pocket",
                 "builder": build_c007_p01_pilgrim_robe_clasp},
                {"id": "P02", "slug": "Sherma_Chime_Bead_Charm", "qty": 6, "curved": False, "symmetric": True,
                 "plate_group": "accent", "zone": "Belt / Robe Chime Fringe", "mount": "Top jump-ring eyelet + Ø6x2mm magnet pocket",
                 "builder": build_c007_p02_chime_bead_charm},
                {"id": "P03", "slug": "Nomadic_Chakram_Belt_Ring", "qty": 4, "curved": False, "symmetric": True,
                 "check_rear_mount": False, "plate_group": "accent", "zone": "Waist / Belt Hanging Rings", "mount": "Beveled belt ring",
                 "builder": build_c007_p03_chakram_belt_ring},
                {"id": "P04", "slug": "Shakra_Cartographer_Scroll_Buckle", "qty": 1, "curved": False, "symmetric": True,
                 "plate_group": "accent", "zone": "Waist / Cartographer Map Sash", "mount": "Flush 32mm brooch bay + 2x Ø8x2mm magnet pockets",
                 "builder": build_c007_p04_cartographer_scroll_buckle},
            ],
        },
        # --- C008: Mantis Lords / Sisters of Battle ---
        {
            "code": "C008",
            "slug": "Mantis_Lords",
            "name": "Mantis Lords / Sisters of Battle (Hollow Knight)",
            "palette": ["#E6E6DF", "#3B5350"],
            "plate_groups": [
                ("main", "Chitin Ivory Twin-Blade Mask & Chitin Armor", "#E6E6DF", 1),
                ("accent", "Mantis Slate Medallion, Collar Rings & Clips", "#3B5350", 2),
            ],
            "notes": (
                "Sleek insectoid Mantis Lord Tall Twin-Blade Crown Mask (`IPD=64 mm`, narrow tapered V-jaw & parallel scythe crown "
                "radically distinct from Hornet/Knight/Grimm/Pure Vessel, exact `+2` genus Rigged/Clean pair), Mantis Claw & Mark-of-Pride "
                "chest medallion, curved 3-plate chitin shoulder clasps, and Mantis Village collar rings & cloak clips."
            ),
            "parts": [
                {"id": "H01a", "slug": "MantisLord_TwinBlade_Mask_Rigged", "qty": 1, "hero": True, "curved": True, "symmetric": True,
                 "needs_supports": True, "expected_n_bridges": 2, "plate_group": "main",
                 "zone": "Face / Head (Adult Mannequin IPD=64mm)", "mount": "2x hidden underside temple elastic bridges (exact +2 genus)",
                 "builder": lambda: build_c008_mantis_lord_mask(with_rig=True)},
                {"id": "H01b", "slug": "MantisLord_TwinBlade_Mask_Clean", "qty": 1, "hero": True, "curved": True, "symmetric": True,
                 "optional_clean": True, "needs_supports": True, "plate_group": "main",
                 "zone": "Face / Head (Optional Clean Display Shell)", "mount": "Clean inner shell (no bridges)",
                 "builder": lambda: build_c008_mantis_lord_mask(with_rig=False)},
                {"id": "H02", "slug": "MantisClaw_MarkOfPride_Medallion", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "plate_group": "accent", "zone": "Chest / Collar Centerpiece", "mount": "Flush 32mm brooch bay + 3x magnet pockets (Ø8 + 2xØ6)",
                 "builder": build_c008_mantis_claw_medallion},
                {"id": "H03", "slug": "ChitinPlate_Shoulder_Clasp_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": True,
                 "needs_supports": True, "plate_group": "main", "zone": "Left & Right Shoulders", "mount": "2x hidden underside strap bridges",
                 "builder": build_c008_chitin_shoulder_clasp},
                {"id": "P01", "slug": "Mantis_Lance_Collar_Ring", "qty": 2, "curved": False, "symmetric": True,
                 "check_rear_mount": False, "plate_group": "accent", "zone": "Lance Collar / Cape Rings", "mount": "Barbed collar ring",
                 "builder": build_c008_p01_lance_collar_ring},
                {"id": "P02", "slug": "SistersOfBattle_Cloak_Clip_Plate", "qty": 4, "curved": False, "symmetric": True,
                 "plate_group": "accent", "zone": "Warrior Cloak Hem", "mount": "Hidden rear click-in collar pinch-clip slot",
                 "builder": build_c008_p02_sisters_cloak_clip},
                {"id": "P03", "slug": "Mantis_Tribe_Honor_Lapel_Crest", "qty": 1, "curved": False, "symmetric": True,
                 "plate_group": "accent", "zone": "Lapel / Cloak Brooch", "mount": "Flush 24mm brooch-pin bay + Ø8x2mm magnet pocket",
                 "builder": build_c008_p03_mantis_honor_crest},
                {"id": "P04", "slug": "ClickIn_Cloak_Pinch_Clip", "qty": 4, "curved": False, "shared_utility": True,
                 "infill_override": "100%", "plate_group": "accent", "zone": "Cloak Clip Hardware (Pairs with P02)", "mount": "Support-free spring U-clip",
                 "builder": build_click_in_collar_pinch_clip},
            ],
        },
        # --- C009: Hallownest Master Charm Collection (Top-12 Geometric Cosplay Pins & Magnets) ---
        {
            "code": "C009",
            "slug": "Hallownest_Charm_Collection",
            "name": "Hallownest Master Charm Collection (Top-12 Pins & Magnets)",
            "palette": ["#D8B256", "#242B3D"],
            "plate_groups": [
                ("main", "Royal & Iconic Hero Charms (6x Pins, 0 Supports)", "#D8B256", 1),
                ("accent", "Soul, Nightmare & Combat Charms (6x Pins, 0 Supports)", "#242B3D", 2),
            ],
            "notes": (
                "Complete 12-Piece Hallownest Master Charm Loadout — 100% dead-flat `Z = 0` support-free cosplay pins & magnets "
                "(every single charm includes a flush rear metal brooch-pin bay + `Ø8×2 mm` neodymium magnet pocket and crisp paint V-grooves!). "
                "Prints the full 12-charm collection cleanly across 2 Bambu plates with ZERO supports!"
            ),
            "parts": [
                {"id": "H01", "slug": "Charm_Wayward_Compass", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "plate_group": "main", "zone": "Charm Pin / Fridge Magnet (60mm)", "mount": "Flush 30mm brooch-pin bay + Ø8x2mm magnet pocket",
                 "builder": build_c009_h01_wayward_compass},
                {"id": "H02", "slug": "Charm_Kingsoul_VoidHeart", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "plate_group": "main", "zone": "Charm Pin / Fridge Magnet (64mm)", "mount": "Flush 30mm brooch-pin bay + Ø8x2mm magnet pocket",
                 "builder": build_c009_h02_kingsoul_voidheart},
                {"id": "H03", "slug": "Charm_Mark_Of_Pride", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "plate_group": "main", "zone": "Charm Pin / Fridge Magnet (62mm)", "mount": "Flush 30mm brooch-pin bay + Ø8x2mm magnet pocket",
                 "builder": build_c009_h03_mark_of_pride},
                {"id": "H04", "slug": "Charm_Unbreakable_Strength", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "plate_group": "main", "zone": "Charm Pin / Fridge Magnet (56x64mm)", "mount": "Flush 28mm brooch-pin bay + Ø8x2mm magnet pocket",
                 "builder": build_c009_h04_unbreakable_strength},
                {"id": "P01", "slug": "Charm_Quick_Slash", "qty": 1, "curved": False, "symmetric": False,
                 "plate_group": "main", "zone": "Charm Pin / Magnet (50mm)", "mount": "Flush 25mm brooch-pin bay + Ø8x2mm magnet pocket",
                 "builder": build_c009_p01_quick_slash},
                {"id": "P02", "slug": "Charm_Shaman_Stone", "qty": 1, "curved": False, "symmetric": False,
                 "plate_group": "accent", "zone": "Charm Pin / Magnet (50mm)", "mount": "Flush 25mm brooch-pin bay + Ø8x2mm magnet pocket",
                 "builder": build_c009_p02_shaman_stone},
                {"id": "P03", "slug": "Charm_Grimmchild", "qty": 1, "curved": False, "symmetric": True,
                 "plate_group": "accent", "zone": "Charm Pin / Magnet (48x54mm)", "mount": "Flush 25mm brooch-pin bay + Ø8x2mm magnet pocket",
                 "builder": build_c009_p03_grimmchild},
                {"id": "P04", "slug": "Charm_Dreamshield", "qty": 1, "curved": False, "symmetric": True,
                 "plate_group": "main", "zone": "Charm Pin / Magnet (52mm)", "mount": "Flush 25mm brooch-pin bay + Ø8x2mm magnet pocket",
                 "builder": build_c009_p04_dreamshield},
                {"id": "P05", "slug": "Charm_Dashmaster", "qty": 1, "curved": False, "symmetric": True,
                 "plate_group": "accent", "zone": "Charm Pin / Magnet (48x56mm)", "mount": "Flush 25mm brooch-pin bay + Ø8x2mm magnet pocket",
                 "builder": build_c009_p05_dashmaster},
                {"id": "P06", "slug": "Charm_Soul_Catcher", "qty": 1, "curved": False, "symmetric": False,
                 "plate_group": "accent", "zone": "Charm Pin / Magnet (50mm)", "mount": "Flush 25mm brooch-pin bay + Ø8x2mm magnet pocket",
                 "builder": build_c009_p06_soul_catcher},
                {"id": "P07", "slug": "Charm_Unbreakable_Heart", "qty": 1, "curved": False, "symmetric": True,
                 "plate_group": "accent", "zone": "Charm Pin / Magnet (48x52mm)", "mount": "Flush 25mm brooch-pin bay + Ø8x2mm magnet pocket",
                 "builder": build_c009_p07_unbreakable_heart},
                {"id": "P08", "slug": "Charm_Spell_Twister", "qty": 1, "curved": False, "symmetric": True,
                 "plate_group": "accent", "zone": "Charm Pin / Magnet (48x54mm)", "mount": "Flush 25mm brooch-pin bay + Ø8x2mm magnet pocket",
                 "builder": build_c009_p08_spell_twister},
            ],
        },
    ]


# ===========================================================================
# 3. Geometry & Pairwise Mask Distinctness Pre-Flight Verifier (`--geom-check`)
# ===========================================================================
def _solid_to_trimesh(solid: mf.Manifold) -> trimesh.Trimesh:
    bb = solid.bounding_box()
    s = solid.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])
    mm = s.to_mesh()
    return trimesh.Trimesh(
        vertices=np.asarray(mm.vert_properties[:, :3], dtype=np.float64),
        faces=np.asarray(mm.tri_verts, dtype=np.int64),
        process=True,
    )


def _audit_mask_rig_eye_and_front_poke(
    tm_rig: trimesh.Trimesh,
    tm_clean: trimesh.Trimesh,
    step_mm: float = 0.5,
) -> tuple[float, float, int]:
    """
    0.5 mm orthographic +Z/-Z raycast audit comparing Rigged (`H01a`) vs Clean (`H01b`):
      1. `eye_intrusion_mm2`: area where Clean has NO hit (open eye aperture or exterior) while Rigged DOES hit!
      2. `max_front_poke_mm`: max positive +Z protrusion of Rigged top surface above Clean top surface!
      3. `intruded_pixels`: exact count of 0.5mm grid samples intruding into open apertures!
    """
    bb_c = tm_clean.bounds
    bb_r = tm_rig.bounds
    # Align top front surfaces identically (since both share identical outer front shell!)
    # Note: both are grounded at min_z=0; bridge extends below inner rim on underside if lower than shell,
    # so align their max_z (crown apex) to remove any Z-grounding offset!
    dz_align = float(bb_c[1][2] - bb_r[1][2])
    tm_r_al = tm_rig.copy()
    if abs(dz_align) > 1e-6:
        tm_r_al.apply_translation([0.0, 0.0, dz_align])

    xs = np.arange(float(bb_c[0][0]) - 1.0, float(bb_c[1][0]) + 1.0, step_mm)
    ys = np.arange(float(bb_c[0][1]) - 1.0, float(bb_c[1][1]) + 1.0, step_mm)
    gx, gy = np.meshgrid(xs, ys)
    n_pts = gx.size
    z_top = float(max(bb_c[1][2], bb_r[1][2] + dz_align)) + 20.0
    origins = np.column_stack([gx.ravel(), gy.ravel(), np.full(n_pts, z_top)])
    dirs = np.tile(np.array([[0.0, 0.0, -1.0]]), (n_pts, 1))

    # Shoot +Z -> -Z rays onto both Clean and Rigged!
    loc_c, idx_c, _ = tm_clean.ray.intersects_location(origins, dirs, multiple_hits=False)
    loc_r, idx_r, _ = tm_r_al.ray.intersects_location(origins, dirs, multiple_hits=False)

    z_c = np.full(n_pts, np.nan, dtype=np.float64)
    z_r = np.full(n_pts, np.nan, dtype=np.float64)
    if len(idx_c):
        z_c[idx_c] = loc_c[:, 2]
    if len(idx_r):
        z_r[idx_r] = loc_r[:, 2]

    # Intrusion: Clean is OPEN (NaN), Rigged hits solid!
    intruded_mask = np.isnan(z_c) & (~np.isnan(z_r))
    intruded_px = int(np.sum(intruded_mask))
    eye_intrusion_mm2 = intruded_px * (step_mm * step_mm)

    # Front poke: both hit, Rigged Z exceeds Clean Z!
    both = (~np.isnan(z_c)) & (~np.isnan(z_r))
    max_front_poke = float(np.max(z_r[both] - z_c[both])) if np.any(both) else 0.0
    max_front_poke = max(0.0, max_front_poke)
    return eye_intrusion_mm2, max_front_poke, intruded_px


def run_geom_preflight(only_codes: list[str] | None = None) -> None:
    specs = build_all_character_specs()
    if only_codes:
        want = {c.upper() for c in only_codes}
        specs = [s for s in specs if s["code"] in want]

    errors: list[str] = []
    mask_clouds: dict[str, np.ndarray] = {}
    t0 = time.time()

    for spec in specs:
        code = spec["code"]
        print(f"\n=== GEOM CHECK: {SERIES_CODE}-{code} {spec['name']} ===", flush=True)
        genus_map: dict[str, int] = {}
        tm_map: dict[str, trimesh.Trimesh] = {}

        for p in spec["parts"]:
            uid = p["id"]
            is_hero = bool(p.get("hero", False)) or uid.startswith("H")
            is_curved = bool(p.get("curved", False))
            solid = p["builder"]()
            if solid.status() != mf.Error.NoError:
                errors.append(f"{code}-{uid}: Manifold status={solid.status()}")
                continue
            decs = solid.decompose()
            if len(decs) != int(p.get("islands", 1)):
                errors.append(f"{code}-{uid}: islands={len(decs)} != expected {p.get('islands', 1)}")

            tm = _solid_to_trimesh(solid)
            tm_map[uid] = tm
            dims = tm.bounds[1] - tm.bounds[0]
            tris = len(tm.faces)
            uniq_n = int(len(np.unique(np.round(tm.face_normals, 2), axis=0)))
            n_fac = max(1, int(len(tm.facets)))
            tpf = tris / float(n_fac)
            genus, chi = _compute_mesh_genus_and_euler(tm)
            genus_map[uid] = genus

            # Bed limits
            if dims[0] > 224.0 or dims[1] > 224.0 or dims[2] > 240.0:
                errors.append(f"{code}-{uid}: Exceeds 224mm XY ceiling: {dims[0]:.1f}x{dims[1]:.1f}x{dims[2]:.1f}mm")

            # Anti-padding & triangle floors
            if is_hero:
                if tris < 2000:
                    errors.append(f"{code}-{uid}: Hero tris={tris} < 2000")
                if uniq_n < 200:
                    errors.append(f"{code}-{uid}: Hero uniq_normals={uniq_n} < 200 (tpf={tpf:.1f})")
                if tpf > 10.0 and uniq_n < 400:
                    errors.append(f"{code}-{uid}: Hero tpf={tpf:.1f} > 10.0 with uniq_normals={uniq_n}")
            else:
                min_t = 60 if p.get("shared_utility") else 250
                if tris < min_t:
                    errors.append(f"{code}-{uid}: Part tris={tris} < {min_t}")

            # X-Symmetry
            sym_err = 0.0
            if p.get("symmetric"):
                vs = np.asarray(tm.vertices, dtype=np.float64)
                tree = cKDTree(vs)
                step = max(1, len(vs) // 3000)
                samp = vs[::step].copy()
                samp[:, 0] = -samp[:, 0]
                sym_err = float(np.mean(tree.query(samp, k=1)[0]))
                if sym_err > 0.35:
                    errors.append(f"{code}-{uid}: Symmetry err={sym_err:.3f}mm > 0.35mm")

            # Rear mount cavity / bridge check
            if p.get("check_rear_mount", True) and not p.get("optional_clean") and not p.get("shared_utility"):
                ml = p["mount"].lower()
                if (not is_curved) and any(k in ml for k in ("magnet", "brooch", "stitch", "tunnel", "pocket", "bay", "slot")):
                    if not _check_flat_rear_mount_cavity(tm, float(dims[2])):
                        errors.append(f"{code}-{uid}: Flat rear mount cavity NOT detected!")
                elif is_curved and any(k in ml for k in ("bridge", "eyelet", "rig", "strap", "elastic")):
                    if genus < 1:
                        errors.append(f"{code}-{uid}: Curved rigged genus={genus} < 1")

            if uid == "H01a":
                pts_samp, _ = trimesh.sample.sample_surface(tm, 2500)
                mask_clouds[f"{code}_{spec['slug']}"] = pts_samp

            print(
                f"  [OK] {uid:4s} | {dims[0]:5.1f}x{dims[1]:5.1f}x{dims[2]:4.1f}mm | "
                f"{tris:6,d} tris | un={uniq_n:5d} | tpf={tpf:4.1f} | g={genus} | sym={sym_err:.3f}",
                flush=True,
            )

        # Verify exact +2 genus lock + 0.5mm raycast eye-intrusion & front-poke on H01a / H01b mask pair!
        if "H01a" in genus_map and "H01b" in genus_map:
            g_rig, g_cln = genus_map["H01a"], genus_map["H01b"]
            if g_rig != g_cln + 2:
                errors.append(f"{code}: Mask genus lock FAILED! genus(H01a)={g_rig} != genus(H01b)={g_cln} + 2")
            else:
                print(f"  [GENUS LOCK PASS] {code} H01a (g={g_rig}) == H01b (g={g_cln}) + 2!", flush=True)

            intr_mm2, poke_mm, intr_px = _audit_mask_rig_eye_and_front_poke(tm_map["H01a"], tm_map["H01b"], step_mm=0.5)
            if intr_px > 0 or poke_mm > 0.02:
                errors.append(
                    f"{code}: 0.5mm raycast FAILED! eye_intrusion={intr_mm2:.2f}mm^2 ({intr_px} px), "
                    f"max_front_poke={poke_mm:.4f}mm (>0.02mm)"
                )
            else:
                print(
                    f"  [0.5mm RAYCAST PASS] {code}: eye_intrusion={intr_mm2:.2f}mm^2 ({intr_px} px) | "
                    f"max_front_poke={poke_mm:.4f}mm (<=0.02mm)!",
                    flush=True,
                )

    # Pairwise surface distinctness across all 7 wearable masks (`>= 4.0 mm`!)
    if len(mask_clouds) >= 2:
        print("\n=== PAIRWISE WEARABLE MASK DISTINCTNESS MATRIX (Mean Symmetric Chamfer >= 4.0 mm) ===", flush=True)
        keys = sorted(mask_clouds.keys())
        min_pair_dist = 999.0
        for i in range(len(keys)):
            for j in range(i + 1, len(keys)):
                a, b = mask_clouds[keys[i]], mask_clouds[keys[j]]
                d_ab = float(np.mean(cKDTree(b).query(a, k=1)[0]))
                d_ba = float(np.mean(cKDTree(a).query(b, k=1)[0]))
                sym_d = 0.5 * (d_ab + d_ba)
                min_pair_dist = min(min_pair_dist, sym_d)
                status = "PASS" if sym_d >= 4.0 else "FAIL"
                print(f"  [{status}] {keys[i]:26s} vs {keys[j]:26s} -> {sym_d:5.2f} mm", flush=True)
                if sym_d < 4.0:
                    errors.append(f"Mask distinctness FAIL: {keys[i]} vs {keys[j]} = {sym_d:.2f} mm < 4.0 mm")
        print(f"  Minimum pairwise mask surface distance: {min_pair_dist:.2f} mm (floor >= 4.0 mm)", flush=True)

    print(f"\nGeom pre-flight finished in {time.time() - t0:.1f}s | errors={len(errors)}", flush=True)
    if errors:
        print("ERRORS:")
        for e in errors:
            print("  -", e)
        sys.exit(1)
    print("ALL GEOMETRY PRE-FLIGHT CHECKS PASSED 100%!", flush=True)


# ===========================================================================
# 4. Compact 1280px Blender Hero Proof Collage Builder
# ===========================================================================
def build_heroes_collage(out_jpg: Path) -> Path:
    series_root = get_series_root(SERIES_CODE)
    proofs = []
    for cdir in sorted(series_root.glob("C*")):
        pdir = cdir / "07_Real_Print_Photos"
        if not pdir.exists():
            continue
        hits = sorted(pdir.glob("05_MW_114_C*_Bespoke_Heroes_Proof.png"))
        if hits:
            proofs.append((cdir.name, hits[0]))

    if not proofs:
        raise FileNotFoundError(f"No 05_MW_114_C*_Bespoke_Heroes_Proof.png files found in {series_root}")

    cols = 3
    rows = (len(proofs) + cols - 1) // cols
    cell_w = 426
    cell_h = 340
    header_h = 44
    canvas = Image.new("RGB", (cols * cell_w, header_h + rows * cell_h), (14, 16, 22))
    draw = ImageDraw.Draw(canvas)
    draw.rectangle([0, 0, canvas.width, header_h], fill=(26, 32, 46))
    draw.text(
        (14, 12),
        f"MW_114 HOLLOW KNIGHT & SILKSONG — ALL {len(proofs)} BESPOKE BLENDER HERO BOARDS (Team Cherry GREEN)",
        fill=(255, 226, 130),
    )

    for idx, (folder_nm, png_p) in enumerate(proofs):
        r, c = divmod(idx, cols)
        x0, y0 = c * cell_w, header_h + r * cell_h
        draw.rectangle([x0 + 3, y0 + 3, x0 + cell_w - 3, y0 + cell_h - 3], fill=(20, 24, 34), outline=(60, 72, 96), width=1)
        draw.text((x0 + 10, y0 + 6), folder_nm[:44], fill=(235, 240, 255))
        with Image.open(png_p) as im:
            im_rgb = im.convert("RGB")
            im_rgb.thumbnail((cell_w - 14, cell_h - 32), Image.Resampling.LANCZOS)
            px = x0 + (cell_w - im_rgb.width) // 2
            py = y0 + 26 + (cell_h - 30 - im_rgb.height) // 2
            canvas.paste(im_rgb, (px, py))

    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_jpg, format="JPEG", quality=92)
    print(f"[COLLAGE OK] Saved {out_jpg} ({canvas.width}x{canvas.height}px, {len(proofs)} boards)", flush=True)
    return out_jpg


# ===========================================================================
# 5. CLI Entrypoint
# ===========================================================================
def _fetch_alpha_composited_rgb(url: str, bg_rgb: tuple[int, int, int] = (242, 244, 248)) -> tuple[bytes, int, int, str]:
    """Download an official reference image and cleanly alpha-composite any RGBA/P/LA channel over solid `#F2F4F8`."""
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
            ),
            "Accept": "image/avif,image/webp,image/apng,image/*,*/*;q=0.8",
        },
    )
    raw = urllib.request.urlopen(req, timeout=25).read()
    with Image.open(io.BytesIO(raw)) as im:
        im.load()
        w, h = im.size
        has_alpha = ("A" in im.getbands()) or ("transparency" in im.info)
        if has_alpha:
            rgba = im.convert("RGBA")
            bg = Image.new("RGBA", rgba.size, (*bg_rgb, 255))
            rgb = Image.alpha_composite(bg, rgba).convert("RGB")
        else:
            rgb = im.convert("RGB")
        buf = io.BytesIO()
        rgb.save(buf, format="PNG", optimize=True)
        out_bytes = buf.getvalue()
    return out_bytes, w, h, ".png"


def _build_top12_charms_canonical_plate(out_png: Path) -> dict[str, Any]:
    """Compose a 1200x900 lossless official Team Cherry Top-12 Charms reference plate on solid `#F2F4F8`."""
    base = "https://raw.githubusercontent.com/zheyuanzhou/Hollow-Knight-Resources/master/Charm%20Sprites/"
    charm_roster = [
        ("H01 Wayward Compass", "charm_sprite_03.png"),
        ("H02 Kingsoul", "charm_white_full.png"),
        ("H03 Mark of Pride", "char_mantis.png"),
        ("H04 Unbreakable Strength", "_0002_charm_glass_attack_up.png"),
        ("P01 Quick Slash", "_0003_charm_nail_slash_speed_up.png"),
        ("P02 Shaman Stone", "_0002_charm_spell_damage_up.png"),
        ("P03 Grimmchild", "charm_grimmkin_04.png"),
        ("P04 Dreamshield", "charm_grimm_markoth_shield.png"),
        ("P05 Dashmaster", "_0011_charm_generic_03.png"),
        ("P06 Soul Catcher", "_0001_charm_more_soul.png"),
        ("P07 Unbreakable Heart", "_0002_charm_glass_heal.png"),
        ("P08 Spell Twister", "charm_magic_cost_down.png"),
    ]
    cols, rows = 4, 3
    cw, ch = 300, 285
    header_h = 45
    canvas = Image.new("RGB", (cols * cw, header_h + rows * ch), (242, 244, 248))
    draw = ImageDraw.Draw(canvas)
    draw.rectangle([0, 0, canvas.width, header_h], fill=(32, 38, 52))
    draw.text(
        (18, 14),
        "MW_114-C009 HALLOWNEST MASTER CHARM COLLECTION — OFFICIAL TEAM CHERRY TOP-12 CHARMS REFERENCE PLATE",
        fill=(255, 226, 130),
    )
    for i, (lbl, fn) in enumerate(charm_roster):
        r, c = divmod(i, cols)
        x0, y0 = c * cw, header_h + r * ch
        draw.rectangle([x0 + 8, y0 + 8, x0 + cw - 8, y0 + ch - 8], fill=(250, 251, 254), outline=(196, 204, 218), width=2)
        raw = urllib.request.urlopen(base + fn, timeout=20).read()
        with Image.open(io.BytesIO(raw)) as im:
            rgba = im.convert("RGBA")
            bg = Image.new("RGBA", rgba.size, (250, 251, 254, 255))
            comp = Image.alpha_composite(bg, rgba).convert("RGB")
            comp.thumbnail((210, 210), Image.Resampling.LANCZOS)
            canvas.paste(comp, (x0 + (cw - comp.width) // 2, y0 + 44 + (225 - comp.height) // 2))
        draw.text((x0 + 18, y0 + 18), lbl, fill=(28, 34, 46))

    buf = io.BytesIO()
    canvas.save(buf, format="PNG", optimize=True)
    data = buf.getvalue()
    out_png.write_bytes(data)
    return {
        "file": out_png.name,
        "source": "official_team_cherry_sprites",
        "kind": "canonical_top12_charms_sheet",
        "w": canvas.width,
        "h": canvas.height,
        "kb": round(len(data) / 1024.0, 1),
        "sha256": hashlib.sha256(data).hexdigest(),
        "url": base,
    }


def remediate_clean_references(target_codes: list[str] | None = None) -> Path:
    """
    Replace HUD/wrong-character/retail-box refs and alpha-composite all RGBA/P refs cleanly
    over solid `#F2F4F8` (eliminating horizontal RGBA alpha stripes), updating `reference_sources.json`
    and saving a crisp 1280px verification sheet.
    """
    series_root = get_series_root(SERIES_CODE)
    queries = {q.code: q for q in get_mw114_ref_queries()}
    codes = [c.upper() for c in target_codes] if target_codes else ["C001", "C002", "C003", "C004", "C005", "C009"]

    for code in codes:
        q = queries[code]
        char_dir = series_root / f"{q.code}_{q.slug}_Accessories"
        ref_dir = char_dir / "01_Reference_Photos"
        ref_dir.mkdir(parents=True, exist_ok=True)
        # Clear old ref images inside target pack so zero stale HUD/wrong-char/box files survive
        for old in list(ref_dir.iterdir()):
            if old.is_file() and old.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp"):
                old.unlink()

        saved_meta: list[dict[str, Any]] = []
        seen_sha: set[str] = set()
        slug_l = q.slug.lower()
        idx_num = 0

        # For C009, place our crisp official Team Cherry Top-12 Charms plate FIRST!
        if code == "C009":
            idx_num += 1
            charm_plate_p = ref_dir / f"{idx_num:02d}_{slug_l}_canonical_top12_charms_sheet.png"
            meta_c = _build_top12_charms_canonical_plate(charm_plate_p)
            saved_meta.append(meta_c)
            seen_sha.add(meta_c["sha256"])
            print(f"  [REF PLATE] {code}: {charm_plate_p.name} ({meta_c['w']}x{meta_c['h']}, {meta_c['kb']} KB)", flush=True)

        for lbl, url in q.direct_urls:
            try:
                data, w, h, ext = _fetch_alpha_composited_rgb(url, bg_rgb=(242, 244, 248))
            except Exception as exc:
                print(f"  [REF WARN] {code} {lbl}: {exc}", flush=True)
                continue
            if len(data) < 6 * 1024 or min(w, h) < 280:
                continue
            sha = hashlib.sha256(data).hexdigest()
            if sha in seen_sha:
                continue
            seen_sha.add(sha)
            idx_num += 1
            fname = f"{idx_num:02d}_{slug_l}_direct_{lbl[:24]}{ext}"
            (ref_dir / fname).write_bytes(data)
            saved_meta.append({
                "file": fname,
                "source": "direct",
                "kind": lbl,
                "w": w,
                "h": h,
                "kb": round(len(data) / 1024.0, 1),
                "sha256": sha,
                "url": url,
            })

        src_payload = {
            "series_code": SERIES_CODE,
            "code": q.code,
            "slug": q.slug,
            "name": q.name,
            "allow_keywords": list(q.allow_keywords),
            "selected_products": [],
            "images": saved_meta,
            "alpha_composited_bg": "#F2F4F8",
        }
        (ref_dir / "reference_sources.json").write_text(json.dumps(src_payload, indent=2), encoding="utf-8")
        print(f"  [CLEAN REFS OK] {SERIES_CODE}-{code} {q.slug}: {len(saved_meta)} crisp alpha-clean refs saved!", flush=True)

    # Render updated 1280px verification contact sheet covering all 9 packs!
    proof_p = Path(tempfile.gettempdir()) / "mw114_hk_refs_proof_clean.png"
    tiles: list[tuple[str, Path]] = []
    for cdir in sorted(series_root.glob("C*")):
        rdir = cdir / "01_Reference_Photos"
        if not rdir.exists():
            continue
        imgs = sorted(p for p in rdir.iterdir() if p.is_file() and p.suffix.lower() in (".png", ".jpg", ".jpeg"))
        for im_p in imgs[:2]:
            tiles.append((f"{cdir.name[:26]} | {im_p.name[:24]}", im_p))
    cols = 4
    rows = (len(tiles) + cols - 1) // cols
    cw, ch, hh = 320, 290, 38
    canvas = Image.new("RGB", (cols * cw, hh + rows * ch), (20, 24, 34))
    draw = ImageDraw.Draw(canvas)
    draw.rectangle([0, 0, canvas.width, hh], fill=(30, 38, 54))
    draw.text((12, 10), f"MW_114 REMEDIATED CANONICAL REFERENCES ({len(tiles)} tiles | #F2F4F8 Alpha-Clean, 0 HUD, 0 Wrong-Char)", fill=(255, 226, 130))
    for i, (lbl, p) in enumerate(tiles):
        r, c = divmod(i, cols)
        x0, y0 = c * cw, hh + r * ch
        draw.rectangle([x0 + 3, y0 + 3, x0 + cw - 3, y0 + ch - 3], fill=(242, 244, 248), outline=(72, 84, 106), width=1)
        draw.rectangle([x0 + 3, y0 + 3, x0 + cw - 3, y0 + 24], fill=(28, 34, 48))
        draw.text((x0 + 7, y0 + 6), lbl[:44], fill=(240, 244, 255))
        with Image.open(p) as im:
            im_c = im.convert("RGB")
            im_c.thumbnail((cw - 14, ch - 34), Image.Resampling.LANCZOS)
            canvas.paste(im_c, (x0 + (cw - im_c.width) // 2, y0 + 27 + (ch - 32 - im_c.height) // 2))
    canvas.save(proof_p)
    print(f"[CLEAN REF PROOF] Saved {proof_p}", flush=True)
    return proof_p


def main() -> None:
    ap = argparse.ArgumentParser(description="MW_114 Hollow Knight & Silksong Complete 9-Pack Cosplay CAD Builder")
    ap.add_argument("--pull-refs-only", action="store_true", help="Pull canonical references & save proof sheet only")
    ap.add_argument("--remediate-refs", action="store_true", help="Clean HUD/wrong-char/box refs & alpha-composite over #F2F4F8")
    ap.add_argument("--geom-check", action="store_true", help="Run fast pure-Python geometry, genus-lock, 0.5mm raycast & distinctness check")
    ap.add_argument("--only", nargs="+", default=None, help="Run specific pack codes only (e.g. C001 C004)")
    ap.add_argument("--no-render", action="store_true", help="Skip Blender renders (for fast testing)")
    ap.add_argument("--collage-only", action="store_true", help="Stitch existing Blender hero proofs into 1280px collage")
    args = ap.parse_args()

    if args.remediate_refs:
        remediate_clean_references(target_codes=args.only)
        return

    if args.collage_only:
        build_heroes_collage(Path(tempfile.gettempdir()) / "mw114_heroes_collage.jpg")
        return

    if args.pull_refs_only:
        queries = get_mw114_ref_queries()
        if args.only:
            want = {c.upper() for c in args.only}
            queries = [q for q in queries if q.code in want]
        proof_p = Path(tempfile.gettempdir()) / "mw114_hk_refs_proof.png"
        res = pull_series_references(SERIES_CODE, queries, proof_out=proof_p, max_imgs_per_char=4)
        ok_cnt = sum(1 for v in res.values() if v.get("status") != "MISSING")
        print(f"\n[REFS DONE] {ok_cnt}/{len(queries)} verified canonical packs | proof={proof_p}", flush=True)
        for code, info in sorted(res.items()):
            print(f"  {code}: status={info.get('status')} downloaded={info.get('downloaded')} slug={info.get('slug')}", flush=True)
        return

    if args.geom_check:
        run_geom_preflight(only_codes=args.only)
        return

    # Full production build pipeline!
    specs = build_all_character_specs()
    if args.only:
        want = {c.upper() for c in args.only}
        specs = [s for s in specs if s["code"] in want]

    # Ensure verified canonical references exist for all targeted packs
    series_root = get_series_root(SERIES_CODE)
    missing_refs = [
        s["code"] for s in specs
        if not (series_root / f"{s['code']}_{s['slug']}_Accessories" / "01_Reference_Photos" / "reference_sources.json").exists()
    ]
    if missing_refs:
        queries = [q for q in get_mw114_ref_queries() if q.code in set(missing_refs)]
        pull_series_references(
            SERIES_CODE, queries,
            proof_out=Path(tempfile.gettempdir()) / "mw114_hk_refs_proof.png",
            max_imgs_per_char=4,
        )

    manifests: list[dict] = []
    for spec in specs:
        m = run_series_character_build(
            SERIES_CODE,
            spec,
            render_blender=not args.no_render,
            write_listing=True,
            strict_qa=True,
            rebuild_series_index_after=False,
        )
        manifests.append(m)

    idx_path = rebuild_series_index(SERIES_CODE)
    print(f"\n[SERIES INDEX OK] {idx_path}", flush=True)

    dist = audit_series_distinctness(series_root)
    print(
        f"[DISTINCTNESS AUDIT] passed={dist['passed']} | chars={dist['characters_scanned']} | "
        f"heroes={dist['heroes_scanned']} | duplicates={len(dist['duplicates'])}",
        flush=True,
    )
    if not dist["passed"]:
        raise RuntimeError(f"Duplicate heroes detected in MW_114: {dist['duplicates']}")

    if not args.no_render:
        build_heroes_collage(Path(tempfile.gettempdir()) / "mw114_heroes_collage.jpg")

    print("\n" + "=" * 86)
    print(f"{'Code':6s} | {'Character':42s} | {'STLs':4s} | {'Pcs':3s} | {'PLA(g)':7s} | {'3MF':6s} | {'QA'}")
    print("-" * 86)
    for m in manifests:
        b3 = m.get("bambu_3mf_profile") or {}
        print(
            f"{m['code']:6s} | {m['character'][:42]:42s} | {m['total_unique_stls']:4d} | "
            f"{m['total_printed_pieces']:3d} | {m['total_full_costume_pla_g']:7.1f} | "
            f"{str(b3.get('plate_count', '?')) + 'p':6s} | {'PASS' if m.get('qa_audit', {}).get('passed') else 'FAIL'}"
        )
    print("=" * 86, flush=True)


if __name__ == "__main__":
    main()
