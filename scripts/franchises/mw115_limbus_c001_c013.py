#!/usr/bin/env python3
"""
MW_115 — Limbus Company Complete 13-Character Core Cast (`C001`–`C013`)
=======================================================================
Museum-Grade Zero-Tripo Procedural 3D Cosplay Accessory Kits (`@CosplayDad3D`)
Project Moon GREEN — Official LCB Base Uniforms Only (Zero Alternate Identity Skins)

Characters (12 LCB Sinners + Executive Manager Dante):
  - C001 Yi Sang (#01)    : Shattered-mirror "01" nameplate, crow-wing mirror cravat brooch, calligraphy scroll buckle
  - C002 Faust (#02)      : Alchemical-hex "02" nameplate, Mephistopheles flask filigree clasp, curved epaulet buckle
  - C003 Don Quixote (#03): Knight-shield "03" nameplate, curved Rocinante boot-wing pair, Fixer fan-club medallion
  - C004 Ryoshu (#04)     : Katana-tsuba "04" nameplate, Odachi tsuba shoulder sling clasp, spider-thread art buckle
  - C005 Meursault (#05)  : Iron-rivet "05" nameplate, curved armored N-Corp/LCB forearm gauntlet, twin-prong belt buckle
  - C006 Hong Lu (#06)    : Cloud-jade "06" nameplate, turquoise jade-eye tassel pendant, aristocratic hairpin/frog clasp
  - C007 Heathcliff (#07) : Barbed-chain "07" nameplate, "REVENGE" chained-bat belt buckle, curved punk collar clasp
  - C008 Ishmael (#08)    : Compass-rose "08" nameplate, curved Pequod harpoon & rope headband, astrolabe shield buckle
  - C009 Rodion (#09)     : Playing-card/coin "09" nameplate, battle-axe & ruble buckle, baroque fur-coat toggle clasps
  - C010 Dante (#10)      : Curved 12-flame Roman clockwork crown headpiece, Manager "10" gear crest, curved shoulder yoke clasp
  - C011 Sinclair (#11)   : Twin-world split-diamond "11" nameplate, halberd-crescent brooch, curved school-coat buckle
  - C012 Outis (#12)      : Military-chevron "12" nameplate, Smoke-War olive pocket watch fob, curved officer medal rack
  - C013 Gregor (#13)     : G-Corp dog-tag "13" nameplate, Golden-Apple cracked-medal brooch, veteran double-bar buckle

Run:
  python scripts/mw115_limbus_c001_c013.py
  python scripts/mw115_limbus_c001_c013.py --pull-refs-only
  python scripts/mw115_limbus_c001_c013.py --only C001 C010
  python scripts/mw115_limbus_c001_c013.py --skip-refs --only C001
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

SCRIPT_DIR = Path(__file__).resolve().parent
for _p in (SCRIPT_DIR, SCRIPT_DIR.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from cosplay_halo_and_laurel_primitives import (
    _beveled_bar_2d,
    _beveled_polygon_prism,
    _ensure_ccw,
    _faceted_radial_spike,
    _make_clean_underside_bridge,
    _offset_polygon_inward,
    _subdivide_polygon,
    build_halo_ring_element,
    build_laurel_leaf_blade,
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
    make_dog_tag_or_keychain_fob,
    make_pocket_watch_or_clock_dial,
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

SERIES_CODE = "MW_115"


# ===========================================================================
# 0. Canonical Reference Queries (`C001`–`C013`, Strictly LCB Base Uniforms!)
# ===========================================================================
def get_mw115_ref_queries() -> list[CharacterRefQuery]:
    """Official Project Moon LCB Base Sinner & Dante canonical references (zero alt-Identities)."""
    return [
        CharacterRefQuery(
            code="C001",
            slug="Yi_Sang",
            name="Yi Sang (Sinner #01 - LCB Base)",
            search_terms=["yi sang"],
            wiki_titles=["File:LCB_Sinner_Yi_Sang_Full.png"],
            direct_urls=[
                ("lcb_full", "https://limbuscompany.wiki.gg/images/LCB_Sinner_Yi_Sang_Full.png"),
                ("lcb_standing", "https://limbuscompany.wiki.gg/images/Yi_Sang_StandingSprite.png"),
                ("lcb_card", "https://limbuscompany.wiki.gg/images/LCB_Sinner_Yi_Sang.png"),
            ],
        ),
        CharacterRefQuery(
            code="C002",
            slug="Faust",
            name="Faust (Sinner #02 - LCB Base)",
            search_terms=["faust"],
            wiki_titles=["File:LCB_Sinner_Faust_Full.png"],
            direct_urls=[
                ("lcb_full", "https://limbuscompany.wiki.gg/images/LCB_Sinner_Faust_Full.png"),
                ("lcb_standing", "https://limbuscompany.wiki.gg/images/Faust_StandingSprite.png"),
                ("lcb_card", "https://limbuscompany.wiki.gg/images/LCB_Sinner_Faust.png"),
            ],
        ),
        CharacterRefQuery(
            code="C003",
            slug="Don_Quixote",
            name="Don Quixote (Sinner #03 - LCB Base)",
            search_terms=["don quixote"],
            wiki_titles=["File:LCB_Sinner_Don_Quixote_Full.png"],
            direct_urls=[
                ("lcb_full", "https://limbuscompany.wiki.gg/images/LCB_Sinner_Don_Quixote_Full.png"),
                ("lcb_standing", "https://limbuscompany.wiki.gg/images/Don_Quixote_StandingSprite.png"),
                ("lcb_card", "https://limbuscompany.wiki.gg/images/LCB_Sinner_Don_Quixote.png"),
            ],
        ),
        CharacterRefQuery(
            code="C004",
            slug="Ryoshu",
            name="Ryoshu (Sinner #04 - LCB Base)",
            search_terms=["ryoshu"],
            wiki_titles=["File:LCB_Sinner_Ryōshū_Full.png"],
            direct_urls=[
                ("lcb_full", "https://limbuscompany.wiki.gg/images/LCB_Sinner_Ry%C5%8Dsh%C5%AB_Full.png"),
                ("lcb_standing", "https://limbuscompany.wiki.gg/images/Ryoshu_StandingSprite.png"),
                ("lcb_card", "https://limbuscompany.wiki.gg/images/LCB_Sinner_Ry%C5%8Dsh%C5%AB.png"),
            ],
        ),
        CharacterRefQuery(
            code="C005",
            slug="Meursault",
            name="Meursault (Sinner #05 - LCB Base)",
            search_terms=["meursault"],
            wiki_titles=["File:LCB_Sinner_Meursault_Full.png"],
            direct_urls=[
                ("lcb_full", "https://limbuscompany.wiki.gg/images/LCB_Sinner_Meursault_Full.png"),
                ("lcb_standing", "https://limbuscompany.wiki.gg/images/Meursault_StandingSprite.png"),
                ("lcb_card", "https://limbuscompany.wiki.gg/images/LCB_Sinner_Meursault.png"),
            ],
        ),
        CharacterRefQuery(
            code="C006",
            slug="Hong_Lu",
            name="Hong Lu (Sinner #06 - LCB Base)",
            search_terms=["hong lu"],
            wiki_titles=["File:LCB_Sinner_Hong_Lu_Full.png"],
            direct_urls=[
                ("lcb_full", "https://limbuscompany.wiki.gg/images/LCB_Sinner_Hong_Lu_Full.png"),
                ("lcb_standing", "https://limbuscompany.wiki.gg/images/Hong_Lu_StandingSprite.png"),
                ("lcb_card", "https://limbuscompany.wiki.gg/images/LCB_Sinner_Hong_Lu.png"),
            ],
        ),
        CharacterRefQuery(
            code="C007",
            slug="Heathcliff",
            name="Heathcliff (Sinner #07 - LCB Base)",
            search_terms=["heathcliff"],
            wiki_titles=["File:LCB_Sinner_Heathcliff_Full.png"],
            direct_urls=[
                ("lcb_full", "https://limbuscompany.wiki.gg/images/LCB_Sinner_Heathcliff_Full.png"),
                ("lcb_standing", "https://limbuscompany.wiki.gg/images/Heathcliff_StandingSprite.png"),
                ("lcb_card", "https://limbuscompany.wiki.gg/images/LCB_Sinner_Heathcliff.png"),
            ],
        ),
        CharacterRefQuery(
            code="C008",
            slug="Ishmael",
            name="Ishmael (Sinner #08 - LCB Base)",
            search_terms=["ishmael"],
            wiki_titles=["File:LCB_Sinner_Ishmael_Full.png"],
            direct_urls=[
                ("lcb_full", "https://limbuscompany.wiki.gg/images/LCB_Sinner_Ishmael_Full.png"),
                ("lcb_standing", "https://limbuscompany.wiki.gg/images/Ishmael_StandingSprite.png"),
                ("lcb_card", "https://limbuscompany.wiki.gg/images/LCB_Sinner_Ishmael.png"),
            ],
        ),
        CharacterRefQuery(
            code="C009",
            slug="Rodion",
            name="Rodion (Sinner #09 - LCB Base)",
            search_terms=["rodion"],
            wiki_titles=["File:LCB_Sinner_Rodion_Full.png"],
            direct_urls=[
                ("lcb_full", "https://limbuscompany.wiki.gg/images/LCB_Sinner_Rodion_Full.png"),
                ("lcb_standing", "https://limbuscompany.wiki.gg/images/Rodion_StandingSprite.png"),
                ("lcb_card", "https://limbuscompany.wiki.gg/images/LCB_Sinner_Rodion.png"),
            ],
        ),
        CharacterRefQuery(
            code="C010",
            slug="Dante",
            name="Dante (Executive Manager #10 - LCB Base)",
            search_terms=["dante"],
            wiki_titles=["File:Dante_StandingSprite.png"],
            direct_urls=[
                ("dante_standing", "https://limbuscompany.wiki.gg/images/Dante_StandingSprite.png"),
                ("dante_standing_old", "https://limbuscompany.wiki.gg/images/Dante_StandingSprite_Old.png"),
            ],
        ),
        CharacterRefQuery(
            code="C011",
            slug="Sinclair",
            name="Sinclair (Sinner #11 - LCB Base)",
            search_terms=["sinclair"],
            wiki_titles=["File:LCB_Sinner_Sinclair_Full.png"],
            direct_urls=[
                ("lcb_full", "https://limbuscompany.wiki.gg/images/LCB_Sinner_Sinclair_Full.png"),
                ("lcb_standing", "https://limbuscompany.wiki.gg/images/Sinclair_StandingSprite.png"),
                ("lcb_card", "https://limbuscompany.wiki.gg/images/LCB_Sinner_Sinclair.png"),
            ],
        ),
        CharacterRefQuery(
            code="C012",
            slug="Outis",
            name="Outis (Sinner #12 - LCB Base)",
            search_terms=["outis"],
            wiki_titles=["File:LCB_Sinner_Outis_Full.png"],
            direct_urls=[
                ("lcb_full", "https://limbuscompany.wiki.gg/images/LCB_Sinner_Outis_Full.png"),
                ("lcb_standing", "https://limbuscompany.wiki.gg/images/Outis_StandingSprite.png"),
                ("lcb_card", "https://limbuscompany.wiki.gg/images/LCB_Sinner_Outis.png"),
            ],
        ),
        CharacterRefQuery(
            code="C013",
            slug="Gregor",
            name="Gregor (Sinner #13 - LCB Base)",
            search_terms=["gregor"],
            wiki_titles=["File:LCB_Sinner_Gregor_Full.png"],
            direct_urls=[
                ("lcb_full", "https://limbuscompany.wiki.gg/images/LCB_Sinner_Gregor_Full.png"),
                ("lcb_standing", "https://limbuscompany.wiki.gg/images/Gregor_StandingSprite.png"),
                ("lcb_card", "https://limbuscompany.wiki.gg/images/LCB_Sinner_Gregor.png"),
            ],
        ),
    ]


# ===========================================================================
# 1. Core Sculpting, Typography & Mount Helpers (Zero Flat-Subdivision Padding!)
# ===========================================================================
def _ground(m: mf.Manifold, center_xy: bool = True) -> mf.Manifold:
    bb = m.bounding_box()
    tx = -0.5 * (bb[0] + bb[3]) if center_xy else 0.0
    ty = -0.5 * (bb[1] + bb[4]) if center_xy else 0.0
    return m.translate([tx, ty, -bb[2]])


def _extruded_text(
    txt: str,
    font_size: float,
    height: float,
    *,
    cx: float = 0.0,
    cy: float = 0.0,
    z0: float = 0.0,
    max_w: float | None = None,
    max_h: float | None = None,
    rot_deg: float = 0.0,
    tol: float = 0.03,
    ang_tol: float = 0.11,
) -> mf.Manifold:
    """Crisp bold `build123d.Text` extruded solid, centered and bounded accurately."""
    shape = bd.extrude(
        bd.Text(txt, font_size=font_size, font_style=bd.FontStyle.BOLD, align=(bd.Align.CENTER, bd.Align.CENTER)),
        height,
    )
    m = build123d_to_manifold(shape, tolerance=tol, angular_tolerance=ang_tol, name=f"txt_{txt}")
    bb = m.bounding_box()
    tw = max(bb[3] - bb[0], 1e-4)
    th = max(bb[4] - bb[1], 1e-4)
    m = m.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])
    sx = min(1.0, max_w / tw) if max_w else 1.0
    sy = min(1.0, max_h / th) if max_h else 1.0
    sc = min(sx, sy)
    if sc < 1.0:
        m = m.scale([sc, sc, 1.0])
    if abs(rot_deg) > 1e-4:
        m = m.rotate([0.0, 0.0, rot_deg])
    return m.translate([cx, cy, z0])


def _sculpted_arc(
    cx: float,
    cy: float,
    r_mid: float,
    hw0: float,
    hw1: float,
    deg0: float,
    deg1: float,
    z_foot: float = 1.6,
    z_peak: float = 6.2,
    *,
    fluted: bool = False,
    n_s: int = 44,
    n_u: int = 22,
    z_base: float = 0.0,
    sharpness: float = 0.52,
    name: str = "arc_ribbon",
) -> mf.Manifold:
    """C^2 cubic-spline sculpted curved keel or concave-fluted arc ribbon."""
    angs = np.linspace(math.radians(deg0), math.radians(deg1), 9)
    ts = np.linspace(0.0, 1.0, 9)
    L_pts, R_pts = [], []
    for a, t in zip(angs, ts):
        hw = hw0 * (1.0 - t) + hw1 * t
        ca, sa = math.cos(a), math.sin(a)
        L_pts.append([cx + (r_mid - hw) * ca, cy + (r_mid - hw) * sa])
        R_pts.append([cx + (r_mid + hw) * ca, cy + (r_mid + hw) * sa])
    prof = (
        prof_concave_fluted_band(z_foot=z_foot, z_rim_in=z_peak, z_rim_out=z_peak + 0.25, z_floor=0.68 * z_peak)
        if fluted
        else prof_baroque_keel(z_foot=z_foot, z_peak_fn=z_peak, sharpness=sharpness)
    )
    return clip_flat_back_mm(
        build_sculpted_ribbon_mm(L_pts, R_pts, prof, n_s=n_s, n_u=n_u, z_base=z_base - 0.8, min_tip_w_mm=1.1, name=name)
    )


def _sculpted_rope_ring(
    cx: float,
    cy: float,
    r_mid: float,
    half_w: float = 3.2,
    n_twists: int = 18,
    z_foot: float = 2.0,
    z_peak: float = 6.8,
    n_seg: int = 96,
    n_u: int = 20,
    name: str = "rope_ring",
) -> mf.Manifold:
    """Seamless C^2 twisted braided rope ring with genuine 3D helical ridge modulation."""
    ang = np.linspace(0.0, 2.0 * math.pi, n_seg, endpoint=False)
    w_mod = half_w * (1.0 + 0.14 * np.sin(n_twists * ang))
    in_pts = np.column_stack([cx + (r_mid - w_mod) * np.cos(ang), cy + (r_mid - w_mod) * np.sin(ang)])
    out_pts = np.column_stack([cx + (r_mid + w_mod) * np.cos(ang), cy + (r_mid + w_mod) * np.sin(ang)])

    def _rope_prof(s: float, u: np.ndarray, w_mm: float) -> np.ndarray:
        phase = 2.0 * math.pi * n_twists * s + 2.6 * (u - 0.5)
        twist = 0.55 + 0.45 * np.cos(phase)
        d = np.abs(2.0 * u - 1.0)
        arch = np.power(np.maximum(0.0, 1.0 - d * d), 0.62)
        return z_foot + (z_peak - z_foot) * arch * (0.76 + 0.24 * twist)

    return clip_flat_back_mm(
        build_closed_ring_ribbon_mm(in_pts, out_pts, _rope_prof, n_u=n_u, z_base=-0.8, name=name)
    )


def _sculpted_oval_ring(
    cx: float,
    cy: float,
    rx_mid: float,
    ry_mid: float,
    half_w: float = 2.8,
    z_foot: float = 1.6,
    z_peak: float = 6.4,
    rot_deg: float = 0.0,
    n_seg: int = 64,
    n_u: int = 20,
    fluted: bool = False,
    name: str = "oval_ring",
) -> mf.Manifold:
    """Seamless sculpted oval/chain-link ring ribbon."""
    ang = np.linspace(0.0, 2.0 * math.pi, n_seg, endpoint=False)
    ca, sa = np.cos(ang), np.sin(ang)
    in_pts = np.column_stack([(rx_mid - half_w) * ca, (ry_mid - half_w) * sa])
    out_pts = np.column_stack([(rx_mid + half_w) * ca, (ry_mid + half_w) * sa])
    prof = (
        prof_concave_fluted_band(z_foot=z_foot, z_rim_in=z_peak, z_rim_out=z_peak + 0.2, z_floor=0.68 * z_peak)
        if fluted
        else prof_baroque_keel(z_foot=z_foot, z_peak_fn=z_peak, sharpness=0.42)
    )
    m = clip_flat_back_mm(build_closed_ring_ribbon_mm(in_pts, out_pts, prof, n_u=n_u, z_base=-0.8, name=name))
    if abs(rot_deg) > 1e-4:
        m = m.rotate([0.0, 0.0, rot_deg])
    return m.translate([cx, cy, 0.0])


def _beveled_recessed_plaque(
    outer_ccw: np.ndarray,
    z_thick: float = 6.2,
    rim_w: float = 4.6,
    recess_d: float = 1.8,
    bevel: float = 1.2,
    name: str = "plaque",
) -> tuple[mf.Manifold, float]:
    """Build a crisp double-beveled outer plaque with a sunken paint/numeral enamel bay."""
    outer = _ensure_ccw(outer_ccw)
    z_floor = max(3.3, z_thick - recess_d)
    base = _beveled_poly(outer, z_thick=z_thick, bevel=bevel, bot_bevel=0.35, name=f"{name}_base")
    inner_bot = _offset_polygon_inward(outer, rim_w)
    inner_top = _offset_polygon_inward(outer, max(1.4, rim_w - 1.0))
    c = outer.mean(axis=0)
    cut = make_prism_from_rings(
        rings_xy=[inner_bot, inner_top, inner_top],
        rings_z=[z_floor, z_thick + 0.1, z_thick + 3.0],
        close_bot_pt=[float(c[0]), float(c[1]), z_floor],
        close_top_pt=[float(c[0]), float(c[1]), z_thick + 3.0],
        name=f"{name}_bay",
    )
    return base - cut, z_floor


def _apply_brooch_and_magnet(
    body: mf.Manifold,
    w_mm: float,
    z_floor: float,
    *,
    cx: float = 0.0,
    cy: float = 0.0,
    mag_dia: float = 8.2,
    pin_axis: str = "x",
) -> mf.Manifold:
    """Apply safe Z=0 recessed brooch bar-pin bay + flush Ø8x2/Ø6x2 magnet pocket."""
    max_d = min(2.0, z_floor - 1.25)
    pin_len = min(30.0, max(20.0, 0.56 * w_mm))
    ang = 0.0 if pin_axis == "x" else 90.0
    if pin_len >= 18.0:
        body = apply_brooch_pin_channel(body, cx=cx, cy=cy, length=pin_len, width=5.4, depth=min(1.65, max_d), angle_deg=ang)
    body = apply_magnet_pocket(body, cx=cx, cy=cy, dia=mag_dia, depth=min(1.95, max_d))
    return body


def _make_fluted_scroll_wing(
    x0: float,
    y0: float,
    length: float,
    width: float,
    curl_deg: float,
    z_foot: float = 1.6,
    z_peak: float = 6.6,
    n_s: int = 40,
    n_u: int = 20,
    name: str = "scroll",
) -> mf.Manifold:
    """C^2 sculpted tapered baroque scroll / feather / plume ribbon rooted at (x0, y0) pointing along +X."""
    ts = np.linspace(0.0, 1.0, 8)
    L_pts, R_pts = [], []
    for t in ts:
        x = x0 + length * t
        y = y0 + (length * 0.24) * math.sin(t * math.pi * 0.85) * (curl_deg / 35.0)
        hw = 0.5 * width * (0.45 + 0.55 * math.sin(min(t * 1.12, 1.0) * math.pi * 0.78)) * (1.0 - 0.78 * (t ** 1.7)) + 0.65
        L_pts.append([x, y - hw])
        R_pts.append([x, y + hw])
    return clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            L_pts, R_pts,
            prof_acanthus_blade(z_foot_L=z_foot, z_foot_R=z_foot, z_peak_fn=lambda s: z_peak * (1.0 - 0.34 * (s ** 1.4)), ridge_u=0.46),
            n_s=n_s, n_u=n_u, z_base=-0.8, min_tip_w_mm=1.1, name=name,
        )
    )


def _sculpted_belt_buckle_base(
    w_mm: float,
    h_mm: float,
    z_thick: float = 8.4,
    slot_w: float = 5.4,
    slot_h: float = 38.0,
    corner_chamfer: float = 7.0,
    slot_x_frac: float = 0.38,
) -> mf.Manifold:
    """Heavy chamfered garrison/cosplay belt buckle body with twin beveled webbing slots."""
    hw, hh = 0.5 * w_mm, 0.5 * h_mm
    c = corner_chamfer
    pts = [
        (-hw + c, -hh), (hw - c, -hh), (hw, -hh + c), (hw, hh - c),
        (hw - c, hh), (-hw + c, hh), (-hw, hh - c), (-hw, -hh + c),
    ]
    with bd.BuildPart() as bp:
        with bd.BuildSketch():
            bd.Polygon(*pts, align=None)
        bd.extrude(amount=z_thick)
        try:
            bd.chamfer(bp.edges().filter_by(lambda e: abs(e.center().Z - z_thick) < 0.05), length=1.35)
            bd.chamfer(bp.edges().filter_by(lambda e: abs(e.center().Z) < 0.05), length=0.45)
        except Exception:
            pass
    body = build123d_to_manifold(bp, tolerance=0.04, angular_tolerance=0.12, name="buckle_base")
    sx = slot_x_frac * w_mm
    sh = min(slot_h, h_mm - 11.5)
    sL = _beveled_slot_cutter(slot_w, sh, 0.0, z_thick, flare=0.85, cx=-sx, cy=0.0)
    sR = _beveled_slot_cutter(slot_w, sh, 0.0, z_thick, flare=0.85, cx=sx, cy=0.0)
    return body - (sL + sR)


# ===========================================================================
# 2. Shared Standard LCB Corporate Hardware (`shared_utility=True`)
# ===========================================================================
_SHARED_CACHE: dict[str, mf.Manifold] = {}


def build_lcb_standard_coat_button() -> mf.Manifold:
    """Shared LCB Corporate Standard Ø22mm Gold-Gear Coat Button (flush rear stitch tunnel)."""
    if "lcb_btn" in _SHARED_CACHE:
        return _SHARED_CACHE["lcb_btn"]
    R = 11.0
    Z = 5.2
    z_well = 3.8
    prof = np.array([
        [0.0, 0.0], [R - 0.4, 0.0], [R, 0.45], [R, Z - 1.2],
        [R - 1.0, Z], [0.76 * R, Z], [0.70 * R, z_well], [0.0, z_well],
    ], dtype=np.float64)
    body = mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(prof)]), circular_segments=48)
    g_poly = _gear_polygon(10, 4.4, 6.2, tooth_frac=0.46)
    gear = _beveled_poly(g_poly, z_thick=1.6, bevel=0.35, z_base=z_well - 0.3, bot_bevel=0.0, name="lcb_btn_gear")
    hub = make_domed_bead_mm(0.0, 0.0, 2.5, 2.5, z_base=z_well - 0.3, z_foot=Z - 0.2, z_peak=Z + 0.75, n_ang=24, n_rad=7)
    btn = clip_flat_back(body + gear + hub, z_min=0.0)
    btn = apply_recessed_stitch_tunnel(
        btn, cx=0.0, cy=0.0, bar_width=3.0, bar_thick=1.15, tunnel_w=2.2, tunnel_h=1.25, pocket_len=2.2, axis="x"
    )
    out = _ground(btn)
    _SHARED_CACHE["lcb_btn"] = out
    return out


def build_lcb_standard_id_card_holder() -> mf.Manifold:
    """Shared LCB Corporate Employee Vertical CR80 Lanyard ID Card Holder (`LCB` header relief)."""
    if "lcb_id" in _SHARED_CACHE:
        return _SHARED_CACHE["lcb_id"]
    base = make_tactical_id_card_holder(card_w_mm=54.0, card_h_mm=86.0, orientation="vertical", bevel_style="hex_tech")
    bb = base.bounding_box()
    z_top = bb[5]
    # Add crisp embossed "LCB" corporate bar along bottom frame rim
    y_bot_bar = bb[1] + 3.2
    lbl = _extruded_text("LCB", font_size=4.2, height=1.2, cx=0.0, cy=bb[4] - 11.2, z0=z_top - 0.9, max_w=16.0)
    # Small twin corner accent beads on top header
    bL = make_domed_bead_mm(-20.0, bb[4] - 6.0, 1.8, 1.8, z_base=z_top - 2.0, z_foot=z_top - 0.5, z_peak=z_top + 0.55, n_ang=18, n_rad=6)
    out = _ground(clip_flat_back(base + lbl + mirror_x_union(bL), z_min=0.0))
    _SHARED_CACHE["lcb_id"] = out
    return out


def build_shared_collar_pinch_clip() -> mf.Manifold:
    """Shared MW_100-spec Click-In Collar Pinch Clip (100% infill, flat on side, zero supports)."""
    if "collar_clip" in _SHARED_CACHE:
        return _SHARED_CACHE["collar_clip"]
    out = _ground(build_click_in_collar_pinch_clip())
    _SHARED_CACHE["collar_clip"] = out
    return out


# ===========================================================================
# 3. C001 — YI SANG (Sinner #01 — Shattered Mirror & Crow Wing Motif)
# ===========================================================================
def c001_h01_mirror_nameplate() -> mf.Manifold:
    """Numbered '01' shattered-mirror-bezel LCB lapel nameplate with dramatic diagonal shard spikes."""
    outer = np.array([
        [-36.0, -18.0], [-22.0, -25.0], [16.0, -20.0], [39.0, -14.0],
        [31.0, 10.0], [23.0, 25.5], [-18.0, 20.5], [-40.0, 13.0],
    ], dtype=np.float64)
    plaque, z_fl = _beveled_recessed_plaque(outer, z_thick=6.4, rim_w=5.2, recess_d=1.8, bevel=1.3, name="ys_h01")
    num = _extruded_text("01", font_size=22.0, height=3.5, cx=0.0, cy=0.0, z0=z_fl - 0.35, max_w=38.0, max_h=24.0)
    # Sculpted C^2 crow-feather/mirror shard frame arcs hugging top-left & bottom-right bezels
    arc_top = _sculpted_arc(-4.0, -6.0, 27.5, 2.8, 1.4, 52.0, 148.0, z_foot=2.0, z_peak=7.6, n_s=48, n_u=22, name="ys_arc1")
    arc_bot = _sculpted_arc(4.0, 6.0, 27.5, 2.8, 1.4, 232.0, 328.0, z_foot=2.0, z_peak=7.6, n_s=48, n_u=22, name="ys_arc2")
    # Dramatic faceted shattered mirror shards jutting from opposite diagonal corners!
    sh1 = make_faceted_diamond_gem_mm(-34.0, 15.0, 6.0, 13.5, z_base=0.0, z_girdle=5.2, z_apex=8.4, rot_deg=34.0)
    sh2 = make_faceted_diamond_gem_mm(34.0, -15.0, 5.6, 13.0, z_base=0.0, z_girdle=5.2, z_apex=8.4, rot_deg=34.0)
    sh3 = make_faceted_diamond_gem_mm(22.0, 21.0, 4.4, 9.5, z_base=0.0, z_girdle=4.8, z_apex=7.8, rot_deg=-26.0)
    # Corner micro-beads
    beads = union_all([
        make_domed_bead_mm(px, py, 2.1, 2.1, z_base=2.0, z_foot=5.8, z_peak=7.4, n_ang=24, n_rad=8)
        for px, py in [(-22.0, -17.5), (18.5, 16.5), (-14.0, 15.5), (14.0, -15.5)]
    ])
    full = clip_flat_back(union_all([plaque, num, arc_top, arc_bot, sh1, sh2, sh3, beads]), z_min=0.0)
    full = _apply_brooch_and_magnet(full, 64.0, z_fl)
    return _ground(full)


def c001_h02_crow_wing_cravat_brooch() -> mf.Manifold:
    """Sculpted faceted mirror-shard crow-wing cravat brooch."""
    parts: list[mf.Manifold] = []
    # Layered 3-tier C^2 sculpted crow-wing feathers fanning right (mirrored cleanly L/R!)
    wings_r = []
    wing_specs = [
        (4.0, 4.0, 32.0, 12.0, 26.0, 7.6),
        (4.0, -2.0, 29.0, 10.8, 8.0, 7.0),
        (3.0, -8.5, 22.0, 9.2, -16.0, 6.4),
    ]
    for (x0, y0, ln, wd, ang, zp) in wing_specs:
        w = _make_fluted_scroll_wing(x0, y0, ln, wd, curl_deg=ang, z_foot=1.8, z_peak=zp, n_s=44, n_u=22, name="ys_wing")
        wings_r.append(w)
    parts.append(mirror_x_union(union_all(wings_r)))
    # Central mirror-shard kite diamond bezel + razor-faceted mirror crystal!
    bez = make_beveled_diamond_bezel_mm(0.0, 2.0, 14.5, 21.5, 10.6, 16.2, 6.8, 10.8, z_base=0.0, z_skirt=2.4, z_ridge=8.2, z_groove=4.6)
    gem = make_faceted_diamond_gem_mm(0.0, 2.0, 6.4, 10.4, z_base=3.0, z_girdle=6.2, z_apex=9.8)
    # Flanking secondary faceted mirror splinters + lower drop eyelet
    spl_r = make_faceted_diamond_gem_mm(12.0, 14.0, 3.8, 7.8, z_base=0.0, z_girdle=4.6, z_apex=7.4, rot_deg=-34.0)
    tail = make_orthogonal_4pt_star_mm(0.0, -18.5, 6.5, 10.0, 12.0, 2.6, 2.8, z_base=0.0, z_skirt=2.2, z_valley=4.8, z_apex=7.6)
    eye = make_jump_ring_eyelet(0.0, -29.0, outer_r=4.2, hole_r=1.9, z_base=0.0, z_top=3.8, bevel=0.65, n_seg=36)
    pearls = mirror_x_union(make_domed_bead_mm(13.0, -1.0, 2.6, 2.6, z_base=1.0, z_foot=4.8, z_peak=7.2, n_ang=24, n_rad=8))
    parts.extend([bez, gem, mirror_x_union(spl_r), tail, eye, pearls])
    # Solid rear backing bridge connecting wings cleanly for brooch mount
    back = _chamfered_box(36.0, 20.0, 4.4, bevel=0.8, cx=0.0, cy=0.0, z0=0.0)
    full = clip_flat_back(union_all([back] + parts), z_min=0.0)
    full = _apply_brooch_and_magnet(full, 56.0, 4.4)
    return _ground(full)


def c001_h03_calligraphy_scroll_buckle() -> mf.Manifold:
    """Sleek League-of-Nine calligraphy-scroll belt buckle with wide turned scroll rollers & brush flourish."""
    base = _sculpted_belt_buckle_base(96.0, 48.0, z_thick=8.2, slot_w=5.2, slot_h=34.0, corner_chamfer=3.5, slot_x_frac=0.40)
    # Sculpted turned scroll end-rollers framing left and right edges (+X/-X) extending past frame
    roller_r = (
        mf.Manifold.cylinder(60.0, 5.2, 5.2, circular_segments=32)
        .rotate([90.0, 0.0, 0.0])
        .translate([47.5, 30.0, 4.6])
    )
    cap_top = make_domed_bead_mm(47.5, 30.5, 5.8, 4.6, z_base=0.0, z_foot=4.6, z_peak=9.6, n_ang=26, n_rad=9)
    cap_bot = make_domed_bead_mm(47.5, -30.5, 5.8, 4.6, z_base=0.0, z_foot=4.6, z_peak=9.6, n_ang=26, n_rad=9)
    # Recessed calligraphy ink-stone field in center
    bay_cut = _chamfered_box(54.0, 32.0, 3.0, bevel=0.7, cx=0.0, cy=0.0, z0=6.2)
    # Sweeping C^2 ink-brush calligraphic S-stroke + mirror-diamond seal inside center bay!
    s_L = [(-20.0, -9.5), (-7.0, -8.0), (0.0, 0.0), (9.0, 8.5), (20.5, 10.0)]
    s_R = [(-19.0, -12.5), (-5.0, -11.5), (2.8, -1.5), (11.5, 5.5), (21.5, 8.0)]
    brush = clip_flat_back_mm(
        build_sculpted_ribbon_mm(s_L, s_R, prof_baroque_keel(z_foot=5.8, z_peak_fn=9.4, sharpness=0.62), n_s=56, n_u=22, z_base=4.5, name="ys_brush")
    )
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 11.5, 13.5, 13.5, 3.4, 3.4, z_base=4.5, z_skirt=6.6, z_valley=8.0, z_apex=10.6)
    # Border scroll bands top & bottom
    rim_t = _sculpted_arc(0.0, -48.0, 66.0, 2.5, 2.5, 68.0, 112.0, z_foot=6.2, z_peak=9.0, fluted=True, n_s=44, n_u=20, name="ys_b_top")
    rim_b = rim_t.mirror([0.0, 1.0, 0.0])
    full = clip_flat_back(((base - bay_cut) + mirror_x_union(roller_r + cap_top + cap_bot) + brush + star + rim_t + rim_b), z_min=0.0)
    return _ground(full)


def c001_p01_mirror_collar_tips() -> mf.Manifold:
    """Yi Sang faceted mirror-shard collar tips (click-in pinch clip slot)."""
    tri = np.array([[0.0, -14.0], [16.5, 13.5], [-16.5, 13.5]], dtype=np.float64)
    body = _beveled_poly(tri, z_thick=4.8, bevel=1.1, bot_bevel=0.3, center_peak_add=0.6, name="ys_col")
    gem = make_faceted_diamond_gem_mm(0.0, 2.5, 4.6, 7.6, z_base=2.2, z_girdle=4.6, z_apex=6.6)
    bead = make_domed_bead_mm(0.0, -7.2, 2.0, 2.0, z_base=2.0, z_foot=4.5, z_peak=5.9, n_ang=20, n_rad=7)
    full = clip_flat_back(body + gem + bead, z_min=0.0)
    full = apply_click_in_clip_slot(full, cx=0.0, cy=2.5, tang_w=5.8, tang_h=2.15, slot_depth_y=11.0, z_floor=1.15, open_dir="+y")
    return _ground(full)


# ===========================================================================
# 4. C002 — FAUST (Sinner #02 — Alchemical Hex & Mephistopheles Flask Motif)
# ===========================================================================
def c002_h01_alchemical_hex_nameplate() -> mf.Manifold:
    """Numbered '02' alchemical-hex LCB lapel nameplate with flanking orbital alchemical rings."""
    ang6 = np.linspace(0.0, 2.0 * math.pi, 6, endpoint=False)
    outer = np.column_stack([32.0 * np.cos(ang6), 27.5 * np.sin(ang6)])
    plaque, z_fl = _beveled_recessed_plaque(outer, z_thick=6.4, rim_w=5.0, recess_d=1.8, bevel=1.25, name="fst_h01")
    num = _extruded_text("02", font_size=21.0, height=3.5, cx=0.0, cy=0.0, z0=z_fl - 0.35, max_w=34.0, max_h=22.0)
    # Horizontal orbital C^2 concave-fluted alchemical rings projecting cleanly left & right!
    ring_c = _sculpted_oval_ring(0.0, 0.0, 26.5, 23.0, half_w=2.4, z_foot=2.2, z_peak=7.4, n_seg=72, n_u=22, fluted=True, name="fst_ring")
    ear_r = _sculpted_oval_ring(33.5, 0.0, 10.5, 10.5, half_w=2.4, z_foot=1.8, z_peak=7.0, n_seg=48, n_u=18, name="fst_ear_r")
    ear_gem = make_faceted_diamond_gem_mm(33.5, 0.0, 4.5, 6.2, z_base=0.0, z_girdle=4.6, z_apex=7.8)
    # 6 domed alchemical pearls at hex vertices
    pearls = union_all([
        make_domed_bead_mm(29.0 * math.cos(a), 24.5 * math.sin(a), 2.7, 2.7, z_base=1.0, z_foot=5.8, z_peak=8.2, n_ang=24, n_rad=9)
        for a in ang6
    ])
    full = clip_flat_back(union_all([plaque, num, ring_c, mirror_x_union(ear_r + ear_gem), pearls]), z_min=0.0)
    full = _apply_brooch_and_magnet(full, 54.0, z_fl)
    return _ground(full)


def c002_h02_mephistopheles_flask_clasp() -> mf.Manifold:
    """Sculpted Mephistopheles homunculus-flask filigree collar clasp."""
    # Solid sculpted round-bottomed alchemical flask silhouette
    flask_belly = make_domed_bead_mm(0.0, -8.5, 19.5, 19.5, z_base=0.0, z_foot=3.2, z_peak=9.2, n_ang=48, n_rad=14, name="fst_belly")
    neck = _chamfered_box(13.5, 25.0, 6.2, bevel=1.3, cx=0.0, cy=16.5, z0=0.0)
    lip = _chamfered_box(20.5, 6.5, 7.4, bevel=1.4, cx=0.0, cy=28.5, z0=0.0)
    stopper = make_faceted_diamond_gem_mm(0.0, 35.5, 6.2, 8.0, z_base=0.0, z_girdle=4.8, z_apex=8.6)
    # Recessed alchemical containment ring cradling the belly + faceted homunculus crystal star inside!
    ring = _sculpted_oval_ring(0.0, -8.5, 21.5, 21.5, half_w=2.8, z_foot=1.8, z_peak=7.6, n_seg=72, n_u=22, fluted=True, name="fst_fl_ring")
    star = make_radial_star_mm(0.0, -8.5, 6, 12.5, 8.5, 4.6, z_base=4.0, z_skirt=7.4, z_valley=8.4, z_apex=10.8, name="fst_hom_star")
    # Sweeping C^2 baroque filigree tendrils embracing both sides of the flask
    t1_L = [(14.0, -24.0), (26.0, -14.0), (28.5, 2.0), (22.0, 17.0), (11.0, 24.5)]
    t1_R = [(10.5, -20.5), (21.5, -12.0), (24.0, 2.0), (17.5, 15.0), (8.5, 21.5)]
    tendril_r = clip_flat_back_mm(
        build_sculpted_ribbon_mm(t1_L, t1_R, prof_baroque_keel(z_foot=1.8, z_peak_fn=7.2, sharpness=0.58), n_s=52, n_u=22, z_base=-0.8, name="fst_tend")
    )
    beads_r = union_all([
        make_domed_bead_mm(px, py, 2.6, 2.6, z_base=0.0, z_foot=4.8, z_peak=7.4, n_ang=22, n_rad=8)
        for px, py in [(27.0, 2.0), (16.5, 21.0), (14.5, -23.0)]
    ])
    back_bridge = _chamfered_box(36.0, 40.0, 4.4, bevel=0.8, cx=0.0, cy=0.0, z0=0.0)
    full = clip_flat_back(union_all([back_bridge, flask_belly, neck, lip, stopper, ring, star, mirror_x_union(tendril_r + beads_r)]), z_min=0.0)
    full = _apply_brooch_and_magnet(full, 44.0, 4.4, cy=-4.0)
    return _ground(full)


def c002_h03_curved_scholar_epaulet_buckle() -> mf.Manifold:
    """Curved pointed-lance scholar overcoat epaulet buckle wrapped onto shoulder dome w/ 2 hidden strap bridges."""
    hw, hh = 50.0, 19.0
    outer = _subdivide_polygon(np.array([
        [-hw + 14.0, -hh], [hw - 14.0, -hh], [hw, 0.0],
        [hw - 14.0, hh], [-hw + 14.0, hh], [-hw, 0.0],
    ], dtype=np.float64), max_edge=2.6)
    base, z_fl = _beveled_recessed_plaque(outer, z_thick=5.8, rim_w=4.6, recess_d=1.6, bevel=1.2, name="fst_ep_base")
    # Fluted top & bottom scholar rails
    rail_t = _sculpted_arc(0.0, -78.0, 93.0, 2.4, 2.4, 66.0, 114.0, z_foot=2.0, z_peak=6.8, fluted=True, n_s=48, n_u=20, name="fst_ep_rt")
    rail_b = rail_t.mirror([0.0, 1.0, 0.0])
    # Central beveled alchemical hex medallion + faceted gem + 4 corner hex bolts
    ang6 = np.linspace(0.0, 2.0 * math.pi, 6, endpoint=False)
    hex_p = np.column_stack([14.5 * np.cos(ang6), 14.5 * np.sin(ang6)])
    med = _beveled_poly(hex_p, z_thick=7.4, bevel=1.4, z_base=0.6, bot_bevel=0.0, name="fst_ep_hex")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.8, 7.8, z_base=4.0, z_girdle=7.0, z_apex=9.6)
    bolts = union_all([
        _hex_bolt_boss(sx * 32.0, 0.0, 2.7, 2.5, 7.2)
        for sx in (-1.0, 1.0)
    ])
    flat = clip_flat_back_mm(union_all([base, rail_t, rail_b, med, gem, bolts]))
    brL = _make_clean_underside_bridge(-26.0, 0.0, tun_w=12.0, tun_h=2.8, length=10.5, axis="y", base_embed=1.6)
    brR = brL.mirror([1.0, 0.0, 0.0])
    return apply_mw99_dome_wrap(flat + brL + brR, r_horiz=70.0, r_vert=135.0, bridges=None, max_edge_mm=2.2)


def c002_p01_hex_sleeve_cufflinks() -> mf.Manifold:
    """Faust geometric hex-filigree sleeve cufflinks."""
    ang6 = np.linspace(0.0, 2.0 * math.pi, 6, endpoint=False) + math.pi / 6.0
    outer = np.column_stack([13.5 * np.cos(ang6), 13.5 * np.sin(ang6)])
    plaque, z_fl = _beveled_recessed_plaque(outer, z_thick=5.4, rim_w=2.8, recess_d=1.4, bevel=0.85, name="fst_cuff")
    ring = _sculpted_oval_ring(0.0, 0.0, 9.6, 9.6, half_w=1.4, z_foot=z_fl - 0.2, z_peak=6.0, n_seg=44, n_u=14, name="fst_cf_r")
    star = make_radial_star_mm(0.0, 0.0, 6, 8.2, 5.5, 3.0, z_base=z_fl - 0.3, z_skirt=z_fl + 0.6, z_valley=5.0, z_apex=6.6)
    hub = make_domed_bead_mm(0.0, 0.0, 2.4, 2.4, z_base=z_fl, z_foot=5.4, z_peak=6.8, n_ang=20, n_rad=7)
    full = clip_flat_back(plaque + ring + star + hub, z_min=0.0)
    full = apply_recessed_stitch_tunnel(full, 0.0, 0.0, bar_width=3.2, bar_thick=1.2, tunnel_w=2.3, tunnel_h=1.35, pocket_len=2.4, axis="x")
    return _ground(full)


def c002_p02_alchemical_hairpins() -> mf.Manifold:
    """Faust alchemical lance-bar hairpins (recessed rear hair-clip tunnel)."""
    L_pts = [(-26.0, -3.5), (-12.0, -5.8), (0.0, -6.5), (14.0, -4.8), (26.0, -1.6)]
    R_pts = [(-26.0, 3.5), (-12.0, 5.8), (0.0, 6.5), (14.0, 4.8), (26.0, 1.6)]
    bar = clip_flat_back_mm(
        build_sculpted_ribbon_mm(L_pts, R_pts, prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.2, z_rim_out=5.2, z_floor=3.8), n_s=48, n_u=20, z_base=-0.8, name="fst_hp")
    )
    beads = union_all([
        make_domed_bead_mm(bx, 0.0, br, br, z_base=1.0, z_foot=4.2, z_peak=6.2, n_ang=22, n_rad=8)
        for bx, br in [(-14.0, 3.2), (0.0, 4.2), (14.0, 2.8)]
    ])
    full = clip_flat_back(bar + beads, z_min=0.0)
    full = apply_recessed_stitch_tunnel(full, 0.0, 0.0, bar_width=5.4, bar_thick=1.25, tunnel_w=6.8, tunnel_h=1.8, pocket_len=3.2, axis="x")
    return _ground(full)


# ===========================================================================
# 5. C003 — DON QUIXOTE (Sinner #03 — Knight Shield & Rocinante Wings Motif)
# ===========================================================================
def c003_h01_knight_shield_nameplate() -> mf.Manifold:
    """Numbered '03' knight-shield LCB lapel nameplate."""
    outer = np.array([
        [-25.5, 29.0], [25.5, 29.0], [29.5, 19.0], [27.0, -5.0],
        [16.0, -23.0], [0.0, -34.5], [-16.0, -23.0], [-27.0, -5.0], [-29.5, 19.0],
    ], dtype=np.float64)
    plaque, z_fl = _beveled_recessed_plaque(outer, z_thick=6.6, rim_w=5.2, recess_d=1.8, bevel=1.3, name="dq_h01")
    num = _extruded_text("03", font_size=21.0, height=3.6, cx=0.0, cy=1.0, z0=z_fl - 0.35, max_w=34.0, max_h=24.0)
    # Miniature knight-crown wing plumes cresting the top shield brow
    plume_r = _make_fluted_scroll_wing(3.0, 28.5, 24.0, 8.5, curl_deg=26.0, z_foot=1.8, z_peak=7.6, n_s=40, n_u=20, name="dq_plume")
    crown_star = make_orthogonal_4pt_star_mm(0.0, 32.0, 6.2, 10.5, 6.5, 2.2, 2.2, z_base=0.0, z_skirt=3.2, z_valley=5.8, z_apex=8.8)
    # 6 domed knight shield-rim studs
    studs = mirror_x_union(union_all([
        make_domed_bead_mm(px, py, 2.3, 2.3, z_base=2.0, z_foot=6.0, z_peak=7.8, n_ang=22, n_rad=8)
        for px, py in [(23.5, 18.0), (21.5, -4.0), (12.0, -20.5)]
    ]))
    # Lower heraldic chevron accent below "03"
    chev = _sculpted_arc(0.0, -6.0, 19.0, 2.2, 2.2, 232.0, 308.0, z_foot=z_fl, z_peak=7.2, n_s=36, n_u=18, name="dq_chev")
    full = clip_flat_back(union_all([plaque, num, mirror_x_union(plume_r), crown_star, studs, chev]), z_min=0.0)
    full = _apply_brooch_and_magnet(full, 50.0, z_fl, cy=2.0)
    return _ground(full)


def c003_h02_curved_rocinante_boot_wings() -> mf.Manifold:
    """Curved Rocinante winged-sneaker boot-wing clip pair wrapped to ankle curvature w/ 2 lace bridges."""
    parts: list[mf.Manifold] = []
    # 5 dramatic overlapping Rocinante sculpted wing feathers sweeping back (+X) from ankle boss!
    feather_specs = [
        (-28.0, 12.0, 74.0, 14.5, 32.0, 7.6),
        (-26.0, 4.0, 68.0, 13.5, 18.0, 7.2),
        (-24.0, -3.5, 58.0, 12.0, 5.0, 6.8),
        (-22.0, -10.0, 46.0, 10.5, -8.0, 6.2),
        (-20.0, -15.5, 34.0, 9.0, -18.0, 5.6),
    ]
    for idx, (x0, y0, ln, wd, crl, zp) in enumerate(feather_specs):
        parts.append(_make_fluted_scroll_wing(x0, y0, ln, wd, curl_deg=crl, z_foot=1.8, z_peak=zp, n_s=44, n_u=20, name=f"roc_f{idx}"))
    # Bold heraldic sneaker-collar starburst boss anchoring all 5 feather roots
    boss = make_domed_bead_mm(-28.0, 0.0, 16.5, 18.5, z_base=0.0, z_foot=3.2, z_peak=7.8, n_ang=36, n_rad=12)
    star = make_radial_star_mm(-28.0, 0.0, 8, 14.5, 10.0, 5.2, z_base=2.0, z_skirt=5.6, z_valley=7.0, z_apex=9.8)
    spine = _chamfered_box(54.0, 15.0, 4.4, bevel=0.8, cx=-4.0, cy=0.0, z0=0.0)
    flat = clip_flat_back_mm(union_all([spine, boss, star] + parts))
    # Twin hidden underside shoelace/ankle-strap bridges
    br1 = _make_clean_underside_bridge(-26.0, 0.0, tun_w=11.0, tun_h=2.8, length=10.5, axis="y", base_embed=1.6)
    br2 = _make_clean_underside_bridge(6.0, 1.0, tun_w=11.0, tun_h=2.8, length=10.5, axis="y", base_embed=1.6)
    return apply_mw99_dome_wrap(flat + br1 + br2, r_horiz=58.0, r_vert=None, bridges=None, max_edge_mm=2.2)


def c003_h03_fixer_fanclub_medallion() -> mf.Manifold:
    """Ornate Fixer fan-club pin-cluster chest medallion (3 overlapping badges + ribbon banner)."""
    # Backing heraldic cluster plate tying all 3 collectible Fixer pins cleanly
    back = _chamfered_box(46.0, 38.0, 4.4, bevel=1.0, cx=0.0, cy=0.0, z0=0.0)
    # Pin 1 (Upper-Left): Scalloped Star-of-the-City rosette badge
    ang = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
    r_sc = 19.5 * (0.92 + 0.08 * np.cos(12.0 * ang))
    p1_poly = np.column_stack([-14.5 + r_sc * np.cos(ang), 12.0 + r_sc * np.sin(ang)])
    p1_base = _beveled_poly(p1_poly, z_thick=6.8, bevel=1.1, name="dq_p1")
    p1_star = make_radial_star_mm(-14.5, 12.0, 5, 13.0, 13.0, 5.6, z_base=4.0, z_skirt=6.6, z_valley=7.6, z_apex=9.8)
    # Pin 2 (Upper-Right): Tilted octagonal knight-crest badge with faceted gem
    ang8 = np.linspace(0.0, 2.0 * math.pi, 8, endpoint=False) + math.pi / 8.0
    p2_poly = np.column_stack([16.5 + 17.5 * np.cos(ang8), 9.5 + 17.5 * np.sin(ang8)])
    p2_base, p2_fl = _beveled_recessed_plaque(p2_poly, z_thick=7.4, rim_w=3.8, recess_d=1.5, bevel=1.0, name="dq_p2")
    p2_gem = make_faceted_diamond_gem_mm(16.5, 9.5, 7.2, 9.4, z_base=4.0, z_girdle=7.0, z_apex=9.8, rot_deg=-15.0)
    # Pin 3 (Lower-Center): Radiant Sun-Windmill Fixer Medallion with fluted ring!
    p3_ring = _sculpted_rope_ring(0.0, -14.0, 16.5, half_w=3.2, n_twists=14, z_foot=2.0, z_peak=8.0, n_seg=72, n_u=20, name="dq_p3_ring")
    p3_disc = make_domed_bead_mm(0.0, -14.0, 14.5, 14.5, z_base=0.0, z_foot=5.8, z_peak=7.6, n_ang=36, n_rad=10)
    p3_mill = make_radial_star_mm(0.0, -14.0, 4, 13.0, 13.0, 4.2, z_base=5.0, z_skirt=7.2, z_valley=8.0, z_apex=10.2, phase_deg=45.0)
    # Sweeping C^2 banner ribbon wrapping bottom of cluster
    rib_t = _sculpted_arc(0.0, 12.0, 36.0, 3.6, 3.6, 228.0, 312.0, z_foot=2.0, z_peak=7.8, fluted=True, n_s=48, n_u=20, name="dq_rib")
    full = clip_flat_back(union_all([back, p1_base, p1_star, p2_base, p2_gem, p3_ring, p3_disc, p3_mill, rib_t]), z_min=0.0)
    full = _apply_brooch_and_magnet(full, 56.0, 4.4, cy=0.0)
    return _ground(full)


def c003_p01_lance_banner_clasp() -> mf.Manifold:
    """Don Quixote lance-banner ribbon sash clasp."""
    base = _sculpted_belt_buckle_base(56.0, 34.0, z_thick=6.4, slot_w=4.8, slot_h=23.0, corner_chamfer=5.5, slot_x_frac=0.36)
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 9.0, 11.5, 11.5, 3.2, 3.2, z_base=3.0, z_skirt=5.8, z_valley=6.8, z_apex=8.6)
    beads = mirror_x_union(make_domed_bead_mm(13.0, 11.0, 2.2, 2.2, z_base=3.0, z_foot=6.0, z_peak=7.4, n_ang=18, n_rad=7))
    return _ground(clip_flat_back(base + star + beads + beads.mirror([0.0, 1.0, 0.0]), z_min=0.0))


def c003_p02_rocinante_shoe_buckles() -> mf.Manifold:
    """Don Quixote Rocinante sneaker lace-lock shield buckles."""
    base = _sculpted_belt_buckle_base(38.0, 26.0, z_thick=5.4, slot_w=4.0, slot_h=16.5, corner_chamfer=4.5, slot_x_frac=0.34)
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 6.8, 9.2, 9.2, 2.4, 2.4, z_base=2.5, z_skirt=5.2, z_valley=5.8, z_apex=7.4)
    rivs = union_all([
        make_domed_bead_mm(sx * 7.5, sy * 8.5, 1.8, 1.8, z_base=3.0, z_foot=5.2, z_peak=6.4, n_ang=18, n_rad=6)
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)
    ])
    return _ground(clip_flat_back(base + star + rivs, z_min=0.0))


# ===========================================================================
# 6. C004 — RYOSHU (Sinner #04 — Katana Tsuba & Spider-Thread Art Motif)
# ===========================================================================
def c004_h01_tsuba_nameplate() -> mf.Manifold:
    """Numbered '04' jagged katana-tsuba LCB lapel nameplate."""
    # Classic 4-lobed mokko-gata samurai tsuba contour
    ang = np.linspace(0.0, 2.0 * math.pi, 72, endpoint=False)
    rx = 34.0 * (0.91 + 0.09 * np.cos(4.0 * ang))
    ry = 28.0 * (0.91 + 0.09 * np.cos(4.0 * ang))
    outer = _ensure_ccw(np.column_stack([rx * np.cos(ang), ry * np.sin(ang)]))
    plaque, z_fl = _beveled_recessed_plaque(outer, z_thick=6.6, rim_w=5.0, recess_d=1.8, bevel=1.25, name="ryo_h01")
    num = _extruded_text("04", font_size=21.0, height=3.6, cx=0.0, cy=0.0, z0=z_fl - 0.35, max_w=34.0, max_h=24.0)
    # Sculpted C^2 curved katana-rim lacquer ridges framing top & bottom lobes
    ridge_t = _sculpted_arc(0.0, -4.0, 28.5, 2.6, 2.6, 38.0, 142.0, z_foot=2.0, z_peak=7.8, n_s=48, n_u=22, sharpness=0.68, name="ryo_rt")
    ridge_b = ridge_t.mirror([0.0, 1.0, 0.0])
    # Authentic twin hitsu-ana side crescent grooves + 4 jagged lacquer corner spikes
    hitsu_r = _beveled_slot_cutter(4.2, 16.0, 0.0, 6.8, flare=0.6, cx=23.0, cy=0.0)
    spikes_r = union_all([
        _faceted_radial_spike(22.0, 35.0, deg, base_half_w=3.2, z_thick=6.2, z_peak=7.8)
        for deg in (32.0, -32.0)
    ])
    full = clip_flat_back((union_all([plaque, num, ridge_t, ridge_b, mirror_x_union(spikes_r)]) - mirror_x_union(hitsu_r)), z_min=0.0)
    full = _apply_brooch_and_magnet(full, 44.0, z_fl)
    return _ground(full)


def c004_h02_odachi_tsuba_shoulder_clasp() -> mf.Manifold:
    """Sculpted ornate Odachi tsuba & sword-sling shoulder clasp."""
    # Grand double-tier mokko-gata Odachi guard + spider-lily sweeping blade filigree!
    ang = np.linspace(0.0, 2.0 * math.pi, 72, endpoint=False)
    outer = _ensure_ccw(np.column_stack([42.0 * (0.90 + 0.10 * np.cos(4.0 * ang)) * np.cos(ang),
                                         35.0 * (0.90 + 0.10 * np.cos(4.0 * ang)) * np.sin(ang)]))
    base, z_fl = _beveled_recessed_plaque(outer, z_thick=8.2, rim_w=6.0, recess_d=2.2, bevel=1.4, name="ryo_h02")
    # Sweeping C^2 spider-lily / flame scroll blades radiating at 4 diagonals
    petal_ur = _make_fluted_scroll_wing(14.0, 12.0, 34.0, 9.2, curl_deg=32.0, z_foot=2.0, z_peak=9.2, n_s=44, n_u=20, name="ryo_sp").rotate([0.0, 0.0, 24.0])
    petal_lr = petal_ur.mirror([0.0, 1.0, 0.0])
    petals = mirror_x_union(petal_ur + petal_lr)
    # Central nakago-ana diamond hilt boss + concentric fluted guard ring
    ring = _sculpted_oval_ring(0.0, 0.0, 22.0, 19.0, half_w=2.8, z_foot=z_fl - 0.3, z_peak=9.2, n_seg=64, n_u=20, fluted=True, name="ryo_guard_ring")
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 10.5, 14.5, 7.4, 10.5, 4.0, 6.2, z_base=z_fl - 0.4, z_skirt=6.6, z_ridge=9.8, z_groove=7.0)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 3.9, 6.0, z_base=5.5, z_girdle=8.4, z_apex=10.8)
    # Twin beveled 25mm sword-sling webbing pass-through slots on left/right wings
    sL = _beveled_slot_cutter(5.2, 26.0, 0.0, 8.4, flare=0.8, cx=-30.5, cy=0.0)
    sR = _beveled_slot_cutter(5.2, 26.0, 0.0, 8.4, flare=0.8, cx=30.5, cy=0.0)
    full = clip_flat_back((union_all([base, petals, ring, bez, gem]) - (sL + sR)), z_min=0.0)
    full = apply_magnet_pocket(full, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground(full)


def c004_h03_spider_thread_art_buckle() -> mf.Manifold:
    """Stylized spider-thread art-frame belt buckle with jagged corner spider-leg claws & radial silk ribs."""
    base = _sculpted_belt_buckle_base(76.0, 66.0, z_thick=8.4, slot_w=5.2, slot_h=44.0, corner_chamfer=14.0, slot_x_frac=0.38)
    bay_cut = _chamfered_box(42.0, 46.0, 3.0, bevel=0.75, cx=0.0, cy=0.0, z0=6.2)
    # 4 dramatic jagged crimson spider-leg claw corners projecting diagonally past the gallery frame!
    claws_r = union_all([
        _faceted_radial_spike(28.0, 50.0, deg, base_half_w=4.4, z_thick=7.6, z_peak=9.6)
        for deg in (38.0, -38.0)
    ])
    # 8 radial C^2 spider-silk tension threads + 2 concentric scalloped web rings!
    webs = []
    for k in range(8):
        deg = k * 45.0 + 18.0
        rad = math.radians(deg)
        r_end = 22.0
        webs.append(_beveled_bar_2d((0.0, 0.0), (r_end * math.cos(rad), r_end * math.sin(rad)), width=2.4, z_thick=2.6, bevel=0.55, z_base=5.8))
    w_ring1 = _sculpted_oval_ring(0.0, 0.0, 12.5, 14.5, half_w=1.7, z_foot=5.8, z_peak=8.6, n_seg=56, n_u=18, name="ryo_web1")
    w_ring2 = _sculpted_oval_ring(0.0, 0.0, 19.5, 21.5, half_w=1.8, z_foot=5.8, z_peak=8.8, n_seg=64, n_u=18, name="ryo_web2")
    # Faceted crimson-spider hourglass diamond centerpiece + 4 corner art-frame domed nails
    spider = make_beveled_diamond_bezel_mm(0.0, 0.0, 8.6, 12.2, 6.0, 8.8, 3.4, 5.2, z_base=5.0, z_skirt=7.0, z_ridge=9.8, z_groove=7.2)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 3.2, 5.0, z_base=6.0, z_girdle=8.6, z_apex=11.0)
    nails = union_all([
        make_domed_bead_mm(sx * 22.5, sy * 25.5, 2.5, 2.5, z_base=4.0, z_foot=7.8, z_peak=9.6, n_ang=20, n_rad=7)
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)
    ])
    full = clip_flat_back((base - bay_cut) + mirror_x_union(claws_r) + union_all(webs) + w_ring1 + w_ring2 + spider + gem + nails, z_min=0.0)
    return _ground(full)


def c004_p01_cigarette_case_fob() -> mf.Manifold:
    """Ryoshu engraved cigarette-case belt fob with hinged-lid seam & spider emblem."""
    body = _chamfered_box(36.0, 52.0, 7.4, bevel=1.35, cx=0.0, cy=0.0, z0=0.0)
    hinge_seam = mf.Manifold.cube([38.0, 1.4, 2.0], center=True).translate([0.0, 11.5, 7.0])
    bay = _chamfered_box(26.0, 28.0, 1.8, bevel=0.45, cx=0.0, cy=-5.5, z0=6.2)
    em = make_radial_star_mm(0.0, -5.5, 8, 9.8, 6.2, 3.2, z_base=5.2, z_skirt=6.6, z_valley=7.4, z_apex=8.8)
    eye = make_jump_ring_eyelet(0.0, 29.0, outer_r=5.2, hole_r=2.5, z_base=0.0, z_top=6.2, bevel=0.85, n_seg=36)
    full = clip_flat_back((body - hinge_seam - bay) + em + eye, z_min=0.0)
    full = apply_magnet_pocket(full, cx=0.0, cy=-4.0, dia=8.2, depth=2.0)
    return _ground(full)


def c004_p02_katana_collar_clips() -> mf.Manifold:
    """Ryoshu faceted tanto-blade collar clips (click-in pinch clip slot)."""
    poly = np.array([[-16.0, 11.0], [16.0, 11.0], [12.0, -5.0], [0.0, -14.0], [-14.0, -3.0]], dtype=np.float64)
    body = _beveled_poly(poly, z_thick=4.8, bevel=1.1, bot_bevel=0.3, center_peak_add=0.7, name="ryo_col")
    rib = _beveled_bar_2d((0.0, 9.0), (0.0, -10.5), width=3.2, z_thick=1.6, bevel=0.45, z_base=4.2)
    rivs = mirror_x_union(make_domed_bead_mm(7.5, 5.0, 2.0, 2.0, z_base=2.0, z_foot=4.5, z_peak=5.9, n_ang=18, n_rad=7))
    full = clip_flat_back(body + rib + rivs, z_min=0.0)
    full = apply_click_in_clip_slot(full, cx=0.0, cy=1.5, tang_w=5.8, tang_h=2.15, slot_depth_y=10.5, z_floor=1.15, open_dir="+y")
    return _ground(full)


# ===========================================================================
# 7. C005 — MEURSAULT (Sinner #05 — Armored N-Corp Gauntlet & Iron Rivet Motif)
# ===========================================================================
def c005_h01_iron_rivet_nameplate() -> mf.Manifold:
    """Numbered '05' heavy iron-rivet trapezoidal breastplate LCB lapel nameplate."""
    outer = np.array([
        [-32.0, 28.0], [32.0, 28.0], [34.0, 8.0], [26.0, -24.0],
        [14.0, -32.0], [-14.0, -32.0], [-26.0, -24.0], [-34.0, 8.0],
    ], dtype=np.float64)
    plaque, z_fl = _beveled_recessed_plaque(outer, z_thick=7.6, rim_w=6.2, recess_d=2.2, bevel=1.5, name="meu_h01")
    num = _extruded_text("05", font_size=22.5, height=3.8, cx=0.0, cy=1.5, z0=z_fl - 0.35, max_w=38.0, max_h=24.0)
    # 8 heavy recessed socket-head hex bolts safely seated inside solid chamfer rim!
    bolts = union_all([
        _hex_bolt_boss(sx * bx, by, 2.5, 2.0, 8.4)
        for sx in (-1.0, 1.0)
        for (bx, by) in [(25.5, 21.0), (27.5, 5.5), (20.5, -18.5), (10.0, -26.0)]
    ])
    # Sculpted domed industrial side bumpers left & right
    bump_r = _sculpted_arc(18.0, 4.0, 15.0, 3.0, 3.0, -56.0, 56.0, z_foot=2.0, z_peak=8.4, fluted=True, n_s=44, n_u=20, name="meu_bump")
    full = clip_flat_back(union_all([plaque, num, bolts, mirror_x_union(bump_r)]), z_min=0.0)
    full = _apply_brooch_and_magnet(full, 54.0, z_fl, cy=2.0)
    return _ground(full)


def c005_h02_curved_forearm_gauntlet() -> mf.Manifold:
    """Curved armored N-Corp/LCB heavy forearm gauntlet plate wrapped onto adult forearm (r=46mm)."""
    # Directly inspired by Meursault's canonical segmented ribbed metal right-forearm gauntlet!
    parts: list[mf.Manifold] = []
    # Base tapered forearm carapace slab (width 132mm at elbow -> 104mm at wrist, length 154mm!)
    hull = _subdivide_polygon(np.array([
        [-52.0, -76.0], [52.0, -76.0], [66.0, 18.0], [62.0, 68.0],
        [44.0, 78.0], [-44.0, 78.0], [-62.0, 68.0], [-66.0, 18.0],
    ], dtype=np.float64), max_edge=3.2)
    carapace = _beveled_poly(hull, z_thick=5.2, bevel=1.4, bot_bevel=0.45, name="meu_gaunt_hull")
    parts.append(carapace)
    # 4 overlapping articulated beveled iron armor lames running across the forearm
    for idx, (yc, w_lame) in enumerate([(-48.0, 98.0), (-14.0, 112.0), (20.0, 122.0), (54.0, 112.0)]):
        lame = _chamfered_box(w_lame, 26.0, 7.6, bevel=1.8, cx=0.0, cy=yc, z0=0.0)
        parts.append(lame)
        # Flanking heavy hex bolts on each lame
        parts.append(_hex_bolt_boss(-0.42 * w_lame, yc, 2.8, 4.0, 8.4))
        parts.append(_hex_bolt_boss(0.42 * w_lame, yc, 2.8, 4.0, 8.4))
    # Bold central C^2 sculpted dorsal armor spine keel running full length from wrist to elbow!
    k_L = [(-12.0, -72.0), (-15.0, -20.0), (-17.5, 25.0), (-14.0, 72.0)]
    k_R = [(12.0, -72.0), (15.0, -20.0), (17.5, 25.0), (14.0, 72.0)]
    spine = clip_flat_back_mm(
        build_sculpted_ribbon_mm(k_L, k_R, prof_concave_fluted_band(z_foot=4.2, z_rim_in=10.2, z_rim_out=10.2, z_floor=7.8), n_s=64, n_u=24, z_base=0.0, name="meu_spine")
    )
    parts.append(spine)
    # Raised knuckle/wrist buckle bar at -Y cuff + elbow crest diamond
    cuff_bar = _chamfered_box(88.0, 12.0, 9.2, bevel=1.6, cx=0.0, cy=-68.0, z0=0.0)
    crest = make_faceted_diamond_gem_mm(0.0, 56.0, 9.0, 14.0, z_base=5.0, z_girdle=9.0, z_apex=12.0)
    parts.extend([cuff_bar, crest])
    flat = clip_flat_back_mm(union_all(parts))
    # 2 heavy underside 25mm forearm-strap pass-through bridges!
    br1 = _make_clean_underside_bridge(0.0, -34.0, tun_w=26.0, tun_h=3.6, length=12.0, axis="x", base_embed=1.6)
    br2 = _make_clean_underside_bridge(0.0, 34.0, tun_w=26.0, tun_h=3.6, length=12.0, axis="x", base_embed=1.6)
    return apply_mw99_dome_wrap(flat + br1 + br2, r_horiz=48.0, r_vert=None, bridges=None, max_edge_mm=2.6)


def c005_h03_twin_prong_belt_buckle() -> mf.Manifold:
    """Industrial twin-prong heavy octagonal steel belt buckle (98x68mm)."""
    base = _sculpted_belt_buckle_base(98.0, 68.0, z_thick=9.8, slot_w=6.0, slot_h=45.0, corner_chamfer=11.0, slot_x_frac=0.39)
    # Recessed industrial twin-prong window channel
    bay = _chamfered_box(50.0, 44.0, 3.8, bevel=0.8, cx=0.0, cy=0.0, z0=7.0)
    # Twin sculpted heavy bevel garrison prongs spanning across center bay + knurled roller bar!
    roller = mf.Manifold.cylinder(48.0, 4.6, 4.6, circular_segments=32).rotate([90.0, 0.0, 0.0]).translate([-19.0, 24.0, 6.4])
    knurl_rings = union_all([
        mf.Manifold.cylinder(2.2, 5.4, 5.4, circular_segments=28).rotate([90.0, 0.0, 0.0]).translate([-19.0, ky + 1.1, 6.4])
        for ky in (-16.0, -8.0, 0.0, 8.0, 16.0)
    ])
    p_top = _chamfered_box(42.0, 6.0, 4.0, bevel=0.9, cx=2.0, cy=11.0, z0=6.4)
    p_bot = _chamfered_box(42.0, 6.0, 4.0, bevel=0.9, cx=2.0, cy=-11.0, z0=6.4)
    # 6 heavy socket-head hex bolts along perimeter
    bolts = union_all([
        _hex_bolt_boss(bx, sy * 28.0, 2.8, 5.0, 10.6)
        for bx in (-20.0, 0.0, 20.0) for sy in (-1.0, 1.0)
    ])
    # Sculpted curved thumb-guard flanks left/right + center domed armor rivet
    guard_r = _sculpted_arc(31.0, 0.0, 18.0, 3.2, 3.2, -52.0, 52.0, z_foot=3.0, z_peak=10.6, fluted=True, n_s=44, n_u=20, name="meu_bg")
    pip = make_domed_bead_mm(2.0, 0.0, 4.8, 4.8, z_base=5.0, z_foot=8.0, z_peak=10.8, n_ang=28, n_rad=9)
    full = clip_flat_back((base - bay) + roller + knurl_rings + p_top + p_bot + bolts + mirror_x_union(guard_r) + pip, z_min=0.0)
    return _ground(full)


def c005_p01_hex_bolt_cufflinks() -> mf.Manifold:
    """Meursault industrial heavy hex-bolt cufflinks."""
    ang6 = np.linspace(0.0, 2.0 * math.pi, 6, endpoint=False)
    body = _beveled_poly(np.column_stack([12.5 * np.cos(ang6), 12.5 * np.sin(ang6)]), z_thick=6.4, bevel=1.2, name="meu_cuff")
    collar = _sculpted_oval_ring(0.0, 0.0, 8.2, 8.2, half_w=1.8, z_foot=4.2, z_peak=7.0, n_seg=36, n_u=14, name="meu_cf_r")
    sock = mf.Manifold.extrude(mf.CrossSection([_ensure_ccw(np.column_stack([4.8 * np.cos(ang6), 4.8 * np.sin(ang6)]))]), 2.6).translate([0.0, 0.0, 4.4])
    full = clip_flat_back((body + collar) - sock, z_min=0.0)
    full = apply_recessed_stitch_tunnel(full, 0.0, 0.0, bar_width=3.2, bar_thick=1.25, tunnel_w=2.4, tunnel_h=1.45, pocket_len=2.5, axis="x")
    return _ground(full)


def c005_p02_shoulder_strap_clamps() -> mf.Manifold:
    """Meursault armored shoulder webbing strap clamps."""
    base = _sculpted_belt_buckle_base(48.0, 28.0, z_thick=6.8, slot_w=4.8, slot_h=18.0, corner_chamfer=4.5, slot_x_frac=0.35)
    b1 = _hex_bolt_boss(0.0, 8.0, 2.5, 4.0, 7.6)
    b2 = _hex_bolt_boss(0.0, -8.0, 2.5, 4.0, 7.6)
    return _ground(clip_flat_back(base + b1 + b2, z_min=0.0))


# ===========================================================================
# 8. C006 — HONG LU (Sinner #06 — Imperial Cloud-Jade & Turquoise Eye Motif)
# ===========================================================================
def c006_h01_cloud_jade_nameplate() -> mf.Manifold:
    """Numbered '06' cloud-jade octagonal LCB lapel nameplate."""
    ang8 = np.linspace(0.0, 2.0 * math.pi, 8, endpoint=False) + math.pi / 8.0
    outer = np.column_stack([30.0 * np.cos(ang8), 30.0 * np.sin(ang8)])
    plaque, z_fl = _beveled_recessed_plaque(outer, z_thick=6.6, rim_w=5.2, recess_d=1.8, bevel=1.3, name="hl_h01")
    num = _extruded_text("06", font_size=21.0, height=3.6, cx=0.0, cy=0.0, z0=z_fl - 0.35, max_w=34.0, max_h=24.0)
    # 4 sweeping C^2 ruyi cloud-scroll lugs at the 4 diagonal corners!
    clouds = []
    for deg in (45.0, 135.0, 225.0, 315.0):
        rad = math.radians(deg)
        cx, cy = 28.5 * math.cos(rad), 28.5 * math.sin(rad)
        c_arc = _sculpted_arc(0.0, 0.0, 9.0, 3.0, 1.5, -110.0, 110.0, z_foot=1.8, z_peak=7.6, n_s=36, n_u=20, name="hl_cld").rotate([0.0, 0.0, deg]).translate([cx, cy, 0.0])
        c_bead = make_domed_bead_mm(cx, cy, 3.8, 3.8, z_base=0.0, z_foot=5.2, z_peak=8.0, n_ang=24, n_rad=8)
        clouds.extend([c_arc, c_bead])
    # Delicate concentric jade bi-ring step
    ring = _sculpted_oval_ring(0.0, 0.0, 23.0, 23.0, half_w=2.0, z_foot=z_fl - 0.2, z_peak=7.2, n_seg=64, n_u=18, fluted=True, name="hl_bi")
    full = clip_flat_back(union_all([plaque, num, ring] + clouds), z_min=0.0)
    full = _apply_brooch_and_magnet(full, 50.0, z_fl)
    return _ground(full)


def c006_h02_jade_eye_tassel_pendant() -> mf.Manifold:
    """Sculpted turquoise jade-eye pendant & tassel frame (top bail + 3 bottom tassel eyelets)."""
    # Ornate pointed-cloud Chinese jade frame encircling a high-domed turquoise eye cabochon!
    outer_ring = _sculpted_oval_ring(0.0, 2.0, 24.0, 29.0, half_w=4.6, z_foot=2.0, z_peak=7.8, n_seg=72, n_u=22, fluted=True, name="hl_eye_fr")
    # Solid oval jade backing plate
    ang = np.linspace(0.0, 2.0 * math.pi, 56, endpoint=False)
    back_ov = _beveled_poly(np.column_stack([22.5 * np.cos(ang), 2.0 + 27.5 * np.sin(ang)]), z_thick=4.6, bevel=0.9, name="hl_eye_bk")
    # High-domed turquoise eye cabochon + sharp vertical dragon-pupil slit diamond!
    eye_cab = make_domed_bead_mm(0.0, 2.0, 15.5, 19.5, z_base=2.5, z_foot=4.6, z_peak=9.6, n_ang=48, n_rad=14, name="hl_cab")
    pupil = make_faceted_diamond_gem_mm(0.0, 2.0, 4.2, 13.5, z_base=6.0, z_girdle=9.0, z_apex=11.4)
    # Symmetrical C^2 ruyi cloud ears left/right
    ear_r = _sculpted_arc(24.5, 2.0, 9.5, 3.2, 1.5, -105.0, 105.0, z_foot=1.8, z_peak=7.4, n_s=40, n_u=20, name="hl_ear")
    # Top suspension crown & jump-ring bail + 3 bottom tassel-cord eyelets!
    top_crown = make_orthogonal_4pt_star_mm(0.0, 32.0, 8.0, 9.5, 7.0, 3.2, 3.2, z_base=0.0, z_skirt=3.0, z_valley=5.4, z_apex=7.8)
    top_bail = make_jump_ring_eyelet(0.0, 41.0, outer_r=5.2, hole_r=2.4, z_base=0.0, z_top=5.2, bevel=0.8, n_seg=36)
    bot_bar = _chamfered_box(32.0, 6.5, 4.6, bevel=0.8, cx=0.0, cy=-28.5, z0=0.0)
    bot_eyes = union_all([
        make_jump_ring_eyelet(tx, -34.0, outer_r=4.2, hole_r=1.85, z_base=0.0, z_top=4.2, bevel=0.65, n_seg=32)
        for tx in (-12.0, 0.0, 12.0)
    ])
    full = clip_flat_back(union_all([back_ov, outer_ring, eye_cab, pupil, mirror_x_union(ear_r), top_crown, top_bail, bot_bar, bot_eyes]), z_min=0.0)
    full = apply_magnet_pocket(full, cx=0.0, cy=2.0, dia=8.2, depth=2.0)
    return _ground(full)


def c006_h03_aristocratic_hairpin_frog_clasp() -> mf.Manifold:
    """Ornate aristocratic hairpin & collar frog clasp with C^2 braided silk-knot loops."""
    # Sweeping symmetrical Chinese frog-clasp knot loops (C^2 sculpted cord ribbons!)
    loop1_r = _sculpted_arc(22.0, 0.0, 14.0, 3.4, 2.2, -135.0, 135.0, z_foot=1.8, z_peak=6.8, n_s=48, n_u=20, name="hl_fr1")
    loop2_r = _sculpted_arc(36.0, 0.0, 9.5, 2.8, 1.8, -125.0, 125.0, z_foot=1.8, z_peak=6.4, n_s=40, n_u=20, name="hl_fr2")
    bar_r = _beveled_bar_2d((0.0, 0.0), (45.0, 0.0), width=5.6, z_thick=5.4, bevel=1.0, z_base=0.0)
    fin_r = make_domed_bead_mm(46.5, 0.0, 4.8, 4.8, z_base=0.0, z_foot=4.2, z_peak=7.6, n_ang=26, n_rad=9)
    # Central jade marquise jewel bezel + 4 flanking lotus pearls
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 15.0, 19.5, 11.0, 14.5, 6.8, 9.2, z_base=0.0, z_skirt=2.6, z_ridge=7.8, z_groove=4.6)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.4, 8.8, z_base=3.0, z_girdle=6.2, z_apex=9.6)
    pearls = mirror_x_union(
        make_domed_bead_mm(14.5, 12.5, 2.8, 2.8, z_base=0.0, z_foot=4.6, z_peak=7.0, n_ang=22, n_rad=8)
        + make_domed_bead_mm(14.5, -12.5, 2.8, 2.8, z_base=0.0, z_foot=4.6, z_peak=7.0, n_ang=22, n_rad=8)
    )
    back = _chamfered_box(54.0, 14.0, 4.6, bevel=0.8, cx=0.0, cy=0.0, z0=0.0)
    full = clip_flat_back(union_all([back, mirror_x_union(loop1_r + loop2_r + bar_r + fin_r), bez, gem, pearls]), z_min=0.0)
    full = apply_recessed_stitch_tunnel(full, 0.0, 0.0, bar_width=6.0, bar_thick=1.25, tunnel_w=8.6, tunnel_h=1.9, pocket_len=3.2, axis="x")
    full = apply_recessed_stitch_tunnel(full, -20.0, 0.0, bar_width=3.0, bar_thick=1.2, tunnel_w=2.3, tunnel_h=1.35, pocket_len=2.0, axis="y")
    full = apply_recessed_stitch_tunnel(full, 20.0, 0.0, bar_width=3.0, bar_thick=1.2, tunnel_w=2.3, tunnel_h=1.35, pocket_len=2.0, axis="y")
    return _ground(full)


def c006_p01_jade_hem_drops() -> mf.Manifold:
    """Hong Lu carved jade cloud-scroll hem drop charms."""
    pts = np.array([[0.0, 15.0], [10.5, 4.0], [8.5, -8.5], [0.0, -19.0], [-8.5, -8.5], [-10.5, 4.0]], dtype=np.float64)
    body = _beveled_poly(pts, z_thick=4.8, bevel=1.1, bot_bevel=0.3, center_peak_add=0.6, name="hl_drop")
    gem = make_faceted_diamond_gem_mm(0.0, -1.0, 4.8, 8.6, z_base=2.5, z_girdle=4.6, z_apex=6.8)
    eye = make_jump_ring_eyelet(0.0, 18.0, outer_r=4.2, hole_r=1.9, z_base=0.0, z_top=4.2, bevel=0.65, n_seg=32)
    return _ground(clip_flat_back(body + gem + eye, z_min=0.0))


def c006_p02_silk_belt_clasps() -> mf.Manifold:
    """Hong Lu aristocratic cloud-jade silk belt sash clasps."""
    base = _sculpted_belt_buckle_base(46.0, 30.0, z_thick=6.2, slot_w=4.4, slot_h=20.0, corner_chamfer=6.5, slot_x_frac=0.35)
    ring = _sculpted_oval_ring(0.0, 0.0, 8.5, 9.5, half_w=2.0, z_foot=4.5, z_peak=7.4, n_seg=44, n_u=16, name="hl_sc")
    bead = make_domed_bead_mm(0.0, 0.0, 4.2, 4.2, z_base=3.0, z_foot=5.6, z_peak=7.8, n_ang=22, n_rad=8)
    return _ground(clip_flat_back(base + ring + bead, z_min=0.0))


# ===========================================================================
# 9. C007 — HEATHCLIFF (Sinner #07 — Barbed-Chain & "REVENGE" Bat Motif)
# ===========================================================================
def c007_h01_barbed_chain_nameplate() -> mf.Manifold:
    """Numbered '07' rugged barbed-chain dog-bar LCB lapel nameplate (96x38mm)."""
    outer = np.array([
        [-41.0, -17.5], [41.0, -17.5], [45.0, -11.0], [45.0, 11.0],
        [41.0, 17.5], [-41.0, 17.5], [-45.0, 11.0], [-45.0, -11.0],
    ], dtype=np.float64)
    plaque, z_fl = _beveled_recessed_plaque(outer, z_thick=6.6, rim_w=4.8, recess_d=1.8, bevel=1.2, name="hc_h01")
    num = _extruded_text("07", font_size=20.0, height=3.6, cx=0.0, cy=0.0, z0=z_fl - 0.35, max_w=38.0, max_h=19.0)
    # 3D sculpted interlocking chain links hugging the top and bottom borders
    links = []
    for lx in (-29.0, -10.0, 10.0, 29.0):
        links.append(_sculpted_oval_ring(lx, 16.5, 7.2, 3.6, half_w=1.8, z_foot=3.2, z_peak=8.0, n_seg=40, n_u=16, name="hc_lnk"))
        links.append(_sculpted_oval_ring(lx, -16.5, 7.2, 3.6, half_w=1.8, z_foot=3.2, z_peak=8.0, n_seg=40, n_u=16, name="hc_lnk2"))
    # Sharp radial barbed-wire thorn spikes projecting aggressively from left & right ends
    barbs_r = union_all([
        _faceted_radial_spike(34.0, 52.0, deg, base_half_w=2.8, z_thick=6.2, z_peak=8.0)
        for deg in (18.0, -18.0, 0.0)
    ])
    rivs = union_all([
        _hex_bolt_boss(sx * 37.5, sy * 9.5, 2.4, 2.5, 7.8)
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)
    ])
    full = clip_flat_back(union_all([plaque, num, mirror_x_union(barbs_r), rivs] + links), z_min=0.0)
    full = _apply_brooch_and_magnet(full, 70.0, z_fl)
    return _ground(full)


def c007_h02_revenge_bat_belt_buckle() -> mf.Manifold:
    """Sculpted 'REVENGE' chained-bat-emblem heavy biker belt buckle."""
    base = _sculpted_belt_buckle_base(104.0, 58.0, z_thick=8.6, slot_w=5.6, slot_h=40.0, corner_chamfer=8.5, slot_x_frac=0.41)
    bay = _chamfered_box(68.0, 38.0, 2.4, bevel=0.7, cx=0.0, cy=0.0, z0=6.8)
    # Sculpted 3D slugger baseball bat sweeping across center (knob on -X, heavy barrel on +X!)
    bat_L = [(-42.0, -4.5), (-26.0, -4.0), (-8.0, -6.5), (16.0, -9.8), (38.0, -10.5), (43.0, -7.2)]
    bat_R = [(-42.0, 4.5), (-26.0, 4.0), (-8.0, 6.5), (16.0, 9.8), (38.0, 10.5), (43.0, 7.2)]
    bat = clip_flat_back_mm(
        build_sculpted_ribbon_mm(bat_L, bat_R, prof_baroque_keel(z_foot=5.8, z_peak_fn=10.6, sharpness=0.22), n_s=64, n_u=26, z_base=4.2, name="hc_bat")
    )
    knob = make_domed_bead_mm(-43.0, 0.0, 4.6, 6.8, z_base=3.0, z_foot=7.4, z_peak=10.2, n_ang=24, n_rad=8)
    # Bold extruded "REVENGE" banner carved proud onto a raised nameplate ribbon across the bat!
    banner = _chamfered_box(62.0, 13.5, 4.2, bevel=0.9, cx=1.0, cy=0.0, z0=7.6)
    rev_txt = _extruded_text("REVENGE", font_size=9.2, height=1.8, cx=1.0, cy=0.0, z0=11.4, max_w=54.0, max_h=9.5)
    # Sculpted diagonal biker chain links wrapping the top & bottom of the bat barrel
    chain_links = union_all([
        _sculpted_oval_ring(cx, sy * 18.0, 7.2, 4.2, half_w=1.8, z_foot=5.8, z_peak=9.6, rot_deg=18.0 * sy, n_seg=40, n_u=16, name="hc_bc")
        for cx in (-22.0, -7.0, 8.0, 23.0) for sy in (-1.0, 1.0)
    ])
    bolts = union_all([
        _hex_bolt_boss(sx * 33.5, sy * 22.5, 2.4, 5.0, 9.4)
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)
    ])
    full = clip_flat_back((base - bay) + bat + knob + banner + rev_txt + chain_links + bolts, z_min=0.0)
    return _ground(full)


def c007_h03_curved_punk_collar_clasp() -> mf.Manifold:
    """Curved punk chained collar clasp wrapped onto neck curvature (r=68mm) w/ bold proud chains & spikes."""
    hw, hh = 58.0, 19.0
    outer = _subdivide_polygon(np.array([
        [-hw + 6.0, -hh], [hw - 6.0, -hh], [hw, -hh + 6.0], [hw, hh - 6.0],
        [hw - 6.0, hh], [-hw + 6.0, hh], [-hw, hh - 6.0], [-hw, -hh + 6.0],
    ], dtype=np.float64), max_edge=2.6)
    plate, _ = _beveled_recessed_plaque(outer, z_thick=5.4, rim_w=4.4, recess_d=1.6, bevel=1.2, name="hc_col_pl")
    # 5 bold proud interlocking sculpted biker chain links spanning the choker front!
    links = union_all([
        _sculpted_oval_ring(lx, 0.0, 10.8, 7.6, half_w=2.5, z_foot=3.4, z_peak=10.2, rot_deg=(14.0 if i % 2 else -14.0), n_seg=44, n_u=18, name=f"hc_cl{i}")
        for i, lx in enumerate([-38.0, -19.0, 0.0, 19.0, 38.0])
    ])
    # Central barbed diamond bezel + 8 tall punk pyramid spikes
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 12.0, 15.0, 8.4, 10.8, 4.6, 6.2, z_base=2.0, z_skirt=5.4, z_ridge=10.2, z_groove=6.8)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.4, 6.0, z_base=4.5, z_girdle=8.4, z_apex=12.0)
    studs = union_all([
        make_faceted_diamond_gem_mm(sx * bx, sy * 12.8, 4.0, 4.0, z_base=2.5, z_girdle=5.4, z_apex=10.6)
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0) for bx in (26.0, 46.0)
    ])
    flat = clip_flat_back_mm(plate + links + bez + gem + studs)
    brL = _make_clean_underside_bridge(-42.0, 0.0, tun_w=12.0, tun_h=2.8, length=10.0, axis="y", base_embed=1.6)
    brR = brL.mirror([1.0, 0.0, 0.0])
    return apply_mw99_dome_wrap(flat + brL + brR, r_horiz=68.0, r_vert=None, bridges=None, max_edge_mm=2.2)


def c007_p01_hip_chain_links() -> mf.Manifold:
    """Heathcliff thick beveled biker hip-chain links."""
    link = _sculpted_oval_ring(0.0, 0.0, 18.0, 9.0, half_w=3.2, z_foot=1.4, z_peak=6.4, n_seg=48, n_u=18, name="hc_hip_lnk")
    return _ground(link)


def c007_p02_punk_jacket_studs() -> mf.Manifold:
    """Heathcliff razor-faceted pyramid punk jacket studs (flush stitch tunnel)."""
    base = _chamfered_box(18.0, 18.0, 3.6, bevel=0.6, cx=0.0, cy=0.0, z0=0.0)
    pyr = make_faceted_diamond_gem_mm(0.0, 0.0, 9.0, 9.0, z_base=1.8, z_girdle=3.4, z_apex=8.0, rot_deg=45.0)
    full = clip_flat_back(base + pyr, z_min=0.0)
    full = apply_recessed_stitch_tunnel(full, 0.0, 0.0, bar_width=2.8, bar_thick=1.1, tunnel_w=2.1, tunnel_h=1.2, pocket_len=2.2, axis="x")
    return _ground(full)


# ===========================================================================
# 10. C008 — ISHMAEL (Sinner #08 — Pequod Compass, Rope Headband & Astrolabe)
# ===========================================================================
def c008_h01_compass_rose_nameplate() -> mf.Manifold:
    """Numbered '08' nautical compass-rose & ship's helm LCB lapel nameplate."""
    ang = np.linspace(0.0, 2.0 * math.pi, 56, endpoint=False)
    outer = np.column_stack([27.5 * np.cos(ang), 27.5 * np.sin(ang)])
    plaque, z_fl = _beveled_recessed_plaque(outer, z_thick=6.6, rim_w=4.6, recess_d=1.8, bevel=1.2, name="ish_h01")
    num = _extruded_text("08", font_size=20.0, height=3.6, cx=0.0, cy=0.0, z0=z_fl - 0.35, max_w=32.0, max_h=24.0)
    # Sculpted C^2 nautical twisted rope bezel ring!
    rope = _sculpted_rope_ring(0.0, 0.0, 25.0, half_w=3.2, n_twists=20, z_foot=2.0, z_peak=7.8, n_seg=96, n_u=20, name="ish_rope_h01")
    # 8 ship-helm spoke handles & cardinal compass-rose pointers radiating around the wheel!
    spokes = []
    for k in range(8):
        deg = k * 45.0
        rad = math.radians(deg)
        r_tip = 36.5 if k % 2 == 0 else 33.0
        spokes.append(_faceted_radial_spike(23.5, r_tip, deg, base_half_w=3.2 if k % 2 == 0 else 2.5, z_thick=6.2, z_peak=7.8))
        spokes.append(make_domed_bead_mm((r_tip - 2.2) * math.cos(rad), (r_tip - 2.2) * math.sin(rad), 2.6, 2.6, z_base=0.5, z_foot=4.8, z_peak=7.2, n_ang=20, n_rad=7))
    full = clip_flat_back(union_all([plaque, num, rope] + spokes), z_min=0.0)
    full = _apply_brooch_and_magnet(full, 46.0, z_fl)
    return _ground(full)


