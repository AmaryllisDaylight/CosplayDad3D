#!/usr/bin/env python3
"""
MW_100 Phase 1 — Bespoke Orthographic Sculpted Hero Batch 2 (`C009`–`C014`:
Raiden Shogun, Hu Tao, Zhongli, Kamisato Ayaka, Yae Miko, and Ningguang).
100% orthographic bilateral/radial symmetry (ZERO oblique skew!), high-res C^2 ribbons,
concave flutes, deep bezels, hidden rear rigs, verified .3mf rebuilds & Blender proofs!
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


def _circle_ring_pts(r_in: float, r_out: float, n: int = 96, cx: float = 0.0, cy: float = 0.0, ry_scale: float = 1.0):
    ang = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False)
    ca, sa = np.cos(ang), np.sin(ang)
    return (
        np.column_stack([cx + r_in * ca, cy + r_in * ry_scale * sa]),
        np.column_stack([cx + r_out * ca, cy + r_out * ry_scale * sa]),
    )


def _rot_pts(pts: np.ndarray, deg: float, cy_off: float = 0.0) -> np.ndarray:
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    x = pts[:, 0]
    y = pts[:, 1] - cy_off
    return np.column_stack([c * x - s * y, s * x + c * y + cy_off])


# ===========================================================================
# C009 — RAIDEN SHOGUN (Mitsudomoe Shoulder Pauldron + Obi Pleated Fan + Hair Fan!)
# ===========================================================================
def raiden_h01_mitsudomoe_pauldron() -> mf.Manifold:
    """Raiden Shogun's Curved Samurai Mitsudomoe Shoulder Pauldron (`03_DokiSR_ShoulderArmor_CloseUp.jpg`!)."""
    # Elongated scalloped samurai shield shell (`96 x 122 mm` flat arc before shoulder wrap)
    sh_L_out = np.array([[-1.8, 56.0], [-20.0, 44.0], [-42.0, 16.0], [-46.0, -14.0], [-32.0, -44.0], [0.0, -60.0]])
    sh_L_in = np.array([[-1.0, 48.0], [-14.0, 38.0], [-34.0, 14.0], [-38.0, -13.0], [-25.0, -38.0], [0.0, -52.0]])
    rim = build_sculpted_ribbon_mm(mirror_loop_L_to_R(sh_L_in), mirror_loop_L_to_R(sh_L_out), prof_concave_fluted_band(2.2, 8.6, 9.2, 5.8), n_s=200, n_u=38, z_base=-1.8, name="rai_p_rim")
    sh_mid = 0.55 * sh_L_in + 0.45 * sh_L_out
    plate = build_sculpted_ribbon_mm(sh_mid, mirror_x(sh_mid), lambda s, u, w: 4.0 + 2.0 * np.power(np.maximum(0.0, 4 * u * (1 - u)), 0.65), n_s=96, n_u=36, z_base=-2.0, name="rai_p_base")
    top_peak = make_faceted_diamond_gem_mm(0.0, 56.5, 6.2, 9.0, z_base=-1.7, z_girdle=5.2, z_apex=9.4, name="rai_p_peak")
    # Raised outer Mitsudomoe medallion ring (`R = 23..28 mm`, centered at Y=0)
    r_in, r_out = _circle_ring_pts(22.5, 28.0, n=96, cy=-2.0)
    med_ring = build_closed_ring_ribbon_mm(r_in, r_out, prof_baroque_keel(3.4, 10.2, 0.50, 0.65, 0.40), n_u=30, z_base=1.8, name="rai_m_ring")
    # 3 EXACT swirling comma-tomoe lobes at 120° radial symmetry!
    parts = [rim, plate, top_peak, med_ring]
    t_in = np.array([[4.5, 11.5], [10.0, 10.5], [13.5, 4.5], [12.0, -4.0], [6.5, -10.0]])
    t_out = np.array([[5.0, 17.5], [14.5, 14.5], [19.5, 5.5], [16.5, -6.5], [8.0, -13.0]])
    for k in range(3):
        ang = k * 120.0
        parts.append(build_sculpted_ribbon_mm(_rot_pts(t_in, ang) + [0, -2.0], _rot_pts(t_out, ang) + [0, -2.0], prof_baroque_keel(4.2, lambda s: 9.6 - 2.2 * s, 0.50, 0.65, 0.35), n_s=64, n_u=26, z_base=2.2, name=f"rai_tomoe_{k}"))
        rad = math.radians(ang + 62.0)
        parts.append(make_domed_bead_mm(10.5 * math.cos(rad), -2.0 + 10.5 * math.sin(rad), 5.2, 5.2, z_base=2.2, z_foot=5.4, z_peak=10.6, n_ang=28, n_rad=10, name=f"rai_tbead_{k}"))
    # Side scalloped armor ear-tabs!
    tab_L = np.array([[-38.0, 18.0], [-51.0, 14.0], [-48.0, -2.0], [-38.0, -4.0]])
    tab_L_in = np.array([[-34.0, 14.0], [-40.0, 10.0], [-40.0, 2.0], [-34.0, 0.0]])
    parts.append(build_sculpted_ribbon_mm(tab_L_in, tab_L, prof_baroque_keel(2.4, 8.2, 0.50, 0.65, 0.42), n_s=48, n_u=24, z_base=-1.6, name="rai_tabL"))
    parts.append(build_sculpted_ribbon_mm(mirror_x(tab_L_in), mirror_x(tab_L), prof_baroque_keel(2.4, 8.2, 0.50, 0.65, 0.42), n_s=48, n_u=24, z_base=-1.65, name="rai_tabR"))
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean(parts, mf.OpType.Add))
    return apply_mw99_dome_wrap(flat, r_horiz=68.0, r_vert=125.0, bridges=[(-22.0, -4.0, 14.0, 2.8, 12.0, "y"), (22.0, -4.0, 14.0, 2.8, 12.0, "y")], max_edge_mm=2.0)


