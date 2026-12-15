#!/usr/bin/env python3
"""
MW_109 — Clair Obscur: Expedition 33 Complete 8-Character Main Cast (`C001`–`C008`)
===================================================================================
Museum-Grade Zero-Tripo Procedural 3D Cosplay Accessory Kits (`@CosplayDad3D`)

Characters:
  - C001 Maelle   (Expedition 33): Curved '33' baroque armband, cravat fleur clasp, rapier belt buckle
  - C002 Gustave  (Expedition 33): Curved prosthetic forearm cuff & wrist gear-collar, '33' lapel medallion
  - C003 Lune     (Expedition 33): Faceted Chroma-Dial astrolabe, curved arcane filigree cuff, botanical collar clasp
  - C004 Verso    (Expedition 33): Braided baroque frog-clasp pair, gilded scarf-ring brooch, double-prong belt buckle
  - C005 Sciel    (Expedition 33): Sun & Moon Tarot baroque belt plaques, curved celestial hairpin & '33' sash clasp
  - C006 Alicia   (Dessendre)    : Mannequin-fitted Porcelain Crack-Line Half-Mask (Rigged + Clean), lace cameo brooch, gothic shoulder clasp
  - C007 Clea     (Dessendre)    : Curved Belle Epoque shoulder epaulets, architectural collar torque clasp, waist shield buckle
  - C008 Renoir   (Dessendre)    : Sculpted cane-head heraldic crest medallion, grand gentleman's pocket-watch fob, overcoat collar frog clasp

Run:
  python scripts/mw109_expedition33_c001_c008.py
  python scripts/mw109_expedition33_c001_c008.py --only C001 C006
  python scripts/mw109_expedition33_c001_c008.py --pull-refs-only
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
    _beveled_polygon_prism,
    _ensure_ccw,
    _make_clean_underside_bridge,
    _offset_polygon_inward,
    _subdivide_polygon,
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
    _beveled_poly,
    _beveled_slot_cutter,
    _chamfered_box,
    _gear_polygon,
    _hex_bolt_boss,
    make_chamfered_faction_badge,
    make_pocket_watch_or_clock_dial,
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

SERIES_CODE = "MW_109"


# ===========================================================================
# 0. Canonical Reference Queries (`C001`–`C008`, Zero Alt-Skins)
# ===========================================================================
def get_mw109_ref_queries() -> list[CharacterRefQuery]:
    return [
        CharacterRefQuery(
            code="C001",
            slug="Maelle",
            name="Maelle (Expedition 33)",
            search_terms=["__direct_only_maelle__"],
            direct_urls=[
                ("ezcosplay_front", "https://cdn.ezcosplay.com/media/catalog/product/c/l/clair_obscur_expedition_33_maelle_cosplay_costume-01.jpg"),
                ("ezcosplay_angle", "https://cdn.ezcosplay.com/media/catalog/product/c/l/clair_obscur_expedition_33_maelle_cosplay_costume-02.jpg"),
                ("ezcosplay_back", "https://cdn.ezcosplay.com/media/catalog/product/c/l/clair_obscur_expedition_33_maelle_cosplay_costume-03.jpg"),
                ("ezcosplay_detail", "https://cdn.ezcosplay.com/media/catalog/product/c/l/clair_obscur_expedition_33_maelle_cosplay_costume-04.jpg"),
                ("procosplay_flatlay", "https://www.procosplay.com/images/thumbs/w_1_0177743_clair-obscur-expedition-33-maelle-cosplay-costume-c09532.jpeg"),
                ("ign_official", "https://oyster.ignimgs.com/mediawiki/apis.ign.com/clair-obscur-expedition-33/6/65/Maelle.png"),
            ],
        ),
        CharacterRefQuery(
            code="C002",
            slug="Gustave",
            name="Gustave (Expedition 33)",
            search_terms=["gustave"],
            extra_deny=["baguette", "cyril"],
        ),
        CharacterRefQuery(
            code="C003",
            slug="Lune",
            name="Lune (Expedition 33)",
            search_terms=["lune"],
            extra_deny=["black dress", "baguette"],
        ),
        CharacterRefQuery(
            code="C004",
            slug="Verso",
            name="Verso (Expedition 33)",
            search_terms=["verso"],
            extra_deny=["baguette"],
        ),
        CharacterRefQuery(
            code="C005",
            slug="Sciel",
            name="Sciel (Expedition 33)",
            search_terms=["sciel"],
            extra_deny=["black dress", "baguette"],
        ),
        CharacterRefQuery(
            code="C006",
            slug="Alicia",
            name="Alicia (Painted Dessendre)",
            search_terms=["__direct_only_alicia__"],
            direct_urls=[
                ("reynaud_official_masked", "https://cdna.artstation.com/p/assets/covers/images/087/531/944/large/reynaud-alan-reynaud-alan-alicia.jpg?1746028978"),
                ("dokidoki_porcelain_mask", "https://cdn.shopify.com/s/files/1/0224/7308/0904/files/sku_8c656925-4a4b-4c74-817f-ecfcfe514afb.jpg?v=1770813026"),
                ("dokidoki_front", "https://cdn.shopify.com/s/files/1/0224/7308/0904/files/2_a8449a4c-1329-4e78-b7ab-8a32e7a5ab03.jpg?v=1770807079"),
                ("dokidoki_detail", "https://cdn.shopify.com/s/files/1/0224/7308/0904/files/3_cb20cce2-25cb-4e6d-af6a-5e027d8a3199.jpg?v=1770807080"),
                ("dokidoki_full", "https://cdn.shopify.com/s/files/1/0224/7308/0904/files/1000_5f6bd140-c487-4e5c-8f0d-a537dba03d08.png?v=1770807080"),
                ("dokidoki_flatlay", "https://cdn.shopify.com/s/files/1/0224/7308/0904/files/03_00f4b710-128c-4b67-8760-0c0aea8b8502.jpg?v=1770813045"),
            ],
        ),
        CharacterRefQuery(
            code="C007",
            slug="Clea",
            name="Clea (Dessendre)",
            search_terms=["__direct_only_clea__"],
            direct_urls=[
                ("ezcosplay_front", "https://cdn.ezcosplay.com/media/catalog/product/c/l/clair_obscur_expedition_33_clea_cosplay_costume-1.jpg"),
                ("ezcosplay_side", "https://cdn.ezcosplay.com/media/catalog/product/c/l/clair_obscur_expedition_33_clea_cosplay_costume-2.jpg"),
                ("ezcosplay_back", "https://cdn.ezcosplay.com/media/catalog/product/c/l/clair_obscur_expedition_33_clea_cosplay_costume-3.jpg"),
                ("ezcosplay_detail", "https://cdn.ezcosplay.com/media/catalog/product/c/l/clair_obscur_expedition_33_clea_cosplay_costume-4.jpg"),
            ],
        ),
        CharacterRefQuery(
            code="C008",
            slug="Renoir",
            name="Renoir (Dessendre)",
            search_terms=["__direct_only_renoir__"],
            direct_urls=[
                ("reynaud_mirror_renoir", "https://cdnb.artstation.com/p/assets/covers/images/087/531/883/large/reynaud-alan-reynaud-alan-mirror-renoir.jpg?1746028858"),
                ("reynaud_real_renoir", "https://cdna.artstation.com/p/assets/covers/images/087/531/910/large/reynaud-alan-reynaud-alan-real-renoir.jpg?1746028916"),
                ("full_body_cane", "https://i.ytimg.com/vi/8jmrULwYdsQ/maxresdefault.jpg"),
                ("coat_collar_closeup", "https://i.ytimg.com/vi/cpuXUJMP-5o/maxresdefault.jpg"),
                ("ign_portrait", "https://oyster.ignimgs.com/mediawiki/apis.ign.com/clair-obscur-expedition-33/7/7f/Renoir.jpg"),
                ("ign_old_lumiere", "https://oyster.ignimgs.com/mediawiki/apis.ign.com/clair-obscur-expedition-33/0/05/E33RenoirOldLumiere.jpg"),
            ],
        ),
    ]


# ===========================================================================
# 1. Belle Epoque French Baroque Shared Goldsmithing Helpers
# ===========================================================================
def _ground(m: mf.Manifold, center_xy: bool = True) -> mf.Manifold:
    bb = m.bounding_box()
    tx = -0.5 * (bb[0] + bb[3]) if center_xy else 0.0
    ty = -0.5 * (bb[1] + bb[4]) if center_xy else 0.0
    return m.translate([tx, ty, -bb[2]])


def _offset_ribbon_from_centerline(
    ctr_pts: list[tuple[float, float]] | np.ndarray,
    half_widths: list[float] | np.ndarray,
) -> tuple[np.ndarray, np.ndarray]:
    """Compute smooth paired left/right boundary control points from a centerline + half-width schedule."""
    C = np.asarray(ctr_pts, dtype=np.float64)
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
        ln = max(float(np.hypot(t[0], t[1])), 1e-9)
        nx, ny = -t[1] / ln, t[0] / ln
        L_pts[i] = [C[i, 0] + W[i] * nx, C[i, 1] + W[i] * ny]
        R_pts[i] = [C[i, 0] - W[i] * nx, C[i, 1] - W[i] * ny]
    return L_pts, R_pts


def _sculpt_baroque_scroll(
    ctr_pts: list[tuple[float, float]] | np.ndarray,
    half_widths: list[float] | np.ndarray,
    z_foot: float = 2.0,
    z_peak: float = 6.2,
    z_base: float = -0.8,
    sharpness: float = 0.62,
    n_s: int = 56,
    n_u: int = 20,
    end_beads: tuple[float, float] | None = None,
    name: str = "baroque_scroll",
) -> mf.Manifold:
    """Build a C^2 cubic-spline baroque acanthus volute ribbon with optional domed terminal pearls."""
    L, R = _offset_ribbon_from_centerline(ctr_pts, half_widths)
    rib = build_sculpted_ribbon_mm(
        L,
        R,
        prof_baroque_keel(
            z_foot=z_foot,
            z_peak_fn=lambda s: z_foot + (z_peak - z_foot) * (0.68 + 0.32 * math.sin(s * math.pi)),
            sharpness=sharpness,
        ),
        n_s=n_s,
        n_u=n_u,
        z_base=z_base,
        min_tip_w_mm=1.2,
        name=name,
    )
    parts = [rib]
    if end_beads is not None:
        r0, r1 = end_beads
        C = np.asarray(ctr_pts, dtype=np.float64)
        if r0 > 0.2:
            parts.append(
                make_domed_bead_mm(
                    float(C[0, 0]), float(C[0, 1]), r0, r0,
                    z_base=z_base, z_foot=z_foot + 0.4, z_peak=z_peak + 0.35, n_ang=22, n_rad=7,
                )
            )
        if r1 > 0.2:
            parts.append(
                make_domed_bead_mm(
                    float(C[-1, 0]), float(C[-1, 1]), r1, r1,
                    z_base=z_base, z_foot=z_foot + 0.4, z_peak=z_peak + 0.35, n_ang=22, n_rad=7,
                )
            )
    return union_all(parts)


def _sculpt_fleur_de_lis(
    scale: float = 1.0,
    z_base: float = 0.0,
    z_foot: float = 2.2,
    z_peak: float = 7.4,
) -> mf.Manifold:
    """Authentic sculpted 3-petal French Belle Epoque Fleur-de-Lis built from C^2 acanthus blades."""
    s = float(scale)
    # Central lance petal (mirrored left/right around X=0)
    c_L = [
        (0.0, -10.0 * s),
        (-3.2 * s, -3.0 * s),
        (-5.2 * s, 6.5 * s),
        (-3.4 * s, 14.5 * s),
        (0.0, 22.0 * s),
    ]
    c_R = [(-x, y) for (x, y) in c_L]
    center_petal = build_sculpted_ribbon_mm(
        c_L,
        c_R,
        prof_baroque_keel(
            z_foot=z_foot,
            z_peak_fn=lambda t: z_foot + (z_peak - z_foot) * (0.65 + 0.35 * math.sin(t * math.pi)),
            sharpness=0.72,
        ),
        n_s=48,
        n_u=20,
        z_base=z_base - 0.5,
        min_tip_w_mm=1.2,
        name="fleur_center",
    )

    # Sweeping right side acanthus petal curving out & curling downward
    side_ctr = [
        (1.6 * s, -4.5 * s),
        (5.5 * s, 2.0 * s),
        (11.8 * s, 8.8 * s),
        (16.2 * s, 5.2 * s),
        (14.0 * s, -1.8 * s),
        (9.6 * s, -3.0 * s),
    ]
    side_w = [2.6 * s, 3.6 * s, 3.4 * s, 2.6 * s, 1.8 * s, 1.2 * s]
    side_L, side_R = _offset_ribbon_from_centerline(side_ctr, side_w)
    side_petal = build_sculpted_ribbon_mm(
        side_L,
        side_R,
        prof_acanthus_blade(
            z_foot_L=z_foot,
            z_foot_R=z_foot,
            z_peak_fn=lambda t: z_foot + (z_peak - 0.7 - z_foot) * (0.72 + 0.28 * math.sin(t * math.pi)),
            ridge_u=0.45,
        ),
        n_s=48,
        n_u=18,
        z_base=z_base - 0.5,
        min_tip_w_mm=1.1,
        name="fleur_side",
    )
    side_pearl = make_domed_bead_mm(
        9.6 * s, -3.0 * s, 2.0 * s, 2.0 * s,
        z_base=z_base - 0.4, z_foot=z_foot + 0.2, z_peak=z_peak - 0.5, n_ang=18, n_rad=6,
    )

    # Lower root tail petal (mirrored)
    tail_ctr = [
        (1.8 * s, -6.0 * s),
        (6.4 * s, -10.8 * s),
        (10.2 * s, -14.0 * s),
    ]
    tail_w = [2.4 * s, 2.2 * s, 1.1 * s]
    tail_r = _sculpt_baroque_scroll(
        tail_ctr, tail_w, z_foot=z_foot, z_peak=z_peak - 1.0, z_base=z_base - 0.4,
        n_s=28, n_u=14, end_beads=(0.0, 1.5 * s), name="fleur_tail",
    )

    # Horizontal waist tie collar bar
    collar = _chamfered_box(
        17.5 * s, 4.4 * s, (z_peak - z_base) * 0.92,
        bevel=0.85 * min(s, 1.2), cx=0.0, cy=-5.2 * s, z0=z_base,
    )
    collar_gem = make_faceted_diamond_gem_mm(
        0.0, -5.2 * s, 2.4 * s, 3.0 * s,
        z_base=z_foot, z_girdle=z_peak - 0.6, z_apex=z_peak + 1.0,
    )
    return union_all([center_petal, mirror_x_union(side_petal + side_pearl + tail_r), collar, collar_gem])


def _extruded_expedition_33(
    font_size: float = 20.0,
    z_base: float = 3.2,
    z_top: float = 6.2,
    max_w: float | None = None,
    max_h: float | None = None,
) -> mf.Manifold:
    """Crisp bold Expedition '33' extruded via build123d and welded to watertight manifold."""
    ex_h = max(0.8, float(z_top) - float(z_base))
    txt_shape = bd.extrude(
        bd.Text("33", font_size=float(font_size), font_style=bd.FontStyle.BOLD, align=(bd.Align.CENTER, bd.Align.CENTER)),
        ex_h,
    )
    m = build123d_to_manifold(txt_shape, tolerance=0.04, angular_tolerance=0.14, name="expedition_33_text")
    bb = m.bounding_box()
    tw, th = bb[3] - bb[0], bb[4] - bb[1]
    m = m.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])
    sc = 1.0
    if max_w is not None and tw > max_w:
        sc = min(sc, max_w / tw)
    if max_h is not None and th > max_h:
        sc = min(sc, max_h / th)
    if sc < 1.0:
        m = m.scale([sc, sc, 1.0])
    return m.translate([0.0, 0.0, float(z_base)])


def _scalloped_oval_points(rx: float, ry: float, n_lobes: int = 16, amp: float = 0.045, n_pts: int = 96) -> np.ndarray:
    ang = np.linspace(0.0, 2.0 * math.pi, n_pts, endpoint=False)
    mod = 1.0 + amp * np.cos(n_lobes * ang)
    return _ensure_ccw(np.column_stack([rx * mod * np.cos(ang), ry * mod * np.sin(ang)]))


def _make_baroque_coat_button(
    dia_mm: float = 22.0,
    motif: str = "fleur",
    z_thick: float = 5.4,
) -> mf.Manifold:
    """
    Museum-grade domed Belle Epoque coat button resting dead-flat on Z=0 with a genuine
    recessed Z=0 sew-in stitch-bar tunnel (sews onto any coat like a shank button, 0 supports!).
    """
    R = 0.5 * float(dia_mm)
    Z = max(4.8, float(z_thick))
    z_rim = Z - 1.15
    z_bay = Z - 1.75  # >= 3.05 mm solid floor above Z=0 so stitch tunnel (max Z=2.65mm) never pokes through!

    # Turned stepped circular baroque button cup
    prof = np.array([
        [0.0, 0.0],
        [R - 0.45, 0.0],
        [R, 0.55],
        [R, z_rim - 0.55],
        [R - 0.85, Z - 0.25],
        [0.78 * R, Z - 0.25],
        [0.72 * R, z_bay],
        [0.0, z_bay],
    ], dtype=np.float64)
    cup = mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(prof)]), circular_segments=48)
    parts: list[mf.Manifold] = [cup]

    # Decorative 12-bead rim pearl border
    n_beads = 12 if dia_mm >= 19.0 else 8
    r_bead = 0.075 * dia_mm
    for k in range(n_beads):
        a = k * (2.0 * math.pi / n_beads)
        parts.append(
            make_domed_bead_mm(
                0.86 * R * math.cos(a), 0.86 * R * math.sin(a), r_bead * 0.65, r_bead * 0.65,
                z_base=z_bay, z_foot=Z - 0.5, z_peak=Z + 0.35, n_ang=14, n_rad=5,
            )
        )

    mt = motif.lower().strip()
    if mt == "fleur":
        parts.append(_sculpt_fleur_de_lis(scale=R / 25.0, z_base=z_bay - 0.3, z_foot=z_bay + 0.2, z_peak=Z + 0.75))
    elif mt == "gear":
        gp = _gear_polygon(10, 0.44 * R, 0.64 * R, tooth_frac=0.45)
        g = _beveled_poly(gp, z_thick=(Z + 0.45) - (z_bay - 0.3), bevel=0.35, z_base=z_bay - 0.3, bot_bevel=0.0, name="btn_gear")
        hub = make_domed_bead_mm(0.0, 0.0, 0.26 * R, 0.26 * R, z_base=z_bay - 0.2, z_foot=Z - 0.1, z_peak=Z + 0.9, n_ang=18, n_rad=6)
        parts.extend([g, hub])
    elif mt == "braid":
        # Crossed baroque rosette + 4 mini cardinal beads
        parts.append(make_orthogonal_4pt_star_mm(0.0, 0.0, 0.60 * R, 0.60 * R, 0.60 * R, 0.20 * R, 0.20 * R, z_base=z_bay - 0.3, z_skirt=z_bay + 0.3, z_valley=Z - 0.2, z_apex=Z + 0.85, rot_deg=45.0))
        parts.append(make_domed_bead_mm(0.0, 0.0, 0.22 * R, 0.22 * R, z_base=z_bay - 0.2, z_foot=Z, z_peak=Z + 0.95, n_ang=18, n_rad=6))
    elif mt == "sun":
        parts.append(make_radial_star_mm(0.0, 0.0, 8, 0.64 * R, 0.46 * R, 0.28 * R, z_base=z_bay - 0.3, z_skirt=z_bay + 0.3, z_valley=Z - 0.2, z_apex=Z + 0.85))
        parts.append(make_domed_bead_mm(0.0, 0.0, 0.24 * R, 0.24 * R, z_base=z_bay - 0.2, z_foot=Z, z_peak=Z + 1.0, n_ang=18, n_rad=6))
    elif mt == "pearl":
        parts.append(make_domed_bead_mm(0.0, 0.0, 0.56 * R, 0.56 * R, z_base=z_bay - 0.3, z_foot=Z - 0.3, z_peak=Z + 1.45, n_ang=28, n_rad=10))
    elif mt == "rosette":
        parts.append(make_radial_star_mm(0.0, 0.0, 4, 0.62 * R, 0.62 * R, 0.24 * R, z_base=z_bay - 0.3, z_skirt=z_bay + 0.3, z_valley=Z - 0.2, z_apex=Z + 0.80))
        parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 0.26 * R, 0.26 * R, z_base=z_bay, z_girdle=Z + 0.1, z_apex=Z + 1.05))
    elif mt == "diamond":
        parts.append(make_beveled_diamond_bezel_mm(0.0, 0.0, 0.62 * R, 0.62 * R, 0.44 * R, 0.44 * R, 0.24 * R, 0.24 * R, z_base=z_bay - 0.3, z_skirt=z_bay + 0.2, z_ridge=Z + 0.35, z_groove=z_bay + 0.5))
        parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 0.25 * R, 0.25 * R, z_base=z_bay, z_girdle=Z + 0.15, z_apex=Z + 1.15))
    else:  # crest (Renoir patriarch cross-star)
        parts.append(make_radial_star_mm(0.0, 0.0, 8, 0.64 * R, 0.52 * R, 0.30 * R, z_base=z_bay - 0.3, z_skirt=z_bay + 0.3, z_valley=Z - 0.1, z_apex=Z + 0.75))
        parts.append(make_orthogonal_4pt_star_mm(0.0, 0.0, 0.56 * R, 0.56 * R, 0.56 * R, 0.16 * R, 0.16 * R, z_base=z_bay - 0.2, z_skirt=Z - 0.1, z_valley=Z + 0.25, z_apex=Z + 1.15))

    btn = clip_flat_back(union_all(parts), z_min=0.0)
    # Recessed zero-support flush Z=0 stitch-bar tunnel
    span_bar = min(3.2, 0.18 * dia_mm)
    p_len = min(2.4, 0.13 * dia_mm)
    btn = apply_recessed_stitch_tunnel(
        btn, cx=0.0, cy=0.0,
        bar_width=span_bar, bar_thick=1.15, tunnel_w=2.3, tunnel_h=1.35, pocket_len=p_len, axis="x",
    )
    return _ground(btn)


def _wrap_curved_with_clean_bridges(
    m_flat: mf.Manifold,
    r_horiz: float,
    r_vert: float | None,
    bridges: list[tuple[float, float, float, float, float, str]],
    base_embed: float = 1.45,
    max_edge_mm: float = 2.0,
) -> mf.Manifold:
    """Attach clean pre-slotted underside bridges (zero front breakthrough) and wrap ergonomically onto limb/shoulder/head."""
    br_solids = [
        _make_clean_underside_bridge(cx, cy, tw, th, ln, ax, base_embed=base_embed)
        for (cx, cy, tw, th, ln, ax) in bridges
    ]
    combined = union_all([m_flat] + br_solids)
    return apply_mw99_dome_wrap(combined, r_horiz=r_horiz, r_vert=r_vert, bridges=None, max_edge_mm=max_edge_mm)


def _make_baroque_strap_buckle(
    w_mm: float,
    h_mm: float,
    strap_w_mm: float,
    z_thick: float = 6.2,
    double_prong: bool = False,
    ornate_ears: bool = True,
) -> mf.Manifold:
    """Belle Epoque ornate baroque leather strap buckle with beveled strap slots & rivets."""
    hw, hh = 0.5 * w_mm, 0.5 * h_mm
    Z = float(z_thick)
    # Chamfered octagonal-curved baroque frame silhouette
    pts = _subdivide_polygon(np.array([
        [-0.78 * hw, -hh], [0.78 * hw, -hh], [hw, -0.66 * hh], [hw, 0.66 * hh],
        [0.78 * hw, hh], [-0.78 * hw, hh], [-hw, 0.66 * hh], [-hw, -0.66 * hh],
    ], dtype=np.float64), max_edge=4.0)
    frame = _beveled_poly(pts, z_thick=Z, bevel=1.35, bot_bevel=0.35, name="baroque_buckle_frame")
    parts = [frame]

    if ornate_ears:
        # Sweeping baroque corner bolster scrolls on left & right rails
        ear_ctr = [
            (0.84 * hw, -0.62 * hh),
            (1.06 * hw, -0.32 * hh),
            (1.10 * hw, 0.0),
            (1.06 * hw, 0.32 * hh),
            (0.84 * hw, 0.62 * hh),
        ]
        ear_w = [2.6, 3.6, 4.2, 3.6, 2.6]
        ear_r = _sculpt_baroque_scroll(ear_ctr, ear_w, z_foot=2.0, z_peak=Z + 0.75, z_base=-0.5, n_s=44, n_u=16, name="buckle_ear")
        parts.append(mirror_x_union(ear_r))

    # Top & bottom center crest beads/rivets
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            parts.append(make_domed_bead_mm(sx * 0.72 * hw, sy * 0.76 * hh, 2.1, 2.1, z_base=0.5, z_foot=Z - 0.5, z_peak=Z + 0.85, n_ang=16, n_rad=6))
    parts.append(make_faceted_diamond_gem_mm(0.0, 0.82 * hh, 3.2, 2.4, z_base=1.0, z_girdle=Z - 0.2, z_apex=Z + 1.15))
    parts.append(make_faceted_diamond_gem_mm(0.0, -0.82 * hh, 3.2, 2.4, z_base=1.0, z_girdle=Z - 0.2, z_apex=Z + 1.15))

    # Dual beveled leather strap pass-through slots flanking center bar
    bar_hw = 4.6 if double_prong else 3.8
    slot_w = max(5.2, 0.5 * (w_mm - 2.0 * bar_hw - 16.0))
    slot_cx = bar_hw + 0.5 * slot_w
    s_r = _beveled_slot_cutter(slot_w, strap_w_mm + 1.6, 0.0, Z, flare=0.85, cx=slot_cx, cy=0.0)
    s_l = _beveled_slot_cutter(slot_w, strap_w_mm + 1.6, 0.0, Z, flare=0.85, cx=-slot_cx, cy=0.0)

    body = union_all(parts) - (s_r + s_l)

    # Integral decorative beveled tongue prong(s) bridging from center bar across right slot
    if double_prong:
        for py in (-0.23 * strap_w_mm, 0.23 * strap_w_mm):
            prong = _chamfered_box(slot_w + 8.0, 3.4, 2.8, bevel=0.55, cx=slot_cx + 0.5, cy=py, z0=Z - 2.6)
            body = body + prong
        # Fluted center roller rib
        roller = _chamfered_box(5.6, strap_w_mm + 5.0, Z + 0.8, bevel=1.1, cx=0.0, cy=0.0, z0=0.0)
        body = body + roller
    else:
        prong = _chamfered_box(slot_w + 7.0, 3.6, 2.6, bevel=0.55, cx=slot_cx + 0.5, cy=0.0, z0=Z - 2.4)
        body = body + prong

    return _ground(clip_flat_back(body, z_min=0.0))


# ===========================================================================
# 2. C001 — MAELLE (Expedition 33)
# ===========================================================================
def c001_h01_expedition_33_armband() -> mf.Manifold:
    """Curved arm-contoured Expedition '33' Belle Epoque baroque armband plaque."""
    W, H, Z = 76.0, 56.0, 5.4
    z_bay = 3.8

    # Scalloped Belle Epoque baroque cartouche plaque
    outer = _scalloped_oval_points(0.5 * W, 0.5 * H, n_lobes=12, amp=0.04, n_pts=96)
    plaque = _beveled_poly(outer, z_thick=Z, bevel=1.4, bot_bevel=0.35, name="maelle_arm_plaque")
    inner_cut = _beveled_poly(outer * 0.77, z_thick=3.0, bevel=0.55, z_base=z_bay, bot_bevel=0.0, name="maelle_arm_bay")
    body = plaque - inner_cut

    # Raised concave-fluted inner oval bezel ring
    ang = np.linspace(0.0, 2.0 * math.pi, 72, endpoint=False)
    r_in = np.column_stack([0.74 * 0.5 * W * np.cos(ang), 0.74 * 0.5 * H * np.sin(ang)])
    r_out = np.column_stack([0.85 * 0.5 * W * np.cos(ang), 0.85 * 0.5 * H * np.sin(ang)])
    bezel_ring = build_closed_ring_ribbon_mm(
        r_in, r_out,
        prof_concave_fluted_band(z_foot=z_bay - 0.2, z_rim_in=Z + 0.4, z_rim_out=Z + 0.5, z_floor=Z - 0.35),
        n_u=22, z_base=z_bay - 0.6, name="maelle_arm_ring",
    )

    # Sweeping baroque acanthus side wings (mirrored L/R) extending horizontally around the arm
    wing_u_ctr = [(28.0, 12.0), (38.0, 15.5), (46.5, 11.5), (51.0, 4.5), (46.0, 1.5)]
    wing_u_w = [3.2, 3.6, 2.9, 2.1, 1.3]
    wing_l_ctr = [(28.0, -12.0), (38.0, -15.5), (46.5, -11.5), (51.0, -4.5), (46.0, -1.5)]
    wing_r = (
        _sculpt_baroque_scroll(wing_u_ctr, wing_u_w, z_foot=2.0, z_peak=Z + 0.6, end_beads=(0.0, 2.0))
        + _sculpt_baroque_scroll(wing_l_ctr, wing_u_w, z_foot=2.0, z_peak=Z + 0.6, end_beads=(0.0, 2.0))
        + _chamfered_box(16.0, 18.0, 3.8, bevel=0.7, cx=38.0, cy=0.0, z0=0.0)
        + make_faceted_diamond_gem_mm(41.0, 0.0, 4.2, 6.0, z_base=2.2, z_girdle=4.6, z_apex=6.8)
    )

    # Top & bottom mini French Fleur finials
    fleur_top = _sculpt_fleur_de_lis(scale=0.42, z_base=0.0, z_foot=2.0, z_peak=Z + 0.7).translate([0.0, 0.5 * H + 3.5, 0.0])
    fleur_bot = _sculpt_fleur_de_lis(scale=0.38, z_base=0.0, z_foot=2.0, z_peak=Z + 0.5).rotate([0.0, 0.0, 180.0]).translate([0.0, -(0.5 * H + 3.0), 0.0])

    # Extruded bold "33" centered in recessed bay!
    num_33 = _extruded_expedition_33(font_size=23.0, z_base=z_bay - 0.35, z_top=Z + 1.05, max_w=42.0, max_h=28.0)

    # 12 domed gilt pearl studs around cartouche lip
    beads = [
        make_domed_bead_mm(
            0.91 * 0.5 * W * math.cos(k * math.pi / 6.0),
            0.91 * 0.5 * H * math.sin(k * math.pi / 6.0),
            1.7, 1.7, z_base=2.0, z_foot=Z - 0.4, z_peak=Z + 0.8, n_ang=16, n_rad=5,
        )
        for k in range(12)
    ]

    flat = clip_flat_back_mm(union_all([body, bezel_ring, mirror_x_union(wing_r), fleur_top, fleur_bot, num_33] + beads))
    # Wrap ergonomically around adult bicep/upper-arm (r_horiz = 48 mm) with 2 hidden underside elastic bridges!
    bridges = [
        (-34.0, 0.0, 14.0, 2.8, 10.5, "x"),
        (34.0, 0.0, 14.0, 2.8, 10.5, "x"),
    ]
    return _wrap_curved_with_clean_bridges(flat, r_horiz=48.0, r_vert=None, bridges=bridges, base_embed=1.45, max_edge_mm=2.0)


def c001_h02_cravat_fleur_clasp() -> mf.Manifold:
    """Gilded Belle Epoque French cravat/collar fleur-de-lis brooch clasp."""
    Z = 6.2
    # Scalloped diamond-oval baroque backing cartouche
    ang = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
    rx = 26.0 * (1.0 + 0.06 * np.cos(8.0 * ang))
    ry = 30.0 * (1.0 + 0.06 * np.cos(8.0 * ang))
    cart_pts = _ensure_ccw(np.column_stack([rx * np.cos(ang), ry * np.sin(ang)]))
    base = _beveled_poly(cart_pts, z_thick=4.6, bevel=1.2, bot_bevel=0.3, name="maelle_cravat_base")

    # Proud full-scale sculpted 3-petal Fleur-de-Lis rising cleanly from cartouche
    fleur = _sculpt_fleur_de_lis(scale=1.35, z_base=0.0, z_foot=3.2, z_peak=Z + 2.2).translate([0.0, 6.0, 0.0])

    # Twin sweeping lower cravat ribbon scrolls curving downward gracefully
    rib_ctr = [(4.0, -10.0), (14.0, -16.0), (20.5, -26.5), (15.5, -36.5), (8.0, -34.0)]
    rib_w = [3.4, 3.8, 3.2, 2.2, 1.3]
    tail_r = _sculpt_baroque_scroll(rib_ctr, rib_w, z_foot=2.2, z_peak=Z + 0.4, end_beads=(0.0, 2.2), name="cravat_tail")

    # Central deep V-groove faceted kite jewel bezel at cravat knot
    bez = make_beveled_diamond_bezel_mm(0.0, -2.0, 10.2, 13.5, 7.6, 10.2, 4.8, 6.8, z_base=0.0, z_skirt=3.4, z_ridge=Z + 1.8, z_groove=4.6)
    gem = make_faceted_diamond_gem_mm(0.0, -2.0, 4.7, 6.6, z_base=3.4, z_girdle=6.2, z_apex=Z + 3.4)

    # Lower teardrop jewel pendant anchor
    drop = make_faceted_diamond_gem_mm(0.0, -28.0, 5.2, 9.5, z_base=0.0, z_girdle=3.4, z_apex=Z + 0.8)
    drop_bar = _beveled_bar_2d((0.0, -12.0), (0.0, -22.0), width=4.6, z_thick=4.2, bevel=0.7)

    # Accent pearl border on side curls
    pearls = union_all([
        make_domed_bead_mm(22.0, 2.0, 2.3, 2.3, z_base=0.5, z_foot=3.2, z_peak=5.8, n_ang=18, n_rad=6),
        make_domed_bead_mm(18.0, 14.0, 2.0, 2.0, z_base=0.5, z_foot=3.2, z_peak=5.6, n_ang=18, n_rad=6),
    ])

    solid = clip_flat_back(union_all([base, fleur, mirror_x_union(tail_r + pearls), bez, gem, drop, drop_bar]), z_min=0.0)
    solid = apply_brooch_pin_channel(solid, cx=0.0, cy=0.0, length=26.0, width=5.4, depth=1.65)
    solid = apply_magnet_pocket(solid, cx=0.0, cy=0.0, dia=8.2, depth=1.95)
    return _ground(solid)


def c001_h03_rapier_belt_buckle() -> mf.Manifold:
    """Ornate fencer's Belle Epoque rapier-belt filigree buckle."""
    W, H, Z = 86.0, 48.0, 6.4
    hw, hh = 0.5 * W, 0.5 * H
    # Sweeping oval-baroque pierced concave-fluted outer frame
    ang = np.linspace(0.0, 2.0 * math.pi, 80, endpoint=False)
    o_pts = np.column_stack([hw * np.cos(ang), hh * np.sin(ang)])
    i_pts = np.column_stack([(hw - 8.2) * np.cos(ang), (hh - 7.8) * np.sin(ang)])
    ring = build_closed_ring_ribbon_mm(
        i_pts, o_pts,
        prof_concave_fluted_band(z_foot=2.4, z_rim_in=Z, z_rim_out=Z + 0.4, z_floor=Z - 1.2),
        n_u=24, z_base=-0.5, name="rapier_buckle_ring",
    )

    # Crossed rapier-guard acanthus S-scrolls framing top & bottom arches (mirrored L/R)
    sc_u = [(6.0, hh - 2.0), (20.0, hh + 3.5), (34.0, hh - 1.0), (hw + 2.0, 8.0), (hw - 2.0, 0.0)]
    sc_w = [2.6, 3.2, 2.8, 2.4, 2.0]
    sc_l = [(x, -y) for (x, y) in sc_u]
    scrolls_r = (
        _sculpt_baroque_scroll(sc_u, sc_w, z_foot=2.0, z_peak=Z + 0.9, n_s=44, n_u=16, end_beads=(1.8, 0.0))
        + _sculpt_baroque_scroll(sc_l, sc_w, z_foot=2.0, z_peak=Z + 0.9, n_s=44, n_u=16, end_beads=(1.8, 0.0))
    )

    # Central vertical bar + horizontal rapier hilt crossbar + faceted centerpiece jewel!
    v_bar = _chamfered_box(8.5, H - 4.0, Z, bevel=1.2, cx=0.0, cy=0.0, z0=0.0)
    h_prong = _chamfered_box(hw - 4.0, 4.2, 3.2, bevel=0.65, cx=0.45 * hw, cy=0.0, z0=Z - 3.0)
    h_left = _chamfered_box(hw - 4.0, 3.4, 2.6, bevel=0.55, cx=-0.45 * hw, cy=0.0, z0=0.0)
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 9.5, 12.5, 7.0, 9.2, 4.4, 5.8, z_base=0.0, z_skirt=3.2, z_ridge=Z + 1.5, z_groove=4.6)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.3, 5.6, z_base=3.0, z_girdle=6.2, z_apex=Z + 3.2)

    # Side belt-loop keepers with beveled 26mm strap slots on rear ends
    keeper_r = _chamfered_box(12.0, 34.0, Z - 0.6, bevel=1.0, cx=hw + 3.0, cy=0.0, z0=0.0)
    slot_r = _beveled_slot_cutter(4.8, 26.5, 0.0, Z, flare=0.75, cx=hw + 3.5, cy=0.0)
    solid = clip_flat_back(union_all([ring, mirror_x_union(scrolls_r + keeper_r), v_bar, h_prong, h_left, bez, gem]) - mirror_x_union(slot_r), z_min=0.0)
    return _ground(solid)


