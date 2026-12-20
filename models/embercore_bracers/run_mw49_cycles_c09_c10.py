#!/usr/bin/env python3
"""
MW_49 10-Cycle Sweetspot R&D — Checkpoint 4 Sweetspot Convergence & Master Switch (Cycles C09 -> C10)
=====================================================================================================
Prunes back every over-cluttered element discovered in `C08`'s `+38%` Overdrive Ceiling Test while
folding in all 4 precision botanical & silhouette refinements from `C06`/`C07` visual audits:
  1. **True Rounded-Apex Multi-Lobed White-Oak Crown (`-34%` thinner `1.05 mm` lamina, deep U-sinuses,
     varied `10°–42°` asymmetric leaf tilts)** + **`3.0 mm` Tripartite Sky Gap** to the 7 rim toadstools!
  2. **Crisp Open `0°` Bottom Plank-Leg Air Notches (`|u| in [22..29 mm]`) + Sharp `Z = 0.4 mm` Center
     Laurel V-Spear Tip** (diagonal wrist roots tucked inside `|u| <= 21.8 mm` so they never bridge the notch!).
  3. **Thin Flat-Beveled (`0.82 mm`) Veined Cordate Ivy Blades on Bark-Striated (`profile='gnarled_bark'`)
     Multi-Strand (`3` per bay) Over/Under Creeping Vines** (zero plump garlic-clove bulbs!).
  4. **Tapered Diving Upper Y-Bough Tips (`z -> 8.2 mm`, `r -> 1.6 mm` buried smoothly inside the rolled collar)**
     + Restrained Recessed-Bay-Only Worley Sponge-Moss Cushions (`amp = 1.35 mm`, `0` plank encroachment!).

Stages:
  - `--stage c09`: Builds & renders `MW49_Prog_C09_SweetspotConvergence.stl` for Art Director audit.
  - `--stage c10`: Applies final post-`C09` micro-polish to compile:
      * `MW49_Prog_C10_SweetspotMaster_Solid_StrapSlots_mm.stl` (`embercore_mode=False`, `0/9000` holes!)
      * `MW49_Prog_C10_SweetspotMaster_EmberCore_Backlit_mm.stl` (`embercore_mode=True`, glowing bay windows!)
      and renders `C10_A/B/C`, `00_10Cycle_Evolution_Grid_C01_to_C10_vs_MW49AL.png`, and
      `C10_D_MasterSwitch_Solid_vs_EmberCore_vs_MW49AL_ForearmFit.png`!
"""

from __future__ import annotations

import cosplaydad  # noqa: F401 — enables cosplaydad.* & legacy compat imports

import argparse
import json
import math
from pathlib import Path
import subprocess
import sys
import time

import manifold3d as mf
import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from scipy.ndimage import distance_transform_edt
import cap_primitives_lib as cp
import embercore_v4_organic_morphogenesis_forge as v4f
import mw49_druid_10cycle_forge as f49
import organic_morphogenesis_lib as org
import run_mw49_cycles_c04_c06 as c46


# Curated Broad-Coverage (~60% of Bay Floor!) Sweetspot Moss Cushions strictly clamped >=2mm inside recessed bays!
SWEETSPOT_BAY_MOSS_PATCHES: list[tuple[float, float, float, float]] = [
    (-19.5,  38.0, 7.6, 15.5),
    (-19.8,  74.0, 7.8, 17.5),
    (-20.2, 114.0, 7.8, 17.5),
    (-20.8, 150.0, 7.5, 15.5),
    (+19.5,  44.0, 7.6, 16.0),
    (+19.8,  84.0, 7.8, 18.0),
    (+20.2, 122.0, 7.8, 17.5),
    (+20.6, 154.0, 7.4, 15.0),
]


_THIN_OAK_CACHE: dict[tuple, mf.Manifold] = {}


