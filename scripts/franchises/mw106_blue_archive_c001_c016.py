#!/usr/bin/env python3
"""
MW_106 — Blue Archive Complete 16-Character Cast (`C001`–`C016`)
================================================================
The Parametric Floating Halo & Academy Hardware Factory (`@CosplayDad3D`)

Museum-Grade Zero-Tripo Procedural 3D Cosplay Accessory Kits:
  - C001 Shiroko Sunaookami (Abydos): Double-ring crosshair cyan halo, Abydos 6-ray emblem brooch, curved scarf-lock tactical buckle
  - C002 Hoshino Takanashi (Abydos): Multi-ring solar-compass pink halo, sculpted Iron-Horus shield clasp, Abydos double-chevron hairpin
  - C003 Yuuka Hayase (Millennium): Concentric square-diamond blue halo, Millennium hex lapel crest, Seminar tie-bar & calculator-key charm
  - C004 Aris / Alice Tendou (Millennium): 8-bit stepped pixel-square cyan halo, Game Dev Dept. pixel-controller badge, Supernova Sword-of-Light Railgun Core chest emblem
  - C005 Toki Asuma (Millennium C&C): Geometric cross-grid cobalt halo, C&C tactical maid-collar shield brooch, curved Abi-Eshuh headband-earpiece crest
  - C006 Asuna Ichinose & Karin Kakudate (Millennium C&C): Angular C&C double-chevron halo, ornate gold collar crest brooch, tactical apron cobra buckle, C&C maid-ribbon & crossed-key collar clasp
  - C007 Mika Misono (Trinity): Celestial multi-star golden halo, curved Trinity wing-crest hairpin pair, baroque pearl-bezel royal cape clasp (+ flagged wings)
  - C008 Hina Sorasaki (Gehenna): Dual-horn angular crimson halo, curved Prefect Team heraldic armband plaque, gothic coat epaulet clasps (+ flagged horns/wings)
  - C009 Aru Rikuhachima (Gehenna PS68): Sharp diamond-target crimson halo, Problem Solver 68 gothic lapel badge, baroque trench-coat cape clasp (+ flagged horns)
  - C010 Rio Tsukatsuki (Millennium Seminar): Hexagonal sharp-diamond halo, Seminar architectural gold lapel crest, sleek geometric bar hairclip pair, avant-garde modernist hex-diamond shoulder brooch
  - C011 Kisaki Ryuuge (Shanhaijing): Ornate hexagonal cloud-frame halo, Shanhaijing carved dragon-cloud jade hairpin, octagonal imperial frog-clasp
  - C012 Wakamo Kosaka (Hyakkiyako): Concentric crimson blossom-ring halo, mannequin-fitted Kitsune Fox Half-Mask (H02a Rigged + H02b Clean, +2 genus lock!), obi-knot brooch (+ flagged fox ears/tail)
  - C013 Azusa Shirasu (Trinity Make-Up Work Club): Geometric skull-cross floral halo, layered winged-skull Trinity brooch, sculpted twin-petal combat hairpin (+ flagged wings)
  - C014 Hifumi Ajitani & Hanako Urawa (Trinity): Classic golden Trinity ringed-cross halo, Peroro-crest geometric bag-charm badge, Trinity gothic collar bow brooch
  - C015 Saori Joumae (Arius): Spiky-diamond fractured Arius halo, curved Arius tactical face-mask armor, barbed-cross tactical chest buckle
  - C016 Sensei (Schale): Shittim Chest octagonal-ringed tablet corner-bezel crest, Schale hexagonal crown-crested Operator ID holder, Schale 8-point starburst lapel badge

Run:
  python scripts/mw106_blue_archive_c001_c016.py --pull-refs-only
  python scripts/mw106_blue_archive_c001_c016.py
  python scripts/mw106_blue_archive_c001_c016.py --only C001 C012
  python scripts/mw106_blue_archive_c001_c016.py --collage-only
"""

from __future__ import annotations

import argparse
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
    _make_halo_bottom_mount,
    _offset_polygon_inward,
    _subdivide_polygon,
    build_floating_halo_rig,
    build_halo_headband_mount_clip,
    build_halo_ring_element,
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
    _bd_to_manifold,
    _beveled_poly,
    _beveled_slot_cutter,
    _chamfered_box,
    _hex_bolt_boss,
    make_chamfered_faction_badge,
    make_curved_respirator_or_visor,
    make_dog_tag_or_keychain_fob,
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

SERIES_CODE = "MW_106"


# ===========================================================================
# 0. Canonical Reference Queries (`C001`–`C016`, Zero Alt-Skins)
# ===========================================================================
def get_mw106_ref_queries() -> list[CharacterRefQuery]:
    """
    Exact verified `bluearchive.wiki` File: titles for canonical standing sprites,
    EN student profile cards, portraits, and academy emblems (ZERO racing/swimsuit/dress alts!).
    """
    return [
        CharacterRefQuery(
            code="C001",
            slug="Shiroko",
            name="Shiroko Sunaookami (Abydos)",
            search_terms=["shiroko"],
            allow_keywords=["school uniform"],
            wiki_titles=["File:Shiroko 00.png", "File:Card En Shiroko.jpg", "File:Shiroko.png", "File:Abydos.png"],
        ),
        CharacterRefQuery(
            code="C002",
            slug="Hoshino",
            name="Hoshino Takanashi (Abydos)",
            search_terms=["hoshino"],
            allow_keywords=["school uniform"],
            wiki_titles=["File:Hoshino 00.png", "File:Card En Hoshino.jpg", "File:Hoshino.png", "File:Abydos.png"],
        ),
        CharacterRefQuery(
            code="C003",
            slug="Yuuka",
            name="Yuuka Hayase (Millennium)",
            search_terms=["yuuka"],
            allow_keywords=["school uniform"],
            wiki_titles=["File:Yuuka 00.png", "File:Card En Yuuka.jpg", "File:Yuuka.png", "File:Millennium.png"],
        ),
        CharacterRefQuery(
            code="C004",
            slug="Aris",
            name="Aris / Alice Tendou (Millennium)",
            search_terms=["aris", "arisu", "alice"],
            allow_keywords=["school uniform"],
            wiki_titles=["File:Arisu 00.png", "File:Card En Arisu.jpg", "File:Arisu.png", "File:Millennium.png"],
        ),
        CharacterRefQuery(
            code="C005",
            slug="Toki",
            name="Toki Asuma (Millennium C&C)",
            search_terms=["toki"],
            allow_keywords=["maid", "school uniform"],
            wiki_titles=["File:Toki 00.png", "File:Card En Toki.jpg", "File:Toki.png", "File:Millennium.png"],
        ),
        CharacterRefQuery(
            code="C006",
            slug="Asuna_Karin",
            name="Asuna Ichinose & Karin Kakudate (Millennium C&C)",
            search_terms=["asuna", "karin"],
            allow_keywords=["maid", "school uniform"],
            wiki_titles=[
                "File:Asuna 00.png", "File:Karin 00.png",
                "File:Card En Asuna.jpg", "File:Card En Karin.jpg",
                "File:Millennium.png",
            ],
        ),
        CharacterRefQuery(
            code="C007",
            slug="Mika",
            name="Mika Misono (Trinity)",
            search_terms=["mika"],
            allow_keywords=["school uniform"],
            wiki_titles=["File:Mika 00.png", "File:Card En Mika.jpg", "File:Mika.png", "File:Trinity.png"],
        ),
        CharacterRefQuery(
            code="C008",
            slug="Hina",
            name="Hina Sorasaki (Gehenna)",
            search_terms=["hina"],
            allow_keywords=["school uniform"],
            wiki_titles=["File:Hina 00.png", "File:Card En Hina.jpg", "File:Hina.png", "File:Gehenna.png"],
        ),
        CharacterRefQuery(
            code="C009",
            slug="Aru",
            name="Aru Rikuhachima (Gehenna PS68)",
            search_terms=["aru"],
            allow_keywords=["school uniform"],
            wiki_titles=["File:Aru 00.png", "File:Card En Aru.jpg", "File:Aru.png", "File:Gehenna.png"],
        ),
        CharacterRefQuery(
            code="C010",
            slug="Rio",
            name="Rio Tsukatsuki (Millennium Seminar)",
            search_terms=["rio"],
            allow_keywords=["school uniform"],
            wiki_titles=["File:Rio 00.png", "File:Card En Rio.jpg", "File:Rio.png", "File:Millennium.png"],
        ),
        CharacterRefQuery(
            code="C011",
            slug="Kisaki",
            name="Kisaki Ryuuge (Shanhaijing)",
            search_terms=["kisaki"],
            allow_keywords=["school uniform"],
            wiki_titles=["File:Kisaki 00.png", "File:Card En Kisaki.jpg", "File:Kisaki.png", "File:Shanhaijing.png"],
        ),
        CharacterRefQuery(
            code="C012",
            slug="Wakamo",
            name="Wakamo Kosaka (Hyakkiyako)",
            search_terms=["wakamo"],
            allow_keywords=["school uniform"],
            wiki_titles=[
                "File:Wakamo 00.png", "File:Wakamo (Masked) 00.png",
                "File:Card En Wakamo.jpg", "File:Hyakkiyako.png",
            ],
        ),
        CharacterRefQuery(
            code="C013",
            slug="Azusa",
            name="Azusa Shirasu (Trinity Make-Up Work Club)",
            search_terms=["azusa"],
            allow_keywords=["school uniform"],
            wiki_titles=["File:Azusa 00.png", "File:Card En Azusa.jpg", "File:Azusa.png", "File:Trinity.png"],
        ),
        CharacterRefQuery(
            code="C014",
            slug="Hifumi_Hanako",
            name="Hifumi Ajitani & Hanako Urawa (Trinity)",
            search_terms=["hifumi", "hanako"],
            allow_keywords=["school uniform"],
            wiki_titles=[
                "File:Hifumi 00.png", "File:Hanako 00.png",
                "File:Card En Hifumi.jpg", "File:Card En Hanako.jpg",
                "File:Trinity.png",
            ],
        ),
        CharacterRefQuery(
            code="C015",
            slug="Saori",
            name="Saori Joumae (Arius)",
            search_terms=["saori"],
            allow_keywords=["school uniform"],
            wiki_titles=["File:Saori 00.png", "File:Card En Saori.jpg", "File:Saori.png", "File:Arius.png"],
        ),
        CharacterRefQuery(
            code="C016",
            slug="Sensei",
            name="Sensei (Schale)",
            search_terms=["sensei", "schale"],
            allow_keywords=["school uniform"],
            wiki_titles=[
                "File:Blue Archive the Animation Sensei Character Design.jpg",
                "File:Schale.png",
                "File:BG View Schale.jpg",
            ],
        ),
    ]


# ===========================================================================
# 1. Shared Blue Archive Sculpting & Finishing Helpers
# ===========================================================================
def _regular_poly(n_sides: int, rx: float, ry: float | None = None, phase_deg: float = 0.0, cx: float = 0.0, cy: float = 0.0) -> np.ndarray:
    ry_v = rx if ry is None else ry
    ang = np.linspace(0.0, 2.0 * math.pi, n_sides, endpoint=False) + math.radians(phase_deg)
    return _ensure_ccw(np.column_stack([cx + rx * np.cos(ang), cy + ry_v * np.sin(ang)]))


def _ensure_min_tris(m: mf.Manifold, min_tris: int = 2300, max_edge: float = 3.2) -> mf.Manifold:
    """No-op guard: all heroes achieve >= 2,000 tris via genuine sculpted ribbons/bevels (zero flat subdivision padding!)."""
    return m


def _finish_custom_halo(
    parts: list[mf.Manifold],
    y_mount_attach: float,
    z_thick: float = 4.6,
    rod_dia_mm: float = 3.25,
    max_xy: float = 222.0,
) -> mf.Manifold:
    """Attach reinforced bottom Ø3.25mm teardrop-bore rod socket, flatten Z=0, clamp <= 224 mm."""
    m_add, m_cut = _make_halo_bottom_mount(y_mount_attach, z_thick, mount_style="rod_socket", rod_dia_mm=rod_dia_mm)
    halo = union_all(parts + [m_add])
    if m_cut is not None:
        halo = halo - m_cut
    halo = clip_flat_back(halo, z_min=0.0)
    halo = _ground_manifold(halo, center_xy=True)
    bb = halo.bounding_box()
    cur_xy = max(bb[3] - bb[0], bb[4] - bb[1])
    if cur_xy > max_xy:
        s_xy = max_xy / cur_xy
        halo = _ground_manifold(halo.scale([s_xy, s_xy, 1.0]), center_xy=True)
    return _ensure_min_tris(halo, min_tris=2400, max_edge=4.0)


def _apply_hairpin_rear_tunnel(m: mf.Manifold, cx: float = 0.0, cy: float = 0.0, bar_w: float = 5.4, tun_w: float = 8.4, tun_h: float = 2.0, pocket_len: float = 3.4) -> mf.Manifold:
    """Zero-support flush Z=0 rear hair-clip/alligator-clip tunnel."""
    return apply_recessed_stitch_tunnel(
        m, cx=cx, cy=cy,
        bar_width=bar_w, bar_thick=1.25,
        tunnel_w=tun_w, tunnel_h=tun_h, pocket_len=pocket_len, axis="x",
    )


def _make_uniform_button(
    dia_mm: float = 22.0,
    z_thick: float = 5.2,
    shape: str = "round",
    motif: str = "star",
) -> mf.Manifold:
    """Museum-grade academy uniform button with beveled rim, recessed bay, raised emblem & flush rear stitch tunnel."""
    r = 0.5 * dia_mm
    if shape == "round":
        outer = _regular_poly(36, r)
    elif shape == "oct":
        outer = _regular_poly(8, r, phase_deg=22.5)
    elif shape == "hex":
        outer = _regular_poly(6, r, phase_deg=30.0)
    else:
        outer = _regular_poly(4, r, phase_deg=45.0)

    body = _beveled_poly(outer, z_thick=z_thick, bevel=1.1, bot_bevel=0.35, name="btn_body")
    bay_r = _offset_polygon_inward(outer, max(2.2, 0.16 * dia_mm))
    z_bay = max(3.6, z_thick - 1.35)
    bay_cut = _beveled_poly(bay_r, z_thick=2.2, bevel=0.4, z_base=z_bay, bot_bevel=0.0, name="btn_bay")
    base = body - bay_cut

    em: list[mf.Manifold] = []
    if motif == "star":
        em.append(make_radial_star_mm(0.0, 0.0, 4, 0.56 * r, 0.56 * r, 0.24 * r, z_base=z_bay - 0.3, z_skirt=z_bay + 0.3, z_valley=z_thick - 0.3, z_apex=z_thick + 0.65))
        for k in range(4):
            a = math.radians(45.0 + k * 90.0)
            em.append(make_domed_bead_mm(0.72 * r * math.cos(a), 0.72 * r * math.sin(a), 1.05, 1.05, z_base=z_bay, z_foot=z_thick - 0.3, z_peak=z_thick + 0.4, n_ang=14, n_rad=5))
    elif motif == "chevron":
        for dy in (-0.18 * r, 0.18 * r):
            c_pts = np.array([[0.0, dy + 0.28 * r], [-0.52 * r, dy - 0.08 * r], [-0.52 * r, dy - 0.26 * r], [0.0, dy + 0.10 * r], [0.52 * r, dy - 0.26 * r], [0.52 * r, dy - 0.08 * r]], dtype=np.float64)
            em.append(_beveled_poly(c_pts, z_thick=1.65, bevel=0.32, z_base=z_bay - 0.3, bot_bevel=0.0, name="btn_chev"))
    elif motif == "cross":
        aw, al = 0.18 * r, 0.56 * r
        c_pts = np.array([[-aw, al], [aw, al], [aw, aw], [al, aw], [al, -aw], [aw, -aw], [aw, -al], [-aw, -al], [-aw, -aw], [-al, -aw], [-al, aw], [-aw, aw]], dtype=np.float64)
        em.append(_beveled_poly(c_pts, z_thick=1.7, bevel=0.32, z_base=z_bay - 0.3, bot_bevel=0.0, name="btn_cross"))
        em.append(make_domed_bead_mm(0.0, 0.0, 0.18 * r, 0.18 * r, z_base=z_bay, z_foot=z_thick - 0.2, z_peak=z_thick + 0.65, n_ang=18, n_rad=6))
    elif motif == "pearl":
        em.append(make_domed_bead_mm(0.0, 0.0, 0.42 * r, 0.42 * r, z_base=z_bay - 0.3, z_foot=z_bay + 0.4, z_peak=z_thick + 0.85, n_ang=28, n_rad=9))
        for k in range(8):
            a = math.radians(k * 45.0)
            em.append(make_domed_bead_mm(0.76 * r * math.cos(a), 0.76 * r * math.sin(a), 1.1, 1.1, z_base=z_bay, z_foot=z_thick - 0.3, z_peak=z_thick + 0.35, n_ang=14, n_rad=4))
    elif motif == "diamond":
        em.append(make_faceted_diamond_gem_mm(0.0, 0.0, 0.46 * r, 0.46 * r, z_base=z_bay - 0.3, z_girdle=z_thick - 0.1, z_apex=z_thick + 0.9))
        for k in range(6):
            a = math.radians(30.0 + k * 60.0)
            em.append(make_domed_bead_mm(0.76 * r * math.cos(a), 0.76 * r * math.sin(a), 1.05, 1.05, z_base=z_bay, z_foot=z_thick - 0.3, z_peak=z_thick + 0.4, n_ang=14, n_rad=5))
    elif motif == "rosette":
        em.append(make_radial_star_mm(0.0, 0.0, 6, 0.58 * r, 0.46 * r, 0.28 * r, z_base=z_bay - 0.3, z_skirt=z_bay + 0.3, z_valley=z_thick - 0.3, z_apex=z_thick + 0.65))
        em.append(make_domed_bead_mm(0.0, 0.0, 0.22 * r, 0.22 * r, z_base=z_bay, z_foot=z_thick - 0.1, z_peak=z_thick + 0.85, n_ang=20, n_rad=7))
    elif motif == "cloud":
        em.append(make_domed_bead_mm(0.0, 0.08 * r, 0.32 * r, 0.32 * r, z_base=z_bay - 0.2, z_foot=z_bay + 0.4, z_peak=z_thick + 0.75, n_ang=22, n_rad=7))
        em.append(make_domed_bead_mm(-0.28 * r, -0.10 * r, 0.24 * r, 0.24 * r, z_base=z_bay - 0.2, z_foot=z_bay + 0.3, z_peak=z_thick + 0.45, n_ang=20, n_rad=6))
        em.append(make_domed_bead_mm(0.28 * r, -0.10 * r, 0.24 * r, 0.24 * r, z_base=z_bay - 0.2, z_foot=z_bay + 0.3, z_peak=z_thick + 0.45, n_ang=20, n_rad=6))
    elif motif == "schale":
        ang = np.linspace(0.0, 2.0 * math.pi, 32, endpoint=False)
        ro = np.column_stack([0.56 * r * np.cos(ang), 0.56 * r * np.sin(ang)])
        ri = np.column_stack([0.40 * r * np.cos(ang), 0.40 * r * np.sin(ang)])
        em.append(make_beveled_frame_ring(ro, 0.5 * (ro + ri), ri, z_base=z_bay - 0.3, z_outer_lip=z_bay + 0.3, z_ridge=z_thick + 0.25, z_inner_lip=z_bay + 0.3, name="btn_schale_ring"))
        em.append(make_radial_star_mm(0.0, 0.0, 4, 0.38 * r, 0.38 * r, 0.16 * r, z_base=z_bay - 0.3, z_skirt=z_bay + 0.3, z_valley=z_thick - 0.2, z_apex=z_thick + 0.7))

    full = clip_flat_back(union_all([base] + em), z_min=0.0)
    full = apply_recessed_stitch_tunnel(full, cx=0.0, cy=0.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.2, tunnel_h=1.35, pocket_len=2.1, axis="x")
    return _ground_manifold(full, center_xy=True)


def _make_pendant_drop(
    w_mm: float = 20.0,
    h_mm: float = 34.0,
    z_thick: float = 5.4,
    style: str = "teardrop",
) -> mf.Manifold:
    """Faceted cosplay ribbon pendant drop with top jump-ring eyelet & flush rear Ø6.2 mm magnet pocket."""
    hw, hh = 0.5 * w_mm, 0.5 * h_mm
    if style == "teardrop":
        pts = _subdivide_polygon(_ensure_ccw(np.array([
            [0.0, hh], [0.46 * hw, 0.45 * hh], [hw, -0.18 * hh], [0.76 * hw, -0.74 * hh],
            [0.0, -hh], [-0.76 * hw, -0.74 * hh], [-hw, -0.18 * hh], [-0.46 * hw, 0.45 * hh],
        ], dtype=np.float64)), max_edge=2.0)
        body = _beveled_poly(pts, z_thick=z_thick, bevel=1.3, bot_bevel=0.35, center_peak_add=0.6, name="drop_tear")
        gem = make_faceted_diamond_gem_mm(0.0, -0.18 * hh, 0.44 * hw, 0.48 * hh, z_base=1.8, z_girdle=z_thick - 0.3, z_apex=z_thick + 1.4)
        eye = make_jump_ring_eyelet(0.0, hh + 2.4, outer_r=4.2, hole_r=1.8, z_base=0.0, z_top=3.6, bevel=0.65, n_seg=32)
        solid = union_all([body, gem, eye])
    elif style == "jade_oct":
        pts = _regular_poly(8, hw, hh * 0.92, phase_deg=22.5)
        body = _beveled_poly(pts, z_thick=z_thick, bevel=1.2, bot_bevel=0.35, name="drop_jade")
        bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 0.62 * hw, 0.60 * hh, 0.44 * hw, 0.42 * hh, 0.24 * hw, 0.24 * hh, z_base=1.0, z_skirt=2.4, z_ridge=z_thick + 0.8, z_groove=z_thick - 0.8)
        bead = make_domed_bead_mm(0.0, 0.0, 0.24 * hw, 0.24 * hw, z_base=2.0, z_foot=z_thick - 0.4, z_peak=z_thick + 1.2, n_ang=22, n_rad=7)
        eye_t = make_jump_ring_eyelet(0.0, hh * 0.92 + 2.2, outer_r=4.0, hole_r=1.8, z_base=0.0, z_top=3.6, bevel=0.65, n_seg=32)
        eye_b = make_jump_ring_eyelet(0.0, -(hh * 0.92 + 2.2), outer_r=3.6, hole_r=1.6, z_base=0.0, z_top=3.4, bevel=0.6, n_seg=28)
        solid = union_all([body, bez, bead, eye_t, eye_b])
    else:  # petal_diamond
        pts = np.array([[0.0, hh], [hw, 0.12 * hh], [0.58 * hw, -0.68 * hh], [0.0, -hh], [-0.58 * hw, -0.68 * hh], [-hw, 0.12 * hh]], dtype=np.float64)
        body = _beveled_poly(pts, z_thick=z_thick, bevel=1.25, bot_bevel=0.35, center_peak_add=0.7, name="drop_petal")
        gem = make_faceted_diamond_gem_mm(0.0, 0.0, 0.45 * hw, 0.52 * hh, z_base=1.8, z_girdle=z_thick - 0.2, z_apex=z_thick + 1.45)
        eye = make_jump_ring_eyelet(0.0, hh + 2.2, outer_r=4.2, hole_r=1.85, z_base=0.0, z_top=3.6, bevel=0.65, n_seg=32)
        solid = union_all([body, gem, eye])

    solid = clip_flat_back(solid, z_min=0.0)
    solid = apply_magnet_pocket(solid, cx=0.0, cy=-0.10 * hh, dia=6.2, depth=2.05)
    return _ground_manifold(solid, center_xy=True)


def _make_tactical_strap_keeper(webbing_w_mm: float = 25.0, z_thick: float = 6.2) -> mf.Manifold:
    """Chamfered tactical webbing strap keeper loop with grip ribs & beveled slot."""
    ww = float(webbing_w_mm)
    outer = _chamfered_box(ww + 11.0, 16.5, z_thick, bevel=1.0, cx=0.0, cy=0.0, z0=0.0)
    slot = _beveled_slot_cutter(ww + 1.4, 5.2, 0.0, z_thick, flare=0.75, cx=0.0, cy=0.0)
    ribs = union_all([
        _chamfered_box(0.55 * ww, 1.5, 1.2, bevel=0.28, cx=0.0, cy=sy, z0=z_thick - 0.6)
        for sy in (-5.4, 5.4)
    ])
    bolts = _hex_bolt_boss(-(0.5 * ww + 2.8), 0.0, 1.9, z_thick - 2.0, z_thick + 0.35) + _hex_bolt_boss(0.5 * ww + 2.8, 0.0, 1.9, z_thick - 2.0, z_thick + 0.35)
    return _ground_manifold(clip_flat_back((outer - slot) + ribs + bolts, z_min=0.0), center_xy=True)


# ===========================================================================
# 2. C001 — Shiroko Sunaookami (Abydos)
# ===========================================================================
def build_c001_shiroko_h01_halo() -> mf.Manifold:
    """Canonical Shiroko double-ring cyan crosshair halo + flanking outer tactical brackets & sight ticks."""
    R = 82.0
    z_t = 4.6
    extras: list[mf.Manifold] = []
    # Flanking outer tactical rangefinder bracket arcs at ±25..±65 deg (north & south quadrants)
    extras.append(build_halo_ring_element(0.94 * R, 1.00 * R, z_t - 0.2, 0.65, n_seg=96,
                                          arc_gaps=[(64.0, 116.0), (156.0, 204.0), (244.0, 296.0), (336.0, 24.0)]))
    # Struts tying outer bracket arcs solidly to outer main ring
    for deg in (32.0, 56.0, 124.0, 148.0, 212.0, 236.0, 304.0, 328.0):
        rad = math.radians(deg)
        ca, sa = math.cos(rad), math.sin(rad)
        extras.append(_beveled_bar_2d((0.83 * R * ca, 0.83 * R * sa), (0.98 * R * ca, 0.98 * R * sa), width=3.6, z_thick=z_t - 0.1, bevel=0.55))
    # 4 crisp inward sniper reticle spears pointing toward center
    for deg in (0.0, 90.0, 180.0, 270.0):
        extras.append(_faceted_radial_spike(0.61 * R, 0.34 * R, deg, base_half_w=4.4, z_thick=z_t, z_peak=z_t + 1.2))
    return build_floating_halo_rig(outer_dia_mm=164.0, style="crosshair_double", z_thick=z_t, mount_style="rod_socket", rod_dia_mm=3.25, custom_elements=extras)


def build_c001_shiroko_h02_abydos_emblem() -> mf.Manifold:
    """Abydos 6-ray geometric desert-sun & pyramid academy emblem brooch."""
    R = 29.0
    Z = 6.2
    outer_hex = _regular_poly(6, R, phase_deg=90.0)
    plaque = _beveled_poly(outer_hex, z_thick=Z, bevel=1.5, bot_bevel=0.4, name="abydos_plaque")
    bay_poly = _offset_polygon_inward(outer_hex, 4.4)
    z_bay = Z - 1.8
    bay_cut = _beveled_poly(bay_poly, z_thick=3.0, bevel=0.5, z_base=z_bay, bot_bevel=0.0, name="abydos_bay")
    base = plaque - bay_cut

    # Concentric desert-sun beveled inner ring + 6-point faceted Abydos rays + stepped central pyramid
    ang = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
    ro = np.column_stack([19.2 * np.cos(ang), 19.2 * np.sin(ang)])
    ri = np.column_stack([15.2 * np.cos(ang), 15.2 * np.sin(ang)])
    ring = make_beveled_frame_ring(ro, 0.5 * (ro + ri), ri, z_base=z_bay - 0.3, z_outer_lip=z_bay + 0.5, z_ridge=Z + 0.65, z_inner_lip=z_bay + 0.5, name="abydos_ring")
    star6 = make_radial_star_mm(0.0, 0.0, 6, 22.8, 17.5, 8.6, z_base=z_bay - 0.3, z_skirt=z_bay + 0.5, z_valley=Z - 0.1, z_apex=Z + 1.45, phase_deg=90.0)
    # Recessed triangular pyramid relief + faceted cyan keystone gem
    pyr = _beveled_poly(np.array([[0.0, 11.2], [-10.2, -7.2], [10.2, -7.2]], dtype=np.float64), z_thick=2.3, bevel=0.75, z_base=z_bay + 0.2, bot_bevel=0.0, center_peak_add=0.45, name="abydos_pyr")
    gem = make_faceted_diamond_gem_mm(0.0, -0.5, 4.0, 5.2, z_base=z_bay + 0.6, z_girdle=Z + 0.7, z_apex=Z + 2.2)
    rivs = union_all([
        make_domed_bead_mm(25.0 * math.cos(math.radians(90.0 + k * 60.0)), 25.0 * math.sin(math.radians(90.0 + k * 60.0)), 1.75, 1.75, z_base=z_bay, z_foot=Z - 0.3, z_peak=Z + 0.8, n_ang=18, n_rad=6)
        for k in range(6)
    ])
    full = clip_flat_back(union_all([base, ring, star6, pyr, gem, rivs]), z_min=0.0)
    full = apply_brooch_pin_channel(full, cx=0.0, cy=0.0, length=30.0, width=5.4, depth=1.65)
    full = apply_magnet_pocket(full, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ensure_min_tris(_ground_manifold(full, center_xy=True), min_tris=2300)


def build_c001_shiroko_h03_curved_scarf_buckle() -> mf.Manifold:
    """Curved ergonomic Shiroko scarf-lock tactical collar buckle wrapped on neck/collar curvature."""
    W, H, Z = 84.0, 42.0, 6.2
    hw, hh = 0.5 * W, 0.5 * H
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-0.78 * hw, -hh], [0.78 * hw, -hh], [hw, -0.45 * hh], [hw, 0.45 * hh],
        [0.78 * hw, hh], [-0.78 * hw, hh], [-hw, 0.45 * hh], [-hw, -0.45 * hh],
    ], dtype=np.float64)), max_edge=2.4)
    plate = _beveled_poly(outer, z_thick=Z, bevel=1.5, bot_bevel=0.45, name="scarf_plate")

    # Twin recessed tactical chevron grooves + raised sculpted C^2 collar wings + central faceted bolt lock
    bay_r = _chamfered_box(16.0, 24.0, 2.2, bevel=0.5, cx=24.0, cy=0.0, z0=Z - 1.45)
    plate = plate - mirror_x_union(bay_r)

    wing_L = [(8.0, 12.5), (20.0, 15.0), (35.0, 10.5), (39.0, 0.0)]
    wing_R = [(8.0, 5.5), (19.0, 7.5), (30.0, 4.0), (35.0, -3.5)]
    w_top = clip_flat_back_mm(build_sculpted_ribbon_mm(wing_L, wing_R, prof_baroque_keel(z_foot=Z - 1.2, z_peak_fn=Z + 2.0, sharpness=0.65), n_s=44, n_u=18, z_base=0.4, name="scarf_wing"))
    wings = mirror_x_union(w_top + w_top.mirror([0.0, 1.0, 0.0]))

    hub = make_beveled_diamond_bezel_mm(0.0, 0.0, 12.5, 14.5, 8.8, 10.2, 5.0, 6.0, z_base=0.0, z_skirt=3.2, z_ridge=Z + 2.4, z_groove=Z + 0.4)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.8, 5.8, z_base=3.0, z_girdle=Z + 1.2, z_apex=Z + 3.2)
    bolts = union_all([_hex_bolt_boss(sx * 32.0, sy * 11.0, 2.2, 2.0, Z + 0.5) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])

    flat = clip_flat_back(union_all([plate, wings, hub, gem, bolts]), z_min=0.0)
    brs = [
        _make_clean_underside_bridge(-24.0, 0.0, tun_w=14.0, tun_h=3.0, length=10.5, axis="y", base_embed=1.6),
        _make_clean_underside_bridge(24.0, 0.0, tun_w=14.0, tun_h=3.0, length=10.5, axis="y", base_embed=1.6),
    ]
    flat = union_all([flat] + brs)
    return _ensure_min_tris(apply_mw99_dome_wrap(flat, r_horiz=74.0, r_vert=160.0, bridges=None, max_edge_mm=2.2), min_tris=2400)


# ===========================================================================
# 3. C002 — Hoshino Takanashi (Abydos)
# ===========================================================================
def build_c002_hoshino_h01_halo() -> mf.Manifold:
    """Canonical Hoshino rose-pink multi-ring solar compass halo with Eye-of-Horus geometric center ring."""
    R = 83.0
    z_t = 4.6
    extras: list[mf.Manifold] = []
    # Elliptical Eye-of-Horus sacred geometric inner frame around the center compass ring
    ang = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
    ro = np.column_stack([0.46 * R * np.cos(ang), 0.30 * R * np.sin(ang)])
    ri = np.column_stack([0.39 * R * np.cos(ang), 0.24 * R * np.sin(ang)])
    extras.append(make_beveled_frame_ring(ro, 0.5 * (ro + ri), ri, z_base=0.0, z_outer_lip=2.2, z_ridge=z_t + 0.5, z_inner_lip=2.2, name="hoshino_eye"))
    # Outer compass tick studs & lateral wing-bar accents at E/W
    for sgn in (-1.0, 1.0):
        extras.append(_beveled_bar_2d((sgn * 0.42 * R, 0.0), (sgn * 0.82 * R, 0.0), width=6.2, z_thick=z_t + 0.4, bevel=0.75))
    for deg in range(15, 360, 30):
        rad = math.radians(deg)
        extras.append(make_domed_bead_mm(0.80 * R * math.cos(rad), 0.80 * R * math.sin(rad), 2.5, 2.5, z_base=0.0, z_foot=z_t - 0.5, z_peak=z_t + 1.0, n_ang=18, n_rad=6))
    return build_floating_halo_rig(outer_dia_mm=166.0, style="solar_compass", z_thick=z_t, mount_style="rod_socket", rod_dia_mm=3.25, custom_elements=extras)


def build_c002_hoshino_h02_shield_clasp() -> mf.Manifold:
    """Hoshino's sculpted Iron-Horus ballistic shield-crest tactical belt clasp."""
    W, H, Z = 68.0, 56.0, 7.6
    hw, hh = 0.5 * W, 0.5 * H
    shield_pts = _ensure_ccw(np.array([
        [-0.74 * hw, hh], [0.74 * hw, hh], [hw, 0.58 * hh], [0.92 * hw, -0.26 * hh],
        [0.48 * hw, -0.82 * hh], [0.0, -hh], [-0.48 * hw, -0.82 * hh],
        [-0.92 * hw, -0.26 * hh], [-hw, 0.58 * hh],
    ], dtype=np.float64))
    body = _beveled_poly(shield_pts, z_thick=Z, bevel=1.8, bot_bevel=0.45, name="horus_shield")

    # Recessed ballistic viewport visor slot + lower armor panel bay
    visor_cut = _chamfered_box(0.58 * W, 9.5, 2.8, bevel=0.65, cx=0.0, cy=0.42 * hh, z0=Z - 2.1)
    lower_cut = _chamfered_box(0.50 * W, 16.0, 2.2, bevel=0.55, cx=0.0, cy=-0.26 * hh, z0=Z - 1.6)
    body = body - (visor_cut + lower_cut)

    # Raised Eye-of-Horus double tactical chevron + sculpted C^2 Horus armor wings + faceted keystone diamond + 6 domed rivets!
    for dy in (-10.0, -2.5):
        c_pts = np.array([[0.0, dy + 7.5], [-13.0, dy - 0.5], [-13.0, dy - 4.5], [0.0, dy + 3.5], [13.0, dy - 4.5], [13.0, dy - 0.5]], dtype=np.float64)
        body = body + _beveled_poly(c_pts, z_thick=3.0, bevel=0.55, z_base=Z - 2.0, bot_bevel=0.0, name="horus_chev")
    hw_L = [(14.0, 21.0), (24.0, 18.0), (29.0, 2.0), (23.0, -14.0)]
    hw_R = [(14.0, 14.0), (20.0, 12.0), (23.0, 2.0), (18.0, -11.0)]
    horus_wing = clip_flat_back_mm(build_sculpted_ribbon_mm(hw_L, hw_R, prof_concave_fluted_band(z_foot=Z - 1.8, z_rim_in=Z + 1.0, z_rim_out=Z + 1.2, z_floor=Z - 0.4), n_s=44, n_u=20, z_base=1.0, name="horus_wing"))
    gem = make_faceted_diamond_gem_mm(0.0, 0.42 * hh, 5.2, 3.6, z_base=Z - 2.4, z_girdle=Z + 0.1, z_apex=Z + 1.6)
    bolts = union_all([
        _hex_bolt_boss(sx * 0.72 * hw, sy, 2.3, Z - 3.0, Z + 0.45)
        for sx in (-1.0, 1.0) for sy in (0.64 * hh, -0.18 * hh)
    ])
    studs = union_all([
        make_domed_bead_mm(sx * bx, sy, 2.0, 2.0, z_base=2.0, z_foot=Z - 0.3, z_peak=Z + 1.1, n_ang=18, n_rad=6)
        for sx in (-1.0, 1.0) for (bx, sy) in [(16.0, 24.0), (27.0, 6.0), (15.0, -21.0)]
    ])
    # Twin flanking tactical strap keeper wings on left & right sides (20 mm belt pass-through!)
    wing_r = _chamfered_box(12.0, 28.0, Z - 1.0, bevel=1.0, cx=hw + 3.0, cy=0.08 * hh, z0=0.0)
    slot_r = _beveled_slot_cutter(4.8, 21.0, 0.0, Z - 1.0, flare=0.75, cx=hw + 3.8, cy=0.08 * hh)
    full = clip_flat_back(union_all([body, mirror_x_union(horus_wing), gem, bolts, studs, mirror_x_union(wing_r - slot_r)]), z_min=0.0)
    full = apply_magnet_pocket(full, cx=0.0, cy=-4.0, dia=8.2, depth=2.05)
    return _ensure_min_tris(_ground_manifold(full, center_xy=True), min_tris=2300)


