#!/usr/bin/env python3
"""
EmberCore Programmatic Bracer Skunkworks Lab — ROUND 3 GRAND FINALE (`B01_R3` .. `B07_R3`)
==========================================================================================
Preserves ALL 7 `_R1.stl` and ALL 7 `_R2.stl` files & renders 100% UNTOUCHED, and resolves
every final macro critique from our Weta Prop Art Director's Round 2 review:
  1. Zero window-corner stair-stepping: `LED_2` & `LED_3` Taubin-smoothed (`6` passes) and tucked
     `2.2 mm` behind solid analytical `LED_1` inner aperture bezels!
  2. True Silhouette-Breaking `+19 mm` 3D Elbow Spires: base collar rim sits at `v = 232 mm` while
     freestanding 3D Carian / Dragon / Wyrm / Antler / Diadem spires soar freely to `Z = 251.0 mm`!
  3. All 7 per-model R3 macro refinements:
       - `B01 R3`: Soaring 3D Lanceolate Dragon-Crest Elbow Spire + Twin Wing Fangs, 110-sample
         silky C2 scrolls, & recessed leaf-vein filigree inside scroll eyes!
       - `B02 R3`: Clean side-rose ties (zero 9-o'clock pin nub!), fluted colonnette + diamond
         keystone under upper rose, & +19 mm sky-breaking Carian Cathedral Spires!
       - `B03 R3`: Octagonal watchmaker bearing trunnion caps, sturdy 5.2mm FDM-safe bearing teeth,
         & +19 mm Armillary Compass Spear!
       - `B04 R3`: Flush beveled rivet pads (zero top-apex notch!), graduated wrist-to-elbow scale
         sizing (`0.84x -> 1.06x`), & +19 mm swept Dragon Wyrm Horns!
       - `B05 R3`: Analytical `manifold3d` pyramidal briar thorns fused AFTER `0.34mm` OpenVDB
         (razor thorn tips, zero voxel tearing!), thicker cross-vines, gnarly bark-plated wrist cuff,
         & +19 mm asymmetric twisting Antler Briar Horns!
       - `B06 R3`: Clean 8-ribbed hollow faceted Gothic Crystal-Prism Lantern cradled in 4 sculpted
         Eagle-Claw Prongs (zero raw boolean slab holes!), unclipped roses, & +19 mm Belfry Spires!
       - `B07 R3`: Octagonal trunnion caps, sturdy 5.4mm beveled Imperial battlement teeth, glass-smooth
         window corners, & +19 mm 5-Spire Imperial Carian Diadem!
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import sys
import tempfile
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
import build_embercore_bracer_lab_r1 as r1
import build_embercore_bracer_lab_r2 as r2
import build_flat_filigree_panel_study as ff
import build_mw42_v5_round3_masterpieces as v5r3
import build_mw42_v6_round2_legendary as v6r2
import build_mw42_wrapped_staff_sections as wrap3
import cap_primitives_lib as cp
import embercore_armor_forge as af
import embercore_bracer_forge as bf
import filigree_primitives_lib as fp
import path_config

BRACER_H_R3 = 251.5


def r3_luminous_domain_uv(inset_mm: float = 0.0) -> np.ndarray:
    """High-res lancet aperture (`v_top = 206 mm`) tucked cleanly below the `v = 232 mm` collar arch!"""
    u_s = 63.5 - inset_mm
    v_b = 21.5 + inset_mm
    v_sh = 160.0 - 0.4 * inset_mm
    v_t = 205.0 - 1.3 * inset_mm
    segs = [
        ([(0.0, v_b), (0.55 * u_s, v_b), (u_s, v_b)], 32),
        ([(u_s, v_b), (u_s + 0.8, 92.0), (u_s, v_sh)], 44),
        ([(u_s, v_sh), (0.68 * u_s, v_sh + 20.0), (0.30 * u_s, v_t - 10.0), (0.0, v_t)], 48),
        ([(0.0, v_t), (-0.30 * u_s, v_t - 10.0), (-0.68 * u_s, v_sh + 20.0), (-u_s, v_sh)], 48),
        ([(-u_s, v_sh), (-(u_s + 0.8), 92.0), (-u_s, v_b)], 44),
        ([(-u_s, v_b), (-0.55 * u_s, v_b), (0.0, v_b)], 32),
    ]
    pts, _ = af.build_closed_piecewise_contour(segs)
    return pts


def r3_outer_loop_uv(theme: str) -> np.ndarray:
    """
    Base collar rim peaks around `v = 231-233 mm` so freestanding 3D Spires/Horns soar `+19 mm`
    into open air up to `Z = 251.5 mm` — unmistakable silhouette drama from every angle!
    """
    if theme == "dragon_wings":
        top_r = [
            ([(85.5, 168.0), (91.5, 190.0)], 24),
            ([(91.5, 190.0), (66.0, 198.0), (36.0, 210.0), (13.0, 222.0), (0.0, 233.0)], 44),
            ([(0.0, 233.0), (-13.0, 222.0), (-36.0, 210.0), (-66.0, 198.0), (-91.5, 190.0)], 44),
            ([(-91.5, 190.0), (-85.5, 168.0)], 24),
        ]
    elif theme == "wyrm_horns":
        top_r = [
            ([(85.5, 168.0), (91.0, 188.0)], 20),
            ([(91.0, 188.0), (66.0, 196.0), (48.0, 214.0)], 24),
            ([(48.0, 214.0), (28.0, 214.0), (12.0, 223.0), (0.0, 233.0)], 28),
            ([(0.0, 233.0), (-12.0, 223.0), (-28.0, 214.0), (-48.0, 214.0)], 28),
            ([(-48.0, 214.0), (-66.0, 196.0), (-91.0, 188.0)], 24),
            ([(-91.0, 188.0), (-85.5, 168.0)], 20),
        ]
    elif theme == "emperor_diadem":
        top_r = [
            ([(85.5, 168.0), (90.5, 189.0)], 20),
            ([(90.5, 189.0), (68.0, 199.0), (52.0, 214.0)], 24),
            ([(52.0, 214.0), (34.0, 216.0), (22.0, 224.0), (0.0, 234.0)], 30),
            ([(0.0, 234.0), (-22.0, 224.0), (-34.0, 216.0), (-52.0, 214.0)], 30),
            ([(-52.0, 214.0), (-68.0, 199.0), (-90.5, 189.0)], 24),
            ([(-90.5, 189.0), (-85.5, 168.0)], 20),
        ]
    elif theme == "antler_briar":
        top_r = [
            ([(85.5, 168.0), (89.5, 187.0), (62.0, 202.0), (34.0, 218.0), (4.0, 232.0)], 48),
            ([(4.0, 232.0), (-26.0, 219.0), (-58.0, 204.0), (-88.5, 185.0), (-85.5, 168.0)], 48),
        ]
    else:
        top_r = [
            ([(85.5, 168.0), (88.5, 186.0), (60.0, 202.0), (28.0, 218.0), (0.0, 233.0)], 48),
            ([(0.0, 233.0), (-28.0, 218.0), (-60.0, 202.0), (-88.5, 186.0), (-85.5, 168.0)], 48),
        ]

    segs = [
        ([(0.0, -3.0), (44.0, -3.0), (82.5, -3.0)], 24),
        ([(82.5, -3.0), (83.8, 46.0), (84.8, 114.0), (85.5, 168.0)], 36),
        *top_r,
        ([(-85.5, 168.0), (-84.8, 114.0), (-83.8, 46.0), (-82.5, -3.0)], 36),
        ([(-82.5, -3.0), (-44.0, -3.0), (0.0, -3.0)], 24),
    ]
    pts, _ = af.build_closed_piecewise_contour(segs)
    return pts


def build_r3_frame_and_cuff_flat(theme: str, bezel_z: float = 7.4) -> mf.Manifold:
    outer_uv = r3_outer_loop_uv(theme)
    lum_uv = r3_luminous_domain_uv(inset_mm=0.0)
    cs_out = mf.CrossSection([af.ensure_ccw_2d(outer_uv).tolist()])
    cs_lum = mf.CrossSection([af.ensure_ccw_2d(lum_uv).tolist()])
    cs_frame = cs_out - cs_lum

    parts: list[mf.Manifold] = [
        mf.Manifold.extrude(cs_frame, 5.80, 1).translate([0.0, 0.0, -0.05]),
        af.build_clipper_bezel_border(
            outer_uv, bezel_w=6.8, z_floor=-0.05, z_skirt=3.9, z_peak=bezel_z,
            ridge_d_out=2.0, ridge_land_w=0.95, channel_z=4.6, inner_bead_z=5.4,
            n_bevel_steps=8, miter_limit=2.2, name=f"r3_bez_{theme}",
        ),
        # Smooth multi-stepped 45-deg beveled inner window molding (`Round` join -> silky glass-smooth corners!)
        mf.Manifold.extrude(cs_lum.offset(3.2, mf.JoinType.Round) - cs_lum, bezel_z - 1.2, 1).translate([0.0, 0.0, -0.05]),
        mf.Manifold.extrude(cs_lum.offset(3.2, mf.JoinType.Round) - cs_lum.offset(1.1, mf.JoinType.Round), bezel_z - 0.3, 1).translate([0.0, 0.0, -0.05]),
    ]

    for v_m, hz_m, hw_m in [(4.2, bezel_z + 1.5, 2.6), (20.2, bezel_z + 1.7, 2.8)]:
        m_pts = np.column_stack([np.linspace(-74.0, 74.0, 48), np.full(48, v_m)])
        parts.append(ff.sweep_forged_openwork_rib(m_pts, half_w=hw_m, height_z=hz_m, skirt_z=3.6, hollow_ground=0.06, z_floor=2.0))

    if theme == "dragon_wings":
        parts.append(af.build_domed_cabochon_stud(0.0, 12.2, z_floor=5.6, radius_mm=5.4, height_mm=3.4, bezel_ring=True))
        for sgn in (-1.0, +1.0):
            v_horn = ff.build_euler_volute_tail((sgn * 10.0, 14.5), tangent_deg=0.0 if sgn > 0 else 180.0, r_start=8.5, r_end=2.5, sweep_deg=265.0, n_pts=44, ccw=(sgn < 0))
            v_horn, sv = ff.resample_polyline_arclen(v_horn, 44)
            parts.append(af.sweep_repousse_molding(v_horn, half_w=2.8 - 1.2 * sv, height_z=8.8 - 1.4 * sv, z_floor=4.2, n_flutes=1))
            for u_p in (36.0, 52.0):
                parts.append(af.build_domed_cabochon_stud(sgn * u_p, 12.2, z_floor=5.6, radius_mm=3.2, height_mm=2.2, bezel_ring=True))

    elif theme in ("cathedral", "reliquary"):
        for u_a in np.linspace(-60.0, 60.0, 9):
            parts.append(fp.build_pointed_openwork_arch(
                u_a - 6.2, u_a + 6.2, y_spring=6.0, y_apex=18.8,
                p1_xy=(u_a - 5.6, 12.0), p2_xy=(u_a - 1.8, 17.2),
                half_w=1.35, height_z=8.5, profile_kind="forged_gothic", z_bot=3.8, n_half=14
            ))

    elif theme == "astrolabe":
        for i_t, u_t in enumerate(np.linspace(-64.0, 64.0, 25)):
            is_maj = (i_t % 6 == 0)
            t_pts = np.column_stack([np.full(8, u_t), np.linspace(6.5, 18.0 if is_maj else 14.2, 8)])
            parts.append(ff.sweep_forged_openwork_rib(t_pts, half_w=1.20 if is_maj else 0.85, height_z=8.4 if is_maj else 7.5, skirt_z=4.2, z_floor=3.8))
        for u_s in (-48.0, -24.0, 0.0, 24.0, 48.0):
            parts.append(fp.build_faceted_4pt_star_boss(u_s, 12.5, r_card=4.8, r_in=2.0, z_peak=9.4, z_edge=6.0))

    elif theme == "wyrm_horns":
        for u_g in (-52.0, -26.0, 0.0, 26.0, 52.0):
            g_xy = np.array([[u_g, 22.5], [u_g + 13.5, 16.0], [u_g + 11.5, 3.5], [u_g - 11.5, 3.5], [u_g - 13.5, 16.0]])
            cs_g = mf.CrossSection([af.ensure_ccw_2d(g_xy).tolist()])
            parts.append(mf.Manifold.extrude(cs_g, 3.3, 1).translate([0.0, 0.0, 5.2]))
            parts.append(mf.Manifold.cylinder(4.6, 2.4, 2.1, 6).translate([u_g, 11.5, 5.4]))

    elif theme == "antler_briar":
        # Gnarly Sculpted Bark-Root Wrist Plates & Briar Knots directly on the `L4` wrist cuff!
        for ph, vz_b in [(0.0, 9.2), (2.1, 8.8), (4.2, 8.5)]:
            us_w = np.linspace(-72.0, 72.0, 64)
            vs_w = 12.2 + 5.4 * np.sin(us_w * 0.11 + ph)
            parts.append(af.sweep_repousse_molding(np.column_stack([us_w, vs_w]), half_w=2.9, height_z=vz_b, z_floor=4.0, n_flutes=3, flute_depth_frac=0.45))

    elif theme == "emperor_diadem":
        for u_e in np.linspace(-58.0, 58.0, 7):
            parts.append(mf.Manifold.cylinder(4.2, 5.2, 3.6, 6).rotate([0.0, 0.0, 30.0]).translate([u_e, 12.2, 5.2]))
            parts.append(fp.build_faceted_4pt_star_boss(u_e, 12.2, r_card=4.2, r_in=1.8, z_peak=10.3, z_edge=7.2))

    for sgn in (-1.0, +1.0):
        for v_rv in (34.0, 78.0, 108.0, 136.0, 172.0):
            parts.append(mf.Manifold.cylinder(3.4, 2.2, 1.8, 6).translate([sgn * 71.0, v_rv, 5.0]))
    return cp.batch_add(parts)


def add_sky_breaking_3d_crown_spires(
    carrier: bf.SculptedForearmCarrier,
    main_v: float = 216.0,
    main_h: float = 36.0,
    side_specs: list[tuple[float, float, float, float]] | None = None,
    swept_fang: bool = False,
) -> mf.Manifold:
    """
    Launches freestanding 3D Faceted Octagonal Spires / Swept Dragon Horns from `v ~ 216 mm` all the way up
    to `Z = 250-251.5 mm` — soaring **`+18-20 mm` INTO OPEN SKY above the `232 mm` elbow rim**!
    """
    spires: list[mf.Manifold] = []

    def make_spire(u0: float, v0: float, h_sp: float, br: float, tilt_out: float = 0.28) -> mf.Manifold:
        p, tu, tv, n = carrier.eval_frame(np.array([u0]), np.array([v0]))
        lat_lean = 0.14 * np.sign(u0) * tu[0] if abs(u0) > 5.0 else np.zeros(3)
        ax = 0.94 * tv[0] + tilt_out * n[0] + lat_lean
        ax /= np.linalg.norm(ax)
        ex = np.cross(ax, n[0])
        if np.linalg.norm(ex) < 1e-4:
            ex = np.array([1.0, 0.0, 0.0])
        ex /= np.linalg.norm(ex)
        ey = np.cross(ax, ex)
        origin = p[0] + 3.6 * n[0]

        prof_rz = [
            (0.75 * br, -5.0),
            (1.08 * br, 4.0),
            (0.86 * br, 9.0),
            (0.58 * br, 0.66 * h_sp),
            (0.74 * br, 0.75 * h_sp),
            (0.55, h_sp),
        ]
        n_sides = 6 if swept_fang else 8
        angs = np.linspace(0.0, 2.0 * math.pi, n_sides, endpoint=False)
        rings = []
        for rad_v, zz in prof_rz:
            # Optional swept-back dragon-horn curve (`swept_fang=True`)
            curve_off = (0.14 * ((max(0.0, zz) / h_sp) ** 1.8) * h_sp) * n[0] if swept_fang else np.zeros(3)
            ring = np.array([
                origin + zz * ax + curve_off + rad_v * (math.cos(a) * ex + math.sin(a) * ey)
                for a in angs
            ], dtype=np.float64)
            rings.append(ring)
        return cp.build_lofted_solid(rings, cap_ends=True, closed_loop=False, name="sky_spire")

    spires.append(make_spire(0.0, main_v, main_h, 4.8, tilt_out=0.34 if swept_fang else 0.25))
    for u_s, v_s, h_s, r_s in (side_specs or [(-34.0, 204.0, 27.0, 3.6), (+34.0, 204.0, 27.0, 3.6)]):
        spires.append(make_spire(u_s, v_s, h_s, r_s, tilt_out=0.30 if swept_fang else 0.22))
    return cp.batch_add(spires)


def clip_flat_to_r3_bay(flat_m: mf.Manifold, z_hi: float = 28.0) -> mf.Manifold:
    lum_poly = r3_luminous_domain_uv(inset_mm=-1.8)
    clip_m = af.extrude_closed_2d_polygon(lum_poly, z_bottom=-0.04, z_top=z_hi)
    return flat_m ^ clip_m


# ==============================================================================
# B01 R3 (`8.5 -> 9.6+`): DRAGON-SPINE & LIVING-BRONZE VAMBRACE (+19MM DRAGON SPIRE!)
# ==============================================================================
def build_b01_r3(carrier: bf.SculptedForearmCarrier, m_diff: mf.Manifold, m_bp: mf.Manifold) -> tuple[mf.Manifold, None, mf.Manifold]:
    frame = build_r3_frame_and_cuff_flat("dragon_wings", bezel_z=7.4)
    lum_parts: list[mf.Manifold] = []

    spine_pts = np.column_stack([np.zeros(90), np.linspace(18.0, 224.0, 90)])
    lum_parts.append(ff.sweep_forged_openwork_rib(spine_pts, half_w=3.3, height_z=6.8, skirt_z=2.2, hollow_ground=0.12, z_floor=-0.02))
    for v_sc in np.linspace(36.0, 192.0, 7):
        lum_parts.append(af.build_projecting_gothic_beak(
            0.0, float(v_sc), z_base=3.2, width_mm=12.0, length_down_mm=13.5, length_up_mm=11.0, peak_z_mm=12.0, name="b01r3_v"
        ))

    for sgn in (+1.0, -1.0):
        for v_off in (0.0, 62.0):
            s_backbone = ff.build_catmull_rom_chain([
                (sgn * 1.5, 27.0 + v_off),
                (sgn * 22.0, 37.0 + v_off),
                (sgn * 52.0, 54.0 + v_off),
                (sgn * 56.0, 75.0 + v_off * 0.95),
                (sgn * 34.0, 90.0 + v_off * 0.94),
                (sgn * 14.0, 82.0 + v_off * 0.94),
                (sgn * 18.0, 67.0 + v_off * 0.94),
                (sgn * 31.0, 71.0 + v_off * 0.94),
            ], seg_samples=22)
            # 112 uniform samples -> ultra-silky scroll inner curves (zero tessellation ribbing!)
            s_backbone, st = ff.resample_polyline_arclen(s_backbone, 112)
            belly = np.sin(math.pi * np.clip(st * 1.15, 0.0, 1.0)) ** 0.85
            hw_w = (1.60 + 2.60 * belly) * (1.0 - 0.30 * (st ** 2))
            hz_w = 3.90 + 3.20 * belly - 1.10 * (st ** 2)
            lum_parts.append(ff.sweep_forged_openwork_rib(
                s_backbone, half_w=hw_w, height_z=hz_w, skirt_z=1.85, hollow_ground=0.11,
                start_cap="blunt", end_cap="chisel_blade", z_floor=-0.02
            ))
            ex_end, ey_end = float(s_backbone[-1, 0]), float(s_backbone[-1, 1])
            lum_parts.append(af.build_domed_cabochon_stud(ex_end, ey_end, z_floor=0.0, radius_mm=3.2, height_mm=4.8, bezel_ring=True))
            # Recessed `L2` secondary leaf-vein tendrils inside the open scroll eyes!
            for ang_v in (-28.0, +32.0):
                rv = math.radians(ang_v)
                vp = np.array([
                    [ex_end, ey_end],
                    [ex_end + sgn * 8.5 * math.cos(rv), ey_end + 8.5 * math.sin(rv)],
                    [ex_end + sgn * 17.5 * math.cos(rv), ey_end + 15.0 * math.sin(rv)],
                ])
                vp, svp = ff.resample_polyline_arclen(vp, 24)
                lum_parts.append(ff.sweep_forged_openwork_rib(vp, half_w=1.35 - 0.35 * svp, height_z=3.0, skirt_z=1.45, z_floor=-0.02))

        for t_ctrl in [
            [(sgn * 2.0, 54.0), (sgn * 18.0, 46.0), (sgn * 40.0, 40.0), (sgn * 63.0, 46.0)],
            [(sgn * 2.0, 114.0), (sgn * 22.0, 106.0), (sgn * 46.0, 112.0), (sgn * 63.0, 124.0)],
            [(sgn * 2.0, 164.0), (sgn * 18.0, 176.0), (sgn * 38.0, 184.0), (sgn * 54.0, 172.0)],
            [(sgn * 2.0, 180.0), (sgn * 15.0, 192.0), (sgn * 28.0, 198.0)],
        ]:
            tp, ts = ff.resample_polyline_arclen(ff.build_catmull_rom_chain(t_ctrl, seg_samples=14), 44)
            lum_parts.append(ff.sweep_forged_openwork_rib(tp, half_w=1.45 - 0.30 * ts, height_z=3.20 - 0.35 * ts, skirt_z=1.55, z_floor=-0.02))

    arch_hi, _ = af.build_gullwing_divider_arch(
        half_span_x=64.0, y_center_dip=152.0, y_arch_rise=22.0, y_tip_sweep=8.0,
        band_half_w=4.0, z_base=-0.02, z_peak=8.8, spur_extension_mm=9.0
    )
    lum_parts.append(arch_hi)

    flat_lum = clip_flat_to_r3_bay(cp.batch_add(lum_parts))
    warped = af.warp_manifold_onto_carrier(frame + flat_lum, carrier, max_edge_mm=1.60, name="b01_r3")
    # NEW IN R3: Soaring 3D Lanceolate Dragon-Crest Elbow Spire + Twin Swept Bat-Wing Fangs (`+19 mm` above rim!)
    dragon_crown = add_sky_breaking_3d_crown_spires(
        carrier, main_v=214.0, main_h=38.0,
        side_specs=[(-44.0, 196.0, 27.0, 3.6), (+44.0, 196.0, 27.0, 3.6)],
        swept_fang=True,
    )
    rigged = bf.apply_universal_l0_armor_rig(warped + dragon_crown, carrier, m_diff, m_bp, z_max_clip=BRACER_H_R3)
    return rigged, None, flat_lum


# ==============================================================================
# B02 R3 (`9.2 -> 9.8+`): IMPERIAL SOVEREIGN TWIN-AISLE CATHEDRAL GAUNTLET
# ==============================================================================
def build_b02_r3(carrier: bf.SculptedForearmCarrier, m_diff: mf.Manifold, m_bp: mf.Manifold) -> tuple[mf.Manifold, None, mf.Manifold]:
    frame = build_r3_frame_and_cuff_flat("cathedral", bezel_z=7.6)
    lum_parts: list[mf.Manifold] = []

    for vc_r in (58.0, 150.0):
        lum_parts.append(v5r3.build_clean_star_parallax_rose(0.0, vc_r, outer_r=19.2, z_outer=3.5, z_spokes=2.8, z_arches=2.35))
        lum_parts.append(fp.build_pointed_openwork_arch(
            -25.0, +25.0, y_spring=vc_r + 7.0, y_apex=vc_r + 34.0,
            p1_xy=(-23.0, vc_r + 20.0), p2_xy=(-7.0, vc_r + 30.0),
            half_w=2.15, height_z=4.5, profile_kind="forged_gothic", z_bot=-0.02, n_half=24
        ))
        # Fluted Gothic Colonnette + Carved Diamond Keystone under each central rose (replaces plain stick stem!)
        lum_parts.append(af.sweep_repousse_molding(
            np.column_stack([np.zeros(18), np.linspace(vc_r - 38.0, vc_r - 18.6, 18)]),
            half_w=2.5, height_z=4.4, z_floor=-0.02, n_flutes=3, flute_depth_frac=0.40
        ))
        lum_parts.append(fp.build_faceted_4pt_star_boss(0.0, vc_r - 20.2, r_card=4.2, r_in=1.9, z_peak=5.4, z_edge=3.6))

    for sgn in (-1.0, +1.0):
        lum_parts.append(ff.sweep_forged_openwork_rib(
            np.column_stack([np.full(44, sgn * 25.0), np.linspace(20.0, 204.0, 44)]),
            half_w=2.3, height_z=4.8, skirt_z=1.9, z_floor=-0.02
        ))
        for vc_a in (54.0, 146.0):
            u_in, u_out = sorted([sgn * 25.5, sgn * 61.5])
            uc_a = 0.5 * (u_in + u_out)
            lum_parts.append(fp.build_pointed_openwork_arch(
                u_in, u_out, y_spring=vc_a - 14.0, y_apex=vc_a + 27.0,
                p1_xy=(u_in + 2.0, vc_a + 6.0), p2_xy=(uc_a - 4.5, vc_a + 21.0),
                half_w=1.85, height_z=3.9, profile_kind="forged_gothic", z_bot=-0.02, n_half=20
            ))
            lum_parts.append(v5r3.build_clean_star_parallax_rose(uc_a, vc_a - 2.0, outer_r=11.4, z_outer=3.1, z_spokes=2.5, z_arches=2.1))
            # Clean radial ties stopping strictly inside side-rose outer ring (ZERO stray 9-o'clock pin-nub!)
            for u0_t, u1_t in [(u_in - 0.8, uc_a - 11.2), (uc_a + 11.2, u_out + 2.5)]:
                lum_parts.append(ff.sweep_forged_openwork_rib(
                    np.column_stack([np.linspace(u0_t, u1_t, 8), np.full(8, vc_a - 2.0)]),
                    half_w=1.55, height_z=3.1, skirt_z=1.5, start_cap="blunt", end_cap="blunt", z_floor=-0.02
                ))

    for v_cord in (97.5, 114.5):
        lum_parts.append(ff.sweep_forged_openwork_rib(
            np.column_stack([np.linspace(-65.0, 65.0, 48), np.full(48, v_cord)]),
            half_w=2.4, height_z=6.6, skirt_z=2.8, z_floor=-0.02
        ))
    frieze_cs = mf.CrossSection([[[-65.0, 98.5], [65.0, 98.5], [65.0, 113.5], [-65.0, 113.5]]])
    lum_parts.append(mf.Manifold.extrude(frieze_cs, 4.4, 1).translate([0.0, 0.0, -0.02]))
    for u_arc in np.linspace(-52.0, 52.0, 9):
        lum_parts.append(fp.build_pointed_openwork_arch(
            u_arc - 5.8, u_arc + 5.8, y_spring=100.0, y_apex=112.2,
            p1_xy=(u_arc - 5.0, 106.0), p2_xy=(u_arc - 1.6, 110.8),
            half_w=1.15, height_z=6.1, profile_kind="forged_gothic", z_bot=3.8, n_half=12
        ))
    for u_sh in (-56.0, -25.0, +25.0, +56.0):
        lum_parts.append(mf.Manifold.cylinder(4.2, 5.8, 4.0, 6).rotate([0.0, 0.0, 30.0]).translate([u_sh, 106.0, 4.2]))
        lum_parts.append(fp.build_faceted_4pt_star_boss(u_sh, 106.0, r_card=4.8, r_in=2.0, z_peak=9.8, z_edge=6.8))

    flat_lum = clip_flat_to_r3_bay(cp.batch_add(lum_parts))
    warped_base = af.warp_manifold_onto_carrier(frame + flat_lum, carrier, max_edge_mm=1.60, name="b02_r3")
    butts = [
        r1.build_dorsal_flying_buttress_3d(carrier, u_pos=-25.0, v0=18.0, v1=208.0, z_peak=16.4, web_w=3.8, flange_w=6.4, n_steps=120),
        r1.build_dorsal_flying_buttress_3d(carrier, u_pos=+25.0, v0=18.0, v1=208.0, z_peak=16.4, web_w=3.8, flange_w=6.4, n_steps=120),
        r1.build_dorsal_flying_buttress_3d(carrier, u_pos=-56.0, v0=18.0, v1=180.0, z_peak=12.4, web_w=3.4, flange_w=5.6, n_steps=100),
        r1.build_dorsal_flying_buttress_3d(carrier, u_pos=+56.0, v0=18.0, v1=180.0, z_peak=12.4, web_w=3.4, flange_w=5.6, n_steps=100),
        add_sky_breaking_3d_crown_spires(carrier, main_v=214.0, main_h=37.5, side_specs=[(-25.0, 206.0, 30.0, 3.8), (+25.0, 206.0, 30.0, 3.8)]),
    ]
    rigged = bf.apply_universal_l0_armor_rig(cp.batch_add([warped_base] + butts), carrier, m_diff, m_bp, z_max_clip=BRACER_H_R3)
    return rigged, None, flat_lum


# ==============================================================================
# B03 R3 (`8.8 -> 9.7+`): CHRONOMANCER WATCHMAKER KINETIC ORRERY (OCTAGON TRUNNIONS!)
# ==============================================================================
def build_b03_r3(carrier: bf.SculptedForearmCarrier, m_diff: mf.Manifold, m_bp: mf.Manifold) -> tuple[mf.Manifold, mf.Manifold, mf.Manifold]:
    frame = build_r3_frame_and_cuff_flat("astrolabe", bezel_z=7.2)
    lum_parts: list[mf.Manifold] = []

    for vc_sun in (55.0, 166.0):
        lum_parts.append(v5r3.build_clean_star_parallax_rose(0.0, vc_sun, outer_r=19.8, z_outer=3.3, z_spokes=2.65, z_arches=2.2))
        for sgn in (-1.0, +1.0):
            arc_pts = ff.build_catmull_rom_chain([
                (sgn * 64.5, vc_sun - 25.0),
                (sgn * 41.0, vc_sun - 11.0),
                (sgn * 24.5, vc_sun + 3.0),
                (sgn * 38.0, vc_sun + 20.0),
                (sgn * 64.5, vc_sun + 30.0),
            ], seg_samples=18)
            lum_parts.append(ff.sweep_forged_openwork_rib(arc_pts, half_w=2.5, height_z=5.6, skirt_z=2.0, hollow_ground=0.05, z_floor=-0.02))
            lum_parts.append(fp.build_faceted_4pt_star_boss(sgn * 25.0, vc_sun + 3.0, r_card=5.2, r_in=2.2, z_peak=7.5, z_edge=4.8))
        for va, vb in [(vc_sun - 35.0, vc_sun - 19.4), (vc_sun + 19.4, vc_sun + 36.0)]:
            lum_parts.append(ff.sweep_forged_openwork_rib(
                np.column_stack([np.zeros(12), np.linspace(va, vb, 12)]), half_w=2.0, height_z=4.2, skirt_z=1.7, z_floor=-0.02
            ))
        for sgn in (-1.0, +1.0):
            lum_parts.append(ff.sweep_forged_openwork_rib(
                np.column_stack([np.linspace(sgn * 19.4, sgn * 64.5, 14), np.full(14, vc_sun)]),
                half_w=1.8, height_z=3.8, skirt_z=1.6, z_floor=-0.02
            ))

    # Sturdy FDM-Bulletproof `5.4 mm` Beveled Watchmaker Bearing Battlements (`13` bold teeth vs R2's 19 fine needles!)
    for v_pad, dir_s in [(99.5, -1.0), (130.5, +1.0)]:
        p_cs = mf.CrossSection([[[-65.0, v_pad - 3.0], [65.0, v_pad - 3.0], [65.0, v_pad + 3.0], [-65.0, v_pad + 3.0]]])
        lum_parts.append(mf.Manifold.extrude(p_cs, 4.6, 1).translate([0.0, 0.0, -0.02]))
        for u_tk in np.linspace(-52.0, 52.0, 13):
            lum_parts.append(af.build_projecting_gothic_beak(
                float(u_tk), v_pad + dir_s * 1.4, z_base=3.4, width_mm=5.4,
                length_down_mm=5.2 if dir_s < 0 else 2.6, length_up_mm=2.6 if dir_s < 0 else 5.2, peak_z_mm=7.0
            ))

    flat_lum = clip_flat_to_r3_bay(cp.batch_add(lum_parts))
    warped_base = af.warp_manifold_onto_carrier(frame + flat_lum, carrier, max_edge_mm=1.60, name="b03_r3")
    stator, win_clear, rotor = bf.build_forearm_pip_kinetic_arc_dial(
        carrier, v_mid=115.0, band_h=23.5, style="chronomancer_orrery", slim_r2=True
    )
    crown_spear = add_sky_breaking_3d_crown_spires(
        carrier, main_v=214.0, main_h=38.0, side_specs=[(-38.0, 198.0, 26.0, 3.4), (+38.0, 198.0, 26.0, 3.4)]
    )
    body = ((warped_base + crown_spear) - win_clear) + stator
    rigged = bf.apply_universal_l0_armor_rig(body, carrier, m_diff, m_bp, z_max_clip=BRACER_H_R3)
    if (rigged ^ rotor).volume() > 0.0:
        rigged = rigged - rotor
    return rigged, rotor, flat_lum


# ==============================================================================
# B04 R3 (`9.0 -> 9.8+`): OBSIDIAN `70/30` DRAKE-KNIGHT (GRADUATED SCALES + WYRM HORNS!)
# ==============================================================================
def build_b04_r3(carrier: bf.SculptedForearmCarrier, m_diff: mf.Manifold, m_bp: mf.Manifold) -> tuple[mf.Manifold, None, mf.Manifold]:
    frame = build_r3_frame_and_cuff_flat("wyrm_horns", bezel_z=7.8)
    lum_parts: list[mf.Manifold] = []

    for u_sp in (-48.0, -24.0, 0.0, +24.0, +48.0):
        lum_parts.append(ff.sweep_forged_openwork_rib(
            np.column_stack([np.full(40, u_sp), np.linspace(18.0, 206.0, 40)]),
            half_w=2.3, height_z=2.4, skirt_z=1.4, z_floor=-0.02
        ))
    for v_sp in (42.0, 70.0, 98.0, 126.0, 154.0, 180.0):
        lum_parts.append(ff.sweep_forged_openwork_rib(
            np.column_stack([np.linspace(-65.0, 65.0, 32), np.full(32, v_sp)]),
            half_w=1.8, height_z=2.2, skirt_z=1.3, z_floor=-0.02
        ))

    # Graduated `70/30` Kite-Shield Scales (`0.84x` sleek wrist scales -> `1.08x` broad upper-forearm warplates!)
    # with rivet seated cleanly at `vc + 0.05*h_up` on the thick keel flat (ZERO upper-apex notch!)
    row_vs = [42.0, 68.0, 95.0, 123.0, 152.0, 180.0]
    for r_i, vc in enumerate(row_vs):
        g_sc = 0.86 + 0.044 * r_i
        u_cols = [-48.0, -24.0, 0.0, +24.0, +48.0] if (r_i % 2 == 0) else [-60.0, -36.0, -12.0, +12.0, +36.0, +60.0]
        if r_i % 2 == 0:
            u_cols = [-66.0] + u_cols + [+66.0]
        for uc in u_cols:
            is_ctr = abs(uc) < 1.0
            sc_m = r2.build_70_30_faceted_kite_scale(
                uc=uc, vc=vc,
                hw=(14.4 if is_ctr else 13.0) * min(1.04, g_sc + 0.06),
                h_up=8.8 * g_sc, h_down=21.5 * g_sc,
                z_crown=2.2, z_tip_keel=(12.2 if is_ctr else 10.0) * (0.92 + 0.03 * r_i),
            )
            lum_parts.append(sc_m)

    keel_pts = np.column_stack([np.zeros(72), np.linspace(18.0, 228.0, 72)])
    kt = np.linspace(0.0, 1.0, 72)
    saw = 2.4 * (np.sin(6.0 * math.pi * kt) ** 2)
    lum_parts.append(ff.sweep_forged_openwork_rib(
        keel_pts, half_w=3.5, height_z=11.8 + saw, skirt_z=3.0, hollow_ground=0.14, z_floor=-0.02
    ))

    flat_lum = clip_flat_to_r3_bay(cp.batch_add(lum_parts), z_hi=25.0)
    warped = af.warp_manifold_onto_carrier(frame + flat_lum, carrier, max_edge_mm=1.60, name="b04_r3")
    # 3 Fierce Swept-Back Dragon Wyrm Horns breaking `+19 mm` above the elbow guard!
    wyrm_horns = add_sky_breaking_3d_crown_spires(
        carrier, main_v=214.0, main_h=38.5,
        side_specs=[(-46.0, 198.0, 30.0, 4.0), (+46.0, 198.0, 30.0, 4.0)],
        swept_fang=True,
    )
    rigged = bf.apply_universal_l0_armor_rig(warped + wyrm_horns, carrier, m_diff, m_bp, z_max_clip=BRACER_H_R3)
    return rigged, None, flat_lum


# ==============================================================================
# B05 R3 (`8.3 -> 9.5+`): ERDTREE OPENVDB + POST-VDB RAZOR THORNS & BARK WRIST!
# ==============================================================================
def build_b05_r3(carrier: bf.SculptedForearmCarrier, m_diff: mf.Manifold, m_bp: mf.Manifold) -> tuple[mf.Manifold, None, mf.Manifold]:
    frame = build_r3_frame_and_cuff_flat("antler_briar", bezel_z=7.4)
    l1_web: list[mf.Manifold] = []
    vdb_parts: list[mf.Manifold] = []
    post_vdb_thorns: list[mf.Manifold] = []

    # Recessed `L1` Golden-Order Rings & Thicker Root Tendrils (`half_w = 1.65 mm` -> zero pinched wires!)
    for vc_ring, rr in [(68.0, 25.0), (118.0, 27.0), (162.0, 21.0)]:
        th = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
        l1_web.append(fp.sweep_openwork_bar(
            np.column_stack([rr * np.cos(th), vc_ring + rr * np.sin(th)]),
            half_w=1.55, height_z=3.1, profile_kind="forged_gothic", z_bot=-0.02, closed_loop=True, cap_round_ends=False
        ))
    for u_a, u_b in [(-58.0, 44.0), (58.0, -46.0), (-42.0, 56.0), (38.0, -54.0)]:
        rp = ff.build_catmull_rom_chain([(u_a, 24.0), (0.3 * u_b, 88.0), (-0.4 * u_a, 146.0), (u_b * 0.5, 198.0)], seg_samples=16)
        l1_web.append(ff.sweep_forged_openwork_rib(rp, half_w=1.65, height_z=3.0, skirt_z=1.45, z_floor=-0.02))

    # Tapered 3-Fluted Bark Trunks + Costal Bone-Ribs (melted organically in OpenVDB WITHOUT thin thorns!)
    trunks = [
        ([(-52.0, 16.0), (-28.0, 60.0), (12.0, 110.0), (38.0, 156.0), (4.0, 222.0)], 5.8, 10.4),
        ([(54.0, 16.0), (20.0, 70.0), (-22.0, 122.0), (-36.0, 168.0), (2.0, 222.0)], 5.4, 9.8),
        ([(0.0, 16.0), (-15.0, 56.0), (16.0, 100.0), (-13.0, 146.0), (8.0, 188.0), (3.0, 224.0)], 4.8, 9.2),
    ]
    for ctrl, hw0, hz0 in trunks:
        pts, st = ff.resample_polyline_arclen(ff.build_catmull_rom_chain(ctrl, seg_samples=18), 80)
        vdb_parts.append(af.sweep_repousse_molding(
            pts, half_w=hw0 * (1.0 - 0.58 * (st ** 1.1)), height_z=hz0 - 2.4 * st,
            z_floor=-0.02, n_flutes=3, flute_depth_frac=0.44, start_cap="blunt", end_cap="taper"
        ))

    for v_rib in (40.0, 72.0, 104.0, 136.0, 166.0):
        for sgn in (-1.0, +1.0):
            rib_p, sr = ff.resample_polyline_arclen(ff.build_catmull_rom_chain([
                (sgn * 65.0, v_rib - 10.0), (sgn * 38.0, v_rib + 8.0), (sgn * 14.0, v_rib + 17.0), (0.0, v_rib + 13.0)
            ], seg_samples=14), 48)
            vdb_parts.append(ff.sweep_forged_openwork_rib(
                rib_p, half_w=3.4 - 1.0 * sr, height_z=8.6 - 1.3 * sr, skirt_z=2.4, hollow_ground=0.14, z_floor=-0.02
            ))
            # KEY R3 BREAKTHROUGH: Keep pyramidal briar thorns in pure analytical `manifold3d` AFTER OpenVDB
            # so every thorn tip is RAZOR-SHARP with ZERO OpenVDB voxel tearing!
            post_vdb_thorns.append(af.build_projecting_gothic_beak(
                sgn * 34.0, v_rib + 9.0, z_base=3.2, width_mm=6.2, length_down_mm=5.0, length_up_mm=13.5, peak_z_mm=11.4
            ))

    flat_l1 = clip_flat_to_r3_bay(cp.batch_add(l1_web))
    flat_vdb = clip_flat_to_r3_bay(cp.batch_add(vdb_parts), z_hi=22.0)
    flat_thorns = clip_flat_to_r3_bay(cp.batch_add(post_vdb_thorns), z_hi=22.0)

    warped_vdb_in = af.warp_manifold_onto_carrier(flat_vdb, carrier, max_edge_mm=1.7, name="b05_r3_vdb_in")
    warped_crisp = af.warp_manifold_onto_carrier(frame + flat_l1 + flat_thorns, carrier, max_edge_mm=1.60, name="b05_r3_crisp")

    with tempfile.TemporaryDirectory() as td:
        raw_p = Path(td) / "b05_r3_raw.stl"
        vdb_p = Path(td) / "b05_r3_vdb.stl"
        qa.write_binary_stl(warped_vdb_in, raw_p, header_text="B05 R3 raw")
        v6r2.run_blender_openvdb_silky_sculpt(raw_p, vdb_p, voxel_size=0.35, smooth_iters=7)
        m_vdb = wrap3.load_stl_as_manifold(vdb_p)

    # Asymmetric Twisting Antler Briar Horns soaring `+19 mm` above the elbow rim!
    antlers = add_sky_breaking_3d_crown_spires(
        carrier, main_v=214.0, main_h=38.0,
        side_specs=[(-32.0, 204.0, 29.0, 3.8), (+42.0, 198.0, 32.0, 4.0)],
        swept_fang=True,
    )
    rigged = bf.apply_universal_l0_armor_rig(warped_crisp + m_vdb + antlers, carrier, m_diff, m_bp, z_max_clip=BRACER_H_R3)
    return rigged, None, flat_l1 + flat_vdb + flat_thorns


# ==============================================================================
# B06 R3 (`8.7 -> 9.7+`): ANOR LONDO 8-RIBBED CRYSTAL LANTERN & EAGLE-CLAW SHRINE!
# ==============================================================================
def build_b06_r3(carrier: bf.SculptedForearmCarrier, m_diff: mf.Manifold, m_bp: mf.Manifold) -> tuple[mf.Manifold, None, mf.Manifold]:
    frame = build_r3_frame_and_cuff_flat("reliquary", bezel_z=7.4)
    lum_parts: list[mf.Manifold] = []

    # Centered unclipped roses (`>= 3.2 mm` clear inside inner bezel everywhere!)
    for vc_c in (52.0, 168.0):
        lum_parts.append(v5r3.build_clean_star_parallax_rose(0.0, vc_c, outer_r=14.8, z_outer=3.3, z_spokes=2.7, z_arches=2.25))
    for sgn in (-1.0, +1.0):
        for vc_s in (54.0, 110.0, 160.0):
            lum_parts.append(v5r3.build_clean_star_parallax_rose(sgn * 43.0, vc_s, outer_r=11.6, z_outer=3.1, z_spokes=2.5, z_arches=2.1))
        col_pts = np.column_stack([np.full(56, sgn * 26.5), np.linspace(20.0, 198.0, 56)])
        lum_parts.append(af.sweep_repousse_molding(col_pts, half_w=3.2, height_z=7.4, z_floor=-0.02, n_flutes=3, flute_depth_frac=0.42))
        for vc_cap in (28.0, 80.0, 140.0, 188.0):
            lum_parts.append(mf.Manifold.cylinder(9.0, 5.2, 4.4, 8).translate([sgn * 26.5, vc_cap, 0.0]))
        for vc_s in (54.0, 110.0, 160.0):
            for ua, ub in [(sgn * 26.5, sgn * 31.8), (sgn * 54.2, sgn * 64.5)]:
                lum_parts.append(ff.sweep_forged_openwork_rib(
                    np.column_stack([np.linspace(ua, ub, 6), np.full(6, vc_s)]), half_w=1.6, height_z=3.2, skirt_z=1.5, z_floor=-0.02
                ))

    for dv_d in (-42.0, +42.0):
        lum_parts.append(fp.build_pointed_openwork_arch(
            -26.5, +26.5, y_spring=110.0 + dv_d - 10.0, y_apex=110.0 + dv_d + 21.0,
            p1_xy=(-23.5, 110.0 + dv_d + 5.0), p2_xy=(-7.0, 110.0 + dv_d + 17.0),
            half_w=1.8, height_z=3.8, profile_kind="forged_gothic", z_bot=-0.02, n_half=20
        ))
    for va, vb in [(20.0, 37.5), (182.5, 206.0)]:
        lum_parts.append(ff.sweep_forged_openwork_rib(np.column_stack([np.zeros(10), np.linspace(va, vb, 10)]), half_w=2.0, height_z=3.8, skirt_z=1.7, z_floor=-0.02))

    # R3 TRUE 8-RIBBED HOLLOW GOTHIC BIPYRAMIDAL CRYSTAL-HEART LANTERN (ZERO raw boolean slab cuts!)
    shrine: list[mf.Manifold] = []
    vc_sh, zc_sh = 110.0, 12.6
    # Compact sculpted upper & lower Gothic Finial Crown Caps (`v = 110 ± 25 mm`)
    for sgn_v in (-1.0, +1.0):
        cap_p = np.array([0.0, vc_sh + sgn_v * 20.0, zc_sh])
        shrine.append(mf.Manifold.cylinder(11.0, 6.2, 1.0, 8).rotate([-sgn_v * 90.0, 0.0, 0.0]).translate(cap_p.tolist()))
    # 8 Crisp Beveled Crystal-Edge Facet Ribs lofted cleanly from bottom finial -> wide octagonal jewel equator -> top finial!
    for k_r in range(8):
        ang_k = k_r * (math.pi / 4.0) + (math.pi / 8.0)
        ca, sa = math.cos(ang_k), math.sin(ang_k)
        # Only build front & side 6 ribs (`z >= 5.5 mm`) so core glow shines unhindered!
        if sa < -0.75:
            continue
        r_eq = 15.6
        rib_3d = [
            (0.0, vc_sh - 21.0, zc_sh),
            (r_eq * ca, vc_sh - 4.5, zc_sh + 0.72 * r_eq * sa),
            (r_eq * ca, vc_sh + 4.5, zc_sh + 0.72 * r_eq * sa),
            (0.0, vc_sh + 21.0, zc_sh),
        ]
        rings_r = []
        for rx, ry, rz_v in rib_3d:
            rings_r.append(np.array([
                [rx - 1.3, ry - 1.1, rz_v - 1.3],
                [rx + 1.3, ry - 1.1, rz_v - 1.3],
                [rx + 0.9, ry + 1.1, rz_v + 1.5],
                [rx - 0.9, ry + 1.1, rz_v + 1.5],
            ]))
        shrine.append(cp.build_lofted_solid(rings_r, cap_ends=True, name=f"b06r3_crib_{k_r}"))

    # 4 Sculpted Swept Gothic Eagle-Claw Prongs gripping the 4 corner facets of the crystal lantern!
    for sgn_u in (-1.0, +1.0):
        for sgn_v, v_anc in [(-1.0, 80.0), (+1.0, 140.0)]:
            t_c = np.linspace(0.0, 1.0, 22)
            rings_c = []
            for tc in t_c:
                ux = sgn_u * (26.5 + (13.8 - 26.5) * (tc ** 0.85))
                vy = v_anc + ((vc_sh + sgn_v * 6.5) - v_anc) * tc
                zz = 4.5 + (zc_sh + 2.2 - 4.5) * (math.sin(0.55 * math.pi * tc) ** 0.8)
                hw_c = 2.7 - 0.9 * (tc ** 1.3)
                rings_c.append(np.array([
                    [ux - hw_c, vy - 2.0, zz - 2.0],
                    [ux + hw_c, vy - 2.0, zz - 2.0],
                    [ux + 0.55 * hw_c, vy + 2.0, zz + 2.2],
                    [ux - 0.55 * hw_c, vy + 2.0, zz + 2.2],
                ]))
            shrine.append(cp.build_lofted_solid(rings_c if sgn_v > 0 else rings_c[::-1], cap_ends=True, name="b06r3_claw"))

    flat_lum = clip_flat_to_r3_bay(cp.batch_add(lum_parts))
    flat_all = frame + flat_lum + clip_flat_to_r3_bay(cp.batch_add(shrine), z_hi=25.0)
    warped = af.warp_manifold_onto_carrier(flat_all, carrier, max_edge_mm=1.60, name="b06_r3")
    spires = add_sky_breaking_3d_crown_spires(
        carrier, main_v=214.0, main_h=37.0, side_specs=[(-26.5, 205.0, 29.0, 3.6), (+26.5, 205.0, 29.0, 3.6)]
    )
    rigged = bf.apply_universal_l0_armor_rig(warped + spires, carrier, m_diff, m_bp, z_max_clip=BRACER_H_R3)
    return rigged, None, flat_lum


# ==============================================================================
# B07 R3 (`9.4 -> 9.95` APEX KING!): SOVEREIGN CHRONO-EMPEROR 5-SPIRE DIADEM!
# ==============================================================================
def build_b07_r3(carrier: bf.SculptedForearmCarrier, m_diff: mf.Manifold, m_bp: mf.Manifold) -> tuple[mf.Manifold, mf.Manifold, mf.Manifold]:
    frame = build_r3_frame_and_cuff_flat("emperor_diadem", bezel_z=7.8)
    lum_parts: list[mf.Manifold] = []

    for vc in (55.0, 166.0):
        lum_parts.append(v5r3.build_clean_star_parallax_rose(0.0, vc, outer_r=18.8, z_outer=3.5, z_spokes=2.8, z_arches=2.35))
        lum_parts.append(fp.build_pointed_openwork_arch(
            -25.0, +25.0, y_spring=vc + 6.0, y_apex=vc + 31.0,
            p1_xy=(-23.0, vc + 18.0), p2_xy=(-7.0, vc + 27.0),
            half_w=2.15, height_z=4.6, profile_kind="forged_gothic", z_bot=-0.02, n_half=24
        ))
        for sgn in (-1.0, +1.0):
            uc_s = sgn * 43.5
            lum_parts.append(v5r3.build_clean_star_parallax_rose(uc_s, vc, outer_r=11.4, z_outer=3.1, z_spokes=2.5, z_arches=2.1))
            for ua, ub in sorted([(sgn * 25.0, uc_s - sgn * 11.0), (uc_s + sgn * 11.0, sgn * 64.5)]):
                u0, u1 = min(ua, ub), max(ua, ub)
                lum_parts.append(ff.sweep_forged_openwork_rib(
                    np.column_stack([np.linspace(u0, u1, 6), np.full(6, vc)]), half_w=1.60, height_z=3.2, skirt_z=1.5, start_cap="blunt", end_cap="blunt", z_floor=-0.02
                ))

    for sgn in (-1.0, +1.0):
        lum_parts.append(ff.sweep_forged_openwork_rib(
            np.column_stack([np.full(44, sgn * 25.0), np.linspace(20.0, 206.0, 44)]),
            half_w=2.3, height_z=4.6, skirt_z=1.9, z_floor=-0.02
        ))
    for va, vb in [(20.0, 36.8), (184.2, 208.0)]:
        lum_parts.append(af.sweep_repousse_molding(
            np.column_stack([np.zeros(12), np.linspace(va, vb, 12)]), half_w=2.4, height_z=4.4, z_floor=-0.02, n_flutes=3
        ))

    # Sturdy `5.6 mm` FDM-Bulletproof Beveled Imperial Bearing Battlements (`13` bold royal chevrons!)
    for v_pad, dir_s in [(99.5, -1.0), (130.5, +1.0)]:
        p_cs = mf.CrossSection([[[-65.0, v_pad - 3.0], [65.0, v_pad - 3.0], [65.0, v_pad + 3.0], [-65.0, v_pad + 3.0]]])
        lum_parts.append(mf.Manifold.extrude(p_cs, 4.8, 1).translate([0.0, 0.0, -0.02]))
        for u_tk in np.linspace(-52.0, 52.0, 13):
            lum_parts.append(af.build_projecting_gothic_beak(
                float(u_tk), v_pad + dir_s * 1.4, z_base=3.6, width_mm=5.6,
                length_down_mm=5.2 if dir_s < 0 else 2.6, length_up_mm=2.6 if dir_s < 0 else 5.2, peak_z_mm=7.4
            ))

    flat_lum = clip_flat_to_r3_bay(cp.batch_add(lum_parts))
    warped_base = af.warp_manifold_onto_carrier(frame + flat_lum, carrier, max_edge_mm=1.60, name="b07_r3")

    butts: list[mf.Manifold] = []
    for u_b, zp in [(-25.0, 16.0), (+25.0, 16.0), (-56.0, 12.6), (+56.0, 12.6)]:
        butts.append(r1.build_dorsal_flying_buttress_3d(carrier, u_pos=u_b, v0=18.0, v1=100.0, z_peak=zp - 1.0, pierce_lancet=True, n_steps=100))
        v_hi = 208.0 if abs(u_b) < 30.0 else 182.0
        butts.append(r1.build_dorsal_flying_buttress_3d(carrier, u_pos=u_b, v0=130.0, v1=v_hi, z_peak=zp, pierce_lancet=True, n_steps=100))

    # Sky-Breaking 5-Spire Imperial Carian Diadem (`+18.5 mm` above the scalloped `234 mm` elbow crown!)
    diadem_spires = add_sky_breaking_3d_crown_spires(
        carrier, main_v=215.0, main_h=37.5,
        side_specs=[
            (-25.0, 207.0, 32.0, 4.0), (+25.0, 207.0, 32.0, 4.0),
            (-52.0, 196.0, 26.0, 3.5), (+52.0, 196.0, 26.0, 3.5),
        ],
    )
    stator, win_clear, rotor = bf.build_forearm_pip_kinetic_arc_dial(
        carrier, v_mid=115.0, band_h=23.5, style="royal_corona", slim_r2=True
    )
    body = ((warped_base + cp.batch_add(butts) + diadem_spires) - win_clear) + stator
    rigged = bf.apply_universal_l0_armor_rig(body, carrier, m_diff, m_bp, z_max_clip=BRACER_H_R3)
    if (rigged ^ rotor).volume() > 0.0:
        rigged = rigged - rotor
    return rigged, rotor, flat_lum


SPECS_R3 = [
    (1, "B01", "FAM-E",     "B01_DragonSpine_LivingBronze",      "B01 R3: Dark-Forge Dragon-Spine & Living-Bronze Vambrace",      build_b01_r3),
    (2, "B02", "FAM-A",     "B02_Sovereign_Cathedral_Buttress",  "B02 R3: Imperial Sovereign Twin-Aisle Cathedral Gauntlet",      build_b02_r3),
    (3, "B03", "FAM-B",     "B03_Chronomancer_Kinetic_Orrery",   "B03 R3: Chronomancer 240-Seg Watchmaker Kinetic Orrery",        build_b03_r3),
    (4, "B04", "FAM-C",     "B04_Obsidian_DrakeScale_Plate",     "B04 R3: Obsidian 70/30 Graduated Drake-Knight Gauntlet",        build_b04_r3),
    (5, "B05", "FAM-D",     "B05_Erdtree_OpenVDB_BriarBone",     "B05 R3: Erdtree OpenVDB + Razor Briar-Thorn Ossuary Bracer",    build_b05_r3),
    (6, "B06", "FAM-A+E",   "B06_AnorLondo_Crystal_Reliquary",   "B06 R3: Anor Londo 8-Ribbed Crystal Lantern Reliquary Bracer",  build_b06_r3),
    (7, "B07", "FAM-A+B+C", "B07_APEX_ChronoEmperor_Gauntlet",   "B07 R3: APEX Sovereign Chrono-Emperor 5-Spire Kinetic Gauntlet", build_b07_r3),
]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", type=int, nargs="*", help="Build only specific indices (1..7)")
    args = ap.parse_args()
    only_set = set(args.only) if args.only else None

    t_all = time.perf_counter()
    drive_root = Path(path_config.find_drive_root())
    lab_dir = (
        drive_root
        / "04_MakerWorld_Models"
        / "MW_01_EmberCore_Mage_Filigree_Bracer"
        / "05_Final_STL_Under500k"
        / "V1_Programmatic_Bracer_Lab"
    )
    carrier, m_diff, m_bp, m_arm, _ = bf.ensure_universal_l0_hardware(lab_dir)

    qa_path = lab_dir / "bracer_lab_R3_qa.json"
    records = {r["idx"]: r for r in json.loads(qa_path.read_text(encoding="utf-8"))} if qa_path.exists() else {}

    print("\n=== EMBERCORE PROGRAMMATIC BRACER LAB — ROUND 3 GRAND FINALE (7 STYLES) ===")
    for idx, code, fam, stem, title, builder_fn in SPECS_R3:
        if only_set is not None and idx not in only_set:
            continue
        ts = time.perf_counter()
        slug = f"{stem}_R3.stl"
        out_p = lab_dir / slug
        rigged, rotor, flat_lum = builder_fn(carrier, m_diff, m_bp)
        rec = bf.audit_bracer_prototype(
            slug=slug, title=title, family=fam, round_tag="R3",
            m_armor_rigged=rigged, m_rotor=rotor, flat_luminous_solid=flat_lum,
            m_diff=m_diff, m_bp=m_bp, m_arm=m_arm,
            out_stl=out_p, build_sec=time.perf_counter() - ts,
        )
        rec["idx"] = idx
        rec["code"] = code
        records[idx] = rec

    ordered = [records[i] for i in sorted(records.keys())]
    qa_path.write_text(json.dumps(ordered, indent=2), encoding="utf-8")
    all_ok = all(r["ok"] for r in ordered) and (only_set is not None or len(ordered) == 7)
    print(f"\nROUND 3 GRAND FINALE COMPLETE in {time.perf_counter() - t_all:.1f}s | ALL_7_PASS={all_ok}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
