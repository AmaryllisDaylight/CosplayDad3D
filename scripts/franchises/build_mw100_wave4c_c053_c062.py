#!/usr/bin/env python3
"""
MW_100 Phase 2 — Wave 4C Production Build (`C053`–`C062`:
Amber, Nahida, Nilou, Lumine, Tsaritsa, Capitano, Dottore, Sandrone, Bennett, Sucrose)
Completing ALL 30 additional Wave 4 Genshin Impact character packs (62 total verified characters!)
with bespoke orthographic `MW_100` sculpted Heroes built-in from day one!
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

from build_mw100_batch_engine import run_character_build
from genshin_hardware_primitives import build_click_in_collar_pinch_clip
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
from mw100_motifs import (
    motif_belt_buckle_frame,
    motif_collar_tip_spear,
    motif_cord_aglet,
    motif_faceted_stud_or_button,
    motif_pendant_drop,
    motif_rosette_flower_clasp,
)


def _ccw(poly: list[list[float]]) -> list[list[float]]:
    pts = np.asarray(poly, dtype=np.float64)
    area2 = float(np.sum(pts[:, 0] * np.roll(pts[:, 1], -1) - np.roll(pts[:, 0], -1) * pts[:, 1]))
    return list(reversed(poly)) if area2 < 0.0 else poly


def _circle_ring(r_in: float, r_out: float, n: int = 96, cx: float = 0.0, cy: float = 0.0):
    a = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False)
    ca, sa = np.cos(a), np.sin(a)
    return np.column_stack([cx + r_in * ca, cy + r_in * sa]), np.column_stack([cx + r_out * ca, cy + r_out * sa])


def _rot(pts: np.ndarray, deg: float, cy_off: float = 0.0) -> np.ndarray:
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    x = pts[:, 0]
    y = pts[:, 1] - cy_off
    return np.column_stack([c * x - s * y, s * x + c * y + cy_off])


# ===========================================================================
# C053 — AMBER (Outrider — Knights of Favonius, Mondstadt)
# ===========================================================================
def amber_h01_outrider_goggles() -> mf.Manifold:
    """Amber's Iconic Curved Twin-Lens Outrider Goggles (`01_amber_ref_1.jpg`, IPD 64mm, forehead-curved!)."""
    rL_in, rL_out = _circle_ring(19.0, 26.5, n=84, cx=-32.0, cy=0.0)
    rR_in, rR_out = _circle_ring(19.0, 26.5, n=84, cx=32.0, cy=0.0)
    gL = build_closed_ring_ribbon_mm(rL_in, rL_out, prof_concave_fluted_band(2.4, 13.0, 14.0, 9.6), n_u=30, z_base=-1.6, name="amb_gL")
    gR = build_closed_ring_ribbon_mm(rR_in, rR_out, prof_concave_fluted_band(2.4, 13.0, 14.0, 9.6), n_u=30, z_base=-1.6, name="amb_gR")
    bridge = mf.Manifold.cube([22.0, 10.0, 8.6], center=True).translate([0.0, 2.0, 4.3])
    # Riveted leather-strap side wing lugs!
    lugL = mf.Manifold.cube([16.0, 18.0, 8.0], center=True).translate([-60.0, 0.0, 4.0])
    lugR = mf.Manifold.cube([16.0, 18.0, 8.0], center=True).translate([60.0, 0.0, 4.0])
    parts = [gL, gR, bridge, lugL, lugR]
    for sx in (-62.0, 62.0):
        for sy in (-5.0, 5.0):
            parts.append(make_domed_bead_mm(sx, sy, 2.4, 2.4, z_base=5.0, z_foot=7.4, z_peak=10.2, n_ang=16, n_rad=6, name=f"amb_rv_{sx:.0f}_{sy:.0f}"))
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean(parts, mf.OpType.Add))
    return apply_mw99_dome_wrap(flat, r_horiz=82.0, r_vert=None, bridges=[(-60.0, 0.0, 14.0, 3.0, 10.0, "x"), (60.0, 0.0, 14.0, 3.0, 10.0, "x")], max_edge_mm=2.0)


def amber_h02_outrider_winged_corset_crest() -> mf.Manifold:
    """Amber's Winged-Flame Corset Gold Emblem (`01_amber_ref_1.jpg`, `68 x 82 mm`!)."""
    w1_in = np.array([[-4.0, 2.0], [-18.0, 14.0], [-32.0, 30.0]])
    w1_out = np.array([[-4.0, 14.0], [-22.0, 26.0], [-36.0, 38.0]])
    w2_in = np.array([[-2.0, -14.0], [-16.0, -6.0], [-28.0, 6.0]])
    w2_out = np.array([[-2.0, -2.0], [-18.0, 6.0], [-30.0, 14.0]])
    sp_L = np.array([[-1.0, 38.0], [-8.0, 8.0], [-1.0, -40.0]])
    parts = [
        build_sculpted_ribbon_mm(sp_L, mirror_x(sp_L), prof_baroque_keel(2.0, 9.2, 0.50, 0.65, 0.45), n_s=84, n_u=24, z_base=-1.8, min_tip_w_mm=1.0, name="amb_sp"),
        build_sculpted_ribbon_mm(w1_in, w1_out, prof_acanthus_blade(1.8, 1.8, 8.6, 0.45), n_s=64, n_u=24, z_base=-1.75, name="amb_w1L"),
        build_sculpted_ribbon_mm(mirror_x(w1_in), mirror_x(w1_out), prof_acanthus_blade(1.8, 1.8, 8.6, 0.45), n_s=64, n_u=24, z_base=-1.78, name="amb_w1R"),
        build_sculpted_ribbon_mm(w2_in, w2_out, prof_acanthus_blade(1.8, 1.8, 7.8, 0.45), n_s=56, n_u=22, z_base=-1.72, name="amb_w2L"),
        build_sculpted_ribbon_mm(mirror_x(w2_in), mirror_x(w2_out), prof_acanthus_blade(1.8, 1.8, 7.8, 0.45), n_s=56, n_u=22, z_base=-1.74, name="amb_w2R"),
        make_faceted_diamond_gem_mm(0.0, 4.0, 8.4, 14.0, z_base=2.2, z_girdle=6.2, z_apex=11.4, name="amb_cg"),
    ]
    m = clip_flat_back_mm(mf.Manifold.batch_boolean(parts, mf.OpType.Add))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 2.0), brooch_len=24.0, brooch_axis="y", magnets_xy=[(0.0, 2.0, 8.2)])


def amber_h03_outrider_belt_pouch_clasp() -> mf.Manifold:
    """Amber's Heavy Outrider Belt-Pouch Wing Buckle (`54 x 36 mm`)."""
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 27.0, 18.0, 21.5, 14.0, 14.5, 9.5, z_base=-1.8, z_skirt=3.0, z_ridge=8.8, z_groove=4.2, name="amb_pb")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 13.0, 8.5, z_base=3.2, z_girdle=6.2, z_apex=10.4, name="amb_pg")
    m = clip_flat_back_mm(bez + gem)
    return add_flat_brooch_rig_mm(m, stitches_xy=[(-16.0, 0.0), (16.0, 0.0)])


# ===========================================================================
# C054 — NAHIDA (Lesser Lord Kusanali — Dendro Archon, Sumeru)
# ===========================================================================
def nahida_h01_dendro_lotus_boot_cage() -> mf.Manifold:
    """Nahida's EXACT Curved Gold Openwork Dendro Lotus Boot/Ankle Cage (`02_nahida_ref_2.jpg` macro! `106 x 76 mm`)."""
    # Sweeping lotus-leaf open filigree boot cuff with central emerald diamond + twin winged scrolls!
    bL_in = np.array([[-50.0, -24.0], [-24.0, -28.0], [0.0, -30.0]])
    bL_out = np.array([[-50.0, -16.0], [-24.0, -20.0], [0.0, -22.0]])
    bot_band = build_sculpted_ribbon_mm(mirror_loop_L_to_R(bL_in), mirror_loop_L_to_R(bL_out), prof_concave_fluted_band(1.8, 7.2, 7.6, 4.8), n_s=140, n_u=26, z_base=-1.8, name="nah_bb")
    # Swept lotus petal arches curling up and outward around the ankle!
    pL_in = np.array([[-12.0, -22.0], [-36.0, -10.0], [-44.0, 12.0], [-28.0, 26.0], [-10.0, 14.0]])
    pL_out = np.array([[-14.0, -28.0], [-44.0, -14.0], [-53.0, 14.0], [-32.0, 34.0], [-8.0, 22.0]])
    pL = build_sculpted_ribbon_mm(pL_in, pL_out, prof_baroque_keel(1.8, 8.2, 0.50, 0.65, 0.42), n_s=96, n_u=26, z_base=-1.75, name="nah_pL")
    pR = build_sculpted_ribbon_mm(mirror_x(pL_in), mirror_x(pL_out), prof_baroque_keel(1.8, 8.2, 0.50, 0.65, 0.42), n_s=96, n_u=26, z_base=-1.78, name="nah_pR")
    # Towering central Dendro leaf peak + emerald cabochon!
    cL = np.array([[-1.0, 38.0], [-12.0, 12.0], [-10.0, -24.0]])
    center = build_sculpted_ribbon_mm(cL, mirror_x(cL), prof_baroque_keel(1.8, 8.6, 0.50, 0.65, 0.45), n_s=72, n_u=26, z_base=-1.7, min_tip_w_mm=1.0, name="nah_c")
    gem = make_faceted_diamond_gem_mm(0.0, -4.0, 8.0, 13.5, z_base=2.2, z_girdle=6.0, z_apex=11.0, name="nah_g")
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean([bot_band, pL, pR, center, gem], mf.OpType.Add))
    return apply_mw99_dome_wrap(flat, r_horiz=44.0, r_vert=None, bridges=[(-28.0, -22.0, 12.0, 2.6, 10.0, "y"), (28.0, -22.0, 12.0, 2.6, 10.0, "y")], max_edge_mm=1.8)