def c001_p01_coat_button() -> mf.Manifold:
    return _make_baroque_coat_button(dia_mm=22.0, motif="fleur", z_thick=5.4)


def c001_p02_collar_pin() -> mf.Manifold:
    """Baroque diamond collar lapel pin with rear magnet pocket + click-in collar clip slot."""
    W, H, Z = 30.0, 42.0, 5.4
    pts = np.array([[0.0, 0.5 * H], [-0.5 * W, 0.0], [0.0, -0.5 * H], [0.5 * W, 0.0]], dtype=np.float64)
    base = _beveled_poly(_subdivide_polygon(pts, max_edge=3.0), z_thick=Z, bevel=1.2, bot_bevel=0.3, name="maelle_cpin_base")
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 9.0, 12.8, 6.4, 9.2, 3.8, 5.4, z_base=1.5, z_skirt=3.8, z_ridge=Z + 1.2, z_groove=4.4)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 3.7, 5.3, z_base=3.0, z_girdle=5.6, z_apex=Z + 2.5)
    sc = _sculpt_baroque_scroll([(7.5, 10.0), (13.0, 3.5), (13.0, -3.5), (7.5, -10.0)], [1.7, 2.1, 2.1, 1.7], z_foot=2.2, z_peak=Z + 0.6, n_s=28, n_u=14, end_beads=(1.4, 1.4))
    pin = clip_flat_back(union_all([base, bez, gem, mirror_x_union(sc)]), z_min=0.0)
    pin = apply_click_in_clip_slot(pin, cx=0.0, cy=-1.5, tang_w=5.4, tang_h=2.1, slot_depth_y=10.0, z_floor=1.2, open_dir="+y")
    pin = apply_magnet_pocket(pin, cx=0.0, cy=-7.5, dia=6.2, depth=1.9)
    return _ground(pin)


def c001_p03_baroque_hair_clip() -> mf.Manifold:
    """Curved Belle Epoque scrolled ribbon hair clip with rear MW_66 clip tunnel bridge."""
    W, H, Z = 68.0, 26.0, 5.0
    bar_pts = _subdivide_polygon(np.array([
        [-0.46 * W, -6.5], [0.46 * W, -6.5], [0.50 * W, 0.0],
        [0.46 * W, 6.5], [-0.46 * W, 6.5], [-0.50 * W, 0.0],
    ], dtype=np.float64), max_edge=3.0)
    core = _beveled_poly(bar_pts, z_thick=4.2, bevel=0.95, bot_bevel=0.25, name="maelle_hair_core")
    sc_u = [(6.0, 5.0), (18.0, 11.0), (29.0, 8.0), (33.0, 2.0)]
    sc_l = [(6.0, -5.0), (18.0, -11.0), (29.0, -8.0), (33.0, -2.0)]
    sc_r = (
        _sculpt_baroque_scroll(sc_u, [2.2, 2.6, 2.2, 1.4], z_foot=1.8, z_peak=Z + 0.5, n_s=32, n_u=14, end_beads=(0.0, 1.7))
        + _sculpt_baroque_scroll(sc_l, [2.2, 2.6, 2.2, 1.4], z_foot=1.8, z_peak=Z + 0.5, n_s=32, n_u=14, end_beads=(0.0, 1.7))
    )
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 9.0, 11.5, 11.5, 3.2, 3.2, z_base=0.0, z_skirt=2.4, z_valley=4.6, z_apex=Z + 2.2)
    flat = clip_flat_back_mm(union_all([core, mirror_x_union(sc_r), star]))
    return _wrap_curved_with_clean_bridges(flat, r_horiz=82.0, r_vert=135.0, bridges=[(0.0, 0.0, 10.4, 2.6, 9.5, "y")], base_embed=1.4, max_edge_mm=2.0)


