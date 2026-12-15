#!/usr/bin/env python3
"""
MW_100 Phase 1 — Bespoke Orthographic Sculpted Hero Batch 3 (`C015`–`C020`:
Kaedehara Kazuha, Yelan, Tartaglia/Childe, Eula, Mona, and Klee).
100% orthographic symmetry (ZERO oblique skew!), high-res C^2 ribbons, concave flutes,
deep bezels, anatomical curved wraps, verified .3mf rebuilds & Blender 5.2 proofs!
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


def _circle_ring_pts(r_in: float, r_out: float, n: int = 96, cx: float = 0.0, cy: float = 0.0):
    ang = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False)
    ca, sa = np.cos(ang), np.sin(ang)
    return np.column_stack([cx + r_in * ca, cy + r_in * sa]), np.column_stack([cx + r_out * ca, cy + r_out * sa])


def _rot_pts(pts: np.ndarray, deg: float, cy_off: float = 0.0) -> np.ndarray:
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    x = pts[:, 0]
    y = pts[:, 1] - cy_off
    return np.column_stack([c * x - s * y, s * x + c * y + cy_off])


# ===========================================================================
# C015 — KAEDEHARA KAZUHA (3-Tier Samurai Sode Armor + 7-Lobe Maple Leaf + Crescent Clasp!)
# ===========================================================================
def kazuha_h01_3tier_sode_shoulder_armor() -> mf.Manifold:
    """Kazuha's Curved 3-Tier Layered Samurai Sode Shoulder Armor + Top Gold Crest Crown (`04_kazuha_sode_shoulder_armor.jpg`)."""
    parts = []
    # 3 stepped horizontal overlapping curved lames (`106 x 104 mm` flat arc)
    tiers = [(42.0, 14.0, 48.0, 50.0, 6.2), (17.0, -13.0, 50.0, 52.0, 7.0), (-10.0, -42.0, 52.0, 54.0, 7.8)]
    for i, (yt, yb, wt, wb, zp) in enumerate(tiers):
        L_p = np.array([[-wt, yt], [-0.5 * (wt + wb), 0.5 * (yt + yb)], [-wb, yb]])
        parts.append(build_sculpted_ribbon_mm(L_p, mirror_x(L_p), lambda s, u, w, zp=zp: 3.4 + (zp - 3.4) * (0.55 + 0.45 * s) * np.power(np.maximum(0.0, 4 * u * (1 - u)), 0.35), n_s=44, n_u=44, z_base=-1.8 - 0.05 * i, name=f"kz_lame_{i}"))
        bar_b = np.array([[-wb, yb], [0.0, yb - 1.5]])
        bar_t = np.array([[-wb + 0.5, yb + 4.8], [0.0, yb + 3.3]])
        parts.append(build_sculpted_ribbon_mm(mirror_loop_L_to_R(bar_b), mirror_loop_L_to_R(bar_t), prof_baroque_keel(3.2, zp + 2.2, 0.50, 0.65, 0.42), n_s=90, n_u=24, z_base=-1.5, name=f"kz_trim_{i}"))
    # Top arched gold samurai crest crown crowning the top lame!
    cr_L_in = np.array([[-48.0, 38.0], [-28.0, 43.0], [-10.0, 48.0], [0.0, 52.0]])
    cr_L_out = np.array([[-52.0, 45.0], [-30.0, 52.0], [-12.0, 57.0], [0.0, 63.0]])
    parts.append(build_sculpted_ribbon_mm(mirror_loop_L_to_R(cr_L_in), mirror_loop_L_to_R(cr_L_out), prof_concave_fluted_band(2.4, 8.6, 9.2, 6.0), n_s=130, n_u=32, z_base=-1.6, name="kz_crown"))
    parts.append(make_faceted_diamond_gem_mm(0.0, 53.0, 6.2, 8.8, z_base=2.2, z_girdle=6.4, z_apex=10.8, name="kz_topgem"))
    # Twin vertical Samurai cord-lacing ribs
    for lx in (-26.0, 26.0):
        stL = np.array([[lx - 2.6, 44.0], [lx - 2.6, 0.0], [lx - 2.6, -40.0]])
        stR = np.array([[lx + 2.6, 44.0], [lx + 2.6, 0.0], [lx + 2.6, -40.0]])
        parts.append(build_sculpted_ribbon_mm(stL, stR, prof_baroque_keel(3.6, 9.2, 0.50, 0.65, 0.35), n_s=56, n_u=18, z_base=1.6, name=f"kz_lace_{lx}"))
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean(parts, mf.OpType.Add))
    return apply_mw99_dome_wrap(flat, r_horiz=68.0, r_vert=None, bridges=[(-24.0, 14.0, 14.0, 2.8, 12.0, "y"), (24.0, 14.0, 14.0, 2.8, 12.0, "y")], max_edge_mm=2.0)


