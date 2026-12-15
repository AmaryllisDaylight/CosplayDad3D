#!/usr/bin/env python3
"""
`@CosplayDad3D` MW_103 — Zenless Zone Zero (`C001`–`C014`) Engineered Cosplay Accessories
=========================================================================================
Wave 1 Worker 1D — 100% Zero-Tripo, 100% Watertight 2-Manifold Procedural CAD Pipeline.
Builds 14 canonical Zenless Zone Zero cosplay accessory packs (`C001`–`C014`), each with:
  - 3 bespoke orthographic sculpted Hero STLs (`H01`–`H03`, >= 2,000 tris, 0 duplicates!)
  - 3–4 deduplicated modular hardware STLs (`P01`–`P04`, >= 250 tris, hidden rear mounts!)
  - Flagged organic reference boards where genuinely organic/plush/furry (Miyabi ears,
    Jane Doe tail, Ellen Joe shark tail)
  - CLI-verified native Bambu Studio 256x256mm multi-plate `.3mf`
  - Headless Blender 5.2 Complete Catalog, Group Hero Clay, and Bespoke Heroes Proofs
  - Strict Anti-Crap QA Audit (Gates G1–G6 + Cross-Character Hero Distinctness)

Usage:
    python scripts/mw103_zzz_c001_c014.py --pull-refs
    python scripts/mw103_zzz_c001_c014.py --build [--only C001,C002] [--no-render]
    python scripts/mw103_zzz_c001_c014.py --collage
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
    _faceted_radial_spike,
    build_halo_ring_element,
    build_laurel_leaf_blade,
)
from cosplay_ref_puller import (
    CharacterRefQuery,
    HTTP_HEADERS as REF_HTTP_HEADERS,
    WIKI_HEADERS as REF_WIKI_HEADERS,
    pull_series_references,
)
from cosplay_series_engine import (
    audit_series_distinctness,
    build123d_to_manifold,
    get_series_root,
    rebuild_series_index,
    run_series_character_build,
)
from cosplay_techwear_and_tactical_primitives import (
    _bd_to_manifold,
    _apply_safe_rear_mount,
    _beveled_poly,
    _beveled_slot_cutter,
    _chamfered_box,
    _ensure_ccw,
    _gear_polygon,
    _ground_manifold,
    _hex_bolt_boss,
    _make_clean_underside_bridge,
    _offset_polygon_inward,
    _subdivide_polygon,
    make_chamfered_faction_badge,
    make_dog_tag_or_keychain_fob,
    make_pocket_watch_or_clock_dial,
    make_tactical_headphone_cup,
    make_tactical_id_card_holder,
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

SERIES_CODE = "MW_103"


# ===========================================================================
# SHARED GEOMETRY MICRO-HELPERS (Strict Monolithic, Crisp Bevels, Con-Safe)
# ===========================================================================
def _poly_circle(cx: float, cy: float, rx: float, ry: float, n: int = 40) -> np.ndarray:
    ang = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False)
    return _ensure_ccw(np.column_stack([cx + rx * np.cos(ang), cy + ry * np.sin(ang)]))


def _make_blunt_pyramid_spike(
    cx: float, cy: float, base_rx: float, base_ry: float, z_base: float, z_tip: float, n_sides: int = 4, rot_deg: float = 45.0
) -> mf.Manifold:
    """Con-safe faceted punk/armor pyramid spike with >= 1.3 mm flat safety apex."""
    ang = np.linspace(0.0, 2.0 * math.pi, n_sides, endpoint=False) + math.radians(rot_deg)
    r_bot = np.column_stack([cx + base_rx * np.cos(ang), cy + base_ry * np.sin(ang)])
    r_mid = np.column_stack([cx + 0.92 * base_rx * np.cos(ang), cy + 0.92 * base_ry * np.sin(ang)])
    tip_r = max(0.75, min(1.25, 0.16 * min(base_rx, base_ry)))
    r_top = np.column_stack([cx + tip_r * np.cos(ang), cy + tip_r * np.sin(ang)])
    return make_prism_from_rings(
        rings_xy=[r_bot, r_mid, r_top],
        rings_z=[z_base, z_base + 1.2, z_tip],
        close_bot_pt=[cx, cy, z_base],
        close_top_pt=[cx, cy, z_tip + 0.35],
        name="blunt_spike",
    )


def _make_extruded_text(txt: str, font_size: float, height: float, max_w: float = 60.0) -> mf.Manifold:
    """Clean build123d bold text -> welded manifold centered in XY on Z=0."""
    sh = bd.extrude(
        bd.Text(txt, font_size=font_size, font_style=bd.FontStyle.BOLD, align=(bd.Align.CENTER, bd.Align.CENTER)),
        height,
    )
    m = build123d_to_manifold(sh, tolerance=0.04, angular_tolerance=0.14, name=f"txt_{txt}")
    bb = m.bounding_box()
    tw = max(bb[3] - bb[0], 1e-3)
    m = m.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])
    if tw > max_w:
        sc = max_w / tw
        m = m.scale([sc, sc, 1.0])
    return m


def _make_flat_hair_clip_bar(
    pts_outer: np.ndarray,
    z_thick: float = 5.4,
    bevel: float = 0.85,
    tunnel_cx: float = 0.0,
    tunnel_cy: float = 0.0,
    tunnel_w: float = 9.6,
) -> mf.Manifold:
    """Flat beveled hairpin base with guaranteed dead-flat Z=0 MW_66 hair-clip pass-through tunnel."""
    body = _beveled_poly(pts_outer, z_thick=z_thick, bevel=bevel, bot_bevel=0.28, name="hairclip_base")
    body = clip_flat_back(body, z_min=0.0)
    return apply_recessed_stitch_tunnel(
        body,
        cx=tunnel_cx,
        cy=tunnel_cy,
        bar_width=5.4,
        bar_thick=1.2,
        tunnel_w=tunnel_w,
        tunnel_h=min(2.1, z_thick - 2.4),
        pocket_len=3.0,
        axis="x",
    )


# ===========================================================================
# C001 — HOSHIMI MIYABI (Section 6)
# ===========================================================================
def c001_h01_section6_pauldron() -> mf.Manifold:
    """Curved single-side Section 6 layered angular armored shoulder pauldron (146x130mm arc)."""
    # Upper main hexagonal-tapered Section 6 carapace
    upper_pts = _subdivide_polygon(_ensure_ccw(np.array([
        [-58.0, 56.0], [54.0, 58.0], [72.0, 26.0], [66.0, -8.0],
        [44.0, -24.0], [-48.0, -22.0], [-70.0, -4.0], [-72.0, 30.0],
    ], dtype=np.float64)), max_edge=2.6)
    upper = _beveled_poly(upper_pts, z_thick=6.8, bevel=2.0, bot_bevel=0.45, center_peak_add=0.8, name="miyabi_pauld_up")

    # Stepped overlapping lower lame armor plate
    lower_pts = _subdivide_polygon(_ensure_ccw(np.array([
        [-56.0, -10.0], [54.0, -10.0], [62.0, -34.0], [42.0, -60.0],
        [-44.0, -60.0], [-62.0, -32.0],
    ], dtype=np.float64)), max_edge=2.6)
    lower = _beveled_poly(lower_pts, z_thick=5.4, bevel=1.5, bot_bevel=0.45, center_peak_add=0.4, name="miyabi_pauld_lo")

    # Sculpted dorsal armor keel ridge sweeping along upper shell
    k_L = [(-50.0, 42.0), (-14.0, 26.0), (18.0, 24.0), (54.0, 36.0)]
    k_R = [(-44.0, 26.0), (-12.0, 12.0), (16.0, 10.0), (50.0, 20.0)]
    keel = clip_flat_back_mm(build_sculpted_ribbon_mm(
        k_L, k_R, prof_baroque_keel(z_foot=4.5, z_peak_fn=9.4, sharpness=0.68), n_s=60, n_u=20, z_base=0.5, name="miyabi_keel",
    ))

    # Recessed Section 6 tactical diagonal vents + panel bevel seam (rotate locally BEFORE translating!)
    cuts = [
        _chamfered_box(36.0, 3.0, 2.8, bevel=0.4, cx=0.0, cy=0.0, z0=4.0).rotate([0.0, 0.0, -14.0]).translate([-22.0, -34.0, 0.0]),
        _chamfered_box(36.0, 3.0, 2.8, bevel=0.4, cx=0.0, cy=0.0, z0=4.0).rotate([0.0, 0.0, -14.0]).translate([-18.0, -44.0, 0.0]),
        _chamfered_box(22.0, 2.8, 2.8, bevel=0.4, cx=0.0, cy=0.0, z0=4.0).rotate([0.0, 0.0, 14.0]).translate([28.0, -38.0, 0.0]),
    ]
    # Raised hex emblem boss + 4 corner tactical socket bolts + top strap retention cleat
    hex_ang = np.linspace(0.0, 2.0 * math.pi, 6, endpoint=False) + math.pi / 6.0
    hex_em = _beveled_poly(np.column_stack([22.0 + 13.0 * np.cos(hex_ang), -36.0 + 13.0 * np.sin(hex_ang)]), z_thick=7.4, bevel=1.2, z_base=1.0, name="miyabi_hex")
    hex_in = _beveled_poly(np.column_stack([22.0 + 8.5 * np.cos(hex_ang), -36.0 + 8.5 * np.sin(hex_ang)]), z_thick=2.2, bevel=0.4, z_base=6.0, bot_bevel=0.0, name="miyabi_hex_in")
    bolts = union_all([
        _hex_bolt_boss(bx, by, 2.8, 3.5, 7.6)
        for (bx, by) in [(-46.0, 44.0), (44.0, 46.0), (-48.0, -12.0), (46.0, -12.0)]
    ])
    top_cleat = _chamfered_box(30.0, 10.0, 8.2, bevel=1.2, cx=0.0, cy=50.0, z0=0.0)
    flat = clip_flat_back_mm((upper + lower + keel + (hex_em - hex_in) + bolts + top_cleat) - union_all(cuts))

    # 3 hidden underside 1-inch shoulder-strap bridges (zero exterior breakthrough!)
    brs = [
        _make_clean_underside_bridge(0.0, 36.0, tun_w=24.0, tun_h=3.2, length=10.5, axis="y", base_embed=1.4),
        _make_clean_underside_bridge(-36.0, -28.0, tun_w=16.0, tun_h=3.0, length=10.0, axis="x", base_embed=1.4),
        _make_clean_underside_bridge(36.0, -28.0, tun_w=16.0, tun_h=3.0, length=10.0, axis="x", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=74.0, r_vert=106.0, bridges=None, max_edge_mm=2.2)


def c001_h02_armored_forearm_bracer() -> mf.Manifold:
    """Curved armored left forearm gauntlet bracer cuff (112x142mm arc, cylindrical wrap)."""
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-42.0, -70.0], [42.0, -70.0], [54.0, -24.0], [56.0, 36.0],
        [44.0, 70.0], [0.0, 76.0], [-44.0, 70.0], [-56.0, 36.0], [-54.0, -24.0],
    ], dtype=np.float64)), max_edge=2.6)
    base = _beveled_poly(outer, z_thick=5.8, bevel=1.6, bot_bevel=0.45, center_peak_add=0.6, name="miyabi_bracer")

    # Raised dorsal blade spine ridge along forearm length
    sp_L = [(-11.0, -60.0), (-14.0, -10.0), (-12.0, 40.0), (-3.5, 68.0)]
    sp_R = [(11.0, -60.0), (14.0, -10.0), (12.0, 40.0), (3.5, 68.0)]
    spine = clip_flat_back_mm(build_sculpted_ribbon_mm(
        sp_L, sp_R, prof_baroque_keel(z_foot=3.8, z_peak_fn=9.2, sharpness=0.72), n_s=64, n_u=22, z_base=0.4, name="miyabi_br_spine",
    ))
    # Wrist & elbow flared cuff bands
    wrist_band = _chamfered_box(84.0, 14.0, 7.6, bevel=1.3, cx=0.0, cy=-60.0, z0=0.0)
    elbow_band = _chamfered_box(88.0, 13.0, 7.4, bevel=1.3, cx=0.0, cy=54.0, z0=0.0)
    # Angled side vent ribs + 4 hex rivets (rotate locally BEFORE translating!)
    vents_r = union_all([
        _chamfered_box(22.0, 3.2, 2.4, bevel=0.4, cx=0.0, cy=0.0, z0=4.2).rotate([0.0, 0.0, 22.0]).translate([32.0, float(vy), 0.0])
        for vy in (-26.0, -10.0, 6.0, 22.0)
    ])
    bolts = union_all([
        _hex_bolt_boss(sx * 36.0, sy, 2.5, 3.0, 7.2)
        for sx in (-1.0, 1.0) for sy in (-46.0, 40.0)
    ])
    flat = clip_flat_back_mm(((base + spine + wrist_band + elbow_band) - mirror_x_union(vents_r)) + bolts)

    # 4 hidden underside strap bridges on inner left & right flanks
    brs = [
        _make_clean_underside_bridge(sx * 34.0, sy, tun_w=14.0, tun_h=2.8, length=10.0, axis="x", base_embed=1.4)
        for sx in (-1.0, 1.0) for sy in (-38.0, 34.0)
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=48.0, r_vert=None, bridges=None, max_edge_mm=1.65)


def c001_h03_fox_ribbon_hair_knot() -> mf.Manifold:
    """Tiered geometric Section 6 fox-ribbon hair-knot ornament with head-dome wrap."""
    # Swept upper origami ribbon wings (mirrored seamlessly via mirror_x_union)
    u_L = [(0.0, 12.0), (22.0, 26.0), (46.0, 32.0), (62.0, 22.0)]
    u_R = [(0.0, -2.0), (20.0, 6.0), (42.0, 12.0), (54.0, 4.0)]
    wing_up = clip_flat_back_mm(build_sculpted_ribbon_mm(
        u_L, u_R, prof_concave_fluted_band(z_foot=2.0, z_rim_in=6.8, z_rim_out=7.2, z_floor=5.0), n_s=56, n_u=24, z_base=-0.6, name="miyabi_bow_u",
    ))
    # Lower swept twin origami tails with sharp V-notched ends
    t_L = [(2.0, -4.0), (14.0, -22.0), (28.0, -46.0), (36.0, -64.0)]
    t_R = [(14.0, -6.0), (28.0, -22.0), (44.0, -42.0), (50.0, -56.0)]
    tail_r = clip_flat_back_mm(build_sculpted_ribbon_mm(
        t_L, t_R, prof_baroque_keel(z_foot=1.8, z_peak_fn=6.4, sharpness=0.62), n_s=52, n_u=20, z_base=-0.6, name="miyabi_tail",
    ))
    # Central geometric diamond knot plaque + faceted fox-eye jewel bezel
    knot_pts = np.array([[0.0, 20.0], [-18.0, 6.0], [-14.0, -14.0], [0.0, -20.0], [14.0, -14.0], [18.0, 6.0]], dtype=np.float64)
    knot = _beveled_poly(knot_pts, z_thick=8.2, bevel=1.8, z_base=0.0, name="miyabi_knot")
    bez = make_beveled_diamond_bezel_mm(0.0, 2.0, 11.5, 14.5, 8.2, 10.5, 4.8, 6.4, z_base=2.0, z_skirt=5.5, z_ridge=9.6, z_groove=6.8)
    gem = make_faceted_diamond_gem_mm(0.0, 2.0, 4.6, 6.2, z_base=5.0, z_girdle=7.8, z_apex=10.8)
    beads = mirror_x_union(
        make_domed_bead_mm(22.0, 14.0, 2.6, 2.6, z_base=2.0, z_foot=5.8, z_peak=8.2, n_ang=20, n_rad=7)
        + make_domed_bead_mm(38.0, 18.0, 2.4, 2.4, z_base=2.0, z_foot=5.8, z_peak=8.0, n_ang=20, n_rad=7)
    )
    flat = clip_flat_back_mm(mirror_x_union(wing_up + tail_r) + knot + bez + gem + beads)
    br = _make_clean_underside_bridge(0.0, 2.0, tun_w=10.4, tun_h=2.6, length=11.0, axis="y", base_embed=1.4)
    return apply_mw99_dome_wrap(flat + br, r_horiz=86.0, r_vert=140.0, bridges=None, max_edge_mm=2.0)


def c001_p03_scabbard_strap_lock() -> mf.Manifold:
    """Section 6 scabbard strap lock keeper plate with dual webbing slots & flush rear stitch mount."""
    outer = np.array([
        [-24.0, -16.0], [24.0, -16.0], [28.0, -10.0], [28.0, 10.0],
        [24.0, 16.0], [-24.0, 16.0], [-28.0, 10.0], [-28.0, -10.0],
    ], dtype=np.float64)
    base = _beveled_poly(outer, z_thick=7.6, bevel=1.4, bot_bevel=0.35, name="scab_lock")
    s1 = _beveled_slot_cutter(5.2, 24.0, 0.0, 7.6, flare=0.8, cx=-18.5, cy=0.0)
    s2 = _beveled_slot_cutter(5.2, 24.0, 0.0, 7.6, flare=0.8, cx=18.5, cy=0.0)
    bar = _chamfered_box(16.0, 24.0, 8.8, bevel=1.2, cx=0.0, cy=0.0, z0=0.0)
    grv = _chamfered_box(8.0, 16.0, 2.0, bevel=0.35, cx=0.0, cy=0.0, z0=7.6)
    bolts = _hex_bolt_boss(0.0, 9.5, 2.2, 5.0, 9.3) + _hex_bolt_boss(0.0, -9.5, 2.2, 5.0, 9.3)
    m = clip_flat_back(((base + bar) - (s1 + s2 + grv)) + bolts, z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=3.6, bar_thick=1.35, tunnel_w=2.4, tunnel_h=1.5, pocket_len=2.6, axis="y")
    return _ground_manifold(m)


# ===========================================================================
# C002 — JANE DOE (Criminal Investigation Special Response Team)
# ===========================================================================
def c002_h01_cobra_thigh_buckle() -> mf.Manifold:
    """Heavy tactical Cobra thigh-harness hero buckle with C^2 armor flutes, crimson jewel & D-ring."""
    base = make_tactical_qr_buckle(28.0, style="cobra", z_thick=8.8, part="frame_onepiece")
    # Sculpted C^2 beveled side-wing armor flutes sweeping along buckle shoulders (mirrored)
    fl_L = [(14.5, -16.0), (19.5, -6.0), (19.5, 6.0), (14.5, 16.0)]
    fl_R = [(10.5, -13.0), (13.8, -4.0), (13.8, 4.0), (10.5, 13.0)]
    flutes = mirror_x_union(clip_flat_back_mm(build_sculpted_ribbon_mm(
        fl_L, fl_R, prof_concave_fluted_band(z_foot=5.8, z_rim_in=9.6, z_rim_out=9.8, z_floor=8.2),
        n_s=44, n_u=18, z_base=2.0, name="jane_bkl_flute",
    )))
    # Central raised diamond warning bezel + faceted crimson stone + 3 knurled top latch ribs
    bez = make_beveled_diamond_bezel_mm(0.0, -2.5, 9.8, 10.2, 7.0, 7.2, 3.8, 4.0, z_base=4.5, z_skirt=7.6, z_ridge=10.8, z_groove=8.2)
    gem = make_faceted_diamond_gem_mm(0.0, -2.5, 3.6, 3.8, z_base=6.8, z_girdle=9.0, z_apex=11.8)
    knurls = union_all([
        _chamfered_box(16.0, 2.0, 2.2, bevel=0.38, cx=0.0, cy=float(ky), z0=7.8)
        for ky in (9.5, 12.6, 15.7)
    ])
    # 4 domed harness rivets + 4 recessed corner hex socket bolts
    rivs = union_all([
        make_domed_bead_mm(sx * 14.5, sy * 13.5, 2.5, 2.5, z_base=5.5, z_foot=8.4, z_peak=10.6, n_ang=22, n_rad=8)
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)
    ])
    bolts = union_all([
        _hex_bolt_boss(sx * 20.5, sy * 5.5, 2.0, 5.0, 9.6)
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)
    ])
    # Lower stepped D-ring chain attachment shackle with twin domed hinge bosses
    tab = _chamfered_box(20.0, 9.0, 6.8, bevel=1.1, cx=0.0, cy=-28.0, z0=0.0)
    tab_studs = mirror_x_union(make_domed_bead_mm(6.5, -27.2, 2.2, 2.2, z_base=4.0, z_foot=6.4, z_peak=8.2, n_ang=18, n_rad=7))
    ring = make_jump_ring_eyelet(0.0, -35.0, outer_r=8.8, hole_r=4.2, z_base=0.0, z_top=6.6, bevel=1.0, n_seg=48)
    full = clip_flat_back(base + flutes + bez + gem + knurls + rivs + bolts + tab + tab_studs + ring, z_min=0.0)
    return _ground_manifold(full)


def c002_h02_tactical_dclasp_collar() -> mf.Manifold:
    """Jane Doe CID-SRT compact front twin-ring tactical D-clasp V-collar with chamfered bar lock."""
    # Compact sleek front SRT V-collar (half_w=50mm, NOT a full wraparound band — super distinct!)
    half_w = 50.0
    xs = np.linspace(-half_w, half_w, 15)
    ys = -15.0 * np.cos(0.5 * math.pi * xs / half_w)  # dramatic V-dip at throat Y = -15 mm
    rail_hi = clip_flat_back_mm(build_sculpted_ribbon_mm(
        np.column_stack([xs, ys + 2.2]), np.column_stack([xs, ys + 8.0]),
        prof_baroque_keel(z_foot=1.8, z_peak_fn=5.8, sharpness=0.66), n_s=72, n_u=18, z_base=-0.6, name="jane_r_hi",
    ))
    rail_lo = clip_flat_back_mm(build_sculpted_ribbon_mm(
        np.column_stack([xs, ys - 7.8]), np.column_stack([xs, ys - 2.0]),
        prof_baroque_keel(z_foot=1.8, z_peak_fn=5.6, sharpness=0.66), n_s=72, n_u=18, z_base=-0.6, name="jane_r_lo",
    ))
    # End beveled SRT strap-receiver keeper blocks at X = ±45 mm
    y_end = -15.0 * math.cos(0.5 * math.pi * 45.0 / half_w)
    keepers_r = (
        _chamfered_box(11.0, 17.5, 6.4, bevel=1.1, cx=45.0, cy=y_end, z0=0.0)
        + make_domed_bead_mm(45.0, y_end + 5.0, 2.0, 2.0, z_base=3.0, z_foot=6.0, z_peak=7.8, n_ang=18, n_rad=7)
        + make_domed_bead_mm(45.0, y_end - 5.0, 2.0, 2.0, z_base=3.0, z_foot=6.0, z_peak=7.8, n_ang=18, n_rad=7)
    )
    # Articulated flanking twin tactical collar D-loops integrated at X = ±28 mm!
    y_loop = -15.0 * math.cos(0.5 * math.pi * 28.0 / half_w)
    loop_r = (
        make_jump_ring_eyelet(28.0, y_loop, outer_r=11.0, hole_r=5.8, z_base=0.0, z_top=6.6, bevel=1.05, n_seg=44)
        + _chamfered_box(10.5, 6.2, 7.6, bevel=0.9, cx=19.8, cy=y_loop, z0=0.0)
        + _chamfered_box(10.5, 6.2, 7.6, bevel=0.9, cx=36.2, cy=y_loop, z0=0.0)
        + _hex_bolt_boss(36.2, y_loop, 2.1, 4.0, 8.2)
    )
    # Central chamfered SRT front bar-lock clasp housing + descending tactical dagger-tag drop!
    lock_pts = np.array([
        [-15.5, -26.0], [15.5, -26.0], [19.5, -20.5], [19.5, -8.5],
        [15.5, -3.5], [-15.5, -3.5], [-19.5, -8.5], [-19.5, -20.5],
    ], dtype=np.float64)
    lock_body = _beveled_poly(lock_pts, z_thick=8.0, bevel=1.5, bot_bevel=0.35, name="jane_lock")
    lock_bay = _chamfered_box(24.0, 12.0, 2.2, bevel=0.45, cx=0.0, cy=-15.0, z0=6.6)
    lock_bar = _chamfered_box(20.0, 3.8, 2.6, bevel=0.5, cx=0.0, cy=-15.0, z0=6.0)
    # Descending tactical throat shield-tag pendant extending cleanly down to Y = -41 mm
    drop_pts = np.array([[-9.5, -23.0], [9.5, -23.0], [10.5, -33.0], [0.0, -41.5], [-10.5, -33.0]], dtype=np.float64)
    drop_tag = _beveled_poly(drop_pts, z_thick=6.2, bevel=1.2, bot_bevel=0.35, name="jane_dtag")
    drop_rib = _beveled_poly(np.array([[0.0, -26.0], [5.5, -32.5], [0.0, -37.5], [-5.5, -32.5]]), z_thick=2.2, bevel=0.4, z_base=5.2, bot_bevel=0.0, name="jane_drib")
    bez = make_beveled_diamond_bezel_mm(0.0, -15.0, 7.6, 10.4, 5.4, 7.4, 3.0, 4.2, z_base=4.0, z_skirt=7.0, z_ridge=9.8, z_groove=7.6)
    gem = make_faceted_diamond_gem_mm(0.0, -15.0, 2.9, 4.0, z_base=6.6, z_girdle=8.6, z_apex=10.8)
    lock_bolts = union_all([
        _hex_bolt_boss(sx * 14.0, -15.0 + sy * 7.2, 1.9, 4.5, 8.6)
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)
    ])
    flat = clip_flat_back_mm(
        rail_hi + rail_lo + mirror_x_union(keepers_r + loop_r)
        + ((lock_body - lock_bay) + lock_bar + drop_tag + drop_rib + bez + gem + lock_bolts)
    )
    brs = [
        _make_clean_underside_bridge(-44.0, y_end, tun_w=12.0, tun_h=2.8, length=9.0, axis="y", base_embed=1.3),
        _make_clean_underside_bridge(0.0, -15.0, tun_w=14.0, tun_h=2.8, length=9.5, axis="y", base_embed=1.3),
        _make_clean_underside_bridge(44.0, y_end, tun_w=12.0, tun_h=2.8, length=9.0, axis="y", base_embed=1.3),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=64.0, r_vert=None, bridges=None, max_edge_mm=1.65)


def c002_h03_hip_carabiner_holster() -> mf.Manifold:
    """Ornate rat-tail hip-chain tactical carabiner & dagger-holster belt clip with knurled gate."""
    # Clean un-subdivided convex chamfered tactical carabiner frame (zero inner bow-tie corner overlap!)
    outer_c = _ensure_ccw(np.array([
        [-16.0, 4.0], [16.0, 4.0], [24.0, 20.0], [22.0, 44.0],
        [10.0, 54.0], [-10.0, 54.0], [-22.0, 44.0], [-24.0, 20.0],
    ], dtype=np.float64))
    inner_c = _offset_polygon_inward(outer_c, 7.6)
    carab = make_beveled_frame_ring(outer_c, 0.5 * (outer_c + inner_c), inner_c, z_base=0.0, z_outer_lip=3.2, z_ridge=8.6, z_inner_lip=3.2, name="jane_carab")
    # Sculpted C^2 ergonomic dorsal spine flute sweeping up left carabiner rail
    sp_L = [(-22.5, 14.0), (-25.0, 28.0), (-22.0, 43.0), (-12.0, 52.0)]
    sp_R = [(-17.0, 15.0), (-19.0, 28.0), (-16.8, 41.0), (-9.0, 47.5)]
    spine = clip_flat_back_mm(build_sculpted_ribbon_mm(
        sp_L, sp_R, prof_baroque_keel(z_foot=4.5, z_peak_fn=10.2, sharpness=0.70), n_s=44, n_u=16, z_base=1.5, name="jane_cspine",
    ))
    # Genuine knurled screw-lock barrel sleeve on right gate rail + twin domed hinge bosses!
    gate_core = _chamfered_box(7.2, 20.0, 9.6, bevel=1.0, cx=19.8, cy=30.0, z0=0.0)
    gate_knurls = union_all([
        _chamfered_box(8.8, 1.8, 2.2, bevel=0.35, cx=19.8, cy=float(gy), z0=8.2)
        for gy in (22.5, 25.5, 28.5, 31.5, 34.5, 37.5)
    ])
    gate_pivots = (
        make_domed_bead_mm(19.6, 17.5, 3.0, 3.0, z_base=4.0, z_foot=8.2, z_peak=10.4, n_ang=22, n_rad=8)
        + make_domed_bead_mm(18.6, 42.5, 3.0, 3.0, z_base=4.0, z_foot=8.2, z_peak=10.4, n_ang=22, n_rad=8)
    )
    # Integrated lower dagger holster belt-clamp plate (Y = -40..+8) with recessed tactical bay
    clamp_pts = np.array([
        [-22.0, -40.0], [22.0, -40.0], [26.0, -28.0], [24.0, 8.0], [-24.0, 8.0], [-26.0, -28.0],
    ], dtype=np.float64)
    clamp = _beveled_poly(clamp_pts, z_thick=8.4, bevel=1.5, bot_bevel=0.35, name="jane_clamp")
    clamp_bay = _chamfered_box(34.0, 22.0, 2.2, bevel=0.5, cx=0.0, cy=-10.0, z0=7.0)
    belt_slot = _beveled_slot_cutter(32.0, 6.2, 0.0, 8.4, flare=0.85, cx=0.0, cy=-30.0)
    # Double-stacked crimson chevron armor relief + diamond center jewel + 4 bolts + 4 domed rivets
    chev1 = _beveled_poly(np.array([[0.0, -1.0], [-14.5, -10.0], [-14.5, -14.5], [0.0, -5.5], [14.5, -14.5], [14.5, -10.0]]), z_thick=3.2, bevel=0.55, z_base=6.6, bot_bevel=0.0, name="jane_chev1")
    chev2 = _beveled_poly(np.array([[0.0, -10.0], [-14.5, -19.0], [-14.5, -23.5], [0.0, -14.5], [14.5, -23.5], [14.5, -19.0]]), z_thick=3.2, bevel=0.55, z_base=6.6, bot_bevel=0.0, name="jane_chev2")
    gem = make_faceted_diamond_gem_mm(0.0, -11.0, 4.2, 5.2, z_base=6.5, z_girdle=9.0, z_apex=11.4)
    bolts = union_all([_hex_bolt_boss(sx * 19.5, sy, 2.2, 5.0, 9.2) for sx in (-1.0, 1.0) for sy in (-21.0, 2.5)])
    rivs = union_all([
        make_domed_bead_mm(sx * 19.5, -9.5, 2.3, 2.3, z_base=5.0, z_foot=8.0, z_peak=10.0, n_ang=20, n_rad=7)
        for sx in (-1.0, 1.0)
    ])
    side_eye = make_jump_ring_eyelet(-27.5, -12.0, outer_r=6.4, hole_r=2.9, z_base=0.0, z_top=6.2, bevel=0.85, n_seg=36)
    full = clip_flat_back(
        ((carab + spine + gate_core + gate_knurls + gate_pivots + (clamp - clamp_bay) + chev1 + chev2 + gem + bolts + rivs + side_eye) - belt_slot),
        z_min=0.0,
    )
    full = apply_magnet_pocket(full, cx=0.0, cy=-12.0, dia=8.2, depth=2.1)
    return _ground_manifold(full)


def c002_p02_studded_cuff_clasp() -> mf.Manifold:
    """Studded tactical cuff clasp with 3 pyramid rivets & twin beveled strap slots."""
    base = _chamfered_box(42.0, 22.0, 5.6, bevel=1.1, cx=0.0, cy=0.0, z0=0.0)
    s1 = _beveled_slot_cutter(4.6, 15.0, 0.0, 5.6, flare=0.7, cx=-15.2, cy=0.0)
    s2 = _beveled_slot_cutter(4.6, 15.0, 0.0, 5.6, flare=0.7, cx=15.2, cy=0.0)
    studs = union_all([_make_blunt_pyramid_spike(sx, 0.0, 3.6, 3.6, 3.5, 8.6, n_sides=4, rot_deg=45.0) for sx in (-7.5, 0.0, 7.5)])
    m = clip_flat_back((base - (s1 + s2)) + studs, z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=3.2, bar_thick=1.25, tunnel_w=2.2, tunnel_h=1.4, pocket_len=2.2, axis="y")
    return _ground_manifold(m)


def c002_p03_belt_keeper() -> mf.Manifold:
    """Chamfered tactical belt strap keeper bar with twin hex micro-bolts & flush rear stitch mount."""
    base = _chamfered_box(44.0, 16.0, 6.2, bevel=1.2, cx=0.0, cy=0.0, z0=0.0)
    rib = _chamfered_box(34.0, 6.4, 7.4, bevel=0.8, cx=0.0, cy=0.0, z0=0.0)
    bolts = _hex_bolt_boss(-15.5, 0.0, 2.3, 3.0, 6.8) + _hex_bolt_boss(15.5, 0.0, 2.3, 3.0, 6.8)
    m = clip_flat_back(base + rib + bolts, z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=3.6, bar_thick=1.35, tunnel_w=2.4, tunnel_h=1.5, pocket_len=2.6, axis="x")
    return _ground_manifold(m)


def c002_p05_boot_harness_dring() -> mf.Manifold:
    """Heavy tactical boot-strap harness plate with twin belt slots, bolts & heavy D-ring drop."""
    base = _chamfered_box(46.0, 30.0, 7.2, bevel=1.3, cx=0.0, cy=8.0, z0=0.0)
    s1 = _beveled_slot_cutter(5.0, 20.0, 0.0, 7.4, flare=0.75, cx=-16.5, cy=8.0)
    s2 = _beveled_slot_cutter(5.0, 20.0, 0.0, 7.4, flare=0.75, cx=16.5, cy=8.0)
    bolts = _hex_bolt_boss(-6.0, 14.0, 2.2, 4.0, 7.8) + _hex_bolt_boss(6.0, 14.0, 2.2, 4.0, 7.8)
    ring = make_jump_ring_eyelet(0.0, -13.0, outer_r=11.5, hole_r=6.4, z_base=0.0, z_top=6.6, bevel=0.95, n_seg=40)
    return _ground_manifold(clip_flat_back(((base - s1 - s2) + bolts + ring), z_min=0.0))


# ===========================================================================
# C003 — VIVIAN (Mockingbird)
# ===========================================================================
def c003_h01_jet_wing_hairpin() -> mf.Manifold:
    """Gothic jet-wing filigree hairpin pair with 3 swept acanthus feathers & crystal bezel."""
    # 3 sweeping C^2 gothic feather blades fanning asymmetrically from wing root (-28, -4)
    f1_L = [(-28.0, 2.0), (-2.0, 18.0), (26.0, 24.0), (48.0, 18.0)]
    f1_R = [(-26.0, -8.0), (0.0, 4.0), (24.0, 10.0), (42.0, 8.0)]
    f2_L = [(-24.0, -4.0), (2.0, 6.0), (24.0, 8.0), (38.0, 0.0)]
    f2_R = [(-20.0, -14.0), (2.0, -6.0), (18.0, -4.0), (30.0, -8.0)]
    f3_L = [(-22.0, -10.0), (-4.0, -12.0), (12.0, -12.0), (22.0, -18.0)]
    f3_R = [(-16.0, -18.0), (-2.0, -20.0), (8.0, -20.0), (15.0, -24.0)]
    feathers = union_all([
        clip_flat_back_mm(build_sculpted_ribbon_mm(f1_L, f1_R, prof_acanthus_blade(1.8, 1.8, 7.2, 0.40), n_s=56, n_u=22, z_base=-0.6, name="viv_f1")),
        clip_flat_back_mm(build_sculpted_ribbon_mm(f2_L, f2_R, prof_acanthus_blade(1.8, 1.8, 6.6, 0.42), n_s=48, n_u=20, z_base=-0.6, name="viv_f2")),
        clip_flat_back_mm(build_sculpted_ribbon_mm(f3_L, f3_R, prof_acanthus_blade(1.8, 1.8, 5.8, 0.45), n_s=40, n_u=18, z_base=-0.6, name="viv_f3")),
    ])
    # Gothic root bezel + faceted lilac crystal + scroll pearl cluster
    bez = make_beveled_diamond_bezel_mm(-20.0, -4.0, 11.0, 14.0, 7.8, 10.0, 4.4, 5.8, z_base=0.0, z_skirt=3.2, z_ridge=8.2, z_groove=5.4, rot_deg=-18.0)
    gem = make_faceted_diamond_gem_mm(-20.0, -4.0, 4.3, 5.6, z_base=3.0, z_girdle=6.4, z_apex=9.6, rot_deg=-18.0)
    beads = union_all([
        make_domed_bead_mm(bx, by, 2.5, 2.5, z_base=0.0, z_foot=4.2, z_peak=7.2, n_ang=20, n_rad=7)
        for (bx, by) in [(-8.0, 10.0), (6.0, 14.0), (-6.0, -14.0)]
    ])
    flat = clip_flat_back_mm(feathers + bez + gem + beads)
    br = _make_clean_underside_bridge(-6.0, 2.0, tun_w=10.4, tun_h=2.6, length=10.0, axis="y", base_embed=1.3)
    return apply_mw99_dome_wrap(flat + br, r_horiz=82.0, r_vert=136.0, bridges=None, max_edge_mm=2.0)


def c003_h02_umbrella_chest_brooch() -> mf.Manifold:
    """Faceted diamond-bezel Mockingbird gothic umbrella chest brooch with rear pin & magnet rig."""
    # Openwork gothic cathedral-arch filigree frame mirrored cleanly across X=0
    arch_L = [(0.0, 42.0), (14.0, 34.0), (26.0, 16.0), (28.0, -8.0), (18.0, -28.0), (0.0, -38.0)]
    arch_R = [(0.0, 32.0), (10.0, 25.0), (18.0, 12.0), (20.0, -6.0), (12.0, -22.0), (0.0, -28.0)]
    frame_r = clip_flat_back_mm(build_sculpted_ribbon_mm(
        arch_L, arch_R, prof_baroque_keel(z_foot=2.0, z_peak_fn=7.6, sharpness=0.65), n_s=64, n_u=22, z_base=-0.6, name="viv_arch",
    ))
    # Stylized gothic parasol scalloped canopy fan crowning the upper arch
    fan_r = union_all([
        _beveled_bar_2d((0.0, 14.0), (26.0 * math.cos(math.radians(a)), 14.0 + 24.0 * math.sin(math.radians(a))), width=3.8, z_thick=6.2, bevel=0.75)
        for a in (20.0, 50.0, 78.0)
    ])
    # Solid sculpted diamond center backing + deep V-groove bezel + towering faceted gem
    back_pl = _beveled_poly(np.array([[0.0, 32.0], [-20.0, 4.0], [0.0, -28.0], [20.0, 4.0]]), z_thick=5.2, bevel=1.2, name="viv_core")
    bez = make_beveled_diamond_bezel_mm(0.0, 2.0, 16.5, 22.5, 11.8, 16.5, 6.8, 9.8, z_base=0.0, z_skirt=4.0, z_ridge=9.6, z_groove=6.4)
    gem = make_faceted_diamond_gem_mm(0.0, 2.0, 6.5, 9.4, z_base=4.0, z_girdle=7.6, z_apex=11.4)
    # Crown star + 6 baroque pearls + lower chain eyelet
    crown_star = make_orthogonal_4pt_star_mm(0.0, 38.0, 8.5, 12.0, 7.5, 2.8, 2.8, z_base=0.0, z_skirt=2.4, z_valley=5.6, z_apex=8.8)
    pearls = mirror_x_union(union_all([
        make_domed_bead_mm(px, py, 3.0, 3.0, z_base=0.0, z_foot=4.5, z_peak=8.2, n_ang=22, n_rad=8)
        for (px, py) in [(22.0, 16.0), (24.0, -6.0), (14.0, -26.0)]
    ]))
    drop_eye = make_jump_ring_eyelet(0.0, -40.5, outer_r=5.2, hole_r=2.4, z_base=0.0, z_top=5.2, bevel=0.75, n_seg=32)
    full = clip_flat_back(mirror_x_union(frame_r + fan_r) + back_pl + bez + gem + crown_star + pearls + drop_eye, z_min=0.0)
    full = add_flat_brooch_rig_mm(full, brooch_xy=(0.0, 2.0), brooch_len=28.0, brooch_axis="y", magnets_xy=[(0.0, 2.0, 8.2)])
    return _ground_manifold(full)


def c003_h03_gothic_choker_clasp() -> mf.Manifold:
    """Curved lace-frame gothic choker centerpiece clasp with faceted drop bezel."""
    xs = np.linspace(-56.0, 56.0, 15)
    ys = 5.0 * np.cos(0.5 * math.pi * xs / 56.0)
    band = clip_flat_back_mm(build_sculpted_ribbon_mm(
        np.column_stack([xs, ys - 7.0]), np.column_stack([xs, ys + 7.0]),
        prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.2, z_rim_out=5.4, z_floor=3.8), n_s=72, n_u=22, z_base=-0.6, name="viv_chok_band",
    ))
    # Twin gothic lace scroll loops sweeping down below central band
    sc_L = [(6.0, 2.0), (22.0, -10.0), (38.0, -10.0), (50.0, -2.0)]
    sc_R = [(10.0, -6.0), (22.0, -18.0), (38.0, -18.0), (52.0, -8.0)]
    scroll = clip_flat_back_mm(build_sculpted_ribbon_mm(
        sc_L, sc_R, prof_baroque_keel(z_foot=1.8, z_peak_fn=5.8, sharpness=0.60), n_s=48, n_u=18, z_base=-0.6, name="viv_scroll",
    ))
    bez = make_beveled_diamond_bezel_mm(0.0, 1.0, 12.5, 16.5, 8.8, 11.8, 5.0, 7.0, z_base=0.0, z_skirt=3.2, z_ridge=8.4, z_groove=5.4)
    gem = make_faceted_diamond_gem_mm(0.0, 1.0, 4.8, 6.8, z_base=3.0, z_girdle=6.4, z_apex=9.8)
    beads = mirror_x_union(union_all([
        make_domed_bead_mm(bx, by, 2.4, 2.4, z_base=0.0, z_foot=3.8, z_peak=6.6, n_ang=20, n_rad=7)
        for (bx, by) in [(18.0, 4.0), (32.0, 1.0), (46.0, -2.0), (30.0, -14.0)]
    ]))
    eye = make_jump_ring_eyelet(0.0, -18.0, outer_r=5.2, hole_r=2.4, z_base=0.0, z_top=4.8, bevel=0.7, n_seg=32)
    flat = clip_flat_back_mm(band + mirror_x_union(scroll) + bez + gem + beads + eye)
    brs = [
        _make_clean_underside_bridge(-40.0, 1.0, tun_w=14.0, tun_h=2.8, length=9.5, axis="y", base_embed=1.3),
        _make_clean_underside_bridge(40.0, 1.0, tun_w=14.0, tun_h=2.8, length=9.5, axis="y", base_embed=1.3),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=66.0, r_vert=None, bridges=None, max_edge_mm=2.0)


def c003_p01_corset_chain_link() -> mf.Manifold:
    """Gothic faceted corset chain link with diamond ridge & twin end jump-ring eyelets."""
    ang = np.linspace(0.0, 2.0 * math.pi, 36, endpoint=False)
    ro = np.column_stack([15.0 * np.cos(ang), 9.5 * np.sin(ang)])
    ri = np.column_stack([10.5 * np.cos(ang), 5.2 * np.sin(ang)])
    ring = make_beveled_frame_ring(ro, 0.5 * (ro + ri), ri, z_base=0.0, z_outer_lip=1.6, z_ridge=4.8, z_inner_lip=1.6, name="viv_link")
    bar = make_faceted_diamond_gem_mm(0.0, 0.0, 5.4, 7.6, z_base=0.0, z_girdle=3.4, z_apex=5.8)
    e1 = make_jump_ring_eyelet(-17.5, 0.0, outer_r=4.2, hole_r=2.0, z_base=0.0, z_top=4.4, bevel=0.65, n_seg=28)
    e2 = make_jump_ring_eyelet(17.5, 0.0, outer_r=4.2, hole_r=2.0, z_base=0.0, z_top=4.4, bevel=0.65, n_seg=28)
    return _ground_manifold(clip_flat_back(ring + bar + e1 + e2, z_min=0.0))


def c003_p02_diamond_dress_stud() -> mf.Manifold:
    """Faceted gothic diamond bezel dress stud with 4 corner pearls, deep V-groove & rear stitch tunnel."""
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 12.0, 15.5, 8.6, 11.2, 5.2, 6.8, z_base=0.0, z_skirt=2.4, z_ridge=6.0, z_groove=3.8)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.0, 6.5, z_base=2.4, z_girdle=4.6, z_apex=7.4)
    pearls = union_all([
        make_domed_bead_mm(px, py, 2.2, 2.2, z_base=0.0, z_foot=2.6, z_peak=5.4, n_ang=18, n_rad=6)
        for (px, py) in [(0.0, 15.0), (0.0, -15.0), (-11.2, 0.0), (11.2, 0.0)]
    ])
    m = clip_flat_back(bez + gem + pearls, z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=3.2, bar_thick=1.25, tunnel_w=2.2, tunnel_h=1.4, pocket_len=2.2, axis="x")
    return _ground_manifold(m)


def c003_p03_baroque_cuff_clasp() -> mf.Manifold:
    """Victorian scalloped sleeve cuff clasp with diamond gem, domed pearls & rear magnet bay."""
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-22.0, -7.0], [-14.0, -12.0], [0.0, -13.0], [14.0, -12.0], [22.0, -7.0],
        [24.0, 0.0], [22.0, 7.0], [14.0, 12.0], [0.0, 13.0], [-14.0, 12.0], [-22.0, 7.0], [-24.0, 0.0],
    ], dtype=np.float64)), max_edge=2.5)
    base = _beveled_poly(outer, z_thick=5.4, bevel=1.2, bot_bevel=0.35, name="viv_cuff")
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 9.5, 10.5, 6.6, 7.4, 3.8, 4.2, z_base=2.0, z_skirt=4.6, z_ridge=7.2, z_groove=5.0)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 3.6, 4.0, z_base=4.0, z_girdle=5.8, z_apex=8.2)
    pearls = mirror_x_union(make_domed_bead_mm(15.5, 0.0, 3.2, 3.2, z_base=2.0, z_foot=4.8, z_peak=7.2, n_ang=22, n_rad=8))
    m = clip_flat_back(base + bez + gem + pearls, z_min=0.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground_manifold(m)


def c003_p04_mockingbird_feather_pin() -> mf.Manifold:
    """Sculpted C^2 gothic Mockingbird feather lapel pin with crystal root & rear magnet bay."""
    f_L = [(-26.0, 4.0), (-4.0, 12.0), (18.0, 11.0), (32.0, 2.0)]
    f_R = [(-26.0, -6.0), (-4.0, -10.0), (16.0, -7.0), (28.0, -2.0)]
    feather = clip_flat_back_mm(build_sculpted_ribbon_mm(f_L, f_R, prof_acanthus_blade(1.8, 1.8, 6.8, 0.42), n_s=52, n_u=20, z_base=-0.5, name="viv_fpin"))
    gem = make_faceted_diamond_gem_mm(-14.0, 0.0, 5.2, 6.8, z_base=2.0, z_girdle=5.6, z_apex=8.6)
    m = clip_flat_back(feather + gem, z_min=0.0)
    m = apply_magnet_pocket(m, cx=-4.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground_manifold(m)


def c003_p05_gothic_boot_buckle() -> mf.Manifold:
    """Ornate gothic pointed-arch boot/shoe strap buckle with central prong & corner pearls."""
    outer = np.array([[-22.0, -16.0], [22.0, -16.0], [26.0, 0.0], [22.0, 16.0], [-22.0, 16.0], [-26.0, 0.0]], dtype=np.float64)
    base = _beveled_poly(outer, z_thick=6.2, bevel=1.3, bot_bevel=0.35, name="viv_bbkl")
    s1 = _beveled_slot_cutter(6.0, 22.0, 0.0, 6.4, flare=0.75, cx=-10.5, cy=0.0)
    s2 = _beveled_slot_cutter(6.0, 22.0, 0.0, 6.4, flare=0.75, cx=10.5, cy=0.0)
    pearls = union_all([make_domed_bead_mm(sx * 19.0, sy * 11.5, 2.4, 2.4, z_base=2.5, z_foot=5.8, z_peak=7.8, n_ang=18, n_rad=6) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 3.6, 5.4, z_base=3.0, z_girdle=6.0, z_apex=8.0)
    return _ground_manifold(clip_flat_back((base - s1 - s2) + pearls + gem, z_min=0.0))


# ===========================================================================
# C004 — BELLE & WISE / PHAETHON (Random Play)
# ===========================================================================
def c004_h01_random_play_cassette_hero() -> mf.Manifold:
    """Oversized Random Play retro VHS/cassette-tape hero charm & badge with spoked reels."""
    W, H, Z = 84.0, 54.0, 9.4
    hw, hh = 0.5 * W, 0.5 * H
    c = 3.2
    outer = np.array([
        [-hw + c, -hh], [hw - c, -hh], [hw, -hh + c], [hw, hh - c],
        [hw - c, hh], [-hw + c, hh], [-hw, hh - c], [-hw, -hh + c],
    ], dtype=np.float64)
    body = _beveled_poly(outer, z_thick=Z, bevel=1.2, bot_bevel=0.4, name="rp_cass_body")

    # Recessed upper label bay + deeper central tape viewing window
    lbl_cut = _chamfered_box(0.86 * W, 0.56 * H, 2.2, bevel=0.45, cx=0.0, cy=0.14 * H, z0=Z - 1.6)
    win_cut = _chamfered_box(0.30 * W, 0.24 * H, 2.8, bevel=0.35, cx=0.0, cy=0.09 * H, z0=Z - 2.6)
    # Twin sculpted 6-tooth cassette tape reels with raised hub collars!
    reels = []
    for sx in (-1.0, 1.0):
        rx, ry = sx * 0.24 * W, 0.09 * H
        g_poly = _gear_polygon(6, 5.2, 7.6, tooth_frac=0.44) + np.array([rx, ry])
        reel = _beveled_poly(g_poly, z_thick=2.4, bevel=0.4, z_base=Z - 2.0, bot_bevel=0.0, name="rp_reel")
        ring_o = _poly_circle(rx, ry, 9.6, 9.6, 32)
        ring_i = _poly_circle(rx, ry, 7.4, 7.4, 32)
        rim = make_beveled_frame_ring(ring_o, 0.5 * (ring_o + ring_i), ring_i, z_base=Z - 2.2, z_outer_lip=Z - 0.6, z_ridge=Z + 0.5, z_inner_lip=Z - 0.6, name="rp_rim")
        reels.extend([reel, rim])

    # Crisp extruded "RP" Random Play branding above tape window + tape ruler tick bars!
    rp_txt = _make_extruded_text("RP", font_size=8.6, height=1.8, max_w=24.0).translate([0.0, 0.31 * H, Z - 1.9])
    ticks = union_all([
        _chamfered_box(1.5, 4.2, 1.5, bevel=0.25, cx=float(tx), cy=0.09 * H, z0=Z - 2.8)
        for tx in (-8.0, -4.0, 0.0, 4.0, 8.0)
    ])

    # Iconic raised trapezoidal lower pinch-roller bridge with 4 guide holes
    trap = np.array([[-0.34 * W, -hh], [0.34 * W, -hh], [0.27 * W, -0.44 * hh], [-0.27 * W, -0.44 * hh]], dtype=np.float64)
    bridge = _beveled_poly(trap, z_thick=Z + 1.4, bevel=0.9, z_base=0.0, bot_bevel=0.35, name="rp_trap")
    guide_cuts = union_all([
        mf.Manifold.cylinder(3.2, 2.2, 2.6, circular_segments=24).translate([gx, -0.74 * hh, Z - 1.2])
        for gx in (-16.0, -6.5, 6.5, 16.0)
    ])
    bolts = union_all([
        _hex_bolt_boss(sx * (hw - 4.2), sy * (hh - 4.2), 2.1, Z - 2.5, Z + 0.4)
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)
    ])
    eye = make_jump_ring_eyelet(hw - 6.0, hh + 3.6, outer_r=6.4, hole_r=3.2, z_base=0.0, z_top=Z * 0.72, bevel=0.85, n_seg=36)

    full = clip_flat_back(((body - lbl_cut - win_cut) + union_all(reels) + rp_txt + ticks + (bridge - guide_cuts) + bolts + eye), z_min=0.0)
    full = add_flat_brooch_rig_mm(full, brooch_xy=(0.0, 2.0), brooch_len=28.0, brooch_axis="x", magnets_xy=[(-20.0, 2.0, 8.2), (20.0, 2.0, 8.2)])
    return _ground_manifold(full)


def c004_h02_belle_jacket_belt_buckle() -> mf.Manifold:
    """Belle's sculpted Random Play layered jacket belt buckle with C^2 bumper rails & reel hubs."""
    W, H, Z = 88.0, 48.0, 9.4
    hw, hh = 0.5 * W, 0.5 * H
    outer = np.array([
        [-hw + 7.0, -hh], [hw - 7.0, -hh], [hw, -hh + 7.0], [hw, hh - 7.0],
        [hw - 7.0, hh], [-hw + 7.0, hh], [-hw, hh - 7.0], [-hw, -hh + 7.0],
    ], dtype=np.float64)
    body = _beveled_poly(outer, z_thick=Z, bevel=1.8, bot_bevel=0.45, name="belle_bkl")
    s1 = _beveled_slot_cutter(6.2, 34.0, 0.0, Z, flare=0.85, cx=-hw + 9.5, cy=0.0)
    s2 = _beveled_slot_cutter(6.2, 34.0, 0.0, Z, flare=0.85, cx=hw - 9.5, cy=0.0)
    bay = _chamfered_box(50.0, 32.0, 2.8, bevel=0.65, cx=0.0, cy=0.0, z0=Z - 2.0)

    # Sculpted C^2 concave-fluted upper & lower Random Play bumper rails framing the bay!
    rail_top = clip_flat_back_mm(build_sculpted_ribbon_mm(
        [(-28.0, 17.0), (-10.0, 18.6), (10.0, 18.6), (28.0, 17.0)],
        [(-28.0, 22.8), (-10.0, 23.6), (10.0, 23.6), (28.0, 22.8)],
        prof_concave_fluted_band(z_foot=6.4, z_rim_in=10.6, z_rim_out=10.8, z_floor=9.0),
        n_s=48, n_u=18, z_base=2.5, name="belle_rtop",
    ))
    rail_bot = rail_top.mirror([0.0, 1.0, 0.0])

    # Stepped clasp-tongue frame with recessed mirrored Random Play rewind/play chevron grooves!
    tongue_pts = np.array([
        [-21.0, -11.5], [21.0, -11.5], [24.0, 0.0], [21.0, 11.5], [-21.0, 11.5], [-24.0, 0.0],
    ], dtype=np.float64)
    tongue = _beveled_poly(tongue_pts, z_thick=3.4, bevel=0.85, z_base=Z - 2.4, bot_bevel=0.0, name="belle_med")
    chev_cut_r = _beveled_poly(
        np.array([[9.5, -5.8], [15.5, 0.0], [9.5, 5.8], [7.2, 3.8], [11.0, 0.0], [7.2, -3.8]], dtype=np.float64),
        z_thick=2.0, bevel=0.35, z_base=Z - 0.1, bot_bevel=0.0, name="belle_ccut",
    )
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 9.6, 8.6, 6.8, 6.0, 3.8, 3.4, z_base=Z - 2.0, z_skirt=Z + 0.2, z_ridge=Z + 2.4, z_groove=Z + 0.6)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 3.6, 3.2, z_base=Z - 0.6, z_girdle=Z + 1.2, z_apex=Z + 3.0)
    # Twin miniature 6-tooth Random Play cassette reel hubs flanking center + domed corner bolts!
    reels = mirror_x_union(
        _beveled_poly(_gear_polygon(6, 3.6, 5.4, tooth_frac=0.45) + np.array([15.8, 0.0]), z_thick=2.4, bevel=0.4, z_base=Z - 1.2, bot_bevel=0.0, name="belle_reel")
        + make_domed_bead_mm(15.8, 0.0, 2.2, 2.2, z_base=Z - 1.0, z_foot=Z + 0.8, z_peak=Z + 2.2, n_ang=20, n_rad=7)
    )
    domed_bolts = union_all([
        make_domed_bead_mm(sx * 25.5, sy * 15.8, 2.6, 2.6, z_base=Z - 2.5, z_foot=Z - 0.2, z_peak=Z + 1.8, n_ang=22, n_rad=8)
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)
    ])
    hex_bolts = union_all([
        _hex_bolt_boss(sx * 29.0, sy * 8.0, 1.9, Z - 2.5, Z + 0.6)
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)
    ])
    side_knurls = mirror_x_union(union_all([
        _chamfered_box(3.2, 2.2, 2.0, bevel=0.35, cx=hw - 2.6, cy=float(ky), z0=Z - 0.8)
        for ky in (-11.0, -5.5, 0.0, 5.5, 11.0)
    ]))
    full = clip_flat_back(
        ((body - s1 - s2 - bay) + rail_top + rail_bot + (tongue - mirror_x_union(chev_cut_r)) + bez + gem + reels + domed_bolts + hex_bolts + side_knurls),
        z_min=0.0,
    )
    full = apply_magnet_pocket(full, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground_manifold(full)


def c004_h03_wise_hdd_id_holder() -> mf.Manifold:
    """Wise's HDD tactical CR80 ID card lanyard holder with extruded HDD header plate & rivets."""
    holder = make_tactical_id_card_holder(54.0, 86.0, orientation="vertical", bevel_style="hex_tech")
    bb = holder.bounding_box()
    z_top = bb[5]
    y_bot = bb[1]
    y_top = bb[4]
    # Bespoke Phaethon HDD chin nameplate bar + waveform equalizer ribs + 4 domed corner rivets!
    plate = _chamfered_box(38.0, 8.6, 2.4, bevel=0.45, cx=0.0, cy=y_bot + 5.6, z0=z_top - 1.2)
    hdd_txt = _make_extruded_text("HDD", font_size=5.6, height=1.6, max_w=24.0).translate([0.0, y_bot + 5.6, z_top + 0.4])
    wf_r = union_all([
        _chamfered_box(2.0, float(wh), 1.6, bevel=0.25, cx=float(wx), cy=y_bot + 5.6, z0=z_top - 0.1)
        for (wx, wh) in [(13.5, 4.8), (16.2, 2.8)]
    ])
    rivs = union_all([
        make_domed_bead_mm(sx * 24.5, ry, 2.1, 2.1, z_base=z_top - 2.5, z_foot=z_top - 0.3, z_peak=z_top + 1.2, n_ang=18, n_rad=7)
        for sx in (-1.0, 1.0) for ry in (y_bot + 6.5, y_top - 14.0)
    ])
    full = clip_flat_back(holder + plate + hdd_txt + mirror_x_union(wf_r) + rivs, z_min=0.0)
    return _ground_manifold(full)


def c004_p01_belle_geometric_hairpin() -> mf.Manifold:
    """Belle's stepped geometric streetwear hairpin bar with triangle accent, tech studs & clip tunnel."""
    outer = np.array([[-28.0, -7.5], [24.0, -7.5], [30.0, 0.0], [24.0, 7.5], [-28.0, 7.5]], dtype=np.float64)
    base = _make_flat_hair_clip_bar(outer, z_thick=5.4, bevel=0.9, tunnel_cx=-2.0, tunnel_cy=0.0, tunnel_w=9.4)
    # Recessed tech groove + raised geometric diamond-play stud + 3 domed accent pips
    grv = _chamfered_box(32.0, 4.4, 1.6, bevel=0.3, cx=-4.0, cy=0.0, z0=4.4)
    tri = _beveled_poly(np.array([[10.0, -4.5], [20.0, 0.0], [10.0, 4.5]]), z_thick=2.2, bevel=0.4, z_base=4.2, bot_bevel=0.0, name="belle_tri")
    pips = union_all([
        make_domed_bead_mm(px, 0.0, 2.0, 2.0, z_base=3.0, z_foot=4.8, z_peak=6.6, n_ang=18, n_rad=6)
        for px in (-23.0, -14.0, -5.0)
    ])
    return _ground_manifold(clip_flat_back((base - grv) + tri + pips, z_min=0.0))


def c004_p02_jacket_snap_clip() -> mf.Manifold:
    """Random Play geometric square jacket snap plate with domed center & rear stitch tunnel."""
    outer = np.array([[-10.0, -12.0], [10.0, -12.0], [12.0, -10.0], [12.0, 10.0], [10.0, 12.0], [-10.0, 12.0], [-12.0, 10.0], [-12.0, -10.0]], dtype=np.float64)
    base = _beveled_poly(outer, z_thick=5.2, bevel=1.0, bot_bevel=0.3, name="rp_snap")
    bay = mf.Manifold.cylinder(2.0, 7.2, 8.0, circular_segments=28).translate([0.0, 0.0, 3.8])
    stud = make_domed_bead_mm(0.0, 0.0, 4.4, 4.4, z_base=2.5, z_foot=4.2, z_peak=6.6, n_ang=24, n_rad=8)
    m = clip_flat_back((base - bay) + stud, z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=3.2, bar_thick=1.25, tunnel_w=2.2, tunnel_h=1.4, pocket_len=2.2, axis="x")
    return _ground_manifold(m)


# ===========================================================================
# C005 — BURNICE WHITE (Sons of Calydon)
# ===========================================================================
def c005_h01_flame_biker_goggles() -> mf.Manifold:
    """Curved flame-frame biker goggles (IPD=64mm) with swept C^2 temple flames & strap bridges."""
    ipd_half = 32.0
    r_in, r_out, z_cup = 19.2, 26.8, 13.8
    prof_g = np.array([
        [r_in, 0.0], [r_out, 0.0], [r_out, 5.2], [r_out + 1.5, 6.6],
        [r_out + 1.5, z_cup - 2.0], [r_out - 0.8, z_cup], [r_in + 1.2, z_cup], [r_in, z_cup - 1.2],
    ], dtype=np.float64)
    cup_r = mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(prof_g)]), circular_segments=48).translate([ipd_half, 0.0, 0.0])
    rivs_r = union_all([
        make_domed_bead_mm(
            ipd_half + (r_out - 1.4) * math.cos(math.radians(a)), (r_out - 1.4) * math.sin(math.radians(a)),
            1.9, 1.9, z_base=z_cup - 2.2, z_foot=z_cup - 0.3, z_peak=z_cup + 1.3, n_ang=18, n_rad=6,
        )
        for a in (45.0, 135.0, 225.0, 315.0)
    ])
    # Bespoke swept C^2 Burnice flame-wing temple cowls flaring from outer goggle barrel!
    fl1_L = [(ipd_half + r_out - 4.0, 14.0), (70.0, 24.0), (84.0, 22.0), (94.0, 16.0)]
    fl1_R = [(ipd_half + r_out - 4.0, 2.0), (68.0, 10.0), (80.0, 10.0), (88.0, 8.0)]
    fl2_L = [(ipd_half + r_out - 4.0, 4.0), (72.0, 6.0), (86.0, 2.0), (96.0, -4.0)]
    fl2_R = [(ipd_half + r_out - 4.0, -10.0), (68.0, -8.0), (78.0, -10.0), (86.0, -12.0)]
    flame_r = (
        clip_flat_back_mm(build_sculpted_ribbon_mm(fl1_L, fl1_R, prof_acanthus_blade(2.0, 2.0, 7.6, 0.42), n_s=44, n_u=18, z_base=-0.6, name="burn_fl1"))
        + clip_flat_back_mm(build_sculpted_ribbon_mm(fl2_L, fl2_R, prof_acanthus_blade(2.0, 2.0, 7.0, 0.45), n_s=44, n_u=18, z_base=-0.6, name="burn_fl2"))
    )
    wing_r = _chamfered_box(24.0, 20.0, 6.2, bevel=1.1, cx=ipd_half + r_out + 8.0, cy=0.0, z0=0.0)
    nose = _chamfered_box(26.0, 11.5, 7.8, bevel=1.4, cx=0.0, cy=6.5, z0=0.0)
    nose_gem = make_faceted_diamond_gem_mm(0.0, 6.5, 4.4, 5.2, z_base=4.5, z_girdle=7.6, z_apex=10.2)
    flat = clip_flat_back_mm(mirror_x_union(cup_r + rivs_r + flame_r + wing_r) + nose + nose_gem)
    brs = [
        _make_clean_underside_bridge(-66.0, 0.0, tun_w=14.0, tun_h=3.0, length=10.5, axis="y", base_embed=1.4),
        _make_clean_underside_bridge(66.0, 0.0, tun_w=14.0, tun_h=3.0, length=10.5, axis="y", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=79.0, r_vert=132.0, bridges=None, max_edge_mm=2.2)


def c005_h02_calydon_gear_skull_buckle() -> mf.Manifold:
    """Sons of Calydon toothed-gear stylized biker skull belt buckle with belt slots & magnets."""
    Z = 9.2
    gear_pts = _gear_polygon(14, 34.0, 41.0, tooth_frac=0.45)
    gear = _beveled_poly(gear_pts, z_thick=Z, bevel=1.5, bot_bevel=0.4, name="burn_gear")
    # Flanking heavy biker strap-receiver wings
    wings = _chamfered_box(96.0, 48.0, 7.8, bevel=1.4, cx=0.0, cy=0.0, z0=0.0)
    s1 = _beveled_slot_cutter(6.2, 36.0, 0.0, 8.2, flare=0.85, cx=-41.0, cy=0.0)
    s2 = _beveled_slot_cutter(6.2, 36.0, 0.0, 8.2, flare=0.85, cx=41.0, cy=0.0)
    bay_cut = mf.Manifold.cylinder(3.2, 27.5, 29.5, circular_segments=48).translate([0.0, 0.0, Z - 2.2])

    # Stylized angular Sons of Calydon biker skull-crest relief inside gear bay!
    cranium = make_domed_bead_mm(0.0, 5.5, 16.5, 14.5, z_base=Z - 3.0, z_foot=Z - 0.4, z_peak=Z + 3.2, n_ang=32, n_rad=10)
    jaw = _beveled_poly(np.array([[-11.0, 2.0], [11.0, 2.0], [8.5, -17.5], [-8.5, -17.5]]), z_thick=4.6, bevel=1.0, z_base=Z - 2.6, bot_bevel=0.0, name="burn_jaw")
    cheeks = mirror_x_union(_beveled_poly(np.array([[9.0, 3.0], [18.5, 0.0], [15.5, -9.0], [8.0, -7.0]]), z_thick=4.2, bevel=0.85, z_base=Z - 2.4, bot_bevel=0.0, name="burn_chk"))
    # Fierce recessed angular eye sockets + nasal triangle + 3 tooth grooves
    eye_r = _beveled_poly(np.array([[3.2, 2.0], [12.5, 6.0], [11.5, -2.5], [4.0, -2.5]]), z_thick=4.5, bevel=0.5, z_base=Z - 0.5, bot_bevel=0.0, name="burn_eye")
    nose = _beveled_poly(np.array([[0.0, -2.0], [-2.8, -8.0], [2.8, -8.0]]), z_thick=4.5, bevel=0.3, z_base=Z - 0.8, bot_bevel=0.0, name="burn_nose")
    teeth = union_all([_chamfered_box(1.5, 6.0, 3.0, bevel=0.25, cx=float(tx), cy=-14.5, z0=Z + 0.6) for tx in (-4.2, 0.0, 4.2)])
    skull = (cranium + jaw + cheeks) - (mirror_x_union(eye_r) + nose + teeth)

    # 6 domed brass Sons of Calydon rim rivets + swept C^2 biker cheek flame flutes on wings!
    rim_rivs = union_all([
        make_domed_bead_mm(31.2 * math.cos(math.radians(a)), 31.2 * math.sin(math.radians(a)), 2.2, 2.2, z_base=Z - 2.5, z_foot=Z - 0.3, z_peak=Z + 1.5, n_ang=18, n_rad=7)
        for a in (30.0, 90.0, 150.0, 210.0, 270.0, 330.0)
    ])
    wf_L = [(27.0, 16.0), (35.0, 18.0), (43.0, 15.0)]
    wf_R = [(27.0, 8.0), (34.0, 10.0), (41.0, 8.0)]
    wing_fl = mirror_x_union(
        clip_flat_back_mm(build_sculpted_ribbon_mm(wf_L, wf_R, prof_acanthus_blade(5.0, 5.0, 9.6, 0.42), n_s=32, n_u=14, z_base=2.0, name="burn_wfl"))
        + clip_flat_back_mm(build_sculpted_ribbon_mm(wf_L, wf_R, prof_acanthus_blade(5.0, 5.0, 9.6, 0.42), n_s=32, n_u=14, z_base=2.0, name="burn_wfl2")).mirror([0.0, 1.0, 0.0])
    )
    full = clip_flat_back(((gear + wings) - s1 - s2 - bay_cut) + skull + rim_rivs + wing_fl, z_min=0.0)
    full = add_flat_brooch_rig_mm(full, magnets_xy=[(-18.0, 0.0, 8.2), (18.0, 0.0, 8.2)])
    return _ground_manifold(full)


def c005_h03_calydon_flame_cog_collar() -> mf.Manifold:
    """Burnice extra-wide deep-wrap Sons of Calydon riveted flame-stud gorget collar with twin cogs."""
    # Extra-wide high-collar biker gorget (half_w=88mm, h=32mm, deep wrap at r_horiz=72mm -> Z~64mm!)
    half_w = 88.0
    xs = np.linspace(-half_w, half_w, 19)
    ys = 5.0 * np.cos(0.5 * math.pi * xs / half_w)
    band = clip_flat_back_mm(build_sculpted_ribbon_mm(
        np.column_stack([xs, ys - 16.0]), np.column_stack([xs, ys + 16.0]),
        prof_concave_fluted_band(z_foot=2.2, z_rim_in=7.2, z_rim_out=7.4, z_floor=5.2),
        n_s=96, n_u=24, z_base=-0.6, name="burn_wband",
    ))
    # Heavy riveted double biker leather-welt studs along upper & lower gorget borders!
    rivs_r = union_all([
        make_domed_bead_mm(float(rx), 5.0 * math.cos(0.5 * math.pi * rx / half_w) + sy * 12.6, 2.5, 2.5, z_base=3.0, z_foot=6.8, z_peak=9.2, n_ang=18, n_rad=7)
        for rx in (22.0, 42.0, 62.0, 80.0) for sy in (-1.0, 1.0)
    ])
    # Twin flanking 10-tooth mechanical Sons of Calydon exhaust cog medallions at X = ±42 mm!
    yc = 5.0 * math.cos(0.5 * math.pi * 42.0 / half_w)
    cog_r = (
        _beveled_poly(_gear_polygon(10, 9.6, 13.4, 0.44) + np.array([42.0, yc]), z_thick=4.6, bevel=0.75, z_base=4.6, bot_bevel=0.0, name="burn_ccog")
        - mf.Manifold.cylinder(2.6, 5.6, 6.2, circular_segments=28).translate([42.0, yc, 7.6])
        + make_domed_bead_mm(42.0, yc, 4.0, 4.0, z_base=5.0, z_foot=8.0, z_peak=10.8, n_ang=22, n_rad=8)
    )
    # Swept C^2 2-tongue Nitro-Fuel biker flame plaques on outer gorget flanks (X = ±58..85 mm)!
    yf = 5.0 * math.cos(0.5 * math.pi * 70.0 / half_w)
    fl1_L = [(58.0, yf + 9.0), (71.0, yf + 10.5), (85.0, yf + 5.0)]
    fl1_R = [(58.0, yf + 1.5), (70.0, yf + 3.0), (82.0, yf + 0.8)]
    fl2_L = [(58.0, yf - 1.5), (71.0, yf - 2.5), (84.0, yf - 6.0)]
    fl2_R = [(58.0, yf - 9.0), (69.0, yf - 9.5), (80.0, yf - 10.0)]
    flames_r = (
        clip_flat_back_mm(build_sculpted_ribbon_mm(fl1_L, fl1_R, prof_acanthus_blade(4.4, 4.4, 9.6, 0.44), n_s=36, n_u=14, z_base=1.8, name="burn_cfl1"))
        + clip_flat_back_mm(build_sculpted_ribbon_mm(fl2_L, fl2_R, prof_acanthus_blade(4.4, 4.4, 9.2, 0.44), n_s=36, n_u=14, z_base=1.8, name="burn_cfl2"))
    )
    # Heavy central octagonal Nitro-Fuel biker buckle centerpiece (32x40 mm) with twin exhaust bars & gem
    ang8 = np.linspace(0.0, 2.0 * math.pi, 8, endpoint=False) + math.pi / 8.0
    med = _beveled_poly(np.column_stack([17.5 * np.cos(ang8), 5.0 + 21.0 * np.sin(ang8)]), z_thick=9.6, bevel=1.8, bot_bevel=0.4, name="burn_cmed")
    med_bay = _chamfered_box(20.0, 24.0, 2.4, bevel=0.45, cx=0.0, cy=5.0, z0=8.0)
    bez = make_beveled_diamond_bezel_mm(0.0, 5.0, 9.4, 12.2, 6.6, 8.6, 3.6, 4.8, z_base=5.0, z_skirt=8.4, z_ridge=11.6, z_groove=8.8)
    gem = make_faceted_diamond_gem_mm(0.0, 5.0, 3.4, 4.6, z_base=7.6, z_girdle=9.8, z_apex=12.6)
    flat = clip_flat_back_mm(band + mirror_x_union(rivs_r + cog_r + flames_r) + (med - med_bay) + bez + gem)
    brs = [
        _make_clean_underside_bridge(bx, 5.0 * math.cos(0.5 * math.pi * bx / half_w), tun_w=16.0, tun_h=2.8, length=10.0, axis="y", base_embed=1.3)
        for bx in (-60.0, 0.0, 60.0)
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=72.0, r_vert=None, bridges=None, max_edge_mm=1.65)


def c005_h04_flame_forearm_cuff() -> mf.Manifold:
    """Curved Burnice biker forearm flame-crest cuff guard with heat vents & 4 strap bridges."""
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-42.0, -52.0], [42.0, -52.0], [52.0, -16.0], [52.0, 22.0],
        [40.0, 52.0], [-40.0, 52.0], [-52.0, 22.0], [-52.0, -16.0],
    ], dtype=np.float64)), max_edge=2.6)
    base = _beveled_poly(outer, z_thick=5.8, bevel=1.6, bot_bevel=0.45, name="burn_cuff")
    # Swept 3-tongue Nitro-Fuel flame crest rising along dorsal forearm!
    fc_L = [(-10.0, -40.0), (-12.0, -6.0), (-6.0, 24.0), (-1.2, 46.0)]
    fc_R = [(10.0, -40.0), (12.0, -6.0), (6.0, 24.0), (1.2, 46.0)]
    fs_L = [(8.0, -34.0), (22.0, -12.0), (30.0, 12.0), (26.0, 32.0)]
    fs_R = [(18.0, -36.0), (32.0, -14.0), (38.0, 8.0), (31.0, 28.0)]
    flame_c = clip_flat_back_mm(build_sculpted_ribbon_mm(fc_L, fc_R, prof_baroque_keel(4.0, 9.6, sharpness=0.70), n_s=52, n_u=18, z_base=0.5, name="burn_fc"))
    flame_s = clip_flat_back_mm(build_sculpted_ribbon_mm(fs_L, fs_R, prof_acanthus_blade(3.6, 3.6, 8.4, 0.42), n_s=44, n_u=16, z_base=0.5, name="burn_fs"))
    rivs = union_all([make_domed_bead_mm(sx * 36.0, sy * 36.0, 2.8, 2.8, z_base=2.5, z_foot=5.4, z_peak=8.0, n_ang=20, n_rad=7) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])
    flat = clip_flat_back_mm(base + flame_c + mirror_x_union(flame_s) + rivs)
    brs = [
        _make_clean_underside_bridge(sx * 34.0, sy, tun_w=14.0, tun_h=2.8, length=9.5, axis="x", base_embed=1.4)
        for sx in (-1.0, 1.0) for sy in (-28.0, 26.0)
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=46.0, r_vert=None, bridges=None, max_edge_mm=1.55)


