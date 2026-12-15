#!/usr/bin/env python3
"""
MW_100 Phase 2 — Wave 4A Production Build (`C033`–`C042`:
Chasca, Escoffier, Xiao, Venti, Durin, Nefer, Sangonomiya Kokomi, Varka, Lynette, Emilie)
Every character includes 2–3 bespoke orthographic `MW_100` sculpted Hero pieces built in from day one,
clean deduplicated secondary hardware, strict `0/0/0/0/1` QA, CLI-verified Bambu Studio `.3mf`,
Blender 5.2 Complete Catalog Proof + dedicated `05_MW_100_Cxxx_Bespoke_Heroes_Proof.png`!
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
# C033 — CHASCA (Natlan Flower-Feather Clan)
# ===========================================================================
def chasca_h01_hat_falcon_crest() -> mf.Manifold:
    """Chasca's Curved Winged-Falcon Hat Crest (`01_chasca_ref_1.jpg` & `02_chasca_ref_2.jpg` inset, `132 mm` arc!)."""
    w1_in = np.array([[-6.0, -4.0], [-28.0, 6.0], [-52.0, 18.0], [-66.0, 32.0]])
    w1_out = np.array([[-6.0, 8.0], [-30.0, 20.0], [-54.0, 30.0], [-68.0, 38.0]])
    w2_in = np.array([[-8.0, -14.0], [-26.0, -8.0], [-46.0, 0.0], [-56.0, 8.0]])
    w2_out = np.array([[-8.0, -4.0], [-28.0, 4.0], [-48.0, 12.0], [-58.0, 16.0]])
    parts = [
        build_sculpted_ribbon_mm(w1_in, w1_out, prof_acanthus_blade(1.8, 1.8, 9.0, 0.45), n_s=84, n_u=26, z_base=-1.8, name="ch_w1L"),
        build_sculpted_ribbon_mm(mirror_x(w1_in), mirror_x(w1_out), prof_acanthus_blade(1.8, 1.8, 9.0, 0.45), n_s=84, n_u=26, z_base=-1.84, name="ch_w1R"),
        build_sculpted_ribbon_mm(w2_in, w2_out, prof_acanthus_blade(1.8, 1.8, 7.8, 0.45), n_s=72, n_u=24, z_base=-1.75, name="ch_w2L"),
        build_sculpted_ribbon_mm(mirror_x(w2_in), mirror_x(w2_out), prof_acanthus_blade(1.8, 1.8, 7.8, 0.45), n_s=72, n_u=24, z_base=-1.79, name="ch_w2R"),
        make_beveled_diamond_bezel_mm(0.0, 2.0, 14.5, 22.0, 11.4, 17.6, 8.2, 12.8, z_base=-1.6, z_skirt=3.2, z_ridge=10.6, z_groove=4.6, name="ch_bez"),
        make_faceted_diamond_gem_mm(0.0, 2.0, 7.6, 11.8, z_base=3.6, z_girdle=7.0, z_apex=12.4, name="ch_gem"),
    ]
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean(parts, mf.OpType.Add))
    return apply_mw99_dome_wrap(flat, r_horiz=86.0, r_vert=None, bridges=[(-34.0, 8.0, 10.4, 2.6, 10.0, "y"), (0.0, 0.0, 10.4, 2.6, 12.0, "y"), (34.0, 8.0, 10.4, 2.6, 10.0, "y")], max_edge_mm=1.8)


def chasca_h02_winged_spur_buckle() -> mf.Manifold:
    """Chasca's Winged Cowboy Boot-Spur & Belt Buckle Emblem (`64 x 52 mm`)."""
    p_in, p_out = _circle_ring(14.5, 20.5, n=84)
    ring = build_closed_ring_ribbon_mm(p_in, p_out, prof_concave_fluted_band(1.8, 7.6, 8.0, 5.0), n_u=28, z_base=-1.8, name="ch_sp_r")
    star = make_radial_star_mm(0.0, 0.0, 8, 26.0, 22.0, 11.0, z_base=-1.6, z_skirt=2.6, z_valley=5.0, z_apex=10.2, name="ch_sp_st")
    wL_in = np.array([[-17.0, -4.0], [-28.0, 2.0], [-34.0, 12.0]])
    wL_out = np.array([[-16.0, 6.0], [-28.0, 12.0], [-36.0, 20.0]])
    wL = build_sculpted_ribbon_mm(wL_in, wL_out, prof_acanthus_blade(1.8, 1.8, 8.0, 0.45), n_s=48, n_u=22, z_base=-1.75, name="ch_swL")
    wR = build_sculpted_ribbon_mm(mirror_x(wL_in), mirror_x(wL_out), prof_acanthus_blade(1.8, 1.8, 8.0, 0.45), n_s=48, n_u=22, z_base=-1.78, name="ch_swR")
    m = clip_flat_back_mm(mf.Manifold.batch_boolean([ring, star, wL, wR], mf.OpType.Add))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=24.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])


def chasca_h03_feather_lapel_clasp() -> mf.Manifold:
    """Chasca's Sculpted Layered Feather-Quill Lapel Clasp (`34 x 72 mm`)."""
    fL = np.array([[-0.8, 34.0], [-10.0, 18.0], [-14.5, 0.0], [-11.5, -20.0], [-0.8, -34.0]])
    vane = build_sculpted_ribbon_mm(fL, mirror_x(fL), prof_baroque_keel(1.8, 7.6, 0.50, 0.65, 0.45), n_s=88, n_u=28, z_base=-1.8, min_tip_w_mm=1.0, name="ch_fv")
    qL = np.array([[-1.4, 34.0], [-2.2, 0.0], [-1.0, -34.0]])
    quill = build_sculpted_ribbon_mm(qL, mirror_x(qL), prof_baroque_keel(3.0, 9.6, 0.50, 0.65, 0.42), n_s=68, n_u=20, z_base=1.5, name="ch_fq")
    gem = make_faceted_diamond_gem_mm(0.0, 8.0, 5.4, 8.8, z_base=2.2, z_girdle=5.8, z_apex=10.6, name="ch_fg")
    m = clip_flat_back_mm(vane + quill + gem)
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, -4.0), brooch_len=24.0, brooch_axis="y", magnets_xy=[(0.0, -4.0, 8.2)])


# ===========================================================================
# C034 — ESCOFFIER (Fontaine Chef-Patissier)
# ===========================================================================
def escoffier_h01_chef_crown_crest() -> mf.Manifold:
    """Escoffier's Curved Scalloped Gold Chef-Crown Hat Emblem (`01_escoffier_ref_1.jpg`, `124 mm` arc!)."""
    bL_in = np.array([[-60.0, -6.0], [-30.0, -7.5], [0.0, -8.0]])
    bL_out = np.array([[-60.0, 1.0], [-30.0, 0.0], [0.0, -0.5]])
    band = build_sculpted_ribbon_mm(mirror_loop_L_to_R(bL_in), mirror_loop_L_to_R(bL_out), prof_concave_fluted_band(2.0, 7.4, 7.8, 4.8), n_s=140, n_u=28, z_base=-1.8, name="esc_band")
    parts = [band]
    for cx, h_arch, w_arch in [(-40.0, 22.0, 16.0), (-20.0, 29.0, 17.0), (0.0, 38.0, 20.0), (20.0, 29.0, 17.0), (40.0, 22.0, 16.0)]:
        a_in = np.array([[cx - w_arch * 0.65, -2.0], [cx - w_arch * 0.45, h_arch * 0.55], [cx, h_arch - 6.0], [cx + w_arch * 0.45, h_arch * 0.55], [cx + w_arch * 0.65, -2.0]])
        a_out = np.array([[cx - w_arch, -2.0], [cx - w_arch * 0.72, h_arch * 0.62], [cx, h_arch], [cx + w_arch * 0.72, h_arch * 0.62], [cx + w_arch, -2.0]])
        parts.append(build_sculpted_ribbon_mm(a_in, a_out, prof_baroque_keel(1.8, 8.2, 0.50, 0.65, 0.42), n_s=64, n_u=24, z_base=-1.7, name=f"esc_a_{cx:.0f}"))
        parts.append(make_domed_bead_mm(cx, h_arch + 1.5, 3.0 if cx == 0 else 2.3, 3.0 if cx == 0 else 2.3, z_base=0.0, z_foot=3.2, z_peak=7.2, n_ang=20, n_rad=8, name=f"esc_b_{cx:.0f}"))
    parts.append(make_faceted_diamond_gem_mm(0.0, 14.0, 6.2, 10.4, z_base=-1.5, z_girdle=5.2, z_apex=9.8, name="esc_gem"))
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean(parts, mf.OpType.Add))
    return apply_mw99_dome_wrap(flat, r_horiz=76.0, r_vert=None, bridges=[(-36.0, -3.0, 10.4, 2.6, 10.0, "y"), (0.0, -3.0, 10.4, 2.6, 11.0, "y"), (36.0, -3.0, 10.4, 2.6, 10.0, "y")], max_edge_mm=1.8)