def kazuha_h02_japanese_maple_leaf_clasp() -> mf.Manifold:
    """Kazuha's Authentic 7-Lobe Serrated Japanese Maple Leaf Sash Clasp (`02_kazuha_maple_shoulder_callouts.jpg`, `62 x 66 mm`!)."""
    parts = []
    # 7 radial sculpted acanthus-veined Acer palmatum lobes (center tall lobe + 3 symmetric pairs at ±44°, ±86°, ±124°!)
    lobe_defs = [
        (0.0, 34.0, 7.6),
        (42.0, 28.0, 6.6), (-42.0, 28.0, 6.6),
        (86.0, 23.0, 5.8), (-86.0, 23.0, 5.8),
        (124.0, 15.0, 4.4), (-124.0, 15.0, 4.4),
    ]
    for i, (ang, length, hw) in enumerate(lobe_defs):
        # Tapered serrated palmate leaf blade profile!
        lL = np.array([[-0.35 * hw, 0.0], [-0.92 * hw, 0.38 * length], [-0.72 * hw, 0.52 * length], [-0.88 * hw, 0.66 * length], [-0.40 * hw, 0.85 * length], [-0.3, length]])
        lR = mirror_x(lL)
        parts.append(build_sculpted_ribbon_mm(_rot_pts(lL, ang), _rot_pts(lR, ang), prof_baroque_keel(1.8, lambda s: 6.4 + 2.0 * math.sin(s * math.pi) - 2.4 * s, 0.50, 0.65, 0.48), n_s=52, n_u=24, z_base=-1.7 - 0.02 * i, min_tip_w_mm=0.8, name=f"kz_ml_{i}"))
    # Graceful curved petiole stem descending from center hub!
    stL = np.array([[-2.0, 4.0], [-1.8, -10.0], [-2.4, -24.0], [-3.2, -30.0]])
    stR = np.array([[2.0, 4.0], [1.8, -10.0], [1.2, -24.0], [0.2, -30.0]])
    parts.append(build_sculpted_ribbon_mm(stL, stR, prof_baroque_keel(1.8, 5.8, 0.50, 0.65, 0.35), n_s=44, n_u=18, z_base=-1.6, name="kz_mstem"))
    # Central leaf palm hub tying all 7 veins smoothly together
    parts.append(make_domed_bead_mm(0.0, 2.0, 8.2, 8.2, z_base=-1.8, z_foot=3.2, z_peak=8.4, name="kz_mhub"))
    m = clip_flat_back_mm(mf.Manifold.batch_boolean(parts, mf.OpType.Add))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 4.0), brooch_len=24.0, brooch_axis="x", magnets_xy=[(0.0, 4.0, 8.2)])


def kazuha_h03_crescent_collar_clasp() -> mf.Manifold:
    """Kazuha's Iconic Left-Collarbone Curved Gold Crescent Clasp with Inner Disk Notch (`03_kazuha_crescent_yprong_buckle.jpg`)."""
    cL_in = np.array([[-11.0, 22.0], [-15.0, 6.0], [-11.5, -10.0], [0.0, -15.5]])
    cL_out = np.array([[-14.5, 25.5], [-26.5, 5.0], [-21.5, -17.0], [0.0, -25.5]])
    cres = build_sculpted_ribbon_mm(mirror_loop_L_to_R(cL_in), mirror_loop_L_to_R(cL_out), prof_concave_fluted_band(2.0, 8.0, 8.6, 5.4), n_s=160, n_u=36, z_base=-1.8, name="kz_cres")
    disk = make_domed_bead_mm(0.0, -8.5, 8.5, 8.5, z_base=-1.7, z_foot=3.0, z_peak=8.2, name="kz_cdisk")
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean([cres, disk], mf.OpType.Add))
    return apply_mw99_dome_wrap(flat, r_horiz=78.0, r_vert=120.0, bridges=[(0.0, -12.0, 10.4, 2.6, 11.0, "x")], max_edge_mm=1.8)


# ===========================================================================
# C016 — YELAN (EXACT Double-Rim Pearl-Channel Split Wrist Cuff + Rolled-Cone Earring!)
# ===========================================================================
def yelan_h01_pearl_channel_wrist_cuff() -> mf.Manifold:
    """Yelan's Iconic Double-Rim Sculpted Pearl-Row Split Wrist Cuff (`01_yelan_cuff_bangle_earrings_flatlay.jpg`!)."""
    # Build flat curved strip (`152 x 26 mm`) with twin bold rolled edge rims + recessed center trough holding 13 sculpted half-pearls, then wrap 275 deg around wrist R=31mm!
    R_WRIST = 31.5
    arc_half = 76.0  # ~276 deg ergonomic open split wrist cuff (leaving comfortable ~24mm slip gap!)
    base_L = np.array([[-arc_half, -13.0], [0.0, -13.0]])
    base_R = np.array([[-arc_half, 13.0], [0.0, 13.0]])
    # Recessed pearl-bed strip + raised twin rolled borders using prof_concave_fluted_band!
    cuff_flat = build_sculpted_ribbon_mm(
        mirror_loop_L_to_R(base_L), mirror_loop_L_to_R(base_R),
        prof_concave_fluted_band(2.0, 7.6, 7.6, 3.6, u_val=0.50),
        n_s=150, n_u=44, z_base=-1.6, uniform_u=True, name="yel_cuff_band",
    )
    # 13 plump sculpted half-pearls nestled dead-center down the recessed pearl channel!
    parts = [cuff_flat]
    for px in np.linspace(-66.0, 66.0, 13):
        parts.append(make_domed_bead_mm(float(px), 0.0, 5.2, 5.2, z_base=1.2, z_foot=3.4, z_peak=8.8, n_ang=28, n_rad=10, name=f"yel_p_{px:.0f}"))
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean(parts, mf.OpType.Add))
    # Wrap 276° around wrist cylinder (R_h = 31.5mm) & stand upright on flat side edge (`0` supports!!)
    wrapped = apply_mw99_dome_wrap(flat, r_horiz=R_WRIST, r_vert=None, bridges=None, max_edge_mm=2.0)
    # Rotate 90° around X so the open split-cuff rests flat on its 26mm rim edge -> prints 100% support-free!
    return wrapped.rotate([90.0, 0.0, 0.0])