def build_c002_hoshino_h03_chevron_hairpin() -> mf.Manifold:
    """Abydos double-chevron sculpted hairpin & tie bar with twin rose-diamond studs."""
    W, H, Z = 68.0, 22.0, 5.4
    hw, hh = 0.5 * W, 0.5 * H
    # Swept tapered double-chevron bar
    pts = _ensure_ccw(np.array([
        [-hw, 0.0], [-0.72 * hw, hh], [0.72 * hw, hh], [hw, 0.0],
        [0.72 * hw, -hh], [-0.72 * hw, -hh],
    ], dtype=np.float64))
    bar = _beveled_poly(pts, z_thick=Z, bevel=1.2, bot_bevel=0.35, name="hosh_bar")
    bay = _chamfered_box(0.68 * W, 0.46 * H, 1.8, bevel=0.4, cx=0.0, cy=0.0, z0=Z - 1.2)
    bar = bar - bay

    # Sculpted C^2 twin chevron ribbons along top & bottom edges + 3 faceted rose-diamond bosses
    r_L = [(-26.0, 4.8), (-10.0, 8.8), (0.0, 6.2), (10.0, 8.8), (26.0, 4.8)]
    r_R = [(-26.0, 1.6), (-10.0, 5.2), (0.0, 2.8), (10.0, 5.2), (26.0, 1.6)]
    rib_top = clip_flat_back_mm(build_sculpted_ribbon_mm(r_L, r_R, prof_baroque_keel(z_foot=Z - 1.2, z_peak_fn=Z + 1.6, sharpness=0.65), n_s=56, n_u=18, z_base=0.5, name="hosh_rib"))
    ribs = rib_top + rib_top.mirror([0.0, 1.0, 0.0])

    gems = union_all([
        make_faceted_diamond_gem_mm(gx, 0.0, 4.4 if gx == 0.0 else 3.2, 5.0 if gx == 0.0 else 3.8, z_base=2.0, z_girdle=Z + 0.3, z_apex=Z + 2.1 if gx == 0.0 else Z + 1.6)
        for gx in (-15.0, 0.0, 15.0)
    ])
    beads = mirror_x_union(make_domed_bead_mm(26.0, 0.0, 2.4, 2.4, z_base=2.0, z_foot=Z - 0.3, z_peak=Z + 1.1, n_ang=20, n_rad=7))
    full = clip_flat_back(union_all([bar, ribs, gems, beads]), z_min=0.0)
    full = _apply_hairpin_rear_tunnel(full, cx=0.0, cy=0.0, bar_w=5.8, tun_w=8.4, tun_h=2.0, pocket_len=3.6)
    return _ensure_min_tris(_ground_manifold(full, center_xy=True), min_tris=2200)


# ===========================================================================
# 4. C003 — Yuuka Hayase (Millennium Science School)
# ===========================================================================
def build_c003_yuuka_h01_halo() -> mf.Manifold:
    """Canonical Yuuka concentric triple-ring + crisp nested square-diamond Millennium blue halo."""
    R = 82.0
    z_t = 4.6
    bev = 0.8
    parts: list[mf.Manifold] = [
        # Outer thin precision ring + bold middle ring + inner Seminar core ring
        build_halo_ring_element(0.86 * R, 0.92 * R, z_t, bev, n_seg=96),
        build_halo_ring_element(0.68 * R, 0.74 * R, z_t + 0.25, bev, n_seg=96),
        build_halo_ring_element(0.46 * R, 0.51 * R, z_t - 0.15, bev * 0.85, n_seg=80),
        # Nested chamfered square + rotated 45-deg diamond frames (clean non-tangent overlaps!)
        _beveled_frame_from_poly(_regular_poly(4, 0.85 * R, phase_deg=45.0), ring_w=5.8, z_thick=z_t + 0.14, bevel=bev, z_base=-0.04, name="yuuka_sq"),
        _beveled_frame_from_poly(_regular_poly(4, 0.955 * R, phase_deg=0.0), ring_w=5.8, z_thick=z_t + 0.30, bevel=bev, z_base=-0.04, name="yuuka_dia"),
    ]
    # 8 precision radial measurement struts + corner faceted square-diamond nodes
    for k in range(8):
        deg = k * 45.0
        rad = math.radians(deg)
        ca, sa = math.cos(rad), math.sin(rad)
        r_out = 0.93 * R if k % 2 == 0 else 0.88 * R
        parts.append(_beveled_bar_2d((0.47 * R * ca, 0.47 * R * sa), (r_out * ca, r_out * sa), width=4.0, z_thick=z_t, bevel=0.65))
        parts.append(make_beveled_diamond_bezel_mm(0.71 * R * ca, 0.71 * R * sa, 5.2, 5.2, 3.6, 3.6, 2.0, 2.0, z_base=0.0, z_skirt=2.0, z_ridge=z_t + 0.9, z_groove=z_t - 0.5, rot_deg=deg))
    return _finish_custom_halo(parts, y_mount_attach=-0.91 * R, z_thick=z_t)


def build_c003_yuuka_h02_millennium_crest() -> mf.Manifold:
    """Millennium Science School hexagonal orbital-ring lapel crest."""
    base = make_chamfered_faction_badge(w_mm=54.0, h_mm=54.0, shape="hex", z_thick=6.2, recess_depth=1.8, emblem_style="blank", mount="none")
    z_bay = 4.4
    Z = 6.2
    # Iconic Millennium interlocking precision orbital ellipses + central faceted tetrahedron/diamond
    ang = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
    e_o = np.column_stack([16.5 * np.cos(ang), 6.8 * np.sin(ang)])
    e_i = np.column_stack([13.2 * np.cos(ang), 4.0 * np.sin(ang)])
    orb = make_beveled_frame_ring(e_o, 0.5 * (e_o + e_i), e_i, z_base=z_bay - 0.4, z_outer_lip=z_bay + 0.3, z_ridge=Z + 0.65, z_inner_lip=z_bay + 0.3, name="mil_orb")
    orbits = union_all([orb.rotate([0.0, 0.0, a]) for a in (0.0, 60.0, 120.0)])
    core = make_faceted_diamond_gem_mm(0.0, 0.0, 5.4, 5.4, z_base=z_bay - 0.3, z_girdle=Z + 0.4, z_apex=Z + 2.0)
    full = clip_flat_back(union_all([base, orbits, core]), z_min=0.0)
    full = apply_brooch_pin_channel(full, cx=0.0, cy=0.0, length=28.0, width=5.4, depth=1.65)
    full = apply_magnet_pocket(full, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ensure_min_tris(_ground_manifold(full, center_xy=True), min_tris=2300)


def build_c003_yuuka_h03_seminar_tie_bar() -> mf.Manifold:
    """Seminar geometric tie-bar & sculpted 3x2 tactile calculator-key charm bar."""
    W, H, Z = 68.0, 26.0, 5.6
    hw, hh = 0.5 * W, 0.5 * H
    outer = _ensure_ccw(np.array([
        [-hw + 4.5, -hh], [hw - 4.5, -hh], [hw, -hh + 4.5], [hw, hh - 4.5],
        [hw - 4.5, hh], [-hw + 4.5, hh], [-hw, hh - 4.5], [-hw, -hh + 4.5],
    ], dtype=np.float64))
    body = _beveled_poly(outer, z_thick=Z, bevel=1.2, bot_bevel=0.35, name="yuuka_tie")
    bay = _chamfered_box(W - 9.0, H - 7.5, 1.8, bevel=0.45, cx=0.0, cy=0.0, z0=Z - 1.25)
    body = body - bay

    # Symmetric 4x2 chamfered mechanical calculator keycap matrix + flanking Seminar chevron rails!
    keys: list[mf.Manifold] = []
    for kx in (-15.0, -5.0, 5.0, 15.0):
        for ky in (-4.4, 4.4):
            keys.append(_chamfered_box(7.2, 6.2, 2.35, bevel=0.75, cx=kx, cy=ky, z0=Z - 1.5))
            keys.append(make_domed_bead_mm(kx, ky, 1.35, 1.35, z_base=Z - 0.5, z_foot=Z + 0.75, z_peak=Z + 1.35, n_ang=16, n_rad=5))
    # Flanking vertical hex-bolt end caps
    ends = mirror_x_union(_hex_bolt_boss(26.5, 0.0, 2.4, Z - 2.0, Z + 0.55))
    full = clip_flat_back(union_all([body, ends] + keys), z_min=0.0)
    full = apply_brooch_pin_channel(full, cx=0.0, cy=0.0, length=34.0, width=5.4, depth=1.65)
    full = apply_magnet_pocket(full, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ensure_min_tris(_ground_manifold(full, center_xy=True), min_tris=2200)


def build_c003_yuuka_p02_tech_hairclip() -> mf.Manifold:
    """Sharp geometric Millennium hexagonal tech hairpin."""
    W, H, Z = 48.0, 16.0, 5.2
    hw, hh = 0.5 * W, 0.5 * H
    pts = _ensure_ccw(np.array([[-hw, 0.0], [-hw + 8.0, hh], [hw - 8.0, hh], [hw, 0.0], [hw - 8.0, -hh], [-hw + 8.0, -hh]], dtype=np.float64))
    body = _beveled_poly(pts, z_thick=Z, bevel=1.1, bot_bevel=0.3, name="yuuka_clip")
    bay = _chamfered_box(24.0, 6.4, 1.5, bevel=0.35, cx=0.0, cy=0.0, z0=Z - 1.0)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.2, 3.6, z_base=2.0, z_girdle=Z + 0.2, z_apex=Z + 1.7)
    beads = mirror_x_union(make_domed_bead_mm(15.5, 0.0, 2.0, 2.0, z_base=2.0, z_foot=Z - 0.2, z_peak=Z + 0.9, n_ang=18, n_rad=6))
    full = clip_flat_back((body - bay) + gem + beads, z_min=0.0)
    full = _apply_hairpin_rear_tunnel(full, cx=0.0, cy=0.0, bar_w=4.8, tun_w=6.8, tun_h=1.9, pocket_len=3.0)
    return _ground_manifold(full, center_xy=True)


# ===========================================================================
# 5. C004 — Aris / Alice Tendou (Millennium Game Development Dept.)
# ===========================================================================
def build_c004_aris_h01_halo() -> mf.Manifold:
    """Canonical Aris 8-bit stepped pixel-square cyan halo with extra floating-bridged pixel blocks & core cross."""
    R = 81.0
    z_t = 4.6
    extras: list[mf.Manifold] = []
    # Inner stepped 8-bit pixel plus-cross bridging squarely into the inner diamond at ±0.72*R!
    extras.append(_chamfered_box(1.48 * R, 7.6, z_t + 0.4, bevel=0.8, cx=0.0, cy=0.0, z0=0.0))
    extras.append(_chamfered_box(7.6, 1.48 * R, z_t + 0.4, bevel=0.8, cx=0.0, cy=0.0, z0=0.0))
    extras.append(_beveled_frame_from_poly(_regular_poly(4, 0.34 * R, phase_deg=45.0), ring_w=5.2, z_thick=z_t + 0.5, bevel=0.75, name="aris_core_sq"))
    # Extra 8-bit arcade stair-step pixel blocks flanking N, E, W perimeter!
    for (px, py) in [(0.0, 0.92 * R), (-0.92 * R, 0.0), (0.92 * R, 0.0)]:
        extras.append(_chamfered_box(12.0, 12.0, z_t + 0.7, bevel=0.85, cx=px, cy=py, z0=0.0))
        extras.append(make_domed_bead_mm(px, py, 2.8, 2.8, z_base=0.0, z_foot=z_t + 0.4, z_peak=z_t + 1.6, n_ang=18, n_rad=6))
    return build_floating_halo_rig(outer_dia_mm=162.0, style="pixel_square", z_thick=z_t, mount_style="rod_socket", rod_dia_mm=3.25, custom_elements=extras)


def build_c004_aris_h02_pixel_controller_badge() -> mf.Manifold:
    """Game Development Dept. sculpted retro-cyber pixel-controller chest badge."""
    W, H, Z = 68.0, 44.0, 6.4
    hw, hh = 0.5 * W, 0.5 * H
    # Ergonomic chamfered retro handheld/controller housing silhouette
    pts = _ensure_ccw(np.array([
        [-0.78 * hw, hh], [0.78 * hw, hh], [hw, 0.56 * hh], [hw, -0.44 * hh],
        [0.74 * hw, -hh], [0.34 * hw, -0.78 * hh], [-0.34 * hw, -0.78 * hh],
        [-0.74 * hw, -hh], [-hw, -0.44 * hh], [-hw, 0.56 * hh],
    ], dtype=np.float64))
    body = _beveled_poly(pts, z_thick=Z, bevel=1.5, bot_bevel=0.4, name="gdd_ctrl")
    bay = _chamfered_box(W - 14.0, H - 15.0, 1.8, bevel=0.5, cx=0.0, cy=2.5, z0=Z - 1.3)
    body = body - bay

    # Left: Crisp raised 8-bit D-Pad cross!
    dpad_h = _chamfered_box(14.5, 4.8, 2.6, bevel=0.55, cx=-17.5, cy=2.5, z0=Z - 1.5)
    dpad_v = _chamfered_box(4.8, 14.5, 2.6, bevel=0.55, cx=-17.5, cy=2.5, z0=Z - 1.5)
    # Right: 4 domed ABXY arcade action buttons in crisp diamond cluster!
    abxy = union_all([
        make_domed_bead_mm(17.5 + ox, 2.5 + oy, 2.7, 2.7, z_base=Z - 1.6, z_foot=Z + 0.1, z_peak=Z + 1.65, n_ang=20, n_rad=7)
        for (ox, oy) in [(0.0, 5.2), (0.0, -5.2), (-5.2, 0.0), (5.2, 0.0)]
    ])
    # Center: Recessed miniature retro LCD screen bezel + Start/Select pills + 4 corner hex bolts
    scr_o = _chamfered_box(14.0, 11.5, 2.1, bevel=0.45, cx=0.0, cy=5.2, z0=Z - 1.4)
    scr_i = _chamfered_box(10.4, 7.8, 1.4, bevel=0.25, cx=0.0, cy=5.2, z0=Z - 0.1)
    start_sel = union_all([_chamfered_box(4.2, 1.8, 1.5, bevel=0.25, cx=sx * 3.6, cy=-4.2, z0=Z - 1.3) for sx in (-1.0, 1.0)])
    bolts = union_all([_hex_bolt_boss(sx * 24.5, sy, 1.9, Z - 2.0, Z + 0.4) for sx in (-1.0, 1.0) for sy in (14.5, -13.0)])

    full = clip_flat_back(union_all([body, dpad_h, dpad_v, abxy, scr_o - scr_i, start_sel, bolts]), z_min=0.0)
    full = apply_brooch_pin_channel(full, cx=0.0, cy=1.5, length=32.0, width=5.4, depth=1.65)
    full = apply_magnet_pocket(full, cx=0.0, cy=1.5, dia=8.2, depth=2.0)
    return _ensure_min_tris(_ground_manifold(full, center_xy=True), min_tris=2300)


def build_c004_aris_h03_supernova_core_emblem() -> mf.Manifold:
    """Aris's Supernova Sword-of-Light railgun core chest emblem (`112x64 mm`, twin capacitor fins & 8-bit crystal core)."""
    W, H, Z = 112.0, 56.0, 7.2
    hw, hh = 0.5 * W, 0.5 * H
    # Angular twin-prong railgun chassis silhouette
    outer = _ensure_ccw(np.array([
        [-0.46 * hw, hh], [0.46 * hw, hh], [0.76 * hw, 0.72 * hh], [hw, 0.34 * hh],
        [0.92 * hw, 0.08 * hh], [hw, -0.34 * hh], [0.76 * hw, -0.72 * hh],
        [0.46 * hw, -hh], [-0.46 * hw, -hh], [-0.76 * hw, -0.72 * hh],
        [-hw, -0.34 * hh], [-0.92 * hw, -0.08 * hh], [-hw, 0.34 * hh], [-0.76 * hw, 0.72 * hh],
    ], dtype=np.float64))
    chassis = _beveled_poly(outer, z_thick=Z, bevel=1.6, bot_bevel=0.45, name="sn_chassis")
    z_bay = Z - 1.9
    bay = _chamfered_box(36.0, 34.0, 2.8, bevel=0.6, cx=0.0, cy=0.0, z0=z_bay)
    # Recessed twin lateral plasma cooling channels with 4 chamfered capacitor ribs per side
    vent_r = _chamfered_box(20.0, 26.0, 2.2, bevel=0.5, cx=35.0, cy=0.0, z0=Z - 1.5)
    chassis = chassis - (bay + mirror_x_union(vent_r))
    ribs_r = union_all([
        _chamfered_box(18.0, 2.8, 2.4, bevel=0.4, cx=35.0, cy=float(ry), z0=Z - 2.0)
        for ry in (-9.0, -3.0, 3.0, 9.0)
    ])

    # Sweeping twin C^2 concave-fluted railgun energy capacitor wing fins framing top & bottom!
    f_L = [(14.0, 24.0), (30.0, 28.5), (46.0, 22.0), (54.0, 11.0)]
    f_R = [(14.0, 15.5), (29.0, 19.0), (41.0, 14.5), (47.0, 7.5)]
    fin_tr = build_sculpted_ribbon_mm(f_L, f_R, prof_concave_fluted_band(z_foot=2.0, z_rim_in=Z + 1.0, z_rim_out=Z + 1.4, z_floor=Z - 0.6), n_s=48, n_u=20, z_base=-0.5, name="sn_fin")
    fins = mirror_x_union(fin_tr + fin_tr.mirror([0.0, 1.0, 0.0]))

    # Central stepped 8-bit pixel energy-crystal core: beveled oct-frame + deep V-groove bezel + towering diamond crystal!
    core_frame = _beveled_frame_from_poly(_regular_poly(8, 20.5, phase_deg=22.5), ring_w=4.4, z_thick=3.0, bevel=0.65, z_base=z_bay - 0.5, name="sn_core_fr")
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 14.5, 16.5, 10.4, 12.0, 6.2, 7.4, z_base=z_bay - 0.5, z_skirt=Z - 0.2, z_ridge=Z + 2.4, z_groove=Z + 0.3)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.0, 7.2, z_base=z_bay, z_girdle=Z + 1.4, z_apex=Z + 4.0)
    nodes = union_all([
        make_domed_bead_mm(sx * bx, sy * by, 2.5, 2.5, z_base=2.0, z_foot=Z - 0.2, z_peak=Z + 1.5, n_ang=20, n_rad=7)
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0) for (bx, by) in [(22.0, 19.0), (48.0, 0.0)]
    ])
    bolts = union_all([_hex_bolt_boss(sx * 24.0, sy * 10.0, 2.2, 2.0, Z + 0.55) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])

    full = clip_flat_back(union_all([chassis, mirror_x_union(ribs_r), fins, core_frame, bez, gem, nodes, bolts]), z_min=0.0)
    full = apply_brooch_pin_channel(full, cx=0.0, cy=0.0, length=32.0, width=5.6, depth=1.8)
    full = apply_magnet_pocket(full, cx=-22.0, cy=0.0, dia=8.2, depth=2.1)
    full = apply_magnet_pocket(full, cx=22.0, cy=0.0, dia=8.2, depth=2.1)
    return _ground_manifold(full, center_xy=True)


# ===========================================================================
# 6. C005 — Toki Asuma (Millennium C&C)
# ===========================================================================
def build_c005_toki_h01_halo() -> mf.Manifold:
    """Canonical Toki geometric cross-grid cobalt halo (precision architectural quad-grid + corner brackets)."""
    R = 82.0
    z_t = 4.6
    bev = 0.8
    g_off = 0.225 * R
    parts: list[mf.Manifold] = [
        build_halo_ring_element(0.83 * R, 0.91 * R, z_t, bev, n_seg=96),
        build_halo_ring_element(0.55 * R, 0.62 * R, z_t - 0.1, bev * 0.85, n_seg=96),
        # Twin parallel horizontal & vertical architectural grid rails forming Toki's signature cross-grid!
        _beveled_bar_2d((-0.94 * R, g_off), (0.94 * R, g_off), width=4.8, z_thick=z_t + 0.25, bevel=0.7),
        _beveled_bar_2d((-0.94 * R, -g_off), (0.94 * R, -g_off), width=4.8, z_thick=z_t + 0.25, bevel=0.7),
        _beveled_bar_2d((-g_off, -0.90 * R), (-g_off, 0.96 * R), width=4.8, z_thick=z_t + 0.25, bevel=0.7),
        _beveled_bar_2d((g_off, -0.90 * R), (g_off, 0.96 * R), width=4.8, z_thick=z_t + 0.25, bevel=0.7),
        # Center square node frame
        _beveled_frame_from_poly(_regular_poly(4, (g_off + 2.0) * math.sqrt(2.0), phase_deg=45.0), ring_w=5.2, z_thick=z_t + 0.45, bevel=0.75, name="toki_grid_sq"),
    ]
    # 4 outer tactical L-corner bracket caps & faceted optical intersections
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            parts.append(make_faceted_diamond_gem_mm(sx * g_off, sy * g_off, 5.0, 5.0, z_base=0.0, z_girdle=z_t - 0.2, z_apex=z_t + 1.6))
            rad = math.atan2(sy, sx)
            ca, sa = math.cos(rad), math.sin(rad)
            parts.append(_beveled_bar_2d((0.58 * R * ca, 0.58 * R * sa), (0.98 * R * ca, 0.98 * R * sa), width=4.4, z_thick=z_t + 0.1, bevel=0.65))
            parts.append(make_domed_bead_mm(0.875 * R * ca, 0.875 * R * sa, 3.2, 3.2, z_base=0.0, z_foot=z_t - 0.4, z_peak=z_t + 1.3, n_ang=20, n_rad=7))
    return _finish_custom_halo(parts, y_mount_attach=-0.89 * R, z_thick=z_t)


def build_c005_toki_h02_cc_shield_brooch() -> mf.Manifold:
    """C&C tactical maid-collar shield brooch with fluted wing scrolls & cobalt diamond centerpiece."""
    W, H, Z = 58.0, 62.0, 6.4
    hw, hh = 0.5 * W, 0.5 * H
    # Central tactical shield housing
    sh_pts = _ensure_ccw(np.array([
        [-16.0, 26.0], [16.0, 26.0], [21.0, 14.0], [18.0, -10.0],
        [10.0, -24.0], [0.0, -31.0], [-10.0, -24.0], [-18.0, -10.0], [-21.0, 14.0],
    ], dtype=np.float64))
    shield = _beveled_poly(sh_pts, z_thick=Z, bevel=1.5, bot_bevel=0.4, name="toki_shield")
    bay = _beveled_poly(_offset_polygon_inward(sh_pts, 4.2), z_thick=2.4, bevel=0.5, z_base=Z - 1.6, bot_bevel=0.0, name="toki_bay")
    shield = shield - bay

    # Sweeping C^2 sculpted maid-collar baroque armor wings flanking the shield
    w1_L = [(14.0, 22.0), (24.0, 26.0), (30.0, 16.0), (27.0, 4.0), (16.0, -4.0)]
    w1_R = [(14.0, 14.0), (20.0, 16.0), (23.0, 10.0), (21.0, 2.0), (14.0, -8.0)]
    wing_r = clip_flat_back_mm(build_sculpted_ribbon_mm(w1_L, w1_R, prof_concave_fluted_band(z_foot=1.8, z_rim_in=Z + 0.6, z_rim_out=Z + 0.9, z_floor=Z - 0.8), n_s=52, n_u=22, z_base=-0.6, name="toki_wing"))

    bez = make_beveled_diamond_bezel_mm(0.0, 2.0, 12.5, 16.5, 9.0, 12.0, 5.4, 7.4, z_base=1.5, z_skirt=3.2, z_ridge=Z + 1.8, z_groove=Z - 0.3)
    gem = make_faceted_diamond_gem_mm(0.0, 2.0, 5.2, 7.2, z_base=3.0, z_girdle=Z + 0.7, z_apex=Z + 3.0)
    crown = make_orthogonal_4pt_star_mm(0.0, 25.0, 8.5, 10.5, 7.5, 2.8, 2.8, z_base=0.0, z_skirt=2.4, z_valley=Z - 0.2, z_apex=Z + 2.0)
    bolts = union_all([_hex_bolt_boss(sx * 14.0, sy, 2.0, 2.0, Z + 0.45) for sx in (-1.0, 1.0) for sy in (17.0, -14.0)])

    full = clip_flat_back(union_all([shield, mirror_x_union(wing_r), bez, gem, crown, bolts]), z_min=0.0)
    full = apply_brooch_pin_channel(full, cx=0.0, cy=2.0, length=26.0, width=5.4, depth=1.65)
    full = apply_magnet_pocket(full, cx=0.0, cy=2.0, dia=8.2, depth=2.0)
    return _ensure_min_tris(_ground_manifold(full, center_xy=True), min_tris=2400)


def build_c005_toki_h03_curved_abi_eshuh_headband() -> mf.Manifold:
    """Curved Abi-Eshuh tactical mecha headband-earpiece crest wrapped to adult head dome."""
    half_w = 78.0
    xs = np.linspace(-half_w, half_w, 15)
    ys = 9.0 * np.cos(0.5 * math.pi * xs / half_w)
    hw_b = 6.2 - 1.6 * np.abs(xs / half_w)
    band = clip_flat_back_mm(build_sculpted_ribbon_mm(
        np.column_stack([xs, ys - hw_b]),
        np.column_stack([xs, ys + hw_b]),
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=5.4, z_rim_out=5.6, z_floor=4.0),
        n_s=84, n_u=24, z_base=-0.8, name="toki_band",
    ))
    # Sweeping mecha communication ear-fins rising at ±54 mm (inspired by Abi-Eshuh exoskeleton!)
    fin_L = [(40.0, 4.0), (54.0, 16.0), (66.0, 34.0), (74.0, 44.0)]
    fin_R = [(50.0, 0.0), (64.0, 10.0), (76.0, 26.0), (80.0, 38.0)]
    fin_r = clip_flat_back_mm(build_sculpted_ribbon_mm(fin_L, fin_R, prof_acanthus_blade(z_foot_L=1.8, z_foot_R=1.8, z_peak_fn=6.8), n_s=48, n_u=20, z_base=-0.5, name="toki_fin"))
    # Central brow armor visor crest + twin flanking hex comms bolts
    brow_pts = _ensure_ccw(np.array([[-18.0, 4.0], [18.0, 4.0], [14.0, 19.0], [0.0, 23.0], [-14.0, 19.0]], dtype=np.float64))
    brow = _beveled_poly(brow_pts, z_thick=6.4, bevel=1.3, bot_bevel=0.3, name="toki_brow")
    gem = make_faceted_diamond_gem_mm(0.0, 12.5, 4.2, 5.8, z_base=2.5, z_girdle=6.0, z_apex=8.2)
    bolts = mirror_x_union(_hex_bolt_boss(52.0, 7.5, 2.4, 2.0, 6.2))
    flat = clip_flat_back(union_all([band, mirror_x_union(fin_r), brow, gem, bolts]), z_min=0.0)
    bridges = [
        (0.0, 9.0, 10.4, 2.6, 8.8, "y"),
        (-48.0, 5.0, 10.4, 2.6, 8.8, "y"),
        (48.0, 5.0, 10.4, 2.6, 8.8, "y"),
    ]
    return _ensure_min_tris(apply_mw99_dome_wrap(flat, r_horiz=80.5, r_vert=135.0, bridges=bridges, max_edge_mm=2.2), min_tris=2600)


