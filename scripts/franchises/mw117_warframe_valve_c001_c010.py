#!/usr/bin/env python3
"""
MW_117 — Warframe & Valve (TF2 / Portal) Cosplay Accessories (`C001`–`C010`)
=============================================================================
GREEN Digital Extremes & Valve Pro-3D-Print Cosplay Hardware Kits (`@CosplayDad3D`)

Strict Engineering & IP Standards:
  - 100% Canonical Official Game Hardware ONLY (*Warframe*, *Warframe: 1999*,
    *Team Fortress 2*, *Portal / Portal 2* — zero alt-skins, zero HUD shots).
  - 100% Zero-Tripo, 100% Solid FDM (zero clear/resin parts, zero giant weapons).
  - Anti-Padding & Anti-Duplicate Guarantee (Gate G3):
      * ZERO `refine_to_length()` flat-face subdivision padding!
      * Every Hero STL (`H01`..`H04`) achieves >= 2,000 genuine sculpted tris AND
        `uniq_normals >= 600` (or `tris/coplanar_facets <= 10.0`) via real C^2
        CubicSpline ribbons, stepped lathe-revolved bezels, concave flutes,
        faceted gems with paint V-grooves, involute gears, louvers, and 2-axis
        anatomical curvature.
      * Every pack's Heroes and Standard Hardware STLs are 100% uniquely sculpted
        for their character (`0` duplicates across the entire `MW_117` series!).
  - Strict `0/0/0/0` watertight 2-manifold QA (`strict_qa=True`), exact `+2`
    genus lock on `C007` Pyro Gas Mask (`H01a` Rigged vs `H01b` Clean),
    CLI-verified native Bambu Studio 256x256mm multi-plate `.3mf`, Blender 5.2
    Catalog & Bespoke Hero proofs, and `rebuild_series_index("MW_117")`.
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
import trimesh

SCRIPT_DIR = Path(__file__).resolve().parent
for _p in (SCRIPT_DIR, SCRIPT_DIR.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from cosplay_halo_and_laurel_primitives import (
    _beveled_bar_2d,
    _beveled_frame_from_poly,
    _beveled_polygon_prism,
    _make_clean_underside_bridge,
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
    _ensure_ccw,
    _gear_polygon,
    _ground_manifold,
    _hex_bolt_boss,
    _offset_polygon_inward,
    _subdivide_polygon,
    make_chamfered_faction_badge,
    make_curved_respirator_or_visor,
    make_dog_tag_or_keychain_fob,
    make_pocket_watch_or_clock_dial,
    make_tactical_headphone_cup,
    make_tactical_id_card_holder,
    make_tactical_qr_buckle,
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


# ===========================================================================
# 0. Canonical Reference Queries (`C001`–`C010`)
#    Verified Official Digital Extremes (`wiki.warframe.com`) &
#    Valve (`wiki.teamfortress.com`, `theportalwiki.com`) Artwork ONLY!
# ===========================================================================
def get_mw117_ref_queries() -> list[CharacterRefQuery]:
    # Sentinel wiki title for packs supplied via verified first-party official wiki URLs
    # so pull_series_references skips noisy third-party pages and keeps 100% pure canon!
    wf_sentinel = ["File:MW117_Direct_Official_Canon_Only.png"]

    return [
        CharacterRefQuery(
            code="C001",
            slug="Lotus_Natah",
            name="Lotus / Natah (Warframe)",
            search_terms=["lotus", "natah", "warframe"],
            wiki_titles=wf_sentinel,
            direct_urls=[
                ("wf_lotus_official", "https://raw.githubusercontent.com/WFCD/warframe-items/master/data/img/LotusSkin.png"),
                ("wf_natah_sentient", "https://raw.githubusercontent.com/WFCD/warframe-items/master/data/img/SentientLotusSkin.png"),
                ("wf_lotus_radiant", "https://raw.githubusercontent.com/WFCD/warframe-items/master/data/img/NewWarLotusSkin.png"),
                ("wf_lotus_emblem", "https://raw.githubusercontent.com/WFCD/warframe-items/master/data/img/PrismaLotusEmblem.png"),
            ],
        ),
        CharacterRefQuery(
            code="C002",
            slug="Excalibur_Umbra",
            name="Excalibur Umbra / Tenno Prime (Warframe)",
            search_terms=["excalibur umbra", "tenno prime", "warframe"],
            wiki_titles=wf_sentinel,
            direct_urls=[
                ("wf_excalibur_umbra", "https://raw.githubusercontent.com/WFCD/warframe-items/master/data/img/ExcaliburUmbra.png"),
                ("wf_excalibur_prime", "https://raw.githubusercontent.com/WFCD/warframe-items/master/data/img/ExcaliburPrime.png"),
                ("wf_ayatan_amber_star", "https://raw.githubusercontent.com/WFCD/warframe-items/master/data/img/OroFusexOrnamentB.png"),
                ("wf_ayatan_cyan_star", "https://raw.githubusercontent.com/WFCD/warframe-items/master/data/img/OroFusexOrnamentA.png"),
                ("wf_forma_relic", "https://raw.githubusercontent.com/WFCD/warframe-items/master/data/img/OmegaForma.png"),
                ("wf_umbra_scarf", "https://raw.githubusercontent.com/WFCD/warframe-items/master/data/img/UmbraHoodScarf.png"),
            ],
        ),
        CharacterRefQuery(
            code="C003",
            slug="Arthur_The_Hex_1999",
            name="Arthur & The Hex - Warframe: 1999 (Warframe)",
            search_terms=["arthur", "the hex", "warframe 1999"],
            wiki_titles=wf_sentinel,
            direct_urls=[
                ("wf_arthur_gemini", "https://raw.githubusercontent.com/WFCD/warframe-items/master/data/img/WF1999ExcaliburSkin.png"),
                ("wf_arthur_portrait", "https://www-static.warframe.com/images/warframes/protoframes/thumbnail-excalibur.png"),
                ("wf_1999_hex_keyart", "https://www-static.warframe.com/images/promo/1999/og-wf1999.jpg"),
                ("wf_arthur_kinepage", "https://raw.githubusercontent.com/WFCD/warframe-items/master/data/img/ArthurPager.png"),
                ("wf_1999_concept", "https://www-static.warframe.com/uploads/f8f3c7672917de1aae109e3600ecf457.jpg"),
            ],
        ),
        CharacterRefQuery(
            code="C004",
            slug="Operator_Drifter",
            name="Operator & Drifter (Warframe)",
            search_terms=["operator", "drifter", "ki teer", "warframe"],
            wiki_titles=wf_sentinel,
            direct_urls=[
                ("wf_kiteer_atmos_diadem", "https://raw.githubusercontent.com/WFCD/warframe-items/master/data/img/BaroTiara.png"),
                ("wf_kiteer_atmos_earpiece", "https://raw.githubusercontent.com/WFCD/warframe-items/master/data/img/BaroEarpieceC.png"),
                ("wf_umbra_diadem", "https://raw.githubusercontent.com/WFCD/warframe-items/master/data/img/UmbraCirclet.png"),
                ("wf_operator_zariman_suit", "https://raw.githubusercontent.com/WFCD/warframe-items/master/data/img/SuitA.png"),
                ("wf_drifter_zariman_suit", "https://raw.githubusercontent.com/WFCD/warframe-items/master/data/img/BodySuitAdultA.png"),
                ("wf_madurai_focus_lens", "https://raw.githubusercontent.com/WFCD/warframe-items/master/data/img/FocusLens3Rank.png"),
            ],
        ),
        CharacterRefQuery(
            code="C005",
            slug="TF2_All9_Class_Badges",
            name="TF2 All-9 Class Emblem Master Badge Kit (Team Fortress 2)",
            search_terms=["team fortress 2", "class emblems"],
            wiki_titles=[
                "File:Team Fortress 2 Group Photo.jpg",
                "File:Spy emblem RED.png",
                "File:Engineer emblem RED.png",
                "File:Pyro emblem RED.png",
                "File:Scout emblem RED.png",
                "File:Medic emblem RED.png",
            ],
            direct_urls=[
                ("tf2_group_photo", "https://wiki.teamfortress.com/w/images/8/88/Team_Fortress_2_Group_Photo.jpg"),
                ("tf2_spy_emblem", "https://wiki.teamfortress.com/w/images/9/95/Spy_emblem_RED.png"),
                ("tf2_engie_emblem", "https://wiki.teamfortress.com/w/images/c/cf/Engineer_emblem_RED.png"),
                ("tf2_pyro_emblem", "https://wiki.teamfortress.com/w/images/b/b1/Pyro_emblem_RED.png"),
                ("tf2_scout_emblem", "https://wiki.teamfortress.com/w/images/0/0a/Scout_emblem_RED.png"),
                ("tf2_medic_emblem", "https://wiki.teamfortress.com/w/images/1/11/Medic_emblem_RED.png"),
            ],
        ),
        CharacterRefQuery(
            code="C006",
            slug="TF2_Engineer",
            name="Engineer (Team Fortress 2)",
            search_terms=["engineer", "team fortress 2"],
            wiki_titles=[
                "File:Engineer.png",
                "File:RED Gunslinger.png",
                "File:Engineer emblem RED.png",
                "File:Backpack Wrench.png",
            ],
            direct_urls=[
                ("tf2_engineer", "https://wiki.teamfortress.com/w/images/d/d8/Engineer.png"),
                ("tf2_gunslinger", "https://wiki.teamfortress.com/w/images/e/e7/RED_Gunslinger.png"),
                ("tf2_engie_emblem", "https://wiki.teamfortress.com/w/images/c/cf/Engineer_emblem_RED.png"),
                ("tf2_wrench", "https://wiki.teamfortress.com/w/images/5/52/Backpack_Wrench.png"),
            ],
        ),
        CharacterRefQuery(
            code="C007",
            slug="TF2_Pyro",
            name="Pyro (Team Fortress 2)",
            search_terms=["pyro", "team fortress 2"],
            wiki_titles=[
                "File:Pyro.png",
                "File:Pyro emblem RED.png",
                "File:Backpack Flame Thrower.png",
            ],
            direct_urls=[
                ("tf2_pyro", "https://wiki.teamfortress.com/w/images/c/c8/Pyro.png"),
                ("tf2_pyro_emblem", "https://wiki.teamfortress.com/w/images/b/b1/Pyro_emblem_RED.png"),
                ("tf2_flamethrower", "https://wiki.teamfortress.com/w/images/3/33/Backpack_Flame_Thrower.png"),
            ],
        ),
        CharacterRefQuery(
            code="C008",
            slug="TF2_Medic",
            name="Medic (Team Fortress 2)",
            search_terms=["medic", "team fortress 2"],
            wiki_titles=[
                "File:Medic.png",
                "File:Medic emblem RED.png",
                "File:Backpack Medi Gun.png",
                "File:Archimedes.png",
            ],
            direct_urls=[
                ("tf2_medic", "https://wiki.teamfortress.com/w/images/2/26/Medic.png"),
                ("tf2_medic_emblem", "https://wiki.teamfortress.com/w/images/1/11/Medic_emblem_RED.png"),
                ("tf2_medigun", "https://wiki.teamfortress.com/w/images/c/c7/Backpack_Medi_Gun.png"),
                ("tf2_archimedes", "https://wiki.teamfortress.com/w/images/4/43/Archimedes.png"),
            ],
        ),
        CharacterRefQuery(
            code="C009",
            slug="TF2_Spy_And_Scout",
            name="Spy & Scout (Team Fortress 2)",
            search_terms=["spy", "scout", "team fortress 2"],
            wiki_titles=[
                "File:Spy.png",
                "File:Scout.png",
                "File:Backpack Disguise Kit.png",
                "File:Dead Ringer.png",
                "File:Backpack Knife.png",
            ],
            direct_urls=[
                ("tf2_spy", "https://wiki.teamfortress.com/w/images/3/36/Spy.png"),
                ("tf2_scout", "https://wiki.teamfortress.com/w/images/6/69/Scout.png"),
                ("tf2_disguise_kit_prop", "https://wiki.teamfortress.com/w/images/2/25/Backpack_Disguise_Kit.png"),
                ("tf2_dead_ringer", "https://wiki.teamfortress.com/w/images/e/e2/Dead_Ringer.png"),
                ("tf2_knife", "https://wiki.teamfortress.com/w/images/1/12/Backpack_Knife.png"),
            ],
        ),
        CharacterRefQuery(
            code="C010",
            slug="Chell_Aperture_Science",
            name="Chell & Aperture Science (Portal / Portal 2)",
            search_terms=["chell", "aperture science", "portal 2"],
            wiki_titles=wf_sentinel,
            direct_urls=[
                ("portal_chell_pose", "https://i1.theportalwiki.net/img/4/42/Al%C3%A9sia_Glidewell_Chell_reference_pose.jpg"),
                ("portal_long_fall_boots", "https://i1.theportalwiki.net/img/1/1c/Long_Fall_Boots.jpg"),
                ("portal_aperture_logo", "https://i1.theportalwiki.net/img/d/d0/ApertureLogo.png"),
                ("portal_companion_cube", "https://i1.theportalwiki.net/img/6/6b/Companion_Cube.png"),
                ("portal_chell_portals", "https://i1.theportalwiki.net/img/7/74/Chell_both_portal.png"),
            ],
        ),
    ]


# ===========================================================================
# 1. Shared Low-Level Sculpt Helpers (Zero Flat-Subdivision Padding!)
# ===========================================================================
def _extrude_text_manifold(
    txt: str,
    font_size: float,
    z_height: float,
    max_w: float,
    max_h: float,
    z_base: float,
    cx: float = 0.0,
    cy: float = 0.0,
) -> mf.Manifold:
    """Crisp extruded bold geometric lettering via build123d.Text -> welded Manifold."""
    shape = bd.extrude(
        bd.Text(txt, font_size=font_size, font_style=bd.FontStyle.BOLD, align=(bd.Align.CENTER, bd.Align.CENTER)),
        z_height,
    )
    m = build123d_to_manifold(shape, tolerance=0.04, angular_tolerance=0.14, name=f"txt_{txt}")
    bb = m.bounding_box()
    tw, th = bb[3] - bb[0], bb[4] - bb[1]
    sc = min(1.0, max_w / max(tw, 1.0), max_h / max(th, 1.0))
    m = m.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])
    if sc < 1.0:
        m = m.scale([sc, sc, 1.0])
    return m.translate([cx, cy, z_base])


def _revolved_stepped_disc(
    r_outer: float,
    z_total: float,
    z_floor: float,
    rim_w: float = 5.4,
    n_seg: int = 72,
) -> mf.Manifold:
    """Lathe-turned multi-stepped circular badge bezel with recessed enamel well & beveled lip."""
    ro = float(r_outer)
    ri = max(4.0, ro - float(rim_w))
    zt = float(z_total)
    zf = float(z_floor)
    prof = np.array([
        [0.0, 0.0],
        [ro - 0.55, 0.0],
        [ro, 0.55],
        [ro, zt - 2.2],
        [ro - 0.55, zt - 1.5],
        [ro - 0.55, zt - 0.9],
        [ro - 1.75, zt],
        [ri + 1.15, zt],
        [ri + 0.35, zt - 0.85],
        [ri, zf],
        [0.0, zf],
    ], dtype=np.float64)
    return mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(prof)]), circular_segments=n_seg)


def _rounded_rect_poly(w: float, h: float, r_corner: float, n_arc: int = 6) -> np.ndarray:
    hw, hh = 0.5 * w, 0.5 * h
    rc = min(r_corner, 0.42 * min(w, h))
    pts = []
    corners = [
        (hw - rc, hh - rc, 0.0, 0.5 * math.pi),
        (-hw + rc, hh - rc, 0.5 * math.pi, math.pi),
        (-hw + rc, -hh + rc, math.pi, 1.5 * math.pi),
        (hw - rc, -hh + rc, 1.5 * math.pi, 2.0 * math.pi),
    ]
    for cx, cy, a0, a1 in corners:
        for a in np.linspace(a0, a1, n_arc):
            pts.append((cx + rc * math.cos(a), cy + rc * math.sin(a)))
    return _ensure_ccw(np.asarray(pts, dtype=np.float64))


def _stadium_poly(w: float, h: float, n_arc: int = 18) -> np.ndarray:
    """Vertical or horizontal stadium (pill) polygon."""
    if h >= w:
        r = 0.5 * w
        st = max(0.5, h - 2.0 * r)
        pts = []
        for a in np.linspace(0.0, math.pi, n_arc):
            pts.append((r * math.cos(a), 0.5 * st + r * math.sin(a)))
        for a in np.linspace(math.pi, 2.0 * math.pi, n_arc):
            pts.append((r * math.cos(a), -0.5 * st + r * math.sin(a)))
    else:
        r = 0.5 * h
        st = max(0.5, w - 2.0 * r)
        pts = []
        for a in np.linspace(-0.5 * math.pi, 0.5 * math.pi, n_arc):
            pts.append((0.5 * st + r * math.cos(a), r * math.sin(a)))
        for a in np.linspace(0.5 * math.pi, 1.5 * math.pi, n_arc):
            pts.append((-0.5 * st + r * math.cos(a), r * math.sin(a)))
    return _ensure_ccw(np.asarray(pts, dtype=np.float64))


def _lotus_5petal_sculpt(
    scale: float = 1.0,
    z_base: float = 2.6,
    z_peak: float = 8.4,
    n_s: int = 48,
    n_u: int = 18,
) -> mf.Manifold:
    """Signature Warframe 5-petal Lotus emblem built from continuous C^2 CubicSpline blades."""
    sc = float(scale)
    parts: list[mf.Manifold] = []

    # 1. Central tall lotus spear-petal along +Y
    c_L = np.array([
        [0.0, -14.0], [-4.2, -6.0], [-7.4, 3.0], [-5.2, 14.5], [0.0, 24.5],
    ], dtype=np.float64) * sc
    c_R = np.column_stack([-c_L[:, 0], c_L[:, 1]])
    parts.append(
        build_sculpted_ribbon_mm(
            c_L, c_R,
            prof_baroque_keel(z_foot=z_base + 0.8, z_peak_fn=lambda s: z_peak - 1.2 * (s ** 1.5), sharpness=0.68),
            n_s=n_s, n_u=n_u, z_base=z_base - 0.6, min_tip_w_mm=1.2 * sc, name="lotus_center_petal",
        )
    )

    # 2. Inner embracing curved petals (right half mirrored)
    in_L = np.array([
        [1.5, -13.0], [5.8, -5.0], [11.5, 4.5], [14.5, 13.5], [12.5, 20.0],
    ], dtype=np.float64) * sc
    in_R = np.array([
        [5.5, -14.0], [13.0, -7.0], [19.8, 2.0], [20.5, 11.5], [13.8, 20.5],
    ], dtype=np.float64) * sc
    inner_r = build_sculpted_ribbon_mm(
        in_L, in_R,
        prof_acanthus_blade(z_foot_L=z_base + 0.6, z_foot_R=z_base + 0.6, z_peak_fn=z_peak - 0.6, ridge_u=0.45),
        n_s=n_s, n_u=n_u, z_base=z_base - 0.6, min_tip_w_mm=1.1 * sc, name="lotus_inner_petal",
    )
    parts.append(mirror_x_union(inner_r))

    # 3. Outer sweeping flared Orokin wing-petals (right half mirrored)
    out_L = np.array([
        [4.0, -14.5], [13.5, -11.5], [22.5, -5.5], [28.0, 2.5], [27.5, 9.5],
    ], dtype=np.float64) * sc
    out_R = np.array([
        [6.0, -17.5], [17.5, -15.5], [28.2, -9.2], [33.5, -0.5], [28.5, 10.2],
    ], dtype=np.float64) * sc
    outer_r = build_sculpted_ribbon_mm(
        out_L, out_R,
        prof_acanthus_blade(z_foot_L=z_base + 0.5, z_foot_R=z_base + 0.5, z_peak_fn=z_peak - 1.0, ridge_u=0.48),
        n_s=n_s, n_u=n_u, z_base=z_base - 0.6, min_tip_w_mm=1.1 * sc, name="lotus_outer_petal",
    )
    parts.append(mirror_x_union(outer_r))

    # 4. Lower Orokin stem-calyx tie bar uniting all 5 petals cleanly
    calyx = make_beveled_diamond_bezel_mm(
        0.0, -14.2 * sc, 9.5 * sc, 5.8 * sc, 6.4 * sc, 3.8 * sc, 3.4 * sc, 2.0 * sc,
        z_base=z_base - 0.5, z_skirt=z_base + 1.0, z_ridge=z_peak - 0.6, z_groove=z_base + 2.2,
    )
    gem = make_faceted_diamond_gem_mm(
        0.0, -14.2 * sc, 3.2 * sc, 1.9 * sc,
        z_base=z_base + 0.5, z_girdle=z_peak - 1.2, z_apex=z_peak + 0.8,
    )
    parts.extend([calyx, gem])
    return union_all(parts)


# ===========================================================================
# 2. C001 — LOTUS / NATAH (Warframe)
# ===========================================================================
def build_c001_h01_lotus_diadem() -> mf.Manifold:
    """Curved Lotus Orokin Forehead Crest Diadem (adult head dome wrap, 3 underside bridges)."""
    parts: list[mf.Manifold] = []

    # 1. Fluted arched lower brow crown band (-88 .. +88 mm)
    xs = np.linspace(-86.0, 86.0, 17)
    ys = 12.0 * np.cos(0.5 * math.pi * xs / 86.0)
    hw = 5.4 - 1.6 * np.abs(xs / 86.0)
    brow = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            np.column_stack([xs, ys - hw]),
            np.column_stack([xs, ys + hw]),
            prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.4, z_rim_out=5.6, z_floor=4.0),
            n_s=96, n_u=24, z_base=-1.0, name="lotus_brow_band",
        )
    )
    parts.append(brow)

    # 2. Iconic soaring outer Lotus petal-arch horns sweeping gracefully over brow
    arch_L = np.array([
        [8.0, 14.0], [22.0, 34.0], [44.0, 44.0], [66.0, 32.0], [82.0, 6.0],
    ], dtype=np.float64)
    arch_R = np.array([
        [14.0, 9.0], [28.0, 26.0], [44.0, 35.0], [60.0, 25.0], [75.0, 4.0],
    ], dtype=np.float64)
    outer_arch_r = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            arch_L, arch_R,
            prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.8, z_rim_out=6.0, z_floor=4.2),
            n_s=72, n_u=22, z_base=-1.0, min_tip_w_mm=1.6, name="lotus_petal_arch",
        )
    )
    # 3. Inner lotus petal plume framing center spire
    plume_L = np.array([
        [5.0, 11.0], [11.0, 25.0], [20.0, 42.0], [28.0, 52.0],
    ], dtype=np.float64)
    plume_R = np.array([
        [12.0, 10.0], [21.0, 21.0], [28.0, 36.0], [30.5, 51.0],
    ], dtype=np.float64)
    plume_r = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            plume_L, plume_R,
            prof_acanthus_blade(z_foot_L=1.8, z_foot_R=1.8, z_peak_fn=6.2, ridge_u=0.44),
            n_s=56, n_u=20, z_base=-1.0, min_tip_w_mm=1.4, name="lotus_inner_plume",
        )
    )
    # 4. Sculpted openwork filigree struts & Orokin pearls bridging brow band to outer arch
    struts_r: list[mf.Manifold] = [outer_arch_r, plume_r]
    for sx, sy0, sy1 in [(26.0, 10.5, 31.0), (46.0, 7.5, 38.0), (64.0, 4.0, 25.0)]:
        struts_r.append(_beveled_bar_2d((sx, sy0), (sx - 2.0, sy1), width=4.0, z_thick=4.8, bevel=0.75))
        struts_r.append(make_domed_bead_mm(sx - 1.5, sy1 + 1.5, 3.0, 3.0, z_base=0.0, z_foot=2.6, z_peak=6.6, n_ang=22, n_rad=8))
    struts_r.append(make_beveled_diamond_bezel_mm(38.0, 22.0, 6.4, 9.2, 4.4, 6.4, 2.4, 3.6, z_base=0.0, z_skirt=2.0, z_ridge=5.8, z_groove=3.6))
    struts_r.append(make_faceted_diamond_gem_mm(38.0, 22.0, 2.3, 3.5, z_base=2.0, z_girdle=4.4, z_apex=6.8))
    parts.append(mirror_x_union(union_all(struts_r)))

    # 5. Towering central Orokin Lotus spire + recessed void-crystal bezel + brow drop point
    spire_L = np.array([[0.0, -4.0], [-6.8, 12.0], [-9.6, 30.0], [-6.4, 48.0], [0.0, 62.0]], dtype=np.float64)
    spire_R = np.column_stack([-spire_L[:, 0], spire_L[:, 1]])
    spire = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            spire_L, spire_R,
            prof_baroque_keel(z_foot=2.0, z_peak_fn=lambda s: 6.4 + 1.4 * math.sin(s * math.pi), sharpness=0.66),
            n_s=64, n_u=22, z_base=-1.0, min_tip_w_mm=1.6, name="lotus_center_spire",
        )
    )
    c_bez = make_beveled_diamond_bezel_mm(0.0, 22.0, 9.4, 15.0, 6.6, 10.8, 3.8, 6.6, z_base=0.0, z_skirt=2.4, z_ridge=7.2, z_groove=4.2)
    c_gem = make_faceted_diamond_gem_mm(0.0, 22.0, 3.6, 6.4, z_base=2.6, z_girdle=5.8, z_apex=9.2)
    drop_gem = make_faceted_diamond_gem_mm(0.0, 2.0, 4.4, 7.2, z_base=0.0, z_girdle=4.6, z_apex=7.2)
    parts.extend([spire, c_bez, c_gem, drop_gem])

    # 6. Domed Orokin gold pearls along lower brow fillet
    for bx in (18.0, 36.0, 54.0, 72.0):
        by = 12.0 * math.cos(0.5 * math.pi * bx / 86.0)
        parts.append(mirror_x_union(make_domed_bead_mm(bx, by, 2.8, 2.8, z_base=0.0, z_foot=3.2, z_peak=6.6, n_ang=22, n_rad=8)))

    flat = clip_flat_back_mm(union_all(parts))
    # 3 hidden underside pre-slotted hair-clip / elastic bridges tucked behind fluted brow!
    brs = [
        _make_clean_underside_bridge(0.0, 12.0, tun_w=10.4, tun_h=2.6, length=8.8, axis="y", base_embed=1.5),
        _make_clean_underside_bridge(-52.0, 7.0, tun_w=10.4, tun_h=2.6, length=8.8, axis="y", base_embed=1.5),
        _make_clean_underside_bridge(52.0, 7.0, tun_w=10.4, tun_h=2.6, length=8.8, axis="y", base_embed=1.5),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=80.5, r_vert=130.0, bridges=None, max_edge_mm=2.2)


def build_c001_h02_lotus_chest_medallion() -> mf.Manifold:
    """Faceted Lotus-Emblem Chest Filigree Medallion (Z=0 flat, brooch bay + twin Ø8x2 magnets)."""
    r_o = 38.0
    base = _revolved_stepped_disc(r_outer=r_o, z_total=7.2, z_floor=3.8, rim_w=5.2, n_seg=72)
    # 12 domed Orokin pearl bosses spaced cleanly around stepped outer bezel ring
    pearls = [
        make_domed_bead_mm(
            (r_o - 2.6) * math.cos(math.radians(k * 30.0)),
            (r_o - 2.6) * math.sin(math.radians(k * 30.0)),
            2.1, 2.1, z_base=3.0, z_foot=6.8, z_peak=8.2, n_ang=20, n_rad=7,
        )
        for k in range(12)
    ]
    # Sculpted 5-petal Lotus centerpiece + top & bottom faceted Orokin crest finials
    lotus = _lotus_5petal_sculpt(scale=0.92, z_base=3.4, z_peak=9.2, n_s=52, n_u=20).translate([0.0, -2.5, 0.0])
    top_fin = make_orthogonal_4pt_star_mm(0.0, r_o + 2.0, 6.2, 10.5, 7.0, 2.4, 2.4, z_base=0.0, z_skirt=2.4, z_valley=5.4, z_apex=8.2)
    bot_fin = make_faceted_diamond_gem_mm(0.0, -(r_o + 2.5), 5.6, 8.8, z_base=0.0, z_girdle=5.0, z_apex=8.0)

    m = clip_flat_back(union_all([base, lotus, top_fin, bot_fin] + pearls), z_min=0.0)
    m = add_flat_brooch_rig_mm(
        m, brooch_xy=(0.0, 0.0), brooch_len=32.5, brooch_axis="x",
        magnets_xy=[(-18.0, 0.0, 8.2), (18.0, 0.0, 8.2)],
    )
    return _ground_manifold(m, center_xy=True)


def build_c001_h03_orokin_collar_yoke() -> mf.Manifold:
    """Curved Orokin Gold Collar Yoke Clasp (clavicle-contoured, 2 underside bridges)."""
    parts: list[mf.Manifold] = []

    # Sweeping U-shaped Orokin collarbone yoke arch
    xs = np.linspace(-72.0, 72.0, 17)
    ys = -16.0 * np.cos(0.5 * math.pi * xs / 72.0)
    hw = 6.2 - 1.8 * np.abs(xs / 72.0)
    main_band = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            np.column_stack([xs, ys - hw]),
            np.column_stack([xs, ys + hw]),
            prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.8, z_rim_out=6.0, z_floor=4.2),
            n_s=88, n_u=24, z_base=-1.0, name="yoke_main",
        )
    )
    parts.append(main_band)

    # Secondary lower filigree scroll arc + twin shoulder-end anchor fins
    s_L = np.array([[10.0, -24.0], [28.0, -25.0], [48.0, -16.0], [66.0, -4.0]], dtype=np.float64)
    s_R = np.array([[10.0, -18.5], [26.0, -19.5], [44.0, -11.5], [64.0, 0.5]], dtype=np.float64)
    sub_r = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            s_L, s_R, prof_baroque_keel(z_foot=1.8, z_peak_fn=5.8, sharpness=0.62),
            n_s=52, n_u=18, z_base=-1.0, name="yoke_sub_r",
        )
    )
    end_boss_r = make_beveled_diamond_bezel_mm(66.0, -1.5, 9.5, 7.6, 6.4, 5.2, 3.4, 2.8, z_base=0.0, z_skirt=2.4, z_ridge=6.4, z_groove=4.0)
    end_gem_r = make_faceted_diamond_gem_mm(66.0, -1.5, 3.2, 2.6, z_base=2.2, z_girdle=4.8, z_apex=7.4)
    tie_r = _beveled_bar_2d((32.0, -12.0), (34.0, -22.5), width=4.2, z_thick=5.0, bevel=0.75)
    bead_r = make_domed_bead_mm(33.0, -17.0, 3.2, 3.2, z_base=0.0, z_foot=3.0, z_peak=6.8, n_ang=22, n_rad=8)
    parts.append(mirror_x_union(union_all([sub_r, end_boss_r, end_gem_r, tie_r, bead_r])))

    # Central throat Lotus clasp jewel & pendant drop tip
    c_bez = make_beveled_diamond_bezel_mm(0.0, -16.0, 12.5, 16.5, 8.8, 11.8, 5.2, 7.2, z_base=0.0, z_skirt=2.6, z_ridge=7.6, z_groove=4.6)
    c_gem = make_faceted_diamond_gem_mm(0.0, -16.0, 5.0, 7.0, z_base=2.8, z_girdle=6.0, z_apex=9.8)
    parts.extend([c_bez, c_gem])

    flat = clip_flat_back_mm(union_all(parts))
    brs = [
        _make_clean_underside_bridge(-48.0, -8.0, tun_w=10.4, tun_h=2.6, length=8.8, axis="y", base_embed=1.5),
        _make_clean_underside_bridge(48.0, -8.0, tun_w=10.4, tun_h=2.6, length=8.8, axis="y", base_embed=1.5),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=96.0, r_vert=220.0, bridges=None, max_edge_mm=2.2)


def build_c001_h04_lotus_mantle_pauldron() -> mf.Manifold:
    """Curved Lotus Orokin Mantle Shoulder Crest (2-axis shoulder wrap, layered petals, 2 underside bridges)."""
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [0.0, 44.0], [28.0, 36.0], [52.0, 14.0], [58.0, -14.0],
        [40.0, -38.0], [16.0, -44.0], [0.0, -36.0],
        [-16.0, -44.0], [-40.0, -38.0], [-58.0, -14.0],
        [-52.0, 14.0], [-28.0, 36.0],
    ], dtype=np.float64)), max_edge=3.0)
    shell = _beveled_poly(outer, z_thick=5.8, bevel=1.8, bot_bevel=0.45, center_peak_add=0.7, name="lotus_mantle")
    # Layered 5-petal Lotus relief sculpted proudly on curved shoulder carapace + Orokin border studs
    lotus = _lotus_5petal_sculpt(scale=1.18, z_base=4.2, z_peak=10.4, n_s=44, n_u=18).translate([0.0, -2.0, 0.0])
    # Sweeping gilded Orokin framing scroll arches flanking the lotus crest
    f_L = np.array([[10.0, -36.0], [32.0, -28.0], [48.0, -6.0], [42.0, 20.0], [20.0, 34.0]], dtype=np.float64)
    f_R = np.array([[14.0, -41.0], [38.0, -34.0], [55.0, -8.0], [49.0, 22.0], [24.0, 39.0]], dtype=np.float64)
    rim_r = clip_flat_back_mm(
        build_sculpted_ribbon_mm(f_L, f_R, prof_concave_fluted_band(z_foot=3.5, z_rim_in=8.8, z_rim_out=9.0, z_floor=6.6), n_s=52, n_u=20, z_base=0.0, name="lotus_m_rim")
    )
    studs_r = union_all([
        make_domed_bead_mm(rx, ry, 2.8, 2.8, z_base=3.0, z_foot=6.2, z_peak=9.2, n_ang=20, n_rad=7)
        for (rx, ry) in [(44.0, 12.0), (50.0, -14.0), (32.0, -32.0)]
    ])
    flat = clip_flat_back_mm(shell + lotus + mirror_x_union(rim_r + studs_r))
    brs = [
        _make_clean_underside_bridge(-34.0, -4.0, tun_w=14.0, tun_h=3.0, length=10.5, axis="y", base_embed=1.5),
        _make_clean_underside_bridge(34.0, -4.0, tun_w=14.0, tun_h=3.0, length=10.5, axis="y", base_embed=1.5),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=76.0, r_vert=96.0, bridges=None, max_edge_mm=2.4)


def build_c001_p01_lotus_lapel_pin() -> mf.Manifold:
    """Lotus Lapel Pin Crest (Z=0 flat, Ø6.2mm magnet pocket + flush stitch tunnel)."""
    base = _revolved_stepped_disc(r_outer=17.5, z_total=5.4, z_floor=3.4, rim_w=3.0, n_seg=48)
    lotus = _lotus_5petal_sculpt(scale=0.40, z_base=3.0, z_peak=6.6, n_s=28, n_u=12).translate([0.0, -1.2, 0.0])
    m = clip_flat_back(base + lotus, z_min=0.0)
    m = apply_magnet_pocket(m, 0.0, 0.0, dia=6.2, depth=1.9)
    return _ground_manifold(m, center_xy=True)


def build_c001_p02_sleeve_trim_clasp() -> mf.Manifold:
    """Orokin Gold Sleeve Trim Clasp (Z=0 flat, flush recessed stitch tunnel)."""
    pts = np.array([
        [-22.0, 0.0], [-14.0, 8.8], [0.0, 10.6], [14.0, 8.8], [22.0, 0.0],
        [14.0, -8.8], [0.0, -10.6], [-14.0, -8.8],
    ], dtype=np.float64)
    body = _beveled_poly(pts, z_thick=5.6, bevel=1.35, bot_bevel=0.35, name="c001_sleeve")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.2, 3.8, z_base=3.0, z_girdle=5.4, z_apex=7.4)
    pearls = mirror_x_union(make_domed_bead_mm(12.0, 0.0, 2.4, 2.4, z_base=2.0, z_foot=5.0, z_peak=6.8, n_ang=20, n_rad=7))
    m = clip_flat_back(body + gem + pearls, z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, 0.0, 0.0, bar_width=3.6, bar_thick=1.3, tunnel_w=2.6, tunnel_h=1.5, pocket_len=2.6, axis="x")
    return _ground_manifold(m, center_xy=True)


def build_c001_p03_orokin_drop_bead() -> mf.Manifold:
    """Orokin Faceted Drop Bead Pendant (Z=0 flat, top reinforced jump-ring eyelet)."""
    drop = np.array([
        [0.0, 12.0], [-4.8, 5.5], [-8.4, -2.5], [-6.6, -11.5], [0.0, -16.5],
        [6.6, -11.5], [8.4, -2.5], [4.8, 5.5],
    ], dtype=np.float64)
    body = _beveled_poly(drop, z_thick=5.8, bevel=1.45, bot_bevel=0.35, center_peak_add=0.9, name="c001_drop")
    collar = _chamfered_box(13.6, 3.4, 6.6, bevel=0.65, cx=0.0, cy=-1.5, z0=0.0)
    bead = make_domed_bead_mm(0.0, -6.5, 3.0, 3.6, z_base=3.0, z_foot=5.6, z_peak=7.6, n_ang=22, n_rad=7)
    eye = make_jump_ring_eyelet(0.0, 14.2, outer_r=4.2, hole_r=1.9, z_base=0.0, z_top=4.6, bevel=0.7, n_seg=32)
    return _ground_manifold(clip_flat_back(body + collar + bead + eye, z_min=0.0), center_xy=True)


def build_c001_p04_orokin_sash_plaque() -> mf.Manifold:
    """Orokin Waist Sash Medallion Plaque (54x40mm, Z=0 flat, brooch bay + Ø8.2mm magnet)."""
    ang = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
    r_sc = 1.0 + 0.05 * np.cos(8.0 * ang)
    outer = np.column_stack([27.0 * r_sc * np.cos(ang), 20.0 * r_sc * np.sin(ang)])
    base = _beveled_poly(outer, z_thick=6.4, bevel=1.6, bot_bevel=0.35, name="c001_sash")
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 14.0, 11.0, 9.8, 7.6, 5.4, 4.2, z_base=3.0, z_skirt=5.4, z_ridge=8.2, z_groove=5.6)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.2, 4.0, z_base=4.5, z_girdle=7.0, z_apex=9.4)
    pearls = [
        make_domed_bead_mm(21.5 * math.cos(math.radians(a)), 15.2 * math.sin(math.radians(a)), 2.1, 2.1, z_base=3.0, z_foot=6.0, z_peak=7.6, n_ang=18, n_rad=6)
        for a in range(0, 360, 45)
    ]
    m = clip_flat_back(union_all([base, bez, gem] + pearls), z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])
    return _ground_manifold(m, center_xy=True)


def build_c001_p05_lotus_shoulder_clasp() -> mf.Manifold:
    """Lotus Shoulder Ribbon Clasp (48x32mm, Z=0 flat, flush stitch tunnel + Ø6.2mm magnet)."""
    pts = np.array([
        [-24.0, 0.0], [-14.0, 14.0], [0.0, 16.0], [14.0, 14.0], [24.0, 0.0],
        [14.0, -14.0], [0.0, -16.0], [-14.0, -14.0],
    ], dtype=np.float64)
    base = _beveled_poly(pts, z_thick=6.0, bevel=1.45, bot_bevel=0.35, name="c001_sh_clasp")
    bay = _beveled_poly(_offset_polygon_inward(pts, 4.4), z_thick=2.0, bevel=0.4, z_base=4.6, bot_bevel=0.0, name="c001_sh_bay")
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 13.5, 9.5, 9.5, 4.0, 3.2, z_base=3.4, z_skirt=5.0, z_valley=6.4, z_apex=8.2)
    m = clip_flat_back((base - bay) + star, z_min=0.0)
    m = apply_magnet_pocket(m, 0.0, 0.0, dia=6.2, depth=1.9)
    return _ground_manifold(m, center_xy=True)


# ===========================================================================
# 3. C002 — EXCALIBUR UMBRA / TENNO PRIME (Warframe)
# ===========================================================================
def build_c002_h01_umbra_shoulder_crest() -> mf.Manifold:
    """Curved Orokin Prime Gold Shoulder Armor Crest (2-axis shoulder wrap, 2 underside strap bridges)."""
    parts: list[mf.Manifold] = []

    # 1. Layered angular Warframe Prime shoulder shield baseplate
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [0.0, 48.0], [26.0, 40.0], [56.0, 18.0], [66.0, -12.0],
        [46.0, -38.0], [18.0, -44.0], [0.0, -34.0],
        [-18.0, -44.0], [-46.0, -38.0], [-66.0, -12.0],
        [-56.0, 18.0], [-26.0, 40.0],
    ], dtype=np.float64)), max_edge=3.0)
    shell = _beveled_poly(outer, z_thick=5.6, bevel=1.8, bot_bevel=0.45, center_peak_add=0.8, name="umbra_sh_shell")
    parts.append(shell)

    # 2. Sweeping twin Orokin Prime golden horn-blade ribs curving out from central dorsal keel
    horn_L = np.array([[4.0, -28.0], [14.0, -8.0], [32.0, 12.0], [58.0, 22.0], [70.0, 12.0]], dtype=np.float64)
    horn_R = np.array([[11.0, -32.0], [24.0, -14.0], [44.0, 4.0], [64.0, 12.0], [72.0, 8.0]], dtype=np.float64)
    horn_r = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            horn_L, horn_R,
            prof_acanthus_blade(z_foot_L=3.4, z_foot_R=3.0, z_peak_fn=lambda s: 9.8 - 2.0 * s, ridge_u=0.42),
            n_s=64, n_u=22, z_base=0.0, min_tip_w_mm=1.6, name="umbra_horn_r",
        )
    )
    # Secondary lower curved Orokin gold wing-fin
    fin_L = np.array([[10.0, -36.0], [28.0, -28.0], [48.0, -18.0], [60.0, -12.0]], dtype=np.float64)
    fin_R = np.array([[14.0, -41.0], [34.0, -35.0], [54.0, -26.0], [62.0, -16.0]], dtype=np.float64)
    fin_r = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            fin_L, fin_R, prof_baroque_keel(z_foot=3.0, z_peak_fn=8.4, sharpness=0.65),
            n_s=48, n_u=18, z_base=0.0, min_tip_w_mm=1.5, name="umbra_fin_r",
        )
    )
    rivs_r = union_all([
        make_domed_bead_mm(rx, ry, 2.8, 2.8, z_base=2.5, z_foot=5.4, z_peak=8.2, n_ang=20, n_rad=7)
        for rx, ry in [(34.0, 22.0), (48.0, -4.0), (26.0, -22.0)]
    ])
    parts.append(mirror_x_union(horn_r + fin_r + rivs_r))

    # 3. Central dorsal Umbra spine keel + faceted Tenno crest diamond bezel
    keel_L = np.array([[0.0, -34.0], [-7.5, -6.0], [-9.2, 22.0], [0.0, 50.0]], dtype=np.float64)
    keel_R = np.column_stack([-keel_L[:, 0], keel_L[:, 1]])
    keel = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            keel_L, keel_R, prof_concave_fluted_band(z_foot=3.4, z_rim_in=9.2, z_rim_out=9.2, z_floor=6.8),
            n_s=56, n_u=22, z_base=0.0, min_tip_w_mm=1.8, name="umbra_keel",
        )
    )
    bez = make_beveled_diamond_bezel_mm(0.0, 14.0, 11.0, 15.5, 7.6, 11.0, 4.4, 6.4, z_base=2.0, z_skirt=5.2, z_ridge=10.6, z_groove=7.2)
    gem = make_faceted_diamond_gem_mm(0.0, 14.0, 4.2, 6.2, z_base=5.0, z_girdle=8.6, z_apex=12.2)
    parts.extend([keel, bez, gem])

    flat = clip_flat_back_mm(union_all(parts))
    brs = [
        _make_clean_underside_bridge(-38.0, -6.0, tun_w=14.0, tun_h=3.0, length=11.0, axis="y", base_embed=1.6),
        _make_clean_underside_bridge(38.0, -6.0, tun_w=14.0, tun_h=3.0, length=11.0, axis="y", base_embed=1.6),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=72.0, r_vert=92.0, bridges=None, max_edge_mm=2.2)


def build_c002_h02_ayatan_star_medallion() -> mf.Manifold:
    """Faceted Ayatan Amber/Cyan Star Cosplay Medallion (Z=0 flat, brooch bay + Ø8x2 magnet + bail)."""
    parts: list[mf.Manifold] = []

    # 1. Stepped revolved Orokin containment ring frame
    ring_base = _revolved_stepped_disc(r_outer=28.0, z_total=7.4, z_floor=4.0, rim_w=5.0, n_seg=64)
    parts.append(ring_base)

    # 2. Iconic sculpted 4-pointed faceted Ayatan gold shell arms projecting past the ring
    star_body = make_orthogonal_4pt_star_mm(
        0.0, 0.0, rx_arm=34.0, ry_top=38.0, ry_bot=36.0, vx_val=15.0, vy_val=15.0,
        z_base=0.0, z_skirt=3.2, z_valley=6.4, z_apex=11.0, name="ayatan_arms",
    )
    # 4 sweeping C^2 gold claw-ribs embracing the glowing crystal core
    claw_L = np.array([[5.0, 6.0], [12.0, 14.0], [18.0, 22.0], [16.5, 27.5]], dtype=np.float64)
    claw_R = np.array([[9.5, 3.5], [17.0, 10.5], [22.5, 18.0], [19.0, 26.0]], dtype=np.float64)
    claw_tr = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            claw_L, claw_R, prof_baroque_keel(z_foot=3.2, z_peak_fn=9.8, sharpness=0.68),
            n_s=44, n_u=18, z_base=0.0, min_tip_w_mm=1.4, name="ayatan_claw",
        )
    )
    claws_4 = union_all([claw_tr, claw_tr.mirror([1.0, 0.0, 0.0]), claw_tr.mirror([0.0, 1.0, 0.0]), claw_tr.rotate([0.0, 0.0, 180.0])])
    parts.extend([star_body, claws_4])

    # 3. Bold 12-facet sculpted Ayatan Star gem core + deep paint V-groove bezel moat!
    ang12 = np.linspace(0.0, 2.0 * math.pi, 12, endpoint=False)
    r_girdle = 14.5 * (1.0 + 0.08 * np.cos(4.0 * ang12))
    r_table = 7.2 * (1.0 + 0.08 * np.cos(4.0 * ang12))
    gem_core = make_prism_from_rings(
        rings_xy=[
            np.column_stack([r_girdle * 1.02 * np.cos(ang12), r_girdle * 1.02 * np.sin(ang12)]),
            np.column_stack([r_girdle * np.cos(ang12), r_girdle * np.sin(ang12)]),
            np.column_stack([r_table * np.cos(ang12), r_table * np.sin(ang12)]),
        ],
        rings_z=[4.2, 8.8, 12.6],
        close_bot_pt=[0.0, 0.0, 4.2],
        close_top_pt=[0.0, 0.0, 13.4],
        name="ayatan_core_gem",
    )
    # Crisp V-groove moat separating Orokin gold body from Amber/Cyan core crystal
    moat_o = np.column_stack([(r_girdle + 1.8) * np.cos(ang12), (r_girdle + 1.8) * np.sin(ang12)])
    moat_i = np.column_stack([(r_girdle + 0.3) * np.cos(ang12), (r_girdle + 0.3) * np.sin(ang12)])
    moat = make_prism_from_rings(
        rings_xy=[moat_i, moat_o, moat_o],
        rings_z=[6.6, 10.2, 14.5],
        close_bot_pt=[0.0, 0.0, 6.6],
        close_top_pt=[0.0, 0.0, 14.5],
        name="ayatan_moat",
    )
    # 8 perimeter domed Orokin orb studs + reinforced top bail eyelet
    orbs = [
        make_domed_bead_mm(24.0 * math.cos(math.radians(a)), 24.0 * math.sin(math.radians(a)), 2.5, 2.5, z_base=3.0, z_foot=6.8, z_peak=8.8, n_ang=20, n_rad=7)
        for a in range(0, 360, 45)
    ]
    bail = make_jump_ring_eyelet(0.0, 40.5, outer_r=6.0, hole_r=2.8, z_base=0.0, z_top=5.4, bevel=0.85, n_seg=36)

    m = clip_flat_back((union_all(parts + orbs + [bail]) - moat) + gem_core, z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])
    return _ground_manifold(m, center_xy=True)


def build_c002_h03_umbra_scarf_clasp() -> mf.Manifold:
    """Curved Umbra Scarf-Clasp Crescent Buckle (chest-contoured, 2 underside scarf bridges)."""
    parts: list[mf.Manifold] = []

    # Sweeping iconic Umbra gold upturned crescent yoke across chest
    ang = np.linspace(math.radians(-78.0), math.radians(78.0), 15)
    r_c = 54.0
    cy_c = 42.0
    L_c, R_c = [], []
    for a in ang:
        s = abs(a) / math.radians(78.0)
        hw = 7.8 * (1.0 - 0.65 * (s ** 1.4)) + 1.8
        th = -0.5 * math.pi + a
        ca, sa = math.cos(th), math.sin(th)
        L_c.append([(r_c - hw) * ca, cy_c + (r_c - hw) * sa])
        R_c.append([(r_c + hw) * ca, cy_c + (r_c + hw) * sa])
    crescent = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            L_c, R_c,
            prof_concave_fluted_band(z_foot=2.0, z_rim_in=6.8, z_rim_out=7.2, z_floor=5.0),
            n_s=84, n_u=24, z_base=-1.0, min_tip_w_mm=2.0, name="umbra_scarf_cresc",
        )
    )
    parts.append(crescent)

    # Secondary inner Orokin gold chevron crest cradling the crescent
    in_L = np.array([[0.0, -4.0], [16.0, -2.0], [34.0, 6.0], [46.0, 18.0]], dtype=np.float64)
    in_R = np.array([[0.0, 3.0], [16.0, 4.5], [32.0, 12.0], [43.0, 22.0]], dtype=np.float64)
    inner_r = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            in_L, in_R, prof_baroque_keel(z_foot=2.0, z_peak_fn=6.8, sharpness=0.68),
            n_s=52, n_u=18, z_base=-1.0, name="umbra_scarf_in",
        )
    )
    # Central notched Umbra keystone shield + faceted jewel + domed side lock studs
    key_pts = np.array([[0.0, 12.0], [12.0, 4.0], [14.0, -14.0], [0.0, -24.0], [-14.0, -14.0], [-12.0, 4.0]], dtype=np.float64)
    keystone = _beveled_poly(key_pts, z_thick=7.6, bevel=1.5, bot_bevel=0.4, name="umbra_keystone")
    c_gem = make_faceted_diamond_gem_mm(0.0, -6.0, 5.2, 8.2, z_base=4.0, z_girdle=7.6, z_apex=10.6)
    riv_r = union_all([
        make_domed_bead_mm(rx, ry, 2.8, 2.8, z_base=0.0, z_foot=4.4, z_peak=7.6, n_ang=20, n_rad=7)
        for rx, ry in [(24.0, -5.0), (42.0, 9.0)]
    ])
    parts.extend([mirror_x_union(inner_r + riv_r), keystone, c_gem])

    flat = clip_flat_back_mm(union_all(parts))
    brs = [
        _make_clean_underside_bridge(-34.0, 2.0, tun_w=12.0, tun_h=2.8, length=9.5, axis="y", base_embed=1.5),
        _make_clean_underside_bridge(34.0, 2.0, tun_w=12.0, tun_h=2.8, length=9.5, axis="y", base_embed=1.5),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=115.0, r_vert=240.0, bridges=None, max_edge_mm=2.2)


def build_c002_p01_forma_charm_pin() -> mf.Manifold:
    """Forma Puzzle-Block Charm Pin (Z=0 flat, Ø8.2mm magnet pocket + top bail)."""
    # Iconic golden Warframe Forma L-jigsaw silhouette
    pts = np.array([
        [-16.0, -16.0], [16.0, -16.0], [16.0, 4.0], [5.0, 4.0], [5.0, 16.0],
        [-16.0, 16.0], [-16.0, 5.0], [-6.0, 5.0], [-6.0, -5.0], [-16.0, -5.0],
    ], dtype=np.float64)
    body = _beveled_poly(pts, z_thick=6.4, bevel=1.35, bot_bevel=0.35, name="forma_body")
    # Recessed internal Orokin keyway lines & raised faceted corner diamond
    key_cut = _chamfered_box(16.0, 3.2, 2.2, bevel=0.4, cx=1.0, cy=-10.0, z0=5.0)
    gem = make_faceted_diamond_gem_mm(-4.0, 10.0, 3.8, 3.8, z_base=4.0, z_girdle=6.2, z_apex=8.0)
    eye = make_jump_ring_eyelet(-5.5, 19.2, outer_r=4.2, hole_r=1.9, z_base=0.0, z_top=4.8, bevel=0.7, n_seg=32)
    m = clip_flat_back((body - key_cut) + gem + eye, z_min=0.0)
    m = apply_magnet_pocket(m, 3.0, -6.0, dia=8.2, depth=2.0)
    return _ground_manifold(m, center_xy=True)


def build_c002_p02_tenno_lapel_crest() -> mf.Manifold:
    """Tenno Lotus Lapel Crest (Z=0 flat, brooch pin channel + Ø6.2mm magnet pocket)."""
    m = make_chamfered_faction_badge(36.0, 42.0, shape="shield", z_thick=5.8, recess_depth=1.6, emblem_style="blank", mount="none")
    lotus = _lotus_5petal_sculpt(scale=0.36, z_base=3.8, z_peak=6.8, n_s=24, n_u=10).translate([0.0, 1.0, 0.0])
    m = clip_flat_back(m + lotus, z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=24.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 6.2)])
    return _ground_manifold(m, center_xy=True)


def build_c002_p03_orokin_belt_stud() -> mf.Manifold:
    """Orokin Ribbed Belt Stud (Z=0 flat, flush recessed sew-in stitch tunnel)."""
    pts = np.array([[-12.0, -6.0], [0.0, -10.5], [12.0, -6.0], [12.0, 6.0], [0.0, 10.5], [-12.0, 6.0]], dtype=np.float64)
    base = _beveled_poly(pts, z_thick=5.4, bevel=1.35, bot_bevel=0.35, center_peak_add=1.2, name="c002_stud")
    rib = _chamfered_box(18.0, 3.0, 6.8, bevel=0.65, cx=0.0, cy=0.0, z0=0.0)
    bead = make_domed_bead_mm(0.0, 0.0, 2.6, 2.6, z_base=3.0, z_foot=6.2, z_peak=7.6, n_ang=20, n_rad=7)
    m = clip_flat_back(base + rib + bead, z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, 0.0, 0.0, bar_width=3.2, bar_thick=1.3, tunnel_w=2.4, tunnel_h=1.45, pocket_len=2.2, axis="x")
    return _ground_manifold(m, center_xy=True)


def build_c002_p04_umbral_polarity_plaque() -> mf.Manifold:
    """Umbral Polarity Mod Crest Plaque (46x52mm, Z=0 flat, brooch bay + Ø8.2mm magnet)."""
    m = make_chamfered_faction_badge(46.0, 52.0, shape="shield", z_thick=6.4, recess_depth=1.8, emblem_style="blank", mount="none")
    # Iconic Umbral Y-fork polarity glyph built from swept beveled bars + center gem!
    stem = _beveled_bar_2d((0.0, -15.0), (0.0, 2.0), width=5.0, z_thick=3.4, bevel=0.75, z_base=4.2)
    arm_r = _beveled_bar_2d((0.0, 0.0), (11.5, 13.5), width=4.6, z_thick=3.4, bevel=0.75, z_base=4.2)
    halo = _beveled_bar_2d((-9.0, 15.5), (9.0, 15.5), width=3.4, z_thick=3.0, bevel=0.6, z_base=4.2)
    gem = make_faceted_diamond_gem_mm(0.0, 6.5, 3.8, 5.2, z_base=4.2, z_girdle=7.0, z_apex=8.8)
    full = clip_flat_back(m + stem + mirror_x_union(arm_r) + halo + gem, z_min=0.0)
    full = add_flat_brooch_rig_mm(full, brooch_xy=(0.0, 0.0), brooch_len=26.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])
    return _ground_manifold(full, center_xy=True)


def build_c002_p05_prime_gauntlet_plate() -> mf.Manifold:
    """Orokin Prime Forearm Gauntlet Trim Plate (58x30mm, Z=0 flat, twin flush stitch tunnels)."""
    pts = np.array([
        [-29.0, -10.0], [-14.0, -15.0], [14.0, -15.0], [29.0, -10.0],
        [29.0, 10.0], [14.0, 15.0], [-14.0, 15.0], [-29.0, 10.0],
    ], dtype=np.float64)
    body = _beveled_poly(pts, z_thick=6.4, bevel=1.5, bot_bevel=0.35, name="c002_gauntlet")
    ridge = _chamfered_box(42.0, 6.2, 2.4, bevel=0.65, cx=0.0, cy=0.0, z0=5.6)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.6, 8.2, z_base=4.0, z_girdle=7.4, z_apex=9.4)
    rivs = mirror_x_union(make_domed_bead_mm(20.0, 0.0, 2.5, 2.5, z_base=4.0, z_foot=6.2, z_peak=7.8, n_ang=18, n_rad=6))
    m = clip_flat_back(body + ridge + gem + rivs, z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, -14.0, 0.0, bar_width=3.2, bar_thick=1.3, tunnel_w=2.4, tunnel_h=1.45, pocket_len=2.2, axis="y")
    m = apply_recessed_stitch_tunnel(m, 14.0, 0.0, bar_width=3.2, bar_thick=1.3, tunnel_w=2.4, tunnel_h=1.45, pocket_len=2.2, axis="y")
    return _ground_manifold(m, center_xy=True)


# ===========================================================================
# 4. C003 — ARTHUR & THE HEX — WARFRAME: 1999 (Warframe)
# ===========================================================================
def build_c003_h01_hollvania_comms_cuff() -> mf.Manifold:
    """Asymmetrical 1999 Retro-Tech Pager & Dual-Antenna Forearm Wrist-Deck (flat Z=0, dual 25mm forearm strap tunnels!)."""
    parts: list[mf.Manifold] = []
    cuts: list[mf.Manifold] = []

    # 1. Tall asymmetrical retro-1999 Höllvania Kinepage wrist-deck chassis (68 x 96 x 14.5 mm)
    # Asymmetric notched right control bay & raised top-left radio transceiver pod!
    deck_pts = np.array([
        [-32.0, -48.0], [26.0, -48.0], [34.0, -40.0], [34.0, 14.0],
        [27.0, 22.0], [27.0, 44.0], [20.0, 50.0], [-28.0, 50.0],
        [-34.0, 44.0], [-34.0, -42.0],
    ], dtype=np.float64)
    chassis = _beveled_poly(deck_pts, z_thick=14.2, bevel=2.0, bot_bevel=0.5, name="c003_pager_chassis")
    parts.append(chassis)

    # 2. Twin projecting stepped rubberized stubby radio antennas jutting from top-left (+Y, asymmetric!)
    ant_main_prof = np.array([
        [0.0, 0.0], [6.4, 0.0], [6.4, 5.0], [5.0, 6.2], [5.0, 18.0],
        [4.0, 20.0], [4.0, 28.0], [3.2, 31.0], [0.0, 31.0],
    ], dtype=np.float64)
    ant_main = mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(ant_main_prof)]), circular_segments=36).rotate([-90.0, 0.0, 0.0]).translate([-21.0, 47.0, 7.6])
    ant_sub_prof = np.array([
        [0.0, 0.0], [4.8, 0.0], [4.8, 4.0], [3.8, 5.2], [3.8, 15.0], [2.8, 17.5], [0.0, 17.5],
    ], dtype=np.float64)
    ant_sub = mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(ant_sub_prof)]), circular_segments=32).rotate([-90.0, 0.0, 0.0]).translate([-6.5, 47.0, 7.2])
    # Flat bed support ribs under antennas so both print cleanly on Z=0 with ZERO supports!
    ant_bed_1 = _chamfered_box(8.8, 30.0, 7.6, bevel=1.0, cx=-21.0, cy=61.0, z0=0.0)
    ant_bed_2 = _chamfered_box(6.6, 17.0, 7.2, bevel=0.9, cx=-6.5, cy=54.5, z0=0.0)
    parts.extend([ant_main, ant_sub, ant_bed_1, ant_bed_2])

    # 3. Recessed chamfered CRT pager display hood on upper-center + angled glare visor brow
    crt_hood = _chamfered_box(48.0, 34.0, 5.2, bevel=1.4, cx=-2.0, cy=22.0, z0=12.4)
    crt_screen = _chamfered_box(38.0, 23.0, 3.8, bevel=0.65, cx=-2.0, cy=22.0, z0=14.6)
    parts.append(crt_hood)
    cuts.append(crt_screen)
    # Embossed retro "99" frequency stamp right inside top bezel margin
    txt99 = _extrude_text_manifold("99", font_size=7.0, z_height=1.6, max_w=16.0, max_h=7.2, z_base=14.0, cx=13.5, cy=42.0)
    parts.append(txt99)

    # 4. Asymmetrical 3x4 tactile rubberized pager keypad block (lower-left) + louvered speaker grille (lower-right)
    key_well = _chamfered_box(32.0, 36.0, 2.2, bevel=0.4, cx=-10.0, cy=-20.0, z0=12.6)
    cuts.append(key_well)
    for kx in (-20.0, -10.0, 0.0):
        for ky in (-33.0, -24.5, -16.0, -7.5):
            parts.append(_chamfered_box(6.8, 5.2, 2.8, bevel=0.55, cx=kx, cy=ky, z0=12.2))

    # Speaker louver vents & LED status pips on lower-right control strip
    for sy in (-32.0, -26.5, -21.0, -15.5, -10.0):
        cuts.append(_chamfered_box(13.0, 2.2, 2.6, bevel=0.35, cx=19.5, cy=sy, z0=12.4))
    for iy in (-3.0, 3.5):
        parts.append(make_domed_bead_mm(19.5, iy, 2.4, 2.4, z_base=11.0, z_foot=14.0, z_peak=16.0, n_ang=20, n_rad=7))

    # 5. Protruding right-edge knurled frequency thumbwheel dial (+X) & corner hex bolts
    thumb_g = _gear_polygon(16, 7.6, 9.0, tooth_frac=0.46)
    thumb_wheel = _beveled_poly(thumb_g, z_thick=8.4, bevel=0.7, z_base=2.8, name="c003_thumbwheel").translate([33.5, -4.0, 0.0])
    thumb_cap = make_domed_bead_mm(33.5, -4.0, 4.4, 4.4, z_base=9.0, z_foot=11.0, z_peak=13.0, n_ang=20, n_rad=7)
    bolts = [
        _hex_bolt_boss(bx, by, 2.3, 10.0, 15.2)
        for (bx, by) in [(-27.0, 43.0), (-27.0, -41.0), (26.0, -41.0), (20.0, 43.0)]
    ]
    parts.extend([thumb_wheel, thumb_cap] + bolts)

    body = clip_flat_back(union_all(parts) - union_all(cuts), z_min=0.0)

    # 6. Twin flush Z=0 25mm forearm webbing strap pass-through tunnels running horizontally along X (0 supports!)
    prof_tun = np.array([[-13.5, 1.8], [13.5, 1.8], [13.5, 5.0], [10.8, 7.6], [-10.8, 7.6], [-13.5, 5.0]], dtype=np.float64)
    tun_top = mf.Manifold.extrude(mf.CrossSection([_ensure_ccw(prof_tun)]), 78.0).translate([0.0, 0.0, -39.0]).rotate([0.0, 90.0, 0.0]).translate([0.0, 22.0, 0.0])
    tun_bot = mf.Manifold.extrude(mf.CrossSection([_ensure_ccw(prof_tun)]), 78.0).translate([0.0, 0.0, -39.0]).rotate([0.0, 90.0, 0.0]).translate([0.0, -24.0, 0.0])
    m = body - (tun_top + tun_bot)
    m = apply_magnet_pocket(m, 0.0, 0.0, dia=8.2, depth=2.0)
    return _ground_manifold(m, center_xy=True)


def build_c003_h02_the_hex_badge() -> mf.Manifold:
    """The Hex Chamfered 6-Segment Faction Chest Badge (Z=0 flat, brooch bay + twin Ø8x2 magnets)."""
    r_o = 38.0
    ang6 = np.linspace(0.0, 2.0 * math.pi, 6, endpoint=False) + math.pi / 2.0
    hex_o = np.column_stack([r_o * np.cos(ang6), r_o * np.sin(ang6)])
    base = _beveled_poly(hex_o, z_thick=7.4, bevel=1.8, bot_bevel=0.45, name="hex_base")
    # Recessed circular enamel trough inside the hex frame
    trough = mf.Manifold.cylinder(3.2, 29.0, 30.2, circular_segments=60).translate([0.0, 0.0, 4.4])
    body = base - trough

    # 6 individually sculpted beveled trapezoidal Hex Syndicate segments radiating cleanly!
    segs: list[mf.Manifold] = []
    for k in range(6):
        a_mid = math.radians(k * 60.0 + 30.0)
        da_o = math.radians(21.5)
        da_i = math.radians(17.5)
        r0, r1 = 12.2, 26.8
        pts = np.array([
            [r0 * math.cos(a_mid - da_i), r0 * math.sin(a_mid - da_i)],
            [r1 * math.cos(a_mid - da_o), r1 * math.sin(a_mid - da_o)],
            [r1 * math.cos(a_mid + da_o), r1 * math.sin(a_mid + da_o)],
            [r0 * math.cos(a_mid + da_i), r0 * math.sin(a_mid + da_i)],
        ], dtype=np.float64)
        segs.append(_beveled_poly(pts, z_thick=4.2, bevel=0.95, z_base=3.8, bot_bevel=0.0, center_peak_add=0.45, name=f"hex_seg_{k}"))

    # Raised central chamfered inner hexagon core + stepped revolved inner ring + faceted gem + 6 corner hex bolts + 12 domed studs!
    hex_c = np.column_stack([9.8 * np.cos(ang6), 9.8 * np.sin(ang6)])
    core = _beveled_poly(hex_c, z_thick=4.6, bevel=1.1, z_base=3.8, bot_bevel=0.0, name="hex_core")
    inner_ring = _revolved_stepped_disc(r_outer=11.4, z_total=8.2, z_floor=6.8, rim_w=2.0, n_seg=48)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.6, 5.4, z_base=6.0, z_girdle=8.4, z_apex=10.6)
    bolts = [_hex_bolt_boss(32.5 * math.cos(a), 32.5 * math.sin(a), 2.3, 4.0, 7.9) for a in ang6]
    pearls = [
        make_domed_bead_mm(20.0 * math.cos(math.radians(k * 60.0 + 30.0)), 20.0 * math.sin(math.radians(k * 60.0 + 30.0)), 2.3, 2.3, z_base=6.0, z_foot=7.8, z_peak=9.4, n_ang=24, n_rad=8)
        for k in range(6)
    ] + [
        make_domed_bead_mm(29.8 * math.cos(math.radians(k * 60.0 + 30.0)), 29.8 * math.sin(math.radians(k * 60.0 + 30.0)), 1.9, 1.9, z_base=4.2, z_foot=7.0, z_peak=8.5, n_ang=20, n_rad=7)
        for k in range(6)
    ]

    m = clip_flat_back(union_all([body, core, inner_ring, gem] + segs + bolts + pearls), z_min=0.0)
    m = add_flat_brooch_rig_mm(
        m, brooch_xy=(0.0, 0.0), brooch_len=32.5, brooch_axis="x",
        magnets_xy=[(-18.0, 0.0, 8.2), (18.0, 0.0, 8.2)],
    )
    return _ground_manifold(m, center_xy=True)


def build_c003_h03_hollvania_cobra_buckle() -> mf.Manifold:
    """Hollvania Retro-Tech Belt Cobra Buckle (38mm webbing, embossed '1999', 2 knurled dials)."""
    base = make_tactical_qr_buckle(webbing_w_mm=38.0, style="cobra", z_thick=9.2, part="frame_onepiece")
    # Customize with stepped 1999 tactical bridge armor plate, embossed "1999" numerals, and twin rotary locking dials!
    armor = _chamfered_box(36.0, 17.5, 3.2, bevel=0.85, cx=0.0, cy=-1.5, z0=7.4)
    bay = _chamfered_box(30.0, 12.2, 1.8, bevel=0.4, cx=0.0, cy=-1.5, z0=9.4)
    txt = _extrude_text_manifold("1999", font_size=10.5, z_height=2.2, max_w=27.0, max_h=10.0, z_base=9.0, cx=0.0, cy=-1.5)
    dials = mirror_x_union(
        _beveled_poly(_gear_polygon(12, 4.2, 5.1, tooth_frac=0.46), z_thick=3.2, bevel=0.45, z_base=7.6, name="c003_dial")
        .translate([21.5, -1.5, 0.0])
        + make_domed_bead_mm(21.5, -1.5, 2.2, 2.2, z_base=9.0, z_foot=10.6, z_peak=11.8, n_ang=18, n_rad=6)
    )
    m = clip_flat_back((base + armor - bay) + txt + dials, z_min=0.0)
    m = apply_magnet_pocket(m, 0.0, -1.5, dia=8.2, depth=2.0)
    return _ground_manifold(m, center_xy=True)


def build_c003_p01_1999_dog_tags() -> mf.Manifold:
    """1999 Military Dog Tags (Z=0 flat, embossed '99' stencil + chain eyelet)."""
    base = make_dog_tag_or_keychain_fob(w_mm=29.0, h_mm=49.0, style="dog_tag", z_thick=4.2)
    txt = _extrude_text_manifold("99", font_size=11.0, z_height=1.5, max_w=17.0, max_h=12.0, z_base=2.8, cx=0.0, cy=9.0)
    return _ground_manifold(clip_flat_back(base + txt, z_min=0.0), center_xy=True)


def build_c003_p02_lanyard_id_holder() -> mf.Manifold:
    """Tactical Lanyard ID Card Holder (CR80 54x86mm vertical, Hex header boss)."""
    base = make_tactical_id_card_holder(card_w_mm=54.0, card_h_mm=86.0, orientation="vertical", bevel_style="hex_tech")
    bb = base.bounding_box()
    ang6 = np.linspace(0.0, 2.0 * math.pi, 6, endpoint=False)
    mini_hex = _beveled_poly(np.column_stack([5.2 * np.cos(ang6), 5.2 * np.sin(ang6)]), z_thick=2.2, bevel=0.5, z_base=4.8, name="id_hex")
    bosses = mirror_x_union(mini_hex.translate([21.5, bb[4] - 7.0, 0.0]))
    return _ground_manifold(clip_flat_back(base + bosses, z_min=0.0), center_xy=True)


def build_c003_p03_radio_zip_pull() -> mf.Manifold:
    """1999 Radio Zip-Pull (Z=0 flat, knurled thumb pad + reinforced eyelet)."""
    base = make_dog_tag_or_keychain_fob(w_mm=20.0, h_mm=38.0, style="zip_pull", z_thick=4.4)
    dial = make_domed_bead_mm(0.0, -11.5, 3.0, 3.0, z_base=2.4, z_foot=4.2, z_peak=5.6, n_ang=20, n_rad=6)
    return _ground_manifold(clip_flat_back(base + dial, z_min=0.0), center_xy=True)


def build_c003_p04_1999_cassette_charm() -> mf.Manifold:
    """Hollvania 1999 Cassette-Tape Belt Charm (52x34mm, Z=0 flat, retro tape reels + twin Ø6.2mm magnets)."""
    base = make_dog_tag_or_keychain_fob(w_mm=50.0, h_mm=34.0, style="cassette", z_thick=6.2)
    m = apply_magnet_pocket(base, -12.0, 0.0, dia=6.2, depth=1.9)
    m = apply_magnet_pocket(m, 12.0, 0.0, dia=6.2, depth=1.9)
    return _ground_manifold(m, center_xy=True)


def build_c003_p05_protoframe_patch() -> mf.Manifold:
    """Protoframe Tactical Shoulder Patch Plaque (54x44mm, Z=0 flat, brooch bay + Ø8.2mm magnet)."""
    m = make_chamfered_faction_badge(54.0, 44.0, shape="rect_chamfer", z_thick=6.4, recess_depth=1.8, emblem_style="chevron", mount="brooch_magnet")
    return _ground_manifold(m, center_xy=True)


# ===========================================================================
# 5. C004 — OPERATOR & DRIFTER (Warframe)
# ===========================================================================
def build_c004_h01_kiteer_diadem() -> mf.Manifold:
    """Curved Orokin Ki'Teer Facial Diadem Headband (adult brow wrap, 3 underside bridges)."""
    parts: list[mf.Manifold] = []

    # 1. Iconic sharp geometric Ki'Teer chevron temple wings sweeping symmetrically across brow
    wing_L = np.array([
        [6.0, 4.0], [22.0, 18.0], [46.0, 22.0], [68.0, 12.0], [82.0, -4.0],
    ], dtype=np.float64)
    wing_R = np.array([
        [8.0, -4.0], [24.0, 9.0], [44.0, 14.0], [64.0, 5.0], [78.0, -8.0],
    ], dtype=np.float64)
    wing_r = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            wing_L, wing_R,
            prof_acanthus_blade(z_foot_L=1.8, z_foot_R=1.8, z_peak_fn=lambda s: 6.2 - 1.2 * s, ridge_u=0.45),
            n_s=64, n_u=22, z_base=-1.0, min_tip_w_mm=1.6, name="kiteer_wing_r",
        )
    )
    # Upper parallel Ki'Teer angular fin arc
    up_L = np.array([[10.0, 16.0], [28.0, 30.0], [50.0, 32.0], [66.0, 20.0]], dtype=np.float64)
    up_R = np.array([[12.0, 11.5], [28.0, 24.0], [48.0, 26.0], [63.0, 15.5]], dtype=np.float64)
    up_r = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            up_L, up_R, prof_baroque_keel(z_foot=1.8, z_peak_fn=5.8, sharpness=0.72),
            n_s=48, n_u=18, z_base=-1.0, min_tip_w_mm=1.4, name="kiteer_up_r",
        )
    )
    struts_r = union_all([
        _beveled_bar_2d((26.0, 13.0), (28.0, 26.0), width=4.0, z_thick=4.8, bevel=0.75),
        _beveled_bar_2d((48.0, 16.5), (49.0, 28.0), width=3.8, z_thick=4.6, bevel=0.7),
        make_faceted_diamond_gem_mm(38.0, 21.0, 4.2, 6.2, z_base=0.0, z_girdle=4.4, z_apex=6.8),
        make_domed_bead_mm(62.0, 12.0, 2.6, 2.6, z_base=0.0, z_foot=3.4, z_peak=6.4, n_ang=20, n_rad=7),
    ])
    parts.append(mirror_x_union(wing_r + up_r + struts_r))

    # 2. Iconic Ki'Teer stepped geometric diamond nose-bridge crown centerpiece!
    c_bez = make_beveled_diamond_bezel_mm(0.0, 6.0, 13.5, 22.0, 9.6, 16.0, 5.6, 9.6, z_base=0.0, z_skirt=2.4, z_ridge=7.6, z_groove=4.2)
    c_gem = make_faceted_diamond_gem_mm(0.0, 6.0, 5.4, 9.2, z_base=2.6, z_girdle=6.2, z_apex=9.8)
    top_crown = make_faceted_diamond_gem_mm(0.0, 30.0, 6.2, 9.5, z_base=0.0, z_girdle=4.8, z_apex=7.6)
    tie_c = _beveled_bar_2d((0.0, 14.0), (0.0, 29.0), width=5.6, z_thick=5.2, bevel=0.8)
    parts.extend([c_bez, c_gem, top_crown, tie_c])

    flat = clip_flat_back_mm(union_all(parts))
    brs = [
        _make_clean_underside_bridge(0.0, 8.0, tun_w=10.4, tun_h=2.6, length=8.8, axis="y", base_embed=1.5),
        _make_clean_underside_bridge(-48.0, 16.0, tun_w=10.4, tun_h=2.6, length=8.8, axis="y", base_embed=1.5),
        _make_clean_underside_bridge(48.0, 16.0, tun_w=10.4, tun_h=2.6, length=8.8, axis="y", base_embed=1.5),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=80.0, r_vert=132.0, bridges=None, max_edge_mm=2.2)