def yelan_h02_rolled_cone_earring() -> mf.Manifold:
    """Yelan's Tapered Rolled-Cone Earring with Faceted Elongated Lozenge Gem Drop (`02_yelan_conical_earrings_closeup.jpg`)."""
    # Tapered beveled cone body (`Y = +16 .. -14 mm`) + angled overlapping lip + faceted kite drop (`Y = -14 .. -32 mm`)!
    cL = np.array([[-2.2, 16.0], [-4.2, 4.0], [-6.6, -12.0], [-5.2, -16.0]])
    cR = np.array([[2.2, 16.0], [4.2, 4.0], [6.6, -12.0], [5.8, -14.0]])
    cone = build_sculpted_ribbon_mm(cL, cR, prof_baroque_keel(1.8, lambda s: 5.4 + 3.4 * s, 0.50, 0.65, 0.25), n_s=64, n_u=30, z_base=-1.6, name="yel_econe")
    gem = make_faceted_diamond_gem_mm(0.0, -21.5, 4.8, 10.5, z_base=-1.5, z_girdle=3.4, z_apex=7.4, name="yel_egem")
    lug = mf.Manifold.cylinder(3.2, 3.6, 3.6, circular_segments=24).translate([0.0, 17.5, 0.0]) - mf.Manifold.cylinder(5.0, 1.6, 1.6, circular_segments=20).translate([0.0, 17.5, -0.5])
    return clip_flat_back_mm(mf.Manifold.batch_boolean([cone, gem, lug], mf.OpType.Add))


# ===========================================================================
# C017 — TARTAGLIA / CHILDE (EXACT Curved Fatui Side-Head Mask + Rib Armor + Placket Clasps!)
# ===========================================================================
def tartaglia_h01_fatui_side_mask(with_rig: bool = True) -> mf.Manifold:
    """
    Tartaglia's ICONIC Curved Fatui Harbinger Side-Head Mask (`02_tartaglia_fatui_mask_closeup.jpg`!):
      - Sweeping tall razor crown spire (`148 mm` tall × `108 mm` arc width)
      - True open inverted keyhole forehead emblem + raised gold flame rim inlay!
      - Swept outer fox-ear side fins + sculpted faceted brow/nose/cheek ridges!
      - Crisp angled crescent fox-eye slits!
      - Wrapped onto adult temple/crown dome (`R_h = 78 mm, R_v = 135 mm`) with hidden diamond-roof bridges!
    """
    # Smooth monotonic face shell (`Y: +74 .. -72 mm`, ZERO fold-backs!) + separate swept fox-ear fins!
    m_L_out = np.array([
        [0.0, 74.0],       # Tall sweeping Fatui crown spire!
        [-14.0, 48.0],
        [-36.0, 26.0],
        [-48.0, 6.0],      # Wide cheekbone sweep
        [-42.0, -20.0],    # Tapered sculpted jaw
        [-22.0, -48.0],
        [0.0, -72.0],      # Razor pointed chin!
    ])
    shell = build_sculpted_ribbon_mm(
        m_L_out, mirror_x(m_L_out),
        lambda s, u, w: 3.4 + 4.8 * np.power(np.maximum(0.0, 4 * u * (1 - u)), 0.72) + 2.4 * np.exp(-0.5 * ((u - 0.5) / 0.14) ** 2) * (1.0 - 0.4 * s),
        n_s=130, n_u=48, z_base=-2.0, name="ch_mask_shell",
    )
    # Dramatic swept crimson fox-ear side fins rising cleanly from cheekbones!
    ear_in = np.array([[-26.0, 18.0], [-38.0, 32.0], [-42.0, 52.0]])
    ear_out = np.array([[-42.0, 12.0], [-54.0, 28.0], [-48.0, 56.0]])
    earL = build_sculpted_ribbon_mm(ear_in, ear_out, prof_acanthus_blade(2.2, 2.2, lambda s: 9.2 * (1.0 - 0.30 * s), 0.46), n_s=72, n_u=28, z_base=-1.9, name="ch_earL")
    earR = build_sculpted_ribbon_mm(mirror_x(ear_in), mirror_x(ear_out), prof_acanthus_blade(2.2, 2.2, lambda s: 9.2 * (1.0 - 0.30 * s), 0.46), n_s=72, n_u=28, z_base=-1.95, name="ch_earR")
    # Sculpted raised gold nose-bridge & brow-flame ridges!
    br_L_in = np.array([[-3.5, 48.0], [-14.0, 22.0], [-36.0, 14.0], [-44.0, 24.0]])
    br_L_out = np.array([[-7.0, 50.0], [-19.0, 26.0], [-40.0, 20.0], [-49.0, 30.0]])
    brL = build_sculpted_ribbon_mm(br_L_in, br_L_out, prof_baroque_keel(4.2, 10.6, 0.50, 0.65, 0.48), n_s=84, n_u=26, z_base=1.8, name="ch_browL")
    brR = build_sculpted_ribbon_mm(mirror_x(br_L_in), mirror_x(br_L_out), prof_baroque_keel(4.2, 10.6, 0.50, 0.65, 0.48), n_s=84, n_u=26, z_base=1.8, name="ch_browR")
    # Raised golden inverted-keyhole forehead frame (`Y = +12 .. +44 mm`)!
    kh_in = np.array([[-1.6, 42.0], [-7.5, 29.0], [-5.2, 18.0], [0.0, 15.0]])
    kh_out = np.array([[-4.5, 45.0], [-12.0, 29.0], [-9.2, 16.0], [0.0, 11.5]])
    kh_rim = build_sculpted_ribbon_mm(mirror_loop_L_to_R(kh_in), mirror_loop_L_to_R(kh_out), prof_baroque_keel(4.4, 11.4, 0.50, 0.65, 0.45), n_s=110, n_u=26, z_base=2.0, name="ch_kh_rim")
    # Center raised diamond spire on forehead
    fore_gem = make_faceted_diamond_gem_mm(0.0, 52.0, 4.4, 10.0, z_base=3.0, z_girdle=7.8, z_apex=12.4, name="ch_fgem")

    # Carve dramatic angled crescent fox-eye slits (strict CCW polygon!) + inverted keyhole cutout!
    eye_r_poly = [[10.5, 0.0], [26.0, -4.5], [38.0, 6.5], [26.0, 10.5]]
    eye_r = mf.Manifold.extrude(mf.CrossSection([eye_r_poly]), 28.0).translate([0.0, 0.0, -4.0])
    eye_l = eye_r.mirror([1.0, 0.0, 0.0])
    kh_cut = mf.Manifold.cylinder(28.0, 5.2, 5.2, circular_segments=28).translate([0.0, 26.0, -4.0])
    body = mf.Manifold.batch_boolean([shell, earL, earR, brL, brR, kh_rim, fore_gem], mf.OpType.Add) - (eye_r + eye_l + kh_cut)
    flat = clip_flat_back_mm(body)
    bridges = [(0.0, 4.0, 10.4, 2.6, 12.0, "y"), (0.0, -34.0, 10.4, 2.6, 12.0, "y")] if with_rig else None
    return apply_mw99_dome_wrap(flat, r_horiz=78.0, r_vert=145.0, bridges=bridges, max_edge_mm=2.0)


