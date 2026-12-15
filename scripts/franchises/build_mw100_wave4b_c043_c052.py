#!/usr/bin/env python3
"""
MW_100 Phase 2 — Wave 4B Production Build (`C043`–`C052`:
Xianyun, Lauma, Mualani, Ororon, Lan Yan, Yumemizuki Mizuki, Beidou, Albedo, Baizhu, Noelle)
Bespoke orthographic `MW_100` sculpted Heroes built-in from day one, strict `0/0/0/0/1` QA,
CLI-verified Bambu Studio `.3mf`, Blender 5.2 Complete Catalog Proof + Dedicated Hero Proof!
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
    motif_cord_aglet,
    motif_faceted_stud_or_button,
    motif_hairpin_stick,
    motif_pendant_drop,
    motif_ring_or_bangle,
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
# C043 — XIANYUN (Cloud Retainer — Liyue Adeptus)
# ===========================================================================
def xianyun_h01_crane_wing_collar_yoke() -> mf.Manifold:
    """Xianyun's Curved Gold Crane-Wing Collar Yoke Arch (`01_xianyun_ref_1.jpg`, `146 mm` arc, neck-curved!)."""
    w1_in = np.array([[-6.0, -6.0], [-28.0, -2.0], [-52.0, 12.0], [-70.0, 28.0]])
    w1_out = np.array([[-6.0, 6.0], [-30.0, 12.0], [-54.0, 24.0], [-72.0, 36.0]])
    w2_in = np.array([[-12.0, -14.0], [-32.0, -10.0], [-52.0, -2.0]])
    w2_out = np.array([[-12.0, -4.0], [-32.0, 0.0], [-54.0, 6.0]])
    parts = [
        build_sculpted_ribbon_mm(w1_in, w1_out, prof_acanthus_blade(2.0, 2.0, 9.0, 0.45), n_s=92, n_u=28, z_base=-1.8, name="xy_w1L"),
        build_sculpted_ribbon_mm(mirror_x(w1_in), mirror_x(w1_out), prof_acanthus_blade(2.0, 2.0, 9.0, 0.45), n_s=92, n_u=28, z_base=-1.84, name="xy_w1R"),
        build_sculpted_ribbon_mm(w2_in, w2_out, prof_acanthus_blade(1.8, 1.8, 7.8, 0.45), n_s=68, n_u=24, z_base=-1.75, name="xy_w2L"),
        build_sculpted_ribbon_mm(mirror_x(w2_in), mirror_x(w2_out), prof_acanthus_blade(1.8, 1.8, 7.8, 0.45), n_s=68, n_u=24, z_base=-1.78, name="xy_w2R"),
        make_beveled_diamond_bezel_mm(0.0, 0.0, 15.0, 22.0, 11.8, 17.4, 8.2, 12.2, z_base=-1.6, z_skirt=3.2, z_ridge=10.6, z_groove=4.8, name="xy_cb"),
        make_faceted_diamond_gem_mm(0.0, 0.0, 7.5, 11.2, z_base=3.8, z_girdle=7.0, z_apex=12.4, name="xy_cg"),
    ]
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean(parts, mf.OpType.Add))
    return apply_mw99_dome_wrap(flat, r_horiz=78.0, r_vert=155.0, bridges=[(-38.0, 8.0, 10.4, 2.6, 10.0, "y"), (0.0, 0.0, 10.4, 2.6, 11.0, "y"), (38.0, 8.0, 10.4, 2.6, 10.0, "y")], max_edge_mm=2.0)


def xianyun_h02_winged_adeptus_glasses() -> mf.Manifold:
    """Xianyun's Iconic Curved Crimson-Gold Winged Temple Glasses Frame (`IPD = 64 mm`, `R = 80 mm` face curved!)."""
    top_L = np.array([[-74.0, 16.0], [-52.0, 18.0], [-28.0, 14.0], [-12.0, 8.0], [0.0, 6.0]])
    bot_L = np.array([[-64.0, -4.0], [-48.0, -16.0], [-26.0, -16.0], [-14.0, -6.0], [0.0, -1.5]])
    frame = build_sculpted_ribbon_mm(mirror_loop_L_to_R(bot_L), mirror_loop_L_to_R(top_L), lambda s, u, w: 3.2 + 2.4 * np.power(np.maximum(0.0, 4 * u * (1 - u)), 0.55), n_s=150, n_u=34, z_base=-1.8, name="xy_gl")
    lens_r = _ccw([[15.0, 3.0], [26.0, 10.5], [49.0, 11.5], [53.0, -3.5], [41.0, -11.5], [19.0, -8.5]])
    c_r = mf.Manifold.extrude(mf.CrossSection([lens_r]), 24.0).translate([0.0, 0.0, -4.0])
    flat = clip_flat_back_mm(frame - (c_r + c_r.mirror([1.0, 0.0, 0.0])))
    return apply_mw99_dome_wrap(flat, r_horiz=80.0, r_vert=None, bridges=[(-58.0, 6.0, 10.4, 2.6, 10.0, "x"), (58.0, 6.0, 10.4, 2.6, 10.0, "x")], max_edge_mm=1.8)


def xianyun_h03_jade_bodice_cloud_brooch() -> mf.Manifold:
    """Xianyun's Jade-Inlay Bodice Cloud-Scroll Brooch (`01_xianyun_ref_1.jpg`, `50 x 62 mm`)."""
    cL_in = np.array([[-6.0, 20.0], [-16.0, 14.0], [-18.0, 0.0], [-14.0, -18.0], [0.0, -26.0]])
    cL_out = np.array([[-8.0, 28.0], [-24.0, 18.0], [-26.0, 0.0], [-20.0, -24.0], [0.0, -32.0]])
    ring = build_sculpted_ribbon_mm(mirror_loop_L_to_R(cL_in), mirror_loop_L_to_R(cL_out), prof_concave_fluted_band(1.8, 8.2, 8.6, 5.2), n_s=140, n_u=30, z_base=-1.8, name="xy_br")
    cup = mf.Manifold.cylinder(4.6, 18.5, 18.5, circular_segments=48).translate([0.0, -1.0, -1.4])
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 10.5, 16.5, z_base=1.8, z_girdle=5.8, z_apex=11.4, name="xy_bg")
    m = clip_flat_back_mm(ring + cup + gem)
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=24.0, brooch_axis="y", magnets_xy=[(0.0, 0.0, 8.2)])


# ===========================================================================
# C044 — LAUMA (Nod-Krai — Lunar Priestess)
# ===========================================================================
def lauma_h01_concentric_lunar_disc_medallion() -> mf.Manifold:
    """Lauma's GRAND Concentric Gold Lunar-Solar Hip/Skirt Disc Medallion (`01_lauma_ref_1.jpg` exact match! `76 x 96 mm`!)."""
    # Concentric stepped gold rings + bottom pointed golden teardrop finial + proud central dome cabochon!
    r1_in, r1_out = _circle_ring(26.0, 35.0, n=108, cy=8.0)
    r2_in, r2_out = _circle_ring(14.5, 21.5, n=96, cy=8.0)
    outer_ring = build_closed_ring_ribbon_mm(r1_in, r1_out, prof_concave_fluted_band(2.0, 8.6, 9.0, 5.4), n_u=32, z_base=-1.8, name="lau_r1")
    inner_ring = build_closed_ring_ribbon_mm(r2_in, r2_out, prof_baroque_keel(2.0, 8.8, 0.50, 0.65, 0.42), n_u=26, z_base=-1.75, name="lau_r2")
    disc = mf.Manifold.cylinder(4.8, 30.0, 30.0, circular_segments=64).translate([0.0, 8.0, -1.4])
    gem = make_domed_bead_mm(0.0, 8.0, 12.0, 12.0, z_base=2.2, z_foot=6.2, z_peak=12.6, name="lau_g")
    # Pointed lunar keel drop extending below the ring (`Y = -20 .. -46 mm`)!
    sp_L = np.array([[-18.0, -14.0], [-10.0, -32.0], [-0.8, -48.0]])
    drop = build_sculpted_ribbon_mm(sp_L, mirror_x(sp_L), prof_baroque_keel(2.0, 8.4, 0.50, 0.65, 0.45), n_s=64, n_u=26, z_base=-1.8, min_tip_w_mm=1.0, name="lau_dr")
    m = clip_flat_back_mm(mf.Manifold.batch_boolean([outer_ring, inner_ring, disc, gem, drop], mf.OpType.Add))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 6.0), brooch_len=28.0, brooch_axis="x", magnets_xy=[(0.0, 6.0, 8.2)])