def c005_p01_flame_jacket_stud() -> mf.Manifold:
    """Swept 3-tongue beveled biker flame jacket stud with flush rear stitch tunnel."""
    f_c_L = [(-6.0, -14.0), (-7.0, -2.0), (-4.0, 10.0), (-0.8, 20.0)]
    f_c_R = [(6.0, -14.0), (7.0, -2.0), (4.0, 10.0), (0.8, 20.0)]
    f_s_L = [(3.0, -12.0), (10.0, -4.0), (14.0, 4.0), (13.0, 12.0)]
    f_s_R = [(8.0, -14.0), (15.0, -6.0), (17.0, 2.0), (14.5, 11.0)]
    center = clip_flat_back_mm(build_sculpted_ribbon_mm(f_c_L, f_c_R, prof_baroque_keel(1.8, 6.4, sharpness=0.65), n_s=44, n_u=18, z_base=-0.5, name="fl_c"))
    side = clip_flat_back_mm(build_sculpted_ribbon_mm(f_s_L, f_s_R, prof_baroque_keel(1.6, 5.4, sharpness=0.62), n_s=36, n_u=16, z_base=-0.5, name="fl_s"))
    base = make_domed_bead_mm(0.0, -10.0, 9.5, 7.5, z_base=0.0, z_foot=2.4, z_peak=6.2, n_ang=24, n_rad=8)
    m = clip_flat_back(center + mirror_x_union(side) + base, z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=-4.0, bar_width=3.2, bar_thick=1.25, tunnel_w=2.2, tunnel_h=1.4, pocket_len=2.2, axis="x")
    return _ground_manifold(m)


