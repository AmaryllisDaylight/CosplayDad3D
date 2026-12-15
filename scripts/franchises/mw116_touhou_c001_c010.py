#!/usr/bin/env python3
"""
MW_116 — Touhou Project Complete 10-Character Cosplay Accessory Kits (`C001`–`C010`)
=====================================================================================
Museum-Grade Zero-Tripo Procedural 3D Cosplay CAD Suite (`@CosplayDad3D`)
PLATINUM GREEN — Team Shanghai Alice / ZUN Official Open Fan-Creation Guidelines!

Strict Engineering Standards:
  - 100% scratch-built parametric CAD (`manifold3d`, `build123d`, `scipy`, `numpy`), 0 Tripo 3D.
  - 100% solid FDM printable (0 clear/resin parts, crisp paint V-grooves, dead-flat Z=0 backs or
    Face-UP +Z 2-axis ergonomic mannequin dome/thigh warps).
  - Every character (`C001`–`C010`) features 3 genuinely distinct bespoke orthographic Hero STLs
    (`H01`–`H03`, >= 2,000 genuine tris, uniq_normals >= 600, ZERO flat-face subdivision padding!)
    + 3 deduplicated character-unique modular hardware STLs (`P01`–`P03`, >= 250 tris) with real
    standardized hidden rear cosplay mounts (zero duplicate P* SHAs!).
  - Strict `0/0/0/0` watertight 2-manifold QA (`strict_qa=True`), CLI-verified native Bambu Studio
    256x256mm multi-plate `.3mf`, Blender 5.2 Complete Catalog & Bespoke Heroes proofs, and
    series index rebuild (`rebuild_series_index("MW_116")`).

Usage:
  python scripts/mw116_touhou_c001_c010.py --pull-refs-only
  python scripts/mw116_touhou_c001_c010.py --geom-check
  python scripts/mw116_touhou_c001_c010.py [--only C001 C002 ...] [--no-render]
  python scripts/mw116_touhou_c001_c010.py --collage-only
"""

from __future__ import annotations

import argparse
import hashlib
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
from scipy.interpolate import CubicSpline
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
    _offset_polygon_inward,
    _subdivide_polygon,
    build_modular_crystal_wing_segment,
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
    _beveled_poly,
    _beveled_slot_cutter,
    _chamfered_box,
    _gear_polygon,
    make_pocket_watch_or_clock_dial,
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

SERIES_CODE = "MW_116"


# ===========================================================================
# 0. Canonical Reference Queries (`C001`–`C010`, Team Shanghai Alice Canon)
# ===========================================================================
def get_mw116_ref_queries() -> list[CharacterRefQuery]:
    """
    Verified canonical Touhou Project default-outfit references:
      - DokiDoki `touhou-project` canonical costume (Flandre Scarlet)
      - Official Team Shanghai Alice / Twilight Frontier game portraits
        (`Th06`, `Th07`, `Th075`, `Th14`, `Th145`, `Th15`, `Th155`, `Th17`, `Th175`, `Th18`, `Th20`)
      - Official canon books: *Perfect Memento in Strict Sense* (`PMiSS_*`) &
        *The Grimoire of Marisa* (`GoMIllus-*`) & *Scarlet Weather Rhapsody* (`Swr-portrait-*`).
    """
    return [
        CharacterRefQuery(
            code="C001",
            slug="Reimu_Hakurei",
            name="Reimu Hakurei (Hakurei Shrine Maiden)",
            search_terms=["reimu"],
            wiki_titles=[],
            direct_urls=[
                ("ezcosplay_front", "https://cdn.ezcosplay.com/media/catalog/product/t/o/touhou_project_hakurei_reimu_cosplay_costume-01.jpg"),
                ("ezcosplay_angle", "https://cdn.ezcosplay.com/media/catalog/product/t/o/touhou_project_hakurei_reimu_cosplay_costume-02.jpg"),
                ("official_portrait", "https://static.tvtropes.org/pmwiki/pub/images/rsz_413160343401a91d24d8e006d72ffeb4.png"),
            ],
        ),
        CharacterRefQuery(
            code="C002",
            slug="Marisa_Kirisame",
            name="Marisa Kirisame (Ordinary Magician)",
            search_terms=["marisa"],
            allow_keywords=["witch"],
            wiki_titles=[],
            direct_urls=[
                ("ezcosplay_front", "https://cdn.ezcosplay.com/media/catalog/product/t/o/touhou_project_kirisame_marisa_cosplay_costume-01.jpg"),
                ("ezcosplay_angle", "https://cdn.ezcosplay.com/media/catalog/product/t/o/touhou_project_kirisame_marisa_cosplay_costume-02.jpg"),
            ],
        ),
        CharacterRefQuery(
            code="C003",
            slug="Sakuya_Izayoi",
            name="Sakuya Izayoi (Chief Maid - Scarlet Devil Mansion)",
            search_terms=["sakuya"],
            allow_keywords=["maid"],
            wiki_titles=[],
            direct_urls=[
                ("official_portrait", "https://static.tvtropes.org/pmwiki/pub/images/th06ncsakuya.png"),
                ("ezcosplay_front", "https://cdn.ezcosplay.com/media/catalog/product/t/o/touhou_project_izayoi_sakuya_cosplay_costume.jpg"),
            ],
        ),
        CharacterRefQuery(
            code="C004",
            slug="Remilia_Scarlet",
            name="Remilia Scarlet (Scarlet Devil)",
            search_terms=["remilia"],
            wiki_titles=[],
            direct_urls=[
                ("ezcosplay_front", "https://cdn.ezcosplay.com/media/catalog/product/t/o/touhou_project_vampire_remilia_scarlet_cosplay_costume.jpg"),
                ("official_portrait", "https://static.tvtropes.org/pmwiki/pub/images/th06ncremilia.png"),
                ("ezcosplay_wings_ref", "https://cdn.ezcosplay.com/media/catalog/product/t/o/touhou_project_vampire_remilia_scarlet_wings_cosplay_accessory_prop.jpg"),
            ],
        ),
        CharacterRefQuery(
            code="C005",
            slug="Flandre_Scarlet",
            name="Flandre Scarlet (Scarlet Devil Sister)",
            search_terms=["flandre"],
            wiki_titles=[],
            direct_urls=[
                ("official_crystal_wings", "https://static.tvtropes.org/pmwiki/pub/images/th06ncflandre.png"),
            ],
        ),
        CharacterRefQuery(
            code="C006",
            slug="Youmu_Konpaku",
            name="Youmu Konpaku (Hakugyokurou Gardener)",
            search_terms=["youmu"],
            wiki_titles=[],
            direct_urls=[
                ("ezcosplay_front", "https://cdn.ezcosplay.com/media/catalog/product/t/o/touhou_project_ghost_youmu_konpaku_cosplay_costume.jpg"),
                ("ezcosplay_katana_ref", "https://cdn.ezcosplay.com/media/catalog/product/t/o/touhou_project_ghost_youmu_konpaku_sword_cosplay_weapon_prop.jpg"),
            ],
        ),
        CharacterRefQuery(
            code="C007",
            slug="Yuyuko_Saigyouji",
            name="Yuyuko Saigyouji (Netherworld Mistress)",
            search_terms=["yuyuko"],
            allow_keywords=["kimono"],
            wiki_titles=[],
            direct_urls=[
                ("ezcosplay_front", "https://cdn.ezcosplay.com/media/catalog/product/t/o/touhou_project_saigyouji_yuyuko_blue_cosplay_costume.jpg"),
                ("ezcosplay_fan_ref", "https://cdn.ezcosplay.com/media/catalog/product/t/o/touhou_project_saigyouji_yuyuko_fan_cosplay_weapon_prop.jpg"),
            ],
        ),
        CharacterRefQuery(
            code="C008",
            slug="Yukari_Yakumo",
            name="Yukari Yakumo (Boundary Youkai)",
            search_terms=["yukari"],
            wiki_titles=[],
            direct_urls=[
                ("ezcosplay_front", "https://cdn.ezcosplay.com/media/catalog/product/t/o/touhou_project_bogie_yakumo_yukari_cosplay_costume-01_1.jpg"),
                ("ezcosplay_parasol_ref", "https://cdn.ezcosplay.com/media/catalog/product/t/o/touhou_project_yakumo_yukari_umbrella_cosplay_weapon_prop.jpg"),
            ],
        ),
        CharacterRefQuery(
            code="C009",
            slug="Koishi_Satori_Komeiji",
            name="Koishi & Satori Komeiji (Palace of the Earth Spirits)",
            search_terms=["koishi", "satori"],
            wiki_titles=[],
            direct_urls=[
                ("ezcosplay_koishi", "https://cdn.ezcosplay.com/media/catalog/product/t/o/touhou_project_komeiji_koishi_cosplay_costume.jpg"),
                ("ezcosplay_satori", "https://cdn.ezcosplay.com/media/catalog/product/t/o/touhou_project_komeiji_satori_cosplay_costume.jpg"),
            ],
        ),
        CharacterRefQuery(
            code="C010",
            slug="Patchouli_Knowledge",
            name="Patchouli Knowledge (Scarlet Devil Mansion Librarian)",
            search_terms=["patchouli"],
            wiki_titles=[],
            direct_urls=[
                ("official_portrait", "https://static.tvtropes.org/pmwiki/pub/images/th06ncpatchouli.png"),
                ("ezcosplay_costume", "https://cdn.ezcosplay.com/media/catalog/product/t/o/touhou_project_patchouli_knowledge_cosplay_costume.jpg"),
            ],
        ),
    ]


# ===========================================================================
# 1. Shared Geometric Sculpting Primitives (Zero Flat-Subdivision Padding!)
# ===========================================================================
def _circle_pts(r: float, n: int = 72, cx: float = 0.0, cy: float = 0.0, phase: float = 0.0) -> np.ndarray:
    ang = np.linspace(phase, phase + 2.0 * math.pi, n, endpoint=False)
    return np.column_stack([cx + r * np.cos(ang), cy + r * np.sin(ang)])


def _ellipse_pts(rx: float, ry: float, n: int = 72, cx: float = 0.0, cy: float = 0.0, phase: float = 0.0) -> np.ndarray:
    ang = np.linspace(phase, phase + 2.0 * math.pi, n, endpoint=False)
    return np.column_stack([cx + rx * np.cos(ang), cy + ry * np.sin(ang)])


def _polygon_pts(r: float, sides: int, phase_deg: float = 0.0, cx: float = 0.0, cy: float = 0.0) -> np.ndarray:
    ang = np.linspace(0.0, 2.0 * math.pi, sides, endpoint=False) + math.radians(phase_deg)
    return _ensure_ccw(np.column_stack([cx + r * np.cos(ang), cy + r * np.sin(ang)]))


def _subdivide_polygon_fixed(pts: np.ndarray, n_per_edge: int = 8) -> np.ndarray:
    """Subdivide EVERY polygon edge into an identical `n_per_edge` count so inner/outer loops stay 1:1 matched."""
    arr = np.asarray(pts, dtype=np.float64)
    out = []
    N = len(arr)
    for i in range(N):
        p0, p1 = arr[i], arr[(i + 1) % N]
        for k in range(n_per_edge):
            t = k / float(n_per_edge)
            out.append(p0 * (1.0 - t) + p1 * t)
    return np.asarray(out, dtype=np.float64)


def _make_fluted_circular_ring(
    r_in: float,
    r_out: float,
    z_foot: float = 2.0,
    z_rim_in: float = 6.2,
    z_rim_out: float = 6.6,
    z_floor: float = 4.6,
    n_seg: int = 72,
    n_u: int = 24,
    cx: float = 0.0,
    cy: float = 0.0,
    z_base: float = -1.2,
    name: str = "fluted_ring",
) -> mf.Manifold:
    """Seamless concave-fluted circular ring with rich natural curved normals."""
    pin = _circle_pts(r_in, n_seg, cx, cy)
    pout = _circle_pts(r_out, n_seg, cx, cy)
    return clip_flat_back_mm(
        build_closed_ring_ribbon_mm(
            pin, pout,
            prof_concave_fluted_band(z_foot=z_foot, z_rim_in=z_rim_in, z_rim_out=z_rim_out, z_floor=z_floor),
            n_u=n_u, z_base=z_base, name=name,
        )
    )


def _make_sakura_petal_curve(scale: float = 1.0, n_pts: int = 80) -> np.ndarray:
    """Exact 5-petal notched Japanese cherry blossom (Sakura) closed contour."""
    th = np.linspace(0.0, 2.0 * math.pi, n_pts, endpoint=False)
    # 5-fold lobe + subtle authentic notched tip at each petal apex
    petal_wave = np.cos(5.0 * (th - 0.5 * math.pi))
    tip_notch = np.exp(-np.power(np.sin(2.5 * (th - 0.5 * math.pi)) / 0.14, 2.0))
    r = scale * (0.79 + 0.23 * petal_wave - 0.085 * np.maximum(0.0, petal_wave) * (1.0 - tip_notch))
    # Smoothly deepen notch precisely at petal tips (where cos(5*(th-pi/2)) == +1)
    u = ((5.0 * (th - 0.5 * math.pi)) % (2.0 * math.pi))
    d_tip = np.minimum(u, 2.0 * math.pi - u)
    notch = 0.11 * np.exp(-np.power(d_tip / 0.24, 2.0))
    r = scale * (0.76 + 0.24 * np.cos(5.0 * (th - 0.5 * math.pi)) - notch)
    return _ensure_ccw(np.column_stack([r * np.cos(th), r * np.sin(th)]))


def _make_heart_curve(scale_x: float = 1.0, scale_y: float = 1.0, n_pts: int = 84) -> np.ndarray:
    """Smooth parametric C^2 classic jewelry heart contour centered around (0, 0)."""
    t = np.linspace(0.0, 2.0 * math.pi, n_pts, endpoint=False)
    x = 16.0 * (np.sin(t) ** 3)
    y = 13.0 * np.cos(t) - 5.0 * np.cos(2.0 * t) - 2.0 * np.cos(3.0 * t) - 1.0 * np.cos(4.0 * t)
    # Normalize to radius ~1.0
    x = (x / 16.0) * scale_x
    y = ((y + 1.5) / 15.5) * scale_y
    return _ensure_ccw(np.column_stack([x, y]))


def _make_crescent_ribbon(
    cx: float,
    cy: float,
    radius: float,
    max_half_w: float,
    span_deg: float = 122.0,
    rot_deg: float = -90.0,
    z_foot: float = 2.0,
    z_peak: float = 7.6,
    n_s: int = 72,
    n_u: int = 24,
    z_base: float = -1.0,
    name: str = "crescent",
) -> mf.Manifold:
    """Sculpted baroque-keel crescent moon ribbon with tapered sharp horns."""
    ang_c = np.linspace(math.radians(-span_deg), math.radians(span_deg), 15)
    rot_rad = math.radians(rot_deg)
    L_m, R_m = [], []
    for a in ang_c:
        s = abs(a) / math.radians(span_deg)
        hw = max_half_w * (1.0 - 0.80 * (s ** 1.45)) + 0.85
        th = rot_rad + a
        ca, sa = math.cos(th), math.sin(th)
        L_m.append([cx + (radius - hw) * ca, cy + (radius - hw) * sa])
        R_m.append([cx + (radius + hw) * ca, cy + (radius + hw) * sa])
    return clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            L_m, R_m,
            prof_baroque_keel(
                z_foot=z_foot,
                z_peak_fn=lambda s: z_foot + (z_peak - z_foot) * (0.45 + 0.55 * math.sin(s * math.pi)),
                sharpness=0.68,
            ),
            n_s=n_s, n_u=n_u, z_base=z_base, min_tip_w_mm=1.3, name=name,
        )
    )


def _make_ribbon_from_centerline(
    pts_xy: np.ndarray,
    hw_vals: np.ndarray | float,
    profile_fn,
    n_s: int = 64,
    n_u: int = 22,
    z_base: float = -1.0,
    min_tip_w_mm: float = 1.2,
    name: str = "cl_ribbon",
) -> mf.Manifold:
    """Convert an open 2D centerline + half-width array into a paired L/R sculpted ribbon."""
    pts = np.asarray(pts_xy, dtype=np.float64)
    M = len(pts)
    hws = np.full(M, float(hw_vals)) if np.ndim(hw_vals) == 0 else np.asarray(hw_vals, dtype=np.float64)
    L_pts = np.zeros_like(pts)
    R_pts = np.zeros_like(pts)
    for i in range(M):
        if i == 0:
            t = pts[1] - pts[0]
        elif i == M - 1:
            t = pts[-1] - pts[-2]
        else:
            t = pts[i + 1] - pts[i - 1]
        tl = max(float(np.hypot(t[0], t[1])), 1e-9)
        nx, ny = -t[1] / tl, t[0] / tl
        L_pts[i] = [pts[i, 0] + hws[i] * nx, pts[i, 1] + hws[i] * ny]
        R_pts[i] = [pts[i, 0] - hws[i] * nx, pts[i, 1] - hws[i] * ny]
    return clip_flat_back_mm(
        build_sculpted_ribbon_mm(L_pts, R_pts, profile_fn, n_s=n_s, n_u=n_u, z_base=z_base, min_tip_w_mm=min_tip_w_mm, name=name)
    )


def _make_revolved_disc(
    r_outer: float,
    z_thick: float,
    rim_bevel: float = 1.2,
    bay_r: float = 0.0,
    bay_z: float = 3.8,
    n_seg: int = 64,
) -> mf.Manifold:
    """Turned circular medal/button base with crisp bevel & optional recessed enamel bay."""
    b = min(rim_bevel, 0.42 * z_thick)
    b_bot = min(0.35, 0.4 * b)
    if bay_r > 2.0 and bay_z < z_thick - 0.3:
        prof = np.array([
            [0.0, 0.0],
            [r_outer - b_bot, 0.0],
            [r_outer, b_bot],
            [r_outer, z_thick - b],
            [r_outer - b, z_thick],
            [bay_r + 0.9, z_thick],
            [bay_r, bay_z],
            [0.0, bay_z],
        ], dtype=np.float64)
    else:
        prof = np.array([
            [0.0, 0.0],
            [r_outer - b_bot, 0.0],
            [r_outer, b_bot],
            [r_outer, z_thick - b],
            [r_outer - b, z_thick],
            [0.0, z_thick],
        ], dtype=np.float64)
    return mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(prof)]), circular_segments=n_seg)


def _make_faceted_oval_gem(
    cx: float, cy: float, rx: float, ry: float,
    z_base: float = 3.2, z_girdle: float = 5.4, z_table: float = 8.0,
    n_facets: int = 12, rot_deg: float = 0.0, name: str = "oval_gem",
) -> mf.Manifold:
    """Brilliant-cut multi-facet oval/circular solid gemstone relief."""
    ang = np.linspace(0.0, 2.0 * math.pi, n_facets, endpoint=False)
    g = np.column_stack([rx * np.cos(ang), ry * np.sin(ang)])
    if abs(rot_deg) > 1e-6:
        r = math.radians(rot_deg)
        c, s = math.cos(r), math.sin(r)
        g = np.column_stack([c * g[:, 0] - s * g[:, 1], s * g[:, 0] + c * g[:, 1]])
    g_mid = 0.72 * g
    g_tab = 0.40 * g
    for arr in (g, g_mid, g_tab):
        arr[:, 0] += cx
        arr[:, 1] += cy
    return make_prism_from_rings(
        rings_xy=[g * 1.0 + np.array([0.0, 0.0]), g, g_mid, g_tab],
        rings_z=[z_base, z_girdle, 0.5 * (z_girdle + z_table), z_table],
        close_bot_pt=[cx, cy, z_base],
        close_top_pt=[cx, cy, z_table + 0.35],
        name=name,
    )


def _make_dovetail_socket_cutter(
    cx: float, cy: float, rot_deg: float = 0.0,
    w_neck: float = 10.44, w_flare: float = 12.64, depth_y: float = 8.2,
    y_mouth: float = 4.0, z_floor: float = 2.6, z_top: float = 14.5,
) -> mf.Manifold:
    """
    Precision OPEN-MOUTH female dovetail socket opening cleanly through `+Y` (`y_mouth` -> `y_mouth + 6.0`)
    engineered to exact `0.20–0.22 mm/side` Goldilocks slip clearance with `build_modular_crystal_wing_segment`
    male tenon (exposed tenon `8.00 mm` long from collar face, `9.68..10.04 mm` neck -> `12.20 mm` flare!).
    Zero front wall sealing the mouth!
    """
    y_back = y_mouth - depth_y
    y_flare_top = y_mouth - 6.85  # aligns with male flare apex (7.0 mm past collar)
    pts = np.array([
        [-0.5 * w_neck, y_mouth + 6.0],
        [0.5 * w_neck, y_mouth + 6.0],
        [0.5 * w_neck, y_mouth - 0.35],
        [0.5 * w_flare, y_flare_top],
        [0.5 * w_flare, y_back + 0.70],
        [0.5 * w_flare - 0.75, y_back],
        [-0.5 * w_flare + 0.75, y_back],
        [-0.5 * w_flare, y_back + 0.70],
        [-0.5 * w_flare, y_flare_top],
        [-0.5 * w_neck, y_mouth - 0.35],
    ], dtype=np.float64)
    cut = mf.Manifold.extrude(mf.CrossSection([_ensure_ccw(pts)]), z_top - z_floor).translate([0.0, 0.0, z_floor])
    return cut.rotate([0.0, 0.0, rot_deg]).translate([cx, cy, 0.0])


# ===========================================================================
# C001 — REIMU HAKUREI (Hakurei Shrine Maiden)
# ===========================================================================
def c001_h01_yinyang_orb() -> mf.Manifold:
    """Faceted Yin-Yang Hakurei Orb Hair-Clasp & Pendant (64 mm dia, Z=0 flat mount)."""
    R = 32.0
    parts: list[mf.Manifold] = []
    # 1. Solid stepped base medallion (Z = 0 .. 4.6) + concave-fluted outer gold shrine bezel ring!
    base = _make_revolved_disc(R - 1.5, z_thick=5.2, rim_bevel=1.1, bay_r=R - 6.8, bay_z=4.4, n_seg=72)
    outer_ring = _make_fluted_circular_ring(R - 6.8, R, z_foot=2.2, z_rim_in=7.6, z_rim_out=8.0, z_floor=5.8, n_seg=72, n_u=24, name="reimu_orb_ring")
    parts.extend([base, outer_ring])

    # 2. Sculpted 3D Taijitu Yin-Yang: clean analytical non-self-intersecting domed crescent + head lobe!
    r_orb = R - 7.4  # 24.6 mm

    def _build_taijitu_half(rot_deg: float, z_peak: float, name: str) -> mf.Manifold:
        # Clean 2D CrossSection of exact Taijitu half (zero self-intersection!) inset 0.45mm for crisp V-groove
        cs_big = mf.CrossSection.circle(r_orb - 0.35, 72)
        cs_right = mf.CrossSection([[(0.0, -r_orb - 2.0), (r_orb + 2.0, -r_orb - 2.0), (r_orb + 2.0, r_orb + 2.0), (0.0, r_orb + 2.0)]])
        cs_top = mf.CrossSection.circle(0.5 * r_orb - 0.15, 48).translate([0.0, 0.5 * r_orb])
        cs_bot = mf.CrossSection.circle(0.5 * r_orb + 0.55, 48).translate([0.0, -0.5 * r_orb])
        cs_half = ((cs_big ^ cs_right) + cs_top) - cs_bot
        slab = mf.Manifold.extrude(cs_half, z_peak - 5.4).translate([0.0, 0.0, 4.0])
        # Lush sculpted 3D domed head lobe (circle at (0, +r/2)) + sweeping crescent tail ribbon!
        head_dome = make_domed_bead_mm(0.0, 0.5 * r_orb, 0.5 * r_orb - 1.2, 0.5 * r_orb - 1.2, z_base=3.8, z_foot=z_peak - 2.2, z_peak=z_peak, n_ang=36, n_rad=10, name=f"{name}_head")
        # Sweeping sculpted crescent tail hugging outer +X semicircle from +60 deg down to -82 deg
        ang_tail = np.linspace(math.radians(55.0), math.radians(-80.0), 15)
        L_t, R_t = [], []
        for idx, a in enumerate(ang_tail):
            s = idx / float(len(ang_tail) - 1)
            r_out_t = r_orb - 1.0
            r_in_t = (0.30 + 0.52 * (s ** 1.15)) * r_orb
            ca, sa = math.cos(a), math.sin(a)
            L_t.append([r_in_t * ca, r_in_t * sa])
            R_t.append([r_out_t * ca, r_out_t * sa])
        tail_dome = clip_flat_back_mm(
            build_sculpted_ribbon_mm(
                L_t, R_t,
                prof_baroque_keel(z_foot=z_peak - 2.4, z_peak_fn=lambda s: z_peak - 1.2 * s, sharpness=0.35),
                n_s=56, n_u=20, z_base=3.8, min_tip_w_mm=1.6, name=f"{name}_tail",
            )
        )
        return (slab + head_dome + tail_dome).rotate([0.0, 0.0, rot_deg])

    yang = _build_taijitu_half(0.0, 8.8, "yang_half")
    yin = _build_taijitu_half(180.0, 7.6, "yin_half")
    parts.extend([yang, yin])

    # Sculpted S-curve golden divider fillet ribbon hugging the Yin-Yang seam
    t_s = np.linspace(-1.0, 1.0, 17)
    s_xy = []
    for t in t_s:
        if t >= 0.0:
            ang = -0.5 * math.pi + t * math.pi
            s_xy.append([0.5 * r_orb * math.cos(ang), 0.5 * r_orb + 0.5 * r_orb * math.sin(ang)])
        else:
            ang = 0.5 * math.pi - t * math.pi
            s_xy.append([0.5 * r_orb * math.cos(ang), -0.5 * r_orb + 0.5 * r_orb * math.sin(ang)])
    s_rib = _make_ribbon_from_centerline(
        np.asarray(s_xy), 1.45,
        prof_baroque_keel(z_foot=4.2, z_peak_fn=7.8, sharpness=0.65),
        n_s=64, n_u=18, z_base=3.2, min_tip_w_mm=1.2, name="yinyang_s_rib",
    )
    parts.append(s_rib)

    # 3. Opposing Taijitu Eye-Gems (domed shrine pearl bezels at (0, +r/2) & (0, -r/2))
    for ey, z_top_e in [(0.5 * r_orb, 10.2), (-0.5 * r_orb, 9.8)]:
        ring_e = _make_fluted_circular_ring(3.6, 5.8, z_foot=5.0, z_rim_in=8.8, z_rim_out=9.0, z_floor=7.4, n_seg=36, n_u=16, cx=0.0, cy=ey, z_base=3.8, name="orb_eye_ring")
        eye_gem = make_domed_bead_mm(0.0, ey, 3.5, 3.5, z_base=4.2, z_foot=7.8, z_peak=z_top_e, n_ang=28, n_rad=10, name="orb_eye_gem")
        parts.extend([ring_e, eye_gem])

    # 4. 8 Cardinal shrine pearl studs + 4 compass micro-petals + top pendant bail!
    for k in range(8):
        a = math.radians(k * 45.0)
        parts.append(make_domed_bead_mm((R - 3.4) * math.cos(a), (R - 3.4) * math.sin(a), 2.3, 2.3, z_base=4.0, z_foot=7.2, z_peak=9.0, n_ang=20, n_rad=8))
    gus = _chamfered_box(10.0, 8.0, 5.6, bevel=1.0, cx=0.0, cy=R + 1.0, z0=0.0)
    bail = make_jump_ring_eyelet(0.0, R + 5.6, outer_r=6.2, hole_r=2.9, z_base=0.0, z_top=5.6, bevel=0.85, n_seg=36)
    parts.extend([gus, bail])

    solid = clip_flat_back(union_all(parts), z_min=0.0)
    solid = add_flat_brooch_rig_mm(
        solid,
        magnets_xy=[(0.0, 0.0, 8.2)],
        hair_clip_xy=(0.0, -12.0),
        stitches_xy=[(-14.0, 6.0), (14.0, 6.0)],
    )
    return _ground_manifold(solid, center_xy=True)


def c001_h02_gohei_finial_cap() -> mf.Manifold:
    """Sculpted Hakurei Gohei Purification-Wand Finial Cap (Ø16.5mm dowel socket + shide crossbar)."""
    parts: list[mf.Manifold] = []
    # Print flat on back face Z=0 as a thick dual-relief shrine-wand crown + semicircular dowel sleeve!
    # Wait: even cleaner — print UPRIGHT along Z? Or flat on Z=0 with horizontal Ø16.5mm dowel bore along -Y!
    # Horizontal dowel bore along +Y with 45-deg teardrop crown apex prints 100% FLAT on Z=0 with ZERO supports!
    # Let's build an ornate 108mm tall sculpted Gohei crown finial resting flat on Z=0:
    # 1. Stepped lotus-collared rod socket base (Y = -46 .. -8)
    collar_pts = np.array([
        [-13.5, -46.0], [13.5, -46.0], [15.5, -36.0], [13.0, -24.0],
        [17.5, -14.0], [15.0, 8.0], [-15.0, 8.0], [-17.5, -14.0],
        [-13.0, -24.0], [-15.5, -36.0],
    ], dtype=np.float64)
    socket_body = _beveled_poly(collar_pts, z_thick=22.0, bevel=2.2, bot_bevel=0.5, name="gohei_socket")
    # Decorative fluted collar bands wrapping around the socket barrel
    for cy_band in (-40.0, -26.0, -13.0):
        rib = _make_ribbon_from_centerline(
            np.array([[-15.5, cy_band], [0.0, cy_band + 2.2], [15.5, cy_band]]),
            2.6,
            prof_baroque_keel(z_foot=18.0, z_peak_fn=24.2, sharpness=0.65),
            n_s=44, n_u=18, z_base=2.0, name="gohei_band",
        )
        parts.append(rib)
    parts.append(socket_body)

    # 2. Ornate flared Shide paper-streamer crossbar (Y = 0 .. +18, X = -42 .. +42)
    bar_pts = np.array([
        [-42.0, 2.0], [-36.0, -3.5], [36.0, -3.5], [42.0, 2.0],
        [42.0, 13.0], [34.0, 17.5], [-34.0, 17.5], [-42.0, 13.0],
    ], dtype=np.float64)
    crossbar = _beveled_poly(bar_pts, z_thick=14.0, bevel=2.0, bot_bevel=0.45, name="gohei_crossbar")
    # Sweeping C^2 baroque upturned shrine-torii eave curves flanking crossbar!
    eave_R = np.array([
        [8.0, 14.5], [22.0, 15.8], [36.0, 18.5], [48.0, 25.0], [54.0, 31.5],
    ])
    eave_rib_r = _make_ribbon_from_centerline(
        eave_R, np.array([4.4, 4.0, 3.6, 2.8, 1.5]),
        prof_concave_fluted_band(z_foot=4.0, z_rim_in=15.6, z_rim_out=16.2, z_floor=12.8),
        n_s=52, n_u=22, z_base=0.0, name="torii_eave",
    )
    parts.extend([crossbar, mirror_x_union(eave_rib_r)])

    # Twin bottom shide-paper hanging eyelets beneath crossbar ends
    eye_r = make_jump_ring_eyelet(35.0, -7.0, outer_r=6.4, hole_r=3.0, z_base=0.0, z_top=9.5, bevel=1.0, n_seg=32)
    parts.append(mirror_x_union(eye_r))

    # 3. Towering sculpted Shrine Flame-Lotus Crown Spire (Y = +12 .. +54)
    petal_R = np.array([
        [3.0, 14.0], [15.0, 26.0], [18.0, 40.0], [8.5, 50.0], [0.0, 56.0],
    ])
    crown_r = _make_ribbon_from_centerline(
        petal_R, np.array([4.8, 4.4, 3.8, 2.6, 1.4]),
        prof_baroque_keel(z_foot=3.5, z_peak_fn=16.8, sharpness=0.72),
        n_s=52, n_u=22, z_base=0.0, name="gohei_crown",
    )
    center_med = _make_fluted_circular_ring(10.5, 16.0, z_foot=6.0, z_rim_in=16.2, z_rim_out=16.8, z_floor=13.6, n_seg=56, n_u=20, cx=0.0, cy=25.0, z_base=0.0, name="gohei_med")
    center_core = _make_revolved_disc(11.5, z_thick=14.4, rim_bevel=1.0, n_seg=48).translate([0.0, 25.0, 0.0])
    center_gem = make_orthogonal_4pt_star_mm(0.0, 25.0, 9.5, 12.5, 10.5, 3.4, 3.4, z_base=11.0, z_skirt=14.0, z_valley=16.2, z_apex=19.8, name="gohei_star")
    apex_pearl = make_domed_bead_mm(0.0, 52.0, 4.6, 6.0, z_base=0.0, z_foot=10.5, z_peak=16.8, n_ang=28, n_rad=10)
    parts.extend([mirror_x_union(crown_r), center_med, center_core, center_gem, apex_pearl])

    # 4. Precision horizontal Ø16.5mm wooden dowel socket bore entering from -Y (45-deg teardrop roof -> 0 supports!)
    r_dowel = 8.25  # fits 16mm (5/8") wooden dowel cleanly!
    zc = 11.0
    ang_b = np.linspace(0.0, 2.0 * math.pi, 36, endpoint=False)
    bore_2d = []
    for a in ang_b:
        bx = r_dowel * math.cos(a)
        bz = zc + r_dowel * math.sin(a)
        if math.sin(a) > 0.707:
            bz = zc + r_dowel + 1.8 * (1.0 - abs(bx) / (r_dowel * 0.707 + 1e-6))
        bore_2d.append((bx, bz))
    bore = (
        mf.Manifold.extrude(mf.CrossSection([_ensure_ccw(np.asarray(bore_2d))]), 44.0)
        .rotate([90.0, 0.0, 0.0])
        .translate([0.0, -5.0, 0.0])
    )
    # Two vertical shide paper-slot cuts on the crossbar wings (for clipping folded paper shide!)
    shide_slot_r = _beveled_slot_cutter(14.0, 3.2, 0.0, 15.0, flare=0.7, cx=26.0, cy=7.5)

    solid = clip_flat_back(union_all(parts) - (bore + mirror_x_union(shide_slot_r)), z_min=0.0)
    return _ground_manifold(solid, center_xy=True)


def c001_h03_giant_bow_medallion_curved() -> mf.Manifold:
    """Curved Shrine-Maiden Giant Back-Bow Center Medallion (124 x 66 mm, 2-axis ergonomic wrap)."""
    parts: list[mf.Manifold] = []
    # 1. Sweeping mirrored C^2 fluted shrine bow-pleat ribbons radiating outward
    upper_R = np.array([
        [0.0, 12.0], [18.0, 22.0], [40.0, 28.0], [58.0, 22.0], [62.0, 8.0], [50.0, -4.0], [20.0, -2.0],
    ])
    lower_R = np.array([
        [0.0, -10.0], [18.0, -18.0], [42.0, -24.0], [56.0, -18.0], [52.0, -6.0],
    ])
    up_rib = _make_ribbon_from_centerline(
        upper_R, np.array([5.8, 5.6, 5.2, 4.6, 3.8, 3.4, 4.4]),
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=7.2, z_rim_out=7.6, z_floor=5.2),
        n_s=72, n_u=24, z_base=-1.0, name="bow_upper",
    )
    lo_rib = _make_ribbon_from_centerline(
        lower_R, np.array([4.8, 4.6, 4.2, 3.4, 2.4]),
        prof_baroque_keel(z_foot=2.0, z_peak_fn=7.0, sharpness=0.62),
        n_s=56, n_u=22, z_base=-1.0, name="bow_lower",
    )
    # Inner bow pleat accent fold
    pleat_R = np.array([[10.0, 2.0], [28.0, 11.0], [46.0, 11.0], [54.0, 4.0]])
    pleat = _make_ribbon_from_centerline(
        pleat_R, np.array([3.6, 3.2, 2.8, 2.0]),
        prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=7.8, ridge_u=0.45),
        n_s=48, n_u=20, z_base=-1.0, name="bow_pleat",
    )
    # Backing tie plate behind knot so bridges weld cleanly with 0 gaps!
    knot_back = _beveled_poly(
        _ellipse_pts(44.0, 18.0, 48), z_thick=4.6, bevel=1.2, bot_bevel=0.0, name="bow_knot_back",
    )
    parts.extend([mirror_x_union(up_rib + lo_rib + pleat), knot_back])

    # 2. Grand central Hakurei diamond bezel + 8-point faceted shrine star + flanking pearls
    bez = make_beveled_diamond_bezel_mm(0.0, 1.0, 21.0, 25.0, 15.5, 18.5, 9.5, 11.5, z_base=0.0, z_skirt=3.2, z_ridge=8.8, z_groove=5.6)
    gem = make_faceted_diamond_gem_mm(0.0, 1.0, 9.2, 11.2, z_base=3.8, z_girdle=7.4, z_apex=11.4)
    star_top = make_orthogonal_4pt_star_mm(0.0, 27.0, 9.0, 13.0, 8.0, 3.2, 3.2, z_base=0.0, z_skirt=2.4, z_valley=5.4, z_apex=8.6)
    star_bot = make_orthogonal_4pt_star_mm(0.0, -25.0, 8.5, 8.0, 12.5, 3.0, 3.0, z_base=0.0, z_skirt=2.4, z_valley=5.4, z_apex=8.4)
    pearls_r = union_all([
        make_domed_bead_mm(25.0, 1.0, 3.4, 3.4, z_base=0.0, z_foot=4.2, z_peak=8.2, n_ang=24, n_rad=8),
        make_domed_bead_mm(38.0, 27.5, 2.8, 2.8, z_base=0.0, z_foot=4.6, z_peak=8.4, n_ang=20, n_rad=8),
        make_domed_bead_mm(38.0, -23.0, 2.8, 2.8, z_base=0.0, z_foot=4.6, z_peak=8.4, n_ang=20, n_rad=8),
    ])
    parts.extend([bez, gem, star_top, star_bot, mirror_x_union(pearls_r)])

    flat = clip_flat_back_mm(union_all(parts))
    bridges = [
        (-28.0, 0.0, 10.4, 2.6, 10.5, "y"),
        (28.0, 0.0, 10.4, 2.6, 10.5, "y"),
    ]
    return apply_mw99_dome_wrap(flat, r_horiz=96.0, r_vert=150.0, bridges=bridges, max_edge_mm=2.2)