def tartaglia_h02_double_diamond_placket_clasp() -> mf.Manifold:
    """Tartaglia's Silver Double-Diamond Cutout Jacket Placket Clasp (`03_tartaglia_chest_placket_clasps.jpg`, `62 x 24 mm`)."""
    def _d(cx):
        do = np.array([[cx, 12.0], [cx - 17.5, 0.0], [cx, -12.0], [cx + 17.5, 0.0]])
        di = np.array([[cx, 6.2], [cx - 10.2, 0.0], [cx, -6.2], [cx + 10.2, 0.0]])
        sub = lambda pts: np.asarray([(1 - j / 10) * pts[i] + (j / 10) * pts[(i + 1) % 4] for i in range(4) for j in range(10)], dtype=np.float64)
        return build_closed_ring_ribbon_mm(sub(di), sub(do), prof_baroque_keel(1.8, 6.8, 0.50, 0.65, 0.45), n_u=26, z_base=-1.6, name=f"ch_pl_{cx}")
    center = make_faceted_diamond_gem_mm(0.0, 0.0, 6.2, 5.2, z_base=-1.5, z_girdle=4.2, z_apex=7.6, name="ch_plc")
    m = clip_flat_back_mm(mf.Manifold.batch_boolean([_d(-13.5), _d(13.5), center], mf.OpType.Add))
    return add_flat_brooch_rig_mm(m, stitches_xy=[(-13.5, 9.0), (13.5, 9.0)])


# ===========================================================================
# C018 — EULA (Winged Necktie Sword Brooch + Curved Lawrence Wing Hip Crest + 2-Tier Star!)
# ===========================================================================
def eula_h01_winged_necktie_sword_brooch() -> mf.Manifold:
    """Eula's Silver Winged Crossguard Necktie Sword Brooch (`02_eula_necktie_sword_brooch.jpg`, `42 x 80 mm`!)."""
    # Tapered fuller-grooved sword blade (`Y = +12 .. -46 mm`)
    bl_L = np.array([[-4.6, 12.0], [-4.2, -16.0], [-3.0, -34.0], [-0.4, -46.0]])
    blade = build_sculpted_ribbon_mm(bl_L, mirror_x(bl_L), prof_baroque_keel(1.8, lambda s: 7.4 * (1.0 - 0.35 * s), 0.50, 0.65, 0.55), n_s=72, n_u=26, z_base=-1.8, min_tip_w_mm=0.9, name="eu_blade")
    # Sweeping curved twin-wing crossguard (`±22 mm` wide!)
    gL_in = np.array([[-3.5, 11.0], [-14.0, 14.5], [-21.5, 22.0]])
    gL_out = np.array([[-4.5, 4.5], [-17.5, 8.5], [-24.5, 20.5]])
    gL = build_sculpted_ribbon_mm(gL_in, gL_out, prof_acanthus_blade(1.8, 1.8, lambda s: 8.2 * (1.0 - 0.25 * s), 0.45), n_s=64, n_u=26, z_base=-1.7, name="eu_gL")
    gR = build_sculpted_ribbon_mm(mirror_x(gL_in), mirror_x(gL_out), prof_acanthus_blade(1.8, 1.8, lambda s: 8.2 * (1.0 - 0.25 * s), 0.45), n_s=64, n_u=26, z_base=-1.75, name="eu_gR")
    # Grip + ornate faceted diamond pommel (`Y = +14 .. +34 mm`)
    grip_L = np.array([[-2.8, 12.0], [-2.5, 24.0]])
    grip = build_sculpted_ribbon_mm(grip_L, mirror_x(grip_L), prof_baroque_keel(2.0, 6.8, 0.50, 0.65, 0.35), n_s=30, n_u=20, z_base=-1.6, name="eu_grip")
    pom = make_beveled_diamond_bezel_mm(0.0, 29.0, 7.6, 8.8, 5.8, 6.8, 3.8, 4.6, z_base=-1.6, z_skirt=2.4, z_ridge=8.4, z_groove=4.2, name="eu_pom")
    # Center hilt sapphire bezel & 4-facet gem!
    hbez = make_beveled_diamond_bezel_mm(0.0, 10.0, 8.2, 10.6, 6.4, 8.4, 4.6, 6.2, z_base=-1.5, z_skirt=3.0, z_ridge=9.6, z_groove=4.6, name="eu_hbez")
    hgem = make_faceted_diamond_gem_mm(0.0, 10.0, 4.3, 5.8, z_base=3.8, z_girdle=6.8, z_apex=11.4, name="eu_hgem")
    m = clip_flat_back_mm(mf.Manifold.batch_boolean([blade, gL, gR, grip, pom, hbez, hgem], mf.OpType.Add))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, -6.0), brooch_len=28.0, brooch_axis="y", magnets_xy=[(0.0, 10.0, 8.2)])