def lauma_h02_botanical_collar_filigree() -> mf.Manifold:
    """Lauma's Layered Botanical Gold Collar Filigree Plaque (`02_lauma_ref_2.jpg` top-left macro, `68 x 72 mm`!)."""
    # Nested triple chevron botanical V-leaves cradling a raised emerald-gold leaf core!
    oL_in = np.array([[-26.0, 26.0], [-20.0, -4.0], [0.0, -30.0]])
    oL_out = np.array([[-34.0, 30.0], [-28.0, -6.0], [0.0, -38.0]])
    outer_v = build_sculpted_ribbon_mm(mirror_loop_L_to_R(oL_in), mirror_loop_L_to_R(oL_out), prof_concave_fluted_band(2.0, 8.6, 9.0, 5.6), n_s=130, n_u=30, z_base=-1.8, name="lau_co")
    iL_in = np.array([[-14.0, 20.0], [-10.0, 0.0], [0.0, -16.0]])
    iL_out = np.array([[-21.0, 24.0], [-16.0, -2.0], [0.0, -24.0]])
    inner_v = build_sculpted_ribbon_mm(mirror_loop_L_to_R(iL_in), mirror_loop_L_to_R(iL_out), prof_baroque_keel(2.0, 9.2, 0.50, 0.65, 0.45), n_s=110, n_u=26, z_base=-1.75, name="lau_ci")
    core = make_faceted_diamond_gem_mm(0.0, 4.0, 11.5, 19.0, z_base=-1.6, z_girdle=5.8, z_apex=11.4, name="lau_cg")
    bar = mf.Manifold.cube([58.0, 4.4, 5.2], center=True).translate([0.0, 22.0, 2.6])
    m = clip_flat_back_mm(mf.Manifold.batch_boolean([outer_v, inner_v, core, bar], mf.OpType.Add))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 4.0), brooch_len=24.0, brooch_axis="x", magnets_xy=[(0.0, 4.0, 8.2)])


def lauma_h03_crescent_disc_earring() -> mf.Manifold:
    """Lauma's Pierced Gold Crescent-Disc Hoop Earrings (`02_lauma_ref_2.jpg` right inset, `36 x 46 mm`!)."""
    r_in, r_out = _circle_ring(12.5, 18.0, n=84)
    hoop = build_closed_ring_ribbon_mm(r_in, r_out, prof_baroque_keel(1.6, 6.2, 0.50, 0.65, 0.42), n_u=24, z_base=-1.6, name="lau_eh")
    # Inner bottom crescent shelf + central hanging diamond stud!
    c_L_in = np.array([[-11.0, -2.0], [-7.0, -8.5], [0.0, -10.0]])
    c_L_out = np.array([[-14.5, -2.0], [-10.0, -13.5], [0.0, -15.5]])
    cres = build_sculpted_ribbon_mm(mirror_loop_L_to_R(c_L_in), mirror_loop_L_to_R(c_L_out), prof_baroque_keel(1.6, 6.8, 0.50, 0.65, 0.42), n_s=72, n_u=22, z_base=-1.55, name="lau_ec")
    eye = mf.Manifold.cylinder(3.2, 3.8, 3.8, circular_segments=24).translate([0.0, 20.0, 0.0]) - mf.Manifold.cylinder(5.0, 1.6, 1.6, circular_segments=20).translate([0.0, 20.0, -0.6])
    return clip_flat_back_mm(hoop + cres + eye)


# ===========================================================================
# C045 — MUALANI (People of the Springs — Natlan)
# ===========================================================================
def mualani_h01_sharktooth_headband_crest() -> mf.Manifold:
    """Mualani's Curved Tribal Shark-Tooth & Surf-Wave Forehead Headband (`01_mualani_ref_1.jpg`, `138 mm` arc!)."""
    bL_in = np.array([[-68.0, -4.5], [-34.0, -6.0], [0.0, -6.5]])
    bL_out = np.array([[-68.0, 3.0], [-34.0, 2.0], [0.0, 1.5]])
    band = build_sculpted_ribbon_mm(mirror_loop_L_to_R(bL_in), mirror_loop_L_to_R(bL_out), prof_concave_fluted_band(2.0, 7.4, 7.8, 4.8), n_s=150, n_u=28, z_base=-1.8, name="mua_hb")
    parts = [band]
    # 5 bold shark-tooth tribal fangs rising along the headband!
    for tx, th, tw in [(-42.0, 18.0, 7.5), (-21.0, 25.0, 8.8), (0.0, 34.0, 11.0), (21.0, 25.0, 8.8), (42.0, 18.0, 7.5)]:
        t_L = np.array([[tx - tw, -1.0], [tx - tw * 0.55, th * 0.55], [tx, th]])
        t_R = np.array([[tx + tw, -1.0], [tx + tw * 0.55, th * 0.55], [tx, th]])
        parts.append(build_sculpted_ribbon_mm(t_L, t_R, prof_baroque_keel(2.0, 8.8 if tx == 0 else 7.6, 0.50, 0.65, 0.45), n_s=44, n_u=22, z_base=-1.6, min_tip_w_mm=1.0, name=f"mua_t_{tx:.0f}"))
    parts.append(make_domed_bead_mm(0.0, 6.0, 6.4, 6.4, z_base=2.0, z_foot=5.8, z_peak=11.0, name="mua_hg"))
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean(parts, mf.OpType.Add))
    return apply_mw99_dome_wrap(flat, r_horiz=80.0, r_vert=128.0, bridges=[(-40.0, -1.5, 10.4, 2.6, 10.0, "y"), (0.0, -1.5, 10.4, 2.6, 11.0, "y"), (40.0, -1.5, 10.4, 2.6, 10.0, "y")], max_edge_mm=1.8)


def mualani_h02_surf_sunflower_waist_clasp() -> mf.Manifold:
    """Mualani's 8-Petal Surf-Sunburst Waist Bow Clasp (`01_mualani_ref_1.jpg`, `62 mm` dia!)."""
    star = make_radial_star_mm(0.0, 0.0, 8, 31.0, 24.0, 14.0, z_base=-1.8, z_skirt=2.8, z_valley=5.6, z_apex=10.4, name="mua_st")
    gem = make_domed_bead_mm(0.0, 0.0, 10.5, 10.5, z_base=2.4, z_foot=6.2, z_peak=12.4, name="mua_sg")
    m = clip_flat_back_mm(star + gem)
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=24.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])


def mualani_h03_tribal_wave_wrist_bangle() -> mf.Manifold:
    """Mualani's Sculpted Tribal Ocean-Wave Split Wrist Bangle (prints upright with 0 supports!)."""
    arc_half = 78.0
    bL = np.array([[-arc_half, -10.5], [0.0, -10.5]])
    bT = np.array([[-arc_half, 10.5], [0.0, 10.5]])
    band = build_sculpted_ribbon_mm(mirror_loop_L_to_R(bL), mirror_loop_L_to_R(bT), prof_concave_fluted_band(2.0, 7.2, 7.2, 4.4), n_s=150, n_u=36, z_base=-1.6, uniform_u=True, name="mua_bgl")
    parts = [band]
    for cx in np.linspace(-62.0, 62.0, 9):
        parts.append(make_domed_bead_mm(float(cx), 0.0, 4.6, 4.6, z_base=2.0, z_foot=5.4, z_peak=8.8, n_ang=18, n_rad=7, name=f"mua_bb_{cx:.0f}"))
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean(parts, mf.OpType.Add))
    return apply_mw99_dome_wrap(flat, r_horiz=32.5, r_vert=None, bridges=None, max_edge_mm=2.0).rotate([90.0, 0.0, 0.0])


# ===========================================================================
# C046 — ORORON (Masters of the Night-Wind — Natlan)
# ===========================================================================
def ororon_h01_nightwind_spiral_medallion() -> mf.Manifold:
    """Ororon's EXACT Concentric Night-Wind Spiral-Eye Chest Medallion (`01_ororon_ref_1.jpg` middle-left inset, `64 mm`!)."""
    r1_in, r1_out = _circle_ring(23.5, 31.5, n=108)
    r2_in, r2_out = _circle_ring(12.5, 19.0, n=96)
    o_ring = build_closed_ring_ribbon_mm(r1_in, r1_out, prof_concave_fluted_band(2.0, 8.6, 9.0, 5.4), n_u=32, z_base=-1.8, name="oro_r1")
    i_ring = build_closed_ring_ribbon_mm(r2_in, r2_out, prof_baroque_keel(2.0, 9.2, 0.50, 0.65, 0.44), n_u=26, z_base=-1.75, name="oro_r2")
    disc = mf.Manifold.cylinder(5.0, 26.0, 26.0, circular_segments=56).translate([0.0, 0.0, -1.4])
    pupil = make_domed_bead_mm(0.0, 0.0, 9.2, 9.2, z_base=2.2, z_foot=6.2, z_peak=12.4, name="oro_pup")
    # 4 cardinal night-wind wing-fins radiating symmetrically!
    parts = [o_ring, i_ring, disc, pupil]
    for k in range(4):
        rad = math.radians(k * 90.0)
        parts.append(make_faceted_diamond_gem_mm(27.5 * math.cos(rad), 27.5 * math.sin(rad), 4.6, 8.5, z_base=2.0, z_girdle=5.8, z_apex=10.2, rot_deg=k * 90.0, name=f"oro_f_{k}"))
    m = clip_flat_back_mm(mf.Manifold.batch_boolean(parts, mf.OpType.Add))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])