def c005_p02_burnice_cobra_clip() -> mf.Manifold:
    """Burnice Sons of Calydon 25mm harness Cobra buckle with raised flame-diamond bezel & brass rivets."""
    base = make_tactical_qr_buckle(25.0, style="cobra", z_thick=8.2, part="frame_onepiece")
    bez = make_beveled_diamond_bezel_mm(0.0, -1.0, 8.8, 10.6, 6.2, 7.6, 3.4, 4.2, z_base=5.0, z_skirt=7.6, z_ridge=10.2, z_groove=8.0)
    gem = make_faceted_diamond_gem_mm(0.0, -1.0, 3.2, 4.0, z_base=7.0, z_girdle=8.8, z_apex=11.0)
    rivs = mirror_x_union(make_domed_bead_mm(12.5, -1.0, 2.2, 2.2, z_base=5.0, z_foot=7.8, z_peak=9.6, n_ang=18, n_rad=7))
    return _ground_manifold(clip_flat_back(base + bez + gem + rivs, z_min=0.0))


def c005_p03_biker_strap_keeper() -> mf.Manifold:
    """Twin-riveted biker leather-strap keeper bar with domed brass studs & rear stitch mount."""
    base = _chamfered_box(46.0, 18.0, 6.4, bevel=1.3, cx=0.0, cy=0.0, z0=0.0)
    studs = union_all([make_domed_bead_mm(sx, 0.0, 3.8, 3.8, z_base=3.0, z_foot=6.0, z_peak=8.6, n_ang=24, n_rad=8) for sx in (-14.0, 0.0, 14.0)])
    m = clip_flat_back(base + studs, z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=3.6, bar_thick=1.35, tunnel_w=2.4, tunnel_h=1.5, pocket_len=2.6, axis="x")
    return _ground_manifold(m)


def c005_p05_biker_boot_buckle() -> mf.Manifold:
    """Heavy spiked biker boot-strap buckle with twin belt slots & 4 corner rivets."""
    base = _chamfered_box(54.0, 36.0, 7.2, bevel=1.4, cx=0.0, cy=0.0, z0=0.0)
    s1 = _beveled_slot_cutter(6.2, 24.0, 0.0, 7.4, flare=0.8, cx=-13.5, cy=0.0)
    s2 = _beveled_slot_cutter(6.2, 24.0, 0.0, 7.4, flare=0.8, cx=13.5, cy=0.0)
    spikes = union_all([_make_blunt_pyramid_spike(sx * 21.5, sy * 12.5, 3.2, 3.2, 4.0, 9.6, n_sides=4, rot_deg=45.0) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])
    return _ground_manifold(clip_flat_back((base - s1 - s2) + spikes, z_min=0.0))


# ===========================================================================
# C006 — LIGHTER (Sons of Calydon)
# ===========================================================================
def c006_h01_angular_biker_sunglasses() -> mf.Manifold:
    """Curved angular biker sunglasses (IPD=64mm) with bold double brow-bar & underside bridges."""
    ipd_half = 32.0
    # Sharp angular wraparound aviator/biker lens perimeter centered at X = +32 mm (zero inner corner bow-tie!)
    outer_r = _ensure_ccw(np.array([
        [ipd_half - 22.0, 14.0], [ipd_half + 24.0, 16.5], [ipd_half + 28.0, 4.0],
        [ipd_half + 20.0, -15.5], [ipd_half - 6.0, -17.0], [ipd_half - 24.0, -2.0],
    ], dtype=np.float64))
    inner_r = _offset_polygon_inward(outer_r, 5.2)
    rim_r = make_beveled_frame_ring(outer_r, 0.5 * (outer_r + inner_r), inner_r, z_base=0.0, z_outer_lip=2.4, z_ridge=6.6, z_inner_lip=2.4, name="lgt_lens_r")
    # Flared angular temple wings extending to ±78 mm
    wing_r = _beveled_poly(np.array([
        [ipd_half + 22.0, 16.0], [78.0, 13.0], [78.0, 1.0], [ipd_half + 23.0, 2.0],
    ], dtype=np.float64), z_thick=5.8, bevel=1.1, name="lgt_wing")
    rivs_r = _hex_bolt_boss(ipd_half + 25.0, 9.5, 2.1, 3.0, 6.8) + _hex_bolt_boss(68.0, 7.0, 2.1, 3.0, 6.4)
    # Bold double straight biker brow-bar + sculpted nose bridge
    brow_top = _chamfered_box(120.0, 5.2, 6.8, bevel=1.0, cx=0.0, cy=14.8, z0=0.0)
    nose_mid = _chamfered_box(24.0, 5.0, 5.8, bevel=0.9, cx=0.0, cy=4.5, z0=0.0)
    center_gem = make_faceted_diamond_gem_mm(0.0, 14.8, 3.4, 3.2, z_base=4.0, z_girdle=6.4, z_apex=8.2)
    flat = clip_flat_back_mm(mirror_x_union(rim_r + wing_r + rivs_r) + brow_top + nose_mid + center_gem)
    brs = [
        _make_clean_underside_bridge(-66.0, 7.0, tun_w=10.4, tun_h=2.8, length=9.5, axis="y", base_embed=1.3),
        _make_clean_underside_bridge(66.0, 7.0, tun_w=10.4, tun_h=2.8, length=9.5, axis="y", base_embed=1.3),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=78.0, r_vert=135.0, bridges=None, max_edge_mm=2.0)


def c006_h02_champion_belt_buckle() -> mf.Manifold:
    """Lighter's heavyweight Sons of Calydon champion winged belt-plate buckle."""
    W, H, Z = 106.0, 64.0, 10.6
    hw, hh = 0.5 * W, 0.5 * H
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-0.78 * hw, -0.78 * hh], [0.0, -hh], [0.78 * hw, -0.78 * hh], [hw, -0.20 * hh],
        [hw, 0.42 * hh], [0.72 * hw, hh], [-0.72 * hw, hh], [-hw, 0.42 * hh], [-hw, -0.20 * hh],
    ], dtype=np.float64)), max_edge=4.0)
    plaque = _beveled_poly(outer, z_thick=Z, bevel=2.2, bot_bevel=0.45, name="lgt_belt")
    s1 = _beveled_slot_cutter(6.2, 36.0, 0.0, Z, flare=0.85, cx=-hw + 9.0, cy=3.0)
    s2 = _beveled_slot_cutter(6.2, 36.0, 0.0, Z, flare=0.85, cx=hw - 9.0, cy=3.0)
    bay = _beveled_poly(_offset_polygon_inward(outer, 9.5), z_thick=3.2, bevel=0.7, z_base=Z - 2.4, bot_bevel=0.0, name="lgt_bay")

    # Swept mechanical exhaust wing-flutes flanking a central toothed Calydon champion wheel!
    w_L = [(14.0, 10.0), (28.0, 18.0), (42.0, 16.0)]
    w_R = [(14.0, -4.0), (28.0, 4.0), (40.0, 2.0)]
    wing_r = clip_flat_back_mm(build_sculpted_ribbon_mm(w_L, w_R, prof_acanthus_blade(Z - 3.0, Z - 3.0, Z + 1.8, 0.44), n_s=40, n_u=16, z_base=Z - 3.5, name="lgt_wing_r"))
    gear = _beveled_poly(_gear_polygon(10, 14.0, 18.5, 0.45), z_thick=3.6, bevel=0.55, z_base=Z - 2.6, bot_bevel=0.0, name="lgt_gear")
    star = make_radial_star_mm(0.0, 0.0, 5, 12.0, 12.0, 5.2, z_base=Z - 2.0, z_skirt=Z + 0.2, z_valley=Z + 1.0, z_apex=Z + 2.8)
    studs = union_all([
        make_domed_bead_mm(sx * 34.0, sy * 22.0, 2.8, 2.8, z_base=Z - 3.0, z_foot=Z - 0.3, z_peak=Z + 1.4, n_ang=20, n_rad=7)
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)
    ])
    bolts = union_all([
        _hex_bolt_boss(sx * 41.0, sy * 16.0, 2.2, Z - 2.5, Z + 0.6)
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)
    ])
    full = clip_flat_back(((plaque - s1 - s2 - bay) + mirror_x_union(wing_r) + gear + star + studs + bolts), z_min=0.0)
    full = add_flat_brooch_rig_mm(full, magnets_xy=[(-18.0, 0.0, 8.2), (18.0, 0.0, 8.2)])
    return _ground_manifold(full)


def c006_h03_knuckle_gauntlet_plate() -> mf.Manifold:
    """Curved armored knuckle-gauntlet dorsal hand plate with 4 impact ridges & exhaust vents."""
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-42.0, -44.0], [42.0, -44.0], [54.0, -12.0], [56.0, 24.0],
        [44.0, 42.0], [-44.0, 42.0], [-56.0, 24.0], [-54.0, -12.0],
    ], dtype=np.float64)), max_edge=2.6)
    base = _beveled_poly(outer, z_thick=6.2, bevel=1.8, bot_bevel=0.45, center_peak_add=0.6, name="lgt_gaunt")
    # 4 prominent armored knuckle-impact bevel blocks along front (+Y) rim!
    knucks = union_all([
        _beveled_poly(
            np.array([[kx - 8.5, 16.0], [kx + 8.5, 16.0], [kx + 6.8, 36.0], [kx - 6.8, 36.0]], dtype=np.float64),
            z_thick=10.6, bevel=1.8, z_base=2.0, bot_bevel=0.0, center_peak_add=0.9, name="lgt_knuck",
        )
        for kx in (-30.0, -10.0, 10.0, 30.0)
    ])
    # Sculpted dorsal piston spine + twin mechanical exhaust louver grooves
    sp_L = [(-12.0, -36.0), (-15.0, -10.0), (-10.0, 16.0)]
    sp_R = [(12.0, -36.0), (15.0, -10.0), (10.0, 16.0)]
    spine = clip_flat_back_mm(build_sculpted_ribbon_mm(sp_L, sp_R, prof_baroque_keel(4.2, 9.6, sharpness=0.68), n_s=44, n_u=18, z_base=0.5, name="lgt_sp"))
    vents_r = union_all([_chamfered_box(16.0, 3.2, 2.4, bevel=0.4, cx=32.0, cy=float(vy), z0=4.6) for vy in (-26.0, -16.0, -6.0)])
    bolts = union_all([_hex_bolt_boss(sx * 36.0, -34.0, 2.4, 3.0, 7.6) for sx in (-1.0, 1.0)])
    flat = clip_flat_back_mm(((base + knucks + spine) - mirror_x_union(vents_r)) + bolts)
    brs = [
        _make_clean_underside_bridge(-36.0, -12.0, tun_w=14.0, tun_h=2.8, length=10.0, axis="x", base_embed=1.4),
        _make_clean_underside_bridge(36.0, -12.0, tun_w=14.0, tun_h=2.8, length=10.0, axis="x", base_embed=1.4),
        _make_clean_underside_bridge(0.0, -32.0, tun_w=18.0, tun_h=2.8, length=9.5, axis="y", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=54.0, r_vert=122.0, bridges=None, max_edge_mm=2.2)


def c006_h04_scarf_collar_shield() -> mf.Manifold:
    """Curved Lighter biker collarbone scarf-clasp armor shield with twin exhaust ribs & bridges."""
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-56.0, 28.0], [56.0, 28.0], [60.0, 0.0], [42.0, -34.0],
        [0.0, -44.0], [-42.0, -34.0], [-60.0, 0.0],
    ], dtype=np.float64)), max_edge=2.8)
    base = _beveled_poly(outer, z_thick=6.4, bevel=1.8, bot_bevel=0.45, name="lgt_shld")
    # Raised angled Sons of Calydon twin exhaust chevrons + central beveled shield boss
    rib_L = [(14.0, 20.0), (36.0, 12.0), (48.0, -6.0)]
    rib_R = [(14.0, 6.0), (34.0, -2.0), (44.0, -18.0)]
    rib_r = clip_flat_back_mm(build_sculpted_ribbon_mm(rib_L, rib_R, prof_baroque_keel(4.2, 9.2, sharpness=0.66), n_s=44, n_u=18, z_base=0.5, name="lgt_srib"))
    bez = make_beveled_diamond_bezel_mm(0.0, 2.0, 14.0, 20.0, 9.8, 14.2, 5.4, 8.0, z_base=2.0, z_skirt=5.6, z_ridge=10.4, z_groove=7.2)
    gem = make_faceted_diamond_gem_mm(0.0, 2.0, 5.2, 7.8, z_base=5.0, z_girdle=8.2, z_apex=11.6)
    bolts = union_all([_hex_bolt_boss(sx * 44.0, 16.0, 2.6, 3.5, 7.6) for sx in (-1.0, 1.0)])
    flat = clip_flat_back_mm(base + mirror_x_union(rib_r) + bez + gem + bolts)
    brs = [
        _make_clean_underside_bridge(0.0, -22.0, tun_w=16.0, tun_h=2.8, length=9.5, axis="y", base_embed=1.4),
        _make_clean_underside_bridge(-38.0, 8.0, tun_w=14.0, tun_h=2.8, length=9.5, axis="x", base_embed=1.4),
        _make_clean_underside_bridge(38.0, 8.0, tun_w=14.0, tun_h=2.8, length=9.5, axis="x", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=115.0, r_vert=160.0, bridges=None, max_edge_mm=1.55)


def c006_p02_biker_collar_ring() -> mf.Manifold:
    """Heavy riveted Sons of Calydon biker jacket collar O-ring saddle tab."""
    tab = _chamfered_box(24.0, 16.0, 5.8, bevel=1.0, cx=0.0, cy=8.0, z0=0.0)
    riv = _hex_bolt_boss(0.0, 9.0, 2.8, 3.0, 6.6)
    ring = make_jump_ring_eyelet(0.0, -8.0, outer_r=12.5, hole_r=7.2, z_base=0.0, z_top=5.6, bevel=0.95, n_seg=44)
    m = clip_flat_back(tab + riv + ring, z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=8.0, bar_width=3.2, bar_thick=1.25, tunnel_w=2.2, tunnel_h=1.4, pocket_len=2.2, axis="x")
    return _ground_manifold(m)


def c006_p04_lighter_armband_cobra() -> mf.Manifold:
    """Lighter Sons of Calydon 28mm armband Cobra buckle with raised 10-tooth champion cog medallion."""
    base = make_tactical_qr_buckle(28.0, style="cobra", z_thick=8.6, part="frame_onepiece")
    cog = _beveled_poly(_gear_polygon(10, 7.6, 10.6, 0.44) + np.array([0.0, -1.2]), z_thick=3.0, bevel=0.55, z_base=7.4, bot_bevel=0.0, name="lgt_pcog")
    hub = make_domed_bead_mm(0.0, -1.2, 4.0, 4.0, z_base=8.0, z_foot=9.8, z_peak=11.8, n_ang=22, n_rad=8)
    return _ground_manifold(clip_flat_back(base + cog + hub, z_min=0.0))


def c006_p05_boot_harness_plate() -> mf.Manifold:
    """Heavy beveled biker boot-ankle harness armor plaque with twin strap slots & 4 hex bolts."""
    base = _chamfered_box(58.0, 34.0, 7.2, bevel=1.4, cx=0.0, cy=0.0, z0=0.0)
    s1 = _beveled_slot_cutter(5.6, 22.0, 0.0, 7.4, flare=0.8, cx=-21.5, cy=0.0)
    s2 = _beveled_slot_cutter(5.6, 22.0, 0.0, 7.4, flare=0.8, cx=21.5, cy=0.0)
    crest = _chamfered_box(24.0, 14.0, 8.8, bevel=1.2, cx=0.0, cy=0.0, z0=0.0)
    bolts = union_all([_hex_bolt_boss(sx * 12.0, sy * 11.5, 2.2, 4.0, 8.0) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])
    return _ground_manifold(clip_flat_back((base - s1 - s2) + crest + bolts, z_min=0.0))


# ===========================================================================
# C007 — ASABA HARUMASA (Section 6)
# ===========================================================================
def c007_h01_section6_headset_rig() -> mf.Manifold:
    """Curved Section 6 tactical temple headband & octagonal acoustic earpiece rig."""
    # Swept fluted headband arc sweeping from (-64, 16) down into the earpiece pod at (+44, -6)
    hb_L = [(-66.0, 22.0), (-30.0, 24.0), (8.0, 18.0), (36.0, 6.0)]
    hb_R = [(-64.0, 8.0), (-28.0, 10.0), (8.0, 4.0), (34.0, -8.0)]
    band = clip_flat_back_mm(build_sculpted_ribbon_mm(
        hb_L, hb_R, prof_concave_fluted_band(2.0, 6.0, 6.2, 4.6), n_s=64, n_u=22, z_base=-0.6, name="haru_hb",
    ))
    # Chamfered octagonal acoustic earpiece housing at (+46, -4)
    ang8 = np.linspace(0.0, 2.0 * math.pi, 8, endpoint=False) + math.pi / 8.0
    pod_pts = np.column_stack([46.0 + 22.0 * np.cos(ang8), -4.0 + 26.0 * np.sin(ang8)])
    pod = _beveled_poly(pod_pts, z_thick=10.6, bevel=2.0, bot_bevel=0.45, name="haru_pod")
    grille_bay = _chamfered_box(22.0, 28.0, 3.0, bevel=0.5, cx=46.0, cy=-4.0, z0=8.6)
    slats = union_all([_chamfered_box(20.0, 2.2, 2.2, bevel=0.35, cx=46.0, cy=float(sy), z0=8.2) for sy in (-12.0, -6.5, -1.0, 4.5)])
    # Boom mic nub + knurled comm dial + Section 6 hazard bezel (rotate locally BEFORE translating!)
    mic = _chamfered_box(24.0, 7.2, 5.8, bevel=0.9, cx=0.0, cy=0.0, z0=0.0).rotate([0.0, 0.0, 22.0]).translate([28.0, -20.0, 0.0])
    dial = _beveled_poly(_gear_polygon(10, 5.4, 6.8, 0.44) + np.array([46.0, -4.0]), z_thick=2.6, bevel=0.4, z_base=9.6, bot_bevel=0.0, name="haru_dial")
    bolts = union_all([_hex_bolt_boss(46.0 + sx * 14.0, -4.0 + sy * 16.0, 2.1, 6.0, 11.2) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])
    flat = clip_flat_back_mm(band + ((pod - grille_bay) + slats + dial + bolts) + mic)
    brs = [
        _make_clean_underside_bridge(-42.0, 16.0, tun_w=10.4, tun_h=2.6, length=9.5, axis="y", base_embed=1.3),
        _make_clean_underside_bridge(46.0, -4.0, tun_w=10.4, tun_h=2.6, length=10.5, axis="y", base_embed=1.3),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=76.0, r_vert=130.0, bridges=None, max_edge_mm=2.0)


def c007_h02_quiver_cobra_buckle() -> mf.Manifold:
    """Asaba Harumasa's Section 6 quiver-strap quick-release Cobra buckle with hex cap & armor flutes."""
    base = make_tactical_qr_buckle(32.0, style="cobra", z_thick=9.2, part="frame_onepiece")
    # Sculpted C^2 tactical shoulder armor flutes framing the buckle (knurled ears remain 100% exposed!)
    fl_L = [(16.5, -17.0), (21.5, -6.0), (21.5, 6.0), (16.5, 17.0)]
    fl_R = [(12.2, -14.0), (15.6, -4.0), (15.6, 4.0), (12.2, 14.0)]
    flutes = mirror_x_union(clip_flat_back_mm(build_sculpted_ribbon_mm(
        fl_L, fl_R, prof_concave_fluted_band(z_foot=6.2, z_rim_in=10.2, z_rim_out=10.4, z_floor=8.8),
        n_s=44, n_u=18, z_base=2.5, name="haru_cb_fl",
    )))
    # Raised beveled Section 6 hexagonal emblem armor cap over the lock center
    ang6 = np.linspace(0.0, 2.0 * math.pi, 6, endpoint=False) + math.pi / 2.0
    hex_cap = _beveled_poly(np.column_stack([14.2 * np.cos(ang6), -1.5 + 14.2 * np.sin(ang6)]), z_thick=3.4, bevel=0.85, z_base=7.6, bot_bevel=0.0, name="haru_hcap")
    hex_bay = _beveled_poly(np.column_stack([10.5 * np.cos(ang6), -1.5 + 10.5 * np.sin(ang6)]), z_thick=1.6, bevel=0.35, z_base=10.0, bot_bevel=0.0, name="haru_hbay")
    txt6 = _make_extruded_text("6", font_size=11.0, height=2.2, max_w=14.0).translate([0.0, -1.5, 9.8])
    rivs = union_all([
        make_domed_bead_mm(sx * 16.0, sy * 15.0, 2.4, 2.4, z_base=6.0, z_foot=8.8, z_peak=10.8, n_ang=20, n_rad=7)
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)
    ])
    full = clip_flat_back(base + flutes + (hex_cap - hex_bay) + txt6 + rivs, z_min=0.0)
    return _ground_manifold(full)


def c007_h03_archer_bracer_guard() -> mf.Manifold:
    """Curved ergonomic Section 6 archer bowstring forearm bracer guard with deflector keel."""
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-36.0, -72.0], [36.0, -72.0], [50.0, -18.0], [52.0, 40.0],
        [38.0, 72.0], [0.0, 78.0], [-38.0, 72.0], [-52.0, 40.0], [-50.0, -18.0],
    ], dtype=np.float64)), max_edge=2.6)
    base = _beveled_poly(outer, z_thick=5.8, bevel=1.6, bot_bevel=0.45, center_peak_add=0.5, name="haru_arch_br")
    # Sleek tapered bowstring deflector keel running center-top
    k_L = [(-8.0, -64.0), (-11.0, 0.0), (-7.0, 56.0), (-2.0, 72.0)]
    k_R = [(8.0, -64.0), (11.0, 0.0), (7.0, 56.0), (2.0, 72.0)]
    keel = clip_flat_back_mm(build_sculpted_ribbon_mm(k_L, k_R, prof_baroque_keel(4.0, 9.6, sharpness=0.75), n_s=64, n_u=20, z_base=0.4, name="haru_keel"))
    # Recessed hazard-stripe diagonal V-grooves + 4 recessed socket bolts + forearm cuff lip (rotate locally!)
    stripes_r = union_all([
        _chamfered_box(18.0, 3.2, 2.2, bevel=0.35, cx=0.0, cy=0.0, z0=4.4).rotate([0.0, 0.0, -28.0]).translate([28.0, float(sy), 0.0])
        for sy in (-32.0, -16.0, 0.0, 16.0, 32.0)
    ])
    cuff = _chamfered_box(76.0, 12.0, 7.6, bevel=1.2, cx=0.0, cy=-62.0, z0=0.0)
    bolts = union_all([_hex_bolt_boss(sx * 32.0, sy, 2.4, 3.0, 7.2) for sx in (-1.0, 1.0) for sy in (-50.0, 50.0)])
    flat = clip_flat_back_mm(((base + keel + cuff) - mirror_x_union(stripes_r)) + bolts)
    brs = [
        _make_clean_underside_bridge(sx * 30.0, sy, tun_w=14.0, tun_h=2.8, length=10.0, axis="x", base_embed=1.4)
        for sx in (-1.0, 1.0) for sy in (-36.0, 36.0)
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=44.0, r_vert=None, bridges=None, max_edge_mm=2.2)