def eula_h02_lawrence_winged_hip_crest() -> mf.Manifold:
    """Eula's Curved Lawrence Clan Swept-Wing Hip Crest (`03_eula_hip_winged_crest.jpg`, `102 x 62 mm`, hip-curved!)."""
    parts = []
    # 3 sweeping tiered silver wing plumes radiating symmetrically on Left & Right!
    plumes = [
        (np.array([[-8.0, 14.0], [-28.0, 22.0], [-51.0, 28.0]]), np.array([[-8.0, 4.0], [-28.0, 11.0], [-46.0, 18.0]]), 8.8),
        (np.array([[-8.0, 4.0], [-26.0, 8.0], [-44.0, 10.0]]), np.array([[-8.0, -5.0], [-24.0, -3.0], [-38.0, 2.0]]), 8.0),
        (np.array([[-6.0, -5.0], [-20.0, -8.0], [-34.0, -10.0]]), np.array([[-6.0, -14.0], [-18.0, -16.0], [-28.0, -16.0]]), 7.2),
    ]
    for i, (pin, pout, zp) in enumerate(plumes):
        p_fn = prof_acanthus_blade(1.8, 1.8, lambda s, zp=zp: zp * (1.0 - 0.30 * s), 0.45)
        parts.append(build_sculpted_ribbon_mm(pin, pout, p_fn, n_s=72, n_u=26, z_base=-1.8 - 0.03 * i, name=f"eu_pL_{i}"))
        parts.append(build_sculpted_ribbon_mm(mirror_x(pin), mirror_x(pout), p_fn, n_s=72, n_u=26, z_base=-1.82 - 0.03 * i, name=f"eu_pR_{i}"))
    # Central faceted shield bezel + crystal core!
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 15.5, 22.5, 12.6, 18.5, 9.2, 13.8, z_base=-1.9, z_skirt=2.8, z_ridge=10.2, z_groove=4.6, name="eu_wbez")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 8.6, 12.8, z_base=3.8, z_girdle=7.2, z_apex=12.6, name="eu_wgem")
    parts.extend([bez, gem])
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean(parts, mf.OpType.Add))
    return apply_mw99_dome_wrap(flat, r_horiz=118.0, r_vert=None, bridges=[(-22.0, 2.0, 12.0, 2.8, 12.0, "y"), (22.0, 2.0, 12.0, 2.8, 12.0, "y")], max_edge_mm=2.0)


def eula_h03_headband_2tier_star() -> mf.Manifold:
    """Eula's Two-Tier Stacked 90-Degree 4-Point Headband Star Clip (`04_eula_headband_star_worn.jpg`, `44 x 44 mm`)."""
    s_back = make_orthogonal_4pt_star_mm(0.0, 0.0, 22.0, 22.0, 22.0, 7.6, 7.6, z_base=-1.7, z_skirt=2.2, z_valley=4.6, z_apex=7.6, rot_deg=45.0, name="eu_st_b")
    s_front = make_orthogonal_4pt_star_mm(0.0, 0.0, 22.0, 22.0, 22.0, 6.2, 6.2, z_base=-1.6, z_skirt=3.0, z_valley=5.8, z_apex=10.4, name="eu_st_f")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.8, 4.8, z_base=4.2, z_girdle=7.6, z_apex=11.6, name="eu_st_g")
    m = clip_flat_back_mm(mf.Manifold.batch_boolean([s_back, s_front, gem], mf.OpType.Add))
    return add_flat_brooch_rig_mm(m, hair_clip_xy=(0.0, 0.0))