def build_c004_h02_orokin_ear_cuff() -> mf.Manifold:
    """Curved Orokin Acoustic Ear-Cuff Pendant (helix-contoured, 2 underside ear-clip loops)."""
    parts: list[mf.Manifold] = []

    # Sweeping vertical C-curve ear-helix Orokin spine rail
    spine_L = np.array([
        [6.0, 36.0], [-6.0, 26.0], [-12.0, 8.0], [-10.0, -14.0], [-2.0, -32.0],
    ], dtype=np.float64)
    spine_R = np.array([
        [10.0, 32.0], [1.5, 22.0], [-3.0, 8.0], [-2.0, -12.0], [5.0, -30.0],
    ], dtype=np.float64)
    spine = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            spine_L, spine_R,
            prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.8, z_rim_out=6.0, z_floor=4.2),
            n_s=64, n_u=22, z_base=-1.0, min_tip_w_mm=1.6, name="earcuff_spine",
        )
    )
    parts.append(spine)

    # 3 swept tiered Orokin acoustic vane fins flaring backward (+X)
    vane_specs = [
        ([(0.0, 20.0), (14.0, 24.0), (26.0, 29.0)], [(0.0, 13.5), (12.0, 17.5), (24.0, 24.5)]),
        ([(-2.0, 6.0), (12.0, 8.0), (24.0, 11.5)], [(-2.0, -0.5), (11.0, 2.0), (22.0, 7.0)]),
        ([(-1.0, -8.0), (10.0, -8.0), (20.0, -5.0)], [(-1.0, -14.0), (9.0, -13.5), (18.0, -9.0)]),
    ]
    for idx, (vL, vR) in enumerate(vane_specs):
        vane = clip_flat_back_mm(
            build_sculpted_ribbon_mm(
                vL, vR, prof_acanthus_blade(z_foot_L=1.8, z_foot_R=1.8, z_peak_fn=6.2 - 0.4 * idx, ridge_u=0.44),
                n_s=44, n_u=18, z_base=-1.0, min_tip_w_mm=1.4, name=f"ear_vane_{idx}",
            )
        )
        parts.append(vane)

    # Central acoustic diamond node bezel + lower dangling Orokin spire + domed pearls
    bez = make_beveled_diamond_bezel_mm(-6.0, 6.0, 7.6, 11.0, 5.2, 7.6, 2.8, 4.4, z_base=0.0, z_skirt=2.2, z_ridge=6.8, z_groove=4.0)
    gem = make_faceted_diamond_gem_mm(-6.0, 6.0, 2.7, 4.2, z_base=2.2, z_girdle=5.2, z_apex=8.2)
    drop = make_faceted_diamond_gem_mm(2.0, -35.0, 5.2, 9.5, z_base=0.0, z_girdle=4.6, z_apex=7.4)
    pearls = [
        make_domed_bead_mm(px, py, 2.3, 2.3, z_base=0.0, z_foot=3.2, z_peak=6.4, n_ang=20, n_rad=7)
        for px, py in [(12.0, 21.0), (10.0, 5.0), (8.5, -10.5)]
    ]
    parts.extend([bez, gem, drop] + pearls)

    flat = clip_flat_back_mm(union_all(parts))
    brs = [
        _make_clean_underside_bridge(-6.0, 18.0, tun_w=7.2, tun_h=2.4, length=7.8, axis="x", base_embed=1.4),
        _make_clean_underside_bridge(-4.0, -14.0, tun_w=7.2, tun_h=2.4, length=7.8, axis="x", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=68.0, r_vert=95.0, bridges=None, max_edge_mm=2.0)


def build_c004_h03_zariman_focus_medallion() -> mf.Manifold:
    """Zariman / Focus-School Faceted Chest Medallion (Z=0 flat, brooch bay + Ø8x2 magnet + bail)."""
    r_o = 36.0
    base = _revolved_stepped_disc(r_outer=r_o, z_total=7.4, z_floor=3.8, rim_w=5.4, n_seg=72)
    # 12 radial Zariman compass tick inlays + 8 domed Orokin studs around stepped bezel
    ticks = [
        _chamfered_box(4.6, 1.8, 1.8, bevel=0.35, cx=26.0, cy=0.0, z0=3.4).rotate([0.0, 0.0, k * 30.0])
        for k in range(12)
    ]
    studs = [
        make_domed_bead_mm(33.2 * math.cos(math.radians(k * 45.0)), 33.2 * math.sin(math.radians(k * 45.0)), 2.2, 2.2, z_base=3.0, z_foot=6.8, z_peak=8.4, n_ang=20, n_rad=7)
        for k in range(8)
    ]

    # Sculpted soaring Madurai/Tenno Focus-School winged flame emblem inside the medallion!
    w1_L = np.array([[2.0, -16.0], [8.5, -6.0], [18.5, 4.0], [23.5, 16.0]], dtype=np.float64)
    w1_R = np.array([[6.5, -18.0], [15.0, -8.5], [24.0, 0.5], [25.5, 14.5]], dtype=np.float64)
    wing_r = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            w1_L, w1_R, prof_acanthus_blade(z_foot_L=3.6, z_foot_R=3.6, z_peak_fn=8.8, ridge_u=0.45),
            n_s=48, n_u=18, z_base=2.8, min_tip_w_mm=1.2, name="focus_wing",
        )
    )
    w2_L = np.array([[2.0, -8.0], [7.0, 4.0], [13.0, 16.0], [14.5, 24.0]], dtype=np.float64)
    w2_R = np.array([[6.0, -9.5], [12.5, 2.0], [17.5, 13.5], [16.5, 22.5]], dtype=np.float64)
    inner_r = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            w2_L, w2_R, prof_baroque_keel(z_foot=3.6, z_peak_fn=8.6, sharpness=0.65),
            n_s=44, n_u=18, z_base=2.8, min_tip_w_mm=1.1, name="focus_inner",
        )
    )
    # Central Focus spire & tall faceted Void crystal bezel + top chain bail
    spire = make_orthogonal_4pt_star_mm(0.0, 2.0, 9.0, 24.0, 20.0, 3.8, 3.8, z_base=2.8, z_skirt=4.8, z_valley=7.0, z_apex=9.8)
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 8.8, 12.2, 6.2, 8.8, 3.4, 5.2, z_base=3.0, z_skirt=5.0, z_ridge=9.2, z_groove=6.0)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 3.2, 5.0, z_base=4.8, z_girdle=7.8, z_apex=10.8)
    bail = make_jump_ring_eyelet(0.0, r_o + 3.2, outer_r=5.8, hole_r=2.7, z_base=0.0, z_top=5.4, bevel=0.8, n_seg=36)

    m = clip_flat_back(union_all([base, mirror_x_union(wing_r + inner_r), spire, bez, gem, bail] + ticks + studs), z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=30.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])
    return _ground_manifold(m, center_xy=True)


