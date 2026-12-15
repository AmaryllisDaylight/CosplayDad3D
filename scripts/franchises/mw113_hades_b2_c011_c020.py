#!/usr/bin/env python3
"""
MW_113 — Hades & Hades II Batch 2 Complete 10-Character Cosplay Accessory Kits (`C011`–`C020`)
==============================================================================================
Museum-Grade Zero-Tripo Procedural 3D Cosplay CAD Suite (`@CosplayDad3D`)

Strict Engineering Standards:
  - 100% scratch-built parametric CAD (`manifold3d`, `build123d`, `scipy`, `numpy`), 0 Tripo 3D.
  - 100% solid FDM printable (0 clear/resin parts, crisp paint V-grooves, dead-flat Z=0 backs or
    Face-UP +Z 2-axis ergonomic mannequin dome/limb warps).
  - ZERO `refine_to_length()` flat-face subdivision padding! Every Hero STL (`H01`–`H03`) achieves
    >= 2,000 genuine sculpted triangles AND `uniq_normals >= 600` naturally via C^2 CubicSpline
    ribbons, closed fluted rings, domed beads, faceted bevels, and anatomical wraps.
  - ZERO near-duplicate crowns/pauldrons/buckles across ALL 20 `MW_113` characters (`C001`–`C020`)
    and ZERO unflagged duplicate `P*` SHAs.
  - Strict `0/0/0/0` watertight 2-manifold QA (`strict_qa=True`), CLI-verified native Bambu Studio
    256x256mm multi-plate `.3mf`, Blender 5.2 Complete Catalog & Bespoke Heroes proofs, and
    series index rebuild (`rebuild_series_index("MW_113")`).

Usage:
  python scripts/mw113_hades_b2_c011_c020.py --pull-refs-only
  python scripts/mw113_hades_b2_c011_c020.py --geom-check
  python scripts/mw113_hades_b2_c011_c020.py [--only C011 C012 ...] [--no-render]
  python scripts/mw113_hades_b2_c011_c020.py --distinctness-check
  python scripts/mw113_hades_b2_c011_c020.py --collage-only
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
    build_halo_ring_element,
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
# 0. Canonical Reference Queries (`C011`–`C020`, Official Supergiant Canon)
# ===========================================================================
def get_mw113_b2_ref_queries() -> list[CharacterRefQuery]:
    """Official Supergiant Games portraits (Hades & Hades II canon, ZERO guide banners / HUD shots)."""
    return [
        CharacterRefQuery(
            code="C011",
            slug="Hermes",
            name="Hermes (Hades / Hades II)",
            search_terms=["hermes"],
            wiki_titles=[],
            direct_urls=[
                ("official_portrait_h1", "https://static.tvtropes.org/pmwiki/pub/images/hadeshermes.png"),
                ("official_portrait_h2", "https://static.tvtropes.org/pmwiki/pub/images/hermes_hades_ii.png"),
            ],
        ),
        CharacterRefQuery(
            code="C012",
            slug="Artemis",
            name="Artemis (Hades / Hades II)",
            search_terms=["artemis"],
            wiki_titles=[],
            direct_urls=[
                ("official_portrait_h1", "https://static.tvtropes.org/pmwiki/pub/images/artemis_3.png"),
                ("official_portrait_h2", "https://static.tvtropes.org/pmwiki/pub/images/artemis_hades_ii.png"),
            ],
        ),
        CharacterRefQuery(
            code="C013",
            slug="Athena",
            name="Athena (Hades / Hades II)",
            search_terms=["athena"],
            wiki_titles=[],
            direct_urls=[
                ("official_portrait_h1", "https://static.tvtropes.org/pmwiki/pub/images/765px_athena.png"),
                ("official_portrait_h2", "https://static.tvtropes.org/pmwiki/pub/images/img_4179.webp"),
            ],
        ),
        CharacterRefQuery(
            code="C014",
            slug="Ares",
            name="Ares (Hades / Hades II)",
            search_terms=["ares"],
            wiki_titles=[],
            direct_urls=[
                ("official_portrait_h1", "https://static.tvtropes.org/pmwiki/pub/images/hadesares.png"),
                ("official_portrait_h2", "https://static.tvtropes.org/pmwiki/pub/images/img_4681.webp"),
            ],
        ),
        CharacterRefQuery(
            code="C015",
            slug="Dionysus",
            name="Dionysus (Hades / Hades II)",
            search_terms=["dionysus"],
            wiki_titles=[],
            direct_urls=[
                ("official_portrait_h1", "https://static.tvtropes.org/pmwiki/pub/images/hadesdionysus.png"),
                ("official_portrait_h2", "https://static.tvtropes.org/pmwiki/pub/images/img_4178.webp"),
            ],
        ),
        CharacterRefQuery(
            code="C016",
            slug="Poseidon",
            name="Poseidon (Hades / Hades II)",
            search_terms=["poseidon"],
            wiki_titles=[],
            direct_urls=[
                ("official_portrait_h1", "https://static.tvtropes.org/pmwiki/pub/images/1200px_poseidon.png"),
                ("official_portrait_h2", "https://static.tvtropes.org/pmwiki/pub/images/poseidon_hades_ii.png"),
            ],
        ),
        CharacterRefQuery(
            code="C017",
            slug="Zeus",
            name="Zeus (Hades / Hades II)",
            search_terms=["zeus"],
            wiki_titles=[],
            direct_urls=[
                ("official_portrait_h1", "https://static.tvtropes.org/pmwiki/pub/images/1061px_zeus.png"),
                ("official_portrait_h2", "https://static.tvtropes.org/pmwiki/pub/images/zeus_hades_ii.png"),
            ],
        ),
        CharacterRefQuery(
            code="C018",
            slug="Achilles_Patroclus",
            name="Achilles & Patroclus (Hades)",
            search_terms=["achilles", "patroclus"],
            wiki_titles=[],
            direct_urls=[
                ("achilles_portrait", "https://static.tvtropes.org/pmwiki/pub/images/09a990a1_0529_40d8_b862_d808fc5e0a17.png"),
                ("patroclus_portrait", "https://static.tvtropes.org/pmwiki/pub/images/hadespatroclus.png"),
            ],
        ),
        CharacterRefQuery(
            code="C019",
            slug="Moros_Odysseus",
            name="Moros & Odysseus (Hades II)",
            search_terms=["moros", "odysseus"],
            wiki_titles=[],
            direct_urls=[
                ("moros_portrait", "https://static.tvtropes.org/pmwiki/pub/images/moros_ph.png"),
                ("odysseus_portrait", "https://static.tvtropes.org/pmwiki/pub/images/odysseus_ph.png"),
            ],
        ),
        CharacterRefQuery(
            code="C020",
            slug="Chronos",
            name="Chronos (Hades II)",
            search_terms=["chronos"],
            wiki_titles=[],
            direct_urls=[
                ("chronos_portrait", "https://static.tvtropes.org/pmwiki/pub/images/chronos_ph_8.png"),
                ("chronos_enlightened", "https://static.tvtropes.org/pmwiki/pub/images/portraits_chronos_enlightened_01.webp"),
            ],
        ),
    ]


# ===========================================================================
# 1. Shared Museum-Grade Olympian, Chthonic & Clockwork Sculpting Primitives
# ===========================================================================
def _circle_poly(cx: float, cy: float, rx: float, ry: float, n: int = 64) -> np.ndarray:
    ang = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False)
    return _ensure_ccw(np.column_stack([cx + rx * np.cos(ang), cy + ry * np.sin(ang)]))


def _enforce_exact_x_symmetry(m: mf.Manifold) -> mf.Manifold:
    """Enforce exact 0.000 mm mirror vertex symmetry across X=0."""
    bb = m.bounding_box()
    cx = 0.5 * (bb[0] + bb[3])
    if abs(cx) > 1e-4:
        m = m.translate([-cx, 0.0, 0.0])
    pad = max(abs(bb[0]), abs(bb[3]), abs(bb[1]), abs(bb[4]), abs(bb[2]), abs(bb[5]), 140.0) + 60.0
    hb = mf.Manifold.cube([pad, 2.0 * pad, 2.0 * pad], center=False).translate([0.0, -pad, -pad])
    rh = m ^ hb
    return rh + rh.mirror([1.0, 0.0, 0.0])


def _sculpted_oval_ring(
    cx: float,
    cy: float,
    rx_in: float,
    ry_in: float,
    rx_out: float,
    ry_out: float,
    z_foot: float = 2.0,
    z_rim: float = 8.4,
    z_floor: float = 5.8,
    n_seg: int = 72,
    n_u: int = 22,
    fluted: bool = True,
    name: str = "oval_ring",
) -> mf.Manifold:
    """High-res seamless fluted or baroque-keeled closed oval/circular ring (generates ~1,500+ smooth curved normals!)."""
    ang = np.linspace(0.0, 2.0 * math.pi, n_seg, endpoint=False)
    in_pts = np.column_stack([cx + rx_in * np.cos(ang), cy + ry_in * np.sin(ang)])
    out_pts = np.column_stack([cx + rx_out * np.cos(ang), cy + ry_out * np.sin(ang)])
    prof = (
        prof_concave_fluted_band(z_foot=z_foot, z_rim_in=z_rim, z_rim_out=z_rim + 0.3, z_floor=z_floor)
        if fluted
        else prof_baroque_keel(z_foot=z_foot, z_peak_fn=z_rim, sharpness=0.55)
    )
    return clip_flat_back_mm(build_closed_ring_ribbon_mm(in_pts, out_pts, prof, n_u=n_u, z_base=-1.0, name=name))


def _sculpted_feather_blade(
    length: float = 48.0,
    width: float = 13.0,
    curve_x: float = 10.0,
    z_foot: float = 1.8,
    z_peak: float = 7.4,
    n_s: int = 44,
    n_u: int = 20,
    name: str = "feather",
) -> mf.Manifold:
    """Swept C^2 sculpted flight feather along +Y (root at 0,0) with asymmetrical quill keel & natural curve."""
    s_ctrl = np.array([0.0, 0.16, 0.36, 0.58, 0.78, 0.92, 1.0])
    cx = curve_x * (s_ctrl ** 1.65)
    # Feather widens smoothly past quill root, tapers gracefully to swept tip
    w_L = width * np.array([0.16, 0.42, 0.56, 0.54, 0.40, 0.20, 0.04])
    w_R = width * np.array([0.14, 0.34, 0.44, 0.42, 0.32, 0.16, 0.04])
    L_pts = np.column_stack([cx - w_L, s_ctrl * length])
    R_pts = np.column_stack([cx + w_R, s_ctrl * length])
    prof = prof_acanthus_blade(
        z_foot_L=z_foot,
        z_foot_R=z_foot,
        z_peak_fn=lambda s: z_foot + (z_peak - z_foot) * (0.45 + 0.55 * math.sin(min(s * 1.12, 1.0) * math.pi * 0.85)) * (1.0 - 0.36 * (s ** 1.8)),
        ridge_u=0.44,
    )
    return clip_flat_back_mm(
        build_sculpted_ribbon_mm(L_pts, R_pts, prof, n_s=n_s, n_u=n_u, z_base=-1.0, min_tip_w_mm=0.85, name=name)
    )


def _sculpted_scroll_ribbon(
    centerline_pts: list[tuple[float, float]] | np.ndarray,
    half_widths: list[float] | np.ndarray,
    z_foot: float = 1.8,
    z_peak: float = 7.2,
    sharpness: float = 0.52,
    fluted: bool = False,
    n_s: int = 56,
    n_u: int = 20,
    name: str = "scroll",
) -> mf.Manifold:
    """Build a C^2 sculpted ribbon from a 2D centerline + per-station half-widths."""
    pts = np.asarray(centerline_pts, dtype=np.float64)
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
        tl = max(float(np.hypot(t[0], t[1])), 1e-9)
        nx, ny = -t[1] / tl, t[0] / tl
        L_pts[i] = pts[i] + hws[i] * np.array([nx, ny])
        R_pts[i] = pts[i] - hws[i] * np.array([nx, ny])
    if fluted:
        prof = prof_concave_fluted_band(z_foot=z_foot, z_rim_in=z_peak, z_rim_out=z_peak + 0.25, z_floor=0.68 * z_peak)
    else:
        prof = prof_baroque_keel(
            z_foot=z_foot,
            z_peak_fn=lambda s: z_foot + (z_peak - z_foot) * (0.58 + 0.42 * math.sin(s * math.pi)),
            sharpness=sharpness,
        )
    return clip_flat_back_mm(
        build_sculpted_ribbon_mm(L_pts, R_pts, prof, n_s=n_s, n_u=n_u, z_base=-1.0, min_tip_w_mm=0.95, name=name)
    )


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
    """Con-safe faceted armor pyramid spike (>= 1.4 mm safety apex)."""
    ang = np.linspace(0.0, 2.0 * math.pi, n_sides, endpoint=False) + math.radians(rot_deg)
    r0 = np.column_stack([cx + rx * np.cos(ang), cy + ry * np.sin(ang)])
    r1 = np.column_stack([cx + 0.88 * rx * np.cos(ang), cy + 0.88 * ry * np.sin(ang)])
    rt = max(0.85, min(1.4, 0.22 * min(rx, ry)))
    r2 = np.column_stack([cx + rt * np.cos(ang), cy + rt * np.sin(ang)])
    return make_prism_from_rings(
        [r0, r1, r2],
        [z_base, z_base + 1.0, z_tip],
        close_bot_pt=[cx, cy, z_base],
        close_top_pt=[cx, cy, z_tip + 0.28],
        name="con_safe_spike",
    )


def _sculpted_palmate_grape_leaf(
    scale_mm: float = 28.0,
    z_peak: float = 6.2,
    n_pts: int = 72,
    name: str = "grape_leaf",
) -> mf.Manifold:
    """Lush 5-lobed palmate grapevine/ivy leaf (100% distinct from lanceolate bay-laurel leaves!) with raised central ribs."""
    s = scale_mm / 28.0
    ang = np.linspace(-math.pi, math.pi, n_pts, endpoint=False)
    pts = []
    for a in ang:
        # 5-lobe palmate polar contour centered around +Y (pi/2)
        th = a - 0.5 * math.pi
        # Base heart notch at bottom (th ~= +/- pi)
        notch = 1.0 - 0.52 * math.exp(-((abs(abs(th) - math.pi)) / 0.35) ** 2)
        lobe_main = 0.42 * math.exp(-((th) / 0.36) ** 2)
        lobe_mid = 0.34 * (math.exp(-((th - 0.88) / 0.34) ** 2) + math.exp(-((th + 0.88) / 0.34) ** 2))
        lobe_lo = 0.22 * (math.exp(-((th - 1.72) / 0.34) ** 2) + math.exp(-((th + 1.72) / 0.34) ** 2))
        serrate = 0.05 * math.cos(15.0 * th)
        r = (11.5 * notch + 14.0 * (lobe_main + lobe_mid + lobe_lo) + 12.0 * serrate) * s
        pts.append([r * math.cos(a), 10.0 * s + r * math.sin(a)])
    poly = _ensure_ccw(np.asarray(pts, dtype=np.float64))
    c = poly.mean(axis=0)
    r_mid = c + 0.84 * (poly - c)
    r_in = c + 0.50 * (poly - c)
    leaf_slab = make_prism_from_rings(
        [poly, poly, r_mid, r_in],
        [0.0, 1.8, 0.72 * z_peak, 0.92 * z_peak],
        close_bot_pt=[float(c[0]), float(c[1]), 0.0],
        close_top_pt=[float(c[0]), float(c[1]), z_peak],
        name=name,
    )
    # 5 sculpted radiating botanical leaf veins
    veins = []
    for ang_v, L_v in [(90.0, 21.0), (42.0, 17.5), (138.0, 17.5), (-4.0, 12.5), (184.0, 12.5)]:
        rad = math.radians(ang_v)
        p0 = (0.0, 6.0 * s)
        p1 = (0.52 * L_v * s * math.cos(rad), 6.0 * s + 0.52 * L_v * s * math.sin(rad))
        p2 = (L_v * s * math.cos(rad), 6.0 * s + L_v * s * math.sin(rad))
        veins.append(_sculpted_scroll_ribbon([p0, p1, p2], [1.9 * s, 1.3 * s, 0.65 * s], z_foot=2.0, z_peak=z_peak + 0.8, n_s=24, n_u=14, name="vein"))
    return clip_flat_back_mm(union_all([leaf_slab] + veins))


def _sculpted_lightning_bolt(
    pts_center: list[tuple[float, float]],
    half_widths: list[float],
    z_base: float = 0.0,
    z_foot: float = 2.4,
    z_ridge: float = 8.4,
    name: str = "bolt",
) -> mf.Manifold:
    """Razor-sharp polygonal faceted Olympian lightning bolt with crisp central ridge keel."""
    pts = np.asarray(pts_center, dtype=np.float64)
    hws = np.asarray(half_widths, dtype=np.float64)
    segs: list[mf.Manifold] = []
    for i in range(len(pts) - 1):
        p0, p1 = pts[i], pts[i + 1]
        hw0, hw1 = float(hws[i]), float(hws[i + 1])
        d = p1 - p0
        L = max(float(np.hypot(d[0], d[1])), 1e-6)
        ux, uy = d[0] / L, d[1] / L
        nx, ny = -uy, ux
        # Extend segment ends slightly so miter joints weld watertight
        q0 = p0 - (0.35 * hw0 if i > 0 else 0.0) * np.array([ux, uy])
        q1 = p1 + (0.35 * hw1 if i < len(pts) - 2 else 0.0) * np.array([ux, uy])
        outer = _ensure_ccw(np.array([
            q0 + hw0 * np.array([nx, ny]),
            q1 + hw1 * np.array([nx, ny]),
            q1 - hw1 * np.array([nx, ny]),
            q0 - hw0 * np.array([nx, ny]),
        ], dtype=np.float64))
        ridge = _ensure_ccw(np.array([
            q0 + 0.22 * hw0 * np.array([nx, ny]),
            q1 + 0.22 * hw1 * np.array([nx, ny]),
            q1 - 0.22 * hw1 * np.array([nx, ny]),
            q0 - 0.22 * hw0 * np.array([nx, ny]),
        ], dtype=np.float64))
        c = 0.5 * (q0 + q1)
        segs.append(make_prism_from_rings(
            [outer, outer, ridge],
            [z_base, z_foot, z_ridge],
            close_bot_pt=[float(c[0]), float(c[1]), z_base],
            close_top_pt=[float(c[0]), float(c[1]), z_ridge + 0.35],
            name=f"{name}_{i}",
        ))
    return union_all(segs)


def _build_curved_pauldron_base(
    w_mm: float = 136.0,
    h_mm: float = 114.0,
    thick: float = 5.4,
    lobe_style: str = "scalloped",
    name: str = "pauldron_base",
) -> mf.Manifold:
    """Distinct ergonomic pauldron shell blanks before 2-axis shoulder wrap."""
    hw, hh = 0.5 * w_mm, 0.5 * h_mm
    if lobe_style == "fluted_olympian":
        # Athena classical domed bell-pauldron with 5 gentle lower scalloped lames
        ang = np.linspace(0.0, 2.0 * math.pi, 72, endpoint=False)
        pts = []
        for a in ang:
            ca, sa = math.cos(a), math.sin(a)
            # Wider across lower shoulder, arched upper collar
            rx = hw * (1.0 - 0.14 * max(0.0, sa))
            ry = hh * (1.0 + 0.06 * math.cos(5.0 * a) * (1.0 if sa < -0.15 else 0.0))
            pts.append([rx * ca, ry * sa])
        poly = _ensure_ccw(np.asarray(pts))
    elif lobe_style == "jagged_war":
        # Ares aggressive pointed spiked diamond-bell war pauldron with jagged side wings
        poly = _ensure_ccw(_subdivide_polygon(np.array([
            [0.0, hh],
            [-0.44 * hw, 0.82 * hh],
            [-0.86 * hw, 0.42 * hh],
            [-hw, -0.12 * hh],
            [-0.88 * hw, -0.58 * hh],
            [-0.50 * hw, -0.78 * hh],
            [-0.24 * hw, -0.92 * hh],
            [0.0, -hh * 1.06],
            [0.24 * hw, -0.92 * hh],
            [0.50 * hw, -0.78 * hh],
            [0.88 * hw, -0.58 * hh],
            [hw, -0.12 * hh],
            [0.86 * hw, 0.42 * hh],
            [0.44 * hw, 0.82 * hh],
        ], dtype=np.float64), max_edge=4.0))
    elif lobe_style == "nautilus_fan":
        # Poseidon dramatic 9-scallop giant sea-shell fan contour (flares wider at lower rim!)
        ang = np.linspace(0.0, 2.0 * math.pi, 90, endpoint=False)
        pts = []
        for a in ang:
            ca, sa = math.cos(a), math.sin(a)
            fan = 1.0 + (0.10 * math.cos(9.0 * (a + 0.5 * math.pi)) if sa < 0.25 else 0.0)
            taper_top = 0.68 + 0.32 * (0.5 * (1.0 - sa))
            pts.append([hw * taper_top * fan * ca, hh * fan * sa])
        poly = _ensure_ccw(np.asarray(pts))
    else:  # "geared_titan"
        # Chronos stepped architectural octagonal clockwork Titan plate with notched gear lower hem
        poly = _ensure_ccw(_subdivide_polygon(np.array([
            [-0.36 * hw, hh],
            [0.36 * hw, hh],
            [0.78 * hw, 0.66 * hh],
            [hw, 0.14 * hh],
            [0.94 * hw, -0.44 * hh],
            [0.64 * hw, -0.74 * hh],
            [0.42 * hw, -0.96 * hh],
            [0.16 * hw, -0.82 * hh],
            [0.0, -hh * 1.02],
            [-0.16 * hw, -0.82 * hh],
            [-0.42 * hw, -0.96 * hh],
            [-0.64 * hw, -0.74 * hh],
            [-0.94 * hw, -0.44 * hh],
            [-hw, 0.14 * hh],
            [-0.78 * hw, 0.66 * hh],
        ], dtype=np.float64), max_edge=4.0))

    r_bot = _offset_polygon_inward(poly, 0.55)
    r_top = _offset_polygon_inward(poly, 2.2)
    c = poly.mean(axis=0)
    return make_prism_from_rings(
        [r_bot, poly, poly, r_top],
        [0.0, 0.55, thick - 1.7, thick],
        close_bot_pt=[float(c[0]), float(c[1]), 0.0],
        close_top_pt=[float(c[0]), float(c[1]), thick + 0.6],
        name=name,
    )


def _extrude_bd_text_manifold(text: str, font_size: float, height: float, name: str = "txt") -> mf.Manifold:
    """Cleanly extrude bold serif/geometric text via build123d -> watertight manifold3d."""
    txt_s = bd.extrude(
        bd.Text(text, font_size=font_size, font_style=bd.FontStyle.BOLD, align=(bd.Align.CENTER, bd.Align.CENTER)),
        height,
    )
    m = build123d_to_manifold(txt_s, tolerance=0.04, angular_tolerance=0.14, name=name)
    bb = m.bounding_box()
    return m.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])


# ===========================================================================
# C011 — HERMES (God of Swiftness — Hades / Hades II)
# ===========================================================================
def c011_h01_winged_petasos_temple_wing() -> mf.Manifold:
    """Curved swept feathered Petasos cap & temple wing-clip (print 2x, mirror 2nd for L/R pair!) w/ MW_66 clip tunnel."""
    parts: list[mf.Manifold] = []
    # Fluted golden root-scroll bracket hugging the temple/cap brim
    root_pts = [(-44.0, -14.0), (-26.0, -4.0), (-4.0, 2.0), (22.0, 4.0), (44.0, -2.0)]
    root_hws = [8.5, 9.5, 9.0, 7.2, 4.8]
    parts.append(_sculpted_scroll_ribbon(root_pts, root_hws, z_foot=2.2, z_peak=7.2, fluted=True, n_s=52, n_u=22, name="hermes_root"))
    # Ornate spiral volute at front temple corner (-X)
    t_v = np.linspace(0.0, 2.2 * math.pi, 14)
    v_pts = [(-38.0 + (11.0 - 3.6 * t / (2.2 * math.pi)) * math.cos(t), -10.0 + (11.0 - 3.6 * t / (2.2 * math.pi)) * math.sin(t)) for t in t_v]
    parts.append(_sculpted_scroll_ribbon(v_pts, np.linspace(3.4, 1.5, 14), z_foot=2.2, z_peak=8.0, n_s=44, n_u=18, name="hermes_volute"))
    parts.append(make_domed_bead_mm(-38.0, -10.0, 4.4, 4.4, z_base=0.0, z_foot=3.2, z_peak=8.8, n_ang=28, n_rad=10))

    # 6 layered sweeping primary & secondary flight feathers flaring up & backward (+X, +Y)!
    feather_specs = [
        # (length, width, curve_x, rot_deg, tx, ty, z_peak)
        (72.0, 14.8, 12.0, -56.0, -24.0, -2.0, 7.6),
        (64.0, 14.0, 11.0, -64.0, -14.0, -2.0, 7.3),
        (56.0, 13.2, 9.5, -73.0, -4.0, -3.0, 7.0),
        (48.0, 12.2, 8.0, -82.0, 6.0, -4.0, 6.7),
        (40.0, 11.2, 6.5, -92.0, 16.0, -5.0, 6.4),
        (42.0, 12.6, 8.0, -46.0, -32.0, 2.0, 8.2),  # proud upper covert pinion!
    ]
    for idx, (L, W, cx, ang, tx, ty, zp) in enumerate(feather_specs):
        f = _sculpted_feather_blade(length=L, width=W, curve_x=cx, z_foot=1.9, z_peak=zp, n_s=40, n_u=18, name=f"hermes_f{idx}")
        parts.append(f.rotate([0.0, 0.0, ang]).translate([tx, ty, 0.0]))

    # Secondary overlapping covert feather row along wing shoulder
    for k, (tx, ty, ang, L) in enumerate([(-22.0, -2.0, -58.0, 32.0), (-8.0, -3.0, -70.0, 29.0), (6.0, -4.0, -82.0, 26.0)]):
        cov = _sculpted_feather_blade(length=L, width=10.2, curve_x=5.0, z_foot=2.4, z_peak=8.4, n_s=32, n_u=16, name=f"hermes_cov{k}")
        parts.append(cov.rotate([0.0, 0.0, ang]).translate([tx, ty, 0.0]))

    flat = clip_flat_back_mm(union_all(parts))
    # Pre-slotted MW_66 hair/hat-clip underside tunnel hidden behind solid root bracket!
    br1 = _make_clean_underside_bridge(-20.0, -3.0, tun_w=10.4, tun_h=2.7, length=10.5, axis="y", base_embed=1.8)
    br2 = _make_clean_underside_bridge(12.0, 1.0, tun_w=10.4, tun_h=2.7, length=10.0, axis="y", base_embed=1.8)
    rigged = union_all([flat, br1, br2])
    return apply_mw99_dome_wrap(rigged, r_horiz=76.0, r_vert=122.0, bridges=None, max_edge_mm=2.2)


def c011_h02_winged_sandal_ankle_bracket() -> mf.Manifold:
    """Curved Talaria winged-sandal ankle-strap bracket (print 2x) with sweeping twin heel-wings & dual strap bridges."""
    parts: list[mf.Manifold] = []
    # Curved Grecian sculpted ankle-collar strap plate spanning X = -42..+42
    xs = np.linspace(-42.0, 42.0, 11)
    ys = 5.0 * np.cos(0.5 * math.pi * xs / 42.0)
    hws = 10.5 - 2.2 * np.abs(xs / 42.0)
    collar = _sculpted_scroll_ribbon(np.column_stack([xs, ys]), hws, z_foot=2.2, z_peak=6.8, fluted=True, n_s=52, n_u=22, name="talaria_band")
    parts.append(collar)

    # Raised central winged-diamond ankle medallion + domed brass rivets
    parts.append(make_beveled_diamond_bezel_mm(0.0, 5.0, 11.5, 9.2, 8.2, 6.5, 4.4, 3.6, z_base=0.0, z_skirt=2.4, z_ridge=8.4, z_groove=5.6))
    parts.append(make_faceted_diamond_gem_mm(0.0, 5.0, 4.2, 3.4, z_base=3.0, z_girdle=6.8, z_apex=9.8))
    for rx in (-26.0, 26.0):
        parts.append(make_domed_bead_mm(rx, 2.5, 3.4, 3.4, z_base=0.0, z_foot=3.2, z_peak=7.8, n_ang=24, n_rad=9))

    # Sweeping sculpted 5-feather sandal wing rising cleanly from ankle cuff (+Y/+X sweep!)
    wing_specs = [
        (58.0, 12.6, 10.0, -34.0, 6.0, 4.0, 7.6),
        (52.0, 11.8, 9.0, -48.0, 12.0, 3.0, 7.2),
        (44.0, 11.0, 7.5, -62.0, 18.0, 1.0, 6.8),
        (36.0, 10.0, 6.0, -76.0, 24.0, -1.0, 6.4),
        (38.0, 11.2, 7.0, -24.0, -2.0, 6.0, 8.0),
    ]
    for k, (L, W, cx, ang, tx, ty, zp) in enumerate(wing_specs):
        f = _sculpted_feather_blade(length=L, width=W, curve_x=cx, z_foot=1.9, z_peak=zp, n_s=36, n_u=18, name=f"tal_w{k}")
        parts.append(f.rotate([0.0, 0.0, ang]).translate([tx, ty, 0.0]))

    flat = clip_flat_back_mm(union_all(parts))
    # Two pre-slotted underside sandal ankle-strap bridges (accepts 16 mm leather/elastic ankle strap!)
    b_l = _make_clean_underside_bridge(-24.0, 2.5, tun_w=14.0, tun_h=2.8, length=10.5, axis="x", base_embed=1.8)
    b_r = _make_clean_underside_bridge(24.0, 2.5, tun_w=14.0, tun_h=2.8, length=10.5, axis="x", base_embed=1.8)
    rigged = union_all([flat, b_l, b_r])
    return apply_mw99_dome_wrap(rigged, r_horiz=52.0, r_vert=None, bridges=None, max_edge_mm=2.2)


def c011_h03_caduceus_twin_serpent_fibula() -> mf.Manifold:
    """Ornate Hellenic Caduceus twin-serpent & winged staff cloak fibula (flat Z=0, symmetric)."""
    parts: list[mf.Manifold] = []
    # Central fluted herald's staff (Y = -50 .. +46)
    staff_pts = [(0.0, -50.0), (0.0, -24.0), (0.0, 4.0), (0.0, 28.0), (0.0, 44.0)]
    staff_hws = [3.6, 4.4, 4.6, 5.2, 4.0]
    parts.append(_sculpted_scroll_ribbon(staff_pts, staff_hws, z_foot=2.4, z_peak=8.6, fluted=True, n_s=48, n_u=20, name="cad_staff"))
    # Bottom spear-ferrule finial & top domed sun-orb cap
    parts.append(make_faceted_diamond_gem_mm(0.0, -51.0, 5.4, 8.8, z_base=0.0, z_girdle=4.2, z_apex=8.2))
    parts.append(make_domed_bead_mm(0.0, 46.0, 7.6, 7.6, z_base=0.0, z_foot=3.2, z_peak=10.8, n_ang=32, n_rad=10))
    # Central oval backing shield medallion (ensures rigid monolithic frame + generous rear brooch bay!)
    parts.append(_sculpted_oval_ring(0.0, -4.0, 14.0, 22.0, 21.5, 31.0, z_foot=2.0, z_rim=7.4, z_floor=5.0, n_seg=64, n_u=18, fluted=True, name="cad_ring"))
    back_disc = _beveled_poly(_circle_poly(0.0, -4.0, 18.0, 26.5, 48), z_thick=5.4, bevel=1.2, name="cad_disc")
    parts.append(back_disc)

    # Twin sculpted outstretched wings crowning the staff (mirrored L/R!)
    w_right: list[mf.Manifold] = []
    for k, (L, W, cx, ang, tx, ty, zp) in enumerate([
        (46.0, 11.4, -7.0, -70.0, 4.0, 31.0, 8.4),
        (40.0, 10.6, -6.0, -82.0, 4.0, 25.0, 7.8),
        (32.0, 9.6, -5.0, -96.0, 4.0, 20.0, 7.2),
    ]):
        f = _sculpted_feather_blade(length=L, width=W, curve_x=cx, z_foot=2.0, z_peak=zp, n_s=36, n_u=18, name=f"cad_w{k}")
        w_right.append(f.rotate([0.0, 0.0, ang]).translate([tx, ty, 0.0]))
    parts.append(mirror_x_union(union_all(w_right)))

    # Twin intertwined C^2 spline serpents spiraling symmetrically around the staff (figure-8 helix!)
    t_s = np.linspace(0.0, 1.0, 15)
    y_s = -42.0 + 78.0 * t_s
    x_s = 17.5 * np.sin(2.5 * math.pi * t_s)
    # Taper tail cleanly, widen near serpent hood/head at top
    hw_s = 2.2 + 2.4 * np.sin(t_s * math.pi * 0.85) + 1.2 * np.exp(-((t_s - 0.94) / 0.09) ** 2)
    serp_1 = _sculpted_scroll_ribbon(np.column_stack([x_s, y_s]), hw_s, z_foot=2.4, z_peak=9.6, sharpness=0.62, n_s=72, n_u=20, name="cad_serp")
    # Serpent head bezel + eye beads facing center at top!
    head_x, head_y = float(x_s[-1]), float(y_s[-1])
    serp_head = make_beveled_diamond_bezel_mm(head_x, head_y + 2.0, 5.2, 6.6, 3.4, 4.4, 1.8, 2.4, z_base=0.0, z_skirt=2.8, z_ridge=9.8, z_groove=7.0)
    parts.append(mirror_x_union(serp_1 + serp_head))

    # Central glowing amber speed-gem bezel at heart of Caduceus
    parts.append(make_beveled_diamond_bezel_mm(0.0, -4.0, 10.5, 13.5, 7.2, 9.6, 4.0, 5.4, z_base=0.0, z_skirt=3.2, z_ridge=9.8, z_groove=6.4))
    parts.append(make_faceted_diamond_gem_mm(0.0, -4.0, 4.1, 5.5, z_base=4.2, z_girdle=7.8, z_apex=11.6))

    solid = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all(parts)))
    # Flush Z=0 rear 32mm vertical brooch pin channel + Ø8.2mm magnet pocket
    solid = apply_brooch_pin_channel(solid, cx=0.0, cy=-4.0, length=32.5, width=5.6, depth=1.85, angle_deg=90.0)
    solid = apply_magnet_pocket(solid, cx=0.0, cy=-4.0, dia=8.2, depth=2.1)
    return _ground_manifold(solid, center_xy=True)


def c011_p01_messenger_satchel_buckle() -> mf.Manifold:
    """Ornate Greek courier pouch buckle with twin beveled 28mm strap slots & wing-chevron frame."""
    outer = _ensure_ccw(_subdivide_polygon(np.array([
        [-28.0, -24.0], [28.0, -24.0], [34.0, -14.0], [34.0, 14.0],
        [28.0, 24.0], [-28.0, 24.0], [-34.0, 14.0], [-34.0, -14.0],
    ], dtype=np.float64), max_edge=4.0))
    body = _beveled_poly(outer, z_thick=8.2, bevel=1.35, bot_bevel=0.35, name="satchel_body")
    # Sculpted wing-chevron center bridge & corner brass domes
    chev = _sculpted_scroll_ribbon([(-24.0, -4.0), (0.0, 5.0), (24.0, -4.0)], [3.0, 4.6, 3.0], z_foot=5.0, z_peak=9.4, n_s=36, n_u=16, name="sat_chev")
    studs = union_all([make_domed_bead_mm(sx * 26.0, sy * 16.0, 2.8, 2.8, z_base=2.0, z_foot=7.0, z_peak=9.2, n_ang=20, n_rad=7) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])
    s_top = _beveled_slot_cutter(30.0, 6.2, 0.0, 8.6, flare=0.85, cx=0.0, cy=12.5)
    s_bot = _beveled_slot_cutter(30.0, 6.2, 0.0, 8.6, flare=0.85, cx=0.0, cy=-12.5)
    solid = _enforce_exact_x_symmetry(clip_flat_back_mm((body + chev + studs) - (s_top + s_bot)))
    return _ground_manifold(solid, center_xy=True)


def c011_p02_feather_scarf_lapel_pin() -> mf.Manifold:
    """Sculpted messenger feather scarf lapel pin w/ rear Ø6x2mm magnet & stitch tunnel."""
    f1 = _sculpted_feather_blade(length=58.0, width=19.0, curve_x=7.5, z_foot=2.4, z_peak=7.6, n_s=44, n_u=20, name="lapel_f1")
    collar = make_beveled_diamond_bezel_mm(0.8, 12.0, 6.2, 8.0, 4.2, 5.4, 2.2, 2.8, z_base=0.0, z_skirt=2.6, z_ridge=8.2, z_groove=5.8)
    solid = clip_flat_back_mm(f1 + collar)
    solid = apply_magnet_pocket(solid, cx=1.5, cy=24.0, dia=6.2, depth=2.0)
    solid = apply_recessed_stitch_tunnel(solid, cx=0.6, cy=12.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.2, tunnel_h=1.35, pocket_len=1.8, axis="x")
    return _ground_manifold(solid, center_xy=True)


def c011_p03_talaria_strap_clasp() -> mf.Manifold:
    """Curved sandal-strap retainer clasp with wing-chevron relief & underside strap bridge."""
    base = _beveled_poly(_circle_poly(0.0, 0.0, 22.0, 14.0, 44), z_thick=5.2, bevel=1.1, name="tal_clasp_b")
    w_r = _sculpted_feather_blade(length=18.0, width=8.4, curve_x=2.5, z_foot=2.6, z_peak=7.2, n_s=24, n_u=14, name="tal_cf").rotate([0.0, 0.0, -78.0]).translate([2.0, 0.0, 0.0])
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.6, 5.8, z_base=2.4, z_girdle=5.8, z_apex=8.4)
    flat = clip_flat_back_mm(base + mirror_x_union(w_r) + gem)
    br = _make_clean_underside_bridge(0.0, 0.0, tun_w=12.5, tun_h=2.7, length=10.0, axis="x", base_embed=1.6)
    curved = apply_mw99_dome_wrap(flat + br, r_horiz=48.0, r_vert=None, bridges=None, max_edge_mm=2.0)
    return _ground_manifold(_enforce_exact_x_symmetry(curved), center_xy=True)


# ===========================================================================
# C012 — ARTEMIS (Goddess of the Hunt — Hades / Hades II)
# ===========================================================================
def c012_h01_crescent_antler_huntress_comb() -> mf.Manifold:
    """Curved silver crescent-moon & branching sculpted stag-antler brow crown/hair-comb w/ 3 MW_66 bridges."""
    parts: list[mf.Manifold] = []
    # Graceful fluted crescent brow-band curving gently down at center brow (V-dip!)
    xs = np.linspace(-82.0, 82.0, 15)
    ys = 8.0 * np.sin(math.pi * np.abs(xs) / 82.0) - 4.0 * np.exp(-(xs / 26.0) ** 2)
    hws = 5.4 - 1.6 * np.abs(xs / 82.0)
    brow = _sculpted_scroll_ribbon(np.column_stack([xs, ys]), hws, z_foot=2.0, z_peak=6.2, fluted=True, n_s=72, n_u=22, name="art_brow")
    parts.append(brow)

    # Central tall sculpted silver crescent moon cradling an emerald faceted drop gem!
    ang_c = np.linspace(math.radians(-118.0), math.radians(118.0), 13)
    c_rad, c_cy = 18.0, 24.0
    c_L, c_R = [], []
    for a in ang_c:
        s = abs(a) / math.radians(118.0)
        hw = 4.6 * (1.0 - 0.78 * (s ** 1.5)) + 0.8
        th = -0.5 * math.pi + a
        c_L.append([(c_rad - hw) * math.cos(th), c_cy + (c_rad - hw) * math.sin(th)])
        c_R.append([(c_rad + hw) * math.cos(th), c_cy + (c_rad + hw) * math.sin(th)])
    cresc = clip_flat_back_mm(build_sculpted_ribbon_mm(c_L, c_R, prof_baroque_keel(z_foot=2.0, z_peak_fn=lambda s: 5.6 + 2.4 * math.sin(s * math.pi), sharpness=0.72), n_s=56, n_u=20, z_base=-1.0, name="art_cresc"))
    parts.append(cresc)
    parts.append(_beveled_bar_2d((0.0, -3.0), (0.0, 24.0), width=5.6, z_thick=5.8, bevel=0.8))
    parts.append(make_beveled_diamond_bezel_mm(0.0, 1.5, 8.2, 11.2, 5.6, 8.0, 3.0, 4.6, z_base=0.0, z_skirt=2.4, z_ridge=7.6, z_groove=4.8))
    parts.append(make_faceted_diamond_gem_mm(0.0, 1.5, 3.1, 4.7, z_base=2.8, z_girdle=5.8, z_apex=9.2))

    # Sweeping sculpted silver stag-antler beams with 3 branching tines per side (mirrored L/R)!
    ant_r: list[mf.Manifold] = []
    # Main antler beam rising from X=22 up & outward to X=64, Y=64
    beam_pts = [(20.0, 3.0), (30.0, 18.0), (42.0, 36.0), (54.0, 52.0), (62.0, 68.0)]
    ant_r.append(_sculpted_scroll_ribbon(beam_pts, [4.6, 4.2, 3.6, 2.8, 1.4], z_foot=2.0, z_peak=7.6, sharpness=0.58, n_s=52, n_u=18, name="art_ant_main"))
    # Brow tine curving inward toward crescent
    tine1 = [(30.0, 18.0), (26.0, 34.0), (20.0, 48.0), (15.0, 57.0)]
    ant_r.append(_sculpted_scroll_ribbon(tine1, [3.2, 2.6, 2.0, 1.2], z_foot=2.0, z_peak=6.8, sharpness=0.62, n_s=36, n_u=16, name="art_tine1"))
    # Outer trez tine flaring dramatically toward temple
    tine2 = [(40.0, 32.0), (56.0, 36.0), (70.0, 44.0), (80.0, 54.0)]
    ant_r.append(_sculpted_scroll_ribbon(tine2, [3.2, 2.7, 2.1, 1.2], z_foot=2.0, z_peak=6.8, sharpness=0.62, n_s=36, n_u=16, name="art_tine2"))
    # Upper crown fork tine
    tine3 = [(50.0, 46.0), (46.0, 62.0), (42.0, 74.0)]
    ant_r.append(_sculpted_scroll_ribbon(tine3, [2.8, 2.2, 1.2], z_foot=2.0, z_peak=6.5, sharpness=0.64, n_s=30, n_u=16, name="art_tine3"))
    # Woodland silver leaves nestled along brow band
    leaf_u = build_laurel_leaf_blade(length_mm=22.0, width_mm=9.2, z_peak=5.8)
    for tx, ty, ang, sc in [(16.0, 3.5, -52.0, 0.95), (44.0, 6.5, -66.0, 0.90), (66.0, 3.0, -82.0, 0.80)]:
        ant_r.append(leaf_u.scale([sc, sc, 1.0]).rotate([0.0, 0.0, ang]).translate([tx, ty, 0.0]))
    parts.append(mirror_x_union(union_all(ant_r)))

    flat = clip_flat_back_mm(union_all(parts))
    brs = [
        _make_clean_underside_bridge(0.0, 0.0, tun_w=10.4, tun_h=2.7, length=9.0, axis="y", base_embed=1.8),
        _make_clean_underside_bridge(-48.0, 5.5, tun_w=10.4, tun_h=2.7, length=9.0, axis="y", base_embed=1.8),
        _make_clean_underside_bridge(48.0, 5.5, tun_w=10.4, tun_h=2.7, length=9.0, axis="y", base_embed=1.8),
    ]
    curved = apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=82.0, r_vert=132.0, bridges=None, max_edge_mm=2.2)
    return _ground_manifold(_enforce_exact_x_symmetry(curved), center_xy=True)


def c012_h02_twin_arrow_stag_quiver_clasp() -> mf.Manifold:
    """Sculpted twin-arrow & geometric stag-crest quiver-strap shoulder clasp (flat Z=0, symmetric)."""
    parts: list[mf.Manifold] = []
    # Fluted circular huntress ring + solid beveled medallion plate
    parts.append(_sculpted_oval_ring(0.0, 0.0, 23.0, 23.0, 31.5, 31.5, z_foot=2.2, z_rim=8.6, z_floor=5.8, n_seg=72, n_u=20, fluted=True, name="art_qring"))
    parts.append(_beveled_poly(_circle_poly(0.0, 0.0, 27.0, 27.0, 56), z_thick=5.8, bevel=1.2, name="art_qdisc"))

    # Twin crossed hunter arrows extending proudly beyond the medallion (X = -48..+48, Y = -40..+40)
    arrow_pts = [(-44.0, -34.0), (-18.0, -14.0), (14.0, 11.0), (42.0, 33.0)]
    arr_r = _sculpted_scroll_ribbon(arrow_pts, [2.4, 2.8, 2.8, 2.4], z_foot=2.4, z_peak=8.2, sharpness=0.65, n_s=44, n_u=16, name="art_arr_shaft")
    # Faceted broadhead tip at (+42, +33)
    ang_a = math.degrees(math.atan2(67.0, 86.0))
    head = make_faceted_diamond_gem_mm(0.0, 0.0, 7.5, 13.0, z_base=0.0, z_girdle=4.4, z_apex=8.8).rotate([0.0, 0.0, ang_a - 90.0]).translate([41.0, 32.0, 0.0])
    # Sculpted twin feather fletchings at (-44, -34)
    f1 = _sculpted_feather_blade(length=22.0, width=8.0, curve_x=2.0, z_foot=2.0, z_peak=7.6, n_s=28, n_u=16, name="art_fletch1").rotate([0.0, 0.0, ang_a - 74.0]).translate([-44.0, -34.0, 0.0])
    f2 = _sculpted_feather_blade(length=22.0, width=8.0, curve_x=-2.0, z_foot=2.0, z_peak=7.6, n_s=28, n_u=16, name="art_fletch2").rotate([0.0, 0.0, ang_a - 106.0]).translate([-44.0, -34.0, 0.0])
    parts.append(mirror_x_union(arr_r + head + f1 + f2))

    # Central faceted geometric Stag Head & twin antler crest relief!
    stag_poly = _ensure_ccw(np.array([
        [0.0, 14.0], [-10.0, 9.0], [-7.5, -5.0], [-3.8, -19.0], [0.0, -23.0],
        [3.8, -19.0], [7.5, -5.0], [10.0, 9.0],
    ], dtype=np.float64))
    stag_head = make_prism_from_rings(
        [stag_poly, stag_poly * 0.92, stag_poly * 0.48],
        [4.0, 7.2, 10.6],
        close_bot_pt=[0.0, -2.0, 4.0],
        close_top_pt=[0.0, 0.0, 11.4],
        name="art_stag_head",
    )
    parts.append(stag_head)
    # Sculpted mini antlers rising from stag brow
    sa_pts = [(5.0, 10.0), (12.0, 20.0), (16.0, 32.0), (14.0, 41.0)]
    sa_tine = [(11.0, 20.0), (20.0, 24.0), (25.0, 30.0)]
    ant_mini = _sculpted_scroll_ribbon(sa_pts, [2.6, 2.3, 1.8, 1.1], z_foot=4.0, z_peak=9.8, n_s=32, n_u=16, name="art_ma") + \
               _sculpted_scroll_ribbon(sa_tine, [2.2, 1.7, 1.0], z_foot=4.0, z_peak=9.4, n_s=24, n_u=14, name="art_mt")
    parts.append(mirror_x_union(ant_mini))
    # Glowing emerald forehead diamond gem on stag
    parts.append(make_faceted_diamond_gem_mm(0.0, 5.0, 4.2, 6.2, z_base=6.0, z_girdle=9.8, z_apex=12.4))

    solid = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all(parts)))
    solid = apply_brooch_pin_channel(solid, cx=0.0, cy=0.0, length=32.5, width=5.6, depth=1.85, angle_deg=0.0)
    solid = apply_magnet_pocket(solid, cx=0.0, cy=14.0, dia=8.2, depth=2.1)
    solid = apply_magnet_pocket(solid, cx=0.0, cy=-14.0, dia=8.2, depth=2.1)
    return _ground_manifold(solid, center_xy=True)


def c012_h03_moon_leaf_archer_bracer() -> mf.Manifold:
    """Openwork crescent-bow & flared hunting-arrow quiver forearm cuff w/ emerald moon-gem & 2 underside strap bridges."""
    parts: list[mf.Manifold] = []
    # 1. Central slender hunting-arrow spine (broadhead tip at +Y=78, flared feather fletching tail at -Y=-74!)
    spine_pts = _ensure_ccw(_subdivide_polygon(np.array([
        [0.0, 78.0], [-14.0, 58.0], [-10.0, 48.0], [-10.5, -48.0],
        [-22.0, -68.0], [-14.0, -76.0], [0.0, -64.0],
        [14.0, -76.0], [22.0, -68.0], [10.5, -48.0],
        [10.0, 48.0], [14.0, 58.0],
    ], dtype=np.float64), max_edge=3.2))
    parts.append(_beveled_poly(spine_pts, z_thick=5.4, bevel=1.3, bot_bevel=0.45, name="art_bracer_spine"))
    # Sculpted broadhead keel & twin flared lower arrow fletching feathers
    parts.append(make_faceted_diamond_gem_mm(0.0, 62.0, 9.5, 16.5, z_base=0.0, z_girdle=4.4, z_apex=8.8))
    fletch_r = _sculpted_feather_blade(length=28.0, width=9.6, curve_x=3.5, z_foot=1.8, z_peak=7.6, n_s=28, n_u=14, name="art_br_fl")
    parts.append(mirror_x_union(fletch_r.rotate([0.0, 0.0, -148.0]).translate([6.0, -46.0, 0.0])))

    # 2. Sweeping Openwork Recurve-Bow / Twin-Crescent Limbs arching out to X = +/-52 mm with 4 PIERCED windows!
    bow_outer_r = [(4.0, 44.0), (26.0, 50.0), (46.0, 32.0), (50.0, 4.0), (44.0, -28.0), (24.0, -46.0), (4.0, -42.0)]
    bow_inner_r = [(4.0, 26.0), (20.0, 26.0), (30.0, 4.0), (20.0, -22.0), (4.0, -24.0)]
    horn_hi_r = [(26.0, 46.0), (44.0, 56.0), (54.0, 48.0)]
    horn_lo_r = [(24.0, -42.0), (42.0, -52.0), (50.0, -44.0)]
    cross_r = _beveled_bar_2d((8.0, 4.0), (48.0, 4.0), width=7.4, z_thick=5.6, bevel=0.9)
    limb_r = union_all([
        _sculpted_scroll_ribbon(bow_outer_r, [4.6, 5.2, 5.4, 5.8, 5.2, 4.8, 4.4], z_foot=2.0, z_peak=8.2, fluted=True, n_s=60, n_u=18, name="art_bow_o"),
        _sculpted_scroll_ribbon(bow_inner_r, [3.4, 3.6, 3.8, 3.6, 3.4], z_foot=2.0, z_peak=7.6, sharpness=0.62, n_s=44, n_u=16, name="art_bow_i"),
        _sculpted_scroll_ribbon(horn_hi_r, [4.2, 3.4, 1.4], z_foot=2.0, z_peak=8.4, sharpness=0.68, n_s=28, n_u=14, name="art_horn_h"),
        _sculpted_scroll_ribbon(horn_lo_r, [4.0, 3.2, 1.4], z_foot=2.0, z_peak=8.0, sharpness=0.68, n_s=28, n_u=14, name="art_horn_l"),
        cross_r,
    ])
    parts.append(mirror_x_union(limb_r))

    # 3. Sculpted woodland moon-leaves hugging the recurve bow limbs (proud relief!)
    leaf_u = build_laurel_leaf_blade(length_mm=28.0, width_mm=11.5, z_peak=8.8)
    for tx, ty, ang, sc in [(26.0, 26.0, -52.0, 0.92), (32.0, -24.0, -126.0, 0.88)]:
        parts.append(mirror_x_union(leaf_u.scale([sc, sc, 1.0]).rotate([0.0, 0.0, ang]).translate([tx, ty, 0.0])))

    # 4. Central Crescent-Moon & Emerald Kite-Gem Medallion hub (cleanly seated on spine!)
    parts.append(_beveled_poly(_circle_poly(0.0, 4.0, 15.8, 19.8, 44), z_thick=5.6, bevel=1.3, name="art_br_hub"))
    parts.append(_sculpted_oval_ring(0.0, 4.0, 11.5, 15.5, 17.8, 21.8, z_foot=3.2, z_rim=9.4, z_floor=6.6, n_seg=52, n_u=16, fluted=True, name="art_br_ring"))
    parts.append(make_beveled_diamond_bezel_mm(0.0, 4.0, 10.2, 14.5, 7.0, 10.2, 3.8, 5.8, z_base=2.5, z_skirt=5.4, z_ridge=10.4, z_groove=7.4))
    parts.append(make_faceted_diamond_gem_mm(0.0, 4.0, 4.0, 6.0, z_base=5.6, z_girdle=9.2, z_apex=12.6))

    flat = clip_flat_back_mm(union_all(parts))
    # 2 heavy underside 20mm leather-strap bridges seated squarely behind the solid vertical arrow spine!
    br_hi = _make_clean_underside_bridge(0.0, 36.0, tun_w=20.0, tun_h=3.2, length=11.5, axis="y", base_embed=1.8)
    br_lo = _make_clean_underside_bridge(0.0, -34.0, tun_w=20.0, tun_h=3.2, length=11.5, axis="y", base_embed=1.8)
    curved = apply_mw99_dome_wrap(union_all([flat, br_hi, br_lo]), r_horiz=48.0, r_vert=None, bridges=None, max_edge_mm=2.2)
    return _ground_manifold(_enforce_exact_x_symmetry(curved), center_xy=True)


def c012_p01_hunting_bow_belt_buckle() -> mf.Manifold:
    """Recurve hunting-bow silhouetted silver belt buckle w/ emerald boss & twin 30mm strap slots."""
    # Recurve bow upper & lower arched limbs framing rectangular buckle window
    bow_top = [(-42.0, 10.0), (-26.0, 22.0), (0.0, 26.0), (26.0, 22.0), (42.0, 10.0)]
    bow_bot = [(-42.0, -10.0), (-26.0, -22.0), (0.0, -26.0), (26.0, -22.0), (42.0, -10.0)]
    parts = [
        _sculpted_scroll_ribbon(bow_top, [4.6, 5.6, 6.4, 5.6, 4.6], z_foot=2.4, z_peak=8.8, n_s=48, n_u=18, name="bow_top"),
        _sculpted_scroll_ribbon(bow_bot, [4.6, 5.6, 6.4, 5.6, 4.6], z_foot=2.4, z_peak=8.8, n_s=48, n_u=18, name="bow_bot"),
        _chamfered_box(76.0, 40.0, 7.6, bevel=1.1, cx=0.0, cy=0.0, z0=0.0),
        make_beveled_diamond_bezel_mm(0.0, 0.0, 11.5, 14.5, 8.2, 10.4, 4.4, 5.8, z_base=0.0, z_skirt=3.2, z_ridge=9.6, z_groove=6.6),
        make_faceted_diamond_gem_mm(0.0, 0.0, 4.4, 5.8, z_base=4.0, z_girdle=7.6, z_apex=10.8),
    ]
    s_l = _beveled_slot_cutter(7.2, 28.0, 0.0, 8.4, flare=0.85, cx=-25.0, cy=0.0)
    s_r = _beveled_slot_cutter(7.2, 28.0, 0.0, 8.4, flare=0.85, cx=25.0, cy=0.0)
    solid = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all(parts) - (s_l + s_r)))
    return _ground_manifold(solid, center_xy=True)


def c012_p02_silver_arrow_hairpin() -> mf.Manifold:
    """Slender beveled silver hunter arrow hairpin with moon-bead & recessed rear hair-clip tunnel."""
    shaft = _sculpted_scroll_ribbon([(0.0, -34.0), (0.0, 0.0), (0.0, 32.0)], [2.8, 3.4, 2.8], z_foot=2.2, z_peak=6.8, n_s=36, n_u=16, name="ah_shaft")
    head = make_faceted_diamond_gem_mm(0.0, 31.0, 7.2, 12.5, z_base=0.0, z_girdle=3.8, z_apex=7.6)
    f_r = _sculpted_feather_blade(length=20.0, width=7.6, curve_x=2.2, z_foot=1.8, z_peak=6.6, n_s=24, n_u=14, name="ah_fl").rotate([0.0, 0.0, -16.0]).translate([2.2, -36.0, 0.0])
    bead = make_domed_bead_mm(0.0, 0.0, 6.2, 6.2, z_base=0.0, z_foot=3.4, z_peak=8.0, n_ang=24, n_rad=8)
    solid = _enforce_exact_x_symmetry(clip_flat_back_mm(shaft + head + mirror_x_union(f_r) + bead))
    solid = apply_recessed_stitch_tunnel(solid, cx=0.0, cy=0.0, bar_width=3.6, bar_thick=1.15, tunnel_w=3.2, tunnel_h=1.45, pocket_len=2.2, axis="y")
    return _ground_manifold(solid, center_xy=True)


def c012_p03_forest_leaf_tunic_fibula() -> mf.Manifold:
    """Sculpted triple woodland-leaf cloak pin with faceted dewdrop gem & rear Ø8x2mm magnet pocket."""
    l_ctr = build_laurel_leaf_blade(length_mm=34.0, width_mm=15.0, z_peak=7.6).translate([0.0, -10.0, 0.0])
    l_side = build_laurel_leaf_blade(length_mm=28.0, width_mm=12.4, z_peak=6.8).rotate([0.0, 0.0, -40.0]).translate([4.0, -12.0, 0.0])
    gem = make_faceted_diamond_gem_mm(0.0, -8.0, 5.4, 7.2, z_base=0.0, z_girdle=4.6, z_apex=8.6)
    solid = _enforce_exact_x_symmetry(clip_flat_back_mm(l_ctr + mirror_x_union(l_side) + gem))
    solid = apply_magnet_pocket(solid, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground_manifold(solid, center_xy=True)


# ===========================================================================
# C013 — ATHENA (Goddess of Wisdom — Hades / Hades II)
# ===========================================================================
def c013_h01_corinthian_owl_crest_diadem() -> mf.Manifold:
    """Curved openwork Corinthian golden helmet forehead diadem w/ soaring winged owl-crest brow, cheek sweeps & 3 MW_66 bridges."""
    parts: list[mf.Manifold] = []
    # Architectural Corinthian arched V-brow visor band sweeping wide to temples (X=+/-92mm) & classic nasal point!
    brow_r = [(0.0, -16.0), (16.0, -3.0), (38.0, 6.0), (66.0, 2.0), (92.0, -12.0)]
    brow_hws = [6.4, 7.6, 8.2, 7.0, 4.8]
    parts.append(mirror_x_union(_sculpted_scroll_ribbon(brow_r, brow_hws, z_foot=2.2, z_peak=7.2, fluted=True, n_s=58, n_u=22, name="ath_brow")))

    # Upper Corinthian stepped helmet-crest crown arch rising to Y = +62 mm with OPEN temple bays below!
    crest_r = [(0.0, 62.0), (14.0, 54.0), (32.0, 40.0), (54.0, 22.0), (74.0, 0.0)]
    parts.append(mirror_x_union(_sculpted_scroll_ribbon(crest_r, [5.4, 5.0, 4.4, 4.0, 3.4], z_foot=2.0, z_peak=7.6, fluted=True, n_s=52, n_u=20, name="ath_crest")))

    # Compact central owl brow shield core (X=-19..+19 so flanking temple windows are 100% OPEN PIERCED FILIGREE!)
    shield_poly = _ensure_ccw(_subdivide_polygon(np.array([
        [0.0, 60.0], [-15.0, 44.0], [-19.0, 20.0], [-16.0, 2.0], [0.0, -13.0],
        [16.0, 2.0], [19.0, 20.0], [15.0, 44.0],
    ], dtype=np.float64), max_edge=4.0))
    parts.append(_beveled_poly(shield_poly, z_thick=5.0, bevel=1.2, name="ath_plate"))
    # Sleek structural Corinthian strut tying temple brow to crest arch past the open filigree window
    parts.append(mirror_x_union(_beveled_bar_2d((52.0, 4.0), (54.0, 22.0), width=5.2, z_thick=5.8, bevel=0.8)))

    # Soaring Open-Air Owl-Wing Crest Pinions fanning UP & OUT above the crest arch (iconic Hades Athena winged helm!)
    wing_r: list[mf.Manifold] = []
    for k, (L, W, cx, ang, tx, ty, zp) in enumerate([
        (42.0, 10.4, -5.0, -34.0, 16.0, 36.0, 8.8),
        (40.0, 9.8, -4.5, -50.0, 28.0, 30.0, 8.4),
        (35.0, 9.2, -3.5, -68.0, 42.0, 24.0, 7.8),
    ]):
        f = _sculpted_feather_blade(length=L, width=W, curve_x=cx, z_foot=2.2, z_peak=zp, n_s=34, n_u=16, name=f"ath_ow{k}")
        wing_r.append(f.rotate([0.0, 0.0, ang]).translate([tx, ty, 0.0]))
    # Owl brow ear-tufts & sculpted owl eye rings
    tuft_r = _sculpted_scroll_ribbon([(0.0, 26.0), (10.0, 38.0), (20.0, 48.0)], [3.6, 3.2, 1.8], z_foot=3.4, z_peak=9.0, n_s=28, n_u=16, name="ath_tuft")
    eye_r = _sculpted_oval_ring(9.0, 22.0, 3.2, 3.2, 6.4, 6.4, z_foot=3.6, z_rim=8.8, z_floor=6.4, n_seg=32, n_u=14, fluted=False, name="ath_eye")
    pupil_r = make_domed_bead_mm(9.0, 22.0, 2.5, 2.5, z_base=3.0, z_foot=5.4, z_peak=9.2, n_ang=20, n_rad=7)
    parts.append(mirror_x_union(union_all(wing_r + [tuft_r, eye_r, pupil_r])))

    # Crisp faceted owl beak & towering wisdom spear-finial rising at Y=+58
    parts.append(make_faceted_diamond_gem_mm(0.0, 12.0, 4.4, 9.2, z_base=3.0, z_girdle=6.8, z_apex=10.4))
    parts.append(make_faceted_diamond_gem_mm(0.0, 56.0, 6.2, 14.0, z_base=2.0, z_girdle=6.4, z_apex=10.0))

    flat = clip_flat_back_mm(union_all(parts))
    brs = [
        _make_clean_underside_bridge(0.0, 6.0, tun_w=10.4, tun_h=2.7, length=9.5, axis="y", base_embed=1.8),
        _make_clean_underside_bridge(-52.0, 4.0, tun_w=10.4, tun_h=2.7, length=9.5, axis="y", base_embed=1.8),
        _make_clean_underside_bridge(52.0, 4.0, tun_w=10.4, tun_h=2.7, length=9.5, axis="y", base_embed=1.8),
    ]
    curved = apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=82.0, r_vert=132.0, bridges=None, max_edge_mm=2.2)
    return _ground_manifold(_enforce_exact_x_symmetry(curved), center_xy=True)


def c013_h02_aegis_gorgon_owl_shield_brooch() -> mf.Manifold:
    """Openwork deeply scalloped 8-point radiant Aegis sunburst star & Gorgon-serpent spoke chest brooch (flat Z=0, symmetric)."""
    parts: list[mf.Manifold] = []
    # 1. Compact central Gorgon & Owl hub disc (R=23mm) + OPENWORK fluted outer ring (R=35..41mm) -> 8 pierced annular windows!
    parts.append(_beveled_poly(_circle_poly(0.0, 0.0, 23.0, 23.0, 56), z_thick=6.2, bevel=1.4, bot_bevel=0.4, name="aegis_hub"))
    parts.append(_sculpted_oval_ring(0.0, 0.0, 34.5, 34.5, 41.5, 41.5, z_foot=2.2, z_rim=9.4, z_floor=6.6, n_seg=80, n_u=20, fluted=True, name="aegis_outer"))
    parts.append(_sculpted_oval_ring(0.0, 0.0, 17.5, 17.5, 23.2, 23.2, z_foot=2.8, z_rim=9.0, z_floor=6.4, n_seg=60, n_u=18, fluted=True, name="aegis_inner"))

    # 2. 8 TOWERING Radiant Aegis Golden Spear-Rays erupting +22 mm outside the openwork ring (unmistakable sunburst star!)
    for k in range(8):
        deg = k * 45.0
        r_tip = 63.0 if (k % 2 == 0) else 55.0
        hw = 7.2 if (k % 2 == 0) else 5.2
        parts.append(_faceted_radial_spike(35.0, r_tip, deg, base_half_w=hw, z_thick=7.4, z_peak=10.2, z_base=0.0))
        # Structural inner spoke bar anchoring every ray to the central hub across the pierced annular window!
        rad = math.radians(deg)
        parts.append(_beveled_bar_2d((18.0 * math.cos(rad), 18.0 * math.sin(rad)), (38.0 * math.cos(rad), 38.0 * math.sin(rad)), width=4.6, z_thick=6.2, bevel=0.75))

    # 3. 8 Gorgon-scale scalloped rim studs + curling Gorgon serpentine hair-scrolls bridging the open windows!
    serp_r: list[mf.Manifold] = []
    for base_deg in (22.5, 67.5, 112.5, 157.5):
        a0 = math.radians(base_deg - 90.0)
        pts_s = []
        for t in np.linspace(0.0, 1.0, 7):
            r = 18.0 + 21.0 * t
            a = a0 + 0.28 * math.sin(t * 2.0 * math.pi)
            pts_s.append((r * math.cos(a), r * math.sin(a)))
        serp_r.append(_sculpted_scroll_ribbon(pts_s, [3.0, 2.8, 2.6, 2.5, 2.4, 2.2, 1.8], z_foot=2.0, z_peak=9.2, sharpness=0.65, n_s=28, n_u=14, name=f"aegis_s{int(base_deg)}"))
    parts.append(mirror_x_union(union_all(serp_r)))
    for k in range(8):
        rad = math.radians(k * 45.0 + 22.5)
        parts.append(make_domed_bead_mm(38.5 * math.cos(rad), 38.5 * math.sin(rad), 3.4, 3.4, z_base=2.0, z_foot=7.0, z_peak=10.2, n_ang=20, n_rad=7))

    # 4. Central proud faceted Aegis Owl-Spear Boss & Diamond Gem!
    parts.append(make_domed_bead_mm(0.0, 0.0, 16.5, 16.5, z_base=2.0, z_foot=5.8, z_peak=10.8, n_ang=40, n_rad=12))
    parts.append(make_beveled_diamond_bezel_mm(0.0, 0.0, 11.2, 15.0, 7.8, 10.8, 4.4, 6.2, z_base=4.0, z_skirt=7.6, z_ridge=12.0, z_groove=8.8))
    parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 4.4, 6.2, z_base=6.0, z_girdle=10.0, z_apex=13.6))

    solid = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all(parts)))
    # Brooch channel + twin Ø8x2mm magnets seated cleanly inside the solid R=23mm central hub!
    solid = apply_brooch_pin_channel(solid, cx=0.0, cy=0.0, length=32.5, width=5.6, depth=1.85, angle_deg=0.0)
    solid = apply_magnet_pocket(solid, cx=0.0, cy=14.0, dia=8.2, depth=2.1)
    solid = apply_magnet_pocket(solid, cx=0.0, cy=-14.0, dia=8.2, depth=2.1)
    return _ground_manifold(solid, center_xy=True)


def c013_h03_fluted_olympian_pauldron() -> mf.Manifold:
    """Flared gull-wing double-pinion owl-feather curved hoplite shoulder wing-guard (print 2x) w/ open feather notches & 3 bridges."""
    parts: list[mf.Manifold] = []
    # 1. Sleek central Corinthian spear-shield core (narrow waisted keel, ZERO round saucer or rectangle!)
    core_pts = _ensure_ccw(_subdivide_polygon(np.array([
        [0.0, 40.0], [-18.0, 30.0], [-26.0, 8.0], [-22.0, -20.0],
        [-12.0, -40.0], [0.0, -54.0], [12.0, -40.0], [22.0, -20.0],
        [26.0, 8.0], [18.0, 30.0],
    ], dtype=np.float64), max_edge=3.2))
    parts.append(_beveled_poly(core_pts, z_thick=5.6, bevel=1.4, bot_bevel=0.45, name="ath_wing_core"))

    # 2. Dramatic Sweeping UP-ARCHED Gull-Wing Owl Pinions soaring to (+/-92, +48) with DEEP open feather notches!
    wing_r: list[mf.Manifold] = []
    # Sweeping gull-wing leading edge spar rising high above the shoulder to (+92, +46)!
    spar_pts = [(4.0, 28.0), (26.0, 36.0), (54.0, 46.0), (78.0, 50.0), (92.0, 44.0)]
    wing_r.append(_sculpted_scroll_ribbon(spar_pts, [5.8, 6.2, 5.8, 4.6, 2.2], z_foot=2.0, z_peak=9.4, fluted=True, n_s=54, n_u=18, name="ath_wspar"))
    # 3 Bold widely separated golden owl primary flight feathers radiating out with deep open negative-space valleys!
    for k, (L, W, cx, ang, tx, ty, zp) in enumerate([
        (72.0, 14.5, -7.0, -54.0, 22.0, 22.0, 9.0),
        (68.0, 14.0, -6.0, -76.0, 22.0, 10.0, 8.6),
        (54.0, 13.0, -4.5, -104.0, 18.0, -4.0, 8.2),
    ]):
        f = _sculpted_feather_blade(length=L, width=W, curve_x=cx, z_foot=2.0, z_peak=zp, n_s=36, n_u=18, name=f"ath_wf{k}")
        wing_r.append(f.rotate([0.0, 0.0, ang]).translate([tx, ty, 0.0]))
    # Sleek structural bridge-mount strut tying inner wing root cleanly to side strap bridge at (+/-44, 16) (leaves lower wing open!)
    tab_r = _beveled_bar_2d((18.0, 12.0), (54.0, 18.0), width=14.0, z_thick=5.4, bevel=1.0)
    parts.append(mirror_x_union(union_all(wing_r + [tab_r])))

    # 3. Central Proud Athena Aegis Owl-Brow Ridge & Faceted Wisdom Spear-Gem!
    parts.append(_sculpted_scroll_ribbon([(-20.0, 18.0), (0.0, 34.0), (20.0, 18.0)], [3.6, 5.0, 3.6], z_foot=3.2, z_peak=9.8, sharpness=0.68, n_s=36, n_u=16, name="ath_obrow"))
    parts.append(make_beveled_diamond_bezel_mm(0.0, 0.0, 13.5, 20.5, 9.4, 14.8, 5.2, 8.0, z_base=2.2, z_skirt=5.4, z_ridge=11.0, z_groove=7.8))
    parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 5.4, 8.2, z_base=5.2, z_girdle=9.4, z_apex=13.2))
    parts.append(make_domed_bead_mm(0.0, -36.0, 4.6, 4.6, z_base=2.0, z_foot=5.8, z_peak=9.8, n_ang=22, n_rad=8))

    flat = clip_flat_back_mm(union_all(parts))
    # 3 hidden underside 25mm footman strap bridges seated cleanly behind solid core & wing-root bar!
    brs = [
        _make_clean_underside_bridge(0.0, 16.0, tun_w=25.0, tun_h=3.4, length=11.5, axis="y", base_embed=1.8),
        _make_clean_underside_bridge(-42.0, 16.0, tun_w=25.0, tun_h=3.4, length=11.5, axis="x", base_embed=1.8),
        _make_clean_underside_bridge(42.0, 16.0, tun_w=25.0, tun_h=3.4, length=11.5, axis="x", base_embed=1.8),
    ]
    curved = apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=78.0, r_vert=134.0, bridges=None, max_edge_mm=2.4)
    return _ground_manifold(_enforce_exact_x_symmetry(curved), center_xy=True)


def c013_p01_olive_branch_tunic_pin() -> mf.Manifold:
    """Sculpted Athena olive-branch sprig pin w/ domed golden olives & rear magnet + stitch tunnel."""
    stem = _sculpted_scroll_ribbon([(-2.0, -26.0), (2.0, -6.0), (-1.5, 14.0), (1.0, 28.0)], [2.2, 2.4, 2.2, 1.5], z_foot=2.0, z_peak=6.2, n_s=36, n_u=16, name="ol_stem")
    lu = build_laurel_leaf_blade(length_mm=22.0, width_mm=9.0, z_peak=6.8)
    leaves = [
        lu.rotate([0.0, 0.0, -44.0]).translate([2.0, -14.0, 0.0]),
        lu.rotate([0.0, 0.0, 44.0]).translate([-2.0, -8.0, 0.0]),
        lu.rotate([0.0, 0.0, -38.0]).translate([1.0, 4.0, 0.0]),
        lu.rotate([0.0, 0.0, 38.0]).translate([-1.5, 10.0, 0.0]),
        lu.scale([0.85, 0.85, 1.0]).translate([0.5, 18.0, 0.0]),
    ]
    olives = [
        make_domed_bead_mm(5.5, -2.0, 3.6, 4.8, z_base=0.0, z_foot=2.8, z_peak=7.8, n_ang=22, n_rad=8),
        make_domed_bead_mm(-5.2, 6.0, 3.6, 4.8, z_base=0.0, z_foot=2.8, z_peak=7.8, n_ang=22, n_rad=8),
    ]
    solid = clip_flat_back_mm(union_all([stem] + leaves + olives))
    solid = apply_magnet_pocket(solid, cx=0.0, cy=2.0, dia=6.2, depth=2.0)
    solid = apply_recessed_stitch_tunnel(solid, cx=0.0, cy=-10.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.2, tunnel_h=1.35, pocket_len=1.8, axis="x")
    return _ground_manifold(solid, center_xy=True)


def c013_p02_greek_key_belt_plate() -> mf.Manifold:
    """Architectural stepped Greek-key meander rectangular waist plaque w/ twin rear stitch tunnels."""
    base = _chamfered_box(56.0, 34.0, 6.2, bevel=1.0, cx=0.0, cy=0.0, z0=0.0)
    top_bar = _chamfered_box(52.0, 3.8, 2.2, bevel=0.45, cx=0.0, cy=13.5, z0=5.6)
    bot_bar = _chamfered_box(52.0, 3.8, 2.2, bevel=0.45, cx=0.0, cy=-13.5, z0=5.6)
    # Continuous raised classical Greek-key meander path across plaque face
    key_segs = []
    for ox in (-16.0, 0.0, 16.0):
        pts_k = [
            (ox - 7.5, -8.0), (ox - 7.5, 8.0), (ox + 6.5, 8.0), (ox + 6.5, -4.0),
            (ox - 2.5, -4.0), (ox - 2.5, 3.0), (ox + 2.0, 3.0),
        ]
        for i in range(len(pts_k) - 1):
            key_segs.append(_beveled_bar_2d(pts_k[i], pts_k[i + 1], width=2.8, z_thick=2.3, bevel=0.45, extend_ends=0.4, z_base=5.5))
    solid = clip_flat_back_mm(union_all([base, top_bar, bot_bar] + key_segs))
    solid = apply_recessed_stitch_tunnel(solid, cx=-16.0, cy=0.0, bar_width=3.2, bar_thick=1.2, tunnel_w=2.6, tunnel_h=1.5, pocket_len=2.2, axis="y")
    solid = apply_recessed_stitch_tunnel(solid, cx=16.0, cy=0.0, bar_width=3.2, bar_thick=1.2, tunnel_w=2.6, tunnel_h=1.5, pocket_len=2.2, axis="y")
    return _ground_manifold(solid, center_xy=True)


def c013_p03_aegis_wrist_cuff_clasp() -> mf.Manifold:
    """Curved fluted Athena wrist cuff clasp w/ owl-wing chevron & twin underside elastic bridges."""
    slab = _chamfered_box(84.0, 48.0, 5.2, bevel=1.2, cx=0.0, cy=0.0, z0=0.0)
    rims = _sculpted_scroll_ribbon([(-39.0, 17.5), (0.0, 18.5), (39.0, 17.5)], [3.2, 3.8, 3.2], z_foot=3.2, z_peak=7.6, fluted=True, n_s=44, n_u=16, name="ac_rt") + \
           _sculpted_scroll_ribbon([(-39.0, -17.5), (0.0, -18.5), (39.0, -17.5)], [3.2, 3.8, 3.2], z_foot=3.2, z_peak=7.6, fluted=True, n_s=44, n_u=16, name="ac_rb")
    f_r = _sculpted_feather_blade(length=30.0, width=10.5, curve_x=-3.0, z_foot=3.2, z_peak=8.2, n_s=28, n_u=14, name="ac_fw").rotate([0.0, 0.0, -82.0]).translate([4.0, 0.0, 0.0])
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.8, 8.6, z_base=2.6, z_girdle=6.4, z_apex=9.4)
    flat = _enforce_exact_x_symmetry(clip_flat_back_mm(slab + rims + mirror_x_union(f_r) + gem))
    brs = [
        _make_clean_underside_bridge(-24.0, 0.0, tun_w=16.0, tun_h=2.8, length=10.5, axis="x", base_embed=1.6),
        _make_clean_underside_bridge(24.0, 0.0, tun_w=16.0, tun_h=2.8, length=10.5, axis="x", base_embed=1.6),
    ]
    curved = apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=46.5, r_vert=None, bridges=None, max_edge_mm=2.1)
    return _ground_manifold(curved, center_xy=True)


# ===========================================================================
# C014 — ARES (God of War — Hades / Hades II)
# ===========================================================================
def c014_h01_spiked_war_helm_diadem() -> mf.Manifold:
    """Curved spiked crimson-iron war-helm brow crest & jagged cheek-plate diadem w/ 3 MW_66 bridges."""
    parts: list[mf.Manifold] = []
    # Brutal faceted V-angled Spartan war-helm brow plate with descending cheek-blade plates!
    brow_poly = _ensure_ccw(_subdivide_polygon(np.array([
        [0.0, 26.0], [-32.0, 22.0], [-66.0, 14.0], [-82.0, 4.0],
        [-78.0, -34.0], [-62.0, -52.0], [-52.0, -24.0], [-54.0, -4.0],
        [-22.0, 0.0], [0.0, -22.0],
        [22.0, 0.0], [54.0, -4.0], [52.0, -24.0], [62.0, -52.0],
        [78.0, -34.0], [82.0, 4.0], [66.0, 14.0], [32.0, 22.0],
    ], dtype=np.float64), max_edge=3.5))
    parts.append(_beveled_poly(brow_poly, z_thick=6.2, bevel=1.6, bot_bevel=0.45, name="ares_brow_plate"))

    # Sculpted aggressive angular ridge ribs crowning brow & running down cheek-blades
    rib_r = [(0.0, -16.0), (14.0, 6.0), (44.0, 12.0), (70.0, 2.0), (66.0, -42.0)]
    parts.append(mirror_x_union(_sculpted_scroll_ribbon(rib_r, [4.2, 4.8, 5.2, 5.0, 3.2], z_foot=3.2, z_peak=9.2, sharpness=0.76, n_s=52, n_u=18, name="ares_brib")))

    # 5 jagged blade-spikes radiating dramatically upward from the war-brow crest!
    spike_specs = [
        (0.0, 20.0, 0.0, 46.0, 12.0, 9.8),
        (28.0, 17.0, -16.0, 38.0, 10.0, 9.0),
        (54.0, 11.0, -32.0, 32.0, 8.8, 8.4),
    ]
    for sx, sy, rot, L, W, zp in spike_specs:
        pts_sp = _ensure_ccw(np.array([[-0.5 * W, -4.0], [0.5 * W, -4.0], [0.36 * W, 0.48 * L], [0.0, L], [-0.36 * W, 0.48 * L]], dtype=np.float64))
        sp = make_prism_from_rings(
            [pts_sp, pts_sp * 0.92, pts_sp * 0.25],
            [0.0, 2.6, zp],
            close_bot_pt=[0.0, 0.3 * L, 0.0],
            close_top_pt=[0.0, 0.35 * L, zp + 0.4],
            name="ares_crest_sp",
        ).rotate([0.0, 0.0, rot]).translate([sx, sy, 0.0])
        parts.append(sp if sx == 0.0 else mirror_x_union(sp))

    # Central crimson war-diamond boss & 6 domed iron armor rivets
    parts.append(make_beveled_diamond_bezel_mm(0.0, 8.0, 10.5, 14.0, 7.2, 10.0, 3.8, 5.4, z_base=2.0, z_skirt=5.2, z_ridge=10.8, z_groove=7.6))
    parts.append(make_faceted_diamond_gem_mm(0.0, 8.0, 3.9, 5.5, z_base=5.4, z_girdle=9.0, z_apex=12.4))
    for rx, ry in [(24.0, 8.0), (48.0, 6.0), (66.0, -16.0)]:
        parts.append(mirror_x_union(make_domed_bead_mm(rx, ry, 3.2, 3.2, z_base=2.0, z_foot=5.8, z_peak=9.2, n_ang=20, n_rad=7)))

    flat = clip_flat_back_mm(union_all(parts))
    brs = [
        _make_clean_underside_bridge(0.0, 8.0, tun_w=10.4, tun_h=2.7, length=9.5, axis="y", base_embed=1.8),
        _make_clean_underside_bridge(-48.0, 6.0, tun_w=10.4, tun_h=2.7, length=9.5, axis="y", base_embed=1.8),
        _make_clean_underside_bridge(48.0, 6.0, tun_w=10.4, tun_h=2.7, length=9.5, axis="y", base_embed=1.8),
    ]
    curved = apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=79.0, r_vert=124.0, bridges=None, max_edge_mm=2.2)
    return _ground_manifold(_enforce_exact_x_symmetry(curved), center_xy=True)


def c014_h02_crimson_iron_skull_spear_pauldron() -> mf.Manifold:
    """Jagged 3-horned spiked Spartan war-skull & crossed-spear iron pauldron w/ pierced horn bays, carved skull & 3 bridges."""
    parts: list[mf.Manifold] = []
    # 1. Aggressive Deeply-Waisted & Wide-Horned Spartan War-Skull Silhouette (pinched flanks + dramatic sweeping outer war-horns!)
    war_poly = _ensure_ccw(_subdivide_polygon(np.array([
        [0.0, 68.0], [-12.0, 44.0], [-28.0, 38.0], [-84.0, 66.0], [-68.0, 26.0],
        [-38.0, 12.0], [-32.0, -14.0], [-74.0, -48.0], [-36.0, -34.0], [-16.0, -48.0],
        [0.0, -74.0], [16.0, -48.0], [36.0, -34.0], [74.0, -48.0],
        [32.0, -14.0], [38.0, 12.0], [68.0, 26.0], [84.0, 66.0],
        [28.0, 38.0], [12.0, 44.0],
    ], dtype=np.float64), max_edge=3.6))
    shell = _beveled_poly(war_poly, z_thick=5.4, bevel=1.4, bot_bevel=0.45, name="ares_war_shell")
    # Pierce 2 crisp triangular battle-slits in the upper horn webs so Ares has real openwork war-iron negative space!
    slit_r = _beveled_poly(np.array([[34.0, 30.0], [62.0, 44.0], [56.0, 26.0]], dtype=np.float64), z_thick=12.0, bevel=0.35, z_base=-2.0, bot_bevel=0.0, name="ares_slit")
    parts.append(shell - mirror_x_union(slit_r))

    # 2. Aggressive sweeping crimson-iron horn-ribs & forked lower battle-fang trim
    horn_rib = [(14.0, 36.0), (44.0, 42.0), (66.0, 54.0), (82.0, 64.0)]
    fang_rib = [(18.0, -24.0), (44.0, -30.0), (70.0, -46.0)]
    chin_rib = [(0.0, -70.0), (14.0, -44.0), (28.0, -20.0), (34.0, 6.0), (26.0, 34.0), (0.0, 62.0)]
    parts.append(mirror_x_union(union_all([
        _sculpted_scroll_ribbon(horn_rib, [5.6, 5.4, 4.2, 2.0], z_foot=2.6, z_peak=9.8, sharpness=0.75, n_s=36, n_u=16, name="ares_hrib"),
        _sculpted_scroll_ribbon(fang_rib, [5.2, 4.4, 2.0], z_foot=2.6, z_peak=9.2, sharpness=0.75, n_s=28, n_u=16, name="ares_frib"),
        _sculpted_scroll_ribbon(chin_rib, [4.6, 4.8, 4.8, 5.0, 5.0, 4.2], z_foot=2.8, z_peak=9.2, sharpness=0.72, n_s=48, n_u=16, name="ares_crib"),
    ])))

    # 3. Bold Crossed Spartan War-Spears piercing beyond upper & lower horn bays!
    sp_r = _sculpted_scroll_ribbon([(-54.0, -58.0), (0.0, 4.0), (54.0, 68.0)], [3.0, 3.6, 2.6], z_foot=2.2, z_peak=8.2, sharpness=0.72, n_s=44, n_u=16, name="ares_sp")
    ang_sp = math.degrees(math.atan2(126.0, 108.0))
    sp_head = make_faceted_diamond_gem_mm(0.0, 0.0, 7.6, 15.0, z_base=0.0, z_girdle=5.2, z_apex=9.8).rotate([0.0, 0.0, ang_sp - 90.0]).translate([54.0, 68.0, 0.0])
    sp_butt = make_faceted_diamond_gem_mm(0.0, 0.0, 5.0, 9.5, z_base=0.0, z_girdle=4.6, z_apex=8.4).rotate([0.0, 0.0, ang_sp + 90.0]).translate([-54.0, -58.0, 0.0])
    parts.append(mirror_x_union(sp_r + sp_head + sp_butt))

    # 4. Crisp Open-Carved Spartan War-Skull Centerpiece (cut AFTER union with spears so eyes/nose/teeth have ZERO roofs & deep shadows!)
    cranium = make_domed_bead_mm(0.0, 14.0, 21.5, 22.0, z_base=2.5, z_foot=5.4, z_peak=14.2, n_ang=36, n_rad=12)
    jaw = _beveled_poly(np.array([[-13.5, 2.0], [13.5, 2.0], [11.0, -21.0], [-11.0, -21.0]], dtype=np.float64), z_thick=7.4, bevel=1.5, z_base=2.8, name="ares_jaw")
    parts.append(cranium + jaw)

    # 5. Bold con-safe pyramidal armor spikes on top crest & outer war-horns!
    parts.append(_make_blunt_spike(0.0, 50.0, 8.0, 8.0, 3.6, 18.0, n_sides=4, rot_deg=45.0))
    for sx, sy, rz in [(54.0, 44.0, 16.5), (48.0, -32.0, 14.5)]:
        parts.append(mirror_x_union(_make_blunt_spike(sx, sy, 6.8, 6.8, 3.6, rz, n_sides=4, rot_deg=45.0)))

    # Cut deep shadowed eye sockets, nasal cavity & 4 crisp skull-tooth grooves cleanly through the entire front assembly!
    eye_cut = mirror_x_union(_beveled_poly(np.array([[3.8, 6.0], [15.4, 13.2], [13.8, 1.2], [4.6, 0.4]], dtype=np.float64), z_thick=14.0, bevel=0.5, z_base=7.2, bot_bevel=0.0, name="ares_eye"))
    nose_cut = _beveled_poly(np.array([[0.0, 3.8], [-4.0, -6.4], [4.0, -6.4]], dtype=np.float64), z_thick=14.0, bevel=0.35, z_base=7.0, bot_bevel=0.0, name="ares_nose")
    tooth_cuts = union_all([mf.Manifold.cube([1.9, 10.5, 14.0], center=True).translate([tx, -16.8, 14.0]) for tx in (-6.6, -2.2, 2.2, 6.6)])
    flat = clip_flat_back_mm(union_all(parts) - (eye_cut + nose_cut + tooth_cuts))
    brs = [
        _make_clean_underside_bridge(0.0, 32.0, tun_w=25.0, tun_h=3.4, length=11.5, axis="y", base_embed=1.8),
        _make_clean_underside_bridge(-26.0, -14.0, tun_w=25.0, tun_h=3.4, length=11.5, axis="x", base_embed=1.8),
        _make_clean_underside_bridge(26.0, -14.0, tun_w=25.0, tun_h=3.4, length=11.5, axis="x", base_embed=1.8),
    ]
    curved = apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=74.0, r_vert=106.0, bridges=None, max_edge_mm=2.4)
    return _ground_manifold(_enforce_exact_x_symmetry(curved), center_xy=True)


def c014_h03_chained_war_belt_buckle() -> mf.Manifold:
    """Heavy forged jagged X-wing spiked war-belt iron buckle w/ sculpted iron chain links & twin 38mm slots."""
    parts: list[mf.Manifold] = []
    # Aggressive flared jagged war-axe / X-wing iron buckle frame (deeply pinched waist + sweeping spiked war-axe blades!)
    jag_pts = _ensure_ccw(_subdivide_polygon(np.array([
        [0.0, -48.0], [16.0, -18.0], [52.0, -38.0], [74.0, -24.0], [54.0, 0.0],
        [74.0, 24.0], [52.0, 38.0], [16.0, 18.0], [0.0, 48.0],
        [-16.0, 18.0], [-52.0, 38.0], [-74.0, 24.0], [-54.0, 0.0],
        [-74.0, -24.0], [-52.0, -38.0], [-16.0, -18.0],
    ], dtype=np.float64), max_edge=4.0))
    parts.append(_beveled_poly(jag_pts, z_thick=9.0, bevel=1.8, bot_bevel=0.45, name="ares_bk_body"))

    # Sculpted heavy interlocking forged iron chain links racing horizontally across the buckle!
    for lx in (-26.0, -13.0, 13.0, 26.0):
        for sy in (-13.0, 13.0):
            parts.append(_sculpted_oval_ring(lx, sy, 3.8, 2.6, 7.6, 5.8, z_foot=5.8, z_rim=10.8, z_floor=8.6, n_seg=36, n_u=16, fluted=True, name="ares_chn"))
    # Sculpted sweeping fang-blades framing outer belt loops
    claw_r = _sculpted_scroll_ribbon([(16.0, 18.0), (50.0, 33.0), (68.0, 21.0), (50.0, 0.0), (68.0, -21.0), (50.0, -33.0), (16.0, -18.0)], [3.4, 4.2, 4.4, 3.8, 4.4, 4.2, 3.4], z_foot=4.8, z_peak=10.6, sharpness=0.74, n_s=56, n_u=18, name="ares_claw")
    parts.append(mirror_x_union(claw_r))

    # Central crimson war-diamond boss + 4 corner battle-spikes!
    parts.append(make_beveled_diamond_bezel_mm(0.0, 0.0, 16.5, 24.0, 11.4, 17.0, 6.0, 9.2, z_base=3.0, z_skirt=6.6, z_ridge=12.0, z_groove=8.6))
    parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 6.2, 9.4, z_base=6.0, z_girdle=10.0, z_apex=13.8))
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            parts.append(_make_blunt_spike(sx * 46.0, sy * 24.0, 6.2, 6.2, 5.0, 14.2, n_sides=4, rot_deg=45.0))

    s_l = _beveled_slot_cutter(7.6, 38.0, 0.0, 10.0, flare=0.95, cx=-41.0, cy=0.0)
    s_r = _beveled_slot_cutter(7.6, 38.0, 0.0, 10.0, flare=0.95, cx=41.0, cy=0.0)
    solid = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all(parts) - (s_l + s_r)))
    return _ground_manifold(solid, center_xy=True)


def c014_p01_battle_scar_armor_rivet() -> mf.Manifold:
    """Jagged battle-scarred armor spike rivet stud w/ recessed X-slash & rear Ø8x2mm magnet pocket."""
    base = _beveled_poly(_circle_poly(0.0, 0.0, 16.0, 16.0, 8), z_thick=5.8, bevel=1.2, name="ares_rv_b")
    spike = _make_blunt_spike(0.0, 0.0, 11.5, 11.5, 3.6, 11.4, n_sides=4, rot_deg=0.0)
    slash = mf.Manifold.cube([26.0, 1.8, 3.2], center=True).rotate([0.0, 0.0, 35.0]).translate([0.0, 0.0, 6.6])
    solid = _enforce_exact_x_symmetry(clip_flat_back_mm((base + spike) - slash))
    solid = apply_magnet_pocket(solid, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground_manifold(solid, center_xy=True)


def c014_p02_spearhead_cloak_clasp() -> mf.Manifold:
    """Twin-barbed Spartan spearhead mantle clasp w/ blood-groove & rear brooch bay + magnet."""
    blade = _ensure_ccw(np.array([
        [0.0, 38.0], [-14.0, 10.0], [-22.0, -14.0], [-10.0, -8.0], [-6.0, -34.0],
        [0.0, -38.0], [6.0, -34.0], [10.0, -8.0], [22.0, -14.0], [14.0, 10.0],
    ], dtype=np.float64))
    body = make_prism_from_rings([blade, blade * 0.94, blade * 0.34], [0.0, 3.2, 8.8], close_bot_pt=[0.0, 0.0, 0.0], close_top_pt=[0.0, 4.0, 9.6], name="ares_sph")
    rib = _sculpted_scroll_ribbon([(0.0, -32.0), (0.0, 2.0), (0.0, 32.0)], [3.2, 4.6, 1.4], z_foot=4.0, z_peak=10.0, sharpness=0.75, n_s=32, n_u=16, name="ares_spr")
    solid = _enforce_exact_x_symmetry(clip_flat_back_mm(body + rib))
    solid = apply_brooch_pin_channel(solid, cx=0.0, cy=0.0, length=26.0, width=5.4, depth=1.8, angle_deg=90.0)
    solid = apply_magnet_pocket(solid, cx=0.0, cy=4.0, dia=6.2, depth=2.0)
    return _ground_manifold(solid, center_xy=True)


def c014_p03_spiked_iron_armlet_clip() -> mf.Manifold:
    """Curved forged Ares bicep armlet plate w/ 3 war spikes, chain rib & 2 underside strap bridges."""
    slab = _chamfered_box(88.0, 50.0, 5.4, bevel=1.3, cx=0.0, cy=0.0, z0=0.0)
    band = _sculpted_scroll_ribbon([(-42.0, 0.0), (0.0, 0.0), (42.0, 0.0)], [8.0, 9.5, 8.0], z_foot=3.2, z_peak=8.2, fluted=True, n_s=44, n_u=18, name="ares_arm_b")
    spikes = union_all([_make_blunt_spike(sx, 0.0, 7.6, 7.6, 3.6, 13.8 if sx == 0.0 else 11.4, n_sides=4, rot_deg=45.0) for sx in (-24.0, 0.0, 24.0)])
    flat = clip_flat_back_mm(slab + band + spikes)
    brs = [
        _make_clean_underside_bridge(-26.0, 0.0, tun_w=16.0, tun_h=2.9, length=10.5, axis="x", base_embed=1.6),
        _make_clean_underside_bridge(26.0, 0.0, tun_w=16.0, tun_h=2.9, length=10.5, axis="x", base_embed=1.6),
    ]
    curved = apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=52.0, r_vert=None, bridges=None, max_edge_mm=2.1)
    return _ground_manifold(_enforce_exact_x_symmetry(curved), center_xy=True)


# ===========================================================================
# C015 — DIONYSUS (God of Wine — Hades / Hades II)
# ===========================================================================
def c015_h01_grapevine_thyrsus_festive_crown() -> mf.Manifold:
    """Curved lush grapevine-leaf, clustered grapes & Thyrsus pine-cone festive crown (100% distinct from bay-laurel!) w/ 3 MW_66 bridges."""
    parts: list[mf.Manifold] = []
    # Twin twisted sinuous C^2 grapevine tendrils arching dynamically across X = -88..+88!
    xs = np.linspace(-88.0, 88.0, 17)
    y_a = 8.0 * np.cos(0.5 * math.pi * xs / 88.0) + 4.5 * np.sin(3.0 * math.pi * xs / 88.0)
    y_b = 8.0 * np.cos(0.5 * math.pi * xs / 88.0) - 4.5 * np.sin(3.0 * math.pi * xs / 88.0)
    v1 = _sculpted_scroll_ribbon(np.column_stack([xs, y_a]), np.full(17, 3.4), z_foot=2.0, z_peak=6.4, sharpness=0.45, n_s=76, n_u=18, name="dio_v1")
    v2 = _sculpted_scroll_ribbon(np.column_stack([xs, y_b]), np.full(17, 3.2), z_foot=2.0, z_peak=6.2, sharpness=0.45, n_s=76, n_u=18, name="dio_v2")
    parts.extend([v1, v2])

    # Central sculpted Thyrsus Pine-Cone Finial (cross-hatched scales crowning center brow!)
    cone_body = make_domed_bead_mm(0.0, 26.0, 13.5, 19.5, z_base=0.0, z_foot=3.2, z_peak=9.8, n_ang=32, n_rad=10)
    scales = []
    for row_y, row_n, r_x in [(14.0, 3, 7.5), (21.0, 4, 10.0), (28.0, 4, 9.5), (35.0, 3, 6.5), (41.0, 1, 0.0)]:
        xs_s = [0.0] if row_n == 1 else np.linspace(-r_x, r_x, row_n)
        for sx in xs_s:
            scales.append(make_faceted_diamond_gem_mm(float(sx), row_y, 3.4, 4.4, z_base=3.0, z_girdle=7.2, z_apex=10.6))
    parts.extend([cone_body, union_all(scales), _beveled_bar_2d((0.0, 5.0), (0.0, 22.0), width=6.4, z_thick=5.8, bevel=0.8)])

    # 6 broad sculpted 5-lobed palmate grapevine/ivy leaves + 6 lush 3D clusters of domed wine grapes (mirrored L/R)!
    leaf_u = _sculpted_palmate_grape_leaf(scale_mm=28.0, z_peak=6.6)
    right_fol: list[mf.Manifold] = []
    for tx, ty, ang, sc in [(22.0, 12.0, -24.0, 1.05), (50.0, 10.0, -48.0, 0.96), (74.0, 2.0, -72.0, 0.84)]:
        right_fol.append(leaf_u.scale([sc, sc, 1.0]).rotate([0.0, 0.0, ang]).translate([tx, ty, 0.0]))
    # Lush clustered wine-grape bunches nestled beneath & between leaves!
    for gx, gy, gsc in [(18.0, 1.0, 1.0), (42.0, -2.0, 0.94), (66.0, -6.0, 0.85)]:
        for dx, dy, rz in [(-4.2, 2.2, 7.6), (0.0, 3.2, 8.2), (4.2, 2.2, 7.6), (-2.4, -2.0, 7.8), (2.4, -2.0, 7.8), (0.0, -6.2, 7.4)]:
            right_fol.append(make_domed_bead_mm(gx + dx * gsc, gy + dy * gsc, 3.3 * gsc, 3.3 * gsc, z_base=0.0, z_foot=2.6, z_peak=rz, n_ang=18, n_rad=7))
    # Curling spring vine tendril whips
    curl_pts = [(32.0, 18.0), (38.0, 30.0), (48.0, 34.0), (52.0, 26.0), (46.0, 23.0)]
    right_fol.append(_sculpted_scroll_ribbon(curl_pts, [2.2, 2.0, 1.8, 1.5, 1.1], z_foot=1.8, z_peak=5.8, n_s=32, n_u=14, name="dio_curl"))
    parts.append(mirror_x_union(union_all(right_fol)))

    flat = clip_flat_back_mm(union_all(parts))
    brs = [
        _make_clean_underside_bridge(0.0, 8.0, tun_w=10.4, tun_h=2.7, length=9.2, axis="y", base_embed=1.8),
        _make_clean_underside_bridge(-52.0, 5.0, tun_w=10.4, tun_h=2.7, length=9.2, axis="y", base_embed=1.8),
        _make_clean_underside_bridge(52.0, 5.0, tun_w=10.4, tun_h=2.7, length=9.2, axis="y", base_embed=1.8),
    ]
    curved = apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=83.0, r_vert=132.0, bridges=None, max_edge_mm=2.2)
    return _ground_manifold(_enforce_exact_x_symmetry(curved), center_xy=True)


def c015_h02_golden_chalice_vine_fibula() -> mf.Manifold:
    """Free-standing pierced openwork golden Kylix wine-chalice & curling grapevine toga shoulder fibula (ZERO round disc!)."""
    parts: list[mf.Manifold] = []
    # Free-standing sculpted Greek Kylix Goblet Silhouette (wide fluted bowl, slender pedestal stem, splayed foot!)
    cup_poly = _ensure_ccw(_subdivide_polygon(np.array([
        [-34.0, 22.0], [34.0, 22.0], [27.0, 0.0], [11.0, -10.0], [7.5, -32.0],
        [24.0, -40.0], [26.0, -48.0], [-26.0, -48.0], [-24.0, -40.0],
        [-7.5, -32.0], [-11.0, -10.0], [-27.0, 0.0],
    ], dtype=np.float64), max_edge=3.0))
    parts.append(_beveled_poly(cup_poly, z_thick=9.6, bevel=2.0, bot_bevel=0.45, name="dio_chalice"))
    # Fluted rim lip crowning goblet bowl & decorative pedestal collar ring
    parts.append(_sculpted_scroll_ribbon([(-36.0, 21.0), (0.0, 24.0), (36.0, 21.0)], [4.2, 5.2, 4.2], z_foot=2.4, z_peak=10.8, fluted=True, n_s=48, n_u=18, name="dio_clip"))
    parts.append(_sculpted_scroll_ribbon([(-14.0, -18.0), (0.0, -17.0), (14.0, -18.0)], [3.8, 4.4, 3.8], z_foot=2.4, z_peak=10.4, n_s=32, n_u=16, name="dio_cring"))

    # Sweeping openwork C^2 curling Kylix Goblet Handles flaring out into open air to X = +/- 50 mm!
    hdl_r = _sculpted_scroll_ribbon([(30.0, 20.0), (47.0, 26.0), (50.0, 6.0), (36.0, -4.0), (22.0, -2.0)], [3.6, 4.0, 3.6, 3.2, 2.8], z_foot=2.2, z_peak=9.2, fluted=True, n_s=48, n_u=18, name="dio_hdl")
    # Curling grapevine tendrils framing the slender goblet stem (true pierced openwork!)
    vine_r = _sculpted_scroll_ribbon([(12.0, -42.0), (34.0, -34.0), (42.0, -16.0), (26.0, -8.0)], [3.2, 3.4, 2.8, 2.4], z_foot=2.2, z_peak=8.6, n_s=40, n_u=16, name="dio_fv")
    # Twin sculpted palmate grape leaves sprouting from the chalice shoulders
    leaf_r = _sculpted_palmate_grape_leaf(scale_mm=24.0, z_peak=8.6).rotate([0.0, 0.0, -42.0]).translate([20.0, 14.0, 0.0])
    parts.append(mirror_x_union(hdl_r + vine_r + leaf_r))

    # Overflowing pyramid of lush 3D wine grapes spilling over the chalice lip up to Y = +50 mm!
    grapes = [
        (-16.0, 25.0, 5.6), (-6.0, 26.5, 6.0), (6.0, 26.5, 6.0), (16.0, 25.0, 5.6),
        (-10.5, 33.5, 5.6), (0.0, 34.5, 6.0), (10.5, 33.5, 5.6),
        (-5.2, 41.5, 5.4), (5.2, 41.5, 5.4), (0.0, 47.5, 5.2),
    ]
    for gx, gy, gr in grapes:
        parts.append(make_domed_bead_mm(gx, gy, gr, gr, z_base=0.0, z_foot=3.4, z_peak=11.8 + 0.1 * gr, n_ang=22, n_rad=8))
    # Central wine-ruby faceted diamond boss on chalice bowl
    parts.append(make_beveled_diamond_bezel_mm(0.0, 6.0, 11.5, 13.5, 7.8, 9.6, 4.2, 5.4, z_base=3.0, z_skirt=6.6, z_ridge=11.6, z_groove=8.4))
    parts.append(make_faceted_diamond_gem_mm(0.0, 6.0, 4.3, 5.5, z_base=6.0, z_girdle=9.8, z_apex=13.0))

    solid = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all(parts)))
    solid = apply_brooch_pin_channel(solid, cx=0.0, cy=8.0, length=32.5, width=5.6, depth=1.85, angle_deg=0.0)
    solid = apply_magnet_pocket(solid, cx=0.0, cy=-40.0, dia=8.2, depth=2.1)
    return _ground_manifold(solid, center_xy=True)


def c015_h03_baroque_amphora_belt_clasp() -> mf.Manifold:
    """Pierced openwork baroque vine-arch & tall double-handled amphora belt clasp w/ twin 30mm sash slots (flat Z=0)."""
    parts: list[mf.Manifold] = []
    # Openwork double-arch baroque grapevine buckle frame (wide horizontal X = -64..+64, pierced centers!)
    arch_top = _sculpted_scroll_ribbon([(-62.0, 14.0), (-40.0, 32.0), (-16.0, 20.0), (0.0, 26.0), (16.0, 20.0), (40.0, 32.0), (62.0, 14.0)], [4.8, 5.6, 4.6, 5.2, 4.6, 5.6, 4.8], z_foot=2.4, z_peak=9.4, fluted=True, n_s=64, n_u=18, name="dio_ba_t")
    arch_bot = _sculpted_scroll_ribbon([(-62.0, -14.0), (-40.0, -32.0), (-16.0, -20.0), (0.0, -26.0), (16.0, -20.0), (40.0, -32.0), (62.0, -14.0)], [4.8, 5.6, 4.6, 5.2, 4.6, 5.6, 4.8], z_foot=2.4, z_peak=9.4, fluted=True, n_s=64, n_u=18, name="dio_ba_b")
    parts.extend([arch_top, arch_bot])

    # Flanking curved sash-slot outer stirrup loops (open pierced space between amphora & outer belt bars!)
    end_r = _sculpted_scroll_ribbon([(44.0, 26.0), (62.0, 16.0), (64.0, 0.0), (62.0, -16.0), (44.0, -26.0)], [5.6, 6.2, 6.6, 6.2, 5.6], z_foot=2.4, z_peak=9.2, fluted=True, n_s=44, n_u=18, name="dio_ba_e")
    mid_r = _beveled_bar_2d((38.0, -28.0), (38.0, 28.0), width=7.4, z_thick=8.6, bevel=1.1)
    # Sculpted vine tendrils curling across upper & lower sash arches
    grape_r = union_all([make_domed_bead_mm(gx, gy, 3.8, 3.8, z_base=0.0, z_foot=4.2, z_peak=10.6, n_ang=20, n_rad=7) for gx, gy in [(42.0, 28.0), (42.0, -28.0), (26.0, 22.0), (26.0, -22.0)]])
    parts.append(mirror_x_union(end_r + mid_r + grape_r))

    # Tall Sculpted Baroque Greek Amphora rising proudly ABOVE & BELOW the openwork vine frame (Y = -42..+44 mm!)
    amp_poly = _ensure_ccw(_subdivide_polygon(np.array([
        [-10.0, 42.0], [10.0, 42.0], [6.5, 28.0], [19.0, 10.0], [16.5, -16.0],
        [8.5, -34.0], [14.0, -41.0], [-14.0, -41.0], [-8.5, -34.0],
        [-16.5, -16.0], [-19.0, 10.0], [-6.5, 28.0],
    ], dtype=np.float64), max_edge=2.8))
    parts.append(_beveled_poly(amp_poly, z_thick=10.8, bevel=2.0, bot_bevel=0.45, name="dio_amphora"))
    ah_r = _sculpted_scroll_ribbon([(7.0, 32.0), (21.0, 30.0), (24.0, 10.0), (16.0, 2.0)], [2.8, 3.2, 2.8, 2.4], z_foot=2.4, z_peak=10.4, n_s=32, n_u=16, name="dio_ah")
    parts.append(mirror_x_union(ah_r))
    parts.append(make_faceted_diamond_gem_mm(0.0, 2.0, 6.2, 9.6, z_base=5.0, z_girdle=9.8, z_apex=13.4))

    s_l = _beveled_slot_cutter(7.2, 32.0, 0.0, 10.0, flare=0.85, cx=-49.0, cy=0.0)
    s_r = _beveled_slot_cutter(7.2, 32.0, 0.0, 10.0, flare=0.85, cx=49.0, cy=0.0)
    solid = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all(parts) - (s_l + s_r)))
    return _ground_manifold(solid, center_xy=True)


def c015_p01_grape_cluster_earring() -> mf.Manifold:
    """Dangling sculpted bunch of 10 graduated wine grapes crowned by palmate ivy leaf & top jump-ring eyelet."""
    parts = [
        _sculpted_palmate_grape_leaf(scale_mm=16.0, z_peak=6.2).translate([0.0, 4.0, 0.0]),
        make_jump_ring_eyelet(0.0, 21.5, outer_r=4.2, hole_r=2.0, z_base=0.0, z_top=4.6, bevel=0.7, n_seg=32),
        _beveled_bar_2d((0.0, 14.0), (0.0, 20.0), width=3.6, z_thick=4.6, bevel=0.6),
    ]
    grapes = [
        (-6.2, 3.0, 3.8), (0.0, 4.0, 4.0), (6.2, 3.0, 3.8),
        (-5.0, -3.0, 3.8), (0.0, -2.5, 4.1), (5.0, -3.0, 3.8),
        (-3.4, -9.2, 3.6), (3.4, -9.2, 3.6),
        (0.0, -14.8, 3.6), (0.0, -19.8, 3.0),
    ]
    for gx, gy, gr in grapes:
        parts.append(make_domed_bead_mm(gx, gy, gr, gr, z_base=0.0, z_foot=2.6, z_peak=7.6 + 0.15 * gr, n_ang=20, n_rad=7))
    solid = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all(parts)))
    return _ground_manifold(solid, center_xy=True)


def c015_p02_ivy_vine_hairpin() -> mf.Manifold:
    """Palmate ivy leaf hairpin w/ spiraling vine tendril & recessed rear hair-clip tunnel."""
    leaf = _sculpted_palmate_grape_leaf(scale_mm=34.0, z_peak=7.6)
    curl = _sculpted_scroll_ribbon([(0.0, 12.0), (-2.0, 2.0), (-8.5, -9.0), (-2.0, -19.0), (8.5, -16.0), (6.0, -9.5)], [2.8, 2.6, 2.4, 2.0, 1.7, 1.3], z_foot=2.0, z_peak=6.6, n_s=40, n_u=16, name="ivy_curl")
    solid = clip_flat_back_mm(leaf + curl)
    solid = apply_recessed_stitch_tunnel(solid, cx=0.0, cy=12.0, bar_width=4.0, bar_thick=1.15, tunnel_w=3.2, tunnel_h=1.55, pocket_len=2.2, axis="x")
    return _ground_manifold(solid, center_xy=True)


def c015_p03_festive_sandal_vine_clasp() -> mf.Manifold:
    """Curved vine-tendril sandal clasp w/ 3 grape beads & hidden underside strap tunnel."""
    base = _beveled_poly(_circle_poly(0.0, 0.0, 23.0, 15.0, 44), z_thick=5.2, bevel=1.1, name="dio_sc_b")
    tend = _sculpted_scroll_ribbon([(-20.0, -4.0), (-8.0, 6.0), (8.0, -6.0), (20.0, 4.0)], [2.6, 3.0, 3.0, 2.6], z_foot=3.0, z_peak=7.4, n_s=36, n_u=16, name="dio_sc_t")
    beads = union_all([make_domed_bead_mm(gx, gy, 3.6, 3.6, z_base=2.0, z_foot=5.2, z_peak=8.6, n_ang=20, n_rad=7) for gx, gy in [(-4.2, 2.0), (4.2, 2.0), (0.0, -3.5)]])
    flat = clip_flat_back_mm(base + tend + beads)
    br = _make_clean_underside_bridge(0.0, 0.0, tun_w=13.0, tun_h=2.7, length=10.0, axis="x", base_embed=1.6)
    curved = apply_mw99_dome_wrap(flat + br, r_horiz=46.0, r_vert=None, bridges=None, max_edge_mm=2.0)
    return _ground_manifold(curved, center_xy=True)


def c015_p04_vineyard_grape_bicep_armlet() -> mf.Manifold:
    """Curved golden Dionysus vineyard bicep armlet w/ curling vine rails, palmate leaf & grape beads + 2 underside bridges."""
    slab = _chamfered_box(96.0, 52.0, 5.4, bevel=1.3, cx=0.0, cy=0.0, z0=0.0)
    top_r = _sculpted_scroll_ribbon([(-45.0, 18.0), (-20.0, 22.0), (0.0, 18.0), (20.0, 22.0), (45.0, 18.0)], [3.6, 4.2, 4.0, 4.2, 3.6], z_foot=3.2, z_peak=8.4, fluted=True, n_s=52, n_u=18, name="dio_ab_t")
    bot_r = _sculpted_scroll_ribbon([(-45.0, -18.0), (-20.0, -22.0), (0.0, -18.0), (20.0, -22.0), (45.0, -18.0)], [3.6, 4.2, 4.0, 4.2, 3.6], z_foot=3.2, z_peak=8.4, fluted=True, n_s=52, n_u=18, name="dio_ab_b")
    leaf = _sculpted_palmate_grape_leaf(scale_mm=26.0, z_peak=8.8).translate([0.0, -6.0, 0.0])
    grapes = union_all([
        mirror_x_union(make_domed_bead_mm(gx, gy, 3.6, 3.6, z_base=2.6, z_foot=5.8, z_peak=9.4, n_ang=20, n_rad=7))
        for gx, gy in [(24.0, 4.0), (30.0, 0.0), (24.0, -4.0), (36.0, 3.0), (36.0, -3.0)]
    ])
    flat = _enforce_exact_x_symmetry(clip_flat_back_mm(slab + top_r + bot_r + leaf + grapes))
    brs = [
        _make_clean_underside_bridge(-28.0, 0.0, tun_w=18.0, tun_h=3.0, length=10.5, axis="x", base_embed=1.6),
        _make_clean_underside_bridge(28.0, 0.0, tun_w=18.0, tun_h=3.0, length=10.5, axis="x", base_embed=1.6),
    ]
    curved = apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=54.0, r_vert=None, bridges=None, max_edge_mm=2.2)
    return _ground_manifold(curved, center_xy=True)


# ===========================================================================
# C016 — POSEIDON (God of the Sea — Hades / Hades II)
# ===========================================================================
def c016_h01_trident_wave_ocean_crown() -> mf.Manifold:
    """Curved 3-pronged trident & crashing sea-wave ocean crown w/ pearls & 3 MW_66 bridges."""
    parts: list[mf.Manifold] = []
    # Undulating wave-crested brow band across X = -86..+86
    xs = np.linspace(-86.0, 86.0, 17)
    ys = 6.0 * np.cos(0.5 * math.pi * xs / 86.0) + 3.0 * np.cos(4.0 * math.pi * xs / 86.0)
    hws = 5.6 - 1.4 * np.abs(xs / 86.0)
    parts.append(_sculpted_scroll_ribbon(np.column_stack([xs, ys]), hws, z_foot=2.2, z_peak=6.8, fluted=True, n_s=72, n_u=22, name="pos_brow"))

    # Towering central 3-pronged Trident Spire rising cleanly to Y = +74 mm!
    parts.append(_sculpted_scroll_ribbon([(0.0, 0.0), (0.0, 34.0), (0.0, 68.0)], [4.2, 4.6, 1.4], z_foot=2.4, z_peak=9.2, sharpness=0.72, n_s=44, n_u=18, name="pos_t_mid"))
    parts.append(make_faceted_diamond_gem_mm(0.0, 66.0, 6.2, 13.0, z_base=1.5, z_girdle=5.2, z_apex=9.6))
    # Flared curved outer trident prongs (mirrored L/R) with sharp sea-barbs!
    prong_r = [(0.0, 18.0), (14.0, 22.0), (22.0, 36.0), (24.0, 56.0), (18.0, 66.0)]
    p_pr = _sculpted_scroll_ribbon(prong_r, [4.0, 3.8, 3.6, 3.0, 1.2], z_foot=2.2, z_peak=8.6, sharpness=0.72, n_s=44, n_u=18, name="pos_t_side")
    barb_r = make_faceted_diamond_gem_mm(20.0, 58.0, 4.8, 9.6, z_base=1.5, z_girdle=5.0, z_apex=8.8, rot_deg=18.0)
    parts.append(mirror_x_union(p_pr + barb_r))

    # Rolling C^2 crashing ocean wave crests curling dramatically along left & right temples!
    waves_r: list[mf.Manifold] = []
    wave_specs = [
        [(18.0, 8.0), (26.0, 22.0), (38.0, 36.0), (50.0, 38.0), (52.0, 28.0), (44.0, 25.0)],
        [(40.0, 6.0), (54.0, 18.0), (68.0, 28.0), (78.0, 26.0), (76.0, 18.0), (69.0, 17.0)],
        [(62.0, 2.0), (76.0, 10.0), (88.0, 14.0), (91.0, 6.0)],
    ]
    for k, wpts in enumerate(wave_specs):
        hws_w = np.linspace(4.6 - 0.5 * k, 1.3, len(wpts))
        waves_r.append(_sculpted_scroll_ribbon(wpts, hws_w, z_foot=2.0, z_peak=7.8 - 0.5 * k, sharpness=0.64, n_s=40, n_u=18, name=f"pos_w{k}"))
    # Seafoam pearl droplets tucked inside wave curls
    for px, py in [(44.0, 27.0), (69.0, 18.0), (28.0, 10.0), (54.0, 6.0)]:
        waves_r.append(make_domed_bead_mm(px, py, 3.2, 3.2, z_base=0.0, z_foot=2.8, z_peak=7.8, n_ang=20, n_rad=7))
    parts.append(mirror_x_union(union_all(waves_r)))
    parts.append(make_beveled_diamond_bezel_mm(0.0, 14.0, 9.0, 11.5, 6.2, 8.2, 3.4, 4.6, z_base=0.0, z_skirt=2.6, z_ridge=9.2, z_groove=6.2))
    parts.append(make_faceted_diamond_gem_mm(0.0, 14.0, 3.5, 4.7, z_base=3.0, z_girdle=7.0, z_apex=10.6))

    flat = clip_flat_back_mm(union_all(parts))
    brs = [
        _make_clean_underside_bridge(0.0, 7.0, tun_w=10.4, tun_h=2.7, length=9.2, axis="y", base_embed=1.8),
        _make_clean_underside_bridge(-52.0, 4.0, tun_w=10.4, tun_h=2.7, length=9.2, axis="y", base_embed=1.8),
        _make_clean_underside_bridge(52.0, 4.0, tun_w=10.4, tun_h=2.7, length=9.2, axis="y", base_embed=1.8),
    ]
    curved = apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=82.0, r_vert=128.0, bridges=None, max_edge_mm=2.2)
    return _ground_manifold(_enforce_exact_x_symmetry(curved), center_xy=True)


def c016_h02_nautilus_coral_pauldron() -> mf.Manifold:
    """Openwork sweeping wave-crest & pierced trident-fin scalloped ocean shoulder mantle (print 2x) w/ 3 strap bridges."""
    parts: list[mf.Manifold] = []
    # 1. Compact central Nautilus Hub Plate (R~28mm) — NO filled round pauldron saucer!
    hub_pts = _ensure_ccw(_subdivide_polygon(np.array([
        [0.0, 32.0], [-24.0, 26.0], [-34.0, 4.0], [-26.0, -18.0],
        [0.0, -24.0], [26.0, -18.0], [34.0, 4.0], [24.0, 26.0],
    ], dtype=np.float64), max_edge=3.2))
    parts.append(_beveled_poly(hub_pts, z_thick=5.6, bevel=1.3, bot_bevel=0.45, name="pos_hub_plate"))

    # 2. Sweeping Openwork Crashing-Wave Upper Arch & Curling Aegean Wave-Scroll Horns (leaves 2 PIERCED ocean windows!)
    wave_arch_r = [(0.0, 26.0), (22.0, 44.0), (52.0, 46.0), (76.0, 32.0), (80.0, 12.0), (66.0, 4.0), (58.0, 14.0)]
    wave_curl_r = [(46.0, 44.0), (64.0, 56.0), (78.0, 48.0)]
    lower_brace_r = [(24.0, -8.0), (54.0, -10.0), (72.0, 6.0)]
    # Solid wave-crest shoulder pad at X=34..62, Y=-10..+16 cleanly anchoring the side harness strap bridge!
    wave_pad_r = _beveled_poly(np.array([[28.0, 10.0], [64.0, 16.0], [62.0, -12.0], [24.0, -14.0]], dtype=np.float64), z_thick=5.2, bevel=1.1, bot_bevel=0.4, name="pos_wpad")
    parts.append(mirror_x_union(union_all([
        _sculpted_scroll_ribbon(wave_arch_r, [6.0, 6.2, 6.0, 5.4, 4.4, 3.4, 2.2], z_foot=2.0, z_peak=9.6, fluted=True, n_s=60, n_u=18, name="pos_warch"),
        _sculpted_scroll_ribbon(wave_curl_r, [4.6, 3.6, 1.6], z_foot=2.0, z_peak=9.0, sharpness=0.68, n_s=28, n_u=14, name="pos_wcurl"),
        _sculpted_scroll_ribbon(lower_brace_r, [5.4, 5.2, 4.6], z_foot=2.0, z_peak=8.6, fluted=True, n_s=36, n_u=16, name="pos_wbrace"),
        wave_pad_r,
    ])))

    # 3. Projecting Central 3-Pronged Trident Finial Crown rising boldly from Y=+22 to Y=+58 mm!
    parts.append(_sculpted_scroll_ribbon([(0.0, 18.0), (0.0, 38.0), (0.0, 58.0)], [4.8, 5.4, 1.4], z_foot=2.0, z_peak=10.2, sharpness=0.72, n_s=34, n_u=16, name="pos_tri_c"))
    parts.append(mirror_x_union(_sculpted_scroll_ribbon([(4.0, 24.0), (16.0, 36.0), (20.0, 52.0)], [3.8, 4.0, 1.2], z_foot=2.0, z_peak=9.4, sharpness=0.70, n_s=28, n_u=14, name="pos_tri_s")))

    # 4. 5 Deeply Separated Scalloped Sea-Shell Hanging Tongues with bold open V-gaps fanning down to Y = -56 mm!
    for deg, L_s, hw_tip in [(-56.0, 58.0, 7.4), (-28.0, 62.0, 8.0), (0.0, 66.0, 8.8), (28.0, 62.0, 8.0), (56.0, 58.0, 7.4)]:
        rad = math.radians(deg - 90.0)
        p0 = (0.0, 4.0)
        p1 = (0.55 * L_s * math.cos(rad), 4.0 + 0.55 * L_s * math.sin(rad))
        p2 = (L_s * math.cos(rad), 4.0 + L_s * math.sin(rad))
        parts.append(_sculpted_scroll_ribbon([p0, p1, p2], [4.2, hw_tip * 0.92, hw_tip * 0.55], z_foot=2.0, z_peak=9.0, sharpness=0.45, n_s=36, n_u=16, name=f"pos_tg{int(deg)}"))
        parts.append(make_domed_bead_mm(0.86 * L_s * math.cos(rad), 4.0 + 0.86 * L_s * math.sin(rad), 3.6, 3.6, z_base=2.0, z_foot=6.2, z_peak=10.2, n_ang=20, n_rad=7))

    # 5. Central Coiled Twin-Nautilus Spiral Volutes + Proud Giant Aegean Sea-Pearl Cabochon!
    n_vol_r = [(13.5 + 10.5 * (1.0 - 0.78 * t / (2.2 * math.pi)) * math.cos(t), 6.0 + 10.5 * (1.0 - 0.78 * t / (2.2 * math.pi)) * math.sin(t)) for t in np.linspace(0.0, 2.2 * math.pi, 16)]
    parts.append(mirror_x_union(_sculpted_scroll_ribbon(n_vol_r, np.linspace(3.4, 1.4, 16), z_foot=3.6, z_peak=10.6, n_s=40, n_u=16, name="pos_naut")))
    parts.append(make_domed_bead_mm(0.0, 6.0, 10.2, 10.2, z_base=2.0, z_foot=6.0, z_peak=12.6, n_ang=32, n_rad=10))

    flat = clip_flat_back_mm(union_all(parts))
    brs = [
        _make_clean_underside_bridge(0.0, 16.0, tun_w=25.0, tun_h=3.4, length=11.5, axis="y", base_embed=1.8),
        _make_clean_underside_bridge(-44.0, 0.0, tun_w=25.0, tun_h=3.4, length=11.5, axis="x", base_embed=1.8),
        _make_clean_underside_bridge(44.0, 0.0, tun_w=25.0, tun_h=3.4, length=11.5, axis="x", base_embed=1.8),
    ]
    curved = apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=76.0, r_vert=112.0, bridges=None, max_edge_mm=2.4)
    return _ground_manifold(_enforce_exact_x_symmetry(curved), center_xy=True)


def c016_h03_trident_heavy_belt_buckle() -> mf.Manifold:
    """Openwork crashing-wave ring belt buckle pierced by a towering 3-prong Poseidon trident (flat Z=0, symmetric)."""
    parts: list[mf.Manifold] = []
    # Openwork elliptical sea-wave ring frame (pierced hollow windows flanking central trident!)
    parts.append(_sculpted_oval_ring(0.0, -4.0, 26.0, 18.0, 36.0, 27.5, z_foot=2.4, z_rim=9.4, z_floor=6.6, n_seg=72, n_u=20, fluted=True, name="pos_bk_ring"))

    # Twin flared crashing-wave stirrup wings holding the 36mm belt strap slots (X = +/- 64 mm!)
    stir_r = _sculpted_scroll_ribbon([(28.0, 20.0), (54.0, 26.0), (66.0, 14.0), (66.0, -22.0), (54.0, -34.0), (28.0, -28.0)], [5.8, 6.2, 6.4, 6.4, 6.2, 5.8], z_foot=2.4, z_peak=9.2, fluted=True, n_s=52, n_u=18, name="pos_bk_st")
    bar_r = _beveled_bar_2d((40.0, -30.0), (40.0, 24.0), width=7.2, z_thick=8.6, bevel=1.1)
    # Curling foam crests at outer buckle corners
    curl_r = _sculpted_scroll_ribbon([(44.0, 24.0), (62.0, 34.0), (72.0, 26.0), (68.0, 18.0)], [3.6, 3.2, 2.4, 1.6], z_foot=2.2, z_peak=8.8, n_s=32, n_u=14, name="pos_bk_c")
    parts.append(mirror_x_union(stir_r + bar_r + curl_r))

    # Towering 3-Prong Poseidon Trident erupting DRAMATICALLY above (+52 mm) & below (-46 mm) the openwork wave frame!
    parts.append(_sculpted_scroll_ribbon([(0.0, -46.0), (0.0, 2.0), (0.0, 52.0)], [4.2, 5.0, 1.4], z_foot=2.6, z_peak=11.4, sharpness=0.72, n_s=48, n_u=18, name="pos_btr_c"))
    parts.append(make_faceted_diamond_gem_mm(0.0, 48.0, 7.2, 13.5, z_base=0.0, z_girdle=6.4, z_apex=11.4))
    parts.append(make_faceted_diamond_gem_mm(0.0, -44.0, 6.0, 10.2, z_base=0.0, z_girdle=5.6, z_apex=10.2))
    pr_r = _sculpted_scroll_ribbon([(0.0, -6.0), (16.0, -4.0), (26.0, 16.0), (24.0, 44.0)], [4.2, 4.0, 3.8, 1.4], z_foot=2.6, z_peak=10.8, sharpness=0.72, n_s=44, n_u=18, name="pos_btr_s")
    pr_tip = make_faceted_diamond_gem_mm(24.0, 40.0, 5.4, 10.5, z_base=0.0, z_girdle=6.0, z_apex=10.8, rot_deg=10.0)
    parts.append(mirror_x_union(pr_r + pr_tip))

    # Central teal ocean diamond gem & 4 sea-pearl corner bosses
    parts.append(make_beveled_diamond_bezel_mm(0.0, -4.0, 11.5, 13.5, 8.0, 9.6, 4.2, 5.2, z_base=2.0, z_skirt=6.0, z_ridge=11.6, z_groove=8.6))
    parts.append(make_faceted_diamond_gem_mm(0.0, -4.0, 4.3, 5.3, z_base=5.4, z_girdle=9.6, z_apex=13.0))
    for sy in (-24.0, 16.0):
        parts.append(mirror_x_union(make_domed_bead_mm(54.0, sy, 3.8, 3.8, z_base=2.0, z_foot=7.2, z_peak=10.8, n_ang=20, n_rad=7)))

    s_l = _beveled_slot_cutter(7.6, 36.0, 0.0, 10.0, flare=0.90, cx=-51.0, cy=-4.0)
    s_r = _beveled_slot_cutter(7.6, 36.0, 0.0, 10.0, flare=0.90, cx=51.0, cy=-4.0)
    solid = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all(parts) - (s_l + s_r)))
    return _ground_manifold(solid, center_xy=True)


def c016_p01_wave_scroll_toga_pin() -> mf.Manifold:
    """Sculpted Aegean crashing wave-curl spiral toga pin w/ pearl beads & rear Ø8x2mm magnet."""
    t = np.linspace(0.0, 2.3 * math.pi, 18)
    pts = [(-22.0 + 36.0 * (i / 17.0) * 0.45 + (15.0 - 11.0 * i / 17.0) * math.cos(a), (14.0 - 10.5 * i / 17.0) * math.sin(a)) for i, a in enumerate(t)]
    wave = _sculpted_scroll_ribbon(pts, np.linspace(5.2, 1.8, 18), z_foot=2.2, z_peak=8.0, sharpness=0.58, n_s=52, n_u=18, name="pos_wp")
    base = _beveled_poly(_circle_poly(0.0, 0.0, 20.0, 15.0, 44), z_thick=4.6, bevel=1.0, name="pos_wp_b")
    pearls = union_all([make_domed_bead_mm(px, py, 3.2, 3.2, z_base=2.0, z_foot=5.2, z_peak=8.6, n_ang=20, n_rad=7) for px, py in [(-10.0, -5.0), (2.0, 0.0), (11.0, 4.0)]])
    solid = clip_flat_back_mm(base + wave + pearls)
    solid = apply_magnet_pocket(solid, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground_manifold(solid, center_xy=True)


def c016_p02_sea_star_armor_stud() -> mf.Manifold:
    """Sculpted 5-arm starfish tunic stud w/ beaded ridges & rear Ø6x2mm magnet pocket."""
    star = make_radial_star_mm(0.0, 0.0, 5, 19.0, 19.0, 8.0, z_base=0.0, z_skirt=2.6, z_valley=5.4, z_apex=8.4, phase_deg=90.0, name="pos_star")
    beads = [make_domed_bead_mm(0.0, 0.0, 3.6, 3.6, z_base=3.0, z_foot=6.8, z_peak=9.2, n_ang=20, n_rad=7)]
    for k in range(5):
        a = math.radians(90.0 + k * 72.0)
        for rr in (7.5, 12.5):
            beads.append(make_domed_bead_mm(rr * math.cos(a), rr * math.sin(a), 2.0, 2.0, z_base=2.0, z_foot=5.2, z_peak=7.6, n_ang=16, n_rad=6))
    solid = _enforce_exact_x_symmetry(clip_flat_back_mm(star + union_all(beads)))
    solid = apply_magnet_pocket(solid, cx=0.0, cy=0.0, dia=6.2, depth=2.0)
    return _ground_manifold(solid, center_xy=True)


def c016_p03_ocean_crest_bracer_ring() -> mf.Manifold:
    """Curved fluted wave-band wrist cuff w/ mini-trident relief & 2 underside elastic bridges."""
    slab = _chamfered_box(86.0, 44.0, 5.2, bevel=1.2, cx=0.0, cy=0.0, z0=0.0)
    w_r = _sculpted_scroll_ribbon([(6.0, 0.0), (20.0, 8.0), (34.0, -6.0), (41.0, 4.0)], [3.6, 3.8, 3.4, 2.6], z_foot=3.0, z_peak=7.8, n_s=36, n_u=16, name="pos_brw")
    tri_c = _beveled_bar_2d((0.0, -14.0), (0.0, 15.0), width=4.0, z_thick=8.2, bevel=0.7)
    tri_s = mirror_x_union(_sculpted_scroll_ribbon([(0.0, -4.0), (9.0, 0.0), (10.0, 13.0)], [2.8, 2.6, 1.4], z_foot=3.2, z_peak=8.2, n_s=24, n_u=14, name="pos_brt"))
    flat = clip_flat_back_mm(slab + mirror_x_union(w_r) + tri_c + tri_s)
    brs = [
        _make_clean_underside_bridge(-25.0, 0.0, tun_w=15.0, tun_h=2.8, length=10.5, axis="x", base_embed=1.6),
        _make_clean_underside_bridge(25.0, 0.0, tun_w=15.0, tun_h=2.8, length=10.5, axis="x", base_embed=1.6),
    ]
    curved = apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=47.0, r_vert=None, bridges=None, max_edge_mm=2.1)
    return _ground_manifold(_enforce_exact_x_symmetry(curved), center_xy=True)


# ===========================================================================
# C017 — ZEUS (King of the Olympians — Hades / Hades II)
# ===========================================================================
def c017_h01_seven_bolt_thundercloud_crown() -> mf.Manifold:
    """Curved jagged 7-bolt thundercloud King-of-Olympus crown w/ billowing stormcloud brow & 3 MW_66 bridges."""
    parts: list[mf.Manifold] = []
    # Heavy royal fluted Olympian base band across X = -92..+92
    xs = np.linspace(-92.0, 92.0, 17)
    ys = 9.0 * np.cos(0.5 * math.pi * xs / 92.0)
    parts.append(_sculpted_scroll_ribbon(np.column_stack([xs, ys]), 6.4 - 1.5 * np.abs(xs / 92.0), z_foot=2.2, z_peak=7.2, fluted=True, n_s=76, n_u=22, name="zeus_band"))

    # Billowing sculpted thundercloud puffs layered along the brow rim!
    cloud_specs = [
        (0.0, 11.0, 13.5, 9.5, 9.2),
        (16.0, 10.0, 11.0, 8.2, 8.6),
        (32.0, 8.5, 10.2, 7.6, 8.2),
        (48.0, 6.5, 9.2, 7.0, 7.8),
        (64.0, 4.0, 8.2, 6.2, 7.4),
        (78.0, 1.5, 7.0, 5.4, 7.0),
    ]
    for cx, cy, rx, ry, zp in cloud_specs:
        puff = make_domed_bead_mm(cx, cy, rx, ry, z_base=0.0, z_foot=2.8, z_peak=zp, n_ang=26, n_rad=9)
        parts.append(puff if cx == 0.0 else mirror_x_union(puff))

    # 7 Dramatic Jagged Faceted Lightning-Bolt Spires radiating like a Storm-King's Royal Diadem!
    # Center tallest bolt (bolt #4 of 7)
    ctr_bolt = _sculpted_lightning_bolt(
        [(0.0, 8.0), (-4.5, 28.0), (4.5, 44.0), (-2.5, 62.0), (0.0, 78.0)],
        [7.2, 6.2, 5.4, 3.8, 1.2],
        z_base=0.0, z_foot=2.8, z_ridge=10.0, name="zeus_b0",
    )
    # Mirror-symmetrize center spire cleanly via paired symmetric double-zigzag crown bolt!
    ctr_bolt_s = _sculpted_scroll_ribbon([(0.0, 8.0), (0.0, 38.0), (0.0, 78.0)], [6.8, 5.4, 1.4], z_foot=2.6, z_peak=10.2, sharpness=0.78, n_s=44, n_u=18, name="zeus_b0s")
    ctr_zig_r = _sculpted_lightning_bolt([(0.0, 18.0), (9.5, 34.0), (3.5, 52.0), (0.0, 72.0)], [4.2, 4.0, 3.0, 1.2], z_base=0.0, z_foot=2.6, z_ridge=9.6, name="zeus_b0r")
    parts.extend([ctr_bolt_s, mirror_x_union(ctr_zig_r)])

    # 3 pairs of radiating angled jagged lightning bolts (left & right -> 1 + 6 = 7 majestic bolts!)
    bolt_pairs = [
        ([(20.0, 8.0), (24.0, 28.0), (34.0, 38.0), (32.0, 56.0), (40.0, 68.0)], [5.6, 4.8, 4.2, 3.2, 1.2], 9.4),
        ([(44.0, 5.0), (54.0, 22.0), (64.0, 28.0), (68.0, 44.0), (78.0, 52.0)], [5.0, 4.4, 3.8, 2.8, 1.2], 8.8),
        ([(68.0, 2.0), (80.0, 14.0), (88.0, 16.0), (96.0, 28.0)], [4.4, 3.8, 3.0, 1.2], 8.2),
    ]
    for idx, (bpts, bhws, zr) in enumerate(bolt_pairs):
        parts.append(mirror_x_union(_sculpted_lightning_bolt(bpts, bhws, z_base=0.0, z_foot=2.4, z_ridge=zr, name=f"zeus_bp{idx}")))

    # Central Olympian royal brow diamond gem
    parts.append(make_beveled_diamond_bezel_mm(0.0, 12.0, 10.0, 12.5, 6.8, 8.8, 3.6, 4.8, z_base=2.0, z_skirt=5.0, z_ridge=11.0, z_groove=7.8))
    parts.append(make_faceted_diamond_gem_mm(0.0, 12.0, 3.8, 5.0, z_base=5.4, z_girdle=9.0, z_apex=12.6))

    flat = clip_flat_back_mm(union_all(parts))
    brs = [
        _make_clean_underside_bridge(0.0, 9.0, tun_w=10.4, tun_h=2.7, length=9.5, axis="y", base_embed=1.8),
        _make_clean_underside_bridge(-54.0, 5.0, tun_w=10.4, tun_h=2.7, length=9.5, axis="y", base_embed=1.8),
        _make_clean_underside_bridge(54.0, 5.0, tun_w=10.4, tun_h=2.7, length=9.5, axis="y", base_embed=1.8),
    ]
    curved = apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=84.0, r_vert=132.0, bridges=None, max_edge_mm=2.2)
    return _ground_manifold(_enforce_exact_x_symmetry(curved), center_xy=True)


def c017_h02_eagle_thunderbolt_chest_clasp() -> mf.Manifold:
    """Sculpted imperial Olympian eagle-wings & dual-ended thunderbolt chest clasp (flat Z=0, symmetric)."""
    parts: list[mf.Manifold] = []
    # Heraldic imperial center shield plate
    parts.append(_beveled_poly(_circle_poly(0.0, 0.0, 26.0, 28.0, 48), z_thick=6.2, bevel=1.4, name="zeus_ec_disc"))
    parts.append(_sculpted_oval_ring(0.0, 0.0, 20.0, 22.0, 27.5, 29.5, z_foot=2.4, z_rim=9.0, z_floor=6.4, n_seg=64, n_u=18, fluted=True, name="zeus_ec_ring"))

    # Majestic 5-feather imperial eagle wings outstretched symmetrically to X = +/- 62 mm!
    w_r: list[mf.Manifold] = []
    # Wing shoulder bar tying feathers monolithically to shield
    w_r.append(_sculpted_scroll_ribbon([(14.0, 14.0), (34.0, 20.0), (54.0, 26.0)], [6.4, 5.8, 3.6], z_foot=2.2, z_peak=8.6, fluted=True, n_s=36, n_u=18, name="zeus_ws"))
    for k, (L, W, cx, ang, tx, ty, zp) in enumerate([
        (54.0, 12.2, -5.0, -76.0, 14.0, 16.0, 8.6),
        (50.0, 11.6, -4.0, -86.0, 14.0, 9.0, 8.2),
        (44.0, 11.0, -3.5, -97.0, 14.0, 2.0, 7.8),
        (36.0, 10.2, -2.5, -108.0, 12.0, -5.0, 7.4),
        (28.0, 9.2, -2.0, -120.0, 10.0, -12.0, 7.0),
    ]):
        f = _sculpted_feather_blade(length=L, width=W, curve_x=cx, z_foot=2.0, z_peak=zp, n_s=34, n_u=16, name=f"zeus_ef{k}")
        w_r.append(f.rotate([0.0, 0.0, ang]).translate([tx, ty, 0.0]))
    parts.append(mirror_x_union(union_all(w_r)))

    # Bold central vertical Dual-Ended Olympian Thunderbolt piercing the eagle breastplate!
    parts.append(_sculpted_scroll_ribbon([(0.0, -38.0), (0.0, 0.0), (0.0, 38.0)], [2.0, 7.2, 2.0], z_foot=3.2, z_peak=10.6, sharpness=0.76, n_s=44, n_u=18, name="zeus_eb_core"))
    bolt_f_r = _sculpted_lightning_bolt([(0.0, 4.0), (11.0, 14.0), (5.0, 24.0), (12.0, 32.0), (0.0, 39.0)], [4.2, 3.8, 3.4, 2.6, 1.2], z_base=2.0, z_foot=4.8, z_ridge=10.4, name="zeus_eb_t")
    bolt_b_r = _sculpted_lightning_bolt([(0.0, -4.0), (11.0, -14.0), (5.0, -24.0), (12.0, -32.0), (0.0, -39.0)], [4.2, 3.8, 3.4, 2.6, 1.2], z_base=2.0, z_foot=4.8, z_ridge=10.4, name="zeus_eb_b")
    parts.append(mirror_x_union(bolt_f_r + bolt_b_r))

    # Radiant solar-gold central gem bezel
    parts.append(make_beveled_diamond_bezel_mm(0.0, 0.0, 11.0, 13.0, 7.6, 9.2, 4.2, 5.2, z_base=3.0, z_skirt=6.6, z_ridge=11.6, z_groove=8.6))
    parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 4.3, 5.3, z_base=6.0, z_girdle=9.6, z_apex=12.8))

    solid = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all(parts)))
    solid = apply_brooch_pin_channel(solid, cx=0.0, cy=0.0, length=32.5, width=5.6, depth=1.85, angle_deg=0.0)
    solid = apply_magnet_pocket(solid, cx=-14.0, cy=0.0, dia=8.2, depth=2.1)
    solid = apply_magnet_pocket(solid, cx=14.0, cy=0.0, dia=8.2, depth=2.1)
    return _ground_manifold(solid, center_xy=True)


def c017_h03_fluted_lightning_bicep_armlet() -> mf.Manifold:
    """Openwork twin-rail forked-lightning Olympian bicep cuff (print 2x) w/ pierced storm windows & 2 underside strap bridges."""
    parts: list[mf.Manifold] = []
    # 1. Twin parallel fluted Olympian storm-rails (Y=+18 & Y=-18) leaving 2 HUGE PIERCED OPENWORK windows (ZERO diamond slab!)
    top_rail = [(-66.0, 14.0), (-36.0, 18.0), (0.0, 22.0), (36.0, 18.0), (66.0, 14.0)]
    bot_rail = [(-66.0, -14.0), (-36.0, -18.0), (0.0, -22.0), (36.0, -18.0), (66.0, -14.0)]
    parts.append(_sculpted_scroll_ribbon(top_rail, [4.6, 5.2, 5.8, 5.2, 4.6], z_foot=2.0, z_peak=8.6, fluted=True, n_s=60, n_u=18, name="zeus_arm_t"))
    parts.append(_sculpted_scroll_ribbon(bot_rail, [4.6, 5.2, 5.8, 5.2, 4.6], z_foot=2.0, z_peak=8.6, fluted=True, n_s=60, n_u=18, name="zeus_arm_b"))

    # Central storm-gem hub & flanking solid vertical bridge stanchions at X = +/-40 (anchoring rear 20mm bridges cleanly!)
    hub_poly = _ensure_ccw(np.array([[0.0, 28.0], [-18.0, 18.0], [-18.0, -18.0], [0.0, -28.0], [18.0, -18.0], [18.0, 18.0]], dtype=np.float64))
    parts.append(_beveled_poly(hub_poly, z_thick=5.8, bevel=1.3, bot_bevel=0.45, name="zeus_arm_hub"))
    stanch_r = _beveled_poly(np.array([[34.0, 20.0], [48.0, 20.0], [48.0, -20.0], [34.0, -20.0]], dtype=np.float64), z_thick=5.4, bevel=1.0, bot_bevel=0.4, name="zeus_arm_st")
    endcap_r = _beveled_bar_2d((64.0, -16.0), (64.0, 16.0), width=7.2, z_thick=6.2, bevel=0.85)
    parts.append(mirror_x_union(stanch_r + endcap_r))

    # 2. Live jagged horizontal lightning bolt racing through the open windows + 4 Dramatic Projecting Forked Bolt-Wings!
    zig_r = _sculpted_lightning_bolt([(8.0, 0.0), (22.0, 9.0), (34.0, -8.0), (50.0, 8.0), (74.0, 0.0)], [4.6, 4.4, 4.2, 4.0, 1.6], z_base=0.0, z_foot=3.2, z_ridge=9.8, name="zeus_arm_z")
    spur_hi = _sculpted_lightning_bolt([(16.0, 18.0), (32.0, 36.0), (46.0, 30.0), (64.0, 42.0)], [4.6, 4.0, 3.4, 1.4], z_base=0.0, z_foot=2.8, z_ridge=9.4, name="zeus_arm_sh")
    spur_lo = _sculpted_lightning_bolt([(16.0, -18.0), (32.0, -34.0), (46.0, -28.0), (60.0, -38.0)], [4.4, 3.8, 3.2, 1.4], z_base=0.0, z_foot=2.8, z_ridge=9.2, name="zeus_arm_sl")
    parts.append(mirror_x_union(zig_r + spur_hi + spur_lo))

    # 3. Central proud faceted storm-diamond bezel & cloud studs
    parts.append(make_beveled_diamond_bezel_mm(0.0, 0.0, 13.5, 19.5, 9.2, 13.6, 4.8, 7.0, z_base=2.4, z_skirt=5.6, z_ridge=11.4, z_groove=8.0))
    parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 5.0, 7.2, z_base=5.6, z_girdle=9.6, z_apex=13.4))
    parts.append(mirror_x_union(make_domed_bead_mm(41.0, 0.0, 4.8, 4.8, z_base=2.4, z_foot=6.2, z_peak=10.2, n_ang=20, n_rad=7)))

    flat = clip_flat_back_mm(union_all(parts))
    brs = [
        _make_clean_underside_bridge(-41.0, 0.0, tun_w=20.0, tun_h=3.2, length=11.0, axis="x", base_embed=1.8),
        _make_clean_underside_bridge(41.0, 0.0, tun_w=20.0, tun_h=3.2, length=11.0, axis="x", base_embed=1.8),
    ]
    curved = apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=58.0, r_vert=None, bridges=None, max_edge_mm=2.2)
    return _ground_manifold(_enforce_exact_x_symmetry(curved), center_xy=True)


def c017_p01_thunderbolt_cufflink_stud() -> mf.Manifold:
    """Sharp faceted zigzag lightning-bolt cufflink/tunic stud w/ rear magnet + stitch tunnel."""
    b_l = _sculpted_lightning_bolt([(0.0, -28.0), (8.0, -10.0), (-6.0, 6.0), (7.0, 20.0), (0.0, 29.0)], [2.2, 5.2, 5.8, 4.6, 1.4], z_base=0.0, z_foot=3.2, z_ridge=8.2, name="zeus_cf")
    # Symmetric double-bolt heraldic stud
    parts = [
        _sculpted_scroll_ribbon([(0.0, -26.0), (0.0, 0.0), (0.0, 26.0)], [2.6, 6.4, 2.6], z_foot=2.4, z_peak=7.8, sharpness=0.72, n_s=36, n_u=16, name="zeus_cf_c"),
        mirror_x_union(_sculpted_lightning_bolt([(0.0, -24.0), (11.0, -8.0), (5.0, 8.0), (11.0, 18.0), (0.0, 27.0)], [2.4, 3.8, 3.6, 2.8, 1.2], z_base=0.0, z_foot=2.8, z_ridge=8.4, name="zeus_cf_s")),
    ]
    solid = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all(parts)))
    solid = apply_magnet_pocket(solid, cx=0.0, cy=0.0, dia=6.2, depth=2.0)
    solid = apply_recessed_stitch_tunnel(solid, cx=0.0, cy=-10.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.2, tunnel_h=1.35, pocket_len=1.8, axis="x")
    return _ground_manifold(solid, center_xy=True)


def c017_p02_cloud_meander_belt_plaque() -> mf.Manifold:
    """Sculpted stormcloud-scroll & lightning-meander waist plaque w/ twin rear stitch tunnels."""
    base = _chamfered_box(60.0, 38.0, 6.2, bevel=1.1, cx=0.0, cy=0.0, z0=0.0)
    clouds = union_all([make_domed_bead_mm(cx, 0.0, rx, ry, z_base=3.0, z_foot=5.8, z_peak=8.8, n_ang=22, n_rad=8) for cx, rx, ry in [(-18.0, 8.5, 6.8), (0.0, 11.5, 8.8), (18.0, 8.5, 6.8)]])
    rims = _beveled_bar_2d((-26.0, 15.0), (26.0, 15.0), width=3.4, z_thick=2.2, bevel=0.45, z_base=5.6) + \
           _beveled_bar_2d((-26.0, -15.0), (26.0, -15.0), width=3.4, z_thick=2.2, bevel=0.45, z_base=5.6)
    solid = _enforce_exact_x_symmetry(clip_flat_back_mm(base + clouds + rims))
    solid = apply_recessed_stitch_tunnel(solid, cx=-16.0, cy=0.0, bar_width=3.2, bar_thick=1.2, tunnel_w=2.6, tunnel_h=1.5, pocket_len=2.2, axis="y")
    solid = apply_recessed_stitch_tunnel(solid, cx=16.0, cy=0.0, bar_width=3.2, bar_thick=1.2, tunnel_w=2.6, tunnel_h=1.5, pocket_len=2.2, axis="y")
    return _ground_manifold(solid, center_xy=True)


def c017_p03_olympian_mantle_bolt_pin() -> mf.Manifold:
    """Circular sun-ring mantle fibula pierced by central storm-bolt w/ rear 25mm brooch channel + magnet."""
    disc = _beveled_poly(_circle_poly(0.0, 0.0, 26.0, 26.0, 48), z_thick=5.8, bevel=1.2, name="zeus_mp_d")
    ring = _sculpted_oval_ring(0.0, 0.0, 21.0, 21.0, 28.0, 28.0, z_foot=2.2, z_rim=8.6, z_floor=6.0, n_seg=56, n_u=16, fluted=True, name="zeus_mp_r")
    star = make_radial_star_mm(0.0, 0.0, 8, 22.0, 14.0, 7.5, z_base=3.0, z_skirt=5.6, z_valley=7.6, z_apex=10.2, name="zeus_mp_st")
    solid = _enforce_exact_x_symmetry(clip_flat_back_mm(disc + ring + star))
    solid = apply_brooch_pin_channel(solid, cx=0.0, cy=0.0, length=26.0, width=5.4, depth=1.8, angle_deg=0.0)
    solid = apply_magnet_pocket(solid, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground_manifold(solid, center_xy=True)


def c017_p04_olympian_storm_forearm_bracer() -> mf.Manifold:
    """Curved Olympian golden wrist/forearm storm-gauntlet plate w/ thundercloud dome studs & 2 underside strap bridges."""
    poly = _ensure_ccw(_subdivide_polygon(np.array([
        [-42.0, -34.0], [0.0, -40.0], [42.0, -34.0],
        [46.0, 0.0], [42.0, 34.0], [0.0, 40.0], [-42.0, 34.0], [-46.0, 0.0],
    ], dtype=np.float64), max_edge=4.0))
    slab = _beveled_poly(poly, z_thick=5.6, bevel=1.4, bot_bevel=0.4, name="zeus_fb_s")
    rims = _sculpted_scroll_ribbon([(-36.0, 28.0), (0.0, 32.0), (36.0, 28.0)], [3.6, 4.2, 3.6], z_foot=2.0, z_peak=8.4, fluted=True, n_s=44, n_u=18, name="zeus_fb_t") + \
           _sculpted_scroll_ribbon([(-36.0, -28.0), (0.0, -32.0), (36.0, -28.0)], [3.6, 4.2, 3.6], z_foot=2.0, z_peak=8.4, fluted=True, n_s=44, n_u=18, name="zeus_fb_b")
    bolt_c = _sculpted_scroll_ribbon([(0.0, -28.0), (0.0, 0.0), (0.0, 28.0)], [2.8, 6.4, 2.8], z_foot=2.0, z_peak=9.8, sharpness=0.72, n_s=36, n_u=16, name="zeus_fb_bc")
    bolt_r = _sculpted_lightning_bolt([(0.0, -22.0), (14.0, -6.0), (8.0, 8.0), (16.0, 20.0), (0.0, 26.0)], [3.0, 3.8, 3.6, 3.0, 1.8], z_base=0.0, z_foot=5.2, z_ridge=9.6, name="zeus_fb_br")
    clouds = mirror_x_union(make_domed_bead_mm(28.0, 0.0, 7.2, 10.5, z_base=0.0, z_foot=5.6, z_peak=9.4, n_ang=22, n_rad=8))
    flat = clip_flat_back_mm(slab + rims + bolt_c + mirror_x_union(bolt_r) + clouds)
    brs = [
        _make_clean_underside_bridge(0.0, 20.0, tun_w=18.0, tun_h=3.0, length=10.5, axis="y", base_embed=1.8),
        _make_clean_underside_bridge(0.0, -20.0, tun_w=18.0, tun_h=3.0, length=10.5, axis="y", base_embed=1.8),
    ]
    curved = apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=48.0, r_vert=None, bridges=None, max_edge_mm=2.2)
    return _ground_manifold(curved, center_xy=True)


# ===========================================================================
# C018 — ACHILLES & PATROCLUS (Shades of the Underworld — Hades)
# ===========================================================================
def c018_h01_achilles_myrmidon_plume_band() -> mf.Manifold:
    """Achilles's curved bronze Myrmidon twin-plume helm-crest headband w/ Greek meander inlay & 3 MW_66 bridges."""
    parts: list[mf.Manifold] = []
    # Arched Myrmidon bronze brow-band with classic Spartan nasal chevron at X=0
    xs = np.linspace(-84.0, 84.0, 17)
    ys = 8.0 * np.cos(0.5 * math.pi * xs / 84.0) - 5.0 * np.exp(-(xs / 18.0) ** 2)
    hws = 6.2 - 1.5 * np.abs(xs / 84.0)
    parts.append(_sculpted_scroll_ribbon(np.column_stack([xs, ys]), hws, z_foot=2.2, z_peak=7.0, fluted=True, n_s=76, n_u=22, name="ach_band"))

    # Twin heroic sweeping Myrmidon helm-crest bronze plume wings arching dramatically from center temple!
    plume_r: list[mf.Manifold] = []
    # Primary sweeping Corinthian crest-holder spine arch
    spine_pts = [(4.0, 8.0), (16.0, 22.0), (34.0, 32.0), (54.0, 34.0), (72.0, 26.0), (82.0, 14.0)]
    plume_r.append(_sculpted_scroll_ribbon(spine_pts, [4.8, 5.2, 5.0, 4.6, 3.8, 2.4], z_foot=2.0, z_peak=7.6, fluted=True, n_s=54, n_u=20, name="ach_psp"))
    # 6 Bold Fanned Corinthian Horsehair Plume Blades projecting PROUD (+18..30 mm ABOVE spine, z_peak=9.2..10.2 > spine 7.6)!
    for k, (L, W, cx, ang, tx, ty, zp) in enumerate([
        (38.0, 11.4, 6.0, -8.0, 12.0, 18.0, 10.2),
        (42.0, 11.8, 7.0, -22.0, 24.0, 26.0, 10.0),
        (42.0, 11.6, 7.5, -38.0, 36.0, 31.0, 9.8),
        (40.0, 11.2, 7.0, -54.0, 48.0, 33.0, 9.6),
        (36.0, 10.6, 6.5, -72.0, 62.0, 30.0, 9.4),
        (30.0, 9.8, 5.5, -90.0, 74.0, 22.0, 9.2),
    ]):
        f = _sculpted_feather_blade(length=L, width=W, curve_x=cx, z_foot=2.2, z_peak=zp, n_s=34, n_u=16, name=f"ach_pf{k}")
        plume_r.append(f.rotate([0.0, 0.0, ang]).translate([tx, ty, 0.0]))
    # Structural diagonal brace tying plume arch rigidly back down to brow band
    plume_r.append(_beveled_bar_2d((34.0, 6.0), (42.0, 32.0), width=5.6, z_thick=6.0, bevel=0.8))
    plume_r.append(_beveled_bar_2d((64.0, 4.0), (70.0, 26.0), width=5.0, z_thick=5.8, bevel=0.8))
    parts.append(mirror_x_union(union_all(plume_r)))

    # Central vertical spear-point brow boss & Spartan shield rivets
    parts.append(make_beveled_diamond_bezel_mm(0.0, 6.0, 9.6, 15.0, 6.6, 10.6, 3.4, 5.8, z_base=0.0, z_skirt=2.8, z_ridge=9.4, z_groove=6.4))
    parts.append(make_faceted_diamond_gem_mm(0.0, 6.0, 3.6, 6.0, z_base=3.4, z_girdle=7.4, z_apex=10.8))
    for rx in (24.0, 52.0):
        parts.append(mirror_x_union(make_domed_bead_mm(rx, 6.5, 3.2, 3.2, z_base=1.5, z_foot=5.2, z_peak=8.4, n_ang=20, n_rad=7)))

    flat = clip_flat_back_mm(union_all(parts))
    brs = [
        _make_clean_underside_bridge(0.0, 5.0, tun_w=10.4, tun_h=2.7, length=9.2, axis="y", base_embed=1.8),
        _make_clean_underside_bridge(-52.0, 4.0, tun_w=10.4, tun_h=2.7, length=9.2, axis="y", base_embed=1.8),
        _make_clean_underside_bridge(52.0, 4.0, tun_w=10.4, tun_h=2.7, length=9.2, axis="y", base_embed=1.8),
    ]
    curved = apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=82.0, r_vert=130.0, bridges=None, max_edge_mm=2.2)
    return _ground_manifold(_enforce_exact_x_symmetry(curved), center_xy=True)