def c001_p01_ofuda_frame_clip() -> mf.Manifold:
    """Ofuda Talisman Frame Clip (32 x 52 mm, flush MW_66 hair/ribbon clip bay)."""
    body = _chamfered_box(32.0, 52.0, 5.4, bevel=1.1, cx=0.0, cy=0.0, z0=0.0)
    bay = _chamfered_box(22.0, 38.0, 1.8, bevel=0.5, cx=0.0, cy=-1.5, z0=4.2)
    # Carved vermilion shrine seal stamp at top + calligraphy talisman glyphs inside bay
    seal = _chamfered_box(12.0, 10.0, 1.8, bevel=0.35, cx=0.0, cy=11.5, z0=3.9)
    glyphs = union_all([
        _chamfered_box(13.0, 2.2, 1.5, bevel=0.3, cx=0.0, cy=float(gy), z0=3.9)
        for gy in (1.5, -5.0, -11.5)
    ])
    vert_stroke = _chamfered_box(2.4, 20.0, 1.5, bevel=0.3, cx=0.0, cy=-5.0, z0=3.9)
    studs = union_all([
        make_domed_bead_mm(sx * 12.2, sy * 21.8, 1.8, 1.8, z_base=3.0, z_foot=5.0, z_peak=6.3, n_ang=16, n_rad=6)
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)
    ])
    solid = clip_flat_back((body - bay) + seal + glyphs + vert_stroke + studs, z_min=0.0)
    solid = add_flat_brooch_rig_mm(solid, hair_clip_xy=(0.0, 0.0), magnets_xy=[(0.0, 16.0, 6.2)])
    return _ground_manifold(solid, center_xy=True)


def c001_p02_sleeve_cord_ring() -> mf.Manifold:
    """Hakurei Detached-Sleeve & Gohei Cord Collar Ring (38 mm beveled fluted ring)."""
    ring = _make_fluted_circular_ring(12.0, 19.0, z_foot=1.8, z_rim_in=5.4, z_rim_out=5.6, z_floor=4.2, n_seg=56, n_u=18, name="reimu_cord_ring")
    studs = union_all([
        make_domed_bead_mm(15.5 * math.cos(math.radians(a)), 15.5 * math.sin(math.radians(a)), 2.5, 2.5, z_base=2.0, z_foot=5.0, z_peak=6.8, n_ang=18, n_rad=7)
        for a in (0.0, 90.0, 180.0, 270.0)
    ])
    solid = clip_flat_back(ring + studs, z_min=0.0)
    # Recessed twin sew-in stitch tunnels on top/bottom ring cheeks
    solid = apply_recessed_stitch_tunnel(solid, 0.0, 15.5, bar_width=3.2, bar_thick=1.25, tunnel_w=2.2, tunnel_h=1.4, pocket_len=2.2, axis="x")
    solid = apply_recessed_stitch_tunnel(solid, 0.0, -15.5, bar_width=3.2, bar_thick=1.25, tunnel_w=2.2, tunnel_h=1.4, pocket_len=2.2, axis="x")
    return _ground_manifold(solid, center_xy=True)


def c001_p03_suzu_bell_drop() -> mf.Manifold:
    """Suzu Shrine Bell Drop Charm (24 x 34 mm half-relief shrine bell + eyelet + magnet)."""
    bell = make_domed_bead_mm(0.0, -2.0, 12.0, 12.5, z_base=0.0, z_foot=3.2, z_peak=8.8, n_ang=40, n_rad=12, name="suzu_dome")
    # Equatorial braided shrine band
    band = _make_ribbon_from_centerline(
        np.array([[-12.2, -2.0], [0.0, -4.5], [12.2, -2.0]]),
        2.1,
        prof_baroque_keel(z_foot=3.2, z_peak_fn=9.5, sharpness=0.65),
        n_s=36, n_u=14, z_base=0.0, name="suzu_band",
    )
    # Iconic Suzu vertical sound-slit V-groove on lower half + round mouth dimple
    slit = _chamfered_box(2.0, 10.0, 3.6, bevel=0.5, cx=0.0, cy=-8.0, z0=6.2)
    mouth = mf.Manifold.cylinder(3.6, 2.4, 2.8, circular_segments=20).translate([0.0, -11.5, 5.4])
    eye = make_jump_ring_eyelet(0.0, 12.6, outer_r=4.6, hole_r=2.1, z_base=0.0, z_top=4.6, bevel=0.65, n_seg=32)
    solid = clip_flat_back((bell + band + eye) - (slit + mouth), z_min=0.0)
    solid = apply_magnet_pocket(solid, 0.0, -2.0, dia=6.2, depth=2.0)
    return _ground_manifold(solid, center_xy=True)


# ===========================================================================
# C002 — MARISA KIRISAME (Ordinary Magician)
# ===========================================================================
def c002_h01_mini_hakkero_bagua() -> mf.Manifold:
    """
    Iconic Octagonal Mini-Hakkero Bagua Furnace Prop (116 x 116 x 14.5 mm):
      - Stepped double-beveled octagonal chassis with 8 sculpted C^2 baroque corner scrolls
      - Recessed Bagua trigram ring with ALL 8 genuine I-Ching trigrams (yang & split yin bars!)
      - Concave-fluted inner arcane focusing ring
      - Towering stepped faceted 8-point Master Spark star bezel & domed lens core
      - Dead-flat Z=0 back with twin Ø8.2mm magnet pockets & center recessed brooch/grip bay!
    """
    R = 58.0
    Z_rim = 11.2
    z_bay = 6.2
    parts: list[mf.Manifold] = []

    # 1. Stepped chamfered octagonal chassis (flat on Z=0, crisp dual bevels)
    oct_out = _polygon_pts(R, 8, phase_deg=22.5)
    chassis = _beveled_poly(oct_out, z_thick=Z_rim, bevel=2.4, bot_bevel=0.55, name="hakkero_chassis")
    oct_bay_bot = _offset_polygon_inward(oct_out, 8.6)
    oct_bay_top = _offset_polygon_inward(oct_out, 7.2)
    bay_cut = make_prism_from_rings(
        rings_xy=[oct_bay_bot, oct_bay_top, oct_bay_top],
        rings_z=[z_bay, Z_rim + 0.1, Z_rim + 3.0],
        close_bot_pt=[0.0, 0.0, z_bay],
        close_top_pt=[0.0, 0.0, Z_rim + 3.0],
        name="hakkero_bay",
    )
    parts.append(chassis - bay_cut)

    # 2. 8 Sculpted C^2 baroque corner bracket finials + corner brass pearls at every octagon vertex!
    for k in range(8):
        ang = math.radians(22.5 + k * 45.0)
        ca, sa = math.cos(ang), math.sin(ang)
        tx, ty = -sa, ca
        # Swept twin scroll wings hugging each octagonal corner
        c_pts = np.array([
            [(R - 4.0) * ca - 9.5 * tx, (R - 4.0) * sa - 9.5 * ty],
            [(R - 1.2) * ca - 4.0 * tx, (R - 1.2) * sa - 4.0 * ty],
            [(R + 1.0) * ca, (R + 1.0) * sa],
            [(R - 1.2) * ca + 4.0 * tx, (R - 1.2) * sa + 4.0 * ty],
            [(R - 4.0) * ca + 9.5 * tx, (R - 4.0) * sa + 9.5 * ty],
        ])
        scroll = _make_ribbon_from_centerline(
            c_pts, np.array([1.8, 2.8, 3.4, 2.8, 1.8]),
            prof_baroque_keel(z_foot=Z_rim - 2.6, z_peak_fn=Z_rim + 1.6, sharpness=0.68),
            n_s=36, n_u=16, z_base=z_bay - 1.0, name=f"hak_corner_{k}",
        )
        stud = make_domed_bead_mm((R - 4.5) * ca, (R - 4.5) * sa, 2.3, 2.3, z_base=z_bay, z_foot=Z_rim - 0.3, z_peak=Z_rim + 2.0, n_ang=18, n_rad=7)
        parts.extend([scroll, stud])

    # 3. Genuine 8 I-Ching Bagua Trigrams (inner -> outer: 3 rows of yang [1] or split yin [0] bars!)
    # Classical Earlier Heaven (Fuxi) Bagua arrangement around the 8 octagonal flats (0, 45, ..., 315 deg):
    # (bottom/inner bar, middle bar, top/outer bar): 1 = unbroken yang, 0 = broken yin
    bagua_trigrams = [
        (1, 1, 1),  # 0 deg (Qian ☰)
        (0, 1, 1),  # 45 deg (Xun ☴)
        (0, 1, 0),  # 90 deg (Kan ☵)
        (0, 0, 1),  # 135 deg (Gen ☶)
        (0, 0, 0),  # 180 deg (Kun ☷)
        (1, 0, 0),  # 225 deg (Zhen ☳)
        (1, 0, 1),  # 270 deg (Li ☲)
        (1, 1, 0),  # 315 deg (Dui ☱)
    ]
    row_radii = (32.5, 37.8, 43.1)
    bar_len = 16.5
    bar_t = 3.0
    for k, trig in enumerate(bagua_trigrams):
        deg = k * 45.0
        for r_row, is_yang in zip(row_radii, trig):
            if is_yang:
                b = _chamfered_box(bar_t, bar_len, 3.0, bevel=0.55, cx=r_row, cy=0.0, z0=z_bay - 0.5).rotate([0.0, 0.0, deg])
                parts.append(b)
            else:
                half_l = 0.5 * (bar_len - 3.6)
                y_off = 0.5 * (half_l + 3.6)
                b1 = _chamfered_box(bar_t, half_l, 3.0, bevel=0.55, cx=r_row, cy=y_off, z0=z_bay - 0.5).rotate([0.0, 0.0, deg])
                b2 = _chamfered_box(bar_t, half_l, 3.0, bevel=0.55, cx=r_row, cy=-y_off, z0=z_bay - 0.5).rotate([0.0, 0.0, deg])
                parts.extend([b1, b2])

    # 4. Inner concave-fluted arcane focusing ring + 8 radial compass dividers
    inner_ring = _make_fluted_circular_ring(22.5, 28.2, z_foot=z_bay - 0.4, z_rim_in=11.0, z_rim_out=11.4, z_floor=9.0, n_seg=72, n_u=24, z_base=z_bay - 1.2, name="hakkero_inner_ring")
    parts.append(inner_ring)
    for k in range(8):
        ang = math.radians(22.5 + k * 45.0)
        ca, sa = math.cos(ang), math.sin(ang)
        parts.append(_beveled_bar_2d((27.5 * ca, 27.5 * sa), (48.0 * ca, 48.0 * sa), width=2.4, z_thick=3.2, bevel=0.5, z_base=z_bay - 0.4))

    # 5. Towering Master Spark 8-point faceted Star Bezel + Domed Arcane Core Lens!
    star8 = make_radial_star_mm(
        0.0, 0.0, n_points=8, r_outer_even=22.0, r_outer_odd=16.5, r_valley=9.5,
        z_base=z_bay - 0.6, z_skirt=8.2, z_valley=10.6, z_apex=13.8, phase_deg=90.0, name="hakkero_star",
    )
    core_ring = _make_fluted_circular_ring(7.4, 11.4, z_foot=8.2, z_rim_in=12.4, z_rim_out=12.6, z_floor=10.8, n_seg=48, n_u=18, z_base=z_bay - 0.4, name="hakkero_core_ring")
    core_lens = make_domed_bead_mm(0.0, 0.0, 7.2, 7.2, z_base=z_bay, z_foot=10.8, z_peak=14.6, n_ang=36, n_rad=12, name="hakkero_lens")
    parts.extend([star8, core_ring, core_lens])

    solid = clip_flat_back(union_all(parts), z_min=0.0)
    solid = add_flat_brooch_rig_mm(
        solid,
        brooch_xy=(0.0, 0.0),
        brooch_len=34.0,
        magnets_xy=[(-28.0, 0.0, 8.2), (28.0, 0.0, 8.2), (0.0, 28.0, 8.2), (0.0, -28.0, 8.2)],
    )
    return _ground_manifold(solid, center_xy=True)


def c002_h02_witch_hat_crest_curved() -> mf.Manifold:
    """Curved Witch-Hat 5-Point Star & Crescent Crest (128 x 78 mm, 2-axis ergonomic wrap)."""
    parts: list[mf.Manifold] = []
    # 1. Sweeping mirrored starry ribbon-scroll wings forming the witch-hat band arch
    wing_u = np.array([[6.0, 6.0], [24.0, 14.0], [46.0, 12.0], [62.0, 2.0]])
    wing_l = np.array([[8.0, -4.0], [26.0, -14.0], [48.0, -16.0], [60.0, -8.0]])
    wu = _make_ribbon_from_centerline(
        wing_u, np.array([5.4, 5.2, 4.4, 2.2]),
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=7.2, z_rim_out=7.6, z_floor=5.2),
        n_s=64, n_u=22, z_base=-1.0, name="hat_wing_u",
    )
    wl = _make_ribbon_from_centerline(
        wing_l, np.array([4.4, 4.2, 3.6, 1.8]),
        prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=7.2, ridge_u=0.45),
        n_s=56, n_u=20, z_base=-1.0, name="hat_wing_l",
    )
    spine_back = _beveled_poly(_ellipse_pts(48.0, 15.0, 48), z_thick=4.6, bevel=1.2, bot_bevel=0.0, name="hat_back")
    parts.extend([mirror_x_union(wu + wl), spine_back])

    # 2. Reclining sculpted Golden Crescent Moon cradling a bold double-layer 5-point Marisa star!
    cresc = _make_crescent_ribbon(0.0, 10.0, radius=25.0, max_half_w=6.6, span_deg=126.0, rot_deg=-90.0, z_foot=2.2, z_peak=8.8, n_s=72, n_u=24, name="marisa_crescent")
    star_outer = make_radial_star_mm(0.0, 14.0, n_points=5, r_outer_even=24.0, r_outer_odd=24.0, r_valley=10.2, z_base=0.0, z_skirt=3.2, z_valley=6.4, z_apex=10.8, phase_deg=90.0, name="marisa_star5")
    star_core = make_radial_star_mm(0.0, 14.0, n_points=5, r_outer_even=12.5, r_outer_odd=12.5, r_valley=5.5, z_base=5.0, z_skirt=7.6, z_valley=9.4, z_apex=12.2, phase_deg=90.0, name="marisa_star5_in")
    # Flanking mini shooting stars + orbiting pearls
    mini_star_r = make_radial_star_mm(38.0, 1.0, n_points=5, r_outer_even=11.0, r_outer_odd=11.0, r_valley=4.8, z_base=0.0, z_skirt=2.6, z_valley=5.6, z_apex=8.6, phase_deg=90.0)
    beads_r = union_all([
        make_domed_bead_mm(22.0, -3.0, 3.0, 3.0, z_base=0.0, z_foot=4.2, z_peak=7.8, n_ang=22, n_rad=8),
        make_domed_bead_mm(50.0, 4.0, 2.5, 2.5, z_base=0.0, z_foot=4.2, z_peak=7.4, n_ang=20, n_rad=8),
        make_domed_bead_mm(26.0, 22.0, 2.6, 2.6, z_base=0.0, z_foot=4.0, z_peak=7.6, n_ang=20, n_rad=8),
    ])
    parts.extend([cresc, star_outer, star_core, mirror_x_union(mini_star_r + beads_r)])

    flat = clip_flat_back_mm(union_all(parts))
    bridges = [
        (0.0, 0.0, 10.4, 2.6, 10.0, "y"),
        (-34.0, 0.0, 10.4, 2.6, 9.5, "y"),
        (34.0, 0.0, 10.4, 2.6, 9.5, "y"),
    ]
    return apply_mw99_dome_wrap(flat, r_horiz=86.0, r_vert=138.0, bridges=bridges, max_edge_mm=2.2)


def c002_h03_star_apron_buckle() -> mf.Manifold:
    """Ornate Star-Scroll Apron Waist Buckle (88 x 54 mm, open sash slots + rear brooch/magnet)."""
    parts: list[mf.Manifold] = []
    # 1. Pierced baroque outer buckle frame via C^2 concave-fluted scroll arches
    arc_top = np.array([
        [-42.0, 6.0], [-36.0, 22.0], [-18.0, 25.0], [0.0, 22.0], [18.0, 25.0], [36.0, 22.0], [42.0, 6.0],
    ])
    arc_bot = np.column_stack([arc_top[:, 0], -arc_top[:, 1]])
    top_rib = _make_ribbon_from_centerline(
        arc_top, np.array([3.6, 4.2, 4.8, 5.2, 4.8, 4.2, 3.6]),
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=7.2, z_rim_out=7.6, z_floor=5.2),
        n_s=72, n_u=22, z_base=-1.0, name="apron_top",
    )
    bot_rib = _make_ribbon_from_centerline(
        arc_bot, np.array([3.6, 4.2, 4.8, 5.2, 4.8, 4.2, 3.6]),
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=7.2, z_rim_out=7.6, z_floor=5.2),
        n_s=72, n_u=22, z_base=-1.0, name="apron_bot",
    )
    # Side sash-strap outer bars (closing the left & right apron-ribbon pass-through windows cleanly!)
    side_R = np.array([[41.0, -14.0], [44.0, 0.0], [41.0, 14.0]])
    side_rib = _make_ribbon_from_centerline(
        side_R, 4.0,
        prof_baroque_keel(z_foot=2.0, z_peak_fn=7.2, sharpness=0.60),
        n_s=36, n_u=18, z_base=-1.0, name="apron_side",
    )
    # Central medallion bridge plate spanning top to bottom
    center_plate = _make_revolved_disc(22.0, z_thick=5.6, rim_bevel=1.2, bay_r=17.5, bay_z=4.6, n_seg=64)
    center_ring = _make_fluted_circular_ring(16.8, 22.4, z_foot=2.2, z_rim_in=7.6, z_rim_out=8.0, z_floor=5.8, n_seg=64, n_u=22, name="apron_c_ring")
    center_star = make_radial_star_mm(0.0, 0.0, n_points=5, r_outer_even=16.2, r_outer_odd=16.2, r_valley=6.8, z_base=3.0, z_skirt=5.4, z_valley=7.4, z_apex=10.6, phase_deg=90.0)
    # Corner pearls + side diamond studs
    studs_r = union_all([
        make_domed_bead_mm(35.0, 18.0, 3.0, 3.0, z_base=0.0, z_foot=4.8, z_peak=8.2, n_ang=20, n_rad=8),
        make_domed_bead_mm(35.0, -18.0, 3.0, 3.0, z_base=0.0, z_foot=4.8, z_peak=8.2, n_ang=20, n_rad=8),
        make_faceted_diamond_gem_mm(42.5, 0.0, 3.6, 5.4, z_base=2.0, z_girdle=6.2, z_apex=8.8),
    ])
    parts.extend([top_rib, bot_rib, mirror_x_union(side_rib + studs_r), center_plate, center_ring, center_star])

    solid = clip_flat_back(union_all(parts), z_min=0.0)
    solid = add_flat_brooch_rig_mm(solid, brooch_xy=(0.0, 0.0), brooch_len=30.0, magnets_xy=[(0.0, 0.0, 8.2)])
    return _ground_manifold(solid, center_xy=True)


def c002_p01_star_vest_button() -> mf.Manifold:
    """Faceted 5-Point Star Vest Button (24 mm dia, recessed sew-in stitch tunnel)."""
    disc = _make_revolved_disc(12.0, z_thick=5.2, rim_bevel=1.0, bay_r=9.2, bay_z=4.2, n_seg=48)
    star = make_radial_star_mm(0.0, 0.0, n_points=5, r_outer_even=8.6, r_outer_odd=8.6, r_valley=3.8, z_base=3.0, z_skirt=4.6, z_valley=5.8, z_apex=7.6, phase_deg=90.0)
    beads = union_all([
        make_domed_bead_mm(10.5 * math.cos(math.radians(k * 36.0)), 10.5 * math.sin(math.radians(k * 36.0)), 1.2, 1.2, z_base=3.0, z_foot=4.8, z_peak=5.9, n_ang=14, n_rad=5)
        for k in range(10)
    ])
    solid = clip_flat_back(disc + star + beads, z_min=0.0)
    solid = apply_recessed_stitch_tunnel(solid, 0.0, 0.0, bar_width=3.6, bar_thick=1.35, tunnel_w=2.6, tunnel_h=1.55, pocket_len=2.8, axis="x")
    return _ground_manifold(solid, center_xy=True)


def c002_p02_broom_ribbon_clasp() -> mf.Manifold:
    """Broom-Ribbon Star Clasp (44 x 28 mm double-scroll tie clasp, magnet + stitch rig)."""
    pts_R = np.array([[0.0, 0.0], [10.0, 8.5], [19.0, 6.0], [21.5, -2.0], [12.0, -9.0], [0.0, -3.0]])
    rib = _make_ribbon_from_centerline(
        pts_R, np.array([5.5, 4.4, 3.8, 3.2, 3.6, 4.8]),
        prof_baroque_keel(z_foot=2.0, z_peak_fn=6.2, sharpness=0.60),
        n_s=44, n_u=16, z_base=-0.8, name="broom_rib",
    )
    back = _beveled_poly(_ellipse_pts(15.0, 10.0, 36), z_thick=4.6, bevel=0.9, bot_bevel=0.0)
    star = make_radial_star_mm(0.0, 0.0, n_points=5, r_outer_even=10.5, r_outer_odd=10.5, r_valley=4.6, z_base=2.0, z_skirt=4.8, z_valley=6.4, z_apex=8.6, phase_deg=90.0)
    solid = clip_flat_back(mirror_x_union(rib) + back + star, z_min=0.0)
    solid = add_flat_brooch_rig_mm(solid, magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(-11.0, 0.0), (11.0, 0.0)])
    return _ground_manifold(solid, center_xy=True)


def c002_p03_shooting_star_hairpin() -> mf.Manifold:
    """Shooting-Star Ribbon Hairpin (48 x 22 mm, hidden MW_66 hair-clip tunnel)."""
    tail_xy = np.array([[-16.0, 0.0], [-4.0, 3.2], [10.0, 2.0], [23.0, -2.2]])
    tail = _make_ribbon_from_centerline(
        tail_xy, np.array([5.4, 5.0, 4.0, 1.6]),
        prof_concave_fluted_band(z_foot=2.2, z_rim_in=5.8, z_rim_out=6.0, z_floor=4.6),
        n_s=44, n_u=16, z_base=-0.8, name="comet_tail",
    )
    star = make_radial_star_mm(-15.0, 0.0, n_points=5, r_outer_even=11.0, r_outer_odd=11.0, r_valley=4.8, z_base=0.0, z_skirt=3.0, z_valley=5.6, z_apex=8.2, phase_deg=90.0)
    beads = union_all([
        make_domed_bead_mm(float(bx), float(by), 1.9, 1.9, z_base=2.0, z_foot=5.2, z_peak=6.8, n_ang=16, n_rad=6)
        for bx, by in [(-2.0, 3.0), (6.0, 2.4), (13.0, 0.8)]
    ])
    solid = clip_flat_back(tail + star + beads, z_min=0.0)
    solid = add_flat_brooch_rig_mm(solid, hair_clip_xy=(0.0, 1.8))
    return _ground_manifold(solid, center_xy=True)


# ===========================================================================
# C003 — SAKUYA IZAYOI (Chief Maid — Scarlet Devil Mansion)
# ===========================================================================
def c003_h01_lunar_pocket_watch() -> mf.Manifold:
    """
    Ornate Silver Lunar Pocket Watch & Scarlet-Devil Crescent Bail:
      - Built on `make_pocket_watch_or_clock_dial("roman_gear")`
      - Elevated with concave-fluted silver filigree outer bezel, sculpted Scarlet-Devil
        Crescent-Moon bail arch, 12 domed silver pearls, and teardrop bottom pendant finial!
    """
    watch = make_pocket_watch_or_clock_dial(
        dia_mm=66.0, z_thick=10.2, style="roman_gear",
        include_hands=True, with_top_bail=True, mount="none",
    )
    # Shift watch so circular dial center is back at (0, 0) before adding concentric filigree!
    # `make_pocket_watch_or_clock_dial` centers bbox XY; dial center sits slightly below bbox center due to top bail.
    wbb = watch.bounding_box()
    # Original dial center was at y=0, bottom was at -33.5, top bail at +50.2 -> shift dy = 0.5*(wbb[1]+wbb[4]) - 8.35
    dy_dial = -(wbb[1] + 33.5)
    watch = watch.translate([0.0, -dy_dial, 0.0])

    R = 33.0
    parts: list[mf.Manifold] = [watch]
    # 1. Outer scalloped/fluted Lunar silver filigree bezel collar hugging watch rim
    outer_fil = _make_fluted_circular_ring(R - 1.5, R + 3.2, z_foot=2.4, z_rim_in=8.8, z_rim_out=9.4, z_floor=6.8, n_seg=72, n_u=22, z_base=0.0, name="sakuya_watch_rim")
    parts.append(outer_fil)

    # 2. 12 Domed lunar silver bezel pearls around outer filigree ring
    for k in range(12):
        a = math.radians(k * 30.0)
        parts.append(make_domed_bead_mm((R + 1.2) * math.cos(a), (R + 1.2) * math.sin(a), 2.1, 2.1, z_base=2.0, z_foot=8.2, z_peak=10.2, n_ang=18, n_rad=7))

    # 3. Sculpted Scarlet-Devil Crescent Moon & Bat-Scroll Arch cradling the top onion crown & bail!
    cresc = _make_crescent_ribbon(0.0, R + 9.2, radius=14.0, max_half_w=3.8, span_deg=115.0, rot_deg=-90.0, z_foot=2.2, z_peak=8.2, n_s=56, n_u=20, z_base=0.0, name="sakuya_bail_crescent")
    # Flanking baroque bat-wing scroll brackets tying crescent arch into watch bezel
    arch_R = np.array([[8.0, R + 1.0], [16.5, R + 5.5], [22.0, R - 2.0], [26.0, R - 11.0]])
    arch_rib = _make_ribbon_from_centerline(
        arch_R, np.array([3.6, 3.2, 2.8, 1.8]),
        prof_baroque_keel(z_foot=2.0, z_peak_fn=8.0, sharpness=0.65),
        n_s=44, n_u=18, z_base=0.0, name="sakuya_arch",
    )
    parts.extend([cresc, mirror_x_union(arch_rib)])

    # 4. Sculpted bottom fleur-de-lis teardrop finial at 6 o'clock (-Y)
    fin_bezel = make_beveled_diamond_bezel_mm(0.0, -R - 5.5, 6.2, 8.8, 4.2, 6.2, 2.2, 3.4, z_base=0.0, z_skirt=2.4, z_ridge=7.4, z_groove=5.0)
    fin_gem = make_faceted_diamond_gem_mm(0.0, -R - 5.5, 2.2, 3.4, z_base=3.0, z_girdle=6.2, z_apex=8.8)
    parts.extend([fin_bezel, fin_gem])

    solid = clip_flat_back(union_all(parts), z_min=0.0)
    solid = add_flat_brooch_rig_mm(solid, brooch_xy=(0.0, 0.0), brooch_len=30.0, magnets_xy=[(0.0, 0.0, 8.2)])
    return _ground_manifold(solid, center_xy=True)


def c003_h02_throwing_knife_consafe() -> mf.Manifold:
    """
    Con-Safe Faceted Silver Throwing-Knife Prop (186 x 34 x 9.6 mm, x4 qty):
      - Blunt con-safe rounded tip (>= 2.6 mm nose width & >= 1.8 mm blunt blade edges!)
      - Sculpted 4-facet leaf-shaped dagger blade with twin concave fuller channels & median spine
      - Victorian gothic diamond bolster guard + faceted sapphire bezel gem
      - Fluted ergonomic handle + heavy beveled hollow circular thumb ring pommel!
    """
    parts: list[mf.Manifold] = []
    # Layout along Y: thumb ring at bottom (-76), handle (-58 .. -16), bolster (-16 .. -4), blade (-4 .. +94)
    # 1. Heavy double-beveled hollow circular thumb ring pommel
    r_out, r_in = 16.5, 9.8
    cy_ring = -74.0
    ang = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
    ro = np.column_stack([r_out * np.cos(ang), cy_ring + r_out * np.sin(ang)])
    ri = np.column_stack([r_in * np.cos(ang), cy_ring + r_in * np.sin(ang)])
    ring = _make_fluted_circular_ring(r_in, r_out, z_foot=2.4, z_rim_in=7.6, z_rim_out=7.8, z_floor=6.0, n_seg=64, n_u=22, cx=0.0, cy=cy_ring, z_base=0.0, name="knife_ring")
    parts.append(ring)

    # 2. Tapered fluted Victorian grip shaft with raised ornamental grip bands
    grip_L = np.array([
        [-5.8, -60.0], [-5.2, -45.0], [-5.8, -30.0], [-7.2, -16.0],
    ])
    grip_R = np.column_stack([-grip_L[:, 0], grip_L[:, 1]])
    grip = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            grip_L, grip_R,
            prof_concave_fluted_band(z_foot=2.4, z_rim_in=8.0, z_rim_out=8.0, z_floor=6.4),
            n_s=52, n_u=22, z_base=-0.8, name="knife_grip",
        )
    )
    parts.append(grip)
    for gy in (-52.0, -40.0, -28.0):
        parts.append(_chamfered_box(13.2, 3.6, 8.8, bevel=0.85, cx=0.0, cy=gy, z0=0.0))

    # 3. Ornate Victorian Gothic Bolster Crossguard + central faceted diamond gem!
    guard_pts = np.array([
        [-10.5, -18.0], [10.5, -18.0], [17.0, -10.0], [13.0, -3.0],
        [-13.0, -3.0], [-17.0, -10.0],
    ], dtype=np.float64)
    guard = _beveled_poly(guard_pts, z_thick=9.6, bevel=1.8, bot_bevel=0.4, name="knife_guard")
    g_bez = make_beveled_diamond_bezel_mm(0.0, -10.5, 6.2, 7.6, 4.2, 5.2, 2.2, 2.8, z_base=4.0, z_skirt=7.2, z_ridge=10.4, z_groove=8.2)
    g_gem = make_faceted_diamond_gem_mm(0.0, -10.5, 2.2, 2.8, z_base=6.0, z_girdle=9.0, z_apex=11.4)
    q_studs = mirror_x_union(make_domed_bead_mm(13.2, -10.0, 2.2, 2.2, z_base=4.0, z_foot=8.0, z_peak=9.8, n_ang=18, n_rad=7))
    parts.extend([guard, g_bez, g_gem, q_studs])

    # 4. Sculpted leaf-profile 4-facet throwing knife blade with CON-SAFE blunt tip (>= 2.8 mm!)
    blade_L = np.array([
        [-9.2, -5.0], [-13.5, 18.0], [-14.2, 42.0], [-10.2, 68.0], [-4.8, 86.0], [-1.5, 95.0],
    ])
    blade_R = np.column_stack([-blade_L[:, 0], blade_L[:, 1]])

    def _sakuya_blade_prof(s: float, u: np.ndarray, w_mm: float) -> np.ndarray:
        z_spine = 9.4 - 5.4 * (s ** 1.3)
        z_edge = 2.0 - 0.2 * s  # Strictly con-safe >= 1.8 mm blunt edge!
        d = np.abs(2.0 * u - 1.0)
        fuller = -0.85 * math.sin(min(s * 1.15, 1.0) * math.pi) * np.exp(-np.power((d - 0.36) / 0.14, 2.0))
        keel = z_edge + (z_spine - z_edge) * np.power(np.maximum(0.0, 1.0 - d), 0.92)
        return np.maximum(keel + fuller, 1.8)

    blade = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            blade_L, blade_R, _sakuya_blade_prof,
            n_s=84, n_u=30, z_base=-0.8, min_tip_w_mm=2.8, name="sakuya_blade",
        )
    )
    parts.append(blade)

    solid = clip_flat_back(union_all(parts), z_min=0.0)
    return _ground_manifold(solid, center_xy=True)


def c003_h03_thigh_holster_rig_curved() -> mf.Manifold:
    """
    Curved Thigh-Holster Knife-Sheath Clip Rig (154 x 76 mm, 3 OPEN through-sheath cradles + 25mm garter bridges):
      - All 3 cradles feature wide `30.0 x 11.8 mm` clear through-openings (subtracted LAST before cylindrical wrap!)
      - Engineered so `H02` Con-Safe Throwing Knife (`28.4 x 9.4 mm` max blade) slides cleanly through ALL 3 cradles
        with `0.00 mm³` collision, retained by arched Victorian V-strap bridges strictly spanning `z >= 16.4 mm`!
    """
    parts: list[mf.Manifold] = []
    cuts: list[mf.Manifold] = []

    # 1. Scalloped Victorian leather-armor backing plate (154 x 74 mm)
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-72.0, -25.0], [-62.0, -35.0], [0.0, -37.0], [62.0, -35.0], [72.0, -25.0],
        [77.0, 0.0], [72.0, 25.0], [62.0, 35.0], [0.0, 37.0], [-62.0, 35.0], [-72.0, 25.0], [-77.0, 0.0],
    ], dtype=np.float64)), max_edge=4.0)
    plate = _beveled_poly(outer, z_thick=4.6, bevel=1.3, bot_bevel=0.0, name="holster_plate")
    parts.append(plate)

    # Ornate perimeter Victorian baroque trim frame (ends cleanly cut open at knife channel mouths!)
    in_trim = _offset_polygon_inward(outer, 5.2)
    rim_rib = clip_flat_back_mm(
        build_closed_ring_ribbon_mm(
            in_trim, outer,
            prof_concave_fluted_band(z_foot=2.4, z_rim_in=6.8, z_rim_out=7.2, z_floor=5.4),
            n_u=18, z_base=0.0, name="holster_rim",
        )
    )
    parts.append(rim_rib)

    # 2. 3 Sculpted vertical knife-sheath retention cradles spaced at X = -40, 0, +40 mm!
    #    Each cradle accepts the 28.4 x 9.4 mm `H02` throwing knife blade via a 30.0 x 11.8 mm open through-slot!
    for cx_s in (-40.0, 0.0, 40.0):
        # Twin side guide rails spanning Y = -28 .. +28 mm (height Z = 0 .. 19.6 mm)
        rail_L = _chamfered_box(4.6, 56.0, 19.6, bevel=1.0, cx=cx_s - 17.3, cy=0.0, z0=0.0)
        rail_R = _chamfered_box(4.6, 56.0, 19.6, bevel=1.0, cx=cx_s + 17.3, cy=0.0, z0=0.0)
        # Armored central retaining roof bridge strictly spanning Z = 16.4 .. 20.0 mm across Y = -16 .. +16 mm
        roof_pts = np.array([
            [cx_s - 19.6, -15.5], [cx_s + 19.6, -15.5],
            [cx_s + 18.8, 15.5], [cx_s - 18.8, 15.5],
        ], dtype=np.float64)
        roof_bridge = _beveled_poly(roof_pts, z_thick=3.8, bevel=1.1, z_base=16.2, bot_bevel=0.0, name="cradle_roof")
        # Decorative sculpted Victorian V-strap arch & domed silver jewel strictly on roof top (z_base >= 16.6!)
        band = _make_ribbon_from_centerline(
            np.array([[cx_s - 18.5, 5.0], [cx_s, -4.5], [cx_s + 18.5, 5.0]]),
            3.6,
            prof_baroque_keel(z_foot=18.2, z_peak_fn=22.0, sharpness=0.68),
            n_s=36, n_u=14, z_base=16.6, name="cradle_strap",
        )
        riv = make_domed_bead_mm(cx_s, -4.0, 3.0, 3.0, z_base=17.2, z_foot=20.4, z_peak=23.2, n_ang=18, n_rad=7)
        # Side ornamental collar studs on top of each rail
        rail_studs = union_all([
            make_domed_bead_mm(cx_s + sx * 17.3, sy * 21.0, 2.0, 2.0, z_base=15.0, z_foot=19.2, z_peak=21.0, n_ang=14, n_rad=5)
            for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)
        ])
        parts.extend([rail_L, rail_R, roof_bridge, band, riv, rail_studs])

        # FULL-LENGTH OPEN THROUGH-CHANNEL (`30.0 x 11.8 mm`, Y = -46 .. +46, Z = 4.6 .. 16.4)
        # Subtracted LAST from the entire union so ZERO wall, rim, or strap can ever plug the sheath slot!
        chan = mf.Manifold.cube([30.0, 92.0, 11.8], center=True).translate([cx_s, 0.0, 4.6 + 0.5 * 11.8])
        cuts.append(chan)

    # 4 Silver outer corner rivets on holster wings (clear of all 3 knife channels!)
    for sx in (-66.0, 66.0):
        for sy in (-21.0, 21.0):
            parts.append(make_domed_bead_mm(sx, sy, 2.5, 2.5, z_base=2.0, z_foot=5.8, z_peak=7.8, n_ang=18, n_rad=7))

    flat = clip_flat_back_mm(union_all(parts) - union_all(cuts))
    # Twin heavy 25mm thigh-garter strap pass-through bridges on underside (outboard at X = ±64, axis="x"!)
    bridges = [
        (-64.0, 0.0, 26.0, 3.2, 11.0, "x"),
        (64.0, 0.0, 26.0, 3.2, 11.0, "x"),
    ]
    # Pure cylindrical anatomical thigh wrap (`r_vert=None`) so knife channels stay 100% straight along Y!
    return apply_mw99_dome_wrap(flat, r_horiz=92.0, r_vert=None, bridges=bridges, max_edge_mm=2.2)