# ===========================================================================
# 3. C002 — GUSTAVE (Expedition 33)
# ===========================================================================
def c002_h01_prosthetic_forearm_cuff() -> mf.Manifold:
    """Curved modular mechanical prosthetic forearm armor cuff with exposed clockwork gear & hydraulic rods."""
    # Tapered forearm plate: wider near elbow (+Y: 118 mm arc), sleeker at wrist (-Y: 88 mm arc), length 142 mm!
    L = 142.0
    Z_shell = 5.4
    outer = _subdivide_polygon(np.array([
        [-42.0, -0.5 * L], [42.0, -0.5 * L],
        [48.0, -0.25 * L], [54.0, 0.15 * L], [58.0, 0.44 * L],
        [44.0, 0.5 * L], [0.0, 0.5 * L + 6.0], [-44.0, 0.5 * L],
        [-58.0, 0.44 * L], [-54.0, 0.15 * L], [-48.0, -0.25 * L],
    ], dtype=np.float64), max_edge=4.0)
    shell = _beveled_poly(outer, z_thick=Z_shell, bevel=1.5, bot_bevel=0.35, name="gustave_cuff_shell")

    # Articulated armor plate seam grooves carved across the forearm
    seams = union_all([
        _chamfered_box(122.0, 2.0, 2.0, bevel=0.45, cx=0.0, cy=y_s, z0=Z_shell - 1.35)
        for y_s in (-40.0, -14.0, 26.0, 48.0)
    ])
    # Recessed circular mechanical clockwork gear inspection bay on upper forearm
    bay_cut = mf.Manifold.cylinder(3.2, 20.5, 22.0, circular_segments=48).translate([0.0, 6.0, Z_shell - 2.1])
    shell = shell - (seams + bay_cut)

    parts: list[mf.Manifold] = [shell]

    # Exposed Belle Epoque brass 14-tooth clockwork spur gear + spoked inner ring inside bay!
    gp = _gear_polygon(14, 15.0, 18.8, tooth_frac=0.45) + np.array([0.0, 6.0])
    gear = _beveled_poly(gp, z_thick=2.5, bevel=0.45, z_base=Z_shell - 2.3, bot_bevel=0.0, name="gustave_gear")
    g_hole = mf.Manifold.cylinder(4.0, 9.5, 9.5, circular_segments=32).translate([0.0, 6.0, Z_shell - 2.5])
    spokes = union_all([
        _chamfered_box(32.0, 2.4, 2.2, bevel=0.35, cx=0.0, cy=0.0, z0=Z_shell - 2.2).rotate([0.0, 0.0, k * 45.0]).translate([0.0, 6.0, 0.0])
        for k in range(4)
    ])
    hub = make_domed_bead_mm(0.0, 6.0, 5.5, 5.5, z_base=Z_shell - 2.2, z_foot=Z_shell + 0.1, z_peak=Z_shell + 2.4, n_ang=24, n_rad=8)
    parts.append((gear - g_hole) + spokes + hub)

    # Raised beveled brass gear-bay bezel collar + 8 hex rivets around perimeter
    ang = np.linspace(0.0, 2.0 * math.pi, 56, endpoint=False)
    ro = np.column_stack([24.0 * np.cos(ang), 6.0 + 24.0 * np.sin(ang)])
    ri = np.column_stack([19.8 * np.cos(ang), 6.0 + 19.8 * np.sin(ang)])
    parts.append(make_beveled_frame_ring(ro, 0.5 * (ro + ri), ri, z_base=Z_shell - 2.2, z_outer_lip=Z_shell, z_ridge=Z_shell + 1.6, z_inner_lip=Z_shell, name="gustave_gear_rim"))

    # Central sculpted dorsal mechanical spine ridge & Baroque Belle Epoque elbow crest
    sp_L = [(-5.8, -64.0), (-7.2, -24.0), (-5.0, -14.0)]
    sp_R = [(-x, y) for (x, y) in sp_L]
    lower_spine = build_sculpted_ribbon_mm(sp_L, sp_R, prof_baroque_keel(z_foot=Z_shell - 0.5, z_peak_fn=Z_shell + 2.8, sharpness=0.72), n_s=36, n_u=18, z_base=1.5, name="gustave_low_spine")
    parts.append(lower_spine)

    # Twin flanking mechanical hydraulic piston rods & anchor brackets (mirrored L/R!)
    piston_r = union_all([
        _chamfered_box(7.5, 86.0, 3.8, bevel=1.1, cx=31.0, cy=-6.0, z0=Z_shell - 0.8),
        _chamfered_box(12.5, 16.0, 5.2, bevel=1.1, cx=31.0, cy=-44.0, z0=Z_shell - 0.8),
        _chamfered_box(12.5, 18.0, 5.4, bevel=1.1, cx=31.0, cy=36.0, z0=Z_shell - 0.8),
        _hex_bolt_boss(31.0, -44.0, 2.8, Z_shell + 2.0, Z_shell + 5.2),
        _hex_bolt_boss(31.0, 36.0, 2.8, Z_shell + 2.0, Z_shell + 5.4),
        # Baroque Belle Epoque scroll engraving fillet hugging elbow edge
        _sculpt_baroque_scroll([(8.0, 56.0), (24.0, 62.0), (42.0, 56.0), (48.0, 44.0)], [2.8, 3.4, 2.8, 2.0], z_foot=Z_shell - 0.8, z_peak=Z_shell + 2.0, z_base=1.5, n_s=36, n_u=14, end_beads=(0.0, 2.0)),
    ])
    parts.append(mirror_x_union(piston_r))

    # Perimeter brass armor rivets
    for sx in (-1.0, 1.0):
        for (rx, ry) in [(36.0, -60.0), (42.0, -26.0), (47.0, 12.0), (50.0, 40.0)]:
            parts.append(_hex_bolt_boss(sx * rx, ry, 2.5, Z_shell - 1.5, Z_shell + 1.3))

    flat = clip_flat_back_mm(union_all(parts))
    # 4 hidden underside 14 mm elastic strap bridges tucked solidly behind plate!
    bridges = [
        (-28.0, -48.0, 14.0, 2.8, 10.5, "x"),
        (28.0, -48.0, 14.0, 2.8, 10.5, "x"),
        (-36.0, 42.0, 14.0, 2.8, 10.5, "x"),
        (36.0, 42.0, 14.0, 2.8, 10.5, "x"),
    ]
    return _wrap_curved_with_clean_bridges(flat, r_horiz=44.0, r_vert=None, bridges=bridges, base_embed=1.45, max_edge_mm=2.2)


def c002_h02_prosthetic_wrist_gear_collar() -> mf.Manifold:
    """Curved mechanical wrist/elbow ratchet gear-collar for Gustave's prosthetic arm."""
    W, H, Z = 108.0, 42.0, 5.6
    hw, hh = 0.5 * W, 0.5 * H
    # Stepped beveled mechanical collar band
    pts = _subdivide_polygon(np.array([
        [-hw, -0.78 * hh], [-0.82 * hw, -hh], [0.82 * hw, -hh], [hw, -0.78 * hh],
        [hw, 0.78 * hh], [0.82 * hw, hh], [-0.82 * hw, hh], [-hw, 0.78 * hh],
    ], dtype=np.float64), max_edge=3.5)
    base = _beveled_poly(pts, z_thick=Z, bevel=1.35, bot_bevel=0.35, name="gustave_wrist_base")

    # Twin recessed ratchet track channels along upper & lower margins
    tr_u = _chamfered_box(W - 14.0, 5.2, 2.0, bevel=0.45, cx=0.0, cy=12.5, z0=Z - 1.3)
    tr_l = _chamfered_box(W - 14.0, 5.2, 2.0, bevel=0.45, cx=0.0, cy=-12.5, z0=Z - 1.3)
    body = base - (tr_u + tr_l)

    parts: list[mf.Manifold] = [body]
    # Raised linear mechanical rack teeth running cleanly inside upper & lower tracks
    for tx in np.linspace(-38.0, 38.0, 11):
        parts.append(_chamfered_box(3.2, 4.4, 1.8, bevel=0.35, cx=float(tx), cy=12.5, z0=Z - 1.35))
        parts.append(_chamfered_box(3.2, 4.4, 1.8, bevel=0.35, cx=float(tx), cy=-12.5, z0=Z - 1.35))

    # Central interlocking twin spur-gear pinion bridge + beveled hex clutch hub
    gp_c = _gear_polygon(12, 9.0, 11.6, tooth_frac=0.45)
    g_mid = _beveled_poly(gp_c, z_thick=3.2, bevel=0.5, z_base=Z - 0.8, bot_bevel=0.0, name="wrist_gear_mid")
    g_side = _beveled_poly(_gear_polygon(10, 6.2, 8.2, tooth_frac=0.45) + np.array([22.0, 0.0]), z_thick=2.8, bevel=0.45, z_base=Z - 0.8, bot_bevel=0.0, name="wrist_gear_side")
    parts.extend([
        g_mid,
        mirror_x_union(g_side),
        _hex_bolt_boss(0.0, 0.0, 4.2, Z - 0.5, Z + 3.4),
        mirror_x_union(_hex_bolt_boss(22.0, 0.0, 2.8, Z - 0.5, Z + 2.6)),
        mirror_x_union(_hex_bolt_boss(42.0, 0.0, 2.8, Z - 0.5, Z + 1.8)),
        mirror_x_union(_chamfered_box(12.0, 18.0, 2.4, bevel=0.55, cx=42.0, cy=0.0, z0=Z - 0.6)),
    ])

    flat = clip_flat_back_mm(union_all(parts))
    bridges = [
        (-34.0, 0.0, 14.0, 2.8, 10.0, "x"),
        (34.0, 0.0, 14.0, 2.8, 10.0, "x"),
    ]
    return _wrap_curved_with_clean_bridges(flat, r_horiz=40.0, r_vert=None, bridges=bridges, base_embed=1.45, max_edge_mm=2.0)


def c002_h03_expedition_33_lapel_medallion() -> mf.Manifold:
    """Gustave's brass Expedition '33' lapel medallion elevated with Belle Epoque baroque scroll wreath."""
    # Start with museum-grade expedition_33 core (no rear mount yet so we place unified brooch+magnet cleanly)
    core = make_witcher_or_heraldic_medallion(dia_mm=56.0, style="expedition_33", z_thick=8.2, mount="none")
    # Exact alignment of circular medallion center to (0, 0): bottom is -28.0 mm, so shift by (-bb_min_y - 28.0)
    cbb = core.bounding_box()
    core = core.translate([0.0, -(cbb[1] + 28.0), 0.0])

    # Wrap sweeping French Baroque acanthus laurel collar scrolls cradling the medallion sides (deeply fused into rim!)
    wr_ctr = [(9.5, -28.0), (23.0, -22.0), (31.0, -8.0), (31.5, 10.0), (24.0, 23.0), (11.5, 29.0)]
    wr_w = [3.6, 4.4, 4.2, 3.8, 3.2, 2.2]
    wreath_r = _sculpt_baroque_scroll(wr_ctr, wr_w, z_foot=2.2, z_peak=7.6, z_base=-0.4, n_s=52, n_u=18, end_beads=(2.2, 2.0), name="gustave_wreath")

    # Sculpted baroque fleur finial crown at bottom (-Y) & twin brass lapel anchor tabs
    bot_fleur = _sculpt_fleur_de_lis(scale=0.52, z_base=0.0, z_foot=2.0, z_peak=6.8).rotate([0.0, 0.0, 180.0]).translate([0.0, -30.0, 0.0])
    tab_r = _chamfered_box(11.0, 12.0, 4.6, bevel=0.8, cx=29.0, cy=0.0, z0=0.0) + _hex_bolt_boss(29.0, 0.0, 2.4, 2.5, 6.2)

    solid = clip_flat_back(union_all([core, mirror_x_union(wreath_r + tab_r), bot_fleur]), z_min=0.0)
    solid = apply_brooch_pin_channel(solid, cx=0.0, cy=0.0, length=30.0, width=5.4, depth=1.65)
    solid = apply_magnet_pocket(solid, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground(solid)


def c002_p01_coat_button() -> mf.Manifold:
    return _make_baroque_coat_button(dia_mm=22.0, motif="gear", z_thick=5.4)


def c002_p02_waist_harness_buckle() -> mf.Manifold:
    return _make_baroque_strap_buckle(w_mm=56.0, h_mm=44.0, strap_w_mm=26.0, z_thick=6.2, double_prong=False, ornate_ears=True)


def c002_p03_expedition_pocket_fob() -> mf.Manifold:
    """Compact octagonal brass engineer's Expedition '33' pocket fob with chain bail & rear magnet pocket."""
    badge = make_chamfered_faction_badge(
        w_mm=44.0, h_mm=44.0, shape="oct", z_thick=5.8, recess_depth=1.7,
        emblem_style="numeral", numeral_text="33", mount="none",
    )
    bail_neck = _chamfered_box(8.4, 7.5, 4.6, bevel=0.8, cx=0.0, cy=23.5, z0=0.0)
    bail = make_jump_ring_eyelet(0.0, 28.5, outer_r=5.8, hole_r=2.8, z_base=0.0, z_top=4.6, bevel=0.8, n_seg=36)
    fob = clip_flat_back(union_all([badge, bail_neck, bail]), z_min=0.0)
    fob = apply_magnet_pocket(fob, cx=0.0, cy=0.0, dia=8.2, depth=1.95)
    return _ground(fob)


# ===========================================================================
# 4. C003 — LUNE (Expedition 33)
# ===========================================================================
def c003_h01_chroma_dial_astrolabe() -> mf.Manifold:
    """Faceted elemental Chroma-Dial chest astrolabe medallion (Fire/Ice/Lightning/Earth)."""
    R = 38.0
    Z = 7.4
    z_bay = 4.2

    # Solid beveled circular astrolabe backplate with deep recessed enamel dial
    ang = np.linspace(0.0, 2.0 * math.pi, 72, endpoint=False)
    outer_pts = _scalloped_oval_points(R, R, n_lobes=8, amp=0.032, n_pts=80)
    disc = _beveled_poly(outer_pts, z_thick=Z, bevel=1.5, bot_bevel=0.35, name="lune_astro_disc")
    bay_cut = mf.Manifold.cylinder(Z - z_bay + 2.0, 0.78 * R, 0.83 * R, circular_segments=64).translate([0.0, 0.0, z_bay])
    parts: list[mf.Manifold] = [disc - bay_cut]

    # Concentric inner concave-fluted armillary ring
    r_o = np.column_stack([0.62 * R * np.cos(ang), 0.62 * R * np.sin(ang)])
    r_i = np.column_stack([0.50 * R * np.cos(ang), 0.50 * R * np.sin(ang)])
    parts.append(
        build_closed_ring_ribbon_mm(
            r_i, r_o,
            prof_concave_fluted_band(z_foot=z_bay - 0.2, z_rim_in=Z - 0.3, z_rim_out=Z - 0.1, z_floor=z_bay + 0.9),
            n_u=20, z_base=z_bay - 0.5, name="lune_inner_ring",
        )
    )

    # 8 delicate radial armillary spokes + 4 cardinal elemental kite-gem bezels!
    for k in range(8):
        deg = k * 45.0
        rad = math.radians(deg)
        ca, sa = math.cos(rad), math.sin(rad)
        parts.append(_beveled_bar_2d((0.18 * R * ca, 0.18 * R * sa), (0.86 * R * ca, 0.86 * R * sa), width=3.0 if k % 2 == 0 else 2.2, z_thick=Z - 0.4, bevel=0.5, z_base=0.5))
        if k % 2 == 0:
            # Cardinal Elemental Stain Bezel + Faceted Kite Stone!
            gx, gy = 0.82 * R * ca, 0.82 * R * sa
            parts.append(make_beveled_diamond_bezel_mm(gx, gy, 8.2, 6.2, 5.8, 4.4, 3.4, 2.5, z_base=1.5, z_skirt=4.0, z_ridge=Z + 1.0, z_groove=5.0, rot_deg=deg))
            parts.append(make_faceted_diamond_gem_mm(gx, gy, 3.3, 2.4, z_base=3.5, z_girdle=6.4, z_apex=Z + 2.5, rot_deg=deg))
        else:
            # Diagonal arcane crescent pointer bead
            parts.append(make_domed_bead_mm(0.84 * R * ca, 0.84 * R * sa, 2.6, 2.6, z_base=2.0, z_foot=Z - 0.6, z_peak=Z + 1.0, n_ang=18, n_rad=6))

    # Central towering 8-point Chroma Star with deep V-groove center jewel
    parts.append(make_radial_star_mm(0.0, 0.0, 8, 0.48 * R, 0.32 * R, 0.18 * R, z_base=z_bay - 0.4, z_skirt=z_bay + 0.5, z_valley=Z - 0.2, z_apex=Z + 2.2))
    parts.append(make_beveled_diamond_bezel_mm(0.0, 0.0, 9.2, 9.2, 6.6, 6.6, 4.0, 4.0, z_base=z_bay, z_skirt=z_bay + 0.8, z_ridge=Z + 1.4, z_groove=Z - 0.3))
    parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 3.9, 3.9, z_base=z_bay + 0.4, z_girdle=Z + 0.6, z_apex=Z + 3.0))

    # 4 symmetrical Belle Epoque arcane scroll flares at diagonal outer corners (mirrored X & Y!)
    fl_ctr = [(24.0, 29.0), (34.0, 34.0), (39.0, 25.0), (32.0, 18.0)]
    fl_w = [2.4, 2.8, 2.2, 1.4]
    fl_q1 = _sculpt_baroque_scroll(fl_ctr, fl_w, z_foot=2.0, z_peak=Z + 0.4, n_s=32, n_u=14, end_beads=(0.0, 1.8))
    fl_q4 = fl_q1.mirror([0.0, 1.0, 0.0])
    parts.append(mirror_x_union(fl_q1 + fl_q4))

    solid = clip_flat_back(union_all(parts), z_min=0.0)
    solid = apply_brooch_pin_channel(solid, cx=0.0, cy=0.0, length=30.0, width=5.4, depth=1.65)
    solid = apply_magnet_pocket(solid, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground(solid)


def c003_h02_arcane_filigree_cuff() -> mf.Manifold:
    """Curved arcane forearm/ankle filigree band with botanical scroll openwork & star bezel."""
    W, H, Z = 104.0, 36.0, 5.2
    hw = 0.5 * W
    # Twin upper & lower fluted filigree rails joined by sculpted X-scrolls & central star cartouche!
    xs = np.linspace(-hw, hw, 11)
    y_u = 11.5 + 3.0 * np.cos(math.pi * xs / W)
    y_l = -y_u
    rail_u = build_sculpted_ribbon_mm(
        np.column_stack([xs, y_u - 2.6]), np.column_stack([xs, y_u + 2.6]),
        prof_concave_fluted_band(z_foot=1.8, z_rim_in=Z, z_rim_out=Z + 0.2, z_floor=Z - 1.0),
        n_s=64, n_u=18, z_base=-0.5, name="lune_cuff_ru",
    )
    rail_l = rail_u.mirror([0.0, 1.0, 0.0])

    # Sweeping inner S-scroll arcane vines (mirrored L/R) bridging upper & lower rails
    vine_r = (
        _sculpt_baroque_scroll([(14.0, -11.5), (24.0, -3.0), (32.0, 6.0), (42.0, 11.5)], [2.2, 2.5, 2.5, 2.2], z_foot=1.8, z_peak=Z + 0.3, n_s=36, n_u=14)
        + _sculpt_baroque_scroll([(14.0, 11.5), (24.0, 3.0), (32.0, -6.0), (42.0, -11.5)], [2.2, 2.5, 2.5, 2.2], z_foot=1.8, z_peak=Z + 0.3, n_s=36, n_u=14)
        + _chamfered_box(12.0, 25.0, 4.4, bevel=0.85, cx=hw - 5.0, cy=0.0, z0=0.0)
        + make_faceted_diamond_gem_mm(28.0, 0.0, 4.0, 5.8, z_base=0.0, z_girdle=Z - 0.6, z_apex=Z + 1.6)
        + make_domed_bead_mm(hw - 5.0, 0.0, 2.6, 2.6, z_base=1.0, z_foot=4.0, z_peak=Z + 1.2, n_ang=18, n_rad=6)
    )

    # Central solid diamond astrolabe cartouche
    mid_pad = _beveled_poly(
        _subdivide_polygon(np.array([[0.0, 17.5], [-17.0, 0.0], [0.0, -17.5], [17.0, 0.0]], dtype=np.float64), max_edge=2.5),
        z_thick=Z, bevel=1.2, bot_bevel=0.3, name="lune_cuff_mid",
    )
    mid_bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 10.5, 11.5, 7.6, 8.4, 4.6, 5.2, z_base=1.0, z_skirt=3.6, z_ridge=Z + 1.4, z_groove=4.4)
    mid_gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.5, 5.1, z_base=3.0, z_girdle=5.8, z_apex=Z + 2.8)

    flat = clip_flat_back_mm(union_all([rail_u, rail_l, mirror_x_union(vine_r), mid_pad, mid_bez, mid_gem]))
    bridges = [
        (-hw + 6.5, 0.0, 12.0, 2.6, 9.5, "x"),
        (hw - 6.5, 0.0, 12.0, 2.6, 9.5, "x"),
    ]
    return _wrap_curved_with_clean_bridges(flat, r_horiz=36.0, r_vert=None, bridges=bridges, base_embed=1.4, max_edge_mm=1.8)


def c003_h03_botanical_collar_clasp() -> mf.Manifold:
    """Layered botanical-baroque shoulder/collar clasp with sweeping vine scrolls & tri-gem cluster."""
    Z = 6.0
    # Stepped hexagonal arcane backing plate
    ang6 = np.linspace(0.0, 2.0 * math.pi, 6, endpoint=False) + math.pi / 2.0
    hex_pts = _subdivide_polygon(np.column_stack([22.0 * np.cos(ang6), 26.0 * np.sin(ang6)]), max_edge=3.0)
    core = _beveled_poly(hex_pts, z_thick=4.8, bevel=1.2, bot_bevel=0.3, name="lune_collar_hex")

    # Sweeping botanical Belle Epoque triple-frond acanthus wings (mirrored L/R)
    f1 = _sculpt_baroque_scroll([(12.0, 8.0), (26.0, 16.0), (40.0, 13.0), (46.0, 4.0)], [3.0, 3.6, 2.8, 1.5], z_foot=2.0, z_peak=Z + 0.8, n_s=40, n_u=16, end_beads=(0.0, 2.0))
    f2 = _sculpt_baroque_scroll([(14.0, -4.0), (28.0, -1.0), (39.0, -7.0), (36.0, -15.0)], [2.8, 3.2, 2.4, 1.4], z_foot=2.0, z_peak=Z + 0.5, n_s=36, n_u=16, end_beads=(0.0, 1.8))
    f3 = _sculpt_baroque_scroll([(8.0, -16.0), (18.0, -24.0), (24.0, -32.0)], [2.6, 2.4, 1.3], z_foot=1.8, z_peak=Z + 0.2, n_s=28, n_u=14, end_beads=(0.0, 1.8))
    side_gem = make_faceted_diamond_gem_mm(26.0, 7.0, 4.0, 5.5, z_base=1.5, z_girdle=4.6, z_apex=Z + 1.8, rot_deg=-25.0)
    wing_pad = _chamfered_box(18.0, 20.0, 3.6, bevel=0.8, cx=24.0, cy=2.0, z0=0.0)

    # Central stepped gem bezel + lower hanging star finial
    bez = make_beveled_diamond_bezel_mm(0.0, 2.0, 11.5, 15.0, 8.5, 11.2, 5.2, 7.0, z_base=0.0, z_skirt=3.4, z_ridge=Z + 1.6, z_groove=4.6)
    gem = make_faceted_diamond_gem_mm(0.0, 2.0, 5.1, 6.8, z_base=3.2, z_girdle=6.2, z_apex=Z + 3.4)
    bot_star = make_orthogonal_4pt_star_mm(0.0, -28.0, 8.5, 11.0, 13.0, 3.0, 3.0, z_base=0.0, z_skirt=2.4, z_valley=4.6, z_apex=Z + 1.4)

    solid = clip_flat_back(union_all([core, mirror_x_union(f1 + f2 + f3 + side_gem + wing_pad), bez, gem, bot_star]), z_min=0.0)
    solid = apply_brooch_pin_channel(solid, cx=0.0, cy=2.0, length=28.0, width=5.4, depth=1.65)
    solid = apply_recessed_stitch_tunnel(solid, cx=-22.0, cy=2.0, bar_width=2.8, bar_thick=1.1, tunnel_w=2.2, tunnel_h=1.2, pocket_len=2.0, axis="x")
    solid = apply_recessed_stitch_tunnel(solid, cx=22.0, cy=2.0, bar_width=2.8, bar_thick=1.1, tunnel_w=2.2, tunnel_h=1.2, pocket_len=2.0, axis="x")
    return _ground(solid)