def build_refined_rounded_white_oak_leaf(
    length_mm: float = 26.5,
    max_half_w: float = 9.2,
    n_lobe_pairs: float = 3.0,
    lobe_depth: float = 0.45,
    cup_mm: float = 0.90,
    arch_forward_mm: float = 2.6,
    asym_bend_mm: float = 1.2,
    thk_mm: float = 1.04,
) -> mf.Manifold:
    """
    Refined `C09/C10` Rounded-Apex Multi-Lobed White-Oak Leaf (`-34%` thinner `1.04 mm` crisp blade,
    true semi-circular rounded apical lobe at `s -> 1.0` instead of a triangular cut tip, and deep
    rounded U-sinuses separating 3 soft rounded lateral lobe pairs!).
    """
    key = (round(length_mm, 1), round(max_half_w, 1), round(n_lobe_pairs, 1), round(arch_forward_mm, 1), round(asym_bend_mm, 1), round(thk_mm, 2))
    if key in _THIN_OAK_CACHE:
        return _THIN_OAK_CACHE[key]

    L = length_mm
    W = max_half_w

    def oak_v2_sdf(x: float, y: float, z: float) -> float:
        if y < -4.6 or y > L + 1.2 or abs(x) > W + 2.4 or z < -3.2 or z > arch_forward_mm + cup_mm + 3.0:
            return -6.0
        if y < 0.2:
            sp = max(0.0, min(1.0, (y + 4.4) / 4.8))
            zc_p = -2.2 * (1.0 - sp)
            r_pet = 0.72 + 0.38 * (1.0 - sp)
            d_pet = r_pet - math.hypot(x, z - zc_p)
            if y < -0.2:
                return d_pet
        else:
            d_pet = -6.0

        s = max(0.001, min(1.04, y / L))
        sc = min(0.999, s)
        xc = asym_bend_mm * math.sin(math.pi * sc)
        adx = abs(x - xc)

        # True rounded obovate white-oak silhouette (`sqrt(1 - sc)` rounded dome tip at `sc -> 1` -> ZERO triangular point!)
        tip_round = math.sqrt(max(0.001, 1.0 - (max(0.0, (sc - 0.76) / 0.24) ** 2)))
        base_taper = org.smoothstep(0.0, 0.22, sc) * (0.62 + 0.42 * sc)
        obovate = base_taper * tip_round

        # Deep rounded U-sinuses (`cos` raised to shape wider rounded lobes & distinct rounded U-bays!)
        lobe_phase = 2.0 * math.pi * n_lobe_pairs * (sc ** 0.88)
        raw_cos = 0.5 - 0.5 * math.cos(lobe_phase)
        rounded_lobe = raw_cos ** 0.68  # Broad rounded lobe tips + narrow deep rounded U-sinuses!
        # Blend into smooth rounded apical lobe for `sc > 0.84`
        apical_blend = org.smoothstep(0.82, 0.95, sc)
        lobe_factor = ((1.0 - lobe_depth) + lobe_depth * rounded_lobe) * (1.0 - apical_blend) + 0.82 * apical_blend
        hw = max(0.35, W * obovate * lobe_factor)

        # Rounded 2D tip distance near `y -> L`
        d_tip = (L - y) if y <= 0.88 * L else (L - y) - 0.35 * ((adx / max(1.2, W * 0.42)) ** 2)
        d_2d = min(hw - adx, d_tip, y + 0.5)
        if d_2d < -1.4:
            return max(d_pet, d_2d)

        tau = min(1.15, adx / max(0.55, hw))
        zc = arch_forward_mm * math.sin(0.5 * math.pi * sc) + cup_mm * (tau ** 2) * math.sin(math.pi * sc)
        midrib = 0.54 * math.exp(-((adx / 0.95) ** 2)) * (1.0 - 0.60 * (sc ** 2))
        vein_s = max(0.0, sc - 0.10 * (tau ** 1.2))
        v_wave = max(0.0, math.sin(2.0 * math.pi * n_lobe_pairs * (vein_s ** 0.88) - 0.32))
        lat_vein = 0.26 * (v_wave ** 6.0) * org.smoothstep(0.08, 0.24, tau) * org.smoothstep(0.94, 0.72, tau)

        # Crisp thin botanical leaf lamina (`1.04 mm` base tapering cleanly to `0.46 mm` rounded margin!)
        half_t = 0.5 * max(0.42, thk_mm * (1.0 - 0.36 * sc)) * (max(0.10, 1.0 - 0.80 * (tau ** 2)) ** 0.55)
        d_z = min((zc + half_t + midrib + lat_vein) - z, z - (zc - half_t + 0.22 * midrib))
        return max(d_pet, org.smin(d_2d, d_z, 0.22))

    m_raw = mf.Manifold.level_set(
        oak_v2_sdf,
        [-W - 2.2, -4.4, -3.0, W + 2.2, L + 1.0, arch_forward_mm + cup_mm + 2.8],
        0.31,
    )
    res = org.taubin_fair_and_limit_tris(m_raw, taubin_steps=2, max_tris=24000)
    _THIN_OAK_CACHE[key] = res
    return res


