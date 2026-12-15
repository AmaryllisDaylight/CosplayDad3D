#!/usr/bin/env python3
"""
MW_100 Phase 1 — Bespoke MW_99 Orthographic Hero Batch 1 (`C003`–`C008`:
Furina, Arlecchino, Navia, Clorinde, Neuvillette, and Columbina).
100% true orthographic bilateral/radial symmetry (ZERO oblique flat-lay skew!),
high-res C^2 spline ribbons, concave flutes, deep V-groove bezels, hidden rear rigs,
CLI-verified .3mf rebuilds, and Blender 5.2 Hero Studio Proofs!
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

from build_mw100_c003_hero1_furina_brooch import (
    add_flat_brooch_rig as furina_h1_flat_rig,
    build_curved_mw99_variant as furina_h1_curved,
    build_furina_hero1_flat_v3,
)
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
    make_prism_from_rings,
    make_radial_star_mm,
    mirror_loop_L_to_R,
    mirror_x,
    prof_acanthus_blade,
    prof_baroque_keel,
    prof_concave_fluted_band,
    smoothstep,
)


def _circle_ring_pts(r_in: float, r_out: float, n: int = 96, cx: float = 0.0, cy: float = 0.0, ry_scale: float = 1.0):
    ang = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False)
    ca, sa = np.cos(ang), np.sin(ang)
    p_in = np.column_stack([cx + r_in * ca, cy + r_in * ry_scale * sa])
    p_out = np.column_stack([cx + r_out * ca, cy + r_out * ry_scale * sa])
    return p_in, p_out


def _rot_pts(pts: np.ndarray, deg: float) -> np.ndarray:
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    return np.column_stack([c * pts[:, 0] - s * pts[:, 1], s * pts[:, 0] + c * pts[:, 1]])


# ===========================================================================
# C003 — FURINA (Remaining 3 Signature Heroes alongside H01a/H01b!)
# ===========================================================================
def furina_h02_hat_crown_spike() -> mf.Manifold:
    """Exact pierced top-hat crown spike (`02_DokiSR_Hat_Crown_CloseUp.jpg`): ball finial + beveled open ring + sharp 90-deg Gothic star-dagger!"""
    # 1. Open circular beveled halo ring centered at (0, +24 mm)
    p_in, p_out = _circle_ring_pts(9.2, 13.8, n=84, cy=24.0)
    ring = build_closed_ring_ribbon_mm(p_in, p_out, prof_baroque_keel(1.8, 6.8, 0.50, 0.65, 0.42), n_u=32, z_base=-1.6, name="f_hat_ring")
    # 2. Crown finial ball perched atop ring at (0, +40.5 mm) + short neck
    neck = make_faceted_diamond_gem_mm(0.0, 37.8, 2.6, 3.0, z_base=-1.5, z_girdle=4.0, z_apex=5.8, name="f_hat_neck")
    ball = make_domed_bead_mm(0.0, 41.2, 4.4, 4.4, z_base=-1.4, z_foot=2.4, z_peak=8.2, n_ang=36, n_rad=14, name="f_hat_ball")
    # 3. Sharp 90-degree orthogonal Gothic star-dagger overlapping lower rim of halo ring (`Y = +18 .. -32 mm`)!
    dagger = make_orthogonal_4pt_star_mm(
        cx=0.0, cy=4.0,
        rx_arm=14.8, ry_top=17.5, ry_bot=36.0,
        vx_val=4.8, vy_val=5.6,
        z_base=-1.8, z_skirt=2.2, z_valley=5.0, z_apex=10.2,
        name="f_hat_dagger",
    )
    m = clip_flat_back_mm(mf.Manifold.batch_boolean([ring, neck, ball, dagger], mf.OpType.Add))
    return add_flat_brooch_rig_mm(m, magnets_xy=[(0.0, 4.0, 6.2)], stitches_xy=[(0.0, -10.0)])


def furina_h03_hat_bow_winged_teardrop() -> mf.Manifold:
    """Furina Top-Hat Bow Winged Teardrop (`02_DokiSR_Hat_Crown_CloseUp.jpg`): sleek keyhole teardrop + twin curled side scroll wings!"""
    # Continuous symmetric pointed-teardrop bezel (`Y = +28 .. -26 mm`)
    td_L_out = np.array([[-1.6, 26.0], [-5.2, 14.0], [-11.8, -2.0], [-14.2, -14.5], [-10.0, -23.5], [0.0, -26.5]])
    td_L_in = np.array([[-0.9, 22.0], [-3.2, 11.0], [-8.4, -2.5], [-10.2, -14.0], [-6.8, -20.5], [0.0, -22.6]])
    bezel = build_sculpted_ribbon_mm(mirror_loop_L_to_R(td_L_in), mirror_loop_L_to_R(td_L_out), prof_baroque_keel(2.0, 8.6, 0.48, 0.65, 0.42), n_s=160, n_u=38, z_base=-1.8, name="f_bow_bez")
    top_cap = make_domed_bead_mm(0.0, 27.5, 4.2, 5.2, z_base=-1.6, z_foot=2.6, z_peak=8.0, name="f_bow_top")
    td_mid = np.vstack([[0.0, 23.0], 0.55 * td_L_in + 0.45 * td_L_out])
    basin = build_sculpted_ribbon_mm(td_mid, mirror_x(td_mid), lambda s, u, w: 3.4 + 2.4 * np.power(np.maximum(0.0, 4 * u * (1 - u)), 0.72) * math.sin(s * math.pi), n_s=80, n_u=32, z_base=-1.9, name="f_bow_basin")
    # Faceted teardrop crystal center dome
    gem = make_domed_bead_mm(0.0, -11.0, 7.6, 11.2, z_base=2.4, z_foot=5.0, z_peak=10.4, n_ang=40, n_rad=14, name="f_bow_gem")
    # Twin symmetrical curled side cradle wings sweeping up around the lower teardrop cheeks!
    wL_in = np.array([[-8.5, -24.0], [-15.8, -19.0], [-18.4, -9.0], [-16.6, 2.0], [-12.0, 7.0]])
    wL_out = np.array([[-10.0, -28.0], [-19.8, -22.0], [-23.4, -9.5], [-21.0, 4.5], [-14.0, 9.5]])
    wL = build_sculpted_ribbon_mm(wL_in, wL_out, prof_acanthus_blade(1.8, 1.8, lambda s: 7.4 * (1.0 - 0.35 * s), 0.46), n_s=96, n_u=34, z_base=-1.7, name="f_wing_L")
    wR = build_sculpted_ribbon_mm(mirror_x(wL_in), mirror_x(wL_out), prof_acanthus_blade(1.8, 1.8, lambda s: 7.4 * (1.0 - 0.35 * s), 0.46), n_s=96, n_u=34, z_base=-1.75, name="f_wing_R")
    m = clip_flat_back_mm(mf.Manifold.batch_boolean([bezel, top_cap, basin, gem, wL, wR], mf.OpType.Add))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, -8.0), brooch_len=24.0, brooch_axis="y", magnets_xy=[(0.0, -8.0, 8.2)])


def furina_h04_jabot_teardrop_brooch() -> mf.Manifold:
    """Furina Front Jabot/Cravat Teardrop Brooch (`furina_straight_on_bow_check.jpg` center): top spear + sculpted wave teardrop + diamond tail!"""
    td_L_out = np.array([[-1.6, 30.0], [-9.2, 16.0], [-18.0, -2.0], [-20.2, -16.5], [-14.5, -27.5], [0.0, -31.5]])
    td_L_in = np.array([[-1.0, 24.5], [-6.6, 13.5], [-14.2, -2.0], [-16.0, -15.5], [-11.0, -24.2], [0.0, -27.2]])
    bezel = build_sculpted_ribbon_mm(mirror_loop_L_to_R(td_L_in), mirror_loop_L_to_R(td_L_out), prof_baroque_keel(2.0, 9.0, 0.48, 0.65, 0.42), n_s=180, n_u=40, z_base=-1.8, name="f_jab_bez")
    td_mid = 0.55 * td_L_in + 0.45 * td_L_out
    basin = build_sculpted_ribbon_mm(td_mid, mirror_x(td_mid), lambda s, u, w: 3.6 + 2.0 * np.power(np.maximum(0.0, 4 * u * (1 - u)), 0.72) * math.sin(s * math.pi), n_s=90, n_u=34, z_base=-1.9, name="f_jab_basin")
    # Raised twin Hydro-wave swirls + tiny 4-pt star emblem inside upper-left of jabot teardrop!
    w1_in = np.array([[14.0, -1.0], [5.0, -5.0], [1.5, -14.0], [6.5, -23.0], [11.5, -25.5]])
    w1_out = np.array([[14.6, 3.0], [1.5, -2.2], [-3.2, -14.0], [2.2, -25.2], [8.5, -28.0]])
    w2_in = np.array([[14.2, -9.5], [9.5, -12.0], [9.2, -18.0], [12.8, -20.5]])
    w2_out = np.array([[14.5, -6.2], [5.8, -10.2], [5.8, -19.2], [10.4, -22.6]])
    mw1 = build_sculpted_ribbon_mm(w1_in, w1_out, prof_baroque_keel(3.2, 7.6, 0.50, 0.65, 0.45), n_s=72, n_u=28, z_base=1.8, name="f_jab_w1")
    mw2 = build_sculpted_ribbon_mm(w2_in, w2_out, prof_baroque_keel(3.2, 7.0, 0.50, 0.65, 0.45), n_s=60, n_u=24, z_base=1.8, name="f_jab_w2")
    mini_star = make_orthogonal_4pt_star_mm(-6.2, 1.5, 4.2, 5.2, 5.2, 1.6, 1.6, z_base=2.2, z_skirt=4.0, z_valley=5.0, z_apex=7.4, name="f_jab_star")
    # Crisp pointed top & bottom kite-diamond finials!
    top_fin = make_faceted_diamond_gem_mm(0.0, 36.5, 5.6, 10.5, z_base=-1.7, z_girdle=4.4, z_apex=8.8, name="f_jab_top")
    bot_fin = make_faceted_diamond_gem_mm(0.0, -39.5, 5.6, 10.5, z_base=-1.7, z_girdle=4.4, z_apex=8.8, name="f_jab_bot")
    m = clip_flat_back_mm(mf.Manifold.batch_boolean([bezel, basin, mw1, mw2, mini_star, top_fin, bot_fin], mf.OpType.Add))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, -8.0), brooch_len=28.0, brooch_axis="y", magnets_xy=[(0.0, -8.0, 8.2)], stitches_xy=[(-10.0, -14.0), (10.0, -14.0)])


# ===========================================================================
# C004 — ARLECCHINO (8-Blade Sweeping Gothic Crimson-X Chest Brooch + Hairpin + Cuff!)
# ===========================================================================
def arlecchino_h01_crimson_x_chest_brooch() -> mf.Manifold:
    """
    Arlecchino's ICONIC 8-Blade Sweeping Gothic Crimson-X Chest Brooch (`01_DokiSR_Hardware_5Panel_Highlight.jpg` top-right):
      - 4 dramatic sweeping concave-fluted outer swallowtail X-blades at ±38° & ±142° (`78 x 92 mm` span!)
      - 4 razor-sharp orthogonal Gothic accent blades at North/South/East/West
      - Deep stepped V-groove cross-bezel cradling a proud raised 4-arm faceted Crimson-X gem core + center crystal peak!
    """
    parts = []
    # 1. Four dramatic sweeping diagonal swallowtail outer X-blades (4-fold mirrored around X=0 & Y=0!)
    # Base blade pointing up-right (+X, +Y) around ~52 deg from horizontal, with subtle gothic flare!
    b_in = np.array([[2.0, 3.0], [10.0, 14.0], [20.0, 29.0], [29.0, 42.0], [34.5, 48.5]])
    b_out = np.array([[7.5, 0.5], [17.5, 11.5], [27.5, 25.0], [33.0, 39.0], [35.5, 48.0]])
    prof_blade = prof_acanthus_blade(1.8, 1.8, lambda s: 8.8 * (1.0 - 0.52 * s ** 1.3), ridge_u=0.46)
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            L_p = np.column_stack([sx * b_in[:, 0], sy * b_in[:, 1]])
            R_p = np.column_stack([sx * b_out[:, 0], sy * b_out[:, 1]])
            parts.append(build_sculpted_ribbon_mm(L_p, R_p, prof_blade, n_s=90, n_u=34, z_base=-1.85 - 0.03 * (sx + 2 * sy), name="arl_xblade"))

    # 2. Secondary recessed gothic collar ring tying the 4 X-blades into a rock-solid monolithic star hub
    p_in, p_out = _circle_ring_pts(11.0, 18.5, n=72)
    parts.append(build_closed_ring_ribbon_mm(p_in, p_out, prof_baroque_keel(2.0, 7.6, 0.50, 0.65, 0.40), n_u=28, z_base=-1.95, name="arl_ring"))

    # 3. Four sharp orthogonal N/S/E/W Gothic spikes peeking crisply between the 4 sweeping X-blades!
    parts.append(make_orthogonal_4pt_star_mm(
        0.0, 0.0, rx_arm=25.5, ry_top=36.0, ry_bot=36.0, vx_val=8.4, vy_val=9.2,
        z_base=-2.05, z_skirt=2.2, z_valley=5.0, z_apex=9.2, name="arl_ortho_spikes"
    ))

    # 4. Proud Raised 4-Arm Faceted Crimson-X Gem Core rotated ±45° (deep shadowed V-groove contrast!)
    x_bezel = make_orthogonal_4pt_star_mm(
        0.0, 0.0, rx_arm=23.5, ry_top=26.5, ry_bot=26.5, vx_val=7.6, vy_val=7.6,
        z_base=-1.55, z_skirt=4.0, z_valley=6.4, z_apex=10.6, rot_deg=45.0, name="arl_x_bezel"
    )
    x_gem = make_orthogonal_4pt_star_mm(
        0.0, 0.0, rx_arm=18.2, ry_top=20.8, ry_bot=20.8, vx_val=4.8, vy_val=4.8,
        z_base=4.2, z_skirt=6.6, z_valley=8.4, z_apex=12.8, rot_deg=45.0, name="arl_crimson_x_gem"
    )
    core_diamond = make_faceted_diamond_gem_mm(0.0, 0.0, 5.2, 6.4, z_base=6.0, z_girdle=9.8, z_apex=13.6, name="arl_core_gem")
    parts.extend([x_bezel, x_gem, core_diamond])

    m = clip_flat_back_mm(mf.Manifold.batch_boolean(parts, mf.OpType.Add))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="y", magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(-11.0, -14.0), (11.0, -14.0)])


def arlecchino_h02_split_cross_hairpin() -> mf.Manifold:
    """Arlecchino's sleek double-blade Gothic Split-Cross Hairpin/Lapel Clasp (`01_DokiSR_Hardware_5Panel_Highlight.jpg` bottom-right)."""
    s1 = make_orthogonal_4pt_star_mm(0.0, 0.0, rx_arm=28.0, ry_top=14.5, ry_bot=14.5, vx_val=5.6, vy_val=4.8, z_base=-1.6, z_skirt=2.0, z_valley=4.6, z_apex=8.2, name="arl_hp_base")
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 9.4, 7.2, 7.6, 5.6, 5.6, 4.0, z_base=-1.5, z_skirt=2.8, z_ridge=8.6, z_groove=4.4, name="arl_hp_bez")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.2, 3.7, z_base=3.8, z_girdle=6.4, z_apex=10.2, name="arl_hp_gem")
    # Sculpted curved cross-bars flaring gracefully off left/right wings
    m = clip_flat_back_mm(mf.Manifold.batch_boolean([s1, bez, gem], mf.OpType.Add))
    return add_flat_brooch_rig_mm(m, hair_clip_xy=(0.0, 0.0))


