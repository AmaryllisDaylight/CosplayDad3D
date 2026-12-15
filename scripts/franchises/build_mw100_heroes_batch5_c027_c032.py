#!/usr/bin/env python3
"""
MW_100 Phase 1 — Bespoke Orthographic Sculpted Hero Batch 5 (`C027`–`C032`:
Wriothesley, Lyney, Alhaitham, Kaveh, Cyno, and Kinich) — completing ALL 30
existing Genshin characters with museum-grade orthographic hero pieces!
"""

from __future__ import annotations

import math
import sys
from pathlib import Path
import manifold3d as mf
import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
for _p in (SCRIPT_DIR, SCRIPT_DIR.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from mw99_hero_runner import upgrade_character_heroes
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
    mirror_loop_L_to_R,
    mirror_x,
    prof_acanthus_blade,
    prof_baroque_keel,
    prof_concave_fluted_band,
)


def _rot_pts(pts: np.ndarray, deg: float, cy_off: float = 0.0) -> np.ndarray:
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    x = pts[:, 0]
    y = pts[:, 1] - cy_off
    return np.column_stack([c * x - s * y, s * x + c * y + cy_off])


# ===========================================================================
# C027 — WRIOTHESLEY (EXACT Macro Match to `02_wriothesley_ref_2.jpg` Twin Hooked-Arrow Handcuffs!!)
# ===========================================================================
def wriothesley_h01_meropide_handcuff_ring() -> mf.Manifold:
    """
    Wriothesley's ICONIC Hooked-Arrow Meropide Handcuff Ring (`02_wriothesley_ref_2.jpg`, `94 x 96 mm`!):
      - Heavy beveled split C-ring shackle (`R_in = 28 mm, R_out = 39 mm`) with recessed inner crimson inlay channel
      - Swept barbed spearhead jaw tips terminating both sides of the open handcuff gap!
      - Skewered diagonal cross-arrow piercing the lower-left jaw with a proud faceted red diamond pommel
        on one side & sharp barbed arrow tip on the other!
      - Top beveled diamond chain-shackle block with Ø4.5mm chain-link bore!
    """
    # 1. Heavy beveled C-ring shackle (sweeps 305 deg around, open gap at bottom!)
    ang_L = np.linspace(math.radians(90.0), math.radians(244.0), 10)
    cL_in = np.column_stack([27.5 * np.cos(ang_L), 27.5 * np.sin(ang_L)])
    cL_out = np.column_stack([39.0 * np.cos(ang_L), 39.0 * np.sin(ang_L)])
    # Sweep symmetrically from bottom-left -> top (X=0) -> bottom-right!
    c_in_full = mirror_loop_L_to_R(cL_in[::-1])
    c_out_full = mirror_loop_L_to_R(cL_out[::-1])
    ring = build_sculpted_ribbon_mm(c_in_full, c_out_full, prof_concave_fluted_band(2.4, 9.6, 10.2, 6.2), n_s=220, n_u=42, z_base=-2.0, uniform_u=True, name="wrio_ring")
    # 2. Twin swept barbed spearhead jaw tips at the bottom open ends (`±12, -31` mm)!
    jL = make_faceted_diamond_gem_mm(-13.5, -31.5, 5.2, 11.5, z_base=-1.8, z_girdle=5.8, z_apex=10.4, rot_deg=-58.0, name="wrio_jawL")
    jR = make_faceted_diamond_gem_mm(13.5, -31.5, 5.2, 11.5, z_base=-1.8, z_girdle=5.8, z_apex=10.4, rot_deg=58.0, name="wrio_jawR")
    # 3. Skewered cross-arrow shaft piercing the left flank (`X = -49 .. -14, Y = -18 .. -30`) + faceted crimson diamond pommel + barbed arrow tip!
    sh_L = np.array([[-48.0, -24.5], [-16.0, -14.5]])
    sh_R = np.array([[-46.5, -29.0], [-14.5, -19.0]])
    shaft = build_sculpted_ribbon_mm(sh_L, sh_R, prof_baroque_keel(2.2, 8.6, 0.50, 0.65, 0.45), n_s=44, n_u=22, z_base=-1.7, name="wrio_arrow_shaft")
    pom_gem = make_faceted_diamond_gem_mm(-46.0, -26.5, 9.8, 10.4, z_base=-1.6, z_girdle=6.4, z_apex=12.6, rot_deg=-18.0, name="wrio_red_diamond")
    arr_tip = make_faceted_diamond_gem_mm(-13.0, -16.0, 5.4, 9.6, z_base=-1.7, z_girdle=5.8, z_apex=10.2, rot_deg=-72.0, name="wrio_arrow_tip")
    # 4. Top beveled diamond chain-shackle block at (0, +41 mm) + chain ring eyelet!
    shackle = make_beveled_diamond_bezel_mm(0.0, 39.5, 11.5, 13.5, 8.8, 10.4, 5.6, 6.8, z_base=-1.8, z_skirt=3.2, z_ridge=11.0, z_groove=6.0, name="wrio_shackle")
    eye = mf.Manifold.cylinder(4.8, 6.2, 6.2, circular_segments=28).translate([0.0, 52.0, 0.0]) - mf.Manifold.cylinder(6.4, 2.8, 2.8, circular_segments=24).translate([0.0, 52.0, -0.8])
    return clip_flat_back_mm(mf.Manifold.batch_boolean([ring, jL, jR, shaft, pom_gem, arr_tip, shackle, eye], mf.OpType.Add))