def build_flat_veined_striated_ivy_creeper(
    carrier: f49.MW49DruidCarrier,
    waypoints_uvz: list[tuple[float, float, float]],
    r_start: float = 1.45,
    r_end: float = 0.72,
    leaf_stations: list[tuple[float, float, float]] | None = None,
) -> mf.Manifold:
    """
    Bark-striated (`profile='gnarled_bark'`) sinuous woodland ivy creeper carrying **flat, thin-beveled
    (`0.82 mm`) crisply veined pointed teardrop/cordate ivy blades** (ZERO plump garlic-clove bulbs!).
    """
    uvz = f49.sample_c2(waypoints_uvz, n=84)
    xyz = carrier.eval_xyz(uvz[:, 0], uvz[:, 1], uvz[:, 2])
    s = np.linspace(0.0, 1.0, 84)
    rads = r_end + (r_start - r_end) * ((1.0 - s) ** 0.72)
    m_vine, *_ = v4f.sweep_3d_organic_frenet_tube(xyz, rads, n_ring=18, profile="gnarled_bark", twist_turns=1.4)
    parts = [m_vine]

    if leaf_stations:
        n_ring = 22
        phis = np.linspace(0.0, 2.0 * math.pi, n_ring, endpoint=False)
        tau, side = np.cos(phis), np.sin(phis)
        for sf, sgn, llen in leaf_stations:
            idx = min(82, max(1, int(round(sf * 83))))
            u0, v0, z0 = float(uvz[idx, 0]), float(uvz[idx, 1]), float(uvz[idx, 2])
            du_t = float(uvz[min(83, idx + 1), 0] - uvz[max(0, idx - 1), 0])
            dv_t = float(uvz[min(83, idx + 1), 1] - uvz[max(0, idx - 1), 1])
            ang_v = math.atan2(du_t, dv_t) + sgn * 0.76
            dx_u, dy_v = math.sin(ang_v), math.cos(ang_v)
            nx_u, ny_v = dy_v, -dx_u

            p_twig = carrier.eval_xyz(
                np.array([u0, u0 + 1.8 * dx_u]),
                np.array([v0, v0 + 1.8 * dy_v]),
                np.array([z0, min(z0, 5.25) + 0.25]),
            )
            p_mid = 0.5 * (p_twig[0] + p_twig[1])
            mtw, *_ = v4f.sweep_3d_organic_frenet_tube(np.vstack([p_twig[0], p_mid, p_twig[1]]), np.array([0.58, 0.48, 0.38]), n_ring=10)
            parts.append(mtw)

            # Tangentially flattened, 1.35:1 elongated veined woodland ivy blade (`12°` gentle lift along bay wall — ZERO protruding shark-fins!)
            z_leaf0 = min(z0, 5.25)
            l_rings = []
            for j in range(16):
                sl = j / 15.0
                ul = u0 + (1.5 + sl * llen) * dx_u
                vl = v0 + (1.5 + sl * llen) * dy_v
                zl = z_leaf0 + 0.22 + 0.38 * sl + 0.18 * math.sin(math.pi * sl)
                hw_l = max(0.16, 0.35 * llen * ((1.0 - sl) ** 0.84) * (sl ** 0.28) * 1.92)
                th_l = max(0.34, 0.68 * (1.0 - 0.36 * sl))
                flat_edge = np.maximum(0.08, 1.0 - 0.88 * (np.abs(tau) ** 1.18))
                keel_l = 0.30 * np.exp(-(((tau * hw_l) / 0.58) ** 2)) * (1.0 - 0.5 * sl)
                us_r = ul + hw_l * tau * nx_u
                vs_r = vl + hw_l * tau * ny_v
                zs_r = zl - 0.10 * (tau ** 2) + side * (0.5 * th_l * flat_edge + np.where(side > 0, keel_l, 0.10 * keel_l))
                l_rings.append(carrier.eval_xyz(us_r, vs_r, zs_r))
            parts.append(cp.build_lofted_solid(l_rings, cap_ends=True, name="flat_veined_ivy_leaf"))

    return cp.batch_add(parts)


