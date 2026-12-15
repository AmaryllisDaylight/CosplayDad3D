#!/usr/bin/env python3
"""
MW_105 — Honkai Impact 3rd Iconic Cast (`C001`–`C010`)
======================================================
Museum-Grade Zero-Tripo Procedural 3D Cosplay Accessory Kits (`@CosplayDad3D`)

Characters (10/10 Canonical Outfits — HoYoverse Baroque Crowns, Pauldrons & Filigree):
  - C001 Elysia         (Herrscher of Human: Ego / Miss Pink Elf)
  - C002 Kiana Kaslana  (Herrscher of Flamescion / Finality)
  - C003 Raiden Mei     (Herrscher of Thunder / Origin)
  - C004 Bronya Zaychik (Herrscher of Truth / Silverwing)
  - C005 Seele Vollerei (Veliona / Stygian Nymph)
  - C006 Fu Hua         (Azure Empyrea / Herrscher of Sentience)
  - C007 Vita           (Lone Planetfarer)
  - C008 Songque        (Jovial Deception: Shadowdimmer)
  - C009 Otto Apocalypse (Schicksal Overseer)
  - C010 Su             (Flame-Chaser — Signet of Bodhi)

Run:
  python scripts/mw105_hi3_c001_c010.py --pull-refs-only
  python scripts/mw105_hi3_c001_c010.py
  python scripts/mw105_hi3_c001_c010.py --only C001 C003
"""

from __future__ import annotations

import argparse
import math
import sys
import tempfile
import time
from pathlib import Path

import build123d as bd
import manifold3d as mf
import numpy as np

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
    _make_clean_underside_bridge,
    _offset_polygon_inward,
    _subdivide_polygon,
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
# 0. Canonical Reference Queries (`C001`–`C010`, Zero Alt-Skins)
# ===========================================================================
def get_mw105_ref_queries() -> list[CharacterRefQuery]:
    return [
        CharacterRefQuery(
            code="C001",
            slug="Elysia",
            name="Elysia (Herrscher of Human: Ego / Miss Pink Elf)",
            search_terms=["elysia"],
            extra_deny=[
                "peachy spring", "fanart", "gown", "luminous sands", "blossom bouquet",
                "seraphic bloom", "sweet memories", "hyperion", "anniversary",
                "lunar grace", "hi love elf", "messenger of love",
            ],
            wiki_titles=[
                "File:Elysia Herrscher of Human Ego Normal.png",
                "File:Elysia Herrscher of Human Ego Ultimate.png",
            ],
        ),
        CharacterRefQuery(
            code="C002",
            slug="Kiana_Kaslana",
            name="Kiana Kaslana (Herrscher of Flamescion / Finality)",
            search_terms=["kiana"],
            extra_deny=["time runner", "skin"],
            direct_urls=[
                ("official_flamescion_splash", "https://patchwiki.biligame.com/images/bh3/a/a8/1jy8sgwsgzxvlhcb8o8947yxiuoic29.png"),
                ("official_finality_full", "https://ldbndupsaerjtcndwoqq.supabase.co/storage/v1/object/public/valkfull/kiana_hofi.webp"),
                ("official_finality_splash", "https://patchwiki.biligame.com/images/bh3/9/93/mddh78454lyvzdr8z9mnx1jrflaokie.png"),
            ],
        ),
        CharacterRefQuery(
            code="C003",
            slug="Raiden_Mei",
            name="Raiden Mei (Herrscher of Thunder / Origin)",
            search_terms=["raiden mei", "herrscher of thunder"],
            direct_urls=[
                ("official_origin_full", "https://ldbndupsaerjtcndwoqq.supabase.co/storage/v1/object/public/valkfull/mei_hoo.webp"),
            ],
        ),
        CharacterRefQuery(
            code="C004",
            slug="Bronya_Zaychik",
            name="Bronya Zaychik (Herrscher of Truth / Silverwing)",
            search_terms=["bronya"],
            extra_deny=["outstanding attitude", "skin"],
            direct_urls=[
                ("official_truth_splash", "https://patchwiki.biligame.com/images/bh3/e/e9/hkjmoo928j7cko3den8xlk88yvzjrgw.png"),
                ("official_truth_full", "https://ldbndupsaerjtcndwoqq.supabase.co/storage/v1/object/public/valkfull/bronya_hotr.webp"),
                ("official_silverwing_splash", "https://patchwiki.biligame.com/images/bh3/d/de/qichk68mn45utk5e0q39ogowt9flw5i.png"),
            ],
        ),
        CharacterRefQuery(
            code="C005",
            slug="Seele_Vollerei",
            name="Seele Vollerei / Veliona (Stygian Nymph)",
            search_terms=["seele", "veliona", "stygian nymph"],
        ),
        CharacterRefQuery(
            code="C006",
            slug="Fu_Hua",
            name="Fu Hua (Azure Empyrea / Herrscher of Sentience)",
            search_terms=["fu hua", "fuhua", "azure empyrea"],
        ),
        CharacterRefQuery(
            code="C007",
            slug="Vita",
            name="Vita (Lone Planetfarer)",
            search_terms=["vita", "lone planetfarer"],
            direct_urls=[
                ("official_lone_planetfarer", "https://ldbndupsaerjtcndwoqq.supabase.co/storage/v1/object/public/valkfull/vita.webp"),
            ],
        ),
        CharacterRefQuery(
            code="C008",
            slug="Songque",
            name="Songque (Jovial Deception)",
            search_terms=["songque", "jovial deception"],
            direct_urls=[
                ("official_jovial_deception", "https://ldbndupsaerjtcndwoqq.supabase.co/storage/v1/object/public/valkfull/jd.webp"),
            ],
        ),
        CharacterRefQuery(
            code="C009",
            slug="Otto_Apocalypse",
            name="Otto Apocalypse (Schicksal Overseer)",
            search_terms=["otto apocalypse", "otto"],
        ),
        CharacterRefQuery(
            code="C010",
            slug="Su",
            name="Su (Flame-Chaser)",
            search_terms=["su"],
        ),
    ]


# ===========================================================================
# 1. Shared Bespoke Sculpting Helpers (Zero Flat Padding!)
# ===========================================================================
def _ground(m: mf.Manifold, center_xy: bool = True) -> mf.Manifold:
    bb = m.bounding_box()
    tx = -0.5 * (bb[0] + bb[3]) if center_xy else 0.0
    ty = -0.5 * (bb[1] + bb[4]) if center_xy else 0.0
    return m.translate([tx, ty, -bb[2]])


def _ribbon(
    pts_L,
    pts_R,
    prof,
    n_s: int = 56,
    n_u: int = 22,
    z_base: float = -1.0,
    min_tip_w: float = 0.9,
    name: str = "ribbon",
) -> mf.Manifold:
    return clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            pts_L,
            pts_R,
            prof,
            n_s=n_s,
            n_u=n_u,
            z_base=z_base,
            min_tip_w_mm=min_tip_w,
            name=name,
        )
    )


def _centerline_ribbon(
    center_pts,
    half_widths,
    prof,
    n_s: int = 56,
    n_u: int = 22,
    z_base: float = -1.0,
    min_tip_w: float = 0.9,
    name: str = "c_ribbon",
) -> mf.Manifold:
    """Build a C^2 sculpted ribbon from a centerline polyline + per-station half-widths."""
    pts = np.asarray(center_pts, dtype=np.float64)
    hws = np.asarray(half_widths, dtype=np.float64)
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
        lt = max(float(np.hypot(t[0], t[1])), 1e-9)
        nx, ny = -t[1] / lt, t[0] / lt
        L_pts[i] = [pts[i, 0] + hws[i] * nx, pts[i, 1] + hws[i] * ny]
        R_pts[i] = [pts[i, 0] - hws[i] * nx, pts[i, 1] - hws[i] * ny]
    return _ribbon(L_pts, R_pts, prof, n_s=n_s, n_u=n_u, z_base=z_base, min_tip_w=min_tip_w, name=name)


def _closed_oval_ribbon(
    cx: float,
    cy: float,
    rx_in: float,
    ry_in: float,
    rx_out: float,
    ry_out: float,
    prof,
    n_seg: int = 64,
    n_u: int = 22,
    z_base: float = -1.0,
    name: str = "oval_ring",
) -> mf.Manifold:
    ang = np.linspace(0.0, 2.0 * math.pi, n_seg, endpoint=False)
    ca, sa = np.cos(ang), np.sin(ang)
    inner = np.column_stack([cx + rx_in * ca, cy + ry_in * sa])
    outer = np.column_stack([cx + rx_out * ca, cy + ry_out * sa])
    return clip_flat_back_mm(
        build_closed_ring_ribbon_mm(inner, outer, prof, n_u=n_u, z_base=z_base, name=name)
    )


def _faceted_petal_or_leaf(
    length: float,
    width: float,
    z_foot: float = 1.6,
    z_peak: float = 6.8,
    sway: float = 0.0,
    sharpness: float = 0.65,
    n_s: int = 44,
    n_u: int = 22,
    name: str = "petal",
) -> mf.Manifold:
    """Sculpted C^2 pointed crystal petal / phoenix feather / lotus blade along +Y."""
    s = np.array([0.0, 0.14, 0.34, 0.56, 0.78, 0.92, 1.0])
    w = np.array([0.24, 0.72, 1.00, 0.92, 0.60, 0.28, 0.06]) * (0.5 * width)
    cx = sway * np.sin(s * math.pi)
    L_pts = np.column_stack([cx - w, s * length])
    R_pts = np.column_stack([cx + w, s * length])
    prof = prof_baroque_keel(
        z_foot=z_foot,
        z_peak_fn=lambda sv: z_peak * (0.72 + 0.28 * math.sin(min(sv * 1.1, 1.0) * math.pi * 0.85)) * (1.0 - 0.32 * (sv ** 1.6)),
        sharpness=sharpness,
    )
    return _ribbon(L_pts, R_pts, prof, n_s=n_s, n_u=n_u, z_base=-0.9, min_tip_w=0.95, name=name)


def _hair_clip_rear_tunnel(m: mf.Manifold, cx: float = 0.0, cy: float = 0.0, wide: bool = True) -> mf.Manifold:
    """Dead-flat Z=0 hidden hair-clip / pin bar tunnel (zero front breakthrough on Z>=4.5mm)."""
    return apply_recessed_stitch_tunnel(
        m,
        cx=cx,
        cy=cy,
        bar_width=5.4 if wide else 3.8,
        bar_thick=1.25,
        tunnel_w=8.8 if wide else 6.4,
        tunnel_h=1.95,
        pocket_len=3.0,
        axis="x",
    )


def _curved_wrap_clean(
    flat: mf.Manifold,
    r_horiz: float,
    r_vert: float | None,
    bridge_specs: list[tuple[float, float, float, float, float, str]],
    max_edge_mm: float = 2.2,
    base_embed: float = 1.6,
) -> mf.Manifold:
    """Attach clean pre-slotted underside bridges + apply 2-axis/1-axis MW_99 dome wrap."""
    brs = [
        _make_clean_underside_bridge(cx, cy, tun_w=tw, tun_h=th, length=ln, axis=ax, base_embed=base_embed)
        for (cx, cy, tw, th, ln, ax) in bridge_specs
    ]
    combined = union_all([flat] + brs) if brs else flat
    return apply_mw99_dome_wrap(combined, r_horiz=r_horiz, r_vert=r_vert, bridges=None, max_edge_mm=max_edge_mm)


def _faceted_teardrop_gem(
    cx: float,
    cy: float,
    rx: float,
    ry_top: float,
    ry_bot: float,
    z_base: float = 2.0,
    z_girdle: float = 5.4,
    z_apex: float = 9.2,
    name: str = "drop_gem",
) -> mf.Manifold:
    """8-facet pear/teardrop gemstone with crisp elongated upper point."""
    g = np.array([
        [cx, cy + ry_top],
        [cx - 0.56 * rx, cy + 0.42 * ry_top],
        [cx - rx, cy - 0.12 * ry_bot],
        [cx - 0.62 * rx, cy - 0.78 * ry_bot],
        [cx, cy - ry_bot],
        [cx + 0.62 * rx, cy - 0.78 * ry_bot],
        [cx + rx, cy - 0.12 * ry_bot],
        [cx + 0.56 * rx, cy + 0.42 * ry_top],
    ], dtype=np.float64)
    c = np.array([cx, cy - 0.10 * ry_bot])
    g_base = c + 1.04 * (g - c)
    g_tab = c + 0.32 * (g - c)
    return make_prism_from_rings(
        [g_base, g, g_tab],
        [z_base, z_girdle, z_apex - 0.5],
        close_bot_pt=[float(c[0]), float(c[1]), z_base],
        close_top_pt=[float(c[0]), float(c[1]), z_apex],
        name=name,
    )


def _reg_poly(n: int, rx: float, ry: float | None = None, phase_deg: float = 0.0, cx: float = 0.0, cy: float = 0.0) -> np.ndarray:
    ry_v = rx if ry is None else ry
    ang = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False) + math.radians(phase_deg)
    return _ensure_ccw(np.column_stack([cx + rx * np.cos(ang), cy + ry_v * np.sin(ang)]))


# ===========================================================================
# C001 — ELYSIA (Herrscher of Human: Ego / Miss Pink Elf)
# ===========================================================================
def c001_h01_elfin_crystal_tiara_crown() -> mf.Manifold:
    """Curved 2-tier elfin crystal-tiara veil crown with crystal-flower spire & pearl arches."""
    half_w = 74.0
    parts: list[mf.Manifold] = []

    # 1. Lower concave-fluted elven brow diadem band (continuous across X=0)
    xs = np.linspace(-half_w, half_w, 15)
    ys = 12.0 * np.cos(0.5 * math.pi * xs / half_w)
    hw = 5.6 - 1.4 * np.abs(xs / half_w)
    band = _ribbon(
        np.column_stack([xs, ys - hw]),
        np.column_stack([xs, ys + hw]),
        prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.2, z_rim_out=5.6, z_floor=4.0),
        n_s=88, n_u=24, name="ely_band",
    )
    parts.append(band)

    # 2. Sweeping upper crystal-wing filigree arches (mirrored L/R)
    arch_c = [(9.0, 29.0), (22.0, 33.5), (38.0, 27.5), (53.0, 17.5), (67.0, 6.0)]
    arch_hw = [3.0, 3.3, 2.8, 2.4, 2.0]
    arch_r = _centerline_ribbon(
        arch_c, arch_hw, prof_baroque_keel(z_foot=1.8, z_peak_fn=5.8, sharpness=0.62),
        n_s=56, n_u=20, name="ely_arch",
    )
    # Inner elfin scroll curl bridging brow band to upper arch
    scroll_c = [(13.0, 11.5), (19.0, 22.0), (30.0, 25.0), (36.0, 16.5), (46.0, 10.0), (57.0, 14.0)]
    scroll_hw = [2.4, 2.6, 2.4, 2.2, 2.3, 2.0]
    scroll_r = _centerline_ribbon(
        scroll_c, scroll_hw, prof_baroque_keel(z_foot=1.8, z_peak_fn=5.2, sharpness=0.58),
        n_s=52, n_u=18, name="ely_scroll",
    )
    # 3 radiating angled crystal lancet shards per wing
    shards_r = []
    for (sx, sy, ln, wd, rot) in [
        (15.0, 24.0, 24.0, 9.2, -16.0),
        (31.0, 22.5, 22.0, 8.6, -28.0),
        (47.0, 13.5, 19.0, 7.6, -42.0),
    ]:
        sh = _faceted_petal_or_leaf(ln, wd, z_foot=1.6, z_peak=6.2, sharpness=0.78, n_s=36, n_u=18)
        shards_r.append(sh.rotate([0.0, 0.0, rot]).translate([sx, sy, 0.0]))
    # Domed crystal pearls nestled along brow & upper arch
    pearls_r = union_all([
        make_domed_bead_mm(px, py, pr, pr, z_base=0.0, z_foot=2.4, z_peak=6.2, n_ang=22, n_rad=8)
        for (px, py, pr) in [
            (17.0, 12.0, 3.0), (32.0, 10.0, 2.7), (46.0, 7.5, 2.5),
            (60.0, 4.0, 2.3), (22.0, 34.0, 3.1), (38.0, 28.0, 2.7),
        ]
    ])
    parts.append(mirror_x_union(union_all([arch_r, scroll_r, pearls_r] + shards_r)))

    # 3. Towering central 4-point crystal-flower spire & deep-bezel faceted center gem!
    spire_center = _faceted_petal_or_leaf(38.0, 14.5, z_foot=2.0, z_peak=7.6, sharpness=0.80, n_s=44, n_u=22).translate([0.0, 18.0, 0.0])
    spire_side = _faceted_petal_or_leaf(27.0, 11.0, z_foot=1.8, z_peak=6.8, sharpness=0.76, n_s=38, n_u=20).rotate([0.0, 0.0, -34.0]).translate([4.5, 19.0, 0.0])
    crown_star = make_orthogonal_4pt_star_mm(0.0, 23.0, 14.0, 21.0, 13.0, 4.8, 4.8, z_base=0.0, z_skirt=2.2, z_valley=5.0, z_apex=8.2)
    center_bez = make_beveled_diamond_bezel_mm(0.0, 17.0, 9.5, 13.0, 6.8, 9.4, 3.8, 5.4, z_base=0.0, z_skirt=2.4, z_ridge=7.2, z_groove=4.4)
    center_gem = make_faceted_diamond_gem_mm(0.0, 17.0, 3.7, 5.3, z_base=2.4, z_girdle=5.6, z_apex=8.8)
    parts.extend([spire_center, mirror_x_union(spire_side), crown_star, center_bez, center_gem])

    flat = clip_flat_back_mm(union_all(parts))
    bridges = [
        (0.0, 12.0, 10.4, 2.6, 8.6, "y"),
        (-46.0, 6.5, 10.4, 2.6, 8.2, "y"),
        (46.0, 6.5, 10.4, 2.6, 8.2, "y"),
    ]
    return _curved_wrap_clean(flat, r_horiz=79.5, r_vert=135.0, bridge_specs=bridges, max_edge_mm=2.2)


def c001_h02_crystal_flower_chest_brooch() -> mf.Manifold:
    """Faceted 4-point Elysia crystal-flower chest brooch with baroque curls & lower teardrop finial."""
    parts: list[mf.Manifold] = []

    # Solid sculpted rose-octagonal core backplate (guarantees rock-solid rear brooch/magnet cavity)
    core_poly = _reg_poly(8, 22.0, 24.0, phase_deg=22.5)
    parts.append(_beveled_poly(core_poly, z_thick=5.4, bevel=1.2, bot_bevel=0.3, name="ely_br_core"))

    # 4 grand cardinal crystal-flower petals (C^2 sculpted acanthus crystal blades!)
    for (ang, ln, wd) in [(0.0, 38.0, 21.0), (180.0, 36.0, 20.0), (90.0, 34.0, 18.5), (-90.0, 34.0, 18.5)]:
        pet = _faceted_petal_or_leaf(ln, wd, z_foot=2.0, z_peak=8.2, sharpness=0.72, n_s=44, n_u=22)
        parts.append(pet.rotate([0.0, 0.0, ang]).translate([0.0, 0.0, 0.0]))

    # 4 crisp diagonal crystal star rays interleaved between petals
    parts.append(
        make_radial_star_mm(
            0.0, 0.0, n_points=4, r_outer_even=34.0, r_outer_odd=34.0, r_valley=12.5,
            z_base=0.0, z_skirt=2.4, z_valley=5.4, z_apex=9.2, phase_deg=45.0, name="ely_diag_star",
        )
    )

    # Mirrored baroque filigree scroll ribbons framing upper & lower crystal petals
    s_up = [(12.0, 24.0), (24.0, 28.0), (31.0, 18.0), (25.0, 7.0), (16.0, 6.0)]
    s_lo = [(12.0, -22.0), (26.0, -25.0), (30.0, -14.0), (21.0, -6.0)]
    curl_r = union_all([
        _centerline_ribbon(s_up, [2.6, 3.0, 2.7, 2.2, 2.0], prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.8, z_rim_out=6.0, z_floor=4.4), n_s=44, n_u=20),
        _centerline_ribbon(s_lo, [2.5, 2.8, 2.4, 2.0], prof_baroque_keel(z_foot=1.8, z_peak_fn=6.2, sharpness=0.65), n_s=40, n_u=18),
        make_domed_bead_mm(25.5, 22.0, 3.2, 3.2, z_base=0.0, z_foot=2.8, z_peak=7.2, n_ang=22, n_rad=8),
        make_domed_bead_mm(24.5, -18.5, 2.8, 2.8, z_base=0.0, z_foot=2.8, z_peak=6.8, n_ang=22, n_rad=8),
        make_jump_ring_eyelet(26.0, -28.0, outer_r=4.8, hole_r=2.0, z_base=0.0, z_top=4.6, bevel=0.7, n_seg=32),
    ])
    parts.append(mirror_x_union(curl_r))

    # Central deep-bezel octagonal frame + towering faceted Herrscher diamond crystal gem
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 14.5, 17.5, 10.6, 13.0, 6.2, 7.8, z_base=0.0, z_skirt=3.2, z_ridge=9.6, z_groove=5.8)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.0, 7.6, z_base=3.4, z_girdle=7.6, z_apex=11.4)
    # 4 cardinal prong pearls gripping the bezel
    prongs = union_all([
        make_domed_bead_mm(px, py, 2.6, 2.6, z_base=3.0, z_foot=6.8, z_peak=10.2, n_ang=20, n_rad=8)
        for (px, py) in [(0.0, 14.8), (0.0, -14.8), (12.0, 0.0), (-12.0, 0.0)]
    ])
    # Lower crystal teardrop finial + reinforced chain drop eyelet
    drop_stem = _beveled_bar_2d((0.0, -28.0), (0.0, -40.0), width=5.6, z_thick=5.4, bevel=0.8)
    drop_gem = _faceted_teardrop_gem(0.0, -40.0, 6.2, 9.5, 7.5, z_base=0.0, z_girdle=4.8, z_apex=8.2)
    bot_eye = make_jump_ring_eyelet(0.0, -50.0, outer_r=4.6, hole_r=2.0, z_base=0.0, z_top=4.6, bevel=0.7, n_seg=32)
    parts.extend([bez, gem, prongs, drop_stem, drop_gem, bot_eye])

    full = clip_flat_back_mm(union_all(parts))
    full = apply_brooch_pin_channel(full, cx=0.0, cy=0.0, length=32.0, width=5.6, depth=1.75)
    full = apply_magnet_pocket(full, cx=0.0, cy=14.0, dia=8.2, depth=2.0)
    full = apply_magnet_pocket(full, cx=0.0, cy=-14.0, dia=8.2, depth=2.0)
    return _ground(full)


def c001_h03_pierced_diamond_corset_clasp() -> mf.Manifold:
    """Pierced openwork diamond corset link-chain clasp with central crystal rosette & 4 chain eyelets."""
    parts: list[mf.Manifold] = []

    # Central solid diamond rosette backing + deep V-groove bezel & faceted gem
    parts.append(make_beveled_diamond_bezel_mm(0.0, 0.0, 18.0, 21.0, 13.0, 15.2, 7.4, 9.0, z_base=0.0, z_skirt=2.6, z_ridge=8.2, z_groove=4.6))
    parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 7.2, 8.8, z_base=2.8, z_girdle=6.2, z_apex=9.6))
    parts.append(make_orthogonal_4pt_star_mm(0.0, 0.0, 24.0, 23.0, 23.0, 6.0, 6.0, z_base=0.0, z_skirt=2.0, z_valley=4.8, z_apex=7.4))

    # Mirrored pierced kite-lozenge openwork corset frames (strictly CCW so kite_o & kite_i match winding!)
    kite_o = _ensure_ccw(np.array([[18.0, 0.0], [34.0, 16.0], [52.0, 0.0], [34.0, -16.0]], dtype=np.float64))
    kite_i = _offset_polygon_inward(kite_o, 5.0)
    kite_m = 0.5 * (kite_o + kite_i)
    frame_r = make_beveled_frame_ring(kite_o, kite_m, kite_i, z_base=0.0, z_outer_lip=2.2, z_ridge=6.8, z_inner_lip=2.2, name="ely_kite")

    # Sweeping sculpted S-scroll wings embracing top & bottom of the pierced kite (connecting cleanly into central bezel!)
    s_top = [(7.0, 10.0), (18.0, 18.0), (32.0, 21.0), (44.0, 16.5), (50.0, 5.0)]
    s_bot = [(7.0, -10.0), (18.0, -18.0), (32.0, -21.0), (44.0, -16.5), (50.0, -5.0)]
    rib_top = _centerline_ribbon(s_top, [2.6, 2.8, 3.0, 2.6, 2.2], prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.8, z_rim_out=6.0, z_floor=4.3), n_s=48, n_u=20)
    rib_bot = _centerline_ribbon(s_bot, [2.6, 2.8, 3.0, 2.6, 2.2], prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.8, z_rim_out=6.0, z_floor=4.3), n_s=48, n_u=20)
    # Inner floating crystal diamond node bridged solidly to the kite vertices
    bridge_h = _beveled_bar_2d((18.0, 0.0), (50.0, 0.0), width=4.6, z_thick=5.2, bevel=0.75)
    mid_gem = make_faceted_diamond_gem_mm(34.0, 0.0, 5.2, 6.2, z_base=0.0, z_girdle=4.6, z_apex=7.6)
    pearls_r = union_all([
        make_domed_bead_mm(px, py, 2.6, 2.6, z_base=0.0, z_foot=2.4, z_peak=6.4, n_ang=20, n_rad=8)
        for (px, py) in [(34.0, 15.5), (34.0, -15.5), (52.5, 0.0), (19.0, 0.0)]
    ])
    # Top & bottom outer chain link eyelets for corset chain draping
    eye_r = union_all([
        make_jump_ring_eyelet(54.5, 6.5, outer_r=4.6, hole_r=2.0, z_base=0.0, z_top=4.6, bevel=0.7, n_seg=32),
        make_jump_ring_eyelet(54.5, -6.5, outer_r=4.6, hole_r=2.0, z_base=0.0, z_top=4.6, bevel=0.7, n_seg=32),
    ])
    parts.append(mirror_x_union(union_all([frame_r, rib_top, rib_bot, bridge_h, mid_gem, pearls_r, eye_r])))

    full = clip_flat_back_mm(union_all(parts))
    full = apply_magnet_pocket(full, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    full = apply_recessed_stitch_tunnel(full, cx=-34.0, cy=0.0, bar_width=3.2, bar_thick=1.25, tunnel_w=2.4, tunnel_h=1.55, pocket_len=2.2, axis="x")
    full = apply_recessed_stitch_tunnel(full, cx=34.0, cy=0.0, bar_width=3.2, bar_thick=1.25, tunnel_w=2.4, tunnel_h=1.55, pocket_len=2.2, axis="x")
    return _ground(full)


def c001_p01_elfin_star_hairpin() -> mf.Manifold:
    """Elfin 4-point star crystal hairpin with curved scroll wings & flush rear hair-clip tunnel."""
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 22.0, 14.0, 14.0, 5.2, 5.2, z_base=0.0, z_skirt=2.2, z_valley=5.0, z_apex=7.2)
    wing_c = [(5.0, 5.0), (14.0, 10.5), (23.0, 7.5), (27.0, 0.0)]
    wing_r = _centerline_ribbon(wing_c, [2.4, 2.6, 2.2, 1.8], prof_baroque_keel(z_foot=1.8, z_peak_fn=5.4, sharpness=0.62), n_s=36, n_u=16)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.4, 5.4, z_base=2.0, z_girdle=5.4, z_apex=8.2)
    pearls = mirror_x_union(make_domed_bead_mm(13.5, 9.5, 2.2, 2.2, z_base=0.0, z_foot=2.4, z_peak=6.0, n_ang=18, n_rad=6))
    full = clip_flat_back_mm(union_all([star, mirror_x_union(wing_r), gem, pearls]))
    full = _hair_clip_rear_tunnel(full, cx=0.0, cy=0.0, wide=False)
    return _ground(full)


def c001_p02_crystal_dress_stud() -> mf.Manifold:
    """Beveled diamond crystal dress stud with corner pearls & flush Z=0 stitch tunnel."""
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 10.5, 13.5, 7.4, 9.6, 4.2, 5.6, z_base=0.0, z_skirt=2.4, z_ridge=6.2, z_groove=4.2)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.0, 5.4, z_base=2.2, z_girdle=5.0, z_apex=7.4)
    pearls = union_all([
        make_domed_bead_mm(px, py, 1.9, 1.9, z_base=0.0, z_foot=2.2, z_peak=5.6, n_ang=16, n_rad=6)
        for (px, py) in [(0.0, 11.2), (0.0, -11.2), (8.6, 0.0), (-8.6, 0.0)]
    ])
    full = clip_flat_back_mm(bez + gem + pearls)
    full = apply_recessed_stitch_tunnel(full, cx=0.0, cy=0.0, bar_width=3.0, bar_thick=1.2, tunnel_w=2.3, tunnel_h=1.45, pocket_len=2.1, axis="y")
    return _ground(full)


def c001_p03_ribbon_crystal_finial() -> mf.Manifold:
    """Faceted crystal spearhead ribbon drop finial with scrolled cap & top jump-ring eyelet."""
    body = _faceted_petal_or_leaf(28.0, 16.0, z_foot=1.8, z_peak=6.4, sharpness=0.78, n_s=36, n_u=18).rotate([0.0, 0.0, 180.0]).translate([0.0, 8.0, 0.0])
    cap = make_beveled_diamond_bezel_mm(0.0, 4.0, 8.4, 6.2, 5.8, 4.2, 3.0, 2.2, z_base=0.0, z_skirt=2.0, z_ridge=5.8, z_groove=3.8)
    pearls = mirror_x_union(make_domed_bead_mm(6.5, 4.0, 2.0, 2.0, z_base=0.0, z_foot=2.2, z_peak=5.6, n_ang=16, n_rad=6))
    eye = make_jump_ring_eyelet(0.0, 12.2, outer_r=4.6, hole_r=2.1, z_base=0.0, z_top=4.8, bevel=0.7, n_seg=32)
    return _ground(clip_flat_back_mm(body + cap + pearls + eye))