def c003_p01_expedition_33_shield_badge() -> mf.Manifold:
    """Lune's heraldic shield Expedition '33' badge with crown finial & rear brooch/magnet bay."""
    badge = make_chamfered_faction_badge(
        w_mm=46.0, h_mm=54.0, shape="shield", z_thick=5.8, recess_depth=1.7,
        emblem_style="numeral", numeral_text="33", mount="none",
    )
    crown = _sculpt_fleur_de_lis(scale=0.45, z_base=0.0, z_foot=2.2, z_peak=6.2).translate([0.0, 29.0, 0.0])
    solid = clip_flat_back(union_all([badge, crown]), z_min=0.0)
    solid = apply_brooch_pin_channel(solid, cx=0.0, cy=0.0, length=26.0, width=5.4, depth=1.65)
    solid = apply_magnet_pocket(solid, cx=0.0, cy=0.0, dia=8.2, depth=1.95)
    return _ground(solid)


def c003_p02_geometric_hairpin() -> mf.Manifold:
    """Geometric arcane hexagonal-diamond hairpin ornament with rear MW_66 clip tunnel."""
    W, H, Z = 54.0, 24.0, 5.2
    pts = _subdivide_polygon(np.array([
        [-0.5 * W, 0.0], [-0.30 * W, 0.5 * H], [0.30 * W, 0.5 * H],
        [0.5 * W, 0.0], [0.30 * W, -0.5 * H], [-0.30 * W, -0.5 * H],
    ], dtype=np.float64), max_edge=2.5)
    base = _beveled_poly(pts, z_thick=Z, bevel=1.1, bot_bevel=0.3, name="lune_hpin_base")
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 14.0, 9.5, 9.5, 3.2, 3.2, z_base=2.0, z_skirt=4.2, z_valley=Z + 0.3, z_apex=Z + 2.0)
    side_gem = make_faceted_diamond_gem_mm(17.0, 0.0, 4.5, 3.6, z_base=2.0, z_girdle=Z, z_apex=Z + 1.5)
    pin = clip_flat_back(union_all([base, star, mirror_x_union(side_gem)]), z_min=0.0)
    pin = apply_recessed_stitch_tunnel(pin, cx=0.0, cy=0.0, bar_width=5.2, bar_thick=1.15, tunnel_w=9.8, tunnel_h=2.05, pocket_len=3.0, axis="x")
    return _ground(pin)


def c003_p03_ribbon_finial_drop() -> mf.Manifold:
    """Tapered baroque sash ribbon finial drop with faceted diamond & jump-ring eyelet."""
    L, W, Z = 40.0, 16.0, 5.0
    pts = _subdivide_polygon(np.array([
        [0.0, 0.45 * L], [0.36 * W, 0.25 * L], [0.50 * W, -0.08 * L],
        [0.24 * W, -0.40 * L], [0.0, -0.55 * L],
        [-0.24 * W, -0.40 * L], [-0.50 * W, -0.08 * L], [-0.36 * W, 0.25 * L],
    ], dtype=np.float64), max_edge=2.2)
    body = _beveled_poly(pts, z_thick=Z, bevel=1.2, bot_bevel=0.3, center_peak_add=0.6, name="lune_finial")
    gem = make_faceted_diamond_gem_mm(0.0, -2.0, 3.8, 7.2, z_base=2.0, z_girdle=Z, z_apex=Z + 1.9)
    collar = _chamfered_box(11.0, 3.6, Z + 0.6, bevel=0.65, cx=0.0, cy=0.28 * L, z0=0.0)
    eye = make_jump_ring_eyelet(0.0, 0.48 * L + 2.0, outer_r=4.2, hole_r=1.9, z_base=0.0, z_top=3.8, bevel=0.65, n_seg=32)
    return _ground(clip_flat_back(union_all([body, gem, collar, eye]), z_min=0.0))


# ===========================================================================
# 5. C004 — VERSO (Expedition 33)
# ===========================================================================
def c004_h01_braided_frog_clasp() -> mf.Manifold:
    """Weathered Belle Epoque braided military frog-clasp chest pair with central toggle barrel."""
    Z = 6.2
    # Solid contoured backing pad beneath knots so rear mounts sit flush on Z=0
    pad_pts = _subdivide_polygon(np.array([
        [-54.0, -8.0], [-36.0, -16.5], [-16.0, -9.5], [16.0, -9.5], [36.0, -16.5], [54.0, -8.0],
        [58.0, 0.0], [54.0, 8.0], [36.0, 16.5], [16.0, 9.5], [-16.0, 9.5], [-36.0, 16.5], [-54.0, 8.0], [-58.0, 0.0],
    ], dtype=np.float64), max_edge=3.5)
    back_pad = _beveled_poly(pad_pts, z_thick=3.8, bevel=0.85, bot_bevel=0.25, name="verso_frog_pad")

    # Twin horizontal parallel braided cord bars spanning across center
    bar_u = _sculpt_baroque_scroll([(-44.0, 4.5), (-18.0, 5.2), (0.0, 5.0), (18.0, 5.2), (44.0, 4.5)], [2.6, 2.8, 2.8, 2.8, 2.6], z_foot=2.4, z_peak=Z + 0.6, n_s=64, n_u=18)
    bar_l = bar_u.mirror([0.0, 1.0, 0.0])

    # Sculpted triple-lobe Celtic/Belle Epoque trefoil cord knot on right end (mirrored L/R)
    knot_u = _sculpt_baroque_scroll([(22.0, 4.5), (34.0, 16.0), (47.0, 14.0), (54.0, 4.0), (45.0, 0.0)], [2.5, 3.0, 2.8, 2.5, 2.2], z_foot=2.2, z_peak=Z + 0.8, n_s=44, n_u=16)
    knot_l = knot_u.mirror([0.0, 1.0, 0.0])
    knot_tip = _sculpt_baroque_scroll([(42.0, 0.0), (56.0, 4.5), (61.5, 0.0), (56.0, -4.5), (42.0, 0.0)], [2.2, 2.4, 2.2, 2.4, 2.2], z_foot=2.0, z_peak=Z + 0.4, n_s=36, n_u=14)
    knot_gem = make_domed_bead_mm(38.0, 0.0, 5.0, 5.0, z_base=1.5, z_foot=3.8, z_peak=Z + 1.6, n_ang=22, n_rad=8)

    # Central sculpted military brass toggle olive barrel + binding bands
    barrel = make_domed_bead_mm(0.0, 0.0, 11.5, 5.2, z_base=1.5, z_foot=3.6, z_peak=Z + 2.4, n_ang=32, n_rad=10)
    band_r = _chamfered_box(3.4, 15.5, Z + 1.6, bevel=0.75, cx=12.5, cy=0.0, z0=0.0)
    band_c = _chamfered_box(4.0, 13.0, Z + 2.8, bevel=0.85, cx=0.0, cy=0.0, z0=0.0)

    solid = clip_flat_back(union_all([back_pad, bar_u, bar_l, mirror_x_union(knot_u + knot_l + knot_tip + knot_gem + band_r), barrel, band_c]), z_min=0.0)
    # Dual flush Z=0 stitch tunnels + twin Ø8.2 mm magnet pockets under left & right knots!
    solid = apply_magnet_pocket(solid, cx=-38.0, cy=0.0, dia=8.2, depth=1.95)
    solid = apply_magnet_pocket(solid, cx=38.0, cy=0.0, dia=8.2, depth=1.95)
    solid = apply_recessed_stitch_tunnel(solid, cx=-22.0, cy=0.0, bar_width=3.2, bar_thick=1.15, tunnel_w=2.4, tunnel_h=1.25, pocket_len=2.2, axis="x")
    solid = apply_recessed_stitch_tunnel(solid, cx=22.0, cy=0.0, bar_width=3.2, bar_thick=1.15, tunnel_w=2.4, tunnel_h=1.25, pocket_len=2.2, axis="x")
    return _ground(solid)


def c004_h02_gilded_scarf_ring_brooch() -> mf.Manifold:
    """Ornate gilded scarf-ring brooch with crossed baroque acanthus collar & 4 cardinal kite gems."""
    R_out, R_in, Z = 34.0, 20.5, 7.2
    ang = np.linspace(0.0, 2.0 * math.pi, 72, endpoint=False)
    o_pts = np.column_stack([R_out * np.cos(ang), R_out * np.sin(ang)])
    i_pts = np.column_stack([R_in * np.cos(ang), R_in * np.sin(ang)])
    ring = build_closed_ring_ribbon_mm(
        i_pts, o_pts,
        prof_concave_fluted_band(z_foot=2.4, z_rim_in=Z, z_rim_out=Z + 0.5, z_floor=Z - 1.4),
        n_u=24, z_base=-0.5, name="verso_scarf_ring",
    )

    # Solid central horizontal bridge plate (holds rear brooch pin channel cleanly!)
    bridge = _chamfered_box(2.0 * R_out - 4.0, 14.5, 5.2, bevel=1.1, cx=0.0, cy=0.0, z0=0.0)
    # Crossed baroque scroll collar wrapping over the scarf bridge
    c_u = [(6.0, 6.0), (18.0, 14.5), (32.0, 18.0), (38.0, 8.0), (32.0, 0.0)]
    c_l = [(x, -y) for (x, y) in c_u]
    scroll_r = (
        _sculpt_baroque_scroll(c_u, [2.8, 3.2, 2.6, 2.0, 1.5], z_foot=2.2, z_peak=Z + 0.9, n_s=40, n_u=16)
        + _sculpt_baroque_scroll(c_l, [2.8, 3.2, 2.6, 2.0, 1.5], z_foot=2.2, z_peak=Z + 0.9, n_s=40, n_u=16)
    )

    # 4 cardinal beveled kite gem settings + grand central jewel
    gems = [
        make_beveled_diamond_bezel_mm(0.0, 0.0, 11.0, 13.5, 8.0, 10.0, 4.8, 6.2, z_base=0.0, z_skirt=3.6, z_ridge=Z + 1.6, z_groove=5.0),
        make_faceted_diamond_gem_mm(0.0, 0.0, 4.7, 6.0, z_base=3.4, z_girdle=6.8, z_apex=Z + 3.4),
    ]
    for deg in (0.0, 90.0, 180.0, 270.0):
        rad = math.radians(deg)
        gx, gy = 27.5 * math.cos(rad), 27.5 * math.sin(rad)
        gems.append(make_faceted_diamond_gem_mm(gx, gy, 5.0, 3.6, z_base=2.0, z_girdle=Z + 0.2, z_apex=Z + 2.2, rot_deg=deg))

    # Top fleur crest finial
    top_f = _sculpt_fleur_de_lis(scale=0.52, z_base=0.0, z_foot=2.2, z_peak=Z + 0.8).translate([0.0, R_out + 4.5, 0.0])

    solid = clip_flat_back(union_all([ring, bridge, mirror_x_union(scroll_r), top_f] + gems), z_min=0.0)
    solid = apply_brooch_pin_channel(solid, cx=0.0, cy=0.0, length=32.0, width=5.4, depth=1.65)
    solid = apply_magnet_pocket(solid, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground(solid)


def c004_h03_double_prong_belt_buckle() -> mf.Manifold:
    """Heavy weathered Belle Epoque double-prong leather belt buckle (38 mm belt)."""
    return _make_baroque_strap_buckle(w_mm=84.0, h_mm=58.0, strap_w_mm=38.0, z_thick=7.4, double_prong=True, ornate_ears=True)


def c004_h04_gauntlet_vambrace_plate() -> mf.Manifold:
    """Curved weathered Belle Epoque forearm vambrace armor plate for Verso's leather gauntlets."""
    L, Z = 108.0, 5.4
    raw_outer = _ensure_ccw(np.array([
        [-30.0, -0.5 * L], [30.0, -0.5 * L], [38.0, -0.15 * L], [42.0, 0.34 * L],
        [24.0, 0.5 * L], [0.0, 0.5 * L + 6.0], [-24.0, 0.5 * L],
        [-42.0, 0.34 * L], [-38.0, -0.15 * L],
    ], dtype=np.float64))
    shell = _beveled_poly(_subdivide_polygon(raw_outer, max_edge=3.5), z_thick=Z, bevel=1.45, bot_bevel=0.35, name="verso_vambrace")
    inner = _offset_polygon_inward(raw_outer, 7.5)
    bay_cut = _beveled_poly(inner, z_thick=2.4, bevel=0.55, z_base=Z - 1.6, bot_bevel=0.0, name="verso_vamb_bay")

    # Sweeping vertical dorsal keel & Belle Epoque chevron scrollwork
    sp_L = [(-5.0, -48.0), (-7.5, -10.0), (-8.5, 22.0), (0.0, 50.0)]
    sp_R = [(-x, y) for (x, y) in sp_L]
    spine = build_sculpted_ribbon_mm(sp_L, sp_R, prof_baroque_keel(z_foot=Z - 1.6, z_peak_fn=Z + 2.4, sharpness=0.72), n_s=48, n_u=18, z_base=1.8, min_tip_w_mm=1.4, name="verso_vamb_spine")
    sc_r = (
        _sculpt_baroque_scroll([(8.0, 36.0), (24.0, 30.0), (31.0, 8.0), (22.0, -24.0), (10.0, -40.0)], [2.6, 3.2, 2.8, 2.4, 1.8], z_foot=Z - 1.4, z_peak=Z + 1.4, z_base=1.8, n_s=44, n_u=16, end_beads=(1.8, 1.8))
        + _hex_bolt_boss(28.0, 26.0, 2.4, 1.8, Z + 1.4)
        + _hex_bolt_boss(24.0, -34.0, 2.4, 1.8, Z + 1.4)
    )
    bez = make_beveled_diamond_bezel_mm(0.0, 6.0, 10.5, 16.5, 7.6, 12.2, 4.6, 7.4, z_base=1.8, z_skirt=Z - 0.6, z_ridge=Z + 2.0, z_groove=Z - 0.2)
    gem = make_faceted_diamond_gem_mm(0.0, 6.0, 4.5, 7.2, z_base=Z - 0.4, z_girdle=Z + 1.2, z_apex=Z + 3.4)

    flat = clip_flat_back_mm(union_all([shell - bay_cut, spine, mirror_x_union(sc_r), bez, gem]))
    bridges = [
        (-20.0, -32.0, 12.0, 2.6, 9.5, "x"),
        (20.0, -32.0, 12.0, 2.6, 9.5, "x"),
        (-24.0, 28.0, 12.0, 2.6, 9.5, "x"),
        (24.0, 28.0, 12.0, 2.6, 9.5, "x"),
    ]
    return _wrap_curved_with_clean_bridges(flat, r_horiz=42.0, r_vert=None, bridges=bridges, base_embed=1.45, max_edge_mm=2.2)


def c004_p04_waist_sash_clasp() -> mf.Manifold:
    """Compact Belle Epoque waist-sash D-ring retaining clasp for Verso's purple belt sash."""
    W, H, Z = 46.0, 38.0, 5.8
    outer = _scalloped_oval_points(0.5 * W, 0.5 * H, n_lobes=8, amp=0.04, n_pts=64)
    base = _beveled_poly(outer, z_thick=Z, bevel=1.2, bot_bevel=0.3, name="verso_sash_clasp")
    slot = _beveled_slot_cutter(26.0, 7.2, 0.0, Z, flare=0.8, cx=0.0, cy=-7.0)
    gem = make_faceted_diamond_gem_mm(0.0, 7.5, 6.2, 4.6, z_base=2.0, z_girdle=Z + 0.2, z_apex=Z + 2.0)
    return _ground(clip_flat_back((base - slot) + gem, z_min=0.0))


def c004_p01_armband_emblem() -> mf.Manifold:
    """Curved Expedition '33' oval armband emblem for Verso's weathered sleeve."""
    W, H, Z = 54.0, 40.0, 5.0
    z_bay = 3.5
    ang = np.linspace(0.0, 2.0 * math.pi, 56, endpoint=False)
    o_pts = np.column_stack([0.5 * W * np.cos(ang), 0.5 * H * np.sin(ang)])
    base = _beveled_poly(o_pts, z_thick=Z, bevel=1.2, bot_bevel=0.3, name="verso_arm_base")
    bay = _beveled_poly(o_pts * 0.78, z_thick=3.0, bevel=0.5, z_base=z_bay, bot_bevel=0.0, name="verso_arm_bay")
    num = _extruded_expedition_33(font_size=18.5, z_base=z_bay - 0.35, z_top=Z + 0.85, max_w=30.0, max_h=22.0)
    rivets = union_all([
        make_domed_bead_mm(22.5 * math.cos(a), 16.5 * math.sin(a), 1.5, 1.5, z_base=2.0, z_foot=Z - 0.3, z_peak=Z + 0.65, n_ang=14, n_rad=5)
        for a in np.linspace(0.0, 2.0 * math.pi, 8, endpoint=False)
    ])
    flat = clip_flat_back_mm(union_all([base - bay, num, rivets]))
    bridges = [
        (-16.0, 0.0, 12.0, 2.6, 9.0, "x"),
        (16.0, 0.0, 12.0, 2.6, 9.0, "x"),
    ]
    return _wrap_curved_with_clean_bridges(flat, r_horiz=50.0, r_vert=None, bridges=bridges, base_embed=1.4, max_edge_mm=2.0)


def c004_p02_cuff_button() -> mf.Manifold:
    return _make_baroque_coat_button(dia_mm=20.0, motif="braid", z_thick=5.2)


def c004_p03_boot_buckle() -> mf.Manifold:
    return _make_baroque_strap_buckle(w_mm=42.0, h_mm=34.0, strap_w_mm=20.0, z_thick=5.2, double_prong=False, ornate_ears=False)


# ===========================================================================
# 6. C005 — SCIEL (Expedition 33)
# ===========================================================================
def _sciel_tarot_frame_base(w_mm: float = 68.0, h_mm: float = 92.0, z_thick: float = 6.2) -> tuple[mf.Manifold, float]:
    """Shared sculpted Belle Epoque tarot card cartouche frame base for Sciel's Sun & Moon pair."""
    hw, hh = 0.5 * w_mm, 0.5 * h_mm
    z_bay = 3.8
    # Arched gothic-baroque tarot card plaque with chamfered waist notches
    outer = _subdivide_polygon(np.array([
        [-0.78 * hw, -hh], [0.78 * hw, -hh], [hw, -0.82 * hh], [hw, -0.18 * hh],
        [0.92 * hw, 0.0], [hw, 0.18 * hh], [hw, 0.82 * hh], [0.78 * hw, hh],
        [0.0, hh + 5.5], [-0.78 * hw, hh], [-hw, 0.82 * hh], [-hw, 0.18 * hh],
        [-0.92 * hw, 0.0], [-hw, -0.18 * hh], [-hw, -0.82 * hh],
    ], dtype=np.float64), max_edge=3.2)
    plaque = _beveled_poly(outer, z_thick=z_thick, bevel=1.4, bot_bevel=0.35, name="tarot_plaque")
    inner = _offset_polygon_inward(outer, 7.2)
    bay_cut = _beveled_poly(inner, z_thick=z_thick - z_bay + 2.0, bevel=0.55, z_base=z_bay, bot_bevel=0.0, name="tarot_bay")

    # Ornate baroque corner scroll ears (mirrored X & Y)
    c_u = [(0.62 * hw, 0.90 * hh), (0.98 * hw, 0.94 * hh), (1.06 * hw, 0.66 * hh), (0.94 * hw, 0.44 * hh)]
    ear_q1 = _sculpt_baroque_scroll(c_u, [2.2, 2.8, 2.4, 1.5], z_foot=2.0, z_peak=z_thick + 0.7, n_s=32, n_u=14, end_beads=(0.0, 1.8))
    ear_q4 = ear_q1.mirror([0.0, 1.0, 0.0])

    # 4 corner mini 4-point tarot stars
    stars = union_all([
        make_orthogonal_4pt_star_mm(sx * 0.66 * hw, sy * 0.72 * hh, 5.2, 6.2, 6.2, 1.8, 1.8, z_base=z_bay - 0.3, z_skirt=z_bay + 0.4, z_valley=z_thick - 0.3, z_apex=z_thick + 1.0)
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)
    ])
    return union_all([plaque - bay_cut, mirror_x_union(ear_q1 + ear_q4), stars]), z_bay