def build_c004_h04_operator_void_amp_cuff() -> mf.Manifold:
    """Openwork Swept Orokin Filigree Crescent-Prism Void Amp Frame (curved outer-wrist skeletal crescent, 2 elastic bridges!)."""
    parts: list[mf.Manifold] = []

    # 1. Sweeping asymmetrical outer Orokin crescent-blade skeletal wing enclosing a WIDE OPEN central void window!
    outer_L = np.array([
        [-42.0, -52.0], [-58.0, -18.0], [-52.0, 20.0], [-24.0, 52.0], [18.0, 68.0],
    ], dtype=np.float64)
    outer_R = np.array([
        [-30.0, -56.0], [-42.0, -22.0], [-38.0, 14.0], [-14.0, 42.0], [22.0, 63.0],
    ], dtype=np.float64)
    wing_outer = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            outer_L, outer_R,
            prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.2, z_peak_fn=lambda s: 8.6 + 1.8 * math.sin(s * math.pi), ridge_u=0.42),
            n_s=72, n_u=22, z_base=-1.0, min_tip_w_mm=2.2, name="amp_crescent_out",
        )
    )
    parts.append(wing_outer)

    # 2. Sweeping opposite inner concave-fluted Orokin structural rail framing the pierced window!
    inner_L = np.array([
        [-34.0, -53.0], [8.0, -54.0], [34.0, -26.0], [36.0, 14.0], [16.0, 58.0],
    ], dtype=np.float64)
    inner_R = np.array([
        [-28.0, -45.0], [4.0, -44.0], [24.0, -22.0], [26.0, 12.0], [10.0, 54.0],
    ], dtype=np.float64)
    wing_inner = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            inner_L, inner_R,
            prof_concave_fluted_band(z_foot=2.0, z_rim_in=7.6, z_rim_out=7.8, z_floor=5.4),
            n_s=72, n_u=22, z_base=-1.0, min_tip_w_mm=2.0, name="amp_crescent_in",
        )
    )
    parts.append(wing_inner)

    # 3. Projecting tapered triangular Void-Prism Emitter muzzle at top (+Y) + tall faceted Void crystal!
    emit_pts = np.array([
        [-14.0, 40.0], [14.0, 44.0], [28.0, 72.0], [18.0, 82.0], [-4.0, 66.0],
    ], dtype=np.float64)
    emitter = _beveled_poly(emit_pts, z_thick=9.2, bevel=2.0, bot_bevel=0.45, center_peak_add=1.2, name="amp_emitter")
    bez = make_beveled_diamond_bezel_mm(12.0, 58.0, 10.5, 16.0, 7.2, 11.2, 4.0, 6.4, z_base=2.0, z_skirt=6.4, z_ridge=12.4, z_groove=8.2, rot_deg=-22.0)
    gem = make_faceted_diamond_gem_mm(12.0, 58.0, 3.8, 6.2, z_base=5.5, z_girdle=9.8, z_apex=13.8, rot_deg=-22.0)
    parts.extend([emitter, bez, gem])

    # 4. Two slender openwork Orokin cross-arch struts & domed Void condenser orbs spanning the crescent!
    parts.append(_beveled_bar_2d((-44.0, -22.0), (26.0, -26.0), width=5.6, z_thick=6.4, bevel=1.0))
    parts.append(_beveled_bar_2d((-42.0, 14.0), (28.0, 12.0), width=5.2, z_thick=6.2, bevel=0.95))
    # Central floating Orokin focus ring suspended cleanly by the two cross-arch struts!
    ang = np.linspace(0.0, 2.0 * math.pi, 44, endpoint=False)
    ro = np.column_stack([-6.0 + 16.0 * np.cos(ang), -5.0 + 16.0 * np.sin(ang)])
    ri = np.column_stack([-6.0 + 10.5 * np.cos(ang), -5.0 + 10.5 * np.sin(ang)])
    focus_ring = make_beveled_frame_ring(ro, 0.5 * (ro + ri), ri, z_base=0.0, z_outer_lip=3.2, z_ridge=8.4, z_inner_lip=3.2, name="amp_focus_ring")
    parts.append(focus_ring)
    # 5 domed Orokin pearl studs at key structural nodes
    for px, py in [(-47.0, -18.0), (-44.0, 16.0), (30.0, -24.0), (31.0, 13.0), (-34.0, -50.0)]:
        parts.append(make_domed_bead_mm(px, py, 3.4, 3.4, z_base=1.0, z_foot=6.4, z_peak=9.8, n_ang=22, n_rad=7))

    flat = clip_flat_back_mm(union_all(parts))
    # 2 hidden underside 14mm elastic wrist/palm bridges tucked cleanly behind solid wing roots!
    brs = [
        _make_clean_underside_bridge(-46.0, -18.0, tun_w=14.0, tun_h=3.0, length=10.5, axis="y", base_embed=1.5),
        _make_clean_underside_bridge(30.0, -18.0, tun_w=14.0, tun_h=3.0, length=10.5, axis="y", base_embed=1.5),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=58.0, r_vert=145.0, bridges=None, max_edge_mm=2.4)


def build_c004_p01_somatics_inlay() -> mf.Manifold:
    """Somatics Temple Inlay Plate (Z=0 flat, spirit-gum / Ø6.2mm magnet recess)."""
    L = np.array([[-20.0, -4.0], [-8.0, 5.5], [8.0, 5.5], [20.0, -4.0]], dtype=np.float64)
    R = np.array([[-18.0, -8.0], [-6.5, 0.0], [6.5, 0.0], [18.0, -8.0]], dtype=np.float64)
    arc = clip_flat_back_mm(build_sculpted_ribbon_mm(L, R, prof_baroque_keel(z_foot=1.6, z_peak_fn=4.2, sharpness=0.68), n_s=40, n_u=16, z_base=-0.6, name="somatic_arc"))
    node = make_faceted_diamond_gem_mm(0.0, 2.2, 4.6, 5.4, z_base=0.0, z_girdle=3.4, z_apex=5.0)
    beads = mirror_x_union(make_domed_bead_mm(12.0, -0.5, 2.0, 2.0, z_base=0.0, z_foot=2.6, z_peak=4.4, n_ang=18, n_rad=6))
    m = clip_flat_back(arc + node + beads, z_min=0.0)
    m = apply_magnet_pocket(m, 0.0, 2.2, dia=6.2, depth=1.6)
    return _ground_manifold(m, center_xy=True)


def build_c004_p02_suit_belt_clasp() -> mf.Manifold:
    """Zariman Suit Belt Clasp (Z=0 flat, twin 25mm webbing slots)."""
    pts = np.array([
        [-21.0, -16.0], [21.0, -16.0], [25.0, -9.0], [25.0, 9.0],
        [21.0, 16.0], [-21.0, 16.0], [-25.0, 9.0], [-25.0, -9.0],
    ], dtype=np.float64)
    body = _beveled_poly(pts, z_thick=7.2, bevel=1.3, bot_bevel=0.35, name="zariman_clasp")
    s1 = _beveled_slot_cutter(5.4, 26.2, 0.0, 7.2, flare=0.8, cx=-15.2, cy=0.0)
    s2 = _beveled_slot_cutter(5.4, 26.2, 0.0, 7.2, flare=0.8, cx=15.2, cy=0.0)
    v_cut = _chamfered_box(13.0, 18.0, 1.8, bevel=0.4, cx=0.0, cy=0.0, z0=6.1)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.2, 6.5, z_base=4.0, z_girdle=6.8, z_apex=8.6)
    return _ground_manifold(clip_flat_back((body - (s1 + s2 + v_cut)) + gem, z_min=0.0), center_xy=True)


def build_c004_p03_operator_collar_pin() -> mf.Manifold:
    """Operator Collar Pin (Z=0 flat, Ø6.2mm magnet pocket + flush stitch tunnel)."""
    pts = np.array([[0.0, 16.5], [-14.0, -12.0], [0.0, -16.0], [14.0, -12.0]], dtype=np.float64)
    body = _beveled_poly(pts, z_thick=5.4, bevel=1.25, bot_bevel=0.35, name="op_collar")
    bay = _beveled_poly(_offset_polygon_inward(pts, 3.8), z_thick=2.0, bevel=0.4, z_base=4.2, bot_bevel=0.0, name="op_bay")
    gem = make_faceted_diamond_gem_mm(0.0, -2.5, 4.4, 6.2, z_base=3.0, z_girdle=5.2, z_apex=7.0)
    m = clip_flat_back((body - bay) + gem, z_min=0.0)
    m = apply_magnet_pocket(m, 0.0, -4.0, dia=6.2, depth=1.9)
    return _ground_manifold(m, center_xy=True)


def build_c004_p04_zariman_100_plaque() -> mf.Manifold:
    """Zariman Ten-Zero '10-0' Hull Plaque (66x48mm, Z=0 flat, brooch bay + Ø8.2mm magnet)."""
    return make_chamfered_faction_badge(66.0, 48.0, shape="rect_chamfer", z_thick=6.6, recess_depth=1.8, emblem_style="numeral", numeral_text="10-0", mount="brooch_magnet")


def build_c004_p05_drifter_cloak_toggle() -> mf.Manifold:
    """Drifter Hood Cloak Toggle Clasp (64x30mm, Z=0 flat, flush stitch tunnel + Ø6.2mm magnet)."""
    bar = _beveled_poly(_stadium_poly(64.0, 20.0, 14), z_thick=6.6, bevel=1.5, bot_bevel=0.35, name="drifter_tog")
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 12.0, 15.0, 8.4, 10.6, 4.6, 6.0, z_base=0.0, z_skirt=3.4, z_ridge=8.2, z_groove=5.4)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.4, 5.8, z_base=3.8, z_girdle=6.8, z_apex=9.4)
    caps = mirror_x_union(make_domed_bead_mm(25.0, 0.0, 4.0, 4.0, z_base=2.5, z_foot=6.2, z_peak=8.2, n_ang=20, n_rad=7))
    m = clip_flat_back(bar + bez + gem + caps, z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, 0.0, 0.0, bar_width=3.6, bar_thick=1.35, tunnel_w=2.6, tunnel_h=1.5, pocket_len=2.6, axis="x")
    return _ground_manifold(m, center_xy=True)


# ===========================================================================
# 6. C005 — TF2 ALL-9 CLASS EMBLEM MASTER BADGE KIT (Team Fortress 2)
#    4 Richly Sculpted Heroes (H01 Spy, H02 Engineer, H03 Pyro, H04 Scout)
#    + 5 Distinct Beveled Standard Badges (P01 Soldier, P02 Demoman,
#      P03 Heavy, P04 Medic, P05 Sniper) — ALL dead-flat Z=0 w/ brooch+magnet!
# ===========================================================================
def _tf2_badge_chassis(r_outer: float, z_total: float, z_floor: float, n_studs: int, stud_style: str = "bead") -> mf.Manifold:
    """Shared stepped TF2 circular patch medallion chassis with perimeter detail studs/bolts."""
    base = _revolved_stepped_disc(r_outer=r_outer, z_total=z_total, z_floor=z_floor, rim_w=5.2 if r_outer >= 30.0 else 4.2, n_seg=72 if r_outer >= 30.0 else 56)
    parts = [base]
    r_stud = r_outer - (2.6 if r_outer >= 30.0 else 2.1)
    for k in range(n_studs):
        a = k * (2.0 * math.pi / n_studs)
        sx, sy = r_stud * math.cos(a), r_stud * math.sin(a)
        if stud_style == "hex_bolt":
            parts.append(_hex_bolt_boss(sx, sy, 1.95, z_floor, z_total + 0.55))
        elif stud_style == "bead":
            parts.append(make_domed_bead_mm(sx, sy, 1.75, 1.75, z_base=z_floor, z_foot=z_total - 0.35, z_peak=z_total + 0.95, n_ang=18, n_rad=6))
        elif stud_style == "tick":
            parts.append(_chamfered_box(3.2, 1.4, 1.4, bevel=0.3, cx=r_stud, cy=0.0, z0=z_total - 0.5).rotate([0.0, 0.0, math.degrees(a)]))
    return union_all(parts)


def _finalize_tf2_badge(m: mf.Manifold, brooch_len: float = 28.0) -> mf.Manifold:
    m = clip_flat_back(m, z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=brooch_len, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])
    return _ground_manifold(m, center_xy=True)


def build_c005_h01_spy_badge() -> mf.Manifold:
    """TF2 Spy Class Emblem Hero Badge (Ø64mm, ski-mask balaclava + diagonal butterfly knife)."""
    z_fl, z_tot = 4.0, 7.6
    chassis = _tf2_badge_chassis(32.0, z_tot, z_fl, n_studs=16, stud_style="bead")

    # Iconic TF2 Spy ski-mask head contour (domed curved crown + neck taper)
    ang = np.linspace(0.0, 2.0 * math.pi, 40, endpoint=False)
    hx = 14.5 * np.cos(ang) * (1.0 - 0.10 * np.sin(ang))
    hy = 17.5 * np.sin(ang) + 1.5
    head = _beveled_poly(np.column_stack([hx, hy]), z_thick=3.8, bevel=1.1, z_base=z_fl - 0.4, bot_bevel=0.0, center_peak_add=0.8, name="spy_mask")
    neck = _chamfered_box(16.0, 8.5, 3.2, bevel=0.8, cx=0.0, cy=-15.5, z0=z_fl - 0.4)
    # Recessed balaclava eye & mouth cutouts (crisp deep paint V-grooves!)
    eye_r = _beveled_poly(_stadium_poly(8.2, 4.4, n_arc=10), z_thick=2.8, bevel=0.45, z_base=z_fl + 1.4, bot_bevel=0.0, name="spy_eye").translate([5.6, 5.2, 0.0])
    mouth = _beveled_poly(_stadium_poly(9.6, 4.0, n_arc=10), z_thick=2.8, bevel=0.45, z_base=z_fl + 1.4, bot_bevel=0.0, name="spy_mouth").translate([0.0, -6.5, 0.0])
    mask = (head + neck) - (mirror_x_union(eye_r) + mouth)

    # Diagonal sculpted French butterfly dagger slashing cleanly across mask!
    bl_L = np.array([[-20.0, -18.0], [-5.0, -5.0], [10.0, 9.0], [21.0, 19.5]], dtype=np.float64)
    bl_R = np.array([[-17.0, -21.0], [-1.0, -9.0], [14.5, 5.5], [22.2, 18.2]], dtype=np.float64)
    dagger = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            bl_L, bl_R, prof_baroque_keel(z_foot=z_fl + 1.0, z_peak_fn=z_tot + 1.8, sharpness=0.72),
            n_s=48, n_u=18, z_base=z_fl - 0.4, min_tip_w_mm=1.2, name="spy_dagger",
        )
    )
    guard = _chamfered_box(12.0, 3.2, 4.2, bevel=0.6, cx=0.0, cy=0.0, z0=z_fl + 0.4).rotate([0.0, 0.0, -45.0]).translate([-9.5, -9.5, 0.0])
    pommel = make_domed_bead_mm(-19.5, -19.5, 2.4, 2.4, z_base=z_fl, z_foot=z_tot - 0.2, z_peak=z_tot + 1.4, n_ang=18, n_rad=6)

    return _finalize_tf2_badge(chassis + mask + dagger + guard + pommel, brooch_len=28.5)