def nahida_h02_dendro_leaf_hair_crown() -> mf.Manifold:
    """Nahida's Sculpted 3-Leaf Dendro Hair-Crown Clip (`01_nahida_ref_1.jpg`, `62 x 52 mm`)."""
    parts = []
    for ang_d, h_r in [(-42.0, 36.0), (0.0, 46.0), (42.0, 36.0)]:
        l_L = np.array([[-1.0, 0.0], [-9.5, h_r * 0.48], [-7.0, h_r * 0.78], [-0.8, h_r]])
        parts.append(build_sculpted_ribbon_mm(_rot(l_L, ang_d), _rot(mirror_x(l_L), ang_d), prof_baroque_keel(1.8, 8.6 if ang_d == 0 else 7.4, 0.50, 0.65, 0.42), n_s=56, n_u=24, z_base=-1.7, min_tip_w_mm=1.0, name=f"nah_lf_{ang_d:.0f}"))
    parts.append(make_domed_bead_mm(0.0, 6.0, 7.2, 7.2, z_base=2.0, z_foot=5.8, z_peak=11.0, name="nah_hg"))
    m = clip_flat_back_mm(mf.Manifold.batch_boolean(parts, mf.OpType.Add))
    return add_flat_brooch_rig_mm(m, hair_clip_xy=(0.0, 10.0))


def nahida_h03_leaf_teardrop_collar_clasp() -> mf.Manifold:
    """Nahida's Golden Leaf-Teardrop Collar Clasp (`01_nahida_ref_1.jpg`, `38 x 54 mm`)."""
    a = np.linspace(0.0, 2.0 * math.pi, 96, endpoint=False)
    tx = np.sin(a) * (0.72 - 0.28 * np.cos(a))
    ty = np.cos(a)
    p_in = np.column_stack([12.0 * tx, 20.0 * ty])
    p_out = np.column_stack([18.5 * tx, 27.0 * ty])
    ring = build_closed_ring_ribbon_mm(p_in, p_out, prof_concave_fluted_band(1.8, 8.0, 8.4, 5.2), n_u=28, z_base=-1.8, name="nah_cr")
    cup = mf.Manifold.cylinder(4.4, 13.0, 13.0, circular_segments=44).translate([0.0, -4.0, -1.4])
    gem = make_faceted_diamond_gem_mm(0.0, -4.0, 8.0, 13.5, z_base=1.8, z_girdle=5.8, z_apex=10.8, name="nah_cg")
    m = clip_flat_back_mm(ring + cup + gem)
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, -2.0), brooch_len=22.0, brooch_axis="y", magnets_xy=[(0.0, -2.0, 8.2)])


# ===========================================================================
# C055 — NILOU (Zubayr Theater — Sabzeruz Dancer, Sumeru)
# ===========================================================================
def nilou_h01_sabzeruz_lotus_tiara() -> mf.Manifold:
    """Nilou's Curved Sabzeruz Lotus Horn-Headdress Tiara (`01_nilou_ref_1.jpg`, `146 mm` arc, head-curved!)."""
    bL_in = np.array([[-70.0, -4.5], [-34.0, -6.5], [0.0, -7.5]])
    bL_out = np.array([[-70.0, 3.0], [-34.0, 2.0], [0.0, 1.5]])
    band = build_sculpted_ribbon_mm(mirror_loop_L_to_R(bL_in), mirror_loop_L_to_R(bL_out), prof_concave_fluted_band(2.0, 8.0, 8.4, 5.0), n_s=150, n_u=30, z_base=-1.8, name="nil_hb")
    # 5 Padisarah lotus petals rising majestically from the forehead tiara + central turquoise gem!
    parts = [band]
    for ang_d, h_r in [(-46.0, 24.0), (-24.0, 32.0), (0.0, 40.0), (24.0, 32.0), (46.0, 24.0)]:
        p_L = np.array([[-4.8, 0.0], [-6.2, h_r * 0.58], [-1.0, h_r]])
        parts.append(build_sculpted_ribbon_mm(_rot(p_L, ang_d), _rot(mirror_x(p_L), ang_d), prof_baroque_keel(2.0, 9.0 if ang_d == 0 else 7.6, 0.50, 0.65, 0.42), n_s=48, n_u=22, z_base=-1.6, min_tip_w_mm=1.0, name=f"nil_lp_{ang_d:.0f}"))
    parts.append(make_faceted_diamond_gem_mm(0.0, 6.0, 8.0, 13.5, z_base=2.2, z_girdle=6.2, z_apex=11.6, name="nil_hg"))
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean(parts, mf.OpType.Add))
    return apply_mw99_dome_wrap(flat, r_horiz=82.0, r_vert=135.0, bridges=[(-42.0, -2.0, 10.4, 2.6, 10.0, "y"), (0.0, -2.0, 10.4, 2.6, 11.0, "y"), (42.0, -2.0, 10.4, 2.6, 10.0, "y")], max_edge_mm=1.8)


def nilou_h02_padisarah_hip_bow_brooch() -> mf.Manifold:
    """Nilou's Grand Padisarah Lotus Waist-Bow Brooch (`01_nilou_ref_1.jpg`, `66 x 56 mm`)."""
    p_in, p_out = _circle_ring(16.0, 23.5, n=96)
    ring = build_closed_ring_ribbon_mm(p_in, p_out, prof_concave_fluted_band(2.0, 8.4, 8.8, 5.4), n_u=30, z_base=-1.8, name="nil_br")
    disc = mf.Manifold.cylinder(5.0, 18.0, 18.0, circular_segments=48).translate([0.0, 0.0, -1.4])
    gem = make_domed_bead_mm(0.0, 0.0, 11.0, 13.5, z_base=2.2, z_foot=6.0, z_peak=12.4, name="nil_bg")
    wL_in = np.array([[-18.0, -4.0], [-28.0, 2.0], [-34.0, 12.0]])
    wL_out = np.array([[-18.0, 6.0], [-30.0, 12.0], [-36.0, 20.0]])
    wL = build_sculpted_ribbon_mm(wL_in, wL_out, prof_acanthus_blade(1.8, 1.8, 8.0, 0.45), n_s=48, n_u=22, z_base=-1.75, name="nil_wL")
    wR = build_sculpted_ribbon_mm(mirror_x(wL_in), mirror_x(wL_out), prof_acanthus_blade(1.8, 1.8, 8.0, 0.45), n_s=48, n_u=22, z_base=-1.78, name="nil_wR")
    m = clip_flat_back_mm(mf.Manifold.batch_boolean([ring, disc, gem, wL, wR], mf.OpType.Add))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])


def nilou_h03_collar_filigree_necklace_yoke() -> mf.Manifold:
    """Nilou's Curved Gold Filigree Collar-Necklace Yoke (`01_nilou_ref_1.jpg`, `134 mm` arc, neck-curved!)."""
    ang_L = np.linspace(math.radians(205.0), math.radians(270.0), 8)
    cL_in = np.column_stack([44.0 * np.cos(ang_L), 44.0 * np.sin(ang_L) + 56.0])
    cL_out = np.column_stack([66.0 * np.cos(ang_L), 66.0 * np.sin(ang_L) + 56.0])
    yoke = build_sculpted_ribbon_mm(mirror_loop_L_to_R(cL_in), mirror_loop_L_to_R(cL_out), prof_concave_fluted_band(2.0, 8.0, 8.4, 5.0), n_s=140, n_u=32, z_base=-1.8, name="nil_ny")
    gem = make_domed_bead_mm(0.0, 1.0, 7.6, 10.5, z_base=2.2, z_foot=5.8, z_peak=11.0, name="nil_ng")
    flat = clip_flat_back_mm(yoke + gem)
    return apply_mw99_dome_wrap(flat, r_horiz=72.0, r_vert=145.0, bridges=[(-34.0, 4.0, 10.4, 2.6, 10.0, "y"), (34.0, 4.0, 10.4, 2.6, 10.0, "y")], max_edge_mm=1.8)


# ===========================================================================
# C056 — LUMINE (Traveler — Outworlder)
# ===========================================================================
def lumine_h01_traveler_4pt_chest_brooch() -> mf.Manifold:
    """Lumine's ICONIC Faceted 4-Point Traveler Star-Diamond Chest Brooch (`02_lumine_ref_2.jpg` macro! `64 x 64 mm`)."""
    # Exact swept 4-point beveled frame cradling a bold proud square-diamond core!
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 32.0, 32.0, 32.0, 14.0, 14.0, z_base=-1.8, z_skirt=3.2, z_valley=6.4, z_apex=10.6, name="lum_st")
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 19.5, 19.5, 15.8, 15.8, 11.4, 11.4, z_base=1.8, z_skirt=5.2, z_ridge=11.6, z_groove=6.0, name="lum_bz")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 10.6, 10.6, z_base=4.6, z_girdle=8.4, z_apex=13.4, name="lum_gm")
    m = clip_flat_back_mm(mf.Manifold.batch_boolean([star, bez, gem], mf.OpType.Add))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])


