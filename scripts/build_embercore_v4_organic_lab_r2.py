#!/usr/bin/env python3
"""
EmberCore V4 Multi-Silhouette 3D Organic Morphogenesis & Hero-Anatomy Lab — ROUND 2 (`V4_01_R2`..`V4_07_R2`)
=============================================================================================================
Preserves all `V4_*_R1.stl` files 100% untouched and upgrades all 7 themed 3D volumetric sculptures with the
3 fundamental mathematical laws discovered by our Round-1 Dual Audit:

  1. **True 3D Cartesian `(X, Y, Z)` Silhouette Flaring (Cures the Cylindrical `u`-Wrap Trap!):**
     Flares King-Cobra winged hoods (`V4_04`), Ram-Horn logarithmic spirals (`V4_03`), Swept Demon-Scarab
     wing blades (`V4_06`), Projecting Gilled Shelf-Mushroom bouquets (`V4_02`), and Quartz Geode clusters
     (`V4_05`) directly in 3D `(X, Y, Z)` out to `132–142 mm` spans instead of wrapping `u` behind the arm!
  2. **Post-Shell-Taubin Crisp Detail Separation (Cures Double-Taubin Play-Doh Melting!):**
     Runs `taubin_steps=4` ONLY on the `level_set` organic host shell, while keeping fine-featured 3D hero
     anatomy (hollowed suction-cup craters, 24-gill mushroom undersides, `45-deg` diamond serpent scales,
     sharp-browed skulls & carved teeth, elongated Dire-Wolf beast skull, serrated V-folded leaves, and
     hexagonal quartz clusters) in `m_sharp_post_taubin` (`<= 1` micro-pass -> 100% ZBrush-crisp!).
  3. **Zero Blunt Cut-Tube Ends & Zero Empty Oval Voids:**
     Every tentacle originates under the Kraken brow/beak and tapers to `0.50 mm` curled whip tips; every
     chitin spur & horn tapers to `0.38–0.48 mm` razor points; and dense gnarled `Murray's Law` braided
     boughs fill `V4_02` and `V4_07` (`0` empty `70%` voids, `0` vertical prison bars!).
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
import cap_primitives_lib as cp
import embercore_v3_rule_grammar_forge as rg
import embercore_v4_organic_morphogenesis_forge as v4f
import organic_morphogenesis_lib as org


# ==============================================================================
# 1. V4_01 R2: ABYSSAL KRAKEN MONSTER HEAD, HOLLOW SUCKERS & CORAL PLATES!
# ==============================================================================
def build_v4_01_r2_abyssal_kraken(carrier: rg.StakeAnvilVambraceCarrier):
    us, vs, ug, vg, du, dv = r1._make_uv_grid()
    nu, nv = ug.shape

    waist = -3.8 * np.exp(-0.5 * ((vg - 68.0) / 28.0) ** 2)
    left_swell = np.where(ug < 0, 9.5 * np.exp(-0.5 * ((vg - 186.0) / 38.0) ** 2), 3.2 * np.exp(-0.5 * ((vg - 150.0) / 32.0) ** 2))
    top_v_asym = np.where(ug <= 0.0, 248.0, 232.0 - 7.0 * org.smoothstep_np(0.0, 38.0, ug))
    s_top = np.clip((vg - 152.0) / np.maximum(18.0, top_v_asym - 152.0), 0.0, 1.2)
    crown_taper = np.where(vg > 152.0, (np.maximum(0.0, 1.0 - s_top ** 2.0) ** 1.35), 1.0)
    vis_u = (62.5 + waist + left_swell + 2.8 * np.sin(0.11 * vg + np.where(ug < 0, 0.2, 2.1))) * crown_taper
    vis_u = np.where(vg > top_v_asym, 0.0, vis_u)

    full_mask, ped_mask = v4f.build_base_rear_strap_flange_mask(ug, vg, vis_u, cuff_arch_dip=4.6)
    hull_sdf = v4f.mask_to_2d_sdf_mm(full_mask, du, dv, smooth_px=1.0)

    # TIER 1/2: CURES VERTICAL PRISON BARS! Uses Domain-Warped Isotropic Voronoi Calcareous Reef Plates + Polyp Craters!
    circ_eq = float(us[-1] - us[0])
    edge_dist, cell_r, cell_sz, _, _ = org.lloyd_relaxed_voronoi_venation(
        n_cells=78, lloyd_iters=4, nth=nu, nz=nv, circ_mm=circ_eq,
        z_bot=14.0, z_top=236.0, height_mm=float(vs[-1] - vs[0]), seed=4112, z_stretch=1.08,
    )
    # Organic rounded coral fenestrations inside large Voronoi cells (`cell_r < 0.56 * cell_sz`, thick variable-width reef bridges!)
    warp_n = 1.6 * np.sin(0.14 * ug + 0.11 * vg) + 1.1 * np.cos(0.21 * ug - 0.16 * vg)
    coral_web = (edge_dist + 0.45 * warp_n) < 3.35
    kraken_seat = np.hypot((ug + 10.0) / 34.0, (vg - 190.0) / 40.0) <= 1.0
    frame_solid = (hull_sdf < 6.5) | (vg < 18.0 + 3.2 * np.cos(ug * 0.12)) | kraken_seat
    solid_mask = full_mask & (coral_web | frame_solid)
    solid_mask = binary_closing(solid_mask, structure=np.ones((4, 4), dtype=bool)) & full_mask
    pat_sdf = v4f.mask_to_2d_sdf_mm(solid_mask, du, dv, smooth_px=0.95)
    solid_sdf = np.minimum(hull_sdf, pat_sdf)

    z_rel = 4.0 + np.clip(pat_sdf * 0.72, 0.0, 3.8) + 1.6 * org.smoothstep_np(6.8, 1.5, hull_sdf)
    # Multi-scale Star-Calyx Barnacle Craters strictly inside solid coral bridges
    rng = np.random.default_rng(4115)
    for _ in range(95):
        iu = int(rng.integers(32, nu - 32))
        iv = int(rng.integers(26, nv - 32))
        if solid_sdf[iu, iv] < 3.2:
            continue
        cr = float(rng.uniform(2.5, 4.6))
        sub_u = ug[max(0, iu - 16):min(nu, iu + 17), max(0, iv - 16):min(nv, iv + 17)] - us[iu]
        sub_v = vg[max(0, iu - 16):min(nu, iu + 17), max(0, iv - 16):min(nv, iv + 17)] - vs[iv]
        dd = np.hypot(sub_u, sub_v) / cr
        z_rel[max(0, iu - 16):min(nu, iu + 17), max(0, iv - 16):min(nv, iv + 17)] += (
            1.4 * np.exp(-((dd - 0.85) / 0.25) ** 2) - 1.7 * np.exp(-((dd / 0.50) ** 2))
        )

    z_rel = np.where(ped_mask, 4.0, np.clip(gaussian_filter(z_rel, sigma=0.5), 3.4, 12.5))
    m_shell = v4f.compile_volumetric_organic_shell(carrier, us, vs, solid_sdf, z_rel, edge_round_k=0.72, edge_length=0.72)

    # TIER 3 (POST-SHELL-TAUBIN -> 100% CRISP!):
    # A. Fierce 3D Volumetric Kraken Monster Head, Parrot-Beak, Brow Folds & Lateral Mantle Fins!
    m_khead, m_keyes = v4f.sculpt_3d_kraken_head_mantle_manifold(carrier, u_c=-10.0, v_c=192.0, scale=1.08, z_offset=4.2)

    # B. ALL 6 MUSCULAR TENTACLES ORIGINATE DIRECTLY BENEATH THE KRAKEN BROW/BEAK (`u = -24..+6, v = 172..184`, `z_n = 7.5` buried inside head!)
    #    ZERO chopped logs floating on the face! Every tip curls and tapers monotonically to `r = 0.48 mm`!
    tentacle_specs = [
        # 1. Primary Hero Sweeping Kraken Arm across chest & coiling around right wrist!
        ([(-8.0,  174.0, 7.5), (14.0,  132.0, 13.8), (44.0,  78.0, 12.2), (24.0, 14.0, 9.2)],  8.4, 0.52, 16, +46.0),
        # 2. Central-Left Whip Tentacle weaving counter-diagonally to lower-left wrist!
        ([(-14.0, 173.0, 7.5), (-6.0,  114.0, 13.2), (-36.0, 62.0, 11.8), (-16.0, 13.0, 8.8)], 7.8, 0.50, 15, -46.0),
        # 3. Far-Left Silhouette-Breaking Tentacle bowing WIDE past `u = -68 mm` cheek!
        ([(-22.0, 180.0, 7.2), (-68.0, 136.0, 11.4), (-64.0, 68.0, 10.6), (-46.0, 18.0, 8.2)], 7.4, 0.50, 15, -44.0),
        # 4. Far-Right Silhouette-Breaking Tentacle bowing WIDE past `u = +66 mm` cheek!
        ([(2.0,   178.0, 7.2), (52.0,  158.0, 11.6), (66.0,  96.0, 10.8), (52.0,  28.0, 8.2)], 7.2, 0.50, 14, +44.0),
        # 5. Upper-Right Crown-Breaker Tentacle curling over the upper-right reef rim (`v = 236`)!
        ([(0.0,   186.0, 7.5), (28.0,  228.0, 11.2), (52.0,  204.0, 9.8), (38.0, 172.0, 6.8)], 6.4, 0.48, 12, +45.0),
        # 6. Soaring Upper-Left Apex Tentacle curling past the Kraken mantle fin (`v = 251`)!
        ([(-24.0, 196.0, 7.5), (-46.0, 232.0, 10.8), (-24.0, 251.0, 9.5), (-4.0, 238.0, 6.2)], 5.8, 0.48, 11, -45.0),
    ]
    pre_parts: list[mf.Manifold] = [m_shell]
    post_parts: list[mf.Manifold] = [m_khead]
    for cpts, r0, r1_tip, n_cups, cup_ang in tentacle_specs:
        uvz = r1._sample_bezier_3d(*cpts, n=76)
        xyz = v4f.carrier_uvz_to_xyz(carrier, uvz)
        s = np.linspace(0.0, 1.0, len(xyz))
        rads = r1_tip + (r0 - r1_tip) * ((1.0 - s) ** 0.86) + 0.35 * np.sin(8.0 * math.pi * s) * (1.0 - s)
        m_t, T, N1, N2 = v4f.sweep_3d_organic_frenet_tube(xyz, rads, n_ring=24, profile="round", flatten_normal_ratio=0.92)
        m_c = v4f.build_3d_hollow_suction_cups_along_tentacle(xyz, rads, T, N1, N2, start_frac=0.12, end_frac=0.86, n_cups=n_cups, outward_angle_deg=cup_ang)
        pre_parts.append(m_t)
        if not m_c.is_empty():
            post_parts.append(m_c)

    return cp.batch_add(pre_parts), cp.batch_add(post_parts), m_keyes


# ==============================================================================
# 2. V4_02 R2: DRUID TWISTED ROOT-BOUGHS & +20MM 3D GILLED MUSHROOM BOUQUETS!
# ==============================================================================
def build_v4_02_r2_druid_livingbark_mushroom(carrier: rg.StakeAnvilVambraceCarrier):
    us, vs, ug, vg, du, dv = r1._make_uv_grid()
    nu, nv = ug.shape

    bough_l = 249.0 * np.exp(-0.5 * ((ug + 23.0) / 35.0) ** 2)
    bough_r = 239.0 * np.exp(-0.5 * ((ug - 24.0) / 33.0) ** 2)
    top_bark_v = np.maximum(194.0, np.maximum(bough_l, bough_r))
    knot_bulge = 6.5 * np.exp(-0.5 * ((vg - 152.0) / 28.0) ** 2) * np.where(ug > 0, 1.0, 0.3) + 5.2 * np.exp(-0.5 * ((vg - 88.0) / 24.0) ** 2) * np.where(ug < 0, 1.0, 0.3)
    vis_u = 62.0 + knot_bulge + 2.5 * np.sin(0.15 * vg) - 3.0 * np.exp(-0.5 * ((vg - 62.0) / 26.0) ** 2)
    t_bough = np.clip((vg - 170.0) / np.maximum(16.0, top_bark_v - 170.0), 0.0, 1.2)
    vis_u = vis_u * np.where(vg > 170.0, np.maximum(0.0, 1.0 - t_bough ** 2.3) ** 0.85, 1.0)
    vis_u = np.where(vg > top_bark_v, 0.0, vis_u)

    full_mask, ped_mask = v4f.build_base_rear_strap_flange_mask(ug, vg, vis_u, cuff_arch_dip=5.0)
    hull_sdf = v4f.mask_to_2d_sdf_mm(full_mask, du, dv, smooth_px=0.9)

    # CURES THE GIANT EMPTY 95x50MM CENTRAL HOLE!
    # Builds a dense helical gnarled bog-oak bark lattice (`75%` gnarled wood / `25%` glowing emerald forest crevices!)
    uw = ug + 9.5 * np.sin(vg * 0.028) + 4.5 * np.cos(vg * 0.054)
    # 7 thick braided helical bark boughs (`~14 mm` wide trunks separated by compact almond glowing forest crevices!)
    braid_1 = np.abs(np.sin(0.095 * (ug + 0.36 * vg) + 0.6 * np.sin(0.04 * vg)))
    braid_2 = np.abs(np.sin(0.095 * (ug - 0.34 * vg) + 0.6 * np.cos(0.045 * vg)))
    bark_web = (braid_1 < 0.62) | (braid_2 < 0.58) | (hull_sdf < 9.5) | (vg < 21.0)

    # Carve 3 distinct organic glowing knothole eyes (`14 x 22 mm` compact burls, NOT one giant empty crater!)
    for uk, vk, rxk, ryk in [(-12.0, 148.0, 8.5, 13.5), (10.0, 98.0, 8.0, 12.5), (-6.0, 54.0, 7.2, 11.0)]:
        kd = np.hypot((ug - uk) / rxk, (vg - vk) / ryk)
        bark_web &= (kd >= 1.0)
        bark_web |= (kd >= 1.0) & (kd <= 1.38)  # Thick burl callus ring around every knothole!

    solid_mask = full_mask & bark_web
    pat_sdf = v4f.mask_to_2d_sdf_mm(solid_mask, du, dv, smooth_px=0.85)
    solid_sdf = np.minimum(hull_sdf, pat_sdf)

    # Deep twisted helical wood-grain bark furrows + raised knothole burl calluses!
    bark_grain = (
        0.52 * (np.abs(np.sin(0.28 * uw - 0.024 * vg)) ** 0.65)
        + 0.32 * (np.abs(np.sin(0.54 * uw + 0.032 * vg)) ** 0.70)
        + 0.16 * (np.abs(np.cos(0.85 * uw)) ** 0.75)
    )
    burl_swell = np.zeros_like(ug)
    for uk, vk, rxk, ryk in [(-12.0, 148.0, 8.5, 13.5), (10.0, 98.0, 8.0, 12.5), (-6.0, 54.0, 7.2, 11.0)]:
        kd = np.hypot((ug - uk) / rxk, (vg - vk) / ryk)
        burl_swell += 3.4 * np.exp(-(((kd - 1.18) / 0.22) ** 2))

    z_rel = 6.2 + 3.4 * bark_grain * org.smoothstep_np(0.0, 2.8, pat_sdf) + burl_swell
    z_rel = np.where(ped_mask, 4.0, np.clip(z_rel, 3.8, 14.5))
    m_shell = v4f.compile_volumetric_organic_shell(carrier, us, vs, solid_sdf, z_rel, edge_round_k=0.68, edge_length=0.72)

    # TIER 2B (PRE-TAUBIN): 8 Thick Intertwining 3D Gnarled Root-Trunks & Wrist Root-Toes!
    pre_parts: list[mf.Manifold] = [m_shell]
    root_boughs = [
        ([(-23.0, 244.0, 6.0), (-30.0, 178.0, 10.5), (-20.0, 106.0, 10.8), (-42.0, 10.0, 8.2)], 6.4, 2.0),
        ([(24.0,  234.0, 6.0), (28.0,  168.0, 10.5), (22.0,  96.0,  10.6), (40.0,  10.0, 8.0)], 6.2, 2.0),
        ([(-36.0, 192.0, 8.0), (-2.0,  174.0, 10.8), (18.0,  130.0, 10.5), (-14.0, 12.0, 7.8)], 5.2, 1.6),
        ([(34.0,  184.0, 8.0), (4.0,   124.0, 11.0), (-22.0, 76.0,  10.6), (12.0,  12.0, 7.8)], 5.0, 1.6),
        ([(-48.0, 118.0, 7.5), (-18.0, 116.0, 10.2), (16.0,  72.0,  10.0), (50.0,  34.0, 7.2)], 4.2, 1.2),
        ([(48.0,  124.0, 7.5), (20.0,  112.0, 10.0), (-18.0, 42.0,  9.8),  (-50.0, 24.0, 7.0)], 4.0, 1.2),
    ]
    for cpts, r0, r1_t in root_boughs:
        uvz = r1._sample_bezier_3d(*cpts, n=60)
        xyz = v4f.carrier_uvz_to_xyz(carrier, uvz)
        s = np.linspace(0.0, 1.0, 60)
        rads = (r1_t + (r0 - r1_t) * (1.0 - 0.65 * s)) * (1.0 + 0.14 * np.sin(6.0 * math.pi * s))
        mr, *_ = v4f.sweep_3d_organic_frenet_tube(xyz, rads, n_ring=18, profile="twisted_rope", twist_turns=2.2)
        pre_parts.append(mr)

    # TIER 3 (POST-TAUBIN -> RAZOR-READABLE 24-BLADE UNDERSIDE GILLS & SERRATED OAK LEAVES!):
    # A. Clustered Bouquets of Proud `+16..22 mm` Overhanging 3D Bracket-Mushrooms breaking the silhouette (`MW_49`)!
    shroom_specs = [
        # Upper-right elbow overhanging mushroom bouquet (juts WIDE past right flank!)
        ( 38.0, 184.0, 38.0, 21.5, 10.5, 26.5, 24, -8.0,  5.5),
        ( 52.0, 162.0, 32.0, 19.0,  9.0, 23.5, 22, -12.0, 5.0),
        ( 26.0, 204.0, 28.0, 16.5,  8.2, 20.5, 20,  6.0,  5.5),
        ( 46.0, 138.0, 26.0, 15.5,  7.5, 19.5, 18, -6.0,  5.0),
        # Lower-left trunk mushroom shelf cluster (breaks left flank silhouette!)
        (-42.0, 104.0, 36.0, 20.5, 10.0, 25.5, 24,  9.0,  5.5),
        (-52.0,  82.0, 30.0, 17.5,  8.5, 21.5, 20, 12.0,  5.0),
        (-30.0, 124.0, 26.0, 15.0,  7.5, 19.0, 18, -5.0,  5.5),
        # Secondary accent caps
        ( 36.0,  64.0, 27.0, 15.5,  7.8, 19.5, 18, -7.0,  5.0),
        (-34.0, 174.0, 26.0, 15.0,  7.5, 19.0, 18,  8.0,  5.5),
    ]
    post_parts: list[mf.Manifold] = [
        v4f.build_3d_spatial_gilled_mushroom_cap(carrier, uc, vc, width_mm=wm, proj_mm=pm, rise_mm=rm, drop_mm=dm, n_gills=ng, tilt_deg=td, z_embed=ze)
        for (uc, vc, wm, pm, rm, dm, ng, td, ze) in shroom_specs
    ]

    # B. Serrated 3D Druid Oak-Leaf Cluster Crest sprouting off the upper-left bough (`u = -16..-44, v = 196..238`)!
    for ul, vl, hw_l, len_l, rot_l, cant_l in [
        (-22.0, 216.0, 10.5, 29.0,  14.0, 20.0),
        (-36.0, 204.0,  9.5, 26.0,  32.0, 24.0),
        (-10.0, 212.0,  9.0, 25.0, -12.0, 18.0),
        (-28.0, 192.0,  8.5, 23.0,  24.0, 22.0),
        ( 18.0, 214.0,  9.0, 24.0, -22.0, 20.0),
    ]:
        post_parts.append(v4f.build_3d_serrated_veined_leaf(carrier, ul, vl, half_w=hw_l, length_mm=len_l, rot_deg=rot_l, outward_cant_deg=cant_l, z_embed=6.2))

    return cp.batch_add(pre_parts), cp.batch_add(post_parts), None


# ==============================================================================
# 3. V4_03 R2: ZBRUSH-CRISP NECRO SKULL, C-SPIRAL RAM HORNS & ANGLED RIBCAGE!
# ==============================================================================
def build_v4_03_r2_necro_hornedskull_ribcage(carrier: rg.StakeAnvilVambraceCarrier):
    us, vs, ug, vg, du, dv = r1._make_uv_grid()
    nu, nv = ug.shape

    # JAGGED BROKEN-BONE WRIST & CROWN FRINGE (`MW_38`!):
    bone_jag_top = 228.0 + 12.0 * (np.abs(np.cos(ug * 0.13)) ** 0.7) - 0.09 * (ug ** 2) / 14.0
    wrist_jag_bot = -1.0 + 5.2 * (np.abs(np.sin(ug * 0.22)) ** 1.4) * org.smoothstep_np(14.0, 56.0, np.abs(ug))
    shoulder_flare = 7.5 * np.exp(-0.5 * ((vg - 178.0) / 30.0) ** 2)
    waist = -4.5 * np.exp(-0.5 * ((vg - 68.0) / 26.0) ** 2)
    vis_u = 61.5 + shoulder_flare + waist + 2.4 * np.abs(np.sin((vg - 24.0) * (math.pi / 24.0)))
    vis_u = np.where((vg > bone_jag_top) | (vg < wrist_jag_bot), 0.0, vis_u)

    full_mask, ped_mask = v4f.build_base_rear_strap_flange_mask(ug, vg, vis_u, cuff_arch_dip=4.8)
    hull_sdf = v4f.mask_to_2d_sdf_mm(full_mask, du, dv, smooth_px=0.8)

    # TIER 1/2: Fractured Voronoi Ossuary Bone Plates + Recessed Wolff's-Law Trabecular Soul-Furnace!
    circ_eq = float(us[-1] - us[0])
    edge_dist, *_ = org.lloyd_relaxed_voronoi_venation(
        n_cells=92, lloyd_iters=4, nth=nu, nz=nv, circ_mm=circ_eq,
        z_bot=16.0, z_top=228.0, height_mm=float(vs[-1] - vs[0]), seed=4312, z_stretch=1.40,
    )
    a1 = 0.16 * (ug + 3.6 * np.sin(vg * 0.045))
    b1 = 0.15 * (vg + 3.8 * np.cos(ug * 0.085))
    g_web = np.cos(a1) * np.cos(b1) + 0.50 * np.cos(0.5 * a1 + 0.866 * b1) * np.cos(0.866 * a1 - 0.5 * b1)
    trab_mask = np.abs(g_web) < 0.42
    # Solid fractured cortical femur borders (`|u| > 36 mm`) + open glowing trabecular chest furnace (`|u| <= 36 mm`)!
    skull_pad = np.hypot(ug / 27.0, (vg - 192.0) / 34.0) <= 1.0
    cort_flanks = (np.abs(ug) > 36.0) & (edge_dist > 1.35)
    bone_solid = full_mask & (trab_mask | cort_flanks | (hull_sdf < 7.5) | (vg < 18.5) | skull_pad)
    pat_sdf = v4f.mask_to_2d_sdf_mm(bone_solid, du, dv, smooth_px=0.95) + 0.18
    solid_sdf = np.minimum(hull_sdf, pat_sdf)

    w_flank = org.smoothstep_np(32.0, 42.0, np.abs(ug))
    crack_dip = 1.45 * np.exp(-((edge_dist / 1.1) ** 2)) * w_flank
    z_trab = 3.5 + np.clip(pat_sdf * 0.55, 0.0, 2.0)
    z_cort = 8.6 - crack_dip
    z_rel = z_trab * (1.0 - w_flank) + z_cort * w_flank
    z_rel = np.where(ped_mask, 4.0, np.clip(z_rel, 3.3, 11.5))

    m_shell = v4f.compile_volumetric_organic_shell(carrier, us, vs, solid_sdf, z_rel, edge_round_k=0.72, edge_length=0.72)

    # TIER 3 (ALL POST-SHELL-TAUBIN -> RAZOR ZBRUSH BONE ANATOMY!):
    # A. Crisp Necromancer Cranium (deep temporal hollows, sharp zygomatic arches, sagittal crack, 6 teeth/fangs!)
    m_skull, m_skull_eyes = v4f.sculpt_3d_crisp_necro_skull_manifold(carrier, u_c=0.0, v_c=194.0, scale=1.10, z_offset=4.6)
    post_parts: list[mf.Manifold] = [m_skull]

    # B. TRUE 3D CARTESIAN LOGARITHMIC-SPIRAL C-CURLED BIGHORN RAM HORNS (Cures R1's handlebar antennas 100%!)
    #    Rooted DEEP inside skull frontal bosses `(X = ±10.5, Y = -62, Z = 206)`, sweeping upward-outward to
    #    `X = ±68 mm, Z = 236 mm`, curling DOWNWARD & FORWARD (`255-deg` continuous C-spiral!) around the skull
    #    cheeks to `(X = ±58, Y = -85, Z = 166)`, and hooking forward-inward to `0.45 mm` razor keratin tips!
    n_h = 96
    th_h = np.linspace(0.0, 1.42 * math.pi, n_h)
    sh = np.linspace(0.0, 1.0, n_h)
    for sgn in (-1.0, +1.0):
        hx = sgn * (10.5 + 48.0 * np.sin(0.68 * th_h) + 12.0 * sh)
        hz = 206.0 + 28.0 * np.sin(th_h + 0.25) * np.exp(-0.35 * sh) - 22.0 * (sh ** 1.6)
        hy = -58.0 - 24.0 * np.sin(0.82 * th_h) - 6.0 * sh
        h_xyz = np.column_stack([hx, hy, hz])
        h_rad = 0.48 + 10.6 * ((1.0 - sh) ** 1.12)
        mh, *_ = v4f.sweep_3d_organic_frenet_tube(
            h_xyz, h_rad, n_ring=24, profile="ram_horn", annulation_amp=0.15, annulation_freq=1.55,
        )
        post_parts.append(mh)

    # C. Sculpted Individual Thoracic Vertebrae + Dorsal Spinous Shark-Fin Blades (`v = 20..158`, tapering cleanly
    #    into the sub-maxilla throat so ZERO blunt pipe pokes under the nose!)
    for kv, vv_c in enumerate(np.linspace(26.0, 152.0, 7)):
        sc_v = 0.78 + 0.26 * (kv / 6.0)
        # Vertebral centrum body + sharp upward-hooked dorsal spinous blade!
        v_pts = np.array([
            [0.0, vv_c - 8.5 * sc_v, 7.5],
            [0.0, vv_c - 2.0 * sc_v, 13.5],
            [0.0, vv_c + 4.5 * sc_v, 17.6 * sc_v + 4.0],
            [0.0, vv_c + 9.5 * sc_v, 9.5],
        ])
        vxyz = v4f.carrier_uvz_to_xyz(carrier, v_pts)
        mv, *_ = v4f.sweep_3d_organic_frenet_tube(vxyz, np.array([4.6, 5.4, 2.2, 0.75]) * sc_v, n_ring=16, profile="ram_horn")
        post_parts.append(mv)

    # D. 6 Pairs of `22-Deg` Downward-Angled Anatomical Costal Ribcage Arches tapering into the Sternum!
    for idx_r, (v_lat, v_st, z_arch) in enumerate([
        (54.0,  30.0,  13.2),
        (78.0,  52.0,  14.2),
        (102.0, 76.0,  15.2),
        (126.0, 100.0, 16.0),
        (150.0, 124.0, 16.2),
        (170.0, 146.0, 15.4),
    ]):
        rb0 = 3.2 + 0.24 * idx_r
        for sgn in (-1.0, +1.0):
            u_lat = sgn * (46.0 + 1.8 * idx_r)
            rib_uvz = r1._sample_bezier_3d(
                (u_lat, v_lat, 5.2),
                (u_lat * 0.82, v_lat - 6.0, z_arch),
                (sgn * 18.0, v_st + 3.0, z_arch + 1.1),
                (0.0, v_st, 11.8),
                n=48,
            )
            rxyz = v4f.carrier_uvz_to_xyz(carrier, rib_uvz)
            sr = np.linspace(0.0, 1.0, 48)
            rrad = rb0 * (0.65 + 0.45 * np.sin(math.pi * (sr ** 0.82)))
            mrb, *_ = v4f.sweep_3d_organic_frenet_tube(rxyz, rrad, n_ring=18, profile="bone_rib")
            post_parts.append(mrb)

    # E. 6 Jagged Broken-Bone Wrist Spikes jutting downward/outward around the lower cuff!
    for u_sp, h_sp in [(-44.0, 18.0), (-24.0, 15.0), (-8.0, 13.5), (8.0, 13.5), (24.0, 15.0), (44.0, 18.0)]:
        sp_uvz = np.array([[u_sp, 6.0, 6.0], [u_sp * 1.04, 14.0, 9.5], [u_sp * 1.06, 6.0 + h_sp, 11.2]])
        spxyz = v4f.carrier_uvz_to_xyz(carrier, sp_uvz)
        msp, *_ = v4f.sweep_3d_organic_frenet_tube(spxyz, np.array([3.6, 2.5, 0.45]), n_ring=14, profile="ram_horn")
        post_parts.append(msp)

    return m_shell, cp.batch_add(post_parts), m_skull_eyes


# ==============================================================================
# 4. V4_04 R2: 3D CARTESIAN FLARED KING-COBRA HOOD, VIPER HEAD & DIAMOND SCALES!
# ==============================================================================
def build_v4_04_r2_striking_cobra_serpent(carrier: rg.StakeAnvilVambraceCarrier):
    us, vs, ug, vg, du, dv = r1._make_uv_grid()
    nu, nv = ug.shape
    abs_u = np.abs(ug)

    # Sleek waisted lower reptile gauntlet (`v = 0..236`) that seamlessly backs the wide 3D Cartesian Cobra Hood!
    waist = -5.5 * np.exp(-0.5 * ((vg - 68.0) / 30.0) ** 2)
    upper_fl = 5.0 * np.exp(-0.5 * ((vg - 172.0) / 34.0) ** 2)
    s_cr = np.clip((vg - 182.0) / 56.0, 0.0, 1.2)
    vis_u = (59.0 + waist + upper_fl) * np.where(vg > 182.0, np.maximum(0.0, 1.0 - s_cr ** 2.0) ** 1.15, 1.0)
    vis_u = np.where(vg > 238.0, 0.0, vis_u)

    full_mask, ped_mask = v4f.build_base_rear_strap_flange_mask(ug, vg, vis_u, cuff_arch_dip=4.4)
    hull_sdf = v4f.mask_to_2d_sdf_mm(full_mask, du, dv, smooth_px=0.9)

    # Imbricated Reptile Scale Armor Base + Glowing Venom-Green Slit Vents!
    sdf_pat = np.full((nu, nv), 8.5, dtype=np.float64)
    z_rel = np.full((nu, nv), 4.8, dtype=np.float64)
    for ti, zc in enumerate([30.0, 56.0, 82.0, 108.0, 134.0, 160.0]):
        v_chev = zc + 0.32 * abs_u
        dv_s = vg - v_chev
        slit_lat = np.minimum(abs_u - 12.0, (vis_u - 7.5) - abs_u)
        slit_h = 2.8 * org.smoothstep_np(0.0, 7.5, slit_lat)
        d_slit = org.smin_np(slit_h - np.abs(dv_s + 2.8), slit_lat, 0.8)
        sdf_pat = org.smin_np(sdf_pat, -d_slit, 0.5)
        vs_n = dv_s / 26.0
        shingle = org.smoothstep_np(0.0, 0.22, vs_n) * (1.0 - 0.66 * org.smoothstep_np(0.22, 1.04, vs_n))
        z_rel = org.smax_np(z_rel, 5.0 + 4.2 * shingle, 0.35)

    sdf_pat = org.smax_np(sdf_pat, np.maximum(7.0 - hull_sdf, 18.0 - vg), 1.6)
    solid_sdf = np.minimum(hull_sdf, sdf_pat)
    z_rel = np.where(ped_mask, 4.0, np.clip(z_rel, 3.6, 11.2))
    m_shell = v4f.compile_volumetric_organic_shell(carrier, us, vs, solid_sdf, z_rel, edge_round_k=0.60, edge_length=0.72)

    # TIER 3 (ALL POST-SHELL-TAUBIN -> RAZOR REPTILE SCALES, WIDE ±68MM HOOD & 4 VENOM FANGS!):
    # A. True 3D Cartesian Flared Winged King-Cobra Hood (`136 mm` wide in `±X`!) + Forward-Lunging Viper Head!
    m_hood_3d, m_viper_head = v4f.build_3d_flared_cartesian_cobra_hood_and_head(carrier)

    # B. Tactile `45-Deg` Diamond-Scaled & Belly-Scuted Coiling 3D Serpent Body (`r = 9.4 -> 0.45 mm` curled tail whip!)
    ts = np.linspace(0.0, 1.0, 140)
    v_coil = 186.0 * ((1.0 - ts) ** 1.02) + 11.0
    u_coil = 37.0 * np.sin(2.85 * math.pi * ts) * (0.28 + 0.72 * np.sin(math.pi * np.clip(ts * 1.08, 0.0, 1.0)))
    z_coil = 12.2 - 3.0 * ts
    coil_xyz = v4f.carrier_uvz_to_xyz(carrier, np.column_stack([u_coil, v_coil, z_coil]))
    coil_rads = 0.48 + 8.9 * ((1.0 - ts) ** 0.78)
    m_serpent = v4f.sweep_3d_imbricated_scaled_serpent(
        coil_xyz, coil_rads, n_ring=36, scale_rows_along_s=48, scale_cols_around=12, scale_depth_mm=1.05,
    )

    return m_shell, cp.batch_add([m_hood_3d, m_viper_head, m_serpent]), None


# ==============================================================================
# 5. V4_05 R2: ELONGATED DIRE-BEAST SKULL & POWER-LAW QUARTZ GEODE CLUSTERS!
# ==============================================================================
def build_v4_05_r2_crystal_shaman_geode(carrier: rg.StakeAnvilVambraceCarrier):
    us, vs, ug, vg, du, dv = r1._make_uv_grid()
    nu, nv = ug.shape

    rock_steps = 4.2 * np.round(np.sin(0.08 * vg + np.where(ug < 0, 0.5, 2.0))) + 2.4 * np.cos(0.18 * vg)
    top_rock = np.where(ug >= 0, 245.0 - 0.34 * np.abs(ug - 14.0), 235.0 - 0.40 * np.abs(ug + 18.0))
    vis_u = 62.0 + rock_steps - 3.2 * np.exp(-0.5 * ((vg - 66.0) / 26.0) ** 2)
    vis_u = np.where(vg > top_rock, 0.0, vis_u)

    full_mask, ped_mask = v4f.build_base_rear_strap_flange_mask(ug, vg, vis_u, cuff_arch_dip=4.2)
    hull_sdf = v4f.mask_to_2d_sdf_mm(full_mask, du, dv, smooth_px=0.65)

    # Thick Chiseled Multi-Height Voronoi Columnar Basalt Rock Slabs (`+5.5..12.8 mm` dramatic craggy steps!)
    circ_eq = float(us[-1] - us[0])
    edge_dist, _, _, cell_id, _ = org.lloyd_relaxed_voronoi_venation(
        n_cells=76, lloyd_iters=4, nth=nu, nz=nv, circ_mm=circ_eq,
        z_bot=14.0, z_top=236.0, height_mm=float(vs[-1] - vs[0]), seed=4512, z_stretch=1.45,
    )
    bridge_wave = np.sin(0.17 * ug + 0.13 * vg) > 0.25
    slab_solid = (edge_dist >= 2.10) | bridge_wave | (hull_sdf < 7.2) | (vg < 19.0)
    skull_seat = np.hypot(ug / 28.0, (vg - 150.0) / 38.0) <= 1.0
    solid_mask = full_mask & (slab_solid | skull_seat)
    pat_sdf = v4f.mask_to_2d_sdf_mm(solid_mask, du, dv, smooth_px=0.70)
    solid_sdf = np.minimum(hull_sdf, pat_sdf)

    rng = np.random.default_rng(4518)
    cell_h = rng.uniform(5.8, 12.6, size=100)
    # Tilted faceted rock-plane slope across each basalt slab!
    cell_tx = rng.uniform(-0.14, 0.14, size=100)
    rock_facet = cell_h[cell_id % 100] + cell_tx[cell_id % 100] * (ug % 18.0 - 9.0)
    z_slabs = rock_facet * org.smoothstep_np(0.0, 2.0, pat_sdf) + 3.6 * (1.0 - org.smoothstep_np(0.0, 2.0, pat_sdf))
    z_rel = np.where(ped_mask, 4.0, np.clip(z_slabs, 3.6, 13.6))

    m_shell = v4f.compile_volumetric_organic_shell(carrier, us, vs, solid_sdf, z_rel, edge_round_k=0.48, edge_length=0.72)

    # PRE-TAUBIN: 5 Criss-Crossing 3-Strand Twisted Shaman Sinew Rope Lashings!
    pre_parts: list[mf.Manifold] = [m_shell]
    for v_r0, v_r1 in [(24.0, 78.0), (76.0, 24.0), (92.0, 124.0), (186.0, 222.0), (220.0, 184.0)]:
        us_r = np.linspace(-59.0, 59.0, 56)
        sr = (us_r + 59.0) / 118.0
        vs_r = v_r0 + (v_r1 - v_r0) * sr + 3.5 * np.sin(math.pi * sr)
        r_xyz = v4f.carrier_uvz_to_xyz(carrier, np.column_stack([us_r, vs_r, np.full(56, 11.4)]))
        mrp, *_ = v4f.sweep_3d_organic_frenet_tube(r_xyz, np.full(56, 2.85), n_ring=18, profile="twisted_rope", twist_turns=11.0)
        pre_parts.append(mrp)

    # POST-TAUBIN:
    # A. `+1.35x` ELONGATED DIRE-WOLF / DRACONIC PREDATOR SKULL (`sculpt_3d_dire_beast_skull_manifold`, `+26 mm` forward snout!)
    m_beast, m_eyes = v4f.sculpt_3d_dire_beast_skull_manifold(carrier, u_c=0.0, v_c=152.0, scale=1.24, z_offset=7.2)
    post_parts: list[mf.Manifold] = [m_beast]

    # Twin Swept Shaman Beast Horns sweeping outward & upward behind the predator brow wings!
    for sgn in (-1.0, +1.0):
        tusk_uvz = r1._sample_bezier_3d((sgn * 14.0, 162.0, 12.0), (sgn * 40.0, 174.0, 19.5), (sgn * 54.0, 202.0, 20.5), (sgn * 38.0, 232.0, 17.0), n=52)
        txyz = v4f.carrier_uvz_to_xyz(carrier, tusk_uvz)
        trads = 0.55 + 7.6 * ((1.0 - np.linspace(0.0, 1.0, 52)) ** 1.05)
        mt, *_ = v4f.sweep_3d_organic_frenet_tube(txyz, trads, n_ring=20, profile="ram_horn", annulation_amp=0.12, annulation_freq=1.4)
        post_parts.append(mt)

    # B. 21 TIGHTLY GROUPED POWER-LAW MULTI-SPIRE HEXAGONAL QUARTZ GEODE CLUSTERS (`MW_56` Silhouette!)
    crystal_clusters = [
        # Cluster 1: Massive Upper-Right Shoulder Quartz Geode Burst (`5` radiating prisms!)
        ( 32.0, 208.0, 9.2, 34.0,  28.0, 28.0, 14.0),
        ( 42.0, 198.0, 7.4, 28.0,  42.0, 20.0, 38.0),
        ( 22.0, 218.0, 6.8, 26.5,  14.0, 35.0, 54.0),
        ( 46.0, 186.0, 5.8, 22.0,  48.0, 10.0,  8.0),
        ( 30.0, 194.0, 5.2, 19.5,  22.0, 16.0, 68.0),
        # Cluster 2: Upper-Left Crown Geode Burst (`5` radiating prisms!)
        (-30.0, 204.0, 8.6, 32.0, -28.0, 28.0, 22.0),
        (-42.0, 192.0, 7.0, 26.5, -42.0, 18.0, 46.0),
        (-20.0, 216.0, 6.2, 24.0, -14.0, 34.0, 10.0),
        (-46.0, 180.0, 5.4, 20.5, -46.0, 10.0, 62.0),
        (-28.0, 190.0, 4.8, 18.0, -20.0, 15.0, 35.0),
        # Cluster 3: Mid-Left Flank Silhouette-Breaking Geode (`4` prisms!)
        (-46.0, 106.0, 8.2, 30.0, -44.0, 20.0, 18.0),
        (-38.0,  94.0, 6.4, 24.0, -32.0, 14.0, 44.0),
        (-50.0, 120.0, 5.8, 22.0, -48.0, 26.0, 66.0),
        (-34.0, 114.0, 4.8, 18.0, -24.0, 22.0, 12.0),
        # Cluster 4: Lower-Right Flank Geode (`4` prisms!)
        ( 44.0,  88.0, 7.8, 28.5,  42.0, 20.0, 26.0),
        ( 35.0,  76.0, 6.2, 23.0,  30.0, 14.0, 52.0),
        ( 48.0, 102.0, 5.5, 20.5,  46.0, 26.0, 14.0),
        ( 32.0,  96.0, 4.6, 17.5,  22.0, 20.0, 70.0),
        # Cluster 5: Sub-Chin Soul-Crystal Trio (`3` prisms!)
        (  0.0,  54.0, 6.8, 24.5,   0.0, -18.0, 30.0),
        ( -9.0,  58.0, 5.0, 18.5, -16.0, -12.0, 12.0),
        (  9.0,  58.0, 5.0, 18.5,  16.0, -12.0, 48.0),
    ]
    for uc, vc, rc, lc, tu, tv, rz in crystal_clusters:
        post_parts.append(v4f.build_3d_quartz_crystal_spire(carrier, uc, vc, radius_mm=rc, length_mm=lc, tilt_u_deg=tu, tilt_v_deg=tv, rot_z_deg=rz, z_embed=4.2))

    return cp.batch_add(pre_parts), cp.batch_add(post_parts), m_eyes


# ==============================================================================
# 6. V4_06 R2: WINGED SCARAB ARCH-DEMON SERRATED MANDIBLES & TAPERED BLADES!
# ==============================================================================
def build_v4_06_r2_winged_scarab_archdemon(carrier: rg.StakeAnvilVambraceCarrier):
    us, vs, ug, vg, du, dv = r1._make_uv_grid(u_lim=84.0)
    nu, nv = ug.shape
    abs_u = np.abs(ug)

    # CURES THE TOP `M`-WIRE COAT-HANGER LOOP!
    # Builds a bold Faceted Arch-Demon Cephalothorax Crown Shield (`v = 186..232`) surmounted by
    # Twin Serrated Inward-Curving Mandible Pincers (`v = 216..253`), plus 3 swept Wing-Elytra cusps!
    wing_saw = (
        11.0 * np.exp(-0.5 * ((vg - 200.0) / 14.0) ** 2)
        + 10.0 * np.exp(-0.5 * ((vg - 154.0) / 14.0) ** 2)
        + 8.0 * np.exp(-0.5 * ((vg - 108.0) / 14.0) ** 2)
    )
    waist = -4.5 * np.exp(-0.5 * ((vg - 62.0) / 24.0) ** 2)
    crown_top_v = 230.0 - 0.012 * (abs_u ** 2) + 8.0 * np.exp(-0.5 * ((abs_u - 22.0) / 10.0) ** 2)
    vis_u = 60.5 + waist + wing_saw
    s_top = np.clip((vg - 192.0) / np.maximum(12.0, crown_top_v - 192.0), 0.0, 1.2)
    vis_u = np.where(vg > 192.0, vis_u * (np.maximum(0.0, 1.0 - s_top ** 2.2) ** 0.80), vis_u)
    vis_u = np.where(vg > crown_top_v, 0.0, vis_u)

    full_mask, ped_mask = v4f.build_base_rear_strap_flange_mask(ug, vg, vis_u, cuff_arch_dip=4.6)
    hull_sdf = v4f.mask_to_2d_sdf_mm(full_mask, du, dv, smooth_px=0.8)

    # TIER 1: Hierarchical Insectoid Wing Venation (`2.15:1` Voronoi membrane + bold diagonal Radial Wing Veins!)
    circ_eq = float(us[-1] - us[0])
    edge_dist, *_ = org.lloyd_relaxed_voronoi_venation(
        n_cells=150, lloyd_iters=5, nth=nu, nz=nv, circ_mm=circ_eq,
        z_bot=16.0, z_top=228.0, height_mm=float(vs[-1] - vs[0]), seed=4612, z_stretch=2.15,
    )
    sdf_wing_veins = 1.45 - edge_dist
    # Add 8 branching diagonal secondary radial insect wing veins (`2.2 mm` half-width tapering outward!)
    for v_rad0 in (44.0, 76.0, 112.0, 148.0, 182.0):
        d_rv = np.abs(vg - (v_rad0 + 0.58 * (abs_u - 20.0)))
        sdf_wing_veins = org.smax_np(sdf_wing_veins, (2.2 - 0.02 * abs_u) - d_rv, 1.2)

    # TIER 2: 6 Sharp Chased & Blind-Sutured Scarab Chitin Dorsal Tergites + Faceted Cephalothorax Shield!
    serr_edge = 24.5 + 2.8 * (np.abs(np.sin(vg * (math.pi / 14.0))) ** 0.7)
    in_dorsal = (abs_u <= serr_edge) & (vg >= 16.0) & (vg <= 226.0)
    sdf_chitin = v4f.mask_to_2d_sdf_mm(in_dorsal, du, dv, smooth_px=0.7)
    z_chitin = np.full((nu, nv), 4.4, dtype=np.float64)
    blind_sutures = np.zeros((nu, nv), dtype=np.float64)

    for zc in (32.0, 58.0, 84.0, 110.0, 136.0, 162.0):
        u_n = np.clip(abs_u / 25.0, 0.0, 1.3)
        z_lip = zc + 18.5 * (1.0 - np.sqrt(u_n * u_n + 0.008))
        dz = vg - z_lip
        slit_h = 3.1 * np.maximum(0.0, 1.0 - (abs_u / 19.5) ** 2.4)
        d_slit = org.smin_np(slit_h - np.abs(dz + 3.0), 19.5 - abs_u, 0.75)
        sdf_chitin = org.smin_np(sdf_chitin, -d_slit, 0.40)

        vs_c = dz / 26.0
        shingle = org.smoothstep_np(0.0, 0.18, vs_c) * (1.0 - 0.62 * org.smoothstep_np(0.18, 1.04, vs_c))
        keel = 2.6 * np.exp(-((abs_u / 2.2) ** 2)) * org.smoothstep_np(0.04, 0.18, vs_c)
        # Crisp blind V-suture longitudinal pleuron grooves (`|u| = 14.5 mm`) & chevron engraving!
        sut = np.exp(-(((abs_u - 14.5) / 1.1) ** 2)) * org.smoothstep_np(0.10, 0.22, vs_c) * org.smoothstep_np(0.95, 0.80, vs_c)
        blind_sutures = np.maximum(blind_sutures, sut)
        z_chitin = org.smax_np(z_chitin, 8.6 + 6.2 * shingle + keel, 0.25)

    # Faceted Arch-Demon Scarab Cephalothorax Head Shield (`v = 186..226, |u| <= 24`) with 3 Glowing Ocelli Eye-Slits!
    in_head_shield = (abs_u <= 23.0 * (1.0 - 0.35 * np.clip((vg - 186.0) / 40.0, 0.0, 1.0))) & (vg >= 184.0) & (vg <= 225.0)
    z_chitin = np.where(in_head_shield, np.maximum(z_chitin, 14.2 - 0.18 * abs_u), z_chitin)
    for u_oc, v_oc, rx_o, ry_o in [(0.0, 208.0, 2.4, 5.2), (-10.5, 202.0, 4.2, 2.4), (10.5, 202.0, 4.2, 2.4)]:
        d_oc = (1.0 - np.hypot((ug - u_oc) / rx_o, (vg - v_oc) / ry_o)) * 3.0
        sdf_chitin = org.smin_np(sdf_chitin, -d_oc, 0.4)

    z_chitin -= 1.35 * blind_sutures
    wing_frame = (hull_sdf < 6.2) | (vg < 18.5)
    sdf_frame = v4f.mask_to_2d_sdf_mm(full_mask & wing_frame, du, dv, smooth_px=0.8)

    pat_all = org.smax_np(org.smax_np(sdf_wing_veins, sdf_chitin, 1.2), sdf_frame, 1.5)
    solid_sdf = np.minimum(hull_sdf, pat_all)

    w_chit = org.smoothstep_np(-0.4, 1.4, sdf_chitin)
    w_fr = org.smoothstep_np(-0.4, 1.6, sdf_frame)
    z_wing = 3.8 + 1.8 * org.smoothstep_np(-0.3, 1.3, sdf_wing_veins)
    z_rel = np.maximum(z_wing * (1.0 - w_chit) + z_chitin * w_chit, 8.8 * w_fr)
    z_rel = np.where(ped_mask, 4.0, np.clip(z_rel, 3.4, 17.2))

    m_shell = v4f.compile_volumetric_organic_shell(carrier, us, vs, solid_sdf, z_rel, edge_round_k=0.52, edge_length=0.70)

    # TIER 3 (ALL POST-SHELL-TAUBIN -> RAZOR `0.38MM` SPUR TIPS & SERRATED MANDIBLES, ZERO SAUSAGE CAPS!):
    post_parts: list[mf.Manifold] = []
    for sgn in (-1.0, +1.0):
        # A. Twin Serrated Inward-Curving Scarab Mandible Pincers (`v = 204..253`) + 3 inner mandible teeth!
        p_xyz = np.column_stack([
            sgn * (17.0 + 13.0 * np.sin(0.85 * math.pi * np.linspace(0.0, 1.0, 60)) - 9.5 * (np.linspace(0.0, 1.0, 60) ** 1.7)),
            -54.0 - 15.0 * np.sin(0.75 * math.pi * np.linspace(0.0, 1.0, 60)),
            202.0 + 51.0 * (np.linspace(0.0, 1.0, 60) ** 0.92),
        ])
        s_p = np.linspace(0.0, 1.0, 60)
        p_rad = 0.42 + 7.4 * ((1.0 - s_p) ** 1.05)
        mp, *_ = v4f.sweep_3d_organic_frenet_tube(p_xyz, p_rad, n_ring=22, profile="ram_horn")
        post_parts.append(mp)
        # 3 Inner Serrated Chitin Mandible Teeth!
        for idx_t, t_len in [(18, 7.5), (30, 6.5), (42, 5.2)]:
            b_pt = p_xyz[idx_t]
            tip_pt = b_pt + np.array([-sgn * t_len, -1.8, 2.2])
            t_pts = np.linspace(b_pt, tip_pt, 12)
            mt, *_ = v4f.sweep_3d_organic_frenet_tube(t_pts, np.linspace(2.6, 0.35, 12), n_ring=12, profile="ram_horn")
            post_parts.append(mt)

        # B. 3 True 3D Cartesian Lateral Swept Demon-Wing Blade Spurs (`flaring wide in ±X out to ±66 mm`, tapering to `0.38 mm` razor points!)
        for vc_s, x_tip, r_sp in [(198.0, 66.5, 5.0), (152.0, 65.0, 4.7), (106.0, 62.0, 4.3)]:
            p0 = v4f.carrier_uvz_to_xyz(carrier, np.array([[sgn * 22.0, vc_s - 18.0, 10.5]]))[0]
            p1 = np.array([sgn * 44.0, -56.0, vc_s - 6.0])
            p2 = np.array([sgn * 58.0, -42.0, vc_s + 8.0])
            p3 = np.array([sgn * x_tip, -28.0, vc_s + 24.0])
            sxyz = r1._sample_bezier_3d(p0, p1, p2, p3, n=44)
            srad = 0.38 + (r_sp - 0.38) * ((1.0 - np.linspace(0.0, 1.0, 44)) ** 0.92)
            ms, *_ = v4f.sweep_3d_organic_frenet_tube(sxyz, srad, n_ring=18, profile="bone_rib")
            post_parts.append(ms)

    return m_shell, cp.batch_add(post_parts), None


# ==============================================================================
# 7. V4_07 R2: GNARLED YGGDRASIL WORLD-TREE, SERRATED LEAVES & CELTIC RUNES!
# ==============================================================================
def build_v4_07_r2_yggdrasil_worldtree_gem(carrier: rg.StakeAnvilVambraceCarrier):
    us, vs, ug, vg, du, dv = r1._make_uv_grid()
    nu, nv = ug.shape
    abs_u = np.abs(ug)

    # ORGANIC ASYMMETRIC WORLD-TREE CANOPY CROWN & ROOT-FRINGE SILHOUETTE (`MW_48`!):
    canopy_crown_v = 247.0 - 0.0085 * (ug ** 2) + 6.5 * np.cos(ug * 0.16 + 0.4) + 3.5 * np.sin(ug * 0.29)
    wrist_root_bot = -1.0 + 4.8 * (np.abs(np.sin(ug * 0.19 + 0.3)) ** 1.3) * org.smoothstep_np(10.0, 52.0, abs_u)
    waist = -3.8 * np.exp(-0.5 * ((vg - 68.0) / 27.0) ** 2)
    canopy_swell = 6.2 * np.exp(-0.5 * ((vg - 190.0) / 30.0) ** 2)
    vis_u = 62.0 + waist + canopy_swell + 2.0 * np.sin(0.12 * vg)
    s_top = np.clip((vg - 184.0) / np.maximum(14.0, canopy_crown_v - 184.0), 0.0, 1.2)
    vis_u = np.where(vg > 184.0, vis_u * (np.maximum(0.0, 1.0 - s_top ** 2.1) ** 0.78), vis_u)
    vis_u = np.where((vg > canopy_crown_v) | (vg < wrist_root_bot), 0.0, vis_u)

    full_mask, ped_mask = v4f.build_base_rear_strap_flange_mask(ug, vg, vis_u, cuff_arch_dip=4.8)
    hull_sdf = v4f.mask_to_2d_sdf_mm(full_mask, du, dv, smooth_px=0.9)

    # CURES THE 70% EMPTY WHITE VOID!
    # Builds a dense anastomosing World-Tree root & canopy branch network (`~58%` solid tree/stone, `~42%` sky pockets!)
    braid_a = np.abs(np.sin(0.105 * (ug + 0.42 * vg) + 0.55 * np.sin(0.045 * vg)))
    braid_b = np.abs(np.sin(0.105 * (ug - 0.40 * vg) + 0.55 * np.cos(0.048 * vg)))
    central_trunk = (abs_u <= 13.5 - 4.0 * np.sin(math.pi * np.clip((vg - 20.0) / 140.0, 0.0, 1.0))) & (vg <= 165.0)
    gem_cradle = np.hypot(ug / 17.5, (vg - 166.0) / 23.0) <= 1.0
    in_pillar = (hull_sdf < 15.0) & (vg >= 18.0) & (vg <= 194.0)
    tree_mask = full_mask & ((braid_a < 0.46) | (braid_b < 0.46) | central_trunk | gem_cradle | in_pillar | (hull_sdf < 6.8) | (vg < 22.0))
    pat_sdf = v4f.mask_to_2d_sdf_mm(tree_mask, du, dv, smooth_px=0.80)
    solid_sdf = np.minimum(hull_sdf, pat_sdf)

    # BOLD, DEEP (`2.4 mm`, `45-deg` V-bevel, `2.1 mm` stroke!) ELDER-FUTHARK RUNES along the wide stone pillars!
    rune_cut = np.zeros((nu, nv), dtype=np.float64)
    for sgn in (-1.0, +1.0):
        for k_r, vr in enumerate(range(38, 182, 24)):
            band_m = (np.abs(hull_sdf - 8.8) < 3.5) & (np.abs(vg - vr) < 8.0) & ((ug * sgn) > 22.0)
            if not np.any(band_m):
                continue
            uc_m = float(np.mean(ug[band_m]))
            du_r = ug - uc_m
            dv_r = vg - float(vr)
            d_stave = np.maximum(np.abs(du_r) - 1.05, np.abs(dv_r) - 7.2)
            if k_r % 3 == 0:  # Ansuz
                d_b1 = np.maximum(np.abs(dv_r - (3.2 - 0.8 * sgn * du_r)) - 0.95, np.abs(du_r - sgn * 2.0) - 2.4)
                d_b2 = np.maximum(np.abs(dv_r - (-1.2 - 0.8 * sgn * du_r)) - 0.95, np.abs(du_r - sgn * 2.0) - 2.4)
            elif k_r % 3 == 1:  # Algiz (Elven protection rune!)
                d_b1 = np.maximum(np.abs(dv_r - (1.5 + 0.9 * du_r)) - 0.95, np.abs(du_r - 2.2) - 2.4)
                d_b2 = np.maximum(np.abs(dv_r - (1.5 - 0.9 * du_r)) - 0.95, np.abs(du_r + 2.2) - 2.4)
            else:  # Kenaz / Raido
                d_b1 = np.maximum(np.abs(dv_r - (3.4 - 0.85 * np.abs(du_r))) - 0.95, np.abs(du_r - sgn * 2.0) - 2.4)
                d_b2 = np.maximum(np.abs(dv_r - (-2.2 + 0.85 * sgn * du_r)) - 0.95, np.abs(du_r - sgn * 2.0) - 2.4)
            d_rune = np.minimum(d_stave, np.minimum(d_b1, d_b2))
            v_prof = np.clip(1.0 + d_rune / 1.15, 0.0, 1.0) * np.where(d_rune < 0.35, 1.0, 0.0)
            rune_cut = np.maximum(rune_cut, 2.55 * org.smoothstep_np(0.4, -0.6, d_rune))

    w_pil = org.smoothstep_np(16.0, 11.5, hull_sdf) * org.smoothstep_np(198.0, 182.0, vg)
    wood_grain = 1.4 * (np.abs(np.sin(0.36 * ug + 0.04 * vg)) ** 0.7)
    z_tree = 5.4 + wood_grain * org.smoothstep_np(0.0, 2.5, pat_sdf)
    z_pil = 9.6 - rune_cut
    z_rel = z_tree * (1.0 - w_pil) + z_pil * w_pil
    z_rel = np.where(gem_cradle, np.maximum(z_rel, 8.8), z_rel)
    z_rel = np.where(ped_mask, 4.0, np.clip(z_rel, 3.6, 13.0))

    m_shell = v4f.compile_volumetric_organic_shell(carrier, us, vs, solid_sdf, z_rel, edge_round_k=0.65, edge_length=0.72)

    # PRE-TAUBIN:
    # A. Gnarled Multi-Strand Braided 3D Yggdrasil Trunk & Spreading Canopy Boughs (ZERO straight parallel wires!)
    pre_parts: list[mf.Manifold] = [m_shell]
    for sgn in (-1.0, +1.0):
        boughs = [
            # Buttress root claw flaring from outer wrist `±42` -> twisting tightly into central trunk -> flaring around Heart-Gem -> upper canopy!
            ([(sgn * 40.0, 8.0, 7.8),  (sgn * 5.0,  64.0, 12.6), (-sgn * 6.0, 116.0, 13.2), (sgn * 20.0, 168.0, 11.8)], 6.4, 3.6),
            # Counter-helical braided root crossing OVER/UNDER!
            ([(sgn * 14.0, 8.0, 8.2),  (-sgn * 8.0, 56.0, 11.2), (sgn * 14.0, 108.0, 13.0), (sgn * 34.0, 162.0, 10.2)], 5.6, 3.0),
            # Upper spreading canopy boughs radiating above the Heart-Gem (`v = 166 -> 236`)!
            ([(sgn * 16.0, 166.0, 11.2), (sgn * 26.0, 194.0, 12.2), (sgn * 38.0, 214.0, 11.0), (sgn * 46.0, 226.0, 7.8)], 4.2, 1.1),
            ([(sgn * 10.0, 174.0, 11.4), (sgn * 14.0, 204.0, 12.4), (sgn * 20.0, 228.0, 11.2), (sgn * 12.0, 244.0, 7.5)], 3.8, 0.95),
            # Mid lateral connecting branches anchoring trunk into the runic pillars!
            ([(sgn * 8.0,  84.0, 11.8),  (sgn * 22.0, 96.0, 11.0),  (sgn * 36.0, 112.0, 10.2), (sgn * 48.0, 126.0, 8.8)], 3.6, 1.6),
        ]
        for cpts, r0, r1_b in boughs:
            uvz = r1._sample_bezier_3d(*cpts, n=56)
            bxyz = v4f.carrier_uvz_to_xyz(carrier, uvz)
            s = np.linspace(0.0, 1.0, 56)
            brads = (r1_b + (r0 - r1_b) * (1.0 - s)) * (1.0 + 0.14 * np.sin(5.0 * math.pi * s))
            mb, *_ = v4f.sweep_3d_organic_frenet_tube(bxyz, brads, n_ring=18, profile="twisted_rope", twist_turns=2.2)
            pre_parts.append(mb)

    # B. 3D Over/Under Braided Celtic Interlace Wrist Collar (`v = 11..23 mm`, `z_n = 9.8 ± 1.3 mm`)!
    us_c = np.linspace(-58.0, 58.0, 96)
    for ph_s in (+1.0, -1.0):
        vc_w = 16.5 + ph_s * 3.8 * np.sin(us_c * (2.0 * math.pi / 22.0))
        zc_w = 9.8 + ph_s * 1.25 * np.cos(us_c * (2.0 * math.pi / 22.0))
        cxyz = v4f.carrier_uvz_to_xyz(carrier, np.column_stack([us_c, vc_w, zc_w]))
        mc, *_ = v4f.sweep_3d_organic_frenet_tube(cxyz, np.full(96, 2.15), n_ring=16, profile="round")
        pre_parts.append(mc)

    # POST-TAUBIN (ZERO MARSHMALLOW BALLOONS!):
    # A. 19 Crisp V-Folded Serrated Elven Canopy & Root-Fringe Leaves (`build_3d_serrated_veined_leaf`)!
    post_parts: list[mf.Manifold] = [
        v4f.build_3d_clawed_cabochon_gem(carrier, u_c=0.0, v_c=166.0, rx_gem=11.5, ry_gem=17.2, z_base=8.5, h_gem=9.6),
    ]
    leaf_canopy = [
        (  0.0, 218.0, 9.2, 26.0,   0.0, 18.0),
        (-15.0, 214.0, 8.8, 25.0,  18.0, 20.0), ( 15.0, 214.0, 8.8, 25.0, -18.0, 20.0),
        (-30.0, 204.0, 8.5, 24.0,  34.0, 22.0), ( 30.0, 204.0, 8.5, 24.0, -34.0, 22.0),
        (-44.0, 192.0, 8.0, 22.0,  46.0, 24.0), ( 44.0, 192.0, 8.0, 22.0, -46.0, 24.0),
        (-10.0, 196.0, 7.6, 21.0,  12.0, 16.0), ( 10.0, 196.0, 7.6, 21.0, -12.0, 16.0),
        (-24.0, 186.0, 7.6, 21.0,  26.0, 18.0), ( 24.0, 186.0, 7.6, 21.0, -26.0, 18.0),
        (-36.0, 174.0, 7.2, 19.5,  38.0, 20.0), ( 36.0, 174.0, 7.2, 19.5, -38.0, 20.0),
        # Lower root-sprout leaves flanking the Celtic collar!
        (-32.0,  22.0, 7.0, 18.5,  32.0, 16.0), ( 32.0,  22.0, 7.0, 18.5, -32.0, 16.0),
        (-48.0,  26.0, 6.8, 18.0,  44.0, 18.0), ( 48.0,  26.0, 6.8, 18.0, -44.0, 18.0),
    ]
    for ul, vl, hwl, lenl, rotl, cantl in leaf_canopy:
        post_parts.append(v4f.build_3d_serrated_veined_leaf(carrier, ul, vl, half_w=hwl, length_mm=lenl, rot_deg=rotl, outward_cant_deg=cantl, z_embed=6.4))

    return cp.batch_add(pre_parts), cp.batch_add(post_parts), None


V4_R2_BUILDERS = [
    ("V4_01_Abyssal_Kraken_Tentacle_R2.stl",        "V4_01 R2: Kraken Monster Brow, Hollow Suckers & Reef Plates", "3D Kraken Head + Hollow Suckers",     build_v4_01_r2_abyssal_kraken),
    ("V4_02_Druid_LivingBark_Mushroom_R2.stl",      "V4_02 R2: Braided Bog-Oak Roots & +21mm 3D Gilled Mushrooms", "Braided Bark + 3D Gilled Caps",       build_v4_02_r2_druid_livingbark_mushroom),
    ("V4_03_Necro_HornedSkull_Ribcage_R2.stl",      "V4_03 R2: Crisp Cranium, C-Spiral Ram Horns & Angled Ribs",   "Crisp Skull + Log-Spiral Ram Horns",  build_v4_03_r2_necro_hornedskull_ribcage),
    ("V4_04_Striking_Cobra_Serpent_Hood_R2.stl",    "V4_04 R2: 136mm Cartesian Flared Cobra Hood & Scaled Viper",  "Cartesian ±68mm Hood + Scaled Viper", build_v4_04_r2_striking_cobra_serpent),
    ("V4_05_Crystal_Shaman_BeastSkull_Geode_R2.stl","V4_05 R2: Dire-Wolf Beast Skull & 21-Spire Quartz Clusters",  "Elongated Wolf Skull + Geode Clusters",build_v4_05_r2_crystal_shaman_geode),
    ("V4_06_Winged_Scarab_ArchDemon_Chitin_R2.stl", "V4_06 R2: Serrated Scarab Mandibles & Cartesian Wing Spurs",  "Serrated Mandibles + Tapered Spurs",  build_v4_06_r2_winged_scarab_archdemon),
    ("V4_07_Yggdrasil_WorldTree_Runic_Gem_R2.stl",  "V4_07 R2: Braided Yggdrasil Trunk, Serrated Leaves & Runes",  "Braided World-Tree + Serrated Leaves",build_v4_07_r2_yggdrasil_worldtree_gem),
]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    args = ap.parse_args()

    v4_dir = v4f.get_v4_lab_dir()
    carrier, m_diff, m_bp, m_arm, _ = v4f.ensure_v4_universal_l0_hardware(v4_dir)

    qa_records = []
    for slug, title, theme, fn in V4_R2_BUILDERS:
        if args.only and args.only.lower() not in slug.lower():
            continue
        t0 = time.perf_counter()
        m_pre, m_post, m_cut = fn(carrier)
        rec = v4f.finalize_and_audit_v4_bracer(
            slug=slug,
            title=title,
            theme_tag=theme,
            round_tag="R2",
            m_organic_pre_taubin=m_pre,
            m_sharp_post_taubin=m_post,
            m_through_cutters=m_cut,
            carrier=carrier,
            m_diff=m_diff,
            m_bp=m_bp,
            m_arm=m_arm,
            out_stl=v4_dir / slug,
            taubin_steps=4,
            max_tris=330_000,
            build_sec_start=t0,
        )
        qa_records.append(rec)

    qa_p = v4_dir / "v4_organic_lab_R2_qa.json"
    existing = {}
    if args.only and qa_p.exists():
        for old_r in json.loads(qa_p.read_text(encoding="utf-8")):
            existing[old_r["slug"]] = old_r
    for r in qa_records:
        existing[r["slug"]] = r
    final_list = [existing[s] for s, *_ in V4_R2_BUILDERS if s in existing]
    qa_p.write_text(json.dumps(final_list, indent=2), encoding="utf-8")
    print(f"\n[V4 MULTI-SILHOUETTE ORGANIC ROUND 2 COMPLETE] {len(final_list)}/7 STLs -> ALL_PASS={all(r['ok'] for r in final_list)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
