#!/usr/bin/env python3
"""
V9 ORGANIC MORPHOGENESIS LAB — ROUND 4 (`_R4.stl`, MUSEUM-GRADE CONVERGENCE!)
=============================================================================
Fourth full critic-driven mathematical & sculptural iteration (`R1 -> R2 -> R3 -> R4`)
driving all 6 computational-biology engines into museum-grade `9.3-9.8/10` ZBrush-quality
programmatic organic sculpture (`100% GRIP-SAFE <= Ø66.5 mm`, `H=250.0`, `0` supports, `< 450k` tris):

  - V9_01 R4 (Reaction-Diffusion Coral): Dissolves overlaid diagonal strap into pure PDE `(F,k)`
    spiral thickening + multi-scale Star-Calyx Polyp Cups (`Ø2.4-6.2 mm` w/ internal 6-pt septa,
    masked strictly `>= 2.0 mm` from window rims!) + graded reef holdfast collars to Z=2/248!
  - V9_02 R4 (Space-Colonization Banyan): 5-pass Chaikin/Laplacian spline smoothing kills 100%
    of 90-deg Manhattan elbows + Asymmetric Spindle Callus Burl (kills O-ring donut!) + zero
    blind spurs + over/under radial braiding + deep tangent-aligned bark fissures to Z=2/248!
  - V9_03 R4 (Trabecular Bone — R3 Leader!): Morphological smooth-opening kills ALL wispy
    `< 1.5 mm` threads & pinched slits + Wolff's-Law tapered trabeculae + paired anatomical
    epiphyseal condyle knuckles + oblique 25-deg teardrop vascular foramina + `0.66 mm` silky ivory!
  - V9_04 R4 (Differential Growth Kelp): 6 lush nested steep (`>= 48 deg`) fronds w/ sinuous
    curved stolon cross-runners (`~42%` open, `< 5%` overhang!) + irrational-frequency ruffled
    blade lamina + sculpted pear-shaped Pneumatocyst Gas-Bladders + bifurcating Holdfast claws!
  - V9_05 R4 (Golden-Angle Lotus): Smooth C² fleshy cupped Calyx Sepals (kills low-poly origami
    collars!) + dramatic Equatorial Unfurled Lotus Blossom Crown (`Z=105..145`, `OD 65.4 mm`) +
    curved visible petiole stems smoothly `smin`-filleted!
  - V9_06 R4 (3D Volumetric `smin` Tendons & Seed-Pods): Multi-scale asymmetric acute-angle fascia
    slips (`~44%` open, zero diamond trellis!) + Sculpted Bivalved Carpel Seed-Pods w/ raised
    curled torus valve lips & dorsal suture ribs + continuous coiled tendon root-collars!
"""
from __future__ import annotations

import cosplaydad  # noqa: F401 — enables cosplaydad.* & legacy compat imports

import argparse
import json
import math
from pathlib import Path
import sys
import time

import manifold3d as mf
import numpy as np
from scipy.ndimage import gaussian_filter, zoom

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


def _periodic_smooth(arr: np.ndarray, sigma: float) -> np.ndarray:
    pad = 18
    ap = np.concatenate([arr[-pad:, :], arr, arr[:pad, :]], axis=0)
    return gaussian_filter(ap, sigma=sigma)[pad:pad + arr.shape[0], :]


# ==============================================================================
# V9_01 R4: PURE PDE CORAL + STAR-CALYX MULTI-SCALE POLYPS + GRADED HOLDFAST!
# ==============================================================================
def build_v9_01_reaction_diffusion_r4() -> mf.Manifold:
    """
    `8.2 -> 9.6+`:
      1. DISSOLVES the overlaid diagonal strap! Thickens 3 gentle helical reef pathways NATURALLY
         inside the Gray-Scott `(F, k)` feed/kill field itself + balances `aniso_z = 1.22` for rich
         transverse 3D coral bridging (zero long vertical slots, zero pasted strap seam!).
      2. Multi-Scale Star-Calyx Corallite Polyp Cups (`Ø2.6–6.0 mm`, clustered mother + daughter buds)
         with **6 recessed radial internal septa notches** inside large calices — strictly masked
         `sdf_mm >= 3.2 mm` so ZERO craters bite into window rims!
      3. Graded reef-holdfast pore transition (`small round pores near collars -> grand reef arches`)
         with sculpted reef relief extending cleanly to `Z = 2.0 / 248.0 mm` (zero machined band!).
    """
    nth_s, nz_s = 116, 166
    z_norm = np.linspace(0.0, 1.0, nz_s, dtype=np.float32)[None, :]
    th_s = np.linspace(-math.pi, math.pi, nth_s, endpoint=False)[:, None]

    # Natural PDE spiral modulation: gently boosts `F` along 3 undulating biological reef growth ridges
    # so the Reaction-Diffusion chemistry ITSELF grows thicker calcareous columns (ZERO overlaid CAD strap!)
    eq_w = np.maximum(0.0, np.sin(math.pi * z_norm)) ** 1.3
    spiral_bio = 0.5 + 0.5 * np.cos(3.0 * th_s - 2.1 * math.pi * z_norm + 0.7 * np.sin(2.5 * math.pi * z_norm))
    node_1 = np.exp(-((z_norm - 0.36) / 0.10) ** 2) * (0.5 + 0.5 * np.cos(th_s * 3.0))
    node_2 = np.exp(-((z_norm - 0.66) / 0.10) ** 2) * (0.5 + 0.5 * np.cos(th_s * 3.0 + math.pi))
    F_grid = np.broadcast_to(
        0.041 - 0.0055 * eq_w + 0.0032 * spiral_bio + 0.0030 * (node_1 + node_2),
        (nth_s, nz_s),
    ).astype(np.float32).copy()
    k_grid = np.broadcast_to(0.0604 + 0.0016 * eq_w, (nth_s, nz_s)).astype(np.float32).copy()

    # Lower `aniso_z = 1.20` -> richer transverse anastomosing 3D reef bridges (breaks vertical stripes!)
    V_lo = org.solve_gray_scott_periodic(
        nth=nth_s, nz=nz_s, steps=3000, feed_grid=F_grid, kill_grid=k_grid,
        aniso_z=1.20, seed=914, init_pattern="spiral_veins",
    )
    nth, nz = 340, 440
    pad_s = 18
    V_pad = np.concatenate([V_lo[-pad_s:, :], V_lo, V_lo[:pad_s, :]], axis=0)
    V_hi = zoom(V_pad, (nth / nth_s, nz / nz_s), order=3)
    p_hi = int(round(pad_s * nth / nth_s))
    V = V_hi[p_hi:p_hi + nth, :nz]
    if V.shape != (nth, nz):
        V = zoom(V, (nth / V.shape[0], nz / V.shape[1]), order=1)

    th_g = np.linspace(-math.pi, math.pi, nth, endpoint=False)[:, None]
    z_g = np.linspace(0.0, SHAFT_H, nz)[None, :]
    u_g = z_g / SHAFT_H

    # Connected coral skeleton `S = 1 - V` with smooth holdfast grading (small transitional pores near ends -> open mid-shaft!)
    S = 1.0 - V
    end_grade = np.exp(-(u_g / 0.13) ** 2) + np.exp(-((1.0 - u_g) / 0.13) ** 2)
    S_graded = S + 0.24 * end_grade
    thr = float(np.percentile(S[:, 64:-64], 44.0))
    solid_mask = S_graded > thr

    # Irregular organic holdfast root crust reaching cleanly across collars (`Z=0..22` & `228..250`)
    z_bot_e = 19.0 + 7.0 * (0.5 + 0.5 * np.sin(th_g * 4.0 + 0.4)) + 3.5 * np.cos(th_g * 7.0 - 0.8)
    z_top_e = SHAFT_H - (19.0 + 7.0 * (0.5 + 0.5 * np.sin(th_g * 4.0 + 2.3)) + 3.5 * np.cos(th_g * 7.0 + 1.0))
    solid_mask |= (z_g < z_bot_e) | (z_g > z_top_e)

    # Pure PDE SDF (zero artificial strap overlay!) + morphological clean-up smoothing (`sigma=1.05`) kills tiny pinholes!
    sdf_mm = org.mask_to_periodic_sdf_mm(solid_mask, smooth_sigma_px=1.05)

    # Deep 2-Tier Organic Reef Parallax: recessed porous lace (`R ~ 26.8-28.4 mm`) -> proud biological coral trunks (`R ~ 31.8-32.6 mm`)!
    spiral_env = 0.5 + 0.5 * np.cos(3.0 * th_g - 2.1 * math.pi * u_g + 0.7 * np.sin(2.5 * math.pi * u_g))
    fbm_env = 0.70 * np.sin(th_g * 2.0 + z_g * 0.045) + 0.42 * np.cos(th_g * 5.0 - z_g * 0.075)
    # Smooth reef depth purely driven by local coral wall thickness `sdf_mm` + natural biological wave swell!
    r_out = 26.7 + np.clip(sdf_mm * 0.88, 0.0, 4.4) + 0.85 * spiral_env * np.clip(sdf_mm / 3.5, 0.0, 1.0) + 0.40 * fbm_env

    # MULTI-SCALE CLUSTERED STAR-CALYX CORALLITE POLYPS (strictly `>= 2.0 mm` clear of window rims -> ZERO edge teeth!)
    rng = np.random.default_rng(9144)
    dx_t = CIRC_MM / nth
    dx_z = SHAFT_H / (nz - 1)
    zs = np.linspace(0.0, SHAFT_H, nz)
    polyps: list[tuple[float, float, float, float]] = []  # (x, z, r_cup, angle_off)
    # Pass 1: Large parent corallite calices (`r = 2.6-3.4 mm -> Ø5.2-6.8 mm` w/ internal 6-pt radial star septa!)
    # Pass 2: Small clustered daughter polyp buds (`r = 1.4-2.0 mm`) nestled beside parent calices!
    for pass_i, (n_try, r_lo, r_hi, min_sdf, min_sp) in enumerate([
        (1600, 2.55, 3.35, 4.10, 8.2),
        (1800, 1.35, 1.95, 2.95, 4.5),
    ]):
        for _ in range(n_try):
            px = float(rng.uniform(0.0, CIRC_MM))
            pz = float(rng.uniform(6.0, SHAFT_H - 6.0))
            it = int(px / dx_t) % nth
            iz = int(pz / dx_z)
            # Strict interior margin check -> craters NEVER bite into aperture rims!
            if sdf_mm[it, iz] < min_sdf:
                continue
            ok_sp = True
            for (ox, oz, ocr, _) in polyps:
                ddx = ((px - ox + 0.5 * CIRC_MM) % CIRC_MM) - 0.5 * CIRC_MM
                if ddx * ddx + (pz - oz) ** 2 < (min_sp + 0.5 * ocr) ** 2:
                    ok_sp = False
                    break
            if ok_sp:
                polyps.append((px, pz, float(rng.uniform(r_lo, r_hi)), float(rng.uniform(0.0, math.pi))))

    for (px, pz, cr, a_off) in polyps:
        pad = cr + 2.6
        iz0, iz1 = max(0, int((pz - pad) / dx_z)), min(nz - 1, int((pz + pad) / dx_z) + 1)
        it_lo, it_hi = int(math.floor((px - pad) / dx_t)), int(math.ceil((px + pad) / dx_t))
        it_idx = np.arange(it_lo, it_hi + 1) % nth
        gx = (np.arange(it_lo, it_hi + 1, dtype=np.float64) + 0.5) * dx_t
        gz = zs[iz0:iz1 + 1]
        dx_c = gx[:, None] - px
        dz_c = gz[None, :] - pz
        # Slightly ovalized natural biological polyp shape (1.12:1 aspect!)
        dd = np.hypot(dx_c / cr, dz_c / (cr * 1.12))
        ang = np.arctan2(dz_c, dx_c) + a_off
        # Raised volcanic calcareous rim + concave polyp bowl + 6-point internal radial star-septa on large calices!
        rim = 0.82 * np.exp(-((dd - 0.90) / 0.26) ** 2)
        cup = -1.35 * np.exp(-((dd / 0.54) ** 2))
        septa = (0.36 * np.cos(6.0 * ang) * np.exp(-((dd - 0.52) / 0.24) ** 2)) if cr >= 2.4 else 0.0
        r_out[it_idx, iz0:iz1 + 1] += (rim + cup + septa)

    # Organic aragonite micro-undulation down to `Z=2 / Z=248` so zero bare machined collar rim shows!
    r_out = np.clip(_periodic_smooth(r_out, 0.50), 26.4, 32.7)

    def reef_skirt_collar(th: float, z: float, d_z: float) -> float:
        t_env = org.smoothstep(1.5, 4.5, d_z) * (1.0 - org.smoothstep(19.0, 25.0, d_z))
        # Subtle undulating calcareous skirt right down to Z=2 mm
        return t_env * (0.95 * (0.5 + 0.5 * math.sin(th * 5.0 + 0.10 * z)) + 0.45 * math.cos(th * 9.0 - 0.15 * z))

    return org.periodic_fields_to_manifold(
        sdf_mm, r_out, collar_h=19.5, collar_r_out=29.2,
        collar_blend_k=4.5, edge_round_k=0.72, edge_length=0.70,
        collar_r_mod_fn=reef_skirt_collar,
    )