def arlecchino_h03_horned_cuff_medallion() -> mf.Manifold:
    """Arlecchino Horned Crimson-Gem Cuff/Collar Medallion (`01_DokiSR_Hardware_5Panel_Highlight.jpg` bottom-middle)."""
    # Swept twin gothic crown horns hugging a deep V-groove crimson diamond gem!
    hL_in = np.array([[0.0, -24.0], [-9.2, -10.0], [-11.5, 4.0], [-8.4, 18.0], [-12.0, 27.0]])
    hL_out = np.array([[0.0, -28.0], [-14.2, -11.5], [-16.8, 5.0], [-14.6, 21.0], [-16.2, 29.0]])
    frame = build_sculpted_ribbon_mm(mirror_loop_L_to_R(hL_in[::-1])[::-1], mirror_loop_L_to_R(hL_out[::-1])[::-1], prof_baroque_keel(2.0, 8.4, 0.48, 0.65, 0.42), n_s=180, n_u=38, z_base=-1.8, name="arl_cuff_fr")
    bez = make_beveled_diamond_bezel_mm(0.0, -2.0, 12.2, 18.5, 10.2, 15.5, 8.0, 12.0, z_base=-1.9, z_skirt=2.6, z_ridge=9.2, z_groove=4.2, name="arl_cuff_bez")
    gem = make_faceted_diamond_gem_mm(0.0, -2.0, 7.6, 11.4, z_base=3.4, z_girdle=6.6, z_apex=11.8, name="arl_cuff_gem")
    m = clip_flat_back_mm(mf.Manifold.batch_boolean([frame, bez, gem], mf.OpType.Add))
    return add_flat_brooch_rig_mm(m, magnets_xy=[(0.0, -2.0, 8.2)], stitches_xy=[(0.0, -14.0)])