# ===========================================================================
# C028 — LYNEY (Curved Top-Hat Card-Diamond Crest + Twin-Scroll Bow-Tie Brooch!)
# ===========================================================================
def lyney_h01_tophat_card_crest() -> mf.Manifold:
    """Lyney's Curved Magician Top-Hat Baroque Card-Diamond & Twin-Scroll Crest (`132 mm` arc, hat-curved!)."""
    # Sweeping baroque twin-scroll wings cradling a razor-sharp playing-card diamond centerpiece!
    wL_in = np.array([[-64.0, -2.0], [-42.0, 10.0], [-22.0, 12.0], [-10.0, 2.0]])
    wL_out = np.array([[-66.0, 4.0], [-44.0, 18.0], [-22.0, 20.0], [-8.0, 10.0]])
    wL = build_sculpted_ribbon_mm(wL_in, wL_out, prof_acanthus_blade(2.0, 2.0, 8.2, 0.45), n_s=90, n_u=28, z_base=-1.8, name="lyn_wL")
    wR = build_sculpted_ribbon_mm(mirror_x(wL_in), mirror_x(wL_out), prof_acanthus_blade(2.0, 2.0, 8.2, 0.45), n_s=90, n_u=28, z_base=-1.85, name="lyn_wR")
    band_L = np.array([[-64.0, -6.0], [-30.0, -7.5], [0.0, -8.0]])
    band_T = np.array([[-64.0, 0.5], [-30.0, -0.5], [0.0, -1.0]])
    band = build_sculpted_ribbon_mm(mirror_loop_L_to_R(band_L), mirror_loop_L_to_R(band_T), prof_baroque_keel(2.0, 7.2, 0.50, 0.65, 0.42), n_s=150, n_u=28, z_base=-1.75, name="lyn_band")
    # Playing-card diamond emblem center (`26 x 42 mm`)!
    bez = make_beveled_diamond_bezel_mm(0.0, 6.0, 13.5, 22.0, 10.8, 17.8, 7.8, 13.0, z_base=-1.6, z_skirt=3.0, z_ridge=10.2, z_groove=4.6, name="lyn_bez")
    gem = make_faceted_diamond_gem_mm(0.0, 6.0, 7.3, 12.2, z_base=3.8, z_girdle=7.0, z_apex=12.4, name="lyn_gem")
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean([wL, wR, band, bez, gem], mf.OpType.Add))
    return apply_mw99_dome_wrap(flat, r_horiz=88.0, r_vert=None, bridges=[(-38.0, -3.0, 10.4, 2.6, 10.0, "y"), (0.0, 2.0, 10.4, 2.6, 12.0, "y"), (38.0, -3.0, 10.4, 2.6, 10.0, "y")], max_edge_mm=1.8)


def lyney_h02_bowtie_card_brooch() -> mf.Manifold:
    """Lyney's Twin-Scroll Playing-Card Diamond Bow-Tie Brooch (`64 x 52 mm`)."""
    sL_in = np.array([[-10.0, 6.0], [-22.0, 12.0], [-26.0, 0.0], [-20.0, -12.0], [-10.0, -8.0]])
    sL_out = np.array([[-10.0, 12.0], [-27.0, 19.0], [-33.0, 0.0], [-25.0, -18.0], [-10.0, -14.0]])
    sL = build_sculpted_ribbon_mm(sL_in, sL_out, prof_baroque_keel(1.8, 8.2, 0.50, 0.65, 0.42), n_s=90, n_u=28, z_base=-1.8, name="lyn_bL")
    sR = build_sculpted_ribbon_mm(mirror_x(sL_in), mirror_x(sL_out), prof_baroque_keel(1.8, 8.2, 0.50, 0.65, 0.42), n_s=90, n_u=28, z_base=-1.85, name="lyn_bR")
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 15.0, 25.0, 12.2, 20.5, 8.8, 15.0, z_base=-1.6, z_skirt=3.0, z_ridge=10.4, z_groove=4.6, name="lyn_bb")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 8.2, 14.0, z_base=3.8, z_girdle=7.2, z_apex=12.6, name="lyn_bg")
    m = clip_flat_back_mm(mf.Manifold.batch_boolean([sL, sR, bez, gem], mf.OpType.Add))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])