def c008_h02_curved_pequod_rope_headband() -> mf.Manifold:
    """Curved Pequod whale-harpoon & sailor-rope headband wrapped to adult head dome w/ 3 MW_66 bridges."""
    # Directly inspired by Ishmael's iconic cream knotted sailor-rope headband!
    half_w = 82.0
    xs = np.linspace(-half_w, half_w, 17)
    ys = 9.5 * np.cos(0.5 * math.pi * xs / half_w)

    def _braid_prof(phase_off: float):
        def fn(s: float, u: np.ndarray, w_mm: float) -> np.ndarray:
            tw = 0.55 + 0.45 * np.cos(2.0 * math.pi * 16.0 * s + phase_off + 2.4 * (u - 0.5))
            d = np.abs(2.0 * u - 1.0)
            arch = np.power(np.maximum(0.0, 1.0 - d * d), 0.60)
            return 1.8 + 4.4 * arch * (0.74 + 0.26 * tw)
        return fn

    # Twin interwoven C^2 braided sailor-rope strands (richer 8.2mm profile for dramatic cosplay presence!)
    band_up = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            np.column_stack([xs, ys - 0.8]), np.column_stack([xs, ys + 8.6]),
            _braid_prof(0.0), n_s=96, n_u=22, z_base=-0.8, name="ish_hb_u",
        )
    )
    band_lo = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            np.column_stack([xs, ys - 8.6]), np.column_stack([xs, ys + 0.8]),
            _braid_prof(math.pi), n_s=96, n_u=22, z_base=-0.8, name="ish_hb_l",
        )
    )
    # Central Pequod nautical figure-8 rope-knot medallion + bold crossed barbed whale-harpoon crest!
    knot_l = _sculpted_oval_ring(-13.5, 14.5, 13.5, 9.8, half_w=3.4, z_foot=2.0, z_peak=8.4, rot_deg=18.0, n_seg=48, n_u=18, name="ish_knl")
    knot_r = knot_l.mirror([1.0, 0.0, 0.0])
    # Barbed whale-harpoon spear angling across knot crest (mirrored as crossed harpoons!)
    harp_r = _beveled_bar_2d((-22.0, 0.0), (26.0, 24.0), width=4.6, z_thick=6.8, bevel=0.95, z_base=0.0)
    barb_r = _faceted_radial_spike(14.0, 38.0, 42.0, base_half_w=6.4, z_thick=6.8, z_peak=9.0).translate([2.0, 6.0, 0.0])
    harpoons = mirror_x_union(harp_r + barb_r)
    boss = make_beveled_diamond_bezel_mm(0.0, 14.0, 11.5, 14.0, 8.0, 10.0, 4.4, 5.8, z_base=0.0, z_skirt=2.8, z_ridge=8.8, z_groove=5.6)
    gem = make_faceted_diamond_gem_mm(0.0, 14.0, 4.2, 5.6, z_base=4.0, z_girdle=7.4, z_apex=10.4)
    # Brass rope-whipping grommet bands along left/right temples
    grom_r = union_all([
        _chamfered_box(6.4, 18.6, 7.2, bevel=1.0, cx=gx, cy=9.5 * math.cos(0.5 * math.pi * gx / half_w), z0=0.0)
        for gx in (34.0, 62.0)
    ])
    flat = clip_flat_back_mm(union_all([band_up, band_lo, knot_l, knot_r, harpoons, boss, gem, mirror_x_union(grom_r)]))
    # 3 MW_66 pre-slotted underside wig-clip bridges tucked behind the braided rope band!
    xb = 56.0
    yb = 9.5 * math.cos(0.5 * math.pi * xb / half_w)
    brs = [
        _make_clean_underside_bridge(0.0, 9.5, tun_w=10.4, tun_h=2.6, length=8.8, axis="y", base_embed=1.6),
        _make_clean_underside_bridge(-xb, yb, tun_w=10.4, tun_h=2.6, length=8.8, axis="y", base_embed=1.6),
        _make_clean_underside_bridge(xb, yb, tun_w=10.4, tun_h=2.6, length=8.8, axis="y", base_embed=1.6),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=80.5, r_vert=130.0, bridges=None, max_edge_mm=2.2)