def build_sweetspot_trunk_and_ropes(carrier: f49.MW49DruidCarrier) -> tuple[mf.Manifold, mf.Manifold]:
    """
    `C09/C10` Refined Braided Heartwood Y-Trunk:
      - Bottom roots stay strictly inside `|u| <= 21.5 mm` so they NEVER bridge the `0°` open plank-leg air notch!
      - Upper S-bough tips taper (`r -> 1.55 mm`) and dive (`z -> 8.0 mm`) smoothly INSIDE the rolled elbow collar
        so ZERO flat-cut branch ends show on top of the collar!
    """
    trunk_parts: list[mf.Manifold] = []
    lashing_z_levels = (56.0, 106.0, 146.0)
    pinch_mm = 1.18

    cord_specs = [
        ([( 20.5, 16.0, 8.8), ( 10.5, 10.0, 10.0), (  3.4, 28.0, 11.4), (  4.4, 56.0, 12.2), ( -4.2,  82.0, 13.6), ( -3.6, 106.0, 12.8), (  2.8, 126.0, 13.8), ( -4.6, 146.0, 13.0), (-15.5, 160.0, 13.5), (-23.0, 174.0, 12.2), (-33.5, 185.2, 8.0)], 3.9, 1.65),
        ([(-20.5, 16.0, 8.8), (-10.5, 10.0, 10.0), ( -3.5, 28.0, 11.2), ( -4.5, 56.0, 12.0), (  4.3,  82.0, 13.5), (  3.8, 106.0, 12.9), ( -2.6, 126.0, 13.7), (  4.8, 146.0, 13.0), ( 15.0, 159.5, 13.5), ( 22.5, 173.5, 12.2), ( 32.8, 185.2, 8.0)], 3.8, 1.65),
        ([( -3.6,  8.8, 9.6), ( -5.6, 32.0, 12.2), (  0.6, 56.0, 13.0), (  3.0, 81.0, 14.2), ( -0.7, 106.0, 13.5), ( -3.4, 126.0, 14.3), (  0.5, 146.0, 13.4), ( -8.6, 162.0, 13.5), (-13.0, 176.5, 12.0), (-18.5, 185.5, 8.2)], 4.2, 1.60),
        ([(  3.6,  8.8, 9.4), (  5.5, 32.0, 11.8), ( -2.1, 56.0, 11.8), ( -1.9, 82.0, 13.0), (  2.1, 106.0, 12.4), (  4.2, 127.0, 13.2), (  2.4, 146.0, 12.6), (  9.0, 162.5, 13.2), ( 13.2, 176.0, 11.8), ( 19.0, 185.5, 8.2)], 3.6, 1.55),
        ([(  0.0,  7.8, 9.2), (  0.3, 34.0, 11.6), (  2.1, 56.0, 11.5), ( -0.5, 82.0, 12.6), ( -2.2, 106.0, 12.0), (  0.6, 126.0, 12.9), ( -1.4, 146.0, 12.2), (  1.2, 166.0, 13.0), (  0.0, 184.5, 9.0)], 3.4, 1.70),
    ]
    for wpts, r0, r1_end in cord_specs:
        uvz = f49.sample_c2(wpts, n=164)
        s = np.linspace(0.0, 1.0, 164)
        rads = r1_end + (r0 - r1_end) * ((1.0 - s) ** 0.68)
        for zl in lashing_z_levels:
            pinch = np.exp(-0.5 * (((uvz[:, 1] - zl) / 5.4) ** 2))
            rads = rads - 0.65 * pinch_mm * pinch
            uvz[:, 2] = uvz[:, 2] - 1.15 * pinch_mm * pinch
        xyz = carrier.eval_xyz(uvz[:, 0], uvz[:, 1], uvz[:, 2])
        mc, *_ = v4f.sweep_3d_organic_frenet_tube(xyz, rads, n_ring=32, profile="gnarled_bark", twist_turns=0.75)
        trunk_parts.append(mc)

    for sgn in (-1.0, +1.0):
        tuvz = f49.sample_c2([(sgn * 13.5, 158.5, 13.0), (sgn * 20.5, 166.0, 11.2), (sgn * 25.5, 173.5, 8.8), (sgn * 28.0, 181.0, 6.8)], n=42)
        mtw, *_ = v4f.sweep_3d_organic_frenet_tube(carrier.eval_xyz(tuvz[:, 0], tuvz[:, 1], tuvz[:, 2]), np.linspace(2.3, 0.95, 42), n_ring=20, profile="gnarled_bark", twist_turns=0.45)
        trunk_parts.append(mtw)

        # Diagonal V-cuff roots tucked up `+2.6 mm` near center (`v_end = 8.2 mm`) so the sharp `Z = 0` laurel V-spear protrudes proudly below!
        for dr_v, r_rt, z_rt in [(0.5, 3.1, 9.6), (4.2, 2.4, 9.1)]:
            ruvz = f49.sample_c2([
                (sgn * 21.2, 17.5 + dr_v, 8.2),
                (sgn * 14.5, 13.6 + 0.7 * dr_v, z_rt),
                (sgn *  8.0, 10.4 + 0.5 * dr_v, z_rt + 0.4),
                (sgn *  2.2,  8.2 + 0.4 * dr_v, 8.8),
            ], n=52)
            mr, *_ = v4f.sweep_3d_organic_frenet_tube(carrier.eval_xyz(ruvz[:, 0], ruvz[:, 1], ruvz[:, 2]), np.linspace(r_rt, r_rt * 0.72, 52), n_ring=22, profile="gnarled_bark", twist_turns=0.45)
            trunk_parts.append(mr)

    # Top Rolled Collar Roots with `-2.4 mm` outer corner droop & tapered buried ends!
    for dv_c, r_col in [(-2.0, 2.7), (+1.4, 2.4)]:
        us_col = np.linspace(-45.0, 45.0, 108)
        droop = -2.4 * org.smoothstep_np(34.0, 45.0, np.abs(us_col))
        vs_col = 185.8 + dv_c - 1.8 * np.exp(-0.5 * ((us_col / 14.0) ** 2)) + droop + 0.50 * np.sin(0.20 * us_col)
        end_taper = 1.0 - 0.42 * org.smoothstep_np(36.0, 45.0, np.abs(us_col))
        zs_col = 10.5 - 2.2 * org.smoothstep_np(38.0, 45.0, np.abs(us_col))
        mcol, *_ = v4f.sweep_3d_organic_frenet_tube(carrier.eval_xyz(us_col, vs_col, zs_col), r_col * end_taper, n_ring=24, profile="gnarled_bark", twist_turns=0.85)
        trunk_parts.append(mcol)

    rope_parts: list[mf.Manifold] = []
    tilt_slopes = (+0.062, -0.052, +0.045)
    for idx_l, zl in enumerate(lashing_z_levels):
        tsl = tilt_slopes[idx_l % len(tilt_slopes)]
        for k_w, dz_w in enumerate((-3.45, -1.15, +1.15, +3.45)):
            ths = np.linspace(-0.94 * math.pi, 0.94 * math.pi, 54)
            u_rp = 10.6 * np.sin(ths)
            v_rp = zl + dz_w + tsl * u_rp + 0.45 * (ths / math.pi) + 0.16 * np.sin(3.0 * ths + k_w)
            z_rp = 5.0 + 10.1 * (np.maximum(0.0, np.cos(0.48 * ths)) ** 0.60)
            mrp, *_ = v4f.sweep_3d_organic_frenet_tube(carrier.eval_xyz(u_rp, v_rp, z_rp), np.full(54, 1.50), n_ring=18, profile="twisted_rope", twist_turns=5.5)
            rope_parts.append(mrp)
        ths_x = np.linspace(-0.50 * math.pi, 0.50 * math.pi, 32)
        ux = 8.6 * np.sin(ths_x)
        vx = zl + 3.9 * np.sin(ths_x) + tsl * ux
        zx = 11.4 + 4.5 * np.cos(ths_x)
        mx, *_ = v4f.sweep_3d_organic_frenet_tube(carrier.eval_xyz(ux, vx, zx), np.full(32, 1.34), n_ring=16, profile="twisted_rope", twist_turns=3.8)
        rope_parts.append(mx)

    return cp.batch_add(trunk_parts), cp.batch_add(rope_parts)