# ===========================================================================
# C005 — NAVIA (Exact 8-Spoke Filigree Ship-Wheel + Square Filigree Frame + Baroque Cuffs!)
# ===========================================================================
def navia_h01_8spoke_ship_wheel() -> mf.Manifold:
    """Exact 8-Spoke Filigree Ship-Wheel Medallion (`01_DokiSR_Hardware_Highlight_FlatLay.jpg`, 72 mm dia, 45° exact symmetry!)."""
    parts = []
    # 1. Concave-fluted outer double wheel rim (`R = 21.0 .. 28.5 mm`)
    p_in, p_out = _circle_ring_pts(21.2, 28.2, n=120)
    parts.append(build_closed_ring_ribbon_mm(p_in, p_out, prof_concave_fluted_band(2.0, 8.2, 8.6, 5.4), n_u=38, z_base=-1.8, name="nav_wheel_rim"))
    # 2. Inner hub ring (`R = 9.5 .. 13.8 mm`)
    h_in, h_out = _circle_ring_pts(9.5, 13.8, n=84)
    parts.append(build_closed_ring_ribbon_mm(h_in, h_out, prof_baroque_keel(2.0, 7.8, 0.50, 0.65, 0.40), n_u=28, z_base=-1.9, name="nav_hub_ring"))
    # 3. 8 EXACT turned spokes at 45° intervals extending beyond rim into sculpted ball handle knobs (`R = 35.5 mm`)!
    sp_L = np.array([[-2.4, 8.0], [-1.8, 17.5], [-2.5, 25.0], [-1.6, 31.8], [-2.2, 34.5]])
    sp_R = mirror_x(sp_L)
    prof_sp = prof_baroque_keel(1.8, lambda s: 7.4 - 0.8 * s, 0.50, 0.65, 0.35)
    for k in range(8):
        ang = k * 45.0
        parts.append(build_sculpted_ribbon_mm(_rot_pts(sp_L, ang), _rot_pts(sp_R, ang), prof_sp, n_s=44, n_u=24, z_base=-1.7 - 0.02 * k, name=f"nav_spoke_{k}"))
        rad = math.radians(ang + 90.0)
        parts.append(make_domed_bead_mm(35.2 * math.cos(rad), 35.2 * math.sin(rad), 2.7, 2.7, z_base=-1.5, z_foot=2.4, z_peak=7.6, n_ang=22, n_rad=8, name=f"nav_knob_{k}"))
        # Rivet bead on wheel rim at each spoke!
        parts.append(make_domed_bead_mm(24.7 * math.cos(rad), 24.7 * math.sin(rad), 2.1, 2.1, z_base=2.0, z_foot=5.8, z_peak=9.4, n_ang=18, n_rad=7, name=f"nav_rivet_{k}"))
    # 4. Central 4-Point Rosette + Faceted Diamond Hub Gem!
    parts.append(make_orthogonal_4pt_star_mm(0.0, 0.0, 11.8, 11.8, 11.8, 5.2, 5.2, z_base=-2.0, z_skirt=3.2, z_valley=5.8, z_apex=9.2, name="nav_center_star"))
    parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 5.6, 5.6, z_base=4.0, z_girdle=7.4, z_apex=11.4, rot_deg=45.0, name="nav_center_gem"))
    m = clip_flat_back_mm(mf.Manifold.batch_boolean(parts, mf.OpType.Add))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])