def c008_h03_astrolabe_shield_buckle() -> mf.Manifold:
    """Brass nautical ship-wheel & astrolabe shield-strap buckle w/ projecting turned helm spokes."""
    # Slimmed lateral webbing-slot saddle so the circular ship's-wheel & projecting spokes dominate the 2D silhouette!
    base = _sculpted_belt_buckle_base(92.0, 46.0, z_thick=8.2, slot_w=5.4, slot_h=34.0, corner_chamfer=8.5, slot_x_frac=0.39)
    # Full protruding circular astrolabe drum (Ø66mm) rising proudly above & below the 46mm belt saddle!
    drum_ang = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
    drum = _beveled_poly(np.column_stack([33.0 * np.cos(drum_ang), 33.0 * np.sin(drum_ang)]), z_thick=8.8, bevel=1.5, bot_bevel=0.0, name="ish_ast_drum")
    dial_cut = mf.Manifold.cylinder(3.4, 26.5, 27.5, circular_segments=56).translate([0.0, 0.0, 6.2])
    rope_ring = _sculpted_rope_ring(0.0, 0.0, 29.5, half_w=3.2, n_twists=24, z_foot=4.8, z_peak=10.4, n_seg=96, n_u=20, name="ish_ast_r")
    inner_ring = _sculpted_oval_ring(0.0, 0.0, 16.5, 16.5, half_w=2.2, z_foot=5.8, z_peak=9.2, n_seg=64, n_u=18, fluted=True, name="ish_ast_in")
    # 10 projecting turned brass ship-wheel helm spokes radiating past the perimeter (clear of L/R webbing slots!)
    spoke_degs = (36.0, 63.0, 90.0, 117.0, 144.0, 216.0, 243.0, 270.0, 297.0, 324.0)
    spokes = []
    for deg in spoke_degs:
        rad = math.radians(deg)
        ca, sa = math.cos(rad), math.sin(rad)
        is_card = deg in (90.0, 270.0)
        r_tip = 46.5 if is_card else 43.0
        spokes.append(_faceted_radial_spike(28.0, r_tip, deg, base_half_w=3.6 if is_card else 3.0, z_thick=7.4, z_peak=9.4))
        spokes.append(make_domed_bead_mm((r_tip - 2.6) * ca, (r_tip - 2.6) * sa, 3.2 if is_card else 2.7, 3.2 if is_card else 2.7, z_base=0.6, z_foot=5.8, z_peak=8.8, n_ang=22, n_rad=8))
    # 12 nautical degree ticks around inner compass bezel
    ticks = union_all([
        _chamfered_box(5.2, 1.9, 1.9, bevel=0.32, cx=21.5, cy=0.0, z0=5.8).rotate([0.0, 0.0, k * 30.0])
        for k in range(12)
    ])
    # Sweeping angled alidade pointer bar + raised brass buckler boss
    alidade = _beveled_bar_2d((-23.0, -13.0), (23.0, 13.0), width=5.2, z_thick=3.5, bevel=0.85, z_base=6.2)
    boss = make_domed_bead_mm(0.0, 0.0, 8.8, 8.8, z_base=5.2, z_foot=8.6, z_peak=11.8, n_ang=32, n_rad=10)
    full = clip_flat_back(((base + drum) - dial_cut) + rope_ring + inner_ring + union_all(spokes) + ticks + alidade + boss, z_min=0.0)
    return _ground(full)