def c001_h04_curved_elfin_armlet_cuff() -> mf.Manifold:
    """Curved upper-arm Elysia elfin crystal armlet cuff with twin filigree arches & crystal-lotus bloom."""
    half_w = 60.0
    xs = np.linspace(-half_w, half_w, 15)
    ys_u = 16.0 + 4.0 * np.cos(0.5 * math.pi * xs / half_w)
    ys_l = -16.0 - 4.0 * np.cos(0.5 * math.pi * xs / half_w)
    hw = 4.2 - 0.8 * np.abs(xs / half_w)
    top_r = _ribbon(np.column_stack([xs, ys_u - hw]), np.column_stack([xs, ys_u + hw]), prof_concave_fluted_band(1.8, 5.6, 6.0, 4.0), n_s=68, n_u=22)
    bot_r = _ribbon(np.column_stack([xs, ys_l - hw]), np.column_stack([xs, ys_l + hw]), prof_concave_fluted_band(1.8, 5.6, 6.0, 4.0), n_s=68, n_u=22)
    # Mirrored crystal vine scrolls + end struts + solid bridge pad at X=±38mm
    vine_r = _centerline_ribbon([(12.0, -16.0), (24.0, 0.0), (38.0, 16.0), (54.0, 0.0), (54.0, -16.0)], [2.8, 3.2, 3.0, 3.0, 2.8], prof_baroque_keel(1.8, 5.8, sharpness=0.62), n_s=52, n_u=18)
    pad_r = _chamfered_box(15.0, 34.0, 4.6, bevel=0.8, cx=38.0, cy=0.0, z0=0.0)
    end_r = _beveled_bar_2d((half_w - 3.5, -16.0), (half_w - 3.5, 16.0), width=6.6, z_thick=5.4, bevel=0.9)
    pearls_r = union_all([make_domed_bead_mm(px, py, 2.6, 2.6, z_base=1.0, z_foot=4.6, z_peak=7.0, n_ang=18, n_rad=6) for (px, py) in [(24.0, 0.0), (38.0, 12.0), (38.0, -12.0)]])
    # Central crystal-flower rosette & diamond gem
    core = _beveled_poly(_reg_poly(8, 19.0, 22.0, phase_deg=22.5), z_thick=5.4, bevel=1.3, bot_bevel=0.35)
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 22.0, 26.0, 26.0, 6.4, 6.4, z_base=1.5, z_skirt=4.6, z_valley=6.4, z_apex=9.2)
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 10.5, 13.5, 7.4, 9.6, 4.0, 5.4, z_base=2.0, z_skirt=5.0, z_ridge=8.8, z_groove=5.8)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 3.8, 5.2, z_base=3.8, z_girdle=7.0, z_apex=10.2)
    flat = clip_flat_back_mm(union_all([top_r, bot_r, mirror_x_union(vine_r + pad_r + end_r + pearls_r), core, star, bez, gem]))
    return _curved_wrap_clean(flat, r_horiz=50.0, r_vert=None, bridge_specs=[(-38.0, 0.0, 12.0, 2.8, 9.5, "y"), (38.0, 0.0, 12.0, 2.8, 9.5, "y")], max_edge_mm=2.2)


def c001_p04_crystal_back_bow_clasp() -> mf.Manifold:
    """Scalloped Elysia back-bow center crystal clasp with twin ribbon-loop frames & brooch bay."""
    base = _beveled_poly(_reg_poly(8, 20.0, 18.0, phase_deg=22.5), z_thick=5.8, bevel=1.3, bot_bevel=0.3)
    loop_r = _centerline_ribbon([(12.0, 11.0), (26.0, 16.0), (32.0, 0.0), (26.0, -16.0), (12.0, -11.0)], [2.8, 3.2, 3.0, 3.2, 2.8], prof_baroque_keel(1.8, 6.2, sharpness=0.62), n_s=44, n_u=18)
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 12.5, 14.5, 8.8, 10.4, 4.8, 5.8, z_base=1.8, z_skirt=4.8, z_ridge=8.2, z_groove=5.4)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.6, 5.6, z_base=3.2, z_girdle=6.4, z_apex=9.2)
    full = clip_flat_back_mm(base + mirror_x_union(loop_r) + bez + gem)
    full = apply_brooch_pin_channel(full, cx=0.0, cy=0.0, length=28.0, width=5.4, depth=1.75)
    return _ground(full)


def c001_p05_skirt_crystal_medallion() -> mf.Manifold:
    """Scalloped Herrscher of Human: Ego hip-skirt crystal brooch medallion with pearl rim & brooch bay."""
    ang = np.linspace(0.0, 2.0 * math.pi, 56, endpoint=False)
    rx = 32.0 * (0.92 + 0.08 * np.cos(8.0 * ang))
    ry = 27.0 * (0.92 + 0.08 * np.cos(8.0 * ang))
    base = _beveled_poly(_ensure_ccw(np.column_stack([rx * np.cos(ang), ry * np.sin(ang)])), z_thick=6.2, bevel=1.4, bot_bevel=0.35)
    ring = _closed_oval_ribbon(0.0, 0.0, 18.0, 15.0, 24.5, 21.0, prof_concave_fluted_band(2.4, 8.0, 8.4, 6.0), n_seg=56, n_u=20, z_base=0.0)
    star = make_radial_star_mm(0.0, 0.0, 8, 21.0, 15.0, 8.5, z_base=2.5, z_skirt=5.4, z_valley=7.0, z_apex=9.4)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.4, 8.2, z_base=3.8, z_girdle=7.4, z_apex=10.6)
    pearls = union_all([make_domed_bead_mm(27.5 * math.cos(math.radians(k * 45.0)), 23.0 * math.sin(math.radians(k * 45.0)), 2.2, 2.2, z_base=2.5, z_foot=5.8, z_peak=8.2, n_ang=16, n_rad=6) for k in range(8)])
    full = clip_flat_back_mm(base + ring + star + gem + pearls)
    full = apply_brooch_pin_channel(full, cx=0.0, cy=0.0, length=28.0, width=5.4, depth=1.75)
    full = apply_magnet_pocket(full, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground(full)


# ===========================================================================
# C002 — KIANA KASLANA (Herrscher of Flamescion / Finality)
# ===========================================================================
def c002_h01_herrscher_flame_crown() -> mf.Manifold:
    """Curved asymmetric Herrscher of Flamescion flame-crown hairpiece with 5 sweeping flame tongues."""
    parts: list[mf.Manifold] = []

    # 1. Sweeping curved asymmetrical brow/temple spine arc (extends X=-64..+68)
    xs = np.linspace(-64.0, 68.0, 14)
    ys = 9.0 * np.cos(0.45 * math.pi * (xs - 4.0) / 68.0) + 0.08 * xs
    hw = 5.0 - 1.2 * np.abs(xs / 68.0)
    spine = _ribbon(
        np.column_stack([xs, ys - hw]),
        np.column_stack([xs, ys + hw]),
        prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.2, z_rim_out=5.6, z_floor=4.0),
        n_s=84, n_u=24, name="kia_spine",
    )
    parts.append(spine)

    # 2. Five dramatic asymmetric Flamescion flame tongues sweeping upward & right!
    flame_specs = [
        # (centerline pts, half_widths, z_peak)
        ([(-28.0, 9.0), (-20.0, 24.0), (-6.0, 38.0), (10.0, 50.0)], [4.6, 5.4, 3.8, 1.0], 7.4),
        ([(-12.0, 11.0), (2.0, 30.0), (20.0, 46.0), (38.0, 58.0)], [5.2, 6.2, 4.4, 1.1], 8.2),
        ([(6.0, 12.0), (24.0, 26.0), (42.0, 38.0), (58.0, 44.0)], [4.8, 5.4, 3.6, 1.0], 7.2),
        ([(24.0, 11.0), (42.0, 19.0), (58.0, 25.0), (70.0, 27.0)], [4.0, 4.4, 3.0, 0.9], 6.4),
        ([(-46.0, 4.0), (-36.0, 16.0), (-24.0, 27.0), (-14.0, 34.0)], [3.8, 4.4, 3.0, 0.9], 6.4),
    ]
    for idx, (cpts, hws, zp) in enumerate(flame_specs):
        fl = _centerline_ribbon(
            cpts, hws,
            prof_acanthus_blade(z_foot_L=1.8, z_foot_R=1.8, z_peak_fn=lambda s, z=zp: z * (1.0 - 0.35 * (s ** 1.5)), ridge_u=0.42),
            n_s=52, n_u=22, name=f"kia_flame_{idx}",
        )
        parts.append(fl)

    # 3. Radiant Kaslana 4-point Herrscher star + deep-bezel faceted crimson core gem + comet pearls
    star = make_orthogonal_4pt_star_mm(-4.0, 19.0, 16.0, 22.0, 14.0, 5.2, 5.2, z_base=0.0, z_skirt=2.4, z_valley=5.4, z_apex=8.8, rot_deg=-12.0)
    bez = make_beveled_diamond_bezel_mm(-4.0, 19.0, 8.8, 11.8, 6.2, 8.4, 3.4, 4.8, z_base=0.0, z_skirt=2.8, z_ridge=7.8, z_groove=4.8, rot_deg=-12.0)
    gem = make_faceted_diamond_gem_mm(-4.0, 19.0, 3.3, 4.7, z_base=3.0, z_girdle=6.2, z_apex=9.4, rot_deg=-12.0)
    pearls = union_all([
        make_domed_bead_mm(px, py, pr, pr, z_base=0.0, z_foot=2.4, z_peak=6.6, n_ang=22, n_rad=8)
        for (px, py, pr) in [(-40.0, 6.0, 2.8), (-22.0, 10.5, 3.1), (18.0, 13.0, 3.1), (36.0, 11.5, 2.7), (52.0, 8.0, 2.4)]
    ])
    parts.extend([star, bez, gem, pearls])

    flat = clip_flat_back_mm(union_all(parts))
    bridges = [
        (-28.0, 8.5, 10.4, 2.6, 8.4, "y"),
        (26.0, 11.0, 10.4, 2.6, 8.4, "y"),
    ]
    return _curved_wrap_clean(flat, r_horiz=80.0, r_vert=128.0, bridge_specs=bridges, max_edge_mm=2.2)


def c002_h02_asymmetric_valkyrie_pauldron() -> mf.Manifold:
    """Curved asymmetric 3-lame Valkyrie armored shoulder pauldron with flame-wing crest."""
    parts: list[mf.Manifold] = []

    # Tier 1: Main upper shoulder carapace (swept asymmetric Valkyrie shield plate)
    t1_poly = _subdivide_polygon(_ensure_ccw(np.array([
        [-68.0, 10.0], [-42.0, 44.0], [-4.0, 56.0], [42.0, 48.0],
        [74.0, 24.0], [66.0, -4.0], [20.0, -14.0], [-36.0, -12.0],
    ], dtype=np.float64)), max_edge=4.0)
    parts.append(_beveled_poly(t1_poly, z_thick=6.2, bevel=1.8, bot_bevel=0.4, center_peak_add=0.8, name="kia_p_t1"))

    # Tier 2: Stepped mid overlapping armor lame with crisp forward wing sweep
    t2_poly = _subdivide_polygon(_ensure_ccw(np.array([
        [-58.0, -2.0], [-30.0, 4.0], [26.0, 2.0], [64.0, -12.0],
        [52.0, -34.0], [10.0, -38.0], [-44.0, -30.0],
    ], dtype=np.float64)), max_edge=4.0)
    parts.append(_beveled_poly(t2_poly, z_thick=5.4, bevel=1.5, bot_bevel=0.35, center_peak_add=0.5, name="kia_p_t2"))

    # Tier 3: Pointed lower Valkyrie chevron lame
    t3_poly = _subdivide_polygon(_ensure_ccw(np.array([
        [-42.0, -24.0], [40.0, -26.0], [30.0, -48.0], [2.0, -60.0], [-32.0, -48.0],
    ], dtype=np.float64)), max_edge=3.5)
    parts.append(_beveled_poly(t3_poly, z_thick=5.0, bevel=1.4, bot_bevel=0.35, center_peak_add=0.6, name="kia_p_t3"))

    # Sculpted dorsal flame-wing armor crest rib sweeping diagonally across carapace
    crest_c = [(-52.0, 16.0), (-18.0, 32.0), (22.0, 30.0), (62.0, 18.0)]
    crest = _centerline_ribbon(
        crest_c, [4.2, 6.2, 5.6, 3.0],
        prof_concave_fluted_band(z_foot=4.2, z_rim_in=8.8, z_rim_out=9.4, z_floor=7.0),
        n_s=64, n_u=24, z_base=0.0, name="kia_p_crest",
    )
    # Raised golden trim ribbons edging the lower lame contours
    trim_c = [(-50.0, -24.0), (-10.0, -33.0), (24.0, -32.0), (50.0, -22.0)]
    trim = _centerline_ribbon(
        trim_c, [3.0, 3.6, 3.4, 2.6],
        prof_baroque_keel(z_foot=3.8, z_peak_fn=7.6, sharpness=0.65),
        n_s=52, n_u=20, z_base=0.0, name="kia_p_trim",
    )
    # Faceted Valkyrie diamond core gem in deep bezel + flanking armored rivets
    bez = make_beveled_diamond_bezel_mm(2.0, 14.0, 14.0, 18.0, 10.0, 13.0, 5.6, 7.6, z_base=1.0, z_skirt=5.0, z_ridge=10.6, z_groove=6.8)
    gem = make_faceted_diamond_gem_mm(2.0, 14.0, 5.4, 7.4, z_base=4.2, z_girdle=8.4, z_apex=12.0)
    rivs = union_all([
        make_domed_bead_mm(rx, ry, 2.8, 2.8, z_base=2.0, z_foot=5.4, z_peak=8.2, n_ang=20, n_rad=8)
        for (rx, ry) in [(-46.0, 26.0), (46.0, 28.0), (-42.0, -16.0), (44.0, -18.0), (-20.0, -40.0), (22.0, -40.0)]
    ])
    parts.extend([crest, trim, bez, gem, rivs])

    flat = clip_flat_back_mm(union_all(parts))
    bridges = [
        (0.0, 34.0, 14.0, 3.0, 10.0, "x"),
        (-38.0, -4.0, 14.0, 3.0, 10.0, "y"),
        (38.0, -4.0, 14.0, 3.0, 10.0, "y"),
    ]
    return _curved_wrap_clean(flat, r_horiz=94.0, r_vert=112.0, bridge_specs=bridges, max_edge_mm=2.5)


def c002_h03_radiant_starburst_cape_clasp() -> mf.Manifold:
    """Radiant Finality/Flamescion starburst cape clasp with double filigree ring & twin cape scrolls."""
    parts: list[mf.Manifold] = []

    # 8-point alternating-ray solar starburst foundation
    parts.append(
        make_radial_star_mm(
            0.0, 0.0, n_points=8, r_outer_even=38.0, r_outer_odd=27.0, r_valley=15.0,
            z_base=0.0, z_skirt=2.4, z_valley=5.6, z_apex=9.6, phase_deg=90.0, name="kia_sunburst",
        )
    )
    # Pierced concave-fluted double orbital ring framing the sunburst
    parts.append(
        _closed_oval_ribbon(
            0.0, 0.0, 22.0, 22.0, 28.5, 28.5,
            prof_concave_fluted_band(z_foot=1.8, z_rim_in=6.8, z_rim_out=7.2, z_floor=5.0),
            n_seg=64, n_u=22, name="kia_sun_ring",
        )
    )
    # Mirrored acanthus cape-wing scrolls flanking left & right + heavy chain eyelets
    wing_u = [(22.0, 12.0), (36.0, 18.0), (46.0, 10.0), (44.0, -2.0)]
    wing_l = [(22.0, -10.0), (34.0, -16.0), (43.0, -9.0)]
    wing_r = union_all([
        _centerline_ribbon(wing_u, [3.2, 3.8, 3.0, 2.2], prof_acanthus_blade(1.8, 1.8, 7.2, 0.44), n_s=44, n_u=20),
        _centerline_ribbon(wing_l, [2.8, 3.2, 2.2], prof_baroque_keel(1.8, 6.4, sharpness=0.62), n_s=36, n_u=18),
        make_jump_ring_eyelet(46.0, 0.0, outer_r=5.4, hole_r=2.4, z_base=0.0, z_top=5.2, bevel=0.8, n_seg=32),
        make_domed_bead_mm(35.0, 14.5, 2.8, 2.8, z_base=0.0, z_foot=3.2, z_peak=7.6, n_ang=20, n_rad=8),
    ])
    parts.append(mirror_x_union(wing_r))

    # Central deep V-groove diamond bezel & tall Herrscher Finality core gem + 8 orbital pearls
    parts.append(make_beveled_diamond_bezel_mm(0.0, 0.0, 13.5, 16.5, 9.6, 12.0, 5.4, 7.0, z_base=0.0, z_skirt=3.4, z_ridge=9.8, z_groove=6.0))
    parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 5.2, 6.8, z_base=3.4, z_girdle=7.6, z_apex=11.4))
    for k in range(8):
        a = math.radians(k * 45.0 + 22.5)
        parts.append(make_domed_bead_mm(25.2 * math.cos(a), 25.2 * math.sin(a), 2.3, 2.3, z_base=2.0, z_foot=5.4, z_peak=8.2, n_ang=18, n_rad=6))

    full = clip_flat_back_mm(union_all(parts))
    full = apply_brooch_pin_channel(full, cx=0.0, cy=0.0, length=32.0, width=5.6, depth=1.75)
    full = apply_magnet_pocket(full, cx=-14.0, cy=0.0, dia=8.2, depth=2.0)
    full = apply_magnet_pocket(full, cx=14.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground(full)


def c002_p01_flame_belt_buckle() -> mf.Manifold:
    """Chamfered Valkyrie hexagonal flame belt buckle with dual beveled 26mm strap slots."""
    outer = _ensure_ccw(np.array([
        [-34.0, 0.0], [-24.0, 21.0], [24.0, 21.0], [34.0, 0.0], [24.0, -21.0], [-24.0, -21.0]
    ], dtype=np.float64))
    body = _beveled_poly(outer, z_thick=7.4, bevel=1.4, bot_bevel=0.35, name="kia_bkl")
    s1 = _beveled_slot_cutter(5.6, 26.5, 0.0, 7.4, flare=0.8, cx=-20.0, cy=0.0)
    s2 = _beveled_slot_cutter(5.6, 26.5, 0.0, 7.4, flare=0.8, cx=20.0, cy=0.0)
    bay = _chamfered_box(24.0, 28.0, 2.2, bevel=0.5, cx=0.0, cy=0.0, z0=5.6)
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 10.5, 13.0, 13.0, 3.6, 3.6, z_base=4.0, z_skirt=5.8, z_valley=6.8, z_apex=8.8)
    rivs = union_all([
        make_domed_bead_mm(sx * 27.0, sy * 11.0, 1.9, 1.9, z_base=3.0, z_foot=6.2, z_peak=8.0, n_ang=16, n_rad=6)
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)
    ])
    return _ground(clip_flat_back_mm(((body - (s1 + s2 + bay)) + star + rivs)))


def c002_p02_valkyrie_boot_chevron() -> mf.Manifold:
    """Layered V-chevron armored Valkyrie boot cuff trim with twin Z=0 stitch tunnels."""
    c_r = [(0.0, -10.0), (14.0, 2.0), (28.0, 14.0)]
    arm_r = _centerline_ribbon(c_r, [6.2, 5.4, 3.6], prof_concave_fluted_band(1.8, 5.8, 6.2, 4.4), n_s=40, n_u=20)
    full_arms = mirror_x_union(arm_r)
    gem = make_faceted_diamond_gem_mm(0.0, -7.0, 5.4, 7.4, z_base=0.0, z_girdle=5.2, z_apex=8.2)
    rivs = mirror_x_union(make_domed_bead_mm(20.0, 7.0, 2.2, 2.2, z_base=1.0, z_foot=5.2, z_peak=7.0, n_ang=18, n_rad=6))
    full = clip_flat_back_mm(full_arms + gem + rivs)
    full = apply_recessed_stitch_tunnel(full, cx=-15.0, cy=2.5, bar_width=3.0, bar_thick=1.2, tunnel_w=2.2, tunnel_h=1.4, pocket_len=2.0, axis="x")
    full = apply_recessed_stitch_tunnel(full, cx=15.0, cy=2.5, bar_width=3.0, bar_thick=1.2, tunnel_w=2.2, tunnel_h=1.4, pocket_len=2.0, axis="x")
    return _ground(full)


def c002_p03_herrscher_collar_tip() -> mf.Manifold:
    """Pointed Valkyrie V-collar tip with flame ridge keel & hidden rear click-in collar pinch slot."""
    poly = _ensure_ccw(np.array([
        [-17.0, 22.0], [17.0, 22.0], [14.0, 0.0], [0.0, -23.0], [-14.0, 0.0]
    ], dtype=np.float64))
    base = _beveled_poly(poly, z_thick=5.8, bevel=1.3, bot_bevel=0.3, center_peak_add=0.7, name="kia_col")
    keel = _centerline_ribbon([(0.0, 18.0), (0.0, -18.0)], [4.8, 1.4], prof_baroque_keel(4.2, 7.8, sharpness=0.75), n_s=36, n_u=18, z_base=0.0)
    gem = make_faceted_diamond_gem_mm(0.0, 8.0, 4.4, 6.2, z_base=3.0, z_girdle=6.4, z_apex=8.8)
    full = clip_flat_back_mm(base + keel + gem)
    full = apply_click_in_clip_slot(full, cx=0.0, cy=5.0, tang_w=6.2, tang_h=2.3, slot_depth_y=13.0, z_floor=1.25, open_dir="+y")
    return _ground(full)


def c002_h04_finality_moon_belt_plaque() -> mf.Manifold:
    """Herrscher of Finality crescent-and-sunburst waist belt plaque with dual beveled 28mm belt slots."""
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-58.0, 0.0], [-44.0, 22.0], [-18.0, 30.0], [18.0, 30.0], [44.0, 22.0], [58.0, 0.0],
        [44.0, -22.0], [18.0, -30.0], [-18.0, -30.0], [-44.0, -22.0],
    ], dtype=np.float64)), max_edge=3.5)
    body = _beveled_poly(outer, z_thick=7.2, bevel=1.6, bot_bevel=0.4, name="kia_belt_base")
    s1 = _beveled_slot_cutter(5.8, 28.5, 0.0, 7.2, flare=0.85, cx=-41.0, cy=0.0)
    s2 = _beveled_slot_cutter(5.8, 28.5, 0.0, 7.2, flare=0.85, cx=41.0, cy=0.0)
    # Sculpted Finality crescent arc cradling an 8-point solar burst!
    ang_c = np.linspace(math.radians(-125.0), math.radians(125.0), 13)
    L_c, R_c = [], []
    for a in ang_c:
        s = abs(a) / math.radians(125.0)
        hw_m = 5.4 * (1.0 - 0.72 * (s ** 1.5)) + 1.1
        th = -0.5 * math.pi + a
        ca, sa = math.cos(th), math.sin(th)
        L_c.append([(20.0 - hw_m) * ca, 2.0 + (20.0 - hw_m) * sa])
        R_c.append([(20.0 + hw_m) * ca, 2.0 + (20.0 + hw_m) * sa])
    crescent = _ribbon(L_c, R_c, prof_baroque_keel(3.6, 9.6, sharpness=0.70), n_s=64, n_u=22, z_base=1.5, name="kia_belt_cresc")
    star = make_radial_star_mm(0.0, 4.0, n_points=8, r_outer_even=18.0, r_outer_odd=12.5, r_valley=6.4, z_base=3.0, z_skirt=5.6, z_valley=7.6, z_apex=10.6)
    gem = make_faceted_diamond_gem_mm(0.0, 4.0, 4.6, 6.2, z_base=4.2, z_girdle=8.4, z_apex=11.6)
    rivs = mirror_x_union(union_all([
        make_domed_bead_mm(rx, ry, 2.4, 2.4, z_base=3.0, z_foot=6.4, z_peak=8.4, n_ang=18, n_rad=6)
        for (rx, ry) in [(29.0, 17.0), (29.0, -17.0), (50.0, 0.0)]
    ]))
    full = clip_flat_back_mm((body - (s1 + s2)) + crescent + star + gem + rivs)
    full = apply_magnet_pocket(full, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground(full)


# ===========================================================================
# C003 — RAIDEN MEI (Herrscher of Thunder / Origin)
# ===========================================================================
def c003_h01_samurai_sode_shoulder_armor() -> mf.Manifold:
    """Curved Samurai 3-tier Sode shoulder armor plate faithful to Herrscher of Thunder crimson lacquer armor."""
    parts: list[mf.Manifold] = []

    # Tier 1 (Upper flared shoulder plate — iconic winged crimson kozane!)
    t1 = _subdivide_polygon(_ensure_ccw(np.array([
        [-72.0, 26.0], [-48.0, 62.0], [0.0, 68.0], [48.0, 62.0],
        [72.0, 26.0], [60.0, 6.0], [0.0, -4.0], [-60.0, 6.0],
    ], dtype=np.float64)), max_edge=4.0)
    parts.append(_beveled_poly(t1, z_thick=6.2, bevel=1.8, bot_bevel=0.4, center_peak_add=0.8, name="mei_sode1"))

    # Tier 2 (Stepped mid crimson samurai lame)
    t2 = _subdivide_polygon(_ensure_ccw(np.array([
        [-62.0, 14.0], [62.0, 14.0], [54.0, -24.0], [0.0, -34.0], [-54.0, -24.0],
    ], dtype=np.float64)), max_edge=4.0)
    parts.append(_beveled_poly(t2, z_thick=5.4, bevel=1.5, bot_bevel=0.35, center_peak_add=0.6, name="mei_sode2"))

    # Tier 3 (Lower pointed samurai chevron guard lame)
    t3 = _subdivide_polygon(_ensure_ccw(np.array([
        [-48.0, -20.0], [48.0, -20.0], [36.0, -52.0], [0.0, -66.0], [-36.0, -52.0],
    ], dtype=np.float64)), max_edge=3.8)
    parts.append(_beveled_poly(t3, z_thick=5.0, bevel=1.4, bot_bevel=0.35, center_peak_add=0.6, name="mei_sode3"))

    # Sculpted gold odoshi lacing trim ribs framing the upper & mid lames
    rim1 = _centerline_ribbon(
        [(-64.0, 24.0), (-40.0, 56.0), (0.0, 62.0), (40.0, 56.0), (64.0, 24.0)],
        [3.4, 4.0, 4.4, 4.0, 3.4],
        prof_concave_fluted_band(4.0, 8.2, 8.6, 6.6), n_s=64, n_u=22, z_base=0.0, name="mei_rim1",
    )
    # Twin vertical gold odoshi cord straps tying the 3 tiers visually
    cord_r = _centerline_ribbon(
        [(26.0, 52.0), (24.0, 8.0), (20.0, -44.0)], [3.6, 3.4, 3.0],
        prof_baroque_keel(4.2, 8.0, sharpness=0.65), n_s=44, n_u=18, z_base=0.0,
    )
    parts.extend([rim1, mirror_x_union(cord_r)])

    # Raiden Mei's signature triple-diamond Inazuma / Herrscher electro crest on center carapace!
    bez = make_beveled_diamond_bezel_mm(0.0, 22.0, 15.0, 21.0, 10.6, 15.0, 6.0, 8.6, z_base=1.0, z_skirt=5.0, z_ridge=10.4, z_groove=6.8)
    gem = make_faceted_diamond_gem_mm(0.0, 22.0, 5.8, 8.4, z_base=4.2, z_girdle=8.4, z_apex=12.0)
    sub_g = make_faceted_diamond_gem_mm(0.0, -40.0, 7.6, 11.0, z_base=2.0, z_girdle=6.4, z_apex=9.2)
    rivs = mirror_x_union(union_all([
        make_domed_bead_mm(rx, ry, 2.8, 2.8, z_base=2.0, z_foot=5.2, z_peak=8.2, n_ang=20, n_rad=8)
        for (rx, ry) in [(48.0, 32.0), (42.0, -10.0), (26.0, -42.0)]
    ]))
    parts.extend([bez, gem, sub_g, rivs])

    flat = clip_flat_back_mm(union_all(parts))
    bridges = [
        (-34.0, 22.0, 14.0, 3.0, 10.0, "y"),
        (34.0, 22.0, 14.0, 3.0, 10.0, "y"),
        (0.0, -28.0, 14.0, 3.0, 10.0, "x"),
    ]
    return _curved_wrap_clean(flat, r_horiz=86.0, r_vert=145.0, bridge_specs=bridges, max_edge_mm=2.5)


def c003_h02_oni_crest_headband_base() -> mf.Manifold:
    """Curved Samurai Oni-crest geometric headband base with kuwagata lightning crest & horn-mount bosses."""
    half_w = 82.0
    parts: list[mf.Manifold] = []

    # 1. Armored concave-fluted forehead headband arch
    xs = np.linspace(-half_w, half_w, 15)
    ys = 9.0 * np.cos(0.5 * math.pi * xs / half_w)
    hw = 6.2 - 1.5 * np.abs(xs / half_w)
    band = _ribbon(
        np.column_stack([xs, ys - hw]),
        np.column_stack([xs, ys + hw]),
        prof_concave_fluted_band(1.8, 5.4, 5.8, 4.2),
        n_s=84, n_u=24, name="mei_hb_band",
    )
    parts.append(band)

    # 2. Angular kuwagata twin lightning-crest blades sweeping up from center brow
    kuwa_r = _centerline_ribbon(
        [(5.0, 12.0), (14.0, 26.0), (26.0, 36.0), (42.0, 39.0)],
        [4.2, 4.8, 3.8, 1.2],
        prof_acanthus_blade(1.8, 1.8, 7.0, 0.42), n_s=48, n_u=20, name="mei_kuwa",
    )
    # Chamfered circular horn-mount boss bases at X=±38mm (cosplayer anchor pad for flagged Oni horns!)
    boss_r = make_domed_bead_mm(38.0, 9.5, 9.0, 9.0, z_base=0.0, z_foot=4.2, z_peak=7.6, n_ang=32, n_rad=10)
    riv_r = union_all([
        make_domed_bead_mm(px, py, 2.4, 2.4, z_base=1.0, z_foot=4.8, z_peak=6.8, n_ang=18, n_rad=6)
        for (px, py) in [(22.0, 9.0), (54.0, 6.0), (68.0, 3.0)]
    ])
    parts.append(mirror_x_union(kuwa_r + boss_r + riv_r))

    # 3. Central Samurai electro diamond maedate medallion
    bez = make_beveled_diamond_bezel_mm(0.0, 14.0, 11.5, 16.5, 8.2, 11.8, 4.6, 6.8, z_base=0.0, z_skirt=2.4, z_ridge=8.2, z_groove=4.8)
    gem = make_faceted_diamond_gem_mm(0.0, 14.0, 4.4, 6.6, z_base=2.8, z_girdle=6.4, z_apex=9.8)
    parts.extend([bez, gem])

    flat = clip_flat_back_mm(union_all(parts))
    bridges = [
        (0.0, 9.0, 10.4, 2.6, 8.6, "y"),
        (-52.0, 5.5, 10.4, 2.6, 8.4, "y"),
        (52.0, 5.5, 10.4, 2.6, 8.4, "y"),
    ]
    return _curved_wrap_clean(flat, r_horiz=79.5, r_vert=130.0, bridge_specs=bridges, max_edge_mm=2.2)


def c003_h03_electric_knot_obi_crest() -> mf.Manifold:
    """Ornate Raiden Mei mizuhiki electric-knot obi waist crest with lightning flanges & deep electro bezel."""
    parts: list[mf.Manifold] = []

    # Solid octagonal center core pad for rear brooch & magnets
    parts.append(_beveled_poly(_reg_poly(8, 22.0, 19.0, phase_deg=22.5), z_thick=5.4, bevel=1.3, bot_bevel=0.3, name="mei_obi_core"))

    # Twin interlaced horizontal ceremonial mizuhiki knot loops (mirrored L/R)
    loop_u = [(6.0, 12.0), (24.0, 24.0), (46.0, 16.0), (50.0, 0.0), (42.0, -14.0), (22.0, -18.0), (8.0, -8.0)]
    loop_r = _centerline_ribbon(
        loop_u, [3.8, 4.4, 4.2, 4.0, 3.8, 3.6, 3.4],
        prof_concave_fluted_band(1.8, 6.6, 7.0, 4.8), n_s=68, n_u=22, name="mei_knot",
    )
    # Sharp diagonal angular lightning-bolt flanges piercing outward past the knot!
    bolt_u = _beveled_polygon_prism(
        np.array([[14.0, 8.0], [32.0, 26.0], [28.0, 32.0], [48.0, 34.0], [34.0, 16.0], [24.0, 14.0]], dtype=np.float64),
        z_thick=6.4, bevel=1.1, center_peak_add=0.7, name="mei_bolt_u",
    )
    bolt_d = _beveled_polygon_prism(
        np.array([[14.0, -8.0], [30.0, -24.0], [24.0, -32.0], [46.0, -33.0], [34.0, -14.0], [22.0, -12.0]], dtype=np.float64),
        z_thick=6.2, bevel=1.1, center_peak_add=0.6, name="mei_bolt_d",
    )
    eye_r = make_jump_ring_eyelet(26.0, -30.0, outer_r=5.0, hole_r=2.2, z_base=0.0, z_top=4.8, bevel=0.75, n_seg=32)
    pearl_r = make_domed_bead_mm(46.0, 0.0, 3.4, 3.4, z_base=0.0, z_foot=3.2, z_peak=7.8, n_ang=22, n_rad=8)
    parts.append(mirror_x_union(union_all([loop_r, bolt_u, bolt_d, eye_r, pearl_r])))

    # Central deep-bezel electro diamond emblem + 4 cardinal thunder spikes
    parts.append(make_orthogonal_4pt_star_mm(0.0, 0.0, 24.0, 28.0, 28.0, 7.0, 7.0, z_base=0.0, z_skirt=2.4, z_valley=5.6, z_apex=9.2))
    parts.append(make_beveled_diamond_bezel_mm(0.0, 0.0, 14.0, 17.0, 10.0, 12.2, 5.8, 7.2, z_base=0.0, z_skirt=3.2, z_ridge=9.8, z_groove=6.0))
    parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 5.6, 7.0, z_base=3.4, z_girdle=7.6, z_apex=11.4))

    full = clip_flat_back_mm(union_all(parts))
    full = apply_brooch_pin_channel(full, cx=0.0, cy=0.0, length=32.0, width=5.6, depth=1.75)
    full = apply_magnet_pocket(full, cx=-13.0, cy=0.0, dia=8.2, depth=2.0)
    full = apply_magnet_pocket(full, cx=13.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground(full)


def c003_p01_inazuma_diamond_hairpin() -> mf.Manifold:
    """Elongated triple-diamond samurai kanzashi hairpin with flush rear hair-clip tunnel."""
    mid = make_beveled_diamond_bezel_mm(0.0, 0.0, 14.0, 12.0, 9.8, 8.4, 5.2, 4.6, z_base=0.0, z_skirt=2.2, z_ridge=6.6, z_groove=4.0)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.0, 4.4, z_base=2.2, z_girdle=5.2, z_apex=8.0)
    flank_r = make_beveled_diamond_bezel_mm(18.5, 0.0, 9.5, 7.8, 6.4, 5.2, 3.0, 2.4, z_base=0.0, z_skirt=2.0, z_ridge=5.8, z_groove=3.6)
    bar = _beveled_bar_2d((-24.0, 0.0), (24.0, 0.0), width=5.0, z_thick=4.8, bevel=0.75)
    full = clip_flat_back_mm(mid + gem + mirror_x_union(flank_r) + bar)
    full = _hair_clip_rear_tunnel(full, cx=0.0, cy=0.0, wide=True)
    return _ground(full)


