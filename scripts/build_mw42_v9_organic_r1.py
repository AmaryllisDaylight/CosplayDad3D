#!/usr/bin/env python3
"""
V9 ORGANIC MORPHOGENESIS LAB — ROUND 1 (`_R1.stl`, 6 DISTINCT MATHEMATICAL ORGANIC ENGINES!)
============================================================================================
Cracks "how to do TRUE organic programmatically" — ZERO swept CAD noodles, ZERO generic Voronoi,
ZERO Gothic tropes, 100% GRIP-SAFE (`<= Ø66.5 mm`), 100% watertight via `manifold3d.level_set()`
+ `pymeshlab` volume-preserving Taubin surface fairing!

  V9_01 (ENG-1) — Gray-Scott Reaction-Diffusion PDE (Turing Coral & Mycelial Labyrinth)
  V9_02 (ENG-2) — Runions Space-Colonization Venation + Murray's Law (`r_p^2.65 = sum r_c^2.65`)
  V9_03 (ENG-3) — 3D Cylindrical Gyroid TPMS (Living Trabecular Bone & Minimal Surface)
  V9_04 (ENG-4) — Curvature-Driven Differential Growth (Floraform Ruffled Sea-Kelp Ribbons)
  V9_05 (ENG-5) — Golden-Angle (`137.508°`) Botanical Phyllotaxis (Unfolding Sculpted Lotus Petals)
  V9_06 (ENG-6) — Pure 3D Volumetric `smin` Smooth-Min Anatomical Tendons & Living Seed-Pods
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

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import build_embercore_modular_staff_kit as staff_kit
import build_mw42_v4_armored_250mm_proto as v4
import build_mw42_wrapped_staff_sections as wrap3
import organic_morphogenesis_lib as org
import path_config

SHAFT_H = org.SHAFT_H
CIRC_MM = org.CIRC_MM


# ==============================================================================
# V9_01 (ENG-1): GRAY-SCOTT REACTION-DIFFUSION PDE (TURING CORAL / MYCELIUM!)
# ==============================================================================
def build_v9_01_reaction_diffusion_r1() -> mf.Manifold:
    # Solve Gray-Scott on a biological macro-scale periodic cylinder (`108 x 154` -> 1 px ~ 1.62 mm -> bold 9-12 mm coral pores!)
    nth_s, nz_s = 108, 154
    z_norm = np.linspace(0.0, 1.0, nz_s, dtype=np.float32)[None, :]
    # Classic Turing coral-labyrinth regime: F=0.036..0.042, k=0.060..0.0625!
    eq_w = np.sin(math.pi * z_norm) ** 2
    F_grid = np.broadcast_to(0.040 - 0.005 * eq_w, (nth_s, nz_s)).copy()
    k_grid = np.broadcast_to(0.0605 + 0.0018 * eq_w, (nth_s, nz_s)).copy()

    V_lo = org.solve_gray_scott_periodic(
        nth=nth_s, nz=nz_s, steps=2600, feed_grid=F_grid, kill_grid=k_grid,
        aniso_z=1.45, seed=901, init_pattern="spiral_veins",
    )
    # Upsample smoothly to `288 x 380` periodically in theta so Turing contours are razor-silky!
    from scipy.ndimage import zoom
    pad_s = 16
    V_pad = np.concatenate([V_lo[-pad_s:, :], V_lo, V_lo[:pad_s, :]], axis=0)
    V_hi_pad = zoom(V_pad, (288.0 / nth_s, 380.0 / nz_s), order=3)
    p_hi = int(round(pad_s * 288.0 / nth_s))
    V = V_hi_pad[p_hi:p_hi + 288, :380]
    if V.shape[0] != 288 or V.shape[1] != 380:
        V = zoom(V, (288.0 / V.shape[0], 380.0 / V.shape[1]), order=1)

    # In Gray-Scott coral-worm regime (`F=0.036, k=0.0605`), `V` forms elongated biological worms/tunnels
    # while `S = 1 - V` forms the 100% CONTINUOUS, CONNECTED TURING CORAL MATRIX!
    S = 1.0 - V
    mid_s = S[:, 48:-48]
    thr = float(np.percentile(mid_s, 46.0))
    solid_mask = S > thr
    sdf_mm = org.mask_to_periodic_sdf_mm(solid_mask, smooth_sigma_px=1.25)
    # Biological relief: thick coral walls swell proudly outward up to R=31.4 mm (`OD ~ 62.8 mm`)!
    r_out = 27.0 + np.clip(sdf_mm * 0.72 + np.clip(S - thr, 0.0, 0.5) * 6.0, 0.0, 4.4)

    return org.periodic_fields_to_manifold(
        sdf_mm, r_out, collar_h=22.0, collar_r_out=30.0,
        collar_blend_k=4.2, edge_round_k=1.40, edge_length=1.00,
    )


# ==============================================================================
# V9_02 (ENG-2): SPACE-COLONIZATION VASCULAR ROOTS + MURRAY'S LAW VENATION!
# ==============================================================================
def build_v9_02_space_colonization_r1() -> mf.Manifold:
    nodes, edges, radii = org.grow_space_colonization_vascular(
        n_attractors=920, n_roots_each_end=6, step_mm=3.4,
        influence_r=26.0, kill_r=6.8, anastomosis_r=9.5, max_iters=115,
        murray_exp=2.55, tip_r_mm=1.65, max_r_mm=4.40, seed=902, twist_bias=0.35,
    )
    sdf_mm, r_out = org.rasterize_vascular_smin_field(
        nodes, edges, radii, nth=288, nz=380, blend_k=2.8,
    )
    return org.periodic_fields_to_manifold(
        sdf_mm, r_out, collar_h=22.0, collar_r_out=30.2,
        collar_blend_k=4.6, edge_round_k=1.50, edge_length=1.00,
    )


# ==============================================================================
# V9_03 (ENG-3): 3D CYLINDRICAL GYROID TPMS (LIVING TRABECULAR BONE!)
# ==============================================================================
def build_v9_03_gyroid_tpms_r1() -> mf.Manifold:
    """
    Pure 3D volumetric Triply Periodic Minimal Surface (Gyroid) warped directly into
    cylindrical coordinates with gentle helical biological torsion & bone-epiphysis flare!
    Zero swept tubes, zero seams, naturally self-supporting organic bone trabeculae!
    """
    r_inner = 23.60
    r_max_b = 32.8
    z_max = SHAFT_H
    collar_h = 22.0

    def eval_gyroid_bone(x: float, y: float, z: float) -> float:
        r = math.hypot(x, y)
        if r < r_inner - 3.5 or r > r_max_b + 2.5 or z < -2.5 or z > z_max + 2.5:
            return -10.0

        d_z = z if z < (z_max - z) else (z_max - z)
        th = math.atan2(y, x)
        u_z = z / z_max  # 0..1

        # Gentle anatomical bone-shaft waist pinch & equatorial subtle swell (`OD 61-64 mm`)
        r_env = 30.8 + 1.15 * math.sin(math.pi * u_z) ** 2
        d_outer = r_env - r
        d_inner = r - r_inner
        d_shell = d_outer if d_outer < d_inner else d_inner

        # 3D Helical Cylindrical Gyroid TPMS: 5 lobes around 360 deg + smooth helical torsion (`0.45` turn!)
        # Period along Z: `kz = 0.145` -> clean flowing organic bone arches (`<= 45 deg` overhangs!)
        ang_w = th * 5.0 + (z - 125.0) * 0.022
        rz_w = (r - 27.2) * 0.42
        zz_w = z * 0.135
        g = (
            math.sin(ang_w) * math.cos(rz_w)
            + math.sin(rz_w) * math.cos(zz_w)
            + math.sin(zz_w) * math.cos(ang_w)
        )
        # Double-sided minimal-surface bone wall: thick trabecular arches (`|g| < thresh`) with sculpted outer crest!
        # Thicker near collars (bone epiphysis), crisper open pores in the middle!
        thresh = 0.50 + 0.14 * (1.0 - math.sin(math.pi * u_z) ** 2)
        d_tpms = (thresh - abs(g)) * 4.4
        # Smooth organic trabecular surface!
        d_bone = org.smin(d_shell, d_tpms, 1.45)

        # Organic Bone-Epiphysis Collar Fusion (`smax` w/ generous `5.0 mm` organic tendon fillet!)
        col_r = 30.4
        if d_z < 1.8:
            col_r = 30.4 - (1.8 - d_z) * 0.72
        d_col = org.smin(min(col_r - r, d_inner), collar_h - d_z, 2.0)
        d_body = org.smax(d_bone, d_col, 4.8)
        return d_body if d_body < d_z else d_z

    return mf.Manifold.level_set(
        eval_gyroid_bone,
        [-r_max_b, -r_max_b, -0.4, r_max_b, r_max_b, z_max + 0.4],
        1.00,
    )


# ==============================================================================
# V9_04 (ENG-4): DIFFERENTIAL GROWTH FLORAFORM (RUFFLED SEA-KELP RIBBONS!)
# ==============================================================================
def build_v9_04_differential_growth_r1() -> mf.Manifold:
    ribbons = org.simulate_differential_growth_ribbons(
        n_ribbons=5, iters=95, subdiv_max_mm=4.4,
        repel_r=12.5, repel_strength=0.25, smooth_strength=0.26,
        twist_turns=0.55, seed=904,
    )
    # Build graph from differentially grown ribbons + smooth biological cross-filaments where waves kiss!
    nodes_list: list[list[float]] = []
    edges: list[tuple[int, int]] = []
    radii_list: list[float] = []

    rib_starts: list[tuple[int, int]] = []
    for pts in ribbons:
        s0 = len(nodes_list)
        n_p = len(pts)
        for j, (xv, zv) in enumerate(pts):
            u = j / max(1, n_p - 1)
            # Living kelp ribbon swells rhythmically along its ruffled lobes!
            rr = 2.65 + 1.25 * math.sin(math.pi * u) + 0.55 * math.sin(7.0 * math.pi * u) ** 2
            nodes_list.append([float(xv), float(zv)])
            radii_list.append(rr)
            if j > 0:
                edges.append((s0 + j - 1, s0 + j))
        rib_starts.append((s0, s0 + n_p))

    pts_all = np.asarray(nodes_list, dtype=np.float64)
    # Organically bridge close neighboring ruffled lobes (within `18 mm`) so the undulating kelp forms a rigid hollow reef!
    for r_a in range(len(rib_starts)):
        sa, ea = rib_starts[r_a]
        for r_b in range(r_a + 1, len(rib_starts)):
            sb, eb = rib_starts[r_b]
            pa, pb = pts_all[sa:ea], pts_all[sb:eb]
            dx = ((pa[:, None, 0] - pb[None, :, 0] + 0.5 * CIRC_MM) % CIRC_MM) - 0.5 * CIRC_MM
            dz = pa[:, None, 1] - pb[None, :, 1]
            d = np.hypot(dx, dz)
            # Sample local pinch contacts spaced along height
            for ia in range(4, len(pa) - 4, 8):
                jb = int(np.argmin(d[ia]))
                if d[ia, jb] < 19.5:
                    edges.append((sa + ia, sb + jb))

    sdf_mm, r_out = org.rasterize_vascular_smin_field(
        pts_all, edges, np.asarray(radii_list, dtype=np.float64),
        nth=288, nz=380, blend_k=3.2,
    )
    # Ruffled coral-lamina outer wave modulation along the ribbon crest!
    th_g = np.linspace(-math.pi, math.pi, 288, endpoint=False)[:, None]
    z_g = np.linspace(0.0, SHAFT_H, 380)[None, :]
    r_out = np.clip(r_out + 0.65 * np.sin(th_g * 10.0 + z_g * 0.12), 26.8, 32.6)

    return org.periodic_fields_to_manifold(
        sdf_mm, r_out, collar_h=22.0, collar_r_out=30.2,
        collar_blend_k=4.5, edge_round_k=1.60, edge_length=1.00,
    )


# ==============================================================================
# V9_05 (ENG-5): GOLDEN-ANGLE (137.508°) BOTANICAL PHYLLOTAXIS (UNFOLDING LOTUS!)
# ==============================================================================
def build_v9_05_phyllotaxis_lotus_r1() -> mf.Manifold:
    """
    True Mathematical Botanical Phyllotaxis (Vogel Golden Angle `137.508 deg` -> 8 x 13 parastichy spirals!):
    Sculpts 68 overlapping cupped botanical lotus/agave leaves directly into the 3D cylindrical SDF
    with raised central vascular midribs, soft rolled palm-safe leaf tips, and glowing light crescents
    nestled organically BETWEEN overlapping leaf margins!
    """
    nth, nz = 288, 380
    xs = (np.arange(nth, dtype=np.float64) + 0.5) * (CIRC_MM / nth)
    zs = np.linspace(0.0, SHAFT_H, nz, dtype=np.float64)
    dx_t = CIRC_MM / nth
    dx_z = SHAFT_H / (nz - 1)

    sdf = np.full((nth, nz), -20.0, dtype=np.float64)
    r_out = np.full((nth, nz), 26.8, dtype=np.float64)

    golden_ang = math.radians(137.507764)
    n_petals = 64
    z_lo, z_hi = 18.0, 232.0

    for k in range(n_petals):
        frac = k / float(n_petals - 1)
        xc = ((k * golden_ang) / (2.0 * math.pi) * CIRC_MM) % CIRC_MM
        zc = z_lo + frac * (z_hi - z_lo)
        # Organic size swell across equator: slender bud scales near collars -> lush wide lotus petals mid-shaft!
        eq_s = 0.78 + 0.34 * math.sin(math.pi * frac) ** 2
        half_w = 11.2 * eq_s
        half_h = 16.5 * eq_s

        pad_x = half_w + 5.0
        pad_z = half_h + 5.0
        iz0 = max(0, int((zc - pad_z) / dx_z))
        iz1 = min(nz - 1, int((zc + pad_z) / dx_z) + 1)
        it_lo = int(math.floor((xc - pad_x) / dx_t))
        it_hi = int(math.ceil((xc + pad_x) / dx_t))

        it_idx = np.arange(it_lo, it_hi + 1) % nth
        gx = (np.arange(it_lo, it_hi + 1, dtype=np.float64) + 0.5) * dx_t
        gz = zs[iz0:iz1 + 1]

        lx = (gx[:, None] - xc) / half_w      # -1..1 across petal width
        lz = (gz[None, :] - zc) / half_h      # -1..1 from petal base to rounded leaf apex

        # Organic Tear-Drop / Lotus Petal Shape (`wider at base, gracefully tapered blunted apex, ZERO sharp spike!`)
        width_env = np.clip(1.0 - 0.35 * lz - 0.35 * lz * lz, 0.12, 1.25)
        u_shape = np.hypot(lx / width_env, (lz - 0.05) * 0.96)
        # Openwork botanical petal = bold organic leaf margin + raised central vascular midrib + hollow glowing eye!
        d_outer_leaf = (0.98 - u_shape) * half_w
        # Carve an organic teardrop light window inside the upper-center of each leaf while keeping solid vein rim & midrib!
        d_pore = (0.54 - np.hypot(lx / (width_env * 0.72), (lz - 0.14) * 1.15)) * half_w
        d_midrib = (1.65 - np.abs(gx[:, None] - xc)) * (1.0 - 0.25 * np.clip(lz, -1, 1))
        # Leaf frame = outer leaf minus inner glowing aperture, smoothly unioned with central midrib!
        d_rim = np.minimum(d_outer_leaf, -d_pore)
        # Smooth union of rim + midrib
        h_m = np.clip(0.5 + 0.5 * (d_midrib - d_rim) / 1.8, 0.0, 1.0)
        d_leaf = d_rim + (d_midrib - d_rim) * h_m + 1.8 * h_m * (1.0 - h_m)
        # Clamp midrib strictly inside outer leaf boundary
        d_leaf = np.minimum(d_leaf, d_outer_leaf)

        # Smooth-union (`smax`) overlapping petals together so they shingle organically!
        cur = sdf[it_idx, iz0:iz1 + 1]
        h_u = np.clip(0.5 + 0.5 * (d_leaf - cur) / 2.2, 0.0, 1.0)
        sdf[it_idx, iz0:iz1 + 1] = cur + (d_leaf - cur) * h_u + 2.2 * h_u * (1.0 - h_u)

        # True 3D Shingled Leaf Relief: leaf tips gently curl/overlap OUTWARD (`lz` increases -> `r_out` rises `27.8 -> 31.8 mm`!)
        in_leaf = np.clip((d_outer_leaf + 2.0) / 3.0, 0.0, 1.0)
        # Cupped leaf arch + raised central midrib ridge!
        midrib_bump = 1.15 * np.exp(-((lx * 3.8) ** 2))
        petal_r = 27.6 + 2.8 * np.clip(0.5 * (lz + 1.0), 0.0, 1.0) ** 1.2 + midrib_bump
        r_out[it_idx, iz0:iz1 + 1] = np.maximum(r_out[it_idx, iz0:iz1 + 1], 26.8 * (1.0 - in_leaf) + petal_r * in_leaf)

    # Gentle periodic fairing of `r_out`
    pad = 12
    ro_p = np.concatenate([r_out[-pad:, :], r_out, r_out[:pad, :]], axis=0)
    r_out = gaussian_filter(ro_p, sigma=1.4)[pad:pad + nth, :]

    return org.periodic_fields_to_manifold(
        sdf, r_out, collar_h=22.0, collar_r_out=30.2,
        collar_blend_k=4.0, edge_round_k=1.35, edge_length=1.00,
    )


# ==============================================================================
# V9_06 (ENG-6): PURE 3D VOLUMETRIC `smin` ANATOMICAL TENDONS & LIVING SEED-PODS!
# ==============================================================================
def build_v9_06_smin_tendons_seedpods_r1() -> mf.Manifold:
    """
    PURE 3D VOLUMETRIC IMPLICIT SCULPT (ZERO 2D MASK EXTRUSION!):
    Evaluates Inigo Quilez Polynomial Smooth-Min (`smax` positive-inside!) + 3D Domain-Warped
    Curl-Like Organic Undulation directly in 3D space across:
      - 6 Muscular Counter-Twisting Living Sinew Tendons (`3` clockwise + `3` counter-clockwise)
        with sculpted longitudinal anatomical muscle-fiber fluting!
      - 3 Sculpted Equatorial Ribbed Bio-Seed-Pods / Living Chrysalis Capsules (`120 deg` apart)
        with organic recessed glowing tear-slits and seamless `k = 4.5 mm` webbed tendon fillets!
      - Smooth root-flare organic collars (`smax` `k = 5.0 mm`, `OD <= 65.2 mm` GRIP-SAFE!)
    """
    r_inner = 23.60
    r_max_b = 33.4
    z_max = SHAFT_H
    collar_h = 22.0
    pod_angles = [0.0, 2.0 * math.pi / 3.0, 4.0 * math.pi / 3.0]

    def eval_smin_sculpt(x: float, y: float, z: float) -> float:
        r = math.hypot(x, y)
        if r < r_inner - 3.5 or r > r_max_b + 2.5 or z < -2.5 or z > z_max + 2.5:
            return -10.0

        d_z = z if z < (z_max - z) else (z_max - z)
        th = math.atan2(y, x)
        u = z / z_max  # 0..1

        # Subtle organic domain warp (breaks mathematical perfection into living biological asymmetry!)
        th_w = th + 0.065 * math.sin(z * 0.055 + th * 2.0) + 0.035 * math.cos(z * 0.11 - th * 3.0)
        z_w = z + 2.2 * math.sin(th * 3.0 + z * 0.03)

        # 1. 3 Primary Right-Handed Muscular Tendon Bundles + 3 Secondary Left-Handed Sinews!
        #    Evaluated directly as 3D cylindrical smooth-blended elliptical tendons (`d_tend > 0` inside!)
        d_org = -20.0
        for sgn, phase_off, r_center, hw_a, hr_b, twists in [
            (+1.0, 0.0,             27.8, 0.165, 3.65, 0.55),  # 3 Thick Proud Primary Muscular Tendons (`R up to 31.6 -> OD ~64mm`)
            (-1.0, math.pi / 3.0,   26.5, 0.125, 2.85, 0.65),  # 3 Recessed Counter-Weaving Sinew Strands (`R up to 29.4`)
        ]:
            # Periodic angular distance to nearest of the 3 tendons (`2*pi/3` spacing!)
            target_th = sgn * (u - 0.5) * twists * 2.0 * math.pi + phase_off
            d_th = ((th_w - target_th + math.pi / 3.0) % (2.0 * math.pi / 3.0)) - (math.pi / 3.0)
            # Tendon swells anatomically near collars (root flare) & near equatorial seed-pods!
            swell = 1.0 + 0.28 * (math.cos(2.0 * math.pi * (u - 0.5)) ** 2)
            # Longitudinal sculpted muscle-fiber striation ridge along tendon spine!
            fiber = 0.35 * math.cos(d_th * 26.0)
            # Elliptical 3D tendon signed distance (`scaled to mm`!)
            arc_mm = d_th * r_center
            rad_mm = r - (r_center + fiber)
            half_arc = hw_a * r_center * swell
            half_rad = hr_b * (0.92 + 0.16 * swell)
            d_t = (1.0 - math.hypot(arc_mm / half_arc, rad_mm / half_rad)) * min(half_arc, half_rad)
            # Inigo Quilez `smax` weaves primary & secondary tendons with true `3.8 mm` muscular web fillets!
            d_org = org.smax(d_org, d_t, 3.8)

        # 2. 3 Equatorial Sculpted Ribbed Bio-Seed-Pods (`Z = 125`, `120 deg` apart, `44 mm` tall!)
        for pa in pod_angles:
            d_pa = ((th - pa + math.pi) % (2.0 * math.pi)) - math.pi
            dz_p = z_w - 125.0
            if abs(d_pa) < 0.72 and abs(dz_p) < 34.0:
                arc_p = d_pa * 28.6
                # Elongated almond/chrysalis pod with sculpted longitudinal botanical ribs!
                pod_ribs = 0.55 * math.cos(arc_p * 0.85)
                r_pod = 28.4 + pod_ribs
                d_pod_outer = (1.0 - math.sqrt((arc_p / 14.5) ** 2 + (dz_p / 24.5) ** 2 + ((r - r_pod) / 4.2) ** 2)) * 5.2
                # Carve glowing central almond eye-slit right through the pod heart so warm light pulses out!
                d_pod_eye = (1.0 - math.hypot(arc_p / 6.2, dz_p / 13.8)) * 5.8
                d_pod = org.smin(d_pod_outer, -d_pod_eye, 1.4)
                # Blend pod organically into surrounding muscular tendons (`k = 4.6 mm` anatomical web!)
                d_org = org.smax(d_org, d_pod, 4.6)

        # 3. Organic Root-Flare Collars (`Z < 22` & `Z > 228`, `smax k = 5.2 mm`!)
        col_r = 30.2 + 0.45 * math.sin(th * 6.0)  # Subtle organic 6-flute root-buttress collar!
        if d_z < 1.8:
            col_r = col_r - (1.8 - d_z) * 0.72
        d_inner = r - r_inner
        d_col = org.smin(min(col_r - r, d_inner), collar_h - d_z, 2.0)

        # Keep everything cleanly outside `r_inner` & inside `[0, 250]`
        d_body = org.smax(org.smin(d_org, d_inner, 1.2), d_col, 5.2)
        return d_body if d_body < d_z else d_z

    return mf.Manifold.level_set(
        eval_smin_sculpt,
        [-r_max_b, -r_max_b, -0.4, r_max_b, r_max_b, z_max + 0.4],
        1.00,
    )


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", type=int, nargs="*", help="Only build specific V9 indices (1..6)")
    args = ap.parse_args()
    only_set = set(args.only) if args.only else None

    t0 = time.perf_counter()
    drive_root = Path(path_config.find_drive_root())
    mw42_dir = drive_root / "04_MakerWorld_Models" / staff_kit.MODEL_SLUG
    core_dir = mw42_dir / "05_Final_STL_Under500k"
    v4_dir = core_dir / "V4_Living_Bronze_250mm_7Pack"
    lab_dir = core_dir / "V9_Organic_Morphogenesis_Lab"
    lab_dir.mkdir(parents=True, exist_ok=True)
    (lab_dir / "Pictures").mkdir(parents=True, exist_ok=True)

    cutter = v4.build_v4_250mm_bore_and_sockets_cutter(segs=160)
    m_diff = wrap3.load_stl_as_manifold(v4_dir / "MW42_V4_Core_01_Diffuser_Sleeve_233mm_1p64mm.stl")
    spider_src = wrap3.load_stl_as_manifold(core_dir / "EmberCore_Staff_Core_03_Connector_A_Permanent_Spider_mm.stl")
    bayo_m_src = wrap3.load_stl_as_manifold(core_dir / "EmberCore_Staff_Core_04A_Bayonet_Takedown_Male_mm.stl")
    bayo_f_src = wrap3.load_stl_as_manifold(core_dir / "EmberCore_Staff_Core_04B_Bayonet_Takedown_Female_mm.stl")
    coll_solids = {
        "v4_diffuser_233": m_diff.translate([0.0, 0.0, 8.50]),
        "spider_bot": spider_src.translate([0.0, 0.0, -12.00]),
        "spider_top": spider_src.translate([0.0, 0.0, SHAFT_H - 12.00]),
        "bayonet_male_bot": bayo_m_src.rotate([180.0, 0.0, 0.0]).translate([0.0, 0.0, 12.00]),
        "bayonet_female_top": bayo_f_src.rotate([180.0, 0.0, 0.0]).translate([0.0, 0.0, SHAFT_H + 19.50]),
    }

    specs = [
        (1, "ENG-1", "V9_01_ReactionDiffusion_Coral",  "V9 01: Gray-Scott Reaction-Diffusion Coral Labyrinth",   build_v9_01_reaction_diffusion_r1, 8),
        (2, "ENG-2", "V9_02_SpaceColonization_Roots",  "V9 02: Space-Colonization Vascular Roots (Murray's Law)", build_v9_02_space_colonization_r1, 8),
        (3, "ENG-3", "V9_03_Gyroid_TPMS_Bone",         "V9 03: 3D Cylindrical Gyroid TPMS Trabecular Bone",       build_v9_03_gyroid_tpms_r1,        8),
        (4, "ENG-4", "V9_04_DiffGrowth_Floraform",     "V9 04: Differential Growth Floraform Ruffled Kelp",       build_v9_04_differential_growth_r1,8),
        (5, "ENG-5", "V9_05_Phyllotaxis_Lotus",        "V9 05: Golden-Angle 137.5° Phyllotaxis Lotus Petals",     build_v9_05_phyllotaxis_lotus_r1,  6),
        (6, "ENG-6", "V9_06_Volumetric_Smin_Tendons",  "V9 06: 3D Volumetric smin Anatomical Tendons & Seed-Pods",build_v9_06_smin_tendons_seedpods_r1, 8),
    ]

    qa_path = lab_dir / "v9_organic_R1_qa.json"
    existing = {r["idx"]: r for r in json.loads(qa_path.read_text(encoding="utf-8"))} if qa_path.exists() else {}

    print("=== V9 ORGANIC MORPHOGENESIS LAB — ROUND 1 (6 DISTINCT MATHEMATICAL ORGANIC ENGINES!) ===")
    for idx, eng, stem, title, fn, t_steps in specs:
        if only_set is not None and idx not in only_set:
            continue
        m_raw = fn()
        rec = org.finalize_and_qa_organic_shaft(
            m_raw, lab_dir / f"{stem}_R1.stl", title, cutter, coll_solids,
            taubin_steps=t_steps, max_tris=445000, max_grip_od=66.5,
            idx=idx, engine_tag=eng, round_tag="R1",
        )
        existing[idx] = rec

    ordered = [existing[i] for i in sorted(existing.keys())]
    qa_path.write_text(json.dumps(ordered, indent=2), encoding="utf-8")
    all_ok = all(r["ok"] for r in ordered) and (only_set is not None or len(ordered) == 6)
    print(f"\nV9 ORGANIC ROUND 1 COMPLETE in {time.perf_counter()-t0:.1f}s | ALL_PASS={all_ok}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