def escoffier_h02_trident_fork_tail_tip() -> mf.Manifold:
    """Escoffier's Iconic Devil-Tail Golden Trident Fork Finial (`01_escoffier_ref_1.jpg` lower-left, `64 x 108 mm`!)."""
    # Center prong + curved swept outer fork tines + baroque cross-scroll collar + tail-rod socket!
    cL = np.array([[-1.0, 56.0], [-4.8, 36.0], [-3.8, 0.0], [-4.4, -36.0], [-3.6, -50.0]])
    center = build_sculpted_ribbon_mm(cL, mirror_x(cL), prof_baroque_keel(2.0, 9.2, 0.50, 0.65, 0.45), n_s=96, n_u=26, z_base=-1.8, min_tip_w_mm=1.0, name="esc_tc")
    tL_in = np.array([[-3.5, 2.0], [-18.0, 6.0], [-24.0, 22.0], [-24.0, 44.0]])
    tL_out = np.array([[-3.5, -6.0], [-26.0, 0.0], [-32.0, 20.0], [-29.0, 48.0]])
    tL = build_sculpted_ribbon_mm(tL_in, tL_out, prof_baroque_keel(2.0, 8.6, 0.50, 0.65, 0.42), n_s=84, n_u=24, z_base=-1.75, min_tip_w_mm=1.1, name="esc_tL")
    tR = build_sculpted_ribbon_mm(mirror_x(tL_in), mirror_x(tL_out), prof_baroque_keel(2.0, 8.6, 0.50, 0.65, 0.42), n_s=84, n_u=24, z_base=-1.78, min_tip_w_mm=1.1, name="esc_tR")
    col = make_beveled_diamond_bezel_mm(0.0, -2.0, 12.5, 11.5, 9.4, 8.6, 5.8, 5.2, z_base=-1.6, z_skirt=3.2, z_ridge=10.6, z_groove=5.0, name="esc_col")
    eye = mf.Manifold.cylinder(4.2, 5.2, 5.2, circular_segments=28).translate([0.0, -52.0, 0.0]) - mf.Manifold.cylinder(6.0, 2.4, 2.4, circular_segments=24).translate([0.0, -52.0, -0.8])
    return clip_flat_back_mm(mf.Manifold.batch_boolean([center, tL, tR, col, eye], mf.OpType.Add))


def escoffier_h03_baroque_heart_brooch() -> mf.Manifold:
    """Escoffier's Jeweled Baroque Heart-Scroll Apron Clasp (`01_escoffier_ref_1.jpg` middle inset, `54 x 58 mm`)."""
    t = np.linspace(0.0, math.pi, 18)
    hx = 16.0 * np.power(np.sin(t), 3)
    hy = 13.0 * np.cos(t) - 5.0 * np.cos(2 * t) - 2.0 * np.cos(3 * t) - np.cos(4 * t)
    # Left half: negate x so X <= 0!
    hL_out = np.column_stack([-hx * 1.45, hy * 1.45])
    hL_in = np.column_stack([-hx * 0.92, hy * 0.92])
    hL_out[0, 0] = 0.0; hL_out[-1, 0] = 0.0
    hL_in[0, 0] = 0.0; hL_in[-1, 0] = 0.0
    frame = build_sculpted_ribbon_mm(mirror_loop_L_to_R(hL_in), mirror_loop_L_to_R(hL_out), prof_concave_fluted_band(2.0, 8.2, 8.6, 5.2), n_s=150, n_u=32, z_base=-1.8, name="esc_hfr")
    cup = mf.Manifold.cylinder(4.4, 15.8, 15.8, circular_segments=48).translate([0.0, -1.5, -1.4])
    gem = make_faceted_diamond_gem_mm(0.0, -1.0, 9.8, 13.0, z_base=1.8, z_girdle=5.8, z_apex=11.4, name="esc_hgem")
    crown = make_orthogonal_4pt_star_mm(0.0, 19.0, 9.0, 12.0, 9.0, 3.6, 3.6, z_base=-1.6, z_skirt=2.4, z_valley=4.8, z_apex=8.8, name="esc_hst")
    m = clip_flat_back_mm(mf.Manifold.batch_boolean([frame, cup, gem, crown], mf.OpType.Add))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=24.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])


# ===========================================================================
# C035 — XIAO (Vigilant Yaksha — Liyue)
# ===========================================================================
def xiao_h01_yaksha_mask(with_rig: bool = True) -> mf.Manifold:
    """Xiao's ICONIC Curved Vigilant Yaksha Half-Mask (`01_xiao_ref_1.jpg` exact match! `R=76/128mm` curved)."""
    # Dramatic swept horned Yaksha silhouette (`132 x 168 mm` flat arc before 2-axis wrap!)
    f_L = np.array([[-1.0, 62.0], [-22.0, 52.0], [-48.0, 36.0], [-62.0, 4.0], [-54.0, -32.0], [-36.0, -56.0], [-14.0, -72.0], [0.0, -78.0]])
    base = build_sculpted_ribbon_mm(f_L, mirror_x(f_L), lambda s, u, w: 3.6 + 3.4 * np.power(np.maximum(0.0, 4 * u * (1 - u)), 0.55), n_s=120, n_u=42, z_base=-1.8, name="xiao_base")
    # Twin tall dramatic upright Yaksha horns rising from the crown (`Y = 38 .. 118 mm`)!
    hL_in = np.array([[-24.0, 38.0], [-34.0, 72.0], [-42.0, 108.0], [-48.0, 122.0]])
    hL_out = np.array([[-48.0, 26.0], [-56.0, 66.0], [-54.0, 102.0], [-51.0, 122.0]])
    hL = build_sculpted_ribbon_mm(hL_in, hL_out, prof_baroque_keel(2.4, 11.4, 0.50, 0.65, 0.45), n_s=84, n_u=28, z_base=-1.6, min_tip_w_mm=1.2, name="xiao_hL")
    hR = build_sculpted_ribbon_mm(mirror_x(hL_in), mirror_x(hL_out), prof_baroque_keel(2.4, 11.4, 0.50, 0.65, 0.45), n_s=84, n_u=28, z_base=-1.64, min_tip_w_mm=1.2, name="xiao_hR")
    # Raised golden Yaksha forehead flame diamond crest + proud fierce nose bridge + cheek tusks!
    crest = make_beveled_diamond_bezel_mm(0.0, 26.0, 16.0, 26.0, 12.2, 20.4, 7.6, 13.4, z_base=2.4, z_skirt=5.4, z_ridge=11.4, z_groove=6.2, name="xiao_crest")
    nose_L = np.array([[-1.2, 8.0], [-9.5, -14.0], [-13.5, -26.0], [-2.0, -34.0]])
    nose = build_sculpted_ribbon_mm(nose_L, mirror_x(nose_L), prof_baroque_keel(3.4, 13.0, 0.50, 0.65, 0.45), n_s=64, n_u=24, z_base=2.0, name="xiao_nose")
    # Slanted fierce Yaksha eye cutouts (strict CCW!)
    eye_r = _ccw([[12.0, -4.0], [26.0, -8.0], [44.0, 8.0], [34.0, 16.0], [16.0, 6.0]])
    c_r = mf.Manifold.extrude(mf.CrossSection([eye_r]), 24.0).translate([0.0, 0.0, -4.0])
    # Cheek fang protrusions at jaw (`±44, -40`)
    fang_L = make_faceted_diamond_gem_mm(-44.0, -42.0, 6.0, 14.0, z_base=0.0, z_girdle=5.2, z_apex=9.8, rot_deg=55.0, name="xiao_fL")
    fang_R = make_faceted_diamond_gem_mm(44.0, -42.0, 6.0, 14.0, z_base=0.0, z_girdle=5.2, z_apex=9.8, rot_deg=-55.0, name="xiao_fR")
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean([base, hL, hR, crest, nose, fang_L, fang_R], mf.OpType.Add) - (c_r + c_r.mirror([1.0, 0.0, 0.0])))
    bridges = [(-48.0, 6.0, 14.0, 3.0, 12.0, "x"), (48.0, 6.0, 14.0, 3.0, 12.0, "x"), (0.0, 36.0, 10.4, 2.6, 11.0, "y")] if with_rig else None
    return apply_mw99_dome_wrap(flat, r_horiz=76.0, r_vert=128.0, bridges=bridges, max_edge_mm=2.2)


def xiao_h02_censer_shoulder_guard() -> mf.Manifold:
    """Xiao's Curved Liyue Censer-Flame Shoulder Guard Plaque (`84 x 66 mm`, shoulder-curved!)."""
    sh_L_out = np.array([[-1.4, 32.0], [-24.0, 22.0], [-42.0, -2.0], [-28.0, -24.0], [0.0, -32.0]])
    sh_L_in = np.array([[-0.8, 24.0], [-18.0, 16.0], [-33.0, -2.0], [-21.0, -18.0], [0.0, -24.0]])
    rim = build_sculpted_ribbon_mm(mirror_loop_L_to_R(sh_L_in), mirror_loop_L_to_R(sh_L_out), prof_concave_fluted_band(2.0, 8.6, 9.0, 5.6), n_s=160, n_u=32, z_base=-1.8, name="xiao_sr")
    mid = 0.55 * sh_L_in + 0.45 * sh_L_out
    base = build_sculpted_ribbon_mm(mid, mirror_x(mid), lambda s, u, w: 3.6 + 2.2 * np.power(np.maximum(0.0, 4 * u * (1 - u)), 0.6), n_s=72, n_u=30, z_base=-1.9, name="xiao_sb")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 10.5, 16.5, z_base=2.2, z_girdle=6.4, z_apex=11.4, name="xiao_sg")
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean([rim, base, gem], mf.OpType.Add))
    return apply_mw99_dome_wrap(flat, r_horiz=54.0, r_vert=120.0, bridges=[(-22.0, 0.0, 12.0, 2.8, 12.0, "y"), (22.0, 0.0, 12.0, 2.8, 12.0, "y")], max_edge_mm=1.8)


def xiao_h03_vajra_sleeve_clasp() -> mf.Manifold:
    """Xiao's Stepped Yaksha Vajra-Diamond Sleeve Clasp (`48 x 30 mm`)."""
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 24.0, 15.0, 19.0, 11.8, 13.0, 8.0, z_base=-1.8, z_skirt=2.8, z_ridge=8.6, z_groove=4.2, name="xiao_vb")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 11.8, 7.2, z_base=3.4, z_girdle=6.0, z_apex=10.2, name="xiao_vg")
    m = clip_flat_back_mm(bez + gem)
    return add_flat_brooch_rig_mm(m, stitches_xy=[(-14.0, 0.0), (14.0, 0.0)])