def c003_p02_katana_belt_hook() -> mf.Manifold:
    """Armored samurai obi katana-cord belt hanger plaque with beveled 28mm belt slot & closed hanger ring."""
    outer = _ensure_ccw(np.array([
        [-22.0, 22.0], [22.0, 22.0], [24.0, -4.0], [12.0, -18.0], [-12.0, -18.0], [-24.0, -4.0]
    ], dtype=np.float64))
    body = _beveled_poly(outer, z_thick=7.4, bevel=1.35, bot_bevel=0.35, name="mei_hook")
    slot = _beveled_slot_cutter(28.5, 5.6, 0.0, 7.4, flare=0.8, cx=0.0, cy=12.0)
    gem = make_faceted_diamond_gem_mm(0.0, -2.0, 7.2, 9.5, z_base=3.0, z_girdle=6.8, z_apex=9.6)
    ring = make_jump_ring_eyelet(0.0, -23.0, outer_r=10.5, hole_r=5.2, z_base=0.0, z_top=6.6, bevel=1.0, n_seg=36)
    rivs = mirror_x_union(make_domed_bead_mm(16.0, -2.0, 2.2, 2.2, z_base=2.0, z_foot=6.0, z_peak=8.0, n_ang=18, n_rad=6))
    return _ground(clip_flat_back_mm((body - slot) + gem + ring + rivs))


def c003_p03_samurai_cuff_guard() -> mf.Manifold:
    """Layered samurai kote wrist cuff guard plaque with gold rivets & twin Z=0 stitch tunnels."""
    outer = _ensure_ccw(np.array([
        [-30.0, 8.0], [-20.0, 18.0], [20.0, 18.0], [30.0, 8.0],
        [24.0, -14.0], [0.0, -19.0], [-24.0, -14.0]
    ], dtype=np.float64))
    body = _beveled_poly(outer, z_thick=6.2, bevel=1.4, bot_bevel=0.35, center_peak_add=0.6, name="mei_cuff")
    gem = make_beveled_diamond_bezel_mm(0.0, 0.0, 10.5, 12.5, 7.2, 8.8, 3.8, 4.8, z_base=1.5, z_skirt=4.6, z_ridge=8.0, z_groove=5.4)
    core = make_faceted_diamond_gem_mm(0.0, 0.0, 3.6, 4.6, z_base=3.4, z_girdle=6.6, z_apex=9.0)
    rivs = mirror_x_union(make_domed_bead_mm(20.0, 6.0, 2.3, 2.3, z_base=2.0, z_foot=5.2, z_peak=7.4, n_ang=18, n_rad=6))
    full = clip_flat_back_mm(body + gem + core + rivs)
    full = apply_recessed_stitch_tunnel(full, cx=-15.0, cy=-4.0, bar_width=3.0, bar_thick=1.2, tunnel_w=2.3, tunnel_h=1.45, pocket_len=2.1, axis="x")
    full = apply_recessed_stitch_tunnel(full, cx=15.0, cy=-4.0, bar_width=3.0, bar_thick=1.2, tunnel_w=2.3, tunnel_h=1.45, pocket_len=2.1, axis="x")
    return _ground(full)


def c003_h04_origin_curved_haidate_thigh_plate() -> mf.Manifold:
    """Curved Herrscher of Origin / Thunder two-tier samurai haidate thigh armor guard with electro ridge."""
    t1 = _subdivide_polygon(_ensure_ccw(np.array([
        [-54.0, 22.0], [-32.0, 42.0], [0.0, 46.0], [32.0, 42.0],
        [54.0, 22.0], [46.0, -8.0], [0.0, -16.0], [-46.0, -8.0],
    ], dtype=np.float64)), max_edge=3.8)
    t2 = _subdivide_polygon(_ensure_ccw(np.array([
        [-44.0, -4.0], [44.0, -4.0], [34.0, -34.0], [0.0, -46.0], [-34.0, -34.0],
    ], dtype=np.float64)), max_edge=3.6)
    p1 = _beveled_poly(t1, z_thick=6.0, bevel=1.6, bot_bevel=0.4, center_peak_add=0.7)
    p2 = _beveled_poly(t2, z_thick=5.2, bevel=1.4, bot_bevel=0.35, center_peak_add=0.6)
    ridge = _centerline_ribbon([(-46.0, 18.0), (-22.0, 34.0), (0.0, 38.0), (22.0, 34.0), (46.0, 18.0)], [3.2, 3.8, 4.2, 3.8, 3.2], prof_concave_fluted_band(3.8, 8.2, 8.6, 6.4), n_s=56, n_u=22, z_base=0.0)
    bez = make_beveled_diamond_bezel_mm(0.0, 12.0, 13.0, 17.5, 9.2, 12.6, 5.0, 7.2, z_base=1.5, z_skirt=4.8, z_ridge=9.6, z_groove=6.2)
    gem = make_faceted_diamond_gem_mm(0.0, 12.0, 4.8, 7.0, z_base=3.8, z_girdle=7.8, z_apex=11.2)
    rivs = mirror_x_union(union_all([
        make_domed_bead_mm(rx, ry, 2.5, 2.5, z_base=2.0, z_foot=5.2, z_peak=7.8, n_ang=18, n_rad=6)
        for (rx, ry) in [(34.0, 16.0), (26.0, -24.0)]
    ]))
    flat = clip_flat_back_mm(p1 + p2 + ridge + bez + gem + rivs)
    return _curved_wrap_clean(flat, r_horiz=78.0, r_vert=150.0, bridge_specs=[(-28.0, 12.0, 14.0, 3.0, 10.0, "y"), (28.0, 12.0, 14.0, 3.0, 10.0, "y")], max_edge_mm=2.5)


def c003_p04_thunder_obi_buckle() -> mf.Manifold:
    """Chamfered Inazuma electro-crest obi cord buckle with dual beveled 22mm strap slots."""
    outer = _ensure_ccw(np.array([[-28.0, 0.0], [-19.0, 19.0], [19.0, 19.0], [28.0, 0.0], [19.0, -19.0], [-19.0, -19.0]], dtype=np.float64))
    body = _beveled_poly(outer, z_thick=7.2, bevel=1.35, bot_bevel=0.35)
    s1 = _beveled_slot_cutter(5.2, 22.5, 0.0, 7.2, flare=0.75, cx=-16.0, cy=0.0)
    s2 = _beveled_slot_cutter(5.2, 22.5, 0.0, 7.2, flare=0.75, cx=16.0, cy=0.0)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 7.2, 11.0, z_base=3.0, z_girdle=6.8, z_apex=9.8)
    rivs = mirror_x_union(make_domed_bead_mm(22.0, 0.0, 2.1, 2.1, z_base=2.5, z_foot=6.0, z_peak=7.8, n_ang=16, n_rad=6))
    return _ground(clip_flat_back_mm((body - (s1 + s2)) + gem + rivs))


# ===========================================================================
# C004 — BRONYA ZAYCHIK (Herrscher of Truth / Silverwing)
# ===========================================================================
def c004_h01_project_bunny_visor_crest() -> mf.Manifold:
    """Curved futuristic Project-Bunny visor/headset crest with twin chamfered cyber ear-fins & hex core."""
    half_w = 84.0
    parts: list[mf.Manifold] = []

    # 1. Sleek chamfered cyber tech-headband chassis
    xs = np.linspace(-half_w, half_w, 15)
    ys = 11.0 * np.cos(0.5 * math.pi * xs / half_w)
    hw = 7.0 - 1.6 * np.abs(xs / half_w)
    band = _ribbon(
        np.column_stack([xs, ys - hw]),
        np.column_stack([xs, ys + hw]),
        prof_concave_fluted_band(2.0, 5.8, 6.2, 4.4),
        n_s=84, n_u=24, name="bro_band",
    )
    parts.append(band)

    # 2. Twin iconic stylized geometric Project-Bunny cyber antenna ear-fins (angled ±32°!)
    ear_pts = _subdivide_polygon(_ensure_ccw(np.array([
        [-7.2, 0.0], [7.2, 0.0], [9.6, 22.0], [6.2, 46.0], [0.0, 54.0], [-6.2, 46.0], [-9.6, 22.0]
    ], dtype=np.float64)), max_edge=3.0)
    ear_body = _beveled_poly(ear_pts, z_thick=6.2, bevel=1.4, bot_bevel=0.35, center_peak_add=0.6, name="bro_ear")
    # Recessed futuristic cooling slot bay inside each bunny antenna fin
    ear_slot = _chamfered_box(5.6, 24.0, 2.6, bevel=0.5, cx=0.0, cy=25.0, z0=4.4)
    ear_rib = _chamfered_box(2.2, 20.0, 2.2, bevel=0.35, cx=0.0, cy=25.0, z0=4.4)
    ear_r = ((ear_body - ear_slot) + ear_rib).rotate([0.0, 0.0, -30.0]).translate([28.0, 12.0, 0.0])

    # Flanking angular optical visor wing-fins & hex-bolts
    wing_r = _beveled_poly(
        np.array([[12.0, 13.0], [58.0, 16.0], [72.0, 6.0], [54.0, 2.0], [14.0, 6.0]], dtype=np.float64),
        z_thick=6.8, bevel=1.2, bot_bevel=0.3, name="bro_wing",
    )
    bolts_r = union_all([
        _hex_bolt_boss(bx, by, 2.3, 3.0, 7.6) for (bx, by) in [(24.0, 10.0), (46.0, 10.0), (62.0, 6.0)]
    ])
    parts.append(mirror_x_union(ear_r + wing_r + bolts_r))

    # 3. Central stepped hexagonal Herrscher of Truth core bezel + cyan crystal gem
    hex_o = _reg_poly(6, 15.5, 15.5, phase_deg=90.0, cx=0.0, cy=14.0)
    hex_i = _reg_poly(6, 9.2, 9.2, phase_deg=90.0, cx=0.0, cy=14.0)
    parts.append(_beveled_poly(hex_o, z_thick=7.6, bevel=1.4, bot_bevel=0.3, name="bro_hex_base"))
    parts.append(make_beveled_frame_ring(hex_o, 0.5 * (hex_o + hex_i), hex_i, z_base=2.0, z_outer_lip=6.4, z_ridge=9.2, z_inner_lip=6.2, name="bro_hex_rim"))
    parts.append(make_faceted_diamond_gem_mm(0.0, 14.0, 6.4, 8.2, z_base=3.4, z_girdle=7.6, z_apex=10.8))

    flat = clip_flat_back_mm(union_all(parts))
    bridges = [
        (0.0, 11.0, 10.4, 2.6, 8.6, "y"),
        (-52.0, 6.5, 10.4, 2.6, 8.4, "y"),
        (52.0, 6.5, 10.4, 2.6, 8.4, "y"),
    ]
    return _curved_wrap_clean(flat, r_horiz=80.5, r_vert=135.0, bridge_specs=bridges, max_edge_mm=2.2)


def c004_h02_hexagonal_herrscher_chest_core() -> mf.Manifold:
    """Chamfered hexagonal Herrscher of Truth chest core-brooch with build123d mecha shroud & core crystal."""
    # 1. Precision OpenCascade (build123d) chamfered outer armor shroud
    with bd.BuildPart() as bp:
        with bd.BuildSketch():
            pts = [
                (0.0, 44.0), (22.0, 34.0), (38.0, 16.0), (34.0, -14.0),
                (18.0, -34.0), (0.0, -44.0), (-18.0, -34.0), (-34.0, -14.0),
                (-38.0, 16.0), (-22.0, 34.0),
            ]
            bd.Polygon(*pts, align=None)
        bd.extrude(amount=7.2)
        try:
            bd.chamfer(bp.edges().filter_by(lambda e: abs(e.center().Z - 7.2) < 0.05), length=1.6)
            bd.chamfer(bp.edges().filter_by(lambda e: abs(e.center().Z) < 0.05), length=0.45)
        except Exception:
            pass
    shroud = build123d_to_manifold(bp, tolerance=0.04, angular_tolerance=0.12, name="bro_chest_shroud")

    # 2. Recessed hexagonal reactor cooling bay & radial thruster fins
    bay_cut = _beveled_poly(_reg_poly(6, 25.0, 27.0, phase_deg=90.0), z_thick=3.4, bevel=0.7, z_base=4.8, bot_bevel=0.0)
    shroud = shroud - bay_cut

    parts: list[mf.Manifold] = [shroud]
    # Swept sculpted cyber collar wing-vanes flaring from sides
    vane_u = [(22.0, 18.0), (38.0, 26.0), (44.0, 12.0)]
    vane_l = [(20.0, -14.0), (36.0, -20.0), (40.0, -8.0)]
    wing_r = union_all([
        _centerline_ribbon(vane_u, [4.0, 4.4, 2.2], prof_acanthus_blade(1.8, 1.8, 8.6, 0.45), n_s=40, n_u=20),
        _centerline_ribbon(vane_l, [3.6, 3.8, 2.0], prof_baroque_keel(1.8, 7.6, sharpness=0.68), n_s=36, n_u=18),
    ])
    parts.append(mirror_x_union(wing_r))

    # 6 radial cyber containment ribs + stepped octagonal reactor ring + 6 hex bolts
    for k in range(6):
        a = math.radians(k * 60.0 + 30.0)
        ca, sa = math.cos(a), math.sin(a)
        parts.append(_beveled_bar_2d((10.0 * ca, 10.0 * sa), (27.0 * ca, 27.0 * sa), width=3.4, z_thick=7.4, bevel=0.65))
        parts.append(_hex_bolt_boss(29.0 * ca, 29.0 * sa, 2.3, 4.0, 8.0))

    parts.append(
        _closed_oval_ribbon(
            0.0, 0.0, 15.0, 17.0, 20.5, 22.5,
            prof_concave_fluted_band(3.5, 8.8, 9.2, 6.8), n_seg=48, n_u=20, z_base=2.0, name="bro_reactor_ring",
        )
    )
    # Towering 6-facet Herrscher of Truth core crystal!
    hex_g = _reg_poly(6, 12.5, 14.5, phase_deg=90.0)
    hex_t = _reg_poly(6, 4.6, 5.4, phase_deg=90.0)
    core_gem = make_prism_from_rings(
        [hex_g * 1.04, hex_g, hex_t], [3.6, 8.2, 11.4],
        close_bot_pt=[0.0, 0.0, 3.6], close_top_pt=[0.0, 0.0, 12.2], name="bro_truth_crystal",
    )
    parts.append(core_gem)

    full = clip_flat_back_mm(union_all(parts))
    full = apply_brooch_pin_channel(full, cx=0.0, cy=0.0, length=32.0, width=5.6, depth=1.75)
    full = apply_magnet_pocket(full, cx=0.0, cy=16.0, dia=8.2, depth=2.0)
    full = apply_magnet_pocket(full, cx=0.0, cy=-16.0, dia=8.2, depth=2.0)
    return _ground(full)


def c004_h03_cyber_boot_shin_shield() -> mf.Manifold:
    """Curved Silverwing / Herrscher of Truth armored cyber-boot shin/instep greave shield."""
    parts: list[mf.Manifold] = []

    # Tapered futuristic hex-chevron shin armor shell (154mm tall x 96mm arc width)
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [0.0, 77.0], [28.0, 62.0], [48.0, 32.0], [44.0, -24.0],
        [30.0, -64.0], [0.0, -77.0], [-30.0, -64.0], [-44.0, -24.0],
        [-48.0, 32.0], [-28.0, 62.0],
    ], dtype=np.float64)), max_edge=4.0)
    shell = _beveled_poly(outer, z_thick=6.2, bevel=1.8, bot_bevel=0.45, center_peak_add=0.8, name="bro_shin_shell")

    # Twin recessed lateral thruster louver bays
    bay_r = _chamfered_box(16.0, 68.0, 2.8, bevel=0.6, cx=26.0, cy=-4.0, z0=4.6)
    shell = shell - mirror_x_union(bay_r)
    parts.append(shell)

    # 5 angled cooling fins inside each thruster bay + 4 corner hex bolts
    fins_r = union_all([
        _chamfered_box(14.5, 4.2, 2.8, bevel=0.45, cx=26.0, cy=float(fy), z0=4.4)
        for fy in np.linspace(-26.0, 18.0, 5)
    ])
    bolts_r = union_all([
        _hex_bolt_boss(bx, by, 2.5, 3.0, 7.6) for (bx, by) in [(32.0, 42.0), (26.0, -48.0)]
    ])
    parts.append(mirror_x_union(fins_r + bolts_r))

    # Bold sculpted central dorsal mecha spine keel + stepped upper knee visor crest + core diamond
    keel = _centerline_ribbon(
        [(0.0, 68.0), (0.0, 12.0), (0.0, -68.0)], [10.0, 12.0, 6.5],
        prof_concave_fluted_band(4.2, 9.6, 9.6, 7.4), n_s=64, n_u=24, z_base=0.0, name="bro_shin_keel",
    )
    knee_crest = _beveled_poly(
        np.array([[0.0, 74.0], [26.0, 56.0], [18.0, 40.0], [0.0, 50.0], [-18.0, 40.0], [-26.0, 56.0]], dtype=np.float64),
        z_thick=8.8, bevel=1.5, z_base=0.0, name="bro_knee_cap",
    )
    gem = make_faceted_diamond_gem_mm(0.0, 18.0, 7.2, 13.0, z_base=4.0, z_girdle=9.0, z_apex=12.4)
    parts.extend([keel, knee_crest, gem])

    flat = clip_flat_back_mm(union_all(parts))
    bridges = [
        (0.0, 36.0, 14.0, 3.0, 10.5, "x"),
        (0.0, -36.0, 14.0, 3.0, 10.5, "x"),
    ]
    return _curved_wrap_clean(flat, r_horiz=62.0, r_vert=None, bridge_specs=bridges, max_edge_mm=2.5)


def c004_p01_hex_suit_buckle() -> mf.Manifold:
    """Chamfered hexagonal Bronya tactical suit buckle customized with raised Truth crystal core."""
    base = make_tactical_qr_buckle(webbing_w_mm=24.0, style="hex_clasp", z_thick=8.0, part="frame_onepiece")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.2, 6.6, z_base=4.0, z_girdle=7.6, z_apex=10.0)
    return _ground(clip_flat_back_mm(base + gem))


def c004_p02_geometric_cyber_hairclip() -> mf.Manifold:
    """Sleek angular double-chevron Silverwing cyber hairclip with micro-bolts & flush hair-clip tunnel."""
    outer = _ensure_ccw(np.array([
        [-24.0, 0.0], [-16.0, 11.0], [16.0, 11.0], [24.0, 0.0], [16.0, -11.0], [-16.0, -11.0]
    ], dtype=np.float64))
    body = _beveled_poly(outer, z_thick=5.8, bevel=1.2, bot_bevel=0.3, name="bro_hclip")
    chan = _chamfered_box(26.0, 5.4, 2.0, bevel=0.4, cx=0.0, cy=0.0, z0=4.4)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.2, 4.2, z_base=3.0, z_girdle=5.6, z_apex=7.8)
    bolts = mirror_x_union(_hex_bolt_boss(16.0, 0.0, 2.0, 2.5, 6.4))
    full = clip_flat_back_mm((body - chan) + gem + bolts)
    full = _hair_clip_rear_tunnel(full, cx=0.0, cy=0.0, wide=True)
    return _ground(full)


def c004_p03_tactical_suit_zip_pull() -> mf.Manifold:
    """Tapered hexagonal Bronya cyber-jacket zipper pull with knurled thumb bay & top jump-ring eyelet."""
    pts = _ensure_ccw(np.array([
        [-6.0, 16.0], [6.0, 16.0], [10.0, 0.0], [8.5, -17.0], [0.0, -22.0], [-8.5, -17.0], [-10.0, 0.0]
    ], dtype=np.float64))
    body = _beveled_poly(pts, z_thick=5.4, bevel=1.0, bot_bevel=0.3, name="bro_zip")
    bay = _chamfered_box(11.0, 18.0, 1.8, bevel=0.35, cx=0.0, cy=-4.0, z0=4.1)
    ribs = union_all([_chamfered_box(9.2, 1.8, 1.6, bevel=0.3, cx=0.0, cy=float(y), z0=4.0) for y in (-10.0, -5.5, -1.0, 3.5)])
    eye = make_jump_ring_eyelet(0.0, 19.0, outer_r=5.0, hole_r=2.2, z_base=0.0, z_top=5.2, bevel=0.75, n_seg=32)
    return _ground(clip_flat_back_mm((body - bay) + ribs + eye))