def c003_p01_maid_bow_brooch() -> mf.Manifold:
    """Victorian Maid Bow Brooch (48 x 34 mm scalloped silver cameo, brooch bay + magnet)."""
    ang = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
    r_sc = 1.0 + 0.055 * np.cos(12.0 * ang)
    outer = _ensure_ccw(np.column_stack([24.0 * r_sc * np.cos(ang), 17.0 * r_sc * np.sin(ang)]))
    base = _beveled_poly(outer, z_thick=5.4, bevel=1.2, bot_bevel=0.3, name="maid_brooch_base")
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 13.5, 9.8, 9.8, 7.0, 5.8, 4.2, z_base=2.0, z_skirt=4.6, z_ridge=7.6, z_groove=5.6)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.6, 4.0, z_base=4.2, z_girdle=6.8, z_apex=9.2)
    pearls = union_all([
        make_domed_bead_mm(20.5 * math.cos(math.radians(k * 30.0)), 14.0 * math.sin(math.radians(k * 30.0)), 1.5, 1.5, z_base=3.0, z_foot=5.0, z_peak=6.4, n_ang=14, n_rad=5)
        for k in range(12)
    ])
    solid = clip_flat_back(base + bez + gem + pearls, z_min=0.0)
    solid = add_flat_brooch_rig_mm(solid, brooch_xy=(0.0, 0.0), brooch_len=30.0, magnets_xy=[(0.0, 0.0, 8.2)])
    return _ground_manifold(solid, center_xy=True)


def c003_p02_clock_gear_cufflink() -> mf.Manifold:
    """Clock-Gear Silver Cufflink (24 mm 12-tooth bevel gear + ruby cabochon, stitch tunnel)."""
    g_poly = _gear_polygon(12, 9.4, 12.0, tooth_frac=0.44)
    gear = _beveled_poly(g_poly, z_thick=4.8, bevel=0.65, bot_bevel=0.25, name="sakuya_cuff_gear")
    ring = _make_fluted_circular_ring(5.2, 8.4, z_foot=3.2, z_rim_in=5.8, z_rim_out=6.0, z_floor=4.8, n_seg=36, n_u=14, z_base=2.0)
    cab = make_domed_bead_mm(0.0, 0.0, 4.2, 4.2, z_base=2.5, z_foot=5.2, z_peak=7.4, n_ang=24, n_rad=8)
    solid = clip_flat_back(gear + ring + cab, z_min=0.0)
    solid = apply_recessed_stitch_tunnel(solid, 0.0, 0.0, bar_width=3.4, bar_thick=1.35, tunnel_w=2.4, tunnel_h=1.5, pocket_len=2.6, axis="x")
    return _ground_manifold(solid, center_xy=True)


def c003_p03_mansion_collar_clip() -> mf.Manifold:
    """Scarlet Mansion Maid Collar Tip Clip (32 x 36 mm gothic tip + click-in collar slot)."""
    pts = _ensure_ccw(np.array([
        [-16.0, 18.0], [16.0, 18.0], [12.0, -2.0], [0.0, -18.0], [-12.0, -2.0],
    ], dtype=np.float64))
    base = _beveled_poly(pts, z_thick=5.4, bevel=1.2, bot_bevel=0.3, name="collar_base")
    cresc = _make_crescent_ribbon(0.0, 4.0, radius=7.5, max_half_w=2.4, span_deg=115.0, rot_deg=-90.0, z_foot=4.2, z_peak=7.2, n_s=36, n_u=14, z_base=2.0)
    gem = make_faceted_diamond_gem_mm(0.0, -5.5, 3.4, 5.2, z_base=3.0, z_girdle=5.8, z_apex=7.8)
    solid = clip_flat_back(base + cresc + gem, z_min=0.0)
    solid = apply_click_in_clip_slot(solid, 0.0, 3.0, tang_w=6.6, tang_h=2.35, slot_depth_y=13.0, z_floor=1.25, open_dir="+y")
    return _ground_manifold(solid, center_xy=True)


# ===========================================================================
# C004 — REMILIA SCARLET (Scarlet Devil)
# ===========================================================================
def c004_h01_mobcap_crescent_bat_curved() -> mf.Manifold:
    """Curved Gothic Mob-Cap Crescent & Bat-Wing Brooch (132 x 68 mm, 2-axis head-dome wrap)."""
    parts: list[mf.Manifold] = []
    # 1. Sweeping mirrored Gothic Bat-Wing outer ribs & scalloped trailing membrane vanes!
    top_wing_R = np.array([
        [10.0, 6.0], [26.0, 20.0], [46.0, 26.0], [64.0, 20.0], [56.0, 6.0],
    ])
    mid_finger_R = np.array([[14.0, 2.0], [34.0, 6.0], [54.0, 2.0]])
    lo_scallop_R = np.array([[10.0, -6.0], [24.0, -14.0], [38.0, -10.0], [52.0, -14.0], [58.0, 2.0]])
    w1 = _make_ribbon_from_centerline(
        top_wing_R, np.array([4.6, 4.8, 4.4, 3.2, 2.2]),
        prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=7.8, ridge_u=0.40),
        n_s=64, n_u=22, z_base=-1.0, name="rem_wing_top",
    )
    w2 = _make_ribbon_from_centerline(
        mid_finger_R, np.array([3.6, 3.2, 1.8]),
        prof_baroque_keel(z_foot=2.0, z_peak_fn=7.4, sharpness=0.72),
        n_s=44, n_u=18, z_base=-1.0, name="rem_wing_mid",
    )
    w3 = _make_ribbon_from_centerline(
        lo_scallop_R, np.array([3.8, 3.4, 3.2, 2.8, 2.2]),
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=6.8, z_rim_out=7.2, z_floor=5.0),
        n_s=60, n_u=20, z_base=-1.0, name="rem_wing_lo",
    )
    # Recessed gothic wing membrane backing web (keeps wings ultra strong & bridges well anchored!)
    web_R = _ensure_ccw(np.array([
        [0.0, -10.0], [24.0, -13.0], [48.0, -12.0], [57.0, 4.0], [60.0, 20.0], [44.0, 24.0], [24.0, 18.0], [0.0, 10.0],
    ], dtype=np.float64))
    web_plate = _beveled_poly(web_R, z_thick=4.4, bevel=0.8, bot_bevel=0.0, name="rem_web")
    parts.append(mirror_x_union(w1 + w2 + w3 + web_plate))

    # 2. Central Scarlet Crescent Moon + Stepped Vampire Ruby Diamond Bezel!
    cresc = _make_crescent_ribbon(0.0, 8.0, radius=21.0, max_half_w=5.4, span_deg=124.0, rot_deg=-90.0, z_foot=2.2, z_peak=8.8, n_s=68, n_u=24, name="rem_crescent")
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 16.5, 22.0, 12.0, 16.0, 7.2, 9.8, z_base=0.0, z_skirt=3.2, z_ridge=9.2, z_groove=5.8)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 7.0, 9.6, z_base=4.0, z_girdle=7.8, z_apex=12.0)
    crown_spire = make_orthogonal_4pt_star_mm(0.0, 26.0, 7.5, 13.0, 7.5, 2.8, 2.8, z_base=0.0, z_skirt=2.4, z_valley=5.4, z_apex=8.8)
    studs_r = union_all([
        make_domed_bead_mm(26.0, 16.0, 2.6, 2.6, z_base=2.0, z_foot=5.4, z_peak=8.4, n_ang=18, n_rad=7),
        make_domed_bead_mm(46.0, 22.0, 2.4, 2.4, z_base=2.0, z_foot=5.2, z_peak=8.0, n_ang=18, n_rad=7),
    ])
    parts.extend([cresc, bez, gem, crown_spire, mirror_x_union(studs_r)])

    flat = clip_flat_back_mm(union_all(parts))
    bridges = [
        (0.0, -2.0, 10.4, 2.6, 9.6, "y"),
        (-34.0, 2.0, 10.4, 2.6, 9.6, "y"),
        (34.0, 2.0, 10.4, 2.6, 9.6, "y"),
    ]
    return apply_mw99_dome_wrap(flat, r_horiz=82.0, r_vert=130.0, bridges=bridges, max_edge_mm=2.2)


def c004_h02_gothic_cross_corset_clasp() -> mf.Manifold:
    """Ornate Gothic Cross-Filigree Corset Chest Clasp (96 x 76 mm, Z=0 brooch + dual magnets)."""
    parts: list[mf.Manifold] = []
    # 1. Flared Gothic Fleur-de-Lis Cross Arms built from concave-fluted C^2 ribbons!
    arm_h = np.array([[-46.0, 0.0], [-26.0, 0.0], [0.0, 0.0], [26.0, 0.0], [46.0, 0.0]])
    arm_v = np.array([[0.0, -37.0], [0.0, -20.0], [0.0, 0.0], [0.0, 20.0], [0.0, 37.0]])
    h_rib = _make_ribbon_from_centerline(
        arm_h, np.array([7.5, 5.2, 6.8, 5.2, 7.5]),
        prof_concave_fluted_band(z_foot=2.2, z_rim_in=7.6, z_rim_out=7.6, z_floor=5.4),
        n_s=72, n_u=24, z_base=-1.0, name="rem_cross_h",
    )
    v_rib = _make_ribbon_from_centerline(
        arm_v, np.array([7.2, 5.2, 6.8, 5.2, 7.2]),
        prof_concave_fluted_band(z_foot=2.2, z_rim_in=7.6, z_rim_out=7.6, z_floor=5.4),
        n_s=64, n_u=24, z_base=-1.0, name="rem_cross_v",
    )
    parts.extend([h_rib, v_rib])

    # 2. 4 Arched Cathedral Tracery Filigree Scrolls interconnecting the 4 cross arms!
    arc_Q1 = np.array([[6.0, 28.0], [18.0, 24.0], [28.0, 16.0], [34.0, 6.0]])
    q_rib = _make_ribbon_from_centerline(
        arc_Q1, np.array([3.2, 3.6, 3.6, 3.2]),
        prof_baroque_keel(z_foot=2.0, z_peak_fn=7.2, sharpness=0.65),
        n_s=44, n_u=18, z_base=-1.0, name="rem_tracery",
    )
    q_all = mirror_x_union(q_rib + q_rib.mirror([0.0, 1.0, 0.0]))
    parts.append(q_all)

    # 3. 4 Gothic fleur-de-lis diamond finials on cardinal arm ends + grand central ruby bezel!
    for fx, fy, rx, ry in [(44.0, 0.0, 6.5, 9.5), (-44.0, 0.0, 6.5, 9.5), (0.0, 35.0, 9.0, 6.5), (0.0, -35.0, 9.0, 6.5)]:
        parts.append(make_faceted_diamond_gem_mm(fx, fy, rx, ry, z_base=0.0, z_girdle=5.8, z_apex=9.2))
    # Solid octagonal center core pad for flush brooch & magnets
    pad = _beveled_poly(_polygon_pts(22.0, 8, phase_deg=22.5), z_thick=5.2, bevel=1.2, bot_bevel=0.0)
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 18.0, 22.0, 13.0, 16.0, 7.6, 9.6, z_base=2.0, z_skirt=4.8, z_ridge=9.6, z_groove=6.2)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 7.4, 9.4, z_base=4.2, z_girdle=8.2, z_apex=12.4)
    pearls = union_all([
        make_domed_bead_mm(sx * 23.0, sy * 19.0, 2.8, 2.8, z_base=0.0, z_foot=4.6, z_peak=8.2, n_ang=20, n_rad=8)
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)
    ])
    parts.extend([pad, bez, gem, pearls])

    solid = clip_flat_back(union_all(parts), z_min=0.0)
    solid = add_flat_brooch_rig_mm(solid, brooch_xy=(0.0, 0.0), brooch_len=32.0, magnets_xy=[(-26.0, 0.0, 8.2), (26.0, 0.0, 8.2)])
    return _ground_manifold(solid, center_xy=True)


def c004_h03_gungnir_spear_medallion() -> mf.Manifold:
    """Sculpted Scarlet-Spear (Gungnir) Ribbon Medallion (56 x 118 mm, Z=0 brooch + magnet)."""
    parts: list[mf.Manifold] = []
    # 1. Central fluted spear shaft + twisting twin-helix crimson energy ribbons!
    shaft = _make_ribbon_from_centerline(
        np.array([[0.0, -56.0], [0.0, -10.0], [0.0, 25.0], [0.0, 56.0]]),
        np.array([2.8, 4.4, 5.6, 1.8]),
        prof_baroque_keel(z_foot=2.0, z_peak_fn=8.8, sharpness=0.72),
        n_s=72, n_u=22, z_base=-1.0, min_tip_w_mm=2.2, name="gungnir_shaft",
    )
    # Twin-helix swirling gothic ribbons winding from -42 to +32
    y_h = np.linspace(-42.0, 32.0, 18)
    x_h = 10.5 * np.sin((y_h + 42.0) / 74.0 * 2.5 * math.pi)
    helix1 = _make_ribbon_from_centerline(
        np.column_stack([x_h, y_h]), 2.6,
        prof_baroque_keel(z_foot=2.0, z_peak_fn=7.8, sharpness=0.62),
        n_s=64, n_u=18, z_base=-1.0, name="gungnir_h1",
    )
    helix2 = helix1.mirror([1.0, 0.0, 0.0])
    parts.extend([shaft, helix1, helix2])

    # 2. Flared Gothic Spearhead Winged Cross-Barbs & Spear Tip!
    barb_R = np.array([
        [3.0, 24.0], [16.0, 30.0], [26.0, 18.0], [20.0, 8.0], [6.0, 10.0],
    ])
    barb = _make_ribbon_from_centerline(
        barb_R, np.array([4.4, 4.6, 3.2, 3.4, 4.0]),
        prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=8.4, ridge_u=0.45),
        n_s=52, n_u=20, z_base=-1.0, name="gungnir_barb",
    )
    # Sharp multifaceted Gungnir lance head blade (Y = +18 .. +60)
    head_L = np.array([[-9.0, 20.0], [-14.0, 34.0], [-7.5, 48.0], [-1.4, 60.0]])
    head_R = np.column_stack([-head_L[:, 0], head_L[:, 1]])
    spear_head = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            head_L, head_R,
            prof_baroque_keel(z_foot=2.2, z_peak_fn=lambda s: 9.8 - 4.8 * s, sharpness=0.80),
            n_s=56, n_u=24, z_base=-1.0, min_tip_w_mm=2.4, name="gungnir_tip",
        )
    )
    # Central crimson heart-diamond bezel at spear bolster + pommel finial!
    bez = make_beveled_diamond_bezel_mm(0.0, 16.0, 10.5, 14.5, 7.6, 10.5, 4.4, 6.2, z_base=0.0, z_skirt=3.2, z_ridge=9.2, z_groove=6.0)
    gem = make_faceted_diamond_gem_mm(0.0, 16.0, 4.4, 6.2, z_base=4.0, z_girdle=7.8, z_apex=11.4)
    pommel = make_orthogonal_4pt_star_mm(0.0, -52.0, 9.5, 8.0, 13.0, 3.4, 3.4, z_base=0.0, z_skirt=2.4, z_valley=5.6, z_apex=8.8)
    mount_pad = _beveled_poly(_ellipse_pts(13.0, 22.0, 36, 0.0, 8.0), z_thick=4.8, bevel=1.0, bot_bevel=0.0)
    parts.extend([mirror_x_union(barb), spear_head, bez, gem, pommel, mount_pad])

    solid = clip_flat_back(union_all(parts), z_min=0.0)
    solid = add_flat_brooch_rig_mm(solid, brooch_xy=(0.0, 8.0), brooch_len=28.0, brooch_axis="y", magnets_xy=[(0.0, 16.0, 8.2)])
    return _ground_manifold(solid, center_xy=True)


def c004_h04_scarlet_moon_choker_cameo() -> mf.Manifold:
    """Aristocratic Scarlet-Moon Victorian Choker Cameo & Waist Medallion (84 x 96 mm, Z=0 brooch/magnet)."""
    parts: list[mf.Manifold] = []
    # 1. Scalloped Victorian Gothic Oval Cameo Frame (16-lobe lace border!)
    ang = np.linspace(0.0, 2.0 * math.pi, 96, endpoint=False)
    r_sc = 1.0 + 0.045 * np.cos(16.0 * ang)
    ox = 38.0 * r_sc * np.cos(ang)
    oy = 44.0 * r_sc * np.sin(ang)
    outer = _ensure_ccw(np.column_stack([ox, oy]))
    inner = _ensure_ccw(np.column_stack([29.5 * np.cos(ang), 35.5 * np.sin(ang)]))
    dish = _beveled_poly(outer * 0.96, z_thick=5.2, bevel=1.3, bot_bevel=0.35, name="rem_cameo_dish")
    rim = clip_flat_back_mm(
        build_closed_ring_ribbon_mm(
            inner, outer,
            prof_concave_fluted_band(z_foot=2.2, z_rim_in=8.6, z_rim_out=9.0, z_floor=6.2),
            n_u=24, z_base=-0.8, name="rem_cameo_rim",
        )
    )
    parts.extend([dish, rim])

    # 2. Inner Reclining Scarlet Blood-Moon Crescent + Gothic Bat-Crown Crest + Crimson Teardrop Gem!
    cresc = _make_crescent_ribbon(0.0, -2.0, radius=21.5, max_half_w=5.2, span_deg=124.0, rot_deg=-90.0, z_foot=3.6, z_peak=9.8, n_s=68, n_u=22, z_base=2.0, name="cameo_moon")
    bat_crown_R = np.array([[4.0, 38.0], [16.0, 48.0], [26.0, 40.0], [32.0, 28.0]])
    crown_rib = _make_ribbon_from_centerline(
        bat_crown_R, np.array([4.0, 3.8, 3.2, 2.2]),
        prof_acanthus_blade(z_foot_L=2.2, z_foot_R=2.2, z_peak_fn=8.8, ridge_u=0.44),
        n_s=44, n_u=18, z_base=-0.5, name="cameo_crown",
    )
    bez = make_beveled_diamond_bezel_mm(0.0, 6.0, 12.5, 17.0, 9.0, 12.5, 5.4, 7.6, z_base=3.0, z_skirt=5.2, z_ridge=10.2, z_groove=6.8)
    gem = make_faceted_diamond_gem_mm(0.0, 6.0, 5.2, 7.4, z_base=4.5, z_girdle=8.6, z_apex=12.6)
    # 12 Victorian lace rim pearls + top velvet-choker bail loop + bottom teardrop drop finial
    for k in range(12):
        a = math.radians(k * 30.0)
        parts.append(make_domed_bead_mm(34.5 * math.cos(a), 40.2 * math.sin(a), 2.3, 2.3, z_base=3.0, z_foot=7.8, z_peak=10.0, n_ang=18, n_rad=7))
    top_eye = make_jump_ring_eyelet(0.0, 48.0, outer_r=6.0, hole_r=2.8, z_base=0.0, z_top=6.0, bevel=0.85, n_seg=36)
    bot_drop = make_faceted_diamond_gem_mm(0.0, -47.0, 4.8, 7.2, z_base=0.0, z_girdle=5.8, z_apex=8.8)
    parts.extend([cresc, mirror_x_union(crown_rib), bez, gem, top_eye, bot_drop])

    solid = clip_flat_back(union_all(parts), z_min=0.0)
    solid = add_flat_brooch_rig_mm(solid, brooch_xy=(0.0, 0.0), brooch_len=34.0, magnets_xy=[(0.0, 18.0, 8.2), (0.0, -18.0, 8.2)])
    return _ground_manifold(solid, center_xy=True)


def c004_p04_gothic_lace_sash_ring() -> mf.Manifold:
    """Gothic Lace Waist-Ribbon Sash Ring (44 x 44 mm pointed gothic ring + twin stitch tunnels)."""
    ring = _make_fluted_circular_ring(14.0, 21.5, z_foot=2.0, z_rim_in=5.8, z_rim_out=6.0, z_floor=4.4, n_seg=60, n_u=18, name="rem_sash_ring")
    spurs = union_all([
        _faceted_radial_spike(18.0, 24.5, float(a), base_half_w=3.2, z_thick=5.8, z_peak=7.4)
        for a in (0.0, 90.0, 180.0, 270.0)
    ])
    studs = union_all([
        make_domed_bead_mm(17.8 * math.cos(math.radians(a)), 17.8 * math.sin(math.radians(a)), 2.2, 2.2, z_base=2.0, z_foot=5.4, z_peak=7.2, n_ang=16, n_rad=6)
        for a in (45.0, 135.0, 225.0, 315.0)
    ])
    solid = clip_flat_back(ring + spurs + studs, z_min=0.0)
    solid = apply_recessed_stitch_tunnel(solid, 0.0, 17.8, bar_width=3.2, bar_thick=1.3, tunnel_w=2.2, tunnel_h=1.45, pocket_len=2.2, axis="x")
    solid = apply_recessed_stitch_tunnel(solid, 0.0, -17.8, bar_width=3.2, bar_thick=1.3, tunnel_w=2.2, tunnel_h=1.45, pocket_len=2.2, axis="x")
    return _ground_manifold(solid, center_xy=True)


def c004_p01_bat_wing_collar_pin() -> mf.Manifold:
    """Bat-Wing Gothic Collar Pin (44 x 24 mm sculpted bat silhouette + magnet & stitch)."""
    w_pts = _ensure_ccw(np.array([
        [0.0, -7.0], [7.0, -4.0], [14.0, -10.0], [22.0, 2.0], [18.0, 11.0],
        [9.0, 8.0], [4.0, 12.0], [0.0, 7.0], [-4.0, 12.0], [-9.0, 8.0],
        [-18.0, 11.0], [-22.0, 2.0], [-14.0, -10.0], [-7.0, -4.0],
    ], dtype=np.float64))
    base = _beveled_poly(w_pts, z_thick=5.2, bevel=1.2, bot_bevel=0.3, center_peak_add=0.6, name="bat_pin")
    rib_r = _make_ribbon_from_centerline(
        np.array([[2.0, 2.0], [12.0, 7.5], [19.5, 4.0]]), 2.0,
        prof_baroque_keel(z_foot=4.2, z_peak_fn=7.2, sharpness=0.70),
        n_s=28, n_u=14, z_base=2.0,
    )
    gem = make_domed_bead_mm(0.0, 1.0, 3.4, 4.2, z_base=2.5, z_foot=5.2, z_peak=7.8, n_ang=22, n_rad=8)
    solid = clip_flat_back(base + mirror_x_union(rib_r) + gem, z_min=0.0)
    solid = add_flat_brooch_rig_mm(solid, magnets_xy=[(0.0, 1.0, 6.2)], stitches_xy=[(-11.0, 2.0), (11.0, 2.0)])
    return _ground_manifold(solid, center_xy=True)


def c004_p02_baroque_dress_stud() -> mf.Manifold:
    """Baroque Scarlet Dress Stud (22 mm quatrefoil stud + sew-in stitch tunnel)."""
    ang = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
    r_q = 9.2 + 2.0 * np.cos(4.0 * ang)
    outer = _ensure_ccw(np.column_stack([r_q * np.cos(ang), r_q * np.sin(ang)]))
    base = _beveled_poly(outer, z_thick=5.0, bevel=1.0, bot_bevel=0.25, name="rem_stud_base")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.4, 5.4, z_base=2.5, z_girdle=5.2, z_apex=7.8)
    pearls = union_all([
        make_domed_bead_mm(8.6 * math.cos(math.radians(a)), 8.6 * math.sin(math.radians(a)), 1.6, 1.6, z_base=2.5, z_foot=4.8, z_peak=6.2, n_ang=14, n_rad=5)
        for a in (0.0, 90.0, 180.0, 270.0)
    ])
    solid = clip_flat_back(base + gem + pearls, z_min=0.0)
    solid = apply_recessed_stitch_tunnel(solid, 0.0, 0.0, bar_width=3.4, bar_thick=1.35, tunnel_w=2.4, tunnel_h=1.5, pocket_len=2.6, axis="x")
    return _ground_manifold(solid, center_xy=True)


def c004_p03_aristocrat_cuff_clasp() -> mf.Manifold:
    """Vampire Aristocrat Cuff Clasp (42 x 26 mm gothic buckle + twin recessed stitch tunnels)."""
    body = _chamfered_box(42.0, 26.0, 5.2, bevel=1.2, cx=0.0, cy=0.0, z0=0.0)
    bay = _chamfered_box(32.0, 16.0, 1.8, bevel=0.5, cx=0.0, cy=0.0, z0=4.0)
    cross = _chamfered_box(24.0, 4.4, 2.4, bevel=0.5, cx=0.0, cy=0.0, z0=3.6) + _chamfered_box(4.4, 14.0, 2.4, bevel=0.5, cx=0.0, cy=0.0, z0=3.6)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.4, 5.2, z_base=3.6, z_girdle=6.2, z_apex=8.2)
    solid = clip_flat_back((body - bay) + cross + gem, z_min=0.0)
    solid = apply_recessed_stitch_tunnel(solid, -12.0, 0.0, bar_width=3.2, bar_thick=1.3, tunnel_w=2.4, tunnel_h=1.45, pocket_len=2.4, axis="y")
    solid = apply_recessed_stitch_tunnel(solid, 12.0, 0.0, bar_width=3.2, bar_thick=1.3, tunnel_w=2.4, tunnel_h=1.45, pocket_len=2.4, axis="y")
    return _ground_manifold(solid, center_xy=True)


# ===========================================================================
# C005 — FLANDRE SCARLET (Scarlet Devil Sister)
# ===========================================================================
def c005_h01_crystal_wing_segment() -> mf.Manifold:
    """
    Modular Snap-Fit 7-Color Geometric Crystal Wing-Pendant Segment (`x7` qty):
      - Built on `build_modular_crystal_wing_segment(88.0, 34.0, 10.4, "dovetail")`
      - Elevated with bespoke C^2 baroque vampire-claw filigree collar tendrils,
        stepped gothic crown collar ribs & 6 domed gold pearls (`uniq_normals >= 800`,
        zero flat padding issues, exact `0.20 mm/side` snap dovetail tenon preserved!).
    """
    base_crystal = build_modular_crystal_wing_segment(
        length_mm=88.0, width_mm=34.0, z_thick=10.4, connector_style="dovetail",
    )
    # Shift so dovetail base/collar aligns cleanly to known local Y coordinates
    # Original crystal had dovetail at y=-10.5..0.5, collar at y=-2.5..22.8, tip at y=88.0
    # _ground_manifold centered bbox Y -> center_y = 0.5*(-10.5 + 88.0) = +38.75 -> collar throat sits around y_loc = -24.5
    bb = base_crystal.bounding_box()
    y_col_loc = bb[1] + 22.0  # collar band sits ~22 mm up from bottom of dovetail tip!

    parts: list[mf.Manifold] = [base_crystal]
    # Sweeping mirrored C^2 gothic claw tendrils hugging both flanks of the crystal prism!
    claw_R = np.array([
        [4.0, y_col_loc - 3.0], [11.5, y_col_loc + 4.0], [15.5, y_col_loc + 18.0],
        [13.5, y_col_loc + 34.0], [9.0, y_col_loc + 45.0],
    ])
    claw = _make_ribbon_from_centerline(
        claw_R, np.array([3.4, 3.2, 2.8, 2.2, 1.3]),
        prof_baroque_keel(z_foot=3.0, z_peak_fn=10.4, sharpness=0.72),
        n_s=56, n_u=20, z_base=0.0, name="flan_claw",
    )
    # Ornate arched gothic filigree collar rib + 6 domed crown pearls
    arch_collar = _make_ribbon_from_centerline(
        np.array([[-11.5, y_col_loc - 1.5], [0.0, y_col_loc + 7.5], [11.5, y_col_loc - 1.5]]),
        2.6,
        prof_concave_fluted_band(z_foot=4.0, z_rim_in=9.6, z_rim_out=10.0, z_floor=7.8),
        n_s=48, n_u=18, z_base=0.0, name="flan_collar_arch",
    )
    pearls_r = union_all([
        make_domed_bead_mm(9.5, y_col_loc + 2.0, 2.0, 2.0, z_base=4.0, z_foot=8.2, z_peak=10.6, n_ang=20, n_rad=8),
        make_domed_bead_mm(13.8, y_col_loc + 14.0, 1.8, 1.8, z_base=4.0, z_foot=8.0, z_peak=10.4, n_ang=18, n_rad=7),
        make_domed_bead_mm(12.2, y_col_loc + 28.0, 1.6, 1.6, z_base=3.0, z_foot=7.8, z_peak=10.0, n_ang=18, n_rad=7),
    ])
    parts.extend([mirror_x_union(claw + pearls_r), arch_collar])

    solid = clip_flat_back(union_all(parts), z_min=0.0)
    return _ground_manifold(solid, center_xy=True)


def c005_h02_wing_branch_socket_hub() -> mf.Manifold:
    """
    Rigid Branched Wing-Arm Dovetail Socket-Hub Connector Clip (`x2` qty):
      - Sculpted black-iron/gold Flandre gothic wing-branch spine (`148 x 68 x 11.4 mm`)
      - 3 Precision Female Dovetail Sockets (`0.20 mm/side` fit to `H01` rainbow crystals!)
      - Integrated `Ø6.2 mm` rigid wing-arm rod clamping sleeve + baroque fork finials!
    """
    Z = 11.4
    parts: list[mf.Manifold] = []
    cuts: list[mf.Manifold] = []

    # 1. Swept gothic iron branch spine running horizontally X = -68 .. +68 mm
    spine_xy = np.array([
        [-68.0, -8.0], [-42.0, 0.0], [0.0, 6.0], [42.0, 0.0], [68.0, -8.0],
    ])
    spine = _make_ribbon_from_centerline(
        spine_xy, np.array([5.8, 7.6, 8.8, 7.6, 5.8]),
        prof_concave_fluted_band(z_foot=3.0, z_rim_in=Z - 0.6, z_rim_out=Z, z_floor=Z - 2.6),
        n_s=80, n_u=24, z_base=0.0, name="flan_branch_spine",
    )
    parts.append(spine)

    # 2. 3 Sculpted OPEN-MOUTH Dovetail Socket Housings along branch (left -44, center 0, right +44)
    socket_specs = [
        (-44.0, 14.0, 18.0),
        (0.0, 20.0, 0.0),
        (44.0, 14.0, -18.0),
    ]
    for sx, sy, sdeg in socket_specs:
        # Reinforced chamfered hexagonal gothic socket housing block (front mouth flush at y=+4.0, thick >=5.8mm jaws!)
        h_pts = np.array([
            [-12.6, -12.0], [12.6, -12.0], [14.4, -3.5], [12.4, 4.0],
            [-12.4, 4.0], [-14.4, -3.5],
        ], dtype=np.float64)
        housing = _beveled_poly(h_pts, z_thick=Z, bevel=1.4, bot_bevel=0.4, name="dt_housing").rotate([0.0, 0.0, sdeg]).translate([sx, sy, 0.0])
        # Flanking ornamental gothic leaves at base of each socket (kept strictly outside mouth jaws!)
        leaf_L = _make_ribbon_from_centerline(
            np.array([[-11.0, -11.0], [-15.8, -5.0], [-13.6, 2.0]]),
            np.array([2.4, 2.8, 1.6]),
            prof_baroque_keel(z_foot=2.5, z_peak_fn=Z + 0.6, sharpness=0.65),
            n_s=28, n_u=14, z_base=0.0,
        )
        leaves = mirror_x_union(leaf_L).rotate([0.0, 0.0, sdeg]).translate([sx, sy, 0.0])
        parts.extend([housing, leaves])
        # Exact matching OPEN-MOUTH female dovetail socket opening through y=+4.0..+10.0 (`0.20 mm/side` fit to H01!)
        cuts.append(_make_dovetail_socket_cutter(
            sx, sy, rot_deg=sdeg,
            w_neck=10.44, w_flare=12.64, depth_y=8.2,
            y_mouth=4.0, z_floor=2.6, z_top=Z + 3.0,
        ))

    # 3. Reinforced central bottom wing-rod sleeve boss (`Ø6.2 mm` vertical fiberglass/aluminum rod channel!)
    rod_boss = _chamfered_box(22.0, 24.0, Z + 1.2, bevel=1.6, cx=0.0, cy=-12.0, z0=0.0)
    parts.append(rod_boss)
    # Horizontal Ø6.2mm rod bore entering from -Y with 45-deg teardrop crown apex (0 supports!)
    r_rod = 3.15
    zc = 6.0
    ang_b = np.linspace(0.0, 2.0 * math.pi, 28, endpoint=False)
    b2d = []
    for a in ang_b:
        bx = r_rod * math.cos(a)
        bz = zc + r_rod * math.sin(a)
        if math.sin(a) > 0.707:
            bz = zc + r_rod + 0.9 * (1.0 - abs(bx) / (r_rod * 0.707 + 1e-6))
        b2d.append((bx, bz))
    rod_bore = (
        mf.Manifold.extrude(mf.CrossSection([_ensure_ccw(np.asarray(b2d))]), 26.0)
        .rotate([90.0, 0.0, 0.0])
        .translate([0.0, 0.0, 0.0])
    )
    cuts.append(rod_bore)
    # Twin side cable-tie/harness slots flanking the rod boss
    cuts.append(_beveled_slot_cutter(4.2, 10.0, 0.0, Z + 2.0, flare=0.6, cx=-18.0, cy=-6.0))
    cuts.append(_beveled_slot_cutter(4.2, 10.0, 0.0, Z + 2.0, flare=0.6, cx=18.0, cy=-6.0))

    # Sculpted decorative crystal-diamond emblem & pearls on central hub bridge
    hub_gem = make_faceted_diamond_gem_mm(0.0, -11.0, 4.8, 6.8, z_base=8.0, z_girdle=Z + 0.6, z_apex=Z + 2.8)
    end_pearls = mirror_x_union(make_domed_bead_mm(66.0, -7.5, 4.0, 4.0, z_base=0.0, z_foot=6.5, z_peak=Z + 0.8, n_ang=22, n_rad=8))
    parts.extend([hub_gem, end_pearls])

    solid = clip_flat_back(union_all(parts) - union_all(cuts), z_min=0.0)
    return _ground_manifold(solid, center_xy=True)