# ===========================================================================
# C029 — ALHAITHAM (Acoustic Headphones + Curved Boot-Instep Shield + Boot-Heel V-Guard!)
# ===========================================================================
def alhaitham_h01_acoustic_headphones_earpiece() -> mf.Manifold:
    """Alhaitham's Iconic Sumeru Acoustic Headphones Earpiece (`62 x 74 x 20 mm`, hollowed ear cavity, 0 supports!)."""
    # Faceted octagonal acoustic housing + swept top/bottom gold blade fins + recessed emerald diamond core!
    ang = np.linspace(0.0, 2.0 * math.pi, 8, endpoint=False) + math.pi / 8.0
    r0, r1, r2 = 29.0, 24.5, 16.5
    o0 = np.column_stack([r0 * np.cos(ang), r0 * 1.08 * np.sin(ang)])
    o1 = np.column_stack([r1 * np.cos(ang), r1 * 1.08 * np.sin(ang)])
    o2 = np.column_stack([r2 * np.cos(ang), r2 * 1.08 * np.sin(ang)])
    from mw99_hero_sculpt_engine import make_prism_from_rings
    cup = make_prism_from_rings([o0, o0, o1, o2], [0.0, 6.5, 15.5, 19.0], close_bot_pt=[0, 0, 0], close_top_pt=[0, 0, 19.0], name="alh_cup")
    # Swept gold side acoustic blade fins top & bottom (`Y = ±36 mm`)!
    fin_t = make_faceted_diamond_gem_mm(0.0, 31.0, 11.0, 12.0, z_base=0.0, z_girdle=7.5, z_apex=13.5, name="alh_fint")
    fin_b = make_faceted_diamond_gem_mm(0.0, -31.0, 9.5, 11.0, z_base=0.0, z_girdle=7.5, z_apex=13.0, name="alh_finb")
    # Recessed emerald diamond core bezel & faceted gem right on outer acoustic face!
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 12.5, 18.0, 10.0, 14.5, 7.2, 10.5, z_base=11.0, z_skirt=16.5, z_ridge=20.6, z_groove=16.5, name="alh_bez")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.8, 9.8, z_base=15.0, z_girdle=18.2, z_apex=22.4, name="alh_gem")
    # Featherweight hollowed ear-cup comfort cavity on Z=0 back!
    cav = mf.Manifold.cylinder(10.0, 20.5, 17.0, circular_segments=40).translate([0.0, 0.0, -0.5])
    return clip_flat_back_mm(mf.Manifold.batch_boolean([cup, fin_t, fin_b, bez, gem], mf.OpType.Add) - cav)


def alhaitham_h02_boot_instep_shield() -> mf.Manifold:
    """Alhaitham's EXACT Curved Gold Boot-Instep Shield Chevron (`02_alhaitham_ref_2.jpg`, `56 x 76 mm`, boot-curved!)."""
    # Faceted multi-plane shield with bold outer bevel border + recessed inner V-channels!
    sh_L_out = np.array([[-1.5, 36.0], [-16.0, 16.0], [-28.0, -4.0], [-18.0, -24.0], [0.0, -36.0]])
    sh_L_in = np.array([[-0.8, 28.0], [-11.5, 14.0], [-21.5, -3.0], [-13.5, -19.0], [0.0, -28.0]])
    rim = build_sculpted_ribbon_mm(mirror_loop_L_to_R(sh_L_in), mirror_loop_L_to_R(sh_L_out), prof_baroque_keel(2.0, 8.4, 0.50, 0.65, 0.50), n_s=170, n_u=32, z_base=-1.8, name="alh_b_rim")
    sh_mid = 0.55 * sh_L_in + 0.45 * sh_L_out
    base = build_sculpted_ribbon_mm(sh_mid, mirror_x(sh_mid), lambda s, u, w: 3.4 + 2.2 * np.power(np.maximum(0.0, 4 * u * (1 - u)), 0.65), n_s=84, n_u=30, z_base=-1.9, name="alh_b_base")
    # Raised inner faceted V-chevron ridge & top diamond peak!
    v_L_in = np.array([[-16.0, 0.0], [-8.0, -10.0], [0.0, -20.0]])
    v_L_out = np.array([[-21.0, 2.0], [-11.0, -12.0], [0.0, -26.0]])
    v_rib = build_sculpted_ribbon_mm(mirror_loop_L_to_R(v_L_in), mirror_loop_L_to_R(v_L_out), prof_baroque_keel(3.2, 8.8, 0.50, 0.65, 0.50), n_s=100, n_u=24, z_base=1.6, name="alh_b_v")
    top_d = make_faceted_diamond_gem_mm(0.0, 12.0, 8.5, 14.0, z_base=2.2, z_girdle=6.2, z_apex=10.2, name="alh_b_gem")
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean([rim, base, v_rib, top_d], mf.OpType.Add))
    return apply_mw99_dome_wrap(flat, r_horiz=36.0, r_vert=None, bridges=None, max_edge_mm=1.8)