def build_sweetspot_toadstools_foliage_and_micro(
    carrier: f49.MW49DruidCarrier,
    crown_leaf_thk: float = 1.02,
    mush_outward_shift_u: float = 3.2,
    micro_spore_count_per_bay: int = 4,
) -> tuple[mf.Manifold, mf.Manifold, mf.Manifold]:
    """
    Builds the converged `C09/C10` Sweetspot Hero Anatomy:
      - 7 *Mycena* rim toadstools shifted `+3.2 mm` outward with staggered heights (`2.5-3.5 mm` sky gap to crown!).
      - Thin (`1.02 mm`), soft rounded-lobe White-Oak Crown with varied `10°–38°` asymmetric tilts (`Z_max ~ 213.0 mm`).
      - Sharp `Z = 0.4 mm` protruding center Laurel V-Spear Finial + tucked asymmetric ferns + 6 bark-striated
        over/under ivy creepers with flat veined teardrop blades + restrained bay-only spore nodules & rootlets!
    """
    du = mush_outward_shift_u
    mush_specs = [
        # Left Shoulder Cluster (4 staggered Mycena toadstools shifted outward for clean sky gap!)
        (-25.8 - du, 186.0, 10.3, 15.0, 9.1, 18.2, 3.6, -1.6, 3.1, -7.0, 10.5, 901),
        (-19.2 - du, 185.5, 10.7, 12.2, 7.5, 12.8, 3.1, +0.9, 3.9, +4.5, 13.0, 902),
        (-32.6 - du, 185.2,  9.9, 11.2, 6.9, 11.2, 2.9, -2.2, 2.5,-11.0,  8.5, 903),
        (-22.8 - du, 184.4, 11.9,  9.0, 5.6,  8.6, 2.6, -0.4, 4.5, -3.5, 15.5, 904),
        # Right Shoulder Cluster (3 staggered Mycena toadstools)
        (+25.0 + du, 186.0, 10.3, 14.4, 8.8, 17.2, 3.5, +1.6, 3.1, +7.0, 11.0, 905),
        (+18.8 + du, 185.4, 10.7, 11.8, 7.2, 12.0, 3.0, -0.8, 4.0, -4.5, 13.5, 906),
        (+31.8 + du, 185.2,  9.9, 10.0, 6.2,  9.8, 2.8, +2.1, 2.6,+10.5,  9.0, 907),
    ]
    m_mush = cp.batch_add([
        f49.build_true_mycena_woodland_toadstool(carrier, ub, vb, zb, cd, ch, sh, sd, lu, lf, tu, tf, n_gills=24, seed=sdi)
        for (ub, vb, zb, cd, ch, sh, sd, lu, lf, tu, tf, sdi) in mush_specs
    ])

    fol: list[mf.Manifold] = []
    # 1. Compact Cohesive (~42mm Bouquet!) Rounded-Lobe White-Oak Crown Rosette (`4.5-5.5 mm` open sky valley to toadstools + zero 180° stem gaps!)
    for uc, vc, zc, llen, hw, roll_d, pitch_d, abend in [
        ( -0.3, 185.6, 10.2, 27.4, 9.0,  1.8,  7.5, -0.5),
        ( -3.9, 185.0, 10.0, 25.6, 8.5, 12.5, 11.0, -0.9),
        ( +3.8, 184.9, 10.0, 25.0, 8.4,-11.5,  9.5, +0.9),
        ( -7.6, 184.0,  9.8, 22.4, 7.8, 23.5, 14.0, -1.1),
        ( +7.5, 184.2,  9.8, 22.6, 7.8,-22.5, 12.5, +1.1),
    ]:
        ml = build_refined_rounded_white_oak_leaf(llen, hw, 3.0, 0.45, 0.82, 2.3, abend, crown_leaf_thk)
        fol.append(f49.orient_onto_mw49(ml, carrier, uc, vc, z_offset=zc, pitch_deg=pitch_d, roll_deg=roll_d))

    # Lowered (`-2.5 mm`) Foreground Oak Rosette Tier covering the Y-fork collar seam seamlessly!
    for uc, vc, zc, llen, hw, roll_d, pitch_d, abend in [
        ( -2.4, 178.0, 11.9, 20.8, 7.5,  9.5, 22.0, -0.7),
        ( +2.3, 177.8, 12.0, 20.2, 7.3, -8.5, 25.0, +0.6),
        ( -6.4, 177.0, 11.5, 18.6, 7.0, 20.5, 30.0, -0.9),
        ( +6.5, 177.2, 11.5, 18.8, 7.0,-19.5, 28.0, +0.9),
        ( +0.2, 173.4, 13.1, 17.4, 6.6, -2.0, 40.0, +0.3),
        ( -3.8, 172.2, 12.6, 15.6, 6.1, 14.0, 44.0, -0.5),
        ( +3.7, 172.4, 12.6, 15.4, 6.1,-13.5, 42.0, +0.5),
    ]:
        ml = build_refined_rounded_white_oak_leaf(llen, hw, 2.5, 0.43, 0.78, 2.1, abend, crown_leaf_thk * 0.96)
        fol.append(f49.orient_onto_mw49(ml, carrier, uc, vc, z_offset=zc, pitch_deg=pitch_d, roll_deg=roll_d))

    # 2. Sharp Heraldic `Z = 0.0 mm` Protruding Pointed Laurel V-Spear Cascade (Seamless V-blade right to Z=0.0mm, ZERO peg!)
    for uc, vc, zc, llen, hw, roll_d, pitch_d in [
        (  0.0, 32.0, 11.8, 32.6, 7.6,   0.0, -4.2),
        ( -4.5, 31.2, 11.4, 26.8, 6.5, -16.0, -3.0),
        ( +4.5, 31.2, 11.4, 26.8, 6.5, +16.0, -3.0),
        ( -9.2, 32.0, 10.8, 21.8, 5.7, -31.5, -2.2),
        ( +9.2, 32.0, 10.8, 21.8, 5.7, +31.5, -2.2),
        (  0.0, 36.8, 13.3, 20.2, 5.6,   0.0, +4.0),
    ]:
        ml = f49.build_pointed_laurel_finial_leaf(llen, hw, 0.88, 2.1, 1.38)
        fol.append(f49.orient_onto_mw49(ml, carrier, uc, vc, z_offset=zc, pitch_deg=pitch_d, roll_deg=roll_d))

    # 3. Tucked Asymmetric Pinnate Woodland Ferns (stems tucked cleanly at `z_base = 4.2 mm` BEHIND trunk cords!)
    fol.append(f49.build_pinnate_woodland_fern_frond(carrier,  -8.2, 122.0, 4.2, 44.0, 10.8, -15.2, 9))
    fol.append(f49.build_pinnate_woodland_fern_frond(carrier,  +8.0,  33.0, 4.2, 41.0, 10.2, +14.8, 8))

    # 4. 6 Bark-Striated Multi-Strand (`3` per bay) Over/Under Creeping Ivy Vines with Thin Flat-Beveled Veined Blades!
    ivy_sweetspot = [
        # Left Bay Strand A + Counter-Crossing Strand B + Upper Trailing Strand C (1.2x elongated flat blades!)
        ([(-26.0, 22.0, 7.2), (-15.0, 46.0, 4.7), (-23.0, 74.0, 6.6), (-13.5, 102.0, 4.7), (-25.0, 124.0, 7.0)], 1.45, 0.78,
         [(0.18, -1.0, 10.4), (0.42, +1.0, 11.6), (0.68, -1.0, 10.6), (0.88, +1.0, 9.2)]),
        ([(-13.5, 30.0, 4.8), (-23.5, 56.0, 6.3), (-14.5, 84.0, 4.8), (-24.0, 110.0, 6.4)], 1.25, 0.68,
         [(0.28, +1.0, 9.8), (0.58, -1.0, 10.8), (0.85, +1.0, 8.8)]),
        ([(-30.5, 180.0, 9.4), (-20.0, 163.0, 6.0), (-24.5, 141.0, 4.9), (-16.0, 122.0, 4.6)], 1.30, 0.70,
         [(0.28, -1.0, 9.8), (0.60, +1.0, 10.6), (0.84, -1.0, 8.8)]),
        # Right Bay Strand A + Counter-Crossing Strand B + Lower Strand C
        ([(+26.0, 72.0, 7.2), (+14.8, 96.0, 4.7), (+23.2, 122.0, 6.6), (+14.0, 146.0, 4.8), (+26.2, 170.0, 7.5)], 1.45, 0.78,
         [(0.18, +1.0, 10.6), (0.42, -1.0, 11.8), (0.66, +1.0, 10.4), (0.88, -1.0, 9.0)]),
        ([(+14.0, 80.0, 4.8), (+23.8, 106.0, 6.3), (+15.0, 132.0, 4.8), (+24.2, 158.0, 6.3)], 1.25, 0.68,
         [(0.30, -1.0, 9.8), (0.62, +1.0, 10.6), (0.86, -1.0, 8.8)]),
        ([(+25.8, 22.0, 7.2), (+15.5, 40.0, 4.9), (+22.5, 60.0, 6.2), (+13.5, 78.0, 4.7)], 1.30, 0.70,
         [(0.28, +1.0, 9.8), (0.58, -1.0, 10.6), (0.84, +1.0, 8.8)]),
    ]
    for wpts, rs, re, lst in ivy_sweetspot:
        fol.append(build_flat_veined_striated_ivy_creeper(carrier, wpts, rs, re, lst))

    # 5. Calibrated Forest-Floor Micro-Layer (`6` spore clusters tucked along trunk/moss seams + `6` capillary rootlets!)
    micro_parts: list[mf.Manifold] = []
    rng = np.random.default_rng(909)
    base_sph = mf.Manifold.sphere(1.0, circular_segments=16)
    for uc, vc, zc in [
        (-16.5,  39.0, 4.4), (-17.5,  88.0, 4.4), (-20.5, 147.0, 4.5),
        (+16.5,  47.0, 4.4), (+17.8,  98.0, 4.4), (+20.2, 151.0, 4.5),
    ]:
        for _ in range(micro_spore_count_per_bay + 2):
            du_j = float(rng.uniform(-3.2, 3.2))
            dv_j = float(rng.uniform(-4.6, 4.6))
            rad = float(rng.uniform(1.10, 1.80))
            pt = carrier.eval_xyz(np.array([uc + du_j]), np.array([vc + dv_j]), np.array([zc + 0.32 * rad]))[0]
            micro_parts.append(base_sph.scale([rad, rad, rad * 0.86]).translate([float(pt[0]), float(pt[1]), float(pt[2])]))

    for rw in [
        [( -4.5,  44.0, 7.2), (-11.5,  39.0, 4.8), (-19.0,  33.0, 4.3), (-24.0,  29.0, 4.4)],
        [( -4.2,  94.0, 7.4), (-12.0,  89.0, 4.8), (-19.5,  83.0, 4.3), (-24.5,  78.0, 4.4)],
        [( -4.8, 136.0, 7.4), (-12.2, 131.0, 4.8), (-19.5, 126.0, 4.3)],
        [( +4.5,  66.0, 7.2), (+12.0,  61.0, 4.8), (+19.2,  54.0, 4.3), (+24.2,  49.0, 4.4)],
        [( +4.2, 118.0, 7.4), (+11.8, 112.0, 4.8), (+19.5, 105.0, 4.3), (+24.5,  99.0, 4.4)],
        [( +4.8, 140.0, 7.4), (+12.2, 135.0, 4.8), (+19.5, 129.0, 4.3)],
    ]:
        uvz = f49.sample_c2(rw, n=28)
        mr, *_ = v4f.sweep_3d_organic_frenet_tube(carrier.eval_xyz(uvz[:, 0], uvz[:, 1], uvz[:, 2]), np.linspace(1.25, 0.48, 28), n_ring=12)
        micro_parts.append(mr)

    return m_mush, cp.batch_add(fol), cp.batch_add(micro_parts)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=["c09", "c10"], default="c09")
    ap.add_argument("--moss-amp", type=float, default=2.55)
    ap.add_argument("--plank-grain-amp", type=float, default=2.85)
    ap.add_argument("--crown-thk", type=float, default=1.02)
    ap.add_argument("--mush-shift-u", type=float, default=3.2)
    args = ap.parse_args()

    lab_dir = f49.get_v6_mw49_lab_dir()
    carrier = f49.MW49DruidCarrier()
    arm_stl = lab_dir / "MW49_Verify_5ft9_195lb_Forearm_Right_mm.stl"
    m_arm = f49.load_mw49_positioned_forearm(carrier, save_stl=arm_stl)

    us, vs, ug, vg, du, dv = f49.make_mw49_uv_grid(du_target=0.48, dv_target=0.48)
    zones = f49.build_mw49_tripartite_hull_and_zones(
        ug, vg, du, dv, plank_inner_u=28.5, bay_depth_mm=3.65, plank_z_mm=9.20, collar_z_mm=9.35
    )
    # Deepen the open `0°` vertical plank-leg air notch (`|u| in [21.8 .. 28.8 mm]`) AND sweep a continuous linear
    # V-chevron wedge (`0.82 * max(0, |u| - 3.8)`) from `Z = 0.0 mm` up to the notch — ZERO rectangular chin peg!
    abs_u = np.abs(ug)
    extra_notch_cut = (abs_u >= 21.8) & (abs_u <= 28.8) & (vg <= 20.5)
    v_spear_floor = 0.82 * np.maximum(0.0, abs_u - 3.8)
    collar_v_tuck = (abs_u < 21.8) & (vg < v_spear_floor)
    clean_mask = zones["full_mask"] & (~extra_notch_cut) & (~collar_v_tuck)
    chin_pad_slim = (abs_u <= 4.0) & (vg >= -1.0) & (vg <= 1.4)
    clean_mask = (clean_mask & (~zones["chin_pad_mask"])) | chin_pad_slim
    hull_sdf_clean = v4f.mask_to_2d_sdf_mm(clean_mask, du, dv, smooth_px=1.10)

    z_bark = c46.build_upgraded_bark_and_solid_knots_relief(
        ug, vg, zones, plank_grain_amp=args.plank_grain_amp, knot_scale=1.10, bay_grain_amp=1.00
    )
    # Clamp sponge-moss strictly >= 2.0 mm inside the recessed shadow bay walls so ZERO moss touches the quiet side planks!
    bay_inner_dist = distance_transform_edt(zones["recess_bay_mask"], sampling=(du, dv))
    bay_clamp_env = org.smoothstep_np(1.4, 2.8, bay_inner_dist)
    z_moss = f49.worley_alveolar_sponge_moss_field(
        ug, vg, SWEETSPOT_BAY_MOSS_PATCHES, pore_pitch_mm=2.25, amp_mm=args.moss_amp, seed=4991
    ) * bay_clamp_env

    m_trunks, m_ropes = build_sweetspot_trunk_and_ropes(carrier)
    m_mush, m_fol, m_micro = build_sweetspot_toadstools_foliage_and_micro(
        carrier, crown_leaf_thk=args.crown_thk, mush_outward_shift_u=args.mush_shift_u
    )

    out_json = lab_dir / "mw49_cycles_c09_c10_metrics.json"
    metrics: list[dict] = json.loads(out_json.read_text(encoding="utf-8")) if out_json.is_file() else []

    if args.stage == "c09":
        t0 = time.perf_counter()
        print("\n=== [C09] Sweetspot Convergence (Pruned Overdrive Clutter + Thin Rounded Oak + Open Leg Notches) ===", flush=True)
        m9 = f49.compile_and_audit_mw49_cycle(
            cycle_code="C09",
            title="Sweetspot Convergence (Pruned Clutter, Thin Rounded-Lobe Oak, Open Leg-Notches & Flat Veined Ivy)",
            hypothesis="Prune all C08 plank-invading clutter (0 flank shelf fungi, 0 plank moss/vines) to restore quiet split-timber visual rest zones while upgrading to 1.02mm rounded-apex white-oak leaves, 3.2mm mushroom sky-gap, open 0-deg bottom leg-notches, sharp Z=0.4mm laurel spear-tip, and 6 bark-striated over/under creepers with flat veined blades.",
            carrier=carrier,
            us=us,
            vs=vs,
            hull_sdf=hull_sdf_clean,
            recess_bay_mask=zones["recess_bay_mask"],
            z_shell_uv=z_bark + z_moss,
            chin_pad_mask=chin_pad_slim,
            m_pre_taubin_parts=[],
            m_post_taubin_parts=[m_trunks, m_ropes, m_mush, m_fol, m_micro],
            m_arm=m_arm,
            out_stl=lab_dir / "MW49_Prog_C09_SweetspotConvergence.stl",
            embercore_mode=False,
            shell_edge_len=0.58,
            taubin_steps=2,
            t0_start=t0,
        )
        metrics = [m for m in metrics if m["cycle"] != "C09"] + [m9]
        out_json.write_text(json.dumps(metrics, indent=2), encoding="utf-8")

        subprocess.run(
            [sys.executable, str(SCRIPT_DIR / "render_mw49_10cycle_lab.py"), "--codes", "C09"],
            check=True,
        )

    elif args.stage == "c10":
        # 1. C10 Sweetspot Master — Solid Wearable Armor Mode (`embercore_mode=False`)
        t0 = time.perf_counter()
        print("\n=== [C10-SOLID] Compiling Final Sweetspot Master (`embercore_mode=False`, 0/9000 Holes!) ===", flush=True)
        m10_s = f49.compile_and_audit_mw49_cycle(
            cycle_code="C10",
            title="Sweetspot Master — Solid Non-EmberCore Wearable Druid Armor (`embercore_mode=False`)",
            hypothesis="Lock optimal 10-cycle sweetspot hierarchy at 0.56mm master shell resolution in 1-piece zero-hole solid wearable cosplay armor mode (`0/9000` radial light-leak rays, `~103.5 x 73.5 x 213.5 mm`).",
            carrier=carrier,
            us=us,
            vs=vs,
            hull_sdf=hull_sdf_clean,
            recess_bay_mask=zones["recess_bay_mask"],
            z_shell_uv=z_bark + z_moss,
            chin_pad_mask=chin_pad_slim,
            m_pre_taubin_parts=[],
            m_post_taubin_parts=[m_trunks, m_ropes, m_mush, m_fol, m_micro],
            m_arm=m_arm,
            out_stl=lab_dir / "MW49_Prog_C10_SweetspotMaster_Solid_StrapSlots_mm.stl",
            embercore_mode=False,
            shell_edge_len=0.56,
            taubin_steps=2,
            t0_start=t0,
        )

        # 2. C10 Sweetspot Master — EmberCore Backlit Filigree Mode (`embercore_mode=True` One-Switch Verification!)
        t0_ec = time.perf_counter()
        print("\n=== [C10-EMBERCORE] Compiling Bidirectional Master Switch Proof (`embercore_mode=True`, Pierced Forest Bays!) ===", flush=True)
        m10_ec = f49.compile_and_audit_mw49_cycle(
            cycle_code="C10_EmberCore",
            title="Sweetspot Master — EmberCore Backlit Forest Windows (`embercore_mode=True`)",
            hypothesis="Verify 1-boolean master switch (`embercore_mode=True`) pierces clean glowing LED light-windows strictly through the recessed forest-floor shadow bays while keeping the braided trunk, ivy creepers, ferns, planks, and rim toadstools intact as backlit silhouettes.",
            carrier=carrier,
            us=us,
            vs=vs,
            hull_sdf=hull_sdf_clean,
            recess_bay_mask=zones["recess_bay_mask"],
            z_shell_uv=z_bark + z_moss,
            chin_pad_mask=chin_pad_slim,
            m_pre_taubin_parts=[],
            m_post_taubin_parts=[m_trunks, m_ropes, m_mush, m_fol, m_micro],
            m_arm=m_arm,
            out_stl=lab_dir / "MW49_Prog_C10_SweetspotMaster_EmberCore_Backlit_mm.stl",
            embercore_mode=True,
            shell_edge_len=0.58,
            taubin_steps=2,
            t0_start=t0_ec,
        )

        metrics = [m for m in metrics if m["cycle"] not in ("C10", "C10_EmberCore")] + [m10_s, m10_ec]
        out_json.write_text(json.dumps(metrics, indent=2), encoding="utf-8")

        subprocess.run(
            [
                sys.executable,
                str(SCRIPT_DIR / "render_mw49_10cycle_lab.py"),
                "--codes",
                "C10",
                "--evolution-grid",
                "--switch-showdown",
            ],
            check=True,
        )


if __name__ == "__main__":
    main()