def lumine_h02_wing_scroll_shoulder_clasp() -> mf.Manifold:
    """Lumine's Twin Wing-Scroll Dress Shoulder & Scarf Clasps (`01_lumine_ref_1.jpg` top-left inset, `62 x 38 mm`)."""
    wL_in = np.array([[-4.0, -4.0], [-18.0, 2.0], [-30.0, 14.0]])
    wL_out = np.array([[-4.0, 8.0], [-20.0, 14.0], [-32.0, 22.0]])
    wL = build_sculpted_ribbon_mm(wL_in, wL_out, prof_acanthus_blade(1.8, 1.8, 8.4, 0.45), n_s=60, n_u=24, z_base=-1.8, name="lum_wL")
    wR = build_sculpted_ribbon_mm(mirror_x(wL_in), mirror_x(wL_out), prof_acanthus_blade(1.8, 1.8, 8.4, 0.45), n_s=60, n_u=24, z_base=-1.84, name="lum_wR")
    gem = make_faceted_diamond_gem_mm(0.0, 2.0, 9.2, 13.0, z_base=-1.6, z_girdle=5.8, z_apex=11.0, name="lum_wg")
    m = clip_flat_back_mm(mf.Manifold.batch_boolean([wL, wR, gem], mf.OpType.Add))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 2.0), brooch_len=24.0, brooch_axis="x", magnets_xy=[(0.0, 2.0, 8.2)])


def lumine_h03_inteyvat_star_hairpin() -> mf.Manifold:
    """Lumine's Sculpted 5-Petal Inteyvat Hairpin Clip (`01_lumine_ref_1.jpg`, `52 mm` dia!)."""
    parts = []
    p_L = np.array([[-2.2, 5.0], [-8.4, 13.0], [-8.0, 21.0], [-3.2, 25.5], [0.0, 26.5]])
    p_in = np.array([[-0.8, 6.5], [-3.4, 13.5], [-3.2, 18.5], [-1.2, 20.5], [0.0, 21.0]])
    for k in range(5):
        a = k * 72.0
        parts.append(build_sculpted_ribbon_mm(_rot(mirror_loop_L_to_R(p_in), a), _rot(mirror_loop_L_to_R(p_L), a), prof_baroque_keel(1.8, 8.4, 0.50, 0.65, 0.40), n_s=64, n_u=24, z_base=-1.7 - 0.02 * k, name=f"lum_ip_{k}"))
    parts.append(mf.Manifold.cylinder(5.0, 11.5, 11.5, circular_segments=44).translate([0.0, 0.0, -1.4]))
    parts.append(make_domed_bead_mm(0.0, 0.0, 6.8, 6.8, z_base=2.0, z_foot=5.8, z_peak=11.0, name="lum_ig"))
    m = clip_flat_back_mm(mf.Manifold.batch_boolean(parts, mf.OpType.Add))
    return add_flat_brooch_rig_mm(m, hair_clip_xy=(0.0, 0.0))


# ===========================================================================
# C057 — TSARITSA (Anastasya — Cryo Archon of Snezhnaya)
# ===========================================================================
def tsaritsa_h01_cryo_archon_ice_tiara() -> mf.Manifold:
    """Tsaritsa's GRAND Curved Multi-Spire Cryo-Archon Ice-Crystal Tiara (`01_tsaritsa_ref_1.jpg`, `156 mm` arc!)."""
    bL_in = np.array([[-76.0, -5.0], [-38.0, -6.5], [0.0, -7.5]])
    bL_out = np.array([[-76.0, 2.5], [-38.0, 2.0], [0.0, 1.5]])
    band = build_sculpted_ribbon_mm(mirror_loop_L_to_R(bL_in), mirror_loop_L_to_R(bL_out), prof_concave_fluted_band(2.0, 8.2, 8.6, 5.2), n_s=160, n_u=30, z_base=-1.8, name="tsa_hb")
    parts = [band]
    # 7 tall Gothic ice-crystal spires crowned by a majestic central 6-point royal snowflake!
    for sx, sh, sw in [(-56.0, 24.0, 6.5), (-38.0, 34.0, 7.5), (-19.0, 44.0, 8.5), (0.0, 56.0, 11.0), (19.0, 44.0, 8.5), (38.0, 34.0, 7.5), (56.0, 24.0, 6.5)]:
        s_L = np.array([[sx - sw, -2.0], [sx - sw * 0.5, sh * 0.55], [sx, sh]])
        s_R = np.array([[sx + sw, -2.0], [sx + sw * 0.5, sh * 0.55], [sx, sh]])
        parts.append(build_sculpted_ribbon_mm(s_L, s_R, prof_baroque_keel(2.0, 9.4 if sx == 0 else 7.8, 0.50, 0.65, 0.45), n_s=52, n_u=22, z_base=-1.6, min_tip_w_mm=1.0, name=f"tsa_sp_{sx:.0f}"))
        parts.append(make_faceted_diamond_gem_mm(sx, sh * 0.42, sw * 0.42, sw * 0.72, z_base=2.2, z_girdle=5.8, z_apex=10.2, name=f"tsa_sg_{sx:.0f}"))
    parts.append(make_radial_star_mm(0.0, 28.0, 6, 16.0, 12.0, 6.5, z_base=2.2, z_skirt=5.4, z_valley=8.0, z_apex=12.6, name="tsa_sf"))
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean(parts, mf.OpType.Add))
    return apply_mw99_dome_wrap(flat, r_horiz=84.0, r_vert=135.0, bridges=[(-46.0, -2.0, 10.4, 2.6, 10.0, "y"), (0.0, -2.0, 10.4, 2.6, 12.0, "y"), (46.0, -2.0, 10.4, 2.6, 10.0, "y")], max_edge_mm=2.0)


def tsaritsa_h02_cryo_snowflake_throat_brooch() -> mf.Manifold:
    """Tsaritsa's 8-Point Royal Cryo Snowflake Throat Brooch (`01_tsaritsa_ref_1.jpg`, `62 mm` dia!)."""
    star = make_radial_star_mm(0.0, 0.0, 8, 31.0, 22.0, 11.5, z_base=-1.8, z_skirt=2.8, z_valley=5.6, z_apex=10.6, name="tsa_bs")
    r_in, r_out = _circle_ring(8.5, 13.5, n=84)
    ring = build_closed_ring_ribbon_mm(r_in, r_out, prof_baroque_keel(2.4, 10.4, 0.50, 0.65, 0.42), n_u=24, z_base=1.6, name="tsa_br")
    gem = make_domed_bead_mm(0.0, 0.0, 7.6, 7.6, z_base=2.2, z_foot=6.2, z_peak=12.4, name="tsa_bg")
    m = clip_flat_back_mm(star + ring + gem)
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=24.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])


def tsaritsa_h03_gothic_frost_skirt_crest() -> mf.Manifold:
    """Tsaritsa's Ornate Gothic Frost-Scroll Skirt & Sash Emblem (`02_tsaritsa_ref_2.jpg`, `58 x 78 mm`)."""
    fL = np.array([[-1.0, 38.0], [-14.0, 20.0], [-28.0, 4.0], [-16.0, -18.0], [-1.0, -38.0]])
    body = build_sculpted_ribbon_mm(fL, mirror_x(fL), prof_baroque_keel(2.0, 8.6, 0.50, 0.65, 0.45), n_s=96, n_u=28, z_base=-1.8, min_tip_w_mm=1.0, name="tsa_sk")
    gem = make_faceted_diamond_gem_mm(0.0, 2.0, 9.6, 16.0, z_base=2.2, z_girdle=6.2, z_apex=11.4, name="tsa_skg")
    m = clip_flat_back_mm(body + gem)
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=24.0, brooch_axis="y", magnets_xy=[(0.0, 0.0, 8.2)])


# ===========================================================================
# C058 — CAPITANO (Il Capitano — 1st Fatui Harbinger)
# ===========================================================================
def capitano_h01_snezhnayan_cape_hem_plate() -> mf.Manifold:
    """Capitano's EXACT Heavy Interlocking Gothic Diamond Cape-Hem Plate (`01_capitano_ref_1.jpg` & `02`, `84 x 116 mm`!)."""
    # Exact iconic triple-interlocking silver-iron gothic diamond trellis from Capitano's cloak hem!
    def _d_ring(cx, cy, rx, ry):
        o = np.array([[cx, cy + ry], [cx - rx, cy], [cx, cy - ry], [cx + rx, cy]], dtype=np.float64)
        i = np.array([[cx, cy + ry - 7.5], [cx - rx + 6.5, cy], [cx, cy - ry + 7.5], [cx + rx - 6.5, cy]], dtype=np.float64)
        sub = lambda pts: np.asarray([(1 - j / 12) * pts[k] + (j / 12) * pts[(k + 1) % 4] for k in range(4) for j in range(12)], dtype=np.float64)
        return build_closed_ring_ribbon_mm(sub(i), sub(o), prof_concave_fluted_band(2.0, 8.6, 9.0, 5.4), n_u=28, z_base=-1.8, name=f"cap_d_{cx:.0f}_{cy:.0f}")
    parts = [
        _d_ring(0.0, 26.0, 22.0, 32.0),
        _d_ring(0.0, -20.0, 22.0, 32.0),
        _d_ring(-22.0, 2.0, 19.0, 24.0),
        _d_ring(22.0, 2.0, 19.0, 24.0),
        make_faceted_diamond_gem_mm(0.0, 3.0, 9.0, 14.0, z_base=-1.6, z_girdle=5.8, z_apex=11.0, name="cap_cg"),
    ]
    m = clip_flat_back_mm(mf.Manifold.batch_boolean(parts, mf.OpType.Add))
    return add_flat_brooch_rig_mm(m, stitches_xy=[(-22.0, 2.0), (22.0, 2.0), (0.0, 48.0), (0.0, -42.0)])