# ===========================================================================
# C019 — MONA (EXACT Macro Match to `02_mona_crescent_star_emblems.jpg`!!)
# ===========================================================================
def mona_h01_crescent_8pt_star_badge() -> mf.Manifold:
    """
    Mona's EXACT Open Horned Crescent-Moon + Layered 8-Point Star Badge (`02_mona_crescent_star_emblems.jpg`, `72 mm` dia!):
      - Bold concave-fluted open-gap crescent rim embracing a recessed crimson disc
      - Crisp alternating long/short 8-point faceted compass star spanning edge-to-edge
      - Proud central faceted diamond cabochon gem!
    """
    # 1. Open horned crescent moon (`Y = +35 .. -35 mm`, horn opening facing right `+X`, rotated cleanly upright or vertical symmetric!)
    # Make it cleanly bilaterally symmetric around `X = 0` (horns sweeping up/out -> user can rotate to any orientation on hat/garter!)
    cL_in = np.array([[-11.0, 27.5], [-22.5, 16.0], [-23.0, -2.0], [-14.0, -18.0], [0.0, -22.5]])
    cL_out = np.array([[-13.5, 31.5], [-31.0, 18.0], [-35.5, -2.0], [-24.5, -25.0], [0.0, -35.0]])
    cres = build_sculpted_ribbon_mm(mirror_loop_L_to_R(cL_in), mirror_loop_L_to_R(cL_out), prof_concave_fluted_band(2.0, 8.6, 9.0, 5.6), n_s=190, n_u=40, z_base=-1.9, name="mona_cres")
    # 2. Recessed crimson backing disc nested smoothly inside the crescent (`R = 23.5 mm`, Z = 4.2 mm!)
    disc = mf.Manifold.cylinder(5.6, 23.8, 23.8, circular_segments=64).translate([0.0, 2.0, -1.4])
    # 3. Bold alternating long/short 8-point faceted compass star rising proud above the crimson disc!
    star8 = make_radial_star_mm(0.0, 2.0, n_points=8, r_outer_even=25.5, r_outer_odd=16.5, r_valley=8.4, z_base=-1.6, z_skirt=4.0, z_valley=6.4, z_apex=10.6, name="mona_star8")
    # 4. Central deep-bezel faceted diamond gem!
    gem = make_faceted_diamond_gem_mm(0.0, 2.0, 6.2, 8.2, z_base=5.2, z_girdle=8.6, z_apex=12.6, name="mona_gem")
    m = clip_flat_back_mm(mf.Manifold.batch_boolean([cres, disc, star8, gem], mf.OpType.Add))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])


def mona_h02_chest_compass_star_pendant() -> mf.Manifold:
    """Mona's Chest 4-Point Compass-Star Pendant with 4 Diagonal Spurs (`01_mona_full_accessory_flatlay.jpg`)."""
    main_st = make_orthogonal_4pt_star_mm(0.0, 0.0, 26.0, 28.0, 32.0, 6.2, 6.2, z_base=-1.8, z_skirt=2.2, z_valley=5.0, z_apex=10.2, name="mona_cp_m")
    spurs = make_orthogonal_4pt_star_mm(0.0, 0.0, 14.5, 14.5, 14.5, 4.6, 4.6, z_base=-1.7, z_skirt=2.2, z_valley=4.4, z_apex=8.2, rot_deg=45.0, name="mona_cp_s")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.4, 7.2, z_base=4.2, z_girdle=7.6, z_apex=11.8, name="mona_cp_g")
    lug = mf.Manifold.cylinder(3.2, 4.0, 4.0, circular_segments=24).translate([0.0, 30.5, 0.0]) - mf.Manifold.cylinder(5.0, 1.8, 1.8, circular_segments=20).translate([0.0, 30.5, -0.5])
    m = clip_flat_back_mm(mf.Manifold.batch_boolean([main_st, spurs, gem, lug], mf.OpType.Add))
    return add_flat_brooch_rig_mm(m, magnets_xy=[(0.0, 0.0, 8.2)])


# ===========================================================================
# C020 — KLEE (EXACT Beret Side Clover-Disc + Laurel + Swept Wing + Heart-Clover Badges!)
# ===========================================================================
def _heart_petal_clover(cx: float, cy: float, r_petal: float, z_base=-1.6, z_peak=8.6) -> mf.Manifold:
    """True cleft heart-shaped 4-leaf clover (4 heart petals at 0°, 90°, 180°, 270°)!"""
    parts = []
    # Half-heart petal along +Y: narrow root -> wide rounded lobes -> crisp top cleft!
    hL = np.array([[-1.2, 1.5], [-0.45 * r_petal, 0.55 * r_petal], [-0.42 * r_petal, 0.92 * r_petal], [-0.18 * r_petal, 1.02 * r_petal], [0.0, 0.80 * r_petal]])
    h_in = np.array([[0.0, 1.5], [0.0, 0.40 * r_petal], [0.0, 0.65 * r_petal], [0.0, 0.72 * r_petal], [0.0, 0.78 * r_petal]])
    # Sweep left & right lobes cleanly using domed beads + beveled bridge!
    for k in range(4):
        a = k * 90.0
        rad = math.radians(a + 90.0)
        rad_l = math.radians(a + 90.0 + 18.0)
        rad_r = math.radians(a + 90.0 - 18.0)
        parts.append(make_domed_bead_mm(cx + 0.68 * r_petal * math.cos(rad_l), cy + 0.68 * r_petal * math.sin(rad_l), 0.34 * r_petal, 0.34 * r_petal, z_base=z_base, z_foot=2.4, z_peak=z_peak, n_ang=24, n_rad=10, name=f"kl_hl_{k}"))
        parts.append(make_domed_bead_mm(cx + 0.68 * r_petal * math.cos(rad_r), cy + 0.68 * r_petal * math.sin(rad_r), 0.34 * r_petal, 0.34 * r_petal, z_base=z_base, z_foot=2.4, z_peak=z_peak, n_ang=24, n_rad=10, name=f"kl_hr_{k}"))
        # Stem connecting heart lobe cleanly to clover center
        st = np.array([[-0.18 * r_petal, 0.0], [-0.30 * r_petal, 0.62 * r_petal]])
        parts.append(build_sculpted_ribbon_mm(_rot_pts(st, a) + [cx, cy], _rot_pts(mirror_x(st), a) + [cx, cy], prof_baroque_keel(2.4, z_peak - 0.6, 0.50, 0.65, 0.30), n_s=24, n_u=16, z_base=z_base, name=f"kl_hs_{k}"))
    parts.append(make_domed_bead_mm(cx, cy, 0.24 * r_petal, 0.24 * r_petal, z_base=z_base, z_foot=3.2, z_peak=z_peak + 1.0, name="kl_hc"))
    return mf.Manifold.batch_boolean(parts, mf.OpType.Add)