def c007_h04_chest_harness_rig_plate() -> mf.Manifold:
    """Curved Asaba Harumasa Section 6 angular tactical chest-harness carapace plate."""
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-52.0, 34.0], [52.0, 34.0], [60.0, 8.0], [48.0, -34.0],
        [14.0, -44.0], [-14.0, -44.0], [-48.0, -34.0], [-60.0, 8.0],
    ], dtype=np.float64)), max_edge=2.8)
    base = _beveled_poly(outer, z_thick=6.8, bevel=1.8, bot_bevel=0.45, name="haru_ch")
    bay = _chamfered_box(66.0, 34.0, 2.6, bevel=0.5, cx=0.0, cy=2.0, z0=5.2)
    # Raised Section 6 hexagonal emblem + twin tactical diagonal brace ribs + 4 socket bolts
    ang6 = np.linspace(0.0, 2.0 * math.pi, 6, endpoint=False) + math.pi / 2.0
    hx = _beveled_poly(np.column_stack([16.5 * np.cos(ang6), 2.0 + 16.5 * np.sin(ang6)]), z_thick=8.0, bevel=1.3, z_base=2.0, name="haru_chx")
    hx_bay = _beveled_poly(np.column_stack([12.4 * np.cos(ang6), 2.0 + 12.4 * np.sin(ang6)]), z_thick=1.8, bevel=0.35, z_base=8.8, bot_bevel=0.0, name="haru_chxb")
    s6 = _make_extruded_text("S6", font_size=10.0, height=2.4, max_w=18.5).translate([0.0, 2.0, 8.6])
    ribs = mirror_x_union(_chamfered_box(16.0, 24.0, 7.6, bevel=0.9, cx=26.0, cy=2.0, z0=0.0))
    bolts = union_all([_hex_bolt_boss(sx * 44.0, sy * 22.0, 2.6, 3.5, 7.8) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])
    flat = clip_flat_back_mm(((base - bay) + (hx - hx_bay) + s6 + ribs + bolts))
    brs = [
        _make_clean_underside_bridge(-36.0, 14.0, tun_w=22.0, tun_h=3.0, length=10.0, axis="x", base_embed=1.4),
        _make_clean_underside_bridge(36.0, 14.0, tun_w=22.0, tun_h=3.0, length=10.0, axis="x", base_embed=1.4),
        _make_clean_underside_bridge(0.0, -28.0, tun_w=22.0, tun_h=3.0, length=10.0, axis="y", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=138.0, r_vert=190.0, bridges=None, max_edge_mm=2.2)


def c007_p02_tactical_sleeve_clip() -> mf.Manifold:
    """Section 6 sleeve armband retention clip with beveled rails & flush rear stitch mount."""
    base = _chamfered_box(38.0, 22.0, 6.0, bevel=1.1, cx=0.0, cy=0.0, z0=0.0)
    grv = _chamfered_box(24.0, 4.0, 1.8, bevel=0.35, cx=0.0, cy=0.0, z0=4.8)
    bolts = _hex_bolt_boss(-13.5, 0.0, 2.2, 3.0, 6.6) + _hex_bolt_boss(13.5, 0.0, 2.2, 3.0, 6.6)
    m = clip_flat_back((base - grv) + bolts, z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=3.2, bar_thick=1.25, tunnel_w=2.2, tunnel_h=1.4, pocket_len=2.2, axis="x")
    return _ground_manifold(m)


def c007_p03_tactical_cord_aglet() -> mf.Manifold:
    """Faceted octagonal tactical hoodie/jacket drawstring cord aglet (flat bed, 0 supports)."""
    # Split-flat faceted octagonal cylinder resting horizontally along Y with axial cord bore
    ang = np.linspace(0.0, 2.0 * math.pi, 8, endpoint=False) + math.pi / 8.0
    r_main, r_tip = 6.2, 4.4
    prof_m = np.column_stack([r_main * np.cos(ang), r_main * np.sin(ang)])
    prof_t = np.column_stack([r_tip * np.cos(ang), r_tip * np.sin(ang)])
    body = make_prism_from_rings(
        rings_xy=[prof_m * 0.92, prof_m, prof_m, prof_t],
        rings_z=[0.0, 1.5, 22.0, 32.0],
        close_bot_pt=[0.0, 0.0, 0.0],
        close_top_pt=[0.0, 0.0, 32.8],
        name="haru_aglet",
    ).rotate([-90.0, 0.0, 0.0])  # lay flat along +Y
    # 3 recessed grip rings + cord bore opening at -Y end
    rings = union_all([
        mf.Manifold.cylinder(1.6, 6.6, 6.6, circular_segments=16).rotate([-90.0, 0.0, 0.0]).translate([0.0, float(ry), 0.0])
        - mf.Manifold.cylinder(2.0, 5.3, 5.3, circular_segments=16).rotate([-90.0, 0.0, 0.0]).translate([0.0, float(ry) - 0.2, 0.0])
        for ry in (6.0, 11.0, 16.0)
    ])
    bore = mf.Manifold.cylinder(18.0, 2.4, 2.4, circular_segments=20).rotate([-90.0, 0.0, 0.0]).translate([0.0, -1.0, 0.0])
    # Ground flat on bottom facet!
    ag = body - rings - bore
    bb = ag.bounding_box()
    ag = clip_flat_back(ag.translate([0.0, 0.0, -bb[2] - 0.6]), z_min=0.0)
    return _ground_manifold(ag)


def c007_p04_harumasa_hex_clip() -> mf.Manifold:
    """Asaba Harumasa Section 6 25mm hex harness clip with raised tactical double rank chevron."""
    base = make_tactical_qr_buckle(25.0, style="hex_clasp", z_thick=7.6, part="frame_onepiece")
    ch1 = _beveled_poly(np.array([[0.0, 7.5], [-10.0, 1.5], [-10.0, -2.5], [0.0, 3.5], [10.0, -2.5], [10.0, 1.5]]), z_thick=2.4, bevel=0.45, z_base=6.6, bot_bevel=0.0, name="haru_hc1")
    ch2 = _beveled_poly(np.array([[0.0, 0.5], [-10.0, -5.5], [-10.0, -9.5], [0.0, -3.5], [10.0, -9.5], [10.0, -5.5]]), z_thick=2.4, bevel=0.45, z_base=6.6, bot_bevel=0.0, name="haru_hc2")
    bolts = mirror_x_union(_hex_bolt_boss(13.5, 0.0, 2.0, 4.5, 8.4))
    return _ground_manifold(clip_flat_back(base + ch1 + ch2 + bolts, z_min=0.0))


def c007_p05_archer_hand_guard() -> mf.Manifold:
    """Section 6 archer draw-hand armor plaque with twin strap slots, chevrons & rear magnet bay."""
    pts = np.array([[-24.0, -20.0], [24.0, -20.0], [28.0, 0.0], [20.0, 22.0], [-20.0, 22.0], [-28.0, 0.0]], dtype=np.float64)
    base = _beveled_poly(pts, z_thick=6.4, bevel=1.3, bot_bevel=0.35, name="haru_hand")
    s1 = _beveled_slot_cutter(4.8, 18.0, 0.0, 6.6, flare=0.7, cx=-19.0, cy=-4.0)
    s2 = _beveled_slot_cutter(4.8, 18.0, 0.0, 6.6, flare=0.7, cx=19.0, cy=-4.0)
    chev = _beveled_poly(np.array([[0.0, 12.0], [-11.0, 3.0], [-11.0, -2.0], [0.0, 7.0], [11.0, -2.0], [11.0, 3.0]]), z_thick=2.2, bevel=0.45, z_base=5.4, bot_bevel=0.0, name="haru_hchev")
    bolts = _hex_bolt_boss(-10.0, -12.0, 2.1, 3.0, 7.0) + _hex_bolt_boss(10.0, -12.0, 2.1, 3.0, 7.0)
    m = clip_flat_back(((base - s1 - s2) + chev + bolts), z_min=0.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground_manifold(m)


# ===========================================================================
# C008 — ELLEN JOE (Victoria Housekeeping)
# ===========================================================================
def c008_h01_shark_tooth_hairpin() -> mf.Manifold:
    """Sculpted Ellen Joe C^2 serrated shark-jaw geometric hairpin bar with keeled blades & X-bezel."""
    # Dead-flat Z=0 barrette backing with MW_66 hair-clip pass-through tunnel
    bar_pts = np.array([
        [-34.0, 0.5], [30.0, -1.5], [37.0, 4.5], [29.0, 12.2], [-32.0, 12.2], [-36.5, 6.2],
    ], dtype=np.float64)
    bar = _make_flat_hair_clip_bar(bar_pts, z_thick=5.6, bevel=1.0, tunnel_cx=-2.0, tunnel_cy=5.8, tunnel_w=9.8)
    # Sculpted C^2 concave-fluted shark-jaw dorsal spine ridge sweeping smoothly along top bar!
    sp_L = [(-34.5, 11.8), (-12.0, 13.0), (12.0, 12.4), (34.0, 8.4)]
    sp_R = [(-33.5, 2.0), (-12.0, 2.6), (12.0, 1.6), (32.5, 1.2)]
    spine = clip_flat_back_mm(build_sculpted_ribbon_mm(
        sp_L, sp_R, prof_concave_fluted_band(z_foot=3.2, z_rim_in=7.2, z_rim_out=7.6, z_floor=5.4),
        n_s=64, n_u=22, z_base=0.8, name="ell_hp_sp",
    ))
    # 5 C^2 sculpted keeled shark-tooth blades descending cleanly along -Y (con-safe blunted >= 1.6 mm tips!)
    teeth = []
    for k, tx in enumerate([-23.5, -12.0, -0.5, 11.0, 22.0]):
        h_t = 13.8 - 1.0 * abs(k - 2)
        t_L = [(tx - 5.2, 3.8), (tx - 3.6, -0.35 * h_t), (tx - 0.9, -h_t)]
        t_R = [(tx + 5.2, 3.8), (tx + 3.6, -0.35 * h_t), (tx + 0.9, -h_t)]
        teeth.append(clip_flat_back_mm(build_sculpted_ribbon_mm(
            t_L, t_R, prof_baroque_keel(z_foot=2.0, z_peak_fn=6.8, sharpness=0.74),
            n_s=28, n_u=14, z_base=-0.5, min_tip_w_mm=1.8, name=f"ell_st{k}",
        )))
    # Raised beveled crimson X-cross lock emblem + diamond bezel on tail + 5 domed metallic punk studs!
    x_bez = make_beveled_diamond_bezel_mm(-19.0, 6.8, 8.2, 6.8, 5.8, 4.8, 3.0, 2.6, z_base=3.0, z_skirt=6.2, z_ridge=8.6, z_groove=6.6)
    x1 = _chamfered_box(13.5, 2.8, 2.2, bevel=0.4, cx=0.0, cy=0.0, z0=6.6).rotate([0.0, 0.0, 34.0]).translate([-19.0, 6.8, 0.0])
    x2 = _chamfered_box(13.5, 2.8, 2.2, bevel=0.4, cx=0.0, cy=0.0, z0=6.6).rotate([0.0, 0.0, -34.0]).translate([-19.0, 6.8, 0.0])
    studs = union_all([
        make_domed_bead_mm(sx, 7.2 - 0.04 * sx, 2.3, 2.3, z_base=4.0, z_foot=6.4, z_peak=8.8, n_ang=20, n_rad=8)
        for sx in (-6.5, 2.5, 11.5, 20.5, 28.5)
    ])
    full = clip_flat_back(bar + spine + union_all(teeth) + x_bez + x1 + x2 + studs, z_min=0.0)
    return _ground_manifold(full)


def c008_h02_victoria_baroque_brooch() -> mf.Manifold:
    """Victoria Housekeeping baroque collar crest brooch with ribbon tails, gem & pin bay."""
    # Ornate symmetrical Victorian scroll frame
    s_L = [(0.0, 32.0), (16.0, 28.0), (28.0, 14.0), (24.0, -6.0), (10.0, -18.0), (0.0, -24.0)]
    s_R = [(0.0, 22.0), (12.0, 18.0), (18.0, 10.0), (16.0, -2.0), (6.0, -10.0), (0.0, -14.0)]
    scroll_r = clip_flat_back_mm(build_sculpted_ribbon_mm(s_L, s_R, prof_baroque_keel(2.0, 7.6, sharpness=0.62), n_s=56, n_u=22, z_base=-0.6, name="ell_scr"))
    # Crossed swallowtail gothic ribbon tails descending cleanly below
    t_L = [(2.0, -12.0), (10.0, -28.0), (18.0, -44.0)]
    t_R = [(12.0, -10.0), (22.0, -24.0), (30.0, -38.0)]
    tail_r = clip_flat_back_mm(build_sculpted_ribbon_mm(t_L, t_R, prof_concave_fluted_band(1.8, 5.4, 5.6, 4.0), n_s=44, n_u=18, z_base=-0.6, name="ell_tail"))
    # Central octagonal plaque + crimson faceted diamond jewel + pearl garland
    ang8 = np.linspace(0.0, 2.0 * math.pi, 8, endpoint=False) + math.pi / 8.0
    core = _beveled_poly(np.column_stack([18.5 * np.cos(ang8), 4.0 + 21.0 * np.sin(ang8)]), z_thick=5.8, bevel=1.4, name="ell_core")
    bez = make_beveled_diamond_bezel_mm(0.0, 4.0, 13.5, 17.5, 9.6, 12.6, 5.4, 7.4, z_base=2.0, z_skirt=5.0, z_ridge=9.6, z_groove=6.6)
    gem = make_faceted_diamond_gem_mm(0.0, 4.0, 5.2, 7.2, z_base=4.5, z_girdle=7.6, z_apex=11.0)
    pearls = mirror_x_union(union_all([
        make_domed_bead_mm(px, py, 2.8, 2.8, z_base=0.0, z_foot=4.8, z_peak=8.0, n_ang=22, n_rad=8)
        for (px, py) in [(22.0, 16.0), (20.0, -4.0), (10.0, 28.0)]
    ]))
    full = clip_flat_back(mirror_x_union(scroll_r + tail_r) + core + bez + gem + pearls, z_min=0.0)
    full = add_flat_brooch_rig_mm(full, brooch_xy=(0.0, 4.0), brooch_len=26.0, brooch_axis="y", magnets_xy=[(0.0, 4.0, 8.2)])
    return _ground_manifold(full)


def c008_h03_shark_tooth_gothic_choker() -> mf.Manifold:
    """Ellen Joe tall serrated shark-tooth Victoria Housekeeping Gothic choker with cathedral crest."""
    half_w = 68.0
    xs = np.linspace(-half_w, half_w, 17)
    ys = 8.0 * np.cos(0.5 * math.pi * xs / half_w)  # proud gothic scalloped collar arch
    band = clip_flat_back_mm(build_sculpted_ribbon_mm(
        np.column_stack([xs, ys - 7.5]), np.column_stack([xs, ys + 8.5]),
        prof_concave_fluted_band(2.0, 5.8, 6.0, 4.4), n_s=84, n_u=22, z_base=-0.6, name="ell_gband",
    ))
    # 6 bold downward-pointing (-Y) triangular sculpted shark-tooth blades descending dramatically below collar!
    teeth_r = []
    for tx, drop in [(23.0, 24.0), (40.0, 21.0), (56.0, 17.0)]:
        y0 = 8.0 * math.cos(0.5 * math.pi * tx / half_w)
        t_L = [(tx - 6.8, y0 - 3.5), (tx - 4.4, y0 - 3.5 - 0.42 * drop), (tx - 1.0, y0 - 3.5 - drop)]
        t_R = [(tx + 6.8, y0 - 3.5), (tx + 4.4, y0 - 3.5 - 0.42 * drop), (tx + 1.0, y0 - 3.5 - drop)]
        teeth_r.append(clip_flat_back_mm(build_sculpted_ribbon_mm(
            t_L, t_R, prof_baroque_keel(2.0, 7.6, sharpness=0.76),
            n_s=30, n_u=14, z_base=-0.5, min_tip_w_mm=2.0, name="ell_ctooth",
        )))
    # Upper Victoria Housekeeping gothic scalloped lace pearls along top edge
    pearls_r = union_all([
        make_domed_bead_mm(float(px), 8.0 * math.cos(0.5 * math.pi * px / half_w) + 6.2, 2.5, 2.5, z_base=2.5, z_foot=5.4, z_peak=8.0, n_ang=20, n_rad=7)
        for px in (22.0, 35.0, 48.0, 61.0)
    ])
    # Swept C^2 upper gothic volute scrolls framing the towering central shield crest!
    v_L = [(8.0, 18.0), (20.0, 27.0), (33.0, 23.0), (41.0, 14.0)]
    v_R = [(10.0, 10.5), (20.0, 18.0), (29.0, 15.0), (35.0, 8.0)]
    volute_r = clip_flat_back_mm(build_sculpted_ribbon_mm(
        v_L, v_R, prof_baroque_keel(2.0, 7.0, sharpness=0.64), n_s=40, n_u=16, z_base=-0.5, name="ell_vol",
    ))
    # Towering central stepped Victoria Housekeeping gothic cathedral shield-bezel crest (38x66 mm tall!)
    shield_pts = np.array([
        [0.0, 36.0], [-16.5, 25.0], [-19.0, 4.0], [-14.0, -16.0],
        [0.0, -32.0], [14.0, -16.0], [19.0, 4.0], [16.5, 25.0],
    ], dtype=np.float64)
    shield_out = _beveled_poly(shield_pts, z_thick=7.6, bevel=1.6, bot_bevel=0.4, name="ell_gsh")
    shield_step = _beveled_poly(_offset_polygon_inward(shield_pts, 4.8), z_thick=2.2, bevel=0.5, z_base=6.2, bot_bevel=0.0, name="ell_gshs")
    bez = make_beveled_diamond_bezel_mm(0.0, 4.0, 12.2, 18.5, 8.8, 13.2, 5.0, 7.6, z_base=3.0, z_skirt=6.8, z_ridge=11.0, z_groove=7.8)
    gem = make_faceted_diamond_gem_mm(0.0, 4.0, 4.8, 7.4, z_base=6.2, z_girdle=9.0, z_apex=12.6)
    crown_star = make_orthogonal_4pt_star_mm(0.0, 32.5, 8.0, 10.8, 7.2, 2.6, 2.6, z_base=2.0, z_skirt=5.8, z_valley=7.6, z_apex=10.4)
    drop_gem = make_faceted_diamond_gem_mm(0.0, -21.5, 4.2, 6.2, z_base=4.0, z_girdle=7.2, z_apex=9.8)
    flat = clip_flat_back_mm(
        band + mirror_x_union(union_all(teeth_r) + pearls_r + volute_r)
        + (shield_out - shield_step) + bez + gem + crown_star + drop_gem
    )
    brs = [
        _make_clean_underside_bridge(bx, 8.0 * math.cos(0.5 * math.pi * bx / half_w), tun_w=14.0, tun_h=2.8, length=9.5, axis="y", base_embed=1.3)
        for bx in (-46.0, 0.0, 46.0)
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=66.0, r_vert=None, bridges=None, max_edge_mm=1.65)


def c008_h04_maid_headband_crest() -> mf.Manifold:
    """Curved Ellen Joe Victoria Housekeeping scalloped gothic maid headband crest with 3 bridges."""
    half_w = 78.0
    xs = np.linspace(-half_w, half_w, 15)
    ys = 9.0 * np.cos(0.5 * math.pi * xs / half_w)
    hw_b = 5.4 - 1.5 * np.abs(xs / half_w)
    band = clip_flat_back_mm(build_sculpted_ribbon_mm(
        np.column_stack([xs, ys - hw_b]), np.column_stack([xs, ys + hw_b]),
        prof_concave_fluted_band(1.8, 5.2, 5.4, 3.8), n_s=88, n_u=22, z_base=-0.6, name="ell_hb",
    ))
    # 9 gothic scalloped lace fan arches along the upper brow + pearl drops!
    scallops: list[mf.Manifold] = []
    for sx in np.linspace(-60.0, 60.0, 9):
        y0 = 9.0 * math.cos(0.5 * math.pi * sx / half_w)
        h_s = 16.0 - 0.10 * abs(sx)
        arch_pts = np.array([
            [sx - 7.5, y0 + 1.0], [sx + 7.5, y0 + 1.0], [sx + 5.2, y0 + 0.72 * h_s],
            [sx, y0 + h_s], [sx - 5.2, y0 + 0.72 * h_s],
        ], dtype=np.float64)
        scallops.append(_beveled_poly(arch_pts, z_thick=4.8, bevel=1.0, z_base=0.0, name="ell_sc"))
        scallops.append(make_domed_bead_mm(float(sx), y0 + 0.52 * h_s, 2.2, 2.2, z_base=2.0, z_foot=4.4, z_peak=6.6, n_ang=18, n_rad=6))
    # Central faceted crimson bow-diamond jewel
    bez = make_beveled_diamond_bezel_mm(0.0, 12.0, 11.0, 13.5, 7.6, 9.6, 4.2, 5.6, z_base=0.0, z_skirt=3.2, z_ridge=8.2, z_groove=5.4)
    gem = make_faceted_diamond_gem_mm(0.0, 12.0, 4.0, 5.4, z_base=3.0, z_girdle=6.4, z_apex=9.8)
    flat = clip_flat_back_mm(band + union_all(scallops) + bez + gem)
    brs = [
        _make_clean_underside_bridge(0.0, 9.0, tun_w=10.4, tun_h=2.6, length=8.8, axis="y", base_embed=1.3),
        _make_clean_underside_bridge(-48.0, 5.5, tun_w=10.4, tun_h=2.6, length=8.8, axis="y", base_embed=1.3),
        _make_clean_underside_bridge(48.0, 5.5, tun_w=10.4, tun_h=2.6, length=8.8, axis="y", base_embed=1.3),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=80.5, r_vert=135.0, bridges=None, max_edge_mm=2.2)


def c008_p01_apron_strap_buckle() -> mf.Manifold:
    """Victoria Housekeeping chamfered apron strap slider buckle with corner pearl beads."""
    base = _chamfered_box(42.0, 28.0, 5.8, bevel=1.2, cx=0.0, cy=0.0, z0=0.0)
    s1 = _beveled_slot_cutter(5.6, 19.0, 0.0, 5.8, flare=0.75, cx=-11.5, cy=0.0)
    s2 = _beveled_slot_cutter(5.6, 19.0, 0.0, 5.8, flare=0.75, cx=11.5, cy=0.0)
    pearls = union_all([make_domed_bead_mm(sx * 17.5, sy * 10.5, 2.2, 2.2, z_base=2.5, z_foot=5.4, z_peak=7.2, n_ang=18, n_rad=6) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])
    return _ground_manifold(clip_flat_back((base - s1 - s2) + pearls, z_min=0.0))


def c008_p02_tail_ring_clip() -> mf.Manifold:
    """Chunky metallic shark-tail punk ring-clasp bracket with hex bolts & strap slots."""
    base = _chamfered_box(58.0, 24.0, 8.2, bevel=1.5, cx=0.0, cy=0.0, z0=0.0)
    s1 = _beveled_slot_cutter(5.6, 16.0, 0.0, 8.2, flare=0.8, cx=-21.0, cy=0.0)
    s2 = _beveled_slot_cutter(5.6, 16.0, 0.0, 8.2, flare=0.8, cx=21.0, cy=0.0)
    center_ring = make_jump_ring_eyelet(0.0, 0.0, outer_r=10.5, hole_r=5.2, z_base=2.0, z_top=9.6, bevel=1.1, n_seg=36)
    bolts = union_all([_hex_bolt_boss(sx * 13.0, sy * 7.5, 2.1, 4.0, 8.8) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])
    m = clip_flat_back((base - s1 - s2) + center_ring + bolts, z_min=0.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground_manifold(m)


def c008_p03_shark_ear_charm() -> mf.Manifold:
    """Miniature shark-fin & punk ring ear-piercing charm drop with top jump-ring eyelet."""
    fin_L = [(-2.0, 8.0), (-6.0, 0.0), (-8.5, -10.0)]
    fin_R = [(4.0, 8.0), (8.0, -2.0), (6.5, -12.0)]
    fin = clip_flat_back_mm(build_sculpted_ribbon_mm(fin_L, fin_R, prof_baroque_keel(1.6, 4.8, sharpness=0.68), n_s=36, n_u=16, z_base=-0.4, name="ell_fin"))
    eye = make_jump_ring_eyelet(1.0, 10.5, outer_r=4.2, hole_r=2.0, z_base=0.0, z_top=4.2, bevel=0.6, n_seg=28)
    stud = make_domed_bead_mm(0.5, -3.5, 2.2, 2.2, z_base=1.5, z_foot=4.2, z_peak=5.8, n_ang=18, n_rad=6)
    return _ground_manifold(clip_flat_back(fin + eye + stud, z_min=0.0))


def c008_p05_maid_shoe_buckle() -> mf.Manifold:
    """Scalloped gothic Mary-Jane maid shoe buckle with twin ribbon slots & diamond center."""
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-22.0, -14.0], [0.0, -17.0], [22.0, -14.0], [24.0, 0.0],
        [22.0, 14.0], [0.0, 17.0], [-22.0, 14.0], [-24.0, 0.0],
    ], dtype=np.float64)), max_edge=3.0)
    base = _beveled_poly(outer, z_thick=6.0, bevel=1.2, bot_bevel=0.35, name="ell_shoe")
    s1 = _beveled_slot_cutter(5.6, 20.0, 0.0, 6.2, flare=0.75, cx=-11.5, cy=0.0)
    s2 = _beveled_slot_cutter(5.6, 20.0, 0.0, 6.2, flare=0.75, cx=11.5, cy=0.0)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.4, 6.2, z_base=2.5, z_girdle=5.8, z_apex=8.2)
    pearls = union_all([make_domed_bead_mm(sx * 19.0, sy * 10.5, 2.2, 2.2, z_base=2.5, z_foot=5.6, z_peak=7.4, n_ang=18, n_rad=6) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])
    return _ground_manifold(clip_flat_back((base - s1 - s2) + gem + pearls, z_min=0.0))


def c008_p06_apron_bow_plaque() -> mf.Manifold:
    """Victoria Housekeeping scalloped waist-apron back-bow crest plaque with gem & rear brooch rig."""
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-38.0, -20.0], [-14.0, -26.0], [14.0, -26.0], [38.0, -20.0],
        [42.0, 0.0], [38.0, 20.0], [14.0, 26.0], [-14.0, 26.0], [-38.0, 20.0], [-42.0, 0.0],
    ], dtype=np.float64)), max_edge=3.5)
    base = _beveled_poly(outer, z_thick=6.8, bevel=1.6, bot_bevel=0.4, name="ell_abow")
    bay = _beveled_poly(_offset_polygon_inward(outer, 7.2), z_thick=2.2, bevel=0.5, z_base=5.4, bot_bevel=0.0, name="ell_abay")
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 16.0, 19.0, 11.4, 13.8, 6.4, 8.2, z_base=2.0, z_skirt=5.6, z_ridge=9.6, z_groove=6.8)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.2, 8.0, z_base=5.0, z_girdle=7.8, z_apex=11.0)
    pearls = mirror_x_union(union_all([make_domed_bead_mm(px, py, 2.6, 2.6, z_base=3.0, z_foot=6.2, z_peak=8.6, n_ang=18, n_rad=6) for (px, py) in [(26.0, 14.0), (26.0, -14.0), (34.0, 0.0)]]))
    m = clip_flat_back((base - bay) + bez + gem + pearls, z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=32.0, brooch_axis="x", magnets_xy=[(-20.0, 0.0, 8.2), (20.0, 0.0, 8.2)])
    return _ground_manifold(m)


# ===========================================================================
# C009 — NICOLE DEMARA (Cunning Hares)
# ===========================================================================
def c009_h01_cunning_hares_coin_buckle() -> mf.Manifold:
    """Oversized Cunning Hares coin-star belt buckle with 24 milled coin notches & 5-pt star."""
    Z = 9.4
    # Milled coin medallion outer silhouette (24 scalloped coin edge ridges!)
    ang = np.linspace(0.0, 2.0 * math.pi, 96, endpoint=False)
    r_coin = 35.5 + 1.4 * np.cos(24.0 * ang)
    coin_pts = np.column_stack([r_coin * np.cos(ang), r_coin * np.sin(ang)])
    coin = _beveled_poly(coin_pts, z_thick=Z, bevel=1.6, bot_bevel=0.4, name="nic_coin")
    wings = _chamfered_box(94.0, 44.0, 7.6, bevel=1.4, cx=0.0, cy=0.0, z0=0.0)
    s1 = _beveled_slot_cutter(6.0, 32.0, 0.0, 8.2, flare=0.85, cx=-40.0, cy=0.0)
    s2 = _beveled_slot_cutter(6.0, 32.0, 0.0, 8.2, flare=0.85, cx=40.0, cy=0.0)
    bay = mf.Manifold.cylinder(3.0, 27.5, 29.5, circular_segments=56).translate([0.0, 0.0, Z - 2.2])
    # Raised inner coin ring + proud 5-point faceted Cunning Hares star + 10 coin rim pearls!
    ro = _poly_circle(0.0, 0.0, 29.5, 29.5, 48)
    ri = _poly_circle(0.0, 0.0, 25.5, 25.5, 48)
    rim = make_beveled_frame_ring(ro, 0.5 * (ro + ri), ri, z_base=Z - 2.6, z_outer_lip=Z - 0.5, z_ridge=Z + 0.9, z_inner_lip=Z - 0.5, name="nic_rim")
    star = make_radial_star_mm(0.0, 0.0, 5, 23.0, 23.0, 10.0, z_base=Z - 2.4, z_skirt=Z - 0.2, z_valley=Z + 0.8, z_apex=Z + 3.2)
    pearls = union_all([
        make_domed_bead_mm(32.5 * math.cos(math.radians(k * 36.0)), 32.5 * math.sin(math.radians(k * 36.0)), 2.0, 2.0, z_base=Z - 2.0, z_foot=Z - 0.3, z_peak=Z + 1.1, n_ang=16, n_rad=6)
        for k in range(10)
    ])
    full = clip_flat_back(((coin + wings) - s1 - s2 - bay) + rim + star + pearls, z_min=0.0)
    full = add_flat_brooch_rig_mm(full, magnets_xy=[(-18.0, 0.0, 8.2), (18.0, 0.0, 8.2)])
    return _ground_manifold(full)


def c009_h02_chunky_hip_chain_link() -> mf.Manifold:
    """Chunky street-pop faceted curb hip-chain link assembly with central star bridge & eyelets."""
    # Oversized diamond-beveled stadium link ring
    ang = np.linspace(0.0, 2.0 * math.pi, 44, endpoint=False)
    ro = np.column_stack([28.0 * np.cos(ang), 18.0 * np.sin(ang)])
    ri = np.column_stack([18.5 * np.cos(ang), 9.0 * np.sin(ang)])
    link = make_beveled_frame_ring(ro, 0.5 * (ro + ri), ri, z_base=0.0, z_outer_lip=2.8, z_ridge=8.8, z_inner_lip=2.8, name="nic_chain")
    # Central cross-bar bridge with faceted 4-pt street sparkle star + domed corner studs
    bar = _chamfered_box(16.0, 28.0, 6.6, bevel=1.1, cx=0.0, cy=0.0, z0=0.0)
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 10.5, 13.5, 13.5, 3.8, 3.8, z_base=2.0, z_skirt=5.4, z_valley=7.6, z_apex=10.4)
    studs = union_all([make_domed_bead_mm(sx * 23.0, sy * 9.0, 2.4, 2.4, z_base=2.0, z_foot=6.2, z_peak=9.2, n_ang=18, n_rad=6) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])
    e1 = make_jump_ring_eyelet(-32.5, 0.0, outer_r=6.4, hole_r=3.2, z_base=0.0, z_top=6.8, bevel=0.9, n_seg=36)
    e2 = make_jump_ring_eyelet(32.5, 0.0, outer_r=6.4, hole_r=3.2, z_base=0.0, z_top=6.8, bevel=0.9, n_seg=36)
    full = clip_flat_back(link + bar + star + studs + e1 + e2, z_min=0.0)
    return _ground_manifold(full)


def c009_h03_geometric_hair_clasp() -> mf.Manifold:
    """Nicole's bold Y2K sculpted geometric hair-clasp bar with C^2 bezel rails & sparkle stars."""
    outer = np.array([
        [-34.0, -10.8], [34.0, -10.8], [39.5, -4.2], [39.5, 4.2],
        [34.0, 10.8], [-34.0, 10.8], [-39.5, 4.2], [-39.5, -4.2],
    ], dtype=np.float64)
    bar = _make_flat_hair_clip_bar(outer, z_thick=5.8, bevel=1.1, tunnel_cx=0.0, tunnel_cy=0.0, tunnel_w=9.8)
    bay = _chamfered_box(58.0, 11.4, 1.8, bevel=0.38, cx=0.0, cy=0.0, z0=4.6)
    # Sculpted C^2 concave-fluted upper & lower Y2K arch bezel rims framing the barrette!
    rim_top = clip_flat_back_mm(build_sculpted_ribbon_mm(
        [(-34.0, 6.2), (-14.0, 7.6), (14.0, 7.6), (34.0, 6.2)],
        [(-34.0, 10.8), (-14.0, 12.2), (14.0, 12.2), (34.0, 10.8)],
        prof_concave_fluted_band(z_foot=3.2, z_rim_in=7.2, z_rim_out=7.6, z_floor=5.6),
        n_s=52, n_u=18, z_base=0.8, name="nic_hp_rt",
    ))
    rim_bot = rim_top.mirror([0.0, 1.0, 0.0])
    # Central layered diamond star-bezel + towering 4-pt sparkle star + flanking coin-pad stars!
    c_bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 12.5, 11.8, 8.8, 8.2, 5.2, 4.8, z_base=2.5, z_skirt=5.6, z_ridge=8.2, z_groove=6.0)
    st_c = make_orthogonal_4pt_star_mm(0.0, 0.0, 11.2, 11.2, 11.2, 3.6, 3.6, z_base=3.0, z_skirt=5.8, z_valley=7.6, z_apex=10.4)
    pad_s = mirror_x_union(
        make_domed_bead_mm(20.5, 0.0, 7.4, 7.4, z_base=2.5, z_foot=4.8, z_peak=6.6, n_ang=28, n_rad=8)
        + make_orthogonal_4pt_star_mm(20.5, 0.0, 8.2, 8.2, 8.2, 2.7, 2.7, z_base=3.0, z_skirt=5.8, z_valley=7.0, z_apex=9.2)
    )
    # 8 domed Y2K metallic pearls along bezel rim + twin faceted corner diamond gems!
    pearls = union_all([
        make_domed_bead_mm(sx * px, sy * 9.0, 2.0, 2.0, z_base=3.5, z_foot=6.6, z_peak=8.6, n_ang=18, n_rad=7)
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0) for px in (11.5, 27.5)
    ])
    end_gems = mirror_x_union(make_faceted_diamond_gem_mm(33.0, 0.0, 4.2, 5.2, z_base=3.0, z_girdle=6.2, z_apex=8.8))
    full = clip_flat_back((bar - bay) + rim_top + rim_bot + c_bez + st_c + pad_s + pearls + end_gems, z_min=0.0)
    return _ground_manifold(full)


def c009_p01_choker_ring_charm() -> mf.Manifold:
    """Nicole street-glam choker O-ring pendant with upper strap collar & hanging star."""
    tab = _chamfered_box(22.0, 14.0, 6.0, bevel=1.0, cx=0.0, cy=16.0, z0=0.0)
    ring = make_jump_ring_eyelet(0.0, 0.0, outer_r=15.0, hole_r=9.4, z_base=0.0, z_top=6.0, bevel=1.0, n_seg=44)
    star = make_radial_star_mm(0.0, -18.5, 5, 9.5, 9.5, 4.2, z_base=0.0, z_skirt=2.4, z_valley=4.6, z_apex=6.8)
    m = clip_flat_back(tab + ring + star, z_min=0.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=16.0, dia=6.2, depth=2.0)
    return _ground_manifold(m)


def c009_p02_star_jacket_stud() -> mf.Manifold:
    """Faceted 5-point street-punk pyramid star jacket stud with collar & rear stitch tunnel."""
    base = _beveled_poly(_poly_circle(0.0, 0.0, 12.5, 12.5, 32), z_thick=4.2, bevel=0.8, name="nic_stud_b")
    star = make_radial_star_mm(0.0, 0.0, 5, 12.0, 12.0, 5.4, z_base=1.8, z_skirt=3.8, z_valley=5.4, z_apex=7.8)
    m = clip_flat_back(base + star, z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=3.2, bar_thick=1.25, tunnel_w=2.2, tunnel_h=1.4, pocket_len=2.2, axis="x")
    return _ground_manifold(m)


def c009_p04_cunning_hares_badge() -> mf.Manifold:
    """Nicole Cunning Hares 16-scallop milled coin lapel badge with central star & 4 sparkle dots."""
    ang = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
    r_c = 22.8 + 0.9 * np.cos(16.0 * ang)
    base = _beveled_poly(np.column_stack([r_c * np.cos(ang), r_c * np.sin(ang)]), z_thick=5.8, bevel=1.1, bot_bevel=0.35, name="nic_bdg")
    bay = mf.Manifold.cylinder(2.0, 16.5, 18.0, circular_segments=44).translate([0.0, 0.0, 4.4])
    star = make_radial_star_mm(0.0, 0.0, 5, 14.5, 14.5, 6.4, z_base=2.5, z_skirt=4.6, z_valley=5.8, z_apex=7.8)
    dots = union_all([
        make_domed_bead_mm(19.6 * math.cos(math.radians(a)), 19.6 * math.sin(math.radians(a)), 2.0, 2.0, z_base=3.0, z_foot=5.4, z_peak=7.0, n_ang=16, n_rad=6)
        for a in (0.0, 90.0, 180.0, 270.0)
    ])
    m = clip_flat_back((base - bay) + star + dots, z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=24.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])
    return _ground_manifold(m)


def c009_p05_street_bag_buckle() -> mf.Manifold:
    """Chunky Y2K street-fashion oversized bag/strap buckle with star center & corner pearls."""
    base = _chamfered_box(56.0, 40.0, 7.6, bevel=1.5, cx=0.0, cy=0.0, z0=0.0)
    s1 = _beveled_slot_cutter(6.2, 26.0, 0.0, 7.8, flare=0.85, cx=-15.5, cy=0.0)
    s2 = _beveled_slot_cutter(6.2, 26.0, 0.0, 7.8, flare=0.85, cx=15.5, cy=0.0)
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 9.5, 12.0, 12.0, 3.4, 3.4, z_base=3.0, z_skirt=6.8, z_valley=8.0, z_apex=10.2)
    pearls = union_all([make_domed_bead_mm(sx * 22.5, sy * 14.5, 2.5, 2.5, z_base=3.0, z_foot=7.0, z_peak=9.2, n_ang=18, n_rad=6) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])
    return _ground_manifold(clip_flat_back((base - s1 - s2) + star + pearls, z_min=0.0))


# ===========================================================================
# C010 — ANBY DEMARA (Cunning Hares)
# ===========================================================================
def c010_h01_tactical_headphone_cup() -> mf.Manifold:
    """Anby Demara tactical angled cyber headphone earcup with lightning trim & headband yoke."""
    cup = make_tactical_headphone_cup(w_mm=68.0, h_mm=84.0, z_depth=23.0, style="angular_tech", headband_slot_w=15.0)
    bb = cup.bounding_box()
    z_top = bb[5]
    # Add bespoke Anby cyber-lightning accent stripe & chamfered antenna jack on lower-front edge!
    bolt_pts = np.array([
        [-6.0, 18.0], [4.0, 18.0], [-1.0, 4.0], [7.0, 4.0], [-5.0, -18.0], [0.0, -4.0], [-7.5, -4.0],
    ], dtype=np.float64)
    bolt = _beveled_poly(bolt_pts, z_thick=2.4, bevel=0.4, z_base=z_top - 3.0, bot_bevel=0.0, name="anby_bolt")
    jack = mf.Manifold.cylinder(9.0, 4.2, 3.4, circular_segments=22).rotate([90.0, 0.0, 0.0]).translate([14.0, bb[1] + 4.0, 9.0])
    full = clip_flat_back(cup + bolt + jack, z_min=0.0)
    return _ground_manifold(full)