# ===========================================================================
# C036 — VENTI (Anemo Archon Barbatos — Mondstadt)
# ===========================================================================
def venti_h01_corset_lyre_yoke() -> mf.Manifold:
    """Venti's Curved Wind-Lyre Corset Gold Filigree Clasp (`02_venti_ref_2.jpg`, `120 mm` arc, waist-curved!)."""
    # Sweeping dual-scroll lyre arms framing an ornate central emerald gem!
    aL_in = np.array([[-6.0, -14.0], [-22.0, -12.0], [-42.0, -2.0], [-56.0, 12.0]])
    aL_out = np.array([[-6.0, -4.0], [-24.0, 0.0], [-46.0, 10.0], [-60.0, 22.0]])
    aL = build_sculpted_ribbon_mm(aL_in, aL_out, prof_baroque_keel(2.0, 8.4, 0.50, 0.65, 0.42), n_s=90, n_u=28, z_base=-1.8, name="ven_aL")
    aR = build_sculpted_ribbon_mm(mirror_x(aL_in), mirror_x(aL_out), prof_baroque_keel(2.0, 8.4, 0.50, 0.65, 0.42), n_s=90, n_u=28, z_base=-1.84, name="ven_aR")
    bez = make_beveled_diamond_bezel_mm(0.0, -4.0, 14.0, 20.0, 11.2, 16.0, 8.0, 11.5, z_base=-1.6, z_skirt=3.2, z_ridge=10.4, z_groove=4.8, name="ven_bez")
    gem = make_faceted_diamond_gem_mm(0.0, -4.0, 7.2, 10.6, z_base=3.8, z_girdle=7.0, z_apex=12.0, name="ven_gem")
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean([aL, aR, bez, gem], mf.OpType.Add))
    return apply_mw99_dome_wrap(flat, r_horiz=102.0, r_vert=None, bridges=[(-34.0, 0.0, 10.4, 2.6, 10.0, "y"), (0.0, -4.0, 10.4, 2.6, 12.0, "y"), (34.0, 0.0, 10.4, 2.6, 10.0, "y")], max_edge_mm=1.8)


def venti_h02_anemo_pinwheel_badge() -> mf.Manifold:
    """Venti's Exact 4-Blade Anemo Windmill Pinwheel Waist Badge (`01_venti_ref_1.jpg` bottom-left inset, `54 mm`!)."""
    parts = []
    # 4 swirling swept wind-vane pinwheel blades at exact 90° rotational symmetry!
    b_in = np.array([[0.0, 4.0], [8.0, 10.0], [18.0, 18.0], [26.0, 24.0]])
    b_out = np.array([[0.0, 14.0], [6.0, 22.0], [16.0, 28.0], [28.0, 26.0]])
    for k in range(4):
        a = k * 90.0
        parts.append(build_sculpted_ribbon_mm(_rot(b_in, a), _rot(b_out, a), prof_acanthus_blade(1.8, 1.8, 8.4, 0.45), n_s=54, n_u=24, z_base=-1.7 - 0.02 * k, name=f"ven_pw_{k}"))
    parts.append(mf.Manifold.cylinder(5.6, 11.0, 11.0, circular_segments=36).translate([0.0, 0.0, -1.6]))
    parts.append(make_domed_bead_mm(0.0, 0.0, 7.0, 7.0, z_base=2.2, z_foot=5.8, z_peak=10.8, name="ven_pwg"))
    m = clip_flat_back_mm(mf.Manifold.batch_boolean(parts, mf.OpType.Add))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=24.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])


def venti_h03_cape_bow_brooch() -> mf.Manifold:
    """Venti's Baroque Cape-Bow Emerald Teardrop Brooch (`02_venti_ref_2.jpg`, `38 x 52 mm`)."""
    a = np.linspace(0.0, 2.0 * math.pi, 96, endpoint=False)
    tx = np.sin(a) * (0.72 - 0.28 * np.cos(a))
    ty = np.cos(a)
    p_in = np.column_stack([12.0 * tx, 19.5 * ty])
    p_out = np.column_stack([18.5 * tx, 26.5 * ty])
    ring = build_closed_ring_ribbon_mm(p_in, p_out, prof_concave_fluted_band(1.8, 8.2, 8.6, 5.2), n_u=30, z_base=-1.8, name="ven_cb_r")
    cup = mf.Manifold.cylinder(4.4, 13.0, 13.0, circular_segments=44).translate([0.0, -4.0, -1.4])
    gem = make_domed_bead_mm(0.0, -4.0, 9.2, 13.5, z_base=1.8, z_foot=5.0, z_peak=10.8, name="ven_cb_g")
    m = clip_flat_back_mm(ring + cup + gem)
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, -2.0), brooch_len=22.0, brooch_axis="y", magnets_xy=[(0.0, -2.0, 8.2)])


# ===========================================================================
# C037 — DURIN (Dragon Male — THE CHARACTER THAT LAUNCHED THIS ENTIRE SERIES!)
# ===========================================================================
def durin_h01_draconic_heart_brooch() -> mf.Manifold:
    """Durin's ICONIC Draconic Heart-Motif Cravat Throat Brooch (`01_durin_ref_1.jpg`, `62 x 74 mm`!)."""
    # Gothic heart-bezel framed by twin swept dragon-wing scrolls + hanging spear drop!
    t = np.linspace(0.0, 2.0 * math.pi, 108, endpoint=False)
    hx = 16.0 * np.power(np.sin(t), 3)
    hy = 13.0 * np.cos(t) - 5.0 * np.cos(2 * t) - 2.0 * np.cos(3 * t) - np.cos(4 * t)
    h_out = np.column_stack([hx * 1.48, hy * 1.48 + 4.0])
    h_in = np.column_stack([hx * 0.94, hy * 0.94 + 4.0])
    heart = build_closed_ring_ribbon_mm(h_in, h_out, prof_concave_fluted_band(2.0, 8.8, 9.2, 5.6), n_u=34, z_base=-1.8, name="dur_hr")
    cup = mf.Manifold.cylinder(4.6, 16.5, 16.5, circular_segments=48).translate([0.0, 2.5, -1.4])
    # Swept gothic bat/dragon side barbs flanking the heart!
    wL_in = np.array([[-15.0, 6.0], [-27.0, 14.0], [-32.0, 26.0]])
    wL_out = np.array([[-17.0, -4.0], [-32.0, 8.0], [-36.0, 28.0]])
    wL = build_sculpted_ribbon_mm(wL_in, wL_out, prof_acanthus_blade(1.8, 1.8, 8.4, 0.45), n_s=56, n_u=24, z_base=-1.75, name="dur_wL")
    wR = build_sculpted_ribbon_mm(mirror_x(wL_in), mirror_x(wL_out), prof_acanthus_blade(1.8, 1.8, 8.4, 0.45), n_s=56, n_u=24, z_base=-1.78, name="dur_wR")
    gem = make_faceted_diamond_gem_mm(0.0, 3.0, 11.2, 14.8, z_base=1.8, z_girdle=6.2, z_apex=12.4, name="dur_hgem")
    # Crown horn-star + bottom dragon tail spear!
    top_st = make_orthogonal_4pt_star_mm(0.0, 21.0, 10.0, 16.0, 10.0, 4.0, 4.0, z_base=-1.6, z_skirt=2.8, z_valley=5.6, z_apex=10.2, name="dur_top")
    bot_sp = make_faceted_diamond_gem_mm(0.0, -24.0, 6.4, 15.0, z_base=-1.6, z_girdle=5.0, z_apex=9.2, name="dur_bot")
    m = clip_flat_back_mm(mf.Manifold.batch_boolean([heart, cup, wL, wR, gem, top_st, bot_sp], mf.OpType.Add))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 2.0), brooch_len=28.0, brooch_axis="x", magnets_xy=[(0.0, 2.0, 8.2)])


def durin_h02_back_dragon_spine_crest() -> mf.Manifold:
    """Durin's Horned Gothic Back Wing-Spine Dragon Crest (`02_durin_ref_2.jpg`, `66 x 84 mm`!)."""
    sp_L = np.array([[-1.0, 42.0], [-14.0, 22.0], [-28.0, 16.0], [-16.0, -4.0], [-22.0, -24.0], [-1.0, -42.0]])
    body = build_sculpted_ribbon_mm(sp_L, mirror_x(sp_L), prof_baroque_keel(2.0, 8.8, 0.50, 0.65, 0.48), n_s=110, n_u=32, z_base=-1.8, min_tip_w_mm=1.0, name="dur_sp")
    gem = make_faceted_diamond_gem_mm(0.0, 4.0, 8.4, 14.8, z_base=2.4, z_girdle=6.4, z_apex=11.6, name="dur_spg")
    m = clip_flat_back_mm(body + gem)
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="y", magnets_xy=[(0.0, 0.0, 8.2)])


def durin_h03_gothic_collar_tip() -> mf.Manifold:
    """Durin's Sharp Concave-Fluted Gothic Dragon Collar-Point Guard (`34 x 44 mm`, twin stitch tunnels!)."""
    v_L_out = np.array([[-17.0, 20.0], [-14.0, -2.0], [0.0, -22.0]])
    v_L_in = np.array([[-10.0, 18.0], [-7.0, 2.0], [0.0, -13.0]])
    rim = build_sculpted_ribbon_mm(mirror_loop_L_to_R(v_L_in), mirror_loop_L_to_R(v_L_out), prof_concave_fluted_band(1.8, 7.6, 8.0, 4.8), n_s=100, n_u=28, z_base=-1.8, name="dur_ct")
    bar = mf.Manifold.cube([28.0, 4.6, 5.2], center=True).translate([0.0, 15.5, 2.6])
    gem = make_faceted_diamond_gem_mm(0.0, 4.0, 11.2, 15.5, z_base=-1.6, z_girdle=4.6, z_apex=8.4, name="dur_ctg")
    m = clip_flat_back_mm(rim + bar + gem)
    return add_flat_brooch_rig_mm(m, stitches_xy=[(-9.0, 15.0), (9.0, 15.0)])