def alhaitham_h03_boot_heel_vguard() -> mf.Manifold:
    """Alhaitham's EXACT Curved Gold Boot-Heel V-Guard (`05_alhaitham_costume_hardware_5.jpg`, `54 x 46 mm`, heel-curved!)."""
    v_L_out = np.array([[-27.0, 22.0], [-16.0, -4.0], [0.0, -24.0]])
    v_L_in = np.array([[-18.0, 22.0], [-9.0, 2.0], [0.0, -12.0]])
    outer_v = build_sculpted_ribbon_mm(mirror_loop_L_to_R(v_L_in), mirror_loop_L_to_R(v_L_out), prof_baroque_keel(2.0, 7.8, 0.50, 0.65, 0.48), n_s=120, n_u=30, z_base=-1.8, name="alh_hv_o")
    inner_d = make_faceted_diamond_gem_mm(0.0, 8.0, 12.0, 14.0, z_base=-1.6, z_girdle=4.2, z_apex=7.6, name="alh_hv_i")
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean([outer_v, inner_d], mf.OpType.Add))
    return apply_mw99_dome_wrap(flat, r_horiz=32.0, r_vert=None, bridges=None, max_edge_mm=1.8)


# ===========================================================================
# C030 — KAVEH (Multi-Tier Feather Hairclip + Architectural Compass Key + Cape Corner Brackets!)
# ===========================================================================
def kaveh_h01_layered_feather_hairclip() -> mf.Manifold:
    """Kaveh's Swept Layered Gold & Turquoise Feather Hairclip (`01_kaveh_ref_1.jpg`, `38 x 78 mm`!)."""
    parts = []
    # 3 overlapping arched sculpted feather blades fanning symmetrically!
    f1_L = np.array([[-1.0, 38.0], [-9.5, 20.0], [-13.0, -2.0], [-9.0, -24.0], [-1.0, -36.0]])
    parts.append(build_sculpted_ribbon_mm(f1_L, mirror_x(f1_L), prof_baroque_keel(1.8, 8.0, 0.50, 0.65, 0.45), n_s=96, n_u=30, z_base=-1.8, min_tip_w_mm=1.0, name="kav_f1"))
    # Twin flared side gold filigree wing-feathers!
    wL_in = np.array([[-5.0, -24.0], [-13.0, -6.0], [-14.0, 12.0], [-9.0, 24.0]])
    wL_out = np.array([[-8.0, -28.0], [-20.0, -6.0], [-21.0, 14.0], [-13.0, 28.0]])
    parts.append(build_sculpted_ribbon_mm(wL_in, wL_out, prof_acanthus_blade(1.8, 1.8, 7.6, 0.45), n_s=80, n_u=26, z_base=-1.7, name="kav_fwL"))
    parts.append(build_sculpted_ribbon_mm(mirror_x(wL_in), mirror_x(wL_out), prof_acanthus_blade(1.8, 1.8, 7.6, 0.45), n_s=80, n_u=26, z_base=-1.75, name="kav_fwR"))
    # Domed turquoise gem medallion at feather root
    parts.append(make_domed_bead_mm(0.0, -14.0, 6.2, 9.2, z_base=2.0, z_foot=5.4, z_peak=10.6, name="kav_fgem"))
    m = clip_flat_back_mm(mf.Manifold.batch_boolean(parts, mf.OpType.Add))
    return add_flat_brooch_rig_mm(m, hair_clip_xy=(0.0, -6.0))


def kaveh_h02_architect_compass_key() -> mf.Manifold:
    """Kaveh's Ornate Sumeru Architectural Compass-Key Pendant (`34 x 78 mm`)."""
    # Pierced circular/diamond architectural compass bow + stepped notched key shaft!
    ang = np.linspace(0.0, 2.0 * math.pi, 84, endpoint=False)
    p_in = np.column_stack([10.5 * np.cos(ang), 20.0 + 10.5 * np.sin(ang)])
    p_out = np.column_stack([15.5 * np.cos(ang), 20.0 + 15.5 * np.sin(ang)])
    bow = build_closed_ring_ribbon_mm(p_in, p_out, prof_concave_fluted_band(1.8, 7.4, 7.8, 4.8), n_u=28, z_base=-1.8, name="kav_kbow")
    star = make_orthogonal_4pt_star_mm(0.0, 20.0, 14.5, 16.5, 14.5, 4.4, 4.4, z_base=-1.7, z_skirt=2.4, z_valley=5.0, z_apex=9.2, name="kav_kstar")
    sh_L = np.array([[-3.2, 10.0], [-3.0, -14.0], [-2.8, -36.0]])
    shaft = build_sculpted_ribbon_mm(sh_L, mirror_x(sh_L), prof_baroque_keel(1.8, 7.4, 0.50, 0.65, 0.42), n_s=60, n_u=22, z_base=-1.75, name="kav_ksh")
    t1 = mf.Manifold.cube([11.0, 4.4, 5.4], center=False).translate([1.5, -34.0, 0.0])
    t2 = mf.Manifold.cube([8.0, 4.0, 5.4], center=False).translate([1.5, -26.0, 0.0])
    t3 = mf.Manifold.cube([6.5, 3.6, 5.4], center=False).translate([1.5, -19.0, 0.0])
    lug = mf.Manifold.cylinder(3.2, 4.0, 4.0, circular_segments=24).translate([0.0, 38.0, 0.0]) - mf.Manifold.cylinder(5.0, 1.8, 1.8, circular_segments=20).translate([0.0, 38.0, -0.5])
    return clip_flat_back_mm(mf.Manifold.batch_boolean([bow, star, shaft, t1, t2, t3, lug], mf.OpType.Add))