def c018_h02_achilles_lion_spear_medallion() -> mf.Manifold:
    """Achilles's curved Spartan bronze Lion-and-Crossed-Spears pectoral cuirass medallion w/ flared wing-tabs & 2 strap bridges."""
    parts: list[mf.Manifold] = []
    # Dramatic Flared Spartan Pectoral Winged Heater-Shield Cuirass Plaque (wide winged shoulder tabs + narrow waisted warrior keel!)
    shield_pts = _ensure_ccw(_subdivide_polygon(np.array([
        [0.0, 34.0], [-20.0, 40.0], [-42.0, 46.0], [-60.0, 36.0], [-52.0, 16.0],
        [-38.0, 4.0], [-28.0, -30.0], [-14.0, -50.0], [0.0, -68.0],
        [14.0, -50.0], [28.0, -30.0], [38.0, 4.0], [52.0, 16.0],
        [60.0, 36.0], [42.0, 46.0], [20.0, 40.0],
    ], dtype=np.float64), max_edge=3.5))
    parts.append(_beveled_poly(shield_pts, z_thick=5.8, bevel=1.5, bot_bevel=0.45, name="ach_m_disc"))
    # Fluted Spartan bronze pectoral chevron rim molding tracing the winged cuirass!
    rim_r = [(0.0, 32.0), (20.0, 38.0), (42.0, 43.0), (56.0, 34.0), (48.0, 15.0), (35.0, 4.0), (26.0, -28.0), (12.0, -48.0), (0.0, -64.0)]
    parts.append(mirror_x_union(_sculpted_scroll_ribbon(rim_r, [4.6, 4.8, 5.0, 4.8, 4.6, 4.8, 4.6, 4.4, 4.8], z_foot=2.4, z_peak=9.2, fluted=True, n_s=60, n_u=18, name="ach_m_rim")))

    # Twin Dramatic Wide-Flared Crossed Bronze Myrmidon Spears piercing boldly outside the cuirass!
    sp_r = _sculpted_scroll_ribbon([(-48.0, -60.0), (0.0, 0.0), (56.0, 68.0)], [3.6, 4.8, 1.4], z_foot=2.2, z_peak=9.0, sharpness=0.72, n_s=48, n_u=18, name="ach_m_sp")
    ang_sp = math.degrees(math.atan2(128.0, 104.0))
    sp_head = make_faceted_diamond_gem_mm(0.0, 0.0, 8.6, 17.5, z_base=0.0, z_girdle=5.0, z_apex=10.0).rotate([0.0, 0.0, ang_sp - 90.0]).translate([56.0, 68.0, 0.0])
    sp_butt = make_faceted_diamond_gem_mm(0.0, 0.0, 5.6, 10.6, z_base=0.0, z_girdle=4.4, z_apex=8.6).rotate([0.0, 0.0, ang_sp + 90.0]).translate([-48.0, -60.0, 0.0])
    parts.append(mirror_x_union(sp_r + sp_head + sp_butt))

    # Stylized Geometric Roaring Myrmidon Lion Head Relief (12 sculpted radiating mane locks + crisp open-carved eyes!)
    for k in range(12):
        deg = k * 30.0 + 15.0
        parts.append(_faceted_radial_spike(16.0, 35.0, deg, base_half_w=5.8, z_thick=8.2, z_peak=10.6, z_base=3.0).translate([0.0, 2.0, 0.0]))
    lion_face = _ensure_ccw(np.array([
        [0.0, 24.0], [-16.0, 16.0], [-18.0, 0.0], [-12.0, -16.0], [0.0, -22.0],
        [12.0, -16.0], [18.0, 0.0], [16.0, 16.0],
    ], dtype=np.float64))
    parts.append(make_prism_from_rings([lion_face, lion_face * 0.92, lion_face * 0.48], [3.6, 8.2, 12.6], close_bot_pt=[0.0, 2.0, 3.6], close_top_pt=[0.0, 4.0, 13.8], name="ach_lion_head"))
    n_L = [(0.0, 18.0), (-5.5, 6.0), (-4.5, -8.0), (0.0, -14.0)]
    parts.append(clip_flat_back_mm(build_sculpted_ribbon_mm(n_L, [(-x, y) for x, y in n_L], prof_baroque_keel(z_foot=7.8, z_peak_fn=13.8, sharpness=0.68), n_s=32, n_u=16, z_base=3.6, name="ach_lnose")))
    parts.append(mirror_x_union(make_domed_bead_mm(7.0, -8.0, 5.2, 4.2, z_base=5.0, z_foot=9.2, z_peak=13.0, n_ang=20, n_rad=7)))
    parts.append(mirror_x_union(make_domed_bead_mm(13.0, 19.0, 5.0, 5.0, z_base=4.0, z_foot=8.0, z_peak=11.4, n_ang=20, n_rad=7)))
    eye_cut = mirror_x_union(_beveled_poly(np.array([[4.0, 6.0], [13.0, 10.0], [11.5, 3.0], [5.0, 2.5]], dtype=np.float64), z_thick=9.0, bevel=0.45, z_base=9.2, bot_bevel=0.0, name="ach_leye"))

    flat = clip_flat_back_mm(union_all(parts) - eye_cut)
    brs = [
        _make_clean_underside_bridge(-20.0, 4.0, tun_w=16.0, tun_h=3.0, length=11.0, axis="x", base_embed=1.8),
        _make_clean_underside_bridge(20.0, 4.0, tun_w=16.0, tun_h=3.0, length=11.0, axis="x", base_embed=1.8),
    ]
    curved = apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=110.0, r_vert=145.0, bridges=None, max_edge_mm=2.2)
    return _ground_manifold(_enforce_exact_x_symmetry(curved), center_xy=True)