def c004_h04_truth_back_belt_reactor_crest() -> mf.Manifold:
    """Winged Herrscher of Truth back-belt mecha stabilizer crest with triple-hex thrusters & core crystal."""
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-58.0, 12.0], [-36.0, 32.0], [0.0, 38.0], [36.0, 32.0], [58.0, 12.0],
        [46.0, -24.0], [18.0, -36.0], [-18.0, -36.0], [-46.0, -24.0],
    ], dtype=np.float64)), max_edge=3.6)
    base = _beveled_poly(outer, z_thick=7.4, bevel=1.6, bot_bevel=0.4, name="bro_back_base")
    # Recessed twin flank coolant vent bays + cooling slats
    bay_r = _chamfered_box(18.0, 28.0, 2.8, bevel=0.5, cx=33.0, cy=-2.0, z0=5.4)
    fins_r = union_all([_chamfered_box(16.0, 3.2, 2.4, bevel=0.4, cx=33.0, cy=float(y), z0=5.2) for y in (-10.0, -2.0, 6.0)])
    # Swept sculpted cyber stabilizer ribs + 6 hex bolts
    rib_r = _centerline_ribbon([(18.0, 26.0), (38.0, 24.0), (54.0, 10.0), (44.0, -18.0)], [3.2, 3.8, 3.4, 2.8], prof_concave_fluted_band(3.2, 8.8, 9.2, 6.8), n_s=48, n_u=20, z_base=0.0)
    bolts_r = union_all([_hex_bolt_boss(bx, by, 2.4, 4.0, 8.4) for (bx, by) in [(22.0, 22.0), (44.0, -12.0), (22.0, -24.0)]])
    # Central stepped hexagonal reactor ring + cyan faceted crystal core
    hx_o = _reg_poly(6, 20.5, 22.0, phase_deg=90.0)
    hx_i = _reg_poly(6, 13.5, 14.5, phase_deg=90.0)
    ring = make_beveled_frame_ring(hx_o, 0.5 * (hx_o + hx_i), hx_i, z_base=2.5, z_outer_lip=6.6, z_ridge=9.8, z_inner_lip=6.6, name="bro_bk_hx")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 8.4, 11.2, z_base=3.8, z_girdle=8.4, z_apex=12.0)
    full = clip_flat_back_mm((base - mirror_x_union(bay_r)) + mirror_x_union(fins_r + rib_r + bolts_r) + ring + gem)
    full = apply_brooch_pin_channel(full, cx=0.0, cy=0.0, length=32.0, width=5.6, depth=1.75)
    full = apply_magnet_pocket(full, cx=-22.0, cy=0.0, dia=8.2, depth=2.0)
    full = apply_magnet_pocket(full, cx=22.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground(full)


def c004_p04_silverwing_rank_plaque() -> mf.Manifold:
    """Angular Silverwing squad shoulder rank badge with recessed bezel, chevrons & flush magnet + stitch."""
    outer = _ensure_ccw(np.array([[-28.0, 8.0], [-18.0, 18.0], [18.0, 18.0], [28.0, 8.0], [24.0, -14.0], [0.0, -18.0], [-24.0, -14.0]], dtype=np.float64))
    base = _beveled_poly(outer, z_thick=6.2, bevel=1.3, bot_bevel=0.35)
    bay = _chamfered_box(36.0, 20.0, 2.0, bevel=0.45, cx=0.0, cy=1.0, z0=4.6)
    chev = _beveled_poly(np.array([[-13.0, -4.0], [0.0, 9.0], [13.0, -4.0], [13.0, -9.0], [0.0, 4.0], [-13.0, -9.0]], dtype=np.float64), z_thick=2.8, bevel=0.45, z_base=4.2, bot_bevel=0.0)
    bolts = mirror_x_union(_hex_bolt_boss(20.0, 6.0, 2.0, 3.0, 6.8))
    full = clip_flat_back_mm((base - bay) + chev + bolts)
    full = apply_magnet_pocket(full, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    full = apply_recessed_stitch_tunnel(full, cx=-13.0, cy=-2.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.1, tunnel_h=1.35, pocket_len=1.8, axis="x")
    full = apply_recessed_stitch_tunnel(full, cx=13.0, cy=-2.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.1, tunnel_h=1.35, pocket_len=1.8, axis="x")
    return _ground(full)


# ===========================================================================
# C005 — SEELE VOLLEREI / VELIONA (Stygian Nymph)
# ===========================================================================
def c005_h01_gothic_butterfly_hairpin() -> mf.Manifold:
    """Layered 2-tier openwork gothic swallowtail butterfly hairpin (Saule / Veliona duality)."""
    parts: list[mf.Manifold] = []

    # Upper sweeping forewing frame (C^2 sculpted gothic lace ribbon, mirrored L/R)
    fw_pts = [(3.0, 8.0), (16.0, 26.0), (36.0, 32.0), (42.0, 18.0), (30.0, 4.0), (10.0, 2.0)]
    fw_r = _centerline_ribbon(
        fw_pts, [2.8, 3.6, 3.8, 3.2, 2.8, 2.6],
        prof_concave_fluted_band(1.8, 6.2, 6.6, 4.6), n_s=64, n_u=22, name="seele_fw",
    )
    # Lower tailed swallowtail hindwing frame
    hw_pts = [(6.0, 2.0), (28.0, 0.0), (34.0, -14.0), (20.0, -32.0), (12.0, -24.0), (4.0, -10.0)]
    hw_r = _centerline_ribbon(
        hw_pts, [2.6, 3.0, 3.2, 2.6, 2.4, 2.4],
        prof_baroque_keel(1.8, 6.0, sharpness=0.65), n_s=56, n_u=20, name="seele_hw",
    )
    # Gothic stained-glass internal wing tracery ribs + faceted wing-eye teardrop gems!
    trac_r = union_all([
        _beveled_bar_2d((8.0, 5.0), (34.0, 24.0), width=3.2, z_thick=4.8, bevel=0.65),
        _beveled_bar_2d((10.0, 3.0), (34.0, 12.0), width=2.8, z_thick=4.6, bevel=0.6),
        _beveled_bar_2d((8.0, -4.0), (26.0, -14.0), width=3.0, z_thick=4.6, bevel=0.6),
        _faceted_teardrop_gem(24.0, 17.5, 4.6, 6.4, 4.6, z_base=0.0, z_girdle=4.6, z_apex=7.4),
        make_faceted_diamond_gem_mm(20.0, -11.0, 4.0, 5.2, z_base=0.0, z_girdle=4.6, z_apex=7.2),
        make_domed_bead_mm(36.0, 24.0, 2.4, 2.4, z_base=0.0, z_foot=2.6, z_peak=6.6, n_ang=18, n_rad=6),
        make_domed_bead_mm(21.0, -29.0, 2.2, 2.2, z_base=0.0, z_foot=2.4, z_peak=6.0, n_ang=18, n_rad=6),
    ])
    # Curled baroque gothic butterfly antenna
    ant_r = _centerline_ribbon(
        [(2.5, 14.0), (6.0, 24.0), (13.0, 30.0), (16.5, 26.0)],
        [1.8, 1.7, 1.5, 1.2], prof_baroque_keel(1.6, 4.8, sharpness=0.6), n_s=36, n_u=16, name="seele_ant",
    )
    parts.append(mirror_x_union(fw_r + hw_r + trac_r + ant_r))

    # Sculpted segmented filigree thorax body with graduated pearl dome segments (solid backing for rear clip!)
    thorax = _beveled_poly(
        np.array([[-7.5, 14.0], [7.5, 14.0], [6.8, -14.0], [0.0, -24.0], [-6.8, -14.0]], dtype=np.float64),
        z_thick=6.2, bevel=1.4, bot_bevel=0.35, name="seele_thorax",
    )
    segs = union_all([
        make_domed_bead_mm(0.0, 12.0, 4.4, 4.4, z_base=2.0, z_foot=5.8, z_peak=9.0, n_ang=24, n_rad=8),
        make_faceted_diamond_gem_mm(0.0, 1.0, 4.8, 7.6, z_base=2.4, z_girdle=6.4, z_apex=9.8),
        make_domed_bead_mm(0.0, -11.5, 3.6, 4.6, z_base=2.0, z_foot=5.4, z_peak=8.2, n_ang=22, n_rad=8),
    ])
    parts.extend([thorax, segs])

    full = clip_flat_back_mm(union_all(parts))
    full = _hair_clip_rear_tunnel(full, cx=0.0, cy=2.0, wide=False)
    full = apply_magnet_pocket(full, cx=0.0, cy=-10.0, dia=6.2, depth=2.0)
    return _ground(full)


def c005_h02_stygian_lace_keyhole_brooch() -> mf.Manifold:
    """Baroque Stygian Nymph gothic lace-frame & keyhole chest brooch inspired by DokiDoki-R ref."""
    parts: list[mf.Manifold] = []

    # 1. Scalloped gothic cartouche foundation plaque with keyhole recess motif
    ang = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
    rx = 32.0 * (0.92 + 0.08 * np.cos(8.0 * ang))
    ry = 39.0 * (0.93 + 0.07 * np.cos(8.0 * ang))
    outer_c = _ensure_ccw(np.column_stack([rx * np.cos(ang), ry * np.sin(ang)]))
    base = _beveled_poly(outer_c, z_thick=6.0, bevel=1.5, bot_bevel=0.35, name="seele_cartouche")

    # Recessed gothic keyhole relief bay in center (iconic Stygian Nymph motif!)
    kh_circ = mf.Manifold.cylinder(2.6, 8.8, 9.6, circular_segments=32).translate([0.0, 5.0, 4.2])
    kh_trap = _beveled_poly(
        np.array([[-4.6, 2.0], [4.6, 2.0], [7.6, -17.0], [-7.6, -17.0]], dtype=np.float64),
        z_thick=2.6, bevel=0.5, z_base=4.2, bot_bevel=0.0,
    )
    parts.append(base - (kh_circ + kh_trap))

    # 2. Ornate baroque lace S-scrolls framing the outer cartouche + crown finial + chain eyelets
    s_out = [(6.0, 38.0), (24.0, 42.0), (40.0, 26.0), (38.0, 2.0), (36.0, -22.0), (20.0, -38.0), (6.0, -40.0)]
    lace_r = _centerline_ribbon(
        s_out, [3.0, 3.6, 3.8, 3.4, 3.4, 3.2, 2.8],
        prof_concave_fluted_band(1.8, 7.6, 8.2, 5.6), n_s=72, n_u=22, name="seele_lace",
    )
    # Winged mini-butterfly finial perched atop the keyhole frame
    mini_w = _faceted_petal_or_leaf(20.0, 12.0, z_foot=2.0, z_peak=7.8, sharpness=0.68, n_s=36, n_u=18).rotate([0.0, 0.0, -52.0]).translate([3.0, 34.0, 0.0])
    pearls_r = union_all([
        make_domed_bead_mm(px, py, 2.6, 2.6, z_base=2.0, z_foot=5.8, z_peak=8.8, n_ang=20, n_rad=8)
        for (px, py) in [(26.0, 34.0), (36.0, 12.0), (34.0, -14.0), (20.0, -34.0)]
    ])
    eye_r = make_jump_ring_eyelet(26.0, -42.0, outer_r=5.0, hole_r=2.2, z_base=0.0, z_top=5.0, bevel=0.75, n_seg=32)
    parts.append(mirror_x_union(union_all([lace_r, mini_w, pearls_r, eye_r])))

    # 3. Proud raised crimson diamond gem perched inside the keyhole crown + keyhole rim bead ring
    parts.append(make_beveled_diamond_bezel_mm(0.0, 5.0, 8.2, 9.6, 5.8, 6.8, 3.2, 4.0, z_base=2.2, z_skirt=4.8, z_ridge=8.6, z_groove=5.8))
    parts.append(make_faceted_diamond_gem_mm(0.0, 5.0, 3.1, 3.9, z_base=4.0, z_girdle=7.0, z_apex=10.6))
    parts.append(_faceted_teardrop_gem(0.0, -39.0, 5.8, 8.5, 6.8, z_base=0.0, z_girdle=5.2, z_apex=8.6))

    full = clip_flat_back_mm(union_all(parts))
    full = apply_brooch_pin_channel(full, cx=0.0, cy=14.0, length=32.0, width=5.6, depth=1.75)
    full = apply_magnet_pocket(full, cx=0.0, cy=-10.0, dia=8.2, depth=2.0)
    full = apply_magnet_pocket(full, cx=0.0, cy=24.0, dia=8.2, depth=2.0)
    return _ground(full)


def c005_h03_curved_gothic_choker_clasp() -> mf.Manifold:
    """Curved adult-neck-contoured gothic filigree choker clasp with pointed quatrefoil centerpiece."""
    half_w = 68.0
    parts: list[mf.Manifold] = []

    # 1. Twin flared baroque lace collar bands curving gracefully across neck
    xs = np.linspace(-half_w, half_w, 15)
    ys = 4.0 * np.cos(0.5 * math.pi * xs / half_w)
    hw = 7.4 - 2.0 * np.abs(xs / half_w)
    collar = _ribbon(
        np.column_stack([xs, ys - hw]),
        np.column_stack([xs, ys + hw]),
        prof_concave_fluted_band(1.8, 5.6, 5.8, 4.0), n_s=80, n_u=24, name="seele_choker_band",
    )
    parts.append(collar)

    # 2. Scalloped lace scroll border along top & bottom collar edges (mirrored)
    sc_u = [(14.0, 10.0), (28.0, 14.5), (44.0, 11.0), (60.0, 7.0)]
    sc_l = [(14.0, -8.0), (28.0, -13.5), (44.0, -9.5), (60.0, -6.0)]
    frill_r = union_all([
        _centerline_ribbon(sc_u, [2.4, 2.8, 2.4, 2.0], prof_baroque_keel(1.6, 5.4, sharpness=0.62), n_s=44, n_u=18),
        _centerline_ribbon(sc_l, [2.4, 2.8, 2.4, 2.0], prof_baroque_keel(1.6, 5.4, sharpness=0.62), n_s=44, n_u=18),
        make_domed_bead_mm(28.0, 4.0, 2.8, 2.8, z_base=0.0, z_foot=3.0, z_peak=6.6, n_ang=20, n_rad=8),
        make_domed_bead_mm(46.0, 2.0, 2.4, 2.4, z_base=0.0, z_foot=2.8, z_peak=6.0, n_ang=18, n_rad=6),
    ])
    parts.append(mirror_x_union(frill_r))

    # 3. Pointed gothic quatrefoil centerpiece + faceted crimson teardrop pendant drop!
    parts.append(make_orthogonal_4pt_star_mm(0.0, 2.0, 17.0, 22.0, 26.0, 6.2, 6.2, z_base=0.0, z_skirt=2.4, z_valley=5.6, z_apex=8.6))
    parts.append(make_beveled_diamond_bezel_mm(0.0, 2.0, 10.5, 13.5, 7.4, 9.6, 4.2, 5.6, z_base=0.0, z_skirt=2.8, z_ridge=8.2, z_groove=5.0))
    parts.append(make_faceted_diamond_gem_mm(0.0, 2.0, 4.0, 5.4, z_base=3.0, z_girdle=6.4, z_apex=9.8))
    parts.append(make_jump_ring_eyelet(0.0, -25.0, outer_r=4.6, hole_r=2.0, z_base=0.0, z_top=4.6, bevel=0.7, n_seg=32))

    flat = clip_flat_back_mm(union_all(parts))
    bridges = [
        (-42.0, 2.0, 12.0, 2.8, 8.6, "y"),
        (42.0, 2.0, 12.0, 2.8, 8.6, "y"),
    ]
    return _curved_wrap_clean(flat, r_horiz=68.0, r_vert=None, bridge_specs=bridges, max_edge_mm=2.2)


def c005_p01_corset_chain_link_clasp() -> mf.Manifold:
    """Gothic beveled oval-diamond corset chain link clasp with twin end eyelets."""
    o = _reg_poly(6, 15.0, 10.5, phase_deg=0.0)
    i = _offset_polygon_inward(o, 4.2)
    ring = make_beveled_frame_ring(o, 0.5 * (o + i), i, z_base=0.0, z_outer_lip=2.0, z_ridge=5.6, z_inner_lip=2.0, name="seele_link")
    bar = _beveled_bar_2d((-13.0, 0.0), (13.0, 0.0), width=4.2, z_thick=4.8, bevel=0.7)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.2, 5.2, z_base=1.5, z_girdle=4.8, z_apex=7.2)
    eyes = mirror_x_union(make_jump_ring_eyelet(17.5, 0.0, outer_r=4.6, hole_r=2.0, z_base=0.0, z_top=4.8, bevel=0.7, n_seg=32))
    return _ground(clip_flat_back_mm(ring + bar + gem + eyes))


def c005_p02_diamond_dress_eyelet() -> mf.Manifold:
    """Gothic lozenge lacing-eyelet plaque with corner pearls & twin Z=0 stitch tunnels."""
    outer = _ensure_ccw(np.array([[0.0, 16.5], [-13.5, 0.0], [0.0, -16.5], [13.5, 0.0]], dtype=np.float64))
    body = _beveled_poly(outer, z_thick=5.4, bevel=1.2, bot_bevel=0.3, name="seele_eye_plq")
    hole = mf.Manifold.cylinder(8.0, 3.2, 3.2, circular_segments=28).translate([0.0, 0.0, -1.0])
    ring = _closed_oval_ribbon(0.0, 0.0, 3.0, 3.0, 5.6, 5.6, prof_baroque_keel(2.2, 6.4, sharpness=0.6), n_seg=36, n_u=16, z_base=0.0)
    pearls = union_all([
        make_domed_bead_mm(px, py, 1.8, 1.8, z_base=1.0, z_foot=4.4, z_peak=6.2, n_ang=16, n_rad=6)
        for (px, py) in [(0.0, 11.0), (0.0, -11.0), (8.6, 0.0), (-8.6, 0.0)]
    ])
    full = clip_flat_back_mm((body + ring + pearls) - hole)
    full = apply_recessed_stitch_tunnel(full, cx=0.0, cy=9.0, bar_width=2.6, bar_thick=1.15, tunnel_w=2.1, tunnel_h=1.35, pocket_len=1.8, axis="x")
    full = apply_recessed_stitch_tunnel(full, cx=0.0, cy=-9.0, bar_width=2.6, bar_thick=1.15, tunnel_w=2.1, tunnel_h=1.35, pocket_len=1.8, axis="x")
    return _ground(full)


def c005_p03_stygian_ribbon_drop() -> mf.Manifold:
    """Faceted gothic lance-and-butterfly pendant drop finial with top jump-ring eyelet."""
    spear = _faceted_petal_or_leaf(32.0, 15.0, z_foot=1.8, z_peak=6.4, sharpness=0.76, n_s=38, n_u=18).rotate([0.0, 0.0, 180.0]).translate([0.0, 10.0, 0.0])
    wing_r = _faceted_petal_or_leaf(13.0, 7.6, z_foot=1.6, z_peak=5.6, sharpness=0.65, n_s=28, n_u=14).rotate([0.0, 0.0, -58.0]).translate([2.0, 5.0, 0.0])
    gem = make_faceted_diamond_gem_mm(0.0, 4.0, 4.0, 5.6, z_base=2.0, z_girdle=5.6, z_apex=8.2)
    eye = make_jump_ring_eyelet(0.0, 14.5, outer_r=4.6, hole_r=2.1, z_base=0.0, z_top=4.8, bevel=0.7, n_seg=32)
    return _ground(clip_flat_back_mm(spear + mirror_x_union(wing_r) + gem + eye))


def c005_h04_stygian_keyhole_belt_buckle() -> mf.Manifold:
    """Pierced Gothic Butterfly-Wing & Quatrefoil Lace Corset Clasp (winged silhouette, Stygian keyhole center)."""
    parts: list[mf.Manifold] = []

    # 1. Dramatic soaring gothic butterfly upper wings (sweeping up to Y=+48, X=±68) & swallowtail hindwings (Y=-48)!
    uw_out = [(14.0, 15.0), (34.0, 44.0), (60.0, 48.0), (68.0, 24.0), (50.0, 4.0), (18.0, 4.0)]
    hw_out = [(16.0, 2.0), (50.0, -5.0), (56.0, -25.0), (34.0, -48.0), (20.0, -34.0), (14.0, -14.0)]
    uw_rib = _centerline_ribbon(uw_out, [3.2, 4.0, 4.4, 3.6, 3.2, 2.8], prof_concave_fluted_band(1.8, 7.6, 8.0, 5.4), n_s=64, n_u=22, name="seele_b_uw")
    hw_rib = _centerline_ribbon(hw_out, [3.0, 3.6, 3.8, 3.2, 2.8, 2.8], prof_baroque_keel(1.8, 7.2, sharpness=0.66), n_s=56, n_u=20, name="seele_b_hw")

    # Gothic stained-glass wing tracery ribs + vertical waist-strap loop bar inside wing aperture (dual 26mm strap openings!)
    trac_r = union_all([
        _beveled_bar_2d((18.0, 11.0), (58.0, 38.0), width=3.4, z_thick=5.8, bevel=0.7),
        _beveled_bar_2d((18.0, 6.0), (60.0, 18.0), width=3.2, z_thick=5.6, bevel=0.65),
        _beveled_bar_2d((18.0, -6.0), (48.0, -21.0), width=3.2, z_thick=5.6, bevel=0.65),
        # Sturdy vertical gothic strap bar framing a clean 26mm pass-through waist strap slot inside the wing!
        _beveled_bar_2d((36.0, 36.0), (36.0, -30.0), width=4.8, z_thick=6.2, bevel=0.8),
        _faceted_teardrop_gem(48.0, 28.0, 5.4, 7.6, 5.4, z_base=0.0, z_girdle=5.4, z_apex=8.6),
        make_faceted_diamond_gem_mm(41.0, -19.0, 4.8, 6.4, z_base=0.0, z_girdle=5.2, z_apex=8.2),
        make_domed_bead_mm(60.0, 41.0, 3.0, 3.0, z_base=0.0, z_foot=3.2, z_peak=7.6, n_ang=20, n_rad=8),
        make_domed_bead_mm(35.0, -44.0, 2.8, 2.8, z_base=0.0, z_foot=3.0, z_peak=7.2, n_ang=18, n_rad=6),
    ])
    parts.append(mirror_x_union(uw_rib + hw_rib + trac_r))

    # 2. Central pointed Gothic Quatrefoil Cathedral Escutcheon with Stygian keyhole recess!
    qf_poly = _subdivide_polygon(_ensure_ccw(np.array([
        [0.0, 42.0], [15.0, 27.0], [22.0, 12.0], [20.0, -12.0],
        [14.0, -28.0], [0.0, -44.0], [-14.0, -28.0], [-20.0, -12.0],
        [-22.0, 12.0], [-15.0, 27.0],
    ], dtype=np.float64)), max_edge=3.0)
    qf_base = _beveled_poly(qf_poly, z_thick=7.4, bevel=1.6, bot_bevel=0.4, name="seele_qf_base")
    kh_c = mf.Manifold.cylinder(2.8, 6.8, 7.6, circular_segments=32).translate([0.0, 6.0, 5.2])
    kh_t = _beveled_poly(np.array([[-3.6, 3.5], [3.6, 3.5], [6.2, -13.5], [-6.2, -13.5]], dtype=np.float64), z_thick=2.8, bevel=0.45, z_base=5.2, bot_bevel=0.0)
    parts.append(qf_base - (kh_c + kh_t))

    # Pointed ogee lace border framing quatrefoil + upper crimson heart diamond + lower gothic finial!
    ogee_r = _centerline_ribbon([(0.0, 40.0), (16.0, 24.0), (20.0, 0.0), (15.0, -24.0), (0.0, -41.0)], [2.6, 3.2, 3.2, 3.0, 2.4], prof_concave_fluted_band(3.2, 9.0, 9.4, 6.8), n_s=48, n_u=20, z_base=0.0)
    parts.append(mirror_x_union(ogee_r))
    parts.append(make_beveled_diamond_bezel_mm(0.0, 24.0, 7.8, 10.6, 5.4, 7.4, 2.8, 4.2, z_base=2.5, z_skirt=6.0, z_ridge=9.8, z_groove=6.8))
    parts.append(make_faceted_diamond_gem_mm(0.0, 24.0, 2.7, 4.0, z_base=4.5, z_girdle=8.0, z_apex=11.0))
    parts.append(make_domed_bead_mm(0.0, -27.0, 3.6, 4.8, z_base=2.5, z_foot=6.8, z_peak=9.8, n_ang=22, n_rad=8))

    full = clip_flat_back_mm(union_all(parts))
    full = apply_brooch_pin_channel(full, cx=0.0, cy=6.0, length=28.0, width=5.4, depth=1.75)
    full = apply_magnet_pocket(full, cx=0.0, cy=-10.0, dia=8.2, depth=2.0)
    return _ground(full)


def c005_p04_veliona_collar_brooch() -> mf.Manifold:
    """Miniature Veliona gothic swallowtail collar clasp with crimson faceted heart gem & brooch bay."""
    w_r = _faceted_petal_or_leaf(24.0, 14.0, z_foot=1.8, z_peak=6.6, sharpness=0.68, n_s=36, n_u=18).rotate([0.0, 0.0, -56.0]).translate([4.0, 4.0, 0.0])
    w_l = _faceted_petal_or_leaf(19.0, 11.0, z_foot=1.8, z_peak=6.0, sharpness=0.68, n_s=32, n_u=16).rotate([0.0, 0.0, -124.0]).translate([4.0, -2.0, 0.0])
    core = _beveled_poly(_reg_poly(8, 13.0, 15.0, phase_deg=22.5), z_thick=5.6, bevel=1.2, bot_bevel=0.3)
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 9.6, 12.0, 6.6, 8.4, 3.6, 4.8, z_base=1.8, z_skirt=4.6, z_ridge=8.0, z_groove=5.2)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 3.5, 4.6, z_base=3.2, z_girdle=6.4, z_apex=9.2)
    full = clip_flat_back_mm(mirror_x_union(w_r + w_l) + core + bez + gem)
    full = apply_brooch_pin_channel(full, cx=0.0, cy=0.0, length=26.0, width=5.4, depth=1.75)
    return _ground(full)


# ===========================================================================
# C006 — FU HUA (Azure Empyrea / Herrscher of Sentience)
# ===========================================================================
def c006_h01_shenzhou_phoenix_crown() -> mf.Manifold:
    """Curved Shenzhou phoenix-feather scroll hair crown (guan) with 5 soaring phoenix plumes & azure jade cabochon."""
    half_w = 78.0
    parts: list[mf.Manifold] = []

    # 1. Curved Shenzhou concave-fluted imperial headband spine
    xs = np.linspace(-half_w, half_w, 15)
    ys = 10.0 * np.cos(0.5 * math.pi * xs / half_w)
    hw = 5.6 - 1.4 * np.abs(xs / half_w)
    band = _ribbon(
        np.column_stack([xs, ys - hw]),
        np.column_stack([xs, ys + hw]),
        prof_concave_fluted_band(1.8, 5.4, 5.8, 4.0), n_s=84, n_u=24, name="fh_crown_band",
    )
    parts.append(band)

    # 2. Five soaring sculpted C^2 Shenzhou phoenix plume feathers fanning radially upward!
    plume_ctr = _faceted_petal_or_leaf(46.0, 14.0, z_foot=2.0, z_peak=8.0, sharpness=0.72, n_s=48, n_u=22).translate([0.0, 18.0, 0.0])
    plume_1 = _faceted_petal_or_leaf(40.0, 12.2, z_foot=1.8, z_peak=7.2, sway=3.2, sharpness=0.70, n_s=44, n_u=20).rotate([0.0, 0.0, -24.0]).translate([11.0, 17.0, 0.0])
    plume_2 = _faceted_petal_or_leaf(32.0, 10.6, z_foot=1.8, z_peak=6.4, sway=3.6, sharpness=0.68, n_s=40, n_u=18).rotate([0.0, 0.0, -48.0]).translate([24.0, 14.0, 0.0])
    # Shenzhou ruyi auspicious-cloud scroll volutes framing temple arches
    cloud_c = [(26.0, 10.0), (42.0, 21.0), (58.0, 17.0), (68.0, 6.0), (56.0, 4.0)]
    cloud_r = _centerline_ribbon(
        cloud_c, [2.8, 3.4, 3.0, 2.4, 2.0],
        prof_baroque_keel(1.8, 5.8, sharpness=0.60), n_s=48, n_u=20, name="fh_cloud_scroll",
    )
    beads_r = union_all([
        make_domed_bead_mm(px, py, pr, pr, z_base=0.0, z_foot=2.6, z_peak=6.6, n_ang=20, n_rad=8)
        for (px, py, pr) in [(17.0, 15.0, 2.8), (34.0, 11.5, 2.6), (48.0, 19.0, 2.8), (58.0, 8.0, 2.4)]
    ])
    parts.extend([plume_ctr, mirror_x_union(plume_1 + plume_2 + cloud_r + beads_r)])

    # 3. Carved domed azure-jade center cabochon in beaded gold oval ring bezel
    parts.append(_closed_oval_ribbon(0.0, 16.0, 7.6, 10.2, 12.4, 15.0, prof_baroque_keel(2.0, 7.4, sharpness=0.58), n_seg=48, n_u=20, name="fh_jade_bez"))
    parts.append(make_domed_bead_mm(0.0, 16.0, 7.4, 10.0, z_base=2.0, z_foot=5.0, z_peak=9.8, n_ang=32, n_rad=10))

    flat = clip_flat_back_mm(union_all(parts))
    bridges = [
        (0.0, 11.0, 10.4, 2.6, 8.6, "y"),
        (-50.0, 6.0, 10.4, 2.6, 8.4, "y"),
        (50.0, 6.0, 10.4, 2.6, 8.4, "y"),
    ]
    return _curved_wrap_clean(flat, r_horiz=79.5, r_vert=128.0, bridge_specs=bridges, max_edge_mm=2.2)


def c006_h02_yinyang_cloud_hairpin() -> mf.Manifold:
    """Shenzhou Yin-Yang Tai Chi & auspicious-cloud filigree hairpin (zan) with sculpted shaft & tassel eyelet."""
    parts: list[mf.Manifold] = []
    cx, cy = -30.0, 0.0
    R = 22.0

    # 1. Stepped circular Shenzhou medallion frame around Yin-Yang Tai Chi disc
    parts.append(
        _closed_oval_ribbon(
            cx, cy, R - 4.4, R - 4.4, R, R,
            prof_concave_fluted_band(1.8, 7.2, 7.6, 5.4), n_seg=64, n_u=22, name="fh_yy_ring",
        )
    )
    # Solid medallion backing disc (deep enough for rear clip/magnet)
    parts.append(mf.Manifold.cylinder(4.8, R - 2.0, R - 2.0, circular_segments=48).translate([cx, cy, 0.0]))

    # 2. Genuine curved S-wave Tai Chi Yin-Yang relief (raised Yang crescent + opposite beads!)
    r_in = R - 4.2
    yang_pts = []
    # Outer right semicircle from -pi/2 to +pi/2
    for a in np.linspace(-0.5 * math.pi, 0.5 * math.pi, 28):
        yang_pts.append((cx + r_in * math.cos(a), cy + r_in * math.sin(a)))
    # Upper inward S-lobe centered at (cx, cy + 0.5*r_in) from +pi/2 to -pi/2 (going right/convex)
    for a in np.linspace(0.5 * math.pi, -0.5 * math.pi, 18):
        yang_pts.append((cx + 0.5 * r_in * math.cos(a), cy + 0.5 * r_in + 0.5 * r_in * math.sin(a)))
    # Lower outward S-lobe centered at (cx, cy - 0.5*r_in) from +pi/2 to +3pi/2 (going left/bulging into Yin)
    for a in np.linspace(0.5 * math.pi, 1.5 * math.pi, 18):
        yang_pts.append((cx + 0.5 * r_in * math.cos(a), cy - 0.5 * r_in + 0.5 * r_in * math.sin(a)))
    yang_poly = _ensure_ccw(np.asarray(yang_pts, dtype=np.float64))
    parts.append(_beveled_poly(yang_poly, z_thick=2.6, bevel=0.55, z_base=4.2, bot_bevel=0.0, name="fh_yang_half"))
    # Opposite Tai Chi eyes: recessed pit on raised Yang half, proud bead on lower Yin half!
    yin_eye = make_domed_bead_mm(cx, cy + 0.5 * r_in, 3.2, 3.2, z_base=3.0, z_foot=4.6, z_peak=7.2, n_ang=22, n_rad=8)
    yang_eye_cut = mf.Manifold.cylinder(2.6, 3.0, 3.4, circular_segments=24).translate([cx, cy - 0.5 * r_in, 4.9])

    # 3. Sweeping auspicious-cloud xiangyun ribbons cradling the medallion + sturdy tapered zan pin shaft!
    cl1 = _centerline_ribbon(
        [(cx - 24.0, -10.0), (cx - 14.0, -24.0), (cx + 8.0, -24.0), (cx + 26.0, -14.0), (cx + 42.0, -18.0)],
        [2.6, 3.4, 3.2, 3.0, 2.0], prof_baroque_keel(1.8, 6.4, sharpness=0.60), n_s=52, n_u=20, name="fh_cl1",
    )
    cl2 = _centerline_ribbon(
        [(cx - 22.0, 14.0), (cx - 4.0, 25.0), (cx + 18.0, 22.0), (cx + 32.0, 12.0), (cx + 46.0, 14.0)],
        [2.4, 3.2, 3.0, 2.8, 1.8], prof_baroque_keel(1.8, 6.4, sharpness=0.60), n_s=52, n_u=20, name="fh_cl2",
    )
    # Tapered beveled hairpin shaft extending right (+X) to ~+72mm (con-safe rounded tip >= 3.2mm!)
    shaft_pts = [
        (cx + 16.0, 0.0), (cx + 46.0, 0.0), (cx + 76.0, 0.0), (cx + 100.0, 0.0)
    ]
    shaft = _centerline_ribbon(
        shaft_pts, [4.6, 3.8, 2.8, 1.8],
        prof_concave_fluted_band(1.8, 6.2, 6.2, 4.6), n_s=48, n_u=20, min_tip_w=3.2, name="fh_shaft",
    )
    # Tassel eyelet hanging gracefully below cloud curve + decorative cloud pearls
    eye = make_jump_ring_eyelet(cx + 4.0, -28.0, outer_r=4.8, hole_r=2.1, z_base=0.0, z_top=4.8, bevel=0.7, n_seg=32)
    pearls = union_all([
        make_domed_bead_mm(px, py, 2.5, 2.5, z_base=1.0, z_foot=5.2, z_peak=7.6, n_ang=18, n_rad=6)
        for (px, py) in [(cx - 21.0, 0.0), (cx + 21.0, 0.0), (cx + 34.0, 0.0), (cx + 48.0, 0.0)]
    ])
    parts.extend([yin_eye, cl1, cl2, shaft, eye, pearls])

    full = clip_flat_back_mm(union_all(parts) - yang_eye_cut)
    full = apply_magnet_pocket(full, cx=cx, cy=cy, dia=8.2, depth=2.0)
    full = _hair_clip_rear_tunnel(full, cx=cx + 10.0, cy=0.0, wide=False)
    return _ground(full)


def c006_h03_octagonal_jade_waist_medallion() -> mf.Manifold:
    """Carved Shenzhou octagonal jade waist medallion (yupei) with phoenix-cloud relief & 3-tassel spreader."""
    parts: list[mf.Manifold] = []

    # 1. Multi-stepped chamfered octagonal outer jade plaque
    oct_o = _reg_poly(8, 36.0, 39.0, phase_deg=22.5)
    oct_m = _reg_poly(8, 28.5, 31.0, phase_deg=22.5)
    oct_i = _reg_poly(8, 24.5, 26.5, phase_deg=22.5)
    base = _beveled_poly(oct_o, z_thick=7.4, bevel=1.6, bot_bevel=0.4, name="fh_yupei_base")
    # Recessed carved jade enamel bay
    bay = _beveled_poly(oct_i, z_thick=2.8, bevel=0.6, z_base=5.2, bot_bevel=0.0)
    parts.append(base - bay)

    # Raised beveled inner octagonal huiwen frame ring + 8 corner cloud bosses
    parts.append(make_beveled_frame_ring(oct_m, 0.5 * (oct_m + oct_i), oct_i, z_base=2.0, z_outer_lip=6.0, z_ridge=8.4, z_inner_lip=5.8, name="fh_oct_rim"))
    for k in range(8):
        a = math.radians(k * 45.0 + 22.5)
        parts.append(make_domed_bead_mm(32.0 * math.cos(a), 34.5 * math.sin(a), 2.5, 2.5, z_base=3.0, z_foot=6.8, z_peak=8.8, n_ang=18, n_rad=6))

    # 2. Central carved phoenix-wing cloud scrolls inside jade bay + proud domed jade cabochon!
    phx_c = [(4.0, -14.0), (15.0, -8.0), (18.0, 6.0), (10.0, 17.0), (4.0, 14.0)]
    phx_r = _centerline_ribbon(phx_c, [2.4, 3.0, 3.2, 2.6, 2.0], prof_baroque_keel(4.6, 8.6, sharpness=0.65), n_s=44, n_u=18, z_base=3.0)
    parts.append(mirror_x_union(phx_r))
    parts.append(make_beveled_diamond_bezel_mm(0.0, 0.0, 10.5, 13.0, 7.4, 9.2, 4.2, 5.4, z_base=3.0, z_skirt=5.4, z_ridge=9.2, z_groove=6.6))
    parts.append(make_domed_bead_mm(0.0, 0.0, 4.4, 5.6, z_base=4.5, z_foot=6.8, z_peak=10.4, n_ang=26, n_rad=9))

    # 3. Top ruyi suspension crown bail + bottom 3-eyelet tassel spreader bar!
    top_crown = _beveled_poly(np.array([[-14.0, 34.0], [14.0, 34.0], [9.0, 45.0], [-9.0, 45.0]], dtype=np.float64), z_thick=6.4, bevel=1.1, bot_bevel=0.3)
    top_bail = make_jump_ring_eyelet(0.0, 48.0, outer_r=7.0, hole_r=3.2, z_base=0.0, z_top=6.2, bevel=0.9, n_seg=36)
    bot_bar = _chamfered_box(36.0, 7.6, 5.6, bevel=0.9, cx=0.0, cy=-38.5, z0=0.0)
    bot_eyes = union_all([
        make_jump_ring_eyelet(bx, -44.0, outer_r=4.6, hole_r=2.0, z_base=0.0, z_top=4.8, bevel=0.7, n_seg=32)
        for bx in (-14.0, 0.0, 14.0)
    ])
    parts.extend([top_crown, top_bail, bot_bar, bot_eyes])

    full = clip_flat_back_mm(union_all(parts))
    full = apply_brooch_pin_channel(full, cx=0.0, cy=0.0, length=28.0, width=5.4, depth=1.75)
    full = apply_magnet_pocket(full, cx=0.0, cy=14.0, dia=8.2, depth=2.0)
    full = apply_magnet_pocket(full, cx=0.0, cy=-14.0, dia=8.2, depth=2.0)
    return _ground(full)