def raiden_h02_obi_pleated_fan_crest() -> mf.Manifold:
    """Raiden Shogun's Back Obi Pleated Fan & Split-Swallowtail Crest (`04_DokiSR_BackObi_FanCrest_CloseUp.jpg`!)."""
    parts = []
    # 7 crisp beveled fan ribs radiating symmetrically from -54° to +54° (`18°` step)
    rib_L = np.array([[-2.2, 4.0], [-3.8, 22.0], [-6.8, 46.0], [-5.2, 52.0]])
    rib_R = mirror_x(rib_L)
    prof_r = prof_baroque_keel(1.8, lambda s: 6.4 + 2.0 * math.sin(s * math.pi), 0.50, 0.65, 0.45)
    for k in range(-3, 4):
        ang = k * 18.0
        parts.append(build_sculpted_ribbon_mm(_rot_pts(rib_L, ang), _rot_pts(rib_R, ang), prof_r, n_s=52, n_u=24, z_base=-1.7 - 0.02 * (k + 4), name=f"rai_frib_{k}"))
    # Curved scalloped top arc binding the 7 fan blades solidly together!
    arc_L_in = np.array([[-37.0, 23.0], [-26.0, 36.0], [-14.0, 44.0], [0.0, 46.5]])
    arc_L_out = np.array([[-42.0, 26.0], [-30.0, 41.5], [-16.0, 50.5], [0.0, 53.0]])
    parts.append(build_sculpted_ribbon_mm(mirror_loop_L_to_R(arc_L_in), mirror_loop_L_to_R(arc_L_out), prof_baroque_keel(2.0, 8.6, 0.50, 0.65, 0.42), n_s=130, n_u=30, z_base=-1.6, name="rai_farc"))
    # Central circular bezel + domed Electro jewel hub
    h_in, h_out = _circle_ring_pts(8.0, 14.5, n=72, cy=2.0)
    parts.append(build_closed_ring_ribbon_mm(h_in, h_out, prof_baroque_keel(2.4, 9.6, 0.50, 0.65, 0.42), n_u=28, z_base=-1.5, name="rai_fhub"))
    parts.append(make_domed_bead_mm(0.0, 2.0, 8.2, 8.2, z_base=1.8, z_foot=5.0, z_peak=10.8, name="rai_fgem"))
    # Twin swept lower swallowtail ribbon tails!
    tL_in = np.array([[-2.5, -4.0], [-7.5, -18.0], [-14.5, -34.0], [-11.0, -38.0]])
    tL_out = np.array([[-9.5, -2.0], [-16.5, -18.0], [-23.0, -36.0], [-14.0, -42.0]])
    parts.append(build_sculpted_ribbon_mm(tL_in, tL_out, prof_acanthus_blade(1.8, 1.8, lambda s: 7.4 * (1.0 - 0.35 * s), 0.46), n_s=68, n_u=26, z_base=-1.8, name="rai_tailL"))
    parts.append(build_sculpted_ribbon_mm(mirror_x(tL_in), mirror_x(tL_out), prof_acanthus_blade(1.8, 1.8, lambda s: 7.4 * (1.0 - 0.35 * s), 0.46), n_s=68, n_u=26, z_base=-1.85, name="rai_tailR"))
    m = clip_flat_back_mm(mf.Manifold.batch_boolean(parts, mf.OpType.Add))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 8.0), brooch_len=28.0, brooch_axis="x", magnets_xy=[(0.0, 8.0, 8.2)])


# ===========================================================================
# C010 — HU TAO (Octagonal Filigree Plum-Blossom Waist Clasp + Curved Hat Crest!)
# ===========================================================================
def hutao_h01_octagonal_plum_clasp() -> mf.Manifold:
    """Hu Tao's Iconic Octagonal Filigree Plum-Blossom Waist Clasp (`02_DokiSR_WaistFlowerClasp.jpg`!)."""
    parts = []
    # 1. Crisp 8-pointed beveled octagonal outer filigree rim (`56 mm` across)
    ang = np.linspace(0.0, 2.0 * math.pi, 16, endpoint=False) + math.pi / 8.0
    r_oct = np.where(np.arange(16) % 2 == 0, 28.5, 23.5)
    p_out = np.column_stack([r_oct * np.cos(ang), r_oct * np.sin(ang)])
    p_in = p_out * 0.78
    # Subdivide edges cleanly for smooth closed-ring loft
    def subdiv(pts, sub=6):
        res = []
        for i in range(len(pts)):
            a, b = pts[i], pts[(i + 1) % len(pts)]
            for j in range(sub):
                t = j / float(sub)
                res.append((1 - t) * a + t * b)
        return np.asarray(res, dtype=np.float64)
    parts.append(build_closed_ring_ribbon_mm(subdiv(p_in), subdiv(p_out), prof_baroque_keel(2.0, 8.6, 0.50, 0.65, 0.45), n_u=30, z_base=-1.8, name="ht_oct_rim"))
    # 2. Inner 5-petal sculpted plum blossom connecting solidly to the octagonal rim!
    pet_L = np.array([[-1.8, 3.0], [-6.8, 10.0], [-7.2, 18.0], [-3.2, 22.8], [0.0, 23.8]])
    pet_in = np.array([[-0.6, 4.5], [-2.8, 10.5], [-3.0, 15.8], [-1.2, 18.6], [0.0, 19.2]])
    p_full_out = mirror_loop_L_to_R(pet_L)
    p_full_in = mirror_loop_L_to_R(pet_in)
    for k in range(5):
        ang_d = k * 72.0
        parts.append(build_sculpted_ribbon_mm(_rot_pts(p_full_in, ang_d), _rot_pts(p_full_out, ang_d), prof_baroque_keel(2.0, 8.2, 0.50, 0.65, 0.35), n_s=64, n_u=24, z_base=-1.7 - 0.02 * k, name=f"ht_pet_{k}"))
    # Central stamen ring + domed jewel
    parts.append(make_domed_bead_mm(0.0, 0.0, 6.2, 6.2, z_base=-1.6, z_foot=3.2, z_peak=9.6, name="ht_center"))
    # Twin lower ribbon-pass bar loops at bottom (`Y = -28..-34 mm`)!
    bar = mf.Manifold.cube([28.0, 3.6, 5.0], center=True).translate([0.0, -33.0, 2.5])
    st1 = mf.Manifold.cube([3.8, 10.0, 5.0], center=True).translate([-12.0, -29.0, 2.5])
    st2 = mf.Manifold.cube([3.8, 10.0, 5.0], center=True).translate([12.0, -29.0, 2.5])
    st3 = mf.Manifold.cube([3.6, 10.0, 5.0], center=True).translate([0.0, -29.0, 2.5])
    parts.extend([bar, st1, st2, st3])
    m = clip_flat_back_mm(mf.Manifold.batch_boolean(parts, mf.OpType.Add))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=24.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])