def c008_p01_rope_cleat_cuff_clips() -> mf.Manifold:
    """Ishmael nautical double-horn deck-cleat cuff clips."""
    base = _chamfered_box(24.0, 16.0, 4.6, bevel=0.9, cx=0.0, cy=0.0, z0=0.0)
    horn_L = [(-22.0, -2.2), (-10.0, -4.6), (0.0, -5.2), (10.0, -4.6), (22.0, -2.2)]
    horn_R = [(-22.0, 2.2), (-10.0, 4.6), (0.0, 5.2), (10.0, 4.6), (22.0, 2.2)]
    bar = clip_flat_back_mm(
        build_sculpted_ribbon_mm(horn_L, horn_R, prof_baroque_keel(z_foot=2.4, z_peak_fn=6.8, sharpness=0.45), n_s=44, n_u=18, z_base=0.0, name="ish_cleat")
    )
    rivs = mirror_x_union(make_domed_bead_mm(7.5, 0.0, 2.0, 2.0, z_base=3.0, z_foot=6.2, z_peak=7.6, n_ang=18, n_rad=6))
    full = clip_flat_back(base + bar + rivs, z_min=0.0)
    full = apply_recessed_stitch_tunnel(full, 0.0, 0.0, bar_width=3.2, bar_thick=1.2, tunnel_w=2.4, tunnel_h=1.4, pocket_len=2.5, axis="x")
    return _ground(full)