def build_c005_h02_engineer_badge() -> mf.Manifold:
    """TF2 Engineer Class Emblem Hero Badge (Ø64mm, angled open-end wrench + 12 hex nut bosses)."""
    z_fl, z_tot = 4.0, 7.6
    chassis = _tf2_badge_chassis(32.0, z_tot, z_fl, n_studs=12, stud_style="hex_bolt")

    # Sculpted mechanic's open-end wrench centered and rotated at iconic +42 deg!
    shank = _chamfered_box(8.8, 34.0, 4.0, bevel=1.0, cx=0.0, cy=0.0, z0=z_fl - 0.3)
    fuller = _chamfered_box(3.4, 22.0, 1.8, bevel=0.35, cx=0.0, cy=0.0, z0=z_tot - 0.7)
    # Upper C-jaw head (revolved + beveled circular head minus angled hex nut mouth!)
    jaw_disc = mf.Manifold.cylinder(4.4, 11.4, 10.2, circular_segments=40).translate([0.0, 16.5, z_fl - 0.3])
    jaw_cut = _chamfered_box(9.6, 12.0, 6.0, bevel=0.5, cx=0.0, cy=21.5, z0=z_fl - 0.6)
    # Lower box-end ring with recessed 12-point socket hole
    box_disc = mf.Manifold.cylinder(4.2, 8.8, 7.8, circular_segments=36).translate([0.0, -16.5, z_fl - 0.3])
    box_hole = mf.Manifold.cylinder(5.2, 4.4, 4.8, circular_segments=12).translate([0.0, -16.5, z_fl + 0.1])
    # Subtle domed rivet studs on jaw cheeks
    rivs = mirror_x_union(make_domed_bead_mm(7.2, 16.0, 1.6, 1.6, z_base=z_fl + 1.0, z_foot=z_tot + 0.2, z_peak=z_tot + 1.3, n_ang=16, n_rad=6))
    wrench = ((shank - fuller) + (jaw_disc - jaw_cut) + (box_disc - box_hole) + rivs).rotate([0.0, 0.0, -42.0])

    # Subtle background involute gear outline peeking inside bay floor
    bg_gear = _beveled_poly(_gear_polygon(14, 16.0, 19.2, tooth_frac=0.44), z_thick=1.6, bevel=0.35, z_base=z_fl - 0.3, bot_bevel=0.0, name="eng_bg_gear")
    bg_hole = mf.Manifold.cylinder(2.6, 11.5, 11.5, circular_segments=36).translate([0.0, 0.0, z_fl - 0.5])

    return _finalize_tf2_badge(chassis + (bg_gear - bg_hole) + wrench, brooch_len=28.5)


def build_c005_h03_pyro_badge() -> mf.Manifold:
    """TF2 Pyro Class Emblem Hero Badge (Ø64mm, dynamic 5-tongue C^2 roaring flame + ember beads)."""
    z_fl, z_tot = 4.0, 7.6
    chassis = _tf2_badge_chassis(32.0, z_tot, z_fl, n_studs=16, stud_style="bead")

    # Iconic TF2 Pyro licking flame constructed from 4 sweeping C^2 CubicSpline flame ribbons!
    flames: list[mf.Manifold] = []
    # Main towering center-right S-curve flame tongue
    f1_L = np.array([[-9.0, -16.0], [-12.0, -3.0], [-6.0, 9.0], [1.0, 19.0], [5.5, 25.0]], dtype=np.float64)
    f1_R = np.array([[9.0, -16.0], [12.5, -5.0], [9.0, 7.0], [7.0, 17.0], [6.5, 24.5]], dtype=np.float64)
    flames.append(build_sculpted_ribbon_mm(f1_L, f1_R, prof_baroque_keel(z_foot=z_fl + 0.6, z_peak_fn=z_tot + 1.5, sharpness=0.62), n_s=56, n_u=20, z_base=z_fl - 0.4, min_tip_w_mm=1.2, name="pyro_fl_main"))

    # Left curling outer flame tongue
    f2_L = np.array([[-11.0, -14.0], [-19.5, -5.0], [-20.0, 6.0], [-14.0, 16.5]], dtype=np.float64)
    f2_R = np.array([[-4.0, -14.0], [-10.0, -4.0], [-10.5, 5.5], [-12.0, 16.0]], dtype=np.float64)
    flames.append(build_sculpted_ribbon_mm(f2_L, f2_R, prof_acanthus_blade(z_foot_L=z_fl + 0.6, z_foot_R=z_fl + 0.6, z_peak_fn=z_tot + 1.0, ridge_u=0.45), n_s=44, n_u=18, z_base=z_fl - 0.4, min_tip_w_mm=1.1, name="pyro_fl_L"))

    # Right flicking secondary flame lick
    f3_L = np.array([[6.0, -15.0], [13.5, -7.0], [16.5, 2.0], [16.0, 12.0]], dtype=np.float64)
    f3_R = np.array([[12.5, -13.5], [20.5, -4.0], [21.5, 4.5], [17.8, 12.0]], dtype=np.float64)
    flames.append(build_sculpted_ribbon_mm(f3_L, f3_R, prof_acanthus_blade(z_foot_L=z_fl + 0.6, z_foot_R=z_fl + 0.6, z_peak_fn=z_tot + 0.9, ridge_u=0.52), n_s=44, n_u=18, z_base=z_fl - 0.4, min_tip_w_mm=1.1, name="pyro_fl_R"))

    # Recessed inner teardrop heat-core groove + proud domed core ember
    core_cut = _beveled_poly(np.array([[0.0, 2.0], [-5.2, -7.0], [-3.8, -13.5], [0.0, -15.5], [3.8, -13.5], [5.2, -7.0]], dtype=np.float64), z_thick=3.4, bevel=0.55, z_base=z_fl + 2.2, bot_bevel=0.0, name="pyro_core_cut")
    ember = make_domed_bead_mm(0.0, -9.5, 3.2, 4.4, z_base=z_fl + 0.5, z_foot=z_fl + 2.8, z_peak=z_tot + 0.8, n_ang=22, n_rad=8)

    return _finalize_tf2_badge(chassis + (union_all(flames) - core_cut) + ember, brooch_len=28.5)


def build_c005_h04_scout_badge() -> mf.Manifold:
    """TF2 Scout Class Emblem Hero Badge (Ø64mm, 5-feather sculpted Hermes wing + speed grooves)."""
    z_fl, z_tot = 4.0, 7.6
    chassis = _tf2_badge_chassis(32.0, z_tot, z_fl, n_studs=16, stud_style="tick")

    # Iconic TF2 Scout winged speed-shoe / 5-feather Hermes wing fanning cleanly upward & right!
    feathers: list[mf.Manifold] = []
    specs = [
        # (L_pts, R_pts, z_pk)
        ([(-17.0, -10.0), (-4.0, 2.0), (10.0, 14.0), (22.0, 20.5)], [(-14.0, -14.0), (0.0, -3.5), (14.5, 7.5), (23.0, 18.0)], z_tot + 1.5),
        ([(-15.0, -13.0), (-1.0, -4.0), (12.0, 4.5), (22.0, 10.0)], [(-12.0, -16.5), (2.5, -8.5), (15.0, -0.5), (22.5, 7.2)], z_tot + 1.2),
        ([(-13.0, -15.5), (1.0, -9.0), (12.5, -3.5), (20.5, 0.5)], [(-10.0, -18.5), (3.5, -13.0), (14.0, -8.0), (20.8, -2.0)], z_tot + 0.9),
        ([(-10.5, -17.5), (1.0, -13.5), (10.5, -10.5), (16.5, -8.5)], [(-7.5, -20.0), (3.0, -17.0), (11.5, -14.0), (16.8, -10.8)], z_tot + 0.6),
    ]
    for idx, (fL, fR, zpk) in enumerate(specs):
        feathers.append(
            build_sculpted_ribbon_mm(
                fL, fR, prof_acanthus_blade(z_foot_L=z_fl + 0.5, z_foot_R=z_fl + 0.5, z_peak_fn=zpk, ridge_u=0.42),
                n_s=44, n_u=18, z_base=z_fl - 0.4, min_tip_w_mm=1.2, name=f"scout_feather_{idx}",
            )
        )
    # Sculpted curved ankle-wing heel boss uniting all feathers
    heel = make_domed_bead_mm(-13.5, -12.5, 7.2, 6.2, z_base=z_fl - 0.4, z_foot=z_tot - 0.6, z_peak=z_tot + 1.4, n_ang=28, n_rad=9)
    # 3 crisp recessed aerodynamic speed-trail bars behind heel (-X)
    trails = [
        _chamfered_box(9.0 - 1.5 * i, 2.2, 2.0, bevel=0.35, cx=-19.0 + 1.0 * i, cy=3.5 + 4.8 * i, z0=z_fl - 0.2)
        for i in range(3)
    ]
    return _finalize_tf2_badge(chassis + union_all(feathers + trails) + heel, brooch_len=28.5)


def build_c005_p01_soldier_badge() -> mf.Manifold:
    """TF2 Soldier Class Emblem Standard Badge (Ø54mm, angled RPG rocket + tail fins)."""
    z_fl, z_tot = 3.8, 6.8
    chassis = _tf2_badge_chassis(27.0, z_tot, z_fl, n_studs=8, stud_style="bead")
    # Angled rocket body + conical warhead + 3 stabilizer fins
    r_pts = np.array([
        [0.0, 19.5], [-5.4, 9.0], [-5.4, -10.5], [-9.8, -17.0], [-4.5, -17.0],
        [-3.2, -13.5], [3.2, -13.5], [4.5, -17.0], [9.8, -17.0], [5.4, -10.5], [5.4, 9.0],
    ], dtype=np.float64)
    rocket = _beveled_poly(r_pts, z_thick=3.8, bevel=1.1, z_base=z_fl - 0.3, bot_bevel=0.0, center_peak_add=0.7, name="sol_rocket")
    fin_c = _chamfered_box(2.8, 12.0, 4.4, bevel=0.6, cx=0.0, cy=-11.0, z0=z_fl - 0.3)
    band = _chamfered_box(11.4, 2.6, 4.2, bevel=0.5, cx=0.0, cy=7.0, z0=z_fl - 0.3)
    emblem = (rocket + fin_c + band).rotate([0.0, 0.0, -40.0])
    return _finalize_tf2_badge(chassis + emblem, brooch_len=25.0)


def build_c005_p02_demoman_badge() -> mf.Manifold:
    """TF2 Demoman Class Emblem Standard Badge (Ø54mm, round bomb + curved fuse + spark)."""
    z_fl, z_tot = 3.8, 6.8
    chassis = _tf2_badge_chassis(27.0, z_tot, z_fl, n_studs=8, stud_style="hex_bolt")
    bomb = make_domed_bead_mm(-2.5, -4.5, 13.0, 13.0, z_base=z_fl - 0.3, z_foot=z_tot - 0.8, z_peak=z_tot + 2.0, n_ang=32, n_rad=9)
    collar = _chamfered_box(7.2, 5.4, 3.8, bevel=0.65, cx=0.0, cy=0.0, z0=z_fl - 0.2).rotate([0.0, 0.0, -35.0]).translate([6.5, 6.5, 0.0])
    fuse_L = np.array([[7.0, 7.5], [11.5, 13.0], [16.5, 13.5]], dtype=np.float64)
    fuse_R = np.array([[9.5, 5.5], [13.5, 10.5], [17.5, 11.0]], dtype=np.float64)
    fuse = build_sculpted_ribbon_mm(fuse_L, fuse_R, prof_baroque_keel(z_foot=z_fl + 0.5, z_peak_fn=z_tot + 0.4, sharpness=0.5), n_s=24, n_u=12, z_base=z_fl - 0.3, name="demo_fuse")
    spark = make_radial_star_mm(16.5, 12.2, n_points=6, r_outer_even=5.6, r_outer_odd=3.8, r_valley=2.0, z_base=z_fl - 0.2, z_skirt=z_fl + 0.8, z_valley=z_tot - 0.2, z_apex=z_tot + 1.4)
    return _finalize_tf2_badge(chassis + bomb + collar + fuse + spark, brooch_len=25.0)


def build_c005_p03_heavy_badge() -> mf.Manifold:
    """TF2 Heavy Class Emblem Standard Badge (Ø54mm, sculpted clenched heavy fist)."""
    z_fl, z_tot = 3.8, 6.8
    chassis = _tf2_badge_chassis(27.0, z_tot, z_fl, n_studs=8, stud_style="hex_bolt")
    # Palm & forearm cuff
    palm = _beveled_poly(_rounded_rect_poly(24.0, 16.5, 4.0, 5), z_thick=3.8, bevel=0.95, z_base=z_fl - 0.3, bot_bevel=0.0, name="heavy_palm").translate([0.0, -2.5, 0.0])
    cuff = _chamfered_box(16.0, 7.0, 3.4, bevel=0.75, cx=-1.0, cy=-13.8, z0=z_fl - 0.3)
    # 4 heavy articulated finger-knuckle blocks across top
    fingers = [
        _beveled_poly(_rounded_rect_poly(5.4, 10.5, 1.8, 4), z_thick=4.2, bevel=0.75, z_base=z_fl - 0.3, bot_bevel=0.0, name=f"hf_{i}").translate([-9.0 + i * 6.0, 8.2 - (1.2 if i in (0, 3) else 0.0), 0.0])
        for i in range(4)
    ]
    # Clenched angled thumb bar crossing knuckles
    thumb = _beveled_poly(_rounded_rect_poly(14.5, 6.2, 2.2, 4), z_thick=4.6, bevel=0.85, z_base=z_fl - 0.2, bot_bevel=0.0, name="heavy_thumb").rotate([0.0, 0.0, 14.0]).translate([4.5, 1.8, 0.0])
    return _finalize_tf2_badge(chassis + palm + cuff + union_all(fingers) + thumb, brooch_len=25.0)


def build_c005_p04_medic_badge() -> mf.Manifold:
    """TF2 Medic Class Emblem Standard Badge (Ø54mm, chamfered Medic cross w/ V-groove outline)."""
    z_fl, z_tot = 3.8, 6.8
    chassis = _tf2_badge_chassis(27.0, z_tot, z_fl, n_studs=12, stud_style="bead")
    arm_l, arm_w = 17.8, 6.2
    c_pts = np.array([
        [-arm_w, arm_l], [arm_w, arm_l], [arm_w, arm_w], [arm_l, arm_w],
        [arm_l, -arm_w], [arm_w, -arm_w], [arm_w, -arm_l], [-arm_w, -arm_l],
        [-arm_w, -arm_w], [-arm_l, -arm_w], [-arm_l, arm_w], [-arm_w, arm_w],
    ], dtype=np.float64)
    cross = _beveled_poly(c_pts, z_thick=3.9, bevel=0.95, z_base=z_fl - 0.3, bot_bevel=0.0, name="med_cross")
    # Recessed inner cross border trench for razor-sharp two-tone paint edge
    c_in = _offset_polygon_inward(c_pts, 2.6)
    in_cut = _beveled_poly(c_in, z_thick=1.6, bevel=0.35, z_base=z_tot - 0.4, bot_bevel=0.0, name="med_cut")
    center_riv = make_domed_bead_mm(0.0, 0.0, 3.4, 3.4, z_base=z_fl, z_foot=z_tot - 0.2, z_peak=z_tot + 1.2, n_ang=22, n_rad=7)
    return _finalize_tf2_badge(chassis + (cross - in_cut) + center_riv, brooch_len=25.0)


def build_c005_p05_sniper_badge() -> mf.Manifold:
    """TF2 Sniper Class Emblem Standard Badge (Ø54mm, precision scope crosshair reticle)."""
    z_fl, z_tot = 3.8, 6.8
    chassis = _tf2_badge_chassis(27.0, z_tot, z_fl, n_studs=12, stud_style="tick")
    ang = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
    ro = np.column_stack([15.2 * np.cos(ang), 15.2 * np.sin(ang)])
    ri = np.column_stack([11.4 * np.cos(ang), 11.4 * np.sin(ang)])
    ring = make_beveled_frame_ring(ro, 0.5 * (ro + ri), ri, z_base=z_fl - 0.3, z_outer_lip=z_tot - 0.4, z_ridge=z_tot + 0.9, z_inner_lip=z_tot - 0.4, name="snip_ring")
    bars = [
        _chamfered_box(13.5, 3.0, 3.8, bevel=0.6, cx=12.0, cy=0.0, z0=z_fl - 0.3).rotate([0.0, 0.0, deg])
        for deg in (0.0, 90.0, 180.0, 270.0)
    ]
    dot = make_domed_bead_mm(0.0, 0.0, 3.0, 3.0, z_base=z_fl - 0.3, z_foot=z_tot - 0.2, z_peak=z_tot + 1.3, n_ang=22, n_rad=7)
    return _finalize_tf2_badge(chassis + ring + union_all(bars) + dot, brooch_len=25.0)


# ===========================================================================
# 7. C006 — ENGINEER (Team Fortress 2)
# ===========================================================================
def _warp_to_match_visor(addon_flat: mf.Manifold, base_flat_bounds: tuple, r_horiz: float, r_vert: float | None, base_warped_raw_bb: tuple) -> mf.Manifold:
    """Apply identical Parallel-Frame dome warp & grounding offset so custom hardware locks seamlessly onto make_curved_respirator_or_visor()."""
    def warp_fn(v):
        x, y, z = float(v[0]), float(v[1]), float(v[2])
        theta = x / r_horiz
        ct, st = math.cos(theta), math.sin(theta)
        if r_vert is None:
            r = r_horiz + z
            return [r * st, y, r * ct - r_horiz]
        phi = y / r_vert
        cp, sp = math.cos(phi), math.sin(phi)
        r_lat = r_horiz - r_vert * (1.0 - cp)
        return [r_lat * st + z * cp * st, r_vert * sp + z * sp, r_lat * ct - r_horiz + z * cp * ct]

    warped = addon_flat.refine_to_length(2.2).warp(warp_fn)
    tx = -0.5 * (base_warped_raw_bb[0] + base_warped_raw_bb[3])
    ty = -0.5 * (base_warped_raw_bb[1] + base_warped_raw_bb[4])
    tz = -base_warped_raw_bb[2]
    return warped.translate([tx, ty, tz])


def build_c006_h01_engineer_goggles() -> mf.Manifold:
    """Curved Brass Welder/Engineer Aviator Goggles (IPD=64mm, make_curved_respirator_or_visor('biker_goggles') + brass hex nuts & riveted side shields!)."""
    r_h, r_v = 79.0, 132.0
    # Start directly from canonical make_curved_respirator_or_visor("biker_goggles") at IPD = 64 mm!
    base_curved = make_curved_respirator_or_visor(
        style="biker_goggles", arc_w_mm=156.0, h_mm=60.0, r_horiz=r_h, r_vert=r_v, with_rig=True,
    )
    # Build matching brass hex-nut lock rings, riveted louvered side glare-shields, and double-riveted nose strap
    # using the exact same IPD = 64 mm (X = ±32 mm) coordinates before Parallel-Frame wrap!
    ipd_half = 32.0
    r_out = 26.8
    z_cup = 13.5
    addons_r: list[mf.Manifold] = []
    # 6 chunky brass hex nuts around each welder lens barrel
    for deg in range(0, 360, 60):
        a = math.radians(deg)
        addons_r.append(_hex_bolt_boss(ipd_half + (r_out - 1.2) * math.cos(a), (r_out - 1.2) * math.sin(a), 2.5, z_cup - 3.5, z_cup + 1.8))
    # Riveted side welder glare-shield wings with recessed cooling louver vents!
    shield = _chamfered_box(16.0, 26.0, 8.8, bevel=1.35, cx=ipd_half + r_out + 6.0, cy=0.0, z0=0.4)
    vents = union_all([
        _chamfered_box(9.5, 2.2, 3.0, bevel=0.35, cx=ipd_half + r_out + 6.0, cy=vy, z0=7.2)
        for vy in (-6.5, 0.0, 6.5)
    ])
    s_rivs = union_all([
        make_domed_bead_mm(ipd_half + r_out + 12.2, ry, 1.8, 1.8, z_base=5.0, z_foot=8.4, z_peak=9.8, n_ang=16, n_rad=6)
        for ry in (-9.5, 0.0, 9.5)
    ])
    addons_r.append((shield - vents) + s_rivs)
    # Center brass industrial nose-bridge hex bolt + cross-brace bar
    nose_brace = _chamfered_box(22.0, 6.0, 8.6, bevel=1.0, cx=0.0, cy=6.0, z0=1.0)
    nose_bolt = _hex_bolt_boss(0.0, 6.0, 3.2, 5.0, 10.6)
    addons_flat = clip_flat_back_mm(mirror_x_union(union_all(addons_r)) + nose_brace + nose_bolt)

    # Compute exact warp offset from a lightweight probe matching biker_goggles bounds
    # (biker_goggles is centered at X=0, Y in [-28.2, 28.2], Z_bridge_bot = -5.6)
    # Match exact Y/Z grounding offset by evaluating the exact biker_goggles envelope:
    def _wfn(x, y, z):
        th, ph = x / r_h, y / r_v
        ct, st, cp, sp = math.cos(th), math.sin(th), math.cos(ph), math.sin(ph)
        rl = r_h - r_v * (1.0 - cp)
        return (rl * st + z * cp * st, r_v * sp + z * sp, rl * ct - r_h + z * cp * ct)

    # Probe exact min_z & y-center of base_curved via its own bounding box vs unshifted warped box:
    # Since biker_goggles is X-symmetric and Y-symmetric around Y≈0 (barrels ±28.2), align by matching the barrel rim X=±32, Z_max!
    addons_warped = apply_mw99_dome_wrap(addons_flat, r_horiz=r_h, r_vert=r_v, bridges=None, max_edge_mm=2.2)
    bb_b = base_curved.bounding_box()
    bb_a = addons_warped.bounding_box()
    # Align Z so addons sit flush on top of the goggle barrels (barrel front apex is at bb_b[5], hex nuts protrude +1.8mm above!)
    dz_align = (bb_b[5] + 0.8) - bb_a[5]
    dy_align = 0.5 * (bb_b[1] + bb_b[4]) - 0.5 * (bb_a[1] + bb_a[4])
    m = base_curved + addons_warped.translate([0.0, dy_align, dz_align])
    return _ground_manifold(m, center_xy=True)


def build_c006_h02_gunslinger_cuff() -> mf.Manifold:
    """Curved Gunslinger Mechanical Wrist/Knuckle Cuff Plate (1-axis forearm wrap, pistons & gear)."""
    parts: list[mf.Manifold] = []
    cuts: list[mf.Manifold] = []

    # Heavy industrial bionic steel back-of-hand / wrist armor carapace
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-42.0, -40.0], [42.0, -40.0], [52.0, -18.0], [48.0, 26.0],
        [34.0, 42.0], [-34.0, 42.0], [-48.0, 26.0], [-52.0, -18.0],
    ], dtype=np.float64)), max_edge=3.0)
    shell = _beveled_poly(outer, z_thick=7.4, bevel=1.8, bot_bevel=0.45, name="gunslinger_shell")
    parts.append(shell)

    # Cut 3 recessed dorsal hydraulic piston channels FIRST into shell so rods seat deeply into the channel floor!
    for px in (-22.0, 0.0, 22.0):
        cuts.append(_chamfered_box(11.0, 48.0, 3.8, bevel=0.55, cx=px, cy=-6.0, z0=4.6))
    shell_slotted = shell - union_all(cuts)

    # Turned steel hydraulic piston rods & anchor collars seated solidly into Z=4.6 channel floor!
    add_parts: list[mf.Manifold] = [shell_slotted]
    for px in (-22.0, 0.0, 22.0):
        rod = mf.Manifold.cylinder(42.0, 3.6, 3.6, circular_segments=24).rotate([90.0, 0.0, 0.0]).translate([px, 15.0, 6.8])
        collar1 = mf.Manifold.cylinder(7.0, 5.0, 4.6, circular_segments=24).rotate([90.0, 0.0, 0.0]).translate([px, 14.0, 6.8])
        collar2 = mf.Manifold.cylinder(7.0, 5.0, 4.6, circular_segments=24).rotate([90.0, 0.0, 0.0]).translate([px, -16.0, 6.8])
        add_parts.extend([rod, collar1, collar2])

    # Exposed brass knuckle gear wheel + 4 knuckle armor bumper domes + 6 hex bolts!
    kn_gear = _beveled_poly(_gear_polygon(14, 10.2, 12.2, tooth_frac=0.46), z_thick=4.6, bevel=0.55, z_base=5.4, name="gs_gear").translate([0.0, 26.0, 0.0])
    kn_hub = make_domed_bead_mm(0.0, 26.0, 5.2, 5.2, z_base=8.0, z_foot=9.6, z_peak=11.4, n_ang=22, n_rad=7)
    kn_studs = union_all([
        _hex_bolt_boss(sx * x, y, 2.5, 4.5, 8.8)
        for sx in (-1.0, 1.0) for (x, y) in [(36.0, 24.0), (41.0, 0.0), (34.0, -28.0)]
    ])
    add_parts.extend([kn_gear, kn_hub, kn_studs])

    flat = clip_flat_back_mm(union_all(add_parts))
    brs = [
        _make_clean_underside_bridge(-36.0, -8.0, tun_w=20.0, tun_h=3.2, length=12.0, axis="y", base_embed=1.6),
        _make_clean_underside_bridge(36.0, -8.0, tun_w=20.0, tun_h=3.2, length=12.0, axis="y", base_embed=1.6),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=45.0, r_vert=None, bridges=None, max_edge_mm=2.2)


def build_c006_h03_mannco_belt_buckle() -> mf.Manifold:
    """Mann Co. Industrial Tool-Belt Buckle (Z=0 flat, 38mm dual webbing slots + brass gear + 'MANN CO')."""
    outer = _rounded_rect_poly(88.0, 60.0, 12.0, n_arc=8)
    base = _beveled_poly(outer, z_thick=9.2, bevel=2.0, bot_bevel=0.45, name="mannco_base")
    # Recessed enamel bay + twin 38mm vertical belt webbing slots on left & right flanks!
    inner = _rounded_rect_poly(54.0, 44.0, 6.0, n_arc=6)
    bay_cut = _beveled_poly(inner, z_thick=3.2, bevel=0.65, z_base=6.6, bot_bevel=0.0, name="mannco_bay")
    s_l = _beveled_slot_cutter(6.0, 40.0, 0.0, 9.2, flare=0.9, cx=-35.0, cy=0.0)
    s_r = _beveled_slot_cutter(6.0, 40.0, 0.0, 9.2, flare=0.9, cx=35.0, cy=0.0)

    # Raised industrial brass gear backdrop + bold "MANN CO" extruded text + 8 brass perimeter rivets!
    gear = _beveled_poly(_gear_polygon(16, 13.5, 16.5, tooth_frac=0.46), z_thick=2.4, bevel=0.45, z_base=6.2, bot_bevel=0.0, name="mc_gear")
    gear_h = mf.Manifold.cylinder(3.4, 8.6, 8.6, circular_segments=32).translate([0.0, 0.0, 6.0])
    banner = _chamfered_box(48.0, 15.5, 3.2, bevel=0.65, cx=0.0, cy=0.0, z0=6.4)
    txt = _extrude_text_manifold("MANN CO", font_size=9.5, z_height=2.0, max_w=42.0, max_h=10.5, z_base=9.2, cx=0.0, cy=0.0)
    rivs = [
        make_domed_bead_mm(sx * rx, sy * ry, 2.3, 2.3, z_base=6.0, z_foot=8.8, z_peak=10.4, n_ang=18, n_rad=6)
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0) for (rx, ry) in [(25.5, 23.5), (12.0, 25.2)]
    ]
    m = clip_flat_back((base - (bay_cut + s_l + s_r)) + (gear - gear_h) + banner + txt + union_all(rivs), z_min=0.0)
    m = apply_magnet_pocket(m, 0.0, 0.0, dia=8.2, depth=2.0)
    return _ground_manifold(m, center_xy=True)


def build_c006_h04_minisentry_crest_shield() -> mf.Manifold:
    """Sculpted Mini-Sentry Turret Chest/Toolbox Armored Shield Plaque (88x82mm, Z=0 flat, twin barrels, gear, brooch+magnets!)."""
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-34.0, 40.0], [34.0, 40.0], [44.0, 26.0], [42.0, -14.0],
        [24.0, -38.0], [0.0, -44.0], [-24.0, -38.0], [-42.0, -14.0], [-44.0, 26.0],
    ], dtype=np.float64)), max_edge=4.0)
    base = _beveled_poly(outer, z_thick=8.4, bevel=1.8, bot_bevel=0.45, name="sentry_shield")
    bay = _beveled_poly(_offset_polygon_inward(outer, 7.5), z_thick=3.2, bevel=0.65, z_base=5.6, bot_bevel=0.0, name="sentry_bay")
    body = base - bay
    # Raised Mini-Sentry turret housing dome + twin chamfered muzzle barrels + rotary radar disc + 6 hex bolts!
    turret_ring = _revolved_stepped_disc(r_outer=23.5, z_total=10.6, z_floor=6.6, rim_w=4.2, n_seg=64).translate([0.0, 2.0, 0.0])
    gear = _beveled_poly(_gear_polygon(16, 14.5, 17.5, tooth_frac=0.45), z_thick=3.4, bevel=0.5, z_base=6.2, bot_bevel=0.0, name="ms_gear").translate([0.0, 2.0, 0.0])
    # Twin side-by-side mini-sentry barrel pods & blinking dome light on top!
    barrels = mirror_x_union(
        mf.Manifold.cylinder(16.0, 4.6, 4.2, circular_segments=24).rotate([90.0, 0.0, 0.0]).translate([7.5, 10.0, 10.2])
        + make_domed_bead_mm(7.5, -6.5, 3.6, 3.6, z_base=6.0, z_foot=10.2, z_peak=12.4, n_ang=20, n_rad=7)
    )
    beacon = make_domed_bead_mm(0.0, 23.0, 6.2, 6.2, z_base=5.0, z_foot=9.8, z_peak=13.4, n_ang=28, n_rad=9)
    bolts = [_hex_bolt_boss(sx * x, y, 2.3, 5.0, 9.4) for sx in (-1.0, 1.0) for (x, y) in [(32.0, 26.0), (33.0, -10.0), (16.0, -32.0)]]
    m = clip_flat_back(body + turret_ring + gear + barrels + beacon + union_all(bolts), z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=32.5, brooch_axis="x", magnets_xy=[(-18.0, 0.0, 8.2), (18.0, 0.0, 8.2)])
    return _ground_manifold(m, center_xy=True)


def build_c006_p01_pda_belt_clip() -> mf.Manifold:
    """PDA-Blueprint Belt Clip (Z=0 flat, 38mm webbing slot + blueprint screen & buttons)."""
    body = _chamfered_box(52.0, 64.0, 8.6, bevel=1.4, cx=0.0, cy=0.0, z0=0.0)
    scr = _chamfered_box(36.0, 26.0, 2.6, bevel=0.5, cx=0.0, cy=10.0, z0=6.6)
    slot = _beveled_slot_cutter(40.0, 5.8, 0.0, 8.6, flare=0.85, cx=0.0, cy=-22.5)
    btns = [make_domed_bead_mm(bx, -9.5, 3.0, 3.0, z_base=6.0, z_foot=8.2, z_peak=9.8, n_ang=18, n_rad=6) for bx in (-11.0, 0.0, 11.0)]
    ant = mf.Manifold.cylinder(11.0, 2.6, 2.0, circular_segments=18).rotate([-90.0, 0.0, 0.0]).translate([16.0, 30.0, 4.2])
    return _ground_manifold(clip_flat_back((body - (scr + slot)) + union_all(btns) + ant, z_min=0.0), center_xy=True)