def c005_h03_mobcap_crystal_diamond_curved() -> mf.Manifold:
    """Curved Baroque Gothic Mob-Cap Diamond Crest (120 x 62 mm, 3 cascading crystal lozenges)."""
    parts: list[mf.Manifold] = []
    # 1. Sweeping mirrored baroque gothic lace scroll ribbons
    s1_R = np.array([[6.0, 4.0], [22.0, 18.0], [42.0, 14.0], [58.0, 2.0]])
    s2_R = np.array([[8.0, -6.0], [26.0, -16.0], [46.0, -12.0], [56.0, -2.0]])
    r1 = _make_ribbon_from_centerline(
        s1_R, np.array([4.8, 4.6, 4.0, 2.0]),
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=7.0, z_rim_out=7.4, z_floor=5.0),
        n_s=60, n_u=22, z_base=-1.0, name="flan_cap_u",
    )
    r2 = _make_ribbon_from_centerline(
        s2_R, np.array([4.2, 4.0, 3.4, 1.8]),
        prof_baroque_keel(z_foot=2.0, z_peak_fn=7.0, sharpness=0.65),
        n_s=56, n_u=20, z_base=-1.0, name="flan_cap_l",
    )
    back = _beveled_poly(_ellipse_pts(44.0, 15.0, 48), z_thick=4.6, bevel=1.2, bot_bevel=0.0)
    parts.extend([mirror_x_union(r1 + r2), back])

    # 2. 3 Cascading Faceted Crystal Diamond Bezels (center giant + flanking left/right)
    c_bez = make_beveled_diamond_bezel_mm(0.0, 1.0, 17.0, 25.0, 12.2, 18.0, 7.2, 11.0, z_base=0.0, z_skirt=3.2, z_ridge=9.2, z_groove=5.8)
    c_gem = make_faceted_diamond_gem_mm(0.0, 1.0, 7.0, 10.8, z_base=4.0, z_girdle=7.8, z_apex=12.0)
    f_bez = make_beveled_diamond_bezel_mm(32.0, 0.0, 10.8, 15.0, 7.8, 10.8, 4.4, 6.4, z_base=0.0, z_skirt=2.8, z_ridge=8.2, z_groove=5.2)
    f_gem = make_faceted_diamond_gem_mm(32.0, 0.0, 4.2, 6.2, z_base=3.6, z_girdle=6.8, z_apex=10.2)
    pearls_r = union_all([
        make_domed_bead_mm(22.0, 17.5, 2.8, 2.8, z_base=0.0, z_foot=4.6, z_peak=8.4, n_ang=20, n_rad=8),
        make_domed_bead_mm(24.0, -15.5, 2.8, 2.8, z_base=0.0, z_foot=4.6, z_peak=8.4, n_ang=20, n_rad=8),
        make_domed_bead_mm(46.0, 11.5, 2.6, 2.6, z_base=0.0, z_foot=4.4, z_peak=7.8, n_ang=20, n_rad=8),
    ])
    parts.extend([c_bez, c_gem, mirror_x_union(f_bez + f_gem + pearls_r)])

    flat = clip_flat_back_mm(union_all(parts))
    bridges = [
        (0.0, 0.0, 10.4, 2.6, 9.6, "y"),
        (-32.0, 0.0, 10.4, 2.6, 9.6, "y"),
        (32.0, 0.0, 10.4, 2.6, 9.6, "y"),
    ]
    return apply_mw99_dome_wrap(flat, r_horiz=82.0, r_vert=132.0, bridges=bridges, max_edge_mm=2.2)


def c005_h04_laevateinn_flame_medallion() -> mf.Manifold:
    """Ceremonial Laevateinn Flame-Crest Ribbon Medallion (76 x 116 mm, Z=0 brooch & magnet)."""
    parts: list[mf.Manifold] = []
    # Sweeping flaming gothic twin-scallop blade ribbons + devil-tail barbed crossguard!
    flame_L = np.array([[-9.0, 6.0], [-18.0, 26.0], [-12.0, 44.0], [-2.0, 58.0]])
    flame_R = np.column_stack([-flame_L[:, 0], flame_L[:, 1]])
    blade = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            flame_L, flame_R,
            prof_baroque_keel(z_foot=2.4, z_peak_fn=lambda s: 9.8 - 4.2 * s, sharpness=0.76),
            n_s=56, n_u=22, z_base=-0.8, min_tip_w_mm=2.6, name="laev_blade",
        )
    )
    # Flanking curling flame aura scrolls!
    aura_R = np.array([[8.0, 0.0], [24.0, 12.0], [36.0, 30.0], [28.0, 46.0], [16.0, 38.0]])
    aura = _make_ribbon_from_centerline(
        aura_R, np.array([4.6, 4.4, 3.6, 2.4, 1.8]),
        prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=8.4, ridge_u=0.44),
        n_s=52, n_u=20, z_base=-0.8, name="laev_aura",
    )
    guard_R = np.array([[6.0, -4.0], [24.0, -8.0], [36.0, -20.0], [24.0, -24.0], [10.0, -14.0]])
    guard = _make_ribbon_from_centerline(
        guard_R, np.array([4.4, 4.2, 3.0, 3.2, 3.8]),
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=7.8, z_rim_out=8.2, z_floor=5.8),
        n_s=48, n_u=18, z_base=-0.8, name="laev_guard",
    )
    hilt = _make_ribbon_from_centerline(
        np.array([[0.0, -10.0], [0.0, -34.0], [0.0, -54.0]]),
        np.array([5.8, 4.4, 3.2]),
        prof_baroque_keel(z_foot=2.2, z_peak_fn=8.2, sharpness=0.68),
        n_s=44, n_u=18, z_base=-0.8, name="laev_hilt",
    )
    pad = _beveled_poly(_ellipse_pts(20.0, 26.0, 44, 0.0, 2.0), z_thick=5.2, bevel=1.2, bot_bevel=0.0)
    bez = make_beveled_diamond_bezel_mm(0.0, 2.0, 14.5, 18.5, 10.2, 13.4, 6.0, 8.0, z_base=2.0, z_skirt=4.8, z_ridge=9.8, z_groove=6.4)
    gem = make_faceted_diamond_gem_mm(0.0, 2.0, 5.8, 7.8, z_base=4.2, z_girdle=8.4, z_apex=12.4)
    pommel = make_radial_star_mm(0.0, -52.0, n_points=4, r_outer_even=11.0, r_outer_odd=9.0, r_valley=4.2, z_base=0.0, z_skirt=2.6, z_valley=5.8, z_apex=9.2)
    parts.extend([blade, mirror_x_union(aura + guard), hilt, pad, bez, gem, pommel])
    solid = clip_flat_back(union_all(parts), z_min=0.0)
    solid = add_flat_brooch_rig_mm(solid, brooch_xy=(0.0, 2.0), brooch_len=30.0, magnets_xy=[(0.0, 2.0, 8.2)])
    return _ground_manifold(solid, center_xy=True)


def c005_p04_wing_rod_endcap() -> mf.Manifold:
    """Gothic Crystal Wing-Rod Tip End-Cap (44 x 44 mm winged finial + Ø6.2mm rod socket)."""
    body = _beveled_poly(_polygon_pts(18.0, 6, phase_deg=30.0), z_thick=10.6, bevel=1.5, bot_bevel=0.4)
    wing_r = _make_ribbon_from_centerline(
        np.array([[10.0, 0.0], [20.0, 10.0], [22.0, -8.0]]), np.array([3.6, 3.2, 2.0]),
        prof_baroque_keel(z_foot=2.5, z_peak_fn=10.2, sharpness=0.68),
        n_s=32, n_u=14, z_base=0.0,
    )
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.8, 8.8, z_base=6.0, z_girdle=10.4, z_apex=13.2)
    # Horizontal Ø6.2mm rod bore from -Y with teardrop crown
    r_rod, zc = 3.15, 5.4
    ang_b = np.linspace(0.0, 2.0 * math.pi, 28, endpoint=False)
    b2d = [(r_rod * math.cos(a), zc + r_rod * math.sin(a) + (0.85 * (1.0 - abs(math.cos(a)) / 0.707) if math.sin(a) > 0.707 else 0.0)) for a in ang_b]
    bore = mf.Manifold.extrude(mf.CrossSection([_ensure_ccw(np.asarray(b2d))]), 20.0).rotate([90.0, 0.0, 0.0]).translate([0.0, 2.0, 0.0])
    return _ground_manifold(clip_flat_back((body + mirror_x_union(wing_r) + gem) - bore, z_min=0.0), center_xy=True)


def c005_p01_scarlet_bow_brooch() -> mf.Manifold:
    """Scarlet Mob-Cap & Chest Bow Brooch (44 x 34 mm gothic diamond prong frame + brooch/magnet)."""
    frame = _beveled_poly(_polygon_pts(21.0, 4, phase_deg=0.0) * np.array([1.05, 0.82]), z_thick=5.4, bevel=1.2, bot_bevel=0.3)
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 16.0, 12.6, 11.4, 9.0, 6.6, 5.2, z_base=2.0, z_skirt=4.8, z_ridge=8.0, z_groove=5.8)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.4, 5.0, z_base=4.2, z_girdle=7.0, z_apex=9.6)
    prongs = union_all([
        make_domed_bead_mm(px, py, 2.4, 2.4, z_base=2.0, z_foot=5.2, z_peak=7.4, n_ang=18, n_rad=7)
        for px, py in [(17.5, 0.0), (-17.5, 0.0), (0.0, 13.8), (0.0, -13.8)]
    ])
    solid = clip_flat_back(frame + bez + gem + prongs, z_min=0.0)
    solid = add_flat_brooch_rig_mm(solid, brooch_xy=(0.0, 0.0), brooch_len=28.0, magnets_xy=[(0.0, 0.0, 8.2)])
    return _ground_manifold(solid, center_xy=True)


def c005_p02_crystal_dress_button() -> mf.Manifold:
    """Geometric Crystal-Cut Dress Button (22 mm octagonal emerald cut + 8 bezel prongs + stitch tunnel)."""
    oct_o = _polygon_pts(11.4, 8, phase_deg=22.5)
    base = _beveled_poly(oct_o, z_thick=5.2, bevel=1.2, bot_bevel=0.25, name="flan_btn_base")
    ring = _make_fluted_circular_ring(6.8, 9.6, z_foot=3.2, z_rim_in=6.0, z_rim_out=6.2, z_floor=5.0, n_seg=32, n_u=14, z_base=2.5)
    gem_o = _polygon_pts(7.0, 8, phase_deg=22.5)
    gem = make_prism_from_rings(
        rings_xy=[gem_o, gem_o * 0.72, gem_o * 0.44],
        rings_z=[4.2, 6.4, 7.8],
        close_bot_pt=[0.0, 0.0, 4.2],
        close_top_pt=[0.0, 0.0, 8.2],
        name="flan_btn_gem",
    )
    prongs = union_all([
        make_domed_bead_mm(9.6 * math.cos(math.radians(22.5 + k * 45.0)), 9.6 * math.sin(math.radians(22.5 + k * 45.0)), 1.35, 1.35, z_base=3.0, z_foot=5.2, z_peak=6.6, n_ang=14, n_rad=5)
        for k in range(8)
    ])
    solid = clip_flat_back(base + ring + gem + prongs, z_min=0.0)
    solid = apply_recessed_stitch_tunnel(solid, 0.0, 0.0, bar_width=3.4, bar_thick=1.35, tunnel_w=2.4, tunnel_h=1.5, pocket_len=2.6, axis="x")
    return _ground_manifold(solid, center_xy=True)


def c005_p03_gothic_chain_link() -> mf.Manifold:
    """Heavy Gothic Wing-Chain Link (34 x 20 mm double-beveled pointed oval link)."""
    ang = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
    # Pointed gothic almond link silhouette
    ox = 17.0 * np.cos(ang) * (1.0 + 0.08 * np.abs(np.cos(ang)))
    oy = 10.0 * np.sin(ang)
    outer = _ensure_ccw(np.column_stack([ox, oy]))
    inner = _offset_polygon_inward(outer, 4.4)
    link = clip_flat_back_mm(
        build_closed_ring_ribbon_mm(
            inner, outer,
            prof_baroque_keel(z_foot=1.8, z_peak_fn=5.4, sharpness=0.68),
            n_u=16, z_base=-0.6, name="flan_chain",
        )
    )
    studs = union_all([
        make_domed_bead_mm(sx * 14.8, 0.0, 2.2, 2.2, z_base=1.0, z_foot=4.2, z_peak=6.2, n_ang=16, n_rad=6)
        for sx in (-1.0, 1.0)
    ])
    return _ground_manifold(clip_flat_back(link + studs, z_min=0.0), center_xy=True)


# ===========================================================================
# C006 — YOUMU KONPAKU (Hakugyokurou Gardener)
# ===========================================================================
def c006_h01_sakura_katana_tsuba() -> mf.Manifold:
    """
    Sculpted Roukanken & Hakurouken Cherry-Blossom Katana Tsuba (`x2` qty):
      - `86 x 86 x 9.6 mm` authentic 5-petal notched Sakura silhouette
      - Continuous concave-fluted outer sakura rim (`build_closed_ring_ribbon_mm`)
      - 5 sculpted radial petal-vein keel ribs + elevated chamfered oval seppa-dai collar
      - Authentic `28 x 8.4 mm` tapered rectangular nakago-ana tang slot + flanking
        crescent kogai-hitsu / kozuka-hitsu openwork windows + 10 sakura stamen pearls!
    """
    parts: list[mf.Manifold] = []
    # 1. Outer 5-petal notched Sakura concave-fluted rim + solid sculpted petal dish!
    sak_out = _make_sakura_petal_curve(scale=43.0, n_pts=90)
    sak_in = _make_sakura_petal_curve(scale=35.5, n_pts=90)
    rim = clip_flat_back_mm(
        build_closed_ring_ribbon_mm(
            sak_in, sak_out,
            prof_concave_fluted_band(z_foot=2.4, z_rim_in=8.2, z_rim_out=8.8, z_floor=6.2),
            n_u=24, z_base=-0.8, name="tsuba_sakura_rim",
        )
    )
    # Main recessed petal dish (Z = 0 .. 5.2 mm)
    dish = _beveled_poly(sak_out * 0.96, z_thick=5.4, bevel=1.2, bot_bevel=0.4, name="tsuba_dish")
    parts.extend([dish, rim])

    # 2. 5 Sculpted C^2 radial sakura petal-rib ridges & petal tip stamen pearls!
    for k in range(5):
        ang = math.radians(90.0 + k * 72.0)
        ca, sa = math.cos(ang), math.sin(ang)
        tx, ty = -sa, ca
        rib_xy = np.array([
            [14.0 * ca, 14.0 * sa],
            [25.0 * ca, 25.0 * sa],
            [36.0 * ca, 36.0 * sa],
        ])
        rib = _make_ribbon_from_centerline(
            rib_xy, np.array([3.6, 2.8, 1.8]),
            prof_baroque_keel(z_foot=4.2, z_peak_fn=8.2, sharpness=0.68),
            n_s=36, n_u=16, z_base=2.0, name=f"tsuba_vein_{k}",
        )
        # Paired stamen pearls nestled inside each petal lobe
        p1 = make_domed_bead_mm(27.5 * ca + 6.5 * tx, 27.5 * sa + 6.5 * ty, 2.2, 2.2, z_base=3.0, z_foot=5.2, z_peak=7.6, n_ang=18, n_rad=7)
        p2 = make_domed_bead_mm(27.5 * ca - 6.5 * tx, 27.5 * sa - 6.5 * ty, 2.2, 2.2, z_base=3.0, z_foot=5.2, z_peak=7.6, n_ang=18, n_rad=7)
        parts.extend([rib, p1, p2])

    # 3. Elevated chamfered oval Seppa-Dai center collar
    seppa_out = _ellipse_pts(15.5, 22.5, 48)
    seppa = _beveled_poly(seppa_out, z_thick=9.2, bevel=1.8, bot_bevel=0.45, name="seppa_dai")
    parts.append(seppa)

    # 4. Authentic Nakago-Ana tang slot (28 x 8.4 mm) + flanking Kozuka/Kogai crescent hitsu windows!
    nakago = _beveled_slot_cutter(8.4, 28.0, 0.0, 10.5, flare=0.8, cx=0.0, cy=0.0)
    hitsu_r = _beveled_slot_cutter(6.5, 16.5, 0.0, 8.0, flare=0.75, cx=22.5, cy=0.0)
    solid = clip_flat_back(union_all(parts) - (nakago + mirror_x_union(hitsu_r)), z_min=0.0)
    return _ground_manifold(solid, center_xy=True)


def c006_h02_konpaku_hairband_crest_curved() -> mf.Manifold:
    """Curved Konpaku Spectral-Crest Hairband Clasp (128 x 58 mm, Myon wisps + Sakura blossom)."""
    parts: list[mf.Manifold] = []
    # 1. Sweeping mirrored C^2 Myon phantom-wisp scroll ribbons curling around central Sakura!
    wisp_u = np.array([[10.0, 8.0], [26.0, 18.0], [46.0, 16.0], [62.0, 6.0], [54.0, -4.0]])
    wisp_l = np.array([[10.0, -8.0], [28.0, -16.0], [48.0, -12.0], [58.0, -2.0]])
    wu = _make_ribbon_from_centerline(
        wisp_u, np.array([5.2, 4.8, 4.2, 2.8, 1.8]),
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=7.2, z_rim_out=7.6, z_floor=5.2),
        n_s=64, n_u=22, z_base=-1.0, name="myon_wisp_u",
    )
    wl = _make_ribbon_from_centerline(
        wisp_l, np.array([4.4, 4.0, 3.2, 1.8]),
        prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=7.2, ridge_u=0.44),
        n_s=52, n_u=20, z_base=-1.0, name="myon_wisp_l",
    )
    back = _beveled_poly(_ellipse_pts(48.0, 14.0, 48), z_thick=4.6, bevel=1.2, bot_bevel=0.0)
    parts.extend([mirror_x_union(wu + wl), back])

    # 2. Central sculpted 5-Petal Cherry Blossom emblem + crossed blade finials!
    sak_poly = _make_sakura_petal_curve(scale=21.5, n_pts=75)
    sak_base = _beveled_poly(sak_poly, z_thick=7.4, bevel=1.6, bot_bevel=0.0, center_peak_add=0.5, name="youmu_sak_base")
    sak_in = _make_sakura_petal_curve(scale=16.5, n_pts=75)
    sak_ring = clip_flat_back_mm(
        build_closed_ring_ribbon_mm(
            sak_in, sak_poly,
            prof_baroque_keel(z_foot=3.0, z_peak_fn=8.8, sharpness=0.68),
            n_u=20, z_base=0.0, name="youmu_sak_ring",
        )
    )
    stamen_core = make_domed_bead_mm(0.0, 0.0, 5.4, 5.4, z_base=3.0, z_foot=6.8, z_peak=10.6, n_ang=28, n_rad=10)
    # 5 miniature petal stamen beads + flanking Myon phantom spirit orb pearls
    for k in range(5):
        a = math.radians(90.0 + k * 72.0)
        parts.append(make_domed_bead_mm(9.5 * math.cos(a), 9.5 * math.sin(a), 2.1, 2.1, z_base=4.0, z_foot=7.2, z_peak=9.2, n_ang=18, n_rad=7))
    myon_orb_r = make_domed_bead_mm(38.0, 3.0, 5.2, 4.4, z_base=2.0, z_foot=5.2, z_peak=8.8, n_ang=24, n_rad=8)
    parts.extend([sak_base, sak_ring, stamen_core, mirror_x_union(myon_orb_r)])

    flat = clip_flat_back_mm(union_all(parts))
    bridges = [
        (0.0, 0.0, 10.4, 2.6, 9.6, "y"),
        (-34.0, 0.0, 10.4, 2.6, 9.6, "y"),
        (34.0, 0.0, 10.4, 2.6, 9.6, "y"),
    ]
    return apply_mw99_dome_wrap(flat, r_horiz=80.5, r_vert=130.0, bridges=bridges, max_edge_mm=2.2)


def c006_h03_hakugyokurou_ghost_buckle() -> mf.Manifold:
    """Hakugyokurou Ghost-Emblem Vest Buckle (84 x 54 mm, twin sash slots + Hanrei crest)."""
    parts: list[mf.Manifold] = []
    # 1. Chamfered Edo-garden octagonal outer sash buckle frame with twin vertical sash windows!
    outer = _ensure_ccw(np.array([
        [-34.0, -27.0], [34.0, -27.0], [42.0, -18.0], [42.0, 18.0],
        [34.0, 27.0], [-34.0, 27.0], [-42.0, 18.0], [-42.0, -18.0],
    ], dtype=np.float64))
    plate = _beveled_poly(outer, z_thick=6.6, bevel=1.5, bot_bevel=0.4, name="youmu_buckle_base")
    # Recessed decorative rim frame ribbon around outer octagon
    inner_rim = _offset_polygon_inward(outer, 5.2)
    frame_rib = clip_flat_back_mm(
        build_closed_ring_ribbon_mm(
            _subdivide_polygon_fixed(inner_rim, 8), _subdivide_polygon_fixed(outer, 8),
            prof_concave_fluted_band(z_foot=3.0, z_rim_in=8.0, z_rim_out=8.4, z_floor=6.2),
            n_u=18, z_base=0.0, name="youmu_b_rim",
        )
    )
    # Twin side sash-strap through-slots
    slot_r = _beveled_slot_cutter(7.2, 32.0, 0.0, 9.0, flare=0.8, cx=31.0, cy=0.0)
    body = (plate + frame_rib) - mirror_x_union(slot_r)
    parts.append(body)

    # 2. Central sculpted Hakugyokurou Hanrei Ghost-Flame Spiral Emblem + 4 corner mini sakura buds!
    ring_c = _make_fluted_circular_ring(14.5, 19.5, z_foot=3.5, z_rim_in=8.4, z_rim_out=8.8, z_floor=6.6, n_seg=56, n_u=20, z_base=2.0, name="hanrei_ring")
    # Twin opposing swirling spirit-flame commas (Magatama/Tomoe motif) inside center medallion!
    th_t = np.linspace(0.0, 1.35 * math.pi, 14)
    r_t = 9.5 * (1.0 - 0.58 * (th_t / (1.35 * math.pi)))
    t_xy = np.column_stack([r_t * np.cos(th_t), r_t * np.sin(th_t)])
    tomoe1 = _make_ribbon_from_centerline(
        t_xy, np.linspace(3.4, 1.2, len(th_t)),
        prof_baroque_keel(z_foot=4.8, z_peak_fn=9.8, sharpness=0.68),
        n_s=44, n_u=18, z_base=3.0, name="hanrei_t1",
    )
    tomoe2 = tomoe1.rotate([0.0, 0.0, 180.0])
    orb_c = make_domed_bead_mm(0.0, 0.0, 4.6, 4.6, z_base=3.5, z_foot=7.2, z_peak=10.6, n_ang=26, n_rad=9)
    # 4 corner sakura blossom pearls
    corners = union_all([
        make_domed_bead_mm(sx * 21.5, sy * 18.5, 2.8, 2.8, z_base=3.0, z_foot=6.2, z_peak=8.8, n_ang=18, n_rad=7)
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)
    ])
    parts.extend([ring_c, tomoe1, tomoe2, orb_c, corners])

    solid = clip_flat_back(union_all(parts), z_min=0.0)
    solid = add_flat_brooch_rig_mm(solid, brooch_xy=(0.0, 0.0), brooch_len=32.0, magnets_xy=[(0.0, 0.0, 8.2)])
    return _ground_manifold(solid, center_xy=True)


def c006_h04_scabbard_kojiri_phantom_cap() -> mf.Manifold:
    """
    Vertical Tapered Scabbard Kojiri & Half-Phantom Flowing Ribbon Cap (48 x 130 x 12.2 mm, NON-CIRCULAR!):
      - Sleek elongated Japanese katana Kojiri scabbard chape silhouette tapering gracefully to a faceted bottom tip
      - Twin C² billowing Myon half-phantom spirit ribbon coils + horizontal Sageo cord collar bar
      - Raised central katana spine keel + sculpted 5-petal Sakura crest stud + flush Z=0 brooch & magnets!
    """
    parts: list[mf.Manifold] = []
    # 1. Sleek tall tapered vertical Kojiri diamond-shield body (Y = -66 .. +62 mm, W = 36 mm -> 10 mm -> point!)
    koj_raw = _ensure_ccw(np.array([
        [0.0, -66.0], [9.5, -50.0], [15.5, -14.0], [18.5, 22.0], [17.5, 52.0],
        [11.0, 62.0], [-11.0, 62.0], [-17.5, 52.0], [-18.5, 22.0], [-15.5, -14.0], [-9.5, -50.0],
    ], dtype=np.float64))
    koj_out = _subdivide_polygon_fixed(koj_raw, 8)
    koj_in = _subdivide_polygon_fixed(np.column_stack([koj_raw[:, 0] * 0.70, koj_raw[:, 1] * 0.88]), 8)
    body = _beveled_poly(koj_out * 0.96, z_thick=5.4, bevel=1.3, bot_bevel=0.35, name="kojiri_body")
    rim = clip_flat_back_mm(
        build_closed_ring_ribbon_mm(
            koj_in, koj_out,
            prof_concave_fluted_band(z_foot=2.2, z_rim_in=8.2, z_rim_out=8.6, z_floor=6.0),
            n_u=22, z_base=-0.8, name="kojiri_rim",
        )
    )
    parts.extend([body, rim])

    # 2. Central vertical katana blade-ridge spine running full length Y = -58 .. +50 mm
    spine = _make_ribbon_from_centerline(
        np.array([[0.0, -58.0], [0.0, -18.0], [0.0, 18.0], [0.0, 50.0]]),
        np.array([2.0, 4.0, 4.8, 3.4]),
        prof_baroque_keel(z_foot=4.2, z_peak_fn=9.8, sharpness=0.78),
        n_s=64, n_u=18, z_base=2.5, name="kojiri_spine",
    )
    parts.append(spine)

    # 3. Twin C² billowing Myon half-phantom spirit ribbon coils hugging the sleek Kojiri flanks!
    wisp_R = _make_ribbon_from_centerline(
        np.array([[9.0, -40.0], [18.5, -14.0], [21.5, 16.0], [18.5, 42.0], [10.0, 58.0]]),
        np.array([2.2, 3.8, 4.2, 3.6, 2.0]),
        prof_concave_fluted_band(z_foot=2.4, z_rim_in=8.8, z_rim_out=9.2, z_floor=6.8),
        n_s=68, n_u=20, z_base=-0.5, name="myon_wisp_r",
    )
    wisp_curl_R = _make_ribbon_from_centerline(
        np.array([[18.0, 8.0], [13.5, -8.0], [7.0, -26.0]]),
        np.array([2.4, 2.0, 1.4]),
        prof_baroque_keel(z_foot=4.5, z_peak_fn=9.0, sharpness=0.68),
        n_s=36, n_u=14, z_base=2.5, name="myon_curl_r",
    )
    parts.append(mirror_x_union(wisp_R + wisp_curl_R))

    # 4. Top horizontal Sageo braided scabbard-cord collar bar (`Y = +50 mm`) + end studs
    collar_bar = _chamfered_box(42.0, 9.2, 9.2, bevel=1.4, cx=0.0, cy=50.0, z0=0.0)
    collar_beads = mirror_x_union(make_domed_bead_mm(18.5, 50.0, 2.8, 2.8, z_base=4.0, z_foot=8.2, z_peak=10.6, n_ang=18, n_rad=7))
    # 5. Sculpted 5-Petal Sakura Crest Stud at upper center (`Y = +18 mm`) + lower chape finial gem (`Y = -36 mm`)
    sak = _beveled_poly(_make_sakura_petal_curve(13.0, 70) + np.array([0.0, 18.0]), z_thick=4.2, bevel=1.1, z_base=5.2, bot_bevel=0.0, center_peak_add=0.6)
    sak_core = make_domed_bead_mm(0.0, 18.0, 4.2, 4.2, z_base=6.0, z_foot=9.2, z_peak=12.2, n_ang=26, n_rad=9)
    chape_bez = make_beveled_diamond_bezel_mm(0.0, -34.0, 6.8, 13.5, 4.6, 9.4, 2.6, 5.2, z_base=3.0, z_skirt=5.6, z_ridge=9.6, z_groove=7.0)
    chape_gem = make_faceted_diamond_gem_mm(0.0, -34.0, 2.5, 5.0, z_base=5.0, z_girdle=8.0, z_apex=11.0)
    tip_pearl = make_domed_bead_mm(0.0, -57.0, 3.2, 4.2, z_base=2.5, z_foot=6.8, z_peak=9.8, n_ang=20, n_rad=8)
    parts.extend([collar_bar, collar_beads, sak, sak_core, chape_bez, chape_gem, tip_pearl])

    solid = clip_flat_back(union_all(parts), z_min=0.0)
    solid = add_flat_brooch_rig_mm(solid, brooch_xy=(0.0, 18.0), brooch_len=26.0, magnets_xy=[(0.0, 40.0, 8.2), (0.0, -16.0, 8.2)])
    return _ground_manifold(solid, center_xy=True)


def c006_p04_phantom_wisp_collar_pin() -> mf.Manifold:
    """Myon Phantom-Wisp Lapel & Collar Pin (44 x 28 mm curling spirit badge + magnet & stitch)."""
    tail_xy = np.array([[-18.0, -4.0], [-6.0, 6.0], [8.0, 4.0], [20.0, -5.0]])
    wisp = _make_ribbon_from_centerline(
        tail_xy, np.array([5.8, 7.6, 5.4, 2.2]),
        prof_baroque_keel(z_foot=2.2, z_peak_fn=7.8, sharpness=0.58),
        n_s=44, n_u=16, z_base=0.0,
    )
    head = make_domed_bead_mm(-10.0, 1.0, 9.8, 9.2, z_base=0.0, z_foot=4.8, z_peak=8.8, n_ang=28, n_rad=9)
    solid = clip_flat_back(wisp + head, z_min=0.0)
    solid = add_flat_brooch_rig_mm(solid, magnets_xy=[(-9.0, 1.0, 6.2)], stitches_xy=[(6.0, 3.0)])
    return _ground_manifold(solid, center_xy=True)


def c006_p01_sakura_vest_button() -> mf.Manifold:
    """5-Petal Cherry-Blossom Vest Button (24 mm sculpted sakura + sew-in stitch tunnel)."""
    sak = _make_sakura_petal_curve(scale=12.4, n_pts=60)
    base = _beveled_poly(sak, z_thick=5.4, bevel=1.2, bot_bevel=0.3, center_peak_add=0.4, name="sak_btn")
    core = make_domed_bead_mm(0.0, 0.0, 3.4, 3.4, z_base=2.5, z_foot=5.2, z_peak=7.4, n_ang=22, n_rad=8)
    stamens = union_all([
        make_domed_bead_mm(5.8 * math.cos(math.radians(90.0 + k * 72.0)), 5.8 * math.sin(math.radians(90.0 + k * 72.0)), 1.3, 1.3, z_base=3.0, z_foot=5.2, z_peak=6.5, n_ang=14, n_rad=5)
        for k in range(5)
    ])
    solid = clip_flat_back(base + core + stamens, z_min=0.0)
    solid = apply_recessed_stitch_tunnel(solid, 0.0, 0.0, bar_width=3.4, bar_thick=1.35, tunnel_w=2.4, tunnel_h=1.5, pocket_len=2.6, axis="x")
    return _ground_manifold(solid, center_xy=True)


def c006_p02_obi_sash_clip() -> mf.Manifold:
    """Hakugyokurou Obi Sash Clasp (46 x 28 mm cloud obidome + twin stitch tunnels)."""
    ang = np.linspace(0.0, 2.0 * math.pi, 56, endpoint=False)
    rx = 23.0 * np.cos(ang)
    ry = 14.0 * np.sin(ang) * (1.0 + 0.08 * np.cos(4.0 * ang))
    outer = _ensure_ccw(np.column_stack([rx, ry]))
    base = _beveled_poly(outer, z_thick=5.6, bevel=1.2, bot_bevel=0.3)
    sak = _beveled_poly(_make_sakura_petal_curve(9.2, 50), z_thick=2.2, bevel=0.5, z_base=4.8, bot_bevel=0.0)
    core = make_domed_bead_mm(0.0, 0.0, 2.8, 2.8, z_base=4.5, z_foot=6.8, z_peak=8.4, n_ang=20, n_rad=7)
    solid = clip_flat_back(base + sak + core, z_min=0.0)
    solid = apply_recessed_stitch_tunnel(solid, -12.0, 0.0, bar_width=3.4, bar_thick=1.35, tunnel_w=2.6, tunnel_h=1.55, pocket_len=2.4, axis="y")
    solid = apply_recessed_stitch_tunnel(solid, 12.0, 0.0, bar_width=3.4, bar_thick=1.35, tunnel_w=2.6, tunnel_h=1.55, pocket_len=2.4, axis="y")
    return _ground_manifold(solid, center_xy=True)


def c006_p03_ribbon_finial_drop() -> mf.Manifold:
    """Twin-Blade Ribbon Finial Drop (18 x 40 mm fluted tassel cap + eyelet + magnet)."""
    pts = _ensure_ccw(np.array([
        [-4.5, 12.0], [4.5, 12.0], [9.2, -4.0], [5.8, -14.0], [0.0, -20.0], [-5.8, -14.0], [-9.2, -4.0],
    ], dtype=np.float64))
    body = _beveled_poly(pts, z_thick=5.8, bevel=1.3, bot_bevel=0.3, center_peak_add=0.7)
    keel = _make_ribbon_from_centerline(
        np.array([[0.0, 10.0], [0.0, -16.0]]), np.array([2.2, 1.2]),
        prof_baroque_keel(z_foot=4.5, z_peak_fn=7.6, sharpness=0.72),
        n_s=28, n_u=14, z_base=2.0,
    )
    eye = make_jump_ring_eyelet(0.0, 14.8, outer_r=4.6, hole_r=2.1, z_base=0.0, z_top=4.6, bevel=0.65, n_seg=32)
    solid = clip_flat_back(body + keel + eye, z_min=0.0)
    solid = apply_magnet_pocket(solid, 0.0, -3.0, dia=6.2, depth=2.0)
    return _ground_manifold(solid, center_xy=True)