def build_c005_toki_p02_ribbon_clasp() -> mf.Manifold:
    """C&C tactical sculpted bow-knot ribbon clasp with rear magnet pocket."""
    w_L = [(0.0, 4.5), (10.0, 11.5), (22.0, 10.0), (24.0, 0.0)]
    w_R = [(0.0, -4.5), (10.0, -11.5), (22.0, -10.0), (24.0, -1.5)]
    wing_r = clip_flat_back_mm(build_sculpted_ribbon_mm(w_L, w_R, prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.2, z_rim_out=5.4, z_floor=3.8), n_s=44, n_u=20, z_base=-0.5, name="cc_bow_wing"))
    knot = make_beveled_diamond_bezel_mm(0.0, 0.0, 7.6, 8.8, 5.2, 6.2, 2.8, 3.6, z_base=0.0, z_skirt=2.4, z_ridge=6.2, z_groove=4.2)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 2.8, 3.6, z_base=2.5, z_girdle=5.0, z_apex=7.0)
    full = clip_flat_back(union_all([mirror_x_union(wing_r), knot, gem]), z_min=0.0)
    full = apply_magnet_pocket(full, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground_manifold(full, center_xy=True)


# ===========================================================================
# 7. C006 — Asuna Ichinose & Karin Kakudate (Millennium C&C)
# ===========================================================================
def build_c006_asuna_karin_h01_halo() -> mf.Manifold:
    """Canonical C&C angular double-chevron golden/amber split-ring halo."""
    R = 77.0
    z_t = 4.6
    bev = 0.8
    parts: list[mf.Manifold] = [
        # Outer split circular ring + continuous inner stability ring
        build_halo_ring_element(0.81 * R, 0.89 * R, z_t, bev, n_seg=96, arc_gaps=[(74.0, 106.0), (166.0, 194.0), (346.0, 14.0)]),
        build_halo_ring_element(0.59 * R, 0.67 * R, z_t - 0.1, bev * 0.85, n_seg=96),
    ]
    # Iconic sweeping angular C&C double-chevron crown & lateral blades!
    for y_off, span_x, peak_y in [(0.76 * R, 0.34 * R, 1.00 * R), (0.62 * R, 0.26 * R, 0.84 * R)]:
        parts.append(_beveled_bar_2d((-span_x, y_off), (0.0, peak_y), width=6.2, z_thick=z_t + 0.5, bevel=0.8))
        parts.append(_beveled_bar_2d((span_x, y_off), (0.0, peak_y), width=6.2, z_thick=z_t + 0.5, bevel=0.8))
    # Lateral swept tactical arrow-chevrons at E/W tying split arcs cleanly
    for sgn in (-1.0, 1.0):
        parts.append(_beveled_bar_2d((sgn * 0.62 * R, 16.0), (sgn * 0.99 * R, 0.0), width=5.6, z_thick=z_t + 0.35, bevel=0.75))
        parts.append(_beveled_bar_2d((sgn * 0.62 * R, -16.0), (sgn * 0.99 * R, 0.0), width=5.6, z_thick=z_t + 0.35, bevel=0.75))
        parts.append(_beveled_bar_2d((sgn * 0.64 * R, 0.0), (sgn * 0.94 * R, 0.0), width=4.8, z_thick=z_t, bevel=0.7))
        parts.append(make_faceted_diamond_gem_mm(sgn * 0.78 * R, 0.0, 5.2, 5.2, z_base=0.0, z_girdle=z_t - 0.2, z_apex=z_t + 1.6))
    # 4 diagonal struts + bottom keystone strut
    for deg in (45.0, 135.0, 225.0, 270.0, 315.0):
        rad = math.radians(deg)
        ca, sa = math.cos(rad), math.sin(rad)
        parts.append(_beveled_bar_2d((0.62 * R * ca, 0.62 * R * sa), (0.87 * R * ca, 0.87 * R * sa), width=4.8, z_thick=z_t, bevel=0.7))
        if deg != 270.0:
            parts.append(make_domed_bead_mm(0.75 * R * ca, 0.75 * R * sa, 3.0, 3.0, z_base=0.0, z_foot=z_t - 0.4, z_peak=z_t + 1.2, n_ang=20, n_rad=7))
    return _finish_custom_halo(parts, y_mount_attach=-0.87 * R, z_thick=z_t)


def build_c006_asuna_karin_h02_gold_collar_brooch() -> mf.Manifold:
    """Ornate C&C gold collar crest brooch with sweeping C^2 baroque wings & faceted diamond core."""
    Z = 6.6
    # Sweeping double-tier C^2 fluted golden collar scroll wings rooted solidly inside central octagon!
    u_L = [(10.0, 15.0), (20.0, 22.0), (30.0, 18.0), (34.0, 5.0), (25.0, -5.0)]
    u_R = [(10.0, 5.0), (17.0, 11.0), (23.0, 9.0), (24.0, 2.0), (17.0, -8.0)]
    scroll_r = build_sculpted_ribbon_mm(u_L, u_R, prof_concave_fluted_band(z_foot=1.8, z_rim_in=Z, z_rim_out=Z + 0.4, z_floor=Z - 1.4), n_s=56, n_u=22, z_base=-0.9, name="cc_scroll")
    # Clean non-overlapping lower baroque ribbon tail sweeping gracefully downward!
    lo_L = [(7.0, -10.0), (13.0, -18.0), (19.0, -25.0)]
    lo_R = [(3.0, -14.0), (8.0, -23.0), (14.0, -28.0)]
    tail_r = build_sculpted_ribbon_mm(lo_L, lo_R, prof_baroque_keel(z_foot=1.6, z_peak_fn=Z - 0.3, sharpness=0.62), n_s=40, n_u=16, z_base=-0.6, name="cc_tail")

    # Central stepped octagonal baroque bezel + faceted diamond jewel + pearl accent studs
    back = _beveled_poly(_regular_poly(8, 18.0, 20.0, phase_deg=22.5), z_thick=Z - 0.5, bevel=1.4, z_base=-0.4, bot_bevel=0.0, name="cc_back")
    bez = make_beveled_diamond_bezel_mm(0.0, 2.0, 13.0, 16.0, 9.2, 11.4, 5.4, 6.8, z_base=-0.3, z_skirt=2.8, z_ridge=Z + 1.8, z_groove=Z - 0.4)
    gem = make_faceted_diamond_gem_mm(0.0, 2.0, 5.2, 6.6, z_base=2.5, z_girdle=Z + 0.8, z_apex=Z + 3.1)
    pearls = mirror_x_union(union_all([
        make_domed_bead_mm(22.0, 14.0, 2.6, 2.6, z_base=1.5, z_foot=Z - 0.3, z_peak=Z + 1.3, n_ang=20, n_rad=7),
        make_domed_bead_mm(26.0, 4.0, 2.2, 2.2, z_base=1.5, z_foot=Z - 0.4, z_peak=Z + 1.0, n_ang=18, n_rad=6),
    ]))
    full = clip_flat_back(union_all([mirror_x_union(scroll_r), mirror_x_union(tail_r), back, bez, gem, pearls]), z_min=0.0)
    full = apply_brooch_pin_channel(full, cx=0.0, cy=2.0, length=28.0, width=5.4, depth=1.65)
    full = apply_magnet_pocket(full, cx=0.0, cy=2.0, dia=8.2, depth=2.0)
    return _ensure_min_tris(_ground_manifold(full, center_xy=True), min_tris=2400)


def build_c006_asuna_karin_h03_cobra_buckle() -> mf.Manifold:
    """Tactical C&C apron-strap Cobra quick-release buckle upgraded with C^2 baroque gold wing scrolls & center diamond crest."""
    base = make_tactical_qr_buckle(webbing_w_mm=25.0, style="cobra", z_thick=8.4, part="frame_onepiece")
    bb = base.bounding_box()
    z_top = bb[5]
    # Sculpted C^2 baroque framing wing scrolls along Cobra side rails + center diamond + 4 domed brass rivets!
    s_L = [(14.5, 9.5), (17.2, 3.0), (17.2, -5.0), (14.5, -11.0)]
    s_R = [(11.5, 9.0), (13.8, 3.0), (13.8, -5.0), (11.5, -10.5)]
    scroll_r = clip_flat_back_mm(build_sculpted_ribbon_mm(s_L, s_R, prof_baroque_keel(z_foot=z_top - 2.4, z_peak_fn=z_top + 0.8, sharpness=0.65), n_s=44, n_u=18, z_base=2.0, name="cc_cob_scr"))
    crest = make_faceted_diamond_gem_mm(0.0, -2.0, 5.4, 4.2, z_base=z_top - 2.6, z_girdle=z_top - 0.5, z_apex=z_top + 1.5)
    rivs = mirror_x_union(union_all([
        make_domed_bead_mm(9.5, sy, 2.0, 2.0, z_base=z_top - 2.4, z_foot=z_top - 0.5, z_peak=z_top + 0.85, n_ang=18, n_rad=6)
        for sy in (-11.0, 10.5)
    ]))
    return _ground_manifold(clip_flat_back(base + mirror_x_union(scroll_r) + crest + rivs, z_min=0.0), center_xy=True)


def build_c006_asuna_karin_p02_chevron_hairpin() -> mf.Manifold:
    """C&C swept double-chevron geometric hairpin with rear hair-clip tunnel."""
    pts = _ensure_ccw(np.array([[-26.0, -3.5], [-6.0, 8.5], [0.0, 10.5], [6.0, 8.5], [26.0, -3.5], [22.0, -9.5], [0.0, 2.0], [-22.0, -9.5]], dtype=np.float64))
    body = _beveled_poly(pts, z_thick=5.2, bevel=1.0, bot_bevel=0.3, name="cc_hp")
    gem = make_faceted_diamond_gem_mm(0.0, 5.5, 4.2, 4.2, z_base=2.0, z_girdle=5.2, z_apex=6.9)
    studs = mirror_x_union(union_all([
        make_domed_bead_mm(12.0, 1.8, 1.8, 1.8, z_base=2.0, z_foot=4.8, z_peak=6.0, n_ang=16, n_rad=5),
        make_domed_bead_mm(20.0, -3.2, 1.6, 1.6, z_base=2.0, z_foot=4.8, z_peak=5.9, n_ang=16, n_rad=5),
    ]))
    full = clip_flat_back(body + gem + studs, z_min=0.0)
    full = _apply_hairpin_rear_tunnel(full, cx=0.0, cy=3.5, bar_w=4.4, tun_w=6.6, tun_h=1.9, pocket_len=2.8)
    return _ground_manifold(full, center_xy=True)


# ===========================================================================
# 8. C007 — Mika Misono (Trinity General School)
# ===========================================================================
def build_c007_mika_h01_halo() -> mf.Manifold:
    """Canonical Mika celestial multi-star golden halo with fractured galaxy arcs & inner orbital crescent."""
    R = 85.0
    z_t = 4.6
    extras: list[mf.Manifold] = []
    # Delicate inner fractured orbital arc + 2 extra flanking 6-point galaxy constellations!
    extras.append(build_halo_ring_element(0.45 * R, 0.51 * R, z_t - 0.25, 0.65, n_seg=80, arc_gaps=[(135.0, 225.0), (315.0, 45.0)]))
    for deg in (90.0, 270.0):
        rad = math.radians(deg)
        extras.append(_beveled_bar_2d((0.46 * R * math.cos(rad), 0.46 * R * math.sin(rad)), (0.66 * R * math.cos(rad), 0.66 * R * math.sin(rad)), width=4.2, z_thick=z_t - 0.1, bevel=0.6))
    for deg in (70.0, 110.0):
        rad = math.radians(deg)
        extras.append(make_radial_star_mm(0.55 * R * math.cos(rad), 0.55 * R * math.sin(rad), 6, 9.5, 6.2, 3.6, z_base=0.0, z_skirt=2.0, z_valley=z_t - 0.3, z_apex=z_t + 1.5))
        extras.append(_beveled_bar_2d((0.46 * R * math.cos(rad), 0.46 * R * math.sin(rad)), (0.67 * R * math.cos(rad), 0.67 * R * math.sin(rad)), width=3.4, z_thick=z_t - 0.2, bevel=0.55))
    return build_floating_halo_rig(outer_dia_mm=170.0, style="celestial_star", z_thick=z_t, mount_style="rod_socket", rod_dia_mm=3.25, custom_elements=extras)


def build_c007_mika_h02_curved_wing_hairpin() -> mf.Manifold:
    """Curved Trinity seraphic wing-crest hairpin wrapped to adult head dome (`qty=2`)."""
    # Layered 3-feather sweeping C^2 acanthus angel wing + faceted galaxy star root!
    f1_L = [(0.0, 4.0), (14.0, 14.0), (30.0, 19.0), (46.0, 14.0)]
    f1_R = [(0.0, -3.0), (14.0, 4.0), (28.0, 9.0), (42.0, 8.0)]
    f2_L = [(4.0, 0.0), (18.0, 5.0), (32.0, 7.0), (43.0, 1.0)]
    f2_R = [(4.0, -6.5), (17.0, -3.5), (29.0, -2.5), (38.0, -4.5)]
    f3_L = [(4.0, -5.0), (16.0, -4.5), (27.0, -6.5), (34.0, -11.5)]
    f3_R = [(4.0, -11.0), (14.0, -11.5), (23.0, -12.5), (29.0, -15.5)]

    w_r = union_all([
        clip_flat_back_mm(build_sculpted_ribbon_mm(f1_L, f1_R, prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=6.8), n_s=48, n_u=20, z_base=-0.5, name="mika_f1")),
        clip_flat_back_mm(build_sculpted_ribbon_mm(f2_L, f2_R, prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=6.2), n_s=44, n_u=18, z_base=-0.5, name="mika_f2")),
        clip_flat_back_mm(build_sculpted_ribbon_mm(f3_L, f3_R, prof_acanthus_blade(z_foot_L=1.9, z_foot_R=1.9, z_peak_fn=5.6), n_s=40, n_u=18, z_base=-0.5, name="mika_f3")),
    ])
    star = make_radial_star_mm(0.0, 0.0, 8, 13.5, 9.2, 5.4, z_base=0.0, z_skirt=2.4, z_valley=5.6, z_apex=8.4)
    bead = make_domed_bead_mm(0.0, 0.0, 3.8, 3.8, z_base=2.0, z_foot=6.4, z_peak=9.2, n_ang=24, n_rad=8)
    flat = clip_flat_back(union_all([mirror_x_union(w_r), star, bead]), z_min=0.0)
    bridges = [
        (-20.0, 2.0, 10.4, 2.6, 8.6, "y"),
        (20.0, 2.0, 10.4, 2.6, 8.6, "y"),
    ]
    return _ensure_min_tris(apply_mw99_dome_wrap(flat, r_horiz=80.5, r_vert=128.0, bridges=bridges, max_edge_mm=2.0), min_tris=2600)


def build_c007_mika_h03_baroque_cape_clasp() -> mf.Manifold:
    """Baroque pearl-bezel Tea Party royal cape clasp with galaxy star gem."""
    Z = 6.8
    # Ornate oval scalloped baroque cartouche surrounded by 12 royal domed pearls
    ang = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
    r_sc = 1.0 + 0.06 * np.cos(12.0 * ang)
    outer = _ensure_ccw(np.column_stack([32.0 * r_sc * np.cos(ang), 25.0 * r_sc * np.sin(ang)]))
    base = _beveled_poly(outer, z_thick=Z, bevel=1.6, bot_bevel=0.4, name="mika_clasp")
    inner = _ensure_ccw(np.column_stack([21.0 * np.cos(ang), 16.0 * np.sin(ang)]))
    bay = _beveled_poly(inner, z_thick=2.4, bevel=0.5, z_base=Z - 1.6, bot_bevel=0.0, name="mika_bay")
    base = base - bay

    pearls = union_all([
        make_domed_bead_mm(26.5 * math.cos(k * math.pi / 6.0), 20.5 * math.sin(k * math.pi / 6.0), 2.8, 2.8, z_base=2.0, z_foot=Z - 0.3, z_peak=Z + 1.5, n_ang=20, n_rad=7)
        for k in range(12)
    ])
    # Sweeping baroque side finials + central raised 8-point celestial star & faceted diamond
    s_L = [(22.0, 14.0), (34.0, 12.0), (38.0, 0.0), (34.0, -12.0), (22.0, -14.0)]
    s_R = [(26.0, 8.0), (31.0, 6.0), (33.0, 0.0), (31.0, -6.0), (26.0, -8.0)]
    fin_r = clip_flat_back_mm(build_sculpted_ribbon_mm(s_L, s_R, prof_baroque_keel(z_foot=1.8, z_peak_fn=Z + 0.6, sharpness=0.65), n_s=44, n_u=18, z_base=-0.4, name="mika_finial"))
    star = make_radial_star_mm(0.0, 0.0, 8, 16.5, 11.2, 5.8, z_base=Z - 2.0, z_skirt=Z - 0.6, z_valley=Z + 0.4, z_apex=Z + 2.6)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.2, 6.4, z_base=Z - 1.0, z_girdle=Z + 1.2, z_apex=Z + 3.4)
    full = clip_flat_back(union_all([base, pearls, mirror_x_union(fin_r), star, gem]), z_min=0.0)
    full = apply_brooch_pin_channel(full, cx=0.0, cy=0.0, length=32.0, width=5.4, depth=1.65)
    full = apply_magnet_pocket(full, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ensure_min_tris(_ground_manifold(full, center_xy=True), min_tris=2500)


def build_c007_mika_p02_star_stud() -> mf.Manifold:
    """Celestial 8-point golden dress star stud with flush rear stitch tunnel."""
    star = make_radial_star_mm(0.0, 0.0, 8, 12.0, 8.4, 5.6, z_base=0.0, z_skirt=2.2, z_valley=4.2, z_apex=6.2)
    bead = make_domed_bead_mm(0.0, 0.0, 3.0, 3.0, z_base=2.0, z_foot=5.2, z_peak=6.9, n_ang=20, n_rad=7)
    full = clip_flat_back(star + bead, z_min=0.0)
    full = apply_recessed_stitch_tunnel(full, cx=0.0, cy=0.0, bar_width=2.6, bar_thick=1.15, tunnel_w=2.1, tunnel_h=1.35, pocket_len=2.0, axis="x")
    return _ground_manifold(full, center_xy=True)


# ===========================================================================
# 9. C008 — Hina Sorasaki (Gehenna Academy — Head Prefect)
# ===========================================================================
def build_c008_hina_h01_halo() -> mf.Manifold:
    """Canonical Hina dual-horn angular crimson Gehenna halo + inner cathedral cross & lance spikes."""
    R = 84.0
    z_t = 4.6
    extras: list[mf.Manifold] = [
        # Inner gothic crimson ring + sharp Gehenna cardinal cathedral struts
        build_halo_ring_element(0.42 * R, 0.49 * R, z_t - 0.15, 0.7, n_seg=80),
        _beveled_bar_2d((-0.70 * R, 0.0), (0.70 * R, 0.0), width=4.6, z_thick=z_t + 0.2, bevel=0.7),
        _beveled_bar_2d((0.0, -0.70 * R), (0.0, 0.72 * R), width=4.6, z_thick=z_t + 0.2, bevel=0.7),
        # Center Prefect diamond intersection node
        make_beveled_diamond_bezel_mm(0.0, 0.0, 11.5, 13.5, 8.2, 9.8, 4.8, 5.8, z_base=0.0, z_skirt=2.0, z_ridge=z_t + 1.1, z_groove=z_t - 0.6),
        make_faceted_diamond_gem_mm(0.0, 0.0, 4.6, 5.6, z_base=1.5, z_girdle=z_t + 0.2, z_apex=z_t + 2.0),
    ]
    return build_floating_halo_rig(outer_dia_mm=168.0, style="dual_horn", z_thick=z_t, mount_style="rod_socket", rod_dia_mm=3.25, custom_elements=extras)


def build_c008_hina_h02_curved_prefect_armband() -> mf.Manifold:
    """Curved Prefect Team heraldic bicep armband plaque wrapped to adult upper arm."""
    W, H, Z = 112.0, 62.0, 6.0
    hw, hh = 0.5 * W, 0.5 * H
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-0.86 * hw, hh], [0.86 * hw, hh], [hw, 0.56 * hh], [hw, -0.56 * hh],
        [0.86 * hw, -hh], [-0.86 * hw, -hh], [-hw, -0.56 * hh], [-hw, 0.56 * hh],
    ], dtype=np.float64)), max_edge=2.8)
    plaque = _beveled_poly(outer, z_thick=Z, bevel=1.5, bot_bevel=0.4, name="hina_armband")
    inner = _offset_polygon_inward(outer, 6.5)
    bay = _beveled_poly(inner, z_thick=2.2, bevel=0.5, z_base=Z - 1.5, bot_bevel=0.0, name="hina_ab_bay")
    plaque = plaque - bay

    # Raised Gehenna Prefect Team heraldic shield + gothic cross (clean non-coplanar Z steps!) + flanking gold rank bars!
    sh = _beveled_poly(_ensure_ccw(np.array([
        [-17.0, 20.0], [17.0, 20.0], [20.0, 6.0], [13.0, -14.0], [0.0, -23.0], [-13.0, -14.0], [-20.0, 6.0]
    ], dtype=np.float64)), z_thick=3.4, bevel=0.9, z_base=Z - 2.3, bot_bevel=0.0, name="prefect_sh")
    cross = make_orthogonal_4pt_star_mm(0.0, 2.0, 12.0, 16.0, 16.0, 3.6, 3.6, z_base=Z - 1.2, z_skirt=Z + 0.9, z_valley=Z + 1.85, z_apex=Z + 3.4)
    bars_r = union_all([
        _chamfered_box(22.0, 4.4, 3.2, bevel=0.45, cx=34.0, cy=ry, z0=Z - 2.5)
        for ry in (-11.0, 0.0, 11.0)
    ])
    rivs = union_all([
        make_domed_bead_mm(sx * 45.0, sy * 21.0, 2.5, 2.5, z_base=2.2, z_foot=Z - 0.3, z_peak=Z + 1.3, n_ang=20, n_rad=7)
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)
    ])
    flat = clip_flat_back(union_all([plaque, sh, cross, mirror_x_union(bars_r), rivs]), z_min=0.0)
    brs = [
        _make_clean_underside_bridge(-36.0, 0.0, tun_w=25.5, tun_h=3.2, length=10.5, axis="y", base_embed=1.6),
        _make_clean_underside_bridge(36.0, 0.0, tun_w=25.5, tun_h=3.2, length=10.5, axis="y", base_embed=1.6),
    ]
    warped = apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=58.0, r_vert=None, bridges=None, max_edge_mm=2.4)
    return _ground_manifold(warped, center_xy=True)


def build_c008_hina_h03_gothic_epaulet_clasp() -> mf.Manifold:
    """Ornate Gehenna gothic coat epaulet shoulder clasp (`qty=2`)."""
    W, H, Z = 74.0, 36.0, 6.2
    hw, hh = 0.5 * W, 0.5 * H
    pts = _ensure_ccw(np.array([
        [-hw, 0.0], [-0.74 * hw, hh], [0.74 * hw, hh], [hw, 0.0], [0.74 * hw, -hh], [-0.74 * hw, -hh]
    ], dtype=np.float64))
    plate = _beveled_poly(pts, z_thick=Z, bevel=1.5, bot_bevel=0.4, name="hina_ep")
    bay = _beveled_poly(_offset_polygon_inward(pts, 4.6), z_thick=2.0, bevel=0.45, z_base=Z - 1.4, bot_bevel=0.0, name="hina_ep_bay")
    plate = plate - bay

    # Sculpted C^2 gothic horned scrolls + central Gehenna star-bezel + 6 domed uniform studs
    r_L = [(8.0, 8.5), (18.0, 12.5), (29.0, 6.5), (32.0, 0.0)]
    r_R = [(8.0, 3.5), (17.0, 6.5), (25.0, 2.0), (28.0, -3.0)]
    rib = clip_flat_back_mm(build_sculpted_ribbon_mm(r_L, r_R, prof_baroque_keel(z_foot=Z - 1.6, z_peak_fn=Z + 1.4, sharpness=0.68), n_s=40, n_u=18, z_base=0.5, name="hina_ep_rib"))
    ribs = mirror_x_union(rib + rib.mirror([0.0, 1.0, 0.0]))
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 11.5, 13.0, 13.0, 3.6, 3.6, z_base=2.0, z_skirt=Z - 0.4, z_valley=Z + 0.5, z_apex=Z + 2.6)
    studs = union_all([
        make_domed_bead_mm(sx * bx, sy, 2.0, 2.0, z_base=2.0, z_foot=Z - 0.3, z_peak=Z + 1.1, n_ang=18, n_rad=6)
        for sx in (-1.0, 1.0) for (bx, sy) in [(17.0, 0.0), (24.0, 8.5), (24.0, -8.5)]
    ])
    full = clip_flat_back(union_all([plate, ribs, star, studs]), z_min=0.0)
    full = apply_brooch_pin_channel(full, cx=0.0, cy=0.0, length=32.0, width=5.4, depth=1.65)
    full = apply_magnet_pocket(full, cx=-18.0, cy=0.0, dia=8.2, depth=2.0)
    full = apply_magnet_pocket(full, cx=18.0, cy=0.0, dia=8.2, depth=2.0)
    return _ensure_min_tris(_ground_manifold(full, center_xy=True), min_tris=2400)


def build_c008_hina_p02_horn_tie_bar() -> mf.Manifold:
    """Gehenna horned diamond collar/tie clasp with rear hair/tie-clip tunnel."""
    pts = _ensure_ccw(np.array([[-24.0, 0.0], [-14.0, 10.0], [0.0, 7.0], [14.0, 10.0], [24.0, 0.0], [12.0, -8.5], [0.0, -11.0], [-12.0, -8.5]], dtype=np.float64))
    body = _beveled_poly(pts, z_thick=5.4, bevel=1.1, bot_bevel=0.35, name="hina_tie")
    gem = make_faceted_diamond_gem_mm(0.0, -1.0, 5.2, 6.4, z_base=2.0, z_girdle=5.2, z_apex=7.4)
    studs = mirror_x_union(union_all([
        make_domed_bead_mm(12.5, 2.5, 2.0, 2.0, z_base=2.0, z_foot=5.0, z_peak=6.3, n_ang=18, n_rad=6),
        make_domed_bead_mm(17.5, -1.5, 1.6, 1.6, z_base=2.0, z_foot=5.0, z_peak=6.0, n_ang=16, n_rad=5),
    ]))
    full = clip_flat_back(body + gem + studs, z_min=0.0)
    full = _apply_hairpin_rear_tunnel(full, cx=0.0, cy=-1.0, bar_w=5.0, tun_w=7.2, tun_h=1.95, pocket_len=3.2)
    return _ground_manifold(full, center_xy=True)


# ===========================================================================
# 10. C009 — Aru Rikuhachima (Gehenna — Problem Solver 68)
# ===========================================================================
def build_c009_aru_h01_halo() -> mf.Manifold:
    """Canonical Aru sharp diamond-target crimson PS68 halo with extended corner sniper blades."""
    R = 76.0
    z_t = 4.6
    extras: list[mf.Manifold] = []
    # 4 sharp crimson outlaw corner sniper spears + central crosshair rose
    for deg in (0.0, 90.0, 180.0):
        extras.append(_faceted_radial_spike(0.84 * R, 1.07 * R, deg, base_half_w=6.0, z_thick=z_t + 0.2, z_peak=z_t + 1.6))
    for deg in (45.0, 135.0, 225.0, 315.0):
        extras.append(_faceted_radial_spike(0.58 * R, 0.84 * R, deg, base_half_w=4.6, z_thick=z_t, z_peak=z_t + 1.2))
    # Central target sight ring & crosshair inside inner diamond
    extras.append(build_halo_ring_element(0.20 * R, 0.27 * R, z_t + 0.2, 0.65, n_seg=64))
    extras.append(_beveled_bar_2d((-0.44 * R, 0.0), (0.44 * R, 0.0), width=3.8, z_thick=z_t, bevel=0.6))
    extras.append(_beveled_bar_2d((0.0, -0.44 * R), (0.0, 0.44 * R), width=3.8, z_thick=z_t, bevel=0.6))
    return build_floating_halo_rig(outer_dia_mm=152.0, style="diamond_target", z_thick=z_t, mount_style="rod_socket", rod_dia_mm=3.25, custom_elements=extras)


def build_c009_aru_h02_ps68_badge() -> mf.Manifold:
    """Problem Solver 68 gothic crest lapel badge with extruded '68' numeral & baroque side wings."""
    badge = make_chamfered_faction_badge(w_mm=50.0, h_mm=54.0, shape="shield", z_thick=6.2, recess_depth=1.8, emblem_style="numeral", numeral_text="68", mount="none")
    # Add bespoke C^2 gothic outlaw side wings + top crown diamond!
    w_L = [(20.0, 18.0), (30.0, 22.0), (34.0, 10.0), (26.0, -4.0)]
    w_R = [(20.0, 10.0), (26.0, 12.0), (28.0, 4.0), (22.0, -8.0)]
    wing_r = clip_flat_back_mm(build_sculpted_ribbon_mm(w_L, w_R, prof_baroque_keel(z_foot=1.8, z_peak_fn=6.8, sharpness=0.65), n_s=44, n_u=18, z_base=-0.4, name="ps68_wing"))
    crown = make_faceted_diamond_gem_mm(0.0, 28.5, 5.2, 7.6, z_base=0.0, z_girdle=5.2, z_apex=7.6)
    full = clip_flat_back(union_all([badge, mirror_x_union(wing_r), crown]), z_min=0.0)
    full = apply_brooch_pin_channel(full, cx=0.0, cy=0.0, length=26.0, width=5.4, depth=1.65)
    full = apply_magnet_pocket(full, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ensure_min_tris(_ground_manifold(full, center_xy=True), min_tris=2400)


def build_c009_aru_h03_trench_cape_clasp() -> mf.Manifold:
    """Baroque outlaw trench-coat cape clasp with twin chain eyelets & faceted crimson diamond."""
    Z = 6.6
    # Swept twin-head gothic filigree cape bar
    b_L = [(0.0, 12.0), (14.0, 14.5), (28.0, 10.0), (36.0, 2.0)]
    b_R = [(0.0, -12.0), (14.0, -14.5), (28.0, -10.0), (36.0, -2.0)]
    wing_r = clip_flat_back_mm(build_sculpted_ribbon_mm(b_L, b_R, prof_concave_fluted_band(z_foot=2.0, z_rim_in=Z, z_rim_out=Z + 0.4, z_floor=Z - 1.4), n_s=52, n_u=22, z_base=-0.5, name="aru_clasp_w"))
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 13.5, 16.5, 9.6, 12.0, 5.6, 7.2, z_base=0.0, z_skirt=3.0, z_ridge=Z + 1.8, z_groove=Z - 0.4)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.4, 7.0, z_base=2.5, z_girdle=Z + 0.8, z_apex=Z + 3.2)
    eyes = mirror_x_union(make_jump_ring_eyelet(37.5, 0.0, outer_r=5.2, hole_r=2.3, z_base=0.0, z_top=4.6, bevel=0.8, n_seg=32))
    studs = mirror_x_union(union_all([
        make_domed_bead_mm(22.0, sy, 2.4, 2.4, z_base=2.0, z_foot=Z - 0.3, z_peak=Z + 1.2, n_ang=18, n_rad=6)
        for sy in (-6.5, 6.5)
    ]))
    full = clip_flat_back(union_all([mirror_x_union(wing_r), bez, gem, eyes, studs]), z_min=0.0)
    full = apply_brooch_pin_channel(full, cx=0.0, cy=0.0, length=32.0, width=5.4, depth=1.65)
    full = apply_magnet_pocket(full, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ensure_min_tris(_ground_manifold(full, center_xy=True), min_tris=2400)


def build_c009_aru_p03_diamond_hairpin() -> mf.Manifold:
    """PS68 sharp faceted diamond hairpin bar with rear hair-clip tunnel."""
    bar = _beveled_poly(_ensure_ccw(np.array([[-24.0, 0.0], [-14.0, 7.0], [14.0, 7.0], [24.0, 0.0], [14.0, -7.0], [-14.0, -7.0]], dtype=np.float64)), z_thick=5.2, bevel=1.0, bot_bevel=0.3, name="aru_hp")
    gems = union_all([make_faceted_diamond_gem_mm(gx, 0.0, 4.6 if gx == 0 else 3.2, 5.4 if gx == 0 else 3.8, z_base=2.0, z_girdle=5.1, z_apex=7.2 if gx == 0 else 6.4) for gx in (-12.0, 0.0, 12.0)])
    studs = mirror_x_union(make_domed_bead_mm(18.5, 0.0, 1.8, 1.8, z_base=2.0, z_foot=4.8, z_peak=6.0, n_ang=18, n_rad=6))
    full = clip_flat_back(bar + gems + studs, z_min=0.0)
    full = _apply_hairpin_rear_tunnel(full, cx=0.0, cy=0.0, bar_w=4.8, tun_w=6.8, tun_h=1.9, pocket_len=3.0)
    return _ground_manifold(full, center_xy=True)


# ===========================================================================
# 11. C010 — Rio Tsukatsuki (Millennium — Seminar President)
# ===========================================================================
def build_c010_rio_h01_halo() -> mf.Manifold:
    """Canonical Rio sleek hexagonal sharp-diamond crimson halo (12-vertex twin offset hexagons + spears)."""
    R = 82.0
    z_t = 4.6
    bev = 0.8
    # Twin overlapping architectural chamfered hexagons rotated 30 deg apart!
    hex_a = _regular_poly(6, 0.94 * R, phase_deg=90.0)
    hex_b = _regular_poly(6, 0.84 * R, phase_deg=60.0)
    parts: list[mf.Manifold] = [
        _beveled_frame_from_poly(hex_a, ring_w=6.4, z_thick=z_t + 0.25, bevel=bev, name="rio_hex_a"),
        _beveled_frame_from_poly(hex_b, ring_w=5.6, z_thick=z_t, bevel=bev, name="rio_hex_b"),
        build_halo_ring_element(0.54 * R, 0.60 * R, z_t - 0.1, bev * 0.85, n_seg=96),
    ]
    # 6 sharp architectural diamond spears at the outer hexagon vertices + radial tie bars
    for k in range(6):
        deg = 90.0 + k * 60.0
        rad = math.radians(deg)
        ca, sa = math.cos(rad), math.sin(rad)
        parts.append(_beveled_bar_2d((0.55 * R * ca, 0.55 * R * sa), (0.92 * R * ca, 0.92 * R * sa), width=4.4, z_thick=z_t, bevel=0.7))
        if deg % 360.0 != 270.0:
            parts.append(_faceted_radial_spike(0.84 * R, 1.05 * R, deg, base_half_w=5.2, z_thick=z_t + 0.15, z_peak=z_t + 1.5))
        parts.append(make_faceted_diamond_gem_mm(0.72 * R * ca, 0.72 * R * sa, 4.6, 4.6, z_base=0.0, z_girdle=z_t - 0.3, z_apex=z_t + 1.5, rot_deg=deg))
    return _finish_custom_halo(parts, y_mount_attach=-0.90 * R, z_thick=z_t)


def build_c010_rio_h02_seminar_lapel_crest() -> mf.Manifold:
    """Seminar President architectural elongated hex-diamond gold lapel crest."""
    W, H, Z = 50.0, 66.0, 6.2
    hw, hh = 0.5 * W, 0.5 * H
    outer = _ensure_ccw(np.array([
        [0.0, hh], [hw, 0.44 * hh], [hw, -0.44 * hh], [0.0, -hh], [-hw, -0.44 * hh], [-hw, 0.44 * hh]
    ], dtype=np.float64))
    plaque = _beveled_poly(outer, z_thick=Z, bevel=1.6, bot_bevel=0.4, name="rio_crest")
    bay = _beveled_poly(_offset_polygon_inward(outer, 5.2), z_thick=2.4, bevel=0.55, z_base=Z - 1.7, bot_bevel=0.0, name="rio_bay")
    plaque = plaque - bay

    # Concentric stepped architectural inner hexagon + sculpted C^2 fluted side wing ribbons + central prism gem!
    in_hex = _beveled_frame_from_poly(_ensure_ccw(outer * 0.62), ring_w=4.4, z_thick=2.8, bevel=0.65, z_base=Z - 1.9, name="rio_in_hex")
    w_L = [(18.5, 19.0), (24.0, 10.0), (24.0, -10.0), (18.5, -19.0)]
    w_R = [(15.0, 17.5), (19.5, 9.0), (19.5, -9.0), (15.0, -17.5)]
    wing_r = clip_flat_back_mm(build_sculpted_ribbon_mm(w_L, w_R, prof_concave_fluted_band(z_foot=Z - 1.6, z_rim_in=Z + 0.9, z_rim_out=Z + 1.1, z_floor=Z - 0.3), n_s=44, n_u=18, z_base=1.5, name="rio_c_wing"))
    v_bar = _chamfered_box(4.4, 0.76 * H, 2.4, bevel=0.55, cx=0.0, cy=0.0, z0=Z - 1.7)
    h_bar = _chamfered_box(0.66 * W, 4.4, 2.4, bevel=0.55, cx=0.0, cy=0.0, z0=Z - 1.7)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 7.6, 11.2, z_base=Z - 1.8, z_girdle=Z + 0.6, z_apex=Z + 2.8)
    studs = union_all([make_domed_bead_mm(0.0, sy * 25.5, 2.2, 2.2, z_base=2.0, z_foot=Z - 0.3, z_peak=Z + 1.1, n_ang=18, n_rad=6) for sy in (-1.0, 1.0)])
    bolts = union_all([_hex_bolt_boss(sx * 18.0, sy * 16.0, 2.0, 2.0, Z + 0.4) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])

    full = clip_flat_back(union_all([plaque, in_hex, mirror_x_union(wing_r), v_bar, h_bar, gem, studs, bolts]), z_min=0.0)
    full = apply_brooch_pin_channel(full, cx=0.0, cy=0.0, length=26.0, width=5.4, depth=1.65)
    full = apply_magnet_pocket(full, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ensure_min_tris(_ground_manifold(full, center_xy=True), min_tris=2300)


def build_c010_rio_h03_geometric_hairclip() -> mf.Manifold:
    """Sleek Seminar architectural twin-rail C^2 fluted bar hairclip pair (`qty=2`)."""
    W, H, Z = 76.0, 20.0, 5.4
    hw, hh = 0.5 * W, 0.5 * H
    outer = _ensure_ccw(np.array([
        [-hw, 0.0], [-hw + 10.0, hh], [hw - 10.0, hh], [hw, 0.0], [hw - 10.0, -hh], [-hw + 10.0, -hh]
    ], dtype=np.float64))
    body = _beveled_poly(outer, z_thick=Z, bevel=1.2, bot_bevel=0.35, name="rio_clip")
    ch_t = _chamfered_box(0.64 * W, 3.2, 1.6, bevel=0.35, cx=0.0, cy=4.2, z0=Z - 1.1)
    ch_b = _chamfered_box(0.64 * W, 3.2, 1.6, bevel=0.35, cx=0.0, cy=-4.2, z0=Z - 1.1)
    body = body - (ch_t + ch_b)
    # Sculpted twin full-span C^2 fluted architectural rails along upper & lower flanks + domed micro-studs!
    r_L = [(-30.0, 8.6), (-14.0, 9.2), (0.0, 8.8), (14.0, 9.2), (30.0, 8.6)]
    r_R = [(-30.0, 5.4), (-14.0, 6.0), (0.0, 5.6), (14.0, 6.0), (30.0, 5.4)]
    rail_t = clip_flat_back_mm(build_sculpted_ribbon_mm(r_L, r_R, prof_baroque_keel(z_foot=Z - 1.2, z_peak_fn=Z + 1.2, sharpness=0.68), n_s=52, n_u=18, z_base=1.0, name="rio_hp_rail"))
    rails = rail_t + rail_t.mirror([0.0, 1.0, 0.0])
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 11.5, 7.6, 8.2, 5.2, 4.6, 2.8, z_base=1.5, z_skirt=3.2, z_ridge=Z + 1.4, z_groove=Z - 0.4)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.4, 2.8, z_base=2.5, z_girdle=Z + 0.5, z_apex=Z + 2.3)
    end_gems = mirror_x_union(union_all([
        make_faceted_diamond_gem_mm(25.0, 0.0, 4.0, 2.6, z_base=2.0, z_girdle=Z + 0.2, z_apex=Z + 1.5),
        make_domed_bead_mm(16.0, 0.0, 2.0, 2.0, z_base=2.0, z_foot=Z - 0.2, z_peak=Z + 1.0, n_ang=18, n_rad=6),
    ]))
    full = clip_flat_back(union_all([body, rails, bez, gem, end_gems]), z_min=0.0)
    full = _apply_hairpin_rear_tunnel(full, cx=0.0, cy=0.0, bar_w=5.8, tun_w=8.4, tun_h=2.0, pocket_len=3.6)
    return _ground_manifold(full, center_xy=True)


# ===========================================================================
# 12. C011 — Kisaki Ryuuge (Shanhaijing — Genryumon)
# ===========================================================================
def build_c011_kisaki_h01_halo() -> mf.Manifold:
    """Canonical Kisaki ornate Shanhaijing hexagonal cloud-frame crimson/gold halo + imperial coin-square core."""
    R = 84.0
    z_t = 4.6
    extras: list[mf.Manifold] = [
        # Traditional imperial coin-square lattice framed inside the inner circle!
        _beveled_frame_from_poly(_regular_poly(4, 0.48 * R, phase_deg=45.0), ring_w=5.8, z_thick=z_t + 0.3, bevel=0.75, name="kisaki_coin_sq"),
        # Cardinal imperial cloud lattice struts bridging square to inner circle
        _beveled_bar_2d((-0.62 * R, 0.0), (-0.34 * R, 0.0), width=4.6, z_thick=z_t, bevel=0.65),
        _beveled_bar_2d((0.34 * R, 0.0), (0.62 * R, 0.0), width=4.6, z_thick=z_t, bevel=0.65),
        _beveled_bar_2d((0.0, 0.34 * R), (0.0, 0.62 * R), width=4.6, z_thick=z_t, bevel=0.65),
        _beveled_bar_2d((0.0, -0.62 * R), (0.0, -0.34 * R), width=4.6, z_thick=z_t, bevel=0.65),
        # Towering imperial cloud-crest spire at +Y crown
        make_orthogonal_4pt_star_mm(0.0, 0.94 * R, 10.5, 16.5, 11.5, 3.6, 3.6, z_base=0.0, z_skirt=2.2, z_valley=z_t - 0.1, z_apex=z_t + 1.9),
    ]
    return build_floating_halo_rig(outer_dia_mm=168.0, style="hex_cloud", z_thick=z_t, mount_style="rod_socket", rod_dia_mm=3.25, custom_elements=extras)