def build_c006_p02_wrench_lapel_pin() -> mf.Manifold:
    """Engineer Wrench Lapel Pin (Z=0 flat, Ø6.2mm magnet pocket + flush stitch tunnel)."""
    shank = _chamfered_box(9.6, 32.0, 5.4, bevel=1.1, cx=0.0, cy=0.0, z0=0.0)
    fuller = _chamfered_box(3.4, 20.0, 1.6, bevel=0.35, cx=0.0, cy=0.0, z0=4.4)
    jaw = mf.Manifold.cylinder(5.6, 11.0, 9.8, circular_segments=36).translate([0.0, 15.5, 0.0]) - _chamfered_box(9.2, 11.0, 7.0, bevel=0.45, cx=0.0, cy=20.0, z0=-0.5)
    tail = mf.Manifold.cylinder(5.4, 8.2, 7.2, circular_segments=32).translate([0.0, -15.5, 0.0]) - mf.Manifold.cylinder(7.0, 3.8, 3.8, circular_segments=12).translate([0.0, -15.5, -0.5])
    m = clip_flat_back((shank - fuller) + jaw + tail, z_min=0.0)
    m = apply_magnet_pocket(m, 0.0, 0.0, dia=6.2, depth=1.9)
    return _ground_manifold(m, center_xy=True)


def build_c006_p03_overall_brass_button() -> mf.Manifold:
    """Overall Brass Rivet Button (Ø22mm, Z=0 flat, gear-star relief + flush stitch tunnel)."""
    disc = _revolved_stepped_disc(r_outer=11.0, z_total=5.8, z_floor=4.2, rim_w=2.2, n_seg=44)
    star = make_radial_star_mm(0.0, 0.0, 5, 6.2, 6.2, 2.8, z_base=3.8, z_skirt=4.6, z_valley=5.4, z_apex=6.6)
    m = clip_flat_back(disc + star, z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, 0.0, 0.0, bar_width=3.0, bar_thick=1.25, tunnel_w=2.2, tunnel_h=1.4, pocket_len=2.2, axis="x")
    return _ground_manifold(m, center_xy=True)


def build_c006_p04_sentry_target_badge() -> mf.Manifold:
    """Sentry-Gun Level-3 Industrial Target Badge (Ø50mm, Z=0 flat, brooch bay + Ø8.2mm magnet)."""
    disc = _revolved_stepped_disc(r_outer=25.0, z_total=6.6, z_floor=3.8, rim_w=4.4, n_seg=56)
    gear = _beveled_poly(_gear_polygon(12, 13.5, 16.5, tooth_frac=0.45), z_thick=3.4, bevel=0.55, z_base=3.5, bot_bevel=0.0, name="sentry_gear")
    hole = mf.Manifold.cylinder(4.5, 8.6, 8.6, circular_segments=32).translate([0.0, 0.0, 3.5])
    bars = [_chamfered_box(16.0, 2.6, 3.6, bevel=0.4, cx=0.0, cy=0.0, z0=3.6).rotate([0.0, 0.0, d]) for d in (0.0, 90.0)]
    bolts = [_hex_bolt_boss(22.6 * math.cos(math.radians(k * 60.0)), 22.6 * math.sin(math.radians(k * 60.0)), 1.9, 3.8, 7.2) for k in range(6)]
    m = clip_flat_back(disc + (gear - hole) + union_all(bars + bolts), z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=25.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])
    return _ground_manifold(m, center_xy=True)


def build_c006_p05_hardhat_lamp_mount() -> mf.Manifold:
    """Texas Hardhat Side Lamp Bracket (46x36mm, Z=0 flat, brass lens bezel + Ø8.2mm magnet)."""
    plate = _beveled_poly(_rounded_rect_poly(46.0, 36.0, 5.5, 6), z_thick=6.2, bevel=1.3, bot_bevel=0.35, name="hh_plate")
    bezel = _revolved_stepped_disc(r_outer=13.5, z_total=9.6, z_floor=6.6, rim_w=3.2, n_seg=44)
    lens = make_domed_bead_mm(0.0, 0.0, 8.8, 8.8, z_base=5.0, z_foot=8.2, z_peak=10.8, n_ang=26, n_rad=8)
    bolts = [_hex_bolt_boss(sx * 17.5, sy * 12.2, 2.0, 3.5, 6.8) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)]
    m = clip_flat_back(plate + bezel + lens + union_all(bolts), z_min=0.0)
    m = apply_magnet_pocket(m, 0.0, 0.0, dia=8.2, depth=2.0)
    return _ground_manifold(m, center_xy=True)


# ===========================================================================
# 8. C007 — PYRO (Team Fortress 2)
#    EXACT +2 GENUS LOCK on H01a (Rigged) vs H01b (Clean)!
# ===========================================================================
def _build_c007_pyro_gas_mask(with_rig: bool) -> mf.Manifold:
    """Mannequin-fitted Pyro Industrial Gas-Mask Respirator Snout & Fluted Twin Filter Canister Rig (IPD=64mm)."""
    hw, hh = 76.0, 40.0
    # Sculpted molded rubber Pyro lower-face respirator shell
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [0.0, hh], [24.0, 0.84 * hh], [56.0, 0.56 * hh], [hw, 0.16 * hh],
        [0.90 * hw, -0.52 * hh], [0.52 * hw, -0.92 * hh], [18.0, -hh],
        [-18.0, -hh], [-0.52 * hw, -0.92 * hh], [-0.90 * hw, -0.52 * hh],
        [-hw, 0.16 * hh], [-56.0, 0.56 * hh], [-24.0, 0.84 * hh],
    ], dtype=np.float64)), max_edge=2.6)
    carapace = _beveled_poly(outer, z_thick=6.0, bevel=2.0, bot_bevel=0.55, center_peak_add=0.7, name="pyro_carapace")

    # Iconic Pyro central circular cylindrical gas-mask filter snout (revolved corrugated collar + radial intake louvers!)
    sn_prof = np.array([
        [0.0, 0.0], [23.5, 0.0], [23.5, 4.0], [25.0, 5.5], [25.0, 8.2],
        [22.5, 9.8], [22.5, 13.0], [24.0, 14.5], [24.0, 17.5],
        [21.2, 19.8], [16.8, 19.8], [15.5, 17.0], [0.0, 17.0],
    ], dtype=np.float64)
    snout_base = mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(sn_prof)]), circular_segments=48)
    sn_cuts = union_all([
        mf.Manifold.cube([11.5, 2.4, 3.6], center=False).translate([4.5, -1.2, 15.8]).rotate([0.0, 0.0, k * 45.0])
        for k in range(8)
    ])
    sn_valve = make_domed_bead_mm(0.0, 0.0, 5.4, 5.4, z_base=14.0, z_foot=17.0, z_peak=19.8, n_ang=28, n_rad=8)
    snout = ((snout_base - sn_cuts) + sn_valve).translate([0.0, -4.0, 2.0])

    # Flanking twin angled fluted filter canister drums with radial intake fins!
    can_prof = np.array([
        [0.0, 0.0], [16.0, 0.0], [16.0, 3.8], [17.4, 5.0], [17.4, 7.6],
        [15.8, 9.0], [15.8, 14.5], [14.0, 16.5], [0.0, 16.5],
    ], dtype=np.float64)
    can_b = mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(can_prof)]), circular_segments=36)
    can_flutes = union_all([
        mf.Manifold.cube([11.0, 2.0, 3.2], center=False).translate([3.6, -1.0, 14.2]).rotate([0.0, 0.0, k * 45.0])
        for k in range(8)
    ])
    can_bolt = _hex_bolt_boss(0.0, 0.0, 3.6, 13.0, 18.2)
    can_r = ((can_b - can_flutes) + can_bolt).rotate([0.0, 18.0, 0.0]).translate([44.0, -8.0, 1.5])

    # Molded rubber brow/cheek structural ribs & side bolts (rotate around local origin BEFORE translating!)
    rib_r = _chamfered_box(16.0, 5.6, 5.2, bevel=1.0, cx=0.0, cy=0.0, z0=3.5).rotate([0.0, 0.0, -16.0]).translate([34.0, 16.0, 0.0])
    bolt_r = _hex_bolt_boss(58.0, 6.0, 2.4, 3.5, 7.6)

    flat = clip_flat_back_mm(carapace + snout + mirror_x_union(can_r + rib_r + bolt_r))

    if with_rig:
        # EXACT +2 genus lock via 2 clean pre-slotted underside elastic strap bridges (zero extra eyelets!)
        brs = [
            _make_clean_underside_bridge(-62.0, -4.0, tun_w=14.0, tun_h=3.0, length=10.5, axis="y", base_embed=1.5),
            _make_clean_underside_bridge(62.0, -4.0, tun_w=14.0, tun_h=3.0, length=10.5, axis="y", base_embed=1.5),
        ]
        flat = union_all([flat] + brs)

    return apply_mw99_dome_wrap(flat, r_horiz=78.5, r_vert=128.0, bridges=None, max_edge_mm=2.2)


def build_c007_h02_napalm_grenade_prop() -> mf.Manifold:
    """Sculpted Napalm-Grenade Chest Bandolier Prop (x3 qty, lightweight con-safe flat-back dummy w/ rear webbing bridge!)."""
    # Multi-stepped revolved cylindrical napalm canister body rotated along Y and split dead-flat at Z=0!
    prof = np.array([
        [0.0, -38.0], [17.0, -38.0], [21.5, -34.5], [21.5, -25.0],
        [23.2, -23.5], [23.2, -18.5], [21.5, -17.0], [21.5, -12.0],
        [22.4, -10.8], [22.4, -8.2], [21.5, -7.0], [21.5, 7.0],
        [22.4, 8.2], [22.4, 10.8], [21.5, 12.0], [21.5, 17.0],
        [23.2, 18.5], [23.2, 23.5], [21.5, 25.0], [21.5, 32.0],
        [15.8, 37.5], [10.4, 37.5], [10.4, 42.5], [13.2, 44.5],
        [13.2, 48.8], [10.2, 51.0], [0.0, 51.0],
    ], dtype=np.float64)
    cyl = mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(prof)]), circular_segments=72).rotate([-90.0, 0.0, 0.0])

    # Sculpted curved C^2 safety-spoon lever ribbon curving cleanly down front canister shoulder
    sp_L = np.array([[-6.0, 49.0], [-5.4, 36.0], [-4.8, 16.0], [-3.8, -4.0]], dtype=np.float64)
    sp_R = np.column_stack([-sp_L[:, 0], sp_L[:, 1]])
    spoon = build_sculpted_ribbon_mm(
        sp_L, sp_R,
        prof_concave_fluted_band(z_foot=17.0, z_rim_in=25.4, z_rim_out=25.4, z_floor=23.2),
        n_s=44, n_u=18, z_base=8.0, name="napalm_spoon",
    )
    top_cap = _chamfered_box(16.0, 12.0, 18.0, bevel=1.5, cx=0.0, cy=46.0, z0=6.0)
    # Closed con-safe side pull-ring collar seated into fuse neck (symmetric twin dummy cotter rings!)
    ring_l = make_jump_ring_eyelet(-11.5, 45.5, outer_r=6.8, hole_r=3.4, z_base=4.0, z_top=14.0, bevel=1.2, n_seg=36)
    rings = mirror_x_union(ring_l)

    # Sculpted 3-tongue C^2 Pyro flame emblem medallion resting proudly on front canister belly!
    fc_L = np.array([[0.0, -14.0], [-5.2, -5.0], [-3.8, 4.0], [0.0, 13.5]], dtype=np.float64)
    fc_R = np.column_stack([-fc_L[:, 0], fc_L[:, 1]])
    fl_c = build_sculpted_ribbon_mm(fc_L, fc_R, prof_baroque_keel(z_foot=19.5, z_peak_fn=25.6, sharpness=0.65), n_s=36, n_u=16, z_base=16.0, min_tip_w_mm=1.2, name="ng_fl_c")
    fs_L = np.array([[3.0, -13.0], [7.5, -5.5], [10.5, 2.5], [9.5, 9.5]], dtype=np.float64)
    fs_R = np.array([[6.5, -12.5], [12.0, -4.5], [14.5, 3.0], [11.2, 9.0]], dtype=np.float64)
    fl_s = mirror_x_union(build_sculpted_ribbon_mm(fs_L, fs_R, prof_acanthus_blade(z_foot_L=18.5, z_foot_R=18.5, z_peak_fn=24.2, ridge_u=0.45), n_s=32, n_u=14, z_base=14.0, min_tip_w_mm=1.1, name="ng_fl_s"))

    # 8 domed industrial collar rivets arranged around upper & lower canister bands
    rivs = [
        make_domed_bead_mm(22.2 * math.sin(a), by, 2.0, 2.0, z_base=10.0, z_foot=22.2 * math.cos(a) - 0.5, z_peak=22.2 * math.cos(a) + 1.8, n_ang=18, n_rad=6)
        for by in (-21.0, 21.0) for a in (-0.65, -0.22, 0.22, 0.65)
    ]

    body = clip_flat_back(union_all([cyl, spoon, top_cap, rings, fl_c, fl_s] + rivs), z_min=0.0)
    # Flush Z=0 25mm bandolier webbing pass-through bridge tunnel along X (0 supports!)
    prof_tun = np.array([[-13.5, 1.8], [13.5, 1.8], [13.5, 4.8], [11.0, 7.3], [-11.0, 7.3], [-13.5, 4.8]], dtype=np.float64)
    web_tun = mf.Manifold.extrude(mf.CrossSection([_ensure_ccw(prof_tun)]), 54.0).translate([0.0, 0.0, -27.0]).rotate([0.0, 90.0, 0.0])
    m = body - web_tun
    m = apply_magnet_pocket(m, 0.0, -24.0, dia=8.2, depth=2.0)
    m = apply_magnet_pocket(m, 0.0, 24.0, dia=8.2, depth=2.0)
    return _ground_manifold(m, center_xy=True)


def build_c007_h03_pyro_belt_buckle() -> mf.Manifold:
    """Tall Sculpted 5-Tongue Openwork Flame-Crest & Raised 3D Gas-Valve Wheel Belt Medallion (82x126x21mm, Z=0 flat!)."""
    parts: list[mf.Manifold] = []

    # 1. Wild tall asymmetric 5-tongue OPENWORK roaring C^2 CubicSpline flame crown rising up to Y = +74 mm!
    # Tongue 1: Towering central S-licking bonfire spire (peaking at Y = +76 mm!)
    t1_L = np.array([[-11.0, -40.0], [-14.0, -8.0], [-10.0, 26.0], [-2.0, 54.0], [10.0, 76.0]], dtype=np.float64)
    t1_R = np.array([[11.0, -40.0], [14.0, -10.0], [10.0, 22.0], [12.0, 50.0], [12.5, 74.0]], dtype=np.float64)
    parts.append(build_sculpted_ribbon_mm(t1_L, t1_R, prof_baroque_keel(z_foot=3.8, z_peak_fn=lambda s: 12.6 - 3.0 * (s ** 1.4), sharpness=0.68), n_s=64, n_u=22, z_base=-0.8, min_tip_w_mm=2.0, name="pyro_m_t1"))

    # Tongue 2: Wide sweeping OPENWORK left flame horn curling out to X=-44 and shooting up to Y=+56!
    t2_L = np.array([[-18.0, -34.0], [-42.0, -8.0], [-44.0, 24.0], [-24.0, 58.0]], dtype=np.float64)
    t2_R = np.array([[-12.0, -30.0], [-30.0, -8.0], [-32.0, 22.0], [-21.0, 56.0]], dtype=np.float64)
    parts.append(build_sculpted_ribbon_mm(t2_L, t2_R, prof_acanthus_blade(z_foot_L=3.4, z_foot_R=3.6, z_peak_fn=10.8, ridge_u=0.44), n_s=52, n_u=18, z_base=-0.8, min_tip_w_mm=1.8, name="pyro_m_t2"))

    # Tongue 3: Wide sweeping OPENWORK right flame horn curling out to X=+44 and up to Y=+50!
    t3_L = np.array([[12.0, -30.0], [30.0, -10.0], [32.0, 18.0], [26.0, 48.0]], dtype=np.float64)
    t3_R = np.array([[18.0, -34.0], [42.0, -6.0], [44.0, 22.0], [29.0, 49.0]], dtype=np.float64)
    parts.append(build_sculpted_ribbon_mm(t3_L, t3_R, prof_acanthus_blade(z_foot_L=3.6, z_foot_R=3.4, z_peak_fn=10.8, ridge_u=0.56), n_s=52, n_u=18, z_base=-0.8, min_tip_w_mm=1.8, name="pyro_m_t3"))

    # Tongue 4 & 5: Lower outward-flaring ember spurs curling smoothly at hip level (perpendicular L/R, zero twist!)
    t4_L = np.array([[-11.5, -36.5], [-24.5, -34.0], [-36.5, -24.5], [-43.0, -16.5]], dtype=np.float64)
    t4_R = np.array([[-10.5, -45.5], [-27.5, -41.5], [-41.0, -29.5], [-45.5, -18.5]], dtype=np.float64)
    parts.append(build_sculpted_ribbon_mm(t4_L, t4_R, prof_baroque_keel(z_foot=3.6, z_peak_fn=9.2, sharpness=0.64), n_s=40, n_u=16, z_base=-0.8, min_tip_w_mm=1.8, name="pyro_m_t4"))

    t5_L = np.array([[10.5, -45.5], [27.5, -41.5], [41.0, -29.5], [45.5, -18.5]], dtype=np.float64)
    t5_R = np.array([[11.5, -36.5], [24.5, -34.0], [36.5, -24.5], [43.0, -16.5]], dtype=np.float64)
    parts.append(build_sculpted_ribbon_mm(t5_L, t5_R, prof_baroque_keel(z_foot=3.6, z_peak_fn=9.2, sharpness=0.64), n_s=40, n_u=16, z_base=-0.8, min_tip_w_mm=1.8, name="pyro_m_t5"))

    # 2. High-relief 3D raised cast-iron valve-bonnet boss & proud 5-spoke propane gas handwheel (Z = 21.5 mm!)
    cy_v = -16.0
    # Stepped cylindrical pipe-bonnet riser pedestal lifting the gas handwheel proudly in 3D!
    bonnet_prof = np.array([
        [0.0, 0.0], [29.0, 0.0], [29.0, 6.2], [26.0, 8.8], [21.0, 9.6],
        [21.0, 12.8], [16.5, 14.8], [12.0, 14.8], [12.0, 17.8], [0.0, 17.8],
    ], dtype=np.float64)
    bonnet = mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(bonnet_prof)]), circular_segments=64).translate([0.0, cy_v, 0.0])

    # Proud 5-spoke cast-iron propane handwheel hovering cleanly atop the valve bonnet (Z=13..20.5 mm!)
    ang = np.linspace(0.0, 2.0 * math.pi, 56, endpoint=False)
    ro = np.column_stack([24.5 * np.cos(ang), cy_v + 24.5 * np.sin(ang)])
    ri = np.column_stack([18.2 * np.cos(ang), cy_v + 18.2 * np.sin(ang)])
    wheel_rim = make_beveled_frame_ring(ro, 0.5 * (ro + ri), ri, z_base=8.8, z_outer_lip=14.5, z_ridge=19.8, z_inner_lip=14.5, name="pyro_valve_rim")
    spokes = [_chamfered_box(21.5, 4.4, 7.6, bevel=0.85, cx=10.5, cy=0.0, z0=10.4).rotate([0.0, 0.0, k * 72.0 + 18.0]).translate([0.0, cy_v, 0.0]) for k in range(5)]
    knobs = [
        make_domed_bead_mm(24.0 * math.cos(math.radians(k * 36.0)), cy_v + 24.0 * math.sin(math.radians(k * 36.0)), 2.8, 2.8, z_base=11.0, z_foot=17.5, z_peak=20.6, n_ang=18, n_rad=6)
        for k in range(10)
    ]
    hub_nut = _hex_bolt_boss(0.0, cy_v, 6.2, 13.0, 21.8)
    # 6 perimeter flange bolts around valve pedestal base
    flange_bolts = [
        _hex_bolt_boss(25.2 * math.cos(math.radians(k * 60.0)), cy_v + 25.2 * math.sin(math.radians(k * 60.0)), 2.2, 4.5, 10.2)
        for k in range(6)
    ]
    parts.extend([bonnet, wheel_rim, hub_nut] + spokes + knobs + flange_bolts)

    body = clip_flat_back(union_all(parts), z_min=0.0)
    # 3. Flush Z=0 hidden rear 38mm horizontal belt-strap pass-through tunnel + twin Ø8.2mm magnets (0 supports!)
    prof_belt = np.array([[-19.5, 1.6], [19.5, 1.6], [19.5, 3.8], [17.0, 5.8], [-17.0, 5.8], [-19.5, 3.8]], dtype=np.float64)
    belt_tun = mf.Manifold.extrude(mf.CrossSection([_ensure_ccw(prof_belt)]), 58.0).translate([0.0, 0.0, -29.0]).rotate([0.0, 90.0, 0.0]).translate([0.0, cy_v, 0.0])
    exit_l = mf.Manifold.cube([16.0, 39.0, 4.2], center=False).translate([-36.0, cy_v - 19.5, -0.4])
    exit_r = mf.Manifold.cube([16.0, 39.0, 4.2], center=False).translate([20.0, cy_v - 19.5, -0.4])
    m = body - (belt_tun + exit_l + exit_r)
    m = apply_magnet_pocket(m, 0.0, 24.0, dia=8.2, depth=2.0)
    m = apply_magnet_pocket(m, 0.0, -34.0, dia=8.2, depth=2.0)
    return _ground_manifold(m, center_xy=True)


def build_c007_p01_hazmat_cobra_clip() -> mf.Manifold:
    """Hazmat Harness Cobra Clip (25mm webbing, Pyro ribbed hazard bay)."""
    base = make_tactical_qr_buckle(webbing_w_mm=25.0, style="cobra", z_thick=8.4, part="frame_onepiece")
    stripes = [
        _chamfered_box(13.0, 2.0, 1.6, bevel=0.3, cx=0.0, cy=-5.5 + i * 3.6, z0=7.2)
        for i in range(3)
    ]
    return _ground_manifold(clip_flat_back(base + union_all(stripes), z_min=0.0), center_xy=True)


def build_c007_p02_nozzle_collar_ring() -> mf.Manifold:
    """Pyro Hose / Nozzle Collar Ring (Ø44mm, stepped coupling + 8 knurled grip lugs)."""
    prof = np.array([
        [15.0, 0.0], [20.5, 0.0], [21.5, 1.2], [21.5, 3.8], [19.5, 4.8],
        [19.5, 6.8], [21.5, 7.8], [21.5, 9.6], [20.2, 10.6], [16.0, 10.6], [15.0, 9.5],
    ], dtype=np.float64)
    ring = mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(prof)]), circular_segments=48)
    lugs = [_chamfered_box(4.4, 3.4, 9.4, bevel=0.65, cx=21.2, cy=0.0, z0=0.4).rotate([0.0, 0.0, k * 45.0]) for k in range(8)]
    return _ground_manifold(clip_flat_back(ring + union_all(lugs), z_min=0.0), center_xy=True)


def build_c007_p03_hazmat_zip_pull() -> mf.Manifold:
    """Hazmat Suit Zip-Pull (Z=0 flat, gloved-hand chevron thumb pull + heavy ring)."""
    base = make_dog_tag_or_keychain_fob(w_mm=23.0, h_mm=42.0, style="zip_pull", z_thick=5.0)
    chev = _beveled_poly(np.array([[0.0, -4.0], [-6.5, -9.5], [-6.5, -13.0], [0.0, -7.5], [6.5, -13.0], [6.5, -9.5]], dtype=np.float64), z_thick=1.6, bevel=0.35, z_base=4.2, bot_bevel=0.0, name="haz_chev")
    return _ground_manifold(clip_flat_back(base + chev, z_min=0.0), center_xy=True)


def build_c007_p04_propane_valve_wheel() -> mf.Manifold:
    """Pyro Propane Tank Pressure Valve Wheel (Ø52mm, Z=0 flat, 5-spoke handwheel + Ø8.2mm magnet)."""
    ang = np.linspace(0.0, 2.0 * math.pi, 56, endpoint=False)
    ro = np.column_stack([26.0 * np.cos(ang), 26.0 * np.sin(ang)])
    ri = np.column_stack([19.8 * np.cos(ang), 19.8 * np.sin(ang)])
    rim = make_beveled_frame_ring(ro, 0.5 * (ro + ri), ri, z_base=0.0, z_outer_lip=4.2, z_ridge=8.2, z_inner_lip=4.2, name="valve_rim")
    spokes = [_chamfered_box(22.0, 4.4, 6.2, bevel=0.85, cx=11.0, cy=0.0, z0=0.0).rotate([0.0, 0.0, k * 72.0]) for k in range(5)]
    hub = _revolved_stepped_disc(r_outer=9.2, z_total=9.0, z_floor=7.4, rim_w=2.0, n_seg=36)
    nut = _hex_bolt_boss(0.0, 0.0, 4.4, 5.5, 10.2)
    knobs = [make_domed_bead_mm(25.2 * math.cos(math.radians(k * 36.0)), 25.2 * math.sin(math.radians(k * 36.0)), 2.4, 2.4, z_base=1.0, z_foot=5.2, z_peak=7.4, n_ang=16, n_rad=5) for k in range(10)]
    m = clip_flat_back(union_all([rim, hub, nut] + spokes + knobs), z_min=0.0)
    m = apply_magnet_pocket(m, 0.0, 0.0, dia=8.2, depth=2.0)
    return _ground_manifold(m, center_xy=True)


# ===========================================================================
# 9. C008 — MEDIC (Team Fortress 2)
# ===========================================================================
def build_c008_h01_medic_round_glasses() -> mf.Manifold:
    """Curved Round Archimedes-Frame Wire-Style Glasses (IPD=64mm, make_curved_respirator_or_visor('round_glasses') + classic brass nose bridge!)."""
    r_h, r_v = 79.0, 132.0
    base_curved = make_curved_respirator_or_visor(
        style="round_glasses", arc_w_mm=152.0, h_mm=52.0, r_horiz=r_h, r_vert=r_v, with_rig=True,
    )
    # Build classic TF2 Medic curved arched brass wire nose bridge, nose-pad loops & delicate temple hinge barrels!
    ipd_half = 32.0
    r_o = 23.0
    # Arched C^2 sculpted brass bridge curving gracefully upward between X=-11..+11 mm
    br_L = np.array([[-11.5, 4.5], [-6.0, 10.5], [0.0, 12.2], [6.0, 10.5], [11.5, 4.5]], dtype=np.float64)
    br_R = np.array([[-10.5, 1.0], [-5.2, 6.8], [0.0, 8.4], [5.2, 6.8], [10.5, 1.0]], dtype=np.float64)
    arch_bridge = clip_flat_back_mm(
        build_sculpted_ribbon_mm(br_L, br_R, prof_baroque_keel(z_foot=1.8, z_peak_fn=6.4, sharpness=0.45), n_s=40, n_u=16, z_base=0.0, name="medic_arch_bridge")
    )
    # Delicate nose-pad arms & brass temple hinge barrel beads
    pad_r = make_domed_bead_mm(10.5, -2.5, 2.4, 3.8, z_base=0.0, z_foot=3.2, z_peak=5.6, n_ang=18, n_rad=6)
    hinge_r = (
        mf.Manifold.cylinder(9.0, 2.4, 2.4, circular_segments=20).rotate([90.0, 0.0, 0.0]).translate([ipd_half + r_o + 1.5, 6.5, 3.6])
        + make_domed_bead_mm(ipd_half + r_o + 6.0, 2.0, 2.4, 2.4, z_base=1.5, z_foot=4.6, z_peak=6.6, n_ang=18, n_rad=6)
    )
    addons_flat = clip_flat_back_mm(arch_bridge + mirror_x_union(pad_r + hinge_r))
    addons_warped = apply_mw99_dome_wrap(addons_flat, r_horiz=r_h, r_vert=r_v, bridges=None, max_edge_mm=2.2)

    bb_b = base_curved.bounding_box()
    bb_a = addons_warped.bounding_box()
    dz_align = (bb_b[5] + 0.4) - bb_a[5]
    dy_align = (bb_b[4] - bb_a[4]) - 8.5  # Position nose bridge accurately in upper center of circular rims
    m = base_curved + addons_warped.translate([0.0, dy_align, dz_align])
    return _ground_manifold(m, center_xy=True)


def build_c008_h02_ubercharge_gauge() -> mf.Manifold:
    """Sculpted ÜberCharge Backpack Pressure Gauge Dial (Z=0 flat, riveted flange, graduation ticks & needle!)."""
    r_flange = 38.0
    r_case = 31.5
    z_flange = 5.4
    z_case = 12.6
    z_dial = 7.4

    # Heavy lathe-turned stepped industrial brass pressure gauge housing + mounting flange!
    prof = np.array([
        [0.0, 0.0], [r_flange - 0.6, 0.0], [r_flange, 0.6], [r_flange, z_flange - 0.8],
        [r_flange - 0.8, z_flange], [r_case + 1.2, z_flange], [r_case + 1.2, z_case - 2.2],
        [r_case - 0.8, z_case], [24.2, z_case], [23.0, z_dial], [0.0, z_dial],
    ], dtype=np.float64)
    housing = mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(prof)]), circular_segments=72)

    # 6 socket-head mounting bolts around outer flange
    bolts = [_hex_bolt_boss(34.6 * math.cos(math.radians(k * 60.0 + 30.0)), 34.6 * math.sin(math.radians(k * 60.0 + 30.0)), 2.2, 3.0, z_flange + 1.4) for k in range(6)]

    # 13 precision radial pressure graduation ticks spanning -135 deg to +135 deg (+ 100% RED danger arc!)
    ticks: list[mf.Manifold] = []
    for i, deg in enumerate(np.linspace(225.0, -45.0, 13)):
        is_maj = (i % 3 == 0)
        tk_l = 5.4 if is_maj else 3.4
        tk_w = 1.9 if is_maj else 1.25
        ticks.append(_chamfered_box(tk_l, tk_w, 2.0, bevel=0.3, cx=19.2, cy=0.0, z0=z_dial - 0.3).rotate([0.0, 0.0, float(deg)]))

    # Raised stepped "100% UBER" red-zone danger sector arc (-45 to +15 deg)
    ang_arc = np.linspace(math.radians(-45.0), math.radians(18.0), 14)
    arc_L = np.column_stack([15.2 * np.cos(ang_arc), 15.2 * np.sin(ang_arc)])
    arc_R = np.column_stack([21.5 * np.cos(ang_arc), 21.5 * np.sin(ang_arc)])
    red_zone = build_sculpted_ribbon_mm(arc_L, arc_R, prof_baroque_keel(z_foot=z_dial + 0.2, z_peak_fn=z_dial + 1.9, sharpness=0.45), n_s=28, n_u=12, z_base=z_dial - 0.3, name="uber_redzone")

    # Sculpted tapered pressure needle pegged at 98% ÜberCharge (-30 deg!) + domed brass center pivot cap
    nd_pts = np.array([[-6.5, -2.0], [20.5, -0.6], [20.5, 0.6], [-6.5, 2.0]], dtype=np.float64)
    needle = _beveled_poly(nd_pts, z_thick=2.2, bevel=0.5, z_base=z_dial + 1.4, bot_bevel=0.0, center_peak_add=0.4, name="uber_needle").rotate([0.0, 0.0, -28.0])
    pivot = make_domed_bead_mm(0.0, 0.0, 4.6, 4.6, z_base=z_dial - 0.4, z_foot=z_dial + 3.2, z_peak=z_case + 0.6, n_ang=28, n_rad=8)

    # Bottom threaded brass pipe inlet fitting boss (-Y)
    pipe_neck = _chamfered_box(13.0, 10.5, 9.6, bevel=1.2, cx=0.0, cy=-(r_flange + 2.5), z0=0.0)
    pipe_nut = _beveled_poly(np.column_stack([9.5 * np.cos(np.linspace(0, 2*math.pi, 6, endpoint=False)), 9.5 * np.sin(np.linspace(0, 2*math.pi, 6, endpoint=False))]), z_thick=10.6, bevel=1.2, z_base=0.0, name="pipe_nut").translate([0.0, -(r_flange + 6.5), 0.0])

    m = clip_flat_back(union_all([housing, red_zone, needle, pivot, pipe_neck, pipe_nut] + bolts + ticks), z_min=0.0)
    m = add_flat_brooch_rig_mm(m, magnets_xy=[(-16.0, 0.0, 8.2), (16.0, 0.0, 8.2)], stitches_xy=[(0.0, 18.0), (0.0, -18.0)])
    return _ground_manifold(m, center_xy=True)