def c006_p01_taichi_sleeve_pin() -> mf.Manifold:
    """Circular Shenzhou Tai Chi sleeve clasp with S-divider relief, beaded rim & flush magnet + stitch tunnel."""
    R = 19.0
    ring = _closed_oval_ribbon(0.0, 0.0, R - 3.6, R - 3.6, R, R, prof_baroque_keel(1.8, 6.2, sharpness=0.6), n_seg=48, n_u=18)
    disc = mf.Manifold.cylinder(4.8, R - 1.5, R - 1.5, circular_segments=44)
    r_in = R - 3.4
    yp = []
    for a in np.linspace(-0.5 * math.pi, 0.5 * math.pi, 22):
        yp.append((r_in * math.cos(a), r_in * math.sin(a)))
    for a in np.linspace(0.5 * math.pi, -0.5 * math.pi, 14):
        yp.append((0.5 * r_in * math.cos(a), 0.5 * r_in + 0.5 * r_in * math.sin(a)))
    for a in np.linspace(0.5 * math.pi, 1.5 * math.pi, 14):
        yp.append((0.5 * r_in * math.cos(a), -0.5 * r_in + 0.5 * r_in * math.sin(a)))
    yang = _beveled_poly(_ensure_ccw(np.asarray(yp)), z_thick=2.0, bevel=0.45, z_base=4.4, bot_bevel=0.0)
    dot1 = make_domed_bead_mm(0.0, 0.5 * r_in, 2.5, 2.5, z_base=3.0, z_foot=4.6, z_peak=6.6, n_ang=18, n_rad=6)
    cut2 = mf.Manifold.cylinder(2.2, 2.3, 2.6, circular_segments=20).translate([0.0, -0.5 * r_in, 4.9])
    full = clip_flat_back_mm((ring + disc + yang + dot1) - cut2)
    full = apply_magnet_pocket(full, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    full = apply_recessed_stitch_tunnel(full, cx=0.0, cy=10.5, bar_width=2.8, bar_thick=1.15, tunnel_w=2.1, tunnel_h=1.35, pocket_len=1.8, axis="x")
    return _ground(full)


def c006_p02_cloud_collar_frog() -> mf.Manifold:
    """Chinese auspicious-cloud pankou robe frog clasp with twin volute scrolls & flush stitch tunnels."""
    sc = [(4.0, 0.0), (14.0, 9.5), (24.0, 6.5), (26.0, -3.5), (18.0, -8.5), (11.0, -3.0)]
    scroll_r = _centerline_ribbon(sc, [3.0, 3.4, 3.0, 2.8, 2.6, 2.2], prof_baroque_keel(1.8, 5.8, sharpness=0.58), n_s=44, n_u=18)
    bar = _beveled_bar_2d((-20.0, 0.0), (20.0, 0.0), width=6.4, z_thick=4.8, bevel=0.75)
    knot = make_domed_bead_mm(0.0, 0.0, 5.2, 5.2, z_base=1.0, z_foot=4.2, z_peak=7.2, n_ang=24, n_rad=8)
    full = clip_flat_back_mm(mirror_x_union(scroll_r) + bar + knot)
    full = apply_recessed_stitch_tunnel(full, cx=-14.0, cy=0.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.2, tunnel_h=1.35, pocket_len=1.9, axis="x")
    full = apply_recessed_stitch_tunnel(full, cx=14.0, cy=0.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.2, tunnel_h=1.35, pocket_len=1.9, axis="x")
    return _ground(full)


def c006_p03_shenzhou_tassel_bell() -> mf.Manifold:
    """Fluted lotus-dome Shenzhou tassel bell drop with carved waist bands & top jump-ring eyelet."""
    bell_pts = _ensure_ccw(np.array([
        [-5.2, 10.0], [5.2, 10.0], [9.8, 1.0], [11.2, -9.5], [7.5, -13.0], [-7.5, -13.0], [-11.2, -9.5], [-9.8, 1.0]
    ], dtype=np.float64))
    body = _beveled_poly(bell_pts, z_thick=6.4, bevel=1.6, bot_bevel=0.35, center_peak_add=1.2, name="fh_bell")
    band = _chamfered_box(22.4, 3.2, 7.2, bevel=0.7, cx=0.0, cy=-5.0, z0=0.0)
    clapper = make_domed_bead_mm(0.0, -13.2, 3.4, 3.4, z_base=0.0, z_foot=2.6, z_peak=5.6, n_ang=20, n_rad=7)
    eye = make_jump_ring_eyelet(0.0, 14.0, outer_r=4.8, hole_r=2.1, z_base=0.0, z_top=5.0, bevel=0.75, n_seg=32)
    return _ground(clip_flat_back_mm(body + band + clapper + eye))


def c006_h04_azure_phoenix_bracer_plaque() -> mf.Manifold:
    """Curved Shenzhou Azure Empyrea phoenix-wing forearm bracer plaque with domed jade cabochon."""
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-56.0, 8.0], [-36.0, 32.0], [0.0, 38.0], [36.0, 32.0], [56.0, 8.0],
        [46.0, -24.0], [18.0, -34.0], [-18.0, -34.0], [-46.0, -24.0],
    ], dtype=np.float64)), max_edge=3.6)
    shell = _beveled_poly(outer, z_thick=6.0, bevel=1.6, bot_bevel=0.4, center_peak_add=0.7)
    # Sculpted twin phoenix-wing scroll ridges sweeping across the bracer shell
    w_r = _centerline_ribbon([(12.0, -22.0), (26.0, -4.0), (42.0, 10.0), (24.0, 28.0), (10.0, 22.0)], [3.0, 3.8, 3.6, 3.2, 2.6], prof_concave_fluted_band(3.2, 8.4, 8.8, 6.2), n_s=56, n_u=20, z_base=0.0)
    plume_r = _faceted_petal_or_leaf(28.0, 11.5, z_foot=3.2, z_peak=8.2, sharpness=0.72, n_s=36, n_u=18).rotate([0.0, 0.0, -55.0]).translate([14.0, 6.0, 0.0])
    # Central Shenzhou oval azure jade cabochon in beaded bezel
    ring = _closed_oval_ribbon(0.0, 2.0, 10.0, 14.0, 15.0, 19.0, prof_baroque_keel(3.0, 8.6, sharpness=0.62), n_seg=48, n_u=20, z_base=0.0)
    cab = make_domed_bead_mm(0.0, 2.0, 9.6, 13.6, z_base=3.0, z_foot=6.2, z_peak=10.8, n_ang=32, n_rad=10)
    beads = mirror_x_union(union_all([make_domed_bead_mm(px, py, 2.4, 2.4, z_base=2.5, z_foot=5.8, z_peak=8.2, n_ang=18, n_rad=6) for (px, py) in [(32.0, 16.0), (34.0, -16.0)]]))
    flat = clip_flat_back_mm(shell + mirror_x_union(w_r + plume_r) + ring + cab + beads)
    return _curved_wrap_clean(flat, r_horiz=54.0, r_vert=None, bridge_specs=[(-34.0, 0.0, 14.0, 3.0, 10.0, "y"), (34.0, 0.0, 14.0, 3.0, 10.0, "y")], max_edge_mm=2.4)


def c006_p04_shenzhou_sash_cloud_buckle() -> mf.Manifold:
    """Carved Shenzhou auspicious-cloud martial sash buckle with dual 28mm sash slots & domed jade boss."""
    outer = _ensure_ccw(np.array([[-34.0, 0.0], [-25.0, 22.0], [25.0, 22.0], [34.0, 0.0], [25.0, -22.0], [-25.0, -22.0]], dtype=np.float64))
    body = _beveled_poly(outer, z_thick=7.4, bevel=1.4, bot_bevel=0.35)
    s1 = _beveled_slot_cutter(5.6, 28.5, 0.0, 7.4, flare=0.8, cx=-20.5, cy=0.0)
    s2 = _beveled_slot_cutter(5.6, 28.5, 0.0, 7.4, flare=0.8, cx=20.5, cy=0.0)
    ring = _closed_oval_ribbon(0.0, 0.0, 7.6, 9.6, 12.0, 14.0, prof_baroque_keel(3.4, 8.2, sharpness=0.60), n_seg=44, n_u=18, z_base=2.0)
    cab = make_domed_bead_mm(0.0, 0.0, 7.2, 9.2, z_base=3.0, z_foot=6.2, z_peak=9.6, n_ang=28, n_rad=9)
    return _ground(clip_flat_back_mm((body - (s1 + s2)) + ring + cab))


# ===========================================================================
# C007 — VITA (Lone Planetfarer)
# ===========================================================================
def c007_h01_peacock_shoulder_ring_crest() -> mf.Manifold:
    """Curved Lone Planetfarer peacock-feather geometric shoulder ring-crest with 5 feather plumes & eye ocellus."""
    parts: list[mf.Manifold] = []

    # 1. Interlocking double-beveled celestial orbital ring cradling the peacock fan
    parts.append(
        _closed_oval_ribbon(
            0.0, 4.0, 40.0, 34.0, 47.0, 41.0,
            prof_concave_fluted_band(1.8, 6.2, 6.6, 4.6), n_seg=72, n_u=22, name="vita_ring_out",
        )
    )
    parts.append(
        _closed_oval_ribbon(
            0.0, 4.0, 26.0, 22.0, 31.5, 27.5,
            prof_baroque_keel(1.8, 5.8, sharpness=0.65), n_seg=64, n_u=20, name="vita_ring_in",
        )
    )
    # Sweeping outer geometric wing-brackets flaring from left & right ring flanks
    br_r = _centerline_ribbon(
        [(43.0, 4.0), (62.0, 18.0), (76.0, 10.0), (66.0, -10.0), (42.0, -12.0)],
        [3.4, 4.4, 3.6, 3.2, 3.0], prof_acanthus_blade(1.8, 1.8, 6.8, 0.44), n_s=52, n_u=20, name="vita_wing",
    )
    parts.append(mirror_x_union(br_r))

    # 2. Five layered sculpted peacock-feather blades fanning upward & outward from solid core!
    plume_c = _faceted_petal_or_leaf(56.0, 21.0, z_foot=2.0, z_peak=7.8, sharpness=0.68, n_s=48, n_u=22).translate([0.0, -8.0, 0.0])
    plume_1 = _faceted_petal_or_leaf(50.0, 16.5, z_foot=1.8, z_peak=7.0, sway=3.0, sharpness=0.68, n_s=44, n_u=20).rotate([0.0, 0.0, -28.0]).translate([6.0, -8.0, 0.0])
    plume_2 = _faceted_petal_or_leaf(44.0, 14.0, z_foot=1.8, z_peak=6.4, sway=3.5, sharpness=0.68, n_s=40, n_u=18).rotate([0.0, 0.0, -56.0]).translate([12.0, -8.0, 0.0])
    # Solid lower fan hub anchor bridging all feather quills & rings cleanly
    hub = _beveled_poly(_reg_poly(8, 22.0, 18.0, phase_deg=22.5, cy=-4.0), z_thick=5.6, bevel=1.3, bot_bevel=0.35, name="vita_hub")
    parts.extend([hub, plume_c, mirror_x_union(plume_1 + plume_2)])

    # 3. Triple-ring concentric peacock-eye ocellus centerpiece with vertical slit diamond gem!
    parts.append(_closed_oval_ribbon(0.0, 14.0, 11.5, 16.0, 16.0, 20.5, prof_baroque_keel(2.2, 7.6, sharpness=0.62), n_seg=48, n_u=20, name="vita_eye_o"))
    parts.append(make_beveled_diamond_bezel_mm(0.0, 14.0, 9.5, 14.0, 6.6, 10.0, 3.6, 5.6, z_base=1.8, z_skirt=4.8, z_ridge=9.2, z_groove=6.0))
    parts.append(make_faceted_diamond_gem_mm(0.0, 14.0, 3.4, 5.4, z_base=3.8, z_girdle=7.2, z_apex=10.6))
    parts.append(mirror_x_union(make_domed_bead_mm(43.5, 4.0, 3.2, 3.2, z_base=1.0, z_foot=4.8, z_peak=7.6, n_ang=20, n_rad=8)))

    flat = clip_flat_back_mm(union_all(parts))
    bridges = [
        (0.0, -8.0, 14.0, 3.0, 10.0, "x"),
        (0.0, 30.0, 14.0, 3.0, 9.6, "x"),
    ]
    return _curved_wrap_clean(flat, r_horiz=90.0, r_vert=125.0, bridge_specs=bridges, max_edge_mm=2.5)


def c007_h02_peacock_eye_chest_brooch() -> mf.Manifold:
    """Faceted Lone Planetfarer peacock-eye chest filigree brooch with pointed mandorla plumes & slit pupil gem."""
    parts: list[mf.Manifold] = []

    # 1. Pointed mandorla / almond peacock-eye foundation shield (solid backing for rear brooch & magnets)
    mand = _subdivide_polygon(_ensure_ccw(np.array([
        [0.0, 48.0], [18.0, 28.0], [28.0, 0.0], [22.0, -28.0],
        [0.0, -48.0], [-22.0, -28.0], [-28.0, 0.0], [-18.0, 28.0],
    ], dtype=np.float64)), max_edge=3.2)
    parts.append(_beveled_poly(mand, z_thick=5.8, bevel=1.4, bot_bevel=0.35, name="vita_br_base"))

    # 2. Twin sweeping C^2 peacock plume ribbons embracing the mandorla + radiating barbule feathers
    plume_out = [(4.0, 46.0), (24.0, 30.0), (35.0, 2.0), (27.0, -28.0), (5.0, -44.0)]
    plume_r = _centerline_ribbon(
        plume_out, [2.8, 4.0, 4.4, 3.6, 2.4],
        prof_concave_fluted_band(1.8, 7.6, 8.2, 5.6), n_s=64, n_u=22, name="vita_mand_rim",
    )
    # 3 dramatic feather-barbule spikes flaring from each side + flanking celestial 4-pt stars!
    barbs_r = union_all([
        _faceted_petal_or_leaf(22.0, 8.2, z_foot=1.8, z_peak=6.8, sharpness=0.78, n_s=32, n_u=16).rotate([0.0, 0.0, -ang]).translate([x0, y0, 0.0])
        for (x0, y0, ang) in [(20.0, 20.0, 42.0), (26.0, 0.0, 74.0), (22.0, -18.0, 118.0)]
    ])
    star_r = make_orthogonal_4pt_star_mm(32.0, 12.0, 9.0, 12.0, 9.0, 3.0, 3.0, z_base=0.0, z_skirt=2.0, z_valley=4.8, z_apex=7.6)
    parts.append(mirror_x_union(plume_r + barbs_r + star_r))

    # 3. Concentric stepped teardrop peacock-eye iris bezels + tall vertical slit-pupil diamond gem!
    parts.append(_closed_oval_ribbon(0.0, 2.0, 14.0, 20.0, 19.5, 25.5, prof_baroque_keel(2.4, 8.4, sharpness=0.65), n_seg=56, n_u=20, name="vita_iris_ring"))
    parts.append(make_beveled_diamond_bezel_mm(0.0, 2.0, 11.5, 17.5, 8.0, 12.6, 4.2, 7.4, z_base=1.8, z_skirt=4.8, z_ridge=9.8, z_groove=6.2))
    parts.append(make_faceted_diamond_gem_mm(0.0, 2.0, 4.0, 7.2, z_base=3.8, z_girdle=7.8, z_apex=11.6))
    parts.append(make_jump_ring_eyelet(0.0, -51.0, outer_r=4.8, hole_r=2.1, z_base=0.0, z_top=4.8, bevel=0.75, n_seg=32))

    full = clip_flat_back_mm(union_all(parts))
    full = apply_brooch_pin_channel(full, cx=0.0, cy=0.0, length=32.0, width=5.6, depth=1.75)
    full = apply_magnet_pocket(full, cx=0.0, cy=18.0, dia=8.2, depth=2.0)
    full = apply_magnet_pocket(full, cx=0.0, cy=-18.0, dia=8.2, depth=2.0)
    return _ground(full)


def c007_h03_eye_of_abyss_waist_clasp() -> mf.Manifold:
    """Wide horizontal all-seeing Eye-of-Abyss waist belt clasp with spoked iris & dual 24mm strap slots."""
    parts: list[mf.Manifold] = []

    # 1. Wide almond eye carapace with integrated left/right strap-slot frames
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-58.0, 0.0], [-42.0, 18.0], [-18.0, 26.0], [0.0, 28.0],
        [18.0, 26.0], [42.0, 18.0], [58.0, 0.0], [42.0, -18.0],
        [18.0, -26.0], [0.0, -28.0], [-18.0, -26.0], [-42.0, -18.0],
    ], dtype=np.float64)), max_edge=3.5)
    body = _beveled_poly(outer, z_thick=6.8, bevel=1.6, bot_bevel=0.4, name="vita_eye_base")
    s1 = _beveled_slot_cutter(5.4, 24.5, 0.0, 6.8, flare=0.8, cx=-42.0, cy=0.0)
    s2 = _beveled_slot_cutter(5.4, 24.5, 0.0, 6.8, flare=0.8, cx=42.0, cy=0.0)
    parts.append(body - (s1 + s2))

    # 2. Sweeping upper & lower fluted eyelid baroque arches framing the circular iris!
    lid_u = [(-38.0, 4.0), (-20.0, 22.0), (0.0, 26.0), (20.0, 22.0), (38.0, 4.0)]
    lid_l = [(-38.0, -4.0), (-20.0, -22.0), (0.0, -26.0), (20.0, -22.0), (38.0, -4.0)]
    parts.append(_centerline_ribbon(lid_u, [3.0, 3.8, 4.2, 3.8, 3.0], prof_concave_fluted_band(2.8, 8.6, 9.0, 6.4), n_s=64, n_u=22, z_base=0.0))
    parts.append(_centerline_ribbon(lid_l, [3.0, 3.8, 4.2, 3.8, 3.0], prof_concave_fluted_band(2.8, 8.6, 9.0, 6.4), n_s=64, n_u=22, z_base=0.0))

    # 3. Circular beveled abyssal iris ring + 8 radial spokes + vertical faceted diamond pupil!
    parts.append(_closed_oval_ribbon(0.0, 0.0, 14.5, 14.5, 20.5, 20.5, prof_baroque_keel(2.6, 8.8, sharpness=0.65), n_seg=56, n_u=20, z_base=0.0))
    for k in range(8):
        a = math.radians(k * 45.0)
        parts.append(_beveled_bar_2d((6.5 * math.cos(a), 6.5 * math.sin(a)), (17.5 * math.cos(a), 17.5 * math.sin(a)), width=2.8, z_thick=7.8, bevel=0.55))
    parts.append(make_beveled_diamond_bezel_mm(0.0, 0.0, 8.6, 15.5, 6.0, 11.2, 3.4, 6.6, z_base=2.0, z_skirt=5.4, z_ridge=9.8, z_groove=6.6))
    parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 3.3, 6.4, z_base=4.2, z_girdle=8.0, z_apex=11.4))

    # Spiked outer lash rays at ±58mm + corner pearls
    lash_r = _faceted_petal_or_leaf(16.0, 7.6, z_foot=1.8, z_peak=6.8, sharpness=0.78, n_s=28, n_u=16).rotate([0.0, 0.0, -90.0]).translate([52.0, 0.0, 0.0])
    parts.append(mirror_x_union(lash_r))

    full = clip_flat_back_mm(union_all(parts))
    full = apply_magnet_pocket(full, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground(full)


def c007_p01_peacock_feather_earring() -> mf.Manifold:
    """Elongated sculpted peacock-eye feather drop earring with pierced lower window & top jump ring."""
    plume = _faceted_petal_or_leaf(46.0, 22.0, z_foot=1.6, z_peak=5.6, sharpness=0.70, n_s=44, n_u=20).rotate([0.0, 0.0, 180.0]).translate([0.0, 20.0, 0.0])
    ring = _closed_oval_ribbon(0.0, -4.0, 4.2, 6.6, 7.4, 10.2, prof_baroque_keel(1.8, 6.2, sharpness=0.62), n_seg=40, n_u=16)
    gem = make_faceted_diamond_gem_mm(0.0, -4.0, 3.2, 5.2, z_base=1.8, z_girdle=5.2, z_apex=7.4)
    eye = make_jump_ring_eyelet(0.0, 23.5, outer_r=4.2, hole_r=2.0, z_base=0.0, z_top=4.2, bevel=0.65, n_seg=32)
    return _ground(clip_flat_back_mm(plume + ring + gem + eye))


def c007_p02_celestial_belt_stud() -> mf.Manifold:
    """Octagonal Vita celestial belt stud with raised 4-point star & flush Z=0 stitch tunnel."""
    base = _beveled_poly(_reg_poly(8, 12.5, 12.5, phase_deg=22.5), z_thick=5.4, bevel=1.2, bot_bevel=0.3, name="vita_stud")
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 9.5, 9.5, 9.5, 3.2, 3.2, z_base=2.5, z_skirt=4.8, z_valley=5.8, z_apex=7.6)
    boss = make_domed_bead_mm(0.0, 0.0, 3.0, 3.0, z_base=3.0, z_foot=5.8, z_peak=7.8, n_ang=20, n_rad=7)
    full = clip_flat_back_mm(base + star + boss)
    full = apply_recessed_stitch_tunnel(full, cx=0.0, cy=0.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.2, tunnel_h=1.4, pocket_len=1.9, axis="x")
    return _ground(full)


def c007_p03_planetfarer_hairpin() -> mf.Manifold:
    """Sleek crescent-and-feather Lone Planetfarer celestial hairpin with flush rear hair-clip tunnel."""
    bar = _centerline_ribbon([(-26.0, -2.0), (0.0, 3.5), (26.0, -2.0)], [3.0, 5.4, 3.0], prof_concave_fluted_band(1.8, 5.6, 5.8, 4.2), n_s=44, n_u=18)
    bez = make_beveled_diamond_bezel_mm(0.0, 2.0, 9.5, 11.5, 6.6, 8.2, 3.6, 4.6, z_base=0.0, z_skirt=2.4, z_ridge=6.8, z_groove=4.2)
    gem = make_faceted_diamond_gem_mm(0.0, 2.0, 3.5, 4.5, z_base=2.4, z_girdle=5.6, z_apex=8.2)
    beads = mirror_x_union(make_domed_bead_mm(15.0, 1.0, 2.3, 2.3, z_base=0.0, z_foot=2.6, z_peak=6.2, n_ang=18, n_rad=6))
    full = clip_flat_back_mm(bar + bez + gem + beads)
    full = _hair_clip_rear_tunnel(full, cx=0.0, cy=1.5, wide=True)
    return _ground(full)


def c007_h04_curved_peacock_armlet_crest() -> mf.Manifold:
    """Curved Lone Planetfarer upper-arm peacock-feather armlet arch with layered plumes & ocellus bezel."""
    half_w = 58.0
    xs = np.linspace(-half_w, half_w, 15)
    ys = 8.0 * np.cos(0.5 * math.pi * xs / half_w)
    hw = 5.4 - 1.2 * np.abs(xs / half_w)
    band = _ribbon(np.column_stack([xs, ys - hw]), np.column_stack([xs, ys + hw]), prof_concave_fluted_band(1.8, 5.8, 6.2, 4.2), n_s=68, n_u=22)
    # Twin layered sweeping peacock-feather plumes fanning symmetrically from center medallion!
    p1_r = _faceted_petal_or_leaf(34.0, 12.5, z_foot=1.8, z_peak=7.2, sway=2.8, sharpness=0.70, n_s=40, n_u=20).rotate([0.0, 0.0, -54.0]).translate([10.0, 8.0, 0.0])
    p2_r = _faceted_petal_or_leaf(28.0, 10.5, z_foot=1.8, z_peak=6.6, sway=-2.4, sharpness=0.70, n_s=36, n_u=18).rotate([0.0, 0.0, -124.0]).translate([10.0, 4.0, 0.0])
    pad_r = _chamfered_box(15.0, 14.0, 4.8, bevel=0.7, cx=38.0, cy=4.0, z0=0.0)
    # Central faceted peacock-eye ocellus centerpiece
    core = _beveled_poly(_reg_poly(8, 17.5, 22.0, phase_deg=22.5, cy=6.0), z_thick=5.6, bevel=1.3, bot_bevel=0.35)
    ring = _closed_oval_ribbon(0.0, 6.0, 9.5, 13.5, 14.2, 18.2, prof_baroque_keel(2.4, 8.2, sharpness=0.64), n_seg=48, n_u=20, z_base=0.0)
    gem = make_faceted_diamond_gem_mm(0.0, 6.0, 5.0, 8.2, z_base=3.2, z_girdle=7.0, z_apex=10.4)
    flat = clip_flat_back_mm(band + mirror_x_union(p1_r + p2_r + pad_r) + core + ring + gem)
    return _curved_wrap_clean(flat, r_horiz=48.0, r_vert=None, bridge_specs=[(-38.0, 4.0, 12.0, 2.8, 9.0, "y"), (38.0, 4.0, 12.0, 2.8, 9.0, "y")], max_edge_mm=2.2)


def c007_p04_abyssal_collar_clasp() -> mf.Manifold:
    """Horizontal Lone Planetfarer eye-and-feather neckline clasp with flush brooch bay & magnet pocket."""
    w_r = _faceted_petal_or_leaf(28.0, 12.5, z_foot=1.8, z_peak=6.4, sharpness=0.74, n_s=36, n_u=18).rotate([0.0, 0.0, -90.0]).translate([6.0, 0.0, 0.0])
    core = _beveled_poly(_reg_poly(8, 16.0, 15.0, phase_deg=22.5), z_thick=5.8, bevel=1.2, bot_bevel=0.3)
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 11.0, 14.5, 7.6, 10.2, 4.0, 5.8, z_base=1.8, z_skirt=4.8, z_ridge=8.4, z_groove=5.4)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 3.8, 5.6, z_base=3.2, z_girdle=6.6, z_apex=9.4)
    full = clip_flat_back_mm(mirror_x_union(w_r) + core + bez + gem)
    full = apply_brooch_pin_channel(full, cx=0.0, cy=0.0, length=28.0, width=5.4, depth=1.75)
    full = apply_magnet_pocket(full, cx=0.0, cy=0.0, dia=6.2, depth=2.0)
    return _ground(full)


# ===========================================================================
# C008 — SONGQUE (Jovial Deception: Shadowdimmer)
# ===========================================================================
def c008_h01_fortune_coin_bell_hair_ornament() -> mf.Manifold:
    """Ornate Songque fortune-coin & golden bell filigree hair ornament with ruyi cloud scrolls."""
    parts: list[mf.Manifold] = []

    # 1. Bold beveled round ancient Chinese fortune coin with raised-border square hole!
    parts.append(
        _closed_oval_ribbon(
            0.0, 8.0, 15.0, 15.0, 25.5, 25.5,
            prof_concave_fluted_band(1.8, 7.6, 8.2, 5.6), n_seg=64, n_u=22, name="sq_coin_rim",
        )
    )
    # Recessed square center hole frame + solid backplate behind square frame for clean rear mount!
    sq_o = np.array([[-11.5, -3.5], [11.5, -3.5], [11.5, 19.5], [-11.5, 19.5]], dtype=np.float64)
    parts.append(_beveled_frame_from_poly(sq_o, ring_w=4.4, z_thick=7.6, bevel=0.95, name="sq_coin_sq"))
    # Radial coin spokes linking inner square frame solidly to circular rim + 4 cardinal coin relief pips
    for deg in (0.0, 90.0, 180.0, 270.0):
        a = math.radians(deg)
        ca, sa = math.cos(a), math.sin(a)
        parts.append(_beveled_bar_2d((9.5 * ca, 8.0 + 9.5 * sa), (21.5 * ca, 8.0 + 21.5 * sa), width=5.4, z_thick=5.6, bevel=0.75))
        parts.append(make_domed_bead_mm(20.2 * ca, 8.0 + 20.2 * sa, 2.8, 2.8, z_base=2.0, z_foot=5.8, z_peak=8.4, n_ang=20, n_rad=8))
    # Solid central rear mounting boss bridging inside coin lower half cleanly (zero floating islands!)
    parts.append(_beveled_poly(_reg_poly(8, 17.5, 17.5, phase_deg=22.5, cy=8.0), z_thick=4.6, bevel=0.8, bot_bevel=0.25, name="sq_coin_back"))

    # 2. Twin sweeping C^2 Taoist auspicious-cloud ruyi scrolls flanking the fortune coin!
    cl_c = [(20.0, 20.0), (34.0, 24.0), (38.0, 10.0), (32.0, -6.0), (19.0, -10.0)]
    cloud_r = _centerline_ribbon(cl_c, [3.0, 3.6, 3.4, 3.0, 2.4], prof_baroque_keel(1.8, 7.2, sharpness=0.60), n_s=52, n_u=20, name="sq_cl_r")
    eye_stem_r = _beveled_bar_2d((26.5, -7.5), (26.5, -15.5), width=4.4, z_thick=4.8, bevel=0.7)
    eye_r = make_jump_ring_eyelet(26.5, -16.5, outer_r=4.6, hole_r=2.0, z_base=0.0, z_top=4.8, bevel=0.7, n_seg=32)
    parts.append(mirror_x_union(cloud_r + eye_stem_r + eye_r))

    # 3. Top 3-petal lotus-flame finial crown + suspended lower ceremonial Oxia golden bell!
    crown_c = _faceted_petal_or_leaf(19.0, 11.5, z_foot=1.8, z_peak=7.6, sharpness=0.72, n_s=34, n_u=18).translate([0.0, 28.0, 0.0])
    crown_s = _faceted_petal_or_leaf(14.0, 8.2, z_foot=1.8, z_peak=6.6, sharpness=0.70, n_s=28, n_u=16).rotate([0.0, 0.0, -34.0]).translate([6.0, 27.0, 0.0])
    bell_neck = _beveled_bar_2d((0.0, -13.0), (0.0, -24.0), width=6.4, z_thick=5.8, bevel=0.8)
    bell_dome = make_domed_bead_mm(0.0, -28.0, 11.5, 11.5, z_base=0.0, z_foot=4.2, z_peak=10.0, n_ang=32, n_rad=10)
    bell_band = _chamfered_box(24.2, 3.4, 7.4, bevel=0.75, cx=0.0, cy=-28.5, z0=0.0)
    bell_slit = mf.Manifold.cube([11.0, 2.2, 3.4], center=True).translate([0.0, -34.0, 7.8])
    bot_eye = make_jump_ring_eyelet(0.0, -42.0, outer_r=4.6, hole_r=2.0, z_base=0.0, z_top=4.8, bevel=0.7, n_seg=32)
    parts.extend([crown_c, mirror_x_union(crown_s), bell_neck, (bell_dome + bell_band) - bell_slit, bot_eye])

    full = clip_flat_back_mm(union_all(parts))
    full = _hair_clip_rear_tunnel(full, cx=0.0, cy=8.0, wide=True)
    full = apply_magnet_pocket(full, cx=0.0, cy=-27.0, dia=8.2, depth=2.0)
    return _ground(full)