def ororon_h02_batwing_shoulder_guard() -> mf.Manifold:
    """Ororon's Angular Curved Night-Bat Wing Shoulder/Sleeve Guard (`01_ororon_ref_1.jpg`, `102 x 66 mm`, curved!)."""
    wL_in = np.array([[-48.0, -16.0], [-26.0, -8.0], [-8.0, -14.0], [0.0, -24.0]])
    wL_out = np.array([[-52.0, 22.0], [-26.0, 28.0], [-10.0, 18.0], [0.0, 28.0]])
    base = build_sculpted_ribbon_mm(mirror_loop_L_to_R(wL_in), mirror_loop_L_to_R(wL_out), lambda s, u, w: 3.4 + 2.6 * np.power(np.maximum(0.0, 4 * u * (1 - u)), 0.55), n_s=140, n_u=34, z_base=-1.8, name="oro_bw")
    # Raised angular bat-wing border ridge!
    rL_in = np.array([[-46.0, 14.0], [-24.0, 20.0], [-10.0, 11.0], [0.0, 20.0]])
    rim = build_sculpted_ribbon_mm(mirror_loop_L_to_R(rL_in), mirror_loop_L_to_R(wL_out), prof_baroque_keel(3.0, 9.2, 0.50, 0.65, 0.48), n_s=140, n_u=24, z_base=1.5, name="oro_bwr")
    gem = make_faceted_diamond_gem_mm(0.0, 2.0, 8.0, 13.5, z_base=2.2, z_girdle=6.0, z_apex=11.0, name="oro_bwg")
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean([base, rim, gem], mf.OpType.Add))
    return apply_mw99_dome_wrap(flat, r_horiz=54.0, r_vert=None, bridges=[(-24.0, 2.0, 12.0, 2.8, 12.0, "y"), (24.0, 2.0, 12.0, 2.8, 12.0, "y")], max_edge_mm=1.8)


def ororon_h03_tribal_fang_earring() -> mf.Manifold:
    """Ororon's Tribal Pierced Hoop & Fang Drop Earring (`01_ororon_ref_1.jpg` top-left inset, `28 x 54 mm`)."""
    r_in, r_out = _circle_ring(8.5, 13.0, n=72, cy=10.0)
    hoop = build_closed_ring_ribbon_mm(r_in, r_out, prof_baroque_keel(1.6, 5.8, 0.50, 0.65, 0.44), n_u=22, z_base=-1.6, name="oro_eh")
    fang = make_faceted_diamond_gem_mm(0.0, -14.0, 6.2, 16.0, z_base=-1.6, z_girdle=4.8, z_apex=8.4, name="oro_ef")
    eye = mf.Manifold.cylinder(3.2, 3.6, 3.6, circular_segments=24).translate([0.0, 25.0, 0.0]) - mf.Manifold.cylinder(5.0, 1.5, 1.5, circular_segments=20).translate([0.0, 25.0, -0.6])
    return clip_flat_back_mm(hoop + fang + eye)


# ===========================================================================
# C047 — LAN YAN (Chenyu Vale — Liyue Miao Silver Artisan)
# ===========================================================================
def lanyan_h01_miao_silver_torque_collar() -> mf.Manifold:
    """Lan Yan's Curved Miao Silver Crescent Torque Collar (`01_lan_yan_ref_1.jpg` exact match! `156 mm` arc, neck-curved!)."""
    ang_L = np.linspace(math.radians(196.0), math.radians(270.0), 10)
    cL_in = np.column_stack([48.0 * np.cos(ang_L), 48.0 * np.sin(ang_L) + 64.0])
    cL_out = np.column_stack([78.0 * np.cos(ang_L), 78.0 * np.sin(ang_L) + 64.0])
    yoke = build_sculpted_ribbon_mm(mirror_loop_L_to_R(cL_in), mirror_loop_L_to_R(cL_out), prof_concave_fluted_band(2.0, 8.2, 8.6, 5.0), n_s=160, n_u=36, z_base=-1.8, name="ly_tq")
    # 7 embossed silver Miao floral bead-medallions spacing the torque + center swallow pendant!
    parts = [yoke]
    for k in range(-3, 4):
        ar = math.radians(270.0 + k * 17.0)
        parts.append(make_domed_bead_mm(63.0 * math.cos(ar), 64.0 + 63.0 * math.sin(ar), 5.6 if k == 0 else 4.2, 5.6 if k == 0 else 4.2, z_base=2.0, z_foot=5.8, z_peak=10.6 if k == 0 else 9.0, n_ang=20, n_rad=8, name=f"ly_b_{k}"))
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean(parts, mf.OpType.Add))
    return apply_mw99_dome_wrap(flat, r_horiz=74.0, r_vert=150.0, bridges=[(-40.0, 4.0, 10.4, 2.6, 10.0, "y"), (0.0, 0.0, 10.4, 2.6, 11.0, "y"), (40.0, 4.0, 10.4, 2.6, 10.0, "y")], max_edge_mm=2.0)


def lanyan_h02_miao_silver_sleeve_cuff() -> mf.Manifold:
    """Lan Yan's Curved Scalloped Miao Silver Filigree Sleeve Cuff (`02_lan_yan_ref_2.jpg`, `102 x 42 mm`)."""
    bL = np.array([[-50.0, -14.0], [-24.0, -16.0], [0.0, -18.0]])
    tL = np.array([[-50.0, 14.0], [-24.0, 18.0], [0.0, 22.0]])
    band = build_sculpted_ribbon_mm(mirror_loop_L_to_R(bL), mirror_loop_L_to_R(tL), prof_concave_fluted_band(2.0, 8.0, 8.4, 5.0), n_s=140, n_u=32, z_base=-1.8, name="ly_cuff")
    parts = [band]
    for cx in (-32.0, -16.0, 0.0, 16.0, 32.0):
        parts.append(make_faceted_diamond_gem_mm(cx, 2.0, 5.2, 9.2, z_base=2.2, z_girdle=5.8, z_apex=9.8, name=f"ly_cd_{cx:.0f}"))
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean(parts, mf.OpType.Add))
    return apply_mw99_dome_wrap(flat, r_horiz=44.0, r_vert=None, bridges=[(-24.0, 0.0, 12.0, 2.8, 12.0, "y"), (24.0, 0.0, 12.0, 2.8, 12.0, "y")], max_edge_mm=1.8)


def lanyan_h03_miao_bell_drop() -> mf.Manifold:
    """Lan Yan's Scalloped Miao Silver Hem Bell Pendant Drop (`26 x 42 mm`, jump-ring eyelet!)."""
    sL = np.array([[-0.6, 18.0], [-11.0, 4.0], [-13.0, -12.0], [-6.0, -20.0], [0.0, -22.0]])
    body = build_sculpted_ribbon_mm(sL, mirror_x(sL), prof_baroque_keel(1.8, 7.6, 0.50, 0.65, 0.42), n_s=64, n_u=24, z_base=-1.8, min_tip_w_mm=1.0, name="ly_bd")
    eye = mf.Manifold.cylinder(3.2, 3.8, 3.8, circular_segments=24).translate([0.0, 20.5, 0.0]) - mf.Manifold.cylinder(5.0, 1.6, 1.6, circular_segments=20).translate([0.0, 20.5, -0.6])
    return clip_flat_back_mm(body + eye)


# ===========================================================================
# C048 — YUMEMIZUKI MIZUKI (Inazuma — Dream-Eater Baku)
# ===========================================================================
def mizuki_h01_dream_cloud_flower_hairpin() -> mf.Manifold:
    """Mizuki's Dream-Eater Scalloped Cloud-Flower Hairpin (`01_yumemizuki_mizuki_ref_1.jpg` top-left inset, `52 mm`!)."""
    parts = []
    p_L = np.array([[-2.2, 5.0], [-8.2, 12.0], [-8.8, 19.5], [-4.0, 24.5], [0.0, 25.5]])
    p_in = np.array([[-0.8, 6.5], [-3.6, 12.5], [-3.8, 17.5], [-1.5, 19.8], [0.0, 20.4]])
    for k in range(5):
        a = k * 72.0
        parts.append(build_sculpted_ribbon_mm(_rot(mirror_loop_L_to_R(p_in), a), _rot(mirror_loop_L_to_R(p_L), a), prof_baroque_keel(2.0, 8.6, 0.50, 0.65, 0.40), n_s=64, n_u=24, z_base=-1.7 - 0.02 * k, name=f"mz_p_{k}"))
    parts.append(mf.Manifold.cylinder(5.4, 12.0, 12.0, circular_segments=44).translate([0.0, 0.0, -1.6]))
    parts.append(make_domed_bead_mm(0.0, 0.0, 8.2, 8.2, z_base=2.2, z_foot=5.8, z_peak=11.4, name="mz_g"))
    m = clip_flat_back_mm(mf.Manifold.batch_boolean(parts, mf.OpType.Add))
    return add_flat_brooch_rig_mm(m, hair_clip_xy=(0.0, 0.0))


def mizuki_h02_crescent_obi_ribbon_crest() -> mf.Manifold:
    """Mizuki's Curved Crescent-Star Back Obi Ribbon Crest (`02_yumemizuki_mizuki_ref_2.jpg`, `108 mm` arc!)."""
    cL_in = np.array([[-48.0, 12.0], [-28.0, -4.0], [-12.0, -12.0], [0.0, -14.0]])
    cL_out = np.array([[-54.0, 16.0], [-34.0, -12.0], [-14.0, -22.0], [0.0, -24.0]])
    cres = build_sculpted_ribbon_mm(mirror_loop_L_to_R(cL_in), mirror_loop_L_to_R(cL_out), prof_concave_fluted_band(2.0, 8.2, 8.6, 5.2), n_s=140, n_u=30, z_base=-1.8, name="mz_cr")
    star = make_orthogonal_4pt_star_mm(0.0, -2.0, 16.0, 22.0, 16.0, 5.8, 5.8, z_base=-1.6, z_skirt=2.8, z_valley=5.8, z_apex=11.0, name="mz_st")
    flat = clip_flat_back_mm(cres + star)
    return apply_mw99_dome_wrap(flat, r_horiz=96.0, r_vert=None, bridges=[(-32.0, -4.0, 10.4, 2.6, 10.0, "y"), (0.0, -12.0, 10.4, 2.6, 11.0, "y"), (32.0, -4.0, 10.4, 2.6, 10.0, "y")], max_edge_mm=1.8)