def build_c008_h03_medic_armband_plaque() -> mf.Manifold:
    """Curved Medic Cross Armband & Collar Plaque (1-axis bicep wrap, 2 underside elastic bridges)."""
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-48.0, -24.0], [-22.0, -32.0], [22.0, -32.0], [48.0, -24.0],
        [48.0, 24.0], [22.0, 32.0], [-22.0, 32.0], [-48.0, 24.0],
    ], dtype=np.float64)), max_edge=2.8)
    base = _beveled_poly(outer, z_thick=6.2, bevel=1.5, bot_bevel=0.4, name="med_arm_base")

    # Central stepped circular medallion dish + bold chamfered Medic cross w/ V-groove border!
    disc = _revolved_stepped_disc(r_outer=26.0, z_total=8.2, z_floor=4.8, rim_w=4.4, n_seg=64)
    arm_l, arm_w = 16.5, 5.8
    c_pts = np.array([
        [-arm_w, arm_l], [arm_w, arm_l], [arm_w, arm_w], [arm_l, arm_w],
        [arm_l, -arm_w], [arm_w, -arm_w], [arm_w, -arm_l], [-arm_w, -arm_l],
        [-arm_w, -arm_w], [-arm_l, -arm_w], [-arm_l, arm_w], [-arm_w, arm_w],
    ], dtype=np.float64)
    cross = _beveled_poly(c_pts, z_thick=4.2, bevel=0.95, z_base=4.5, bot_bevel=0.0, name="arm_cross")
    # Flanking ribbed trim bands & 4 domed brass rivets
    ribs_r = union_all([
        _chamfered_box(16.0, 4.2, 2.2, bevel=0.5, cx=35.5, cy=ry, z0=5.4) for ry in (-11.0, 0.0, 11.0)
    ])
    rivs_r = union_all([
        make_domed_bead_mm(41.5, ry, 2.2, 2.2, z_base=4.0, z_foot=6.0, z_peak=7.6, n_ang=18, n_rad=6) for ry in (-17.0, 17.0)
    ])

    flat = clip_flat_back_mm(base + disc + cross + mirror_x_union(ribs_r + rivs_r))
    brs = [
        _make_clean_underside_bridge(-36.0, 0.0, tun_w=20.0, tun_h=3.0, length=11.0, axis="y", base_embed=1.5),
        _make_clean_underside_bridge(36.0, 0.0, tun_w=20.0, tun_h=3.0, length=11.0, axis="y", base_embed=1.5),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=56.0, r_vert=None, bridges=None, max_edge_mm=2.2)


def build_c008_h04_ubercharge_core_plaque() -> mf.Manifold:
    """Sculpted ÜberCharge Backpack Power-Core Canister Plaque (84x88mm, Z=0 flat, ribbed brass core, cross & magnets!)."""
    outer = _rounded_rect_poly(82.0, 86.0, 12.0, 8)
    base = _beveled_poly(outer, z_thick=8.2, bevel=1.8, bot_bevel=0.45, name="uc_core_base")
    bay = _beveled_poly(_rounded_rect_poly(64.0, 68.0, 7.0, 6), z_thick=3.4, bevel=0.65, z_base=5.4, bot_bevel=0.0, name="uc_core_bay")
    body = base - bay
    # Revolved cylindrical ÜberCharge fuel canister core split cleanly in half horizontally across the recessed bay!
    prof_c = np.array([
        [0.0, -28.0], [16.0, -28.0], [18.5, -24.5], [18.5, -16.0], [16.5, -14.5],
        [16.5, -6.0], [18.5, -4.5], [18.5, 4.5], [16.5, 6.0],
        [16.5, 14.5], [18.5, 16.0], [18.5, 24.5], [16.0, 28.0], [0.0, 28.0],
    ], dtype=np.float64)
    core_cyl = mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(prof_c)]), circular_segments=56).rotate([-90.0, 0.0, 0.0]).translate([0.0, 0.0, 5.2])
    # Twin brass end-clamp brackets + raised center Medic cross medallion + 8 perimeter hex bolts!
    clamps = union_all([_chamfered_box(44.0, 7.5, 11.2, bevel=1.2, cx=0.0, cy=cy, z0=4.8) for cy in (-22.0, 22.0)])
    arm_l, arm_w = 10.5, 3.6
    c_pts = np.array([
        [-arm_w, arm_l], [arm_w, arm_l], [arm_w, arm_w], [arm_l, arm_w],
        [arm_l, -arm_w], [arm_w, -arm_w], [arm_w, -arm_l], [-arm_w, -arm_l],
        [-arm_w, -arm_w], [-arm_l, -arm_w], [-arm_l, arm_w], [-arm_w, arm_w],
    ], dtype=np.float64)
    cross = _beveled_poly(c_pts, z_thick=4.2, bevel=0.75, z_base=21.0, bot_bevel=0.0, name="uc_cross")
    bolts = [_hex_bolt_boss(sx * x, sy * y, 2.2, 5.0, 9.4) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0) for (x, y) in [(34.0, 35.0), (22.0, 35.0)]]
    m = clip_flat_back(body + core_cyl + clamps + cross + union_all(bolts), z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=32.5, brooch_axis="x", magnets_xy=[(-20.0, 0.0, 8.2), (20.0, 0.0, 8.2)])
    return _ground_manifold(m, center_xy=True)


def build_c008_p01_ubercharge_tube_clamp() -> mf.Manifold:
    """ÜberCharge Tube Strap Clamp (Ø16mm hose saddle + twin strap mounting ears)."""
    base = _chamfered_box(48.0, 24.0, 5.4, bevel=1.0, cx=0.0, cy=0.0, z0=0.0)
    arch = mf.Manifold.cylinder(22.0, 11.8, 11.8, circular_segments=36).rotate([90.0, 0.0, 0.0]).translate([0.0, 11.0, 4.8])
    bore = mf.Manifold.cylinder(28.0, 8.2, 8.2, circular_segments=32).rotate([90.0, 0.0, 0.0]).translate([0.0, 14.0, 4.8])
    ears_slots = mirror_x_union(_beveled_slot_cutter(4.4, 15.0, 0.0, 5.4, flare=0.7, cx=18.2, cy=0.0))
    bolts = mirror_x_union(_hex_bolt_boss(12.8, 0.0, 2.1, 3.0, 6.2))
    return _ground_manifold(clip_flat_back((base + arch - bore - ears_slots) + bolts, z_min=0.0), center_xy=True)


def build_c008_p02_lab_coat_button() -> mf.Manifold:
    """Medic Lab Coat Double-Breasted Button (Ø24mm, dished rim + 4 thread dimples + flush stitch tunnel)."""
    disc = _revolved_stepped_disc(r_outer=12.0, z_total=5.4, z_floor=4.0, rim_w=2.8, n_seg=48)
    dimples = union_all([
        mf.Manifold.cylinder(2.0, 1.35, 1.65, circular_segments=16).translate([sx * 3.0, sy * 3.0, 3.2])
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)
    ])
    m = clip_flat_back(disc - dimples, z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, 0.0, 0.0, bar_width=3.2, bar_thick=1.25, tunnel_w=2.4, tunnel_h=1.4, pocket_len=2.2, axis="x")
    return _ground_manifold(m, center_xy=True)


def build_c008_p03_red_cross_lapel_pin() -> mf.Manifold:
    """Medic Red-Cross Lapel Pin (Ø34mm, Z=0 flat, Ø6.2mm magnet + brooch channel)."""
    disc = _revolved_stepped_disc(r_outer=17.0, z_total=5.4, z_floor=3.4, rim_w=3.2, n_seg=48)
    arm_l, arm_w = 10.6, 3.6
    c_pts = np.array([
        [-arm_w, arm_l], [arm_w, arm_l], [arm_w, arm_w], [arm_l, arm_w],
        [arm_l, -arm_w], [arm_w, -arm_w], [arm_w, -arm_l], [-arm_w, -arm_l],
        [-arm_w, -arm_w], [-arm_l, -arm_w], [-arm_l, arm_w], [-arm_w, arm_w],
    ], dtype=np.float64)
    cross = _beveled_poly(c_pts, z_thick=2.8, bevel=0.65, z_base=3.1, bot_bevel=0.0, name="c008_pin_cross")
    m = clip_flat_back(disc + cross, z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=22.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 6.2)])
    return _ground_manifold(m, center_xy=True)


def build_c008_p04_bonesaw_crest_plaque() -> mf.Manifold:
    """Hippocratic Bonesaw Crest Plaque (54x44mm, Z=0 flat, brooch bay + Ø8.2mm magnet)."""
    return make_chamfered_faction_badge(54.0, 44.0, shape="oct", z_thick=6.4, recess_depth=1.8, emblem_style="cross", mount="brooch_magnet")


def build_c008_p05_backpack_valve_cap() -> mf.Manifold:
    """Medic Backpack Quick-Connect Valve Cap (Ø44mm, Z=0 flat, 6 hex bolts + Ø8.2mm magnet)."""
    disc = _revolved_stepped_disc(r_outer=22.0, z_total=8.8, z_floor=5.4, rim_w=4.4, n_seg=56)
    knob = _beveled_poly(_gear_polygon(12, 9.6, 11.4, tooth_frac=0.45), z_thick=4.6, bevel=0.6, z_base=5.0, bot_bevel=0.0, name="med_valve_knob")
    cap = make_domed_bead_mm(0.0, 0.0, 5.2, 5.2, z_base=7.5, z_foot=9.2, z_peak=11.0, n_ang=22, n_rad=7)
    bolts = [_hex_bolt_boss(19.6 * math.cos(math.radians(k * 60.0)), 19.6 * math.sin(math.radians(k * 60.0)), 1.85, 5.0, 9.4) for k in range(6)]
    m = clip_flat_back(disc + knob + cap + union_all(bolts), z_min=0.0)
    m = apply_magnet_pocket(m, 0.0, 0.0, dia=8.2, depth=2.0)
    return _ground_manifold(m, center_xy=True)


# ===========================================================================
# 10. C009 — SPY & SCOUT (Team Fortress 2)
# ===========================================================================
def build_c009_h01_spy_disguise_case() -> mf.Manifold:
    """Spy's Sculpted Disguise-Kit Cigarette Case Prop (Z=0 flat, pinstripe Art-Deco case, hinge, clasp & Mann Co. crest!)."""
    W, H, Z = 66.0, 90.0, 12.6
    # Rounded gentleman's silver pocket case body built with smooth corner arcs
    outer = _rounded_rect_poly(W, H, 7.5, n_arc=8)
    case = _beveled_poly(outer, z_thick=Z, bevel=2.0, bot_bevel=0.55, name="spy_case")

    # Crisp Art-Deco vertical pinstripe flutes cut neatly across front lid + horizontal seam groove
    cuts: list[mf.Manifold] = []
    for px in np.linspace(-23.0, 23.0, 11):
        if abs(px) > 13.5:
            cuts.append(_chamfered_box(1.5, 72.0, 1.8, bevel=0.3, cx=float(px), cy=0.0, z0=Z - 0.95))
        else:
            cuts.append(_chamfered_box(1.5, 20.0, 1.8, bevel=0.3, cx=float(px), cy=26.0, z0=Z - 0.95))
            cuts.append(_chamfered_box(1.5, 20.0, 1.8, bevel=0.3, cx=float(px), cy=-26.0, z0=Z - 0.95))
    # Mid-thickness perimeter split seam groove evoking real hinged silver case
    seam = mf.Manifold.cube([W + 4.0, H + 4.0, 1.2], center=True).translate([0.0, 0.0, 0.5 * Z]) - mf.Manifold.cube([W - 2.6, H - 2.6, 2.0], center=True).translate([0.0, 0.0, 0.5 * Z])
    cuts.append(seam)

    # Sculpted side piano-hinge barrels along -X (3 turned cylinders) & thumb push-clasp along +X
    hinges = [
        mf.Manifold.cylinder(14.0, 3.0, 3.0, circular_segments=24).rotate([90.0, 0.0, 0.0]).translate([-0.5 * W - 0.6, hy + 7.0, 0.5 * Z])
        for hy in (-26.0, 0.0, 26.0)
    ]
    clasp = _chamfered_box(5.6, 16.0, 6.2, bevel=1.0, cx=0.5 * W + 1.0, cy=0.0, z0=0.5 * Z - 3.1)
    clasp_btn = make_domed_bead_mm(0.5 * W + 3.2, 0.0, 2.2, 4.2, z_base=0.5 * Z - 2.0, z_foot=0.5 * Z + 1.0, z_peak=0.5 * Z + 2.8, n_ang=18, n_rad=6)

    # Raised central oval gentleman's espionage monogram crest plaque w/ faceted diamond & border beads!
    ang = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
    ov_o = np.column_stack([15.5 * np.cos(ang), 21.5 * np.sin(ang)])
    ov_i = np.column_stack([12.2 * np.cos(ang), 18.2 * np.sin(ang)])
    crest_ring = make_beveled_frame_ring(ov_o, 0.5 * (ov_o + ov_i), ov_i, z_base=Z - 1.4, z_outer_lip=Z + 0.5, z_ridge=Z + 1.9, z_inner_lip=Z + 0.5, name="case_crest_ring")
    crest_gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.8, 9.6, z_base=Z - 1.0, z_girdle=Z + 0.8, z_apex=Z + 2.6)
    crest_beads = [
        make_domed_bead_mm(13.8 * math.cos(math.radians(k * 45.0)), 19.8 * math.sin(math.radians(k * 45.0)), 1.6, 1.6, z_base=Z - 0.4, z_foot=Z + 1.2, z_peak=Z + 2.4, n_ang=20, n_rad=7)
        for k in range(8)
    ] + [
        make_domed_bead_mm(sx * 26.5, sy * 38.5, 2.2, 2.2, z_base=Z - 2.0, z_foot=Z - 0.2, z_peak=Z + 1.4, n_ang=20, n_rad=7)
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)
    ]

    m = clip_flat_back((case - union_all(cuts)) + union_all(hinges + crest_beads) + clasp + clasp_btn + crest_ring + crest_gem, z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=32.5, brooch_axis="x", magnets_xy=[(0.0, 24.0, 8.2), (0.0, -24.0, 8.2)])
    return _ground_manifold(m, center_xy=True)


def build_c009_h02_spy_balisong_trainer() -> mf.Manifold:
    """Spy's Con-Safe Rigid Balisong Trainer Handle & Blunt Blade Medallion (monolithic decorative prop, blunt >= 3.2mm nose!)."""
    parts: list[mf.Manifold] = []
    cuts: list[mf.Manifold] = []

    # 1. Twin skeletonized safe & bite handles side-by-side at -Y (Y = -86 .. -4 mm)
    for sx in (-1.0, 1.0):
        hx = sx * 9.8
        h_body = _beveled_poly(_rounded_rect_poly(14.0, 82.0, 4.2, 6), z_thick=8.8, bevel=1.5, bot_bevel=0.4, name="bali_handle").translate([hx, -45.0, 0.0])
        parts.append(h_body)
        # 4 precision beveled oval skeletonization holes along each handle
        for wy in (-70.0, -54.0, -38.0, -22.0):
            cuts.append(_beveled_slot_cutter(5.6, 8.2, 0.0, 8.8, flare=0.75, cx=hx, cy=wy))
        # Raised domed pivot screw bosses at tang joint & tail
        parts.append(_hex_bolt_boss(hx, -8.5, 3.2, 5.0, 9.8))
        parts.append(make_domed_bead_mm(hx, -80.0, 2.8, 2.8, z_base=5.0, z_foot=8.4, z_peak=10.2, n_ang=18, n_rad=6))

    # Central tang bolster bridge fusing twin handles cleanly into 1 rigid con-safe monolithic prop!
    bolster = _chamfered_box(34.0, 14.0, 9.2, bevel=1.5, cx=0.0, cy=-6.0, z0=0.0)
    # Tail safety latch block on bite handle
    latch = _chamfered_box(8.5, 11.0, 6.2, bevel=1.0, cx=9.8, cy=-89.0, z0=1.2)
    parts.extend([bolster, latch])

    # 2. Iconic French clip-point dummy trainer blade pointing +Y (STRICTLY BLUNT >= 3.6mm rounded tip & dull edges!)
    bl_L = np.array([
        [-7.5, -2.0], [-8.8, 26.0], [-8.2, 58.0], [-5.4, 78.0], [-1.9, 88.0],
    ], dtype=np.float64)
    bl_R = np.array([
        [7.5, -2.0], [9.2, 24.0], [7.2, 54.0], [3.6, 74.0], [1.9, 88.0],
    ], dtype=np.float64)
    blade = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            bl_L, bl_R,
            prof_acanthus_blade(z_foot_L=2.6, z_foot_R=2.6, z_peak_fn=lambda s: 8.4 - 3.6 * (s ** 1.3), ridge_u=0.40),
            n_s=64, n_u=22, z_base=0.0, min_tip_w_mm=3.6, name="bali_trainer_blade",
        )
    )
    # 3 trainer-blade decorative cutouts along fuller line (visually unmistakable as con-safe trainer!)
    for ty in (18.0, 36.0, 54.0):
        cuts.append(_beveled_slot_cutter(4.2, 9.5, 0.0, 9.0, flare=0.65, cx=-0.6, cy=ty))

    m = clip_flat_back((union_all(parts) + blade) - union_all(cuts), z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, -45.0), brooch_len=32.5, brooch_axis="y", magnets_xy=[(0.0, -6.0, 8.2)])
    return _ground_manifold(m, center_xy=True)


def build_c009_h03_scout_headset_cup() -> mf.Manifold:
    """Scout's Curved Tactical Comms Headset Earcup (revolved radio cup + in-plane boom mic + headband yoke)."""
    cup = make_tactical_headphone_cup(w_mm=66.0, h_mm=72.0, z_depth=22.0, style="cyber_round", headband_slot_w=14.0)
    # Add Scout's iconic sweeping forward boom-microphone arm & slotted oval foam mic capsule (printed flat at Z=0!)
    arm_L = np.array([[22.0, -24.0], [42.0, -34.0], [66.0, -36.0], [84.0, -28.0]], dtype=np.float64)
    arm_R = np.array([[26.0, -18.0], [44.0, -28.0], [66.0, -30.5], [82.0, -23.0]], dtype=np.float64)
    boom = clip_flat_back_mm(
        build_sculpted_ribbon_mm(arm_L, arm_R, prof_baroque_keel(z_foot=2.4, z_peak_fn=7.8, sharpness=0.45), n_s=48, n_u=18, z_base=0.0, name="scout_boom")
    )
    # Slotted oval microphone windscreen head at boom tip
    mic_poly = _stadium_poly(12.5, 19.0, n_arc=14)
    mic = _beveled_poly(mic_poly, z_thick=10.2, bevel=2.4, bot_bevel=0.5, center_peak_add=0.8, name="scout_mic").rotate([0.0, 0.0, -32.0]).translate([86.5, -23.5, 0.0])
    mic_slots = union_all([
        _chamfered_box(8.0, 1.6, 2.4, bevel=0.25, cx=0.0, cy=sy, z0=9.0).rotate([0.0, 0.0, -32.0]).translate([86.5, -23.5, 0.0])
        for sy in (-4.5, 0.0, 4.5)
    ])
    pivot_bolt = _hex_bolt_boss(25.0, -20.0, 3.6, 5.0, 11.2)
    return _ground_manifold(clip_flat_back(cup + boom + (mic - mic_slots) + pivot_bolt, z_min=0.0), center_xy=True)


def build_c009_p01_scout_dog_tags() -> mf.Manifold:
    """Scout's Stamped Military Dog Tags (Z=0 flat, tactical wing stamp + chain eyelet)."""
    base = make_dog_tag_or_keychain_fob(w_mm=28.0, h_mm=48.0, style="dog_tag", z_thick=4.0)
    # Raised miniature speed-chevron mark at top of dog tag
    chev = _beveled_poly(np.array([[0.0, 13.0], [-7.0, 7.5], [-7.0, 4.5], [0.0, 10.0], [7.0, 4.5], [7.0, 7.5]], dtype=np.float64), z_thick=1.5, bevel=0.3, z_base=2.8, bot_bevel=0.0, name="scout_tag_chev")
    return _ground_manifold(clip_flat_back(base + chev, z_min=0.0), center_xy=True)


def build_c009_p02_dead_ringer_watch() -> mf.Manifold:
    """Spy's Dead-Ringer Pocket Watch Fob (make_pocket_watch_or_clock_dial('chrono_tech'), Ø52mm, bail + Ø8x2 magnet)."""
    return make_pocket_watch_or_clock_dial(
        dia_mm=52.0, z_thick=9.2, style="chrono_tech", include_hands=True, with_top_bail=True, mount="magnet",
    )


def build_c009_p03_spy_cufflink() -> mf.Manifold:
    """Spy's Art-Deco Gentleman Cufflink (Z=0 flat, pinstripe bevels + flush stitch tunnel)."""
    body = _chamfered_box(22.0, 16.0, 5.4, bevel=1.2, cx=0.0, cy=0.0, z0=0.0)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.4, 3.2, z_base=3.0, z_girdle=5.2, z_apex=6.8)
    ribs = mirror_x_union(_chamfered_box(1.6, 11.5, 1.4, bevel=0.3, cx=7.2, cy=0.0, z0=4.8))
    m = clip_flat_back(body + gem + ribs, z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, 0.0, 0.0, bar_width=3.0, bar_thick=1.25, tunnel_w=2.2, tunnel_h=1.4, pocket_len=2.2, axis="x")
    return _ground_manifold(m, center_xy=True)


def build_c009_p04_electro_sapper_patch() -> mf.Manifold:
    """Spy Electro-Sapper Relay Panel Patch (54x42mm, Z=0 flat, dual VU-meter dials, brooch + Ø8.2mm magnet)."""
    body = _beveled_poly(_rounded_rect_poly(54.0, 42.0, 4.5, 6), z_thick=6.8, bevel=1.4, bot_bevel=0.35, name="sapper_body")
    dials = mirror_x_union(
        _revolved_stepped_disc(r_outer=11.0, z_total=8.8, z_floor=6.6, rim_w=2.4, n_seg=40).translate([12.5, 4.5, 0.0])
        + make_domed_bead_mm(12.5, 4.5, 2.4, 2.4, z_base=6.0, z_foot=7.8, z_peak=9.2, n_ang=16, n_rad=5)
    )
    sw = _chamfered_box(14.0, 5.2, 2.6, bevel=0.5, cx=0.0, cy=-12.0, z0=6.2)
    bolts = [_hex_bolt_boss(sx * 22.0, sy * 16.0, 1.8, 4.0, 7.4) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)]
    m = clip_flat_back(body + dials + sw + union_all(bolts), z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=26.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])
    return _ground_manifold(m, center_xy=True)


def build_c009_p05_scout_belt_buckle() -> mf.Manifold:
    """Scout Speed-Star Belt Buckle (56x38mm, Z=0 flat, dual 25mm webbing slots + raised star)."""
    body = _beveled_poly(_rounded_rect_poly(56.0, 38.0, 6.0, 6), z_thick=7.4, bevel=1.45, bot_bevel=0.35, name="scout_bkl")
    s1 = _beveled_slot_cutter(5.4, 26.2, 0.0, 7.4, flare=0.8, cx=-19.0, cy=0.0)
    s2 = _beveled_slot_cutter(5.4, 26.2, 0.0, 7.4, flare=0.8, cx=19.0, cy=0.0)
    star = make_radial_star_mm(0.0, 0.0, 5, 11.5, 11.5, 4.8, z_base=5.2, z_skirt=7.0, z_valley=8.0, z_apex=9.6)
    m = clip_flat_back((body - (s1 + s2)) + star, z_min=0.0)
    m = apply_magnet_pocket(m, 0.0, 0.0, dia=6.2, depth=2.0)
    return _ground_manifold(m, center_xy=True)


# ===========================================================================
# 11. C010 — CHELL & APERTURE SCIENCE (Portal / Portal 2)
# ===========================================================================
def build_c010_h01_long_fall_boot_bracket() -> mf.Manifold:
    """Curved Aperture Long-Fall Boot Decorative Heel-Spring Calf Brackets (1-axis calf wrap, 2x 25mm webbing bridges!)."""
    parts: list[mf.Manifold] = []
    cuts: list[mf.Manifold] = []

    # 1. Iconic Portal 2 ceramic-white aerodynamic curved shin/calf exoskeleton frame (108 x 162 mm)
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-38.0, 80.0], [38.0, 80.0], [52.0, 56.0], [46.0, 8.0],
        [42.0, -48.0], [32.0, -78.0], [-32.0, -78.0], [-42.0, -48.0],
        [-46.0, 8.0], [-52.0, 56.0],
    ], dtype=np.float64)), max_edge=3.2)
    shell = _beveled_poly(outer, z_thick=7.4, bevel=1.9, bot_bevel=0.45, name="lfb_shell")
    parts.append(shell)

    # Pierced aerodynamic weight-reduction windows framing the central leaf-spring strut!
    win_r = _beveled_poly(
        np.array([[12.0, 58.0], [34.0, 52.0], [30.0, 12.0], [12.0, 14.0]], dtype=np.float64),
        z_thick=12.0, bevel=1.2, z_base=-2.0, bot_bevel=0.0, name="lfb_win_up",
    )
    win_lo_r = _beveled_poly(
        np.array([[13.0, -16.0], [28.0, -18.0], [24.0, -54.0], [13.0, -52.0]], dtype=np.float64),
        z_thick=12.0, bevel=1.0, z_base=-2.0, bot_bevel=0.0, name="lfb_win_lo",
    )
    cuts.append(mirror_x_union(win_r + win_lo_r))

    # 2. Iconic black-and-white sculpted dorsal leaf-spring shock-absorber arch spine!
    sp_L = np.array([[-11.5, -76.0], [-14.0, -30.0], [-14.0, 20.0], [-11.5, 76.0]], dtype=np.float64)
    sp_R = np.column_stack([-sp_L[:, 0], sp_L[:, 1]])
    spring_spine = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            sp_L, sp_R,
            prof_concave_fluted_band(z_foot=4.5, z_rim_in=12.5, z_rim_out=12.5, z_floor=8.8),
            n_s=72, n_u=24, z_base=0.0, name="lfb_spring_spine",
        )
    )
    # Stepped circular Aperture ankle/calf shock-pivot hub disc with 6 hex bolts & domed bearing cap!
    hub = _revolved_stepped_disc(r_outer=22.0, z_total=13.4, z_floor=9.8, rim_w=4.4, n_seg=56).translate([0.0, -4.0, 0.0])
    hub_cap = make_domed_bead_mm(0.0, -4.0, 9.2, 9.2, z_base=8.0, z_foot=12.2, z_peak=15.6, n_ang=28, n_rad=8)
    hub_bolts = [
        _hex_bolt_boss(18.5 * math.cos(math.radians(k * 60.0)), -4.0 + 18.5 * math.sin(math.radians(k * 60.0)), 2.2, 8.0, 14.2)
        for k in range(6)
    ]
    # Top & bottom shock-absorber clamp crossbars + flanking bolts
    top_bar = _chamfered_box(74.0, 14.0, 9.6, bevel=1.5, cx=0.0, cy=68.0, z0=0.0)
    bot_bar = _chamfered_box(62.0, 15.0, 9.6, bevel=1.5, cx=0.0, cy=-67.0, z0=0.0)
    bar_bolts = [
        _hex_bolt_boss(sx * x, y, 2.4, 5.0, 10.6)
        for sx in (-1.0, 1.0) for (x, y) in [(30.0, 68.0), (24.0, -67.0)]
    ]
    parts.extend([spring_spine, hub, hub_cap, top_bar, bot_bar] + hub_bolts + bar_bolts)

    flat = clip_flat_back_mm((union_all(parts) - union_all(cuts)))
    # 2 hidden underside 25mm boot-strap webbing bridges (top calf + ankle!)
    brs = [
        _make_clean_underside_bridge(0.0, 68.0, tun_w=26.0, tun_h=3.4, length=12.0, axis="x", base_embed=1.6),
        _make_clean_underside_bridge(0.0, -67.0, tun_w=26.0, tun_h=3.4, length=12.0, axis="x", base_embed=1.6),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=58.0, r_vert=None, bridges=None, max_edge_mm=2.6)


def build_c010_h02_aperture_shutter_badge() -> mf.Manifold:
    """Aperture Laboratories 8-Blade Camera-Shutter Chest Badge (Ø72mm, Z=0 flat, brooch + Ø8x2 magnet)."""
    r_o = 36.0
    z_fl, z_tot = 4.0, 7.6
    base = _revolved_stepped_disc(r_outer=r_o, z_total=z_tot, z_floor=z_fl, rim_w=4.8, n_seg=72)
    # 8 radial precision laboratory bezel screws + recessed calibration notches
    bolts = [_hex_bolt_boss(33.5 * math.cos(math.radians(k * 45.0)), 33.5 * math.sin(math.radians(k * 45.0)), 1.85, z_fl, z_tot + 0.6) for k in range(8)]

    # 8 individually sculpted beveled spiral Aperture Science iris shutter blades!
    # Exact geometric iris construction: each blade sits between two tangent chords of the inner octagon
    # with crisp deep paint V-groove separation trenches!
    blades: list[mf.Manifold] = []
    r_in = 10.6
    r_out_b = 29.4
    for k in range(8):
        a0 = k * (math.pi / 4.0)
        a1 = a0 + math.radians(34.0)  # leaves a crisp 11-deg / ~2.4mm paint V-groove gap between blades!
        # Construct tapered spiral shutter blade polygon
        p0 = (r_in * math.cos(a0 + 0.10), r_in * math.sin(a0 + 0.10))
        p1 = (r_in * math.cos(a0 + math.pi / 4.0 - 0.04), r_in * math.sin(a0 + math.pi / 4.0 - 0.04))
        p2 = (r_out_b * math.cos(a1 + 0.24), r_out_b * math.sin(a1 + 0.24))
        p3 = (r_out_b * math.cos(a0 + 0.18), r_out_b * math.sin(a0 + 0.18))
        # Subtle curved outer arc along r_out_b for authentic Aperture circular iris contour!
        arc_pts = [p0, p1]
        for a in np.linspace(a1 + 0.24, a0 + 0.18, 6):
            arc_pts.append((r_out_b * math.cos(a), r_out_b * math.sin(a)))
        blade = _beveled_poly(np.asarray(arc_pts, dtype=np.float64), z_thick=4.2, bevel=0.85, z_base=z_fl - 0.3, bot_bevel=0.0, center_peak_add=0.3, name=f"ap_blade_{k}")
        blades.append(blade)

    # Subtle recessed central octagonal iris rim + domed optical sensor pips on outer ring
    ang8 = np.linspace(0.0, 2.0 * math.pi, 8, endpoint=False) + math.pi / 8.0
    iris_o = np.column_stack([11.2 * np.cos(ang8), 11.2 * np.sin(ang8)])
    iris_i = np.column_stack([8.4 * np.cos(ang8), 8.4 * np.sin(ang8)])
    iris_ring = make_beveled_frame_ring(iris_o, 0.5 * (iris_o + iris_i), iris_i, z_base=z_fl - 0.3, z_outer_lip=z_fl + 1.0, z_ridge=z_fl + 2.0, z_inner_lip=z_fl + 0.8, name="ap_iris")
    pips = [
        make_domed_bead_mm(33.5 * math.cos(math.radians(k * 45.0 + 22.5)), 33.5 * math.sin(math.radians(k * 45.0 + 22.5)), 1.5, 1.5, z_base=z_fl, z_foot=z_tot - 0.3, z_peak=z_tot + 0.8, n_ang=16, n_rad=5)
        for k in range(8)
    ]

    m = clip_flat_back(union_all([base, iris_ring] + blades + bolts + pips), z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=32.5, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])
    return _ground_manifold(m, center_xy=True)