def c005_h01a_sun_tarot_belt_plaque() -> mf.Manifold:
    """Sciel's radiant Sun Tarot baroque belt plaque with 16-ray solar burst & rear magnet/stitch rig."""
    Z = 6.4
    frame, z_bay = _sciel_tarot_frame_base(68.0, 92.0, Z)

    # Radiant 16-ray alternating straight & scalloped solar starburst!
    sun_star = make_radial_star_mm(
        0.0, 0.0, n_points=16, r_outer_even=25.5, r_outer_odd=18.5, r_valley=12.0,
        z_base=z_bay - 0.4, z_skirt=z_bay + 0.4, z_valley=Z - 0.2, z_apex=Z + 1.6, phase_deg=90.0,
    )
    # Concentric fluted solar crown halo ring
    ang = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
    sun_ring = build_closed_ring_ribbon_mm(
        np.column_stack([11.0 * np.cos(ang), 11.0 * np.sin(ang)]),
        np.column_stack([15.2 * np.cos(ang), 15.2 * np.sin(ang)]),
        prof_concave_fluted_band(z_foot=z_bay, z_rim_in=Z + 0.7, z_rim_out=Z + 0.7, z_floor=Z - 0.3),
        n_u=18, z_base=z_bay - 0.4, name="sun_ring",
    )
    # Domed golden solar face cabochon & upper/lower tarot banner bars
    sun_core = make_domed_bead_mm(0.0, 0.0, 10.6, 10.6, z_base=z_bay - 0.3, z_foot=Z - 0.1, z_peak=Z + 2.8, n_ang=32, n_rad=10)
    sun_gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.2, 5.4, z_base=Z, z_girdle=Z + 2.0, z_apex=Z + 3.6)
    bars = union_all([
        _chamfered_box(34.0, 3.6, 2.2, bevel=0.5, cx=0.0, cy=32.0, z0=z_bay - 0.2),
        _chamfered_box(34.0, 3.6, 2.2, bevel=0.5, cx=0.0, cy=-32.0, z0=z_bay - 0.2),
    ])

    solid = clip_flat_back(union_all([frame, sun_star, sun_ring, sun_core, sun_gem, bars]), z_min=0.0)
    solid = apply_magnet_pocket(solid, cx=0.0, cy=20.0, dia=8.2, depth=2.0)
    solid = apply_magnet_pocket(solid, cx=0.0, cy=-20.0, dia=8.2, depth=2.0)
    solid = apply_recessed_stitch_tunnel(solid, cx=-16.0, cy=0.0, bar_width=3.2, bar_thick=1.15, tunnel_w=2.4, tunnel_h=1.25, pocket_len=2.2, axis="y")
    solid = apply_recessed_stitch_tunnel(solid, cx=16.0, cy=0.0, bar_width=3.2, bar_thick=1.15, tunnel_w=2.4, tunnel_h=1.25, pocket_len=2.2, axis="y")
    return _ground(solid)


def c005_h01b_moon_tarot_belt_plaque() -> mf.Manifold:
    """Sciel's Crescent Moon Tarot baroque belt plaque with sculpted crescent, 8-pt star & pearl constellations."""
    Z = 6.4
    frame, z_bay = _sciel_tarot_frame_base(68.0, 92.0, Z)

    # Sweeping C^2 faceted crescent moon arcing around the left half of the tarot dial
    ang_m = np.linspace(math.radians(52.0), math.radians(308.0), 13)
    L_m, R_m = [], []
    r_m = 18.5
    for a in ang_m:
        s = abs(a - math.pi) / math.radians(128.0)
        hw_m = 5.4 * (1.0 - 0.78 * (s ** 1.45)) + 0.9
        ca, sa = math.cos(a), math.sin(a)
        L_m.append([(r_m - hw_m) * ca + 2.0, (r_m - hw_m) * sa])
        R_m.append([(r_m + hw_m) * ca + 2.0, (r_m + hw_m) * sa])
    crescent = build_sculpted_ribbon_mm(
        L_m, R_m,
        prof_baroque_keel(z_foot=z_bay + 0.2, z_peak_fn=lambda t: Z + 0.6 + 1.8 * math.sin(t * math.pi), sharpness=0.72),
        n_s=64, n_u=22, z_base=z_bay - 0.5, min_tip_w_mm=1.2, name="sciel_tarot_moon",
    )

    # Radiant 8-point North Star cradled inside the crescent opening (+X side)
    n_star = make_radial_star_mm(10.5, 0.0, 8, 12.5, 7.8, 4.2, z_base=z_bay - 0.4, z_skirt=z_bay + 0.5, z_valley=Z - 0.1, z_apex=Z + 2.2)
    # 5 orbital pearl constellation beads & delicate baroque crescent filigree frame bars
    const_beads = union_all([
        make_domed_bead_mm(px, py, r, r, z_base=z_bay - 0.3, z_foot=Z - 0.3, z_peak=Z + 1.1, n_ang=16, n_rad=6)
        for (px, py, r) in [(16.0, 17.5, 2.3), (18.5, -15.5, 2.1), (4.0, 26.0, 2.5), (4.0, -26.0, 2.5), (-14.0, 25.0, 1.9)]
    ])
    bars = union_all([
        _chamfered_box(30.0, 3.2, 2.0, bevel=0.45, cx=0.0, cy=33.0, z0=z_bay - 0.2),
        _chamfered_box(30.0, 3.2, 2.0, bevel=0.45, cx=0.0, cy=-33.0, z0=z_bay - 0.2),
    ])

    solid = clip_flat_back(union_all([frame, crescent, n_star, const_beads, bars]), z_min=0.0)
    solid = apply_magnet_pocket(solid, cx=0.0, cy=20.0, dia=8.2, depth=2.0)
    solid = apply_magnet_pocket(solid, cx=0.0, cy=-20.0, dia=8.2, depth=2.0)
    solid = apply_recessed_stitch_tunnel(solid, cx=-16.0, cy=0.0, bar_width=3.2, bar_thick=1.15, tunnel_w=2.4, tunnel_h=1.25, pocket_len=2.2, axis="y")
    solid = apply_recessed_stitch_tunnel(solid, cx=16.0, cy=0.0, bar_width=3.2, bar_thick=1.15, tunnel_w=2.4, tunnel_h=1.25, pocket_len=2.2, axis="y")
    return _ground(solid)


def c005_h02_crescent_solar_hairpin() -> mf.Manifold:
    """Head-contoured crescent-solar filigree hairpin for Sciel."""
    Z = 5.4
    # Sweeping upward crescent cradle + twin baroque wing scrolls
    ang_c = np.linspace(math.radians(-115.0), math.radians(115.0), 13)
    L_c, R_c = [], []
    rc = 22.0
    for a in ang_c:
        s = abs(a) / math.radians(115.0)
        hw_c = 5.2 * (1.0 - 0.76 * (s ** 1.45)) + 1.0
        th = -0.5 * math.pi + a
        ca, sa = math.cos(th), math.sin(th)
        L_c.append([(rc - hw_c) * ca, 18.0 + (rc - hw_c) * sa])
        R_c.append([(rc + hw_c) * ca, 18.0 + (rc + hw_c) * sa])
    cres = build_sculpted_ribbon_mm(
        L_c, R_c,
        prof_baroque_keel(z_foot=2.0, z_peak_fn=lambda t: Z + 0.4 + 1.6 * math.sin(t * math.pi), sharpness=0.70),
        n_s=64, n_u=20, z_base=-0.5, min_tip_w_mm=1.2, name="sciel_hair_cres",
    )

    # Fluted arched brow base & sweeping baroque wing flourishes
    xs = np.linspace(-42.0, 42.0, 13)
    ys = 4.0 * np.cos(0.5 * math.pi * xs / 42.0)
    band = build_sculpted_ribbon_mm(
        np.column_stack([xs, ys - 4.0]), np.column_stack([xs, ys + 4.0]),
        prof_concave_fluted_band(z_foot=1.8, z_rim_in=4.8, z_rim_out=5.0, z_floor=3.7),
        n_s=56, n_u=18, z_base=-0.5, name="sciel_hair_band",
    )
    wing_r = (
        _sculpt_baroque_scroll([(16.0, 3.0), (28.0, 12.0), (39.0, 10.0), (43.0, 3.0)], [2.4, 2.8, 2.2, 1.4], z_foot=1.8, z_peak=Z + 0.2, n_s=36, n_u=14, end_beads=(0.0, 1.8))
        + _beveled_bar_2d((17.0, 4.0), (14.5, 11.0), width=3.8, z_thick=4.4, bevel=0.65)
    )
    # Central faceted 8-point solar sunburst cradled inside crescent
    sun = make_radial_star_mm(0.0, 19.0, 8, 14.5, 9.5, 5.2, z_base=0.0, z_skirt=2.4, z_valley=4.6, z_apex=Z + 2.2)
    stem = _beveled_bar_2d((0.0, 0.0), (0.0, 18.0), width=5.4, z_thick=4.6, bevel=0.75)
    base_gem = make_faceted_diamond_gem_mm(0.0, 2.5, 4.6, 5.8, z_base=1.5, z_girdle=4.6, z_apex=Z + 1.8)

    flat = clip_flat_back_mm(union_all([band, cres, mirror_x_union(wing_r), sun, stem, base_gem]))
    bridges = [
        (-24.0, 2.0, 10.4, 2.6, 8.5, "y"),
        (24.0, 2.0, 10.4, 2.6, 8.5, "y"),
    ]
    return _wrap_curved_with_clean_bridges(flat, r_horiz=82.0, r_vert=135.0, bridges=bridges, base_embed=1.4, max_edge_mm=2.0)


def c005_h03_expedition_33_shoulder_sash_clasp() -> mf.Manifold:
    """Curved shoulder-contoured Expedition '33' sash clasp with baroque scrolls & solar stars."""
    W, H, Z = 82.0, 52.0, 5.6
    z_bay = 3.9
    outer = _subdivide_polygon(np.array([
        [-0.36 * W, -0.5 * H], [0.36 * W, -0.5 * H], [0.50 * W, -0.22 * H],
        [0.50 * W, 0.22 * H], [0.36 * W, 0.5 * H], [-0.36 * W, 0.5 * H],
        [-0.50 * W, 0.22 * H], [-0.50 * W, -0.22 * H],
    ], dtype=np.float64), max_edge=3.2)
    plaque = _beveled_poly(outer, z_thick=Z, bevel=1.4, bot_bevel=0.35, name="sciel_sash_plaque")
    inner = _offset_polygon_inward(outer, 7.0)
    bay_cut = _beveled_poly(inner, z_thick=Z - z_bay + 2.0, bevel=0.55, z_base=z_bay, bot_bevel=0.0, name="sciel_sash_bay")
    num_33 = _extruded_expedition_33(font_size=21.0, z_base=z_bay - 0.35, z_top=Z + 1.0, max_w=42.0, max_h=24.0)

    # Twin scalloped tarot-scroll cheek wings & solar corner stars (mirrored L/R)
    wing_r = (
        _sculpt_baroque_scroll([(26.0, 18.0), (42.0, 16.0), (48.0, 5.0), (42.0, -6.0)], [2.8, 3.2, 2.6, 1.8], z_foot=2.0, z_peak=Z + 0.6, n_s=36, n_u=14, end_beads=(0.0, 1.8))
        + _sculpt_baroque_scroll([(26.0, -18.0), (42.0, -16.0), (48.0, -5.0)], [2.8, 3.0, 2.2], z_foot=2.0, z_peak=Z + 0.5, n_s=28, n_u=14)
        + make_radial_star_mm(33.0, 0.0, 8, 6.2, 4.2, 2.2, z_base=2.0, z_skirt=4.0, z_valley=Z - 0.1, z_apex=Z + 1.4)
    )
    flat = clip_flat_back_mm(union_all([plaque - bay_cut, num_33, mirror_x_union(wing_r)]))
    bridges = [
        (-28.0, 0.0, 14.0, 2.8, 10.5, "x"),
        (28.0, 0.0, 14.0, 2.8, 10.5, "x"),
    ]
    return _wrap_curved_with_clean_bridges(flat, r_horiz=68.0, r_vert=115.0, bridges=bridges, base_embed=1.45, max_edge_mm=2.0)


def c005_p01_tarot_charm_drop() -> mf.Manifold:
    """Miniature beveled Tarot card charm drop with raised solar-diamond relief & top eyelet."""
    W, H, Z = 26.0, 42.0, 4.6
    z_bay = 3.2
    hw, hh = 0.5 * W, 0.5 * H
    outer = _subdivide_polygon(np.array([
        [-hw + 2.5, -hh], [hw - 2.5, -hh], [hw, -hh + 2.5], [hw, hh - 2.5],
        [hw - 2.5, hh], [-hw + 2.5, hh], [-hw, hh - 2.5], [-hw, -hh + 2.5],
    ], dtype=np.float64), max_edge=2.5)
    card = _beveled_poly(outer, z_thick=Z, bevel=0.95, bot_bevel=0.25, name="tarot_charm_card")
    bay = _beveled_poly(_offset_polygon_inward(outer, 3.2), z_thick=2.5, bevel=0.4, z_base=z_bay, bot_bevel=0.0, name="tarot_charm_bay")
    star = make_radial_star_mm(0.0, 0.0, 8, 8.2, 5.2, 2.8, z_base=z_bay - 0.3, z_skirt=z_bay + 0.3, z_valley=Z - 0.2, z_apex=Z + 1.1)
    dots = union_all([
        make_domed_bead_mm(0.0, sy * 13.5, 1.8, 1.8, z_base=z_bay - 0.2, z_foot=Z - 0.3, z_peak=Z + 0.7, n_ang=14, n_rad=5)
        for sy in (-1.0, 1.0)
    ])
    eye = make_jump_ring_eyelet(0.0, hh + 2.6, outer_r=4.2, hole_r=2.0, z_base=0.0, z_top=3.8, bevel=0.65, n_seg=32)
    return _ground(clip_flat_back(union_all([card - bay, star, dots, eye]), z_min=0.0))


def c005_p02_sash_harness_ring() -> mf.Manifold:
    """Beveled faceted baroque harness O-ring with quad cardinal pearl bosses."""
    R_o, R_i, Z = 16.5, 10.5, 5.2
    ang = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
    ring = build_closed_ring_ribbon_mm(
        np.column_stack([R_i * np.cos(ang), R_i * np.sin(ang)]),
        np.column_stack([R_o * np.cos(ang), R_o * np.sin(ang)]),
        prof_baroque_keel(z_foot=1.8, z_peak_fn=Z, sharpness=0.65),
        n_u=20, z_base=-0.4, name="sciel_o_ring",
    )
    bosses = [
        make_domed_bead_mm(13.5 * math.cos(k * math.pi / 2.0), 13.5 * math.sin(k * math.pi / 2.0), 3.0, 3.0, z_base=0.5, z_foot=3.2, z_peak=Z + 0.9, n_ang=18, n_rad=6)
        for k in range(4)
    ]
    return _ground(clip_flat_back(union_all([ring] + bosses), z_min=0.0))


def c005_p03_solar_coat_stud() -> mf.Manifold:
    return _make_baroque_coat_button(dia_mm=18.5, motif="sun", z_thick=5.0)


# ===========================================================================
# 7. C006 — ALICIA (Painted Dessendre)
# ===========================================================================
def _build_alicia_porcelain_mask(with_rig: bool) -> mf.Manifold:
    """
    Adult-wearable mannequin-fitted Porcelain Crack-Line Half-Mask (`IPD = 64 mm`,
    `r_horiz = 78.5 mm`, `r_vert = 128.0 mm`) with sculpted Victorian brow/nose contour,
    asymmetrical porcelain crack-line V-grooves on right brow/cheek, and exact +2 genus
    when `with_rig=True` (2 pre-slotted underside temple elastic bridges)!
    """
    thick = 5.0

    # Graceful Belle Epoque porcelain half-mask Left half-contour (X <= 0)
    # Full arc width = 162 mm (±81 mm), height ~ 104 mm (forehead +54 mm down to sculpted upper-cheek/nose tip -48 mm)
    outer_L = np.array([
        [0.0, 52.0],
        [-22.0, 50.0],
        [-46.0, 44.0],
        [-68.0, 32.0],
        [-79.0, 14.0],
        [-81.0, -4.0],
        [-74.0, -24.0],
        [-58.0, -37.0],
        [-36.0, -40.0],
        [-18.0, -34.0],
        [-10.0, -45.0],
        [0.0, -49.0],
    ], dtype=np.float64)

    # Almond-shaped ergonomic Right eye aperture centered at X = +32 mm (IPD = 64 mm!)
    ang_e = np.linspace(0.0, 2.0 * math.pi, 24, endpoint=False)
    eye_x = 32.0 + 16.5 * np.cos(ang_e)
    eye_y = 6.0 + 9.2 * np.sin(ang_e) + 1.4 * np.sin(2.0 * ang_e)  # subtle cat-eye lift toward temple
    eye_R = np.column_stack([eye_x, eye_y])

    # Sculpted Belle Epoque porcelain relief: nose ridge, graceful brow arches & Victorian hairline beading
    reliefs: list[mf.Manifold] = []
    # Sculpted porcelain nose bridge
    n_L = [(0.0, 34.0), (-6.0, 10.0), (-7.8, -22.0), (-4.5, -39.0), (0.0, -46.0)]
    n_R = [(-x, y) for (x, y) in n_L]
    nose = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            n_L, n_R,
            prof_baroque_keel(z_foot=thick - 0.6, z_peak_fn=lambda s: thick + 1.8 + 2.4 * math.sin(s * math.pi), sharpness=0.52),
            n_s=44, n_u=20, z_base=0.4, min_tip_w_mm=1.4, name="alicia_nose",
        )
    )
    reliefs.append(nose)

    # Subtle Victorian contoured eyebrow arch + cheekbone fillet (mirrored L/R)
    br_ctr = [(10.0, 20.0), (28.0, 26.0), (48.0, 22.0), (64.0, 12.0)]
    br_r = _sculpt_baroque_scroll(br_ctr, [2.2, 2.8, 2.4, 1.4], z_foot=thick - 0.8, z_peak=thick + 1.5, z_base=0.5, sharpness=0.45, n_s=40, n_u=16, name="alicia_brow")
    ch_ctr = [(16.0, -14.0), (36.0, -21.0), (56.0, -19.0), (69.0, -8.0)]
    ch_r = _sculpt_baroque_scroll(ch_ctr, [2.0, 2.6, 2.2, 1.4], z_foot=thick - 0.8, z_peak=thick + 1.2, z_base=0.5, sharpness=0.40, n_s=36, n_u=14, name="alicia_cheek")
    reliefs.append(mirror_x_union(br_r + ch_r))

    # Delicate Victorian crown crest pearl arc along upper forehead border
    for bx in (-42.0, -28.0, -14.0, 0.0, 14.0, 28.0, 42.0):
        by = 47.0 - 0.0042 * (bx * bx)
        r_p = 2.4 if bx == 0.0 else 1.75
        reliefs.append(make_domed_bead_mm(bx, by, r_p, r_p, z_base=1.5, z_foot=thick - 0.3, z_peak=thick + 1.2, n_ang=16, n_rad=6))

    # Build flat mask shell BEFORE dome wrap so we can carve authentic porcelain crack-line V-grooves
    # cleanly onto the flat surface, THEN wrap both mask & bridges with exact +2 genus!
    # We use build_mannequin_fitted_mask_shell directly on a pre-grooved relief? Even better:
    # Let's build the base via build_mannequin_fitted_mask_shell(..., with_rig=with_rig) AND cut
    # the porcelain crack V-grooves in 3D right onto the curved exterior OR use build_mannequin_fitted_mask_shell
    # after computing exact crack grooves? Wait: cutting curved grooves in flat space before wrapping is
    # ultra-clean, OR cutting radial V-grooves directly into the mannequin-fitted shell!
    # Let's check: the prompt explicitly asks for `build_mannequin_fitted_mask_shell` with sculpted crack-line
    # V-grooves & IPD=64 mm, exact +2 genus lock!
    # So we call `build_mannequin_fitted_mask_shell` (which builds the exact rigged/clean pair with +2 genus!)
    # AND then subtract crisp warped porcelain crack-line V-groove cutters strictly into the outer 1.35 mm skin!
    bridges = [(-63.0, -6.0, 10.4, 2.8, 9.6, "y"), (63.0, -6.0, 10.4, 2.8, 9.6, "y")]
    mask = build_mannequin_fitted_mask_shell(
        outer_half_pts_L=outer_L,
        eye_cutout_R=eye_R,
        brow_and_relief_parts=reliefs,
        shell_thick_mm=thick,
        r_horiz=78.5,
        r_vert=128.0,
        bridges=bridges,
        with_rig=with_rig,
        max_edge_mm=2.0,
    )

    # Sculpt crisp branching asymmetrical Porcelain Crack-Line V-groove cutters in flat UV space,
    # warp them with the EXACT SAME 2-axis mannequin parallel-frame mapping (r_horiz=78.5, r_vert=128.0),
    # align Z identically to `mask`, and boolean-subtract strictly from the outer 1.95 mm porcelain face!
    # (Depth = 1.95 mm on a 5.0 mm shell -> 3.05 mm intact solid wall behind every crack -> ZERO breakthrough & EXACT +2 genus!)
    crack_paths = [
        # Main temple-to-cheek fracture running across right eye outer corner (+X side)
        ([(75.0, 23.0), (59.0, 16.5), (50.0, 10.0)], [1.65, 1.35, 0.95]),
        ([(48.0, -4.0), (54.5, -14.5), (47.5, -28.0), (55.0, -37.5)], [1.20, 1.65, 1.40, 1.05]),
        # Secondary branching hairline fork radiating toward right nose/cheekbone
        ([(54.5, -14.5), (38.0, -18.5), (24.0, -24.5), (13.5, -33.0)], [1.30, 1.20, 1.00, 0.75]),
        # Upper right forehead porcelain craze line + short secondary spur
        ([(19.0, 49.0), (24.0, 36.0), (30.5, 24.0), (26.0, 16.0)], [1.55, 1.40, 1.25, 0.90]),
        ([(24.0, 36.0), (38.0, 35.0), (49.0, 30.0)], [1.10, 0.95, 0.75]),
        # Subtle delicate counter-fissure at left temple hairline
        ([(-56.0, 38.0), (-45.5, 28.0), (-39.0, 20.0)], [1.20, 1.05, 0.80]),
    ]
    crack_solids = []
    for c_pts, c_w in crack_paths:
        L_c, R_c = _offset_ribbon_from_centerline(c_pts, c_w)
        # Upright V-keel ribbon in inverted Z, then mirrored Z around `thick` so apex cuts `1.95 mm` deep!
        wedge = build_sculpted_ribbon_mm(
            L_c, R_c,
            prof_baroque_keel(z_foot=0.0, z_peak_fn=1.95, sharpness=0.88),
            n_s=36, n_u=12, z_base=-4.0, min_tip_w_mm=1.0, name="crack_v",
        )
        wedge = wedge.mirror([0.0, 0.0, 1.0]).translate([0.0, 0.0, thick])
        crack_solids.append(wedge)

    # Apply the EXACT same dome warp function used inside `apply_mw99_dome_wrap`!
    # Wait: `apply_mw99_dome_wrap` translates the warped result so its min_z = 0 and XY centered.
    # Let's measure the exact translation offset of `mask` by warping a reference point or matching the un-translated warp!
    def _warp_fn(v):
        x, y, z = float(v[0]), float(v[1]), float(v[2])
        theta = x / 78.5
        ct, st = math.cos(theta), math.sin(theta)
        phi = y / 128.0
        cp, sp = math.cos(phi), math.sin(phi)
        r_lat = 78.5 - 128.0 * (1.0 - cp)
        return [r_lat * st + z * cp * st, 128.0 * sp + z * sp, r_lat * ct - 78.5 + z * cp * ct]

    # Measure the exact Z shift that `build_mannequin_fitted_mask_shell` applied via `apply_mw99_dome_wrap`
    # by checking the warped outer_L boundary z_min vs `mask`'s min_z=0!
    # Notice: if `with_rig=True`, the underside bridges protrude lower than the outer rim, shifting `min_z`!
    # Let's compute the exact shift by finding `mask`'s apex Z at X=0, Y=0 (`z_top_center`) vs `_warp_fn([0, 0, thick])`!
    # Even simpler & 100% EXACT: sample the warped mask's bounding box top/center directly!
    # Wait: `outer_L` is symmetric in X (mean X=0), and `mask` has `tx = -0.5*(bb[0]+bb[3]) = 0`,
    # `ty = -0.5*(bb[1]+bb[4])`, and `tz = -bb_min_z`.
    # Since `mask` is centered in XY and grounded at Z=0, let's find exact `(ty_shift, tz_shift)` by checking
    # the un-translated warped bounding box of the clean/rigged extents:
    # At `X=0, Y=0, Z=thick`, `_warp_fn([0,0,thick]) = [0, 0, thick]`.
    # At `mask`'s X=0, Y=y_top, we know `bb_max_z` of the un-translated warped mask equals `bb[5]` of `mask` + `bb_min_z_raw`!
    # Actually, let's just probe the highest Z of `mask`! Even cleaner: transform the crack cutter using the exact
    # raycast Z surface of `mask`? NO — we know the EXACT un-translated `bb` if we know `bb_raw_max_z`!
    # Wait: the top of the nose peak (`X=0, Y=-5..0, Z=thick+4.2`) ALWAYS determines `bb_max_z` of the mask (both rigged and clean!),
    # because bridges sit on the UNDERSIDE (`Z < 0`), NEVER at `max_z`!
    # AND the outer rim (`Y_max = 52`, `Y_min = -49`) ALWAYS determines `bb_min_y` and `bb_max_y` (bridges are at `Y = -6`)!
    # Let's compute `bb_raw_y` and `bb_raw_max_z` directly from a 10-ms lightweight warp of the clean shell nose+rim?
    # Better yet: warp the `crack_union`, and compute exact `ty_raw` and `tz_raw` from warping `nose` + `outer_L`!
    outer_pts_all = np.vstack([outer_L, np.column_stack([-outer_L[:, 0], outer_L[:, 1]])])
    warped_rim = np.array([_warp_fn([p[0], p[1], 0.0]) for p in outer_pts_all] + [_warp_fn([p[0], p[1], thick]) for p in outer_pts_all])
    ty_shift = -0.5 * (float(warped_rim[:, 1].min()) + float(warped_rim[:, 1].max()))
    # For Z: `mask`'s top Z (`mbb[5]`) corresponds to the warped nose apex!
    nose_warped = nose.refine_to_length(2.5).warp(_warp_fn)
    mbb = mask.bounding_box()
    nbb = nose_warped.bounding_box()
    # Both `mask` and `nose_warped` have the exact same nose peak as global `max_z`!
    tz_shift = float(mbb[5]) - float(nbb[5])

    cracks_warped = union_all(crack_solids).refine_to_length(1.8).warp(_warp_fn).translate([0.0, ty_shift, tz_shift])
    return _ground(mask - cracks_warped, center_xy=True)