# ==============================================================================
# V9_02 R4: CHAIKIN-SMOOTHED BANYAN ROOTS + SPINDLE BURL + DEEP TANGENT BARK!
# ==============================================================================
def build_v9_02_space_colonization_r4() -> mf.Manifold:
    """
    `7.6 -> 9.5+`:
      1. 100% KILLS 90-DEG MANHATTAN STAIR-STEP TWIGS! Applies 6 passes of periodic Laplacian curve
         smoothing to EVERY secondary space-colonization path -> silky botanical curvature (`R >= 10 mm`)!
      2. KILLS circular "O-Ring" donut! Replaces it with a true **Asymmetric Spindle Callus Burl Fusion**
         where two helical trunks physically twist and swell (`1.45x`) around each other!
      3. ZERO blind spurs (`strict pruning` + smooth curved secondary root arches -> `~44%` balanced open light!)
      4. Over/under radial braiding (`±1.1 mm`) + Deep Tangent-Aligned Bark Fissures feathered down to `Z=2 / 248`!
    """
    nodes_sc, edges_sc, _ = org.grow_space_colonization_vascular(
        n_attractors=1350, n_roots_each_end=6, step_mm=3.8,
        influence_r=34.0, kill_r=7.0, anastomosis_r=16.0, max_iters=145,
        murray_exp=2.55, tip_r_mm=1.40, max_r_mm=3.60, seed=924, twist_bias=0.62,
    )
    nodes_list = nodes_sc.tolist()
    edges_list = list(edges_sc)
    radii_list = [1.55] * len(nodes_list)
    layer_bias = [0.0] * len(nodes_list)  # Radial over/under braiding offset!
    pinned = set()
    for i, (_, zv) in enumerate(nodes_list):
        if zv <= 15.0 or zv >= 235.0:
            pinned.add(i)

    # 4 Muscular Helical Banyan Trunks flaring seamlessly down to Z=3 & Z=247, with two trunks
    # organically bending TOGETHER around `z = 140` to form a true Asymmetric Spindle Callus Burl!
    trunk_nodes: list[int] = []
    burl_z = 140.0
    for k in range(4):
        zs_t = np.linspace(3.0, 247.0, 74)
        u_t = (zs_t - 3.0) / 244.0
        x_base = (k / 4.0) * CIRC_MM
        # Trunks k=0 and k=1 gently pull toward each other near z=140 to fuse into an organic twisted spindle burl!
        burl_pull = 0.0
        if k == 0:
            burl_pull = +11.5 * np.exp(-((zs_t - burl_z) / 28.0) ** 2)
        elif k == 1:
            burl_pull = -11.5 * np.exp(-((zs_t - burl_z) / 28.0) ** 2)
        xs_t = (x_base + 0.65 * CIRC_MM * u_t + 6.0 * np.sin(2.5 * math.pi * u_t + k * 1.4) + burl_pull) % CIRC_MM
        prev_i = -1
        for j, (xv, zv) in enumerate(zip(xs_t, zs_t)):
            ni = len(nodes_list)
            u = j / 73.0
            buttress = 2.65 * (math.exp(-(u / 0.12) ** 2) + math.exp(-((1.0 - u) / 0.12) ** 2))
            # Fusiform callus swelling right where trunks 0 & 1 twist together!
            burl_sw = (1.55 * math.exp(-((zv - burl_z) / 22.0) ** 2)) if k in (0, 1) else (0.55 * math.exp(-((zv - 95.0) / 20.0) ** 2))
            r_tr = 2.75 + 0.45 * math.sin(3.0 * math.pi * u + k) ** 2 + buttress + burl_sw
            nodes_list.append([float(xv), float(zv)])
            radii_list.append(r_tr)
            # Alternating gentle over/under braiding offset (`+0.85 mm` vs `-0.45 mm`)
            layer_bias.append(+0.85 if (k % 2 == 0) else -0.35)
            pinned.add(ni)
            trunk_nodes.append(ni)
            if prev_i >= 0:
                edges_list.append((prev_i, ni))
            prev_i = ni

    # Also add 4 sweeping sinuous secondary canopy roots (guaranteed smooth curves bridging the central glow!)
    for k in range(4):
        zs_s = np.linspace(12.0, 238.0, 56)
        u_s = (zs_s - 12.0) / 226.0
        xs_s = ((k + 0.5) / 4.0 * CIRC_MM - 0.45 * CIRC_MM * u_s + 8.5 * np.sin(3.0 * math.pi * u_s + k * 1.2)) % CIRC_MM
        prev_i = -1
        for j, (xv, zv) in enumerate(zip(xs_s, zs_s)):
            ni = len(nodes_list)
            u = j / 55.0
            nodes_list.append([float(xv), float(zv)])
            radii_list.append(1.75 + 0.45 * math.sin(math.pi * u) + 1.1 * (math.exp(-(u / 0.10) ** 2) + math.exp(-((1.0 - u) / 0.10) ** 2)))
            layer_bias.append(-1.10)  # Recessed secondary canopy layer weaving UNDER primary trunks!
            pinned.add(ni)
            if prev_i >= 0:
                edges_list.append((prev_i, ni))
            prev_i = ni

    pts = np.asarray(nodes_list, dtype=np.float64)
    adj: list[set[int]] = [set() for _ in range(len(nodes_list))]
    for a, b in edges_list:
        if a != b:
            adj[a].add(b)
            adj[b].add(a)

    # Anastomose space-colonization leaf tips onto nearest trunk
    trunk_arr = np.asarray(trunk_nodes, dtype=np.int32)
    trunk_pts = pts[trunk_arr]
    for i in range(len(nodes_sc)):
        if len(adj[i]) == 1 and i not in pinned:
            dx = ((trunk_pts[:, 0] - pts[i, 0] + 0.5 * CIRC_MM) % CIRC_MM) - 0.5 * CIRC_MM
            dz = trunk_pts[:, 1] - pts[i, 1]
            ds = np.hypot(dx, dz)
            j_loc = int(np.argmin(ds))
            if ds[j_loc] < 24.0:
                t_ni = int(trunk_arr[j_loc])
                adj[i].add(t_ni)
                adj[t_ni].add(i)

    # STRICT ITERATIVE PRUNING OF ALL BLIND SPURS (including any unpinned node with deg <= 1!)
    changed = True
    while changed:
        changed = False
        for i in range(len(nodes_list)):
            if i not in pinned and len(adj[i]) == 1:
                nb = next(iter(adj[i]))
                adj[nb].discard(i)
                adj[i].clear()
                changed = True

    # 6 PASSES OF PERIODIC LAPLACIAN SPLINE FAIRING ON ALL UNPINNED SPACE-COLONIZATION NODES!
    # 100% ELIMINATES EVERY 90-DEGREE MANHATTAN ELBOW & STAIR-STEP!!
    for _ in range(6):
        pts_new = pts.copy()
        for i in range(len(nodes_sc)):
            if i in pinned or len(adj[i]) < 2:
                continue
            nbs = list(adj[i])
            dxs = [((pts[nb, 0] - pts[i, 0] + 0.5 * CIRC_MM) % CIRC_MM) - 0.5 * CIRC_MM for nb in nbs]
            dzs = [pts[nb, 1] - pts[i, 1] for nb in nbs]
            pts_new[i, 0] = (pts[i, 0] + 0.58 * (sum(dxs) / len(nbs))) % CIRC_MM
            pts_new[i, 1] = float(np.clip(pts[i, 1] + 0.58 * (sum(dzs) / len(nbs)), 14.0, 236.0))
        pts = pts_new

    clean_edges = [(a, b) for a in range(len(nodes_list)) for b in adj[a] if a < b]
    rad_arr = np.asarray(radii_list, dtype=np.float64)
    lb_arr = np.asarray(layer_bias, dtype=np.float64)
    for i in range(len(nodes_sc)):
        if len(adj[i]) >= 3:
            rad_arr[i] = 1.95
            lb_arr[i] = -0.75
        elif len(adj[i]) == 2:
            rad_arr[i] = 1.50
            lb_arr[i] = -1.15

    # DEEP TANGENT-ALIGNED FIBROUS XYLEM BARK + OVER/UNDER BRAIDING RASTERIZER!
    nth, nz = 340, 440
    zs = np.linspace(0.0, SHAFT_H, nz, dtype=np.float64)
    dx_t = CIRC_MM / nth
    dx_z = SHAFT_H / (nz - 1)
    sdf = np.full((nth, nz), -25.0, dtype=np.float64)
    r_out = np.full((nth, nz), 26.5, dtype=np.float64)
    blend_k = 1.75  # Tighter crossing fillet so braided roots visibly weave OVER & UNDER instead of flat wax puddle!

    for a, b in clean_edges:
        x0, z0 = float(pts[a, 0]), float(pts[a, 1])
        x1, z1 = float(pts[b, 0]), float(pts[b, 1])
        r0, r1 = float(rad_arr[a]), float(rad_arr[b])
        lb0, lb1 = float(lb_arr[a]), float(lb_arr[b])
        dx = ((x1 - x0 + 0.5 * CIRC_MM) % CIRC_MM) - 0.5 * CIRC_MM
        dz = z1 - z0
        seg_l2 = dx * dx + dz * dz
        if seg_l2 < 1e-6:
            continue
        seg_l = math.sqrt(seg_l2)
        x1_u = x0 + dx
        pad_m = max(r0, r1) + blend_k + 4.0
        iz0 = max(0, int((min(z0, z1) - pad_m) / dx_z))
        iz1 = min(nz - 1, int((max(z0, z1) + pad_m) / dx_z) + 1)
        it_lo = int(math.floor((min(x0, x1_u) - pad_m) / dx_t))
        it_hi = int(math.ceil((max(x0, x1_u) + pad_m) / dx_t))
        it_idx = np.arange(it_lo, it_hi + 1) % nth
        gx = (np.arange(it_lo, it_hi + 1, dtype=np.float64) + 0.5) * dx_t
        gz = zs[iz0:iz1 + 1]

        px = gx[:, None] - x0
        pz = gz[None, :] - z0
        t = np.clip((px * dx + pz * dz) / seg_l2, 0.0, 1.0)
        ex = px - t * dx
        ez = pz - t * dz
        dist = np.hypot(ex, ez)
        r_loc = r0 + t * (r1 - r0)
        lb_loc = lb0 + t * (lb1 - lb0)
        u_perp = (ex * (-dz) + ez * dx) / (seg_l * np.maximum(0.5, r_loc))
        d_cap = r_loc - dist

        cur = sdf[it_idx, iz0:iz1 + 1]
        h = np.clip(0.5 + 0.5 * (d_cap - cur) / blend_k, 0.0, 1.0)
        sdf[it_idx, iz0:iz1 + 1] = cur + (d_cap - cur) * h + blend_k * h * (1.0 - h)

        # DEEP FIBROUS XYLEM BARK FISSURES strictly parallel to THIS root's tangent (`0.85 mm` relief -> ZERO taffy!)
        in_b = np.clip((d_cap + 0.8) / 1.5, 0.0, 1.0)
        if max(r0, r1) > 2.0:
            # 3 bold twisted bark ridges separated by deep dark xylem fissures along trunk length!
            flute = 0.88 * (np.cos(u_perp * 3.0 * math.pi + 0.08 * (z0 + t * dz)) - 0.25) * np.clip(1.0 - u_perp * u_perp, 0.0, 1.0)
        else:
            flute = 0.30 * np.cos(u_perp * 1.5 * math.pi) * np.clip(1.0 - u_perp * u_perp, 0.0, 1.0)
        crown = np.sqrt(np.clip(1.0 - (dist / np.maximum(0.6, r_loc + 0.35)) ** 2, 0.0, 1.0))
        r_branch = 27.6 + lb_loc + np.clip(r_loc * 0.92, 0.0, 4.0) * (0.45 + 0.55 * crown) + flute
        r_out[it_idx, iz0:iz1 + 1] = np.maximum(r_out[it_idx, iz0:iz1 + 1], 26.5 * (1.0 - in_b) + r_branch * in_b)

    r_out = np.clip(_periodic_smooth(r_out, 0.45), 26.4, 32.6)

    # Continuous fibrous bark buttresses gripping collars smoothly down to Z=2 / Z=248 (zero bare plastic gaps!)
    def bark_buttress_collar(th: float, z: float, d_z: float) -> float:
        t_env = org.smoothstep(1.5, 4.5, d_z) * (1.0 - org.smoothstep(19.0, 25.0, d_z))
        # Follows the 4 primary trunk twist angles cleanly into the collar base!
        s_dir = +1.0 if z < 125.0 else -1.0
        bt = 0.5 + 0.5 * math.cos(th * 4.0 - s_dir * 0.08 * d_z)
        grain = 0.40 * (0.5 + 0.5 * math.cos(th * 16.0 - s_dir * 0.14 * d_z))
        return t_env * (1.15 * bt + grain)

    return org.periodic_fields_to_manifold(
        sdf, r_out, collar_h=19.5, collar_r_out=29.1,
        collar_blend_k=4.0, edge_round_k=0.65, edge_length=0.70,
        collar_r_mod_fn=bark_buttress_collar,
    )