# ===========================================================================
# C038 — NEFER (Nod-Krai — Song of the Welkin Moon)
# ===========================================================================
def nefer_h01_curved_collar_torque_yoke() -> mf.Manifold:
    """Nefer's Curved Gold Sculpted Shoulder-Collar Torque Yoke (`01_nefer_ref_1.jpg`, `146 mm` arc, neck-curved!)."""
    ang_L = np.linspace(math.radians(200.0), math.radians(270.0), 8)
    cL_in = np.column_stack([46.0 * np.cos(ang_L), 46.0 * np.sin(ang_L) + 60.0])
    cL_out = np.column_stack([74.0 * np.cos(ang_L), 74.0 * np.sin(ang_L) + 60.0])
    yoke = build_sculpted_ribbon_mm(mirror_loop_L_to_R(cL_in), mirror_loop_L_to_R(cL_out), prof_concave_fluted_band(2.2, 8.4, 8.8, 5.2), n_s=150, n_u=36, z_base=-1.8, name="nef_yk")
    bez = make_beveled_diamond_bezel_mm(0.0, -4.0, 14.0, 19.0, 11.2, 15.2, 7.8, 10.6, z_base=2.2, z_skirt=5.0, z_ridge=10.6, z_groove=5.6, name="nef_yb")
    gem = make_faceted_diamond_gem_mm(0.0, -4.0, 7.2, 9.8, z_base=4.2, z_girdle=7.2, z_apex=12.4, name="nef_yg")
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean([yoke, bez, gem], mf.OpType.Add))
    return apply_mw99_dome_wrap(flat, r_horiz=76.0, r_vert=150.0, bridges=[(-36.0, 4.0, 10.4, 2.6, 10.0, "y"), (0.0, -4.0, 10.4, 2.6, 11.0, "y"), (36.0, 4.0, 10.4, 2.6, 10.0, "y")], max_edge_mm=2.0)


def nefer_h02_crossed_waist_sash_chevron() -> mf.Manifold:
    """Nefer's Dramatic Crossed Twin-Blade Gold Waist-Sash Chevron (`01_nefer_ref_1.jpg`, `144 mm` arc, waist-curved!)."""
    # Dramatic swept gold X-chevron ribbons crossing at the navel!
    b1_in = np.array([[-68.0, 26.0], [-28.0, 4.0], [28.0, -14.0], [66.0, -30.0]])
    b1_out = np.array([[-68.0, 38.0], [-28.0, 16.0], [28.0, -2.0], [66.0, -18.0]])
    r1 = build_sculpted_ribbon_mm(b1_in, b1_out, prof_concave_fluted_band(2.0, 8.6, 9.0, 5.6), n_s=130, n_u=32, z_base=-1.8, name="nef_x1")
    r2 = build_sculpted_ribbon_mm(mirror_x(b1_in), mirror_x(b1_out), prof_concave_fluted_band(2.0, 8.6, 9.0, 5.6), n_s=130, n_u=32, z_base=-1.84, name="nef_x2")
    gem = make_faceted_diamond_gem_mm(0.0, 4.0, 10.0, 15.0, z_base=2.2, z_girdle=6.4, z_apex=11.6, name="nef_xg")
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean([r1, r2, gem], mf.OpType.Add))
    return apply_mw99_dome_wrap(flat, r_horiz=106.0, r_vert=None, bridges=[(-40.0, 12.0, 12.0, 2.6, 11.0, "y"), (0.0, 4.0, 12.0, 2.6, 12.0, "y"), (40.0, 12.0, 12.0, 2.6, 11.0, "y")], max_edge_mm=2.0)


def nefer_h03_winged_sleeve_plaque() -> mf.Manifold:
    """Nefer's Winged Emerald-Bezel Sleeve Pendant Plaque (`42 x 74 mm`)."""
    sL = np.array([[-0.8, 36.0], [-14.0, 18.0], [-21.0, -4.0], [-12.0, -24.0], [-0.8, -36.0]])
    base = build_sculpted_ribbon_mm(sL, mirror_x(sL), prof_baroque_keel(1.8, 8.2, 0.50, 0.65, 0.45), n_s=92, n_u=28, z_base=-1.8, min_tip_w_mm=1.0, name="nef_sp")
    gem = make_faceted_diamond_gem_mm(0.0, 2.0, 7.6, 13.5, z_base=2.2, z_girdle=5.8, z_apex=10.6, name="nef_sg")
    m = clip_flat_back_mm(base + gem)
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=24.0, brooch_axis="y", magnets_xy=[(0.0, 0.0, 8.2)])


# ===========================================================================
# C039 — SANGONOMIYA KOKOMI (Watatsumi Island — Inazuma)
# ===========================================================================
def kokomi_h01_pearl_shell_crown() -> mf.Manifold:
    """Kokomi's Curved Watatsumi Pearl-Shell Headband Crown (`01_sangonomiya_kokomi_ref_1.jpg`, `140 mm` arc!)."""
    bL_in = np.array([[-68.0, -5.0], [-34.0, -6.5], [0.0, -7.0]])
    bL_out = np.array([[-68.0, 2.0], [-34.0, 1.0], [0.0, 1.0]])
    band = build_sculpted_ribbon_mm(mirror_loop_L_to_R(bL_in), mirror_loop_L_to_R(bL_out), prof_concave_fluted_band(2.0, 7.2, 7.6, 4.8), n_s=150, n_u=28, z_base=-1.8, name="kok_hb")
    # 5 fanned mermaid sea-shell flutes rising symmetrically at the crown!
    parts = [band]
    for ang_d, h_r in [(-44.0, 24.0), (-22.0, 32.0), (0.0, 38.0), (22.0, 32.0), (44.0, 24.0)]:
        r_L = np.array([[-4.2, 0.0], [-5.2, h_r * 0.65], [-1.0, h_r]])
        parts.append(build_sculpted_ribbon_mm(_rot(r_L, ang_d), _rot(mirror_x(r_L), ang_d), prof_baroque_keel(2.0, 8.8 if ang_d == 0 else 7.6, 0.50, 0.65, 0.42), n_s=48, n_u=22, z_base=-1.6, min_tip_w_mm=1.0, name=f"kok_sh_{ang_d:.0f}"))
    parts.append(make_domed_bead_mm(0.0, 5.0, 7.6, 7.6, z_base=2.0, z_foot=5.8, z_peak=11.4, name="kok_p0"))
    for sx in (-22.0, 22.0, -44.0, 44.0):
        parts.append(make_domed_bead_mm(sx, -1.0, 4.2, 4.2, z_base=1.8, z_foot=5.0, z_peak=8.8, n_ang=20, n_rad=8, name=f"kok_p_{sx:.0f}"))
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean(parts, mf.OpType.Add))
    return apply_mw99_dome_wrap(flat, r_horiz=82.0, r_vert=130.0, bridges=[(-40.0, -2.0, 10.4, 2.6, 10.0, "y"), (0.0, -1.0, 10.4, 2.6, 11.0, "y"), (40.0, -2.0, 10.4, 2.6, 10.0, "y")], max_edge_mm=1.8)


def kokomi_h02_chest_bow_pearl_brooch() -> mf.Manifold:
    """Kokomi's Grand Scalloped Pearl-Crest Chest-Bow Brooch (`02_sangonomiya_kokomi_ref_2.jpg`, `58 x 64 mm`!)."""
    p_in, p_out = _circle_ring(17.5, 25.0, n=96)
    rim = build_closed_ring_ribbon_mm(p_in, p_out, prof_concave_fluted_band(2.0, 8.4, 8.8, 5.4), n_u=32, z_base=-1.8, name="kok_br")
    disc = mf.Manifold.cylinder(5.0, 19.0, 19.0, circular_segments=52).translate([0.0, 0.0, -1.4])
    pearl = make_domed_bead_mm(0.0, 0.0, 13.0, 15.0, z_base=2.0, z_foot=5.8, z_peak=12.4, name="kok_bp")
    parts = [rim, disc, pearl]
    for k in range(8):
        rad = math.radians(k * 45.0)
        parts.append(make_domed_bead_mm(21.2 * math.cos(rad), 21.2 * math.sin(rad), 3.0, 3.0, z_base=2.0, z_foot=5.8, z_peak=9.8, n_ang=18, n_rad=7, name=f"kok_bb_{k}"))
    m = clip_flat_back_mm(mf.Manifold.batch_boolean(parts, mf.OpType.Add))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])


def kokomi_h03_coral_fin_hairclip() -> mf.Manifold:
    """Kokomi's Swept Coral-Fin Ribbon Hairclip (`42 x 66 mm`, MW_66 clip tunnel!)."""
    f1_in = np.array([[-2.0, -24.0], [-14.0, -2.0], [-18.0, 22.0], [-10.0, 34.0]])
    f1_out = np.array([[4.0, -24.0], [10.0, 2.0], [18.0, 22.0], [10.0, 34.0]])
    fin = build_sculpted_ribbon_mm(f1_in, f1_out, prof_baroque_keel(1.8, 8.0, 0.50, 0.65, 0.45), n_s=84, n_u=28, z_base=-1.8, min_tip_w_mm=1.0, name="kok_fin")
    p = make_domed_bead_mm(0.0, -12.0, 6.2, 6.2, z_base=2.0, z_foot=5.6, z_peak=10.6, name="kok_fp")
    m = clip_flat_back_mm(fin + p)
    return add_flat_brooch_rig_mm(m, hair_clip_xy=(0.0, -4.0))


# ===========================================================================
# C040 — VARKA (Grand Master of the Knights of Favonius — Mondstadt)
# ===========================================================================
def varka_h01_grandmaster_chest_crest() -> mf.Manifold:
    """Varka's Bold Sculpted Gold Grand-Master Chest Fleur-Cross Emblem (`01_varka_ref_1.jpg`, `78 x 92 mm`!)."""
    parts = []
    # Vertical spear-fleur lance + horizontal wolf-fang crossbars + central beveled shield!
    vL = np.array([[-1.2, 46.0], [-12.0, 22.0], [-7.5, 0.0], [-11.0, -22.0], [-1.2, -46.0]])
    parts.append(build_sculpted_ribbon_mm(vL, mirror_x(vL), prof_baroque_keel(2.2, 9.6, 0.50, 0.65, 0.48), n_s=96, n_u=28, z_base=-1.8, min_tip_w_mm=1.0, name="vk_v"))
    wL_in = np.array([[-5.0, -2.0], [-22.0, 6.0], [-38.0, 18.0]])
    wL_out = np.array([[-5.0, 10.0], [-24.0, 18.0], [-40.0, 26.0]])
    parts.append(build_sculpted_ribbon_mm(wL_in, wL_out, prof_acanthus_blade(2.0, 2.0, 9.2, 0.45), n_s=64, n_u=24, z_base=-1.75, name="vk_wL"))
    parts.append(build_sculpted_ribbon_mm(mirror_x(wL_in), mirror_x(wL_out), prof_acanthus_blade(2.0, 2.0, 9.2, 0.45), n_s=64, n_u=24, z_base=-1.78, name="vk_wR"))
    parts.append(make_beveled_diamond_bezel_mm(0.0, 4.0, 16.0, 22.0, 12.6, 17.6, 8.8, 12.4, z_base=-1.5, z_skirt=3.4, z_ridge=11.0, z_groove=5.0, name="vk_cb"))
    parts.append(make_faceted_diamond_gem_mm(0.0, 4.0, 8.0, 11.4, z_base=3.8, z_girdle=7.4, z_apex=12.8, name="vk_cg"))
    m = clip_flat_back_mm(mf.Manifold.batch_boolean(parts, mf.OpType.Add))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 2.0), brooch_len=28.0, brooch_axis="x", magnets_xy=[(0.0, 2.0, 8.2)])