def c010_h02_tech_collar_power_clasp() -> mf.Manifold:
    """Curved Anby techwear collar power-pack carapace clasp with dual heatsink vents & bridges."""
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-64.0, -14.0], [-40.0, -21.0], [40.0, -21.0], [64.0, -14.0],
        [68.0, 4.0], [52.0, 20.0], [-52.0, 20.0], [-68.0, 4.0],
    ], dtype=np.float64)), max_edge=2.6)
    base = _beveled_poly(outer, z_thick=7.4, bevel=1.8, bot_bevel=0.45, name="anby_col")
    # Recessed twin cyber-lime heatsink coolant bays + 4 raised fins per side!
    bay_r = _chamfered_box(24.0, 22.0, 3.0, bevel=0.5, cx=34.0, cy=0.0, z0=5.4)
    fins_r = union_all([_chamfered_box(20.0, 2.2, 2.2, bevel=0.35, cx=34.0, cy=float(fy), z0=5.0) for fy in (-7.5, -2.5, 2.5, 7.5)])
    # Central raised power-core battery lock block + diamond LED bezel + 4 hex bolts
    core = _chamfered_box(28.0, 34.0, 9.6, bevel=1.6, cx=0.0, cy=0.0, z0=0.0)
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 9.0, 12.0, 6.2, 8.6, 3.4, 5.0, z_base=5.0, z_skirt=8.6, z_ridge=11.0, z_groove=8.8)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 3.3, 4.8, z_base=7.5, z_girdle=9.6, z_apex=11.8)
    bolts = union_all([_hex_bolt_boss(sx * 54.0, sy * 9.0, 2.2, 4.0, 8.0) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])
    flat = clip_flat_back_mm(((base - mirror_x_union(bay_r)) + mirror_x_union(fins_r) + core + bez + gem + bolts))
    brs = [
        _make_clean_underside_bridge(bx, 0.0, tun_w=14.0, tun_h=2.8, length=10.0, axis="y", base_embed=1.4)
        for bx in (-44.0, 0.0, 44.0)
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=72.0, r_vert=None, bridges=None, max_edge_mm=2.0)


def c010_h03_chest_qr_buckle() -> mf.Manifold:
    """Anby's heavy wide cyberpunk chest-harness QR buckle with flared release ears & lightning matrix."""
    # Base side_release buckle spans X=[-21.2, 21.2], Y=[-24.0, 24.0], Z=[0, 9.2]
    base = make_tactical_qr_buckle(30.0, style="side_release", z_thick=9.2, part="frame_onepiece")
    # Extended heavy armored side-release receiver wings welded cleanly from X=±14 out to X=±38 mm!
    ext_wing_r = _beveled_poly(
        np.array([[14.0, -18.5], [31.5, -15.5], [38.0, -9.0], [38.0, 9.0], [31.5, 15.5], [14.0, 18.5]], dtype=np.float64),
        z_thick=8.2, bevel=1.4, bot_bevel=0.4, name="anby_ext_wg",
    )
    ext_slot_r = _beveled_slot_cutter(5.4, 22.0, 0.0, 8.6, flare=0.75, cx=27.5, cy=0.0)
    # Knurled release thumb-ears welded solidly along outer X=33..37 mm rim (ZERO floating islands!)
    ears_knurl_r = union_all([
        _chamfered_box(5.0, 2.2, 2.4, bevel=0.35, cx=34.5, cy=float(ky), z0=7.2)
        for ky in (-7.5, -2.5, 2.5, 7.5)
    ])
    # Sculpted C^2 angled tactical shoulder armor flutes framing the central battery-lock core!
    wg_L = [(14.5, -17.0), (20.8, -7.0), (20.8, 7.0), (14.5, 17.0)]
    wg_R = [(10.2, -14.0), (15.2, -5.0), (15.2, 5.0), (10.2, 14.0)]
    flutes_r = clip_flat_back_mm(build_sculpted_ribbon_mm(
        wg_L, wg_R, prof_concave_fluted_band(z_foot=6.2, z_rim_in=10.6, z_rim_out=11.0, z_floor=9.0),
        n_s=44, n_u=18, z_base=2.5, name="anby_qr_wg",
    ))
    # Recessed lightning-matrix heatsink bay on center armor plate + 5 chamfered coolant fins
    bay = _chamfered_box(24.0, 24.0, 2.4, bevel=0.5, cx=0.0, cy=0.0, z0=7.6)
    fins = union_all([
        _chamfered_box(20.0, 1.8, 1.8, bevel=0.3, cx=0.0, cy=float(fy), z0=7.0)
        for fy in (-8.4, -4.2, 0.0, 4.2, 8.4)
    ])
    # Raised double cyber-lightning chevrons framing the central diamond power-core bezel & faceted gem!
    c1 = mirror_x_union(_beveled_bar_2d((0.0, 13.8), (11.8, 7.6), width=3.0, z_thick=10.6, bevel=0.45))
    c2 = mirror_x_union(_beveled_bar_2d((0.0, -13.8), (11.8, -7.6), width=3.0, z_thick=10.6, bevel=0.45))
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 8.4, 9.6, 5.8, 6.8, 3.2, 3.8, z_base=6.0, z_skirt=8.8, z_ridge=11.8, z_groove=9.2)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 3.0, 3.6, z_base=8.2, z_girdle=10.4, z_apex=13.0)
    # 4 chamfered hex socket bolts + 4 domed armor corner studs (all firmly welded onto solid wings!)
    bolts = union_all([_hex_bolt_boss(sx * 21.5, sy * 13.5, 2.0, 5.5, 9.2) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])
    studs = union_all([
        make_domed_bead_mm(sx * 14.2, sy * 15.8, 2.4, 2.4, z_base=6.0, z_foot=8.8, z_peak=11.2, n_ang=22, n_rad=8)
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)
    ])
    wings_all = mirror_x_union((ext_wing_r - ext_slot_r) + ears_knurl_r + flutes_r)
    full = clip_flat_back(((base - bay) + wings_all + fins + c1 + c2 + bez + gem + bolts + studs), z_min=0.0)
    return _ground_manifold(full)


def c010_h04_shoulder_battery_guard() -> mf.Manifold:
    """Curved Anby shoulder battery-harness armor carapace with cyber-lime power cells & bridges."""
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-50.0, 40.0], [50.0, 40.0], [60.0, 8.0], [50.0, -38.0],
        [18.0, -48.0], [-18.0, -48.0], [-50.0, -38.0], [-60.0, 8.0],
    ], dtype=np.float64)), max_edge=2.8)
    base = _beveled_poly(outer, z_thick=6.6, bevel=1.8, bot_bevel=0.45, name="anby_shld")
    # Twin recessed power-cell bays + raised glowing-lime cell bars + central chevron ridge
    bay_r = _chamfered_box(20.0, 44.0, 2.8, bevel=0.5, cx=26.0, cy=0.0, z0=4.8)
    cells_r = union_all([_chamfered_box(16.0, 7.5, 2.4, bevel=0.4, cx=26.0, cy=float(cy), z0=4.6) for cy in (-14.0, 0.0, 14.0)])
    ridge = _chamfered_box(18.0, 68.0, 8.8, bevel=1.5, cx=0.0, cy=0.0, z0=0.0)
    bolts = union_all([_hex_bolt_boss(sx * 44.0, sy * 26.0, 2.5, 3.5, 7.6) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])
    flat = clip_flat_back_mm(((base - mirror_x_union(bay_r)) + mirror_x_union(cells_r) + ridge + bolts))
    brs = [
        _make_clean_underside_bridge(0.0, 28.0, tun_w=22.0, tun_h=3.0, length=10.0, axis="y", base_embed=1.4),
        _make_clean_underside_bridge(-34.0, -24.0, tun_w=16.0, tun_h=2.8, length=9.5, axis="x", base_embed=1.4),
        _make_clean_underside_bridge(34.0, -24.0, tun_w=16.0, tun_h=2.8, length=9.5, axis="x", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=78.0, r_vert=112.0, bridges=None, max_edge_mm=1.55)


def c010_p01_green_triangle_hairclip() -> mf.Manifold:
    """Anby's signature cyber-lime chamfered triangular hairpin with corner bolts & clip tunnel."""
    tri = np.array([[-20.0, -12.0], [20.0, -12.0], [0.0, 22.0]], dtype=np.float64)
    base = _make_flat_hair_clip_bar(tri, z_thick=5.4, bevel=1.0, tunnel_cx=0.0, tunnel_cy=-2.0, tunnel_w=8.8)
    inner = _offset_polygon_inward(tri, 5.2)
    cut = _beveled_poly(inner, z_thick=1.8, bevel=0.35, z_base=4.2, bot_bevel=0.0, name="anby_tricut")
    core = _beveled_poly(_offset_polygon_inward(tri, 8.8), z_thick=2.0, bevel=0.35, z_base=4.0, bot_bevel=0.0, name="anby_tricore")
    pips = union_all([
        make_domed_bead_mm(px, py, 2.0, 2.0, z_base=2.5, z_foot=5.0, z_peak=6.8, n_ang=18, n_rad=6)
        for (px, py) in [(-12.5, -8.5), (12.5, -8.5), (0.0, 14.0)]
    ])
    return _ground_manifold(clip_flat_back((base - cut) + core + pips, z_min=0.0))


def c010_p02_anby_hex_clip() -> mf.Manifold:
    """Anby Demara 26mm backpack hex strap clip with cyber-lime beveled triangle emblem & tech pips."""
    base = make_tactical_qr_buckle(26.0, style="hex_clasp", z_thick=8.0, part="frame_onepiece")
    tri = _beveled_poly(np.array([[-9.5, -5.8], [9.5, -5.8], [0.0, 9.2]], dtype=np.float64), z_thick=2.8, bevel=0.55, z_base=7.0, bot_bevel=0.0, name="anby_htri")
    pips = union_all([
        make_domed_bead_mm(px, py, 2.1, 2.1, z_base=5.5, z_foot=7.6, z_peak=9.6, n_ang=18, n_rad=7)
        for (px, py) in [(-12.5, -4.5), (12.5, -4.5), (0.0, -9.0)]
    ])
    return _ground_manifold(clip_flat_back(base + tri + pips, z_min=0.0))


def c010_p05_battery_belt_keeper() -> mf.Manifold:
    """Anby battery-pack harness strap keeper with heatsink ribs, bolts & rear magnet pocket."""
    base = _chamfered_box(52.0, 26.0, 7.0, bevel=1.3, cx=0.0, cy=0.0, z0=0.0)
    bay = _chamfered_box(28.0, 14.0, 2.2, bevel=0.4, cx=0.0, cy=0.0, z0=5.6)
    fins = union_all([_chamfered_box(24.0, 2.0, 1.8, bevel=0.3, cx=0.0, cy=float(fy), z0=5.2) for fy in (-4.2, 0.0, 4.2)])
    bolts = union_all([_hex_bolt_boss(sx * 19.5, sy * 7.5, 2.1, 4.0, 7.6) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])
    m = clip_flat_back(((base - bay) + fins + bolts), z_min=0.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground_manifold(m)


# ===========================================================================
# C011 — BILLY KID (Cunning Hares)
# ===========================================================================
def c011_h01_starlight_knight_buckle() -> mf.Manifold:
    """Billy Kid's oversized Starlight Knight winged hero belt buckle with 5-pt faceted star."""
    Z = 9.8
    # Heavy hexagonal base plate with twin belt slots
    base_pts = np.array([
        [-44.0, -24.0], [44.0, -24.0], [52.0, 0.0], [44.0, 24.0], [-44.0, 24.0], [-52.0, 0.0],
    ], dtype=np.float64)
    base = _beveled_poly(base_pts, z_thick=8.2, bevel=1.6, bot_bevel=0.4, name="billy_bkl")
    s1 = _beveled_slot_cutter(6.2, 32.0, 0.0, 8.6, flare=0.85, cx=-42.0, cy=0.0)
    s2 = _beveled_slot_cutter(6.2, 32.0, 0.0, 8.6, flare=0.85, cx=42.0, cy=0.0)
    # Swept chrome tokusatsu V-wing blades flaring outward from center star!
    w1_L = [(6.0, 12.0), (26.0, 26.0), (48.0, 34.0)]
    w1_R = [(6.0, -4.0), (26.0, 10.0), (44.0, 16.0)]
    w2_L = [(6.0, -2.0), (24.0, 2.0), (42.0, 2.0)]
    w2_R = [(6.0, -16.0), (24.0, -12.0), (38.0, -14.0)]
    wings_r = (
        clip_flat_back_mm(build_sculpted_ribbon_mm(w1_L, w1_R, prof_acanthus_blade(3.5, 3.5, 10.4, 0.42), n_s=44, n_u=18, z_base=0.0, name="billy_w1"))
        + clip_flat_back_mm(build_sculpted_ribbon_mm(w2_L, w2_R, prof_acanthus_blade(3.0, 3.0, 9.6, 0.44), n_s=40, n_u=18, z_base=0.0, name="billy_w2"))
    )
    # Iconic raised circular halo bezel + towering 5-point Starlight Knight star!
    ro = _poly_circle(0.0, 0.0, 26.0, 26.0, 48)
    ri = _poly_circle(0.0, 0.0, 21.0, 21.0, 48)
    halo = make_beveled_frame_ring(ro, 0.5 * (ro + ri), ri, z_base=2.0, z_outer_lip=7.2, z_ridge=10.8, z_inner_lip=7.2, name="billy_halo")
    star = make_radial_star_mm(0.0, 0.0, 5, 29.0, 29.0, 12.0, z_base=2.0, z_skirt=7.6, z_valley=9.8, z_apex=13.2)
    gem = make_domed_bead_mm(0.0, 0.0, 6.2, 6.2, z_base=8.0, z_foot=11.4, z_peak=13.8, n_ang=28, n_rad=9)
    full = clip_flat_back(((base - s1 - s2) + mirror_x_union(wings_r) + halo + star + gem), z_min=0.0)
    full = add_flat_brooch_rig_mm(full, magnets_xy=[(-18.0, 0.0, 8.2), (18.0, 0.0, 8.2)])
    return _ground_manifold(full)


def c011_h02_bionic_jaw_plate() -> mf.Manifold:
    """Curved Billy Kid bionic jaw-plate lower-cheek armor trim with temple hinges & bridges."""
    jaw_pts = _ensure_ccw(np.array([
        [0.0, -28.0], [22.0, -24.0], [54.0, -14.0], [74.0, 6.0], [76.0, 24.0],
        [56.0, 28.0], [34.0, 10.0], [16.0, -6.0], [0.0, -8.0],
        [-16.0, -6.0], [-34.0, 10.0], [-56.0, 28.0], [-76.0, 24.0], [-74.0, 6.0], [-54.0, -14.0], [-22.0, -24.0],
    ], dtype=np.float64))
    with bd.BuildPart() as _bp:
        with bd.BuildSketch(bd.Plane.XY):
            bd.Polygon(*[(float(p[0]), float(p[1])) for p in jaw_pts], align=None)
        bd.extrude(amount=6.2)
        _top_e = _bp.edges().filter_by(lambda e: abs(e.center().Z - 6.2) < 1e-3)
        bd.chamfer(_top_e, length=1.4)
    shell = _bd_to_manifold(_bp.part, tol=0.04, ang_tol=0.15, name="billy_jaw")
    # Chin stabilizer keel + twin mechanical cheek-vent louvers + temple circular pivot hinges!
    chin = _chamfered_box(28.0, 16.0, 9.2, bevel=1.8, cx=0.0, cy=-18.0, z0=0.0)
    hinge_r = mf.Manifold.cylinder(9.8, 9.5, 8.2, circular_segments=32).translate([62.0, 14.0, 0.0]) + _hex_bolt_boss(62.0, 14.0, 3.2, 6.0, 10.6)
    vents_r = union_all([
        _chamfered_box(16.0, 3.0, 2.6, bevel=0.35, cx=0.0, cy=0.0, z0=4.4).rotate([0.0, 0.0, 26.0]).translate([vx, vy, 0.0])
        for (vx, vy) in [(32.0, -6.0), (42.0, 0.0), (50.0, 6.0)]
    ])
    flat = clip_flat_back_mm(((shell + chin + mirror_x_union(hinge_r)) - mirror_x_union(vents_r)))
    brs = [
        _make_clean_underside_bridge(-62.0, 14.0, tun_w=14.0, tun_h=2.8, length=10.0, axis="y", base_embed=1.4),
        _make_clean_underside_bridge(62.0, 14.0, tun_w=14.0, tun_h=2.8, length=10.0, axis="y", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=76.0, r_vert=128.0, bridges=None, max_edge_mm=2.2)


def c011_h03_revolver_holster_clasp() -> mf.Manifold:
    """Billy Kid twin revolver-holster belt clasp with 6-chamber cylinder drum medallion."""
    W, H, Z = 72.0, 52.0, 9.2
    hw, hh = 0.5 * W, 0.5 * H
    outer = np.array([
        [-hw + 6.0, -hh], [hw - 6.0, -hh], [hw, -hh + 6.0], [hw, hh - 6.0],
        [hw - 6.0, hh], [-hw + 6.0, hh], [-hw, hh - 6.0], [-hw, -hh + 6.0],
    ], dtype=np.float64)
    base = _beveled_poly(outer, z_thick=7.6, bevel=1.5, bot_bevel=0.4, name="billy_hol")
    s1 = _beveled_slot_cutter(5.8, 34.0, 0.0, 8.0, flare=0.85, cx=-hw + 8.8, cy=0.0)
    s2 = _beveled_slot_cutter(5.8, 34.0, 0.0, 8.0, flare=0.85, cx=hw - 8.8, cy=0.0)
    # Raised scalloped revolver cylinder drum (6 fluted chambers + 6 recessed bullet dimples + center pin!)
    ang = np.linspace(0.0, 2.0 * math.pi, 72, endpoint=False)
    r_drum = 20.5 + 1.1 * np.cos(6.0 * ang)
    drum = _beveled_poly(np.column_stack([r_drum * np.cos(ang), r_drum * np.sin(ang)]), z_thick=Z + 1.4, bevel=1.2, z_base=0.0, name="billy_drum")
    chambers = union_all([
        mf.Manifold.cylinder(3.4, 3.6, 4.1, circular_segments=24).translate([11.8 * math.cos(math.radians(k * 60.0)), 11.8 * math.sin(math.radians(k * 60.0)), Z - 0.8])
        for k in range(6)
    ])
    # 6 domed brass cartridge primer caps seated cleanly inside the 6 cylinder chambers!
    primers = union_all([
        make_domed_bead_mm(11.8 * math.cos(math.radians(k * 60.0)), 11.8 * math.sin(math.radians(k * 60.0)), 2.2, 2.2, z_base=Z - 2.6, z_foot=Z - 0.8, z_peak=Z + 0.6, n_ang=18, n_rad=7)
        for k in range(6)
    ])
    # Sculpted C^2 top & bottom western-cyborg strap-guard arches framing the cylinder drum!
    arch_top = clip_flat_back_mm(build_sculpted_ribbon_mm(
        [(-24.0, 19.5), (-10.0, 22.8), (10.0, 22.8), (24.0, 19.5)],
        [(-24.0, 24.5), (-10.0, 26.2), (10.0, 26.2), (24.0, 24.5)],
        prof_concave_fluted_band(z_foot=5.2, z_rim_in=8.8, z_rim_out=9.0, z_floor=7.4),
        n_s=44, n_u=16, z_base=2.0, name="billy_hat",
    ))
    arch_bot = arch_top.mirror([0.0, 1.0, 0.0])
    pin = make_domed_bead_mm(0.0, 0.0, 4.2, 4.2, z_base=Z - 2.0, z_foot=Z + 1.0, z_peak=Z + 2.8, n_ang=24, n_rad=8)
    bolts = union_all([_hex_bolt_boss(sx * 21.5, sy * 18.0, 2.1, 4.0, 8.4) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])
    full = clip_flat_back(((base - s1 - s2) + (drum - chambers) + primers + arch_top + arch_bot + pin + bolts), z_min=0.0)
    full = apply_magnet_pocket(full, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground_manifold(full)


def c011_h04_cyborg_wrist_bracer() -> mf.Manifold:
    """Curved Billy Kid cyborg forearm wrist-bracer cuff with Starlight emblem & piston ribs."""
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-40.0, -56.0], [40.0, -56.0], [50.0, -16.0], [50.0, 24.0],
        [40.0, 56.0], [-40.0, 56.0], [-50.0, 24.0], [-50.0, -16.0],
    ], dtype=np.float64)), max_edge=2.6)
    base = _beveled_poly(outer, z_thick=6.0, bevel=1.6, bot_bevel=0.45, name="billy_wr")
    # Twin parallel mechanical piston bars flanking a central Starlight Knight 5-pt star!
    piston_r = _chamfered_box(11.0, 88.0, 8.6, bevel=1.4, cx=26.0, cy=0.0, z0=0.0)
    bay = _chamfered_box(34.0, 40.0, 2.4, bevel=0.5, cx=0.0, cy=0.0, z0=4.6)
    star = make_radial_star_mm(0.0, 0.0, 5, 16.0, 16.0, 7.0, z_base=3.0, z_skirt=5.6, z_valley=7.0, z_apex=9.8)
    bolts = union_all([_hex_bolt_boss(sx * 26.0, sy * 34.0, 2.4, 4.0, 9.2) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])
    flat = clip_flat_back_mm(((base - bay) + mirror_x_union(piston_r) + star + bolts))
    brs = [
        _make_clean_underside_bridge(sx * 32.0, sy, tun_w=14.0, tun_h=2.8, length=9.5, axis="x", base_embed=1.4)
        for sx in (-1.0, 1.0) for sy in (-30.0, 30.0)
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=46.0, r_vert=None, bridges=None, max_edge_mm=1.55)


def c011_p01_jacket_star_stud() -> mf.Manifold:
    """Billy Kid's bold 5-point jacket star stud on chamfered collar with rear stitch tunnel."""
    collar = _beveled_poly(_poly_circle(0.0, 0.0, 15.0, 15.0, 36), z_thick=4.2, bevel=0.85, name="bk_st_c")
    star = make_radial_star_mm(0.0, 0.0, 5, 17.0, 17.0, 7.6, z_base=1.5, z_skirt=3.8, z_valley=5.6, z_apex=8.4)
    m = clip_flat_back(collar + star, z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=3.4, bar_thick=1.25, tunnel_w=2.4, tunnel_h=1.45, pocket_len=2.4, axis="x")
    return _ground_manifold(m)


def c011_p02_mechanical_collar_clip() -> mf.Manifold:
    """Angular bionic collar tip with stepped ribs & hidden click-in collar pinch-clip tunnel."""
    pts = np.array([
        [0.0, -24.0], [18.0, 16.0], [14.0, 22.0], [0.0, 18.0], [-14.0, 22.0], [-18.0, 16.0],
    ], dtype=np.float64)
    base = _beveled_poly(pts, z_thick=6.2, bevel=1.3, bot_bevel=0.35, center_peak_add=0.5, name="bk_col")
    rib = _beveled_poly(np.array([[0.0, -16.0], [10.0, 12.0], [0.0, 8.0], [-10.0, 12.0]]), z_thick=2.2, bevel=0.45, z_base=5.2, bot_bevel=0.0, name="bk_crib")
    bolts = _hex_bolt_boss(-8.5, 14.0, 2.0, 3.0, 6.8) + _hex_bolt_boss(8.5, 14.0, 2.0, 3.0, 6.8)
    m = clip_flat_back(base + rib + bolts, z_min=0.0)
    m = apply_click_in_clip_slot(m, cx=0.0, cy=4.0, tang_w=5.6, tang_h=2.3, slot_depth_y=12.5, z_floor=1.25, open_dir="+y")
    return _ground_manifold(m)


def c011_p03_boot_spur() -> mf.Manifold:
    """Con-safe blunted western-cyborg 6-point boot spur rowel & heel-strap mount bracket."""
    # Curved U-bracket heel saddle resting flat on Z=0 + rear stem + blunted 6-pt spur gear!
    u_L = [(-24.0, 18.0), (-22.0, 2.0), (-12.0, -10.0), (0.0, -14.0), (12.0, -10.0), (22.0, 2.0), (24.0, 18.0)]
    u_R = [(-17.0, 18.0), (-15.0, 4.0), (-8.0, -3.0), (0.0, -6.0), (8.0, -3.0), (15.0, 4.0), (17.0, 18.0)]
    saddle = clip_flat_back_mm(build_sculpted_ribbon_mm(u_L, u_R, prof_baroque_keel(2.2, 7.6, sharpness=0.58), n_s=64, n_u=20, z_base=-0.5, name="bk_spur_u"))
    stem = _chamfered_box(9.0, 16.0, 7.4, bevel=1.2, cx=0.0, cy=-18.0, z0=0.0)
    rowel = _beveled_poly(_gear_polygon(6, 7.2, 13.5, tooth_frac=0.34) + np.array([0.0, -30.0]), z_thick=6.2, bevel=1.0, z_base=0.0, name="bk_rowel")
    hub = make_domed_bead_mm(0.0, -30.0, 4.2, 4.2, z_base=2.0, z_foot=5.8, z_peak=8.0, n_ang=22, n_rad=7)
    s_l = _beveled_slot_cutter(3.6, 12.0, 0.0, 8.0, flare=0.6, cx=-20.5, cy=10.0)
    s_r = _beveled_slot_cutter(3.6, 12.0, 0.0, 8.0, flare=0.6, cx=20.5, cy=10.0)
    return _ground_manifold(clip_flat_back((saddle + stem + rowel + hub) - s_l - s_r, z_min=0.0))


# ===========================================================================
# C012 — HUGO VLAD (Mockingbird)
# ===========================================================================
def c012_h01_mockingbird_pocket_watch() -> mf.Manifold:
    """Hugo Vlad's Mockingbird ornate roman-gear pocket watch fob with sculpted wing-crown."""
    watch = make_pocket_watch_or_clock_dial(dia_mm=58.0, z_thick=9.6, style="roman_gear", include_hands=True, with_top_bail=True, mount="magnet")
    # Add bespoke Mockingbird swept feathered wing-flourishes framing the upper bezel!
    w_L = [(6.0, 26.0), (20.0, 34.0), (34.0, 32.0), (42.0, 22.0)]
    w_R = [(6.0, 19.0), (18.0, 25.0), (28.0, 22.0), (34.0, 14.0)]
    wing_r = clip_flat_back_mm(build_sculpted_ribbon_mm(w_L, w_R, prof_acanthus_blade(1.8, 1.8, 7.8, 0.42), n_s=44, n_u=18, z_base=0.0, name="hugo_wwing"))
    # Shift watch slightly so wing matches bezel radius cleanly (watch center is slightly shifted due to top bail!)
    bb = watch.bounding_box()
    # In make_pocket_watch_or_clock_dial, bail extends +Y by ~18 mm, so dial center is at y = -9.0 after grounding
    cy_dial = -9.2
    wings = mirror_x_union(wing_r).translate([0.0, cy_dial, 0.0])
    full = clip_flat_back(watch + wings, z_min=0.0)
    return _ground_manifold(full)


def c012_h02_gentlemans_monocle() -> mf.Manifold:
    """Curved gentleman's baroque monocle frame with swept filigree temple scroll & chain bail."""
    ang = np.linspace(0.0, 2.0 * math.pi, 52, endpoint=False)
    ro = np.column_stack([25.5 * np.cos(ang), 25.5 * np.sin(ang)])
    ri = np.column_stack([19.8 * np.cos(ang), 19.8 * np.sin(ang)])
    rim = make_beveled_frame_ring(ro, 0.5 * (ro + ri), ri, z_base=0.0, z_outer_lip=2.0, z_ridge=5.8, z_inner_lip=2.0, name="hugo_mono")
    # Swept Mockingbird filigree brow-gallery extending toward right temple (+X)
    b_L = [(-8.0, 24.5), (12.0, 29.0), (32.0, 22.0), (44.0, 10.0)]
    b_R = [(-6.0, 19.5), (12.0, 22.5), (27.0, 15.5), (36.0, 4.0)]
    brow = clip_flat_back_mm(build_sculpted_ribbon_mm(b_L, b_R, prof_baroque_keel(1.8, 6.2, sharpness=0.65), n_s=48, n_u=18, z_base=-0.5, name="hugo_mbrow"))
    # Nose pad tab (-X) + ornate gold-chain attachment bail eyelet (+X) welded cleanly into rim + 4 micro pearls
    nose = _chamfered_box(8.5, 11.0, 4.8, bevel=0.8, cx=-25.5, cy=-2.0, z0=0.0)
    bail_tab = _chamfered_box(10.0, 7.6, 5.2, bevel=0.8, cx=26.0, cy=-3.0, z0=0.0)
    bail = make_jump_ring_eyelet(30.2, -3.0, outer_r=5.8, hole_r=2.8, z_base=0.0, z_top=5.2, bevel=0.75, n_seg=32)
    pearls = union_all([
        make_domed_bead_mm(px, py, 2.2, 2.2, z_base=0.0, z_foot=4.2, z_peak=6.8, n_ang=18, n_rad=6)
        for (px, py) in [(10.0, 25.5), (24.0, 21.0), (35.0, 11.0), (-22.0, 10.0)]
    ])
    flat = clip_flat_back_mm(rim + brow + nose + bail_tab + bail + pearls)
    br = _make_clean_underside_bridge(34.0, 10.0, tun_w=8.4, tun_h=2.4, length=8.5, axis="y", base_embed=1.3)
    return apply_mw99_dome_wrap(flat + br, r_horiz=76.0, r_vert=128.0, bridges=None, max_edge_mm=2.0)


def c012_h03_cravat_dagger_brooch() -> mf.Manifold:
    """Hugo's gothic Mockingbird cravat dagger brooch with winged crossguard & faceted gem."""
    # Con-safe blunted 4-facet tapered gothic cravat blade pointing -Y (tip width >= 2.6 mm)
    bl_L = [(-8.5, 6.0), (-7.2, -16.0), (-4.2, -38.0), (-1.4, -54.0)]
    bl_R = [(8.5, 6.0), (7.2, -16.0), (4.2, -38.0), (1.4, -54.0)]
    blade = clip_flat_back_mm(build_sculpted_ribbon_mm(bl_L, bl_R, prof_baroque_keel(2.0, 7.6, sharpness=0.76), n_s=52, n_u=20, z_base=-0.5, min_tip_w_mm=2.6, name="hugo_dag"))
    # Swept baroque Mockingbird wing crossguard + upper pommel spire
    g_L = [(0.0, 16.0), (16.0, 18.0), (28.0, 12.0), (32.0, 4.0)]
    g_R = [(0.0, 4.0), (14.0, 6.0), (24.0, 2.0), (26.0, -4.0)]
    guard_r = clip_flat_back_mm(build_sculpted_ribbon_mm(g_L, g_R, prof_acanthus_blade(2.0, 2.0, 7.8, 0.42), n_s=44, n_u=18, z_base=-0.5, name="hugo_gd"))
    hilt = _beveled_poly(np.array([[-7.0, 14.0], [7.0, 14.0], [9.0, 28.0], [0.0, 42.0], [-9.0, 28.0]]), z_thick=7.4, bevel=1.4, name="hugo_hilt")
    # Center beveled diamond bezel + proud faceted jewel + baroque pearls
    bez = make_beveled_diamond_bezel_mm(0.0, 10.0, 12.0, 15.5, 8.6, 11.2, 4.8, 6.4, z_base=0.0, z_skirt=4.0, z_ridge=9.6, z_groove=6.4)
    gem = make_faceted_diamond_gem_mm(0.0, 10.0, 4.6, 6.2, z_base=4.0, z_girdle=7.6, z_apex=11.0)
    pom_gem = make_faceted_diamond_gem_mm(0.0, 28.0, 4.0, 5.6, z_base=4.0, z_girdle=7.0, z_apex=9.6)
    pearls = mirror_x_union(make_domed_bead_mm(18.0, 10.0, 2.6, 2.6, z_base=0.0, z_foot=4.8, z_peak=8.2, n_ang=20, n_rad=7))
    full = clip_flat_back(blade + mirror_x_union(guard_r) + hilt + bez + gem + pom_gem + pearls, z_min=0.0)
    full = add_flat_brooch_rig_mm(full, brooch_xy=(0.0, -6.0), brooch_len=30.0, brooch_axis="y", magnets_xy=[(0.0, 10.0, 8.2)])
    return _ground_manifold(full)


def c012_p01_baroque_cape_clasp() -> mf.Manifold:
    """Mockingbird swept wing-scroll baroque cape clasp with chain bail & rear magnet bay."""
    w_L = [(-14.0, 8.0), (2.0, 16.0), (18.0, 14.0), (26.0, 4.0)]
    w_R = [(-14.0, -6.0), (2.0, -12.0), (16.0, -10.0), (22.0, -4.0)]
    body = clip_flat_back_mm(build_sculpted_ribbon_mm(w_L, w_R, prof_baroque_keel(2.0, 6.4, sharpness=0.60), n_s=48, n_u=20, z_base=-0.5, name="hugo_cape"))
    gem = make_faceted_diamond_gem_mm(-4.0, 1.0, 5.0, 6.4, z_base=2.0, z_girdle=5.8, z_apex=8.6)
    eye = make_jump_ring_eyelet(-16.8, 1.0, outer_r=5.4, hole_r=2.4, z_base=0.0, z_top=5.2, bevel=0.75, n_seg=32)
    m = clip_flat_back(body + gem + eye, z_min=0.0)
    m = apply_magnet_pocket(m, cx=2.0, cy=1.0, dia=8.2, depth=2.0)
    return _ground_manifold(m)


def c012_p02_aristocrat_coat_button() -> mf.Manifold:
    """Scalloped domed aristocrat gilt coat button with 4-pt compass star & rear stitch tunnel."""
    ang = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
    r_sc = 12.6 + 0.7 * np.cos(12.0 * ang)
    base = _beveled_poly(np.column_stack([r_sc * np.cos(ang), r_sc * np.sin(ang)]), z_thick=5.4, bevel=1.3, bot_bevel=0.35, name="hugo_btn")
    bay = mf.Manifold.cylinder(1.8, 8.6, 9.4, circular_segments=36).translate([0.0, 0.0, 4.2])
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 7.6, 7.6, 7.6, 2.4, 2.4, z_base=3.0, z_skirt=4.6, z_valley=5.6, z_apex=7.4)
    m = clip_flat_back((base - bay) + star, z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=3.2, bar_thick=1.25, tunnel_w=2.2, tunnel_h=1.4, pocket_len=2.2, axis="x")
    return _ground_manifold(m)


def c012_p03_watch_chain_link() -> mf.Manifold:
    """Faceted filigree pocket-watch bar link with central diamond bead & twin eyelets."""
    bar = _chamfered_box(24.0, 8.2, 4.4, bevel=0.85, cx=0.0, cy=0.0, z0=0.0)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.8, 6.0, z_base=1.5, z_girdle=4.0, z_apex=6.0)
    e1 = make_jump_ring_eyelet(-15.5, 0.0, outer_r=4.2, hole_r=2.0, z_base=0.0, z_top=4.2, bevel=0.6, n_seg=28)
    e2 = make_jump_ring_eyelet(15.5, 0.0, outer_r=4.2, hole_r=2.0, z_base=0.0, z_top=4.2, bevel=0.6, n_seg=28)
    return _ground_manifold(clip_flat_back(bar + gem + e1 + e2, z_min=0.0))