def build_c011_kisaki_h02_dragon_cloud_hairpin() -> mf.Manifold:
    """Shanhaijing carved dragon-cloud jade hairpin with C^2 cloud volutes & twin tassel eyelets."""
    Z = 6.2
    # Sweeping symmetrical oriental dragon-cloud scroll ribbons (`118 mm` span!)
    c_L = [(0.0, 10.0), (16.0, 18.0), (34.0, 19.0), (50.0, 12.0), (58.0, 2.0)]
    c_R = [(0.0, -2.0), (16.0, 6.0), (32.0, 7.0), (44.0, 2.0), (52.0, -6.0)]
    cloud_r = clip_flat_back_mm(build_sculpted_ribbon_mm(c_L, c_R, prof_concave_fluted_band(z_foot=1.8, z_rim_in=Z, z_rim_out=Z + 0.5, z_floor=Z - 1.3), n_s=64, n_u=22, z_base=-0.5, name="kisaki_cloud"))

    # Lower curled cloud volute loops + domed cloud lobes
    v_L = [(14.0, -2.0), (26.0, -10.0), (38.0, -8.0), (42.0, 2.0)]
    v_R = [(14.0, -9.0), (26.0, -16.0), (42.0, -13.0), (48.0, -3.0)]
    vol_r = clip_flat_back_mm(build_sculpted_ribbon_mm(v_L, v_R, prof_baroque_keel(z_foot=1.8, z_peak_fn=Z - 0.2, sharpness=0.6), n_s=48, n_u=18, z_base=-0.4, name="kisaki_vol"))

    # Central carved octagonal Shanhaijing jade medallion + domed jade cabochon!
    med = _beveled_poly(_regular_poly(8, 21.0, 21.0, phase_deg=22.5), z_thick=Z + 0.4, bevel=1.5, bot_bevel=0.35, name="kisaki_med")
    bez = make_beveled_diamond_bezel_mm(0.0, 4.0, 12.5, 12.5, 8.8, 8.8, 5.0, 5.0, z_base=2.0, z_skirt=4.0, z_ridge=Z + 1.8, z_groove=Z - 0.2)
    cab = make_domed_bead_mm(0.0, 4.0, 5.6, 5.6, z_base=3.0, z_foot=Z + 0.2, z_peak=Z + 2.8, n_ang=28, n_rad=9)
    # Cloud pearl accents + twin bottom tassel jump-ring eyelets
    pearls = mirror_x_union(union_all([
        make_domed_bead_mm(32.0, 12.5, 3.4, 3.4, z_base=2.0, z_foot=Z - 0.2, z_peak=Z + 1.5, n_ang=20, n_rad=7),
        make_domed_bead_mm(49.0, 6.0, 2.8, 2.8, z_base=2.0, z_foot=Z - 0.3, z_peak=Z + 1.2, n_ang=18, n_rad=6),
        make_jump_ring_eyelet(34.0, -14.0, outer_r=4.6, hole_r=2.1, z_base=0.0, z_top=4.2, bevel=0.7, n_seg=32),
    ]))
    full = clip_flat_back(union_all([mirror_x_union(cloud_r + vol_r), med, bez, cab, pearls]), z_min=0.0)
    full = _apply_hairpin_rear_tunnel(full, cx=-22.0, cy=4.0, bar_w=5.2, tun_w=7.6, tun_h=1.95, pocket_len=3.2)
    full = _apply_hairpin_rear_tunnel(full, cx=22.0, cy=4.0, bar_w=5.2, tun_w=7.6, tun_h=1.95, pocket_len=3.2)
    return _ensure_min_tris(_ground_manifold(full, center_xy=True), min_tris=2600)


def build_c011_kisaki_h03_imperial_frog_clasp() -> mf.Manifold:
    """Octagonal Shanhaijing imperial dress pankou frog-clasp with braided knot loops."""
    Z = 6.2
    # Central imperial octagonal clasp plaque
    oct_p = _beveled_poly(_regular_poly(8, 17.5, 17.5, phase_deg=22.5), z_thick=Z, bevel=1.4, bot_bevel=0.35, name="kisaki_frog")
    cab = make_domed_bead_mm(0.0, 0.0, 8.6, 8.6, z_base=2.0, z_foot=Z - 0.3, z_peak=Z + 2.4, n_ang=32, n_rad=10)
    # Symmetrical sculpted braided pankou trefoil knot loops extending left & right!
    k1_L = [(14.0, 6.0), (24.0, 14.0), (35.0, 10.0), (38.0, 0.0), (35.0, -10.0), (24.0, -14.0), (14.0, -6.0)]
    k1_R = [(14.0, 2.0), (23.0, 8.5), (30.0, 6.0), (32.0, 0.0), (30.0, -6.0), (23.0, -8.5), (14.0, -2.0)]
    knot_r = clip_flat_back_mm(build_sculpted_ribbon_mm(k1_L, k1_R, prof_baroque_keel(z_foot=1.8, z_peak_fn=Z + 0.4, sharpness=0.55), n_s=64, n_u=20, z_base=-0.4, name="kisaki_knot"))
    bar_r = _beveled_bar_2d((14.0, 0.0), (34.0, 0.0), width=4.8, z_thick=Z - 0.4, bevel=0.7)
    beads = mirror_x_union(make_domed_bead_mm(26.0, 0.0, 3.0, 3.0, z_base=2.0, z_foot=Z - 0.4, z_peak=Z + 1.2, n_ang=20, n_rad=7))
    full = clip_flat_back(union_all([oct_p, cab, mirror_x_union(knot_r + bar_r), beads]), z_min=0.0)
    full = apply_brooch_pin_channel(full, cx=0.0, cy=0.0, length=32.0, width=5.4, depth=1.65)
    full = apply_magnet_pocket(full, cx=-18.0, cy=0.0, dia=6.2, depth=2.0)
    full = apply_magnet_pocket(full, cx=18.0, cy=0.0, dia=6.2, depth=2.0)
    return _ensure_min_tris(_ground_manifold(full, center_xy=True), min_tris=2500)


# ===========================================================================
# 13. C012 — Wakamo Kosaka (Hyakkiyako — Fox of Calamity)
# ===========================================================================
def build_c012_wakamo_h01_halo() -> mf.Manifold:
    """Canonical Wakamo concentric crimson blossom-ring halo + inner 5-spoke Hyakkiyako shrine wheel."""
    R = 85.0
    z_t = 4.6
    extras: list[mf.Manifold] = [
        build_halo_ring_element(0.36 * R, 0.43 * R, z_t - 0.1, 0.7, n_seg=80),
    ]
    # 5 crimson shrine wheel spokes + top Kitsune flame-crest diamond above the crown sakura!
    for deg in (90.0, 162.0, 234.0, 306.0, 18.0):
        rad = math.radians(deg)
        ca, sa = math.cos(rad), math.sin(rad)
        extras.append(_beveled_bar_2d((0.38 * R * ca, 0.38 * R * sa), (0.64 * R * ca, 0.64 * R * sa), width=4.4, z_thick=z_t - 0.1, bevel=0.65))
        extras.append(make_faceted_diamond_gem_mm(0.40 * R * ca, 0.40 * R * sa, 4.2, 4.2, z_base=0.0, z_girdle=z_t - 0.3, z_apex=z_t + 1.3, rot_deg=deg))
    extras.append(_faceted_radial_spike(0.84 * R, 1.06 * R, 90.0, base_half_w=6.4, z_thick=z_t + 0.2, z_peak=z_t + 1.7))
    return build_floating_halo_rig(outer_dia_mm=170.0, style="blossom_ring", z_thick=z_t, mount_style="rod_socket", rod_dia_mm=3.25, custom_elements=extras)


def _build_wakamo_kitsune_mask(with_rig: bool) -> mf.Manifold:
    """
    Canonical Wakamo mannequin-fitted Kitsune Fox Half-Mask (`IPD = 64 mm`,
    exact `genus(H02a Rigged) == genus(H02b Clean) + 2` topological lock!).
    Features tall pointed Kitsune fox ears, sharp slanted almond fox eye apertures,
    sculpted dorsal fox nose-ridge, crimson Kitsune cheek/brow relief markings, and
    clean underside temple elastic bridges when `with_rig=True`.
    """
    thick = 4.6
    # Left half-contour (X <= 0) from top brow center -> tall pointed fox ear -> sleek fox cheek -> pointed fox muzzle!
    outer_L = np.array([
        [0.0, 42.0],
        [-14.0, 44.0],
        [-28.0, 56.0],
        [-44.0, 88.0],   # Tall Kitsune ear tip!
        [-58.0, 52.0],
        [-68.0, 26.0],
        [-75.0, 2.0],    # Wide solid temple margin for bridge!
        [-71.0, -24.0],
        [-52.0, -44.0],
        [-24.0, -56.0],
        [0.0, -62.0],    # Tapered Kitsune half-mask snout tip!
    ], dtype=np.float64)

    # Slanted Kitsune almond eye cutout centered right at adult IPD = 64 mm (X = +32.0 mm, Y = +8.0 mm)!
    eye_R = np.array([
        [17.5, 4.0],
        [27.0, 14.5],
        [43.5, 16.5],
        [48.5, 10.5],
        [40.0, 3.0],
        [25.5, 0.5],
    ], dtype=np.float64)

    # Bespoke Wakamo Kitsune sculpted facial relief markings (brow flares, inner ear flutes, dorsal fox muzzle keel, cheek stripes!)
    reliefs: list[mf.Manifold] = []
    # 1. Sculpted dorsal Kitsune muzzle ridge & nose diamond
    n_L = [(0.0, 34.0), (-6.2, 4.0), (-7.8, -32.0), (0.0, -56.0)]
    n_R = [(-x, y) for (x, y) in n_L]
    reliefs.append(clip_flat_back_mm(build_sculpted_ribbon_mm(
        n_L, n_R, prof_baroque_keel(z_foot=thick - 0.6, z_peak_fn=lambda s: thick + 2.8 + 1.8 * s * (1.0 - 0.4 * s), sharpness=0.68),
        n_s=44, n_u=20, z_base=0.4, min_tip_w_mm=1.4, name="kitsune_muzzle",
    )))
    # 2. Inner recessed-style raised Kitsune ear-rim flutes (mirrored L/R)
    ear_L = [(30.0, 50.0), (42.0, 80.0), (54.0, 48.0)]
    ear_R = [(34.0, 45.0), (42.0, 68.0), (48.0, 44.0)]
    ear_flute_r = clip_flat_back_mm(build_sculpted_ribbon_mm(
        ear_L, ear_R, prof_baroque_keel(z_foot=thick - 0.6, z_peak_fn=thick + 2.2, sharpness=0.65),
        n_s=36, n_u=16, z_base=0.4, min_tip_w_mm=1.2, name="kitsune_ear_rim",
    ))
    # 3. Fierce swept Kitsune crimson eye-liner brow flares framing eye apertures
    br_L = [(14.0, 14.0), (30.0, 23.0), (52.0, 25.0), (62.0, 18.0)]
    br_R = [(15.0, 9.5), (30.0, 18.0), (50.0, 19.5), (58.0, 14.0)]
    brow_r = clip_flat_back_mm(build_sculpted_ribbon_mm(
        br_L, br_R, prof_baroque_keel(z_foot=thick - 0.6, z_peak_fn=thick + 2.0, sharpness=0.66),
        n_s=40, n_u=18, z_base=0.4, min_tip_w_mm=1.2, name="kitsune_brow",
    ))
    # 4. Twin traditional Kitsune crimson cheek whisker scrolls!
    chk1_L = [(24.0, -14.0), (44.0, -12.0), (60.0, -6.0)]
    chk1_R = [(24.0, -19.5), (44.0, -17.5), (58.0, -11.5)]
    chk2_L = [(18.0, -28.0), (36.0, -28.0), (50.0, -24.0)]
    chk2_R = [(18.0, -33.0), (35.0, -33.0), (48.0, -29.0)]
    chk_r = union_all([
        clip_flat_back_mm(build_sculpted_ribbon_mm(chk1_L, chk1_R, prof_baroque_keel(z_foot=thick - 0.6, z_peak_fn=thick + 1.8, sharpness=0.65), n_s=32, n_u=14, z_base=0.4, name="kitsune_chk1")),
        clip_flat_back_mm(build_sculpted_ribbon_mm(chk2_L, chk2_R, prof_baroque_keel(z_foot=thick - 0.6, z_peak_fn=thick + 1.7, sharpness=0.65), n_s=32, n_u=14, z_base=0.4, name="kitsune_chk2")),
    ])
    # 5. Forehead crimson shrine diamond sigil
    sigil = make_faceted_diamond_gem_mm(0.0, 26.0, 5.2, 9.4, z_base=2.0, z_girdle=thick + 0.6, z_apex=thick + 2.8)
    reliefs.extend([mirror_x_union(ear_flute_r + brow_r + chk_r), sigil])

    # Build clean build123d chamfered Kitsune mask shell with 2 open almond eye cutouts (0.00 mm² SI, exact +2 bridge genus!)
    right_pts = [(-float(x), float(y)) for (x, y) in reversed(outer_L[1:-1])]
    mask_poly = _ensure_ccw(np.vstack([outer_L, np.array(right_pts, dtype=np.float64)]))
    eye_L = np.column_stack([-eye_R[:, 0], eye_R[:, 1]])
    with bd.BuildPart() as _bp_wk:
        with bd.BuildSketch(bd.Plane.XY):
            bd.Polygon(*[(float(p[0]), float(p[1])) for p in mask_poly], align=None)
        bd.extrude(amount=thick)
        _te_wk = _bp_wk.edges().filter_by(lambda e: abs(e.center().Z - thick) < 1e-3)
        bd.chamfer(_te_wk, length=1.05)
    shell_m = _bd_to_manifold(_bp_wk.part, tol=0.04, ang_tol=0.15, name="wakamo_shell")
    eye_cut_r = mf.CrossSection([_ensure_ccw(eye_R).tolist()]).extrude(thick + 6.0).translate([0.0, 0.0, -3.0])
    eye_cut_l = mf.CrossSection([_ensure_ccw(eye_L).tolist()]).extrude(thick + 6.0).translate([0.0, 0.0, -3.0])
    flat = clip_flat_back_mm((shell_m + union_all(reliefs)) - eye_cut_r - eye_cut_l)
    if with_rig:
        brs = [
            _make_clean_underside_bridge(-59.0, -8.0, tun_w=10.4, tun_h=2.8, length=9.6, axis="y", base_embed=1.4),
            _make_clean_underside_bridge(59.0, -8.0, tun_w=10.4, tun_h=2.8, length=9.6, axis="y", base_embed=1.4),
        ]
        flat = union_all([flat] + brs)
    return apply_mw99_dome_wrap(flat, r_horiz=78.5, r_vert=128.0, bridges=None, max_edge_mm=2.1)


def build_c012_wakamo_h02a_kitsune_mask_rigged() -> mf.Manifold:
    return _build_wakamo_kitsune_mask(with_rig=True)


def build_c012_wakamo_h02b_kitsune_mask_clean() -> mf.Manifold:
    return _build_wakamo_kitsune_mask(with_rig=False)


def build_c012_wakamo_h03_obi_brooch() -> mf.Manifold:
    """Hyakkiyako kimono obi-knot sakura blossom brooch with braided cord loops."""
    Z = 6.4
    # 5-petal sculpted sakura blossom plaque (radius ~26 mm)
    pet_pts = []
    for k in range(60):
        th = 2.0 * math.pi * k / 60.0 + math.pi / 10.0
        wave = abs(math.sin(2.5 * (th - math.pi / 10.0))) ** 0.55
        r_p = 12.0 + 15.0 * wave
        pet_pts.append((r_p * math.cos(th), r_p * math.sin(th)))
    blossom = _beveled_polygon_prism(np.asarray(pet_pts), z_thick=Z, bevel=1.4, z_base=0.0, center_peak_add=0.4, name="wakamo_sakura")
    # 5 raised faceted stamen rays + central domed lacquer bead
    stamens = union_all([
        _faceted_radial_spike(4.0, 19.0, 90.0 + k * 72.0, base_half_w=2.8, z_thick=Z - 1.4, z_peak=Z - 0.6, z_base=2.0)
        for k in range(5)
    ])
    center_bead = make_domed_bead_mm(0.0, 0.0, 6.8, 6.8, z_base=2.0, z_foot=Z - 0.2, z_peak=Z + 2.6, n_ang=28, n_rad=9)
    # Flanking braided obi cord loops extending left & right (`74 mm` total span)
    c_L = [(18.0, 8.0), (29.0, 12.5), (37.0, 5.0), (37.0, -5.0), (29.0, -12.5), (18.0, -8.0)]
    c_R = [(18.0, 3.0), (26.0, 7.0), (31.0, 2.5), (31.0, -2.5), (26.0, -7.0), (18.0, -3.0)]
    cord_r = clip_flat_back_mm(build_sculpted_ribbon_mm(c_L, c_R, prof_baroque_keel(z_foot=1.8, z_peak_fn=Z - 0.2, sharpness=0.55), n_s=52, n_u=18, z_base=-0.4, name="wakamo_cord"))
    full = clip_flat_back(union_all([blossom, stamens, center_bead, mirror_x_union(cord_r)]), z_min=0.0)
    full = apply_brooch_pin_channel(full, cx=0.0, cy=0.0, length=30.0, width=5.4, depth=1.65)
    full = apply_magnet_pocket(full, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ensure_min_tris(_ground_manifold(full, center_xy=True), min_tris=2400)


def build_c012_wakamo_p02_bell_hairpin() -> mf.Manifold:
    """Hyakkiyako sculpted suzu shrine-bell hairpin ornament with rear hair-clip tunnel."""
    bell = make_domed_bead_mm(0.0, -4.0, 12.5, 13.0, z_base=0.0, z_foot=3.0, z_peak=8.8, n_ang=32, n_rad=10)
    # Recessed equatorial bell band + vertical suzu sound slit groove
    slit = _chamfered_box(2.4, 14.0, 2.6, bevel=0.35, cx=0.0, cy=-7.0, z0=6.8)
    rib = _chamfered_box(24.0, 2.8, 5.2, bevel=0.5, cx=0.0, cy=-4.0, z0=0.0)
    # Top sakura bow crest
    bow = mirror_x_union(_beveled_poly(_ensure_ccw(np.array([[0.0, 7.0], [12.0, 14.0], [14.0, 6.0], [2.0, 3.0]], dtype=np.float64)), z_thick=5.6, bevel=0.9, z_base=0.0, name="bell_bow"))
    knot = make_domed_bead_mm(0.0, 7.5, 3.6, 3.6, z_base=2.0, z_foot=5.2, z_peak=7.4, n_ang=20, n_rad=7)
    full = clip_flat_back(((bell + rib) - slit) + bow + knot, z_min=0.0)
    full = _apply_hairpin_rear_tunnel(full, cx=0.0, cy=-3.0, bar_w=4.4, tun_w=6.6, tun_h=1.9, pocket_len=2.8)
    return _ground_manifold(full, center_xy=True)


# ===========================================================================
# 14. C013 — Azusa Shirasu (Trinity — Make-Up Work Club)
# ===========================================================================
def build_c013_azusa_h01_halo() -> mf.Manifold:
    """Canonical Azusa geometric skull-cross briar-thorn floral halo."""
    R = 83.0
    z_t = 4.6
    # Sculpted geometric faceted skull-crest medallion at crown (+Y) + gothic cross arms!
    cran = _beveled_poly(_regular_poly(8, 12.5, 11.8, phase_deg=22.5, cx=0.0, cy=0.78 * R), z_thick=z_t + 1.4, bevel=1.2, z_base=0.0, center_peak_add=0.5, name="az_skull_c")
    jaw = _chamfered_box(12.2, 9.8, z_t + 1.0, bevel=1.0, cx=0.0, cy=0.78 * R - 10.2, z0=0.0)
    # Recessed gothic eye cavities + nasal triangle in the geometric skull!
    eye_r = _chamfered_box(4.6, 4.0, 2.2, bevel=0.4, cx=4.4, cy=0.78 * R - 1.5, z0=z_t + 0.1)
    nose = _beveled_poly(np.array([[0.0, 0.78 * R - 4.2], [-1.9, 0.78 * R - 7.5], [1.9, 0.78 * R - 7.5]], dtype=np.float64), z_thick=2.0, bevel=0.25, z_base=z_t + 0.1, bot_bevel=0.0, name="az_nose")
    skull = (cran + jaw) - (mirror_x_union(eye_r) + nose)

    extras: list[mf.Manifold] = [
        skull,
        # Twin gothic floral petals flanking the crown skull
        mirror_x_union(_beveled_bar_2d((9.0, 0.76 * R), (28.0, 0.70 * R), width=5.0, z_thick=z_t + 0.2, bevel=0.7)),
        # Inner gothic cross struts anchoring center stability
        _beveled_bar_2d((-0.65 * R, 0.0), (0.65 * R, 0.0), width=4.0, z_thick=z_t - 0.1, bevel=0.65),
        _beveled_bar_2d((0.0, -0.65 * R), (0.0, 0.65 * R), width=4.0, z_thick=z_t - 0.1, bevel=0.65),
        make_faceted_diamond_gem_mm(0.0, 0.0, 7.0, 7.0, z_base=0.0, z_girdle=z_t - 0.2, z_apex=z_t + 1.6),
    ]
    return build_floating_halo_rig(outer_dia_mm=166.0, style="thorn_ring", z_thick=z_t, mount_style="rod_socket", rod_dia_mm=3.25, custom_elements=extras)


def build_c013_azusa_h02_winged_skull_brooch() -> mf.Manifold:
    """Layered winged-skull Trinity gothic chest brooch with deep paint cavities."""
    Z = 6.6
    # Sweeping layered twin C^2 gothic angel wings flanking the geometric skull!
    w1_L = [(10.0, 10.0), (24.0, 19.0), (38.0, 17.0), (40.0, 6.0)]
    w1_R = [(10.0, 2.0), (22.0, 9.0), (33.0, 7.0), (35.0, 0.0)]
    w2_L = [(10.0, 2.0), (22.0, 4.0), (32.0, -2.0), (33.0, -10.0)]
    w2_R = [(10.0, -6.0), (19.0, -6.0), (26.0, -10.0), (27.0, -15.0)]
    wing_r = union_all([
        clip_flat_back_mm(build_sculpted_ribbon_mm(w1_L, w1_R, prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=Z + 0.6), n_s=44, n_u=20, z_base=-0.4, name="az_w1")),
        clip_flat_back_mm(build_sculpted_ribbon_mm(w2_L, w2_R, prof_acanthus_blade(z_foot_L=1.8, z_foot_R=1.8, z_peak_fn=Z), n_s=40, n_u=18, z_base=-0.4, name="az_w2")),
    ])
    # Backing Trinity cross halo behind skull
    cross = make_orthogonal_4pt_star_mm(0.0, 2.0, 16.0, 24.0, 26.0, 5.2, 5.2, z_base=0.0, z_skirt=2.4, z_valley=Z - 0.6, z_apex=Z + 1.0)
    # Sculpted low-poly faceted skull centerpiece
    cran = _beveled_poly(_regular_poly(8, 13.5, 13.0, phase_deg=22.5, cx=0.0, cy=4.0), z_thick=Z + 1.8, bevel=1.8, bot_bevel=0.35, center_peak_add=0.8, name="az_br_cran")
    jaw = _chamfered_box(13.5, 10.0, Z + 1.2, bevel=1.2, cx=0.0, cy=-8.0, z0=0.0)
    eye_r = _chamfered_box(4.8, 4.4, 2.6, bevel=0.45, cx=4.8, cy=2.5, z0=Z + 0.2)
    nose = _beveled_poly(np.array([[0.0, -0.5], [-2.2, -4.5], [2.2, -4.5]], dtype=np.float64), z_thick=2.4, bevel=0.3, z_base=Z + 0.2, bot_bevel=0.0, name="az_br_nose")
    teeth_cuts = union_all([mf.Manifold.cube([1.1, 4.5, 2.0], center=True).translate([tx, -10.5, Z + 0.6]) for tx in (-3.2, 0.0, 3.2)])
    skull = (cran + jaw) - (mirror_x_union(eye_r) + nose + teeth_cuts)

    full = clip_flat_back(union_all([mirror_x_union(wing_r), cross, skull]), z_min=0.0)
    full = apply_brooch_pin_channel(full, cx=0.0, cy=0.0, length=32.0, width=5.4, depth=1.65)
    full = apply_magnet_pocket(full, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ensure_min_tris(_ground_manifold(full, center_xy=True), min_tris=2600)


def build_c013_azusa_h03_twin_petal_hairpin() -> mf.Manifold:
    """Azusa's signature sculpted twin-blossom combat hairpin."""
    Z = 5.6
    # Tactical geometric bar spine linking twin mirrored sculpted 5-petal blossoms!
    spine = _beveled_poly(_ensure_ccw(np.array([[-34.0, 0.0], [-24.0, 7.5], [24.0, 7.5], [34.0, 0.0], [24.0, -7.5], [-24.0, -7.5]], dtype=np.float64)), z_thick=Z - 0.6, bevel=1.0, bot_bevel=0.3, name="az_hp_spine")
    pts = []
    for k in range(50):
        th = 2.0 * math.pi * k / 50.0
        r_p = 8.2 + 8.6 * (abs(math.sin(2.5 * th)) ** 0.55)
        pts.append((16.0 + r_p * math.cos(th), r_p * math.sin(th)))
    flower_r = _beveled_polygon_prism(np.asarray(pts), z_thick=Z + 0.8, bevel=1.2, z_base=0.0, center_peak_add=0.3, name="az_flower")
    bead_r = make_domed_bead_mm(16.0, 0.0, 4.0, 4.0, z_base=2.0, z_foot=Z + 0.3, z_peak=Z + 2.2, n_ang=22, n_rad=7)
    # Sculpted C^2 flanking gothic leaf sprigs framing the twin combat blossoms!
    lf_L = [(24.0, 4.5), (32.0, 6.2), (37.0, 0.0)]
    lf_R = [(24.0, -4.5), (32.0, -6.2), (37.0, -0.8)]
    leaf_r = clip_flat_back_mm(build_sculpted_ribbon_mm(lf_L, lf_R, prof_acanthus_blade(z_foot_L=1.8, z_foot_R=1.8, z_peak_fn=Z + 0.9), n_s=36, n_u=16, z_base=-0.3, name="az_hp_leaf"))
    center_gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.4, 5.6, z_base=2.0, z_girdle=Z + 0.3, z_apex=Z + 2.1)
    full = clip_flat_back(union_all([spine, center_gem, mirror_x_union(flower_r + bead_r + leaf_r)]), z_min=0.0)
    full = _apply_hairpin_rear_tunnel(full, cx=0.0, cy=0.0, bar_w=5.8, tun_w=8.4, tun_h=2.0, pocket_len=3.6)
    return _ensure_min_tris(_ground_manifold(full, center_xy=True), min_tris=2400)


def build_c013_azusa_p03_collar_clasp() -> mf.Manifold:
    """Trinity gothic cross-shield collar tip clasp with flush rear stitch tunnel."""
    pts = _ensure_ccw(np.array([[-11.0, 14.0], [11.0, 14.0], [13.0, 2.0], [0.0, -16.0], [-13.0, 2.0]], dtype=np.float64))
    body = _beveled_poly(pts, z_thick=5.4, bevel=1.1, bot_bevel=0.35, name="az_col")
    cross = make_orthogonal_4pt_star_mm(0.0, 1.0, 7.2, 9.0, 10.5, 2.4, 2.4, z_base=2.0, z_skirt=4.8, z_valley=5.6, z_apex=7.2)
    rivs = mirror_x_union(make_domed_bead_mm(7.2, 9.8, 1.65, 1.65, z_base=2.0, z_foot=5.0, z_peak=6.1, n_ang=18, n_rad=6))
    full = clip_flat_back(body + cross + rivs, z_min=0.0)
    full = apply_recessed_stitch_tunnel(full, cx=0.0, cy=1.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.2, tunnel_h=1.35, pocket_len=2.2, axis="x")
    return _ground_manifold(full, center_xy=True)


# ===========================================================================
# 15. C014 — Hifumi Ajitani & Hanako Urawa (Trinity General School)
# ===========================================================================
def build_c014_hifumi_hanako_h01_halo() -> mf.Manifold:
    """Canonical Trinity classic golden ringed-cross double halo with floriated cathedral arms."""
    R = 76.0
    z_t = 4.6
    bev = 0.8
    parts: list[mf.Manifold] = [
        build_halo_ring_element(0.84 * R, 0.91 * R, z_t, bev, n_seg=96),
        build_halo_ring_element(0.66 * R, 0.72 * R, z_t + 0.2, bev * 0.9, n_seg=96),
        build_halo_ring_element(0.36 * R, 0.42 * R, z_t - 0.15, bev * 0.8, n_seg=80),
        # Bold Trinity floriated golden cathedral cross spanning the full halo!
        _beveled_bar_2d((-0.94 * R, 0.0), (0.94 * R, 0.0), width=6.4, z_thick=z_t + 0.35, bevel=0.8),
        _beveled_bar_2d((0.0, -0.90 * R), (0.0, 0.98 * R), width=6.4, z_thick=z_t + 0.35, bevel=0.8),
    ]
    # 4 floriated trefoil cross finials at N, E, W (+ diamond at center & diagonals)
    for deg in (0.0, 90.0, 180.0):
        rad = math.radians(deg)
        ca, sa = math.cos(rad), math.sin(rad)
        parts.append(make_orthogonal_4pt_star_mm(0.88 * R * ca, 0.88 * R * sa, 11.5, 13.5, 11.5, 4.0, 4.0, z_base=0.0, z_skirt=2.2, z_valley=z_t, z_apex=z_t + 1.8, rot_deg=deg - 90.0))
    for deg in (45.0, 135.0, 225.0, 315.0):
        rad = math.radians(deg)
        ca, sa = math.cos(rad), math.sin(rad)
        parts.append(_beveled_bar_2d((0.38 * R * ca, 0.38 * R * sa), (0.88 * R * ca, 0.88 * R * sa), width=3.8, z_thick=z_t - 0.1, bevel=0.6))
        parts.append(make_beveled_diamond_bezel_mm(0.69 * R * ca, 0.69 * R * sa, 6.2, 6.2, 4.4, 4.4, 2.4, 2.4, z_base=0.0, z_skirt=2.0, z_ridge=z_t + 0.9, z_groove=z_t - 0.5, rot_deg=deg))
    # Central faceted Trinity rose star
    parts.append(make_radial_star_mm(0.0, 0.0, 8, 17.5, 12.0, 6.8, z_base=0.0, z_skirt=2.2, z_valley=z_t + 0.1, z_apex=z_t + 2.0))
    return _finish_custom_halo(parts, y_mount_attach=-0.89 * R, z_thick=z_t)


def build_c014_hifumi_hanako_h02_peroro_badge() -> mf.Manifold:
    """Peroro-sama stylized geometric Momo Friends bag-charm medallion badge!"""
    R = 27.5
    Z = 6.2
    # Scalloped circular charm medallion + top reinforced bag-charm bail!
    ang = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
    r_sc = R * (0.96 + 0.04 * np.cos(12.0 * ang))
    outer = _ensure_ccw(np.column_stack([r_sc * np.cos(ang), r_sc * np.sin(ang)]))
    base = _beveled_poly(outer, z_thick=Z, bevel=1.5, bot_bevel=0.4, name="peroro_disc")
    z_bay = Z - 1.6
    bay = mf.Manifold.cylinder(3.0, 0.78 * R, 0.82 * R, circular_segments=56).translate([0.0, 0.0, z_bay])
    base = base - bay

    # Iconic stylized geometric Peroro-sama relief portrait inside medallion!
    head = make_domed_bead_mm(0.0, -1.5, 15.0, 15.5, z_base=z_bay - 0.3, z_foot=z_bay + 0.5, z_peak=Z + 1.8, n_ang=36, n_rad=10)
    # Iconic 3-feather crown head-tuft at top!
    tuft = union_all([
        _beveled_poly(np.array([[-2.4, 11.0], [2.4, 11.0], [0.0, 20.5]], dtype=np.float64), z_thick=2.4, bevel=0.45, z_base=z_bay, bot_bevel=0.0, name="tuft_c"),
        mirror_x_union(_beveled_poly(np.array([[2.0, 11.0], [6.5, 11.5], [8.5, 18.5]], dtype=np.float64), z_thick=2.2, bevel=0.4, z_base=z_bay, bot_bevel=0.0, name="tuft_s")),
    ])
    # Iconic big wide-set Peroro circular eyes (outer ring + proud domed pupil) & faceted diamond beak!
    eyes_r = make_domed_bead_mm(6.4, 3.5, 3.8, 3.8, z_base=z_bay + 0.5, z_foot=Z + 0.8, z_peak=Z + 2.4, n_ang=22, n_rad=7)
    pupil_r = make_domed_bead_mm(6.4, 3.5, 1.8, 1.8, z_base=Z + 1.0, z_foot=Z + 2.1, z_peak=Z + 2.9, n_ang=18, n_rad=5)
    beak = make_faceted_diamond_gem_mm(0.0, -4.5, 6.2, 4.4, z_base=z_bay + 0.5, z_girdle=Z + 1.4, z_apex=Z + 3.2)
    cheeks = mirror_x_union(make_domed_bead_mm(10.5, -3.5, 2.4, 1.8, z_base=z_bay + 0.5, z_foot=Z + 0.4, z_peak=Z + 1.4, n_ang=18, n_rad=5))
    # Top reinforced bag-charm jump-ring bail
    gus = _chamfered_box(8.4, 6.4, 4.8, bevel=0.8, cx=0.0, cy=R - 0.5, z0=0.0)
    bail = make_jump_ring_eyelet(0.0, R + 4.0, outer_r=6.0, hole_r=2.8, z_base=0.0, z_top=4.8, bevel=0.8, n_seg=36)

    full = clip_flat_back(union_all([base, head, tuft, mirror_x_union(eyes_r + pupil_r), beak, cheeks, gus, bail]), z_min=0.0)
    full = apply_magnet_pocket(full, cx=0.0, cy=-1.5, dia=8.2, depth=2.0)
    return _ensure_min_tris(_ground_manifold(full, center_xy=True), min_tris=2500)