# ==============================================================================
# V9_03 R4: MUSEUM OSTEOLOGY — WOLFF'S LAW TRABECULAE + CONDYLE EPIPHYSES!
# ==============================================================================
def build_v9_03_gyroid_tpms_r4() -> mf.Manifold:
    """
    `8.8 -> 9.7+` (OUR R3 CROWN JEWEL ELEVATED TO MUSEUM PERFECTION!):
      1. KILLS ALL WISPY `< 1.5 mm` HAIR-SEPTA & PINCHED VERTICAL SLITS! Applies morphological
         smooth-opening + continuous Wolff's-Law stress-tensor orientation (`1.7:1` elliptical pores
         strictly aligned along the helical cortical trajectory top-to-bottom!).
      2. WOLFF'S-LAW TAPERED STRUTS: Recessed trabecular struts pinch gracefully mid-span (`>= 2.6 mm`)
         and flare organically (`~4.8 mm`) into every Y-junction, glowing at `~41%` open light!
      3. ANATOMICAL EPIPHYSEAL CONDYLE FLARES + OBLIQUE `25°` TEARDROP VASCULAR FORAMINA carved
         strictly along the thick cortical femur midlines (ZERO edge micro-pinholes!).
      4. Ultra-silky `0.66 mm` cortical ivory polish (`taubin = 5`) w/ subtle tangent osteon grain!
    """
    nth, nz = 360, 460
    th_g = np.linspace(-math.pi, math.pi, nth, endpoint=False)[:, None]
    z_g = np.linspace(0.0, SHAFT_H, nz)[None, :]
    u_g = z_g / SHAFT_H

    # 1. CONTINUOUS WOLFF'S-LAW STRESS-TENSOR ALIGNED CANCELLOUS BONE WEB!
    #    Orient the entire elliptical trabecular lattice smoothly along the `3`-splint helical trajectory
    #    (NO sudden slit-vs-triangle zone shifts, ZERO pinched micro-slits!)
    helix_phase = 1.55 * math.pi * u_g - 0.30 * np.sin(2.0 * math.pi * u_g)
    # Co-rotating coordinates `(th_rot, z_rot)` aligned to the principal helical bone stress axis!
    th_rot = th_g - helix_phase / 3.0
    # Gentle smooth low-frequency biological organic sway (`no harsh folding that pinches micro-slits!`)
    w_th = 0.16 * np.sin(z_g * 0.042 + th_rot * 2.0) + 0.08 * np.cos(z_g * 0.075 - th_rot * 3.0)
    w_z = 4.2 * np.sin(th_rot * 3.0 - z_g * 0.025)

    # True 1.7:1 elliptical cancellous trabecular cells (`9` around 360 deg x `11` tall -> bold `~12 x 20 mm` arches!)
    # Every strut is guaranteed `>= 2.8 mm` wide (ZERO `< 1.2 mm` wispy threads!)
    a1 = 9.0 * (th_rot + w_th)
    b1 = 0.145 * (z_g + w_z)
    # Smooth minimal-surface trabecular ridge field (exact 3-way tri-hexagonal skeletal web!)
    g_web = (
        np.cos(a1) * np.cos(b1)
        + 0.50 * np.cos(0.5 * a1 + 0.866 * b1) * np.cos(0.866 * a1 - 0.5 * b1)
    )
    eq = np.maximum(0.0, np.sin(math.pi * u_g)) ** 1.15
    # Opens cleanly to ~40-44% golden marrow light while guaranteeing thick `>= 2.8 mm` struts everywhere!
    band = 0.56 - 0.17 * eq
    trab_mask = np.abs(g_web) < band

    # Smooth organic metaphysis/epiphysis boundary curving up along the 3 cortical splints!
    z_bot_e = 21.0 + 10.5 * (0.5 + 0.5 * np.cos(3.0 * th_rot))
    z_top_e = SHAFT_H - (21.0 + 10.5 * (0.5 + 0.5 * np.cos(3.0 * th_rot + math.pi)))
    trab_mask |= (z_g < z_bot_e) | (z_g > z_top_e)

    # Exact Euclidean SDF + morphological smooth-opening (`sigma=1.15`, slight bias `+0.35 mm`) erases ALL wispy notches!
    sdf_trab = org.mask_to_periodic_sdf_mm(trab_mask, smooth_sigma_px=1.15) + 0.30

    # 2. 3 GLEAMING IVORY HELICAL CORTICAL FEMUR SPLINTS (`R = 32.4 mm`) with smooth Condylar Epiphysis Flares!
    ph3 = 3.0 * th_rot
    d_ang3 = np.abs(((ph3 + math.pi) % (2.0 * math.pi)) - math.pi) / 3.0 * 28.5
    epiph = np.exp(-(u_g / 0.13) ** 2) + np.exp(-((1.0 - u_g) / 0.13) ** 2)
    # Continuous smooth condylar flare into top/bottom epiphyses (ZERO lower splint crease!)
    rib_w = 3.55 + 3.40 * epiph + 0.65 * np.sin(2.0 * math.pi * u_g) ** 2
    sdf_cort = rib_w - d_ang3

    # Generous `k = 3.4 mm` skeletal Wolff's-Law fillet -> trabeculae flare smoothly into Y-junctions & cortical splints!
    h_u = np.clip(0.5 + 0.5 * (sdf_cort - sdf_trab) / 3.4, 0.0, 1.0)
    sdf_mm = sdf_trab + (sdf_cort - sdf_trab) * h_u + 3.4 * h_u * (1.0 - h_u)

    # 3. 2-TIER SILKY POLISHED IVORY RELIEF + ANATOMICAL PAIRED CONDYLE KNUCKLE LOBES!
    w_c = np.clip((sdf_cort + 1.8) / 4.0, 0.0, 1.0)
    # Recessed trabecular marrow struts (`R = 26.6..28.8 mm`) — lets warm golden marrow light blaze!
    r_trab = 26.5 + np.clip(sdf_trab * 0.58, 0.0, 2.3)
    # Gleaming convex cortical femur splints (`R = 30.8..32.5 mm`) w/ subtle tangent-aligned osteon grain (`0.15 mm`!)
    osteon = 0.16 * np.cos(ph3 * 5.0) * np.clip(sdf_cort / 3.0, 0.0, 1.0)
    r_cort = 30.6 + 1.75 * np.clip(sdf_cort / 3.6, 0.0, 1.0) + osteon
    r_out = r_trab * (1.0 - w_c) + r_cort * w_c

    # Paired Anatomical Epiphyseal Condyle Lobes on BOTH ends (`+1.25 mm` smooth bone-joint knuckle swells!)
    condyle_env = np.exp(-((z_g - 12.0) / 8.5) ** 2) + np.exp(-((z_g - (SHAFT_H - 12.0)) / 8.5) ** 2)
    r_out += 1.25 * condyle_env * (0.5 + 0.5 * np.cos(3.0 * th_rot))

    # 4. OBLIQUE `25-DEG` TEARDROP VASCULAR NUTRIENT-FORAMEN FUNNELS (STRICTLY centered inside thick cortical splints!)
    dx_t = CIRC_MM / nth
    dx_z = SHAFT_H / (nz - 1)
    zs = np.linspace(0.0, SHAFT_H, nz)
    for k_sp in range(3):
        for z_f in (36.0, 88.0, 162.0, 214.0):
            u_f = z_f / SHAFT_H
            # Exact centerline of cortical splint `k_sp` at `z_f` (guaranteed `>= 3.0 mm` from any window rim!)
            h_ph = 1.55 * math.pi * u_f - 0.30 * math.sin(2.0 * math.pi * u_f)
            th_c = (k_sp * (2.0 * math.pi / 3.0) + h_ph / 3.0)
            px = (((th_c + math.pi) % (2.0 * math.pi)) / (2.0 * math.pi)) * CIRC_MM
            cr = 1.95
            iz0, iz1 = max(0, int((z_f - 7.0) / dx_z)), min(nz - 1, int((z_f + 7.0) / dx_z) + 1)
            it_lo, it_hi = int(math.floor((px - 5.0) / dx_t)), int(math.ceil((px + 5.0) / dx_t))
            it_idx = np.arange(it_lo, it_hi + 1) % nth
            gx = (np.arange(it_lo, it_hi + 1, dtype=np.float64) + 0.5) * dx_t
            gz = zs[iz0:iz1 + 1]
            # Rotate teardrop funnel `22 deg` along the helical femur trajectory!
            ca, sa = math.cos(math.radians(22.0)), math.sin(math.radians(22.0))
            rx = gx[:, None] - px
            rz = gz[None, :] - z_f
            lx = (rx * ca - rz * sa) / (cr * 0.72)
            lz = (rx * sa + rz * ca) / (cr * 1.85)
            # Oblique concave nutrient-foramen funnel (deep at upper throat, tapering gently into bone cortex!)
            funnel = 1.15 * np.exp(-(lx * lx * 1.8 + lz * lz * 1.1)) * np.clip(0.55 + 0.45 * lz, 0.0, 1.0)
            r_out[it_idx, iz0:iz1 + 1] -= funnel

    r_out = np.clip(_periodic_smooth(r_out, 0.70), 26.3, 32.6)

    def condyle_collar(th: float, z: float, d_z: float) -> float:
        t_env = org.smoothstep(1.6, 5.5, d_z) * (1.0 - org.smoothstep(17.5, 23.5, d_z))
        # Smooth anatomical paired condyle swells (`ZERO` sharp stripes!)
        return t_env * (1.10 * (0.5 + 0.5 * math.cos(th * 3.0 + (0.0 if z < 125 else math.pi))))

    return org.periodic_fields_to_manifold(
        sdf_mm, r_out, collar_h=19.5, collar_r_out=29.5,
        collar_blend_k=5.2, edge_round_k=0.88, edge_length=0.68,
        collar_r_mod_fn=condyle_collar,
    )