def c006_h01a_porcelain_mask_rigged() -> mf.Manifold:
    return _build_alicia_porcelain_mask(with_rig=True)


def c006_h01b_porcelain_mask_clean() -> mf.Manifold:
    return _build_alicia_porcelain_mask(with_rig=False)


def c006_h02_victorian_cameo_brooch() -> mf.Manifold:
    """Victorian Belle Epoque lace-collar cameo brooch with scalloped pearl border & gothic rose-fleur relief."""
    rx, ry, Z = 28.0, 36.0, 7.0
    z_bay = 4.2
    outer = _scalloped_oval_points(rx, ry, n_lobes=20, amp=0.055, n_pts=100)
    frame = _beveled_poly(outer, z_thick=Z, bevel=1.45, bot_bevel=0.35, name="alicia_cameo_frame")
    bay_cut = _beveled_poly(_scalloped_oval_points(0.68 * rx, 0.68 * ry, n_lobes=1, amp=0.0, n_pts=56), z_thick=Z - z_bay + 2.0, bevel=0.55, z_base=z_bay, bot_bevel=0.0, name="alicia_cameo_bay")
    parts: list[mf.Manifold] = [frame - bay_cut]

    # Inner fluted silver oval bezel rim + 20 lace-collar micro-pearls around outer scallops!
    ang = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
    parts.append(
        build_closed_ring_ribbon_mm(
            np.column_stack([0.65 * rx * np.cos(ang), 0.65 * ry * np.sin(ang)]),
            np.column_stack([0.78 * rx * np.cos(ang), 0.78 * ry * np.sin(ang)]),
            prof_concave_fluted_band(z_foot=z_bay, z_rim_in=Z + 0.3, z_rim_out=Z + 0.5, z_floor=Z - 0.5),
            n_u=20, z_base=z_bay - 0.4, name="cameo_inner_ring",
        )
    )
    for k in range(20):
        a = k * (2.0 * math.pi / 20.0)
        parts.append(make_domed_bead_mm(0.89 * rx * math.cos(a), 0.89 * ry * math.sin(a), 1.65, 1.65, z_base=2.2, z_foot=Z - 0.4, z_peak=Z + 0.9, n_ang=14, n_rad=5))

    # Raised sculpted Victorian cameo silhouette (layered gothic rose-fleur emblem inside recessed oval!)
    cameo_fleur = _sculpt_fleur_de_lis(scale=0.88, z_base=z_bay - 0.3, z_foot=z_bay + 0.4, z_peak=Z + 1.5).translate([0.0, -1.0, 0.0])
    parts.append(cameo_fleur)

    # Crown scroll & lower teardrop pendant finial
    crown_r = _sculpt_baroque_scroll([(2.0, ry + 1.0), (10.0, ry + 6.5), (16.0, ry + 2.0), (11.0, ry - 2.0)], [2.0, 2.4, 1.8, 1.2], z_foot=2.0, z_peak=Z + 0.3, n_s=28, n_u=14, end_beads=(0.0, 1.6))
    parts.append(mirror_x_union(crown_r))
    parts.append(make_faceted_diamond_gem_mm(0.0, -(ry + 8.5), 4.8, 8.8, z_base=0.0, z_girdle=3.4, z_apex=Z - 0.2))
    parts.append(_beveled_bar_2d((0.0, -ry + 2.0), (0.0, -(ry + 4.0)), width=4.6, z_thick=4.2, bevel=0.7))

    solid = clip_flat_back(union_all(parts), z_min=0.0)
    solid = apply_brooch_pin_channel(solid, cx=0.0, cy=0.0, length=26.0, width=5.4, depth=1.65)
    solid = apply_magnet_pocket(solid, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground(solid)


def c006_h03_gothic_shoulder_clasp() -> mf.Manifold:
    """Curved Victorian gothic shoulder cape clasp with recessed filigree bay, bold C^2 scrollwork & triple gems."""
    Z = 6.0
    z_bay = 3.8
    # Pointed gothic scalloped arch shoulder clasp silhouette
    pts = _subdivide_polygon(np.array([
        [-45.0, -4.0], [-36.0, -15.0], [-18.0, -20.0], [0.0, -25.0], [18.0, -20.0], [36.0, -15.0], [45.0, -4.0],
        [48.0, 3.0], [36.0, 16.0], [18.0, 21.0], [0.0, 26.0], [-18.0, 21.0], [-36.0, 16.0], [-48.0, 3.0],
    ], dtype=np.float64), max_edge=3.0)
    base = _beveled_poly(pts, z_thick=5.4, bevel=1.3, bot_bevel=0.3, name="alicia_shldr_base")
    bay_cut = _beveled_poly(_offset_polygon_inward(pts, 6.2), z_thick=2.8, bevel=0.55, z_base=z_bay, bot_bevel=0.0, name="alicia_shldr_bay")

    # Proud Victorian pointed-arch acanthus filigree wings + flanking side fleur finials (mirrored L/R)
    sc_u = [(4.0, 20.5), (19.0, 16.5), (34.0, 10.5), (42.5, 3.0)]
    sc_l = [(4.0, -19.5), (19.0, -15.5), (34.0, -9.5), (42.5, -3.0)]
    wing_r = (
        _sculpt_baroque_scroll(sc_u, [2.8, 3.3, 2.8, 2.2], z_foot=z_bay - 0.5, z_peak=Z + 1.8, z_base=0.0, n_s=44, n_u=16)
        + _sculpt_baroque_scroll(sc_l, [2.6, 3.0, 2.6, 2.0], z_foot=z_bay - 0.5, z_peak=Z + 1.5, z_base=0.0, n_s=40, n_u=16)
        + make_faceted_diamond_gem_mm(47.0, 0.0, 8.5, 5.2, z_base=0.0, z_girdle=4.2, z_apex=Z + 1.2)
        + make_domed_bead_mm(39.5, 0.0, 3.2, 3.2, z_base=0.0, z_foot=4.0, z_peak=Z + 1.6, n_ang=18, n_rad=6)
        + make_beveled_diamond_bezel_mm(25.0, 0.0, 6.8, 8.8, 4.8, 6.2, 2.8, 3.6, z_base=1.2, z_skirt=z_bay + 0.5, z_ridge=Z + 1.4, z_groove=z_bay + 0.8)
        + make_faceted_diamond_gem_mm(25.0, 0.0, 2.7, 3.5, z_base=z_bay - 0.5, z_girdle=Z + 0.4, z_apex=Z + 2.4)
        + make_domed_bead_mm(16.0, 11.5, 2.1, 2.1, z_base=1.2, z_foot=z_bay + 0.4, z_peak=Z + 1.4, n_ang=16, n_rad=6)
        + make_domed_bead_mm(16.0, -11.5, 2.1, 2.1, z_base=1.2, z_foot=z_bay + 0.4, z_peak=Z + 1.4, n_ang=16, n_rad=6)
    )
    # Grand central gothic diamond bezel + 4-pt cathedral cross flare
    star_c = make_orthogonal_4pt_star_mm(0.0, 0.0, 15.0, 22.0, 22.0, 5.2, 5.2, z_base=z_bay - 0.8, z_skirt=z_bay + 0.4, z_valley=Z, z_apex=Z + 2.0)
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 10.5, 16.5, 7.6, 12.2, 4.6, 7.6, z_base=1.5, z_skirt=z_bay + 0.6, z_ridge=Z + 2.0, z_groove=z_bay + 0.8)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.5, 7.4, z_base=z_bay - 0.5, z_girdle=Z + 0.8, z_apex=Z + 3.8)

    flat = clip_flat_back_mm(union_all([base - bay_cut, mirror_x_union(wing_r), star_c, bez, gem]))
    bridges = [
        (-26.0, 0.0, 12.0, 2.6, 9.5, "x"),
        (26.0, 0.0, 12.0, 2.6, 9.5, "x"),
    ]
    return _wrap_curved_with_clean_bridges(flat, r_horiz=72.0, r_vert=120.0, bridges=bridges, base_embed=1.4, max_edge_mm=2.2)


def c006_p01_dress_pearl_stud() -> mf.Manifold:
    return _make_baroque_coat_button(dia_mm=18.0, motif="pearl", z_thick=5.0)


def c006_p02_victorian_cuff_button() -> mf.Manifold:
    return _make_baroque_coat_button(dia_mm=16.5, motif="rosette", z_thick=4.8)


def c006_p03_ribbon_drop() -> mf.Manifold:
    """Slender gothic teardrop Victorian ribbon pendant drop with top eyelet."""
    L, W, Z = 36.0, 14.0, 4.8
    pts = _subdivide_polygon(np.array([
        [0.0, 0.45 * L], [0.28 * W, 0.15 * L], [0.50 * W, -0.18 * L],
        [0.32 * W, -0.44 * L], [0.0, -0.55 * L],
        [-0.32 * W, -0.44 * L], [-0.50 * W, -0.18 * L], [-0.28 * W, 0.15 * L],
    ], dtype=np.float64), max_edge=2.0)
    body = _beveled_poly(pts, z_thick=Z, bevel=1.35, bot_bevel=0.3, center_peak_add=0.9, name="alicia_drop")
    pearl = make_domed_bead_mm(0.0, -4.5, 3.6, 5.2, z_base=2.0, z_foot=Z - 0.2, z_peak=Z + 1.8, n_ang=22, n_rad=8)
    eye = make_jump_ring_eyelet(0.0, 0.48 * L + 2.0, outer_r=3.9, hole_r=1.8, z_base=0.0, z_top=3.8, bevel=0.65, n_seg=30)
    return _ground(clip_flat_back(union_all([body, pearl, eye]), z_min=0.0))


# ===========================================================================
# 8. C007 — CLEA (Dessendre)
# ===========================================================================
def c007_h01_belle_epoque_shoulder_epaulet() -> mf.Manifold:
    """Curved sculpted Belle Epoque architectural shoulder epaulet pair with tiered ridges & acanthus rim."""
    # Elongated epaulet: spans X = -62..+62 mm across top of shoulder, Y = -36..+36 mm front-to-back!
    W, H, Z = 124.0, 72.0, 6.2
    hw, hh = 0.5 * W, 0.5 * H
    # Architectural flared shoulder epaulet carapace (tapered neck end -> bold scalloped outer deltoid shield)
    outer = _subdivide_polygon(np.array([
        [-hw, -0.52 * hh], [-0.55 * hw, -0.78 * hh], [0.0, -0.94 * hh],
        [0.55 * hw, -0.78 * hh], [hw, -0.52 * hh],
        [hw + 5.0, 0.0], [hw, 0.52 * hh], [0.55 * hw, 0.78 * hh],
        [0.0, 0.94 * hh], [-0.55 * hw, 0.78 * hh], [-hw, 0.52 * hh], [-hw - 5.0, 0.0],
    ], dtype=np.float64), max_edge=4.0)
    shell = _beveled_poly(outer, z_thick=Z, bevel=1.6, bot_bevel=0.4, name="clea_epaulet_shell")

    # Recessed central architectural field for crisp high-contrast gilded paint wash!
    inner = _offset_polygon_inward(outer, 9.5)
    bay_cut = _beveled_poly(inner, z_thick=2.6, bevel=0.65, z_base=Z - 1.8, bot_bevel=0.0, name="clea_epaulet_bay")
    parts: list[mf.Manifold] = [shell - bay_cut]

    # Raised central longitudinal spine keel & twin swept Belle Epoque chevron ribs
    sp_L = [(-56.0, 0.0), (-26.0, 7.5), (0.0, 9.5), (26.0, 7.5), (56.0, 0.0)]
    sp_R = [(x, -y) for (x, y) in sp_L]
    spine = build_sculpted_ribbon_mm(
        sp_L, sp_R,
        prof_baroque_keel(z_foot=Z - 1.8, z_peak_fn=lambda s: Z + 0.8 + 2.0 * math.sin(s * math.pi), sharpness=0.72),
        n_s=64, n_u=22, z_base=2.0, min_tip_w_mm=1.6, name="clea_ep_spine",
    )
    parts.append(spine)

    # Sweeping baroque acanthus rim scrolls framing front & rear epaulet arches (mirrored X & Y!)
    rim_q1 = _sculpt_baroque_scroll([(6.0, 29.0), (26.0, 25.0), (46.0, 18.0), (58.0, 8.0)], [2.8, 3.4, 2.8, 2.0], z_foot=Z - 1.4, z_peak=Z + 1.4, z_base=2.0, n_s=40, n_u=16, end_beads=(0.0, 2.0))
    rim_q4 = rim_q1.mirror([0.0, 1.0, 0.0])
    parts.append(mirror_x_union(rim_q1 + rim_q4))

    # Central faceted architectural kite-diamond crest & flanking gilt studs
    parts.append(make_beveled_diamond_bezel_mm(0.0, 0.0, 15.0, 11.5, 11.0, 8.2, 6.4, 4.8, z_base=2.0, z_skirt=Z - 0.6, z_ridge=Z + 2.2, z_groove=Z - 0.2))
    parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 6.3, 4.7, z_base=Z - 0.4, z_girdle=Z + 1.4, z_apex=Z + 3.8))
    for sx in (-1.0, 1.0):
        parts.append(make_faceted_diamond_gem_mm(sx * 34.0, 0.0, 7.5, 4.2, z_base=2.0, z_girdle=Z + 0.4, z_apex=Z + 2.2))
        for sy in (-1.0, 1.0):
            parts.append(make_domed_bead_mm(sx * 24.0, sy * 16.0, 2.4, 2.4, z_base=2.0, z_foot=Z - 0.8, z_peak=Z + 1.2, n_ang=16, n_rad=6))

    flat = clip_flat_back_mm(union_all(parts))
    bridges = [
        (-34.0, 0.0, 14.0, 2.8, 10.5, "y"),
        (34.0, 0.0, 14.0, 2.8, 10.5, "y"),
    ]
    return _wrap_curved_with_clean_bridges(flat, r_horiz=74.0, r_vert=112.0, bridges=bridges, base_embed=1.45, max_edge_mm=2.2)


def c007_h02_architectural_collar_torque() -> mf.Manifold:
    """Sharp architectural Belle Epoque collar torque clasp with chevron wings & keystone gem."""
    W, H, Z = 94.0, 40.0, 6.2
    hw = 0.5 * W
    # Sharp chevron-arched architectural collar silhouette
    pts = _subdivide_polygon(np.array([
        [0.0, 18.0], [16.0, 14.0], [34.0, 17.0], [hw, 8.0], [hw - 4.0, -4.0],
        [30.0, -2.0], [14.0, -14.0], [0.0, -20.0],
        [-14.0, -14.0], [-30.0, -2.0], [-hw + 4.0, -4.0], [-hw, 8.0], [-34.0, 17.0], [-16.0, 14.0],
    ], dtype=np.float64), max_edge=3.0)
    base = _beveled_poly(pts, z_thick=4.8, bevel=1.25, bot_bevel=0.35, name="clea_torque_base")

    # Twin swept concave-fluted architectural torque wings (mirrored L/R)
    w_ctr = [(10.0, 2.0), (24.0, 7.0), (38.0, 9.5), (45.0, 4.0)]
    w_L, w_R = _offset_ribbon_from_centerline(w_ctr, [4.6, 5.2, 4.4, 2.2])
    wing_r = build_sculpted_ribbon_mm(
        w_L, w_R,
        prof_concave_fluted_band(z_foot=2.4, z_rim_in=Z + 0.4, z_rim_out=Z + 0.6, z_floor=Z - 0.8),
        n_s=44, n_u=20, z_base=0.0, name="clea_torque_wing",
    )
    # Sharp architectural ridge accents & flanking triangular bezel cuts
    rib_r = _beveled_bar_2d((12.0, -5.0), (34.0, 1.0), width=3.4, z_thick=Z + 0.3, bevel=0.65)
    star_r = make_faceted_diamond_gem_mm(32.0, 7.5, 4.8, 3.2, z_base=2.5, z_girdle=Z + 0.2, z_apex=Z + 1.8, rot_deg=14.0)

    # Central keystone octagonal bezel + tall faceted stone
    bez = make_beveled_diamond_bezel_mm(0.0, -1.0, 11.5, 16.0, 8.4, 11.8, 5.0, 7.2, z_base=0.0, z_skirt=3.6, z_ridge=Z + 1.6, z_groove=4.6)
    gem = make_faceted_diamond_gem_mm(0.0, -1.0, 4.9, 7.0, z_base=3.2, z_girdle=6.4, z_apex=Z + 3.4)

    solid = clip_flat_back(union_all([base, mirror_x_union(wing_r + rib_r + star_r), bez, gem]), z_min=0.0)
    solid = apply_brooch_pin_channel(solid, cx=0.0, cy=1.0, length=28.0, width=5.4, depth=1.65)
    solid = apply_magnet_pocket(solid, cx=-26.0, cy=5.0, dia=6.2, depth=1.9)
    solid = apply_magnet_pocket(solid, cx=26.0, cy=5.0, dia=6.2, depth=1.9)
    return _ground(solid)