def c008_p02_compass_charm() -> mf.Manifold:
    """Ishmael 8-point mariner's brass compass rose charm."""
    star = make_radial_star_mm(0.0, 0.0, 8, 17.0, 12.0, 5.6, z_base=0.0, z_skirt=2.4, z_valley=4.6, z_apex=6.8)
    ring = _sculpted_oval_ring(0.0, 0.0, 11.5, 11.5, half_w=1.8, z_foot=1.8, z_peak=5.6, n_seg=48, n_u=16, name="ish_cc")
    eye = make_jump_ring_eyelet(0.0, 19.5, outer_r=4.6, hole_r=2.1, z_base=0.0, z_top=4.6, bevel=0.7, n_seg=32)
    full = clip_flat_back(star + ring + eye, z_min=0.0)
    full = apply_magnet_pocket(full, 0.0, 0.0, dia=6.2, depth=1.9)
    return _ground(full)


# ===========================================================================
# 11. C009 — RODION (Sinner #09 — Playing Card, Golden Ruble & Battle-Axe)
# ===========================================================================
def c009_h01_playing_card_nameplate() -> mf.Manifold:
    """Numbered '09' ornate playing-card & gilded-coin LCB lapel nameplate."""
    # Tall baroque scalloped casino playing-card plaque
    hw, hh = 26.5, 35.5
    outer = np.array([
        [-hw + 6.0, -hh], [hw - 6.0, -hh], [hw, -hh + 6.0], [hw, hh - 6.0],
        [hw - 6.0, hh], [-hw + 6.0, hh], [-hw, hh - 6.0], [-hw, -hh + 6.0],
    ], dtype=np.float64)
    plaque, z_fl = _beveled_recessed_plaque(outer, z_thick=6.6, rim_w=5.0, recess_d=1.8, bevel=1.2, name="rod_h01")
    num = _extruded_text("09", font_size=21.5, height=3.6, cx=0.0, cy=0.0, z0=z_fl - 0.35, max_w=32.0, max_h=26.0)
    # Corner poker-diamond gems (top-left & bottom-right) + fluted gilded coin-edge framing arcs!
    d1 = make_faceted_diamond_gem_mm(-16.5, 22.5, 4.2, 6.2, z_base=z_fl - 0.3, z_girdle=6.2, z_apex=8.4)
    d2 = make_faceted_diamond_gem_mm(16.5, -22.5, 4.2, 6.2, z_base=z_fl - 0.3, z_girdle=6.2, z_apex=8.4)
    # Baroque sculpted top & bottom gilded card-crest scrolls
    sc_t = _sculpted_arc(0.0, 18.0, 17.5, 2.8, 1.4, 32.0, 148.0, z_foot=2.0, z_peak=7.6, fluted=True, n_s=48, n_u=20, name="rod_sct")
    sc_b = sc_t.mirror([0.0, 1.0, 0.0])
    # Coin-milled pearl studs along left/right card margins
    pearls = mirror_x_union(union_all([
        make_domed_bead_mm(23.5, py, 2.0, 2.0, z_base=2.0, z_foot=5.8, z_peak=7.4, n_ang=20, n_rad=7)
        for py in (-20.0, -10.0, 0.0, 10.0, 20.0)
    ]))
    full = clip_flat_back(union_all([plaque, num, d1, d2, sc_t, sc_b, pearls]), z_min=0.0)
    full = _apply_brooch_and_magnet(full, 44.0, z_fl)
    return _ground(full)


def c009_h02_battle_axe_ruble_buckle() -> mf.Manifold:
    """Sculpted double-headed battle-axe & golden-ruble belt buckle with flaring silhouette blades."""
    base = _sculpted_belt_buckle_base(82.0, 48.0, z_thick=8.2, slot_w=5.4, slot_h=34.0, corner_chamfer=8.0, slot_x_frac=0.39)
    # Dramatic flaring C^2 double-headed Russian battle-axe crescent blades sweeping PROUDLY past buckle top/bottom!
    blade_r = _sculpted_arc(10.0, 0.0, 38.0, 8.8, 8.8, -68.0, 68.0, z_foot=2.4, z_peak=10.4, n_s=64, n_u=24, sharpness=0.70, name="rod_axe_r")
    shaft = _chamfered_box(8.8, 76.0, 9.2, bevel=1.4, cx=0.0, cy=0.0, z0=0.0)
    spear_t = make_faceted_diamond_gem_mm(0.0, 41.0, 6.2, 10.5, z_base=0.0, z_girdle=6.2, z_apex=9.8)
    spear_b = spear_t.mirror([0.0, 1.0, 0.0])
    # Central scalloped Golden-Ruble coin centerpiece (beaded coin rim + proud 8-pt star!)
    coin_ring = _sculpted_rope_ring(0.0, 0.0, 20.5, half_w=3.0, n_twists=24, z_foot=4.5, z_peak=10.6, n_seg=96, n_u=20, name="rod_ruble")
    coin_disc = make_domed_bead_mm(0.0, 0.0, 18.5, 18.5, z_base=3.0, z_foot=7.8, z_peak=9.6, n_ang=40, n_rad=10)
    coin_star = make_radial_star_mm(0.0, 0.0, 8, 14.5, 10.0, 5.0, z_base=6.0, z_skirt=8.8, z_valley=9.8, z_apex=12.4)
    full = clip_flat_back(base + mirror_x_union(blade_r) + shaft + spear_t + spear_b + coin_ring + coin_disc + coin_star, z_min=0.0)
    return _ground(full)


def c009_h03_baroque_fur_coat_toggle_clasp() -> mf.Manifold:
    """Fur-coat baroque gold toggle-clasp pair (C^2 acanthus escutcheon + turned toggle bar)."""
    # Left & Right sweeping baroque acanthus scroll escutcheon plates
    sc1_r = _make_fluted_scroll_wing(8.0, 4.0, 32.0, 11.5, curl_deg=30.0, z_foot=1.8, z_peak=7.6, n_s=44, n_u=20, name="rod_tg1")
    sc2_r = _make_fluted_scroll_wing(8.0, -4.0, 32.0, 11.5, curl_deg=-30.0, z_foot=1.8, z_peak=7.6, n_s=44, n_u=20, name="rod_tg2")
    # Turned central golden baroque toggle-bar resting proud across center!
    bar_L = [(-22.0, -4.2), (-10.0, -5.8), (0.0, -6.5), (10.0, -5.8), (22.0, -4.2)]
    bar_R = [(-22.0, 4.2), (-10.0, 5.8), (0.0, 6.5), (10.0, 5.8), (22.0, 4.2)]
    toggle = clip_flat_back_mm(
        build_sculpted_ribbon_mm(bar_L, bar_R, prof_baroque_keel(z_foot=2.4, z_peak_fn=8.8, sharpness=0.25), n_s=52, n_u=24, z_base=0.0, name="rod_tbar")
    )
    caps = mirror_x_union(make_domed_bead_mm(23.5, 0.0, 4.4, 5.4, z_base=0.0, z_foot=5.0, z_peak=8.4, n_ang=26, n_rad=9))
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.2, 8.8, z_base=4.0, z_girdle=7.8, z_apex=10.6)
    back = _chamfered_box(52.0, 18.0, 4.4, bevel=0.8, cx=0.0, cy=0.0, z0=0.0)
    full = clip_flat_back(union_all([back, mirror_x_union(sc1_r + sc2_r), toggle, caps, gem]), z_min=0.0)
    full = apply_magnet_pocket(full, 0.0, 0.0, dia=8.2, depth=2.0)
    full = apply_recessed_stitch_tunnel(full, -18.0, 0.0, bar_width=3.2, bar_thick=1.2, tunnel_w=2.4, tunnel_h=1.4, pocket_len=2.2, axis="y")
    full = apply_recessed_stitch_tunnel(full, 18.0, 0.0, bar_width=3.2, bar_thick=1.2, tunnel_w=2.4, tunnel_h=1.4, pocket_len=2.2, axis="y")
    return _ground(full)


def c009_p01_poker_diamond_pins() -> mf.Manifold:
    """Rodion faceted poker-diamond suit lapel pins."""
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 13.0, 17.5, 9.4, 12.8, 5.6, 8.0, z_base=0.0, z_skirt=2.4, z_ridge=5.8, z_groove=3.8)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.4, 7.8, z_base=2.2, z_girdle=4.8, z_apex=7.2)
    full = clip_flat_back(bez + gem, z_min=0.0)
    full = apply_magnet_pocket(full, 0.0, 0.0, dia=6.2, depth=1.9)
    return _ground(full)


def c009_p02_ruble_cuff_medallions() -> mf.Manifold:
    """Rodion milled-edge golden-ruble cuff medallions."""
    ring = _sculpted_rope_ring(0.0, 0.0, 12.2, half_w=2.2, n_twists=18, z_foot=1.8, z_peak=5.8, n_seg=64, n_u=16, name="rod_mc")
    disc = make_domed_bead_mm(0.0, 0.0, 11.2, 11.2, z_base=0.0, z_foot=4.2, z_peak=5.2, n_ang=32, n_rad=8)
    star = make_radial_star_mm(0.0, 0.0, 6, 8.2, 5.8, 3.0, z_base=3.0, z_skirt=4.8, z_valley=5.4, z_apex=6.8)
    full = clip_flat_back(ring + disc + star, z_min=0.0)
    full = apply_recessed_stitch_tunnel(full, 0.0, 0.0, bar_width=3.0, bar_thick=1.2, tunnel_w=2.3, tunnel_h=1.35, pocket_len=2.2, axis="x")
    return _ground(full)


# ===========================================================================
# 12. C010 — DANTE (Executive Manager #10 — 12-Flame Clockwork Crown Headpiece!)
# ===========================================================================
def c010_h01_curved_dante_flame_clock_crown() -> mf.Manifold:
    """
    SHOWSTOPPER: Curved Dante Clockwork Flame-Bezel Watch-Crown Headpiece (`~184 x 168 mm`!)
    - Sculpted concave-fluted forehead headband arch (`178 mm`) w/ 3 hidden `MW_66` wig-clip bridges
    - Grand `108 mm` diameter stepped brass clock dial with exposed 16-tooth clockwork gear ring,
      12 crisp radial Roman/gothic hour markers (`XII, III, VI, IX` extruded via `build123d.Text`!),
      faceted golden clock hands, AND 12 roaring C^2 sculpted flame tongues blazing around the bezel!
    - Gently wrapped onto adult forehead curvature (`r_horiz=86, r_vert=155`) Face-UP (`+Z`)!
    """
    parts: list[mf.Manifold] = []

    # 1. Lower arched forehead crown headband (178 mm wide arc!)
    half_w = 88.0
    xs = np.linspace(-half_w, half_w, 17)
    ys = -46.0 + 11.0 * np.cos(0.5 * math.pi * xs / half_w)
    hw_b = 6.2 - 1.6 * np.abs(xs / half_w)
    band = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            np.column_stack([xs, ys - hw_b]),
            np.column_stack([xs, ys + hw_b]),
            prof_concave_fluted_band(z_foot=2.0, z_rim_in=6.2, z_rim_out=6.4, z_floor=4.6),
            n_s=96, n_u=24, z_base=-0.8, name="dante_hb",
        )
    )
    parts.append(band)

    # Flanking baroque scroll gusset wings bracing the clock dial solidly onto the headband arch
    gus_r = _make_fluted_scroll_wing(22.0, -35.0, 56.0, 12.0, curl_deg=-18.0, z_foot=2.0, z_peak=6.6, n_s=44, n_u=20, name="dante_gus")
    parts.append(mirror_x_union(gus_r))

    # 2. Grand 108 mm Clockwork Watch Dial centered at (0, +16) rising proudly above brow!
    cy_clk = 16.0
    R = 54.0
    Z_clk = 8.4
    z_dial = 4.6

    # Stepped circular turned brass clock case
    prof_c = np.array([
        [0.0, 0.0], [R - 0.5, 0.0], [R, 0.7], [R, Z_clk - 2.2],
        [R + 0.8, Z_clk - 1.6], [R + 0.8, Z_clk - 0.8], [R - 1.6, Z_clk],
        [0.80 * R, Z_clk], [0.76 * R, z_dial], [0.0, z_dial],
    ], dtype=np.float64)
    case = mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(prof_c)]), circular_segments=72).translate([0.0, cy_clk, 0.0])
    parts.append(case)

    # Exposed 16-tooth toothed internal clockwork gearwheel + 4 spokes!
    g_poly = _gear_polygon(16, 0.44 * R, 0.55 * R, tooth_frac=0.45)
    gear = _beveled_poly(g_poly, z_thick=2.0, bevel=0.38, z_base=z_dial - 0.3, bot_bevel=0.0, name="dante_gear").translate([0.0, cy_clk, 0.0])
    ghole = mf.Manifold.cylinder(3.4, 0.30 * R, 0.30 * R, circular_segments=36).translate([0.0, cy_clk, z_dial - 0.5])
    spokes = union_all([
        _chamfered_box(0.84 * R, 2.6, 1.8, bevel=0.35, cx=0.0, cy=0.0, z0=z_dial - 0.2).rotate([0.0, 0.0, k * 45.0]).translate([0.0, cy_clk, 0.0])
        for k in range(4)
    ])
    parts.append((gear - ghole) + spokes)

    # Cardinal bold extruded Roman numerals (XII, III, VI, IX) + 8 gothic dagger hour spikes!
    romans = [("XII", 0.0, 0.65 * R), ("III", 0.65 * R, 0.0), ("VI", 0.0, -0.65 * R), ("IX", -0.65 * R, 0.0)]
    for r_txt, rx, ry in romans:
        parts.append(_extruded_text(r_txt, font_size=9.4, height=2.4, cx=rx, cy=cy_clk + ry, z0=z_dial - 0.25, max_w=16.0, max_h=10.5))
    for k in range(12):
        if k % 3 == 0:
            continue
        deg = k * 30.0
        parts.append(_faceted_radial_spike(0.76 * R, 0.56 * R, deg, base_half_w=2.4, z_thick=2.2, z_peak=2.8, z_base=z_dial - 0.2).translate([0.0, cy_clk, 0.0]))

    # Dramatic faceted golden clock hands (pointing to 10 & 2 o'clock like Dante's ticking head!)
    min_pts = np.array([[-5.0, -1.9], [0.68 * R, -0.55], [0.68 * R, 0.55], [-5.0, 1.9]], dtype=np.float64)
    hr_pts = np.array([[-5.5, -2.5], [0.48 * R, -0.75], [0.48 * R, 0.75], [-5.5, 2.5]], dtype=np.float64)
    min_h = _beveled_poly(min_pts, z_thick=2.2, bevel=0.55, z_base=z_dial + 1.4, bot_bevel=0.0, center_peak_add=0.5, name="d_min").rotate([0.0, 0.0, 32.0]).translate([0.0, cy_clk, 0.0])
    hr_h = _beveled_poly(hr_pts, z_thick=2.4, bevel=0.60, z_base=z_dial + 1.6, bot_bevel=0.0, center_peak_add=0.5, name="d_hr").rotate([0.0, 0.0, 148.0]).translate([0.0, cy_clk, 0.0])
    pinion = make_domed_bead_mm(0.0, cy_clk, 5.2, 5.2, z_base=z_dial - 0.2, z_foot=z_dial + 3.4, z_peak=Z_clk + 1.6, n_ang=28, n_rad=9)
    parts.extend([min_h, hr_h, pinion])

    # 3. Roaring C^2 Sculpted Flame Halo blazing UPWARD & OUTWARD around the clock bezel (zero downward whiskers!)
    for k in range(12):
        deg = k * 30.0
        # Skip bottom band junction (240..300 deg); bridge dial solidly into forehead arch instead!
        if deg == 270.0:
            parts.append(_chamfered_box(28.0, 26.0, 6.2, bevel=1.0, cx=0.0, cy=-34.0, z0=0.0))
            continue
        if deg in (210.0, 240.0, 300.0, 330.0):
            continue
        rad = math.radians(deg)
        is_top = 30.0 <= deg <= 150.0
        f_len = (36.0 if deg == 90.0 else (31.0 if is_top else 22.0)) if (k % 2 == 1 or deg == 90.0) else (27.0 if is_top else 18.0)
        f_w = 13.5 if is_top else 10.5
        curl = 26.0 if math.cos(rad) >= 0.0 else -26.0
        fl = (
            _make_fluted_scroll_wing(R - 4.0, 0.0, f_len, f_w, curl_deg=curl, z_foot=1.8, z_peak=Z_clk + 0.5, n_s=36, n_u=16, name=f"d_fl{k}")
            .rotate([0.0, 0.0, deg])
            .translate([0.0, cy_clk, 0.0])
        )
        parts.append(fl)
    # Extra secondary leaping crown flames between 45..135 deg for lush fiery halo silhouette!
    for deg in (45.0, 75.0, 105.0, 135.0):
        curl = 22.0 if deg < 90.0 else -22.0
        fl2 = (
            _make_fluted_scroll_wing(R - 4.0, 0.0, 24.0, 9.5, curl_deg=curl, z_foot=1.8, z_peak=Z_clk + 0.2, n_s=32, n_u=16, name=f"d_fl2_{int(deg)}")
            .rotate([0.0, 0.0, deg])
            .translate([0.0, cy_clk, 0.0])
        )
        parts.append(fl2)

    # Outer bezel pearl rivets
    for k in range(12):
        a = math.radians(k * 30.0 + 15.0)
        parts.append(make_domed_bead_mm(0.90 * R * math.cos(a), cy_clk + 0.90 * R * math.sin(a), 2.3, 2.3, z_base=z_dial, z_foot=Z_clk - 0.3, z_peak=Z_clk + 1.0, n_ang=18, n_rad=6))

    flat = clip_flat_back_mm(union_all(parts))
    # 3 hidden pre-slotted MW_66 underside wig-clip/headband bridges along forehead arch!
    xb = 58.0
    yb = -46.0 + 11.0 * math.cos(0.5 * math.pi * xb / half_w)
    brs = [
        _make_clean_underside_bridge(0.0, -35.0, tun_w=10.4, tun_h=2.6, length=9.0, axis="y", base_embed=1.6),
        _make_clean_underside_bridge(-xb, yb, tun_w=10.4, tun_h=2.6, length=9.0, axis="y", base_embed=1.6),
        _make_clean_underside_bridge(xb, yb, tun_w=10.4, tun_h=2.6, length=9.0, axis="y", base_embed=1.6),
    ]
    warped = apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=86.0, r_vert=155.0, bridges=None, max_edge_mm=2.5)
    # Clamp strictly <= 220 mm XY if needed while keeping Z crisp
    bb = warped.bounding_box()
    mxy = max(bb[3] - bb[0], bb[4] - bb[1])
    if mxy > 218.0:
        sc = 216.0 / mxy
        warped = warped.scale([sc, sc, 1.0])
    return _ground(warped)