def c018_h03_patroclus_laurel_tear_vial_fibula() -> mf.Manifold:
    """Patroclus's pierced twin-laurel & tear-vial memorial cloak fibula (flat Z=0, symmetric)."""
    parts: list[mf.Manifold] = []
    # Openwork circular bronze memorial wreath ring (pierced openwork!)
    parts.append(_sculpted_oval_ring(0.0, 0.0, 32.0, 34.0, 40.5, 42.5, z_foot=2.2, z_rim=8.6, z_floor=6.0, n_seg=76, n_u=20, fluted=True, name="pat_ring"))
    # Overlapping sculpted twin bronze laurel branches climbing symmetrically around outer wreath!
    lu = build_laurel_leaf_blade(length_mm=22.0, width_mm=9.4, z_peak=7.4)
    br_r: list[mf.Manifold] = []
    for deg in (-64.0, -34.0, -4.0, 26.0, 56.0):
        rad = math.radians(deg)
        lx, ly = 36.5 * math.cos(rad), 38.5 * math.sin(rad)
        br_r.append(lu.rotate([0.0, 0.0, deg + 18.0]).translate([lx, ly, 0.0]))
        br_r.append(lu.scale([0.84, 0.84, 0.94]).rotate([0.0, 0.0, deg - 22.0]).translate([lx * 0.96, ly * 0.96, 0.0]))
        br_r.append(make_domed_bead_mm(39.0 * math.cos(rad), 41.0 * math.sin(rad), 2.8, 2.8, z_base=0.0, z_foot=3.2, z_peak=8.4, n_ang=18, n_rad=7))
    parts.append(mirror_x_union(union_all(br_r)))

    # Sculpted Memorial Tear-Vial (Lacrymatory) suspended in the pierced openwork center by twin filigree bars!
    parts.append(_beveled_bar_2d((-35.0, 0.0), (35.0, 0.0), width=5.6, z_thick=6.2, bevel=0.85))
    parts.append(_beveled_bar_2d((0.0, -38.0), (0.0, 38.0), width=5.6, z_thick=6.2, bevel=0.85))
    # Teardrop memorial vial silhouette (wide rounded teardrop belly at bottom, slender fluted neck + flared stopper lip at top!)
    ang_v = np.linspace(0.0, 2.0 * math.pi, 56, endpoint=False)
    v_pts = []
    for a in ang_v:
        ca, sa = math.cos(a), math.sin(a)
        rx = 16.5 * (1.0 - 0.56 * smoothstep(-0.1, 0.95, sa)) + (4.5 if sa > 0.82 else 0.0)
        ry = 26.0
        v_pts.append([rx * ca, -2.0 + ry * sa])
    vial_poly = _ensure_ccw(np.asarray(v_pts))
    parts.append(_beveled_poly(vial_poly, z_thick=9.8, bevel=2.0, bot_bevel=0.45, name="pat_vial"))
    # Fluted collar ring around tear-vial neck + central crystal tear gem!
    parts.append(_sculpted_scroll_ribbon([(-8.5, 14.0), (0.0, 15.5), (8.5, 14.0)], [2.8, 3.2, 2.8], z_foot=6.2, z_peak=10.8, n_s=28, n_u=16, name="pat_vneck"))
    parts.append(make_beveled_diamond_bezel_mm(0.0, -8.0, 9.5, 13.5, 6.6, 9.6, 3.6, 5.4, z_base=3.0, z_skirt=6.6, z_ridge=11.0, z_groove=8.2))
    parts.append(make_faceted_diamond_gem_mm(0.0, -8.0, 3.7, 5.5, z_base=6.0, z_girdle=9.4, z_apex=12.4))
    # Top memorial star-knot crown finial
    parts.append(make_orthogonal_4pt_star_mm(0.0, 44.0, 8.5, 12.5, 8.5, 3.2, 3.2, z_base=0.0, z_skirt=2.6, z_valley=6.4, z_apex=9.8))

    solid = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all(parts)))
    solid = apply_brooch_pin_channel(solid, cx=0.0, cy=-4.0, length=28.0, width=5.6, depth=1.85, angle_deg=90.0)
    solid = apply_magnet_pocket(solid, cx=0.0, cy=-6.0, dia=8.2, depth=2.1)
    return _ground_manifold(solid, center_xy=True)