def c008_h02_auspicious_cloud_jade_collar_clasp() -> mf.Manifold:
    """Sweeping horizontal Songque ruyi auspicious-cloud jade collar torque clasp."""
    parts: list[mf.Manifold] = []

    # 1. Central scalloped ruyi-head jade centerpiece plaque
    ruyi_poly = _subdivide_polygon(_ensure_ccw(np.array([
        [0.0, 24.0], [16.0, 22.0], [26.0, 10.0], [22.0, -10.0],
        [10.0, -22.0], [0.0, -26.0], [-10.0, -22.0], [-22.0, -10.0],
        [-26.0, 10.0], [-16.0, 22.0],
    ], dtype=np.float64)), max_edge=3.0)
    parts.append(_beveled_poly(ruyi_poly, z_thick=6.2, bevel=1.5, bot_bevel=0.35, name="sq_ruyi_base"))

    # 2. Mirrored sweeping C^2 Taoist auspicious-cloud volute wings extending ±56mm!
    w_main = [(18.0, 8.0), (34.0, 18.0), (50.0, 12.0), (56.0, -2.0), (46.0, -14.0), (32.0, -10.0), (20.0, -4.0)]
    w_sub = [(20.0, -6.0), (36.0, -18.0), (50.0, -14.0)]
    wing_r = union_all([
        _centerline_ribbon(w_main, [3.6, 4.4, 4.0, 3.4, 3.2, 2.8, 2.4], prof_concave_fluted_band(1.8, 7.6, 8.0, 5.6), n_s=64, n_u=22, name="sq_w_main"),
        _centerline_ribbon(w_sub, [3.0, 3.4, 2.6], prof_baroque_keel(1.8, 6.6, sharpness=0.62), n_s=36, n_u=18, name="sq_w_sub"),
        _centerline_ribbon([(21.0, 3.0), (37.0, 3.0), (53.0, 1.0)], [2.8, 3.0, 2.6], prof_baroque_keel(1.8, 6.4, sharpness=0.60), n_s=32, n_u=16, name="sq_w_bar"),
        make_domed_bead_mm(37.0, 3.0, 4.4, 4.4, z_base=0.0, z_foot=3.6, z_peak=8.2, n_ang=22, n_rad=8),
        make_domed_bead_mm(49.0, 10.0, 2.6, 2.6, z_base=0.0, z_foot=3.2, z_peak=7.2, n_ang=18, n_rad=6),
        _beveled_bar_2d((39.0, -14.0), (39.0, -21.5), width=4.4, z_thick=4.8, bevel=0.7),
        make_jump_ring_eyelet(39.0, -22.5, outer_r=4.6, hole_r=2.0, z_base=0.0, z_top=4.8, bevel=0.7, n_seg=32),
    ])
    parts.append(mirror_x_union(wing_r))

    # 3. Deep V-groove bezel + faceted teardrop Spiritual Verdure jade gem + 4 gold pearls + lower chain eyelet
    parts.append(make_beveled_diamond_bezel_mm(0.0, 0.0, 14.5, 17.0, 10.4, 12.2, 5.8, 7.0, z_base=1.8, z_skirt=4.8, z_ridge=9.4, z_groove=6.0))
    parts.append(_faceted_teardrop_gem(0.0, 0.0, 5.6, 7.4, 6.0, z_base=3.8, z_girdle=7.4, z_apex=10.8))
    parts.append(make_jump_ring_eyelet(0.0, -29.0, outer_r=4.6, hole_r=2.0, z_base=0.0, z_top=4.8, bevel=0.7, n_seg=32))

    full = clip_flat_back_mm(union_all(parts))
    full = apply_brooch_pin_channel(full, cx=0.0, cy=2.0, length=32.0, width=5.6, depth=1.75)
    full = apply_magnet_pocket(full, cx=-14.0, cy=0.0, dia=8.2, depth=2.0)
    full = apply_magnet_pocket(full, cx=14.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground(full)


def c008_h03_octagonal_oxia_bagua_medallion() -> mf.Manifold:
    """Octagonal Oxia Taoist Bagua waist medallion with 8 sculpted yin/yang trigram reliefs & star-mirror boss."""
    parts: list[mf.Manifold] = []

    # 1. Heavy chamfered octagonal Bagua body + recessed trigram ring channel
    oct_o = _reg_poly(8, 41.0, 41.0, phase_deg=22.5)
    oct_i = _reg_poly(8, 34.5, 34.5, phase_deg=22.5)
    base = _beveled_poly(oct_o, z_thick=7.8, bevel=1.8, bot_bevel=0.4, name="sq_bagua_base")
    bay = _beveled_poly(oct_i, z_thick=2.8, bevel=0.6, z_base=5.6, bot_bevel=0.0)
    parts.append(base - bay)

    # 2. All 8 canonical Bagua trigrams (3-bar solid/broken patterns!) sculpted cleanly on the 8 octants!
    trigram_bits = [
        (1, 1, 1), (0, 1, 1), (1, 0, 1), (0, 0, 1),
        (1, 1, 0), (0, 1, 0), (1, 0, 0), (0, 0, 0),
    ]
    for k, bits in enumerate(trigram_bits):
        deg = k * 45.0
        for row_idx, is_solid in enumerate(bits):
            r_bar = 21.5 + row_idx * 4.0
            if is_solid:
                bar = _chamfered_box(2.2, 13.0, 2.4, bevel=0.35, cx=r_bar, cy=0.0, z0=5.2).rotate([0.0, 0.0, deg])
                parts.append(bar)
            else:
                b1 = _chamfered_box(2.2, 5.2, 2.4, bevel=0.35, cx=r_bar, cy=3.9, z0=5.2).rotate([0.0, 0.0, deg])
                b2 = _chamfered_box(2.2, 5.2, 2.4, bevel=0.35, cx=r_bar, cy=-3.9, z0=5.2).rotate([0.0, 0.0, deg])
                parts.extend([b1, b2])

    # 3. Concentric beaded Oxia mirror ring + 8-point celestial star-mirror boss & diamond core!
    parts.append(_closed_oval_ribbon(0.0, 0.0, 14.0, 14.0, 18.2, 18.2, prof_baroque_keel(3.6, 8.8, sharpness=0.65), n_seg=56, n_u=20, z_base=2.0))
    for k in range(8):
        a = math.radians(k * 45.0 + 22.5)
        parts.append(make_domed_bead_mm(36.8 * math.cos(a), 36.8 * math.sin(a), 2.4, 2.4, z_base=3.0, z_foot=7.2, z_peak=9.2, n_ang=18, n_rad=6))
    parts.append(make_radial_star_mm(0.0, 0.0, n_points=8, r_outer_even=14.5, r_outer_odd=10.5, r_valley=6.4, z_base=3.0, z_skirt=5.6, z_valley=7.6, z_apex=10.4))
    parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 4.6, 4.6, z_base=5.0, z_girdle=8.4, z_apex=11.4))

    # Top & bottom reinforced Oxia suspension bails
    parts.append(make_jump_ring_eyelet(0.0, 42.5, outer_r=6.8, hole_r=3.2, z_base=0.0, z_top=6.2, bevel=0.9, n_seg=36))
    parts.append(make_jump_ring_eyelet(0.0, -42.5, outer_r=6.0, hole_r=2.8, z_base=0.0, z_top=5.8, bevel=0.85, n_seg=36))

    full = clip_flat_back_mm(union_all(parts))
    full = apply_brooch_pin_channel(full, cx=0.0, cy=0.0, length=28.0, width=5.4, depth=1.75)
    full = apply_magnet_pocket(full, cx=-15.0, cy=0.0, dia=8.2, depth=2.0)
    full = apply_magnet_pocket(full, cx=15.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground(full)


def c008_p01_hollow_bell_tassel_drop() -> mf.Manifold:
    """Ceremonial Oxia golden fortune bell drop with equatorial torus collar & sound-slot relief."""
    dome = make_domed_bead_mm(0.0, -2.0, 11.8, 12.2, z_base=0.0, z_foot=3.2, z_peak=8.8, n_ang=32, n_rad=10)
    collar = _chamfered_box(24.8, 3.6, 6.2, bevel=0.75, cx=0.0, cy=-2.0, z0=0.0)
    slit = mf.Manifold.cube([12.0, 2.2, 3.0], center=True).translate([0.0, -8.5, 6.6])
    slit_v = mf.Manifold.cube([2.2, 8.0, 3.0], center=True).translate([0.0, -8.5, 6.6])
    eye = make_jump_ring_eyelet(0.0, 13.0, outer_r=4.8, hole_r=2.1, z_base=0.0, z_top=5.0, bevel=0.75, n_seg=32)
    return _ground(clip_flat_back_mm((dome + collar + eye) - (slit + slit_v)))


def c008_p02_fortune_coin_belt_charm() -> mf.Manifold:
    """Ancient Chinese square-hole fortune coin belt charm with beveled double rim & top jump-ring eyelet."""
    rim = _closed_oval_ribbon(0.0, 0.0, 10.2, 10.2, 16.0, 16.0, prof_concave_fluted_band(1.6, 5.4, 5.8, 4.0), n_seg=48, n_u=18)
    sq_o = np.array([[-7.2, -7.2], [7.2, -7.2], [7.2, 7.2], [-7.2, 7.2]], dtype=np.float64)
    sq = _beveled_frame_from_poly(sq_o, ring_w=3.2, z_thick=5.6, bevel=0.75)
    spokes = union_all([
        _beveled_bar_2d((5.5 * math.cos(math.radians(d)), 5.5 * math.sin(math.radians(d))),
                        (13.0 * math.cos(math.radians(d)), 13.0 * math.sin(math.radians(d))),
                        width=4.0, z_thick=4.4, bevel=0.6)
        for d in (0.0, 90.0, 180.0, 270.0)
    ])
    pips = union_all([
        make_domed_bead_mm(13.0 * math.cos(math.radians(d)), 13.0 * math.sin(math.radians(d)), 1.9, 1.9, z_base=1.5, z_foot=4.4, z_peak=6.2, n_ang=16, n_rad=6)
        for d in (0.0, 90.0, 180.0, 270.0)
    ])
    eye = make_jump_ring_eyelet(0.0, 18.5, outer_r=4.4, hole_r=2.0, z_base=0.0, z_top=4.8, bevel=0.7, n_seg=32)
    return _ground(clip_flat_back_mm(rim + sq + spokes + pips + eye))


def c008_p03_verdure_cloud_sleeve_clip() -> mf.Manifold:
    """Auspicious-cloud Verdure sleeve brooch/clip with faceted jade center gem & flush rear clip tunnel."""
    c_r = [(4.0, 2.0), (14.0, 11.0), (22.0, 4.0), (18.0, -7.0), (8.0, -5.0)]
    cl = mirror_x_union(_centerline_ribbon(c_r, [3.0, 3.6, 3.0, 2.6, 2.2], prof_baroque_keel(1.8, 6.2, sharpness=0.6), n_s=40, n_u=18))
    core = _beveled_poly(_reg_poly(8, 11.5, 11.5, phase_deg=22.5), z_thick=5.4, bevel=1.1, bot_bevel=0.3)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.2, 6.4, z_base=2.2, z_girdle=5.6, z_apex=8.4)
    full = clip_flat_back_mm(cl + core + gem)
    full = _hair_clip_rear_tunnel(full, cx=0.0, cy=0.0, wide=False)
    return _ground(full)


def c008_h04_curved_oxia_fortune_cuff() -> mf.Manifold:
    """Flared Octagonal Oxia Coin-and-Bell Oriental Wrist Bangle (deep pagoda flare, twin fortune coins & bells)."""
    half_w = 72.0
    parts: list[mf.Manifold] = []

    # 1. Sweeping S-wave oriental flared pagoda-arch bangle contours (flared dramatically to Y=±46mm at center, tapering to Y=±12mm at ends!)
    xs = np.linspace(-half_w, half_w, 17)
    flare = np.power(np.cos(0.5 * math.pi * xs / half_w), 1.45)
    ys_top = 12.0 + 32.0 * flare
    ys_bot = -12.0 - 32.0 * flare
    hw_rail = 3.8 + 1.4 * flare
    r_top = _ribbon(np.column_stack([xs, ys_top - hw_rail]), np.column_stack([xs, ys_top + hw_rail]), prof_concave_fluted_band(1.8, 6.6, 7.0, 4.8), n_s=76, n_u=22, name="sq_bang_top")
    r_bot = _ribbon(np.column_stack([xs, ys_bot - hw_rail]), np.column_stack([xs, ys_bot + hw_rail]), prof_concave_fluted_band(1.8, 6.6, 7.0, 4.8), n_s=76, n_u=22, name="sq_bang_bot")
    parts.extend([r_top, r_bot])

    # 2. Twin flanking pierced Oxia ancient fortune coins (square-hole!) + sweeping Taoist cloud waves + tapered bangle caps!
    coin_ring_r = _closed_oval_ribbon(44.0, 0.0, 7.6, 7.6, 13.8, 13.8, prof_concave_fluted_band(1.8, 6.6, 7.0, 4.8), n_seg=48, n_u=18, name="sq_bang_coin")
    sq_r = _beveled_frame_from_poly(np.array([[38.6, -5.4], [49.4, -5.4], [49.4, 5.4], [38.6, 5.4]], dtype=np.float64), ring_w=2.6, z_thick=6.6, bevel=0.65)
    spokes_r = union_all([
        _beveled_bar_2d((44.0, -23.0), (44.0, 23.0), width=4.6, z_thick=5.4, bevel=0.75),
        _beveled_bar_2d((22.0, 0.0), (69.0, 0.0), width=4.8, z_thick=5.4, bevel=0.75),
        _beveled_bar_2d((half_w - 3.5, -12.5), (half_w - 3.5, 12.5), width=6.8, z_thick=5.8, bevel=0.9),
        mf.Manifold.cylinder(4.2, 11.2, 11.2, circular_segments=32).translate([44.0, 0.0, 0.0]),
        make_domed_bead_mm(61.0, 0.0, 3.0, 3.0, z_base=1.5, z_foot=4.8, z_peak=7.6, n_ang=20, n_rad=7),
        make_domed_bead_mm(22.0, 22.0, 3.0, 3.0, z_base=1.5, z_foot=5.4, z_peak=8.4, n_ang=18, n_rad=6),
        make_domed_bead_mm(22.0, -22.0, 3.0, 3.0, z_base=1.5, z_foot=5.4, z_peak=8.4, n_ang=18, n_rad=6),
    ])
    parts.append(mirror_x_union(coin_ring_r + sq_r + spokes_r))

    # 3. Bold central flared Octagonal Oxia Pagoda Crest with tall upper lotus-spire & lower ceremonial golden bell!
    oct_c = _reg_poly(8, 28.0, 40.0, phase_deg=22.5)
    core = _beveled_poly(oct_c, z_thick=6.8, bevel=1.6, bot_bevel=0.35, name="sq_bang_oct")
    peak_c = _faceted_petal_or_leaf(22.0, 12.5, z_foot=2.0, z_peak=8.0, sharpness=0.74, n_s=32, n_u=18).translate([0.0, 36.0, 0.0])
    peak_s = _faceted_petal_or_leaf(16.0, 9.0, z_foot=2.0, z_peak=7.2, sharpness=0.72, n_s=28, n_u=16).rotate([0.0, 0.0, -32.0]).translate([9.0, 32.0, 0.0])
    # Lower sculpted ceremonial Oxia fortune bell dome hanging at Y=-36mm + bottom finial bead!
    bell_c = make_domed_bead_mm(0.0, -35.0, 10.5, 11.0, z_base=1.5, z_foot=5.4, z_peak=10.6, n_ang=28, n_rad=9)
    bell_bar = _chamfered_box(22.4, 3.0, 7.8, bevel=0.65, cx=0.0, cy=-35.0, z0=1.5)
    bell_tip = make_domed_bead_mm(0.0, -47.0, 4.2, 4.6, z_base=1.0, z_foot=4.2, z_peak=8.2, n_ang=20, n_rad=7)
    # Central faceted Verdure jade core inside octagonal bezel!
    bez = make_beveled_diamond_bezel_mm(0.0, 6.0, 15.0, 19.0, 10.6, 13.6, 5.8, 7.6, z_base=2.2, z_skirt=5.8, z_ridge=10.0, z_groove=6.8)
    gem = make_faceted_diamond_gem_mm(0.0, 6.0, 5.6, 7.4, z_base=4.2, z_girdle=8.2, z_apex=11.6)
    parts.extend([core, peak_c, mirror_x_union(peak_s), bell_c, bell_bar, bell_tip, bez, gem])

    flat = clip_flat_back_mm(union_all(parts))
    return _curved_wrap_clean(
        flat, r_horiz=39.0, r_vert=155.0,
        bridge_specs=[(-44.0, 0.0, 12.0, 2.8, 9.6, "y"), (44.0, 0.0, 12.0, 2.8, 9.6, "y")],
        max_edge_mm=2.2,
    )


def c008_p04_taoist_ruyi_sash_buckle() -> mf.Manifold:
    """Sculpted Taoist auspicious-cloud sash buckle with dual 26mm slots & fortune-coin centerpiece."""
    outer = _ensure_ccw(np.array([[-33.0, 0.0], [-24.0, 21.0], [24.0, 21.0], [33.0, 0.0], [24.0, -21.0], [-24.0, -21.0]], dtype=np.float64))
    body = _beveled_poly(outer, z_thick=7.4, bevel=1.4, bot_bevel=0.35)
    s1 = _beveled_slot_cutter(5.4, 26.5, 0.0, 7.4, flare=0.8, cx=-20.0, cy=0.0)
    s2 = _beveled_slot_cutter(5.4, 26.5, 0.0, 7.4, flare=0.8, cx=20.0, cy=0.0)
    coin = _closed_oval_ribbon(0.0, 0.0, 6.2, 6.2, 12.0, 12.0, prof_concave_fluted_band(3.6, 8.6, 8.8, 6.8), n_seg=44, n_u=18, z_base=2.0)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.2, 4.2, z_base=4.0, z_girdle=7.8, z_apex=10.2)
    return _ground(clip_flat_back_mm((body - (s1 + s2)) + coin + gem))


# ===========================================================================
# C009 — OTTO APOCALYPSE (Schicksal Overseer)
# ===========================================================================
def c009_h01_schicksal_baroque_cross_medallion() -> mf.Manifold:
    """Grand Schicksal Overseer baroque cathedral cross chest medallion with acanthus quadrants & crown finial."""
    parts: list[mf.Manifold] = []

    # 1. Bold flared Maltese / Baroque Schicksal cross foundation with raised central spine keels
    cross_pts = _ensure_ccw(np.array([
        [-11.0, 46.0], [0.0, 52.0], [11.0, 46.0], [6.5, 12.0],
        [36.0, 14.0], [42.0, 0.0], [36.0, -14.0], [6.5, -12.0],
        [12.0, -46.0], [0.0, -54.0], [-12.0, -46.0], [-6.5, -12.0],
        [-36.0, -14.0], [-42.0, 0.0], [-36.0, 14.0], [-6.5, 12.0],
    ], dtype=np.float64))
    parts.append(_beveled_poly(cross_pts, z_thick=7.6, bevel=1.6, bot_bevel=0.4, name="otto_cross"))

    # Sculpted cathedral keel spines along vertical & horizontal cross arms
    parts.append(_centerline_ribbon([(0.0, 48.0), (0.0, -50.0)], [5.8, 5.8], prof_baroque_keel(4.2, 9.8, sharpness=0.72), n_s=52, n_u=22, z_base=0.0))
    parts.append(_centerline_ribbon([(-39.0, 0.0), (39.0, 0.0)], [5.6, 5.6], prof_baroque_keel(4.2, 9.6, sharpness=0.72), n_s=48, n_u=22, z_base=0.0))

    # 2. Pierced baroque cathedral halo ring + 4 sweeping C^2 acanthus quadrant scrolls!
    parts.append(
        _closed_oval_ribbon(
            0.0, 0.0, 23.0, 25.0, 29.5, 31.5,
            prof_concave_fluted_band(1.8, 6.8, 7.2, 5.0), n_seg=64, n_u=22, name="otto_ring",
        )
    )
    q_u = [(9.0, 32.0), (22.0, 34.0), (31.0, 22.0), (30.0, 11.0)]
    q_l = [(9.0, -32.0), (22.0, -34.0), (31.0, -22.0), (30.0, -11.0)]
    quad_r = union_all([
        _centerline_ribbon(q_u, [2.6, 3.4, 3.2, 2.4], prof_acanthus_blade(1.8, 1.8, 7.4, 0.44), n_s=44, n_u=18),
        _centerline_ribbon(q_l, [2.6, 3.4, 3.2, 2.4], prof_acanthus_blade(1.8, 1.8, 7.4, 0.44), n_s=44, n_u=18),
        make_domed_bead_mm(25.0, 26.0, 3.0, 3.0, z_base=1.0, z_foot=4.6, z_peak=8.4, n_ang=20, n_rad=8),
        make_domed_bead_mm(25.0, -26.0, 3.0, 3.0, z_base=1.0, z_foot=4.6, z_peak=8.4, n_ang=20, n_rad=8),
    ])
    parts.append(mirror_x_union(quad_r))

    # 3. Deep V-groove central Schicksal bezel + tall faceted royal crimson gem + 4 arm-tip finials
    parts.append(make_beveled_diamond_bezel_mm(0.0, 0.0, 14.0, 16.5, 10.0, 11.8, 5.6, 6.8, z_base=2.0, z_skirt=5.6, z_ridge=10.6, z_groove=6.8))
    parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 5.4, 6.6, z_base=4.0, z_girdle=8.4, z_apex=12.4))
    for (bx, by) in [(0.0, 44.0), (0.0, -46.0), (35.0, 0.0), (-35.0, 0.0)]:
        parts.append(make_domed_bead_mm(bx, by, 3.4, 3.4, z_base=2.0, z_foot=6.8, z_peak=9.8, n_ang=22, n_rad=8))

    full = clip_flat_back_mm(union_all(parts))
    full = apply_brooch_pin_channel(full, cx=0.0, cy=0.0, length=32.0, width=5.6, depth=1.75)
    full = apply_magnet_pocket(full, cx=0.0, cy=18.0, dia=8.2, depth=2.0)
    full = apply_magnet_pocket(full, cx=0.0, cy=-18.0, dia=8.2, depth=2.0)
    return _ground(full)


def c009_h02_overseer_cloak_clasp() -> mf.Manifold:
    """Gilded Schicksal Overseer cloak clasp pair: heraldic shield cartouche, acanthus wings & cape chain bail."""
    parts: list[mf.Manifold] = []

    # 1. Beveled aristocratic heraldic shield cartouche
    shield = _subdivide_polygon(_ensure_ccw(np.array([
        [-22.0, 26.0], [0.0, 31.0], [22.0, 26.0], [26.0, 4.0],
        [18.0, -20.0], [0.0, -30.0], [-18.0, -20.0], [-26.0, 4.0],
    ], dtype=np.float64)), max_edge=3.2)
    base = _beveled_poly(shield, z_thick=6.8, bevel=1.5, bot_bevel=0.35, name="otto_clasp_sh")
    bay = _beveled_poly(_offset_polygon_inward(shield, 6.2), z_thick=2.4, bevel=0.55, z_base=5.0, bot_bevel=0.0)
    parts.append(base - bay)

    # 2. Flanking baroque acanthus cape-scroll wings + corner imperial pearls
    w_c = [(20.0, 22.0), (34.0, 24.0), (37.0, 6.0), (30.0, -14.0), (16.0, -22.0)]
    wing_r = _centerline_ribbon(w_c, [3.0, 3.8, 3.6, 3.0, 2.4], prof_concave_fluted_band(1.8, 7.6, 8.0, 5.4), n_s=52, n_u=20)
    pearls_r = union_all([
        make_domed_bead_mm(px, py, 2.6, 2.6, z_base=1.5, z_foot=5.8, z_peak=8.4, n_ang=20, n_rad=8)
        for (px, py) in [(24.0, 22.0), (26.0, 0.0), (18.0, -18.0)]
    ])
    parts.append(mirror_x_union(wing_r + pearls_r))

    # 3. Raised Schicksal 4-point cross-star & faceted center gem + sturdy bottom cape-chain bail!
    parts.append(make_orthogonal_4pt_star_mm(0.0, 2.0, 16.5, 20.5, 21.5, 5.4, 5.4, z_base=3.0, z_skirt=5.4, z_valley=7.4, z_apex=10.2))
    parts.append(make_faceted_diamond_gem_mm(0.0, 2.0, 5.0, 6.4, z_base=4.2, z_girdle=8.0, z_apex=11.0))
    parts.append(_beveled_bar_2d((0.0, -22.0), (0.0, -30.5), width=9.0, z_thick=6.0, bevel=0.85))
    parts.append(make_jump_ring_eyelet(0.0, -33.5, outer_r=6.8, hole_r=3.1, z_base=0.0, z_top=6.0, bevel=0.9, n_seg=36))

    full = clip_flat_back_mm(union_all(parts))
    full = apply_brooch_pin_channel(full, cx=0.0, cy=4.0, length=28.0, width=5.4, depth=1.75)
    full = apply_magnet_pocket(full, cx=0.0, cy=-10.0, dia=8.2, depth=2.0)
    return _ground(full)


def c009_h03_curved_architectural_epaulet() -> mf.Manifold:
    """Curved aristocratic Schicksal Overseer shoulder epaulet with braided trim, cross insignia & scalloped cap."""
    parts: list[mf.Manifold] = []

    # 1. Tapered aristocratic military shoulder board (collar end -X=-68 to scalloped outer shoulder cap +X=+70!)
    # Symmetric across Y=0? No, wait — let's orient along X (shoulder arch wraps X!) so it's X-symmetric OR set symmetric=False!
    # Wait: let's orient length along X so r_horiz wraps gracefully over the top of the shoulder from collar (-X) to deltoid (+X),
    # OR orient width along X and length along Y? Wrapping length along X (r_horiz=96, r_vert=None) makes the epaulet arch
    # right over the top of the shoulder seamlessly! And since collar end is tapered while outer cap is scalloped, it's symmetric in Y (so set symmetric=False on X!).
    # Wait: if we orient the epaulet symmetrically across X=0 (both ends arched? No, epaulets have a tapered collar end and a broad rounded bullion cap!).
    # So orient length along X (`symmetric=False`), wrap X over shoulder `r_horiz=96.0`!
    import build123d as _bd
    from cosplay_techwear_and_tactical_primitives import _bd_to_manifold as _bd2mf
    pts = []
    # Tapered collar end at X = -68, widening smoothly to scalloped crescent cap at X = +52..+72
    pts.extend([(-68.0, -14.0), (-58.0, -21.0), (42.0, -25.0)])
    for a in np.linspace(-0.5 * math.pi, 0.5 * math.pi, 22):
        r_cap = 29.0 + 1.8 * math.cos(10.0 * a)
        pts.append((44.0 + r_cap * 0.88 * math.cos(a), r_cap * math.sin(a)))
    pts.extend([(42.0, 25.0), (-58.0, 21.0), (-68.0, 14.0)])
    raw_ep = _ensure_ccw(np.asarray(pts, dtype=np.float64))
    with _bd.BuildPart() as _bp_ep:
        with _bd.BuildSketch(_bd.Plane.XY):
            _bd.Polygon(*[(float(p[0]), float(p[1])) for p in raw_ep], align=None)
        _bd.extrude(amount=6.2)
        _te_ep = _bp_ep.edges().filter_by(lambda e: abs(e.center().Z - 6.2) < 1e-3)
        _bd.chamfer(_te_ep, length=1.35)
    board = _bd2mf(_bp_ep.part, tol=0.04, ang_tol=0.15, name="otto_ep_board")

    # Recessed crimson enamel inlay panel inside board
    inlay_pts = _ensure_ccw(np.array([
        [-52.0, -12.0], [38.0, -15.0], [50.0, -8.0], [50.0, 8.0], [38.0, 15.0], [-52.0, 12.0]
    ], dtype=np.float64))
    inlay_cut = _beveled_poly(inlay_pts, z_thick=2.2, bevel=0.5, z_base=4.6, bot_bevel=0.0)
    parts.append(board - inlay_cut)

    # 2. Raised double-fluted braided bullion border rails along top & bottom edges + crescent rim!
    rail_u = _centerline_ribbon([(-62.0, 16.0), (-20.0, 20.0), (40.0, 22.0)], [3.6, 3.8, 4.0], prof_concave_fluted_band(3.6, 8.4, 8.8, 6.4), n_s=48, n_u=20, z_base=0.0)
    rail_l = _centerline_ribbon([(-62.0, -16.0), (-20.0, -20.0), (40.0, -22.0)], [3.6, 3.8, 4.0], prof_concave_fluted_band(3.6, 8.4, 8.8, 6.4), n_s=48, n_u=20, z_base=0.0)
    ang_c = np.linspace(-0.48 * math.pi, 0.48 * math.pi, 13)
    cap_c = np.column_stack([44.0 + 23.0 * np.cos(ang_c), 25.0 * np.sin(ang_c)])
    cap_rib = _centerline_ribbon(cap_c, np.full(len(cap_c), 4.2), prof_concave_fluted_band(3.6, 8.8, 9.2, 6.8), n_s=48, n_u=20, z_base=0.0)
    parts.extend([rail_u, rail_l, cap_rib])

    # 3. Sculpted Schicksal rank cross + laurel chevrons + collar anchor button + bullion pearl beads!
    parts.append(make_orthogonal_4pt_star_mm(32.0, 0.0, 15.0, 15.0, 15.0, 4.8, 4.8, z_base=2.5, z_skirt=5.2, z_valley=7.4, z_apex=10.2))
    parts.append(make_domed_bead_mm(-50.0, 0.0, 6.2, 6.2, z_base=2.5, z_foot=5.8, z_peak=9.2, n_ang=26, n_rad=9))
    for cx_v in (-24.0, -8.0, 8.0):
        c_pts = _ensure_ccw(np.array([[cx_v - 5.0, -9.5], [cx_v + 2.0, 0.0], [cx_v - 5.0, 9.5], [cx_v + 1.0, 9.5], [cx_v + 8.0, 0.0], [cx_v + 1.0, -9.5]], dtype=np.float64))
        with _bd.BuildPart() as _bp_cv:
            with _bd.BuildSketch(_bd.Plane.XY.offset(4.2)):
                _bd.Polygon(*[(float(p[0]), float(p[1])) for p in c_pts], align=None)
            _bd.extrude(amount=3.4)
            _te_cv = _bp_cv.edges().filter_by(lambda e: abs(e.center().Z - 7.6) < 1e-3)
            _bd.chamfer(_te_cv, length=0.55)
        chev = _bd2mf(_bp_cv.part, tol=0.04, ang_tol=0.15, name="otto_ep_chev")
        parts.append(chev)
    # 7 domed bullion pearls along scalloped shoulder cap
    for a in np.linspace(-0.42 * math.pi, 0.42 * math.pi, 7):
        parts.append(make_domed_bead_mm(44.0 + 24.5 * math.cos(a), 26.5 * math.sin(a), 2.5, 2.5, z_base=2.5, z_foot=6.2, z_peak=9.0, n_ang=18, n_rad=6))

    flat = clip_flat_back_mm(union_all(parts))
    bridges = [
        (-40.0, 0.0, 14.0, 3.0, 10.0, "y"),
        (36.0, 0.0, 14.0, 3.0, 10.0, "y"),
    ]
    return _curved_wrap_clean(flat, r_horiz=96.0, r_vert=None, bridge_specs=bridges, max_edge_mm=2.4)