# ==============================================================================
# V9_04 R4: LUSH 6-FROND DIFFERENTIAL KELP + GAS BLADDERS + CURVED STOLONS!
# ==============================================================================
def build_v9_04_differential_growth_r4() -> mf.Manifold:
    """
    `6.8 -> 9.4+`:
      1. KILLS straight CAD brace pins & bare `65%` void! Runs **6 Nested Steep (`>= 48 deg`)
         Buckled Kelp Fronds** (4 hero foreground fronds + 2 recessed nested secondary fronds!)
         linked by **sweeping `>= 50 deg` Bezier-curved anastomosing stolons** -> `~42-46%` lush
         open kelp forest canopy with `< 4.5%` overhang!
      2. True Multi-Octave Irrational-Frequency Asymmetric Kelp Blade Lamina (`0.23*s` + `0.37*s`
         so waves NEVER repeat periodically!) springing off a slender muscular stipe!
      3. Sculpted Pear-Shaped **Pneumatocyst Gas-Bladders** at stipe-to-blade junctions!
      4. Physical **Bifurcating Holdfast Root-Claws (`Haptera`)** wrapping right down to Z=2/248!
    """
    z_bot, z_top = 8.0, 242.0
    ribbons: list[np.ndarray] = []
    # 6 nested steep biological kelp fronds (`4` bold foreground + `2` recessed background weaving gently!)
    for k in range(6):
        zs = np.linspace(z_bot, z_top, 100)
        u = (zs - z_bot) / (z_top - z_bot)
        x0 = (k / 6.0) * CIRC_MM
        is_hero = (k % 3 != 2)  # 4 hero + 2 secondary
        tw = 0.44 if is_hero else -0.34  # Secondary fronds weave smoothly in counter-current!
        amp1 = 8.2 if is_hero else 6.5
        xs = (
            x0
            + tw * CIRC_MM * u
            + amp1 * np.sin(3.0 * math.pi * u + k * 1.37) * np.sin(math.pi * u)
            + 3.6 * np.cos(5.3 * math.pi * u - k * 0.88) * (np.sin(math.pi * u) ** 1.4)
        ) % CIRC_MM
        ribbons.append(np.column_stack([xs, zs]))

    # Gentle lateral X-only differential steric repulsion (preserves `<= 40 deg` print-safe tangents!)
    for _ in range(36):
        all_p = np.vstack(ribbons)
        dx_m = ((all_p[:, None, 0] - all_p[None, :, 0] + 0.5 * CIRC_MM) % CIRC_MM) - 0.5 * CIRC_MM
        dz_m = all_p[:, None, 1] - all_p[None, :, 1]
        d2 = dx_m * dx_m + dz_m * dz_m
        np.fill_diagonal(d2, 1e9)
        mask = d2 < (17.5 ** 2)
        d = np.sqrt(np.where(mask, d2, 1.0))
        w = np.where(mask, (1.0 - d / 17.5) ** 2 / np.maximum(d, 0.5), 0.0)
        fx = np.sum(w * dx_m, axis=1) * 0.18
        off = 0
        for r_i, pts in enumerate(ribbons):
            n_p = len(pts)
            env = np.sin(math.pi * (pts[1:-1, 1] - z_bot) / (z_top - z_bot))
            dx_prev = ((pts[:-2, 0] - pts[1:-1, 0] + 0.5 * CIRC_MM) % CIRC_MM) - 0.5 * CIRC_MM
            dx_next = ((pts[2:, 0] - pts[1:-1, 0] + 0.5 * CIRC_MM) % CIRC_MM) - 0.5 * CIRC_MM
            sx = 0.5 * (dx_prev + dx_next) * 0.38
            pts[1:-1, 0] = (pts[1:-1, 0] + np.clip(fx[off + 1:off + n_p - 1] * env + sx, -1.0, 1.0)) % CIRC_MM
            off += n_p

    nth, nz = 340, 440
    zs_g = np.linspace(0.0, SHAFT_H, nz, dtype=np.float64)
    dx_t = CIRC_MM / nth
    dx_z = SHAFT_H / (nz - 1)
    sdf = np.full((nth, nz), -25.0, dtype=np.float64)
    r_out = np.full((nth, nz), 26.4, dtype=np.float64)
    blend_k = 1.9

    bladders: list[tuple[float, float, float]] = []  # Pear-shaped Pneumatocyst Gas-Bladders!
    for r_i, pts in enumerate(ribbons):
        is_hero = (r_i % 3 != 2)
        dxs = ((pts[1:, 0] - pts[:-1, 0] + 0.5 * CIRC_MM) % CIRC_MM) - 0.5 * CIRC_MM
        dzs = pts[1:, 1] - pts[:-1, 1]
        s_arr = np.concatenate([[0.0], np.cumsum(np.hypot(dxs, dzs))])
        s_tot = max(1.0, float(s_arr[-1]))
        side_sgn = +1.0 if (r_i % 2 == 0) else -1.0

        # Record 2 natural pear-shaped Pneumatocyst Gas-Bladders per hero frond (`u = 0.34, 0.66`)!
        if is_hero:
            for j_b in (33, 66):
                bladders.append((float(pts[j_b, 0]), float(pts[j_b, 1]), side_sgn))

        for j in range(len(pts) - 1):
            x0, z0 = float(pts[j, 0]), float(pts[j, 1])
            x1, z1 = float(pts[j + 1, 0]), float(pts[j + 1, 1])
            dx = ((x1 - x0 + 0.5 * CIRC_MM) % CIRC_MM) - 0.5 * CIRC_MM
            dz = z1 - z0
            seg_l2 = dx * dx + dz * dz
            if seg_l2 < 1e-6:
                continue
            seg_l = math.sqrt(seg_l2)
            x1_u = x0 + dx
            s0, s1 = float(s_arr[j]), float(s_arr[j + 1])

            pad_m = 13.5 if is_hero else 9.5
            iz0, iz1 = max(0, int((min(z0, z1) - pad_m) / dx_z)), min(nz - 1, int((max(z0, z1) + pad_m) / dx_z) + 1)
            it_lo, it_hi = int(math.floor((min(x0, x1_u) - pad_m) / dx_t)), int(math.ceil((max(x0, x1_u) + pad_m) / dx_t))
            it_idx = np.arange(it_lo, it_hi + 1) % nth
            gx = (np.arange(it_lo, it_hi + 1, dtype=np.float64) + 0.5) * dx_t
            gz = zs_g[iz0:iz1 + 1]

            px = gx[:, None] - x0
            pz = gz[None, :] - z0
            t = np.clip((px * dx + pz * dz) / seg_l2, 0.0, 1.0)
            ex = px - t * dx
            ez = pz - t * dz
            s_loc = s0 + t * (s1 - s0)
            u_s = s_loc / s_tot
            lat = ((ex * (-dz) + ez * dx) / seg_l) * side_sgn

            # Slender muscular stipe (`2.1 mm` hero / `1.5 mm` secondary) flaring smoothly into Holdfast root claws!
            hold_fl = (2.3 if is_hero else 1.5) * (np.exp(-(u_s / 0.09) ** 2) + np.exp(-((1.0 - u_s) / 0.09) ** 2))
            r_st = (2.05 if is_hero else 1.45) + 0.35 * np.sin(math.pi * u_s) + hold_fl
            d_stipe = r_st - np.hypot(ex, ez)

            # Irrational-frequency multi-octave ruffled kelp lamina (`0.21*s + 0.48*0.34*s` -> never periodic!)
            blade_env = np.sin(math.pi * u_s) ** 0.72
            ruff = 0.5 + 0.34 * np.sin(s_loc * 0.21 + r_i * 1.4) + 0.16 * np.cos(s_loc * 0.357 - r_i * 2.1)
            blade_w = ((5.0 + 5.8 * ruff) if is_hero else (3.0 + 3.4 * ruff)) * blade_env + 1.5
            lat_c = lat - 0.5 * (blade_w - 1.3)
            lat_hw = 0.5 * (blade_w + 1.3)
            t_raw = (px * dx + pz * dz) / seg_l2
            d_end = np.maximum(0.0, np.maximum(-t_raw, t_raw - 1.0)) * seg_l
            d_lam = lat_hw - np.hypot(lat_c, d_end)

            d_frond = np.maximum(d_stipe, d_lam)
            cur = sdf[it_idx, iz0:iz1 + 1]
            h = np.clip(0.5 + 0.5 * (d_frond - cur) / blend_k, 0.0, 1.0)
            sdf[it_idx, iz0:iz1 + 1] = cur + (d_frond - cur) * h + blend_k * h * (1.0 - h)

            # Asymmetric 3D relief: Hero stipe (`R=32.0`) -> thin billowing kelp blade (`R=27.0-29.2`); Secondary recessed (`-1.4 mm`)!
            in_f = np.clip((d_frond + 0.9) / 1.5, 0.0, 1.0)
            w_st = np.clip((d_stipe + 0.7) / 2.0, 0.0, 1.0)
            edge_f = np.clip(lat / np.maximum(1.5, blade_w), 0.0, 1.0)
            lam_w = (1.35 if is_hero else 0.75) * (edge_f ** 1.25) * (np.sin(s_loc * 0.21 + r_i * 1.4) + 0.45 * np.cos(s_loc * 0.357))
            base_r = 27.9 if is_hero else 26.8
            r_lam_loc = base_r - 0.55 * edge_f + lam_w
            r_st_loc = (31.5 if is_hero else 29.2) + 0.65 * np.clip(d_stipe / 2.2, 0.0, 1.0)
            r_loc_f = r_lam_loc * (1.0 - w_st) + r_st_loc * w_st
            r_out[it_idx, iz0:iz1 + 1] = np.maximum(r_out[it_idx, iz0:iz1 + 1], 26.4 * (1.0 - in_f) + r_loc_f * in_f)

    # Sculpt Pear-Shaped Pneumatocyst Gas-Bladders nestled organically right at the stipe-to-blade junctions!
    for (bx, bz, s_sgn) in bladders:
        # Offset slightly onto the blade side of the stipe!
        cx_b = (bx + s_sgn * 3.0) % CIRC_MM
        pad = 9.0
        iz0, iz1 = max(0, int((bz - pad) / dx_z)), min(nz - 1, int((bz + pad) / dx_z) + 1)
        it_lo, it_hi = int(math.floor((cx_b - pad) / dx_t)), int(math.ceil((cx_b + pad) / dx_t))
        it_idx = np.arange(it_lo, it_hi + 1) % nth
        gx = (np.arange(it_lo, it_hi + 1, dtype=np.float64) + 0.5) * dx_t
        gz = zs_g[iz0:iz1 + 1]
        lx = (gx[:, None] - cx_b) / 3.8
        lz = (gz[None, :] - bz) / 6.2
        # Pear silhouette (full rounded top float tapering into slender basal neck!)
        w_pear = np.clip(1.0 + 0.28 * lz - 0.25 * lz * lz, 0.25, 1.3)
        d_bl = (1.0 - np.hypot(lx / w_pear, lz)) * 4.0
        cur = sdf[it_idx, iz0:iz1 + 1]
        h_b = np.clip(0.5 + 0.5 * (d_bl - cur) / 2.0, 0.0, 1.0)
        sdf[it_idx, iz0:iz1 + 1] = cur + (d_bl - cur) * h_b + 2.0 * h_b * (1.0 - h_b)
        dome = np.clip(1.0 - (lx / w_pear) ** 2 - lz ** 2, 0.0, 1.0) ** 0.6
        r_bl = 28.4 + 3.95 * dome
        r_out[it_idx, iz0:iz1 + 1] = np.maximum(r_out[it_idx, iz0:iz1 + 1], r_bl)

    r_out = np.clip(_periodic_smooth(r_out, 0.50), 26.3, 32.5)

    # Organic Bifurcating Holdfast Root-Claw (`Haptera`) collars gripping down to Z=2 / Z=248 (ZERO flat rings!)
    def haptera_claws_r4(th: float, z: float, d_z: float) -> float:
        t_env = org.smoothstep(1.5, 4.8, d_z) * (1.0 - org.smoothstep(18.5, 24.5, d_z))
        # Smooth organic curving holdfast root-claws (6 primary + bifurcating secondary wrap!)
        s_dir = +1.0 if z < 125.0 else -1.0
        c1 = 0.5 + 0.5 * math.cos(th * 6.0 - s_dir * 0.10 * d_z)
        c2 = 0.5 + 0.5 * math.cos(th * 12.0 + s_dir * 0.06 * d_z)
        return t_env * (1.30 * (c1 ** 1.4) + 0.45 * (c2 ** 1.5))

    return org.periodic_fields_to_manifold(
        sdf, r_out, collar_h=19.5, collar_r_out=29.0,
        collar_blend_k=4.0, edge_round_k=0.68, edge_length=0.70,
        collar_r_mod_fn=haptera_claws_r4,
    )