def c018_p01_myrmidon_spearhead_buckle() -> mf.Manifold:
    """Bronze Myrmidon rectangular belt buckle w/ raised leaf-spearhead & twin 32mm webbing slots."""
    body = _chamfered_box(88.0, 52.0, 8.2, bevel=1.35, cx=0.0, cy=0.0, z0=0.0)
    spear = make_faceted_diamond_gem_mm(0.0, 0.0, 11.5, 22.0, z_base=3.0, z_girdle=7.4, z_apex=10.6)
    shaft = _beveled_bar_2d((-36.0, 0.0), (36.0, 0.0), width=5.8, z_thick=9.2, bevel=0.8)
    s_l = _beveled_slot_cutter(7.2, 34.0, 0.0, 9.4, flare=0.85, cx=-27.0, cy=0.0)
    s_r = _beveled_slot_cutter(7.2, 34.0, 0.0, 9.4, flare=0.85, cx=27.0, cy=0.0)
    solid = _enforce_exact_x_symmetry(clip_flat_back_mm((body + spear + shaft) - (s_l + s_r)))
    return _ground_manifold(solid, center_xy=True)


def c018_p02_lamellar_strap_clip() -> mf.Manifold:
    """Curved overlapping bronze lamellar scale strap plate w/ twin rivets & underside strap bridge."""
    pts = _ensure_ccw(np.array([
        [-22.0, 26.0], [22.0, 26.0], [24.0, -8.0], [18.0, -22.0], [0.0, -28.0], [-18.0, -22.0], [-24.0, -8.0],
    ], dtype=np.float64))
    base = _beveled_poly(pts, z_thick=5.4, bevel=1.2, name="ach_lam_b")
    ribs = union_all([_beveled_bar_2d((-18.0, ry), (18.0, ry), width=3.4, z_thick=7.4, bevel=0.65) for ry in (14.0, 0.0, -14.0)])
    rivs = mirror_x_union(make_domed_bead_mm(13.0, 18.0, 3.0, 3.0, z_base=2.0, z_foot=5.4, z_peak=8.4, n_ang=18, n_rad=7))
    flat = clip_flat_back_mm(base + ribs + rivs)
    br = _make_clean_underside_bridge(0.0, 2.0, tun_w=16.0, tun_h=2.8, length=10.5, axis="y", base_embed=1.6)
    curved = apply_mw99_dome_wrap(flat + br, r_horiz=72.0, r_vert=None, bridges=None, max_edge_mm=2.1)
    return _ground_manifold(_enforce_exact_x_symmetry(curved), center_xy=True)