def c012_p05_aristocrat_filigree_buckle() -> mf.Manifold:
    """Baroque rectangular Mockingbird dress-belt/shoe frame buckle with corner pearls & twin slots."""
    base = _chamfered_box(52.0, 38.0, 6.4, bevel=1.3, cx=0.0, cy=0.0, z0=0.0)
    s1 = _beveled_slot_cutter(6.0, 24.0, 0.0, 6.6, flare=0.8, cx=-13.0, cy=0.0)
    s2 = _beveled_slot_cutter(6.0, 24.0, 0.0, 6.6, flare=0.8, cx=13.0, cy=0.0)
    pearls = union_all([make_domed_bead_mm(sx * 21.0, sy * 13.5, 2.5, 2.5, z_base=2.5, z_foot=6.0, z_peak=8.2, n_ang=18, n_rad=6) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.2, 6.8, z_base=3.0, z_girdle=6.2, z_apex=8.4)
    return _ground_manifold(clip_flat_back((base - s1 - s2) + pearls + gem, z_min=0.0))


# ===========================================================================
# C013 — CAESAR KING (Sons of Calydon)
# ===========================================================================
def c013_h01_laurel_cog_crown() -> mf.Manifold:
    """Curved Caesar King Sons of Calydon golden laurel-cog crown headband with 3 hair-clip bridges."""
    half_w = 94.0
    xs = np.linspace(-half_w, half_w, 15)
    ys = 9.0 * np.cos(0.5 * math.pi * xs / half_w)
    hw_b = 4.5 - 1.2 * np.abs(xs / half_w)
    spine = clip_flat_back_mm(build_sculpted_ribbon_mm(
        np.column_stack([xs, ys - hw_b]), np.column_stack([xs, ys + hw_b]),
        prof_concave_fluted_band(1.8, 5.0, 5.2, 3.8), n_s=96, n_u=24, z_base=-0.8, name="caes_spine",
    ))
    leaf_unit = build_laurel_leaf_blade(length_mm=27.0, width_mm=11.4, z_peak=5.4)
    right_parts: list[mf.Manifold] = []
    for i, x0 in enumerate(np.linspace(18.0, half_w - 10.0, 6)):
        frac = i / 5.0
        y0 = 9.0 * math.cos(0.5 * math.pi * x0 / half_w)
        sc = 1.02 - 0.24 * frac
        right_parts.append(leaf_unit.scale([sc, sc, 1.0]).rotate([0.0, 0.0, -60.0 - 8.0 * frac]).translate([x0 - 2.0, y0 + 1.0, 0.0]))
        right_parts.append(leaf_unit.scale([sc * 0.86, sc * 0.86, 0.94]).rotate([0.0, 0.0, -118.0 + 6.0 * frac]).translate([x0 - 1.5, y0 - 1.2, 0.0]))
        if i % 2 == 0:
            right_parts.append(make_domed_bead_mm(x0 + 3.0, y0 + 0.6, 2.7, 2.7, z_base=0.0, z_foot=2.4, z_peak=6.2, n_ang=20, n_rad=8))
    # Bespoke Sons of Calydon toothed half-cogwheel & sovereign faceted gem crown centerpiece!
    cog = _beveled_poly(_gear_polygon(12, 13.0, 17.5, 0.45) + np.array([0.0, 18.0]), z_thick=6.2, bevel=0.9, z_base=0.0, name="caes_cog")
    bez = make_beveled_diamond_bezel_mm(0.0, 18.0, 9.2, 11.5, 6.6, 8.4, 3.8, 4.8, z_base=2.0, z_skirt=5.2, z_ridge=8.2, z_groove=6.0)
    gem = make_faceted_diamond_gem_mm(0.0, 18.0, 3.6, 4.6, z_base=4.5, z_girdle=6.8, z_apex=9.6)
    stem = _beveled_bar_2d((0.0, 6.0), (0.0, 18.0), width=6.4, z_thick=5.4, bevel=0.8)

    flat = clip_flat_back_mm(spine + mirror_x_union(union_all(right_parts)) + cog + bez + gem + stem)
    xb = 0.62 * half_w
    yb = 9.0 * math.cos(0.5 * math.pi * xb / half_w)
    brs = [
        _make_clean_underside_bridge(0.0, 9.0, tun_w=10.4, tun_h=2.6, length=8.8, axis="y", base_embed=1.3),
        _make_clean_underside_bridge(-xb, yb, tun_w=10.4, tun_h=2.6, length=8.8, axis="y", base_embed=1.3),
        _make_clean_underside_bridge(xb, yb, tun_w=10.4, tun_h=2.6, length=8.8, axis="y", base_embed=1.3),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=80.5, r_vert=135.0, bridges=None, max_edge_mm=2.2)


def c013_h02_spiked_biker_pauldron() -> mf.Manifold:
    """Curved Caesar King spiked ironclad biker shoulder pauldron with 5 dorsal armor spikes."""
    outer_raw = _ensure_ccw(np.array([
        [-54.0, 56.0], [54.0, 56.0], [74.0, 18.0], [66.0, -30.0],
        [36.0, -64.0], [0.0, -70.0], [-36.0, -64.0], [-66.0, -30.0], [-74.0, 18.0],
    ], dtype=np.float64))
    base = _beveled_poly(_subdivide_polygon(outer_raw, max_edge=2.8), z_thick=6.8, bevel=2.0, bot_bevel=0.45, center_peak_add=0.8, name="caes_pauld")
    # Recessed inner armored field (inset from un-subdivided convex hull -> zero corner bow-ties!) + raised cross-strap ribs
    bay = _beveled_poly(_offset_polygon_inward(outer_raw, 11.0), z_thick=2.4, bevel=0.6, z_base=5.2, bot_bevel=0.0, name="caes_pbay")
    cross_v = _chamfered_box(16.0, 114.0, 8.6, bevel=1.5, cx=0.0, cy=-4.0, z0=0.0)
    cross_h = _chamfered_box(122.0, 16.0, 8.4, bevel=1.5, cx=0.0, cy=10.0, z0=0.0)
    # 5 dramatic blunted pyramidal biker shoulder spikes with beveled hexagonal collar mounts!
    ang6 = np.linspace(0.0, 2.0 * math.pi, 6, endpoint=False)
    spikes = union_all([
        _beveled_poly(np.column_stack([sx + 9.2 * np.cos(ang6), sy + 9.2 * np.sin(ang6)]), z_thick=6.2, bevel=1.1, z_base=4.0, bot_bevel=0.0, name="caes_scol")
        + _make_blunt_pyramid_spike(sx, sy, 7.6, 7.6, 5.5, 25.0 - 0.05 * abs(sx), n_sides=4, rot_deg=45.0)
        for (sx, sy) in [(0.0, 10.0), (-26.0, 12.0), (26.0, 12.0), (-48.0, 16.0), (48.0, 16.0)]
    ])
    bolts = union_all([_hex_bolt_boss(sx * 44.0, sy, 2.8, 3.5, 7.6) for sx in (-1.0, 1.0) for sy in (42.0, -26.0)])
    flat = clip_flat_back_mm((base - bay) + cross_v + cross_h + spikes + bolts)
    brs = [
        _make_clean_underside_bridge(0.0, 34.0, tun_w=24.0, tun_h=3.2, length=10.5, axis="y", base_embed=1.4),
        _make_clean_underside_bridge(-36.0, -26.0, tun_w=16.0, tun_h=3.0, length=10.0, axis="x", base_embed=1.4),
        _make_clean_underside_bridge(36.0, -26.0, tun_w=16.0, tun_h=3.0, length=10.0, axis="x", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=74.0, r_vert=108.0, bridges=None, max_edge_mm=1.65)


def c013_h03_shield_crest_belt_plaque() -> mf.Manifold:
    """Caesar King Aegis shield-crest heavy biker belt plaque with toothed rim & 8-pt boss star."""
    Z = 10.2
    wings = _chamfered_box(96.0, 50.0, 8.2, bevel=1.5, cx=0.0, cy=0.0, z0=0.0)
    s1 = _beveled_slot_cutter(6.2, 36.0, 0.0, 8.6, flare=0.85, cx=-41.0, cy=0.0)
    s2 = _beveled_slot_cutter(6.2, 36.0, 0.0, 8.6, flare=0.85, cx=41.0, cy=0.0)
    # Multi-tiered mini-Aegis spiked gear shield medallion
    gear = _beveled_poly(_gear_polygon(16, 33.5, 39.0, 0.42), z_thick=Z, bevel=1.5, bot_bevel=0.4, name="caes_sh_g").rotate([0.0, 0.0, -11.25])
    bay = mf.Manifold.cylinder(3.2, 26.5, 28.5, circular_segments=56).translate([0.0, 0.0, Z - 2.2])
    ro = _poly_circle(0.0, 0.0, 29.0, 29.0, 48)
    ri = _poly_circle(0.0, 0.0, 24.5, 24.5, 48)
    rim = make_beveled_frame_ring(ro, 0.5 * (ro + ri), ri, z_base=Z - 2.8, z_outer_lip=Z - 0.5, z_ridge=Z + 1.2, z_inner_lip=Z - 0.5, name="caes_srim")
    star = make_radial_star_mm(0.0, 0.0, 8, 22.0, 15.0, 9.0, z_base=Z - 2.4, z_skirt=Z - 0.2, z_valley=Z + 1.0, z_apex=Z + 3.4)
    boss = make_domed_bead_mm(0.0, 0.0, 7.2, 7.2, z_base=Z - 1.0, z_foot=Z + 1.4, z_peak=Z + 4.2, n_ang=28, n_rad=9)
    # 8 domed Overlord brass rim rivets + 4 flanking biker wing hex socket bolts!
    rim_rivs = union_all([
        make_domed_bead_mm(26.8 * math.cos(math.radians(k * 45.0)), 26.8 * math.sin(math.radians(k * 45.0)), 2.2, 2.2, z_base=Z - 2.0, z_foot=Z + 0.6, z_peak=Z + 2.4, n_ang=18, n_rad=7)
        for k in range(8)
    ])
    bolts = union_all([
        _hex_bolt_boss(sx * 33.5, sy * 19.0, 2.2, 5.0, 9.0)
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)
    ])
    full = clip_flat_back(((wings - s1 - s2) + (gear - bay) + rim + star + boss + rim_rivs + bolts), z_min=0.0)
    full = add_flat_brooch_rig_mm(full, magnets_xy=[(-18.0, 0.0, 8.2), (18.0, 0.0, 8.2)])
    return _ground_manifold(full)


def c013_h04_overlord_gauntlet_bracer() -> mf.Manifold:
    """Curved Caesar King heavy Overlord biker forearm gauntlet bracer with cog-spine & bridges."""
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-42.0, -64.0], [42.0, -64.0], [54.0, -18.0], [54.0, 28.0],
        [44.0, 64.0], [0.0, 72.0], [-44.0, 64.0], [-54.0, 28.0], [-54.0, -18.0],
    ], dtype=np.float64)), max_edge=2.6)
    base = _beveled_poly(outer, z_thick=6.2, bevel=1.8, bot_bevel=0.45, name="caes_br")
    # Heavy wrist & elbow collars + central cogwheel crest + 3 dorsal armor studs
    cuff_lo = _chamfered_box(84.0, 14.0, 8.2, bevel=1.4, cx=0.0, cy=-54.0, z0=0.0)
    cuff_hi = _chamfered_box(88.0, 14.0, 8.2, bevel=1.4, cx=0.0, cy=50.0, z0=0.0)
    spine = _chamfered_box(16.0, 114.0, 8.4, bevel=1.4, cx=0.0, cy=0.0, z0=0.0)
    cog = _beveled_poly(_gear_polygon(12, 16.0, 21.0, 0.45), z_thick=9.6, bevel=1.1, z_base=2.0, name="caes_bcog")
    boss = make_domed_bead_mm(0.0, 0.0, 8.2, 8.2, z_base=6.0, z_foot=9.2, z_peak=12.4, n_ang=28, n_rad=9)
    bolts = union_all([_hex_bolt_boss(sx * 36.0, sy, 2.5, 3.5, 8.8) for sx in (-1.0, 1.0) for sy in (-54.0, 50.0)])
    flat = clip_flat_back_mm(base + cuff_lo + cuff_hi + spine + cog + boss + bolts)
    brs = [
        _make_clean_underside_bridge(sx * 34.0, sy, tun_w=14.0, tun_h=2.8, length=10.0, axis="x", base_embed=1.4)
        for sx in (-1.0, 1.0) for sy in (-32.0, 32.0)
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=48.0, r_vert=None, bridges=None, max_edge_mm=1.65)


def c013_p01_jacket_pyramid_rivet() -> mf.Manifold:
    """Chunky octagonal-collar biker pyramid jacket rivet with 4 corner pins & rear stitch tunnel."""
    ang8 = np.linspace(0.0, 2.0 * math.pi, 8, endpoint=False) + math.pi / 8.0
    base = _beveled_poly(np.column_stack([11.5 * np.cos(ang8), 11.5 * np.sin(ang8)]), z_thick=4.2, bevel=0.85, name="caes_riv_b")
    pyr = _make_blunt_pyramid_spike(0.0, 0.0, 8.2, 8.2, 2.5, 8.4, n_sides=4, rot_deg=45.0)
    pins = union_all([
        make_domed_bead_mm(px, py, 1.8, 1.8, z_base=2.0, z_foot=3.8, z_peak=5.4, n_ang=16, n_rad=6)
        for (px, py) in [(8.5, 0.0), (-8.5, 0.0), (0.0, 8.5), (0.0, -8.5)]
    ])
    m = clip_flat_back(base + pyr + pins, z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=3.2, bar_thick=1.25, tunnel_w=2.2, tunnel_h=1.4, pocket_len=2.2, axis="x")
    return _ground_manifold(m)


def c013_p02_gauntlet_strap_buckle() -> mf.Manifold:
    """Heavy armored gauntlet roller-style wrist buckle with center prong bar & strap slots."""
    base = _chamfered_box(42.0, 32.0, 7.2, bevel=1.3, cx=0.0, cy=0.0, z0=0.0)
    s1 = _beveled_slot_cutter(6.0, 22.0, 0.0, 7.2, flare=0.8, cx=-10.5, cy=0.0)
    s2 = _beveled_slot_cutter(6.0, 22.0, 0.0, 7.2, flare=0.8, cx=10.5, cy=0.0)
    prong = _chamfered_box(14.0, 3.8, 2.6, bevel=0.4, cx=4.5, cy=0.0, z0=5.8)
    bolts = union_all([_hex_bolt_boss(sx * 16.8, sy * 11.8, 2.0, 4.0, 7.8) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])
    return _ground_manifold(clip_flat_back((base - s1 - s2) + prong + bolts, z_min=0.0))


def c013_p03_calydon_collar_dring() -> mf.Manifold:
    """Heavy Sons of Calydon hexagonal-tab D-ring collar mount with twin studs & stitch tunnel."""
    ang6 = np.linspace(0.0, 2.0 * math.pi, 6, endpoint=False) + math.pi / 6.0
    tab = _beveled_poly(np.column_stack([15.0 * np.cos(ang6), 9.0 + 11.0 * np.sin(ang6)]), z_thick=5.8, bevel=1.1, name="caes_tab")
    studs = mirror_x_union(make_domed_bead_mm(6.5, 9.0, 2.4, 2.4, z_base=2.5, z_foot=5.4, z_peak=7.4, n_ang=18, n_rad=6))
    ring = make_jump_ring_eyelet(0.0, -9.5, outer_r=12.5, hole_r=7.2, z_base=0.0, z_top=5.6, bevel=0.95, n_seg=40)
    m = clip_flat_back(tab + studs + ring, z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=9.0, bar_width=3.2, bar_thick=1.25, tunnel_w=2.2, tunnel_h=1.4, pocket_len=2.2, axis="x")
    return _ground_manifold(m)


def c013_p05_caesar_boot_cobra() -> mf.Manifold:
    """Caesar King heavy 30mm Overlord boot Cobra buckle with pyramid biker armor stud & corner bolts."""
    base = make_tactical_qr_buckle(30.0, style="cobra", z_thick=8.8, part="frame_onepiece")
    stud = _make_blunt_pyramid_spike(0.0, -1.2, 8.4, 8.4, 6.2, 13.4, n_sides=4, rot_deg=45.0)
    bolts = union_all([
        _hex_bolt_boss(sx * 12.5, -1.2 + sy * 8.5, 2.0, 5.5, 9.6)
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)
    ])
    return _ground_manifold(clip_flat_back(base + stud + bolts, z_min=0.0))


# ===========================================================================
# C014 — EVELYN & ASTRA YAO (Stars of Lyra)
# ===========================================================================
def c014_h01_treble_clef_star_crown() -> mf.Manifold:
    """Curved Astra Yao treble-clef & celestial star hair-crown with 3 underside hair-clip bridges."""
    half_w = 78.0
    xs = np.linspace(-half_w, half_w, 15)
    ys = 10.0 * np.cos(0.5 * math.pi * xs / half_w)
    hw_b = 4.6 - 1.3 * np.abs(xs / half_w)
    band = clip_flat_back_mm(build_sculpted_ribbon_mm(
        np.column_stack([xs, ys - hw_b]), np.column_stack([xs, ys + hw_b]),
        prof_concave_fluted_band(1.8, 5.2, 5.4, 3.9), n_s=88, n_u=24, z_base=-0.8, name="astra_band",
    ))
    # Secondary graceful musical-staff upper arch sweeping across the crown
    a_x = np.linspace(-58.0, 58.0, 11)
    a_y = 26.0 * np.cos(0.5 * math.pi * a_x / 68.0) + 4.0
    arch = clip_flat_back_mm(build_sculpted_ribbon_mm(
        np.column_stack([a_x, a_y - 2.4]), np.column_stack([a_x, a_y + 2.4]),
        prof_baroque_keel(1.8, 5.4, sharpness=0.62), n_s=64, n_u=18, z_base=-0.6, name="astra_arch",
    ))
    # Bespoke sculpted C^2 Treble-Clef (𝄞) built from 2 clean non-self-crossing C^2 ribbons unioned seamlessly!
    from scipy.interpolate import CubicSpline
    def _clean_clef_ribbon(c_pts, hw: float, z_pk: float, nm: str) -> mf.Manifold:
        c = np.asarray(c_pts, dtype=np.float64)
        ds = np.hypot(np.diff(c[:, 0]), np.diff(c[:, 1]))
        s = np.concatenate([[0.0], np.cumsum(ds)])
        s /= max(float(s[-1]), 1e-9)
        cx_s = CubicSpline(s, c[:, 0], bc_type="natural")
        cy_s = CubicSpline(s, c[:, 1], bc_type="natural")
        ts = np.linspace(0.0, 1.0, 28)
        px, py = cx_s(ts), cy_s(ts)
        tx, ty = cx_s(ts, 1), cy_s(ts, 1)
        tl = np.maximum(np.hypot(tx, ty), 1e-9)
        nx, ny = -ty / tl, tx / tl
        pL = np.column_stack([px + hw * nx, py + hw * ny])
        pR = np.column_stack([px - hw * nx, py - hw * ny])
        return clip_flat_back_mm(build_sculpted_ribbon_mm(pL, pR, prof_baroque_keel(1.8, z_pk, sharpness=0.65), n_s=52, n_u=18, z_base=-0.6, name=nm))

    # Ribbon 1: Sweeping vertical clef spine & upper teardrop loop
    clef_spine = _clean_clef_ribbon(
        [[-14.0, 7.0], [-16.0, 24.0], [-18.5, 42.0], [-14.0, 56.0], [-10.0, 48.0], [-14.5, 36.0]],
        hw=2.3, z_pk=6.8, nm="astra_clef_sp",
    )
    # Ribbon 2: Iconic lower treble-clef G-scroll belly curling cleanly around the clef dot
    clef_belly = _clean_clef_ribbon(
        [[-14.5, 36.0], [-23.5, 29.0], [-25.0, 18.0], [-18.0, 12.0], [-10.5, 16.5], [-12.0, 24.5]],
        hw=2.2, z_pk=6.6, nm="astra_clef_bl",
    )
    treble = clef_spine + clef_belly
    clef_dot = make_domed_bead_mm(-18.0, 20.0, 3.6, 3.6, z_base=0.0, z_foot=3.2, z_peak=7.6, n_ang=24, n_rad=8)

    # Towering 8-point faceted Lyra star balancing at X = +18 mm + orbiting 4-pt stars & pearls!
    big_star = make_radial_star_mm(18.0, 34.0, 8, 22.0, 13.5, 7.2, z_base=0.0, z_skirt=2.4, z_valley=5.0, z_apex=8.4)
    star_stem = _beveled_bar_2d((18.0, 8.0), (18.0, 34.0), width=4.6, z_thick=5.0, bevel=0.7)
    orb_stars = (
        make_orthogonal_4pt_star_mm(44.0, 26.0, 8.5, 11.0, 8.5, 2.8, 2.8, z_base=0.0, z_skirt=2.0, z_valley=4.6, z_apex=7.2)
        + make_orthogonal_4pt_star_mm(-44.0, 24.0, 8.0, 10.5, 8.0, 2.6, 2.6, z_base=0.0, z_skirt=2.0, z_valley=4.6, z_apex=7.0)
        + _beveled_bar_2d((44.0, 6.0), (44.0, 26.0), width=3.8, z_thick=4.6, bevel=0.65)
        + _beveled_bar_2d((-44.0, 6.0), (-44.0, 24.0), width=3.8, z_thick=4.6, bevel=0.65)
    )
    pearls = union_all([
        make_domed_bead_mm(px, 10.0 * math.cos(0.5 * math.pi * px / half_w), 2.6, 2.6, z_base=0.0, z_foot=4.0, z_peak=7.0, n_ang=20, n_rad=7)
        for px in (-60.0, -32.0, 0.0, 32.0, 60.0)
    ])
    flat = clip_flat_back_mm(band + arch + treble + clef_dot + big_star + star_stem + orb_stars + pearls)
    brs = [
        _make_clean_underside_bridge(0.0, 10.0, tun_w=10.4, tun_h=2.6, length=8.8, axis="y", base_embed=1.3),
        _make_clean_underside_bridge(-48.0, 6.0, tun_w=10.4, tun_h=2.6, length=8.8, axis="y", base_embed=1.3),
        _make_clean_underside_bridge(48.0, 6.0, tun_w=10.4, tun_h=2.6, length=8.8, axis="y", base_embed=1.3),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=80.5, r_vert=135.0, bridges=None, max_edge_mm=2.2)


def c014_h02_evelyn_geometric_clasp() -> mf.Manifold:
    """Evelyn Chevalier's razor-sharp tailored geometric coat clasp with diamond bezel & pin rig."""
    # Swept razor-crisp twin geometric wing-chevron clasp blades mirrored across X=0
    w_L = [(0.0, 16.0), (18.0, 18.0), (36.0, 11.0), (45.0, 2.0)]
    w_R = [(0.0, -14.0), (16.0, -16.0), (32.0, -9.0), (42.0, -2.0)]
    wing_r = clip_flat_back_mm(build_sculpted_ribbon_mm(
        w_L, w_R, prof_concave_fluted_band(2.0, 7.0, 7.4, 5.2), n_s=56, n_u=24, z_base=-0.5, name="eve_wing",
    ))
    # Crisp Art-Deco geometric shoulder accent ridges + central faceted crimson-gold lock diamond!
    rib_r = _beveled_poly(np.array([[14.0, 8.0], [34.0, 4.0], [34.0, -4.0], [14.0, -8.0]]), z_thick=8.2, bevel=1.1, z_base=1.0, name="eve_rib")
    bez = make_beveled_diamond_bezel_mm(0.0, 1.0, 14.5, 20.0, 10.2, 14.2, 5.8, 8.2, z_base=0.0, z_skirt=4.0, z_ridge=9.6, z_groove=6.4)
    gem = make_faceted_diamond_gem_mm(0.0, 1.0, 5.6, 8.0, z_base=4.0, z_girdle=7.6, z_apex=10.8)
    eye_r = make_jump_ring_eyelet(26.0, -16.5, outer_r=4.6, hole_r=2.2, z_base=0.0, z_top=4.8, bevel=0.7, n_seg=28)
    full = clip_flat_back(mirror_x_union(wing_r + rib_r + eye_r) + bez + gem, z_min=0.0)
    full = add_flat_brooch_rig_mm(full, brooch_xy=(0.0, 1.0), brooch_len=32.0, brooch_axis="x", magnets_xy=[(-22.0, 1.0, 6.2), (22.0, 1.0, 6.2)])
    return _ground_manifold(full)


def c014_h03_astra_mic_ring_brooch() -> mf.Manifold:
    """Astra Yao's faceted diamond celestial microphone-ring & diva chest brooch."""
    # Double-beveled circular celestial Lyra halo ring interwoven with 4-pt star & Art-Deco mic pendant!
    ang = np.linspace(0.0, 2.0 * math.pi, 56, endpoint=False)
    ro = np.column_stack([28.5 * np.cos(ang), 8.0 + 28.5 * np.sin(ang)])
    ri = np.column_stack([22.0 * np.cos(ang), 8.0 + 22.0 * np.sin(ang)])
    halo = make_beveled_frame_ring(ro, 0.5 * (ro + ri), ri, z_base=0.0, z_outer_lip=2.4, z_ridge=7.2, z_inner_lip=2.4, name="astra_ring")
    # Solid diamond centerpiece bridge + beveled jewel bezel + faceted star gem
    star = make_orthogonal_4pt_star_mm(0.0, 8.0, 31.0, 32.0, 34.0, 10.5, 10.5, z_base=0.0, z_skirt=2.4, z_valley=5.6, z_apex=8.8)
    bez = make_beveled_diamond_bezel_mm(0.0, 8.0, 13.5, 16.5, 9.6, 12.0, 5.4, 7.0, z_base=2.0, z_skirt=5.0, z_ridge=9.8, z_groove=6.8)
    gem = make_faceted_diamond_gem_mm(0.0, 8.0, 5.2, 6.8, z_base=4.5, z_girdle=7.8, z_apex=11.4)
    # Stylized Art-Deco fluted golden microphone capsule drop descending cleanly at -Y!
    mic_stem = _chamfered_box(7.6, 22.0, 6.2, bevel=1.1, cx=0.0, cy=-26.0, z0=0.0)
    mic_head = make_domed_bead_mm(0.0, -34.0, 8.6, 10.2, z_base=0.0, z_foot=3.2, z_peak=8.8, n_ang=28, n_rad=9)
    mic_band = _chamfered_box(18.0, 3.2, 7.6, bevel=0.5, cx=0.0, cy=-34.0, z0=0.0)
    pearls = union_all([
        make_domed_bead_mm(25.2 * math.cos(math.radians(k * 45.0)), 8.0 + 25.2 * math.sin(math.radians(k * 45.0)), 2.4, 2.4, z_base=2.0, z_foot=5.8, z_peak=8.4, n_ang=18, n_rad=6)
        for k in range(8)
    ])
    full = clip_flat_back(halo + star + bez + gem + mic_stem + mic_head + mic_band + pearls, z_min=0.0)
    full = add_flat_brooch_rig_mm(full, brooch_xy=(0.0, 8.0), brooch_len=28.0, brooch_axis="x", magnets_xy=[(0.0, 8.0, 8.2)])
    return _ground_manifold(full)


def c014_h04_celestial_wrist_bangle() -> mf.Manifold:
    """Curved Astra Yao Art-Deco celestial musical-wave wrist bangle cuff with 2 elastic bridges."""
    xs = np.linspace(-58.0, 58.0, 15)
    ys = 6.0 * np.cos(0.5 * math.pi * xs / 58.0)
    band = clip_flat_back_mm(build_sculpted_ribbon_mm(
        np.column_stack([xs, ys - 12.0]), np.column_stack([xs, ys + 12.0]),
        prof_concave_fluted_band(1.8, 5.4, 5.6, 4.0), n_s=80, n_u=22, z_base=-0.6, name="astra_bng",
    ))
    # Twin graceful musical-wave scroll ribbons flanking a central 4-pt Lyra star gem!
    w_L = [(14.0, 12.0), (30.0, 19.0), (46.0, 14.0), (54.0, 6.0)]
    w_R = [(14.0, 4.0), (30.0, 10.0), (44.0, 6.0), (50.0, 0.0)]
    wave_r = clip_flat_back_mm(build_sculpted_ribbon_mm(w_L, w_R, prof_baroque_keel(1.8, 6.2, sharpness=0.64), n_s=44, n_u=18, z_base=-0.5, name="astra_wv"))
    star = make_orthogonal_4pt_star_mm(0.0, 6.0, 18.0, 22.0, 20.0, 6.2, 6.2, z_base=0.0, z_skirt=2.6, z_valley=5.8, z_apex=9.2)
    bez = make_beveled_diamond_bezel_mm(0.0, 6.0, 9.5, 11.5, 6.8, 8.2, 3.8, 4.8, z_base=2.0, z_skirt=5.0, z_ridge=8.6, z_groove=6.0)
    gem = make_faceted_diamond_gem_mm(0.0, 6.0, 3.6, 4.6, z_base=4.5, z_girdle=6.8, z_apex=10.2)
    pearls = mirror_x_union(union_all([make_domed_bead_mm(px, 6.0 * math.cos(0.5 * math.pi * px / 58.0), 2.4, 2.4, z_base=2.0, z_foot=4.6, z_peak=7.2, n_ang=18, n_rad=6) for px in (22.0, 36.0, 48.0)]))
    flat = clip_flat_back_mm(band + mirror_x_union(wave_r) + star + bez + gem + pearls)
    brs = [
        _make_clean_underside_bridge(-40.0, 3.0, tun_w=12.0, tun_h=2.8, length=9.5, axis="y", base_embed=1.3),
        _make_clean_underside_bridge(40.0, 3.0, tun_w=12.0, tun_h=2.8, length=9.5, axis="y", base_embed=1.3),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=38.0, r_vert=None, bridges=None, max_edge_mm=2.0)


def c014_p01_lyra_drop_earring() -> mf.Manifold:
    """Stars of Lyra elongated geometric diamond & 4-pt star drop earring with top eyelet."""
    o_d = np.array([[0.0, 14.0], [-10.0, -2.0], [0.0, -24.0], [10.0, -2.0]], dtype=np.float64)
    i_d = _offset_polygon_inward(o_d, 3.6)
    frame = make_beveled_frame_ring(o_d, 0.5 * (o_d + i_d), i_d, z_base=0.0, z_outer_lip=1.5, z_ridge=4.6, z_inner_lip=1.5, name="lyra_ear")
    star = make_orthogonal_4pt_star_mm(0.0, -2.0, 8.2, 11.0, 11.0, 2.8, 2.8, z_base=0.0, z_skirt=1.8, z_valley=3.6, z_apex=5.8)
    eye = make_jump_ring_eyelet(0.0, 17.5, outer_r=4.0, hole_r=1.9, z_base=0.0, z_top=4.2, bevel=0.6, n_seg=28)
    return _ground_manifold(clip_flat_back(frame + star + eye, z_min=0.0))


def c014_p02_lyra_cufflink() -> mf.Manifold:
    """Art-Deco Stars of Lyra octagonal cufflink plaque with 4-pt star, pearls & rear stitch tunnel."""
    ang8 = np.linspace(0.0, 2.0 * math.pi, 8, endpoint=False) + math.pi / 8.0
    base = _beveled_poly(np.column_stack([12.8 * np.cos(ang8), 12.8 * np.sin(ang8)]), z_thick=5.4, bevel=1.2, name="lyra_cuff")
    bay = _beveled_poly(np.column_stack([8.8 * np.cos(ang8), 8.8 * np.sin(ang8)]), z_thick=1.6, bevel=0.35, z_base=4.2, bot_bevel=0.0, name="lyra_cbay")
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 7.6, 7.6, 7.6, 2.4, 2.4, z_base=2.8, z_skirt=4.6, z_valley=5.6, z_apex=7.4)
    pearls = union_all([
        make_domed_bead_mm(px, py, 1.7, 1.7, z_base=2.5, z_foot=5.0, z_peak=6.6, n_ang=16, n_rad=6)
        for (px, py) in [(9.8, 0.0), (-9.8, 0.0), (0.0, 9.8), (0.0, -9.8)]
    ])
    m = clip_flat_back((base - bay) + star + pearls, z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=3.2, bar_thick=1.25, tunnel_w=2.2, tunnel_h=1.4, pocket_len=2.2, axis="x")
    return _ground_manifold(m)


def c014_p03_satin_ribbon_clasp() -> mf.Manifold:
    """Sculpted bow-tie geometric ribbon slider clasp with diamond bezel & rear magnet bay."""
    pts = np.array([
        [-22.0, -10.5], [-6.0, -7.0], [6.0, -7.0], [22.0, -10.5],
        [24.0, 0.0], [22.0, 10.5], [6.0, 7.0], [-6.0, 7.0], [-22.0, 10.5], [-24.0, 0.0],
    ], dtype=np.float64)
    base = _beveled_poly(pts, z_thick=5.6, bevel=1.1, bot_bevel=0.3, name="lyra_rib")
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 8.8, 9.2, 6.2, 6.6, 3.6, 3.8, z_base=2.0, z_skirt=4.8, z_ridge=7.2, z_groove=5.0)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 3.4, 3.6, z_base=4.0, z_girdle=5.8, z_apex=8.2)
    m = clip_flat_back(base + bez + gem, z_min=0.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground_manifold(m)


def c014_p05_evelyn_belt_clasp() -> mf.Manifold:
    """Evelyn razor-sharp Art-Deco geometric double-slot belt clasp with central faceted diamond."""
    outer = np.array([[-32.0, -21.0], [32.0, -21.0], [39.0, 0.0], [32.0, 21.0], [-32.0, 21.0], [-39.0, 0.0]], dtype=np.float64)
    base = _beveled_poly(outer, z_thick=7.6, bevel=1.5, bot_bevel=0.4, name="eve_bbkl")
    s1 = _beveled_slot_cutter(6.0, 28.0, 0.0, 7.8, flare=0.85, cx=-21.5, cy=0.0)
    s2 = _beveled_slot_cutter(6.0, 28.0, 0.0, 7.8, flare=0.85, cx=21.5, cy=0.0)
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 13.0, 16.5, 9.2, 11.8, 5.2, 6.8, z_base=2.0, z_skirt=6.6, z_ridge=9.6, z_groove=6.8)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.0, 6.6, z_base=4.5, z_girdle=7.6, z_apex=10.8)
    return _ground_manifold(clip_flat_back((base - s1 - s2) + bez + gem, z_min=0.0))