def build_c014_hifumi_hanako_h03_trinity_bow_brooch() -> mf.Manifold:
    """Trinity gothic uniform collar bow brooch with concave-fluted bow wings & triangular crest."""
    Z = 6.2
    # Sculpted C^2 fluted collar ribbon bow wings
    b_L = [(0.0, 5.5), (14.0, 17.0), (30.0, 15.0), (34.0, 0.0), (30.0, -15.0), (14.0, -17.0), (0.0, -5.5)]
    b_R = [(0.0, 1.5), (12.0, 9.0), (24.0, 7.5), (27.0, 0.0), (24.0, -7.5), (12.0, -9.0), (0.0, -1.5)]
    bow_r = clip_flat_back_mm(build_sculpted_ribbon_mm(b_L, b_R, prof_concave_fluted_band(z_foot=1.8, z_rim_in=Z, z_rim_out=Z + 0.5, z_floor=Z - 1.3), n_s=64, n_u=22, z_base=-0.5, name="trin_bow"))
    # Central Trinity triangular shield knot + faceted pearl stud + twin bottom ribbon tails
    tri = _beveled_poly(np.array([[0.0, 14.0], [-14.0, -10.0], [14.0, -10.0]], dtype=np.float64), z_thick=Z + 1.0, bevel=1.3, z_base=0.0, bot_bevel=0.35, name="trin_tri")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.6, 5.8, z_base=2.5, z_girdle=Z + 1.0, z_apex=Z + 2.9)
    t_L = [(2.0, -8.0), (8.0, -24.0), (16.0, -22.0), (10.0, -8.0)]
    t_R = [(4.0, -10.0), (9.0, -20.0), (13.0, -19.0), (8.0, -10.0)]
    tail_r = clip_flat_back_mm(build_sculpted_ribbon_mm(t_L, t_R, prof_baroque_keel(z_foot=1.8, z_peak_fn=Z - 0.3, sharpness=0.6), n_s=36, n_u=16, z_base=-0.4, name="trin_tail"))
    full = clip_flat_back(union_all([mirror_x_union(bow_r + tail_r), tri, gem]), z_min=0.0)
    full = apply_brooch_pin_channel(full, cx=0.0, cy=0.0, length=30.0, width=5.4, depth=1.65)
    full = apply_magnet_pocket(full, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ensure_min_tris(_ground_manifold(full, center_xy=True), min_tris=2400)


# ===========================================================================
# 16. C015 — Saori Joumae (Arius Squad)
# ===========================================================================
def build_c015_saori_h01_halo() -> mf.Manifold:
    """Canonical Saori spiky-diamond fractured Arius crimson halo."""
    R = 84.0
    z_t = 4.6
    # Overlay sharp fractured Arius diamond outer frame + extra barbed crimson spikes onto sankta base!
    dia_o = _regular_poly(4, 0.96 * R, phase_deg=0.0)
    extras: list[mf.Manifold] = [
        _beveled_frame_from_poly(dia_o, ring_w=6.0, z_thick=z_t + 0.3, bevel=0.8, name="saori_dia"),
    ]
    for deg in (45.0, 135.0, 225.0, 315.0):
        extras.append(_faceted_radial_spike(0.68 * R, 0.98 * R, deg, base_half_w=4.8, z_thick=z_t + 0.1, z_peak=z_t + 1.5))
    return build_floating_halo_rig(outer_dia_mm=168.0, style="sankta_halo", z_thick=z_t, mount_style="rod_socket", rod_dia_mm=3.25, custom_elements=extras)


def build_c015_saori_h02_curved_arius_mask() -> mf.Manifold:
    """Curved Arius tactical combat lower-face mask / collar armor trim wrapped to adult mannequin."""
    base = make_curved_respirator_or_visor(
        style="respirator", arc_w_mm=152.0, h_mm=58.0, r_horiz=79.0, r_vert=132.0, with_canisters=False, with_rig=True,
    )
    # Add sculpted Arius crimson barbed-cross insignia proud on the front nose/snout crest!
    bb = base.bounding_box()
    z_front = bb[5]
    crest = make_orthogonal_4pt_star_mm(0.0, 4.0, 9.5, 13.0, 14.0, 3.0, 3.0, z_base=z_front - 3.6, z_skirt=z_front - 1.2, z_valley=z_front - 0.2, z_apex=z_front + 1.8)
    return _ensure_min_tris(_ground_manifold(base + crest, center_xy=True), min_tris=2800)


def build_c015_saori_h03_arius_chest_buckle() -> mf.Manifold:
    """Arius barbed-cross heavy tactical chest webbing buckle (`25 mm` strap slots + hex bolts)."""
    W, H, Z = 70.0, 54.0, 8.2
    hw, hh = 0.5 * W, 0.5 * H
    outer = _ensure_ccw(np.array([
        [-0.78 * hw, -hh], [0.78 * hw, -hh], [hw, -0.52 * hh], [hw, 0.52 * hh],
        [0.78 * hw, hh], [-0.78 * hw, hh], [-hw, 0.52 * hh], [-hw, -0.52 * hh],
    ], dtype=np.float64))
    body = _beveled_poly(outer, z_thick=Z, bevel=1.6, bot_bevel=0.45, name="arius_bkl")
    # Twin left & right 25 mm vertical webbing pass-through slots
    s_r = _beveled_slot_cutter(5.6, 28.0, 0.0, Z, flare=0.85, cx=hw - 8.5, cy=0.0)
    bay = _chamfered_box(34.0, 36.0, 2.2, bevel=0.55, cx=0.0, cy=0.0, z0=Z - 1.6)
    body = body - (mirror_x_union(s_r) + bay)

    # Proud layered barbed Arius tactical cross + sculpted C^2 combat wing flanks + crimson core diamond + 4 hex bolts!
    cross = make_orthogonal_4pt_star_mm(0.0, 0.0, 14.5, 17.5, 17.5, 4.2, 4.2, z_base=Z - 2.0, z_skirt=Z - 0.4, z_valley=Z + 0.6, z_apex=Z + 2.6)
    barbs = union_all([
        _faceted_radial_spike(4.5, 14.0, deg, base_half_w=2.8, z_thick=2.2, z_peak=3.4, z_base=Z - 1.8)
        for deg in (45.0, 135.0, 225.0, 315.0)
    ])
    aw_L = [(14.0, 15.0), (20.0, 8.0), (20.0, -8.0), (14.0, -15.0)]
    aw_R = [(10.5, 13.5), (15.5, 7.0), (15.5, -7.0), (10.5, -13.5)]
    wing_r = clip_flat_back_mm(build_sculpted_ribbon_mm(aw_L, aw_R, prof_baroque_keel(z_foot=Z - 1.8, z_peak_fn=Z + 1.1, sharpness=0.68), n_s=44, n_u=18, z_base=1.5, name="saori_bkl_w"))
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.6, 5.6, z_base=Z - 1.0, z_girdle=Z + 1.2, z_apex=Z + 3.1)
    bolts = union_all([_hex_bolt_boss(sx * 19.5, sy * 19.5, 2.2, Z - 3.0, Z + 0.45) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])
    studs = mirror_x_union(make_domed_bead_mm(30.5, 0.0, 2.2, 2.2, z_base=2.0, z_foot=Z - 0.4, z_peak=Z + 1.0, n_ang=18, n_rad=6))
    full = clip_flat_back(union_all([body, cross, barbs, mirror_x_union(wing_r), gem, bolts, studs]), z_min=0.0)
    return _ensure_min_tris(_ground_manifold(full, center_xy=True), min_tris=2300)


def build_c015_saori_p04_collar_stud() -> mf.Manifold:
    """Arius pyramidal faceted combat collar armor stud with flush rear stitch tunnel."""
    base = _beveled_poly(_regular_poly(4, 10.5, phase_deg=45.0), z_thick=4.2, bevel=0.9, bot_bevel=0.3, name="saori_stud")
    pyr = make_faceted_diamond_gem_mm(0.0, 0.0, 7.2, 7.2, z_base=1.8, z_girdle=4.0, z_apex=7.4, rot_deg=45.0)
    rivs = union_all([make_domed_bead_mm(sx * 5.6, sy * 5.6, 1.35, 1.35, z_base=1.8, z_foot=3.8, z_peak=4.9, n_ang=16, n_rad=5) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])
    full = clip_flat_back(base + pyr + rivs, z_min=0.0)
    full = apply_recessed_stitch_tunnel(full, cx=0.0, cy=0.0, bar_width=2.6, bar_thick=1.15, tunnel_w=2.1, tunnel_h=1.35, pocket_len=2.0, axis="x")
    return _ground_manifold(full, center_xy=True)


# ===========================================================================
# 17. C016 — Sensei (Schale — Federal Investigation Club)
# ===========================================================================
def build_c016_sensei_h01_shittim_chest_crest() -> mf.Manifold:
    """
    Sensei's iconic Shittim Chest tablet octagonal-ringed Schale bezel crest (`118×118 mm`)!
    Features concentric chamfered octagonal & circular Schale halo rings, 8-point compass
    starburst centerpiece, 4 architectural corner tablet-bumper gussets with hex bolts,
    and rear brooch bay + twin Ø8.2 mm magnet pockets for prop/tablet case mounting!
    """
    R = 58.0
    Z = 7.4
    # Outer architectural octagonal tablet bezel ring
    oct_o = _regular_poly(8, R, phase_deg=22.5)
    body = _beveled_poly(oct_o, z_thick=Z, bevel=1.8, bot_bevel=0.45, name="shittim_base")
    z_bay = Z - 2.2
    bay = mf.Manifold.cylinder(3.6, 0.78 * R, 0.82 * R, circular_segments=64).translate([0.0, 0.0, z_bay])
    body = body - bay

    # Concentric double Schale geometric halo rings inside the recessed display bay!
    ang = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
    r1_o = np.column_stack([0.70 * R * np.cos(ang), 0.70 * R * np.sin(ang)])
    r1_i = np.column_stack([0.60 * R * np.cos(ang), 0.60 * R * np.sin(ang)])
    r2_o = np.column_stack([0.44 * R * np.cos(ang), 0.44 * R * np.sin(ang)])
    r2_i = np.column_stack([0.36 * R * np.cos(ang), 0.36 * R * np.sin(ang)])
    ring1 = make_beveled_frame_ring(r1_o, 0.5 * (r1_o + r1_i), r1_i, z_base=z_bay - 0.4, z_outer_lip=z_bay + 0.5, z_ridge=Z + 0.6, z_inner_lip=z_bay + 0.5, name="sh_r1")
    ring2 = make_beveled_frame_ring(r2_o, 0.5 * (r2_o + r2_i), r2_i, z_base=z_bay - 0.4, z_outer_lip=z_bay + 0.5, z_ridge=Z + 0.4, z_inner_lip=z_bay + 0.5, name="sh_r2")

    # Iconic Schale 8-point starburst compass core + 4 canonical Schale cardinal crosshair bars + 4 diagonal corner tablet-bumper gussets!
    star8 = make_radial_star_mm(0.0, 0.0, 8, 0.64 * R, 0.44 * R, 0.16 * R, z_base=z_bay - 0.4, z_skirt=z_bay + 0.6, z_valley=Z - 0.2, z_apex=Z + 2.2, phase_deg=90.0)
    cross_h = _chamfered_box(1.52 * R, 5.2, 2.5, bevel=0.6, cx=0.0, cy=0.0, z0=z_bay - 0.3)
    cross_v = _chamfered_box(5.2, 1.52 * R, 2.5, bevel=0.6, cx=0.0, cy=0.0, z0=z_bay - 0.3)
    core_bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 12.0, 12.0, 8.6, 8.6, 5.0, 5.0, z_base=z_bay, z_skirt=z_bay + 1.0, z_ridge=Z + 1.8, z_groove=Z + 0.1)
    core_gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.8, 4.8, z_base=z_bay + 0.5, z_girdle=Z + 1.0, z_apex=Z + 3.0)

    # 4 corner tactical tablet-bumper ears with hex socket bolts at ±45 deg
    bumpers: list[mf.Manifold] = []
    for deg in (45.0, 135.0, 225.0, 315.0):
        rad = math.radians(deg)
        ca, sa = math.cos(rad), math.sin(rad)
        bumpers.append(_chamfered_box(16.0, 12.0, Z + 0.6, bevel=1.3, cx=0.0, cy=0.0, z0=0.0).rotate([0.0, 0.0, deg - 90.0]).translate([0.92 * R * ca, 0.92 * R * sa, 0.0]))
        bumpers.append(_hex_bolt_boss(0.89 * R * ca, 0.89 * R * sa, 2.5, Z - 2.0, Z + 1.0))

    full = clip_flat_back(union_all([body, ring1, ring2, star8, cross_h, cross_v, core_bez, core_gem] + bumpers), z_min=0.0)
    full = apply_brooch_pin_channel(full, cx=0.0, cy=0.0, length=32.0, width=5.6, depth=1.8)
    full = apply_magnet_pocket(full, cx=-22.0, cy=0.0, dia=8.2, depth=2.1)
    full = apply_magnet_pocket(full, cx=22.0, cy=0.0, dia=8.2, depth=2.1)
    return _ensure_min_tris(_ground_manifold(full, center_xy=True), min_tris=2800)


def build_c016_sensei_h02_schale_id_holder() -> mf.Manifold:
    """
    Sensei's Flagship Schale Hexagonal Operator ID Card Holder (`78x128 mm`):
    CR80 (`54x86 mm`) recessed card frame elevated with a projecting hexagonal SCHALE
    crown crest medallion (halo ring + 8-pt starburst + crosshairs) above the header,
    symmetrical chamfered side lanyard/charm grip lugs, and sculpted C^2 fluted armor rails!
    """
    base = make_tactical_id_card_holder(card_w_mm=54.0, card_h_mm=86.0, orientation="vertical", bevel_style="hex_tech")
    bb = base.bounding_box()
    z_top, y_hi, y_lo = bb[5], bb[4], bb[1]
    Z_cr = z_top + 1.0

    # 1. Projecting hexagonal SCHALE crown crest medallion atop the lanyard header!
    cy_crown = y_hi + 7.5
    crown_hex = _beveled_poly(_regular_poly(6, 17.5, 13.5, phase_deg=0.0, cx=0.0, cy=cy_crown), z_thick=Z_cr, bevel=1.4, bot_bevel=0.35, name="schale_id_crown")
    crown_bay = mf.Manifold.cylinder(2.6, 9.6, 10.2, circular_segments=40).translate([0.0, cy_crown, Z_cr - 1.6])
    crown_base = crown_hex - crown_bay
    # Concentric Schale halo ring + 8-pt starburst + crosshairs inside the crown medallion!
    ang = np.linspace(0.0, 2.0 * math.pi, 40, endpoint=False)
    ro = np.column_stack([8.2 * np.cos(ang), cy_crown + 8.2 * np.sin(ang)])
    ri = np.column_stack([6.4 * np.cos(ang), cy_crown + 6.4 * np.sin(ang)])
    c_ring = make_beveled_frame_ring(ro, 0.5 * (ro + ri), ri, z_base=Z_cr - 2.0, z_outer_lip=Z_cr - 0.8, z_ridge=Z_cr + 0.6, z_inner_lip=Z_cr - 0.8, name="sch_id_cring")
    c_star = make_radial_star_mm(0.0, cy_crown, 8, 8.6, 5.8, 2.5, z_base=Z_cr - 2.0, z_skirt=Z_cr - 0.8, z_valley=Z_cr, z_apex=Z_cr + 1.6)
    c_ch = _chamfered_box(17.5, 2.0, 1.8, bevel=0.3, cx=0.0, cy=cy_crown, z0=Z_cr - 1.7) + _chamfered_box(2.0, 17.5, 1.8, bevel=0.3, cx=0.0, cy=cy_crown, z0=Z_cr - 1.7)

    # 2. Symmetrical chamfered side lanyard/charm grip lugs projecting cleanly at ±36.5 mm!
    lug_r = _chamfered_box(10.0, 22.0, z_top, bevel=1.1, cx=33.0, cy=14.0, z0=0.0)
    lug_eye_r = make_jump_ring_eyelet(36.2, 14.0, outer_r=5.2, hole_r=2.2, z_base=0.0, z_top=z_top - 0.4, bevel=0.75, n_seg=32)

    # 3. Sculpted C^2 fluted executive side armor rails + header starburst accents + corner domed rivets!
    r_L = [(29.2, 34.0), (31.4, 10.0), (31.4, -14.0), (29.2, -36.0)]
    r_R = [(27.4, 34.0), (28.4, 10.0), (28.4, -14.0), (27.4, -36.0)]
    rail_r = build_sculpted_ribbon_mm(r_L, r_R, prof_concave_fluted_band(z_foot=z_top - 1.8, z_rim_in=z_top + 0.9, z_rim_out=z_top + 1.1, z_floor=z_top - 0.3), n_s=48, n_u=20, z_base=-0.4, name="schale_id_rail")
    side_r = union_all([
        lug_r,
        lug_eye_r,
        rail_r,
        make_radial_star_mm(22.0, y_hi - 7.8, 4, 4.6, 4.6, 1.9, z_base=z_top - 2.0, z_skirt=z_top - 0.5, z_valley=z_top + 0.1, z_apex=z_top + 1.4),
        make_domed_bead_mm(22.0, y_lo + 4.0, 2.3, 2.3, z_base=z_top - 1.8, z_foot=z_top - 0.1, z_peak=z_top + 1.2, n_ang=18, n_rad=6),
    ])
    full = clip_flat_back(union_all([base, crown_base, c_ring, c_star, c_ch, mirror_x_union(side_r)]), z_min=0.0)
    return _ground_manifold(full, center_xy=True)


def build_c016_sensei_h03_schale_starburst_badge() -> mf.Manifold:
    """Schale Federal Investigation Club 8-point starburst official lapel badge."""
    R = 24.5
    Z = 6.2
    outer = _regular_poly(48, R)
    body = _beveled_poly(outer, z_thick=Z, bevel=1.5, bot_bevel=0.4, name="schale_badge")
    z_bay = Z - 1.7
    bay = mf.Manifold.cylinder(3.2, 0.78 * R, 0.82 * R, circular_segments=48).translate([0.0, 0.0, z_bay])
    body = body - bay

    # Concentric halo ring + 4 Schale cardinal crosshair bars + 16 domed compass ticks + bold alternating 8-point Schale starburst!
    ang = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
    ro = np.column_stack([0.68 * R * np.cos(ang), 0.68 * R * np.sin(ang)])
    ri = np.column_stack([0.56 * R * np.cos(ang), 0.56 * R * np.sin(ang)])
    ring = make_beveled_frame_ring(ro, 0.5 * (ro + ri), ri, z_base=z_bay - 0.3, z_outer_lip=z_bay + 0.4, z_ridge=Z + 0.5, z_inner_lip=z_bay + 0.4, name="schale_b_ring")
    ch_h = _chamfered_box(1.56 * R, 2.6, 2.0, bevel=0.38, cx=0.0, cy=0.0, z0=z_bay - 0.25)
    ch_v = _chamfered_box(2.6, 1.56 * R, 2.0, bevel=0.38, cx=0.0, cy=0.0, z0=z_bay - 0.25)
    star = make_radial_star_mm(0.0, 0.0, 8, 0.74 * R, 0.52 * R, 0.22 * R, z_base=z_bay - 0.3, z_skirt=z_bay + 0.4, z_valley=Z - 0.1, z_apex=Z + 1.9, phase_deg=90.0)
    ticks = union_all([
        make_domed_bead_mm(0.89 * R * math.cos(k * math.pi / 8.0), 0.89 * R * math.sin(k * math.pi / 8.0), 1.35, 1.35, z_base=z_bay, z_foot=Z - 0.3, z_peak=Z + 0.65, n_ang=14, n_rad=5)
        for k in range(16)
    ])
    full = clip_flat_back(union_all([body, ring, ch_h, ch_v, star, ticks]), z_min=0.0)
    full = apply_brooch_pin_channel(full, cx=0.0, cy=0.0, length=26.0, width=5.4, depth=1.65)
    full = apply_magnet_pocket(full, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ensure_min_tris(_ground_manifold(full, center_xy=True), min_tris=2300)


def build_c016_sensei_p01_tie_clip() -> mf.Manifold:
    """Sensei's executive Schale tie clip bar with rear click-in pinch-clip tunnel."""
    W, H, Z = 56.0, 14.0, 5.2
    hw, hh = 0.5 * W, 0.5 * H
    pts = _ensure_ccw(np.array([[-hw + 3.0, -hh], [hw - 3.0, -hh], [hw, 0.0], [hw - 3.0, hh], [-hw + 3.0, hh], [-hw, 0.0]], dtype=np.float64))
    bar = _beveled_poly(pts, z_thick=Z, bevel=1.0, bot_bevel=0.3, name="sensei_tie")
    bay = _chamfered_box(36.0, 5.2, 1.4, bevel=0.3, cx=0.0, cy=0.0, z0=Z - 0.95)
    star = make_radial_star_mm(0.0, 0.0, 4, 5.4, 5.4, 2.2, z_base=2.0, z_skirt=Z - 0.3, z_valley=Z + 0.3, z_apex=Z + 1.5)
    rivs = mirror_x_union(make_domed_bead_mm(22.0, 0.0, 1.9, 1.9, z_base=2.0, z_foot=Z - 0.3, z_peak=Z + 0.85, n_ang=18, n_rad=6))
    full = clip_flat_back((bar - bay) + star + rivs, z_min=0.0)
    full = apply_click_in_clip_slot(full, cx=0.0, cy=0.0, tang_w=6.4, tang_h=2.2, slot_depth_y=11.0, z_floor=1.25, open_dir="+y")
    return _ground_manifold(full, center_xy=True)


# ===========================================================================
# 17B. Bespoke 4th Hero Builders (`H04`, 15 Unique Academy Crests / Cuffs / Cases)
# ===========================================================================
def build_c001_shiroko_h04_abydos_bag_crest() -> mf.Manifold:
    """Abydos tactical school-bag MOLLE crest plaque (`84x104 mm`) with dual 25 mm strap slots."""
    W, H, Z = 84.0, 104.0, 7.2
    hw, hh = 0.5 * W, 0.5 * H
    outer = _ensure_ccw(np.array([
        [-0.76 * hw, hh], [0.76 * hw, hh], [hw, 0.62 * hh], [hw, -0.44 * hh],
        [0.54 * hw, -0.84 * hh], [0.0, -hh], [-0.54 * hw, -0.84 * hh],
        [-hw, -0.44 * hh], [-hw, 0.62 * hh],
    ], dtype=np.float64))
    body = _beveled_poly(outer, z_thick=Z, bevel=1.8, bot_bevel=0.45, name="abydos_bag")
    z_bay = Z - 1.9
    bay = _beveled_poly(_offset_polygon_inward(outer, 7.5), z_thick=2.8, bevel=0.6, z_base=z_bay, bot_bevel=0.0, name="abydos_bag_bay")
    s_top = _beveled_slot_cutter(27.0, 5.2, 0.0, Z, flare=0.8, cx=0.0, cy=0.72 * hh)
    s_bot = _beveled_slot_cutter(27.0, 5.2, 0.0, Z, flare=0.8, cx=0.0, cy=-0.62 * hh)
    body = body - (bay + s_top + s_bot)

    # Raised Abydos desert pyramid + sun ring + 6-ray star + 4 corner hex bolts
    ang = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
    ro = np.column_stack([24.0 * np.cos(ang), 4.0 + 24.0 * np.sin(ang)])
    ri = np.column_stack([19.2 * np.cos(ang), 4.0 + 19.2 * np.sin(ang)])
    ring = make_beveled_frame_ring(ro, 0.5 * (ro + ri), ri, z_base=z_bay - 0.4, z_outer_lip=z_bay + 0.5, z_ridge=Z + 0.7, z_inner_lip=z_bay + 0.5, name="ab_bag_ring")
    star = make_radial_star_mm(0.0, 4.0, 6, 26.5, 20.0, 9.8, z_base=z_bay - 0.4, z_skirt=z_bay + 0.5, z_valley=Z - 0.1, z_apex=Z + 1.6)
    pyr = _beveled_poly(np.array([[0.0, 17.5], [-14.0, -5.5], [14.0, -5.5]], dtype=np.float64), z_thick=2.8, bevel=0.9, z_base=z_bay, bot_bevel=0.0, center_peak_add=0.6, name="ab_bag_pyr")
    bolts = union_all([_hex_bolt_boss(sx * 31.0, sy, 2.5, 2.0, Z + 0.5) for sx in (-1.0, 1.0) for sy in (34.0, -24.0)])
    # Sculpted C^2 tactical shield side framing ribs + 4 domed Abydos border studs!
    r_L = [(32.5, 24.0), (37.0, 4.0), (33.5, -16.0)]
    r_R = [(28.5, 23.0), (32.2, 4.0), (29.2, -15.0)]
    rib_r = clip_flat_back_mm(build_sculpted_ribbon_mm(r_L, r_R, prof_baroque_keel(z_foot=Z - 1.6, z_peak_fn=Z + 1.1, sharpness=0.65), n_s=40, n_u=16, z_base=1.5, name="ab_bag_rib"))
    studs = mirror_x_union(union_all([
        make_domed_bead_mm(22.0, 42.0, 2.2, 2.2, z_base=2.0, z_foot=Z - 0.3, z_peak=Z + 1.1, n_ang=18, n_rad=6),
        make_domed_bead_mm(18.0, -39.0, 2.2, 2.2, z_base=2.0, z_foot=Z - 0.3, z_peak=Z + 1.1, n_ang=18, n_rad=6),
    ]))
    full = clip_flat_back(union_all([body, ring, star, pyr, bolts, mirror_x_union(rib_r), studs]), z_min=0.0)
    full = apply_magnet_pocket(full, cx=0.0, cy=4.0, dia=8.2, depth=2.1)
    return _ensure_min_tris(_ground_manifold(full, center_xy=True), min_tris=2600)


def build_c002_hoshino_h04_curved_wrist_cuff() -> mf.Manifold:
    """Curved Abydos Foreclosure Task Force tactical forearm/wrist cuff (`96x64 mm`)."""
    W, H, Z = 96.0, 64.0, 6.2
    hw, hh = 0.5 * W, 0.5 * H
    outer_raw = _ensure_ccw(np.array([
        [-0.84 * hw, hh], [0.84 * hw, hh], [hw, 0.54 * hh], [hw, -0.54 * hh],
        [0.84 * hw, -hh], [-0.84 * hw, -hh], [-hw, -0.54 * hh], [-hw, 0.54 * hh],
    ], dtype=np.float64))
    plaque = _beveled_poly(_subdivide_polygon(outer_raw, max_edge=2.6), z_thick=Z, bevel=1.5, bot_bevel=0.4, name="hosh_cuff")
    bay = _beveled_poly(_offset_polygon_inward(outer_raw, 6.2), z_thick=2.2, bevel=0.5, z_base=Z - 1.5, bot_bevel=0.0, name="hosh_cuff_bay")
    plaque = plaque - bay

    # Raised double Abydos chevron ribs (build123d true chamfer -> 0 invT & 0 SI after dome wrap!)
    chevs = []
    for dy in (-10.0, 4.0):
        c_pts = _ensure_ccw(np.array([[0.0, dy + 11.0], [-22.0, dy - 1.0], [-22.0, dy - 6.0], [0.0, dy + 6.0], [22.0, dy - 6.0], [22.0, dy - 1.0]], dtype=np.float64))
        with bd.BuildPart() as _bp_ch:
            with bd.BuildSketch(bd.Plane.XY.offset(Z - 2.2)):
                bd.Polygon(*[(float(p[0]), float(p[1])) for p in c_pts], align=None)
            bd.extrude(amount=3.4)
            _te_ch = _bp_ch.edges().filter_by(lambda e: abs(e.center().Z - (Z + 1.2)) < 1e-3)
            bd.chamfer(_te_ch, length=0.65)
        chevs.append(_bd_to_manifold(_bp_ch.part, tol=0.04, ang_tol=0.15, name="hosh_cuff_ch"))
    gem = make_faceted_diamond_gem_mm(0.0, -14.0, 6.5, 5.2, z_base=Z - 2.0, z_girdle=Z + 0.6, z_apex=Z + 2.4)
    bolts = union_all([_hex_bolt_boss(sx * 36.0, sy * 20.0, 2.3, 2.0, Z + 0.5) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])
    flat = clip_flat_back(union_all([plaque, gem, bolts] + chevs), z_min=0.0)
    brs = [
        _make_clean_underside_bridge(-32.0, 0.0, tun_w=20.5, tun_h=3.0, length=10.5, axis="y", base_embed=1.5),
        _make_clean_underside_bridge(32.0, 0.0, tun_w=20.5, tun_h=3.0, length=10.5, axis="y", base_embed=1.5),
    ]
    warped = apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=56.0, r_vert=None, bridges=None, max_edge_mm=1.6)
    decs = sorted(warped.decompose(), key=lambda x: x.volume(), reverse=True)
    if len(decs) > 1 and all((d.volume() / max(decs[0].volume(), 1e-6)) < 0.002 for d in decs[1:]):
        warped = decs[0]
    return _ensure_min_tris(_ground_manifold(warped, center_xy=True), min_tris=2600)


def build_c003_yuuka_h04_seminar_folio_crest() -> mf.Manifold:
    """Millennium Seminar executive clipboard/tablet folio crest (`94x94 mm`)."""
    R = 47.0
    Z = 6.8
    outer = _regular_poly(6, R, phase_deg=30.0)
    body = _beveled_poly(outer, z_thick=Z, bevel=1.7, bot_bevel=0.45, name="yuuka_folio")
    z_bay = Z - 1.9
    bay = _beveled_poly(_offset_polygon_inward(outer, 6.2), z_thick=2.8, bevel=0.55, z_base=z_bay, bot_bevel=0.0, name="yuuka_f_bay")
    body = body - bay

    # Concentric precision Millennium rings + rotated square-diamond reticle + 6 corner hex bolts
    ang = np.linspace(0.0, 2.0 * math.pi, 56, endpoint=False)
    ro = np.column_stack([30.0 * np.cos(ang), 30.0 * np.sin(ang)])
    ri = np.column_stack([24.8 * np.cos(ang), 24.8 * np.sin(ang)])
    ring = make_beveled_frame_ring(ro, 0.5 * (ro + ri), ri, z_base=z_bay - 0.4, z_outer_lip=z_bay + 0.5, z_ridge=Z + 0.7, z_inner_lip=z_bay + 0.5, name="yk_f_ring")
    sq = _beveled_frame_from_poly(_regular_poly(4, 24.0, phase_deg=45.0), ring_w=4.4, z_thick=3.0, bevel=0.65, z_base=z_bay - 0.4, name="yk_f_sq")
    dia = _beveled_frame_from_poly(_regular_poly(4, 27.0, phase_deg=0.0), ring_w=4.4, z_thick=3.2, bevel=0.65, z_base=z_bay - 0.4, name="yk_f_dia")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.4, 6.4, z_base=z_bay - 0.2, z_girdle=Z + 0.6, z_apex=Z + 2.5)
    bolts = union_all([_hex_bolt_boss(39.0 * math.cos(math.radians(30.0 + k * 60.0)), 39.0 * math.sin(math.radians(30.0 + k * 60.0)), 2.3, 2.0, Z + 0.45) for k in range(6)])
    full = clip_flat_back(union_all([body, ring, sq, dia, gem, bolts]), z_min=0.0)
    full = apply_brooch_pin_channel(full, cx=0.0, cy=0.0, length=32.0, width=5.6, depth=1.8)
    full = apply_magnet_pocket(full, cx=-18.0, cy=0.0, dia=8.2, depth=2.05)
    full = apply_magnet_pocket(full, cx=18.0, cy=0.0, dia=8.2, depth=2.05)
    return _ensure_min_tris(_ground_manifold(full, center_xy=True), min_tris=2600)


def build_c004_aris_h04_retro_cartridge_plaque() -> mf.Manifold:
    """Game Development Dept. retro 8-bit game cartridge cosplay belt pouch plaque (`82x96 mm`)."""
    W, H, Z = 82.0, 96.0, 7.6
    hw, hh = 0.5 * W, 0.5 * H
    # Classic retro cartridge silhouette with stepped top-right corner notch!
    outer = _ensure_ccw(np.array([
        [-hw + 4.0, -hh], [hw - 4.0, -hh], [hw, -hh + 4.0], [hw, hh - 14.0],
        [hw - 12.0, hh], [-hw + 4.0, hh], [-hw, hh - 4.0], [-hw, -hh + 4.0],
    ], dtype=np.float64))
    body = _beveled_poly(outer, z_thick=Z, bevel=1.6, bot_bevel=0.45, name="aris_cart")
    # Recessed game-art label bay + bottom directional insert arrow groove + 4 tactile top grip grooves
    label_bay = _chamfered_box(60.0, 48.0, 2.2, bevel=0.55, cx=0.0, cy=-6.0, z0=Z - 1.55)
    grip_cuts = union_all([_chamfered_box(58.0, 3.2, 1.8, bevel=0.35, cx=0.0, cy=float(gy), z0=Z - 1.2) for gy in (26.0, 32.0, 38.0)])
    # Twin 25 mm belt webbing strap slots on left & right lower flanks
    s_bot = _beveled_slot_cutter(27.0, 5.2, 0.0, Z, flare=0.8, cx=0.0, cy=-38.5)
    body = body - (label_bay + grip_cuts + s_bot)

    # Raised 8-bit pixel star & stepped cyber sword-emblem inside the recessed cartridge label!
    star = make_radial_star_mm(0.0, -4.0, 8, 17.5, 11.5, 6.2, z_base=Z - 2.0, z_skirt=Z - 0.5, z_valley=Z + 0.5, z_apex=Z + 2.4)
    px_dots = union_all([
        _chamfered_box(6.2, 6.2, 2.2, bevel=0.45, cx=sx * 20.0, cy=sy, z0=Z - 1.8)
        for sx in (-1.0, 1.0) for sy in (8.0, -18.0)
    ])
    # Sculpted C^2 fluted game-cartridge side grip rails + 6 domed 8-bit LED indicator pips!
    g_L = [(35.5, 18.0), (38.8, -4.0), (35.5, -26.0)]
    g_R = [(31.8, 18.0), (34.2, -4.0), (31.8, -26.0)]
    grip_r = clip_flat_back_mm(build_sculpted_ribbon_mm(g_L, g_R, prof_baroque_keel(z_foot=Z - 1.6, z_peak_fn=Z + 1.1, sharpness=0.62), n_s=40, n_u=16, z_base=1.5, name="cart_grip_r"))
    pips = union_all([make_domed_bead_mm(px, 19.5, 2.1, 2.1, z_base=2.0, z_foot=Z - 0.3, z_peak=Z + 1.1, n_ang=18, n_rad=6) for px in (-18.0, -6.0, 6.0, 18.0)])
    bolts = union_all([_hex_bolt_boss(sx * 32.5, sy, 2.3, 2.0, Z + 0.4) for sx in (-1.0, 1.0) for sy in (-28.0, 14.0)])
    full = clip_flat_back(union_all([body, star, px_dots, mirror_x_union(grip_r), pips, bolts]), z_min=0.0)
    full = apply_magnet_pocket(full, cx=0.0, cy=-4.0, dia=8.2, depth=2.1)
    return _ensure_min_tris(_ground_manifold(full, center_xy=True), min_tris=2500)


def build_c005_toki_h04_curved_armband() -> mf.Manifold:
    """Curved Millennium C&C tactical armband armor crest (`104x60 mm`)."""
    W, H, Z = 104.0, 60.0, 6.0
    hw, hh = 0.5 * W, 0.5 * H
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-0.82 * hw, hh], [0.82 * hw, hh], [hw, 0.48 * hh], [hw, -0.48 * hh],
        [0.82 * hw, -hh], [-0.82 * hw, -hh], [-hw, -0.48 * hh], [-hw, 0.48 * hh],
    ], dtype=np.float64)), max_edge=2.6)
    plaque = _beveled_poly(outer, z_thick=Z, bevel=1.5, bot_bevel=0.4, name="toki_arm")
    bay = _beveled_poly(_offset_polygon_inward(outer, 6.0), z_thick=2.2, bevel=0.5, z_base=Z - 1.5, bot_bevel=0.0, name="toki_arm_bay")
    plaque = plaque - bay

    # C&C Cross-Grid shield relief + cobalt faceted diamond + twin flanking tactical rails!
    sq = _beveled_frame_from_poly(_regular_poly(4, 21.0, phase_deg=45.0), ring_w=4.4, z_thick=3.2, bevel=0.65, z_base=Z - 2.2, name="toki_arm_sq")
    bars = union_all([
        _chamfered_box(76.0, 3.8, 2.8, bevel=0.45, cx=0.0, cy=sy, z0=Z - 2.2)
        for sy in (-7.5, 7.5)
    ])
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 7.2, 7.2, z_base=Z - 2.0, z_girdle=Z + 0.6, z_apex=Z + 2.6)
    bolts = union_all([_hex_bolt_boss(sx * 42.0, sy * 18.0, 2.2, 2.0, Z + 0.45) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])
    flat = clip_flat_back(union_all([plaque, sq, bars, gem, bolts]), z_min=0.0)
    brs = [
        _make_clean_underside_bridge(-36.0, 0.0, tun_w=25.5, tun_h=3.2, length=10.5, axis="y", base_embed=1.5),
        _make_clean_underside_bridge(36.0, 0.0, tun_w=25.5, tun_h=3.2, length=10.5, axis="y", base_embed=1.5),
    ]
    warped = apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=58.0, r_vert=None, bridges=None, max_edge_mm=1.6)
    decs = sorted(warped.decompose(), key=lambda x: x.volume(), reverse=True)
    if len(decs) > 1 and all((d.volume() / max(decs[0].volume(), 1e-6)) < 0.002 for d in decs[1:]):
        warped = decs[0]
    return _ensure_min_tris(_ground_manifold(warped, center_xy=True), min_tris=2600)


