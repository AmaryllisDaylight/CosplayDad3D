#!/usr/bin/env python3
"""
EmberCore V5 Unified Switch Lab — ROUND 1 (`V5_01_R1`..`V5_07_R1`, Default: `embercore_mode=False` SOLID!)
===========================================================================================================
Compiles all 7 themed 3D volumetric worlds through our unified `embercore_mode: bool` switch:
  - `--mode solid`     (`embercore_mode=False`, DEFAULT): 100% ZERO light-passthrough holes! Converts all
    former light windows into recessed blind under-armor substrates (`5.2..6.8 mm` solid structural wall),
    converts eye/throat cutters into blind 3D shadow sockets, and outputs 1-piece standalone wearable
    cosplay bracers with 4 tucked `1-inch` rear strap slots (`radial_light_leak_rays == 0`).
  - `--mode embercore` (`embercore_mode=True`): Flips the exact same 7 world functions back into 3-layer
    pierced backlit EmberCore `LED_1` shells!
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import sys
import time

import manifold3d as mf
import numpy as np
from scipy.ndimage import binary_closing, gaussian_filter

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
BLITZ_DIR = REPO_ROOT / "generators" / "viral_makerworld_suite"
for _p in (SCRIPT_DIR, BLITZ_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import build_embercore_v4_organic_lab_r1 as r1
import build_embercore_v4_organic_lab_r3 as r3
import cap_primitives_lib as cp
import embercore_v3_rule_grammar_forge as rg
import embercore_v4_organic_morphogenesis_forge as v4f
import embercore_v5_unified_switch_forge as v5f
import organic_morphogenesis_lib as org


# ==============================================================================
# 1. V5_01 R1: ABYSSAL KRAKEN — SOLID DEEP-SEA REEF & 9 COLLARED ARMS (`embercore_mode`)
# ==============================================================================
def build_v5_01_r1_abyssal_kraken(carrier: rg.StakeAnvilVambraceCarrier, embercore_mode: bool = False):
    us, vs, ug, vg, du, dv = r1._make_uv_grid()
    nu, nv = ug.shape

    waist = -4.2 * np.exp(-0.5 * ((vg - 68.0) / 28.0) ** 2)
    left_swell = np.where(ug < 0, 10.5 * np.exp(-0.5 * ((vg - 188.0) / 36.0) ** 2), 3.8 * np.exp(-0.5 * ((vg - 146.0) / 30.0) ** 2))
    top_v_asym = np.where(ug <= 0.0, 249.0, 233.0 - 7.5 * org.smoothstep_np(0.0, 38.0, ug))
    s_top = np.clip((vg - 150.0) / np.maximum(18.0, top_v_asym - 150.0), 0.0, 1.2)
    crown_taper = np.where(vg > 150.0, (np.maximum(0.0, 1.0 - s_top ** 2.0) ** 1.32), 1.0)
    vis_u = (62.8 + waist + left_swell + 3.2 * np.sin(0.12 * vg + np.where(ug < 0, 0.2, 2.2))) * crown_taper
    vis_u = np.where(vg > top_v_asym, 0.0, vis_u)

    full_mask, ped_mask = v4f.build_base_rear_strap_flange_mask(ug, vg, vis_u, cuff_arch_dip=4.6)
    hull_sdf = v4f.mask_to_2d_sdf_mm(full_mask, du, dv, smooth_px=1.0)

    circ_eq = float(us[-1] - us[0])
    edge_dist, *_ = org.lloyd_relaxed_voronoi_venation(
        n_cells=108, lloyd_iters=4, nth=nu, nz=nv, circ_mm=circ_eq,
        z_bot=14.0, z_top=236.0, height_mm=float(vs[-1] - vs[0]), seed=4133, z_stretch=1.05,
    )
    warp_n = 1.7 * np.sin(0.15 * ug + 0.12 * vg) + 1.2 * np.cos(0.22 * ug - 0.17 * vg)
    coral_web = (edge_dist + 0.45 * warp_n) < 3.45
    shelf_coral = np.zeros_like(coral_web)
    for uc_s, vc_s, wu_s, hv_s in [(-38.0, 114.0, 22.0, 6.5), (36.0, 134.0, 24.0, 6.8), (-30.0, 56.0, 22.0, 6.2), (32.0, 68.0, 22.0, 6.2)]:
        shelf_coral |= (np.hypot((ug - uc_s) / wu_s, (vg - vc_s) / hv_s) <= 1.0)
    kraken_seat = np.hypot((ug + 10.0) / 34.0, (vg - 192.0) / 42.0) <= 1.0
    frame_solid = (hull_sdf < 6.8) | (vg < 18.5 + 3.2 * np.cos(ug * 0.13)) | kraken_seat | shelf_coral
    fg_mask = binary_closing(full_mask & (coral_web | frame_solid), structure=np.ones((4, 4), dtype=bool)) & full_mask
    pat_sdf = v4f.mask_to_2d_sdf_mm(fg_mask, du, dv, smooth_px=0.90)

    z_fg = 7.4 + np.clip(pat_sdf * 0.65, 0.0, 3.6) + 2.6 * shelf_coral.astype(np.float64) + 1.6 * org.smoothstep_np(6.8, 1.5, hull_sdf)
    z_fg = np.clip(gaussian_filter(z_fg, sigma=0.55), 5.6, 14.0)
    # Recessed blind sea-trench floor when `embercore_mode=False`: subtle current ripples (`z = 5.3..6.0 mm`)
    z_blind_sea = 5.45 + 0.35 * np.sin(0.28 * ug + 0.20 * vg)

    m_shell, m_guard = v5f.compile_dual_mode_volumetric_shell(
        carrier, us, vs, hull_sdf, pat_sdf, z_fg, ped_mask,
        embercore_mode=embercore_mode, blind_floor_z_uv=z_blind_sea, recess_bevel_mm=1.6, edge_round_k=0.68,
    )

    m_khead, m_keyes = r3.sculpt_r3_kraken_spearhead_mantle(carrier, u_c=-10.0, v_c=192.0, scale=1.12, z_offset=5.2)

    tentacle_specs = [
        ([(-8.0,  174.0, 8.2), (16.0,  134.0, 14.8), (46.0,  78.0, 13.0), (22.0, 13.0, 9.8)],  8.6, 0.50, 17, +44.0),
        ([(-15.0, 173.0, 8.2), (-5.0,  114.0, 14.0), (-38.0, 62.0, 12.4), (-15.0, 13.0, 9.4)], 8.0, 0.48, 16, -44.0),
        ([(-23.0, 180.0, 7.8), (-69.0, 136.0, 12.2), (-65.0, 68.0, 11.2), (-46.0, 17.0, 8.8)], 7.5, 0.48, 15, -43.0),
        ([(3.0,   178.0, 7.8), (54.0,  158.0, 12.4), (67.0,  96.0, 11.4), (52.0,  26.0, 8.8)], 7.3, 0.48, 15, +43.0),
        ([(1.0,   186.0, 8.0), (30.0,  229.0, 12.0), (54.0,  204.0, 10.4), (38.0, 170.0, 7.5)], 6.5, 0.46, 12, +45.0),
        ([(-25.0, 196.0, 8.0), (-48.0, 233.0, 11.6), (-24.0, 252.0, 10.2), (-3.0, 239.0, 6.8)], 6.0, 0.46, 11, -45.0),
        ([(-11.0, 170.0, 7.6), (-26.0, 124.0, 10.4), (6.0,   74.0, 10.2),  (-4.0, 24.0, 7.8)],  5.0, 0.44, 11, +42.0),
        ([(-4.0,  171.0, 7.6), (28.0,  112.0, 10.2), (-12.0, 48.0, 9.8),   (10.0, 16.0, 7.4)],  4.8, 0.44, 10, -42.0),
        ([(6.0,   176.0, 7.4), (36.0,  140.0, 10.0), (18.0,  88.0, 9.4),   (38.0, 42.0, 7.4)],  4.5, 0.44,  9, +42.0),
    ]
    pre_parts: list[mf.Manifold] = [m_shell]
    post_parts: list[mf.Manifold] = [m_khead]
    for cpts, r0, r1_tip, n_cups, cup_ang in tentacle_specs:
        uvz = r1._sample_bezier_3d(*cpts, n=80)
        xyz = v4f.carrier_uvz_to_xyz(carrier, uvz)
        s = np.linspace(0.0, 1.0, len(xyz))
        rads = r1_tip + (r0 - r1_tip) * ((1.0 - s) ** 0.84) * (1.0 + 0.08 * np.sin(5.0 * math.pi * s))
        m_t, T, N1, N2 = v4f.sweep_3d_organic_frenet_tube(xyz, rads, n_ring=24, profile="round", flatten_normal_ratio=0.92)
        m_c = r3.build_r3_fleshy_collared_suction_cups(xyz, rads, T, N1, N2, start_frac=0.11, end_frac=0.86, n_cups=n_cups, outward_angle_deg=cup_ang)
        pre_parts.append(m_t)
        if not m_c.is_empty():
            post_parts.append(m_c)

    for ub, vb, rb_b, hb_b in [
        (-40.0, 116.0, 4.6, 5.2), (-32.0, 112.0, 3.4, 4.0), (-45.0, 110.0, 3.1, 3.6),
        ( 36.0, 136.0, 4.8, 5.4), ( 44.0, 131.0, 3.5, 4.1), ( 28.0, 132.0, 3.2, 3.8),
        (-32.0,  58.0, 4.4, 5.0), (-24.0,  54.0, 3.2, 3.8), (-38.0,  52.0, 3.0, 3.5),
        ( 34.0,  70.0, 4.5, 5.0), ( 41.0,  65.0, 3.4, 3.9), ( 26.0,  66.0, 3.0, 3.5),
        ( 18.0, 198.0, 4.2, 4.8), ( 25.0, 192.0, 3.2, 3.8), (-46.0, 168.0, 4.0, 4.5),
        (-52.0, 161.0, 3.1, 3.6), ( -2.0,  16.0, 3.8, 4.2), (  6.0,  15.0, 3.0, 3.5),
    ]:
        post_parts.append(r3.build_r3_volcano_barnacle(carrier, ub, vb, r_base=rb_b, height_mm=hb_b, z_embed=6.2))

    return cp.batch_add(pre_parts), cp.batch_add(post_parts), m_keyes, m_guard


# ==============================================================================
# 2. V5_02 R1: DRUID LIVING BARK — SOLID HEARTWOOD, TOADSTOOLS & OAK VEINS (`embercore_mode`)
# ==============================================================================
def build_v5_02_r1_druid_livingbark(carrier: rg.StakeAnvilVambraceCarrier, embercore_mode: bool = False):
    us, vs, ug, vg, du, dv = r1._make_uv_grid()

    bough_l = 250.0 * np.exp(-0.5 * ((ug + 20.0) / 36.0) ** 2)
    bough_r = 236.0 * np.exp(-0.5 * ((ug - 26.0) / 34.0) ** 2)
    top_bark_v = np.maximum(196.0, np.maximum(bough_l, bough_r))
    knot_bulge = (
        7.5 * np.exp(-0.5 * ((vg - 166.0) / 26.0) ** 2) * np.where(ug > 0, 1.0, 0.25)
        + 6.4 * np.exp(-0.5 * ((vg - 96.0) / 24.0) ** 2) * np.where(ug < 0, 1.0, 0.25)
    )
    vis_u = 62.2 + knot_bulge + 2.8 * np.sin(0.14 * vg + 0.5) - 3.2 * np.exp(-0.5 * ((vg - 58.0) / 25.0) ** 2)
    t_bough = np.clip((vg - 170.0) / np.maximum(16.0, top_bark_v - 170.0), 0.0, 1.2)
    vis_u = vis_u * np.where(vg > 170.0, np.maximum(0.0, 1.0 - t_bough ** 2.3) ** 0.84, 1.0)
    vis_u = np.where(vg > top_bark_v, 0.0, vis_u)

    full_mask, ped_mask = v4f.build_base_rear_strap_flange_mask(ug, vg, vis_u, cuff_arch_dip=5.0)
    hull_sdf = v4f.mask_to_2d_sdf_mm(full_mask, du, dv, smooth_px=0.9)

    uw = ug + 12.5 * np.sin(vg * 0.031 + 0.4) + 5.5 * np.cos(vg * 0.058)
    braid_1 = np.abs(np.sin(0.092 * (uw + 0.34 * vg)))
    braid_2 = np.abs(np.sin(0.088 * (ug - 0.38 * vg + 8.0 * np.cos(0.03 * vg))))
    bark_web = (braid_1 < 0.64) | (braid_2 < 0.58) | (hull_sdf < 9.5) | (vg < 21.0)

    burl_eyes = [(-15.0, 154.0, 8.5, 14.0), (14.0, 108.0, 8.2, 13.0), (-9.0, 56.0, 7.5, 11.5)]
    for uk, vk, rxk, ryk in burl_eyes:
        kd = np.hypot((ug - uk) / rxk, (vg - vk) / ryk)
        bark_web &= (kd >= 1.0)
        bark_web |= (kd >= 1.0) & (kd <= 1.44)

    pat_sdf = v4f.mask_to_2d_sdf_mm(full_mask & bark_web, du, dv, smooth_px=0.82)

    ridge_1 = 1.0 - np.abs(np.sin(0.32 * uw - 0.025 * vg)) ** 0.72
    ridge_2 = 1.0 - np.abs(np.sin(0.61 * uw + 0.036 * vg + 1.1 * np.sin(0.08 * vg))) ** 0.75
    plate_step = 0.58 * (1.0 - ridge_1) + 0.42 * (1.0 - ridge_2)
    burl_swell = np.zeros_like(ug)
    for uk, vk, rxk, ryk in burl_eyes:
        kd = np.hypot((ug - uk) / rxk, (vg - vk) / ryk)
        burl_swell += 3.8 * np.exp(-(((kd - 1.20) / 0.22) ** 2))

    z_fg = np.clip(7.6 + 4.2 * plate_step + burl_swell, 5.8, 15.8)
    z_heartwood = 5.45 + 0.55 * (np.abs(np.sin(0.42 * uw)) ** 0.8)

    m_shell, m_guard = v5f.compile_dual_mode_volumetric_shell(
        carrier, us, vs, hull_sdf, pat_sdf, z_fg, ped_mask,
        embercore_mode=embercore_mode, blind_floor_z_uv=z_heartwood, recess_bevel_mm=1.5, edge_round_k=0.62,
    )

    post_parts: list[mf.Manifold] = []
    for wpts, r0, r1_t in [
        ([(-18.0, 244.0, 6.8), (-38.0, 184.0, 11.8), ( -4.0, 128.0, 12.2), (-30.0, 64.0, 11.6), (-44.0, 9.0, 8.6)], 6.6, 1.8),
        ([( 24.0, 230.0, 6.8), (  6.0, 182.0, 11.6), ( 34.0, 132.0, 12.0), (  8.0, 74.0, 11.4), ( 38.0, 9.0, 8.4)], 6.3, 1.8),
        ([( 42.0, 188.0, 8.2), ( 20.0, 154.0, 11.2), (-24.0, 114.0, 11.2), ( -6.0, 34.0, 10.0), (-18.0, 9.0, 7.8)], 4.8, 1.4),
        ([(-42.0, 168.0, 8.0), (-18.0, 136.0, 10.8), ( 26.0,  86.0, 10.9), ( 16.0, 32.0,  9.8), ( 14.0, 9.0, 7.8)], 4.6, 1.4),
        ([(-48.0, 108.0, 7.8), (-26.0,  92.0, 10.4), (  6.0,  52.0, 10.2), ( 48.0, 24.0,  7.6)], 3.8, 1.0),
    ]:
        uvz = r3.sample_c2_spline_3d(wpts, n=68)
        xyz = v4f.carrier_uvz_to_xyz(carrier, uvz)
        s = np.linspace(0.0, 1.0, 68)
        mr, *_ = v4f.sweep_3d_organic_frenet_tube(xyz, r1_t + (r0 - r1_t) * ((1.0 - s) ** 0.78), n_ring=22, profile="gnarled_bark", twist_turns=1.4)
        post_parts.append(mr)

    for uc, vc, wm, pm, rm, dm, ng, td, ze, stipe in [
        ( 18.0, 202.0, 40.0, 22.5, 11.5, 27.5, 26,  -5.0, 6.8, True),
        ( 38.0, 184.0, 34.0, 20.0,  9.8, 24.5, 24, -10.0, 6.2, True),
        (  4.0, 214.0, 24.0, 14.5,  7.5, 18.0, 18,   6.0, 6.6, False),
        ( 48.0, 166.0, 22.0, 13.5,  6.8, 17.0, 18, -14.0, 5.8, False),
        (-38.0, 112.0, 38.0, 21.5, 10.6, 26.5, 26,   8.0, 6.4, True),
        (-48.0,  94.0, 29.0, 17.0,  8.5, 21.0, 22,  13.0, 5.8, False),
        (-24.0, 122.0, 22.0, 13.5,  6.8, 16.8, 18,  -4.0, 6.4, False),
        ( 34.0,  66.0, 30.0, 17.5,  8.6, 21.5, 22,  -8.0, 6.0, True),
        ( 44.0,  54.0, 21.0, 12.8,  6.4, 16.0, 16, -12.0, 5.6, False),
    ]:
        post_parts.append(r3.build_r3_stalked_gilled_mushroom(carrier, uc, vc, width_mm=wm, proj_mm=pm, rise_mm=rm, drop_mm=dm, n_gills=ng, tilt_deg=td, z_embed=ze, with_curved_stipe=stipe))

    for ul, vl, hw_l, len_l, rot_l, cant_l in [
        (-20.0, 218.0, 11.2, 31.0,  12.0, 21.0),
        (-35.0, 206.0, 10.2, 28.0,  30.0, 25.0),
        ( -8.0, 214.0,  9.5, 26.0, -14.0, 18.0),
        (-28.0, 190.0,  9.2, 25.0,  22.0, 22.0),
        (-42.0, 182.0,  8.4, 22.5,  38.0, 24.0),
        ( 26.0, 212.0,  9.0, 24.0, -24.0, 20.0),
    ]:
        post_parts.append(r3.build_r3_lobed_veined_oak_leaf(carrier, ul, vl, half_w=hw_l, length_mm=len_l, rot_deg=rot_l, outward_cant_deg=cant_l, z_embed=6.8))

    return m_shell, cp.batch_add(post_parts), None, m_guard


# ==============================================================================
# 3. V5_03 R1: NECRO OSSUARY — SOLID FORGED IRON & BONE GREAVE (`embercore_mode`)
# ==============================================================================
def build_v5_03_r1_necro_ossuary(carrier: rg.StakeAnvilVambraceCarrier, embercore_mode: bool = False):
    us, vs, ug, vg, du, dv = r1._make_uv_grid()
    nu, nv = ug.shape

    bone_jag_top = 229.0 + 12.5 * (np.abs(np.cos(ug * 0.13)) ** 0.68) - 0.09 * (ug ** 2) / 14.0
    wrist_jag_bot = -1.0 + 5.4 * (np.abs(np.sin(ug * 0.22)) ** 1.4) * org.smoothstep_np(14.0, 56.0, np.abs(ug))
    shoulder_flare = 7.8 * np.exp(-0.5 * ((vg - 178.0) / 30.0) ** 2)
    waist = -4.8 * np.exp(-0.5 * ((vg - 68.0) / 26.0) ** 2)
    vis_u = 61.8 + shoulder_flare + waist + 2.6 * np.abs(np.sin((vg - 24.0) * (math.pi / 24.0)))
    vis_u = np.where((vg > bone_jag_top) | (vg < wrist_jag_bot), 0.0, vis_u)

    full_mask, ped_mask = v4f.build_base_rear_strap_flange_mask(ug, vg, vis_u, cuff_arch_dip=4.8)
    hull_sdf = v4f.mask_to_2d_sdf_mm(full_mask, du, dv, smooth_px=0.8)

    circ_eq = float(us[-1] - us[0])
    edge_dist, _, _, cell_id, _ = org.lloyd_relaxed_voronoi_venation(
        n_cells=96, lloyd_iters=4, nth=nu, nz=nv, circ_mm=circ_eq,
        z_bot=16.0, z_top=228.0, height_mm=float(vs[-1] - vs[0]), seed=4333, z_stretch=1.38,
    )
    a1 = 0.16 * (ug + 3.6 * np.sin(vg * 0.045))
    b1 = 0.15 * (vg + 3.8 * np.cos(ug * 0.085))
    g_web = np.cos(a1) * np.cos(b1) + 0.50 * np.cos(0.5 * a1 + 0.866 * b1) * np.cos(0.866 * a1 - 0.5 * b1)
    trab_mask = np.abs(g_web) < 0.42
    skull_pad = np.hypot(ug / 28.0, (vg - 194.0) / 35.0) <= 1.0
    cort_flanks = (np.abs(ug) > 35.0) & (edge_dist > 1.35)
    bone_solid = full_mask & (trab_mask | cort_flanks | (hull_sdf < 7.5) | (vg < 18.5) | skull_pad)
    pat_sdf = v4f.mask_to_2d_sdf_mm(bone_solid, du, dv, smooth_px=0.90) + 0.18

    rng = np.random.default_rng(4339)
    plate_step = rng.uniform(-1.0, 1.4, size=120)[cell_id % 120]
    w_flank = org.smoothstep_np(31.0, 41.0, np.abs(ug))
    crack_dip = 1.85 * np.exp(-((edge_dist / 1.05) ** 2)) * w_flank
    z_trab = 6.6 + np.clip(pat_sdf * 0.45, 0.0, 1.8)
    z_cort = 9.4 + plate_step * w_flank - crack_dip
    z_fg = np.clip(z_trab * (1.0 - w_flank) + z_cort * w_flank, 5.6, 13.0)
    z_marrow_floor = 5.35 + 0.30 * np.cos(0.25 * ug) * np.sin(0.25 * vg)

    m_shell, m_guard = v5f.compile_dual_mode_volumetric_shell(
        carrier, us, vs, hull_sdf, pat_sdf, z_fg, ped_mask,
        embercore_mode=embercore_mode, blind_floor_z_uv=z_marrow_floor, recess_bevel_mm=1.4, edge_round_k=0.64,
    )

    m_skull, m_skull_eyes = r3.sculpt_r3_planar_necro_skull(carrier, u_c=0.0, v_c=194.0, scale=1.12, z_offset=5.4)
    post_parts: list[mf.Manifold] = [m_skull]

    # True 3D Cartesian C-Spiral Ram Horns (adjusted for sleek standalone carrier Y-profile!)
    n_h = 96
    th_h = np.linspace(0.0, 1.44 * math.pi, n_h)
    sh = np.linspace(0.0, 1.0, n_h)
    p_tem, *_ = carrier.eval_frame(np.array([15.0]), np.array([204.0]))
    y_tem = float(p_tem[0, 1]) - 6.0
    for sgn in (-1.0, +1.0):
        hx = sgn * (14.5 + 46.0 * np.sin(0.68 * th_h) + 10.5 * sh)
        hz = 205.5 + 29.0 * np.sin(th_h + 0.22) * np.exp(-0.34 * sh) - 23.0 * (sh ** 1.58)
        hy = y_tem - 26.0 * np.sin(0.80 * th_h) - 6.0 * sh
        h_xyz = np.column_stack([hx, hy, hz])
        h_rad = (0.46 + 10.8 * ((1.0 - sh) ** 1.10)) * (1.0 + 0.20 * np.exp(-((sh / 0.14) ** 2)))
        mh, *_ = v4f.sweep_3d_organic_frenet_tube(h_xyz, h_rad, n_ring=26, profile="ram_horn", annulation_amp=0.17, annulation_freq=1.60)
        post_parts.append(mh)

    for kv, vv_c in enumerate(np.linspace(26.0, 150.0, 7)):
        sc_v = 0.80 + 0.26 * (kv / 6.0)
        v_pts = np.array([[0.0, vv_c - 9.5 * sc_v, 8.6], [0.0, vv_c - 2.0 * sc_v, 15.0], [0.0, vv_c + 4.8 * sc_v, 18.6 * sc_v + 4.2], [0.0, vv_c + 10.0 * sc_v, 10.2]])
        mv, *_ = v4f.sweep_3d_organic_frenet_tube(v4f.carrier_uvz_to_xyz(carrier, v_pts), np.array([5.2, 6.0, 2.5, 0.80]) * sc_v, n_ring=18, profile="weathered_bone_rib")
        post_parts.append(mv)

    for idx_r, (v_lat, v_st, z_arch) in enumerate([(54.0, 30.0, 14.0), (78.0, 52.0, 15.2), (102.0, 76.0, 16.2), (126.0, 100.0, 17.0), (150.0, 124.0, 17.2), (170.0, 146.0, 16.2)]):
        rb0 = 3.8 + 0.28 * idx_r
        for sgn in (-1.0, +1.0):
            u_lat = sgn * (47.0 + 1.8 * idx_r)
            rib_uvz = r1._sample_bezier_3d((u_lat, v_lat, 5.8), (u_lat * 0.80, v_lat - 6.5, z_arch), (sgn * 17.0, v_st + 3.5, z_arch + 1.3), (0.0, v_st, 13.0), n=52)
            sr = np.linspace(0.0, 1.0, 52)
            mrb, *_ = v4f.sweep_3d_organic_frenet_tube(v4f.carrier_uvz_to_xyz(carrier, rib_uvz), rb0 * (0.72 + 0.42 * np.sin(math.pi * (sr ** 0.82))), n_ring=22, profile="weathered_bone_rib")
            post_parts.append(mrb)

    for u_sp, h_sp in [(-44.0, 19.0), (-24.0, 16.0), (-8.0, 14.0), (8.0, 14.0), (24.0, 16.0), (44.0, 19.0)]:
        sp_uvz = np.array([[u_sp, 5.5, 6.4], [u_sp * 1.04, 14.0, 10.4], [u_sp * 1.06, 5.5 + h_sp, 12.2]])
        msp, *_ = v4f.sweep_3d_organic_frenet_tube(v4f.carrier_uvz_to_xyz(carrier, sp_uvz), np.array([3.9, 2.7, 0.44]), n_ring=16, profile="ram_horn")
        post_parts.append(msp)

    return m_shell, cp.batch_add(post_parts), m_skull_eyes, m_guard


# ==============================================================================
# 4. V5_04 R1: STRIKING KING-COBRA — SOLID RIBBED/SCALED HOOD & SERPENT (`embercore_mode`)
# ==============================================================================
def build_v5_dual_mode_cobra_hood_and_head(
    carrier: rg.StakeAnvilVambraceCarrier,
    embercore_mode: bool = False,
) -> tuple[mf.Manifold, mf.Manifold, mf.Manifold]:
    """
    Master Switch Cobra Hood:
      - `embercore_mode=True`: Pierces 4 pairs of `56-deg` bioluminescent venom-slit fenestrations!
      - `embercore_mode=False`: **100% SOLID RIBBED & SCALED KING-COBRA HOOD!** Inter-rib valleys are
        taut, doubly-curved solid cobra hood skin embossed with fine imbricated diamond hood scales!
    """
    smin = org.smin
    p_neck, *_ = carrier.eval_frame(np.array([0.0]), np.array([180.0]))
    y_front_ref = float(p_neck[0, 1]) - 9.5

    def hood_v5_sdf(x: float, y: float, z: float) -> float:
        ax = abs(x)
        if ax > 72.0 or y < y_front_ref - 18.0 or y > y_front_ref + 38.0 or z < 98.0 or z > 240.0:
            return -10.0
        if z <= 186.0:
            s_up = max(0.0, (z - 100.0) / 86.0)
            w_hood = 24.0 + 44.5 * (math.sin(0.5 * math.pi * s_up) ** 0.90)
        else:
            s_top = min(1.12, (z - 186.0) / 51.0)
            w_hood = 68.5 * (max(0.0, 1.0 - s_top ** 1.82) ** 0.64)
        w_hood += 1.6 * math.sin(0.14 * (z - 110.0)) * min(1.0, max(0.0, (ax - 35.0) / 20.0))
        if ax > w_hood + 2.5:
            return w_hood - ax

        u_w = ax / max(8.0, w_hood)
        z_arch = math.sin(math.pi * min(1.0, max(0.0, (z - 100.0) / 136.0)))
        y_mid = y_front_ref + 21.0 * (u_w ** 1.55) - 5.5 * math.sin(math.pi * min(1.0, u_w)) * z_arch - 3.0 * max(0.0, (z - 156.0) / 80.0)

        rib_coord = (z - 118.0) - 0.58 * ax
        rib_phase = (rib_coord % 20.0) - 10.0
        rib_ridge = 2.60 * math.exp(-((rib_phase / 2.6) ** 2)) * min(1.0, max(0.0, (ax - 13.0) / 10.0))

        sc_1 = abs(math.sin(0.38 * (ax + 0.85 * z)))
        sc_2 = abs(math.sin(0.38 * (ax - 0.85 * z)))
        hood_scales = 1.35 * ((sc_1 * sc_2) ** 0.55) * min(1.0, max(0.0, (ax - 10.0) / 8.0))
        rolled_armor_rim = 2.45 * math.exp(-(((1.0 - u_w) * w_hood) / 3.0) ** 2)

        thk = 4.2 + rib_ridge + hood_scales + rolled_armor_rim
        d_y = (0.5 * thk) - abs(y - (y_mid - 0.44 * (rib_ridge + hood_scales + rolled_armor_rim)))
        d_z = min(z - (100.0 + 0.36 * ax), 237.0 - z)
        d_shell = smin(min(w_hood - ax, d_z), d_y, 0.80)

        if embercore_mode:
            for k_sl in (0, 1, 2, 3):
                rc_center = 10.0 + 20.0 * k_sl
                d_val = abs(rib_coord - rc_center) - 2.45
                d_ax_win = max(20.5 - ax, ax - (w_hood - 9.0))
                d_z_win = max(126.0 - z, z - 220.0)
                d_shell = smin(d_shell, max(d_val, d_ax_win, d_z_win), 0.55)
        return d_shell

    m_hood_raw = mf.Manifold.level_set(hood_v5_sdf, [-71.5, y_front_ref - 16.0, 99.0, 71.5, y_front_ref + 35.0, 239.0], 0.60)
    m_hood = org.taubin_fair_and_limit_tris(m_hood_raw, taubin_steps=1, max_tris=105000)

    # Reuse R3's 1.30x fierce Viper head + forked tongue; in solid mode `m_head_cut` becomes blind shadow sockets!
    _, m_head, m_head_cut = r3.build_r3_pierced_scaled_cobra_hood_and_head(carrier)
    return m_hood, m_head, m_head_cut


def build_v5_04_r1_striking_cobra(carrier: rg.StakeAnvilVambraceCarrier, embercore_mode: bool = False):
    us, vs, ug, vg, du, dv = r1._make_uv_grid()
    nu, nv = ug.shape
    abs_u = np.abs(ug)

    waist = -5.8 * np.exp(-0.5 * ((vg - 66.0) / 28.0) ** 2)
    upper_fl = 5.2 * np.exp(-0.5 * ((vg - 170.0) / 34.0) ** 2)
    s_cr = np.clip((vg - 182.0) / 56.0, 0.0, 1.2)
    vis_u = (59.2 + waist + upper_fl) * np.where(vg > 182.0, np.maximum(0.0, 1.0 - s_cr ** 2.0) ** 1.15, 1.0)
    vis_u = np.where(vg > 238.0, 0.0, vis_u)

    full_mask, ped_mask = v4f.build_base_rear_strap_flange_mask(ug, vg, vis_u, cuff_arch_dip=4.4)
    hull_sdf = v4f.mask_to_2d_sdf_mm(full_mask, du, dv, smooth_px=0.9)

    sdf_pat = np.full((nu, nv), 8.5, dtype=np.float64)
    z_fg = np.full((nu, nv), 6.6, dtype=np.float64)
    for zc in (28.0, 52.0, 76.0, 100.0, 124.0, 148.0, 172.0):
        v_chev = zc + 0.36 * abs_u
        dv_s = vg - v_chev
        slit_lat = np.minimum(abs_u - 11.0, (vis_u - 7.2) - abs_u)
        slit_h = 3.2 * org.smoothstep_np(0.0, 7.0, slit_lat)
        d_slit = org.smin_np(slit_h - np.abs(dv_s + 2.8), slit_lat, 0.8)
        sdf_pat = org.smin_np(sdf_pat, -d_slit, 0.5)
        vs_n = dv_s / 24.0
        shingle = org.smoothstep_np(0.0, 0.20, vs_n) * (1.0 - 0.68 * org.smoothstep_np(0.20, 1.04, vs_n))
        sc_g = (np.abs(np.sin(0.38 * (ug + vg))) * np.abs(np.sin(0.38 * (ug - vg)))) ** 0.6
        z_fg = org.smax_np(z_fg, 6.8 + 4.4 * shingle + 1.2 * sc_g, 0.32)

    sdf_pat = org.smax_np(sdf_pat, np.maximum(6.8 - hull_sdf, 18.0 - vg), 1.5)
    z_fg = np.clip(z_fg, 5.8, 12.8)
    z_scale_under = 5.35 + 0.45 * ((np.abs(np.sin(0.45 * (ug + vg))) * np.abs(np.sin(0.45 * (ug - vg)))) ** 0.6)

    m_shell, m_guard = v5f.compile_dual_mode_volumetric_shell(
        carrier, us, vs, hull_sdf, sdf_pat, z_fg, ped_mask,
        embercore_mode=embercore_mode, blind_floor_z_uv=z_scale_under, recess_bevel_mm=1.3, edge_round_k=0.58,
    )

    m_hood_3d, m_viper_head, m_viper_cut = build_v5_dual_mode_cobra_hood_and_head(carrier, embercore_mode=embercore_mode)

    ts = np.linspace(0.0, 1.0, 180)
    v_coil = 195.0 * ((1.0 - ts) ** 1.03) + 11.0
    neck_ramp = org.smoothstep_np(0.05, 0.22, ts)
    u_coil = 41.0 * np.sin(3.15 * math.pi * (ts - 0.06)) * neck_ramp * (1.0 - 0.25 * (ts ** 2))
    z_coil = 16.2 * np.exp(-((ts / 0.16) ** 2)) + (13.8 - 3.4 * ts) * (1.0 - np.exp(-((ts / 0.16) ** 2)))
    coil_xyz = v4f.carrier_uvz_to_xyz(carrier, np.column_stack([u_coil, v_coil, z_coil]))
    coil_rads = 0.46 + 10.6 * ((1.0 - ts) ** 0.76)
    m_serpent = v4f.sweep_3d_imbricated_scaled_serpent(
        coil_xyz, coil_rads, n_ring=42, scale_rows_along_s=54, scale_cols_around=14, scale_depth_mm=1.85,
    )

    m_post = m_hood_3d + m_viper_head + m_serpent
    return m_shell, m_post, m_viper_cut, m_guard


# ==============================================================================
# 5. V5_05 R1: CRYSTAL SHAMAN — SOLID BASALT STRATA & 25 QUARTZ SPIRES (`embercore_mode`)
# ==============================================================================
def build_v5_05_r1_crystal_shaman(carrier: rg.StakeAnvilVambraceCarrier, embercore_mode: bool = False):
    us, vs, ug, vg, du, dv = r1._make_uv_grid()
    nu, nv = ug.shape

    w_asym = org.smoothstep_np(-14.0, 14.0, ug)
    top_r = 242.0 - 0.32 * np.abs(ug - 14.0)
    top_l = 234.0 - 0.36 * np.abs(ug + 16.0)
    top_rock = top_l * (1.0 - w_asym) + top_r * w_asym + 2.8 * np.cos(0.18 * ug - 0.4)
    rock_steps = 4.5 * np.sin(0.085 * vg + 0.5 * np.cos(0.07 * ug)) + 2.4 * np.cos(0.18 * vg)
    vis_u = 62.4 + rock_steps - 3.4 * np.exp(-0.5 * ((vg - 66.0) / 26.0) ** 2)
    vis_u = np.where(vg > top_rock, 0.0, vis_u)

    full_mask, ped_mask = v4f.build_base_rear_strap_flange_mask(ug, vg, vis_u, cuff_arch_dip=4.2)
    hull_sdf = v4f.mask_to_2d_sdf_mm(full_mask, du, dv, smooth_px=0.65)

    circ_eq = float(us[-1] - us[0])
    edge_dist, _, _, cell_id, _ = org.lloyd_relaxed_voronoi_venation(
        n_cells=68, lloyd_iters=4, nth=nu, nz=nv, circ_mm=circ_eq,
        z_bot=14.0, z_top=236.0, height_mm=float(vs[-1] - vs[0]), seed=4533, z_stretch=1.42,
    )
    bridge_wave = np.sin(0.15 * ug + 0.12 * vg) > 0.18
    slab_solid = (edge_dist >= 2.05) | bridge_wave | (hull_sdf < 7.8) | (vg < 19.5)
    skull_seat = np.hypot(ug / 29.0, (vg - 150.0) / 39.0) <= 1.0
    geode_nodes = [(34.0, 202.0, 17.0, 19.0), (-34.0, 198.0, 16.5, 18.5), (3.0, 224.0, 15.0, 14.0), (-44.0, 106.0, 16.0, 18.0), (43.0, 88.0, 15.5, 17.5), (0.0, 56.0, 14.5, 15.0)]
    geode_pad = np.zeros_like(slab_solid)
    for ug_n, vg_n, rx_n, ry_n in geode_nodes:
        geode_pad |= (np.hypot((ug - ug_n) / rx_n, (vg - vg_n) / ry_n) <= 1.0)

    pat_sdf = v4f.mask_to_2d_sdf_mm(full_mask & (slab_solid | skull_seat | geode_pad), du, dv, smooth_px=0.68)

    rng = np.random.default_rng(4539)
    tier_base = rng.choice([7.8, 10.6, 13.0, 15.2], size=120, p=[0.20, 0.35, 0.30, 0.15])
    cell_tx = rng.uniform(-0.18, 0.18, size=120)
    rock_facet = tier_base[cell_id % 120] + cell_tx[cell_id % 120] * ((ug % 20.0) - 10.0)
    fissure = 2.4 * np.exp(-((edge_dist / 1.15) ** 2))
    z_fg = np.clip(rock_facet - fissure, 6.2, 15.6)
    z_obsidian_canyon = 5.45 + 0.45 * np.abs(np.sin(0.32 * ug - 0.24 * vg))

    m_shell, m_guard = v5f.compile_dual_mode_volumetric_shell(
        carrier, us, vs, hull_sdf, pat_sdf, z_fg, ped_mask,
        embercore_mode=embercore_mode, blind_floor_z_uv=z_obsidian_canyon, recess_bevel_mm=1.35, edge_round_k=0.45,
    )

    pre_parts: list[mf.Manifold] = [m_shell]
    for v_r0, v_r1 in [(24.0, 76.0), (74.0, 24.0), (92.0, 122.0), (184.0, 218.0)]:
        us_r = np.linspace(-59.0, 59.0, 56)
        sr = (us_r + 59.0) / 118.0
        vs_r = v_r0 + (v_r1 - v_r0) * sr + 3.5 * np.sin(math.pi * sr)
        r_xyz = v4f.carrier_uvz_to_xyz(carrier, np.column_stack([us_r, vs_r, np.full(56, 12.6)]))
        mrp, *_ = v4f.sweep_3d_organic_frenet_tube(r_xyz, np.full(56, 2.95), n_ring=18, profile="twisted_rope", twist_turns=11.0)
        pre_parts.append(mrp)

    m_beast, m_eyes = r3.sculpt_r3_planar_dire_beast_skull(carrier, u_c=0.0, v_c=150.0, scale=1.25, z_offset=7.8)
    post_parts: list[mf.Manifold] = [m_beast]

    for sgn in (-1.0, +1.0):
        tusk_uvz = r1._sample_bezier_3d((sgn * 17.5, 162.0, 16.0), (sgn * 42.0, 176.0, 21.5), (sgn * 56.0, 204.0, 22.0), (sgn * 38.0, 234.0, 18.0), n=56)
        sh_t = np.linspace(0.0, 1.0, 56)
        trads = (0.52 + 8.0 * ((1.0 - sh_t) ** 1.05)) * (1.0 + 0.22 * np.exp(-((sh_t / 0.14) ** 2)))
        mt, *_ = v4f.sweep_3d_organic_frenet_tube(v4f.carrier_uvz_to_xyz(carrier, tusk_uvz), trads, n_ring=22, profile="ram_horn", annulation_amp=0.15, annulation_freq=1.45)
        post_parts.append(mt)

    for idx_g, (ug_n, vg_n, rx_n, ry_n) in enumerate(geode_nodes):
        post_parts.append(r3.build_r3_geode_rock_collar(carrier, ug_n, vg_n, rx_mm=rx_n, ry_mm=ry_n, height_mm=9.4, z_embed=5.8, seed=500 + idx_g))

    for uc, vc, rc, lc, tu, tv, rz in [
        (  3.5, 224.0, 7.8, 28.0,   6.0, 30.0, 18.0), ( -5.5, 222.0, 6.0, 22.5, -14.0, 26.0, 44.0),
        ( 12.0, 221.0, 5.4, 20.0,  20.0, 24.0, 62.0), (  1.0, 217.0, 4.6, 17.5,  -4.0, 16.0,  8.0),
        ( 34.0, 204.0, 9.5, 35.0,  30.0, 26.0, 14.0), ( 43.0, 196.0, 7.6, 28.5,  44.0, 18.0, 38.0),
        ( 25.0, 212.0, 6.8, 26.0,  16.0, 32.0, 54.0), ( 46.0, 186.0, 5.8, 22.0,  48.0, 10.0,  8.0),
        ( 31.0, 193.0, 5.2, 19.5,  22.0, 15.0, 68.0), (-34.0, 200.0, 8.8, 33.0, -30.0, 26.0, 22.0),
        (-43.0, 190.0, 7.2, 27.0, -44.0, 18.0, 46.0), (-24.0, 210.0, 6.4, 24.5, -16.0, 32.0, 10.0),
        (-46.0, 180.0, 5.5, 20.5, -46.0, 10.0, 62.0), (-30.0, 189.0, 4.9, 18.5, -20.0, 15.0, 35.0),
        (-45.0, 106.0, 8.6, 31.5, -46.0, 20.0, 18.0), (-37.0,  95.0, 6.6, 24.5, -34.0, 14.0, 44.0),
        (-49.0, 118.0, 6.0, 22.5, -50.0, 26.0, 66.0), (-34.0, 113.0, 4.9, 18.5, -24.0, 22.0, 12.0),
        ( 44.0,  88.0, 8.2, 30.0,  44.0, 20.0, 26.0), ( 35.0,  77.0, 6.4, 23.5,  32.0, 14.0, 52.0),
        ( 48.0, 100.0, 5.7, 21.0,  48.0, 26.0, 14.0), ( 33.0,  95.0, 4.8, 18.0,  22.0, 20.0, 70.0),
        (  0.0,  55.0, 7.4, 26.5,   0.0, -18.0, 30.0), ( -9.0,  59.0, 5.4, 19.5, -18.0, -12.0, 12.0),
        (  9.0,  59.0, 5.4, 19.5,  18.0, -12.0, 48.0),
    ]:
        post_parts.append(v4f.build_3d_quartz_crystal_spire(carrier, uc, vc, radius_mm=rc, length_mm=lc, tilt_u_deg=tu, tilt_v_deg=tv, rot_z_deg=rz, z_embed=6.4))

    return cp.batch_add(pre_parts), cp.batch_add(post_parts), m_eyes, m_guard


# ==============================================================================
# 6. V5_06 R1: WINGED SCARAB — SOLID PLEATED WING-MEMBRANE & CHITIN (`embercore_mode`)
# ==============================================================================
def build_v5_06_r1_winged_scarab(carrier: rg.StakeAnvilVambraceCarrier, embercore_mode: bool = False):
    us, vs, ug, vg, du, dv = r1._make_uv_grid(u_lim=84.0)
    nu, nv = ug.shape
    abs_u = np.abs(ug)

    wing_saw = (
        13.5 * np.exp(-0.5 * ((vg - 198.0) / 15.0) ** 2)
        + 11.5 * np.exp(-0.5 * ((vg - 150.0) / 15.0) ** 2)
        + 9.5 * np.exp(-0.5 * ((vg - 104.0) / 14.0) ** 2)
    )
    waist = -5.5 * np.exp(-0.5 * ((vg - 58.0) / 24.0) ** 2)
    crown_top_v = 232.0 - 0.011 * (abs_u ** 2) + 8.5 * np.exp(-0.5 * ((abs_u - 23.0) / 11.0) ** 2)
    vis_u = 59.5 + waist + wing_saw
    s_top = np.clip((vg - 192.0) / np.maximum(12.0, crown_top_v - 192.0), 0.0, 1.2)
    vis_u = np.where(vg > 192.0, vis_u * (np.maximum(0.0, 1.0 - s_top ** 2.2) ** 0.80), vis_u)
    vis_u = np.where(vg > crown_top_v, 0.0, vis_u)

    full_mask, ped_mask = v4f.build_base_rear_strap_flange_mask(ug, vg, vis_u, cuff_arch_dip=4.6)
    hull_sdf = v4f.mask_to_2d_sdf_mm(full_mask, du, dv, smooth_px=0.8)

    circ_eq = float(us[-1] - us[0])
    edge_dist, *_ = org.lloyd_relaxed_voronoi_venation(
        n_cells=156, lloyd_iters=5, nth=nu, nz=nv, circ_mm=circ_eq,
        z_bot=16.0, z_top=228.0, height_mm=float(vs[-1] - vs[0]), seed=4633, z_stretch=2.25,
    )
    sdf_wing_veins = 1.40 - edge_dist
    for v_rad0 in (38.0, 70.0, 104.0, 140.0, 176.0):
        u_rel = np.maximum(0.0, abs_u - 18.0)
        v_arc = v_rad0 + 26.0 * np.log1p(u_rel / 24.0)
        sdf_wing_veins = org.smax_np(sdf_wing_veins, (2.4 - 0.018 * u_rel) - np.abs(vg - v_arc), 1.1)

    serr_edge = 25.5 + 3.0 * (np.abs(np.sin(vg * (math.pi / 14.0))) ** 0.7)
    in_dorsal = (abs_u <= serr_edge) & (vg >= 16.0) & (vg <= 222.0)
    sdf_chitin = v4f.mask_to_2d_sdf_mm(in_dorsal, du, dv, smooth_px=0.7)
    z_chitin = np.full((nu, nv), 7.2, dtype=np.float64)

    for zc in (30.0, 56.0, 82.0, 108.0, 134.0, 160.0):
        u_n = np.clip(abs_u / 25.5, 0.0, 1.3)
        z_lip = zc + 19.0 * (1.0 - np.sqrt(u_n * u_n + 0.008))
        dz = vg - z_lip
        slit_h = 3.2 * np.maximum(0.0, 1.0 - (abs_u / 20.0) ** 2.4)
        d_slit = org.smin_np(slit_h - np.abs(dz + 3.0), 20.0 - abs_u, 0.75)
        sdf_chitin = org.smin_np(sdf_chitin, -d_slit, 0.40)

        vs_c = dz / 26.0
        shingle = org.smoothstep_np(0.0, 0.16, vs_c) * (1.0 - 0.64 * org.smoothstep_np(0.16, 1.04, vs_c))
        keel = 2.8 * np.exp(-((abs_u / 2.0) ** 2)) * org.smoothstep_np(0.04, 0.18, vs_c)
        z_chitin = org.smax_np(z_chitin, 9.4 + 6.2 * shingle + keel, 0.25)

    wing_frame = (hull_sdf < 6.2) | (vg < 18.5)
    sdf_frame = v4f.mask_to_2d_sdf_mm(full_mask & wing_frame, du, dv, smooth_px=0.8)
    pat_all = org.smax_np(org.smax_np(sdf_wing_veins, sdf_chitin, 1.2), sdf_frame, 1.5)

    w_chit = org.smoothstep_np(-0.4, 1.4, sdf_chitin)
    w_fr = org.smoothstep_np(-0.4, 1.6, sdf_frame)
    z_wing = 6.8 + 1.8 * org.smoothstep_np(-0.3, 1.3, sdf_wing_veins)
    z_fg = np.clip(np.maximum(z_wing * (1.0 - w_chit) + z_chitin * w_chit, 9.2 * w_fr), 6.0, 17.6)
    # Taut pleated insectoid chitin wing-membrane floor (`z = 5.3..5.9 mm`) when `embercore_mode=False`!
    z_membrane = 5.35 + 0.42 * np.abs(np.sin(0.55 * (abs_u - 0.6 * vg)))

    m_shell, m_guard = v5f.compile_dual_mode_volumetric_shell(
        carrier, us, vs, hull_sdf, pat_all, z_fg, ped_mask,
        embercore_mode=embercore_mode, blind_floor_z_uv=z_membrane, recess_bevel_mm=1.15, edge_round_k=0.50,
    )

    m_sc_head, m_sc_eyes = r3.sculpt_r3_scarab_cephalothorax_and_rhino_horn(carrier, u_c=0.0, v_c=200.0, z_offset=6.8)
    post_parts: list[mf.Manifold] = [m_sc_head]
    sub_cutters: list[mf.Manifold] = [m_sc_eyes]

    for zc in (30.0, 56.0, 82.0, 108.0, 134.0, 160.0):
        us_ch = np.linspace(-22.5, 22.5, 36)
        un_c = np.abs(us_ch) / 25.5
        vs_ch = zc + 4.0 + 19.0 * (1.0 - np.sqrt(un_c * un_c + 0.008))
        zs_ch = 14.4 - 2.2 * un_c
        m_trim, *_ = v4f.sweep_3d_organic_frenet_tube(v4f.carrier_uvz_to_xyz(carrier, np.column_stack([us_ch, vs_ch, zs_ch])), np.full(36, 1.35), n_ring=12, profile="chitin_spur")
        post_parts.append(m_trim)
        for sgn_g in (-1.0, +1.0):
            vg_pts = np.linspace(zc + 7.0, zc + 21.0, 12)
            mg_cut, *_ = v4f.sweep_3d_organic_frenet_tube(v4f.carrier_uvz_to_xyz(carrier, np.column_stack([np.full(12, sgn_g * 13.5), vg_pts, np.full(12, 14.2)])), np.full(12, 1.15), n_ring=8, profile="ram_horn")
            sub_cutters.append(mg_cut)

    p_top, *_ = carrier.eval_frame(np.array([16.0]), np.array([200.0]))
    y_top_ref = float(p_top[0, 1]) - 6.0
    for sgn in (-1.0, +1.0):
        s_p = np.linspace(0.0, 1.0, 64)
        p_xyz = np.column_stack([
            sgn * (16.5 + 16.5 * np.sin(0.86 * math.pi * s_p) - 11.5 * (s_p ** 1.65)),
            y_top_ref - 18.0 * np.sin(0.75 * math.pi * s_p),
            198.0 + 55.5 * (s_p ** 0.90),
        ])
        p_rad = (0.40 + 8.6 * ((1.0 - s_p) ** 1.04)) * (1.0 + 0.22 * np.exp(-((s_p / 0.14) ** 2)))
        mp, *_ = v4f.sweep_3d_organic_frenet_tube(p_xyz, p_rad, n_ring=24, profile="chitin_spur")
        post_parts.append(mp)
        for idx_t, t_len in [(18, 9.2), (31, 8.0), (44, 6.4)]:
            b_pt = p_xyz[idx_t]
            tip_pt = b_pt + np.array([-sgn * t_len, -2.2, 2.5])
            mt, *_ = v4f.sweep_3d_organic_frenet_tube(np.linspace(b_pt, tip_pt, 12), np.linspace(3.1, 0.36, 12), n_ring=12, profile="chitin_spur")
            post_parts.append(mt)

        for vc_s, x_tip, r_sp in [(194.0, 68.0, 5.4), (146.0, 66.5, 5.0), (100.0, 63.5, 4.6)]:
            p0 = v4f.carrier_uvz_to_xyz(carrier, np.array([[sgn * 13.5, vc_s - 22.0, 8.8]]))[0]
            p1 = v4f.carrier_uvz_to_xyz(carrier, np.array([[sgn * 28.0, vc_s - 14.0, 11.8]]))[0]
            p2 = np.array([sgn * 54.0, -40.0, vc_s + 4.0])
            p3 = np.array([sgn * x_tip, -25.0, vc_s + 24.0])
            sxyz = r1._sample_bezier_3d(p0, p1, p2, p3, n=52)
            ms, *_ = v4f.sweep_3d_organic_frenet_tube(sxyz, 0.38 + (r_sp - 0.38) * ((1.0 - np.linspace(0.0, 1.0, 52)) ** 0.90), n_ring=20, profile="chitin_spur")
            post_parts.append(ms)

            v0_w = v4f.carrier_uvz_to_xyz(carrier, np.array([[sgn * 20.0, vc_s - 24.0, 7.2]]))[0]
            v1_w = v4f.carrier_uvz_to_xyz(carrier, np.array([[sgn * 40.0, vc_s - 14.0, 7.8]]))[0]
            v2_w = v4f.carrier_uvz_to_xyz(carrier, np.array([[sgn * 56.0, vc_s - 2.0, 7.4]]))[0]
            mwv, *_ = v4f.sweep_3d_organic_frenet_tube(r3.sample_c2_spline_3d([tuple(v0_w), tuple(v1_w), tuple(v2_w)], n=32), np.linspace(2.6, 0.9, 32), n_ring=14, profile="chitin_spur")
            post_parts.append(mwv)

    return m_shell, cp.batch_add(post_parts), cp.batch_add(sub_cutters), m_guard


# ==============================================================================
# 7. V5_07 R1: YGGDRASIL WORLD-TREE — SOLID RUNIC HEARTWOOD & GEM (`embercore_mode`)
# ==============================================================================
def build_v5_07_r1_yggdrasil_worldtree(carrier: rg.StakeAnvilVambraceCarrier, embercore_mode: bool = False):
    us, vs, ug, vg, du, dv = r1._make_uv_grid()
    abs_u = np.abs(ug)

    canopy_crown_v = np.clip(
        249.0 * np.exp(-0.5 * ((ug + 14.0) / 48.0) ** 2)
        + 46.0 * np.exp(-0.5 * ((ug - 24.0) / 28.0) ** 2)
        + 4.5 * np.cos(ug * 0.18 + 0.7),
        186.0, 251.0,
    )
    wrist_root_bot = -1.0 + 5.2 * (np.abs(np.sin(ug * 0.21 + 0.5)) ** 1.3) * org.smoothstep_np(10.0, 52.0, abs_u)
    asym_flank = np.where(ug < 0, 7.2 * np.exp(-0.5 * ((vg - 188.0) / 32.0) ** 2), 5.8 * np.exp(-0.5 * ((vg - 134.0) / 30.0) ** 2))
    waist = -4.2 * np.exp(-0.5 * ((vg - 66.0) / 26.0) ** 2)
    vis_u = 61.8 + waist + asym_flank + 2.4 * np.sin(0.13 * vg + np.where(ug < 0, 0.0, 1.4))
    s_top = np.clip((vg - 180.0) / np.maximum(14.0, canopy_crown_v - 180.0), 0.0, 1.2)
    vis_u = np.where(vg > 180.0, vis_u * (np.maximum(0.0, 1.0 - s_top ** 2.1) ** 0.78), vis_u)
    vis_u = np.where((vg > canopy_crown_v) | (vg < wrist_root_bot), 0.0, vis_u)

    full_mask, ped_mask = v4f.build_base_rear_strap_flange_mask(ug, vg, vis_u, cuff_arch_dip=4.8)
    hull_sdf = v4f.mask_to_2d_sdf_mm(full_mask, du, dv, smooth_px=0.9)

    u_curl = ug + 7.5 * np.sin(0.036 * vg + 0.4)
    braid_a = np.abs(np.sin(0.125 * (u_curl + 0.44 * vg) + 0.65 * np.sin(0.05 * vg)))
    braid_b = np.abs(np.sin(0.125 * (u_curl - 0.42 * vg) + 0.65 * np.cos(0.052 * vg)))
    fine_vine = np.abs(np.sin(0.22 * u_curl + 0.09 * vg) * np.cos(0.19 * u_curl - 0.11 * vg)) < 0.22
    s_trunk_u = -4.0 * np.sin(0.032 * (vg - 20.0))
    central_trunk = (np.abs(ug - s_trunk_u) <= 13.0 - 3.0 * np.sin(math.pi * np.clip((vg - 20.0) / 145.0, 0.0, 1.0))) & (vg <= 168.0)
    gem_cradle = np.hypot((ug + 3.5) / 18.0, (vg - 164.0) / 23.5) <= 1.0
    in_pillar = (hull_sdf < 15.2) & (vg >= 18.0) & (vg <= 192.0)

    tree_mask = full_mask & ((braid_a < 0.44) | (braid_b < 0.44) | fine_vine | central_trunk | gem_cradle | in_pillar | (hull_sdf < 7.0) | (vg < 22.5))
    pat_sdf = v4f.mask_to_2d_sdf_mm(tree_mask, du, dv, smooth_px=0.78)

    w_pil = org.smoothstep_np(16.0, 11.2, hull_sdf) * org.smoothstep_np(196.0, 180.0, vg)
    wood_grain = 1.8 * (np.abs(np.sin(0.38 * u_curl + 0.045 * vg)) ** 0.68)
    z_tree = 7.4 + wood_grain
    z_fg = np.where(gem_cradle, np.maximum(z_tree * (1.0 - w_pil) + 9.8 * w_pil, 9.6), z_tree * (1.0 - w_pil) + 9.8 * w_pil)
    z_fg = np.clip(z_fg, 6.2, 13.8)
    z_ash_under = 5.45 + 0.40 * (np.abs(np.sin(0.50 * ug)) ** 0.75)

    m_shell, m_guard = v5f.compile_dual_mode_volumetric_shell(
        carrier, us, vs, hull_sdf, pat_sdf, z_fg, ped_mask,
        embercore_mode=embercore_mode, blind_floor_z_uv=z_ash_under, recess_bevel_mm=1.35, edge_round_k=0.62,
    )

    pre_parts: list[mf.Manifold] = [m_shell]
    us_c = np.linspace(-58.0, 58.0, 96)
    for ph_s in (+1.0, -1.0):
        vc_w = 16.5 + ph_s * 3.8 * np.sin(us_c * (2.0 * math.pi / 22.0))
        zc_w = 10.6 + ph_s * 1.30 * np.cos(us_c * (2.0 * math.pi / 22.0))
        mc, *_ = v4f.sweep_3d_organic_frenet_tube(v4f.carrier_uvz_to_xyz(carrier, np.column_stack([us_c, vc_w, zc_w])), np.full(96, 2.25), n_ring=16, profile="round")
        pre_parts.append(mc)

    post_parts: list[mf.Manifold] = [
        v4f.build_3d_clawed_cabochon_gem(carrier, u_c=-3.5, v_c=164.0, rx_gem=11.8, ry_gem=17.6, z_base=9.4, h_gem=10.0),
    ]
    for wpts, r0, r1_b in [
        ([(-44.0, 5.0, 8.4), (-16.0, 48.0, 12.8), (  3.5, 98.0, 14.2), (-19.5, 164.0, 13.4), (-24.0, 208.0, 12.0), (-12.0, 246.0, 7.4)], 6.6, 0.48),
        ([( 42.0, 5.0, 8.4), ( 14.0, 52.0, 12.6), ( -9.5, 106.0, 14.0), ( 13.0, 164.0, 13.4), (  6.0, 210.0, 11.8), (-28.0, 238.0, 7.2)], 6.4, 0.48),
        ([(-16.0, 5.5, 8.8), (  7.0, 58.0, 12.4), (-12.0, 118.0, 13.2), (-26.0, 170.0, 12.2), (-40.0, 204.0, 10.8), (-48.0, 224.0, 7.4)], 5.4, 0.46),
        ([( 18.0, 5.5, 8.8), (-10.0, 62.0, 12.2), ( 11.0, 120.0, 13.0), ( 22.0, 168.0, 12.0), ( 36.0, 198.0, 10.6), ( 45.0, 218.0, 7.4)], 5.2, 0.46),
        ([(-30.0, 6.0, 8.2), (-38.0, 52.0, 11.2), (-24.0,  96.0, 11.4), (-42.0, 142.0, 10.4), (-48.0, 178.0,  8.6)], 4.0, 0.50),
        ([( 28.0, 6.0, 8.2), ( 36.0, 56.0, 11.2), ( 22.0, 102.0, 11.4), ( 38.0, 146.0, 10.4), ( 46.0, 176.0,  8.6)], 4.0, 0.50),
    ]:
        uvz = r3.sample_c2_spline_3d(wpts, n=88)
        s = np.linspace(0.0, 1.0, 88)
        mb, *_ = v4f.sweep_3d_organic_frenet_tube(v4f.carrier_uvz_to_xyz(carrier, uvz), r1_b + (r0 - r1_b) * ((1.0 - s) ** 0.76), n_ring=22, profile="gnarled_bark", twist_turns=1.6)
        post_parts.append(mb)

    m_plaques, m_rune_cuts = r3.build_r3_crisp_runic_pillar_plaques(carrier)
    post_parts.append(m_plaques)

    for ul, vl, hwl, lenl, rotl, cantl in [
        ( -8.0, 222.0, 9.8, 28.0,   8.0, 19.0),
        (-22.0, 216.0, 9.4, 26.5,  22.0, 21.0), (  8.0, 214.0, 9.0, 25.5, -14.0, 20.0),
        (-36.0, 204.0, 9.0, 25.0,  36.0, 23.0), ( 24.0, 202.0, 8.8, 24.5, -28.0, 22.0),
        (-46.0, 190.0, 8.2, 23.0,  46.0, 24.0), ( 38.0, 188.0, 8.2, 22.5, -42.0, 24.0),
        (-15.0, 198.0, 8.0, 22.0,  16.0, 17.0), (  4.0, 194.0, 8.0, 22.0, -10.0, 17.0),
        (-28.0, 186.0, 7.8, 21.5,  28.0, 19.0), ( 20.0, 184.0, 7.8, 21.5, -24.0, 19.0),
        (-40.0, 172.0, 7.4, 20.0,  38.0, 21.0), ( 34.0, 170.0, 7.4, 20.0, -36.0, 21.0),
        (-34.0,  22.0, 7.4, 19.5,  32.0, 17.0), ( 32.0,  22.0, 7.4, 19.5, -32.0, 17.0),
        (-48.0,  27.0, 7.0, 18.5,  44.0, 19.0), ( 48.0,  27.0, 7.0, 18.5, -44.0, 19.0),
    ]:
        post_parts.append(r3.build_r3_lobed_veined_oak_leaf(carrier, ul, vl, half_w=hwl, length_mm=lenl, rot_deg=rotl, outward_cant_deg=cantl, z_embed=7.0))

    return cp.batch_add(pre_parts), cp.batch_add(post_parts), m_rune_cuts, m_guard


V5_R1_BUILDERS = [
    ("V5_01_Abyssal_Kraken_SolidReef_R1.stl",        "V5_01 R1: Solid Kraken Reef, Collared Suckers & Barnacles",   "Solid Kraken Reef (0 Holes)",        build_v5_01_r1_abyssal_kraken),
    ("V5_02_Druid_LivingBark_SolidHeartwood_R1.stl", "V5_02 R1: Solid Bog-Oak Heartwood, Toadstools & Oak Veins",   "Solid Heartwood & Toadstools",       build_v5_02_r1_druid_livingbark),
    ("V5_03_Necro_HornedSkull_SolidOssuary_R1.stl",  "V5_03 R1: Solid Iron & Bone Ossuary, Ram Horns & Costae",     "Solid Ossuary & Ram Horns",          build_v5_03_r1_necro_ossuary),
    ("V5_04_Striking_Cobra_SolidScaleHood_R1.stl",   "V5_04 R1: Solid Scaled King-Cobra Hood & Fanged Viper",       "Solid Ribbed/Scaled Cobra Hood",     build_v5_04_r1_striking_cobra),
    ("V5_05_Crystal_Shaman_SolidBasaltGeode_R1.stl", "V5_05 R1: Solid Basalt Strata, Wolf Skull & 25 Quartz Spires","Solid Basalt Cliffs & Quartz Geodes", build_v5_05_r1_crystal_shaman),
    ("V5_06_Winged_Scarab_SolidElytraChitin_R1.stl", "V5_06 R1: Solid Chitin Wing-Membrane, Rhino-Horn & Blades",   "Solid Pleated Wing-Membrane",        build_v5_06_r1_winged_scarab),
    ("V5_07_Yggdrasil_WorldTree_SolidRunic_R1.stl",  "V5_07 R1: Solid Runic Heartwood, C2 Yggdrasil & Clawed Gem",  "Solid Nordic Heartwood & Runes",     build_v5_07_r1_yggdrasil_worldtree),
]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["solid", "embercore"], default="solid", help="Master switch: 'solid' (no light holes) or 'embercore' (backlit LED holes)")
    ap.add_argument("--only", default="")
    args = ap.parse_args()

    embercore_mode = (args.mode == "embercore")
    v5_dir = v5f.get_v5_lab_dir()
    carrier = v5f.build_dual_mode_carrier(embercore_mode=embercore_mode)

    m_diff = m_bp = None
    if embercore_mode:
        carrier, m_diff, m_bp, m_arm, _ = v4f.ensure_v4_universal_l0_hardware(v5_dir)
    else:
        m_arm = v5f.load_positioned_forearm_for_solid_carrier(
            carrier, save_fit_stl=v5_dir / "V5_Solid_Verify_5ft9_195lb_Forearm_Right_mm.stl"
        )
        print("[V5 Solid Non-EmberCore Mode Ready] embercore_mode=False (0 Light Holes, 1-Piece Standalone Forearm Fit).")

    qa_records = []
    for slug, title, theme, fn in V5_R1_BUILDERS:
        if args.only and args.only.lower() not in slug.lower():
            continue
        if embercore_mode:
            slug = slug.replace("_Solid", "_EmberCoreSwitch")
        t0 = time.perf_counter()
        m_pre, m_post, m_cut, m_guard = fn(carrier, embercore_mode=embercore_mode)
        rec = v5f.finalize_and_audit_v5_dual_mode_bracer(
            slug=slug,
            title=title,
            theme_tag=theme,
            round_tag="R1",
            embercore_mode=embercore_mode,
            m_organic_pre_taubin=m_pre,
            m_sharp_post_taubin=m_post,
            m_cutters=m_cut,
            m_inner_guard=m_guard,
            carrier=carrier,
            m_arm=m_arm,
            out_stl=v5_dir / slug,
            m_diff=m_diff,
            m_bp=m_bp,
            taubin_steps=4,
            max_tris=320_000,
            build_sec_start=t0,
        )
        qa_records.append(rec)

    qa_p = v5_dir / "v5_solid_lab_R1_qa.json"
    existing = {}
    if args.only and qa_p.exists():
        for old_r in json.loads(qa_p.read_text(encoding="utf-8")):
            existing[old_r["slug"]] = old_r
    for r in qa_records:
        existing[r["slug"]] = r
    final_list = [existing[s] for s, *_ in V5_R1_BUILDERS if s in existing]
    qa_p.write_text(json.dumps(final_list, indent=2), encoding="utf-8")
    print(f"\n[V5 SOLID NON-EMBERCORE ROUND 1 COMPLETE] {len(final_list)}/7 STLs -> ALL_PASS={all(r['ok'] for r in final_list)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