def kaveh_h03_cape_corner_bracket() -> mf.Manifold:
    """Kaveh's Angular Hollow Brass Cape-Corner Weight Frame (`02_kaveh_ref_2.jpg`, `42 x 52 mm`)."""
    v_L_out = np.array([[-21.0, 24.0], [-14.0, -2.0], [0.0, -26.0]])
    v_L_in = np.array([[-13.5, 22.0], [-7.5, 2.0], [0.0, -15.5]])
    frame = build_sculpted_ribbon_mm(mirror_loop_L_to_R(v_L_in), mirror_loop_L_to_R(v_L_out), prof_concave_fluted_band(1.8, 7.2, 7.6, 4.8), n_s=110, n_u=28, z_base=-1.8, name="kav_cc")
    bar = mf.Manifold.cube([34.0, 4.2, 5.2], center=True).translate([0.0, 18.0, 2.6])
    tip = make_faceted_diamond_gem_mm(0.0, -20.0, 5.2, 8.8, z_base=-1.6, z_girdle=4.4, z_apex=8.4, name="kav_cct")
    m = clip_flat_back_mm(mf.Manifold.batch_boolean([frame, bar, tip], mf.OpType.Add))
    return add_flat_brooch_rig_mm(m, stitches_xy=[(-12.0, 18.0), (12.0, 18.0)])


# ===========================================================================
# C031 — CYNO (Curved Egyptian Sun-Ray Collar Gorgelet + Faceted Mahamatra Forearm Bracer!)
# ===========================================================================
def cyno_h01_egyptian_sunray_collar_gorgelet() -> mf.Manifold:
    """Cyno's Curved Egyptian Sun-Ray Ribbed Collar Gorgelet Arch (`03_cyno_ref_3.jpg`, `162 mm` arc, neck-curved!)."""
    # Sweeping curved Egyptian crescent collar (`R_in = 46 mm, R_out = 84 mm`, spanning 130° across front chest/collarbone!)
    ang_L = np.linspace(math.radians(205.0), math.radians(270.0), 8)
    cL_in = np.column_stack([48.0 * np.cos(ang_L), 48.0 * np.sin(ang_L) + 64.0])
    cL_out = np.column_stack([86.0 * np.cos(ang_L), 86.0 * np.sin(ang_L) + 64.0])
    c_in = mirror_loop_L_to_R(cL_in)
    c_out = mirror_loop_L_to_R(cL_out)
    yoke = build_sculpted_ribbon_mm(c_in, c_out, lambda s, u, w: 3.2 + 2.2 * np.power(np.maximum(0.0, 4 * u * (1 - u)), 0.45), n_s=150, n_u=38, z_base=-1.8, name="cy_yoke")
    # Raised inner & outer gold collar borders + 11 crisp radial Egyptian sun-ray divider ribs!
    parts = [yoke]
    for r_mid, nm in [(50.0, "in"), (83.5, "out")]:
        bL_i = np.column_stack([(r_mid - 2.6) * np.cos(ang_L), (r_mid - 2.6) * np.sin(ang_L) + 64.0])
        bL_o = np.column_stack([(r_mid + 2.6) * np.cos(ang_L), (r_mid + 2.6) * np.sin(ang_L) + 64.0])
        parts.append(build_sculpted_ribbon_mm(mirror_loop_L_to_R(bL_i), mirror_loop_L_to_R(bL_o), prof_baroque_keel(3.4, 8.4, 0.50, 0.65, 0.42), n_s=130, n_u=22, z_base=1.5, name=f"cy_b_{nm}"))
    for k in range(-5, 6):
        ang_r = math.radians(270.0 + k * 11.5)
        nx, ny = -math.sin(ang_r), math.cos(ang_r)
        rL = np.array([[49.0 * math.cos(ang_r) - 1.8 * nx, 64.0 + 49.0 * math.sin(ang_r) - 1.8 * ny],
                       [84.0 * math.cos(ang_r) - 2.2 * nx, 64.0 + 84.0 * math.sin(ang_r) - 2.2 * ny]])
        rR = np.array([[49.0 * math.cos(ang_r) + 1.8 * nx, 64.0 + 49.0 * math.sin(ang_r) + 1.8 * ny],
                       [84.0 * math.cos(ang_r) + 2.2 * nx, 64.0 + 84.0 * math.sin(ang_r) + 2.2 * ny]])
        parts.append(build_sculpted_ribbon_mm(rL, rR, prof_baroque_keel(3.6, 8.2, 0.50, 0.65, 0.45), n_s=24, n_u=16, z_base=1.8, name=f"cy_ray_{k}"))
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean(parts, mf.OpType.Add))
    return apply_mw99_dome_wrap(flat, r_horiz=105.0, r_vert=175.0, bridges=[(-46.0, 2.0, 12.0, 2.6, 12.0, "y"), (0.0, -4.0, 12.0, 2.6, 12.0, "y"), (46.0, 2.0, 12.0, 2.6, 12.0, "y")], max_edge_mm=2.2)