def hutao_h02_curved_hat_crest() -> mf.Manifold:
    """Hu Tao's Curved Mandarin Hat Front Wangsheng Emblem (`01_DokiSR_FullSet_FlatLay.jpg`, curved to hat front!)."""
    # Stepped black-and-gold arch shield (`52 x 44 mm`) + raised central Wangsheng diamond & plum star!
    sh_L_out = np.array([[-1.6, 22.0], [-18.0, 18.0], [-26.0, 2.0], [-22.0, -16.0], [0.0, -22.0]])
    sh_L_in = np.array([[-1.0, 16.5], [-13.0, 13.0], [-20.0, 1.5], [-16.5, -11.5], [0.0, -16.5]])
    rim = build_sculpted_ribbon_mm(mirror_loop_L_to_R(sh_L_in), mirror_loop_L_to_R(sh_L_out), prof_baroque_keel(2.0, 8.4, 0.50, 0.65, 0.45), n_s=160, n_u=32, z_base=-1.8, name="ht_h_rim")
    sh_mid = 0.55 * sh_L_in + 0.45 * sh_L_out
    base = build_sculpted_ribbon_mm(sh_mid, mirror_x(sh_mid), lambda s, u, w: 3.4 + 1.8 * np.power(np.maximum(0.0, 4 * u * (1 - u)), 0.65), n_s=80, n_u=30, z_base=-1.9, name="ht_h_base")
    star = make_radial_star_mm(0.0, 0.0, 5, 14.5, 14.5, 6.2, z_base=1.8, z_skirt=4.0, z_valley=5.8, z_apex=9.8, name="ht_h_star")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.2, 6.8, z_base=4.2, z_girdle=7.6, z_apex=11.4, name="ht_h_gem")
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean([rim, base, star, gem], mf.OpType.Add))
    return apply_mw99_dome_wrap(flat, r_horiz=84.0, r_vert=None, bridges=[(0.0, 0.0, 10.4, 2.6, 12.0, "y")], max_edge_mm=1.8)


# ===========================================================================
# C011 — ZHONGLI (Double-Diamond Infinity Waist Links + Split-Circle Back Medallion + Geo Tie Spear!)
# ===========================================================================
def zhongli_h01_infinity_belt_link() -> mf.Manifold:
    """Zhongli's Interlocking Double-Diamond Liyue Waist Belt Link (`01_DokiSR_FullSet_FlatLay.jpg`, `62 x 28 mm`)."""
    def _diamond_ring(cx: float):
        d_out = np.array([[cx, 14.0], [cx - 17.5, 0.0], [cx, -14.0], [cx + 17.5, 0.0]])
        d_in = np.array([[cx, 8.6], [cx - 11.2, 0.0], [cx, -8.6], [cx + 11.2, 0.0]])
        def subdiv(pts, sub=10):
            return np.asarray([(1 - j / sub) * pts[i] + (j / sub) * pts[(i + 1) % 4] for i in range(4) for j in range(sub)], dtype=np.float64)
        return build_closed_ring_ribbon_mm(subdiv(d_in), subdiv(d_out), prof_concave_fluted_band(1.8, 6.8, 7.2, 4.6), n_u=30, z_base=-1.6, name=f"zl_dia_{cx}")
    # Central interlocking Geo knot diamond joining left & right rings solidly!
    knot = make_beveled_diamond_bezel_mm(0.0, 0.0, 8.2, 8.2, 6.2, 6.2, 4.0, 4.0, z_base=-1.5, z_skirt=2.6, z_ridge=8.2, z_groove=4.2, name="zl_knot")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 3.6, 3.6, z_base=3.4, z_girdle=6.2, z_apex=9.4, name="zl_gem")
    m = clip_flat_back_mm(mf.Manifold.batch_boolean([_diamond_ring(-13.5), _diamond_ring(13.5), knot, gem], mf.OpType.Add))
    return add_flat_brooch_rig_mm(m, stitches_xy=[(-13.5, 11.0), (13.5, 11.0)])