def c007_h03_baroque_waist_shield_buckle() -> mf.Manifold:
    """Ornate baroque heater-shield waist buckle with pierced acanthus side ears & dual 28mm strap slots."""
    W, H, Z = 76.0, 66.0, 6.8
    hw, hh = 0.5 * W, 0.5 * H
    z_bay = 4.2
    # Pointed heraldic Belle Epoque shield silhouette
    shield = _subdivide_polygon(np.array([
        [-0.78 * hw, hh], [0.0, hh + 4.0], [0.78 * hw, hh],
        [0.90 * hw, 0.58 * hh], [0.84 * hw, -0.08 * hh],
        [0.52 * hw, -0.68 * hh], [0.0, -hh],
        [-0.52 * hw, -0.68 * hh], [-0.84 * hw, -0.08 * hh], [-0.90 * hw, 0.58 * hh],
    ], dtype=np.float64), max_edge=3.2)
    base = _beveled_poly(shield, z_thick=Z, bevel=1.5, bot_bevel=0.35, name="clea_shield_base")
    inner = _offset_polygon_inward(shield, 7.4)
    bay_cut = _beveled_poly(inner, z_thick=Z - z_bay + 2.0, bevel=0.55, z_base=z_bay, bot_bevel=0.0, name="clea_shield_bay")

    # Side waist-belt strap keeper ears with beveled 28 mm strap slots!
    ear_r = _chamfered_box(16.0, 38.0, Z - 0.8, bevel=1.1, cx=hw + 3.0, cy=4.0, z0=0.0)
    slot_r = _beveled_slot_cutter(5.6, 28.5, 0.0, Z, flare=0.8, cx=hw + 4.5, cy=4.0)

    # Raised architectural Dessendre chevron-diamond crest & flanking baroque scrolls inside shield!
    crest_c = make_orthogonal_4pt_star_mm(0.0, 2.0, 17.5, 22.0, 25.0, 6.0, 6.0, z_base=z_bay - 0.4, z_skirt=z_bay + 0.6, z_valley=Z - 0.1, z_apex=Z + 2.2)
    sc_r = _sculpt_baroque_scroll([(8.0, 22.0), (22.0, 18.0), (24.0, 2.0), (14.0, -14.0)], [2.2, 2.6, 2.2, 1.5], z_foot=z_bay, z_peak=Z + 0.9, z_base=z_bay - 0.4, n_s=36, n_u=14, end_beads=(0.0, 1.6))
    gem = make_faceted_diamond_gem_mm(0.0, 2.0, 5.2, 7.2, z_base=z_bay, z_girdle=Z + 0.8, z_apex=Z + 3.0)

    solid = clip_flat_back(
        (union_all([base - bay_cut, mirror_x_union(ear_r + sc_r), crest_c, gem]) - mirror_x_union(slot_r)),
        z_min=0.0,
    )
    return _ground(solid)


def c007_p01_coat_button() -> mf.Manifold:
    return _make_baroque_coat_button(dia_mm=22.0, motif="diamond", z_thick=5.4)


def c007_p02_geometric_lapel_pin() -> mf.Manifold:
    """Sharp geometric kite-and-chevron lapel pin with rear magnet + click-in pinch-clip slot."""
    W, H, Z = 28.0, 40.0, 5.2
    pts = _subdivide_polygon(np.array([
        [0.0, 0.5 * H], [0.5 * W, 0.14 * H], [0.32 * W, -0.22 * H], [0.0, -0.5 * H],
        [-0.32 * W, -0.22 * H], [-0.5 * W, 0.14 * H],
    ], dtype=np.float64), max_edge=2.5)
    base = _beveled_poly(pts, z_thick=Z, bevel=1.15, bot_bevel=0.3, name="clea_lpin_base")
    chev = _beveled_bar_2d((-9.5, 2.5), (0.0, 11.5), width=3.2, z_thick=Z + 0.9, bevel=0.55)
    gem = make_faceted_diamond_gem_mm(0.0, -2.5, 4.5, 7.2, z_base=2.0, z_girdle=Z + 0.2, z_apex=Z + 2.2)
    pin = clip_flat_back(union_all([base, mirror_x_union(chev), gem]), z_min=0.0)
    pin = apply_click_in_clip_slot(pin, cx=0.0, cy=-1.0, tang_w=5.4, tang_h=2.1, slot_depth_y=10.0, z_floor=1.2, open_dir="+y")
    pin = apply_magnet_pocket(pin, cx=0.0, cy=-7.5, dia=6.2, depth=1.9)
    return _ground(pin)


def c007_p03_boot_clasp() -> mf.Manifold:
    return _make_baroque_strap_buckle(w_mm=46.0, h_mm=36.0, strap_w_mm=22.0, z_thick=5.4, double_prong=False, ornate_ears=True)


# ===========================================================================
# 9. C008 — RENOIR (Dessendre)
# ===========================================================================
def c008_h01_cane_head_heraldic_crest() -> mf.Manifold:
    """Ornate Belle Epoque sculpted cane-head medallion crest (flat-back architectural heraldic crest)."""
    W, H, Z = 72.0, 96.0, 8.2
    z_bay = 4.6
    # Grand Dessendre aristocratic oval-baroque heraldic escutcheon cartouche
    outer = _scalloped_oval_points(34.0, 42.0, n_lobes=12, amp=0.048, n_pts=96)
    base = _beveled_poly(outer, z_thick=Z, bevel=1.8, bot_bevel=0.40, name="renoir_crest_base")
    bay_cut = _beveled_poly(_scalloped_oval_points(24.0, 30.0, n_lobes=1, amp=0.0, n_pts=60), z_thick=Z - z_bay + 2.0, bevel=0.65, z_base=z_bay, bot_bevel=0.0, name="renoir_crest_bay")
    parts: list[mf.Manifold] = [base - bay_cut]

    # Concentric concave-fluted gilded baroque frame wreath
    ang = np.linspace(0.0, 2.0 * math.pi, 72, endpoint=False)
    parts.append(
        build_closed_ring_ribbon_mm(
            np.column_stack([22.5 * np.cos(ang), 28.5 * np.sin(ang)]),
            np.column_stack([29.0 * np.cos(ang), 35.5 * np.sin(ang)]),
            prof_concave_fluted_band(z_foot=z_bay, z_rim_in=Z + 0.5, z_rim_out=Z + 0.7, z_floor=Z - 0.7),
            n_u=22, z_base=z_bay - 0.5, name="renoir_crest_wreath",
        )
    )

    # Grand twin sweeping C^2 acanthus mane volute scrolls hugging the sides (mirrored L/R)
    vol_u = [(14.0, 38.0), (31.0, 34.0), (41.0, 18.0), (39.0, 2.0), (31.0, -4.0)]
    vol_l = [(12.0, -39.0), (29.0, -34.0), (39.0, -18.0), (35.0, -6.0)]
    wing_r = (
        _sculpt_baroque_scroll(vol_u, [3.2, 4.0, 3.6, 2.8, 1.8], z_foot=2.4, z_peak=Z + 1.2, n_s=48, n_u=18, end_beads=(0.0, 2.4))
        + _sculpt_baroque_scroll(vol_l, [3.0, 3.6, 3.0, 2.0], z_foot=2.4, z_peak=Z + 0.9, n_s=40, n_u=16, end_beads=(0.0, 2.0))
    )
    parts.append(mirror_x_union(wing_r))

    # Royal 3-petal Fleur-de-Lis patriarch crown at top (+Y) & sharp finial spire at bottom (-Y)
    parts.append(_sculpt_fleur_de_lis(scale=0.82, z_base=0.0, z_foot=2.4, z_peak=Z + 1.4).translate([0.0, 42.0, 0.0]))
    spire_pts = _subdivide_polygon(np.array([[-11.0, -38.0], [11.0, -38.0], [6.5, -50.0], [0.0, -58.0], [-6.5, -50.0]], dtype=np.float64), max_edge=2.5)
    parts.append(_beveled_poly(spire_pts, z_thick=Z - 1.2, bevel=1.5, bot_bevel=0.35, center_peak_add=1.2, name="renoir_spire"))

    # Centerpiece heraldic 8-point patriarch sunburst & deep V-groove faceted patriarch jewel!
    parts.append(make_radial_star_mm(0.0, 0.0, 8, 21.0, 14.5, 7.5, z_base=z_bay - 0.4, z_skirt=z_bay + 0.6, z_valley=Z - 0.1, z_apex=Z + 2.0))
    parts.append(make_beveled_diamond_bezel_mm(0.0, 0.0, 11.5, 16.0, 8.4, 11.8, 5.2, 7.4, z_base=z_bay, z_skirt=z_bay + 1.0, z_ridge=Z + 2.0, z_groove=Z - 0.2))
    parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 5.1, 7.2, z_base=z_bay + 0.5, z_girdle=Z + 1.0, z_apex=Z + 4.0))

    solid = clip_flat_back(union_all(parts), z_min=0.0)
    solid = apply_brooch_pin_channel(solid, cx=0.0, cy=0.0, length=32.0, width=5.6, depth=1.75)
    solid = apply_magnet_pocket(solid, cx=0.0, cy=18.0, dia=8.2, depth=2.05)
    solid = apply_magnet_pocket(solid, cx=0.0, cy=-18.0, dia=8.2, depth=2.05)
    return _ground(solid)


def c008_h02_gentlemans_pocket_watch_fob() -> mf.Manifold:
    """Grand gentleman's Belle Epoque pocket-watch fob elevating `expedition_fob` with custom baroque scrollwork."""
    # Start from Phase 1 `expedition_fob` without rear mount so we can enrich & mount cleanly
    watch = make_pocket_watch_or_clock_dial(
        dia_mm=56.0, z_thick=9.2, style="expedition_fob", include_hands=True, with_top_bail=True, mount="none",
    )
    wbb = watch.bounding_box()
    # Exact alignment of circular watch dial center to (0, 0): bottom of turned R=28 case sits at -28.5 mm!
    watch = watch.translate([0.0, -(wbb[1] + 28.5), 0.0])

    # Custom Belle Epoque French Baroque acanthus filigree cradle & crown bolster around the watch case (deeply fused!)
    c_r = _sculpt_baroque_scroll([(8.5, -28.0), (23.0, -22.0), (30.5, -7.0), (31.0, 10.0), (23.0, 24.0), (9.0, 29.0)], [3.0, 3.8, 3.6, 3.2, 3.0, 2.4], z_foot=2.4, z_peak=8.4, z_base=-0.4, n_s=52, n_u=18, end_beads=(2.0, 2.0))
    bot_drop = _sculpt_fleur_de_lis(scale=0.52, z_base=0.0, z_foot=2.2, z_peak=7.4).rotate([0.0, 0.0, 180.0]).translate([0.0, -30.0, 0.0])
    # Sculpted baroque crown bolster behind onion winder neck
    neck_scroll = _sculpt_baroque_scroll([(3.0, 28.0), (11.5, 34.0), (13.0, 39.5), (6.0, 41.0)], [2.6, 2.8, 2.2, 1.5], z_foot=2.0, z_peak=6.6, n_s=28, n_u=14, end_beads=(0.0, 1.6))

    solid = clip_flat_back(union_all([watch, mirror_x_union(c_r + neck_scroll), bot_drop]), z_min=0.0)
    solid = apply_brooch_pin_channel(solid, cx=0.0, cy=0.0, length=28.0, width=5.4, depth=1.65)
    solid = apply_magnet_pocket(solid, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground(solid)


def c008_h03_double_breasted_collar_frog() -> mf.Manifold:
    """Aristocratic double-breasted Belle Epoque overcoat collar frog clasp with twin acanthus wings & cameo gem."""
    Z = 6.8
    # Contoured aristocrat collar plaque backing
    pts = _subdivide_polygon(np.array([
        [-60.0, -10.0], [-42.0, -20.0], [-16.0, -15.0], [0.0, -22.0], [16.0, -15.0], [42.0, -20.0], [60.0, -10.0],
        [64.0, 0.0], [60.0, 10.0], [42.0, 20.0], [16.0, 15.0], [0.0, 22.0], [-16.0, 15.0], [-42.0, 20.0], [-60.0, 10.0], [-64.0, 0.0],
    ], dtype=np.float64), max_edge=3.5)
    pad = _beveled_poly(pts, z_thick=4.2, bevel=1.0, bot_bevel=0.3, name="renoir_frog_pad")

    # Twin sweeping grand acanthus overcoat scroll flourishes (mirrored L/R)
    sc_u = [(12.0, 12.0), (30.0, 19.0), (50.0, 14.0), (61.0, 4.0), (50.0, -1.0)]
    sc_l = [(x, -y) for (x, y) in sc_u]
    wing_r = (
        _sculpt_baroque_scroll(sc_u, [3.0, 3.6, 3.2, 2.4, 1.6], z_foot=2.4, z_peak=Z + 0.8, n_s=44, n_u=16, end_beads=(0.0, 2.0))
        + _sculpt_baroque_scroll(sc_l, [3.0, 3.6, 3.2, 2.4, 1.6], z_foot=2.4, z_peak=Z + 0.8, n_s=44, n_u=16, end_beads=(0.0, 2.0))
        + _chamfered_box(36.0, 4.8, Z + 0.6, bevel=0.95, cx=34.0, cy=4.8, z0=0.0)
        + _chamfered_box(36.0, 4.8, Z + 0.6, bevel=0.95, cx=34.0, cy=-4.8, z0=0.0)
        + make_faceted_diamond_gem_mm(42.0, 0.0, 6.2, 4.4, z_base=2.0, z_girdle=Z + 0.2, z_apex=Z + 2.2)
    )

    # Central faceted octagonal Dessendre collar cameo clasp
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 14.0, 18.5, 10.2, 13.8, 6.2, 8.6, z_base=0.0, z_skirt=3.8, z_ridge=Z + 1.8, z_groove=5.0)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.1, 8.4, z_base=3.6, z_girdle=6.8, z_apex=Z + 3.8)
    pearls = union_all([
        make_domed_bead_mm(sx * 18.0, sy * 11.0, 2.2, 2.2, z_base=1.5, z_foot=4.2, z_peak=Z + 1.0, n_ang=16, n_rad=6)
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)
    ])

    solid = clip_flat_back(union_all([pad, mirror_x_union(wing_r), bez, gem, pearls]), z_min=0.0)
    solid = apply_magnet_pocket(solid, cx=-40.0, cy=0.0, dia=8.2, depth=2.0)
    solid = apply_magnet_pocket(solid, cx=40.0, cy=0.0, dia=8.2, depth=2.0)
    solid = apply_recessed_stitch_tunnel(solid, cx=-22.0, cy=0.0, bar_width=3.2, bar_thick=1.15, tunnel_w=2.4, tunnel_h=1.3, pocket_len=2.2, axis="x")
    solid = apply_recessed_stitch_tunnel(solid, cx=22.0, cy=0.0, bar_width=3.2, bar_thick=1.15, tunnel_w=2.4, tunnel_h=1.3, pocket_len=2.2, axis="x")
    return _ground(solid)


def c008_p01_patriarch_coat_button() -> mf.Manifold:
    return _make_baroque_coat_button(dia_mm=24.0, motif="crest", z_thick=5.8)


def c008_p02_aristocratic_cufflink() -> mf.Manifold:
    """Beveled octagonal aristocratic cufflink with recessed diamond crest & rear flush stitch-toggle tunnel."""
    W, H, Z = 25.0, 20.0, 5.4
    z_bay = 3.8
    hw, hh = 0.5 * W, 0.5 * H
    c = 4.2
    pts = _subdivide_polygon(np.array([
        [-hw + c, -hh], [hw - c, -hh], [hw, -hh + c], [hw, hh - c],
        [hw - c, hh], [-hw + c, hh], [-hw, hh - c], [-hw, -hh + c],
    ], dtype=np.float64), max_edge=2.0)
    base = _beveled_poly(pts, z_thick=Z, bevel=1.1, bot_bevel=0.3, name="renoir_cufflink")
    bay = _beveled_poly(_offset_polygon_inward(pts, 3.0), z_thick=2.5, bevel=0.4, z_base=z_bay, bot_bevel=0.0, name="renoir_cl_bay")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.2, 4.6, z_base=z_bay - 0.3, z_girdle=Z + 0.2, z_apex=Z + 1.8)
    cl = clip_flat_back(union_all([base - bay, gem]), z_min=0.0)
    cl = apply_recessed_stitch_tunnel(cl, cx=0.0, cy=0.0, bar_width=3.2, bar_thick=1.15, tunnel_w=2.4, tunnel_h=1.3, pocket_len=2.2, axis="x")
    return _ground(cl)


def c008_p03_dessendre_lapel_medallion() -> mf.Manifold:
    """Round aristocratic Expedition '33' lapel medallion with baroque collar crown & rear brooch/magnet rig."""
    badge = make_chamfered_faction_badge(
        w_mm=44.0, h_mm=44.0, shape="round", z_thick=6.0, recess_depth=1.7,
        emblem_style="numeral", numeral_text="33", mount="none",
    )
    crown = _sculpt_fleur_de_lis(scale=0.42, z_base=0.0, z_foot=2.2, z_peak=6.2).translate([0.0, 24.5, 0.0])
    solid = clip_flat_back(union_all([badge, crown]), z_min=0.0)
    solid = apply_brooch_pin_channel(solid, cx=0.0, cy=0.0, length=26.0, width=5.4, depth=1.65)
    solid = apply_magnet_pocket(solid, cx=0.0, cy=0.0, dia=8.2, depth=1.95)
    return _ground(solid)


def c008_p04_overcoat_belt_slide() -> mf.Manifold:
    """Ornate Belle Epoque rear overcoat half-belt baroque buckle slide (30 mm strap)."""
    return _make_baroque_strap_buckle(w_mm=68.0, h_mm=46.0, strap_w_mm=30.0, z_thick=6.4, double_prong=False, ornate_ears=True)


def c008_p05_watch_chain_tbar() -> mf.Manifold:
    """Authentic 19th-century gentleman's Albert pocket-watch chain T-bar toggle pairing with H02."""
    Z = 6.0
    bar = _chamfered_box(42.0, 7.6, Z, bevel=1.3, cx=0.0, cy=0.0, z0=0.0)
    ends = mirror_x_union(make_domed_bead_mm(22.0, 0.0, 4.6, 4.6, z_base=0.0, z_foot=3.2, z_peak=Z + 1.0, n_ang=20, n_rad=7))
    center_ring = make_jump_ring_eyelet(0.0, -7.8, outer_r=5.8, hole_r=2.8, z_base=0.0, z_top=4.8, bevel=0.8, n_seg=32)
    collar = _chamfered_box(10.0, 9.5, Z + 0.8, bevel=1.1, cx=0.0, cy=0.0, z0=0.0)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 3.6, 3.6, z_base=2.5, z_girdle=Z + 0.4, z_apex=Z + 2.0)
    return _ground(clip_flat_back(union_all([bar, ends, center_ring, collar, gem]), z_min=0.0))