def c018_p03_shade_memorial_tunic_pin() -> mf.Manifold:
    """Octagonal bronze rosette tunic pin w/ recessed laurel ring & rear Ø8x2mm magnet pocket."""
    base = _beveled_poly(_circle_poly(0.0, 0.0, 20.0, 20.0, 8), z_thick=6.2, bevel=1.2, name="pat_pin_b")
    ring = _sculpted_oval_ring(0.0, 0.0, 11.0, 11.0, 17.0, 17.0, z_foot=3.2, z_rim=8.2, z_floor=6.0, n_seg=44, n_u=14, fluted=True, name="pat_pin_r")
    gem = make_domed_bead_mm(0.0, 0.0, 6.2, 6.2, z_base=3.0, z_foot=5.8, z_peak=9.0, n_ang=24, n_rad=8)
    solid = _enforce_exact_x_symmetry(clip_flat_back_mm(base + ring + gem))
    solid = apply_magnet_pocket(solid, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground_manifold(solid, center_xy=True)


def c018_p04_achilles_bronze_forearm_vambrace() -> mf.Manifold:
    """Curved Myrmidon bronze forearm vambrace guard w/ central fluted spear keel, Greek studs & 2 underside strap bridges."""
    poly = _ensure_ccw(_subdivide_polygon(np.array([
        [0.0, 56.0], [-32.0, 44.0], [-40.0, 10.0], [-34.0, -40.0], [-20.0, -54.0],
        [0.0, -56.0], [20.0, -54.0], [34.0, -40.0], [40.0, 10.0], [32.0, 44.0],
    ], dtype=np.float64), max_edge=4.0))
    slab = _beveled_poly(poly, z_thick=5.4, bevel=1.4, bot_bevel=0.4, name="ach_vb_s")
    keel = _sculpted_scroll_ribbon([(0.0, -50.0), (0.0, 4.0), (0.0, 52.0)], [4.0, 7.6, 2.8], z_foot=3.4, z_peak=9.8, sharpness=0.72, n_s=48, n_u=18, name="ach_vb_k")
    trim_r = _sculpted_scroll_ribbon([(4.0, 51.0), (28.0, 40.0), (35.0, 8.0), (29.0, -36.0), (16.0, -49.0)], [3.4, 3.6, 3.8, 3.4, 3.0], z_foot=3.2, z_peak=8.2, fluted=True, n_s=44, n_u=16, name="ach_vb_tr")
    rivs = union_all([mirror_x_union(make_domed_bead_mm(22.0, ry, 3.2, 3.2, z_base=2.6, z_foot=5.6, z_peak=8.8, n_ang=18, n_rad=7)) for ry in (-24.0, 4.0, 30.0)])
    flat = _enforce_exact_x_symmetry(clip_flat_back_mm(slab + keel + mirror_x_union(trim_r) + rivs))
    brs = [
        _make_clean_underside_bridge(0.0, 26.0, tun_w=18.0, tun_h=3.0, length=10.5, axis="y", base_embed=1.8),
        _make_clean_underside_bridge(0.0, -26.0, tun_w=18.0, tun_h=3.0, length=10.5, axis="y", base_embed=1.8),
    ]
    curved = apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=48.0, r_vert=None, bridges=None, max_edge_mm=2.2)
    return _ground_manifold(curved, center_xy=True)