def navia_h02_square_filigree_brooch() -> mf.Manifold:
    """Navia Ornate Square Baroque Picture-Frame Gem Brooch (`01_DokiSR_Hardware_Highlight_FlatLay.jpg` top-center)."""
    parts = []
    # Stepped 45°-rotated square-diamond filigree bezel frame (`44 x 44 mm`)
    parts.append(make_beveled_diamond_bezel_mm(0.0, 0.0, 21.5, 21.5, 17.5, 17.5, 12.8, 12.8, z_base=-1.8, z_skirt=2.4, z_ridge=9.2, z_groove=4.2, rot_deg=45.0, name="nav_sq_bez"))
    parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 12.0, 12.0, z_base=3.4, z_girdle=6.6, z_apex=11.6, rot_deg=45.0, name="nav_sq_gem"))
    # 4 Baroque Corner Acanthus Crown Scrolls radiating symmetrically at 0°, 90°, 180°, 270°!
    sc_L = np.array([[-6.5, 13.5], [-9.2, 18.0], [-4.5, 23.0], [0.0, 26.8]])
    sc_full = mirror_loop_L_to_R(sc_L)
    sc_in = mirror_loop_L_to_R(np.array([[-3.0, 13.0], [-4.4, 16.5], [-2.2, 19.8], [0.0, 21.4]]))
    prof_sc = prof_baroque_keel(1.8, 8.4, 0.50, 0.65, 0.40)
    for k in range(4):
        ang = k * 90.0
        parts.append(build_sculpted_ribbon_mm(_rot_pts(sc_in, ang), _rot_pts(sc_full, ang), prof_sc, n_s=72, n_u=28, z_base=-1.7 - 0.03 * k, name=f"nav_sq_scroll_{k}"))
        rad = math.radians(ang + 45.0)
        parts.append(make_domed_bead_mm(20.6 * math.cos(rad), 20.6 * math.sin(rad), 2.8, 2.8, z_base=-1.5, z_foot=2.4, z_peak=8.6, name=f"nav_sq_corner_{k}"))
    # Bottom hanging drop jump-ring eyelet!
    eye = mf.Manifold.cylinder(3.4, 4.2, 4.2, circular_segments=28).translate([0.0, -28.0, 0.0]) - mf.Manifold.cylinder(5.0, 1.9, 1.9, circular_segments=24).translate([0.0, -28.0, -0.5])
    parts.append(eye)
    m = clip_flat_back_mm(mf.Manifold.batch_boolean(parts, mf.OpType.Add))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=24.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])


def navia_h03_baroque_curved_cuff() -> mf.Manifold:
    """Navia MW_99 Curved Baroque-Scroll Thigh/Wrist Arch Plate with raised C^2 acanthus border scrollwork + hidden bridges!"""
    # Contoured arched baroque shell (`102 x 52 mm` flat arc before wrapping onto R_h=72mm thigh/wrist contour!)
    top_L = np.array([[-50.0, 8.0], [-36.0, 14.0], [-18.0, 18.0], [0.0, 26.0]])
    bot_L = np.array([[-50.0, -14.0], [-34.0, -18.0], [-16.0, -18.0], [0.0, -20.0]])
    base = build_sculpted_ribbon_mm(
        mirror_loop_L_to_R(bot_L), mirror_loop_L_to_R(top_L),
        lambda s, u, w: 3.6 + 1.8 * np.power(np.maximum(0.0, 4 * u * (1 - u)), 0.55),
        n_s=140, n_u=36, z_base=-1.8, name="nav_cuff_base",
    )
    # Raised baroque top & bottom border scrolls!
    rim_t_in = top_L + np.array([[0, -5.2], [0, -5.5], [0, -5.8], [0, -6.2]])
    rim_b_in = bot_L + np.array([[0, 5.2], [0, 5.5], [0, 5.5], [0, 5.8]])
    r_top = build_sculpted_ribbon_mm(mirror_loop_L_to_R(rim_t_in), mirror_loop_L_to_R(top_L), prof_baroque_keel(2.4, 8.4, 0.50, 0.65, 0.42), n_s=140, n_u=30, z_base=-1.6, name="nav_cuff_rtop")
    r_bot = build_sculpted_ribbon_mm(mirror_loop_L_to_R(bot_L), mirror_loop_L_to_R(rim_b_in), prof_baroque_keel(2.4, 8.0, 0.50, 0.65, 0.42), n_s=140, n_u=30, z_base=-1.65, name="nav_cuff_rbot")
    # Center diamond gem crest!
    bez = make_beveled_diamond_bezel_mm(0.0, 2.0, 11.5, 14.5, 9.2, 11.8, 6.8, 8.8, z_base=-1.5, z_skirt=3.4, z_ridge=9.2, z_groove=5.0, name="nav_cuff_bez")
    gem = make_faceted_diamond_gem_mm(0.0, 2.0, 6.4, 8.2, z_base=4.2, z_girdle=7.0, z_apex=11.4, name="nav_cuff_gem")
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean([base, r_top, r_bot, bez, gem], mf.OpType.Add))
    return apply_mw99_dome_wrap(flat, r_horiz=72.0, r_vert=None, bridges=[(-28.0, 0.0, 12.0, 2.8, 12.0, "y"), (28.0, 0.0, 12.0, 2.8, 12.0, "y")], max_edge_mm=2.0)