def capitano_h02_harbinger_spiked_pauldron() -> mf.Manifold:
    """Capitano's Curved Dark-Knight Spiked Shoulder Pauldron (`01_capitano_ref_1.jpg`, `126 x 134 mm`, 2-axis curved!)."""
    sh_L_out = np.array([[-2.0, 66.0], [-42.0, 48.0], [-63.0, 6.0], [-54.0, -38.0], [-30.0, -60.0], [0.0, -66.0]])
    sh_L_in = np.array([[-1.2, 56.0], [-34.0, 40.0], [-52.0, 6.0], [-44.0, -32.0], [-23.0, -50.0], [0.0, -56.0]])
    rim = build_sculpted_ribbon_mm(mirror_loop_L_to_R(sh_L_in), mirror_loop_L_to_R(sh_L_out), prof_concave_fluted_band(2.4, 10.6, 11.2, 6.8), n_s=200, n_u=38, z_base=-1.8, name="cap_pr")
    mid = 0.55 * sh_L_in + 0.45 * sh_L_out
    base = build_sculpted_ribbon_mm(mid, mirror_x(mid), lambda s, u, w: 4.4 + 3.0 * np.power(np.maximum(0.0, 4 * u * (1 - u)), 0.6), n_s=96, n_u=36, z_base=-1.9, name="cap_pb")
    # Heavy Harbinger gothic crest ridge!
    ridge = make_faceted_diamond_gem_mm(0.0, 4.0, 14.5, 48.0, z_base=2.8, z_girdle=7.8, z_apex=13.4, name="cap_ps")
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean([rim, base, ridge], mf.OpType.Add))
    return apply_mw99_dome_wrap(flat, r_horiz=66.0, r_vert=128.0, bridges=[(-34.0, 18.0, 18.0, 3.0, 14.0, "y"), (34.0, 18.0, 18.0, 3.0, 14.0, "y"), (0.0, -28.0, 18.0, 3.0, 14.0, "x")], max_edge_mm=2.2)


def capitano_h03_harbinger_collar_gorget() -> mf.Manifold:
    """Capitano's Curved Spiked Harbinger Collar Gorget Clasp (`144 mm` arc, neck-curved!)."""
    ang_L = np.linspace(math.radians(202.0), math.radians(270.0), 8)
    cL_in = np.column_stack([46.0 * np.cos(ang_L), 46.0 * np.sin(ang_L) + 60.0])
    cL_out = np.column_stack([76.0 * np.cos(ang_L), 76.0 * np.sin(ang_L) + 60.0])
    yoke = build_sculpted_ribbon_mm(mirror_loop_L_to_R(cL_in), mirror_loop_L_to_R(cL_out), prof_concave_fluted_band(2.2, 9.0, 9.6, 5.8), n_s=150, n_u=34, z_base=-1.8, name="cap_gy")
    sp = make_faceted_diamond_gem_mm(0.0, -8.0, 12.0, 22.0, z_base=2.2, z_girdle=6.8, z_apex=12.4, name="cap_gs")
    flat = clip_flat_back_mm(yoke + sp)
    return apply_mw99_dome_wrap(flat, r_horiz=78.0, r_vert=155.0, bridges=[(-38.0, 4.0, 12.0, 2.8, 12.0, "y"), (38.0, 4.0, 12.0, 2.8, 12.0, "y")], max_edge_mm=2.0)


# ===========================================================================
# C059 — DOTTORE (Il Dottore — 2nd Fatui Harbinger)
# ===========================================================================
def dottore_h01_beaked_fatui_mask(with_rig: bool = True) -> mf.Manifold:
    """Dottore's ICONIC Curved Gold-and-Black Beaked Fatui Bird Half-Mask (`01_dottore_ref_1.jpg` bottom-right macro!!)."""
    # Dramatic swept upward hawk-beak mask with curved side cheek-wings + twin slanted eye cutouts + proud nose ridge!
    top_L = np.array([[-64.0, 12.0], [-42.0, 22.0], [-18.0, 38.0], [0.0, 56.0]])
    bot_L = np.array([[-62.0, -18.0], [-38.0, -24.0], [-16.0, -22.0], [0.0, -34.0]])
    shell = build_sculpted_ribbon_mm(mirror_loop_L_to_R(bot_L), mirror_loop_L_to_R(top_L), lambda s, u, w: 3.6 + 3.4 * np.power(np.maximum(0.0, 4 * u * (1 - u)), 0.55), n_s=160, n_u=40, z_base=-1.8, name="dot_sh")
    # Proud swept sculptural raven-beak central ridge (`Y = +54 .. -34 mm`, peaking to `Z = 16 mm`!)
    bk_L = np.array([[-1.2, 54.0], [-9.5, 16.0], [-12.0, -14.0], [-1.4, -34.0]])
    beak = build_sculpted_ribbon_mm(bk_L, mirror_x(bk_L), prof_baroque_keel(3.2, 16.0, 0.50, 0.65, 0.45), n_s=84, n_u=28, z_base=1.8, min_tip_w_mm=1.0, name="dot_bk")
    # Bold raised outer bevel rim framing the brow!
    br_L_in = np.array([[-58.0, 4.0], [-36.0, 14.0], [-14.0, 30.0], [0.0, 46.0]])
    brow = build_sculpted_ribbon_mm(mirror_loop_L_to_R(br_L_in), mirror_loop_L_to_R(top_L), prof_baroque_keel(3.0, 10.2, 0.50, 0.65, 0.45), n_s=150, n_u=24, z_base=1.6, name="dot_br")
    # Twin sharp angled eye cutouts (`IPD = 64 mm`, strict CCW!)
    eye_r = _ccw([[14.0, -4.0], [28.0, -8.0], [46.0, 4.0], [36.0, 12.0], [18.0, 5.0]])
    c_r = mf.Manifold.extrude(mf.CrossSection([eye_r]), 24.0).translate([0.0, 0.0, -4.0])
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean([shell, beak, brow], mf.OpType.Add) - (c_r + c_r.mirror([1.0, 0.0, 0.0])))
    bridges = [(-48.0, -2.0, 14.0, 3.0, 12.0, "x"), (48.0, -2.0, 14.0, 3.0, 12.0, "x"), (0.0, 26.0, 10.4, 2.6, 11.0, "y")] if with_rig else None
    return apply_mw99_dome_wrap(flat, r_horiz=76.0, r_vert=128.0, bridges=bridges, max_edge_mm=2.0)


def dottore_h02_abyssal_vial_spike_earring() -> mf.Manifold:
    """Dottore's EXACT Sleek Tapered Abyssal Vial-Spike Earring (`01_dottore_ref_1.jpg` top-right macro! `24 x 86 mm`)."""
    sp_L = np.array([[-0.8, 36.0], [-11.5, 16.0], [-8.0, -8.0], [-1.0, -46.0]])
    blade = build_sculpted_ribbon_mm(sp_L, mirror_x(sp_L), prof_baroque_keel(2.0, 9.6, 0.50, 0.65, 0.48), n_s=92, n_u=26, z_base=-1.8, min_tip_w_mm=1.0, name="dot_er")
    cap = make_beveled_diamond_bezel_mm(0.0, 24.0, 9.0, 12.0, 7.0, 9.4, 4.5, 6.2, z_base=2.2, z_skirt=5.2, z_ridge=10.6, z_groove=5.8, name="dot_ec")
    eye = mf.Manifold.cylinder(3.4, 4.2, 4.2, circular_segments=24).translate([0.0, 37.0, 0.0]) - mf.Manifold.cylinder(5.0, 1.7, 1.7, circular_segments=20).translate([0.0, 37.0, -0.6])
    return clip_flat_back_mm(blade + cap + eye)


def dottore_h03_harbinger_wing_pauldron() -> mf.Manifold:
    """Dottore's Curved Faceted Harbinger Shoulder-Wing Pauldron (`02_dottore_ref_2.jpg`, `114 x 120 mm`)."""
    sh_L_out = np.array([[-1.8, 58.0], [-36.0, 42.0], [-56.0, 6.0], [-46.0, -34.0], [-22.0, -54.0], [0.0, -60.0]])
    sh_L_in = np.array([[-1.0, 48.0], [-28.0, 34.0], [-46.0, 6.0], [-36.0, -28.0], [-16.0, -45.0], [0.0, -50.0]])
    rim = build_sculpted_ribbon_mm(mirror_loop_L_to_R(sh_L_in), mirror_loop_L_to_R(sh_L_out), prof_concave_fluted_band(2.2, 9.6, 10.2, 6.0), n_s=190, n_u=36, z_base=-1.8, name="dot_pr")
    mid = 0.55 * sh_L_in + 0.45 * sh_L_out
    base = build_sculpted_ribbon_mm(mid, mirror_x(mid), lambda s, u, w: 4.0 + 2.6 * np.power(np.maximum(0.0, 4 * u * (1 - u)), 0.6), n_s=90, n_u=34, z_base=-1.9, name="dot_pb")
    gem = make_faceted_diamond_gem_mm(0.0, 4.0, 12.5, 24.0, z_base=2.4, z_girdle=6.8, z_apex=12.0, name="dot_pg")
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean([rim, base, gem], mf.OpType.Add))
    return apply_mw99_dome_wrap(flat, r_horiz=62.0, r_vert=125.0, bridges=[(-28.0, 14.0, 16.0, 2.8, 12.0, "y"), (28.0, 14.0, 16.0, 2.8, 12.0, "y"), (0.0, -24.0, 16.0, 2.8, 12.0, "x")], max_edge_mm=2.2)