def klee_h01_beret_side_clover_wing_assembly() -> mf.Manifold:
    """Klee's Iconic Beret Side Clover-Disc + Sculpted Gold Laurel + Swept 4-Plume Wing (`01_klee_default_hat_prop_closeup.jpg`, hat-curved!)."""
    parts = []
    # 1. Circular gold-rimmed clover disc (`R = 23 mm`, centered at X = -14 mm)
    r_in, r_out = _circle_ring_pts(18.5, 24.0, n=96, cx=-14.0, cy=0.0)
    parts.append(build_closed_ring_ribbon_mm(r_in, r_out, prof_concave_fluted_band(2.2, 8.8, 9.2, 6.0), n_u=32, z_base=-1.8, name="kl_disc_rim"))
    parts.append(mf.Manifold.cylinder(5.6, 21.0, 21.0, circular_segments=56).translate([-14.0, 0.0, -1.6]))
    parts.append(_heart_petal_clover(-14.0, 0.0, 15.0, z_base=2.2, z_peak=9.2))
    # 2. Curved sculpted laurel leaf sprig hugging the lower-right rim of the disc!
    l_in = np.array([[-32.0, -16.0], [-18.0, -25.0], [0.0, -24.0], [16.0, -14.0]])
    l_out = np.array([[-36.0, -20.0], [-19.0, -32.0], [2.0, -30.5], [20.0, -18.0]])
    parts.append(build_sculpted_ribbon_mm(l_in, l_out, prof_acanthus_blade(2.0, 2.0, 8.8, 0.45), n_s=84, n_u=28, z_base=-1.7, name="kl_laurel"))
    # 3. Swept 4-plume feathered beret wing fanning cleanly to the right (`X = +2 .. +54 mm`)!
    wings = [
        (np.array([[2.0, 14.0], [26.0, 24.0], [52.0, 28.0]]), np.array([[2.0, 4.0], [26.0, 12.0], [46.0, 18.0]]), 8.2),
        (np.array([[4.0, 5.0], [26.0, 10.0], [48.0, 10.0]]), np.array([[4.0, -4.0], [24.0, 0.0], [42.0, 1.0]]), 7.6),
        (np.array([[2.0, -3.0], [22.0, -2.0], [38.0, -4.0]]), np.array([[2.0, -12.0], [18.0, -11.0], [32.0, -12.0]]), 7.0),
    ]
    for i, (wi, wo, zp) in enumerate(wings):
        parts.append(build_sculpted_ribbon_mm(wi, wo, prof_acanthus_blade(1.8, 1.8, lambda s, zp=zp: zp * (1.0 - 0.25 * s), 0.45), n_s=68, n_u=24, z_base=-1.6 - 0.02 * i, name=f"kl_w_{i}"))
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean(parts, mf.OpType.Add))
    return apply_mw99_dome_wrap(flat, r_horiz=86.0, r_vert=None, bridges=[(-14.0, 0.0, 10.4, 2.6, 12.0, "y"), (18.0, 4.0, 10.4, 2.6, 10.0, "y")], max_edge_mm=2.0)


def klee_h02_heart_clover_badge() -> mf.Manifold:
    """Klee's Authentic Cleft Heart-Petal 4-Leaf Clover Beret & Coat Emblem (`52 x 52 mm`)."""
    m = clip_flat_back_mm(_heart_petal_clover(0.0, 0.0, 25.5, z_base=-1.8, z_peak=9.2))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=24.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])