# ===========================================================================
# C006 — CLORINDE (Fleur-Scroll Collar Clasp + Layered Diamond-Cage Pendant + Thigh Harness!)
# ===========================================================================
def clorinde_h01_fleur_collar_clasp() -> mf.Manifold:
    """Clorinde's sweeping Baroque Fleur-Scroll Throat Collar Clasp (`01_EZCosplay_Hardware_CloseUp.jpg` top-left)."""
    # Sweeping twin acanthus S-scroll wings (`84 mm` wide!) flanking central fleur crest
    wL_in = np.array([[-3.0, -8.0], [-14.0, -10.5], [-26.0, -4.0], [-36.0, 8.0], [-28.0, 16.5], [-16.0, 12.0]])
    wL_out = np.array([[-3.0, -14.5], [-16.5, -17.0], [-32.0, -7.5], [-42.5, 10.0], [-31.0, 22.0], [-14.0, 16.5]])
    p_w = prof_acanthus_blade(1.8, 1.8, lambda s: 8.4 * (1.0 - 0.30 * s), 0.45)
    wL = build_sculpted_ribbon_mm(wL_in, wL_out, p_w, n_s=110, n_u=34, z_base=-1.8, name="clo_wL")
    wR = build_sculpted_ribbon_mm(mirror_x(wL_in), mirror_x(wL_out), p_w, n_s=110, n_u=34, z_base=-1.85, name="clo_wR")
    # Central fleur spear + kite diamond bezel
    spear = make_orthogonal_4pt_star_mm(0.0, 2.0, 14.0, 24.0, 22.0, 5.8, 6.2, z_base=-1.95, z_skirt=2.4, z_valley=5.4, z_apex=9.8, name="clo_spear")
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 9.5, 13.0, 7.6, 10.6, 5.6, 7.8, z_base=-1.6, z_skirt=3.2, z_ridge=10.2, z_groove=4.8, name="clo_bez")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.2, 7.2, z_base=4.0, z_girdle=7.0, z_apex=12.0, name="clo_gem")
    m = clip_flat_back_mm(mf.Manifold.batch_boolean([wL, wR, spear, bez, gem], mf.OpType.Add))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])


def clorinde_h02_diamond_cage_pendant() -> mf.Manifold:
    """Clorinde's Long Layered Diamond-Cage Chest Pendant (`01_EZCosplay_Hardware_CloseUp.jpg` center, `96 mm` tall!)."""
    # Outer tall open hollow diamond frame (`38 x 86 mm`) with continuous C^2 zero-seam loop!
    c_L_out = np.array([[-1.6, 40.0], [-12.0, 18.0], [-19.5, 0.0], [-12.0, -22.0], [0.0, -44.0]])
    c_L_in = np.array([[-0.8, 33.0], [-8.0, 16.0], [-14.2, 0.0], [-8.0, -19.0], [0.0, -37.0]])
    cage = build_sculpted_ribbon_mm(mirror_loop_L_to_R(c_L_in), mirror_loop_L_to_R(c_L_out), prof_baroque_keel(2.0, 8.2, 0.50, 0.65, 0.45), n_s=180, n_u=36, z_base=-1.8, name="clo_cage")
    top_cap = make_faceted_diamond_gem_mm(0.0, 42.5, 5.4, 8.0, z_base=-1.7, z_girdle=4.4, z_apex=8.8, name="clo_cage_top")
    # Suspended inner sculpted spearhead anchored cleanly at top & bottom inside the open diamond cage!
    inner_sp = make_orthogonal_4pt_star_mm(0.0, -1.0, 10.5, 36.0, 38.0, 3.8, 5.2, z_base=-1.9, z_skirt=2.4, z_valley=5.0, z_apex=9.8, name="clo_inner_spear")
    center_gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.0, 8.8, z_base=3.8, z_girdle=7.0, z_apex=11.4, name="clo_cage_gem")
    # Top jump-ring lug
    lug = mf.Manifold.cylinder(3.4, 4.0, 4.0, circular_segments=28).translate([0.0, 50.0, 0.0]) - mf.Manifold.cylinder(5.0, 1.8, 1.8, circular_segments=24).translate([0.0, 50.0, -0.5])
    m = clip_flat_back_mm(mf.Manifold.batch_boolean([cage, top_cap, inner_sp, center_gem, lug], mf.OpType.Add))
    return add_flat_brooch_rig_mm(m, magnets_xy=[(0.0, 0.0, 6.2)], stitches_xy=[(0.0, -22.0)])


def clorinde_h03_thigh_harness_plate() -> mf.Manifold:
    """Clorinde's Curved Scalloped Thigh-Harness Buckle Shield (`01_EZCosplay_Hardware_CloseUp.jpg` bottom, MW_99 curved!)."""
    top_L = np.array([[-42.0, 10.0], [-24.0, 15.0], [-10.0, 18.0], [0.0, 23.0]])
    bot_L = np.array([[-42.0, -10.0], [-24.0, -15.0], [-10.0, -18.0], [0.0, -23.0]])
    plate = build_sculpted_ribbon_mm(mirror_loop_L_to_R(bot_L), mirror_loop_L_to_R(top_L), lambda s, u, w: 3.4 + 2.2 * np.power(np.maximum(0.0, 4 * u * (1 - u)), 0.6), n_s=130, n_u=34, z_base=-1.8, name="clo_th_base")
    rim_t = build_sculpted_ribbon_mm(mirror_loop_L_to_R(top_L - [0, 4.8]), mirror_loop_L_to_R(top_L), prof_baroque_keel(2.4, 8.0, 0.50, 0.65, 0.42), n_s=130, n_u=28, z_base=-1.6, name="clo_th_rt")
    rim_b = build_sculpted_ribbon_mm(mirror_loop_L_to_R(bot_L), mirror_loop_L_to_R(bot_L + [0, 4.8]), prof_baroque_keel(2.4, 8.0, 0.50, 0.65, 0.42), n_s=130, n_u=28, z_base=-1.65, name="clo_th_rb")
    bar = make_orthogonal_4pt_star_mm(0.0, 0.0, 14.0, 18.0, 18.0, 5.2, 5.2, z_base=-1.5, z_skirt=3.2, z_valley=6.0, z_apex=10.2, name="clo_th_star")
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean([plate, rim_t, rim_b, bar], mf.OpType.Add))
    return apply_mw99_dome_wrap(flat, r_horiz=72.0, r_vert=None, bridges=[(-22.0, 0.0, 12.0, 2.8, 12.0, "y"), (22.0, 0.0, 12.0, 2.8, 12.0, "y")], max_edge_mm=2.0)


# ===========================================================================
# C007 — NEUVILLETTE (Openwork Fleur Clasp + Heart-Shield Brooch + Split-V Tips + Shoe Armor!)
# ===========================================================================
def neuvillette_h01_openwork_fleur_clasp() -> mf.Manifold:
    """Neuvillette's Openwork Swept Fleur-de-Lis Cravat Clasp (`01_DokiSR_Hardware_4Panel_Highlight.jpg` bottom-left!)."""
    # Sweeping hollow double-arched fleur outer wings (`72 x 58 mm`)!
    arch_L_in = np.array([[-2.0, 18.0], [-14.0, 10.0], [-25.0, -4.0], [-22.0, -18.0], [-10.0, -21.0], [0.0, -15.0]])
    arch_L_out = np.array([[-2.0, 24.0], [-18.5, 14.5], [-33.0, -3.5], [-29.0, -23.0], [-11.5, -26.5], [0.0, -21.0]])
    arch = build_sculpted_ribbon_mm(mirror_loop_L_to_R(arch_L_in), mirror_loop_L_to_R(arch_L_out), prof_concave_fluted_band(2.0, 8.2, 8.6, 5.6), n_s=190, n_u=38, z_base=-1.8, name="neu_fleur_arch")
    # Tall sharp central fleur spear + recessed oval hydro gem bezel!
    spire = make_orthogonal_4pt_star_mm(0.0, 4.0, 18.0, 32.0, 24.0, 6.2, 6.8, z_base=-1.9, z_skirt=2.4, z_valley=5.6, z_apex=10.6, name="neu_fleur_spire")
    bez = make_beveled_diamond_bezel_mm(0.0, 2.0, 9.2, 12.4, 7.4, 10.0, 5.4, 7.4, z_base=-1.6, z_skirt=3.2, z_ridge=10.2, z_groove=4.8, name="neu_fleur_bez")
    gem = make_faceted_diamond_gem_mm(0.0, 2.0, 5.0, 6.8, z_base=4.0, z_girdle=7.0, z_apex=12.4, name="neu_fleur_gem")
    m = clip_flat_back_mm(mf.Manifold.batch_boolean([arch, spire, bez, gem], mf.OpType.Add))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])