def build_c010_h03_companion_cube_charm() -> mf.Manifold:
    """Weighted Companion Cube Faceted Belt Charm / Pin (58x58mm, Z=0 flat, corner bumpers, sculpted heart, brooch+magnet!)."""
    S = 54.0
    Z = 10.6
    # Core testing-cube grey frame body
    core = _beveled_poly(_rounded_rect_poly(S, S, 5.0, 6), z_thick=Z - 1.6, bevel=1.6, bot_bevel=0.4, name="cc_core")
    # Recessed pink/grey mechanical cross channels dividing the 4 corner bumper quadrants
    ch_x = _chamfered_box(S + 2.0, 12.0, 3.0, bevel=0.5, cx=0.0, cy=0.0, z0=Z - 4.0)
    ch_y = _chamfered_box(12.0, S + 2.0, 3.0, bevel=0.5, cx=0.0, cy=0.0, z0=Z - 4.0)
    body = core - (ch_x + ch_y)

    # 4 iconic stepped white Aperture corner bumper armor caps with chamfered outer ledges!
    bumpers: list[mf.Manifold] = []
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            # L-shaped heavy beveled corner bumper cap
            b_pts = np.array([
                [sx * 8.5, sy * 29.0], [sx * 29.0, sy * 29.0], [sx * 29.0, sy * 8.5],
                [sx * 19.0, sy * 8.5], [sx * 19.0, sy * 19.0], [sx * 8.5, sy * 19.0],
            ], dtype=np.float64)
            bumpers.append(_beveled_poly(b_pts, z_thick=Z + 0.8, bevel=1.5, z_base=0.0, bot_bevel=0.35, name="cc_bumper"))
            bumpers.append(_hex_bolt_boss(sx * 23.2, sy * 23.2, 2.2, 6.0, Z + 1.5))

    # Central stepped circular pink-rimmed medallion disc housing the iconic Companion Heart!
    med = _revolved_stepped_disc(r_outer=18.0, z_total=Z + 0.6, z_floor=Z - 2.4, rim_w=3.2, n_seg=64)
    # Sculpted symmetrical Companion Cube Heart (built from smooth continuous parametric heart curve!)
    t_h = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
    hx = 0.62 * (16.0 * np.power(np.sin(t_h), 3.0))
    hy = 0.62 * (13.0 * np.cos(t_h) - 5.0 * np.cos(2.0 * t_h) - 2.0 * np.cos(3.0 * t_h) - np.cos(4.0 * t_h)) + 1.2
    heart = _beveled_poly(np.column_stack([hx, hy]), z_thick=3.8, bevel=1.15, z_base=Z - 2.6, bot_bevel=0.0, center_peak_add=0.9, name="cc_heart")
    # 8 perimeter micro-domed rivets around circular heart ring + top optional belt charm eyelet
    rivs = [
        make_domed_bead_mm(16.4 * math.cos(math.radians(k * 45.0)), 16.4 * math.sin(math.radians(k * 45.0)), 1.5, 1.5, z_base=Z - 2.0, z_foot=Z + 0.2, z_peak=Z + 1.3, n_ang=16, n_rad=5)
        for k in range(8)
    ]
    bail_gus = _chamfered_box(9.6, 7.0, 6.2, bevel=0.9, cx=0.0, cy=27.2, z0=0.0)
    bail = make_jump_ring_eyelet(0.0, 30.8, outer_r=5.4, hole_r=2.5, z_base=0.0, z_top=6.2, bevel=0.8, n_seg=32)

    m = clip_flat_back(union_all([body, med, heart, bail_gus, bail] + bumpers + rivs), z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])
    return _ground_manifold(m, center_xy=True)


def build_c010_p01_test_subject_id_frame() -> mf.Manifold:
    """Aperture Test-Subject '01' Jumpsuit ID Card Frame (horizontal CR80 + raised '01' header)."""
    base = make_tactical_id_card_holder(card_w_mm=54.0, card_h_mm=86.0, orientation="horizontal", bevel_style="corporate_clean")
    bb = base.bounding_box()
    y_hdr = bb[4] - 7.5
    plaque = _chamfered_box(22.0, 10.5, 2.2, bevel=0.45, cx=28.0, cy=y_hdr, z0=4.8)
    txt = _extrude_text_manifold("01", font_size=7.5, z_height=1.5, max_w=17.0, max_h=8.0, z_base=6.8, cx=28.0, cy=y_hdr)
    # Mini 4-blade aperture mark on opposite side of header
    badge_l = make_radial_star_mm(-28.0, y_hdr, 8, 4.4, 3.6, 2.4, z_base=4.8, z_skirt=5.6, z_valley=6.4, z_apex=7.4)
    return _ground_manifold(clip_flat_back(base + plaque + txt + badge_l, z_min=0.0), center_xy=True)


def build_c010_p02_portal_lapel_stud() -> mf.Manifold:
    """Orange & Blue Portal Oval Lapel Stud (26x38mm, Z=0 flat, Ø6.2mm magnet + flush stitch tunnel)."""
    ang = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
    o_ov = np.column_stack([13.0 * np.cos(ang), 19.0 * np.sin(ang)])
    i_ov = np.column_stack([8.2 * np.cos(ang), 14.0 * np.sin(ang)])
    base = _beveled_poly(o_ov, z_thick=5.4, bevel=1.1, bot_bevel=0.35, name="portal_base")
    dish = _beveled_poly(i_ov, z_thick=2.2, bevel=0.5, z_base=3.8, bot_bevel=0.0, name="portal_dish")
    rim = make_beveled_frame_ring(o_ov * 0.96, 0.5 * (o_ov * 0.96 + i_ov), i_ov, z_base=2.5, z_outer_lip=4.8, z_ridge=6.4, z_inner_lip=4.6, name="portal_rim")
    m = clip_flat_back((base - dish) + rim, z_min=0.0)
    m = apply_magnet_pocket(m, 0.0, 0.0, dia=6.2, depth=1.9)
    return _ground_manifold(m, center_xy=True)


def build_c010_p03_jumpsuit_snap_buckle() -> mf.Manifold:
    """Aperture Jumpsuit Snap Buckle (48x36mm, Z=0 flat, twin 25mm webbing slots + hex center boss)."""
    outer = _rounded_rect_poly(48.0, 36.0, 5.5, 6)
    body = _beveled_poly(outer, z_thick=7.8, bevel=1.45, bot_bevel=0.35, name="ap_buckle")
    s1 = _beveled_slot_cutter(5.4, 26.2, 0.0, 7.8, flare=0.8, cx=-15.5, cy=0.0)
    s2 = _beveled_slot_cutter(5.4, 26.2, 0.0, 7.8, flare=0.8, cx=15.5, cy=0.0)
    ang6 = np.linspace(0.0, 2.0 * math.pi, 6, endpoint=False)
    hex_btn = _beveled_poly(np.column_stack([7.4 * np.cos(ang6), 7.4 * np.sin(ang6)]), z_thick=2.6, bevel=0.65, z_base=6.6, bot_bevel=0.0, name="ap_bkl_btn")
    bolts = [_hex_bolt_boss(sx * 7.2, sy * 12.5, 1.8, 5.0, 8.4) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)]
    m = clip_flat_back((body - (s1 + s2)) + hex_btn + union_all(bolts), z_min=0.0)
    m = apply_magnet_pocket(m, 0.0, 0.0, dia=6.2, depth=2.0)
    return _ground_manifold(m, center_xy=True)


def build_c010_p04_chamber_01_sign() -> mf.Manifold:
    """Aperture Test-Chamber '01' Warning Tile Badge (52x52mm, Z=0 flat, brooch bay + Ø8.2mm magnet)."""
    return make_chamfered_faction_badge(52.0, 52.0, shape="rect_chamfer", z_thick=6.4, recess_depth=1.8, emblem_style="numeral", numeral_text="01", mount="brooch_magnet")


def build_c010_p05_aperture_armor_trim() -> mf.Manifold:
    """Aperture Ceramic Suit Trim Clasp (52x30mm, Z=0 flat, dual portal channels + twin stitch tunnels)."""
    body = _beveled_poly(_rounded_rect_poly(52.0, 30.0, 6.0, 6), z_thick=6.6, bevel=1.5, bot_bevel=0.35, name="ap_trim")
    ch1 = _chamfered_box(34.0, 4.4, 2.0, bevel=0.4, cx=0.0, cy=5.2, z0=5.4)
    ch2 = _chamfered_box(34.0, 4.4, 2.0, bevel=0.4, cx=0.0, cy=-5.2, z0=5.4)
    bolts = [_hex_bolt_boss(sx * 20.5, sy * 8.5, 1.8, 4.0, 7.2) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)]
    m = clip_flat_back((body - (ch1 + ch2)) + union_all(bolts), z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, -12.0, 0.0, bar_width=3.2, bar_thick=1.3, tunnel_w=2.4, tunnel_h=1.45, pocket_len=2.2, axis="y")
    m = apply_recessed_stitch_tunnel(m, 12.0, 0.0, bar_width=3.2, bar_thick=1.3, tunnel_w=2.4, tunnel_h=1.45, pocket_len=2.2, axis="y")
    return _ground_manifold(m, center_xy=True)


# ===========================================================================
# 12. Complete Character Pack Specifications (`C001`–`C010`)
# ===========================================================================
def get_mw117_specs() -> list[dict[str, Any]]:
    return [
        # --- C001: Lotus / Natah ---
        {
            "code": "C001",
            "slug": "Lotus_Natah",
            "name": "Lotus / Natah (Warframe)",
            "palette": ["#D8B154", "#4A3468"],
            "plate_groups": [
                ("main", "Orokin Prime Gold Heroes & Trim", "#D8B154", 1),
                ("accent", "Void Purple Medallion & Accent Hardware", "#4A3468", 2),
            ],
            "notes": (
                "Canon Orokin & Sentient Lotus hardware pack featuring an adult-head-contoured "
                "Lotus Forehead Crest Diadem (`H01`), 5-petal Lotus Chest Filigree Medallion (`H02`), "
                "clavicle-contoured Orokin Gold Collar Yoke (`H03`), plus lapel crests, sleeve clasps, and drop beads."
            ),
            "flagged": [
                {
                    "name": "Full Lotus / Natah Biomechanical Helmet Cowl",
                    "print_qty": 1,
                    "reason": "Full organic sculptural Sentient helmet dome with compound cranial ribbing best suited for dedicated manual helmet sculpt.",
                    "ref_file": "01_lotus_natah_direct_wf_lotus_official.png",
                    "crop_frac": (0.16, 0.0, 0.84, 0.48),
                },
            ],
            "parts": [
                {
                    "id": "H01", "slug": "Curved_Lotus_Orokin_Diadem", "qty": 1,
                    "hero": True, "curved": True, "symmetric": True, "needs_supports": True,
                    "zone": "Forehead / Brow Crown",
                    "mount": "3 hidden pre-slotted underside MW_66 hair-clip/elastic bridges",
                    "plate_group": "main", "builder": build_c001_h01_lotus_diadem,
                },
                {
                    "id": "H02", "slug": "Lotus_Emblem_Chest_Medallion", "qty": 1,
                    "hero": True, "curved": False, "symmetric": True, "needs_supports": False,
                    "zone": "Center Chest Brooch",
                    "mount": "Flush 32mm brooch bar-pin bay + twin Ø8x2mm magnet pockets",
                    "plate_group": "accent", "builder": build_c001_h02_lotus_chest_medallion,
                },
                {
                    "id": "H03", "slug": "Curved_Orokin_Collar_Yoke", "qty": 1,
                    "hero": True, "curved": True, "symmetric": True, "needs_supports": True,
                    "zone": "Clavicle / Collar Yoke",
                    "mount": "2 hidden pre-slotted underside sew-in/elastic bridges",
                    "plate_group": "main", "builder": build_c001_h03_orokin_collar_yoke,
                },
                {
                    "id": "H04", "slug": "Curved_Lotus_Mantle_Pauldron", "qty": 2,
                    "hero": True, "curved": True, "symmetric": True, "needs_supports": True,
                    "zone": "Left & Right Mantle Shoulders",
                    "mount": "2 hidden pre-slotted underside 14mm webbing strap bridges",
                    "plate_group": "main", "builder": build_c001_h04_lotus_mantle_pauldron,
                },
                {
                    "id": "P01", "slug": "Lotus_Lapel_Pin_Crest", "qty": 2,
                    "hero": False, "curved": False, "symmetric": True, "needs_supports": False,
                    "zone": "Collar / Lapel Pair",
                    "mount": "Flush Ø6x2mm rear magnet pocket",
                    "plate_group": "accent", "builder": build_c001_p01_lotus_lapel_pin,
                },
                {
                    "id": "P02", "slug": "Orokin_Sleeve_Trim_Clasp", "qty": 4,
                    "hero": False, "curved": False, "symmetric": True, "needs_supports": False,
                    "zone": "Cuff / Sleeve Trim",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel",
                    "plate_group": "main", "builder": build_c001_p02_sleeve_trim_clasp,
                },
                {
                    "id": "P03", "slug": "Orokin_Drop_Bead_Pendant", "qty": 6,
                    "hero": False, "curved": False, "symmetric": True, "needs_supports": False,
                    "zone": "Dangling Trim Pendants",
                    "mount": "Top reinforced jump-ring eyelet (bail only)",
                    "plate_group": "main", "builder": build_c001_p03_orokin_drop_bead,
                },
                {
                    "id": "P04", "slug": "Orokin_Waist_Sash_Plaque", "qty": 1,
                    "hero": False, "curved": False, "symmetric": True, "needs_supports": False,
                    "zone": "Waist Sash Center Medallion",
                    "mount": "28mm brooch bar-pin bay + Ø8x2mm magnet pocket",
                    "plate_group": "accent", "builder": build_c001_p04_orokin_sash_plaque,
                },
                {
                    "id": "P05", "slug": "Lotus_Shoulder_Ribbon_Clasp", "qty": 2,
                    "hero": False, "curved": False, "symmetric": True, "needs_supports": False,
                    "zone": "Shoulder Cape / Ribbon Clasps",
                    "mount": "Flush Ø6x2mm rear magnet pocket",
                    "plate_group": "main", "builder": build_c001_p05_lotus_shoulder_clasp,
                },
            ],
        },

        # --- C002: Excalibur Umbra / Tenno Prime ---
        {
            "code": "C002",
            "slug": "Excalibur_Umbra",
            "name": "Excalibur Umbra / Tenno Prime (Warframe)",
            "palette": ["#D8B154", "#242832"],
            "plate_groups": [
                ("main", "Orokin Prime Gold Armor & Relics", "#D8B154", 1),
                ("accent", "Umbra Obsidian Trim & Pins", "#242832", 2),
            ],
            "notes": (
                "Canonical Excalibur Umbra & Orokin Prime cosplay kit featuring shoulder-contoured "
                "Orokin Gold Shoulder Armor Crests (`H01`, `x2`), a faceted Ayatan Star Medallion (`H02`), "
                "chest-curved Umbra Scarf-Clasp Crescent Buckle (`H03`), Forma puzzle charm, Tenno crest, and belt studs."
            ),
            "flagged": [
                {
                    "name": "Excalibur Umbra Biomechanical Warframe Helmet",
                    "print_qty": 1,
                    "reason": "Full enclosed organic biomechanical Warframe helmet sculpt with central blade horn queued for manual sculpt.",
                    "ref_file": "01_excalibur_umbra_direct_wf_excalibur_umbra.png",
                    "crop_frac": (0.18, 0.0, 0.82, 0.44),
                },
            ],
            "parts": [
                {
                    "id": "H01", "slug": "Curved_Orokin_Shoulder_Crest", "qty": 2,
                    "hero": True, "curved": True, "symmetric": True, "needs_supports": True,
                    "zone": "Left & Right Shoulders",
                    "mount": "2 hidden underside 14mm webbing strap bridges",
                    "plate_group": "main", "builder": build_c002_h01_umbra_shoulder_crest,
                },
                {
                    "id": "H02", "slug": "Ayatan_Star_Cosplay_Medallion", "qty": 1,
                    "hero": True, "curved": False, "symmetric": True, "needs_supports": False,
                    "zone": "Chest / Relic Medallion",
                    "mount": "28mm brooch bar-pin bay + Ø8x2mm magnet pocket + top chain bail",
                    "plate_group": "main", "builder": build_c002_h02_ayatan_star_medallion,
                },
                {
                    "id": "H03", "slug": "Curved_Umbra_Scarf_Clasp", "qty": 1,
                    "hero": True, "curved": True, "symmetric": True, "needs_supports": True,
                    "zone": "Upper Chest Scarf Clasp",
                    "mount": "2 hidden underside 12mm elastic/scarf bridges",
                    "plate_group": "main", "builder": build_c002_h03_umbra_scarf_clasp,
                },
                {
                    "id": "P01", "slug": "Forma_Puzzle_Charm_Pin", "qty": 2,
                    "hero": False, "curved": False, "symmetric": False, "needs_supports": False,
                    "zone": "Belt / Bag Relic Charm",
                    "mount": "Ø8x2mm rear magnet pocket + top jump-ring eyelet",
                    "plate_group": "main", "builder": build_c002_p01_forma_charm_pin,
                },
                {
                    "id": "P02", "slug": "Tenno_Lotus_Lapel_Crest", "qty": 2,
                    "hero": False, "curved": False, "symmetric": True, "needs_supports": False,
                    "zone": "Collar / Jacket Lapel",
                    "mount": "24mm brooch bar-pin channel + Ø6x2mm magnet pocket",
                    "plate_group": "accent", "builder": build_c002_p02_tenno_lapel_crest,
                },
                {
                    "id": "P03", "slug": "Orokin_Belt_Stud", "qty": 6,
                    "hero": False, "curved": False, "symmetric": True, "needs_supports": False,
                    "zone": "Waist Belt & Scarf Trim",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel",
                    "plate_group": "accent", "builder": build_c002_p03_orokin_belt_stud,
                },
                {
                    "id": "P04", "slug": "Umbral_Polarity_Crest_Plaque", "qty": 1,
                    "hero": False, "curved": False, "symmetric": True, "needs_supports": False,
                    "zone": "Chest / Belt Umbral Relic Plaque",
                    "mount": "26mm brooch bar-pin bay + Ø8x2mm magnet pocket",
                    "plate_group": "main", "builder": build_c002_p04_umbral_polarity_plaque,
                },
                {
                    "id": "P05", "slug": "Orokin_Prime_Gauntlet_Plate", "qty": 2,
                    "hero": False, "curved": False, "symmetric": True, "needs_supports": False,
                    "zone": "Forearm Gauntlet Trim Pair",
                    "mount": "Twin flush Z=0 recessed sew-in stitch tunnels",
                    "plate_group": "accent", "builder": build_c002_p05_prime_gauntlet_plate,
                },
            ],
        },

        # --- C003: Arthur & The Hex — Warframe: 1999 ---
        {
            "code": "C003",
            "slug": "Arthur_The_Hex_1999",
            "name": "Arthur & The Hex - Warframe: 1999 (Warframe)",
            "palette": ["#5D6B5E", "#C89D46"],
            "plate_groups": [
                ("main", "Hollvania Tactical Olive Hardware", "#5D6B5E", 1),
                ("accent", "1999 Brass & Hex Faction Hardware", "#C89D46", 2),
            ],
            "notes": (
                "Warframe: 1999 Protoframe tactical kit featuring a forearm-contoured Höllvania Comms-Cuff (`H01`), "
                "The Hex 6-Segment Faction Chest Badge (`H02`), embossed `'1999'` Cobra Belt Buckle (`H03`), "
                "1999 military dog tags, CR80 tactical lanyard ID holder, and radio zip-pulls."
            ),
            "flagged": [],
            "parts": [
                {
                    "id": "H01", "slug": "Hollvania_1999_Pager_WristDeck", "qty": 1,
                    "hero": True, "curved": False, "symmetric": False, "needs_supports": False,
                    "zone": "Forearm / Wrist Retro-Tech Pager Deck",
                    "mount": "Dual flush Z=0 25mm forearm webbing tunnels + rear Ø8x2mm magnet bay",
                    "plate_group": "main", "builder": build_c003_h01_hollvania_comms_cuff,
                },
                {
                    "id": "H02", "slug": "The_Hex_6Segment_Chest_Badge", "qty": 1,
                    "hero": True, "curved": False, "symmetric": True, "needs_supports": False,
                    "zone": "Chest / Shoulder Syndicate Emblem",
                    "mount": "32mm brooch bar-pin bay + twin Ø8x2mm magnet pockets",
                    "plate_group": "accent", "builder": build_c003_h02_the_hex_badge,
                },
                {
                    "id": "H03", "slug": "Hollvania_1999_Cobra_Buckle", "qty": 1,
                    "hero": True, "curved": False, "symmetric": False, "needs_supports": False,
                    "zone": "Tactical Waist Belt (38mm)",
                    "mount": "Dual beveled 38mm webbing strap slots + rear Ø8x2mm magnet bay",
                    "plate_group": "main", "builder": build_c003_h03_hollvania_cobra_buckle,
                },
                {
                    "id": "P01", "slug": "Military_1999_Dog_Tags", "qty": 2,
                    "hero": False, "curved": False, "symmetric": False, "needs_supports": False,
                    "zone": "Neck Ball-Chain Tag",
                    "mount": "Top reinforced chain eyelet (bail only)",
                    "plate_group": "accent", "builder": build_c003_p01_1999_dog_tags,
                },
                {
                    "id": "P02", "slug": "Tactical_Lanyard_ID_Holder", "qty": 1,
                    "hero": False, "curved": False, "symmetric": True, "needs_supports": False,
                    "zone": "Chest / Belt Lanyard ID (CR80)",
                    "mount": "Top beveled 16.5mm lanyard clip slot + rear thumb push-out",
                    "plate_group": "main", "builder": build_c003_p02_lanyard_id_holder,
                },
                {
                    "id": "P03", "slug": "Hollvania_Radio_Zip_Pull", "qty": 4,
                    "hero": False, "curved": False, "symmetric": True, "needs_supports": False,
                    "zone": "Tactical Jacket Zippers",
                    "mount": "Top reinforced keyring eyelet (bail only)",
                    "plate_group": "accent", "builder": build_c003_p03_radio_zip_pull,
                },
                {
                    "id": "P04", "slug": "Hollvania_1999_Cassette_Charm", "qty": 1,
                    "hero": False, "curved": False, "symmetric": False, "needs_supports": False,
                    "zone": "Belt / Pouch Retro 1999 Tape Charm",
                    "mount": "Twin flush Ø6x2mm rear magnet pockets + keyring eyelet",
                    "plate_group": "accent", "builder": build_c003_p04_1999_cassette_charm,
                },
                {
                    "id": "P05", "slug": "Protoframe_Shoulder_Patch", "qty": 2,
                    "hero": False, "curved": False, "symmetric": True, "needs_supports": False,
                    "zone": "Jacket Shoulder Patch Pair",
                    "mount": "28mm brooch bar-pin bay + Ø8x2mm magnet pocket",
                    "plate_group": "main", "builder": build_c003_p05_protoframe_patch,
                },
            ],
        },

        # --- C004: Operator & Drifter ---
        {
            "code": "C004",
            "slug": "Operator_Drifter",
            "name": "Operator & Drifter (Warframe)",
            "palette": ["#D8B154", "#283344"],
            "plate_groups": [
                ("main", "Orokin Ki'Teer Gold Cosmetics", "#D8B154", 1),
                ("accent", "Zariman Void Suit Hardware", "#283344", 2),
            ],
            "notes": (
                "Canonical Operator & Drifter Tenno cosmetics kit featuring an adult-brow-contoured "
                "Ki'Teer Facial Diadem Headband (`H01`), helix-contoured Twin Orokin Acoustic Ear-Cuffs (`H02`, `x2`), "
                "Zariman / Focus-School Chest Medallion (`H03`), Somatics temple inlays, suit belt clasps, and collar pins."
            ),
            "flagged": [],
            "parts": [
                {
                    "id": "H01", "slug": "Curved_KiTeer_Facial_Diadem", "qty": 1,
                    "hero": True, "curved": True, "symmetric": True, "needs_supports": True,
                    "zone": "Forehead / Brow Diadem",
                    "mount": "3 hidden underside MW_66 hair-clip/elastic bridges",
                    "plate_group": "main", "builder": build_c004_h01_kiteer_diadem,
                },
                {
                    "id": "H02", "slug": "Curved_Orokin_Ear_Cuff_Pendant", "qty": 2,
                    "hero": True, "curved": True, "symmetric": False, "needs_supports": True,
                    "zone": "Left & Right Ear Helix Cuffs",
                    "mount": "2 hidden underside ear-clip/elastic bridges",
                    "plate_group": "main", "builder": build_c004_h02_orokin_ear_cuff,
                },
                {
                    "id": "H03", "slug": "Zariman_Focus_Chest_Medallion", "qty": 1,
                    "hero": True, "curved": False, "symmetric": True, "needs_supports": False,
                    "zone": "Center Chest Focus Crest",
                    "mount": "30mm brooch bar-pin bay + Ø8x2mm magnet pocket + top bail",
                    "plate_group": "main", "builder": build_c004_h03_zariman_focus_medallion,
                },
                {
                    "id": "H04", "slug": "Curved_Orokin_Crescent_VoidAmp", "qty": 1,
                    "hero": True, "curved": True, "symmetric": False, "needs_supports": True,
                    "zone": "Right Outer-Wrist Openwork Void Amp Frame",
                    "mount": "2 hidden underside 14mm elastic wrist/palm bridges",
                    "plate_group": "accent", "builder": build_c004_h04_operator_void_amp_cuff,
                },
                {
                    "id": "P01", "slug": "Somatics_Temple_Inlay_Plate", "qty": 2,
                    "hero": False, "curved": False, "symmetric": True, "needs_supports": False,
                    "zone": "Temple / Cheek Facial Inlay",
                    "mount": "Flush Ø6x2mm rear magnet / spirit-gum bay",
                    "plate_group": "main", "builder": build_c004_p01_somatics_inlay,
                },
                {
                    "id": "P02", "slug": "Zariman_Suit_Belt_Clasp", "qty": 2,
                    "hero": False, "curved": False, "symmetric": True, "needs_supports": False,
                    "zone": "Jumpsuit Waist / Harness (25mm)",
                    "mount": "Dual beveled 25mm webbing strap slots",
                    "plate_group": "accent", "builder": build_c004_p02_suit_belt_clasp,
                },
                {
                    "id": "P03", "slug": "Operator_Collar_Pin", "qty": 2,
                    "hero": False, "curved": False, "symmetric": True, "needs_supports": False,
                    "zone": "High-Collar Tip Pair",
                    "mount": "Flush Ø6x2mm rear magnet pocket",
                    "plate_group": "accent", "builder": build_c004_p03_operator_collar_pin,
                },
                {
                    "id": "P04", "slug": "Zariman_100_Hull_Plaque", "qty": 1,
                    "hero": False, "curved": False, "symmetric": False, "needs_supports": False,
                    "zone": "Shoulder / Chest Zariman 10-0 Plaque",
                    "mount": "28mm brooch bar-pin bay + Ø8x2mm magnet pocket",
                    "plate_group": "accent", "builder": build_c004_p04_zariman_100_plaque,
                },
                {
                    "id": "P05", "slug": "Drifter_Cloak_Toggle_Clasp", "qty": 2,
                    "hero": False, "curved": False, "symmetric": True, "needs_supports": False,
                    "zone": "Hooded Cloak / Poncho Front Clasp",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel",
                    "plate_group": "main", "builder": build_c004_p05_drifter_cloak_toggle,
                },
            ],
        },

        # --- C005: TF2 All-9 Class Emblem Master Badge Kit ---
        {
            "code": "C005",
            "slug": "TF2_All9_Class_Badges",
            "name": "TF2 All-9 Class Emblem Master Badge Kit (Team Fortress 2)",
            "palette": ["#B8383B", "#E8DEC5"],
            "plate_groups": [
                ("main", "TF2 Hero Class Emblem Badges (Spy, Engie, Pyro, Scout)", "#B8383B", 1),
                ("accent", "TF2 Standard Class Emblem Badges (Soldier, Demo, Heavy, Medic, Sniper)", "#E8DEC5", 2),
            ],
            "notes": (
                "Complete All-9 Team Fortress 2 Class Emblem Patch & Lapel Master Kit! Every single class badge "
                "is individually sculpted with crisp deep paint V-grooves on a dead-flat `Z = 0` backplate "
                "equipped with BOTH a recessed brooch bar-pin bay AND a flush `Ø8×2 mm` neodymium magnet pocket."
            ),
            "flagged": [],
            "parts": [
                {
                    "id": "H01", "slug": "TF2_Spy_Emblem_Badge", "qty": 1,
                    "hero": True, "curved": False, "symmetric": False, "needs_supports": False,
                    "zone": "Sleeve / Lapel Class Patch (Spy)",
                    "mount": "28mm brooch bar-pin bay + Ø8x2mm magnet pocket",
                    "plate_group": "main", "builder": build_c005_h01_spy_badge,
                },
                {
                    "id": "H02", "slug": "TF2_Engineer_Emblem_Badge", "qty": 1,
                    "hero": True, "curved": False, "symmetric": False, "needs_supports": False,
                    "zone": "Sleeve / Lapel Class Patch (Engineer)",
                    "mount": "28mm brooch bar-pin bay + Ø8x2mm magnet pocket",
                    "plate_group": "main", "builder": build_c005_h02_engineer_badge,
                },
                {
                    "id": "H03", "slug": "TF2_Pyro_Emblem_Badge", "qty": 1,
                    "hero": True, "curved": False, "symmetric": False, "needs_supports": False,
                    "zone": "Sleeve / Lapel Class Patch (Pyro)",
                    "mount": "28mm brooch bar-pin bay + Ø8x2mm magnet pocket",
                    "plate_group": "main", "builder": build_c005_h03_pyro_badge,
                },
                {
                    "id": "H04", "slug": "TF2_Scout_Emblem_Badge", "qty": 1,
                    "hero": True, "curved": False, "symmetric": False, "needs_supports": False,
                    "zone": "Sleeve / Lapel Class Patch (Scout)",
                    "mount": "28mm brooch bar-pin bay + Ø8x2mm magnet pocket",
                    "plate_group": "main", "builder": build_c005_h04_scout_badge,
                },
                {
                    "id": "P01", "slug": "TF2_Soldier_Emblem_Badge", "qty": 1,
                    "hero": False, "curved": False, "symmetric": False, "needs_supports": False,
                    "zone": "Sleeve / Lapel Class Patch (Soldier)",
                    "mount": "25mm brooch bar-pin bay + Ø8x2mm magnet pocket",
                    "plate_group": "accent", "builder": build_c005_p01_soldier_badge,
                },
                {
                    "id": "P02", "slug": "TF2_Demoman_Emblem_Badge", "qty": 1,
                    "hero": False, "curved": False, "symmetric": False, "needs_supports": False,
                    "zone": "Sleeve / Lapel Class Patch (Demoman)",
                    "mount": "25mm brooch bar-pin bay + Ø8x2mm magnet pocket",
                    "plate_group": "accent", "builder": build_c005_p02_demoman_badge,
                },
                {
                    "id": "P03", "slug": "TF2_Heavy_Emblem_Badge", "qty": 1,
                    "hero": False, "curved": False, "symmetric": False, "needs_supports": False,
                    "zone": "Sleeve / Lapel Class Patch (Heavy)",
                    "mount": "25mm brooch bar-pin bay + Ø8x2mm magnet pocket",
                    "plate_group": "accent", "builder": build_c005_p03_heavy_badge,
                },
                {
                    "id": "P04", "slug": "TF2_Medic_Emblem_Badge", "qty": 1,
                    "hero": False, "curved": False, "symmetric": True, "needs_supports": False,
                    "zone": "Sleeve / Lapel Class Patch (Medic)",
                    "mount": "25mm brooch bar-pin bay + Ø8x2mm magnet pocket",
                    "plate_group": "accent", "builder": build_c005_p04_medic_badge,
                },
                {
                    "id": "P05", "slug": "TF2_Sniper_Emblem_Badge", "qty": 1,
                    "hero": False, "curved": False, "symmetric": True, "needs_supports": False,
                    "zone": "Sleeve / Lapel Class Patch (Sniper)",
                    "mount": "25mm brooch bar-pin bay + Ø8x2mm magnet pocket",
                    "plate_group": "accent", "builder": build_c005_p05_sniper_badge,
                },
            ],
        },

        # --- C006: Engineer ---
        {
            "code": "C006",
            "slug": "TF2_Engineer",
            "name": "Engineer (Team Fortress 2)",
            "palette": ["#C88A36", "#583E2A"],
            "plate_groups": [
                ("main", "Industrial Brass Goggles, Buckle & Pins", "#C88A36", 1),
                ("accent", "Gunslinger Steel & Leather-Brown Hardware", "#583E2A", 2),
            ],
            "notes": (
                "Canonical TF2 Engineer hardware pack featuring mannequin-fitted Brass Welder Aviator Goggles (`H01`, "
                "`IPD = 64 mm` w/ brass hex nuts & louvered side shields), forearm-curved Gunslinger Mechanical Wrist/Knuckle Cuff (`H02`), "
                "Mann Co. Industrial Tool-Belt Buckle (`H03`), PDA-blueprint belt clip, wrench lapel pins, and overall brass buttons."
            ),
            "flagged": [],
            "parts": [
                {
                    "id": "H01", "slug": "Curved_Brass_Welder_Goggles", "qty": 1,
                    "hero": True, "curved": True, "symmetric": True, "needs_supports": True,
                    "zone": "Head / Hardhat Goggles (IPD 64mm)",
                    "mount": "2 hidden underside 14mm elastic strap bridges",
                    "plate_group": "main", "builder": build_c006_h01_engineer_goggles,
                },
                {
                    "id": "H02", "slug": "Curved_Gunslinger_Wrist_Cuff", "qty": 1,
                    "hero": True, "curved": True, "symmetric": True, "needs_supports": True,
                    "zone": "Right Forearm / Back-of-Hand Bionic Plate",
                    "mount": "2 hidden underside 20mm webbing strap bridges",
                    "plate_group": "accent", "builder": build_c006_h02_gunslinger_cuff,
                },
                {
                    "id": "H03", "slug": "MannCo_ToolBelt_Buckle", "qty": 1,
                    "hero": True, "curved": False, "symmetric": False, "needs_supports": False,
                    "zone": "Tool Belt Center Buckle (38mm)",
                    "mount": "Dual beveled 38mm webbing strap slots + rear Ø8x2mm magnet pocket",
                    "plate_group": "main", "builder": build_c006_h03_mannco_belt_buckle,
                },
                {
                    "id": "H04", "slug": "MiniSentry_Armored_Crest_Shield", "qty": 1,
                    "hero": True, "curved": False, "symmetric": True, "needs_supports": False,
                    "zone": "Toolbox / Overall Back Crest Shield",
                    "mount": "32mm brooch bar-pin bay + twin Ø8x2mm magnet pockets",
                    "plate_group": "accent", "builder": build_c006_h04_minisentry_crest_shield,
                },
                {
                    "id": "P01", "slug": "PDA_Blueprint_Belt_Clip", "qty": 1,
                    "hero": False, "curved": False, "symmetric": False, "needs_supports": False,
                    "zone": "Tool Belt Hip Clip",
                    "mount": "Beveled 38mm belt webbing slot",
                    "plate_group": "accent", "builder": build_c006_p01_pda_belt_clip,
                },
                {
                    "id": "P02", "slug": "Engineer_Wrench_Lapel_Pin", "qty": 2,
                    "hero": False, "curved": False, "symmetric": True, "needs_supports": False,
                    "zone": "Overall Chest / Pocket Pin",
                    "mount": "Flush Ø6x2mm rear magnet pocket",
                    "plate_group": "main", "builder": build_c006_p02_wrench_lapel_pin,
                },
                {
                    "id": "P03", "slug": "Overall_Brass_Button", "qty": 6,
                    "hero": False, "curved": False, "symmetric": True, "needs_supports": False,
                    "zone": "Denim Overall Bib & Fly",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel",
                    "plate_group": "main", "builder": build_c006_p03_overall_brass_button,
                },
                {
                    "id": "P04", "slug": "Sentry_Level3_Target_Badge", "qty": 1,
                    "hero": False, "curved": False, "symmetric": True, "needs_supports": False,
                    "zone": "Overall Chest / Toolbag Badge",
                    "mount": "25mm brooch bar-pin bay + Ø8x2mm magnet pocket",
                    "plate_group": "accent", "builder": build_c006_p04_sentry_target_badge,
                },
                {
                    "id": "P05", "slug": "Hardhat_Side_Lamp_Mount", "qty": 1,
                    "hero": False, "curved": False, "symmetric": True, "needs_supports": False,
                    "zone": "Hardhat Side Utility Mount",
                    "mount": "Flush Ø8x2mm rear magnet pocket",
                    "plate_group": "main", "builder": build_c006_p05_hardhat_lamp_mount,
                },
            ],
        },

        # --- C007: Pyro ---
        {
            "code": "C007",
            "slug": "TF2_Pyro",
            "name": "Pyro (Team Fortress 2)",
            "palette": ["#2B2D33", "#C4422D"],
            "plate_groups": [
                ("main", "Matte Rubber Charcoal Respirator & Harness", "#2B2D33", 1),
                ("accent", "Pyro Napalm Red Grenades & Buckle", "#C4422D", 2),
            ],
            "notes": (
                "Canonical TF2 Pyro cosplay hardware pack featuring a mannequin-fitted Industrial Gas-Mask Respirator "
                "Snout & Fluted Twin Filter Canister Rig (`H01a` Rigged + `H01b` Clean, `IPD = 64 mm`, exact `+2` genus lock!), "
                "3x con-safe hollow-backed Napalm-Grenade Chest Bandolier Props (`H02`), Flame-Emblem Industrial Belt Buckle (`H03`), "
                "hazmat cobra clips, nozzle collar rings, and gloved-hand zip-pulls."
            ),
            "flagged": [],
            "parts": [
                {
                    "id": "H01a", "slug": "Curved_Pyro_GasMask_Rigged", "qty": 1,
                    "hero": True, "curved": True, "symmetric": True, "needs_supports": True,
                    "expected_n_bridges": 2,
                    "zone": "Lower Face Respirator (IPD 64mm)",
                    "mount": "2 hidden underside 14mm elastic strap bridges (exact +2 genus)",
                    "plate_group": "main", "builder": lambda: _build_c007_pyro_gas_mask(with_rig=True),
                },
                {
                    "id": "H01b", "slug": "Curved_Pyro_GasMask_Clean", "qty": 1,
                    "hero": True, "curved": True, "symmetric": True, "needs_supports": True,
                    "optional_clean": True,
                    "zone": "Lower Face Respirator (Clean Display Variant)",
                    "mount": "Clean back (glue/custom strap mount)",
                    "plate_group": "main", "builder": lambda: _build_c007_pyro_gas_mask(with_rig=False),
                },
                {
                    "id": "H02", "slug": "Napalm_Grenade_Bandolier_Prop", "qty": 3,
                    "hero": True, "curved": False, "symmetric": True, "needs_supports": False,
                    "zone": "Chest Harness Bandolier (x3)",
                    "mount": "Rear 25mm webbing pass-through bridge tunnel + twin Ø8x2mm magnets",
                    "plate_group": "accent", "builder": build_c007_h02_napalm_grenade_prop,
                },
                {
                    "id": "H03", "slug": "Pyro_Flame_GasValve_Medallion", "qty": 1,
                    "hero": True, "curved": False, "symmetric": False, "needs_supports": False,
                    "zone": "Hazmat Waist Belt Flame-Valve Medallion (38mm)",
                    "mount": "Flush Z=0 rear 38mm horizontal belt-strap tunnel + twin Ø8x2mm magnets",
                    "plate_group": "accent", "builder": build_c007_h03_pyro_belt_buckle,
                },
                {
                    "id": "P01", "slug": "Hazmat_Harness_Cobra_Clip", "qty": 4,
                    "hero": False, "curved": False, "symmetric": True, "needs_supports": False,
                    "zone": "Chest & Backpack Straps (25mm)",
                    "mount": "Dual beveled 25mm webbing strap slots",
                    "plate_group": "main", "builder": build_c007_p01_hazmat_cobra_clip,
                },
                {
                    "id": "P02", "slug": "Nozzle_Collar_Ring", "qty": 2,
                    "hero": False, "curved": False, "symmetric": True, "needs_supports": False,
                    "zone": "Suit Hose / Neck Coupling",
                    "mount": "Slip-on stepped collar ring (no rear mount)",
                    "plate_group": "main", "builder": build_c007_p02_nozzle_collar_ring,
                },
                {
                    "id": "P03", "slug": "Hazmat_Suit_Zip_Pull", "qty": 4,
                    "hero": False, "curved": False, "symmetric": True, "needs_supports": False,
                    "zone": "Fireproof Suit Zippers",
                    "mount": "Top reinforced keyring eyelet (bail only)",
                    "plate_group": "accent", "builder": build_c007_p03_hazmat_zip_pull,
                },
                {
                    "id": "P04", "slug": "Propane_Tank_Valve_Wheel", "qty": 1,
                    "hero": False, "curved": False, "symmetric": False, "needs_supports": False,
                    "zone": "Back Oxygen / Propane Tank Valve Cap",
                    "mount": "Flush Ø8x2mm rear magnet pocket",
                    "plate_group": "accent", "builder": build_c007_p04_propane_valve_wheel,
                },
            ],
        },

        # --- C008: Medic ---
        {
            "code": "C008",
            "slug": "TF2_Medic",
            "name": "Medic (Team Fortress 2)",
            "palette": ["#D6D4CC", "#B83436"],
            "plate_groups": [
                ("main", "Steel/Ivory Glasses, Gauge & Coat Hardware", "#D6D4CC", 1),
                ("accent", "Medic Crimson Cross & Clamps", "#B83436", 2),
            ],
            "notes": (
                "Canonical TF2 Medic cosplay kit featuring mannequin-fitted Round Archimedes-Frame Wire-Style Glasses (`H01`, "
                "`IPD = 64 mm` w/ classic arched brass bridge), sculpted ÜberCharge Backpack Pressure Gauge Dial (`H02`), "
                "bicep-contoured Medic Cross Armband Plaque (`H03`), ÜberCharge tube strap clamps, coat buttons, and red-cross pins."
            ),
            "flagged": [
                {
                    "name": "Archimedes Shoulder Companion Dove",
                    "print_qty": 1,
                    "reason": "Organic feathered pigeon/dove shoulder companion sculpt queued for manual organic sculpt.",
                    "ref_file": "04_tf2_medic_wiki_wiki_Archimedes.png",
                    "crop_frac": (0.04, 0.04, 0.96, 0.96),
                },
            ],
            "parts": [
                {
                    "id": "H01", "slug": "Curved_Medic_Round_Glasses", "qty": 1,
                    "hero": True, "curved": True, "symmetric": True, "needs_supports": True,
                    "zone": "Face Eyewear (IPD 64mm)",
                    "mount": "2 hidden underside 14mm elastic/ear-hook bridges",
                    "plate_group": "main", "builder": build_c008_h01_medic_round_glasses,
                },
                {
                    "id": "H02", "slug": "UberCharge_Pressure_Gauge_Dial", "qty": 1,
                    "hero": True, "curved": False, "symmetric": False, "needs_supports": False,
                    "zone": "Backpack / Chest Harness Gauge",
                    "mount": "Twin Ø8x2mm rear magnet pockets + twin flush stitch tunnels",
                    "plate_group": "main", "builder": build_c008_h02_ubercharge_gauge,
                },
                {
                    "id": "H03", "slug": "Curved_Medic_Armband_Plaque", "qty": 1,
                    "hero": True, "curved": True, "symmetric": True, "needs_supports": True,
                    "zone": "Upper Arm Sleeve Armband",
                    "mount": "2 hidden underside 20mm elastic armband bridges",
                    "plate_group": "accent", "builder": build_c008_h03_medic_armband_plaque,
                },
                {
                    "id": "H04", "slug": "UberCharge_PowerCore_Plaque", "qty": 1,
                    "hero": True, "curved": False, "symmetric": True, "needs_supports": False,
                    "zone": "Backpack Center Power-Core Housing",
                    "mount": "32mm brooch bar-pin bay + twin Ø8x2mm magnet pockets",
                    "plate_group": "main", "builder": build_c008_h04_ubercharge_core_plaque,
                },
                {
                    "id": "P01", "slug": "UberCharge_Tube_Strap_Clamp", "qty": 4,
                    "hero": False, "curved": False, "symmetric": True, "needs_supports": False,
                    "zone": "Backpack Hose Routing (Ø16mm)",
                    "mount": "Twin beveled 15mm webbing strap mounting ears",
                    "plate_group": "accent", "builder": build_c008_p01_ubercharge_tube_clamp,
                },
                {
                    "id": "P02", "slug": "Lab_Coat_Button", "qty": 6,
                    "hero": False, "curved": False, "symmetric": True, "needs_supports": False,
                    "zone": "Double-Breasted Lab Coat",
                    "mount": "Flush Z=0 recessed sew-in stitch tunnel",
                    "plate_group": "main", "builder": build_c008_p02_lab_coat_button,
                },
                {
                    "id": "P03", "slug": "Medic_RedCross_Lapel_Pin", "qty": 2,
                    "hero": False, "curved": False, "symmetric": True, "needs_supports": False,
                    "zone": "Collar / Tie Lapel",
                    "mount": "22mm brooch bar-pin channel + Ø6x2mm magnet pocket",
                    "plate_group": "accent", "builder": build_c008_p03_red_cross_lapel_pin,
                },
                {
                    "id": "P04", "slug": "Hippocratic_Crest_Plaque", "qty": 1,
                    "hero": False, "curved": False, "symmetric": True, "needs_supports": False,
                    "zone": "Medical Satchel / Lab Coat Chest Plaque",
                    "mount": "28mm brooch bar-pin bay + Ø8x2mm magnet pocket",
                    "plate_group": "accent", "builder": build_c008_p04_bonesaw_crest_plaque,
                },
                {
                    "id": "P05", "slug": "Backpack_QuickConnect_Valve", "qty": 2,
                    "hero": False, "curved": False, "symmetric": True, "needs_supports": False,
                    "zone": "ÜberCharge Pack Hose Valve Ports",
                    "mount": "Flush Ø8x2mm rear magnet pocket",
                    "plate_group": "main", "builder": build_c008_p05_backpack_valve_cap,
                },
            ],
        },

        # --- C009: Spy & Scout ---
        {
            "code": "C009",
            "slug": "TF2_Spy_And_Scout",
            "name": "Spy & Scout (Team Fortress 2)",
            "palette": ["#32394A", "#C8A85A"],
            "plate_groups": [
                ("main", "Espionage Slate/Steel Props & Scout Headset", "#32394A", 1),
                ("accent", "Brass Dead-Ringer, Dog Tags & Cufflinks", "#C8A85A", 2),
            ],
            "notes": (
                "Duo TF2 Spy & Scout hardware pack featuring Spy's Art-Deco pinstripe Disguise-Kit Cigarette Case (`H01`), "
                "Spy's 100% con-safe blunt monolithic Balisong Trainer Medallion Prop (`H02`), Scout's Tactical Comms Headset Earcup "
                "w/ boom mic (`H03`), Scout's stamped dog tags, Spy's Dead-Ringer pocket watch fob, and gentleman's cufflinks."
            ),
            "flagged": [],
            "parts": [
                {
                    "id": "H01", "slug": "Spy_DisguiseKit_Cigarette_Case", "qty": 1,
                    "hero": True, "curved": False, "symmetric": False, "needs_supports": False,
                    "zone": "Suit Jacket Prop / Belt Display",
                    "mount": "32mm brooch bar-pin bay + twin Ø8x2mm magnet pockets",
                    "plate_group": "main", "builder": build_c009_h01_spy_disguise_case,
                },
                {
                    "id": "H02", "slug": "Spy_Balisong_ConSafe_Trainer", "qty": 1,
                    "hero": True, "curved": False, "symmetric": False, "needs_supports": False,
                    "zone": "Con-Safe Pocket / Belt Prop",
                    "mount": "32mm rear clip/brooch bay + Ø8x2mm magnet pocket",
                    "plate_group": "main", "builder": build_c009_h02_spy_balisong_trainer,
                },
                {
                    "id": "H03", "slug": "Scout_Tactical_Comms_Headset_Cup", "qty": 1,
                    "hero": True, "curved": False, "symmetric": False, "needs_supports": False,
                    "zone": "Scout Over-Ear Radio Headset",
                    "mount": "Top reinforced 14mm headband pass-through yoke channel",
                    "plate_group": "main", "builder": build_c009_h03_scout_headset_cup,
                },
                {
                    "id": "P01", "slug": "Scout_Military_Dog_Tags", "qty": 2,
                    "hero": False, "curved": False, "symmetric": True, "needs_supports": False,
                    "zone": "Scout Neck Ball-Chain Tags",
                    "mount": "Top reinforced chain eyelet (bail only)",
                    "plate_group": "accent", "builder": build_c009_p01_scout_dog_tags,
                },
                {
                    "id": "P02", "slug": "Spy_DeadRinger_Pocket_Watch", "qty": 1,
                    "hero": False, "curved": False, "symmetric": False, "needs_supports": False,
                    "zone": "Spy Waistcoat Watch Fob",
                    "mount": "Top chain bail + flush Ø8x2mm rear magnet pocket",
                    "plate_group": "accent", "builder": build_c009_p02_dead_ringer_watch,
                },
                {
                    "id": "P03", "slug": "Spy_Gentleman_Cufflink", "qty": 2,
                    "hero": False, "curved": False, "symmetric": True, "needs_supports": False,
                    "zone": "Dress Shirt Cuffs",
                    "mount": "Flush Z=0 recessed sew-in/shank stitch tunnel",
                    "plate_group": "accent", "builder": build_c009_p03_spy_cufflink,
                },
                {
                    "id": "P04", "slug": "Spy_ElectroSapper_Relay_Patch", "qty": 1,
                    "hero": False, "curved": False, "symmetric": True, "needs_supports": False,
                    "zone": "Spy Suit Belt / Bag Sapper Prop Patch",
                    "mount": "26mm brooch bar-pin bay + Ø8x2mm magnet pocket",
                    "plate_group": "main", "builder": build_c009_p04_electro_sapper_patch,
                },
                {
                    "id": "P05", "slug": "Scout_SpeedStar_Belt_Buckle", "qty": 1,
                    "hero": False, "curved": False, "symmetric": True, "needs_supports": False,
                    "zone": "Scout Messenger Bag / Waist Strap (25mm)",
                    "mount": "Dual beveled 25mm webbing strap slots + rear Ø6x2mm magnet",
                    "plate_group": "accent", "builder": build_c009_p05_scout_belt_buckle,
                },
            ],
        },

        # --- C010: Chell & Aperture Science ---
        {
            "code": "C010",
            "slug": "Chell_Aperture_Science",
            "name": "Chell & Aperture Science (Portal / Portal 2)",
            "palette": ["#ECEFF4", "#E87A24"],
            "plate_groups": [
                ("main", "Aperture Ceramic White Boot Frames & Badges", "#ECEFF4", 1),
                ("accent", "Test-Subject Portal Orange Accents & Buckles", "#E87A24", 2),
            ],
            "notes": (
                "Canonical Portal / Portal 2 cosplay hardware kit featuring calf-contoured Aperture Long-Fall Boot "
                "Decorative Heel-Spring Calf Brackets (`H01`, `x2`, straps directly over regular black boots!), "
                "Aperture Laboratories 8-Blade Camera-Shutter Chest Badge (`H02`), Weighted Companion Cube Charm/Pin (`H03`), "
                "Test-Subject `'01'` CR80 ID frame, orange/blue portal lapel studs, and jumpsuit snap buckles."
            ),
            "flagged": [],
            "parts": [
                {
                    "id": "H01", "slug": "Curved_LongFall_Boot_Calf_Bracket", "qty": 2,
                    "hero": True, "curved": True, "symmetric": True, "needs_supports": True,
                    "zone": "Left & Right Boot Calf/Heel Frames",
                    "mount": "2 hidden underside 25mm boot-strap webbing bridges",
                    "plate_group": "main", "builder": build_c010_h01_long_fall_boot_bracket,
                },
                {
                    "id": "H02", "slug": "Aperture_8Blade_Shutter_Badge", "qty": 1,
                    "hero": True, "curved": False, "symmetric": False, "needs_supports": False,
                    "zone": "Jumpsuit Chest / Tank Emblem",
                    "mount": "32mm brooch bar-pin bay + Ø8x2mm magnet pocket",
                    "plate_group": "main", "builder": build_c010_h02_aperture_shutter_badge,
                },
                {
                    "id": "H03", "slug": "Weighted_Companion_Cube_Charm", "qty": 1,
                    "hero": True, "curved": False, "symmetric": True, "needs_supports": False,
                    "zone": "Belt Charm / Jacket Pin",
                    "mount": "28mm brooch bar-pin bay + Ø8x2mm magnet pocket + top bail",
                    "plate_group": "main", "builder": build_c010_h03_companion_cube_charm,
                },
                {
                    "id": "P01", "slug": "Aperture_TestSubject_01_ID_Frame", "qty": 1,
                    "hero": False, "curved": False, "symmetric": False, "needs_supports": False,
                    "zone": "Jumpsuit Lanyard ID (CR80)",
                    "mount": "Top beveled 16.5mm lanyard clip slot + rear thumb push-out",
                    "plate_group": "accent", "builder": build_c010_p01_test_subject_id_frame,
                },
                {
                    "id": "P02", "slug": "Portal_Oval_Lapel_Stud", "qty": 2,
                    "hero": False, "curved": False, "symmetric": True, "needs_supports": False,
                    "zone": "Collar / Tank Strap Studs (Orange & Blue)",
                    "mount": "Flush Ø6x2mm rear magnet pocket",
                    "plate_group": "accent", "builder": build_c010_p02_portal_lapel_stud,
                },
                {
                    "id": "P03", "slug": "Aperture_Jumpsuit_Snap_Buckle", "qty": 2,
                    "hero": False, "curved": False, "symmetric": True, "needs_supports": False,
                    "zone": "Jumpsuit Waist Ties (25mm)",
                    "mount": "Dual beveled 25mm webbing strap slots + rear Ø6x2mm magnet pocket",
                    "plate_group": "accent", "builder": build_c010_p03_jumpsuit_snap_buckle,
                },
                {
                    "id": "P04", "slug": "Aperture_Chamber_01_Sign_Badge", "qty": 1,
                    "hero": False, "curved": False, "symmetric": False, "needs_supports": False,
                    "zone": "Jumpsuit Chest / Bag Chamber Sign",
                    "mount": "28mm brooch bar-pin bay + Ø8x2mm magnet pocket",
                    "plate_group": "main", "builder": build_c010_p04_chamber_01_sign,
                },
                {
                    "id": "P05", "slug": "Aperture_Suit_Trim_Clasp", "qty": 2,
                    "hero": False, "curved": False, "symmetric": True, "needs_supports": False,
                    "zone": "Boot / Jumpsuit Ceramic Trim Bars",
                    "mount": "Twin flush Z=0 recessed sew-in stitch tunnels",
                    "plate_group": "main", "builder": build_c010_p05_aperture_armor_trim,
                },
            ],
        },
    ]