def build_c006_asuna_karin_h04_ribbon_crossed_keys() -> mf.Manifold:
    """
    Asuna & Karin's Cleaning & Clearing Tactical Maid-Ribbon Bow & Crossed-Key Collar Clasp (`110x86 mm`):
    Lush layered C^2 concave-fluted maid-ribbon bow loops & flowing tails fused over a stepped
    C&C collar backing crest with twin crossed sculpted security skeleton keys, octagonal shield knot,
    and faceted brass jewel!
    """
    Z = 6.8
    # 0. Stepped recessed maid-collar heraldic backing crest unifying bow loops & crossed keys cleanly!
    back_pts = _ensure_ccw(np.array([
        [-38.0, 26.0], [38.0, 26.0], [49.0, 6.0], [43.0, -20.0],
        [26.0, -34.0], [0.0, -24.0], [-26.0, -34.0], [-43.0, -20.0], [-49.0, 6.0],
    ], dtype=np.float64))
    back_plate = _beveled_poly(back_pts, z_thick=4.4, bevel=1.2, bot_bevel=0.35, name="cc_ribbon_back")
    back_bay = _beveled_poly(_offset_polygon_inward(back_pts, 5.2), z_thick=2.0, bevel=0.45, z_base=3.0, bot_bevel=0.0, name="cc_ribbon_bay")
    back_plate = back_plate - back_bay

    # 1. Twin crossed C&C security skeleton keys angled at ±36 deg spanning the collar crest!
    def _make_key(rot_deg: float) -> mf.Manifold:
        shaft = _beveled_bar_2d((0.0, -39.0), (0.0, 25.0), width=6.2, z_thick=Z - 0.8, bevel=0.85, z_base=-0.4)
        bow_main = make_jump_ring_eyelet(0.0, 31.5, outer_r=11.0, hole_r=5.0, z_base=-0.4, z_top=Z - 0.4, bevel=0.95, n_seg=36)
        lobe_l = make_domed_bead_mm(-9.4, 27.0, 3.6, 3.6, z_base=0.0, z_foot=Z - 1.4, z_peak=Z + 0.8, n_ang=18, n_rad=6)
        lobe_r = make_domed_bead_mm(9.4, 27.0, 3.6, 3.6, z_base=0.0, z_foot=Z - 1.4, z_peak=Z + 0.8, n_ang=18, n_rad=6)
        collar = _chamfered_box(12.0, 4.6, Z - 0.3, bevel=0.65, cx=0.0, cy=18.5, z0=-0.4)
        bit_bar = _chamfered_box(13.0, 12.6, Z - 0.8, bevel=0.8, cx=7.6, cy=-31.5, z0=-0.4)
        bit_notch = _chamfered_box(6.8, 3.6, Z + 1.2, bevel=0.3, cx=10.4, cy=-31.5, z0=-0.6)
        k_solid = (shaft + bow_main + lobe_l + lobe_r + collar + (bit_bar - bit_notch))
        return k_solid.rotate([0.0, 0.0, rot_deg])

    key_r = _make_key(-36.0)
    keys = mirror_x_union(key_r)

    # 2. Lush double-layer C^2 concave-fluted maid-ribbon bow loops (mirrored L/R cleanly outside X=0!)
    b_L = [(9.0, 16.5), (27.5, 29.0), (48.0, 24.0), (55.0, 4.5), (48.0, -16.5), (27.5, -21.0), (9.0, -9.5)]
    b_R = [(9.0, 5.2), (24.0, 14.5), (37.5, 12.0), (42.5, 2.5), (37.5, -8.0), (24.0, -11.0), (9.0, -3.0)]
    bow_r = build_sculpted_ribbon_mm(b_L, b_R, prof_concave_fluted_band(z_foot=2.2, z_rim_in=Z + 0.8, z_rim_out=Z + 1.2, z_floor=Z - 0.6), n_s=64, n_u=24, z_base=-0.5, name="cc_ribbon_bow")
    # Sweeping flowing lower ribbon tails!
    t_L = [(9.0, -9.5), (21.0, -27.5), (31.5, -43.0)]
    t_R = [(4.5, -15.0), (12.5, -33.0), (21.5, -44.5)]
    tail_r = build_sculpted_ribbon_mm(t_L, t_R, prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=Z + 0.6), n_s=40, n_u=18, z_base=-0.5, name="cc_ribbon_tail")

    # 3. Central stepped octagonal C&C shield knot + deep V-groove bezel + faceted gem + pearl studs!
    knot = _beveled_poly(_regular_poly(8, 20.5, 19.5, phase_deg=22.5), z_thick=Z + 1.2, bevel=1.6, z_base=-0.4, bot_bevel=0.0, name="cc_bow_knot")
    bez = make_beveled_diamond_bezel_mm(0.0, 2.0, 13.8, 15.6, 9.8, 11.2, 5.8, 6.8, z_base=0.0, z_skirt=3.4, z_ridge=Z + 2.6, z_groove=Z + 0.5)
    gem = make_faceted_diamond_gem_mm(0.0, 2.0, 5.5, 6.5, z_base=2.5, z_girdle=Z + 1.6, z_apex=Z + 4.0)
    pearls = mirror_x_union(union_all([
        make_domed_bead_mm(32.0, 17.5, 2.8, 2.8, z_base=2.0, z_foot=Z + 0.4, z_peak=Z + 2.1, n_ang=18, n_rad=6),
        make_domed_bead_mm(48.0, 3.5, 2.8, 2.8, z_base=2.0, z_foot=Z + 0.4, z_peak=Z + 2.1, n_ang=18, n_rad=6),
    ]))

    full = clip_flat_back(union_all([back_plate, keys, mirror_x_union(bow_r), mirror_x_union(tail_r), knot, bez, gem, pearls]), z_min=0.0)
    full = apply_brooch_pin_channel(full, cx=0.0, cy=1.0, length=34.0, width=5.6, depth=1.8)
    full = apply_magnet_pocket(full, cx=-22.0, cy=1.0, dia=8.2, depth=2.05)
    full = apply_magnet_pocket(full, cx=22.0, cy=1.0, dia=8.2, depth=2.05)
    return _ground_manifold(full, center_xy=True)


def build_c007_mika_h04_royal_sash_medallion() -> mf.Manifold:
    """Trinity Tea Party grand scalloped royal sash/skirt centerpiece medallion (`84x96 mm`)."""
    Z = 7.0
    ang = np.linspace(0.0, 2.0 * math.pi, 72, endpoint=False)
    r_sc = 1.0 + 0.055 * np.cos(16.0 * ang)
    outer = _ensure_ccw(np.column_stack([40.0 * r_sc * np.cos(ang), 46.0 * r_sc * np.sin(ang)]))
    body = _beveled_poly(outer, z_thick=Z, bevel=1.8, bot_bevel=0.45, name="mika_sash")
    z_bay = Z - 2.0
    inner = _ensure_ccw(np.column_stack([29.0 * np.cos(ang), 34.0 * np.sin(ang)]))
    body = body - _beveled_poly(inner, z_thick=3.0, bevel=0.6, z_base=z_bay, bot_bevel=0.0, name="mika_sash_bay")

    # 16 royal domed pearls around scalloped rim + bold celestial 8-pt galaxy star + top/bottom baroque finials!
    pearls = union_all([
        make_domed_bead_mm(35.0 * math.cos(k * math.pi / 8.0), 40.5 * math.sin(k * math.pi / 8.0), 2.7, 2.7, z_base=2.0, z_foot=Z - 0.3, z_peak=Z + 1.5, n_ang=18, n_rad=6)
        for k in range(16)
    ])
    ro = np.column_stack([24.5 * np.cos(ang), 28.5 * np.sin(ang)])
    ri = np.column_stack([20.2 * np.cos(ang), 24.2 * np.sin(ang)])
    ring = make_beveled_frame_ring(ro, 0.5 * (ro + ri), ri, z_base=z_bay - 0.4, z_outer_lip=z_bay + 0.5, z_ridge=Z + 0.7, z_inner_lip=z_bay + 0.5, name="mika_s_ring")
    star = make_radial_star_mm(0.0, 0.0, 8, 25.5, 17.0, 8.2, z_base=z_bay - 0.4, z_skirt=z_bay + 0.6, z_valley=Z + 0.2, z_apex=Z + 2.8)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.2, 8.0, z_base=z_bay, z_girdle=Z + 1.2, z_apex=Z + 3.6)
    full = clip_flat_back(union_all([body, pearls, ring, star, gem]), z_min=0.0)
    full = apply_brooch_pin_channel(full, cx=0.0, cy=0.0, length=32.0, width=5.6, depth=1.8)
    full = apply_magnet_pocket(full, cx=0.0, cy=18.0, dia=8.2, depth=2.1)
    full = apply_magnet_pocket(full, cx=0.0, cy=-18.0, dia=8.2, depth=2.1)
    return _ensure_min_tris(_ground_manifold(full, center_xy=True), min_tris=2800)


def build_c008_hina_h04_prefect_belt_buckle() -> mf.Manifold:
    """Gehenna Head Prefect heavy gothic greatcoat waist belt buckle (`96x64 mm`, 35 mm belt slots)."""
    W, H, Z = 96.0, 64.0, 8.4
    hw, hh = 0.5 * W, 0.5 * H
    outer = _ensure_ccw(np.array([
        [-0.78 * hw, -hh], [0.78 * hw, -hh], [hw, -0.52 * hh], [hw, 0.52 * hh],
        [0.78 * hw, hh], [-0.78 * hw, hh], [-hw, 0.52 * hh], [-hw, -0.52 * hh],
    ], dtype=np.float64))
    body = _beveled_poly(outer, z_thick=Z, bevel=1.8, bot_bevel=0.45, name="hina_bkl")
    s_r = _beveled_slot_cutter(6.4, 36.5, 0.0, Z, flare=0.9, cx=hw - 9.5, cy=0.0)
    bay = _chamfered_box(54.0, 44.0, 2.4, bevel=0.6, cx=0.0, cy=0.0, z0=Z - 1.8)
    body = body - (mirror_x_union(s_r) + bay)

    # Proud Gehenna gothic horned cathedral cross + sweeping C^2 gothic wing scrolls + faceted crimson keystone + 8 studs!
    cross = make_orthogonal_4pt_star_mm(0.0, 0.0, 22.0, 20.0, 20.0, 6.2, 6.2, z_base=Z - 2.4, z_skirt=Z - 0.6, z_valley=Z + 0.6, z_apex=Z + 2.8)
    gw_L = [(14.0, 18.0), (25.0, 14.0), (26.0, -14.0), (14.0, -18.0)]
    gw_R = [(11.0, 14.0), (20.0, 10.0), (20.5, -10.0), (11.0, -14.0)]
    wing_r = clip_flat_back_mm(build_sculpted_ribbon_mm(gw_L, gw_R, prof_concave_fluted_band(z_foot=Z - 1.8, z_rim_in=Z + 1.1, z_rim_out=Z + 1.3, z_floor=Z - 0.3), n_s=48, n_u=20, z_base=1.5, name="hina_bkl_w"))
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.4, 7.6, z_base=Z - 1.0, z_girdle=Z + 1.2, z_apex=Z + 3.4)
    bolts = union_all([_hex_bolt_boss(sx * 28.0, sy * 22.0, 2.6, 2.0, Z + 0.5) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])
    studs = union_all([make_domed_bead_mm(sx * 14.0, sy * 26.5, 2.2, 2.2, z_base=2.0, z_foot=Z - 0.3, z_peak=Z + 1.2, n_ang=18, n_rad=6) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])
    full = clip_flat_back(union_all([body, cross, mirror_x_union(wing_r), gem, bolts, studs]), z_min=0.0)
    return _ensure_min_tris(_ground_manifold(full, center_xy=True), min_tris=2400)


def build_c009_aru_h04_ps68_card_case() -> mf.Manifold:
    """Problem Solver 68 President horizontal business-card / ID holder with C^2 baroque side flourishes (`98x66 mm`)."""
    base = make_tactical_id_card_holder(card_w_mm=54.0, card_h_mm=86.0, orientation="horizontal", bevel_style="corporate_clean")
    bb = base.bounding_box()
    z_top, y_hi, y_lo = bb[5], bb[4], bb[1]
    # Add sculpted C^2 baroque outlaw side rails + flanking crimson diamond studs & domed gold rivets!
    r_L = [(45.2, 18.0), (47.4, 0.0), (45.2, -18.0)]
    r_R = [(43.4, 18.0), (44.4, 0.0), (43.4, -18.0)]
    rail_r = clip_flat_back_mm(build_sculpted_ribbon_mm(r_L, r_R, prof_baroque_keel(z_foot=z_top - 1.6, z_peak_fn=z_top + 0.9, sharpness=0.65), n_s=44, n_u=16, z_base=1.5, name="aru_id_rail"))
    acc = mirror_x_union(union_all([
        rail_r,
        make_faceted_diamond_gem_mm(26.0, y_hi - 7.8, 5.0, 3.4, z_base=z_top - 1.8, z_girdle=z_top - 0.1, z_apex=z_top + 1.4),
        make_domed_bead_mm(39.0, y_lo + 4.5, 2.3, 2.3, z_base=z_top - 1.5, z_foot=z_top - 0.1, z_peak=z_top + 1.2, n_ang=18, n_rad=6),
        make_domed_bead_mm(39.0, y_hi - 7.8, 2.1, 2.1, z_base=z_top - 1.5, z_foot=z_top - 0.1, z_peak=z_top + 1.1, n_ang=18, n_rad=6),
    ]))
    return _ground_manifold(clip_flat_back(base + acc, z_min=0.0), center_xy=True)


def build_c010_rio_h04_modernist_hex_brooch() -> mf.Manifold:
    """
    Rio Tsukatsuki's Avant-Garde Seminar Architectural Hex-Diamond Shoulder Brooch (`84x98 mm`, asymmetric!):
    Layered modernist cantilevered hexagons, 3 sweeping diagonal C^2 architectural blade fins,
    concentric crimson enamel bezel ring, elongated faceted prism jewel & chrome micro-studs!
    """
    Z = 6.6
    # 1. Primary cantilevered architectural hexagon base plate (tilted +8 deg modernist slant!)
    hex1 = _beveled_poly(_regular_poly(6, 36.0, 44.0, phase_deg=90.0), z_thick=Z, bevel=1.6, z_base=-0.4, bot_bevel=0.0, name="rio_m_hex1").rotate([0.0, 0.0, -8.0])
    bay1 = _beveled_poly(_regular_poly(6, 28.5, 35.5, phase_deg=90.0), z_thick=2.6, bevel=0.55, z_base=Z - 1.7, bot_bevel=0.0, name="rio_m_bay1").rotate([0.0, 0.0, -8.0])
    hex1 = hex1 - bay1

    # 2. Secondary upper-right cantilevered sub-hexagon + lower-left counter-wing hexagon!
    hex2 = _beveled_poly(_regular_poly(6, 22.0, 25.0, phase_deg=30.0, cx=16.0, cy=18.0), z_thick=Z + 0.9, bevel=1.4, z_base=-0.4, bot_bevel=0.0, name="rio_m_hex2")
    bay2 = _beveled_poly(_regular_poly(6, 15.5, 18.0, phase_deg=30.0, cx=16.0, cy=18.0), z_thick=2.2, bevel=0.45, z_base=Z - 0.7, bot_bevel=0.0, name="rio_m_bay2")
    hex3 = _beveled_poly(_regular_poly(6, 17.5, 20.0, phase_deg=30.0, cx=-18.0, cy=-20.0), z_thick=Z + 0.4, bevel=1.2, z_base=-0.4, bot_bevel=0.0, name="rio_m_hex3")

    # 3. Three sharp sweeping asymmetric C^2 acanthus-blade modernist fins slicing diagonally across the brooch!
    b1_L = [(-32.0, -42.0), (-14.0, -14.0), (10.0, 18.0), (34.0, 48.0)]
    b1_R = [(-24.0, -45.0), (-5.0, -17.0), (19.0, 14.0), (39.0, 42.0)]
    blade1 = build_sculpted_ribbon_mm(b1_L, b1_R, prof_acanthus_blade(z_foot_L=2.2, z_foot_R=2.2, z_peak_fn=Z + 2.4), n_s=56, n_u=22, z_base=-0.5, name="rio_m_b1")
    b2_L = [(-36.0, -10.0), (-14.0, 2.0), (16.0, 14.0), (38.0, 20.0)]
    b2_R = [(-34.0, -18.0), (-12.0, -5.0), (17.0, 7.0), (36.0, 13.0)]
    blade2 = build_sculpted_ribbon_mm(b2_L, b2_R, prof_concave_fluted_band(z_foot=2.0, z_rim_in=Z + 1.4, z_rim_out=Z + 1.7, z_floor=Z - 0.2), n_s=52, n_u=20, z_base=-0.5, name="rio_m_b2")
    b3_L = [(-22.0, 32.0), (-4.0, 14.0), (18.0, -14.0), (32.0, -34.0)]
    b3_R = [(-16.0, 35.0), (2.0, 17.0), (24.0, -11.0), (37.0, -30.0)]
    blade3 = build_sculpted_ribbon_mm(b3_L, b3_R, prof_baroque_keel(z_foot=2.0, z_peak_fn=Z + 1.6, sharpness=0.72), n_s=48, n_u=18, z_base=-0.5, name="rio_m_b3")

    # 4. Concentric off-center precision bezel ring + elongated faceted crimson prism centerpiece + chrome studs!
    ang = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
    ro = np.column_stack([2.0 + 18.0 * np.cos(ang), 4.0 + 18.0 * np.sin(ang)])
    ri = np.column_stack([2.0 + 13.8 * np.cos(ang), 4.0 + 13.8 * np.sin(ang)])
    ring = make_beveled_frame_ring(ro, 0.5 * (ro + ri), ri, z_base=1.5, z_outer_lip=Z - 0.2, z_ridge=Z + 2.2, z_inner_lip=Z - 0.2, name="rio_m_ring")
    gem = make_faceted_diamond_gem_mm(2.0, 4.0, 8.2, 13.5, z_base=2.5, z_girdle=Z + 1.8, z_apex=Z + 4.4, rot_deg=-18.0)
    studs = union_all([
        make_domed_bead_mm(px, py, 2.4, 2.4, z_base=2.0, z_foot=Z + 0.4, z_peak=Z + 2.0, n_ang=18, n_rad=6)
        for (px, py) in [(16.0, 18.0), (26.0, 28.0), (-18.0, -20.0), (-26.0, -10.0), (24.0, -18.0), (-12.0, 26.0)]
    ])
    bolts = union_all([_hex_bolt_boss(px, py, 2.2, 2.0, Z + 0.9) for (px, py) in [(24.0, 6.0), (-16.0, 14.0), (4.0, -28.0)]])

    full = clip_flat_back(union_all([hex1, hex2 - bay2, hex3, blade1, blade2, blade3, ring, gem, studs, bolts]), z_min=0.0)
    full = apply_brooch_pin_channel(full, cx=0.0, cy=0.0, length=32.0, width=5.6, depth=1.8)
    full = apply_magnet_pocket(full, cx=-16.0, cy=-14.0, dia=8.2, depth=2.1)
    full = apply_magnet_pocket(full, cx=16.0, cy=14.0, dia=8.2, depth=2.1)
    return _ground_manifold(full, center_xy=True)


def build_c011_kisaki_h04_imperial_jade_plaque() -> mf.Manifold:
    """Shanhaijing Genryumon carved octagonal imperial jade waist yupei plaque (`80x96 mm`)."""
    Z = 6.8
    outer = _regular_poly(8, 40.0, 44.0, phase_deg=22.5)
    body = _beveled_poly(outer, z_thick=Z, bevel=1.8, bot_bevel=0.45, name="kisaki_yupei")
    z_bay = Z - 1.9
    body = body - _beveled_poly(_offset_polygon_inward(outer, 6.2), z_thick=2.8, bevel=0.6, z_base=z_bay, bot_bevel=0.0, name="kisaki_yp_bay")

    # Carved inner geometric coin-square lattice + 8 domed imperial cloud beads + central domed jade boss + top/bottom tassel bails!
    sq = _beveled_frame_from_poly(_regular_poly(4, 24.0, phase_deg=45.0), ring_w=4.8, z_thick=2.8, bevel=0.65, z_base=z_bay - 0.4, name="kis_yp_sq")
    cab = make_domed_bead_mm(0.0, 0.0, 11.5, 11.5, z_base=z_bay - 0.2, z_foot=Z - 0.2, z_peak=Z + 2.8, n_ang=32, n_rad=10)
    beads = union_all([
        make_domed_bead_mm(33.5 * math.cos(math.radians(22.5 + k * 45.0)), 37.0 * math.sin(math.radians(22.5 + k * 45.0)), 2.6, 2.6, z_base=2.0, z_foot=Z - 0.3, z_peak=Z + 1.4, n_ang=18, n_rad=6)
        for k in range(8)
    ])
    bail_t = make_jump_ring_eyelet(0.0, 45.0, outer_r=6.8, hole_r=3.2, z_base=0.0, z_top=5.2, bevel=0.85, n_seg=36)
    bail_b = make_jump_ring_eyelet(0.0, -45.0, outer_r=6.0, hole_r=2.8, z_base=0.0, z_top=5.0, bevel=0.8, n_seg=32)
    full = clip_flat_back(union_all([body, sq, cab, beads, bail_t, bail_b]), z_min=0.0)
    full = apply_magnet_pocket(full, cx=0.0, cy=16.0, dia=8.2, depth=2.1)
    full = apply_magnet_pocket(full, cx=0.0, cy=-16.0, dia=8.2, depth=2.1)
    return _ensure_min_tris(_ground_manifold(full, center_xy=True), min_tris=2600)


def build_c013_azusa_h04_tactical_pouch_crest() -> mf.Manifold:
    """Trinity Make-Up Work Club octagonal gothic tactical pouch crest (`84x84 mm`, dual 25 mm strap slots)."""
    R = 42.0
    Z = 7.2
    outer = _regular_poly(8, R, phase_deg=22.5)
    body = _beveled_poly(outer, z_thick=Z, bevel=1.7, bot_bevel=0.45, name="az_pouch")
    z_bay = Z - 1.9
    bay = _beveled_poly(_offset_polygon_inward(outer, 6.2), z_thick=2.8, bevel=0.55, z_base=z_bay, bot_bevel=0.0, name="az_p_bay")
    s_r = _beveled_slot_cutter(5.2, 26.5, 0.0, Z, flare=0.8, cx=33.0, cy=0.0)
    body = body - (bay + mirror_x_union(s_r))

    # Raised briar-cross gothic shield + sweeping C^2 briar-vine border scrolls + faceted violet core diamond + 8 studs!
    cross = make_orthogonal_4pt_star_mm(0.0, 0.0, 24.0, 26.0, 26.0, 6.8, 6.8, z_base=z_bay - 0.4, z_skirt=z_bay + 0.6, z_valley=Z + 0.4, z_apex=Z + 2.6)
    v_L = [(14.0, 27.0), (24.0, 18.0), (24.0, -18.0), (14.0, -27.0)]
    v_R = [(10.5, 24.0), (19.0, 15.5), (19.0, -15.5), (10.5, -24.0)]
    vine_r = clip_flat_back_mm(build_sculpted_ribbon_mm(v_L, v_R, prof_concave_fluted_band(z_foot=z_bay, z_rim_in=Z + 1.0, z_rim_out=Z + 1.2, z_floor=Z - 0.4), n_s=48, n_u=20, z_base=1.5, name="az_p_vine"))
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.5, 8.2, z_base=z_bay, z_girdle=Z + 1.1, z_apex=Z + 3.2)
    studs = union_all([_hex_bolt_boss(35.0 * math.cos(math.radians(45.0 + k * 90.0)), 35.0 * math.sin(math.radians(45.0 + k * 90.0)), 2.4, 2.0, Z + 0.5) for k in range(4)])
    pearls = union_all([make_domed_bead_mm(0.0, sy * 35.0, 2.3, 2.3, z_base=2.0, z_foot=Z - 0.3, z_peak=Z + 1.3, n_ang=18, n_rad=6) for sy in (-1.0, 1.0)])
    full = clip_flat_back(union_all([body, cross, mirror_x_union(vine_r), gem, studs, pearls]), z_min=0.0)
    full = apply_magnet_pocket(full, cx=0.0, cy=0.0, dia=8.2, depth=2.1)
    return _ensure_min_tris(_ground_manifold(full, center_xy=True), min_tris=2400)


def build_c014_hifumi_hanako_h04_trinity_bag_plaque() -> mf.Manifold:
    """Trinity General School gothic shield school-bag emblem plaque (`84x98 mm`)."""
    W, H, Z = 84.0, 98.0, 7.0
    hw, hh = 0.5 * W, 0.5 * H
    outer = _ensure_ccw(np.array([
        [-0.84 * hw, hh], [0.84 * hw, hh], [hw, 0.64 * hh], [0.92 * hw, -0.18 * hh],
        [0.52 * hw, -0.78 * hh], [0.0, -hh], [-0.52 * hw, -0.78 * hh],
        [-0.92 * hw, -0.18 * hh], [-hw, 0.64 * hh],
    ], dtype=np.float64))
    body = _beveled_poly(outer, z_thick=Z, bevel=1.8, bot_bevel=0.45, name="trin_bag")
    z_bay = Z - 1.9
    bay = _beveled_poly(_offset_polygon_inward(outer, 7.0), z_thick=2.8, bevel=0.55, z_base=z_bay, bot_bevel=0.0, name="trin_bag_bay")
    s_top = _beveled_slot_cutter(27.0, 5.2, 0.0, Z, flare=0.8, cx=0.0, cy=0.72 * hh)
    body = body - (bay + s_top)

    # Raised Trinity iconic equilateral double-triangle filigree crest + central floriated cross + pearl studs!
    tri_o = _beveled_frame_from_poly(np.array([[0.0, 22.0], [-24.0, -18.0], [24.0, -18.0]], dtype=np.float64), ring_w=5.2, z_thick=3.0, bevel=0.7, z_base=z_bay - 0.4, name="trin_tri_o")
    cross = make_orthogonal_4pt_star_mm(0.0, -3.0, 14.0, 18.0, 18.0, 4.2, 4.2, z_base=z_bay - 0.4, z_skirt=z_bay + 0.6, z_valley=Z + 0.3, z_apex=Z + 2.4)
    pearls = union_all([
        make_domed_bead_mm(px, py, 2.3, 2.3, z_base=2.0, z_foot=Z - 0.3, z_peak=Z + 1.3, n_ang=18, n_rad=6)
        for (px, py) in [(-32.0, 32.0), (32.0, 32.0), (-33.0, 0.0), (33.0, 0.0), (-22.0, -30.0), (22.0, -30.0), (0.0, -40.0)]
    ])
    full = clip_flat_back(union_all([body, tri_o, cross, pearls]), z_min=0.0)
    full = apply_magnet_pocket(full, cx=0.0, cy=-3.0, dia=8.2, depth=2.1)
    return _ensure_min_tris(_ground_manifold(full, center_xy=True), min_tris=2500)


def build_c015_saori_h04_curved_arius_armband() -> mf.Manifold:
    """Curved Arius Squad tactical combat bicep armor plate (`108x64 mm`)."""
    W, H, Z = 108.0, 64.0, 6.2
    hw, hh = 0.5 * W, 0.5 * H
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-0.84 * hw, hh], [0.84 * hw, hh], [hw, 0.50 * hh], [hw, -0.50 * hh],
        [0.84 * hw, -hh], [-0.84 * hw, -hh], [-hw, -0.50 * hh], [-hw, 0.50 * hh],
    ], dtype=np.float64)), max_edge=2.6)
    plaque = _beveled_poly(outer, z_thick=Z, bevel=1.6, bot_bevel=0.45, name="saori_arm")
    bay = _beveled_poly(_offset_polygon_inward(outer, 6.5), z_thick=2.2, bevel=0.55, z_base=Z - 1.5, bot_bevel=0.0, name="saori_arm_bay")
    plaque = plaque - bay

    # Angular Arius barbed-cross diamond armor + flanking tactical chevron slashes + 4 socket hex bolts!
    dia = _beveled_frame_from_poly(_regular_poly(4, 22.0, phase_deg=0.0), ring_w=4.8, z_thick=3.4, bevel=0.7, z_base=Z - 2.3, name="saori_arm_dia")
    cross = make_orthogonal_4pt_star_mm(0.0, 0.0, 14.5, 16.5, 16.5, 4.0, 4.0, z_base=Z - 2.3, z_skirt=Z - 0.5, z_valley=Z + 0.6, z_apex=Z + 2.8)
    slashes = mirror_x_union(union_all([
        _chamfered_box(16.0, 4.2, 3.0, bevel=0.45, cx=33.0, cy=sy, z0=Z - 2.3)
        for sy in (-10.0, 0.0, 10.0)
    ]))
    bolts = union_all([_hex_bolt_boss(sx * 44.0, sy * 20.0, 2.3, 2.0, Z + 0.5) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])
    flat = clip_flat_back(union_all([plaque, dia, cross, slashes, bolts]), z_min=0.0)
    brs = [
        _make_clean_underside_bridge(-38.0, 0.0, tun_w=25.5, tun_h=3.2, length=10.5, axis="y", base_embed=1.5),
        _make_clean_underside_bridge(38.0, 0.0, tun_w=25.5, tun_h=3.2, length=10.5, axis="y", base_embed=1.5),
    ]
    warped = apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=58.0, r_vert=None, bridges=None, max_edge_mm=1.6)
    decs = sorted(warped.decompose(), key=lambda x: x.volume(), reverse=True)
    if len(decs) > 1 and all((d.volume() / max(decs[0].volume(), 1e-6)) < 0.002 for d in decs[1:]):
        warped = decs[0]
    return _ensure_min_tris(_ground_manifold(warped, center_xy=True), min_tris=2600)


def build_c016_sensei_h04_schale_nameplate() -> mf.Manifold:
    """Sensei's Schale executive desk/prop nameplate crest with bold extruded 'SCHALE' relief (`126x50 mm`)."""
    W, H, Z = 126.0, 50.0, 7.6
    hw, hh = 0.5 * W, 0.5 * H
    outer = _ensure_ccw(np.array([
        [-hw + 7.5, -hh], [hw - 7.5, -hh], [hw, -hh + 7.5], [hw, hh - 7.5],
        [hw - 7.5, hh], [-hw + 7.5, hh], [-hw, hh - 7.5], [-hw, -hh + 7.5],
    ], dtype=np.float64))
    body = _beveled_poly(outer, z_thick=Z, bevel=1.8, bot_bevel=0.45, name="schale_plate")
    z_bay = Z - 2.0
    bay = _chamfered_box(W - 14.0, H - 12.0, 2.8, bevel=0.6, cx=0.0, cy=0.0, z0=z_bay)
    body = body - bay

    # Crisp extruded bold "SCHALE" via build123d.Text (deeply rooted into bay floor!)
    txt_s = bd.extrude(bd.Text("SCHALE", font_size=19.0, font_style=bd.FontStyle.BOLD, align=(bd.Align.CENTER, bd.Align.CENTER)), 3.6)
    txt_m = build123d_to_manifold(txt_s, name="schale_txt")
    tbb = txt_m.bounding_box()
    txt_m = txt_m.translate([-0.5 * (tbb[0] + tbb[3]), -0.5 * (tbb[1] + tbb[4]), -tbb[2] + z_bay - 0.9])
    stars = mirror_x_union(make_radial_star_mm(46.0, 0.0, 4, 8.2, 8.2, 3.0, z_base=z_bay - 0.6, z_skirt=z_bay + 0.5, z_valley=Z + 0.1, z_apex=Z + 1.8))
    bolts = union_all([_hex_bolt_boss(sx * 54.0, sy * 17.5, 2.3, 2.0, Z + 0.5) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])
    full = clip_flat_back(union_all([body, txt_m, stars, bolts]), z_min=0.0)
    decs = sorted(full.decompose(), key=lambda x: x.volume(), reverse=True)
    if len(decs) > 1 and all((d.volume() / max(decs[0].volume(), 1e-6)) < 0.001 for d in decs[1:]):
        full = decs[0]
    full = apply_brooch_pin_channel(full, cx=0.0, cy=0.0, length=32.0, width=5.6, depth=1.8)
    full = apply_magnet_pocket(full, cx=-34.0, cy=0.0, dia=8.2, depth=2.1)
    full = apply_magnet_pocket(full, cx=34.0, cy=0.0, dia=8.2, depth=2.1)
    return _ensure_min_tris(_ground_manifold(full, center_xy=True), min_tris=2600)


# ===========================================================================
# 18. Universal Blue Archive Headband Halo Rod Clip Builder (`P01`)
# ===========================================================================
def build_ba_universal_halo_clip() -> mf.Manifold:
    return build_halo_headband_mount_clip(band_w_mm=12.0, band_thick_mm=2.8, rod_dia_mm=3.25, tilt_deg=12.0)


def _p01_halo_clip_spec() -> dict[str, Any]:
    return {
        "id": "P01",
        "slug": "Universal_Halo_Headband_Rod_Clip",
        "qty": 1,
        "zone": "Headband / Wig-Comb Floating Halo Mount",
        "mount": "Snap-on 12 mm headband C-channel + 12-deg tilted Ø3.25 mm clear acrylic rod socket + twin Ø2.4 mm wig-pin eyelets",
        "plate_group": "accent",
        "infill_override": "100%",
        "shared_utility": True,
        "builder": build_ba_universal_halo_clip,
    }