def neuvillette_h02_heart_shield_fleur_brooch() -> mf.Manifold:
    """Neuvillette's Heart-Shield Fleur Lapel Brooch (`01_DokiSR_Hardware_4Panel_Highlight.jpg` bottom-right!)."""
    # Layered Gothic shield base (`44 x 52 mm`) + swept upper silver fleur horns + central teardrop cabochon!
    sh_L = np.array([[0.0, 20.0], [-14.0, 16.0], [-21.0, 2.0], [-14.0, -16.0], [0.0, -28.0]])
    shield = build_sculpted_ribbon_mm(sh_L, mirror_x(sh_L), lambda s, u, w: 3.4 + 3.4 * np.power(np.maximum(0.0, 4 * u * (1 - u)), 0.65), n_s=84, n_u=34, z_base=-1.9, name="neu_hs_base")
    # Swept fleur crown horns curving outward from center bezel!
    hL_in = np.array([[-2.5, -14.0], [-11.0, -4.0], [-15.0, 10.0], [-22.0, 18.0]])
    hL_out = np.array([[-4.5, -18.0], [-16.5, -5.0], [-21.5, 11.0], [-25.0, 23.0]])
    hL = build_sculpted_ribbon_mm(hL_in, hL_out, prof_acanthus_blade(2.2, 2.2, lambda s: 9.2 * (1.0 - 0.25 * s), 0.45), n_s=84, n_u=32, z_base=-1.6, name="neu_hs_hL")
    hR = build_sculpted_ribbon_mm(mirror_x(hL_in), mirror_x(hL_out), prof_acanthus_blade(2.2, 2.2, lambda s: 9.2 * (1.0 - 0.25 * s), 0.45), n_s=84, n_u=32, z_base=-1.65, name="neu_hs_hR")
    gem = make_domed_bead_mm(0.0, 1.0, 7.2, 10.8, z_base=2.6, z_foot=6.2, z_peak=11.6, n_ang=36, n_rad=14, name="neu_hs_gem")
    top_sp = make_faceted_diamond_gem_mm(0.0, 21.0, 5.2, 9.5, z_base=-1.5, z_girdle=5.2, z_apex=9.8, name="neu_hs_top")
    m = clip_flat_back_mm(mf.Manifold.batch_boolean([shield, hL, hR, gem, top_sp], mf.OpType.Add))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, -2.0), brooch_len=24.0, brooch_axis="y", magnets_xy=[(0.0, -2.0, 8.2)])


def neuvillette_h03_curved_shoe_heel_armor() -> mf.Manifold:
    """Neuvillette's Iconic Ornate Gold Heel-Cup & Vamp Scroll Shoe Armor (`02_DokiSR_FullSet_FlatLay.jpg`, MW_99 shoe-curved!)."""
    bot_L = np.array([[-46.0, -14.0], [-28.0, -16.0], [-12.0, -17.0], [0.0, -17.0]])
    top_L = np.array([[-46.0, 4.0], [-28.0, 12.0], [-14.0, 18.0], [0.0, 26.0]])
    shell = build_sculpted_ribbon_mm(mirror_loop_L_to_R(bot_L), mirror_loop_L_to_R(top_L), lambda s, u, w: 3.2 + 2.0 * np.power(np.maximum(0.0, 4 * u * (1 - u)), 0.55), n_s=130, n_u=34, z_base=-1.8, name="neu_shoe_base")
    # Sweeping raised baroque gold C-scroll relief across the curved heel shell!
    sc_L_in = np.array([[-38.0, -4.0], [-26.0, 6.0], [-14.0, 10.0], [-8.0, 0.0], [-16.0, -9.0]])
    sc_L_out = np.array([[-42.0, -6.0], [-29.0, 10.5], [-13.0, 15.5], [-3.5, 0.5], [-16.0, -13.5]])
    sL = build_sculpted_ribbon_mm(sc_L_in, sc_L_out, prof_baroque_keel(2.4, 8.2, 0.50, 0.65, 0.42), n_s=90, n_u=28, z_base=-1.6, name="neu_shoe_sL")
    sR = build_sculpted_ribbon_mm(mirror_x(sc_L_in), mirror_x(sc_L_out), prof_baroque_keel(2.4, 8.2, 0.50, 0.65, 0.42), n_s=90, n_u=28, z_base=-1.65, name="neu_shoe_sR")
    gem = make_domed_bead_mm(0.0, -2.0, 6.5, 9.0, z_base=2.2, z_foot=5.2, z_peak=9.8, name="neu_shoe_gem")
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean([shell, sL, sR, gem], mf.OpType.Add))
    return apply_mw99_dome_wrap(flat, r_horiz=34.0, r_vert=None, bridges=None, max_edge_mm=1.8)


# ===========================================================================
# C008 — COLUMBINA (Curved Lunar Star-Crown Medallion + 6-Pt Moon Hairpin + Lattice Tiara!)
# ===========================================================================
def columbina_h01_lunar_wing_medallion() -> mf.Manifold:
    """Columbina's Curved Wing-Center 6-Point Lunar Sunburst & Crescent Medallion (`01_DokiSR_Welkin_Hardware.jpg`, MW_99 curved!)."""
    # Sweeping open crescent cradle (`R = 26 mm`) + crisp 6-point lunar sunburst + center moonstone cabochon!
    cr_L_in = np.array([[-21.0, 14.0], [-20.5, 0.0], [-14.0, -14.0], [0.0, -19.5]])
    cr_L_out = np.array([[-23.5, 16.5], [-26.5, -1.0], [-18.5, -19.5], [0.0, -26.5]])
    cres = build_sculpted_ribbon_mm(mirror_loop_L_to_R(cr_L_in), mirror_loop_L_to_R(cr_L_out), prof_concave_fluted_band(2.0, 7.8, 8.2, 5.2), n_s=150, n_u=36, z_base=-1.8, name="col_cres")
    star6 = make_radial_star_mm(0.0, 2.0, n_points=6, r_outer_even=25.0, r_outer_odd=18.5, r_valley=8.8, z_base=-1.9, z_skirt=2.4, z_valley=5.4, z_apex=10.2, name="col_star6")
    moon = make_domed_bead_mm(0.0, 2.0, 8.0, 8.0, z_base=3.0, z_foot=6.2, z_peak=11.4, n_ang=40, n_rad=14, name="col_moon")
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean([cres, star6, moon], mf.OpType.Add))
    return apply_mw99_dome_wrap(flat, r_horiz=82.0, r_vert=110.0, bridges=[(0.0, 2.0, 10.4, 2.6, 12.0, "y")], max_edge_mm=1.8)