def varka_h02_wolf_knight_pauldron() -> mf.Manifold:
    """Varka's Curved Heavy Gold Wolf-Knight Shoulder Pauldron (`01_varka_ref_1.jpg`, `122 x 134 mm`, 2-axis curved!)."""
    sh_L_out = np.array([[-2.0, 66.0], [-40.0, 48.0], [-62.0, 10.0], [-54.0, -34.0], [-32.0, -58.0], [0.0, -66.0]])
    sh_L_in = np.array([[-1.2, 56.0], [-32.0, 40.0], [-51.0, 8.0], [-44.0, -28.0], [-25.0, -49.0], [0.0, -56.0]])
    rim = build_sculpted_ribbon_mm(mirror_loop_L_to_R(sh_L_in), mirror_loop_L_to_R(sh_L_out), prof_concave_fluted_band(2.4, 10.0, 10.6, 6.4), n_s=200, n_u=38, z_base=-1.8, name="vk_pr")
    mid = 0.55 * sh_L_in + 0.45 * sh_L_out
    base = build_sculpted_ribbon_mm(mid, mirror_x(mid), lambda s, u, w: 4.2 + 2.8 * np.power(np.maximum(0.0, 4 * u * (1 - u)), 0.60), n_s=96, n_u=36, z_base=-1.9, name="vk_pb")
    # Raised wolf-claw medial spine + central knight shield crest!
    spine = make_faceted_diamond_gem_mm(0.0, 4.0, 14.0, 44.0, z_base=2.8, z_girdle=7.4, z_apex=12.6, name="vk_ps")
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean([rim, base, spine], mf.OpType.Add))
    return apply_mw99_dome_wrap(flat, r_horiz=64.0, r_vert=125.0, bridges=[(-32.0, 18.0, 18.0, 3.0, 14.0, "y"), (32.0, 18.0, 18.0, 3.0, 14.0, "y"), (0.0, -26.0, 18.0, 3.0, 14.0, "x")], max_edge_mm=2.2)


def varka_h03_knight_knee_greave_shield() -> mf.Manifold:
    """Varka's Curved Articulated Wolf-Knight Knee/Shin Greave Shield (`01_varka_ref_1.jpg`, `84 x 116 mm`)."""
    sh_L_out = np.array([[-1.6, 56.0], [-28.0, 32.0], [-42.0, 0.0], [-30.0, -34.0], [0.0, -56.0]])
    sh_L_in = np.array([[-1.0, 48.0], [-22.0, 26.0], [-34.0, 0.0], [-23.0, -28.0], [0.0, -48.0]])
    rim = build_sculpted_ribbon_mm(mirror_loop_L_to_R(sh_L_in), mirror_loop_L_to_R(sh_L_out), prof_baroque_keel(2.2, 9.2, 0.50, 0.65, 0.50), n_s=170, n_u=32, z_base=-1.8, name="vk_kr")
    mid = 0.55 * sh_L_in + 0.45 * sh_L_out
    base = build_sculpted_ribbon_mm(mid, mirror_x(mid), lambda s, u, w: 4.0 + 2.4 * np.power(np.maximum(0.0, 4 * u * (1 - u)), 0.65), n_s=84, n_u=32, z_base=-1.9, name="vk_kb")
    ridge = make_faceted_diamond_gem_mm(0.0, 0.0, 10.0, 36.0, z_base=2.4, z_girdle=6.8, z_apex=11.4, name="vk_krd")
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean([rim, base, ridge], mf.OpType.Add))
    return apply_mw99_dome_wrap(flat, r_horiz=48.0, r_vert=None, bridges=[(-20.0, 8.0, 14.0, 2.8, 12.0, "y"), (20.0, 8.0, 14.0, 2.8, 12.0, "y")], max_edge_mm=2.0)


# ===========================================================================
# C041 — LYNETTE (Fontaine Magician Assistant)
# ===========================================================================
def lynette_h01_back_bow_baroque_clasp() -> mf.Manifold:
    """Lynette's Grand Back-Bow Baroque Diamond-Scroll Clasp (`02_lynette_ref_2.jpg`, `76 x 54 mm`!)."""
    sL_in = np.array([[-10.0, 6.0], [-26.0, 14.0], [-32.0, 0.0], [-24.0, -14.0], [-10.0, -8.0]])
    sL_out = np.array([[-10.0, 14.0], [-32.0, 22.0], [-40.0, 0.0], [-30.0, -22.0], [-10.0, -16.0]])
    sL = build_sculpted_ribbon_mm(sL_in, sL_out, prof_concave_fluted_band(1.8, 8.4, 8.8, 5.4), n_s=96, n_u=30, z_base=-1.8, name="lyt_sL")
    sR = build_sculpted_ribbon_mm(mirror_x(sL_in), mirror_x(sL_out), prof_concave_fluted_band(1.8, 8.4, 8.8, 5.4), n_s=96, n_u=30, z_base=-1.84, name="lyt_sR")
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 16.5, 25.0, 13.0, 20.0, 9.2, 14.4, z_base=-1.6, z_skirt=3.2, z_ridge=10.6, z_groove=4.8, name="lyt_bb")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 8.4, 13.2, z_base=3.8, z_girdle=7.2, z_apex=12.6, name="lyt_bg")
    m = clip_flat_back_mm(mf.Manifold.batch_boolean([sL, sR, bez, gem], mf.OpType.Add))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])


def lynette_h02_lapel_frog_clasp() -> mf.Manifold:
    """Lynette's Twin-Scroll Magician Lapel Frog-Clasp (`58 x 24 mm`)."""
    cL = np.array([[-29.0, 0.0], [-20.0, 11.0], [-6.0, 7.0], [0.0, 8.5]])
    cB = np.array([[-29.0, 0.0], [-20.0, -11.0], [-6.0, -7.0], [0.0, -8.5]])
    bar = build_sculpted_ribbon_mm(mirror_loop_L_to_R(cB), mirror_loop_L_to_R(cL), prof_baroque_keel(1.8, 7.4, 0.50, 0.65, 0.42), n_s=120, n_u=26, z_base=-1.8, min_tip_w_mm=1.0, name="lyt_fr")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.2, 8.4, z_base=2.2, z_girdle=5.6, z_apex=9.8, name="lyt_fg")
    m = clip_flat_back_mm(bar + gem)
    return add_flat_brooch_rig_mm(m, stitches_xy=[(-18.0, 0.0), (18.0, 0.0)])


def lynette_h03_mini_tophat_crown() -> mf.Manifold:
    """Lynette's Curved Mini Top-Hat Diamond-Scroll Crest (`112 mm` arc, hat-curved!)."""
    bL_in = np.array([[-54.0, -4.0], [-26.0, -5.0], [0.0, -5.5]])
    bL_out = np.array([[-54.0, 2.5], [-26.0, 2.0], [0.0, 1.5]])
    band = build_sculpted_ribbon_mm(mirror_loop_L_to_R(bL_in), mirror_loop_L_to_R(bL_out), prof_concave_fluted_band(1.8, 7.2, 7.6, 4.8), n_s=130, n_u=28, z_base=-1.8, name="lyt_hb")
    bez = make_beveled_diamond_bezel_mm(0.0, 8.0, 14.0, 21.0, 11.2, 16.8, 7.8, 12.0, z_base=-1.6, z_skirt=3.0, z_ridge=9.8, z_groove=4.6, name="lyt_hbez")
    gem = make_faceted_diamond_gem_mm(0.0, 8.0, 7.2, 11.0, z_base=3.6, z_girdle=6.8, z_apex=11.6, name="lyt_hgem")
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean([band, bez, gem], mf.OpType.Add))
    return apply_mw99_dome_wrap(flat, r_horiz=76.0, r_vert=None, bridges=[(-30.0, -1.0, 10.4, 2.6, 10.0, "y"), (30.0, -1.0, 10.4, 2.6, 10.0, "y")], max_edge_mm=1.8)


# ===========================================================================
# C042 — EMILIE (Fontaine Perfumer)
# ===========================================================================
def emilie_h01_beret_botanical_crest() -> mf.Manifold:
    """Emilie's Curved Perfume-Finial Beret Crown Crest (`01_emilie_ref_1.jpg` inset, `114 mm` arc!)."""
    wL_in = np.array([[-56.0, -2.0], [-34.0, 8.0], [-14.0, 10.0], [-4.0, 0.0]])
    wL_out = np.array([[-58.0, 4.0], [-36.0, 16.0], [-14.0, 18.0], [-4.0, 10.0]])
    wL = build_sculpted_ribbon_mm(wL_in, wL_out, prof_acanthus_blade(1.8, 1.8, 8.2, 0.45), n_s=84, n_u=26, z_base=-1.8, name="em_wL")
    wR = build_sculpted_ribbon_mm(mirror_x(wL_in), mirror_x(wL_out), prof_acanthus_blade(1.8, 1.8, 8.2, 0.45), n_s=84, n_u=26, z_base=-1.84, name="em_wR")
    vial = make_domed_bead_mm(0.0, 6.0, 10.0, 15.0, z_base=-1.5, z_foot=5.4, z_peak=11.6, name="em_vial")
    flat = clip_flat_back_mm(mf.Manifold.batch_boolean([wL, wR, vial], mf.OpType.Add))
    return apply_mw99_dome_wrap(flat, r_horiz=78.0, r_vert=None, bridges=[(-32.0, 8.0, 10.4, 2.6, 10.0, "y"), (0.0, 6.0, 10.4, 2.6, 11.0, "y"), (32.0, 8.0, 10.4, 2.6, 10.0, "y")], max_edge_mm=1.8)