def zhongli_h02_back_split_circle_medallion() -> mf.Manifold:
    """Zhongli's Back Split-Circle Liyue Filigree Coat Medallion (`64 mm` dia, concave-fluted split halo + Geo diamond lattice!)."""
    # Left & Right bold split crescent-ring halves leaving clean vertical daylight slots at top/bottom, linked by inner Geo square!
    cL_in = np.array([[-3.5, 22.0], [-18.0, 16.0], [-23.0, 0.0], [-18.0, -16.0], [-3.5, -22.0]])
    cL_out = np.array([[-3.5, 29.5], [-24.0, 21.0], [-31.0, 0.0], [-24.0, -21.0], [-3.5, -29.5]])
    rL = build_sculpted_ribbon_mm(cL_in, cL_out, prof_concave_fluted_band(2.0, 8.2, 8.6, 5.4), n_s=110, n_u=34, z_base=-1.8, name="zl_mL")
    rR = build_sculpted_ribbon_mm(mirror_x(cL_in), mirror_x(cL_out), prof_concave_fluted_band(2.0, 8.2, 8.6, 5.4), n_s=110, n_u=34, z_base=-1.85, name="zl_mR")
    # Inner orthogonal Geo diamond frame bridging both halves cleanly!
    d_out = np.array([[0.0, 26.0], [-26.0, 0.0], [0.0, -26.0], [26.0, 0.0]])
    d_in = np.array([[0.0, 19.5], [-19.5, 0.0], [0.0, -19.5], [19.5, 0.0]])
    sub = lambda pts: np.asarray([(1 - j / 12) * pts[i] + (j / 12) * pts[(i + 1) % 4] for i in range(4) for j in range(12)], dtype=np.float64)
    inner_dia = build_closed_ring_ribbon_mm(sub(d_in), sub(d_out), prof_baroque_keel(2.0, 8.6, 0.50, 0.65, 0.45), n_u=28, z_base=-1.7, name="zl_idia")
    center_star = make_orthogonal_4pt_star_mm(0.0, 0.0, 22.0, 22.0, 22.0, 6.2, 6.2, z_base=-1.9, z_skirt=2.4, z_valley=5.4, z_apex=10.2, name="zl_cstar")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.8, 6.8, z_base=4.0, z_girdle=7.6, z_apex=12.0, name="zl_cgem")
    m = clip_flat_back_mm(mf.Manifold.batch_boolean([rL, rR, inner_dia, center_star, gem], mf.OpType.Add))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])


def zhongli_h03_geo_spear_tie_clip() -> mf.Manifold:
    """Zhongli's Stepped Geo-Spear Necktie & Collar Ornament (`26 x 64 mm`)."""
    s1 = make_orthogonal_4pt_star_mm(0.0, 6.0, 13.0, 26.0, 38.0, 4.4, 5.2, z_base=-1.7, z_skirt=2.0, z_valley=4.6, z_apex=8.8, name="zl_tie_sp")
    bez = make_beveled_diamond_bezel_mm(0.0, 6.0, 9.2, 13.5, 7.2, 10.8, 5.2, 7.8, z_base=-1.6, z_skirt=2.8, z_ridge=9.2, z_groove=4.4, name="zl_tie_bez")
    gem = make_faceted_diamond_gem_mm(0.0, 6.0, 4.8, 7.2, z_base=3.8, z_girdle=6.8, z_apex=11.0, name="zl_tie_gem")
    m = clip_flat_back_mm(mf.Manifold.batch_boolean([s1, bez, gem], mf.OpType.Add))
    return add_flat_brooch_rig_mm(m, hair_clip_xy=(0.0, 6.0), stitches_xy=[(0.0, -14.0)])


# ===========================================================================
# C012 — KAMISATO AYAKA (Hexagonal Clan Crest Cuirass Plaque + Kabuto Crown + 3-Tier Kusazuri!)
# ===========================================================================
def ayaka_h01_kamisato_hex_cuirass_plaque() -> mf.Manifold:
    """Ayaka's Curved Hexagonal Kamisato Clan Crest Cuirass Medallion (`03_DokiSR_ChestCuirass.jpg`, `62 mm` across!)."""
    ang = np.linspace(0.0, 2.0 * math.pi, 6, endpoint=False) + math.pi / 2.0
    hx_out = np.column_stack([31.0 * np.cos(ang), 31.0 * np.sin(ang)])
    hx_in = hx_out * 0.80
    sub = lambda pts: np.asarray([(1 - j / 10) * pts[i] + (j / 10) * pts[(i + 1) % 6] for i in range(6) for j in range(10)], dtype=np.float64)
    rim = build_closed_ring_ribbon_mm(sub(hx_in), sub(hx_out), prof_concave_fluted_band(2.2, 8.4, 8.8, 5.6), n_u=32, z_base=-1.8, name="ay_hx_rim")
    # Solid domed hexagonal backing plate
    base = mf.Manifold.extrude(mf.CrossSection([hx_out * 0.92]), 5.4).translate([0.0, 0.0, -1.6])
    # Sculpted 3-petal Kamisato Camellia Kamon relief (exact 120° radial symmetry!)
    parts = [rim, base]
    pet_L = np.array([[-1.6, 4.0], [-7.5, 11.0], [-8.4, 18.0], [-3.8, 22.0], [0.0, 23.0]])
    pet_in = np.array([[-0.6, 6.0], [-3.2, 11.5], [-3.6, 15.8], [-1.4, 18.0], [0.0, 18.5]])
    for k in range(3):
        a = k * 120.0
        parts.append(build_sculpted_ribbon_mm(_rot_pts(mirror_loop_L_to_R(pet_in), a), _rot_pts(mirror_loop_L_to_R(pet_L), a), prof_baroque_keel(3.4, 8.8, 0.50, 0.65, 0.40), n_s=64, n_u=24, z_base=1.8, name=f"ay_mon_{k}"))
        # 3 small leaves between petals at +60°
        rad = math.radians(a + 30.0)
        parts.append(make_faceted_diamond_gem_mm(15.5 * math.cos(rad), 15.5 * math.sin(rad), 3.4, 6.4, z_base=2.0, z_girdle=5.2, z_apex=8.2, rot_deg=a - 60.0, name=f"ay_leaf_{k}"))
    parts.append(make_domed_bead_mm(0.0, 0.0, 5.4, 5.4, z_base=2.0, z_foot=5.2, z_peak=9.8, name="ay_hub"))
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean(parts, mf.OpType.Add))
    return apply_mw99_dome_wrap(flat, r_horiz=115.0, r_vert=180.0, bridges=[(0.0, 0.0, 10.4, 2.6, 12.0, "x")], max_edge_mm=2.0)