# ===========================================================================
# C019 — MOROS & ODYSSEUS (Crossroads — Hades II)
# ===========================================================================
def c019_h01_moros_doom_ribbon_headband() -> mf.Manifold:
    """Moros's curved twin-horned doom-ribbon headband base & fate-scroll brow crest (with twin horn-mount sockets!) w/ 3 MW_66 bridges."""
    parts: list[mf.Manifold] = []
    # Twin interwoven C^2 doom-ribbon brow bands arcing across X = -86..+86!
    xs = np.linspace(-86.0, 86.0, 17)
    y_hi = 10.0 * np.cos(0.5 * math.pi * xs / 86.0) + 4.0
    y_lo = 10.0 * np.cos(0.5 * math.pi * xs / 86.0) - 4.0
    parts.append(_sculpted_scroll_ribbon(np.column_stack([xs, y_hi]), 4.4 - 1.0 * np.abs(xs / 86.0), z_foot=2.2, z_peak=7.2, fluted=True, n_s=72, n_u=20, name="mor_hi"))
    parts.append(_sculpted_scroll_ribbon(np.column_stack([xs, y_lo]), 4.4 - 1.0 * np.abs(xs / 86.0), z_foot=2.2, z_peak=7.0, fluted=True, n_s=72, n_u=20, name="mor_lo"))

    # Central Fate-Scroll & Doom-Eye Brow Spire rising proudly to Y = +56 mm!
    spire_poly = _ensure_ccw(_subdivide_polygon(np.array([
        [0.0, 56.0], [-14.0, 32.0], [-22.0, 12.0], [0.0, -6.0], [22.0, 12.0], [14.0, 32.0],
    ], dtype=np.float64), max_edge=3.0))
    parts.append(_beveled_poly(spire_poly, z_thick=6.4, bevel=1.5, name="mor_spire"))
    # Sculpted doom-ribbon C^2 scrolls curling symmetrically outward from the central fate-eye
    scr_r = _sculpted_scroll_ribbon([(6.0, 14.0), (22.0, 28.0), (38.0, 26.0), (46.0, 14.0), (36.0, 8.0)], [3.4, 3.2, 2.8, 2.4, 1.8], z_foot=2.4, z_peak=8.2, n_s=40, n_u=16, name="mor_scr")
    parts.append(mirror_x_union(scr_r))
    # Fate-Eye central bezel + crimson-gold faceted diamond gem
    parts.append(make_beveled_diamond_bezel_mm(0.0, 18.0, 11.0, 15.0, 7.6, 10.6, 4.0, 5.8, z_base=2.0, z_skirt=5.2, z_ridge=10.0, z_groove=6.8))
    parts.append(make_faceted_diamond_gem_mm(0.0, 18.0, 4.1, 5.9, z_base=5.2, z_girdle=8.4, z_apex=11.8))

    # Twin Reinforced Ornate Horn-Mount Socket Collars at X = +/- 46 mm (ready for Moros's flagged curved organic ram horns!)
    horn_col_r = _sculpted_oval_ring(46.0, 12.0, 6.2, 6.2, 12.8, 12.8, z_foot=2.4, z_rim=10.6, z_floor=7.4, n_seg=40, n_u=18, fluted=True, name="mor_hcol")
    horn_base_r = _beveled_poly(_circle_poly(46.0, 12.0, 11.5, 11.5, 36), z_thick=5.8, bevel=1.0, name="mor_hbase")
    horn_studs = union_all([make_domed_bead_mm(46.0 + 10.0 * math.cos(math.radians(a)), 12.0 + 10.0 * math.sin(math.radians(a)), 2.2, 2.2, z_base=3.0, z_foot=7.8, z_peak=11.0, n_ang=16, n_rad=6) for a in (0.0, 90.0, 180.0, 270.0)])
    parts.append(mirror_x_union(horn_col_r + horn_base_r + horn_studs))

    # Cut Ø8.4 mm dowel/magnet mounting bore centered inside each horn collar socket (for attaching sculpted foam/clay ram horns!)
    horn_bores = mirror_x_union(mf.Manifold.cylinder(8.0, 4.2, 4.2, circular_segments=28).translate([46.0, 12.0, 3.0]))

    flat = clip_flat_back_mm(union_all(parts) - horn_bores)
    brs = [
        _make_clean_underside_bridge(0.0, 10.0, tun_w=10.4, tun_h=2.7, length=9.5, axis="y", base_embed=1.8),
        _make_clean_underside_bridge(-46.0, 10.0, tun_w=10.4, tun_h=2.7, length=9.5, axis="y", base_embed=1.8),
        _make_clean_underside_bridge(46.0, 10.0, tun_w=10.4, tun_h=2.7, length=9.5, axis="y", base_embed=1.8),
    ]
    curved = apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=82.0, r_vert=130.0, bridges=None, max_edge_mm=2.2)
    return _ground_manifold(_enforce_exact_x_symmetry(curved), center_xy=True)


def c019_h02_odysseus_ship_prow_cloak_clasp() -> mf.Manifold:
    """Free-standing sculpted Ithacan Trireme Galley ship-prow, billowing square sail & olive-branch strategist cloak clasp (ZERO round disc!)."""
    parts: list[mf.Manifold] = []
    # Dramatic Sweeping Crescent Bronze Trireme Hull spanning X = -64..+64 with twin high curled swan-neck prows!
    hull_pts = [(-62.0, 14.0), (-56.0, -4.0), (-36.0, -22.0), (0.0, -30.0), (36.0, -22.0), (56.0, -4.0), (62.0, 14.0)]
    parts.append(_sculpted_scroll_ribbon(hull_pts, [3.2, 6.2, 9.2, 11.2, 9.2, 6.2, 3.2], z_foot=2.4, z_peak=10.6, fluted=True, n_s=68, n_u=22, name="ody_hull"))
    # Twin curled sternpost volutes & projecting bronze trireme battle-ram points!
    prow_r = _sculpted_scroll_ribbon([(58.0, 6.0), (66.0, 22.0), (58.0, 32.0), (48.0, 26.0), (52.0, 18.0)], [3.6, 3.4, 2.8, 2.2, 1.6], z_foot=2.2, z_peak=9.6, n_s=36, n_u=16, name="ody_prow")
    ram_r = make_faceted_diamond_gem_mm(60.0, -12.0, 10.5, 5.2, z_base=0.0, z_girdle=4.8, z_apex=9.2)
    # Row of 5 bronze shield bosses mounted along the trireme gunwale
    gun_studs = union_all([make_domed_bead_mm(gx, -24.0 + 0.008 * gx * gx, 4.0, 4.0, z_base=2.0, z_foot=7.2, z_peak=11.4, n_ang=20, n_rad=7) for gx in (-32.0, -16.0, 0.0, 16.0, 32.0)])
    parts.extend([mirror_x_union(prow_r + ram_r), gun_studs])

    # Central Mast, Yardarm & Billowing Curved Square Greek Sail rising into open air (Y = -20..+46 mm)!
    parts.append(_beveled_bar_2d((0.0, -28.0), (0.0, 46.0), width=5.6, z_thick=9.8, bevel=0.85, z_base=0.0))
    parts.append(_beveled_bar_2d((-34.0, 32.0), (34.0, 32.0), width=4.8, z_thick=9.4, bevel=0.8, z_base=0.0))
    sail_pts = _ensure_ccw(_subdivide_polygon(np.array([
        [-30.0, 30.0], [30.0, 30.0], [34.0, 10.0], [26.0, -6.0], [0.0, -12.0], [-26.0, -6.0], [-34.0, 10.0],
    ], dtype=np.float64), max_edge=3.0))
    parts.append(_beveled_poly(sail_pts, z_thick=7.6, bevel=1.8, bot_bevel=0.45, center_peak_add=0.8, name="ody_sail"))
    # Stylized Ithacan 8-ray compass-star emblem standing +2.5..+6.0 mm PROUD above the billowing sail + rigging stays!
    parts.append(make_radial_star_mm(0.0, 11.0, 8, 17.8, 11.2, 5.2, z_base=5.0, z_skirt=9.2, z_valley=11.4, z_apex=14.4, name="ody_sstar"))
    stay_r = _beveled_bar_2d((32.0, 32.0), (52.0, 4.0), width=3.4, z_thick=6.4, bevel=0.6)
    # Sculpted Ithacan olive-branch sprays cradling the ship keel below!
    lu = build_laurel_leaf_blade(length_mm=20.0, width_mm=8.8, z_peak=8.2)
    ol_r = union_all([
        lu.rotate([0.0, 0.0, -112.0]).translate([6.0, -32.0, 0.0]),
        lu.rotate([0.0, 0.0, -96.0]).translate([22.0, -30.0, 0.0]),
        lu.rotate([0.0, 0.0, -76.0]).translate([38.0, -24.0, 0.0]),
    ])
    parts.append(mirror_x_union(stay_r + ol_r))

    solid = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all(parts)))
    solid = apply_brooch_pin_channel(solid, cx=0.0, cy=10.0, length=32.5, width=5.6, depth=1.85, angle_deg=0.0)
    solid = apply_magnet_pocket(solid, cx=-16.0, cy=-20.0, dia=8.2, depth=2.1)
    solid = apply_magnet_pocket(solid, cx=16.0, cy=-20.0, dia=8.2, depth=2.1)
    return _ground_manifold(solid, center_xy=True)


def c019_h03_moros_hourglass_lantern_medallion() -> mf.Manifold:
    """Pierced openwork Chthonic hourglass-lantern belt medallion w/ arched lantern windows, curled doom-horns & pendant drop."""
    parts: list[mf.Manifold] = []
    # Openwork octagonal Gothic-Chthonic lantern cage frame (TRUE PIERCED OPENWORK WINDOWS!)
    oct_pts = _ensure_ccw(_subdivide_polygon(np.array([
        [-20.0, -48.0], [20.0, -48.0], [40.0, -22.0], [40.0, 22.0],
        [20.0, 48.0], [-20.0, 48.0], [-40.0, 22.0], [-40.0, -22.0],
    ], dtype=np.float64), max_edge=4.0))
    parts.append(_beveled_frame_from_poly(oct_pts, ring_w=8.4, z_thick=9.2, bevel=1.35, name="mor_lan_frame"))

    # Twin sweeping doom-ribbon horned scrolls flaring dramatically out past the upper & lower lantern corners!
    pil_r = _sculpted_scroll_ribbon([(18.0, 46.0), (38.0, 22.0), (38.0, -22.0), (18.0, -46.0)], [3.8, 4.6, 4.6, 3.8], z_foot=2.4, z_peak=10.4, fluted=True, n_s=48, n_u=18, name="mor_pil")
    horn_r = _sculpted_scroll_ribbon([(18.0, 44.0), (42.0, 56.0), (54.0, 46.0), (46.0, 34.0)], [4.2, 3.6, 2.8, 1.6], z_foot=2.2, z_peak=9.8, sharpness=0.68, n_s=36, n_u=16, name="mor_lhorn")
    foot_r = _sculpted_scroll_ribbon([(18.0, -44.0), (38.0, -54.0), (48.0, -42.0)], [3.8, 3.2, 1.8], z_foot=2.2, z_peak=9.2, sharpness=0.68, n_s=28, n_u=14, name="mor_lfoot")
    # Horizontal & vertical pierced cage mullions connecting lantern outer frame to central hourglass!
    mull_r = _beveled_bar_2d((0.0, 0.0), (36.0, 0.0), width=5.6, z_thick=7.4, bevel=0.85) + \
             _beveled_bar_2d((0.0, 34.0), (28.0, 34.0), width=5.4, z_thick=7.4, bevel=0.85) + \
             _beveled_bar_2d((0.0, -34.0), (28.0, -34.0), width=5.4, z_thick=7.4, bevel=0.85)
    parts.append(mirror_x_union(pil_r + horn_r + foot_r + mull_r))

    # Central Sculpted Pinched Double-Bulb Chthonic Hourglass suspended inside the pierced lantern cage!
    hg_pts = _ensure_ccw(_subdivide_polygon(np.array([
        [-21.0, 34.0], [21.0, 34.0], [18.0, 18.0], [7.0, 3.0], [7.0, -3.0],
        [18.0, -18.0], [21.0, -34.0], [-21.0, -34.0], [-18.0, -18.0],
        [-7.0, -3.0], [-7.0, 3.0], [-18.0, 18.0],
    ], dtype=np.float64), max_edge=2.8))
    parts.append(_beveled_poly(hg_pts, z_thick=10.6, bevel=2.0, bot_bevel=0.45, center_peak_add=0.8, name="mor_hg"))
    parts.append(_beveled_bar_2d((0.0, -46.0), (0.0, 48.0), width=7.2, z_thick=7.8, bevel=0.9))
    for sy in (-34.0, 34.0):
        parts.append(_sculpted_scroll_ribbon([(-25.0, sy), (0.0, sy + (2.8 if sy > 0 else -2.8)), (25.0, sy)], [3.8, 4.8, 3.8], z_foot=2.4, z_peak=11.4, n_s=36, n_u=16, name="mor_hcap"))
    parts.append(make_beveled_diamond_bezel_mm(0.0, 17.0, 8.8, 10.8, 6.0, 7.4, 3.2, 4.2, z_base=3.0, z_skirt=7.6, z_ridge=11.8, z_groove=9.0))
    parts.append(make_faceted_diamond_gem_mm(0.0, 17.0, 3.3, 4.3, z_base=6.8, z_girdle=10.2, z_apex=13.2))
    parts.append(make_beveled_diamond_bezel_mm(0.0, -17.0, 8.8, 10.8, 6.0, 7.4, 3.2, 4.2, z_base=3.0, z_skirt=7.6, z_ridge=11.8, z_groove=9.0))
    parts.append(make_faceted_diamond_gem_mm(0.0, -17.0, 3.3, 4.3, z_base=6.8, z_girdle=10.2, z_apex=13.2))

    # Top chain bail loop & elongated tapered Chthonic doom-plumb finial below!
    parts.append(make_jump_ring_eyelet(0.0, 56.0, outer_r=7.8, hole_r=3.5, z_base=0.0, z_top=7.6, bevel=1.0, n_seg=36))
    parts.append(make_faceted_diamond_gem_mm(0.0, -64.0, 8.2, 18.0, z_base=0.0, z_girdle=5.2, z_apex=10.0))

    solid = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all(parts)))
    solid = apply_brooch_pin_channel(solid, cx=0.0, cy=0.0, length=32.5, width=5.6, depth=1.85, angle_deg=90.0)
    solid = apply_magnet_pocket(solid, cx=0.0, cy=20.0, dia=8.2, depth=2.1)
    solid = apply_magnet_pocket(solid, cx=0.0, cy=-20.0, dia=8.2, depth=2.1)
    return _ground_manifold(solid, center_xy=True)


def c019_p01_ithacan_navigator_buckle() -> mf.Manifold:
    """Bronze Ithacan marine navigator belt buckle w/ 8-point compass rose & twin 30mm strap slots."""
    body = _beveled_poly(_circle_poly(0.0, 0.0, 39.0, 26.0, 56), z_thick=8.2, bevel=1.35, name="ody_bk_b")
    star = make_radial_star_mm(0.0, 0.0, 8, 18.0, 12.0, 6.2, z_base=3.0, z_skirt=6.6, z_valley=8.2, z_apex=10.6, name="ody_comp")
    s_l = _beveled_slot_cutter(6.8, 30.0, 0.0, 9.2, flare=0.85, cx=-25.0, cy=0.0)
    s_r = _beveled_slot_cutter(6.8, 30.0, 0.0, 9.2, flare=0.85, cx=25.0, cy=0.0)
    solid = _enforce_exact_x_symmetry(clip_flat_back_mm((body + star) - (s_l + s_r)))
    return _ground_manifold(solid, center_xy=True)


def c019_p02_moros_doom_rune_clasp() -> mf.Manifold:
    """Elongated diamond fate-scroll cloak plaque w/ doom-rune V-channels & rear magnet + stitch tunnel."""
    dia = np.array([[0.0, 33.0], [-22.0, 0.0], [0.0, -33.0], [22.0, 0.0]], dtype=np.float64)
    body = _beveled_poly(dia, z_thick=7.4, bevel=1.4, name="mor_dr_b")
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 14.0, 21.0, 9.8, 15.0, 5.2, 8.2, z_base=2.4, z_skirt=5.2, z_ridge=9.0, z_groove=6.4)
    pearls = union_all([make_domed_bead_mm(0.0, sy, 3.2, 3.2, z_base=2.0, z_foot=5.8, z_peak=9.2, n_ang=18, n_rad=7) for sy in (-24.0, 24.0)])
    solid = _enforce_exact_x_symmetry(clip_flat_back_mm(body + bez + pearls))
    solid = apply_magnet_pocket(solid, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    solid = apply_recessed_stitch_tunnel(solid, cx=0.0, cy=-12.0, bar_width=3.0, bar_thick=1.15, tunnel_w=2.4, tunnel_h=1.4, pocket_len=2.0, axis="x")
    return _ground_manifold(solid, center_xy=True)


def c019_p03_crossroads_tactician_cuff() -> mf.Manifold:
    """Curved riveted bronze Crossroads arm-ring w/ wave-scroll trim & 2 underside elastic bridges."""
    slab = _chamfered_box(84.0, 42.0, 5.2, bevel=1.2, cx=0.0, cy=0.0, z0=0.0)
    rims = _sculpted_scroll_ribbon([(-40.0, 15.0), (0.0, 17.0), (40.0, 15.0)], [3.2, 3.8, 3.2], z_foot=3.0, z_peak=7.6, fluted=True, n_s=44, n_u=16, name="cr_rt") + \
           _sculpted_scroll_ribbon([(-40.0, -15.0), (0.0, -17.0), (40.0, -15.0)], [3.2, 3.8, 3.2], z_foot=3.0, z_peak=7.6, fluted=True, n_s=44, n_u=16, name="cr_rb")
    rivs = union_all([make_domed_bead_mm(rx, 0.0, 3.6, 3.6, z_base=2.4, z_foot=5.4, z_peak=8.6, n_ang=20, n_rad=7) for rx in (-28.0, -14.0, 0.0, 14.0, 28.0)])
    flat = clip_flat_back_mm(slab + rims + rivs)
    brs = [
        _make_clean_underside_bridge(-24.0, 0.0, tun_w=15.0, tun_h=2.8, length=10.0, axis="x", base_embed=1.6),
        _make_clean_underside_bridge(24.0, 0.0, tun_w=15.0, tun_h=2.8, length=10.0, axis="x", base_embed=1.6),
    ]
    curved = apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=46.0, r_vert=None, bridges=None, max_edge_mm=2.1)
    return _ground_manifold(_enforce_exact_x_symmetry(curved), center_xy=True)


def c019_p04_moros_doom_scroll_armlet() -> mf.Manifold:
    """Curved golden Moros bicep armlet w/ fate-scroll ribbon arches, central diamond bezel & 2 underside strap bridges."""
    slab = _chamfered_box(94.0, 50.0, 5.4, bevel=1.3, cx=0.0, cy=0.0, z0=0.0)
    arch_r = _sculpted_scroll_ribbon([(6.0, 14.0), (22.0, 20.0), (40.0, 14.0), (42.0, -14.0), (22.0, -20.0), (6.0, -14.0)], [3.4, 3.8, 3.6, 3.6, 3.8, 3.4], z_foot=3.2, z_peak=8.4, fluted=True, n_s=48, n_u=18, name="mor_ab_r")
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 11.5, 16.5, 8.0, 11.8, 4.2, 6.4, z_base=2.4, z_skirt=5.4, z_ridge=9.8, z_groove=6.8)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.3, 6.5, z_base=5.2, z_girdle=8.4, z_apex=11.4)
    flat = _enforce_exact_x_symmetry(clip_flat_back_mm(slab + mirror_x_union(arch_r) + bez + gem))
    brs = [
        _make_clean_underside_bridge(-28.0, 0.0, tun_w=18.0, tun_h=3.0, length=10.5, axis="x", base_embed=1.6),
        _make_clean_underside_bridge(28.0, 0.0, tun_w=18.0, tun_h=3.0, length=10.5, axis="x", base_embed=1.6),
    ]
    curved = apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=54.0, r_vert=None, bridges=None, max_edge_mm=2.2)
    return _ground_manifold(curved, center_xy=True)


# ===========================================================================
# C020 — CHRONOS (Titan of Time — Hades II)
# ===========================================================================
def c020_h01_clockwork_roman_halo_crown() -> mf.Manifold:
    """
    SHOWSTOPPER: Curved Golden Roman-Numeral Clockwork Titan Halo-Crown (`~204 mm` span)!
    Features an arched golden clock-dial halo tiara studded with crisp extruded Roman numerals
    (IX, X, XI, XII, I, II, III along the upper arch), 11 radiating clockwork sunburst spikes,
    twin projecting ornate filigree clock hands rising like Titan horns, a razor-crisp golden
    scythe-crescent brow crest, and 3 hidden rear MW_66 headband/wig-clip bridges!
    """
    parts: list[mf.Manifold] = []
    # 1. Arched Golden Brow Headband Spine (X = -104..+104 -> ~194 mm curved Titan span!)
    xs = np.linspace(-104.0, 104.0, 19)
    ys = 8.0 * np.cos(0.5 * math.pi * xs / 104.0)
    parts.append(_sculpted_scroll_ribbon(np.column_stack([xs, ys]), 6.4 - 1.2 * np.abs(xs / 104.0), z_foot=2.4, z_peak=7.6, fluted=True, n_s=80, n_u=22, name="chr_brow"))

    # 2. Towering Arched Roman-Numeral Clock-Ring Halo Arc rising cleanly above the brow (R_mid = 92 mm, 14..166 deg!)
    ang_arc = np.linspace(math.radians(14.0), math.radians(166.0), 25)
    r_arc = 92.0
    cy_arc = 4.0
    arc_pts = np.column_stack([r_arc * np.cos(ang_arc), cy_arc + r_arc * np.sin(ang_arc)])
    parts.append(_sculpted_scroll_ribbon(arc_pts, np.full(25, 9.2), z_foot=2.4, z_peak=7.8, fluted=True, n_s=88, n_u=22, name="chr_halo_arc"))
    # Inner concentric clockwork gear-track arc (R = 70 mm)
    arc_in_pts = np.column_stack([70.0 * np.cos(ang_arc), cy_arc + 70.0 * np.sin(ang_arc)])
    parts.append(_sculpted_scroll_ribbon(arc_in_pts, np.full(25, 4.4), z_foot=2.2, z_peak=6.8, fluted=False, n_s=72, n_u=18, name="chr_inner_arc"))

    # 3. Extruded Bold Roman Numerals (IX..XII..III) radial-aligned cleanly on the golden clock-ring tiara!
    roman_stations = [
        (150.0, "IX"), (130.0, "X"), (110.0, "XI"), (90.0, "XII"),
        (70.0, "I"), (50.0, "II"), (30.0, "III"),
    ]
    for deg, rtxt in roman_stations:
        rad = math.radians(deg)
        nx, ny = r_arc * math.cos(rad), cy_arc + r_arc * math.sin(rad)
        tm = _extrude_bd_text_manifold(rtxt, font_size=11.6, height=3.6, name=f"chr_rn_{rtxt}")
        parts.append(tm.rotate([0.0, 0.0, deg - 90.0]).translate([nx, ny, 5.4]))

    # 4. 11 Radiating Golden Clockwork Sunburst Spikes & Structural Spokes linking brow -> inner arc -> clock ring!
    for deg in (20.0, 35.0, 50.0, 65.0, 80.0, 90.0, 100.0, 115.0, 130.0, 145.0, 160.0):
        rad = math.radians(deg)
        ca, sa = math.cos(rad), math.sin(rad)
        r_tip = 118.0 if deg in (90.0, 50.0, 130.0) else 109.0
        parts.append(_faceted_radial_spike(94.0, r_tip, deg, base_half_w=4.6, z_thick=6.8, z_peak=9.2, z_base=0.0).translate([0.0, cy_arc, 0.0]))
        if deg in (20.0, 50.0, 90.0, 130.0, 160.0):
            # Tie brow band cleanly up to inner & outer clock rings!
            p0 = (max(-96.0, min(96.0, 64.0 * ca)), 4.0)
            p1 = (92.0 * ca, cy_arc + 92.0 * sa)
            parts.append(_beveled_bar_2d(p0, p1, width=5.8, z_thick=6.4, bevel=0.85))

    # 5. Twin Projecting Ornate Filigree Clock Hands pointing dramatically upward & outward at +/- 34 deg!
    hand_r = _sculpted_scroll_ribbon([(0.0, 12.0), (24.0, 46.0), (52.0, 84.0), (68.0, 110.0)], [4.8, 4.4, 3.6, 1.2], z_foot=2.4, z_peak=9.2, sharpness=0.72, n_s=44, n_u=18, name="chr_hand")
    hand_tip_r = make_faceted_diamond_gem_mm(63.0, 103.0, 6.4, 13.5, z_base=1.5, z_girdle=5.8, z_apex=10.2, rot_deg=-34.0)
    parts.append(mirror_x_union(hand_r + hand_tip_r))

    # 6. Razor-Crisp Golden Scythe-Crescent Brow Crest cradling a central faceted Time-Gem!
    ang_sc = np.linspace(math.radians(-108.0), math.radians(108.0), 13)
    sc_r, sc_cy = 25.0, 33.0
    sc_L, sc_R = [], []
    for a in ang_sc:
        s = abs(a) / math.radians(108.0)
        hw = 5.4 * (1.0 - 0.78 * (s ** 1.4)) + 0.9
        th = -0.5 * math.pi + a
        sc_L.append([(sc_r - hw) * math.cos(th), sc_cy + (sc_r - hw) * math.sin(th)])
        sc_R.append([(sc_r + hw) * math.cos(th), sc_cy + (sc_r + hw) * math.sin(th)])
    parts.append(clip_flat_back_mm(build_sculpted_ribbon_mm(sc_L, sc_R, prof_baroque_keel(z_foot=2.4, z_peak_fn=lambda s: 6.8 + 2.8 * math.sin(s * math.pi), sharpness=0.72), n_s=56, n_u=20, z_base=-1.0, name="chr_scythe_brow")))
    parts.append(make_beveled_diamond_bezel_mm(0.0, 14.0, 10.0, 13.5, 6.8, 9.4, 3.6, 5.2, z_base=0.0, z_skirt=3.0, z_ridge=10.0, z_groove=6.8))
    parts.append(make_faceted_diamond_gem_mm(0.0, 14.0, 3.8, 5.4, z_base=3.6, z_girdle=7.8, z_apex=11.4))

    flat = clip_flat_back_mm(union_all(parts))
    brs = [
        _make_clean_underside_bridge(0.0, 8.0, tun_w=10.4, tun_h=2.7, length=9.5, axis="y", base_embed=1.8),
        _make_clean_underside_bridge(-68.0, 5.0, tun_w=10.4, tun_h=2.7, length=9.5, axis="y", base_embed=1.8),
        _make_clean_underside_bridge(68.0, 5.0, tun_w=10.4, tun_h=2.7, length=9.5, axis="y", base_embed=1.8),
    ]
    curved = apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=104.0, r_vert=175.0, bridges=None, max_edge_mm=2.4)
    # Note: Do NOT enforce X-symmetry because Roman numerals (IX vs III, X vs II, XI vs I) are canonically directional!
    return _ground_manifold(curved, center_xy=True)


def c020_h02_scythe_pendulum_hourglass_medallion() -> mf.Manifold:
    """Sculpted Chronos golden scythe-pendulum, 24-tooth gear ring & hourglass chest medallion (flat Z=0, symmetric)."""
    parts: list[mf.Manifold] = []
    # Grand 24-tooth beveled golden clockwork gear ring + recessed obsidian backing disc
    gear_p = _gear_polygon(24, 42.0, 48.0, tooth_frac=0.45)
    parts.append(_beveled_poly(gear_p, z_thick=7.4, bevel=1.35, bot_bevel=0.4, name="chr_m_gear"))
    parts.append(_sculpted_oval_ring(0.0, 0.0, 32.0, 32.0, 40.5, 40.5, z_foot=3.2, z_rim=9.8, z_floor=7.0, n_seg=76, n_u=20, fluted=True, name="chr_m_ring"))

    # Twin Dramatic Sweeping Curved Golden Scythe Blades crossing symmetrically outside the gear frame!
    scythe_r = [(0.0, -34.0), (16.0, -14.0), (36.0, 14.0), (52.0, 34.0), (38.0, 54.0), (14.0, 58.0)]
    sc_blade = _sculpted_scroll_ribbon(scythe_r, [3.6, 4.4, 5.6, 6.2, 4.8, 1.4], z_foot=2.4, z_peak=10.2, sharpness=0.74, n_s=60, n_u=20, name="chr_scythe_m")
    parts.append(mirror_x_union(sc_blade))

    # Central Sculpted Pinched Titan Hourglass (clean flat Z=8.6mm face so BOTH bezels & time-sand gems gleam +3..+5.8mm PROUD!)
    hg_pts = _ensure_ccw(_subdivide_polygon(np.array([
        [-19.0, 26.0], [19.0, 26.0], [16.0, 13.0], [6.0, 2.0], [6.0, -2.0],
        [16.0, -13.0], [19.0, -26.0], [-19.0, -26.0], [-16.0, -13.0],
        [-6.0, -2.0], [-6.0, 2.0], [-16.0, 13.0],
    ], dtype=np.float64), max_edge=2.6))
    parts.append(_beveled_poly(hg_pts, z_thick=8.6, bevel=1.5, z_base=0.0, center_peak_add=0.0, name="chr_m_hg"))
    # Sculpted top & bottom golden hourglass cornice bars
    parts.append(_beveled_bar_2d((-21.0, 25.0), (21.0, 25.0), width=4.6, z_thick=2.8, bevel=0.55, z_base=7.6))
    parts.append(_beveled_bar_2d((-21.0, -25.0), (21.0, -25.0), width=4.6, z_thick=2.8, bevel=0.55, z_base=7.6))
    parts.append(_beveled_bar_2d((0.0, -26.0), (0.0, -56.0), width=5.4, z_thick=8.2, bevel=0.8))
    parts.append(make_beveled_diamond_bezel_mm(0.0, -56.0, 12.0, 15.0, 8.4, 10.6, 4.4, 5.8, z_base=0.0, z_skirt=3.2, z_ridge=10.6, z_groove=7.2))
    parts.append(make_faceted_diamond_gem_mm(0.0, -56.0, 4.5, 6.0, z_base=3.6, z_girdle=8.4, z_apex=12.4))
    # Proud recessed diamond bezels + gleaming time-sand faceted gems (+3.0mm bezel, +5.8mm gem apex proud above Z=8.6mm frame!)
    for gy in (13.5, -13.5):
        parts.append(make_beveled_diamond_bezel_mm(0.0, gy, 9.6, 8.8, 6.8, 6.4, 4.6, 4.4, z_base=6.0, z_skirt=8.4, z_ridge=11.6, z_groove=9.2))
        parts.append(make_faceted_diamond_gem_mm(0.0, gy, 5.0, 6.6, z_base=7.2, z_girdle=11.0, z_apex=14.4))
    for k in range(12):
        a = math.radians(k * 30.0)
        parts.append(make_domed_bead_mm(36.2 * math.cos(a), 36.2 * math.sin(a), 2.4, 2.4, z_base=4.0, z_foot=8.2, z_peak=10.8, n_ang=16, n_rad=6))

    solid = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all(parts)))
    solid = apply_brooch_pin_channel(solid, cx=0.0, cy=0.0, length=32.5, width=5.6, depth=1.85, angle_deg=0.0)
    solid = apply_magnet_pocket(solid, cx=0.0, cy=18.0, dia=8.2, depth=2.1)
    solid = apply_magnet_pocket(solid, cx=0.0, cy=-18.0, dia=8.2, depth=2.1)
    return _ground_manifold(solid, center_xy=True)