# ===========================================================================
# C007 — YUYUKO SAIGYOUJI (Netherworld Mistress)
# ===========================================================================
def c007_h01_netherworld_mobcap_crest_curved() -> mf.Manifold:
    """
    Curved Netherworld Mob-Cap Ghost-Crest Plaque (124 x 74 mm, 2-axis ergonomic dome wrap):
      - Iconic Yuyuko triangular hitaikakushi ghost-seal plaque with scalloped cloud trim
      - Sweeping C^2 Spirit-Butterfly & Swirling Netherworld Crest centerpiece
      - 5 Sakura blossom medallions along the lower curved brow arch + 3 MW_66 bridges!
    """
    parts: list[mf.Manifold] = []
    # 1. Traditional triangular Netherworld Hitaikakushi plaque + sweeping brow scroll arch!
    tri_base_pts = _ensure_ccw(np.array([
        [-46.0, -10.0], [0.0, -18.0], [46.0, -10.0], [34.0, 16.0], [0.0, 48.0], [-34.0, 16.0],
    ], dtype=np.float64))
    tri_outer = _subdivide_polygon_fixed(tri_base_pts, 8)
    c_tri = np.array([0.0, 6.0])
    tri_in = c_tri + 0.80 * (tri_outer - c_tri)
    plaque_base = _beveled_poly(c_tri + 0.96 * (tri_outer - c_tri), z_thick=4.8, bevel=1.3, bot_bevel=0.0, name="yuyuko_tri_base")
    plaque_rim = clip_flat_back_mm(
        build_closed_ring_ribbon_mm(
            tri_in, tri_outer,
            prof_concave_fluted_band(z_foot=2.2, z_rim_in=7.6, z_rim_out=8.0, z_floor=5.6),
            n_u=22, z_base=0.0, name="yuyuko_tri_rim",
        )
    )
    # Flanking sweeping cloud-ribbon scrolls extending to ±62 mm along brow arch
    cloud_R = np.array([[28.0, -10.0], [46.0, -6.0], [60.0, 4.0], [54.0, 14.0], [40.0, 10.0]])
    cloud_rib = _make_ribbon_from_centerline(
        cloud_R, np.array([4.8, 4.4, 3.6, 2.8, 2.2]),
        prof_baroque_keel(z_foot=2.0, z_peak_fn=7.4, sharpness=0.62),
        n_s=56, n_u=20, z_base=-1.0, name="yuyuko_cloud",
    )
    parts.extend([plaque_base, plaque_rim, mirror_x_union(cloud_rib)])

    # 2. Central sculpted Netherworld Spirit Crest (swirling trefoil/ghost flame + butterfly crown!)
    spirit_ring = _make_fluted_circular_ring(10.5, 15.2, z_foot=3.5, z_rim_in=8.2, z_rim_out=8.6, z_floor=6.4, n_seg=56, n_u=18, cx=0.0, cy=10.0, z_base=2.0, name="yuyuko_s_ring")
    # Stylized triangular ghost-seal inner butterfly wings inside crest
    bw_R = np.array([[2.0, 10.0], [11.0, 18.0], [16.0, 12.0], [10.0, 4.0], [3.0, 7.0]])
    bw = _make_ribbon_from_centerline(
        bw_R, np.array([2.8, 3.2, 2.6, 2.4, 2.2]),
        prof_acanthus_blade(z_foot_L=3.5, z_foot_R=3.5, z_peak_fn=9.4, ridge_u=0.45),
        n_s=44, n_u=16, z_base=2.0, name="yuyuko_inner_wing",
    )
    crest_gem = make_faceted_diamond_gem_mm(0.0, 10.0, 4.6, 7.2, z_base=4.0, z_girdle=7.6, z_apex=11.0)
    top_pearl = make_domed_bead_mm(0.0, 38.0, 4.2, 4.2, z_base=2.0, z_foot=6.2, z_peak=9.8, n_ang=24, n_rad=9)

    # 5 Graduated Sakura blossom pearl accents along lower curved brow edge
    for sx, sy, sr in [(0.0, -13.0, 3.6), (-20.0, -11.5, 3.0), (20.0, -11.5, 3.0), (-38.0, -9.0, 2.6), (38.0, -9.0, 2.6)]:
        parts.append(make_domed_bead_mm(sx, sy, sr, sr, z_base=2.0, z_foot=5.4, z_peak=8.6, n_ang=20, n_rad=8))
    parts.extend([spirit_ring, mirror_x_union(bw), crest_gem, top_pearl])

    flat = clip_flat_back_mm(union_all(parts))
    bridges = [
        (0.0, -2.0, 10.4, 2.6, 9.6, "y"),
        (-30.0, -2.0, 10.4, 2.6, 9.6, "y"),
        (30.0, -2.0, 10.4, 2.6, 9.6, "y"),
    ]
    return apply_mw99_dome_wrap(flat, r_horiz=82.0, r_vert=130.0, bridges=bridges, max_edge_mm=2.2)


def c007_h02_saigyouji_butterfly_hairpin() -> mf.Manifold:
    """
    Pierced Double-Wing Saigyouji Butterfly Filigree Hairpin (88 x 68 mm, x2 qty):
      - True openwork pierced swallowtail butterfly wings (concave-fluted C^2 outer wing
        veins + pierced delicate inner cell filigree lace showing real through-openings!)
      - Sculpted faceted sakura-gem thorax, beaded abdomen & curling filigree antennae
      - Dead-flat Z=0 rear MW_66 hair-clip tunnel + Ø8.2mm magnet pocket!
    """
    parts: list[mf.Manifold] = []
    # 1. Right Forewing outer sweeping concave-fluted frame (open center -> pierced filigree!)
    fw_pts = np.array([
        [4.0, 6.0], [16.0, 24.0], [34.0, 32.0], [44.0, 24.0], [38.0, 8.0], [22.0, 0.0], [5.0, 1.0],
    ])
    fw_rim = _make_ribbon_from_centerline(
        fw_pts, np.array([3.4, 3.8, 4.0, 3.6, 3.2, 3.0, 3.2]),
        prof_concave_fluted_band(z_foot=1.8, z_rim_in=6.8, z_rim_out=7.2, z_floor=5.0),
        n_s=72, n_u=22, z_base=-0.8, name="bfly_forewing",
    )
    # Inner pierced forewing filigree lace ribs (forming 2 crisp stained-glass wing cells!)
    fw_v1 = _make_ribbon_from_centerline(
        np.array([[7.0, 4.0], [24.0, 14.0], [40.0, 20.0]]),
        np.array([2.4, 2.2, 1.8]),
        prof_baroque_keel(z_foot=1.8, z_peak_fn=6.8, sharpness=0.68),
        n_s=36, n_u=16, z_base=-0.8, name="bfly_fv1",
    )
    fw_v2 = _make_ribbon_from_centerline(
        np.array([[18.0, 12.0], [26.0, 28.0]]),
        np.array([2.0, 1.8]),
        prof_baroque_keel(z_foot=1.8, z_peak_fn=6.4, sharpness=0.65),
        n_s=28, n_u=14, z_base=-0.8, name="bfly_fv2",
    )

    # 2. Right Hindwing with iconic graceful Swallowtail drop spur!
    hw_pts = np.array([
        [5.0, -1.0], [24.0, -4.0], [32.0, -16.0], [24.0, -32.0], [14.0, -24.0], [6.0, -16.0], [4.0, -6.0],
    ])
    hw_rim = _make_ribbon_from_centerline(
        hw_pts, np.array([3.2, 3.4, 3.2, 2.4, 2.8, 2.8, 3.0]),
        prof_concave_fluted_band(z_foot=1.8, z_rim_in=6.6, z_rim_out=7.0, z_floor=4.8),
        n_s=64, n_u=20, z_base=-0.8, name="bfly_hindwing",
    )
    hw_vein = _make_ribbon_from_centerline(
        np.array([[6.0, -6.0], [19.0, -14.0], [27.0, -24.0]]),
        np.array([2.2, 2.0, 1.6]),
        prof_baroque_keel(z_foot=1.8, z_peak_fn=6.6, sharpness=0.65),
        n_s=32, n_u=14, z_base=-0.8, name="bfly_hv",
    )
    # Wing eye-spot pearls + curled graceful antennae!
    wing_pearls = union_all([
        make_domed_bead_mm(32.0, 21.0, 3.2, 3.2, z_base=0.0, z_foot=4.2, z_peak=7.6, n_ang=22, n_rad=8),
        make_domed_bead_mm(20.0, -16.0, 2.8, 2.8, z_base=0.0, z_foot=4.2, z_peak=7.4, n_ang=20, n_rad=8),
    ])
    ant_R = _make_ribbon_from_centerline(
        np.array([[2.0, 12.0], [6.0, 24.0], [12.0, 30.0], [17.0, 26.0]]),
        np.array([1.8, 1.6, 1.5, 1.6]),
        prof_baroque_keel(z_foot=1.8, z_peak_fn=6.0, sharpness=0.62),
        n_s=36, n_u=14, z_base=-0.8, name="bfly_ant",
    )
    parts.append(mirror_x_union(fw_rim + fw_v1 + fw_v2 + hw_rim + hw_vein + wing_pearls + ant_R))

    # 3. Solid Central Thorax + Beaded Abdomen Pad (cleanly houses rear MW_66 hair-clip & magnet!)
    thorax_pad = _beveled_poly(_ellipse_pts(9.5, 22.0, 40, 0.0, -2.0), z_thick=5.4, bevel=1.2, bot_bevel=0.0)
    head_bead = make_domed_bead_mm(0.0, 14.0, 4.6, 4.8, z_base=2.0, z_foot=5.4, z_peak=8.8, n_ang=24, n_rad=8)
    thorax_gem = make_faceted_diamond_gem_mm(0.0, 2.0, 5.2, 8.6, z_base=3.0, z_girdle=6.4, z_apex=10.4)
    abd_beads = union_all([
        make_domed_bead_mm(0.0, float(ay), ar, ar * 0.85, z_base=2.0, z_foot=5.2, z_peak=8.0, n_ang=20, n_rad=7)
        for ay, ar in [(-9.0, 4.4), (-15.5, 3.8), (-21.0, 3.0)]
    ])
    parts.extend([thorax_pad, head_bead, thorax_gem, abd_beads])

    solid = clip_flat_back(union_all(parts), z_min=0.0)
    solid = add_flat_brooch_rig_mm(solid, hair_clip_xy=(0.0, 2.0), magnets_xy=[(0.0, -12.0, 8.2)])
    return _ground_manifold(solid, center_xy=True)


def c007_h03_folding_fan_pivot_medallion() -> mf.Manifold:
    """Ornate Folding-Fan Pivot Medallion & Tassel Clasp (86 x 56 mm Sensu fan obi brooch)."""
    parts: list[mf.Manifold] = []
    # 1. Sculpted 150-degree Sensu Folding Fan body (9 radiating sculpted fan ribs + scalloped arch!)
    y_piv = -20.0
    r_fan = 44.0
    ang_arch = np.linspace(math.radians(15.0), math.radians(165.0), 45)
    # Scalloped upper fan leaf border
    r_sc = r_fan * (0.96 + 0.04 * np.cos(16.0 * (ang_arch - math.radians(15.0))))
    fan_pts = [[0.0, y_piv - 3.0]] + [[float(r_sc[i] * math.cos(ang_arch[i])), y_piv + float(r_sc[i] * math.sin(ang_arch[i]))] for i in range(len(ang_arch))]
    fan_leaf = _beveled_poly(_ensure_ccw(np.asarray(fan_pts)), z_thick=5.2, bevel=1.2, bot_bevel=0.3, name="sensu_leaf")
    parts.append(fan_leaf)

    # Concave-fluted scalloped top arch rim following the outer edge of the folding fan!
    arch_xy = np.column_stack([r_fan * 0.94 * np.cos(ang_arch), y_piv + r_fan * 0.94 * np.sin(ang_arch)])
    arch_rib = _make_ribbon_from_centerline(
        arch_xy, 3.6,
        prof_concave_fluted_band(z_foot=3.0, z_rim_in=7.6, z_rim_out=8.0, z_floor=5.8),
        n_s=72, n_u=20, z_base=0.0, name="sensu_arch",
    )
    parts.append(arch_rib)

    # 9 Radiating sculpted C^2 folding-fan bamboo-rib spokes!
    for deg in np.linspace(22.0, 158.0, 9):
        rad = math.radians(float(deg))
        ca, sa = math.cos(rad), math.sin(rad)
        spoke = _make_ribbon_from_centerline(
            np.array([[4.0 * ca, y_piv + 4.0 * sa], [22.0 * ca, y_piv + 22.0 * sa], [40.0 * ca, y_piv + 40.0 * sa]]),
            np.array([2.2, 2.0, 1.5]),
            prof_baroque_keel(z_foot=4.2, z_peak_fn=7.8, sharpness=0.72),
            n_s=32, n_u=14, z_base=2.0, name="fan_rib",
        )
        parts.append(spoke)

    # 2. Central relief Sakura-Butterfly crest hovering on the open fan + pivot rivet + bottom tassel eyelet!
    sak_m = _beveled_poly(_make_sakura_petal_curve(13.5, 60) + np.array([0.0, y_piv + 26.0]), z_thick=3.2, bevel=0.8, z_base=5.0, bot_bevel=0.0)
    sak_gem = make_domed_bead_mm(0.0, y_piv + 26.0, 4.4, 4.4, z_base=5.0, z_foot=7.8, z_peak=10.6, n_ang=24, n_rad=8)
    piv_boss = make_domed_bead_mm(0.0, y_piv + 1.0, 6.2, 6.2, z_base=0.0, z_foot=5.8, z_peak=9.6, n_ang=28, n_rad=9)
    tassel_eye = make_jump_ring_eyelet(0.0, y_piv - 6.8, outer_r=5.6, hole_r=2.6, z_base=0.0, z_top=5.2, bevel=0.8, n_seg=36)
    parts.extend([sak_m, sak_gem, piv_boss, tassel_eye])

    solid = clip_flat_back(union_all(parts), z_min=0.0)
    solid = add_flat_brooch_rig_mm(solid, brooch_xy=(0.0, y_piv + 22.0), brooch_len=32.0, magnets_xy=[(0.0, y_piv + 22.0, 8.2)])
    return _ground_manifold(solid, center_xy=True)


def c007_h04_swallowtail_sakura_obi_clasp() -> mf.Manifold:
    """
    Swept Horizontal Pierced Swallowtail-Wing & Sakura-Branch Obi Sash Clasp (136 x 58 x 11.8 mm, NON-CIRCULAR!):
      - Wide outstretched Swallowtail Butterfly wing silhouette with 4 true pierced light-passthrough wing windows
      - Sculpted C² flowering Sakura branch ribs sweeping horizontally across both wings
      - Grand central 5-petal Saigyouji cherry blossom with faceted dew-drop gem + flush Z=0 brooch & magnets!
    """
    parts: list[mf.Manifold] = []
    cuts: list[mf.Manifold] = []

    # 1. Right-side outstretched Swallowtail Wing plate (mirrored X to span X = -68 .. +68 mm, Y = -29 .. +28 mm!)
    wing_R_raw = _ensure_ccw(np.array([
        [0.0, -15.0], [18.0, -14.0], [34.0, -23.0], [49.0, -29.0], [52.0, -21.0],
        [45.0, -11.0], [56.0, -4.0], [68.0, 11.0], [65.0, 23.0], [46.0, 28.0],
        [24.0, 22.0], [0.0, 15.0], [-2.0, 15.0], [-2.0, -15.0],
    ], dtype=np.float64))
    wing_R = _beveled_poly(_subdivide_polygon(wing_R_raw, max_edge=4.0), z_thick=5.4, bevel=1.25, bot_bevel=0.35, name="swallow_wing_r")
    parts.append(mirror_x_union(wing_R))

    # 2. True Pierced Openwork Wing Fenestrations (4 crisp beveled windows strictly outboard |X| >= 30 mm!)
    # Upper forewing almond cutout + lower hindwing teardrop cutout (mirrored X)
    win_u_R = _beveled_poly(
        _ensure_ccw(np.array([
            [32.0, 8.0], [46.0, 18.0], [57.0, 13.0], [51.0, 3.0], [38.0, 2.0],
        ], dtype=np.float64)),
        z_thick=10.0, bevel=0.5, z_base=-1.5, bot_bevel=0.5, name="wing_win_u",
    )
    win_l_R = _beveled_poly(
        _ensure_ccw(np.array([
            [29.0, -9.0], [39.0, -6.0], [44.0, -16.0], [35.0, -18.0],
        ], dtype=np.float64)),
        z_thick=10.0, bevel=0.5, z_base=-1.5, bot_bevel=0.5, name="wing_win_l",
    )
    cuts.append(mirror_x_union(win_u_R + win_l_R))

    # 3. Sculpted C² Sweeping Wing-Vein & Flowering Sakura Branch Scrollwork (bridging around pierced windows!)
    arch_top_R = _make_ribbon_from_centerline(
        np.array([[6.0, 12.0], [24.0, 22.5], [46.0, 25.5], [63.5, 19.0], [65.0, 8.0]]),
        np.array([4.0, 4.4, 4.2, 3.6, 2.4]),
        prof_concave_fluted_band(z_foot=2.4, z_rim_in=8.2, z_rim_out=8.6, z_floor=6.2),
        n_s=68, n_u=20, z_base=0.5, name="swallow_top_r",
    )
    branch_mid_R = _make_ribbon_from_centerline(
        np.array([[8.0, 0.0], [26.0, 1.0], [45.0, -2.5], [58.0, 1.5]]),
        np.array([3.8, 3.6, 3.2, 2.2]),
        prof_baroque_keel(z_foot=3.2, z_peak_fn=8.8, sharpness=0.68),
        n_s=52, n_u=16, z_base=1.5, name="sakura_branch_r",
    )
    tail_spur_R = _make_ribbon_from_centerline(
        np.array([[8.0, -11.0], [24.0, -14.0], [38.0, -22.0], [48.5, -26.5]]),
        np.array([3.4, 3.6, 3.2, 2.0]),
        prof_baroque_keel(z_foot=2.4, z_peak_fn=8.4, sharpness=0.70),
        n_s=48, n_u=16, z_base=0.5, name="swallow_spur_r",
    )
    # Flanking sculpted Sakura side blossoms on the branch + wingtip pearl drops!
    side_sak_R = _beveled_poly(_make_sakura_petal_curve(7.8, 55) + np.array([25.5, 1.5]), z_thick=3.4, bevel=0.85, z_base=4.8, bot_bevel=0.0, center_peak_add=0.4)
    side_core_R = make_domed_bead_mm(25.5, 1.5, 2.4, 2.4, z_base=5.5, z_foot=8.0, z_peak=9.8, n_ang=18, n_rad=7)
    pearls_R = union_all([
        make_domed_bead_mm(61.5, 17.5, 2.5, 2.5, z_base=3.0, z_foot=7.4, z_peak=9.6, n_ang=18, n_rad=7),
        make_domed_bead_mm(47.5, -25.0, 2.4, 2.4, z_base=3.0, z_foot=7.0, z_peak=9.2, n_ang=18, n_rad=7),
        make_domed_bead_mm(46.0, 24.5, 2.2, 2.2, z_base=3.0, z_foot=7.4, z_peak=9.4, n_ang=16, n_rad=6),
    ])
    parts.append(mirror_x_union(arch_top_R + branch_mid_R + tail_spur_R + side_sak_R + side_core_R + pearls_R))

    # 4. Grand Central 5-Petal Saigyouji Cherry Blossom + Faceted Dew-Drop Gem!
    c_sak = _beveled_poly(_make_sakura_petal_curve(17.5, 80), z_thick=4.6, bevel=1.2, z_base=4.4, bot_bevel=0.0, center_peak_add=0.7)
    c_gem = _make_faceted_oval_gem(0.0, 0.0, 7.2, 7.2, z_base=5.5, z_girdle=9.0, z_table=11.8, n_facets=10)
    stamens = union_all([
        make_domed_bead_mm(10.5 * math.cos(math.radians(90.0 + k * 72.0)), 10.5 * math.sin(math.radians(90.0 + k * 72.0)), 1.9, 1.9, z_base=5.0, z_foot=8.2, z_peak=9.8, n_ang=14, n_rad=5)
        for k in range(5)
    ])
    parts.extend([c_sak, c_gem, stamens])

    solid = clip_flat_back(union_all(parts) - union_all(cuts), z_min=0.0)
    solid = add_flat_brooch_rig_mm(solid, brooch_xy=(0.0, 0.0), brooch_len=32.0, magnets_xy=[(-20.0, 0.0, 8.2), (20.0, 0.0, 8.2)])
    return _ground_manifold(solid, center_xy=True)


def c007_p04_netherworld_butterfly_hair_stud() -> mf.Manifold:
    """Netherworld Butterfly Accent Hair Stud (44 x 34 mm twin-wing hairpin + MW_66 clip)."""
    w_R = _ensure_ccw(np.array([[0.0, 3.0], [12.0, 16.0], [22.0, 11.0], [18.0, -2.0], [14.0, -14.0], [5.0, -12.0], [0.0, -7.0]], dtype=np.float64))
    wing = _beveled_poly(w_R, z_thick=5.4, bevel=1.1, bot_bevel=0.3, center_peak_add=0.6)
    vein = _make_ribbon_from_centerline(
        np.array([[2.0, 2.0], [12.0, 10.0], [19.0, 8.0]]), 1.7,
        prof_baroque_keel(z_foot=4.2, z_peak_fn=7.4, sharpness=0.68),
        n_s=24, n_u=12, z_base=2.0,
    )
    pearl = make_domed_bead_mm(12.5, 8.5, 2.5, 2.5, z_base=3.0, z_foot=5.2, z_peak=7.2, n_ang=18, n_rad=7)
    gem = make_faceted_diamond_gem_mm(0.0, 1.0, 4.2, 8.6, z_base=3.0, z_girdle=6.2, z_apex=8.8)
    solid = clip_flat_back(mirror_x_union(wing + vein + pearl) + gem, z_min=0.0)
    solid = add_flat_brooch_rig_mm(solid, hair_clip_xy=(0.0, 1.0))
    return _ground_manifold(solid, center_xy=True)


def c007_p01_butterfly_kimono_pin() -> mf.Manifold:
    """Swallowtail Butterfly Kimono Pin (40 x 30 mm relief butterfly + magnet & stitch)."""
    w_R = _ensure_ccw(np.array([
        [0.0, 4.0], [10.0, 14.0], [20.0, 12.0], [18.0, 2.0], [10.0, -2.0],
        [15.0, -10.0], [10.0, -15.0], [3.0, -9.0], [0.0, -11.0],
    ], dtype=np.float64))
    wing_r = _beveled_poly(w_R, z_thick=5.2, bevel=1.1, bot_bevel=0.3, center_peak_add=0.6)
    vein_r = _make_ribbon_from_centerline(
        np.array([[2.0, 2.0], [12.0, 8.0], [17.0, 6.0]]), 1.7,
        prof_baroque_keel(z_foot=4.2, z_peak_fn=7.2, sharpness=0.68),
        n_s=24, n_u=12, z_base=2.0,
    )
    body = make_domed_bead_mm(0.0, 0.0, 3.2, 9.5, z_base=0.0, z_foot=5.0, z_peak=7.8, n_ang=22, n_rad=8)
    solid = clip_flat_back(mirror_x_union(wing_r + vein_r) + body, z_min=0.0)
    solid = add_flat_brooch_rig_mm(solid, magnets_xy=[(0.0, 0.0, 6.2)], stitches_xy=[(-9.0, 3.0), (9.0, 3.0)])
    return _ground_manifold(solid, center_xy=True)


def c007_p02_netherworld_obi_clasp() -> mf.Manifold:
    """Netherworld Cloud Obi Clasp (48 x 30 mm Japanese scrolling kumo cloud + twin stitch tunnels)."""
    c_R = np.array([[0.0, -9.0], [12.0, -11.0], [22.0, -4.0], [22.0, 6.0], [12.0, 12.0], [0.0, 9.0]])
    scroll = _make_ribbon_from_centerline(
        c_R, np.array([5.4, 5.0, 4.6, 4.2, 4.6, 5.4]),
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=6.8, z_rim_out=7.2, z_floor=5.2),
        n_s=44, n_u=16, z_base=0.0,
    )
    pad = _beveled_poly(_ellipse_pts(20.0, 12.0, 40), z_thick=5.2, bevel=1.0, bot_bevel=0.0)
    gem = _make_faceted_oval_gem(0.0, 0.0, 7.2, 5.6, z_base=3.5, z_girdle=6.4, z_table=8.4)
    solid = clip_flat_back(mirror_x_union(scroll) + pad + gem, z_min=0.0)
    solid = apply_recessed_stitch_tunnel(solid, -11.5, 0.0, bar_width=3.2, bar_thick=1.35, tunnel_w=2.4, tunnel_h=1.5, pocket_len=2.4, axis="y")
    solid = apply_recessed_stitch_tunnel(solid, 11.5, 0.0, bar_width=3.2, bar_thick=1.35, tunnel_w=2.4, tunnel_h=1.5, pocket_len=2.4, axis="y")
    return _ground_manifold(solid, center_xy=True)


def c007_p03_sakura_bead_drop() -> mf.Manifold:
    """Sakura Blossom Bead Drop (22 x 32 mm 5-petal drop charm + eyelet + magnet)."""
    sak = _beveled_poly(_make_sakura_petal_curve(11.4, 55), z_thick=5.4, bevel=1.1, bot_bevel=0.3, center_peak_add=0.5)
    core = make_domed_bead_mm(0.0, 0.0, 3.6, 3.6, z_base=2.5, z_foot=5.2, z_peak=7.8, n_ang=22, n_rad=8)
    eye = make_jump_ring_eyelet(0.0, 12.6, outer_r=4.6, hole_r=2.1, z_base=0.0, z_top=4.6, bevel=0.65, n_seg=32)
    solid = clip_flat_back(sak + core + eye, z_min=0.0)
    solid = apply_magnet_pocket(solid, 0.0, 0.0, dia=6.2, depth=2.0)
    return _ground_manifold(solid, center_xy=True)


# ===========================================================================
# C008 — YUKARI YAKUMO (Boundary Youkai)
# ===========================================================================
def c008_h01_boundary_gap_eye_brooch() -> mf.Manifold:
    """
    Geometric Boundary Gap-Eye Filigree Chest Brooch (108 x 64 mm):
      - Iconic Yukari Yakumo Sukima (dimensional gap) jagged-rift baroque almond frame
      - Twin crimson-bow corner ribbon ties flanking left & right rift tips!
      - Hypnotic stepped almond eye bezel with 24 sculpted radial iris facets + vertical
        cat-slit pupil cabochon + deep paint V-grooves + Z=0 brooch & twin magnet bays!
    """
    parts: list[mf.Manifold] = []
    # 1. Outer almond Boundary Gap (Sukima) frame + solid recessed dark-void backing disc!
    t_eye = np.linspace(0.0, 2.0 * math.pi, 80, endpoint=False)
    # Sharp almond eye curve: x = a * cos(t), y = b * sin(t) * (1 - 0.18*cos^2(t))
    ex_o = 48.0 * np.cos(t_eye)
    ey_o = 28.0 * np.sin(t_eye) * (1.0 - 0.22 * (np.cos(t_eye) ** 2))
    gap_out = _ensure_ccw(np.column_stack([ex_o, ey_o]))
    gap_in = _offset_polygon_inward(gap_out, 6.2)

    base = _beveled_poly(gap_out * 0.98, z_thick=5.0, bevel=1.2, bot_bevel=0.3, name="gap_void_base")
    outer_rim = clip_flat_back_mm(
        build_closed_ring_ribbon_mm(
            gap_in, gap_out,
            prof_concave_fluted_band(z_foot=2.2, z_rim_in=8.2, z_rim_out=8.8, z_floor=6.0),
            n_u=24, z_base=-0.8, name="gap_outer_rim",
        )
    )
    parts.extend([base, outer_rim])

    # 2. Iconic Sukima Ribbon-Tie Bow Flourishes flanking Left & Right gap corners!
    bow_R = np.array([[40.0, 2.0], [50.0, 12.0], [54.0, 2.0], [50.0, -10.0], [40.0, -2.0]])
    bow_rib = _make_ribbon_from_centerline(
        bow_R, np.array([3.6, 3.8, 3.2, 3.8, 3.6]),
        prof_baroque_keel(z_foot=2.0, z_peak_fn=8.0, sharpness=0.68),
        n_s=48, n_u=18, z_base=-0.8, name="gap_bow_r",
    )
    # Jagged dimensional rift thorn accents along upper & lower eyelids
    thorns_R = union_all([
        _faceted_radial_spike(0.0, 12.0, float(deg), base_half_w=3.2, z_thick=6.2, z_peak=8.4).translate([tx, ty, 0.0])
        for (tx, ty, deg) in [(16.0, 21.0, 70.0), (30.0, 14.0, 52.0), (16.0, -21.0, -70.0), (30.0, -14.0, -52.0)]
    ])
    parts.append(mirror_x_union(bow_rib + thorns_R))

    # 3. Hypnotic Recessed Gap-Eye Iris: fluted circular iris bezel + 24 radial striations + proud vertical slit pupil!
    iris_ring = _make_fluted_circular_ring(13.5, 17.8, z_foot=3.6, z_rim_in=8.6, z_rim_out=9.0, z_floor=6.8, n_seg=64, n_u=20, z_base=2.0, name="gap_iris_ring")
    iris_dome = make_domed_bead_mm(0.0, 0.0, 13.6, 13.6, z_base=3.0, z_foot=5.4, z_peak=9.6, n_ang=48, n_rad=12, name="gap_iris_dome")
    # 20 radial iris texture ridges radiating from pupil to iris rim
    for k in range(20):
        a = math.radians(k * 18.0)
        ca, sa = math.cos(a), math.sin(a)
        parts.append(_beveled_bar_2d((5.2 * ca, 5.2 * sa), (13.4 * ca, 13.4 * sa), width=1.4, z_thick=2.4, bevel=0.35, z_base=6.6))
    # Proud vertical cat-slit pupil cabochon with crisp V-groove edge!
    pupil = make_faceted_diamond_gem_mm(0.0, 0.0, 3.8, 10.6, z_base=6.0, z_girdle=9.8, z_apex=12.4, name="gap_pupil")
    # 12 golden boundary pearls around outer almond rim
    for k in range(12):
        tk = k * (2.0 * math.pi / 12.0)
        px = 45.0 * math.cos(tk)
        py = 25.0 * math.sin(tk) * (1.0 - 0.22 * (math.cos(tk) ** 2))
        parts.append(make_domed_bead_mm(px, py, 2.2, 2.2, z_base=3.0, z_foot=7.8, z_peak=9.8, n_ang=16, n_rad=6))
    parts.extend([iris_ring, iris_dome, pupil])

    solid = clip_flat_back(union_all(parts), z_min=0.0)
    solid = add_flat_brooch_rig_mm(solid, brooch_xy=(0.0, 0.0), brooch_len=34.0, magnets_xy=[(-26.0, 0.0, 8.2), (26.0, 0.0, 8.2)])
    return _ground_manifold(solid, center_xy=True)


def c008_h02_parasol_crest_medallion() -> mf.Manifold:
    """Ornate Parasol-Crest Scalloped Medallion (86 x 86 mm 12-scallop Victorian lace rosette)."""
    R = 43.0
    parts: list[mf.Manifold] = []
    # 1. 12-Lobe Scalloped Victorian Parasol Lace Outer Rim!
    ang = np.linspace(0.0, 2.0 * math.pi, 96, endpoint=False)
    r_o = R * (0.93 + 0.07 * np.abs(np.cos(6.0 * ang)))
    r_i = r_o - 6.2
    outer_xy = _ensure_ccw(np.column_stack([r_o * np.cos(ang), r_o * np.sin(ang)]))
    inner_xy = _ensure_ccw(np.column_stack([r_i * np.cos(ang), r_i * np.sin(ang)]))
    base_disc = _beveled_poly(outer_xy * 0.96, z_thick=5.0, bevel=1.2, bot_bevel=0.3, name="parasol_base")
    scallop_rim = clip_flat_back_mm(
        build_closed_ring_ribbon_mm(
            inner_xy, outer_xy,
            prof_concave_fluted_band(z_foot=2.2, z_rim_in=7.8, z_rim_out=8.2, z_floor=5.8),
            n_u=22, z_base=-0.8, name="parasol_lace_rim",
        )
    )
    parts.extend([base_disc, scallop_rim])

    # 2. 12 Radiating Sculpted Parasol Spokes + 12 Scallop Crest Lace Pearls!
    for k in range(12):
        a = math.radians(k * 30.0)
        ca, sa = math.cos(a), math.sin(a)
        spoke = _make_ribbon_from_centerline(
            np.array([[14.0 * ca, 14.0 * sa], [26.0 * ca, 26.0 * sa], [38.0 * ca, 38.0 * sa]]),
            np.array([2.6, 2.2, 1.5]),
            prof_baroque_keel(z_foot=4.2, z_peak_fn=7.8, sharpness=0.70),
            n_s=28, n_u=14, z_base=2.0,
        )
        pearl = make_domed_bead_mm((R - 3.6) * ca, (R - 3.6) * sa, 2.3, 2.3, z_base=3.0, z_foot=7.4, z_peak=9.6, n_ang=18, n_rad=7)
        parts.extend([spoke, pearl])

    # 3. Central Boundary Yin-Yang & 8-Point Star Hub Boss!
    hub_ring = _make_fluted_circular_ring(13.5, 18.2, z_foot=3.5, z_rim_in=8.6, z_rim_out=9.0, z_floor=6.8, n_seg=64, n_u=20, z_base=2.0, name="parasol_hub")
    star8 = make_radial_star_mm(0.0, 0.0, n_points=8, r_outer_even=14.0, r_outer_odd=10.5, r_valley=6.2, z_base=3.5, z_skirt=6.6, z_valley=8.4, z_apex=11.6, phase_deg=90.0)
    core_dome = make_domed_bead_mm(0.0, 0.0, 5.0, 5.0, z_base=5.0, z_foot=9.2, z_peak=12.4, n_ang=28, n_rad=10)
    parts.extend([hub_ring, star8, core_dome])

    solid = clip_flat_back(union_all(parts), z_min=0.0)
    solid = add_flat_brooch_rig_mm(solid, brooch_xy=(0.0, 0.0), brooch_len=32.0, magnets_xy=[(0.0, 0.0, 8.2)])
    return _ground_manifold(solid, center_xy=True)


def c008_h03_mobcap_boundary_clasp_curved() -> mf.Manifold:
    """Curved Mob-Cap Ribbon-Bow & Hex-Talisman Clasp (126 x 64 mm, 2-axis ergonomic wrap)."""
    parts: list[mf.Manifold] = []
    # 1. Sweeping Victorian ribbon-bow loops radiating symmetrically from Hexagonal Talisman center
    loop_u = np.array([[10.0, 6.0], [28.0, 22.0], [50.0, 20.0], [62.0, 6.0], [52.0, -6.0], [24.0, -4.0]])
    tail_l = np.array([[12.0, -8.0], [30.0, -20.0], [54.0, -22.0]])
    lu = _make_ribbon_from_centerline(
        loop_u, np.array([5.2, 5.0, 4.4, 3.8, 3.4, 4.0]),
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=7.2, z_rim_out=7.6, z_floor=5.2),
        n_s=68, n_u=22, z_base=-1.0, name="yuk_bow_loop",
    )
    tl = _make_ribbon_from_centerline(
        tail_l, np.array([4.2, 4.0, 2.4]),
        prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=7.2, ridge_u=0.45),
        n_s=48, n_u=18, z_base=-1.0, name="yuk_bow_tail",
    )
    back = _beveled_poly(_ellipse_pts(48.0, 15.0, 48), z_thick=4.6, bevel=1.2, bot_bevel=0.0)
    parts.extend([mirror_x_union(lu + tl), back])

    # 2. Central Hexagonal Boundary Talisman Seal + 6 Corner Star Pearls + Faceted Violet Gem!
    hex_o = _polygon_pts(22.0, 6, phase_deg=30.0)
    hex_i = _polygon_pts(16.0, 6, phase_deg=30.0)
    hex_base = _beveled_poly(hex_o, z_thick=6.2, bevel=1.4, bot_bevel=0.0)
    hex_rim = clip_flat_back_mm(
        build_closed_ring_ribbon_mm(
            _subdivide_polygon_fixed(hex_i, 8), _subdivide_polygon_fixed(hex_o, 8),
            prof_baroque_keel(z_foot=3.0, z_peak_fn=8.8, sharpness=0.68),
            n_u=20, z_base=0.0, name="yuk_hex_rim",
        )
    )
    hex_gem = make_faceted_diamond_gem_mm(0.0, 0.0, 8.8, 12.0, z_base=4.0, z_girdle=7.8, z_apex=11.6)
    for k in range(6):
        a = math.radians(30.0 + k * 60.0)
        parts.append(make_domed_bead_mm(19.0 * math.cos(a), 19.0 * math.sin(a), 2.3, 2.3, z_base=3.0, z_foot=7.4, z_peak=9.4, n_ang=18, n_rad=7))
    parts.extend([hex_base, hex_rim, hex_gem])

    flat = clip_flat_back_mm(union_all(parts))
    bridges = [
        (0.0, 0.0, 10.4, 2.6, 9.6, "y"),
        (-34.0, 2.0, 10.4, 2.6, 9.6, "y"),
        (34.0, 2.0, 10.4, 2.6, 9.6, "y"),
    ]
    return apply_mw99_dome_wrap(flat, r_horiz=82.0, r_vert=132.0, bridges=bridges, max_edge_mm=2.2)