# ===========================================================================
# 10. Complete 8-Character Specifications (`C001`–`C008`)
# ===========================================================================
def build_character_specs() -> list[dict]:
    return [
        {
            "code": "C001",
            "slug": "Maelle",
            "name": "Maelle (Expedition 33)",
            "palette": ["#D8B154", "#242A3E"],
            "notes": (
                "Canonical Belle Epoque Expedition 33 fencer hardware kit: curved bicep-contoured '33' baroque armband plaque (`H01`), "
                "sculpted French fleur-de-lis cravat clasp (`H02`), pierced rapier-belt filigree buckle (`H03`), plus gilded coat buttons, "
                "click-in collar pins, and head-curved baroque hair clip."
            ),
            "parts": [
                {"id": "H01", "slug": "Expedition_33_Baroque_Armband", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": False, "plate_group": "main", "zone": "Left Upper Arm", "mount": "2x Hidden Underside 14mm Elastic Strap Bridges", "builder": c001_h01_expedition_33_armband},
                {"id": "H02", "slug": "Belle_Epoque_Cravat_Fleur_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Neck Cravat / Collar", "mount": "Flush 26mm Brooch Pin Bay + Ø8x2mm Magnet Pocket", "builder": c001_h02_cravat_fleur_clasp},
                {"id": "H03", "slug": "Rapier_Belt_Filigree_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": False, "plate_group": "main", "zone": "Waist Rapier Belt", "mount": "Dual Beveled 25mm Leather Strap Slots", "builder": c001_h03_rapier_belt_buckle},
                {"id": "P01", "slug": "Expedition_Coat_Button_Fleur", "qty": 10, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Expedition Jacket Front", "mount": "Flush Z=0 Recessed Sew-In Stitch Tunnel", "builder": c001_p01_coat_button},
                {"id": "P02", "slug": "Collar_Filigree_Pin", "qty": 2, "curved": False, "symmetric": True, "plate_group": "accent", "zone": "Jacket Collar Lapels", "mount": "Click-In Collar Pinch Slot + Ø6x2mm Magnet Pocket", "builder": c001_p02_collar_pin},
                {"id": "P03", "slug": "Baroque_Hair_Ribbon_Clip", "qty": 1, "curved": True, "needs_supports": True, "symmetric": True, "plate_group": "accent", "zone": "Hair / Ponytail Crown", "mount": "Hidden Underside MW_66 Hair-Clip Bridge", "builder": c001_p03_baroque_hair_clip},
                {"id": "P04", "slug": "Collar_Pinch_Clip_Utility", "qty": 2, "curved": False, "shared_utility": True, "infill_override": "100%", "plate_group": "accent", "zone": "Collar Pin Mount Clip", "mount": "Support-Free Spring U-Clip (Snaps into P02)", "builder": build_click_in_collar_pinch_clip},
            ],
            "flagged": [],
        },
        {
            "code": "C002",
            "slug": "Gustave",
            "name": "Gustave (Expedition 33)",
            "palette": ["#C89F4A", "#383B44"],
            "notes": (
                "Canonical Expedition 33 Lumiere engineer hardware kit: curved modular mechanical prosthetic forearm armor cuff (`H01`) "
                "with exposed clockwork gear bay & twin hydraulic piston rods, matching curved wrist/elbow gear-collar (`H02`), "
                "Belle Epoque wreathed '33' lapel medallion (`H03`), plus gear-rosette coat buttons, harness buckles, and engineer pocket fob."
            ),
            "parts": [
                {"id": "H01", "slug": "Prosthetic_Forearm_Armor_Cuff", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "plate_group": "main", "zone": "Left Mechanical Forearm", "mount": "4x Hidden Underside 14mm Elastic Strap Bridges", "builder": c002_h01_prosthetic_forearm_cuff},
                {"id": "H02", "slug": "Prosthetic_Wrist_Gear_Collar", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "plate_group": "accent", "zone": "Left Wrist / Elbow Joint", "mount": "2x Hidden Underside 14mm Elastic Strap Bridges", "builder": c002_h02_prosthetic_wrist_gear_collar},
                {"id": "H03", "slug": "Expedition_33_Lapel_Medallion", "qty": 1, "hero": True, "curved": False, "symmetric": False, "plate_group": "main", "zone": "Chest Lapel / Sash", "mount": "Flush 30mm Brooch Pin Bay + Ø8x2mm Magnet Pocket", "builder": c002_h03_expedition_33_lapel_medallion},
                {"id": "P01", "slug": "Expedition_Coat_Button_Gear", "qty": 12, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Expedition Coat & Waistcoat", "mount": "Flush Z=0 Recessed Sew-In Stitch Tunnel", "builder": c002_p01_coat_button},
                {"id": "P02", "slug": "Waist_Harness_Buckle", "qty": 2, "curved": False, "symmetric": False, "plate_group": "accent", "zone": "Waist & Thigh Harness", "mount": "Dual Beveled 26mm Leather Strap Slots", "builder": c002_p02_waist_harness_buckle},
                {"id": "P03", "slug": "Engineer_Expedition_Pocket_Fob", "qty": 1, "curved": False, "symmetric": False, "plate_group": "main", "zone": "Waistcoat Chain / Pocket", "mount": "Top Chain Bail + Flush Ø8x2mm Magnet Pocket", "builder": c002_p03_expedition_pocket_fob},
            ],
            "flagged": [
                {
                    "name": "Articulated Mechanical Prosthetic Fingers & Palm",
                    "print_qty": 1,
                    "ref_file": "01_gustave_dokidoki_r_gallery.jpg",
                    "crop_frac": (0.64, 0.49, 0.82, 0.67),
                    "reason": "Multi-joint custom-sized prosthetic hand fingers require anatomical knuckle fitting and dedicated articulated joint engineering beyond static armor cuffs.",
                }
            ],
        },
        {
            "code": "C003",
            "slug": "Lune",
            "name": "Lune (Expedition 33)",
            "palette": ["#D6B258", "#22303C"],
            "notes": (
                "Canonical Expedition 33 arcane scholar hardware kit: faceted 4-element Chroma-Dial chest astrolabe medallion (`H01`), "
                "curved pierced arcane filigree forearm/ankle cuff (`H02`), layered botanical-baroque collar clasp (`H03`), plus "
                "heraldic '33' shield badge, geometric hairpins, and sash ribbon finials."
            ),
            "parts": [
                {"id": "H01", "slug": "Chroma_Dial_Chest_Astrolabe", "qty": 1, "hero": True, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Chest / Tunic Center", "mount": "Flush 30mm Brooch Pin Bay + Ø8x2mm Magnet Pocket", "builder": c003_h01_chroma_dial_astrolabe},
                {"id": "H02", "slug": "Arcane_Filigree_Forearm_Cuff", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "plate_group": "main", "zone": "Forearm / Ankle", "mount": "2x Hidden Underside 12mm Elastic Strap Bridges", "builder": c003_h02_arcane_filigree_cuff},
                {"id": "H03", "slug": "Botanical_Baroque_Collar_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Shoulder / Collar Mantle", "mount": "Flush 28mm Brooch Pin Bay + Twin Z=0 Stitch Tunnels", "builder": c003_h03_botanical_collar_clasp},
                {"id": "P01", "slug": "Expedition_33_Shield_Badge", "qty": 1, "curved": False, "symmetric": False, "plate_group": "main", "zone": "Left Arm / Belt Sash", "mount": "Flush 26mm Brooch Pin Bay + Ø8x2mm Magnet Pocket", "builder": c003_p01_expedition_33_shield_badge},
                {"id": "P02", "slug": "Geometric_Arcane_Hairpin", "qty": 2, "curved": False, "symmetric": True, "plate_group": "accent", "zone": "Hair Sides", "mount": "Flush Z=0 Wide MW_66 Hair-Clip Tunnel", "builder": c003_p02_geometric_hairpin},
                {"id": "P03", "slug": "Sash_Ribbon_Finial_Drop", "qty": 4, "curved": False, "symmetric": True, "plate_group": "accent", "zone": "Sash & Belt Ribbon Tails", "mount": "Top Jump-Ring Eyelet (Bail Only)", "builder": c003_p03_ribbon_finial_drop},
            ],
            "flagged": [],
        },
        {
            "code": "C004",
            "slug": "Verso",
            "name": "Verso (Expedition 33)",
            "palette": ["#C69D48", "#2B2638"],
            "notes": (
                "Canonical Expedition 33 weathered Belle Epoque coat hardware kit: sculpted braided military frog-clasp chest pair (`H01`), "
                "ornate gilded scarf-ring brooch (`H02`), heavy double-prong leather belt buckle (`H03`), plus curved '33' armband emblem, "
                "braided cuff buttons, and tactical boot buckles."
            ),
            "parts": [
                {"id": "H01", "slug": "Baroque_Braided_Frog_Clasp", "qty": 2, "hero": True, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Coat Chest Front", "mount": "Twin Ø8x2mm Magnet Pockets + Twin Z=0 Stitch Tunnels", "builder": c004_h01_braided_frog_clasp},
                {"id": "H02", "slug": "Gilded_Scarf_Ring_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Neck Scarf / Capelet", "mount": "Flush 32mm Brooch Pin Bay + Ø8x2mm Magnet Pocket", "builder": c004_h02_gilded_scarf_ring_brooch},
                {"id": "H03", "slug": "Double_Prong_Leather_Belt_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": False, "plate_group": "accent", "zone": "Main Waist Leather Belt", "mount": "Dual Beveled 38mm Leather Belt Slots", "builder": c004_h03_double_prong_belt_buckle},
                {"id": "H04", "slug": "Gauntlet_Vambrace_Armor_Plate", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "plate_group": "accent", "zone": "Left & Right Forearm Gauntlets", "mount": "4x Hidden Underside 12mm Elastic Strap Bridges", "builder": c004_h04_gauntlet_vambrace_plate},
                {"id": "P01", "slug": "Expedition_33_Armband_Emblem", "qty": 1, "curved": True, "needs_supports": True, "symmetric": False, "plate_group": "main", "zone": "Upper Arm Sleeve", "mount": "2x Hidden Underside 12mm Elastic Strap Bridges", "builder": c004_p01_armband_emblem},
                {"id": "P02", "slug": "Weathered_Coat_Cuff_Button", "qty": 8, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Coat Cuffs & Front", "mount": "Flush Z=0 Recessed Sew-In Stitch Tunnel", "builder": c004_p02_cuff_button},
                {"id": "P03", "slug": "Tactical_Boot_Buckle", "qty": 4, "curved": False, "symmetric": False, "plate_group": "accent", "zone": "Ankle & Shin Boot Straps", "mount": "Dual Beveled 20mm Boot Strap Slots", "builder": c004_p03_boot_buckle},
                {"id": "P04", "slug": "Waist_Sash_Harness_Clasp", "qty": 2, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Purple Waist Sash", "mount": "Beveled 26mm Sash Strap Slot", "builder": c004_p04_waist_sash_clasp},
            ],
            "flagged": [],
        },
        {
            "code": "C005",
            "slug": "Sciel",
            "name": "Sciel (Expedition 33)",
            "palette": ["#DFB54E", "#3B2848"],
            "notes": (
                "Canonical Expedition 33 celestial tarot warrior hardware kit: paired Sun (`H01a`) and Crescent Moon (`H01b`) baroque Tarot "
                "belt cartouche plaques, head-contoured crescent-solar filigree hairpin (`H02`), curved '33' shoulder sash clasp (`H03`), "
                "plus miniature tarot charm drops, harness rings, and solar coat studs."
            ),
            "parts": [
                {"id": "H01a", "slug": "Sun_Tarot_Baroque_Belt_Plaque", "qty": 1, "hero": True, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Waist Sash (Sun Side)", "mount": "Twin Ø8x2mm Magnet Pockets + Twin Z=0 Stitch Tunnels", "builder": c005_h01a_sun_tarot_belt_plaque},
                {"id": "H01b", "slug": "Moon_Tarot_Baroque_Belt_Plaque", "qty": 1, "hero": True, "curved": False, "symmetric": False, "plate_group": "main", "zone": "Waist Sash (Moon Side)", "mount": "Twin Ø8x2mm Magnet Pockets + Twin Z=0 Stitch Tunnels", "builder": c005_h01b_moon_tarot_belt_plaque},
                {"id": "H02", "slug": "Crescent_Solar_Filigree_Hairpin", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "plate_group": "main", "zone": "Hair Crown / Bun", "mount": "2x Hidden Underside MW_66 Hair-Clip Bridges", "builder": c005_h02_crescent_solar_hairpin},
                {"id": "H03", "slug": "Expedition_33_Shoulder_Sash_Clasp", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": False, "plate_group": "main", "zone": "Left Shoulder Guard / Sash", "mount": "2x Hidden Underside 14mm Sash Strap Bridges", "builder": c005_h03_expedition_33_shoulder_sash_clasp},
                {"id": "P01", "slug": "Tarot_Charm_Drop", "qty": 4, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Waist Sash Hanging Charms", "mount": "Top Jump-Ring Eyelet (Bail Only)", "builder": c005_p01_tarot_charm_drop},
                {"id": "P02", "slug": "Sash_Harness_Ring", "qty": 4, "curved": False, "symmetric": True, "plate_group": "accent", "zone": "Belt & Thigh Harness", "mount": "Solid Cast Harness O-Ring", "builder": c005_p02_sash_harness_ring},
                {"id": "P03", "slug": "Solar_Coat_Stud", "qty": 8, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Bodice & Trim", "mount": "Flush Z=0 Recessed Sew-In Stitch Tunnel", "builder": c005_p03_solar_coat_stud},
            ],
            "flagged": [],
        },
        {
            "code": "C006",
            "slug": "Alicia",
            "name": "Alicia (Painted Dessendre)",
            "palette": ["#D8DCE4", "#2B2D34"],
            "notes": (
                "Canonical monochrome Dessendre Victorian hardware kit: adult-wearable 2-axis mannequin-fitted (`IPD = 64 mm`) "
                "Porcelain Crack-Line Half-Mask in both Rigged (`H01a`, 2 pre-slotted temple elastic bridges, exact +2 genus) and "
                "Clean (`H01b`) variants with sculpted porcelain fracture V-grooves, Victorian lace-collar cameo brooch (`H02`), "
                "curved gothic shoulder clasp (`H03`), plus pearl-bezel studs, cuff buttons, and ribbon drops."
            ),
            "parts": [
                {"id": "H01a", "slug": "Porcelain_Crack_Half_Mask_Rigged", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": False, "expected_n_bridges": 2, "plate_group": "main", "zone": "Face (IPD 64mm Mannequin Fit)", "mount": "2x Pre-Slotted Underside Temple Elastic Bridges (+2 Genus)", "builder": c006_h01a_porcelain_mask_rigged},
                {"id": "H01b", "slug": "Porcelain_Crack_Half_Mask_Clean", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": False, "optional_clean": True, "plate_group": "main", "zone": "Face (Display / Custom Rig Clean)", "mount": "Clean Un-Rigged Concave Interior", "builder": c006_h01b_porcelain_mask_clean},
                {"id": "H02", "slug": "Victorian_Lace_Collar_Cameo_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": True, "plate_group": "accent", "zone": "High Lace Collar", "mount": "Flush 26mm Brooch Pin Bay + Ø8x2mm Magnet Pocket", "builder": c006_h02_victorian_cameo_brooch},
                {"id": "H03", "slug": "Gothic_Dessendre_Shoulder_Clasp", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "plate_group": "accent", "zone": "Shoulder Cape / Mantle", "mount": "2x Hidden Underside 12mm Strap Bridges", "builder": c006_h03_gothic_shoulder_clasp},
                {"id": "P01", "slug": "Dress_Pearl_Bezel_Stud", "qty": 10, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Dress Bodice & Trim", "mount": "Flush Z=0 Recessed Sew-In Stitch Tunnel", "builder": c006_p01_dress_pearl_stud},
                {"id": "P02", "slug": "Victorian_Cuff_Button", "qty": 6, "curved": False, "symmetric": True, "plate_group": "accent", "zone": "Sleeve Cuffs", "mount": "Flush Z=0 Recessed Sew-In Stitch Tunnel", "builder": c006_p02_victorian_cuff_button},
                {"id": "P03", "slug": "Lace_Ribbon_Finial_Drop", "qty": 4, "curved": False, "symmetric": True, "plate_group": "accent", "zone": "Collar & Waist Ribbons", "mount": "Top Jump-Ring Eyelet (Bail Only)", "builder": c006_p03_ribbon_drop},
            ],
            "flagged": [],
        },
        {
            "code": "C007",
            "slug": "Clea",
            "name": "Clea (Dessendre)",
            "palette": ["#D4AE56", "#262B36"],
            "notes": (
                "Canonical Dessendre Belle Epoque sculptor-aristocrat hardware kit: curved sculpted shoulder epaulets (`H01`, pair), "
                "sharp architectural collar torque clasp (`H02`), baroque heraldic waist shield buckle (`H03`), plus diamond-bezel coat "
                "buttons, click-in geometric lapel pins, and ankle boot clasps."
            ),
            "parts": [
                {"id": "H01", "slug": "Belle_Epoque_Shoulder_Epaulet", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "plate_group": "main", "zone": "Left & Right Shoulders", "mount": "2x Hidden Underside 14mm Strap Bridges", "builder": c007_h01_belle_epoque_shoulder_epaulet},
                {"id": "H02", "slug": "Architectural_Collar_Torque_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Neckline / Collar Front", "mount": "Flush 28mm Brooch Pin Bay + Twin Ø6x2mm Magnet Pockets", "builder": c007_h02_architectural_collar_torque},
                {"id": "H03", "slug": "Baroque_Waist_Shield_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Waist Corset / Suspender Belt", "mount": "Dual Beveled 28mm Waist Strap Slots", "builder": c007_h03_baroque_waist_shield_buckle},
                {"id": "P01", "slug": "Dessendre_Gilded_Coat_Button", "qty": 10, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Blouse & Waistband Front", "mount": "Flush Z=0 Recessed Sew-In Stitch Tunnel", "builder": c007_p01_coat_button},
                {"id": "P02", "slug": "Geometric_Lapel_Pin", "qty": 2, "curved": False, "symmetric": True, "plate_group": "accent", "zone": "Collar Points", "mount": "Click-In Collar Pinch Slot + Ø6x2mm Magnet Pocket", "builder": c007_p02_geometric_lapel_pin},
                {"id": "P03", "slug": "Sculptor_Boot_Clasp", "qty": 2, "curved": False, "symmetric": False, "plate_group": "accent", "zone": "Ankle Boots", "mount": "Dual Beveled 22mm Boot Strap Slots", "builder": c007_p03_boot_clasp},
                {"id": "P04", "slug": "Collar_Pinch_Clip_Utility", "qty": 2, "curved": False, "shared_utility": True, "infill_override": "100%", "plate_group": "accent", "zone": "Lapel Pin Mount Clip", "mount": "Support-Free Spring U-Clip (Snaps into P02)", "builder": build_click_in_collar_pinch_clip},
            ],
            "flagged": [],
        },
        {
            "code": "C008",
            "slug": "Renoir",
            "name": "Renoir (Dessendre)",
            "palette": ["#C8A24A", "#1E2028"],
            "notes": (
                "Canonical Belle Epoque Dessendre patriarch hardware kit: ornate sculpted cane-head heraldic medallion crest (`H01`, flat-back/mounted), "
                "grand gentleman's baroque pocket-watch fob (`H02`), double-breasted overcoat baroque collar frog clasp (`H03`), plus patriarch "
                "coat buttons, octagonal cufflinks, and round Expedition '33' lapel medallion."
            ),
            "parts": [
                {"id": "H01", "slug": "Cane_Head_Heraldic_Crest_Medallion", "qty": 1, "hero": True, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Cane-Head Mount / Chest Crest", "mount": "Flush 32mm Brooch Pin Bay + Twin Ø8x2mm Magnet Pockets", "builder": c008_h01_cane_head_heraldic_crest},
                {"id": "H02", "slug": "Grand_Gentlemans_Pocket_Watch_Fob", "qty": 1, "hero": True, "curved": False, "symmetric": False, "plate_group": "main", "zone": "Waistcoat Pocket Chain", "mount": "Top Fleur Bail + Flush 28mm Brooch Bay + Ø8x2mm Magnet Pocket", "builder": c008_h02_gentlemans_pocket_watch_fob},
                {"id": "H03", "slug": "Double_Breasted_Collar_Frog_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Overcoat Collar / Chest", "mount": "Twin Ø8x2mm Magnet Pockets + Twin Z=0 Stitch Tunnels", "builder": c008_h03_double_breasted_collar_frog},
                {"id": "P01", "slug": "Patriarch_Coat_Button", "qty": 10, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Double-Breasted Overcoat", "mount": "Flush Z=0 Recessed Sew-In Stitch Tunnel", "builder": c008_p01_patriarch_coat_button},
                {"id": "P02", "slug": "Aristocratic_Cufflink", "qty": 2, "curved": False, "symmetric": True, "plate_group": "accent", "zone": "Dress Shirt Cuffs", "mount": "Flush Z=0 Recessed Sew-In Stitch Tunnel", "builder": c008_p02_aristocratic_cufflink},
                {"id": "P03", "slug": "Dessendre_Lapel_Medallion", "qty": 1, "curved": False, "symmetric": False, "plate_group": "main", "zone": "Overcoat Lapel", "mount": "Flush 26mm Brooch Pin Bay + Ø8x2mm Magnet Pocket", "builder": c008_p03_dessendre_lapel_medallion},
                {"id": "P04", "slug": "Overcoat_HalfBelt_Buckle_Slide", "qty": 1, "curved": False, "symmetric": False, "plate_group": "accent", "zone": "Rear Overcoat Half-Belt", "mount": "Dual Beveled 30mm Half-Belt Strap Slots", "builder": c008_p04_overcoat_belt_slide},
                {"id": "P05", "slug": "Albert_Watch_Chain_TBar_Toggle", "qty": 1, "curved": False, "symmetric": True, "plate_group": "main", "zone": "Waistcoat Buttonhole (Pairs w/ H02)", "mount": "Center Chain Bail (Bail Only)", "builder": c008_p05_watch_chain_tbar},
            ],
            "flagged": [
                {
                    "name": "Full-Length Renoir Walking Cane Shaft (1.05m)",
                    "print_qty": 1,
                    "ref_file": "03_renoir_direct_full_body_cane.jpg",
                    "crop_frac": (0.21, 0.00, 0.80, 0.99),
                    "reason": "Full-length 1.05m prop shaft exceeds wearable garment hardware scope (H01 provides the wearable/mountable heraldic crest medallion).",
                }
            ],
        },
    ]


# ===========================================================================
# 11. Main CLI Orchestrator
# ===========================================================================
def main() -> None:
    parser = argparse.ArgumentParser(description="Build MW_109 Clair Obscur: Expedition 33 (C001-C008)")
    parser.add_argument("--pull-refs", action="store_true", help="Pull/refresh canonical reference images before building")
    parser.add_argument("--pull-refs-only", action="store_true", help="Only pull canonical references and exit")
    parser.add_argument("--only", nargs="+", default=None, help="Subset of character codes to build, e.g. --only C001 C006")
    parser.add_argument("--no-blender", action="store_true", help="Skip Blender renders (debug only)")
    args = parser.parse_args()

    t_start = time.time()
    series_root = get_series_root(SERIES_CODE)
    queries = get_mw109_ref_queries()
    only_set = {c.upper() for c in args.only} if args.only else None

    if args.pull_refs or args.pull_refs_only:
        sel_q = [q for q in queries if (only_set is None or q.code.upper() in only_set)]
        proof_out = Path(tempfile.gettempdir()) / "mw109_e33_refs_proof.png"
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
    print(f"[MW_109 SERIES INDEX] {idx_md}")
    print(
        f"[MW_109 DISTINCTNESS] passed={dist['passed']} | chars={dist['characters_scanned']} | "
        f"heroes={dist['heroes_scanned']} | duplicates={len(dist['duplicates'])}"
    )
    if not dist["passed"]:
        raise RuntimeError(f"MW_109 DISTINCTNESS FAILED: {dist['duplicates']}")

    print(f"\nCompleted {len(results)} characters in {time.time() - t_start:.1f}s:")
    for r in results:
        b3 = r.get("bambu_3mf_profile") or {}
        print(
            f"  {r['project_id']} {r['character']:28s} | {r['total_unique_stls']:2d} STLs | "
            f"{r['total_printed_pieces']:2d} pcs | ~{r['total_full_costume_pla_g']:5.1f}g | "
            f"{b3.get('plate_count', '?')} plates | QA={'PASS' if r.get('qa_audit', {}).get('passed') else 'FAIL'}"
        )


if __name__ == "__main__":
    main()