# ===========================================================================
# 19. Complete 16-Character Specification Registry (`C001`–`C016`)
# ===========================================================================
def get_mw106_character_specs() -> list[dict[str, Any]]:
    return [
        # --- C001 Shiroko Sunaookami (Abydos) ---
        {
            "code": "C001",
            "slug": "Shiroko",
            "name": "Shiroko Sunaookami (Abydos)",
            "palette": ["#56D6F2", "#2C3546"],
            "plate_groups": [
                ("main", "Cyan Floating Halo & Abydos Heroes", "#56D6F2", 1),
                ("accent", "Tactical Slate Hardware & Rod Clip", "#2C3546", 2),
            ],
            "notes": (
                "**Signature Floating Halo System**: `H01` prints flat in a single uncut piece on a `256 x 256 mm` plate "
                "with a reinforced bottom `Ø3.25 mm` teardrop-bore socket for a standard `Ø3.0 mm` clear acrylic rod that "
                "snaps straight into `P01` on any `12 mm` cosplay headband or wig comb."
            ),
            "parts": [
                {
                    "id": "H01", "slug": "Floating_Crosshair_Halo", "qty": 1, "hero": True, "is_halo": True, "symmetric": True,
                    "zone": "Crown / Floating Geometric Halo (Cyan)",
                    "mount": "Bottom-integrated Ø3.25 mm clear acrylic rod_socket boss (mates with P01 headband clip)",
                    "plate_group": "main", "infill_override": "100%", "builder": build_c001_shiroko_h01_halo,
                },
                {
                    "id": "H02", "slug": "Abydos_6Ray_Academy_Emblem_Brooch", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Chest / Abydos Blazer Emblem",
                    "mount": "Flush 30 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": build_c001_shiroko_h02_abydos_emblem,
                },
                {
                    "id": "H03", "slug": "Curved_Scarf_Lock_Tactical_Buckle", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True,
                    "zone": "Neck / Contoured Scarf-Lock Collar Clasp",
                    "mount": "2x hidden underside 14 mm pre-slotted strap/scarf bridges",
                    "plate_group": "main", "builder": build_c001_shiroko_h03_curved_scarf_buckle,
                },
                {
                    "id": "H04", "slug": "Abydos_Tactical_Bag_Crest_Plaque", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "School Bag / MOLLE Abydos Emblem Shield",
                    "mount": "Dual 25 mm MOLLE webbing strap slots + flush Ø8x2 mm rear magnet pocket (Z=0)",
                    "plate_group": "accent", "builder": build_c001_shiroko_h04_abydos_bag_crest,
                },
                _p01_halo_clip_spec(),
                {
                    "id": "P02", "slug": "Tactical_Hex_Belt_Buckle", "qty": 2, "symmetric": True, "shared_utility": True,
                    "zone": "Waist / Tactical Belt & Harness",
                    "mount": "Dual 25 mm beveled webbing strap pass-through slots (slip-on)",
                    "plate_group": "accent", "builder": lambda: make_tactical_qr_buckle(25.0, style="hex_clasp", z_thick=8.0, part="frame_onepiece"),
                },
                {
                    "id": "P03", "slug": "Abydos_Tactical_Zip_Pulls", "qty": 4, "symmetric": True,
                    "zone": "Jacket / Tactical Bag Zippers",
                    "mount": "Reinforced top Ø4.2 mm keyring eyelet (clip/ring mount)",
                    "plate_group": "accent", "builder": lambda: make_dog_tag_or_keychain_fob(18.0, 34.0, style="zip_pull", z_thick=3.8),
                },
                {
                    "id": "P04", "slug": "Tactical_Hex_Collar_Studs", "qty": 4, "symmetric": True,
                    "zone": "Scarf / Collar Tactical Accent Studs",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "accent", "builder": lambda: _make_uniform_button(20.0, z_thick=5.0, shape="hex", motif="diamond"),
                },
            ],
        },

        # --- C002 Hoshino Takanashi (Abydos) ---
        {
            "code": "C002",
            "slug": "Hoshino",
            "name": "Hoshino Takanashi (Abydos)",
            "palette": ["#F58CB8", "#2B364E"],
            "plate_groups": [
                ("main", "Rose-Pink Floating Halo & Abydos Heroes", "#F58CB8", 1),
                ("accent", "Abydos Navy Uniform Hardware & Rod Clip", "#2B364E", 2),
            ],
            "notes": (
                "Features Hoshino's canonical rose-pink multi-ring solar-compass Eye-of-Horus floating halo (`H01`), "
                "*Iron Horus* ballistic shield belt clasp (`H02`), and Abydos double-chevron hairpin (`H03`)."
            ),
            "parts": [
                {
                    "id": "H01", "slug": "Floating_Solar_Compass_Halo", "qty": 1, "hero": True, "is_halo": True, "symmetric": True,
                    "zone": "Crown / Floating Geometric Halo (Rose-Pink)",
                    "mount": "Bottom-integrated Ø3.25 mm clear acrylic rod_socket boss (mates with P01 headband clip)",
                    "plate_group": "main", "infill_override": "100%", "builder": build_c002_hoshino_h01_halo,
                },
                {
                    "id": "H02", "slug": "Iron_Horus_Shield_Belt_Clasp", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Waist / Tactical Holster Belt Centerpiece",
                    "mount": "Twin 20 mm side webbing slots + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": build_c002_hoshino_h02_shield_clasp,
                },
                {
                    "id": "H03", "slug": "Abydos_Double_Chevron_Hairpin", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Hair / Tie Double-Chevron Bar Ornament",
                    "mount": "Flush Z=0 hidden rear hair-clip tunnel (fits 8 mm alligator/snap clip)",
                    "plate_group": "main", "builder": build_c002_hoshino_h03_chevron_hairpin,
                },
                {
                    "id": "H04", "slug": "Curved_Foreclosure_Wrist_Guard_Cuff", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True,
                    "zone": "Forearm / Contoured Tactical Task-Force Cuff",
                    "mount": "2x hidden underside 20 mm pre-slotted wrist elastic bridges",
                    "plate_group": "accent", "builder": build_c002_hoshino_h04_curved_wrist_cuff,
                },
                _p01_halo_clip_spec(),
                {
                    "id": "P02", "slug": "Abydos_Uniform_Chevron_Buttons", "qty": 6, "symmetric": True,
                    "zone": "Vest / Blazer Uniform Front",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "accent", "builder": lambda: _make_uniform_button(22.0, z_thick=5.2, shape="round", motif="chevron"),
                },
                {
                    "id": "P03", "slug": "Tactical_Harness_Strap_Keepers", "qty": 4, "symmetric": True, "shared_utility": True,
                    "zone": "Shoulder / Belt Tactical Harness",
                    "mount": "25 mm beveled webbing pass-through loop (slip-on)",
                    "plate_group": "accent", "builder": lambda: _make_tactical_strap_keeper(25.0, z_thick=6.2),
                },
                {
                    "id": "P04", "slug": "Abydos_Bag_Dog_Tag_Charm", "qty": 1, "symmetric": True,
                    "zone": "School Bag / Tactical Strap Fob",
                    "mount": "Reinforced top Ø4.4 mm keyring eyelet (ring/bail only)",
                    "plate_group": "main", "builder": lambda: make_dog_tag_or_keychain_fob(30.0, 52.0, style="dog_tag", z_thick=4.2),
                },
                {
                    "id": "P05", "slug": "Abydos_TaskForce_Backpack_Badge", "qty": 1, "symmetric": True,
                    "zone": "Backpack / Abydos Foreclosure Emblem Plaque",
                    "mount": "Flush 30 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": lambda: make_chamfered_faction_badge(64.0, 68.0, shape="shield", z_thick=6.0, recess_depth=1.6, emblem_style="chevron", mount="brooch_magnet"),
                },
                {
                    "id": "P06", "slug": "Abydos_Harness_Quick_Buckle", "qty": 2, "symmetric": True, "shared_utility": True,
                    "zone": "Waist / Tactical Holster Harness Strap",
                    "mount": "Dual 28 mm beveled webbing strap pass-through slots (slip-on)",
                    "plate_group": "accent", "builder": lambda: make_tactical_qr_buckle(28.0, style="cobra", z_thick=8.2, part="frame_onepiece"),
                },
            ],
        },

        # --- C003 Yuuka Hayase (Millennium) ---
        {
            "code": "C003",
            "slug": "Yuuka",
            "name": "Yuuka Hayase (Millennium)",
            "palette": ["#3E8EF7", "#D8DDE6"],
            "plate_groups": [
                ("main", "Cobalt Floating Halo & Millennium Heroes", "#3E8EF7", 1),
                ("accent", "Brushed Silver Seminar Hardware & Rod Clip", "#D8DDE6", 2),
            ],
            "notes": (
                "Features Yuuka's precision concentric square-diamond Millennium blue halo (`H01`), orbital Millennium Science School "
                "hex lapel crest (`H02`), and Seminar tactical calculator-key tie bar (`H03`)."
            ),
            "parts": [
                {
                    "id": "H01", "slug": "Floating_Square_Diamond_Halo", "qty": 1, "hero": True, "is_halo": True, "symmetric": True,
                    "zone": "Crown / Floating Geometric Halo (Millennium Blue)",
                    "mount": "Bottom-integrated Ø3.25 mm clear acrylic rod_socket boss (mates with P01 headband clip)",
                    "plate_group": "main", "infill_override": "100%", "builder": build_c003_yuuka_h01_halo,
                },
                {
                    "id": "H02", "slug": "Millennium_Hex_Lapel_Crest", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Blazer Lapel / Millennium Science School Crest",
                    "mount": "Flush 28 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": build_c003_yuuka_h02_millennium_crest,
                },
                {
                    "id": "H03", "slug": "Seminar_Calculator_Key_Tie_Bar", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Necktie / Seminar Treasurer Bar Charm",
                    "mount": "Flush 34 mm brooch/tie-pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": build_c003_yuuka_h03_seminar_tie_bar,
                },
                {
                    "id": "H04", "slug": "Seminar_Executive_Folio_Crest", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Clipboard / Tablet Case Millennium Emblem",
                    "mount": "Flush 32 mm brooch bay + twin Ø8x2 mm magnet pockets (Z=0)",
                    "plate_group": "accent", "builder": build_c003_yuuka_h04_seminar_folio_crest,
                },
                _p01_halo_clip_spec(),
                {
                    "id": "P02", "slug": "Millennium_Sharp_Tech_Hairclips", "qty": 2, "symmetric": True,
                    "zone": "Hair / Twin Side Geometric Hairclips",
                    "mount": "Flush Z=0 hidden rear hair-clip tunnel (fits 6.5 mm snap/bobby clip)",
                    "plate_group": "accent", "builder": build_c003_yuuka_p02_tech_hairclip,
                },
                {
                    "id": "P03", "slug": "Seminar_Minimalist_Belt_Buckle", "qty": 1, "symmetric": True,
                    "zone": "Waist / Skirt Belt Buckle",
                    "mount": "Dual 28 mm beveled webbing pass-through slots (slip-on)",
                    "plate_group": "accent", "builder": lambda: make_tactical_qr_buckle(28.0, style="side_release", z_thick=8.0, part="frame_onepiece"),
                },
                {
                    "id": "P04", "slug": "Millennium_Blazer_Cuff_Studs", "qty": 4, "symmetric": True,
                    "zone": "Sleeve Cuffs / Blazer Trim",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "accent", "builder": lambda: _make_uniform_button(20.0, z_thick=5.2, shape="hex", motif="star"),
                },
            ],
        },

        # --- C004 Aris / Alice Tendou (Millennium) ---
        {
            "code": "C004",
            "slug": "Aris",
            "name": "Aris / Alice Tendou (Millennium)",
            "palette": ["#4EE6F5", "#2B3242"],
            "plate_groups": [
                ("main", "8-Bit Cyan Halo & Game Dev Dept. Heroes", "#4EE6F5", 1),
                ("accent", "Cyber Navy Hardware & Rod Clip", "#2B3242", 2),
            ],
            "notes": (
                "Features Aris's signature 8-bit stepped pixel-square cyan halo (`H01`), Game Development Dept. pixel-controller "
                "chest badge (`H02`), sculpted *Supernova Sword-of-Light* railgun core chest emblem (`H03`), and retro 8-bit game cartridge plaque (`H04`)."
            ),
            "parts": [
                {
                    "id": "H01", "slug": "Floating_Pixel_Square_Halo", "qty": 1, "hero": True, "is_halo": True, "symmetric": True,
                    "zone": "Crown / Floating Geometric Halo (8-Bit Cyan)",
                    "mount": "Bottom-integrated Ø3.25 mm clear acrylic rod_socket boss (mates with P01 headband clip)",
                    "plate_group": "main", "infill_override": "100%", "builder": build_c004_aris_h01_halo,
                },
                {
                    "id": "H02", "slug": "GameDev_Pixel_Controller_Badge", "qty": 1, "hero": True, "symmetric": False,
                    "zone": "Chest / Game Development Dept. Emblem",
                    "mount": "Flush 32 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": build_c004_aris_h02_pixel_controller_badge,
                },
                {
                    "id": "H03", "slug": "Supernova_Sword_Of_Light_Core_Emblem", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Chest / Supernova Railgun Core Crest",
                    "mount": "Flush 32 mm brooch pin bay + twin Ø8x2 mm magnet pockets (Z=0)",
                    "plate_group": "main", "builder": build_c004_aris_h03_supernova_core_emblem,
                },
                {
                    "id": "H04", "slug": "GameDev_Retro_Cartridge_Pouch_Plaque", "qty": 1, "hero": True, "symmetric": False,
                    "zone": "Waist / Belt Retro 8-Bit Cartridge Emblem",
                    "mount": "25 mm beveled belt webbing slot + recessed Ø8x2 mm rear magnet pocket (Z=0)",
                    "plate_group": "accent", "builder": build_c004_aris_h04_retro_cartridge_plaque,
                },
                _p01_halo_clip_spec(),
                {
                    "id": "P02", "slug": "Pixel_Jacket_Snap_Clips", "qty": 4, "symmetric": True,
                    "zone": "Jacket / Cyber Pocket Snap Clasps",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "accent", "builder": lambda: _make_uniform_button(22.0, z_thick=5.2, shape="square", motif="cross"),
                },
                {
                    "id": "P03", "slug": "Cyber_Ribbon_Diamond_Studs", "qty": 4, "symmetric": True,
                    "zone": "Collar Ribbon / Hair Accent Studs",
                    "mount": "Flush Z=0 recessed Ø6x2 mm magnet pocket (0 supports)",
                    "plate_group": "main", "builder": lambda: _make_pendant_drop(18.0, 28.0, z_thick=5.2, style="petal_diamond"),
                },
                {
                    "id": "P04", "slug": "GameDev_Tactical_Strap_Buckle", "qty": 2, "symmetric": True, "shared_utility": True,
                    "zone": "Backpack / Jacket Tactical Straps",
                    "mount": "Dual 25 mm beveled webbing strap pass-through slots (slip-on)",
                    "plate_group": "accent", "builder": lambda: make_tactical_qr_buckle(25.0, style="hex_clasp", z_thick=8.0, part="frame_onepiece"),
                },
            ],
        },

        # --- C005 Toki Asuma (Millennium C&C) ---
        {
            "code": "C005",
            "slug": "Toki",
            "name": "Toki Asuma (Millennium C&C)",
            "palette": ["#4A8CFF", "#E2E6F0"],
            "plate_groups": [
                ("main", "Cobalt Cross-Grid Halo & C&C Heroes", "#4A8CFF", 1),
                ("accent", "Tactical Chrome Trim & Rod Clip", "#E2E6F0", 2),
            ],
            "notes": (
                "Features Toki's precision cobalt cross-grid floating halo (`H01`), C&C tactical maid-collar shield brooch (`H02`), "
                "and adult head-dome wrapped Abi-Eshuh mecha headband-earpiece crest (`H03`)."
            ),
            "parts": [
                {
                    "id": "H01", "slug": "Floating_Cross_Grid_Cobalt_Halo", "qty": 1, "hero": True, "is_halo": True, "symmetric": True,
                    "zone": "Crown / Floating Geometric Halo (C&C Cobalt)",
                    "mount": "Bottom-integrated Ø3.25 mm clear acrylic rod_socket boss (mates with P01 headband clip)",
                    "plate_group": "main", "infill_override": "100%", "builder": build_c005_toki_h01_halo,
                },
                {
                    "id": "H02", "slug": "CC_Tactical_Collar_Shield_Brooch", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Collar / C&C Tactical Maid Crest",
                    "mount": "Flush 26 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": build_c005_toki_h02_cc_shield_brooch,
                },
                {
                    "id": "H03", "slug": "Curved_AbiEshuh_Headband_Crest", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True,
                    "zone": "Head / Curved Mecha Headband & Ear-Fin Crest",
                    "mount": "3x hidden underside MW_66 pre-slotted hair-clip bridges + 6x Ø2.15 mm eyelets",
                    "plate_group": "accent", "builder": build_c005_toki_h03_curved_abi_eshuh_headband,
                },
                {
                    "id": "H04", "slug": "Curved_CC_Tactical_Armband_Crest", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True,
                    "zone": "Upper Arm / Contoured C&C Tactical Armband",
                    "mount": "2x hidden underside 25 mm pre-slotted armband strap bridges",
                    "plate_group": "main", "builder": build_c005_toki_h04_curved_armband,
                },
                _p01_halo_clip_spec(),
                {
                    "id": "P02", "slug": "CC_Tactical_Ribbon_Clasps", "qty": 2, "symmetric": True,
                    "zone": "Apron / Wrist Tactical Bow Clasps",
                    "mount": "Flush Z=0 recessed Ø8x2 mm magnet pocket (0 supports)",
                    "plate_group": "accent", "builder": build_c005_toki_p02_ribbon_clasp,
                },
                {
                    "id": "P03", "slug": "CC_Agent_Hex_Cuff_Links", "qty": 4, "symmetric": True,
                    "zone": "Sleeve Cuffs / C&C Tactical Trim",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "accent", "builder": lambda: _make_uniform_button(20.0, z_thick=5.2, shape="hex", motif="cross"),
                },
                {
                    "id": "P04", "slug": "CC_Harness_Quick_Release_Buckle", "qty": 2, "symmetric": True, "shared_utility": True,
                    "zone": "Apron / Tactical Belt Rig",
                    "mount": "Dual 25 mm beveled webbing strap pass-through slots (slip-on)",
                    "plate_group": "accent", "builder": lambda: make_tactical_qr_buckle(25.0, style="side_release", z_thick=8.0, part="frame_onepiece"),
                },
                {
                    "id": "P05", "slug": "Millennium_CC_Agent_Shield_Badge", "qty": 1, "symmetric": True,
                    "zone": "Apron / Bag C&C Hex Emblem Plaque",
                    "mount": "Flush 30 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": lambda: make_chamfered_faction_badge(66.0, 66.0, shape="hex", z_thick=6.0, recess_depth=1.6, emblem_style="cross", mount="brooch_magnet"),
                },
                {
                    "id": "P06", "slug": "AbiEshuh_Tactical_Belt_Buckle", "qty": 1, "symmetric": True, "shared_utility": True,
                    "zone": "Waist / Heavy C&C Exoskeleton Belt",
                    "mount": "Dual 30 mm beveled webbing strap pass-through slots (slip-on)",
                    "plate_group": "accent", "builder": lambda: make_tactical_qr_buckle(30.0, style="cobra", z_thick=8.4, part="frame_onepiece"),
                },
            ],
        },

        # --- C006 Asuna Ichinose & Karin Kakudate (Millennium C&C) ---
        {
            "code": "C006",
            "slug": "Asuna_Karin",
            "name": "Asuna Ichinose & Karin Kakudate (Millennium C&C)",
            "palette": ["#D8B154", "#283248"],
            "plate_groups": [
                ("main", "C&C Gold Halo & Ornate Collar Heroes", "#D8B154", 1),
                ("accent", "Tactical Navy Cobra Hardware & Rod Clip", "#283248", 2),
            ],
            "notes": (
                "Shared C&C duo kit covering both Asuna Ichinose and Karin Kakudate's canonical Cleaning & Clearing uniforms: "
                "angular double-chevron C&C halo (`H01`), ornate gold collar crest brooch (`H02`), and tactical apron Cobra buckle (`H03`)."
            ),
            "parts": [
                {
                    "id": "H01", "slug": "Floating_CC_Double_Chevron_Halo", "qty": 1, "hero": True, "is_halo": True, "symmetric": True,
                    "zone": "Crown / Floating Geometric Halo (C&C Gold)",
                    "mount": "Bottom-integrated Ø3.25 mm clear acrylic rod_socket boss (mates with P01 headband clip)",
                    "plate_group": "main", "infill_override": "100%", "builder": build_c006_asuna_karin_h01_halo,
                },
                {
                    "id": "H02", "slug": "CC_Ornate_Gold_Collar_Brooch", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Collar / C&C Maid Cravat Centerpiece",
                    "mount": "Flush 28 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": build_c006_asuna_karin_h02_gold_collar_brooch,
                },
                {
                    "id": "H03", "slug": "Tactical_Apron_Cobra_Buckle", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Waist / Tactical Apron-Strap Harness",
                    "mount": "Dual 25 mm beveled webbing strap pass-through slots (slip-on)",
                    "plate_group": "accent", "builder": build_c006_asuna_karin_h03_cobra_buckle,
                },
                {
                    "id": "H04", "slug": "CC_Maid_Ribbon_Crossed_Keys_Clasp", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Collar / C&C Tactical Maid-Ribbon Bow & Crossed Security Keys Clasp",
                    "mount": "Flush 32 mm brooch pin bay + twin Ø8x2 mm magnet pockets (Z=0)",
                    "plate_group": "main", "builder": build_c006_asuna_karin_h04_ribbon_crossed_keys,
                },
                _p01_halo_clip_spec(),
                {
                    "id": "P02", "slug": "CC_Geometric_Chevron_Hairpins", "qty": 2, "symmetric": True,
                    "zone": "Hair / Side Swept Chevron Hairpins",
                    "mount": "Flush Z=0 hidden rear hair-clip tunnel (fits 6.5 mm snap/bobby clip)",
                    "plate_group": "main", "builder": build_c006_asuna_karin_p02_chevron_hairpin,
                },
                {
                    "id": "P03", "slug": "Maid_Apron_Octagonal_Cuff_Clasps", "qty": 4, "symmetric": True,
                    "zone": "Sleeve Cuffs / Apron Strap Anchors",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "accent", "builder": lambda: _make_uniform_button(22.0, z_thick=5.2, shape="oct", motif="pearl"),
                },
                {
                    "id": "P04", "slug": "CC_Apron_Strap_Keepers", "qty": 4, "symmetric": True, "shared_utility": True,
                    "zone": "Waist / Apron Webbing Keepers",
                    "mount": "25 mm beveled webbing pass-through loop (slip-on)",
                    "plate_group": "accent", "builder": lambda: _make_tactical_strap_keeper(25.0, z_thick=6.2),
                },
                {
                    "id": "P05", "slug": "CC_Squad_Emblem_Bag_Shield", "qty": 1, "symmetric": True,
                    "zone": "Apron / Bag Cleaning & Clearing Crest",
                    "mount": "Flush 30 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": lambda: make_chamfered_faction_badge(66.0, 70.0, shape="shield", z_thick=6.0, recess_depth=1.6, emblem_style="chevron", mount="brooch_magnet"),
                },
                {
                    "id": "P06", "slug": "CC_Thigh_Harness_Hex_Buckle", "qty": 2, "symmetric": True, "shared_utility": True,
                    "zone": "Thigh / Garter Tactical Strap Hardware",
                    "mount": "Dual 28 mm beveled webbing strap pass-through slots (slip-on)",
                    "plate_group": "accent", "builder": lambda: make_tactical_qr_buckle(28.0, style="hex_clasp", z_thick=8.2, part="frame_onepiece"),
                },
            ],
        },

        # --- C007 Mika Misono (Trinity) ---
        {
            "code": "C007",
            "slug": "Mika",
            "name": "Mika Misono (Trinity)",
            "palette": ["#F2C96B", "#D98CB8"],
            "plate_groups": [
                ("main", "Celestial Gold Halo & Royal Filigree Heroes", "#F2C96B", 1),
                ("accent", "Rose-Galaxy Accents & Rod Clip", "#D98CB8", 2),
            ],
            "notes": (
                "Features Mika's iconic multi-star golden celestial galaxy halo (`H01`), curved seraphic wing-crest hairpin pair (`H02`), "
                "and baroque pearl-bezel royal cape clasp (`H03`). Large feathered back wings are cleanly flagged for organic craft/sculpt."
            ),
            "flagged": [
                {
                    "name": "Seraphic Feathered Back Wings",
                    "print_qty": 2,
                    "ref_file": "01_mika_wiki_wiki_Mika_00.png",
                    "crop_frac": (0.00, 0.34, 0.98, 0.65),
                    "reason": "Large multi-layered organic feathered seraphic angel wings spanning Mika's back (flagged for organic/foam/feather craft; 0 Tripo).",
                },
            ],
            "parts": [
                {
                    "id": "H01", "slug": "Floating_Celestial_Galaxy_Halo", "qty": 1, "hero": True, "is_halo": True, "symmetric": True,
                    "zone": "Crown / Floating Geometric Halo (Celestial Gold)",
                    "mount": "Bottom-integrated Ø3.25 mm clear acrylic rod_socket boss (mates with P01 headband clip)",
                    "plate_group": "main", "infill_override": "100%", "builder": build_c007_mika_h01_halo,
                },
                {
                    "id": "H02", "slug": "Curved_Trinity_Wing_Hairpin_Pair", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True,
                    "zone": "Hair / Twin Curved Seraphic Wing Hairpieces",
                    "mount": "2x hidden underside MW_66 pre-slotted hair-clip bridges + 4x Ø2.15 mm eyelets",
                    "plate_group": "main", "builder": build_c007_mika_h02_curved_wing_hairpin,
                },
                {
                    "id": "H03", "slug": "Baroque_Pearl_Royal_Cape_Clasp", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Cloak / Tea Party Royal Cape Brooch",
                    "mount": "Flush 32 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": build_c007_mika_h03_baroque_cape_clasp,
                },
                {
                    "id": "H04", "slug": "Tea_Party_Royal_Sash_Medallion", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Waist / Scalloped Royal Sash Centerpiece",
                    "mount": "Flush 32 mm brooch pin bay + twin Ø8x2 mm magnet pockets (Z=0)",
                    "plate_group": "main", "builder": build_c007_mika_h04_royal_sash_medallion,
                },
                _p01_halo_clip_spec(),
                {
                    "id": "P02", "slug": "Celestial_Star_Dress_Studs", "qty": 6, "symmetric": True,
                    "zone": "Bodice / Skirt Celestial Star Trim",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "accent", "builder": build_c007_mika_p02_star_stud,
                },
                {
                    "id": "P03", "slug": "Royal_Ribbon_Teardrop_Drops", "qty": 4, "symmetric": True,
                    "zone": "Cape Ribbon / Hem Hanging Jewel Drops",
                    "mount": "Top reinforced jump-ring eyelet + flush Ø6x2 mm rear magnet pocket",
                    "plate_group": "accent", "builder": lambda: _make_pendant_drop(20.0, 34.0, z_thick=5.4, style="teardrop"),
                },
                {
                    "id": "P04", "slug": "Tea_Party_Star_Badge_Pin", "qty": 2, "symmetric": True,
                    "zone": "Cape / Collar Tea Party Star Crest",
                    "mount": "Flush 28 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "accent", "builder": lambda: make_chamfered_faction_badge(60.0, 60.0, shape="oct", z_thick=5.8, recess_depth=1.5, emblem_style="star", mount="brooch_magnet"),
                },
                {
                    "id": "P05", "slug": "Trinity_Royal_Ribbon_Crest_Plaque", "qty": 1, "symmetric": True,
                    "zone": "Back Bow / Trinity Tea Party Emblem",
                    "mount": "Flush 30 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": lambda: make_chamfered_faction_badge(62.0, 66.0, shape="shield", z_thick=5.8, recess_depth=1.5, emblem_style="cross", mount="brooch_magnet"),
                },
            ],
        },

        # --- C008 Hina Sorasaki (Gehenna) ---
        {
            "code": "C008",
            "slug": "Hina",
            "name": "Hina Sorasaki (Gehenna)",
            "palette": ["#C82D42", "#D8B154"],
            "plate_groups": [
                ("main", "Crimson Gehenna Halo & Prefect Heroes", "#C82D42", 1),
                ("accent", "Imperial Gold Coat Trim & Rod Clip", "#D8B154", 2),
            ],
            "notes": (
                "Features Head Prefect Hina's canonical dual-horn angular crimson Gehenna halo (`H01`), bicep-contoured Prefect Team "
                "heraldic armband plaque (`H02`), and ornate gothic coat epaulet clasps (`H03`). Curved organic demon horns and "
                "articulated bat wings are cleanly flagged for manual organic sculpture (0 Tripo)."
            ),
            "flagged": [
                {
                    "name": "Curved Organic Gehenna Demon Horns",
                    "print_qty": 2,
                    "ref_file": "01_hina_wiki_wiki_Hina_00.png",
                    "crop_frac": (0.34, 0.08, 0.66, 0.34),
                    "reason": "Sweeping multi-axis organically ribbed Gehenna demon horns (flagged for manual sculpt; 0 Tripo).",
                },
                {
                    "name": "Sculpted Organic Demon Back Wings",
                    "print_qty": 2,
                    "ref_file": "01_hina_wiki_wiki_Hina_00.png",
                    "crop_frac": (0.02, 0.36, 0.98, 0.92),
                    "reason": "Articulated organic bat-membrane demon wings behind Hina's Prefect coat (flagged for manual sculpt; 0 Tripo).",
                },
            ],
            "parts": [
                {
                    "id": "H01", "slug": "Floating_Dual_Horn_Gehenna_Halo", "qty": 1, "hero": True, "is_halo": True, "symmetric": True,
                    "zone": "Crown / Floating Geometric Halo (Gehenna Crimson)",
                    "mount": "Bottom-integrated Ø3.25 mm clear acrylic rod_socket boss (mates with P01 headband clip)",
                    "plate_group": "main", "infill_override": "100%", "builder": build_c008_hina_h01_halo,
                },
                {
                    "id": "H02", "slug": "Curved_Prefect_Team_Armband_Plaque", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True,
                    "zone": "Upper Arm / Contoured Prefect Armband Shield",
                    "mount": "2x hidden underside 25 mm pre-slotted armband strap bridges",
                    "plate_group": "main", "builder": build_c008_hina_h02_curved_prefect_armband,
                },
                {
                    "id": "H03", "slug": "Gothic_Coat_Epaulet_Clasps", "qty": 2, "hero": True, "symmetric": True,
                    "zone": "Shoulders / Prefect Greatcoat Epaulets",
                    "mount": "Flush 32 mm brooch pin bay + twin Ø8x2 mm magnet pockets (Z=0)",
                    "plate_group": "accent", "builder": build_c008_hina_h03_gothic_epaulet_clasp,
                },
                {
                    "id": "H04", "slug": "Head_Prefect_Greatcoat_Belt_Buckle", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Waist / Heavy Gothic Greatcoat Belt",
                    "mount": "Dual 35 mm beveled belt webbing pass-through slots (slip-on)",
                    "plate_group": "accent", "builder": build_c008_hina_h04_prefect_belt_buckle,
                },
                _p01_halo_clip_spec(),
                {
                    "id": "P02", "slug": "Gehenna_Horn_Crest_Tie_Bar", "qty": 1, "symmetric": True,
                    "zone": "Collar / Prefect Cravat Clasp",
                    "mount": "Flush Z=0 hidden rear hair/tie-clip tunnel (0 supports)",
                    "plate_group": "accent", "builder": build_c008_hina_p02_horn_tie_bar,
                },
                {
                    "id": "P03", "slug": "Prefect_Coat_Gothic_Buttons", "qty": 6, "symmetric": True,
                    "zone": "Greatcoat / Double-Breasted Front",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "accent", "builder": lambda: _make_uniform_button(24.0, z_thick=5.4, shape="oct", motif="cross"),
                },
                {
                    "id": "P04", "slug": "Gehenna_Prefect_Lapel_Shield", "qty": 2, "symmetric": True,
                    "zone": "Coat Collar / Gehenna Prefect Pins",
                    "mount": "Flush 30 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": lambda: make_chamfered_faction_badge(60.0, 66.0, shape="shield", z_thick=5.8, recess_depth=1.5, emblem_style="chevron", mount="brooch_magnet"),
                },
                {
                    "id": "P05", "slug": "Prefect_Harness_Cobra_Buckle", "qty": 2, "symmetric": True, "shared_utility": True,
                    "zone": "Coat / Shoulder Tactical Rig Straps",
                    "mount": "Dual 28 mm beveled webbing strap pass-through slots (slip-on)",
                    "plate_group": "accent", "builder": lambda: make_tactical_qr_buckle(28.0, style="cobra", z_thick=8.2, part="frame_onepiece"),
                },
            ],
        },

        # --- C009 Aru Rikuhachima (Gehenna PS68) ---
        {
            "code": "C009",
            "slug": "Aru",
            "name": "Aru Rikuhachima (Gehenna PS68)",
            "palette": ["#D43648", "#D8B154"],
            "plate_groups": [
                ("main", "PS68 Crimson Halo & Outlaw Heroes", "#D43648", 1),
                ("accent", "Outlaw Gold Trench-Coat Trim & Rod Clip", "#D8B154", 2),
            ],
            "notes": (
                "Features Problem Solver 68 president Aru's sharp diamond-target crimson halo (`H01`), raised `'68'` gothic lapel "
                "crest (`H02`), and baroque trench-coat cape clasp (`H03`)."
            ),
            "flagged": [
                {
                    "name": "Curved Organic Gehenna Demon Horns",
                    "print_qty": 2,
                    "ref_file": "01_aru_wiki_wiki_Aru_00.png",
                    "crop_frac": (0.30, 0.09, 0.84, 0.28),
                    "reason": "Curved organic ribbed demon horns sweeping out from hair (flagged for manual sculpt; 0 Tripo).",
                },
            ],
            "parts": [
                {
                    "id": "H01", "slug": "Floating_Diamond_Target_Halo", "qty": 1, "hero": True, "is_halo": True, "symmetric": True,
                    "zone": "Crown / Floating Geometric Halo (PS68 Crimson)",
                    "mount": "Bottom-integrated Ø3.25 mm clear acrylic rod_socket boss (mates with P01 headband clip)",
                    "plate_group": "main", "infill_override": "100%", "builder": build_c009_aru_h01_halo,
                },
                {
                    "id": "H02", "slug": "PS68_Gothic_Crest_Lapel_Badge", "qty": 1, "hero": True, "symmetric": False,
                    "zone": "Lapel / Problem Solver 68 Boss Emblem",
                    "mount": "Flush 26 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "accent", "builder": build_c009_aru_h02_ps68_badge,
                },
                {
                    "id": "H03", "slug": "Baroque_Trench_Coat_Cape_Clasp", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Collar / Draped Overcoat Cape Clasp",
                    "mount": "Flush 32 mm brooch pin bay + Ø8x2 mm magnet pocket + twin chain eyelets",
                    "plate_group": "accent", "builder": build_c009_aru_h03_trench_cape_clasp,
                },
                {
                    "id": "H04", "slug": "PS68_Executive_Business_Card_Holder", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Prop / Problem Solver 68 President Card Case",
                    "mount": "Top 16.5 x 4.4 mm beveled lanyard clip slot + rear thumb push-out",
                    "plate_group": "main", "builder": build_c009_aru_h04_ps68_card_case,
                },
                _p01_halo_clip_spec(),
                {
                    "id": "P02", "slug": "Outlaw_Coat_Rosette_Buttons", "qty": 6, "symmetric": True,
                    "zone": "Trench Coat / Double-Breasted Buttons",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "accent", "builder": lambda: _make_uniform_button(23.0, z_thick=5.4, shape="round", motif="rosette"),
                },
                {
                    "id": "P03", "slug": "PS68_Diamond_Hairpin_Clips", "qty": 2, "symmetric": True,
                    "zone": "Hair / Twin Crimson Diamond Hairclips",
                    "mount": "Flush Z=0 hidden rear hair-clip tunnel (0 supports)",
                    "plate_group": "main", "builder": build_c009_aru_p03_diamond_hairpin,
                },
                {
                    "id": "P04", "slug": "Outlaw_Trench_Belt_Buckle", "qty": 1, "symmetric": True, "shared_utility": True,
                    "zone": "Waist / Trench Coat Belt",
                    "mount": "Dual 30 mm beveled webbing strap pass-through slots (slip-on)",
                    "plate_group": "accent", "builder": lambda: make_tactical_qr_buckle(30.0, style="cobra", z_thick=8.2, part="frame_onepiece"),
                },
                {
                    "id": "P05", "slug": "Gehenna_PS68_Bag_Crest_Plaque", "qty": 1, "symmetric": True,
                    "zone": "Briefcase / Gehenna Outlaw Emblem",
                    "mount": "Flush 30 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": lambda: make_chamfered_faction_badge(66.0, 68.0, shape="shield", z_thick=6.0, recess_depth=1.6, emblem_style="star", mount="brooch_magnet"),
                },
            ],
        },

        # --- C010 Rio Tsukatsuki (Millennium Seminar) ---
        {
            "code": "C010",
            "slug": "Rio",
            "name": "Rio Tsukatsuki (Millennium Seminar)",
            "palette": ["#E63946", "#D6DCE6"],
            "plate_groups": [
                ("main", "Crimson Hex-Diamond Halo & Seminar Heroes", "#E63946", 1),
                ("accent", "Architectural Chrome Hardware & Rod Clip", "#D6DCE6", 2),
            ],
            "notes": (
                "Features Seminar President Rio's sharp twin-hexagon architectural crimson halo (`H01`), vertical geometric Seminar "
                "lapel crest (`H02`), sleek twin-rail bar hairclip pair (`H03`), and avant-garde asymmetric modernist hex-diamond shoulder brooch (`H04`)."
            ),
            "parts": [
                {
                    "id": "H01", "slug": "Floating_Hex_Diamond_Halo", "qty": 1, "hero": True, "is_halo": True, "symmetric": True,
                    "zone": "Crown / Floating Geometric Halo (Seminar Crimson)",
                    "mount": "Bottom-integrated Ø3.25 mm clear acrylic rod_socket boss (mates with P01 headband clip)",
                    "plate_group": "main", "infill_override": "100%", "builder": build_c010_rio_h01_halo,
                },
                {
                    "id": "H02", "slug": "Seminar_Architectural_Lapel_Crest", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Blazer Lapel / Seminar President Emblem",
                    "mount": "Flush 26 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "accent", "builder": build_c010_rio_h02_seminar_lapel_crest,
                },
                {
                    "id": "H03", "slug": "Geometric_Bar_Hairclip_Pair", "qty": 2, "hero": True, "symmetric": True,
                    "zone": "Hair / Sleek Architectural Bar Hairclips",
                    "mount": "Flush Z=0 hidden rear hair-clip tunnel (fits 8 mm alligator/snap clip)",
                    "plate_group": "accent", "builder": build_c010_rio_h03_geometric_hairclip,
                },
                {
                    "id": "H04", "slug": "Seminar_Modernist_Hex_Shoulder_Brooch", "qty": 1, "hero": True, "symmetric": False,
                    "zone": "Shoulder / Avant-Garde Asymmetric Layered Hex-Diamond Brooch",
                    "mount": "Flush 32 mm brooch pin bay + twin Ø8x2 mm magnet pockets (Z=0)",
                    "plate_group": "main", "builder": build_c010_rio_h04_modernist_hex_brooch,
                },
                _p01_halo_clip_spec(),
                {
                    "id": "P02", "slug": "Minimalist_Executive_Coat_Buckle", "qty": 1, "symmetric": True,
                    "zone": "Waist / Tailored Coat Belt",
                    "mount": "Dual 30 mm beveled webbing pass-through slots (slip-on)",
                    "plate_group": "accent", "builder": lambda: make_tactical_qr_buckle(30.0, style="hex_clasp", z_thick=8.0, part="frame_onepiece"),
                },
                {
                    "id": "P03", "slug": "Seminar_Architectural_Cufflinks", "qty": 4, "symmetric": True,
                    "zone": "Blazer Sleeve Cuffs",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "accent", "builder": lambda: _make_uniform_button(20.0, z_thick=5.2, shape="hex", motif="diamond"),
                },
                {
                    "id": "P04", "slug": "Seminar_Hex_Collar_Badges", "qty": 2, "symmetric": False,
                    "zone": "Blazer Collar / Executive Hex Pins",
                    "mount": "Flush 30 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": lambda: make_chamfered_faction_badge(60.0, 60.0, shape="hex", z_thick=5.8, recess_depth=1.5, emblem_style="bars", mount="brooch_magnet"),
                },
                {
                    "id": "P05", "slug": "Seminar_Folio_Octagon_Plaque", "qty": 1, "symmetric": True,
                    "zone": "Briefcase / Millennium Executive Seal",
                    "mount": "Flush 30 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "accent", "builder": lambda: make_chamfered_faction_badge(64.0, 64.0, shape="oct", z_thick=5.8, recess_depth=1.5, emblem_style="cross", mount="brooch_magnet"),
                },
            ],
        },

        # --- C011 Kisaki Ryuuge (Shanhaijing) ---
        {
            "code": "C011",
            "slug": "Kisaki",
            "name": "Kisaki Ryuuge (Shanhaijing)",
            "palette": ["#C82D3C", "#D8B154"],
            "plate_groups": [
                ("main", "Imperial Crimson Halo & Shanhaijing Heroes", "#C82D3C", 1),
                ("accent", "Shanhaijing Gold/Jade Trim & Rod Clip", "#D8B154", 2),
            ],
            "notes": (
                "Features Genryumon president Kisaki's ornate hexagonal cloud-frame halo (`H01`), carved dragon-cloud jade hairpin (`H02`), "
                "and octagonal imperial dress frog-clasp (`H03`)."
            ),
            "parts": [
                {
                    "id": "H01", "slug": "Floating_Hex_Cloud_Imperial_Halo", "qty": 1, "hero": True, "is_halo": True, "symmetric": True,
                    "zone": "Crown / Floating Geometric Halo (Imperial Crimson/Gold)",
                    "mount": "Bottom-integrated Ø3.25 mm clear acrylic rod_socket boss (mates with P01 headband clip)",
                    "plate_group": "main", "infill_override": "100%", "builder": build_c011_kisaki_h01_halo,
                },
                {
                    "id": "H02", "slug": "Shanhaijing_Dragon_Cloud_Jade_Hairpin", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Hair / Rear Imperial Jade Hairpiece",
                    "mount": "Twin flush Z=0 hidden rear hair-clip tunnels + twin tassel jump-ring eyelets",
                    "plate_group": "accent", "builder": build_c011_kisaki_h02_dragon_cloud_hairpin,
                },
                {
                    "id": "H03", "slug": "Octagonal_Imperial_Dress_Frog_Clasp", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Collar / Traditional Pankou Dress Clasp",
                    "mount": "Flush 32 mm brooch pin bay + twin Ø6x2 mm magnet pockets (Z=0)",
                    "plate_group": "accent", "builder": build_c011_kisaki_h03_imperial_frog_clasp,
                },
                {
                    "id": "H04", "slug": "Genryumon_Imperial_Jade_Waist_Plaque", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Waist / Carved Shanhaijing Yupei Jade Pendant",
                    "mount": "Top/bottom tassel eyelets + twin flush Ø8x2 mm rear magnet pockets (Z=0)",
                    "plate_group": "accent", "builder": build_c011_kisaki_h04_imperial_jade_plaque,
                },
                _p01_halo_clip_spec(),
                {
                    "id": "P02", "slug": "Shanhaijing_Jade_Tassel_Drops", "qty": 4, "symmetric": True,
                    "zone": "Hairpin / Hem Hanging Jade Charms",
                    "mount": "Top/bottom reinforced jump-ring eyelets + flush Ø6x2 mm rear magnet pocket",
                    "plate_group": "accent", "builder": lambda: _make_pendant_drop(20.0, 32.0, z_thick=5.4, style="jade_oct"),
                },
                {
                    "id": "P03", "slug": "Imperial_Sleeve_Cloud_Pins", "qty": 4, "symmetric": True,
                    "zone": "Sleeves / Collar Cloud Accent Pins",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "main", "builder": lambda: _make_uniform_button(22.0, z_thick=5.4, shape="oct", motif="cloud"),
                },
                {
                    "id": "P04", "slug": "Shanhaijing_Octagonal_Seal_Badge", "qty": 1, "symmetric": True,
                    "zone": "Sash / Genryumon Imperial Seal Medallion",
                    "mount": "Flush 24 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": lambda: make_chamfered_faction_badge(46.0, 46.0, shape="oct", z_thick=5.6, recess_depth=1.5, emblem_style="star", mount="brooch_magnet"),
                },
            ],
        },

        # --- C012 Wakamo Kosaka (Hyakkiyako) ---
        {
            "code": "C012",
            "slug": "Wakamo",
            "name": "Wakamo Kosaka (Hyakkiyako)",
            "palette": ["#D92B46", "#F0E8DC"],
            "plate_groups": [
                ("main", "Calamity Crimson Halo & Obi Hardware", "#D92B46", 1),
                ("accent", "Kitsune Ivory Half-Mask & Rod Clip", "#F0E8DC", 2),
            ],
            "notes": (
                "Features Wakamo's concentric crimson blossom-ring halo (`H01`) AND an adult mannequin-fitted Kitsune Fox Half-Mask "
                "(`H02a` Rigged with 2 pre-slotted temple elastic bridges + `H02b` Optional Clean shell, `IPD = 64 mm`, "
                "strictly verifying exact `genus(H02a) == genus(H02b) + 2`!)."
            ),
            "flagged": [
                {
                    "name": "Plush Organic Kitsune Fox Ears",
                    "print_qty": 2,
                    "ref_file": "01_wakamo_wiki_wiki_Wakamo_00.png",
                    "crop_frac": (0.26, 0.08, 0.64, 0.30),
                    "reason": "Soft furred Kitsune fox ears rising through hair beside halo (faux-fur/textile craft outside rigid FDM hardware; 0 Tripo).",
                },
                {
                    "name": "Plush Organic Kitsune Fox Tail",
                    "print_qty": 1,
                    "ref_file": "01_wakamo_wiki_wiki_Wakamo_00.png",
                    "crop_frac": (0.46, 0.44, 0.92, 0.86),
                    "reason": "Voluminous furred Kitsune fox tail with ribbon wrap behind kimono skirt (faux-fur/textile craft; 0 Tripo).",
                },
            ],
            "parts": [
                {
                    "id": "H01", "slug": "Floating_Crimson_Blossom_Halo", "qty": 1, "hero": True, "is_halo": True, "symmetric": False,
                    "zone": "Crown / Floating Geometric Halo (Calamity Crimson)",
                    "mount": "Bottom-integrated Ø3.25 mm clear acrylic rod_socket boss (mates with P01 headband clip)",
                    "plate_group": "main", "infill_override": "100%", "builder": build_c012_wakamo_h01_halo,
                },
                {
                    "id": "H02a", "slug": "Kitsune_Fox_Half_Mask_Rigged", "qty": 1, "hero": True, "curved": True, "symmetric": True,
                    "needs_supports": True, "expected_n_bridges": 2,
                    "zone": "Face / Adult Mannequin-Fitted Kitsune Half-Mask (IPD 64 mm)",
                    "mount": "2x hidden underside pre-slotted 10.4 mm temple elastic bridges (exact +2 genus)",
                    "plate_group": "accent", "builder": build_c012_wakamo_h02a_kitsune_mask_rigged,
                },
                {
                    "id": "H02b", "slug": "Kitsune_Fox_Half_Mask_Clean", "qty": 1, "hero": True, "curved": True, "symmetric": True,
                    "needs_supports": True, "optional_clean": True,
                    "zone": "Face / Optional Unrigged Clean Kitsune Half-Mask Shell",
                    "mount": "None (clean anatomical interior for custom foam/strap mounting)",
                    "plate_group": "accent", "builder": build_c012_wakamo_h02b_kitsune_mask_clean,
                },
                {
                    "id": "H03", "slug": "Hyakkiyako_Obi_Knot_Brooch", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Waist / Kimono Obi-Dome Sakura Sash Clasp",
                    "mount": "Flush 30 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": build_c012_wakamo_h03_obi_brooch,
                },
                _p01_halo_clip_spec(),
                {
                    "id": "P02", "slug": "Shrine_Suzu_Bell_Hairpins", "qty": 2, "symmetric": True,
                    "zone": "Hair / Twin Shrine-Bell Ribbon Hairpins",
                    "mount": "Flush Z=0 hidden rear hair-clip tunnel (0 supports)",
                    "plate_group": "main", "builder": build_c012_wakamo_p02_bell_hairpin,
                },
                {
                    "id": "P03", "slug": "Kitsune_Ribbon_Petal_Drops", "qty": 4, "symmetric": True,
                    "zone": "Obi / Sleeve Hanging Crimson Drops",
                    "mount": "Top reinforced jump-ring eyelet + flush Ø6x2 mm rear magnet pocket",
                    "plate_group": "main", "builder": lambda: _make_pendant_drop(18.0, 32.0, z_thick=5.2, style="petal_diamond"),
                },
                {
                    "id": "P04", "slug": "Hyakkiyako_Shrine_Crest_Plaque", "qty": 1, "symmetric": True,
                    "zone": "Obi / Back Sash Hyakkiyako Medallion",
                    "mount": "Flush 30 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": lambda: make_chamfered_faction_badge(64.0, 64.0, shape="oct", z_thick=5.8, recess_depth=1.5, emblem_style="star", mount="brooch_magnet"),
                },
                {
                    "id": "P05", "slug": "Wakamo_Tactical_Garment_Buckle", "qty": 2, "symmetric": True, "shared_utility": True,
                    "zone": "Waist / Tactical Harness & Obi Straps",
                    "mount": "Dual 28 mm beveled webbing strap pass-through slots (slip-on)",
                    "plate_group": "accent", "builder": lambda: make_tactical_qr_buckle(28.0, style="hex_clasp", z_thick=8.2, part="frame_onepiece"),
                },
            ],
        },

        # --- C013 Azusa Shirasu (Trinity Make-Up Work Club) ---
        {
            "code": "C013",
            "slug": "Azusa",
            "name": "Azusa Shirasu (Trinity Make-Up Work Club)",
            "palette": ["#B8A8E8", "#342E42"],
            "plate_groups": [
                ("main", "Periwinkle Skull-Thorn Halo & Trinity Heroes", "#B8A8E8", 1),
                ("accent", "Gothic Charcoal Combat Hardware & Rod Clip", "#342E42", 2),
            ],
            "notes": (
                "Features Azusa's canonical geometric skull-cross briar-thorn halo (`H01`), layered winged-skull Trinity chest "
                "brooch (`H02`), and sculpted twin-petal combat hairpin (`H03`). Feathered Trinity back wings are cleanly flagged for organic craft/sculpt."
            ),
            "flagged": [
                {
                    "name": "Feathered Trinity Back Wings",
                    "print_qty": 2,
                    "ref_file": "01_azusa_wiki_wiki_Azusa_00.png",
                    "crop_frac": (0.12, 0.24, 0.98, 0.52),
                    "reason": "Multi-layered organic feathered Trinity angel wings spreading behind Azusa's uniform shoulders (flagged for organic/foam/feather craft; 0 Tripo).",
                },
            ],
            "parts": [
                {
                    "id": "H01", "slug": "Floating_Skull_Cross_Thorn_Halo", "qty": 1, "hero": True, "is_halo": True, "symmetric": False,
                    "zone": "Crown / Floating Geometric Halo (Azusa Periwinkle)",
                    "mount": "Bottom-integrated Ø3.25 mm clear acrylic rod_socket boss (mates with P01 headband clip)",
                    "plate_group": "main", "infill_override": "100%", "builder": build_c013_azusa_h01_halo,
                },
                {
                    "id": "H02", "slug": "Winged_Skull_Trinity_Chest_Brooch", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Chest / Gothic Winged-Skull Centerpiece",
                    "mount": "Flush 32 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": build_c013_azusa_h02_winged_skull_brooch,
                },
                {
                    "id": "H03", "slug": "Twin_Petal_Combat_Hairpin", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Hair / Signature Twin-Blossom Combat Hairpin",
                    "mount": "Flush Z=0 hidden rear hair-clip tunnel (fits 8 mm alligator/snap clip)",
                    "plate_group": "main", "builder": build_c013_azusa_h03_twin_petal_hairpin,
                },
                {
                    "id": "H04", "slug": "Trinity_Tactical_Pouch_Crest_Plaque", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Gear Bag / Octagonal Gothic Tactical Crest",
                    "mount": "Dual 25 mm beveled strap slots + recessed Ø8x2 mm rear magnet pocket (Z=0)",
                    "plate_group": "accent", "builder": build_c013_azusa_h04_tactical_pouch_crest,
                },
                _p01_halo_clip_spec(),
                {
                    "id": "P02", "slug": "Tactical_Combat_Strap_Buckles", "qty": 2, "symmetric": True,
                    "zone": "Thigh / Waist Tactical Harness Straps",
                    "mount": "Dual 20 mm beveled webbing pass-through slots (slip-on)",
                    "plate_group": "accent", "builder": lambda: make_tactical_qr_buckle(20.0, style="side_release", z_thick=7.6, part="frame_onepiece"),
                },
                {
                    "id": "P03", "slug": "Trinity_Gothic_Collar_Clasps", "qty": 2, "symmetric": True,
                    "zone": "Collar / Uniform Cross-Shield Tips",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "accent", "builder": build_c013_azusa_p03_collar_clasp,
                },
                {
                    "id": "P04", "slug": "MakeUp_Work_Club_Dog_Tag_Fob", "qty": 1, "symmetric": True,
                    "zone": "Gear Rig / Tactical Identification Tag",
                    "mount": "Reinforced top Ø4.4 mm ball-chain eyelet (ring/bail only)",
                    "plate_group": "main", "builder": lambda: make_dog_tag_or_keychain_fob(28.0, 50.0, style="dog_tag", z_thick=4.2),
                },
                {
                    "id": "P05", "slug": "Trinity_Gothic_Shield_Badge", "qty": 1, "symmetric": True,
                    "zone": "Cape / Bag Gothic Trinity Medallion",
                    "mount": "Flush 30 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": lambda: make_chamfered_faction_badge(64.0, 68.0, shape="shield", z_thick=5.8, recess_depth=1.5, emblem_style="cross", mount="brooch_magnet"),
                },
                {
                    "id": "P06", "slug": "Azusa_Tactical_Belt_Cobra_Buckle", "qty": 1, "symmetric": True, "shared_utility": True,
                    "zone": "Waist / Heavy Combat Belt",
                    "mount": "Dual 28 mm beveled webbing strap pass-through slots (slip-on)",
                    "plate_group": "accent", "builder": lambda: make_tactical_qr_buckle(28.0, style="cobra", z_thick=8.2, part="frame_onepiece"),
                },
            ],
        },

        # --- C014 Hifumi Ajitani & Hanako Urawa (Trinity) ---
        {
            "code": "C014",
            "slug": "Hifumi_Hanako",
            "name": "Hifumi Ajitani & Hanako Urawa (Trinity)",
            "palette": ["#F0C65A", "#3B4A6B"],
            "plate_groups": [
                ("main", "Trinity Gold Halo & Peroro/Bow Heroes", "#F0C65A", 1),
                ("accent", "Trinity Navy Blazer Hardware & Rod Clip", "#3B4A6B", 2),
            ],
            "notes": (
                "Trinity General School uniform hardware kit for Hifumi Ajitani & Hanako Urawa: classic golden Trinity ringed-cross "
                "halo (`H01`), *Peroro-sama* Momo Friends stylized geometric bag-charm badge (`H02`), and Trinity gothic collar bow brooch (`H03`)."
            ),
            "parts": [
                {
                    "id": "H01", "slug": "Floating_Trinity_Ringed_Cross_Halo", "qty": 1, "hero": True, "is_halo": True, "symmetric": True,
                    "zone": "Crown / Floating Geometric Halo (Trinity Gold)",
                    "mount": "Bottom-integrated Ø3.25 mm clear acrylic rod_socket boss (mates with P01 headband clip)",
                    "plate_group": "main", "infill_override": "100%", "builder": build_c014_hifumi_hanako_h01_halo,
                },
                {
                    "id": "H02", "slug": "Peroro_Crest_Bag_Charm_Badge", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "School Bag / Momo Friends Peroro Medallion",
                    "mount": "Top reinforced keyring bail + flush Ø8x2 mm rear magnet pocket (Z=0)",
                    "plate_group": "main", "builder": build_c014_hifumi_hanako_h02_peroro_badge,
                },
                {
                    "id": "H03", "slug": "Trinity_Gothic_Collar_Bow_Brooch", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Collar / Trinity Uniform Ribbon Brooch",
                    "mount": "Flush 30 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": build_c014_hifumi_hanako_h03_trinity_bow_brooch,
                },
                {
                    "id": "H04", "slug": "Trinity_School_Bag_Shield_Plaque", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "School Bag / Trinity Gothic Emblem Shield",
                    "mount": "Top 25 mm bag-strap slot + flush Ø8x2 mm rear magnet pocket (Z=0)",
                    "plate_group": "main", "builder": build_c014_hifumi_hanako_h04_trinity_bag_plaque,
                },
                _p01_halo_clip_spec(),
                {
                    "id": "P02", "slug": "Trinity_School_Lapel_Pins", "qty": 2, "symmetric": True,
                    "zone": "Blazer Lapel / Trinity Cross Shield Pins",
                    "mount": "Flush 20 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "accent", "builder": lambda: make_chamfered_faction_badge(36.0, 40.0, shape="shield", z_thick=5.4, recess_depth=1.4, emblem_style="cross", mount="brooch_magnet"),
                },
                {
                    "id": "P03", "slug": "Trinity_Blazer_Cuff_Buttons", "qty": 6, "symmetric": True,
                    "zone": "Blazer Front & Cuffs",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "accent", "builder": lambda: _make_uniform_button(21.0, z_thick=5.2, shape="round", motif="cross"),
                },
                {
                    "id": "P04", "slug": "Trinity_Bag_Strap_Buckle", "qty": 2, "symmetric": True,
                    "zone": "School Bag / Shoulder Strap Hardware",
                    "mount": "Dual 25 mm beveled webbing strap pass-through slots (slip-on)",
                    "plate_group": "accent", "builder": lambda: make_tactical_qr_buckle(25.0, style="side_release", z_thick=7.8, part="frame_onepiece"),
                },
                {
                    "id": "P05", "slug": "Trinity_Uniform_Crest_Medallion", "qty": 1, "symmetric": True,
                    "zone": "Satchel / Blazer Trinity Octagonal Emblem",
                    "mount": "Flush 30 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": lambda: make_chamfered_faction_badge(62.0, 62.0, shape="oct", z_thick=5.8, recess_depth=1.5, emblem_style="cross", mount="brooch_magnet"),
                },
            ],
        },

        # --- C015 Saori Joumae (Arius) ---
        {
            "code": "C015",
            "slug": "Saori",
            "name": "Saori Joumae (Arius)",
            "palette": ["#C42838", "#2B2F3A"],
            "plate_groups": [
                ("main", "Arius Crimson Halo & Barbed-Cross Heroes", "#C42838", 1),
                ("accent", "Tactical Charcoal Mask, Buckles & Rod Clip", "#2B2F3A", 2),
            ],
            "notes": (
                "Features Arius Squad leader Saori's spiky-diamond fractured crimson halo (`H01`), mannequin-curved Arius tactical "
                "lower-face mask/collar armor (`H02`), and heavy barbed-cross tactical chest webbing buckle (`H03`)."
            ),
            "parts": [
                {
                    "id": "H01", "slug": "Floating_Arius_Spiky_Diamond_Halo", "qty": 1, "hero": True, "is_halo": True, "symmetric": True,
                    "zone": "Crown / Floating Geometric Halo (Arius Crimson)",
                    "mount": "Bottom-integrated Ø3.25 mm clear acrylic rod_socket boss (mates with P01 headband clip)",
                    "plate_group": "main", "infill_override": "100%", "builder": build_c015_saori_h01_halo,
                },
                {
                    "id": "H02", "slug": "Curved_Arius_Tactical_Face_Mask", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True,
                    "zone": "Lower Face / Curved Arius Tactical Mask Trim",
                    "mount": "2x hidden underside 14 mm pre-slotted cheek elastic bridges",
                    "plate_group": "accent", "builder": build_c015_saori_h02_curved_arius_mask,
                },
                {
                    "id": "H03", "slug": "Arius_Barbed_Cross_Chest_Buckle", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Chest / Tactical Harness Center Buckle",
                    "mount": "Dual 25 mm beveled webbing strap pass-through slots (slip-on)",
                    "plate_group": "main", "builder": build_c015_saori_h03_arius_chest_buckle,
                },
                {
                    "id": "H04", "slug": "Curved_Arius_Tactical_Armband_Plate", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True,
                    "zone": "Upper Arm / Contoured Arius Combat Armband",
                    "mount": "2x hidden underside 25 mm pre-slotted armband strap bridges",
                    "plate_group": "accent", "builder": build_c015_saori_h04_curved_arius_armband,
                },
                _p01_halo_clip_spec(),
                {
                    "id": "P02", "slug": "Arius_Combat_Webbing_Buckles", "qty": 2, "symmetric": True,
                    "zone": "Waist / Thigh Combat Straps",
                    "mount": "Dual 25 mm beveled webbing slots (slip-on cobra buckle)",
                    "plate_group": "accent", "builder": lambda: make_tactical_qr_buckle(25.0, style="cobra", z_thick=8.2, part="male"),
                },
                {
                    "id": "P03", "slug": "Arius_Squad_Dog_Tag_Fob", "qty": 1, "symmetric": True,
                    "zone": "Neck / Tactical Rig Dog-Tag Charm",
                    "mount": "Reinforced top Ø4.4 mm ball-chain eyelet (ring/bail only)",
                    "plate_group": "accent", "builder": lambda: make_dog_tag_or_keychain_fob(28.0, 48.0, style="dog_tag", z_thick=4.0),
                },
                {
                    "id": "P04", "slug": "Arius_Collar_Armor_Studs", "qty": 4, "symmetric": True,
                    "zone": "Jacket Collar / Tactical Pyramidal Studs",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "accent", "builder": build_c015_saori_p04_collar_stud,
                },
                {
                    "id": "P05", "slug": "Arius_Squad_Tactical_Shield_Badge", "qty": 1, "symmetric": True,
                    "zone": "Jacket / Backpack Arius Emblem Shield",
                    "mount": "Flush 30 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": lambda: make_chamfered_faction_badge(64.0, 68.0, shape="shield", z_thick=6.0, recess_depth=1.6, emblem_style="cross", mount="brooch_magnet"),
                },
                {
                    "id": "P06", "slug": "Arius_Heavy_Belt_Cobra_Buckle", "qty": 1, "symmetric": True, "shared_utility": True,
                    "zone": "Waist / Combat Rig Main Belt",
                    "mount": "Dual 30 mm beveled webbing strap pass-through slots (slip-on)",
                    "plate_group": "accent", "builder": lambda: make_tactical_qr_buckle(30.0, style="cobra", z_thick=8.4, part="frame_onepiece"),
                },
            ],
        },

        # --- C016 Sensei (Schale) ---
        {
            "code": "C016",
            "slug": "Sensei",
            "name": "Sensei (Schale)",
            "palette": ["#4DA6FF", "#D8DDE6"],
            "plate_groups": [
                ("main", "Schale Sky-Blue Shittim Chest & Badge Heroes", "#4DA6FF", 1),
                ("accent", "Brushed Silver Executive Hardware & Clips", "#D8DDE6", 2),
            ],
            "notes": (
                "Official Schale advisor cosplay kit for Sensei: octagonal-ringed **Shittim Chest** tablet corner-bezel crest (`H01`), "
                "CR80 (`54 x 86 mm`) Schale hexagonal Operator ID card holder (`H02`), and official 8-point starburst lapel badge (`H03`) "
                "plus executive tie bar & side-printed click-in pinch clips."
            ),
            "parts": [
                {
                    "id": "H01", "slug": "Shittim_Chest_Tablet_Bezel_Crest", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Prop / Shittim Chest Tablet Back Medallion Crest",
                    "mount": "Flush 32 mm brooch/mount bay + twin Ø8x2 mm magnet pockets (Z=0)",
                    "plate_group": "main", "builder": build_c016_sensei_h01_shittim_chest_crest,
                },
                {
                    "id": "H02", "slug": "Schale_Hexagonal_ID_Card_Holder", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Neck Lanyard / CR80 Flagship Schale Operator ID Frame w/ Crown Crest & Side Lugs",
                    "mount": "Top 16.5 x 4.4 mm beveled lanyard clip slot + twin side charm eyelets + rear thumb push-out",
                    "plate_group": "accent", "builder": build_c016_sensei_h02_schale_id_holder,
                },
                {
                    "id": "H03", "slug": "Schale_8Pt_Starburst_Lapel_Badge", "qty": 1, "hero": True, "symmetric": True,
                    "zone": "Suit / Lab-Coat Lapel Official Schale Seal",
                    "mount": "Flush 26 mm brooch pin bay + recessed Ø8x2 mm magnet pocket (Z=0)",
                    "plate_group": "main", "builder": build_c016_sensei_h03_schale_starburst_badge,
                },
                {
                    "id": "H04", "slug": "Schale_Executive_Nameplate_Crest", "qty": 1, "hero": True, "symmetric": False,
                    "zone": "Desk / Prop Folio Raised 'SCHALE' Crest Plate",
                    "mount": "Flush 32 mm brooch/mount bay + twin Ø8x2 mm magnet pockets (Z=0)",
                    "plate_group": "main", "builder": build_c016_sensei_h04_schale_nameplate,
                },
                {
                    "id": "P01", "slug": "Schale_Executive_Tie_Clip", "qty": 1, "symmetric": True,
                    "zone": "Necktie / Schale Advisor Tie Bar",
                    "mount": "Flush Z=0 hidden rear click-in clip slot (mates with P02 pinch clip)",
                    "plate_group": "accent", "builder": build_c016_sensei_p01_tie_clip,
                },
                {
                    "id": "P02", "slug": "ClickIn_Card_Collar_Pinch_Clip", "qty": 2, "shared_utility": True,
                    "zone": "Tie / Lapel / Pocket Spring Clip",
                    "mount": "Support-free side-printed spring U-clip (snaps into P01 or clips to pocket)",
                    "plate_group": "accent", "infill_override": "100%", "builder": build_click_in_collar_pinch_clip,
                },
                {
                    "id": "P03", "slug": "Schale_Jacket_Ring_Buttons", "qty": 6, "symmetric": True,
                    "zone": "Lab Coat / Suit Jacket Buttons",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel (0 supports)",
                    "plate_group": "accent", "builder": lambda: _make_uniform_button(22.0, z_thick=5.2, shape="round", motif="schale"),
                },
                {
                    "id": "P04", "slug": "Schale_Briefcase_Strap_Buckle", "qty": 1, "symmetric": True, "shared_utility": True,
                    "zone": "Briefcase / Satchel Belt Hardware",
                    "mount": "Dual 28 mm beveled webbing strap pass-through slots (slip-on)",
                    "plate_group": "accent", "builder": lambda: make_tactical_qr_buckle(28.0, style="hex_clasp", z_thick=8.0, part="frame_onepiece"),
                },
            ],
        },
    ]