def c009_p01_aristocratic_cufflink() -> mf.Manifold:
    """Chamfered octagonal Schicksal cufflink with recessed enamel bay, micro-cross, corner pearls & flush stitch tunnel."""
    oct_o = _reg_poly(8, 12.6, 12.6, phase_deg=22.5)
    base = _beveled_poly(oct_o, z_thick=5.8, bevel=1.2, bot_bevel=0.3)
    bay = _beveled_poly(_reg_poly(8, 8.6, 8.6, phase_deg=22.5), z_thick=1.8, bevel=0.4, z_base=4.4, bot_bevel=0.0)
    cross = make_orthogonal_4pt_star_mm(0.0, 0.0, 7.2, 7.2, 7.2, 2.4, 2.4, z_base=3.0, z_skirt=4.8, z_valley=5.8, z_apex=7.4)
    center_gem = make_faceted_diamond_gem_mm(0.0, 0.0, 2.4, 2.4, z_base=4.2, z_girdle=6.4, z_apex=8.0)
    beads = union_all([
        make_domed_bead_mm(10.0 * math.cos(math.radians(k * 45.0 + 22.5)), 10.0 * math.sin(math.radians(k * 45.0 + 22.5)), 1.35, 1.35, z_base=3.0, z_foot=5.4, z_peak=6.8, n_ang=16, n_rad=5)
        for k in range(8)
    ])
    full = clip_flat_back_mm((base - bay) + cross + center_gem + beads)
    full = apply_recessed_stitch_tunnel(full, cx=0.0, cy=0.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.2, tunnel_h=1.35, pocket_len=1.8, axis="x")
    return _ground(full)


def c009_p02_overseer_coat_button() -> mf.Manifold:
    """Turned stepped Schicksal double-breasted coat button with beaded rim & flush Z=0 stitch tunnel."""
    R = 11.2
    prof = np.array([
        [0.0, 0.0], [R - 0.4, 0.0], [R, 0.5], [R, 4.4], [R - 1.2, 5.8], [0.70 * R, 5.8], [0.64 * R, 4.6], [0.0, 4.6]
    ], dtype=np.float64)
    base = mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(prof)]), circular_segments=44)
    cross = make_orthogonal_4pt_star_mm(0.0, 0.0, 6.4, 6.4, 6.4, 2.2, 2.2, z_base=3.0, z_skirt=4.8, z_valley=5.8, z_apex=7.0)
    beads = union_all([
        make_domed_bead_mm(9.0 * math.cos(math.radians(k * 45.0)), 9.0 * math.sin(math.radians(k * 45.0)), 1.2, 1.2, z_base=3.0, z_foot=5.4, z_peak=6.6, n_ang=14, n_rad=5)
        for k in range(8)
    ])
    full = clip_flat_back_mm(base + cross + beads)
    full = apply_recessed_stitch_tunnel(full, cx=0.0, cy=0.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.1, tunnel_h=1.35, pocket_len=1.8, axis="x")
    return _ground(full)


def c009_p03_overseer_cravat_pin() -> mf.Manifold:
    """Pointed baroque Schicksal cravat/tie pin with kite crimson gem, scroll flourishes & rear magnet + stitch."""
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 14.5, 22.5, 10.2, 16.0, 5.4, 9.2, z_base=0.0, z_skirt=2.6, z_ridge=7.4, z_groove=4.6)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.2, 9.0, z_base=2.8, z_girdle=6.2, z_apex=9.2)
    fl = mirror_x_union(_centerline_ribbon([(6.0, 14.0), (14.5, 8.0), (14.0, -8.0), (6.0, -14.0)], [2.2, 2.6, 2.6, 2.2], prof_baroque_keel(1.8, 6.2, sharpness=0.62), n_s=36, n_u=16))
    pearls = union_all([
        make_domed_bead_mm(0.0, 21.5, 2.6, 2.6, z_base=0.0, z_foot=2.6, z_peak=6.6, n_ang=18, n_rad=6),
        make_domed_bead_mm(0.0, -21.5, 2.6, 2.6, z_base=0.0, z_foot=2.6, z_peak=6.6, n_ang=18, n_rad=6),
    ])
    full = clip_flat_back_mm(bez + gem + fl + pearls)
    full = apply_magnet_pocket(full, cx=0.0, cy=0.0, dia=6.2, depth=2.0)
    full = apply_recessed_stitch_tunnel(full, cx=0.0, cy=10.0, bar_width=2.6, bar_thick=1.15, tunnel_w=2.1, tunnel_h=1.35, pocket_len=1.8, axis="x")
    return _ground(full)


def c009_h04_overseer_imperial_belt_buckle() -> mf.Manifold:
    """Heavy gilded Schicksal Overseer imperial coat-belt buckle with baroque scrolls & raised cross shield."""
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-58.0, 16.0], [-46.0, 28.0], [-18.0, 32.0], [18.0, 32.0], [46.0, 28.0], [58.0, 16.0],
        [58.0, -16.0], [46.0, -28.0], [18.0, -32.0], [-18.0, -32.0], [-46.0, -28.0], [-58.0, -16.0],
    ], dtype=np.float64)), max_edge=3.6)
    body = _beveled_poly(outer, z_thick=7.6, bevel=1.6, bot_bevel=0.4)
    s1 = _beveled_slot_cutter(6.0, 30.5, 0.0, 7.6, flare=0.85, cx=-42.0, cy=0.0)
    s2 = _beveled_slot_cutter(6.0, 30.5, 0.0, 7.6, flare=0.85, cx=42.0, cy=0.0)
    # Baroque laurel border arches framing the central Schicksal shield
    arch_r = _centerline_ribbon([(18.0, 24.0), (34.0, 24.0), (50.0, 14.0), (50.0, -14.0), (34.0, -24.0), (18.0, -24.0)], [3.0, 3.6, 3.2, 3.2, 3.6, 3.0], prof_concave_fluted_band(3.2, 9.2, 9.6, 7.0), n_s=52, n_u=20, z_base=0.0)
    shield = _beveled_poly(np.array([[-18.0, 22.0], [0.0, 26.0], [18.0, 22.0], [20.0, -4.0], [12.0, -22.0], [0.0, -28.0], [-12.0, -22.0], [-20.0, -4.0]], dtype=np.float64), z_thick=9.0, bevel=1.6, z_base=2.0)
    cross = make_orthogonal_4pt_star_mm(0.0, 0.0, 15.5, 19.5, 20.5, 5.2, 5.2, z_base=4.5, z_skirt=7.6, z_valley=9.2, z_apex=12.0)
    rivs = mirror_x_union(union_all([make_domed_bead_mm(px, py, 2.5, 2.5, z_base=3.0, z_foot=7.0, z_peak=9.4, n_ang=18, n_rad=6) for (px, py) in [(28.0, 22.0), (28.0, -22.0), (52.0, 0.0)]]))
    full = clip_flat_back_mm((body - (s1 + s2)) + mirror_x_union(arch_r) + shield + cross + rivs)
    full = apply_magnet_pocket(full, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground(full)


def c009_p04_cape_chain_medallion_disc() -> mf.Manifold:
    """Turned gilded Schicksal cape-chain anchor medallion with raised cross, beaded rim & flush magnet + stitch."""
    ring = _closed_oval_ribbon(0.0, 0.0, 16.0, 16.0, 22.0, 22.0, prof_concave_fluted_band(1.8, 6.8, 7.2, 5.0), n_seg=48, n_u=18)
    disc = mf.Manifold.cylinder(5.0, 19.0, 19.0, circular_segments=44)
    cross = make_orthogonal_4pt_star_mm(0.0, 0.0, 14.5, 14.5, 14.5, 4.6, 4.6, z_base=3.0, z_skirt=5.2, z_valley=6.4, z_apex=8.6)
    beads = union_all([make_domed_bead_mm(19.0 * math.cos(math.radians(k * 45.0)), 19.0 * math.sin(math.radians(k * 45.0)), 1.9, 1.9, z_base=2.5, z_foot=5.8, z_peak=7.6, n_ang=16, n_rad=6) for k in range(8)])
    full = clip_flat_back_mm(ring + disc + cross + beads)
    full = apply_magnet_pocket(full, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    full = apply_recessed_stitch_tunnel(full, cx=0.0, cy=11.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.1, tunnel_h=1.35, pocket_len=1.8, axis="x")
    return _ground(full)


# ===========================================================================
# C010 — SU (Flame-Chaser — Signet of Bodhi)
# ===========================================================================
def c010_h01_bodhi_lotus_cloak_clasp() -> mf.Manifold:
    """Pierced Flame-Chaser Signet-of-Bodhi lotus-leaf cloak clasp with Seed-of-Sumeru teardrop gem."""
    parts: list[mf.Manifold] = []

    # 1. Outer sweeping pierced Bodhi-leaf frame built from mirrored C^2 sculpted ribbons!
    leaf_out = [(0.0, 44.0), (16.0, 30.0), (36.0, 14.0), (42.0, -8.0), (30.0, -28.0), (10.0, -34.0), (0.0, -36.0)]
    rim_r = _centerline_ribbon(
        leaf_out, [2.6, 3.8, 4.4, 4.2, 3.8, 3.2, 2.8],
        prof_concave_fluted_band(1.8, 7.6, 8.2, 5.4), n_s=68, n_u=22, name="su_bodhi_rim",
    )
    # Openwork inner lotus-vein filigree trellis ribs connecting rim to central lotus core
    vein1 = _centerline_ribbon([(6.0, 6.0), (20.0, 16.0), (34.0, 14.0)], [2.6, 2.8, 2.2], prof_baroque_keel(1.8, 6.0, sharpness=0.62), n_s=36, n_u=18)
    vein2 = _centerline_ribbon([(6.0, -6.0), (22.0, -6.0), (38.0, -8.0)], [2.6, 2.8, 2.2], prof_baroque_keel(1.8, 6.0, sharpness=0.62), n_s=36, n_u=18)
    vein3 = _centerline_ribbon([(6.0, -16.0), (18.0, -24.0), (28.0, -26.0)], [2.4, 2.6, 2.0], prof_baroque_keel(1.8, 5.8, sharpness=0.62), n_s=32, n_u=16)
    # Layered sacred lotus side petals fanning around center seed
    pet_r = _faceted_petal_or_leaf(28.0, 13.5, z_foot=1.8, z_peak=7.4, sway=2.4, sharpness=0.68, n_s=40, n_u=20).rotate([0.0, 0.0, -44.0]).translate([6.0, -12.0, 0.0])
    eye_r = make_jump_ring_eyelet(44.5, -8.0, outer_r=5.2, hole_r=2.3, z_base=0.0, z_top=5.2, bevel=0.8, n_seg=32)
    pearl_r = make_domed_bead_mm(35.0, 14.0, 2.8, 2.8, z_base=0.0, z_foot=3.2, z_peak=7.4, n_ang=20, n_rad=8)
    parts.append(mirror_x_union(union_all([rim_r, vein1, vein2, vein3, pet_r, eye_r, pearl_r])))

    # 2. Central vertical Bodhi midrib + solid core medallion + Seed-of-Sumeru faceted teardrop gem!
    parts.append(_centerline_ribbon([(0.0, 42.0), (0.0, -34.0)], [3.6, 3.6], prof_baroque_keel(2.0, 7.2, sharpness=0.70), n_s=48, n_u=18))
    parts.append(_beveled_poly(_reg_poly(8, 17.5, 22.0, phase_deg=22.5, cy=-4.0), z_thick=5.8, bevel=1.3, bot_bevel=0.35, name="su_core_pad"))
    parts.append(make_beveled_diamond_bezel_mm(0.0, -2.0, 12.5, 17.5, 8.8, 12.6, 4.8, 7.4, z_base=1.8, z_skirt=4.8, z_ridge=9.6, z_groove=6.0))
    parts.append(_faceted_teardrop_gem(0.0, -2.0, 4.6, 7.8, 6.2, z_base=3.8, z_girdle=7.6, z_apex=11.4))
    parts.append(make_jump_ring_eyelet(0.0, -40.0, outer_r=4.8, hole_r=2.1, z_base=0.0, z_top=5.0, bevel=0.75, n_seg=32))

    full = clip_flat_back_mm(union_all(parts))
    full = apply_brooch_pin_channel(full, cx=0.0, cy=-4.0, length=30.0, width=5.4, depth=1.75)
    full = apply_magnet_pocket(full, cx=0.0, cy=10.0, dia=8.2, depth=2.0)
    full = apply_magnet_pocket(full, cx=0.0, cy=-16.0, dia=8.2, depth=2.0)
    return _ground(full)


def c010_h02_seed_of_sumeru_lapel_medallion() -> mf.Manifold:
    """Geometric Flame-Chaser XIII Seed-of-Sumeru lapel medallion with mandala frames & 12 meditation beads."""
    parts: list[mf.Manifold] = []

    # 1. Stepped sacred-geometry circular & double-hexagonal mandala base
    parts.append(_closed_oval_ribbon(0.0, 0.0, 26.5, 26.5, 32.5, 32.5, prof_concave_fluted_band(1.8, 7.4, 7.8, 5.4), n_seg=64, n_u=22, name="su_mand_o"))
    parts.append(mf.Manifold.cylinder(5.0, 28.0, 28.0, circular_segments=56))

    # Interlocking upright & inverted equilateral sacred triangles (Hexagram of Sumeru!)
    tri_u = _reg_poly(3, 28.0, 28.0, phase_deg=90.0)
    tri_d = _reg_poly(3, 28.0, 28.0, phase_deg=-90.0)
    parts.append(_beveled_frame_from_poly(tri_u, ring_w=4.4, z_thick=7.6, bevel=0.9, name="su_tri_u"))
    parts.append(_beveled_frame_from_poly(tri_d, ring_w=4.4, z_thick=7.2, bevel=0.9, name="su_tri_d"))

    # 6 radial sculpted Bodhi-leaf compass tips projecting cleanly from the mandala vertices!
    for k in range(6):
        deg = k * 60.0 + 30.0
        tip = _faceted_petal_or_leaf(15.0, 8.8, z_foot=1.8, z_peak=7.0, sharpness=0.74, n_s=28, n_u=16)
        parts.append(tip.rotate([0.0, 0.0, deg - 90.0]).translate([25.0 * math.cos(math.radians(deg)), 25.0 * math.sin(math.radians(deg)), 0.0]))

    # 12 meditation pearl beads circling the fluted mandala ring
    for k in range(12):
        a = math.radians(k * 30.0)
        parts.append(make_domed_bead_mm(29.5 * math.cos(a), 29.5 * math.sin(a), 2.3, 2.3, z_base=2.0, z_foot=6.2, z_peak=8.6, n_ang=18, n_rad=6))

    # Central towering Seed-of-Sumeru octagonal jewel in deep beveled bezel!
    oct_g = _reg_poly(8, 12.0, 12.0, phase_deg=22.5)
    oct_t = _reg_poly(8, 4.6, 4.6, phase_deg=22.5)
    parts.append(_beveled_frame_from_poly(_reg_poly(8, 16.5, 16.5, phase_deg=22.5), ring_w=4.4, z_thick=9.4, bevel=1.1, name="su_seed_bez"))
    parts.append(make_prism_from_rings([oct_g * 1.04, oct_g, oct_t], [3.6, 8.2, 11.4], close_bot_pt=[0.0, 0.0, 3.6], close_top_pt=[0.0, 0.0, 12.2], name="su_seed_gem"))

    full = clip_flat_back_mm(union_all(parts))
    full = apply_brooch_pin_channel(full, cx=0.0, cy=0.0, length=28.0, width=5.4, depth=1.75)
    full = apply_magnet_pocket(full, cx=0.0, cy=14.0, dia=8.2, depth=2.0)
    full = apply_magnet_pocket(full, cx=0.0, cy=-14.0, dia=8.2, depth=2.0)
    return _ground(full)


def c010_h03_curved_lotus_forearm_cuff() -> mf.Manifold:
    """Ergonomic adult-forearm-curved Flame-Chaser lotus-scroll open cuff gauntlet with central lotus blossom."""
    half_w = 66.0
    parts: list[mf.Manifold] = []

    # 1. Twin bold concave-fluted top & bottom gold cuff border rails (Y = ±25mm)
    xs = np.linspace(-half_w, half_w, 15)
    hw_r = 4.6 - 0.8 * np.abs(xs / half_w)
    top_rail = _ribbon(np.column_stack([xs, 25.0 - hw_r]), np.column_stack([xs, 25.0 + hw_r]), prof_concave_fluted_band(1.8, 5.8, 6.2, 4.2), n_s=76, n_u=22, name="su_cuff_top")
    bot_rail = _ribbon(np.column_stack([xs, -25.0 - hw_r]), np.column_stack([xs, -25.0 + hw_r]), prof_concave_fluted_band(1.8, 5.8, 6.2, 4.2), n_s=76, n_u=22, name="su_cuff_bot")
    parts.extend([top_rail, bot_rail])

    # 2. Continuous pierced C^2 lotus-vine S-scrolls & end pillars tying top and bottom rails seamlessly!
    end_pil = _beveled_bar_2d((half_w - 4.0, -25.0), (half_w - 4.0, 25.0), width=7.6, z_thick=5.8, bevel=1.0)
    vine1 = _centerline_ribbon([(12.0, -22.0), (24.0, -10.0), (32.0, 12.0), (46.0, 22.0), (58.0, 10.0), (60.0, -14.0)], [2.8, 3.2, 3.2, 3.0, 2.8, 2.6], prof_baroque_keel(1.8, 6.0, sharpness=0.62), n_s=64, n_u=20)
    vine2 = _centerline_ribbon([(12.0, 22.0), (24.0, 10.0), (36.0, -12.0), (50.0, -22.0)], [2.8, 3.0, 3.0, 2.8], prof_baroque_keel(1.8, 5.8, sharpness=0.62), n_s=48, n_u=18)
    # Mid solid anchor strut for hidden underside strap bridge at X=±42mm
    str_r = _chamfered_box(16.0, 50.0, 4.6, bevel=0.8, cx=42.0, cy=0.0, z0=0.0)
    beads_r = union_all([
        make_domed_bead_mm(px, py, 2.6, 2.6, z_base=1.0, z_foot=4.8, z_peak=7.2, n_ang=20, n_rad=8)
        for (px, py) in [(26.0, 0.0), (42.0, 14.0), (42.0, -14.0), (60.0, 0.0)]
    ])
    parts.append(mirror_x_union(union_all([end_pil, vine1, vine2, str_r, beads_r])))

    # 3. Proud central lotus-blossom medallion with 6 sculpted petals & faceted jade core gem!
    parts.append(_beveled_poly(_reg_poly(8, 21.0, 26.0, phase_deg=22.5), z_thick=5.4, bevel=1.3, bot_bevel=0.35, name="su_cuff_center"))
    for ang in (0.0, 45.0, -45.0, 180.0, 135.0, -135.0):
        pet = _faceted_petal_or_leaf(22.0, 10.5, z_foot=2.2, z_peak=7.6, sharpness=0.70, n_s=34, n_u=18)
        parts.append(pet.rotate([0.0, 0.0, ang]))
    parts.append(make_beveled_diamond_bezel_mm(0.0, 0.0, 9.5, 13.0, 6.8, 9.4, 3.8, 5.4, z_base=2.0, z_skirt=5.0, z_ridge=8.8, z_groove=6.0))
    parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 3.6, 5.2, z_base=3.8, z_girdle=7.0, z_apex=10.2))

    flat = clip_flat_back_mm(union_all(parts))
    bridges = [
        (-42.0, 0.0, 12.0, 2.8, 10.0, "y"),
        (42.0, 0.0, 12.0, 2.8, 10.0, "y"),
    ]
    return _curved_wrap_clean(flat, r_horiz=46.0, r_vert=None, bridge_specs=bridges, max_edge_mm=2.2)


def c010_p01_meditation_bead_clip() -> mf.Manifold:
    """High-relief carved Bodhi prayer-bead stud with 8 melon-flute lotus petals & flush Z=0 stitch tunnel."""
    base = make_domed_bead_mm(0.0, 0.0, 13.0, 13.0, z_base=0.0, z_foot=3.2, z_peak=7.2, n_ang=32, n_rad=10)
    ribs = union_all([
        _faceted_petal_or_leaf(12.2, 5.2, z_foot=2.0, z_peak=7.8, sharpness=0.68, n_s=24, n_u=14).rotate([0.0, 0.0, k * 45.0])
        for k in range(8)
    ])
    pip = make_domed_bead_mm(0.0, 0.0, 3.4, 3.4, z_base=4.0, z_foot=7.0, z_peak=8.8, n_ang=20, n_rad=7)
    full = clip_flat_back_mm(base + ribs + pip)
    full = apply_recessed_stitch_tunnel(full, cx=0.0, cy=0.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.2, tunnel_h=1.4, pocket_len=1.9, axis="x")
    return _ground(full)


def c010_p02_bodhi_collar_pin() -> mf.Manifold:
    """Tapered Bodhi-leaf Flame-Chaser collar tip with raised midrib keel & hidden click-in collar pinch slot."""
    poly = _ensure_ccw(np.array([
        [-16.0, 21.0], [16.0, 21.0], [14.5, 2.0], [0.0, -22.0], [-14.5, 2.0]
    ], dtype=np.float64))
    base = _beveled_poly(poly, z_thick=5.8, bevel=1.3, bot_bevel=0.3, center_peak_add=0.7)
    leaf = _faceted_petal_or_leaf(34.0, 16.0, z_foot=3.8, z_peak=8.0, sharpness=0.72, n_s=36, n_u=18).rotate([0.0, 0.0, 180.0]).translate([0.0, 16.0, 0.0])
    beads = union_all([
        make_domed_bead_mm(bx, 16.5, 2.0, 2.0, z_base=2.0, z_foot=5.4, z_peak=7.2, n_ang=16, n_rad=6)
        for bx in (-9.0, 0.0, 9.0)
    ])
    full = clip_flat_back_mm(base + leaf + beads)
    full = apply_click_in_clip_slot(full, cx=0.0, cy=5.0, tang_w=6.2, tang_h=2.3, slot_depth_y=13.0, z_floor=1.25, open_dir="+y")
    return _ground(full)


def c010_p03_waist_cord_finial() -> mf.Manifold:
    """Sculpted lotus-bud waist cord aglet drop with stepped collar rings & top jump-ring eyelet."""
    bud = _faceted_petal_or_leaf(28.0, 15.0, z_foot=1.8, z_peak=6.8, sharpness=0.68, n_s=36, n_u=18).rotate([0.0, 0.0, 180.0]).translate([0.0, 8.0, 0.0])
    c1 = _chamfered_box(16.0, 4.4, 6.2, bevel=0.75, cx=0.0, cy=5.0, z0=0.0)
    c2 = _chamfered_box(13.0, 3.6, 6.6, bevel=0.65, cx=0.0, cy=9.0, z0=0.0)
    eye = make_jump_ring_eyelet(0.0, 14.5, outer_r=4.6, hole_r=2.1, z_base=0.0, z_top=5.0, bevel=0.75, n_seg=32)
    return _ground(clip_flat_back_mm(bud + c1 + c2 + eye))