def mizuki_h03_ribbon_cloud_clip() -> mf.Manifold:
    """Mizuki's Twin Inazuma Cloud-Scroll Hair Ribbon Clip (`48 x 30 mm`)."""
    c1 = make_domed_bead_mm(0.0, 4.0, 12.0, 11.0, z_base=-1.6, z_foot=4.8, z_peak=9.8, name="mz_c1")
    c2 = make_domed_bead_mm(-14.0, -2.0, 9.5, 8.8, z_base=-1.6, z_foot=4.2, z_peak=8.4, name="mz_c2")
    c3 = make_domed_bead_mm(14.0, -2.0, 9.5, 8.8, z_base=-1.6, z_foot=4.2, z_peak=8.4, name="mz_c3")
    m = clip_flat_back_mm(c1 + c2 + c3)
    return add_flat_brooch_rig_mm(m, hair_clip_xy=(0.0, 0.0))


# ===========================================================================
# C049 — BEIDOU (Captain of the Crux Fleet — Liyue)
# ===========================================================================
def beidou_h01_pirate_hair_crown_comb() -> mf.Manifold:
    """Beidou's Curved Gold Pirate Hair-Crown Filigree Crest (`01_beidou_ref_1.jpg`, `122 mm` arc!)."""
    bL_in = np.array([[-58.0, -5.0], [-28.0, -6.5], [0.0, -7.0]])
    bL_out = np.array([[-58.0, 2.0], [-28.0, 1.5], [0.0, 1.0]])
    band = build_sculpted_ribbon_mm(mirror_loop_L_to_R(bL_in), mirror_loop_L_to_R(bL_out), prof_concave_fluted_band(2.0, 7.8, 8.2, 5.0), n_s=140, n_u=28, z_base=-1.8, name="bd_hb")
    # Towering dragon-crest center spire + twin swept side flames!
    sp_L = np.array([[-1.2, 40.0], [-11.0, 18.0], [-14.0, -2.0]])
    spire = build_sculpted_ribbon_mm(sp_L, mirror_x(sp_L), prof_baroque_keel(2.0, 9.4, 0.50, 0.65, 0.45), n_s=64, n_u=26, z_base=-1.6, min_tip_w_mm=1.0, name="bd_sp")
    wL_in = np.array([[-12.0, 2.0], [-30.0, 12.0], [-48.0, 18.0]])
    wL_out = np.array([[-12.0, 12.0], [-32.0, 22.0], [-52.0, 24.0]])
    wL = build_sculpted_ribbon_mm(wL_in, wL_out, prof_acanthus_blade(1.8, 1.8, 8.2, 0.45), n_s=64, n_u=24, z_base=-1.7, name="bd_wL")
    wR = build_sculpted_ribbon_mm(mirror_x(wL_in), mirror_x(wL_out), prof_acanthus_blade(1.8, 1.8, 8.2, 0.45), n_s=64, n_u=24, z_base=-1.74, name="bd_wR")
    gem = make_faceted_diamond_gem_mm(0.0, 10.0, 7.2, 11.5, z_base=2.4, z_girdle=6.2, z_apex=11.4, name="bd_hg")
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean([band, spire, wL, wR, gem], mf.OpType.Add))
    return apply_mw99_dome_wrap(flat, r_horiz=76.0, r_vert=128.0, bridges=[(-34.0, -2.0, 10.4, 2.6, 10.0, "y"), (0.0, -2.0, 10.4, 2.6, 11.0, "y"), (34.0, -2.0, 10.4, 2.6, 10.0, "y")], max_edge_mm=1.8)


def beidou_h02_dragon_eye_chest_clasp() -> mf.Manifold:
    """Beidou's Ornate Liyue Dragon-Eye Gold Collar Clasp (`02_beidou_ref_2.jpg`, `66 x 46 mm`)."""
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 32.0, 22.0, 25.5, 17.5, 17.5, 12.0, z_base=-1.8, z_skirt=3.2, z_ridge=10.2, z_groove=4.8, name="bd_cb")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 16.0, 11.0, z_base=3.6, z_girdle=6.8, z_apex=12.0, name="bd_cg")
    m = clip_flat_back_mm(bez + gem)
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])


def beidou_h03_crux_forearm_bracket() -> mf.Manifold:
    """Beidou's Curved Heavy Gold Forearm / Boot-Greave Armor Plate (`96 x 56 mm`, limb-curved!)."""
    sh_L_out = np.array([[-1.4, 28.0], [-30.0, 24.0], [-48.0, 0.0], [-30.0, -24.0], [0.0, -28.0]])
    sh_L_in = np.array([[-0.8, 20.0], [-22.0, 17.0], [-38.0, 0.0], [-22.0, -17.0], [0.0, -20.0]])
    rim = build_sculpted_ribbon_mm(mirror_loop_L_to_R(sh_L_in), mirror_loop_L_to_R(sh_L_out), prof_concave_fluted_band(2.0, 8.6, 9.0, 5.6), n_s=160, n_u=32, z_base=-1.8, name="bd_ar")
    mid = 0.55 * sh_L_in + 0.45 * sh_L_out
    base = build_sculpted_ribbon_mm(mid, mirror_x(mid), lambda s, u, w: 3.8 + 2.2 * np.power(np.maximum(0.0, 4 * u * (1 - u)), 0.6), n_s=72, n_u=30, z_base=-1.9, name="bd_ab")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 11.0, 14.0, z_base=2.2, z_girdle=6.2, z_apex=10.8, name="bd_ag")
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean([rim, base, gem], mf.OpType.Add))
    return apply_mw99_dome_wrap(flat, r_horiz=46.0, r_vert=None, bridges=[(-24.0, 0.0, 12.0, 2.8, 12.0, "y"), (24.0, 0.0, 12.0, 2.8, 12.0, "y")], max_edge_mm=1.8)


# ===========================================================================
# C050 — ALBEDO (Chief Alchemist — Knights of Favonius)
# ===========================================================================
def albedo_h01_alchemy_shoulder_pauldron() -> mf.Manifold:
    """Albedo's Curved Gold-Trimmed Alchemy-Knight Shoulder Pauldron (`01_albedo_ref_1.jpg` middle-left macro, `114 x 118 mm`!)."""
    sh_L_out = np.array([[-1.8, 58.0], [-38.0, 42.0], [-56.0, 4.0], [-46.0, -34.0], [-24.0, -52.0], [0.0, -58.0]])
    sh_L_in = np.array([[-1.0, 48.0], [-30.0, 34.0], [-46.0, 4.0], [-37.0, -28.0], [-18.0, -44.0], [0.0, -48.0]])
    rim = build_sculpted_ribbon_mm(mirror_loop_L_to_R(sh_L_in), mirror_loop_L_to_R(sh_L_out), prof_concave_fluted_band(2.2, 9.6, 10.2, 6.0), n_s=190, n_u=36, z_base=-1.8, name="alb_pr")
    mid = 0.55 * sh_L_in + 0.45 * sh_L_out
    base = build_sculpted_ribbon_mm(mid, mirror_x(mid), lambda s, u, w: 4.0 + 2.6 * np.power(np.maximum(0.0, 4 * u * (1 - u)), 0.6), n_s=90, n_u=34, z_base=-1.9, name="alb_pb")
    star = make_orthogonal_4pt_star_mm(0.0, 4.0, 20.0, 28.0, 20.0, 7.6, 7.6, z_base=2.2, z_skirt=5.4, z_valley=8.0, z_apex=12.4, name="alb_ps")
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean([rim, base, star], mf.OpType.Add))
    return apply_mw99_dome_wrap(flat, r_horiz=62.0, r_vert=125.0, bridges=[(-28.0, 14.0, 16.0, 2.8, 12.0, "y"), (28.0, 14.0, 16.0, 2.8, 12.0, "y"), (0.0, -24.0, 16.0, 2.8, 12.0, "x")], max_edge_mm=2.2)


def albedo_h02_alchemy_compass_star_badge() -> mf.Manifold:
    """Albedo's EXACT 4-Point Alchemy Compass Star-Diamond Badge (`01_albedo_ref_1.jpg` bottom-left macro, `48 mm`!)."""
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 24.0, 24.0, 24.0, 9.2, 9.2, z_base=-1.8, z_skirt=2.6, z_valley=5.6, z_apex=9.8, name="alb_st")
    r_in, r_out = _circle_ring(6.8, 11.2, n=72)
    ring = build_closed_ring_ribbon_mm(r_in, r_out, prof_baroque_keel(2.4, 9.6, 0.50, 0.65, 0.42), n_u=22, z_base=1.5, name="alb_sr")
    dot = make_domed_bead_mm(0.0, 0.0, 5.2, 5.2, z_base=2.2, z_foot=5.8, z_peak=10.8, name="alb_sd")
    m = clip_flat_back_mm(star + ring + dot)
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=20.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])