# ===========================================================================
# C060 — SANDRONE (Marionette — 7th Fatui Harbinger)
# ===========================================================================
def sandrone_h01_clockwork_gear_medallion() -> mf.Manifold:
    """Sandrone's EXACT Clockwork Marionette Gear-Wheel Chest Medallion (`01_sandrone_ref_1.jpg` top-left flat-lay! `68 mm`)."""
    r_in, r_out = _circle_ring(16.0, 25.0, n=108)
    rim = build_closed_ring_ribbon_mm(r_in, r_out, prof_concave_fluted_band(2.0, 8.2, 8.6, 5.2), n_u=32, z_base=-1.8, name="san_gr")
    parts = [rim]
    # 12 crisp machined clockwork gear teeth radiating at exact 30° symmetry + 4 internal spokes + ruby hub!
    for k in range(12):
        tooth = mf.Manifold.cube([6.2, 10.5, 6.8], center=True).translate([0.0, 28.5, 3.4]).rotate([0.0, 0.0, k * 30.0])
        parts.append(tooth)
    for k in range(4):
        spoke = mf.Manifold.cube([5.2, 38.0, 6.2], center=True).translate([0.0, 0.0, 3.1]).rotate([0.0, 0.0, k * 45.0])
        parts.append(spoke)
    parts.append(mf.Manifold.cylinder(6.4, 11.5, 11.5, circular_segments=40).translate([0.0, 0.0, -1.4]))
    parts.append(make_domed_bead_mm(0.0, 0.0, 7.6, 7.6, z_base=2.2, z_foot=6.2, z_peak=11.8, name="san_gg"))
    m = clip_flat_back_mm(mf.Manifold.batch_boolean(parts, mf.OpType.Add))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=26.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])


def sandrone_h02_baroque_heart_bow_brooch() -> mf.Manifold:
    """Sandrone's Baroque Heart-Bezel Marionette Bow Brooch (`01_sandrone_ref_1.jpg` flat-lay, `52 x 58 mm`)."""
    t = np.linspace(0.0, 2.0 * math.pi, 108, endpoint=False)
    hx = 16.0 * np.power(np.sin(t), 3)
    hy = 13.0 * np.cos(t) - 5.0 * np.cos(2 * t) - 2.0 * np.cos(3 * t) - np.cos(4 * t)
    h_out = np.column_stack([hx * 1.48, hy * 1.48])
    h_in = np.column_stack([hx * 0.94, hy * 0.94])
    frame = build_closed_ring_ribbon_mm(h_in, h_out, prof_concave_fluted_band(2.0, 8.4, 8.8, 5.2), n_u=32, z_base=-1.8, name="san_hr")
    cup = mf.Manifold.cylinder(4.6, 16.2, 16.2, circular_segments=48).translate([0.0, -1.5, -1.4])
    gem = make_faceted_diamond_gem_mm(0.0, -1.0, 10.4, 13.8, z_base=1.8, z_girdle=6.0, z_apex=11.6, name="san_hg")
    m = clip_flat_back_mm(frame + cup + gem)
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=24.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])


def sandrone_h03_clockwork_doll_winder_key() -> mf.Manifold:
    """Sandrone's Ornate Marionette Clockwork Winder Key Pendant (`01_sandrone_ref_1.jpg`, `56 x 84 mm`)."""
    # Classic dual-loop baroque wind-up doll key!
    lL_in, lL_out = _circle_ring(10.0, 15.5, n=72, cx=-13.0, cy=22.0)
    lR_in, lR_out = _circle_ring(10.0, 15.5, n=72, cx=13.0, cy=22.0)
    loopL = build_closed_ring_ribbon_mm(lL_in, lL_out, prof_concave_fluted_band(1.8, 7.6, 8.0, 5.0), n_u=26, z_base=-1.8, name="san_kL")
    loopR = build_closed_ring_ribbon_mm(lR_in, lR_out, prof_concave_fluted_band(1.8, 7.6, 8.0, 5.0), n_u=26, z_base=-1.8, name="san_kR")
    sh_L = np.array([[-4.4, 24.0], [-4.0, -10.0], [-5.2, -38.0]])
    shaft = build_sculpted_ribbon_mm(sh_L, mirror_x(sh_L), prof_baroque_keel(2.0, 8.4, 0.50, 0.65, 0.45), n_s=64, n_u=24, z_base=-1.75, name="san_ks")
    col = mf.Manifold.cube([16.0, 5.6, 7.2], center=True).translate([0.0, 2.0, 3.6])
    gem = make_faceted_diamond_gem_mm(0.0, 22.0, 6.2, 9.6, z_base=1.8, z_girdle=5.8, z_apex=10.4, name="san_kg")
    m = clip_flat_back_mm(mf.Manifold.batch_boolean([loopL, loopR, shaft, col, gem], mf.OpType.Add))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, -8.0), brooch_len=24.0, brooch_axis="y", magnets_xy=[(0.0, -8.0, 8.2)])


# ===========================================================================
# C061 — BENNETT (Adventurer's Guild — Mondstadt)
# ===========================================================================
def bennett_h01_adventurer_goggles() -> mf.Manifold:
    """Bennett's Iconic Curved Adventurer's Guild Twin-Lens Round Goggles (`01_bennett_ref_1.jpg`, IPD 64mm!)."""
    rL_in, rL_out = _circle_ring(20.0, 28.0, n=84, cx=-32.0, cy=0.0)
    rR_in, rR_out = _circle_ring(20.0, 28.0, n=84, cx=32.0, cy=0.0)
    gL = build_closed_ring_ribbon_mm(rL_in, rL_out, prof_concave_fluted_band(2.4, 14.0, 15.0, 10.4), n_u=32, z_base=-1.6, name="ben_gL")
    gR = build_closed_ring_ribbon_mm(rR_in, rR_out, prof_concave_fluted_band(2.4, 14.0, 15.0, 10.4), n_u=32, z_base=-1.6, name="ben_gR")
    bridge = mf.Manifold.cube([22.0, 11.0, 9.0], center=True).translate([0.0, 2.0, 4.5])
    lugL = mf.Manifold.cube([16.0, 18.0, 8.4], center=True).translate([-61.0, 0.0, 4.2])
    lugR = mf.Manifold.cube([16.0, 18.0, 8.4], center=True).translate([61.0, 0.0, 4.2])
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean([gL, gR, bridge, lugL, lugR], mf.OpType.Add))
    return apply_mw99_dome_wrap(flat, r_horiz=82.0, r_vert=None, bridges=[(-61.0, 0.0, 14.0, 3.0, 10.0, "x"), (61.0, 0.0, 14.0, 3.0, 10.0, "x")], max_edge_mm=2.0)


def bennett_h02_adventurer_compass_belt_buckle() -> mf.Manifold:
    """Bennett's Heavy Adventurer's Guild Cross-Compass Belt Buckle (`01_bennett_ref_1.jpg`, `64 x 46 mm`)."""
    fr_o = np.array([[-32.0, 23.0], [-32.0, -23.0], [32.0, -23.0], [32.0, 23.0]], dtype=np.float64)
    fr_i = np.array([[-23.0, 15.0], [-23.0, -15.0], [23.0, -15.0], [23.0, 15.0]], dtype=np.float64)
    sub = lambda pts: np.asarray([(1 - j / 12) * pts[k] + (j / 12) * pts[(k + 1) % 4] for k in range(4) for j in range(12)], dtype=np.float64)
    frame = build_closed_ring_ribbon_mm(sub(fr_i), sub(fr_o), prof_concave_fluted_band(2.0, 8.2, 8.6, 5.4), n_u=28, z_base=-1.8, name="ben_bf")
    bar = mf.Manifold.cube([5.8, 42.0, 7.6], center=True).translate([0.0, 0.0, 3.8])
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 12.0, 12.0, 12.0, 5.0, 5.0, z_base=2.2, z_skirt=5.4, z_valley=7.4, z_apex=10.8, name="ben_bs")
    return clip_flat_back_mm(frame + bar + star)


def bennett_h03_backpack_brass_clasp() -> mf.Manifold:
    """Bennett's Heavy Brass Adventurer Backpack & Pouch Clasp (`02_bennett_ref_2.jpg`, `48 x 54 mm`)."""
    v_L_out = np.array([[-24.0, 24.0], [-20.0, -2.0], [0.0, -27.0]])
    v_L_in = np.array([[-15.0, 22.0], [-12.0, 2.0], [0.0, -16.0]])
    frame = build_sculpted_ribbon_mm(mirror_loop_L_to_R(v_L_in), mirror_loop_L_to_R(v_L_out), prof_baroque_keel(2.0, 8.0, 0.50, 0.65, 0.45), n_s=110, n_u=26, z_base=-1.8, name="ben_pc")
    bar = mf.Manifold.cube([42.0, 5.6, 6.4], center=True).translate([0.0, 20.0, 3.2])
    gem = make_faceted_diamond_gem_mm(0.0, 6.0, 13.5, 16.5, z_base=-1.6, z_girdle=5.2, z_apex=9.4, name="ben_pg")
    m = clip_flat_back_mm(frame + bar + gem)
    return add_flat_brooch_rig_mm(m, stitches_xy=[(-14.0, 20.0), (14.0, 20.0)])


