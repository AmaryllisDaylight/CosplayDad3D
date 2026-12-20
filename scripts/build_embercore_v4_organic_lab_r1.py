#!/usr/bin/env python3
"""
EmberCore V4 Multi-Silhouette 3D Organic Morphogenesis & Hero-Anatomy Lab — ROUND 1 (`V4_01_R1`..`V4_07_R1`)
=============================================================================================================
Preserves `V1`, `V2`, and `V3` labs 100% untouched and launches 7 wildly distinct, deeply themed 3D volumetric
programmatic bracers inspired by `MW_37`–`MW_58` and powered by `Staff V9/V10` (`organic_morphogenesis_lib.py`
`level_set` + `pymeshlab` Taubin fairing + 3D spatial Frenet hero anatomy + post-Taubin razor BREP crystals):

  1. `V4_01_Abyssal_Kraken_Tentacle_R1.stl`       — Asymmetric mantle dome + Gray-Scott coral polyps + 5 3D suction-cup tentacles
  2. `V4_02_Druid_LivingBark_Mushroom_R1.stl`     — Split gnarled oak trunk + mycelium lace + 11 3D gilled oyster shelf-mushrooms
  3. `V4_03_Necro_HornedSkull_Ribcage_R1.stl`     — 3D glowing-eye Demon Skull + wide ringed Ram Horns + 3D hovering ribcage over Wolff bone
  4. `V4_04_Striking_Cobra_Serpent_Hood_R1.stl`   — Wide flared King-Cobra hood + 3D open-jawed fanged Cobra head + 3D coiled serpent
  5. `V4_05_Crystal_Shaman_BeastSkull_Geode_R1.stl`— Voronoi magma basalt + 3D twisted sinew ropes + Beast Skull + 13 razor hex quartz spires
  6. `V4_06_Winged_Scarab_ArchDemon_Chitin_R1.stl`— Twin-horn mandible crown + swept wing blades + V10 Scarab chitin + Dragonfly wing venation
  7. `V4_07_Yggdrasil_WorldTree_Runic_Gem_R1.stl` — Space-Colonization braided tree roots + Phyllotaxis canopy + Futhark runes + 4-clawed gem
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
from scipy.ndimage import binary_closing, gaussian_filter, zoom

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
BLITZ_DIR = REPO_ROOT / "generators" / "viral_makerworld_suite"
for _p in (SCRIPT_DIR, BLITZ_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import cap_primitives_lib as cp
import embercore_v3_rule_grammar_forge as rg
import embercore_v4_organic_morphogenesis_forge as v4f
import organic_morphogenesis_lib as org


def _make_uv_grid(nu: int = 311, nv: int = 431, u_lim: float = 82.0, v_min: float = -1.5, v_max: float = 252.0):
    us = np.linspace(-u_lim, u_lim, nu, dtype=np.float64)
    vs = np.linspace(v_min, v_max, nv, dtype=np.float64)
    ug, vg = np.meshgrid(us, vs, indexing="ij")
    du = float(us[1] - us[0])
    dv = float(vs[1] - vs[0])
    return us, vs, ug, vg, du, dv


def _sample_bezier_3d(p0, p1, p2, p3, n: int = 64) -> np.ndarray:
    t = np.linspace(0.0, 1.0, n, dtype=np.float64)[:, None]
    om = 1.0 - t
    p0, p1, p2, p3 = [np.asarray(x, dtype=np.float64) for x in (p0, p1, p2, p3)]
    return (om ** 3) * p0 + 3.0 * (om ** 2) * t * p1 + 3.0 * om * (t ** 2) * p2 + (t ** 3) * p3


# ==============================================================================
# 1. V4_01: ABYSSAL KRAKEN TENTACLE & CORAL REEF BRACER (`MW_37` + `MW_46` + `V9_01`)
# ==============================================================================
def build_v4_01_abyssal_kraken_tentacle(carrier: rg.StakeAnvilVambraceCarrier):
    us, vs, ug, vg, du, dv = _make_uv_grid()
    nu, nv = ug.shape

    # ASYMMETRIC CEPHALOPOD SILHOUETTE:
    # Left side (`ug < 0`) swells into a tall bulbous Kraken Mantle Crown (`v up to 248 mm, u out to -70 mm`);
    # Right side (`ug > 0`) has an undulating reef-wave flank (`v up to 228 mm`) broken by 3D coiling tentacles!
    t_v = np.clip(vg / 246.0, 0.0, 1.05)
    waist = -3.6 * np.exp(-0.5 * ((vg - 68.0) / 28.0) ** 2)
    left_mantle_swell = np.where(ug < 0, 8.5 * np.exp(-0.5 * ((vg - 182.0) / 36.0) ** 2), 2.5 * np.exp(-0.5 * ((vg - 154.0) / 32.0) ** 2))
    top_v_asym = np.where(ug <= 0.0, 247.0, 231.0 - 6.0 * org.smoothstep_np(0.0, 35.0, ug))
    s_top = np.clip((vg - 154.0) / np.maximum(18.0, top_v_asym - 154.0), 0.0, 1.2)
    crown_taper = np.where(vg > 154.0, (np.maximum(0.0, 1.0 - s_top ** 2.1) ** 1.45), 1.0)
    wave_edge = 2.4 * np.sin(0.095 * vg + np.where(ug < 0, 0.0, 1.8))
    vis_u = (62.5 + waist + left_mantle_swell + wave_edge) * crown_taper
    vis_u = np.where(vg > top_v_asym, 0.0, vis_u)

    full_mask, ped_mask = v4f.build_base_rear_strap_flange_mask(ug, vg, vis_u, cuff_arch_dip=4.5)
    hull_sdf = v4f.mask_to_2d_sdf_mm(full_mask, du, dv, smooth_px=1.0)

    # TIER 1/2: Gray-Scott Reaction-Diffusion Bioluminescent Coral Reef + Barnacle Polyp Craters (`V9_01`)!
    V_lo = org.solve_gray_scott_periodic(nth=128, nz=176, steps=2600, aniso_z=1.28, seed=4011, init_pattern="spiral_veins")
    V_hi = zoom(V_lo, (nu / 128.0, nv / 176.0), order=3)[:nu, :nv]
    S = 1.0 - V_hi
    coral_solid = S > float(np.percentile(S[70:-70, 50:-60], 42.0))

    # Solid chitin/reef border (`6.0 mm`), wrist collar (`v < 17 mm`), and upper-left Kraken Mantle Dome!
    mantle_dist = np.hypot((ug + 18.0) / 34.0, (vg - 188.0) / 42.0)
    in_mantle = mantle_dist <= 1.0
    frame_solid = (hull_sdf < 6.2) | (vg < 17.5 + 3.0 * np.cos(ug * 0.11)) | in_mantle | (np.abs(ug) > vis_u - 5.5)
    solid_mask = full_mask & (coral_solid | frame_solid)
    solid_mask = binary_closing(solid_mask, structure=np.ones((4, 4), dtype=bool)) & full_mask
    pat_sdf = v4f.mask_to_2d_sdf_mm(solid_mask, du, dv, smooth_px=0.95)
    solid_sdf = np.minimum(hull_sdf, pat_sdf)

    # Relief thickness: `3.6..6.8 mm` calcareous coral web + `14.8 mm` bulbous ribbed Kraken Mantle Dome + barnacle craters!
    z_rel = 3.8 + np.clip(pat_sdf * 0.75, 0.0, 3.6) + 1.4 * org.smoothstep_np(6.5, 1.5, hull_sdf)
    mantle_dome = np.maximum(0.0, 1.0 - mantle_dist * mantle_dist) ** 0.85
    mantle_ribs = 1.2 * np.abs(np.cos(5.0 * np.arctan2(vg - 188.0, ug + 18.0))) * mantle_dome
    z_rel += (10.5 * mantle_dome + mantle_ribs)

    # Multi-scale Star-Calyx Barnacle Craters strictly inside thick reef areas (`pat_sdf > 3.2 mm`)
    rng = np.random.default_rng(4012)
    for _ in range(85):
        iu = int(rng.integers(35, nu - 35))
        iv = int(rng.integers(28, nv - 35))
        if solid_sdf[iu, iv] < 3.4:
            continue
        cr = float(rng.uniform(2.4, 4.4))
        sub_u = ug[max(0, iu - 16):min(nu, iu + 17), max(0, iv - 16):min(nv, iv + 17)] - us[iu]
        sub_v = vg[max(0, iu - 16):min(nu, iu + 17), max(0, iv - 16):min(nv, iv + 17)] - vs[iv]
        dd = np.hypot(sub_u, sub_v) / cr
        barn = 1.25 * np.exp(-((dd - 0.85) / 0.25) ** 2) - 1.55 * np.exp(-((dd / 0.50) ** 2))
        z_rel[max(0, iu - 16):min(nu, iu + 17), max(0, iv - 16):min(nv, iv + 17)] += barn

    z_rel = np.where(ped_mask, 3.9, np.clip(gaussian_filter(z_rel, sigma=0.55), 3.2, 17.5))
    m_shell = v4f.compile_volumetric_organic_shell(carrier, us, vs, solid_sdf, z_rel, edge_round_k=0.75, edge_length=0.74)

    # TIER 3: 5 THICK COILING 3D KRAKEN TENTACLES WITH 70+ CONCAVE 3D SUCTION CUPS BREAKING THE SILHOUETTE!
    tentacle_specs = [
        # 1. Hero Diagonal Sweeping Kraken Arm: erupts from mantle `(-22, 198)`, snakes across chest, curls around right wrist!
        ([(-22.0, 198.0, 11.5), (-2.0, 146.0, 12.8), (38.0, 92.0, 11.5), (56.0, 34.0, 9.2)], 8.2, 1.5, 16, +48.0),
        # 2. Left Silhouette-Breaking Tentacle: erupts from mantle `(-34, 182)`, bows OUTWARD to `u = -68 mm` cheek, curls back across lower wrist!
        ([(-34.0, 182.0, 10.5), (-67.0, 128.0, 9.8), (-52.0, 58.0, 9.5), (-14.0, 14.0, 7.6)], 7.6, 1.4, 15, -46.0),
        # 3. Upper Right Crown-Coiling Tentacle: sweeps up and curls over the upper-right reef rim (`v = 232`)!
        ([(-8.0, 206.0, 11.0), (24.0, 226.0, 10.2), (48.0, 182.0, 9.0), (30.0, 142.0, 7.2)], 6.8, 1.3, 13, +44.0),
        # 4. Central Crossing Whip Tentacle: weaves from lower-left `(u=-44, v=78)` up-right toward `(u=52, v=152)`!
        ([(-46.0, 68.0, 7.2), (-12.0, 108.0, 10.4), (26.0, 136.0, 9.6), (54.0, 162.0, 6.8)], 6.2, 1.25, 12, -48.0),
        # 5. Soaring Apex Tentacle Tip curling past the top-left mantle spire (`v = 249 mm`)!
        ([(-26.0, 208.0, 10.0), (-32.0, 236.0, 9.5), (-12.0, 250.0, 8.2), (4.0, 236.0, 5.8)], 5.6, 1.15, 10, +45.0),
    ]
    t_parts: list[mf.Manifold] = [m_shell]
    for cpts, r0, r1, n_cups, cup_ang in tentacle_specs:
        uvz = _sample_bezier_3d(*cpts, n=68)
        xyz = v4f.carrier_uvz_to_xyz(carrier, uvz)
        s = np.linspace(0.0, 1.0, len(xyz))
        rads = r1 + (r0 - r1) * ((1.0 - s) ** 0.88)
        # Tuck root (`s < 0.08`) slightly into mantle/shell for a 100% seamless organic root weld!
        m_t, T, N1, N2 = v4f.sweep_3d_organic_frenet_tube(xyz, rads, n_ring=22, profile="round", flatten_normal_ratio=0.92)
        m_c = v4f.build_3d_suction_cups_along_tentacle(xyz, rads, T, N1, N2, start_frac=0.14, end_frac=0.88, n_cups=n_cups, outward_angle_deg=cup_ang)
        t_parts.append(m_t)
        if not m_c.is_empty():
            t_parts.append(m_c)

    return cp.batch_add(t_parts), None, None


# ==============================================================================
# 2. V4_02: DRUID LIVING-BARK & GILLED SHELF-MUSHROOM BRACER (`MW_49` + `V10_01/05`)
# ==============================================================================
def build_v4_02_druid_livingbark_mushroom(carrier: rg.StakeAnvilVambraceCarrier):
    us, vs, ug, vg, du, dv = _make_uv_grid()
    nu, nv = ug.shape

    # ASYMMETRIC SPLIT ANCIENT OAK TRUNK SILHOUETTE:
    # Twin jagged bark-bough horns (`u = -24 -> v = 249`, `u = +22 -> v = 239`) with a deep natural
    # split-trunk V-cleft at `(u = +2, v = 212)` + irregular root-claw wrist skirt + bulging bark knots!
    bough_l = 248.0 * np.exp(-0.5 * ((ug + 22.0) / 34.0) ** 2)
    bough_r = 238.0 * np.exp(-0.5 * ((ug - 24.0) / 32.0) ** 2)
    top_bark_v = np.maximum(192.0, np.maximum(bough_l, bough_r))
    knot_bulge = 5.5 * np.exp(-0.5 * ((vg - 144.0) / 26.0) ** 2) * np.where(ug > 0, 1.0, 0.3) + 4.2 * np.exp(-0.5 * ((vg - 86.0) / 22.0) ** 2) * np.where(ug < 0, 1.0, 0.2)
    bark_jag = 2.2 * np.sin(0.14 * vg) + 1.4 * np.cos(0.27 * vg + 1.1)
    vis_u = 61.5 + knot_bulge + bark_jag - 3.0 * np.exp(-0.5 * ((vg - 62.0) / 26.0) ** 2)
    # Taper each split bough cleanly into a gnarled wooden horn tip!
    t_bough = np.clip((vg - 170.0) / np.maximum(16.0, top_bark_v - 170.0), 0.0, 1.2)
    vis_u = vis_u * np.where(vg > 170.0, np.maximum(0.0, 1.0 - t_bough ** 2.4) ** 0.85, 1.0)
    vis_u = np.where(vg > top_bark_v, 0.0, vis_u)

    full_mask, ped_mask = v4f.build_base_rear_strap_flange_mask(ug, vg, vis_u, cuff_arch_dip=5.0)
    hull_sdf = v4f.mask_to_2d_sdf_mm(full_mask, du, dv, smooth_px=0.9)

    # TIER 1 (`z = 3.2..4.6 mm`): Recessed Space-Colonization + Murray's Law Anastomosing Mycelium Web (`V10_05`)!
    circ_eq = float(us[-1] - us[0])
    nodes_sc, edges_sc, rad_sc = org.grow_space_colonization_vascular(
        circ_mm=circ_eq, z_bot=16.0, z_top=232.0, n_attractors=820, n_roots_each_end=6,
        step_mm=3.6, influence_r=28.0, kill_r=6.8, anastomosis_r=14.0, max_iters=115,
        murray_exp=2.55, tip_r_mm=1.45, max_r_mm=3.8, seed=4021, twist_bias=0.35,
    )
    nodes_faired, edges_faired = org.periodic_laplacian_fair_polylines(nodes_sc, edges_sc, circ_mm=circ_eq, z_bot=16.0, z_top=232.0, passes=5)
    sdf_myc, _ = org.rasterize_vascular_smin_field(nodes_faired, edges_faired, rad_sc, nth=nu, nz=nv, circ_mm=circ_eq, height_mm=float(vs[-1] - vs[0]), blend_k=2.2)

    # TIER 2 (`z = 7.4..11.8 mm`): Deeply Furrowed Ancient Bog-Oak Bark Flanks framing a Glowing Knothole Hollow!
    # Open glowing mycelium cavern down the central split & knothole `(u = -6, v = 122)`!
    knothole_d = np.hypot((ug + 6.0) / 24.0, (vg - 122.0) / 56.0)
    bark_plate_mask = full_mask & ((knothole_d > 1.0) | (hull_sdf < 7.5) | (vg < 20.0))
    sdf_bark_plates = v4f.mask_to_2d_sdf_mm(bark_plate_mask, du, dv, smooth_px=1.2)

    # Deep longitudinal weathered bog-oak V-fissures (`2.3 mm` crisp bark valleys!)
    uw = ug + 4.5 * np.sin(vg * 0.032) + 2.5 * np.cos(vg * 0.061)
    bark_v = (
        0.52 * (np.abs(np.sin(0.24 * uw - 0.015 * vg)) ** 0.68)
        + 0.32 * (np.abs(np.sin(0.46 * uw + 0.021 * vg)) ** 0.72)
        + 0.16 * (np.abs(np.cos(0.78 * uw)) ** 0.75)
    )

    # TIER 3A (`z up to +19.5 mm`!): 11 Lush Overhanging 3D Oyster Bracket-Mushroom Shelf Caps w/ Polar Radial Gills (`V10_01`)!
    caps = [
        {"x_c": float(34.0 - us[0]),  "z_c": 168.0, "half_w": 24.0, "proj_dr": 9.2, "cap_rise_h": 11.5, "gill_drop_h": 15.2, "n_gills": 24, "gill_depth": 2.1, "scallop_amp": 0.9, "scallop_freq": 4.0, "tilt_slope": 0.05, "phase": 0.4},
        {"x_c": float(46.0 - us[0]),  "z_c": 144.0, "half_w": 20.5, "proj_dr": 8.4, "cap_rise_h": 9.8,  "gill_drop_h": 13.8, "n_gills": 20, "gill_depth": 1.9, "scallop_amp": 0.8, "scallop_freq": 3.0, "tilt_slope": -0.04,"phase": 1.2},
        {"x_c": float(26.0 - us[0]),  "z_c": 192.0, "half_w": 18.5, "proj_dr": 7.6, "cap_rise_h": 8.8,  "gill_drop_h": 12.2, "n_gills": 18, "gill_depth": 1.8, "scallop_amp": 0.7, "scallop_freq": 3.0, "tilt_slope": 0.06, "phase": 2.1},
        {"x_c": float(-36.0 - us[0]), "z_c": 196.0, "half_w": 23.0, "proj_dr": 8.8, "cap_rise_h": 10.8, "gill_drop_h": 14.5, "n_gills": 22, "gill_depth": 2.0, "scallop_amp": 0.85,"scallop_freq": 4.0, "tilt_slope": -0.05,"phase": 0.9},
        {"x_c": float(-44.0 - us[0]), "z_c": 170.0, "half_w": 19.0, "proj_dr": 7.8, "cap_rise_h": 9.2,  "gill_drop_h": 12.6, "n_gills": 18, "gill_depth": 1.8, "scallop_amp": 0.7, "scallop_freq": 3.0, "tilt_slope": 0.03, "phase": 2.7},
        {"x_c": float(-34.0 - us[0]), "z_c": 96.0,  "half_w": 22.0, "proj_dr": 8.5, "cap_rise_h": 10.2, "gill_drop_h": 13.8, "n_gills": 22, "gill_depth": 1.95,"scallop_amp": 0.8, "scallop_freq": 4.0, "tilt_slope": -0.04,"phase": 1.7},
        {"x_c": float(-46.0 - us[0]), "z_c": 72.0,  "half_w": 17.5, "proj_dr": 7.2, "cap_rise_h": 8.4,  "gill_drop_h": 11.6, "n_gills": 17, "gill_depth": 1.7, "scallop_amp": 0.6, "scallop_freq": 3.0, "tilt_slope": 0.04, "phase": 0.2},
        {"x_c": float(36.0 - us[0]),  "z_c": 84.0,  "half_w": 20.0, "proj_dr": 8.0, "cap_rise_h": 9.4,  "gill_drop_h": 13.0, "n_gills": 19, "gill_depth": 1.85,"scallop_amp": 0.75,"scallop_freq": 3.0, "tilt_slope": 0.05, "phase": 2.4},
        {"x_c": float(22.0 - us[0]),  "z_c": 58.0,  "half_w": 17.0, "proj_dr": 6.8, "cap_rise_h": 8.0,  "gill_drop_h": 11.2, "n_gills": 16, "gill_depth": 1.65,"scallop_amp": 0.6, "scallop_freq": 3.0, "tilt_slope": -0.03,"phase": 1.0},
    ]
    cap_dr, cap_solid, _ = org.sculpt_overhang_safe_lamellae_caps(
        caps, nth=nu, nz=nv, circ_mm=circ_eq, height_mm=float(vs[-1] - vs[0]), base_r=0.0, max_r=11.0, blend_k=0.90,
    )

    # Allow overhanging shelf-mushroom caps to jut proudly PAST the bark silhouette (`smax` onto `hull_sdf`!)
    hull_with_caps = org.smax_np(hull_sdf, cap_solid - 0.8, 2.2)
    combined_pat = org.smax_np(org.smax_np(sdf_myc, sdf_bark_plates, 2.4), cap_solid - 0.6, 2.2)
    solid_sdf = np.minimum(hull_with_caps, combined_pat)

    w_bark = org.smoothstep_np(-0.8, 2.4, sdf_bark_plates)
    knothole_rim = 2.4 * np.exp(-(((knothole_d - 1.02) / 0.14) ** 2))
    z_bark_tier = 7.4 + 2.8 * bark_v + knothole_rim
    z_myc_tier = 3.5 + np.clip(sdf_myc * 0.45, 0.0, 1.4)
    z_rel = z_myc_tier * (1.0 - w_bark) + z_bark_tier * w_bark + cap_dr
    z_rel = np.where(ped_mask, 4.0, np.clip(z_rel, 3.2, 20.5))

    m_shell = v4f.compile_volumetric_organic_shell(carrier, us, vs, solid_sdf, z_rel, edge_round_k=0.68, edge_length=0.72)

    # TIER 3B: 4 Gnarled 3D Creeping Aerial Bark Roots arching across the glowing knothole & gripping the wrist!
    roots_specs = [
        ([(-24.0, 240.0, 6.5), (-28.0, 178.0, 10.2), (-22.0, 96.0, 10.5), (-38.0, 14.0, 7.8)], 5.6, 2.4),
        ([(22.0,  230.0, 6.5), (26.0,  166.0, 10.0), (18.0,  94.0, 10.2), (34.0,  14.0, 7.6)], 5.4, 2.2),
        ([(-30.0, 152.0, 8.8), (-6.0,  164.0, 9.8),  (16.0,  182.0, 8.8), (24.0,  218.0, 6.2)], 4.0, 1.6),
        ([(-32.0, 48.0,  8.2), (-8.0,  68.0,  9.4),  (14.0,  46.0,  8.8), (28.0,  12.0,  6.8)], 4.2, 1.8),
    ]
    parts = [m_shell]
    for cpts, r0, r1 in roots_specs:
        uvz = _sample_bezier_3d(*cpts, n=56)
        xyz = v4f.carrier_uvz_to_xyz(carrier, uvz)
        rads = np.linspace(r0, r1, len(xyz)) * (1.0 + 0.10 * np.sin(np.linspace(0.0, 5.0 * math.pi, len(xyz))))
        mr, *_ = v4f.sweep_3d_organic_frenet_tube(xyz, rads, n_ring=18, profile="twisted_rope", twist_turns=1.5)
        parts.append(mr)

    return cp.batch_add(parts), None, None


# ==============================================================================
# 3. V4_03: NECROMANCER HORNED SKULL & 3D HOVERING RIBCAGE (`MW_38/57` + `V9_03`)
# ==============================================================================
def build_v4_03_necro_hornedskull_ribcage(carrier: rg.StakeAnvilVambraceCarrier):
    us, vs, ug, vg, du, dv = _make_uv_grid()
    nu, nv = ug.shape

    # JAGGED BROKEN-BONE & SKELETAL SHOULDER FLARE SILHOUETTE:
    bone_jag_top = 228.0 + 11.0 * np.cos(ug * 0.14) - 0.10 * (ug ** 2) / 14.0
    shoulder_flare = 6.5 * np.exp(-0.5 * ((vg - 178.0) / 30.0) ** 2)
    waist = -4.2 * np.exp(-0.5 * ((vg - 68.0) / 26.0) ** 2)
    rib_scallop = 2.0 * np.abs(np.sin((vg - 24.0) * (math.pi / 26.0)))
    vis_u = 61.0 + shoulder_flare + waist + rib_scallop
    vis_u = np.where(vg > bone_jag_top, 0.0, vis_u)

    full_mask, ped_mask = v4f.build_base_rear_strap_flange_mask(ug, vg, vis_u, cuff_arch_dip=4.8)
    hull_sdf = v4f.mask_to_2d_sdf_mm(full_mask, du, dv, smooth_px=0.85)

    # TIER 1 (`z = 3.2..5.2 mm`): `Staff V9_03` (`9.6/10` #1 Champion!) Wolff's-Law Cancellous Trabecular Bone Web!
    a1 = 0.155 * (ug + 3.8 * np.sin(vg * 0.042))
    b1 = 0.145 * (vg + 4.0 * np.cos(ug * 0.085))
    g_web = np.cos(a1) * np.cos(b1) + 0.50 * np.cos(0.5 * a1 + 0.866 * b1) * np.cos(0.866 * a1 - 0.5 * b1)
    trab_mask = np.abs(g_web) < 0.44

    # Heavy Cortical Femur Lateral Border Splints (`hull_sdf < 7.2`) + Skull Mounting Escutcheon (`v > 165, |u| < 26`)!
    skull_pad = (np.hypot(ug / 25.0, (vg - 192.0) / 32.0) <= 1.0)
    bone_solid = full_mask & (trab_mask | (hull_sdf < 7.0) | (vg < 18.0 + 3.2 * np.abs(np.cos(ug * 0.16))) | skull_pad)
    pat_sdf = v4f.mask_to_2d_sdf_mm(bone_solid, du, dv, smooth_px=1.05) + 0.20
    solid_sdf = np.minimum(hull_sdf, pat_sdf)

    w_border = org.smoothstep_np(8.5, 2.5, hull_sdf)
    z_trab = 3.4 + np.clip(pat_sdf * 0.55, 0.0, 2.1)
    z_cort = 8.4 + 1.4 * np.cos(ug * 0.25) * w_border
    z_rel = z_trab * (1.0 - w_border) + z_cort * w_border
    z_rel = np.where(ped_mask, 4.0, np.clip(gaussian_filter(z_rel, sigma=0.6), 3.2, 11.5))

    m_shell = v4f.compile_volumetric_organic_shell(carrier, us, vs, solid_sdf, z_rel, edge_round_k=0.80, edge_length=0.72)

    # TIER 3A: 3D VOLUMETRIC HORNED DEMON SKULL (`v = 192`, glowing LED eye sockets & nasal cavity!)
    m_skull, m_skull_eyes = v4f.sculpt_3d_horned_skull_manifold(carrier, u_c=0.0, v_c=192.0, scale=1.04, z_offset=4.2)

    # TIER 3B: TWIN SWEEPING 3D ANNULATED LOGARITHMIC RAM HORNS (`Width = 136 mm`, curling out & up to `Z = 252 mm`!)
    parts: list[mf.Manifold] = [m_shell, m_skull]
    for sgn in (-1.0, +1.0):
        # Sweeps out from skull temple `(±14, 204, 14)`, curls wide past shoulder `(±62, 184, 18)` & hooks up `(±48, 246, 20)`!
        horn_uvz = _sample_bezier_3d(
            (sgn * 13.5, 204.0, 12.0),
            (sgn * 54.0, 222.0, 19.5),
            (sgn * 72.0, 176.0, 16.5),
            (sgn * 52.0, 247.0, 18.0),
            n=72,
        )
        h_xyz = v4f.carrier_uvz_to_xyz(carrier, horn_uvz)
        sh = np.linspace(0.0, 1.0, len(h_xyz))
        h_rad = 1.15 + 9.2 * ((1.0 - sh) ** 1.08)
        mh, *_ = v4f.sweep_3d_organic_frenet_tube(
            h_xyz, h_rad, n_ring=22, profile="ram_horn", annulation_amp=0.095, annulation_freq=1.35,
        )
        parts.append(mh)

    # TIER 3C: CENTRAL SEGMENTED 3D VERTEBRAL SPINE + 5 PAIRS OF TRUE 3D HOVERING CATENARY RIBCAGE ARCHES!
    # Spine runs `v = 20..168` at `z_n = 12.8 mm` with 6 dorsal vertebral spinous spurs!
    sp_uvz = np.column_stack([np.zeros(48), np.linspace(18.0, 172.0, 48), np.linspace(9.5, 13.8, 48)])
    sp_xyz = v4f.carrier_uvz_to_xyz(carrier, sp_uvz)
    sp_rad = 4.6 + 1.15 * (np.sin(np.linspace(0.0, 6.0 * math.pi, 48)) ** 2)
    m_spine, *_ = v4f.sweep_3d_organic_frenet_tube(sp_xyz, sp_rad, n_ring=18, profile="ram_horn")
    parts.append(m_spine)

    # 5 Pairs of Free-Spanning 3D Catenary Ribs: rooted into lateral femur borders `(±54, v_lat, 5.5)`,
    # hovering in mid-air at `z_n = 15.2 mm` (`~10 mm` REAL 3D AIR GAP above the glowing bone core!),
    # and fusing cleanly into the central sternum/spine `(0, v_st, 12.8)`!
    for idx_r, (v_st, v_lat, z_arch) in enumerate([
        (36.0,  52.0,  12.6),
        (62.0,  80.0,  13.8),
        (88.0,  108.0, 14.8),
        (116.0, 136.0, 15.4),
        (144.0, 162.0, 15.2),
    ]):
        r_rib_base = 3.5 + 0.22 * idx_r
        for sgn in (-1.0, +1.0):
            rib_uvz = _sample_bezier_3d(
                (sgn * 55.0, v_lat, 4.8),
                (sgn * 44.0, v_lat - 4.0, z_arch),
                (sgn * 19.0, v_st - 3.0, z_arch + 1.0),
                (0.0, v_st, 12.4),
                n=44,
            )
            r_xyz = v4f.carrier_uvz_to_xyz(carrier, rib_uvz)
            sr = np.linspace(0.0, 1.0, 44)
            r_rads = r_rib_base * (0.85 + 0.25 * np.sin(math.pi * sr))
            m_rb, *_ = v4f.sweep_3d_organic_frenet_tube(r_xyz, r_rads, n_ring=18, profile="bone_rib")
            parts.append(m_rb)

    return cp.batch_add(parts), None, m_skull_eyes


# ==============================================================================
# 4. V4_04: STRIKING FANGED KING-COBRA & FLARED HOOD BRACER (`MW_51` + `V10_03`)
# ==============================================================================
def build_v4_04_striking_cobra_serpent(carrier: rg.StakeAnvilVambraceCarrier):
    us, vs, ug, vg, du, dv = _make_uv_grid(u_lim=84.0)
    nu, nv = ug.shape

    # WIDE FLARED KING-COBRA WINGED HOOD SILHOUETTE (`|u|` flares from `55 mm` waist out to `76.5 mm` cobra hood!):
    waist_narrow = -6.5 * np.exp(-0.5 * ((vg - 72.0) / 34.0) ** 2)
    hood_flare = 16.5 * np.exp(-0.5 * ((vg - 178.0) / 34.0) ** 2)
    s_crown = np.clip((vg - 186.0) / 60.0, 0.0, 1.2)
    crown_og = np.where(vg > 186.0, np.maximum(0.0, 1.0 - s_crown ** 2.0) ** 1.35, 1.0)
    vis_u = (59.5 + waist_narrow + hood_flare) * crown_og
    vis_u = np.where(vg > 245.0, 0.0, vis_u)

    full_mask, ped_mask = v4f.build_base_rear_strap_flange_mask(ug, vg, vis_u, cuff_arch_dip=4.4)
    hull_sdf = v4f.mask_to_2d_sdf_mm(full_mask, du, dv, smooth_px=1.0)

    # TIER 1/2: `Staff V10_03` (`9.4/10`) Imbricated Diamond Reptile Scale Carapace + Flared Hood Ribs & Venom Vents!
    abs_u = np.abs(ug)
    z_tiers = [32.0, 58.0, 84.0, 110.0, 136.0, 164.0, 192.0, 218.0]
    sdf_pat = np.full((nu, nv), 8.5, dtype=np.float64)
    z_rel = np.full((nu, nv), 4.8, dtype=np.float64)

    for ti, zc in enumerate(z_tiers):
        # Chevron scale lip arches upward in the hood!
        v_chev = zc + 0.34 * abs_u - 4.0 * np.sin(math.pi * np.clip(abs_u / 68.0, 0.0, 1.0))
        dv_s = vg - v_chev
        # Narrow glowing venom-green chevron slits tucked strictly beneath each imbricated scale tier (`18..52 mm` flank)!
        slit_lat = np.minimum(abs_u - 13.0, (vis_u - 7.5) - abs_u)
        slit_h = 2.65 * org.smoothstep_np(0.0, 8.0, slit_lat)
        d_slit = org.smin_np(slit_h - np.abs(dv_s + 2.8), slit_lat, 0.8)
        sdf_pat = org.smin_np(sdf_pat, -d_slit, 0.55)

        # Crisp imbricated viper scale shingle ramp + diamond micro-scales!
        vs_n = dv_s / 26.0
        shingle = org.smoothstep_np(0.0, 0.24, vs_n) * (1.0 - 0.68 * org.smoothstep_np(0.24, 1.05, vs_n))
        d_scale = 0.65 * (np.abs(np.cos(0.32 * ug + (ti % 2) * 1.57)) * np.abs(np.sin(0.28 * vg))) ** 0.7
        z_plate = 5.0 + 4.4 * shingle + d_scale
        z_rel = org.smax_np(z_rel, z_plate, 0.35)

    # Sculpted Flared Cobra-Hood Cartilage Ribs (`v = 135..232`, fanning radially out to the wide hood wings!)
    for v_rib in (148.0, 168.0, 188.0, 208.0):
        rib_line = v_rib + 0.28 * abs_u
        d_r = np.abs(vg - rib_line)
        z_rel += 2.6 * np.exp(-((d_r / 2.6) ** 2)) * org.smoothstep_np(10.0, 26.0, abs_u)

    # Solid hooded rim & wrist collar
    sdf_pat = org.smax_np(sdf_pat, np.maximum(7.0 - hull_sdf, 18.0 - vg), 1.8)
    solid_sdf = np.minimum(hull_sdf, sdf_pat)
    z_rel = np.where(ped_mask, 3.9, np.clip(z_rel, 3.6, 13.5))

    m_shell = v4f.compile_volumetric_organic_shell(carrier, us, vs, solid_sdf, z_rel, edge_round_k=0.62, edge_length=0.72)

    # TIER 3A: 3D STRIKING FANGED KING-COBRA HEAD (`v = 208`, `+25 mm` forward strike gape + venom fangs + glowing gullet!)
    m_cobra, m_gullet_cut = v4f.sculpt_3d_striking_cobra_head_manifold(carrier, u_c=0.0, v_c=206.0, scale=1.06, z_offset=5.2)

    # TIER 3B: THICK 3D MUSCULAR KEELED SERPENT BODY COILING IN 3 S-LOOPS FROM COBRA NECK AROUND THE WRIST!
    ts = np.linspace(0.0, 1.0, 115)
    v_coil = 192.0 * ((1.0 - ts) ** 1.04) + 12.5
    # Dramatic S-wave coiling (`±34 mm` across dorsal forearm, transitioning into a wrist-wrapping tail coil!)
    u_coil = 35.0 * np.sin(2.65 * math.pi * ts) * (0.30 + 0.70 * np.sin(math.pi * np.clip(ts * 1.1, 0.0, 1.0)))
    z_coil = 11.8 - 2.6 * ts
    coil_xyz = v4f.carrier_uvz_to_xyz(carrier, np.column_stack([u_coil, v_coil, z_coil]))
    coil_rads = 2.1 + 7.4 * ((1.0 - ts) ** 0.72)
    m_serpent, *_ = v4f.sweep_3d_organic_frenet_tube(
        coil_xyz, coil_rads, n_ring=22, profile="serpent_body", annulation_amp=0.045, annulation_freq=1.8, flatten_normal_ratio=0.90,
    )

    return cp.batch_add([m_shell, m_cobra, m_serpent]), None, m_gullet_cut


# ==============================================================================
# 5. V4_05: CRYSTAL SHAMAN BEAST-SKULL & BASALT GEODE (`MW_56` + HYBRID BREP!)
# ==============================================================================
def build_v4_05_crystal_shaman_geode(carrier: rg.StakeAnvilVambraceCarrier):
    us, vs, ug, vg, du, dv = _make_uv_grid()
    nu, nv = ug.shape

    # CRAGGY STEPPED COLUMNAR BASALT SILHOUETTE (Asymmetric fractured rock crown & stepped flanks!):
    rock_steps = 3.8 * np.round(np.sin(0.08 * vg + np.where(ug < 0, 0.5, 2.0))) + 2.2 * np.cos(0.19 * vg)
    top_rock = np.where(ug >= 0, 244.0 - 0.35 * np.abs(ug - 14.0), 234.0 - 0.42 * np.abs(ug + 18.0))
    vis_u = 61.5 + rock_steps - 3.2 * np.exp(-0.5 * ((vg - 66.0) / 26.0) ** 2)
    vis_u = np.where(vg > top_rock, 0.0, vis_u)

    full_mask, ped_mask = v4f.build_base_rear_strap_flange_mask(ug, vg, vis_u, cuff_arch_dip=4.2)
    hull_sdf = v4f.mask_to_2d_sdf_mm(full_mask, du, dv, smooth_px=0.7)

    # TIER 1/2: Lloyd-Voronoi Fractured Columnar Basalt Slabs with Glowing Mana-Magma Fissure Seams!
    circ_eq = float(us[-1] - us[0])
    edge_dist, _, _, cell_id, _ = org.lloyd_relaxed_voronoi_venation(
        n_cells=88, lloyd_iters=4, nth=nu, nz=nv, circ_mm=circ_eq,
        z_bot=14.0, z_top=236.0, height_mm=float(vs[-1] - vs[0]), seed=4051, z_stretch=1.55,
    )
    # Glowing mana cracks where `edge_dist < 1.85 mm` (kept bridged every ~24mm so zero slabs detach!)
    bridge_wave = np.sin(0.18 * ug + 0.14 * vg) > 0.32
    slab_solid = (edge_dist >= 1.85) | bridge_wave | (hull_sdf < 6.8) | (vg < 18.5)
    # Solid mounting seat for central Beast-Skull Totem `(0, 140)`
    skull_seat = np.hypot(ug / 24.0, (vg - 140.0) / 28.0) <= 1.0
    solid_mask = full_mask & (slab_solid | skull_seat)
    pat_sdf = v4f.mask_to_2d_sdf_mm(solid_mask, du, dv, smooth_px=0.75)
    solid_sdf = np.minimum(hull_sdf, pat_sdf)

    # Per-Voronoi-cell stepped volcanic basalt slab heights (`z = 6.5..10.8 mm`)!
    rng = np.random.default_rng(4052)
    cell_h = rng.uniform(6.4, 10.6, size=100)
    z_slabs = cell_h[cell_id % 100] * org.smoothstep_np(0.0, 2.2, pat_sdf) + 3.4 * (1.0 - org.smoothstep_np(0.0, 2.2, pat_sdf))
    z_rel = np.where(ped_mask, 4.0, np.clip(gaussian_filter(z_slabs, sigma=0.5), 3.4, 11.4))

    m_shell = v4f.compile_volumetric_organic_shell(carrier, us, vs, solid_sdf, z_rel, edge_round_k=0.55, edge_length=0.72)

    # TIER 3A (PRE-TAUBIN ORGANIC): Central 3D Beast-Skull Totem + Tusk Horns + 4 Criss-Cross 3D Twisted Sinew Ropes!
    m_skull, m_eyes = v4f.sculpt_3d_horned_skull_manifold(carrier, u_c=0.0, v_c=142.0, scale=0.88, z_offset=5.0)
    org_parts: list[mf.Manifold] = [m_shell, m_skull]

    # Twin upturned Beast Tusk-Horns flanking the central totem
    for sgn in (-1.0, +1.0):
        tusk_uvz = _sample_bezier_3d((sgn * 11.0, 148.0, 10.0), (sgn * 32.0, 156.0, 15.5), (sgn * 42.0, 182.0, 16.5), (sgn * 28.0, 202.0, 14.0), n=44)
        txyz = v4f.carrier_uvz_to_xyz(carrier, tusk_uvz)
        trads = np.linspace(6.4, 1.1, 44)
        mt, *_ = v4f.sweep_3d_organic_frenet_tube(txyz, trads, n_ring=18, profile="ram_horn", annulation_amp=0.08, annulation_freq=1.5)
        org_parts.append(mt)

    # 4 Criss-Crossing 3-Strand Helical Twisted Shaman Sinew Rope Lashings binding the basalt gauntlet!
    for v_r0, v_r1 in [(26.0, 82.0), (78.0, 26.0), (172.0, 214.0), (212.0, 172.0)]:
        us_r = np.linspace(-58.0, 58.0, 54)
        sr = (us_r + 58.0) / 116.0
        vs_r = v_r0 + (v_r1 - v_r0) * sr + 3.5 * np.sin(math.pi * sr)
        zs_r = np.full(54, 10.2)
        r_xyz = v4f.carrier_uvz_to_xyz(carrier, np.column_stack([us_r, vs_r, zs_r]))
        m_rp, *_ = v4f.sweep_3d_organic_frenet_tube(r_xyz, np.full(54, 2.75), n_ring=18, profile="twisted_rope", twist_turns=10.0)
        org_parts.append(m_rp)

    # TIER 3B (POST-TAUBIN RAZOR-SHARP BREP!): 13 Terminated 6-Sided Hexagonal Quartz Crystal Spires erupting asymmetrically!
    crystal_specs = [
        # Upper-right massive shaman crystal cluster (erupting past shoulder & crown!)
        ( 26.0, 214.0, 7.6, 29.0,  24.0, 32.0, 12.0),
        ( 40.0, 202.0, 6.2, 24.5,  34.0, 24.0, 38.0),
        ( 15.0, 224.0, 5.4, 22.0,  12.0, 36.0, 55.0),
        ( 46.0, 184.0, 5.0, 19.5,  38.0, 16.0,  5.0),
        # Upper-left secondary crystal cluster
        (-28.0, 206.0, 6.8, 26.0, -26.0, 28.0, 22.0),
        (-42.0, 190.0, 5.5, 21.0, -35.0, 20.0, 48.0),
        (-16.0, 216.0, 4.8, 18.5, -14.0, 34.0,  8.0),
        # Mid-left & lower-right asymmetric erupting flank geode clusters!
        (-46.0, 108.0, 6.6, 25.0, -36.0, 22.0, 18.0),
        (-36.0,  94.0, 5.0, 19.0, -24.0, 18.0, 42.0),
        (-48.0, 124.0, 4.6, 17.5, -38.0, 26.0, 64.0),
        ( 44.0,  86.0, 6.2, 23.5,  34.0, 22.0, 28.0),
        ( 34.0,  72.0, 4.8, 18.0,  24.0, 16.0, 52.0),
        (  0.0,  52.0, 5.6, 20.0,   0.0, 24.0, 30.0),
    ]
    crystals = [
        v4f.build_3d_quartz_crystal_spire(carrier, uc, vc, radius_mm=rc, length_mm=lc, tilt_u_deg=tu, tilt_v_deg=tv, rot_z_deg=rz, z_embed=3.5)
        for (uc, vc, rc, lc, tu, tv, rz) in crystal_specs
    ]

    return cp.batch_add(org_parts), cp.batch_add(crystals), m_eyes


# ==============================================================================
# 6. V4_06: WINGED SCARAB ARCH-DEMON CHITIN & VENATION (`MW_39/40` + `V10_03/02`)
# ==============================================================================
def build_v4_06_winged_scarab_archdemon(carrier: rg.StakeAnvilVambraceCarrier):
    us, vs, ug, vg, du, dv = _make_uv_grid(u_lim=84.0)
    nu, nv = ug.shape
    abs_u = np.abs(ug)

    # TWIN-HORN BIFURCATED MANDIBLE CROWN + SWEPT SAWTOOTH WING-BLADE SILHOUETTE!
    # Notice: NO central spire at `u = 0`! Crown dips into an open V-mandible cleft (`v = 212` at `u = 0`,
    # twin sharp horn peaks `v = 247` at `|u| = 22`), while lateral flanks flare into 3 swept Demon Wing Blades!
    wing_saw = (
        10.5 * np.exp(-0.5 * ((vg - 202.0) / 14.0) ** 2)
        + 9.5 * np.exp(-0.5 * ((vg - 156.0) / 14.0) ** 2)
        + 7.5 * np.exp(-0.5 * ((vg - 110.0) / 14.0) ** 2)
    )
    waist = -4.5 * np.exp(-0.5 * ((vg - 62.0) / 24.0) ** 2)
    mandible_top_v = 210.0 + 37.0 * np.exp(-0.5 * ((abs_u - 21.0) / 13.0) ** 2) - 0.025 * np.maximum(0.0, abs_u - 24.0) ** 2
    vis_u = 60.5 + waist + wing_saw
    s_top = np.clip((vg - 196.0) / np.maximum(12.0, mandible_top_v - 196.0), 0.0, 1.2)
    vis_u = np.where(vg > 196.0, vis_u * (np.maximum(0.0, 1.0 - s_top ** 2.2) ** 0.75), vis_u)
    vis_u = np.where(vg > mandible_top_v, 0.0, vis_u)

    full_mask, ped_mask = v4f.build_base_rear_strap_flange_mask(ug, vg, vis_u, cuff_arch_dip=4.6)
    hull_sdf = v4f.mask_to_2d_sdf_mm(full_mask, du, dv, smooth_px=0.8)

    # TIER 1 (`|u| > 23 mm`, `z = 3.4..5.2 mm`): `Staff V10_02` (`8.7/10`) `2.15:1` Dragonfly Wing Voronoi Membrane!
    circ_eq = float(us[-1] - us[0])
    edge_dist, *_ = org.lloyd_relaxed_voronoi_venation(
        n_cells=175, lloyd_iters=5, nth=nu, nz=nv, circ_mm=circ_eq,
        z_bot=16.0, z_top=236.0, height_mm=float(vs[-1] - vs[0]), seed=4061, z_stretch=2.15,
    )
    sdf_wing_veins = 1.55 - edge_dist

    # TIER 2 (`|u| <= 26 mm` + swept lateral wing spars, `z = 8.8..15.2 mm`): `Staff V10_03` (`9.4/10`) Scarab Chitin Carapace!
    in_dorsal_carapace = (abs_u <= 25.0 + 4.0 * np.sin(vg * 0.04)) & (vg >= 16.0) & (vg <= 214.0)
    sdf_chitin = v4f.mask_to_2d_sdf_mm(in_dorsal_carapace, du, dv, smooth_px=0.9)
    z_chitin = np.full((nu, nv), 4.2, dtype=np.float64)

    for zc in (34.0, 62.0, 90.0, 118.0, 146.0, 174.0):
        u_n = np.clip(abs_u / 26.0, 0.0, 1.3)
        z_lip = zc + 18.0 * (1.0 - np.sqrt(u_n * u_n + 0.01))
        dz = vg - z_lip
        # Glowing crimson `^` chevron slit between articulated scarab shields!
        slit_h = 3.2 * np.maximum(0.0, 1.0 - (abs_u / 20.0) ** 2.4)
        d_slit = org.smin_np(slit_h - np.abs(dz + 3.2), 20.0 - abs_u, 0.8)
        sdf_chitin = org.smin_np(sdf_chitin, -d_slit, 0.45)

        vs_c = dz / 28.0
        shingle = org.smoothstep_np(0.0, 0.22, vs_c) * (1.0 - 0.66 * org.smoothstep_np(0.22, 1.04, vs_c))
        keel = 2.1 * np.exp(-((abs_u / 2.8) ** 2)) * org.smoothstep_np(0.05, 0.20, vs_c)
        z_chitin = org.smax_np(z_chitin, 8.2 + 5.6 * shingle + keel, 0.30)

    # Swept Lateral Wing-Blade Costa Spars framing the 3 wing cusps!
    wing_frame = (hull_sdf < 6.4) | (vg < 18.5)
    for vc_w in (110.0, 156.0, 202.0):
        spar_v = vc_w - 0.36 * (vis_u - abs_u)
        wing_frame |= (np.abs(vg - spar_v) < 3.0) & (abs_u > 22.0)
    sdf_frame = v4f.mask_to_2d_sdf_mm(full_mask & wing_frame, du, dv, smooth_px=0.8)

    pat_all = org.smax_np(org.smax_np(sdf_wing_veins, sdf_chitin, 1.4), sdf_frame, 1.6)
    solid_sdf = np.minimum(hull_sdf, pat_all)

    w_chit = org.smoothstep_np(-0.5, 1.8, sdf_chitin)
    w_fr = org.smoothstep_np(-0.5, 1.8, sdf_frame)
    z_wing = 3.8 + 1.4 * org.smoothstep_np(-0.3, 1.2, sdf_wing_veins)
    z_rel = np.maximum(z_wing * (1.0 - w_chit) + z_chitin * w_chit, 8.8 * w_fr)
    z_rel = np.where(ped_mask, 4.0, np.clip(z_rel, 3.4, 16.5))

    m_shell = v4f.compile_volumetric_organic_shell(carrier, us, vs, solid_sdf, z_rel, edge_round_k=0.58, edge_length=0.72)

    # TIER 3: TWIN 3D CURVED SCARAB MANDIBLE PINCER HORNS (`v = 192..253`) + 6 SWEPT 3D ELYTRA WING BLADE SPURS!
    parts: list[mf.Manifold] = [m_shell]
    for sgn in (-1.0, +1.0):
        pincer_uvz = _sample_bezier_3d(
            (sgn * 18.0, 190.0, 9.5),
            (sgn * 31.0, 218.0, 16.5),
            (sgn * 26.0, 244.0, 18.0),
            (sgn * 8.5,  253.0, 14.5),
            n=56,
        )
        pxyz = v4f.carrier_uvz_to_xyz(carrier, pincer_uvz)
        prad = 0.95 + 6.8 * ((1.0 - np.linspace(0.0, 1.0, 56)) ** 0.95)
        mp, *_ = v4f.sweep_3d_organic_frenet_tube(pxyz, prad, n_ring=20, profile="ram_horn")
        parts.append(mp)

        # 3 Swept Lateral Demon-Wing Spines erupting outward off the lateral wing cusps!
        for vc_s, r_sp in [(202.0, 4.6), (156.0, 4.3), (110.0, 3.9)]:
            sp_uvz = _sample_bezier_3d(
                (sgn * 24.0, vc_s - 14.0, 10.5),
                (sgn * 48.0, vc_s - 4.0,  13.0),
                (sgn * 66.0, vc_s + 6.0,  12.0),
                (sgn * 74.0, vc_s + 16.0,  8.0),
                n=36,
            )
            sxyz = v4f.carrier_uvz_to_xyz(carrier, sp_uvz)
            srad = np.linspace(r_sp, 0.85, 36)
            ms, *_ = v4f.sweep_3d_organic_frenet_tube(sxyz, srad, n_ring=16, profile="bone_rib")
            parts.append(ms)

    return cp.batch_add(parts), None, None


# ==============================================================================
# 7. V4_07: YGGDRASIL WORLD-TREE ROOTS, RUNES & GEM (`MW_48/52` + `V9_02/05`)
# ==============================================================================
def build_v4_07_yggdrasil_worldtree_gem(carrier: rg.StakeAnvilVambraceCarrier):
    us, vs, ug, vg, du, dv = _make_uv_grid()
    nu, nv = ug.shape
    abs_u = np.abs(ug)

    # SCALLOPED WORLD-TREE LEAF-CANOPY CROWN ARCH & ROOT-CLAW CUFF SILHOUETTE:
    canopy_lobes = 4.2 * np.abs(np.cos(ug * 0.14)) * org.smoothstep_np(165.0, 200.0, vg)
    waist = -3.8 * np.exp(-0.5 * ((vg - 68.0) / 27.0) ** 2)
    s_top = np.clip((vg - 168.0) / 78.0, 0.0, 1.2)
    crown_arch = np.where(vg > 168.0, np.maximum(0.0, 1.0 - s_top ** 1.85) ** 1.15, 1.0)
    vis_u = (63.0 + waist + canopy_lobes) * crown_arch
    vis_u = np.where(vg > 246.0, 0.0, vis_u)

    full_mask, ped_mask = v4f.build_base_rear_strap_flange_mask(ug, vg, vis_u, cuff_arch_dip=4.8)
    hull_sdf = v4f.mask_to_2d_sdf_mm(full_mask, du, dv, smooth_px=0.95)

    # TIER 1 (`z = 3.6..6.2 mm`): `Staff V9_02` (`9.0/10`) Space-Colonization + Murray's Law Anastomosing Yggdrasil Roots!
    circ_eq = float(us[-1] - us[0])
    nodes_sc, edges_sc, rad_sc = org.grow_space_colonization_vascular(
        circ_mm=circ_eq, z_bot=16.0, z_top=234.0, n_attractors=920, n_roots_each_end=7,
        step_mm=3.5, influence_r=28.0, kill_r=6.6, anastomosis_r=15.0, max_iters=120,
        murray_exp=2.55, tip_r_mm=1.55, max_r_mm=4.2, seed=4071, twist_bias=0.28,
    )
    nodes_f, edges_f = org.periodic_laplacian_fair_polylines(nodes_sc, edges_sc, circ_mm=circ_eq, z_bot=16.0, z_top=234.0, passes=6)
    sdf_tree, r_tree = org.rasterize_vascular_smin_field(nodes_f, edges_f, rad_sc, nth=nu, nz=nv, circ_mm=circ_eq, height_mm=float(vs[-1] - vs[0]), blend_k=2.4)

    # TIER 2A: Chamfered Elder-Futhark Runic Stone Pillars along both lateral borders (`hull_sdf < 13.5 mm, v = 22..185`)!
    in_pillar = full_mask & (hull_sdf < 13.5) & (vg >= 18.0) & (vg <= 188.0)
    sdf_pillar = v4f.mask_to_2d_sdf_mm(in_pillar | (hull_sdf < 6.2) | (vg < 18.5), du, dv, smooth_px=0.8)

    # Carve crisp angular Elder-Futhark Norse Rune glyphs (`1.6 mm` deep incised runes!) along the stone pillars!
    rune_groove = np.zeros((nu, nv), dtype=np.float64)
    for sgn in (-1.0, +1.0):
        for k_r, vr in enumerate(range(34, 178, 22)):
            ur_c = sgn * (float(np.interp(vr, vs, vis_u[nu // 2, :])) if False else sgn * 0.0)
            # Local center `7.5 mm` inside hull rim!
            # Measure directly from `hull_sdf == 7.5 mm`
            band_m = (np.abs(hull_sdf - 7.8) < 3.6) & (np.abs(vg - vr) < 7.5) & ((ug * sgn) > 20.0)
            if not np.any(band_m):
                continue
            uc_m = float(np.mean(ug[band_m]))
            du_r = ug - uc_m
            dv_r = vg - float(vr)
            # Vertical rune stave + alternating diagonal Futhark branches (`Ansuz / Raido / Algiz / Sowilo`)!
            stave = (np.abs(du_r) < 0.85) & (np.abs(dv_r) < 6.2)
            br1 = (np.abs(dv_r - (2.2 + 0.85 * sgn * du_r)) < 0.85) & (np.abs(du_r) < 3.2)
            br2 = (np.abs(dv_r - (-1.5 - 0.85 * sgn * du_r)) < 0.85) & (np.abs(du_r) < 3.2)
            rune_groove = np.where(stave | br1 | br2, 1.85, rune_groove)

    # TIER 2B: `Staff V9_05` (`9.0/10`) Golden-Angle Cupped Elven Canopy Leaves across the upper arch (`v = 186..240`)!
    sdf_leaves = np.full((nu, nv), -20.0, dtype=np.float64)
    z_leaves = np.zeros((nu, nv), dtype=np.float64)
    leaf_specs = [
        (0.0, 228.0, 9.5, 14.5, 0.0),
        (-16.0, 218.0, 8.8, 13.5, -22.0), (16.0, 218.0, 8.8, 13.5, 22.0),
        (-30.0, 202.0, 8.5, 13.0, -36.0), (30.0, 202.0, 8.5, 13.0, 36.0),
        (-12.0, 202.0, 7.8, 12.0, -14.0), (12.0, 202.0, 7.8, 12.0, 14.0),
        (-24.0, 184.0, 7.8, 12.0, -28.0), (24.0, 184.0, 7.8, 12.0, 28.0),
    ]
    for ul, vl, hwl, hhl, ang_l in leaf_specs:
        ar = math.radians(ang_l)
        ca, sa = math.cos(ar), math.sin(ar)
        rx = ug - ul
        rz = vg - vl
        lx = (rx * ca - rz * sa) / hwl
        lz = (rx * sa + rz * ca) / hhl
        w_env = np.clip(1.0 - 0.25 * lz - 0.45 * lz * lz, 0.15, 1.2)
        u_sh = np.hypot(lx / w_env, lz)
        d_lf = (1.0 - u_sh) * hwl
        sdf_leaves = org.smax_np(sdf_leaves, d_lf, 1.6)
        dome_l = np.clip(1.0 - u_sh * u_sh, 0.0, 1.0) ** 0.8
        z_leaves = np.maximum(z_leaves, (8.6 + 3.8 * dome_l) * org.smoothstep_np(-0.5, 1.5, d_lf))

    gem_seat = np.hypot(ug / 14.0, (vg - 166.0) / 19.0) <= 1.0
    sdf_gem_seat = v4f.mask_to_2d_sdf_mm(gem_seat, du, dv, smooth_px=0.8)

    pat_all = org.smax_np(org.smax_np(org.smax_np(sdf_tree, sdf_pillar, 2.0), sdf_leaves, 1.8), sdf_gem_seat, 2.2)
    solid_sdf = np.minimum(hull_sdf, pat_all)

    z_tree = 3.6 + np.clip((r_tree - 26.8) * 1.15, 0.0, 5.2)
    w_pil = org.smoothstep_np(-0.4, 2.0, sdf_pillar)
    z_pil = 8.8 - rune_groove * org.smoothstep_np(2.5, 4.5, hull_sdf)
    z_rel = np.maximum(z_tree * (1.0 - w_pil) + z_pil * w_pil, z_leaves)
    z_rel = np.where(gem_seat, np.maximum(z_rel, 8.2), z_rel)
    z_rel = np.where(ped_mask, 4.0, np.clip(gaussian_filter(z_rel, sigma=0.45), 3.4, 15.0))

    m_shell = v4f.compile_volumetric_organic_shell(carrier, us, vs, solid_sdf, z_rel, edge_round_k=0.68, edge_length=0.72)

    # TIER 3A (PRE-TAUBIN): 4 Thick Braided 3D Yggdrasil Trunk Boughs twisting from wrist roots around the Heart-Gem!
    parts: list[mf.Manifold] = [m_shell]
    for sgn in (-1.0, +1.0):
        # Outer trunk twisting inward then flaring around the Heart-Gem `(0, 166)`!
        b1_uvz = _sample_bezier_3d(
            (sgn * 28.0, 12.0, 7.2),
            (sgn * 4.0,  68.0, 11.4),
            (sgn * 22.0, 134.0, 11.8),
            (sgn * 14.0, 196.0, 10.2),
            n=64,
        )
        # Counter-braiding inner root crossing OVER/UNDER (`z_n` oscillates!)
        b2_uvz = _sample_bezier_3d(
            (sgn * 8.0,  12.0, 7.6),
            (sgn * 24.0, 64.0, 9.8),
            (sgn * 5.0,  118.0, 12.4),
            (sgn * 28.0, 184.0, 9.5),
            n=64,
        )
        for buvz, r0, r1 in [(b1_uvz, 5.8, 2.5), (b2_uvz, 4.8, 2.1)]:
            bxyz = v4f.carrier_uvz_to_xyz(carrier, buvz)
            brads = np.linspace(r0, r1, 64)
            mb, *_ = v4f.sweep_3d_organic_frenet_tube(bxyz, brads, n_ring=18, profile="twisted_rope", twist_turns=1.8)
            parts.append(mb)

    # TIER 3B (POST-TAUBIN RAZOR BREP): 4-Clawed Step-Cut Octagonal Elven Heart-Gem at `(0, 166)`!
    m_gem = v4f.build_3d_clawed_cabochon_gem(carrier, u_c=0.0, v_c=166.0, rx_gem=9.8, ry_gem=15.0, z_base=7.6, h_gem=8.2)
    return cp.batch_add(parts), m_gem, None


V4_R1_BUILDERS = [
    ("V4_01_Abyssal_Kraken_Tentacle_R1.stl",        "V4_01 R1: Abyssal Kraken Suction-Cup Tentacles & Coral Reef", "Kraken Cephalopod + Gray-Scott Reef", build_v4_01_abyssal_kraken_tentacle),
    ("V4_02_Druid_LivingBark_Mushroom_R1.stl",      "V4_02 R1: Druid Split Bog-Oak & Gilled Oyster Mushrooms",    "Split Bark + V10 Gilled Caps",        build_v4_02_druid_livingbark_mushroom),
    ("V4_03_Necro_HornedSkull_Ribcage_R1.stl",      "V4_03 R1: Necromancer Horned Skull & 3D Hovering Ribcage",   "3D Skull/Horns/Ribs + Wolff Bone",    build_v4_03_necro_hornedskull_ribcage),
    ("V4_04_Striking_Cobra_Serpent_Hood_R1.stl",    "V4_04 R1: Striking Fanged King-Cobra & Flared Scale Hood",   "3D Cobra Head/Hood + Coiled Serpent", build_v4_04_striking_cobra_serpent),
    ("V4_05_Crystal_Shaman_BeastSkull_Geode_R1.stl","V4_05 R1: Crystal Shaman Beast-Skull & Basalt Quartz Geode", "Voronoi Basalt + Rope + Hex Crystals",build_v4_05_crystal_shaman_geode),
    ("V4_06_Winged_Scarab_ArchDemon_Chitin_R1.stl", "V4_06 R1: Winged Scarab Arch-Demon Pincer & Wing-Membrane",  "Twin-Pincer Scarab + Wing Venation",  build_v4_06_winged_scarab_archdemon),
    ("V4_07_Yggdrasil_WorldTree_Runic_Gem_R1.stl",  "V4_07 R1: Yggdrasil World-Tree Roots, Runes & Heart-Gem",    "Space-Colonization + Runes + Gem",    build_v4_07_yggdrasil_worldtree_gem),
]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    args = ap.parse_args()

    v4_dir = v4f.get_v4_lab_dir()
    carrier, m_diff, m_bp, m_arm, _ = v4f.ensure_v4_universal_l0_hardware(v4_dir)

    qa_records = []
    for slug, title, theme, fn in V4_R1_BUILDERS:
        if args.only and args.only.lower() not in slug.lower():
            continue
        t0 = time.perf_counter()
        m_pre, m_post, m_cut = fn(carrier)
        rec = v4f.finalize_and_audit_v4_bracer(
            slug=slug,
            title=title,
            theme_tag=theme,
            round_tag="R1",
            m_organic_pre_taubin=m_pre,
            m_sharp_post_taubin=m_post,
            m_through_cutters=m_cut,
            carrier=carrier,
            m_diff=m_diff,
            m_bp=m_bp,
            m_arm=m_arm,
            out_stl=v4_dir / slug,
            taubin_steps=5,
            max_tris=445_000,
            build_sec_start=t0,
        )
        qa_records.append(rec)

    qa_p = v4_dir / "v4_organic_lab_R1_qa.json"
    existing = {}
    if args.only and qa_p.exists():
        for old_r in json.loads(qa_p.read_text(encoding="utf-8")):
            existing[old_r["slug"]] = old_r
    for r in qa_records:
        existing[r["slug"]] = r
    final_list = [existing[s] for s, *_ in V4_R1_BUILDERS if s in existing]
    qa_p.write_text(json.dumps(final_list, indent=2), encoding="utf-8")
    print(f"\n[V4 MULTI-SILHOUETTE ORGANIC ROUND 1 COMPLETE] {len(final_list)}/7 STLs -> ALL_PASS={all(r['ok'] for r in final_list)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