def c010_h02_manager_10_clock_gear_crest() -> mf.Manifold:
    """Executive Manager '10' wide winged golden clock-gear lapel crest."""
    g_poly = _gear_polygon(14, 26.5, 32.5, tooth_frac=0.46)
    gear_base = _beveled_poly(g_poly, z_thick=6.8, bevel=1.1, bot_bevel=0.35, name="dnt_h02_gear")
    bay_cut = mf.Manifold.cylinder(3.2, 20.5, 22.0, circular_segments=56).translate([0.0, 0.0, 4.8])
    z_fl = 4.8
    num = _extruded_text("10", font_size=20.0, height=3.6, cx=0.0, cy=0.0, z0=z_fl - 0.35, max_w=32.0, max_h=22.0)
    # Concentric sculpted brass clock ring + top watch-winder crown finial + wide sweeping double flame wings!
    ring = _sculpted_rope_ring(0.0, 0.0, 22.5, half_w=2.4, n_twists=18, z_foot=3.0, z_peak=7.8, n_seg=72, n_u=18, name="dnt_ring")
    neck = _chamfered_box(8.4, 9.0, 5.8, bevel=0.9, cx=0.0, cy=32.5, z0=0.0)
    bail = make_jump_ring_eyelet(0.0, 39.0, outer_r=6.0, hole_r=2.8, z_base=0.0, z_top=5.8, bevel=0.85, n_seg=36)
    wing_u = _make_fluted_scroll_wing(22.0, 12.0, 30.0, 10.5, curl_deg=32.0, z_foot=1.8, z_peak=7.8, n_s=44, n_u=20, name="dnt_mw1")
    wing_l = _make_fluted_scroll_wing(24.0, -4.0, 24.0, 9.0, curl_deg=12.0, z_foot=1.8, z_peak=7.2, n_s=40, n_u=18, name="dnt_mw2")
    full = clip_flat_back((gear_base - bay_cut) + num + ring + neck + bail + mirror_x_union(wing_u + wing_l), z_min=0.0)
    full = _apply_brooch_and_magnet(full, 50.0, z_fl)
    return _ground(full)


def c010_h03_curved_manager_shoulder_yoke() -> mf.Manifold:
    """Curved ornate LCB Manager overcoat shoulder yoke clasp wrapped onto shoulder dome."""
    import build123d as _bd
    from cosplay_techwear_and_tactical_primitives import _bd_to_manifold as _bd2mf
    hw, hh = 54.0, 24.0
    raw_outer = _ensure_ccw(np.array([
        [-hw + 8.0, -hh], [hw - 8.0, -hh], [hw, -4.0], [hw - 6.0, hh],
        [0.0, hh - 5.0], [-hw + 6.0, hh], [-hw, -4.0],
    ], dtype=np.float64))
    with _bd.BuildPart() as _bp_y:
        with _bd.BuildSketch(_bd.Plane.XY):
            _bd.Polygon(*[(float(p[0]), float(p[1])) for p in raw_outer], align=None)
        _bd.extrude(amount=6.2)
        _te_y = _bp_y.edges().filter_by(lambda e: abs(e.center().Z - 6.2) < 1e-3)
        _bd.chamfer(_te_y, length=1.3)
    base_raw = _bd2mf(_bp_y.part, tol=0.04, ang_tol=0.15, name="dnt_yoke")
    bay_cut = _chamfered_box(84.0, 30.0, 3.0, bevel=0.8, cx=0.0, cy=-2.0, z0=4.5)
    base = base_raw - bay_cut
    # Sculpted double-chevron fluted gold yoke borders (cleanly embedded inside bay, zero coplanar grazes!)
    c_L = [(-38.0, 12.5), (-19.0, 7.2), (0.0, 3.8), (19.0, 7.2), (38.0, 12.5)]
    c_R = [(-38.0, 5.5), (-19.0, 0.2), (0.0, -3.2), (19.0, 0.2), (38.0, 5.5)]
    chev = build_sculpted_ribbon_mm(
        c_L, c_R, prof_concave_fluted_band(z_foot=3.0, z_rim_in=7.8, z_rim_out=7.8, z_floor=5.8),
        n_s=64, n_u=22, z_base=1.2, name="dnt_ychev",
    )
    # Central Manager clock-gear medallion + 4 domed coat studs (strictly X-symmetric, zero coplanar faces!)
    g_poly = _gear_polygon(12, 10.5, 13.8, tooth_frac=0.45)
    gear = _beveled_poly(g_poly, z_thick=6.4, bevel=0.8, z_base=1.5, bot_bevel=0.0, name="dnt_yg")
    boss = make_domed_bead_mm(0.0, 0.0, 6.5, 6.5, z_base=2.0, z_foot=6.8, z_peak=10.2, n_ang=28, n_rad=9)
    studs = mirror_x_union(
        make_domed_bead_mm(32.0, 11.0, 3.0, 3.0, z_base=2.0, z_foot=5.4, z_peak=8.4, n_ang=20, n_rad=7)
        + make_domed_bead_mm(36.0, -11.0, 3.0, 3.0, z_base=2.0, z_foot=5.4, z_peak=8.4, n_ang=20, n_rad=7)
    )
    flat = clip_flat_back_mm(union_all([base, chev, gear, boss, studs]))
    brL = _make_clean_underside_bridge(-32.0, -2.0, tun_w=12.0, tun_h=2.8, length=10.5, axis="y", base_embed=1.6)
    brR = brL.mirror([1.0, 0.0, 0.0])
    return apply_mw99_dome_wrap(flat + brL + brR, r_horiz=74.0, r_vert=145.0, bridges=None, max_edge_mm=2.4)


def c010_p01_clock_hand_cufflinks() -> mf.Manifold:
    """Dante miniature round clock-hand cufflinks (flush stitch tunnel)."""
    R = 14.0
    prof = np.array([[0.0, 0.0], [R, 0.0], [R, 4.4], [R - 1.2, 5.6], [0.76 * R, 5.6], [0.72 * R, 4.0], [0.0, 4.0]], dtype=np.float64)
    case = mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(prof)]), circular_segments=48)
    h1 = _beveled_bar_2d((-2.0, 0.0), (8.5, 0.0), width=2.0, z_thick=1.8, bevel=0.35, z_base=3.8).rotate([0.0, 0.0, 35.0])
    h2 = _beveled_bar_2d((-2.0, 0.0), (6.5, 0.0), width=2.2, z_thick=1.9, bevel=0.35, z_base=3.9).rotate([0.0, 0.0, 145.0])
    hub = make_domed_bead_mm(0.0, 0.0, 2.6, 2.6, z_base=3.0, z_foot=5.2, z_peak=6.6, n_ang=20, n_rad=7)
    full = clip_flat_back(case + h1 + h2 + hub, z_min=0.0)
    full = apply_recessed_stitch_tunnel(full, 0.0, 0.0, bar_width=3.2, bar_thick=1.2, tunnel_w=2.4, tunnel_h=1.4, pocket_len=2.4, axis="x")
    return _ground(full)


def c010_p02_clockwork_chain_fob_links() -> mf.Manifold:
    """Dante ornate beveled clockwork watch-fob chain links."""
    ring = _sculpted_oval_ring(0.0, 0.0, 14.5, 7.8, half_w=2.5, z_foot=1.4, z_peak=5.4, n_seg=48, n_u=16, fluted=True, name="dnt_fob")
    pip = make_domed_bead_mm(0.0, 7.8, 2.2, 2.2, z_base=1.0, z_foot=4.8, z_peak=6.2, n_ang=18, n_rad=6)
    return _ground(clip_flat_back(ring + pip + pip.mirror([0.0, 1.0, 0.0]), z_min=0.0))


# ===========================================================================
# 13. C011 — SINCLAIR (Sinner #11 — Twin-World Split Diamond & Halberd Motif)
# ===========================================================================
def c011_h01_split_diamond_nameplate() -> mf.Manifold:
    """Numbered '11' elongated gothic twin-world split-diamond LCB lapel nameplate."""
    outer = np.array([
        [0.0, 44.0], [-17.5, 20.0], [-26.0, 0.0], [-17.5, -20.0],
        [0.0, -44.0], [17.5, -20.0], [26.0, 0.0], [17.5, 20.0],
    ], dtype=np.float64)
    plaque, z_fl = _beveled_recessed_plaque(outer, z_thick=6.6, rim_w=4.8, recess_d=1.8, bevel=1.3, name="sin_h01")
    num = _extruded_text("11", font_size=21.0, height=3.6, cx=0.0, cy=0.0, z0=z_fl - 0.35, max_w=26.0, max_h=24.0)
    # Contrasting twin-world rim: sculpted fluted sunburst arc on Left (-X), stepped dark bevel rail on Right (+X)!
    arc_light = _sculpted_arc(6.0, 0.0, 28.0, 2.5, 2.5, 114.0, 246.0, z_foot=2.0, z_peak=7.8, fluted=True, n_s=48, n_u=22, name="sin_lt")
    arc_dark = _sculpted_arc(-6.0, 0.0, 28.0, 2.7, 1.4, -66.0, 66.0, z_foot=2.0, z_peak=7.8, fluted=False, n_s=48, n_u=22, sharpness=0.72, name="sin_dk")
    # Towering top & bottom faceted twin-world spire star tips + side pearls
    st_t = make_orthogonal_4pt_star_mm(0.0, 38.5, 5.5, 11.5, 6.0, 2.0, 2.0, z_base=1.0, z_skirt=4.8, z_valley=6.4, z_apex=8.8)
    st_b = st_t.mirror([0.0, 1.0, 0.0])
    beads = union_all([
        make_domed_bead_mm(px, py, 2.3, 2.3, z_base=2.0, z_foot=5.8, z_peak=7.6, n_ang=22, n_rad=8)
        for px, py in [(-22.5, 0.0), (22.5, 0.0), (-13.5, 17.5), (13.5, -17.5)]
    ])
    full = clip_flat_back(union_all([plaque, num, arc_light, arc_dark, st_t, st_b, beads]), z_min=0.0)
    full = _apply_brooch_and_magnet(full, 40.0, z_fl)
    return _ground(full)


def c011_h02_halberd_crescent_brooch() -> mf.Manifold:
    """Sculpted halberd-crescent collar brooch (sweeping axe crescent + vertical spear spire)."""
    # Vertical sculpted spear-shaft & lancehead
    shaft_L = [(-2.6, -28.0), (-3.2, -5.0), (-5.2, 16.0), (-1.2, 34.0)]
    shaft_R = [(2.6, -28.0), (3.2, -5.0), (5.2, 16.0), (1.2, 34.0)]
    lance = clip_flat_back_mm(
        build_sculpted_ribbon_mm(shaft_L, shaft_R, prof_baroque_keel(z_foot=1.8, z_peak_fn=7.8, sharpness=0.68), n_s=52, n_u=22, z_base=-0.8, name="sin_lance")
    )
    # Sweeping razor-beveled C^2 halberd crescent axe-blade on right (+X) w/ openwork twin cheek struts!
    axe_blade = _sculpted_arc(2.0, 2.0, 26.5, 7.2, 7.2, -62.0, 62.0, z_foot=1.8, z_peak=7.6, n_s=56, n_u=24, sharpness=0.70, name="sin_axe")
    axe_strut_u = _beveled_bar_2d((2.0, 8.5), (23.0, 14.5), width=5.4, z_thick=5.6, bevel=0.95, z_base=0.0)
    axe_strut_l = _beveled_bar_2d((2.0, -4.5), (23.0, -10.5), width=5.4, z_thick=5.6, bevel=0.95, z_base=0.0)
    axe_neck = axe_strut_u + axe_strut_l
    # Pointed armor-piercing fluke counter-spike on left (-X)
    fluke = _make_fluted_scroll_wing(4.0, 2.0, 30.0, 10.5, curl_deg=-22.0, z_foot=1.8, z_peak=7.4, n_s=44, n_u=20, name="sin_fluke").mirror([1.0, 0.0, 0.0])
    # Central beveled diamond bezel + faceted gem + collar rivets
    bez = make_beveled_diamond_bezel_mm(0.0, 2.0, 11.5, 14.5, 8.2, 10.5, 4.6, 6.0, z_base=0.0, z_skirt=2.6, z_ridge=8.4, z_groove=5.0)
    gem = make_faceted_diamond_gem_mm(0.0, 2.0, 4.4, 5.8, z_base=3.2, z_girdle=6.8, z_apex=9.8)
    rivs = union_all([
        make_domed_bead_mm(px, py, 2.3, 2.3, z_base=1.0, z_foot=5.2, z_peak=7.4, n_ang=20, n_rad=7)
        for px, py in [(0.0, -24.0), (14.5, 11.5), (14.5, -7.5), (-14.0, 2.0)]
    ])
    back = _chamfered_box(22.0, 20.0, 4.4, bevel=0.8, cx=0.0, cy=2.0, z0=0.0)
    full = clip_flat_back(union_all([back, lance, axe_blade, axe_neck, fluke, bez, gem, rivs]), z_min=0.0)
    full = _apply_brooch_and_magnet(full, 42.0, 4.4, cx=0.0, cy=2.0)
    return _ground(full)


def c011_h03_curved_school_coat_buckle() -> mf.Manifold:
    """Curved leather school-coat strap buckle wrapped gently onto torso curvature w/ 2 strap bridges."""
    base = _sculpted_belt_buckle_base(86.0, 48.0, z_thick=6.8, slot_w=5.0, slot_h=30.0, corner_chamfer=7.5, slot_x_frac=0.38)
    # Sculpted C^2 twin-world curved ribbon crest sweeping across center bar
    rib = _sculpted_arc(0.0, -22.0, 32.0, 3.6, 3.6, 48.0, 132.0, z_foot=3.5, z_peak=8.2, fluted=True, n_s=48, n_u=20, name="sin_cb1")
    rib2 = rib.mirror([0.0, 1.0, 0.0])
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 11.0, 14.0, 7.8, 10.0, 4.4, 5.8, z_base=2.0, z_skirt=5.6, z_ridge=8.6, z_groove=6.0)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.2, 5.6, z_base=4.5, z_girdle=7.4, z_apex=9.8)
    pins = union_all([
        make_domed_bead_mm(sx * 24.0, sy * 16.5, 2.4, 2.4, z_base=3.0, z_foot=6.4, z_peak=8.0, n_ang=20, n_rad=7)
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)
    ])
    flat = clip_flat_back_mm(union_all([base, rib, rib2, bez, gem, pins]))
    brL = _make_clean_underside_bridge(-22.0, 0.0, tun_w=12.0, tun_h=2.8, length=10.0, axis="y", base_embed=1.6)
    brR = _make_clean_underside_bridge(22.0, 0.0, tun_w=12.0, tun_h=2.8, length=10.0, axis="y", base_embed=1.6)
    return apply_mw99_dome_wrap(flat + brL + brR, r_horiz=115.0, r_vert=None, bridges=None, max_edge_mm=2.4)


def c011_p01_delicate_collar_tips() -> mf.Manifold:
    """Sinclair delicate twin-point academy collar tips (click-in pinch clip slot)."""
    poly = np.array([[-15.0, 12.0], [15.0, 12.0], [10.0, -4.0], [0.0, -14.0], [-10.0, -4.0]], dtype=np.float64)
    body = _beveled_poly(poly, z_thick=4.6, bevel=1.0, bot_bevel=0.3, center_peak_add=0.5, name="sin_col")
    star = make_orthogonal_4pt_star_mm(0.0, 1.0, 5.0, 7.5, 6.5, 1.8, 1.8, z_base=2.4, z_skirt=4.4, z_valley=5.0, z_apex=6.4)
    rivs = mirror_x_union(make_domed_bead_mm(7.2, 6.5, 1.8, 1.8, z_base=2.0, z_foot=4.4, z_peak=5.6, n_ang=18, n_rad=6))
    full = clip_flat_back(body + star + rivs, z_min=0.0)
    full = apply_click_in_clip_slot(full, cx=0.0, cy=2.5, tang_w=5.8, tang_h=2.1, slot_depth_y=10.0, z_floor=1.15, open_dir="+y")
    return _ground(full)


def c011_p02_academy_cuff_buttons() -> mf.Manifold:
    """Sinclair split-crest academy cuff buttons (flush stitch tunnel)."""
    disc = make_domed_bead_mm(0.0, 0.0, 10.0, 10.0, z_base=0.0, z_foot=3.2, z_peak=5.0, n_ang=32, n_rad=9)
    cross = make_orthogonal_4pt_star_mm(0.0, 0.0, 7.6, 7.6, 7.6, 2.2, 2.2, z_base=2.0, z_skirt=4.4, z_valley=5.0, z_apex=6.2)
    full = clip_flat_back(disc + cross, z_min=0.0)
    full = apply_recessed_stitch_tunnel(full, 0.0, 0.0, bar_width=2.8, bar_thick=1.1, tunnel_w=2.1, tunnel_h=1.2, pocket_len=2.1, axis="x")
    return _ground(full)


# ===========================================================================
# 14. C012 — OUTIS (Sinner #12 — Smoke-War Pocket Watch, Chevrons & Olive Laurel)
# ===========================================================================
def c012_h01_military_chevron_nameplate() -> mf.Manifold:
    """Numbered '12' military-chevron & olive-sprig LCB lapel nameplate."""
    outer = np.array([
        [-36.0, 24.0], [36.0, 24.0], [38.0, 6.0], [26.0, -14.0],
        [0.0, -27.5], [-26.0, -14.0], [-38.0, 6.0],
    ], dtype=np.float64)
    plaque, z_fl = _beveled_recessed_plaque(outer, z_thick=6.8, rim_w=5.0, recess_d=1.8, bevel=1.25, name="out_h01")
    num = _extruded_text("12", font_size=20.0, height=3.6, cx=0.0, cy=5.5, z0=z_fl - 0.35, max_w=34.0, max_h=20.0)
    # Twin stacked military rank chevrons sculpted along lower point
    chevs = []
    for y_off in (-11.0, -17.5):
        c_pts = np.array([[0.0, y_off - 4.5], [-16.0, y_off + 3.5], [-13.5, y_off + 6.5], [0.0, y_off - 0.5], [13.5, y_off + 6.5], [16.0, y_off + 3.5]], dtype=np.float64)
        chevs.append(_beveled_poly(c_pts, z_thick=2.4, bevel=0.55, z_base=z_fl - 0.3, bot_bevel=0.0, name="out_ch"))
    # Flanking sculpted C^2 Greek olive-laurel leaves embracing the left/right edges!
    leaf_u = build_laurel_leaf_blade(length_mm=19.0, width_mm=7.8, z_peak=7.6)
    sprig_r = union_all([
        leaf_u.rotate([0.0, 0.0, -28.0]).translate([24.5, 4.0, 0.0]),
        leaf_u.scale([0.85, 0.85, 0.96]).rotate([0.0, 0.0, -52.0]).translate([21.0, -6.5, 0.0]),
        make_domed_bead_mm(29.0, 15.0, 2.3, 2.3, z_base=2.0, z_foot=5.8, z_peak=7.6, n_ang=20, n_rad=7),
    ])
    full = clip_flat_back(union_all([plaque, num, mirror_x_union(sprig_r)] + chevs), z_min=0.0)
    full = _apply_brooch_and_magnet(full, 62.0, z_fl, cy=3.0)
    return _ground(full)


def c012_h02_smoke_war_pocket_watch_fob() -> mf.Manifold:
    """Ornate Smoke-War military officer pocket-watch fob (`roman_gear` + sculpted olive-wreath bezel!)."""
    # Start with proven museum-grade roman_gear pocket watch, centered with bottom at Z=0
    watch = make_pocket_watch_or_clock_dial(
        dia_mm=54.0, z_thick=9.2, style="roman_gear", include_hands=True, with_top_bail=True, mount="magnet"
    )
    # Note watch is centered in XY including top bail, so watch dial center is slightly below Y=0!
    # Measure exact dial center offset: dial radius=27, bail top is at y_neck+12+6.4 = 25.8+18.4 = +44.2, bot = -27.0 => shift_y = -(44.2-27.0)/2 = -8.6
    bb = watch.bounding_box()
    cy_dial = bb[1] + 27.0
    # Sculpted Greek olive-laurel wreath embracing the lower 240 deg of the watch bezel (Odyssey motif!)
    leaf_u = build_laurel_leaf_blade(length_mm=17.5, width_mm=7.2, z_peak=8.2)
    wreath_r = []
    for deg in (-68.0, -34.0, 0.0, 34.0):
        rad = math.radians(deg)
        lx = 27.2 * math.cos(rad)
        ly = cy_dial + 27.2 * math.sin(rad)
        # Tangent pointing up along watch rim
        wreath_r.append(leaf_u.rotate([0.0, 0.0, deg - 8.0]).translate([lx, ly, 0.0]))
        wreath_r.append(make_domed_bead_mm(25.2 * math.cos(rad), cy_dial + 25.2 * math.sin(rad), 2.3, 2.3, z_base=3.0, z_foot=7.4, z_peak=9.6, n_ang=20, n_rad=7))
    knot = make_faceted_diamond_gem_mm(0.0, cy_dial - 27.5, 5.2, 4.2, z_base=0.0, z_girdle=5.8, z_apex=8.4)
    full = clip_flat_back(watch + mirror_x_union(union_all(wreath_r)) + knot, z_min=0.0)
    return _ground(full)


def c012_h03_curved_officer_medal_rack() -> mf.Manifold:
    """Curved olive-laurel & bar officer chest medal rack wrapped to chest curvature w/ 2 hidden bridges."""
    # Upper 3-slot ribbed campaign-ribbon service bar plaque
    bar_plate = _chamfered_box(94.0, 22.0, 6.0, bevel=1.2, cx=0.0, cy=12.0, z0=0.0)
    # 3 recessed ribbed campaign ribbon blocks with raised vertical weave grooves
    rib_blocks = []
    for bx in (-28.5, 0.0, 28.5):
        rib_blocks.append(_chamfered_box(24.5, 14.5, 2.0, bevel=0.45, cx=bx, cy=12.0, z0=5.4))
        for rx in (-7.0, 0.0, 7.0):
            rib_blocks.append(_chamfered_box(2.0, 13.0, 1.4, bevel=0.3, cx=bx + rx, cy=12.0, z0=6.8))
    # Lower curved olive-laurel branch sweeping beneath the ribbon rack + 5-point officer star!
    branch_L = [(-44.0, -4.0), (-22.0, -12.0), (0.0, -14.5), (22.0, -12.0), (44.0, -4.0)]
    branch_R = [(-44.0, 1.5), (-22.0, -6.0), (0.0, -8.5), (22.0, -6.0), (44.0, 1.5)]
    branch = clip_flat_back_mm(
        build_sculpted_ribbon_mm(branch_L, branch_R, prof_baroque_keel(z_foot=1.8, z_peak_fn=6.4, sharpness=0.52), n_s=64, n_u=20, z_base=-0.8, name="out_br")
    )
    leaf_u = build_laurel_leaf_blade(length_mm=18.5, width_mm=7.6, z_peak=6.8)
    leaves_r = union_all([
        leaf_u.rotate([0.0, 0.0, -62.0 + 10.0 * i]).translate([14.0 + 11.5 * i, -12.0 + 3.2 * i, 0.0])
        for i in range(3)
    ])
    # Solid central suspender tab + 5-point officer commander medal star!
    tab = _chamfered_box(18.0, 18.0, 5.2, bevel=0.8, cx=0.0, cy=0.0, z0=0.0)
    star = make_radial_star_mm(0.0, -11.5, 5, 14.5, 14.5, 6.2, z_base=0.0, z_skirt=3.2, z_valley=5.8, z_apex=8.8)
    flat = clip_flat_back_mm(union_all([bar_plate, branch, tab, star, mirror_x_union(leaves_r)] + rib_blocks))
    brL = _make_clean_underside_bridge(-28.0, 12.0, tun_w=12.0, tun_h=2.8, length=10.0, axis="y", base_embed=1.6)
    brR = _make_clean_underside_bridge(28.0, 12.0, tun_w=12.0, tun_h=2.8, length=10.0, axis="y", base_embed=1.6)
    return apply_mw99_dome_wrap(flat + brL + brR, r_horiz=135.0, r_vert=None, bridges=None, max_edge_mm=2.4)