def c010_h04_bodhi_sash_belt_buckle() -> mf.Manifold:
    """Open Circular Pierced Bodhi-Leaf & Lotus-Petal Medallion Clasp (airy circular mandala wreath, ZERO lozenge)."""
    parts: list[mf.Manifold] = []

    # 1. Wide airy circular pierced fluted lotus-mandala outer ring (R=42..50mm -> 100mm ring + radiating Bodhi petals!)
    parts.append(
        _closed_oval_ribbon(
            0.0, 0.0, 42.0, 42.0, 50.0, 50.0,
            prof_concave_fluted_band(1.8, 7.6, 8.0, 5.4), n_seg=72, n_u=22, name="su_circ_ring",
        )
    )

    # 2. Eight strictly X-symmetric radiating sculpted C^2 Bodhi leaves & sacred lotus petals around the halo!
    for k in range(8):
        deg = k * 45.0
        a = math.radians(deg)
        ln = 20.0 if (k % 2 == 0) else 15.0
        wd = 12.5 if (k % 2 == 0) else 9.5
        pet = _faceted_petal_or_leaf(ln, wd, z_foot=1.8, z_peak=7.6, sharpness=0.72, n_s=30, n_u=18)
        parts.append(pet.rotate([0.0, 0.0, deg - 90.0]).translate([44.0 * math.cos(a), 44.0 * math.sin(a), 0.0]))
        a_mid = math.radians(deg + 22.5)
        parts.append(make_domed_bead_mm(46.0 * math.cos(a_mid), 46.0 * math.sin(a_mid), 3.0, 3.0, z_base=1.8, z_foot=5.8, z_peak=8.8, n_ang=20, n_rad=7))

    # 3. Strictly mirror-symmetric pierced C^2 Bodhi-vine scroll arches (left/right & top/bottom mirrored -> exact 0.000mm X-symmetry!)
    vine_q1 = _centerline_ribbon(
        [(16.0, 8.0), (27.0, 22.0), (42.0, 18.0), (46.0, 0.0)],
        [3.0, 3.4, 3.0, 2.8], prof_baroque_keel(1.8, 7.0, sharpness=0.64), n_s=40, n_u=18,
    )
    vine_q4 = vine_q1.mirror([0.0, 1.0, 0.0])
    spokes_r = union_all([
        _beveled_bar_2d((16.0 * math.cos(math.radians(45.0)), 16.0 * math.sin(math.radians(45.0))),
                        (46.0 * math.cos(math.radians(45.0)), 46.0 * math.sin(math.radians(45.0))), width=4.4, z_thick=6.2, bevel=0.75),
        _beveled_bar_2d((16.0 * math.cos(math.radians(-45.0)), 16.0 * math.sin(math.radians(-45.0))),
                        (46.0 * math.cos(math.radians(-45.0)), 46.0 * math.sin(math.radians(-45.0))), width=4.4, z_thick=6.2, bevel=0.75),
    ])
    parts.append(mirror_x_union(vine_q1 + vine_q4 + spokes_r))
    # Cardinal vertical lotus-stem spokes connecting top & bottom halo peaks to hub
    parts.append(_beveled_bar_2d((0.0, 17.0), (0.0, 46.0), width=5.0, z_thick=6.4, bevel=0.8))
    parts.append(_beveled_bar_2d((0.0, -17.0), (0.0, -46.0), width=5.0, z_thick=6.4, bevel=0.8))

    # 4. Solid central octagonal Seed-of-Sumeru lotus medallion hub + towering faceted crystal core!
    hub_o = _reg_poly(8, 20.5, 20.5, phase_deg=22.5)
    parts.append(_beveled_poly(hub_o, z_thick=6.6, bevel=1.4, bot_bevel=0.35, name="su_circ_hub"))
    parts.append(_beveled_frame_from_poly(_reg_poly(8, 17.5, 17.5, phase_deg=22.5), ring_w=4.4, z_thick=9.2, bevel=1.1, z_base=2.2))
    oct_g = _reg_poly(8, 11.2, 11.2, phase_deg=22.5)
    oct_t = _reg_poly(8, 4.4, 4.4, phase_deg=22.5)
    parts.append(make_prism_from_rings([oct_g * 1.04, oct_g, oct_t], [3.6, 8.2, 11.2], close_bot_pt=[0.0, 0.0, 3.6], close_top_pt=[0.0, 0.0, 12.0], name="su_circ_gem"))
    # Bottom cord tassel jump-ring eyelet hanging beneath the bottom Bodhi petal
    parts.append(make_jump_ring_eyelet(0.0, -64.0, outer_r=5.2, hole_r=2.3, z_base=0.0, z_top=5.0, bevel=0.75, n_seg=32))

    full = clip_flat_back_mm(union_all(parts))
    full = apply_brooch_pin_channel(full, cx=0.0, cy=0.0, length=28.0, width=5.4, depth=1.75)
    full = apply_magnet_pocket(full, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground(full)


# ===========================================================================
# 11. Complete 10-Character Specifications (`C001`–`C010`)
# ===========================================================================
def build_character_specs() -> list[dict]:
    return [
        {
            "code": "C001",
            "slug": "Elysia",
            "name": "Elysia (Herrscher of Human: Ego / Miss Pink Elf)",
            "palette": ["#E6B8C8", "#DFC078"],
            "notes": (
                "Canonical Herrscher of Human: Ego / Miss Pink Elf crystal-baroque hardware kit: curved two-tier elfin "
                "crystal-tiara veil crown (`H01`), faceted 4-point crystal-flower chest brooch (`H02`), pierced diamond "
                "corset link-chain clasp (`H03`), plus elfin star hairpins, crystal dress studs, and ribbon finials."
            ),
            "parts": [
                {"id": "H01", "slug": "Elfin_Crystal_Tiara_Veil_Crown", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "plate_group": "main", "zone": "Crown / Headpiece", "mount": "3x Hidden Underside MW_66 Wig-Clip Bridges", "builder": c001_h01_elfin_crystal_tiara_crown},
                {"id": "H02", "slug": "Crystal_Flower_Chest_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Neckline / Chest Center", "mount": "Flush 32mm Brooch Pin Bay + Twin Ø8x2mm Magnet Pockets", "builder": c001_h02_crystal_flower_chest_brooch},
                {"id": "H03", "slug": "Pierced_Diamond_Corset_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": True, "plate_group": "accent", "zone": "Waist Corset Front", "mount": "Center Ø8x2mm Magnet Pocket + Twin Z=0 Stitch Tunnels + 4x Chain Eyelets", "builder": c001_h03_pierced_diamond_corset_clasp},
                {"id": "H04", "slug": "Curved_Elfin_Crystal_Armlet_Cuff", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "plate_group": "main", "zone": "Upper Arm Cuff", "mount": "2x Hidden Underside 12mm Elastic Strap Bridges", "builder": c001_h04_curved_elfin_armlet_cuff},
                {"id": "P01", "slug": "Elfin_Star_Hairpin", "qty": 2, "curved": False, "symmetric": True, "plate_group": "accent", "zone": "Side Hair / Bangs", "mount": "Flush Z=0 Rear Hair-Clip Tunnel", "builder": c001_p01_elfin_star_hairpin},
                {"id": "P02", "slug": "Crystal_Dress_Stud", "qty": 8, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Bodice & Skirt Trim", "mount": "Flush Z=0 Recessed Sew-In Stitch Tunnel", "builder": c001_p02_crystal_dress_stud},
                {"id": "P03", "slug": "Ribbon_Crystal_Finial", "qty": 4, "curved": False, "symmetric": True, "plate_group": "accent", "zone": "Back Bow & Ribbon Tails", "mount": "Reinforced Top Jump-Ring Eyelet (Bail Only)", "builder": c001_p03_ribbon_crystal_finial},
                {"id": "P04", "slug": "Crystal_Back_Bow_Clasp", "qty": 1, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Rear Back-Bow Center", "mount": "Flush 28mm Brooch Pin Bay", "builder": c001_p04_crystal_back_bow_clasp},
                {"id": "P05", "slug": "Skirt_Crystal_Medallion_Brooch", "qty": 2, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Left & Right Hip Skirt Flanks", "mount": "Flush 28mm Brooch Pin Bay + Center Ø8x2mm Magnet Pocket", "builder": c001_p05_skirt_crystal_medallion},
            ],
            "flagged": [
                {
                    "name": "Translucent Crystal Bridal Veil & Iridescent Organza Fins",
                    "print_qty": 1,
                    "ref_file": "01_elysia_dokidoki_ssr_gallery.jpg",
                    "crop_frac": (0.15, 0.02, 0.85, 0.72),
                    "reason": "Sheer flowing fabric veil and translucent shimmering ribbon fins belong to textile tailoring rather than solid FDM hardware (`H01` provides the rigid sculpted tiara crown).",
                }
            ],
        },
        {
            "code": "C002",
            "slug": "Kiana_Kaslana",
            "name": "Kiana Kaslana (Herrscher of Flamescion / Finality)",
            "palette": ["#E0A84B", "#D94336"],
            "notes": (
                "Canonical Herrscher of Flamescion & Finality Valkyrie hardware kit: curved asymmetric flame-crown hairpiece (`H01`), "
                "curved 3-lame asymmetric Valkyrie shoulder pauldron (`H02`), radiant starburst cape clasp (`H03`), plus flame belt buckles, "
                "armored boot chevrons, click-in Valkyrie collar tips, and spring collar pinch clips."
            ),
            "parts": [
                {"id": "H01", "slug": "Herrscher_Flame_Crown_Hairpiece", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": False, "plate_group": "main", "zone": "Left Temple / Crown", "mount": "2x Hidden Underside MW_66 Wig-Clip Bridges", "builder": c002_h01_herrscher_flame_crown},
                {"id": "H02", "slug": "Asymmetric_Valkyrie_Shoulder_Pauldron", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": False, "plate_group": "main", "zone": "Right Shoulder Armor", "mount": "3x Hidden Underside 14mm Elastic Strap Bridges", "builder": c002_h02_asymmetric_valkyrie_pauldron},
                {"id": "H03", "slug": "Radiant_Starburst_Cape_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Cape Collar / Chest", "mount": "Flush 32mm Brooch Pin Bay + Twin Ø8x2mm Magnet Pockets", "builder": c002_h03_radiant_starburst_cape_clasp},
                {"id": "H04", "slug": "Finality_Moon_Crest_Belt_Plaque", "qty": 1, "hero": True, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Waist Sash Center", "mount": "Dual Beveled 28mm Belt Slots + Center Ø8x2mm Magnet Pocket", "builder": c002_h04_finality_moon_belt_plaque},
                {"id": "P01", "slug": "Flame_Belt_Buckle", "qty": 2, "curved": False, "symmetric": True, "plate_group": "accent", "zone": "Waist & Hip Harness", "mount": "Dual Beveled 26mm Strap Pass-Through Slots", "builder": c002_p01_flame_belt_buckle},
                {"id": "P02", "slug": "Valkyrie_Boot_Chevron_Trim", "qty": 2, "curved": False, "symmetric": True, "plate_group": "accent", "zone": "Left & Right Boot Cuffs", "mount": "Twin Flush Z=0 Recessed Sew-In Stitch Tunnels", "builder": c002_p02_valkyrie_boot_chevron},
                {"id": "P03", "slug": "Herrscher_Collar_Tip", "qty": 2, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Jacket Collar Points", "mount": "Hidden Click-In Collar Pinch Slot (Pairs w/ P04)", "builder": c002_p03_herrscher_collar_tip},
                {"id": "P04", "slug": "Collar_Pinch_Clip_Utility", "qty": 2, "curved": False, "shared_utility": True, "infill_override": "100%", "plate_group": "accent", "zone": "Collar Tip Mount Clip", "mount": "Support-Free Spring U-Clip (Snaps into P03)", "builder": build_click_in_collar_pinch_clip},
            ],
            "flagged": [
                {
                    "name": "Flaming Claymore (Domain of Incandescence) & Floating Wings",
                    "print_qty": 1,
                    "ref_file": "01_kiana_kaslana_direct_official_flamescion_spla.png",
                    "crop_frac": (0.05, 0.05, 0.95, 0.95),
                    "reason": "1.6m flaming greatsword and oversized floating energy wings fall outside wearable garment hardware scope.",
                }
            ],
        },
        {
            "code": "C003",
            "slug": "Raiden_Mei",
            "name": "Raiden Mei (Herrscher of Thunder / Origin)",
            "palette": ["#B82534", "#D8B154"],
            "notes": (
                "Canonical Herrscher of Thunder & Origin samurai-baroque hardware kit: curved 3-tier crimson Samurai Sode shoulder armor (`H01`), "
                "curved Oni-crest geometric headband base with horn-mount bosses (`H02`), electric-knot mizuhiki obi waist crest (`H03`), "
                "plus Inazuma-style diamond hairpins, katana obi belt hooks, and samurai wrist cuff guards."
            ),
            "parts": [
                {"id": "H01", "slug": "Samurai_3Tier_Sode_Shoulder_Armor", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "plate_group": "main", "zone": "Left Shoulder Samurai Armor", "mount": "3x Hidden Underside 14mm Elastic Strap Bridges", "builder": c003_h01_samurai_sode_shoulder_armor},
                {"id": "H02", "slug": "Oni_Crest_Geometric_Headband_Base", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "plate_group": "accent", "zone": "Forehead Headband / Horn Base", "mount": "3x Hidden Underside MW_66 Wig-Clip Bridges", "builder": c003_h02_oni_crest_headband_base},
                {"id": "H03", "slug": "Electric_Knot_Obi_Waist_Crest", "qty": 1, "hero": True, "curved": False, "symmetric": True, "plate_group": "accent", "zone": "Obi Sash Front Center", "mount": "Flush 32mm Brooch Pin Bay + Twin Ø8x2mm Magnet Pockets", "builder": c003_h03_electric_knot_obi_crest},
                {"id": "H04", "slug": "Origin_Curved_Haidate_Thigh_Plate", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "plate_group": "main", "zone": "Left & Right Thigh Guards", "mount": "2x Hidden Underside 14mm Elastic Strap Bridges", "builder": c003_h04_origin_curved_haidate_thigh_plate},
                {"id": "P01", "slug": "Inazuma_Diamond_Hairpin", "qty": 2, "curved": False, "symmetric": True, "plate_group": "accent", "zone": "Hair / Temple Accents", "mount": "Flush Z=0 Rear Hair-Clip Tunnel", "builder": c003_p01_inazuma_diamond_hairpin},
                {"id": "P02", "slug": "Katana_Obi_Belt_Hook", "qty": 2, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Waist Obi / Hip Cord", "mount": "Beveled 28mm Belt Pass-Through Slot + Scabbard Ring", "builder": c003_p02_katana_belt_hook},
                {"id": "P03", "slug": "Samurai_Forearm_Cuff_Guard", "qty": 2, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Left & Right Wrists", "mount": "Twin Flush Z=0 Recessed Sew-In Stitch Tunnels", "builder": c003_p03_samurai_cuff_guard},
                {"id": "P04", "slug": "Thunder_Obi_Cord_Buckle", "qty": 2, "curved": False, "symmetric": True, "plate_group": "accent", "zone": "Obi Rear Cord Straps", "mount": "Dual Beveled 22mm Strap Pass-Through Slots", "builder": c003_p04_thunder_obi_buckle},
            ],
            "flagged": [
                {
                    "name": "Tall Curved Crimson Oni Horns (Herrscher of Thunder)",
                    "print_qty": 2,
                    "ref_file": "01_raiden_mei_uwowo_gallery.jpg",
                    "crop_frac": (0.55, 0.00, 1.00, 0.45),
                    "reason": "Tall organic curved crimson demon horns flagged cleanly for manual organic sculpt (`H02` provides the rigid contoured headband and twin circular horn-mount bosses!).",
                }
            ],
        },
        {
            "code": "C004",
            "slug": "Bronya_Zaychik",
            "name": "Bronya Zaychik (Herrscher of Truth / Silverwing)",
            "palette": ["#5AC8E8", "#DCE2EE"],
            "notes": (
                "Canonical Herrscher of Truth & Silverwing cyber-baroque hardware kit: curved Project-Bunny visor/headset crest (`H01`), "
                "chamfered OpenCascade hexagonal Herrscher chest core-brooch (`H02`), curved armored cyber-boot shin shield (`H03`), "
                "plus custom hexagonal suit buckles, geometric cyber hairclips, and tactical jacket zip-pulls."
            ),
            "parts": [
                {"id": "H01", "slug": "Project_Bunny_Visor_Headset_Crest", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "plate_group": "main", "zone": "Crown / Headset Crest", "mount": "3x Hidden Underside MW_66 Wig-Clip Bridges", "builder": c004_h01_project_bunny_visor_crest},
                {"id": "H02", "slug": "Hexagonal_Herrscher_Chest_Core_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Bodice Chest Core", "mount": "Flush 32mm Brooch Pin Bay + Twin Ø8x2mm Magnet Pockets", "builder": c004_h02_hexagonal_herrscher_chest_core},
                {"id": "H03", "slug": "Armored_Cyber_Boot_Shin_Shield", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "plate_group": "accent", "zone": "Left & Right Cyber Boots", "mount": "2x Hidden Underside 14mm Elastic Strap Bridges", "builder": c004_h03_cyber_boot_shin_shield},
                {"id": "H04", "slug": "Truth_Back_Belt_Reactor_Crest", "qty": 1, "hero": True, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Rear Waist Stabilizer", "mount": "Flush 32mm Brooch Pin Bay + Twin Ø8x2mm Magnet Pockets", "builder": c004_h04_truth_back_belt_reactor_crest},
                {"id": "P01", "slug": "Hex_Suit_Strap_Buckle", "qty": 2, "curved": False, "symmetric": True, "plate_group": "accent", "zone": "Waist & Thigh Straps", "mount": "Dual Beveled 24mm Webbing Slots", "builder": c004_p01_hex_suit_buckle},
                {"id": "P02", "slug": "Geometric_Cyber_Hairclip", "qty": 2, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Twin-Tail Hair Clips", "mount": "Flush Z=0 Rear Hair-Clip Tunnel", "builder": c004_p02_geometric_cyber_hairclip},
                {"id": "P03", "slug": "Tactical_Suit_Zip_Pull", "qty": 4, "curved": False, "symmetric": True, "plate_group": "accent", "zone": "Jacket & Boot Zippers", "mount": "Reinforced Top Jump-Ring Eyelet (Bail Only)", "builder": c004_p03_tactical_suit_zip_pull},
                {"id": "P04", "slug": "Silverwing_Squad_Rank_Plaque", "qty": 2, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Shoulder / Collar Rank", "mount": "Flush Ø8x2mm Magnet Pocket + Twin Z=0 Stitch Tunnels", "builder": c004_p04_silverwing_rank_plaque},
            ],
            "flagged": [
                {
                    "name": "Project-Bunny Floating Mecha Cannon & Hover Thruster Rig",
                    "print_qty": 1,
                    "ref_file": "01_bronya_zaychik_direct_official_truth_splash.png",
                    "crop_frac": (0.00, 0.00, 1.00, 0.90),
                    "reason": "Oversized floating mecha exoskeleton cannon & thruster array exceeds wearable garment hardware scope.",
                }
            ],
        },
        {
            "code": "C005",
            "slug": "Seele_Vollerei",
            "name": "Seele Vollerei / Veliona (Stygian Nymph)",
            "palette": ["#B82038", "#E4E6EE"],
            "notes": (
                "Canonical Stygian Nymph (Saule & Veliona) gothic-baroque hardware kit: layered dual-aspect openwork butterfly hairpin pair (`H01`), "
                "baroque Stygian lace-frame & keyhole chest brooch (`H02`), curved adult-neck gothic choker clasp (`H03`), plus gothic corset chain links, "
                "diamond dress lacing eyelets, and butterfly-lance ribbon drop finials."
            ),
            "parts": [
                {"id": "H01", "slug": "Dual_Aspect_Gothic_Butterfly_Hairpin", "qty": 2, "hero": True, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Left & Right Hair Ornaments", "mount": "Flush Z=0 Hair-Clip Tunnel + Ø6x2mm Magnet Pocket", "builder": c005_h01_gothic_butterfly_hairpin},
                {"id": "H02", "slug": "Stygian_Lace_Keyhole_Chest_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": True, "plate_group": "accent", "zone": "Bodice / Waist Keyhole Center", "mount": "Flush 32mm Brooch Pin Bay + Twin Ø8x2mm Magnet Pockets", "builder": c005_h02_stygian_lace_keyhole_brooch},
                {"id": "H03", "slug": "Curved_Gothic_Choker_Clasp", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "plate_group": "accent", "zone": "Neck Choker Front", "mount": "2x Hidden Underside 12mm Ribbon Bridges", "builder": c005_h03_curved_gothic_choker_clasp},
                {"id": "H04", "slug": "Gothic_Butterfly_Wing_Corset_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": True, "plate_group": "accent", "zone": "Waist Corset Belt Center", "mount": "Pierced Wing Strap Bars + Flush 28mm Brooch Bay + Ø8x2mm Magnet Pocket", "builder": c005_h04_stygian_keyhole_belt_buckle},
                {"id": "P01", "slug": "Corset_Chain_Link_Clasp", "qty": 4, "curved": False, "symmetric": True, "plate_group": "accent", "zone": "Waist & Skirt Drape Chains", "mount": "Twin Closed End Jump-Ring Eyelets (Bail Only)", "builder": c005_p01_corset_chain_link_clasp},
                {"id": "P02", "slug": "Gothic_Diamond_Dress_Eyelet", "qty": 6, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Corset & Sleeve Lacing", "mount": "Twin Flush Z=0 Recessed Sew-In Stitch Tunnels", "builder": c005_p02_diamond_dress_eyelet},
                {"id": "P03", "slug": "Stygian_Ribbon_Drop_Finial", "qty": 4, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Skirt & Hair Ribbon Tails", "mount": "Reinforced Top Jump-Ring Eyelet (Bail Only)", "builder": c005_p03_stygian_ribbon_drop},
                {"id": "P04", "slug": "Veliona_Crimson_Collar_Brooch", "qty": 1, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Upper Collar Bow", "mount": "Flush 26mm Brooch Pin Bay", "builder": c005_p04_veliona_collar_brooch},
            ],
            "flagged": [],
        },
        {
            "code": "C006",
            "slug": "Fu_Hua",
            "name": "Fu Hua (Azure Empyrea / Herrscher of Sentience)",
            "palette": ["#D8B154", "#3B5EA8"],
            "notes": (
                "Canonical Azure Empyrea Shenzhou martial-scholar hardware kit: curved Shenzhou phoenix-feather scroll hair crown (`H01`), "
                "sculpted Tai Chi Yin-Yang cloud filigree hairpin (`H02`), carved octagonal jade waist medallion with 3-tassel spreader (`H03`), "
                "plus Tai Chi sleeve pins, Chinese cloud collar frogs (pankou), and fluted tassel bell drops."
            ),
            "parts": [
                {"id": "H01", "slug": "Shenzhou_Phoenix_Feather_Crown", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "plate_group": "main", "zone": "Topknot / Hair Crown", "mount": "3x Hidden Underside MW_66 Wig-Clip Bridges", "builder": c006_h01_shenzhou_phoenix_crown},
                {"id": "H02", "slug": "Yin_Yang_Cloud_Filigree_Hairpin", "qty": 1, "hero": True, "curved": False, "symmetric": False, "plate_group": "main", "zone": "Chignon Hairpin (Zan)", "mount": "Flush Ø8x2mm Magnet Pocket + Rear Hair-Clip Tunnel", "builder": c006_h02_yinyang_cloud_hairpin},
                {"id": "H03", "slug": "Octagonal_Jade_Waist_Medallion", "qty": 1, "hero": True, "curved": False, "symmetric": True, "plate_group": "accent", "zone": "Waist Sash Pendant (Yupei)", "mount": "Top Belt Bail + Flush 28mm Brooch Bay + Twin Ø8x2mm Magnet Pockets", "builder": c006_h03_octagonal_jade_waist_medallion},
                {"id": "H04", "slug": "Azure_Phoenix_Forearm_Bracer_Plaque", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "plate_group": "main", "zone": "Left & Right Forearm Guards", "mount": "2x Hidden Underside 14mm Elastic Strap Bridges", "builder": c006_h04_azure_phoenix_bracer_plaque},
                {"id": "P01", "slug": "Tai_Chi_Sleeve_Pin", "qty": 2, "curved": False, "symmetric": False, "plate_group": "accent", "zone": "Wide Sleeve Cuffs", "mount": "Flush Ø8x2mm Magnet Pocket + Z=0 Stitch Tunnel", "builder": c006_p01_taichi_sleeve_pin},
                {"id": "P02", "slug": "Cloud_Collar_Frog_Pankou", "qty": 4, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Robe Front & Collar Closure", "mount": "Twin Flush Z=0 Recessed Sew-In Stitch Tunnels", "builder": c006_p02_cloud_collar_frog},
                {"id": "P03", "slug": "Shenzhou_Tassel_Bell_Drop", "qty": 4, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Waist & Hair Tassel Tips", "mount": "Reinforced Top Jump-Ring Eyelet (Bail Only)", "builder": c006_p03_shenzhou_tassel_bell},
                {"id": "P04", "slug": "Shenzhou_Sash_Cloud_Buckle", "qty": 1, "curved": False, "symmetric": True, "plate_group": "accent", "zone": "Waist Sash Front", "mount": "Dual Beveled 28mm Sash Slots", "builder": c006_p04_shenzhou_sash_cloud_buckle},
            ],
            "flagged": [],
        },
        {
            "code": "C007",
            "slug": "Vita",
            "name": "Vita (Lone Planetfarer)",
            "palette": ["#D8B154", "#248C86"],
            "notes": (
                "Canonical Lone Planetfarer celestial peacock-baroque hardware kit: curved peacock-feather geometric shoulder ring-crest (`H01`), "
                "faceted mandorla peacock-eye chest filigree brooch (`H02`), layered horizontal Eye-of-Abyss waist clasp (`H03`), "
                "plus peacock feather drop earrings, octagonal celestial belt studs, and Planetfarer geometric hairpins."
            ),
            "parts": [
                {"id": "H01", "slug": "Peacock_Feather_Shoulder_Ring_Crest", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "plate_group": "main", "zone": "Shoulder Armor / Cape Crest", "mount": "2x Hidden Underside 14mm Elastic Strap Bridges", "builder": c007_h01_peacock_shoulder_ring_crest},
                {"id": "H02", "slug": "Faceted_Peacock_Eye_Chest_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": True, "plate_group": "accent", "zone": "Bodice Chest Center", "mount": "Flush 32mm Brooch Pin Bay + Twin Ø8x2mm Magnet Pockets", "builder": c007_h02_peacock_eye_chest_brooch},
                {"id": "H03", "slug": "Eye_Of_Abyss_Waist_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Waist Belt Center", "mount": "Dual Beveled 24mm Strap Slots + Center Ø8x2mm Magnet Pocket", "builder": c007_h03_eye_of_abyss_waist_clasp},
                {"id": "H04", "slug": "Curved_Peacock_Armlet_Crest", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "plate_group": "main", "zone": "Upper Arm Bracelet", "mount": "2x Hidden Underside 12mm Elastic Strap Bridges", "builder": c007_h04_curved_peacock_armlet_crest},
                {"id": "P01", "slug": "Peacock_Feather_Drop_Earring", "qty": 2, "curved": False, "symmetric": True, "plate_group": "accent", "zone": "Left & Right Ears", "mount": "Reinforced Top Ear-Wire Jump Ring (Earring)", "builder": c007_p01_peacock_feather_earring},
                {"id": "P02", "slug": "Celestial_Belt_Stud", "qty": 6, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Bodysuit & Hip Trim", "mount": "Flush Z=0 Recessed Sew-In Stitch Tunnel", "builder": c007_p02_celestial_belt_stud},
                {"id": "P03", "slug": "Planetfarer_Geometric_Hairpin", "qty": 2, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Side Hair Accents", "mount": "Flush Z=0 Rear Hair-Clip Tunnel", "builder": c007_p03_planetfarer_hairpin},
                {"id": "P04", "slug": "Abyssal_Collar_Clasp", "qty": 1, "curved": False, "symmetric": True, "plate_group": "accent", "zone": "Neckline / Choker Center", "mount": "Flush 28mm Brooch Pin Bay + Ø6x2mm Magnet Pocket", "builder": c007_p04_abyssal_collar_clasp},
            ],
            "flagged": [
                {
                    "name": "Giant Articulated Peacock-Tail Mecha Wing Fans",
                    "print_qty": 2,
                    "ref_file": "01_vita_uwowo_gallery.jpg",
                    "crop_frac": (0.35, 0.30, 1.00, 0.88),
                    "reason": "Oversized trailing back peacock wing-fan prop rig exceeds wearable garment hardware scope (`H01` provides the wearable curved shoulder peacock ring-crest).",
                }
            ],
        },
        {
            "code": "C008",
            "slug": "Songque",
            "name": "Songque (Jovial Deception: Shadowdimmer)",
            "palette": ["#DFB450", "#2A8F82"],
            "notes": (
                "Canonical Jovial Deception: Shadowdimmer Taoist-Oxia hardware kit: ornate fortune-coin & golden bell filigree hair ornaments (`H01`, pair), "
                "carved auspicious-cloud ruyi jade collar clasp (`H02`), octagonal Oxia Bagua eight-trigram waist medallion (`H03`), "
                "plus hollow ceremonial bell tassel drops, ancient square-hole fortune coin belt charms, and Verdure cloud sleeve clips."
            ),
            "parts": [
                {"id": "H01", "slug": "Fortune_Coin_Bell_Hair_Ornament", "qty": 2, "hero": True, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Twin Hair-Bun Ornaments", "mount": "Flush Z=0 Hair-Clip Tunnel + Lower Ø8x2mm Magnet Pocket", "builder": c008_h01_fortune_coin_bell_hair_ornament},
                {"id": "H02", "slug": "Auspicious_Cloud_Jade_Collar_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": True, "plate_group": "accent", "zone": "Collar / Neckline Torque", "mount": "Flush 32mm Brooch Pin Bay + Twin Ø8x2mm Magnet Pockets", "builder": c008_h02_auspicious_cloud_jade_collar_clasp},
                {"id": "H03", "slug": "Octagonal_Oxia_Bagua_Medallion", "qty": 1, "hero": True, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Waist Sash Center", "mount": "Top/Bottom Bails + Flush 28mm Brooch Bay + Twin Ø8x2mm Magnet Pockets", "builder": c008_h03_octagonal_oxia_bagua_medallion},
                {"id": "H04", "slug": "Oxia_Coin_And_Bell_Wrist_Bangle", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "plate_group": "main", "zone": "Left & Right Wrist Bangles", "mount": "2x Hidden Underside 12mm Elastic Strap Bridges", "builder": c008_h04_curved_oxia_fortune_cuff},
                {"id": "P01", "slug": "Hollow_Bell_Tassel_Drop", "qty": 4, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Hair & Sash Tassel Tips", "mount": "Reinforced Top Jump-Ring Eyelet (Bail Only)", "builder": c008_p01_hollow_bell_tassel_drop},
                {"id": "P02", "slug": "Fortune_Coin_Belt_Charm", "qty": 6, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Waist Chain & Hem", "mount": "Reinforced Top Jump-Ring Eyelet (Bail Only)", "builder": c008_p02_fortune_coin_belt_charm},
                {"id": "P03", "slug": "Verdure_Cloud_Sleeve_Clip", "qty": 2, "curved": False, "symmetric": True, "plate_group": "accent", "zone": "Sleeve Cuffs", "mount": "Flush Z=0 Rear Clip Tunnel", "builder": c008_p03_verdure_cloud_sleeve_clip},
                {"id": "P04", "slug": "Taoist_Ruyi_Sash_Buckle", "qty": 1, "curved": False, "symmetric": True, "plate_group": "accent", "zone": "Hip Sash Belt", "mount": "Dual Beveled 26mm Sash Slots", "builder": c008_p04_taoist_ruyi_sash_buckle},
            ],
            "flagged": [
                {
                    "name": "Trick Staff (Purge of Ten Faces) & Floating Shadow Frames",
                    "print_qty": 1,
                    "ref_file": "01_songque_direct_official_jovial_deceptio.jpg",
                    "crop_frac": (0.00, 0.00, 0.45, 0.90),
                    "reason": "Full-length Trick Staff weapon and floating translucent Shadow Frame mirror props fall outside wearable garment hardware scope.",
                }
            ],
        },
        {
            "code": "C009",
            "slug": "Otto_Apocalypse",
            "name": "Otto Apocalypse (Schicksal Overseer)",
            "palette": ["#D8B154", "#9E1F2A"],
            "notes": (
                "Canonical Schicksal Overseer imperial-baroque uniform kit: grand Schicksal baroque cross chest medallion (`H01`), "
                "gilded Overseer twin cloak clasps (`H02`, pair), curved architectural bullion shoulder epaulets (`H03`, pair), "
                "plus octagonal aristocratic cufflinks, double-breasted Overseer coat buttons, and an ornate crimson cravat pin."
            ),
            "parts": [
                {"id": "H01", "slug": "Schicksal_Baroque_Cross_Medallion", "qty": 1, "hero": True, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Chest / Sash Front", "mount": "Flush 32mm Brooch Pin Bay + Twin Ø8x2mm Magnet Pockets", "builder": c009_h01_schicksal_baroque_cross_medallion},
                {"id": "H02", "slug": "Gilded_Overseer_Cloak_Clasp", "qty": 2, "hero": True, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Left & Right Cape Collar", "mount": "Flush 28mm Brooch Pin Bay + Ø8x2mm Magnet Pocket + Chain Bail", "builder": c009_h02_overseer_cloak_clasp},
                {"id": "H03", "slug": "Architectural_Shoulder_Epaulet", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": False, "plate_group": "main", "zone": "Left & Right Shoulders", "mount": "2x Hidden Underside 14mm Strap Bridges", "builder": c009_h03_curved_architectural_epaulet},
                {"id": "H04", "slug": "Overseer_Imperial_Belt_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Overcoat Waist Belt", "mount": "Dual Beveled 30mm Belt Slots + Center Ø8x2mm Magnet Pocket", "builder": c009_h04_overseer_imperial_belt_buckle},
                {"id": "P01", "slug": "Aristocratic_Octagonal_Cufflink", "qty": 2, "curved": False, "symmetric": True, "plate_group": "accent", "zone": "Coat Sleeve Cuffs", "mount": "Flush Z=0 Recessed Sew-In Stitch Tunnel", "builder": c009_p01_aristocratic_cufflink},
                {"id": "P02", "slug": "Double_Breasted_Coat_Button", "qty": 10, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Double-Breasted Overcoat", "mount": "Flush Z=0 Recessed Sew-In Stitch Tunnel", "builder": c009_p02_overseer_coat_button},
                {"id": "P03", "slug": "Overseer_Cravat_Pin", "qty": 1, "curved": False, "symmetric": True, "plate_group": "accent", "zone": "Cravat / Tie Knot", "mount": "Flush Ø6x2mm Magnet Pocket + Z=0 Stitch Tunnel", "builder": c009_p03_overseer_cravat_pin},
                {"id": "P04", "slug": "Schicksal_Cape_Chain_Medallion", "qty": 2, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Cape Shoulder Chain Anchors", "mount": "Flush Ø8x2mm Magnet Pocket + Z=0 Stitch Tunnel", "builder": c009_p04_cape_chain_medallion_disc},
            ],
            "flagged": [],
        },
        {
            "code": "C010",
            "slug": "Su",
            "name": "Su (Flame-Chaser — Signet of Bodhi)",
            "palette": ["#D4AE56", "#3E8B6E"],
            "notes": (
                "Canonical Flame-Chaser Signet-of-Bodhi hardware kit: pierced lotus-leaf Bodhi cloak clasp (`H01`), "
                "sacred-geometry Seed-of-Sumeru lapel medallion (`H02`), ergonomic curved lotus-scroll forearm cuff (`H03`), "
                "plus carved meditation bead-clips, click-in Bodhi collar pins, lotus-bud waist cord finials, and spring collar clips."
            ),
            "parts": [
                {"id": "H01", "slug": "Pierced_Bodhi_Lotus_Cloak_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Shoulder Sash / Cloak Front", "mount": "Flush 32mm Brooch Pin Bay + Twin Ø8x2mm Magnet Pockets", "builder": c010_h01_bodhi_lotus_cloak_clasp},
                {"id": "H02", "slug": "Seed_Of_Sumeru_Lapel_Medallion", "qty": 1, "hero": True, "curved": False, "symmetric": True, "plate_group": "accent", "zone": "Chest Lapel Emblem", "mount": "Flush 28mm Brooch Pin Bay + Twin Ø8x2mm Magnet Pockets", "builder": c010_h02_seed_of_sumeru_lapel_medallion},
                {"id": "H03", "slug": "Curved_Lotus_Scroll_Forearm_Cuff", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "plate_group": "main", "zone": "Forearm / Wrist Cuff", "mount": "2x Hidden Underside 12mm Elastic Cord Bridges", "builder": c010_h03_curved_lotus_forearm_cuff},
                {"id": "H04", "slug": "Circular_Bodhi_Lotus_Medallion_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Waist Sash Belt Center", "mount": "4x Open Crescent Sash Pass-Throughs + Flush 28mm Brooch Bay + Ø8x2mm Magnet Pocket", "builder": c010_h04_bodhi_sash_belt_buckle},
                {"id": "P01", "slug": "Carved_Meditation_Bead_Clip", "qty": 4, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Sash & Harness Accents", "mount": "Flush Z=0 Recessed Sew-In Stitch Tunnel", "builder": c010_p01_meditation_bead_clip},
                {"id": "P02", "slug": "Bodhi_Geometric_Collar_Pin", "qty": 2, "curved": False, "symmetric": True, "plate_group": "accent", "zone": "Jacket Collar Points", "mount": "Hidden Click-In Collar Pinch Slot (Pairs w/ P04)", "builder": c010_p02_bodhi_collar_pin},
                {"id": "P03", "slug": "Lotus_Waist_Cord_Finial", "qty": 4, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Red Waist Cord Tails", "mount": "Reinforced Top Jump-Ring Eyelet (Bail Only)", "builder": c010_p03_waist_cord_finial},
                {"id": "P04", "slug": "Collar_Pinch_Clip_Utility", "qty": 2, "curved": False, "shared_utility": True, "infill_override": "100%", "plate_group": "accent", "zone": "Collar Pin Mount Clip", "mount": "Support-Free Spring U-Clip (Snaps into P02)", "builder": build_click_in_collar_pinch_clip},
            ],
            "flagged": [],
        },
    ]


# ===========================================================================
# 12. Main CLI Orchestrator
# ===========================================================================
def main() -> None:
    parser = argparse.ArgumentParser(description="Build MW_105 Honkai Impact 3rd (C001-C010)")
    parser.add_argument("--pull-refs", action="store_true", help="Pull/refresh canonical references before building")
    parser.add_argument("--pull-refs-only", action="store_true", help="Only pull canonical references and exit")
    parser.add_argument("--only", nargs="+", default=None, help="Subset of character codes, e.g. --only C001 C003")
    parser.add_argument("--no-blender", action="store_true", help="Skip Blender renders (debug only)")
    args = parser.parse_args()

    t_start = time.time()
    series_root = get_series_root(SERIES_CODE)
    queries = get_mw105_ref_queries()
    only_set = {c.upper() for c in args.only} if args.only else None

    if args.pull_refs or args.pull_refs_only:
        sel_q = [q for q in queries if (only_set is None or q.code.upper() in only_set)]
        proof_out = Path(tempfile.gettempdir()) / "mw105_hi3_refs_proof.png"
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
    dist = audit_series_distinctness(series_root)
    print(f"\n{'='*78}")
    print(f"[MW_105 SERIES INDEX] {idx_md}")
    print(
        f"[MW_105 DISTINCTNESS] passed={dist['passed']} | chars={dist['characters_scanned']} | "
        f"heroes={dist['heroes_scanned']} | duplicates={len(dist['duplicates'])}"
    )
    if not dist["passed"]:
        raise RuntimeError(f"MW_105 DISTINCTNESS FAILED: {dist['duplicates']}")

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