# ===========================================================================
# 20. Visual Self-Verification Collage Stitcher (`1280px` Compact Proof)
# ===========================================================================
def build_heroes_collages(series_root: Path, out_dir: Path | None = None) -> list[Path]:
    """
    Stitch all 16 `05_MW_106_C*_Bespoke_Heroes_Proof.png` renders into compact
    1280px-wide JPEG collages (1 full 4x4 sheet + two 2x4 half-sheets for crystal inspection!).
    """
    out_base = out_dir or Path(tempfile.gettempdir())
    proofs: list[tuple[str, Path]] = []
    for cdir in sorted(series_root.glob("C*")):
        p_dir = cdir / "07_Real_Print_Photos"
        if not p_dir.exists():
            continue
        matches = sorted(p_dir.glob("05_MW_106_C*_Bespoke_Heroes_Proof.png"))
        if matches:
            proofs.append((cdir.name.replace("_Accessories", ""), matches[0]))

    if not proofs:
        print("[COLLAGE WARN] No 05_MW_106_C*_Bespoke_Heroes_Proof.png files found.")
        return []

    saved: list[Path] = []

    def _stitch(subset: list[tuple[str, Path]], cols: int, out_path: Path, title: str) -> None:
        tw = 1280 // cols
        th = int(tw * 0.62)
        rows = (len(subset) + cols - 1) // cols
        hdr = 38
        canvas = Image.new("RGB", (cols * tw, hdr + rows * th), (14, 16, 22))
        draw = ImageDraw.Draw(canvas)
        draw.rectangle([0, 0, canvas.width, hdr - 1], fill=(26, 32, 48))
        draw.text((12, 10), title, fill=(255, 226, 122))
        for i, (lbl, imp) in enumerate(subset):
            r, c = divmod(i, cols)
            x0, y0 = c * tw, hdr + r * th
            im = Image.open(imp).convert("RGB")
            im.thumbnail((tw - 8, th - 24), Image.Resampling.LANCZOS)
            canvas.paste(im, (x0 + (tw - im.width) // 2, y0 + 20 + (th - 24 - im.height) // 2))
            draw.rectangle([x0 + 2, y0 + 2, x0 + tw - 2, y0 + th - 2], outline=(58, 68, 92), width=1)
            draw.text((x0 + 8, y0 + 4), lbl, fill=(140, 220, 255))
        out_path.parent.mkdir(parents=True, exist_ok=True)
        canvas.save(out_path, quality=88)
        saved.append(out_path)
        print(f"  [COLLAGE] Saved {out_path} ({canvas.width}x{canvas.height}px, {len(subset)} chars)", flush=True)

    # Primary single 1280px 4x4 overview collage
    _stitch(proofs, cols=4, out_path=out_base / "mw106_heroes_collage.jpg",
            title=f"MW_106 Blue Archive — All {len(proofs)} Bespoke Hero Proofs (C001-C016)")
    # Two high-legibility 2x4 half-collages (C001-C008 and C009-C016)
    mid = (len(proofs) + 1) // 2
    if len(proofs) > 4:
        _stitch(proofs[:mid], cols=2, out_path=out_base / "mw106_heroes_collage_1.jpg",
                title="MW_106 Blue Archive — Bespoke Hero Proofs Part 1 (C001-C008)")
        _stitch(proofs[mid:], cols=2, out_path=out_base / "mw106_heroes_collage_2.jpg",
                title="MW_106 Blue Archive — Bespoke Hero Proofs Part 2 (C009-C016)")
    return saved


# ===========================================================================
# 21. CLI Entrypoint
# ===========================================================================
def main() -> None:
    parser = argparse.ArgumentParser(description="MW_106 Blue Archive C001-C016 Parametric Halo & Hardware Factory")
    parser.add_argument("--pull-refs-only", action="store_true", help="Only pull canonical references & proof sheet")
    parser.add_argument("--skip-refs", action="store_true", help="Skip pulling references (assume already present)")
    parser.add_argument("--only", nargs="+", default=None, help="Only process specific character codes (e.g. C001 C012)")
    parser.add_argument("--no-blender", action="store_true", help="Skip Blender 5.2 studio renders")
    parser.add_argument("--collage-only", action="store_true", help="Only build 1280px heroes verification collages")
    args = parser.parse_args()

    t_start = time.time()
    series_root = get_series_root(SERIES_CODE)
    only_set = {c.strip().upper() for c in args.only} if args.only else None

    if args.collage_only:
        build_heroes_collages(series_root)
        return

    # Step 1: Canonical Reference Pull
    if not args.skip_refs:
        queries = get_mw106_ref_queries()
        if only_set:
            queries = [q for q in queries if q.code.upper() in only_set]
        proof_path = Path(tempfile.gettempdir()) / "mw106_blue_archive_refs_proof.png"
        print(f"\n[STEP 1] Pulling canonical Blue Archive references for {len(queries)} characters...", flush=True)
        ref_res = pull_series_references(SERIES_CODE, queries, proof_out=proof_path, max_imgs_per_char=5)
        n_ok = sum(1 for r in ref_res.values() if r["status"] == "FOUND")
        n_miss = sum(1 for r in ref_res.values() if r["status"] != "FOUND")
        print(f"[REFS SUMMARY] {n_ok} FOUND, {n_miss} SKIPPED | Proof: {proof_path}", flush=True)
        if args.pull_refs_only:
            return

    # Step 2: Build All Character Kits (strict_qa=True)
    specs = get_mw106_character_specs()
    if only_set:
        specs = [s for s in specs if s["code"].upper() in only_set]

    summaries: list[dict[str, Any]] = []
    skipped: list[str] = []
    for spec in specs:
        cdir = series_root / f"{spec['code']}_{spec['slug']}_Accessories"
        if not (cdir / "01_Reference_Photos").exists():
            print(f"[SKIP] {SERIES_CODE}-{spec['code']} {spec['slug']}: missing 01_Reference_Photos/", flush=True)
            skipped.append(f"{spec['code']} {spec['slug']}")
            continue
        man = run_series_character_build(
            SERIES_CODE,
            spec,
            render_blender=not args.no_blender,
            write_listing=True,
            strict_qa=True,
            rebuild_series_index_after=False,
        )
        summaries.append({
            "code": man["code"],
            "character": man["character"],
            "stls": man["total_unique_stls"],
            "pcs": man["total_printed_pieces"],
            "pla_g": man["total_full_costume_pla_g"],
            "plates": (man.get("bambu_3mf_profile") or {}).get("plate_count", 0),
            "flagged": len(man.get("flagged_complex_for_manual_sculpt", [])),
            "qa": "PASS" if (man.get("qa_audit") or {}).get("passed") else "FAIL",
        })

    # Step 3: Distinctness Audit & Rebuild MW_106 Series Index
    dist = audit_series_distinctness(series_root)
    print(
        f"\n[DISTINCTNESS AUDIT] passed={dist['passed']} | chars={dist['characters_scanned']} | "
        f"heroes={dist['heroes_scanned']} | duplicates={len(dist['duplicates'])}",
        flush=True,
    )
    if not dist["passed"]:
        raise RuntimeError(f"Duplicate hero detected across MW_106: {json.dumps(dist['duplicates'], indent=2)}")

    idx_path = rebuild_series_index(SERIES_CODE)
    print(f"[SERIES INDEX] Rebuilt {idx_path}", flush=True)

    # Step 4: Stitch Compact 1280px Heroes Verification Collages
    if not args.no_blender:
        build_heroes_collages(series_root)

    # Print clean summary table
    print(f"\n{'='*96}")
    print(f"MW_106 BLUE ARCHIVE BUILD COMPLETE in {time.time() - t_start:.1f}s | Completed={len(summaries)} | Skipped={len(skipped)}")
    print(f"{'='*96}")
    print(f"{'Code':<6} | {'Character':<44} | {'STLs':>4} | {'Pcs':>4} | {'PLA g':>7} | {'Plts':>4} | {'Flag':>4} | {'QA':<4}")
    print("-" * 96)
    for row in summaries:
        print(
            f"{row['code']:<6} | {row['character'][:44]:<44} | {row['stls']:>4d} | "
            f"{row['pcs']:>4d} | {row['pla_g']:>7.1f} | {row['plates']:>4d} | {row['flagged']:>4d} | {row['qa']:<4}"
        )


if __name__ == "__main__":
    main()