def albedo_h03_collar_diamond_clasp() -> mf.Manifold:
    """Albedo's Geometric Coat-Collar Diamond Clasp (`02_albedo_ref_2.jpg`, `38 x 54 mm`)."""
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 19.0, 27.0, 15.0, 21.5, 10.4, 15.0, z_base=-1.8, z_skirt=3.0, z_ridge=9.8, z_groove=4.6, name="alb_cb")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 9.6, 13.8, z_base=3.4, z_girdle=6.8, z_apex=11.6, name="alb_cg")
    m = clip_flat_back_mm(bez + gem)
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=24.0, brooch_axis="y", magnets_xy=[(0.0, 0.0, 8.2)])


# ===========================================================================
# C051 — BAIZHU (Bubu Pharmacy — Liyue)
# ===========================================================================
def baizhu_h01_lotus_cloud_forearm_bracer() -> mf.Manifold:
    """Baizhu's ICONIC Curved Gold Lotus-Cloud Forearm Bracer (`01_baizhu_ref_1.jpg` exact match! `94 x 126 mm`!)."""
    sh_L_out = np.array([[-1.6, 62.0], [-28.0, 42.0], [-46.0, 10.0], [-40.0, -36.0], [-34.0, -58.0], [0.0, -62.0]])
    sh_L_in = np.array([[-1.0, 52.0], [-21.0, 34.0], [-37.0, 8.0], [-32.0, -30.0], [-26.0, -50.0], [0.0, -54.0]])
    rim = build_sculpted_ribbon_mm(mirror_loop_L_to_R(sh_L_in), mirror_loop_L_to_R(sh_L_out), prof_concave_fluted_band(2.2, 9.2, 9.6, 6.0), n_s=190, n_u=36, z_base=-1.8, name="bz_br")
    mid = 0.55 * sh_L_in + 0.45 * sh_L_out
    base = build_sculpted_ribbon_mm(mid, mirror_x(mid), lambda s, u, w: 3.8 + 2.2 * np.power(np.maximum(0.0, 4 * u * (1 - u)), 0.65), n_s=90, n_u=32, z_base=-1.9, name="bz_bb")
    # Sculpted Liyue swirling cloud scroll down the center of the bracer!
    sc_L_in = np.array([[-12.0, -24.0], [-14.0, 4.0], [-6.0, 28.0], [0.0, 40.0]])
    sc_L_out = np.array([[-18.0, -26.0], [-21.0, 6.0], [-11.0, 32.0], [0.0, 46.0]])
    scroll = build_sculpted_ribbon_mm(mirror_loop_L_to_R(sc_L_in), mirror_loop_L_to_R(sc_L_out), prof_baroque_keel(3.2, 9.6, 0.50, 0.65, 0.42), n_s=130, n_u=24, z_base=1.6, name="bz_bs")
    gem = make_domed_bead_mm(0.0, 4.0, 7.6, 11.4, z_base=2.4, z_foot=6.2, z_peak=11.4, name="bz_bg")
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean([rim, base, scroll, gem], mf.OpType.Add))
    return apply_mw99_dome_wrap(flat, r_horiz=42.0, r_vert=None, bridges=[(-22.0, 20.0, 14.0, 2.8, 12.0, "y"), (22.0, 20.0, 14.0, 2.8, 12.0, "y"), (-20.0, -28.0, 14.0, 2.8, 12.0, "y"), (20.0, -28.0, 14.0, 2.8, 12.0, "y")], max_edge_mm=2.0)


def baizhu_h02_round_apothecary_glasses() -> mf.Manifold:
    """Baizhu's Curved Round Gold Apothecary Glasses Frame (`IPD = 64 mm`, `R = 82 mm` face curved!)."""
    rL_in, rL_out = _circle_ring(18.5, 22.8, n=72, cx=-32.0, cy=0.0)
    rR_in, rR_out = _circle_ring(18.5, 22.8, n=72, cx=32.0, cy=0.0)
    rimL = build_closed_ring_ribbon_mm(rL_in, rL_out, prof_baroque_keel(1.8, 5.6, 0.50, 0.65, 0.45), n_u=20, z_base=-1.6, name="bz_gL")
    rimR = build_closed_ring_ribbon_mm(rR_in, rR_out, prof_baroque_keel(1.8, 5.6, 0.50, 0.65, 0.45), n_u=20, z_base=-1.6, name="bz_gR")
    bridge = mf.Manifold.cube([26.0, 4.6, 4.8], center=True).translate([0.0, 3.0, 2.4])
    lugL = mf.Manifold.cube([12.0, 5.0, 4.8], center=True).translate([-56.0, 3.0, 2.4])
    lugR = mf.Manifold.cube([12.0, 5.0, 4.8], center=True).translate([56.0, 3.0, 2.4])
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean([rimL, rimR, bridge, lugL, lugR], mf.OpType.Add))
    return apply_mw99_dome_wrap(flat, r_horiz=82.0, r_vert=None, bridges=[(-56.0, 3.0, 9.0, 2.4, 9.0, "x"), (56.0, 3.0, 9.0, 2.4, 9.0, "x")], max_edge_mm=1.8)


def baizhu_h03_pharmacy_jade_clasp() -> mf.Manifold:
    """Baizhu's Bubu Pharmacy Jade Diamond Throat Clasp (`48 x 38 mm`)."""
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 24.0, 19.0, 19.0, 15.0, 13.0, 10.2, z_base=-1.8, z_skirt=3.0, z_ridge=9.6, z_groove=4.6, name="bz_pb")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 11.8, 9.4, z_base=3.4, z_girdle=6.4, z_apex=11.0, name="bz_pg")
    m = clip_flat_back_mm(bez + gem)
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=22.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])


# ===========================================================================
# C052 — NOELLE (Chivalric Blossom — Knights of Favonius Maid-Knight)
# ===========================================================================
def noelle_h01_iron_rose_pauldron() -> mf.Manifold:
    """Noelle's Curved Iron-Rose Maid-Knight Shoulder Pauldron (`01_noelle_ref_1.jpg` & `02_noelle_ref_2.jpg`, `114 x 118 mm`!)."""
    sh_L_out = np.array([[-1.8, 58.0], [-38.0, 40.0], [-56.0, 4.0], [-46.0, -34.0], [-22.0, -52.0], [0.0, -58.0]])
    sh_L_in = np.array([[-1.0, 48.0], [-30.0, 32.0], [-46.0, 4.0], [-37.0, -28.0], [-16.0, -44.0], [0.0, -48.0]])
    rim = build_sculpted_ribbon_mm(mirror_loop_L_to_R(sh_L_in), mirror_loop_L_to_R(sh_L_out), prof_concave_fluted_band(2.2, 9.6, 10.2, 6.0), n_s=190, n_u=36, z_base=-1.8, name="noe_pr")
    mid = 0.55 * sh_L_in + 0.45 * sh_L_out
    base = build_sculpted_ribbon_mm(mid, mirror_x(mid), lambda s, u, w: 4.0 + 2.6 * np.power(np.maximum(0.0, 4 * u * (1 - u)), 0.6), n_s=90, n_u=34, z_base=-1.9, name="noe_pb")
    # Sculpted geometric knight-rose boss centerpiece!
    parts = [rim, base]
    for k in range(6):
        rad = math.radians(k * 60.0)
        parts.append(make_domed_bead_mm(13.0 * math.cos(rad), 4.0 + 13.0 * math.sin(rad), 6.2, 6.2, z_base=2.6, z_foot=6.2, z_peak=11.0, n_ang=18, n_rad=7, name=f"noe_rp_{k}"))
    parts.append(make_domed_bead_mm(0.0, 4.0, 8.0, 8.0, z_base=3.0, z_foot=7.0, z_peak=12.6, name="noe_rc"))
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean(parts, mf.OpType.Add))
    return apply_mw99_dome_wrap(flat, r_horiz=60.0, r_vert=122.0, bridges=[(-26.0, 14.0, 16.0, 2.8, 12.0, "y"), (26.0, 14.0, 16.0, 2.8, 12.0, "y"), (0.0, -24.0, 16.0, 2.8, 12.0, "x")], max_edge_mm=2.2)


def noelle_h02_steel_rose_brooch() -> mf.Manifold:
    """Noelle's Layered Steel-Rose Hairpin & Throat Brooch (`02_noelle_ref_2.jpg`, `52 mm` dia!)."""
    parts = []
    # Outer 6-petal rosette + inner rotated 6-petal tier + domed rosebud center!
    for tier, r_d, zp, off in [(0, 18.0, 8.8, 0.0), (1, 10.5, 10.6, 30.0)]:
        for k in range(6):
            rad = math.radians(k * 60.0 + off)
            parts.append(make_domed_bead_mm(r_d * math.cos(rad), r_d * math.sin(rad), 8.2 if tier == 0 else 6.0, 8.2 if tier == 0 else 6.0, z_base=-1.6, z_foot=4.8, z_peak=zp, n_ang=20, n_rad=8, name=f"noe_r{tier}_{k}"))
    parts.append(mf.Manifold.cylinder(4.8, 19.0, 19.0, circular_segments=48).translate([0.0, 0.0, -1.4]))
    parts.append(make_domed_bead_mm(0.0, 0.0, 6.4, 6.4, z_base=2.0, z_foot=6.4, z_peak=12.2, name="noe_bud"))
    m = clip_flat_back_mm(mf.Manifold.batch_boolean(parts, mf.OpType.Add))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=24.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])


