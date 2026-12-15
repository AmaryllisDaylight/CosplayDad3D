#!/usr/bin/env python3
"""
MW_105 — Honkai Impact 3rd Batch 2 (`C011`–`C020`)
==================================================
Museum-Grade Zero-Tripo Procedural 3D Cosplay Accessory Kits (`@CosplayDad3D`)

Characters (10/10 Canonical Battlesuits — Flame-Chasers & Schicksal S-Rank Valkyries):
  - C011 Aponia             (Flame-Chaser — Signet of Discipline)
  - C012 Eden               (Flame-Chaser — Signet of Gold)
  - C013 Mobius             (Flame-Chaser — Signet of Infinity)
  - C014 Vill-V             (Flame-Chaser — Signet of Helix)
  - C015 Griseo             (Flame-Chaser — Signet of Stars)
  - C016 Pardofelis         (Flame-Chaser — Signet of Reverie)
  - C017 Kevin Kaslana      (Flame-Chaser — Signet of Deliverance)
  - C018 Durandal           (Palatinus Equinox — Schicksal Immortal Blades)
  - C019 Rita Rossweisse    (Spina Astera / Argent Knight — Schicksal)
  - C020 Theresa Apocalypse (Lunar Vow: Crimson Love — Schicksal)

Run:
  python scripts/mw105_hi3_b2_c011_c020.py --pull-refs-only
  python scripts/mw105_hi3_b2_c011_c020.py
  python scripts/mw105_hi3_b2_c011_c020.py --only C011 C014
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
    _make_halo_bottom_mount,
    _offset_polygon_inward,
    build_halo_headband_mount_clip,
    build_halo_ring_element,
)
from cosplay_ref_puller import CharacterRefQuery, pull_series_references
from cosplay_series_engine import (
    audit_series_distinctness,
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
    make_pocket_watch_or_clock_dial,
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
    prof_acanthus_blade,
    prof_baroque_keel,
    prof_concave_fluted_band,
)

SERIES_CODE = "MW_105"


# ===========================================================================
# 0. Canonical Reference Queries (`C011`–`C020`, Zero Alt-Skins / Size Charts)
# ===========================================================================
def get_mw105_b2_ref_queries() -> list[CharacterRefQuery]:
    return [
        CharacterRefQuery(
            code="C011",
            slug="Aponia",
            name="Aponia (Flame-Chaser — Signet of Discipline)",
            search_terms=["aponia"],
            direct_urls=[
                ("official_disciplinary_perdition", "https://marisaimpact.com/images/valkfull/aponia.webp"),
            ],
        ),
        CharacterRefQuery(
            code="C012",
            slug="Eden",
            name="Eden (Flame-Chaser — Signet of Gold)",
            search_terms=["eden", "golden diva"],
            direct_urls=[
                ("official_golden_diva", "https://marisaimpact.com/images/valkfull/eden.webp"),
            ],
        ),
        CharacterRefQuery(
            code="C013",
            slug="Mobius",
            name="Mobius (Flame-Chaser — Signet of Infinity)",
            search_terms=["mobius", "infinite ouroboros"],
            extra_deny=["scorching gravel"],
            direct_urls=[
                ("official_infinite_ouroboros", "https://marisaimpact.com/images/valkfull/mobius.webp"),
            ],
        ),
        CharacterRefQuery(
            code="C014",
            slug="Vill_V",
            name="Vill-V (Flame-Chaser — Signet of Helix)",
            search_terms=["vill-v", "helical contraption"],
            direct_urls=[
                ("official_helical_contraption", "https://marisaimpact.com/images/valkfull/villv.webp"),
            ],
        ),
        CharacterRefQuery(
            code="C015",
            slug="Griseo",
            name="Griseo (Flame-Chaser — Signet of Stars)",
            search_terms=["griseo", "starry impression"],
            direct_urls=[
                ("official_starry_impression", "https://marisaimpact.com/images/valkfull/si.webp"),
                ("official_cosmic_expression", "https://marisaimpact.com/images/valkfull/ce.webp"),
            ],
        ),
        CharacterRefQuery(
            code="C016",
            slug="Pardofelis",
            name="Pardofelis (Flame-Chaser — Signet of Reverie)",
            search_terms=["pardofelis", "reverist calico"],
            direct_urls=[
                ("official_reverist_calico", "https://marisaimpact.com/images/valkfull/pardo.webp"),
            ],
        ),
        CharacterRefQuery(
            code="C017",
            slug="Kevin_Kaslana",
            name="Kevin Kaslana (Flame-Chaser — Signet of Deliverance)",
            search_terms=["kevin kaslana", "kevin"],
            direct_urls=[
                ("dokidoki_r_kevin_front", "https://cdn.shopify.com/s/files/1/0224/7308/0904/files/1_ffa83d05-1dd4-450e-8a82-5d231ea623c8.jpg?v=1721288980"),
                ("dokidoki_r_kevin_detail", "https://cdn.shopify.com/s/files/1/0224/7308/0904/files/2_e810597c-f287-40b1-997f-49434e68ac86.jpg?v=1721288980"),
                ("dokidoki_r_kevin_view3", "https://cdn.shopify.com/s/files/1/0224/7308/0904/files/3_8ecc9562-13a2-45bd-b4a1-29c7b9e7b653.jpg?v=1721288980"),
                ("dokidoki_r_kevin_view4", "https://cdn.shopify.com/s/files/1/0224/7308/0904/files/4_d0a69484-e447-4198-8219-c6f782d2e069.jpg?v=1721288980"),
            ],
        ),
        CharacterRefQuery(
            code="C018",
            slug="Durandal",
            name="Durandal (Palatinus Equinox)",
            search_terms=["durandal", "palatinus equinox"],
            direct_urls=[
                ("official_palatinus_equinox", "https://marisaimpact.com/images/valkfull/pe.webp"),
            ],
        ),
        CharacterRefQuery(
            code="C019",
            slug="Rita_Rossweisse",
            name="Rita Rossweisse (Spina Astera / Argent Knight)",
            search_terms=["rita rossweisse", "spina astera", "argent knight"],
            allow_keywords=["maid"],
            direct_urls=[
                ("official_spina_astera", "https://marisaimpact.com/images/valkfull/spa2.webp"),
            ],
        ),
        CharacterRefQuery(
            code="C020",
            slug="Theresa_Apocalypse",
            name="Theresa Apocalypse (Lunar Vow: Crimson Love)",
            search_terms=["theresa apocalypse", "lunar vow"],
            direct_urls=[
                ("official_lunar_vow_full", "https://ldbndupsaerjtcndwoqq.supabase.co/storage/v1/object/public/valkfull/lunar_vow.webp"),
            ],
        ),
    ]


# ===========================================================================
# 1. Museum-Grade Sculpting Helpers (Zero Flat Subdivision Padding!)
# ===========================================================================
def _ground(m: mf.Manifold, center_xy: bool = True) -> mf.Manifold:
    bb = m.bounding_box()
    tx = -0.5 * (bb[0] + bb[3]) if center_xy else 0.0
    ty = -0.5 * (bb[1] + bb[4]) if center_xy else 0.0
    return m.translate([tx, ty, -bb[2]])


def _ribbon(
    L_pts,
    R_pts,
    prof,
    n_s: int = 52,
    n_u: int = 20,
    z_base: float = -1.0,
    min_tip_w: float = 0.9,
    name: str = "rib",
) -> mf.Manifold:
    return clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            L_pts, R_pts, prof,
            n_s=n_s, n_u=n_u, z_base=z_base, min_tip_w_mm=min_tip_w, name=name,
        )
    )


def _c_ribbon(
    center_pts,
    half_widths,
    prof,
    n_s: int = 52,
    n_u: int = 20,
    z_base: float = -1.0,
    min_tip_w: float = 0.9,
    name: str = "crib",
) -> mf.Manifold:
    """Build a C^2 CubicSpline sculpted ribbon from a centerline + per-station half-widths."""
    pts = np.asarray(center_pts, dtype=np.float64)
    hws = np.asarray(half_widths, dtype=np.float64)
    if hws.ndim == 0:
        hws = np.full(len(pts), float(hws), dtype=np.float64)
    N = len(pts)
    L_pts = np.zeros_like(pts)
    R_pts = np.zeros_like(pts)
    for i in range(N):
        if i == 0:
            t = pts[1] - pts[0]
        elif i == N - 1:
            t = pts[-1] - pts[-2]
        else:
            t = pts[i + 1] - pts[i - 1]
        tl = max(float(np.hypot(t[0], t[1])), 1e-9)
        nx, ny = -t[1] / tl, t[0] / tl
        L_pts[i] = [pts[i, 0] + hws[i] * nx, pts[i, 1] + hws[i] * ny]
        R_pts[i] = [pts[i, 0] - hws[i] * nx, pts[i, 1] - hws[i] * ny]
    return _ribbon(L_pts, R_pts, prof, n_s=n_s, n_u=n_u, z_base=z_base, min_tip_w=min_tip_w, name=name)


def _closed_oval_ribbon(
    cx: float, cy: float, rx: float, ry: float, half_w: float,
    prof, n_pts: int = 64, n_u: int = 20, z_base: float = -1.0, name: str = "oval_ring",
) -> mf.Manifold:
    ang = np.linspace(0.0, 2.0 * math.pi, n_pts, endpoint=False)
    ca, sa = np.cos(ang), np.sin(ang)
    # Exact outward ellipse normal
    nx = ca / max(rx, 1e-6)
    ny = sa / max(ry, 1e-6)
    nl = np.hypot(nx, ny)
    nx /= nl
    ny /= nl
    px = cx + rx * ca
    py = cy + ry * sa
    in_pts = np.column_stack([px - half_w * nx, py - half_w * ny])
    out_pts = np.column_stack([px + half_w * nx, py + half_w * ny])
    return clip_flat_back_mm(build_closed_ring_ribbon_mm(in_pts, out_pts, prof, n_u=n_u, z_base=z_base, name=name))


def _sculpted_feather(
    p0: tuple[float, float],
    length: float,
    width: float,
    angle_deg: float,
    bend_mm: float = 6.0,
    z_foot: float = 2.0,
    z_peak: float = 7.4,
    n_s: int = 36,
    n_u: int = 16,
) -> mf.Manifold:
    """Swept C^2 acanthus / valkyrie wing feather blade rooted at p0."""
    s = np.array([0.0, 0.18, 0.40, 0.65, 0.86, 1.0])
    w_f = np.array([0.30, 0.72, 1.00, 0.84, 0.44, 0.08])
    cx_loc = bend_mm * np.sin(s * math.pi * 0.85)
    cy_loc = s * length
    hw = 0.5 * width * w_f
    L_loc = np.column_stack([cx_loc - hw, cy_loc])
    R_loc = np.column_stack([cx_loc + hw, cy_loc])
    rad = math.radians(angle_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    rot = np.array([[ca, -sa], [sa, ca]])
    L_w = L_loc @ rot.T + np.array(p0)
    R_w = R_loc @ rot.T + np.array(p0)
    prof = prof_acanthus_blade(
        z_foot_L=z_foot,
        z_foot_R=z_foot * 0.9,
        z_peak_fn=lambda sv: z_foot + (z_peak - z_foot) * (0.45 + 0.55 * math.sin(min(sv * 1.1, 1.0) * math.pi * 0.85)),
        ridge_u=0.42,
    )
    return _ribbon(L_w, R_w, prof, n_s=n_s, n_u=n_u, min_tip_w=0.95, name="feather")


def _sculpted_rose(
    cx: float, cy: float, r_outer: float, z_base: float = 0.0, z_peak: float = 10.6,
    n_outer: int = 7, n_mid: int = 5, n_inner: int = 4,
) -> mf.Manifold:
    """Museum-grade 3-tier baroque rose built from cupped C^2 spline petals + bud core (monolithic)."""
    parts: list[mf.Manifold] = []
    # Solid sculpted calyx bed guaranteeing 1 monolithic island
    parts.append(
        make_domed_bead_mm(
            cx, cy, 0.72 * r_outer, 0.72 * r_outer,
            z_base=z_base, z_foot=z_base + 2.2, z_peak=z_base + 0.52 * (z_peak - z_base),
            n_ang=28, n_rad=8, name="rose_bed",
        )
    )

    tiers = [
        (n_outer, 0.0, 0.30 * r_outer, 1.00 * r_outer, 0.44 * r_outer, z_base + 2.2, z_base + 0.66 * (z_peak - z_base)),
        (n_mid, 36.0, 0.18 * r_outer, 0.74 * r_outer, 0.36 * r_outer, z_base + 3.0, z_base + 0.84 * (z_peak - z_base)),
        (n_inner, 18.0, 0.08 * r_outer, 0.48 * r_outer, 0.28 * r_outer, z_base + 3.6, z_peak),
    ]
    for n_pet, phase, r_in, r_tip, pw, zf, zp in tiers:
        for k in range(n_pet):
            ang = math.radians(phase + k * (360.0 / n_pet))
            # Cupped curved petal arching around radius r_tip
            ca, sa = math.cos(ang), math.sin(ang)
            tx, ty = -sa, ca
            c_pts = np.array([
                [cx + r_in * ca - 0.12 * pw * tx, cy + r_in * sa - 0.12 * pw * ty],
                [cx + (0.55 * r_in + 0.45 * r_tip) * ca - 0.20 * pw * tx, cy + (0.55 * r_in + 0.45 * r_tip) * sa - 0.20 * pw * ty],
                [cx + (0.20 * r_in + 0.80 * r_tip) * ca + 0.05 * pw * tx, cy + (0.20 * r_in + 0.80 * r_tip) * sa + 0.05 * pw * ty],
                [cx + r_tip * ca + 0.22 * pw * tx, cy + r_tip * sa + 0.22 * pw * ty],
            ], dtype=np.float64)
            hws = np.array([0.32 * pw, 0.68 * pw, 0.78 * pw, 0.36 * pw], dtype=np.float64)
            # Outer lip curls proudly up like a real baroque carved rose petal!
            prof = prof_concave_fluted_band(
                z_foot=zf,
                z_rim_in=lambda sv, _zp=zp, _zf=zf: _zf + (_zp - _zf) * (0.45 + 0.40 * sv),
                z_rim_out=lambda sv, _zp=zp, _zf=zf: _zf + (_zp - _zf) * (0.55 + 0.45 * sv),
                z_floor=lambda sv, _zp=zp, _zf=zf: _zf + (_zp - _zf) * (0.35 + 0.25 * sv),
                u_val=0.45,
            )
            parts.append(_c_ribbon(c_pts, hws, prof, n_s=20, n_u=12, z_base=z_base - 0.4, min_tip_w=1.2, name="rose_pet"))

    # Tight central spiral bud
    parts.append(
        make_domed_bead_mm(
            cx, cy, 0.24 * r_outer, 0.24 * r_outer,
            z_base=z_base, z_foot=z_peak - 2.0, z_peak=z_peak + 0.6,
            n_ang=24, n_rad=8, name="rose_bud",
        )
    )
    return clip_flat_back(union_all(parts), z_min=z_base)


def _sculpted_spur_gear(
    cx: float, cy: float, n_teeth: int, r_root: float, r_tip: float,
    r_hub: float, r_rim_in: float, n_spokes: int = 5,
    z_base: float = 0.0, z_top: float = 6.2, bevel: float = 0.55, rot_deg: float = 0.0,
) -> mf.Manifold:
    """Open-spoked beveled steampunk brass spur gear with central hub & hex bolt boss."""
    poly = _gear_polygon(n_teeth, r_root, r_tip, tooth_frac=0.45)
    gear_body = _beveled_poly(poly, z_thick=z_top - z_base, bevel=bevel, z_base=z_base, bot_bevel=0.22, name="gear_body")
    if r_rim_in > r_hub + 2.2:
        hole = mf.Manifold.cylinder(z_top - z_base + 3.0, r_rim_in, r_rim_in, circular_segments=44).translate([0.0, 0.0, z_base - 1.5])
        gear_ring = gear_body - hole
        spokes = []
        spoke_w = max(2.4, 0.24 * r_hub)
        for k in range(n_spokes):
            deg = k * (360.0 / n_spokes)
            rad = math.radians(deg)
            p1 = ((r_rim_in + 1.2) * math.cos(rad), (r_rim_in + 1.2) * math.sin(rad))
            spokes.append(_beveled_bar_2d((0.0, 0.0), p1, width=spoke_w, z_thick=(z_top - z_base) * 0.82, bevel=0.45, extend_ends=0.4, z_base=z_base))
        hub = mf.Manifold.cylinder(z_top - z_base + 0.8, r_hub, r_hub * 0.86, circular_segments=32).translate([0.0, 0.0, z_base])
        bolt = _hex_bolt_boss(0.0, 0.0, min(2.4, 0.58 * r_hub), z_base + 0.5, z_top + 1.3)
        g = union_all([gear_ring, hub, bolt] + spokes)
    else:
        bolt = _hex_bolt_boss(0.0, 0.0, min(2.4, 0.35 * r_root), z_base + 0.5, z_top + 1.0)
        g = gear_body + bolt
    if abs(rot_deg) > 1e-6:
        g = g.rotate([0.0, 0.0, rot_deg])
    return g.translate([cx, cy, 0.0])


def _faceted_heart(
    cx: float, cy: float, sx: float, sy: float,
    z_base: float = 0.0, z_girdle: float = 4.2, z_peak: float = 9.8, n_pts: int = 56,
) -> mf.Manifold:
    """Smooth parametric baroque heart lofted to a sharp faceted gem apex."""
    t = np.linspace(0.0, 2.0 * math.pi, n_pts, endpoint=False)
    hx = 16.0 * (np.sin(t) ** 3)
    hy = 13.0 * np.cos(t) - 5.0 * np.cos(2.0 * t) - 2.0 * np.cos(3.0 * t) - np.cos(4.0 * t)
    # Normalize cleanly to [-sx, sx] x [-sy, sy]
    hx = hx / np.max(np.abs(hx)) * sx
    hy = (hy - 0.5 * (np.min(hy) + np.max(hy))) / (0.5 * (np.max(hy) - np.min(hy))) * sy
    pts = _ensure_ccw(np.column_stack([cx + hx, cy + hy]))
    c = np.array([cx, cy + 0.08 * sy])
    pts_base = c + 1.018 * (pts - c)
    pts_mid = c + 0.62 * (pts - c)
    return make_prism_from_rings(
        rings_xy=[pts_base, pts, pts_mid],
        rings_z=[z_base, z_girdle, z_girdle + 0.62 * (z_peak - z_girdle)],
        close_bot_pt=[cx, cy, z_base],
        close_top_pt=[cx, cy + 0.08 * sy, z_peak],
        name="faceted_heart",
    )


def _hair_clip_rear_cut(m: mf.Manifold, cx: float = 0.0, cy: float = 0.0, w: float = 44.0, z_avail: float = 6.5) -> mf.Manifold:
    """Apply a clean zero-support Z=0 hair-clip / alligator-clip tunnel without front breakthrough."""
    th = min(2.0, max(1.3, z_avail - 2.4))
    return apply_recessed_stitch_tunnel(
        m, cx=cx, cy=cy,
        bar_width=5.4 if w >= 42.0 else 3.8,
        bar_thick=1.2,
        tunnel_w=8.4 if w >= 42.0 else 6.2,
        tunnel_h=th,
        pocket_len=3.0,
        axis="x",
    )


def _buckle_frame_with_slots(
    w: float, h: float, z_thick: float, slot_w: float, slot_h: float,
    slot_x_off: float, corner_cut: float = 5.5, bevel: float = 1.0,
) -> mf.Manifold:
    """Chamfered solid buckle frame with dual beveled strap slots."""
    hw, hh = 0.5 * w, 0.5 * h
    c = min(corner_cut, 0.30 * min(w, h))
    pts = np.array([
        [-hw + c, -hh], [hw - c, -hh], [hw, -hh + c], [hw, hh - c],
        [hw - c, hh], [-hw + c, hh], [-hw, hh - c], [-hw, -hh + c],
    ], dtype=np.float64)
    body = _beveled_poly(pts, z_thick=z_thick, bevel=bevel, z_base=0.0, bot_bevel=0.25, name="buckle_base")
    sL = _beveled_slot_cutter(slot_w, slot_h, 0.0, z_thick, flare=0.65, cx=-slot_x_off, cy=0.0)
    sR = _beveled_slot_cutter(slot_w, slot_h, 0.0, z_thick, flare=0.65, cx=slot_x_off, cy=0.0)
    return body - (sL + sR)


# ===========================================================================
# 2. C011 — APONIA (Flame-Chaser — Signet of Discipline)
# ===========================================================================
def c011_h01_butterfly_halo_crown() -> mf.Manifold:
    """
    Bespoke Floating Pierced Butterfly-Halo Crown (`~168 x 150 mm`, exact `Ø3.25 mm` teardrop rod socket).
    Distinct gilded gothic butterfly openwork wings integrated with a double cathedral arch halo!
    """
    z_t = 6.2
    parts: list[mf.Manifold] = []

    # 1. Double gilded cathedral halo rings (inner R=44..50.5, outer R=58.5..65 — bold & exact 1:1!)
    parts.append(build_halo_ring_element(44.0, 50.5, z_t - 0.1, bevel=0.95, n_seg=96))
    parts.append(build_halo_ring_element(58.5, 65.0, z_t + 0.1, bevel=1.00, n_seg=96, arc_gaps=[(80.0, 100.0)]))

    # 2. Towering Gothic Cathedral Lancet Arch crowning the top (+Y = +60..+80mm)
    arch_R = np.array([[13.0, 60.0], [11.5, 67.5], [7.2, 74.0], [0.0, 80.5]])
    parts.append(mirror_x_union(_c_ribbon(arch_R, [3.4, 3.6, 3.2, 2.5], prof_baroque_keel(2.0, z_t + 1.6, sharpness=0.55), n_s=36, n_u=18)))
    # Top Discipline Gothic Cross Star bridging inner to outer rings
    parts.append(_beveled_bar_2d((0.0, 44.5), (0.0, 78.5), width=5.6, z_thick=z_t + 0.5, bevel=0.85))
    parts.append(_beveled_bar_2d((-15.5, 61.5), (15.5, 61.5), width=4.8, z_thick=z_t + 0.3, bevel=0.80))
    parts.append(make_orthogonal_4pt_star_mm(0.0, 61.5, 12.0, 16.5, 13.0, 4.4, 4.4, z_base=0.0, z_skirt=2.6, z_valley=z_t + 0.2, z_apex=z_t + 2.8))

    # 3. Signature Pierced Openwork Butterfly Wings sweeping symmetrically from ±X halo flanks!
    fw_outer = np.array([
        [46.0, 19.0], [58.0, 33.0], [72.0, 42.0], [76.5, 29.0],
        [72.0, 12.0], [63.0, 2.0], [47.0, 1.0],
    ])
    fw_hw = np.array([3.8, 4.2, 4.6, 4.2, 3.8, 3.6, 3.4])
    fw_loop = _c_ribbon(fw_outer, fw_hw, prof_concave_fluted_band(2.0, z_t + 1.2, z_t + 1.4, z_t - 0.5), n_s=64, n_u=18, name="bf_fw")
    fw_v1 = _c_ribbon([[48.0, 13.0], [60.0, 23.0], [73.0, 32.0]], [2.6, 2.8, 2.4], prof_baroque_keel(2.0, z_t + 0.8), n_s=28, n_u=14)
    fw_v2 = _c_ribbon([[48.0, 7.5], [60.0, 12.5], [71.0, 15.0]], [2.6, 2.6, 2.2], prof_baroque_keel(2.0, z_t + 0.8), n_s=28, n_u=14)
    hw_outer = np.array([
        [47.0, -1.0], [63.0, -3.0], [70.0, -17.0], [64.0, -34.0],
        [52.0, -40.0], [44.0, -28.0], [42.0, -13.0],
    ])
    hw_loop = _c_ribbon(hw_outer, [3.4, 3.8, 4.0, 3.8, 3.6, 3.2, 3.2], prof_concave_fluted_band(2.0, z_t + 1.0, z_t + 1.2, z_t - 0.5), n_s=56, n_u=18, name="bf_hw")
    hw_v1 = _c_ribbon([[45.0, -10.0], [56.0, -18.0], [63.0, -29.0]], [2.6, 2.6, 2.2], prof_baroque_keel(2.0, z_t + 0.7), n_s=24, n_u=14)
    w_jewels = union_all([
        make_beveled_diamond_bezel_mm(66.0, 27.0, 6.2, 6.2, 4.4, 4.4, 2.4, 2.4, z_base=0.0, z_skirt=2.2, z_ridge=z_t + 1.4, z_groove=z_t - 0.6, rot_deg=25.0),
        make_faceted_diamond_gem_mm(66.0, 27.0, 2.2, 2.2, z_base=2.6, z_girdle=z_t + 0.4, z_apex=z_t + 2.2, rot_deg=25.0),
        make_domed_bead_mm(59.0, -23.0, 4.4, 4.4, z_base=0.0, z_foot=z_t - 0.2, z_peak=z_t + 1.9, n_ang=24, n_rad=8),
    ])
    parts.append(mirror_x_union(union_all([fw_loop, fw_v1, fw_v2, hw_loop, hw_v1, w_jewels])))

    # 4. Gothic cathedral radial lattice struts + domed pearls around inner halo ring
    for deg in (45.0, 135.0, 225.0, 270.0, 315.0):
        rad = math.radians(deg)
        ca, sa = math.cos(rad), math.sin(rad)
        parts.append(_beveled_bar_2d((44.5 * ca, 44.5 * sa), (64.0 * ca, 64.0 * sa), width=4.8, z_thick=z_t + 0.2, bevel=0.75))
        if deg != 270.0:
            parts.append(make_faceted_diamond_gem_mm(54.5 * ca, 54.5 * sa, 4.8, 4.8, z_base=0.0, z_girdle=z_t - 0.1, z_apex=z_t + 1.9, rot_deg=deg))
    for deg in range(0, 360, 30):
        rad = math.radians(deg)
        parts.append(make_domed_bead_mm(47.2 * math.cos(rad), 47.2 * math.sin(rad), 3.0, 3.0, z_base=0.0, z_foot=z_t - 0.3, z_peak=z_t + 1.4, n_ang=20, n_rad=7))

    # 5. Bottom-integrated exact Ø3.25mm teardrop acrylic-rod socket boss (zero post-scaling!)
    m_add, m_cut = _make_halo_bottom_mount(-62.5, z_t, mount_style="rod_socket", rod_dia_mm=3.25)
    parts.append(m_add)
    halo = union_all(parts)
    if m_cut is not None:
        halo = halo - m_cut
    return _ground(clip_flat_back(halo, z_min=0.0))


def c011_h02_discipline_rosary_cross_brooch() -> mf.Manifold:
    """Ornate Discipline Rosary-Cross Chest Filigree Brooch with stained-glass rose ring & central kite stone."""
    parts: list[mf.Manifold] = []
    # 1. Central stepped gothic cross beams (vertical -56..+50, horizontal ±36 at Y=+10)
    v_beam = _c_ribbon([[0.0, -54.0], [0.0, -24.0], [0.0, 10.0], [0.0, 48.0]], [3.8, 6.2, 6.8, 4.6], prof_concave_fluted_band(2.0, 7.6, 7.6, 5.2), n_s=48, n_u=20)
    h_beam = _c_ribbon([[-35.0, 10.0], [-16.0, 10.0], [16.0, 10.0], [35.0, 10.0]], [3.8, 6.2, 6.2, 3.8], prof_concave_fluted_band(2.0, 7.4, 7.4, 5.0), n_s=44, n_u=20)
    parts.extend([v_beam, h_beam])

    # 2. Pierced Gothic Rose-Window Halo behind cross intersection (centered at Y=+10)
    parts.append(_closed_oval_ribbon(0.0, 10.0, 23.0, 23.0, 3.4, prof_baroque_keel(1.8, 7.2, sharpness=0.45), n_pts=64, n_u=18))

    # 3. Flared Trefoil-Fleur Gothic Cross Finials at Top, Left, Right, and Bottom
    for fx, fy, rx, ry in [(0.0, 48.0, 8.2, 11.0), (0.0, -54.0, 7.5, 11.5), (-35.0, 10.0, 10.0, 7.8), (35.0, 10.0, 10.0, 7.8)]:
        parts.append(make_orthogonal_4pt_star_mm(fx, fy, rx, ry, ry, 3.4, 3.4, z_base=0.0, z_skirt=2.2, z_valley=5.0, z_apex=8.4))
    # Sweeping gothic butterfly-scroll side curls embracing lower cross shaft
    scroll_R = _c_ribbon([[5.0, -34.0], [18.0, -30.0], [26.0, -18.0], [22.0, -4.0], [10.0, 2.0]], [2.4, 3.2, 3.0, 2.6, 2.2], prof_baroque_keel(1.6, 6.8), n_s=40, n_u=18)
    parts.append(mirror_x_union(scroll_R))
    # Upper cathedral arch scrolls flanking top arm
    top_sc_R = _c_ribbon([[5.0, 38.0], [16.0, 35.0], [22.0, 24.0], [18.0, 14.0]], [2.2, 2.8, 2.6, 2.2], prof_baroque_keel(1.6, 6.6), n_s=32, n_u=16)
    parts.append(mirror_x_union(top_sc_R))

    # 4. Deep V-groove central Discipline Sapphire Diamond Bezel + 4-facet Crystal + 4 Cardinal Pearls
    parts.append(make_beveled_diamond_bezel_mm(0.0, 10.0, 15.5, 20.5, 12.0, 16.2, 8.8, 12.2, z_base=0.0, z_skirt=2.4, z_ridge=9.2, z_groove=4.8))
    parts.append(make_faceted_diamond_gem_mm(0.0, 10.0, 7.6, 10.8, z_base=3.8, z_girdle=7.0, z_apex=11.4))
    for deg in (45.0, 135.0, 225.0, 315.0):
        rad = math.radians(deg)
        parts.append(make_domed_bead_mm(23.0 * math.cos(rad), 10.0 + 23.0 * math.sin(rad), 3.4, 3.4, z_base=0.0, z_foot=5.8, z_peak=8.6, n_ang=24, n_rad=8))

    # Bottom rosary drop jump ring
    parts.append(make_jump_ring_eyelet(0.0, -64.0, outer_r=4.8, hole_r=2.1, z_base=0.0, z_top=4.6, bevel=0.7))

    body = clip_flat_back(union_all(parts), z_min=0.0)
    body = apply_brooch_pin_channel(body, cx=0.0, cy=10.0, length=32.0, width=5.5, depth=1.8)
    body = apply_magnet_pocket(body, cx=0.0, cy=-16.0, dia=8.2, depth=2.0)
    body = apply_magnet_pocket(body, cx=0.0, cy=32.0, dia=8.2, depth=2.0)
    return _ground(body)


def c011_h03_curved_nun_veil_forehead_crest() -> mf.Manifold:
    """Curved Aponia Nun-Veil Forehead V-Drop Crest (canonical drooping cathedral jewel over brow!)."""
    parts: list[mf.Manifold] = []
    # Graceful sweeping inverted-V forehead veil band (-64..+64mm) dipping cleanly onto forehead center!
    band_R = np.array([[0.0, -14.0], [18.0, -4.0], [38.0, 2.0], [56.0, -4.0], [66.0, -14.0]])
    parts.append(mirror_x_union(_c_ribbon(band_R, [6.2, 5.4, 4.6, 3.8, 2.8], prof_concave_fluted_band(1.8, 7.2, 7.4, 4.8), n_s=48, n_u=18)))
    # Twin butterfly-lace side loops flanking temples + dramatic hanging forehead teardrop cross!
    wing_R = _c_ribbon([[16.0, 0.0], [32.0, 18.0], [52.0, 12.0], [56.0, -4.0]], [2.8, 3.4, 3.0, 2.4], prof_baroque_keel(1.6, 6.8, sharpness=0.55), n_s=36, n_u=16)
    parts.append(mirror_x_union(wing_R))
    # Towering central cathedral cross + hanging forehead ruby-sapphire drop reaching down to Y=-38mm!
    parts.append(make_orthogonal_4pt_star_mm(0.0, -10.0, 13.0, 24.0, 32.0, 4.6, 4.6, z_base=0.0, z_skirt=2.4, z_valley=5.8, z_apex=10.2))
    parts.append(make_beveled_diamond_bezel_mm(0.0, -12.0, 10.2, 13.5, 7.6, 10.2, 4.8, 6.8, z_base=0.0, z_skirt=2.2, z_ridge=8.8, z_groove=4.8))
    parts.append(make_faceted_diamond_gem_mm(0.0, -12.0, 4.2, 6.0, z_base=3.6, z_girdle=6.8, z_apex=10.8))
    for bx, by in [(18.0, -3.5), (36.0, 2.5), (52.0, -2.5)]:
        parts.append(mirror_x_union(make_domed_bead_mm(bx, by, 3.0, 3.0, z_base=0.0, z_foot=5.4, z_peak=8.2, n_ang=22, n_rad=8)))

    flat = clip_flat_back(union_all(parts), z_min=0.0)
    bridges = [
        (0.0, -12.0, 10.4, 2.5, 11.0, "y"),
        (-38.0, 2.0, 10.4, 2.5, 10.0, "y"),
        (38.0, 2.0, 10.4, 2.5, 10.0, "y"),
    ]
    return apply_mw99_dome_wrap(flat, r_horiz=82.0, r_vert=128.0, bridges=bridges, max_edge_mm=2.2)


def c011_h04_butterfly_habit_waist_clasp() -> mf.Manifold:
    """Pierced Openwork Gothic Butterfly-Wing Habit Waist Clasp (zero rectangular slab!)."""
    parts: list[mf.Manifold] = []
    # Sweeping pierced butterfly-wing outer sash loops (the open wings themselves accept the 26mm sash!)
    upper_w = _c_ribbon([[8.0, 6.0], [28.0, 32.0], [56.0, 36.0], [72.0, 16.0], [60.0, -2.0], [24.0, -2.0]], [4.2, 4.8, 5.2, 4.6, 4.0, 3.6], prof_concave_fluted_band(2.0, 9.0, 9.2, 5.8), n_s=56, n_u=18)
    lower_w = _c_ribbon([[8.0, -4.0], [34.0, -8.0], [56.0, -26.0], [38.0, -38.0], [16.0, -24.0], [6.0, -10.0]], [3.6, 4.0, 4.4, 4.0, 3.6, 3.2], prof_concave_fluted_band(2.0, 8.2, 8.4, 5.4), n_s=48, n_u=18)
    # Hidden vertical sash anchor bar bridging upper & lower wing loops cleanly at X=±52
    sash_bar = _beveled_bar_2d((52.0, -24.0), (52.0, 30.0), width=5.6, z_thick=7.4, bevel=0.9)
    parts.append(mirror_x_union(upper_w + lower_w + sash_bar))
    # Central stained-glass Discipline diamond core + gothic lancet star
    parts.append(make_orthogonal_4pt_star_mm(0.0, 0.0, 24.0, 34.0, 34.0, 9.5, 9.5, z_base=0.0, z_skirt=3.0, z_valley=7.2, z_apex=10.8))
    parts.append(make_beveled_diamond_bezel_mm(0.0, 0.0, 15.0, 21.0, 11.4, 16.2, 7.6, 11.2, z_base=0.0, z_skirt=2.8, z_ridge=10.4, z_groove=5.8))
    parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 6.6, 9.8, z_base=4.8, z_girdle=8.4, z_apex=12.6))
    parts.append(mirror_x_union(make_domed_bead_mm(52.0, 14.0, 3.8, 3.8, z_base=0.0, z_foot=6.8, z_peak=10.0, n_ang=22, n_rad=8)))
    body = clip_flat_back(union_all(parts), z_min=0.0)
    body = apply_magnet_pocket(body, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground(body)


def c011_h05_curved_butterfly_sleeve_cuff() -> mf.Manifold:
    """Curved Gilded Gothic Butterfly-Arch Sleeve Cuff Bracelet contoured to adult wrist."""
    band_R = _c_ribbon([[0.0, 0.0], [20.0, 0.0], [40.0, 0.5], [54.0, 1.5]], [9.5, 8.6, 7.6, 5.8], prof_concave_fluted_band(2.0, 7.8, 8.0, 5.2), n_s=44, n_u=18)
    arch_R = _c_ribbon([[8.0, 8.0], [24.0, 22.0], [42.0, 14.0], [46.0, 0.0]], [3.0, 3.6, 3.2, 2.6], prof_baroque_keel(2.0, 8.4, sharpness=0.55), n_s=36, n_u=16)
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 14.0, 20.0, 20.0, 5.4, 5.4, z_base=2.0, z_skirt=5.4, z_valley=7.6, z_apex=11.4)
    pearls = mirror_x_union(make_domed_bead_mm(28.0, 0.0, 3.4, 3.4, z_base=2.0, z_foot=6.2, z_peak=9.2, n_ang=20, n_rad=7))
    flat = clip_flat_back(mirror_x_union(band_R + arch_R) + star + pearls, z_min=0.0)
    bridges = [(-34.0, 0.0, 12.0, 2.5, 10.0, "y"), (34.0, 0.0, 12.0, 2.5, 10.0, "y")]
    return apply_mw99_dome_wrap(flat, r_horiz=39.0, r_vert=None, bridges=bridges, max_edge_mm=2.1)


def c011_p01_halo_headband_clip() -> mf.Manifold:
    """Universal support-free headband-to-Ø3.0mm acrylic halo rod clip (shared_utility=True)."""
    return build_halo_headband_mount_clip(band_w_mm=12.0, band_thick_mm=2.8, rod_dia_mm=3.25, tilt_deg=14.0)


def c011_p02_discipline_cross_stud() -> mf.Manifold:
    """Golden Discipline Cross Garment Stud with faceted diamond core & flush stitch tunnel."""
    c_star = make_orthogonal_4pt_star_mm(0.0, 0.0, 13.0, 16.5, 16.5, 5.0, 5.0, z_base=0.0, z_skirt=2.4, z_valley=4.8, z_apex=7.4)
    bezel = make_beveled_diamond_bezel_mm(0.0, 0.0, 7.0, 8.8, 5.2, 6.6, 3.4, 4.4, z_base=0.0, z_skirt=2.2, z_ridge=6.8, z_groove=4.2)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 3.0, 3.8, z_base=3.0, z_girdle=5.6, z_apex=8.2)
    body = clip_flat_back(c_star + bezel + gem, z_min=0.0)
    body = apply_recessed_stitch_tunnel(body, cx=0.0, cy=0.0, bar_width=3.2, bar_thick=1.25, tunnel_w=2.4, tunnel_h=1.45, pocket_len=2.4, axis="x")
    return _ground(body)


def c011_p03_rosary_chain_link() -> mf.Manifold:
    """Pierced Gothic Diamond Rosary Chain Link with twin closed end jump-ring eyelets."""
    d_out = np.array([[0.0, -14.0], [9.5, 0.0], [0.0, 14.0], [-9.5, 0.0]], dtype=np.float64)
    frame = _beveled_frame_from_poly(d_out, ring_w=3.2, z_thick=5.2, bevel=0.75, name="rosary_link")
    eye_t = make_jump_ring_eyelet(0.0, 16.5, outer_r=4.2, hole_r=1.8, z_base=0.0, z_top=4.6, bevel=0.65)
    eye_b = make_jump_ring_eyelet(0.0, -16.5, outer_r=4.2, hole_r=1.8, z_base=0.0, z_top=4.6, bevel=0.65)
    pearls = mirror_x_union(make_domed_bead_mm(7.8, 0.0, 2.2, 2.2, z_base=0.0, z_foot=4.2, z_peak=6.0, n_ang=18, n_rad=6))
    return _ground(clip_flat_back(frame + eye_t + eye_b + pearls, z_min=0.0))


def c011_p04_discipline_rosary_drop() -> mf.Manifold:
    """Gothic Discipline Rosary Teardrop-Cross Pendant Drop with top bail."""
    cross = make_orthogonal_4pt_star_mm(0.0, 0.0, 14.0, 20.0, 26.0, 5.0, 5.0, z_base=0.0, z_skirt=2.4, z_valley=5.2, z_apex=8.2)
    ring = _closed_oval_ribbon(0.0, 1.0, 8.6, 8.6, 2.0, prof_baroque_keel(1.6, 6.2), n_pts=40, n_u=14)
    gem = make_faceted_diamond_gem_mm(0.0, 1.0, 4.0, 5.8, z_base=2.2, z_girdle=5.6, z_apex=8.8)
    bail = make_jump_ring_eyelet(0.0, 23.0, outer_r=4.6, hole_r=2.0, z_base=0.0, z_top=5.0, bevel=0.7)
    return _ground(clip_flat_back(cross + ring + gem + bail, z_min=0.0))


def c011_p05_nun_mantle_medallion() -> mf.Manifold:
    """Gilded Nun-Mantle Shoulder Medallion with gothic arch wreath & magnet + brooch bay."""
    ring = _closed_oval_ribbon(0.0, 0.0, 28.0, 22.0, 4.8, prof_concave_fluted_band(2.0, 8.2, 8.4, 5.6), n_pts=56, n_u=18)
    disc = _beveled_poly(np.column_stack([26.0 * np.cos(np.linspace(0, 2*math.pi, 36, endpoint=False)), 20.0 * np.sin(np.linspace(0, 2*math.pi, 36, endpoint=False))]), z_thick=6.4, bevel=0.9)
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 18.0, 15.0, 15.0, 6.0, 6.0, z_base=3.0, z_skirt=5.6, z_valley=7.6, z_apex=10.4)
    body = clip_flat_back(ring + disc + star, z_min=0.0)
    body = apply_brooch_pin_channel(body, cx=0.0, cy=0.0, length=26.0, width=5.4, depth=1.75)
    body = apply_magnet_pocket(body, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground(body)



# ===========================================================================
# 3. C012 — EDEN (Flame-Chaser — Signet of Gold)
# ===========================================================================
def c012_h01_treble_harp_chalice_tiara() -> mf.Manifold:
    """Curved Golden Treble-Harp & Wine-Chalice Opera Tiara wrapped onto adult head dome."""
    parts: list[mf.Manifold] = []
    # 1. Sweeping Baroque Golden Opera Brow Arch (-74..+74mm)
    brow_R = np.array([[0.0, -2.0], [20.0, -3.0], [42.0, -7.0], [62.0, -14.0], [76.0, -22.0]])
    parts.append(mirror_x_union(_c_ribbon(brow_R, [6.0, 5.4, 4.6, 3.6, 2.6], prof_concave_fluted_band(1.8, 7.2, 7.4, 4.8), n_s=48, n_u=18)))
    # Upper musical treble-scroll volute wave sweeping gracefully over temples
    vol_R = np.array([[14.0, 4.0], [28.0, 16.0], [44.0, 20.0], [56.0, 11.0], [52.0, -3.0], [40.0, -6.0]])
    parts.append(mirror_x_union(_c_ribbon(vol_R, [3.2, 3.6, 3.2, 2.8, 2.4, 2.2], prof_baroque_keel(1.6, 7.0, sharpness=0.45), n_s=44, n_u=18)))

    # 2. Central Golden Treble-Harp & Wine-Chalice Crest rising to Y=+54mm!
    # Swan-neck lyre horns framing an open goblet/harp window
    horn_R = np.array([[4.0, 1.0], [12.0, 10.0], [22.0, 26.0], [21.0, 42.0], [12.0, 52.0], [6.0, 47.0]])
    parts.append(mirror_x_union(_c_ribbon(horn_R, [3.6, 3.8, 3.6, 3.2, 2.8, 2.2], prof_baroque_keel(1.8, 8.2, sharpness=0.50), n_s=44, n_u=18)))
    # Top arched harp yoke bar connecting twin lyre tips
    yoke = _c_ribbon([[-14.0, 48.0], [0.0, 54.0], [14.0, 48.0]], [2.4, 3.2, 2.4], prof_baroque_keel(1.8, 7.4), n_s=28, n_u=16)
    parts.append(yoke)
    # 5 fine golden harp strings spanning the open lyre frame
    for sx in (-8.0, -4.0, 0.0, 4.0, 8.0):
        y_top = 51.0 - 0.06 * sx * sx
        parts.append(_beveled_bar_2d((sx, 4.0), (sx, y_top), width=1.8, z_thick=4.6, bevel=0.45))
    # Sculpted Wine-Chalice Cup base cradling a glowing crimson-gold faceted diamond!
    cup_pts = np.array([[-11.0, 14.0], [11.0, 14.0], [7.5, 4.0], [-7.5, 4.0]], dtype=np.float64)
    parts.append(_beveled_poly(cup_pts, z_thick=7.4, bevel=1.1, z_base=0.0))
    parts.append(make_beveled_diamond_bezel_mm(0.0, 14.0, 9.8, 12.6, 7.4, 9.8, 4.8, 6.8, z_base=0.0, z_skirt=2.2, z_ridge=8.6, z_groove=4.6))
    parts.append(make_faceted_diamond_gem_mm(0.0, 14.0, 4.2, 5.8, z_base=3.4, z_girdle=6.6, z_apex=10.6))
    # Crown star finial + opera pearl necklace studs along brow
    parts.append(make_orthogonal_4pt_star_mm(0.0, 56.0, 7.0, 11.5, 7.5, 2.8, 2.8, z_base=0.0, z_skirt=2.0, z_valley=5.0, z_apex=8.4))
    for bx, by in [(16.0, -2.5), (30.0, -4.5), (45.0, -8.5), (60.0, -13.5), (40.0, 18.0)]:
        parts.append(mirror_x_union(make_domed_bead_mm(bx, by, 3.0, 3.0, z_base=0.0, z_foot=5.4, z_peak=8.2, n_ang=22, n_rad=8)))

    flat = clip_flat_back(union_all(parts), z_min=0.0)
    bridges = [
        (0.0, -1.0, 10.4, 2.5, 11.0, "y"),
        (-44.0, -7.5, 10.4, 2.5, 10.0, "y"),
        (44.0, -7.5, 10.4, 2.5, 10.0, "y"),
    ]
    return apply_mw99_dome_wrap(flat, r_horiz=80.0, r_vert=125.0, bridges=bridges, max_edge_mm=2.2)


def c012_h02_musical_lyre_cloak_brooch() -> mf.Manifold:
    """Baroque Crimson-Gold Musical-Lyre Shoulder Cloak Brooch (flat Z=0, brooch + twin magnets)."""
    parts: list[mf.Manifold] = []
    # Sculpted sweeping baroque lyre frame (Y = -44..+48, X = ±40)
    lyre_R = np.array([
        [0.0, -38.0], [18.0, -34.0], [34.0, -18.0], [40.0, 6.0],
        [35.0, 32.0], [22.0, 46.0], [12.0, 42.0], [16.0, 31.0],
    ])
    parts.append(mirror_x_union(_c_ribbon(lyre_R, [5.0, 5.2, 5.4, 5.0, 4.4, 3.6, 3.0, 2.4], prof_concave_fluted_band(2.0, 8.2, 8.6, 5.4), n_s=64, n_u=20)))
    # Top curved sound-bar yoke + 5 fluted golden strings
    yoke = _c_ribbon([[-28.0, 34.0], [-14.0, 38.0], [0.0, 39.5], [14.0, 38.0], [28.0, 34.0]], [3.2, 3.6, 4.0, 3.6, 3.2], prof_baroque_keel(2.0, 8.0), n_s=40, n_u=18)
    parts.append(yoke)
    for sx in (-12.0, -6.0, 0.0, 6.0, 12.0):
        parts.append(_beveled_bar_2d((sx, -24.0), (sx, 38.0), width=2.2, z_thick=5.4, bevel=0.5))

    # Baroque crimson-gold soundbox shield at lower center + flanking acanthus wings
    box_pts = np.array([[-24.0, -14.0], [-18.0, -34.0], [0.0, -44.0], [18.0, -34.0], [24.0, -14.0], [16.0, -4.0], [-16.0, -4.0]], dtype=np.float64)
    parts.append(_beveled_poly(box_pts, z_thick=7.6, bevel=1.4, z_base=0.0))
    parts.append(mirror_x_union(_sculpted_feather((24.0, -24.0), 28.0, 11.5, -52.0, bend_mm=-4.0, z_foot=2.0, z_peak=7.6)))

    # Deep V-groove central Crimson Cabochon Bezel + faceted ruby stone + pearl rosettes
    parts.append(make_beveled_diamond_bezel_mm(0.0, -18.0, 15.0, 18.5, 11.5, 14.5, 8.2, 10.6, z_base=0.0, z_skirt=2.4, z_ridge=9.4, z_groove=4.8))
    parts.append(make_faceted_diamond_gem_mm(0.0, -18.0, 7.2, 9.6, z_base=3.8, z_girdle=7.0, z_apex=11.4))
    parts.append(make_radial_star_mm(0.0, 42.0, n_points=6, r_outer_even=12.0, r_outer_odd=7.5, r_valley=4.2, z_base=0.0, z_skirt=2.2, z_valley=5.0, z_apex=8.8))
    for px, py in [(36.0, 6.0), (26.0, -26.0), (14.0, 38.0)]:
        parts.append(mirror_x_union(make_domed_bead_mm(px, py, 3.6, 3.6, z_base=0.0, z_foot=6.2, z_peak=9.2, n_ang=24, n_rad=8)))

    # Bottom chain-tassel jump ring
    parts.append(make_jump_ring_eyelet(0.0, -47.5, outer_r=5.2, hole_r=2.3, z_base=0.0, z_top=4.8, bevel=0.75))

    body = clip_flat_back(union_all(parts), z_min=0.0)
    body = apply_brooch_pin_channel(body, cx=0.0, cy=-18.0, length=32.0, width=5.5, depth=1.8)
    body = apply_magnet_pocket(body, cx=-16.0, cy=-18.0, dia=8.2, depth=2.0)
    body = apply_magnet_pocket(body, cx=16.0, cy=-18.0, dia=8.2, depth=2.0)
    return _ground(body)


def c012_h03_curved_opera_wrist_fan_bracelet() -> mf.Manifold:
    """Curved Filigree Opera Wrist-Fan Bracelet contoured to adult wrist (r_horiz=39mm)."""
    parts: list[mf.Manifold] = []
    # Main sculpted wrist cuff band (-54..+54mm)
    band_R = np.array([[0.0, -6.0], [18.0, -5.5], [36.0, -4.0], [54.0, -1.5]])
    parts.append(mirror_x_union(_c_ribbon(band_R, [8.5, 7.6, 6.6, 5.2], prof_concave_fluted_band(2.0, 7.2, 7.4, 5.0), n_s=44, n_u=18)))
    # 7-rib Sculpted Baroque Opera Fan flaring dramatically upward from the wrist center!
    for ang_deg in (-54.0, -36.0, -18.0, 0.0, 18.0, 36.0, 54.0):
        L_f = 34.0 - 0.16 * abs(ang_deg)
        parts.append(_sculpted_feather((0.0, -4.0), L_f, 9.2, ang_deg, bend_mm=0.0, z_foot=2.0, z_peak=7.6, n_s=28, n_u=14))
    # Scalloped golden fan outer lace arch tying all 7 ribs into a grand openwork fan
    fan_arc = np.array([[-32.0, 14.0], [-20.0, 26.0], [0.0, 31.0], [20.0, 26.0], [32.0, 14.0]])
    parts.append(_c_ribbon(fan_arc, [2.8, 3.2, 3.6, 3.2, 2.8], prof_baroque_keel(1.8, 7.2, sharpness=0.5), n_s=48, n_u=18))
    # Central faceted ruby medallion + flanking pearls
    parts.append(make_beveled_diamond_bezel_mm(0.0, -4.0, 11.5, 13.5, 8.6, 10.2, 5.6, 6.8, z_base=0.0, z_skirt=2.2, z_ridge=8.8, z_groove=4.8))
    parts.append(make_faceted_diamond_gem_mm(0.0, -4.0, 4.8, 6.2, z_base=3.4, z_girdle=6.8, z_apex=10.6))
    for bx, by in [(22.0, -5.0), (38.0, -3.5), (19.0, 25.0)]:
        parts.append(mirror_x_union(make_domed_bead_mm(bx, by, 3.0, 3.0, z_base=0.0, z_foot=5.4, z_peak=8.2, n_ang=20, n_rad=7)))

    flat = clip_flat_back(union_all(parts), z_min=0.0)
    bridges = [
        (-34.0, -4.0, 12.0, 2.4, 9.5, "y"),
        (34.0, -4.0, 12.0, 2.4, 9.5, "y"),
    ]
    return apply_mw99_dome_wrap(flat, r_horiz=39.0, r_vert=None, bridges=bridges, max_edge_mm=2.0)


def c012_p01_music_note_hairpin() -> mf.Manifold:
    """Golden Beamed Music-Note Opera Hairpin (`symmetric=False`, flush hair-clip tunnel)."""
    parts = [
        # Sweeping golden staff bar
        _c_ribbon([[-30.0, -3.0], [-10.0, -1.0], [10.0, 1.0], [30.0, 3.0]], [4.2, 4.6, 4.6, 3.6], prof_baroque_keel(1.8, 6.4), n_s=36, n_u=16),
        # Twin angled eighth-note stems + upper music beam
        _beveled_bar_2d((-12.0, -6.0), (-8.0, 12.0), width=3.4, z_thick=6.2, bevel=0.6),
        _beveled_bar_2d((12.0, -4.0), (16.0, 14.0), width=3.4, z_thick=6.2, bevel=0.6),
        _beveled_bar_2d((-9.5, 11.5), (17.5, 13.8), width=4.6, z_thick=6.6, bevel=0.7),
        # Domed elliptical note heads
        make_domed_bead_mm(-16.0, -6.5, 6.8, 5.2, z_base=0.0, z_foot=4.6, z_peak=8.0, n_ang=28, n_rad=9),
        make_domed_bead_mm(8.0, -4.5, 6.8, 5.2, z_base=0.0, z_foot=4.6, z_peak=8.0, n_ang=28, n_rad=9),
        make_faceted_diamond_gem_mm(25.0, 2.5, 4.0, 4.0, z_base=1.8, z_girdle=5.2, z_apex=7.8),
    ]
    body = clip_flat_back(union_all(parts), z_min=0.0)
    body = _hair_clip_rear_cut(body, cx=0.0, cy=0.0, w=58.0, z_avail=6.2)
    return _ground(body)


def c012_p02_baroque_gown_clasp() -> mf.Manifold:
    """Baroque Opera Gown Clasp with scrolled gold shield + brooch bay & magnet pocket."""
    parts = [
        _closed_oval_ribbon(0.0, 0.0, 24.0, 17.0, 4.6, prof_concave_fluted_band(2.0, 7.8, 8.0, 5.4), n_pts=56, n_u=18),
        _beveled_poly(np.array([[-22.0, -12.0], [22.0, -12.0], [26.0, 0.0], [22.0, 12.0], [-22.0, 12.0], [-26.0, 0.0]]), z_thick=6.4, bevel=1.0),
        make_beveled_diamond_bezel_mm(0.0, 0.0, 12.5, 10.5, 9.2, 7.8, 6.0, 5.0, z_base=0.0, z_skirt=2.2, z_ridge=8.2, z_groove=4.6),
        make_faceted_diamond_gem_mm(0.0, 0.0, 5.2, 4.4, z_base=3.4, z_girdle=6.4, z_apex=9.6),
        mirror_x_union(make_domed_bead_mm(22.0, 0.0, 3.4, 3.4, z_base=0.0, z_foot=5.8, z_peak=8.4, n_ang=20, n_rad=7)),
    ]
    body = clip_flat_back(union_all(parts), z_min=0.0)
    body = apply_brooch_pin_channel(body, cx=0.0, cy=0.0, length=26.0, width=5.4, depth=1.7)
    body = apply_magnet_pocket(body, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground(body)



def c012_p03_pearled_chalice_drop() -> mf.Manifold:
    """Pearled Wine-Chalice Opera Drop Ornament with top jump-ring bail."""
    parts = [
        _c_ribbon([[0.0, -18.0], [0.0, -4.0], [0.0, 12.0]], [5.5, 3.2, 8.8], prof_baroque_keel(1.8, 6.8), n_s=28, n_u=16),
        make_domed_bead_mm(0.0, 8.0, 8.6, 7.6, z_base=0.0, z_foot=4.2, z_peak=8.0, n_ang=26, n_rad=9),
        make_domed_bead_mm(0.0, -14.0, 4.6, 4.6, z_base=0.0, z_foot=4.0, z_peak=7.2, n_ang=22, n_rad=8),
        mirror_x_union(make_domed_bead_mm(7.2, 11.5, 2.8, 2.8, z_base=0.0, z_foot=4.2, z_peak=6.6, n_ang=18, n_rad=6)),
        make_jump_ring_eyelet(0.0, 19.5, outer_r=4.4, hole_r=1.9, z_base=0.0, z_top=4.6, bevel=0.65),
    ]
    return _ground(clip_flat_back(union_all(parts), z_min=0.0))


def c012_h04_wine_vine_opera_belt_buckle() -> mf.Manifold:
    """Sculpted Openwork Baroque Wine-Vine & Chalice Opera Sash Cincher (zero rectangular slab!)."""
    # Pierced hourglass S-scroll golden filigree sash cincher (~132 x 58 mm — ergonomic 5.2 in!)
    s_top = _c_ribbon([[0.0, 18.0], [20.0, 25.0], [40.0, 18.0], [56.0, 21.0], [62.0, 0.0], [56.0, -21.0], [40.0, -18.0], [20.0, -25.0], [0.0, -18.0]],
                      [4.2, 4.6, 4.2, 4.4, 4.8, 4.4, 4.2, 4.6, 4.2], prof_concave_fluted_band(2.0, 8.8, 9.0, 5.8), n_s=64, n_u=18)
    sash_bar = _beveled_bar_2d((43.0, -18.0), (43.0, 18.0), width=5.6, z_thick=7.4, bevel=0.9)
    vine_stem = _beveled_bar_2d((16.0, 0.0), (45.0, 0.0), width=7.2, z_thick=6.2, bevel=0.8)
    # Sculpted wine-grape berry clusters nestled solidly onto the vine stem!
    grapes = union_all([
        make_domed_bead_mm(gx, gy, 4.4, 4.4, z_base=0.0, z_foot=6.4, z_peak=10.2, n_ang=22, n_rad=8)
        for gx, gy in [(25.0, 5.5), (32.0, 0.0), (25.0, -5.5), (19.0, 0.0), (38.0, 4.0), (38.0, -4.0)]
    ])
    core = make_domed_bead_mm(0.0, 0.0, 22.0, 22.0, z_base=0.0, z_foot=4.8, z_peak=8.2, n_ang=32, n_rad=8)
    bezel = make_beveled_diamond_bezel_mm(0.0, 0.0, 14.5, 20.0, 11.0, 15.5, 7.4, 11.0, z_base=0.0, z_skirt=3.2, z_ridge=10.6, z_groove=6.0)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.4, 9.6, z_base=5.0, z_girdle=8.6, z_apex=12.6)
    body = clip_flat_back(mirror_x_union(s_top + sash_bar + vine_stem + grapes) + core + bezel + gem, z_min=0.0)
    body = apply_brooch_pin_channel(body, cx=0.0, cy=0.0, length=28.0, width=5.4, depth=1.8)
    body = apply_magnet_pocket(body, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground(body)



def c012_p04_treble_clef_sleeve_medallion() -> mf.Manifold:
    """Golden Treble-Scroll Opera Sleeve Medallion with brooch bay & magnet pocket."""
    ring = build_halo_ring_element(18.0, 24.0, z_thick=7.6, bevel=0.95, n_seg=56)
    core = mf.Manifold.cylinder(5.8, 20.0, 20.0, circular_segments=44)
    clef = _c_ribbon([[0.0, -16.0], [8.0, -8.0], [-6.0, 4.0], [5.0, 16.0], [-2.0, 22.0]], [3.2, 3.8, 4.0, 3.4, 2.2], prof_baroque_keel(4.2, 9.4, sharpness=0.5), n_s=40, n_u=16)
    body = clip_flat_back(ring + core + clef, z_min=0.0)
    body = apply_brooch_pin_channel(body, cx=0.0, cy=0.0, length=26.0, width=5.4, depth=1.75)
    body = apply_magnet_pocket(body, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground(body)

def c013_h01_serpent_ouroboros_crown() -> mf.Manifold:
    """
    Iconic Mobius 5-Spire Jagged Serpent-Ouroboros Crown Headband Crest (curved dome wrap).
    Towering razor-faceted center & twin viper-fang spires rising from braided serpent bands!
    """
    parts: list[mf.Manifold] = []
    # 1. Twin braided ouroboros brow bands (-72..+72mm)
    b1_R = np.array([[0.0, 0.0], [20.0, -1.5], [44.0, -6.5], [66.0, -15.0], [74.0, -20.0]])
    b2_R = np.array([[0.0, -7.5], [22.0, -9.0], [45.0, -13.0], [66.0, -19.5], [74.0, -23.0]])
    parts.append(mirror_x_union(_c_ribbon(b1_R, [5.4, 5.0, 4.4, 3.6, 2.6], prof_baroque_keel(1.8, 7.6, sharpness=0.60), n_s=48, n_u=18)))
    parts.append(mirror_x_union(_c_ribbon(b2_R, [4.0, 3.8, 3.4, 2.8, 2.2], prof_baroque_keel(1.8, 6.4, sharpness=0.50), n_s=48, n_u=16)))

    # 2. Five iconic towering Mobius Serpent Spires!
    # Center towering king-cobra spire (Y = -4..+74mm)
    c_spire = _c_ribbon([[0.0, -4.0], [0.0, 22.0], [0.0, 50.0], [0.0, 74.0]], [10.5, 8.2, 4.6, 1.1], prof_baroque_keel(2.0, 9.6, sharpness=0.78), n_s=44, n_u=20)
    parts.append(c_spire)
    # Inner flanking curved viper-fang spires (X=±24..±32, Y=0..+56mm)
    s1_R = _c_ribbon([[20.0, -4.0], [26.0, 18.0], [31.0, 40.0], [27.0, 58.0]], [7.4, 6.2, 3.8, 1.0], prof_baroque_keel(1.8, 8.6, sharpness=0.75), n_s=40, n_u=18)
    # Outer swept serpent-ear blades (X=±44..±62, Y=-8..+38mm)
    s2_R = _c_ribbon([[42.0, -9.0], [52.0, 8.0], [60.0, 26.0], [58.0, 40.0]], [6.2, 5.2, 3.2, 1.0], prof_baroque_keel(1.8, 7.8, sharpness=0.72), n_s=36, n_u=18)
    parts.append(mirror_x_union(s1_R + s2_R))
    # Pierced golden serpent-rib arch struts connecting center spire to flanking spires
    rib_R = _c_ribbon([[6.0, 26.0], [16.0, 18.0], [24.0, 24.0], [36.0, 12.0], [48.0, 14.0]], [2.4, 2.8, 2.6, 2.4, 2.0], prof_baroque_keel(1.6, 6.4), n_s=36, n_u=16)
    parts.append(mirror_x_union(rib_R))

    # 3. Iconic Emerald Diamond Serpent-Eye Bezels on center & inner spires!
    parts.append(make_beveled_diamond_bezel_mm(0.0, 16.0, 8.8, 15.0, 6.4, 11.4, 4.0, 7.4, z_base=0.0, z_skirt=2.4, z_ridge=9.6, z_groove=5.0))
    parts.append(make_faceted_diamond_gem_mm(0.0, 16.0, 3.6, 6.8, z_base=3.8, z_girdle=7.4, z_apex=11.6))
    parts.append(mirror_x_union(make_faceted_diamond_gem_mm(25.5, 16.0, 3.6, 6.2, z_base=2.4, z_girdle=6.4, z_apex=9.8, rot_deg=-10.0)))
    parts.append(mirror_x_union(make_domed_bead_mm(49.0, 4.0, 3.0, 4.2, z_base=0.0, z_foot=5.4, z_peak=8.2, n_ang=20, n_rad=7)))

    flat = clip_flat_back(union_all(parts), z_min=0.0)
    bridges = [
        (0.0, -4.0, 10.4, 2.5, 11.0, "y"),
        (-42.0, -9.5, 10.4, 2.5, 10.0, "y"),
        (42.0, -9.5, 10.4, 2.5, 10.0, "y"),
    ]
    return apply_mw99_dome_wrap(flat, r_horiz=80.0, r_vert=135.0, bridges=bridges, max_edge_mm=2.2)


def c013_h02_infinity_serpent_medallion() -> mf.Manifold:
    """Pierced Infinity-Serpent (∞) Emerald Chest Medallion with coiled scale ribs & kite gem."""
    parts: list[mf.Manifold] = []
    # Continuous parametric Figure-8 Lemniscate of Bernoulli (∞) sculpted as a sinuous serpent!
    t = np.linspace(0.0, 2.0 * math.pi, 96, endpoint=False)
    a = 52.0
    denom = 1.0 + np.sin(t) ** 2
    cx_l = a * np.cos(t) / denom
    cy_l = a * np.sin(t) * np.cos(t) / denom * 1.18
    # Split into right & left open C^2 serpent loops with overlapping central knot!
    t_R = np.linspace(-0.48 * math.pi, 0.48 * math.pi, 48)
    dR = 1.0 + np.sin(t_R) ** 2
    pts_R = np.column_stack([a * np.cos(t_R) / dR, a * np.sin(t_R) * np.cos(t_R) / dR * 1.25])
    hw_R = 4.6 + 1.8 * np.cos(t_R)
    serp_R = _c_ribbon(pts_R, hw_R, prof_concave_fluted_band(2.0, 8.2, 8.6, 5.4), n_s=64, n_u=20, name="inf_R")
    parts.append(mirror_x_union(serp_R))

    # Flanking sharp serpent tail/fang spikes shooting outward from ±X apexes
    parts.append(mirror_x_union(_faceted_radial_spike(44.0, 62.0, 0.0, base_half_w=5.5, z_thick=6.2, z_peak=8.4)))
    # Top & bottom diamond scale crests framing the central infinity crossover
    parts.append(make_orthogonal_4pt_star_mm(0.0, 0.0, 18.0, 32.0, 32.0, 7.5, 7.5, z_base=0.0, z_skirt=2.4, z_valley=5.8, z_apex=9.2))
    # Serpent dorsal scale beads running around both infinity loops!
    for tk in np.linspace(-0.36 * math.pi, 0.36 * math.pi, 7):
        dk = 1.0 + math.sin(tk) ** 2
        bx = a * math.cos(tk) / dk
        by = a * math.sin(tk) * math.cos(tk) / dk * 1.25
        parts.append(mirror_x_union(make_domed_bead_mm(bx, by, 2.8, 2.8, z_base=0.0, z_foot=6.4, z_peak=9.2, n_ang=20, n_rad=7)))

    # Deep V-groove central Emerald Kite Bezel + sharp 4-facet emerald stone
    parts.append(make_beveled_diamond_bezel_mm(0.0, 0.0, 14.5, 19.5, 11.2, 15.2, 7.8, 11.0, z_base=0.0, z_skirt=2.4, z_ridge=9.6, z_groove=5.0))
    parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 6.8, 9.8, z_base=3.8, z_girdle=7.2, z_apex=11.6))

    body = clip_flat_back(union_all(parts), z_min=0.0)
    body = apply_brooch_pin_channel(body, cx=0.0, cy=0.0, length=32.0, width=5.5, depth=1.8)
    body = apply_magnet_pocket(body, cx=0.0, cy=-17.0, dia=8.2, depth=2.0)
    body = apply_magnet_pocket(body, cx=0.0, cy=17.0, dia=8.2, depth=2.0)
    return _ground(body)


def c013_h03_curved_vertebral_choker_clasp() -> mf.Manifold:
    """Curved Bio-Lab Vertebral Serpent Choker Clasp contoured for adult neck (r_horiz=66mm)."""
    parts: list[mf.Manifold] = []
    # Main sinuous twin-spine choker band (-58..+58mm)
    spine_R = np.array([[0.0, 0.0], [18.0, 1.0], [38.0, 2.5], [58.0, 4.0]])
    parts.append(mirror_x_union(_c_ribbon(spine_R, [7.2, 6.2, 5.2, 4.2], prof_concave_fluted_band(2.0, 7.0, 7.0, 4.8), n_s=44, n_u=18)))
    # 5 stepped bio-mechanical snake-vertebra chevron armor plates along the choker!
    for vx, vy, sc in [(0.0, 0.0, 1.15), (20.0, 1.2, 0.92), (39.0, 2.5, 0.78)]:
        v_pts = np.array([
            [vx - 8.5 * sc, vy - 11.0 * sc], [vx, vy - 16.5 * sc], [vx + 8.5 * sc, vy - 11.0 * sc],
            [vx + 9.5 * sc, vy + 7.5 * sc], [vx, vy + 12.5 * sc], [vx - 9.5 * sc, vy + 7.5 * sc],
        ], dtype=np.float64)
        pl = _beveled_poly(v_pts, z_thick=7.4 + 0.6 * sc, bevel=1.4, z_base=0.0, center_peak_add=0.8)
        parts.append(pl if vx == 0.0 else mirror_x_union(pl))
    # Central venomous emerald triangular eye-stone + flanking fangs
    parts.append(make_beveled_diamond_bezel_mm(0.0, -1.0, 9.5, 13.0, 7.0, 9.8, 4.4, 6.6, z_base=0.0, z_skirt=2.4, z_ridge=9.2, z_groove=5.0))
    parts.append(make_faceted_diamond_gem_mm(0.0, -1.0, 3.8, 5.8, z_base=3.8, z_girdle=7.0, z_apex=10.8))
    parts.append(mirror_x_union(_sculpted_feather((10.0, -8.0), 18.0, 6.4, -145.0, bend_mm=2.5, z_foot=1.8, z_peak=6.8)))

    flat = clip_flat_back(union_all(parts), z_min=0.0)
    bridges = [
        (-38.0, 2.5, 12.0, 2.4, 9.5, "y"),
        (38.0, 2.5, 12.0, 2.4, 9.5, "y"),
    ]
    return apply_mw99_dome_wrap(flat, r_horiz=66.0, r_vert=None, bridges=bridges, max_edge_mm=2.1)


def c013_p01_snake_fang_hairclip() -> mf.Manifold:
    """Crossed Viper Snake-Fang Hairclip with faceted emerald gem & flush hair-clip tunnel."""
    fang_R = _c_ribbon([[0.0, 0.0], [14.0, 3.0], [28.0, 1.5], [34.0, -5.5]], [5.4, 4.8, 3.0, 1.0], prof_baroque_keel(1.8, 7.2, sharpness=0.72), n_s=32, n_u=16)
    bar = _chamfered_box(36.0, 11.5, 5.6, bevel=0.8)
    gem = make_faceted_diamond_gem_mm(0.0, 0.5, 6.2, 8.0, z_base=1.8, z_girdle=5.6, z_apex=8.6)
    body = clip_flat_back(mirror_x_union(fang_R) + bar + gem, z_min=0.0)
    body = _hair_clip_rear_cut(body, cx=0.0, cy=0.0, w=62.0, z_avail=5.8)
    return _ground(body)


def c013_p02_infinity_belt_buckle() -> mf.Manifold:
    """Infinity-Loop Serpent Belt Buckle with dual beveled 24mm webbing slots & magnet pocket."""
    base = _buckle_frame_with_slots(74.0, 44.0, 8.2, slot_w=7.5, slot_h=25.0, slot_x_off=23.5, corner_cut=8.0, bevel=1.1)
    # Sculpted raised ∞ infinity loop across center crossbar
    t_R = np.linspace(-0.46 * math.pi, 0.46 * math.pi, 32)
    dR = 1.0 + np.sin(t_R) ** 2
    pts_R = np.column_stack([26.0 * np.cos(t_R) / dR, 26.0 * np.sin(t_R) * np.cos(t_R) / dR * 1.2])
    inf_R = _c_ribbon(pts_R, 2.8, prof_baroque_keel(5.0, 9.4, sharpness=0.55), n_s=36, n_u=14, z_base=4.0)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.8, 8.2, z_base=5.0, z_girdle=8.0, z_apex=10.6)
    body = clip_flat_back(base + mirror_x_union(inf_R) + gem, z_min=0.0)
    body = apply_magnet_pocket(body, cx=0.0, cy=0.0, dia=6.2, depth=2.0)
    return _ground(body)


def c013_p03_serpent_cuff_ring() -> mf.Manifold:
    """Coiled Serpent Cuff Plaque with sculpted scale ribs & twin recessed stitch tunnels."""
    base = _chamfered_box(54.0, 34.0, 6.2, bevel=1.1)
    coil_R = _c_ribbon([[0.0, 8.0], [14.0, 11.0], [25.0, 3.0], [22.0, -9.0], [8.0, -11.0]], [3.2, 3.6, 3.4, 3.0, 2.6], prof_baroque_keel(4.2, 8.2, sharpness=0.60), n_s=36, n_u=16, z_base=3.0)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.2, 9.2, z_base=4.0, z_girdle=7.0, z_apex=9.8)
    body = clip_flat_back(base + mirror_x_union(coil_R) + gem, z_min=0.0)
    body = apply_recessed_stitch_tunnel(body, cx=-15.0, cy=0.0, bar_width=3.2, bar_thick=1.25, tunnel_w=2.4, tunnel_h=1.45, pocket_len=2.4, axis="y")
    body = apply_recessed_stitch_tunnel(body, cx=15.0, cy=0.0, bar_width=3.2, bar_thick=1.25, tunnel_w=2.4, tunnel_h=1.45, pocket_len=2.4, axis="y")
    return _ground(body)


def c013_h04_curved_serpent_scale_bracer() -> mf.Manifold:
    """Curved Pierced Openwork Twin-Serpent Coiled Forearm Cuff (`~112 x 68 x 46 mm`)."""
    # Pierced coiled twin-serpent helix cuff with dramatic open diamond windows & protruding fang flares!
    coil1 = _c_ribbon([[0.0, 26.0], [22.0, 18.0], [42.0, 28.0], [60.0, 12.0], [56.0, -14.0], [36.0, -26.0], [16.0, -14.0], [0.0, -26.0]],
                      [4.6, 5.0, 4.6, 4.8, 4.6, 4.8, 4.4, 4.6], prof_concave_fluted_band(2.0, 8.4, 8.6, 5.4), n_s=64, n_u=18)
    spine = _beveled_bar_2d((-56.0, 0.0), (56.0, 0.0), width=11.0, z_thick=6.2, bevel=0.9)
    fangs = mirror_x_union(_c_ribbon([[12.0, 16.0], [30.0, 34.0], [46.0, 42.0]], [4.0, 4.2, 1.2], prof_baroque_keel(2.0, 9.2, sharpness=0.78), n_s=28, n_u=14))
    bezel = make_beveled_diamond_bezel_mm(0.0, 0.0, 14.0, 22.0, 10.4, 16.8, 6.8, 11.4, z_base=0.0, z_skirt=3.0, z_ridge=10.8, z_groove=5.8)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.8, 10.0, z_base=4.8, z_girdle=8.6, z_apex=12.8)
    flat = clip_flat_back(mirror_x_union(coil1) + spine + fangs + bezel + gem, z_min=0.0)
    bridges = [(-38.0, 0.0, 12.0, 2.6, 10.5, "y"), (38.0, 0.0, 12.0, 2.6, 10.5, "y")]
    return apply_mw99_dome_wrap(flat, r_horiz=43.0, r_vert=None, bridges=bridges, max_edge_mm=2.2)


def c013_p04_ouroboros_collar_clasp() -> mf.Manifold:
    """Ouroboros Bio-Lab Collar Clasp with twin fang wings & magnet + stitch mount."""
    base = _beveled_poly(np.array([[-26.0, -14.0], [26.0, -14.0], [30.0, 0.0], [26.0, 14.0], [-26.0, 14.0], [-30.0, 0.0]]), z_thick=6.6, bevel=1.1)
    fang = mirror_x_union(_c_ribbon([[4.0, 0.0], [18.0, 9.0], [27.0, -2.0]], [3.2, 3.6, 1.4], prof_baroque_keel(4.2, 8.8, sharpness=0.72), n_s=24, n_u=14))
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.6, 9.4, z_base=4.0, z_girdle=7.2, z_apex=10.2)
    body = clip_flat_back(base + fang + gem, z_min=0.0)
    body = apply_magnet_pocket(body, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    body = apply_recessed_stitch_tunnel(body, cx=-16.0, cy=0.0, bar_width=3.0, bar_thick=1.25, tunnel_w=2.2, tunnel_h=1.4, pocket_len=2.2, axis="y")
    body = apply_recessed_stitch_tunnel(body, cx=16.0, cy=0.0, bar_width=3.0, bar_thick=1.25, tunnel_w=2.2, tunnel_h=1.4, pocket_len=2.2, axis="y")
    return _ground(body)


# ===========================================================================
# 5. C014 — VILL-V (Flame-Chaser — Signet of Helix)
# ===========================================================================
def c014_h01_steampunk_goggle_gear_crest() -> mf.Manifold:
    """
    Curved Steampunk Top-Hat Clockwork Gear-and-Goggle Crest (`symmetric=False` meshed gear train!).
    Twin open riveted brass goggle lenses + 3 meshed toothed spur gears + Victorian top-hat brow scroll!
    """
    parts: list[mf.Manifold] = []
    # 1. Curved Steampunk Leather-and-Brass Top-Hat Brow Strap Base (-78..+78mm)
    strap_L = _chamfered_box(38.0, 16.0, 5.4, bevel=0.9, cx=-62.0, cy=-6.0, z0=0.0)
    strap_R = _chamfered_box(38.0, 16.0, 5.4, bevel=0.9, cx=62.0, cy=-6.0, z0=0.0)
    bridge = _chamfered_box(28.0, 14.0, 6.8, bevel=1.0, cx=0.0, cy=-4.0, z0=0.0)
    bridge_bar = _beveled_bar_2d((-34.0, -4.0), (34.0, -4.0), width=7.5, z_thick=7.4, bevel=0.9)
    parts.extend([strap_L, strap_R, bridge, bridge_bar])

    # 2. Twin Open Riveted Brass Steampunk Goggle Lens Barrels (X = ±33mm, Y = -4mm)
    for sx in (-1.0, 1.0):
        gx, gy = sx * 33.0, -4.0
        # Stepped turned circular brass goggle bezel (OPEN center window!)
        g_ring = build_halo_ring_element(15.5, 24.5, z_thick=9.6, bevel=1.3, n_seg=64).translate([gx, gy, 0.0])
        g_lip = build_halo_ring_element(14.5, 18.0, z_thick=11.0, bevel=0.85, n_seg=64).translate([gx, gy, 0.0])
        parts.extend([g_ring, g_lip])
        # 8 micro socket-head brass rivets around each goggle perimeter
        for k in range(8):
            a = math.radians(k * 45.0 + 22.5)
            parts.append(_hex_bolt_boss(gx + 21.0 * math.cos(a), gy + 21.0 * math.sin(a), 1.9, 6.0, 10.6))
        # Flanking strap-lug buckle rivets
        parts.append(_hex_bolt_boss(sx * 64.0, -2.0, 2.4, 3.0, 6.8))
        parts.append(_hex_bolt_boss(sx * 64.0, -10.0, 2.4, 3.0, 6.8))

    # 3. THREE MESHED TOOTHED INVOLUTE SPUR GEARS crowning the goggles!
    # Master 16-tooth gear (upper right), 12-tooth center-top drive gear, 10-tooth escapement gear (upper left)
    parts.append(_sculpted_spur_gear(22.0, 26.0, n_teeth=16, r_root=16.5, r_tip=20.2, r_hub=6.2, r_rim_in=12.4, n_spokes=6, z_base=0.0, z_top=8.2, bevel=0.6, rot_deg=11.0))
    parts.append(_sculpted_spur_gear(-10.0, 32.0, n_teeth=12, r_root=12.5, r_tip=15.8, r_hub=5.0, r_rim_in=8.8, n_spokes=5, z_base=0.0, z_top=8.8, bevel=0.6, rot_deg=4.0))
    parts.append(_sculpted_spur_gear(-34.0, 24.0, n_teeth=10, r_root=10.5, r_tip=13.5, r_hub=4.4, r_rim_in=7.2, n_spokes=4, z_base=0.0, z_top=7.6, bevel=0.55, rot_deg=18.0))
    # Structural Victorian brass filigree crest bridge tying all 3 gears solidly to the goggle barrels
    crest_bar = _c_ribbon([[-44.0, 12.0], [-22.0, 22.0], [0.0, 26.0], [22.0, 22.0], [44.0, 12.0]], [3.8, 4.4, 4.8, 4.4, 3.8], prof_baroque_keel(1.8, 6.8), n_s=48, n_u=18)
    parts.append(crest_bar)
    # Central faceted Helix diamond on nose bridge
    parts.append(make_faceted_diamond_gem_mm(0.0, -4.0, 5.2, 7.6, z_base=4.2, z_girdle=7.6, z_apex=10.6))

    flat = clip_flat_back(union_all(parts), z_min=0.0)
    bridges = [
        (0.0, -4.0, 10.4, 2.5, 11.0, "y"),
        (-62.0, -6.0, 10.4, 2.5, 11.0, "y"),
        (62.0, -6.0, 10.4, 2.5, 11.0, "y"),
    ]
    return apply_mw99_dome_wrap(flat, r_horiz=86.0, r_vert=150.0, bridges=bridges, max_edge_mm=2.2)


def c014_h02_helix_pocket_watch_key_brooch() -> mf.Manifold:
    """Mechanical Helix Pocket-Watch & Double-Helix Wind-Up Spring-Key Chest Brooch."""
    parts: list[mf.Manifold] = []
    # 1. Core ornate exposed-gear mechanical pocket watch dial (shifted slightly down to Y=-10)
    watch = make_pocket_watch_or_clock_dial(dia_mm=64.0, z_thick=9.8, style="roman_gear", include_hands=True, with_top_bail=False, mount="none").translate([0.0, -10.0, 0.0])
    parts.append(watch)

    # 2. Towering Sculpted Double-Helix Steampunk Wind-Up Key Bow rising from Y=+16..+56mm!
    stem = _chamfered_box(11.0, 24.0, 7.4, bevel=1.1, cx=0.0, cy=28.0, z0=0.0)
    parts.append(stem)
    # Twin interlocking C^2 Helix key-bow wings left & right!
    bow_R = np.array([[0.0, 24.0], [16.0, 26.0], [28.0, 38.0], [22.0, 52.0], [8.0, 54.0], [0.0, 44.0]])
    parts.append(mirror_x_union(_c_ribbon(bow_R, [3.6, 3.8, 4.0, 3.8, 3.4, 3.0], prof_concave_fluted_band(1.8, 8.2, 8.4, 5.4), n_s=48, n_u=18)))
    # Top diamond crown key-pinion + hex rivet
    parts.append(make_faceted_diamond_gem_mm(0.0, 40.0, 5.2, 7.6, z_base=3.0, z_girdle=7.0, z_apex=10.6))

    # 3. Flanking meshed steampunk escapement spur gears peeking out from lower sides of the watch!
    parts.append(_sculpted_spur_gear(-34.0, -24.0, n_teeth=12, r_root=11.0, r_tip=14.0, r_hub=4.2, r_rim_in=7.6, n_spokes=4, z_base=0.0, z_top=7.0, bevel=0.55, rot_deg=15.0))
    parts.append(_sculpted_spur_gear(34.0, -24.0, n_teeth=10, r_root=9.5, r_tip=12.4, r_hub=3.8, r_rim_in=6.5, n_spokes=4, z_base=0.0, z_top=7.0, bevel=0.55, rot_deg=0.0))
    # Bottom fob chain bail
    parts.append(make_jump_ring_eyelet(0.0, -45.5, outer_r=5.2, hole_r=2.3, z_base=0.0, z_top=5.2, bevel=0.75))

    body = clip_flat_back(union_all(parts), z_min=0.0)
    body = apply_brooch_pin_channel(body, cx=0.0, cy=-10.0, length=28.0, width=5.5, depth=1.8)
    body = apply_magnet_pocket(body, cx=-15.0, cy=-10.0, dia=8.2, depth=2.0)
    body = apply_magnet_pocket(body, cx=15.0, cy=-10.0, dia=8.2, depth=2.0)
    return _ground(body)


def c014_h03_curved_steampunk_knuckle_cuff() -> mf.Manifold:
    """Curved Pierced-Brass Articulated Steampunk Knuckle-Gauntlet Cuff (`~114 x 86 x 45 mm`)."""
    parts: list[mf.Manifold] = []
    # Arched steampunk knuckle-guard yoke + forked wrist strap rails (open mechanical skeleton look!)
    knuckle_arch = _c_ribbon([[-58.0, 14.0], [-30.0, 38.0], [0.0, 44.0], [30.0, 38.0], [58.0, 14.0]], [5.5, 7.2, 8.2, 7.2, 5.5], prof_concave_fluted_band(2.0, 8.8, 9.2, 5.8), n_s=52, n_u=18)
    wrist_rail = _c_ribbon([[-62.0, -14.0], [-28.0, -28.0], [0.0, -24.0], [28.0, -28.0], [62.0, -14.0]], [5.2, 6.4, 7.0, 6.4, 5.2], prof_concave_fluted_band(2.0, 8.0, 8.2, 5.4), n_s=52, n_u=18)
    parts.extend([knuckle_arch, wrist_rail])
    # Twin side hydraulic strut bars + central bolted piston bridge
    parts.append(_chamfered_box(18.0, 68.0, 8.4, bevel=1.3, cx=0.0, cy=8.0, z0=0.0))
    parts.append(mirror_x_union(_beveled_bar_2d((44.0, -24.0), (44.0, 26.0), width=11.0, z_thick=7.0, bevel=1.0)))
    # Three large meshed brass spur gears bridging the open gauntlet frame!
    parts.append(_sculpted_spur_gear(0.0, 8.0, n_teeth=14, r_root=15.0, r_tip=18.5, r_hub=6.0, r_rim_in=11.0, n_spokes=6, z_base=3.0, z_top=10.6, bevel=0.55, rot_deg=12.0))
    parts.append(mirror_x_union(_sculpted_spur_gear(28.0, 6.0, n_teeth=10, r_root=10.0, r_tip=12.8, r_hub=4.2, r_rim_in=6.8, n_spokes=4, z_base=2.0, z_top=9.6, bevel=0.5, rot_deg=0.0)))
    for bx, by in [(44.0, 22.0), (44.0, -20.0), (54.0, 14.0), (54.0, -14.0)]:
        parts.append(mirror_x_union(_hex_bolt_boss(bx, by, 2.5, 4.5, 9.6)))

    flat = clip_flat_back(union_all(parts), z_min=0.0)
    bridges = [
        (-44.0, 0.0, 12.0, 2.5, 11.0, "y"),
        (44.0, 0.0, 12.0, 2.5, 11.0, "y"),
    ]
    return apply_mw99_dome_wrap(flat, r_horiz=44.0, r_vert=None, bridges=bridges, max_edge_mm=2.2)


def c014_p01_clockwork_gear_button() -> mf.Manifold:
    """12-Tooth Steampunk Brass Clockwork Gear Coat Button with recessed Z=0 stitch tunnel."""
    g = _sculpted_spur_gear(0.0, 0.0, n_teeth=12, r_root=11.0, r_tip=14.2, r_hub=5.8, r_rim_in=8.0, n_spokes=4, z_base=0.0, z_top=6.6, bevel=0.6)
    back = mf.Manifold.cylinder(3.8, 10.6, 10.6, circular_segments=36)
    body = clip_flat_back(g + back, z_min=0.0)
    body = apply_recessed_stitch_tunnel(body, cx=0.0, cy=0.0, bar_width=3.2, bar_thick=1.25, tunnel_w=2.4, tunnel_h=1.45, pocket_len=2.4, axis="x")
    return _ground(body)


def c014_p02_hex_brass_rivet_stud() -> mf.Manifold:
    """Steampunk Hex-Flange Brass Rivet Stud with domed cap & flush stitch tunnel."""
    ang = np.linspace(0.0, 2.0 * math.pi, 6, endpoint=False)
    hx = np.column_stack([11.2 * np.cos(ang), 11.2 * np.sin(ang)])
    flange = _beveled_poly(hx, z_thick=5.4, bevel=1.0, z_base=0.0)
    dome = make_domed_bead_mm(0.0, 0.0, 6.8, 6.8, z_base=2.5, z_foot=5.0, z_peak=8.2, n_ang=28, n_rad=9)
    body = clip_flat_back(flange + dome, z_min=0.0)
    body = apply_recessed_stitch_tunnel(body, cx=0.0, cy=0.0, bar_width=3.0, bar_thick=1.2, tunnel_w=2.2, tunnel_h=1.35, pocket_len=2.2, axis="x")
    return _ground(body)


def c014_p03_mechanical_strap_buckle() -> mf.Manifold:
    """Steampunk Twin-Gear Mechanical Strap Buckle with dual beveled 24mm webbing slots."""
    base = _buckle_frame_with_slots(76.0, 46.0, 8.2, slot_w=7.6, slot_h=25.0, slot_x_off=23.5, corner_cut=6.0, bevel=1.1)
    gL = _sculpted_spur_gear(-10.0, 0.0, n_teeth=10, r_root=8.2, r_tip=10.6, r_hub=3.6, r_rim_in=5.6, n_spokes=4, z_base=4.5, z_top=9.6, bevel=0.45, rot_deg=18.0)
    gR = _sculpted_spur_gear(10.0, 0.0, n_teeth=10, r_root=8.2, r_tip=10.6, r_hub=3.6, r_rim_in=5.6, n_spokes=4, z_base=4.5, z_top=9.6, bevel=0.45, rot_deg=0.0)
    bolts = union_all([_hex_bolt_boss(sx * 32.0, sy * 16.0, 2.0, 5.0, 9.2) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])
    return _ground(clip_flat_back(base + gL + gR + bolts, z_min=0.0))


def c014_h04_double_helix_corset_buckle() -> mf.Manifold:
    """Openwork Steampunk Triple-Gear Escapement Corset Buckle (zero rectangular slab!)."""
    # Giant central spoked brass gear flanked by two meshed satellite gears + curved brass stirrup loops!
    gC = _sculpted_spur_gear(0.0, 0.0, n_teeth=18, r_root=31.0, r_tip=36.5, r_hub=10.5, r_rim_in=23.0, n_spokes=6, z_base=0.0, z_top=9.6, bevel=0.8, rot_deg=10.0)
    core_hub = mf.Manifold.cylinder(6.4, 15.0, 15.0, circular_segments=36)
    gL = _sculpted_spur_gear(-42.0, 12.0, n_teeth=12, r_root=16.5, r_tip=20.2, r_hub=6.0, r_rim_in=11.5, n_spokes=5, z_base=0.0, z_top=8.4, bevel=0.65, rot_deg=0.0)
    gR = _sculpted_spur_gear(42.0, -12.0, n_teeth=12, r_root=16.5, r_tip=20.2, r_hub=6.0, r_rim_in=11.5, n_spokes=5, z_base=0.0, z_top=8.4, bevel=0.65, rot_deg=15.0)
    # Curved tubular brass leather-strap stirrups embracing outer flanks (±52..±62mm)
    stirrup_R = _c_ribbon([[34.0, 18.0], [50.0, 21.0], [61.0, 6.0], [61.0, -18.0], [49.0, -27.0], [34.0, -23.0]], [3.8, 4.2, 4.4, 4.4, 4.2, 3.8], prof_baroque_keel(2.0, 8.4), n_s=44, n_u=16)
    stirrup_L = stirrup_R.mirror([1.0, 0.0, 0.0]).mirror([0.0, 1.0, 0.0])
    # Diagonal escapement bridge arm tying all 3 gear hubs together cleanly
    arm = _beveled_bar_2d((-42.0, 12.0), (42.0, -12.0), width=9.6, z_thick=9.8, bevel=1.0)
    body = clip_flat_back(gC + core_hub + gL + gR + stirrup_R + stirrup_L + arm, z_min=0.0)
    body = apply_magnet_pocket(body, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground(body)



def c014_p04_brass_escapement_lapel_pin() -> mf.Manifold:
    """Victorian Brass Escapement Lapel Pin with meshed mini gear & magnet + stitch mount."""
    shield = _beveled_poly(np.array([[-24.0, -16.0], [24.0, -16.0], [28.0, 4.0], [0.0, 22.0], [-28.0, 4.0]]), z_thick=6.4, bevel=1.1)
    gear = _sculpted_spur_gear(0.0, 0.0, n_teeth=12, r_root=12.0, r_tip=15.0, r_hub=5.2, r_rim_in=8.6, n_spokes=5, z_base=4.0, z_top=9.2, bevel=0.55)
    body = clip_flat_back(shield + gear, z_min=0.0)
    body = apply_magnet_pocket(body, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    body = apply_recessed_stitch_tunnel(body, cx=0.0, cy=-10.0, bar_width=3.0, bar_thick=1.2, tunnel_w=2.2, tunnel_h=1.4, pocket_len=2.2, axis="x")
    return _ground(body)


# ===========================================================================
# 6. C015 — GRISEO (Flame-Chaser — Signet of Stars)
# ===========================================================================
def c015_h01_star_palette_paintbrush_crown() -> mf.Manifold:
    """
    Curved Celestial Star-Palette & Paint-Brush Hair-Crown (`symmetric=False`, dome wrapped).
    Artist's crescent palette with 5 domed color-drop wells + crossed brush + blazing 8-pt star!
    """
    parts: list[mf.Manifold] = []
    # 1. Sweeping curved headband base (-68..+68mm)
    band = _c_ribbon([[-68.0, -14.0], [-36.0, -5.0], [0.0, -2.0], [36.0, -5.0], [68.0, -14.0]], [3.0, 4.6, 5.4, 4.6, 3.0], prof_concave_fluted_band(1.8, 6.8, 7.0, 4.8), n_s=64, n_u=18)
    parts.append(band)

    # 2. Sculpted Artist's Painter Palette on Left-Center (X = -48..+14, Y = -4..+46)
    ang = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
    # Organic kidney-bean painter's palette contour!
    rx_p = 28.0 + 4.5 * np.cos(ang - 0.6) - 4.0 * np.cos(2.0 * ang + 0.4)
    ry_p = 21.0 + 3.5 * np.sin(ang + 0.3)
    pal_pts = _ensure_ccw(np.column_stack([-16.0 + rx_p * np.cos(ang), 18.0 + ry_p * np.sin(ang)]))
    pal = _beveled_poly(pal_pts, z_thick=6.6, bevel=1.2, z_base=0.0)
    # Thumb cutout hole on bottom-right of palette
    thumb_cut = mf.Manifold.cylinder(12.0, 5.4, 6.0, circular_segments=28).translate([-2.0, 9.0, -2.0])
    pal = pal - thumb_cut
    parts.append(pal)
    # 5 Raised Domed Color-Drop Paint Wells arcing cleanly along the palette top rim!
    for k, deg in enumerate((195.0, 155.0, 115.0, 75.0, 35.0)):
        a = math.radians(deg)
        wx, wy = -16.0 + 18.5 * math.cos(a), 18.0 + 13.5 * math.sin(a)
        well_rim = build_halo_ring_element(3.6, 5.0, z_thick=7.8, bevel=0.5, n_seg=28).translate([wx, wy, 0.0])
        paint_blob = make_domed_bead_mm(wx, wy, 3.4, 3.4, z_base=4.0, z_foot=6.8, z_peak=9.2, n_ang=22, n_rad=8)
        parts.extend([well_rim, paint_blob])

    # 3. Diagonal Sculpted Artist's Paintbrush crossing behind/across the palette & crown!
    brush_shaft = _c_ribbon([[-46.0, -10.0], [-14.0, 12.0], [18.0, 34.0], [44.0, 52.0]], [1.8, 3.2, 3.8, 2.2], prof_baroque_keel(2.4, 8.6, sharpness=0.40), n_s=44, n_u=18)
    ferrule = _chamfered_box(12.0, 8.6, 9.4, bevel=1.1, cx=0.0, cy=0.0, z0=1.2).rotate([0.0, 0.0, 34.0]).translate([24.0, 38.0, 0.0])
    bristle = _sculpted_feather((28.0, 41.0), 22.0, 10.5, -56.0, bend_mm=3.5, z_foot=2.4, z_peak=9.4, n_s=28, n_u=14)
    parts.extend([brush_shaft, ferrule, bristle])

    # 4. Blazing Faceted 8-Point Constellation Star + Crescent Moon on Right (X=+32, Y=+16)
    parts.append(make_radial_star_mm(30.0, 15.0, n_points=8, r_outer_even=20.0, r_outer_odd=12.0, r_valley=6.4, z_base=0.0, z_skirt=2.4, z_valley=5.8, z_apex=10.6))
    moon_arc = _c_ribbon([[16.0, -4.0], [30.0, -8.0], [46.0, 2.0], [50.0, 20.0]], [2.4, 3.8, 3.4, 1.8], prof_baroque_keel(1.8, 7.6), n_s=36, n_u=16)
    parts.append(moon_arc)

    flat = clip_flat_back(union_all(parts), z_min=0.0)
    bridges = [
        (0.0, -2.0, 10.4, 2.5, 11.0, "y"),
        (-42.0, -7.0, 10.4, 2.5, 10.0, "y"),
        (42.0, -7.0, 10.4, 2.5, 10.0, "y"),
    ]
    return apply_mw99_dome_wrap(flat, r_horiz=78.0, r_vert=120.0, bridges=bridges, max_edge_mm=2.2)


def c015_h02_constellation_star_bow_brooch() -> mf.Manifold:
    """Faceted Constellation-Star Chest Bow Brooch with sculpted twin ribbon loops & swallowtails."""
    parts: list[mf.Manifold] = []
    # 1. Sculpted Upper & Lower C^2 Ribbon Bow Loops (Right half mirrored across X=0)
    up_loop = np.array([[6.0, 6.0], [26.0, 22.0], [48.0, 24.0], [56.0, 10.0], [44.0, -2.0], [18.0, -2.0], [6.0, 2.0]])
    parts.append(mirror_x_union(_c_ribbon(up_loop, [4.6, 6.2, 6.8, 5.8, 5.2, 4.4, 3.8], prof_concave_fluted_band(2.0, 8.4, 8.6, 5.4), n_s=56, n_u=20)))
    # Lower ribbon tails fluttering downward with swallowtail notch tips
    tail_R = np.array([[8.0, -4.0], [22.0, -20.0], [32.0, -40.0], [36.0, -56.0]])
    parts.append(mirror_x_union(_c_ribbon(tail_R, [5.8, 7.4, 8.2, 5.4], prof_concave_fluted_band(2.0, 7.4, 7.6, 5.0), n_s=44, n_u=18)))
    # Solid sculpted knot core backing the central star
    knot = make_domed_bead_mm(0.0, 4.0, 20.0, 18.0, z_base=0.0, z_foot=4.2, z_peak=8.2, n_ang=32, n_rad=9)
    parts.append(knot)

    # 2. Blazing 8-Point Faceted Constellation Star Centerpiece + Flanking Mini 4-pt Stars
    parts.append(make_radial_star_mm(0.0, 4.0, n_points=8, r_outer_even=24.0, r_outer_odd=14.5, r_valley=8.0, z_base=0.0, z_skirt=2.8, z_valley=6.4, z_apex=11.6))
    parts.append(mirror_x_union(make_orthogonal_4pt_star_mm(32.0, -42.0, 7.0, 9.0, 9.0, 2.6, 2.6, z_base=3.0, z_skirt=5.2, z_valley=6.6, z_apex=9.2)))
    for bx, by in [(36.0, 23.5), (54.0, 10.0), (22.0, -20.0)]:
        parts.append(mirror_x_union(make_domed_bead_mm(bx, by, 3.0, 3.0, z_base=2.0, z_foot=6.2, z_peak=9.0, n_ang=20, n_rad=7)))

    body = clip_flat_back(union_all(parts), z_min=0.0)
    body = apply_brooch_pin_channel(body, cx=0.0, cy=4.0, length=32.0, width=5.5, depth=1.8)
    body = apply_magnet_pocket(body, cx=-18.0, cy=4.0, dia=8.2, depth=2.0)
    body = apply_magnet_pocket(body, cx=18.0, cy=4.0, dia=8.2, depth=2.0)
    return _ground(body)


def c015_h03_star_compass_beret_clasp() -> mf.Manifold:
    """Ornate Pierced Star-Compass Astrolabe Beret & Satchel Clasp."""
    parts: list[mf.Manifold] = []
    # Double celestial astrolabe rings
    parts.append(build_halo_ring_element(32.0, 38.0, z_thick=7.0, bevel=1.0, n_seg=72))
    parts.append(build_halo_ring_element(18.0, 22.5, z_thick=7.4, bevel=0.85, n_seg=64))
    # 4 cardinal towering compass spires + 4 diagonal star spikes
    for deg in (0.0, 90.0, 180.0, 270.0):
        parts.append(_faceted_radial_spike(18.5, 45.0, deg, base_half_w=5.4, z_thick=7.4, z_peak=9.8))
    for deg in (45.0, 135.0, 225.0, 315.0):
        parts.append(_faceted_radial_spike(18.5, 39.0, deg, base_half_w=3.8, z_thick=6.8, z_peak=8.8))
    # Central solid celestial disc backing the brooch bay + 8-point faceted compass rose!
    core_disc = mf.Manifold.cylinder(5.8, 20.5, 19.5, circular_segments=48)
    parts.append(core_disc)
    parts.append(make_radial_star_mm(0.0, 0.0, n_points=8, r_outer_even=18.5, r_outer_odd=11.0, r_valley=6.0, z_base=3.0, z_skirt=5.4, z_valley=7.4, z_apex=11.2))
    # 12 zodiac pearl beads on outer ring
    for k in range(12):
        a = math.radians(k * 30.0 + 15.0)
        parts.append(make_domed_bead_mm(35.0 * math.cos(a), 35.0 * math.sin(a), 2.4, 2.4, z_base=2.0, z_foot=6.2, z_peak=8.6, n_ang=18, n_rad=6))

    body = clip_flat_back(union_all(parts), z_min=0.0)
    body = apply_brooch_pin_channel(body, cx=0.0, cy=0.0, length=28.0, width=5.4, depth=1.8)
    body = apply_magnet_pocket(body, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground(body)



def c015_p01_mini_paint_tube_charm() -> mf.Manifold:
    """Adorable Sculpted Mini Artist Paint-Tube Charm with crimped tail, star emblem & top bail."""
    parts = [
        # Tapered tube body (crimped flat bottom -> rounded shoulder -> threaded cap)
        _c_ribbon([[0.0, -18.0], [0.0, -11.0], [0.0, 4.0], [0.0, 12.0]], [9.2, 8.4, 7.6, 4.6], prof_baroque_keel(1.8, 7.0, sharpness=0.25), n_s=32, n_u=18),
        # Crimped tail ridges
        _chamfered_box(19.0, 4.5, 4.2, bevel=0.6, cx=0.0, cy=-17.5, z0=0.0),
        # Screw cap collar
        _chamfered_box(7.6, 7.4, 6.2, bevel=0.8, cx=0.0, cy=15.0, z0=0.0),
        # Raised 5-pt star embossed on paint tube label
        make_radial_star_mm(0.0, -2.5, n_points=5, r_outer_even=5.4, r_outer_odd=5.4, r_valley=2.4, z_base=4.0, z_skirt=6.0, z_valley=7.0, z_apex=8.4),
        make_jump_ring_eyelet(0.0, 21.0, outer_r=4.2, hole_r=1.8, z_base=0.0, z_top=4.6, bevel=0.6),
    ]
    return _ground(clip_flat_back(union_all(parts), z_min=0.0))


def c015_p02_constellation_star_button() -> mf.Manifold:
    """Constellation 5-Point Star Garment Button with ringed bezel & flush stitch tunnel."""
    disc = mf.Manifold.cylinder(5.2, 13.5, 12.8, circular_segments=40)
    rim = build_halo_ring_element(10.8, 13.6, z_thick=6.6, bevel=0.7, n_seg=44)
    star = make_radial_star_mm(0.0, 0.0, n_points=5, r_outer_even=10.2, r_outer_odd=10.2, r_valley=4.5, z_base=3.0, z_skirt=5.0, z_valley=6.4, z_apex=8.4)
    body = clip_flat_back(disc + rim + star, z_min=0.0)
    body = apply_recessed_stitch_tunnel(body, cx=0.0, cy=0.0, bar_width=3.2, bar_thick=1.25, tunnel_w=2.4, tunnel_h=1.45, pocket_len=2.4, axis="x")
    return _ground(body)


def c015_p03_celestial_ribbon_finial() -> mf.Manifold:
    """Celestial Star-Drop Ribbon Finial with crescent cradle & reinforced top bail."""
    parts = [
        make_orthogonal_4pt_star_mm(0.0, 4.0, 10.5, 12.5, 11.5, 3.8, 3.8, z_base=0.0, z_skirt=2.2, z_valley=4.8, z_apex=7.6),
        make_domed_bead_mm(0.0, -11.0, 5.2, 7.6, z_base=0.0, z_foot=3.6, z_peak=6.8, n_ang=24, n_rad=8),
        _beveled_bar_2d((0.0, -10.0), (0.0, 16.0), width=4.0, z_thick=4.8, bevel=0.65),
        make_jump_ring_eyelet(0.0, 18.0, outer_r=4.2, hole_r=1.8, z_base=0.0, z_top=4.6, bevel=0.65),
    ]
    return _ground(clip_flat_back(union_all(parts), z_min=0.0))


def c015_h04_curved_celestial_arm_cuff() -> mf.Manifold:
    """Curved Celestial Crescent-Moon & Star Arm-Ribbon Cuff contoured to adult arm."""
    parts = [
        mirror_x_union(_c_ribbon([[0.0, 0.0], [20.0, 1.5], [40.0, 4.0], [54.0, 6.0]], [8.4, 7.2, 5.8, 4.2], prof_concave_fluted_band(2.0, 7.6, 7.8, 5.0), n_s=44, n_u=18)),
        _closed_oval_ribbon(0.0, 0.0, 20.0, 20.0, 3.6, prof_baroque_keel(2.0, 8.2), n_pts=56, n_u=16),
        make_radial_star_mm(0.0, 0.0, n_points=8, r_outer_even=20.0, r_outer_odd=12.5, r_valley=6.4, z_base=2.0, z_skirt=5.4, z_valley=7.4, z_apex=11.0),
        mirror_x_union(make_orthogonal_4pt_star_mm(34.0, 3.0, 8.0, 10.0, 10.0, 3.2, 3.2, z_base=2.0, z_skirt=5.2, z_valley=7.0, z_apex=9.6)),
    ]
    flat = clip_flat_back(union_all(parts), z_min=0.0)
    bridges = [(-32.0, 2.5, 12.0, 2.5, 10.0, "y"), (32.0, 2.5, 12.0, 2.5, 10.0, "y")]
    return apply_mw99_dome_wrap(flat, r_horiz=41.0, r_vert=None, bridges=bridges, max_edge_mm=2.1)


def c015_p04_starry_satchel_buckle() -> mf.Manifold:
    """Starry Paint-Satchel Strap Buckle with faceted 5-pt star & dual 24mm slots."""
    base = _buckle_frame_with_slots(68.0, 42.0, 7.8, slot_w=7.4, slot_h=25.0, slot_x_off=21.5, corner_cut=7.5, bevel=1.1)
    star = make_radial_star_mm(0.0, 0.0, n_points=5, r_outer_even=14.0, r_outer_odd=14.0, r_valley=6.0, z_base=4.0, z_skirt=6.6, z_valley=8.0, z_apex=10.6)
    return _ground(clip_flat_back(base + star, z_min=0.0))


# ===========================================================================
# 7. C016 — PARDOFELIS (Flame-Chaser — Signet of Reverie)
# ===========================================================================
def _make_bell_equator_rib(
    cx: float,
    cy: float,
    r_bell: float,
    z_foot: float,
    z_peak: float,
    rib_proud: float = 1.4,
    half_w: float = 2.6,
    y_dip: float = 3.2,
    n_s: int = 48,
) -> mf.Manifold:
    """
    Build a smooth watertight 3D beveled equator seam rib hugging a spherical bell dome
    (`z_surf(t) = z_foot + (z_peak - z_foot) * cos(theta)`) and projecting proudly `+rib_proud`
    above the dome across the full bell face!
    """
    thetas = np.linspace(-0.485 * math.pi, 0.485 * math.pi, n_s)
    # 6-point symmetric hexagonal/beveled rib cross-section in (dy, dz_rel_to_surf)
    sec_u = np.array([-half_w, -half_w, -0.45 * half_w, 0.45 * half_w, half_w, half_w], dtype=np.float64)
    sec_z = np.array([-2.6, 0.25, rib_proud, rib_proud, 0.25, -2.6], dtype=np.float64)
    n_u = len(sec_u)

    verts: list[list[float]] = []
    for th in thetas:
        ct = math.cos(th)
        st = math.sin(th)
        x0 = cx + (r_bell + 0.8) * st
        y0 = cy - y_dip * ct
        z_surf = z_foot + (z_peak - z_foot) * ct
        # Gentle taper on outer 8% tips so seam fades cleanly into bell equator flanks
        taper = min(1.0, max(0.35, (0.49 * math.pi - abs(th)) / (0.08 * math.pi)))
        for du, dz_r in zip(sec_u, sec_z):
            zz = max(0.0, z_surf + dz_r * (taper if dz_r > 0 else 1.0))
            verts.append([x0, y0 + du, zz])

    # Endcap centers
    c0_idx = len(verts)
    verts.append([cx + (r_bell + 0.8) * math.sin(thetas[0]), cy - y_dip * math.cos(thetas[0]), max(0.0, z_foot + (z_peak - z_foot) * math.cos(thetas[0]) - 0.8)])
    c1_idx = len(verts)
    verts.append([cx + (r_bell + 0.8) * math.sin(thetas[-1]), cy - y_dip * math.cos(thetas[-1]), max(0.0, z_foot + (z_peak - z_foot) * math.cos(thetas[-1]) - 0.8)])

    tris: list[list[int]] = []
    for i in range(n_s - 1):
        b0 = i * n_u
        b1 = (i + 1) * n_u
        for j in range(n_u):
            jn = (j + 1) % n_u
            tris.append([b0 + j, b1 + j, b1 + jn])
            tris.append([b0 + j, b1 + jn, b0 + jn])
    # Cap start (i=0) and end (i=n_s-1)
    for j in range(n_u):
        jn = (j + 1) % n_u
        tris.append([c0_idx, jn, j])
        b_end = (n_s - 1) * n_u
        tris.append([c1_idx, b_end + j, b_end + jn])

    v_arr = np.asarray(verts, dtype=np.float32)
    t_arr = np.asarray(tris, dtype=np.uint32)
    tm = trimesh.Trimesh(vertices=v_arr, faces=t_arr, process=False)
    trimesh.repair.fix_normals(tm)
    return mf.Manifold(mf.Mesh(vert_properties=np.asarray(tm.vertices, dtype=np.float32), tri_verts=np.asarray(tm.faces, dtype=np.uint32)))


def c016_h01_golden_cat_bell_collar_pendant() -> mf.Manifold:
    """
    Sculpted Golden Cat-Bell & Lucky-Coin Oversized Collar Pendant (flat Z=0, brooch + twin magnets).
    High-relief spherical jingle bell with proud dome-hugging equator seam rib, keyhole sound-slit,
    soaring cat-ear collar crest & wide flanking square-hole Reverie coins!
    """
    parts: list[mf.Manifold] = []
    # 1. Oversized High-Relief Domed Golden Cat-Bell Body (R=29mm, Z=0..12.2mm)
    bell_dome = make_domed_bead_mm(0.0, -4.0, 29.0, 29.0, z_base=0.0, z_foot=5.2, z_peak=12.2, n_ang=56, n_rad=16, name="cat_bell_dome")
    # Classic equator seam lip belt proudly hugging the spherical dome crest (+1.4mm proud -> Z=13.6mm at center!)
    seam_bar = _make_bell_equator_rib(0.0, -4.0, r_bell=29.2, z_foot=5.2, z_peak=12.2, rib_proud=1.45, half_w=2.6, y_dip=2.6, n_s=52)
    bell_full = bell_dome + seam_bar
    # Crisp carved keyhole sound-slit cleanly recessed into lower front face BELOW the equator seam!
    slit_bar = mf.Manifold.cube([25.0, 3.6, 5.2], center=True).translate([0.0, -18.2, 10.6])
    slit_dotL = mf.Manifold.cylinder(5.2, 3.8, 3.8, circular_segments=24).translate([-12.5, -18.2, 8.0])
    slit_dotR = mf.Manifold.cylinder(5.2, 3.8, 3.8, circular_segments=24).translate([12.5, -18.2, 8.0])
    slit_dotC = mf.Manifold.cylinder(5.6, 4.4, 4.4, circular_segments=24).translate([0.0, -14.2, 8.6])
    bell_carved = bell_full - (slit_bar + slit_dotL + slit_dotR + slit_dotC)
    parts.append(bell_carved)

    # 2. Playful Sculpted Pointed Cat-Ear Collar Crest & Sweeping Cat-Tail Ribbon Scrolls crowning the bell!
    ear_R = _c_ribbon([[7.5, 20.0], [21.0, 44.0], [31.0, 22.0]], [3.8, 4.4, 3.6], prof_baroque_keel(2.0, 9.4, sharpness=0.62), n_s=30, n_u=16)
    ribbon_R = _c_ribbon([[24.0, 8.0], [42.0, 16.0], [52.0, 0.0], [46.0, -18.0], [28.0, -24.0]], [3.2, 3.8, 3.8, 3.2, 2.8], prof_concave_fluted_band(1.8, 7.6, 7.8, 5.0), n_s=46, n_u=18)
    parts.append(mirror_x_union(ear_R + ribbon_R))

    # 3. Twin Wide-Flared Flanking Lucky Square-Hole Reverie Coins fused to ribbon flanks!
    coin_ring = build_halo_ring_element(7.5, 13.8, z_thick=7.4, bevel=0.85, n_seg=44)
    coin_disc = mf.Manifold.cylinder(5.0, 11.8, 11.8, circular_segments=36)
    sq_cut = mf.Manifold.cube([6.6, 6.6, 12.0], center=True).translate([0.0, 0.0, 4.0])
    coin = ((coin_ring + coin_disc) - sq_cut).translate([41.5, -8.5, 0.0])
    parts.append(mirror_x_union(coin))

    # 4. Top sturdy collar-ring bail + faceted top star gem
    parts.append(make_jump_ring_eyelet(0.0, 36.5, outer_r=8.4, hole_r=4.2, z_base=0.0, z_top=6.6, bevel=1.0))
    parts.append(make_beveled_diamond_bezel_mm(0.0, 22.5, 8.8, 7.4, 6.4, 5.4, 4.0, 3.4, z_base=0.0, z_skirt=2.4, z_ridge=8.6, z_groove=4.8))
    parts.append(make_faceted_diamond_gem_mm(0.0, 22.5, 3.4, 2.8, z_base=3.4, z_girdle=6.4, z_apex=9.8))

    body = clip_flat_back(union_all(parts), z_min=0.0)
    body = apply_brooch_pin_channel(body, cx=0.0, cy=-4.0, length=28.0, width=5.5, depth=1.8)
    body = apply_magnet_pocket(body, cx=-13.0, cy=-4.0, dia=8.2, depth=2.0)
    body = apply_magnet_pocket(body, cx=13.0, cy=-4.0, dia=8.2, depth=2.0)
    return _ground(body)


def c016_h02_paw_coin_treasure_buckle() -> mf.Manifold:
    """Playful Circular Cat-Ear Lucky-Coin & Cat-Paw Treasure-Pouch Belt Buckle (zero rectangular slab!)."""
    parts: list[mf.Manifold] = []
    # 1. Giant circular Reverie Lucky-Coin Medallion (R=35mm) + twin pointed cat ears on top!
    parts.append(build_halo_ring_element(26.5, 34.5, z_thick=9.6, bevel=1.1, n_seg=64))
    parts.append(mf.Manifold.cylinder(6.6, 30.0, 30.0, circular_segments=56))
    ear_R = _c_ribbon([[12.0, 30.0], [26.0, 46.0], [34.0, 24.0]], [4.2, 4.6, 4.0], prof_baroque_keel(2.0, 9.2, sharpness=0.60), n_s=28, n_u=16)
    # Curved cat-tail strap-loop stirrups sweeping gracefully from ±X sides (accepting 26mm belt!)
    stirrup_R = _c_ribbon([[28.0, 18.0], [50.0, 20.0], [60.0, 0.0], [50.0, -20.0], [28.0, -18.0]], [4.0, 4.4, 4.8, 4.4, 4.0], prof_concave_fluted_band(2.0, 8.6, 8.8, 5.6), n_s=44, n_u=18)
    parts.append(mirror_x_union(ear_R + stirrup_R))

    # 2. Sculpted Plump Cat-Paw Pad Medallion (trilobed main cushion pad + 4 domed toe beans!)
    main_c = make_domed_bead_mm(0.0, -6.5, 11.4, 9.2, z_base=4.0, z_foot=6.8, z_peak=11.4, n_ang=32, n_rad=10)
    main_side = mirror_x_union(make_domed_bead_mm(6.8, -9.5, 6.6, 6.0, z_base=4.0, z_foot=6.6, z_peak=10.6, n_ang=24, n_rad=8))
    parts.extend([main_c, main_side])
    for tx, ty, rx, ry, rot in [(6.4, 11.5, 4.8, 6.2, -14.0), (15.5, 3.6, 4.4, 5.6, -36.0)]:
        toe = make_domed_bead_mm(0.0, 0.0, rx, ry, z_base=4.0, z_foot=6.6, z_peak=10.8, n_ang=24, n_rad=8).rotate([0.0, 0.0, rot]).translate([tx, ty, 0.0])
        parts.append(mirror_x_union(toe))
    # Corner coin pearl studs along outer bezel
    for deg in (0.0, 45.0, 135.0, 180.0, 225.0, 270.0, 315.0):
        a = math.radians(deg)
        parts.append(make_domed_bead_mm(30.5 * math.cos(a), 30.5 * math.sin(a), 2.8, 2.8, z_base=3.0, z_foot=7.8, z_peak=10.6, n_ang=18, n_rad=6))

    body = clip_flat_back(union_all(parts), z_min=0.0)
    body = apply_magnet_pocket(body, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground(body)



def c016_h03_curved_lucky_cat_ribbon_clip() -> mf.Manifold:
    """Curved Lucky-Cat Hair-Ribbon Bell Clip with cat-ear bow loops & sculpted mini jingle bell."""
    parts: list[mf.Manifold] = []
    # Twin playful cat-ear ribbon bow loops (-56..+56mm) + solid inner bow tie bar for bridges
    bow_R = np.array([[6.0, 4.0], [26.0, 22.0], [50.0, 20.0], [56.0, 2.0], [42.0, -10.0], [16.0, -8.0], [6.0, -2.0]])
    parts.append(mirror_x_union(_c_ribbon(bow_R, [4.2, 5.8, 6.2, 5.4, 4.8, 4.0, 3.4], prof_concave_fluted_band(2.0, 8.0, 8.2, 5.2), n_s=52, n_u=18)))
    parts.append(_beveled_bar_2d((-46.0, 2.0), (46.0, 2.0), width=11.5, z_thick=5.2, bevel=0.8))
    # Little pointed cat-ear ribbon tabs poking up above the bow center + fluttering ribbon tails downward!
    ear_R = _c_ribbon([[6.0, 10.0], [14.0, 28.0], [22.0, 14.0]], [2.8, 3.2, 2.6], prof_baroque_keel(2.0, 8.2, sharpness=0.60), n_s=24, n_u=14)
    tail_R = _c_ribbon([[6.0, -6.0], [18.0, -22.0], [32.0, -38.0]], [4.8, 6.2, 4.2], prof_concave_fluted_band(2.0, 7.2, 7.4, 4.8), n_s=32, n_u=16)
    parts.append(mirror_x_union(ear_R + tail_R))
    # Sculpted mini golden cat bell centered on the ribbon knot (with recessed keyhole slit!)
    bell = make_domed_bead_mm(0.0, 0.0, 15.5, 15.5, z_base=0.0, z_foot=5.0, z_peak=11.0, n_ang=40, n_rad=12)
    slit = mf.Manifold.cube([14.0, 2.6, 4.2], center=True).translate([0.0, -5.5, 10.2]) + mf.Manifold.cylinder(4.2, 2.8, 2.8, circular_segments=20).translate([0.0, -3.5, 8.0])
    parts.append(bell - slit)
    # Flanking lucky coin dots on bow wings
    parts.append(mirror_x_union(make_domed_bead_mm(34.0, 6.0, 4.4, 4.4, z_base=2.0, z_foot=6.2, z_peak=9.2, n_ang=22, n_rad=8)))

    flat = clip_flat_back(union_all(parts), z_min=0.0)
    bridges = [
        (-28.0, 2.0, 10.4, 2.5, 10.0, "y"),
        (28.0, 2.0, 10.4, 2.5, 10.0, "y"),
    ]
    return apply_mw99_dome_wrap(flat, r_horiz=76.0, r_vert=120.0, bridges=bridges, max_edge_mm=2.1)


def c016_p01_lucky_coin_tassel_drop() -> mf.Manifold:
    """Lucky Square-Hole Cat-Coin Tassel Drop with mini ear tabs & top bail."""
    ring = build_halo_ring_element(9.2, 14.2, z_thick=6.4, bevel=0.8, n_seg=44)
    disc = mf.Manifold.cylinder(4.4, 12.6, 12.6, circular_segments=36)
    sq = mf.Manifold.cube([6.6, 6.6, 10.0], center=True).translate([0.0, 0.0, 3.0])
    ears = mirror_x_union(_beveled_poly(np.array([[4.5, 11.0], [11.5, 16.5], [13.5, 8.5]]), z_thick=5.6, bevel=0.7))
    bail = make_jump_ring_eyelet(0.0, 17.5, outer_r=4.4, hole_r=1.9, z_base=0.0, z_top=4.6, bevel=0.65)
    return _ground(clip_flat_back(((ring + disc) - sq) + ears + bail, z_min=0.0))


def c016_p02_paw_hoodie_zip_pull() -> mf.Manifold:
    """Playful Cat-Paw Hoodie Zip-Pull Fob with raised toe beans & top bail."""
    shield = _beveled_poly(np.array([[0.0, -16.0], [11.5, -8.0], [12.5, 8.0], [6.5, 15.0], [-6.5, 15.0], [-12.5, 8.0], [-11.5, -8.0]]), z_thick=5.4, bevel=0.9)
    pad = make_domed_bead_mm(0.0, -3.5, 6.2, 5.0, z_base=3.0, z_foot=5.0, z_peak=7.6, n_ang=24, n_rad=8)
    toes = mirror_x_union(
        make_domed_bead_mm(3.4, 5.4, 2.4, 3.0, z_base=3.0, z_foot=5.0, z_peak=7.4, n_ang=18, n_rad=6)
        + make_domed_bead_mm(7.8, 1.2, 2.2, 2.7, z_base=3.0, z_foot=5.0, z_peak=7.2, n_ang=18, n_rad=6)
    )
    bail = make_jump_ring_eyelet(0.0, 18.5, outer_r=4.6, hole_r=2.1, z_base=0.0, z_top=4.8, bevel=0.65)
    return _ground(clip_flat_back(shield + pad + toes + bail, z_min=0.0))


def c016_p03_mini_cat_bell_stud() -> mf.Manifold:
    """Mini Golden Cat-Bell Collar Stud with recessed sound-slit & Z=0 stitch tunnel."""
    bell = make_domed_bead_mm(0.0, 0.0, 12.2, 12.2, z_base=0.0, z_foot=4.2, z_peak=9.2, n_ang=32, n_rad=10)
    rim = build_halo_ring_element(10.0, 12.8, z_thick=5.0, bevel=0.65, n_seg=36)
    slit = mf.Manifold.cube([11.0, 2.0, 3.5], center=True).translate([0.0, -4.0, 8.4])
    body = clip_flat_back((bell + rim) - slit, z_min=0.0)
    body = apply_recessed_stitch_tunnel(body, cx=0.0, cy=0.0, bar_width=3.0, bar_thick=1.2, tunnel_w=2.2, tunnel_h=1.4, pocket_len=2.2, axis="x")
    return _ground(body)


def c016_h04_curved_lucky_coin_wrist_bangle() -> mf.Manifold:
    """Curved Reverie Lucky-Coin & Cat-Ear Wrist Bangle Cuff with 100% OPEN 7.2x7.2mm traditional square coin hole!"""
    # Start wrist cuff band at X = 13.5mm so it joins the outer coin rim cleanly without crossing (0, 0)!
    band_R = _c_ribbon(
        [[13.5, 0.2], [23.0, 0.6], [38.0, 1.5], [52.0, 2.0]],
        [7.6, 7.2, 6.4, 4.8],
        prof_concave_fluted_band(2.0, 7.4, 7.6, 5.0),
        n_s=44,
        n_u=18,
    )
    # Traditional square-hole bezel rim framing the open 7.2x7.2mm coin aperture
    sq_outer = _chamfered_box(11.4, 11.4, 8.0, bevel=0.85, cx=0.0, cy=0.0, z0=0.0)
    parts = [
        mirror_x_union(band_R),
        build_halo_ring_element(12.0, 18.2, z_thick=8.8, bevel=0.95, n_seg=48),
        mf.Manifold.cylinder(6.4, 15.2, 15.2, circular_segments=44),
        sq_outer,
        mirror_x_union(_c_ribbon([[8.0, 14.0], [16.0, 24.0], [22.0, 12.0]], [2.8, 3.2, 2.6], prof_baroque_keel(2.0, 8.4, sharpness=0.60), n_s=24, n_u=14)),
        mirror_x_union(make_domed_bead_mm(32.0, 1.0, 6.8, 6.8, z_base=2.0, z_foot=6.2, z_peak=9.4, n_ang=24, n_rad=8)),
    ]
    # Subtract the 7.2 x 7.2 mm square lucky-coin through-hole AFTER union_all() so it stays 100% open!
    sq_through = mf.Manifold.cube([7.2, 7.2, 24.0], center=True).translate([0.0, 0.0, 6.0])
    flat = clip_flat_back(union_all(parts) - sq_through, z_min=0.0)
    bridges = [(-32.0, 1.0, 12.0, 2.5, 10.0, "y"), (32.0, 1.0, 12.0, 2.5, 10.0, "y")]
    return apply_mw99_dome_wrap(flat, r_horiz=38.0, r_vert=None, bridges=bridges, max_edge_mm=2.0)


def c016_p04_reverie_pouch_clasp() -> mf.Manifold:
    """Reverie Treasure-Pouch Cat-Shield Clasp with brooch bay & magnet pocket."""
    shield = _beveled_poly(np.array([[-26.0, -14.0], [26.0, -14.0], [30.0, 4.0], [18.0, 20.0], [8.0, 13.0], [-8.0, 13.0], [-18.0, 20.0], [-30.0, 4.0]]), z_thick=7.0, bevel=1.1)
    bell = make_domed_bead_mm(0.0, -1.0, 11.5, 11.5, z_base=3.0, z_foot=6.4, z_peak=10.0, n_ang=28, n_rad=9)
    body = clip_flat_back(shield + bell, z_min=0.0)
    body = apply_brooch_pin_channel(body, cx=0.0, cy=-1.0, length=26.0, width=5.4, depth=1.75)
    body = apply_magnet_pocket(body, cx=0.0, cy=-1.0, dia=8.2, depth=2.0)
    return _ground(body)


# ===========================================================================
# 8. C017 — KEVIN KASLANA (Flame-Chaser — Signet of Deliverance)
# ===========================================================================
def c017_h01_deliverance_cryo_pauldron() -> mf.Manifold:
    """
    Curved Deliverance Jagged Split-Wing Cryo-Knight Shoulder Pauldron (`~168 x 96 x 52 mm`).
    Dramatic forked cryo-crystal chevron wings with pierced angular frost vents & twin lower ice-fangs!
    """
    parts: list[mf.Manifold] = []
    # Swept forked bat-winged Deliverance cryo collar-pauldron with deep inter-wing notches & open V-cleft!
    top_wing = np.array([[0.0, 32.0], [46.0, 44.0], [96.0, 30.0], [64.0, 8.0], [0.0, 12.0], [-64.0, 8.0], [-96.0, 30.0], [-46.0, 44.0]])
    mid_wing = np.array([[0.0, 12.0], [56.0, 6.0], [96.0, -22.0], [48.0, -22.0], [0.0, -10.0], [-48.0, -22.0], [-96.0, -22.0], [-56.0, 6.0]])
    bot_fang = np.array([[0.0, -8.0], [28.0, -16.0], [42.0, -48.0], [16.0, -26.0], [0.0, -34.0], [-16.0, -26.0], [-42.0, -48.0], [-28.0, -16.0]])
    base = (
        _beveled_poly(top_wing, z_thick=8.2, bevel=1.8, z_base=0.0, center_peak_add=1.2)
        + _beveled_poly(mid_wing, z_thick=7.4, bevel=1.6, z_base=0.0, center_peak_add=0.8)
        + _beveled_poly(bot_fang, z_thick=6.6, bevel=1.4, z_base=0.0, center_peak_add=0.6)
    )
    # Pierced angular Deliverance cryo-vent slots cleanly cut between upper & mid wing blades (away from bridges!)
    vent_R = _beveled_poly(np.array([[28.0, 24.0], [56.0, 26.0], [46.0, 13.0], [22.0, 13.0]]), z_thick=20.0, bevel=0.4, z_base=-4.0)
    parts.append(base - mirror_x_union(vent_R))

    # Sweeping dorsal cryo-blade ridge + twin angular shard chevrons
    spine = _c_ribbon([[0.0, -34.0], [0.0, -8.0], [0.0, 16.0], [0.0, 38.0]], [4.8, 10.2, 10.6, 5.2], prof_baroque_keel(4.0, 12.8, sharpness=0.84), n_s=44, n_u=20)
    parts.append(spine)
    c_rib1 = _c_ribbon([[8.0, 24.0], [46.0, 36.0], [90.0, 28.0]], [4.6, 5.4, 2.4], prof_baroque_keel(4.5, 11.4, sharpness=0.80), n_s=34, n_u=16)
    c_rib2 = _c_ribbon([[8.0, 0.0], [50.0, -6.0], [90.0, -20.0]], [4.4, 5.0, 2.4], prof_baroque_keel(4.0, 10.6, sharpness=0.80), n_s=34, n_u=16)
    c_rib3 = _c_ribbon([[12.0, -14.0], [28.0, -28.0], [39.0, -45.0]], [3.8, 4.0, 1.8], prof_baroque_keel(3.6, 9.8, sharpness=0.82), n_s=26, n_u=16)
    parts.append(mirror_x_union(c_rib1 + c_rib2 + c_rib3))

    # Central Deliverance Ice-Core Kite Gem + 6 tactical hex armor bolts
    parts.append(make_beveled_diamond_bezel_mm(0.0, 4.0, 15.0, 20.0, 11.4, 15.4, 7.6, 10.6, z_base=3.0, z_skirt=6.0, z_ridge=12.6, z_groove=7.8))
    parts.append(make_faceted_diamond_gem_mm(0.0, 4.0, 6.6, 9.4, z_base=6.8, z_girdle=10.2, z_apex=14.4))
    for bx, by in [(54.0, 36.0), (62.0, -14.0), (30.0, -32.0)]:
        parts.append(mirror_x_union(_hex_bolt_boss(bx, by, 2.8, 5.0, 9.8)))

    flat = clip_flat_back(union_all(parts), z_min=0.0)
    bridges = [
        (0.0, 18.0, 14.0, 2.8, 12.0, "x"),
        (-48.0, -8.0, 14.0, 2.8, 12.0, "y"),
        (48.0, -8.0, 14.0, 2.8, 12.0, "y"),
    ]
    return apply_mw99_dome_wrap(flat, r_horiz=84.0, r_vert=116.0, bridges=bridges, max_edge_mm=2.6)


def c017_h02_world_serpent_fang_belt_buckle() -> mf.Manifold:
    """Jagged Swept World-Serpent Split-Chevron Armored Belt Clasp (zero rectangular slab!)."""
    parts: list[mf.Manifold] = []
    # Dramatic V-notched jagged World-Serpent chevron frame (~134 x 66 mm) with open triangular belt stirrups!
    top_blade = _c_ribbon([[0.0, 22.0], [26.0, 28.0], [50.0, 16.0], [63.0, 0.0], [50.0, -16.0], [26.0, -28.0], [0.0, -22.0]],
                          [5.2, 5.6, 5.2, 4.6, 5.2, 5.6, 5.2], prof_baroque_keel(2.0, 9.8, sharpness=0.78), n_s=56, n_u=18)
    belt_bar = _beveled_bar_2d((40.0, -19.0), (40.0, 19.0), width=6.4, z_thick=8.2, bevel=1.0)
    fang_up = _c_ribbon([[4.0, 6.0], [20.0, 24.0], [34.0, 35.0]], [5.4, 5.0, 1.4], prof_baroque_keel(3.5, 11.8, sharpness=0.82), n_s=28, n_u=16)
    fang_dn = _c_ribbon([[4.0, -6.0], [20.0, -24.0], [34.0, -35.0]], [5.4, 5.0, 1.4], prof_baroque_keel(3.5, 11.8, sharpness=0.82), n_s=28, n_u=16)
    parts.append(mirror_x_union(top_blade + belt_bar + fang_up + fang_dn))
    # Central armored kite shield + deep V-groove Deliverance ice-blue diamond core
    parts.append(make_beveled_diamond_bezel_mm(0.0, 0.0, 19.0, 25.0, 14.5, 19.5, 9.8, 13.5, z_base=0.0, z_skirt=3.2, z_ridge=11.4, z_groove=6.4))
    parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 8.6, 12.0, z_base=5.4, z_girdle=9.0, z_apex=13.2))
    parts.append(mirror_x_union(_hex_bolt_boss(40.0, 0.0, 2.8, 4.0, 10.2)))

    body = clip_flat_back(union_all(parts), z_min=0.0)
    body = apply_magnet_pocket(body, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground(body)


def c017_h03_curved_frost_blade_vambrace() -> mf.Manifold:
    """Curved Pierced Twin-Rail Cryo-Blade Forearm Vambrace (`~106 x 186 x 40 mm`, open armored frost-cage!)."""
    parts: list[mf.Manifold] = []
    # Openwork twin armored cryo-blade rails sweeping full 186mm forearm length + protruding side elbow wings!
    rail_R = _c_ribbon([[0.0, 92.0], [18.0, 62.0], [50.0, 28.0], [34.0, -14.0], [42.0, -56.0], [16.0, -90.0], [0.0, -76.0]],
                       [4.6, 6.2, 7.0, 6.4, 6.6, 5.2, 4.6], prof_concave_fluted_band(2.0, 9.6, 10.0, 6.2), n_s=64, n_u=18)
    parts.append(mirror_x_union(rail_R))
    # Central razor frost-blade spine + horizontal armored wrist/elbow cross-ribs (leaving dramatic open windows!)
    keel = _c_ribbon([[0.0, -78.0], [0.0, -20.0], [0.0, 36.0], [0.0, 94.0]], [5.0, 8.8, 9.4, 2.4], prof_baroque_keel(2.4, 13.0, sharpness=0.86), n_s=52, n_u=20)
    cross_top = _beveled_bar_2d((-42.0, 28.0), (42.0, 28.0), width=13.0, z_thick=8.0, bevel=1.1)
    cross_bot = _beveled_bar_2d((-36.0, -48.0), (36.0, -48.0), width=13.0, z_thick=8.0, bevel=1.1)
    parts.extend([keel, cross_top, cross_bot])
    # Central Cryo Diamond Core + 4 tactical corner armor bolts
    parts.append(make_beveled_diamond_bezel_mm(0.0, 28.0, 13.0, 21.0, 9.6, 16.0, 6.2, 10.8, z_base=0.0, z_skirt=3.4, z_ridge=12.6, z_groove=7.4))
    parts.append(make_faceted_diamond_gem_mm(0.0, 28.0, 5.4, 9.4, z_base=6.4, z_girdle=10.2, z_apex=14.6))
    for bx, by in [(42.0, 28.0), (34.0, -48.0)]:
        parts.append(mirror_x_union(_hex_bolt_boss(bx, by, 2.6, 4.5, 10.4)))

    flat = clip_flat_back(union_all(parts), z_min=0.0)
    bridges = [
        (0.0, 28.0, 14.0, 2.8, 12.0, "x"),
        (0.0, -48.0, 14.0, 2.8, 12.0, "x"),
    ]
    return apply_mw99_dome_wrap(flat, r_horiz=46.0, r_vert=None, bridges=bridges, max_edge_mm=2.5)


def c017_p01_world_serpent_lapel_crest() -> mf.Manifold:
    """World-Serpent Angular Lapel Crest with split-fang diamond & magnet + stitch mount."""
    shield = _beveled_poly(np.array([[0.0, 24.0], [16.0, 10.0], [12.0, -14.0], [0.0, -24.0], [-12.0, -14.0], [-16.0, 10.0]]), z_thick=6.6, bevel=1.2)
    fangs = mirror_x_union(_c_ribbon([[3.0, 14.0], [11.0, 2.0], [14.0, -12.0]], [2.8, 3.2, 1.2], prof_baroque_keel(4.2, 8.6, sharpness=0.78), n_s=24, n_u=14))
    gem = make_faceted_diamond_gem_mm(0.0, 2.0, 5.2, 8.8, z_base=4.0, z_girdle=7.0, z_apex=9.8)
    body = clip_flat_back(shield + fangs + gem, z_min=0.0)
    body = apply_magnet_pocket(body, cx=0.0, cy=3.0, dia=8.2, depth=2.0)
    body = apply_recessed_stitch_tunnel(body, cx=0.0, cy=-10.0, bar_width=3.0, bar_thick=1.25, tunnel_w=2.2, tunnel_h=1.4, pocket_len=2.2, axis="x")
    return _ground(body)


def c017_p02_deliverance_coat_clasp() -> mf.Manifold:
    """Deliverance Trench-Coat Angular Twin-Bar Metal Clasp with twin stitch tunnels."""
    base = _beveled_poly(np.array([[-32.0, -7.0], [-20.0, -11.5], [20.0, -11.5], [32.0, -7.0], [32.0, 7.0], [20.0, 11.5], [-20.0, 11.5], [-32.0, 7.0]]), z_thick=6.6, bevel=1.1)
    bar = _chamfered_box(52.0, 7.4, 8.2, bevel=1.1, cx=0.0, cy=0.0, z0=0.0)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 8.0, 6.2, z_base=4.0, z_girdle=7.6, z_apex=10.2)
    bolts = mirror_x_union(_hex_bolt_boss(23.0, 0.0, 2.2, 4.0, 8.6))
    body = clip_flat_back(base + bar + gem + bolts, z_min=0.0)
    body = apply_recessed_stitch_tunnel(body, cx=-18.0, cy=0.0, bar_width=3.2, bar_thick=1.25, tunnel_w=2.4, tunnel_h=1.45, pocket_len=2.4, axis="y")
    body = apply_recessed_stitch_tunnel(body, cx=18.0, cy=0.0, bar_width=3.2, bar_thick=1.25, tunnel_w=2.4, tunnel_h=1.45, pocket_len=2.4, axis="y")
    return _ground(body)


def c017_p03_cryo_knight_cuff_plate() -> mf.Manifold:
    """Cryo-Knight Geometric Chevron Sleeve Cuff Plate with twin stitch tunnels."""
    pts = np.array([[-28.0, -13.0], [0.0, -18.0], [28.0, -13.0], [30.0, 10.0], [0.0, 18.0], [-30.0, 10.0]])
    plate = _beveled_poly(pts, z_thick=6.8, bevel=1.2, z_base=0.0)
    chev = mirror_x_union(_c_ribbon([[0.0, 12.0], [16.0, 4.0], [26.0, -6.0]], [3.4, 3.8, 2.4], prof_baroque_keel(4.5, 9.0, sharpness=0.78), n_s=24, n_u=14))
    gem = make_faceted_diamond_gem_mm(0.0, -2.0, 5.4, 7.6, z_base=4.0, z_girdle=7.2, z_apex=9.8)
    body = clip_flat_back(plate + chev + gem, z_min=0.0)
    body = apply_recessed_stitch_tunnel(body, cx=-16.0, cy=0.0, bar_width=3.2, bar_thick=1.25, tunnel_w=2.4, tunnel_h=1.45, pocket_len=2.4, axis="y")
    body = apply_recessed_stitch_tunnel(body, cx=16.0, cy=0.0, bar_width=3.2, bar_thick=1.25, tunnel_w=2.4, tunnel_h=1.45, pocket_len=2.4, axis="y")
    return _ground(body)


def c017_h04_deliverance_chest_collar_gorget() -> mf.Manifold:
    """
    Deliverance Multi-Layered Pierced Hexagonal V-Harness Chest Collar Gorget (`>= 8,000 tris`, `genus >= 4`).
    Layered angular collar blades, pierced harness strap windows, flanking cryo-fangs & central ice-core gem!
    """
    parts: list[mf.Manifold] = []
    # 1. Central Hexagonal Deliverance Chest Core Plate (solid backing for brooch bay + twin magnets!)
    core_hex = _beveled_poly(
        np.array([[0.0, 22.0], [26.0, 12.0], [26.0, -14.0], [0.0, -38.0], [-26.0, -14.0], [-26.0, 12.0]]),
        z_thick=7.6, bevel=1.4, z_base=0.0, center_peak_add=0.8,
    )
    parts.append(core_hex)

    # 2. Pierced Sweeping V-Harness Collar Rails (creating 4 clean open angular harness cutouts, genus >= 4!)
    upper_rail = _c_ribbon(
        [[14.0, 14.0], [34.0, 32.0], [64.0, 36.0], [68.0, 18.0]],
        [4.8, 5.6, 5.2, 3.8], prof_concave_fluted_band(1.8, 8.6, 9.0, 5.4), n_s=44, n_u=20,
    )
    mid_rail = _c_ribbon(
        [[18.0, 0.0], [42.0, 10.0], [68.0, 18.0], [56.0, -4.0], [20.0, -16.0]],
        [4.6, 5.0, 4.8, 4.6, 4.2], prof_concave_fluted_band(1.8, 8.2, 8.6, 5.2), n_s=52, n_u=20,
    )
    lower_fang = _c_ribbon(
        [[6.0, -28.0], [28.0, -18.0], [50.0, -24.0], [60.0, -8.0]],
        [4.4, 4.8, 4.2, 3.4], prof_baroque_keel(2.0, 9.6, sharpness=0.80), n_s=40, n_u=18,
    )
    # Cross-brace struts dividing upper & lower wings into 4 distinct pierced harness windows!
    strut_up = _c_ribbon([[28.0, 8.0], [40.0, 20.0], [48.0, 32.0]], [3.2, 3.4, 3.2], prof_baroque_keel(2.0, 9.2, sharpness=0.76), n_s=24, n_u=16)
    strut_dn = _c_ribbon([[32.0, -16.0], [42.0, -6.0], [48.0, 8.0]], [3.0, 3.4, 3.0], prof_baroque_keel(2.0, 8.8, sharpness=0.76), n_s=24, n_u=16)
    # Stepped collar blade tips flaring dramatically past upper shoulders
    blade_tip = _c_ribbon([[36.0, 30.0], [58.0, 40.0], [72.0, 32.0]], [4.2, 4.6, 1.6], prof_baroque_keel(3.4, 11.4, sharpness=0.84), n_s=30, n_u=18)
    parts.append(mirror_x_union(upper_rail + mid_rail + lower_fang + strut_up + strut_dn + blade_tip))

    # 3. Raised Sculpted World-Serpent Chest V-Chevrons + Central Deliverance Cryo-Crystal Core!
    v_chev = _c_ribbon([[0.0, -36.0], [18.0, -14.0], [32.0, 10.0], [46.0, 26.0]], [4.2, 4.8, 4.6, 2.4], prof_baroque_keel(4.2, 11.6, sharpness=0.82), n_s=40, n_u=18)
    parts.append(mirror_x_union(v_chev))
    parts.append(make_beveled_diamond_bezel_mm(0.0, -2.0, 16.5, 23.0, 12.6, 17.8, 8.4, 12.2, z_base=2.4, z_skirt=5.6, z_ridge=12.0, z_groove=6.8))
    parts.append(make_faceted_diamond_gem_mm(0.0, -2.0, 7.2, 10.8, z_base=5.8, z_girdle=9.4, z_apex=13.8))
    # Top collar crown star + 6 tactical hex armor bolts across harness junctions
    parts.append(make_orthogonal_4pt_star_mm(0.0, 19.0, 8.0, 11.0, 9.0, 3.2, 3.2, z_base=2.0, z_skirt=5.4, z_valley=8.0, z_apex=11.0))
    for bx, by in [(36.0, 30.0), (62.0, 16.0), (46.0, -18.0)]:
        parts.append(mirror_x_union(_hex_bolt_boss(bx, by, 2.6, 4.8, 10.6)))

    body = clip_flat_back(union_all(parts), z_min=0.0)
    body = apply_brooch_pin_channel(body, cx=0.0, cy=-2.0, length=32.0, width=5.5, depth=1.8)
    body = apply_magnet_pocket(body, cx=-16.0, cy=2.0, dia=8.2, depth=2.0)
    body = apply_magnet_pocket(body, cx=16.0, cy=2.0, dia=8.2, depth=2.0)
    return _ground(body)


def c017_p04_world_serpent_boot_buckle() -> mf.Manifold:
    """World-Serpent Tactical Boot Strap Buckle with dual 24mm slots & angular fang crest."""
    base = _buckle_frame_with_slots(66.0, 40.0, 8.0, slot_w=7.4, slot_h=24.0, slot_x_off=21.0, corner_cut=6.0, bevel=1.1)
    fang = mirror_x_union(_c_ribbon([[0.0, 12.0], [10.0, 0.0], [0.0, -12.0]], [3.0, 3.6, 3.0], prof_baroque_keel(4.5, 9.8, sharpness=0.78), n_s=24, n_u=14))
    return _ground(clip_flat_back(base + fang, z_min=0.0))


# ===========================================================================
# 9. C018 — DURANDAL (Palatinus Equinox — Schicksal Immortal Blades)
# ===========================================================================
def c018_h01_sovereign_valkyrie_winged_diadem() -> mf.Manifold:
    """Curved Schicksal Sovereign Valkyrie Winged Diadem with 4-tier swept wing feathers."""
    parts: list[mf.Manifold] = []
    # Noble sculpted golden diadem brow arch (-76..+76mm)
    brow_R = np.array([[0.0, 0.0], [22.0, -2.0], [46.0, -6.5], [68.0, -13.0], [78.0, -18.0]])
    parts.append(mirror_x_union(_c_ribbon(brow_R, [6.6, 5.8, 4.8, 3.8, 2.8], prof_concave_fluted_band(1.8, 7.6, 7.8, 5.0), n_s=48, n_u=18)))

    # Four dramatic swept Valkyrie Wing Feathers soaring upward/outward on each side!
    wing_specs = [
        ((14.0, 3.0), 46.0, 12.5, -52.0, 6.0, 8.6),
        ((26.0, -1.0), 54.0, 13.0, -64.0, 7.5, 8.4),
        ((38.0, -5.0), 50.0, 11.8, -74.0, 6.5, 7.8),
        ((50.0, -9.0), 38.0, 10.2, -84.0, 4.5, 7.2),
    ]
    for p0, L, W, ang, bend, zp in wing_specs:
        parts.append(mirror_x_union(_sculpted_feather(p0, L, W, ang, bend_mm=bend, z_foot=2.0, z_peak=zp, n_s=32, n_u=16)))

    # Towering Central Schicksal Sovereign Kite-Star Crest (Y = -8..+52mm)
    parts.append(make_orthogonal_4pt_star_mm(0.0, 18.0, 16.0, 34.0, 24.0, 6.2, 6.2, z_base=0.0, z_skirt=2.4, z_valley=6.2, z_apex=10.8))
    parts.append(make_beveled_diamond_bezel_mm(0.0, 12.0, 10.2, 14.5, 7.6, 11.0, 4.8, 7.4, z_base=0.0, z_skirt=2.4, z_ridge=9.6, z_groove=5.0))
    parts.append(make_faceted_diamond_gem_mm(0.0, 12.0, 4.2, 6.6, z_base=3.8, z_girdle=7.4, z_apex=11.6))
    for bx, by in [(18.0, -1.5), (36.0, -5.0), (54.0, -10.0)]:
        parts.append(mirror_x_union(make_domed_bead_mm(bx, by, 3.2, 3.2, z_base=0.0, z_foot=5.8, z_peak=8.6, n_ang=20, n_rad=7)))

    flat = clip_flat_back(union_all(parts), z_min=0.0)
    bridges = [
        (0.0, -1.0, 10.4, 2.5, 11.0, "y"),
        (-46.0, -6.5, 10.4, 2.5, 10.0, "y"),
        (46.0, -6.5, 10.4, 2.5, 10.0, "y"),
    ]
    return apply_mw99_dome_wrap(flat, r_horiz=80.0, r_vert=128.0, bridges=bridges, max_edge_mm=2.2)


def c018_h02_equinox_sun_moon_gorget() -> mf.Manifold:
    """
    Grand Equinox Sun-and-Moon Dual-Crest Chest Gorget (`symmetric=False` — Sun left, Moon right!).
    Asymmetric golden solar rays + crescent lunar arc framing a grand Palatinus beveled kite stone!
    """
    parts: list[mf.Manifold] = []
    # 1. Central Noble Gorget Shield Backing + Equatorial Celestial Ring
    parts.append(build_halo_ring_element(27.0, 34.0, z_thick=7.6, bevel=1.0, n_seg=72))
    shield = _beveled_poly(np.array([[0.0, 42.0], [26.0, 22.0], [26.0, -16.0], [0.0, -50.0], [-26.0, -16.0], [-26.0, 22.0]]), z_thick=7.2, bevel=1.4)
    parts.append(shield)

    # 2. LEFT HALF (-X): Radiant Golden Equinox Sunburst Rays (7 alternating solar spikes!)
    for k, deg in enumerate((115.0, 135.0, 155.0, 180.0, 205.0, 225.0, 245.0)):
        r_tip = 58.0 if (k % 2 == 1) else 47.0
        parts.append(_faceted_radial_spike(26.0, r_tip, deg, base_half_w=5.4 if (k % 2 == 1) else 3.8, z_thick=7.6, z_peak=10.2))
    # Solar ribbon flare sweeping left shoulder
    sun_flare = _c_ribbon([[-22.0, 24.0], [-42.0, 32.0], [-56.0, 16.0]], [3.6, 4.2, 2.0], prof_baroque_keel(2.0, 8.6, sharpness=0.65), n_s=32, n_u=16)
    parts.append(sun_flare)

    # 3. RIGHT HALF (+X): Sweeping Silver-Gold Lunar Crescent Arc + Twin Orbital Stars!
    cres_pts = []
    cres_hw = []
    for k in range(13):
        t = k / 12.0
        ang = math.radians(-68.0 + t * 136.0)
        rc = 45.0 + 3.0 * math.sin(t * math.pi)
        cres_pts.append([rc * math.cos(ang), rc * math.sin(ang)])
        cres_hw.append(1.8 + 6.8 * math.sin(t * math.pi))
    lunar_arc = _c_ribbon(cres_pts, cres_hw, prof_concave_fluted_band(2.0, 8.8, 9.2, 5.8), n_s=52, n_u=20)
    parts.append(lunar_arc)
    # Struts + twin faceted lunar stars anchoring crescent solidly to ring
    parts.append(_beveled_bar_2d((28.0, 0.0), (47.0, 0.0), width=5.2, z_thick=7.0, bevel=0.8))
    parts.append(_beveled_bar_2d((24.0, 18.0), (38.0, 28.0), width=4.4, z_thick=6.8, bevel=0.75))
    parts.append(_beveled_bar_2d((24.0, -18.0), (38.0, -28.0), width=4.4, z_thick=6.8, bevel=0.75))
    parts.append(make_orthogonal_4pt_star_mm(38.0, 28.0, 9.5, 12.5, 12.5, 3.4, 3.4, z_base=0.0, z_skirt=2.4, z_valley=5.6, z_apex=9.4))
    parts.append(make_orthogonal_4pt_star_mm(38.0, -28.0, 8.0, 10.5, 10.5, 3.0, 3.0, z_base=0.0, z_skirt=2.4, z_valley=5.4, z_apex=9.0))

    # 4. Grand Central Palatinus Beveled Kite Gem + Top/Bottom Cavalry Cross Finials
    parts.append(make_beveled_diamond_bezel_mm(0.0, 0.0, 17.0, 24.0, 13.0, 18.8, 9.0, 13.4, z_base=0.0, z_skirt=2.8, z_ridge=10.2, z_groove=5.4))
    parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 7.8, 11.8, z_base=4.2, z_girdle=7.8, z_apex=12.4))
    parts.append(make_orthogonal_4pt_star_mm(0.0, 42.0, 9.0, 13.0, 10.0, 3.6, 3.6, z_base=0.0, z_skirt=2.4, z_valley=5.6, z_apex=9.4))
    parts.append(make_domed_bead_mm(0.0, -45.0, 4.6, 4.6, z_base=0.0, z_foot=5.8, z_peak=9.2, n_ang=24, n_rad=8))

    body = clip_flat_back(union_all(parts), z_min=0.0)
    body = apply_brooch_pin_channel(body, cx=0.0, cy=0.0, length=32.0, width=5.5, depth=1.8)
    body = apply_magnet_pocket(body, cx=-16.0, cy=0.0, dia=8.2, depth=2.0)
    body = apply_magnet_pocket(body, cx=16.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground(body)


def c018_h03_curved_paladin_lamellar_pauldron() -> mf.Manifold:
    """
    Curved Palatinus Equinox Split-Wing Lamellar Shoulder Mantle (`~148 x 106 x 52 mm`, fits 2x on 1 plate!).
    Narrow stepped cavalry crest core with dramatic sweeping split-wing lamellar feathers & pierced wing slots!
    """
    parts: list[mf.Manifold] = []
    # 1. Narrow Stepped Cavalry Crest Core (3 cascading lamellar tiers, +/-24..28mm wide instead of a rounded dome!)
    tier_top = _beveled_poly(
        np.array([[0.0, 46.0], [26.0, 32.0], [24.0, 8.0], [0.0, 2.0], [-24.0, 8.0], [-26.0, 32.0]]),
        z_thick=10.8, bevel=1.8, z_base=0.0, center_peak_add=1.2,
    )
    tier_mid = _beveled_poly(
        np.array([[0.0, 14.0], [28.0, 6.0], [22.0, -16.0], [0.0, -22.0], [-22.0, -16.0], [-28.0, 6.0]]),
        z_thick=9.0, bevel=1.6, z_base=0.0, center_peak_add=0.9,
    )
    tier_bot = _beveled_poly(
        np.array([[0.0, -12.0], [22.0, -18.0], [12.0, -36.0], [0.0, -46.0], [-12.0, -36.0], [-22.0, -18.0]]),
        z_thick=7.4, bevel=1.4, z_base=0.0, center_peak_add=0.6,
    )
    parts.extend([tier_top, tier_mid, tier_bot])

    # 2. Dramatic Sweeping Split-Wing Lamellar Mantle Feathers soaring wide outward & upward with pierced wing gaps!
    # Upper sweeping wing arch + dramatic 3-feather fan extending to X = +/-74 mm, Y = +46 mm!
    wing_spar_up = _c_ribbon(
        [[14.0, 26.0], [42.0, 42.0], [74.0, 36.0]],
        [4.8, 5.4, 2.0], prof_concave_fluted_band(2.0, 9.8, 10.2, 6.4), n_s=36, n_u=18,
    )
    wing_spar_mid = _c_ribbon(
        [[18.0, 6.0], [48.0, 14.0], [74.0, 2.0]],
        [4.6, 5.2, 2.0], prof_concave_fluted_band(2.0, 9.0, 9.4, 5.8), n_s=36, n_u=18,
    )
    wing_spar_low = _c_ribbon(
        [[16.0, -14.0], [44.0, -16.0], [64.0, -32.0]],
        [4.2, 4.6, 1.8], prof_baroque_keel(2.0, 8.6, sharpness=0.72), n_s=32, n_u=16,
    )
    # Pierced inner wing rib tying the three soaring wing-lames cleanly at X = +/-40mm (creating dramatic open wing slots!)
    wing_tie = _c_ribbon(
        [[40.0, -16.0], [44.0, 12.0], [40.0, 40.0]],
        [3.6, 4.0, 3.6], prof_baroque_keel(2.0, 9.2, sharpness=0.70), n_s=32, n_u=16,
    )
    # Sweeping sculpted feather blades overlapping the outer tips
    f_up = _sculpted_feather((20.0, 30.0), 54.0, 12.5, -56.0, bend_mm=6.5, z_foot=2.4, z_peak=10.6, n_s=32, n_u=16)
    f_mid = _sculpted_feather((22.0, 8.0), 54.0, 12.5, -78.0, bend_mm=5.0, z_foot=2.4, z_peak=9.8, n_s=32, n_u=16)
    f_low = _sculpted_feather((18.0, -14.0), 46.0, 11.2, -112.0, bend_mm=-4.5, z_foot=2.4, z_peak=9.0, n_s=30, n_u=16)
    parts.append(mirror_x_union(wing_spar_up + wing_spar_mid + wing_spar_low + wing_tie + f_up + f_mid + f_low))

    # 3. Raised Golden Lamellar Chevron Borders + Sovereign Dorsal Lance-Spine + Equinox 4-pt Star + Pearls!
    for ry_c, z_base_r, z_top_r in ((12.0, 6.2, 12.4), (-14.0, 5.2, 10.8)):
        chev = _c_ribbon(
            [[-25.0, ry_c + 6.0], [-12.0, ry_c - 4.0], [0.0, ry_c - 8.0], [12.0, ry_c - 4.0], [25.0, ry_c + 6.0]],
            [2.6, 3.2, 3.6, 3.2, 2.6], prof_baroque_keel(z_base_r, z_top_r, sharpness=0.72), n_s=40, n_u=16,
        )
        parts.append(chev)
    spine = _c_ribbon([[0.0, -46.0], [0.0, -10.0], [0.0, 18.0], [0.0, 47.0]], [4.2, 7.2, 7.6, 3.6], prof_concave_fluted_band(4.8, 13.4, 13.4, 9.6), n_s=48, n_u=20)
    parts.append(spine)
    parts.append(make_orthogonal_4pt_star_mm(0.0, 18.0, 14.0, 22.0, 18.0, 5.2, 5.2, z_base=5.0, z_skirt=8.6, z_valley=11.4, z_apex=15.4))
    for rx_b, ry_b in [(20.0, 28.0), (42.0, 38.0), (44.0, 12.0), (40.0, -16.0)]:
        parts.append(mirror_x_union(make_domed_bead_mm(rx_b, ry_b, 3.2, 3.2, z_base=3.0, z_foot=7.8, z_peak=11.2, n_ang=20, n_rad=7)))

    flat = clip_flat_back(union_all(parts), z_min=0.0)
    bridges = [
        (0.0, 28.0, 14.0, 2.8, 12.0, "x"),
        (-42.0, 12.0, 14.0, 2.8, 12.0, "y"),
        (42.0, 12.0, 14.0, 2.8, 12.0, "y"),
    ]
    return apply_mw99_dome_wrap(flat, r_horiz=72.0, r_vert=98.0, bridges=bridges, max_edge_mm=2.5)


def c018_p01_knightly_lance_belt_buckle() -> mf.Manifold:
    """Noble Knightly Lance-Belt Buckle with Schicksal diamond spine & dual 28mm slots."""
    base = _buckle_frame_with_slots(82.0, 48.0, 8.2, slot_w=8.0, slot_h=29.0, slot_x_off=26.5, corner_cut=9.0, bevel=1.2)
    lance = make_orthogonal_4pt_star_mm(0.0, 0.0, 13.0, 22.0, 22.0, 5.0, 5.0, z_base=4.0, z_skirt=6.6, z_valley=8.4, z_apex=11.0)
    pearls = mirror_x_union(make_domed_bead_mm(35.0, 0.0, 3.2, 3.2, z_base=4.0, z_foot=7.4, z_peak=9.8, n_ang=20, n_rad=7))
    return _ground(clip_flat_back(base + lance + pearls, z_min=0.0))


def c018_p02_sovereign_armor_stud() -> mf.Manifold:
    """Sovereign Armor Stepped Diamond Stud with 4 corner pearls & flush stitch tunnel."""
    bezel = make_beveled_diamond_bezel_mm(0.0, 0.0, 12.5, 16.0, 9.4, 12.2, 6.2, 8.2, z_base=0.0, z_skirt=2.4, z_ridge=6.8, z_groove=4.2)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.4, 7.2, z_base=3.0, z_girdle=5.6, z_apex=8.4)
    pearls = mirror_x_union(make_domed_bead_mm(9.5, 0.0, 2.4, 2.4, z_base=0.0, z_foot=4.2, z_peak=6.6, n_ang=18, n_rad=6))
    body = clip_flat_back(bezel + gem + pearls, z_min=0.0)
    body = apply_recessed_stitch_tunnel(body, cx=0.0, cy=0.0, bar_width=3.0, bar_thick=1.2, tunnel_w=2.2, tunnel_h=1.4, pocket_len=2.2, axis="x")
    return _ground(body)


def c018_p03_equinox_cape_clasp() -> mf.Manifold:
    """Equinox Sun-Star Cape Clasp Medallion with brooch bay & magnet pocket."""
    ring = build_halo_ring_element(16.0, 21.5, z_thick=7.4, bevel=0.9, n_seg=56)
    core = mf.Manifold.cylinder(5.6, 18.0, 18.0, circular_segments=44)
    star = make_radial_star_mm(0.0, 0.0, n_points=8, r_outer_even=24.0, r_outer_odd=16.5, r_valley=8.0, z_base=2.8, z_skirt=5.4, z_valley=7.2, z_apex=10.2)
    body = clip_flat_back(ring + core + star, z_min=0.0)
    body = apply_brooch_pin_channel(body, cx=0.0, cy=0.0, length=26.0, width=5.4, depth=1.7)
    body = apply_magnet_pocket(body, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground(body)



def c018_h04_curved_palatinus_knee_crest() -> mf.Manifold:
    """Curved Openwork Winged Fleur-de-Lis Cavalier Knee-Crown (`~134 x 86 x 44 mm`)."""
    # Pierced heraldic winged crown silhouette (openwork wing arches + towering central lance-star!)
    arch = _c_ribbon([[-64.0, 6.0], [-36.0, 22.0], [0.0, 10.0], [36.0, 22.0], [64.0, 6.0]], [4.8, 6.4, 7.2, 6.4, 4.8], prof_concave_fluted_band(2.0, 8.8, 9.0, 5.6), n_s=52, n_u=18)
    lower = _c_ribbon([[-48.0, -8.0], [-24.0, -22.0], [0.0, -34.0], [24.0, -22.0], [48.0, -8.0]], [4.2, 5.2, 6.0, 5.2, 4.2], prof_baroque_keel(2.0, 8.4), n_s=44, n_u=16)
    w1 = mirror_x_union(_sculpted_feather((18.0, 14.0), 50.0, 13.5, -56.0, bend_mm=5.5, z_foot=2.4, z_peak=9.8, n_s=28, n_u=14))
    w2 = mirror_x_union(_sculpted_feather((20.0, -6.0), 44.0, 12.0, -118.0, bend_mm=-4.5, z_foot=2.4, z_peak=9.2, n_s=28, n_u=14))
    star = make_orthogonal_4pt_star_mm(0.0, 6.0, 20.0, 44.0, 42.0, 8.2, 8.2, z_base=0.0, z_skirt=3.4, z_valley=7.6, z_apex=12.6)
    flat = clip_flat_back(arch + lower + w1 + w2 + star, z_min=0.0)
    bridges = [(-34.0, 14.0, 12.0, 2.6, 10.5, "y"), (34.0, 14.0, 12.0, 2.6, 10.5, "y")]
    return apply_mw99_dome_wrap(flat, r_horiz=60.0, r_vert=96.0, bridges=bridges, max_edge_mm=2.3)


def c018_p04_paladin_gauntlet_plaque() -> mf.Manifold:
    """Schicksal Paladin Winged Gauntlet Plaque with twin recessed Z=0 stitch tunnels."""
    plate = _beveled_poly(np.array([[-28.0, -14.0], [0.0, -22.0], [28.0, -14.0], [26.0, 14.0], [0.0, 22.0], [-26.0, 14.0]]), z_thick=6.8, bevel=1.2)
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 16.0, 16.0, 16.0, 5.4, 5.4, z_base=3.0, z_skirt=5.6, z_valley=7.6, z_apex=10.2)
    body = clip_flat_back(plate + star, z_min=0.0)
    body = apply_recessed_stitch_tunnel(body, cx=-14.0, cy=0.0, bar_width=3.2, bar_thick=1.25, tunnel_w=2.4, tunnel_h=1.45, pocket_len=2.4, axis="y")
    body = apply_recessed_stitch_tunnel(body, cx=14.0, cy=0.0, bar_width=3.2, bar_thick=1.25, tunnel_w=2.4, tunnel_h=1.45, pocket_len=2.4, axis="y")
    return _ground(body)


# ===========================================================================
# 10. C019 — RITA ROSSWEISSE (Spina Astera / Argent Knight)
# ===========================================================================
def c019_h01_gothic_lace_rose_maid_crown() -> mf.Manifold:
    """Curved Gothic Lace-and-Rose Head-Maid Crown Crest with 3 sculpted 3-tier baroque roses!"""
    parts: list[mf.Manifold] = []
    # 1. Arched Gothic Lace-Headdress Band (-74..+74mm)
    band_R = np.array([[0.0, -2.0], [22.0, -3.5], [46.0, -7.5], [68.0, -14.0], [76.0, -18.5]])
    parts.append(mirror_x_union(_c_ribbon(band_R, [6.2, 5.6, 4.8, 3.8, 2.8], prof_concave_fluted_band(1.8, 7.2, 7.4, 4.8), n_s=48, n_u=18)))

    # 2. Scalloped Gothic Pierced Lace-Arch Frill rising along the crown rim!
    lace_specs = [(0.0, 6.0, 18.0, 28.0), (24.0, 2.5, 13.0, 22.0), (46.0, -2.0, 11.0, 16.0), (64.0, -8.5, 8.5, 11.0)]
    for lx, ly, lw, lh in lace_specs:
        arch = _c_ribbon([[lx - lw, ly - 3.0], [lx - 0.65 * lw, ly + 0.58 * lh], [lx, ly + lh], [lx + 0.65 * lw, ly + 0.58 * lh], [lx + lw, ly - 3.0]],
                         [2.2, 2.6, 2.8, 2.6, 2.2], prof_baroque_keel(1.6, 6.8, sharpness=0.50), n_s=32, n_u=14)
        parts.append(arch if lx == 0.0 else mirror_x_union(arch))
        # Delicate lace picot pearl at every arch peak!
        dot = make_domed_bead_mm(lx, ly + lh + 1.5, 2.6, 2.6, z_base=0.0, z_foot=4.8, z_peak=7.6, n_ang=18, n_rad=6)
        parts.append(dot if lx == 0.0 else mirror_x_union(dot))

    # 3. THREE Lush Multi-Petal Sculpted Baroque Roses (`_sculpted_rose`) + Thorny Leaves!
    parts.append(_sculpted_rose(0.0, 10.0, r_outer=17.5, z_base=0.0, z_peak=11.4, n_outer=7, n_mid=5, n_inner=4))
    parts.append(mirror_x_union(_sculpted_rose(28.0, 2.0, r_outer=11.8, z_base=0.0, z_peak=9.8, n_outer=6, n_mid=5, n_inner=3)))
    # Sculpted rose leaves framing the roses
    parts.append(mirror_x_union(_sculpted_feather((14.0, 14.0), 22.0, 9.5, -36.0, bend_mm=3.0, z_foot=1.8, z_peak=7.4, n_s=24, n_u=14)))
    parts.append(mirror_x_union(_sculpted_feather((36.0, -2.0), 22.0, 8.5, -72.0, bend_mm=3.0, z_foot=1.8, z_peak=7.0, n_s=24, n_u=14)))

    flat = clip_flat_back(union_all(parts), z_min=0.0)
    bridges = [
        (0.0, -2.0, 10.4, 2.5, 11.0, "y"),
        (-46.0, -7.5, 10.4, 2.5, 10.0, "y"),
        (46.0, -7.5, 10.4, 2.5, 10.0, "y"),
    ]
    return apply_mw99_dome_wrap(flat, r_horiz=80.0, r_vert=126.0, bridges=bridges, max_edge_mm=2.2)


def c019_h02_crimson_rose_astral_cameo_brooch() -> mf.Manifold:
    """
    Pierced Openwork Crimson-Rose & Sweeping Spina Astera Crescent-Star Filigree Brooch (`genus >= 6`, `symmetric=False`).
    Compact Ø33mm rose hub suspended inside an asymmetric concave-fluted astral crescent & thorny rose-vine lattice!
    """
    parts: list[mf.Manifold] = []
    # 1. Compact Ø34mm Circular Rose Seat Hub (cleanly carries flush 26mm brooch bay + twin Ø8.2mm magnets while leaving wide pierced filigree!)
    hub = mf.Manifold.cylinder(5.8, 17.2, 16.4, circular_segments=48)
    hub_rim = build_halo_ring_element(14.0, 17.6, z_thick=7.0, bevel=0.8, n_seg=48)
    parts.extend([hub, hub_rim])

    # 2. Sweeping Asymmetric Spina Astera Astral Crescent embracing left/bottom flank (breaking oval silhouette!)
    cres_pts: list[list[float]] = []
    cres_hw: list[float] = []
    for k in range(15):
        t = k / 14.0
        ang = math.radians(64.0 + t * 228.0)  # arches from upper-right-top (+64°) around far left (180°) to lower-right (292°)
        rc = 39.5 + 4.5 * math.sin(t * math.pi)
        cres_pts.append([rc * math.cos(ang), rc * math.sin(ang) + 2.0])
        cres_hw.append(1.8 + 5.8 * math.sin(t * math.pi))
    astral_crescent = _c_ribbon(cres_pts, cres_hw, prof_concave_fluted_band(1.8, 8.6, 9.0, 5.4), n_s=64, n_u=20)
    parts.append(astral_crescent)

    # 3. Pierced Intertwining Gothic Rose-Vine S-Scrolls sweeping dramatically out right & upper/lower flanks!
    vine_upper_R = _c_ribbon(
        [[8.0, 9.0], [28.0, 30.0], [46.0, 26.0], [50.0, 8.0], [34.0, -4.0], [8.0, -2.0]],
        [3.6, 4.0, 4.2, 3.8, 3.4, 3.6], prof_baroque_keel(1.8, 8.2, sharpness=0.62), n_s=52, n_u=18,
    )
    vine_lower_R = _c_ribbon(
        [[12.0, -8.0], [34.0, -14.0], [44.0, -30.0], [26.0, -44.0], [4.0, -40.0]],
        [3.2, 3.8, 4.0, 3.6, 3.0], prof_baroque_keel(1.8, 7.8, sharpness=0.62), n_s=44, n_u=18,
    )
    # Slender pierced Gothic rose-stem lattice struts suspending the central hub cleanly inside the crescent (genus >= 6!)
    for p_end in [(-42.0, 6.0), (-26.0, 34.0), (-28.0, -28.0), (14.0, -38.0), (16.0, 38.0)]:
        parts.append(_c_ribbon([[0.0, 0.0], [0.55 * p_end[0], 0.55 * p_end[1]], [p_end[0], p_end[1]]], [3.4, 2.8, 3.2], prof_baroque_keel(1.8, 7.2, sharpness=0.58), n_s=24, n_u=14))
    parts.extend([vine_upper_R, vine_lower_R])

    # 4. Dramatic Sweeping Thorny Rose Leaves & Spina Astera 4-pt Astral Stars breaking the silhouette!
    parts.append(_sculpted_feather((36.0, 24.0), 26.0, 10.5, -48.0, bend_mm=4.5, z_foot=1.8, z_peak=8.2, n_s=28, n_u=14))
    parts.append(_sculpted_feather((34.0, -22.0), 24.0, 9.8, -132.0, bend_mm=-4.0, z_foot=1.8, z_peak=7.8, n_s=26, n_u=14))
    parts.append(_sculpted_feather((-34.0, -20.0), 26.0, 10.0, 138.0, bend_mm=4.5, z_foot=1.8, z_peak=8.0, n_s=28, n_u=14))
    parts.append(_sculpted_feather((-30.0, 28.0), 24.0, 9.5, 42.0, bend_mm=-4.0, z_foot=1.8, z_peak=7.8, n_s=26, n_u=14))
    # Prominent Spina Astera 4-pt Stars crowning upper horn, far-right bloom & lower pendant tip!
    parts.append(make_orthogonal_4pt_star_mm(16.0, 42.0, 12.0, 18.0, 14.0, 4.2, 4.2, z_base=0.0, z_skirt=2.4, z_valley=6.0, z_apex=10.2))
    parts.append(make_orthogonal_4pt_star_mm(46.0, 12.0, 10.0, 14.0, 12.0, 3.6, 3.6, z_base=0.0, z_skirt=2.4, z_valley=5.6, z_apex=9.4))
    parts.append(make_orthogonal_4pt_star_mm(0.0, -48.0, 10.0, 15.0, 15.0, 3.8, 3.8, z_base=0.0, z_skirt=2.4, z_valley=5.8, z_apex=9.8))
    parts.append(_c_ribbon([[0.0, -15.0], [0.0, -32.0], [0.0, -48.0]], [3.8, 3.2, 3.6], prof_baroque_keel(1.8, 7.6), n_s=24, n_u=14))

    # 5. Grand Lush 3-Tier Sculpted Baroque Rose blooming right out of the pierced crescent center + pearls + bottom bail!
    parts.append(_sculpted_rose(0.0, 0.0, r_outer=21.5, z_base=2.8, z_peak=12.6, n_outer=8, n_mid=6, n_inner=4))
    for k in range(7):
        t = (k + 1) / 8.0
        a = math.radians(64.0 + t * 228.0)
        rc = 39.5 + 4.5 * math.sin(t * math.pi)
        parts.append(make_domed_bead_mm(rc * math.cos(a), rc * math.sin(a) + 2.0, 2.9, 2.9, z_base=2.0, z_foot=6.8, z_peak=9.8, n_ang=18, n_rad=6))
    parts.append(make_jump_ring_eyelet(0.0, -61.5, outer_r=5.2, hole_r=2.3, z_base=0.0, z_top=4.8, bevel=0.7))

    body = clip_flat_back(union_all(parts), z_min=0.0)
    # Clean rear mount rig fully contained inside the Ø33mm central rose hub!
    body = apply_brooch_pin_channel(body, cx=0.0, cy=0.0, length=26.0, width=5.4, depth=1.8)
    body = apply_magnet_pocket(body, cx=0.0, cy=-9.6, dia=8.2, depth=2.0)
    body = apply_magnet_pocket(body, cx=0.0, cy=9.6, dia=8.2, depth=2.0)
    return _ground(body)


def c019_h03_curved_rose_thorn_garter_buckle() -> mf.Manifold:
    """Curved Baroque Rose-Thorn Thigh-Garter Buckle contoured for adult thigh (r_horiz=68mm)."""
    parts: list[mf.Manifold] = []
    # Sweeping thorny interlocking vine garter frame (-54..+54mm) + solid horizontal spine bar for bridges
    v1_R = np.array([[0.0, 12.0], [18.0, 18.0], [38.0, 12.0], [54.0, 0.0], [38.0, -12.0], [18.0, -18.0], [0.0, -12.0]])
    parts.append(mirror_x_union(_c_ribbon(v1_R, [3.8, 4.2, 4.0, 4.6, 4.0, 4.2, 3.8], prof_concave_fluted_band(1.8, 7.6, 7.8, 5.0), n_s=56, n_u=18)))
    parts.append(_beveled_bar_2d((-50.0, 0.0), (50.0, 0.0), width=11.0, z_thick=5.2, bevel=0.8))
    # Solid center oval backing + flanking sharp rose thorns & leaves!
    parts.append(make_domed_bead_mm(0.0, 0.0, 18.0, 17.0, z_base=0.0, z_foot=4.4, z_peak=7.6, n_ang=32, n_rad=8))
    parts.append(mirror_x_union(_sculpted_feather((18.0, 6.0), 26.0, 9.5, -70.0, bend_mm=3.5, z_foot=1.8, z_peak=7.4, n_s=26, n_u=14)))
    parts.append(mirror_x_union(_sculpted_feather((18.0, -6.0), 26.0, 9.5, -110.0, bend_mm=-3.5, z_foot=1.8, z_peak=7.4, n_s=26, n_u=14)))
    # Sculpted baroque rose centerpiece + hanging teardrop jewel at -Y
    parts.append(_sculpted_rose(0.0, 0.0, r_outer=16.5, z_base=2.5, z_peak=11.0, n_outer=7, n_mid=5, n_inner=4))
    parts.append(make_faceted_diamond_gem_mm(0.0, -22.0, 5.2, 8.6, z_base=0.0, z_girdle=4.6, z_apex=8.2))

    flat = clip_flat_back(union_all(parts), z_min=0.0)
    bridges = [
        (-36.0, 0.0, 12.0, 2.5, 10.0, "y"),
        (36.0, 0.0, 12.0, 2.5, 10.0, "y"),
    ]
    return apply_mw99_dome_wrap(flat, r_horiz=68.0, r_vert=None, bridges=bridges, max_edge_mm=2.1)


def c019_p01_schicksal_rose_button() -> mf.Manifold:
    """Schicksal Carved Baroque Rose Coat Button with beaded bezel & Z=0 stitch tunnel."""
    disc = mf.Manifold.cylinder(4.8, 13.8, 13.2, circular_segments=40)
    rim = build_halo_ring_element(11.4, 14.0, z_thick=6.4, bevel=0.65, n_seg=44)
    rose = _sculpted_rose(0.0, 0.0, r_outer=10.4, z_base=2.5, z_peak=8.6, n_outer=6, n_mid=4, n_inner=3)
    body = clip_flat_back(disc + rim + rose, z_min=0.0)
    body = apply_recessed_stitch_tunnel(body, cx=0.0, cy=0.0, bar_width=3.2, bar_thick=1.25, tunnel_w=2.4, tunnel_h=1.45, pocket_len=2.4, axis="x")
    return _ground(body)


def c019_p02_scalloped_lace_cuff_plaque() -> mf.Manifold:
    """Gothic Scalloped Lace & Rose-Thorn Wrist Cuff Plaque with twin stitch tunnels."""
    base = _chamfered_box(58.0, 28.0, 5.6, bevel=0.9)
    # 5 gothic lace scallops along top edge + central diamond rose motif
    scallops = []
    for sx in (-20.0, -10.0, 0.0, 10.0, 20.0):
        scallops.append(make_domed_bead_mm(sx, 14.0, 5.4, 5.8, z_base=0.0, z_foot=4.4, z_peak=7.2, n_ang=20, n_rad=7))
    vine = mirror_x_union(_c_ribbon([[4.0, 0.0], [16.0, 4.5], [26.0, -2.0]], [2.4, 2.8, 2.0], prof_baroque_keel(4.0, 7.8), n_s=24, n_u=14))
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.2, 8.0, z_base=3.5, z_girdle=6.4, z_apex=9.2)
    body = clip_flat_back(union_all([base, vine, gem] + scallops), z_min=0.0)
    body = apply_recessed_stitch_tunnel(body, cx=-18.0, cy=-2.0, bar_width=3.2, bar_thick=1.25, tunnel_w=2.4, tunnel_h=1.45, pocket_len=2.4, axis="y")
    body = apply_recessed_stitch_tunnel(body, cx=18.0, cy=-2.0, bar_width=3.2, bar_thick=1.25, tunnel_w=2.4, tunnel_h=1.45, pocket_len=2.4, axis="y")
    return _ground(body)


def c019_p03_rose_thorn_ribbon_finial() -> mf.Manifold:
    """Baroque Rose-Thorn Spear Ribbon Finial with faceted diamond & reinforced top bail."""
    spear = _c_ribbon([[0.0, 14.0], [0.0, 0.0], [0.0, -14.0], [0.0, -24.0]], [4.6, 6.4, 4.2, 1.0], prof_baroque_keel(1.8, 6.8, sharpness=0.70), n_s=28, n_u=16)
    thorns = mirror_x_union(_sculpted_feather((4.0, 4.0), 13.0, 5.2, -135.0, bend_mm=-2.0, z_foot=1.8, z_peak=6.2, n_s=18, n_u=12))
    gem = make_faceted_diamond_gem_mm(0.0, 2.0, 4.4, 6.4, z_base=3.0, z_girdle=5.8, z_apex=8.4)
    bail = make_jump_ring_eyelet(0.0, 17.5, outer_r=4.2, hole_r=1.8, z_base=0.0, z_top=4.6, bevel=0.65)
    return _ground(clip_flat_back(spear + thorns + gem + bail, z_min=0.0))


def c019_h04_astral_rose_corset_clasp() -> mf.Manifold:
    """Openwork Baroque Rose-Wreath & Sweeping Lace-Ribbon Back Corset Clasp (zero rectangular slab!)."""
    # Pierced circular rose-wreath ring + sweeping symmetrical figure-8 ribbon lacing loops!
    wreath = build_halo_ring_element(22.0, 28.5, z_thick=8.2, bevel=1.0, n_seg=64)
    core = mf.Manifold.cylinder(5.8, 24.5, 24.5, circular_segments=48)
    rib_loop = _c_ribbon([[24.0, 12.0], [42.0, 26.0], [58.0, 13.0], [55.0, -12.0], [40.0, -25.0], [24.0, -12.0]],
                         [4.0, 4.6, 4.8, 4.6, 4.4, 3.8], prof_concave_fluted_band(2.0, 8.6, 8.8, 5.6), n_s=52, n_u=18)
    leaf_up = _sculpted_feather((20.0, 20.0), 34.0, 11.0, -48.0, bend_mm=4.0, z_foot=2.0, z_peak=8.6, n_s=26, n_u=14)
    leaf_dn = _sculpted_feather((20.0, -20.0), 34.0, 11.0, -132.0, bend_mm=-4.0, z_foot=2.0, z_peak=8.6, n_s=26, n_u=14)
    rose = _sculpted_rose(0.0, 0.0, r_outer=21.5, z_base=3.0, z_peak=12.6, n_outer=7, n_mid=5, n_inner=4)
    body = clip_flat_back(wreath + core + mirror_x_union(rib_loop + leaf_up + leaf_dn) + rose, z_min=0.0)
    body = apply_brooch_pin_channel(body, cx=0.0, cy=0.0, length=28.0, width=5.4, depth=1.8)
    body = apply_magnet_pocket(body, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground(body)



def c019_p04_spina_astera_hairpin() -> mf.Manifold:
    """Spina Astera Astral-Star & Rose-Leaf Hairpin with flush Z=0 hair-clip tunnel."""
    bar = _c_ribbon([[-30.0, 0.0], [0.0, 2.0], [30.0, 0.0]], [4.2, 6.2, 4.2], prof_concave_fluted_band(1.8, 7.0, 7.2, 4.8), n_s=36, n_u=16)
    star = make_radial_star_mm(0.0, 2.0, n_points=6, r_outer_even=13.5, r_outer_odd=9.0, r_valley=5.0, z_base=2.0, z_skirt=5.0, z_valley=7.0, z_apex=9.8)
    body = clip_flat_back(bar + star, z_min=0.0)
    body = _hair_clip_rear_cut(body, cx=0.0, cy=0.0, w=58.0, z_avail=6.0)
    return _ground(body)


# ===========================================================================
# 11. C020 — THERESA APOCALYPSE (Lunar Vow: Crimson Love)
# ===========================================================================
def c020_h01_crimson_vampire_rose_tiara() -> mf.Manifold:
    """
    Curved Crimson Gothic Vampire-Rose Crown Tiara (dome wrapped).
    Twin sweeping gothic bat-wing crown arches + central crimson rose + spiked cathedral spire!
    """
    parts: list[mf.Manifold] = []
    # 1. Arched Gothic Vampire Crown Band (-74..+74mm)
    band_R = np.array([[0.0, -4.0], [22.0, -5.0], [46.0, -9.0], [66.0, -15.5], [76.0, -21.0]])
    parts.append(mirror_x_union(_c_ribbon(band_R, [6.0, 5.4, 4.6, 3.6, 2.6], prof_concave_fluted_band(1.8, 7.2, 7.4, 4.8), n_s=48, n_u=18)))

    # 2. Sweeping Gothic Vampire Bat-Wing Tiara Arches flanking the center spire!
    bat_top_R = np.array([[10.0, 6.0], [26.0, 26.0], [46.0, 32.0], [64.0, 20.0], [72.0, 4.0]])
    bat_bot_R = np.array([[10.0, -2.0], [24.0, 8.0], [38.0, 2.0], [52.0, 6.0], [66.0, -8.0]])
    parts.append(mirror_x_union(_c_ribbon(bat_top_R, [3.6, 4.2, 4.0, 3.4, 2.2], prof_baroque_keel(1.8, 8.4, sharpness=0.68), n_s=44, n_u=18)))
    parts.append(mirror_x_union(_c_ribbon(bat_bot_R, [2.8, 3.0, 2.8, 2.6, 2.2], prof_baroque_keel(1.6, 6.8, sharpness=0.60), n_s=40, n_u=16)))
    # Bat-wing finger struts creating dramatic pierced gothic bat-wing windows!
    for (p0, p1) in [((26.0, 24.0), (24.0, 7.0)), ((45.0, 30.0), (39.0, 2.0)), ((60.0, 20.0), (53.0, 5.0))]:
        parts.append(mirror_x_union(_beveled_bar_2d(p0, p1, width=3.2, z_thick=6.2, bevel=0.65)))

    # 3. Towering Central Gothic Cathedral Spire + Sculpted Crimson Rose + Vampire Ruby!
    spire = _c_ribbon([[0.0, 4.0], [0.0, 28.0], [0.0, 54.0]], [8.8, 6.2, 1.2], prof_baroque_keel(2.0, 9.8, sharpness=0.76), n_s=36, n_u=18)
    parts.append(spire)
    parts.append(_sculpted_rose(0.0, 12.0, r_outer=16.0, z_base=1.5, z_peak=11.4, n_outer=7, n_mid=5, n_inner=4))
    parts.append(make_faceted_diamond_gem_mm(0.0, 34.0, 4.6, 8.2, z_base=3.0, z_girdle=7.0, z_apex=10.6))
    # Twin gothic fang drops along lower brow
    parts.append(mirror_x_union(_faceted_radial_spike(8.0, 20.0, -70.0, base_half_w=3.2, z_thick=6.2, z_peak=8.2)))

    flat = clip_flat_back(union_all(parts), z_min=0.0)
    bridges = [
        (0.0, -4.0, 10.4, 2.5, 11.0, "y"),
        (-46.0, -9.0, 10.4, 2.5, 10.0, "y"),
        (46.0, -9.0, 10.4, 2.5, 10.0, "y"),
    ]
    return apply_mw99_dome_wrap(flat, r_horiz=78.0, r_vert=122.0, bridges=bridges, max_edge_mm=2.2)


def c020_h02_oath_of_judah_gothic_cross_clasp() -> mf.Manifold:
    """
    Ornate Oath-of-Judah Gothic Golden-Cross Chest Clasp (flat Z=0, brooch + twin magnets).
    Iconic double-barred gothic cathedral cross with pierced arches & blooming crimson rose!
    """
    parts: list[mf.Manifold] = []
    # 1. Grand Vertical Gothic Cross Pillar (-56..+54) + Dual Oath-of-Judah Crossbars (Y=+14 & Y=+34)
    v_pillar = _c_ribbon([[0.0, -56.0], [0.0, -18.0], [0.0, 14.0], [0.0, 54.0]], [4.8, 7.6, 8.2, 5.2], prof_concave_fluted_band(2.0, 8.2, 8.2, 5.4), n_s=52, n_u=20)
    h_main = _c_ribbon([[-38.0, 14.0], [-18.0, 14.0], [18.0, 14.0], [38.0, 14.0]], [4.6, 7.2, 7.2, 4.6], prof_concave_fluted_band(2.0, 8.0, 8.0, 5.2), n_s=44, n_u=20)
    h_upper = _c_ribbon([[-22.0, 34.0], [0.0, 34.0], [22.0, 34.0]], [3.4, 4.8, 3.4], prof_baroque_keel(2.0, 7.6, sharpness=0.55), n_s=32, n_u=16)
    parts.extend([v_pillar, h_main, h_upper])

    # 2. Pointed Gothic Trefoil Cathedral Finials at all 4 main cross ends!
    for fx, fy, rx, ry in [(0.0, 54.0, 9.2, 12.0), (0.0, -56.0, 8.6, 12.5), (-38.0, 14.0, 11.0, 8.8), (38.0, 14.0, 11.0, 8.8)]:
        parts.append(make_orthogonal_4pt_star_mm(fx, fy, rx, ry, ry, 3.8, 3.8, z_base=0.0, z_skirt=2.4, z_valley=5.4, z_apex=9.0))

    # 3. Pierced Gothic Cathedral Arch Buttresses + Sweeping Vampire Bat-Wing Cross Mantles!
    arch_R = _c_ribbon([[8.0, 44.0], [28.0, 34.0], [34.0, 14.0], [26.0, -14.0], [8.0, -36.0]], [3.0, 3.6, 3.8, 3.4, 2.8], prof_baroque_keel(1.8, 7.6, sharpness=0.58), n_s=48, n_u=18)
    bat_w_R = _c_ribbon([[24.0, 20.0], [46.0, 34.0], [58.0, 18.0], [46.0, 2.0], [24.0, 4.0]], [3.0, 3.8, 3.6, 3.2, 2.6], prof_baroque_keel(1.8, 8.2, sharpness=0.65), n_s=40, n_u=16)
    parts.append(mirror_x_union(arch_R + bat_w_R))
    # Blooming 3-tier Crimson Vampire Rose right at the Oath-of-Judah heart (Y=+14)!
    parts.append(_sculpted_rose(0.0, 14.0, r_outer=19.5, z_base=3.0, z_peak=12.2, n_outer=7, n_mid=5, n_inner=4))
    # Faceted blood-ruby diamond on lower pillar
    parts.append(make_beveled_diamond_bezel_mm(0.0, -24.0, 10.0, 14.5, 7.4, 11.0, 4.8, 7.4, z_base=0.0, z_skirt=2.4, z_ridge=8.8, z_groove=4.8))
    parts.append(make_faceted_diamond_gem_mm(0.0, -24.0, 4.2, 6.6, z_base=3.6, z_girdle=6.8, z_apex=10.6))

    body = clip_flat_back(union_all(parts), z_min=0.0)
    body = apply_brooch_pin_channel(body, cx=0.0, cy=14.0, length=32.0, width=5.5, depth=1.8)
    body = apply_magnet_pocket(body, cx=0.0, cy=-16.0, dia=8.2, depth=2.0)
    body = apply_magnet_pocket(body, cx=0.0, cy=36.0, dia=8.2, depth=2.0)
    return _ground(body)


def c020_h03_blood_moon_heart_corset_buckle() -> mf.Manifold:
    """Openwork Twin Bat-Wing & Inverted Blood-Moon Crescent Heart Corset Clasp (zero rectangular slab!)."""
    parts: list[mf.Manifold] = []
    # 1. Twin dramatic pierced Vampire Bat-Wing corset lacing loops sweeping out to X = ±60mm!
    bat_top = _c_ribbon([[18.0, 14.0], [38.0, 34.0], [60.0, 22.0], [57.0, -6.0], [44.0, -23.0], [22.0, -18.0]],
                        [4.0, 4.8, 4.6, 4.2, 4.0, 3.6], prof_baroque_keel(2.0, 9.2, sharpness=0.68), n_s=52, n_u=18)
    lacing_bar = _beveled_bar_2d((44.0, -21.0), (44.0, 28.0), width=5.6, z_thick=7.6, bevel=0.9)
    parts.append(mirror_x_union(bat_top + lacing_bar))

    # 2. Twin Inverted Blood-Moon Crescents cradling the central Gothic Heart!
    cres_pts, cres_hw = [], []
    for k in range(13):
        t = k / 12.0
        ang = math.radians(-80.0 + t * 160.0)
        rc = 29.0
        cres_pts.append([rc * math.cos(ang), rc * math.sin(ang)])
        cres_hw.append(1.8 + 5.8 * math.sin(t * math.pi))
    cres_R = _c_ribbon(cres_pts, cres_hw, prof_concave_fluted_band(2.0, 8.8, 9.2, 5.8), n_s=48, n_u=18)
    parts.append(mirror_x_union(cres_R))
    # Bridge struts tying crescents solidly to heart bezel
    parts.append(_beveled_bar_2d((-30.0, 0.0), (30.0, 0.0), width=8.5, z_thick=6.4, bevel=0.8))

    # 3. Bold Sculpted Faceted Crimson Gothic Heart Centerpiece + Beveled Heart Bezel!
    heart_bezel = _faceted_heart(0.0, 0.0, 23.0, 22.0, z_base=0.0, z_girdle=7.8, z_peak=8.8, n_pts=56)
    heart_groove = _faceted_heart(0.0, 0.0, 18.8, 17.8, z_base=5.8, z_girdle=9.0, z_peak=12.2, n_pts=48)
    heart_gem = _faceted_heart(0.0, 0.0, 16.5, 15.6, z_base=4.8, z_girdle=8.2, z_peak=12.6, n_pts=56)
    parts.append((heart_bezel - heart_groove) + heart_gem)
    parts.append(make_orthogonal_4pt_star_mm(0.0, 22.5, 8.5, 15.0, 11.5, 3.4, 3.4, z_base=0.0, z_skirt=3.6, z_valley=6.8, z_apex=11.0))

    body = clip_flat_back(union_all(parts), z_min=0.0)
    body = apply_brooch_pin_channel(body, cx=0.0, cy=0.0, length=26.0, width=5.4, depth=1.8)
    body = apply_magnet_pocket(body, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground(body)



def c020_p01_bat_wing_hairclip() -> mf.Manifold:
    """Sculpted Gothic Bat-Wing Hairclip framing a faceted crimson heart + hair-clip tunnel."""
    w_top = _c_ribbon([[4.0, 2.0], [18.0, 12.0], [31.0, 8.0], [33.0, -4.0]], [3.6, 4.2, 3.4, 1.4], prof_baroque_keel(1.8, 7.2, sharpness=0.68), n_s=32, n_u=16)
    w_web = _beveled_poly(np.array([[2.0, 4.0], [17.0, 10.0], [30.0, 6.0], [23.0, -5.0], [14.0, -2.0], [8.0, -8.0], [2.0, -6.0]]), z_thick=5.4, bevel=0.8)
    heart = _faceted_heart(0.0, 0.0, 8.2, 8.0, z_base=0.0, z_girdle=5.8, z_peak=8.8, n_pts=40)
    body = clip_flat_back(mirror_x_union(w_top + w_web) + heart, z_min=0.0)
    body = _hair_clip_rear_cut(body, cx=0.0, cy=0.0, w=58.0, z_avail=5.8)
    return _ground(body)


def c020_p02_gothic_cathedral_chain_link() -> mf.Manifold:
    """Pointed Gothic Cathedral Arch Chain Link with twin closed end jump-ring eyelets."""
    # Pointed vesica-arch gothic link silhouette (22 x 40 mm)
    arch_R = _c_ribbon([[0.0, -15.0], [8.5, -7.0], [10.0, 0.0], [8.5, 7.0], [0.0, 15.0]], [2.4, 2.8, 3.0, 2.8, 2.4], prof_baroque_keel(1.6, 5.4, sharpness=0.60), n_s=32, n_u=14)
    eye_t = make_jump_ring_eyelet(0.0, 18.0, outer_r=4.2, hole_r=1.8, z_base=0.0, z_top=4.6, bevel=0.65)
    eye_b = make_jump_ring_eyelet(0.0, -18.0, outer_r=4.2, hole_r=1.8, z_base=0.0, z_top=4.6, bevel=0.65)
    cross_bar = _beveled_bar_2d((-8.5, 0.0), (8.5, 0.0), width=2.8, z_thick=5.0, bevel=0.55)
    return _ground(clip_flat_back(mirror_x_union(arch_R) + eye_t + eye_b + cross_bar, z_min=0.0))


def c020_p03_vampire_cross_dress_stud() -> mf.Manifold:
    """Crimson Vampire Heart-Cross Gothic Dress Stud with flush Z=0 stitch tunnel."""
    cross = make_orthogonal_4pt_star_mm(0.0, 0.0, 12.5, 15.0, 15.0, 5.2, 5.2, z_base=0.0, z_skirt=2.4, z_valley=5.0, z_apex=7.4)
    heart = _faceted_heart(0.0, 0.0, 6.8, 6.6, z_base=3.0, z_girdle=6.0, z_peak=8.6, n_pts=36)
    body = clip_flat_back(cross + heart, z_min=0.0)
    body = apply_recessed_stitch_tunnel(body, cx=0.0, cy=0.0, bar_width=3.0, bar_thick=1.2, tunnel_w=2.2, tunnel_h=1.4, pocket_len=2.2, axis="x")
    return _ground(body)


def c020_h04_curved_vampire_bat_choker() -> mf.Manifold:
    """Curved Gothic Vampire-Bat Choker Collar Crest cradling a faceted blood-ruby heart."""
    band_R = _c_ribbon([[0.0, 0.0], [22.0, 2.0], [44.0, 4.0], [58.0, 1.0]], [7.4, 6.4, 5.2, 3.8], prof_concave_fluted_band(2.0, 7.4, 7.6, 5.0), n_s=44, n_u=18)
    bat_R = _c_ribbon([[12.0, 4.0], [32.0, 20.0], [52.0, 14.0], [44.0, -4.0]], [3.8, 4.4, 3.6, 2.2], prof_baroque_keel(2.0, 8.6, sharpness=0.68), n_s=36, n_u=16)
    heart = _faceted_heart(0.0, -2.0, 15.0, 14.5, z_base=0.0, z_girdle=6.8, z_peak=11.6, n_pts=48)
    flat = clip_flat_back(mirror_x_union(band_R + bat_R) + heart, z_min=0.0)
    bridges = [(-36.0, 3.0, 12.0, 2.5, 10.0, "y"), (36.0, 3.0, 12.0, 2.5, 10.0, "y")]
    return apply_mw99_dome_wrap(flat, r_horiz=64.0, r_vert=None, bridges=bridges, max_edge_mm=2.1)


def c020_p04_crimson_rose_bow_clasp() -> mf.Manifold:
    """Crimson Rose Gothic Ribbon Bow Clasp with brooch bay & magnet pocket."""
    bow_R = _c_ribbon([[4.0, 2.0], [18.0, 14.0], [30.0, 8.0], [28.0, -8.0], [12.0, -10.0]], [3.8, 4.8, 4.6, 4.2, 3.4], prof_concave_fluted_band(1.8, 7.6, 7.8, 5.0), n_s=36, n_u=16)
    core = make_domed_bead_mm(0.0, 0.0, 15.0, 14.0, z_base=0.0, z_foot=4.2, z_peak=7.2, n_ang=28, n_rad=8)
    rose = _sculpted_rose(0.0, 0.0, r_outer=12.0, z_base=3.0, z_peak=10.2, n_outer=6, n_mid=4, n_inner=3)
    body = clip_flat_back(mirror_x_union(bow_R) + core + rose, z_min=0.0)
    body = apply_brooch_pin_channel(body, cx=0.0, cy=0.0, length=26.0, width=5.4, depth=1.75)
    body = apply_magnet_pocket(body, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground(body)



# ===========================================================================
# 12. Complete Character Build Specifications (`C011`–`C020`)
# ===========================================================================
def build_character_specs() -> list[dict]:
    return [
        {
            "code": "C011",
            "slug": "Aponia",
            "name": "Aponia (Flame-Chaser — Signet of Discipline)",
            "palette": ["#DFB858", "#2B3452"],
            "notes": (
                "Canonical Flame-Chaser Signet-of-Discipline gothic nun hardware kit: "
                "floating pierced gilded Butterfly-Halo crown (`H01`, `<= 222 mm` with `Ø3.25 mm` clear-rod socket) "
                "paired with universal headband rod clip (`P01`), ornate Discipline Rosary-Cross chest brooch (`H02`), "
                "curved nun-veil forehead crest (`H03`), plus golden discipline cross studs, pierced rosary links, and drops."
            ),
            "parts": [
                {"id": "H01", "slug": "Floating_Butterfly_Halo_Crown", "qty": 1, "hero": True, "is_halo": True, "curved": False, "symmetric": True, "infill_override": "100%", "plate_group": "main", "zone": "Floating Head Halo", "mount": "Integrated Ø3.25mm Teardrop Rod Socket (Pairs w/ P01)", "builder": c011_h01_butterfly_halo_crown},
                {"id": "H02", "slug": "Discipline_Rosary_Cross_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Chest / Bodice Center", "mount": "Flush 32mm Brooch Pin Bay + Twin Ø8x2mm Magnet Pockets", "builder": c011_h02_discipline_rosary_cross_brooch},
                {"id": "H03", "slug": "Curved_Nun_Veil_Forehead_Crest", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "plate_group": "main", "zone": "Forehead Veil Headband", "mount": "3x Hidden Underside MW_66 Wig-Clip Bridges", "builder": c011_h03_curved_nun_veil_forehead_crest},
                {"id": "H04", "slug": "Butterfly_Habit_Waist_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": True, "plate_group": "accent", "zone": "Nun Habit Waist Sash", "mount": "Dual Beveled 26mm Sash Slots + Center Ø8x2mm Magnet Pocket", "builder": c011_h04_butterfly_habit_waist_clasp},
                {"id": "H05", "slug": "Curved_Butterfly_Sleeve_Cuff", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "plate_group": "main", "zone": "Left & Right Habit Sleeves", "mount": "2x Hidden Underside 12mm Elastic Cord Bridges", "builder": c011_h05_curved_butterfly_sleeve_cuff},
                {"id": "P01", "slug": "Halo_Headband_Rod_Clip_Utility", "qty": 1, "curved": False, "shared_utility": True, "infill_override": "100%", "plate_group": "accent", "zone": "Headband Halo Receiver", "mount": "Support-Free Headband C-Clip + Ø3.25mm Rod Tower", "builder": c011_p01_halo_headband_clip},
                {"id": "P02", "slug": "Golden_Discipline_Cross_Stud", "qty": 6, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Habit Sleeves & Skirt Trim", "mount": "Flush Z=0 Recessed Sew-In Stitch Tunnel", "builder": c011_p02_discipline_cross_stud},
                {"id": "P03", "slug": "Pierced_Rosary_Chain_Link", "qty": 6, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Waist & Veil Rosary Chains", "mount": "Twin Closed End Jump-Ring Eyelets (Bail Only)", "builder": c011_p03_rosary_chain_link},
                {"id": "P04", "slug": "Gothic_Discipline_Rosary_Drop", "qty": 4, "curved": False, "symmetric": True, "plate_group": "accent", "zone": "Rosary & Hem Drop Finials", "mount": "Reinforced Top Jump-Ring Eyelet (Bail Only)", "builder": c011_p04_discipline_rosary_drop},
                {"id": "P05", "slug": "Nun_Mantle_Shoulder_Medallion", "qty": 2, "curved": False, "symmetric": True, "plate_group": "accent", "zone": "Nun Habit Shoulder Mantle", "mount": "Flush 26mm Brooch Pin Bay + Ø8x2mm Magnet Pocket", "builder": c011_p05_nun_mantle_medallion},
            ],
            "flagged": [
                {
                    "name": "Sheer Butterfly Energy Wings",
                    "print_qty": 2,
                    "ref_file": "04_aponia_direct_official_disciplinary_perdition.jpg",
                    "crop_frac": (0.00, 0.12, 1.00, 0.90),
                    "reason": "Translucent full-back butterfly wings require sheer fabric/PETG film outside solid FDM garment hardware scope (`H01` provides her wearable pierced gilded Butterfly-Halo crown).",
                }
            ],
        },
        {
            "code": "C012",
            "slug": "Eden",
            "name": "Eden (Flame-Chaser — Signet of Gold)",
            "palette": ["#DFB858", "#7A1E30"],
            "notes": (
                "Canonical Flame-Chaser Signet-of-Gold baroque opera hardware kit: "
                "curved Golden Treble-Harp & Wine-Chalice opera tiara (`H01`), "
                "baroque crimson-gold Musical-Lyre shoulder cloak brooch (`H02`), "
                "curved filigree opera wrist-fan bracelet (`H03`), plus beamed music-note hairpins, gown clasps, and pearled chalice drops."
            ),
            "parts": [
                {"id": "H01", "slug": "Treble_Harp_Chalice_Opera_Tiara", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "plate_group": "main", "zone": "Crown / Opera Tiara", "mount": "3x Hidden Underside MW_66 Wig-Clip Bridges", "builder": c012_h01_treble_harp_chalice_tiara},
                {"id": "H02", "slug": "Musical_Lyre_Shoulder_Cloak_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Shoulder Cloak / Bodice", "mount": "Flush 32mm Brooch Pin Bay + Twin Ø8x2mm Magnet Pockets", "builder": c012_h02_musical_lyre_cloak_brooch},
                {"id": "H03", "slug": "Curved_Opera_Wrist_Fan_Bracelet", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "plate_group": "main", "zone": "Left & Right Wrists", "mount": "2x Hidden Underside 12mm Elastic Cord Bridges", "builder": c012_h03_curved_opera_wrist_fan_bracelet},
                {"id": "H04", "slug": "Wine_Vine_Opera_Belt_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": True, "plate_group": "accent", "zone": "Opera Gown Waist Sash", "mount": "Dual Beveled 26mm Sash Slots + Center Ø8x2mm Magnet Pocket", "builder": c012_h04_wine_vine_opera_belt_buckle},
                {"id": "P01", "slug": "Golden_Music_Note_Hairpin", "qty": 2, "curved": False, "symmetric": False, "plate_group": "main", "zone": "Side Hair / Temple", "mount": "Flush Z=0 Rear Hair-Clip Tunnel", "builder": c012_p01_music_note_hairpin},
                {"id": "P02", "slug": "Baroque_Opera_Gown_Clasp", "qty": 2, "curved": False, "symmetric": True, "plate_group": "accent", "zone": "Waist & Cape Closure", "mount": "Flush 26mm Brooch Pin Bay + Ø8x2mm Magnet Pocket", "builder": c012_p02_baroque_gown_clasp},
                {"id": "P03", "slug": "Pearled_Chalice_Drop_Ornament", "qty": 4, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Gown Hem & Cloak Chains", "mount": "Reinforced Top Jump-Ring Eyelet (Bail Only)", "builder": c012_p03_pearled_chalice_drop},
                {"id": "P04", "slug": "Treble_Clef_Sleeve_Medallion", "qty": 2, "curved": False, "symmetric": False, "plate_group": "main", "zone": "Gown Sleeve Cuffs", "mount": "Flush 26mm Brooch Pin Bay + Ø8x2mm Magnet Pocket", "builder": c012_p04_treble_clef_sleeve_medallion},
            ],
            "flagged": [],
        },
        {
            "code": "C013",
            "slug": "Mobius",
            "name": "Mobius (Flame-Chaser — Signet of Infinity)",
            "palette": ["#D4B458", "#2E9E5B"],
            "notes": (
                "Canonical Flame-Chaser Signet-of-Infinity bio-baroque hardware kit: "
                "curved 5-spire Serpent-Ouroboros crown headband crest (`H01`), "
                "pierced Infinity-Serpent (`∞`) emerald chest medallion (`H02`), "
                "curved bio-lab vertebral choker clasp (`H03`), plus snake-fang hairclips, infinity belt buckles, and coiled serpent cuff rings."
            ),
            "parts": [
                {"id": "H01", "slug": "Serpent_Ouroboros_Crown_Crest", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "plate_group": "main", "zone": "Crown / Headband", "mount": "3x Hidden Underside MW_66 Wig-Clip Bridges", "builder": c013_h01_serpent_ouroboros_crown},
                {"id": "H02", "slug": "Infinity_Serpent_Emerald_Medallion", "qty": 1, "hero": True, "curved": False, "symmetric": True, "plate_group": "accent", "zone": "Chest / Bodice Center", "mount": "Flush 32mm Brooch Pin Bay + Twin Ø8x2mm Magnet Pockets", "builder": c013_h02_infinity_serpent_medallion},
                {"id": "H03", "slug": "Curved_Bio_Lab_Vertebral_Choker", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "plate_group": "main", "zone": "Neck Choker Front", "mount": "2x Hidden Underside 12mm Ribbon Bridges", "builder": c013_h03_curved_vertebral_choker_clasp},
                {"id": "H04", "slug": "Curved_Serpent_Scale_Bracer_Plaque", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "plate_group": "accent", "zone": "Left & Right Forearm Guards", "mount": "2x Hidden Underside 12mm Elastic Strap Bridges", "builder": c013_h04_curved_serpent_scale_bracer},
                {"id": "P01", "slug": "Snake_Fang_Hairclip", "qty": 2, "curved": False, "symmetric": True, "plate_group": "accent", "zone": "Side Hair / Bangs", "mount": "Flush Z=0 Rear Hair-Clip Tunnel", "builder": c013_p01_snake_fang_hairclip},
                {"id": "P02", "slug": "Infinity_Loop_Belt_Buckle", "qty": 2, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Waist & Coat Straps", "mount": "Dual Beveled 24mm Webbing Slots + Ø6x2mm Magnet Pocket", "builder": c013_p02_infinity_belt_buckle},
                {"id": "P03", "slug": "Coiled_Serpent_Cuff_Ring", "qty": 2, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Left & Right Sleeve Cuffs", "mount": "Twin Flush Z=0 Recessed Sew-In Stitch Tunnels", "builder": c013_p03_serpent_cuff_ring},
                {"id": "P04", "slug": "Ouroboros_Lab_Collar_Clasp", "qty": 2, "curved": False, "symmetric": True, "plate_group": "accent", "zone": "Lab-Coat Collar Points", "mount": "Flush Ø8x2mm Magnet Pocket + Twin Z=0 Stitch Tunnels", "builder": c013_p04_ouroboros_collar_clasp},
            ],
            "flagged": [
                {
                    "name": "Bio-Lab Serpent Claw & Tail Rig",
                    "print_qty": 1,
                    "ref_file": "01_mobius_direct_official_infinite_ourobo.jpg",
                    "crop_frac": (0.10, 0.35, 0.95, 0.98),
                    "reason": "Oversized articulated lab-serpent mechanical claw & tail assembly exceeds wearable garment hardware scope.",
                }
            ],
        },
        {
            "code": "C014",
            "slug": "Vill_V",
            "name": "Vill-V (Flame-Chaser — Signet of Helix)",
            "palette": ["#C99642", "#3A2B26"],
            "notes": (
                "Canonical Flame-Chaser Signet-of-Helix Victorian steampunk hardware kit: "
                "curved Top-Hat Clockwork Gear-and-Goggle crest with twin open riveted brass goggle lenses & 3 meshed spur gears (`H01`), "
                "mechanical Helix pocket-watch & double-helix spring-key chest brooch (`H02`), "
                "curved articulated steampunk knuckle-cuff (`H03`), plus clockwork gear coat buttons, hex brass rivets, and twin-gear strap buckles."
            ),
            "parts": [
                {"id": "H01", "slug": "Steampunk_TopHat_Gear_Goggle_Crest", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": False, "plate_group": "main", "zone": "Top-Hat Front / Forehead", "mount": "3x Hidden Underside Hat-Band / Wig-Clip Bridges", "builder": c014_h01_steampunk_goggle_gear_crest},
                {"id": "H02", "slug": "Helix_Pocket_Watch_Key_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": False, "plate_group": "main", "zone": "Chest / Lapel Fob", "mount": "Flush 28mm Brooch Pin Bay + Twin Ø8x2mm Magnet Pockets", "builder": c014_h02_helix_pocket_watch_key_brooch},
                {"id": "H03", "slug": "Curved_Steampunk_Knuckle_Cuff", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "plate_group": "accent", "zone": "Left & Right Forearm/Wrist", "mount": "2x Hidden Underside 12mm Elastic Strap Bridges", "builder": c014_h03_curved_steampunk_knuckle_cuff},
                {"id": "H04", "slug": "Double_Helix_Corset_Gear_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": False, "plate_group": "main", "zone": "Waist Corset Harness", "mount": "Dual Beveled 26mm Strap Slots + Center Ø8x2mm Magnet Pocket", "builder": c014_h04_double_helix_corset_buckle},
                {"id": "P01", "slug": "Clockwork_Gear_Coat_Button", "qty": 6, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Corset & Tailcoat Front", "mount": "Flush Z=0 Recessed Sew-In Stitch Tunnel", "builder": c014_p01_clockwork_gear_button},
                {"id": "P02", "slug": "Steampunk_Hex_Brass_Rivet_Stud", "qty": 8, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Harness & Hat Trim", "mount": "Flush Z=0 Recessed Sew-In Stitch Tunnel", "builder": c014_p02_hex_brass_rivet_stud},
                {"id": "P03", "slug": "Mechanical_Twin_Gear_Strap_Buckle", "qty": 2, "curved": False, "symmetric": False, "plate_group": "accent", "zone": "Waist & Thigh Leather Straps", "mount": "Dual Beveled 24mm Webbing Slots", "builder": c014_p03_mechanical_strap_buckle},
                {"id": "P04", "slug": "Brass_Escapement_Lapel_Pin", "qty": 2, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Tailcoat Collar Lapels", "mount": "Flush Ø8x2mm Magnet Pocket + Z=0 Stitch Tunnel", "builder": c014_p04_brass_escapement_lapel_pin},
            ],
            "flagged": [],
        },
        {
            "code": "C015",
            "slug": "Griseo",
            "name": "Griseo (Flame-Chaser — Signet of Stars)",
            "palette": ["#DFC068", "#4A7FD8"],
            "notes": (
                "Canonical Flame-Chaser Signet-of-Stars celestial artist hardware kit: "
                "curved Celestial Star-Palette & Paint-Brush hair-crown (`H01`), "
                "faceted Constellation-Star chest bow brooch (`H02`), "
                "ornate pierced Star-Compass beret & satchel clasp (`H03`), plus mini sculpted paint-tube charms, 5-point star buttons, and celestial ribbon finials."
            ),
            "parts": [
                {"id": "H01", "slug": "Star_Palette_Paintbrush_Hair_Crown", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": False, "plate_group": "main", "zone": "Crown / Beret Hairpiece", "mount": "3x Hidden Underside MW_66 Wig-Clip Bridges", "builder": c015_h01_star_palette_paintbrush_crown},
                {"id": "H02", "slug": "Constellation_Star_Chest_Bow_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": True, "plate_group": "accent", "zone": "Chest / Collar Bow", "mount": "Flush 32mm Brooch Pin Bay + Twin Ø8x2mm Magnet Pockets", "builder": c015_h02_constellation_star_bow_brooch},
                {"id": "H03", "slug": "Star_Compass_Beret_Satchel_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Beret / Paint Satchel", "mount": "Flush 28mm Brooch Pin Bay + Ø8x2mm Magnet Pocket", "builder": c015_h03_star_compass_beret_clasp},
                {"id": "H04", "slug": "Curved_Celestial_Arm_Ribbon_Cuff", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "plate_group": "main", "zone": "Left & Right Arm Ribbons", "mount": "2x Hidden Underside 12mm Elastic Strap Bridges", "builder": c015_h04_curved_celestial_arm_cuff},
                {"id": "P01", "slug": "Sculpted_Mini_Paint_Tube_Charm", "qty": 4, "curved": False, "symmetric": True, "plate_group": "accent", "zone": "Satchel & Waist Ribbon", "mount": "Reinforced Top Jump-Ring Eyelet (Bail Only)", "builder": c015_p01_mini_paint_tube_charm},
                {"id": "P02", "slug": "Constellation_Star_Garment_Button", "qty": 6, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Dress Bodice & Cuffs", "mount": "Flush Z=0 Recessed Sew-In Stitch Tunnel", "builder": c015_p02_constellation_star_button},
                {"id": "P03", "slug": "Celestial_Star_Ribbon_Finial", "qty": 4, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Back Ribbon Tails", "mount": "Reinforced Top Jump-Ring Eyelet (Bail Only)", "builder": c015_p03_celestial_ribbon_finial},
                {"id": "P04", "slug": "Starry_Paint_Satchel_Buckle", "qty": 2, "curved": False, "symmetric": True, "plate_group": "accent", "zone": "Satchel & Waist Straps", "mount": "Dual Beveled 24mm Strap Slots", "builder": c015_p04_starry_satchel_buckle},
            ],
            "flagged": [],
        },
        {
            "code": "C016",
            "slug": "Pardofelis",
            "name": "Pardofelis (Flame-Chaser — Signet of Reverie)",
            "palette": ["#E2B84A", "#5C4A78"],
            "notes": (
                "Canonical Flame-Chaser Signet-of-Reverie lucky-cat hardware kit: "
                "sculpted oversized Golden Cat-Bell & Lucky-Coin collar pendant (`H01`), "
                "playful geometric Paw-Coin treasure-pouch belt buckle (`H02`), "
                "curved Lucky-Cat hair-ribbon bell clip (`H03`), plus square-hole cat-coin drops, paw-pad hoodie zip-pulls, and mini cat-bell collar studs."
            ),
            "parts": [
                {"id": "H01", "slug": "Golden_Cat_Bell_Collar_Pendant", "qty": 1, "hero": True, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Collar / Neckline Center", "mount": "Top Collar Bail + Flush 28mm Brooch Bay + Twin Ø8x2mm Magnets", "builder": c016_h01_golden_cat_bell_collar_pendant},
                {"id": "H02", "slug": "Paw_Coin_Treasure_Belt_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Waist Treasure Pouch Belt", "mount": "Dual Beveled 26mm Belt Slots + Ø8x2mm Magnet Pocket", "builder": c016_h02_paw_coin_treasure_buckle},
                {"id": "H03", "slug": "Curved_Lucky_Cat_Ribbon_Bell_Clip", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "plate_group": "accent", "zone": "Hair / Ear-Bow Clips", "mount": "2x Hidden Underside MW_66 Hair-Clip Bridges", "builder": c016_h03_curved_lucky_cat_ribbon_clip},
                {"id": "H04", "slug": "Curved_Lucky_Coin_Wrist_Bangle", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "plate_group": "main", "zone": "Left & Right Wrists", "mount": "2x Hidden Underside 12mm Elastic Cord Bridges", "builder": c016_h04_curved_lucky_coin_wrist_bangle},
                {"id": "P01", "slug": "Lucky_Cat_Coin_Tassel_Drop", "qty": 6, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Cape & Waist Coin Chains", "mount": "Reinforced Top Jump-Ring Eyelet (Bail Only)", "builder": c016_p01_lucky_coin_tassel_drop},
                {"id": "P02", "slug": "Paw_Pad_Hoodie_Zip_Pull", "qty": 4, "curved": False, "symmetric": True, "plate_group": "accent", "zone": "Jacket & Boot Zippers", "mount": "Reinforced Top Jump-Ring Eyelet (Bail Only)", "builder": c016_p02_paw_hoodie_zip_pull},
                {"id": "P03", "slug": "Mini_Cat_Bell_Collar_Stud", "qty": 4, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Hoodie Trim & Cuffs", "mount": "Flush Z=0 Recessed Sew-In Stitch Tunnel", "builder": c016_p03_mini_cat_bell_stud},
                {"id": "P04", "slug": "Reverie_Treasure_Pouch_Clasp", "qty": 2, "curved": False, "symmetric": True, "plate_group": "accent", "zone": "Hip Treasure Pouch Flap", "mount": "Flush 26mm Brooch Pin Bay + Ø8x2mm Magnet Pocket", "builder": c016_p04_reverie_pouch_clasp},
            ],
            "flagged": [
                {
                    "name": "Furry Calico Cat Ears & Tail",
                    "print_qty": 1,
                    "ref_file": "01_pardofelis_direct_official_reverist_calico.jpg",
                    "crop_frac": (0.20, 0.00, 0.85, 0.45),
                    "reason": "Furry organic calico cat ears & tail are soft-goods/faux-fur items outside rigid FDM cosplay hardware scope.",
                }
            ],
        },
        {
            "code": "C017",
            "slug": "Kevin_Kaslana",
            "name": "Kevin Kaslana (Flame-Chaser — Signet of Deliverance)",
            "palette": ["#C4D4E4", "#245C88"],
            "notes": (
                "Canonical Flame-Chaser Signet-of-Deliverance cryo-knight trench-coat kit: "
                "curved Deliverance Jagged Cryo-Knight shoulder pauldron (`H01`), "
                "heavy World-Serpent geometric fang-cross belt buckle (`H02`), "
                "curved armored frost-blade forearm vambrace (`H03`), plus World Serpent angular lapel crests, trench-coat metal clasps, and cryo-knight cuff plates."
            ),
            "parts": [
                {"id": "H01", "slug": "Deliverance_Cryo_Shoulder_Pauldron", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "plate_group": "main", "zone": "Left Shoulder Armor", "mount": "3x Hidden Underside 14mm Elastic Strap Bridges", "builder": c017_h01_deliverance_cryo_pauldron},
                {"id": "H02", "slug": "World_Serpent_Fang_Belt_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Trench-Coat Waist Belt", "mount": "Dual Beveled 32mm Belt Slots + Center Ø8x2mm Magnet Pocket", "builder": c017_h02_world_serpent_fang_belt_buckle},
                {"id": "H03", "slug": "Curved_Frost_Blade_Forearm_Vambrace", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "plate_group": "accent", "zone": "Left & Right Forearms", "mount": "2x Hidden Underside 14mm Elastic Strap Bridges", "builder": c017_h03_curved_frost_blade_vambrace},
                {"id": "H04", "slug": "Deliverance_Chest_Collar_Gorget", "qty": 1, "hero": True, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Chest Harness / Collar", "mount": "Flush 32mm Brooch Pin Bay + Twin Ø8x2mm Magnet Pockets", "builder": c017_h04_deliverance_chest_collar_gorget},
                {"id": "P01", "slug": "World_Serpent_Lapel_Crest", "qty": 2, "curved": False, "symmetric": True, "plate_group": "accent", "zone": "Coat Collar Lapels", "mount": "Flush Ø8x2mm Magnet Pocket + Z=0 Stitch Tunnel", "builder": c017_p01_world_serpent_lapel_crest},
                {"id": "P02", "slug": "Deliverance_Trench_Coat_Clasp", "qty": 4, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Trench-Coat Front Closure", "mount": "Twin Flush Z=0 Recessed Sew-In Stitch Tunnels", "builder": c017_p02_deliverance_coat_clasp},
                {"id": "P03", "slug": "Cryo_Knight_Geometric_Cuff_Plate", "qty": 2, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Coat Sleeve Cuffs", "mount": "Twin Flush Z=0 Recessed Sew-In Stitch Tunnels", "builder": c017_p03_cryo_knight_cuff_plate},
                {"id": "P04", "slug": "World_Serpent_Boot_Strap_Buckle", "qty": 2, "curved": False, "symmetric": True, "plate_group": "accent", "zone": "Tactical Boots & Thigh Straps", "mount": "Dual Beveled 24mm Strap Slots", "builder": c017_p04_world_serpent_boot_buckle},
            ],
            "flagged": [],
        },
        {
            "code": "C018",
            "slug": "Durandal",
            "name": "Durandal (Palatinus Equinox)",
            "palette": ["#DFB854", "#365CA8"],
            "notes": (
                "Canonical Palatinus Equinox sovereign valkyrie armor kit: "
                "curved Schicksal Sovereign Valkyrie Winged Diadem (`H01`), "
                "asymmetric Grand Equinox Sun-and-Moon Dual-Crest chest gorget (`H02`), "
                "curved heavy 4-tier paladin lamellar shoulder pauldron (`H03`), plus knightly lance-belt buckles, sovereign diamond studs, and equinox cape clasps."
            ),
            "parts": [
                {"id": "H01", "slug": "Sovereign_Valkyrie_Winged_Diadem", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "plate_group": "main", "zone": "Crown / Forehead Diadem", "mount": "3x Hidden Underside MW_66 Wig-Clip Bridges", "builder": c018_h01_sovereign_valkyrie_winged_diadem},
                {"id": "H02", "slug": "Equinox_Sun_Moon_Chest_Gorget", "qty": 1, "hero": True, "curved": False, "symmetric": False, "plate_group": "main", "zone": "Chest / Collar Gorget", "mount": "Flush 32mm Brooch Pin Bay + Twin Ø8x2mm Magnet Pockets", "builder": c018_h02_equinox_sun_moon_gorget},
                {"id": "H03", "slug": "Curved_Paladin_Lamellar_Pauldron", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "plate_group": "accent", "zone": "Left & Right Shoulders", "mount": "3x Hidden Underside 14mm Elastic Strap Bridges", "builder": c018_h03_curved_paladin_lamellar_pauldron},
                {"id": "H04", "slug": "Curved_Palatinus_Knee_Greave_Crest", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "plate_group": "main", "zone": "Left & Right Armored Greaves", "mount": "2x Hidden Underside 14mm Elastic Strap Bridges", "builder": c018_h04_curved_palatinus_knee_crest},
                {"id": "P01", "slug": "Knightly_Lance_Belt_Buckle", "qty": 2, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Waist & Hip Armor Straps", "mount": "Dual Beveled 28mm Belt Slots", "builder": c018_p01_knightly_lance_belt_buckle},
                {"id": "P02", "slug": "Sovereign_Armor_Diamond_Stud", "qty": 8, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Bodice & Gauntlet Trim", "mount": "Flush Z=0 Recessed Sew-In Stitch Tunnel", "builder": c018_p02_sovereign_armor_stud},
                {"id": "P03", "slug": "Equinox_Twin_Cape_Clasp", "qty": 2, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Shoulder Cape Anchors", "mount": "Flush 26mm Brooch Pin Bay + Ø8x2mm Magnet Pocket", "builder": c018_p03_equinox_cape_clasp},
                {"id": "P04", "slug": "Paladin_Winged_Gauntlet_Plaque", "qty": 2, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Left & Right Gauntlets", "mount": "Twin Flush Z=0 Recessed Sew-In Stitch Tunnels", "builder": c018_p04_paladin_gauntlet_plaque},
            ],
            "flagged": [],
        },
        {
            "code": "C019",
            "slug": "Rita_Rossweisse",
            "name": "Rita Rossweisse (Spina Astera / Argent Knight)",
            "palette": ["#D8AE52", "#9A223A"],
            "notes": (
                "Canonical Schicksal Spina Astera / Argent Knight baroque rose hardware kit: "
                "curved Gothic Lace-and-Rose head-maid crown crest (`H01`), "
                "ornate Crimson-Rose & Astral-Star chest cameo brooch (`H02`), "
                "curved baroque rose-thorn thigh-garter buckle (`H03`), plus carved Schicksal rose buttons, scalloped lace cuff plaques, and rose-thorn finials."
            ),
            "parts": [
                {"id": "H01", "slug": "Gothic_Lace_Rose_Maid_Crown", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": False, "plate_group": "main", "zone": "Crown / Head-Maid Band", "mount": "3x Hidden Underside MW_66 Wig-Clip Bridges", "builder": c019_h01_gothic_lace_rose_maid_crown},
                {"id": "H02", "slug": "Crimson_Rose_Astral_Cameo_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": False, "plate_group": "accent", "zone": "Chest / Collar Center", "mount": "Flush 26mm Brooch Pin Bay + Twin Ø8x2mm Magnet Pockets", "builder": c019_h02_crimson_rose_astral_cameo_brooch},
                {"id": "H03", "slug": "Curved_Rose_Thorn_Garter_Buckle", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": False, "plate_group": "main", "zone": "Thigh Garter Front", "mount": "2x Hidden Underside 12mm Elastic Garter Bridges", "builder": c019_h03_curved_rose_thorn_garter_buckle},
                {"id": "H04", "slug": "Astral_Rose_Corset_Ribbon_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": False, "plate_group": "accent", "zone": "Waist / Back Corset Ribbon", "mount": "Dual Beveled 24mm Lacing Slots + Center Ø8x2mm Magnet Pocket", "builder": c019_h04_astral_rose_corset_clasp},
                {"id": "P01", "slug": "Schicksal_Rose_Coat_Button", "qty": 6, "curved": False, "symmetric": False, "plate_group": "accent", "zone": "Bodice & Dress Closure", "mount": "Flush Z=0 Recessed Sew-In Stitch Tunnel", "builder": c019_p01_schicksal_rose_button},
                {"id": "P02", "slug": "Scalloped_Lace_Cuff_Plaque", "qty": 2, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Left & Right Wrist Cuffs", "mount": "Twin Flush Z=0 Recessed Sew-In Stitch Tunnels", "builder": c019_p02_scalloped_lace_cuff_plaque},
                {"id": "P03", "slug": "Rose_Thorn_Ribbon_Finial", "qty": 4, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Waist & Back Ribbon Tails", "mount": "Reinforced Top Jump-Ring Eyelet (Bail Only)", "builder": c019_p03_rose_thorn_ribbon_finial},
                {"id": "P04", "slug": "Spina_Astera_Astral_Hairpin", "qty": 2, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Side Hair / Bun Pin", "mount": "Flush Z=0 Rear Hair-Clip Tunnel", "builder": c019_p04_spina_astera_hairpin},
            ],
            "flagged": [],
        },
        {
            "code": "C020",
            "slug": "Theresa_Apocalypse",
            "name": "Theresa Apocalypse (Lunar Vow: Crimson Love)",
            "palette": ["#B01D2E", "#DFB858"],
            "notes": (
                "Canonical Lunar Vow: Crimson Love gothic vampire-baroque hardware kit: "
                "curved Crimson Gothic Vampire-Rose bat-wing tiara (`H01`), "
                "ornate Oath-of-Judah gothic golden-cross chest clasp (`H02`), "
                "baroque Blood-Moon heart corset buckle (`H03`), plus sculpted bat-wing hairclips, gothic cathedral chain links, and vampire heart-cross dress studs."
            ),
            "parts": [
                {"id": "H01", "slug": "Crimson_Vampire_Rose_Crown_Tiara", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": False, "plate_group": "main", "zone": "Crown / Vampire Tiara", "mount": "3x Hidden Underside MW_66 Wig-Clip Bridges", "builder": c020_h01_crimson_vampire_rose_tiara},
                {"id": "H02", "slug": "Oath_Of_Judah_Gothic_Cross_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": False, "plate_group": "accent", "zone": "Chest / Bodice Center", "mount": "Flush 32mm Brooch Pin Bay + Twin Ø8x2mm Magnet Pockets", "builder": c020_h02_oath_of_judah_gothic_cross_clasp},
                {"id": "H03", "slug": "Blood_Moon_Heart_Corset_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Waist Corset Center", "mount": "Dual Beveled 24mm Corset Slots + Ø8x2mm Magnet Pocket", "builder": c020_h03_blood_moon_heart_corset_buckle},
                {"id": "H04", "slug": "Curved_Vampire_Bat_Choker_Crest", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "plate_group": "accent", "zone": "Neck Choker Front", "mount": "2x Hidden Underside 12mm Velvet Ribbon Bridges", "builder": c020_h04_curved_vampire_bat_choker},
                {"id": "P01", "slug": "Sculpted_Bat_Wing_Hairclip", "qty": 2, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Side Hair / Twin Clips", "mount": "Flush Z=0 Rear Hair-Clip Tunnel", "builder": c020_p01_bat_wing_hairclip},
                {"id": "P02", "slug": "Gothic_Cathedral_Chain_Link", "qty": 6, "curved": False, "symmetric": True, "plate_group": "accent", "zone": "Skirt & Sleeve Chains", "mount": "Twin Closed End Jump-Ring Eyelets (Bail Only)", "builder": c020_p02_gothic_cathedral_chain_link},
                {"id": "P03", "slug": "Vampire_Cross_Dress_Stud", "qty": 6, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Corset & Skirt Hem Trim", "mount": "Flush Z=0 Recessed Sew-In Stitch Tunnel", "builder": c020_p03_vampire_cross_dress_stud},
                {"id": "P04", "slug": "Crimson_Rose_Ribbon_Bow_Clasp", "qty": 2, "curved": False, "symmetric": False, "plate_group": "accent", "zone": "Back Bow & Skirt Bustle", "mount": "Flush 26mm Brooch Pin Bay + Ø8x2mm Magnet Pocket", "builder": c020_p04_crimson_rose_bow_clasp},
            ],
            "flagged": [],
        },
    ]


# ===========================================================================
# 13. Strict Cross-20-Character Anti-Clone & P* SHA Uniqueness Auditor
# ===========================================================================
_POPCOUNT_LUT = np.array([bin(i).count("1") for i in range(256)], dtype=np.uint8)


def _rasterize_xy_filled_masks(tm: trimesh.Trimesh, step_mm: float = 0.5, canvas_px: int = 512) -> tuple[list[np.ndarray], list[np.ndarray], int]:
    """
    Exact `step_mm` (0.5 mm/px) filled-triangle orthographic XY silhouette rasterization via PIL.ImageDraw.polygon.
    Returns (centroid_packed_rot4, bbox_packed_rot4, active_pixel_count) across all 4 cardinal rotations (0/90/180/270 deg).
    """
    half = canvas_px // 2
    verts_xy = np.asarray(tm.vertices[:, :2], dtype=np.float64)
    faces = np.asarray(tm.faces, dtype=np.int64)
    bb_c = 0.5 * (tm.bounds[0][:2] + tm.bounds[1][:2])

    im_bb = Image.new("L", (canvas_px, canvas_px), 0)
    draw = ImageDraw.Draw(im_bb)
    px = np.round((verts_xy[:, 0] - bb_c[0]) / step_mm + half).astype(int)
    py = np.round((verts_xy[:, 1] - bb_c[1]) / step_mm + half).astype(int)
    px = np.clip(px, 0, canvas_px - 1)
    py = np.clip(py, 0, canvas_px - 1)
    for f0, f1, f2 in faces:
        draw.polygon([(int(px[f0]), int(py[f0])), (int(px[f1]), int(py[f1])), (int(px[f2]), int(py[f2]))], fill=255, outline=255)

    mask_bb = np.asarray(im_bb, dtype=np.uint8) > 0
    ys, xs = np.nonzero(mask_bb)
    n_pix = int(len(xs))
    if n_pix > 0:
        dx = int(round(half - float(xs.mean())))
        dy = int(round(half - float(ys.mean())))
        mask_cent = np.zeros_like(mask_bb)
        xs2 = xs + dx
        ys2 = ys + dy
        valid = (xs2 >= 0) & (xs2 < canvas_px) & (ys2 >= 0) & (ys2 < canvas_px)
        mask_cent[ys2[valid], xs2[valid]] = True
    else:
        mask_cent = mask_bb

    cent_rots = [np.packbits(np.rot90(mask_cent, k)) for k in range(4)]
    bb_rots = [np.packbits(np.rot90(mask_bb, k)) for k in range(4)]
    return cent_rots, bb_rots, n_pix


def _packed_iou(a: np.ndarray, b: np.ndarray, na: int, nb: int) -> float:
    inter = int(_POPCOUNT_LUT[np.bitwise_and(a, b)].sum())
    union = na + nb - inter
    return float(inter) / float(max(union, 1))


def run_full_mw105_anti_clone_audit(series_root: Path) -> None:
    """
    Zero-trust cross-20-character audit across ALL 20 MW_105 characters (C001-C020, all 81 heroes):
      1. audit_series_distinctness (0 hero fingerprint collisions)
      2. Zero unflagged duplicate P* SHA-256 hashes (ignoring shared_utility=True)
      3. Exact 0.5mm filled-triangle XY silhouette rasterization IoU across 0/90/180/270 deg
         (BOTH centroid & bbox-center alignment, NO Z-extent skip!) + XYZ-centered 3,500-sample
         bidirectional 3D Chamfer distance across ALL 81 heroes in ALL 20 characters!
         Asserts 0 Batch-2-involved pairs >= 0.74 IoU!
    """
    dist = audit_series_distinctness(series_root)
    print(
        f"[MW_105 DISTINCTNESS] passed={dist['passed']} | chars={dist['characters_scanned']} | "
        f"heroes={dist['heroes_scanned']} | duplicates={len(dist['duplicates'])}",
        flush=True,
    )
    if not dist["passed"]:
        raise RuntimeError(f"MW_105 DISTINCTNESS FAILED: {dist['duplicates']}")

    heroes: list[dict] = []
    p_shas: dict[str, list[str]] = {}
    for char_dir in sorted(series_root.glob("C*")):
        man_p = char_dir / "ACCESSORY_MANIFEST.json"
        if not man_p.exists():
            continue
        man = json.loads(man_p.read_text(encoding="utf-8"))
        pid = man["project_id"]
        stl_dir = char_dir / "05_Final_STL_Under500k"
        for p in man.get("pieces", []):
            uid = p["id"]
            stl_p = stl_dir / p["file"]
            if not stl_p.exists():
                continue
            if uid.startswith("P") and not p.get("shared_utility", False):
                sha = hashlib.sha256(stl_p.read_bytes()).hexdigest()[:16]
                p_shas.setdefault(sha, []).append(f"{pid}:{uid}:{p['file']}")
            elif uid.startswith("H") and not p.get("optional_clean", False):
                tm = trimesh.load(stl_p, force="mesh")
                pts, _ = trimesh.sample.sample_surface(tm, 3500, seed=42)
                c_xyz = 0.5 * (tm.bounds[0] + tm.bounds[1])
                pts_c = np.asarray(pts, dtype=np.float64) - c_xyz
                cent_rots, bb_rots, n_pix = _rasterize_xy_filled_masks(tm, step_mm=0.5, canvas_px=512)
                heroes.append({
                    "pid": pid,
                    "label": f"{pid}:{uid} ({p['file']})",
                    "pts_c": pts_c,
                    "tree": cKDTree(pts_c),
                    "cent_rots": cent_rots,
                    "bb_rots": bb_rots,
                    "n_pix": n_pix,
                })

    dup_p = {k: v for k, v in p_shas.items() if len(v) > 1}
    print(f"[MW_105 P* SHA AUDIT] unique_non_shared_P={len(p_shas)} | duplicate_P_SHAs={len(dup_p)}", flush=True)
    if dup_p:
        raise RuntimeError(f"UNFLAGGED DUPLICATE P* SHAs DETECTED: {dup_p}")

    # Exhaustive exact 0.5mm filled-triangle XY IoU (all 4 rotations, centroid + bbox, NO Z-extent skip!)
    near_clones: list[str] = []
    watchlist: list[tuple[float, float, str]] = []
    max_iou_b2 = 0.0
    max_pair_b2 = ""
    min_sep_at_hi_iou = 999.0

    def _rot_pts_xy(pts: np.ndarray, k: int) -> np.ndarray:
        if k == 0:
            return pts
        out = pts.copy()
        if k == 1:
            out[:, 0], out[:, 1] = -pts[:, 1], pts[:, 0]
        elif k == 2:
            out[:, 0], out[:, 1] = -pts[:, 0], -pts[:, 1]
        elif k == 3:
            out[:, 0], out[:, 1] = pts[:, 1], -pts[:, 0]
        return out

    for i in range(len(heroes)):
        hi = heroes[i]
        ci0, bi0, ni = hi["cent_rots"][0], hi["bb_rots"][0], hi["n_pix"]
        for j in range(i + 1, len(heroes)):
            hj = heroes[j]
            if hi["pid"] == hj["pid"]:
                continue
            is_b2 = (hi["pid"] >= "MW_105-C011") or (hj["pid"] >= "MW_105-C011")
            if not is_b2:
                continue
            nj = hj["n_pix"]
            best_iou = 0.0
            best_cent = 0.0
            best_bb = 0.0
            best_k = 0
            for k in range(4):
                ic = _packed_iou(ci0, hj["cent_rots"][k], ni, nj)
                ib = _packed_iou(bi0, hj["bb_rots"][k], ni, nj)
                if ic > best_cent:
                    best_cent = ic
                if ib > best_bb:
                    best_bb = ib
                cur = max(ic, ib)
                if cur > best_iou:
                    best_iou = cur
                    best_k = k

            if best_iou > max_iou_b2:
                max_iou_b2 = best_iou
                max_pair_b2 = f"{hi['label']} <-> {hj['label']} (rot={best_k*90}deg)"

            if best_iou >= 0.68:
                # Full XYZ-centered 3,500-sample bidirectional Chamfer distance at 0 deg and best_k
                p_j_rot = _rot_pts_xy(hj["pts_c"], best_k)
                t_j_rot = hj["tree"] if best_k == 0 else cKDTree(p_j_rot)
                d12, _ = t_j_rot.query(hi["pts_c"], k=1)
                d21, _ = hi["tree"].query(p_j_rot, k=1)
                mean_sep = 0.5 * (float(np.mean(d12)) + float(np.mean(d21)))
                if best_iou >= 0.70 and mean_sep < min_sep_at_hi_iou:
                    min_sep_at_hi_iou = mean_sep
                msg = (
                    f"{hi['label']} <-> {hj['label']} "
                    f"(0.5mm_IoU={best_iou:.3f} [cent={best_cent:.3f}, bb={best_bb:.3f}, rot={best_k*90}deg], "
                    f"xyz_sep={mean_sep:.2f}mm)"
                )
                watchlist.append((best_iou, mean_sep, msg))
                if best_iou >= 0.74:
                    near_clones.append(msg)

    watchlist.sort(key=lambda x: -x[0])
    print(
        f"[MW_105 HERO 0.5mm EXACT ANTI-CLONE AUDIT] heroes={len(heroes)} (20 chars, all 4 rots, 0 skips) | "
        f"max_b2_IoU={max_iou_b2:.3f} (<0.74) | top_pair={max_pair_b2} | violations(>=0.74)={len(near_clones)}",
        flush=True,
    )
    for _, _, line in watchlist[:8]:
        print(f"    [TOP PAIR] {line}", flush=True)
    if near_clones:
        raise RuntimeError("NEAR-DUPLICATE HEROES DETECTED (>= 0.74 exact 0.5mm IoU):\n  - " + "\n  - ".join(near_clones))


# ===========================================================================
# 14. Main CLI Orchestrator
# ===========================================================================
def main() -> None:
    parser = argparse.ArgumentParser(description="Build MW_105 Honkai Impact 3rd Batch 2 (C011-C020)")
    parser.add_argument("--pull-refs", action="store_true", help="Pull canonical references before building")
    parser.add_argument("--pull-refs-only", action="store_true", help="Only pull canonical references and exit")
    parser.add_argument("--only", nargs="+", default=None, help="Subset of character codes, e.g. --only C011 C014")
    parser.add_argument("--no-blender", action="store_true", help="Skip Blender renders (debug only)")
    parser.add_argument("--audit-only", action="store_true", help="Run cross-series anti-clone & SHA audit only")
    args = parser.parse_args()

    t_start = time.time()
    series_root = get_series_root(SERIES_CODE)
    if args.audit_only:
        run_full_mw105_anti_clone_audit(series_root)
        return

    queries = get_mw105_b2_ref_queries()
    only_set = {c.upper() for c in args.only} if args.only else None

    if args.pull_refs or args.pull_refs_only:
        sel_q = [q for q in queries if (only_set is None or q.code.upper() in only_set)]
        proof_out = Path(tempfile.gettempdir()) / "mw105_b2_refs_proof.png"
        pull_series_references(SERIES_CODE, sel_q, proof_out=proof_out, max_imgs_per_char=6)
        if args.pull_refs_only:
            return

    specs = build_character_specs()
    if only_set is not None:
        specs = [s for s in specs if s["code"].upper() in only_set]

    results = []
    for spec in specs:
        res = run_series_character_build(
            SERIES_CODE,
            spec,
            render_blender=not args.no_blender,
            write_listing=True,
            strict_qa=True,
            rebuild_series_index_after=False,
        )
        results.append(res)

    idx_md = rebuild_series_index(SERIES_CODE)
    print(f"\n{'='*78}\n[MW_105 SERIES INDEX] {idx_md}", flush=True)
    run_full_mw105_anti_clone_audit(series_root)

    print(f"\nCompleted {len(results)} characters in {time.time() - t_start:.1f}s:")
    for r in results:
        b3 = r.get("bambu_3mf_profile") or {}
        print(
            f"  {r['project_id']} {r['character']:48s} | {r['total_unique_stls']:2d} STLs | "
            f"{r['total_printed_pieces']:2d} pcs | ~{r['total_full_costume_pla_g']:5.1f}g | "
            f"{b3.get('plate_count', '?')} plates | QA={'PASS' if r.get('qa_audit', {}).get('passed') else 'FAIL'}"
        )


if __name__ == "__main__":
    main()
