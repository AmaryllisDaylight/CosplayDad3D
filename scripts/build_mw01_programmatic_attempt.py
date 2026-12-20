#!/usr/bin/env python3
"""
EmberCore MW_01 Bracer — Zero-Tripo Programmatic Stress-Test (`build_mw01_programmatic_attempt.py` — v2)
========================================================================================================
Direct v1 -> v2 upgrade driven by our honest side-by-side visual autopsy against Kevin's reference image:
  1. KILLED Swiss-cheese punched web -> replaced with TRUE AIRY ORGANIC BRANCHING VINE-RIBS
     (`60-68%` open glowing windows, rounded tubular gothic vine tracery, zero cookie-cutter slab!).
  2. FIXED Silhouette Proportions -> dramatic tall concave Gothic elbow spire, sweeping upturned
     bat-wing side horns, sleek aggressive elbow-to-wrist taper, ZERO light-leaking gap between Tier 1 & 2!
  3. BEEFED UP Baroque Bas-Relief -> chunky high-relief scrolls + big graduated pearls filling 85%
     of Tier 1's apron, and thick DOWNWARD-CURLING sculpted Ram's-Horn wrist volutes (no skinny J-hooks!).
"""

from __future__ import annotations

import math
from pathlib import Path
import sys
import time

import manifold3d as mf
import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
BLITZ_DIR = REPO_ROOT / "generators" / "viral_makerworld_suite"
for _p in (SCRIPT_DIR, BLITZ_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import blitz_cad_qa as qa
import cap_primitives_lib as cp
import build_flat_filigree_panel_study as ff
import embercore_armor_forge as af
import path_config


def add_mirrored_molding(
    parts: list[mf.Manifold],
    pts_r: np.ndarray,
    hw: np.ndarray | float,
    hz: np.ndarray | float,
    z_floor: float,
    n_flutes: int = 1,
    flute_depth: float = 0.40,
    start_cap: str = "round",
    end_cap: str = "round",
    name: str = "m",
) -> None:
    """Sweep a repousse/fluted rib symmetrically on BOTH right (`+x`) and left (`-x`) sides."""
    n = len(pts_r)
    hw_a = np.broadcast_to(np.asarray(hw, dtype=np.float64), (n,))
    hz_a = np.broadcast_to(np.asarray(hz, dtype=np.float64), (n,))
    for sx in (1.0, -1.0):
        p = pts_r.copy()
        p[:, 0] *= sx
        hw_q, hz_q = hw_a, hz_a
        sc, ec = start_cap, end_cap
        if sx < 0.0:
            p = p[::-1]
            hw_q = hw_a[::-1]
            hz_q = hz_a[::-1]
            sc, ec = end_cap, start_cap
        parts.append(
            af.sweep_repousse_molding(
                p, half_w=hw_q, height_z=hz_q, z_floor=z_floor,
                n_flutes=n_flutes, flute_depth_frac=flute_depth,
                start_cap=sc, end_cap=ec, name=f"{name}_{sx:+.0f}"
            )
        )


# ==============================================================================
# SECTION 1: TIER 1 — DRAMATIC GOTHIC ELBOW CORONET (`v in [+20..+126]`, PROUD!)
# ==============================================================================
def build_tier1_elbow_coronet_v2() -> list[mf.Manifold]:
    z0 = 3.4
    parts: list[mf.Manifold] = []

    # 1A. Dramatic Concave Ogee Elbow Spire `(0, 126)` + Sweeping Bat-Wing Horns `(±75, 84)`!
    t1_segs = [
        # Concave ogee elbow spire sweeping gracefully down to shoulder clasp `(23, 94)`
        ([(0.0, 126.0), (8.5, 110.0), (17.0, 99.0), (24.0, 93.0)], 22),
        # Deep concave bat-wing sweep shooting OUT & UP to sharp upturned horn tip `(74, 86)`!
        ([(24.0, 93.0), (38.0, 81.5), (56.0, 79.0), (74.0, 86.0)], 22),
        # Sweeping underside of wing-horn curving inward to lower coronet cheek `(55, 44)`
        ([(74.0, 86.0), (67.0, 67.0), (57.0, 48.0)], 18),
        # Bold lower V-chevron overhang dipping deeply to `(0, 20)`!
        ([(57.0, 48.0), (38.0, 46.5), (18.0, 36.5), (0.0, 20.0)], 22),
        # Exact mirror left side
        ([(0.0, 20.0), (-18.0, 36.5), (-38.0, 46.5), (-57.0, 48.0)], 22),
        ([(-57.0, 48.0), (-67.0, 67.0), (-74.0, 86.0)], 18),
        ([(-74.0, 86.0), (-56.0, 79.0), (-38.0, 81.5), (-24.0, 93.0)], 22),
        ([(-24.0, 93.0), (-17.0, 99.0), (-8.5, 110.0), (0.0, 126.0)], 22),
    ]
    t1_loop, _ = af.build_closed_piecewise_contour(t1_segs)

    # Outer forged bezel border
    parts.append(
        af.build_clipper_bezel_border(
            t1_loop, bezel_w=5.6, z_floor=z0, z_skirt=z0 + 3.0, z_peak=z0 + 5.8,
            ridge_d_out=1.7, ridge_land_w=0.9, channel_z=z0 + 3.6, inner_bead_z=z0 + 4.3,
            n_bevel_steps=7, miter_limit=2.2, name="t1_border"
        )
    )

    t1_cs = mf.CrossSection([af.ensure_ccw_2d(t1_loop).tolist()])

    # Spacious Pointed Teardrop Window (`u in [-28..+28], v in [+46..+113]`)
    td_segs = [
        ([(0.0, 113.0), (14.5, 98.0), (28.0, 78.5), (24.0, 62.5), (12.0, 54.0), (0.0, 45.0)], 30),
        ([(0.0, 45.0), (-12.0, 54.0), (-24.0, 62.5), (-28.0, 78.5), (-14.5, 98.0), (0.0, 113.0)], 30),
    ]
    td_loop, _ = af.build_closed_piecewise_contour(td_segs)
    td_cs = mf.CrossSection([af.ensure_ccw_2d(td_loop).tolist()])

    # Solid Recessed Apron Plate (`t1_cs - td_cs`, leaves teardrop 100% OPEN!)
    apron_cs = t1_cs.offset(-1.0, mf.JoinType.Miter, 2.0) - td_cs.offset(-0.8, mf.JoinType.Miter, 2.0)
    parts.append(mf.Manifold.extrude(apron_cs, 2.4, 1).translate([0.0, 0.0, z0]))

    # Solid Lower Overhang Bridge Web connecting Tier 1's underside cleanly into Tier 2 (`v in [18..50]`, ZERO gap!)
    step_box = mf.CrossSection([[[-76.0, 18.0], [76.0, 18.0], [76.0, 52.0], [-76.0, 52.0]]])
    shingle_foot = t1_cs.offset(-2.0, mf.JoinType.Miter, 2.0) ^ step_box
    if shingle_foot.area() > 1.0:
        parts.append(mf.Manifold.extrude(shingle_foot, z0 + 0.9, 1).translate([0.0, 0.0, 0.0]))

    # 1B. Bold Double-Fluted Teardrop Medallion Frame
    td_u, _ = ff.resample_polyline_arclen(np.vstack([td_loop, td_loop[0]]), 92)
    parts.append(
        af.sweep_repousse_molding(
            td_u[:-1], half_w=3.4, height_z=z0 + 6.8, z_floor=z0,
            n_flutes=2, flute_depth_frac=0.44, closed_loop=True, name="t1_teardrop_frame"
        )
    )

    # 1C. Central Faceted Notched Gothic Spearhead Blade inside the Teardrop Window
    spear_prof = [
        (45.5, 1.5, z0 + 4.8),
        (53.0, 4.6, z0 + 6.4),
        (57.0, 2.8, z0 + 5.9),
        (67.5, 4.8, z0 + 6.7),
        (78.0, 5.6, z0 + 7.1),
        (84.5, 3.3, z0 + 6.3),
        (93.0, 4.2, z0 + 6.5),
        (112.0, 0.9, z0 + 5.4),
    ]
    sp_rings = []
    for y_s, hw_s, hz_s in spear_prof:
        sk = z0 + 2.0
        rise = max(hz_s - sk, 0.5)
        x_v = [-hw_s, hw_s, hw_s, 0.48 * hw_s, 0.16, -0.16, -0.48 * hw_s, -hw_s]
        z_v = [z0, z0, sk, sk + 0.54 * rise, hz_s, hz_s, sk + 0.54 * rise, sk]
        sp_rings.append(np.column_stack([x_v, np.full(8, y_s), z_v]))
    parts.append(cp.build_lofted_solid(sp_rings, cap_ends=True, closed_loop=False, name="t1_spear"))

    # 1D. TRUE AIRY ORGANIC BRANCHING VINES inside the Teardrop Window (KILLS Swiss-cheese slab!)
    #     Slender rounded `2.4-2.8 mm` tubular organic vines branching cleanly from spear to teardrop frame!
    td_vines = [
        # (ctrl_pts, hw0, hw1)
        ([(2.8, 56.0), (11.0, 62.0), (18.5, 73.0), (26.5, 81.0)], 1.45, 1.20),
        ([(3.2, 69.0), (10.0, 76.5), (15.5, 88.5), (18.5, 96.0)], 1.40, 1.15),
        ([(11.5, 63.0), (14.5, 58.0), (22.0, 61.5)],              1.30, 1.15),
        ([(14.0, 74.0), (21.0, 71.0), (26.5, 74.0)],              1.25, 1.15),
        ([(9.5, 81.0),  (6.5, 92.0),  (9.5, 102.0)],              1.25, 1.10),
    ]
    for vi, (c_pts, hw0, hw1) in enumerate(td_vines):
        vp = ff.build_catmull_rom_chain(c_pts, seg_samples=10)
        vp_u, sv = ff.resample_polyline_arclen(vp, 32)
        add_mirrored_molding(
            parts, vp_u, hw=hw0 + (hw1 - hw0) * sv, hz=np.full(len(vp_u), z0 + 4.4),
            z_floor=z0, n_flutes=1, start_cap="blunt", end_cap="blunt", name=f"t1_vine_{vi}"
        )

    # 1E. Twin 3-Flute Ribbed Shell-Clasps pinching Upper Arch Shoulders `(±23.5, 93.5)`
    p_clasp = np.array([[17.5, 88.5], [23.5, 93.5], [29.5, 98.5]], dtype=np.float64)
    p_cu, _ = ff.resample_polyline_arclen(p_clasp, 18)
    add_mirrored_molding(
        parts, p_cu, hw=4.6, hz=z0 + 7.4, z_floor=z0 + 0.5,
        n_flutes=3, flute_depth=0.48, start_cap="round", end_cap="round", name="t1_clasp"
    )

    # 1F. CHUNKY HIGH-RELIEF BAROQUE SCROLLS & GRADUATED PEARLS filling 85% of Lower Apron!
    #     Fat bold repousse waves (`hw = 3.2..2.2 mm`, `hz = z0 + 6.8 mm`!) — ZERO empty bare slab!
    sc_wave = ff.build_catmull_rom_chain([
        (16.0, 41.0), (27.0, 47.0), (39.5, 51.0), (52.5, 61.5), (65.5, 77.0), (71.0, 84.0)
    ], seg_samples=12)
    sc_wave, s_w = ff.resample_polyline_arclen(sc_wave, 56)
    add_mirrored_molding(parts, sc_wave, hw=3.4 - 1.3 * s_w, hz=z0 + 6.8 - 1.2 * s_w, z_floor=z0 + 1.4, n_flutes=1, name="t1_sc_wave")

    # Plump Inner Baroque Volute Curl (`(35, 51)` spiraling bold & fat into `(26, 54)`!)
    c_in = ff.build_euler_volute_tail((36.5, 51.0), tangent_deg=155.0, r_start=6.4, r_end=2.2, sweep_deg=290.0, n_pts=40, ccw=False)
    c_in, s_ci = ff.resample_polyline_arclen(c_in, 44)
    add_mirrored_molding(parts, c_in, hw=3.2 - 1.3 * s_ci, hz=z0 + 6.8 - 1.2 * s_ci, z_floor=z0 + 1.4, n_flutes=1, name="t1_curl_in")

    # Plump Mid-Wing Baroque Volute Curl filling the sweeping bat-wing pocket `(48, 63)`!
    c_mid = ff.build_euler_volute_tail((44.0, 55.0), tangent_deg=48.0, r_start=8.2, r_end=2.6, sweep_deg=305.0, n_pts=44, ccw=True)
    c_mid, s_cm = ff.resample_polyline_arclen(c_mid, 48)
    add_mirrored_molding(parts, c_mid, hw=3.4 - 1.4 * s_cm, hz=z0 + 6.9 - 1.3 * s_cm, z_floor=z0 + 1.4, n_flutes=1, name="t1_curl_mid")

    # Outer Horn Counter-Scroll tucked inside the upturned wing horn `(58, 72)`!
    c_out = ff.build_euler_volute_tail((57.0, 68.0), tangent_deg=135.0, r_start=5.5, r_end=2.0, sweep_deg=260.0, n_pts=34, ccw=False)
    c_out, s_co = ff.resample_polyline_arclen(c_out, 36)
    add_mirrored_molding(parts, c_out, hw=2.8 - 1.1 * s_co, hz=z0 + 6.4 - 1.1 * s_co, z_floor=z0 + 1.4, n_flutes=1, name="t1_curl_out")

    # Bold Twin-Flute Lower Chevron Rim Molding
    chev_trim = ff.build_catmull_rom_chain([(56.0, 47.5), (37.5, 45.5), (18.0, 35.5), (0.0, 21.5)], seg_samples=12)
    chev_trim, _ = ff.resample_polyline_arclen(chev_trim, 44)
    add_mirrored_molding(parts, chev_trim, hw=3.2, hz=z0 + 6.4, z_floor=z0 + 1.0, n_flutes=2, start_cap="round", end_cap="blunt", name="t1_chev")

    # 3 CHUNKY GRADUATED CABOCHON PEARLS per side + central fleur diamond stud!
    for sx in (1.0, -1.0):
        for px, py, pr, ph in [
            (9.5,  35.0, 3.2, 3.0),
            (18.5, 41.5, 4.1, 3.6),
            (29.0, 47.0, 3.4, 3.0),
        ]:
            parts.append(af.build_domed_cabochon_stud(sx * px, py, z_floor=z0 + 2.2, radius_mm=pr, height_mm=ph, bezel_ring=True))
    parts.append(af.build_domed_cabochon_stud(0.0, 29.8, z_floor=z0 + 2.2, radius_mm=2.8, height_mm=2.6, bezel_ring=False))

    t1_clip = af.extrude_closed_2d_polygon(t1_loop, z_bottom=0.0, z_top=z0 + 14.0, name="t1_clip")
    return [af.clean_manifold_components(cp.batch_add(parts) ^ t1_clip, min_vol_mm3=0.8)]


# ==============================================================================
# SECTION 2: TIER 2 — SLEEK TAPERED VAMBRACE + AIRY BRANCHING ORGANIC VINES!
# ==============================================================================
def build_tier2_forearm_vambrace_v2() -> list[mf.Manifold]:
    z0 = 0.0
    parts: list[mf.Manifold] = []

    # 2A. Sleeker Dramatic Forearm Taper (`±62 mm` upper shoulders -> `±35 mm` sleek wrist = 1.77:1 taper!)
    #     Top extends cleanly UP to `v = +46` tucked solidly BEHIND Tier 1's lower chevron -> ZERO light gap!
    t2_segs = [
        ([(-62.0, 44.0), (-32.0, 42.0), (0.0, 32.0), (32.0, 42.0), (62.0, 44.0)], 28),
        ([(62.0, 44.0), (54.5, 16.0), (46.0, -24.0), (39.0, -62.0), (35.5, -90.0)], 34),
        ([(35.5, -90.0), (0.0, -86.0), (-35.5, -90.0)], 16),
        ([(-35.5, -90.0), (-39.0, -62.0), (-46.0, -24.0), (-54.5, 16.0), (-62.0, 44.0)], 34),
    ]
    t2_loop, _ = af.build_closed_piecewise_contour(t2_segs)

    # Recessed solid top shadow apron tucked cleanly under Tier 1's V-chevron (`v in [20..44]`, eliminates leak gap!)
    top_shadow_segs = [
        ([(-60.0, 43.0), (0.0, 32.0), (60.0, 43.0)], 20),
        ([(60.0, 43.0), (58.0, 32.0)], 6),
        ([(58.0, 32.0), (34.0, 29.0), (14.0, 22.0), (0.0, 12.0), (-14.0, 22.0), (-34.0, 29.0), (-58.0, 32.0)], 26),
        ([(-58.0, 32.0), (-60.0, 43.0)], 6),
    ]
    top_shadow_loop, _ = af.build_closed_piecewise_contour(top_shadow_segs)
    parts.append(af.extrude_closed_2d_polygon(top_shadow_loop, z_bottom=0.0, z_top=3.2, name="t2_shingle_underlap"))

    # Crisp Stepped Double-Bevel Forearm Side Rails
    parts.append(
        af.build_clipper_bezel_border(
            t2_loop, bezel_w=5.2, z_floor=z0, z_skirt=3.4, z_peak=6.5,
            ridge_d_out=1.6, ridge_land_w=0.9, channel_z=4.2, inner_bead_z=4.8,
            n_bevel_steps=7, miter_limit=2.1, name="t2_border"
        )
    )

    # 2B. Tall Twin-Fluted Central Vertical Keel (`u = 0, v = -88..+32`)
    keel_pts = np.column_stack([np.zeros(44), np.linspace(-88.0, 32.0, 44)])
    parts.append(
        af.sweep_repousse_molding(
            keel_pts, half_w=np.linspace(3.4, 4.8, 44), height_z=np.linspace(6.4, 7.8, 44),
            z_floor=z0, n_flutes=2, flute_depth_frac=0.42, start_cap="blunt", end_cap="blunt", name="t2_keel"
        )
    )

    # 2C. MONUMENTAL SWEEPING MULTI-FLUTED ARMOR RIBS (Signature MW_01 Scythe Wing-Blades!)
    # (1) Upper Sweeping Arch framing the upper shadow reveal
    up_arch, _ = ff.resample_polyline_arclen(
        ff.build_catmull_rom_chain([(1.0, 13.0), (14.5, 22.5), (36.0, 29.5), (59.5, 36.0)], seg_samples=12), 46
    )
    add_mirrored_molding(parts, up_arch, hw=3.5, hz=6.9, z_floor=z0, n_flutes=2, start_cap="blunt", end_cap="blunt", name="t2_up_arch")

    # (2) Upper Secondary Swept Crescent Vane framing huge open upper arched wing-window!
    vane_up, s_vu = ff.resample_polyline_arclen(
        ff.build_catmull_rom_chain([(1.5, -24.0), (10.0, -5.0), (24.5, 11.0), (42.5, 19.5), (55.5, 26.5)], seg_samples=12), 52
    )
    add_mirrored_molding(parts, vane_up, hw=3.2 - 0.8 * s_vu, hz=7.3 - 0.7 * s_vu, z_floor=z0, n_flutes=2, start_cap="blunt", end_cap="taper", name="t2_vane_up")

    # (3) HERO DIAGONAL SCYTHE WING-BLADE (proud flaring cheek-fin!)
    hero_blade, s_hb = ff.resample_polyline_arclen(
        ff.build_catmull_rom_chain([(1.5, -58.0), (12.0, -35.0), (26.5, -14.0), (44.0, 1.5), (58.5, 12.5)], seg_samples=12), 58
    )
    add_mirrored_molding(
        parts, hero_blade,
        hw=4.4 + 0.6 * np.sin(math.pi * s_hb) - 1.3 * (s_hb ** 2),
        hz=8.6 + 0.6 * np.sin(math.pi * s_hb) - 1.3 * (s_hb ** 2),
        z_floor=z0, n_flutes=2, start_cap="blunt", end_cap="taper", name="t2_hero_blade"
    )

    # 2D. TRUE AIRY ORGANIC BRANCHING GOTHIC VINE-RIBS (KILLS Swiss-cheese slab completely!)
    #     Slender rounded `2.4-3.0 mm` branching vines leaving ~65% WIDE OPEN GLOWING EMBER WINDOWS!
    t2_vines = [
        # Upper Wing-Window delicate organic flame branch (leaves huge blazing upper crescent open!)
        ([(16.5,  3.5), (22.0, 14.0), (26.5, 25.5)], 1.45, 1.25),
        ([(21.5, 13.5), (33.5, 17.0), (43.5, 26.5)], 1.35, 1.15),
        ([(28.0, 16.0), (29.5, 22.0), (24.0, 21.5)], 1.20, 1.05),  # Organic curled upper bud
        # Mid Crescent Window delicate branching spur between Hero Blade & Secondary Vane
        ([(20.5, -19.0), (31.0, -6.0), (45.0, 7.5)], 1.40, 1.20),
        ([(31.0, -6.0),  (28.5,  4.0), (34.0, 12.5)], 1.30, 1.15),
        # Lower Tapered Forearm Organic Gothic Vine Tracery (graceful interlocking Y-branches + curls!)
        ([(2.0, -76.0), (13.0, -62.0), (26.0, -45.0), (42.5, -26.0)], 1.65, 1.45),  # Primary diagonal lower rib
        ([(12.5, -62.0), (11.5, -46.0), (16.5, -31.0)], 1.45, 1.25),                # Inner rising vine
        ([(25.5, -45.5), (25.0, -30.0), (33.0, -14.5)], 1.45, 1.25),                # Mid rising vine
        ([(16.0, -40.0), (25.0, -35.0), (36.5, -35.5), (45.0, -32.0)], 1.35, 1.20), # Organic cross-tendril 1
        ([(12.5, -62.0), (22.5, -60.0), (34.0, -56.5), (40.0, -51.0)], 1.35, 1.20), # Organic cross-tendril 2
        ([(18.5, -75.0), (23.0, -66.0), (28.5, -56.0)], 1.35, 1.20),                # Lower ankle vine fork
        ([(31.5, -74.0), (35.5, -63.0), (39.5, -52.0)], 1.35, 1.20),                # Outer ankle vine fork
        ([(11.0, -53.0), (6.5,  -49.0), (8.5,  -43.5)], 1.20, 1.05),                # Small inner organic curl
        ([(26.0, -48.0), (31.5, -47.0), (30.5, -41.5)], 1.20, 1.05),                # Small mid organic curl
    ]
    for vi, (c_pts, hw0, hw1) in enumerate(t2_vines):
        vp = ff.build_catmull_rom_chain(c_pts, seg_samples=10)
        vp_u, sv = ff.resample_polyline_arclen(vp, 36)
        add_mirrored_molding(
            parts, vp_u, hw=hw0 + (hw1 - hw0) * sv, hz=np.full(len(vp_u), 4.8),
            z_floor=z0, n_flutes=1, start_cap="blunt", end_cap="round", name=f"t2_vine_{vi}"
        )

    # Clip internal vines strictly inside Tier 2 contour while letting Hero Wing-Blade tips flare proudly!
    t2_clip = af.extrude_closed_2d_polygon(t2_loop * 1.03, z_bottom=0.0, z_top=14.0)
    return [af.clean_manifold_components(cp.batch_add(parts) ^ t2_clip, min_vol_mm3=0.8)]


# ==============================================================================
# SECTION 3: TIER 3 — CHUNKY DOWNWARD-CURLING RAM'S-HORN WRIST CUFF (`v in [-124..-72]`)
# ==============================================================================
def build_tier3_wrist_cuff_v2() -> list[mf.Manifold]:
    z0 = 0.0
    parts: list[mf.Manifold] = []

    # 3A. Sleek Sculpted Wrist Cuff Backing + Pointed Escutcheon Chin Tab (`u in [-43..+43]`)
    cuff_segs = [
        ([(-41.0, -88.0), (-24.0, -89.0), (-11.0, -84.0), (0.0, -79.5), (11.0, -84.0), (24.0, -89.0), (41.0, -88.0)], 36),
        ([(41.0, -88.0), (43.5, -104.0), (42.5, -115.0)], 14),
        ([(42.5, -115.0), (32.0, -110.0), (22.5, -107.5)], 12),
        ([(22.5, -107.5), (21.5, -117.0), (10.0, -120.0), (0.0, -124.5)], 16),
        ([(0.0, -124.5), (-10.0, -120.0), (-21.5, -117.0), (-22.5, -107.5)], 16),
        ([(-22.5, -107.5), (-32.0, -110.0), (-42.5, -115.0)], 12),
        ([(-42.5, -115.0), (-43.5, -104.0), (-41.0, -88.0)], 14),
    ]
    cuff_loop, _ = af.build_closed_piecewise_contour(cuff_segs)
    parts.append(af.extrude_closed_2d_polygon(cuff_loop, z_bottom=z0, z_top=4.6, name="t3_backing"))
    parts.append(
        af.build_clipper_bezel_border(
            cuff_loop, bezel_w=4.4, z_floor=z0, z_skirt=4.2, z_peak=7.0,
            ridge_d_out=1.4, ridge_land_w=0.8, channel_z=4.8, inner_bead_z=5.3,
            n_bevel_steps=6, miter_limit=2.0, name="t3_border"
        )
    )

    # 3B. CHUNKY SCULPTED BAROQUE RAM'S-HORN WRIST VOLUTES (sweeping DOWNWARD & INWARD just like MW_01!)
    #     Look at Kevin's reference image: thick dramatic wave rises up on the outer wrist flank `(±38, -76)`
    #     and rolls boldly DOWNWARD & INWARD into a big fat high-relief snail/ram's-horn coil at `(±35, -96)`!
    horn_lead = ff.build_catmull_rom_chain([
        (0.0,  -87.0),   # Center peak of cuff wave
        (13.5, -91.5),   # Sweeps downward-outward across wrist arch
        (27.0, -96.0),   # Low wave trough
        (38.0, -91.0),   # Sweeps boldly UP outer flank
        (41.0, -79.5),   # High proud baroque shoulder ear!
        (34.0, -72.0),   # Arching crown of the Ram's Horn!
    ], seg_samples=12)
    t_h = horn_lead[-1] - horn_lead[-2]
    ang_h = math.degrees(math.atan2(t_h[1], t_h[0]))
    # Sweeps CCW DOWNWARD & INWARD into a massive chunky snail coil right on the wrist flank!
    horn_spiral = ff.build_euler_volute_tail(
        p_start=tuple(horn_lead[-1]), tangent_deg=ang_h,
        r_start=9.8, r_end=3.2, sweep_deg=295.0, n_pts=50, ccw=True
    )
    horn_full = np.vstack([horn_lead[:-1], horn_spiral])
    horn_u, s_h = ff.resample_polyline_arclen(horn_full, 96)
    add_mirrored_molding(
        parts, horn_u,
        hw=4.4 + 1.1 * np.sin(math.pi * s_h) - 1.9 * (s_h ** 1.3),
        hz=9.2 + 1.4 * np.sin(math.pi * s_h) - 1.8 * (s_h ** 1.3),
        z_floor=z0 + 1.2, n_flutes=2, flute_depth=0.40, start_cap="blunt", end_cap="round", name="t3_rams_horn"
    )

    # Lower bold sweeping wrist wave hugging down to the outer wrist corners!
    wave2, _ = ff.resample_polyline_arclen(
        ff.build_catmull_rom_chain([(0.0, -95.0), (13.0, -100.5), (27.5, -105.0), (41.0, -112.0)], seg_samples=10), 40
    )
    add_mirrored_molding(parts, wave2, hw=3.2, hz=7.8, z_floor=z0 + 1.5, n_flutes=2, start_cap="blunt", end_cap="round", name="t3_wave2")

    # Central upper fleur/mustache twin-curl crest right on peak `(±8, -83)`!
    fleur, s_f = ff.resample_polyline_arclen(
        ff.build_catmull_rom_chain([(0.0, -82.0), (5.5, -79.5), (10.2, -82.5), (7.5, -86.0)], seg_samples=8), 26
    )
    add_mirrored_molding(parts, fleur, hw=2.3 - 0.8 * s_f, hz=8.2 - 0.8 * s_f, z_floor=z0 + 1.8, n_flutes=1, name="t3_fleur")

    # Escutcheon heart-arch medallion rim + bold cabochon + twin pearls
    esc_arch, _ = ff.resample_polyline_arclen(
        ff.build_catmull_rom_chain([(0.0, -100.5), (11.5, -103.5), (17.5, -110.5), (10.5, -116.8), (0.0, -120.0)], seg_samples=10), 36
    )
    add_mirrored_molding(parts, esc_arch, hw=2.5, hz=7.2, z_floor=z0 + 1.6, n_flutes=1, start_cap="blunt", end_cap="blunt", name="t3_esc")

    for sx in (1.0, -1.0):
        parts.append(af.build_domed_cabochon_stud(sx * 8.6, -110.5, z_floor=4.4, radius_mm=2.6, height_mm=2.5, bezel_ring=True))
    parts.append(af.build_domed_cabochon_stud(0.0, -110.0, z_floor=4.4, radius_mm=5.0, height_mm=4.2, bezel_ring=True))

    return [af.clean_manifold_components(cp.batch_add(parts), min_vol_mm3=0.8)]


# ==============================================================================
# COMPOSITE BUILDER (v2)
# ==============================================================================
def build_mw01_programmatic_bracer_v2() -> tuple[mf.Manifold, mf.Manifold, dict[str, float]]:
    t0 = time.perf_counter()
    print("1/4 Building Tier 1 v2 (Concave Ogee Spire + Bat-Wing Horns + Airy Teardrop Vines + Bold Scroll Apron)...")
    t1 = build_tier1_elbow_coronet_v2()
    print("2/4 Building Tier 2 v2 (Sleek Tapered Vambrace + Scythe Wing-Blades + Airy Organic Branching Vines)...")
    t2 = build_tier2_forearm_vambrace_v2()
    print("3/4 Building Tier 3 v2 (Chunky Downward-Curling Ram's-Horn Wrist Cuff + Cabochon Escutcheon)...")
    t3 = build_tier3_wrist_cuff_v2()

    flat_bracer = af.clean_manifold_components(cp.batch_add(t1 + t2 + t3), min_vol_mm3=1.0)
    print(f"    Flat 3-Tier Bracer v2 built in {time.perf_counter() - t0:.2f}s (tris={flat_bracer.num_tri():,d})")

    t_warp = time.perf_counter()
    print("4/4 Warping onto Sleek Flared 250 mm Forearm Cone (`rx_wrist=34.5mm`, `rx_elbow=47.5mm`, `+13mm` coronet flare)...")
    carrier = af.TaperedEllipticalConeCarrier(
        length_mm=250.0,
        rx_wrist=34.5,        # 69 mm clear inner wrist width!
        ry_wrist=27.5,
        rx_elbow=47.5,        # 95 mm elbow width (dramatic sleek forearm taper!)
        ry_elbow=38.5,
        wrist_flare_mm=2.8,
        elbow_flare_mm=13.5,  # Dramatic bat-wing elbow coronet bell flare!
        arc_ref_radius=43.0,
    )
    curved_bracer = af.warp_manifold_onto_carrier(
        flat_bracer, carrier, z_offset=0.0, max_edge_mm=2.6, u_scale=1.0, v_scale=1.0, name="mw01_prog_bracer_v2"
    )
    curved_bracer = af.clean_manifold_components(curved_bracer, min_vol_mm3=1.0)

    # Conformal inner glow liner strictly inside open light zones (stops below Tier 1 underlap!)
    glow_segs = [
        ([(0.0, 110.0), (24.0, 82.0), (48.0, 28.0), (33.0, -82.0), (0.0, -80.0), (-33.0, -82.0), (-48.0, 28.0), (-24.0, 82.0), (0.0, 110.0)], 40)
    ]
    glow_loop, _ = af.build_closed_piecewise_contour(glow_segs)
    flat_glow = af.extrude_closed_2d_polygon(glow_loop, z_bottom=-2.4, z_top=-0.8)
    curved_glow = af.warp_manifold_onto_carrier(flat_glow, carrier, z_offset=0.0, max_edge_mm=3.5, name="mw01_prog_glow_v2")

    z_shift = -float(curved_bracer.bounding_box()[2])
    curved_bracer = curved_bracer.translate([0.0, 0.0, z_shift])
    curved_glow = curved_glow.translate([0.0, 0.0, z_shift])

    tel = {"build_sec": time.perf_counter() - t0, "warp_sec": time.perf_counter() - t_warp, "volume_mm3": float(curved_bracer.volume())}
    return curved_bracer, curved_glow, tel


def main() -> int:
    drive_root = Path(path_config.find_drive_root())
    out_dir = drive_root / "05_Concept_Vault_And_Lookbooks" / "02_EmberCore_Paint_And_Glow_Concepts" / "MW01_Programmatic_StressTest"
    out_dir.mkdir(parents=True, exist_ok=True)

    bracer, glow, tel = build_mw01_programmatic_bracer_v2()
    out_stl = out_dir / "MW01_Programmatic_Attempt_v2_mm.stl"
    out_glow = out_dir / "MW01_Programmatic_GlowLiner_v2_mm.stl"
    qa.write_binary_stl(bracer, out_stl, header_text="@cosplaydad3d MW01 Programmatic Stress Test v2")
    qa.write_binary_stl(glow, out_glow, header_text="@cosplaydad3d MW01 Glow Liner Preview v2")

    rep = qa.audit_part_stl(
        out_stl,
        expected_islands=1,
        min_tris=10000,
        max_tris=495000,
        min_unique_normals=200,
        max_dim_xy=260.0,
        max_dim_z=260.0,
        min_bed_area_mm2=0.0,
    )
    print(
        f"\n  [{'PASS' if rep['passed'] else 'FAIL'}] {out_stl.name}\n"
        f"  Dims: {rep['dims_mm'][0]:.1f} x {rep['dims_mm'][1]:.1f} x {rep['dims_mm'][2]:.1f} mm | "
        f"Tris: {rep['triangles']:,d} | Est PLA: {rep['est_pla_grams']:.1f} g\n"
        f"  Topology: open={rep['open_edges']} nm={rep['nonmanifold_edges']} "
        f"degen={rep['degenerate_tris']} isl={rep['islands']} | Total Elapsed: {tel['build_sec']:.2f}s"
    )
    if not rep["passed"]:
        print("  QA ISSUES:", rep.get("issues", rep))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