def main():
    only = set(sys.argv[1:])
    jobs = [
        ("C015", "#D8AC50", ["P01a", "P01b", "P02", "P03", "P04"], [
            {"id": "H01", "slug": "Kazuha_3Tier_Sode_Shoulder_Armor_Curved", "qty": 1, "curved": True, "needs_supports": True,
             "zone": "Left Shoulder Armor (Sode)", "mount": "MW_100 Arm-Curved (R=68mm) + twin 14mm lacing bridges + 4 eyelets",
             "builder": kazuha_h01_3tier_sode_shoulder_armor},
            {"id": "H02", "slug": "Kazuha_7Lobe_MapleLeaf_Sash_Clasp", "qty": 2, "curved": False, "needs_supports": False,
             "zone": "Hip Sash & Shoulder Knot", "mount": "Dead-flat Z=0 (0 supports): 24mm brooch bay + Ø8mm magnet",
             "builder": kazuha_h02_japanese_maple_leaf_clasp},
            {"id": "H03", "slug": "Kazuha_Collarbone_Crescent_Clasp_Curved", "qty": 1, "curved": True, "needs_supports": True,
             "zone": "Left Collarbone Cord Anchor", "mount": "MW_100 Curved (R=78/120mm) + hidden diamond-roof bridge + 2 eyelets",
             "builder": kazuha_h03_crescent_collar_clasp},
        ]),
        ("C016", "#C8D0DC", ["P01a", "P03", "P04"], [
            {"id": "H01", "slug": "Yelan_DoubleRim_PearlChannel_Wrist_Cuff", "qty": 1, "curved": True, "needs_supports": False,
             "zone": "Right Wrist (Split Pearl Cuff)", "mount": "Ergonomic Ø63mm open split cuff — prints upright on flat rim with 0 supports!",
             "builder": yelan_h01_pearl_channel_wrist_cuff},
            {"id": "H02", "slug": "Yelan_RolledCone_Lozenge_Drop_Earring", "qty": 2, "curved": False, "needs_supports": False,
             "zone": "Left & Right Ears", "mount": "Dead-flat Z=0 (0 supports) + top ear-hook lug",
             "builder": yelan_h02_rolled_cone_earring},
        ]),
        ("C017", "#A8262A", ["P01a", "P01b", "P03"], [
            {"id": "H01a", "slug": "Tartaglia_Fatui_SideHead_Mask_Curved_Rigged", "qty": 1, "curved": True, "needs_supports": True,
             "zone": "Left Temple / Side of Head", "mount": "MW_100 Dome-Wrapped (R=78/145mm) + twin diamond-roof bridges + 4 eyelets",
             "builder": lambda: tartaglia_h01_fatui_side_mask(True)},
            {"id": "H01b", "slug": "Tartaglia_Fatui_SideHead_Mask_Curved_Clean", "qty": 1, "curved": True, "needs_supports": True, "optional_clean": True,
             "zone": "Fatui Side Mask (Clean Shell)", "mount": "MW_100 Dome-Wrapped clean shell (glue to wig clip/headband)",
             "builder": lambda: tartaglia_h01_fatui_side_mask(False)},
            {"id": "H02", "slug": "Tartaglia_DoubleDiamond_Jacket_Placket_Clasp", "qty": 3, "curved": False, "needs_supports": False,
             "zone": "Front Jacket Placket", "mount": "Dead-flat Z=0 (0 supports): flush stitch tunnels",
             "builder": tartaglia_h02_double_diamond_placket_clasp},
        ]),
        ("C018", "#CED6E2", ["P01a", "P01b", "P02", "P04"], [
            {"id": "H01", "slug": "Eula_Winged_Crossguard_Necktie_Sword_Brooch", "qty": 1, "curved": False, "needs_supports": False,
             "zone": "Collar / Upper Necktie", "mount": "Dead-flat Z=0 (0 supports): 28mm brooch bay + Ø8mm magnet",
             "builder": eula_h01_winged_necktie_sword_brooch},
            {"id": "H02", "slug": "Eula_Lawrence_SweptWing_Hip_Crest_Curved", "qty": 1, "curved": True, "needs_supports": True,
             "zone": "Right Hip Belt Crest", "mount": "MW_100 Hip-Curved (R=118mm) + twin 12mm strap bridges + 4 eyelets",
             "builder": eula_h02_lawrence_winged_hip_crest},
            {"id": "H03", "slug": "Eula_2Tier_4Point_Headband_Star_Clip", "qty": 1, "curved": False, "needs_supports": False,
             "zone": "Right Hairband Star", "mount": "Dead-flat Z=0: recessed MW_66 hair-clip tunnel",
             "builder": eula_h03_headband_2tier_star},
        ]),
        ("C019", "#DCBA56", ["P01", "P02"], [
            {"id": "H01", "slug": "Mona_HornedCrescent_8PointStar_Badge", "qty": 2, "curved": False, "needs_supports": False,
             "zone": "Witch Hat Front & Thigh Garter", "mount": "Dead-flat Z=0 (0 supports): 28mm brooch bay + Ø8mm magnet",
             "builder": mona_h01_crescent_8pt_star_badge},
            {"id": "H02", "slug": "Mona_Chest_4Point_Spurred_Compass_Pendant", "qty": 1, "curved": False, "needs_supports": False,
             "zone": "Collar / Center Chest", "mount": "Dead-flat Z=0 + top jump-ring lug + Ø8mm magnet",
             "builder": mona_h02_chest_compass_star_pendant},
        ]),
        ("C020", "#DCB44E", ["P01a", "P01b", "P02", "P03"], [
            {"id": "H01", "slug": "Klee_Beret_CloverDisc_Laurel_Wing_Curved", "qty": 1, "curved": True, "needs_supports": True,
             "zone": "Left Side of Beret Hat", "mount": "MW_100 Hat-Curved (R=86mm) + twin diamond-roof bridges + 4 eyelets",
             "builder": klee_h01_beret_side_clover_wing_assembly},
            {"id": "H02", "slug": "Klee_HeartPetal_4Leaf_Clover_Badge", "qty": 2, "curved": False, "needs_supports": False,
             "zone": "Beret Front & Coat Center", "mount": "Dead-flat Z=0 (0 supports): 24mm brooch bay + Ø8mm magnet",
             "builder": klee_h02_heart_clover_badge},
        ]),
    ]

    for code, col, reps, heroes in jobs:
        if only and code not in only:
            continue
        upgrade_character_heroes(code, heroes, replaces_ids=reps, hero_color=col, rebuild_3mf=True, render_proof=True)
    print("\nHERO BATCH 3 (C015-C020) COMPLETE!")


if __name__ == "__main__":
    main()