def c012_p01_officer_shoulder_epaulets() -> mf.Manifold:
    """Outis trench-coat officer shoulder epaulet slides with twin chevrons & star pip."""
    poly = np.array([[-32.0, -12.0], [22.0, -12.0], [32.0, 0.0], [22.0, 12.0], [-32.0, 12.0]], dtype=np.float64)
    body, z_fl = _beveled_recessed_plaque(poly, z_thick=5.8, rim_w=3.2, recess_d=1.4, bevel=0.95, name="out_ep")
    star = make_radial_star_mm(16.0, 0.0, 5, 6.5, 6.5, 2.8, z_base=z_fl - 0.2, z_skirt=5.2, z_valley=5.8, z_apex=7.2)
    bars = union_all([_chamfered_box(3.2, 16.0, 2.0, bevel=0.4, cx=bx, cy=0.0, z0=z_fl - 0.2) for bx in (-16.0, -8.5)])
    full = clip_flat_back(body + star + bars, z_min=0.0)
    full = apply_recessed_stitch_tunnel(full, -12.0, 0.0, bar_width=3.2, bar_thick=1.2, tunnel_w=2.4, tunnel_h=1.4, pocket_len=2.5, axis="y")
    full = apply_recessed_stitch_tunnel(full, 12.0, 0.0, bar_width=3.2, bar_thick=1.2, tunnel_w=2.4, tunnel_h=1.4, pocket_len=2.5, axis="y")
    return _ground(full)


def c012_p02_smoke_war_belt_buckle() -> mf.Manifold:
    """Outis Smoke-War military tactical garrison buckle (Cobra frame + olive-chevron shield)."""
    base = make_tactical_qr_buckle(webbing_w_mm=30.0, style="cobra", z_thick=8.4, part="frame_onepiece")
    chev = _chamfered_box(16.0, 9.0, 3.6, bevel=0.45, cx=0.0, cy=-2.0, z0=5.0)
    pip = make_radial_star_mm(0.0, -2.0, 5, 4.8, 4.8, 2.1, z_base=5.5, z_skirt=8.4, z_valley=9.0, z_apex=10.2)
    return _ground(clip_flat_back(base + chev + pip, z_min=0.0))


# ===========================================================================
# 15. C013 — GREGOR (Sinner #13 — G-Corp Dog Tags & Golden-Apple Veteran Medal)
# ===========================================================================
def c013_h01_gcorp_dogtag_nameplate() -> mf.Manifold:
    """Numbered '13' G-Corp overlapping dog-tag LCB lapel nameplate."""
    # Rear offset backing dog-tag angled slightly (-10 deg) behind primary vertical tag!
    def _stadium(w: float, h: float) -> np.ndarray:
        r = 0.5 * w
        st = max(2.0, h - 2.0 * r)
        pts = [(r * math.cos(a), 0.5 * st + r * math.sin(a)) for a in np.linspace(0.0, math.pi, 24)]
        pts += [(r * math.cos(a), -0.5 * st + r * math.sin(a)) for a in np.linspace(math.pi, 2.0 * math.pi, 24)]
        return _ensure_ccw(np.asarray(pts, dtype=np.float64))

    tag_bg = _beveled_poly(_stadium(36.0, 62.0), z_thick=5.2, bevel=0.95, name="grg_bg").rotate([0.0, 0.0, -28.0]).translate([14.0, -3.5, 0.0])
    tag_fg, z_fl = _beveled_recessed_plaque(_stadium(38.0, 66.0), z_thick=6.8, rim_w=4.4, recess_d=1.8, bevel=1.1, name="grg_fg")
    tag_fg = tag_fg.translate([-8.0, 0.0, 0.0])
    num = _extruded_text("13", font_size=20.0, height=3.6, cx=-8.0, cy=4.0, z0=z_fl - 0.35, max_w=28.0, max_h=22.0)
    # Sculpted rolled silencer cord border hugging the front tag + dramatic claw-slash diagonal groove!
    rim_cord = _sculpted_oval_ring(-8.0, 0.0, 17.5, 31.0, half_w=2.2, z_foot=3.0, z_peak=7.8, n_seg=72, n_u=18, name="grg_cord")
    # 2 stamped G-Corp identification relief bars below "13"
    bar1 = _chamfered_box(20.0, 2.6, 1.8, bevel=0.35, cx=-8.0, cy=-12.5, z0=z_fl - 0.2)
    bar2 = _chamfered_box(14.0, 2.6, 1.8, bevel=0.35, cx=-8.0, cy=-17.5, z0=z_fl - 0.2)
    # Reinforced top chain eyelet + diagonal claw-slash across rear tag!
    eye = make_jump_ring_eyelet(-8.0, 35.5, outer_r=5.4, hole_r=2.5, z_base=0.0, z_top=6.2, bevel=0.85, n_seg=36)
    slash = _chamfered_box(28.0, 2.2, 2.0, bevel=0.3, cx=0.0, cy=0.0, z0=4.2).rotate([0.0, 0.0, 36.0]).translate([18.0, -10.0, 0.0])
    full = clip_flat_back(((tag_bg - slash) + tag_fg + num + rim_cord + bar1 + bar2 + eye), z_min=0.0)
    full = _apply_brooch_and_magnet(full, 44.0, z_fl, cx=-4.0, cy=0.0)
    return _ground(full)


def c013_h02_golden_apple_cracked_brooch() -> mf.Manifold:
    """Sculpted Golden-Apple & cracked-medal veteran chest brooch."""
    # Upper pleated military ribbon drape header (C^2 fluted ribbon + top gold bar!)
    top_bar = _chamfered_box(42.0, 7.2, 6.6, bevel=1.2, cx=0.0, cy=32.0, z0=0.0)
    drape_L = [(-17.0, 30.0), (-15.5, 21.0), (-13.0, 12.0)]
    drape_R = [(17.0, 30.0), (15.5, 21.0), (13.0, 12.0)]
    drape = clip_flat_back_mm(
        build_sculpted_ribbon_mm(drape_L, drape_R, prof_concave_fluted_band(z_foot=2.0, z_rim_in=6.4, z_rim_out=6.4, z_floor=4.6), n_s=44, n_u=24, z_base=0.0, name="grg_drape")
    )
    # Veteran star pip centered on ribbon drape
    v_star = make_radial_star_mm(0.0, 22.0, 5, 7.2, 7.2, 3.0, z_base=3.0, z_skirt=5.8, z_valley=6.6, z_apex=8.2)
    # Sculpted Golden-Apple medallion below (high-domed twin-lobe apple body + stem + laurel leaves!)
    apple_l = make_domed_bead_mm(-6.2, -11.0, 18.5, 21.5, z_base=0.0, z_foot=3.2, z_peak=9.8, n_ang=44, n_rad=14)
    apple_r = make_domed_bead_mm(6.2, -11.0, 18.5, 21.5, z_base=0.0, z_foot=3.2, z_peak=9.8, n_ang=44, n_rad=14)
    apple = apple_l + apple_r
    # Dramatic jagged crack-line carved right down the Golden Apple face!
    crack_segs = [
        _beveled_bar_2d((0.0, 8.0), (-3.5, -2.0), width=2.4, z_thick=4.2, bevel=0.5, z_base=6.6),
        _beveled_bar_2d((-3.5, -2.0), (3.5, -13.0), width=2.6, z_thick=4.2, bevel=0.5, z_base=6.6),
        _beveled_bar_2d((3.5, -13.0), (-2.0, -25.0), width=2.2, z_thick=4.2, bevel=0.5, z_base=6.6),
        _beveled_bar_2d((-3.5, -2.0), (-11.0, -7.5), width=1.8, z_thick=3.8, bevel=0.4, z_base=6.8),
    ]
    apple_cracked = apple - union_all(crack_segs)
    # Sculpted stem & twin botanical leaves crowning the Golden Apple!
    stem = _beveled_bar_2d((0.0, 6.0), (2.5, 16.0), width=3.8, z_thick=6.4, bevel=0.8, z_base=0.0)
    leaf_u = build_laurel_leaf_blade(length_mm=20.0, width_mm=9.2, z_peak=7.6)
    leaf_r = leaf_u.rotate([0.0, 0.0, -56.0]).translate([2.0, 6.5, 0.0])
    leaf_l = leaf_u.scale([0.82, 0.82, 0.94]).rotate([0.0, 0.0, 56.0]).translate([-2.0, 6.5, 0.0])
    # Outer veteran medal rope ring framing the Golden Apple
    ring = _sculpted_rope_ring(0.0, -11.0, 25.5, half_w=2.8, n_twists=20, z_foot=1.8, z_peak=7.6, n_seg=84, n_u=18, name="grg_mring")
    full = clip_flat_back(union_all([top_bar, drape, v_star, apple_cracked, stem, leaf_r, leaf_l, ring]), z_min=0.0)
    full = _apply_brooch_and_magnet(full, 44.0, 4.6, cy=-6.0)
    return _ground(full)


def c013_h03_veteran_double_bar_buckle() -> mf.Manifold:
    """Military veteran cinched field-harness double-bar belt buckle (78x44mm)."""
    base = _sculpted_belt_buckle_base(78.0, 44.0, z_thick=8.6, slot_w=5.0, slot_h=30.0, corner_chamfer=4.5, slot_x_frac=0.39)
    bay = _chamfered_box(40.0, 26.0, 2.8, bevel=0.7, cx=0.0, cy=0.0, z0=6.4)
    # Twin vertical knurled steel roller bars + central horizontal veteran rank bar
    r1 = mf.Manifold.cylinder(30.0, 3.6, 3.6, circular_segments=28).rotate([90.0, 0.0, 0.0]).translate([-11.0, 15.0, 6.4])
    r2 = mf.Manifold.cylinder(30.0, 3.6, 3.6, circular_segments=28).rotate([90.0, 0.0, 0.0]).translate([11.0, 15.0, 6.4])
    knurls = union_all([
        mf.Manifold.cylinder(2.0, 4.2, 4.2, circular_segments=24).rotate([90.0, 0.0, 0.0]).translate([rx, ky + 1.0, 6.4])
        for rx in (-11.0, 11.0) for ky in (-9.0, -4.0, 4.0, 9.0)
    ])
    h_bar = _chamfered_box(30.0, 7.2, 3.8, bevel=0.85, cx=0.0, cy=0.0, z0=6.2)
    # Center veteran medallion boss + 5-pt star
    med_ring = _sculpted_oval_ring(0.0, 0.0, 8.4, 8.4, half_w=2.0, z_foot=6.2, z_peak=10.6, n_seg=48, n_u=16, name="grg_hb_r")
    med_star = make_radial_star_mm(0.0, 0.0, 5, 7.0, 7.0, 3.0, z_base=6.0, z_skirt=9.2, z_valley=10.0, z_apex=11.8)
    # Sculpted curved military grip bumpers on top/bottom rims + 4 corner hex rivets
    bumper_t = _sculpted_arc(0.0, -28.0, 48.0, 2.6, 2.6, 66.0, 114.0, z_foot=4.0, z_peak=9.4, fluted=True, n_s=44, n_u=20, name="grg_bt")
    bumper_b = bumper_t.mirror([0.0, 1.0, 0.0])
    bolts = union_all([
        _hex_bolt_boss(sx * 24.5, sy * 16.5, 2.3, 5.0, 9.4)
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)
    ])
    full = clip_flat_back((base - bay) + r1 + r2 + knurls + h_bar + med_ring + med_star + bumper_t + bumper_b + bolts, z_min=0.0)
    return _ground(full)


def c013_p01_stamped_gcorp_dog_tags() -> mf.Manifold:
    """Gregor stamped G-Corp veteran military dog tags (`G-13` raised stamp)."""
    tag = make_dog_tag_or_keychain_fob(w_mm=28.0, h_mm=48.0, style="dog_tag", z_thick=4.2)
    bb = tag.bounding_box()
    z_top = bb[5]
    # Emboss crisp "G13" veteran unit stamp on lower face
    stamp = _extruded_text("G13", font_size=7.4, height=1.35, cx=0.0, cy=-10.0, z0=z_top - 1.2, max_w=18.0)
    return _ground(clip_flat_back(tag + stamp, z_min=0.0))


def c013_p02_tattered_coat_strap_clips() -> mf.Manifold:
    """Gregor field-coat tactical tension strap clips."""
    base = _sculpted_belt_buckle_base(44.0, 26.0, z_thick=6.4, slot_w=4.4, slot_h=16.5, corner_chamfer=4.0, slot_x_frac=0.35)
    riv = _hex_bolt_boss(0.0, 0.0, 3.0, 3.5, 7.4)
    return _ground(clip_flat_back(base + riv, z_min=0.0))