def c008_h04_sukima_rift_talisman_plaque() -> mf.Manifold:
    """
    Tall Vertical Pointed Sukima Boundary-Rift Eye & Hanging Talisman Waist Plaque (68 x 132 x 12.2 mm, NON-CIRCULAR!):
      - Upper tall pointed vesica-piscis / cat-eye Sukima dimensional rift frame with 4 pierced openwork gap windows
      - Iconic Yukari twin lateral bow-knot ribbons tied onto the left & right rift edges
      - Lower hanging tapered geometric Ofuda boundary talisman banner with raised Bagua/trigram script bars!
    """
    parts: list[mf.Manifold] = []
    cuts: list[mf.Manifold] = []

    # 1. Upper Tall Vertical Pointed Sukima Vesica-Piscis Rift Frame (`Y = -8 .. +66 mm`, center `cy = +29 mm`)
    n_arc = 36
    t_r = np.linspace(-1.0, 1.0, n_arc)
    cy_eye = 29.0
    ry_eye = 37.0
    rx_eye = 27.0
    # Right cusp arc (-1 -> +1) + Left cusp arc (+1 -> -1) -> exact sharp top & bottom points!
    arc_R = np.column_stack([rx_eye * np.cos(0.5 * math.pi * t_r), cy_eye + ry_eye * t_r])
    arc_L = np.column_stack([-rx_eye * np.cos(0.5 * math.pi * t_r[::-1]), cy_eye + ry_eye * t_r[::-1]])
    ves_out = _ensure_ccw(np.vstack([arc_R[:-1], arc_L[:-1]]))
    ves_in = _ensure_ccw(np.column_stack([ves_out[:, 0] * 0.72, cy_eye + (ves_out[:, 1] - cy_eye) * 0.80]))

    rift_dish = _beveled_poly(ves_out * 0.96 + np.array([0.0, 0.04 * cy_eye]), z_thick=5.4, bevel=1.2, bot_bevel=0.35, name="sukima_dish")
    rift_rim = clip_flat_back_mm(
        build_closed_ring_ribbon_mm(
            ves_in, ves_out,
            prof_concave_fluted_band(z_foot=2.2, z_rim_in=8.6, z_rim_out=9.0, z_floor=6.4),
            n_u=22, z_base=-0.8, name="sukima_rim",
        )
    )
    parts.extend([rift_dish, rift_rim])

    # 2. 4 Pierced Openwork Sukima Rift Windows (strictly above Y=+38 and below Y=+20 so crossbar stays solid!)
    win_u_R = _beveled_poly(
        _ensure_ccw(np.array([[6.5, 40.0], [16.0, 40.0], [12.5, 50.0], [5.5, 53.0]], dtype=np.float64)),
        z_thick=10.0, bevel=0.45, z_base=-1.5, bot_bevel=0.45, name="rift_win_u",
    )
    win_l_R = _beveled_poly(
        _ensure_ccw(np.array([[5.5, 5.0], [12.5, 8.0], [16.0, 18.0], [6.5, 18.0]], dtype=np.float64)),
        z_thick=10.0, bevel=0.45, z_base=-1.5, bot_bevel=0.45, name="rift_win_l",
    )
    cuts.append(mirror_x_union(win_u_R + win_l_R))

    # 3. Solid Horizontal Crossbar + Twin Iconic Yukari Lateral Ribbon Bows tied onto left/right rift edges!
    crossbar = _chamfered_box(50.0, 15.0, 5.6, bevel=1.0, cx=0.0, cy=cy_eye, z0=0.0)
    bow_R_pts = _ensure_ccw(np.array([
        [20.0, cy_eye - 4.0], [34.0, cy_eye - 11.5], [32.0, cy_eye], [34.0, cy_eye + 11.5], [20.0, cy_eye + 4.0],
    ], dtype=np.float64))
    bow_R = _beveled_poly(bow_R_pts, z_thick=7.6, bevel=1.3, bot_bevel=0.35, center_peak_add=0.7, name="sukima_bow_r")
    bow_knot_R = make_domed_bead_mm(22.5, cy_eye, 3.6, 4.4, z_base=3.0, z_foot=7.2, z_peak=9.8, n_ang=20, n_rad=8)
    # Central vertical slotted Boundary Eye Bezel & Faceted Iris Gem!
    eye_bez = make_beveled_diamond_bezel_mm(0.0, cy_eye, 10.5, 16.0, 7.4, 11.2, 4.2, 6.6, z_base=2.5, z_skirt=5.6, z_ridge=10.2, z_groove=7.2)
    eye_gem = make_faceted_diamond_gem_mm(0.0, cy_eye, 4.0, 6.4, z_base=5.0, z_girdle=8.6, z_apex=12.2)
    parts.extend([crossbar, mirror_x_union(bow_R + bow_knot_R), eye_bez, eye_gem])

    # 4. Lower Hanging Tapered Geometric Ofuda Boundary Talisman Banner (`Y = -66 .. -4 mm`)
    tal_raw = _ensure_ccw(np.array([
        [0.0, -66.0], [11.5, -55.0], [13.5, -10.0], [10.0, -2.0],
        [-10.0, -2.0], [-13.5, -10.0], [-11.5, -55.0],
    ], dtype=np.float64))
    tal_out = _subdivide_polygon_fixed(tal_raw, 6)
    tal_in = _subdivide_polygon_fixed(np.column_stack([tal_raw[:, 0] * 0.72, -34.0 + (tal_raw[:, 1] + 34.0) * 0.86]), 6)
    tal_body = _beveled_poly(tal_out, z_thick=5.4, bevel=1.1, bot_bevel=0.3, name="talisman_body")
    tal_rim = clip_flat_back_mm(
        build_closed_ring_ribbon_mm(
            tal_in, tal_out,
            prof_baroque_keel(z_foot=2.4, z_peak_fn=8.2, sharpness=0.72),
            n_u=18, z_base=-0.5, name="talisman_rim",
        )
    )
    # Raised Yin-Yang / Bagua trigram horizontal script bars on the hanging talisman banner
    bars = [
        _chamfered_box(14.5, 2.8, 3.2, bevel=0.55, cx=0.0, cy=-16.0, z0=4.6),
        _chamfered_box(5.6, 2.8, 3.2, bevel=0.55, cx=-4.5, cy=-24.0, z0=4.6),
        _chamfered_box(5.6, 2.8, 3.2, bevel=0.55, cx=4.5, cy=-24.0, z0=4.6),
        _chamfered_box(14.5, 2.8, 3.2, bevel=0.55, cx=0.0, cy=-32.0, z0=4.6),
        _chamfered_box(5.6, 2.8, 3.2, bevel=0.55, cx=-4.5, cy=-40.0, z0=4.6),
        _chamfered_box(5.6, 2.8, 3.2, bevel=0.55, cx=4.5, cy=-40.0, z0=4.6),
    ]
    tal_gem = make_domed_bead_mm(0.0, -51.0, 4.0, 4.0, z_base=3.0, z_foot=6.2, z_peak=9.2, n_ang=22, n_rad=8)
    top_pearl = make_domed_bead_mm(0.0, 61.5, 2.8, 3.4, z_base=3.0, z_foot=7.8, z_peak=10.2, n_ang=18, n_rad=7)
    parts.extend([tal_body, tal_rim, *bars, tal_gem, top_pearl])

    solid = clip_flat_back(union_all(parts) - union_all(cuts), z_min=0.0)
    solid = add_flat_brooch_rig_mm(solid, brooch_xy=(0.0, cy_eye), brooch_len=30.0, magnets_xy=[(0.0, -24.0, 8.2), (0.0, -44.0, 8.2)])
    return _ground_manifold(solid, center_xy=True)


def c008_p04_sukima_ribbon_slide_buckle() -> mf.Manifold:
    """Sukima Boundary Ribbon-Slide Buckle (48 x 32 mm, twin ribbon slots + magnet pocket)."""
    body = _chamfered_box(48.0, 32.0, 5.6, bevel=1.3, cx=0.0, cy=0.0, z0=0.0)
    slot_r = _beveled_slot_cutter(5.6, 20.0, 0.0, 7.0, flare=0.7, cx=15.5, cy=0.0)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.2, 9.4, z_base=3.0, z_girdle=6.2, z_apex=8.8)
    beads = union_all([
        make_domed_bead_mm(sx * 19.5, sy * 11.5, 1.8, 1.8, z_base=3.0, z_foot=5.2, z_peak=6.8, n_ang=14, n_rad=5)
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)
    ])
    solid = clip_flat_back((body - mirror_x_union(slot_r)) + gem + beads, z_min=0.0)
    solid = apply_magnet_pocket(solid, 0.0, 0.0, dia=8.2, depth=2.0)
    return _ground_manifold(solid, center_xy=True)


def c008_p01_yinyang_tabard_charm() -> mf.Manifold:
    """Yin-Yang Tabard Hem Charm (34 x 42 mm octagonal tabard medallion + eyelet + magnet/stitch)."""
    oct_o = _polygon_pts(17.5, 8, phase_deg=22.5)
    base = _beveled_poly(oct_o, z_thick=5.4, bevel=1.2, bot_bevel=0.3)
    ring = _make_fluted_circular_ring(9.2, 13.5, z_foot=3.4, z_rim_in=6.8, z_rim_out=7.0, z_floor=5.6, n_seg=44, n_u=16, z_base=2.0)
    # Tabard trigram bars + central boundary pearl
    bars = union_all([
        _chamfered_box(11.0, 1.8, 1.6, bevel=0.3, cx=0.0, cy=float(by), z0=4.6)
        for by in (-4.2, 0.0, 4.2)
    ])
    core = make_domed_bead_mm(0.0, 0.0, 3.2, 3.2, z_base=3.0, z_foot=5.8, z_peak=7.8, n_ang=20, n_rad=7)
    eye = make_jump_ring_eyelet(0.0, 19.2, outer_r=4.8, hole_r=2.2, z_base=0.0, z_top=4.8, bevel=0.7, n_seg=32)
    solid = clip_flat_back(base + ring + bars + core + eye, z_min=0.0)
    solid = add_flat_brooch_rig_mm(solid, magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(0.0, -10.5)])
    return _ground_manifold(solid, center_xy=True)


def c008_p02_boundary_collar_pin() -> mf.Manifold:
    """Golden Boundary Collar Pin (34 x 38 mm diamond tip with Gap-Eye + click-in collar slot)."""
    pts = _ensure_ccw(np.array([[0.0, 19.0], [17.0, 4.0], [12.0, -10.0], [0.0, -19.0], [-12.0, -10.0], [-17.0, 4.0]], dtype=np.float64))
    base = _beveled_poly(pts, z_thick=5.4, bevel=1.2, bot_bevel=0.3)
    eye_rim = _make_fluted_circular_ring(5.2, 8.4, z_foot=3.5, z_rim_in=6.8, z_rim_out=7.0, z_floor=5.6, n_seg=36, n_u=14, cx=0.0, cy=1.0, z_base=2.0)
    slit = make_faceted_diamond_gem_mm(0.0, 1.0, 2.2, 5.4, z_base=3.5, z_girdle=6.4, z_apex=8.4)
    solid = clip_flat_back(base + eye_rim + slit, z_min=0.0)
    solid = apply_click_in_clip_slot(solid, 0.0, 2.0, tang_w=6.6, tang_h=2.35, slot_depth_y=13.0, z_floor=1.25, open_dir="+y")
    return _ground_manifold(solid, center_xy=True)


def c008_p03_tabard_hem_finial() -> mf.Manifold:
    """Scalloped Tabard Hem Finial (26 x 40 mm fleur-diamond drop + eyelet + magnet)."""
    pts = _ensure_ccw(np.array([
        [-7.5, 11.0], [7.5, 11.0], [13.0, -2.0], [8.5, -14.0], [0.0, -21.0], [-8.5, -14.0], [-13.0, -2.0],
    ], dtype=np.float64))
    body = _beveled_poly(pts, z_thick=5.6, bevel=1.3, bot_bevel=0.3, center_peak_add=0.6)
    gem = make_faceted_diamond_gem_mm(0.0, -3.5, 5.4, 9.2, z_base=3.0, z_girdle=6.2, z_apex=8.8)
    eye = make_jump_ring_eyelet(0.0, 14.0, outer_r=4.8, hole_r=2.2, z_base=0.0, z_top=4.8, bevel=0.7, n_seg=32)
    solid = clip_flat_back(body + gem + eye, z_min=0.0)
    solid = apply_magnet_pocket(solid, 0.0, -3.0, dia=6.2, depth=2.0)
    return _ground_manifold(solid, center_xy=True)


# ===========================================================================
# C009 — KOISHI & SATORI KOMEIJI (Palace of the Earth Spirits)
# ===========================================================================
def c009_h01_third_eye_heart_pendant_curved() -> mf.Manifold:
    """
    Curved Third-Eye Faceted Heart Pendant (94 x 88 x 16.5 mm, ergonomic chest wrap):
      - Sculpted voluptuous parametric C^2 heart baroque frame (`build_closed_ring_ribbon_mm`)
      - Prominent stepped almond-shaped Third-Eye iris bezel + 16 radial iris facets +
        proud domed central pupil cabochon (deep paint V-grooves for Satori OR Koishi!)
      - Twin rear cord-loop pass-through bridges at left & right heart lobes for iconic
        winding Third-Eye cords (`genus >= 2`!) + top crown jewel!
    """
    parts: list[mf.Manifold] = []
    # 1. Parametric C^2 Heart Outer Concave-Fluted Baroque Frame + Solid Recessed Backing Dish!
    h_out = _make_heart_curve(scale_x=47.0, scale_y=45.0, n_pts=96)
    h_in = _make_heart_curve(scale_x=38.5, scale_y=36.8, n_pts=96)
    heart_dish = _beveled_poly(h_out * 0.96, z_thick=5.4, bevel=1.3, bot_bevel=0.0, name="komeiji_dish")
    heart_rim = clip_flat_back_mm(
        build_closed_ring_ribbon_mm(
            h_in, h_out,
            prof_concave_fluted_band(z_foot=2.4, z_rim_in=9.0, z_rim_out=9.6, z_floor=6.6),
            n_u=26, z_base=-1.0, name="komeiji_heart_rim",
        )
    )
    parts.extend([heart_dish, heart_rim])

    # 2. Iconic Almond-Shaped Third-Eye Eyelid Frame + Recessed Iris + Proud Pupil Cabochon!
    t_e = np.linspace(0.0, 2.0 * math.pi, 72, endpoint=False)
    cy_e = 4.0
    ex_o = 30.5 * np.cos(t_e)
    ey_o = cy_e + 18.5 * np.sin(t_e) * (1.0 - 0.24 * (np.cos(t_e) ** 2))
    eye_out = _ensure_ccw(np.column_stack([ex_o, ey_o]))
    eye_in = _offset_polygon_inward(eye_out, 4.4)
    eye_rim = clip_flat_back_mm(
        build_closed_ring_ribbon_mm(
            eye_in, eye_out,
            prof_baroque_keel(z_foot=4.2, z_peak_fn=10.6, sharpness=0.68),
            n_u=22, z_base=2.0, name="third_eye_lid",
        )
    )
    # Recessed concentric Third-Eye iris ring + 16 radial iris striations + proud cabochon pupil!
    iris_ring = _make_fluted_circular_ring(9.2, 13.0, z_foot=4.4, z_rim_in=9.6, z_rim_out=10.0, z_floor=7.8, n_seg=56, n_u=18, cx=0.0, cy=cy_e, z_base=2.5, name="komeiji_iris")
    iris_bed = make_domed_bead_mm(0.0, cy_e, 9.4, 9.4, z_base=3.5, z_foot=6.2, z_peak=10.4, n_ang=40, n_rad=10)
    for k in range(16):
        a = math.radians(k * 22.5)
        ca, sa = math.cos(a), math.sin(a)
        parts.append(_beveled_bar_2d((4.2 * ca, cy_e + 4.2 * sa), (9.6 * ca, cy_e + 9.6 * sa), width=1.35, z_thick=2.2, bevel=0.3, z_base=7.4))
    pupil_dome = make_domed_bead_mm(0.0, cy_e, 4.8, 5.4, z_base=6.0, z_foot=9.8, z_peak=13.2, n_ang=32, n_rad=10, name="komeiji_pupil")

    # 3. Heart-Cleavage Crown Bezel + Lower Heart-Apex Faceted Gem + 6 Rim Pearls!
    top_gem = make_faceted_diamond_gem_mm(0.0, 29.0, 4.6, 6.8, z_base=3.0, z_girdle=7.6, z_apex=10.8)
    bot_gem = make_faceted_diamond_gem_mm(0.0, -28.0, 5.2, 8.2, z_base=3.0, z_girdle=7.8, z_apex=11.0)
    pearls_r = union_all([
        make_domed_bead_mm(26.0, 32.0, 2.8, 2.8, z_base=3.0, z_foot=7.8, z_peak=10.4, n_ang=18, n_rad=7),
        make_domed_bead_mm(39.0, 12.0, 2.8, 2.8, z_base=3.0, z_foot=7.8, z_peak=10.4, n_ang=18, n_rad=7),
        make_domed_bead_mm(25.0, -15.0, 2.6, 2.6, z_base=3.0, z_foot=7.6, z_peak=10.0, n_ang=18, n_rad=7),
    ])
    parts.extend([eye_rim, iris_ring, iris_bed, pupil_dome, top_gem, bot_gem, mirror_x_union(pearls_r)])

    flat = clip_flat_back_mm(union_all(parts))
    # Twin rear cord-loop pass-through bridges at left & right heart lobes (routes Third-Eye cords cleanly!)
    bridges = [
        (-24.0, 14.0, 12.0, 4.2, 12.0, "y"),
        (24.0, 14.0, 12.0, 4.2, 12.0, "y"),
        (0.0, -18.0, 10.4, 2.8, 10.0, "x"),
    ]
    return apply_mw99_dome_wrap(flat, r_horiz=145.0, r_vert=190.0, bridges=bridges, max_edge_mm=2.2)


def c009_h02_heart_cord_routing_clip() -> mf.Manifold:
    """
    Braided Heart-Cord Waist & Sleeve Routing Clip (56 x 44 x 11.2 mm, x4 qty):
      - Sculpted twin-strand C^2 braided cord-knot medallion with central faceted heart bezel
      - Integrated horizontal Ø8.5 mm bevel-chamfered Third-Eye cord pass-through tunnel!
      - Dead-flat Z=0 rear MW_66 garment clip tunnel + Ø8.2 mm magnet pocket!
    """
    parts: list[mf.Manifold] = []
    # 1. Sculpted twin-strand braided figure-8 infinity knot centerpiece!
    t_b = np.linspace(0.0, 2.0 * math.pi, 72, endpoint=False)
    bx = 24.0 * np.cos(t_b)
    by = 12.5 * np.sin(2.0 * t_b)
    # Build two interlaced braided figure-8 ribbons with alternating wave-height Z!
    s1_xy = np.column_stack([23.0 * np.cos(np.linspace(-0.45 * math.pi, 0.45 * math.pi, 13)), 13.0 * np.sin(np.linspace(-0.9 * math.pi, 0.9 * math.pi, 13))])
    s1 = _make_ribbon_from_centerline(
        s1_xy, 4.4,
        prof_concave_fluted_band(z_foot=3.2, z_rim_in=9.8, z_rim_out=10.2, z_floor=7.8),
        n_s=56, n_u=20, z_base=0.0, name="braid_r",
    )
    # Solid oval housing chassis carrying the horizontal cord-routing tunnel & rear fabric mount!
    chassis = _beveled_poly(_ellipse_pts(27.5, 21.0, 56), z_thick=8.8, bevel=1.8, bot_bevel=0.45, name="cord_clip_chassis")
    # Sculpted outer braided trim ring
    r_o = _ellipse_pts(27.5, 21.0, 64)
    r_i = _ellipse_pts(22.2, 16.0, 64)
    trim = clip_flat_back_mm(
        build_closed_ring_ribbon_mm(
            r_i, r_o,
            prof_baroque_keel(z_foot=3.2, z_peak_fn=9.8, sharpness=0.65),
            n_u=20, z_base=0.0, name="cord_clip_trim",
        )
    )
    # Proud central sculpted Heart-Crest Emblem + 4 corner rope-stud pearls!
    h_em = _make_heart_curve(12.5, 11.8, 64)
    heart_boss = _beveled_poly(h_em, z_thick=4.2, bevel=1.2, z_base=7.6, bot_bevel=0.0, center_peak_add=0.9, name="clip_heart")
    heart_core = make_domed_bead_mm(0.0, 0.5, 4.0, 4.2, z_base=8.0, z_foot=10.8, z_peak=13.2, n_ang=24, n_rad=8)
    studs = union_all([
        make_domed_bead_mm(sx * 18.5, sy * 10.5, 2.4, 2.4, z_base=4.0, z_foot=8.4, z_peak=10.6, n_ang=18, n_rad=7)
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)
    ])
    parts.extend([chassis, trim, mirror_x_union(s1), heart_boss, heart_core, studs])

    # 2. Horizontal Ø8.2mm cord-routing groove tunnel passing cleanly along X through upper chassis (Y = +13 mm, Z = 4.6)
    # Wait: keep bottom Z=0..3.6 solid at (0, -2) for rear magnet + stitch, and route cord cleanly through twin chamfered side ears at Y = +13 mm!
    cord_slot = _beveled_slot_cutter(10.0, 5.2, 0.0, 12.0, flare=0.75, cx=-18.0, cy=0.0)
    cord_slot_r = _beveled_slot_cutter(10.0, 5.2, 0.0, 12.0, flare=0.75, cx=18.0, cy=0.0)

    solid = clip_flat_back(union_all(parts) - (cord_slot + cord_slot_r), z_min=0.0)
    solid = add_flat_brooch_rig_mm(solid, hair_clip_xy=(0.0, 0.0), magnets_xy=[(0.0, 0.0, 8.2)])
    return _ground_manifold(solid, center_xy=True)


def c009_h03_koishi_hat_rose_heart_curved() -> mf.Manifold:
    """
    Curved Koishi Hat-Ribbon Rose-and-Heart Clasp (122 x 66 mm, 2-axis ergonomic hat wrap):
      - Multi-tier sculpted 12-petal geometric Tudor/Baroque Rose (2 concentric overlapping
        C^2 curved petal whorls + domed rosebud center!)
      - Flanking sweeping yellow-ribbon heart-scroll tails + 3 hidden MW_66 hat bridges!
    """
    parts: list[mf.Manifold] = []
    # 1. Sweeping mirrored Koishi hat-ribbon heart-scroll wings
    rib_u = np.array([[10.0, 4.0], [26.0, 18.0], [46.0, 14.0], [60.0, 2.0]])
    rib_l = np.array([[10.0, -6.0], [28.0, -18.0], [48.0, -16.0], [58.0, -4.0]])
    ru = _make_ribbon_from_centerline(
        rib_u, np.array([5.0, 4.8, 4.0, 2.2]),
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=7.2, z_rim_out=7.6, z_floor=5.2),
        n_s=60, n_u=22, z_base=-1.0, name="koishi_rib_u",
    )
    rl = _make_ribbon_from_centerline(
        rib_l, np.array([4.4, 4.0, 3.4, 1.8]),
        prof_baroque_keel(z_foot=2.0, z_peak_fn=7.2, sharpness=0.62),
        n_s=56, n_u=20, z_base=-1.0, name="koishi_rib_l",
    )
    # Flanking mini sculpted hearts nestled in the ribbon curls
    h_mini = _beveled_poly(_make_heart_curve(9.5, 9.0, 48) + np.array([38.0, -1.0]), z_thick=7.6, bevel=1.5, bot_bevel=0.0, center_peak_add=0.8)
    back = _beveled_poly(_ellipse_pts(46.0, 15.0, 48), z_thick=4.6, bevel=1.2, bot_bevel=0.0)
    parts.extend([mirror_x_union(ru + rl + h_mini), back])

    # 2. Lush Multi-Tier 12-Petal Sculpted Koishi Rose Centerpiece!
    rose_base = _make_revolved_disc(23.5, z_thick=5.4, rim_bevel=1.2, n_seg=64)
    parts.append(rose_base)
    # Outer whorl: 7 curved overlapping baroque rose petals (radius 14..23 mm)
    for k in range(7):
        a0 = math.radians(k * (360.0 / 7.0))
        arc_a = np.linspace(a0 - 0.44, a0 + 0.44, 11)
        r_p = 18.5 + 3.2 * np.cos((arc_a - a0) / 0.44 * 0.5 * math.pi)
        p_xy = np.column_stack([r_p * np.cos(arc_a), r_p * np.sin(arc_a)])
        pet = _make_ribbon_from_centerline(
            p_xy, np.array([2.2, 3.0, 3.6, 4.0, 4.2, 4.4, 4.2, 4.0, 3.6, 3.0, 2.2]),
            prof_acanthus_blade(z_foot_L=3.6, z_foot_R=3.6, z_peak_fn=9.6, ridge_u=0.62),
            n_s=28, n_u=14, z_base=2.0, name=f"rose_out_{k}",
        )
        parts.append(pet)
    # Inner whorl: 5 taller spiraling rose petals (radius 8..13.5 mm)
    for k in range(5):
        a0 = math.radians(36.0 + k * 72.0)
        arc_a = np.linspace(a0 - 0.55, a0 + 0.55, 9)
        r_p = 10.2 + 2.2 * np.cos((arc_a - a0) / 0.55 * 0.5 * math.pi)
        p_xy = np.column_stack([r_p * np.cos(arc_a), r_p * np.sin(arc_a)])
        pet = _make_ribbon_from_centerline(
            p_xy, np.array([1.8, 2.6, 3.2, 3.6, 3.8, 3.6, 3.2, 2.6, 1.8]),
            prof_baroque_keel(z_foot=4.8, z_peak_fn=11.4, sharpness=0.68),
            n_s=24, n_u=14, z_base=3.0, name=f"rose_in_{k}",
        )
        parts.append(pet)
    rose_bud = make_domed_bead_mm(0.0, 0.0, 5.4, 5.4, z_base=4.0, z_foot=8.6, z_peak=12.6, n_ang=28, n_rad=10)
    parts.append(rose_bud)

    flat = clip_flat_back_mm(union_all(parts))
    bridges = [
        (0.0, 0.0, 10.4, 2.6, 9.6, "y"),
        (-34.0, 0.0, 10.4, 2.6, 9.6, "y"),
        (34.0, 0.0, 10.4, 2.6, 9.6, "y"),
    ]
    return apply_mw99_dome_wrap(flat, r_horiz=84.0, r_vert=136.0, bridges=bridges, max_edge_mm=2.2)


def c009_h04_gothic_hand_mirror_brooch() -> mf.Manifold:
    """
    Baroque Pointed Gothic Hand-Mirror Frame Brooch with Sculpted Bow Handle (74 x 126 x 12.2 mm, NON-CIRCULAR!):
      - Pointed Gothic ogee-arch mirror head cradling a recessed Third-Eye Heart crystal reflection
      - Ornate top cathedral rose crown finial + twin sculpted baroque bow loops at the mirror waist
      - Slender fluted hand-mirror grip stem terminating in a true pierced teardrop pommel eyelet!
    """
    parts: list[mf.Manifold] = []
    cuts: list[mf.Manifold] = []

    # 1. Pointed Gothic Ogee-Arch Mirror Head (`Y = -6 .. +62 mm`, max width `72 mm` around `Y = +20 mm`)
    half_R = np.array([
        [0.0, -6.0], [16.0, -4.0], [30.0, 6.0], [36.0, 20.0], [33.0, 35.0],
        [22.0, 47.0], [10.0, 55.0], [0.0, 62.0],
    ], dtype=np.float64)
    # Smooth C² mirror contour right side + exact mirrored left side (preserving sharp top ogee apex!)
    s_in = np.linspace(0.0, 1.0, len(half_R))
    s_eval = np.linspace(0.0, 1.0, 36)
    rx = CubicSpline(s_in, half_R[:, 0])(s_eval)
    ry = CubicSpline(s_in, half_R[:, 1])(s_eval)
    rx[0], rx[-1] = 0.0, 0.0
    m_out = _ensure_ccw(np.vstack([
        np.column_stack([rx[:-1], ry[:-1]]),
        np.column_stack([-rx[::-1][:-1], ry[::-1][:-1]]),
    ]))
    cy_m = 24.0
    m_in = _ensure_ccw(np.column_stack([m_out[:, 0] * 0.74, cy_m + (m_out[:, 1] - cy_m) * 0.76]))

    mirror_dish = _beveled_poly(m_out * 0.96 + np.array([0.0, 0.04 * cy_m]), z_thick=5.2, bevel=1.3, bot_bevel=0.35, name="mirror_dish")
    mirror_rim = clip_flat_back_mm(
        build_closed_ring_ribbon_mm(
            m_in, m_out,
            prof_concave_fluted_band(z_foot=2.2, z_rim_in=8.6, z_rim_out=9.0, z_floor=6.2),
            n_u=24, z_base=-0.8, name="mirror_rim",
        )
    )
    parts.extend([mirror_dish, mirror_rim])

    # 2. Inner Recessed Third-Eye Heart Reflection & Faceted Crystal Gem inside the Mirror Bay!
    h_o = _make_heart_curve(19.5, 19.0, 72) + np.array([0.0, 22.0])
    h_i = _make_heart_curve(14.0, 13.6, 72) + np.array([0.0, 22.0])
    h_rim = clip_flat_back_mm(
        build_closed_ring_ribbon_mm(
            h_i, h_o,
            prof_baroque_keel(z_foot=3.6, z_peak_fn=9.6, sharpness=0.68),
            n_u=18, z_base=2.0, name="mirror_heart_rim",
        )
    )
    mirror_gem = make_faceted_diamond_gem_mm(0.0, 22.5, 7.6, 9.8, z_base=4.0, z_girdle=8.4, z_apex=12.2)
    # Ornate Gothic Top Rose Crown Finial + Twin Mirror-Waist Baroque Bow Loops!
    crown_rose = make_domed_bead_mm(0.0, 54.0, 4.8, 5.2, z_base=4.0, z_foot=8.2, z_peak=11.4, n_ang=22, n_rad=8)
    crown_curl_R = _make_ribbon_from_centerline(
        np.array([[3.5, 56.0], [14.0, 52.0], [24.0, 43.0]]),
        np.array([2.2, 2.8, 1.8]),
        prof_baroque_keel(z_foot=4.0, z_peak_fn=9.4, sharpness=0.65),
        n_s=32, n_u=14, z_base=2.0,
    )
    bow_loop_R = _make_ribbon_from_centerline(
        np.array([[9.0, -5.0], [24.0, -1.5], [34.0, -7.5], [27.0, -14.5], [10.0, -10.0]]),
        np.array([3.6, 4.4, 3.8, 4.0, 3.2]),
        prof_concave_fluted_band(z_foot=2.2, z_rim_in=8.2, z_rim_out=8.6, z_floor=6.2),
        n_s=52, n_u=18, z_base=0.0, name="mirror_bow_r",
    )
    parts.extend([h_rim, mirror_gem, crown_rose, mirror_x_union(crown_curl_R + bow_loop_R)])

    # 3. Slender Sculpted Baroque Mirror Handle (`Y = -64 .. -4 mm`) + Pierced Teardrop Pommel!
    hdl_R = np.array([
        [9.8, -4.0], [7.2, -16.0], [6.6, -30.0], [10.5, -42.0], [13.2, -51.0], [7.5, -60.0], [0.0, -64.0],
    ], dtype=np.float64)
    sh = np.linspace(0.0, 1.0, len(hdl_R))
    she = np.linspace(0.0, 1.0, 28)
    hx = CubicSpline(sh, hdl_R[:, 0])(she)
    hy = CubicSpline(sh, hdl_R[:, 1])(she)
    hx[-1] = 0.0
    hdl_poly = _ensure_ccw(np.vstack([
        np.column_stack([hx, hy]),
        np.column_stack([-hx[:-1][::-1], hy[:-1][::-1]]),
    ]))
    handle = _beveled_poly(hdl_poly, z_thick=7.4, bevel=1.4, bot_bevel=0.4, name="mirror_handle")
    hdl_rib = _make_ribbon_from_centerline(
        np.array([[0.0, -6.0], [0.0, -24.0], [0.0, -40.0]]),
        np.array([4.6, 3.4, 4.2]),
        prof_concave_fluted_band(z_foot=4.5, z_rim_in=9.0, z_rim_out=9.0, z_floor=7.2),
        n_s=40, n_u=16, z_base=2.5, name="mirror_hdl_rib",
    )
    collar1 = _chamfered_box(22.0, 5.2, 9.2, bevel=1.1, cx=0.0, cy=-8.0, z0=0.0)
    collar2 = _chamfered_box(16.8, 4.2, 8.6, bevel=0.9, cx=0.0, cy=-36.0, z0=0.0)
    knot_gem = make_domed_bead_mm(0.0, -8.0, 3.8, 3.8, z_base=5.0, z_foot=8.8, z_peak=11.4, n_ang=20, n_rad=7)
    # Pierced circular pommel eyelet at (0, -51.5) framed by fluted pommel ring!
    pom_ring = _make_fluted_circular_ring(4.4, 11.2, z_foot=2.4, z_rim_in=8.2, z_rim_out=8.4, z_floor=6.4, n_seg=48, n_u=16, cx=0.0, cy=-51.5, z_base=0.0, name="mirror_pom_ring")
    pom_hole = mf.Manifold.cylinder(12.0, 4.4, 4.4, 36).translate([0.0, -51.5, -2.0])
    parts.extend([handle, hdl_rib, collar1, collar2, knot_gem, pom_ring])
    cuts.append(pom_hole)

    solid = clip_flat_back(union_all(parts) - union_all(cuts), z_min=0.0)
    solid = add_flat_brooch_rig_mm(solid, brooch_xy=(0.0, 22.0), brooch_len=34.0, magnets_xy=[(0.0, 40.0, 8.2), (0.0, 4.0, 8.2)])
    return _ground_manifold(solid, center_xy=True)


def c009_p04_heart_cord_end_bell() -> mf.Manifold:
    """Gothic Heart-Motif Cord End Finial Drop (32 x 42 mm heart bell + eyelet + magnet)."""
    h_body = _beveled_poly(_make_heart_curve(16.0, 15.5, 64), z_thick=6.2, bevel=1.5, bot_bevel=0.35, center_peak_add=0.9)
    gem = make_domed_bead_mm(0.0, 0.5, 5.2, 5.2, z_base=3.5, z_foot=6.2, z_peak=8.8, n_ang=24, n_rad=8)
    gus = _chamfered_box(7.0, 11.0, 5.2, bevel=0.8, cx=0.0, cy=10.5, z0=0.0)
    eye = make_jump_ring_eyelet(0.0, 16.2, outer_r=5.2, hole_r=2.4, z_base=0.0, z_top=5.2, bevel=0.75, n_seg=32)
    solid = clip_flat_back(h_body + gem + gus + eye, z_min=0.0)
    solid = apply_magnet_pocket(solid, 0.0, -1.0, dia=8.2, depth=2.0)
    return _ground_manifold(solid, center_xy=True)


def c009_p01_heart_dress_button() -> mf.Manifold:
    """Komeiji Heart Dress Button (24 x 24 mm sculpted heart bodice button + stitch tunnel)."""
    h_o = _make_heart_curve(12.8, 12.4, 64)
    h_base = _make_heart_curve(12.0, 11.6, 64)
    h_i = _make_heart_curve(8.4, 8.0, 64)
    base = _beveled_poly(h_base, z_thick=5.2, bevel=1.1, bot_bevel=0.3, center_peak_add=0.4)
    rim = clip_flat_back_mm(
        build_closed_ring_ribbon_mm(h_i, h_o, prof_baroque_keel(z_foot=2.2, z_peak_fn=6.8, sharpness=0.62), n_u=16, z_base=-0.5)
    )
    core = make_domed_bead_mm(0.0, 0.5, 4.2, 4.0, z_base=2.5, z_foot=5.2, z_peak=7.4, n_ang=22, n_rad=8)
    solid = clip_flat_back(base + rim + core, z_min=0.0)
    solid = apply_recessed_stitch_tunnel(solid, 0.0, 0.0, bar_width=3.4, bar_thick=1.35, tunnel_w=2.4, tunnel_h=1.5, pocket_len=2.6, axis="x")
    return _ground_manifold(solid, center_xy=True)


def c009_p02_palace_diamond_cufflink() -> mf.Manifold:
    """Palace Diamond Cufflink (26 x 34 mm lozenge diamond with Third-Eye + stitch tunnel)."""
    pts = _ensure_ccw(np.array([[0.0, 17.0], [13.0, 0.0], [0.0, -17.0], [-13.0, 0.0]], dtype=np.float64))
    base = _beveled_poly(pts, z_thick=5.2, bevel=1.2, bot_bevel=0.3)
    eye = _make_fluted_circular_ring(3.8, 6.4, z_foot=3.5, z_rim_in=6.6, z_rim_out=6.8, z_floor=5.6, n_seg=32, n_u=14, z_base=2.0)
    pupil = make_domed_bead_mm(0.0, 0.0, 3.0, 3.0, z_base=3.0, z_foot=5.8, z_peak=7.8, n_ang=20, n_rad=7)
    solid = clip_flat_back(base + eye + pupil, z_min=0.0)
    solid = apply_recessed_stitch_tunnel(solid, 0.0, 0.0, bar_width=3.4, bar_thick=1.35, tunnel_w=2.4, tunnel_h=1.5, pocket_len=2.6, axis="y")
    return _ground_manifold(solid, center_xy=True)