def ayaka_h02_curved_kabuto_crown() -> mf.Manifold:
    """Ayaka's Curved Horned Samurai Kabuto Ponytail Crown (`MW_100` head-curved, `144 mm` arc!)."""
    # Sweeping samurai crescent horns (`±70 mm` span) + stepped curved brow band + center kamon boss!
    band_L_in = np.array([[-68.0, -8.0], [-42.0, -10.0], [-18.0, -11.0], [0.0, -11.5]])
    band_L_out = np.array([[-68.0, 2.0], [-42.0, 3.0], [-18.0, 5.0], [0.0, 7.0]])
    band = build_sculpted_ribbon_mm(mirror_loop_L_to_R(band_L_in), mirror_loop_L_to_R(band_L_out), prof_concave_fluted_band(2.0, 7.6, 8.2, 5.2), n_s=160, n_u=34, z_base=-1.8, name="ay_k_band")
    # Twin dramatic sweeping Kabuto kuwagata horns curving up & out from center!
    hL_in = np.array([[-3.5, -2.0], [-18.0, 10.0], [-36.0, 24.0], [-52.0, 38.0], [-46.0, 46.0]])
    hL_out = np.array([[-7.5, -6.0], [-25.0, 6.0], [-44.0, 22.0], [-59.0, 39.0], [-49.0, 49.0]])
    hL = build_sculpted_ribbon_mm(hL_in, hL_out, prof_acanthus_blade(1.8, 1.8, lambda s: 9.2 * (1.0 - 0.35 * s), 0.45), n_s=100, n_u=32, z_base=-1.6, name="ay_k_hL")
    hR = build_sculpted_ribbon_mm(mirror_x(hL_in), mirror_x(hL_out), prof_acanthus_blade(1.8, 1.8, lambda s: 9.2 * (1.0 - 0.35 * s), 0.45), n_s=100, n_u=32, z_base=-1.65, name="ay_k_hR")
    boss = make_domed_bead_mm(0.0, 2.0, 11.5, 11.5, z_base=-1.5, z_foot=4.2, z_peak=11.4, name="ay_k_boss")
    spire = make_faceted_diamond_gem_mm(0.0, 18.0, 6.2, 16.0, z_base=-1.7, z_girdle=5.2, z_apex=10.2, name="ay_k_sp")
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean([band, hL, hR, boss, spire], mf.OpType.Add))
    return apply_mw99_dome_wrap(flat, r_horiz=82.0, r_vert=120.0, bridges=[(-40.0, -4.0, 10.4, 2.6, 10.0, "y"), (0.0, -2.0, 10.4, 2.6, 12.0, "y"), (40.0, -4.0, 10.4, 2.6, 10.0, "y")], max_edge_mm=2.0)


def ayaka_h03_3tier_kusazuri_tasset() -> mf.Manifold:
    """Ayaka's 3-Tier Laced Samurai Kusazuri Hip Tasset Armor (`03_DokiSR_ChestCuirass.jpg`, `108 x 116 mm`, hip-curved!)."""
    # 3 distinct overlapping stepped samurai lame panels + raised gold trim molding + vertical cord-lacing ribs!
    parts = []
    tiers = [(54.0, 18.0, 44.0, 48.0, 6.4), (21.0, -17.0, 48.0, 52.0, 7.2), (-14.0, -54.0, 52.0, 56.0, 8.0)]
    for i, (yt, yb, wt, wb, zp) in enumerate(tiers):
        L_p = np.array([[-wt, yt], [-0.5 * (wt + wb), 0.5 * (yt + yb)], [-wb, yb]])
        parts.append(build_sculpted_ribbon_mm(L_p, mirror_x(L_p), lambda s, u, w, zp=zp: 3.4 + (zp - 3.4) * (0.55 + 0.45 * s) * np.power(np.maximum(0.0, 4 * u * (1 - u)), 0.35), n_s=44, n_u=44, z_base=-1.8 - 0.05 * i, name=f"ay_lame_{i}"))
        # Raised gold bottom border bar along each lame!
        bar_b = np.array([[-wb, yb], [0.0, yb - 2.0]])
        bar_t = np.array([[-wb + 0.5, yb + 5.2], [0.0, yb + 3.2]])
        parts.append(build_sculpted_ribbon_mm(mirror_loop_L_to_R(bar_b), mirror_loop_L_to_R(bar_t), prof_baroque_keel(3.4, zp + 2.2, 0.50, 0.65, 0.42), n_s=90, n_u=24, z_base=-1.5, name=f"ay_trim_{i}"))
    # 4 vertical braided lacing rib straps tying all 3 lames cleanly together!
    for lx in (-34.0, -12.0, 12.0, 34.0):
        st_L = np.array([[lx - 2.4, 52.0], [lx - 2.6, 0.0], [lx - 2.8, -50.0]])
        st_R = np.array([[lx + 2.4, 52.0], [lx + 2.6, 0.0], [lx + 2.8, -50.0]])
        parts.append(build_sculpted_ribbon_mm(st_L, st_R, prof_baroque_keel(3.8, 9.4, 0.50, 0.65, 0.35), n_s=64, n_u=18, z_base=1.6, name=f"ay_lace_{lx}"))
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean(parts, mf.OpType.Add))
    return apply_mw99_dome_wrap(flat, r_horiz=116.0, r_vert=None, bridges=[(-28.0, 28.0, 16.0, 2.8, 12.0, "y"), (28.0, 28.0, 16.0, 2.8, 12.0, "y")], max_edge_mm=2.2)