# ===========================================================================
# C062 — SUCROSE (Bio-Alchemist — Knights of Favonius, Mondstadt)
# ===========================================================================
def sucrose_h01_alchemist_beret_emblem() -> mf.Manifold:
    """Sucrose's Curved Alchemist Cross-Bar Beret Emblem (`01_sucrose_ref_1.jpg`, `102 mm` arc, beret-curved!)."""
    bL = np.array([[-48.0, -6.5], [0.0, -7.5]])
    tL = np.array([[-48.0, 6.5], [0.0, 7.5]])
    bar = build_sculpted_ribbon_mm(mirror_loop_L_to_R(bL), mirror_loop_L_to_R(tL), prof_concave_fluted_band(2.0, 7.8, 8.2, 5.0), n_s=130, n_u=28, z_base=-1.8, name="suc_br")
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 20.0, 22.0, 20.0, 7.8, 7.8, z_base=-1.6, z_skirt=3.0, z_valley=6.0, z_apex=11.0, name="suc_bs")
    dot = make_domed_bead_mm(0.0, 0.0, 6.0, 6.0, z_base=3.0, z_foot=6.8, z_peak=12.4, name="suc_bd")
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean([bar, star, dot], mf.OpType.Add))
    return apply_mw99_dome_wrap(flat, r_horiz=78.0, r_vert=None, bridges=[(-28.0, 0.0, 10.4, 2.6, 10.0, "y"), (28.0, 0.0, 10.4, 2.6, 10.0, "y")], max_edge_mm=1.8)


def sucrose_h02_alchemy_throat_bow_brooch() -> mf.Manifold:
    """Sucrose's Layered Diamond Alchemy Throat Bow Brooch (`01_sucrose_ref_1.jpg`, `56 x 46 mm`)."""
    wL_in = np.array([[-8.0, -4.0], [-22.0, 4.0], [-28.0, 14.0]])
    wL_out = np.array([[-8.0, 8.0], [-24.0, 16.0], [-30.0, 22.0]])
    wL = build_sculpted_ribbon_mm(wL_in, wL_out, prof_baroque_keel(1.8, 8.0, 0.50, 0.65, 0.42), n_s=56, n_u=24, z_base=-1.8, name="suc_wL")
    wR = build_sculpted_ribbon_mm(mirror_x(wL_in), mirror_x(wL_out), prof_baroque_keel(1.8, 8.0, 0.50, 0.65, 0.42), n_s=56, n_u=24, z_base=-1.84, name="suc_wR")
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 15.0, 21.0, 12.0, 16.8, 8.4, 11.8, z_base=-1.6, z_skirt=3.2, z_ridge=10.4, z_groove=4.8, name="suc_tb")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 7.6, 10.8, z_base=3.8, z_girdle=7.0, z_apex=12.0, name="suc_tg")
    m = clip_flat_back_mm(mf.Manifold.batch_boolean([wL, wR, bez, gem], mf.OpType.Add))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=24.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])


def sucrose_h03_alchemist_lapel_badge() -> mf.Manifold:
    """Sucrose's Faceted Alchemist Collar & Sleeve Lapel Badge (`38 x 48 mm`)."""
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 19.0, 24.0, 19.0, 7.4, 7.4, z_base=-1.8, z_skirt=2.6, z_valley=5.4, z_apex=9.8, name="suc_lb")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.8, 9.6, z_base=2.6, z_girdle=6.2, z_apex=11.0, name="suc_lg")
    m = clip_flat_back_mm(star + gem)
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=20.0, brooch_axis="y", magnets_xy=[(0.0, 0.0, 8.2)])