# ===========================================================================
# 13. Fast Geometry / Richness Pre-Check, Collage Stitcher & CLI Entrypoint
# ===========================================================================
def run_geometry_precheck(specs: list[dict[str, Any]]) -> bool:
    """In-memory check of every STL's manifold status, island count, tri richness, uniq_normals, and C007 +2 genus."""
    print("\n=== MW_117 FAST GEOMETRY & ANTI-PADDING RICHNESS PRE-CHECK ===", flush=True)
    ok = True
    c007_genera: dict[str, int] = {}

    for sp in specs:
        code = sp["code"]
        for p in sp["parts"]:
            uid = p["id"]
            is_hero = bool(p.get("hero")) or uid.startswith("H")
            m = p["builder"]()
            assert m.status() == mf.Error.NoError, f"{code}-{uid} manifold error: {m.status()}"
            decs = m.decompose()
            isl = len(decs)
            # Filter micro-dust exactly like export_verified_stl
            if isl > 1:
                decs_s = sorted(decs, key=lambda x: x.volume(), reverse=True)
                if all(d.volume() / max(decs_s[0].volume(), 1e-6) < 0.005 for d in decs_s[1:]):
                    m = decs_s[0]
                    isl = 1
            mm = m.to_mesh()
            verts = np.asarray(mm.vert_properties[:, :3], dtype=np.float64)
            faces = np.asarray(mm.tri_verts, dtype=np.int64)
            tm = trimesh.Trimesh(vertices=verts, faces=faces, process=True)
            tris = len(tm.faces)
            dims = tm.bounds[1] - tm.bounds[0]
            uniq_n = int(len(np.unique(np.round(tm.face_normals, 2), axis=0)))
            n_facets = max(1, int(len(tm.facets)))
            t_per_f = tris / float(n_facets)
            status = "OK"
            if isl != 1:
                status = f"FAIL(isl={isl})"
                ok = False
            elif is_hero and (tris < 2000 or (uniq_n < 600 and t_per_f > 10.0)):
                status = f"FAIL(hero tris={tris}, uniq_n={uniq_n}, t/f={t_per_f:.1f})"
                ok = False
            elif (not is_hero) and tris < 250:
                status = f"FAIL(std tris={tris} < 250)"
                ok = False
            if dims[0] > 232.0 or dims[1] > 232.0:
                status = f"FAIL(dims={dims[0]:.1f}x{dims[1]:.1f})"
                ok = False

            extra = ""
            if code == "C007" and uid in ("H01a", "H01b"):
                vq = np.round(verts * 10000.0).astype(np.int64)
                uv, inv = np.unique(vq, axis=0, return_inverse=True)
                ft = inv[faces]
                keep = (ft[:, 0] != ft[:, 1]) & (ft[:, 1] != ft[:, 2]) & (ft[:, 2] != ft[:, 0])
                ft = ft[keep]
                edges = np.vstack([np.sort(ft[:, [0, 1]], axis=1), np.sort(ft[:, [1, 2]], axis=1), np.sort(ft[:, [2, 0]], axis=1)])
                ue = np.unique(edges, axis=0)
                chi = len(uv) - len(ue) + len(ft)
                g = max(0, (2 - chi) // 2)
                c007_genera[uid] = g
                extra = f" | genus={g}"

            print(
                f"  [{status:6s}] {code}-{uid:4s} {p['slug']:34s} | "
                f"{dims[0]:5.1f}x{dims[1]:5.1f}x{dims[2]:4.1f}mm | "
                f"{tris:6,d} tris | uniqN={uniq_n:5d} | t/f={t_per_f:4.1f}{extra}",
                flush=True,
            )

    if "H01a" in c007_genera and "H01b" in c007_genera:
        diff = c007_genera["H01a"] - c007_genera["H01b"]
        print(f"  [GENUS CHECK] C007 H01a={c007_genera['H01a']}, H01b={c007_genera['H01b']} (delta={diff:+d}, expected +2)")
        if diff != 2:
            ok = False

    print(f"=== PRE-CHECK RESULT: {'ALL PASS' if ok else 'FAILURES DETECTED'} ===\n", flush=True)
    return ok


def build_heroes_collage(series_root: Path, out_jpg: Path) -> Path:
    """Stitch all 10 `05_MW_117_C*_Bespoke_Heroes_Proof.png` into ONE compact 1280px visual verification collage."""
    proofs = sorted(series_root.glob("C*/07_Real_Print_Photos/05_MW_117_C*_Bespoke_Heroes_Proof.png"))
    if not proofs:
        raise FileNotFoundError(f"No Bespoke Heroes Proof PNGs found under {series_root}")
    cols = 2
    rows = (len(proofs) + cols - 1) // cols
    cell_w, cell_h = 640, 380  # 2 * 640 = 1280 px wide!
    hdr = 44
    canvas = Image.new("RGB", (cols * cell_w, hdr + rows * cell_h), (16, 18, 24))
    draw = ImageDraw.Draw(canvas)
    draw.rectangle([0, 0, canvas.width, hdr], fill=(28, 34, 48))
    draw.text(
        (14, 14),
        f"MW_117 Warframe & Valve (TF2 / Portal) - Bespoke Heroes Visual Audit Collage ({len(proofs)}/10 Packs)",
        fill=(255, 224, 120),
    )
    for i, pp in enumerate(proofs):
        r, c = divmod(i, cols)
        x0, y0 = c * cell_w, hdr + r * cell_h
        im = Image.open(pp).convert("RGB")
        im.thumbnail((cell_w - 8, cell_h - 8), Image.Resampling.LANCZOS)
        canvas.paste(im, (x0 + (cell_w - im.width) // 2, y0 + (cell_h - im.height) // 2))
    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_jpg, quality=90)
    print(f"[COLLAGE] Saved 1280px heroes collage: {out_jpg} ({len(proofs)} packs)", flush=True)
    return out_jpg


def check_duplicate_standard_shas(series_root: Path) -> list[tuple[str, list[str]]]:
    """Detect any unflagged duplicate P* STL SHA-256 hashes across the entire series."""
    sha_map: dict[str, list[str]] = {}
    for cdir in sorted(series_root.glob("C*")):
        man_p = cdir / "ACCESSORY_MANIFEST.json"
        if not man_p.exists():
            continue
        man = json.loads(man_p.read_text(encoding="utf-8"))
        for p in man.get("pieces", []):
            uid = str(p["id"])
            if uid.startswith("H") or p.get("shared_utility"):
                continue
            sp = Path(p.get("path", "")) if p.get("path") else (cdir / "05_Final_STL_Under500k" / p["file"])
            if sp.exists():
                h = hashlib.sha256(sp.read_bytes()).hexdigest()
                sha_map.setdefault(h, []).append(f"{man['project_id']}-{uid} ({p['file']})")
    return [(h, items) for h, items in sha_map.items() if len(items) > 1]


def main() -> int:
    parser = argparse.ArgumentParser(description="MW_117 Warframe & Valve (TF2 / Portal) C001-C010 Builder")
    parser.add_argument("--refs-only", action="store_true", help="Only pull canonical reference photos & build contact proof.")
    parser.add_argument("--skip-refs", action="store_true", help="Skip pulling reference photos (assume already verified).")
    parser.add_argument("--geometry-check", action="store_true", help="Fast in-memory geometry & anti-padding richness pre-check.")
    parser.add_argument("--no-blender", action="store_true", help="Skip Blender 5.2 renders (fast debug).")
    parser.add_argument("--chars", type=str, default="", help="Comma-separated character codes to build (e.g. C001,C007).")
    parser.add_argument("--collage-only", action="store_true", help="Only stitch 1280px heroes collage + run series distinctness audit.")
    args = parser.parse_args()

    series_root = get_series_root("MW_117")
    all_specs = get_mw117_specs()
    filter_codes = {c.strip().upper() for c in args.chars.split(",") if c.strip()} if args.chars else set()
    specs = [s for s in all_specs if (not filter_codes or s["code"] in filter_codes)]

    if args.geometry_check:
        return 0 if run_geometry_precheck(specs) else 1

    if args.collage_only:
        dist = audit_series_distinctness(series_root)
        p_dups = check_duplicate_standard_shas(series_root)
        print(f"[AUDIT] Hero distinctness: passed={dist['passed']} ({dist['heroes_scanned']} heroes, {len(dist['duplicates'])} dups)")
        print(f"[AUDIT] Unflagged P* duplicate SHAs: {len(p_dups)}")
        build_heroes_collage(series_root, Path(tempfile.gettempdir()) / "mw117_heroes_collage.jpg")
        return 0 if (dist["passed"] and len(p_dups) == 0) else 1

    if not args.skip_refs:
        ref_proof = Path(tempfile.gettempdir()) / "mw117_warframe_valve_refs_proof.png"
        queries = [q for q in get_mw117_ref_queries() if (not filter_codes or q.code in filter_codes)]
        ref_res = pull_series_references("MW_117", queries, proof_out=ref_proof)
        found = sum(1 for r in ref_res.values() if r["status"] == "FOUND")
        print(f"\n[REFS] MW_117 Canonical References: {found}/{len(queries)} FOUND | Proof: {ref_proof}\n", flush=True)
        if args.refs_only:
            return 0 if found == len(queries) else 1

    t_start = time.time()
    manifests = []
    for sp in specs:
        m = run_series_character_build(
            "MW_117",
            sp,
            render_blender=not args.no_blender,
            write_listing=True,
            strict_qa=True,
            rebuild_series_index_after=False,
        )
        manifests.append(m)

    idx_md = rebuild_series_index("MW_117")
    print(f"\n[INDEX] Rebuilt MW_117 series index: {idx_md}", flush=True)

    dist = audit_series_distinctness(series_root)
    p_dups = check_duplicate_standard_shas(series_root)
    print(
        f"[DISTINCTNESS] Heroes scanned={dist['heroes_scanned']} | Hero dups={len(dist['duplicates'])} | "
        f"Unflagged P* SHA dups={len(p_dups)}",
        flush=True,
    )
    if not dist["passed"]:
        print(f"[ERROR] Duplicate heroes found: {dist['duplicates']}", flush=True)
        return 1
    if p_dups:
        print(f"[ERROR] Duplicate P* SHAs found: {p_dups}", flush=True)
        return 1

    if not args.no_blender and not filter_codes:
        build_heroes_collage(series_root, Path(tempfile.gettempdir()) / "mw117_heroes_collage.jpg")

    print(f"\n[MW_117 COMPLETE] Built {len(manifests)} packs in {time.time() - t_start:.1f}s!", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