def c014_p06_astra_back_bow_crest() -> mf.Manifold:
    """Stars of Lyra Astra stage-dress back-bow golden crest plaque with 8-pt star & rear brooch rig."""
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-48.0, -24.0], [0.0, -34.0], [48.0, -24.0], [54.0, 0.0],
        [48.0, 24.0], [0.0, 34.0], [-48.0, 24.0], [-54.0, 0.0],
    ], dtype=np.float64)), max_edge=3.5)
    base = _beveled_poly(outer, z_thick=7.4, bevel=1.8, bot_bevel=0.4, name="astra_bbow")
    bay = _beveled_poly(_offset_polygon_inward(outer, 8.5), z_thick=2.4, bevel=0.55, z_base=5.8, bot_bevel=0.0, name="astra_bbay")
    star = make_radial_star_mm(0.0, 0.0, 8, 27.0, 17.5, 9.6, z_base=2.0, z_skirt=5.8, z_valley=7.6, z_apex=11.8)
    pearls = mirror_x_union(union_all([make_domed_bead_mm(px, py, 3.0, 3.0, z_base=3.0, z_foot=6.8, z_peak=9.4, n_ang=20, n_rad=7) for (px, py) in [(32.0, 16.0), (32.0, -16.0), (43.0, 0.0)]]))
    m = clip_flat_back((base - bay) + star + pearls, z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=32.0, brooch_axis="x", magnets_xy=[(-22.0, 0.0, 8.2), (22.0, 0.0, 8.2)])
    return _ground_manifold(m)