def build_wave4c():
    only = set(sys.argv[1:])
    specs = [
        {
            "code": "C053", "slug": "Amber", "name": "Amber (Outrider - Knights of Favonius)",
            "palette": ["#DCB24A", "#B2242C"],
            "plate_groups": [("main", "Hero Outrider Goggles, Corset Crest & Belt Clasps", "#DCB24A", 1), ("accent", "Buckles, Studs & Aglets", "#B2242C", 2)],
            "parts": [
                {"id": "H01", "slug": "Amber_Outrider_TwinLens_Goggles_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True,
                 "zone": "Forehead / Headband (IPD 64mm)", "mount": "MW_100 Head-Curved (R=82mm) + twin 14mm strap bridges", "builder": amber_h01_outrider_goggles},
                {"id": "H02", "slug": "Amber_Outrider_WingedFlame_Corset_Crest", "qty": 1, "hero": True, "curved": False, "needs_supports": False,
                 "zone": "Front Leather Corset", "mount": "Dead-flat Z=0: 24mm brooch bay + Ø8mm magnet", "builder": amber_h02_outrider_winged_corset_crest},
                {"id": "H03", "slug": "Amber_Outrider_Belt_Pouch_Clasp", "qty": 2, "hero": True, "curved": False, "needs_supports": False,
                 "zone": "Belt & Hip Pouches", "mount": "Dead-flat Z=0: twin flush stitch tunnels", "builder": amber_h03_outrider_belt_pouch_clasp},
                {"id": "P04", "slug": "Outrider_Belt_Buckle", "qty": 2, "zone": "Waist & Leg Belts", "mount": "Dead-flat Z=0: open frame", "plate_group": "accent",
                 "builder": lambda: motif_belt_buckle_frame(50.0, 34.0, "rect", 5.4)},
                {"id": "P05", "slug": "Corset_Gold_Rivet_Stud", "qty": 10, "zone": "Corset, Gloves & Boots", "mount": "Dead-flat Z=0: flush stitch tunnel", "plate_group": "accent",
                 "builder": lambda: motif_faceted_stud_or_button(18.0, "round", 4.6, "stitch")},
                {"id": "P06", "slug": "Hood_Cord_Aglet", "qty": 4, "zone": "Red Hood & Shorts Ties", "mount": "Prints upright (0 supports)", "plate_group": "main",
                 "builder": lambda: motif_cord_aglet(10.0, 22.0)},
            ],
        },
        {
            "code": "C054", "slug": "Nahida", "name": "Nahida (Lesser Lord Kusanali - Dendro Archon)",
            "palette": ["#DCB854", "#36A85C"],
            "plate_groups": [("main", "Hero Lotus Boot Cages, Leaf Hair-Crown & Collar Clasp", "#DCB854", 1), ("accent", "Dendro Studs & Drops", "#36A85C", 2)],
            "parts": [
                {"id": "H01", "slug": "Nahida_Openwork_Dendro_Lotus_BootCage_Curved", "qty": 2, "hero": True, "curved": True, "needs_supports": True,
                 "zone": "Left & Right Ankles / Boot Cuffs", "mount": "MW_100 Ankle-Curved (R=44mm) + twin 12mm clip bridges", "builder": nahida_h01_dendro_lotus_boot_cage},
                {"id": "H02", "slug": "Nahida_3Leaf_Dendro_HairCrown_Clip", "qty": 1, "hero": True, "curved": False, "needs_supports": False,
                 "zone": "Side Hair / Bangs", "mount": "Dead-flat Z=0: recessed MW_66 hair-clip tunnel", "builder": nahida_h02_dendro_leaf_hair_crown},
                {"id": "H03", "slug": "Nahida_Golden_LeafTeardrop_Collar_Clasp", "qty": 1, "hero": True, "curved": False, "needs_supports": False,
                 "zone": "Center Throat Collar", "mount": "Dead-flat Z=0: 22mm brooch bay + Ø8mm magnet", "builder": nahida_h03_leaf_teardrop_collar_clasp},
                {"id": "P04", "slug": "Dress_Dendro_Leaf_Stud", "qty": 8, "zone": "Dress Hem & Cape Straps", "mount": "Dead-flat Z=0: flush stitch tunnel", "plate_group": "accent",
                 "builder": lambda: motif_faceted_stud_or_button(20.0, "diamond", 4.6, "stitch")},
                {"id": "P05", "slug": "Sleeve_Leaf_Pendant_Drop", "qty": 4, "zone": "Trailing Sleeves", "mount": "Dead-flat Z=0: jump-ring eyelet", "plate_group": "accent",
                 "builder": lambda: motif_pendant_drop(18.0, 40.0, "spear", 4.8)},
            ],
        },
        {
            "code": "C055", "slug": "Nilou", "name": "Nilou (Zubayr Theater - Sabzeruz Dancer)",
            "palette": ["#E2B852", "#2884C4"],
            "plate_groups": [("main", "Hero Sabzeruz Tiara, Lotus Brooch & Collar Yoke", "#E2B852", 1), ("accent", "Rosettes, Studs & Drops", "#2884C4", 2)],
            "parts": [
                {"id": "H01", "slug": "Nilou_Sabzeruz_Lotus_Headdress_Tiara_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True,
                 "zone": "Forehead / Crown Headdress", "mount": "MW_100 Head-Curved (R=82/135mm) + 3 diamond-roof bridges + 6 eyelets", "builder": nilou_h01_sabzeruz_lotus_tiara},
                {"id": "H02", "slug": "Nilou_Padisarah_Lotus_WaistBow_Brooch", "qty": 1, "hero": True, "curved": False, "needs_supports": False,
                 "zone": "Front Waist Sash Bow", "mount": "Dead-flat Z=0: 28mm brooch bay + Ø8mm magnet", "builder": nilou_h02_padisarah_hip_bow_brooch},
                {"id": "H03", "slug": "Nilou_Filigree_Collar_Necklace_Yoke_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True,
                 "zone": "Front Neck / Collarbone", "mount": "MW_100 Neck-Curved (R=72/145mm) + twin diamond-roof bridges", "builder": nilou_h03_collar_filigree_necklace_yoke},
                {"id": "P04", "slug": "Lotus_Skirt_Rosette", "qty": 4, "zone": "Hip Drapes & Sleeves", "mount": "Dead-flat Z=0: magnet + stitch tunnels", "plate_group": "accent",
                 "builder": lambda: motif_rosette_flower_clasp(30.0, 5, 5.2, "magnet_stitch")},
                {"id": "P05", "slug": "Veil_Teardrop_Drop", "qty": 6, "zone": "Veil & Skirt Hem", "mount": "Dead-flat Z=0: jump-ring eyelet", "plate_group": "accent",
                 "builder": lambda: motif_pendant_drop(18.0, 38.0, "diamond", 4.8)},
            ],
            "flagged": [
                {"name": "Curved Sabzeruz Antelope Horns", "print_qty": 2, "ref_file": "01_nilou_ref_1.jpg",
                 "reason": "Organic curved tapering Goddess-of-Flowers horns require organic smooth horn sculpting rather than flat/plate jewelry CAD."}
            ],
        },
        {
            "code": "C056", "slug": "Lumine", "name": "Lumine (Traveler - Outworlder)",
            "palette": ["#E2BE62", "#3A8CC8"],
            "plate_groups": [("main", "Hero 4-Pt Star Chest Brooch, Wing Clasps & Inteyvat Hairpins", "#E2BE62", 1), ("accent", "Dress Studs, Drops & Aglets", "#3A8CC8", 2)],
            "parts": [
                {"id": "H01", "slug": "Lumine_Traveler_4Point_StarDiamond_Chest_Brooch", "qty": 1, "hero": True, "curved": False, "needs_supports": False,
                 "zone": "Center Chest Dress Emblem", "mount": "Dead-flat Z=0: 28mm brooch bay + Ø8mm magnet", "builder": lumine_h01_traveler_4pt_chest_brooch},
                {"id": "H02", "slug": "Lumine_WingScroll_Shoulder_Scarf_Clasp", "qty": 2, "hero": True, "curved": False, "needs_supports": False,
                 "zone": "Shoulders / Trailing Scarf", "mount": "Dead-flat Z=0: 24mm brooch bay + Ø8mm magnet", "builder": lumine_h02_wing_scroll_shoulder_clasp},
                {"id": "H03", "slug": "Lumine_Inteyvat_5Petal_Hairpin_Clip", "qty": 2, "hero": True, "curved": False, "needs_supports": False,
                 "zone": "Left Side Hair", "mount": "Dead-flat Z=0: recessed MW_66 hair-clip tunnel", "builder": lumine_h03_inteyvat_star_hairpin},
                {"id": "P04", "slug": "Dress_Hem_Diamond_Stud", "qty": 8, "zone": "Dress Hem, Gloves & Boots", "mount": "Dead-flat Z=0: flush stitch tunnel", "plate_group": "accent",
                 "builder": lambda: motif_faceted_stud_or_button(18.0, "diamond", 4.6, "stitch")},
                {"id": "P05", "slug": "Scarf_Tail_Spear_Drop", "qty": 4, "zone": "Back Scarf Tails", "mount": "Dead-flat Z=0: jump-ring eyelet", "plate_group": "accent",
                 "builder": lambda: motif_pendant_drop(18.0, 42.0, "spear", 4.8)},
                {"id": "P06", "slug": "Cord_Aglet_Tip", "qty": 4, "zone": "Dress & Boot Ties", "mount": "Prints upright (0 supports)", "plate_group": "main",
                 "builder": lambda: motif_cord_aglet(9.5, 20.0)},
            ],
        },
        {
            "code": "C057", "slug": "Tsaritsa", "name": "Tsaritsa (Anastasya - Cryo Archon of Snezhnaya)",
            "palette": ["#C8DCFA", "#2454A8"],
            "plate_groups": [("main", "Hero Cryo Archon Ice Tiara, Snowflake Brooch & Frost Crests", "#C8DCFA", 1), ("accent", "Icicle Drops & Studs", "#2454A8", 2)],
            "parts": [
                {"id": "H01", "slug": "Tsaritsa_CryoArchon_MultiSpire_Ice_Tiara_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True,
                 "zone": "Crown / Royal Headpiece", "mount": "MW_100 Head-Curved (R=84/135mm) + 3 diamond-roof bridges + 6 eyelets", "builder": tsaritsa_h01_cryo_archon_ice_tiara},
                {"id": "H02", "slug": "Tsaritsa_8Point_Cryo_Snowflake_Throat_Brooch", "qty": 1, "hero": True, "curved": False, "needs_supports": False,
                 "zone": "Center Throat Collar", "mount": "Dead-flat Z=0: 24mm brooch bay + Ø8mm magnet", "builder": tsaritsa_h02_cryo_snowflake_throat_brooch},
                {"id": "H03", "slug": "Tsaritsa_Gothic_FrostScroll_Skirt_Crest", "qty": 2, "hero": True, "curved": False, "needs_supports": False,
                 "zone": "Front & Back Gown Panels", "mount": "Dead-flat Z=0: 24mm brooch bay + Ø8mm magnet", "builder": tsaritsa_h03_gothic_frost_skirt_crest},
                {"id": "P04", "slug": "Frost_Diamond_Gown_Stud", "qty": 10, "zone": "Bodice, Sleeves & Train", "mount": "Dead-flat Z=0: flush stitch tunnel", "plate_group": "accent",
                 "builder": lambda: motif_faceted_stud_or_button(20.0, "diamond", 4.8, "stitch")},
                {"id": "P05", "slug": "Icicle_Crystal_Pendant_Drop", "qty": 6, "zone": "Cuffs, Ribbon & Hem", "mount": "Dead-flat Z=0: jump-ring eyelet", "plate_group": "accent",
                 "builder": lambda: motif_pendant_drop(18.0, 44.0, "spear", 5.0)},
            ],
        },
        {
            "code": "C058", "slug": "Capitano", "name": "Capitano (Il Capitano - 1st Fatui Harbinger)",
            "palette": ["#B4BAC6", "#1C2438"],
            "plate_groups": [("main", "Hero Cape-Hem Trellis Plates, Pauldrons & Collar Gorget", "#B4BAC6", 1), ("accent", "Heavy Buckles & Armor Studs", "#1C2438", 2)],
            "parts": [
                {"id": "H01", "slug": "Capitano_Snezhnayan_Gothic_CapeHem_Plate", "qty": 2, "hero": True, "curved": False, "needs_supports": False,
                 "zone": "Lower Cloak Front & Rear Hem", "mount": "Dead-flat Z=0 (0 supports): 4 flush sew-in stitch tunnels", "builder": capitano_h01_snezhnayan_cape_hem_plate},
                {"id": "H02", "slug": "Capitano_Harbinger_Spiked_Pauldron_Curved", "qty": 2, "hero": True, "curved": True, "needs_supports": True,
                 "zone": "Left & Right Shoulders", "mount": "MW_100 2-Axis Shoulder-Curved (R=66/128mm) + 3-point 18mm strap bridges", "builder": capitano_h02_harbinger_spiked_pauldron},
                {"id": "H03", "slug": "Capitano_Harbinger_Collar_Gorget_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True,
                 "zone": "Front Neck / Cloak Collar", "mount": "MW_100 Neck-Curved (R=78/155mm) + twin 12mm strap bridges", "builder": capitano_h03_harbinger_collar_gorget},
                {"id": "P04", "slug": "Harbinger_Heavy_Belt_Buckle", "qty": 2, "zone": "Coat & Cloak Straps", "mount": "Dead-flat Z=0: open hex frame", "plate_group": "accent",
                 "builder": lambda: motif_belt_buckle_frame(56.0, 40.0, "hex", 5.8)},
                {"id": "P05", "slug": "Cloak_Iron_Diamond_Stud", "qty": 10, "zone": "Cloak Lapels & Gauntlets", "mount": "Dead-flat Z=0: flush stitch tunnel", "plate_group": "accent",
                 "builder": lambda: motif_faceted_stud_or_button(22.0, "diamond", 5.2, "stitch")},
            ],
            "flagged": [
                {"name": "Full Enclosing Faceless Harbinger Helmet", "print_qty": 1, "ref_file": "01_capitano_ref_1.jpg",
                 "reason": "Full 360-degree enclosing armored helmet belongs in a dedicated full-helmet build rather than garment accessory hardware."}
            ],
        },
        {
            "code": "C059", "slug": "Dottore", "name": "Dottore (Il Dottore - 2nd Fatui Harbinger)",
            "palette": ["#DCB24A", "#1E304A"],
            "plate_groups": [("main", "Hero Beaked Fatui Mask, Wing Pauldrons & Vial Earrings", "#DCB24A", 1), ("accent", "Collar Tips, Buckles & Studs", "#1E304A", 2)],
            "parts": [
                {"id": "H01a", "slug": "Dottore_Beaked_Fatui_Bird_Mask_Curved_Rigged", "qty": 1, "hero": True, "curved": True, "needs_supports": True,
                 "zone": "Upper Face / Eyes (IPD 64mm)", "mount": "MW_100 2-Axis Face-Curved (R=76/128mm) + twin 14mm elastic bridges + crown clip", "builder": lambda: dottore_h01_beaked_fatui_mask(True)},
                {"id": "H01b", "slug": "Dottore_Beaked_Fatui_Bird_Mask_Curved_Clean", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "optional_clean": True,
                 "zone": "Beaked Mask (Clean Shell)", "mount": "MW_100 2-Axis Face-Curved clean inner shell", "builder": lambda: dottore_h01_beaked_fatui_mask(False)},
                {"id": "H02", "slug": "Dottore_Abyssal_VialSpike_Earring", "qty": 2, "hero": True, "curved": False, "needs_supports": False,
                 "zone": "Left & Right Ears", "mount": "Dead-flat Z=0 (0 supports): top ear-hook bore", "builder": dottore_h02_abyssal_vial_spike_earring},
                {"id": "H03", "slug": "Dottore_Harbinger_Wing_Pauldron_Curved", "qty": 2, "hero": True, "curved": True, "needs_supports": True,
                 "zone": "Left & Right Shoulders", "mount": "MW_100 2-Axis Shoulder-Curved (R=62/125mm) + 3-point 16mm strap bridges", "builder": dottore_h03_harbinger_wing_pauldron},
                {"id": "P04", "slug": "Coat_Harness_Belt_Buckle", "qty": 2, "zone": "Chest & Waist Straps", "mount": "Dead-flat Z=0: open rect frame", "plate_group": "accent",
                 "builder": lambda: motif_belt_buckle_frame(52.0, 36.0, "rect", 5.4)},
                {"id": "P05", "slug": "Coat_Spike_Diamond_Stud", "qty": 8, "zone": "Coat Lapels & Boots", "mount": "Dead-flat Z=0: flush stitch tunnel", "plate_group": "accent",
                 "builder": lambda: motif_faceted_stud_or_button(20.0, "diamond", 5.0, "stitch")},
            ],
        },
        {
            "code": "C060", "slug": "Sandrone", "name": "Sandrone (Marionette - 7th Fatui Harbinger)",
            "palette": ["#DCB24A", "#982436"],
            "plate_groups": [("main", "Hero Clockwork Gear, Heart Bow Brooches & Winder Key", "#DCB24A", 1), ("accent", "Collar Tips, Studs & Drops", "#982436", 2)],
            "parts": [
                {"id": "H01", "slug": "Sandrone_Clockwork_Marionette_Gear_Medallion", "qty": 1, "hero": True, "curved": False, "needs_supports": False,
                 "zone": "Center Chest / Bustle Core", "mount": "Dead-flat Z=0: 26mm brooch bay + Ø8mm magnet", "builder": sandrone_h01_clockwork_gear_medallion},
                {"id": "H02", "slug": "Sandrone_Baroque_HeartBezel_Bow_Brooch", "qty": 2, "hero": True, "curved": False, "needs_supports": False,
                 "zone": "Throat Bow & Skirt Bustle", "mount": "Dead-flat Z=0: 24mm brooch bay + Ø8mm magnet", "builder": sandrone_h02_baroque_heart_bow_brooch},
                {"id": "H03", "slug": "Sandrone_Marionette_Clockwork_Winder_Key", "qty": 1, "hero": True, "curved": False, "needs_supports": False,
                 "zone": "Back Bustle / Waist Key Charm", "mount": "Dead-flat Z=0: 24mm brooch bay + Ø8mm magnet", "builder": sandrone_h03_clockwork_doll_winder_key},
                {"id": "P04", "slug": "Dress_Collar_Point_Tip", "qty": 2, "zone": "Collar Points", "mount": "Click-in collar pinch clip slot", "plate_group": "accent",
                 "builder": lambda: motif_collar_tip_spear(26.0, 32.0, True)},
                {"id": "P05", "slug": "Click_In_Collar_Pinch_Clip", "qty": 2, "zone": "Collar Clip Backings", "mount": "Flat Z=0 (100% infill spring clip)", "plate_group": "accent", "infill_override": "100%",
                 "builder": lambda: build_click_in_collar_pinch_clip()},
                {"id": "P06", "slug": "Bustle_Heart_Stud", "qty": 8, "zone": "Bodice & Skirt Trim", "mount": "Dead-flat Z=0: flush stitch tunnel", "plate_group": "accent",
                 "builder": lambda: motif_faceted_stud_or_button(18.0, "heart", 4.6, "stitch")},
                {"id": "P07", "slug": "Ribbon_Pendant_Drop", "qty": 4, "zone": "Skirt & Hair Ribbons", "mount": "Dead-flat Z=0: jump-ring eyelet", "plate_group": "main",
                 "builder": lambda: motif_pendant_drop(18.0, 40.0, "diamond", 4.8)},
            ],
        },
        {
            "code": "C061", "slug": "Bennett", "name": "Bennett (Adventurer's Guild - Mondstadt)",
            "palette": ["#D8AC4E", "#4A3A32"],
            "plate_groups": [("main", "Hero Adventurer Goggles, Compass Buckle & Pouch Clasps", "#D8AC4E", 1), ("accent", "Harness Buckles & Studs", "#4A3A32", 2)],
            "parts": [
                {"id": "H01", "slug": "Bennett_Adventurer_TwinLens_Goggles_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True,
                 "zone": "Forehead / Headband (IPD 64mm)", "mount": "MW_100 Head-Curved (R=82mm) + twin 14mm strap bridges", "builder": bennett_h01_adventurer_goggles},
                {"id": "H02", "slug": "Bennett_Adventurer_Compass_Belt_Buckle", "qty": 1, "hero": True, "curved": False, "needs_supports": False,
                 "zone": "Front Waist Belt", "mount": "Dead-flat Z=0 (0 supports): heavy open pass-through frame", "builder": bennett_h02_adventurer_compass_belt_buckle},
                {"id": "H03", "slug": "Bennett_Brass_Backpack_Pouch_Clasp", "qty": 2, "hero": True, "curved": False, "needs_supports": False,
                 "zone": "Back Scroll Pouch & Hip Pack", "mount": "Dead-flat Z=0: twin flush stitch tunnels", "builder": bennett_h03_backpack_brass_clasp},
                {"id": "P04", "slug": "Strap_Rect_Buckle", "qty": 4, "zone": "Shoulder & Boot Straps", "mount": "Dead-flat Z=0: open rect frame", "plate_group": "accent",
                 "builder": lambda: motif_belt_buckle_frame(42.0, 30.0, "rect", 5.0)},
                {"id": "P05", "slug": "Jacket_Brass_Rivet_Stud", "qty": 8, "zone": "Vest, Shorts & Gloves", "mount": "Dead-flat Z=0: flush stitch tunnel", "plate_group": "accent",
                 "builder": lambda: motif_faceted_stud_or_button(18.0, "round", 4.6, "stitch")},
                {"id": "P06", "slug": "Vest_Cord_Aglet", "qty": 4, "zone": "Lacing & Tie Ends", "mount": "Prints upright (0 supports)", "plate_group": "main",
                 "builder": lambda: motif_cord_aglet(10.0, 22.0)},
            ],
        },
        {
            "code": "C062", "slug": "Sucrose", "name": "Sucrose (Bio-Alchemist - Knights of Favonius)",
            "palette": ["#DCB654", "#28488A"],
            "plate_groups": [("main", "Hero Beret Emblem, Throat Bow Brooch & Lapel Badges", "#DCB654", 1), ("accent", "Collar Tips, Studs & Drops", "#28488A", 2)],
            "parts": [
                {"id": "H01", "slug": "Sucrose_Alchemist_CrossBar_Beret_Emblem_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True,
                 "zone": "Alchemist Beret Front", "mount": "MW_100 Hat-Curved (R=78mm) + twin diamond-roof bridges", "builder": sucrose_h01_alchemist_beret_emblem},
                {"id": "H02", "slug": "Sucrose_Alchemy_Diamond_ThroatBow_Brooch", "qty": 1, "hero": True, "curved": False, "needs_supports": False,
                 "zone": "Center Throat Collar Bow", "mount": "Dead-flat Z=0: 24mm brooch bay + Ø8mm magnet", "builder": sucrose_h02_alchemy_throat_bow_brooch},
                {"id": "H03", "slug": "Sucrose_Alchemist_4Point_Lapel_Badge", "qty": 2, "hero": True, "curved": False, "needs_supports": False,
                 "zone": "Coat Lapels & Cape Clasps", "mount": "Dead-flat Z=0: 20mm brooch bay + Ø8mm magnet", "builder": sucrose_h03_alchemist_lapel_badge},
                {"id": "P04", "slug": "Coat_Diamond_Stud", "qty": 8, "zone": "Bodice, Cuffs & Boots", "mount": "Dead-flat Z=0: flush stitch tunnel", "plate_group": "accent",
                 "builder": lambda: motif_faceted_stud_or_button(18.0, "diamond", 4.6, "stitch")},
                {"id": "P05", "slug": "Coat_Tail_Pendant_Drop", "qty": 4, "zone": "Coat Hem & Ties", "mount": "Dead-flat Z=0: jump-ring eyelet", "plate_group": "accent",
                 "builder": lambda: motif_pendant_drop(18.0, 40.0, "diamond", 4.8)},
                {"id": "P06", "slug": "Beret_Cord_Aglet", "qty": 4, "zone": "Ribbon & Cord Ties", "mount": "Prints upright (0 supports)", "plate_group": "main",
                 "builder": lambda: motif_cord_aglet(9.5, 20.0)},
            ],
        },
    ]

    for sp in specs:
        if only and sp["code"] not in only:
            continue
        run_character_build(sp, render_blender=True)
    print("\nWAVE 4C (C053-C062) COMPLETE!")


if __name__ == "__main__":
    build_wave4c()