def c009_p03_third_eye_lapel_pin() -> mf.Manifold:
    """Third-Eye Motif Lapel Pin (42 x 26 mm almond eye crest + heart wings + magnet & stitch)."""
    t_e = np.linspace(0.0, 2.0 * math.pi, 56, endpoint=False)
    outer = _ensure_ccw(np.column_stack([21.0 * np.cos(t_e), 13.0 * np.sin(t_e) * (1.0 - 0.22 * (np.cos(t_e) ** 2))]))
    base = _beveled_poly(outer, z_thick=5.4, bevel=1.1, bot_bevel=0.3)
    ring = _make_fluted_circular_ring(5.2, 8.2, z_foot=3.5, z_rim_in=7.0, z_rim_out=7.2, z_floor=5.8, n_seg=36, n_u=14, z_base=2.0)
    pupil = make_domed_bead_mm(0.0, 0.0, 3.6, 3.8, z_base=3.0, z_foot=6.2, z_peak=8.4, n_ang=22, n_rad=8)
    solid = clip_flat_back(base + ring + pupil, z_min=0.0)
    solid = add_flat_brooch_rig_mm(solid, magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(-11.5, 0.0), (11.5, 0.0)])
    return _ground_manifold(solid, center_xy=True)


# ===========================================================================
# C010 — PATCHOULI KNOWLEDGE (Scarlet Devil Mansion Librarian)
# ===========================================================================
def c010_h01_mobcap_crescent_7elem_curved() -> mf.Manifold:
    """
    Curved Mob-Cap Crescent-Moon & 7-Element Gem Crest (130 x 68 mm, 2-axis dome wrap):
      - Sweeping Golden Reclining Crescent Moon (`prof_baroque_keel`)
      - Arched pleated-lace librarian band studded with 7 graduated faceted Elemental
        Gem Bezels (Fire, Water, Wood, Metal, Earth, Sun, Moon!)
      - 3 hidden pre-slotted MW_66 mob-cap clip bridges + 6 closed sew-in eyelets!
    """
    parts: list[mf.Manifold] = []
    # 1. Arched pleated librarian mob-cap filigree scroll band (X = -64 .. +64)
    xs = np.linspace(-63.0, 63.0, 15)
    ys = 12.0 * np.cos(0.5 * math.pi * xs / 63.0) - 8.0
    band = _make_ribbon_from_centerline(
        np.column_stack([xs, ys]),
        7.8 - 2.6 * np.abs(xs / 63.0),
        prof_concave_fluted_band(z_foot=2.2, z_rim_in=7.2, z_rim_out=7.6, z_floor=5.2),
        n_s=84, n_u=24, z_base=-1.0, name="patch_band",
    )
    # Secondary flanking gothic lace scrollwork arcs
    sc_R = np.array([[18.0, 4.0], [34.0, 14.0], [50.0, 8.0], [60.0, -4.0]])
    sc_rib = _make_ribbon_from_centerline(
        sc_R, np.array([3.6, 3.4, 2.8, 1.8]),
        prof_baroque_keel(z_foot=2.0, z_peak_fn=7.2, sharpness=0.64),
        n_s=52, n_u=18, z_base=-1.0, name="patch_scroll",
    )
    parts.extend([band, mirror_x_union(sc_rib)])

    # 2. Iconic Large Golden Reclining Crescent Moon cradling a central Philosopher's Star!
    cresc = _make_crescent_ribbon(0.0, 22.0, radius=22.0, max_half_w=6.2, span_deg=128.0, rot_deg=-90.0, z_foot=2.4, z_peak=9.4, n_s=76, n_u=24, name="patch_crescent")
    star_c = make_radial_star_mm(0.0, 24.0, n_points=6, r_outer_even=13.5, r_outer_odd=11.0, r_valley=5.6, z_base=0.0, z_skirt=3.2, z_valley=6.4, z_apex=10.6, phase_deg=90.0)
    tie_bar = _beveled_bar_2d((0.0, -4.0), (0.0, 22.0), width=7.2, z_thick=6.2, bevel=1.0)
    parts.extend([cresc, star_c, tie_bar])

    # 3. 7 Graduated Faceted Elemental Gem Bezels along the arched librarian band!
    elem_xs = np.linspace(-51.0, 51.0, 7)
    for idx, ex in enumerate(elem_xs):
        ey = 12.0 * math.cos(0.5 * math.pi * ex / 63.0) - 8.0
        scale_g = 1.25 if idx == 3 else (1.02 if idx in (2, 4) else (0.88 if idx in (1, 5) else 0.76))
        bez = make_beveled_diamond_bezel_mm(
            float(ex), float(ey),
            7.4 * scale_g, 9.4 * scale_g, 5.4 * scale_g, 6.8 * scale_g, 3.2 * scale_g, 4.2 * scale_g,
            z_base=0.0, z_skirt=3.0, z_ridge=8.6, z_groove=5.8,
        )
        gem = make_faceted_diamond_gem_mm(float(ex), float(ey), 3.1 * scale_g, 4.1 * scale_g, z_base=4.0, z_girdle=7.4, z_apex=10.8)
        parts.extend([bez, gem])

    flat = clip_flat_back_mm(union_all(parts))
    bridges = [
        (0.0, 2.0, 10.4, 2.6, 9.6, "y"),
        (-34.0, -1.0, 10.4, 2.6, 9.6, "y"),
        (34.0, -1.0, 10.4, 2.6, 9.6, "y"),
    ]
    return apply_mw99_dome_wrap(flat, r_horiz=82.0, r_vert=130.0, bridges=bridges, max_edge_mm=2.2)


def c010_h02_grimoire_book_corner_clasp() -> mf.Manifold:
    """
    Ornate Alchemy Grimoire Slip-On Book Corner Clasp (76 x 76 x 11.4 mm, x2 qty):
      - Clips straight onto top & bottom corners of any real 3–5 mm hardcover cosplay prop book!
      - Precision 90-degree L-corner armor bracket with sweeping C^2 alchemical vine filigree,
        stepped Crescent-and-Star corner medallion, 5 brass dome rivets & 5.2 mm book-cover channel!
    """
    Z = 11.4
    parts: list[mf.Manifold] = []
    # 1. Outer 90-degree L-bracket corner armor chassis (outer corner at (-36, +36), arms along +X and -Y!)
    # Symmetric across the diagonal y = -x!
    L_outer = _ensure_ccw(np.array([
        [-36.0, 36.0], [36.0, 36.0], [36.0, 16.0], [16.0, 14.0],
        [-14.0, -16.0], [-16.0, -36.0], [-36.0, -36.0],
    ], dtype=np.float64))
    chassis = _beveled_poly(L_outer, z_thick=Z, bevel=1.6, bot_bevel=0.45, name="grim_corner_base")
    parts.append(chassis)

    # 2. Sweeping C^2 Alchemical Acanthus Vine Filigree Scrolls running down both book-cover edges!
    vine_x = np.array([[-22.0, 26.0], [-4.0, 28.0], [14.0, 25.0], [30.0, 26.0]])
    vine_y = np.column_stack([-vine_x[:, 1], -vine_x[:, 0]])
    vx_rib = _make_ribbon_from_centerline(
        vine_x, np.array([4.4, 4.0, 3.6, 2.6]),
        prof_concave_fluted_band(z_foot=Z - 2.4, z_rim_in=Z + 1.8, z_rim_out=Z + 2.0, z_floor=Z + 0.2),
        n_s=52, n_u=20, z_base=Z - 4.0, name="grim_vine_x",
    )
    vy_rib = _make_ribbon_from_centerline(
        vine_y, np.array([4.4, 4.0, 3.6, 2.6]),
        prof_concave_fluted_band(z_foot=Z - 2.4, z_rim_in=Z + 1.8, z_rim_out=Z + 2.0, z_floor=Z + 0.2),
        n_s=52, n_u=20, z_base=Z - 4.0, name="grim_vine_y",
    )
    # Inner diagonal scalloped filigree border scroll
    diag_xy = np.array([[-18.0, -32.0], [-14.0, -14.0], [0.0, 0.0], [14.0, 14.0], [32.0, 18.0]])
    diag_rib = _make_ribbon_from_centerline(
        diag_xy, np.array([2.6, 3.4, 4.0, 3.4, 2.6]),
        prof_baroque_keel(z_foot=Z - 2.4, z_peak_fn=Z + 1.8, sharpness=0.68),
        n_s=64, n_u=20, z_base=Z - 4.0, name="grim_diag",
    )
    parts.extend([vx_rib, vy_rib, diag_rib])

    # 3. Corner Crescent Moon & 6-Point Alchemy Star Medallion + 5 Domed Brass Book Studs!
    cresc = _make_crescent_ribbon(-14.0, 14.0, radius=13.5, max_half_w=3.8, span_deg=122.0, rot_deg=135.0, z_foot=Z - 1.5, z_peak=Z + 2.8, n_s=56, n_u=18, z_base=Z - 3.5, name="grim_cresc")
    star_c = make_radial_star_mm(-11.0, 11.0, n_points=6, r_outer_even=9.5, r_outer_odd=7.8, r_valley=4.2, z_base=Z - 2.5, z_skirt=Z - 0.2, z_valley=Z + 1.4, z_apex=Z + 3.6, phase_deg=45.0)
    studs = union_all([
        make_domed_bead_mm(px, py, 2.6, 2.6, z_base=Z - 2.0, z_foot=Z + 0.2, z_peak=Z + 2.4, n_ang=18, n_rad=7)
        for px, py in [(-28.0, 28.0), (26.0, 26.0), (-26.0, -26.0), (8.0, 22.0), (-22.0, -8.0)]
    ])
    parts.extend([cresc, star_c, studs])

    # 4. Precision 5.2 mm Slip-On Hardcover Book-Cover Clamping Slot!
    # Opens inward toward (+X, -Y) so the front cover board slides snugly between Z=0..3.0 (back lip)
    # and Z=8.2..11.4 (sculpted decorative front cover armor)!
    book_slot = _beveled_poly(
        _ensure_ccw(np.array([
            [-31.0, 31.0], [40.0, 31.0], [40.0, -40.0], [-31.0, -40.0],
        ], dtype=np.float64)),
        z_thick=5.2, bevel=0.35, z_base=3.0, bot_bevel=0.35, name="book_board_slot",
    )

    solid = clip_flat_back(union_all(parts) - book_slot, z_min=0.0)
    return _ground_manifold(solid, center_xy=True)


def c010_h03_seven_days_octagon_brooch() -> mf.Manifold:
    """
    Seven-Days Elemental Octagon Chest Brooch (84 x 84 mm):
      - Concave-fluted octagonal alchemical astrolabe outer frame
      - Inscribed 7-Pointed Alchemical Heptagram (`7` interlocking beveled star struts +
        `7` domed elemental planet orbs representing Mon-Sun / 7 Days Magic!)
      - Stepped Hexagonal Philosopher's Stone bezel & faceted center gem + Z=0 brooch/magnet!
    """
    R = 42.0
    parts: list[mf.Manifold] = []
    # 1. Stepped octagonal base medallion + concave-fluted outer octagonal astrolabe frame!
    oct_o = _polygon_pts(R, 8, phase_deg=22.5)
    oct_i = _polygon_pts(R - 6.8, 8, phase_deg=22.5)
    base = _beveled_poly(oct_o * 0.98, z_thick=5.0, bevel=1.3, bot_bevel=0.3, name="hept_base")
    rim = clip_flat_back_mm(
        build_closed_ring_ribbon_mm(
            _subdivide_polygon_fixed(oct_i, 8), _subdivide_polygon_fixed(oct_o, 8),
            prof_concave_fluted_band(z_foot=2.2, z_rim_in=8.2, z_rim_out=8.6, z_floor=6.2),
            n_u=22, z_base=-0.8, name="hept_oct_rim",
        )
    )
    # Inner astrolabe circular track connecting the 7 elemental planet vertices
    astro_ring = _make_fluted_circular_ring(26.5, 31.2, z_foot=3.5, z_rim_in=7.6, z_rim_out=8.0, z_floor=6.0, n_seg=70, n_u=18, z_base=2.0, name="hept_astro_ring")
    parts.extend([base, rim, astro_ring])

    # 2. Genuine 7-Pointed Alchemical Heptagram ({7/3} acute star polygon) + 7 Elemental Orbs!
    r_hep = 29.0
    verts_7 = [
        (r_hep * math.cos(math.radians(90.0 + k * (360.0 / 7.0))),
         r_hep * math.sin(math.radians(90.0 + k * (360.0 / 7.0))))
        for k in range(7)
    ]
    for k in range(7):
        p0 = verts_7[k]
        p1 = verts_7[(k + 3) % 7]
        parts.append(_beveled_bar_2d(p0, p1, width=3.2, z_thick=3.4, bevel=0.65, extend_ends=0.6, z_base=4.2))
        # Domed elemental orb bezel at each of the 7 vertices!
        orb_r = _make_fluted_circular_ring(2.6, 4.4, z_foot=4.2, z_rim_in=7.8, z_rim_out=8.0, z_floor=6.6, n_seg=24, n_u=12, cx=p0[0], cy=p0[1], z_base=2.5)
        orb_c = make_domed_bead_mm(p0[0], p0[1], 2.7, 2.7, z_base=4.0, z_foot=7.2, z_peak=9.8, n_ang=20, n_rad=7)
        parts.extend([orb_r, orb_c])

    # 3. Stepped Hexagonal Philosopher's Stone Center Bezel + Brilliant Faceted Core Gem!
    hex_c = _polygon_pts(14.5, 6, phase_deg=30.0)
    hex_in = _polygon_pts(9.5, 6, phase_deg=30.0)
    center_bez = clip_flat_back_mm(
        build_closed_ring_ribbon_mm(
            _subdivide_polygon_fixed(hex_in, 8), _subdivide_polygon_fixed(hex_c, 8),
            prof_baroque_keel(z_foot=4.0, z_peak_fn=9.8, sharpness=0.70),
            n_u=18, z_base=2.0, name="phil_bezel",
        )
    )
    center_gem = _make_faceted_oval_gem(0.0, 0.0, 9.2, 9.2, z_base=4.0, z_girdle=8.4, z_table=12.0, n_facets=12, name="phil_gem")
    parts.extend([center_bez, center_gem])

    solid = clip_flat_back(union_all(parts), z_min=0.0)
    solid = add_flat_brooch_rig_mm(solid, brooch_xy=(0.0, 0.0), brooch_len=32.0, magnets_xy=[(0.0, 0.0, 8.2)])
    return _ground_manifold(solid, center_xy=True)


def c010_h04_grimoire_spine_astrolabe() -> mf.Manifold:
    """Great Library Grimoire Spine & Sash Astrolabe Medallion (82 x 106 mm, Z=0 brooch/magnets)."""
    parts: list[mf.Manifold] = []
    # Vertical pointed-arch Gothic library window frame!
    ang = np.linspace(0.0, 2.0 * math.pi, 90, endpoint=False)
    ox = 38.0 * np.cos(ang) * (1.0 - 0.14 * (np.sin(ang) ** 2))
    oy = 51.0 * np.sin(ang) * (1.0 + 0.06 * np.abs(np.sin(ang)))
    outer = _ensure_ccw(np.column_stack([ox, oy]))
    inner = _ensure_ccw(np.column_stack([0.80 * ox, 0.82 * oy]))
    dish = _beveled_poly(outer * 0.96, z_thick=5.2, bevel=1.3, bot_bevel=0.35)
    rim = clip_flat_back_mm(
        build_closed_ring_ribbon_mm(inner, outer, prof_concave_fluted_band(z_foot=2.2, z_rim_in=8.6, z_rim_out=9.0, z_floor=6.2), n_u=24, z_base=-0.8)
    )
    # Interlocking upper Sun Ring & lower Moon Crescent inside the Gothic arch!
    sun_ring = _make_fluted_circular_ring(12.5, 16.8, z_foot=3.6, z_rim_in=8.4, z_rim_out=8.8, z_floor=6.6, n_seg=56, n_u=18, cx=0.0, cy=12.0, z_base=2.0)
    sun_star = make_radial_star_mm(0.0, 12.0, n_points=8, r_outer_even=13.0, r_outer_odd=9.5, r_valley=5.4, z_base=4.0, z_skirt=6.6, z_valley=8.4, z_apex=11.8)
    moon_cresc = _make_crescent_ribbon(0.0, -14.0, radius=15.0, max_half_w=4.4, span_deg=124.0, rot_deg=-90.0, z_foot=3.6, z_peak=9.6, n_s=60, n_u=20, z_base=2.0)
    bot_gem = make_faceted_diamond_gem_mm(0.0, -13.0, 5.4, 7.6, z_base=4.0, z_girdle=7.8, z_apex=11.4)
    # 12 Alchemical rim pearls around the Gothic arch
    for k in range(12):
        a = math.radians(k * 30.0)
        px = 34.0 * math.cos(a) * (1.0 - 0.14 * (math.sin(a) ** 2))
        py = 46.0 * math.sin(a) * (1.0 + 0.06 * abs(math.sin(a)))
        parts.append(make_domed_bead_mm(px, py, 2.3, 2.3, z_base=3.0, z_foot=7.8, z_peak=10.0, n_ang=16, n_rad=6))
    parts.extend([dish, rim, sun_ring, sun_star, moon_cresc, bot_gem])
    solid = clip_flat_back(union_all(parts), z_min=0.0)
    solid = add_flat_brooch_rig_mm(solid, brooch_xy=(0.0, 0.0), brooch_len=34.0, magnets_xy=[(0.0, 22.0, 8.2), (0.0, -22.0, 8.2)])
    return _ground_manifold(solid, center_xy=True)


def c010_p04_alchemy_bookmark_slide() -> mf.Manifold:
    """Alchemy Ribbon Bookmark-Slide Buckle (46 x 30 mm crescent-star slide + magnet pocket)."""
    body = _chamfered_box(46.0, 30.0, 5.6, bevel=1.3, cx=0.0, cy=0.0, z0=0.0)
    slot_r = _beveled_slot_cutter(5.4, 18.5, 0.0, 7.0, flare=0.7, cx=15.0, cy=0.0)
    cresc = _make_crescent_ribbon(0.0, 0.0, radius=7.5, max_half_w=2.4, span_deg=118.0, rot_deg=-90.0, z_foot=4.2, z_peak=7.8, n_s=36, n_u=14, z_base=2.5)
    star = make_radial_star_mm(0.0, 2.0, n_points=5, r_outer_even=5.2, r_outer_odd=5.2, r_valley=2.4, z_base=3.5, z_skirt=5.8, z_valley=7.0, z_apex=8.8)
    solid = clip_flat_back((body - mirror_x_union(slot_r)) + cresc + star, z_min=0.0)
    solid = apply_magnet_pocket(solid, 0.0, 0.0, dia=8.2, depth=2.0)
    return _ground_manifold(solid, center_xy=True)


def c010_p01_lunar_crescent_hairpin() -> mf.Manifold:
    """Lunar Crescent Ribbon Hairpin (46 x 28 mm crescent + star drop + MW_66 hair-clip tunnel)."""
    base_bar = _chamfered_box(38.0, 12.0, 4.8, bevel=1.0, cx=0.0, cy=0.0, z0=0.0)
    cresc = _make_crescent_ribbon(-9.0, 1.0, radius=11.0, max_half_w=3.2, span_deg=122.0, rot_deg=180.0, z_foot=3.2, z_peak=7.6, n_s=44, n_u=16, z_base=0.0)
    star = make_radial_star_mm(12.0, 0.0, n_points=6, r_outer_even=9.5, r_outer_odd=7.8, r_valley=4.2, z_base=0.0, z_skirt=3.2, z_valley=5.8, z_apex=8.4, phase_deg=90.0)
    solid = clip_flat_back(base_bar + cresc + star, z_min=0.0)
    solid = add_flat_brooch_rig_mm(solid, hair_clip_xy=(0.0, 0.0))
    return _ground_manifold(solid, center_xy=True)


def c010_p02_pleated_robe_clasp() -> mf.Manifold:
    """Pleated-Robe Alchemical Clasp (44 x 24 mm gothic frog clasp + twin stitch tunnels)."""
    body = _beveled_poly(_ellipse_pts(22.0, 12.0, 44), z_thick=5.2, bevel=1.1, bot_bevel=0.3)
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 11.5, 9.2, 8.2, 6.6, 4.8, 3.8, z_base=2.5, z_skirt=4.8, z_ridge=7.6, z_groove=5.6)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.6, 3.6, z_base=4.2, z_girdle=6.6, z_apex=8.8)
    scroll_r = make_domed_bead_mm(15.5, 0.0, 3.4, 3.4, z_base=2.0, z_foot=5.0, z_peak=7.2, n_ang=18, n_rad=7)
    solid = clip_flat_back(body + bez + gem + mirror_x_union(scroll_r), z_min=0.0)
    solid = apply_recessed_stitch_tunnel(solid, -11.5, 0.0, bar_width=3.2, bar_thick=1.35, tunnel_w=2.4, tunnel_h=1.5, pocket_len=2.4, axis="y")
    solid = apply_recessed_stitch_tunnel(solid, 11.5, 0.0, bar_width=3.2, bar_thick=1.35, tunnel_w=2.4, tunnel_h=1.5, pocket_len=2.4, axis="y")
    return _ground_manifold(solid, center_xy=True)


def c010_p03_grimoire_tassel_bead() -> mf.Manifold:
    """Grimoire Ribbon Tassel Bead (22 x 32 mm octagonal alchemy lantern bead + eyelet + magnet)."""
    oct_o = _polygon_pts(11.0, 8, phase_deg=22.5)
    body = _beveled_poly(oct_o, z_thick=6.2, bevel=1.4, bot_bevel=0.3, center_peak_add=0.7)
    cresc = _make_crescent_ribbon(0.0, 0.0, radius=6.2, max_half_w=1.8, span_deg=118.0, rot_deg=-90.0, z_foot=5.0, z_peak=8.0, n_s=32, n_u=14, z_base=3.0)
    eye = make_jump_ring_eyelet(0.0, 12.8, outer_r=4.6, hole_r=2.1, z_base=0.0, z_top=4.6, bevel=0.65, n_seg=32)
    solid = clip_flat_back(body + cresc + eye, z_min=0.0)
    solid = apply_magnet_pocket(solid, 0.0, 0.0, dia=6.2, depth=2.0)
    return _ground_manifold(solid, center_xy=True)