# ===========================================================================
# COMPLETE CHARACTER SPEC REGISTRY (C001–C014)
# ===========================================================================
ZZZ_CHARACTER_SPECS: list[dict[str, Any]] = [
    {
        "code": "C001",
        "slug": "Hoshimi_Miyabi",
        "name": "Hoshimi Miyabi (Section 6)",
        "palette": ["#2B323C", "#48C8D4"],
        "plate_groups": [
            ("main", "Section 6 Armor & Tactical Black", "#2B323C", 1),
            ("accent", "Frost-Teal & Hair-Knot Trim", "#48C8D4", 2),
        ],
        "notes": "Complete Section 6 Chief Hoshimi Miyabi hardware pack featuring her iconic curved single-side armored pauldron, forearm gauntlet bracer cuff, geometric origami fox-ribbon hair-knot, Section 6 hex collar badges, tactical Cobra buckle, and scabbard strap lock.",
        "parts": [
            {"id": "H01", "slug": "Section6_Curved_Shoulder_Pauldron", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "zone": "Left Shoulder Armor", "mount": "3x Hidden Underside 1-Inch Strap Bridges", "plate_group": "main", "builder": c001_h01_section6_pauldron},
            {"id": "H02", "slug": "Armored_Forearm_Bracer_Cuff", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Left Forearm Gauntlet", "mount": "4x Hidden Underside Forearm Strap Bridges", "plate_group": "main", "builder": c001_h02_armored_forearm_bracer},
            {"id": "H03", "slug": "Geometric_Fox_Ribbon_Hair_Knot", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Hair Ornament", "mount": "Hidden Underside MW_66 Hair-Clip Bridge", "plate_group": "accent", "builder": c001_h03_fox_ribbon_hair_knot},
            {"id": "P01", "slug": "Section6_Hex_Collar_Badge", "qty": 2, "zone": "Collar / Jacket Lapel", "mount": "Flush Z=0 Brooch Bar-Pin Bay + Ø8x2mm Magnet Pocket", "plate_group": "accent", "builder": lambda: make_chamfered_faction_badge(42.0, 42.0, shape="hex", z_thick=5.6, emblem_style="numeral", numeral_text="6", mount="brooch_magnet")},
            {"id": "P02", "slug": "Section6_Tactical_Belt_Buckle", "qty": 1, "symmetric": True, "zone": "Waist Belt", "mount": "Dual Beveled 32mm Webbing Slots", "plate_group": "main", "builder": lambda: make_tactical_qr_buckle(32.0, style="cobra", z_thick=8.6, part="frame_onepiece")},
            {"id": "P03", "slug": "Scabbard_Strap_Lock_Plate", "qty": 2, "symmetric": True, "zone": "Hip / Scabbard Harness", "mount": "Dual 24mm Strap Slots + Flush Z=0 Stitch Tunnel", "plate_group": "main", "builder": c001_p03_scabbard_strap_lock},
        ],
        "flagged": [
            {"name": "Tall Furry Fox Ears (Section 6)", "print_qty": 2, "crop_frac": (0.15, 0.0, 0.55, 0.35), "reason": "Organic plush/faux-fur fox ears require realistic fur-pile upholstery over wire-core foam; excluded from rigid parametric CAD (0 Tripo)."},
        ],
    },
    {
        "code": "C002",
        "slug": "Jane_Doe",
        "name": "Jane Doe (Criminal Investigation SRT)",
        "palette": ["#262930", "#B8293A"],
        "plate_groups": [
            ("main", "Tactical Black Harness Hardware", "#262930", 1),
            ("accent", "Crimson & Metallic Stud Trim", "#B8293A", 2),
        ],
        "notes": "Jane Doe (Criminal Investigation Special Response Team) hardware pack with bespoke twin Cobra thigh-harness hero buckles, neck-curved twin-ring tactical D-clasp collar, hip-chain carabiner & dagger holster clip, jacket zipper pulls, studded cuff clasps, and belt keepers.",
        "parts": [
            {"id": "H01", "slug": "Cobra_Thigh_Harness_Buckle", "qty": 2, "hero": True, "symmetric": True, "zone": "Thigh Harness Straps", "mount": "Dual Beveled 28mm Webbing Slots + Lower D-Ring Eye", "plate_group": "main", "builder": c002_h01_cobra_thigh_buckle},
            {"id": "H02", "slug": "Curved_Tactical_DClasp_Collar", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Neck Choker Collar", "mount": "3x Hidden Underside Collar-Strap Bridges", "plate_group": "main", "builder": c002_h02_tactical_dclasp_collar},
            {"id": "H03", "slug": "Hip_Carabiner_Dagger_Holster_Clip", "qty": 1, "hero": True, "zone": "Hip Belt & Chain Rig", "mount": "Beveled 32mm Belt Slot + Flush Ø8x2mm Magnet Pocket", "plate_group": "accent", "builder": c002_h03_hip_carabiner_holster},
            {"id": "P01", "slug": "Jacket_Zipper_Pull_Fob", "qty": 4, "symmetric": True, "zone": "Jacket Zippers", "mount": "Reinforced Top Jump-Ring Eyelet (Bail Only)", "plate_group": "accent", "builder": lambda: make_dog_tag_or_keychain_fob(22.0, 42.0, style="zip_pull", z_thick=4.2)},
            {"id": "P02", "slug": "Studded_Cuff_Clasp", "qty": 4, "symmetric": True, "zone": "Sleeve & Glove Cuffs", "mount": "Dual 15mm Strap Slots + Flush Z=0 Stitch Tunnel", "plate_group": "main", "builder": c002_p02_studded_cuff_clasp},
            {"id": "P03", "slug": "Tactical_Belt_Keeper", "qty": 4, "symmetric": True, "zone": "Waist & Thigh Belts", "mount": "Flush Z=0 Recessed Stitch Tunnel", "plate_group": "main", "builder": c002_p03_belt_keeper},
            {"id": "P04", "slug": "CID_SRT_Shield_Badge", "qty": 1, "symmetric": True, "zone": "Jacket Lapel / Chest", "mount": "Flush Z=0 Brooch Pin Bay + Ø8x2mm Magnet Pocket", "plate_group": "accent", "builder": lambda: make_chamfered_faction_badge(48.0, 52.0, shape="shield", z_thick=5.8, emblem_style="chevron", mount="brooch_magnet")},
            {"id": "P05", "slug": "Boot_Strap_DRing_Harness", "qty": 2, "symmetric": True, "zone": "Thigh-High Boot Straps", "mount": "Dual Beveled 20mm Boot-Strap Slots + Heavy D-Ring", "plate_group": "main", "builder": c002_p05_boot_harness_dring},
        ],
        "flagged": [
            {"name": "Articulated Faux-Fur & Mechanical Rat Tail", "print_qty": 1, "crop_frac": (0.48, 0.38, 0.96, 0.96), "reason": "Long poseable articulated rat tail combines flexible wire core, plush faux-fur sleeve, and hinged mechanical blade tip; excluded from parametric CAD (0 Tripo)."},
        ],
    },
    {
        "code": "C003",
        "slug": "Vivian",
        "name": "Vivian (Mockingbird)",
        "palette": ["#B8A8D8", "#2B2638"],
        "plate_groups": [
            ("main", "Lilac-Silver Gothic Filigree", "#B8A8D8", 1),
            ("accent", "Obsidian Velvet & Corset Trim", "#2B2638", 2),
        ],
        "notes": "Mockingbird gothic Banshee Vivian cosplay hardware kit: dome-curved jet-wing filigree hairpins, faceted diamond-bezel umbrella chest brooch, neck-curved lace choker clasp, corset chain links, diamond dress studs, and baroque cuff clasps.",
        "parts": [
            {"id": "H01", "slug": "Gothic_Jet_Wing_Filigree_Hairpin", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "zone": "Hair Side Ornaments", "mount": "Hidden Underside MW_66 Hair-Clip Bridge", "plate_group": "accent", "builder": c003_h01_jet_wing_hairpin},
            {"id": "H02", "slug": "Diamond_Bezel_Umbrella_Brooch", "qty": 1, "hero": True, "symmetric": True, "zone": "Chest Collar Centerpiece", "mount": "Flush Z=0 28mm Brooch Pin Bay + Ø8x2mm Magnet Pocket", "plate_group": "main", "builder": c003_h02_umbrella_chest_brooch},
            {"id": "H03", "slug": "Curved_Gothic_Lace_Choker_Clasp", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Neck Choker", "mount": "2x Hidden Underside Ribbon Strap Bridges", "plate_group": "main", "builder": c003_h03_gothic_choker_clasp},
            {"id": "P01", "slug": "Corset_Chain_Link_Module", "qty": 8, "symmetric": True, "zone": "Corset & Skirt Chains", "mount": "Dual End Jump-Ring Eyelets (Ring Link)", "plate_group": "main", "builder": c003_p01_corset_chain_link},
            {"id": "P02", "slug": "Faceted_Diamond_Dress_Stud", "qty": 6, "symmetric": True, "zone": "Bodice & Skirt Trim", "mount": "Flush Z=0 Recessed Stitch Tunnel", "plate_group": "accent", "builder": c003_p02_diamond_dress_stud},
            {"id": "P03", "slug": "Baroque_Sleeve_Cuff_Clasp", "qty": 2, "symmetric": True, "zone": "Bell-Sleeve Cuffs", "mount": "Flush Z=0 Ø8x2mm Magnet Pocket", "plate_group": "main", "builder": c003_p03_baroque_cuff_clasp},
            {"id": "P04", "slug": "Mockingbird_Feather_Lapel_Pin", "qty": 2, "zone": "Cape & Skirt Swag", "mount": "Flush Z=0 Ø8x2mm Magnet Pocket", "plate_group": "main", "builder": c003_p04_mockingbird_feather_pin},
            {"id": "P05", "slug": "Gothic_Pointed_Boot_Buckle", "qty": 2, "symmetric": True, "zone": "Gothic Ankle Boots", "mount": "Dual Beveled 22mm Boot-Strap Slots", "plate_group": "accent", "builder": c003_p05_gothic_boot_buckle},
        ],
        "flagged": [],
    },
    {
        "code": "C004",
        "slug": "Belle_Wise",
        "name": "Belle & Wise / Phaethon (Random Play)",
        "palette": ["#F08A24", "#283244"],
        "plate_groups": [
            ("main", "Random Play Tangerine & Retro Trim", "#F08A24", 1),
            ("accent", "Phaethon Tech Navy Hardware", "#283244", 2),
        ],
        "notes": "Duo Phaethon (Belle & Wise — Random Play Video Store) cosplay hardware kit featuring the iconic oversized Random Play retro cassette-tape hero charm/badge, Belle's chunky geometric jacket belt buckle, Wise's HDD tactical CR80 ID card holder, Belle's hairpins, jacket snap clips, and sleeve strap buckles.",
        "parts": [
            {"id": "H01", "slug": "Random_Play_Retro_Cassette_Hero", "qty": 1, "hero": True, "zone": "Hip Charm / Chest Badge", "mount": "Top Keyring Bail + Flush Z=0 Brooch Bay & Dual Ø8x2mm Magnets", "plate_group": "main", "builder": c004_h01_random_play_cassette_hero},
            {"id": "H02", "slug": "Belle_Geometric_Jacket_Belt_Buckle", "qty": 1, "hero": True, "symmetric": True, "zone": "Belle Waist Belt", "mount": "Dual 34mm Beveled Webbing Slots + Rear Ø8x2mm Magnet", "plate_group": "main", "builder": c004_h02_belle_jacket_belt_buckle},
            {"id": "H03", "slug": "Wise_HDD_Tactical_ID_Card_Holder", "qty": 1, "hero": True, "symmetric": True, "zone": "Wise Lanyard / Belt", "mount": "Top Beveled Lanyard Slot (CR80 54x86mm Card Bay)", "plate_group": "accent", "builder": c004_h03_wise_hdd_id_holder},
            {"id": "P01", "slug": "Belle_Geometric_Hairpin", "qty": 3, "zone": "Belle Hair Clips", "mount": "Flush Z=0 MW_66 Hair-Clip Tunnel", "plate_group": "main", "builder": c004_p01_belle_geometric_hairpin},
            {"id": "P02", "slug": "Jacket_Snap_Button_Plate", "qty": 4, "symmetric": True, "zone": "Jacket Lapels & Pockets", "mount": "Flush Z=0 Recessed Stitch Tunnel", "plate_group": "accent", "builder": c004_p02_jacket_snap_clip},
            {"id": "P03", "slug": "Sleeve_Hex_Strap_Buckle", "qty": 4, "symmetric": True, "zone": "Jacket Sleeves", "mount": "Dual Beveled 20mm Webbing Slots", "plate_group": "accent", "builder": lambda: make_tactical_qr_buckle(20.0, style="hex_clasp", z_thick=7.0, part="frame_onepiece")},
            {"id": "P04", "slug": "Random_Play_Mini_Cassette_Fob", "qty": 2, "zone": "Wise Bag & Zipper Charm", "mount": "Top Corner Jump-Ring Eyelet (Bail Only)", "plate_group": "main", "builder": lambda: make_dog_tag_or_keychain_fob(46.0, 30.0, style="cassette", z_thick=4.6)},
            {"id": "P05", "slug": "Phaethon_Jacket_Patch_Badge", "qty": 2, "symmetric": True, "zone": "Jacket Chest / Sleeve", "mount": "Flush Z=0 Brooch Pin Bay + Ø8x2mm Magnet Pocket", "plate_group": "accent", "builder": lambda: make_chamfered_faction_badge(48.0, 42.0, shape="rect_chamfer", z_thick=5.6, emblem_style="bars", mount="brooch_magnet")},
        ],
        "flagged": [],
    },
    {
        "code": "C005",
        "slug": "Burnice_White",
        "name": "Burnice White (Sons of Calydon)",
        "palette": ["#D8382C", "#E0B244"],
        "plate_groups": [
            ("main", "Nitro-Fuel Flame Red Biker Hardware", "#D8382C", 1),
            ("accent", "Sons of Calydon Brass Gold Trim", "#E0B244", 2),
        ],
        "notes": "Sons of Calydon mixologist Burnice White hardware kit: ergonomic curved flame-frame biker goggles (IPD=64mm), toothed-gear stylized biker skull belt buckle, wide riveted flame-and-cog biker collar, swept flame jacket studs, flame-bezel harness Cobra clips, and riveted strap keepers.",
        "parts": [
            {"id": "H01", "slug": "Curved_Flame_Biker_Goggles_IPD64", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Forehead / Headwear (IPD=64mm)", "mount": "2x Hidden Underside 14mm Elastic Strap Bridges", "plate_group": "main", "builder": c005_h01_flame_biker_goggles},
            {"id": "H02", "slug": "Calydon_Gear_Skull_Belt_Buckle", "qty": 1, "hero": True, "symmetric": True, "zone": "Biker Waist Belt", "mount": "Dual 36mm Belt Slots + Dual Ø8x2mm Magnet Pockets", "plate_group": "accent", "builder": c005_h02_calydon_gear_skull_buckle},
            {"id": "H03", "slug": "Curved_Calydon_Flame_Cog_Collar", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Neck Biker Collar", "mount": "3x Hidden Underside 16mm Collar-Strap Bridges", "plate_group": "main", "builder": c005_h03_calydon_flame_cog_collar},
            {"id": "H04", "slug": "Curved_Flame_Forearm_Cuff_Guard", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Biker Forearm Cuffs", "mount": "4x Hidden Underside Forearm Strap Bridges", "plate_group": "main", "builder": c005_h04_flame_forearm_cuff},
            {"id": "P01", "slug": "Flame_Jacket_Stud", "qty": 6, "symmetric": True, "zone": "Biker Jacket & Skirt Trim", "mount": "Flush Z=0 Recessed Stitch Tunnel", "plate_group": "accent", "builder": c005_p01_flame_jacket_stud},
            {"id": "P02", "slug": "Harness_Cobra_Clip", "qty": 2, "symmetric": True, "zone": "Chest & Waist Harness", "mount": "Dual Beveled 25mm Webbing Slots", "plate_group": "main", "builder": c005_p02_burnice_cobra_clip},
            {"id": "P03", "slug": "Biker_Riveted_Strap_Keeper", "qty": 4, "symmetric": True, "zone": "Biker Belts & Straps", "mount": "Flush Z=0 Recessed Stitch Tunnel", "plate_group": "accent", "builder": c005_p03_biker_strap_keeper},
            {"id": "P04", "slug": "Nitro_Fuel_Octagon_Emblem", "qty": 2, "symmetric": True, "zone": "Jacket & Fuel Pack Trim", "mount": "Flush Z=0 Brooch Pin Bay + Ø8x2mm Magnet Pocket", "plate_group": "accent", "builder": lambda: make_chamfered_faction_badge(48.0, 48.0, shape="oct", z_thick=5.8, emblem_style="gear", mount="brooch_magnet")},
            {"id": "P05", "slug": "Spiked_Biker_Boot_Buckle", "qty": 2, "symmetric": True, "zone": "Biker Boot Straps", "mount": "Dual Beveled 24mm Boot-Strap Slots", "plate_group": "main", "builder": c005_p05_biker_boot_buckle},
        ],
        "flagged": [],
    },
    {
        "code": "C006",
        "slug": "Lighter",
        "name": "Lighter (Sons of Calydon)",
        "palette": ["#D4A43C", "#24262C"],
        "plate_groups": [
            ("main", "Champion Brass Gold Hardware", "#D4A43C", 1),
            ("accent", "Biker Leather Black Frame & Trim", "#24262C", 2),
        ],
        "notes": "Sons of Calydon Champion Lighter cosplay hardware pack: ergonomic curved angular biker sunglasses (IPD=64mm), heavyweight winged champion belt-plate buckle, curved armored boxing-knuckle gauntlet plate, leather jacket faction badges, riveted collar rings, and grenade-pin zipper fobs.",
        "parts": [
            {"id": "H01", "slug": "Curved_Angular_Biker_Sunglasses_IPD64", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Eyewear (IPD=64mm)", "mount": "2x Hidden Underside Temple Elastic Bridges", "plate_group": "accent", "builder": c006_h01_angular_biker_sunglasses},
            {"id": "H02", "slug": "Champion_Calydon_Belt_Plate_Buckle", "qty": 1, "hero": True, "symmetric": True, "zone": "Champion Waist Belt", "mount": "Dual 36mm Belt Slots + Dual Ø8x2mm Magnet Pockets", "plate_group": "main", "builder": c006_h02_champion_belt_buckle},
            {"id": "H03", "slug": "Curved_Armored_Knuckle_Gauntlet", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Right Boxing Gauntlet", "mount": "3x Hidden Underside Glove/Forearm Strap Bridges", "plate_group": "main", "builder": c006_h03_knuckle_gauntlet_plate},
            {"id": "H04", "slug": "Curved_Scarf_Collar_Armor_Shield", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Collarbone Scarf Clasp", "mount": "3x Hidden Underside Scarf-Strap Bridges", "plate_group": "main", "builder": c006_h04_scarf_collar_shield},
            {"id": "P01", "slug": "Calydon_Jacket_Faction_Badge", "qty": 2, "symmetric": True, "zone": "Leather Jacket Chest", "mount": "Flush Z=0 Brooch Pin Bay + Ø8x2mm Magnet Pocket", "plate_group": "main", "builder": lambda: make_chamfered_faction_badge(48.0, 44.0, shape="shield", z_thick=5.6, emblem_style="gear", mount="brooch_magnet")},
            {"id": "P02", "slug": "Biker_Jacket_Collar_Ring", "qty": 4, "symmetric": True, "zone": "Jacket Collar & Shoulders", "mount": "Flush Z=0 Recessed Stitch Tunnel", "plate_group": "main", "builder": c006_p02_biker_collar_ring},
            {"id": "P03", "slug": "Biker_Grenade_Zipper_Fob", "qty": 4, "symmetric": True, "zone": "Jacket Zippers", "mount": "Integrated Pull-Ring (Ring Bail)", "plate_group": "accent", "builder": lambda: make_dog_tag_or_keychain_fob(24.0, 46.0, style="grenade_pin", z_thick=4.4)},
            {"id": "P04", "slug": "Calydon_Armband_Cobra_Buckle", "qty": 2, "symmetric": True, "zone": "Sleeve & Harness Straps", "mount": "Dual Beveled 28mm Webbing Slots", "plate_group": "accent", "builder": c006_p04_lighter_armband_cobra},
            {"id": "P05", "slug": "Biker_Boot_Harness_Plate", "qty": 2, "symmetric": True, "zone": "Biker Boot Ankles", "mount": "Dual Beveled 22mm Boot-Strap Slots", "plate_group": "main", "builder": c006_p05_boot_harness_plate},
        ],
        "flagged": [],
    },
    {
        "code": "C007",
        "slug": "Asaba_Harumasa",
        "name": "Asaba Harumasa (Section 6)",
        "palette": ["#2E3842", "#E2C438"],
        "plate_groups": [
            ("main", "Section 6 Tactical Slate Armor", "#2E3842", 1),
            ("accent", "Hazard Yellow Accents & Badges", "#E2C438", 2),
        ],
        "notes": "Section 6 archer Asaba Harumasa tactical cosplay hardware kit: curved Section 6 headband & acoustic earpiece rig, quiver-strap quick-release Cobra buckle with hex emblem cap, curved archer bowstring bracer guard, octagonal Section 6 collar badges, sleeve armband clips, and faceted cord aglets.",
        "parts": [
            {"id": "H01", "slug": "Curved_Section6_Headband_Earpiece", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "zone": "Temple & Ear Comms Rig", "mount": "2x Hidden Underside MW_66 Hair-Clip Bridges", "plate_group": "main", "builder": c007_h01_section6_headset_rig},
            {"id": "H02", "slug": "Quiver_Strap_Cobra_Buckle", "qty": 1, "hero": True, "symmetric": True, "zone": "Chest / Quiver Harness", "mount": "Dual Beveled 32mm Webbing Slots", "plate_group": "main", "builder": c007_h02_quiver_cobra_buckle},
            {"id": "H03", "slug": "Curved_Archer_Bracer_Guard", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Forearm Bowstring Guard", "mount": "4x Hidden Underside Forearm Strap Bridges", "plate_group": "main", "builder": c007_h03_archer_bracer_guard},
            {"id": "H04", "slug": "Curved_Section6_Chest_Harness_Plate", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "zone": "Tactical Chest Rig", "mount": "3x Hidden Underside 22mm Harness Strap Bridges", "plate_group": "main", "builder": c007_h04_chest_harness_rig_plate},
            {"id": "P01", "slug": "Section6_Octagon_Collar_Badge", "qty": 2, "symmetric": True, "zone": "Jacket Collar & Harness", "mount": "Flush Z=0 Brooch Pin Bay + Ø8x2mm Magnet Pocket", "plate_group": "accent", "builder": lambda: make_chamfered_faction_badge(44.0, 40.0, shape="oct", z_thick=5.6, emblem_style="chevron", mount="brooch_magnet")},
            {"id": "P02", "slug": "Tactical_Sleeve_Band_Clip", "qty": 4, "symmetric": True, "zone": "Yellow Armband / Sleeves", "mount": "Flush Z=0 Recessed Stitch Tunnel", "plate_group": "accent", "builder": c007_p02_tactical_sleeve_clip},
            {"id": "P03", "slug": "Faceted_Tactical_Cord_Aglet", "qty": 4, "symmetric": True, "zone": "Hoodie & Jacket Drawstrings", "mount": "Axial Ø4.8mm Cord Bore (Aglet)", "plate_group": "accent", "builder": c007_p03_tactical_cord_aglet},
            {"id": "P04", "slug": "Section6_Hex_Harness_Clip", "qty": 2, "symmetric": True, "zone": "Chest & Quiver Straps", "mount": "Dual Beveled 25mm Webbing Slots", "plate_group": "main", "builder": c007_p04_harumasa_hex_clip},
            {"id": "P05", "slug": "Archer_Draw_Hand_Guard_Plate", "qty": 1, "symmetric": True, "zone": "Archer Glove Back", "mount": "Dual 18mm Strap Slots + Flush Ø8x2mm Magnet Pocket", "plate_group": "main", "builder": c007_p05_archer_hand_guard},
        ],
        "flagged": [],
    },
    {
        "code": "C008",
        "slug": "Ellen_Joe",
        "name": "Ellen Joe (Victoria Housekeeping)",
        "palette": ["#22242A", "#D43044"],
        "plate_groups": [
            ("main", "Victoria Obsidian Black Hardware", "#22242A", 1),
            ("accent", "Shark Crimson & Silver Trim", "#D43044", 2),
        ],
        "notes": "Victoria Housekeeping shark-maid Ellen Joe canonical hardware kit: sculpted serrated shark-tooth geometric hairpins, baroque Victoria Housekeeping collar brooch, neck-curved serrated shark-tooth Gothic choker with cathedral shield crest, apron strap buckles, metallic shark-tail ring clasps, and shark-fin ear charms.",
        "parts": [
            {"id": "H01", "slug": "Shark_Tooth_Geometric_Hairpin", "qty": 2, "hero": True, "zone": "Side Bangs Hairpins", "mount": "Flush Z=0 MW_66 Hair-Clip Tunnel", "plate_group": "accent", "builder": c008_h01_shark_tooth_hairpin},
            {"id": "H02", "slug": "Victoria_Baroque_Collar_Brooch", "qty": 1, "hero": True, "symmetric": True, "zone": "Maid Collar Centerpiece", "mount": "Flush Z=0 26mm Brooch Pin Bay + Ø8x2mm Magnet Pocket", "plate_group": "accent", "builder": c008_h02_victoria_baroque_brooch},
            {"id": "H03", "slug": "Curved_Shark_Tooth_Gothic_Choker", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Neck Gothic Choker", "mount": "3x Hidden Underside 14mm Collar-Strap Bridges", "plate_group": "main", "builder": c008_h03_shark_tooth_gothic_choker},
            {"id": "H04", "slug": "Curved_Victoria_Maid_Headband_Crest", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Maid Headpiece Crown", "mount": "3x Hidden Underside MW_66 Hair-Clip Bridges", "plate_group": "accent", "builder": c008_h04_maid_headband_crest},
            {"id": "P01", "slug": "Apron_Strap_Slider_Buckle", "qty": 4, "symmetric": True, "zone": "Maid Apron & Suspenders", "mount": "Dual Beveled 19mm Ribbon Slots", "plate_group": "main", "builder": c008_p01_apron_strap_buckle},
            {"id": "P02", "slug": "Shark_Tail_Ring_Clasp", "qty": 2, "symmetric": True, "zone": "Shark Tail Harness Accent", "mount": "Dual 16mm Strap Slots + Flush Ø8x2mm Magnet Pocket", "plate_group": "main", "builder": c008_p02_tail_ring_clip},
            {"id": "P03", "slug": "Shark_Fin_Ear_Stud_Charm", "qty": 4, "zone": "Ear Piercing / Cuff Charms", "mount": "Top Jump-Ring Eyelet (Earring)", "plate_group": "accent", "builder": c008_p03_shark_ear_charm},
            {"id": "P04", "slug": "Victoria_Housekeeping_Nameplate", "qty": 1, "symmetric": True, "zone": "Maid Apron Chest Badge", "mount": "Flush Z=0 Brooch Pin Bay + Ø8x2mm Magnet Pocket", "plate_group": "accent", "builder": lambda: make_chamfered_faction_badge(54.0, 38.0, shape="rect_chamfer", z_thick=5.8, emblem_style="cross", mount="brooch_magnet")},
            {"id": "P05", "slug": "Maid_Shoe_Baroque_Buckle", "qty": 2, "symmetric": True, "zone": "Mary-Jane Maid Shoes", "mount": "Dual Beveled 20mm Shoe-Strap Slots", "plate_group": "main", "builder": c008_p05_maid_shoe_buckle},
            {"id": "P06", "slug": "Victoria_Apron_Back_Bow_Plaque", "qty": 1, "symmetric": True, "zone": "Rear Apron Waist Bow", "mount": "Flush Z=0 32mm Brooch Pin Bay + Dual Ø8x2mm Magnets", "plate_group": "accent", "builder": c008_p06_apron_bow_plaque},
        ],
        "flagged": [
            {"name": "Plush / EVA-Foam Articulated Shark Tail", "print_qty": 1, "crop_frac": (0.55, 0.30, 1.0, 0.98), "reason": "Large lightweight plush/EVA-foam shark tail requires soft stuffed or foam construction for safe convention wear; excluded from rigid CAD (0 Tripo)."},
        ],
    },
    {
        "code": "C009",
        "slug": "Nicole_Demara",
        "name": "Nicole Demara (Cunning Hares)",
        "palette": ["#E85D9C", "#E2BA48"],
        "plate_groups": [
            ("main", "Street Gold Buckles & Hip Chain", "#E2BA48", 1),
            ("accent", "Cunning Hares Neon Pink Accents", "#E85D9C", 2),
        ],
        "notes": "Cunning Hares boss Nicole Demara street-glam cosplay hardware kit: oversized milled coin-star belt buckle, chunky faceted hip-chain link assembly, bold Y2K geometric hair-clasp bars, choker O-ring star pendant, 5-point jacket star studs, and side-release strap clips.",
        "parts": [
            {"id": "H01", "slug": "Cunning_Hares_Coin_Star_Buckle", "qty": 1, "hero": True, "symmetric": True, "zone": "Oversized Hip Belt", "mount": "Dual 32mm Belt Slots + Dual Ø8x2mm Magnet Pockets", "plate_group": "main", "builder": c009_h01_cunning_hares_coin_buckle},
            {"id": "H02", "slug": "Chunky_Faceted_Hip_Chain_Link", "qty": 4, "hero": True, "symmetric": True, "zone": "Layered Hip Chain", "mount": "Dual Reinforced End Jump-Ring Eyelets (Ring Link)", "plate_group": "main", "builder": c009_h02_chunky_hip_chain_link},
            {"id": "H03", "slug": "Geometric_Sparkle_Hair_Clasp", "qty": 2, "hero": True, "symmetric": True, "zone": "Hair Barrette Clasps", "mount": "Flush Z=0 MW_66 Hair-Clip Tunnel", "plate_group": "accent", "builder": c009_h03_geometric_hair_clasp},
            {"id": "P01", "slug": "Choker_Ring_Star_Charm", "qty": 1, "symmetric": True, "zone": "Neck Choker Center", "mount": "Flush Z=0 Ø6x2mm Magnet Pocket", "plate_group": "main", "builder": c009_p01_choker_ring_charm},
            {"id": "P02", "slug": "Star_Jacket_Stud", "qty": 6, "symmetric": True, "zone": "Shorts & Jacket Trim", "mount": "Flush Z=0 Recessed Stitch Tunnel", "plate_group": "accent", "builder": c009_p02_star_jacket_stud},
            {"id": "P03", "slug": "Street_Side_Release_Clip", "qty": 4, "symmetric": True, "zone": "Thigh & Bag Straps", "mount": "Dual Beveled 22mm Webbing Slots", "plate_group": "accent", "builder": lambda: make_tactical_qr_buckle(22.0, style="side_release", z_thick=7.4, part="frame_onepiece")},
            {"id": "P04", "slug": "Cunning_Hares_Faction_Badge", "qty": 2, "symmetric": True, "zone": "Jacket & Bag Emblem", "mount": "Flush Z=0 Brooch Pin Bay + Ø8x2mm Magnet Pocket", "plate_group": "main", "builder": c009_p04_cunning_hares_badge},
            {"id": "P05", "slug": "Oversized_Street_Bag_Buckle", "qty": 2, "symmetric": True, "zone": "Briefcase & Boot Straps", "mount": "Dual Beveled 26mm Webbing Slots", "plate_group": "main", "builder": c009_p05_street_bag_buckle},
        ],
        "flagged": [],
    },
    {
        "code": "C010",
        "slug": "Anby_Demara",
        "name": "Anby Demara (Cunning Hares)",
        "palette": ["#2C3038", "#6CE048"],
        "plate_groups": [
            ("main", "Tactical Charcoal Earcups & Harness", "#2C3038", 1),
            ("accent", "Anby Cyber-Lime Clips & Fobs", "#6CE048", 2),
        ],
        "notes": "Cunning Hares tactician Anby Demara hardware pack: hollowed ergonomic angled cyber headphone earcup pair with lightning trim, neck-curved tech collar power-pack clasp, heavy chest-strap quick-release buckle, cyber-lime triangular hairclips, hex backpack clips, and tactical dog-tag fobs.",
        "parts": [
            {"id": "H01", "slug": "Tactical_Angled_Headphone_Earcup", "qty": 2, "hero": True, "zone": "Over-Ear Headphones", "mount": "Integrated Top 15mm Headband Pass-Through Yoke", "plate_group": "main", "builder": c010_h01_tactical_headphone_cup},
            {"id": "H02", "slug": "Curved_Tech_Collar_Power_Clasp", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Techwear Jacket Collar", "mount": "3x Hidden Underside 14mm Collar-Strap Bridges", "plate_group": "main", "builder": c010_h02_tech_collar_power_clasp},
            {"id": "H03", "slug": "Heavy_Chest_QR_Harness_Buckle", "qty": 1, "hero": True, "symmetric": True, "zone": "Chest Harness Strap", "mount": "Dual Beveled 30mm Webbing Slots", "plate_group": "main", "builder": c010_h03_chest_qr_buckle},
            {"id": "H04", "slug": "Curved_Shoulder_Battery_Guard", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Shoulder Battery Harness", "mount": "3x Hidden Underside Harness Strap Bridges", "plate_group": "main", "builder": c010_h04_shoulder_battery_guard},
            {"id": "P01", "slug": "Cyber_Green_Triangle_Hairclip", "qty": 4, "symmetric": True, "zone": "Side Bangs Hairclips", "mount": "Flush Z=0 MW_66 Hair-Clip Tunnel", "plate_group": "accent", "builder": c010_p01_green_triangle_hairclip},
            {"id": "P02", "slug": "Backpack_Hex_Strap_Clip", "qty": 4, "symmetric": True, "zone": "Battery Backpack Straps", "mount": "Dual Beveled 26mm Webbing Slots", "plate_group": "main", "builder": c010_p02_anby_hex_clip},
            {"id": "P03", "slug": "Tactical_Dog_Tag_Fob", "qty": 2, "zone": "Belt & Zipper Lanyard", "mount": "Top Beveled Keyring Hole (Bail Only)", "plate_group": "accent", "builder": lambda: make_dog_tag_or_keychain_fob(28.0, 50.0, style="dog_tag", z_thick=4.2)},
            {"id": "P04", "slug": "Cunning_Hares_Hex_Chest_Badge", "qty": 1, "symmetric": True, "zone": "Jacket Chest Patch", "mount": "Flush Z=0 Brooch Pin Bay + Ø8x2mm Magnet Pocket", "plate_group": "accent", "builder": lambda: make_chamfered_faction_badge(46.0, 46.0, shape="hex", z_thick=5.6, emblem_style="chevron", mount="brooch_magnet")},
            {"id": "P05", "slug": "Battery_Pack_Belt_Keeper", "qty": 2, "symmetric": True, "zone": "Back Battery Harness", "mount": "Flush Z=0 Ø8x2mm Magnet Pocket", "plate_group": "main", "builder": c010_p05_battery_belt_keeper},
        ],
        "flagged": [],
    },
    {
        "code": "C011",
        "slug": "Billy_Kid",
        "name": "Billy Kid (Cunning Hares)",
        "palette": ["#D42A2E", "#DCE0E8"],
        "plate_groups": [
            ("main", "Chrome Bionic Silver Armor & Spurs", "#DCE0E8", 1),
            ("accent", "Starlight Crimson Jacket Hardware", "#D42A2E", 2),
        ],
        "notes": "Cunning Hares cyborg gunslinger Billy Kid cosplay hardware kit: Starlight Knight winged 5-point star belt buckle, curved bionic jaw-plate cheek trim, twin 6-chamber revolver-holster belt clasps, jacket 5-point star studs, mechanical click-in collar clips (with spring pinch-clips), and con-safe western boot spurs.",
        "parts": [
            {"id": "H01", "slug": "Starlight_Knight_Belt_Buckle", "qty": 1, "hero": True, "symmetric": True, "zone": "Hero Waist Belt", "mount": "Dual 32mm Belt Slots + Dual Ø8x2mm Magnet Pockets", "plate_group": "main", "builder": c011_h01_starlight_knight_buckle},
            {"id": "H02", "slug": "Curved_Bionic_Jaw_Plate_Trim", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Lower Cheek / Jaw Trim", "mount": "2x Hidden Underside 14mm Elastic Strap Bridges", "plate_group": "main", "builder": c011_h02_bionic_jaw_plate},
            {"id": "H03", "slug": "Revolver_Holster_Belt_Clasp", "qty": 2, "hero": True, "symmetric": True, "zone": "Twin Thigh Holster Belts", "mount": "Dual 34mm Belt Slots + Flush Ø8x2mm Magnet Pocket", "plate_group": "accent", "builder": c011_h03_revolver_holster_clasp},
            {"id": "H04", "slug": "Curved_Cyborg_Wrist_Bracer_Cuff", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Cyborg Forearm Cuffs", "mount": "4x Hidden Underside Forearm Strap Bridges", "plate_group": "main", "builder": c011_h04_cyborg_wrist_bracer},
            {"id": "P01", "slug": "Jacket_5Pt_Star_Stud", "qty": 6, "symmetric": True, "zone": "Red Biker Jacket", "mount": "Flush Z=0 Recessed Stitch Tunnel", "plate_group": "accent", "builder": c011_p01_jacket_star_stud},
            {"id": "P02", "slug": "Bionic_Collar_Tip_Clip", "qty": 2, "symmetric": True, "zone": "Jacket Collar Tips", "mount": "Hidden Rear Click-In Collar Pinch-Clip Slot", "plate_group": "main", "builder": c011_p02_mechanical_collar_clip},
            {"id": "P03", "slug": "Western_Cyborg_Boot_Spur", "qty": 2, "symmetric": True, "zone": "Boot Heels", "mount": "Dual Beveled 12mm Heel-Strap Slots", "plate_group": "main", "builder": c011_p03_boot_spur},
            {"id": "P04", "slug": "Click_In_Collar_Pinch_Clip", "qty": 2, "shared_utility": True, "infill_override": "100%", "zone": "Collar Backer Utility", "mount": "Click-In Spring Pinch Clip (Pairs with P02)", "plate_group": "main", "builder": build_click_in_collar_pinch_clip},
            {"id": "P05", "slug": "Starlight_Knight_Chest_Badge", "qty": 1, "symmetric": True, "zone": "Red Jacket Chest", "mount": "Flush Z=0 Brooch Pin Bay + Ø8x2mm Magnet Pocket", "plate_group": "accent", "builder": lambda: make_chamfered_faction_badge(48.0, 48.0, shape="shield", z_thick=5.8, emblem_style="star", mount="brooch_magnet")},
        ],
        "flagged": [],
    },
    {
        "code": "C012",
        "slug": "Hugo",
        "name": "Hugo Vlad (Mockingbird)",
        "palette": ["#D8B256", "#26324E"],
        "plate_groups": [
            ("main", "Mockingbird Gilt Gold Jewelry", "#D8B256", 1),
            ("accent", "Aristocrat Navy Trim & Links", "#26324E", 2),
        ],
        "notes": "Mockingbird phantom-thief Hugo Vlad cosplay hardware kit: winged Mockingbird roman-gear pocket watch fob, curved gentleman's filigree monocle frame, gothic cravat dagger brooch, swept baroque cape clasps, scalloped aristocrat coat buttons, and faceted pocket-watch chain links.",
        "parts": [
            {"id": "H01", "slug": "Mockingbird_Pocket_Watch_Fob", "qty": 1, "hero": True, "zone": "Waistcoat Pocket Fob", "mount": "Top Chain Bail + Flush Z=0 Ø8x2mm Magnet Pocket", "plate_group": "main", "builder": c012_h01_mockingbird_pocket_watch},
            {"id": "H02", "slug": "Curved_Gentlemans_Monocle_Frame", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "zone": "Right Eye Monocle", "mount": "Side Chain Bail + Hidden Underside Temple Bridge", "plate_group": "main", "builder": c012_h02_gentlemans_monocle},
            {"id": "H03", "slug": "Gothic_Cravat_Dagger_Brooch", "qty": 1, "hero": True, "symmetric": True, "zone": "Neck Cravat Centerpiece", "mount": "Flush Z=0 30mm Brooch Pin Bay + Ø8x2mm Magnet Pocket", "plate_group": "accent", "builder": c012_h03_cravat_dagger_brooch},
            {"id": "P01", "slug": "Baroque_Cape_Wing_Clasp", "qty": 2, "zone": "Coat Cape Shoulders", "mount": "End Chain Eyelet + Flush Z=0 Ø8x2mm Magnet Pocket", "plate_group": "main", "builder": c012_p01_baroque_cape_clasp},
            {"id": "P02", "slug": "Aristocrat_Coat_Button", "qty": 6, "symmetric": True, "zone": "Double-Breasted Coat", "mount": "Flush Z=0 Recessed Stitch Tunnel", "plate_group": "main", "builder": c012_p02_aristocrat_coat_button},
            {"id": "P03", "slug": "Watch_Chain_Filigree_Link", "qty": 6, "symmetric": True, "zone": "Pocket-Watch Chain", "mount": "Dual End Jump-Ring Eyelets (Ring Link)", "plate_group": "accent", "builder": c012_p03_watch_chain_link},
            {"id": "P04", "slug": "Mockingbird_Wax_Seal_Medallion", "qty": 1, "symmetric": True, "zone": "Coat Lapel Emblem", "mount": "Flush Z=0 Brooch Pin Bay + Ø8x2mm Magnet Pocket", "plate_group": "main", "builder": lambda: make_chamfered_faction_badge(46.0, 46.0, shape="round", z_thick=5.8, emblem_style="star", mount="brooch_magnet")},
            {"id": "P05", "slug": "Aristocrat_Filigree_Belt_Buckle", "qty": 2, "symmetric": True, "zone": "Waistcoat & Dress Shoes", "mount": "Dual Beveled 24mm Strap Slots", "plate_group": "main", "builder": c012_p05_aristocrat_filigree_buckle},
        ],
        "flagged": [],
    },
    {
        "code": "C013",
        "slug": "Caesar_King",
        "name": "Caesar King (Sons of Calydon)",
        "palette": ["#D8AE4A", "#2C2E34"],
        "plate_groups": [
            ("main", "Overlord Gold Crown & Shield Crest", "#D8AE4A", 1),
            ("accent", "Ironclad Biker Black Armor & Rivets", "#2C2E34", 2),
        ],
        "notes": "Sons of Calydon Overlord Caesar King hardware pack: dome-curved golden laurel-cog crown headband, curved spiked biker shoulder pauldron, mini-Aegis shield-crest heavy belt plaque, octagonal pyramid jacket rivets, armored gauntlet strap buckles, and heavy D-ring collar tabs.",
        "parts": [
            {"id": "H01", "slug": "Curved_Calydon_Laurel_Cog_Crown", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Headband / Crown", "mount": "3x Hidden Underside MW_66 Hair-Clip Bridges", "plate_group": "main", "builder": c013_h01_laurel_cog_crown},
            {"id": "H02", "slug": "Curved_Spiked_Biker_Pauldron", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Shoulder Armor", "mount": "3x Hidden Underside 1-Inch Shoulder-Strap Bridges", "plate_group": "accent", "builder": c013_h02_spiked_biker_pauldron},
            {"id": "H03", "slug": "Shield_Crest_Heavy_Belt_Plaque", "qty": 1, "hero": True, "symmetric": True, "zone": "Overlord Waist Belt", "mount": "Dual 36mm Belt Slots + Dual Ø8x2mm Magnet Pockets", "plate_group": "main", "builder": c013_h03_shield_crest_belt_plaque},
            {"id": "H04", "slug": "Curved_Overlord_Gauntlet_Bracer", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Shield-Arm Forearm Bracer", "mount": "4x Hidden Underside Forearm Strap Bridges", "plate_group": "accent", "builder": c013_h04_overlord_gauntlet_bracer},
            {"id": "P01", "slug": "Biker_Pyramid_Jacket_Rivet", "qty": 8, "symmetric": True, "zone": "Leather Jacket & Skirt", "mount": "Flush Z=0 Recessed Stitch Tunnel", "plate_group": "accent", "builder": c013_p01_jacket_pyramid_rivet},
            {"id": "P02", "slug": "Gauntlet_Strap_Roller_Buckle", "qty": 4, "symmetric": False, "zone": "Gauntlet & Boot Straps", "mount": "Dual Beveled 22mm Strap Slots", "plate_group": "accent", "builder": c013_p02_gauntlet_strap_buckle},
            {"id": "P03", "slug": "Calydon_Collar_DRing_Tab", "qty": 4, "symmetric": True, "zone": "Collar & Chest Straps", "mount": "Flush Z=0 Recessed Stitch Tunnel", "plate_group": "main", "builder": c013_p03_calydon_collar_dring},
            {"id": "P04", "slug": "Calydon_Overlord_Shield_Badge", "qty": 1, "symmetric": True, "zone": "Jacket Chest Crest", "mount": "Flush Z=0 Brooch Pin Bay + Ø8x2mm Magnet Pocket", "plate_group": "main", "builder": lambda: make_chamfered_faction_badge(50.0, 52.0, shape="shield", z_thick=6.0, emblem_style="gear", mount="brooch_magnet")},
            {"id": "P05", "slug": "Overlord_Boot_Cobra_Buckle", "qty": 2, "symmetric": True, "zone": "Armored Boot Straps", "mount": "Dual Beveled 30mm Webbing Slots", "plate_group": "accent", "builder": c013_p05_caesar_boot_cobra},
        ],
        "flagged": [],
    },
    {
        "code": "C014",
        "slug": "Evelyn_Astra_Yao",
        "name": "Evelyn & Astra Yao (Stars of Lyra)",
        "palette": ["#E4C05A", "#B8283C"],
        "plate_groups": [
            ("main", "Lyra Starlight Gold Jewelry", "#E4C05A", 1),
            ("accent", "Velvet Crimson Stage Trim", "#B8283C", 2),
        ],
        "notes": "Duo Stars of Lyra (Astra Yao & Evelyn Chevalier) couture cosplay hardware pack: Astra's dome-curved treble-clef & star celestial hair-crown, Evelyn's razor-sharp geometric coat clasp, Astra's faceted diamond microphone-ring & chest brooch, geometric drop earrings, Art-Deco cufflinks, and satin ribbon clasps.",
        "parts": [
            {"id": "H01", "slug": "Curved_Treble_Clef_Star_Crown", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "zone": "Astra Yao Hair Crown", "mount": "3x Hidden Underside MW_66 Hair-Clip Bridges", "plate_group": "main", "builder": c014_h01_treble_clef_star_crown},
            {"id": "H02", "slug": "Evelyn_Geometric_Coat_Clasp", "qty": 1, "hero": True, "symmetric": True, "zone": "Evelyn Coat Chest Clasp", "mount": "Flush Z=0 32mm Brooch Pin Bay + Dual Ø6x2mm Magnets", "plate_group": "accent", "builder": c014_h02_evelyn_geometric_clasp},
            {"id": "H03", "slug": "Astra_Diamond_Mic_Ring_Brooch", "qty": 1, "hero": True, "symmetric": True, "zone": "Astra Yao Bodice Brooch", "mount": "Flush Z=0 28mm Brooch Pin Bay + Ø8x2mm Magnet Pocket", "plate_group": "main", "builder": c014_h03_astra_mic_ring_brooch},
            {"id": "H04", "slug": "Curved_Celestial_Lyra_Wrist_Bangle", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Astra Yao Wrist Bangles", "mount": "2x Hidden Underside Elastic Cuff Bridges", "plate_group": "main", "builder": c014_h04_celestial_wrist_bangle},
            {"id": "P01", "slug": "Lyra_Geometric_Drop_Earring", "qty": 2, "symmetric": True, "zone": "Diva Drop Earrings", "mount": "Top Jump-Ring Eyelet (Earring)", "plate_group": "main", "builder": c014_p01_lyra_drop_earring},
            {"id": "P02", "slug": "Stars_Of_Lyra_Cufflink", "qty": 4, "symmetric": True, "zone": "Evelyn Shirt Cuffs", "mount": "Flush Z=0 Recessed Stitch Tunnel", "plate_group": "accent", "builder": c014_p02_lyra_cufflink},
            {"id": "P03", "slug": "Satin_Ribbon_Gem_Clasp", "qty": 4, "symmetric": True, "zone": "Dress & Bow Ribbons", "mount": "Flush Z=0 Ø8x2mm Magnet Pocket", "plate_group": "accent", "builder": c014_p03_satin_ribbon_clasp},
            {"id": "P04", "slug": "Stars_Of_Lyra_Concert_Badge", "qty": 2, "symmetric": True, "zone": "Stage Cape & Jacket Crest", "mount": "Flush Z=0 Brooch Pin Bay + Ø8x2mm Magnet Pocket", "plate_group": "main", "builder": lambda: make_chamfered_faction_badge(46.0, 46.0, shape="diamond", z_thick=5.8, emblem_style="star", mount="brooch_magnet")},
            {"id": "P05", "slug": "Evelyn_Tailored_Belt_Clasp", "qty": 1, "symmetric": True, "zone": "Evelyn Waist Belt", "mount": "Dual Beveled 24mm Belt-Strap Slots", "plate_group": "accent", "builder": c014_p05_evelyn_belt_clasp},
            {"id": "P06", "slug": "Astra_Stage_Back_Bow_Crest", "qty": 1, "symmetric": True, "zone": "Astra Rear Dress Bow", "mount": "Flush Z=0 32mm Brooch Pin Bay + Dual Ø8x2mm Magnets", "plate_group": "main", "builder": c014_p06_astra_back_bow_crest},
        ],
        "flagged": [],
    },
]


# ===========================================================================
# CANONICAL REFERENCE QUERIES (C001–C014)
# ===========================================================================
ZZZ_REF_QUERIES: list[CharacterRefQuery] = [
    CharacterRefQuery(code="C001", slug="Hoshimi_Miyabi", name="Hoshimi Miyabi (Section 6)", search_terms=["hoshimi miyabi", "miyabi"], extra_deny=["dignified", "blossom", "skin"], wiki_titles=["Hoshimi Miyabi"]),
    CharacterRefQuery(code="C002", slug="Jane_Doe", name="Jane Doe (Criminal Investigation Special Response Team)", search_terms=["jane doe"], extra_deny=["nocturne", "tail"], wiki_titles=["Jane Doe"]),
    CharacterRefQuery(code="C003", slug="Vivian", name="Vivian (Mockingbird)", search_terms=["vivian"], extra_deny=["iris", "shore", "umbrella", "kr"], wiki_titles=["Vivian"]),
    CharacterRefQuery(code="C004", slug="Belle_Wise", name="Belle & Wise / Phaethon (Random Play)", search_terms=["belle", "phaethon", "wise"], extra_deny=["brilliance", "stars", "oath", "skies"], wiki_titles=["Belle", "Wise"]),
    CharacterRefQuery(code="C005", slug="Burnice_White", name="Burnice White (Sons of Calydon)", search_terms=["burnice white", "burnice whita", "burnice"], wiki_titles=["Burnice White"]),
    CharacterRefQuery(code="C006", slug="Lighter", name="Lighter (Sons of Calydon)", search_terms=["lighter"], wiki_titles=["Lighter"]),
    CharacterRefQuery(code="C007", slug="Asaba_Harumasa", name="Asaba Harumasa (Section 6)", search_terms=["asaba harumasa", "harumasa"], wiki_titles=["Asaba Harumasa"]),
    CharacterRefQuery(code="C008", slug="Ellen_Joe", name="Ellen Joe (Victoria Housekeeping)", search_terms=["ellen joe"], allow_keywords=["maid"], extra_deny=["black dress", "fes", "2025", "tail"], wiki_titles=["Ellen Joe"]),
    CharacterRefQuery(code="C009", slug="Nicole_Demara", name="Nicole Demara (Cunning Hares)", search_terms=["nicole demara", "nicole"], extra_deny=["shos"], wiki_titles=["Nicole Demara"]),
    CharacterRefQuery(code="C010", slug="Anby_Demara", name="Anby Demara (Cunning Hares)", search_terms=["anby demara", "anby"], extra_deny=["silver soldier", "wise", "protagonists"], wiki_titles=["Anby Demara"]),
    CharacterRefQuery(code="C011", slug="Billy_Kid", name="Billy Kid (Cunning Hares)", search_terms=["billy the kid", "billy kid"], extra_deny=["mask"], wiki_titles=["Billy Kid"]),
    CharacterRefQuery(code="C012", slug="Hugo", name="Hugo Vlad (Mockingbird)", search_terms=["hugo vlad", "hugo"], extra_deny=["sickle", "hook"], wiki_titles=["Hugo Vlad", "Hugo"]),
    CharacterRefQuery(code="C013", slug="Caesar_King", name="Caesar King (Sons of Calydon)", search_terms=["caesar king", "caesar"], wiki_titles=["Caesar King"]),
    CharacterRefQuery(code="C014", slug="Evelyn_Astra_Yao", name="Evelyn & Astra Yao (Stars of Lyra)", search_terms=["evelyn chevalier", "astra yao"], extra_deny=["chandelier"], wiki_titles=["Evelyn Chevalier", "Astra Yao"]),
]


def _build_all_refs_contact_sheet(proof_out: Path) -> Path:
    sroot = get_series_root(SERIES_CODE)
    tiles: list[tuple[str, Path]] = []
    for q in ZZZ_REF_QUERIES:
        rdir = sroot / f"{q.code}_{q.slug}_Accessories" / "01_Reference_Photos"
        if not rdir.exists():
            continue
        imgs = sorted(p for p in rdir.iterdir() if p.is_file() and p.suffix.lower() in (".jpg", ".jpeg", ".png"))
        for p in imgs[:2]:
            with Image.open(p) as im:
                w, h = im.size
            tiles.append((f"{q.code} {q.slug} | {p.stem[:18]} ({w}x{h})", p))
    cols = 4
    rows = max(1, (len(tiles) + cols - 1) // cols)
    tw, th, hdr = 320, 320, 42
    canvas = Image.new("RGB", (cols * tw, hdr + rows * th), (18, 20, 26))
    draw = ImageDraw.Draw(canvas)
    draw.rectangle([0, 0, cols * tw, hdr - 1], fill=(32, 36, 52))
    draw.text((12, 12), f"{SERIES_CODE} (Zenless Zone Zero) Canonical Reference Proof | {len(tiles)} tiles across 14 chars", fill=(255, 232, 128))
    for i, (lbl, imp) in enumerate(tiles):
        r, c = divmod(i, cols)
        im = Image.open(imp).convert("RGB")
        if im.height > im.width * 2.2:
            im = im.crop((0, 0, im.width, min(im.height, int(im.width * 1.4))))
        im.thumbnail((tw - 10, th - 26), Image.Resampling.LANCZOS)
        canvas.paste(im, (c * tw + (tw - im.width) // 2, hdr + r * th + 22 + (th - 26 - im.height) // 2))
        draw.text((c * tw + 6, hdr + r * th + 4), lbl[:44], fill=(255, 232, 120))
    proof_out.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(proof_out, quality=88)
    print(f"  [PROOF] Saved 1280px full reference proof sheet: {proof_out}")
    return proof_out


def pull_refs(only_codes: set[str] | None = None) -> dict[str, dict]:
    REF_HTTP_HEADERS["User-Agent"] = REF_WIKI_HEADERS["User-Agent"]
    REF_HTTP_HEADERS["Accept"] = "application/json,text/html,image/png,image/jpeg,image/webp,*/*;q=0.8"
    sroot = get_series_root(SERIES_CODE)
    miss_log = sroot / "MISSING_REFERENCES_LOG.md"
    if miss_log.exists():
        miss_log.unlink()
    queries = [q for q in ZZZ_REF_QUERIES if not only_codes or q.code in only_codes]
    proof_out = Path(tempfile.gettempdir()) / "mw103_zzz_refs_proof.png"
    res = pull_series_references(SERIES_CODE, queries, proof_out=proof_out if not only_codes else None, max_imgs_per_char=6, append_missing_log=True)
    if only_codes:
        _build_all_refs_contact_sheet(proof_out)
    return res


def build_heroes_collage(out_jpg: Path) -> Path:
    """Stitch all 14 `05_MW_103_C*_Bespoke_Heroes_Proof.png` renders into a crisp 1280px review collage."""
    sroot = get_series_root(SERIES_CODE)
    boards: list[tuple[str, Path]] = []
    for sp in ZZZ_CHARACTER_SPECS:
        p = sroot / f"{sp['code']}_{sp['slug']}_Accessories" / "07_Real_Print_Photos" / f"05_{SERIES_CODE}_{sp['code']}_Bespoke_Heroes_Proof.png"
        if p.exists():
            boards.append((f"{sp['code']} {sp['slug']}", p))
    if not boards:
        raise FileNotFoundError(f"No 05_{SERIES_CODE}_*_Bespoke_Heroes_Proof.png files found under {sroot}")

    cols = 2
    rows = (len(boards) + cols - 1) // cols
    tw = 640  # 2 * 640 = 1280 px wide!
    th = 400
    hdr = 44
    canvas = Image.new("RGB", (cols * tw, hdr + rows * th), (14, 16, 22))
    draw = ImageDraw.Draw(canvas)
    draw.rectangle([0, 0, cols * tw, hdr - 1], fill=(28, 34, 48))
    draw.text((14, 12), f"MW_103 Zenless Zone Zero — Bespoke Orthographic Heroes Collage ({len(boards)}/14 Characters)", fill=(255, 224, 120))
    for i, (lbl, bp) in enumerate(boards):
        r, c = divmod(i, cols)
        im = Image.open(bp).convert("RGB")
        im.thumbnail((tw - 10, th - 10), Image.Resampling.LANCZOS)
        x0 = c * tw + (tw - im.width) // 2
        y0 = hdr + r * th + (th - im.height) // 2
        canvas.paste(im, (x0, y0))
        draw.rectangle([c * tw + 2, hdr + r * th + 2, (c + 1) * tw - 2, hdr + (r + 1) * th - 2], outline=(58, 66, 88), width=1)
    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_jpg, format="JPEG", quality=90)
    print(f"[COLLAGE OK] Saved {len(boards)} hero boards -> {out_jpg} ({canvas.width}x{canvas.height})")
    return out_jpg


def supplement_c004_wise_refs() -> Path:
    """Balance C004 Belle & Wise canonical references: keep 4 Belle + add 3 canonical Wise default-outfit photos."""
    sroot = get_series_root(SERIES_CODE)
    rdir = sroot / "C004_Belle_Wise_Accessories" / "01_Reference_Photos"
    rdir.mkdir(parents=True, exist_ok=True)
    src_json = rdir / "reference_sources.json"
    meta = json.loads(src_json.read_text(encoding="utf-8")) if src_json.exists() else {}

    # Keep Belle's 3 crisp DokiDoki-SR costume photos (drop size chart 04 & tall strip 06); add Belle Wiki + 3 Wise!
    keep_belle = {
        "01_belle_wise_dokidoki_sr_gallery.jpg",
        "02_belle_wise_dokidoki_sr_gallery.jpg",
        "03_belle_wise_dokidoki_sr_gallery.jpg",
    }
    for p in list(rdir.iterdir()):
        if p.is_file() and p.suffix.lower() in (".jpg", ".jpeg", ".png") and p.name not in keep_belle:
            p.unlink()

    kept_entries = [im for im in meta.get("images", []) if im.get("file") in keep_belle]

    # 1 Official ZZZ Wiki Belle Portrait + 3 verified canonical default-outfit Wise references (4 Belle + 3 Wise!)
    wise_sources = [
        (
            "04_belle_wiki_portrait.jpg",
            "fandom_wiki",
            "wiki_portrait",
            "https://static.wikia.nocookie.net/zenless-zone-zero/images/6/6e/Agent_Belle_Portrait.png/revision/latest?cb=20240707002545",
        ),
        (
            "05_wise_dokidoki_sr_gallery.jpg",
            "dokidoki_sr",
            "gallery",
            "https://cdn.shopify.com/s/files/1/0224/7308/0904/files/22b09baae9af740445b453477e7ded08.jpg?v=1710753932",
        ),
        (
            "06_wise_dokidoki_n_gallery.jpg",
            "dokidoki_n",
            "gallery",
            "https://cdn.shopify.com/s/files/1/0224/7308/0904/files/1_2369971b-ffd3-4c75-8f01-019f01b9a9ed.jpg?v=1730879576",
        ),
        (
            "07_wise_wiki_portrait.jpg",
            "fandom_wiki",
            "wiki_portrait",
            "https://static.wikia.nocookie.net/zenless-zone-zero/images/e/e8/Agent_Wise_Portrait.png/revision/latest?cb=20240707002534",
        ),
    ]
    headers = {
        "User-Agent": REF_WIKI_HEADERS["User-Agent"],
        "Accept": "image/png,image/jpeg,image/webp,*/*;q=0.8",
    }
    for fname, src_tag, kind, url in wise_sources:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read()
        im = Image.open(io.BytesIO(raw))
        if im.mode in ("RGBA", "LA", "P"):
            im = im.convert("RGBA")
            bg = Image.new("RGB", im.size, (255, 255, 255))
            bg.paste(im, mask=im.split()[-1])
            im = bg
        else:
            im = im.convert("RGB")
        out_p = rdir / fname
        im.save(out_p, format="JPEG", quality=92)
        b_out = out_p.read_bytes()
        kept_entries.append({
            "file": fname,
            "source": src_tag,
            "kind": kind,
            "w": im.width,
            "h": im.height,
            "kb": round(len(b_out) / 1024.0, 1),
            "sha256": hashlib.sha256(b_out).hexdigest(),
            "url": url,
        })
        print(f"  [C004 WISE REF OK] {fname} ({im.width}x{im.height}, {len(b_out)/1024.0:.1f} KB)")

    meta["selected_products"] = [
        {
            "store": "dokidoki",
            "tier": "dokidoki_sr",
            "score": 144,
            "title": "DokiDoki-SR Game Zenless Zone Zero Cosplay Belle Costume Phaethon",
            "url": "https://dokidokicos.com/products/dokidoki-sr-game-zenless-zone-zero-cosplay-belle-costume-phaethon",
        },
        {
            "store": "dokidoki",
            "tier": "dokidoki_sr",
            "score": 140,
            "title": "DokiDoki-SR Game Zenless Zone Zero Cosplay Phaethon Wise Costume",
            "url": "https://dokidokicos.com/products/dokidoki-sr-game-zenless-zone-zero-cosplay-phaethon-wise-costume",
        },
        {
            "store": "dokidoki",
            "tier": "dokidoki_n",
            "score": 79,
            "title": "DokiDoki-N Game Zenless Zone Zero Cosplay Protagonists Wise Costume ZZZ",
            "url": "https://dokidokicos.com/products/in-stock-dokidoki-n-game-zenless-zone-zero-cosplay-protagonists-anby-costume",
        },
        {
            "store": "fandom_wiki",
            "tier": "official_wiki",
            "score": 95,
            "title": "Zenless Zone Zero Wiki — Wise Official Portrait",
            "url": "https://zenless-zone-zero.fandom.com/wiki/Wise",
        },
    ]
    meta["product_title"] = "DokiDoki-SR Zenless Zone Zero Cosplay Phaethon Belle & Wise Default Costumes"
    meta["images"] = kept_entries
    src_json.write_text(json.dumps(meta, indent=2), encoding="utf-8")

    # Build quick visual verification contact sheet of all 7 C004 photos (4 Belle + 3 Wise)
    proof = Path(tempfile.gettempdir()) / "mw103_c004_refs_check.jpg"
    imgs = sorted(p for p in rdir.iterdir() if p.is_file() and p.suffix.lower() in (".jpg", ".jpeg", ".png"))
    cols = 4
    rows = max(1, (len(imgs) + cols - 1) // cols)
    tw, th, hdr = 320, 340, 40
    canvas = Image.new("RGB", (cols * tw, hdr + rows * th), (18, 20, 26))
    draw = ImageDraw.Draw(canvas)
    draw.rectangle([0, 0, cols * tw, hdr - 1], fill=(32, 36, 52))
    draw.text((12, 12), f"MW_103 C004 Belle & Wise Canonical References ({len(imgs)} images)", fill=(255, 232, 128))
    for i, imp in enumerate(imgs):
        r, c = divmod(i, cols)
        im = Image.open(imp).convert("RGB")
        w, h = im.size
        im.thumbnail((tw - 10, th - 28), Image.Resampling.LANCZOS)
        canvas.paste(im, (c * tw + (tw - im.width) // 2, hdr + r * th + 24 + (th - 28 - im.height) // 2))
        draw.text((c * tw + 6, hdr + r * th + 4), f"{imp.name[:30]} ({w}x{h})", fill=(255, 232, 120))
    canvas.save(proof, format="JPEG", quality=90)
    print(f"  [C004 PROOF SAVED] {proof} ({len(imgs)} images)")
    return proof


def run_build(only_codes: set[str] | None = None, render_blender: bool = True, rebuild_index: bool = True) -> None:
    t_all = time.time()
    sroot = get_series_root(SERIES_CODE)
    specs = [sp for sp in ZZZ_CHARACTER_SPECS if not only_codes or sp["code"] in only_codes]
    summary: list[dict[str, Any]] = []
    failures: list[tuple[str, str]] = []
    for sp in specs:
        # Remove any stale/renamed STLs before regenerating so Blender & manifest stay 100% clean
        stl_dir = sroot / f"{sp['code']}_{sp['slug']}_Accessories" / "05_Final_STL_Under500k"
        if stl_dir.exists():
            expected_stls = {f"MW103_{sp['code']}_{p['id']}_{p['slug']}_x{p['qty']}_mm.stl" for p in sp["parts"]}
            for old_stl in stl_dir.glob("*.stl"):
                if old_stl.name not in expected_stls:
                    print(f"  [CLEAN STALE STL] Removing renamed STL: {old_stl.name}", flush=True)
                    old_stl.unlink()
        try:
            man = run_series_character_build(
                SERIES_CODE,
                sp,
                render_blender=render_blender,
                write_listing=True,
                strict_qa=True,
                rebuild_series_index_after=False,
            )
            b3 = man.get("bambu_3mf_profile") or {}
            summary.append({
                "code": sp["code"],
                "name": sp["name"],
                "stls": man["total_unique_stls"],
                "pcs": man["total_printed_pieces"],
                "pla_g": man["total_full_costume_pla_g"],
                "plates": b3.get("plate_count", 0),
                "flagged": len(man.get("flagged_complex_for_manual_sculpt", [])),
                "qa": "PASS" if man.get("qa_audit", {}).get("passed") else "FAIL",
            })
        except Exception as exc:
            print(f"\n  [CHAR FAIL] {sp['code']} {sp['name']}: {exc}", flush=True)
            failures.append((sp["code"], str(exc)))

    if rebuild_index:
        idx_p = rebuild_series_index(SERIES_CODE)
        print(f"\n[SERIES INDEX REBUILT] {idx_p}")

    # Cross-character distinctness audit!
    dist = audit_series_distinctness(get_series_root(SERIES_CODE))
    print(
        f"[DISTINCTNESS AUDIT] passed={dist['passed']} | chars={dist['characters_scanned']} "
        f"| heroes={dist['heroes_scanned']} | duplicates={len(dist['duplicates'])}"
    )

    print(f"\n{'='*90}")
    print(f"MW_103 BUILD COMPLETE ({len(summary)} passed, {len(failures)} failed) in {time.time() - t_all:.1f}s")
    print(f"{'Code':6s} | {'Character':42s} | {'STLs':4s} | {'Pcs':4s} | {'PLA(g)':7s} | {'3MF':5s} | {'Flag':4s} | {'QA'}")
    print("-" * 90)
    for row in summary:
        print(
            f"{row['code']:6s} | {row['name'][:42]:42s} | {row['stls']:4d} | {row['pcs']:4d} | "
            f"{row['pla_g']:7.1f} | {row['plates']:2d}p   | {row['flagged']:4d} | {row['qa']}"
        )
    if failures:
        print("\nFAILURES:")
        for fc, fe in failures:
            print(f"  - {fc}: {fe}")
        raise RuntimeError(f"{len(failures)} character(s) failed QA: {[f[0] for f in failures]}")
    if not dist["passed"]:
        raise RuntimeError(f"DUPLICATE HEROES DETECTED: {json.dumps(dist['duplicates'], indent=2)}")


def main() -> None:
    parser = argparse.ArgumentParser(description="MW_103 Zenless Zone Zero Cosplay Accessories Builder")
    parser.add_argument("--pull-refs", action="store_true", help="Pull canonical references for C001-C014")
    parser.add_argument("--fix-c004-refs", action="store_true", help="Balance C004 with 4 Belle + 3 canonical Wise refs")
    parser.add_argument("--build", action="store_true", help="Build CAD, .3mf, Blender renders, listings, QA")
    parser.add_argument("--no-render", action="store_true", help="Skip Blender rendering (fast geometry QA pass)")
    parser.add_argument("--collage", action="store_true", help="Compose 1280px hero collage in %TEMP%")
    parser.add_argument("--only", type=str, default="", help="Comma-separated codes e.g. C001,C002")
    args = parser.parse_args()
    only = {c.strip().upper() for c in args.only.split(",") if c.strip()} if args.only else None

    if args.pull_refs:
        pull_refs(only_codes=only)
    if args.fix_c004_refs:
        supplement_c004_wise_refs()
    if args.build:
        run_build(only_codes=only, render_blender=not args.no_render, rebuild_index=True)
    if args.collage:
        build_heroes_collage(Path(tempfile.gettempdir()) / "mw103_heroes_collage.jpg")


if __name__ == "__main__":
    main()