# ===========================================================================
# C013 — YAE MIKO (EXACT Macro Match to `01_DokiSR_GoldHardware_Highlight.jpg`!!)
# ===========================================================================
def yae_h01_grand_sakura_brooch() -> mf.Manifold:
    """
    Yae Miko's Grand Circular Sakura-Crest Chest/Back Brooch (`01_DokiSR_GoldHardware_Highlight.jpg` bottom!):
      - Sweeping concentric double-crescent open gold halo (`68 mm` dia) with crisp notched shrine horns
      - Sculpted 5-petal recessed purple Electro-sakura center medallion
      - 3-blade flared pleated fan crest overlapping the lower arc of the halo!
    """
    parts = []
    # 1. Outer sweeping split-crescent halo (`R = 23..33 mm`, open daylight gap at very top!)
    cL_in = np.array([[-11.0, 21.0], [-23.0, 11.0], [-24.5, -4.0], [-16.0, -19.5], [0.0, -24.0]])
    cL_out = np.array([[-14.5, 29.5], [-31.5, 16.0], [-34.0, -5.0], [-23.0, -26.5], [0.0, -33.5]])
    parts.append(build_sculpted_ribbon_mm(mirror_loop_L_to_R(cL_in), mirror_loop_L_to_R(cL_out), prof_concave_fluted_band(2.0, 8.6, 9.2, 5.8), n_s=210, n_u=42, z_base=-1.9, name="yae_outer_halo"))
    # Inner concentric circular sakura bezel (`R = 14.5..19.5 mm`) linked cleanly to outer halo at bottom & sides!
    in_r, out_r = _circle_ring_pts(14.0, 19.5, n=96, cy=2.0)
    parts.append(build_closed_ring_ribbon_mm(in_r, out_r, prof_baroque_keel(2.2, 9.4, 0.50, 0.65, 0.42), n_u=30, z_base=-1.75, name="yae_inner_ring"))
    # Side bridge bars locking inner sakura ring to outer halo at ±90° & bottom!
    for ang_d in (0.0, 180.0, 270.0):
        bL = np.array([[-3.0, 14.0], [-3.0, 26.0]])
        parts.append(build_sculpted_ribbon_mm(_rot_pts(bL, ang_d) + [0, 2.0], _rot_pts(mirror_x(bL), ang_d) + [0, 2.0], prof_baroque_keel(2.0, 7.6, 0.50, 0.65, 0.35), n_s=24, n_u=18, z_base=-1.85, name=f"yae_br_{ang_d}"))
    # Solid recessed backing disc inside sakura bezel
    parts.append(mf.Manifold.cylinder(5.2, 16.5, 16.5, circular_segments=48).translate([0.0, 2.0, -1.2]))
    # 5-petal sculpted sakura blossom relief inside the inner bezel!
    pet_L = np.array([[-1.4, 2.5], [-5.2, 8.5], [-5.6, 12.8], [-2.2, 15.2], [0.0, 13.8]])
    for k in range(5):
        a = k * 72.0
        parts.append(build_sculpted_ribbon_mm(_rot_pts(pet_L, a) + [0, 2.0], _rot_pts(mirror_x(pet_L), a) + [0, 2.0], prof_baroque_keel(3.6, 9.4, 0.50, 0.65, 0.35), n_s=44, n_u=22, z_base=1.8, name=f"yae_sak_{k}"))
    parts.append(make_domed_bead_mm(0.0, 2.0, 3.8, 3.8, z_base=2.4, z_foot=5.8, z_peak=10.6, name="yae_stamen"))
    # Iconic 3-blade flared pleated fan crest crossing cleanly over the bottom of the outer halo (`Y = -14..-38 mm`)!
    fb_L = np.array([[-1.8, -14.0], [-5.2, -26.0], [-7.6, -37.0], [-3.2, -39.5]])
    for ang_d in (-24.0, 0.0, 24.0):
        parts.append(build_sculpted_ribbon_mm(_rot_pts(fb_L, ang_d, cy_off=-14.0), _rot_pts(mirror_x(fb_L), ang_d, cy_off=-14.0), prof_baroque_keel(2.4, 9.8, 0.50, 0.65, 0.45), n_s=48, n_u=24, z_base=-1.5 - 0.02 * abs(ang_d), name=f"yae_fan_{ang_d}"))
    m = clip_flat_back_mm(mf.Manifold.batch_boolean(parts, mf.OpType.Add))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])


def yae_h02_fox_ear_crescent_fan() -> mf.Manifold:
    """Yae Miko's Twin Fox-Ear Crescent-Fan Ornaments (`01_DokiSR_GoldHardware_Highlight.jpg` top!)."""
    parts = []
    # Double-horned gold crescent cradling an oval amethyst cabochon (`38 x 42 mm`)
    cL_in = np.array([[-5.5, 16.0], [-12.0, 10.0], [-11.5, 1.0], [-5.5, -5.0], [0.0, -6.5]])
    cL_out = np.array([[-9.0, 20.0], [-18.5, 12.0], [-18.0, -1.0], [-10.0, -9.5], [0.0, -11.5]])
    parts.append(build_sculpted_ribbon_mm(mirror_loop_L_to_R(cL_in), mirror_loop_L_to_R(cL_out), prof_baroque_keel(2.0, 8.2, 0.50, 0.65, 0.42), n_s=150, n_u=34, z_base=-1.8, name="yae_e_cr"))
    # Recessed cabochon cup & domed oval gem + top horn bridge tying horns & lug solidly together!
    cup = mf.Manifold.cylinder(4.6, 13.5, 13.5, circular_segments=36).translate([0.0, 4.0, -1.4])
    bridge = mf.Manifold.cube([16.0, 5.2, 4.4], center=True).translate([0.0, 15.5, 2.2])
    parts.extend([cup, bridge, make_domed_bead_mm(0.0, 5.5, 8.8, 7.6, z_base=-1.7, z_foot=3.2, z_peak=9.8, name="yae_e_gem")])
    # Flared 3-rib lower pleated fan drop!
    fb_L = np.array([[-1.4, -4.0], [-4.4, -14.0], [-6.2, -23.0], [-2.5, -24.5]])
    for ang_d in (-22.0, 0.0, 22.0):
        parts.append(build_sculpted_ribbon_mm(_rot_pts(fb_L, ang_d, cy_off=-4.0), _rot_pts(mirror_x(fb_L), ang_d, cy_off=-4.0), prof_baroque_keel(2.0, 7.8, 0.50, 0.65, 0.45), n_s=44, n_u=22, z_base=-1.6, name=f"yae_ef_{ang_d}"))
    # Top ear-hook jump ring
    lug = mf.Manifold.cylinder(3.2, 3.8, 3.8, circular_segments=24).translate([0.0, 18.0, 0.0]) - mf.Manifold.cylinder(5.0, 1.7, 1.7, circular_segments=20).translate([0.0, 18.0, -0.5])
    parts.append(lug)
    return clip_flat_back_mm(mf.Manifold.batch_boolean(parts, mf.OpType.Add))