def cyno_h02_mahamatra_forearm_bracer() -> mf.Manifold:
    """Cyno's Tall Tapered Faceted Mahamatra Forearm Bracer (`01_cyno_ref_1.jpg`, `94 x 122 mm`, forearm-curved!)."""
    sh_L_out = np.array([[-1.6, 60.0], [-32.0, 38.0], [-46.0, 8.0], [-40.0, -34.0], [-36.0, -56.0], [0.0, -60.0]])
    sh_L_in = np.array([[-1.0, 52.0], [-25.0, 34.0], [-38.0, 7.0], [-33.0, -31.0], [-29.0, -49.0], [0.0, -53.0]])
    rim = build_sculpted_ribbon_mm(mirror_loop_L_to_R(sh_L_in), mirror_loop_L_to_R(sh_L_out), prof_concave_fluted_band(2.2, 8.6, 9.0, 5.8), n_s=190, n_u=36, z_base=-1.8, name="cy_br_rim")
    sh_mid = 0.55 * sh_L_in + 0.45 * sh_L_out
    base = build_sculpted_ribbon_mm(sh_mid, mirror_x(sh_mid), lambda s, u, w: 3.8 + 2.2 * np.power(np.maximum(0.0, 4 * u * (1 - u)), 0.65), n_s=90, n_u=34, z_base=-1.9, name="cy_br_base")
    spine = make_faceted_diamond_gem_mm(0.0, 6.0, 11.0, 38.0, z_base=2.2, z_girdle=6.4, z_apex=10.8, name="cy_br_sp")
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean([rim, base, spine], mf.OpType.Add))
    return apply_mw99_dome_wrap(flat, r_horiz=42.0, r_vert=None, bridges=[(-22.0, 18.0, 14.0, 2.8, 12.0, "y"), (22.0, 18.0, 14.0, 2.8, 12.0, "y"), (-20.0, -28.0, 14.0, 2.8, 12.0, "y"), (20.0, -28.0, 14.0, 2.8, 12.0, "y")], max_edge_mm=2.0)


# ===========================================================================
# C032 — KINICH (EXACT 8-Bit Stepped Pixel-Spiral Chest Pendant + Hollow Pixel Links + Checkered Cuff!!)
# ===========================================================================
def kinich_h01_pixel_spiral_chest_pendant() -> mf.Manifold:
    """
    Kinich's EXACT Stepped 8-Bit Pixel-Spiral Chest Pendant (`02_kinich_ref_2.jpg`, `62 x 62 mm`!):
      - Pure crisp voxel CAD rotated 45°!
      - Stepped nested 8-bit square spiral with distinct Z-tiers (base `Z=4.0mm`, outer spiral `Z=6.8mm`,
        raised corner accent pixel blocks `Z=9.2mm`) for effortless AMS or pause-at-layer multicolor printing!
    """
    cell = 7.4  # crisp 7.4 mm voxel grid!
    parts = []
    # Exact 7x7 pixel spiral pattern (1 = solid spiral path, 2 = proud accent pixel block!)
    grid = [
        [2, 1, 1, 1, 1, 1, 2],
        [1, 0, 0, 0, 0, 0, 1],
        [1, 0, 2, 1, 1, 0, 1],
        [1, 0, 1, 0, 1, 0, 1],
        [1, 0, 1, 1, 2, 0, 1],
        [1, 0, 0, 0, 0, 0, 0],
        [2, 1, 1, 1, 1, 2, 0],
    ]
    # Add thin solid back web under spiral so entire 8-bit spiral is 1 monolithic unbreakable solid!
    parts.append(mf.Manifold.cube([7 * cell - 2.0, 7 * cell - 2.0, 2.8], center=True).translate([0.0, 0.0, 1.4]))
    for r in range(7):
        for c in range(7):
            v = grid[r][c]
            if v == 0:
                continue
            cx = (c - 3.0) * cell
            cy = (3.0 - r) * cell
            h_vox = 6.8 if v == 1 else 9.4
            # Slightly oversized 0.25mm overlap between adjacent cells guarantees 0 kissing edges!
            parts.append(mf.Manifold.cube([cell + 0.30, cell + 0.30, h_vox], center=True).translate([cx, cy, 0.5 * h_vox]))
    # Rotate 45° so the pixel spiral hangs as Kinich's iconic diamond-oriented chest pendant!
    pendant = mf.Manifold.batch_boolean(parts, mf.OpType.Add).rotate([0.0, 0.0, 45.0])
    # Top suspension eyelet lug
    lug = mf.Manifold.cylinder(3.6, 4.4, 4.4, circular_segments=24).translate([0.0, 38.0, 0.0]) - mf.Manifold.cylinder(5.0, 2.0, 2.0, circular_segments=20).translate([0.0, 38.0, -0.5])
    m = clip_flat_back_mm(pendant + lug)
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=24.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])