def noelle_h03_knight_knee_guard() -> mf.Manifold:
    """Noelle's Curved Articulated Maid-Knight Knee-Guard Shield (`01_noelle_ref_1.jpg`, `78 x 96 mm`)."""
    sh_L_out = np.array([[-1.4, 48.0], [-26.0, 28.0], [-39.0, 0.0], [-28.0, -30.0], [0.0, -48.0]])
    sh_L_in = np.array([[-0.8, 40.0], [-20.0, 22.0], [-31.0, 0.0], [-21.0, -24.0], [0.0, -40.0]])
    rim = build_sculpted_ribbon_mm(mirror_loop_L_to_R(sh_L_in), mirror_loop_L_to_R(sh_L_out), prof_concave_fluted_band(2.0, 8.8, 9.2, 5.6), n_s=160, n_u=32, z_base=-1.8, name="noe_kr")
    mid = 0.55 * sh_L_in + 0.45 * sh_L_out
    base = build_sculpted_ribbon_mm(mid, mirror_x(mid), lambda s, u, w: 3.8 + 2.4 * np.power(np.maximum(0.0, 4 * u * (1 - u)), 0.6), n_s=80, n_u=30, z_base=-1.9, name="noe_kb")
    spine = make_faceted_diamond_gem_mm(0.0, 0.0, 9.0, 30.0, z_base=2.2, z_girdle=6.4, z_apex=11.0, name="noe_ks")
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean([rim, base, spine], mf.OpType.Add))
    return apply_mw99_dome_wrap(flat, r_horiz=46.0, r_vert=None, bridges=[(-18.0, 6.0, 14.0, 2.8, 12.0, "y"), (18.0, 6.0, 14.0, 2.8, 12.0, "y")], max_edge_mm=1.8)