def emilie_h02_botanical_waist_clasp() -> mf.Manifold:
    """Emilie's Gilded Botanical Twin-Leaf Bodice Waist Clasp (`01_emilie_ref_1.jpg`, `76 x 54 mm`!)."""
    # 2 sweeping gold floral wings spreading outward from a central diamond waist jewel!
    l1_in = np.array([[-4.0, -4.0], [-20.0, 4.0], [-36.0, 18.0]])
    l1_out = np.array([[-4.0, 8.0], [-22.0, 16.0], [-38.0, 26.0]])
    l2_in = np.array([[-4.0, -14.0], [-18.0, -12.0], [-30.0, -4.0]])
    l2_out = np.array([[-4.0, -4.0], [-20.0, -2.0], [-32.0, 4.0]])
    parts = [
        build_sculpted_ribbon_mm(l1_in, l1_out, prof_acanthus_blade(1.8, 1.8, 8.4, 0.45), n_s=64, n_u=24, z_base=-1.8, name="em_l1L"),
        build_sculpted_ribbon_mm(mirror_x(l1_in), mirror_x(l1_out), prof_acanthus_blade(1.8, 1.8, 8.4, 0.45), n_s=64, n_u=24, z_base=-1.83, name="em_l1R"),
        build_sculpted_ribbon_mm(l2_in, l2_out, prof_acanthus_blade(1.8, 1.8, 7.6, 0.45), n_s=56, n_u=22, z_base=-1.75, name="em_l2L"),
        build_sculpted_ribbon_mm(mirror_x(l2_in), mirror_x(l2_out), prof_acanthus_blade(1.8, 1.8, 7.6, 0.45), n_s=56, n_u=22, z_base=-1.78, name="em_l2R"),
        make_beveled_diamond_bezel_mm(0.0, 0.0, 12.5, 19.0, 9.8, 15.0, 6.8, 10.6, z_base=-1.6, z_skirt=3.0, z_ridge=10.2, z_groove=4.6, name="em_wb"),
        make_faceted_diamond_gem_mm(0.0, 0.0, 6.2, 9.8, z_base=3.6, z_girdle=6.8, z_apex=11.8, name="em_wg"),
    ]
    m = clip_flat_back_mm(mf.Manifold.batch_boolean(parts, mf.OpType.Add))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=24.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])


def emilie_h03_perfume_tassel_bell() -> mf.Manifold:
    """Emilie's Sculpted Fluted Gold Tear-Vial Back-Ribbon Tassel Bell (`02_emilie_ref_2.jpg`, prints upright 0 supports!)."""
    prof = _ccw([
        [9.5, 0.0], [14.5, 0.0], [15.2, 2.2], [12.5, 8.0], [10.0, 18.0], [11.5, 20.0],
        [9.5, 22.0], [5.8, 30.0], [0.0, 32.0], [0.0, 27.5], [4.5, 25.5], [7.5, 16.0], [9.5, 4.0],
    ])
    bell = mf.Manifold.revolve(mf.CrossSection([prof]), circular_segments=56)
    plinth = mf.Manifold.cylinder(3.2, 5.2, 4.0, circular_segments=28).translate([0.0, 0.0, 30.2])
    bail = (mf.Manifold.cylinder(4.6, 5.6, 5.6, circular_segments=28) - mf.Manifold.cylinder(6.4, 2.5, 2.5, circular_segments=24).translate([0.0, 0.0, -0.8])).rotate([90.0, 0.0, 0.0]).translate([0.0, 2.3, 35.0])
    return clip_flat_back_mm(bell + plinth + bail)