def columbina_h02_lunar_crescent_hairpin() -> mf.Manifold:
    """Columbina's Pierced Crescent & 6-Point Lunar Star Hairpin (`01_DokiSR_Welkin_Hardware.jpg` top-left inset!)."""
    cr_L_in = np.array([[-13.5, 11.0], [-13.0, 0.0], [-9.0, -9.5], [0.0, -13.0]])
    cr_L_out = np.array([[-15.5, 13.0], [-18.0, -0.5], [-12.5, -13.5], [0.0, -18.2]])
    cres = build_sculpted_ribbon_mm(mirror_loop_L_to_R(cr_L_in), mirror_loop_L_to_R(cr_L_out), prof_baroque_keel(1.8, 7.4, 0.50, 0.65, 0.42), n_s=130, n_u=32, z_base=-1.7, name="col_hp_cr")
    star = make_radial_star_mm(0.0, 1.5, n_points=6, r_outer_even=16.5, r_outer_odd=11.5, r_valley=5.6, z_base=-1.8, z_skirt=2.0, z_valley=4.6, z_apex=8.8, name="col_hp_st")
    bead = make_domed_bead_mm(0.0, 1.5, 4.4, 4.4, z_base=2.5, z_foot=5.2, z_peak=9.6, name="col_hp_bd")
    m = clip_flat_back_mm(mf.Manifold.batch_boolean([cres, star, bead], mf.OpType.Add))
    return add_flat_brooch_rig_mm(m, hair_clip_xy=(0.0, 0.0))


def columbina_h03_curved_lattice_tiara() -> mf.Manifold:
    """Columbina's MW_99 Head-Curved Openwork Triple-Arch Forehead Lattice Veil Tiara!"""
    # Continuous arched lower band + triple baroque pierced arches + central lunar star peak!
    band_L_in = np.array([[-70.0, -4.0], [-45.0, -5.0], [-20.0, -6.0], [0.0, -6.5]])
    band_L_out = np.array([[-70.0, 1.5], [-45.0, 1.0], [-20.0, 0.5], [0.0, 0.5]])
    band = build_sculpted_ribbon_mm(mirror_loop_L_to_R(band_L_in), mirror_loop_L_to_R(band_L_out), prof_baroque_keel(2.0, 6.8, 0.50, 0.65, 0.40), n_s=160, n_u=30, z_base=-1.8, name="col_t_band")
    # Sweeping gothic upper crown arches forming true open daylight windows!
    a1_L_in = np.array([[-64.0, -1.0], [-48.0, 12.0], [-30.0, 10.0], [-18.0, -1.0]])
    a1_L_out = np.array([[-66.5, 1.0], [-48.0, 17.5], [-29.0, 15.5], [-15.0, 1.5]])
    a1L = build_sculpted_ribbon_mm(a1_L_in, a1_L_out, prof_baroque_keel(1.8, 7.2, 0.50, 0.65, 0.42), n_s=90, n_u=28, z_base=-1.7, name="col_t_a1L")
    a1R = build_sculpted_ribbon_mm(mirror_x(a1_L_in), mirror_x(a1_L_out), prof_baroque_keel(1.8, 7.2, 0.50, 0.65, 0.42), n_s=90, n_u=28, z_base=-1.75, name="col_t_a1R")
    ca_L_in = np.array([[-18.0, -1.0], [-12.0, 16.0], [0.0, 26.0]])
    ca_L_out = np.array([[-21.5, 0.5], [-15.5, 20.0], [0.0, 32.0]])
    ca = build_sculpted_ribbon_mm(mirror_loop_L_to_R(ca_L_in), mirror_loop_L_to_R(ca_L_out), prof_baroque_keel(2.0, 8.2, 0.50, 0.65, 0.42), n_s=120, n_u=32, z_base=-1.65, name="col_t_ca")
    peak_st = make_orthogonal_4pt_star_mm(0.0, 14.0, 10.5, 15.5, 14.0, 4.0, 4.2, z_base=-1.6, z_skirt=2.4, z_valley=5.0, z_apex=9.4, name="col_t_star")
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean([band, a1L, a1R, ca, peak_st], mf.OpType.Add))
    return apply_mw99_dome_wrap(flat, r_horiz=78.0, r_vert=125.0, bridges=[(-44.0, -2.0, 10.4, 2.5, 10.0, "y"), (0.0, 0.0, 10.4, 2.5, 11.0, "y"), (44.0, -2.0, 10.4, 2.5, 10.0, "y")], max_edge_mm=1.8)