def build_wave4b():
    only = set(sys.argv[1:])
    specs = [
        {
            "code": "C043", "slug": "Xianyun", "name": "Xianyun (Cloud Retainer - Liyue Adeptus)",
            "palette": ["#DCB654", "#1F8A78"],
            "plate_groups": [("main", "Hero Crane Yoke, Winged Glasses & Jade Brooch", "#DCB654", 1), ("accent", "Hairpins, Studs & Aglets", "#1F8A78", 2)],
            "parts": [
                {"id": "H01", "slug": "Xianyun_CraneWing_Collar_Yoke_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True,
                 "zone": "Front Neck / Collarbone", "mount": "MW_100 Neck-Curved (R=78/155mm) + 3 diamond-roof bridges + 6 eyelets", "builder": xianyun_h01_crane_wing_collar_yoke},
                {"id": "H02", "slug": "Xianyun_Winged_Adeptus_Glasses_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True,
                 "zone": "Face / Temple (IPD 64mm)", "mount": "MW_100 Face-Curved (R=80mm) + twin temple arm bridges", "builder": xianyun_h02_winged_adeptus_glasses},
                {"id": "H03", "slug": "Xianyun_Jade_Bodice_Cloud_Brooch", "qty": 1, "hero": True, "curved": False, "needs_supports": False,
                 "zone": "Center Bodice Cutout", "mount": "Dead-flat Z=0: 24mm brooch bay + Ø8mm magnet", "builder": xianyun_h03_jade_bodice_cloud_brooch},
                {"id": "P04", "slug": "Adeptus_Cloud_Hairpin_Stick", "qty": 2, "zone": "Hair Bun", "mount": "Dead-flat Z=0 (0 supports) + tassel eyelet", "plate_group": "main",
                 "builder": lambda: motif_hairpin_stick(148.0, "cloud", 24.0)},
                {"id": "P05", "slug": "Bodice_Jade_Diamond_Stud", "qty": 6, "zone": "Bodice & Tails", "mount": "Dead-flat Z=0: flush stitch tunnel", "plate_group": "accent",
                 "builder": lambda: motif_faceted_stud_or_button(20.0, "diamond", 4.6, "stitch")},
                {"id": "P06", "slug": "Tassel_Cord_Aglet", "qty": 4, "zone": "Tail & Hair Tassels", "mount": "Prints upright (0 supports)", "plate_group": "main",
                 "builder": lambda: motif_cord_aglet(10.0, 22.0)},
            ],
        },
        {
            "code": "C044", "slug": "Lauma", "name": "Lauma (Lunar Priestess - Nod-Krai)",
            "palette": ["#DCB658", "#2B6A88"],
            "plate_groups": [("main", "Hero Lunar Disc, Collar Filigree & Hoop Earrings", "#DCB658", 1), ("accent", "Bangles, Studs & Drops", "#2B6A88", 2)],
            "parts": [
                {"id": "H01", "slug": "Lauma_Concentric_LunarSolar_Disc_Medallion", "qty": 1, "hero": True, "curved": False, "needs_supports": False,
                 "zone": "Front Skirt Sash Centerpiece", "mount": "Dead-flat Z=0: 28mm brooch bay + Ø8mm magnet", "builder": lauma_h01_concentric_lunar_disc_medallion},
                {"id": "H02", "slug": "Lauma_Botanical_Gold_Collar_Filigree", "qty": 1, "hero": True, "curved": False, "needs_supports": False,
                 "zone": "Upper Chest Collar Emblem", "mount": "Dead-flat Z=0: 24mm brooch bay + Ø8mm magnet", "builder": lauma_h02_botanical_collar_filigree},
                {"id": "H03", "slug": "Lauma_Pierced_CrescentDisc_Hoop_Earring", "qty": 2, "hero": True, "curved": False, "needs_supports": False,
                 "zone": "Left & Right Ears", "mount": "Dead-flat Z=0 (0 supports): top ear-hook bore", "builder": lauma_h03_crescent_disc_earring},
                {"id": "P04", "slug": "Split_Gold_Arm_Bangle", "qty": 2, "curved": True, "zone": "Wrists / Forearms", "mount": "Ergonomic open split bangle (upright, 0 supports!)", "plate_group": "main",
                 "builder": lambda: motif_ring_or_bangle(62.0, 11.0, 2.8, 18.0, False)},
                {"id": "P05", "slug": "Lunar_Diamond_Dress_Stud", "qty": 8, "zone": "Bodice & Hem Trim", "mount": "Dead-flat Z=0: flush stitch tunnel", "plate_group": "accent",
                 "builder": lambda: motif_faceted_stud_or_button(20.0, "diamond", 4.8, "stitch")},
                {"id": "P06", "slug": "Skirt_Tassel_Pendant_Drop", "qty": 4, "zone": "Hip & Hem Drapes", "mount": "Dead-flat Z=0: jump-ring eyelet", "plate_group": "accent",
                 "builder": lambda: motif_pendant_drop(20.0, 44.0, "spear", 5.0)},
            ],
            "flagged": [
                {"name": "Branching Lunar Deer Antlers", "print_qty": 2, "ref_file": "01_lauma_ref_1.jpg",
                 "reason": "Organic asymmetrical multi-tine branching deer antlers require organic freeform sculpting rather than parametric garment CAD."}
            ],
        },
        {
            "code": "C045", "slug": "Mualani", "name": "Mualani (People of the Springs - Natlan)",
            "palette": ["#E2B852", "#2898C8"],
            "plate_groups": [("main", "Hero Shark-Tooth Headband, Sun Clasp & Wave Bangles", "#E2B852", 1), ("accent", "Tribal Studs & Drops", "#2898C8", 2)],
            "parts": [
                {"id": "H01", "slug": "Mualani_SharkTooth_Tribal_Headband_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True,
                 "zone": "Crown / Forehead Headband", "mount": "MW_100 Head-Curved (R=80/128mm) + 3 diamond-roof bridges + 6 eyelets", "builder": mualani_h01_sharktooth_headband_crest},
                {"id": "H02", "slug": "Mualani_Surf_Sunburst_Waist_Clasp", "qty": 1, "hero": True, "curved": False, "needs_supports": False,
                 "zone": "Front Waist Sash Bow", "mount": "Dead-flat Z=0: 24mm brooch bay + Ø8mm magnet", "builder": mualani_h02_surf_sunflower_waist_clasp},
                {"id": "H03", "slug": "Mualani_OceanWave_Split_Wrist_Bangle", "qty": 2, "hero": True, "curved": True, "needs_supports": False,
                 "zone": "Wrists / Ankles", "mount": "Ergonomic Ø65mm beaded open cuff — prints upright with 0 supports!", "builder": mualani_h03_tribal_wave_wrist_bangle},
                {"id": "P04", "slug": "Tribal_Shell_Round_Stud", "qty": 8, "zone": "Shorts, Straps & Sandals", "mount": "Dead-flat Z=0: flush stitch tunnel", "plate_group": "accent",
                 "builder": lambda: motif_faceted_stud_or_button(20.0, "round", 4.6, "stitch")},
                {"id": "P05", "slug": "Surf_Feather_Pendant_Drop", "qty": 4, "zone": "Hair & Hip Ties", "mount": "Dead-flat Z=0: jump-ring eyelet", "plate_group": "accent",
                 "builder": lambda: motif_pendant_drop(20.0, 42.0, "spear", 4.8)},
                {"id": "P06", "slug": "Cord_Aglet_Tip", "qty": 4, "zone": "Drawstrings", "mount": "Prints upright (0 supports)", "plate_group": "main",
                 "builder": lambda: motif_cord_aglet(10.0, 22.0)},
            ],
        },
        {
            "code": "C046", "slug": "Ororon", "name": "Ororon (Masters of the Night-Wind - Natlan)",
            "palette": ["#B8C4D8", "#2B3C68"],
            "plate_groups": [("main", "Hero Spiral Medallion, Bat-Wing Guards & Fang Earrings", "#B8C4D8", 1), ("accent", "Belt Buckles & Studs", "#2B3C68", 2)],
            "parts": [
                {"id": "H01", "slug": "Ororon_NightWind_SpiralEye_Medallion", "qty": 1, "hero": True, "curved": False, "needs_supports": False,
                 "zone": "Front Chest Scarf Emblem", "mount": "Dead-flat Z=0: 28mm brooch bay + Ø8mm magnet", "builder": ororon_h01_nightwind_spiral_medallion},
                {"id": "H02", "slug": "Ororon_Angular_BatWing_Shoulder_Guard_Curved", "qty": 2, "hero": True, "curved": True, "needs_supports": True,
                 "zone": "Shoulders / Hood Cape Clips", "mount": "MW_100 Shoulder-Curved (R=54mm) + twin 12mm strap bridges", "builder": ororon_h02_batwing_shoulder_guard},
                {"id": "H03", "slug": "Ororon_Tribal_Fang_Hoop_Earring", "qty": 2, "hero": True, "curved": False, "needs_supports": False,
                 "zone": "Left & Right Ears", "mount": "Dead-flat Z=0 (0 supports): top ear-hook eyelet", "builder": ororon_h03_tribal_fang_earring},
                {"id": "P04", "slug": "Cargo_Belt_Hex_Buckle", "qty": 2, "zone": "Waist & Leg Straps", "mount": "Dead-flat Z=0: open hex frame", "plate_group": "accent",
                 "builder": lambda: motif_belt_buckle_frame(50.0, 34.0, "hex", 5.2)},
                {"id": "P05", "slug": "NightWind_Triangle_Stud", "qty": 10, "zone": "Cape, Pants & Boots", "mount": "Dead-flat Z=0: flush stitch tunnel", "plate_group": "accent",
                 "builder": lambda: motif_faceted_stud_or_button(20.0, "triangle", 4.8, "stitch")},
                {"id": "P06", "slug": "Hood_Cord_Aglet", "qty": 4, "zone": "Hood & Sash Ties", "mount": "Prints upright (0 supports)", "plate_group": "main",
                 "builder": lambda: motif_cord_aglet(10.0, 22.0)},
            ],
        },
        {
            "code": "C047", "slug": "Lan_Yan", "name": "Lan Yan (Chenyu Vale - Liyue Miao Silver)",
            "palette": ["#D2D8E0", "#268C9A"],
            "plate_groups": [("main", "Hero Miao Silver Torque, Sleeve Cuffs & Bell Drops", "#D2D8E0", 1), ("accent", "Rosettes, Studs & Hairpins", "#268C9A", 2)],
            "parts": [
                {"id": "H01", "slug": "LanYan_MiaoSilver_Crescent_Torque_Collar_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True,
                 "zone": "Front Neck / Collarbone Torque", "mount": "MW_100 Neck-Curved (R=74/150mm) + 3 diamond-roof bridges + 6 eyelets", "builder": lanyan_h01_miao_silver_torque_collar},
                {"id": "H02", "slug": "LanYan_MiaoSilver_Filigree_Sleeve_Cuff_Curved", "qty": 2, "hero": True, "curved": True, "needs_supports": True,
                 "zone": "Forearms / Sleeve Cuffs", "mount": "MW_100 Forearm-Curved (R=44mm) + twin 12mm strap bridges", "builder": lanyan_h02_miao_silver_sleeve_cuff},
                {"id": "H03", "slug": "LanYan_MiaoSilver_Hem_Bell_Drop", "qty": 6, "hero": True, "curved": False, "needs_supports": False,
                 "zone": "Apron & Sash Lower Hem", "mount": "Dead-flat Z=0 (0 supports): reinforced jump-ring eyelet", "builder": lanyan_h03_miao_bell_drop},
                {"id": "P04", "slug": "Miao_Silver_Flower_Rosette", "qty": 4, "zone": "Headpiece & Shoulders", "mount": "Dead-flat Z=0: magnet + stitch tunnels", "plate_group": "accent",
                 "builder": lambda: motif_rosette_flower_clasp(30.0, 5, 5.2, "magnet_stitch")},
                {"id": "P05", "slug": "Miao_Silver_Hairpin_Stick", "qty": 2, "zone": "Hair Bun", "mount": "Dead-flat Z=0 (0 supports)", "plate_group": "main",
                 "builder": lambda: motif_hairpin_stick(140.0, "rosette", 24.0)},
                {"id": "P06", "slug": "Diamond_Lattice_Hem_Stud", "qty": 8, "zone": "Skirt & Sleeve Trim", "mount": "Dead-flat Z=0: flush stitch tunnel", "plate_group": "accent",
                 "builder": lambda: motif_faceted_stud_or_button(18.0, "diamond", 4.6, "stitch")},
            ],
        },
        {
            "code": "C048", "slug": "Yumemizuki_Mizuki", "name": "Yumemizuki Mizuki (Dream-Eater Baku - Inazuma)",
            "palette": ["#E4C272", "#9A6AC8"],
            "plate_groups": [("main", "Hero Cloud Hairpin, Crescent Obi Crest & Cloud Clips", "#E4C272", 1), ("accent", "Rosettes, Drops & Aglets", "#9A6AC8", 2)],
            "parts": [
                {"id": "H01", "slug": "Mizuki_DreamEater_CloudFlower_Hairpin", "qty": 1, "hero": True, "curved": False, "needs_supports": False,
                 "zone": "Side Hair / Bangs", "mount": "Dead-flat Z=0 (0 supports): recessed MW_66 hair-clip tunnel", "builder": mizuki_h01_dream_cloud_flower_hairpin},
                {"id": "H02", "slug": "Mizuki_CrescentStar_BackObi_Crest_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True,
                 "zone": "Back Obi Bow Center", "mount": "MW_100 Waist-Curved (R=96mm) + 3 diamond-roof bridges + 6 eyelets", "builder": mizuki_h02_crescent_obi_ribbon_crest},
                {"id": "H03", "slug": "Mizuki_TwinCloud_Scroll_Hair_Clip", "qty": 2, "hero": True, "curved": False, "needs_supports": False,
                 "zone": "Twin Hair Buns / Ribbon Ties", "mount": "Dead-flat Z=0: recessed MW_66 hair-clip tunnel", "builder": mizuki_h03_ribbon_cloud_clip},
                {"id": "P04", "slug": "Sakura_Obi_Rosette_Clasp", "qty": 2, "zone": "Front Apron & Sleeve Ties", "mount": "Dead-flat Z=0: magnet + stitch tunnels", "plate_group": "accent",
                 "builder": lambda: motif_rosette_flower_clasp(32.0, 5, 5.2, "magnet_stitch")},
                {"id": "P05", "slug": "Dream_Pendant_Drop", "qty": 4, "zone": "Obi & Sleeve Tassels", "mount": "Dead-flat Z=0: jump-ring eyelet", "plate_group": "accent",
                 "builder": lambda: motif_pendant_drop(18.0, 40.0, "fan", 4.8)},
                {"id": "P06", "slug": "Obi_Cord_Aglet", "qty": 4, "zone": "Obi Ties", "mount": "Prints upright (0 supports)", "plate_group": "main",
                 "builder": lambda: motif_cord_aglet(10.0, 22.0)},
            ],
        },
        {
            "code": "C049", "slug": "Beidou", "name": "Beidou (Captain of the Crux Fleet - Liyue)",
            "palette": ["#DCB24A", "#9E2632"],
            "plate_groups": [("main", "Hero Pirate Crown, Dragon Clasp & Forearm Armor", "#DCB24A", 1), ("accent", "Hairpins, Buckles & Studs", "#9E2632", 2)],
            "parts": [
                {"id": "H01", "slug": "Beidou_Crux_Pirate_HairCrown_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True,
                 "zone": "Crown / Hair Bun Crest", "mount": "MW_100 Head-Curved (R=76/128mm) + 3 diamond-roof bridges + 6 eyelets", "builder": beidou_h01_pirate_hair_crown_comb},
                {"id": "H02", "slug": "Beidou_DragonEye_Collar_Clasp", "qty": 1, "hero": True, "curved": False, "needs_supports": False,
                 "zone": "Center Chest Collar Frog", "mount": "Dead-flat Z=0: 28mm brooch bay + Ø8mm magnet", "builder": beidou_h02_dragon_eye_chest_clasp},
                {"id": "H03", "slug": "Beidou_Crux_Forearm_Armor_Plate_Curved", "qty": 2, "hero": True, "curved": True, "needs_supports": True,
                 "zone": "Forearms / Boot Shins", "mount": "MW_100 Limb-Curved (R=46mm) + twin 12mm strap bridges", "builder": beidou_h03_crux_forearm_bracket},
                {"id": "P04", "slug": "Liyue_Hairpin_Stick", "qty": 2, "zone": "Hair Bun", "mount": "Dead-flat Z=0 (0 supports)", "plate_group": "main",
                 "builder": lambda: motif_hairpin_stick(148.0, "cloud", 26.0)},
                {"id": "P05", "slug": "Corset_Belt_Buckle", "qty": 2, "zone": "Waist Belt & Straps", "mount": "Dead-flat Z=0: open frame", "plate_group": "accent",
                 "builder": lambda: motif_belt_buckle_frame(50.0, 36.0, "rect", 5.4)},
                {"id": "P06", "slug": "Qipao_Gold_Boss_Stud", "qty": 8, "zone": "Bodice & Skirt Slit", "mount": "Dead-flat Z=0: flush stitch tunnel", "plate_group": "accent",
                 "builder": lambda: motif_faceted_stud_or_button(20.0, "round", 4.8, "stitch")},
            ],
        },
        {
            "code": "C050", "slug": "Albedo", "name": "Albedo (Chief Alchemist - Knights of Favonius)",
            "palette": ["#DCB654", "#283A64"],
            "plate_groups": [("main", "Hero Alchemy Pauldrons, 4-Pt Star Badges & Collar Clasp", "#DCB654", 1), ("accent", "Buckles, Studs & Aglets", "#283A64", 2)],
            "parts": [
                {"id": "H01", "slug": "Albedo_AlchemyKnight_Shoulder_Pauldron_Curved", "qty": 2, "hero": True, "curved": True, "needs_supports": True,
                 "zone": "Left & Right Shoulders", "mount": "MW_100 2-Axis Shoulder-Curved (R=62/125mm) + 3-point 16mm strap bridges", "builder": albedo_h01_alchemy_shoulder_pauldron},
                {"id": "H02", "slug": "Albedo_4Point_Alchemy_Compass_Star_Badge", "qty": 4, "hero": True, "curved": False, "needs_supports": False,
                 "zone": "Coat Front, Belt & Boots", "mount": "Dead-flat Z=0: 20mm brooch bay + Ø8mm magnet", "builder": albedo_h02_alchemy_compass_star_badge},
                {"id": "H03", "slug": "Albedo_CoatCollar_Diamond_Clasp", "qty": 1, "hero": True, "curved": False, "needs_supports": False,
                 "zone": "Upper Throat Collar", "mount": "Dead-flat Z=0: 24mm brooch bay + Ø8mm magnet", "builder": albedo_h03_collar_diamond_clasp},
                {"id": "P04", "slug": "Harness_Belt_Buckle", "qty": 2, "zone": "Chest & Waist Straps", "mount": "Dead-flat Z=0: open rect frame", "plate_group": "accent",
                 "builder": lambda: motif_belt_buckle_frame(48.0, 34.0, "rect", 5.2)},
                {"id": "P05", "slug": "Coat_Diamond_Stud", "qty": 8, "zone": "Coat Lapels & Cuffs", "mount": "Dead-flat Z=0: flush stitch tunnel", "plate_group": "accent",
                 "builder": lambda: motif_faceted_stud_or_button(18.0, "diamond", 4.6, "stitch")},
                {"id": "P06", "slug": "Coat_Cord_Aglet", "qty": 4, "zone": "Coat & Collar Ties", "mount": "Prints upright (0 supports)", "plate_group": "main",
                 "builder": lambda: motif_cord_aglet(10.0, 22.0)},
            ],
        },
        {
            "code": "C051", "slug": "Baizhu", "name": "Baizhu (Bubu Pharmacy - Liyue)",
            "palette": ["#DCB654", "#289C84"],
            "plate_groups": [("main", "Hero Lotus Bracers, Round Glasses & Jade Clasp", "#DCB654", 1), ("accent", "Hairpins, Studs & Aglets", "#289C84", 2)],
            "parts": [
                {"id": "H01", "slug": "Baizhu_LotusCloud_Forearm_Bracer_Curved", "qty": 2, "hero": True, "curved": True, "needs_supports": True,
                 "zone": "Left & Right Forearms", "mount": "MW_100 Forearm-Curved (R=42mm) + 4 hidden 14mm strap bridges", "builder": baizhu_h01_lotus_cloud_forearm_bracer},
                {"id": "H02", "slug": "Baizhu_Round_Apothecary_Glasses_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True,
                 "zone": "Face / Nose Bridge (IPD 64mm)", "mount": "MW_100 Face-Curved (R=82mm) + twin temple arm bridges", "builder": baizhu_h02_round_apothecary_glasses},
                {"id": "H03", "slug": "Baizhu_BubuPharmacy_Jade_Throat_Clasp", "qty": 1, "hero": True, "curved": False, "needs_supports": False,
                 "zone": "Center Chest Collar", "mount": "Dead-flat Z=0: 22mm brooch bay + Ø8mm magnet", "builder": baizhu_h03_pharmacy_jade_clasp},
                {"id": "P04", "slug": "Pharmacy_Cloud_Hairpin", "qty": 2, "zone": "Braid / Hair Tie", "mount": "Dead-flat Z=0 (0 supports)", "plate_group": "main",
                 "builder": lambda: motif_hairpin_stick(142.0, "cloud", 22.0)},
                {"id": "P05", "slug": "Coat_Jade_Diamond_Stud", "qty": 6, "zone": "Vest & Pants Trim", "mount": "Dead-flat Z=0: flush stitch tunnel", "plate_group": "accent",
                 "builder": lambda: motif_faceted_stud_or_button(20.0, "diamond", 4.6, "stitch")},
                {"id": "P06", "slug": "Sash_Cord_Aglet", "qty": 4, "zone": "Waist & Coat Cords", "mount": "Prints upright (0 supports)", "plate_group": "main",
                 "builder": lambda: motif_cord_aglet(10.0, 22.0)},
            ],
            "flagged": [
                {"name": "Changsheng White Serpent Companion", "print_qty": 1, "ref_file": "01_baizhu_ref_1.jpg",
                 "reason": "Full organic coiled shoulder snake creature prop is a plush/sculpted creature rather than garment hardware."}
            ],
        },
        {
            "code": "C052", "slug": "Noelle", "name": "Noelle (Chivalric Blossom - Knights of Favonius)",
            "palette": ["#D0D4DC", "#A82436"],
            "plate_groups": [("main", "Hero Iron-Rose Pauldrons, Knee Guards & Rose Brooches", "#D0D4DC", 1), ("accent", "Buckles, Studs & Drops", "#A82436", 2)],
            "parts": [
                {"id": "H01", "slug": "Noelle_IronRose_Knight_Pauldron_Curved", "qty": 2, "hero": True, "curved": True, "needs_supports": True,
                 "zone": "Left & Right Shoulders", "mount": "MW_100 2-Axis Shoulder-Curved (R=60/122mm) + 3-point 16mm strap bridges", "builder": noelle_h01_iron_rose_pauldron},
                {"id": "H02", "slug": "Noelle_SteelRose_Hair_And_Throat_Brooch", "qty": 2, "hero": True, "curved": False, "needs_supports": False,
                 "zone": "Maid Headband & Back Bow / Throat", "mount": "Dead-flat Z=0: 24mm brooch bay + Ø8mm magnet", "builder": noelle_h02_steel_rose_brooch},
                {"id": "H03", "slug": "Noelle_MaidKnight_KneeGuard_Shield_Curved", "qty": 2, "hero": True, "curved": True, "needs_supports": True,
                 "zone": "Left & Right Knees / Greaves", "mount": "MW_100 Limb-Curved (R=46mm) + twin 14mm strap bridges", "builder": noelle_h03_knight_knee_guard},
                {"id": "P04", "slug": "Armor_Belt_Buckle", "qty": 2, "zone": "Waist & Armor Straps", "mount": "Dead-flat Z=0: open frame", "plate_group": "accent",
                 "builder": lambda: motif_belt_buckle_frame(48.0, 34.0, "rect", 5.2)},
                {"id": "P05", "slug": "Skirt_Armor_Diamond_Stud", "qty": 8, "zone": "Apron & Skirt Panels", "mount": "Dead-flat Z=0: flush stitch tunnel", "plate_group": "accent",
                 "builder": lambda: motif_faceted_stud_or_button(20.0, "diamond", 4.8, "stitch")},
                {"id": "P06", "slug": "Ribbon_Pendant_Drop", "qty": 4, "zone": "Back Bow Tails", "mount": "Dead-flat Z=0: jump-ring eyelet", "plate_group": "main",
                 "builder": lambda: motif_pendant_drop(18.0, 40.0, "spear", 4.8)},
            ],
        },
    ]

    for sp in specs:
        if only and sp["code"] not in only:
            continue
        run_character_build(sp, render_blender=True)
    print("\nWAVE 4B (C043-C052) COMPLETE!")


if __name__ == "__main__":
    build_wave4b()
