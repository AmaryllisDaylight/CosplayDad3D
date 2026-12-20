#!/usr/bin/env python3
"""
EmberCore V5 Unified Switch Lab — ROUND 2 (`V5_01_R2`..`V5_07_R2`, Default: `embercore_mode=False` SOLID!)
===========================================================================================================
Preserves all `V5_*_R1.stl` files 100% untouched and implements **Law 15 (`Mode-Adaptive Solid Armor
Substrates vs. Plugged Backlit Voronoi`)** + **Universal `C^2` Inner-Bore Mandrel Shave** + all 14 macro
sculptural upgrades from our `V5_R1` Dual Audit:

  1. `V5_01 R2` (Kraken): Deletes Voronoi "bathroom-tile" grid in solid mode -> 3 overlapping riveted
     sunken diving-bell / shipwreck armor lames + swirling abyssal wave ridges + 26 multi-scale barnacles!
  2. `V5_02 R2` (Druid): Smooths twisted bark facet chatter (`112` stations, `0.85` twist), tucks 3D
     woodland fern-fronds & 3 baby mushroom sprouts into upper-center heartwood pocket, silky inner bore!
  3. `V5_03 R2` (Necro): **100% DELETES `d_ped` capsule forehead/eyebrow pillows!** Sleek gaunt planar
     ZBrush cranium flowing straight into ram-horn roots + replaces trabecular sponge backing with solid
     hammered dark-iron & fractured cortical ossuary bone plates (`9–12 mm` deep undercut shadow behind ribs!).
  4. `V5_04 R2` (Cobra): **100% cures un-scaled neck "thumb-bulge" under chin** (`1.95 mm` scales & belly
     scutes start at `s = 0.0` inside jaw + 7 bold horizontal Ventral Cobra Throat Scute plates down hood!)
     + `0.45 mm` high-res scaled/spectacle Cobra Hood + 7 continuous shingled reptile-scale lower lames!
  5. `V5_05 R2` (Crystal Shaman): Replaces flat canyon floors with crystalline geode druzy micro-teeth +
     replaces round beast horn-pedicle spheres with sharp planar-beveled draconic temple bone plates!
  6. `V5_06 R2` (Winged Scarab): **Deletes Voronoi debris inside dorsal chevron slits** -> clean striated
     chitin accordion pleuron folds + 3 vaulted overlapping 3D elytra wing-armor lames + chased tergite lines!
  7. `V5_07 R2` (Yggdrasil): **Deletes spongy fine-vine flank backing** -> carved Nordic stave-church
     vertical ash planks & Celtic guilloche relief + 16-bead sculpted Celtic goldsmith gem bezel collar!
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
from scipy.ndimage import gaussian_filter

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
BLITZ_DIR = REPO_ROOT / "generators" / "viral_makerworld_suite"
for _p in (SCRIPT_DIR, BLITZ_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import build_embercore_v4_organic_lab_r1 as r1
import build_embercore_v4_organic_lab_r3 as r3
import build_embercore_v5_solid_lab_r1 as v5r1
import cap_primitives_lib as cp
from embercore_v3_engine import smoothstep
import embercore_v3_rule_grammar_forge as rg
import embercore_v4_organic_morphogenesis_forge as v4f
import embercore_v5_unified_switch_forge as v5f
import organic_morphogenesis_lib as org


# ==============================================================================
# R2 SPECIALIZED HERO & SOLID-SUBSTRATE SCULPTORS
# ==============================================================================
def sculpt_v5_r2_pillowfree_necro_skull(
    carrier: rg.StakeAnvilVambraceCarrier,
    u_c: float = 0.0,
    v_c: float = 194.0,
    scale: float = 1.13,
    z_offset: float = 5.4,
) -> tuple[mf.Manifold, mf.Manifold]:
    """
    100% PILLOW-FREE ZBRUSH PLANAR NECROMANCER CRANIUM (`V5_03 R2` CURE!):
      - ZERO `d_ped` protruding horizontal capsules above the eyebrows!
      - ZERO `sut_cor` horizontal forehead stitch line!
      - Instead, the gaunt planar-chiseled frontal bone widens naturally toward the upper temples
        (`w_temple = 1.12 + 0.24 * smoothstep(2, 16, y)`) so the razor V-scowl supraorbital rim sweeps
        cleanly up a flat-faceted bone forehead straight into the C-curled ram-horn roots!
    """
    smax = org.smax
    smin = org.smin

    def skull_clean_sdf(xs: float, ys: float, zs: float) -> float:
        x = xs / scale
        y = ys / scale
        z = zs / scale
        ax = abs(x)
        if ax > 29.0 or y < -35.0 or y > 28.0 or z < -5.5 or z > 28.0:
            return -10.0

        # 1. Gaunt Planar-Chiseled Cranial Vault flaring smoothly into flat-beveled upper horn temples!
        t_up = max(0.0, min(1.0, (y - 1.0) / 15.0))
        w_tem = 1.10 + 0.26 * (t_up * t_up * (3.0 - 2.0 * t_up))
        d_cran = 16.8 - math.sqrt((ax / w_tem) ** 2 + ((y - 9.2) / 1.08) ** 2 + ((z - 7.2) / 0.96) ** 2)
        # Hard planar ZBrush forehead & lateral temple bevel planes (`ZERO` round pillow!)
        d_plane_temple = 22.8 - (0.85 * ax - 0.18 * y + 0.49 * z)
        d_plane_fore = 24.4 - (0.24 * ax + 0.44 * y + 0.86 * z)
        d_cran = smin(smin(d_cran, -d_plane_temple, 0.7), -d_plane_fore, 0.75)

        # Deep temporal fossa hollow *below* `y = 6` behind the cheekbone arch!
        d_temp_cut = math.sqrt(((ax - 16.8) / 0.70) ** 2 + ((y - 0.8) / 0.95) ** 2 + ((z - 9.5) / 1.05) ** 2) - 5.6
        d_body = smin(d_cran, d_temp_cut, 0.95)

        # Crisp vertical jagged sagittal forehead crack ONLY (NO horizontal coronal crease!)
        if y > 2.0 and z > 10.0:
            sut_x = abs(x - 1.15 * math.sin(0.62 * y))
            if sut_x < 0.95:
                d_body -= (0.95 - sut_x) * 1.35

        # 2. Razor-Edged Planar V-Scowl Supraorbital Brow Rim (sharp overhang below, flush with forehead above!)
        yb = y - (-1.4 + 0.34 * ax)
        if -1.6 <= yb <= 4.2 and ax <= 15.2:
            bt = (1.0 - max(0.0, yb) / 4.2) * max(0.0, 1.0 - (ax / 15.4) ** 2.6)
            if yb < 0.0:
                bt *= max(0.0, 1.0 + yb / 1.6)
            if bt > 0.02:
                d_body = smax(d_body, min(1.35 * bt, (17.0 + 1.3 * bt) - z), 0.55)

        # 3. Continuous 2-Segment Swept Zygomatic Cheekbone Arch + Deep Gaunt Sub-Malar Hollow!
        d_zyg_1 = 2.95 - r3._seg_dist_3d(ax, y, z, 9.0, -6.2, 16.2, 17.6, -4.2, 13.5)
        d_zyg_2 = 2.55 - r3._seg_dist_3d(ax, y, z, 17.6, -4.2, 13.5, 16.5, 6.2, 10.2)
        d_body = smax(smax(d_body, d_zyg_1, 0.95), d_zyg_2, 0.95)

        d_gaunt = math.sqrt(((ax - 12.6) / 0.86) ** 2 + ((y + 12.6) / 0.90) ** 2 + ((z - 12.2) / 1.05) ** 2) - 5.1
        d_body = smin(d_body, d_gaunt, 0.85)

        # 4. Faceted Maxilla Alveolar Arch & Sharp Nasal Bone Bridge
        d_max = 10.2 - math.sqrt((ax / 0.98) ** 2 + ((y + 14.2) / 1.04) ** 2 + ((z - 12.0) / 1.22) ** 2)
        d_max = smin(d_max, -(0.65 * ax + 0.76 * z - 19.6), 0.65)
        d_nbridge = 2.45 - r3._seg_dist_3d(ax, y, z, 0.0, -0.5, 18.4, 0.0, -7.4, 19.5)
        d_body = smax(smax(d_body, d_max, 1.3), d_nbridge, 0.80)

        # 5. Bold Carved Alveolar Maxilla Teeth + Giant `13.8 mm` Demon Saber-Fangs!
        for tx_c, tz_c, t_len, tr0 in [(1.9, 17.8, 7.8, 1.88), (5.3, 16.8, 8.4, 1.98), (8.9, 15.0, 13.8, 2.90)]:
            tt = (-19.0 - y) / t_len
            if -0.22 <= tt <= 1.08:
                tc = max(0.0, min(1.0, tt))
                rt = tr0 * (1.0 - 0.82 * (tc ** 0.84))
                dt = rt - math.hypot(ax - tx_c, z - (tz_c - 1.8 * (tc ** 1.3)))
                if tt > 1.0:
                    dt = min(dt, (1.04 - tt) * t_len)
                d_body = smax(d_body, dt, 0.35)

        # Crisp Angular Trapezoidal Eye Orbits & Divided Piriform Nasal Aperture!
        ey_r = (y + 3.6) - 0.30 * (ax - 9.4)
        d_orb = (0.68 * math.sqrt(((ax - 9.4) / 1.18) ** 2 + (ey_r / 0.80) ** 2 + ((z - 16.2) / 2.4) ** 2)
                 + 0.32 * max(abs(ax - 9.4) / 1.18, abs(ey_r) / 0.80)) - 5.05
        nw = max(0.24, 0.56 - 0.08 * (y + 10.6))
        d_piri = math.sqrt(((ax - 1.45) / (3.9 * nw)) ** 2 + ((y + 10.8) / 4.8) ** 2 + ((z - 17.6) / 2.8) ** 2) - 2.75
        d_body = smin(smin(d_body, d_orb, 0.42), d_piri, 0.42)
        return min(d_body, z + 4.2) * scale

    m_raw = mf.Manifold.level_set(
        skull_clean_sdf,
        [-28.0 * scale, -34.0 * scale, -4.4 * scale, 28.0 * scale, 27.0 * scale, 26.5 * scale],
        0.40 * scale,
    )
    m_sk = org.taubin_fair_and_limit_tris(m_raw, taubin_steps=1, max_tris=98000)
    eye_l = mf.Manifold.cylinder(24.0 * scale, 3.4 * scale, 2.5 * scale, 18).scale([1.15, 0.78, 1.0]).translate([9.4 * scale, -3.6 * scale, -8.0 * scale])
    nose_l = mf.Manifold.cylinder(24.0 * scale, 1.6 * scale, 1.1 * scale, 14).scale([0.75, 1.35, 1.0]).translate([1.8 * scale, -10.8 * scale, -8.0 * scale])
    m_cut = eye_l + eye_l.mirror([1.0, 0.0, 0.0]) + nose_l + nose_l.mirror([1.0, 0.0, 0.0])
    return (
        v4f._orient_local_manifold_onto_carrier(m_sk, carrier, u_c, v_c, z_offset=z_offset, pitch_deg=5.0),
        v4f._orient_local_manifold_onto_carrier(m_cut, carrier, u_c, v_c, z_offset=z_offset, pitch_deg=5.0),
    )


def sweep_v5_full_throat_and_body_scaled_serpent(
    pts_xyz: np.ndarray,
    radii: np.ndarray,
    n_ring: int = 44,
    scale_rows_along_s: int = 58,
    scale_cols_around: int = 14,
    scale_depth_mm: float = 1.95,
) -> mf.Manifold:
    """
    R2 `V5_04` CURE (Deletes the smooth un-scaled "thumb-bulge" neck bend under the chin!):
      - Keeps `100%` full scale relief all the way up to `s = 0.0` (buried inside the Viper's lower jaw)!
      - Along the upper throat (`sn < 0.22`), places **broad transverse overlapping Ventral Cobra Throat
        Scute Plates** across the front-facing throat (`|phis| < 1.15`), transitioning smoothly into
        razor `45-deg` imbricated diamond dorsal scales & lateral belly scutes down the coiling body!
    """
    P_in = np.asarray(pts_xyz, dtype=np.float64)
    R_in = np.asarray(radii, dtype=np.float64)
    segs_in = np.linalg.norm(np.diff(P_in, axis=0), axis=1)
    cum_in = np.concatenate([[0.0], np.cumsum(segs_in)])
    tot_l = float(cum_in[-1])
    n_dense = max(180, scale_rows_along_s * 4)
    s_tar = np.linspace(0.0, tot_l, n_dense)
    P = np.column_stack([np.interp(s_tar, cum_in, P_in[:, k]) for k in range(3)])
    R = np.interp(s_tar, cum_in, R_in)

    dP = np.gradient(P, axis=0)
    T = dP / np.maximum(np.linalg.norm(dP, axis=1, keepdims=True), 1e-12)
    N1 = np.zeros_like(P)
    N2 = np.zeros_like(P)
    h0 = np.array([P[0, 0], P[0, 1] + 15.0, 0.0])
    n0 = h0 - np.dot(h0, T[0]) * T[0]
    N1[0] = n0 / max(float(np.linalg.norm(n0)), 1e-12)
    N2[0] = np.cross(T[0], N1[0])
    for i in range(1, n_dense):
        vr = np.cross(T[i - 1], T[i])
        sr = float(np.linalg.norm(vr))
        cr = float(np.clip(np.dot(T[i - 1], T[i]), -1.0, 1.0))
        if sr < 1e-8:
            N1[i] = N1[i - 1]
        else:
            ka = vr / sr
            N1[i] = N1[i - 1] * cr + np.cross(ka, N1[i - 1]) * sr + ka * np.dot(ka, N1[i - 1]) * (1.0 - cr)
            N1[i] -= np.dot(N1[i], T[i]) * T[i]
            N1[i] /= max(float(np.linalg.norm(N1[i])), 1e-12)
        N2[i] = np.cross(T[i], N1[i])

    phis = np.linspace(-math.pi, math.pi, n_ring, endpoint=False)
    cp_a, sp_a = np.cos(phis), np.sin(phis)
    rings: list[np.ndarray] = []
    for i in range(n_dense):
        rb = max(0.32, float(R[i]))
        sn = s_tar[i] / max(1.0, tot_l)
        # ZERO fade at `sn = 0`! Only fades at the thin `rb < 3.0 mm` tail whip tip!
        amp = scale_depth_mm * min(1.0, rb / 3.2)
        u_sc = scale_rows_along_s * sn
        v_sc = (scale_cols_around / (2.0 * math.pi)) * phis
        d1 = np.abs(np.sin(math.pi * (u_sc + v_sc)))
        d2 = np.abs(np.sin(math.pi * (u_sc - v_sc)))
        shingle_s = (u_sc * 2.0) % 1.0
        diamond_scale = ((d1 * d2) ** 0.50) * (0.38 + 0.62 * shingle_s)

        # Bold overlapping horizontal Ventral Cobra Throat Scute Plates right under the chin (`sn < 0.24`, front `cp_a > 0.2`)!
        throat_scute_band = float(1.0 - smoothstep((sn - 0.16) / 0.10)) * smoothstep((cp_a - 0.15) / 0.35)
        throat_saw = ((u_sc * 1.35) % 1.0)
        throat_scute = 1.25 * (0.25 + 0.75 * throat_saw) * (1.0 - 0.25 * (sp_a ** 2))

        vent_w = smoothstep((np.abs(phis) - 1.80) / 0.45)
        belly_scute = (abs(math.sin(math.pi * u_sc * 1.4)) ** 0.55)
        body_tex = diamond_scale * (1.0 - vent_w) + 0.90 * belly_scute * vent_w
        tex = amp * (throat_scute * throat_scute_band + body_tex * (1.0 - throat_scute_band))

        keel = 0.22 * rb * (np.maximum(0.0, cp_a) ** 2.4) * (1.0 - throat_scute_band)
        rn1 = rb * 0.90 + keel + tex
        rn2 = rb * 1.12 + tex
        rings.append(
            P[i][None, :]
            + (rn1 * cp_a)[:, None] * N1[i][None, :]
            + (rn2 * sp_a)[:, None] * N2[i][None, :]
        )
    return cp.build_lofted_solid(rings, cap_ends=True, name="r2_full_scaled_serpent")


# ==============================================================================
# 1. V5_01 R2: KRAKEN — SOLID RIVETED DIVING-BELL ARMOR, TRENCH WAVES & BARNACLES!
# ==============================================================================
def build_v5_01_r2_abyssal_kraken(carrier: rg.StakeAnvilVambraceCarrier, embercore_mode: bool = False):
    if embercore_mode:
        return v5r1.build_v5_01_r1_abyssal_kraken(carrier, embercore_mode=True)

    us, vs, ug, vg, du, dv = r1._make_uv_grid()
    abs_u = np.abs(ug)

    waist = -4.2 * np.exp(-0.5 * ((vg - 68.0) / 28.0) ** 2)
    left_swell = np.where(ug < 0, 10.5 * np.exp(-0.5 * ((vg - 188.0) / 36.0) ** 2), 3.8 * np.exp(-0.5 * ((vg - 146.0) / 30.0) ** 2))
    top_v_asym = np.where(ug <= 0.0, 249.0, 233.0 - 7.5 * org.smoothstep_np(0.0, 38.0, ug))
    s_top = np.clip((vg - 150.0) / np.maximum(18.0, top_v_asym - 150.0), 0.0, 1.2)
    crown_taper = np.where(vg > 150.0, (np.maximum(0.0, 1.0 - s_top ** 2.0) ** 1.32), 1.0)
    vis_u = (62.8 + waist + left_swell + 3.2 * np.sin(0.12 * vg + np.where(ug < 0, 0.2, 2.2))) * crown_taper
    vis_u = np.where(vg > top_v_asym, 0.0, vis_u)

    full_mask, ped_mask = v4f.build_base_rear_strap_flange_mask(ug, vg, vis_u, cuff_arch_dip=4.6)
    hull_sdf = v4f.mask_to_2d_sdf_mm(full_mask, du, dv, smooth_px=1.0)

    # CURES THE VORONOI BATHROOM-TILE / GIRAFFE-SPOT GRID!
    # Sculpts 3 Overlapping Riveted Sunken-Shipwreck / Diving-Bell Armor Lames + Swirling Abyssal Wave Ridges
    # + Irregular Fan-Scalloped Brain-Coral Ledges!
    wave_1 = 1.65 * (np.abs(np.sin(0.15 * (ug + 0.65 * vg) + 1.1 * np.sin(0.06 * vg))) ** 0.72)
    wave_2 = 1.15 * (np.abs(np.cos(0.24 * (ug - 0.45 * vg) + 0.8 * np.cos(0.08 * ug))) ** 0.75)
    z_trench = 5.4 + wave_1 + wave_2

    # 3 Overlapping Curved Diving-Bell / Shipwreck Bronze Plates (`V-arched plate seams at v = 64, 118, 170`)!
    z_plates = np.copy(z_trench)
    plate_mask = (hull_sdf < 7.2) | (vg < 19.5)
    for vc_p in (58.0, 112.0, 166.0):
        v_seam = vc_p + 0.22 * abs_u + 3.2 * np.sin(0.14 * ug)
        dv_p = vg - v_seam
        # Crisp 3.4mm overhanging plate step with recessed dark shadow moat right below `v_seam`!
        in_band = (dv_p >= 0.0) & (dv_p <= 24.0)
        plate_mask |= in_band
        step_z = 8.8 + 1.6 * org.smoothstep_np(0.0, 3.5, dv_p) * (1.0 - 0.45 * np.clip(dv_p / 24.0, 0.0, 1.0)) + 0.45 * wave_2
        moat_dip = 1.35 * np.exp(-(((dv_p + 1.8) / 1.5) ** 2))
        z_plates = np.where(in_band, np.maximum(z_plates, step_z), z_plates - moat_dip)

    # Irregular Fan-Scalloped Shelf-Coral Outcrops (NOT straight horizontal bars!)
    for uc_s, vc_s, wu_s, hv_s, rot_s in [(-38.0, 114.0, 20.0, 8.5, 0.28), (36.0, 136.0, 21.0, 9.0, -0.25), (-30.0, 56.0, 19.0, 8.0, 0.22), (33.0, 70.0, 19.5, 8.2, -0.24)]:
        du_c = (ug - uc_s) + rot_s * (vg - vc_s)
        dv_c = (vg - vc_s) - rot_s * (ug - uc_s) + 1.8 * np.sin(0.45 * ug)
        cd = np.hypot(du_c / wu_s, dv_c / hv_s)
        fan_ribs = 1.15 * np.abs(np.cos(0.65 * du_c)) * np.maximum(0.0, 1.0 - cd)
        plate_mask |= (cd <= 1.0)
        z_plates = np.where(cd <= 1.05, np.maximum(z_plates, 10.6 * org.smoothstep_np(1.08, 0.55, cd) + fan_ribs), z_plates)

    z_border = 9.4 * org.smoothstep_np(7.5, 1.8, hull_sdf)
    z_fg = np.clip(gaussian_filter(np.maximum(z_plates, z_border), sigma=0.45), 5.3, 14.2)
    pat_sdf = v4f.mask_to_2d_sdf_mm(full_mask & plate_mask, du, dv, smooth_px=0.85)

    m_shell, m_guard = v5f.compile_dual_mode_volumetric_shell(
        carrier, us, vs, hull_sdf, pat_sdf, z_fg, ped_mask,
        embercore_mode=False, blind_floor_z_uv=z_trench, recess_bevel_mm=1.45, edge_round_k=0.65,
    )

    m_khead, m_keyes = r3.sculpt_r3_kraken_spearhead_mantle(carrier, u_c=-10.0, v_c=192.0, scale=1.12, z_offset=5.4)
    pre_parts: list[mf.Manifold] = [m_shell]
    post_parts: list[mf.Manifold] = [m_khead]

    for cpts, r0, r1_tip, n_cups, cup_ang in [
        ([(-8.0,  174.0, 8.6), (16.0,  134.0, 15.0), (46.0,  78.0, 13.2), (22.0, 13.0, 10.0)], 8.6, 0.50, 17, +44.0),
        ([(-15.0, 173.0, 8.6), (-5.0,  114.0, 14.2), (-38.0, 62.0, 12.6), (-15.0, 13.0, 9.6)], 8.0, 0.48, 16, -44.0),
        ([(-23.0, 180.0, 8.2), (-69.0, 136.0, 12.4), (-65.0, 68.0, 11.4), (-46.0, 17.0, 9.0)], 7.5, 0.48, 15, -43.0),
        ([(3.0,   178.0, 8.2), (54.0,  158.0, 12.6), (67.0,  96.0, 11.6), (52.0,  26.0, 9.0)], 7.3, 0.48, 15, +43.0),
        ([(1.0,   186.0, 8.4), (30.0,  229.0, 12.2), (54.0,  204.0, 10.6), (38.0, 170.0, 7.8)], 6.5, 0.46, 12, +45.0),
        ([(-25.0, 196.0, 8.4), (-48.0, 233.0, 11.8), (-24.0, 252.0, 10.4), (-3.0, 239.0, 7.2)], 6.0, 0.46, 11, -45.0),
        ([(-11.0, 170.0, 8.0), (-26.0, 124.0, 10.8), (6.0,   74.0, 10.6), (-4.0, 24.0,  8.2)], 5.0, 0.44, 11, +42.0),
        ([(-4.0,  171.0, 8.0), (28.0,  112.0, 10.6), (-12.0, 48.0, 10.2), (10.0, 16.0,  7.8)], 4.8, 0.44, 10, -42.0),
        ([(6.0,   176.0, 7.8), (36.0,  140.0, 10.4), (18.0,  88.0,  9.8), (38.0, 42.0,  7.8)], 4.5, 0.44,  9, +42.0),
    ]:
        uvz = r1._sample_bezier_3d(*cpts, n=80)
        xyz = v4f.carrier_uvz_to_xyz(carrier, uvz)
        s = np.linspace(0.0, 1.0, len(xyz))
        rads = r1_tip + (r0 - r1_tip) * ((1.0 - s) ** 0.84) * (1.0 + 0.08 * np.sin(5.0 * math.pi * s))
        m_t, T, N1, N2 = v4f.sweep_3d_organic_frenet_tube(xyz, rads, n_ring=24, profile="round", flatten_normal_ratio=0.92)
        m_c = r3.build_r3_fleshy_collared_suction_cups(xyz, rads, T, N1, N2, start_frac=0.11, end_frac=0.86, n_cups=n_cups, outward_angle_deg=cup_ang)
        pre_parts.append(m_t)
        if not m_c.is_empty():
            post_parts.append(m_c)

    # 26 Multi-Scale 3D Volcano Barnacles + Diving-Bell Plate Rivets!
    for ub, vb, rb_b, hb_b in [
        (-40.0, 116.0, 4.8, 5.4), (-32.0, 112.0, 3.6, 4.2), (-45.0, 110.0, 3.1, 3.6), (-25.0, 118.0, 2.6, 3.2),
        ( 36.0, 136.0, 5.0, 5.6), ( 44.0, 131.0, 3.7, 4.3), ( 28.0, 132.0, 3.2, 3.8), ( 40.0, 143.0, 2.7, 3.3),
        (-32.0,  58.0, 4.6, 5.2), (-24.0,  54.0, 3.4, 4.0), (-38.0,  52.0, 3.0, 3.5), (-18.0,  60.0, 2.5, 3.0),
        ( 34.0,  70.0, 4.7, 5.2), ( 41.0,  65.0, 3.5, 4.0), ( 26.0,  66.0, 3.0, 3.5), ( 38.0,  77.0, 2.6, 3.1),
        ( 18.0, 198.0, 4.4, 5.0), ( 25.0, 192.0, 3.4, 3.9), (-46.0, 168.0, 4.2, 4.7), (-52.0, 161.0, 3.2, 3.7),
        ( -2.0,  16.0, 4.0, 4.4), (  6.0,  15.0, 3.2, 3.7), ( -4.0,  94.0, 3.8, 4.2), (  4.0,  90.0, 2.9, 3.4),
        ( 14.0,  42.0, 3.6, 4.1), (-16.0, 144.0, 3.7, 4.2),
    ]:
        post_parts.append(r3.build_r3_volcano_barnacle(carrier, ub, vb, r_base=rb_b, height_mm=hb_b, z_embed=7.2))

    return cp.batch_add(pre_parts), cp.batch_add(post_parts), m_keyes, m_guard


# ==============================================================================
# 2. V5_02 R2: DRUID — CHATTER-FREE GNARLED OAK, FERN/SPROUT POCKET & SILKY BORE!
# ==============================================================================
def build_v5_02_r2_druid_livingbark(carrier: rg.StakeAnvilVambraceCarrier, embercore_mode: bool = False):
    if embercore_mode:
        return v5r1.build_v5_02_r1_druid_livingbark(carrier, embercore_mode=True)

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

    # Continuous Deeply-Fissured Ancient Bog-Oak Trunk Substrate (`5.3 -> 15.6 mm` dramatic craggy bark slabs!)
    uw = ug + 12.5 * np.sin(vg * 0.031 + 0.4) + 5.5 * np.cos(vg * 0.058)
    braid_1 = np.abs(np.sin(0.092 * (uw + 0.34 * vg)))
    braid_2 = np.abs(np.sin(0.088 * (ug - 0.38 * vg + 8.0 * np.cos(0.03 * vg))))
    bark_web = (braid_1 < 0.66) | (braid_2 < 0.60) | (hull_sdf < 9.5) | (vg < 21.0)

    burl_eyes = [(-15.0, 154.0, 8.5, 14.0), (14.0, 108.0, 8.2, 13.0), (-9.0, 56.0, 7.5, 11.5)]
    for uk, vk, rxk, ryk in burl_eyes:
        kd = np.hypot((ug - uk) / rxk, (vg - vk) / ryk)
        bark_web &= (kd >= 1.0)
        bark_web |= (kd >= 1.0) & (kd <= 1.46)

    pat_sdf = v4f.mask_to_2d_sdf_mm(full_mask & bark_web, du, dv, smooth_px=0.82)
    ridge_1 = 1.0 - np.abs(np.sin(0.36 * uw - 0.025 * vg)) ** 0.68
    ridge_2 = 1.0 - np.abs(np.sin(0.68 * uw + 0.038 * vg + 1.1 * np.sin(0.08 * vg))) ** 0.72
    plate_step = 0.58 * (1.0 - ridge_1) + 0.42 * (1.0 - ridge_2)
    burl_swell = np.zeros_like(ug)
    for uk, vk, rxk, ryk in burl_eyes:
        kd = np.hypot((ug - uk) / rxk, (vg - vk) / ryk)
        burl_swell += 4.0 * np.exp(-(((kd - 1.20) / 0.22) ** 2))

    z_fg = np.clip(7.8 + 4.5 * plate_step + burl_swell, 5.8, 16.0)
    # Deeply grained inner heartwood + forest cushion-moss pillows in recessed pockets!
    z_heartwood = 5.40 + 1.15 * (np.abs(np.sin(0.52 * uw + 0.04 * vg)) ** 0.65) + 0.55 * np.abs(np.cos(0.34 * vg))

    m_shell, m_guard = v5f.compile_dual_mode_volumetric_shell(
        carrier, us, vs, hull_sdf, pat_sdf, z_fg, ped_mask,
        embercore_mode=False, blind_floor_z_uv=z_heartwood, recess_bevel_mm=1.35, edge_round_k=0.58,
    )

    # CURES DIAGONAL FACET CHATTER (`n=116` dense stations x `28` ring vertices + smooth `0.75` natural bark twist!)
    post_parts: list[mf.Manifold] = []
    for wpts, r0, r1_t in [
        ([(-18.0, 244.0, 6.8), (-38.0, 184.0, 11.8), ( -4.0, 128.0, 12.2), (-30.0, 64.0, 11.6), (-44.0, 9.0, 8.6)], 6.6, 1.8),
        ([( 24.0, 230.0, 6.8), (  6.0, 182.0, 11.6), ( 34.0, 132.0, 12.0), (  8.0, 74.0, 11.4), ( 38.0, 9.0, 8.4)], 6.3, 1.8),
        ([( 42.0, 188.0, 8.2), ( 20.0, 154.0, 11.2), (-24.0, 114.0, 11.2), ( -6.0, 34.0, 10.0), (-18.0, 9.0, 7.8)], 4.8, 1.4),
        ([(-42.0, 168.0, 8.0), (-18.0, 136.0, 10.8), ( 26.0,  86.0, 10.9), ( 16.0, 32.0,  9.8), ( 14.0, 9.0, 7.8)], 4.6, 1.4),
        ([(-48.0, 108.0, 7.8), (-26.0,  92.0, 10.4), (  6.0,  52.0, 10.2), ( 48.0, 24.0,  7.6)], 3.8, 1.0),
    ]:
        uvz = r3.sample_c2_spline_3d(wpts, n=116)
        xyz = v4f.carrier_uvz_to_xyz(carrier, uvz)
        s = np.linspace(0.0, 1.0, 116)
        mr, *_ = v4f.sweep_3d_organic_frenet_tube(xyz, r1_t + (r0 - r1_t) * ((1.0 - s) ** 0.78), n_ring=28, profile="gnarled_bark", twist_turns=0.75)
        post_parts.append(mr)

    # Tucks 3 Baby Button-Mushrooms + 2 Woodland Fern/Oak Fronds into the upper-center pocket (`u = -6..+6, v = 166..196`)!
    for uc, vc, wm, pm, rm, dm, ng, td, ze, stipe in [
        ( 18.0, 202.0, 40.0, 22.5, 11.5, 27.5, 26,  -5.0, 6.8, True),
        ( 38.0, 184.0, 34.0, 20.0,  9.8, 24.5, 24, -10.0, 6.2, True),
        (  4.0, 214.0, 24.0, 14.5,  7.5, 18.0, 18,   6.0, 6.6, False),
        ( 48.0, 166.0, 22.0, 13.5,  6.8, 17.0, 18, -14.0, 5.8, False),
        ( -4.0, 182.0, 20.0, 12.5,  6.5, 15.6, 16,   4.0, 6.4, True),   # Upper-center pocket mushroom sprout!
        (  6.0, 170.0, 16.5, 10.5,  5.5, 13.2, 14,  -6.0, 6.2, False),  # Companion baby cap!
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
        ( -2.0, 154.0,  7.8, 21.0,  16.0, 16.0),  # Woodland fern/oak sprout in center pocket!
        (  8.0, 142.0,  7.4, 19.5, -18.0, 16.0),
    ]:
        post_parts.append(r3.build_r3_lobed_veined_oak_leaf(carrier, ul, vl, half_w=hw_l, length_mm=len_l, rot_deg=rot_l, outward_cant_deg=cant_l, z_embed=7.0))

    return m_shell, cp.batch_add(post_parts), None, m_guard


# ==============================================================================
# 3. V5_03 R2: NECRO — PILLOW-FREE SKULL + CRACKED OSSUARY PLATES (`0` SPONGE!)
# ==============================================================================
def build_v5_03_r2_necro_ossuary(carrier: rg.StakeAnvilVambraceCarrier, embercore_mode: bool = False):
    if embercore_mode:
        return v5r1.build_v5_03_r1_necro_ossuary(carrier, embercore_mode=True)

    us, vs, ug, vg, du, dv = r1._make_uv_grid()
    nu, nv = ug.shape
    abs_u = np.abs(ug)

    bone_jag_top = 229.0 + 12.5 * (np.abs(np.cos(ug * 0.13)) ** 0.68) - 0.09 * (ug ** 2) / 14.0
    wrist_jag_bot = -1.0 + 5.4 * (np.abs(np.sin(ug * 0.22)) ** 1.4) * org.smoothstep_np(14.0, 56.0, abs_u)
    shoulder_flare = 7.8 * np.exp(-0.5 * ((vg - 178.0) / 30.0) ** 2)
    waist = -4.8 * np.exp(-0.5 * ((vg - 68.0) / 26.0) ** 2)
    vis_u = 61.8 + shoulder_flare + waist + 2.6 * np.abs(np.sin((vg - 24.0) * (math.pi / 24.0)))
    vis_u = np.where((vg > bone_jag_top) | (vg < wrist_jag_bot), 0.0, vis_u)

    full_mask, ped_mask = v4f.build_base_rear_strap_flange_mask(ug, vg, vis_u, cuff_arch_dip=4.8)
    hull_sdf = v4f.mask_to_2d_sdf_mm(full_mask, du, dv, smooth_px=0.8)

    # CURES THE LUMPY PLUGGED TRABECULAR CRATER-SPONGE!
    # Builds Crisp Fractured Cortical Ossuary Bone Plates (`|u| > 33 mm`) framing a Deeply Sunken (`z = 5.3..6.2 mm`)
    # Hammered Dark-Iron & Anatomical Sub-Rib Thoracic Chest Vault (`9-12 mm` pure dark shadow behind the 3D ribs!)
    circ_eq = float(us[-1] - us[0])
    edge_dist, _, _, cell_id, _ = org.lloyd_relaxed_voronoi_venation(
        n_cells=74, lloyd_iters=4, nth=nu, nz=nv, circ_mm=circ_eq,
        z_bot=16.0, z_top=228.0, height_mm=float(vs[-1] - vs[0]), seed=4355, z_stretch=1.55,
    )
    rng = np.random.default_rng(4359)
    plate_h = rng.uniform(9.2, 11.8, size=100)[cell_id % 100]
    plate_tilt = rng.uniform(-0.10, 0.10, size=100)[cell_id % 100] * ((ug % 16.0) - 8.0)
    fissure_cut = 2.65 * np.exp(-((edge_dist / 0.95) ** 2))

    skull_pad = np.hypot(ug / 28.0, (vg - 194.0) / 35.0) <= 1.0
    flank_armor = (abs_u > 33.5 + 2.2 * np.sin(0.09 * vg)) | (hull_sdf < 7.8) | (vg < 19.5) | skull_pad
    pat_sdf = v4f.mask_to_2d_sdf_mm(full_mask & flank_armor, du, dv, smooth_px=0.75)

    z_flank_plates = np.clip(plate_h + plate_tilt - fissure_cut, 6.4, 12.6)
    # Recessed thoracic chest vault: subtle central dorsal spine bed + clean hammered iron/ossuary stone planes!
    z_chest_vault = 5.35 + 1.25 * np.exp(-((abs_u / 8.5) ** 2)) + 0.35 * np.where(edge_dist < 1.0, -0.6, 0.25)

    m_shell, m_guard = v5f.compile_dual_mode_volumetric_shell(
        carrier, us, vs, hull_sdf, pat_sdf, z_flank_plates, ped_mask,
        embercore_mode=False, blind_floor_z_uv=z_chest_vault, recess_bevel_mm=1.45, edge_round_k=0.52,
    )

    # 100% PILLOW-FREE CRANIUM!
    m_skull, m_skull_eyes = sculpt_v5_r2_pillowfree_necro_skull(carrier, u_c=0.0, v_c=194.0, scale=1.13, z_offset=5.4)
    post_parts: list[mf.Manifold] = [m_skull]

    n_h = 96
    th_h = np.linspace(0.0, 1.44 * math.pi, n_h)
    sh = np.linspace(0.0, 1.0, n_h)
    p_tem, *_ = carrier.eval_frame(np.array([15.0]), np.array([204.0]))
    y_tem = float(p_tem[0, 1]) - 6.0
    for sgn in (-1.0, +1.0):
        hx = sgn * (13.5 + 47.0 * np.sin(0.68 * th_h) + 10.5 * sh)
        hz = 205.5 + 29.0 * np.sin(th_h + 0.22) * np.exp(-0.34 * sh) - 23.0 * (sh ** 1.58)
        hy = y_tem - 26.0 * np.sin(0.80 * th_h) - 6.0 * sh
        h_xyz = np.column_stack([hx, hy, hz])
        h_rad = (0.46 + 10.6 * ((1.0 - sh) ** 1.12)) * (1.0 + 0.14 * np.exp(-((sh / 0.11) ** 2)))
        mh, *_ = v4f.sweep_3d_organic_frenet_tube(h_xyz, h_rad, n_ring=26, profile="ram_horn", annulation_amp=0.17, annulation_freq=1.60)
        post_parts.append(mh)

    for kv, vv_c in enumerate(np.linspace(26.0, 150.0, 7)):
        sc_v = 0.80 + 0.26 * (kv / 6.0)
        v_pts = np.array([[0.0, vv_c - 9.5 * sc_v, 8.6], [0.0, vv_c - 2.0 * sc_v, 15.2], [0.0, vv_c + 4.8 * sc_v, 18.8 * sc_v + 4.2], [0.0, vv_c + 10.0 * sc_v, 10.2]])
        mv, *_ = v4f.sweep_3d_organic_frenet_tube(v4f.carrier_uvz_to_xyz(carrier, v_pts), np.array([5.4, 6.2, 2.6, 0.82]) * sc_v, n_ring=18, profile="weathered_bone_rib")
        post_parts.append(mv)

    for idx_r, (v_lat, v_st, z_arch) in enumerate([(54.0, 30.0, 14.4), (78.0, 52.0, 15.6), (102.0, 76.0, 16.6), (126.0, 100.0, 17.4), (150.0, 124.0, 17.6), (170.0, 146.0, 16.6)]):
        rb0 = 3.9 + 0.28 * idx_r
        for sgn in (-1.0, +1.0):
            u_lat = sgn * (47.0 + 1.8 * idx_r)
            rib_uvz = r1._sample_bezier_3d((u_lat, v_lat, 6.2), (u_lat * 0.80, v_lat - 6.5, z_arch), (sgn * 17.0, v_st + 3.5, z_arch + 1.3), (0.0, v_st, 13.4), n=52)
            sr = np.linspace(0.0, 1.0, 52)
            mrb, *_ = v4f.sweep_3d_organic_frenet_tube(v4f.carrier_uvz_to_xyz(carrier, rib_uvz), rb0 * (0.74 + 0.42 * np.sin(math.pi * (sr ** 0.82))), n_ring=22, profile="weathered_bone_rib")
            post_parts.append(mrb)

    for u_sp, h_sp in [(-44.0, 19.0), (-24.0, 16.0), (-8.0, 14.0), (8.0, 14.0), (24.0, 16.0), (44.0, 19.0)]:
        sp_uvz = np.array([[u_sp, 5.5, 6.6], [u_sp * 1.04, 14.0, 10.6], [u_sp * 1.06, 5.5 + h_sp, 12.4]])
        msp, *_ = v4f.sweep_3d_organic_frenet_tube(v4f.carrier_uvz_to_xyz(carrier, sp_uvz), np.array([4.0, 2.8, 0.44]), n_ring=16, profile="ram_horn")
        post_parts.append(msp)

    return m_shell, cp.batch_add(post_parts), m_skull_eyes, m_guard


# ==============================================================================
# 4. V5_04 R2: COBRA — SCALED THROAT SCUTES, 0.46MM HOOD & CONTINUOUS SCALE LAMES!
# ==============================================================================
def build_v5_04_r2_striking_cobra(carrier: rg.StakeAnvilVambraceCarrier, embercore_mode: bool = False):
    if embercore_mode:
        return v5r1.build_v5_04_r1_striking_cobra(carrier, embercore_mode=True)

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

    # Continuous Shingled 3D Diamond-Scaled Reptile Greave (`ZERO` plugged horizontal slot tracks!)
    z_lames = np.full((nu, nv), 5.6, dtype=np.float64)
    sc_1 = np.abs(np.sin(0.42 * (ug + vg)))
    sc_2 = np.abs(np.sin(0.42 * (ug - vg)))
    fine_scales = 1.65 * ((sc_1 * sc_2) ** 0.52)
    for zc in (24.0, 48.0, 72.0, 96.0, 120.0, 144.0, 168.0):
        v_chev = zc + 0.34 * abs_u
        vs_n = (vg - v_chev) / 24.0
        in_lame = (vs_n >= 0.0) & (vs_n <= 1.05)
        lame_h = 6.2 + 3.8 * org.smoothstep_np(0.0, 0.16, vs_n) * (1.0 - 0.55 * np.clip(vs_n, 0.0, 1.0)) + fine_scales
        z_lames = np.where(in_lame, np.maximum(z_lames, lame_h), z_lames)

    z_border = 9.2 * org.smoothstep_np(7.2, 1.6, hull_sdf)
    z_fg = np.clip(np.maximum(z_lames, z_border), 5.4, 13.0)

    m_shell, m_guard = v5f.compile_dual_mode_volumetric_shell(
        carrier, us, vs, hull_sdf, hull_sdf, z_fg, ped_mask,
        embercore_mode=False, blind_floor_z_uv=5.4, recess_bevel_mm=1.2, edge_round_k=0.55,
    )

    # HIGH-RES (`0.46 mm`, ZERO low-poly grid facets!) SOLID SCALED & VENTRAL-SCUTED KING-COBRA HOOD!
    smin = org.smin
    p_neck, *_ = carrier.eval_frame(np.array([0.0]), np.array([180.0]))
    y_front_ref = float(p_neck[0, 1]) - 9.5

    def hood_r2_fine_sdf(x: float, y: float, z: float) -> float:
        ax = abs(x)
        if ax > 72.0 or y < y_front_ref - 19.0 or y > y_front_ref + 38.0 or z < 98.0 or z > 240.0:
            return -10.0
        if z <= 186.0:
            s_up = max(0.0, (z - 100.0) / 86.0)
            w_hood = 24.0 + 44.5 * (math.sin(0.5 * math.pi * s_up) ** 0.90)
        else:
            s_top = min(1.12, (z - 186.0) / 51.0)
            w_hood = 68.5 * (max(0.0, 1.0 - s_top ** 1.82) ** 0.64)
        w_hood += 1.8 * math.sin(0.14 * (z - 110.0)) * min(1.0, max(0.0, (ax - 32.0) / 18.0))
        if ax > w_hood + 2.5:
            return w_hood - ax

        u_w = ax / max(8.0, w_hood)
        z_arch = math.sin(math.pi * min(1.0, max(0.0, (z - 100.0) / 136.0)))
        y_mid = y_front_ref + 21.5 * (u_w ** 1.55) - 6.0 * math.sin(math.pi * min(1.0, u_w)) * z_arch - 3.0 * max(0.0, (z - 156.0) / 80.0)

        # 1. Central Overlapping Ventral Cobra Hood Scute Plates (`|x| <= 20 mm`)!
        vent_mask = max(0.0, 1.0 - (ax / 21.0) ** 2.2)
        scute_saw = ((z - 100.0) / 9.5) % 1.0
        vent_scutes = 2.15 * (0.25 + 0.75 * scute_saw) * vent_mask

        # 2. 6 Pairs of Bold Radial Cartilage Hood Ribs + Crisp Imbricated Diamond Wing Scales (`|x| > 15 mm`)!
        rib_coord = (z - 118.0) - 0.58 * ax
        rib_phase = (rib_coord % 20.0) - 10.0
        rib_ridge = 2.75 * math.exp(-((rib_phase / 2.5) ** 2)) * min(1.0, max(0.0, (ax - 15.0) / 9.0))

        hs_1 = abs(math.sin(0.46 * (ax + 0.88 * z)))
        hs_2 = abs(math.sin(0.46 * (ax - 0.88 * z)))
        shing = ((0.46 * (z - 0.4 * ax) / math.pi) % 1.0)
        hood_scales = 1.65 * ((hs_1 * hs_2) ** 0.48) * (0.45 + 0.55 * shing) * min(1.0, max(0.0, (ax - 15.0) / 8.0))
        rolled_rim = 2.55 * math.exp(-(((1.0 - u_w) * w_hood) / 3.0) ** 2)

        relief = vent_scutes + rib_ridge + hood_scales + rolled_rim
        thk = 4.2 + relief
        d_y = (0.5 * thk) - abs(y - (y_mid - 0.46 * relief))
        d_z = min(z - (100.0 + 0.36 * ax), 237.0 - z)
        return smin(min(w_hood - ax, d_z), d_y, 0.70)

    m_hood_raw = mf.Manifold.level_set(hood_r2_fine_sdf, [-71.5, y_front_ref - 18.0, 99.0, 71.5, y_front_ref + 35.0, 239.0], 0.46)
    m_hood_3d = org.taubin_fair_and_limit_tris(m_hood_raw, taubin_steps=1, max_tris=125000)
    _, m_viper_head, m_viper_cut = r3.build_r3_pierced_scaled_cobra_hood_and_head(carrier)

    # FULL-THROAT SCALED & SCUTED SERPENT SPINE (`ZERO` smooth un-scaled neck bend under chin!)
    ts = np.linspace(0.0, 1.0, 190)
    v_coil = 197.0 * ((1.0 - ts) ** 1.03) + 11.0
    neck_ramp = org.smoothstep_np(0.06, 0.22, ts)
    u_coil = 41.0 * np.sin(3.15 * math.pi * (ts - 0.06)) * neck_ramp * (1.0 - 0.25 * (ts ** 2))
    z_coil = 16.0 * np.exp(-((ts / 0.15) ** 2)) + (13.8 - 3.4 * ts) * (1.0 - np.exp(-((ts / 0.15) ** 2)))
    coil_xyz = v4f.carrier_uvz_to_xyz(carrier, np.column_stack([u_coil, v_coil, z_coil]))
    coil_rads = 0.46 + 10.4 * ((1.0 - ts) ** 0.76)
    m_serpent = sweep_v5_full_throat_and_body_scaled_serpent(
        coil_xyz, coil_rads, n_ring=44, scale_rows_along_s=58, scale_cols_around=14, scale_depth_mm=1.95,
    )

    return m_shell, m_hood_3d + m_viper_head + m_serpent, m_viper_cut, m_guard


# ==============================================================================
# 5. V5_05 R2: CRYSTAL SHAMAN — DRUZY CANYON FLOORS & ANGULAR TEMPLE PLATES!
# ==============================================================================
def sculpt_v5_r2_angular_dire_beast_skull(
    carrier: rg.StakeAnvilVambraceCarrier,
    u_c: float = 0.0,
    v_c: float = 150.0,
    scale: float = 1.25,
    z_offset: float = 7.8,
) -> tuple[mf.Manifold, mf.Manifold]:
    """Replaces rounded `R=6.2mm` temple horn-pedicle spheres with sharp planar-beveled draconic temple plates + weathering cracks!"""
    smax = org.smax
    smin = org.smin

    def beast_r2_sdf(xs: float, ys: float, zs: float) -> float:
        x = xs / scale
        y = ys / scale
        z = zs / scale
        ax = abs(x)
        if ax > 27.0 or y < -41.0 or y > 26.0 or z < -5.0 or z > 29.0:
            return -10.0

        # Planar-Chiseled Predator Braincase flaring into SHARP ANGULAR TEMPLE PLATES (`0` round temple balls!)
        t_tem = max(0.0, min(1.0, (y - 2.0) / 14.0))
        w_tem = 0.94 + 0.34 * (t_tem * t_tem * (3.0 - 2.0 * t_tem))
        d_brain = 13.4 - math.sqrt((ax / w_tem) ** 2 + ((y - 11.4) / 1.16) ** 2 + ((z - 7.2) / 0.98) ** 2)
        d_brain = smin(d_brain, -(0.76 * ax + 0.65 * z - 19.8), 0.55)
        d_brain = smin(d_brain, -(0.84 * ax - 0.32 * y + 0.44 * z - 17.6), 0.55)
        d_sag = 2.8 - r3._seg_dist_3d(ax, y, z, 0.0, 4.0, 15.8, 0.0, 22.0, 12.6)
        d_body = smax(d_brain, d_sag, 0.95)

        yb_w = y - (1.2 + 0.30 * (ax - 4.0))
        if -1.6 <= yb_w <= 5.2 and 3.0 <= ax <= 16.5:
            bt_w = (1.0 - max(0.0, yb_w) / 5.2) * math.sin(math.pi * min(1.0, (ax - 3.0) / 13.5))
            if yb_w < 0.0:
                bt_w *= max(0.0, 1.0 + yb_w / 1.6)
            if bt_w > 0.02:
                d_body = smax(d_body, min(1.40 * bt_w, (16.4 + 1.35 * bt_w) - z), 0.60)

        d_zyg1 = 2.65 - r3._seg_dist_3d(ax, y, z, 8.8, -6.5, 15.4, 18.2, -2.2, 12.0)
        d_zyg2 = 2.40 - r3._seg_dist_3d(ax, y, z, 18.2, -2.2, 12.0, 15.6, 8.6, 10.2)
        d_body = smax(smax(d_body, d_zyg1, 0.90), d_zyg2, 0.90)

        ts = max(0.0, min(1.15, (3.0 - y) / 31.0))
        sn_w = 10.6 * (1.0 - 0.54 * (ts ** 0.86))
        sn_z = 11.8 + 8.8 * (ts ** 0.76)
        qx = ax / max(2.6, sn_w)
        qz = abs(z - sn_z) / (7.6 * (1.0 - 0.30 * ts))
        d_rostrum = (1.0 - (0.56 * math.hypot(qx, qz) + 0.44 * max(qx, qz))) * 7.0
        d_rostrum = min(d_rostrum, 4.0 - y, y + 29.0)
        d_sn_keel = 2.4 - math.hypot(ax * 1.5, z - (sn_z + 5.0 * (1.0 - 0.34 * ts)))
        d_body = smax(d_body, smax(d_rostrum, min(d_sn_keel, 3.0 - y, y + 27.0), 0.85), 1.5)

        # MW_56 Cranial & Snout Battle-Weathering Fracture Cracks!
        if -20.0 < y < 18.0 and z > 11.5:
            sut = abs(x - 0.85 * math.sin(0.62 * y))
            if sut < 0.90:
                d_body -= (0.90 - sut) * 1.25
            diag_cr = abs((y + 6.0) - 0.95 * (ax - 5.5))
            if diag_cr < 0.75 and 3.0 < ax < 11.0:
                d_body -= (0.75 - diag_cr) * 1.15

        for fx, fy0, fz0, flen, fr0 in [(5.4, -23.5, 20.6, 14.8, 2.75), (2.2, -26.8, 22.4, 7.6, 1.55), (8.0, -16.5, 16.8, 9.0, 2.05), (9.4, -10.5, 14.8, 7.2, 1.85)]:
            ft = (fy0 - y) / flen
            if -0.2 <= ft <= 1.08:
                fc = max(0.0, min(1.0, ft))
                rf = fr0 * (1.0 - 0.85 * (fc ** 0.82))
                df = rf - math.hypot(ax - fx, z - (fz0 - 2.2 * (fc ** 1.38)))
                if ft > 1.0:
                    df = min(df, (1.04 - ft) * flen)
                d_body = smax(d_body, df, 0.40)

        d_eye = math.sqrt(((ax - 11.4) / 1.20) ** 2 + ((y - 0.6 - 0.34 * (ax - 11.0)) / 0.92) ** 2 + ((z - 14.8) / 2.3) ** 2) - 4.55
        d_nostril = math.sqrt(((ax - 2.1) / 1.15) ** 2 + ((y + 26.0) / 1.5) ** 2 + ((z - 22.4) / 2.3) ** 2) - 1.9
        d_body = smin(smin(d_body, d_eye, 0.45), d_nostril, 0.45)
        return min(d_body, z + 4.2) * scale

    m_raw = mf.Manifold.level_set(beast_r2_sdf, [-25.5 * scale, -40.0 * scale, -4.4 * scale, 25.5 * scale, 25.0 * scale, 28.0 * scale], 0.42 * scale)
    m_bs = org.taubin_fair_and_limit_tris(m_raw, taubin_steps=1, max_tris=98000)
    eye_l = mf.Manifold.cylinder(24.0 * scale, 3.2 * scale, 2.2 * scale, 16).translate([11.0 * scale, 0.6 * scale, -8.0 * scale])
    m_cut = eye_l + eye_l.mirror([1.0, 0.0, 0.0])
    return (
        v4f._orient_local_manifold_onto_carrier(m_bs, carrier, u_c, v_c, z_offset=z_offset, pitch_deg=6.0),
        v4f._orient_local_manifold_onto_carrier(m_cut, carrier, u_c, v_c, z_offset=z_offset, pitch_deg=6.0),
    )


def build_v5_05_r2_crystal_shaman(carrier: rg.StakeAnvilVambraceCarrier, embercore_mode: bool = False):
    if embercore_mode:
        return v5r1.build_v5_05_r1_crystal_shaman(carrier, embercore_mode=True)

    us, vs, ug, vg, du, dv = r1._make_uv_grid()
    nu, nv = ug.shape

    w_asym = org.smoothstep_np(-14.0, 14.0, ug)
    top_rock = (234.0 - 0.36 * np.abs(ug + 16.0)) * (1.0 - w_asym) + (242.0 - 0.32 * np.abs(ug - 14.0)) * w_asym + 2.8 * np.cos(0.18 * ug - 0.4)
    rock_steps = 4.5 * np.sin(0.085 * vg + 0.5 * np.cos(0.07 * ug)) + 2.4 * np.cos(0.18 * vg)
    vis_u = np.where(vg > top_rock, 0.0, 62.4 + rock_steps - 3.4 * np.exp(-0.5 * ((vg - 66.0) / 26.0) ** 2))

    full_mask, ped_mask = v4f.build_base_rear_strap_flange_mask(ug, vg, vis_u, cuff_arch_dip=4.2)
    hull_sdf = v4f.mask_to_2d_sdf_mm(full_mask, du, dv, smooth_px=0.65)

    circ_eq = float(us[-1] - us[0])
    edge_dist, _, _, cell_id, _ = org.lloyd_relaxed_voronoi_venation(
        n_cells=68, lloyd_iters=4, nth=nu, nz=nv, circ_mm=circ_eq,
        z_bot=14.0, z_top=236.0, height_mm=float(vs[-1] - vs[0]), seed=4533, z_stretch=1.42,
    )
    slab_solid = (edge_dist >= 2.15) | (hull_sdf < 7.8) | (vg < 19.5)
    skull_seat = np.hypot(ug / 29.0, (vg - 150.0) / 39.0) <= 1.0
    geode_nodes = [(34.0, 202.0, 17.0, 19.0), (-34.0, 198.0, 16.5, 18.5), (3.0, 224.0, 15.0, 14.0), (-44.0, 106.0, 16.0, 18.0), (43.0, 88.0, 15.5, 17.5), (0.0, 56.0, 14.5, 15.0)]
    geode_pad = np.zeros_like(slab_solid)
    for ug_n, vg_n, rx_n, ry_n in geode_nodes:
        geode_pad |= (np.hypot((ug - ug_n) / rx_n, (vg - vg_n) / ry_n) <= 1.0)

    pat_sdf = v4f.mask_to_2d_sdf_mm(full_mask & (slab_solid | skull_seat | geode_pad), du, dv, smooth_px=0.65)

    rng = np.random.default_rng(4539)
    tier_base = rng.choice([8.2, 11.0, 13.4, 15.6], size=120, p=[0.20, 0.35, 0.30, 0.15])
    cell_tx = rng.uniform(-0.19, 0.19, size=120)
    z_fg = np.clip(tier_base[cell_id % 120] + cell_tx[cell_id % 120] * ((ug % 20.0) - 10.0) - 2.4 * np.exp(-((edge_dist / 1.1) ** 2)), 6.4, 16.0)

    # CURES SMOOTH FLAT CANYON FLOORS!
    # Crystalline Geode Druzy Micro-Pyramids & Chipped Slate Strata (`+1.95 mm` jagged mineral texture inside canyons!)
    druzy_1 = np.abs(np.sin(0.75 * ug + 0.62 * vg)) * np.abs(np.cos(0.72 * ug - 0.68 * vg))
    slate_step = 0.85 * (((0.18 * vg + 0.12 * ug) % 1.0))
    z_druzy_canyon = 5.30 + 1.65 * (druzy_1 ** 0.45) + slate_step

    m_shell, m_guard = v5f.compile_dual_mode_volumetric_shell(
        carrier, us, vs, hull_sdf, pat_sdf, z_fg, ped_mask,
        embercore_mode=False, blind_floor_z_uv=z_druzy_canyon, recess_bevel_mm=1.25, edge_round_k=0.42,
    )

    pre_parts: list[mf.Manifold] = [m_shell]
    for v_r0, v_r1 in [(24.0, 76.0), (74.0, 24.0), (92.0, 122.0), (184.0, 218.0)]:
        us_r = np.linspace(-59.0, 59.0, 56)
        sr = (us_r + 59.0) / 118.0
        vs_r = v_r0 + (v_r1 - v_r0) * sr + 3.5 * np.sin(math.pi * sr)
        mrp, *_ = v4f.sweep_3d_organic_frenet_tube(v4f.carrier_uvz_to_xyz(carrier, np.column_stack([us_r, vs_r, np.full(56, 12.8)])), np.full(56, 2.95), n_ring=18, profile="twisted_rope", twist_turns=11.0)
        pre_parts.append(mrp)

    m_beast, m_eyes = sculpt_v5_r2_angular_dire_beast_skull(carrier, u_c=0.0, v_c=150.0, scale=1.25, z_offset=7.8)
    post_parts: list[mf.Manifold] = [m_beast]

    for sgn in (-1.0, +1.0):
        tusk_uvz = r1._sample_bezier_3d((sgn * 16.5, 162.0, 15.8), (sgn * 42.0, 176.0, 21.5), (sgn * 56.0, 204.0, 22.0), (sgn * 38.0, 234.0, 18.0), n=56)
        sh_t = np.linspace(0.0, 1.0, 56)
        mt, *_ = v4f.sweep_3d_organic_frenet_tube(v4f.carrier_uvz_to_xyz(carrier, tusk_uvz), (0.52 + 7.8 * ((1.0 - sh_t) ** 1.06)) * (1.0 + 0.14 * np.exp(-((sh_t / 0.12) ** 2))), n_ring=22, profile="ram_horn", annulation_amp=0.15, annulation_freq=1.45)
        post_parts.append(mt)

    for idx_g, (ug_n, vg_n, rx_n, ry_n) in enumerate(geode_nodes):
        post_parts.append(r3.build_r3_geode_rock_collar(carrier, ug_n, vg_n, rx_mm=rx_n, ry_mm=ry_n, height_mm=9.6, z_embed=5.8, seed=500 + idx_g))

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
# 6. V5_06 R2: SCARAB — STRIATED ACCORDION PLEURONS & 3 VAULTED ELYTRA WING-LAMES!
# ==============================================================================
def build_v5_06_r2_winged_scarab(carrier: rg.StakeAnvilVambraceCarrier, embercore_mode: bool = False):
    if embercore_mode:
        return v5r1.build_v5_06_r1_winged_scarab(carrier, embercore_mode=True)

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

    # 1. CURES JAGGED VORONOI DEBRIS INSIDE DORSAL CHEVRON SLITS!
    #    Wing venation is STRICTLY masked outside `abs_u > serr_edge + 2.0`, AND the lateral wings are built as
    #    3 Vaulted Overlapping Swept Chitin Elytra Wing-Lames (`+4.2 mm` shingled steps + raised branching veins)!
    serr_edge = 25.5 + 3.0 * (np.abs(np.sin(vg * (math.pi / 14.0))) ** 0.7)
    in_dorsal = (abs_u <= serr_edge) & (vg >= 16.0) & (vg <= 222.0)
    sdf_chitin = v4f.mask_to_2d_sdf_mm(in_dorsal, du, dv, smooth_px=0.7)
    z_chitin = np.full((nu, nv), 7.4, dtype=np.float64)

    for zc in (30.0, 56.0, 82.0, 108.0, 134.0, 160.0):
        u_n = np.clip(abs_u / 25.5, 0.0, 1.3)
        z_lip = zc + 19.0 * (1.0 - np.sqrt(u_n * u_n + 0.008))
        dz = vg - z_lip
        slit_h = 3.4 * np.maximum(0.0, 1.0 - (abs_u / 20.5) ** 2.4)
        d_slit = org.smin_np(slit_h - np.abs(dz + 3.2), 20.5 - abs_u, 0.75)
        sdf_chitin = org.smin_np(sdf_chitin, -d_slit, 0.40)

        vs_c = dz / 26.0
        shingle = org.smoothstep_np(0.0, 0.16, vs_c) * (1.0 - 0.64 * org.smoothstep_np(0.16, 1.04, vs_c))
        keel = 2.8 * np.exp(-((abs_u / 2.0) ** 2)) * org.smoothstep_np(0.04, 0.18, vs_c)
        z_chitin = org.smax_np(z_chitin, 9.6 + 6.4 * shingle + keel, 0.25)

    # 3 Vaulted Overlapping Lateral Chitin Elytra Wing-Lames (`abs_u > serr_edge`)!
    u_rel = np.maximum(0.0, abs_u - 24.0)
    z_elytra = np.full((nu, nv), 6.2, dtype=np.float64)
    elytra_mask = np.zeros((nu, nv), dtype=bool)
    for vc_w in (46.0, 96.0, 146.0):
        v_sweep = vc_w + 26.0 * np.log1p(u_rel / 22.0)
        dw = vg - v_sweep
        in_w = (abs_u > serr_edge - 0.5) & (dw >= 0.0) & (dw <= 46.0)
        elytra_mask |= in_w
        # Vaulted wing-lame step + branching radial & herringbone secondary chitin venation ridges!
        vein_r = 1.35 * np.exp(-(((dw % 14.0) - 7.0) / 1.8) ** 2)
        vein_h = 0.75 * np.abs(np.sin(0.48 * (u_rel - 0.5 * dw)))
        w_z = 7.6 + 2.8 * org.smoothstep_np(0.0, 3.5, dw) * (1.0 - 0.50 * np.clip(dw / 46.0, 0.0, 1.0)) + vein_r + vein_h
        z_elytra = np.where(in_w, np.maximum(z_elytra, w_z), z_elytra)

    wing_frame = (hull_sdf < 6.4) | (vg < 18.5)
    sdf_elytra = v4f.mask_to_2d_sdf_mm(full_mask & (elytra_mask | wing_frame), du, dv, smooth_px=0.8)
    # STRICT SEPARATION: Inside `abs_u <= serr_edge + 1.0`, ONLY `sdf_chitin` is active (`ZERO` Voronoi debris in chevron slits!)
    sdf_side_only = np.where(abs_u <= serr_edge + 0.8, -6.0, sdf_elytra)
    pat_all = org.smax_np(sdf_chitin, sdf_side_only, 0.85)

    w_chit = org.smoothstep_np(-0.4, 1.2, sdf_chitin)
    w_fr = org.smoothstep_np(6.8, 1.8, hull_sdf)
    z_fg = np.clip(np.maximum(z_elytra * (1.0 - w_chit) + z_chitin * w_chit, 9.4 * w_fr), 6.0, 17.8)

    # Clean Striated Horizontal Chitin Accordion Pleuron Folds inside the dorsal chevron recesses!
    z_accordion = np.where(
        abs_u <= serr_edge + 1.5,
        5.35 + 0.95 * (np.abs(np.sin(1.05 * vg + 0.14 * abs_u)) ** 0.65),
        5.35 + 0.75 * np.abs(np.sin(0.58 * (abs_u - 0.55 * vg))),
    )

    m_shell, m_guard = v5f.compile_dual_mode_volumetric_shell(
        carrier, us, vs, hull_sdf, pat_all, z_fg, ped_mask,
        embercore_mode=False, blind_floor_z_uv=z_accordion, recess_bevel_mm=1.15, edge_round_k=0.48,
    )

    m_sc_head, m_sc_eyes = r3.sculpt_r3_scarab_cephalothorax_and_rhino_horn(carrier, u_c=0.0, v_c=200.0, z_offset=6.8)
    post_parts: list[mf.Manifold] = [m_sc_head]
    sub_cutters: list[mf.Manifold] = [m_sc_eyes]

    # ENG-10 Double-Chased Chevron Armor Trim & Crisp Post-Taubin V-Sutures on all 6 Dorsal Tergites!
    for zc in (30.0, 56.0, 82.0, 108.0, 134.0, 160.0):
        us_ch = np.linspace(-22.5, 22.5, 36)
        un_c = np.abs(us_ch) / 25.5
        for dv_off, r_tr in [(4.0, 1.35), (11.5, 0.95)]:
            vs_ch = zc + dv_off + 19.0 * (1.0 - np.sqrt(un_c * un_c + 0.008))
            zs_ch = 14.5 - 2.2 * un_c
            m_trim, *_ = v4f.sweep_3d_organic_frenet_tube(v4f.carrier_uvz_to_xyz(carrier, np.column_stack([us_ch, vs_ch, zs_ch])), np.full(36, r_tr), n_ring=12, profile="chitin_spur")
            post_parts.append(m_trim)
        for sgn_g in (-1.0, +1.0):
            vg_pts = np.linspace(zc + 7.0, zc + 21.0, 12)
            mg_cut, *_ = v4f.sweep_3d_organic_frenet_tube(v4f.carrier_uvz_to_xyz(carrier, np.column_stack([np.full(12, sgn_g * 13.5), vg_pts, np.full(12, 14.4)])), np.full(12, 1.15), n_ring=8, profile="ram_horn")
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

            v0_w = v4f.carrier_uvz_to_xyz(carrier, np.array([[sgn * 20.0, vc_s - 24.0, 7.6]]))[0]
            v1_w = v4f.carrier_uvz_to_xyz(carrier, np.array([[sgn * 40.0, vc_s - 14.0, 8.2]]))[0]
            v2_w = v4f.carrier_uvz_to_xyz(carrier, np.array([[sgn * 56.0, vc_s - 2.0, 7.8]]))[0]
            mwv, *_ = v4f.sweep_3d_organic_frenet_tube(r3.sample_c2_spline_3d([tuple(v0_w), tuple(v1_w), tuple(v2_w)], n=32), np.linspace(2.8, 1.0, 32), n_ring=14, profile="chitin_spur")
            post_parts.append(mwv)

    return m_shell, cp.batch_add(post_parts), cp.batch_add(sub_cutters), m_guard


# ==============================================================================
# 7. V5_07 R2: YGGDRASIL — STAVE-CHURCH HEARTWOOD PLANKS & BEADED CELTIC BEZEL!
# ==============================================================================
def build_v5_r2_celtic_filigree_clawed_gem(
    carrier: rg.StakeAnvilVambraceCarrier,
    u_c: float = -3.5,
    v_c: float = 164.0,
    rx_gem: float = 11.8,
    ry_gem: float = 17.6,
    z_base: float = 9.4,
    h_gem: float = 10.2,
) -> mf.Manifold:
    """Upgrades the plain bezel disc with a 16-node Twisted Celtic Goldsmith Rope & Granulation Bead Ring + 4 Gnarled Claws!"""
    m_base_gem = v4f.build_3d_clawed_cabochon_gem(carrier, u_c=u_c, v_c=v_c, rx_gem=rx_gem, ry_gem=ry_gem, z_base=z_base, h_gem=h_gem)
    # Braided Celtic rope collar + 16 goldsmith granulation beads encircling the gem girdle!
    ths = np.linspace(0.0, 2.0 * math.pi, 72)
    rope_pts = np.column_stack([(rx_gem + 2.4) * np.cos(ths), (ry_gem + 2.4) * np.sin(ths), np.full(72, 1.6 + 0.55 * np.sin(8.0 * ths))])
    m_rope, *_ = v4f.sweep_3d_organic_frenet_tube(rope_pts, np.full(72, 1.75), n_ring=14, profile="twisted_rope", twist_turns=8.0)
    beads = [m_rope]
    for kb in range(16):
        ab = 2.0 * math.pi * kb / 16.0
        bx, by = (rx_gem + 2.6) * math.cos(ab), (ry_gem + 2.6) * math.sin(ab)
        beads.append(mf.Manifold.sphere(1.65, 14).translate([bx, by, 2.2]))
    m_collar = v4f._orient_local_manifold_onto_carrier(cp.batch_add(beads), carrier, u_c, v_c, z_offset=z_base)
    return m_base_gem + m_collar


def build_v5_07_r2_yggdrasil_worldtree(carrier: rg.StakeAnvilVambraceCarrier, embercore_mode: bool = False):
    if embercore_mode:
        return v5r1.build_v5_07_r1_yggdrasil_worldtree(carrier, embercore_mode=True)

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

    # CURES THE DIMPLED SPONGE-LIKE FINE-VINE BACKING!
    # Builds Crisp Flanking Runic Stone Pillars (`hull_sdf < 15.5`) + Central S-Trunk Cushion framing a
    # Deeply Carved Nordic Stave-Church Heartwood Plank & Celtic Lozenge Relief Panel (`z = 5.3..7.3 mm`)!
    s_trunk_u = -4.0 * np.sin(0.032 * (vg - 20.0))
    central_trunk = (np.abs(ug - s_trunk_u) <= 13.5 - 3.0 * np.sin(math.pi * np.clip((vg - 20.0) / 145.0, 0.0, 1.0))) & (vg <= 168.0)
    gem_cradle = np.hypot((ug + 3.5) / 19.0, (vg - 164.0) / 24.5) <= 1.0
    in_pillar = (hull_sdf < 15.4) & (vg >= 18.0) & (vg <= 192.0)

    fg_frame = full_mask & (central_trunk | gem_cradle | in_pillar | (hull_sdf < 7.2) | (vg < 22.5))
    pat_sdf = v4f.mask_to_2d_sdf_mm(fg_frame, du, dv, smooth_px=0.80)

    w_pil = org.smoothstep_np(16.0, 11.2, hull_sdf) * org.smoothstep_np(196.0, 180.0, vg)
    wood_grain = 1.95 * (np.abs(np.sin(0.42 * ug + 0.04 * vg)) ** 0.65)
    z_fg = np.clip(np.where(gem_cradle, 10.0, (8.0 + wood_grain) * (1.0 - w_pil) + 10.0 * w_pil), 6.4, 14.0)

    # Carved Stave-Church Vertical Ash Planks (`11 mm` plank pitch with crisp V-grooves) + Celtic Diamond Guilloche!
    plank_groove = 1.15 * np.exp(-((((ug % 11.0) - 5.5) / 0.95) ** 2))
    celtic_diag = 1.25 * ((np.abs(np.sin(0.24 * (ug + 0.8 * vg))) * np.abs(np.sin(0.24 * (ug - 0.8 * vg)))) ** 0.55)
    z_stave_panel = 5.45 + 0.75 * (np.abs(np.sin(0.65 * ug)) ** 0.7) + celtic_diag - plank_groove

    m_shell, m_guard = v5f.compile_dual_mode_volumetric_shell(
        carrier, us, vs, hull_sdf, pat_sdf, z_fg, ped_mask,
        embercore_mode=False, blind_floor_z_uv=z_stave_panel, recess_bevel_mm=1.40, edge_round_k=0.58,
    )

    pre_parts: list[mf.Manifold] = [m_shell]
    us_c = np.linspace(-58.0, 58.0, 96)
    for ph_s in (+1.0, -1.0):
        vc_w = 16.5 + ph_s * 3.8 * np.sin(us_c * (2.0 * math.pi / 22.0))
        zc_w = 10.8 + ph_s * 1.30 * np.cos(us_c * (2.0 * math.pi / 22.0))
        mc, *_ = v4f.sweep_3d_organic_frenet_tube(v4f.carrier_uvz_to_xyz(carrier, np.column_stack([us_c, vc_w, zc_w])), np.full(96, 2.25), n_ring=16, profile="round")
        pre_parts.append(mc)

    post_parts: list[mf.Manifold] = [
        build_v5_r2_celtic_filigree_clawed_gem(carrier, u_c=-3.5, v_c=164.0, rx_gem=11.8, ry_gem=17.6, z_base=9.6, h_gem=10.2),
    ]
    for wpts, r0, r1_b in [
        ([(-44.0, 5.0, 8.4), (-16.0, 48.0, 12.8), (  3.5, 98.0, 14.2), (-19.5, 164.0, 13.4), (-24.0, 208.0, 12.0), (-12.0, 246.0, 7.4)], 6.6, 0.48),
        ([( 42.0, 5.0, 8.4), ( 14.0, 52.0, 12.6), ( -9.5, 106.0, 14.0), ( 13.0, 164.0, 13.4), (  6.0, 210.0, 11.8), (-28.0, 238.0, 7.2)], 6.4, 0.48),
        ([(-16.0, 5.5, 8.8), (  7.0, 58.0, 12.4), (-12.0, 118.0, 13.2), (-26.0, 170.0, 12.2), (-40.0, 204.0, 10.8), (-48.0, 224.0, 7.4)], 5.4, 0.46),
        ([( 18.0, 5.5, 8.8), (-10.0, 62.0, 12.2), ( 11.0, 120.0, 13.0), ( 22.0, 168.0, 12.0), ( 36.0, 198.0, 10.6), ( 45.0, 218.0, 7.4)], 5.2, 0.46),
        ([(-30.0, 6.0, 8.2), (-38.0, 52.0, 11.2), (-24.0,  96.0, 11.4), (-42.0, 142.0, 10.4), (-48.0, 178.0,  8.6)], 4.0, 0.50),
        ([( 28.0, 6.0, 8.2), ( 36.0, 56.0, 11.2), ( 22.0, 102.0, 11.4), ( 38.0, 146.0, 10.4), ( 46.0, 176.0,  8.6)], 4.0, 0.50),
    ]:
        uvz = r3.sample_c2_spline_3d(wpts, n=116)
        s = np.linspace(0.0, 1.0, 116)
        mb, *_ = v4f.sweep_3d_organic_frenet_tube(v4f.carrier_uvz_to_xyz(carrier, uvz), r1_b + (r0 - r1_b) * ((1.0 - s) ** 0.76), n_ring=26, profile="gnarled_bark", twist_turns=0.80)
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
        post_parts.append(r3.build_r3_lobed_veined_oak_leaf(carrier, ul, vl, half_w=hwl, length_mm=lenl, rot_deg=rotl, outward_cant_deg=cantl, z_embed=7.2))

    return cp.batch_add(pre_parts), cp.batch_add(post_parts), m_rune_cuts, m_guard


V5_R2_BUILDERS = [
    ("V5_01_Abyssal_Kraken_SolidReef_R2.stl",        "V5_01 R2: Diving-Bell Armor Lames, Trench Waves & 26 Barnacles","Riveted Shipwreck Lames + Reef",     build_v5_01_r2_abyssal_kraken),
    ("V5_02_Druid_LivingBark_SolidHeartwood_R2.stl", "V5_02 R2: Chatter-Free Bog-Oak, Fern Sprouts & Canopy Shrooms", "Fissured Heartwood + Fern Sprouts",  build_v5_02_r2_druid_livingbark),
    ("V5_03_Necro_HornedSkull_SolidOssuary_R2.stl",  "V5_03 R2: Pillow-Free ZBrush Skull & Cracked Ossuary Plates",   "Pillow-Free Skull + Ossuary Lames",  build_v5_03_r2_necro_ossuary),
    ("V5_04_Striking_Cobra_SolidScaleHood_R2.stl",   "V5_04 R2: Full-Throat Scutes, 0.46mm Scaled Hood & Scale Lames","Ventral Scute Hood + Scaled Throat", build_v5_04_r2_striking_cobra),
    ("V5_05_Crystal_Shaman_SolidBasaltGeode_R2.stl", "V5_05 R2: Crystalline Druzy Canyons & Angular Temple Beast",    "Druzy Canyon Floors + Angular Skull",build_v5_05_r2_crystal_shaman),
    ("V5_06_Winged_Scarab_SolidElytraChitin_R2.stl", "V5_06 R2: Accordion Pleurons & 3 Vaulted Elytra Wing-Lames",    "Accordion Pleuron + Vaulted Elytra", build_v5_06_r2_winged_scarab),
    ("V5_07_Yggdrasil_WorldTree_SolidRunic_R2.stl",  "V5_07 R2: Stave-Church Ash Planks & Beaded Celtic Gem Bezel",   "Stave-Church Planks + Celtic Bezel", build_v5_07_r2_yggdrasil_worldtree),
]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["solid", "embercore"], default="solid")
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
        print("[V5 Solid Non-EmberCore R2 Ready] embercore_mode=False + Smooth Inner-Bore Shave + True Solid Substrates.")

    qa_records = []
    for slug, title, theme, fn in V5_R2_BUILDERS:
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
            round_tag="R2",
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

    qa_p = v5_dir / "v5_solid_lab_R2_qa.json"
    existing = {}
    if args.only and qa_p.exists():
        for old_r in json.loads(qa_p.read_text(encoding="utf-8")):
            existing[old_r["slug"]] = old_r
    for r in qa_records:
        existing[r["slug"]] = r
    final_list = [existing[s] for s, *_ in V5_R2_BUILDERS if s in existing]
    qa_p.write_text(json.dumps(final_list, indent=2), encoding="utf-8")
    print(f"\n[V5 SOLID NON-EMBERCORE ROUND 2 COMPLETE] {len(final_list)}/7 STLs -> ALL_PASS={all(r['ok'] for r in final_list)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