# ===========================================================================
# 16. Complete 13-Character Series Specifications (`C001`–`C013`)
# ===========================================================================
def get_mw115_character_specs() -> list[dict[str, Any]]:
    lcb_btn_part = lambda uid="P03", qty=6: {
        "id": uid,
        "slug": "LCB_Corporate_Gear_Coat_Button",
        "qty": qty,
        "zone": "LCB Overcoat / Vest Front Placket",
        "mount": "Flush Z=0 recessed sew-in stitch-bar tunnel",
        "plate_group": "main",
        "shared_utility": True,
        "builder": build_lcb_standard_coat_button,
    }
    lcb_id_part = lambda uid="P04": {
        "id": uid,
        "slug": "LCB_Employee_ID_Lanyard_Frame",
        "qty": 1,
        "zone": "Chest Pocket / Neck Lanyard (CR80 54x86mm)",
        "mount": "Top beveled 16.5mm lanyard slot + rear thumb push-out",
        "plate_group": "accent",
        "shared_utility": True,
        "builder": build_lcb_standard_id_card_holder,
    }
    collar_clip_part = lambda uid="P04": {
        "id": uid,
        "slug": "Click_In_Collar_Pinch_Clip",
        "qty": 2,
        "zone": "Collar Tip Interior Fastener",
        "mount": "Flat-print support-free spring pinch clip (100% infill)",
        "plate_group": "accent",
        "infill_override": "100%",
        "shared_utility": True,
        "builder": build_shared_collar_pinch_clip,
    }

    return [
        # --- C001 YI SANG (#01) ---
        {
            "code": "C001",
            "slug": "Yi_Sang",
            "name": "Yi Sang (Sinner #01 - LCB Base)",
            "palette": ("#D8B154", "#282E3A"),
            "notes": "Canonical **LCB Sinner #01 Yi Sang** base uniform hardware: shattered-mirror `'01'` lapel nameplate, crow-wing mirror cravat brooch, League-of-Nine calligraphy scroll buckle, collar tips + click-in pinch clips, LCB gold-gear coat buttons, and CR80 employee ID lanyard frame.",
            "parts": [
                {"id": "H01", "slug": "Sinner01_Shattered_Mirror_Lapel_Nameplate", "qty": 1, "hero": True, "zone": "Left Coat Lapel", "mount": "Recessed brooch bar-pin bay + Ø8x2mm magnet pocket", "plate_group": "main", "builder": c001_h01_mirror_nameplate},
                {"id": "H02", "slug": "Mirror_Shard_Crow_Wing_Cravat_Brooch", "qty": 1, "hero": True, "symmetric": True, "zone": "Necktie / Cravat Center", "mount": "Recessed brooch bar-pin bay + Ø8x2mm magnet pocket", "plate_group": "main", "builder": c001_h02_crow_wing_cravat_brooch},
                {"id": "H03", "slug": "League_Of_Nine_Calligraphy_Scroll_Buckle", "qty": 1, "hero": True, "zone": "Waist Belt Center", "mount": "Dual beveled 38mm webbing slots", "plate_group": "main", "builder": c001_h03_calligraphy_scroll_buckle},
                {"id": "P01", "slug": "Mirror_Shard_Collar_Tips", "qty": 2, "zone": "Shirt / Coat Collar Points", "mount": "Hidden click-in pinch-clip tunnel", "plate_group": "main", "builder": c001_p01_mirror_collar_tips},
                collar_clip_part("P02"),
                lcb_btn_part("P03", qty=6),
                lcb_id_part("P04"),
            ],
        },
        # --- C002 FAUST (#02) ---
        {
            "code": "C002",
            "slug": "Faust",
            "name": "Faust (Sinner #02 - LCB Base)",
            "palette": ("#D8B154", "#DCE2EC"),
            "notes": "Canonical **LCB Sinner #02 Faust** base uniform hardware: alchemical-hex `'02'` lapel nameplate, Mephistopheles homunculus-flask collar clasp, shoulder-curved scholar overcoat epaulet buckle, geometric sleeve cufflinks, hairpins, and LCB coat buttons.",
            "parts": [
                {"id": "H01", "slug": "Sinner02_Alchemical_Hex_Lapel_Nameplate", "qty": 1, "hero": True, "zone": "Left Coat Lapel", "mount": "Recessed brooch bar-pin bay + Ø8x2mm magnet pocket", "plate_group": "main", "builder": c002_h01_alchemical_hex_nameplate},
                {"id": "H02", "slug": "Mephistopheles_Flask_Filigree_Collar_Clasp", "qty": 1, "hero": True, "symmetric": True, "zone": "High Collar / Throat", "mount": "Recessed brooch bar-pin bay + Ø8x2mm magnet pocket", "plate_group": "main", "builder": c002_h02_mephistopheles_flask_clasp},
                {"id": "H03", "slug": "Curved_Scholar_Overcoat_Epaulet_Buckle", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Overcoat Shoulders (Curved)", "mount": "2 hidden pre-slotted underside strap bridges (r=72/140mm)", "plate_group": "main", "builder": c002_h03_curved_scholar_epaulet_buckle},
                {"id": "P01", "slug": "Alchemical_Hex_Sleeve_Cufflinks", "qty": 2, "zone": "Coat Sleeve Cuffs", "mount": "Flush Z=0 recessed sew-in stitch-bar tunnel", "plate_group": "accent", "builder": c002_p01_hex_sleeve_cufflinks},
                {"id": "P02", "slug": "Alchemical_Lance_Bar_Hairpins", "qty": 2, "zone": "Side Hair / Wig", "mount": "Recessed rear hair-clip tunnel", "plate_group": "accent", "builder": c002_p02_alchemical_hairpins},
                lcb_btn_part("P03", qty=6),
            ],
        },
        # --- C003 DON QUIXOTE (#03) ---
        {
            "code": "C003",
            "slug": "Don_Quixote",
            "name": "Don Quixote (Sinner #03 - LCB Base)",
            "palette": ("#E6B83E", "#B83232"),
            "notes": "Canonical **LCB Sinner #03 Don Quixote** base uniform hardware: knight-shield `'03'` lapel nameplate, ankle-curved Rocinante winged-sneaker boot-wing clip pair, Fixer fan-club pin-cluster chest medallion, lance-banner clasp, sneaker lace buckles, and LCB buttons.",
            "parts": [
                {"id": "H01", "slug": "Sinner03_Knight_Shield_Lapel_Nameplate", "qty": 1, "hero": True, "zone": "Left Jacket Lapel", "mount": "Recessed brooch bar-pin bay + Ø8x2mm magnet pocket", "plate_group": "main", "builder": c003_h01_knight_shield_nameplate},
                {"id": "H02", "slug": "Curved_Rocinante_Boot_Wing_Clip_Pair", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "zone": "Rocinante Sneaker Ankle Collars (Curved)", "mount": "2 hidden underside shoelace/strap bridges (r=58mm)", "plate_group": "main", "builder": c003_h02_curved_rocinante_boot_wings},
                {"id": "H03", "slug": "Fixer_Fanclub_Pin_Cluster_Medallion", "qty": 1, "hero": True, "zone": "Right Chest / Lapel Cluster", "mount": "Recessed brooch bar-pin bay + Ø8x2mm magnet pocket", "plate_group": "accent", "builder": c003_h03_fixer_fanclub_medallion},
                {"id": "P01", "slug": "Lance_Banner_Ribbon_Sash_Clasp", "qty": 1, "zone": "Waist Harness / Banner Sash", "mount": "Dual beveled 23mm webbing slots", "plate_group": "main", "builder": c003_p01_lance_banner_clasp},
                {"id": "P02", "slug": "Rocinante_Sneaker_Lace_Buckles", "qty": 2, "zone": "Rocinante Shoe Laces", "mount": "Dual beveled lace pass-through slots", "plate_group": "accent", "builder": c003_p02_rocinante_shoe_buckles},
                lcb_btn_part("P03", qty=6),
            ],
        },
        # --- C004 RYOSHU (#04) ---
        {
            "code": "C004",
            "slug": "Ryoshu",
            "name": "Ryoshu (Sinner #04 - LCB Base)",
            "palette": ("#C93232", "#262830"),
            "notes": "Canonical **LCB Sinner #04 Ryoshu** base uniform hardware: jagged mokko-gata katana-tsuba `'04'` nameplate, ornate Odachi tsuba sword-sling shoulder clasp, spider-thread art-frame belt buckle, engraved cigarette-case belt fob, katana collar clips, and LCB coat buttons.",
            "parts": [
                {"id": "H01", "slug": "Sinner04_Katana_Tsuba_Lapel_Nameplate", "qty": 1, "hero": True, "zone": "Left Coat Lapel", "mount": "Recessed brooch bar-pin bay + Ø8x2mm magnet pocket", "plate_group": "main", "builder": c004_h01_tsuba_nameplate},
                {"id": "H02", "slug": "Odachi_Tsuba_Sword_Sling_Shoulder_Clasp", "qty": 1, "hero": True, "symmetric": True, "zone": "Shoulder Sword-Sling Harness", "mount": "Dual beveled 25mm sling slots + Ø8x2mm magnet pocket", "plate_group": "main", "builder": c004_h02_odachi_tsuba_shoulder_clasp},
                {"id": "H03", "slug": "Spider_Thread_Art_Frame_Belt_Buckle", "qty": 1, "hero": True, "zone": "Waist Belt Center", "mount": "Dual beveled 38mm webbing slots", "plate_group": "main", "builder": c004_h03_spider_thread_art_buckle},
                {"id": "P01", "slug": "Engraved_Cigarette_Case_Belt_Fob", "qty": 1, "zone": "Hip Belt Charm Drop", "mount": "Top reinforced jump-ring bail + rear Ø8x2mm magnet pocket", "plate_group": "accent", "builder": c004_p01_cigarette_case_fob},
                {"id": "P02", "slug": "Katana_Edge_Collar_Clips", "qty": 2, "zone": "White Shirt Collar Points", "mount": "Hidden click-in pinch-clip tunnel", "plate_group": "accent", "builder": c004_p02_katana_collar_clips},
                lcb_btn_part("P03", qty=6),
                collar_clip_part("P04"),
            ],
        },
        # --- C005 MEURSAULT (#05) ---
        {
            "code": "C005",
            "slug": "Meursault",
            "name": "Meursault (Sinner #05 - LCB Base)",
            "palette": ("#B4BDC8", "#2B3444"),
            "notes": "Canonical **LCB Sinner #05 Meursault** base uniform hardware: brutalist iron-rivet `'05'` lapel nameplate, forearm-curved armored N-Corp/LCB segmented gauntlet carapace, heavy industrial twin-prong steel belt buckle, hex-bolt cufflinks, shoulder strap clamps, and LCB coat buttons.",
            "parts": [
                {"id": "H01", "slug": "Sinner05_Iron_Rivet_Lapel_Nameplate", "qty": 1, "hero": True, "zone": "Left Vest Lapel", "mount": "Recessed brooch bar-pin bay + Ø8x2mm magnet pocket", "plate_group": "main", "builder": c005_h01_iron_rivet_nameplate},
                {"id": "H02", "slug": "Curved_Armored_Forearm_Gauntlet_Plate", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Right Forearm Armor Carapace (Curved)", "mount": "2 heavy 25mm underside forearm strap bridges (r=48mm)", "plate_group": "main", "builder": c005_h02_curved_forearm_gauntlet},
                {"id": "H03", "slug": "Industrial_Twin_Prong_Steel_Belt_Buckle", "qty": 1, "hero": True, "zone": "Waist Garrison Belt", "mount": "Dual beveled 40mm belt slots", "plate_group": "main", "builder": c005_h03_twin_prong_belt_buckle},
                {"id": "P01", "slug": "Heavy_Hex_Bolt_Cufflinks", "qty": 2, "zone": "Shirt Sleeve Cuffs", "mount": "Flush Z=0 recessed sew-in stitch-bar tunnel", "plate_group": "accent", "builder": c005_p01_hex_bolt_cufflinks},
                {"id": "P02", "slug": "Armored_Shoulder_Strap_Clamps", "qty": 2, "zone": "Vest Shoulder Straps", "mount": "Dual beveled 18mm webbing keeper slots", "plate_group": "accent", "builder": c005_p02_shoulder_strap_clamps},
                lcb_btn_part("P03", qty=6),
            ],
        },
        # --- C006 HONG LU (#06) ---
        {
            "code": "C006",
            "slug": "Hong_Lu",
            "name": "Hong Lu (Sinner #06 - LCB Base)",
            "palette": ("#48B8A8", "#D8B154"),
            "notes": "Canonical **LCB Sinner #06 Hong Lu** base uniform hardware: octagonal cloud-jade `'06'` lapel nameplate, sculpted turquoise jade-eye tassel pendant, ornate aristocratic hairpin & collar frog clasp, carved jade hem drops, silk belt clasps, and LCB coat buttons.",
            "parts": [
                {"id": "H01", "slug": "Sinner06_Cloud_Jade_Lapel_Nameplate", "qty": 1, "hero": True, "zone": "Left Coat Lapel", "mount": "Recessed brooch bar-pin bay + Ø8x2mm magnet pocket", "plate_group": "main", "builder": c006_h01_cloud_jade_nameplate},
                {"id": "H02", "slug": "Turquoise_Jade_Eye_Tassel_Pendant", "qty": 1, "hero": True, "symmetric": True, "zone": "Chest / Waist Pendant Drop", "mount": "Top bail + 3 bottom tassel eyelets + rear Ø8x2mm magnet pocket", "plate_group": "main", "builder": c006_h02_jade_eye_tassel_pendant},
                {"id": "H03", "slug": "Aristocratic_Hairpin_Collar_Frog_Clasp", "qty": 1, "hero": True, "symmetric": True, "zone": "Hair Tie / Coat Collar Frog", "mount": "Recessed center hair-clip tunnel + twin flush stitch tunnels", "plate_group": "accent", "builder": c006_h03_aristocratic_hairpin_frog_clasp},
                {"id": "P01", "slug": "Carved_Jade_Hem_Drop_Charms", "qty": 4, "zone": "Coat Hem / Ribbon Tassels", "mount": "Top reinforced jump-ring eyelet (bail only)", "plate_group": "main", "builder": c006_p01_jade_hem_drops},
                {"id": "P02", "slug": "Aristocratic_Silk_Belt_Clasps", "qty": 2, "zone": "Waist Sash / Coat Straps", "mount": "Dual beveled 20mm sash slots", "plate_group": "accent", "builder": c006_p02_silk_belt_clasps},
                lcb_btn_part("P03", qty=6),
            ],
        },
        # --- C007 HEATHCLIFF (#07) ---
        {
            "code": "C007",
            "slug": "Heathcliff",
            "name": "Heathcliff (Sinner #07 - LCB Base)",
            "palette": ("#B8BEC8", "#5A3E68"),
            "notes": "Canonical **LCB Sinner #07 Heathcliff** base uniform hardware: barbed-chain `'07'` lapel nameplate, sculpted `'REVENGE'` chained-bat biker belt buckle, neck-curved punk chained collar clasp, chunky hip-chain links, pyramid jacket studs, and LCB coat buttons.",
            "parts": [
                {"id": "H01", "slug": "Sinner07_Barbed_Chain_Lapel_Nameplate", "qty": 1, "hero": True, "zone": "Left Chest / Pocket", "mount": "Recessed brooch bar-pin bay + Ø8x2mm magnet pocket", "plate_group": "main", "builder": c007_h01_barbed_chain_nameplate},
                {"id": "H02", "slug": "Revenge_Chained_Bat_Biker_Belt_Buckle", "qty": 1, "hero": True, "zone": "Waist Belt Center", "mount": "Dual beveled 40mm belt slots", "plate_group": "main", "builder": c007_h02_revenge_bat_belt_buckle},
                {"id": "H03", "slug": "Curved_Punk_Chained_Collar_Clasp", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "zone": "Shirt Collar / Choker Band (Curved)", "mount": "2 hidden underside collar-strap bridges (r=68mm)", "plate_group": "main", "builder": c007_h03_curved_punk_collar_clasp},
                {"id": "P01", "slug": "Heavy_Hip_Chain_Curb_Links", "qty": 8, "zone": "Trouser Hip Chain Swag", "mount": "Closed oval curb chain ring link", "plate_group": "accent", "builder": c007_p01_hip_chain_links},
                {"id": "P02", "slug": "Pyramid_Punk_Jacket_Studs", "qty": 8, "zone": "Coat Shoulders / Belt", "mount": "Flush Z=0 recessed sew-in stitch-bar tunnel", "plate_group": "accent", "builder": c007_p02_punk_jacket_studs},
                lcb_btn_part("P03", qty=6),
            ],
        },
        # --- C008 ISHMAEL (#08) ---
        {
            "code": "C008",
            "slug": "Ishmael",
            "name": "Ishmael (Sinner #08 - LCB Base)",
            "palette": ("#D49A3A", "#C45A28"),
            "notes": "Canonical **LCB Sinner #08 Ishmael** base uniform hardware: ship's-helm compass-rose `'08'` lapel nameplate, head-dome-curved Pequod whale-harpoon & sailor-rope headband, brass nautical astrolabe shield-strap buckle, rope-cleat cuff clips, mariner's compass charm, and LCB buttons.",
            "parts": [
                {"id": "H01", "slug": "Sinner08_Compass_Rose_Lapel_Nameplate", "qty": 1, "hero": True, "zone": "Left Jacket Lapel", "mount": "Recessed brooch bar-pin bay + Ø8x2mm magnet pocket", "plate_group": "main", "builder": c008_h01_compass_rose_nameplate},
                {"id": "H02", "slug": "Curved_Pequod_Harpoon_Rope_Headband", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "zone": "Crown / Hairband (Adult Head Dome)", "mount": "3 pre-slotted MW_66 underside wig-clip bridges (r=80.5/130mm)", "plate_group": "main", "builder": c008_h02_curved_pequod_rope_headband},
                {"id": "H03", "slug": "Brass_Astrolabe_Shield_Strap_Buckle", "qty": 1, "hero": True, "zone": "Waist / Buckler Strap", "mount": "Dual beveled 34mm webbing slots", "plate_group": "main", "builder": c008_h03_astrolabe_shield_buckle},
                {"id": "P01", "slug": "Nautical_Rope_Cleat_Cuff_Clips", "qty": 2, "zone": "Jacket Cuffs", "mount": "Flush Z=0 recessed sew-in stitch-bar tunnel", "plate_group": "accent", "builder": c008_p01_rope_cleat_cuff_clips},
                {"id": "P02", "slug": "Mariners_Compass_Rose_Charm", "qty": 1, "zone": "Belt / Pocket Drop", "mount": "Top reinforced jump-ring bail + rear Ø6x2mm magnet pocket", "plate_group": "accent", "builder": c008_p02_compass_charm},
                lcb_btn_part("P03", qty=6),
                lcb_id_part("P04"),
            ],
        },
        # --- C009 RODION (#09) ---
        {
            "code": "C009",
            "slug": "Rodion",
            "name": "Rodion (Sinner #09 - LCB Base)",
            "palette": ("#E0B44A", "#8E202C"),
            "notes": "Canonical **LCB Sinner #09 Rodion** base uniform hardware: playing-card & gilded-coin `'09'` lapel nameplate, sculpted double-headed battle-axe & golden-ruble belt buckle, baroque fur-coat gold toggle-clasp pair, poker-diamond lapel pins, golden-ruble cuff medallions, and LCB coat buttons.",
            "parts": [
                {"id": "H01", "slug": "Sinner09_Playing_Card_Coin_Nameplate", "qty": 1, "hero": True, "zone": "Left Coat Lapel", "mount": "Recessed brooch bar-pin bay + Ø8x2mm magnet pocket", "plate_group": "main", "builder": c009_h01_playing_card_nameplate},
                {"id": "H02", "slug": "Battle_Axe_Golden_Ruble_Belt_Buckle", "qty": 1, "hero": True, "symmetric": True, "zone": "Waist Belt Center", "mount": "Dual beveled 38mm belt slots", "plate_group": "main", "builder": c009_h02_battle_axe_ruble_buckle},
                {"id": "H03", "slug": "Baroque_Fur_Coat_Gold_Toggle_Clasp", "qty": 2, "hero": True, "symmetric": True, "zone": "Fur-Trim Overcoat Front Closure", "mount": "Center Ø8x2mm magnet pocket + twin flush stitch tunnels", "plate_group": "main", "builder": c009_h03_baroque_fur_coat_toggle_clasp},
                {"id": "P01", "slug": "Poker_Diamond_Suit_Lapel_Pins", "qty": 2, "zone": "Collar / Coat Lapels", "mount": "Flush rear Ø6x2mm magnet pocket", "plate_group": "accent", "builder": c009_p01_poker_diamond_pins},
                {"id": "P02", "slug": "Golden_Ruble_Cuff_Medallions", "qty": 2, "zone": "Overcoat Sleeve Cuffs", "mount": "Flush Z=0 recessed sew-in stitch-bar tunnel", "plate_group": "accent", "builder": c009_p02_ruble_cuff_medallions},
                lcb_btn_part("P03", qty=6),
            ],
        },
        # --- C010 DANTE (#10 — EXECUTIVE MANAGER) ---
        {
            "code": "C010",
            "slug": "Dante",
            "name": "Dante (Executive Manager #10 - LCB Base)",
            "palette": ("#D8A83C", "#A82428"),
            "notes": "Canonical **LCB Executive Manager #10 Dante** uniform hardware: wearable forehead-curved 12-flame Roman-numeral clockwork crown headpiece (`H01`, 3 `MW_66` wig-clip bridges!), golden `'10'` clock-gear lapel crest, shoulder-curved Manager overcoat yoke clasp, clock-hand cufflinks, fob chain links, and LCB coat buttons.",
            "flagged": [
                {
                    "name": "Full 360-Deg Clock-Head Helmet",
                    "print_qty": 1,
                    "ref_file": "01_dante_direct_dante_standing.jpg",
                    "crop_frac": (0.05, 0.0, 0.95, 0.42),
                    "reason": "Full enclosed 360-deg head-encasing clockwork helmet requires multi-shell ergonomic ventilation/visibility lens engineering; lightweight open-face wearable Flame-Clock Watch-Crown Headpiece is fully included as H01!",
                }
            ],
            "parts": [
                {"id": "H01", "slug": "Curved_Dante_Flame_Clock_Watch_Crown", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "zone": "Forehead Crown Headpiece (Curved Dome)", "mount": "3 pre-slotted MW_66 underside wig-clip bridges (r=86/155mm)", "plate_group": "main", "builder": c010_h01_curved_dante_flame_clock_crown},
                {"id": "H02", "slug": "Manager10_Golden_Clock_Gear_Lapel_Crest", "qty": 1, "hero": True, "zone": "Crimson Manager Coat Lapel", "mount": "Recessed brooch bar-pin bay + Ø8x2mm magnet pocket", "plate_group": "main", "builder": c010_h02_manager_10_clock_gear_crest},
                {"id": "H03", "slug": "Curved_Manager_Overcoat_Shoulder_Yoke_Clasp", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Crimson Overcoat Shoulders (Curved)", "mount": "2 hidden underside strap bridges (r=74/145mm)", "plate_group": "accent", "builder": c010_h03_curved_manager_shoulder_yoke},
                {"id": "P01", "slug": "Clock_Hand_Dial_Cufflinks", "qty": 2, "zone": "Manager Sleeve Cuffs", "mount": "Flush Z=0 recessed sew-in stitch-bar tunnel", "plate_group": "main", "builder": c010_p01_clock_hand_cufflinks},
                {"id": "P02", "slug": "Clockwork_Watch_Fob_Chain_Links", "qty": 6, "zone": "Coat Lapel / Waist Fob Chain", "mount": "Closed beveled watch-fob chain ring link", "plate_group": "accent", "builder": c010_p02_clockwork_chain_fob_links},
                lcb_btn_part("P03", qty=6),
            ],
        },
        # --- C011 SINCLAIR (#11) ---
        {
            "code": "C011",
            "slug": "Sinclair",
            "name": "Sinclair (Sinner #11 - LCB Base)",
            "palette": ("#D8B85C", "#38424F"),
            "notes": "Canonical **LCB Sinner #11 Sinclair** base uniform hardware: twin-world split-diamond `'11'` lapel nameplate, sculpted halberd-crescent collar brooch, torso-curved leather school-coat strap buckle, delicate collar tips + click-in pinch clips, academy cuff buttons, and LCB coat buttons.",
            "parts": [
                {"id": "H01", "slug": "Sinner11_Twin_World_Split_Diamond_Nameplate", "qty": 1, "hero": True, "zone": "Left Blazer Lapel", "mount": "Recessed brooch bar-pin bay + Ø8x2mm magnet pocket", "plate_group": "main", "builder": c011_h01_split_diamond_nameplate},
                {"id": "H02", "slug": "Halberd_Crescent_Collar_Brooch", "qty": 1, "hero": True, "zone": "Collar / Necktie Clasp", "mount": "Recessed brooch bar-pin bay + Ø8x2mm magnet pocket", "plate_group": "main", "builder": c011_h02_halberd_crescent_brooch},
                {"id": "H03", "slug": "Curved_School_Coat_Leather_Strap_Buckle", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Chest / Waist Coat Strap (Curved)", "mount": "Dual 30mm webbing slots + 2 underside keeper bridges (r=115mm)", "plate_group": "main", "builder": c011_h03_curved_school_coat_buckle},
                {"id": "P01", "slug": "Academy_Twin_Point_Collar_Tips", "qty": 2, "zone": "Shirt Collar Points", "mount": "Hidden click-in pinch-clip tunnel", "plate_group": "accent", "builder": c011_p01_delicate_collar_tips},
                {"id": "P02", "slug": "Academy_Split_Crest_Cuff_Buttons", "qty": 4, "zone": "Blazer Sleeve Cuffs", "mount": "Flush Z=0 recessed sew-in stitch-bar tunnel", "plate_group": "accent", "builder": c011_p02_academy_cuff_buttons},
                lcb_btn_part("P03", qty=6),
                collar_clip_part("P04"),
            ],
        },
        # --- C012 OUTIS (#12) ---
        {
            "code": "C012",
            "slug": "Outis",
            "name": "Outis (Sinner #12 - LCB Base)",
            "palette": ("#C8A84C", "#3A4638"),
            "notes": "Canonical **LCB Sinner #12 Outis** base uniform hardware: military-chevron & olive-sprig `'12'` lapel nameplate, ornate Smoke-War olive-wreath officer pocket watch fob, chest-curved olive-laurel & bar officer medal rack, trench-coat shoulder epaulets, military garrison belt buckle, and LCB buttons.",
            "parts": [
                {"id": "H01", "slug": "Sinner12_Military_Chevron_Lapel_Nameplate", "qty": 1, "hero": True, "zone": "Left Trench-Coat Lapel", "mount": "Recessed brooch bar-pin bay + Ø8x2mm magnet pocket", "plate_group": "main", "builder": c012_h01_military_chevron_nameplate},
                {"id": "H02", "slug": "Smoke_War_Olive_Officer_Pocket_Watch_Fob", "qty": 1, "hero": True, "zone": "Chest Harness / Hip Watch Fob", "mount": "Top reinforced chain bail + rear Ø8x2mm magnet pocket", "plate_group": "main", "builder": c012_h02_smoke_war_pocket_watch_fob},
                {"id": "H03", "slug": "Curved_Olive_Laurel_Officer_Medal_Rack", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Left Breast Military Ribbon Rack (Curved)", "mount": "2 hidden underside ribbon/brooch bridges (r=135mm)", "plate_group": "main", "builder": c012_h03_curved_officer_medal_rack},
                {"id": "P01", "slug": "Trench_Coat_Officer_Shoulder_Epaulets", "qty": 2, "zone": "Trench-Coat Shoulders", "mount": "Twin flush Z=0 recessed sew-in stitch tunnels", "plate_group": "accent", "builder": c012_p01_officer_shoulder_epaulets},
                {"id": "P02", "slug": "Smoke_War_Garrison_Belt_Buckle", "qty": 1, "zone": "Waist Trench Belt", "mount": "Dual beveled 30mm tactical webbing slots", "plate_group": "accent", "builder": c012_p02_smoke_war_belt_buckle},
                lcb_btn_part("P03", qty=6),
            ],
        },
        # --- C013 GREGOR (#13) ---
        {
            "code": "C013",
            "slug": "Gregor",
            "name": "Gregor (Sinner #13 - LCB Base)",
            "palette": ("#B89854", "#4E4836"),
            "notes": "Canonical **LCB Sinner #13 Gregor** base uniform hardware: G-Corp overlapping dog-tag `'13'` lapel nameplate, sculpted Golden-Apple & cracked-medal veteran chest brooch, military veteran double-bar belt buckle, stamped `'G13'` dog tags, tattered-coat strap clips, and LCB buttons. Complex organic chitinous insectoid right arm is properly flagged for manual sculpt (0 Tripo).",
            "flagged": [
                {
                    "name": "Organic Chitinous Insect Right Arm",
                    "print_qty": 1,
                    "ref_file": "02_gregor_direct_lcb_standing.png",
                    "crop_frac": (0.0, 0.28, 0.56, 0.86),
                    "reason": "Complex organic asymmetric chitinous insect limb anatomy with serrated mantis claw (G-Corp Metamorphosis) — excluded from parametric CAD for museum-grade quality (0 Tripo).",
                }
            ],
            "parts": [
                {"id": "H01", "slug": "Sinner13_GCorp_DogTag_Lapel_Nameplate", "qty": 1, "hero": True, "zone": "Left Coat Lapel", "mount": "Recessed brooch bar-pin bay + Ø8x2mm magnet pocket", "plate_group": "main", "builder": c013_h01_gcorp_dogtag_nameplate},
                {"id": "H02", "slug": "Golden_Apple_Cracked_Veteran_Brooch", "qty": 1, "hero": True, "zone": "Veteran Chest Ribbon Medal", "mount": "Recessed brooch bar-pin bay + Ø8x2mm magnet pocket", "plate_group": "main", "builder": c013_h02_golden_apple_cracked_brooch},
                {"id": "H03", "slug": "Veteran_Double_Bar_Field_Belt_Buckle", "qty": 1, "hero": True, "symmetric": True, "zone": "Field Waist Belt", "mount": "Dual beveled 38mm webbing slots", "plate_group": "main", "builder": c013_h03_veteran_double_bar_buckle},
                {"id": "P01", "slug": "Stamped_GCorp_Veteran_Dog_Tags", "qty": 2, "zone": "Neck Ball-Chain Pendant", "mount": "Top reinforced chain eyelet (bail only)", "plate_group": "accent", "builder": c013_p01_stamped_gcorp_dog_tags},
                {"id": "P02", "slug": "Tattered_Coat_Tactical_Strap_Clips", "qty": 2, "zone": "Field-Coat Cuffs & Straps", "mount": "Dual beveled 16.5mm webbing slots", "plate_group": "accent", "builder": c013_p02_tattered_coat_strap_clips},
                lcb_btn_part("P03", qty=6),
            ],
        },
    ]


# ===========================================================================
# 17. CLI Entrypoint (Pull Refs -> Build All 13 Kits -> Index -> Distinctness)
# ===========================================================================
def main() -> None:
    parser = argparse.ArgumentParser(description="MW_115 Limbus Company Complete 13-Character CAD Pipeline (C001-C013)")
    parser.add_argument("--pull-refs-only", action="store_true", help="Only download canonical refs + proof sheet and exit")
    parser.add_argument("--skip-refs", action="store_true", help="Skip reference download (assumes 01_Reference_Photos already verified)")
    parser.add_argument("--only", nargs="+", default=None, help="Restrict build to specific character codes (e.g. C001 C010)")
    parser.add_argument("--no-blender", action="store_true", help="Skip Blender 5.2 renders (fast CAD/3MF debug)")
    parser.add_argument("--no-strict", action="store_true", help="Do not abort on QA gate failure")
    args = parser.parse_args()

    t_start = time.time()
    only_set = {c.strip().upper() for c in args.only} if args.only else None

    if not args.skip_refs:
        queries = get_mw115_ref_queries()
        if only_set:
            queries = [q for q in queries if q.code.upper() in only_set]
        proof_out = Path(tempfile.gettempdir()) / "mw115_limbus_refs_proof.png"
        res = pull_series_references(SERIES_CODE, queries, proof_out=proof_out, max_imgs_per_char=4)
        n_ok = sum(1 for v in res.values() if v.get("downloaded", 0) > 0)
        print(f"\n[REFS] MW_115 Canonical References Verified: {n_ok}/{len(queries)} | Proof: {proof_out}", flush=True)
        if args.pull_refs_only:
            return

    specs = get_mw115_character_specs()
    if only_set:
        specs = [s for s in specs if s["code"].upper() in only_set]

    built: list[dict[str, Any]] = []
    for sp in specs:
        man = run_series_character_build(
            SERIES_CODE,
            sp,
            render_blender=not args.no_blender,
            write_listing=True,
            strict_qa=not args.no_strict,
            rebuild_series_index_after=False,
        )
        built.append(man)

    series_root = get_series_root(SERIES_CODE)
    idx_md = rebuild_series_index(SERIES_CODE)
    dist = audit_series_distinctness(series_root)
    print(f"\n{'='*78}", flush=True)
    print(f"[MW_115 SUMMARY] Built {len(built)} character packs in {time.time() - t_start:.1f}s", flush=True)
    print(f"[INDEX] Updated {idx_md}", flush=True)
    print(
        f"[DISTINCTNESS] passed={dist['passed']} | chars={dist['characters_scanned']} | "
        f"heroes={dist['heroes_scanned']} | duplicates={len(dist['duplicates'])}",
        flush=True,
    )
    if not dist["passed"]:
        for dup in dist["duplicates"]:
            print(f"  [DUP ERROR] {dup}", flush=True)
        sys.exit(2)


if __name__ == "__main__":
    main()