def main():
    only = set(sys.argv[1:])

    jobs = [
        ("C003", "#DCB450", ["P02", "P03", "P04", "P05", "P09"], [
            {"id": "H01a", "slug": "Furina_StarScroll_Bow_Brooch_Flat_Rigged", "qty": 1, "curved": False, "needs_supports": False,
             "zone": "Center Back Waist Bow (Hero)", "mount": "MW_99 Flat Z=0 (0 supports): 28mm brooch bay + dual Ø8mm magnets + 3 stitch tunnels",
             "builder": lambda: furina_h1_flat_rig(build_furina_hero1_flat_v3())},
            {"id": "H01b", "slug": "Furina_StarScroll_Bow_Brooch_Curved_MW99", "qty": 1, "curved": True, "needs_supports": True, "optional_clean": True,
             "zone": "Back Waist Bow (Curved Alt)", "mount": "MW_99 2-Axis Dome Wrap (R=135/230mm) + twin diamond-roof bridges + 4 eyelets",
             "builder": lambda: furina_h1_curved(build_furina_hero1_flat_v3())},
            {"id": "H02", "slug": "Furina_Pierced_TopHat_Crown_Spike", "qty": 5, "curved": False, "needs_supports": False,
             "zone": "Mini Top Hat Crown Rim", "mount": "Dead-flat Z=0 (0 supports): Ø6mm magnet + flush stitch tunnel",
             "builder": furina_h02_hat_crown_spike},
            {"id": "H03", "slug": "Furina_HatBow_Winged_Teardrop_Clasp", "qty": 1, "curved": False, "needs_supports": False,
             "zone": "Top Hat Front Bow Center", "mount": "Dead-flat Z=0: 24mm brooch bay + Ø8mm magnet",
             "builder": furina_h03_hat_bow_winged_teardrop},
            {"id": "H04", "slug": "Furina_Jabot_HydroWave_Teardrop_Brooch", "qty": 1, "curved": False, "needs_supports": False,
             "zone": "Front Chest Jabot / Cravat", "mount": "Dead-flat Z=0: 28mm brooch bay + Ø8mm magnet + twin stitch tunnels",
             "builder": furina_h04_jabot_teardrop_brooch},
        ]),
        ("C004", "#9E282E", ["P01", "P02", "P03", "P05"], [
            {"id": "H01", "slug": "Arlecchino_8Blade_CrimsonX_Chest_Brooch", "qty": 1, "curved": False, "needs_supports": False,
             "zone": "Center Chest / Throat Cravat", "mount": "Dead-flat Z=0 (0 supports): 28mm brooch bay + Ø8mm magnet + twin stitch tunnels",
             "builder": arlecchino_h01_crimson_x_chest_brooch},
            {"id": "H02", "slug": "Arlecchino_SplitCross_XBlade_Hairpin", "qty": 2, "curved": False, "needs_supports": False,
             "zone": "Side Hair / Bangs", "mount": "Dead-flat Z=0: recessed MW_66 hair-clip tunnel",
             "builder": arlecchino_h02_split_cross_hairpin},
            {"id": "H03", "slug": "Arlecchino_Horned_CrimsonGem_Cuff_Medallion", "qty": 2, "curved": False, "needs_supports": False,
             "zone": "Cuffs / Collar Lapels", "mount": "Dead-flat Z=0: Ø8mm magnet + stitch tunnel",
             "builder": arlecchino_h03_horned_cuff_medallion},
        ]),
        ("C005", "#DCB252", ["P01", "P02", "P03", "P04", "P05"], [
            {"id": "H01", "slug": "Navia_8Spoke_Filigree_ShipWheel_Medallion", "qty": 2, "curved": False, "needs_supports": False,
             "zone": "Hat & Skirt / Sash Centerpieces", "mount": "Dead-flat Z=0 (0 supports): 28mm brooch bay + Ø8mm magnet",
             "builder": navia_h01_8spoke_ship_wheel},
            {"id": "H02", "slug": "Navia_Square_Baroque_Filigree_Gem_Brooch", "qty": 2, "curved": False, "needs_supports": False,
             "zone": "Chest Bow & Waist Apron", "mount": "Dead-flat Z=0: 24mm brooch bay + Ø8mm magnet + bottom drop bail",
             "builder": navia_h02_square_filigree_brooch},
            {"id": "H03", "slug": "Navia_BaroqueScroll_Curved_Cuff_Arch", "qty": 2, "curved": True, "needs_supports": True,
             "zone": "Thigh Garters / Cuffs", "mount": "MW_99 Limb-Curved (R=72mm) + twin 12mm diamond-roof strap bridges + 4 eyelets",
             "builder": navia_h03_baroque_curved_cuff},
        ]),
        ("C006", "#D4B058", ["P02", "P03", "P06"], [
            {"id": "H01", "slug": "Clorinde_Baroque_FleurScroll_Collar_Clasp", "qty": 1, "curved": False, "needs_supports": False,
             "zone": "Throat Cravat Collar", "mount": "Dead-flat Z=0: 28mm brooch bay + Ø8mm magnet",
             "builder": clorinde_h01_fleur_collar_clasp},
            {"id": "H02", "slug": "Clorinde_Layered_DiamondCage_Chest_Pendant", "qty": 1, "curved": False, "needs_supports": False,
             "zone": "Center Chest Drop", "mount": "Top jump-ring lug + Ø6mm magnet + stitch tunnel",
             "builder": clorinde_h02_diamond_cage_pendant},
            {"id": "H03", "slug": "Clorinde_Scalloped_ThighHarness_Curved", "qty": 2, "curved": True, "needs_supports": True,
             "zone": "Upper Thigh Garters", "mount": "MW_99 Thigh-Curved (R=72mm) + twin diamond-roof bridges + 4 eyelets",
             "builder": clorinde_h03_thigh_harness_plate},
        ]),
        ("C007", "#C8D0E0", ["P01", "P03", "P06"], [
            {"id": "H01", "slug": "Neuvillette_Openwork_FleurDeLis_Cravat_Clasp", "qty": 1, "curved": False, "needs_supports": False,
             "zone": "Center Throat Cravat", "mount": "Dead-flat Z=0: 28mm brooch bay + Ø8mm magnet",
             "builder": neuvillette_h01_openwork_fleur_clasp},
            {"id": "H02", "slug": "Neuvillette_HeartShield_Fleur_Lapel_Brooch", "qty": 1, "curved": False, "needs_supports": False,
             "zone": "Upper Chest / Cape Clasp", "mount": "Dead-flat Z=0: 24mm brooch bay + Ø8mm magnet",
             "builder": neuvillette_h02_heart_shield_fleur_brooch},
            {"id": "H03", "slug": "Neuvillette_Baroque_HeelCup_Shoe_Armor_Curved", "qty": 2, "curved": True, "needs_supports": True,
             "zone": "Dress Shoe Heels (L & R)", "mount": "MW_99 Shoe-Curved (R=34mm) smooth concave glue back",
             "builder": neuvillette_h03_curved_shoe_heel_armor},
        ]),
        ("C008", "#D0D4E4", ["P01", "P02", "P04"], [
            {"id": "H01", "slug": "Columbina_Lunar_WingCenter_Star_Medallion_Curved", "qty": 1, "curved": True, "needs_supports": True,
             "zone": "Back-of-Head Wing Center", "mount": "MW_99 Head-Curved (R=82/110mm) + hidden diamond-roof bridge + 2 eyelets",
             "builder": columbina_h01_lunar_wing_medallion},
            {"id": "H02", "slug": "Columbina_Pierced_Lunar_Crescent_Star_Hairpin", "qty": 2, "curved": False, "needs_supports": False,
             "zone": "Side Hair / Veil Pins", "mount": "Dead-flat Z=0: recessed MW_66 hair-clip tunnel",
             "builder": columbina_h02_lunar_crescent_hairpin},
            {"id": "H03", "slug": "Columbina_Openwork_Lattice_Veil_Tiara_Curved", "qty": 1, "curved": True, "needs_supports": True,
             "zone": "Forehead Veil Band", "mount": "MW_99 Forehead-Curved (R=78/125mm) + 3 hidden diamond-roof bridges + 6 eyelets",
             "builder": columbina_h03_curved_lattice_tiara},
        ]),
    ]

    for code, col, reps, heroes in jobs:
        if only and code not in only:
            continue
        upgrade_character_heroes(code, heroes, replaces_ids=reps, hero_color=col, rebuild_3mf=True, render_proof=True)
    print("\nHERO BATCH 1 (C003-C008) COMPLETE!")


if __name__ == "__main__":
    main()