def build_wave4a():
    only = set(sys.argv[1:])
    specs = [
        {
            "code": "C033", "slug": "Chasca", "name": "Chasca (Flower-Feather Clan - Natlan)",
            "palette": ["#DCB24A", "#7A2838"],
            "plate_groups": [("main", "Hero Hat Crest, Spur & Feather Clasps", "#DCB24A", 1), ("accent", "Harness Studs & Drops", "#7A2838", 2)],
            "parts": [
                {"id": "H01", "slug": "Chasca_WingedFalcon_Hat_Crest_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True,
                 "zone": "Cowboy Hat Front Crown", "mount": "MW_100 Hat-Curved (R=86mm) + 3 diamond-roof bridges + 6 eyelets", "builder": chasca_h01_hat_falcon_crest},
                {"id": "H02", "slug": "Chasca_Winged_Spur_Belt_Buckle", "qty": 2, "hero": True, "curved": False, "needs_supports": False,
                 "zone": "Boot Spurs & Hip Belt", "mount": "Dead-flat Z=0 (0 supports): 24mm brooch bay + Ø8mm magnet", "builder": chasca_h02_winged_spur_buckle},
                {"id": "H03", "slug": "Chasca_Layered_Feather_Lapel_Clasp", "qty": 2, "hero": True, "curved": False, "needs_supports": False,
                 "zone": "Jacket Lapels & Hip Sash", "mount": "Dead-flat Z=0: 24mm brooch bay + Ø8mm magnet", "builder": chasca_h03_feather_lapel_clasp},
                {"id": "P04", "slug": "Harness_Diamond_Stud", "qty": 10, "zone": "Bodice Straps & Boots", "mount": "Dead-flat Z=0: flush stitch tunnel", "plate_group": "accent",
                 "builder": lambda: motif_faceted_stud_or_button(22.0, "diamond", 4.8, "stitch")},
                {"id": "P05", "slug": "Feather_Spear_Pendant_Drop", "qty": 4, "zone": "Hat & Cape Chains", "mount": "Dead-flat Z=0: reinforced jump-ring eyelet", "plate_group": "accent",
                 "builder": lambda: motif_pendant_drop(20.0, 44.0, "spear", 5.0)},
                {"id": "P06", "slug": "Cord_Aglet_Tip", "qty": 4, "zone": "Drawstrings & Laces", "mount": "Prints upright (0 supports): knot chamber", "plate_group": "main",
                 "builder": lambda: motif_cord_aglet(10.0, 22.0)},
            ],
        },
        {
            "code": "C034", "slug": "Escoffier", "name": "Escoffier (Fontaine Chef-Patissier)",
            "palette": ["#E0BA58", "#B83248"],
            "plate_groups": [("main", "Hero Chef Crown, Trident & Heart Brooch", "#E0BA58", 1), ("accent", "Collar Tips & Coat Buttons", "#B83248", 2)],
            "parts": [
                {"id": "H01", "slug": "Escoffier_Scalloped_ChefCrown_Hat_Emblem_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True,
                 "zone": "Chef Toque Hat Front", "mount": "MW_100 Hat-Curved (R=76mm) + 3 diamond-roof bridges + 6 eyelets", "builder": escoffier_h01_chef_crown_crest},
                {"id": "H02", "slug": "Escoffier_DevilTail_Trident_Fork_Finial", "qty": 1, "hero": True, "curved": False, "needs_supports": False,
                 "zone": "Red Devil-Tail Tip", "mount": "Dead-flat Z=0 (0 supports): heavy 3-prong fork + rear tie bore", "builder": escoffier_h02_trident_fork_tail_tip},
                {"id": "H03", "slug": "Escoffier_Baroque_HeartScroll_Apron_Brooch", "qty": 1, "hero": True, "curved": False, "needs_supports": False,
                 "zone": "Center Chest Bow / Apron", "mount": "Dead-flat Z=0: 24mm brooch bay + Ø8mm magnet", "builder": escoffier_h03_baroque_heart_brooch},
                {"id": "P04", "slug": "Chef_Collar_Point_Tip", "qty": 2, "zone": "Collar Points", "mount": "Click-in collar pinch clip slot", "plate_group": "accent",
                 "builder": lambda: motif_collar_tip_spear(26.0, 32.0, True)},
                {"id": "P05", "slug": "Click_In_Collar_Pinch_Clip", "qty": 2, "zone": "Collar Clip Backings", "mount": "Flat Z=0 (100% infill spring clip)", "plate_group": "accent", "infill_override": "100%",
                 "builder": lambda: build_click_in_collar_pinch_clip()},
                {"id": "P06", "slug": "Chef_Coat_Gold_Button", "qty": 8, "zone": "Double-Breasted Bodice", "mount": "Dead-flat Z=0: flush stitch tunnel", "plate_group": "main",
                 "builder": lambda: motif_faceted_stud_or_button(18.0, "round", 4.6, "stitch")},
                {"id": "P07", "slug": "Apron_Ribbon_Aglet", "qty": 4, "zone": "Ribbon Ends", "mount": "Prints upright (0 supports)", "plate_group": "main",
                 "builder": lambda: motif_cord_aglet(9.5, 20.0)},
            ],
        },
        {
            "code": "C035", "slug": "Xiao", "name": "Xiao (Vigilant Yaksha - Liyue)",
            "palette": ["#DCB654", "#28363E"],
            "plate_groups": [("main", "Hero Yaksha Mask & Shoulder Armor", "#28363E", 1), ("accent", "Vajra Clasps, Buckles & Aglets", "#DCB654", 2)],
            "parts": [
                {"id": "H01a", "slug": "Xiao_Vigilant_Yaksha_Mask_Curved_Rigged", "qty": 1, "hero": True, "curved": True, "needs_supports": True,
                 "zone": "Face / Side-Head Mask", "mount": "MW_100 2-Axis Face-Curved (R=76/128mm) + twin 14mm elastic bridges + crown clip bridge", "builder": lambda: xiao_h01_yaksha_mask(True)},
                {"id": "H01b", "slug": "Xiao_Vigilant_Yaksha_Mask_Curved_Clean", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "optional_clean": True,
                 "zone": "Yaksha Mask (Clean Shell)", "mount": "MW_100 2-Axis Face-Curved clean inner shell", "builder": lambda: xiao_h01_yaksha_mask(False)},
                {"id": "H02", "slug": "Xiao_CenserFlame_Shoulder_Guard_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True,
                 "zone": "Left Shoulder Armor", "mount": "MW_100 Shoulder-Curved (R=54/120mm) + twin 12mm strap bridges", "builder": xiao_h02_censer_shoulder_guard},
                {"id": "H03", "slug": "Xiao_Yaksha_Vajra_Sleeve_Clasp", "qty": 2, "hero": True, "curved": False, "needs_supports": False,
                 "zone": "Upper Arm & Sleeve Bands", "mount": "Dead-flat Z=0: twin flush stitch tunnels", "plate_group": "accent", "builder": xiao_h03_vajra_sleeve_clasp},
                {"id": "P04", "slug": "Waist_Diamond_Belt_Buckle", "qty": 2, "zone": "Waist Sash & Arm Straps", "mount": "Dead-flat Z=0: open pass-through frame", "plate_group": "accent",
                 "builder": lambda: motif_belt_buckle_frame(48.0, 32.0, "diamond", 5.2)},
                {"id": "P05", "slug": "Liyue_Cord_Tassel_Aglet", "qty": 6, "zone": "Sash & Pendant Cords", "mount": "Prints upright (0 supports)", "plate_group": "accent",
                 "builder": lambda: motif_cord_aglet(10.5, 24.0)},
            ],
        },
        {
            "code": "C036", "slug": "Venti", "name": "Venti (Barbatos / Anemo Archon - Mondstadt)",
            "palette": ["#DCB452", "#2C8A78"],
            "plate_groups": [("main", "Hero Corset Lyre, Pinwheel & Brooch", "#DCB452", 1), ("accent", "Cape Trim & Corset Studs", "#2C8A78", 2)],
            "parts": [
                {"id": "H01", "slug": "Venti_WindLyre_Corset_Yoke_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True,
                 "zone": "Front Corset Waistband", "mount": "MW_100 Waist-Curved (R=102mm) + 3 diamond-roof bridges + 6 eyelets", "builder": venti_h01_corset_lyre_yoke},
                {"id": "H02", "slug": "Venti_Anemo_4Blade_Pinwheel_Waist_Badge", "qty": 1, "hero": True, "curved": False, "needs_supports": False,
                 "zone": "Left Hip Sash Ribbon", "mount": "Dead-flat Z=0 (0 supports): 24mm brooch bay + Ø8mm magnet", "builder": venti_h02_anemo_pinwheel_badge},
                {"id": "H03", "slug": "Venti_CapeBow_Emerald_Teardrop_Brooch", "qty": 1, "hero": True, "curved": False, "needs_supports": False,
                 "zone": "Center Throat Cape Bow", "mount": "Dead-flat Z=0: 22mm brooch bay + Ø8mm magnet", "builder": venti_h03_cape_bow_brooch},
                {"id": "P04", "slug": "Cape_Hem_Leaf_Applique", "qty": 6, "zone": "Green Cape Scallop Hem", "mount": "Dead-flat Z=0: flush stitch tunnel", "plate_group": "accent",
                 "builder": lambda: motif_faceted_stud_or_button(26.0, "diamond", 4.8, "stitch")},
                {"id": "P05", "slug": "Corset_Gold_Button_Stud", "qty": 8, "zone": "Corset & Shorts Trim", "mount": "Dead-flat Z=0: flush stitch tunnel", "plate_group": "main",
                 "builder": lambda: motif_faceted_stud_or_button(16.0, "round", 4.4, "stitch")},
                {"id": "P06", "slug": "Cape_Cord_Aglet", "qty": 4, "zone": "Cape & Beret Ties", "mount": "Prints upright (0 supports)", "plate_group": "main",
                 "builder": lambda: motif_cord_aglet(9.5, 22.0)},
            ],
            "flagged": [
                {"name": "Beret Cecilia Flower Bouquet", "print_qty": 1, "ref_file": "01_venti_ref_1.jpg",
                 "reason": "Multi-petal organic botanical flower best sculpted organically or assembled with silk petals."}
            ],
        },
        {
            "code": "C037", "slug": "Durin", "name": "Durin (Dragon - Mondstadt / Simulanka)",
            "palette": ["#C8CDD6", "#6A2B5E"],
            "plate_groups": [("main", "Hero Dragon Heart Brooch, Spine & Collar Tips", "#C8CDD6", 1), ("accent", "Seam Studs, Drops & Clips", "#6A2B5E", 2)],
            "parts": [
                {"id": "H01", "slug": "Durin_Draconic_HeartScroll_Cravat_Brooch", "qty": 1, "hero": True, "curved": False, "needs_supports": False,
                 "zone": "Center Throat Cravat", "mount": "Dead-flat Z=0 (0 supports): 28mm brooch bay + Ø8mm magnet", "builder": durin_h01_draconic_heart_brooch},
                {"id": "H02", "slug": "Durin_Back_WingSpine_Dragon_Crest", "qty": 1, "hero": True, "curved": False, "needs_supports": False,
                 "zone": "Upper Back Coat Spine", "mount": "Dead-flat Z=0: 28mm brooch bay + Ø8mm magnet", "builder": durin_h02_back_dragon_spine_crest},
                {"id": "H03", "slug": "Durin_Gothic_Dragon_CollarPoint_Guard", "qty": 4, "hero": True, "curved": False, "needs_supports": False,
                 "zone": "Coat Collar & Lapel Points", "mount": "Dead-flat Z=0: twin flush stitch tunnels", "builder": durin_h03_gothic_collar_tip},
                {"id": "P04", "slug": "Seam_Faceted_Diamond_Stud", "qty": 10, "zone": "Coat Seams, Cuffs & Vest", "mount": "Dead-flat Z=0: flush stitch tunnel", "plate_group": "accent",
                 "builder": lambda: motif_faceted_stud_or_button(18.0, "diamond", 4.6, "stitch")},
                {"id": "P05", "slug": "Hanging_Dagger_Pendant_Drop", "qty": 4, "zone": "Coat Tails & Chains", "mount": "Dead-flat Z=0: reinforced jump-ring eyelet", "plate_group": "accent",
                 "builder": lambda: motif_pendant_drop(20.0, 46.0, "spear", 5.0)},
                {"id": "P06", "slug": "Cord_Tail_Aglet_Tip", "qty": 4, "zone": "Ribbon & Cord Ends", "mount": "Prints upright (0 supports)", "plate_group": "main",
                 "builder": lambda: motif_cord_aglet(10.0, 22.0)},
            ],
            "flagged": [
                {"name": "Articulated Purple-Black Dragon Wings", "print_qty": 2, "ref_file": "01_durin_ref_1.jpg",
                 "reason": "Large full-back veined organic bat/dragon wing assemblies require dedicated multi-part wing prop rigging beyond garment hardware."}
            ],
        },
        {
            "code": "C038", "slug": "Nefer", "name": "Nefer (Nod-Krai - Song of the Welkin Moon)",
            "palette": ["#DCB454", "#248C5E"],
            "plate_groups": [("main", "Hero Collar Yoke, Crossed Sash & Sleeve Plaques", "#DCB454", 1), ("accent", "Bangles, Rings & Studs", "#248C5E", 2)],
            "parts": [
                {"id": "H01", "slug": "Nefer_Gold_ShoulderCollar_Torque_Yoke_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True,
                 "zone": "Front Neck / Collarbone", "mount": "MW_100 Neck-Curved (R=76/150mm) + 3 diamond-roof bridges + 6 eyelets", "builder": nefer_h01_curved_collar_torque_yoke},
                {"id": "H02", "slug": "Nefer_Crossed_TwinBlade_WaistSash_Chevron_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True,
                 "zone": "Front Waist Sash Cross", "mount": "MW_100 Waist-Curved (R=106mm) + 3 diamond-roof bridges + 6 eyelets", "builder": nefer_h02_crossed_waist_sash_chevron},
                {"id": "H03", "slug": "Nefer_Winged_Emerald_Sleeve_Plaque", "qty": 2, "hero": True, "curved": False, "needs_supports": False,
                 "zone": "Hanging Wing Sleeves", "mount": "Dead-flat Z=0: 24mm brooch bay + Ø8mm magnet", "builder": nefer_h03_winged_sleeve_plaque},
                {"id": "P04", "slug": "Split_Gold_Wrist_Bangle", "qty": 2, "curved": True, "zone": "Wrists", "mount": "Ergonomic open split bangle (prints upright, 0 supports!)", "plate_group": "main",
                 "builder": lambda: motif_ring_or_bangle(60.0, 11.0, 2.8, 18.0, False)},
                {"id": "P05", "slug": "Finger_Claw_Armor_Ring", "qty": 4, "curved": True, "zone": "Fingers", "mount": "Open adjustable claw ring (prints upright, 0 supports!)", "plate_group": "accent",
                 "builder": lambda: motif_ring_or_bangle(18.5, 10.0, 2.0, 3.5, True)},
                {"id": "P06", "slug": "Emerald_Diamond_Dress_Stud", "qty": 6, "zone": "Dress Hem & Straps", "mount": "Dead-flat Z=0: flush stitch tunnel", "plate_group": "accent",
                 "builder": lambda: motif_faceted_stud_or_button(20.0, "diamond", 4.8, "stitch")},
            ],
        },
        {
            "code": "C039", "slug": "Sangonomiya_Kokomi", "name": "Sangonomiya Kokomi (Watatsumi Island - Inazuma)",
            "palette": ["#E8D2A4", "#4A82C8"],
            "plate_groups": [("main", "Hero Shell Crown, Bow Pearl Brooch & Fin Clips", "#E8D2A4", 1), ("accent", "Rosettes & Hydro Drops", "#4A82C8", 2)],
            "parts": [
                {"id": "H01", "slug": "Kokomi_Watatsumi_PearlShell_Crown_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True,
                 "zone": "Crown / Hair Headband", "mount": "MW_100 Head-Curved (R=82/130mm) + 3 diamond-roof bridges + 6 eyelets", "builder": kokomi_h01_pearl_shell_crown},
                {"id": "H02", "slug": "Kokomi_ChestBow_Scalloped_Pearl_Brooch", "qty": 1, "hero": True, "curved": False, "needs_supports": False,
                 "zone": "Center Chest Ribbon Bow", "mount": "Dead-flat Z=0: 28mm brooch bay + Ø8mm magnet", "builder": kokomi_h02_chest_bow_pearl_brooch},
                {"id": "H03", "slug": "Kokomi_CoralFin_Ribbon_Hairclip", "qty": 2, "hero": True, "curved": False, "needs_supports": False,
                 "zone": "Side Hair / Twin Ribbon Ties", "mount": "Dead-flat Z=0: recessed MW_66 hair-clip tunnel", "builder": kokomi_h03_coral_fin_hairclip},
                {"id": "P04", "slug": "Pearl_Shell_Waist_Rosette", "qty": 2, "zone": "Obi & Side Ties", "mount": "Dead-flat Z=0: magnet + stitch tunnels", "plate_group": "accent",
                 "builder": lambda: motif_rosette_flower_clasp(34.0, 5, 5.4, "magnet_stitch")},
                {"id": "P05", "slug": "Hydro_Teardrop_Pendant", "qty": 4, "zone": "Sleeve & Obi Tassels", "mount": "Dead-flat Z=0: reinforced jump-ring eyelet", "plate_group": "accent",
                 "builder": lambda: motif_pendant_drop(20.0, 42.0, "diamond", 5.0)},
                {"id": "P06", "slug": "Obi_Cord_Aglet", "qty": 4, "zone": "Back Obi Cord Ends", "mount": "Prints upright (0 supports)", "plate_group": "main",
                 "builder": lambda: motif_cord_aglet(10.0, 22.0)},
            ],
        },
        {
            "code": "C040", "slug": "Varka", "name": "Varka (Grand Master - Knights of Favonius)",
            "palette": ["#DCB24A", "#245C68"],
            "plate_groups": [("main", "Hero Pauldrons, Greaves & Grand-Master Crest", "#DCB24A", 1), ("accent", "Belt Buckles & Coat Studs", "#245C68", 2)],
            "parts": [
                {"id": "H01", "slug": "Varka_GrandMaster_Chest_FleurCross_Crest", "qty": 1, "hero": True, "curved": False, "needs_supports": False,
                 "zone": "Center Chest Surcoat", "mount": "Dead-flat Z=0: 28mm brooch bay + Ø8mm magnet", "builder": varka_h01_grandmaster_chest_crest},
                {"id": "H02", "slug": "Varka_Heavy_WolfKnight_Shoulder_Pauldron_Curved", "qty": 2, "hero": True, "curved": True, "needs_supports": True,
                 "zone": "Left & Right Shoulders", "mount": "MW_100 2-Axis Shoulder-Curved (R=64/125mm) + 3-point 18mm strap bridges", "builder": varka_h02_wolf_knight_pauldron},
                {"id": "H03", "slug": "Varka_WolfKnight_KneeGreave_Shield_Curved", "qty": 2, "hero": True, "curved": True, "needs_supports": True,
                 "zone": "Left & Right Knees / Shins", "mount": "MW_100 Limb-Curved (R=48mm) + twin 14mm strap bridges", "builder": varka_h03_knight_knee_greave_shield},
                {"id": "P04", "slug": "Heavy_Knight_Belt_Buckle", "qty": 2, "zone": "Waist & Baldric Belts", "mount": "Dead-flat Z=0: open pass-through frame", "plate_group": "accent",
                 "builder": lambda: motif_belt_buckle_frame(58.0, 42.0, "rect", 5.8)},
                {"id": "P05", "slug": "Coat_Lapel_Spear_Stud", "qty": 8, "zone": "Coat Lapels & Hem Trim", "mount": "Dead-flat Z=0: flush stitch tunnel", "plate_group": "accent",
                 "builder": lambda: motif_faceted_stud_or_button(22.0, "diamond", 5.0, "stitch")},
                {"id": "P06", "slug": "Cape_Chain_Anchor_Buckle", "qty": 2, "zone": "Collar Cape Cloak Chain", "mount": "Dead-flat Z=0: open hex frame", "plate_group": "main",
                 "builder": lambda: motif_belt_buckle_frame(38.0, 28.0, "hex", 5.2)},
            ],
        },
        {
            "code": "C041", "slug": "Lynette", "name": "Lynette (Fontaine Magician Assistant)",
            "palette": ["#DCB250", "#2A7278"],
            "plate_groups": [("main", "Hero Back-Bow Clasp, Frog Clasps & Hat Crest", "#DCB250", 1), ("accent", "Collar Tips, Clips & Studs", "#2A7278", 2)],
            "parts": [
                {"id": "H01", "slug": "Lynette_BackBow_Baroque_Diamond_Clasp", "qty": 1, "hero": True, "curved": False, "needs_supports": False,
                 "zone": "Grand Rear Bow Center", "mount": "Dead-flat Z=0: 28mm brooch bay + Ø8mm magnet", "builder": lynette_h01_back_bow_baroque_clasp},
                {"id": "H02", "slug": "Lynette_Magician_Lapel_Frog_Clasp", "qty": 2, "hero": True, "curved": False, "needs_supports": False,
                 "zone": "Front Corset / Jacket Frog Closures", "mount": "Dead-flat Z=0: twin flush stitch tunnels", "builder": lynette_h02_lapel_frog_clasp},
                {"id": "H03", "slug": "Lynette_MiniTopHat_Diamond_Crest_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True,
                 "zone": "Mini Top-Hat Front Band", "mount": "MW_100 Hat-Curved (R=76mm) + twin diamond-roof bridges", "builder": lynette_h03_mini_tophat_crown},
                {"id": "P04", "slug": "Collar_Point_Spear_Tip", "qty": 2, "zone": "Shirt Collar Points", "mount": "Click-in collar pinch clip slot", "plate_group": "accent",
                 "builder": lambda: motif_collar_tip_spear(26.0, 32.0, True)},
                {"id": "P05", "slug": "Click_In_Collar_Pinch_Clip", "qty": 2, "zone": "Collar Clip Backings", "mount": "Flat Z=0 (100% infill spring clip)", "plate_group": "accent", "infill_override": "100%",
                 "builder": lambda: build_click_in_collar_pinch_clip()},
                {"id": "P06", "slug": "Corset_Diamond_Stud", "qty": 8, "zone": "Bodice & Garter Straps", "mount": "Dead-flat Z=0: flush stitch tunnel", "plate_group": "accent",
                 "builder": lambda: motif_faceted_stud_or_button(18.0, "diamond", 4.6, "stitch")},
                {"id": "P07", "slug": "Bow_Tail_Diamond_Drop", "qty": 4, "zone": "Checkered Bow Tails", "mount": "Dead-flat Z=0: jump-ring eyelet", "plate_group": "main",
                 "builder": lambda: motif_pendant_drop(18.0, 40.0, "diamond", 4.8)},
            ],
            "flagged": [
                {"name": "Plush Cat Ears & Articulated Cat Tail", "print_qty": 1, "ref_file": "01_lynette_ref_1.jpg",
                 "reason": "Soft faux-fur plush ears and articulated tail are fabric/fur fabrication pieces rather than rigid FDM garment hardware."}
            ],
        },
        {
            "code": "C042", "slug": "Emilie", "name": "Emilie (Fontaine Perfumer)",
            "palette": ["#DCB654", "#246B48"],
            "plate_groups": [("main", "Hero Beret Crest, Botanical Waist Clasp & Vial Bells", "#DCB654", 1), ("accent", "Rosettes, Buckles & Studs", "#246B48", 2)],
            "parts": [
                {"id": "H01", "slug": "Emilie_PerfumeFinial_Beret_Crest_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True,
                 "zone": "Beret Hat Front Trim", "mount": "MW_100 Hat-Curved (R=78mm) + 3 diamond-roof bridges + 6 eyelets", "builder": emilie_h01_beret_botanical_crest},
                {"id": "H02", "slug": "Emilie_Botanical_TwinLeaf_Waist_Clasp", "qty": 1, "hero": True, "curved": False, "needs_supports": False,
                 "zone": "Center Bodice Waistline", "mount": "Dead-flat Z=0: 24mm brooch bay + Ø8mm magnet", "builder": emilie_h02_botanical_waist_clasp},
                {"id": "H03", "slug": "Emilie_Fluted_TearVial_Tassel_Bell", "qty": 2, "hero": True, "curved": False, "needs_supports": False,
                 "zone": "Back Ribbon Trailing Tips", "mount": "Hollow upright gold perfume-vial bell + top bail (0 supports!)", "builder": emilie_h03_perfume_tassel_bell},
                {"id": "P04", "slug": "Botanical_Collar_Rosette", "qty": 2, "zone": "Neckline & Shoulder Straps", "mount": "Dead-flat Z=0: magnet + stitch tunnels", "plate_group": "accent",
                 "builder": lambda: motif_rosette_flower_clasp(30.0, 5, 5.2, "magnet_stitch")},
                {"id": "P05", "slug": "Skirt_Filigree_Diamond_Stud", "qty": 6, "zone": "Skirt Panel Trim", "mount": "Dead-flat Z=0: flush stitch tunnel", "plate_group": "accent",
                 "builder": lambda: motif_faceted_stud_or_button(20.0, "diamond", 4.6, "stitch")},
                {"id": "P06", "slug": "Thigh_Garter_Buckle", "qty": 2, "zone": "Leg Garter Straps", "mount": "Dead-flat Z=0: open frame", "plate_group": "main",
                 "builder": lambda: motif_belt_buckle_frame(36.0, 26.0, "rect", 4.8)},
            ],
        },
    ]

    for sp in specs:
        if only and sp["code"] not in only:
            continue
        run_character_build(sp, render_blender=True)
    print("\nWAVE 4A (C033-C042) COMPLETE!")


if __name__ == "__main__":
    build_wave4a()