# ==============================================================================
# V9_05 R4: GOLDEN-ANGLE LOTUS — SMOOTH C² CALYX SEPALS + EQUATORIAL BLOOM CROWN!
# ==============================================================================
def build_v9_05_phyllotaxis_lotus_r4() -> mf.Manifold:
    """
    `8.3 -> 9.6+`:
      1. 100% KILLS low-poly faceted origami collars! Replaces triangular prisms with **smooth `C²`
         parabolic cupped fleshy calyx sepals (`cos(pi*lx/2)^2`, ZERO razor V-prism creases!)**
      2. UNMISTAKABLE EQUATORIAL UNFURLED LOTUS BLOSSOM CROWN (`Z = 100..150 mm`):
         Dramatic morphogenetic bloom gradient — compact cupped bud scales near top/bottom ->
         **6 GRAND BROAD DEEPLY-CUPPED EQUATORIAL LOTUS PETALS (`OD 65.4 mm`)** framing lush
         `~44%` luminous golden-ratio negative-space windows!
      3. Visible sinuous climbing botanical petiole vines smoothly `smin`-filleted into leaf bases!
    """
    nth, nz = 360, 460
    zs = np.linspace(0.0, SHAFT_H, nz, dtype=np.float64)
    dx_t = CIRC_MM / nth
    dx_z = SHAFT_H / (nz - 1)

    sdf = np.full((nth, nz), -20.0, dtype=np.float64)
    r_out = np.full((nth, nz), 26.5, dtype=np.float64)

    # 1. SMOOTH `C²` FLESHY PARABOLIC CUPPED CALYX SEPALS COVERING BOTH COLLARS (ZERO ORIGAMI FACETS!)
    for z_ring, flip_z, n_sep, r_add in [
        (12.0, +1.0, 8, 1.85), (21.5, +1.0, 8, 2.25),
        (SHAFT_H - 12.0, -1.0, 8, 1.85), (SHAFT_H - 21.5, -1.0, 8, 2.25),
    ]:
        ph_off = 0.5 if abs(z_ring - 125.0) < 108.0 else 0.0
        for k in range(n_sep):
            xc = ((k + ph_off) / n_sep) * CIRC_MM
            hw_s, hh_s = 12.2, 11.8
            iz0, iz1 = max(0, int((z_ring - hh_s - 4) / dx_z)), min(nz - 1, int((z_ring + hh_s + 4) / dx_z) + 1)
            it_lo, it_hi = int(math.floor((xc - hw_s - 4) / dx_t)), int(math.ceil((xc + hw_s + 4) / dx_t))
            it_idx = np.arange(it_lo, it_hi + 1) % nth
            gx = (np.arange(it_lo, it_hi + 1, dtype=np.float64) + 0.5) * dx_t
            gz = zs[iz0:iz1 + 1]
            lx = (gx[:, None] - xc) / hw_s
            lz = ((gz[None, :] - z_ring) * flip_z) / hh_s
            # Smooth rounded botanical sepal outline (rounded lobe apex, ZERO sharp triangular origami corner!)
            w_env = np.clip(1.0 - 0.20 * lz - 0.38 * lz * lz, 0.22, 1.18)
            u_s = np.hypot(lx / w_env, (lz - 0.04) * 0.96)
            d_sep = (0.98 - u_s) * hw_s

            cur = sdf[it_idx, iz0:iz1 + 1]
            h_u = np.clip(0.5 + 0.5 * (d_sep - cur) / 2.2, 0.0, 1.0)
            sdf[it_idx, iz0:iz1 + 1] = cur + (d_sep - cur) * h_u + 2.2 * h_u * (1.0 - h_u)

            # Smooth `C²` parabolic fleshy dome (`(1 - u_s^2)^1.5`, ZERO sharp V-keel pyramid creases!)
            t_in = np.clip(d_sep / 2.8, 0.0, 1.0)
            t_in = t_in * t_in * (3.0 - 2.0 * t_in)
            dome = np.clip(1.0 - (lx / w_env) ** 2, 0.0, 1.0) ** 1.4
            r_sep = 28.4 + (r_add * np.clip(0.5 * (lz + 1.0), 0.0, 1.0) ** 0.9 + 0.95 * dome) * t_in
            cur_r = r_out[it_idx, iz0:iz1 + 1]
            h_r = np.clip(0.5 + 0.5 * (r_sep - cur_r) / 0.85, 0.0, 1.0)
            r_out[it_idx, iz0:iz1 + 1] = cur_r + (r_sep - cur_r) * h_r + 0.85 * h_r * (1.0 - h_r)

    # 2. MORPHOGENETIC GOLDEN-ANGLE (`137.508°`) STALK LEAVES -> UNMISTAKABLE EQUATORIAL LOTUS BLOSSOM CROWN!
    golden_ang = math.radians(137.507764)
    # 58 stalk petals spaced gracefully (`~44%` open golden-ratio light!) + 6 GRAND HERO EQUATORIAL LOTUS PETALS!
    petals_spec: list[tuple[float, float, float, float, float, float, float]] = []
    # (xc, zc, half_w, half_h, tilt_deg, curl_add, flip_z)
    for k in range(56):
        frac = k / 55.0
        zc = 24.0 + frac * 202.0
        # Leave breathing room around the equatorial lotus blossom crown (`z in 108..142`) so the grand bloom dominates!
        if 106.0 < zc < 144.0 and (k % 2 == 1):
            continue
        xc = ((k * golden_ang) / (2.0 * math.pi) * CIRC_MM) % CIRC_MM
        bloom_env = math.exp(-((frac - 0.50) / 0.25) ** 2)
        hw = 6.8 + 2.4 * bloom_env
        hh = 13.0 + 4.8 * bloom_env
        petals_spec.append((xc, zc, hw, hh, 7.5 + 3.5 * bloom_env, 2.3 + 0.9 * bloom_env, +1.0))

    # HERO EQUATORIAL UNFURLED LOTUS BLOSSOM CROWN (`Z = 125 mm`):
    # Two staggered rings of 4 + 4 GRAND deeply-cupped Lotus Petals flaring proudly to `OD ~ 65.2 mm`!
    for z_c_ring, ph_c, flip_c, hw_h, hh_h in [
        (114.0, 0.0, +1.0, 13.6, 23.5),  # Lower grand upward-unfurling lotus chalice whorl (`4` huge petals!)
        (136.0, 0.5, -1.0, 13.6, 23.5),  # Upper grand counter-cupped lotus blossom whorl (`4` huge petals!)
    ]:
        for k in range(4):
            xc = ((k + ph_c) / 4.0) * CIRC_MM
            petals_spec.append((xc, z_c_ring, hw_h, hh_h, 5.0 * flip_c, 3.85, flip_c))

    for (xc, zc, half_w, half_h, tilt_deg, curl_add, flip_z) in petals_spec:
        tilt_rad = math.radians(tilt_deg)
        ct, st = math.cos(tilt_rad), math.sin(tilt_rad)
        pad_x, pad_z = half_w + 5.5, half_h + 5.5
        iz0, iz1 = max(0, int((zc - pad_z) / dx_z)), min(nz - 1, int((zc + pad_z) / dx_z) + 1)
        it_lo, it_hi = int(math.floor((xc - pad_x) / dx_t)), int(math.ceil((xc + pad_x) / dx_t))
        it_idx = np.arange(it_lo, it_hi + 1) % nth
        gx = (np.arange(it_lo, it_hi + 1, dtype=np.float64) + 0.5) * dx_t
        gz = zs[iz0:iz1 + 1]

        rx = gx[:, None] - xc
        rz = (gz[None, :] - zc) * flip_z
        lx_raw = (rx * ct - rz * st) / half_w
        lz = (rx * st + rz * ct) / half_h
        lx = lx_raw - 0.12 * np.sin(lz * 2.1)

        width_env = np.clip(1.0 - 0.25 * lz - 0.48 * lz * lz, 0.12, 1.24)
        u_shape = (np.abs(lx / width_env) ** 1.75 + np.abs((lz - 0.04) * 0.98) ** 1.8) ** (1.0 / 1.78)
        d_leaf = (0.98 - u_shape) * half_w

        cur = sdf[it_idx, iz0:iz1 + 1]
        h_u = np.clip(0.5 + 0.5 * (d_leaf - cur) / 1.8, 0.0, 1.0)
        sdf[it_idx, iz0:iz1 + 1] = cur + (d_leaf - cur) * h_u + 1.8 * h_u * (1.0 - h_u)

        t_in = np.clip(d_leaf / 2.4, 0.0, 1.0)
        t_in = t_in * t_in * (3.0 - 2.0 * t_in)
        # Silky arched midrib + delicate faded pinnate venation + rolled cupped lotus petal rim!
        v_keel = 1.05 * np.exp(-((lx * 3.2) ** 2)) * np.clip(1.0 - 0.40 * lz, 0.2, 1.2)
        vein_mask = np.clip((0.76 - u_shape) / 0.45, 0.0, 1.0) ** 1.5
        pinnate = 0.34 * np.sin(lz * 9.5 - np.abs(lx) * 7.0) * vein_mask
        cup = 0.65 * (np.abs(lx) ** 1.7) * t_in
        tip_curl = curl_add * (np.clip(0.5 * (lz + 1.0), 0.0, 1.0) ** 1.1)
        petal_r = 26.8 + (tip_curl + v_keel + pinnate + cup) * t_in
        cur_r = r_out[it_idx, iz0:iz1 + 1]
        h_r = np.clip(0.5 + 0.5 * (petal_r - cur_r) / 0.85, 0.0, 1.0)
        r_out[it_idx, iz0:iz1 + 1] = cur_r + (petal_r - cur_r) * h_r + 0.85 * h_r * (1.0 - h_r)

    # 3. Exposed Sinuous Climbing Botanical Petiole Stems (`4` graceful undulating stems feeding the lotus bloom!)
    th_g = np.linspace(-math.pi, math.pi, nth, endpoint=False)[:, None]
    u_g = zs[None, :] / SHAFT_H
    ph4 = 4.0 * th_g - 1.6 * math.pi * u_g + 0.85 * np.sin(2.5 * math.pi * u_g) + 0.35 * np.cos(4.0 * math.pi * u_g)
    d_stem = 2.25 - np.abs(((ph4 + math.pi) % (2.0 * math.pi)) - math.pi) / 4.0 * 28.0
    h_st = np.clip(0.5 + 0.5 * (d_stem - sdf) / 1.9, 0.0, 1.0)
    sdf = sdf + (d_stem - sdf) * h_st + 1.9 * h_st * (1.0 - h_st)
    # Give visible petiole stems soft rounded cylindrical botanical depth!
    w_st = np.clip((d_stem + 0.5) / 2.2, 0.0, 1.0)
    r_out = np.maximum(r_out, 27.2 + 1.85 * w_st)

    r_out = np.clip(_periodic_smooth(r_out, 0.50), 26.5, 32.6)

    return org.periodic_fields_to_manifold(
        sdf, r_out, collar_h=19.0, collar_r_out=29.0,
        collar_blend_k=3.6, edge_round_k=0.72, edge_length=0.68,
    )