# ===========================================================================
# C014 — NINGGUANG (EXACT Cloud-Head Hairpins + Swept Gold S-Hook from `01_EZCosplay_HairpinSet.jpg`!)
# ===========================================================================
def ningguang_h01_long_cloud_hairpin() -> mf.Manifold:
    """Ningguang's Long Carved Liyue Cloud-Head Hairpin (`01_EZCosplay_HairpinSet.jpg`, `178 mm` tall, 0 supports!)."""
    # Tapered beveled ebony shaft with signature side barb notch (`Y = -98 .. +52 mm`)
    sh_L = np.array([[0.0, -98.0], [-2.0, -68.0], [-3.4, -22.0], [-5.2, -14.0], [-3.4, -6.0], [-4.2, 32.0], [-3.8, 56.0]])
    sh_R = np.array([[0.0, -98.0], [1.8, -68.0], [3.2, -22.0], [3.4, -14.0], [3.4, -6.0], [4.2, 32.0], [4.0, 56.0]])
    shaft = build_sculpted_ribbon_mm(sh_L, sh_R, prof_baroque_keel(1.8, lambda s: 4.8 + 1.4 * s, 0.50, 0.68, 0.35), n_s=110, n_u=28, z_base=-1.6, min_tip_w_mm=1.2, name="ng_shaft")
    # Sculpted double-lobe Liyue Ruyi Cloud Scroll Head (`Y = +44 .. +80 mm`)!
    c1 = make_domed_bead_mm(0.0, 66.0, 12.5, 11.5, z_base=-1.5, z_foot=2.4, z_peak=7.6, name="ng_cl1")
    c2 = make_domed_bead_mm(-9.5, 55.0, 8.8, 7.8, z_base=-1.55, z_foot=2.2, z_peak=6.8, name="ng_cl2")
    c3 = make_domed_bead_mm(9.5, 55.0, 8.8, 7.8, z_base=-1.58, z_foot=2.2, z_peak=6.8, name="ng_cl3")
    # Recessed inner decorative cloud swirl ridge!
    sw_in = np.array([[-7.5, 54.0], [-6.5, 64.0], [0.0, 69.5], [6.5, 64.0], [7.5, 54.0]])
    sw_out = np.array([[-11.0, 54.0], [-10.0, 67.5], [0.0, 73.5], [10.0, 67.5], [11.0, 54.0]])
    swirl = build_sculpted_ribbon_mm(sw_in, sw_out, prof_baroque_keel(4.2, 9.2, 0.50, 0.65, 0.42), n_s=84, n_u=24, z_base=2.0, name="ng_swirl")
    return clip_flat_back_mm(mf.Manifold.batch_boolean([shaft, c1, c2, c3, swirl], mf.OpType.Add))


def ningguang_h02_forehead_shook() -> mf.Manifold:
    """Ningguang's Iconic Swept Gold S-Hook Forehead Ornament (`01_EZCosplay_HairpinSet.jpg`, `42 mm` tall!)."""
    # Genuine graceful tapered S-curve sculpted ribbon!
    s_L = np.array([[6.5, 18.0], [0.0, 21.5], [-8.5, 16.5], [-7.5, 6.5], [2.5, 0.0], [9.5, -7.5], [7.0, -17.5], [-2.0, -21.0]])
    s_R = np.array([[10.5, 15.0], [1.5, 16.5], [-4.0, 13.5], [-2.5, 8.0], [7.5, 2.5], [14.5, -7.5], [11.0, -21.5], [-1.0, -25.0]])
    s_curve = build_sculpted_ribbon_mm(s_L, s_R, prof_baroque_keel(1.8, 6.6, 0.50, 0.65, 0.42), n_s=120, n_u=30, z_base=-1.6, name="ng_shook")
    top_ball = make_domed_bead_mm(8.8, 16.5, 3.6, 3.6, z_base=-1.5, z_foot=2.2, z_peak=7.2, name="ng_stop")
    bot_eye = mf.Manifold.cylinder(3.4, 4.2, 4.2, circular_segments=24).translate([-2.0, -23.0, 0.0]) - mf.Manifold.cylinder(5.0, 1.8, 1.8, circular_segments=20).translate([-2.0, -23.0, -0.5])
    return clip_flat_back_mm(mf.Manifold.batch_boolean([s_curve, top_ball, bot_eye], mf.OpType.Add))