def c020_h03_geared_mechanical_titan_pauldron() -> mf.Manifold:
    """Openwork interlocking clockwork-gear arc & sweeping golden scythe-blade Titan epaulette (print 2x) w/ proud hubs & 3 bridges."""
    parts: list[mf.Manifold] = []
    # 1. Central PIERCED 18-Tooth Exposed Clockwork Spur Gear (exposed outer gear teeth form silhouette — ZERO round saucer!)
    g_ctr_body = _beveled_poly(_gear_polygon(18, 28.0, 34.0, tooth_frac=0.46), z_thick=5.4, bevel=1.0, z_base=0.0, name="chr_pg_c").translate([0.0, 8.0, 0.0])
    # Cut 6 true pierced radial spoked gear windows cleanly through the central gear web (between R=12.5 and R=22.5)!
    spoke_cuts: list[mf.Manifold] = []
    for k in range(6):
        a0 = math.radians(k * 60.0 + 11.0)
        a1 = math.radians(k * 60.0 + 49.0)
        win_pts = _ensure_ccw(np.array([
            [13.0 * math.cos(a0), 8.0 + 13.0 * math.sin(a0)],
            [22.5 * math.cos(a0), 8.0 + 22.5 * math.sin(a0)],
            [22.5 * math.cos(0.5 * (a0 + a1)), 8.0 + 22.5 * math.sin(0.5 * (a0 + a1))],
            [22.5 * math.cos(a1), 8.0 + 22.5 * math.sin(a1)],
            [13.0 * math.cos(a1), 8.0 + 13.0 * math.sin(a1)],
        ], dtype=np.float64))
        spoke_cuts.append(_beveled_poly(win_pts, z_thick=12.0, bevel=0.35, z_base=-2.0, bot_bevel=0.0, name=f"chr_spw{k}"))
    # Solid central gear hub core (R=13.5mm) anchoring top harness bridge & proud diamond hub cleanly
    g_ctr = (g_ctr_body - union_all(spoke_cuts)) + _beveled_poly(_circle_poly(0.0, 8.0, 13.5, 13.5, 36), z_thick=5.6, bevel=0.8, z_base=0.0, name="chr_pg_hub")
    # PROUD sculpted fluted gear rim ring (+4.0 mm proud above 5.4 mm gear teeth!)
    g_ring = _sculpted_oval_ring(0.0, 8.0, 21.8, 21.8, 28.2, 28.2, z_foot=4.2, z_rim=9.4, z_floor=7.0, n_seg=64, n_u=18, fluted=True, name="chr_pgr")
    parts.extend([g_ctr, g_ring])

    # 2. Twin Flanking Exposed Interlocking 12-Tooth Spur Gears at (+/-46, -6) + PROUD Collar Rings & Axle Hub Bosses!
    g_side = _beveled_poly(_gear_polygon(12, 18.0, 22.8, tooth_frac=0.45), z_thick=5.2, bevel=0.9, z_base=0.0, name="chr_pg_s").translate([46.0, -6.0, 0.0])
    g_side_ring = _sculpted_oval_ring(46.0, -6.0, 12.0, 12.0, 17.6, 17.6, z_foot=4.0, z_rim=8.8, z_floor=6.6, n_seg=48, n_u=16, fluted=True, name="chr_pg_sr")
    # Proud clockwork axle hub boss (+5.8 mm PROUD above 5.2 mm side gear plate!)
    g_side_b = make_domed_bead_mm(46.0, -6.0, 6.4, 6.4, z_base=2.5, z_foot=6.4, z_peak=11.0, n_ang=24, n_rad=8)
    # Structural golden clockwork bridge arms interlocking central gear <-> flanking gears <-> sweeping scythe horns!
    arm_link = _beveled_bar_2d((22.0, 2.0), (46.0, -6.0), width=9.6, z_thick=5.6, bevel=0.9)
    scythe_horn = _sculpted_scroll_ribbon([(12.0, 32.0), (40.0, 42.0), (68.0, 36.0), (86.0, 18.0), (74.0, 10.0)], [5.2, 5.8, 5.4, 3.8, 1.8], z_foot=2.0, z_peak=9.8, sharpness=0.72, n_s=48, n_u=18, name="chr_shorn")
    horn_strut = _beveled_bar_2d((46.0, -4.0), (64.0, 32.0), width=6.4, z_thick=5.6, bevel=0.8)
    # Lower kintsugi mechanical jaw-rib converging to a sharp clock-hand point at (0, -44)
    jaw_arm = _sculpted_scroll_ribbon([(0.0, -44.0), (22.0, -32.0), (44.0, -14.0)], [4.8, 5.0, 4.4], z_foot=2.0, z_peak=9.2, sharpness=0.72, n_s=34, n_u=16, name="chr_jarm")
    jaw_post = _beveled_bar_2d((0.0, -18.0), (0.0, -42.0), width=7.4, z_thick=5.6, bevel=0.8)
    parts.extend([mirror_x_union(union_all([g_side, g_side_ring, g_side_b, arm_link, scythe_horn, horn_strut, jaw_arm])), jaw_post])

    # 3. PROUD Central Faceted Titan Time-Diamond Bezel & Gem (+5.8..+8.2 mm PROUD above gear face!)
    parts.append(make_beveled_diamond_bezel_mm(0.0, 8.0, 11.4, 11.4, 7.8, 7.8, 4.0, 4.0, z_base=3.0, z_skirt=6.4, z_ridge=11.4, z_groove=8.6))
    parts.append(make_faceted_diamond_gem_mm(0.0, 8.0, 4.2, 4.2, z_base=6.0, z_girdle=10.0, z_apex=13.8))
    parts.append(make_domed_bead_mm(0.0, -40.0, 4.4, 4.4, z_base=2.0, z_foot=6.2, z_peak=10.2, n_ang=20, n_rad=7))

    flat = clip_flat_back_mm(union_all(parts))
    # 3 hidden underside 25mm harness bridges seated cleanly behind solid central hub (0, 8) and solid side gear centers (+/-46, -6)!
    brs = [
        _make_clean_underside_bridge(0.0, 8.0, tun_w=25.0, tun_h=3.4, length=11.5, axis="y", base_embed=1.8),
        _make_clean_underside_bridge(-46.0, -6.0, tun_w=25.0, tun_h=3.4, length=11.5, axis="x", base_embed=1.8),
        _make_clean_underside_bridge(46.0, -6.0, tun_w=25.0, tun_h=3.4, length=11.5, axis="x", base_embed=1.8),
    ]
    curved = apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=78.0, r_vert=122.0, bridges=None, max_edge_mm=2.4)
    return _ground_manifold(_enforce_exact_x_symmetry(curved), center_xy=True)


def c020_p01_clock_gear_robe_clasp() -> mf.Manifold:
    """Ornate 14-tooth beveled clockwork spur-gear robe fibula w/ central time-gem & rear magnet + stitch tunnel."""
    gear = _beveled_poly(_gear_polygon(14, 21.0, 26.0, tooth_frac=0.45), z_thick=7.0, bevel=1.2, name="chr_gc_b")
    ring = _sculpted_oval_ring(0.0, 0.0, 12.0, 12.0, 19.5, 19.5, z_foot=3.2, z_rim=8.6, z_floor=6.4, n_seg=48, n_u=16, fluted=True, name="chr_gc_r")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.4, 8.6, z_base=3.0, z_girdle=7.0, z_apex=10.2)
    solid = _enforce_exact_x_symmetry(clip_flat_back_mm(gear + ring + gem))
    solid = apply_magnet_pocket(solid, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    solid = apply_recessed_stitch_tunnel(solid, cx=0.0, cy=-11.0, bar_width=3.0, bar_thick=1.15, tunnel_w=2.4, tunnel_h=1.4, pocket_len=2.0, axis="x")
    return _ground_manifold(solid, center_xy=True)


def c020_p02_sand_vial_belt_charm() -> mf.Manifold:
    """Miniature sculpted golden hourglass sand-vial charm w/ top jump-ring bail & rear Ø6x2mm magnet."""
    hg = _ensure_ccw(np.array([
        [-13.0, 21.0], [13.0, 21.0], [11.0, 10.0], [4.2, 2.0], [4.2, -2.0],
        [11.0, -10.0], [13.0, -21.0], [-13.0, -21.0], [-11.0, -10.0],
        [-4.2, -2.0], [-4.2, 2.0], [-11.0, 10.0],
    ], dtype=np.float64))
    body = _beveled_poly(hg, z_thick=7.6, bevel=1.4, name="chr_sv_b")
    caps = _chamfered_box(28.0, 5.2, 8.6, bevel=0.8, cx=0.0, cy=21.0, z0=0.0) + \
           _chamfered_box(28.0, 5.2, 8.6, bevel=0.8, cx=0.0, cy=-21.0, z0=0.0)
    eye = make_jump_ring_eyelet(0.0, 27.0, outer_r=5.2, hole_r=2.4, z_base=0.0, z_top=6.6, bevel=0.8, n_seg=32)
    gems = make_faceted_diamond_gem_mm(0.0, 11.0, 4.0, 5.2, z_base=4.0, z_girdle=7.6, z_apex=9.8) + \
           make_faceted_diamond_gem_mm(0.0, -11.0, 4.0, 5.2, z_base=4.0, z_girdle=7.6, z_apex=9.8)
    solid = _enforce_exact_x_symmetry(clip_flat_back_mm(body + caps + eye + gems))
    solid = apply_magnet_pocket(solid, cx=0.0, cy=-10.0, dia=6.2, depth=2.0)
    return _ground_manifold(solid, center_xy=True)


def c020_p03_jagged_gold_titan_ring() -> mf.Manifold:
    """Wearable jagged gold Titan knuckle finger-ring (Ø19.5mm adult bore, flat Z=0 print, 0 supports)."""
    # Sculpted octagonal jagged signet ring band + projecting pointed clock-hand crown crest!
    ang = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
    ro = np.column_stack([14.2 * np.cos(ang), 14.2 * np.sin(ang)])
    ri = np.column_stack([9.75 * np.cos(ang), 9.75 * np.sin(ang)])
    band = make_beveled_frame_ring(ro, 0.5 * (ro + ri), ri, z_base=0.0, z_outer_lip=2.2, z_ridge=10.8, z_inner_lip=2.2, name="chr_ring_b")
    # Jagged pointed Titan crown crest along top of signet (+Y)
    crest_pts = _ensure_ccw(np.array([
        [-11.0, 9.5], [11.0, 9.5], [14.0, 16.5], [6.5, 19.5], [0.0, 25.0], [-6.5, 19.5], [-14.0, 16.5],
    ], dtype=np.float64))
    crest = _beveled_poly(crest_pts, z_thick=11.0, bevel=1.8, bot_bevel=0.4, name="chr_ring_c")
    gem = make_faceted_diamond_gem_mm(0.0, 16.5, 3.6, 5.4, z_base=6.0, z_girdle=10.6, z_apex=12.6)
    bore_cut = mf.Manifold.cylinder(16.0, 9.75, 9.75, circular_segments=48).translate([0.0, 0.0, -2.0])
    solid = _enforce_exact_x_symmetry(clip_flat_back_mm((band + crest + gem) - bore_cut))
    return _ground_manifold(solid, center_xy=True)


def c020_p04_kintsugi_clockwork_forearm_cuff() -> mf.Manifold:
    """Curved obsidian kintsugi & clockwork-gear Titan forearm cuff (print 2x) w/ proud 10-tooth gear hub & 2 strap bridges."""
    poly = _ensure_ccw(_subdivide_polygon(np.array([
        [-42.0, -32.0], [0.0, -38.0], [42.0, -32.0],
        [46.0, 0.0], [42.0, 32.0], [0.0, 38.0], [-42.0, 32.0], [-46.0, 0.0],
    ], dtype=np.float64), max_edge=4.0))
    slab = _beveled_poly(poly, z_thick=5.4, bevel=1.4, bot_bevel=0.4, name="chr_fc_slab")
    rims = _sculpted_scroll_ribbon([(-38.0, 26.0), (0.0, 31.0), (38.0, 26.0)], [3.6, 4.2, 3.6], z_foot=2.0, z_peak=8.4, fluted=True, n_s=44, n_u=16, name="chr_fc_t") + \
           _sculpted_scroll_ribbon([(-38.0, -26.0), (0.0, -31.0), (38.0, -26.0)], [3.6, 4.2, 3.6], z_foot=2.0, z_peak=8.4, fluted=True, n_s=44, n_u=16, name="chr_fc_b")
    gear = _beveled_poly(_gear_polygon(10, 14.0, 18.0, tooth_frac=0.45), z_thick=7.8, bevel=1.0, z_base=0.0, name="chr_fc_g")
    ring = _sculpted_oval_ring(0.0, 0.0, 8.2, 8.2, 13.6, 13.6, z_foot=4.2, z_rim=9.8, z_floor=7.4, n_seg=40, n_u=14, fluted=True, name="chr_fc_r")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.4, 6.2, z_base=5.0, z_girdle=9.0, z_apex=12.4)
    kv_r = _sculpted_scroll_ribbon([(14.0, 4.0), (26.0, 14.0), (38.0, 8.0)], [2.4, 2.2, 1.5], z_foot=3.2, z_peak=8.6, sharpness=0.72, n_s=24, n_u=14, name="chr_fc_k1") + \
           _sculpted_scroll_ribbon([(14.0, -4.0), (28.0, -14.0), (38.0, -6.0)], [2.4, 2.2, 1.5], z_foot=3.2, z_peak=8.6, sharpness=0.72, n_s=24, n_u=14, name="chr_fc_k2")
    flat = clip_flat_back_mm(slab + rims + gear + ring + gem + mirror_x_union(kv_r))
    brs = [
        _make_clean_underside_bridge(0.0, 18.0, tun_w=18.0, tun_h=3.0, length=10.5, axis="y", base_embed=1.8),
        _make_clean_underside_bridge(0.0, -18.0, tun_w=18.0, tun_h=3.0, length=10.5, axis="y", base_embed=1.8),
    ]
    curved = apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=48.0, r_vert=None, bridges=None, max_edge_mm=2.2)
    return _ground_manifold(_enforce_exact_x_symmetry(curved), center_xy=True)