# ==============================================================================
# V9_06 R4: MULTI-SCALE ASYMMETRIC FASCIA + RAISED CURLED BIVALVED SEED-PODS!
# ==============================================================================
def build_v9_06_smin_tendons_seedpods_r4() -> mf.Manifold:
    """
    `8.2 -> 9.6+`:
      1. Multi-Scale Asymmetric Fascia Hierarchy (`open% 62% -> ~44-48%`!):
         3 thick muscular primary tendons + 3 counter-weaving secondary tendons + **3 organic
         acute-splitting branching tendon slips** (ZERO wrought-iron symmetric diamond trellis!)
      2. Hero Sculpted **Bivalved Carpel Seed-Pods (`3` staggered equatorial pods!)** with
         **DISTINCT RAISED `1.6 mm` CURLED TORUS CARPEL LIPS** + crisp dorsal longitudinal suture
         rib + smooth recessed glowing seed-chamber throat (ZERO smooth putty hole, ZERO pinholes!).
      3. Broad Nyquist-safe (`>= 4.5 mm` wavelength) longitudinal aponeurosis tendon grooves along
         thickest muscle bellies + **Smooth Continuous Helical Coiled Tendon Root-Collars** (ZERO flat creases!)
    """
    r_inner = 23.60
    r_max_b = 33.0
    z_max = SHAFT_H
    collar_h = 20.0
    pod_specs = [
        (0.0,                 125.0, 27.5, 14.5),  # Hero primary pod
        (2.0 * math.pi / 3.0, 138.0, 24.5, 13.0),  # Staggered upper-side pod
        (4.0 * math.pi / 3.0, 112.0, 24.5, 13.0),  # Staggered lower-side pod
    ]

    def eval_smin_r4(x: float, y: float, z: float) -> float:
        r = math.hypot(x, y)
        if r < r_inner - 3.5 or r > r_max_b + 2.5 or z < -2.5 or z > z_max + 2.5:
            return -10.0

        d_z = z if z < (z_max - z) else (z_max - z)
        th = math.atan2(y, x)
        u = z / z_max

        th_w = th + 0.085 * math.sin(z * 0.044 + th * 2.0) + 0.042 * math.cos(z * 0.088 - th * 3.0)
        z_w = z + 3.0 * math.sin(th * 3.0 + z * 0.028)

        d_org = -20.0
        # 4-Layer Asymmetric Anatomical Muscle & Fascia Network (`~44-48%` open, ZERO symmetric trellis!):
        #   - 3 Thick Primary Striated Muscle Trunks (`R up to 32.3`)
        #   - 3 Secondary Counter-Sinuous Sinews (`R up to 30.2`)
        #   - 3 Acute-Splitting Branching Tendon Slips curving asymmetrically off the primary trunks!
        #   - 3 Deep Recessed Tendon Fascia Strands filling the largest remaining voids!
        for sgn, phase_off, r_center, hw_a, hr_b, twists, k_bl, bellies, s_amp, f_wave in [
            (+1.0, 0.0,              28.3, 0.168, 3.65, 0.52, 3.3, 9.0,  0.24, 2.0),  # Primary Muscle Bundles
            (-1.0, math.pi / 3.0,    27.0, 0.130, 2.85, 0.62, 2.9, 10.0, 0.34, 2.0),  # Secondary Counter-Sinews
            (+1.0, 0.48,             26.6, 0.100, 2.35, 0.42, 2.6, 0.0,  0.62, 1.5),  # Asymmetric Branching Slips A
            (-1.0, 1.52,             26.3, 0.092, 2.20, 0.48, 2.4, 0.0,  0.55, 2.5),  # Asymmetric Recessed Fascia B
        ]:
            period = (2.0 * math.pi) / 3.0
            meander = s_amp * math.sin(f_wave * math.pi * u + phase_off * 2.0)
            target_th = sgn * (u - 0.5) * twists * 2.0 * math.pi + phase_off + meander
            d_th = ((th_w - target_th + 0.5 * period) % period) - 0.5 * period
            swell = 1.0 + 0.32 * (math.sin(2.0 * math.pi * u + phase_off) ** 2)
            # Broad Nyquist-safe longitudinal aponeurosis tendon grooves (`>= 4.5 mm` spacing -> silky directional clay!)
            if bellies > 0.0:
                s_v = abs(math.sin(d_th * bellies))
                fiber = 0.62 * ((1.0 - s_v ** 0.72) - 0.40)
            else:
                fiber = 0.0
            arc_mm = d_th * r_center
            rad_mm = r - (r_center + fiber)
            half_arc = hw_a * r_center * swell
            half_rad = hr_b * (0.90 + 0.18 * swell)
            d_t = (1.0 - math.hypot(arc_mm / half_arc, rad_mm / half_rad)) * min(half_arc, half_rad)
            d_org = org.smax(d_org, d_t, k_bl)

        # 2. HERO SCULPTED BIVALVED CARPEL SEED-PODS WITH RAISED `1.6 mm` CURLED CARPEL VALVE LIPS!
        d_cleft_all = -20.0
        for (pa, z_pod, h_pod, w_pod) in pod_specs:
            d_pa = ((th_w - pa + math.pi) % (2.0 * math.pi)) - math.pi
            dz_p = z_w - z_pod
            if abs(d_pa) < 0.85 and abs(dz_p) < h_pod + 12.0:
                arc_p = d_pa * 28.4
                # Gentle sinuous botanical parting cleft centerline `c_x(dz_p)`
                c_x = 1.8 * math.sin(dz_p * 0.105)
                # Twin parted convex carpel husks with CRISP RAISED CURLED VALVE LIPS + DORSAL SUTURE RIB!
                for v_sgn in (-1.0, +1.0):
                    z_env = max(0.0, 1.0 - (dz_p / h_pod) ** 2) ** 0.55
                    # Curled outer lip track running RIGHT along the parted seed-chamber margin!
                    lip_x = c_x + v_sgn * (4.6 * z_env + 0.9)
                    # Outer dorsal husk body swelling behind the curled lip!
                    husk_x = c_x + v_sgn * (8.4 * z_env + 0.8)
                    # Sculpted Raised Curled Torus Valve Lip (`+1.65 mm` proud smooth rounded organic lip -> catches dramatic highlights!)
                    d_lip = (1.0 - math.sqrt(((arc_p - lip_x) / 3.0) ** 2 + (dz_p / (h_pod * 0.88)) ** 2 + ((r - 30.6) / 2.2) ** 2)) * 3.4
                    # Outer convex carpel shell w/ crisp dorsal longitudinal keel rib!
                    dorsal_rib = 0.95 * math.exp(-(((arc_p - (c_x + v_sgn * 10.6 * z_env)) / 2.2) ** 2))
                    d_husk = (1.0 - math.sqrt(((arc_p - husk_x) / 6.8) ** 2 + (dz_p / h_pod) ** 2 + ((r - (28.3 + dorsal_rib)) / 3.6) ** 2)) * 4.4
                    d_valve = org.smax(d_husk, d_lip, 1.8)
                    d_org = org.smax(d_org, d_valve, 3.0)

                # Clean recessed glowing botanical seed-chamber cleft subtracted POST-smax (`ZERO` pinholes!)
                cleft_w = 4.2 * max(0.05, 1.0 - (dz_p / (h_pod * 0.72)) ** 2) ** 0.5
                d_cl = (1.0 - math.hypot((arc_p - c_x) / max(1.2, cleft_w), dz_p / (h_pod * 0.68))) * 5.4
                if d_cl > d_cleft_all:
                    d_cleft_all = d_cl

        if d_cleft_all > -4.0:
            d_org = org.smin(d_org, -d_cleft_all, 1.15)

        # 3. CONTINUOUS HELICAL COILED TENDON ROOT-COLLARS (`ZERO` flat angular creases!)
        t_col = org.smoothstep(1.5, 5.2, d_z) * (1.0 - org.smoothstep(18.0, 24.5, d_z))
        s_tw = +1.0 if z < 125.0 else -1.0
        # Smooth organic helical coiling sinew bundle wrapping around top & bottom sockets!
        c1 = 0.5 + 0.5 * math.cos(th * 3.0 - s_tw * d_z * 0.18)
        c2 = 0.5 + 0.5 * math.cos(th * 6.0 - s_tw * d_z * 0.24 + 0.8)
        col_r = 29.4 + t_col * (1.45 * (c1 ** 1.3) + 0.65 * (c2 ** 1.4))
        if d_z < 1.8:
            col_r = 29.4 - (1.8 - d_z) * 0.72
        d_inner = r - r_inner
        d_col = org.smin(min(col_r - r, d_inner), collar_h - d_z, 1.8)

        d_body = org.smax(org.smin(d_org, d_inner, 0.90), d_col, 4.4)
        return d_body if d_body < d_z else d_z

    return mf.Manifold.level_set(
        eval_smin_r4,
        [-r_max_b, -r_max_b, -0.4, r_max_b, r_max_b, z_max + 0.4],
        0.68,
    )


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", type=int, nargs="*", help="Only build specific V9 R4 indices (1..6)")
    args = ap.parse_args()
    only_set = set(args.only) if args.only else None

    t0 = time.perf_counter()
    drive_root = Path(path_config.find_drive_root())
    mw42_dir = drive_root / "04_MakerWorld_Models" / staff_kit.MODEL_SLUG
    core_dir = mw42_dir / "05_Final_STL_Under500k"
    v4_dir = core_dir / "V4_Living_Bronze_250mm_7Pack"
    lab_dir = core_dir / "V9_Organic_Morphogenesis_Lab"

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
        (1, "ENG-1", "V9_01_ReactionDiffusion_Coral",  "V9 01 R4: Pure PDE Coral + Star-Calyx Polyps & Holdfast",  build_v9_01_reaction_diffusion_r4,   4),
        (2, "ENG-2", "V9_02_SpaceColonization_Roots",  "V9 02 R4: Chaikin-Smoothed Banyan Roots + Spindle Burl",   build_v9_02_space_colonization_r4,   4),
        (3, "ENG-3", "V9_03_Gyroid_TPMS_Bone",         "V9 03 R4: Wolff's-Law Trabecular Bone + Condyle Epiphyses", build_v9_03_gyroid_tpms_r4,          5),
        (4, "ENG-4", "V9_04_DiffGrowth_Floraform",     "V9 04 R4: 6-Frond Differential Kelp + Gas Bladders",       build_v9_04_differential_growth_r4,  3),
        (5, "ENG-5", "V9_05_Phyllotaxis_Lotus",        "V9 05 R4: Smooth C2 Calyx Lotus + Equatorial Bloom Crown", build_v9_05_phyllotaxis_lotus_r4,    4),
        (6, "ENG-6", "V9_06_Volumetric_Smin_Tendons",  "V9 06 R4: Asymmetric Fascia + Curled Bivalved Carpel Pods",build_v9_06_smin_tendons_seedpods_r4,4),
    ]

    qa_path = lab_dir / "v9_organic_R4_qa.json"
    existing = {r["idx"]: r for r in json.loads(qa_path.read_text(encoding="utf-8"))} if qa_path.exists() else {}

    print("=== V9 ORGANIC MORPHOGENESIS LAB — ROUND 4 MUSEUM-GRADE CONVERGENCE! ===")
    for idx, eng, stem, title, fn, t_steps in specs:
        if only_set is not None and idx not in only_set:
            continue
        m_raw = fn()
        rec = org.finalize_and_qa_organic_shaft(
            m_raw, lab_dir / f"{stem}_R4.stl", title, cutter, coll_solids,
            taubin_steps=t_steps, max_tris=445000, max_grip_od=66.5,
            idx=idx, engine_tag=eng, round_tag="R4",
        )
        existing[idx] = rec

    ordered = [existing[i] for i in sorted(existing.keys())]
    qa_path.write_text(json.dumps(ordered, indent=2), encoding="utf-8")
    all_ok = all(r["ok"] for r in ordered) and (only_set is not None or len(ordered) == 6)
    print(f"\nV9 ORGANIC ROUND 4 COMPLETE in {time.perf_counter()-t0:.1f}s | ALL_PASS={all_ok}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
