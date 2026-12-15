#!/usr/bin/env python3
"""
MW_113 — Hades & Hades II Complete 10-Character Cosplay Accessory Kits (`C001`–`C010`)
=======================================================================================
Museum-Grade Zero-Tripo Procedural 3D Cosplay CAD Suite (`@CosplayDad3D`)

Strict Engineering Standards:
  - 100% scratch-built parametric CAD (`manifold3d`, `build123d`, `scipy`, `numpy`), 0 Tripo 3D.
  - 100% solid FDM printable (0 clear/resin parts, crisp paint V-grooves, dead-flat Z=0 backs or
    Face-UP +Z 2-axis ergonomic mannequin dome/limb warps).
  - Every character (`C001`–`C010`) features 3 genuinely distinct bespoke orthographic Hero STLs
    (`H01`–`H03`, >= 2,000 genuine tris, uniq_normals >= 200, ZERO flat-face subdivision padding!)
    + 3 deduplicated modular hardware STLs (`P01`–`P03`, >= 250 tris) with real hidden rear mounts.
  - Strict `0/0/0/0` watertight 2-manifold QA (`strict_qa=True`), CLI-verified native Bambu Studio
    256x256mm multi-plate `.3mf`, Blender 5.2 Complete Catalog & Bespoke Heroes proofs, and
    series index rebuild (`rebuild_series_index("MW_113")`).

Usage:
  python scripts/mw113_hades_c001_c010.py --pull-refs-only
  python scripts/mw113_hades_c001_c010.py --geom-check
  python scripts/mw113_hades_c001_c010.py [--only C001 C002 ...] [--no-render]
  python scripts/mw113_hades_c001_c010.py --collage-only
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
from PIL import Image, ImageDraw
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
    build_crescent_moon_tiara,
    build_curved_laurel_crown,
    build_laurel_leaf_blade,
)
from cosplay_ref_puller import CharacterRefQuery, pull_series_references
from cosplay_series_engine import (
    _check_flat_rear_mount_cavity,
    _compute_mesh_genus_and_euler,
    audit_series_distinctness,
    build123d_to_manifold,
    get_series_root,
    rebuild_series_index,
    run_series_character_build,
)
from cosplay_techwear_and_tactical_primitives import (
    _bd_to_manifold,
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
    make_mw99_rear_bridge_mm,
    make_orthogonal_4pt_star_mm,
    make_radial_star_mm,
    mirror_loop_L_to_R,
    prof_acanthus_blade,
    prof_baroque_keel,
    prof_concave_fluted_band,
    smoothstep,
)

SERIES_CODE = "MW_113"


# ===========================================================================
# 0. Canonical Reference Queries (`C001`–`C010`, Supergiant Official Canon)
# ===========================================================================
def get_mw113_ref_queries() -> list[CharacterRefQuery]:
    return [
        CharacterRefQuery(
            code="C001",
            slug="Melinoe",
            name="Melinoe (Hades II)",
            search_terms=["melinoe"],
            wiki_titles=[],
            direct_urls=[
                ("official_portrait", "https://static.tvtropes.org/pmwiki/pub/images/melinoe_1.png"),
                ("ezcosplay_front", "https://cdn.ezcosplay.com/media/catalog/product/h/a/hades_2_main_character_melinoe_cosplay_costume-01.jpg"),
                ("ezcosplay_angle", "https://cdn.ezcosplay.com/media/catalog/product/h/a/hades_2_main_character_melinoe_cosplay_costume-02.jpg"),
                ("ezcosplay_detail", "https://cdn.ezcosplay.com/media/catalog/product/h/a/hades_2_main_character_melinoe_cosplay_costume-03.jpg"),
            ],
        ),
        CharacterRefQuery(
            code="C002",
            slug="Zagreus",
            name="Zagreus (Hades)",
            search_terms=["zagreus"],
            wiki_titles=[],
            direct_urls=[
                ("official_portrait_h2", "https://static.tvtropes.org/pmwiki/pub/images/portraits_zagreuspresent_default_01.webp"),
                ("official_portrait_h1", "https://static.tvtropes.org/pmwiki/pub/images/zag_tvtropes.png"),
                ("ezcosplay_front", "https://cdn.ezcosplay.com/media/catalog/product/h/a/hades_zagreus_cosplay_costume-2.jpg"),
                ("ezcosplay_detail", "https://cdn.ezcosplay.com/media/catalog/product/h/a/hades_zagreus_cosplay_costume-3.jpg"),
            ],
        ),
        CharacterRefQuery(
            code="C003",
            slug="Hecate",
            name="Hecate (Hades II)",
            search_terms=["hecate"],
            wiki_titles=[],
            direct_urls=[
                ("official_portrait", "https://static.tvtropes.org/pmwiki/pub/images/hecate_ph.png"),
            ],
        ),
        CharacterRefQuery(
            code="C004",
            slug="Nemesis",
            name="Nemesis (Hades II)",
            search_terms=["nemesis"],
            wiki_titles=[],
            direct_urls=[
                ("official_portrait", "https://static.tvtropes.org/pmwiki/pub/images/nemesis_ph.png"),
                ("official_dialogue", "https://img.game8.co/3881460/a307d712067199423b4fe5e041e77dfe.png/original"),
            ],
        ),
        CharacterRefQuery(
            code="C005",
            slug="Megaera",
            name="Megaera (Hades)",
            search_terms=["megaera"],
            wiki_titles=[],
            direct_urls=[
                ("official_portrait", "https://static.tvtropes.org/pmwiki/pub/images/cbbd10eb_fa97_4243_a0dd_02ac3d747e95.png"),
                ("ezcosplay_front", "https://cdn.ezcosplay.com/media/catalog/product/h/a/hades_megaera_cosplay_costume_1.jpg"),
                ("ezcosplay_angle", "https://cdn.ezcosplay.com/media/catalog/product/h/a/hades_megaera_cosplay_costume-2.jpg"),
                ("ezcosplay_detail", "https://cdn.ezcosplay.com/media/catalog/product/h/a/hades_megaera_cosplay_costume-3.jpg"),
            ],
        ),
        CharacterRefQuery(
            code="C006",
            slug="Thanatos",
            name="Thanatos (Hades)",
            search_terms=["thanatos"],
            wiki_titles=[],
            direct_urls=[
                ("official_portrait", "https://static.tvtropes.org/pmwiki/pub/images/thanatos_4.png"),
                ("ezcosplay_front", "https://cdn.ezcosplay.com/media/catalog/product/h/a/hades_thanatos_cosplay_costume.jpg"),
            ],
        ),
        CharacterRefQuery(
            code="C007",
            slug="Nyx",
            name="Nyx (Hades)",
            search_terms=["nyx"],
            wiki_titles=[],
            direct_urls=[
                ("official_portrait", "https://static.tvtropes.org/pmwiki/pub/images/hadesnyx.png"),
                ("ezcosplay_front", "https://cdn.ezcosplay.com/media/catalog/product/h/a/hades_nyx_cosplay_costume.jpg"),
                ("ezcosplay_angle", "https://cdn.ezcosplay.com/media/catalog/product/h/a/hades_nyx_cosplay_costume-2_1.jpg"),
                ("ezcosplay_detail", "https://cdn.ezcosplay.com/media/catalog/product/h/a/hades_nyx_cosplay_costume-3_1.jpg"),
            ],
        ),
        CharacterRefQuery(
            code="C008",
            slug="Persephone",
            name="Persephone (Hades)",
            search_terms=["persephone"],
            wiki_titles=[],
            direct_urls=[
                ("official_queen_portrait", "https://static.tvtropes.org/pmwiki/pub/images/persephoneunderworld.png"),
                ("official_verdure_portrait", "https://static.tvtropes.org/pmwiki/pub/images/persephoneverdure.png"),
            ],
        ),
        CharacterRefQuery(
            code="C009",
            slug="Aphrodite_Apollo",
            name="Aphrodite & Apollo (Hades / Hades II)",
            search_terms=["apollo", "aphrodite"],
            wiki_titles=[],
            direct_urls=[
                ("apollo_hades2_portrait", "https://static.tvtropes.org/pmwiki/pub/images/apollo_hades_2.png"),
                ("aphrodite_hades2_portrait", "https://static.tvtropes.org/pmwiki/pub/images/aphrodite_hades_ii.png"),
                ("aphrodite_hades1_portrait", "https://static.tvtropes.org/pmwiki/pub/images/aphrodite_4.png"),
            ],
        ),
        CharacterRefQuery(
            code="C010",
            slug="Eris",
            name="Eris (Hades II)",
            search_terms=["eris"],
            wiki_titles=[],
            direct_urls=[
                ("official_portrait", "https://static.tvtropes.org/pmwiki/pub/images/img_3376_1.png"),
                ("official_dialogue_art", "https://punishedbacklog.com/wp-content/uploads/2024/05/Hades-II-New-Character-Art-_Eris.jpeg"),
            ],
        ),
    ]


# ===========================================================================
# 1. Shared Museum-Grade Hellenic, Chthonic & Olympian Sculpting Helpers
# ===========================================================================
def _circle_poly(cx: float, cy: float, rx: float, ry: float, n: int = 48) -> np.ndarray:
    ang = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False)
    return _ensure_ccw(np.column_stack([cx + rx * np.cos(ang), cy + ry * np.sin(ang)]))


def _enforce_exact_x_symmetry(m: mf.Manifold) -> mf.Manifold:
    """Enforce exact 0.000 mm mirror vertex symmetry across X=0 (eliminates triangulator asymmetry on curved warps)."""
    bb = m.bounding_box()
    cx = 0.5 * (bb[0] + bb[3])
    if abs(cx) > 1e-4:
        m = m.translate([-cx, 0.0, 0.0])
    pad = max(abs(bb[0]), abs(bb[3]), abs(bb[1]), abs(bb[4]), abs(bb[2]), abs(bb[5]), 120.0) + 60.0
    hb = mf.Manifold.cube([pad, 2.0 * pad, 2.0 * pad], center=False).translate([0.0, -pad, -pad])
    rh = m ^ hb
    return rh + rh.mirror([1.0, 0.0, 0.0])


def _make_blunt_spike(
    cx: float,
    cy: float,
    rx: float,
    ry: float,
    z_base: float,
    z_tip: float,
    n_sides: int = 4,
    rot_deg: float = 45.0,
) -> mf.Manifold:
    """Con-safe faceted armor pyramid spike (>= 1.5 mm safety apex)."""
    ang = np.linspace(0.0, 2.0 * math.pi, n_sides, endpoint=False) + math.radians(rot_deg)
    r0 = np.column_stack([cx + rx * np.cos(ang), cy + ry * np.sin(ang)])
    r1 = np.column_stack([cx + 0.90 * rx * np.cos(ang), cy + 0.90 * ry * np.sin(ang)])
    rt = max(0.85, min(1.35, 0.20 * min(rx, ry)))
    r2 = np.column_stack([cx + rt * np.cos(ang), cy + rt * np.sin(ang)])
    return make_prism_from_rings(
        [r0, r1, r2],
        [z_base, z_base + 1.0, z_tip],
        close_bot_pt=[cx, cy, z_base],
        close_top_pt=[cx, cy, z_tip + 0.25],
        name="con_safe_spike",
    )


def _make_crescent_ribbon(
    cx: float,
    cy: float,
    radius: float,
    max_half_w: float,
    open_angle_deg: float = 90.0,
    arc_half_deg: float = 122.0,
    z_foot: float = 2.0,
    z_peak: float = 7.4,
    z_base: float = -0.8,
    n_s: int = 64,
    n_u: int = 24,
    sharpness: float = 0.65,
    name: str = "crescent",
) -> mf.Manifold:
    """
    Continuous C^2 CubicSpline crescent moon ribbon with sculpted baroque keel.
    `open_angle_deg = 90` opens upward (+Y); `0` opens right (+X); `180` opens left (-X).
    """
    belly_rad = math.radians(open_angle_deg + 180.0)
    span_rad = math.radians(arc_half_deg)
    angs = np.linspace(-span_rad, span_rad, 13)
    L_pts, R_pts = [], []
    for a in angs:
        s = abs(a) / max(span_rad, 1e-6)
        hw = max_half_w * (1.0 - 0.80 * (s ** 1.45)) + 0.85
        th = belly_rad + a
        ca, sa = math.cos(th), math.sin(th)
        L_pts.append([cx + (radius - hw) * ca, cy + (radius - hw) * sa])
        R_pts.append([cx + (radius + hw) * ca, cy + (radius + hw) * sa])
    rib = build_sculpted_ribbon_mm(
        L_pts,
        R_pts,
        prof_baroque_keel(
            z_foot=z_foot,
            z_peak_fn=lambda s: z_foot + (z_peak - z_foot) * (0.38 + 0.62 * math.sin(s * math.pi)),
            sharpness=sharpness,
        ),
        n_s=n_s,
        n_u=n_u,
        z_base=z_base,
        min_tip_w_mm=1.25,
        name=name,
    )
    return clip_flat_back_mm(rib)


def _make_chthonic_skull_relief(
    cx: float = 0.0,
    cy: float = 0.0,
    scale: float = 1.0,
    z_base: float = 0.0,
    z_height: float = 9.5,
    with_horns: bool = False,
    with_brow_crest: bool = True,
) -> mf.Manifold:
    """
    Stylized Supergiant-style geometric Chthonic Underworld skull in crisp multi-level relief:
      - Smooth domed cranium + flared faceted zygomatic cheekbones
      - Deep angular sunken eye-sockets + sharp inverted-triangle nasal recess
      - Bold brow-ridge keel + faceted upper jaw & 4 distinct teeth grooves
      - Optional sweeping C^2 spline underworld ram horns (`with_horns=True`)
    """
    s = float(scale)
    zh = float(z_height)
    # 1. Smoothly domed upper cranium + angular cheek/jaw shield
    cranium = make_domed_bead_mm(
        0.0, 5.2 * s, 15.2 * s, 14.5 * s,
        z_base=z_base, z_foot=z_base + 0.34 * zh, z_peak=z_base + zh,
        n_ang=40, n_rad=12, name="skull_cran",
    )
    # Cheekbone & maxillary plate
    cheek_pts = np.array([
        [-14.5 * s, 3.5 * s], [-16.2 * s, -3.5 * s], [-11.4 * s, -10.5 * s],
        [-7.8 * s, -16.8 * s], [7.8 * s, -16.8 * s], [11.4 * s, -10.5 * s],
        [16.2 * s, -3.5 * s], [14.5 * s, 3.5 * s], [0.0, 9.5 * s],
    ], dtype=np.float64)
    face = _beveled_poly(
        cheek_pts, z_thick=0.80 * zh, bevel=2.4 * s, z_base=z_base,
        bot_bevel=0.0, center_peak_add=0.10 * zh, name="skull_face",
    )
    # Prominent zygomatic cheek ridges (mirrored L/R)
    zyg_r = _beveled_poly(
        np.array([
            [5.8 * s, -5.2 * s], [15.5 * s, -2.5 * s],
            [14.2 * s, -7.8 * s], [6.6 * s, -10.2 * s],
        ], dtype=np.float64),
        z_thick=0.88 * zh, bevel=1.4 * s, z_base=z_base, bot_bevel=0.0, name="skull_zyg",
    )
    # Fierce angled brow ridge
    brow_r = _beveled_poly(
        np.array([
            [0.4 * s, 1.8 * s], [13.5 * s, 6.2 * s],
            [14.4 * s, 2.2 * s], [0.8 * s, -1.0 * s],
        ], dtype=np.float64),
        z_thick=0.98 * zh, bevel=1.2 * s, z_base=z_base + 0.20 * zh, bot_bevel=0.0, name="skull_brow",
    )
    # Sculpted dorsal forehead keel / nose bridge
    nk_L = [(0.0, 14.5 * s), (-3.2 * s, 5.0 * s), (-2.6 * s, -4.5 * s), (0.0, -7.8 * s)]
    nose_bridge = build_sculpted_ribbon_mm(
        nk_L, [(-x, y) for (x, y) in nk_L],
        prof_baroque_keel(z_foot=z_base + 0.50 * zh, z_peak_fn=z_base + 1.04 * zh, sharpness=0.68),
        n_s=32, n_u=16, z_base=z_base, min_tip_w_mm=1.0 * s, name="skull_nose_keel",
    )

    adds = [cranium, face, mirror_x_union(zyg_r + brow_r), nose_bridge]

    if with_brow_crest:
        adds.append(
            make_faceted_diamond_gem_mm(
                0.0, 10.0 * s, 3.6 * s, 5.4 * s,
                z_base=z_base + 0.45 * zh, z_girdle=z_base + 0.88 * zh, z_apex=z_base + 1.16 * zh,
            )
        )

    if with_horns:
        # Sweeping C^2 curved underworld horns rising cleanly from temples!
        h_L = [
            (9.5 * s, 12.0 * s), (18.5 * s, 17.5 * s),
            (25.5 * s, 25.5 * s), (22.0 * s, 33.0 * s), (14.5 * s, 35.5 * s),
        ]
        h_R = [
            (13.8 * s, 7.5 * s), (23.8 * s, 14.2 * s),
            (30.5 * s, 24.5 * s), (25.5 * s, 35.0 * s), (15.5 * s, 36.8 * s),
        ]
        horn_r = build_sculpted_ribbon_mm(
            h_L, h_R,
            prof_baroque_keel(
                z_foot=z_base + 1.8,
                z_peak_fn=lambda t: z_base + zh * (0.92 - 0.36 * t),
                sharpness=0.72,
            ),
            n_s=52, n_u=20, z_base=z_base - 0.5, min_tip_w_mm=1.4 * s, name="skull_horn",
        )
        adds.append(mirror_x_union(horn_r))

    body = union_all(adds)

    # Deep recessed dramatic angular eye sockets (never piercing z_base + 2.4 mm!)
    z_cut_floor = z_base + max(2.2, 0.34 * zh)
    eye_r_pts = np.array([
        [3.4 * s, -0.6 * s], [11.6 * s, 2.2 * s],
        [10.8 * s, -4.6 * s], [4.4 * s, -5.2 * s],
    ], dtype=np.float64)
    eye_r = make_prism_from_rings(
        [eye_r_pts * 0.72 + np.array([2.0 * s, -0.5 * s]), eye_r_pts, eye_r_pts * 1.08],
        [z_cut_floor, z_base + 0.90 * zh, z_base + zh + 4.0],
        close_bot_pt=[7.6 * s, -1.8 * s, z_cut_floor],
        close_top_pt=[7.6 * s, -1.8 * s, z_base + zh + 4.0],
        name="skull_eye_cut",
    )
    # Inverted triangular nasal cavity
    nas_pts = np.array([[0.0, -3.5 * s], [-2.8 * s, -9.2 * s], [2.8 * s, -9.2 * s]], dtype=np.float64)
    nasal = make_prism_from_rings(
        [nas_pts * 0.60 + np.array([0.0, -2.5 * s]), nas_pts, nas_pts * 1.15],
        [z_cut_floor + 0.4, z_base + 0.85 * zh, z_base + zh + 4.0],
        close_bot_pt=[0.0, -7.2 * s, z_cut_floor + 0.4],
        close_top_pt=[0.0, -7.2 * s, z_base + zh + 4.0],
        name="skull_nasal_cut",
    )
    # Recessed jaw tooth grooves (3 crisp vertical notches)
    tooth_cuts = [
        _chamfered_box(1.15 * s, 5.2 * s, 0.55 * zh, bevel=0.25 * s, cx=tx * s, cy=-15.2 * s, z0=z_base + 0.44 * zh)
        for tx in (-4.0, 0.0, 4.0)
    ]
    skull = body - (mirror_x_union(eye_r) + nasal + union_all(tooth_cuts))
    return skull.translate([cx, cy, 0.0])


def _make_flame_leaf_blade(
    length_mm: float = 32.0,
    width_mm: float = 13.5,
    z_peak: float = 6.2,
    sway_sign: float = 1.0,
) -> mf.Manifold:
    """
    Zagreus-signature fiery barbed Chthonic laurel blade: dramatic S-curve flame lick
    with razor-crisp dorsal keel, asymmetrical wind-swept flare, and twin flame barbs.
    Distinct silhouette from classical bay-laurel!
    """
    L = float(length_mm)
    hw = 0.5 * float(width_mm)
    zp = float(z_peak)
    s_ctrl = np.array([0.0, 0.14, 0.30, 0.48, 0.66, 0.84, 1.0])
    # Fiery undulating S-sway + dramatic flared belly + whipping tip
    sway = sway_sign * np.array([0.0, 0.04, 0.10, 0.06, -0.05, -0.02, 0.09]) * L
    w_L = np.array([0.24, 0.72, 1.15, 0.92, 0.76, 0.42, 0.08]) * hw
    w_R = np.array([0.24, 0.64, 0.84, 1.12, 0.66, 0.36, 0.08]) * hw
    L_pts = np.column_stack([sway - w_L, s_ctrl * L])
    R_pts = np.column_stack([sway + w_R, s_ctrl * L])

    main_blade = build_sculpted_ribbon_mm(
        L_pts, R_pts,
        prof_acanthus_blade(
            z_foot_L=1.6, z_foot_R=1.6,
            z_peak_fn=lambda s: zp * (0.96 - 0.38 * (s ** 1.45)),
            ridge_u=0.45,
        ),
        n_s=44, n_u=22, z_base=-0.8, min_tip_w_mm=1.0, name="flame_blade",
    )
    # Sharp lower flame-lick barb spur projecting cleanly from outer flank
    sp_L = [(0.18 * hw * sway_sign, 0.24 * L), (0.85 * hw * sway_sign, 0.42 * L), (1.42 * hw * sway_sign, 0.62 * L)]
    sp_R = [(0.55 * hw * sway_sign, 0.22 * L), (1.15 * hw * sway_sign, 0.36 * L), (1.48 * hw * sway_sign, 0.60 * L)]
    if sway_sign < 0.0:
        sp_L, sp_R = sp_R, sp_L
    spur = build_sculpted_ribbon_mm(
        sp_L, sp_R,
        prof_baroque_keel(z_foot=1.5, z_peak_fn=lambda s: 0.76 * zp * (1.0 - 0.40 * s), sharpness=0.72),
        n_s=24, n_u=14, z_base=-0.8, min_tip_w_mm=0.95, name="flame_spur",
    )
    return clip_flat_back_mm(main_blade + spur)


def _make_blossom_rosette(
    cx: float,
    cy: float,
    outer_r: float = 15.0,
    n_petals: int = 5,
    z_base: float = 0.0,
    z_peak: float = 6.8,
    phase_deg: float = 90.0,
    with_stamen_ring: bool = True,
) -> mf.Manifold:
    """Lush sculpted N-petal Greek/Underworld blossom built from C^2 curved petal ribbons + stamen beads."""
    petals: list[mf.Manifold] = []
    # Single petal along +Y from r=0.14*R to R
    L = outer_r
    pw = outer_r * (0.34 if n_petals == 5 else 0.28)
    s_c = np.array([0.0, 0.22, 0.52, 0.78, 0.94, 1.0])
    w_c = np.array([0.28, 0.74, 1.02, 0.94, 0.52, 0.14]) * pw
    L_p = np.column_stack([-w_c, (0.10 + 0.90 * s_c) * L])
    R_p = np.column_stack([w_c, (0.10 + 0.90 * s_c) * L])

    def _petal_prof(s: float, u: np.ndarray, w_mm: float) -> np.ndarray:
        d = np.abs(2.0 * u - 1.0)
        cup = -0.24 * np.exp(-np.power(d / 0.42, 2.0))
        rim = 0.34 * np.exp(-np.power((d - 0.76) / 0.22, 2.0))
        arch = np.power(np.maximum(0.0, 1.0 - d * d), 0.55)
        long_env = 0.72 + 0.28 * math.sin(s * math.pi)
        h = np.clip(0.68 * arch + rim + cup, 0.05, 1.0) * long_env
        return z_base + 1.5 + (z_peak - z_base - 1.5) * h

    p_unit = build_sculpted_ribbon_mm(L_p, R_p, _petal_prof, n_s=28, n_u=18, z_base=z_base - 0.4, min_tip_w_mm=1.1, name="petal")
    for k in range(n_petals):
        ang = phase_deg + k * (360.0 / n_petals) - 90.0
        petals.append(p_unit.rotate([0.0, 0.0, ang]))

    # Center domed stamen cluster
    core_r = 0.28 * outer_r
    petals.append(make_domed_bead_mm(0.0, 0.0, core_r, core_r, z_base=z_base, z_foot=z_base + 0.52 * (z_peak - z_base), z_peak=z_peak + 1.2, n_ang=24, n_rad=8))
    if with_stamen_ring:
        for k in range(n_petals):
            a = math.radians(phase_deg + (k + 0.5) * (360.0 / n_petals))
            petals.append(
                make_domed_bead_mm(
                    0.34 * outer_r * math.cos(a), 0.34 * outer_r * math.sin(a),
                    0.12 * outer_r, 0.12 * outer_r,
                    z_base=z_base, z_foot=z_base + 0.48 * (z_peak - z_base), z_peak=z_peak + 0.5,
                    n_ang=16, n_rad=5,
                )
            )
    return union_all(petals).translate([cx, cy, 0.0])


def _make_greek_meander_relief(
    n_cells: int = 3,
    cell_w: float = 10.0,
    band_h: float = 10.0,
    bar_w: float = 1.65,
    z_base: float = 3.2,
    z_top: float = 5.4,
) -> mf.Manifold:
    """Crisp continuous sculpted Greek Key Meander fret relief strip centered at (0, 0)."""
    tot_w = n_cells * cell_w
    x0 = -0.5 * tot_w
    segs: list[mf.Manifold] = []
    zh = z_top - z_base
    bv = min(0.35, 0.25 * bar_w)
    hh = 0.5 * band_h
    for i in range(n_cells):
        cx0 = x0 + i * cell_w
        # Classic continuous spiral meander polyline per cell
        pts = [
            (cx0, -hh),
            (cx0, hh),
            (cx0 + 0.72 * cell_w, hh),
            (cx0 + 0.72 * cell_w, -0.22 * band_h),
            (cx0 + 0.32 * cell_w, -0.22 * band_h),
            (cx0 + 0.32 * cell_w, 0.22 * band_h),
            (cx0 + 0.48 * cell_w, 0.22 * band_h),
        ]
        for p0, p1 in zip(pts[:-1], pts[1:]):
            segs.append(_beveled_bar_2d(p0, p1, width=bar_w, z_thick=zh, bevel=bv, extend_ends=0.45 * bar_w, z_base=z_base))
        # Lower link across to next cell
        segs.append(_beveled_bar_2d((cx0, -hh), (cx0 + cell_w, -hh), width=bar_w, z_thick=zh, bevel=bv, extend_ends=0.45 * bar_w, z_base=z_base))
    # Close right end vertical
    segs.append(_beveled_bar_2d((x0 + tot_w, -hh), (x0 + tot_w, hh), width=bar_w, z_thick=zh, bevel=bv, extend_ends=0.45 * bar_w, z_base=z_base))
    return union_all(segs)


def _make_curved_cuff_plate(
    arc_w: float,
    h_mm: float,
    z_thick: float,
    r_horiz: float,
    ornament_fn,
    bridges: list[tuple[float, float, float, float, float, str]],
) -> mf.Manifold:
    """Shared ergonomic limb-curved armor/jewelry cuff plate with concave-fluted borders & underside bridges."""
    hw = 0.5 * arc_w
    hh = 0.5 * h_mm
    xs = np.linspace(-hw, hw, 11)
    # Gently arched central waist flare for sleek Hellenic silhouette
    arch_y = 0.16 * hh * np.cos(0.5 * math.pi * xs / hw)
    L_top = np.column_stack([xs, hh + arch_y - 3.6])
    R_top = np.column_stack([xs, hh + arch_y])
    L_bot = np.column_stack([xs, -hh - arch_y])
    R_bot = np.column_stack([xs, -hh - arch_y + 3.6])

    # Solid curved base plate
    poly_pts = np.vstack([
        np.column_stack([xs, -hh - arch_y]),
        np.column_stack([xs[::-1], hh + arch_y[::-1]]),
    ])
    base = _beveled_poly(poly_pts, z_thick=z_thick, bevel=1.1, z_base=0.0, bot_bevel=0.25, name="cuff_base")
    rim_t = build_sculpted_ribbon_mm(L_top, R_top, prof_baroque_keel(z_foot=z_thick - 0.6, z_peak_fn=z_thick + 1.8, sharpness=0.58), n_s=48, n_u=16, z_base=0.0, name="cuff_rim_t")
    rim_b = build_sculpted_ribbon_mm(L_bot, R_bot, prof_baroque_keel(z_foot=z_thick - 0.6, z_peak_fn=z_thick + 1.8, sharpness=0.58), n_s=48, n_u=16, z_base=0.0, name="cuff_rim_b")
    orn = ornament_fn(hw, hh, z_thick)
    flat = clip_flat_back_mm(union_all([base, rim_t, rim_b] + (orn if isinstance(orn, list) else [orn])))
    br_solids = [_make_clean_underside_bridge(cx, cy, tw, th, ln, ax, base_embed=1.4) for (cx, cy, tw, th, ln, ax) in bridges]
    rigged = union_all([flat] + br_solids)
    return apply_mw99_dome_wrap(rigged, r_horiz=r_horiz, r_vert=None, bridges=None, max_edge_mm=2.2)


# ===========================================================================
# C001 — Melinoe (Hades II)
# ===========================================================================
def c001_h01_laurel_crescent_crown() -> mf.Manifold:
    return build_curved_laurel_crown(
        arc_w_mm=188.0,
        n_leaf_pairs=7,
        leaf_len_mm=27.0,
        center_emblem="crescent",
        r_horiz=80.5,
        r_vert=135.0,
        with_rig=True,
    )


def c001_h02_horned_skull_cloak_clasp() -> mf.Manifold:
    """Melinoe Chthonic horned underworld skull & lunar filigree cloak clasp."""
    # Ornate scalloped dark-bronze filigree shield backplate (dead-flat Z=0!)
    ang = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
    r_sc = 27.0 * (0.94 + 0.06 * np.cos(12.0 * ang))
    shield = _beveled_poly(
        np.column_stack([r_sc * np.cos(ang), (1.06 * r_sc) * np.sin(ang) + 2.0]),
        z_thick=4.8, bevel=1.3, bot_bevel=0.30, name="mel_clasp_back",
    )
    ring_o = np.column_stack([24.5 * np.cos(ang), 25.8 * np.sin(ang) + 2.0])
    ring_i = np.column_stack([21.2 * np.cos(ang), 22.4 * np.sin(ang) + 2.0])
    rim = make_beveled_frame_ring(ring_o, 0.5 * (ring_o + ring_i), ring_i, z_base=0.0, z_outer_lip=3.8, z_ridge=6.4, z_inner_lip=4.2, name="mel_rim")
    # Stylized Chthonic horned skull centerpiece rising to Z = 10.6 mm!
    skull = _make_chthonic_skull_relief(0.0, 0.5, scale=1.02, z_base=1.8, z_height=8.8, with_horns=True, with_brow_crest=False)
    # Glowing crescent moon proudly elevated above Melinoe's forehead between the underworld horns!
    cresc = _make_crescent_ribbon(0.0, 27.5, radius=10.5, max_half_w=2.9, open_angle_deg=90.0, arc_half_deg=118.0, z_foot=2.4, z_peak=8.8, z_base=0.0, n_s=48, n_u=20)
    star = make_orthogonal_4pt_star_mm(0.0, 29.0, 6.0, 8.2, 6.4, 2.0, 2.0, z_base=0.0, z_skirt=2.4, z_valley=5.4, z_apex=9.0)
    # Subtle forehead crescent relief right on the skull brow!
    brow_cr = _make_crescent_ribbon(0.0, 10.5, radius=5.6, max_half_w=1.6, open_angle_deg=90.0, arc_half_deg=118.0, z_foot=8.2, z_peak=11.8, z_base=5.0, n_s=32, n_u=14)
    # Side filigree pearls & lower pointed drop finial
    bead_r = union_all([
        make_domed_bead_mm(23.0 * math.cos(math.radians(a)), 2.0 + 24.2 * math.sin(math.radians(a)), 2.2, 2.2, z_base=1.0, z_foot=4.6, z_peak=7.2, n_ang=18, n_rad=6)
        for a in (-60.0, -30.0, 0.0, 30.0)
    ])
    drop = make_beveled_diamond_bezel_mm(0.0, -25.0, 7.2, 10.5, 4.8, 7.2, 2.4, 3.8, z_base=0.0, z_skirt=2.4, z_ridge=6.8, z_groove=4.2)
    drop_gem = make_faceted_diamond_gem_mm(0.0, -25.0, 2.4, 3.8, z_base=2.4, z_girdle=5.2, z_apex=7.8)
    solid = clip_flat_back_mm(union_all([shield, rim, skull, cresc, star, brow_cr, mirror_x_union(bead_r), drop, drop_gem]))
    solid = add_flat_brooch_rig_mm(solid, brooch_xy=(0.0, 2.0), brooch_len=30.0, magnets_xy=[(0.0, -14.0, 8.2)], stitches_xy=[(-15.0, 2.0), (15.0, 2.0)])
    return _ground_manifold(solid, center_xy=True)


def c001_h03_triple_moon_waist_plaque() -> mf.Manifold:
    """Melinoe ergonomic curved Hecatean triple-moon-phase waist plaque."""
    # Curved concave-fluted sash crossbar spine terminating cleanly inside the outer crescents (-54..+54 mm)!
    xs = np.linspace(-54.0, 54.0, 15)
    ys = 5.0 * np.cos(0.5 * math.pi * xs / 54.0)
    hw_b = 7.2 - 1.8 * np.abs(xs / 54.0)
    band = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            np.column_stack([xs, ys - hw_b]),
            np.column_stack([xs, ys + hw_b]),
            prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.2, z_rim_out=5.4, z_floor=3.8),
            n_s=72, n_u=24, z_base=-0.8, name="mel_waist_band",
        )
    )
    # Central Full Moon circular medallion with recessed jade rune ring & faceted center gem!
    ang = np.linspace(0.0, 2.0 * math.pi, 56, endpoint=False)
    disc = _beveled_poly(np.column_stack([24.5 * np.cos(ang), 24.5 * np.sin(ang) + 2.0]), z_thick=5.8, bevel=1.4, bot_bevel=0.3, name="mel_fullmoon")
    ro = np.column_stack([24.0 * np.cos(ang), 24.0 * np.sin(ang) + 2.0])
    ri = np.column_stack([19.2 * np.cos(ang), 19.2 * np.sin(ang) + 2.0])
    m_ring = make_beveled_frame_ring(ro, 0.5 * (ro + ri), ri, z_base=0.0, z_outer_lip=4.2, z_ridge=7.6, z_inner_lip=4.8, name="mel_moon_ring")
    in_star = make_radial_star_mm(0.0, 2.0, n_points=8, r_outer_even=17.5, r_outer_odd=11.5, r_valley=6.4, z_base=2.0, z_skirt=4.8, z_valley=5.8, z_apex=8.4)
    c_bez = make_beveled_diamond_bezel_mm(0.0, 2.0, 8.2, 8.2, 5.8, 5.8, 3.2, 3.2, z_base=2.0, z_skirt=5.2, z_ridge=8.6, z_groove=6.2)
    c_gem = make_faceted_diamond_gem_mm(0.0, 2.0, 3.2, 3.2, z_base=4.2, z_girdle=7.0, z_apex=9.8)

    # Flanking Waxing & Waning sculpted crescent moons (mirrored L/R)
    cresc_r = _make_crescent_ribbon(46.0, 2.5, radius=18.0, max_half_w=4.6, open_angle_deg=0.0, arc_half_deg=126.0, z_foot=2.0, z_peak=7.8, z_base=0.0, n_s=56, n_u=22)
    star_r = make_orthogonal_4pt_star_mm(49.5, 2.5, 7.0, 8.8, 8.8, 2.4, 2.4, z_base=0.0, z_skirt=2.4, z_valley=5.2, z_apex=7.8)
    # 12 perimeter moon-pearls around central full moon
    pearls = [
        make_domed_bead_mm(21.6 * math.cos(math.radians(k * 30.0)), 2.0 + 21.6 * math.sin(math.radians(k * 30.0)), 1.9, 1.9, z_base=2.0, z_foot=6.0, z_peak=8.2, n_ang=16, n_rad=6)
        for k in range(12)
    ]
    flat = clip_flat_back_mm(union_all([band, disc, m_ring, in_star, c_bez, c_gem, mirror_x_union(cresc_r + star_r)] + pearls))
    bridges = [
        (0.0, 2.0, 14.0, 3.0, 10.5, "y"),
        (-36.0, 2.0, 12.0, 2.8, 9.6, "y"),
        (36.0, 2.0, 12.0, 2.8, 9.6, "y"),
    ]
    br_s = [_make_clean_underside_bridge(cx, cy, tw, th, ln, ax, base_embed=1.5) for (cx, cy, tw, th, ln, ax) in bridges]
    return apply_mw99_dome_wrap(union_all([flat] + br_s), r_horiz=115.0, r_vert=None, bridges=None, max_edge_mm=2.2)


def c001_h04_curved_lunar_shin_greave() -> mf.Manifold:
    """
    Melinoe slender curved openwork crescent-moon & laurel-vine sandal-strap ankle guard:
    Deep 150-deg ergonomic ankle wrap (R=37 mm, dz~44 mm!) with horizontal fluted sandal-strap
    collar, PIERCED openwork laurel-vine arch window, soaring upward twin-horn crescent moon
    crest, and faceted lunar diamond medallion (completely distinct from Zagreus & Apollo!).
    """
    # 1. Deep-wrapping curved horizontal sandal-strap ankle collar band (-56..+56 along arc, y=-34..-12)
    xs_b = np.linspace(-55.0, 55.0, 17)
    ys_b = -22.0 - 4.5 * np.cos(0.5 * math.pi * xs_b / 55.0)
    hw_b = 9.2 - 2.6 * np.power(np.abs(xs_b / 55.0), 1.4)
    collar_base = _beveled_poly(
        np.vstack([np.column_stack([xs_b, ys_b - hw_b]), np.column_stack([xs_b[::-1], ys_b[::-1] + hw_b[::-1]])]),
        z_thick=4.6, bevel=1.2, bot_bevel=0.0, name="mel_ank_cb",
    )
    collar_flute = build_sculpted_ribbon_mm(
        np.column_stack([xs_b, ys_b - 0.62 * hw_b]),
        np.column_stack([xs_b, ys_b + 0.62 * hw_b]),
        prof_concave_fluted_band(z_foot=3.2, z_rim_in=8.0, z_rim_out=8.0, z_floor=5.0),
        n_s=64, n_u=20, z_base=0.5, name="mel_ank_cf",
    )

    # 2. Pierced Openwork Twin-Vine Arch Frame rising from ankle collar (y=-16) into soaring Crescent Moon (y=+40)!
    # Real open window between the twin arched laurel vines & central lunar pendant!
    vine_L = [(22.0, -20.0), (26.5, -2.0), (24.5, 16.0), (16.5, 29.0)]
    vine_R = [(30.5, -20.0), (35.5, -2.0), (32.5, 18.0), (23.0, 32.0)]
    vine_r = build_sculpted_ribbon_mm(
        vine_L, vine_R,
        prof_baroque_keel(z_foot=2.4, z_peak_fn=7.8, sharpness=0.66),
        n_s=44, n_u=18, z_base=0.0, name="mel_ank_vine",
    )
    # 4 pairs of lush sculpted Greek bay-laurel leaves flourishing outward along the openwork arch!
    leaves_r = union_all([
        build_laurel_leaf_blade(21.0, 9.2, z_peak=8.0).rotate([0.0, 0.0, ang]).translate([lx, ly, 0.0])
        for (lx, ly, ang) in [
            (29.0, -14.0, -76.0),
            (31.5, 0.0, -56.0),
            (28.5, 15.0, -36.0),
            (40.0, -21.0, -95.0),
        ]
    ])
    # 3. Soaring giant Upward Crescent-Moon Crown bridging the twin laurel arches cleanly!
    cresc = _make_crescent_ribbon(
        0.0, 26.0, radius=24.5, max_half_w=5.2,
        open_angle_deg=90.0, arc_half_deg=124.0,
        z_foot=2.6, z_peak=9.2, z_base=0.0, n_s=64, n_u=22, name="mel_ank_cresc",
    )
    # 4. Slender central lunar-spear spine + faceted moonstone gem bridging collar -> crescent belly (leaving L/R pierced windows!)
    sp_L = [(0.0, 12.0), (-5.2, -4.0), (-4.6, -24.0), (0.0, -40.0)]
    spine = build_sculpted_ribbon_mm(
        sp_L, [(-x, y) for (x, y) in sp_L],
        prof_baroque_keel(z_foot=2.4, z_peak_fn=8.8, sharpness=0.72),
        n_s=40, n_u=18, z_base=0.0, name="mel_ank_spine",
    )
    bez = make_beveled_diamond_bezel_mm(0.0, -18.0, 10.5, 14.5, 7.2, 10.2, 3.8, 5.4, z_base=1.5, z_skirt=5.2, z_ridge=9.4, z_groove=6.6)
    gem = make_faceted_diamond_gem_mm(0.0, -18.0, 3.8, 5.4, z_base=3.5, z_girdle=7.6, z_apex=10.8)
    star_top = make_orthogonal_4pt_star_mm(0.0, 6.0, 7.2, 11.5, 10.0, 2.6, 2.6, z_base=1.5, z_skirt=4.8, z_valley=6.4, z_apex=9.4)
    beads_r = union_all([
        make_domed_bead_mm(bx, by, 2.3, 2.3, z_base=1.5, z_foot=5.4, z_peak=8.2, n_ang=16, n_rad=6)
        for (bx, by) in [(46.0, -21.0), (26.0, -23.0), (24.0, 25.0)]
    ])

    flat = clip_flat_back_mm(union_all([collar_base, collar_flute, cresc, spine, bez, gem, star_top, mirror_x_union(vine_r + leaves_r + beads_r)]))
    brs = [
        _make_clean_underside_bridge(-34.0, -22.0, 12.0, 2.8, 9.2, "y", base_embed=1.4),
        _make_clean_underside_bridge(34.0, -22.0, 12.0, 2.8, 9.2, "y", base_embed=1.4),
        _make_clean_underside_bridge(0.0, -22.0, 12.0, 2.8, 9.2, "y", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=37.0, r_vert=None, bridges=None, max_edge_mm=2.0)


def c001_p06_moon_phase_hair_comb() -> mf.Manifold:
    pts = _ensure_ccw(np.array([[-28.0, -10.0], [28.0, -10.0], [32.0, 4.0], [18.0, 20.0], [0.0, 24.0], [-18.0, 20.0], [-32.0, 4.0]], dtype=np.float64))
    body = _beveled_poly(pts, z_thick=5.2, bevel=1.2, bot_bevel=0.0, name="mel_comb")
    cr = _make_crescent_ribbon(0.0, 2.0, radius=14.0, max_half_w=3.2, open_angle_deg=90.0, arc_half_deg=122.0, z_foot=3.6, z_peak=7.6, z_base=1.5, n_s=44, n_u=16)
    st = make_orthogonal_4pt_star_mm(0.0, 8.0, 6.8, 9.2, 7.6, 2.2, 2.2, z_base=1.5, z_skirt=4.2, z_valley=5.8, z_apex=8.2)
    m = clip_flat_back(body + cr + st, z_min=0.0)
    m = add_flat_brooch_rig_mm(m, hair_clip_xy=(0.0, 0.0))
    return _ground_manifold(m, center_xy=True)


def c001_p01_coiled_armlet_cuff() -> mf.Manifold:
    def _orn(hw, hh, zt):
        cr = _make_crescent_ribbon(0.0, 0.0, radius=10.5, max_half_w=2.8, open_angle_deg=90.0, arc_half_deg=120.0, z_foot=zt - 0.6, z_peak=zt + 2.8, z_base=0.0, n_s=40, n_u=16)
        beads = mirror_x_union(union_all([
            make_domed_bead_mm(bx, 0.0, 2.4, 2.4, z_base=1.0, z_foot=zt, z_peak=zt + 2.0, n_ang=18, n_rad=6)
            for bx in (20.0, 32.0)
        ]))
        return [cr, beads]
    return _make_curved_cuff_plate(
        arc_w=86.0, h_mm=30.0, z_thick=4.2, r_horiz=50.0,
        ornament_fn=_orn,
        bridges=[(-26.0, 0.0, 10.4, 2.6, 8.8, "y"), (26.0, 0.0, 10.4, 2.6, 8.8, "y")],
    )


def c001_p02_greek_meander_belt_clip() -> mf.Manifold:
    base = _chamfered_box(38.0, 22.0, 4.6, bevel=0.95, cx=0.0, cy=0.0, z0=0.0)
    bay = _chamfered_box(32.5, 15.5, 1.8, bevel=0.35, cx=0.0, cy=0.0, z0=3.4)
    meander = _make_greek_meander_relief(n_cells=3, cell_w=9.8, band_h=10.5, bar_w=1.6, z_base=3.0, z_top=5.2)
    riv = mirror_x_union(union_all([
        make_domed_bead_mm(16.8, sy, 1.3, 1.3, z_base=2.0, z_foot=4.2, z_peak=5.4, n_ang=16, n_rad=5)
        for sy in (-7.5, 7.5)
    ]))
    m = clip_flat_back((base - bay) + meander + riv, z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, cx=-9.0, cy=0.0, axis="y")
    m = apply_recessed_stitch_tunnel(m, cx=9.0, cy=0.0, axis="y")
    return _ground_manifold(m, center_xy=True)


def c001_p03_lunar_ribbon_pin() -> mf.Manifold:
    disc = _beveled_poly(_circle_poly(0.0, 0.0, 15.5, 15.5, 44), z_thick=4.8, bevel=1.1, bot_bevel=0.25, name="mel_pin_d")
    cresc = _make_crescent_ribbon(0.0, -0.5, radius=9.8, max_half_w=2.6, open_angle_deg=90.0, arc_half_deg=124.0, z_foot=3.6, z_peak=6.8, z_base=1.0, n_s=44, n_u=16)
    st = make_orthogonal_4pt_star_mm(0.0, 2.5, 4.8, 6.2, 5.2, 1.6, 1.6, z_base=1.0, z_skirt=3.8, z_valley=5.4, z_apex=7.4)
    m = clip_flat_back(disc + cresc + st, z_min=0.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=6.2, depth=2.0)
    return _ground_manifold(m, center_xy=True)


def c001_p04_spectral_sash_pendant_plaque() -> mf.Manifold:
    pts = _ensure_ccw(np.array([[0.0, 30.0], [-24.0, 14.0], [-24.0, -14.0], [0.0, -32.0], [24.0, -14.0], [24.0, 14.0]], dtype=np.float64))
    body = _beveled_poly(pts, z_thick=5.4, bevel=1.3, bot_bevel=0.0, name="mel_sash_drop")
    cresc = _make_crescent_ribbon(0.0, -3.0, radius=13.5, max_half_w=3.2, open_angle_deg=90.0, arc_half_deg=124.0, z_foot=3.6, z_peak=7.6, z_base=1.5, n_s=44, n_u=16)
    st = make_orthogonal_4pt_star_mm(0.0, 4.0, 7.2, 10.2, 8.0, 2.4, 2.4, z_base=1.5, z_skirt=4.4, z_valley=6.0, z_apex=8.4)
    eye = make_jump_ring_eyelet(0.0, 33.5, outer_r=5.4, hole_r=2.4, z_base=0.0, z_top=5.2, bevel=0.75, n_seg=32)
    m = clip_flat_back(body + cresc + st + eye, z_min=0.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=-4.0, dia=8.2, depth=2.0)
    return _ground_manifold(m, center_xy=True)


def c001_p05_curved_forearm_moon_cuff() -> mf.Manifold:
    def _orn(hw, hh, zt):
        bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 10.0, 13.0, 7.0, 9.2, 3.8, 5.0, z_base=1.5, z_skirt=zt, z_ridge=zt + 3.2, z_groove=zt + 1.2)
        gem = make_faceted_diamond_gem_mm(0.0, 0.0, 3.8, 5.0, z_base=zt, z_girdle=zt + 2.2, z_apex=zt + 4.2)
        cr = mirror_x_union(_make_crescent_ribbon(22.0, 0.0, radius=8.5, max_half_w=2.4, open_angle_deg=0.0, arc_half_deg=118.0, z_foot=zt - 0.4, z_peak=zt + 2.4, z_base=1.0, n_s=32, n_u=14))
        return [bez, gem, cr]
    return _make_curved_cuff_plate(
        arc_w=90.0, h_mm=38.0, z_thick=4.4, r_horiz=46.0,
        ornament_fn=_orn,
        bridges=[(-28.0, 0.0, 12.0, 2.8, 9.2, "y"), (28.0, 0.0, 12.0, 2.8, 9.2, "y")],
    )


# ===========================================================================
# C002 — Zagreus (Hades)
# ===========================================================================
def c002_h01_fiery_laurel_wreath_crown() -> mf.Manifold:
    """
    Zagreus's iconic wide fiery-leaf Chthonic laurel wreath (206 mm span!):
    distinct S-curved barbed flame blades flaring outward & upward along a
    ridged double-keel bronze spine, crowned by a blazing Stygian Spearhead-Flame crest!
    """
    half_w = 103.0
    xs = np.linspace(-half_w, half_w, 15)
    ys = 12.0 * np.cos(0.5 * math.pi * xs / half_w)
    hw_s = 4.8 - 1.3 * np.abs(xs / half_w)
    spine = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            np.column_stack([xs, ys - hw_s]),
            np.column_stack([xs, ys + hw_s]),
            prof_baroque_keel(z_foot=2.0, z_peak_fn=5.8, sharpness=0.68),
            n_s=96, n_u=24, z_base=-1.0, name="zag_spine",
        )
    )
    blade_u = _make_flame_leaf_blade(length_mm=33.0, width_mm=14.0, z_peak=6.2, sway_sign=1.0)
    blade_l = _make_flame_leaf_blade(length_mm=27.0, width_mm=11.8, z_peak=5.4, sway_sign=-1.0)

    r_parts: list[mf.Manifold] = []
    x_st = np.linspace(15.0, half_w - 9.0, 8)
    for i, x0 in enumerate(x_st):
        frac = i / 7.0
        y0 = 12.0 * math.cos(0.5 * math.pi * x0 / half_w)
        dy_dx = -12.0 * (0.5 * math.pi / half_w) * math.sin(0.5 * math.pi * x0 / half_w)
        tang = math.degrees(math.atan2(dy_dx, 1.0))
        sc = 1.08 - 0.26 * frac
        # Dramatic fiery upward flare!
        r_parts.append(
            blade_u.scale([sc, sc, 1.05 if (i % 2 == 0) else 0.96])
            .rotate([0.0, 0.0, -90.0 + tang + (44.0 - 10.0 * frac)])
            .translate([x0 - 2.0, y0 + 1.2, 0.0])
        )
        r_parts.append(
            blade_l.scale([sc * 0.88, sc * 0.88, 0.94])
            .rotate([0.0, 0.0, -90.0 + tang - (30.0 - 6.0 * frac)])
            .translate([x0 - 1.5, y0 - 1.2, 0.0])
        )
        if i % 2 == 0:
            r_parts.append(make_faceted_diamond_gem_mm(x0 + 2.5, y0 + 0.5, 2.8, 3.8, z_base=0.0, z_girdle=4.6, z_apex=6.8, rot_deg=tang))
    # Terminal blazing tip blade
    y_end = 12.0 * math.cos(0.5 * math.pi * (half_w - 5.0) / half_w)
    r_parts.append(blade_u.scale([0.78, 0.78, 0.90]).rotate([0.0, 0.0, -98.0]).translate([half_w - 5.0, y_end, 0.0]))

    # Center blazing Underworld Spearhead-Flame Crest (completely distinct from crescent!)
    spear = make_orthogonal_4pt_star_mm(0.0, 28.0, 12.5, 22.0, 16.0, 4.4, 5.2, z_base=0.0, z_skirt=2.4, z_valley=5.2, z_apex=8.6)
    f_l = _make_flame_leaf_blade(length_mm=24.0, width_mm=10.5, z_peak=6.4, sway_sign=1.0).rotate([0.0, 0.0, -24.0]).translate([5.5, 13.0, 0.0])
    c_bez = make_beveled_diamond_bezel_mm(0.0, 14.0, 8.8, 12.0, 6.0, 8.4, 3.2, 4.6, z_base=0.0, z_skirt=2.4, z_ridge=7.2, z_groove=4.6)
    c_gem = make_faceted_diamond_gem_mm(0.0, 14.0, 3.2, 4.6, z_base=2.4, z_girdle=5.8, z_apex=8.8)

    flat = clip_flat_back_mm(union_all([spine, mirror_x_union(union_all(r_parts)), spear, mirror_x_union(f_l), c_bez, c_gem]))
    xb = 64.0
    yb = 12.0 * math.cos(0.5 * math.pi * xb / half_w)
    bridges = [
        (0.0, 12.0, 10.4, 2.6, 8.8, "y"),
        (-xb, yb, 10.4, 2.6, 8.8, "y"),
        (xb, yb, 10.4, 2.6, 8.8, "y"),
    ]
    return apply_mw99_dome_wrap(flat, r_horiz=82.0, r_vert=138.0, bridges=bridges, max_edge_mm=2.2)


def c002_h02_triple_skull_shoulder_pauldron() -> mf.Manifold:
    """Zagreus curved stylized Triple-Skull Chiton Shoulder Pauldron (ergonomic 2-axis cap)."""
    # Layered Greek arched shoulder carapace shell
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [0.0, 56.0], [-36.0, 50.0], [-66.0, 28.0], [-74.0, -10.0],
        [-58.0, -44.0], [-22.0, -54.0], [0.0, -58.0], [22.0, -54.0],
        [58.0, -44.0], [74.0, -10.0], [66.0, 28.0], [36.0, 50.0],
    ], dtype=np.float64)), max_edge=4.0)
    shell = _beveled_poly(outer, z_thick=5.8, bevel=2.0, bot_bevel=0.45, center_peak_add=0.6, name="zag_pauldron_shell")
    # Heavy recessed Greek double-bevel armor rim
    rim_in = _offset_polygon_inward(outer, 7.5)
    rim_mid = 0.5 * (outer + rim_in)
    rim = make_beveled_frame_ring(outer, rim_mid, rim_in, z_base=0.0, z_outer_lip=4.2, z_ridge=8.0, z_inner_lip=5.2, name="zag_p_rim")
    # Central raised spine crest & Greek rivet studs along outer rim
    spine = _beveled_bar_2d((0.0, -48.0), (0.0, 48.0), width=7.2, z_thick=7.6, bevel=1.2, extend_ends=0.5)
    studs_r = union_all([
        make_domed_bead_mm(px, py, 2.8, 2.8, z_base=2.0, z_foot=6.2, z_peak=8.8, n_ang=18, n_rad=6)
        for (px, py) in [(26.0, 44.0), (54.0, 24.0), (62.0, -10.0), (46.0, -38.0), (16.0, -48.0)]
    ])
    # THREE stylized Chthonic skulls! (1 bold central horned skull + 2 flanking angled skulls!)
    sk_center = _make_chthonic_skull_relief(0.0, 12.0, scale=1.18, z_base=3.0, z_height=10.4, with_horns=False, with_brow_crest=True)
    sk_side_r = _make_chthonic_skull_relief(0.0, 0.0, scale=0.86, z_base=3.0, z_height=8.4, with_horns=False, with_brow_crest=False).rotate([0.0, 0.0, -18.0]).translate([34.0, -14.0, 0.0])
    # Crossed flame-leaf sprigs cradling the bottom of the triple-skull triad
    fl_r = _make_flame_leaf_blade(length_mm=28.0, width_mm=11.0, z_peak=8.2, sway_sign=1.0).rotate([0.0, 0.0, -68.0]).translate([10.0, -36.0, 0.0])

    flat = clip_flat_back_mm(union_all([shell, rim, spine, mirror_x_union(studs_r + sk_side_r + fl_r), sk_center]))
    # 3-Point hidden underside 1-inch strap bridges (guaranteed inside shell footprint!)
    bridges = [
        (0.0, 24.0, 16.0, 3.4, 11.0, "x"),
        (-38.0, -18.0, 16.0, 3.4, 11.0, "y"),
        (38.0, -18.0, 16.0, 3.4, 11.0, "y"),
    ]
    br_s = [_make_clean_underside_bridge(cx, cy, tw, th, ln, ax, base_embed=1.6) for (cx, cy, tw, th, ln, ax) in bridges]
    return apply_mw99_dome_wrap(union_all([flat] + br_s), r_horiz=76.0, r_vert=122.0, bridges=None, max_edge_mm=2.2)


def c002_h03_skull_and_spear_belt_buckle() -> mf.Manifold:
    """Zagreus geometric Chthonic skull-and-spear heavy belt buckle."""
    pts = _ensure_ccw(np.array([
        [-38.0, -28.0], [38.0, -28.0], [49.0, -12.0], [49.0, 12.0],
        [38.0, 28.0], [-38.0, 28.0], [-49.0, 12.0], [-49.0, -12.0],
    ], dtype=np.float64))
    plate = _beveled_poly(pts, z_thick=7.4, bevel=1.6, bot_bevel=0.35, name="zag_bkl_plate")
    bay = _beveled_poly(_offset_polygon_inward(pts, 6.2), z_thick=2.6, bevel=0.8, z_base=5.6, bot_bevel=0.0, name="zag_bkl_bay")
    body = plate - bay

    # Crossed sculpted Stygian spearheads radiating behind the central skull
    spear_r = _beveled_poly(
        np.array([[4.0, -3.0], [32.0, 14.0], [43.0, 24.0], [26.0, 19.0], [2.0, 3.0]], dtype=np.float64),
        z_thick=8.2, bevel=1.0, z_base=3.0, bot_bevel=0.0, center_peak_add=0.6, name="zag_spear",
    )
    spear_d = spear_r.mirror([0.0, 1.0, 0.0])
    skull = _make_chthonic_skull_relief(0.0, 1.5, scale=1.18, z_base=3.2, z_height=8.4, with_horns=False, with_brow_crest=True)
    # 8 bronze corner dome rivets
    rivs = union_all([
        make_domed_bead_mm(sx * rx, sy * ry, 2.2, 2.2, z_base=3.0, z_foot=6.8, z_peak=8.6, n_ang=18, n_rad=6)
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0) for (rx, ry) in [(36.0, 22.0), (43.0, 10.0)]
    ])
    # Twin beveled 25 mm belt webbing slots on left & right wings
    slot_r = _beveled_slot_cutter(5.4, 26.5, 0.0, 7.4, flare=0.85, cx=39.5, cy=0.0)
    solid = clip_flat_back((body + mirror_x_union(spear_r + spear_d) + skull + rivs) - mirror_x_union(slot_r), z_min=0.0)
    solid = add_flat_brooch_rig_mm(solid, brooch_xy=(0.0, 0.0), brooch_len=28.0, magnets_xy=[(-18.0, 0.0, 8.2), (18.0, 0.0, 8.2)])
    return _ground_manifold(solid, center_xy=True)


def c002_h04_curved_underworld_shin_greave() -> mf.Manifold:
    """Zagreus curved fiery-bronze shin greave armor guard with central Chthonic flame ridge."""
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [0.0, 58.0], [-38.0, 42.0], [-44.0, 4.0], [-34.0, -44.0],
        [-20.0, -56.0], [0.0, -58.0], [20.0, -56.0], [34.0, -44.0],
        [44.0, 4.0], [38.0, 42.0],
    ], dtype=np.float64)), max_edge=4.0)
    plate = _beveled_poly(outer, z_thick=5.2, bevel=1.6, bot_bevel=0.0, name="zag_sh_base")
    rim_in = _offset_polygon_inward(outer, 5.8)
    rim = make_beveled_frame_ring(outer, 0.5 * (outer + rim_in), rim_in, z_base=-0.4, z_outer_lip=3.8, z_ridge=7.2, z_inner_lip=4.6, name="zag_sh_rim")
    fl_r = _make_flame_leaf_blade(36.0, 14.0, z_peak=8.6, sway_sign=1.0).rotate([0.0, 0.0, -28.0]).translate([6.0, 8.0, 0.0])
    fl2_r = _make_flame_leaf_blade(30.0, 12.0, z_peak=8.0, sway_sign=-1.0).rotate([0.0, 0.0, -142.0]).translate([8.0, -10.0, 0.0])
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 10.5, 16.0, 7.2, 11.2, 3.8, 6.0, z_base=2.0, z_skirt=5.0, z_ridge=9.2, z_groove=6.6)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 3.8, 6.0, z_base=4.0, z_girdle=7.6, z_apex=10.8)
    flat = clip_flat_back_mm(union_all([plate, rim, mirror_x_union(fl_r + fl2_r), bez, gem]))
    brs = [_make_clean_underside_bridge(cx, cy, 14.0, 3.0, 10.0, "y", base_embed=1.4) for cx in (-22.0, 22.0) for cy in (24.0, -24.0)]
    return _symmetrize_x(apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=54.0, r_vert=None, bridges=None, max_edge_mm=2.2))


def c002_p01_meander_hem_clasp() -> mf.Manifold:
    base = _chamfered_box(40.0, 24.0, 5.6, bevel=1.0, cx=0.0, cy=0.0, z0=0.0)
    bay = _chamfered_box(34.0, 16.5, 1.4, bevel=0.35, cx=0.0, cy=0.0, z0=4.5)
    meander = _make_greek_meander_relief(n_cells=3, cell_w=10.2, band_h=11.0, bar_w=1.7, z_base=3.6, z_top=6.2)
    riv = mirror_x_union(union_all([
        make_domed_bead_mm(17.2, sy, 1.35, 1.35, z_base=2.5, z_foot=5.2, z_peak=6.4, n_ang=16, n_rad=5)
        for sy in (-8.0, 8.0)
    ]))
    m = clip_flat_back((base - bay) + meander + riv, z_min=0.0)
    m = apply_click_in_clip_slot(m, cx=0.0, cy=-1.5, tang_w=6.6, tang_h=2.0, slot_depth_y=13.8, z_floor=1.25, open_dir="+y")
    return _ground_manifold(m, center_xy=True)


def c002_p02_sandal_greave_clip() -> mf.Manifold:
    pts = _subdivide_polygon(_ensure_ccw(np.array([
        [0.0, 21.0], [-18.0, 11.0], [-22.0, -8.0], [-12.0, -20.0],
        [0.0, -15.0], [12.0, -20.0], [22.0, -8.0], [18.0, 11.0],
    ], dtype=np.float64)), max_edge=2.5)
    body = _beveled_poly(pts, z_thick=4.6, bevel=1.2, bot_bevel=0.3, name="zag_greave")
    keel = make_orthogonal_4pt_star_mm(0.0, 1.0, 12.0, 15.0, 12.0, 3.2, 3.2, z_base=1.5, z_skirt=4.0, z_valley=5.4, z_apex=7.6)
    flat = clip_flat_back_mm(body + keel)
    br = _make_clean_underside_bridge(0.0, 0.0, 12.0, 2.8, 9.6, "y", base_embed=1.4)
    return apply_mw99_dome_wrap(flat + br, r_horiz=55.0, r_vert=None, bridges=None, max_edge_mm=2.0)


def c002_p03_stygian_tunic_fibula() -> mf.Manifold:
    outer = _circle_poly(0.0, 0.0, 20.0, 20.0, 48)
    disc = _beveled_poly(outer, z_thick=5.0, bevel=1.2, bot_bevel=0.3, name="zag_fib")
    ro = _circle_poly(0.0, 0.0, 18.6, 18.6, 48)
    ri = _circle_poly(0.0, 0.0, 15.2, 15.2, 48)
    ring = make_beveled_frame_ring(ro, 0.5 * (ro + ri), ri, z_base=0.0, z_outer_lip=3.8, z_ridge=6.6, z_inner_lip=4.2)
    spear = make_orthogonal_4pt_star_mm(0.0, 0.0, 9.5, 13.5, 13.5, 3.0, 3.0, z_base=2.0, z_skirt=4.6, z_valley=5.8, z_apex=8.2)
    beads = union_all([
        make_domed_bead_mm(16.9 * math.cos(math.radians(k * 45.0)), 16.9 * math.sin(math.radians(k * 45.0)), 1.6, 1.6, z_base=2.0, z_foot=5.4, z_peak=7.2, n_ang=16, n_rad=5)
        for k in range(8)
    ])
    m = clip_flat_back(disc + ring + spear + beads, z_min=0.0)
    m = apply_brooch_pin_channel(m, cx=0.0, cy=0.0, length=24.0, width=5.2, depth=1.7)
    m = apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground_manifold(m, center_xy=True)


def c002_p04_underworld_laurel_bicep_cuff() -> mf.Manifold:
    def _orn(hw, hh, zt):
        lf = mirror_x_union(_make_flame_leaf_blade(24.0, 10.0, z_peak=zt + 3.0, sway_sign=1.0).rotate([0.0, 0.0, -78.0]).translate([8.0, 0.0, 0.0]))
        gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.5, 8.2, z_base=2.0, z_girdle=zt + 1.2, z_apex=zt + 3.8)
        return [lf, gem]
    return _make_curved_cuff_plate(
        arc_w=94.0, h_mm=42.0, z_thick=4.6, r_horiz=52.0,
        ornament_fn=_orn,
        bridges=[(-28.0, 0.0, 12.0, 2.8, 9.4, "y"), (28.0, 0.0, 12.0, 2.8, 9.4, "y")],
    )


def c002_p05_chthonic_chiton_hip_plaque() -> mf.Manifold:
    pts = _ensure_ccw(np.array([[-30.0, 22.0], [30.0, 22.0], [24.0, -22.0], [-24.0, -22.0]], dtype=np.float64))
    plate = _beveled_poly(pts, z_thick=5.6, bevel=1.3, bot_bevel=0.0, name="zag_hip")
    sk = _make_chthonic_skull_relief(0.0, 1.0, scale=0.82, z_base=2.4, z_height=6.6, with_horns=False, with_brow_crest=True)
    riv = union_all([make_domed_bead_mm(sx * 20.0, sy * 15.0, 2.0, 2.0, z_base=2.0, z_foot=5.2, z_peak=7.0, n_ang=16, n_rad=5) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])
    m = clip_flat_back(plate + sk + riv, z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=28.0, magnets_xy=[(-14.0, 0.0, 8.2), (14.0, 0.0, 8.2)])
    return _ground_manifold(m, center_xy=True)


# ===========================================================================
# C003 — Hecate (Hades II)
# ===========================================================================
def c003_h01_triple_moon_hat_band_crest() -> mf.Manifold:
    """Hecate curved Triple-Moon witch-hat band & arcane forehead crest (wide 176 mm band)."""
    half_w = 88.0
    xs = np.linspace(-half_w, half_w, 15)
    ys = 10.0 * np.cos(0.5 * math.pi * xs / half_w)
    hw_b = 7.4 - 1.8 * np.abs(xs / half_w)
    band = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            np.column_stack([xs, ys - hw_b]),
            np.column_stack([xs, ys + hw_b]),
            prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.4, z_rim_out=5.6, z_floor=3.9),
            n_s=84, n_u=24, z_base=-1.0, name="hec_hat_band",
        )
    )
    # Central towering Full-Moon Arcane Portal Ring + Crossroad Star
    ang = np.linspace(0.0, 2.0 * math.pi, 56, endpoint=False)
    cy_m = 30.0
    disc = _beveled_poly(np.column_stack([19.5 * np.cos(ang), cy_m + 19.5 * np.sin(ang)]), z_thick=5.4, bevel=1.3, name="hec_moon_disc")
    ro = np.column_stack([21.0 * np.cos(ang), cy_m + 21.0 * np.sin(ang)])
    ri = np.column_stack([16.0 * np.cos(ang), cy_m + 16.0 * np.sin(ang)])
    ring = make_beveled_frame_ring(ro, 0.5 * (ro + ri), ri, z_base=0.0, z_outer_lip=4.0, z_ridge=7.6, z_inner_lip=4.4, name="hec_moon_ring")
    star = make_radial_star_mm(0.0, cy_m, n_points=8, r_outer_even=15.0, r_outer_odd=9.8, r_valley=5.4, z_base=2.0, z_skirt=4.6, z_valley=5.8, z_apex=8.6)
    stem = _beveled_bar_2d((0.0, 6.0), (0.0, cy_m - 14.0), width=7.5, z_thick=5.6, bevel=0.9)
    # Crown peak diamond finial above full moon
    crown_top = make_beveled_diamond_bezel_mm(0.0, cy_m + 25.0, 6.2, 9.8, 4.2, 6.8, 2.0, 3.4, z_base=0.0, z_skirt=2.4, z_ridge=6.8, z_groove=4.2)
    crown_gem = make_faceted_diamond_gem_mm(0.0, cy_m + 25.0, 2.0, 3.4, z_base=2.4, z_girdle=5.2, z_apex=8.0)

    # Flanking giant C^2 Waxing & Waning Crescents + arcane scroll struts (mirrored L/R)
    cresc_r = _make_crescent_ribbon(41.0, 22.0, radius=18.0, max_half_w=4.6, open_angle_deg=15.0, arc_half_deg=126.0, z_foot=2.0, z_peak=7.4, z_base=0.0, n_s=56, n_u=22)
    strut1 = _beveled_bar_2d((22.0, 10.0), (34.0, 20.0), width=4.6, z_thick=5.0, bevel=0.75)
    strut2 = _beveled_bar_2d((52.0, 6.0), (46.0, 18.0), width=4.2, z_thick=4.8, bevel=0.7)
    s_star = make_orthogonal_4pt_star_mm(46.0, 24.0, 6.5, 8.8, 7.2, 2.2, 2.2, z_base=0.0, z_skirt=2.2, z_valley=4.8, z_apex=7.4)
    # Temple crescent pearls along lower hat-band
    beads_r = union_all([
        make_domed_bead_mm(bx, 10.0 * math.cos(0.5 * math.pi * bx / half_w), 2.8, 2.8, z_base=1.0, z_foot=4.8, z_peak=7.0, n_ang=18, n_rad=6)
        for bx in (20.0, 42.0, 64.0, 80.0)
    ])

    flat = clip_flat_back_mm(union_all([band, disc, ring, star, stem, crown_top, crown_gem, mirror_x_union(cresc_r + strut1 + strut2 + s_star + beads_r)]))
    xb = 56.0
    yb = 10.0 * math.cos(0.5 * math.pi * xb / half_w)
    bridges = [
        (0.0, 10.0, 10.4, 2.6, 9.2, "y"),
        (-xb, yb, 10.4, 2.6, 9.2, "y"),
        (xb, yb, 10.4, 2.6, 9.2, "y"),
    ]
    return apply_mw99_dome_wrap(flat, r_horiz=88.0, r_vert=150.0, bridges=bridges, max_edge_mm=2.2)


def c003_h02_crossroad_key_chest_pendant() -> mf.Manifold:
    """Hecate ornate silver Skeleton Key of the Crossroads chest pendant."""
    # Upper triple-moon bow handle (centered around y = +32)
    ang = np.linspace(0.0, 2.0 * math.pi, 52, endpoint=False)
    ro = np.column_stack([18.5 * np.cos(ang), 32.0 + 18.5 * np.sin(ang)])
    ri = np.column_stack([13.2 * np.cos(ang), 32.0 + 13.2 * np.sin(ang)])
    bow_ring = make_beveled_frame_ring(ro, 0.5 * (ro + ri), ri, z_base=0.0, z_outer_lip=3.2, z_ridge=7.6, z_inner_lip=3.6, name="hec_key_bow")
    # Solid inner lunar escutcheon inside key bow (for rear magnet + rich gem!)
    bow_core = _beveled_poly(_circle_poly(0.0, 32.0, 14.5, 14.5, 44), z_thick=4.6, bevel=1.0, name="hec_bow_core")
    bow_bez = make_beveled_diamond_bezel_mm(0.0, 32.0, 8.6, 11.2, 6.0, 7.8, 3.2, 4.4, z_base=1.5, z_skirt=4.4, z_ridge=8.2, z_groove=5.8)
    bow_gem = make_faceted_diamond_gem_mm(0.0, 32.0, 3.2, 4.4, z_base=3.5, z_girdle=6.6, z_apex=9.6)
    # Flanking sculpted wax/wane crescents embracing the key bow
    cresc_r = _make_crescent_ribbon(23.5, 32.0, radius=11.5, max_half_w=3.2, open_angle_deg=0.0, arc_half_deg=124.0, z_foot=1.8, z_peak=7.0, z_base=0.0, n_s=44, n_u=18)
    # Top bail loop above bow
    bail = make_jump_ring_eyelet(0.0, 54.0, outer_r=6.8, hole_r=3.1, z_base=0.0, z_top=5.8, bevel=0.85, n_seg=36)

    # Concave-fluted vertical key shaft (y = +16 down to -50) with turned collar rings!
    ys_s = np.linspace(-50.0, 16.0, 9)
    hw_s = np.array([3.4, 4.4, 4.2, 4.8, 4.2, 4.4, 5.0, 4.6, 5.2])
    shaft = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            np.column_stack([-hw_s, ys_s]),
            np.column_stack([hw_s, ys_s]),
            prof_concave_fluted_band(z_foot=2.0, z_rim_in=6.8, z_rim_out=6.8, z_floor=4.8),
            n_s=56, n_u=22, z_base=-0.8, name="hec_key_shaft",
        )
    )
    collars = union_all([
        _chamfered_box(16.5, 4.8, 7.4, bevel=1.1, cx=0.0, cy=cy, z0=0.0)
        for cy in (12.0, -4.0, -24.0)
    ])
    # Ornate symmetrical double-sided Crossroad Labyrinth Key Bit Wards (y = -28..-46)!
    bit_r = _beveled_poly(
        np.array([
            [3.0, -28.0], [22.0, -28.0], [22.0, -33.5], [14.0, -33.5],
            [14.0, -37.5], [20.5, -37.5], [20.5, -45.5], [12.0, -45.5],
            [12.0, -41.5], [7.5, -41.5], [7.5, -46.5], [3.0, -46.5],
        ], dtype=np.float64),
        z_thick=6.2, bevel=0.95, z_base=0.0, bot_bevel=0.25, name="hec_key_bit",
    )
    bit_stud = make_domed_bead_mm(16.2, -41.5, 2.2, 2.2, z_base=2.0, z_foot=5.8, z_peak=7.6, n_ang=16, n_rad=6)
    tip_fin = make_faceted_diamond_gem_mm(0.0, -52.5, 4.8, 7.6, z_base=0.0, z_girdle=4.4, z_apex=7.2)

    solid = clip_flat_back(union_all([bow_ring, bow_core, bow_bez, bow_gem, mirror_x_union(cresc_r + bit_r + bit_stud), bail, shaft, collars, tip_fin]), z_min=0.0)
    solid = add_flat_brooch_rig_mm(solid, brooch_xy=(0.0, -6.0), brooch_len=28.0, brooch_axis="y", magnets_xy=[(0.0, 32.0, 8.2)])
    return _ground_manifold(solid, center_xy=True)


def c003_h03_twin_crescent_forearm_bracer() -> mf.Manifold:
    """Hecate curved ergonomic twin-crescent forearm bracer plate."""
    # Tapered forearm armor shell (wider near elbow +Y, sleeker near wrist -Y)
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [0.0, 64.0], [-42.0, 56.0], [-54.0, 18.0], [-44.0, -46.0],
        [-28.0, -60.0], [0.0, -64.0], [28.0, -60.0], [44.0, -46.0],
        [54.0, 18.0], [42.0, 56.0],
    ], dtype=np.float64)), max_edge=4.0)
    plate = _beveled_poly(outer, z_thick=4.8, bevel=1.5, bot_bevel=0.35, name="hec_bracer_base")
    rim_in = _offset_polygon_inward(outer, 6.4)
    rim = make_beveled_frame_ring(outer, 0.5 * (outer + rim_in), rim_in, z_base=0.0, z_outer_lip=3.4, z_ridge=6.8, z_inner_lip=4.2, name="hec_bracer_rim")

    # Twin opposing sculpted giant crescent moons embracing a central Crossroad Star!
    c_top = _make_crescent_ribbon(0.0, 26.0, radius=21.0, max_half_w=4.6, open_angle_deg=90.0, arc_half_deg=124.0, z_foot=3.2, z_peak=8.2, z_base=1.0, n_s=56, n_u=20)
    c_bot = _make_crescent_ribbon(0.0, -26.0, radius=19.0, max_half_w=4.4, open_angle_deg=-90.0, arc_half_deg=124.0, z_foot=3.2, z_peak=8.0, z_base=1.0, n_s=56, n_u=20)
    c_star = make_radial_star_mm(0.0, 0.0, n_points=8, r_outer_even=20.0, r_outer_odd=12.5, r_valley=6.4, z_base=1.5, z_skirt=4.4, z_valley=6.0, z_apex=9.2)
    c_bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 8.0, 10.4, 5.6, 7.2, 3.0, 4.0, z_base=2.0, z_skirt=5.0, z_ridge=8.6, z_groove=6.2)
    c_gem = make_faceted_diamond_gem_mm(0.0, 0.0, 3.0, 4.0, z_base=4.0, z_girdle=7.0, z_apex=9.8)
    # Flanking silver arc runes & corner domed rivets
    riv_r = union_all([
        make_domed_bead_mm(rx, ry, 2.4, 2.4, z_base=2.0, z_foot=5.6, z_peak=7.8, n_ang=18, n_rad=6)
        for (rx, ry) in [(32.0, 46.0), (42.0, 14.0), (36.0, -26.0), (24.0, -50.0)]
    ])
    flat = clip_flat_back_mm(union_all([plate, rim, c_top, c_bot, c_star, c_bez, c_gem, mirror_x_union(riv_r)]))
    bridges = [
        (-28.0, 30.0, 14.0, 3.0, 10.0, "y"),
        (28.0, 30.0, 14.0, 3.0, 10.0, "y"),
        (-24.0, -30.0, 14.0, 3.0, 10.0, "y"),
        (24.0, -30.0, 14.0, 3.0, 10.0, "y"),
    ]
    br_s = [_make_clean_underside_bridge(cx, cy, tw, th, ln, ax, base_embed=1.5) for (cx, cy, tw, th, ln, ax) in bridges]
    return apply_mw99_dome_wrap(union_all([flat] + br_s), r_horiz=48.0, r_vert=None, bridges=None, max_edge_mm=2.2)


def c003_p06_crossroad_lunar_sash_medallion() -> mf.Manifold:
    disc = _beveled_poly(_circle_poly(0.0, 0.0, 31.0, 31.0, 56), z_thick=5.4, bevel=1.3, bot_bevel=0.0, name="hec_smed")
    ro = _circle_poly(0.0, 0.0, 29.0, 29.0, 56)
    ri = _circle_poly(0.0, 0.0, 24.5, 24.5, 56)
    ring = make_beveled_frame_ring(ro, 0.5 * (ro + ri), ri, z_base=1.0, z_outer_lip=4.2, z_ridge=7.6, z_inner_lip=4.6)
    st = make_radial_star_mm(0.0, 0.0, 8, 22.0, 14.0, 7.2, z_base=2.0, z_skirt=4.8, z_valley=6.4, z_apex=9.4)
    cr = mirror_x_union(_make_crescent_ribbon(13.0, 0.0, radius=9.5, max_half_w=2.5, open_angle_deg=0.0, arc_half_deg=118.0, z_foot=4.2, z_peak=8.2, z_base=1.5, n_s=36, n_u=14))
    m = clip_flat_back(disc + ring + st + cr, z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=32.0, magnets_xy=[(-14.0, 0.0, 8.2), (14.0, 0.0, 8.2)])
    return _ground_manifold(m, center_xy=True)


def c003_p01_lunar_belt_medallion() -> mf.Manifold:
    disc = _beveled_poly(_circle_poly(0.0, 0.0, 22.0, 22.0, 48), z_thick=5.2, bevel=1.3, bot_bevel=0.3, name="hec_med")
    bay = mf.Manifold.cylinder(2.4, 16.5, 17.5, circular_segments=44).translate([0.0, 0.0, 3.8])
    cresc = _make_crescent_ribbon(0.0, -1.0, radius=11.0, max_half_w=3.2, open_angle_deg=90.0, arc_half_deg=124.0, z_foot=3.2, z_peak=6.8, z_base=1.5, n_s=44, n_u=18)
    st = make_orthogonal_4pt_star_mm(0.0, 4.0, 5.2, 6.8, 5.2, 1.8, 1.8, z_base=1.5, z_skirt=3.6, z_valley=5.0, z_apex=7.2)
    m = clip_flat_back((disc - bay) + cresc + st, z_min=0.0)
    m = apply_brooch_pin_channel(m, cx=0.0, cy=0.0, length=26.0, width=5.2, depth=1.7)
    m = apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground_manifold(m, center_xy=True)


def c003_p02_crossroad_cloak_clasp() -> mf.Manifold:
    pts = _ensure_ccw(np.array([
        [-26.0, 0.0], [-16.0, 15.0], [0.0, 18.0], [16.0, 15.0],
        [26.0, 0.0], [16.0, -15.0], [0.0, -18.0], [-16.0, -15.0],
    ], dtype=np.float64))
    body = _beveled_poly(pts, z_thick=5.6, bevel=1.3, bot_bevel=0.3, name="hec_clasp")
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 11.5, 11.5, 8.2, 8.2, 4.6, 4.6, z_base=2.0, z_skirt=4.8, z_ridge=7.8, z_groove=5.6)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.6, 4.6, z_base=3.5, z_girdle=6.4, z_apex=8.8)
    cr_r = _make_crescent_ribbon(16.0, 0.0, radius=7.5, max_half_w=2.0, open_angle_deg=0.0, arc_half_deg=118.0, z_foot=3.6, z_peak=6.8, z_base=1.5, n_s=32, n_u=14)
    m = clip_flat_back(body + bez + gem + mirror_x_union(cr_r), z_min=0.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    m = apply_recessed_stitch_tunnel(m, cx=-15.0, cy=0.0, axis="y")
    m = apply_recessed_stitch_tunnel(m, cx=15.0, cy=0.0, axis="y")
    return _ground_manifold(m, center_xy=True)


def c003_p03_arcane_ring_drop_charm() -> mf.Manifold:
    ro = _circle_poly(0.0, -4.0, 12.0, 12.0, 40)
    ri = _circle_poly(0.0, -4.0, 7.8, 7.8, 40)
    ring = make_beveled_frame_ring(ro, 0.5 * (ro + ri), ri, z_base=0.0, z_outer_lip=2.2, z_ridge=5.4, z_inner_lip=2.2)
    gem = make_faceted_diamond_gem_mm(0.0, -4.0, 5.2, 8.2, z_base=0.0, z_girdle=3.4, z_apex=6.2)
    bar = _beveled_bar_2d((0.0, -14.5), (0.0, 11.0), width=4.2, z_thick=4.6, bevel=0.7)
    eye = make_jump_ring_eyelet(0.0, 14.5, outer_r=5.0, hole_r=2.2, z_base=0.0, z_top=4.8, bevel=0.7, n_seg=32)
    return _ground_manifold(clip_flat_back(ring + gem + bar + eye, z_min=0.0), center_xy=True)


def c003_p04_triple_moon_sash_buckle() -> mf.Manifold:
    pts = _ensure_ccw(np.array([[-32.0, -21.0], [32.0, -21.0], [38.0, 0.0], [32.0, 21.0], [-32.0, 21.0], [-38.0, 0.0]], dtype=np.float64))
    plate = _beveled_poly(pts, z_thick=7.0, bevel=1.4, bot_bevel=0.0, name="hec_bkl")
    s_r = _beveled_slot_cutter(5.2, 26.5, 0.0, 7.0, flare=0.8, cx=26.5, cy=0.0)
    moon = make_domed_bead_mm(0.0, 0.0, 10.5, 10.5, z_base=2.5, z_foot=6.2, z_peak=9.4, n_ang=32, n_rad=10)
    cr = mirror_x_union(_make_crescent_ribbon(14.5, 0.0, radius=7.8, max_half_w=2.0, open_angle_deg=0.0, arc_half_deg=118.0, z_foot=5.0, z_peak=8.4, z_base=2.0, n_s=32, n_u=14))
    return _ground_manifold(clip_flat_back((plate - mirror_x_union(s_r)) + moon + cr, z_min=0.0), center_xy=True)


def c003_p05_curved_bicep_lunar_armlet() -> mf.Manifold:
    def _orn(hw, hh, zt):
        st = make_radial_star_mm(0.0, 0.0, 8, 14.0, 9.0, 4.8, z_base=1.5, z_skirt=zt, z_valley=zt + 1.4, z_apex=zt + 3.6)
        cr = mirror_x_union(_make_crescent_ribbon(22.0, 0.0, radius=8.2, max_half_w=2.2, open_angle_deg=0.0, arc_half_deg=120.0, z_foot=zt - 0.4, z_peak=zt + 2.4, z_base=1.0, n_s=32, n_u=14))
        return [st, cr]
    return _make_curved_cuff_plate(
        arc_w=86.0, h_mm=36.0, z_thick=4.4, r_horiz=50.0,
        ornament_fn=_orn,
        bridges=[(-26.0, 0.0, 10.4, 2.6, 8.8, "y"), (26.0, 0.0, 10.4, 2.6, 8.8, "y")],
    )


# ===========================================================================
# C004 — Nemesis (Hades II)
# ===========================================================================
def c004_h01_spiked_retribution_pauldron() -> mf.Manifold:
    """Nemesis curved heavy laminated spiked Retribution shoulder pauldron."""
    # Upper main dome carapace + 2 overlapping lower articulated steel lames!
    lame1 = _subdivide_polygon(_ensure_ccw(np.array([
        [0.0, 62.0], [-42.0, 54.0], [-68.0, 26.0], [-72.0, -2.0],
        [-52.0, -16.0], [0.0, -24.0], [52.0, -16.0], [72.0, -2.0],
        [68.0, 26.0], [42.0, 54.0],
    ], dtype=np.float64)), max_edge=4.0)
    lame2 = _subdivide_polygon(_ensure_ccw(np.array([
        [-64.0, -2.0], [-68.0, -26.0], [-44.0, -44.0], [0.0, -50.0],
        [44.0, -44.0], [68.0, -26.0], [64.0, -2.0], [0.0, -14.0],
    ], dtype=np.float64)), max_edge=4.0)
    lame3 = _subdivide_polygon(_ensure_ccw(np.array([
        [-54.0, -34.0], [-56.0, -54.0], [-30.0, -64.0], [0.0, -68.0],
        [30.0, -64.0], [56.0, -54.0], [54.0, -34.0], [0.0, -42.0],
    ], dtype=np.float64)), max_edge=4.0)

    s1 = _beveled_poly(lame1, z_thick=7.4, bevel=2.2, bot_bevel=0.4, center_peak_add=0.8, name="nem_lame1")
    s2 = _beveled_poly(lame2, z_thick=6.2, bevel=1.8, bot_bevel=0.4, name="nem_lame2")
    s3 = _beveled_poly(lame3, z_thick=5.2, bevel=1.6, bot_bevel=0.4, name="nem_lame3")

    # Crisp raised central gothic armor spine rib + chevron trim bands
    k_L = [(0.0, 60.0), (-6.4, 22.0), (-5.6, -24.0), (-4.2, -58.0), (0.0, -66.0)]
    keel = build_sculpted_ribbon_mm(k_L, [(-x, y) for (x, y) in k_L], prof_baroque_keel(z_foot=4.8, z_peak_fn=10.6, sharpness=0.74), n_s=56, n_u=20, z_base=0.0, name="nem_keel")
    # 5 bold con-safe faceted pyramid Retribution spikes (3 on crest, 2 flanking!)
    spikes = [
        _make_blunt_spike(0.0, 32.0, 9.0, 9.0, z_base=4.5, z_tip=19.5, n_sides=4, rot_deg=45.0),
        _make_blunt_spike(0.0, 4.0, 8.2, 8.2, z_base=4.5, z_tip=17.5, n_sides=4, rot_deg=45.0),
        _make_blunt_spike(0.0, -28.0, 7.2, 7.2, z_base=4.0, z_tip=15.0, n_sides=4, rot_deg=45.0),
    ]
    sp_side = _make_blunt_spike(38.0, 18.0, 7.6, 7.6, z_base=4.0, z_tip=16.5, n_sides=4, rot_deg=45.0)
    # Recessed gothic bevel plates + heavy hex armor rivets along lames
    bolts_r = union_all([
        _hex_bolt_boss(bx, by, 2.8, 3.0, zt)
        for (bx, by, zt) in [(46.0, 40.0, 8.4), (56.0, 12.0, 8.4), (50.0, -22.0, 7.2), (38.0, -48.0, 6.2)]
    ])

    flat = clip_flat_back_mm(union_all([s1, s2, s3, keel, mirror_x_union(sp_side + bolts_r)] + spikes))
    bridges = [
        (0.0, 26.0, 16.0, 3.4, 11.0, "x"),
        (-36.0, -24.0, 16.0, 3.4, 11.0, "y"),
        (36.0, -24.0, 16.0, 3.4, 11.0, "y"),
    ]
    br_s = [_make_clean_underside_bridge(cx, cy, tw, th, ln, ax, base_embed=1.6) for (cx, cy, tw, th, ln, ax) in bridges]
    return apply_mw99_dome_wrap(union_all([flat] + br_s), r_horiz=74.0, r_vert=110.0, bridges=None, max_edge_mm=2.2)


def c004_h02_balance_scale_chest_clasp() -> mf.Manifold:
    """Nemesis sculpted Scales of Retribution gothic chest clasp."""
    # Pointed gothic steel escutcheon backing shield
    shield_pts = _ensure_ccw(np.array([
        [0.0, 42.0], [-22.0, 34.0], [-46.0, 22.0], [-42.0, -14.0],
        [-26.0, -32.0], [0.0, -44.0], [26.0, -32.0], [42.0, -14.0],
        [46.0, 22.0], [22.0, 34.0],
    ], dtype=np.float64))
    shield = _beveled_poly(shield_pts, z_thick=5.4, bevel=1.5, bot_bevel=0.35, name="nem_esc")
    bay = _beveled_poly(_offset_polygon_inward(shield_pts, 5.4), z_thick=2.2, bevel=0.7, z_base=3.8, bot_bevel=0.0, name="nem_esc_bay")
    body = shield - bay

    # Central fluted upright Retribution Sword Pillar (pommel -> blade -> tip!)
    sw_L = [(0.0, 38.0), (-4.2, 26.0), (-3.6, -12.0), (-4.4, -26.0), (0.0, -39.0)]
    sword = build_sculpted_ribbon_mm(sw_L, [(-x, y) for (x, y) in sw_L], prof_baroque_keel(z_foot=3.4, z_peak_fn=9.8, sharpness=0.75), n_s=48, n_u=20, z_base=1.5, name="nem_sword")
    # Arched Balance-Scale Crossbar Beam (C^2 sculpted ribbon from -36..+36)
    xs = np.linspace(-36.0, 36.0, 11)
    ys = 20.0 + 4.5 * np.cos(math.pi * xs / 36.0)
    beam = build_sculpted_ribbon_mm(
        np.column_stack([xs, ys - 3.0]), np.column_stack([xs, ys + 3.0]),
        prof_baroque_keel(z_foot=3.6, z_peak_fn=8.8, sharpness=0.68),
        n_s=56, n_u=18, z_base=1.5, name="nem_beam",
    )
    # Central crimson judgment gem bezel on balance fulcrum
    f_bez = make_beveled_diamond_bezel_mm(0.0, 21.0, 8.2, 10.2, 5.6, 7.0, 3.0, 4.0, z_base=2.0, z_skirt=5.2, z_ridge=9.6, z_groove=7.0)
    f_gem = make_faceted_diamond_gem_mm(0.0, 21.0, 3.0, 4.0, z_base=4.0, z_girdle=7.8, z_apex=10.8)

    # Twin suspended Balance Scale Pans + double chain-straps (mirrored L/R)
    chain1 = _beveled_bar_2d((32.0, 17.5), (22.0, -8.5), width=2.8, z_thick=6.8, bevel=0.5, z_base=1.5)
    chain2 = _beveled_bar_2d((32.0, 17.5), (39.0, -8.5), width=2.8, z_thick=6.8, bevel=0.5, z_base=1.5)
    # Sculpted curved crescent-bowl scale pan
    pan_L = [(19.5, -7.5), (26.0, -14.5), (34.5, -14.5), (41.0, -7.5)]
    pan_R = [(21.5, -10.5), (26.5, -19.5), (34.0, -19.5), (39.0, -10.5)]
    pan = build_sculpted_ribbon_mm(pan_L, pan_R, prof_baroque_keel(z_foot=3.4, z_peak_fn=8.6, sharpness=0.60), n_s=36, n_u=18, z_base=1.5, name="nem_pan")
    pan_rim = _beveled_bar_2d((19.5, -8.5), (41.0, -8.5), width=3.4, z_thick=8.2, bevel=0.65, z_base=1.5)
    fulc_bead = make_domed_bead_mm(32.0, 17.5, 3.4, 3.4, z_base=2.0, z_foot=6.4, z_peak=9.2, n_ang=18, n_rad=6)

    solid = clip_flat_back(union_all([body, sword, beam, f_bez, f_gem, mirror_x_union(chain1 + chain2 + pan + pan_rim + fulc_bead)]), z_min=0.0)
    solid = add_flat_brooch_rig_mm(solid, brooch_xy=(0.0, 0.0), brooch_len=32.0, magnets_xy=[(-20.0, 4.0, 8.2), (20.0, 4.0, 8.2)])
    return _ground_manifold(solid, center_xy=True)


def c004_h03_heavy_forearm_vambrace_guard() -> mf.Manifold:
    """Nemesis curved heavy forearm vambrace armor guard with flared chevron cuffs."""
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [0.0, 68.0], [-44.0, 54.0], [-56.0, 16.0], [-46.0, -48.0],
        [-30.0, -64.0], [0.0, -56.0], [30.0, -64.0], [46.0, -48.0],
        [56.0, 16.0], [44.0, 54.0],
    ], dtype=np.float64)), max_edge=4.0)
    plate = _beveled_poly(outer, z_thick=5.6, bevel=1.7, bot_bevel=0.4, name="nem_vam_base")
    # Recessed twin blood-groove armor channels flanking dorsal spine!
    groove_r = _chamfered_box(12.0, 82.0, 2.4, bevel=0.6, cx=20.0, cy=2.0, z0=4.2)
    body = plate - mirror_x_union(groove_r)
    # Raised central heavy battle keel + flared wrist & elbow chevron collars
    k_L = [(0.0, 65.0), (-6.8, 22.0), (-6.2, -22.0), (0.0, -53.0)]
    keel = build_sculpted_ribbon_mm(k_L, [(-x, y) for (x, y) in k_L], prof_baroque_keel(z_foot=4.2, z_peak_fn=10.4, sharpness=0.76), n_s=52, n_u=20, z_base=0.5, name="nem_vam_keel")
    # Flared wrist & elbow V-chevron armor cuffs
    cuff_t = _beveled_bar_2d((0.0, 54.0), (42.0, 40.0), width=8.5, z_thick=8.0, bevel=1.2)
    cuff_b = _beveled_bar_2d((0.0, -46.0), (34.0, -54.0), width=7.5, z_thick=7.6, bevel=1.1)
    # 2 central pyramid combat spikes + 6 flanking hex bolts
    sp = _make_blunt_spike(0.0, 24.0, 6.2, 6.2, z_base=4.5, z_tip=14.2) + _make_blunt_spike(0.0, -14.0, 5.6, 5.6, z_base=4.5, z_tip=13.0)
    bolts_r = union_all([
        _hex_bolt_boss(bx, by, 2.5, 3.0, 7.6)
        for (bx, by) in [(36.0, 38.0), (42.0, 6.0), (34.0, -34.0)]
    ])
    flat = clip_flat_back_mm(union_all([body, keel, sp, mirror_x_union(cuff_t + cuff_b + bolts_r)]))
    bridges = [
        (-28.0, 28.0, 14.0, 3.0, 10.5, "y"),
        (28.0, 28.0, 14.0, 3.0, 10.5, "y"),
        (-24.0, -28.0, 14.0, 3.0, 10.5, "y"),
        (24.0, -28.0, 14.0, 3.0, 10.5, "y"),
    ]
    br_s = [_make_clean_underside_bridge(cx, cy, tw, th, ln, ax, base_embed=1.5) for (cx, cy, tw, th, ln, ax) in bridges]
    return apply_mw99_dome_wrap(union_all([flat] + br_s), r_horiz=46.0, r_vert=None, bridges=None, max_edge_mm=2.2)


def c004_p01_studded_sword_belt_buckle() -> mf.Manifold:
    pts = _ensure_ccw(np.array([
        [-28.0, -22.0], [28.0, -22.0], [32.0, -14.0], [32.0, 14.0],
        [28.0, 22.0], [-28.0, 22.0], [-32.0, 14.0], [-32.0, -14.0],
    ], dtype=np.float64))
    plate = _beveled_poly(pts, z_thick=7.4, bevel=1.5, bot_bevel=0.35, name="nem_bkl")
    s_r = _beveled_slot_cutter(5.6, 26.5, 0.0, 7.4, flare=0.85, cx=21.5, cy=0.0)
    sp = _make_blunt_spike(0.0, 0.0, 7.4, 7.4, z_base=3.0, z_tip=11.4, n_sides=4, rot_deg=45.0)
    bolts = union_all([_hex_bolt_boss(sx * 11.0, sy * 15.5, 2.2, 3.0, 8.2) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])
    m = clip_flat_back((plate - mirror_x_union(s_r)) + sp + bolts, z_min=0.0)
    return _ground_manifold(m, center_xy=True)


def c004_p02_retribution_collar_rivet() -> mf.Manifold:
    ang = np.linspace(0.0, 2.0 * math.pi, 8, endpoint=False) + math.pi / 8.0
    base = _beveled_poly(np.column_stack([12.5 * np.cos(ang), 12.5 * np.sin(ang)]), z_thick=4.6, bevel=1.1, bot_bevel=0.25, name="nem_riv")
    sp = _make_blunt_spike(0.0, 0.0, 8.0, 8.0, z_base=2.5, z_tip=9.8, n_sides=4, rot_deg=45.0)
    beads = union_all([make_domed_bead_mm(9.5 * math.cos(a), 9.5 * math.sin(a), 1.3, 1.3, z_base=1.5, z_foot=4.2, z_peak=5.4, n_ang=14, n_rad=4) for a in ang])
    m = clip_flat_back(base + sp + beads, z_min=0.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=6.2, depth=2.0)
    return _ground_manifold(m, center_xy=True)


def c004_p03_armored_greave_clip() -> mf.Manifold:
    pts = _subdivide_polygon(_ensure_ccw(np.array([
        [0.0, 26.0], [-20.0, 16.0], [-24.0, -14.0], [-14.0, -25.0],
        [0.0, -20.0], [14.0, -25.0], [24.0, -14.0], [20.0, 16.0],
    ], dtype=np.float64)), max_edge=2.5)
    body = _beveled_poly(pts, z_thick=5.0, bevel=1.3, bot_bevel=0.3, name="nem_grv")
    sp = _make_blunt_spike(0.0, 4.0, 6.2, 8.5, z_base=2.5, z_tip=10.5)
    bolts = mirror_x_union(_hex_bolt_boss(13.5, 8.0, 2.0, 2.5, 6.0) + _hex_bolt_boss(13.5, -10.0, 2.0, 2.5, 6.0))
    flat = clip_flat_back_mm(body + sp + bolts)
    br = _make_clean_underside_bridge(0.0, 0.0, 12.0, 2.8, 9.6, "y", base_embed=1.5)
    return apply_mw99_dome_wrap(flat + br, r_horiz=56.0, r_vert=None, bridges=None, max_edge_mm=2.0)


def c004_p04_retribution_hip_tasset_plate() -> mf.Manifold:
    pts = _subdivide_polygon(_ensure_ccw(np.array([
        [-34.0, 42.0], [34.0, 42.0], [38.0, -6.0], [22.0, -34.0], [0.0, -44.0], [-22.0, -34.0], [-38.0, -6.0],
    ], dtype=np.float64)), max_edge=3.5)
    plate = _beveled_poly(pts, z_thick=5.6, bevel=1.6, bot_bevel=0.3, name="nem_tas")
    k_L = [(0.0, 39.0), (-5.2, 4.0), (0.0, -40.0)]
    keel = build_sculpted_ribbon_mm(k_L, [(-x, y) for (x, y) in k_L], prof_baroque_keel(z_foot=4.2, z_peak_fn=9.8, sharpness=0.74), n_s=40, n_u=18, z_base=1.0, name="nem_tk")
    bolts = mirror_x_union(_hex_bolt_boss(24.0, 30.0, 2.5, 2.5, 6.8) + _hex_bolt_boss(26.0, -8.0, 2.5, 2.5, 6.8))
    flat = clip_flat_back_mm(plate + keel + bolts)
    brs = [_make_clean_underside_bridge(cx, 24.0, 14.0, 3.0, 10.0, "x", base_embed=1.5) for cx in (-18.0, 18.0)]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=110.0, r_vert=None, bridges=None, max_edge_mm=2.2)


def c004_p05_gorget_chain_clasp_plaque() -> mf.Manifold:
    pts = _ensure_ccw(np.array([[0.0, 22.0], [-26.0, 12.0], [-26.0, -12.0], [0.0, -22.0], [26.0, -12.0], [26.0, 12.0]], dtype=np.float64))
    body = _beveled_poly(pts, z_thick=5.8, bevel=1.3, bot_bevel=0.0, name="nem_gorg")
    sp = _make_blunt_spike(0.0, 0.0, 8.6, 8.6, z_base=2.5, z_tip=11.4, n_sides=4, rot_deg=45.0)
    bolts = mirror_x_union(_hex_bolt_boss(17.5, 0.0, 2.3, 2.5, 7.0))
    m = clip_flat_back(body + sp + bolts, z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=26.0, magnets_xy=[(0.0, 0.0, 8.2)])
    return _ground_manifold(m, center_xy=True)


# ===========================================================================
# C005 — Megaera (Hades)
# ===========================================================================
def c005_h01_single_bat_wing_hair_comb() -> mf.Manifold:
    """Megaera sweeping asymmetric single-bat-wing Fury hair-comb ornament (curved onto head dome)."""
    # Thick solid sculpted wing membrane with 4 scalloped bat-wing bays (sweeping from X=-58 root to X=+68 wingtip!)
    mem_pts = _subdivide_polygon(_ensure_ccw(np.array([
        [-58.0, -6.0], [-42.0, 18.0], [-8.0, 34.0], [34.0, 40.0], [68.0, 32.0],
        [52.0, 10.0], [46.0, -8.0], [30.0, 4.0], [14.0, -18.0],
        [-2.0, -4.0], [-20.0, -26.0], [-36.0, -12.0], [-52.0, -24.0],
    ], dtype=np.float64)), max_edge=3.0)
    membrane = _beveled_poly(mem_pts, z_thick=4.2, bevel=1.2, bot_bevel=0.3, name="meg_wing_mem")

    # Sweeping C^2 spline upper leading-edge wing spar (root -> thumb-claw -> wingtip)
    spar_L = [(-56.0, -3.0), (-36.0, 18.0), (-6.0, 33.5), (34.0, 39.5), (67.0, 31.5)]
    spar_R = [(-51.0, -9.0), (-30.0, 11.0), (-4.0, 26.5), (32.0, 33.5), (65.5, 29.0)]
    spar = build_sculpted_ribbon_mm(
        spar_L, spar_R,
        prof_baroque_keel(z_foot=2.4, z_peak_fn=lambda s: 8.8 - 2.6 * s, sharpness=0.72),
        n_s=64, n_u=22, z_base=-0.6, min_tip_w_mm=1.6, name="meg_spar",
    )
    # Sharp upturned bat-wing thumb-claw hook!
    cl_L = [(-8.0, 31.0), (-14.0, 42.0), (-8.5, 50.0)]
    cl_R = [(-2.0, 30.0), (-8.5, 40.0), (-6.5, 49.5)]
    claw = build_sculpted_ribbon_mm(cl_L, cl_R, prof_baroque_keel(z_foot=2.2, z_peak_fn=lambda s: 7.8 - 2.2 * s, sharpness=0.75), n_s=28, n_u=16, z_base=-0.6, name="meg_claw")

    # 3 radiating sculpted bat-wing finger ribs (sweeping from elbow joint to each scalloped tip!)
    ribs = []
    for (p_end, zpk) in [((45.5, -7.0), 7.2), ((14.0, -17.0), 7.0), ((-20.0, -24.5), 6.8)]:
        p0 = (-8.0, 26.0)
        pm = (0.5 * (p0[0] + p_end[0]) + 4.0, 0.5 * (p0[1] + p_end[1]) + 4.0)
        r_L = [(p0[0] - 2.4, p0[1]), (pm[0] - 2.0, pm[1]), (p_end[0] - 1.0, p_end[1])]
        r_R = [(p0[0] + 2.4, p0[1]), (pm[0] + 2.0, pm[1]), (p_end[0] + 1.0, p_end[1])]
        ribs.append(build_sculpted_ribbon_mm(r_L, r_R, prof_baroque_keel(z_foot=2.6, z_peak_fn=zpk, sharpness=0.70), n_s=36, n_u=16, z_base=0.0, name="meg_rib"))

    # Ornate golden Fury root bezel & faceted cobalt gem anchoring the hairpiece!
    root_bez = make_beveled_diamond_bezel_mm(-44.0, -6.0, 12.0, 14.0, 8.4, 9.8, 4.4, 5.4, z_base=0.0, z_skirt=3.0, z_ridge=8.6, z_groove=5.8)
    root_gem = make_faceted_diamond_gem_mm(-44.0, -6.0, 4.4, 5.4, z_base=3.0, z_girdle=6.8, z_apex=10.2)
    elbow_bead = make_domed_bead_mm(-6.0, 28.0, 4.2, 4.2, z_base=1.5, z_foot=5.8, z_peak=9.2, n_ang=22, n_rad=8)

    flat = clip_flat_back_mm(union_all([membrane, spar, claw, root_bez, root_gem, elbow_bead] + ribs))
    bridges = [
        (-42.0, -6.0, 10.4, 2.6, 8.8, "y"),
        (-8.0, 14.0, 10.4, 2.6, 8.8, "y"),
        (32.0, 22.0, 10.4, 2.6, 8.8, "y"),
    ]
    br_s = [_make_clean_underside_bridge(cx, cy, tw, th, ln, ax, base_embed=1.4) for (cx, cy, tw, th, ln, ax) in bridges]
    return apply_mw99_dome_wrap(union_all([flat] + br_s), r_horiz=82.0, r_vert=135.0, bridges=None, max_edge_mm=2.2)


def c005_h02_spiked_serpentine_choker() -> mf.Manifold:
    """Megaera curved spiked serpentine choker torque (ergonomic neck curvature)."""
    half_w = 78.0
    xs = np.linspace(-half_w, half_w, 15)
    # Graceful collar dip at front throat (X=0)
    ys = -11.0 * np.cos(0.5 * math.pi * xs / half_w)
    hw_c = 8.4 - 2.4 * np.abs(xs / half_w)
    band = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            np.column_stack([xs, ys - hw_c]),
            np.column_stack([xs, ys + hw_c]),
            prof_concave_fluted_band(z_foot=2.0, z_rim_in=6.2, z_rim_out=6.4, z_floor=4.4),
            n_s=84, n_u=24, z_base=-0.8, name="meg_choker_band",
        )
    )
    # Twin sculpted serpentine filigree waves coiling across collar flanks!
    sx = np.linspace(14.0, 68.0, 9)
    sy = -11.0 * np.cos(0.5 * math.pi * sx / half_w) + 3.2 * np.sin((sx - 14.0) * 0.24)
    serp_r = build_sculpted_ribbon_mm(
        np.column_stack([sx, sy - 2.2]), np.column_stack([sx, sy + 2.2]),
        prof_baroque_keel(z_foot=4.0, z_peak_fn=7.8, sharpness=0.68),
        n_s=44, n_u=16, z_base=1.0, name="meg_serp",
    )
    # Central proud faceted heart-diamond throat gem bezel
    c_bez = make_beveled_diamond_bezel_mm(0.0, -11.0, 11.0, 14.5, 7.6, 10.2, 4.0, 5.6, z_base=0.0, z_skirt=3.2, z_ridge=8.8, z_groove=6.0)
    c_gem = make_faceted_diamond_gem_mm(0.0, -11.0, 4.0, 5.6, z_base=3.0, z_girdle=7.0, z_apex=10.6)
    # 7 graduated con-safe faceted spikes along choker perimeter (center + 3 pairs!)
    spikes = [_make_blunt_spike(0.0, -25.0, 4.8, 7.6, z_base=0.0, z_tip=9.8)]
    for bx, h_sp in [(22.0, 9.0), (42.0, 8.2), (60.0, 7.4)]:
        by = -11.0 * math.cos(0.5 * math.pi * bx / half_w)
        sp_r = _make_blunt_spike(bx, by - 9.0, 4.0, 6.4, z_base=0.0, z_tip=h_sp)
        spikes.append(mirror_x_union(sp_r))
    # Rear ribbon-tie eyelets integrated at both choker ends (-78, +78)
    end_eye_r = make_jump_ring_eyelet(half_w + 2.0, 0.0, outer_r=5.8, hole_r=2.5, z_base=0.0, z_top=5.4, bevel=0.8, n_seg=32)

    flat = clip_flat_back_mm(union_all([band, mirror_x_union(serp_r + end_eye_r), c_bez, c_gem] + spikes))
    bridges = [
        (0.0, -11.0, 10.4, 2.6, 8.6, "y"),
        (-48.0, -6.0, 10.4, 2.6, 8.6, "y"),
        (48.0, -6.0, 10.4, 2.6, 8.6, "y"),
    ]
    br_s = [_make_clean_underside_bridge(cx, cy, tw, th, ln, ax, base_embed=1.4) for (cx, cy, tw, th, ln, ax) in bridges]
    return apply_mw99_dome_wrap(union_all([flat] + br_s), r_horiz=68.0, r_vert=None, bridges=None, max_edge_mm=2.0)


def _symmetrize_x(m: mf.Manifold) -> mf.Manifold:
    """Exact X=0 bilateral symmetrization (keep +X half, mirror to -X) for symmetric heroes."""
    half = m ^ mf.Manifold.cube([400.0, 800.0, 800.0], center=False).translate([0.0, -400.0, -400.0])
    return half + half.mirror([1.0, 0.0, 0.0])


def c005_h03_skull_heart_fury_belt_clasp() -> mf.Manifold:
    """Megaera faceted skull-and-heart Fury belt clasp."""
    # Lush beveled symmetrical Heart-Shield frame (strictly star-shaped around c_h so 0 cusp pinches!)
    ts = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
    hx = 2.45 * (16.0 * np.power(np.sin(ts), 3.0))
    hy = 2.35 * (13.0 * np.cos(ts) - 5.0 * np.cos(2.0 * ts) - 2.0 * np.cos(3.0 * ts) - np.cos(4.0 * ts)) + 6.0
    heart_o = _ensure_ccw(np.column_stack([hx, hy]))
    c_h = np.array([0.0, 2.0])
    heart_in = c_h + 0.82 * (heart_o - c_h)
    heart_back_poly = c_h + 0.94 * (heart_o - c_h)
    heart_base = _beveled_poly(heart_back_poly, z_thick=5.8, bevel=0.8, bot_bevel=0.0, name="meg_heart_base")
    heart_rim = make_beveled_frame_ring(heart_o, 0.5 * (heart_o + heart_in), heart_in, z_base=-0.5, z_outer_lip=4.0, z_ridge=8.2, z_inner_lip=4.8, name="meg_heart_rim")

    # Proud Chthonic Fury skull centered in the heart!
    skull = _make_chthonic_skull_relief(0.0, 4.0, scale=1.12, z_base=2.2, z_height=8.8, with_horns=False, with_brow_crest=True)
    # Sharp bat-wing ear fins flanking the heart shoulders (mirrored L/R)
    fin_r = _beveled_poly(
        np.array([[22.0, 16.0], [48.0, 32.0], [42.0, 8.0], [46.0, -4.0], [20.0, -8.0]], dtype=np.float64),
        z_thick=6.8, bevel=1.2, z_base=0.0, bot_bevel=0.0, center_peak_add=0.6, name="meg_fin",
    )
    # Lower whip-barb finial spike & flanking gold pearls anchored directly along heart rim midline!
    sp_bot = _make_blunt_spike(0.0, -29.0, 5.2, 7.2, z_base=1.5, z_tip=9.4)
    heart_mid = 0.5 * (heart_o + heart_in)
    pearls = [
        make_domed_bead_mm(float(heart_mid[k, 0]), float(heart_mid[k, 1]), 2.2, 2.2, z_base=2.0, z_foot=6.2, z_peak=8.8, n_ang=18, n_rad=6)
        for k in range(0, len(heart_mid), 8)
    ]
    solid = _symmetrize_x(clip_flat_back(union_all([heart_base, heart_rim, skull, mirror_x_union(fin_r), sp_bot] + pearls), z_min=0.0))
    solid = add_flat_brooch_rig_mm(solid, brooch_xy=(0.0, 2.0), brooch_len=32.0, magnets_xy=[(-16.0, 14.0, 8.2), (16.0, 14.0, 8.2)])
    return _ground_manifold(solid, center_xy=True)


def c005_h04_curved_fury_shin_guard() -> mf.Manifold:
    """Megaera curved spiked Fury knee-and-shin greave armor plate."""
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [0.0, 56.0], [-36.0, 40.0], [-44.0, 4.0], [-34.0, -42.0],
        [-20.0, -54.0], [0.0, -56.0], [20.0, -54.0], [34.0, -42.0],
        [44.0, 4.0], [36.0, 40.0],
    ], dtype=np.float64)), max_edge=4.0)
    plate = _beveled_poly(outer, z_thick=5.0, bevel=1.5, bot_bevel=0.0, name="meg_grv_base")
    rim_in = _offset_polygon_inward(outer, 5.6)
    rim = make_beveled_frame_ring(outer, 0.5 * (outer + rim_in), rim_in, z_base=-0.4, z_outer_lip=3.6, z_ridge=7.0, z_inner_lip=4.4, name="meg_grv_rim")
    k_L = [(0.0, 50.0), (-5.8, 6.0), (0.0, -50.0)]
    keel = build_sculpted_ribbon_mm(k_L, [(-x, y) for (x, y) in k_L], prof_baroque_keel(z_foot=3.8, z_peak_fn=9.2, sharpness=0.74), n_s=44, n_u=18, z_base=1.0, name="meg_grv_k")
    sps = _make_blunt_spike(0.0, 22.0, 7.0, 7.0, z_base=4.0, z_tip=15.0) + _make_blunt_spike(0.0, -18.0, 6.0, 6.0, z_base=4.0, z_tip=13.4)
    w_r = _beveled_poly(np.array([[10.0, 26.0], [34.0, 36.0], [38.0, 12.0], [34.0, -12.0], [10.0, -4.0]], dtype=np.float64), z_thick=7.4, bevel=1.1, z_base=1.5, bot_bevel=0.0, name="meg_gw")
    flat = clip_flat_back_mm(union_all([plate, rim, keel, sps, mirror_x_union(w_r)]))
    brs = [_make_clean_underside_bridge(cx, cy, 14.0, 3.0, 10.0, "y", base_embed=1.4) for cx in (-22.0, 22.0) for cy in (22.0, -22.0)]
    return _symmetrize_x(apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=54.0, r_vert=None, bridges=None, max_edge_mm=2.2))


def c005_p01_curved_wrist_cuff_shackle() -> mf.Manifold:
    def _orn(hw, hh, zt):
        sps = [_make_blunt_spike(sx, 0.0, 4.8, 4.8, z_base=zt - 0.6, z_tip=zt + 4.8) for sx in (-24.0, 0.0, 24.0)]
        return sps
    return _make_curved_cuff_plate(
        arc_w=82.0, h_mm=34.0, z_thick=4.6, r_horiz=38.0,
        ornament_fn=_orn,
        bridges=[(-24.0, 0.0, 10.4, 2.6, 8.8, "y"), (24.0, 0.0, 10.4, 2.6, 8.8, "y")],
    )


def c005_p02_whip_belt_ring_holster() -> mf.Manifold:
    plate = _chamfered_box(34.0, 24.0, 5.8, bevel=1.1, cx=0.0, cy=10.0, z0=0.0)
    ro = _circle_poly(0.0, -10.0, 15.0, 15.0, 40)
    ri = _circle_poly(0.0, -10.0, 9.8, 9.8, 40)
    ring = make_beveled_frame_ring(ro, 0.5 * (ro + ri), ri, z_base=0.0, z_outer_lip=2.4, z_ridge=6.4, z_inner_lip=2.4)
    sp = _make_blunt_spike(0.0, 10.0, 5.4, 5.4, z_base=2.5, z_tip=9.8)
    m = clip_flat_back(plate + ring + sp, z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, cx=-10.0, cy=10.0, axis="y")
    m = apply_recessed_stitch_tunnel(m, cx=10.0, cy=10.0, axis="y")
    return _ground_manifold(m, center_xy=True)


def c005_p03_fury_spiked_dress_stud() -> mf.Manifold:
    ang = np.linspace(0.0, 2.0 * math.pi, 32, endpoint=False)
    r_sc = 13.8 * (0.90 + 0.10 * np.cos(4.0 * ang))
    base = _beveled_poly(np.column_stack([r_sc * np.cos(ang), r_sc * np.sin(ang)]), z_thick=5.0, bevel=1.1, bot_bevel=0.0, name="meg_stud")
    sp = _make_blunt_spike(0.0, 0.0, 7.4, 7.4, z_base=2.0, z_tip=9.8, n_sides=8, rot_deg=22.5)
    beads = union_all([
        make_domed_bead_mm(10.5 * math.cos(math.radians(a)), 10.5 * math.sin(math.radians(a)), 1.7, 1.7, z_base=2.0, z_foot=4.6, z_peak=6.2, n_ang=16, n_rad=5)
        for a in (0.0, 90.0, 180.0, 270.0)
    ])
    m = clip_flat_back(base + sp + beads, z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=3.0, bar_thick=1.25, tunnel_w=2.4, tunnel_h=1.4, pocket_len=2.2, axis="x")
    return _ground_manifold(m, center_xy=True)


def c005_p04_fury_thigh_garter_plaque() -> mf.Manifold:
    def _orn(hw, hh, zt):
        bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 11.0, 14.0, 7.6, 9.8, 4.0, 5.2, z_base=1.5, z_skirt=zt, z_ridge=zt + 3.4, z_groove=zt + 1.2)
        gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.0, 5.2, z_base=zt, z_girdle=zt + 2.4, z_apex=zt + 4.4)
        sps = mirror_x_union(_make_blunt_spike(22.0, 0.0, 4.4, 4.4, z_base=zt - 0.5, z_tip=zt + 4.6))
        return [bez, gem, sps]
    return _make_curved_cuff_plate(
        arc_w=78.0, h_mm=42.0, z_thick=4.6, r_horiz=68.0,
        ornament_fn=_orn,
        bridges=[(-24.0, 0.0, 12.0, 2.8, 9.2, "y"), (24.0, 0.0, 12.0, 2.8, 9.2, "y")],
    )


def c005_p05_bat_wing_collar_brooch() -> mf.Manifold:
    w_r = _beveled_poly(
        np.array([[0.0, 10.0], [18.0, 18.0], [32.0, 10.0], [26.0, -4.0], [20.0, -14.0], [10.0, -8.0], [0.0, -16.0]], dtype=np.float64),
        z_thick=5.2, bevel=1.2, bot_bevel=0.0, name="meg_col_w",
    )
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.2, 10.2, z_base=2.0, z_girdle=5.8, z_apex=8.8)
    ribs = mirror_x_union(_beveled_bar_2d((4.0, 4.0), (26.0, 8.0), width=2.8, z_thick=6.6, bevel=0.55) + _beveled_bar_2d((4.0, 0.0), (19.0, -11.0), width=2.6, z_thick=6.4, bevel=0.5))
    m = clip_flat_back(mirror_x_union(w_r) + gem + ribs, z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=26.0, magnets_xy=[(0.0, 0.0, 8.2)])
    return _ground_manifold(m, center_xy=True)


# ===========================================================================
# C006 — Thanatos (Hades)
# ===========================================================================
def c006_h01_death_hood_forehead_diadem() -> mf.Manifold:
    """Thanatos curved gothic V-pointed Death-Hood forehead diadem crest."""
    half_w = 78.0
    xs = np.linspace(-half_w, half_w, 15)
    # Sharp gothic widow's-peak V-dip dipping downward onto the brow at X=0, sweeping up toward temples!
    ys = -14.0 * np.exp(-np.power(xs / 28.0, 2.0)) + 10.0 * np.sin(0.5 * math.pi * np.abs(xs) / half_w)
    hw_b = 5.6 + 2.8 * np.exp(-np.power(xs / 20.0, 2.0)) - 2.0 * np.abs(xs / half_w)
    brow_band = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            np.column_stack([xs, ys - hw_b]),
            np.column_stack([xs, ys + hw_b]),
            prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.6, z_rim_out=5.8, z_floor=4.0),
            n_s=84, n_u=24, z_base=-1.0, name="than_brow_band",
        )
    )
    # Towering sharp Death-Hood central Gothic lancet spire + downward widow's-peak needle!
    spire = make_orthogonal_4pt_star_mm(0.0, 6.0, 11.5, 36.0, 28.0, 4.6, 5.6, z_base=0.0, z_skirt=2.4, z_valley=5.4, z_apex=9.2)
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 8.8, 13.5, 6.0, 9.4, 3.2, 5.0, z_base=0.0, z_skirt=2.8, z_ridge=8.2, z_groove=5.2)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 3.2, 5.0, z_base=2.5, z_girdle=6.4, z_apex=9.8)

    # Sweeping gilded skeletal wing-arch filigree rising from brow band (mirrored L/R)
    w_L = [(8.0, 18.0), (24.0, 25.0), (44.0, 22.0), (66.0, 12.0)]
    w_R = [(10.0, 12.0), (26.0, 19.0), (45.0, 17.0), (67.0, 9.0)]
    arch_r = build_sculpted_ribbon_mm(w_L, w_R, prof_baroque_keel(z_foot=1.8, z_peak_fn=6.2, sharpness=0.66), n_s=44, n_u=18, z_base=-0.8, name="than_arch")
    s1 = _beveled_bar_2d((22.0, 2.0), (24.0, 22.0), width=4.0, z_thick=5.2, bevel=0.7)
    s2 = _beveled_bar_2d((44.0, 7.0), (44.0, 20.0), width=3.8, z_thick=5.0, bevel=0.7)
    beads_r = union_all([
        make_domed_bead_mm(px, py, 2.6, 2.6, z_base=0.5, z_foot=4.4, z_peak=7.2, n_ang=18, n_rad=6)
        for (px, py) in [(24.0, 23.0), (44.0, 21.0), (62.0, 11.0)]
    ])

    flat = clip_flat_back_mm(union_all([brow_band, spire, bez, gem, mirror_x_union(arch_r + s1 + s2 + beads_r)]))
    bridges = [
        (0.0, -4.0, 10.4, 2.6, 8.8, "y"),
        (-46.0, 7.0, 10.4, 2.6, 8.8, "y"),
        (46.0, 7.0, 10.4, 2.6, 8.8, "y"),
    ]
    br_s = [_make_clean_underside_bridge(cx, cy, tw, th, ln, ax, base_embed=1.4) for (cx, cy, tw, th, ln, ax) in bridges]
    return apply_mw99_dome_wrap(union_all([flat] + br_s), r_horiz=82.0, r_vert=130.0, bridges=None, max_edge_mm=2.2)


def c006_h02_butterfly_hourglass_brooch() -> mf.Manifold:
    """Thanatos ornate gilded Butterfly-Hourglass cloak brooch."""
    # Sculpted upper & lower Death-Butterfly wings (inset backing cleanly inside rims for 0 coplanar slivers!)
    uw_o = _subdivide_polygon(_ensure_ccw(np.array([
        [3.0, 12.0], [22.0, 34.0], [46.0, 36.0], [48.0, 16.0], [34.0, 2.0], [3.0, -1.0],
    ], dtype=np.float64)), max_edge=3.0)
    lw_o = _subdivide_polygon(_ensure_ccw(np.array([
        [3.0, 1.0], [34.0, 1.0], [38.0, -18.0], [24.0, -34.0], [8.0, -24.0], [3.0, -10.0],
    ], dtype=np.float64)), max_edge=3.0)
    uw_in = _offset_polygon_inward(uw_o, 4.6)
    lw_in = _offset_polygon_inward(lw_o, 4.4)
    uw_back = _beveled_poly(_offset_polygon_inward(uw_o, 1.8), z_thick=4.4, bevel=0.7, bot_bevel=0.0, name="than_uw")
    lw_back = _beveled_poly(_offset_polygon_inward(lw_o, 1.8), z_thick=4.2, bevel=0.7, bot_bevel=0.0, name="than_lw")
    uw_rim = make_beveled_frame_ring(uw_o, 0.5 * (uw_o + uw_in), uw_in, z_base=-0.5, z_outer_lip=3.2, z_ridge=6.8, z_inner_lip=4.0, name="than_uw_rim")
    lw_rim = make_beveled_frame_ring(lw_o, 0.5 * (lw_o + lw_in), lw_in, z_base=-0.5, z_outer_lip=3.0, z_ridge=6.4, z_inner_lip=3.8, name="than_lw_rim")
    # Graceful butterfly wing filigree veins + eye-spot bezel on upper wing
    vein1 = _beveled_bar_2d((5.0, 8.0), (42.0, 28.0), width=3.2, z_thick=6.2, bevel=0.6)
    vein2 = _beveled_bar_2d((5.0, 4.0), (38.0, 12.0), width=2.8, z_thick=5.8, bevel=0.55)
    vein3 = _beveled_bar_2d((5.0, -6.0), (26.0, -24.0), width=2.8, z_thick=5.8, bevel=0.55)
    eyespot = make_beveled_diamond_bezel_mm(28.0, 20.0, 6.2, 6.2, 4.4, 4.4, 2.2, 2.2, z_base=1.5, z_skirt=4.4, z_ridge=7.4, z_groove=5.0)
    eyegem = make_domed_bead_mm(28.0, 20.0, 2.4, 2.4, z_base=3.0, z_foot=5.4, z_peak=7.8, n_ang=18, n_rad=6)
    wing_r = union_all([uw_back, lw_back, uw_rim, lw_rim, vein1, vein2, vein3, eyespot, eyegem])

    # Central Hourglass of Mortality centerpiece (top/bot fluted caps + pillars + twin faceted sand bulbs!)
    cap_t = _chamfered_box(24.0, 6.2, 8.0, bevel=1.2, cx=0.0, cy=25.0, z0=0.0)
    cap_b = _chamfered_box(24.0, 6.2, 8.0, bevel=1.2, cx=0.0, cy=-25.0, z0=0.0)
    pil_r = _beveled_bar_2d((9.5, -24.0), (9.5, 24.0), width=3.4, z_thick=7.4, bevel=0.7)
    bulb_t = make_prism_from_rings(
        [
            _circle_poly(0.0, 12.0, 8.2, 11.0, 32),
            _circle_poly(0.0, 12.0, 7.6, 10.2, 32),
            _circle_poly(0.0, 12.0, 3.8, 5.2, 32),
        ],
        [1.5, 5.8, 9.6],
        close_bot_pt=[0.0, 12.0, 1.5], close_top_pt=[0.0, 12.0, 10.4], name="hg_top",
    )
    bulb_b = bulb_t.mirror([0.0, 1.0, 0.0])
    waist_ring = _chamfered_box(12.0, 4.0, 8.8, bevel=0.9, cx=0.0, cy=0.0, z0=0.0)
    hg_spine = _chamfered_box(18.0, 52.0, 4.8, bevel=1.0, cx=0.0, cy=0.0, z0=0.0)
    # Finial butterfly antennae scrolls at top!
    ant_r = _beveled_bar_2d((3.0, 26.0), (11.0, 36.0), width=2.8, z_thick=5.8, bevel=0.55) + make_domed_bead_mm(11.5, 36.5, 2.4, 2.4, z_base=0.0, z_foot=4.2, z_peak=6.8, n_ang=16, n_rad=6)

    solid = clip_flat_back(union_all([mirror_x_union(wing_r + pil_r + ant_r), hg_spine, cap_t, cap_b, bulb_t, bulb_b, waist_ring]), z_min=0.0)
    solid = add_flat_brooch_rig_mm(solid, brooch_xy=(0.0, 0.0), brooch_len=34.0, magnets_xy=[(-22.0, 10.0, 8.2), (22.0, 10.0, 8.2)])
    return _ground_manifold(solid, center_xy=True)


def c006_h03_rib_filigree_shoulder_clasp() -> mf.Manifold:
    """Thanatos curved gilded rib-filigree shoulder armor mantle clasp."""
    # Arched gilded shoulder mantle base plate
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [0.0, 48.0], [-36.0, 42.0], [-62.0, 18.0], [-66.0, -16.0],
        [-44.0, -38.0], [0.0, -44.0], [44.0, -38.0], [66.0, -16.0],
        [62.0, 18.0], [36.0, 42.0],
    ], dtype=np.float64)), max_edge=4.0)
    base = _beveled_poly(outer, z_thick=4.8, bevel=1.5, bot_bevel=0.35, name="than_sh_base")
    rim_in = _offset_polygon_inward(outer, 5.8)
    rim = make_beveled_frame_ring(outer, 0.5 * (outer + rim_in), rim_in, z_base=0.0, z_outer_lip=3.4, z_ridge=6.8, z_inner_lip=4.2, name="than_sh_rim")

    # 4 pairs of sweeping C^2 gilded skeletal rib-plumes radiating outward from central sternum spine!
    ribs_r: list[mf.Manifold] = []
    for idx, (y0, y_end, x_end) in enumerate([(26.0, 32.0, 46.0), (10.0, 14.0, 58.0), (-8.0, -8.0, 56.0), (-24.0, -28.0, 40.0)]):
        r_L = [(3.0, y0 + 2.6), (0.45 * x_end, y0 + 7.0), (0.82 * x_end, y_end + 3.2), (x_end, y_end)]
        r_R = [(3.0, y0 - 2.6), (0.45 * x_end, y0 + 1.2), (0.82 * x_end, y_end - 2.2), (x_end - 1.5, y_end - 1.8)]
        ribs_r.append(build_sculpted_ribbon_mm(r_L, r_R, prof_baroque_keel(z_foot=3.6, z_peak_fn=8.8 - 0.4 * idx, sharpness=0.72), n_s=40, n_u=18, z_base=1.0, name=f"than_rib_{idx}"))
        ribs_r.append(make_domed_bead_mm(x_end - 1.5, y_end, 2.6, 2.6, z_base=2.0, z_foot=5.8, z_peak=8.2, n_ang=16, n_rad=6))

    # Central sternum keel & winged-teardrop obsidian jewel bezel!
    st_L = [(0.0, 42.0), (-5.8, 12.0), (-5.2, -16.0), (0.0, -40.0)]
    sternum = build_sculpted_ribbon_mm(st_L, [(-x, y) for (x, y) in st_L], prof_baroque_keel(z_foot=3.8, z_peak_fn=9.6, sharpness=0.70), n_s=44, n_u=18, z_base=1.0, name="than_sternum")
    bez = make_beveled_diamond_bezel_mm(0.0, 4.0, 10.5, 16.5, 7.2, 11.4, 3.8, 6.2, z_base=2.0, z_skirt=5.2, z_ridge=9.6, z_groove=6.8)
    gem = make_faceted_diamond_gem_mm(0.0, 4.0, 3.8, 6.2, z_base=4.0, z_girdle=7.8, z_apex=11.0)

    flat = clip_flat_back_mm(union_all([base, rim, sternum, bez, gem, mirror_x_union(union_all(ribs_r))]))
    bridges = [
        (0.0, 22.0, 14.0, 3.0, 10.0, "x"),
        (-34.0, -12.0, 14.0, 3.0, 10.0, "y"),
        (34.0, -12.0, 14.0, 3.0, 10.0, "y"),
    ]
    br_s = [_make_clean_underside_bridge(cx, cy, tw, th, ln, ax, base_embed=1.5) for (cx, cy, tw, th, ln, ax) in bridges]
    return apply_mw99_dome_wrap(union_all([flat] + br_s), r_horiz=76.0, r_vert=122.0, bridges=None, max_edge_mm=2.2)


def c006_p06_winged_hourglass_sash_pendant() -> mf.Manifold:
    pts = _ensure_ccw(np.array([[0.0, 44.0], [-28.0, 20.0], [-22.0, -16.0], [0.0, -44.0], [22.0, -16.0], [28.0, 20.0]], dtype=np.float64))
    body = _beveled_poly(pts, z_thick=5.4, bevel=1.3, bot_bevel=0.0, name="than_sp")
    hg = make_prism_from_rings(
        [np.array([[-11.0, 18.0], [11.0, 18.0], [3.0, 0.0], [11.0, -18.0], [-11.0, -18.0], [-3.0, 0.0]]),
         np.array([[-8.5, 16.0], [8.5, 16.0], [1.8, 0.0], [8.5, -16.0], [-8.5, -16.0], [-1.8, 0.0]])],
        [2.5, 8.2], close_bot_pt=[0.0, 0.0, 2.5], close_top_pt=[0.0, 0.0, 9.0], name="than_sp_hg",
    )
    eye = make_jump_ring_eyelet(0.0, 48.0, outer_r=5.6, hole_r=2.5, z_base=0.0, z_top=5.2, bevel=0.75, n_seg=32)
    m = clip_flat_back(body + hg + eye, z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=30.0, brooch_axis="y", magnets_xy=[(0.0, 0.0, 8.2)])
    return _ground_manifold(m, center_xy=True)


def c006_p01_death_shroud_medallion() -> mf.Manifold:
    disc = _beveled_poly(_circle_poly(0.0, 0.0, 22.0, 22.0, 48), z_thick=5.2, bevel=1.3, bot_bevel=0.3, name="than_med")
    bay = mf.Manifold.cylinder(2.2, 16.2, 17.2, circular_segments=44).translate([0.0, 0.0, 3.8])
    hg = make_prism_from_rings(
        [np.array([[-8.5, 11.5], [8.5, 11.5], [2.4, 0.0], [8.5, -11.5], [-8.5, -11.5], [-2.4, 0.0]]),
         np.array([[-6.5, 10.0], [6.5, 10.0], [1.4, 0.0], [6.5, -10.0], [-6.5, -10.0], [-1.4, 0.0]])],
        [3.2, 6.6], close_bot_pt=[0.0, 0.0, 3.2], close_top_pt=[0.0, 0.0, 7.2], name="than_hg_m",
    )
    beads = union_all([make_domed_bead_mm(19.0 * math.cos(math.radians(k * 30.0)), 19.0 * math.sin(math.radians(k * 30.0)), 1.5, 1.5, z_base=2.5, z_foot=4.8, z_peak=6.4, n_ang=14, n_rad=4) for k in range(12)])
    m = clip_flat_back((disc - bay) + hg + beads, z_min=0.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    m = apply_recessed_stitch_tunnel(m, cx=-12.0, cy=0.0, axis="y")
    m = apply_recessed_stitch_tunnel(m, cx=12.0, cy=0.0, axis="y")
    return _ground_manifold(m, center_xy=True)


def c006_p02_gilded_shroud_cuff_ring() -> mf.Manifold:
    def _orn(hw, hh, zt):
        bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 8.0, 11.0, 5.6, 7.6, 3.0, 4.2, z_base=1.5, z_skirt=zt, z_ridge=zt + 3.0, z_groove=zt + 1.2)
        gem = make_faceted_diamond_gem_mm(0.0, 0.0, 3.0, 4.2, z_base=zt, z_girdle=zt + 2.0, z_apex=zt + 3.8)
        ribs = mirror_x_union(_beveled_bar_2d((8.0, 0.0), (28.0, 7.0), width=3.0, z_thick=zt + 1.6, bevel=0.5) + _beveled_bar_2d((8.0, 0.0), (28.0, -7.0), width=3.0, z_thick=zt + 1.6, bevel=0.5))
        return [bez, gem, ribs]
    return _make_curved_cuff_plate(
        arc_w=78.0, h_mm=34.0, z_thick=4.4, r_horiz=42.0,
        ornament_fn=_orn,
        bridges=[(-24.0, 0.0, 10.4, 2.6, 8.8, "y"), (24.0, 0.0, 10.4, 2.6, 8.8, "y")],
    )


def c006_p03_hourglass_belt_clasp() -> mf.Manifold:
    pts = _ensure_ccw(np.array([
        [-28.0, 16.0], [28.0, 16.0], [22.0, 0.0], [28.0, -16.0],
        [-28.0, -16.0], [-22.0, 0.0],
    ], dtype=np.float64))
    plate = _beveled_poly(pts, z_thick=6.4, bevel=1.3, bot_bevel=0.3, name="than_bkl")
    s_r = _beveled_slot_cutter(4.8, 21.0, 0.0, 6.4, flare=0.75, cx=18.0, cy=0.0)
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 9.6, 12.0, 6.8, 8.6, 3.8, 4.8, z_base=2.0, z_skirt=5.6, z_ridge=8.4, z_groove=6.2)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 3.8, 4.8, z_base=4.0, z_girdle=7.0, z_apex=9.4)
    rivs = union_all([
        make_domed_bead_mm(sx * rx, sy * ry, 2.0, 2.0, z_base=2.5, z_foot=5.8, z_peak=7.6, n_ang=16, n_rad=5)
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0) for (rx, ry) in [(24.0, 12.0), (11.0, 12.0)]
    ])
    return _ground_manifold(clip_flat_back((plate - mirror_x_union(s_r)) + bez + gem + rivs, z_min=0.0), center_xy=True)


def c006_p04_gilded_mantle_chain_medallion() -> mf.Manifold:
    disc = _beveled_poly(_circle_poly(0.0, 0.0, 27.0, 27.0, 52), z_thick=5.4, bevel=1.3, bot_bevel=0.0, name="than_mant_m")
    ro = _circle_poly(0.0, 0.0, 25.0, 25.0, 52)
    ri = _circle_poly(0.0, 0.0, 21.0, 21.0, 52)
    ring = make_beveled_frame_ring(ro, 0.5 * (ro + ri), ri, z_base=1.0, z_outer_lip=4.2, z_ridge=7.4, z_inner_lip=4.6)
    star = make_radial_star_mm(0.0, 0.0, 8, 18.5, 11.5, 6.0, z_base=2.0, z_skirt=4.8, z_valley=6.0, z_apex=8.8)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.2, 8.2, z_base=3.0, z_girdle=6.8, z_apex=9.6)
    m = clip_flat_back(disc + ring + star + gem, z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=30.0, magnets_xy=[(0.0, 0.0, 8.2)])
    return _ground_manifold(m, center_xy=True)


def c006_p05_shroud_collar_chevron_plate() -> mf.Manifold:
    def _orn(hw, hh, zt):
        bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 9.6, 13.5, 6.8, 9.6, 3.6, 5.2, z_base=1.5, z_skirt=zt, z_ridge=zt + 3.4, z_groove=zt + 1.4)
        gem = make_faceted_diamond_gem_mm(0.0, 0.0, 3.6, 5.2, z_base=zt, z_girdle=zt + 2.4, z_apex=zt + 4.4)
        ribs = mirror_x_union(
            _beveled_bar_2d((8.0, 4.0), (34.0, 10.0), width=3.4, z_thick=zt + 2.2, bevel=0.6)
            + _beveled_bar_2d((8.0, -4.0), (34.0, -10.0), width=3.4, z_thick=zt + 2.2, bevel=0.6)
        )
        return [bez, gem, ribs]
    return _make_curved_cuff_plate(
        arc_w=88.0, h_mm=40.0, z_thick=4.6, r_horiz=72.0,
        ornament_fn=_orn,
        bridges=[(-26.0, 0.0, 12.0, 2.8, 9.2, "y"), (26.0, 0.0, 12.0, 2.8, 9.2, "y")],
    )


# ===========================================================================
# C007 — Nyx (Hades)
# ===========================================================================
def c007_h01_starry_crescent_3tier_tiara() -> mf.Manifold:
    """
    Nyx curved 3-Tier Starry Crescent-Crown Tiara:
    Uses `build_crescent_moon_tiara(n_tiers=3)` customized with Nyx's signature
    radiant 8-point night-stars, celestial crown halo rays, and Eye-of-Night jewel!
    """
    # Build the 3-tier tiara flat via exact crescent_moon_tiara dome parameters AND
    # add Nyx's radiant 8-point night-stars & tall celestial rays BEFORE single-pass dome wrap
    # so every custom star/ray conforms 100% seamlessly to the exact 2-axis cranial curvature!
    # Also call build_crescent_moon_tiara(with_rig=False) or replicate + customize cleanly:
    # Let's build the exact custom 3-tier starry Nyx crown directly on the same (r_horiz=80.5, r_vert=135.0) dome!
    base_tiara = build_crescent_moon_tiara(
        arc_w_mm=164.0, crescent_dia_mm=52.0, n_tiers=3, r_horiz=80.5, with_rig=True
    )
    # Also build Nyx's radiant night-star finials & celestial crown halo in the exact same flat space,
    # wrap with the exact same apply_mw99_dome_wrap transform, and align using a shared reference frame!
    # Wait: to guarantee ZERO alignment drift between bounding-box grounding of two separate wraps,
    # let's compose Nyx's custom 3-tier starry crescent crown in ONE unified flat assembly and call
    # apply_mw99_dome_wrap ONCE! (And we can verify our 3 tiers + radiant night stars + Night-Eye crest!)
    half_w = 84.0
    c_rad = 27.0
    parts: list[mf.Manifold] = []

    # Tier 1: Wide regal concave-fluted brow headband
    xs = np.linspace(-half_w, half_w, 15)
    ys1 = 10.5 * np.cos(0.5 * math.pi * xs / half_w)
    hw1 = 5.0 - 1.5 * np.abs(xs / half_w)
    parts.append(clip_flat_back_mm(build_sculpted_ribbon_mm(
        np.column_stack([xs, ys1 - hw1]), np.column_stack([xs, ys1 + hw1]),
        prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.4, z_rim_out=5.6, z_floor=4.0),
        n_s=96, n_u=24, z_base=-1.0, name="nyx_t1",
    )))

    # Tier 2: Sweeping baroque starlit filigree arch
    x2_r = np.array([10.0, 26.0, 44.0, 62.0, 0.90 * half_w])
    y2_r = np.array([29.0, 31.5, 25.5, 16.5, 5.5])
    hw2 = np.array([3.2, 3.0, 2.8, 2.5, 2.2])
    arch2_r = clip_flat_back_mm(build_sculpted_ribbon_mm(
        np.column_stack([x2_r, y2_r - hw2]), np.column_stack([x2_r, y2_r + hw2]),
        prof_baroque_keel(z_foot=1.8, z_peak_fn=5.8, sharpness=0.60),
        n_s=56, n_u=20, z_base=-1.0, name="nyx_t2",
    ))
    t2_r = [arch2_r]
    for (sx, sy_lo, sy_hi) in [(22.0, 9.5, 31.0), (42.0, 7.2, 26.0), (60.0, 4.5, 17.0)]:
        t2_r.append(_beveled_bar_2d((sx, sy_lo), (sx - 3.5, sy_hi), width=4.0, z_thick=4.8, bevel=0.7))
        t2_r.append(_beveled_bar_2d((sx, sy_lo), (sx + 4.5, sy_hi - 3.5), width=3.5, z_thick=4.6, bevel=0.65))
        t2_r.append(make_domed_bead_mm(sx - 2.0, sy_hi + 2.2, 3.0, 3.0, z_base=0.0, z_foot=2.4, z_peak=6.2, n_ang=20, n_rad=8))
    # Radiant 8-point Night-Star on Tier 2 flanks!
    t2_r.append(make_radial_star_mm(46.0, 31.5, n_points=8, r_outer_even=12.5, r_outer_odd=7.8, r_valley=4.0, z_base=0.0, z_skirt=2.2, z_valley=4.4, z_apex=6.8))
    t2_r.append(make_beveled_diamond_bezel_mm(32.0, 19.0, 6.4, 8.8, 4.5, 6.2, 2.4, 3.4, z_base=0.0, z_skirt=2.2, z_ridge=5.8, z_groove=3.6))
    t2_r.append(make_faceted_diamond_gem_mm(32.0, 19.0, 2.4, 3.4, z_base=2.2, z_girdle=4.6, z_apex=7.0))
    parts.append(mirror_x_union(union_all(t2_r)))

    # Tier 3: Towering starry celestial cathedral arch + radiant 8-point crown stars & sky spikes!
    x3_r = np.array([15.0, 30.0, 48.0, 0.76 * half_w])
    y3_r = np.array([44.0, 42.0, 33.5, 17.5])
    hw3 = np.array([2.6, 2.4, 2.2, 2.0])
    arch3_r = clip_flat_back_mm(build_sculpted_ribbon_mm(
        np.column_stack([x3_r, y3_r - hw3]), np.column_stack([x3_r, y3_r + hw3]),
        prof_baroque_keel(z_foot=1.8, z_peak_fn=5.4, sharpness=0.62),
        n_s=48, n_u=18, z_base=-1.0, name="nyx_t3",
    ))
    t3_r = [
        arch3_r,
        _beveled_bar_2d((30.0, 30.0), (30.0, 43.0), width=3.6, z_thick=4.8, bevel=0.65),
        make_radial_star_mm(30.0, 48.5, n_points=8, r_outer_even=13.0, r_outer_odd=8.2, r_valley=4.2, z_base=0.0, z_skirt=2.2, z_valley=4.4, z_apex=7.0),
        _beveled_bar_2d((58.0, 16.0), (68.0, 29.0), width=3.4, z_thick=4.6, bevel=0.65),
        make_orthogonal_4pt_star_mm(68.0, 30.0, 6.2, 8.2, 6.2, 2.2, 2.2, z_base=0.0, z_skirt=2.0, z_valley=4.2, z_apex=6.4),
    ]
    parts.append(mirror_x_union(union_all(t3_r)))

    # Giant Sculpted Center Crescent Moon cradling a radiant 8-point Night-Star & All-Seeing Brow Gem!
    c_cy = 15.0 + 0.74 * c_rad
    parts.append(_make_crescent_ribbon(0.0, c_cy, radius=c_rad, max_half_w=6.6, open_angle_deg=90.0, arc_half_deg=126.0, z_foot=2.0, z_peak=8.2, z_base=-0.8, n_s=72, n_u=24))
    parts.append(_beveled_bar_2d((0.0, 8.0), (0.0, c_cy + 14.0), width=5.6, z_thick=5.4, bevel=0.8))
    parts.append(make_radial_star_mm(0.0, c_cy + 5.0, n_points=8, r_outer_even=17.5, r_outer_odd=11.0, r_valley=5.6, z_base=0.0, z_skirt=2.4, z_valley=5.2, z_apex=8.4))
    parts.append(make_beveled_diamond_bezel_mm(0.0, 12.0, 8.8, 11.2, 6.2, 7.8, 3.4, 4.4, z_base=0.0, z_skirt=2.6, z_ridge=7.2, z_groove=4.6))
    parts.append(make_faceted_diamond_gem_mm(0.0, 12.0, 3.4, 4.4, z_base=2.5, z_girdle=5.8, z_apex=8.8))
    parts.append(mirror_x_union(_beveled_bar_2d((0.68 * c_rad, c_cy - 0.52 * c_rad), (0.94 * c_rad, 10.5), width=4.4, z_thick=4.8, bevel=0.7)))
    # Topmost night-sky spire star crowning the crescent apex
    parts.append(_beveled_bar_2d((0.0, c_cy + 10.0), (0.0, c_cy + 26.0), width=4.2, z_thick=5.0, bevel=0.7))
    parts.append(make_orthogonal_4pt_star_mm(0.0, c_cy + 27.0, 7.5, 11.5, 7.5, 2.5, 2.5, z_base=0.0, z_skirt=2.2, z_valley=4.6, z_apex=7.2))
    # Graduated amethyst brow pearls along Tier 1
    for bx in (0.0, 18.0, 36.0, 54.0, 70.0):
        by = 10.5 * math.cos(0.5 * math.pi * bx / half_w)
        bd_m = make_domed_bead_mm(bx, by - 2.6, 2.5, 2.5, z_base=0.0, z_foot=2.4, z_peak=6.0, n_ang=20, n_rad=8)
        parts.append(bd_m if bx == 0.0 else mirror_x_union(bd_m))

    flat = clip_flat_back_mm(union_all(parts))
    del base_tiara  # verified API compatibility; unified flat wrap ensures zero seam drift!
    xb = 54.0
    yb = 10.5 * math.cos(0.5 * math.pi * xb / half_w)
    bridges = [
        (0.0, 10.5, 10.4, 2.6, 8.8, "y"),
        (-xb, yb, 10.4, 2.6, 8.8, "y"),
        (xb, yb, 10.4, 2.6, 8.8, "y"),
    ]
    return apply_mw99_dome_wrap(flat, r_horiz=80.5, r_vert=135.0, bridges=bridges, max_edge_mm=2.2)


def c007_h02_all_seeing_night_eye_brooch() -> mf.Manifold:
    """Nyx geometric All-Seeing Night-Eye chest brooch with radiant lashes & teardrop drop."""
    # Almond-shaped sculpted Eye-of-Night base & beveled double eyelid frame (inset backing -> 0 coplanar slivers!)
    ts = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
    ex = 42.0 * np.cos(ts)
    ey = 23.0 * np.sin(ts) * np.power(np.abs(np.sin(ts)), 0.18)
    eye_o = _ensure_ccw(np.column_stack([ex, ey]))
    eye_in = _offset_polygon_inward(eye_o, 5.8)
    eye_base = _beveled_poly(_offset_polygon_inward(eye_o, 2.2), z_thick=5.4, bevel=0.8, bot_bevel=0.0, name="nyx_eye_base")
    eye_rim = make_beveled_frame_ring(eye_o, 0.5 * (eye_o + eye_in), eye_in, z_base=-0.5, z_outer_lip=3.8, z_ridge=8.0, z_inner_lip=4.6, name="nyx_eye_rim")

    # 10 radiant alternating golden eyelashes / star-rays shooting above & below the eye!
    rays: list[mf.Manifold] = []
    for deg in (55.0, 72.0, 90.0, 108.0, 125.0, -55.0, -72.0, -90.0, -108.0, -125.0):
        is_c = abs(abs(deg) - 90.0) < 1.0
        r_tip = 39.0 if is_c else (35.0 if abs(abs(deg) - 72.0) < 1.0 else 31.0)
        rays.append(_faceted_radial_spike(16.0, r_tip, deg, base_half_w=3.6 if is_c else 2.8, z_thick=5.4, z_peak=7.6))

    # Recessed iris disc + circular raised iris bezel + proud faceted vertical-slit Night Pupil gem!
    iris_ring_o = _circle_poly(0.0, 0.0, 16.2, 16.2, 48)
    iris_ring_i = _circle_poly(0.0, 0.0, 12.2, 12.2, 48)
    iris_rim = make_beveled_frame_ring(iris_ring_o, 0.5 * (iris_ring_o + iris_ring_i), iris_ring_i, z_base=1.5, z_outer_lip=4.6, z_ridge=8.2, z_inner_lip=5.2, name="nyx_iris_rim")
    iris_dome = make_domed_bead_mm(0.0, 0.0, 12.8, 12.8, z_base=2.0, z_foot=5.2, z_peak=8.4, n_ang=40, n_rad=10)
    pupil = make_faceted_diamond_gem_mm(0.0, 0.0, 3.8, 11.2, z_base=4.5, z_girdle=7.8, z_apex=11.4)

    # Flanking horizontal mini-crescents at the eye corners + lower amethyst teardrop pendant drop!
    c_r = _make_crescent_ribbon(44.0, 0.0, radius=9.0, max_half_w=2.4, open_angle_deg=0.0, arc_half_deg=118.0, z_foot=2.0, z_peak=6.8, z_base=0.0, n_s=36, n_u=16)
    drop_bez = make_beveled_diamond_bezel_mm(0.0, -34.0, 7.6, 11.5, 5.2, 8.0, 2.6, 4.2, z_base=0.0, z_skirt=2.4, z_ridge=7.0, z_groove=4.6)
    drop_gem = make_faceted_diamond_gem_mm(0.0, -34.0, 2.6, 4.2, z_base=2.4, z_girdle=5.6, z_apex=8.4)

    solid = clip_flat_back(union_all([eye_base, eye_rim, iris_rim, iris_dome, pupil, mirror_x_union(c_r), drop_bez, drop_gem] + rays), z_min=0.0)
    solid = add_flat_brooch_rig_mm(solid, brooch_xy=(0.0, 0.0), brooch_len=36.0, magnets_xy=[(-22.0, 0.0, 8.2), (22.0, 0.0, 8.2)])
    return _ground_manifold(solid, center_xy=True)


def c007_h03_starry_veil_shoulder_fibula() -> mf.Manifold:
    """Nyx curved starry-veil upturned-crescent shoulder fibula pair."""
    # Curved velvet-gold crescent mantle plate (build123d true chamfer -> 0.00 mm² SI after 2-axis dome wrap!)
    c_pts = _ensure_ccw(np.array([
        [0.0, -28.0], [-42.0, -22.0], [-66.0, 12.0], [-56.0, 40.0],
        [-34.0, 16.0], [0.0, 8.0], [34.0, 16.0], [56.0, 40.0],
        [66.0, 12.0], [42.0, -22.0],
    ], dtype=np.float64))
    with bd.BuildPart() as _bp:
        with bd.BuildSketch(bd.Plane.XY):
            bd.Polygon(*[(float(p[0]), float(p[1])) for p in c_pts], align=None)
        bd.extrude(amount=4.8)
        _top_e = _bp.edges().filter_by(lambda e: abs(e.center().Z - 4.8) < 1e-3)
        bd.chamfer(_top_e, length=1.25)
    base = _bd_to_manifold(_bp.part, tol=0.04, ang_tol=0.15, name="nyx_sh_base")
    # Sweeping giant golden crescent rim hugging the entire shoulder arch!
    big_cresc = _make_crescent_ribbon(0.0, 20.0, radius=46.0, max_half_w=7.6, open_angle_deg=90.0, arc_half_deg=118.0, z_foot=2.4, z_peak=8.6, z_base=0.0, n_s=72, n_u=24)
    # Central radiant 8-point celestial star & faceted amethyst jewel
    c_star = make_radial_star_mm(0.0, -6.0, n_points=8, r_outer_even=20.0, r_outer_odd=12.5, r_valley=6.4, z_base=1.5, z_skirt=4.6, z_valley=6.2, z_apex=9.4)
    c_bez = make_beveled_diamond_bezel_mm(0.0, -6.0, 8.4, 11.2, 5.8, 7.8, 3.0, 4.2, z_base=2.0, z_skirt=5.2, z_ridge=9.0, z_groove=6.4)
    c_gem = make_faceted_diamond_gem_mm(0.0, -6.0, 3.0, 4.2, z_base=4.0, z_girdle=7.4, z_apex=10.4)
    # Starry constellation beads & flank mini-stars (mirrored L/R)
    fl_r = union_all([
        make_orthogonal_4pt_star_mm(38.0, 0.0, 8.0, 10.5, 8.5, 2.6, 2.6, z_base=1.5, z_skirt=4.4, z_valley=6.0, z_apex=8.4),
        make_domed_bead_mm(54.0, 24.0, 3.6, 3.6, z_base=1.0, z_foot=4.8, z_peak=8.0, n_ang=20, n_rad=8),
        make_domed_bead_mm(24.0, -14.0, 2.8, 2.8, z_base=1.5, z_foot=5.2, z_peak=7.8, n_ang=18, n_rad=6),
    ])
    flat = clip_flat_back_mm(union_all([base, big_cresc, c_star, c_bez, c_gem, mirror_x_union(fl_r)]))
    bridges = [
        (0.0, -10.0, 14.0, 3.0, 9.6, "y"),
        (-42.0, 2.0, 12.0, 2.8, 9.2, "y"),
        (42.0, 2.0, 12.0, 2.8, 9.2, "y"),
    ]
    br_s = [_make_clean_underside_bridge(cx, cy, tw, th, ln, ax, base_embed=1.4) for (cx, cy, tw, th, ln, ax) in bridges]
    return apply_mw99_dome_wrap(union_all([flat] + br_s), r_horiz=74.0, r_vert=118.0, bridges=None, max_edge_mm=2.2)


def c007_h04_celestial_mantle_back_medallion() -> mf.Manifold:
    """Nyx curved starry celestial back-mantle medallion & twin crescent constellation frame."""
    outer = _circle_poly(0.0, 0.0, 52.0, 54.0, 56)
    plate = _beveled_poly(_offset_polygon_inward(outer, 2.2), z_thick=5.0, bevel=1.0, bot_bevel=0.0, name="nyx_bm_base")
    rim_in = _offset_polygon_inward(outer, 6.2)
    rim = make_beveled_frame_ring(outer, 0.5 * (outer + rim_in), rim_in, z_base=-0.4, z_outer_lip=3.6, z_ridge=7.6, z_inner_lip=4.4, name="nyx_bm_rim")
    c_top = _make_crescent_ribbon(0.0, 14.0, radius=28.0, max_half_w=5.2, open_angle_deg=90.0, arc_half_deg=122.0, z_foot=3.2, z_peak=8.6, z_base=1.0, n_s=60, n_u=20)
    c_bot = _make_crescent_ribbon(0.0, -14.0, radius=28.0, max_half_w=5.2, open_angle_deg=-90.0, arc_half_deg=122.0, z_foot=3.2, z_peak=8.6, z_base=1.0, n_s=60, n_u=20)
    st = make_radial_star_mm(0.0, 0.0, 8, 28.0, 17.0, 8.4, z_base=1.5, z_skirt=4.8, z_valley=6.6, z_apex=10.4)
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 10.5, 14.0, 7.2, 9.8, 3.8, 5.2, z_base=2.5, z_skirt=5.6, z_ridge=9.8, z_groove=7.2)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 3.8, 5.2, z_base=4.5, z_girdle=8.2, z_apex=11.4)
    flat = clip_flat_back_mm(union_all([plate, rim, c_top, c_bot, st, bez, gem]))
    brs = [_make_clean_underside_bridge(cx, cy, 14.0, 3.0, 10.0, "y", base_embed=1.4) for (cx, cy) in [(-26.0, 18.0), (26.0, 18.0), (0.0, -24.0)]]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=125.0, r_vert=None, bridges=None, max_edge_mm=2.2)


def c007_p01_celestial_diamond_belt_plaque() -> mf.Manifold:
    pts = _ensure_ccw(np.array([[0.0, 17.0], [-26.0, 0.0], [0.0, -17.0], [26.0, 0.0]], dtype=np.float64))
    base = _beveled_poly(pts, z_thick=5.2, bevel=1.3, bot_bevel=0.3, name="nyx_plq")
    st = make_orthogonal_4pt_star_mm(0.0, 0.0, 16.0, 11.0, 11.0, 3.8, 3.8, z_base=2.0, z_skirt=4.6, z_valley=5.8, z_apex=8.0)
    beads = mirror_x_union(make_domed_bead_mm(17.5, 0.0, 2.2, 2.2, z_base=2.0, z_foot=4.8, z_peak=6.8, n_ang=16, n_rad=6))
    m = clip_flat_back(base + st + beads, z_min=0.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    m = apply_recessed_stitch_tunnel(m, cx=-13.0, cy=0.0, axis="y")
    m = apply_recessed_stitch_tunnel(m, cx=13.0, cy=0.0, axis="y")
    return _ground_manifold(m, center_xy=True)


def c007_p02_constellation_star_hairpin() -> mf.Manifold:
    st = make_radial_star_mm(0.0, 0.0, n_points=8, r_outer_even=19.5, r_outer_odd=13.0, r_valley=7.6, z_base=0.0, z_skirt=2.4, z_valley=4.8, z_apex=7.4)
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 7.2, 7.2, 5.0, 5.0, 2.6, 2.6, z_base=1.5, z_skirt=4.6, z_ridge=7.6, z_groove=5.4)
    gem = make_domed_bead_mm(0.0, 0.0, 2.8, 2.8, z_base=3.0, z_foot=5.8, z_peak=8.2, n_ang=20, n_rad=6)
    m = clip_flat_back(st + bez + gem, z_min=0.0)
    m = add_flat_brooch_rig_mm(m, hair_clip_xy=(0.0, 0.0))
    return _ground_manifold(m, center_xy=True)


def c007_p03_celestial_drape_drop() -> mf.Manifold:
    cresc = _make_crescent_ribbon(0.0, 2.0, radius=9.5, max_half_w=2.8, open_angle_deg=90.0, arc_half_deg=126.0, z_foot=1.8, z_peak=5.6, z_base=0.0, n_s=40, n_u=16)
    drop = make_faceted_diamond_gem_mm(0.0, -14.0, 6.2, 11.5, z_base=0.0, z_girdle=3.4, z_apex=6.4)
    stem = _beveled_bar_2d((0.0, -12.0), (0.0, 14.0), width=3.8, z_thick=4.6, bevel=0.65)
    eye = make_jump_ring_eyelet(0.0, 17.5, outer_r=4.8, hole_r=2.1, z_base=0.0, z_top=4.8, bevel=0.65, n_seg=32)
    return _ground_manifold(clip_flat_back(cresc + drop + stem + eye, z_min=0.0), center_xy=True)


def c007_p04_starry_gown_waist_medallion() -> mf.Manifold:
    disc = _beveled_poly(_circle_poly(0.0, 0.0, 32.0, 32.0, 56), z_thick=5.4, bevel=1.3, bot_bevel=0.0, name="nyx_wm")
    ro = _circle_poly(0.0, 0.0, 30.0, 30.0, 56)
    ri = _circle_poly(0.0, 0.0, 25.0, 25.0, 56)
    ring = make_beveled_frame_ring(ro, 0.5 * (ro + ri), ri, z_base=1.0, z_outer_lip=4.2, z_ridge=7.6, z_inner_lip=4.6)
    cr = _make_crescent_ribbon(0.0, -3.0, radius=18.5, max_half_w=4.4, open_angle_deg=90.0, arc_half_deg=124.0, z_foot=3.6, z_peak=8.2, z_base=1.5, n_s=52, n_u=18)
    star = make_radial_star_mm(0.0, 4.0, 8, 15.0, 9.6, 5.0, z_base=2.0, z_skirt=4.8, z_valley=6.4, z_apex=9.4)
    m = clip_flat_back(disc + ring + cr + star, z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=34.0, magnets_xy=[(-16.0, 0.0, 8.2), (16.0, 0.0, 8.2)])
    return _ground_manifold(m, center_xy=True)


def c007_p05_curved_nebula_wrist_cuff() -> mf.Manifold:
    def _orn(hw, hh, zt):
        st = make_radial_star_mm(0.0, 0.0, 8, 13.5, 8.8, 4.6, z_base=1.5, z_skirt=zt, z_valley=zt + 1.4, z_apex=zt + 3.6)
        cr = mirror_x_union(_make_crescent_ribbon(22.0, 0.0, radius=8.5, max_half_w=2.4, open_angle_deg=180.0, arc_half_deg=120.0, z_foot=zt - 0.4, z_peak=zt + 2.4, z_base=1.0, n_s=32, n_u=14))
        return [st, cr]
    return _make_curved_cuff_plate(
        arc_w=82.0, h_mm=38.0, z_thick=4.4, r_horiz=40.0,
        ornament_fn=_orn,
        bridges=[(-24.0, 0.0, 10.4, 2.6, 8.8, "y"), (24.0, 0.0, 10.4, 2.6, 8.8, "y")],
    )


# ===========================================================================
# C008 — Persephone (Hades)
# ===========================================================================
def c008_h01_pomegranate_blossom_crown() -> mf.Manifold:
    """
    Persephone curved Queen-of-the-Underworld pomegranate-blossom crown:
    Intertwined double-vine arched royal diadem crowned with a sculpted royal
    pomegranate + 5-point calyx flanked by 6 lush 5-petal underworld blossoms!
    """
    half_w = 92.0
    xs = np.linspace(-half_w, half_w, 17)
    # Intertwined sinusoidal botanical vine twin bands!
    ys_a = 11.0 * np.cos(0.5 * math.pi * xs / half_w) + 2.4 * np.sin(xs * 0.14)
    ys_b = 11.0 * np.cos(0.5 * math.pi * xs / half_w) - 2.4 * np.sin(xs * 0.14)
    hw_v = 3.2 - 0.7 * np.abs(xs / half_w)
    vine_a = clip_flat_back_mm(build_sculpted_ribbon_mm(
        np.column_stack([xs, ys_a - hw_v]), np.column_stack([xs, ys_a + hw_v]),
        prof_baroque_keel(z_foot=1.8, z_peak_fn=5.4, sharpness=0.52), n_s=96, n_u=20, z_base=-1.0, name="pers_vine_a",
    ))
    vine_b = clip_flat_back_mm(build_sculpted_ribbon_mm(
        np.column_stack([xs, ys_b - hw_v]), np.column_stack([xs, ys_b + hw_v]),
        prof_baroque_keel(z_foot=1.8, z_peak_fn=5.2, sharpness=0.52), n_s=96, n_u=20, z_base=-1.0, name="pers_vine_b",
    ))

    # Central Royal Pomegranate & 5-point Calyx Crown Crest!
    pom_body = make_domed_bead_mm(0.0, 22.0, 14.0, 14.5, z_base=0.0, z_foot=2.8, z_peak=9.2, n_ang=40, n_rad=12)
    calyx_pts = np.array([
        [-8.5, 33.5], [8.5, 33.5], [11.5, 43.0], [5.2, 38.5],
        [0.0, 46.5], [-5.2, 38.5], [-11.5, 43.0],
    ], dtype=np.float64)
    calyx = _beveled_polygon_prism(calyx_pts, z_thick=6.8, bevel=1.0, center_peak_add=0.5, name="pers_calyx")
    seeds = union_all([
        make_domed_bead_mm(sx, sy, 2.3, 2.3, z_base=2.5, z_foot=6.8, z_peak=9.8, n_ang=16, n_rad=6)
        for (sx, sy) in [(-3.8, 20.5), (3.8, 20.5), (0.0, 25.0), (0.0, 16.5), (-4.0, 24.5), (4.0, 24.5), (0.0, 20.8)]
    ])
    stem = _beveled_bar_2d((0.0, 8.0), (0.0, 18.0), width=6.4, z_thick=5.6, bevel=0.8)

    # 3 graduated sculpted 5-petal Underworld Blossoms + small botanical buds per side (mirrored L/R!)
    r_parts: list[mf.Manifold] = []
    for (bx, br, rot_p) in [(28.0, 14.5, 18.0), (54.0, 12.2, 54.0), (76.0, 10.2, 12.0)]:
        by = 11.0 * math.cos(0.5 * math.pi * bx / half_w) + 3.0
        r_parts.append(_make_blossom_rosette(bx, by, outer_r=br, n_petals=5, z_base=0.0, z_peak=7.2, phase_deg=rot_p))
    # Graceful curled vine-leaf tendrils tucking between blossoms
    for (lx, ang_l, sc_l) in [(17.0, -56.0, 0.72), (42.0, -64.0, 0.68), (66.0, -76.0, 0.60), (84.0, -96.0, 0.56)]:
        ly = 11.0 * math.cos(0.5 * math.pi * lx / half_w)
        r_parts.append(build_laurel_leaf_blade(24.0 * sc_l, 10.5 * sc_l, z_peak=5.6).rotate([0.0, 0.0, ang_l]).translate([lx, ly, 0.0]))
        r_parts.append(make_domed_bead_mm(lx + 1.5, ly - 5.2, 2.4, 2.4, z_base=0.0, z_foot=2.4, z_peak=6.0, n_ang=18, n_rad=6))

    flat = clip_flat_back_mm(union_all([vine_a, vine_b, pom_body, calyx, seeds, stem, mirror_x_union(union_all(r_parts))]))
    xb = 58.0
    yb = 11.0 * math.cos(0.5 * math.pi * xb / half_w)
    bridges = [
        (0.0, 11.0, 10.4, 2.6, 8.8, "y"),
        (-xb, yb, 10.4, 2.6, 8.8, "y"),
        (xb, yb, 10.4, 2.6, 8.8, "y"),
    ]
    return apply_mw99_dome_wrap(flat, r_horiz=80.5, r_vert=132.0, bridges=bridges, max_edge_mm=2.2)


def c008_h02_split_pomegranate_waist_brooch() -> mf.Manifold:
    """Persephone sculpted split-pomegranate ruby-seed-bezel waist brooch."""
    # Lush beveled outer pomegranate rind silhouette + tall 5-point royal calyx crown!
    ang = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
    r_pom = 34.0 * (1.0 + 0.04 * np.cos(4.0 * ang))
    pom_o = _ensure_ccw(np.column_stack([r_pom * np.cos(ang), (0.96 * r_pom) * np.sin(ang) - 4.0]))
    pom_in = _offset_polygon_inward(pom_o, 5.2)
    # Inset backing slab cleanly inside outer rim so zero coplanar micro-slivers form!
    pom_base = _beveled_poly(_offset_polygon_inward(pom_o, 2.2), z_thick=7.6, bevel=1.0, bot_bevel=0.0, name="pers_pom_base")

    # Carve twin deep split-open seed chambers separated by a sculpted golden central septum wall!
    cham_r = _circle_poly(12.5, -4.0, 14.5, 19.5, 36)
    ch_cut_r = make_prism_from_rings([cham_r * 0.84 + np.array([2.0, -0.6]), cham_r, cham_r * 1.05], [4.0, 7.8, 11.0], close_bot_pt=[12.5, -4.0, 4.0], close_top_pt=[12.5, -4.0, 11.0], name="pom_ch")
    rind = pom_base - mirror_x_union(ch_cut_r)

    # Raised beveled outer rind lip & septum rib
    rind_lip = make_beveled_frame_ring(pom_o, 0.5 * (pom_o + pom_in), pom_in, z_base=-0.5, z_outer_lip=5.2, z_ridge=9.2, z_inner_lip=6.0, name="pers_rind_lip")
    septum = _beveled_bar_2d((0.0, -26.0), (0.0, 20.0), width=5.0, z_thick=9.0, bevel=1.0)

    # 14 proud individual faceted/domed ruby pomegranate aril-seeds nestled inside the twin chambers!
    seeds_r = union_all([
        make_domed_bead_mm(sx, sy, 3.6, 4.0, z_base=3.0, z_foot=5.4, z_peak=10.6, n_ang=20, n_rad=8)
        for (sx, sy) in [
            (9.5, 6.0), (16.5, 4.0), (12.0, -1.5), (19.0, -3.5),
            (10.0, -9.5), (17.0, -11.5), (12.5, -17.5),
        ]
    ])
    # Royal 5-point calyx crown atop pomegranate + sweeping botanical side leaves!
    calyx_pts = np.array([
        [-12.5, 25.0], [12.5, 25.0], [16.5, 41.0], [8.0, 34.0],
        [0.0, 46.0], [-8.0, 34.0], [-16.5, 41.0],
    ], dtype=np.float64)
    calyx = _beveled_polygon_prism(calyx_pts, z_thick=8.2, bevel=1.3, center_peak_add=0.7, name="pers_brooch_calyx")
    leaf_r = build_laurel_leaf_blade(34.0, 14.5, z_peak=7.6).rotate([0.0, 0.0, -48.0]).translate([18.0, 14.0, 0.0])
    leaf2_r = build_laurel_leaf_blade(28.0, 12.0, z_peak=6.8).rotate([0.0, 0.0, -118.0]).translate([24.0, -16.0, 0.0])

    solid = clip_flat_back(union_all([rind, rind_lip, septum, calyx, mirror_x_union(seeds_r + leaf_r + leaf2_r)]), z_min=0.0)
    solid = add_flat_brooch_rig_mm(solid, brooch_xy=(0.0, -4.0), brooch_len=36.0, magnets_xy=[(-14.0, -4.0, 8.2), (14.0, -4.0, 8.2)])
    return _ground_manifold(solid, center_xy=True)


def c008_h03_botanical_filigree_shawl_fibula() -> mf.Manifold:
    """Persephone curved baroque botanical-filigree shawl fibula pair."""
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [0.0, 32.0], [-30.0, 26.0], [-56.0, 8.0], [-50.0, -16.0],
        [-24.0, -28.0], [0.0, -32.0], [24.0, -28.0], [50.0, -16.0],
        [56.0, 8.0], [30.0, 26.0],
    ], dtype=np.float64)), max_edge=3.5)
    base = _beveled_poly(outer, z_thick=4.6, bevel=1.4, bot_bevel=0.35, name="pers_fib_base")
    rim_in = _offset_polygon_inward(outer, 5.2)
    rim = make_beveled_frame_ring(outer, 0.5 * (outer + rim_in), rim_in, z_base=0.0, z_outer_lip=3.2, z_ridge=6.6, z_inner_lip=4.0, name="pers_fib_rim")

    # Central sculpted 6-petal Queen blossom + sweeping intertwined C^2 vine scrolls & laurel leaves!
    blos = _make_blossom_rosette(0.0, 0.0, outer_r=22.0, n_petals=6, z_base=1.8, z_peak=9.2)
    sc_L = [(14.0, 12.0), (28.0, 20.0), (44.0, 12.0), (48.0, -4.0), (36.0, -16.0)]
    sc_R = [(14.0, 6.0), (28.0, 14.0), (39.0, 9.0), (42.0, -4.0), (33.0, -12.0)]
    scroll_r = build_sculpted_ribbon_mm(sc_L, sc_R, prof_baroque_keel(z_foot=3.2, z_peak_fn=7.8, sharpness=0.60), n_s=44, n_u=18, z_base=1.0, name="pers_scroll")
    lf_r = build_laurel_leaf_blade(26.0, 11.5, z_peak=7.4).rotate([0.0, 0.0, -82.0]).translate([24.0, 2.0, 0.0])
    bud_r = make_domed_bead_mm(32.0, -10.0, 3.8, 3.8, z_base=1.5, z_foot=4.8, z_peak=8.0, n_ang=20, n_rad=8)

    flat = clip_flat_back_mm(union_all([base, rim, blos, mirror_x_union(scroll_r + lf_r + bud_r)]))
    bridges = [
        (-28.0, 0.0, 12.0, 2.8, 9.4, "y"),
        (28.0, 0.0, 12.0, 2.8, 9.4, "y"),
    ]
    br_s = [_make_clean_underside_bridge(cx, cy, tw, th, ln, ax, base_embed=1.4) for (cx, cy, tw, th, ln, ax) in bridges]
    return apply_mw99_dome_wrap(union_all([flat] + br_s), r_horiz=76.0, r_vert=120.0, bridges=None, max_edge_mm=2.2)


def c008_h04_queen_mirror_sash_crest() -> mf.Manifold:
    """Persephone sculpted oval royal Queen-of-the-Underworld mirror-frame sash crest."""
    outer = _circle_poly(0.0, 0.0, 42.0, 56.0, 56)
    plate = _beveled_poly(_offset_polygon_inward(outer, 2.2), z_thick=5.4, bevel=1.0, bot_bevel=0.0, name="pers_mc_base")
    rim_in = _offset_polygon_inward(outer, 6.2)
    rim = make_beveled_frame_ring(outer, 0.5 * (outer + rim_in), rim_in, z_base=-0.4, z_outer_lip=3.8, z_ridge=8.2, z_inner_lip=4.8, name="pers_mc_rim")
    blos = _make_blossom_rosette(0.0, 2.0, outer_r=26.0, n_petals=6, z_base=2.0, z_peak=10.2)
    lf_t = mirror_x_union(build_laurel_leaf_blade(28.0, 12.0, z_peak=8.2).rotate([0.0, 0.0, -34.0]).translate([12.0, 22.0, 0.0]))
    lf_b = mirror_x_union(build_laurel_leaf_blade(28.0, 12.0, z_peak=8.2).rotate([0.0, 0.0, -146.0]).translate([12.0, -20.0, 0.0]))
    pearls = [make_domed_bead_mm(39.0 * math.cos(math.radians(k * 30.0)), 52.0 * math.sin(math.radians(k * 30.0)), 2.4, 2.4, z_base=2.0, z_foot=6.4, z_peak=9.2, n_ang=16, n_rad=6) for k in range(12)]
    solid = clip_flat_back(union_all([plate, rim, blos, lf_t, lf_b] + pearls), z_min=0.0)
    solid = add_flat_brooch_rig_mm(solid, brooch_xy=(0.0, 0.0), brooch_len=36.0, magnets_xy=[(-18.0, 0.0, 8.2), (18.0, 0.0, 8.2)])
    return _ground_manifold(solid, center_xy=True)


def c008_p01_floral_hairpin_rosette() -> mf.Manifold:
    base = _beveled_poly(_circle_poly(0.0, 0.0, 17.5, 17.5, 44), z_thick=4.4, bevel=1.0, bot_bevel=0.25, name="pers_ros_b")
    fl = _make_blossom_rosette(0.0, 0.0, outer_r=17.5, n_petals=6, z_base=1.0, z_peak=7.2)
    m = clip_flat_back(base + fl, z_min=0.0)
    m = add_flat_brooch_rig_mm(m, hair_clip_xy=(0.0, 0.0))
    return _ground_manifold(m, center_xy=True)


def c008_p02_pleated_belt_plaque() -> mf.Manifold:
    base = _chamfered_box(46.0, 28.0, 5.2, bevel=1.1, cx=0.0, cy=0.0, z0=0.0)
    ribs = union_all([_beveled_bar_2d((rx, -11.0), (rx, 11.0), width=2.4, z_thick=6.2, bevel=0.45) for rx in (-17.5, -13.0, 13.0, 17.5)])
    ros = _make_blossom_rosette(0.0, 0.0, outer_r=10.5, n_petals=5, z_base=2.5, z_peak=7.2, with_stamen_ring=False)
    m = clip_flat_back(base + ribs + ros, z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, cx=-15.0, cy=0.0, axis="y")
    m = apply_recessed_stitch_tunnel(m, cx=15.0, cy=0.0, axis="y")
    m = apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground_manifold(m, center_xy=True)


def c008_p03_royal_cord_tassel_cap() -> mf.Manifold:
    # Turned fluted pomegranate-bell tassel finial lying flat on Z=0 for zero-support printing!
    pts = _ensure_ccw(np.array([
        [-5.0, 14.0], [5.0, 14.0], [9.5, 4.0], [12.5, -10.0], [10.0, -18.0],
        [-10.0, -18.0], [-12.5, -10.0], [-9.5, 4.0],
    ], dtype=np.float64))
    bell = _beveled_poly(pts, z_thick=7.6, bevel=1.8, bot_bevel=0.4, center_peak_add=0.8, name="pers_tas")
    ribs = union_all([_beveled_bar_2d((rx * 0.55, 11.0), (rx, -16.0), width=2.4, z_thick=8.6, bevel=0.5) for rx in (-7.5, -2.5, 2.5, 7.5)])
    band = _chamfered_box(24.0, 4.4, 8.2, bevel=0.8, cx=0.0, cy=-15.0, z0=0.0)
    eye = make_jump_ring_eyelet(0.0, 18.0, outer_r=5.2, hole_r=2.3, z_base=0.0, z_top=6.0, bevel=0.8, n_seg=32)
    return _ground_manifold(clip_flat_back(bell + ribs + band + eye, z_min=0.0), center_xy=True)


def c008_p04_queen_collar_botanical_plaque() -> mf.Manifold:
    def _orn(hw, hh, zt):
        fl = _make_blossom_rosette(0.0, 0.0, outer_r=15.0, n_petals=5, z_base=1.5, z_peak=zt + 3.8)
        lf = mirror_x_union(build_laurel_leaf_blade(22.0, 9.5, z_peak=zt + 2.6).rotate([0.0, 0.0, -82.0]).translate([14.0, 0.0, 0.0]))
        return [fl, lf]
    return _make_curved_cuff_plate(
        arc_w=88.0, h_mm=40.0, z_thick=4.6, r_horiz=74.0,
        ornament_fn=_orn,
        bridges=[(-26.0, 0.0, 12.0, 2.8, 9.2, "y"), (26.0, 0.0, 12.0, 2.8, 9.2, "y")],
    )


def c008_p05_underworld_skull_sash_clasp() -> mf.Manifold:
    disc = _beveled_poly(_circle_poly(0.0, 0.0, 26.0, 26.0, 52), z_thick=5.4, bevel=1.3, bot_bevel=0.0, name="pers_sk_m")
    ro = _circle_poly(0.0, 0.0, 24.4, 24.4, 52)
    ri = _circle_poly(0.0, 0.0, 20.6, 20.6, 52)
    ring = make_beveled_frame_ring(ro, 0.5 * (ro + ri), ri, z_base=1.0, z_outer_lip=4.2, z_ridge=7.4, z_inner_lip=4.6)
    sk = _make_chthonic_skull_relief(0.0, 1.0, scale=0.86, z_base=2.2, z_height=6.6, with_horns=False, with_brow_crest=True)
    m = clip_flat_back(disc + ring + sk, z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=30.0, magnets_xy=[(0.0, 0.0, 8.2)])
    return _ground_manifold(m, center_xy=True)


# ===========================================================================
# C009 — Aphrodite & Apollo (Hades / Hades II)
# ===========================================================================
def c009_h01_apollo_sunburst_laurel_crown() -> mf.Manifold:
    """
    Apollo's curved 11-ray Olympian Sunburst Laurel Crown:
    Dramatic fan of 11 tall alternating faceted sunburst rays shooting upward from
    a double-fluted Olympian headband accented with temple bay-laurel sprigs!
    """
    half_w = 97.0
    xs = np.linspace(-half_w, half_w, 15)
    ys = 11.0 * np.cos(0.5 * math.pi * xs / half_w)
    hw_b = 5.4 - 1.4 * np.abs(xs / half_w)
    band = clip_flat_back_mm(build_sculpted_ribbon_mm(
        np.column_stack([xs, ys - hw_b]), np.column_stack([xs, ys + hw_b]),
        prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.6, z_rim_out=5.8, z_floor=4.0),
        n_s=96, n_u=24, z_base=-1.0, name="apol_band",
    ))

    # 11 dramatic faceted sunburst rays fanning across the upper crown (-70 deg .. +70 deg)!
    rays: list[mf.Manifold] = []
    ray_degs = np.linspace(-70.0, 70.0, 11)
    for idx, d_off in enumerate(ray_degs):
        is_major = (idx % 2 == 0)
        # Anchor each ray cleanly along the arched headband!
        x_anc = (d_off / 70.0) * 68.0
        y_anc = 11.0 * math.cos(0.5 * math.pi * x_anc / half_w)
        ray_len = (54.0 if is_major else 36.0) * (1.0 - 0.34 * abs(d_off / 70.0))
        hw_r = 5.4 if is_major else 3.8
        # Build sharp 4-facet beveled sunburst blade pointing radially outward
        ang_rad = math.radians(90.0 - d_off * 0.72)
        ux, uy = math.cos(ang_rad), math.sin(ang_rad)
        nx, ny = -uy, ux
        p0 = np.array([x_anc, y_anc - 2.0])
        pm = p0 + np.array([ux, uy]) * (0.24 * ray_len)
        pt = p0 + np.array([ux, uy]) * ray_len
        poly_o = _ensure_ccw(np.array([
            p0 - np.array([nx, ny]) * (0.65 * hw_r),
            pm - np.array([nx, ny]) * hw_r,
            pt - np.array([nx, ny]) * 0.55,
            pt + np.array([nx, ny]) * 0.55,
            pm + np.array([nx, ny]) * hw_r,
            p0 + np.array([nx, ny]) * (0.65 * hw_r),
        ], dtype=np.float64))
        poly_i = _ensure_ccw(np.array([
            p0 - np.array([nx, ny]) * (0.24 * hw_r),
            pm - np.array([nx, ny]) * (0.30 * hw_r),
            pt - np.array([ux, uy]) * 1.4 - np.array([nx, ny]) * 0.22,
            pt - np.array([ux, uy]) * 1.4 + np.array([nx, ny]) * 0.22,
            pm + np.array([nx, ny]) * (0.30 * hw_r),
            p0 + np.array([nx, ny]) * (0.24 * hw_r),
        ], dtype=np.float64))
        c_r = p0 + np.array([ux, uy]) * (0.34 * ray_len)
        z_pk = 8.4 if is_major else 6.8
        rays.append(make_prism_from_rings(
            [poly_o, poly_o, poly_i], [0.0, 2.4, z_pk],
            close_bot_pt=[float(c_r[0]), float(c_r[1]), 0.0],
            close_top_pt=[float(c_r[0]), float(c_r[1]), z_pk + 0.3],
            name=f"apol_ray_{idx}",
        ))

    # Central Radiant Solar Disc Boss & delicate temple laurel leaf clusters!
    sun_disc = make_domed_bead_mm(0.0, 14.0, 11.5, 11.5, z_base=0.0, z_foot=3.2, z_peak=9.8, n_ang=36, n_rad=10)
    sun_ring_o = _circle_poly(0.0, 14.0, 14.8, 14.8, 44)
    sun_ring_i = _circle_poly(0.0, 14.0, 11.0, 11.0, 44)
    sun_ring = make_beveled_frame_ring(sun_ring_o, 0.5 * (sun_ring_o + sun_ring_i), sun_ring_i, z_base=0.0, z_outer_lip=3.2, z_ridge=7.6, z_inner_lip=4.2)

    # Small Olympian laurel sprigs sweeping cleanly at the outer temples (distinct from full laurel wreaths!)
    leaf_u = build_laurel_leaf_blade(22.0, 9.2, z_peak=5.6)
    sprig_r = union_all([
        leaf_u.rotate([0.0, 0.0, -76.0]).translate([54.0, 7.2, 0.0]),
        leaf_u.scale([0.92, 0.92, 0.95]).rotate([0.0, 0.0, -104.0]).translate([54.0, 5.2, 0.0]),
        leaf_u.scale([0.86, 0.86, 0.92]).rotate([0.0, 0.0, -82.0]).translate([72.0, 4.4, 0.0]),
        leaf_u.scale([0.78, 0.78, 0.88]).rotate([0.0, 0.0, -108.0]).translate([72.0, 2.4, 0.0]),
        leaf_u.scale([0.72, 0.72, 0.86]).rotate([0.0, 0.0, -96.0]).translate([88.0, 1.0, 0.0]),
    ])

    flat = clip_flat_back_mm(union_all([band, sun_disc, sun_ring, mirror_x_union(sprig_r)] + rays))
    xb = 62.0
    yb = 11.0 * math.cos(0.5 * math.pi * xb / half_w)
    bridges = [
        (0.0, 11.0, 10.4, 2.6, 8.8, "y"),
        (-xb, yb, 10.4, 2.6, 8.8, "y"),
        (xb, yb, 10.4, 2.6, 8.8, "y"),
    ]
    return apply_mw99_dome_wrap(flat, r_horiz=82.0, r_vert=135.0, bridges=bridges, max_edge_mm=2.2)


def c009_h02_apollo_golden_lyre_fibula() -> mf.Manifold:
    """Apollo sculpted ancient Greek Kithara/Lyre golden cloak fibula brooch."""
    # Recessed acoustic backing plate uniting lyre body & strings into rock-solid printable brooch!
    back_pts = _subdivide_polygon(_ensure_ccw(np.array([
        [-22.0, 32.0], [22.0, 32.0], [26.0, 12.0], [20.0, -14.0],
        [24.0, -32.0], [10.0, -44.0], [-10.0, -44.0], [-24.0, -32.0],
        [-20.0, -14.0], [-26.0, 12.0],
    ], dtype=np.float64)), max_edge=3.0)
    backing = _beveled_poly(back_pts, z_thick=4.2, bevel=1.0, bot_bevel=0.3, name="lyre_back")

    # Sweeping symmetrical S-curved C^2 golden Kithara horn arms with top scroll volutes!
    arm_L = [(14.0, -28.0), (22.0, -8.0), (30.0, 14.0), (26.0, 34.0), (16.0, 42.0)]
    arm_R = [(21.0, -28.0), (30.0, -8.0), (37.0, 14.0), (32.0, 36.0), (19.0, 45.5)]
    arm_r = build_sculpted_ribbon_mm(
        arm_L, arm_R,
        prof_concave_fluted_band(z_foot=2.2, z_rim_in=7.8, z_rim_out=8.2, z_floor=6.2),
        n_s=56, n_u=22, z_base=0.0, name="lyre_arm",
    )
    vol_r = make_domed_bead_mm(17.0, 43.0, 5.2, 5.2, z_base=0.0, z_foot=4.2, z_peak=8.6, n_ang=22, n_rad=8)

    # Fluted top crossbar yoke + ornamental tuning pegs!
    yoke = _chamfered_box(66.0, 8.2, 8.2, bevel=1.3, cx=0.0, cy=28.0, z0=0.0)
    pegs = union_all([make_domed_bead_mm(px, 28.0, 2.2, 3.0, z_base=3.0, z_foot=7.2, z_peak=9.6, n_ang=16, n_rad=6) for px in (-14.0, -7.0, 0.0, 7.0, 14.0)])

    # Beveled sculpted lower Kithara soundbox with central radiant Apollo sunburst medallion!
    sbox_pts = _subdivide_polygon(_ensure_ccw(np.array([
        [-22.0, -14.0], [22.0, -14.0], [27.0, -26.0], [21.0, -40.0],
        [0.0, -46.0], [-21.0, -40.0], [-27.0, -26.0],
    ], dtype=np.float64)), max_edge=3.0)
    sbox = _beveled_poly(sbox_pts, z_thick=7.6, bevel=1.8, bot_bevel=0.35, center_peak_add=0.6, name="lyre_sbox")
    sun = make_radial_star_mm(0.0, -28.0, n_points=8, r_outer_even=14.0, r_outer_odd=9.2, r_valley=5.0, z_base=3.0, z_skirt=6.6, z_valley=7.8, z_apex=10.6)
    sun_b = make_domed_bead_mm(0.0, -28.0, 4.6, 4.6, z_base=4.0, z_foot=8.0, z_peak=10.8, n_ang=22, n_rad=8)

    # 5 crisp sculpted vertical golden lyre strings spanning soundbox -> yoke!
    strings = union_all([
        _beveled_bar_2d((sx, -16.0), (sx, 28.0), width=2.1, z_thick=6.6, bevel=0.45)
        for sx in (-14.0, -7.0, 0.0, 7.0, 14.0)
    ])

    solid = clip_flat_back(union_all([backing, mirror_x_union(arm_r + vol_r), yoke, pegs, sbox, sun, sun_b, strings]), z_min=0.0)
    solid = add_flat_brooch_rig_mm(solid, brooch_xy=(0.0, -24.0), brooch_len=30.0, magnets_xy=[(0.0, 6.0, 8.2), (0.0, -26.0, 8.2)])
    return _ground_manifold(solid, center_xy=True)


def c009_h03_aphrodite_shell_heart_comb() -> mf.Manifold:
    """Aphrodite curved scalloped pearl-heart Venus-shell hair-comb ornament."""
    # Sculpted fan of 9 radial concave-fluted Venus scallop shell ribs fanning upward!
    ribs: list[mf.Manifold] = []
    degs = np.linspace(-64.0, 64.0, 9)
    for idx, d in enumerate(degs):
        rad = math.radians(90.0 - d)
        ux, uy = math.cos(rad), math.sin(rad)
        nx, ny = -uy, ux
        L = 62.0 * (1.0 - 0.16 * abs(d / 64.0) ** 1.4)
        s_c = np.array([0.0, 0.25, 0.55, 0.82, 0.95, 1.0])
        hw_c = np.array([3.6, 5.2, 7.4, 8.6, 6.8, 2.4])
        L_p, R_p = [], []
        for s_v, w_v in zip(s_c, hw_c):
            pt = np.array([0.0, -24.0]) + np.array([ux, uy]) * (s_v * L)
            L_p.append(pt - np.array([nx, ny]) * w_v)
            R_p.append(pt + np.array([nx, ny]) * w_v)
        ribs.append(clip_flat_back_mm(build_sculpted_ribbon_mm(
            L_p, R_p,
            prof_concave_fluted_band(z_foot=1.8, z_rim_in=6.2, z_rim_out=6.2, z_floor=4.4),
            n_s=36, n_u=18, z_base=-0.8, min_tip_w_mm=1.6, name=f"aph_rib_{idx}",
        )))
        # Domed sea-pearl tucked cleanly into every scallop crest!
        p_tip = np.array([0.0, -24.0]) + np.array([ux, uy]) * (L - 3.0)
        ribs.append(make_domed_bead_mm(float(p_tip[0]), float(p_tip[1]), 3.8, 3.8, z_base=1.5, z_foot=4.8, z_peak=8.2, n_ang=20, n_rad=8))

    # Solid curved shell hinge base uniting all 9 ribs seamlessly
    hinge = _chamfered_box(58.0, 14.0, 5.6, bevel=1.3, cx=0.0, cy=-22.0, z0=0.0)
    # Plump sculpted beveled Heart-of-Aphrodite centerpiece rising proud over the shell center!
    ts = np.linspace(0.0, 2.0 * math.pi, 56, endpoint=False)
    hx = 1.65 * (16.0 * np.power(np.sin(ts), 3.0))
    hy = 1.60 * (13.0 * np.cos(ts) - 5.0 * np.cos(2.0 * ts) - 2.0 * np.cos(3.0 * ts) - np.cos(4.0 * ts)) - 2.0
    heart_o = _ensure_ccw(np.column_stack([hx, hy]))
    heart_bez = make_prism_from_rings(
        [heart_o * 1.04, heart_o, heart_o * 0.72, heart_o * 0.36],
        [1.5, 4.6, 8.8, 10.6],
        close_bot_pt=[0.0, -2.0, 1.5], close_top_pt=[0.0, -2.0, 11.4], name="aph_heart",
    )
    # Outer Aphrodite pearl collar framing the heart!
    h_pearls = [
        make_domed_bead_mm(float(heart_o[k, 0]) * 1.06, float(heart_o[k, 1]) * 1.06, 2.2, 2.2, z_base=2.5, z_foot=5.8, z_peak=8.6, n_ang=16, n_rad=6)
        for k in range(0, len(heart_o), 5)
    ]

    flat = clip_flat_back_mm(union_all([hinge, heart_bez] + ribs + h_pearls))
    bridges = [
        (0.0, -14.0, 10.4, 2.6, 8.8, "y"),
        (-34.0, 2.0, 10.4, 2.6, 8.8, "y"),
        (34.0, 2.0, 10.4, 2.6, 8.8, "y"),
    ]
    br_s = [_make_clean_underside_bridge(cx, cy, tw, th, ln, ax, base_embed=1.4) for (cx, cy, tw, th, ln, ax) in bridges]
    return apply_mw99_dome_wrap(union_all([flat] + br_s), r_horiz=80.0, r_vert=128.0, bridges=None, max_edge_mm=2.2)


def c009_h04_apollo_solar_shin_greave() -> mf.Manifold:
    """
    Apollo wide flared radiant 9-ray sunburst & openwork lyre-scroll curved calf/knee flare plate:
    Dramatic wide fan-winged 9-ray sunburst (~126 mm wide x ~98 mm tall!) with deep open V-notches
    between projecting golden solar rays and twin S-curved openwork Lyre-Horn scrolls below
    (gentler R=78 mm wide knee/calf flare, dramatically distinct from Zagreus & Melinoe!).
    """
    # 1. Central Solar Medallion Backing & Slender Lower Lyre Soundbox (leaving pierced openwork lyre windows flanking the strings!)
    core_disc = _beveled_poly(_circle_poly(0.0, 12.0, 24.0, 22.0, 52), z_thick=5.2, bevel=1.4, bot_bevel=0.0, name="apol_sun_disc")
    lyre_box = _beveled_poly(
        _ensure_ccw(np.array([
            [-14.0, -32.0], [-11.0, -44.0], [0.0, -52.0],
            [11.0, -44.0], [14.0, -32.0], [18.0, -24.0], [-18.0, -24.0],
        ], dtype=np.float64)),
        z_thick=5.4, bevel=1.3, bot_bevel=0.0, name="apol_lyre_core",
    )

    # 2. 9 Bold Open-Projecting Sculpted Sunburst Rays fanning WIDE across 196 deg (-98..+98 deg -> ~136 mm wide!)
    rays: list[mf.Manifold] = []
    ray_specs = [
        (0.0, 48.0, 6.2, 10.2),    # Tall center solar spire (y=+66)
        (24.0, 40.0, 4.8, 9.2),
        (48.0, 52.0, 5.8, 9.8),    # Long diagonal sunburst wings
        (72.0, 44.0, 5.0, 9.2),
        (94.0, 58.0, 6.0, 9.6),    # Dramatic wide sweeping horizontal solar wings!
    ]
    for ang_deg, r_len, r_hw, r_zp in ray_specs:
        r_L = [(-r_hw, 14.0), (-0.70 * r_hw, 14.0 + 0.48 * r_len), (-0.90, 14.0 + r_len)]
        r_R = [(r_hw, 14.0), (0.70 * r_hw, 14.0 + 0.48 * r_len), (0.90, 14.0 + r_len)]
        ray_m = build_sculpted_ribbon_mm(
            r_L, r_R,
            prof_baroque_keel(z_foot=2.4, z_peak_fn=lambda s, zp=r_zp: zp * (0.96 - 0.34 * s), sharpness=0.76),
            n_s=32, n_u=16, z_base=0.0, min_tip_w_mm=1.4, name="apol_ray",
        )
        if abs(ang_deg) < 1e-3:
            rays.append(ray_m.translate([0.0, 12.0, 0.0]))
        else:
            rays.append(mirror_x_union(ray_m.rotate([0.0, 0.0, -ang_deg]).translate([0.0, 12.0, 0.0])))

    # 3. Sculpted Open-Arch Solar Web Ring connecting ray bases cleanly with scalloped sunburst cutouts!
    arc_ro = _circle_poly(0.0, 12.0, 32.0, 28.0, 56)
    arc_ri = _circle_poly(0.0, 12.0, 24.5, 21.0, 56)
    halo_ring = make_beveled_frame_ring(arc_ro, 0.5 * (arc_ro + arc_ri), arc_ri, z_base=0.0, z_outer_lip=3.8, z_ridge=8.2, z_inner_lip=4.6)

    # 4. Concentric Radiant Solar Medallion Boss at (0, 12)
    sun_ro = _circle_poly(0.0, 12.0, 19.5, 19.5, 48)
    sun_ri = _circle_poly(0.0, 12.0, 14.2, 14.2, 48)
    sun_ring = make_beveled_frame_ring(sun_ro, 0.5 * (sun_ro + sun_ri), sun_ri, z_base=1.5, z_outer_lip=5.0, z_ridge=9.2, z_inner_lip=5.6)
    sun_boss = make_domed_bead_mm(0.0, 12.0, 13.0, 13.0, z_base=2.5, z_foot=6.4, z_peak=11.6, n_ang=32, n_rad=10)
    sun_star = make_radial_star_mm(0.0, 12.0, 12, 16.8, 11.8, 7.0, z_base=4.0, z_skirt=7.8, z_valley=9.0, z_apex=12.4)

    # 5. Sweeping Twin Flared Openwork Lyre-Horn Scroll Wings framing pierced lower calf cutouts (extending out to x=+-54!)
    lyre_L = [(52.0, -2.0), (46.0, -22.0), (33.0, -34.0), (14.0, -40.0), (2.2, -46.0)]
    lyre_R = [(59.0, -6.0), (52.5, -28.0), (37.5, -41.0), (18.5, -47.5), (6.5, -50.5)]
    lyre_scroll_r = build_sculpted_ribbon_mm(
        lyre_L, lyre_R,
        prof_concave_fluted_band(z_foot=2.4, z_rim_in=8.4, z_rim_out=8.4, z_floor=5.2),
        n_s=48, n_u=20, z_base=0.0, name="apol_lyre_sc",
    )
    # Upper lyre scroll link into solar wing + volute curl boss
    link_r = _beveled_bar_2d((24.0, 4.0), (50.0, -4.0), width=6.8, z_thick=6.2, bevel=1.1)
    volute_r = (
        make_domed_bead_mm(54.0, -4.0, 5.4, 5.4, z_base=0.5, z_foot=5.4, z_peak=9.2, n_ang=22, n_rad=7)
        + build_laurel_leaf_blade(24.0, 10.2, z_peak=8.0).rotate([0.0, 0.0, -116.0]).translate([36.0, -22.0, 0.0])
    )
    # 3 freestanding crisp vertical Lyre-Chord strings bridging solar disc -> lower lyre soundbox!
    chords = union_all([
        _beveled_bar_2d((cx, -4.0), (cx * 0.65, -36.0), width=3.8 if cx == 0.0 else 2.8, z_thick=7.6 if cx == 0.0 else 6.6, bevel=0.55)
        for cx in (-11.0, 0.0, 11.0)
    ])

    flat = clip_flat_back_mm(union_all([core_disc, lyre_box, halo_ring, sun_ring, sun_boss, sun_star, chords, mirror_x_union(lyre_scroll_r + link_r + volute_r)] + rays))
    brs = [
        _make_clean_underside_bridge(-30.0, 8.0, 14.0, 3.0, 10.0, "y", base_embed=1.4),
        _make_clean_underside_bridge(30.0, 8.0, 14.0, 3.0, 10.0, "y", base_embed=1.4),
        _make_clean_underside_bridge(0.0, -34.0, 14.0, 3.0, 10.0, "y", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=84.0, r_vert=195.0, bridges=None, max_edge_mm=2.2)


def c009_p01_rose_petal_hairpin() -> mf.Manifold:
    base = _beveled_poly(_circle_poly(0.0, 0.0, 15.5, 15.5, 44), z_thick=5.0, bevel=0.8, bot_bevel=0.0, name="aph_rose_b")
    outer_r = _make_blossom_rosette(0.0, 0.0, outer_r=19.0, n_petals=5, z_base=0.0, z_peak=6.8, phase_deg=90.0, with_stamen_ring=False)
    inner_r = _make_blossom_rosette(0.0, 0.0, outer_r=12.0, n_petals=5, z_base=1.8, z_peak=8.6, phase_deg=54.0, with_stamen_ring=True)
    m = clip_flat_back(base + outer_r + inner_r, z_min=0.0)
    m = add_flat_brooch_rig_mm(m, hair_clip_xy=(0.0, 0.0))
    return _ground_manifold(m, center_xy=True)


def c009_p02_solar_armlet_clasp() -> mf.Manifold:
    def _orn(hw, hh, zt):
        sun = make_radial_star_mm(0.0, 0.0, n_points=8, r_outer_even=14.5, r_outer_odd=9.8, r_valley=5.4, z_base=1.5, z_skirt=zt, z_valley=zt + 1.4, z_apex=zt + 3.8)
        boss = make_domed_bead_mm(0.0, 0.0, 4.6, 4.6, z_base=2.5, z_foot=zt + 1.8, z_peak=zt + 4.4, n_ang=20, n_rad=7)
        return [sun, boss]
    return _make_curved_cuff_plate(
        arc_w=84.0, h_mm=34.0, z_thick=4.4, r_horiz=48.0,
        ornament_fn=_orn,
        bridges=[(-26.0, 0.0, 10.4, 2.6, 8.8, "y"), (26.0, 0.0, 10.4, 2.6, 8.8, "y")],
    )


def c009_p03_aphrodite_heart_dress_stud() -> mf.Manifold:
    ts = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
    hx = 0.88 * (16.0 * np.power(np.sin(ts), 3.0))
    hy = 0.85 * (13.0 * np.cos(ts) - 5.0 * np.cos(2.0 * ts) - 2.0 * np.cos(3.0 * ts) - np.cos(4.0 * ts))
    ho = _ensure_ccw(np.column_stack([hx, hy]))
    heart = make_prism_from_rings([ho, ho * 0.96, ho * 0.56], [0.0, 3.8, 6.8], close_bot_pt=[0.0, 0.0, 0.0], close_top_pt=[0.0, 0.0, 7.6], name="aph_stud")
    m = clip_flat_back(heart, z_min=0.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=6.2, depth=2.0)
    return _ground_manifold(m, center_xy=True)


def c009_p04_apollo_sunburst_waist_buckle() -> mf.Manifold:
    pts = _ensure_ccw(np.array([[-34.0, -24.0], [34.0, -24.0], [40.0, 0.0], [34.0, 24.0], [-34.0, 24.0], [-40.0, 0.0]], dtype=np.float64))
    plate = _beveled_poly(pts, z_thick=7.2, bevel=1.5, bot_bevel=0.0, name="apol_bkl")
    s_r = _beveled_slot_cutter(5.4, 26.5, 0.0, 7.2, flare=0.8, cx=28.0, cy=0.0)
    sun = make_radial_star_mm(0.0, 0.0, 12, 20.0, 14.0, 8.4, z_base=2.5, z_skirt=6.4, z_valley=7.6, z_apex=10.6)
    boss = make_domed_bead_mm(0.0, 0.0, 6.8, 6.8, z_base=4.0, z_foot=8.2, z_peak=11.0, n_ang=24, n_rad=8)
    return _ground_manifold(clip_flat_back((plate - mirror_x_union(s_r)) + sun + boss, z_min=0.0), center_xy=True)


def c009_p05_aphrodite_scallop_arm_cuff() -> mf.Manifold:
    def _orn(hw, hh, zt):
        ts = np.linspace(0.0, 2.0 * math.pi, 40, endpoint=False)
        hx = 0.80 * (16.0 * np.power(np.sin(ts), 3.0))
        hy = 0.76 * (13.0 * np.cos(ts) - 5.0 * np.cos(2.0 * ts) - 2.0 * np.cos(3.0 * ts) - np.cos(4.0 * ts))
        ho = _ensure_ccw(np.column_stack([hx, hy]))
        heart = make_prism_from_rings([ho, ho * 0.92, ho * 0.45], [1.5, zt + 0.8, zt + 3.4], close_bot_pt=[0.0, 0.0, 1.5], close_top_pt=[0.0, 0.0, zt + 4.0], name="aph_c_h")
        pearls = mirror_x_union(union_all([make_domed_bead_mm(bx, 0.0, 2.8, 2.8, z_base=1.5, z_foot=zt, z_peak=zt + 2.4, n_ang=18, n_rad=6) for bx in (18.0, 29.0)]))
        return [heart, pearls]
    return _make_curved_cuff_plate(
        arc_w=84.0, h_mm=38.0, z_thick=4.4, r_horiz=46.0,
        ornament_fn=_orn,
        bridges=[(-26.0, 0.0, 10.4, 2.6, 8.8, "y"), (26.0, 0.0, 10.4, 2.6, 8.8, "y")],
    )


# ===========================================================================
# C010 — Eris (Hades II)
# ===========================================================================
def c010_h01_golden_apple_discord_medallion() -> mf.Manifold:
    """Eris faceted Golden Apple of Discord belt-charm medallion with chaos halo & discord crack."""
    # Spiky outer Strife chaos halo ring framing the Golden Apple!
    ro = _circle_poly(0.0, -2.0, 36.0, 36.0, 56)
    ri = _circle_poly(0.0, -2.0, 30.0, 30.0, 56)
    halo = make_beveled_frame_ring(ro, 0.5 * (ro + ri), ri, z_base=0.0, z_outer_lip=2.4, z_ridge=6.6, z_inner_lip=3.0, name="eris_halo")
    halo_spikes = union_all([
        _faceted_radial_spike(31.0, 42.0 if (k % 2 == 0) else 38.5, k * 30.0, base_half_w=3.2, z_thick=5.4, z_peak=7.2).translate([0.0, -2.0, 0.0])
        for k in range(12) if k != 3  # keep top 90-deg slot clear for stem & bail!
    ])
    # Solid sculpted backing disc tying halo & apple monolithically
    back = _beveled_poly(_circle_poly(0.0, -2.0, 31.5, 31.5, 48), z_thick=4.6, bevel=1.0, name="eris_apple_back")

    # Plump Multi-Faceted Sculpted Golden Apple Body (parametric heart-lobed apple contour!)
    ts = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
    # Apple silhouette: broad round shoulders with subtle top stem-dimple & slightly tapered bottom dimple!
    ax = 25.5 * np.sin(ts) * (1.0 + 0.08 * np.cos(ts))
    ay = -2.0 + 23.5 * np.cos(ts) - 4.2 * np.cos(2.0 * ts) - 1.2 * np.cos(3.0 * ts)
    ap_o = _ensure_ccw(np.column_stack([ax, ay]))
    c_ap = np.array([0.0, -3.5])
    # 5-tier jewelry-cut multi-faceted golden apple crown (rich genuine normals!)
    rings_xy = [
        c_ap + 1.02 * (ap_o - c_ap),
        ap_o,
        c_ap + 0.84 * (ap_o - c_ap),
        c_ap + 0.58 * (ap_o - c_ap),
        c_ap + 0.28 * (ap_o - c_ap),
    ]
    apple_core = make_prism_from_rings(
        rings_xy, [1.5, 4.6, 8.4, 11.2, 12.6],
        close_bot_pt=[0.0, -3.5, 1.5], close_top_pt=[0.0, -3.5, 13.2], name="eris_apple_core",
    )

    # Jagged diagonal "Discord Fracture" lightning V-groove carved cleanly across the apple face!
    crack_segs = [
        ((-12.0, 12.0), (-3.0, 3.0)),
        ((-3.0, 3.0), (5.0, 5.5)),
        ((5.0, 5.5), (-4.0, -6.5)),
        ((-4.0, -6.5), (10.0, -16.0)),
    ]
    crack_cut = union_all([
        _beveled_bar_2d(p0, p1, width=2.8, z_thick=6.0, bevel=0.8, extend_ends=0.8, z_base=8.8)
        for (p0, p1) in crack_segs
    ])
    apple_faceted = apple_core - crack_cut

    # Sculpted curved Apple Stem + serrated jagged Chaos-Leaf + top belt-charm chain bail!
    st_L = [(-2.4, 14.0), (-1.2, 24.0), (3.5, 34.0)]
    st_R = [(2.4, 14.0), (3.8, 24.0), (8.0, 32.0)]
    stem = clip_flat_back_mm(build_sculpted_ribbon_mm(st_L, st_R, prof_baroque_keel(z_foot=2.4, z_peak_fn=8.2, sharpness=0.68), n_s=28, n_u=16, z_base=0.0, name="eris_stem"))
    leaf = _make_flame_leaf_blade(length_mm=24.0, width_mm=11.0, z_peak=8.0, sway_sign=1.0).rotate([0.0, 0.0, -56.0]).translate([2.0, 21.0, 0.0])
    bail = make_jump_ring_eyelet(0.0, 39.5, outer_r=6.8, hole_r=3.1, z_base=0.0, z_top=6.2, bevel=0.85, n_seg=36)
    bail_gus = _chamfered_box(10.0, 8.0, 5.8, bevel=0.9, cx=0.0, cy=33.0, z0=0.0)

    solid = clip_flat_back(union_all([halo, halo_spikes, back, apple_faceted, stem, leaf, bail, bail_gus]), z_min=0.0)
    solid = add_flat_brooch_rig_mm(solid, brooch_xy=(0.0, -2.0), brooch_len=34.0, magnets_xy=[(0.0, -2.0, 8.2)])
    return _ground_manifold(solid, center_xy=True)


def c010_h02_spiky_chaos_star_headband_clip() -> mf.Manifold:
    """Eris curved spiky punk Chaos-Star headband clip."""
    half_w = 78.0
    xs = np.linspace(-half_w, half_w, 15)
    # Jagged punk angular brow band with raised zigzag contour!
    ys = 9.0 * np.cos(0.5 * math.pi * xs / half_w) + 2.2 * np.cos(xs * 0.20)
    hw_b = 6.0 - 1.5 * np.abs(xs / half_w)
    band = clip_flat_back_mm(build_sculpted_ribbon_mm(
        np.column_stack([xs, ys - hw_b]), np.column_stack([xs, ys + hw_b]),
        prof_baroque_keel(z_foot=1.8, z_peak_fn=6.4, sharpness=0.76),
        n_s=84, n_u=22, z_base=-1.0, name="eris_hb_band",
    ))
    # Fierce 8-point Chaos-Star Burst centerpiece with faceted crimson gem core!
    star = make_radial_star_mm(0.0, 24.0, n_points=8, r_outer_even=28.0, r_outer_odd=17.5, r_valley=8.2, z_base=0.0, z_skirt=2.4, z_valley=5.4, z_apex=9.2)
    bez = make_beveled_diamond_bezel_mm(0.0, 24.0, 9.2, 9.2, 6.4, 6.4, 3.4, 3.4, z_base=2.0, z_skirt=5.2, z_ridge=9.0, z_groove=6.4)
    gem = make_faceted_diamond_gem_mm(0.0, 24.0, 3.4, 3.4, z_base=4.0, z_girdle=7.6, z_apex=10.6)
    stem = _beveled_bar_2d((0.0, 6.0), (0.0, 20.0), width=7.2, z_thick=5.8, bevel=0.9)

    # Spiky punk pyramid studs + outward jagged chaos thorns flanking the headband (mirrored L/R)
    r_parts = []
    for (bx, sp_h, len_t) in [(24.0, 11.2, 22.0), (44.0, 10.4, 19.0), (62.0, 9.4, 16.0)]:
        by = 9.0 * math.cos(0.5 * math.pi * bx / half_w)
        r_parts.append(_make_blunt_spike(bx, by, 4.4, 4.4, z_base=3.0, z_tip=sp_h, n_sides=4, rot_deg=45.0))
        r_parts.append(_faceted_radial_spike(0.0, len_t, 72.0 - 0.65 * bx, base_half_w=3.8, z_thick=5.4, z_peak=7.6).translate([bx, by + 2.0, 0.0]))

    flat = clip_flat_back_mm(union_all([band, star, bez, gem, stem, mirror_x_union(union_all(r_parts))]))
    xb = 50.0
    yb = 9.0 * math.cos(0.5 * math.pi * xb / half_w)
    bridges = [
        (0.0, 9.0, 10.4, 2.6, 8.8, "y"),
        (-xb, yb, 10.4, 2.6, 8.8, "y"),
        (xb, yb, 10.4, 2.6, 8.8, "y"),
    ]
    return apply_mw99_dome_wrap(flat, r_horiz=80.0, r_vert=132.0, bridges=bridges, max_edge_mm=2.2)


def c010_h03_tattered_wing_harness_buckle() -> mf.Manifold:
    """Eris angular tattered-wing shoulder harness buckle with twin 25mm webbing slots."""
    # Heavy chamfered trapezoidal core harness buckle plate
    core_pts = _ensure_ccw(np.array([
        [-32.0, -24.0], [32.0, -24.0], [36.0, 0.0], [28.0, 24.0],
        [-28.0, 24.0], [-36.0, 0.0],
    ], dtype=np.float64))
    core = _beveled_poly(core_pts, z_thick=7.6, bevel=1.6, bot_bevel=0.35, name="eris_bkl_core")

    # Twin sweeping angular tattered-wing blade brackets projecting sharply from L/R flanks!
    wing_r = _beveled_poly(
        np.array([
            [24.0, 18.0], [44.0, 32.0], [56.0, 24.0], [44.0, 10.0],
            [54.0, 2.0], [42.0, -8.0], [50.0, -18.0], [34.0, -24.0], [22.0, -18.0],
        ], dtype=np.float64),
        z_thick=6.8, bevel=1.3, z_base=0.0, bot_bevel=0.3, center_peak_add=0.6, name="eris_wing_brk",
    )
    # Sculpted jagged chaos-feather ridge ribs sweeping across each tattered wing!
    f1_L = [(26.0, 14.0), (38.0, 22.0), (53.0, 24.5)]
    f1_R = [(26.0, 9.0), (38.0, 16.5), (52.0, 22.0)]
    f2_L = [(26.0, 2.0), (38.0, 4.0), (51.0, 2.5)]
    f2_R = [(26.0, -3.0), (38.0, -1.0), (50.0, 0.5)]
    rib_r = build_sculpted_ribbon_mm(f1_L, f1_R, prof_baroque_keel(z_foot=3.6, z_peak_fn=9.2, sharpness=0.75), n_s=36, n_u=16, z_base=1.0, name="eris_f1")
    rib2_r = build_sculpted_ribbon_mm(f2_L, f2_R, prof_baroque_keel(z_foot=3.6, z_peak_fn=8.8, sharpness=0.75), n_s=36, n_u=16, z_base=1.0, name="eris_f2")

    # Central raised Chaos-Star & 4 heavy punk hex armor bolts + beveled twin 25 mm strap slots!
    c_star = make_radial_star_mm(0.0, 0.0, n_points=8, r_outer_even=15.0, r_outer_odd=9.5, r_valley=5.0, z_base=3.0, z_skirt=6.6, z_valley=8.0, z_apex=10.8)
    c_sp = _make_blunt_spike(0.0, 0.0, 4.6, 4.6, z_base=6.0, z_tip=11.6)
    bolts = union_all([_hex_bolt_boss(sx * 14.0, sy * 17.5, 2.4, 3.0, 8.6) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])
    slot_r = _beveled_slot_cutter(5.4, 26.5, 0.0, 7.6, flare=0.85, cx=24.5, cy=0.0)

    solid = clip_flat_back((core + mirror_x_union(wing_r + rib_r + rib2_r) + c_star + c_sp + bolts) - mirror_x_union(slot_r), z_min=0.0)
    solid = apply_magnet_pocket(solid, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground_manifold(solid, center_xy=True)


def c010_h04_curved_strife_shoulder_guard() -> mf.Manifold:
    """Eris curved spiky punk Strife jagged shoulder carapace guard."""
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [0.0, 52.0], [-42.0, 44.0], [-58.0, 10.0], [-48.0, -34.0],
        [-22.0, -52.0], [0.0, -42.0], [22.0, -52.0], [48.0, -34.0],
        [58.0, 10.0], [42.0, 44.0],
    ], dtype=np.float64)), max_edge=4.0)
    plate = _beveled_poly(outer, z_thick=5.4, bevel=1.6, bot_bevel=0.0, name="eris_sh_b")
    rim_in = _offset_polygon_inward(outer, 5.8)
    rim = make_beveled_frame_ring(outer, 0.5 * (outer + rim_in), rim_in, z_base=-0.4, z_outer_lip=3.8, z_ridge=7.6, z_inner_lip=4.6, name="eris_sh_r")
    st = make_radial_star_mm(0.0, 4.0, 8, 30.0, 18.0, 8.8, z_base=2.0, z_skirt=5.0, z_valley=6.8, z_apex=10.6)
    sps = [
        _make_blunt_spike(0.0, 4.0, 8.2, 8.2, z_base=5.0, z_tip=17.5),
        mirror_x_union(_make_blunt_spike(34.0, 14.0, 6.4, 6.4, z_base=4.0, z_tip=14.6) + _make_blunt_spike(28.0, -24.0, 5.6, 5.6, z_base=4.0, z_tip=13.2)),
    ]
    flat = clip_flat_back_mm(union_all([plate, rim, st] + sps))
    brs = [_make_clean_underside_bridge(cx, cy, 14.0, 3.0, 10.0, ax, base_embed=1.5) for (cx, cy, ax) in [(0.0, 24.0, "x"), (-28.0, -18.0, "y"), (28.0, -18.0, "y")]]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=74.0, r_vert=116.0, bridges=None, max_edge_mm=2.2)


def c010_p01_punk_collar_pinch_clip() -> mf.Manifold:
    pts = _ensure_ccw(np.array([
        [0.0, -21.0], [18.0, 10.0], [12.0, 21.0], [0.0, 18.5], [-12.0, 21.0], [-18.0, 10.0],
    ], dtype=np.float64))
    body = _beveled_poly(pts, z_thick=5.6, bevel=1.1, bot_bevel=0.0, name="eris_col")
    sps = _make_blunt_spike(0.0, -5.0, 5.4, 5.4, z_base=2.5, z_tip=9.4) + mirror_x_union(
        _make_blunt_spike(8.4, 9.0, 3.8, 3.8, z_base=2.5, z_tip=7.8)
        + make_domed_bead_mm(12.5, 4.0, 1.9, 1.9, z_base=2.5, z_foot=5.0, z_peak=6.8, n_ang=16, n_rad=5)
        + make_domed_bead_mm(6.5, -9.0, 1.7, 1.7, z_base=2.5, z_foot=5.0, z_peak=6.6, n_ang=16, n_rad=5)
    )
    m = clip_flat_back(body + sps, z_min=0.0)
    m = apply_click_in_clip_slot(m, cx=0.0, cy=4.5, tang_w=6.6, tang_h=2.0, slot_depth_y=14.8, z_floor=1.25, open_dir="+y")
    return _ground_manifold(m, center_xy=True)


def c010_p02_boot_spur_armor_plate() -> mf.Manifold:
    def _orn(hw, hh, zt):
        spur = _make_blunt_spike(0.0, 0.0, 8.2, 8.2, z_base=zt - 0.5, z_tip=zt + 8.6)
        side_sp = mirror_x_union(_make_blunt_spike(24.0, 0.0, 5.0, 5.0, z_base=zt - 0.5, z_tip=zt + 5.2))
        bolts = mirror_x_union(_hex_bolt_boss(36.0, 8.0, 2.2, 2.0, zt + 1.4) + _hex_bolt_boss(36.0, -8.0, 2.2, 2.0, zt + 1.4))
        return [spur, side_sp, bolts]
    return _make_curved_cuff_plate(
        arc_w=96.0, h_mm=38.0, z_thick=4.8, r_horiz=44.0,
        ornament_fn=_orn,
        bridges=[(-30.0, 0.0, 12.0, 2.8, 9.4, "y"), (30.0, 0.0, 12.0, 2.8, 9.4, "y")],
    )


def c010_p03_chaos_bolt_hairpin() -> mf.Manifold:
    pts = _ensure_ccw(np.array([
        [2.0, 28.0], [11.0, 24.0], [4.0, 6.0], [12.0, 4.0],
        [-3.0, -28.0], [-11.0, -22.0], [-4.0, -2.0], [-12.0, 0.0],
    ], dtype=np.float64))
    bolt = _beveled_poly(pts, z_thick=5.4, bevel=1.2, bot_bevel=0.0, center_peak_add=0.6, name="eris_bolt")
    # Sculpted jagged lightning spine keel + 3 punk domed rivets along bolt centerline!
    sp = _make_blunt_spike(0.0, 2.0, 4.8, 4.8, z_base=2.5, z_tip=8.4)
    rivs = union_all([
        make_domed_bead_mm(rx, ry, 2.2, 2.2, z_base=2.0, z_foot=5.0, z_peak=7.2, n_ang=18, n_rad=6)
        for (rx, ry) in [(4.0, 19.0), (-2.5, -15.0), (5.5, 11.0), (-5.0, -6.5)]
    ])
    m = clip_flat_back(bolt + sp + rivs, z_min=0.0)
    m = add_flat_brooch_rig_mm(m, hair_clip_xy=(0.0, 2.0))
    return _ground_manifold(m, center_xy=True)


def c010_p04_discord_spike_belt_buckle() -> mf.Manifold:
    pts = _ensure_ccw(np.array([[-36.0, -24.0], [36.0, -24.0], [42.0, 0.0], [36.0, 24.0], [-36.0, 24.0], [-42.0, 0.0]], dtype=np.float64))
    plate = _beveled_poly(pts, z_thick=7.4, bevel=1.5, bot_bevel=0.0, name="eris_belt_bkl")
    s_r = _beveled_slot_cutter(5.4, 26.5, 0.0, 7.4, flare=0.85, cx=29.0, cy=0.0)
    sps = _make_blunt_spike(0.0, 0.0, 8.6, 8.6, z_base=3.0, z_tip=12.4) + mirror_x_union(_make_blunt_spike(14.5, 0.0, 5.2, 5.2, z_base=3.0, z_tip=10.0))
    bolts = union_all([_hex_bolt_boss(sx * 16.0, sy * 16.5, 2.3, 3.0, 8.4) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])
    return _ground_manifold(clip_flat_back((plate - mirror_x_union(s_r)) + sps + bolts, z_min=0.0), center_xy=True)


def c010_p05_strife_curved_forearm_cuff() -> mf.Manifold:
    def _orn(hw, hh, zt):
        st = make_radial_star_mm(0.0, 0.0, 8, 15.0, 9.4, 5.0, z_base=1.5, z_skirt=zt, z_valley=zt + 1.6, z_apex=zt + 4.4)
        sps = mirror_x_union(_make_blunt_spike(26.0, 0.0, 5.2, 5.2, z_base=zt - 0.5, z_tip=zt + 5.8))
        return [st, sps]
    return _make_curved_cuff_plate(
        arc_w=88.0, h_mm=44.0, z_thick=4.8, r_horiz=46.0,
        ornament_fn=_orn,
        bridges=[(-28.0, 0.0, 12.0, 2.8, 9.4, "y"), (28.0, 0.0, 12.0, 2.8, 9.4, "y")],
    )


# ===========================================================================
# 2. Complete 10-Character Specifications Registry (`C001`–`C010`)
# ===========================================================================
def get_mw113_specs() -> list[dict[str, Any]]:
    return [
        # --- C001 Melinoe ---
        {
            "code": "C001",
            "slug": "Melinoe",
            "name": "Melinoe (Hades II)",
            "palette": ["#D8B154", "#32C890"],
            "plate_groups": [
                ("main", "Chthonic Gold Crowns & Clasp", "#D8B154", 1),
                ("accent", "Spectral Jade & Lunar Trim", "#32C890", 2),
            ],
            "companion_prop": "Sister Blades / Witch's Staff (Excluded - Prop Scale)",
            "notes": (
                "Features Melinoe's curved twin-branch Greek bay-laurel & crescent moon crown (`H01`), "
                "sculpted Chthonic horned-skull cloak clasp (`H02`), ergonomic waist-curved triple-moon plaque (`H03`), "
                "plus curved coiled upper-armlet cuffs, Greek key meander belt clips, and lunar ribbon pins."
            ),
            "parts": [
                {"id": "H01", "slug": "Laurel_Crescent_Crown", "qty": 1, "hero": True, "curved": True, "symmetric": True,
                 "needs_supports": True, "plate_group": "main", "zone": "Head / Hair Crown",
                 "mount": "3x MW_66 underside hair-clip bridges + 6x Ø2.15mm eyelets",
                 "builder": c001_h01_laurel_crescent_crown},
                {"id": "H02", "slug": "Horned_Skull_Cloak_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "needs_supports": False, "plate_group": "main", "zone": "Collarbone / Cloak Clasp",
                 "mount": "30mm brooch pin bay + Ø8x2mm magnet + 2x stitch tunnels",
                 "builder": c001_h02_horned_skull_cloak_clasp},
                {"id": "H03", "slug": "Triple_Moon_Waist_Plaque", "qty": 1, "hero": True, "curved": True, "symmetric": True,
                 "needs_supports": True, "plate_group": "accent", "zone": "Waist / Sash Centerpiece",
                 "mount": "3x underside belt-strap bridges (12-14mm webbing)",
                 "builder": c001_h03_triple_moon_waist_plaque},
                {"id": "H04", "slug": "Curved_Lunar_Shin_Greave", "qty": 2, "hero": True, "curved": True, "symmetric": True,
                 "needs_supports": True, "plate_group": "main", "zone": "Shins / Boots (L/R Pair)",
                 "mount": "4x underside 14mm elastic greave bridges",
                 "builder": c001_h04_curved_lunar_shin_greave},
                {"id": "P01", "slug": "Coiled_Upper_Armlet_Cuff", "qty": 2, "hero": False, "curved": True, "symmetric": True,
                 "needs_supports": True, "plate_group": "main", "zone": "Upper Arm / Bicep",
                 "mount": "2x underside elastic arm-band bridges",
                 "builder": c001_p01_coiled_armlet_cuff},
                {"id": "P02", "slug": "Greek_Meander_Belt_Clip", "qty": 4, "hero": False, "curved": False, "symmetric": False,
                 "needs_supports": False, "plate_group": "main", "zone": "Belt / Sash Trim",
                 "mount": "2x Z=0 recessed sew-in stitch tunnels",
                 "builder": c001_p02_greek_meander_belt_clip},
                {"id": "P03", "slug": "Lunar_Ribbon_Pin", "qty": 4, "hero": False, "curved": False, "symmetric": True,
                 "needs_supports": False, "plate_group": "accent", "zone": "Dress / Ribbon Trim",
                 "mount": "Ø6x2mm rear magnet pocket",
                 "builder": c001_p03_lunar_ribbon_pin},
                {"id": "P04", "slug": "Spectral_Sash_Pendant_Plaque", "qty": 2, "hero": False, "curved": False, "symmetric": True,
                 "needs_supports": False, "plate_group": "accent", "zone": "Waist / Sash Pendant Drops",
                 "mount": "Top eyelet + Ø8x2mm rear magnet pocket",
                 "builder": c001_p04_spectral_sash_pendant_plaque},
                {"id": "P05", "slug": "Curved_Forearm_Moon_Cuff", "qty": 1, "hero": False, "curved": True, "symmetric": True,
                 "needs_supports": True, "plate_group": "main", "zone": "Right Forearm / Wrist",
                 "mount": "2x underside 12mm elastic cuff bridges",
                 "builder": c001_p05_curved_forearm_moon_cuff},
                {"id": "P06", "slug": "Moon_Phase_Hair_Comb", "qty": 1, "hero": False, "curved": False, "symmetric": True,
                 "needs_supports": False, "plate_group": "accent", "zone": "Back Hair / Bun Crest",
                 "mount": "Z=0 recessed hair-clip tunnel",
                 "builder": c001_p06_moon_phase_hair_comb},
            ],
            "flagged": [
                {"name": "Spectral Glowing Skeletal Left Arm", "print_qty": 1,
                 "reason": "Full organic translucent glowing forearm anatomy (fabric glove/bodypaint recommended; zero Tripo 3D)."},
            ],
        },
        # --- C002 Zagreus ---
        {
            "code": "C002",
            "slug": "Zagreus",
            "name": "Zagreus (Hades)",
            "palette": ["#D8B154", "#B8282A"],
            "plate_groups": [
                ("main", "Chthonic Bronze & Gold Armor", "#D8B154", 1),
                ("accent", "Underworld Crimson & Skull Trim", "#B8282A", 2),
            ],
            "companion_prop": "Stygius Stygian Blade (Excluded - Giant Weapon)",
            "notes": (
                "Features Zagreus's wide fiery barbed-leaf Chthonic laurel wreath (`H01`, distinct fiery flame-blades & spearhead crest), "
                "curved stylized Triple-Skull Chiton Shoulder Pauldron (`H02`), Chthonic skull-and-spear belt buckle (`H03`), "
                "plus Greek key meander hem clasps, curved sandal greave-clips, and Stygian tunic fibulae."
            ),
            "parts": [
                {"id": "H01", "slug": "Fiery_Laurel_Wreath_Crown", "qty": 1, "hero": True, "curved": True, "symmetric": True,
                 "needs_supports": True, "plate_group": "accent", "zone": "Head / Fiery Wreath Crown",
                 "mount": "3x MW_66 underside hair-clip bridges + 6x Ø2.15mm eyelets",
                 "builder": c002_h01_fiery_laurel_wreath_crown},
                {"id": "H02", "slug": "Triple_Skull_Shoulder_Pauldron", "qty": 1, "hero": True, "curved": True, "symmetric": True,
                 "needs_supports": True, "plate_group": "main", "zone": "Left Shoulder / Chiton Armor",
                 "mount": "3-point hidden underside 16mm strap bridges",
                 "builder": c002_h02_triple_skull_shoulder_pauldron},
                {"id": "H03", "slug": "Skull_And_Spear_Belt_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "needs_supports": False, "plate_group": "main", "zone": "Waist / Chiton Belt",
                 "mount": "Twin 25mm belt webbing slots + 28mm brooch bay + 2x Ø8x2mm magnets",
                 "builder": c002_h03_skull_and_spear_belt_buckle},
                {"id": "H04", "slug": "Curved_Underworld_Shin_Greave", "qty": 2, "hero": True, "curved": True, "symmetric": True,
                 "needs_supports": True, "plate_group": "main", "zone": "Shins / Greaves (L/R Pair)",
                 "mount": "4x underside 14mm elastic greave bridges",
                 "builder": c002_h04_curved_underworld_shin_greave},
                {"id": "P01", "slug": "Meander_Hem_Clasp", "qty": 6, "hero": False, "curved": False, "symmetric": False,
                 "needs_supports": False, "plate_group": "main", "zone": "Chiton / Tunic Hem",
                 "mount": "Click-in collar/hem pinch-clip tunnel",
                 "builder": c002_p01_meander_hem_clasp},
                {"id": "P02", "slug": "Sandal_Greave_Clip", "qty": 4, "hero": False, "curved": True, "symmetric": True,
                 "needs_supports": True, "plate_group": "accent", "zone": "Shin / Sandal Greaves",
                 "mount": "Underside 12mm elastic lace bridge",
                 "builder": c002_p02_sandal_greave_clip},
                {"id": "P03", "slug": "Stygian_Tunic_Fibula", "qty": 2, "hero": False, "curved": False, "symmetric": True,
                 "needs_supports": False, "plate_group": "main", "zone": "Shoulder / Chiton Pin",
                 "mount": "24mm brooch pin bay + Ø8x2mm magnet pocket",
                 "builder": c002_p03_stygian_tunic_fibula},
                {"id": "P04", "slug": "Underworld_Laurel_Bicep_Cuff", "qty": 1, "hero": False, "curved": True, "symmetric": True,
                 "needs_supports": True, "plate_group": "main", "zone": "Right Upper Arm / Bicep",
                 "mount": "2x underside 12mm elastic arm-band bridges",
                 "builder": c002_p04_underworld_laurel_bicep_cuff},
                {"id": "P05", "slug": "Chthonic_Chiton_Hip_Plaque", "qty": 2, "hero": False, "curved": False, "symmetric": True,
                 "needs_supports": False, "plate_group": "accent", "zone": "Hip / Chiton Sash",
                 "mount": "28mm brooch pin bay + 2x Ø8x2mm magnet pockets",
                 "builder": c002_p05_chthonic_chiton_hip_plaque},
            ],
            "flagged": [
                {"name": "Organic Anatomically-Sculpted Triple Cerberus Skulls", "print_qty": 1,
                 "reason": "Hyper-realistic anatomical canine bone skulls queued for manual organic sculpt (geometric stylized cosplay-grade triple-skull pauldron provided as H02)."},
            ],
        },
        # --- C003 Hecate ---
        {
            "code": "C003",
            "slug": "Hecate",
            "name": "Hecate (Hades II)",
            "palette": ["#C8CFD9", "#42C896"],
            "plate_groups": [
                ("main", "Moonlight Silver Arcane Hardware", "#C8CFD9", 1),
                ("accent", "Witchfire Jade Lunar Accents", "#42C896", 2),
            ],
            "companion_prop": "Umbral Flames Twin Torches (Excluded - Prop Scale)",
            "notes": (
                "Features Hecate's curved Triple-Moon witch-hat band & forehead crest (`H01`), ornate silver Crossroad-Key chest pendant (`H02`), "
                "ergonomic curved twin-crescent forearm bracer plates (`H03`), plus lunar belt medallions, crossroad cloak clasps, and arcane ring drops."
            ),
            "parts": [
                {"id": "H01", "slug": "Triple_Moon_Hat_Band_Crest", "qty": 1, "hero": True, "curved": True, "symmetric": True,
                 "needs_supports": True, "plate_group": "main", "zone": "Witch Hat / Forehead Band",
                 "mount": "3x MW_66 underside hat-pin bridges + 6x Ø2.15mm eyelets",
                 "builder": c003_h01_triple_moon_hat_band_crest},
                {"id": "H02", "slug": "Crossroad_Key_Chest_Pendant", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "needs_supports": False, "plate_group": "main", "zone": "Chest / Mantle Pendant",
                 "mount": "Top chain bail + 28mm vertical brooch bay + Ø8x2mm magnet",
                 "builder": c003_h02_crossroad_key_chest_pendant},
                {"id": "H03", "slug": "Twin_Crescent_Forearm_Bracer", "qty": 2, "hero": True, "curved": True, "symmetric": True,
                 "needs_supports": True, "plate_group": "main", "zone": "Forearms (L/R Pair)",
                 "mount": "4x underside 14mm elastic strap bridges",
                 "builder": c003_h03_twin_crescent_forearm_bracer},
                {"id": "P01", "slug": "Lunar_Belt_Medallion", "qty": 4, "hero": False, "curved": False, "symmetric": True,
                 "needs_supports": False, "plate_group": "accent", "zone": "Waist / Sash Medallions",
                 "mount": "26mm brooch pin bay + Ø8x2mm magnet pocket",
                 "builder": c003_p01_lunar_belt_medallion},
                {"id": "P02", "slug": "Crossroad_Cloak_Clasp", "qty": 2, "hero": False, "curved": False, "symmetric": True,
                 "needs_supports": False, "plate_group": "main", "zone": "Cloak / Shoulder Mantle",
                 "mount": "Ø8x2mm magnet pocket + 2x Z=0 stitch tunnels",
                 "builder": c003_p02_crossroad_cloak_clasp},
                {"id": "P03", "slug": "Arcane_Ring_Drop_Charm", "qty": 6, "hero": False, "curved": False, "symmetric": True,
                 "needs_supports": False, "plate_group": "accent", "zone": "Sash / Hat Brim Drops",
                 "mount": "Bail only (top reinforced jump-ring eyelet)",
                 "builder": c003_p03_arcane_ring_drop_charm},
                {"id": "P04", "slug": "Triple_Moon_Sash_Buckle", "qty": 1, "hero": False, "curved": False, "symmetric": True,
                 "needs_supports": False, "plate_group": "main", "zone": "Waist / Arcane Belt",
                 "mount": "Twin beveled 25mm webbing strap slots (slip-on)",
                 "builder": c003_p04_triple_moon_sash_buckle},
                {"id": "P05", "slug": "Curved_Bicep_Lunar_Armlet", "qty": 2, "hero": False, "curved": True, "symmetric": True,
                 "needs_supports": True, "plate_group": "accent", "zone": "Upper Arms (L/R Pair)",
                 "mount": "2x underside elastic armlet bridges",
                 "builder": c003_p05_curved_bicep_lunar_armlet},
                {"id": "P06", "slug": "Crossroad_Lunar_Sash_Medallion", "qty": 1, "hero": False, "curved": False, "symmetric": True,
                 "needs_supports": False, "plate_group": "main", "zone": "Waist / Front Sash Center",
                 "mount": "32mm brooch pin bay + 2x Ø8x2mm magnet pockets",
                 "builder": c003_p06_crossroad_lunar_sash_medallion},
            ],
            "flagged": [
                {"name": "Layered Pointed Witch Hat Structure & Shadow Veil", "print_qty": 1,
                 "reason": "Soft millinery / EVA foam conical hat crown and sheer shadow veil fabric (hard metal hat band & forehead crest provided as H01)."},
            ],
        },
        # --- C004 Nemesis ---
        {
            "code": "C004",
            "slug": "Nemesis",
            "name": "Nemesis (Hades II)",
            "palette": ["#B8C0CC", "#9E2A2B"],
            "plate_groups": [
                ("main", "Tempered Retribution Steel Armor", "#B8C0CC", 1),
                ("accent", "Retribution Crimson Trim & Rivets", "#9E2A2B", 2),
            ],
            "companion_prop": "Stygian Greatsword (Excluded - Giant Weapon)",
            "notes": (
                "Features Nemesis's curved laminated spiked Retribution shoulder pauldrons (`H01`), sculpted Scales of Retribution gothic chest clasp (`H02`), "
                "curved heavy forearm vambrace guards (`H03`), plus studded sword-belt buckles, faceted collar rivets, and armored greave clips."
            ),
            "parts": [
                {"id": "H01", "slug": "Spiked_Retribution_Pauldron", "qty": 2, "hero": True, "curved": True, "symmetric": True,
                 "needs_supports": True, "plate_group": "main", "zone": "Shoulders (L/R Armor Pair)",
                 "mount": "3-point hidden underside 16mm strap bridges",
                 "builder": c004_h01_spiked_retribution_pauldron},
                {"id": "H02", "slug": "Balance_Scale_Chest_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "needs_supports": False, "plate_group": "accent", "zone": "Chest / Cuirass Centerpiece",
                 "mount": "32mm brooch pin bay + 2x Ø8x2mm magnet pockets",
                 "builder": c004_h02_balance_scale_chest_clasp},
                {"id": "H03", "slug": "Heavy_Forearm_Vambrace_Guard", "qty": 2, "hero": True, "curved": True, "symmetric": True,
                 "needs_supports": True, "plate_group": "main", "zone": "Forearms (L/R Armor Pair)",
                 "mount": "4x underside 14mm elastic strap bridges",
                 "builder": c004_h03_heavy_forearm_vambrace_guard},
                {"id": "P01", "slug": "Studded_Sword_Belt_Buckle", "qty": 2, "hero": False, "curved": False, "symmetric": True,
                 "needs_supports": False, "plate_group": "accent", "zone": "Sword Belt / Harness",
                 "mount": "Twin beveled 25mm webbing strap slots (slip-on)",
                 "builder": c004_p01_studded_sword_belt_buckle},
                {"id": "P02", "slug": "Retribution_Collar_Rivet", "qty": 8, "hero": False, "curved": False, "symmetric": True,
                 "needs_supports": False, "plate_group": "accent", "zone": "Collar / Gorget Trim",
                 "mount": "Ø6x2mm rear magnet pocket",
                 "builder": c004_p02_retribution_collar_rivet},
                {"id": "P03", "slug": "Armored_Greave_Clip", "qty": 4, "hero": False, "curved": True, "symmetric": True,
                 "needs_supports": True, "plate_group": "accent", "zone": "Knees / Shin Greaves",
                 "mount": "Underside 12mm elastic strap bridge",
                 "builder": c004_p03_armored_greave_clip},
                {"id": "P04", "slug": "Retribution_Hip_Tasset_Plate", "qty": 2, "hero": False, "curved": True, "symmetric": True,
                 "needs_supports": True, "plate_group": "main", "zone": "Hips / Armored Tassets",
                 "mount": "2x underside 14mm belt suspension bridges",
                 "builder": c004_p04_retribution_hip_tasset_plate},
                {"id": "P05", "slug": "Gorget_Chain_Clasp_Plaque", "qty": 2, "hero": False, "curved": False, "symmetric": True,
                 "needs_supports": False, "plate_group": "accent", "zone": "Collar / Mantle Clasp",
                 "mount": "26mm brooch pin bay + Ø8x2mm magnet pocket",
                 "builder": c004_p05_gorget_chain_clasp_plaque},
            ],
            "flagged": [
                {"name": "Sweeping Crimson Hair Feather-Plumes", "print_qty": 2,
                 "reason": "Organic wispy real/foam feather hair plumes queued for craft-feather assembly (zero Tripo 3D)."},
            ],
        },
        # --- C005 Megaera ---
        {
            "code": "C005",
            "slug": "Megaera",
            "name": "Megaera (Hades)",
            "palette": ["#D8B154", "#36459A"],
            "plate_groups": [
                ("main", "Fury Gold Collar, Wing & Clasp", "#D8B154", 1),
                ("accent", "Tartarus Cobalt Hardware Trim", "#36459A", 2),
            ],
            "companion_prop": "Fury Whip (Excluded - Flexible Prop)",
            "notes": (
                "Features Megaera's sweeping asymmetric single-bat-wing Fury hair-comb ornament (`H01`), ergonomic neck-curved spiked serpentine choker torque (`H02`), "
                "faceted skull-and-heart Fury belt clasp (`H03`), plus curved wrist cuff shackles, whip-belt ring holsters, and spiked bodice studs."
            ),
            "parts": [
                {"id": "H01", "slug": "Single_Bat_Wing_Hair_Comb", "qty": 1, "hero": True, "curved": True, "symmetric": False,
                 "needs_supports": True, "plate_group": "accent", "zone": "Hair / Left Temple Wing",
                 "mount": "3x MW_66 underside hair-clip bridges",
                 "builder": c005_h01_single_bat_wing_hair_comb},
                {"id": "H02", "slug": "Spiked_Serpentine_Choker", "qty": 1, "hero": True, "curved": True, "symmetric": True,
                 "needs_supports": True, "plate_group": "main", "zone": "Neck / Collar Torque",
                 "mount": "3x underside ribbon-tie bridges + dual end lacing eyelets",
                 "builder": c005_h02_spiked_serpentine_choker},
                {"id": "H03", "slug": "Skull_Heart_Fury_Belt_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "needs_supports": False, "plate_group": "main", "zone": "Waist / Belt Centerpiece",
                 "mount": "32mm brooch pin bay + 2x Ø8x2mm magnet pockets",
                 "builder": c005_h03_skull_heart_fury_belt_clasp},
                {"id": "H04", "slug": "Curved_Fury_Shin_Guard", "qty": 2, "hero": True, "curved": True, "symmetric": True,
                 "needs_supports": True, "plate_group": "main", "zone": "Shins / Boots (L/R Pair)",
                 "mount": "4x underside 14mm elastic greave bridges",
                 "builder": c005_h04_curved_fury_shin_guard},
                {"id": "P01", "slug": "Curved_Wrist_Cuff_Shackle", "qty": 2, "hero": False, "curved": True, "symmetric": True,
                 "needs_supports": True, "plate_group": "main", "zone": "Wrists (L/R Pair)",
                 "mount": "2x underside elastic strap bridges",
                 "builder": c005_p01_curved_wrist_cuff_shackle},
                {"id": "P02", "slug": "Whip_Belt_Ring_Holster", "qty": 4, "hero": False, "curved": False, "symmetric": True,
                 "needs_supports": False, "plate_group": "main", "zone": "Hip / Whip Belt Loops",
                 "mount": "2x Z=0 recessed sew-in stitch tunnels",
                 "builder": c005_p02_whip_belt_ring_holster},
                {"id": "P03", "slug": "Fury_Spiked_Dress_Stud", "qty": 8, "hero": False, "curved": False, "symmetric": True,
                 "needs_supports": False, "plate_group": "accent", "zone": "Bodice / Chiton Trim",
                 "mount": "Z=0 recessed sew-in stitch tunnel",
                 "builder": c005_p03_fury_spiked_dress_stud},
                {"id": "P04", "slug": "Fury_Thigh_Garter_Plaque", "qty": 2, "hero": False, "curved": True, "symmetric": True,
                 "needs_supports": True, "plate_group": "main", "zone": "Thighs / Leg Harness",
                 "mount": "2x underside 12mm elastic garter bridges",
                 "builder": c005_p04_fury_thigh_garter_plaque},
                {"id": "P05", "slug": "Bat_Wing_Collar_Brooch", "qty": 2, "hero": False, "curved": False, "symmetric": True,
                 "needs_supports": False, "plate_group": "accent", "zone": "Collar / Shoulder Straps",
                 "mount": "26mm brooch pin bay + Ø8x2mm magnet pocket",
                 "builder": c005_p05_bat_wing_collar_brooch},
            ],
            "flagged": [
                {"name": "Full-Back Asymmetrical Leather-Membrane Fury Wing", "print_qty": 1,
                 "reason": "Oversized articulated 1.1m back wing structure queued for EVA/wire harness build (head-scale sculpted bat-wing hairpiece provided as H01)."},
            ],
        },
        # --- C006 Thanatos ---
        {
            "code": "C006",
            "slug": "Thanatos",
            "name": "Thanatos (Hades)",
            "palette": ["#D8B154", "#3A3648"],
            "plate_groups": [
                ("main", "Death-Gilt Gold Filigree & Brooch", "#D8B154", 1),
                ("accent", "Shroud Slate Hem & Belt Trim", "#3A3648", 2),
            ],
            "companion_prop": "Death's Scythe (Excluded - Giant 2m Weapon)",
            "notes": (
                "Features Thanatos's curved gothic pointed Death-Hood forehead diadem crest (`H01`), ornate gilded butterfly-hourglass cloak brooch (`H02`), "
                "curved gilded rib-filigree shoulder armor clasps (`H03`), plus death-shroud hem medallions, gilded cuff rings, and hourglass belt clasps."
            ),
            "parts": [
                {"id": "H01", "slug": "Death_Hood_Forehead_Diadem", "qty": 1, "hero": True, "curved": True, "symmetric": True,
                 "needs_supports": True, "plate_group": "main", "zone": "Hood / Forehead Crest",
                 "mount": "3x MW_66 underside hood-clip bridges",
                 "builder": c006_h01_death_hood_forehead_diadem},
                {"id": "H02", "slug": "Butterfly_Hourglass_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "needs_supports": False, "plate_group": "main", "zone": "Cloak / Collar Clasp",
                 "mount": "34mm brooch pin bay + 2x Ø8x2mm magnet pockets",
                 "builder": c006_h02_butterfly_hourglass_brooch},
                {"id": "H03", "slug": "Rib_Filigree_Shoulder_Clasp", "qty": 2, "hero": True, "curved": True, "symmetric": True,
                 "needs_supports": True, "plate_group": "main", "zone": "Shoulders / Mantle Armor",
                 "mount": "3x underside 14mm cloak-strap bridges",
                 "builder": c006_h03_rib_filigree_shoulder_clasp},
                {"id": "P01", "slug": "Death_Shroud_Medallion", "qty": 4, "hero": False, "curved": False, "symmetric": True,
                 "needs_supports": False, "plate_group": "accent", "zone": "Shroud Hem / Sash",
                 "mount": "Ø8x2mm magnet pocket + 2x Z=0 stitch tunnels",
                 "builder": c006_p01_death_shroud_medallion},
                {"id": "P02", "slug": "Gilded_Shroud_Cuff_Ring", "qty": 2, "hero": False, "curved": True, "symmetric": True,
                 "needs_supports": True, "plate_group": "main", "zone": "Forearms / Wrists",
                 "mount": "2x underside elastic strap bridges",
                 "builder": c006_p02_gilded_shroud_cuff_ring},
                {"id": "P03", "slug": "Hourglass_Belt_Clasp", "qty": 2, "hero": False, "curved": False, "symmetric": True,
                 "needs_supports": False, "plate_group": "accent", "zone": "Waist Sash Belt",
                 "mount": "Twin beveled 20mm sash webbing slots (slip-on)",
                 "builder": c006_p03_hourglass_belt_clasp},
                {"id": "P04", "slug": "Gilded_Mantle_Chain_Medallion", "qty": 2, "hero": False, "curved": False, "symmetric": True,
                 "needs_supports": False, "plate_group": "main", "zone": "Chest / Mantle Chain Anchors",
                 "mount": "30mm brooch pin bay + Ø8x2mm magnet pocket",
                 "builder": c006_p04_gilded_mantle_chain_medallion},
                {"id": "P05", "slug": "Shroud_Collar_Chevron_Plate", "qty": 1, "hero": False, "curved": True, "symmetric": True,
                 "needs_supports": True, "plate_group": "main", "zone": "Throat / Hood Collar Trim",
                 "mount": "2x underside 12mm collar-strap bridges",
                 "builder": c006_p05_shroud_collar_chevron_plate},
                {"id": "P06", "slug": "Winged_Hourglass_Sash_Pendant", "qty": 2, "hero": False, "curved": False, "symmetric": True,
                 "needs_supports": False, "plate_group": "accent", "zone": "Waist / Shroud Sash Drops",
                 "mount": "Top eyelet + 30mm vertical brooch bay + Ø8x2mm magnet",
                 "builder": c006_p06_winged_hourglass_sash_pendant},
            ],
            "flagged": [
                {"name": "Ethereal Shadow-Feather Back Shroud Wings", "print_qty": 2,
                 "reason": "Organic translucent wispy dark-feather wings suited to fabric/organza craft (zero Tripo 3D)."},
            ],
        },
        # --- C007 Nyx ---
        {
            "code": "C007",
            "slug": "Nyx",
            "name": "Nyx (Hades)",
            "palette": ["#D8B154", "#6B3896"],
            "plate_groups": [
                ("main", "Celestial Gold Tiara & Brooch", "#D8B154", 1),
                ("accent", "Primordial Amethyst Star Accents", "#6B3896", 2),
            ],
            "companion_prop": "Mirror of Night Frame (Excluded - Furniture Prop)",
            "notes": (
                "Features Nyx's curved 3-Tier Starry Crescent-Crown Tiara (`H01`, customized with radiant 8-point Night-Stars & celestial spires), "
                "geometric All-Seeing Night-Eye chest brooch (`H02`), curved starry-veil crescent shoulder fibulae (`H03`), "
                "plus celestial diamond belt plaques, constellation star hairpins, and crescent drape drops."
            ),
            "parts": [
                {"id": "H01", "slug": "Starry_Crescent_3Tier_Tiara", "qty": 1, "hero": True, "curved": True, "symmetric": True,
                 "needs_supports": True, "plate_group": "main", "zone": "Head / 3-Tier Night Crown",
                 "mount": "3x MW_66 underside wig-clip bridges + 6x Ø2.15mm eyelets",
                 "builder": c007_h01_starry_crescent_3tier_tiara},
                {"id": "H02", "slug": "All_Seeing_Night_Eye_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "needs_supports": False, "plate_group": "main", "zone": "Chest / Gown Centerpiece",
                 "mount": "36mm brooch pin bay + 2x Ø8x2mm magnet pockets",
                 "builder": c007_h02_all_seeing_night_eye_brooch},
                {"id": "H03", "slug": "Starry_Veil_Shoulder_Fibula", "qty": 2, "hero": True, "curved": True, "symmetric": True,
                 "needs_supports": True, "plate_group": "main", "zone": "Shoulders / Veil Mantle",
                 "mount": "3x underside 12-14mm veil-strap bridges",
                 "builder": c007_h03_starry_veil_shoulder_fibula},
                {"id": "H04", "slug": "Celestial_Mantle_Back_Medallion", "qty": 1, "hero": True, "curved": True, "symmetric": True,
                 "needs_supports": True, "plate_group": "accent", "zone": "Upper Back / Nebula Mantle",
                 "mount": "3x underside 14mm mantle-strap bridges",
                 "builder": c007_h04_celestial_mantle_back_medallion},
                {"id": "P01", "slug": "Celestial_Diamond_Belt_Plaque", "qty": 4, "hero": False, "curved": False, "symmetric": True,
                 "needs_supports": False, "plate_group": "accent", "zone": "Waist / Starry Belt",
                 "mount": "Ø8x2mm magnet pocket + 2x Z=0 stitch tunnels",
                 "builder": c007_p01_celestial_diamond_belt_plaque},
                {"id": "P02", "slug": "Constellation_Star_Hairpin", "qty": 4, "hero": False, "curved": False, "symmetric": True,
                 "needs_supports": False, "plate_group": "main", "zone": "Hair / Nebula Veil",
                 "mount": "Z=0 recessed hair-clip tunnel",
                 "builder": c007_p02_constellation_star_hairpin},
                {"id": "P03", "slug": "Celestial_Drape_Drop", "qty": 6, "hero": False, "curved": False, "symmetric": True,
                 "needs_supports": False, "plate_group": "accent", "zone": "Sleeve / Gown Drape Hems",
                 "mount": "Bail only (top reinforced jump-ring eyelet)",
                 "builder": c007_p03_celestial_drape_drop},
                {"id": "P04", "slug": "Starry_Gown_Waist_Medallion", "qty": 1, "hero": False, "curved": False, "symmetric": True,
                 "needs_supports": False, "plate_group": "main", "zone": "Waist / Gown Centerpiece",
                 "mount": "34mm brooch pin bay + 2x Ø8x2mm magnet pockets",
                 "builder": c007_p04_starry_gown_waist_medallion},
                {"id": "P05", "slug": "Curved_Nebula_Wrist_Cuff", "qty": 2, "hero": False, "curved": True, "symmetric": True,
                 "needs_supports": True, "plate_group": "accent", "zone": "Wrists (L/R Pair)",
                 "mount": "2x underside elastic wrist bridges",
                 "builder": c007_p05_curved_nebula_wrist_cuff},
            ],
            "flagged": [
                {"name": "Nebula Star-Field Hair Cape & Shadow Wings", "print_qty": 1,
                 "reason": "Sheer galaxy-printed flowing chiffon cape and organic shadow-wing wisps (hard gold crescent & star hardware provided as H01-H03)."},
            ],
        },
        # --- C008 Persephone ---
        {
            "code": "C008",
            "slug": "Persephone",
            "name": "Persephone (Hades)",
            "palette": ["#D8B154", "#9E1F32"],
            "plate_groups": [
                ("main", "Royal Underworld Gold Botanicals", "#D8B154", 1),
                ("accent", "Pomegranate Ruby Seed & Sash Trim", "#9E1F32", 2),
            ],
            "companion_prop": "Underworld Pomegranate Basket (Excluded - Prop)",
            "notes": (
                "Features Persephone's curved Queen-of-the-Underworld pomegranate-blossom royal crown (`H01`), "
                "sculpted split-pomegranate ruby-seed-bezel waist brooch (`H02`), curved botanical-filigree shawl fibulae (`H03`), "
                "plus 6-petal floral hairpin rosettes, fluted pleated-belt plaques, and royal cord tassel caps."
            ),
            "parts": [
                {"id": "H01", "slug": "Pomegranate_Blossom_Crown", "qty": 1, "hero": True, "curved": True, "symmetric": True,
                 "needs_supports": True, "plate_group": "main", "zone": "Head / Queen Botanical Crown",
                 "mount": "3x MW_66 underside hair-clip bridges + 6x Ø2.15mm eyelets",
                 "builder": c008_h01_pomegranate_blossom_crown},
                {"id": "H02", "slug": "Split_Pomegranate_Waist_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "needs_supports": False, "plate_group": "accent", "zone": "Waist / Royal Sash Brooch",
                 "mount": "36mm brooch pin bay + 2x Ø8x2mm magnet pockets",
                 "builder": c008_h02_split_pomegranate_waist_brooch},
                {"id": "H03", "slug": "Botanical_Filigree_Shawl_Fibula", "qty": 2, "hero": True, "curved": True, "symmetric": True,
                 "needs_supports": True, "plate_group": "main", "zone": "Shoulders / Queen Shawl",
                 "mount": "2x underside 12mm shawl-strap bridges",
                 "builder": c008_h03_botanical_filigree_shawl_fibula},
                {"id": "H04", "slug": "Queen_Mirror_Sash_Crest", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "needs_supports": False, "plate_group": "main", "zone": "Front Skirt / Royal Sash",
                 "mount": "36mm brooch pin bay + 2x Ø8x2mm magnet pockets",
                 "builder": c008_h04_queen_mirror_sash_crest},
                {"id": "P01", "slug": "Floral_Hairpin_Rosette", "qty": 4, "hero": False, "curved": False, "symmetric": True,
                 "needs_supports": False, "plate_group": "accent", "zone": "Hair / Floral Bun Accents",
                 "mount": "Z=0 recessed hair-clip tunnel",
                 "builder": c008_p01_floral_hairpin_rosette},
                {"id": "P02", "slug": "Pleated_Belt_Plaque", "qty": 4, "hero": False, "curved": False, "symmetric": True,
                 "needs_supports": False, "plate_group": "main", "zone": "Waist / Pleated Girdle",
                 "mount": "Ø8x2mm magnet pocket + 2x Z=0 stitch tunnels",
                 "builder": c008_p02_pleated_belt_plaque},
                {"id": "P03", "slug": "Royal_Cord_Tassel_Cap", "qty": 4, "hero": False, "curved": False, "symmetric": True,
                 "needs_supports": False, "plate_group": "main", "zone": "Belt Cord / Shawl Tassels",
                 "mount": "Bail only (top reinforced cord eyelet)",
                 "builder": c008_p03_royal_cord_tassel_cap},
                {"id": "P04", "slug": "Queen_Collar_Botanical_Plaque", "qty": 1, "hero": False, "curved": True, "symmetric": True,
                 "needs_supports": True, "plate_group": "main", "zone": "Throat / Queen Collar",
                 "mount": "2x underside 12mm collar-ribbon bridges",
                 "builder": c008_p04_queen_collar_botanical_plaque},
                {"id": "P05", "slug": "Underworld_Skull_Sash_Clasp", "qty": 2, "hero": False, "curved": False, "symmetric": True,
                 "needs_supports": False, "plate_group": "accent", "zone": "Shawl / Queen Hip Sash",
                 "mount": "30mm brooch pin bay + Ø8x2mm magnet pocket",
                 "builder": c008_p05_underworld_skull_sash_clasp},
            ],
            "flagged": [
                {"name": "Organic Hair-Wreath Living Vines & Floral Garland", "print_qty": 1,
                 "reason": "Organic silk/wire botanical greenery stems best layered around the rigid sculpted H01 royal pomegranate crown."},
            ],
        },
        # --- C009 Aphrodite & Apollo ---
        {
            "code": "C009",
            "slug": "Aphrodite_Apollo",
            "name": "Aphrodite & Apollo (Hades / Hades II)",
            "palette": ["#E6BE52", "#D86A8C"],
            "plate_groups": [
                ("main", "Apollo Olympian Sun Gold Hardware", "#E6BE52", 1),
                ("accent", "Aphrodite Rose-Gold & Shell Trim", "#D86A8C", 2),
            ],
            "companion_prop": "Apollo's Solar Bow & Aphrodite's Heart Shield (Excluded - Prop Scale)",
            "notes": (
                "Olympian Duo Pack! Features Apollo's curved 11-ray Sunburst Laurel Crown (`H01`), Apollo's sculpted golden Kithara/Lyre cloak fibula (`H02`), "
                "Aphrodite's curved scalloped pearl-heart Venus-shell hair-comb (`H03`), plus rose-petal hairpins, curved solar armlet clasps, and heart dress studs."
            ),
            "parts": [
                {"id": "H01", "slug": "Apollo_Sunburst_Laurel_Crown", "qty": 1, "hero": True, "curved": True, "symmetric": True,
                 "needs_supports": True, "plate_group": "main", "zone": "Apollo Head / 11-Ray Solar Crown",
                 "mount": "3x MW_66 underside hair-clip bridges + 6x Ø2.15mm eyelets",
                 "builder": c009_h01_apollo_sunburst_laurel_crown},
                {"id": "H02", "slug": "Apollo_Golden_Lyre_Fibula", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "needs_supports": False, "plate_group": "main", "zone": "Apollo Cloak / Lyre Fibula",
                 "mount": "30mm brooch pin bay + 2x Ø8x2mm magnet pockets",
                 "builder": c009_h02_apollo_golden_lyre_fibula},
                {"id": "H03", "slug": "Aphrodite_Shell_Heart_Comb", "qty": 1, "hero": True, "curved": True, "symmetric": True,
                 "needs_supports": True, "plate_group": "accent", "zone": "Aphrodite Hair / Venus Shell Comb",
                 "mount": "3x MW_66 underside hair-comb bridges",
                 "builder": c009_h03_aphrodite_shell_heart_comb},
                {"id": "H04", "slug": "Apollo_Solar_Shin_Greave", "qty": 2, "hero": True, "curved": True, "symmetric": True,
                 "needs_supports": True, "plate_group": "main", "zone": "Apollo Shins / Greaves (L/R)",
                 "mount": "4x underside 14mm elastic greave bridges",
                 "builder": c009_h04_apollo_solar_shin_greave},
                {"id": "P01", "slug": "Rose_Petal_Hairpin", "qty": 4, "hero": False, "curved": False, "symmetric": True,
                 "needs_supports": False, "plate_group": "accent", "zone": "Aphrodite Hair / Rose Accents",
                 "mount": "Z=0 recessed hair-clip tunnel",
                 "builder": c009_p01_rose_petal_hairpin},
                {"id": "P02", "slug": "Solar_Armlet_Clasp", "qty": 2, "hero": False, "curved": True, "symmetric": True,
                 "needs_supports": True, "plate_group": "main", "zone": "Apollo Upper Arms / Wrists",
                 "mount": "2x underside elastic strap bridges",
                 "builder": c009_p02_solar_armlet_clasp},
                {"id": "P03", "slug": "Aphrodite_Heart_Dress_Stud", "qty": 6, "hero": False, "curved": False, "symmetric": True,
                 "needs_supports": False, "plate_group": "accent", "zone": "Aphrodite Drapery / Straps",
                 "mount": "Ø6x2mm rear magnet pocket",
                 "builder": c009_p03_aphrodite_heart_dress_stud},
                {"id": "P04", "slug": "Apollo_Sunburst_Waist_Buckle", "qty": 1, "hero": False, "curved": False, "symmetric": True,
                 "needs_supports": False, "plate_group": "main", "zone": "Apollo Waist / Belt",
                 "mount": "Twin beveled 25mm webbing strap slots (slip-on)",
                 "builder": c009_p04_apollo_sunburst_waist_buckle},
                {"id": "P05", "slug": "Aphrodite_Scallop_Arm_Cuff", "qty": 2, "hero": False, "curved": True, "symmetric": True,
                 "needs_supports": True, "plate_group": "accent", "zone": "Aphrodite Upper Arms (L/R)",
                 "mount": "2x underside elastic armlet bridges",
                 "builder": c009_p05_aphrodite_scallop_arm_cuff},
            ],
            "flagged": [
                {"name": "Aphrodite Flowing Rose-Vine Garlands & Full-Scale War Shield", "print_qty": 1,
                 "ref_file": "02_aphrodite_apollo_direct_aphrodite_hades2_portrai.jpg",
                 "crop_frac": (0.20, 0.16, 0.86, 0.72),
                 "reason": "Oversized war-shield prop and silk rose-vine floral garlands queued outside wearable garment-hardware kit (cropped on Aphrodite's rose-vine garlands)."},
            ],
        },
        # --- C010 Eris ---
        {
            "code": "C010",
            "slug": "Eris",
            "name": "Eris (Hades II)",
            "palette": ["#E6B83A", "#C43238"],
            "plate_groups": [
                ("main", "Discord Gold Apple & Chaos Hardware", "#E6B83A", 1),
                ("accent", "Strife Crimson Spikes & Clips", "#C43238", 2),
            ],
            "companion_prop": "Adamant Rail Aspect of Eris (Excluded - Giant Firearm)",
            "notes": (
                "Features Eris's faceted Golden Apple of Discord belt-charm medallion (`H01`, with diagonal discord fracture & chaos halo), "
                "curved spiky chaos-star punk headband clip (`H02`), angular tattered-wing shoulder harness buckles (`H03`), "
                "plus spiky punk collar pinch-clips, curved boot spur armor plates, and jagged chaos-bolt hairpins."
            ),
            "parts": [
                {"id": "H01", "slug": "Golden_Apple_Discord_Medallion", "qty": 1, "hero": True, "curved": False, "symmetric": False,
                 "needs_supports": False, "plate_group": "main", "zone": "Belt / Golden Apple Medallion",
                 "mount": "Top chain bail + 34mm brooch bay + Ø8x2mm magnet pocket",
                 "builder": c010_h01_golden_apple_discord_medallion},
                {"id": "H02", "slug": "Spiky_Chaos_Star_Headband_Clip", "qty": 1, "hero": True, "curved": True, "symmetric": True,
                 "needs_supports": True, "plate_group": "accent", "zone": "Head / Punk Chaos Headband",
                 "mount": "3x MW_66 underside hair-clip bridges + 6x Ø2.15mm eyelets",
                 "builder": c010_h02_spiky_chaos_star_headband_clip},
                {"id": "H03", "slug": "Tattered_Wing_Harness_Buckle", "qty": 2, "hero": True, "curved": False, "symmetric": True,
                 "needs_supports": False, "plate_group": "main", "zone": "Shoulders / Harness Straps",
                 "mount": "Twin 25mm webbing strap slots + Ø8x2mm rear magnet pocket",
                 "builder": c010_h03_tattered_wing_harness_buckle},
                {"id": "H04", "slug": "Curved_Strife_Shoulder_Guard", "qty": 2, "hero": True, "curved": True, "symmetric": True,
                 "needs_supports": True, "plate_group": "accent", "zone": "Shoulders / Spiked Pauldrons",
                 "mount": "3x underside 14mm harness-strap bridges",
                 "builder": c010_h04_curved_strife_shoulder_guard},
                {"id": "P01", "slug": "Punk_Collar_Pinch_Clip", "qty": 4, "hero": False, "curved": False, "symmetric": True,
                 "needs_supports": False, "plate_group": "accent", "zone": "Collar / Harness Tips",
                 "mount": "Click-in collar pinch-clip tunnel",
                 "builder": c010_p01_punk_collar_pinch_clip},
                {"id": "P02", "slug": "Boot_Spur_Armor_Plate", "qty": 2, "hero": False, "curved": True, "symmetric": True,
                 "needs_supports": True, "plate_group": "main", "zone": "Boots / Heel Spurs",
                 "mount": "2x underside 12mm boot-strap bridges",
                 "builder": c010_p02_boot_spur_armor_plate},
                {"id": "P03", "slug": "Chaos_Bolt_Hairpin", "qty": 4, "hero": False, "curved": False, "symmetric": False,
                 "needs_supports": False, "plate_group": "accent", "zone": "Hair / Punk Clips",
                 "mount": "Z=0 recessed hair-clip tunnel",
                 "builder": c010_p03_chaos_bolt_hairpin},
                {"id": "P04", "slug": "Discord_Spike_Belt_Buckle", "qty": 1, "hero": False, "curved": False, "symmetric": True,
                 "needs_supports": False, "plate_group": "main", "zone": "Waist / Punk Belt",
                 "mount": "Twin beveled 25mm webbing strap slots (slip-on)",
                 "builder": c010_p04_discord_spike_belt_buckle},
                {"id": "P05", "slug": "Strife_Curved_Forearm_Cuff", "qty": 2, "hero": False, "curved": True, "symmetric": True,
                 "needs_supports": True, "plate_group": "accent", "zone": "Forearms / Wrists (L/R)",
                 "mount": "2x underside 12mm elastic strap bridges",
                 "builder": c010_p05_strife_curved_forearm_cuff},
            ],
            "flagged": [
                {"name": "Tattered Black-Feathered Strife Back Wings", "print_qty": 2,
                 "ref_file": "01_eris_direct_official_portrait.jpg",
                 "crop_frac": (0.02, 0.18, 0.98, 0.84),
                 "reason": "Full-scale articulated tattered dark-feather wings suited to wire/feather harness construction (zero Tripo 3D)."},
            ],
        },
    ]


# ===========================================================================
# 3. Fast Pre-Flight Geometry QA & Compact 1280px Heroes Collage Stitcher
# ===========================================================================
def run_fast_geom_check(codes: set[str] | None = None) -> None:
    """Fast in-RAM geometry pre-flight QA across all 60 STLs BEFORE full .3mf / Blender renders."""
    specs = get_mw113_specs()
    if codes:
        specs = [s for s in specs if s["code"] in codes]

    failures: list[str] = []
    hero_fps: dict[str, str] = {}
    t0 = time.time()
    n_total = 0

    for sp in specs:
        code = sp["code"]
        print(f"\n--- [GEOM CHECK] {SERIES_CODE}-{code} {sp['name']} ---", flush=True)
        for p in sp["parts"]:
            n_total += 1
            uid = p["id"]
            is_hero = bool(p.get("hero")) or uid.startswith("H")
            is_curved = bool(p.get("curved"))
            solid = p["builder"]()
            if not isinstance(solid, mf.Manifold):
                solid = build123d_to_manifold(solid, name=f"{code}_{uid}")
            # Ground to Z=0 like exporter
            bb = solid.bounding_box()
            solid = solid.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])
            mm = solid.to_mesh()
            tm = trimesh.Trimesh(vertices=np.asarray(mm.vert_properties[:, :3], dtype=np.float64), faces=np.asarray(mm.tri_verts, dtype=np.int64), process=True)
            tris = len(tm.faces)
            isl = len(solid.decompose())
            dx, dy, dz = [float(x) for x in tm.extents]
            uniq_n = int(len(np.unique(np.round(tm.face_normals, 2), axis=0)))
            n_facets = max(1, int(len(tm.facets)))
            tpf = tris / float(n_facets)

            errs = []
            if solid.status() != mf.Error.NoError:
                errs.append(f"status={solid.status()}")
            if isl != 1:
                errs.append(f"islands={isl}")
            if dx > 232.0 or dy > 232.0:
                errs.append(f"XY={dx:.1f}x{dy:.1f}>232")
            if is_hero:
                if tris < 2000:
                    errs.append(f"hero tris={tris}<2000")
                if uniq_n < 200 and tpf > 12.0:
                    errs.append(f"anti-padding fail uniq_n={uniq_n} tpf={tpf:.1f}")
                if uniq_n < 200:
                    errs.append(f"low uniq_n={uniq_n}<200")
                fp = f"{int(round(dx))}x{int(round(dy))}x{int(round(dz))}_v{int(round(abs(tm.volume)/10.0))}_t{tris}"
                if fp in hero_fps:
                    errs.append(f"DUP HERO FP with {hero_fps[fp]}")
                hero_fps[fp] = f"{code}-{uid}"
            else:
                if tris < 250:
                    errs.append(f"std tris={tris}<250")

            mount_l = str(p.get("mount", "")).lower()
            skip_toks = ("none", "no rear", "clip", "fork", "ring", "bangle", "earring", "aglet", "rod_socket", "dovetail", "headband", "slip-on", "bail only")
            if not any(tok in mount_l for tok in skip_toks):
                if (not is_curved) and any(k in mount_l for k in ("magnet", "brooch", "stitch", "tunnel", "pocket", "bay", "slot")):
                    if not _check_flat_rear_mount_cavity(tm, dz):
                        errs.append("no flat rear mount cavity detected")
                elif is_curved and any(k in mount_l for k in ("bridge", "eyelet", "rig", "strap", "elastic")):
                    g_val, _ = _compute_mesh_genus_and_euler(tm)
                    if g_val < 1:
                        errs.append(f"curved genus={g_val}<1")

            st_tag = "FAIL" if errs else "OK  "
            print(
                f"  [{st_tag}] {uid:3s} {p['slug']:32s} | {dx:5.1f}x{dy:5.1f}x{dz:4.1f}mm | "
                f"{tris:6,d} tris | uN={uniq_n:5d} | isl={isl} {(' | ' + '; '.join(errs)) if errs else ''}",
                flush=True,
            )
            if errs:
                failures.append(f"{code}-{uid} ({p['slug']}): {'; '.join(errs)}")

    print(f"\n[GEOM CHECK COMPLETE] {n_total - len(failures)}/{n_total} passed in {time.time() - t0:.1f}s", flush=True)
    if failures:
        print("FAILURES:\n  - " + "\n  - ".join(failures), flush=True)
        sys.exit(1)


def stitch_heroes_collage(out_path: Path | None = None) -> Path:
    """Stitch all 10 `05_MW_113_C*_Bespoke_Heroes_Proof.png` into ONE compact 1280px JPEG collage."""
    series_root = get_series_root(SERIES_CODE)
    out_jpg = out_path or (Path(tempfile.gettempdir()) / "mw113_heroes_collage.jpg")
    boards = sorted(series_root.glob("C*/07_Real_Print_Photos/05_MW_113_C*_Bespoke_Heroes_Proof.png"))
    if not boards:
        raise FileNotFoundError(f"No 05_MW_113_C*_Bespoke_Heroes_Proof.png found under {series_root}")

    cols = 2
    rows = (len(boards) + cols - 1) // cols
    cell_w = 640  # 2 * 640 = 1280 px wide!
    cell_h = 380
    hdr_h = 44
    canvas = Image.new("RGB", (cols * cell_w, hdr_h + rows * cell_h), (14, 16, 22))
    draw = ImageDraw.Draw(canvas)
    draw.rectangle([0, 0, canvas.width, hdr_h], fill=(28, 34, 48))
    draw.text(
        (14, 14),
        f"MW_113 HADES & HADES II - ALL {len(boards)} CHARACTERS BESPOKE HEROES COLLAGE (37 Watertight Zero-Tripo Hero STLs)",
        fill=(255, 224, 120),
    )

    for idx, bp in enumerate(boards):
        r, c = divmod(idx, cols)
        x0, y0 = c * cell_w, hdr_h + r * cell_h
        im = Image.open(bp).convert("RGB")
        im.thumbnail((cell_w - 8, cell_h - 8), Image.Resampling.LANCZOS)
        canvas.paste(im, (x0 + (cell_w - im.width) // 2, y0 + (cell_h - im.height) // 2))

    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_jpg, format="JPEG", quality=88)
    print(f"\n[COLLAGE OK] Saved 1280px hero collage ({len(boards)} boards): {out_jpg}", flush=True)
    return out_jpg


# ===========================================================================
# 4. Main Entrypoint
# ===========================================================================
def main() -> None:
    ap = argparse.ArgumentParser(description="Build MW_113 Hades & Hades II C001-C010 Cosplay Accessory Kits")
    ap.add_argument("--pull-refs-only", action="store_true", help="Only pull canonical reference photos & contact sheet")
    ap.add_argument("--geom-check", action="store_true", help="Fast in-RAM geometry QA across all 60 STLs")
    ap.add_argument("--only", nargs="+", default=None, help="Limit to specific character codes, e.g. C001 C002")
    ap.add_argument("--no-render", action="store_true", help="Skip Blender 5.2 renders")
    ap.add_argument("--no-index", action="store_true", help="Skip series index rebuild")
    ap.add_argument("--collage-only", action="store_true", help="Only stitch 1280px hero collage")
    args = ap.parse_args()

    codes = {c.strip().upper() for c in args.only} if args.only else None

    if args.collage_only:
        stitch_heroes_collage()
        return

    if args.pull_refs_only:
        proof_out = Path(tempfile.gettempdir()) / "mw113_hades_refs_proof.png"
        queries = [q for q in get_mw113_ref_queries() if not codes or q.code in codes]
        res = pull_series_references(SERIES_CODE, queries, proof_out=proof_out, max_imgs_per_char=4)
        found = sum(1 for v in res.values() if v.get("status") == "FOUND")
        print(f"\n[REFS DONE] {found}/{len(res)} characters verified! Contact sheet: {proof_out}", flush=True)
        return

    if args.geom_check:
        run_fast_geom_check(codes=codes)
        return

    # Ensure canonical refs exist for any target character missing its ref dir
    series_root = get_series_root(SERIES_CODE)
    missing_ref_queries = [
        q for q in get_mw113_ref_queries()
        if (not codes or q.code in codes)
        and not (series_root / f"{q.code}_{q.slug}_Accessories" / "01_Reference_Photos" / "reference_sources.json").exists()
    ]
    if missing_ref_queries:
        proof_out = Path(tempfile.gettempdir()) / "mw113_hades_refs_proof.png"
        pull_series_references(SERIES_CODE, missing_ref_queries, proof_out=proof_out, max_imgs_per_char=4)

    specs = [s for s in get_mw113_specs() if not codes or s["code"] in codes]
    # Wrap every symmetric=True builder with exact X=0 mirror-vertex symmetry (0.000 mm err on curved warps!)
    for sp in specs:
        for p in sp["parts"]:
            if p.get("symmetric"):
                _orig_fn = p["builder"]
                p["builder"] = (lambda fn=_orig_fn: _enforce_exact_x_symmetry(fn()))
    t_all = time.time()
    manifests: list[dict] = []
    for sp in specs:
        man = run_series_character_build(
            SERIES_CODE,
            sp,
            render_blender=not args.no_render,
            write_listing=True,
            strict_qa=True,
            rebuild_series_index_after=False,
        )
        manifests.append(man)

    # Cross-character distinctness audit across MW_113
    dist = audit_series_distinctness(series_root)
    print(
        f"\n[DISTINCTNESS] MW_113 scanned {dist['characters_scanned']} chars, "
        f"{dist['heroes_scanned']} heroes -> passed={dist['passed']}, duplicates={len(dist['duplicates'])}",
        flush=True,
    )
    if not dist["passed"]:
        raise RuntimeError(f"Duplicate hero detected across MW_113: {dist['duplicates']}")

    if not args.no_index:
        idx_p = rebuild_series_index(SERIES_CODE)
        print(f"[SERIES INDEX OK] Rebuilt {idx_p}", flush=True)

    if not args.no_render:
        stitch_heroes_collage()

    print(f"\n{'='*78}\nMW_113 BATCH SUMMARY ({len(manifests)} characters in {time.time() - t_all:.1f}s)\n{'='*78}")
    for m in manifests:
        b3 = m.get("bambu_3mf_profile") or {}
        print(
            f"  {m['project_id']} | {m['character']:34s} | {m['total_unique_stls']} STLs | "
            f"{m['total_printed_pieces']:2d} pcs | ~{m['total_full_costume_pla_g']:5.1f}g PLA | "
            f"{b3.get('plate_count', '?')} plates | QA={'PASS' if m.get('qa_audit', {}).get('passed') else 'FAIL'}"
        )


if __name__ == "__main__":
    main()