def kinich_h02_hollow_pixel_chest_tile() -> mf.Manifold:
    """Kinich's Hollow Square 8-Bit Pixel Chest/Strap Link (`02_kinich_ref_2.jpg`, `26 x 26 mm`, rotated 45°)."""
    outer = mf.Manifold.cube([22.0, 22.0, 6.2], center=True).translate([0.0, 0.0, 3.1])
    hole = mf.Manifold.cube([10.5, 10.5, 10.0], center=True).translate([0.0, 0.0, 4.0])
    # Raised 8-bit pixel step blocks on 2 opposite corners!
    c1 = mf.Manifold.cube([6.6, 6.6, 8.0], center=True).translate([-7.8, 7.8, 4.0])
    c2 = mf.Manifold.cube([6.6, 6.6, 8.0], center=True).translate([7.8, -7.8, 4.0])
    m = clip_flat_back_mm(((outer - hole) + c1 + c2).rotate([0.0, 0.0, 45.0]))
    return add_flat_brooch_rig_mm(m, stitches_xy=[(0.0, 11.0)])


def kinich_h03_checkered_pixel_wrist_cuff() -> mf.Manifold:
    """Kinich's 8-Bit Checkered Pixel Wrist Watch Cuff (`01_kinich_ref_1.jpg` middle inset, prints upright 0 supports!)."""
    arc_half = 76.0
    base_L = np.array([[-arc_half, -11.5], [0.0, -11.5]])
    base_R = np.array([[-arc_half, 11.5], [0.0, 11.5]])
    band = build_sculpted_ribbon_mm(mirror_loop_L_to_R(base_L), mirror_loop_L_to_R(base_R), prof_concave_fluted_band(2.0, 6.8, 6.8, 4.2), n_s=150, n_u=36, z_base=-1.6, uniform_u=True, name="kin_cuff")
    # Alternating 2-row raised 8-bit checker pixel blocks around the wrist cuff!
    parts = [band]
    xs = np.linspace(-66.0, 66.0, 13)
    for idx, cx in enumerate(xs):
        cy = 3.8 if (idx % 2 == 0) else -3.8
        parts.append(mf.Manifold.cube([7.4, 7.4, 5.2], center=True).translate([float(cx), cy, 5.2]))
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean(parts, mf.OpType.Add))
    wrapped = apply_mw99_dome_wrap(flat, r_horiz=31.5, r_vert=None, bridges=None, max_edge_mm=2.0)
    return wrapped.rotate([90.0, 0.0, 0.0])