# ===========================================================================
# 2. Complete Character Specifications (`C011`–`C020`)
# ===========================================================================
def get_all_character_specs() -> list[dict[str, Any]]:
    return [
        # --- C011: Hermes ---
        {
            "code": "C011",
            "slug": "Hermes",
            "name": "Hermes (Hades / Hades II)",
            "palette": ["#E6A23C", "#C84B28"],
            "companion_prop": "Caduceus Herald Staff (Optional future prop)",
            "notes": (
                "Canon-faithful Hermes swift-messenger hardware kit celebrating both Hades & Hades II: "
                "curved swept feathered Petasos temple wing-clips (`H01`, mirror 2nd copy for L/R pair), "
                "curved Talaria winged-sandal ankle-strap brackets (`H02`), and a centerpiece Caduceus twin-serpent "
                "cloak fibula (`H03`), plus courier satchel buckles, feather lapel pins, and boot-strap clasps."
            ),
            "plate_groups": [
                ("main", "Burnished Messenger Gold", "#E6A23C", 1),
                ("accent", "Hermes Vermilion Accent", "#C84B28", 2),
            ],
            "parts": [
                {"id": "H01", "slug": "Winged_Petasos_Temple_Wing_Clip", "qty": 2, "hero": True, "curved": True, "symmetric": False, "needs_supports": True, "zone": "Head / Petasos Hat & Temple (Mirror 2nd for L/R)", "mount": "2x hidden underside MW_66 hair/hat-clip bridges (10.4x2.7mm)", "plate_group": "main", "builder": c011_h01_winged_petasos_temple_wing},
                {"id": "H02", "slug": "Winged_Sandal_Ankle_Wing_Bracket", "qty": 2, "hero": True, "curved": True, "symmetric": False, "needs_supports": True, "zone": "Ankle / Talaria Winged Sandals (Mirror 2nd for L/R)", "mount": "2x hidden underside ankle-strap bridges (14.0x2.8mm)", "plate_group": "main", "builder": c011_h02_winged_sandal_ankle_bracket},
                {"id": "H03", "slug": "Caduceus_Twin_Serpent_Cloak_Fibula", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Chest / Messenger Scarf Cloak Clasp", "mount": "Flush 32mm brooch pin bay + Ø8x2mm magnet pocket", "plate_group": "main", "builder": c011_h03_caduceus_twin_serpent_fibula},
                {"id": "P01", "slug": "Messenger_Satchel_Buckle", "qty": 2, "hero": False, "curved": False, "symmetric": True, "zone": "Crossbody Courier Satchel Strap", "mount": "Dual beveled 30mm webbing strap through-slots", "plate_group": "accent", "builder": c011_p01_messenger_satchel_buckle},
                {"id": "P02", "slug": "Feather_Scarf_Lapel_Pin", "qty": 4, "hero": False, "curved": False, "symmetric": False, "zone": "Scarf / Tunic Lapel Accents", "mount": "Flush rear Ø6x2mm magnet pocket + stitch tunnel", "plate_group": "accent", "builder": c011_p02_feather_scarf_lapel_pin},
                {"id": "P03", "slug": "Talaria_Boot_Strap_Clasp", "qty": 4, "hero": False, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Sandals & Leg Straps", "mount": "Curved underside sandal-strap bridge (12.5x2.7mm)", "plate_group": "main", "builder": c011_p03_talaria_strap_clasp},
            ],
            "flagged": [],
        },
        # --- C012: Artemis ---
        {
            "code": "C012",
            "slug": "Artemis",
            "name": "Artemis (Hades / Hades II)",
            "palette": ["#C8D2D8", "#3B7A4A"],
            "companion_prop": "Astral Huntress Bow (Excluded >1.2m weapon)",
            "notes": (
                "Canon moonlit huntress kit for Artemis (Hades & Hades II): curved silver crescent-and-antler "
                "brow hair-comb (`H01`), twin-arrow & geometric stag-crest quiver shoulder clasp (`H02`), and "
                "ergonomic curved moon-leaf archer forearm bracer (`H03`), plus recurve-bow buckle, silver arrow hairpins, and woodland leaf fibulae."
            ),
            "plate_groups": [
                ("main", "Moonlit Huntress Silver", "#C8D2D8", 1),
                ("accent", "Forest Emerald Trim", "#3B7A4A", 2),
            ],
            "parts": [
                {"id": "H01", "slug": "Crescent_Antler_Huntress_Hair_Comb", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Head / Hood Brow Crown", "mount": "3x hidden underside MW_66 hair-clip bridges (10.4x2.7mm)", "plate_group": "main", "builder": c012_h01_crescent_antler_huntress_comb},
                {"id": "H02", "slug": "Twin_Arrow_Stag_Quiver_Shoulder_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Shoulder / Quiver Harness Clasp", "mount": "Flush 32mm brooch pin bay + 2x Ø8x2mm magnet pockets", "plate_group": "main", "builder": c012_h02_twin_arrow_stag_quiver_clasp},
                {"id": "H03", "slug": "Moon_Leaf_Archer_Forearm_Bracer", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Bow-Arm Forearm Guard", "mount": "2x hidden underside 20mm leather-strap bridges", "plate_group": "main", "builder": c012_h03_moon_leaf_archer_bracer},
                {"id": "P01", "slug": "Hunting_Bow_Belt_Buckle", "qty": 1, "hero": False, "curved": False, "symmetric": True, "zone": "Waist / Quiver Belt", "mount": "Dual beveled 28mm belt webbing through-slots", "plate_group": "accent", "builder": c012_p01_hunting_bow_belt_buckle},
                {"id": "P02", "slug": "Silver_Arrow_Hairpin", "qty": 4, "hero": False, "curved": False, "symmetric": True, "zone": "Hair / Hood Pin Trim", "mount": "Flush rear bobby-pin / stitch tunnel", "plate_group": "main", "builder": c012_p02_silver_arrow_hairpin},
                {"id": "P03", "slug": "Forest_Leaf_Tunic_Fibula", "qty": 4, "hero": False, "curved": False, "symmetric": True, "zone": "Tunic & Cloak Hem Pins", "mount": "Flush rear Ø8x2mm magnet pocket", "plate_group": "accent", "builder": c012_p03_forest_leaf_tunic_fibula},
            ],
            "flagged": [],
        },
        # --- C013: Athena ---
        {
            "code": "C013",
            "slug": "Athena",
            "name": "Athena (Hades / Hades II)",
            "palette": ["#E0B84C", "#4E4278"],
            "companion_prop": "Full Aegis Buckler & Spear (Excluded oversized props)",
            "notes": (
                "Olympian Goddess of Wisdom armor & jewelry suite for Athena: curved openwork Corinthian owl-crest forehead "
                "diadem (`H01`), deeply pierced 8-point radiant Aegis sunburst & Gorgon-spoke chest brooch (`H02`), and curved "
                "flared gull-wing owl-feather hoplite shoulder pauldrons (`H03`), plus olive-branch pins, Greek-key belt plates, and curved wrist cuff clasps."
            ),
            "plate_groups": [
                ("main", "Olympian Athena Gold", "#E0B84C", 1),
                ("accent", "Wisdom Royal Violet", "#4E4278", 2),
            ],
            "parts": [
                {"id": "H01", "slug": "Corinthian_Owl_Crest_Forehead_Diadem", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Head / Corinthian Brow Diadem", "mount": "3x hidden underside MW_66 clip bridges (10.4x2.7mm)", "plate_group": "main", "builder": c013_h01_corinthian_owl_crest_diadem},
                {"id": "H02", "slug": "Aegis_Gorgon_Owl_Shield_Chest_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Center Chest / Cloak Buckler Brooch", "mount": "Flush 32mm brooch pin bay + 2x Ø8x2mm magnet pockets", "plate_group": "main", "builder": c013_h02_aegis_gorgon_owl_shield_brooch},
                {"id": "H03", "slug": "Fluted_Olympian_Warrior_Pauldron", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Left & Right Shoulders", "mount": "3x hidden underside 25mm footman strap bridges", "plate_group": "main", "builder": c013_h03_fluted_olympian_pauldron},
                {"id": "P01", "slug": "Olive_Branch_Tunic_Pin", "qty": 4, "hero": False, "curved": False, "symmetric": False, "zone": "Chiton Collar & Mantle Trim", "mount": "Flush rear Ø6x2mm magnet pocket + stitch tunnel", "plate_group": "accent", "builder": c013_p01_olive_branch_tunic_pin},
                {"id": "P02", "slug": "Greek_Key_Meander_Belt_Plate", "qty": 4, "hero": False, "curved": False, "symmetric": False, "zone": "Waist / Armored Belt Links", "mount": "Twin flush rear sew-in stitch tunnels", "plate_group": "accent", "builder": c013_p02_greek_key_belt_plate},
                {"id": "P03", "slug": "Aegis_Wrist_Cuff_Clasp", "qty": 2, "hero": False, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Left & Right Wrists", "mount": "2x hidden underside 16mm elastic strap bridges", "plate_group": "accent", "builder": c013_p03_aegis_wrist_cuff_clasp},
            ],
            "flagged": [
                {
                    "name": "Hades II Gorgon Face Shield Relief",
                    "print_qty": 1,
                    "ref_file": "02_athena_direct_official_portrait_h2.jpg",
                    "crop_frac": (0.04, 0.50, 0.54, 0.96),
                    "reason": "Organic sculpted Gorgon portrait relief with flowing hair serpents on Athena's Hades II Aegis shield requires manual organic ZBrush/Blender sculpt (0 Tripo).",
                }
            ],
        },
        # --- C014: Ares ---
        {
            "code": "C014",
            "slug": "Ares",
            "name": "Ares (Hades / Hades II)",
            "palette": ["#4A464C", "#B8242C"],
            "companion_prop": "Ares War-Spear & Full Helm (Excluded oversized props)",
            "notes": (
                "Menacing crimson-iron God of War cosplay armor kit for Ares: curved spiked war-helm brow crest & "
                "cheek-blade diadem (`H01`), spiked iron skull-and-spear shoulder pauldron (`H02`), and heavy chained "
                "war-belt iron buckle (`H03`), plus battle-scar rivet studs, barbed spearhead cloak clasps, and spiked armlet clips."
            ),
            "plate_groups": [
                ("main", "Forged War-Iron", "#4A464C", 1),
                ("accent", "Crimson Bloodlust Accent", "#B8242C", 2),
            ],
            "parts": [
                {"id": "H01", "slug": "Spiked_War_Helm_Brow_Cheek_Diadem", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Head / War-Helm Brow & Cheek Crest", "mount": "3x hidden underside MW_66 strap bridges (10.4x2.7mm)", "plate_group": "main", "builder": c014_h01_spiked_war_helm_diadem},
                {"id": "H02", "slug": "Crimson_Iron_Skull_Spear_War_Pauldron", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Dominant War Shoulder", "mount": "3x hidden underside 25mm harness strap bridges", "plate_group": "main", "builder": c014_h02_crimson_iron_skull_spear_pauldron},
                {"id": "H03", "slug": "Chained_War_Belt_Iron_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Center Heavy War-Belt", "mount": "Dual beveled 38mm war-belt webbing through-slots", "plate_group": "accent", "builder": c014_h03_chained_war_belt_buckle},
                {"id": "P01", "slug": "Battle_Scar_Armor_Rivet_Stud", "qty": 8, "hero": False, "curved": False, "symmetric": True, "zone": "Harness Straps & Tunic Trim", "mount": "Flush rear Ø8x2mm magnet pocket", "plate_group": "accent", "builder": c014_p01_battle_scar_armor_rivet},
                {"id": "P02", "slug": "Spearhead_Cloak_Clasp", "qty": 2, "hero": False, "curved": False, "symmetric": True, "zone": "Crimson War-Mantle Clasp", "mount": "Flush 26mm brooch pin bay + Ø6x2mm magnet pocket", "plate_group": "accent", "builder": c014_p02_spearhead_cloak_clasp},
                {"id": "P03", "slug": "Spiked_Iron_Armlet_Clip", "qty": 2, "hero": False, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Left & Right Biceps", "mount": "2x hidden underside 16mm harness strap bridges", "plate_group": "main", "builder": c014_p03_spiked_iron_armlet_clip},
            ],
            "flagged": [],
        },
        # --- C015: Dionysus ---
        {
            "code": "C015",
            "slug": "Dionysus",
            "name": "Dionysus (Hades / Hades II)",
            "palette": ["#D8AC48", "#6B2B7A"],
            "companion_prop": "Thyrsus Pine-Cone Staff & Wine Goblet (Optional future prop)",
            "notes": (
                "Festive God of Wine cosplay hardware kit for Dionysus: curved lush grapevine-leaf, clustered-grape & "
                "Thyrsus pine-cone crown (`H01`, 5-lobed palmate grape leaves — 100% distinct from bay-laurel wreaths!), "
                "ornate golden wine-chalice & vine toga fibula (`H02`), and baroque scalloped amphora belt clasp (`H03`), "
                "plus grape-cluster earrings, curled ivy hairpins, and festive sandal clasps."
            ),
            "plate_groups": [
                ("main", "Festive Vineyard Gold", "#D8AC48", 1),
                ("accent", "Wine Royal Purple", "#6B2B7A", 2),
            ],
            "parts": [
                {"id": "H01", "slug": "Grapevine_Leaf_Thyrsus_Festive_Crown", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Head / Vineyard Crown", "mount": "3x hidden underside MW_66 hair-clip bridges (10.4x2.7mm)", "plate_group": "main", "builder": c015_h01_grapevine_thyrsus_festive_crown},
                {"id": "H02", "slug": "Golden_Chalice_Vine_Toga_Fibula", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Shoulder / Draped Toga Pin", "mount": "Flush 32mm brooch pin bay + Ø8x2mm magnet pocket", "plate_group": "main", "builder": c015_h02_golden_chalice_vine_fibula},
                {"id": "H03", "slug": "Baroque_Amphora_Scroll_Belt_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Waist / Draped Chiton Sash", "mount": "Dual beveled 30mm sash webbing through-slots", "plate_group": "accent", "builder": c015_h03_baroque_amphora_belt_clasp},
                {"id": "P01", "slug": "Grape_Cluster_Drop_Earring", "qty": 2, "hero": False, "curved": False, "symmetric": True, "zone": "Left & Right Ears", "mount": "Reinforced top earring jump-ring eyelet (Ø4.0mm bore)", "plate_group": "accent", "builder": c015_p01_grape_cluster_earring},
                {"id": "P02", "slug": "Curled_Ivy_Vine_Hairpin", "qty": 4, "hero": False, "curved": False, "symmetric": False, "zone": "Wig & Hair Vine Accents", "mount": "Flush rear hair-clip / stitch tunnel", "plate_group": "accent", "builder": c015_p02_ivy_vine_hairpin},
                {"id": "P03", "slug": "Festive_Sandal_Vine_Clasp", "qty": 4, "hero": False, "curved": True, "symmetric": False, "needs_supports": True, "zone": "Sandals & Ankle Straps", "mount": "Curved underside sandal-strap bridge (13.0x2.7mm)", "plate_group": "main", "builder": c015_p03_festive_sandal_vine_clasp},
                {"id": "P04", "slug": "Vineyard_Grape_Bicep_Armlet", "qty": 2, "hero": False, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Left & Right Upper Biceps", "mount": "2x hidden underside 18mm elastic strap bridges", "plate_group": "main", "builder": c015_p04_vineyard_grape_bicep_armlet},
            ],
            "flagged": [
                {
                    "name": "Organic Leopard-Skin Shoulder Pelt",
                    "print_qty": 1,
                    "ref_file": "01_dionysus_direct_official_portrait_h1.jpg",
                    "crop_frac": (0.02, 0.32, 0.94, 0.76),
                    "reason": "Soft faux-fur leopard pelt & organic big-cat paw drape should be tailored in fabric/plush rather than rigid PLA (0 Tripo).",
                }
            ],
        },
        # --- C016: Poseidon ---
        {
            "code": "C016",
            "slug": "Poseidon",
            "name": "Poseidon (Hades / Hades II)",
            "palette": ["#2FA8A2", "#D9B45A"],
            "companion_prop": "Poseidon 3-Prong Great Trident (Excluded >1.6m polearm)",
            "notes": (
                "Aegean God of the Sea hardware suite for Poseidon: curved 3-pronged trident & crashing-wave ocean "
                "crown (`H01`), curved scalloped nautilus-shell & branching coral shoulder pauldrons (`H02`), and bold "
                "3-prong trident heavy belt buckle (`H03`), plus wave-scroll toga pins, 5-arm sea-star studs, and curved ocean bracer rings."
            ),
            "plate_groups": [
                ("main", "Sunken Brass Gold", "#D9B45A", 1),
                ("accent", "Aegean Seafoam Teal", "#2FA8A2", 2),
            ],
            "parts": [
                {"id": "H01", "slug": "Trident_Crashing_Wave_Ocean_Crown", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Head / Ocean King Crown", "mount": "3x hidden underside MW_66 hair-clip bridges (10.4x2.7mm)", "plate_group": "main", "builder": c016_h01_trident_wave_ocean_crown},
                {"id": "H02", "slug": "Nautilus_Shell_Coral_Shoulder_Pauldron", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Left & Right Shoulders", "mount": "3x hidden underside 25mm harness strap bridges", "plate_group": "main", "builder": c016_h02_nautilus_coral_pauldron},
                {"id": "H03", "slug": "Three_Prong_Trident_Heavy_Belt_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Center Sea-King Belt", "mount": "Dual beveled 36mm belt webbing through-slots", "plate_group": "accent", "builder": c016_h03_trident_heavy_belt_buckle},
                {"id": "P01", "slug": "Wave_Scroll_Toga_Pin", "qty": 4, "hero": False, "curved": False, "symmetric": False, "zone": "Mantle & Tunic Drape Pins", "mount": "Flush rear Ø8x2mm magnet pocket", "plate_group": "accent", "builder": c016_p01_wave_scroll_toga_pin},
                {"id": "P02", "slug": "Five_Arm_Sea_Star_Armor_Stud", "qty": 6, "hero": False, "curved": False, "symmetric": True, "zone": "Collar, Belt & Hem Studs", "mount": "Flush rear Ø6x2mm magnet pocket", "plate_group": "accent", "builder": c016_p02_sea_star_armor_stud},
                {"id": "P03", "slug": "Ocean_Crest_Bracer_Ring", "qty": 2, "hero": False, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Left & Right Forearms", "mount": "2x hidden underside 15mm elastic strap bridges", "plate_group": "main", "builder": c016_p03_ocean_crest_bracer_ring},
            ],
            "flagged": [],
        },
        # --- C017: Zeus ---
        {
            "code": "C017",
            "slug": "Zeus",
            "name": "Zeus (Hades / Hades II)",
            "palette": ["#F0C646", "#D9E4EE"],
            "companion_prop": "Master Bolt Spear (Excluded oversized weapon)",
            "notes": (
                "Imperial King of the Olympians hardware kit for Zeus: curved jagged 7-bolt thundercloud crown (`H01`), "
                "sculpted imperial eagle-wings & dual-ended thunderbolt chest clasp (`H02`), and curved wide fluted "
                "lightning-scroll bicep armlets (`H03`), plus thunderbolt cufflinks, stormcloud meander belt plaques, and Olympian mantle pins."
            ),
            "plate_groups": [
                ("main", "Olympian Lightning Gold", "#F0C646", 1),
                ("accent", "Stormcloud Silver-White", "#D9E4EE", 2),
            ],
            "parts": [
                {"id": "H01", "slug": "Seven_Bolt_Thundercloud_King_Crown", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Head / King of Olympus Crown", "mount": "3x hidden underside MW_66 hair-clip bridges (10.4x2.7mm)", "plate_group": "main", "builder": c017_h01_seven_bolt_thundercloud_crown},
                {"id": "H02", "slug": "Imperial_Eagle_Thunderbolt_Chest_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Center Breastplate / Mantle Clasp", "mount": "Flush 32mm brooch pin bay + 2x Ø8x2mm magnet pockets", "plate_group": "main", "builder": c017_h02_eagle_thunderbolt_chest_clasp},
                {"id": "H03", "slug": "Fluted_Lightning_Scroll_Bicep_Armlet", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Left & Right Upper Biceps", "mount": "2x hidden underside 20mm arm-strap bridges", "plate_group": "main", "builder": c017_h03_fluted_lightning_bicep_armlet},
                {"id": "P01", "slug": "Thunderbolt_Cufflink_Stud", "qty": 4, "hero": False, "curved": False, "symmetric": True, "zone": "Cuffs & Collar Accents", "mount": "Flush rear Ø6x2mm magnet pocket + stitch tunnel", "plate_group": "accent", "builder": c017_p01_thunderbolt_cufflink_stud},
                {"id": "P02", "slug": "Cloud_Meander_Belt_Plaque", "qty": 4, "hero": False, "curved": False, "symmetric": True, "zone": "Imperial Waist Belt Links", "mount": "Twin flush rear sew-in stitch tunnels", "plate_group": "accent", "builder": c017_p02_cloud_meander_belt_plaque},
                {"id": "P03", "slug": "Olympian_Mantle_Bolt_Pin", "qty": 2, "hero": False, "curved": False, "symmetric": True, "zone": "Shoulder Mantle Fasteners", "mount": "Flush 26mm brooch pin bay + Ø8x2mm magnet pocket", "plate_group": "main", "builder": c017_p03_olympian_mantle_bolt_pin},
                {"id": "P04", "slug": "Olympian_Storm_Forearm_Bracer", "qty": 2, "hero": False, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Left & Right Forearms", "mount": "2x hidden underside 18mm leather strap bridges", "plate_group": "main", "builder": c017_p04_olympian_storm_forearm_bracer},
            ],
            "flagged": [],
        },
        # --- C018: Achilles & Patroclus ---
        {
            "code": "C018",
            "slug": "Achilles_Patroclus",
            "name": "Achilles & Patroclus (Hades)",
            "palette": ["#C99642", "#2D6B54"],
            "companion_prop": "Varatha Eternal Spear (Excluded >1.6m polearm)",
            "notes": (
                "Duo Underworld Shades cosplay kit uniting Achilles & Patroclus: Achilles's curved bronze Myrmidon "
                "twin-plume helm-crest band (`H01`), Achilles's curved bronze Lion-and-Spear cuirass chest medallion (`H02`), "
                "and Patroclus's pierced openwork twin-laurel & tear-vial memorial cloak fibula (`H03`), plus bronze spearhead belt buckle, curved lamellar clips, and memorial tunic pins."
            ),
            "plate_groups": [
                ("main", "Myrmidon Burnished Bronze", "#C99642", 1),
                ("accent", "Shade Cloak Verdigris", "#2D6B54", 2),
            ],
            "parts": [
                {"id": "H01", "slug": "Achilles_Myrmidon_Twin_Plume_Helm_Band", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Achilles — Head / Myrmidon Brow Band", "mount": "3x hidden underside MW_66 clip bridges (10.4x2.7mm)", "plate_group": "main", "builder": c018_h01_achilles_myrmidon_plume_band},
                {"id": "H02", "slug": "Achilles_Lion_Spear_Cuirass_Medallion", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Achilles — Chest Cuirass & Cloak Boss", "mount": "2x hidden underside 16mm cuirass strap bridges", "plate_group": "main", "builder": c018_h02_achilles_lion_spear_medallion},
                {"id": "H03", "slug": "Patroclus_Laurel_Tear_Vial_Fibula", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Patroclus — Mourning Cloak Clasp", "mount": "Flush 28mm brooch pin bay + Ø8x2mm magnet pocket", "plate_group": "accent", "builder": c018_h03_patroclus_laurel_tear_vial_fibula},
                {"id": "P01", "slug": "Myrmidon_Spearhead_Belt_Buckle", "qty": 1, "hero": False, "curved": False, "symmetric": True, "zone": "Achilles — Bronze Armor Belt", "mount": "Dual beveled 34mm belt webbing through-slots", "plate_group": "main", "builder": c018_p01_myrmidon_spearhead_buckle},
                {"id": "P02", "slug": "Lamellar_Armor_Strap_Clip", "qty": 6, "hero": False, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Achilles — Shoulder & Skirt Lamellar Straps", "mount": "Curved underside 16mm strap bridge", "plate_group": "main", "builder": c018_p02_lamellar_strap_clip},
                {"id": "P03", "slug": "Shade_Memorial_Tunic_Pin", "qty": 4, "hero": False, "curved": False, "symmetric": True, "zone": "Patroclus — Hood & Mantle Trim Pins", "mount": "Flush rear Ø8x2mm magnet pocket", "plate_group": "accent", "builder": c018_p03_shade_memorial_tunic_pin},
                {"id": "P04", "slug": "Achilles_Bronze_Forearm_Vambrace", "qty": 2, "hero": False, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Achilles — Left & Right Forearms", "mount": "2x hidden underside 18mm armor strap bridges", "plate_group": "main", "builder": c018_p04_achilles_bronze_forearm_vambrace},
            ],
            "flagged": [],
        },
        # --- C019: Moros & Odysseus ---
        {
            "code": "C019",
            "slug": "Moros_Odysseus",
            "name": "Moros & Odysseus (Hades II)",
            "palette": ["#D4A84E", "#8A3B28"],
            "companion_prop": "Moros Fate-Lantern & Odysseus Dagger (Optional future props)",
            "notes": (
                "Crossroads Duo cosplay kit uniting Moros & Odysseus (Hades II): Moros's curved golden doom-ribbon "
                "headband base & fate-scroll brow crest with twin Ø8.4mm horn-mount socket bosses (`H01`), Odysseus's "
                "carved Ithacan trireme ship-prow & olive-branch strategist cloak clasp (`H02`), and Moros's Chthonic "
                "hourglass-lantern belt medallion (`H03`), plus navigator buckles, doom-rune clasps, and Crossroads cuff rings. "
                "Moros's tall curved organic ram horns are cleanly flagged in `FLAGGED_FOR_MANUAL_SCULPT/` with tight visual crop."
            ),
            "plate_groups": [
                ("main", "Chthonic Fate Gold", "#D4A84E", 1),
                ("accent", "Ithacan Terracotta Bronze", "#8A3B28", 2),
            ],
            "parts": [
                {"id": "H01", "slug": "Moros_Doom_Ribbon_Headband_Crest", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Moros — Head / Horn-Socket Brow Band", "mount": "3x hidden underside MW_66 bridges + twin Ø8.4mm horn sockets", "plate_group": "main", "builder": c019_h01_moros_doom_ribbon_headband},
                {"id": "H02", "slug": "Odysseus_Ithacan_Ship_Prow_Cloak_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Odysseus — Terracotta Mantle Brooch", "mount": "Flush 32mm brooch pin bay + 2x Ø8x2mm magnet pockets", "plate_group": "accent", "builder": c019_h02_odysseus_ship_prow_cloak_clasp},
                {"id": "H03", "slug": "Moros_Chthonic_Hourglass_Lantern_Medallion", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Moros — Center Sash / Belt Pendant", "mount": "Top chain bail + 32mm brooch bay + 2x Ø8x2mm magnets", "plate_group": "main", "builder": c019_h03_moros_hourglass_lantern_medallion},
                {"id": "P01", "slug": "Ithacan_Navigator_Belt_Buckle", "qty": 2, "hero": False, "curved": False, "symmetric": True, "zone": "Odysseus — Tactician Leather Belt", "mount": "Dual beveled 30mm belt webbing through-slots", "plate_group": "accent", "builder": c019_p01_ithacan_navigator_buckle},
                {"id": "P02", "slug": "Moros_Doom_Rune_Cloak_Clasp", "qty": 4, "hero": False, "curved": False, "symmetric": True, "zone": "Moros — Robe & Sash Trim Plaques", "mount": "Flush rear Ø8x2mm magnet pocket + stitch tunnel", "plate_group": "main", "builder": c019_p02_moros_doom_rune_clasp},
                {"id": "P03", "slug": "Crossroads_Tactician_Cuff_Ring", "qty": 2, "hero": False, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Odysseus & Moros — Arm/Wrist Cuffs", "mount": "2x hidden underside 15mm elastic strap bridges", "plate_group": "accent", "builder": c019_p03_crossroads_tactician_cuff},
                {"id": "P04", "slug": "Moros_Doom_Scroll_Bicep_Armlet", "qty": 2, "hero": False, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Moros — Left & Right Upper Biceps", "mount": "2x hidden underside 18mm strap bridges", "plate_group": "main", "builder": c019_p04_moros_doom_scroll_armlet},
            ],
            "flagged": [
                {
                    "name": "Moros Tall Organic Ram-Antler Horns",
                    "print_qty": 2,
                    "ref_file": "01_moros_odysseus_direct_moros_portrait.jpg",
                    "crop_frac": (0.24, 0.00, 0.72, 0.34),
                    "reason": "Asymmetrical branching gnarled organic ram-antler horns rising above Moros's golden headband require dedicated organic Blender/ZBrush sculpt (0 Tripo); H01 includes precision twin Ø8.4mm mounting socket collars ready to receive them!",
                }
            ],
        },
        # --- C020: Chronos ---
        {
            "code": "C020",
            "slug": "Chronos",
            "name": "Chronos (Hades II)",
            "palette": ["#E5BC4B", "#1F2026"],
            "companion_prop": "Chronos Great Golden Scythe (Excluded >1.6m polearm)",
            "notes": (
                "Titan of Time showstopper cosplay kit for Chronos (Hades II): curved golden Roman-numeral clockwork "
                "Titan halo-crown (`H01`, 187.6 mm span with extruded Roman numerals IX–III, radiating sunburst spikes, "
                "projecting filigree clock-hand horns & scythe-crescent brow crest!), sculpted scythe-pendulum & "
                "24-tooth gear hourglass chest medallion (`H02`), and curved openwork geared mechanical Titan shoulder "
                "epaulettes with exposed interlocking spur gears & scythe horns (`H03`), plus clock-gear robe clasps, sand-vial charms, and wearable jagged gold Titan finger-rings."
            ),
            "plate_groups": [
                ("main", "Titan Clockwork Gold", "#E5BC4B", 1),
                ("accent", "Obsidian Kintsugi Black", "#1F2026", 2),
            ],
            "parts": [
                {"id": "H01", "slug": "Clockwork_Titan_Roman_Halo_Crown", "qty": 1, "hero": True, "curved": True, "symmetric": False, "is_halo": True, "needs_supports": True, "zone": "Head / Roman-Numeral Halo-Crown Tiara", "mount": "3x hidden underside MW_66 headband/wig-clip bridges (10.4x2.7mm)", "plate_group": "main", "builder": c020_h01_clockwork_roman_halo_crown},
                {"id": "H02", "slug": "Scythe_Pendulum_Hourglass_Chest_Medallion", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Center Chest / Titan Robe Medallion", "mount": "Flush 32mm brooch pin bay + 2x Ø8x2mm magnet pockets", "plate_group": "main", "builder": c020_h02_scythe_pendulum_hourglass_medallion},
                {"id": "H03", "slug": "Geared_Mechanical_Titan_Pauldron", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Left & Right Shoulders", "mount": "3x hidden underside 25mm harness strap bridges", "plate_group": "accent", "builder": c020_h03_geared_mechanical_titan_pauldron},
                {"id": "P01", "slug": "Clock_Gear_Robe_Clasp", "qty": 4, "hero": False, "curved": False, "symmetric": True, "zone": "Robe Hem & Mantle Clasps", "mount": "Flush rear Ø8x2mm magnet pocket + stitch tunnel", "plate_group": "accent", "builder": c020_p01_clock_gear_robe_clasp},
                {"id": "P02", "slug": "Sand_Vial_Belt_Charm", "qty": 4, "hero": False, "curved": False, "symmetric": True, "zone": "Waist Sash & Belt Hanging Charms", "mount": "Top jump-ring bail eyelet + rear Ø6x2mm magnet pocket", "plate_group": "main", "builder": c020_p02_sand_vial_belt_charm},
                {"id": "P03", "slug": "Jagged_Gold_Titan_Finger_Ring", "qty": 6, "hero": False, "curved": False, "symmetric": True, "zone": "Left & Right Hands (Knuckle Armor)", "mount": "Wearable slip-on finger ring (Ø19.5mm adult bore, 0 supports)", "plate_group": "main", "builder": c020_p03_jagged_gold_titan_ring},
                {"id": "P04", "slug": "Kintsugi_Clockwork_Forearm_Cuff", "qty": 2, "hero": False, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Left & Right Forearms", "mount": "2x hidden underside 18mm leather strap bridges", "plate_group": "accent", "builder": c020_p04_kintsugi_clockwork_forearm_cuff},
            ],
            "flagged": [
                {
                    "name": "Chronos Clockwork Scythe Back Wings",
                    "print_qty": 1,
                    "ref_file": "01_chronos_direct_chronos_portrait.jpg",
                    "crop_frac": (0.00, 0.20, 1.00, 0.78),
                    "reason": "Oversized >1.4m articulated back-wing harness blades exceed wearable small-hardware accessory scope; flagged as standalone companion backpack rig.",
                }
            ],
        },
    ]


# ===========================================================================
# 3. Geometry QA Gate, 20-Character Distinctness Check & Visual Collage Tools
# ===========================================================================
def run_fast_geom_check(only_codes: set[str] | None = None) -> None:
    """Exact STL-export QA check of EVERY piece: 0/0/0/0 watertight, 1 island, tris, uniqN >= 600 on heroes, G4 dims, symmetry, rear mount."""
    from genshin_hardware_primitives import export_verified_stl
    from mw99_hero_sculpt_engine import export_strict_hero_stl

    specs = get_all_character_specs()
    failures: list[str] = []
    t0 = time.time()
    print("=" * 102)
    print("EXACT WATERTIGHT STL & ANTI-PADDING QA CHECK (MW_113 Batch 2: C011-C020)")
    print("=" * 102)
    with tempfile.TemporaryDirectory(prefix="mw113_b2_qa_") as td:
        td_p = Path(td)
        for sp in specs:
            if only_codes and sp["code"] not in only_codes:
                continue
            print(f"\n[{sp['code']}] {sp['name']}:")
            for pdef in sp["parts"]:
                uid = pdef["id"]
                is_hero = bool(pdef.get("hero", False)) or uid.startswith("H")
                is_curved = bool(pdef.get("curved", False))
                solid = pdef["builder"]()
                if not isinstance(solid, mf.Manifold):
                    solid = build123d_to_manifold(solid, name=f"{sp['code']}_{uid}")
                decs_raw = len(solid.decompose())
                tmp_stl = td_p / f"{sp['code']}_{uid}_{pdef['slug']}.stl"
                try:
                    if is_hero:
                        rep = export_strict_hero_stl(solid, tmp_stl, expected_islands=1)
                    else:
                        rep = export_verified_stl(solid, tmp_stl, expected_islands=1)
                except Exception as exc:
                    print(f"  {uid:3s} {'[H]' if is_hero else '[P]'} {pdef['slug']:42s} | EXPORT FAIL (raw_decs={decs_raw}): {exc}")
                    failures.append(f"{sp['code']}-{uid}: {exc}")
                    continue

                tm = trimesh.load(tmp_stl, force="mesh")
                islands = len(tm.split(only_watertight=False))
                dx, dy, dz = tm.bounds[1] - tm.bounds[0]
                tris = int(rep["triangles"])
                uniq_n = int(len(np.unique(np.round(tm.face_normals, 2), axis=0)))
                n_fac = max(1, int(len(tm.facets)))
                tpf = float(tris) / float(n_fac)
                genus = _compute_mesh_genus_and_euler(tm)[0] if islands == 1 else -1

                sym_err = 0.0
                if pdef.get("symmetric"):
                    vs = np.asarray(tm.vertices, dtype=np.float64)
                    tree = cKDTree(vs)
                    sample = vs[:: max(1, len(vs) // 3000)].copy()
                    sample[:, 0] = -sample[:, 0]
                    sym_err = float(np.mean(tree.query(sample, k=1)[0]))

                mount_l = pdef["mount"].lower()
                skip_tok = ("none", "no rear", "clip", "fork", "ring", "bangle", "earring", "aglet", "rod_socket", "dovetail", "headband", "slip-on", "bail only")
                mount_ok = True
                if not any(t in mount_l for t in skip_tok):
                    if (not is_curved) and any(k in mount_l for k in ("magnet", "brooch", "stitch", "tunnel", "pocket", "bay", "slot")):
                        mount_ok = _check_flat_rear_mount_cavity(tm, float(dz))
                    elif is_curved and any(k in mount_l for k in ("bridge", "eyelet", "rig", "strap", "elastic")):
                        mount_ok = genus >= 1

                errs = []
                if not rep.get("is_closed_manifold"):
                    errs.append("non_manifold")
                if islands != 1:
                    errs.append(f"islands={islands}")
                if max(dx, dy) > 232.0:
                    errs.append(f"XY={dx:.1f}x{dy:.1f}>232")
                if dz < (3.4 if pdef.get("is_halo") else 2.2):
                    errs.append(f"Z={dz:.2f} too thin")
                if is_hero:
                    if tris < 2000:
                        errs.append(f"tris={tris}<2000")
                    if uniq_n < 600:
                        errs.append(f"uniq_n={uniq_n}<600")
                else:
                    if tris < 250:
                        errs.append(f"tris={tris}<250")
                if pdef.get("symmetric") and sym_err > 0.35:
                    errs.append(f"sym={sym_err:.3f}>0.35")
                if not mount_ok:
                    errs.append(f"mount_fail(g={genus})")

                flag = "PASS" if not errs else "FAIL: " + ", ".join(errs)
                print(
                    f"  {uid:3s} {'[H]' if is_hero else '[P]'} {pdef['slug']:42s} | "
                    f"{dx:5.1f}x{dy:5.1f}x{dz:4.1f}mm | tris={tris:6,d} | uniqN={uniq_n:5d} | "
                    f"tpf={tpf:4.1f} | g={genus:2d} | sym={sym_err:.3f} | {flag}"
                )
                if errs:
                    failures.append(f"{sp['code']}-{uid}: {flag}")
    print(f"\nGeom check completed in {time.time() - t0:.1f}s | Failures: {len(failures)}")
    if failures:
        for f in failures:
            print("  !!", f)
        sys.exit(1)


def _xy_occupancy_mask(tm: trimesh.Trimesh, res: float = 0.5, canvas_half_mm: float = 128.0) -> np.ndarray:
    """Exact 0.5 mm filled-triangle XY silhouette rasterization (zero Poisson sampling holes!)."""
    vs = np.asarray(tm.vertices, dtype=np.float64)
    fs = np.asarray(tm.faces, dtype=np.int32)
    cx = 0.5 * (float(vs[:, 0].min()) + float(vs[:, 0].max()))
    cy = 0.5 * (float(vs[:, 1].min()) + float(vs[:, 1].max()))
    side = int(round((2.0 * canvas_half_mm) / res))
    half_px = side * 0.5
    img = Image.new("L", (side, side), 0)
    dr = ImageDraw.Draw(img)
    px = (vs[:, 0] - cx) / res + half_px
    py = (vs[:, 1] - cy) / res + half_px
    tris = fs
    for i0, i1, i2 in tris:
        dr.polygon(
            [(float(px[i0]), float(py[i0])), (float(px[i1]), float(py[i1])), (float(px[i2]), float(py[i2]))],
            fill=255,
        )
    return np.asarray(img, dtype=np.uint8) > 0


def _max_rot_iou(m1: np.ndarray, m2_rots: list[np.ndarray]) -> tuple[float, int]:
    """Compute exact maximum filled-triangle XY IoU across 0/90/180/270 deg rotations."""
    best_iou = 0.0
    best_deg = 0
    for k, m2 in enumerate(m2_rots):
        inter = int(np.count_nonzero(m1 & m2))
        if inter == 0:
            continue
        union = int(np.count_nonzero(m1 | m2))
        iou = inter / float(max(1, union))
        if iou > best_iou:
            best_iou = iou
            best_deg = k * 90
    return best_iou, best_deg


def run_full_20char_distinctness_audit() -> bool:
    """
    Zero-Trust Audit of ALL 20 MW_113 characters (`C001`–`C020`, all 67 Heroes):
      1. `audit_series_distinctness("MW_113")` exact fingerprint distinctness
      2. ZERO unflagged duplicate `P*` or `H*` SHA-256 hashes across ALL 20 characters
      3. Exact 0.5 mm filled-triangle XY rasterization IoU across 0/90/180/270 deg rotations +
         deterministic 3,000-sample bidirectional Chamfer distance across ALL 67 Heroes:
         assert ZERO Batch-2-involved pairs >= 0.74 IoU!
    """
    series_root = get_series_root(SERIES_CODE)
    print("\n" + "=" * 96)
    print("FULL 20-CHARACTER ZERO-TRUST EXACT 0.5mm FILLED-TRIANGLE DISTINCTNESS AUDIT (MW_113 C001-C020)")
    print("=" * 96)

    dist = audit_series_distinctness(series_root)
    print(f"1. Engine distinctness audit: passed={dist['passed']} | chars={dist['characters_scanned']} | heroes={dist['heroes_scanned']} | dups={len(dist['duplicates'])}")

    rng = np.random.default_rng(42)
    sha_map: dict[str, list[str]] = {}
    heroes: list[dict[str, Any]] = []
    for cdir in sorted(series_root.glob("C*")):
        mp = cdir / "ACCESSORY_MANIFEST.json"
        if not mp.exists():
            continue
        m = json.loads(mp.read_text(encoding="utf-8"))
        pid = m["project_id"]
        stl_dir = cdir / "05_Final_STL_Under500k"
        for p in m.get("pieces", []):
            if p.get("optional_clean") or p.get("shared_utility"):
                continue
            sp = stl_dir / p["file"]
            if not sp.exists():
                continue
            sha = hashlib.sha256(sp.read_bytes()).hexdigest()
            sha_map.setdefault(sha, []).append(f"{pid}-{p['id']} ({p['file']})")
            if p.get("mw99_bespoke_hero") or str(p["id"]).startswith("H"):
                tm = trimesh.load(sp, force="mesh")
                np.random.seed(int(rng.integers(0, 2**31 - 1)))
                pts, _ = trimesh.sample.sample_surface(tm, 3000)
                pts = pts - np.mean(pts, axis=0)
                m0 = _xy_occupancy_mask(tm, res=0.5, canvas_half_mm=128.0)
                m_rots = [m0, np.rot90(m0, 1), np.rot90(m0, 2), np.rot90(m0, 3)]
                heroes.append({
                    "key": f"{pid}-{p['id']}",
                    "char": pid,
                    "file": p["file"],
                    "dims": tuple(float(x) for x in tm.extents),
                    "pts": pts,
                    "tree": cKDTree(pts),
                    "mask": m0,
                    "mask_rots": m_rots,
                })

    dup_shas = {k: v for k, v in sha_map.items() if len(v) > 1}
    print(f"2. SHA-256 uniqueness across all non-shared STLs: {len(sha_map)} unique files, {len(dup_shas)} duplicate SHAs")
    for sha, items in dup_shas.items():
        print("   !! DUP SHA:", items)

    iou_violations: list[tuple[float, int, float, str, str]] = []
    near_dup_violations: list[tuple[float, float, int, str, str]] = []
    top_b2_pairs: list[tuple[float, int, float, str, str]] = []
    min_sep_b2 = 999.0
    max_iou_b2 = 0.0
    for i in range(len(heroes)):
        for j in range(i + 1, len(heroes)):
            h1, h2 = heroes[i], heroes[j]
            if h1["char"] == h2["char"]:
                continue
            is_b2 = any(f"C0{n}" in h1["char"] or f"C0{n}" in h2["char"] for n in range(11, 21))
            if not is_b2:
                continue
            iou, best_deg = _max_rot_iou(h1["mask"], h2["mask_rots"])
            d12 = float(np.mean(h2["tree"].query(h1["pts"], k=1)[0]))
            d21 = float(np.mean(h1["tree"].query(h2["pts"], k=1)[0]))
            mean_sep = 0.5 * (d12 + d21)
            top_b2_pairs.append((iou, best_deg, mean_sep, h1["key"] + " " + h1["file"], h2["key"] + " " + h2["file"]))
            if iou > max_iou_b2:
                max_iou_b2 = iou
            if iou >= 0.50 and mean_sep < min_sep_b2:
                min_sep_b2 = mean_sep
            if iou >= 0.74:
                iou_violations.append((iou, best_deg, mean_sep, h1["key"] + " " + h1["file"], h2["key"] + " " + h2["file"]))
            if mean_sep < 2.0 and iou >= 0.72:
                near_dup_violations.append((mean_sep, iou, best_deg, h1["key"] + " " + h1["file"], h2["key"] + " " + h2["file"]))

    print(f"3. Cross-character Hero geometry separation ({len(heroes)} heroes across {dist['characters_scanned']} chars, 0.5mm filled-tri 0/90/180/270°):")
    print(f"   C011-C020 Max Rotated XY IoU = {max_iou_b2:.3f} (req < 0.74) | Min sep (IoU>=0.50) = {min_sep_b2:.2f} mm")
    print(f"   XY IoU >= 0.74 violations (C011-C020): {len(iou_violations)} | Near-clone (sep<2.0mm & IoU>=0.72): {len(near_dup_violations)}")
    print("   Top 12 closest Batch-2-involved pairs:")
    for iou, deg, sep, a, b in sorted(top_b2_pairs, reverse=True)[:12]:
        tag = "!! FAIL" if iou >= 0.74 else "   OK  "
        print(f"   {tag} IoU={iou:.3f} (r{deg:3d}°) | sep={sep:5.2f}mm | {a}  <->  {b}")
    for sep, iou, deg, a, b in sorted(near_dup_violations)[:10]:
        print(f"   !! NEAR-CLONE sep={sep:5.2f}mm | IoU={iou:.3f} (r{deg:3d}°) | {a}  <->  {b}")
    return bool(dist["passed"] and len(dup_shas) == 0 and len(iou_violations) == 0 and len(near_dup_violations) == 0)


def build_heroes_collage() -> Path:
    """Stitch all 10 `05_MW_113_C011..C020_Bespoke_Heroes_Proof.png` into ONE compact 1280px collage in %TEMP%."""
    series_root = get_series_root(SERIES_CODE)
    out_jpg = Path(tempfile.gettempdir()) / "mw113_b2_heroes_collage.jpg"
    imgs: list[tuple[str, Image.Image]] = []
    for sp in get_all_character_specs():
        cdir = series_root / f"{sp['code']}_{sp['slug']}_Accessories"
        p = cdir / "07_Real_Print_Photos" / f"05_MW_113_{sp['code']}_Bespoke_Heroes_Proof.png"
        if p.exists():
            imgs.append((f"{sp['code']} {sp['slug']}", Image.open(p).convert("RGB")))

    if not imgs:
        raise FileNotFoundError("No C011-C020 Bespoke_Heroes_Proof.png files found to stitch!")

    cols = 2
    rows = (len(imgs) + cols - 1) // cols
    cell_w = 640  # 2 * 640 = 1280 px wide!
    cell_h = 390
    hdr = 44
    canvas = Image.new("RGB", (cols * cell_w, hdr + rows * cell_h), (14, 16, 22))
    draw = ImageDraw.Draw(canvas)
    draw.rectangle([0, 0, canvas.width, hdr], fill=(28, 34, 50))
    draw.text((14, 14), f"MW_113 Hades & Hades II Batch 2 (C011-C020) — All {len(imgs)} Bespoke Hero Proof Boards", fill=(255, 226, 122))

    for i, (lbl, im) in enumerate(imgs):
        r, c = divmod(i, cols)
        x0, y0 = c * cell_w, hdr + r * cell_h
        im_c = im.copy()
        im_c.thumbnail((cell_w - 8, cell_h - 8), Image.Resampling.LANCZOS)
        canvas.paste(im_c, (x0 + (cell_w - im_c.width) // 2, y0 + (cell_h - im_c.height) // 2))
    canvas.save(out_jpg, quality=88)
    print(f"[COLLAGE OK] Saved 1280px hero collage ({canvas.width}x{canvas.height}): {out_jpg}", flush=True)
    return out_jpg


def pull_refs_and_build_clean_proof() -> dict[str, dict]:
    proof_out = Path(tempfile.gettempdir()) / "mw113_b2_refs_proof.png"
    res = pull_series_references(SERIES_CODE, get_mw113_b2_ref_queries(), proof_out=proof_out, max_imgs_per_char=4)
    series_root = get_series_root(SERIES_CODE)
    tiles: list[tuple[str, Path]] = []
    for q in get_mw113_b2_ref_queries():
        r = res.get(q.code, {})
        if r.get("status") != "FOUND":
            continue
        ref_dir = series_root / f"{q.code}_{q.slug}_Accessories" / "01_Reference_Photos"
        for sm in r.get("images", [])[:2]:
            tiles.append((f"{q.code} {q.slug} | {sm['w']}x{sm['h']}", ref_dir / sm["file"]))

    if tiles:
        cols, tw, th, hdr = 4, 320, 320, 42
        rows = (len(tiles) + cols - 1) // cols
        canvas = Image.new("RGB", (cols * tw, hdr + rows * th), (22, 24, 30))
        draw = ImageDraw.Draw(canvas)
        draw.rectangle([0, 0, cols * tw, hdr - 1], fill=(34, 38, 54))
        draw.text((12, 12), f"MW_113 Hades & Hades II Batch 2 (C011-C020) Canonical Portraits | {sum(1 for r in res.values() if r['status']=='FOUND')}/10 Found", fill=(255, 232, 128))
        for i, (lbl, imp) in enumerate(tiles):
            rr, cc = divmod(i, cols)
            raw_im = Image.open(imp)
            if raw_im.mode in ("RGBA", "LA", "PA") or "transparency" in raw_im.info:
                rgba = raw_im.convert("RGBA")
                bg = Image.new("RGB", rgba.size, (242, 244, 248))
                bg.paste(rgba, mask=rgba.split()[3])
                im = bg
            else:
                im = raw_im.convert("RGB")
            im.thumbnail((tw - 10, th - 26), Image.Resampling.LANCZOS)
            x0, y0 = cc * tw, hdr + rr * th
            draw.rectangle([x0 + 3, y0 + 21, x0 + tw - 4, y0 + th - 4], fill=(242, 244, 248))
            canvas.paste(im, (x0 + (tw - im.width) // 2, y0 + 22 + (th - 26 - im.height) // 2))
            draw.text((x0 + 6, y0 + 4), lbl[:44], fill=(255, 232, 120))
        canvas.save(proof_out, quality=90)
        print(f"  [CLEAN PROOF] Alpha-composited 1280px ref sheet saved: {proof_out}", flush=True)
    return res


def main() -> None:
    parser = argparse.ArgumentParser(description="MW_113 Hades & Hades II Batch 2 (C011-C020) Builder")
    parser.add_argument("--pull-refs-only", action="store_true")
    parser.add_argument("--geom-check", action="store_true")
    parser.add_argument("--distinctness-check", action="store_true")
    parser.add_argument("--collage-only", action="store_true")
    parser.add_argument("--no-render", action="store_true")
    parser.add_argument("--no-index", action="store_true")
    parser.add_argument("--only", nargs="+", default=None, help="Restrict to specific character codes e.g. C011 C020")
    args = parser.parse_args()

    only_set = {c.upper() for c in args.only} if args.only else None

    if args.pull_refs_only:
        pull_refs_and_build_clean_proof()
        return

    if args.geom_check:
        run_fast_geom_check(only_set)
        return

    if args.distinctness_check:
        ok = run_full_20char_distinctness_audit()
        if not ok:
            sys.exit(1)
        return

    if args.collage_only:
        build_heroes_collage()
        return

    t_start = time.time()
    specs = get_all_character_specs()
    results = []
    for sp in specs:
        if only_set and sp["code"] not in only_set:
            continue
        man = run_series_character_build(
            SERIES_CODE,
            sp,
            render_blender=not args.no_render,
            write_listing=True,
            strict_qa=True,
            rebuild_series_index_after=False,
        )
        results.append(man)

    if not args.no_index and (only_set is None or len(results) == 10):
        idx_p = rebuild_series_index(SERIES_CODE)
        print(f"\n[SERIES INDEX OK] Rebuilt {idx_p}", flush=True)

    ok_dist = run_full_20char_distinctness_audit()
    if not args.no_render:
        build_heroes_collage()

    print(f"\n{'='*96}")
    print(f"MW_113 BATCH 2 COMPLETE in {time.time() - t_start:.1f}s | Built {len(results)} packs | Distinctness={'PASS' if ok_dist else 'WARN'}")
    print(f"{'='*96}")
    for m in results:
        b3 = m.get("bambu_3mf_profile") or {}
        print(
            f"  {m['project_id']} | {m['character']:34s} | STLs={m['total_unique_stls']:2d} | "
            f"Pcs={m['total_printed_pieces']:2d} | PLA={m['total_full_costume_pla_g']:6.1f}g | "
            f"Plates={b3.get('plate_count', '?')} | Flagged={len(m.get('flagged_complex_for_manual_sculpt', []))}"
        )
    if not ok_dist:
        sys.exit(1)


if __name__ == "__main__":
    main()