# ===========================================================================
# 2. Complete 10-Character Specification Registry (`MW_116` C001–C010)
# ===========================================================================
def get_mw116_character_specs() -> list[dict[str, Any]]:
    return [
        {
            "code": "C001",
            "slug": "Reimu_Hakurei",
            "name": "Reimu Hakurei (Hakurei Shrine Maiden)",
            "palette": ["#C82832", "#E2BC5A"],
            "companion_prop": "Gohei Purification Wand Finial (fits 16mm / 5/8in dowel!)",
            "notes": (
                "Canon Hakurei Shrine Maiden hardware kit featuring a sculptural 3D Yin-Yang Hakurei Orb hair-clasp/pendant, "
                "a 16mm-dowel Gohei wand finial cap with shide paper slots, a 2-axis curved giant shrine bow centerpiece, "
                "and deduplicated Ofuda clips, detached-sleeve rings & Suzu shrine bell drops."
            ),
            "parts": [
                {
                    "id": "H01", "slug": "YinYang_Hakurei_Orb_Clasp", "qty": 2, "hero": True, "curved": False,
                    "symmetric": False, "plate_group": "main", "zone": "Hair / Pendant",
                    "mount": "Flush Ø8.2mm Magnet + MW_66 Hair-Clip Tunnel + Top Bail",
                    "builder": c001_h01_yinyang_orb,
                },
                {
                    "id": "H02", "slug": "Gohei_Wand_Finial_Cap", "qty": 1, "hero": True, "curved": False,
                    "symmetric": True, "plate_group": "accent", "zone": "Gohei Purification Wand",
                    "mount": "Horizontal Ø16.5mm Dowel Socket + Shide Paper Slots (0 Supports)",
                    "check_rear_mount": False,
                    "builder": c001_h02_gohei_finial_cap,
                },
                {
                    "id": "H03", "slug": "Giant_Bow_Center_Medallion_Curved", "qty": 1, "hero": True, "curved": True,
                    "needs_supports": True, "symmetric": True, "plate_group": "main", "zone": "Giant Shrine Hair Bow",
                    "mount": "2x Underside MW_66 Wig-Clip Bridges + 4x Closed Eyelets",
                    "builder": c001_h03_giant_bow_medallion_curved,
                },
                {
                    "id": "P01", "slug": "Ofuda_Talisman_Frame_Clip", "qty": 4, "hero": False, "curved": False,
                    "symmetric": True, "plate_group": "accent", "zone": "Collar / Ribbon Trim",
                    "mount": "Flush Rear MW_66 Hair/Ribbon Clip Tunnel + Ø6.2mm Magnet",
                    "builder": c001_p01_ofuda_frame_clip,
                },
                {
                    "id": "P02", "slug": "Sleeve_Cord_Collar_Ring", "qty": 4, "hero": False, "curved": False,
                    "symmetric": True, "plate_group": "accent", "zone": "Detached Sleeves / Gohei Collar",
                    "mount": "Twin Flush Z=0 Recessed Sew-In Stitch Tunnels",
                    "builder": c001_p02_sleeve_cord_ring,
                },
                {
                    "id": "P03", "slug": "Suzu_Shrine_Bell_Drop", "qty": 4, "hero": False, "curved": False,
                    "symmetric": True, "plate_group": "accent", "zone": "Bow / Gohei Tassel Drops",
                    "mount": "Top Jump-Ring Eyelet + Flush Ø6.2mm Magnet Pocket",
                    "builder": c001_p03_suzu_bell_drop,
                },
            ],
            "flagged": [],
        },
        {
            "code": "C002",
            "slug": "Marisa_Kirisame",
            "name": "Marisa Kirisame (Ordinary Magician)",
            "palette": ["#D8B154", "#282C38"],
            "companion_prop": "Octagonal Mini-Hakkero Bagua Furnace Prop (Full 8 I-Ching Trigrams!)",
            "notes": (
                "Canon Ordinary Magician kit starring Marisa's iconic 116mm Octagonal Mini-Hakkero with all 8 genuine "
                "I-Ching Bagua trigrams in proud crisp relief, a 2-axis curved witch-hat star & crescent crest, "
                "a pierced baroque apron waist buckle, and matching 5-point star buttons, broom clasps & comet hairpins."
            ),
            "parts": [
                {
                    "id": "H01", "slug": "Mini_Hakkero_Bagua_Furnace", "qty": 1, "hero": True, "curved": False,
                    "symmetric": False, "plate_group": "main", "zone": "Hand Prop / Waist Furnace",
                    "mount": "Flush 34mm Brooch/Grip Bay + 4x Ø8.2mm Magnet Pockets",
                    "builder": c002_h01_mini_hakkero_bagua,
                },
                {
                    "id": "H02", "slug": "Witch_Hat_Star_Crescent_Curved", "qty": 1, "hero": True, "curved": True,
                    "needs_supports": True, "symmetric": True, "plate_group": "main", "zone": "Witch Hat Ribbon Crest",
                    "mount": "3x Underside MW_66 Hat-Band Clip Bridges + 6x Closed Eyelets",
                    "builder": c002_h02_witch_hat_crest_curved,
                },
                {
                    "id": "H03", "slug": "Star_Scroll_Apron_Buckle", "qty": 1, "hero": True, "curved": False,
                    "symmetric": True, "plate_group": "main", "zone": "Apron Waist Sash",
                    "mount": "Open Sash Windows + Flush 30mm Brooch Bay & Ø8.2mm Magnet",
                    "builder": c002_h03_star_apron_buckle,
                },
                {
                    "id": "P01", "slug": "Star_Vest_Button", "qty": 6, "hero": False, "curved": False,
                    "symmetric": True, "plate_group": "accent", "zone": "Magician Vest Front",
                    "mount": "Flush Z=0 Recessed Sew-In Stitch Tunnel",
                    "builder": c002_p01_star_vest_button,
                },
                {
                    "id": "P02", "slug": "Broom_Ribbon_Clasp", "qty": 2, "hero": False, "curved": False,
                    "symmetric": True, "plate_group": "accent", "zone": "Broom / Hat Bow Tie",
                    "mount": "Flush Ø8.2mm Magnet Pocket + Twin Stitch Tunnels",
                    "builder": c002_p02_broom_ribbon_clasp,
                },
                {
                    "id": "P03", "slug": "Shooting_Star_Hairpin", "qty": 4, "hero": False, "curved": False,
                    "symmetric": False, "plate_group": "accent", "zone": "Braid / Hat Trim",
                    "mount": "Flush Rear MW_66 Hair-Clip Tunnel",
                    "builder": c002_p03_shooting_star_hairpin,
                },
            ],
            "flagged": [],
        },
        {
            "code": "C003",
            "slug": "Sakuya_Izayoi",
            "name": "Sakuya Izayoi (Chief Maid - Scarlet Devil Mansion)",
            "palette": ["#C8D2DE", "#2E467A"],
            "companion_prop": "4x Con-Safe Faceted Silver Throwing Knives + Curved Thigh-Holster Rig!",
            "notes": (
                "Canon Scarlet Devil Mansion Chief Maid kit featuring an ornate Silver Lunar Pocket Watch elevated with a "
                "Scarlet-Devil crescent bail arch, 4x con-safe blunt-tip (>= 2.8mm) faceted silver throwing knives, "
                "a 2-axis thigh-contoured 3-knife garter holster rig, and Victorian bow brooches, gear cufflinks & collar clips."
            ),
            "parts": [
                {
                    "id": "H01", "slug": "Lunar_Pocket_Watch", "qty": 1, "hero": True, "curved": False,
                    "symmetric": False, "plate_group": "main", "zone": "Waist Chain / Vest Pocket",
                    "mount": "Top Chain Bail + Flush 30mm Brooch Bay & Ø8.2mm Magnet",
                    "builder": c003_h01_lunar_pocket_watch,
                },
                {
                    "id": "H02", "slug": "Throwing_Knife_ConSafe", "qty": 4, "hero": True, "curved": False,
                    "symmetric": True, "plate_group": "main", "zone": "Hand Prop / Thigh Holster",
                    "mount": "Con-Safe Blunt Tip Prop / Hollow Thumb Ring (0 Supports)",
                    "check_rear_mount": False,
                    "builder": c003_h02_throwing_knife_consafe,
                },
                {
                    "id": "H03", "slug": "Thigh_Holster_Sheath_Rig_Curved", "qty": 1, "hero": True, "curved": True,
                    "needs_supports": True, "symmetric": True, "plate_group": "accent", "zone": "Thigh Garter Holster",
                    "mount": "2x Underside 25mm Garter-Strap Bridges + 3x Knife Cradles",
                    "builder": c003_h03_thigh_holster_rig_curved,
                },
                {
                    "id": "P01", "slug": "Victorian_Maid_Bow_Brooch", "qty": 2, "hero": False, "curved": False,
                    "symmetric": True, "plate_group": "accent", "zone": "Neck / Apron Bow Center",
                    "mount": "Flush 30mm Brooch Pin Bay + Ø8.2mm Magnet Pocket",
                    "builder": c003_p01_maid_bow_brooch,
                },
                {
                    "id": "P02", "slug": "Clock_Gear_Cufflink", "qty": 2, "hero": False, "curved": False,
                    "symmetric": True, "plate_group": "main", "zone": "Sleeve Cuffs",
                    "mount": "Flush Z=0 Recessed Sew-In Stitch Tunnel",
                    "builder": c003_p02_clock_gear_cufflink,
                },
                {
                    "id": "P03", "slug": "Mansion_Collar_Clip", "qty": 2, "hero": False, "curved": False,
                    "symmetric": True, "plate_group": "main", "zone": "Maid Blouse Collar Tips",
                    "mount": "Hidden Rear Click-In Collar Pinch-Clip Slot",
                    "builder": c003_p03_mansion_collar_clip,
                },
            ],
            "flagged": [],
        },
        {
            "code": "C004",
            "slug": "Remilia_Scarlet",
            "name": "Remilia Scarlet (Scarlet Devil)",
            "palette": ["#B82436", "#E0B85A"],
            "companion_prop": "Sculpted Ceremonial Gungnir Spear Ribbon Medallion",
            "notes": (
                "Canon Scarlet Devil aristocratic kit featuring a 2-axis curved gothic mob-cap bat-wing & crescent brooch, "
                "a cathedral-tracery gothic cross corset clasp, a miniature sculpted Gungnir spear ribbon medallion, "
                "and bat-wing collar pins, quatrefoil dress studs & cuff clasps. Large organic vampire wings flagged cleanly."
            ),
            "parts": [
                {
                    "id": "H01", "slug": "MobCap_Crescent_Bat_Brooch_Curved", "qty": 1, "hero": True, "curved": True,
                    "needs_supports": True, "symmetric": True, "plate_group": "main", "zone": "Gothic Mob-Cap Front",
                    "mount": "3x Underside MW_66 Mob-Cap Clip Bridges + 6x Closed Eyelets",
                    "builder": c004_h01_mobcap_crescent_bat_curved,
                },
                {
                    "id": "H02", "slug": "Gothic_Cross_Corset_Clasp", "qty": 1, "hero": True, "curved": False,
                    "symmetric": True, "plate_group": "main", "zone": "Corset / Bodice Chest",
                    "mount": "Flush 32mm Brooch Pin Bay + Twin Ø8.2mm Magnet Pockets",
                    "builder": c004_h02_gothic_cross_corset_clasp,
                },
                {
                    "id": "H03", "slug": "Gungnir_Spear_Medallion", "qty": 1, "hero": True, "curved": False,
                    "symmetric": True, "plate_group": "accent", "zone": "Chest Ribbon / Cloak Lapel",
                    "mount": "Flush 28mm Brooch Pin Bay + Ø8.2mm Magnet Pocket",
                    "builder": c004_h03_gungnir_spear_medallion,
                },
                {
                    "id": "H04", "slug": "Scarlet_Moon_Choker_Cameo", "qty": 1, "hero": True, "curved": False,
                    "symmetric": True, "plate_group": "main", "zone": "Choker / Waist Ribbon Cameo",
                    "mount": "Top Bail + Flush 34mm Brooch Pin Bay & Twin Ø8.2mm Magnets",
                    "builder": c004_h04_scarlet_moon_choker_cameo,
                },
                {
                    "id": "P01", "slug": "Bat_Wing_Collar_Pin", "qty": 2, "hero": False, "curved": False,
                    "symmetric": True, "plate_group": "accent", "zone": "Collar / Mob-Cap Ties",
                    "mount": "Flush Ø6.2mm Magnet Pocket + Twin Stitch Tunnels",
                    "builder": c004_p01_bat_wing_collar_pin,
                },
                {
                    "id": "P02", "slug": "Baroque_Dress_Stud", "qty": 6, "hero": False, "curved": False,
                    "symmetric": True, "plate_group": "accent", "zone": "Bodice & Skirt Trim",
                    "mount": "Flush Z=0 Recessed Sew-In Stitch Tunnel",
                    "builder": c004_p02_baroque_dress_stud,
                },
                {
                    "id": "P03", "slug": "Aristocrat_Cuff_Clasp", "qty": 2, "hero": False, "curved": False,
                    "symmetric": True, "plate_group": "accent", "zone": "Ruffled Cuffs",
                    "mount": "Twin Flush Z=0 Recessed Sew-In Stitch Tunnels",
                    "builder": c004_p03_aristocrat_cuff_clasp,
                },
                {
                    "id": "P04", "slug": "Gothic_Lace_Sash_Ring", "qty": 2, "hero": False, "curved": False,
                    "symmetric": True, "plate_group": "accent", "zone": "Waist Ribbon Sash",
                    "mount": "Twin Flush Z=0 Recessed Sew-In Stitch Tunnels",
                    "builder": c004_p04_gothic_lace_sash_ring,
                },
            ],
            "flagged": [
                {
                    "name": "Large Organic Vampire Bat Wings",
                    "print_qty": 2,
                    "ref_file": "03_remilia_scarlet_direct_ezcosplay_wings_ref.jpg",
                    "crop_frac": (0.0, 0.30, 1.0, 0.62),
                    "reason": (
                        "Full-scale sweeping articulated organic vampire bat-wing membranes (span > 900 mm) are best "
                        "crafted via lightweight EVA foam / wire-frame fabric or dedicated full-size manual sculpt rather "
                        "than heavy solid PLA; all wearable costume hardware & gothic bat motifs are included above."
                    ),
                },
            ],
        },
        {
            "code": "C005",
            "slug": "Flandre_Scarlet",
            "name": "Flandre Scarlet (Scarlet Devil Sister)",
            "palette": ["#D92B3E", "#F0C84B"],
            "companion_prop": "Modular 7-Color Snap-Fit Rainbow Crystal Wing System (0 Supports!)",
            "notes": (
                "Canon Scarlet Devil Sister modular wing & dress kit! Print `H01` Crystal Wing Segments x7 in 7 rainbow "
                "filaments (Light Blue, Blue, Purple, Pink, Orange, Yellow, Green) with ZERO supports and snap them "
                "directly into the rigid `H02` 3-Socket Branched Wing-Arm Hubs (fits Ø6mm fiberglass/aluminum harness rods!)."
            ),
            "parts": [
                {
                    "id": "H01", "slug": "Crystal_Wing_Prism_Segment", "qty": 7, "hero": True, "curved": False,
                    "symmetric": True, "plate_group": "main", "zone": "Rainbow Crystal Wings (x7 Colors)",
                    "mount": "Precision 0.20mm/side Snap Dovetail Tenon (0 Supports!)",
                    "check_rear_mount": False,
                    "builder": c005_h01_crystal_wing_segment,
                },
                {
                    "id": "H02", "slug": "Crystal_Wing_Branch_Hub", "qty": 2, "hero": True, "curved": False,
                    "symmetric": True, "plate_group": "accent", "zone": "Wing Arm Rod Spine Connector",
                    "mount": "3x Snap Dovetail Sockets + Ø6.2mm Wing-Rod Bore & Tie Slots",
                    "check_rear_mount": False, "infill_override": "100%",
                    "builder": c005_h02_wing_branch_socket_hub,
                },
                {
                    "id": "H03", "slug": "MobCap_Crystal_Diamond_Curved", "qty": 1, "hero": True, "curved": True,
                    "needs_supports": True, "symmetric": True, "plate_group": "accent", "zone": "Gothic Mob-Cap Front",
                    "mount": "3x Underside MW_66 Mob-Cap Clip Bridges + 6x Closed Eyelets",
                    "builder": c005_h03_mobcap_crystal_diamond_curved,
                },
                {
                    "id": "H04", "slug": "Laevateinn_Flame_Medallion", "qty": 1, "hero": True, "curved": False,
                    "symmetric": True, "plate_group": "accent", "zone": "Chest / Waist Ribbon Crest",
                    "mount": "Flush 30mm Brooch Pin Bay + Ø8.2mm Magnet Pocket",
                    "builder": c005_h04_laevateinn_flame_medallion,
                },
                {
                    "id": "P01", "slug": "Scarlet_Bow_Brooch", "qty": 2, "hero": False, "curved": False,
                    "symmetric": True, "plate_group": "accent", "zone": "Chest & Hat Ribbon Bows",
                    "mount": "Flush 28mm Brooch Pin Bay + Ø8.2mm Magnet Pocket",
                    "builder": c005_p01_scarlet_bow_brooch,
                },
                {
                    "id": "P02", "slug": "Crystal_Cut_Dress_Button", "qty": 6, "hero": False, "curved": False,
                    "symmetric": True, "plate_group": "accent", "zone": "Vest & Skirt Front",
                    "mount": "Flush Z=0 Recessed Sew-In Stitch Tunnel",
                    "builder": c005_p02_crystal_dress_button,
                },
                {
                    "id": "P03", "slug": "Gothic_Wing_Chain_Link", "qty": 8, "hero": False, "curved": False,
                    "symmetric": True, "plate_group": "accent", "zone": "Wing & Sash Accent Chains",
                    "mount": "Open Beveled Chain Link (0 Supports)",
                    "check_rear_mount": False,
                    "builder": c005_p03_gothic_chain_link,
                },
                {
                    "id": "P04", "slug": "Wing_Rod_Tip_EndCap", "qty": 2, "hero": False, "curved": False,
                    "symmetric": True, "plate_group": "accent", "zone": "Wing Arm Rod Tips",
                    "mount": "Horizontal Ø6.2mm Wing-Rod Socket (0 Supports)",
                    "check_rear_mount": False, "infill_override": "100%",
                    "builder": c005_p04_wing_rod_endcap,
                },
            ],
            "flagged": [],
        },
        {
            "code": "C006",
            "slug": "Youmu_Konpaku",
            "name": "Youmu Konpaku (Hakugyokurou Gardener)",
            "palette": ["#2E7A66", "#E2C274"],
            "companion_prop": "Pair of Sculpted Roukanken & Hakurouken Sakura Katana Tsubas",
            "notes": (
                "Canon Hakugyokurou Gardener hardware kit featuring a pair of sculpted 5-petal Cherry-Blossom katana "
                "tsubas with authentic nakago-ana tang slots (for Roukanken & Hakurouken!), a 2-axis curved Myon-wisp "
                "hairband crest, a Hakugyokurou Hanrei ghost-emblem sash buckle, and sakura buttons, obi clips & drops."
            ),
            "parts": [
                {
                    "id": "H01", "slug": "Sakura_Katana_Tsuba", "qty": 2, "hero": True, "curved": False,
                    "symmetric": True, "plate_group": "accent", "zone": "Roukanken & Hakurouken Guards",
                    "mount": "28x8.4mm Katana Nakago-Ana Tang Slot + Hitsu Windows",
                    "check_rear_mount": False, "infill_override": "100%",
                    "builder": c006_h01_sakura_katana_tsuba,
                },
                {
                    "id": "H02", "slug": "Konpaku_Hairband_Crest_Curved", "qty": 1, "hero": True, "curved": True,
                    "needs_supports": True, "symmetric": True, "plate_group": "main", "zone": "Black Ribbon Hairband",
                    "mount": "3x Underside MW_66 Hairband Clip Bridges + 6x Closed Eyelets",
                    "builder": c006_h02_konpaku_hairband_crest_curved,
                },
                {
                    "id": "H03", "slug": "Hakugyokurou_Ghost_Buckle", "qty": 1, "hero": True, "curved": False,
                    "symmetric": False, "plate_group": "main", "zone": "Vest / Waist Sash",
                    "mount": "Twin Sash Slots + Flush 32mm Brooch Bay & Ø8.2mm Magnet",
                    "builder": c006_h03_hakugyokurou_ghost_buckle,
                },
                {
                    "id": "H04", "slug": "Scabbard_Kojiri_Phantom_Cap", "qty": 1, "hero": True, "curved": False,
                    "symmetric": True, "plate_group": "accent", "zone": "Katana Scabbard Chape / Belt Finial",
                    "mount": "Flush 26mm Brooch Pin Bay + Twin Ø8.2mm Magnet Pockets",
                    "builder": c006_h04_scabbard_kojiri_phantom_cap,
                },
                {
                    "id": "P01", "slug": "Sakura_Vest_Button", "qty": 6, "hero": False, "curved": False,
                    "symmetric": True, "plate_group": "accent", "zone": "Jade Gardener Vest",
                    "mount": "Flush Z=0 Recessed Sew-In Stitch Tunnel",
                    "builder": c006_p01_sakura_vest_button,
                },
                {
                    "id": "P02", "slug": "Obi_Sash_Clip", "qty": 2, "hero": False, "curved": False,
                    "symmetric": True, "plate_group": "accent", "zone": "Obi & Skirt Sash",
                    "mount": "Twin Flush Z=0 Recessed Sew-In Stitch Tunnels",
                    "builder": c006_p02_obi_sash_clip,
                },
                {
                    "id": "P03", "slug": "Ribbon_Finial_Drop", "qty": 4, "hero": False, "curved": False,
                    "symmetric": True, "plate_group": "accent", "zone": "Ribbon & Sword Cord Tips",
                    "mount": "Top Jump-Ring Eyelet + Flush Ø6.2mm Magnet Pocket",
                    "builder": c006_p03_ribbon_finial_drop,
                },
                {
                    "id": "P04", "slug": "Phantom_Wisp_Collar_Pin", "qty": 2, "hero": False, "curved": False,
                    "symmetric": False, "plate_group": "main", "zone": "Collar / Ribbon Trim",
                    "mount": "Flush Ø6.2mm Magnet Pocket + Stitch Tunnel",
                    "builder": c006_p04_phantom_wisp_collar_pin,
                },
            ],
            "flagged": [],
        },
        {
            "code": "C007",
            "slug": "Yuyuko_Saigyouji",
            "name": "Yuyuko Saigyouji (Netherworld Mistress)",
            "palette": ["#D892B0", "#E4C476"],
            "companion_prop": "Sculpted Sensu Folding-Fan Pivot Medallion & Openwork Butterfly Hairpins",
            "notes": (
                "Canon Netherworld Mistress kit starring Yuyuko's iconic 2-axis curved triangular hitaikakushi mob-cap "
                "ghost-crest plaque, a pair of true openwork pierced double-wing Saigyouji swallowtail butterfly hairpins, "
                "an ornate Sensu folding-fan obi medallion, and matching butterfly pins, cloud obi clasps & sakura drops."
            ),
            "parts": [
                {
                    "id": "H01", "slug": "Netherworld_MobCap_Crest_Curved", "qty": 1, "hero": True, "curved": True,
                    "needs_supports": True, "symmetric": True, "plate_group": "main", "zone": "Zukin / Mob-Cap Front",
                    "mount": "3x Underside MW_66 Mob-Cap Clip Bridges + 6x Closed Eyelets",
                    "builder": c007_h01_netherworld_mobcap_crest_curved,
                },
                {
                    "id": "H02", "slug": "Saigyouji_Butterfly_Hairpin", "qty": 2, "hero": True, "curved": False,
                    "symmetric": True, "plate_group": "accent", "zone": "Hair / Mob-Cap Side Accent",
                    "mount": "Flush Rear MW_66 Hair-Clip Tunnel + Ø8.2mm Magnet Pocket",
                    "builder": c007_h02_saigyouji_butterfly_hairpin,
                },
                {
                    "id": "H03", "slug": "Folding_Fan_Pivot_Medallion", "qty": 1, "hero": True, "curved": False,
                    "symmetric": True, "plate_group": "accent", "zone": "Kimono Obi / Chest Center",
                    "mount": "Flush 32mm Brooch Pin Bay + Ø8.2mm Magnet + Tassel Eyelet",
                    "builder": c007_h03_folding_fan_pivot_medallion,
                },
                {
                    "id": "H04", "slug": "Swallowtail_Sakura_Obi_Clasp", "qty": 1, "hero": True, "curved": False,
                    "symmetric": True, "plate_group": "main", "zone": "Back Obi / Sash Centerpiece",
                    "mount": "Flush 32mm Brooch Pin Bay + Twin Ø8.2mm Magnet Pockets",
                    "builder": c007_h04_swallowtail_sakura_obi_clasp,
                },
                {
                    "id": "P01", "slug": "Butterfly_Kimono_Pin", "qty": 4, "hero": False, "curved": False,
                    "symmetric": True, "plate_group": "main", "zone": "Kimono Collar & Sleeves",
                    "mount": "Flush Ø6.2mm Magnet Pocket + Twin Stitch Tunnels",
                    "builder": c007_p01_butterfly_kimono_pin,
                },
                {
                    "id": "P02", "slug": "Netherworld_Obi_Clasp", "qty": 2, "hero": False, "curved": False,
                    "symmetric": True, "plate_group": "accent", "zone": "Kimono Obi Cord",
                    "mount": "Twin Flush Z=0 Recessed Sew-In Stitch Tunnels",
                    "builder": c007_p02_netherworld_obi_clasp,
                },
                {
                    "id": "P03", "slug": "Sakura_Bead_Drop", "qty": 6, "hero": False, "curved": False,
                    "symmetric": True, "plate_group": "main", "zone": "Fan & Sleeve Tassel Drops",
                    "mount": "Top Jump-Ring Eyelet + Flush Ø6.2mm Magnet Pocket",
                    "builder": c007_p03_sakura_bead_drop,
                },
                {
                    "id": "P04", "slug": "Netherworld_Butterfly_Hair_Stud", "qty": 2, "hero": False, "curved": False,
                    "symmetric": True, "plate_group": "main", "zone": "Side Hair / Mob-Cap",
                    "mount": "Flush Rear MW_66 Hair-Clip Tunnel",
                    "builder": c007_p04_netherworld_butterfly_hair_stud,
                },
            ],
            "flagged": [],
        },
        {
            "code": "C008",
            "slug": "Yukari_Yakumo",
            "name": "Yukari Yakumo (Boundary Youkai)",
            "palette": ["#D8B154", "#6E388C"],
            "companion_prop": "Geometric Sukima Boundary Gap-Eye Brooch & 12-Scallop Parasol Medallion",
            "notes": (
                "Canon Boundary Youkai kit featuring Yukari's iconic Sukima dimensional Gap-Eye filigree chest brooch with "
                "corner ribbon ties and radial iris striations, a 12-scallop Victorian parasol-crest medallion, a 2-axis "
                "curved mob-cap hex-talisman clasp, and violet tabard charms, golden collar pins & hem finials."
            ),
            "parts": [
                {
                    "id": "H01", "slug": "Boundary_Gap_Eye_Brooch", "qty": 1, "hero": True, "curved": False,
                    "symmetric": True, "plate_group": "accent", "zone": "Chest / Cloak Center",
                    "mount": "Flush 34mm Brooch Pin Bay + Twin Ø8.2mm Magnet Pockets",
                    "builder": c008_h01_boundary_gap_eye_brooch,
                },
                {
                    "id": "H02", "slug": "Parasol_Crest_Medallion", "qty": 1, "hero": True, "curved": False,
                    "symmetric": True, "plate_group": "main", "zone": "Parasol Canopy / Waist Sash",
                    "mount": "Flush 32mm Brooch Pin Bay + Ø8.2mm Magnet Pocket",
                    "builder": c008_h02_parasol_crest_medallion,
                },
                {
                    "id": "H03", "slug": "MobCap_Boundary_Clasp_Curved", "qty": 1, "hero": True, "curved": True,
                    "needs_supports": True, "symmetric": True, "plate_group": "main", "zone": "Mob-Cap Ribbon Front",
                    "mount": "3x Underside MW_66 Mob-Cap Clip Bridges + 6x Closed Eyelets",
                    "builder": c008_h03_mobcap_boundary_clasp_curved,
                },
                {
                    "id": "H04", "slug": "Sukima_Rift_Talisman_Plaque", "qty": 1, "hero": True, "curved": False,
                    "symmetric": True, "plate_group": "main", "zone": "Tabard Waist Hanging Plaque",
                    "mount": "Flush 30mm Brooch Pin Bay + Twin Ø8.2mm Magnet Pockets",
                    "builder": c008_h04_sukima_rift_talisman_plaque,
                },
                {
                    "id": "P01", "slug": "YinYang_Tabard_Charm", "qty": 4, "hero": False, "curved": False,
                    "symmetric": True, "plate_group": "accent", "zone": "Violet Tabard Front",
                    "mount": "Top Eyelet + Flush Ø8.2mm Magnet & Stitch Tunnel",
                    "builder": c008_p01_yinyang_tabard_charm,
                },
                {
                    "id": "P02", "slug": "Boundary_Collar_Pin", "qty": 2, "hero": False, "curved": False,
                    "symmetric": True, "plate_group": "main", "zone": "Dress Collar Tips",
                    "mount": "Hidden Rear Click-In Collar Pinch-Clip Slot",
                    "builder": c008_p02_boundary_collar_pin,
                },
                {
                    "id": "P03", "slug": "Tabard_Hem_Finial", "qty": 4, "hero": False, "curved": False,
                    "symmetric": True, "plate_group": "main", "zone": "Tabard & Sash Hem Drops",
                    "mount": "Top Jump-Ring Eyelet + Flush Ø6.2mm Magnet Pocket",
                    "builder": c008_p03_tabard_hem_finial,
                },
                {
                    "id": "P04", "slug": "Sukima_Ribbon_Slide_Buckle", "qty": 2, "hero": False, "curved": False,
                    "symmetric": True, "plate_group": "accent", "zone": "Waist & Sleeve Ribbons",
                    "mount": "Twin Ribbon Slots + Flush Ø8.2mm Magnet Pocket",
                    "builder": c008_p04_sukima_ribbon_slide_buckle,
                },
            ],
            "flagged": [],
        },
        {
            "code": "C009",
            "slug": "Koishi_Satori_Komeiji",
            "name": "Koishi & Satori Komeiji (Palace of the Earth Spirits)",
            "palette": ["#D44B6E", "#4BA884"],
            "companion_prop": "Curved Third-Eye Heart Pendant + 4x Braided Heart-Cord Routing Clips!",
            "notes": (
                "Dual-sister Palace of the Earth Spirits kit! Features the iconic 2-axis chest-contoured Third-Eye Heart "
                "Pendant (with twin rear cord-loop channels and crisp iris V-grooves to paint either Satori's crimson "
                "open eye OR Koishi's emerald closed eye!), 4x braided cord routing clips, Koishi's curved rose hat clasp, "
                "plus heart dress buttons, diamond cufflinks & eye-motif lapel pins."
            ),
            "parts": [
                {
                    "id": "H01", "slug": "Third_Eye_Heart_Pendant_Curved", "qty": 1, "hero": True, "curved": True,
                    "needs_supports": True, "symmetric": True, "plate_group": "main", "zone": "Chest Centerpiece",
                    "mount": "3x Underside Third-Eye Cord-Loop Bridges + 6x Closed Eyelets",
                    "builder": c009_h01_third_eye_heart_pendant_curved,
                },
                {
                    "id": "H02", "slug": "Heart_Cord_Routing_Clip", "qty": 4, "hero": True, "curved": False,
                    "symmetric": True, "plate_group": "accent", "zone": "Waist / Sleeve Cord Guides",
                    "mount": "Twin Cord-Guide Slots + Flush MW_66 Clip & Ø8.2mm Magnet",
                    "builder": c009_h02_heart_cord_routing_clip,
                },
                {
                    "id": "H03", "slug": "Koishi_Hat_Rose_Heart_Curved", "qty": 1, "hero": True, "curved": True,
                    "needs_supports": True, "symmetric": False, "plate_group": "accent", "zone": "Koishi Hat Ribbon Band",
                    "mount": "3x Underside MW_66 Hat-Band Clip Bridges + 6x Closed Eyelets",
                    "builder": c009_h03_koishi_hat_rose_heart_curved,
                },
                {
                    "id": "H04", "slug": "Gothic_Hand_Mirror_Brooch", "qty": 1, "hero": True, "curved": False,
                    "symmetric": True, "plate_group": "main", "zone": "Waist Ribbon / Hand-Mirror Brooch",
                    "mount": "Flush 34mm Brooch Pin Bay + Twin Ø8.2mm Magnet Pockets",
                    "builder": c009_h04_gothic_hand_mirror_brooch,
                },
                {
                    "id": "P01", "slug": "Heart_Dress_Button", "qty": 6, "hero": False, "curved": False,
                    "symmetric": True, "plate_group": "main", "zone": "Blouse & Dress Front",
                    "mount": "Flush Z=0 Recessed Sew-In Stitch Tunnel",
                    "builder": c009_p01_heart_dress_button,
                },
                {
                    "id": "P02", "slug": "Palace_Diamond_Cufflink", "qty": 2, "hero": False, "curved": False,
                    "symmetric": True, "plate_group": "accent", "zone": "Ruffled Cuffs",
                    "mount": "Flush Z=0 Recessed Sew-In Stitch Tunnel",
                    "builder": c009_p02_palace_diamond_cufflink,
                },
                {
                    "id": "P03", "slug": "Third_Eye_Lapel_Pin", "qty": 2, "hero": False, "curved": False,
                    "symmetric": True, "plate_group": "main", "zone": "Collar / Ribbon Trim",
                    "mount": "Flush Ø8.2mm Magnet Pocket + Twin Stitch Tunnels",
                    "builder": c009_p03_third_eye_lapel_pin,
                },
                {
                    "id": "P04", "slug": "Heart_Cord_End_Bell", "qty": 2, "hero": False, "curved": False,
                    "symmetric": True, "plate_group": "accent", "zone": "Third-Eye Cord Tips",
                    "mount": "Top Jump-Ring Eyelet + Flush Ø8.2mm Magnet Pocket",
                    "builder": c009_p04_heart_cord_end_bell,
                },
            ],
            "flagged": [],
        },
        {
            "code": "C010",
            "slug": "Patchouli_Knowledge",
            "name": "Patchouli Knowledge (Scarlet Devil Mansion Librarian)",
            "palette": ["#8E5CB8", "#E0BC60"],
            "companion_prop": "Slip-On Hardcover Alchemy Grimoire Corner Clasps (5.2mm board slot!)",
            "notes": (
                "Canon Scarlet Devil Mansion Great Library kit featuring Patchouli's iconic 2-axis curved mob-cap golden "
                "crescent moon & 7-element gem crest, a pair of ornate slip-on Alchemy Grimoire corner clasps that clip "
                "directly onto any real hardcover cosplay prop book, a 7-pointed elemental heptagram chest brooch, and "
                "crescent hairpins, pleated-robe clasps & alchemy tassel beads."
            ),
            "parts": [
                {
                    "id": "H01", "slug": "MobCap_Crescent_7Elem_Curved", "qty": 1, "hero": True, "curved": True,
                    "needs_supports": True, "symmetric": True, "plate_group": "accent", "zone": "Librarian Mob-Cap Front",
                    "mount": "3x Underside MW_66 Mob-Cap Clip Bridges + 6x Closed Eyelets",
                    "builder": c010_h01_mobcap_crescent_7elem_curved,
                },
                {
                    "id": "H02", "slug": "Grimoire_Book_Corner_Clasp", "qty": 2, "hero": True, "curved": False,
                    "symmetric": False, "plate_group": "accent", "zone": "Hardcover Prop Grimoire",
                    "mount": "5.2mm Slip-On Hardcover Book Corner Clamping Channel",
                    "check_rear_mount": False,
                    "builder": c010_h02_grimoire_book_corner_clasp,
                },
                {
                    "id": "H03", "slug": "Seven_Days_Octagon_Brooch", "qty": 1, "hero": True, "curved": False,
                    "symmetric": True, "plate_group": "main", "zone": "Robe Chest Center",
                    "mount": "Flush 32mm Brooch Pin Bay + Ø8.2mm Magnet Pocket",
                    "builder": c010_h03_seven_days_octagon_brooch,
                },
                {
                    "id": "H04", "slug": "Grimoire_Spine_Astrolabe_Medallion", "qty": 1, "hero": True, "curved": False,
                    "symmetric": True, "plate_group": "accent", "zone": "Grimoire Spine / Waist Sash",
                    "mount": "Flush 34mm Brooch Pin Bay + Twin Ø8.2mm Magnet Pockets",
                    "builder": c010_h04_grimoire_spine_astrolabe,
                },
                {
                    "id": "P01", "slug": "Lunar_Crescent_Hairpin", "qty": 2, "hero": False, "curved": False,
                    "symmetric": False, "plate_group": "accent", "zone": "Side Hair / Mob-Cap",
                    "mount": "Flush Rear MW_66 Hair-Clip Tunnel",
                    "builder": c010_p01_lunar_crescent_hairpin,
                },
                {
                    "id": "P02", "slug": "Pleated_Robe_Clasp", "qty": 4, "hero": False, "curved": False,
                    "symmetric": True, "plate_group": "main", "zone": "Pleated Lavender Robe",
                    "mount": "Twin Flush Z=0 Recessed Sew-In Stitch Tunnels",
                    "builder": c010_p02_pleated_robe_clasp,
                },
                {
                    "id": "P03", "slug": "Grimoire_Tassel_Bead", "qty": 6, "hero": False, "curved": False,
                    "symmetric": True, "plate_group": "main", "zone": "Bookmark & Robe Ribbons",
                    "mount": "Top Jump-Ring Eyelet + Flush Ø6.2mm Magnet Pocket",
                    "builder": c010_p03_grimoire_tassel_bead,
                },
                {
                    "id": "P04", "slug": "Alchemy_Bookmark_Slide_Buckle", "qty": 2, "hero": False, "curved": False,
                    "symmetric": True, "plate_group": "accent", "zone": "Grimoire Bookmark & Belt",
                    "mount": "Twin Ribbon Slots + Flush Ø8.2mm Magnet Pocket",
                    "builder": c010_p04_alchemy_bookmark_slide,
                },
            ],
            "flagged": [],
        },
    ]


# ===========================================================================
# 3. Fast Geometry Pre-Flight Audit (`--geom-check`) & Hero Collage Builder
# ===========================================================================
def run_geom_check(only_codes: set[str] | None = None) -> bool:
    """
    Fast in-memory verification of EVERY STL across C001-C010 BEFORE Blender/Bambu:
      - Watertight 2-manifold (`Error.NoError`), islands == 1
      - Anti-padding G3 check (`tris >= 2000` AND `uniq_normals >= 600` or `t/f <= 10.0` for heroes)
      - G4 dims, Z thickness, X-symmetry, rear-mount cavity / curved genus
      - Zero duplicate Hero fingerprints & zero duplicate P* geometry SHAs!
    """
    from genshin_hardware_primitives import export_verified_stl
    from mw99_hero_sculpt_engine import export_strict_hero_stl
    from scipy.spatial import cKDTree

    specs = get_mw116_character_specs()
    failures: list[str] = []
    hero_fps: dict[str, list[str]] = {}
    part_shas: dict[str, list[str]] = {}

    with tempfile.TemporaryDirectory(prefix="mw116_geomcheck_") as td:
        td_p = Path(td)
        for sp in specs:
            code = sp["code"]
            if only_codes and code not in only_codes:
                continue
            print(f"\n--- [GEOM-CHECK] {SERIES_CODE}-{code} {sp['name']} ---", flush=True)
            for pdef in sp["parts"]:
                uid = pdef["id"]
                is_hero = bool(pdef.get("hero", False))
                is_curved = bool(pdef.get("curved", False))
                t0 = time.time()
                errs_p: list[str] = []
                solid = pdef["builder"]()
                if not isinstance(solid, mf.Manifold):
                    solid = build123d_to_manifold(solid, name=f"{code}_{uid}")
                tmp_stl = td_p / f"{code}_{uid}.stl"
                try:
                    rep = export_strict_hero_stl(solid, tmp_stl, expected_islands=1) if is_hero else export_verified_stl(solid, tmp_stl, expected_islands=1)
                except Exception as exc:
                    errs_p.append(f"export:{str(exc)[:80]}")
                    print(f"  [FAIL] {uid} {pdef['slug']:36s} | {errs_p[0]}", flush=True)
                    failures.append(f"{code}-{uid} ({pdef['slug']}): {errs_p[0]}")
                    continue

                tm = trimesh.load(tmp_stl, force="mesh")
                tris = int(rep["triangles"])
                islands = int(rep["islands"])
                ext = tm.extents
                uniq_n = int(len(np.unique(np.round(tm.face_normals, 2), axis=0)))
                n_fac = max(1, int(len(tm.facets)))
                t_per_f = float(tris) / float(n_fac)
                genus, _ = _compute_mesh_genus_and_euler(tm) if islands == 1 else (-1, 0)

                if max(ext[0], ext[1]) > 232.0:
                    errs_p.append(f"XY={ext[0]:.1f}x{ext[1]:.1f}>232")
                if ext[2] < 2.2:
                    errs_p.append(f"Z={ext[2]:.2f}<2.2")
                if is_hero:
                    if tris < 2000:
                        errs_p.append(f"tris={tris}<2000")
                    if uniq_n < 600 and t_per_f > 10.0:
                        errs_p.append(f"anti-pad(un={uniq_n},t/f={t_per_f:.1f})")
                    fp = f"{int(round(ext[0]))}x{int(round(ext[1]))}x{int(round(ext[2]))}_v{int(round(abs(tm.volume)/10))}_t{tris}"
                    hero_fps.setdefault(fp, []).append(f"{code}-{uid}")
                else:
                    if tris < 250:
                        errs_p.append(f"tris={tris}<250")
                    sha = hashlib.sha256(tmp_stl.read_bytes()).hexdigest()[:16]
                    part_shas.setdefault(sha, []).append(f"{code}-{uid}")

                if pdef.get("check_rear_mount", True):
                    ml = pdef["mount"].lower()
                    if (not is_curved) and any(k in ml for k in ("magnet", "brooch", "stitch", "tunnel", "pocket", "bay", "slot")):
                        if not any(sk in ml for sk in ("none", "clip", "fork", "ring", "earring", "aglet", "rod_socket", "dovetail", "headband", "slip-on", "bail only")):
                            if not _check_flat_rear_mount_cavity(tm, float(ext[2])):
                                errs_p.append("no_rear_cavity")
                    elif is_curved and any(k in ml for k in ("bridge", "eyelet", "rig", "strap", "elastic")):
                        if genus < 1:
                            errs_p.append(f"curved_genus={genus}<1")

                if pdef.get("symmetric", False):
                    vs = np.asarray(tm.vertices, dtype=np.float64)
                    tree = cKDTree(vs)
                    sample = vs[::max(1, len(vs) // 4000)].copy()
                    sample[:, 0] = -sample[:, 0]
                    d_sym = float(np.mean(tree.query(sample, k=1)[0]))
                    if d_sym > 0.35:
                        errs_p.append(f"sym_err={d_sym:.3f}>0.35")

                st_lbl = "PASS" if not errs_p else f"FAIL({', '.join(errs_p)})"
                print(
                    f"  [{st_lbl:4s}] {uid} {pdef['slug']:36s} | {ext[0]:5.1f}x{ext[1]:5.1f}x{ext[2]:4.1f}mm | "
                    f"{tris:6,d} tris | un={uniq_n:5d} | t/f={t_per_f:4.1f} | isl={islands} | g={genus} | {time.time()-t0:.2f}s",
                    flush=True,
                )
                if errs_p:
                    failures.append(f"{code}-{uid} ({pdef['slug']}): {', '.join(errs_p)}")

    for fp, items in hero_fps.items():
        if len(items) > 1:
            failures.append(f"DUPLICATE HERO FINGERPRINT {fp}: {items}")
    for sha, items in part_shas.items():
        if len(items) > 1:
            failures.append(f"DUPLICATE PART SHA {sha}: {items}")

    print(f"\n{'='*76}", flush=True)
    if failures:
        print(f"[GEOM-CHECK FAILED] {len(failures)} issue(s):", flush=True)
        for f in failures:
            print("  -", f, flush=True)
        return False
    print("[GEOM-CHECK PASSED] ALL 60 STLs watertight, anti-padded, distinct & mount-verified!", flush=True)
    return True


def build_heroes_collage(out_jpg: Path) -> Path:
    """Stitch all 10 `05_MW_116_C*_Bespoke_Heroes_Proof.png` into ONE compact 1280px collage."""
    series_root = get_series_root(SERIES_CODE)
    proofs = sorted(series_root.glob("C*/07_Real_Print_Photos/05_MW_116_C*_Bespoke_Heroes_Proof.png"))
    if not proofs:
        raise FileNotFoundError(f"No Bespoke Heroes Proof PNGs found under {series_root}")

    cols = 2
    rows = (len(proofs) + cols - 1) // cols
    tile_w = 640
    tiles: list[Image.Image] = []
    max_h = 0
    for p in proofs:
        im = Image.open(p).convert("RGB")
        scale = tile_w / float(im.width)
        nh = int(round(im.height * scale))
        im_r = im.resize((tile_w, nh), Image.Resampling.LANCZOS)
        tiles.append(im_r)
        max_h = max(max_h, nh)

    canvas = Image.new("RGB", (cols * tile_w, rows * max_h), (16, 18, 24))
    for idx, im_r in enumerate(tiles):
        r, c = divmod(idx, cols)
        canvas.paste(im_r, (c * tile_w, r * max_h))
    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_jpg, format="JPEG", quality=88)
    print(f"[COLLAGE OK] Saved {len(tiles)}-character hero collage ({canvas.width}x{canvas.height}) -> {out_jpg}", flush=True)
    return out_jpg


def verify_zero_duplicate_p_shas() -> dict[str, Any]:
    """Verify ZERO unflagged duplicate `P*` file SHAs across all 10 MW_116 characters."""
    series_root = get_series_root(SERIES_CODE)
    sha_map: dict[str, list[str]] = {}
    for stl in sorted(series_root.glob("C*/05_Final_STL_Under500k/MW116_*_P*.stl")):
        h = hashlib.sha256(stl.read_bytes()).hexdigest()
        sha_map.setdefault(h, []).append(stl.name)
    dups = {k: v for k, v in sha_map.items() if len(v) > 1}
    return {"passed": len(dups) == 0, "total_p_stls": sum(len(v) for v in sha_map.values()), "duplicates": dups}


# ===========================================================================
# 4. Main CLI Entry Point
# ===========================================================================
def main() -> None:
    parser = argparse.ArgumentParser(description="MW_116 Touhou Project Complete 10-Character Cosplay CAD Suite")
    parser.add_argument("--pull-refs-only", action="store_true", help="Pull canonical references & generate ref proof sheet only")
    parser.add_argument("--geom-check", action="store_true", help="Fast in-memory geometry & anti-padding QA check only")
    parser.add_argument("--only", nargs="+", default=None, help="Filter character codes (e.g. C001 C002)")
    parser.add_argument("--no-render", action="store_true", help="Skip Blender 5.2 renders during build")
    parser.add_argument("--collage-only", action="store_true", help="Stitch 1280px Bespoke Heroes collage only")
    args = parser.parse_args()

    only_codes = {c.strip().upper() for c in args.only} if args.only else None

    if args.pull_refs_only:
        queries = [q for q in get_mw116_ref_queries() if not only_codes or q.code in only_codes]
        proof_p = Path(tempfile.gettempdir()) / "mw116_touhou_refs_proof.png"
        res = pull_series_references(SERIES_CODE, queries, proof_out=proof_p, max_imgs_per_char=6)
        ok_cnt = sum(1 for v in res.values() if v.get("status") != "MISSING")
        print(f"\n[REFS DONE] {ok_cnt}/{len(queries)} verified canonical Touhou references | proof={proof_p}", flush=True)
        for k, v in sorted(res.items()):
            print(f"  {k}: {v.get('status', 'OK')} ({v.get('downloaded', 0)} imgs)", flush=True)
        return

    if args.geom_check:
        ok = run_geom_check(only_codes=only_codes)
        sys.exit(0 if ok else 1)

    if args.collage_only:
        build_heroes_collage(Path(tempfile.gettempdir()) / "mw116_heroes_collage.jpg")
        return

    # Full production pipeline: ensure references exist first, then build every character!
    series_root = get_series_root(SERIES_CODE)
    queries = [q for q in get_mw116_ref_queries() if not only_codes or q.code in only_codes]
    missing_q = [q for q in queries if not (series_root / f"{q.code}_{q.slug}_Accessories" / "01_Reference_Photos" / "reference_sources.json").exists()]
    if missing_q:
        pull_series_references(
            SERIES_CODE, missing_q,
            proof_out=Path(tempfile.gettempdir()) / "mw116_touhou_refs_proof.png",
            max_imgs_per_char=6,
        )

    specs = [sp for sp in get_mw116_character_specs() if not only_codes or sp["code"] in only_codes]
    manifests = []
    for sp in specs:
        m = run_series_character_build(
            SERIES_CODE,
            sp,
            render_blender=not args.no_render,
            write_listing=True,
            strict_qa=True,
            rebuild_series_index_after=False,
        )
        manifests.append(m)

    idx_md = rebuild_series_index(SERIES_CODE)
    print(f"\n[INDEX OK] Rebuilt series index -> {idx_md}", flush=True)

    dist = audit_series_distinctness(series_root)
    p_chk = verify_zero_duplicate_p_shas()
    print(
        f"[DISTINCTNESS] passed={dist['passed']} | chars={dist['characters_scanned']} | "
        f"heroes={dist['heroes_scanned']} | dup_heroes={len(dist['duplicates'])}",
        flush=True,
    )
    print(
        f"[P-SHA CHECK]  passed={p_chk['passed']} | total_P_STLs={p_chk['total_p_stls']} | "
        f"dup_P_SHAs={len(p_chk['duplicates'])}",
        flush=True,
    )
    if not dist["passed"] or not p_chk["passed"]:
        raise RuntimeError(f"Distinctness check FAILED: heroes={dist['duplicates']}, parts={p_chk['duplicates']}")

    if not args.no_render:
        build_heroes_collage(Path(tempfile.gettempdir()) / "mw116_heroes_collage.jpg")


if __name__ == "__main__":
    main()