def main():
    only = set(sys.argv[1:])
    jobs = [
        ("C027", "#C4C8D0", ["P01a", "P03"], [
            {"id": "H01", "slug": "Wriothesley_HookedArrow_Meropide_Handcuff_Ring", "qty": 2, "curved": False, "needs_supports": False,
             "zone": "Waist Chain / Twin Handcuffs", "mount": "Dead-flat Z=0 (0 supports): heavy split C-shackle + barbed cross-arrow + top chain bore",
             "builder": wriothesley_h01_meropide_handcuff_ring},
        ]),
        ("C028", "#DCB250", ["P01a", "P01b", "P02"], [
            {"id": "H01", "slug": "Lyney_TopHat_CardDiamond_Scroll_Crest_Curved", "qty": 1, "curved": True, "needs_supports": True,
             "zone": "Top Hat Front Band", "mount": "MW_100 Hat-Curved (R=88mm) + 3 hidden diamond-roof bridges + 6 eyelets",
             "builder": lyney_h01_tophat_card_crest},
            {"id": "H02", "slug": "Lyney_TwinScroll_CardDiamond_BowTie_Brooch", "qty": 1, "curved": False, "needs_supports": False,
             "zone": "Throat Ribbon Bow", "mount": "Dead-flat Z=0 (0 supports): 28mm brooch bay + Ø8mm magnet",
             "builder": lyney_h02_bowtie_card_brooch},
        ]),
        ("C029", "#DCB454", ["P01", "P03", "P05"], [
            {"id": "H01", "slug": "Alhaitham_Sumeru_Acoustic_Headphones_Earpiece", "qty": 2, "curved": True, "needs_supports": False,
             "zone": "Left & Right Ears", "mount": "Hollowed ergonomic octagonal acoustic cup + blade fins (0 supports!)",
             "builder": alhaitham_h01_acoustic_headphones_earpiece},
            {"id": "H02", "slug": "Alhaitham_BootInstep_Shield_Chevron_Curved", "qty": 2, "curved": True, "needs_supports": True,
             "zone": "Front Boot Insteps (L & R)", "mount": "MW_100 Boot-Curved (R=36mm) concave glue back",
             "builder": alhaitham_h02_boot_instep_shield},
            {"id": "H03", "slug": "Alhaitham_BootHeel_VGuard_Armor_Curved", "qty": 2, "curved": True, "needs_supports": True,
             "zone": "Boot Heel Counters (L & R)", "mount": "MW_100 Heel-Curved (R=32mm) concave glue back",
             "builder": alhaitham_h03_boot_heel_vguard},
        ]),
        ("C030", "#DCB250", ["P01", "P03", "P05"], [
            {"id": "H01", "slug": "Kaveh_Layered_Turquoise_Feather_Hairclip", "qty": 2, "curved": False, "needs_supports": False,
             "zone": "Left Side Hair / Bangs", "mount": "Dead-flat Z=0 (0 supports): recessed MW_66 hair-clip tunnel",
             "builder": kaveh_h01_layered_feather_hairclip},
            {"id": "H02", "slug": "Kaveh_Sumeru_Architect_Compass_Key_Pendant", "qty": 1, "curved": False, "needs_supports": False,
             "zone": "Hip Chain / Waist Sash", "mount": "Dead-flat Z=0 (0 supports) + top chain eyelet",
             "builder": kaveh_h02_architect_compass_key},
            {"id": "H03", "slug": "Kaveh_Hollow_Brass_CapeCorner_Bracket", "qty": 4, "curved": False, "needs_supports": False,
             "zone": "Crimson Cape Lower Corners", "mount": "Dead-flat Z=0: twin flush stitch tunnels",
             "builder": kaveh_h03_cape_corner_bracket},
        ]),
        ("C031", "#DCB24A", ["P01a", "P01b", "P02"], [
            {"id": "H01", "slug": "Cyno_Egyptian_SunRay_Collar_Gorgelet_Curved", "qty": 1, "curved": True, "needs_supports": True,
             "zone": "Front Neck / Collarbone Yoke", "mount": "MW_100 Neck-Curved (R=105/175mm) + 3 hidden diamond-roof bridges + 6 eyelets",
             "builder": cyno_h01_egyptian_sunray_collar_gorgelet},
            {"id": "H02", "slug": "Cyno_Faceted_Mahamatra_Forearm_Bracer_Curved", "qty": 2, "curved": True, "needs_supports": True,
             "zone": "Left & Right Forearms", "mount": "MW_100 Forearm-Curved (R=42mm) + 4 strap bridges + 8 eyelets",
             "builder": cyno_h02_mahamatra_forearm_bracer},
        ]),
        ("C032", "#42B87A", ["P02", "P03", "P04"], [
            {"id": "H01", "slug": "Kinich_8Bit_PixelSpiral_Chest_Pendant", "qty": 1, "curved": False, "needs_supports": False,
             "zone": "Center Chest Harness", "mount": "Dead-flat Z=0 (0 supports): 24mm brooch bay + Ø8mm magnet + top bail",
             "builder": kinich_h01_pixel_spiral_chest_pendant},
            {"id": "H02", "slug": "Kinich_Hollow_Square_Pixel_Harness_Tile", "qty": 8, "curved": False, "needs_supports": False,
             "zone": "Chest Harness Straps & Shorts", "mount": "Dead-flat Z=0: flush stitch tunnel",
             "builder": kinich_h02_hollow_pixel_chest_tile},
            {"id": "H03", "slug": "Kinich_8Bit_Checkered_Pixel_Wrist_Cuff", "qty": 2, "curved": True, "needs_supports": False,
             "zone": "Left & Right Wrists", "mount": "Ergonomic Ø63mm open checkered pixel cuff — prints upright with 0 supports!",
             "builder": kinich_h03_checkered_pixel_wrist_cuff},
        ]),
    ]

    for code, col, reps, heroes in jobs:
        if only and code not in only:
            continue
        upgrade_character_heroes(code, heroes, replaces_ids=reps, hero_color=col, rebuild_3mf=True, render_proof=True)
    print("\nHERO BATCH 5 (C027-C032) COMPLETE!")


if __name__ == "__main__":
    main()