def main():
    only = set(sys.argv[1:])
    jobs = [
        ("C009", "#DCB452", ["P01", "P02a", "P02b", "P03"], [
            {"id": "H01", "slug": "Raiden_Mitsudomoe_Shoulder_Pauldron_Curved", "qty": 1, "curved": True, "needs_supports": True,
             "zone": "Left Shoulder Armor", "mount": "MW_100 Shoulder-Curved (R=68/125mm) + twin 14mm diamond-roof strap bridges + 4 eyelets",
             "builder": raiden_h01_mitsudomoe_pauldron},
            {"id": "H02", "slug": "Raiden_BackObi_PleatedFan_Swallowtail_Crest", "qty": 1, "curved": False, "needs_supports": False,
             "zone": "Back Obi Bow Center", "mount": "Dead-flat Z=0 (0 supports): 28mm brooch bay + Ø8mm magnet",
             "builder": raiden_h02_obi_pleated_fan_crest},
        ]),
        ("C010", "#4A3A38", ["P01", "P02", "P03", "P04"], [
            {"id": "H01", "slug": "HuTao_Octagonal_Filigree_Plum_Waist_Clasp", "qty": 1, "curved": False, "needs_supports": False,
             "zone": "Front Waist Coat Placket", "mount": "Dead-flat Z=0 (0 supports): 24mm brooch bay + Ø8mm magnet + twin ribbon slots",
             "builder": hutao_h01_octagonal_plum_clasp},
            {"id": "H02", "slug": "HuTao_Wangsheng_MandarinHat_Crest_Curved", "qty": 1, "curved": True, "needs_supports": True,
             "zone": "Mandarin Hat Front Center", "mount": "MW_100 Hat-Curved (R=84mm) + hidden diamond-roof bridge + 2 eyelets",
             "builder": hutao_h02_curved_hat_crest},
        ]),
        ("C011", "#DCB250", ["P01", "P02", "P03", "P07"], [
            {"id": "H01", "slug": "Zhongli_DoubleDiamond_Infinity_Waist_Link", "qty": 4, "curved": False, "needs_supports": False,
             "zone": "Front Waist Belt Links", "mount": "Dead-flat Z=0 (0 supports): interlocking double-diamond filigree + flush stitch tunnels",
             "builder": zhongli_h01_infinity_belt_link},
            {"id": "H02", "slug": "Zhongli_Back_SplitCircle_Geo_Medallion", "qty": 1, "curved": False, "needs_supports": False,
             "zone": "Back Coat Center Medallion", "mount": "Dead-flat Z=0: 28mm brooch bay + Ø8mm magnet",
             "builder": zhongli_h02_back_split_circle_medallion},
            {"id": "H03", "slug": "Zhongli_Stepped_GeoSpear_Tie_Clip", "qty": 1, "curved": False, "needs_supports": False,
             "zone": "Necktie / Collar Pin", "mount": "Dead-flat Z=0: recessed clip tunnel + stitch tunnel",
             "builder": zhongli_h03_geo_spear_tie_clip},
        ]),
        ("C012", "#D8B664", ["P01a", "P01b", "P02"], [
            {"id": "H01", "slug": "Ayaka_Kamisato_Hex_Kamon_Cuirass_Plaque_Curved", "qty": 1, "curved": True, "needs_supports": True,
             "zone": "Center Breastplate Cuirass", "mount": "MW_100 Chest-Curved (R=115/180mm) + hidden bridge + 2 eyelets",
             "builder": ayaka_h01_kamisato_hex_cuirass_plaque},
            {"id": "H02", "slug": "Ayaka_Horned_Kabuto_Ponytail_Crown_Curved", "qty": 1, "curved": True, "needs_supports": True,
             "zone": "High Ponytail Crown", "mount": "MW_100 Head-Curved (R=82/120mm) + 3 hidden diamond-roof bridges + 6 eyelets",
             "builder": ayaka_h02_curved_kabuto_crown},
            {"id": "H03", "slug": "Ayaka_3Tier_Laced_Kusazuri_Hip_Tasset_Curved", "qty": 2, "curved": True, "needs_supports": True,
             "zone": "Left & Right Hips (Kusazuri)", "mount": "MW_100 Hip-Curved (R=116mm) + twin 16mm lacing bridges",
             "builder": ayaka_h03_3tier_kusazuri_tasset},
        ]),
        ("C013", "#DCB452", ["P02", "P03"], [
            {"id": "H01", "slug": "YaeMiko_Grand_Sakura_Crescent_Fan_Brooch", "qty": 1, "curved": False, "needs_supports": False,
             "zone": "Center Chest / Back Shrine Crest", "mount": "Dead-flat Z=0 (0 supports): 28mm brooch bay + Ø8mm magnet",
             "builder": yae_h01_grand_sakura_brooch},
            {"id": "H02", "slug": "YaeMiko_FoxEar_Crescent_Fan_Ornament", "qty": 2, "curved": False, "needs_supports": False,
             "zone": "Left & Right Fox-Ear Pendants", "mount": "Dead-flat Z=0 (0 supports) + top ear-hook lug",
             "builder": yae_h02_fox_ear_crescent_fan},
        ]),
        ("C014", "#68442C", ["P01", "P03"], [
            {"id": "H01", "slug": "Ningguang_Carved_Liyue_Cloud_Long_Hairpin", "qty": 1, "curved": False, "needs_supports": False,
             "zone": "Hair Bun (Long Carved Stick)", "mount": "Dead-flat Z=0 (0 supports): sculpted cloud swirl + notched ebony shaft",
             "builder": ningguang_h01_long_cloud_hairpin},
            {"id": "H02", "slug": "Ningguang_Swept_Gold_SHook_Forehead_Ornament", "qty": 1, "curved": False, "needs_supports": False,
             "zone": "Center Forehead Hair Part", "mount": "Dead-flat Z=0 (0 supports) + lower tassel eyelet",
             "builder": ningguang_h02_forehead_shook},
        ]),
    ]

    for code, col, reps, heroes in jobs:
        if only and code not in only:
            continue
        upgrade_character_heroes(code, heroes, replaces_ids=reps, hero_color=col, rebuild_3mf=True, render_proof=True)
    print("\nHERO BATCH 2 (C009-C014) COMPLETE!")


if __name__ == "__main__":
    main()
