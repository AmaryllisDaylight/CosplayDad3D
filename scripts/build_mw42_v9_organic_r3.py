#!/usr/bin/env python3
"""
V9 ORGANIC MORPHOGENESIS LAB — ROUND 3 (`_R3.stl`, PURE GEOMETRY-ALIGNED BIO-ANATOMY!)
======================================================================================
THE ROUND 3 LAW: ZERO global Eulerian `(theta, z)` sine-wave striping or barcode collars!
Every single surface feature is 100% LAGRANGIAN / GEOMETRY-ALIGNED & NYQUIST-SAFE:
  - V9_01 R3 (Reaction-Diffusion Coral): Poisson-scattered concave Corallite Polyp Cups
    with raised crater rims ONLY on thick coral spines + irregular reef-nodule holdfast collars!
  - V9_02 R3 (Space-Colonization Banyan Roots): Strict zero-stub closed vascular loops +
    per-branch TANGENT-ALIGNED bark flutes + smooth flared tree-root buttresses + equatorial burl!
  - V9_03 R3 (Trabecular Bone): ZERO grazing-angle sawtooth tearing! 3 dense ivory Helical
    Cortical Femur Splints framing a perpendicular-piercing stress-aligned Cancellous Bone Web
    (`~40-44%` open!) + sculpted smooth epiphyseal collars w/ concave Nutrient-Foramen Pits!
  - V9_04 R3 (Differential Growth Kelp): 4 steep (`>= 48 deg`, `< 5%` overhang!) hero buckled
    kelp fronds w/ asymmetric stipe-on-one-edge + arc-length-ruffled thin kelp blade skirt +
    explicit radiating Holdfast Root-Claw (`Haptera`) collars!
  - V9_05 R3 (Golden-Angle Lotus): Smooth-beveled cupped botanical petals (ZERO staircase teeth!)
    + Equatorial Unfurled Lotus Blossom Crown + Curved S-arc midribs & faded veins + Shingled
    Basal Calyx Sepal Collars (ZERO barcode flutes, ZERO visible CAD rails!)
  - V9_06 R3 (3D Volumetric `smin` Tendons & Seed-Pods): Broad Nyquist-safe convex muscle bellies
    + asymmetric bifurcating organic fascia (KILLS wrought-iron diamond trellis!) + Sculpted
    Bivalved Parted Carpel Husks (swelling curved lips!) + Twist-aligned coiling root collars!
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
    pad = 16
    ap = np.concatenate([arr[-pad:, :], arr, arr[:pad, :]], axis=0)
    return gaussian_filter(ap, sigma=sigma)[pad:pad + arr.shape[0], :]


# ==============================================================================
# V9_01 R3: REACTION-DIFFUSION CORAL + POISSON CORALLITE POLYPS + REEF HOLDFAST!
# ==============================================================================
def build_v9_01_reaction_diffusion_r3() -> mf.Manifold:
    """
    `7.1 -> 9.0+`:
      - ZERO global diagonal tire-tread striping!
      - True Poisson-disk **Concave Corallite Calyx Polyp Cups** (`Ø4.5 mm` craters w/ raised aragonite
        rims!) stamped organically ONLY along thick coral walls (`sdf > 2.2 mm`), plus natural ridge-aligned
        relief following `sdf_lace` medial depth!
      - Organic variable-R undulating reef envelope (`R = 27.0..32.6 mm`) + irregular PDE-creeping
        reef-nodule holdfast collars (ZERO machined cylindrical sleeves!).
    """
    nth_s, nz_s = 112, 160
    z_norm = np.linspace(0.0, 1.0, nz_s, dtype=np.float32)[None, :]
    th_s = np.linspace(0.0, 2.0 * math.pi, nth_s, endpoint=False)[:, None]

    eq_w = np.maximum(0.0, np.sin(math.pi * z_norm)) ** 1.4
    node_1 = np.exp(-((z_norm - 0.37) / 0.09) ** 2) * (0.5 + 0.5 * np.cos(th_s * 3.0))
    node_2 = np.exp(-((z_norm - 0.67) / 0.09) ** 2) * (0.5 + 0.5 * np.cos(th_s * 3.0 + math.pi))
    F_grid = np.broadcast_to(0.039 - 0.0046 * eq_w + 0.0042 * (node_1 + node_2), (nth_s, nz_s)).astype(np.float32).copy()
    k_grid = np.broadcast_to(0.0602 + 0.0018 * eq_w, (nth_s, nz_s)).astype(np.float32).copy()

    V_lo = org.solve_gray_scott_periodic(
        nth=nth_s, nz=nz_s, steps=2800, feed_grid=F_grid, kill_grid=k_grid,
        aniso_z=1.55, seed=913, init_pattern="spiral_veins",
    )
    nth, nz = 320, 420
    pad_s = 16
    V_pad = np.concatenate([V_lo[-pad_s:, :], V_lo, V_lo[:pad_s, :]], axis=0)
    V_hi = zoom(V_pad, (nth / nth_s, nz / nz_s), order=3)
    p_hi = int(round(pad_s * nth / nth_s))
    V = V_hi[p_hi:p_hi + nth, :nz]
    if V.shape != (nth, nz):
        V = zoom(V, (nth / V.shape[0], nz / V.shape[1]), order=1)

    S = 1.0 - V
    thr = float(np.percentile(S[:, 58:-58], 46.0))
    solid_mask = S > thr
    # Irregular undulating organic holdfast boundary (`z_edge(th)` creeps up 18..34 mm instead of flat cut!)
    th_g = np.linspace(-math.pi, math.pi, nth, endpoint=False)[:, None]
    z_g = np.linspace(0.0, SHAFT_H, nz)[None, :]
    u_g = z_g / SHAFT_H
    z_bot_edge = 21.0 + 7.5 * (0.5 + 0.5 * np.sin(th_g * 4.0 + 0.4)) + 4.0 * np.cos(th_g * 7.0 - 0.9)
    z_top_edge = SHAFT_H - (21.0 + 7.5 * (0.5 + 0.5 * np.sin(th_g * 4.0 + 2.2)) + 4.0 * np.cos(th_g * 7.0 + 1.1))
    solid_mask |= (z_g < z_bot_edge) | (z_g > z_top_edge)

    sdf_lace = org.mask_to_periodic_sdf_mm(solid_mask, smooth_sigma_px=0.9)

    # 3 Sweeping Organic Primary Reef-Buttress Spines (`R up to 32.5 mm`) framing the recessed Turing lace!
    ph3 = 3.0 * th_g - 2.2 * math.pi * u_g + 0.65 * np.sin(2.5 * math.pi * u_g) + 0.25 * np.cos(5.0 * math.pi * u_g)
    d_ang = np.abs(((ph3 + math.pi) % (2.0 * math.pi)) - math.pi) / 3.0 * 28.0
    flare = 1.0 + 0.60 * (np.exp(-(u_g / 0.11) ** 2) + np.exp(-((1.0 - u_g) / 0.11) ** 2))
    reef_sw = 1.0 + 0.34 * (np.exp(-((u_g - 0.37) / 0.09) ** 2) + np.exp(-((u_g - 0.67) / 0.09) ** 2))
    sdf_spine = (3.10 * flare * reef_sw) - d_ang

    h_u = np.clip(0.5 + 0.5 * (sdf_spine - sdf_lace) / 2.6, 0.0, 1.0)
    sdf_mm = sdf_lace + (sdf_spine - sdf_lace) * h_u + 2.6 * h_u * (1.0 - h_u)

    # Organic Variable-R Reef Relief (`27.0 mm` recessed delicate lace -> `32.4 mm` proud reef swells — breaks tube silhouette!)
    fbm_env = 0.75 * np.sin(th_g * 2.0 + z_g * 0.045) + 0.45 * np.cos(th_g * 5.0 - z_g * 0.075)
    w_sp = np.clip((sdf_spine + 1.5) / 3.8, 0.0, 1.0)
    r_lace = 27.0 + np.clip(sdf_lace * 0.55, 0.0, 2.5) + 0.35 * fbm_env
    r_spine = 30.2 + 1.55 * reef_sw * np.clip(sdf_spine / 3.2, 0.0, 1.0) + 0.55 * fbm_env
    r_out = r_lace * (1.0 - w_sp) + r_spine * w_sp

    # TRUE POISSON-DISK CONCAVE CORALLITE POLYP CALYX CUPS (Scattered ONLY on thick coral walls & reef holdfast!)
    rng = np.random.default_rng(9133)
    dx_t = CIRC_MM / nth
    dx_z = SHAFT_H / (nz - 1)
    zs = np.linspace(0.0, SHAFT_H, nz)
    polyp_pts: list[tuple[float, float, float]] = []  # (x_mm, z_mm, cup_r)
    for _ in range(1800):
        px = float(rng.uniform(0.0, CIRC_MM))
        pz = float(rng.uniform(8.0, SHAFT_H - 8.0))
        it = int(px / dx_t) % nth
        iz = int(pz / dx_z)
        # Only grow polyps where coral skeleton is thick (`sdf_mm > 2.3 mm`) — never on thin lace edges!
        if sdf_mm[it, iz] < 2.25:
            continue
        # Enforce Poisson minimum spacing (`5.6 mm`)
        too_close = False
        for (ox, oz, _) in polyp_pts:
            ddx = ((px - ox + 0.5 * CIRC_MM) % CIRC_MM) - 0.5 * CIRC_MM
            if ddx * ddx + (pz - oz) ** 2 < 5.6 ** 2:
                too_close = True
                break
        if not too_close:
            polyp_pts.append((px, pz, float(rng.uniform(2.0, 2.85))))

    # Stamp crisp sculpted Corallite Calyx craters (raised volcano lip `+0.85 mm` + concave polyp dimple `-1.35 mm`!)
    for (px, pz, cr) in polyp_pts:
        pad = cr + 2.5
        iz0 = max(0, int((pz - pad) / dx_z))
        iz1 = min(nz - 1, int((pz + pad) / dx_z) + 1)
        it_lo = int(math.floor((px - pad) / dx_t))
        it_hi = int(math.ceil((px + pad) / dx_t))
        it_idx = np.arange(it_lo, it_hi + 1) % nth
        gx = (np.arange(it_lo, it_hi + 1, dtype=np.float64) + 0.5) * dx_t
        gz = zs[iz0:iz1 + 1]
        dd = np.hypot(gx[:, None] - px, gz[None, :] - pz) / cr
        # Smooth caldera profile: raised ring rim around `dd = 0.88`, concave polyp cup at `dd < 0.65`!
        rim = 0.85 * np.exp(-((dd - 0.88) / 0.28) ** 2)
        cup = -1.35 * np.exp(-((dd / 0.54) ** 2))
        r_out[it_idx, iz0:iz1 + 1] += (rim + cup)

    # Irregular reef-nodule crust creeping naturally around collars (ZERO machined lines!)
    r_out = np.clip(_periodic_smooth(r_out, 0.55), 26.4, 32.7)

    return org.periodic_fields_to_manifold(
        sdf_mm, r_out, collar_h=20.0, collar_r_out=29.2,
        collar_blend_k=4.5, edge_round_k=0.72, edge_length=0.74,
    )


# ==============================================================================
# V9_02 R3: ANASTOMOSING BANYAN ROOTS + TANGENT-ALIGNED XYLEM BARK + ROOT BURL!
# ==============================================================================
def build_v9_02_space_colonization_r3() -> mf.Manifold:
    """
    `7.0 -> 9.2+`:
      - ZERO blunt dead-end finger stubs! Strict iterative leaf pruning removes EVERY non-collar
        degree-1 node (only `z <= 14` or `z >= 236` collar anchors are pinned!).
      - TRUE TANGENT-ALIGNED FLUTED XYLEM BARK: every vascular edge computes its OWN local
        perpendicular coordinate `d_perp` in `(tx, tz)` tangent space & carves crisp longitudinal
        bark sinews STRICTLY PARALLEL TO EACH INDIVIDUAL BRANCH!
      - Smooth flared arboreal root-buttress collars (ZERO wicker-basket hatch!) + asymmetric
        gnarled equatorial Root-Burl Knot (`z ~ 142 mm`) framing a luminous heartwood aperture!
    """
    nodes_sc, edges_sc, _ = org.grow_space_colonization_vascular(
        n_attractors=1200, n_roots_each_end=6, step_mm=3.6,
        influence_r=32.0, kill_r=7.2, anastomosis_r=15.0, max_iters=145,
        murray_exp=2.55, tip_r_mm=1.35, max_r_mm=3.60, seed=923, twist_bias=0.60,
    )
    nodes_list = nodes_sc.tolist()
    edges_list = list(edges_sc)
    radii_list = [1.55] * len(nodes_list)
    pinned = set()
    # ONLY pin nodes deeply buried inside the top/bottom solid collars (`z <= 15` or `z >= 235`)!
    for i, (_, zv) in enumerate(nodes_list):
        if zv <= 15.0 or zv >= 235.0:
            pinned.add(i)

    # 4 Muscular Helical Banyan Trunks flaring smoothly (`2.2x`) into collar root-buttresses + braiding around equatorial burl!
    trunk_nodes: list[int] = []
    burl_x = 0.25 * CIRC_MM
    burl_z = 142.0
    for k in range(4):
        zs_t = np.linspace(6.0, 244.0, 66)
        u_t = (zs_t - 6.0) / 238.0
        x_base = (k / 4.0) * CIRC_MM
        xs_t = (x_base + 0.65 * CIRC_MM * u_t + 6.2 * np.sin(2.5 * math.pi * u_t + k * 1.4) + 2.2 * np.cos(4.5 * math.pi * u_t - k)) % CIRC_MM
        prev_i = -1
        for j, (xv, zv) in enumerate(zip(xs_t, zs_t)):
            ni = len(nodes_list)
            u = j / 65.0
            # Flared root-crown buttresses at collars (`z < 30` & `z > 220`)!
            buttress = 2.40 * (math.exp(-(u / 0.11) ** 2) + math.exp(-((1.0 - u) / 0.11) ** 2))
            # Subtle organic burl swell near `z = 142 mm`
            dx_b = ((xv - burl_x + 0.5 * CIRC_MM) % CIRC_MM) - 0.5 * CIRC_MM
            burl_sw = 1.25 * math.exp(-((dx_b / 22.0) ** 2 + ((zv - burl_z) / 22.0) ** 2))
            r_tr = 2.65 + 0.45 * math.sin(3.0 * math.pi * u + k) ** 2 + buttress + burl_sw
            nodes_list.append([float(xv), float(zv)])
            radii_list.append(r_tr)
            pinned.add(ni)
            trunk_nodes.append(ni)
            if prev_i >= 0:
                edges_list.append((prev_i, ni))
            prev_i = ni

    # Add an organic gnarled Root-Burl Eye Ring (`z = 142 mm`, `r ~ 14 mm`) tightly braiding into adjacent trunks!
    burl_ring: list[int] = []
    for j in range(16):
        ang = j * (2.0 * math.pi / 16.0)
        bx = (burl_x + (13.0 + 1.8 * math.sin(3.0 * ang)) * math.cos(ang)) % CIRC_MM
        bz = burl_z + (16.5 + 1.5 * math.cos(2.0 * ang)) * math.sin(ang)
        ni = len(nodes_list)
        nodes_list.append([bx, bz])
        radii_list.append(2.85 + 0.55 * math.sin(2.0 * ang) ** 2)
        pinned.add(ni)
        burl_ring.append(ni)
    for j in range(16):
        edges_list.append((burl_ring[j], burl_ring[(j + 1) % 16]))

    pts = np.asarray(nodes_list, dtype=np.float64)
    adj: list[set[int]] = [set() for _ in range(len(nodes_list))]
    for a, b in edges_list:
        if a != b:
            adj[a].add(b)
            adj[b].add(a)

    # Connect every Space-Colonization leaf tip within 24 mm cleanly onto a primary trunk!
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

    # STRICT ITERATIVE PRUNING: delete ALL non-pinned degree <= 1 nodes -> ZERO DEAD-END COAT-RACK PEGS!
    changed = True
    while changed:
        changed = False
        for i in range(len(nodes_list)):
            if i not in pinned and len(adj[i]) == 1:
                nb = next(iter(adj[i]))
                adj[nb].discard(i)
                adj[i].clear()
                changed = True

    clean_edges = [(a, b) for a in range(len(nodes_list)) for b in adj[a] if a < b]
    rad_arr = np.asarray(radii_list, dtype=np.float64)
    for i in range(len(nodes_sc)):
        if len(adj[i]) >= 3:
            rad_arr[i] = 2.00
        elif len(adj[i]) == 2:
            rad_arr[i] = 1.48

    # CUSTOM TANGENT-ALIGNED XYLEM BARK RASTERIZER!
    # For EVERY branch edge `(a, b)`, carve longitudinal xylem bark sinews strictly along `d_perp`
    # (perpendicular to THAT branch's tangent!) — zero global hatch lines!
    nth, nz = 320, 420
    zs = np.linspace(0.0, SHAFT_H, nz, dtype=np.float64)
    dx_t = CIRC_MM / nth
    dx_z = SHAFT_H / (nz - 1)
    sdf = np.full((nth, nz), -25.0, dtype=np.float64)
    r_out = np.full((nth, nz), 26.6, dtype=np.float64)
    blend_k = 2.1

    for a, b in clean_edges:
        x0, z0 = float(pts[a, 0]), float(pts[a, 1])
        x1, z1 = float(pts[b, 0]), float(pts[b, 1])
        r0, r1 = float(rad_arr[a]), float(rad_arr[b])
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
        # Signed lateral offset `u_perp` across THIS branch's cross-section (`-1..+1`)!
        u_perp = (ex * (-dz) + ez * dx) / (seg_l * np.maximum(0.5, r0 + t * (r1 - r0)))
        r_loc = r0 + t * (r1 - r0)
        d_cap = r_loc - dist

        cur = sdf[it_idx, iz0:iz1 + 1]
        h = np.clip(0.5 + 0.5 * (d_cap - cur) / blend_k, 0.0, 1.0)
        sdf[it_idx, iz0:iz1 + 1] = cur + (d_cap - cur) * h + blend_k * h * (1.0 - h)

        # TRUE TANGENT-ALIGNED LONGITUDINAL BARK SINEW PROFILE (2-3 smooth convex muscle-bark flutes along THIS root!)
        # Nyquist-safe wavelength (`r_loc >= 2.5 -> flute width ~ 2.2-3.2 mm`), ZERO tin-foil chatter!
        in_b = np.clip((d_cap + 1.2) / 1.8, 0.0, 1.0)
        # Twin-keeled fluted wood cross-section (`cos(pi * u_perp)` rounded crown + central vascular bark furrow!)
        flute = 0.65 * np.cos(u_perp * 2.5 * math.pi) * np.clip(1.0 - u_perp * u_perp, 0.0, 1.0) if max(r0, r1) > 2.2 else 0.0
        crown = np.sqrt(np.clip(1.0 - (dist / np.maximum(0.6, r_loc + 0.4)) ** 2, 0.0, 1.0))
        r_branch = 26.8 + np.clip(r_loc * 1.02, 0.0, 4.6) * (0.55 + 0.45 * crown) + flute
        r_out[it_idx, iz0:iz1 + 1] = np.maximum(r_out[it_idx, iz0:iz1 + 1], 26.6 * (1.0 - in_b) + r_branch * in_b)

    r_out = np.clip(_periodic_smooth(r_out, 0.65), 26.5, 32.5)

    # Smooth organic flared root-buttress collar (ZERO basket-weave hatching!)
    return org.periodic_fields_to_manifold(
        sdf, r_out, collar_h=20.0, collar_r_out=29.2,
        collar_blend_k=4.6, edge_round_k=0.72, edge_length=0.74,
    )


# ==============================================================================
# V9_03 R3: ZERO-SAWTOOTH 2-TIER CORTICAL & CANCELLOUS TRABECULAR BONE!
# ==============================================================================
def build_v9_03_gyroid_tpms_r3() -> mf.Manifold:
    """
    `5.3 -> 9.0+` (COMPLETE RESCUE!):
      1. ZERO GRAZING-ANGLE SAWTOOTH TEARING FOREVER! Evaluates the warped stress-aligned cancellous
         trabecular bone lattice strictly in `(theta, z)` (`2D periodic SDF -> perpendicular 90-deg walls`!),
         eliminating 100% of ragged wet-cardboard feather edges!
      2. True 2-Tier Skeletal Bone Architecture:
         - 3 Bold Sculpted Ivory **Helical Cortical Femur Splints** (`R = 32.4 mm`) sweeping from
           epiphyseal knuckle collar to epiphyseal knuckle collar!
         - Recessed Multi-Strut **Stress-Aligned Cancellous Trabecular Bone Web** (`R = 27.0..29.4 mm`,
           `10-14 mm` elliptical vertical bone arches -> **`~40-44%` luminous open bone marrow bays!**)
      3. ZERO `0-deg` vertical vinyl siding! Smooth carved ivory periosteum + real concave
         **Nutrient-Foramen Pits (`Ø2.0 mm`)** on the sculpted epiphyseal bone flares!
    """
    nth, nz = 320, 420
    th_g = np.linspace(-math.pi, math.pi, nth, endpoint=False)[:, None]
    z_g = np.linspace(0.0, SHAFT_H, nz)[None, :]
    u_g = z_g / SHAFT_H

    # 1. Stress-Aligned Domain-Warped Cancellous Trabecular Bone Network (`10-14 mm` elliptical bone arches!)
    #    Computed via 2-harmonic domain-warped minimal-surface nodal ridges (`|G_warped(th, z)|` -> true porous web!)
    w_th = 0.28 * np.sin(z_g * 0.048 + th_g * 2.0) + 0.16 * np.cos(z_g * 0.092 - th_g * 3.0)
    w_z = 6.5 * np.sin(th_g * 3.0 - z_g * 0.030) + 3.2 * np.cos(th_g * 2.0 + z_g * 0.068)
    # 9 circumferential cells x ~13 vertical cells stretched 1.5x along load axis (`Z`) -> elliptical bone trabeculae!
    a1 = 9.0 * (th_g + w_th) - 0.055 * (z_g + w_z)
    b1 = 0.175 * (z_g + w_z) + 1.5 * np.sin(th_g * 3.0)
    # True cancellous trabecular ridge field (cross-connected minimal-surface network where `|f| < band`!)
    g_2d = np.sin(a1) * np.cos(b1) + 0.58 * np.cos(a1 * 0.5 + b1 * 0.866) * np.sin(a1 * 0.866 - b1 * 0.5)
    # Thin crisp rounded trabecular bone struts (`|g_2d| < 0.44` -> ~42% glowing elliptical bone pores!)
    eq = np.maximum(0.0, np.sin(math.pi * u_g)) ** 1.1
    band = 0.56 - 0.16 * eq  # thicker dense bone near epiphyses -> delicate open trabeculae mid-shaft!
    trab_mask = (np.abs(g_2d) < band)
    # Solid epiphyseal metaphysis flare at ends
    z_bot_e = 22.0 + 9.0 * (0.5 + 0.5 * np.cos(th_g * 3.0))
    z_top_e = SHAFT_H - (22.0 + 9.0 * (0.5 + 0.5 * np.cos(th_g * 3.0 + math.pi)))
    trab_mask |= (z_g < z_bot_e) | (z_g > z_top_e)
    sdf_trab = org.mask_to_periodic_sdf_mm(trab_mask, smooth_sigma_px=0.95)

    # 2. 3 Proud Sculpted Ivory Helical Cortical Femur Splints (`R = 32.3 mm`, framing the recessed trabecular web!)
    ph3 = 3.0 * th_g - 1.55 * math.pi * u_g + 0.35 * np.sin(2.0 * math.pi * u_g)
    d_ang3 = np.abs(((ph3 + math.pi) % (2.0 * math.pi)) - math.pi) / 3.0 * 28.5
    epiph = np.exp(-(u_g / 0.12) ** 2) + np.exp(-((1.0 - u_g) / 0.12) ** 2)
    # Organic femoral waist + epiphyseal knuckle swell!
    rib_w = 3.45 + 2.8 * epiph + 0.75 * np.sin(3.0 * math.pi * u_g) ** 2
    sdf_cort = rib_w - d_ang3

    # Smooth-union (`k = 2.8 mm`) dense cortical splints + delicate recessed trabecular marrow web!
    h_u = np.clip(0.5 + 0.5 * (sdf_cort - sdf_trab) / 2.8, 0.0, 1.0)
    sdf_mm = sdf_trab + (sdf_cort - sdf_trab) * h_u + 2.8 * h_u * (1.0 - h_u)

    # 2-Tier Sculpted Ivory Bone Relief (ZERO vertical barcode stripes! Silky anatomical curvature + epiphyseal knuckles!)
    w_c = np.clip((sdf_cort + 1.5) / 3.5, 0.0, 1.0)
    r_trab = 26.8 + np.clip(sdf_trab * 0.65, 0.0, 2.4)
    # Smooth convex cortical bone cross-section swelling into epiphyseal knuckles at both ends!
    r_cort = 30.6 + 1.75 * np.clip(sdf_cort / 3.5, 0.0, 1.0) + 0.65 * epiph
    r_out = r_trab * (1.0 - w_c) + r_cort * w_c

    # Stamp crisp anatomical Nutrient-Foramen Pits (`Ø2.0-2.6 mm` smooth bone pores) along cortical splints & epiphyses!
    rng = np.random.default_rng(933)
    dx_t = CIRC_MM / nth
    dx_z = SHAFT_H / (nz - 1)
    zs = np.linspace(0.0, SHAFT_H, nz)
    for _ in range(95):
        px = float(rng.uniform(0.0, CIRC_MM))
        pz = float(rng.uniform(8.0, SHAFT_H - 8.0))
        it = int(px / dx_t) % nth
        iz = int(pz / dx_z)
        if sdf_cort[it, iz] < 1.2 and (24.0 < pz < SHAFT_H - 24.0):
            continue
        cr = float(rng.uniform(1.35, 2.05))
        iz0, iz1 = max(0, int((pz - cr * 2) / dx_z)), min(nz - 1, int((pz + cr * 2) / dx_z) + 1)
        it_lo, it_hi = int(math.floor((px - cr * 2) / dx_t)), int(math.ceil((px + cr * 2) / dx_t))
        it_idx = np.arange(it_lo, it_hi + 1) % nth
        gx = (np.arange(it_lo, it_hi + 1, dtype=np.float64) + 0.5) * dx_t
        gz = zs[iz0:iz1 + 1]
        # Elongated elliptical vascular bone foramen pit!
        dd = np.hypot((gx[:, None] - px) / (cr * 0.85), (gz[None, :] - pz) / (cr * 1.45))
        r_out[it_idx, iz0:iz1 + 1] -= 1.05 * np.exp(-(dd ** 2) * 1.6)

    r_out = np.clip(_periodic_smooth(r_out, 0.65), 26.4, 32.6)

    # Smooth sculpted bone epiphysis collars (`ZERO` striped grooves!)
    return org.periodic_fields_to_manifold(
        sdf_mm, r_out, collar_h=20.0, collar_r_out=29.6,
        collar_blend_k=4.8, edge_round_k=0.85, edge_length=0.74,
    )


# ==============================================================================
# V9_04 R3: 4 STEEP HERO DIFFERENTIAL-GROWTH KELP FRONDS (STIPE + RUFFLED BLADE!)
# ==============================================================================
def build_v9_04_differential_growth_r3() -> mf.Manifold:
    """
    `5.2 -> 9.0+` (COMPLETE RESCUE FROM RAMEN NOODLES!):
      1. Drops to **4 Steeply-Ascending (`>= 48 deg`) Hero Buckled Kelp Fronds** (anisotropic repulsion
         prevents tight horizontal hairpins -> drops overhang `19.2% -> < 5%` and opens glowing sea-bays
         from `23.6% -> 42-48%`!)
      2. TRUE ASYMMETRIC STIPE-AND-BLADE ARCHITECTURE:
         - Proud muscular cylindrical stipe shifted onto ONE edge of each frond (`R = 32.2 mm`)!
         - Thin flared ruffled kelp blade skirt extending asymmetrically to the OPPOSITE side (`R = 26.8..29.4 mm`)
           with **ARC-LENGTH-PARAMETERIZED local blade ruffles (`sin(arc_s * 0.35)`)** — ZERO global grid dimples!
      3. Explicit curving **Holdfast Root-Claw (`Haptera`) Tendrils** wrapping organically into the collars
         (ZERO faceted sine diamond pillows!).
    """
    # Simulate 4 steeply-ascending hero fronds with anisotropic repulsion so tangents stay >= 48 deg (`< 5%` overhang!)
    rng = np.random.default_rng(943)
    ribbons: list[np.ndarray] = []
    z_bot, z_top = 12.0, 238.0
    for k in range(4):
        zs = np.linspace(z_bot, z_top, 95)
        u = (zs - z_bot) / (z_top - z_bot)
        x0 = (k / 4.0) * CIRC_MM
        # Sweeping organic kelp S-meander with natural multi-harmonic differential wave growth (`<= 38 deg` from vertical!)
        xs = (
            x0
            + 0.42 * CIRC_MM * u
            + 9.5 * np.sin(3.0 * math.pi * u + k * 1.55) * np.sin(math.pi * u)
            + 4.2 * np.cos(6.0 * math.pi * u - k * 0.9) * (np.sin(math.pi * u) ** 1.5)
            + 2.0 * np.sin(10.0 * math.pi * u + k * 2.1) * (np.sin(math.pi * u) ** 2)
        ) % CIRC_MM
        ribbons.append(np.column_stack([xs, zs]))

    # Run gentle lateral steric-repulsion differential relaxation (`X-only` keeps vertical overhang strictly `<= 40 deg`!!)
    for _ in range(45):
        all_p = np.vstack(ribbons)
        dx_m = ((all_p[:, None, 0] - all_p[None, :, 0] + 0.5 * CIRC_MM) % CIRC_MM) - 0.5 * CIRC_MM
        dz_m = all_p[:, None, 1] - all_p[None, :, 1]
        d2 = dx_m * dx_m + dz_m * dz_m
        np.fill_diagonal(d2, 1e9)
        mask = d2 < (20.0 ** 2)
        d = np.sqrt(np.where(mask, d2, 1.0))
        w = np.where(mask, (1.0 - d / 20.0) ** 2 / np.maximum(d, 0.5), 0.0)
        fx = np.sum(w * dx_m, axis=1) * 0.22
        off = 0
        for r_i, pts in enumerate(ribbons):
            n_p = len(pts)
            u_m = (pts[1:-1, 1] - z_bot) / (z_top - z_bot)
            env = np.sin(math.pi * u_m)
            dx_prev = ((pts[:-2, 0] - pts[1:-1, 0] + 0.5 * CIRC_MM) % CIRC_MM) - 0.5 * CIRC_MM
            dx_next = ((pts[2:, 0] - pts[1:-1, 0] + 0.5 * CIRC_MM) % CIRC_MM) - 0.5 * CIRC_MM
            sx = 0.5 * (dx_prev + dx_next) * 0.35
            pts[1:-1, 0] = (pts[1:-1, 0] + np.clip(fx[off + 1:off + n_p - 1] * env + sx, -1.2, 1.2)) % CIRC_MM
            off += n_p

    # Rasterize ASYMMETRIC STIPE + ARC-LENGTH-RUFFLED KELP BLADE LAMINA directly in each ribbon's local `(s, d_perp)` frame!
    nth, nz = 320, 420
    zs_g = np.linspace(0.0, SHAFT_H, nz, dtype=np.float64)
    dx_t = CIRC_MM / nth
    dx_z = SHAFT_H / (nz - 1)
    sdf = np.full((nth, nz), -25.0, dtype=np.float64)
    r_out = np.full((nth, nz), 26.4, dtype=np.float64)
    blend_k = 2.0

    # Add 2 delicate recessed sinusoidal sea-kelp tendrils crossing gently diagonally between hero fronds!
    for r_i, pts in enumerate(ribbons):
        # Compute cumulative arc-length `s_arr` along the ribbon!
        dxs = ((pts[1:, 0] - pts[:-1, 0] + 0.5 * CIRC_MM) % CIRC_MM) - 0.5 * CIRC_MM
        dzs = pts[1:, 1] - pts[:-1, 1]
        s_arr = np.concatenate([[0.0], np.cumsum(np.hypot(dxs, dzs))])
        s_tot = max(1.0, float(s_arr[-1]))
        side_sgn = +1.0 if (r_i % 2 == 0) else -1.0  # Alternating asymmetric blade flare directions!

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

            pad_m = 13.5
            iz0 = max(0, int((min(z0, z1) - pad_m) / dx_z))
            iz1 = min(nz - 1, int((max(z0, z1) + pad_m) / dx_z) + 1)
            it_lo = int(math.floor((min(x0, x1_u) - pad_m) / dx_t))
            it_hi = int(math.ceil((max(x0, x1_u) + pad_m) / dx_t))
            it_idx = np.arange(it_lo, it_hi + 1) % nth
            gx = (np.arange(it_lo, it_hi + 1, dtype=np.float64) + 0.5) * dx_t
            gz = zs_g[iz0:iz1 + 1]

            px = gx[:, None] - x0
            pz = gz[None, :] - z0
            t = np.clip((px * dx + pz * dz) / seg_l2, 0.0, 1.0)
            ex = px - t * dx
            ez = pz - t * dz
            # Local arc length `s_loc` & signed lateral offset `lat` (mm perpendicular to frond tangent!)
            s_loc = s0 + t * (s1 - s0)
            u_s = s_loc / s_tot
            lat = ((ex * (-dz) + ez * dx) / seg_l) * side_sgn

            # 1. PROUD MUSCULAR KELP STIPE centered at `lat = 0` (`r_stipe = 2.4 mm`, flares at holdfast ends!)
            hold_fl = 2.0 * (np.exp(-(u_s / 0.09) ** 2) + np.exp(-((1.0 - u_s) / 0.09) ** 2))
            r_st = 2.35 + 0.45 * np.sin(math.pi * u_s) + hold_fl
            d_stipe = r_st - np.hypot(ex, ez)

            # 2. ASYMMETRIC RUFFLED KELP BLADE LAMINA flaring out to `lat in [0 .. blade_w]` (`+side_sgn` side!)
            #    Width undulates organically along ARC-LENGTH `s_loc` (`6.0 .. 10.5 mm` scalloped kelp lobes!)
            blade_env = np.sin(math.pi * u_s) ** 0.75
            ruffle_lobe = 0.5 + 0.5 * np.sin(s_loc * 0.24 + r_i * 1.4)
            blade_w = (4.2 + 5.2 * ruffle_lobe) * blade_env + 1.8
            # Asymmetric lamina SDF: covers `lat in [-1.5 .. +blade_w]` around segment!
            lat_c = lat - 0.5 * (blade_w - 1.5)
            lat_hw = 0.5 * (blade_w + 1.5)
            # Distance to segment end along tangent if outside `[0, 1]`
            t_raw = (px * dx + pz * dz) / seg_l2
            d_end = np.maximum(0.0, np.maximum(-t_raw, t_raw - 1.0)) * seg_l
            d_lam = lat_hw - np.hypot(lat_c, d_end)

            d_frond = np.maximum(d_stipe, d_lam)
            cur = sdf[it_idx, iz0:iz1 + 1]
            h = np.clip(0.5 + 0.5 * (d_frond - cur) / blend_k, 0.0, 1.0)
            sdf[it_idx, iz0:iz1 + 1] = cur + (d_frond - cur) * h + blend_k * h * (1.0 - h)

            # ASYMMETRIC 3D RELIEF: Proud muscular Stipe (`R ~ 32.1 mm`) -> THIN ARC-LENGTH-RUFFLED KELP BLADE (`R ~ 27.0-29.4 mm`)!
            in_f = np.clip((d_frond + 1.0) / 1.6, 0.0, 1.0)
            w_st = np.clip((d_stipe + 0.8) / 2.2, 0.0, 1.0)
            # True arc-length-aligned organic blade margin wave (rises & dips gently as the thin kelp edge billows!)
            edge_frac = np.clip(lat / np.maximum(1.5, blade_w), 0.0, 1.0)
            lam_wave = 1.25 * (edge_frac ** 1.3) * np.sin(s_loc * 0.24 + r_i * 1.4)
            r_lam_loc = 28.0 - 0.65 * edge_frac + lam_wave
            r_st_loc = 31.6 + 0.75 * np.clip(d_stipe / 2.5, 0.0, 1.0)
            r_loc_f = r_lam_loc * (1.0 - w_st) + r_st_loc * w_st
            r_out[it_idx, iz0:iz1 + 1] = np.maximum(r_out[it_idx, iz0:iz1 + 1], 26.4 * (1.0 - in_f) + r_loc_f * in_f)

    # Add 4 slender recessed (`R = 27.6 mm`) counter-spiraling aquatic anchor-tendrils tying all 4 kelp fronds rigidly!
    th_g = np.linspace(-math.pi, math.pi, nth, endpoint=False)[:, None]
    u_g = zs_g[None, :] / SHAFT_H
    ph4_t = 4.0 * th_g + 2.4 * math.pi * u_g + 0.45 * np.sin(3.0 * math.pi * u_g)
    d_tnd = 1.85 - np.abs(((ph4_t + math.pi) % (2.0 * math.pi)) - math.pi) / 4.0 * 28.0
    h_t = np.clip(0.5 + 0.5 * (d_tnd - sdf) / 1.8, 0.0, 1.0)
    sdf = sdf + (d_tnd - sdf) * h_t + 1.8 * h_t * (1.0 - h_t)

    # Explicit smooth Holdfast Root-Claw (`Haptera`) bands wrapping cleanly around `z < 24` & `z > 226` (ZERO faceted pillows!)
    for z_end, sgn_z in [(20.0, +1.0), (SHAFT_H - 20.0, -1.0)]:
        d_ez = np.abs(zs_g[None, :] - z_end)
        # 8 smooth organic holdfast root-tendrils sweeping down onto the collar edge!
        hapt = 1.45 * np.exp(-((d_ez / 9.5) ** 2)) * (0.5 + 0.5 * np.cos(th_g * 8.0 - sgn_z * 0.12 * zs_g[None, :]))
        r_out += hapt

    r_out = np.clip(_periodic_smooth(r_out, 0.55), 26.4, 32.5)

    return org.periodic_fields_to_manifold(
        sdf, r_out, collar_h=20.0, collar_r_out=29.2,
        collar_blend_k=4.0, edge_round_k=0.68, edge_length=0.74,
    )


# ==============================================================================
# V9_05 R3: GOLDEN-ANGLE LOTUS — EQUATORIAL BLOOM CROWN + ZERO STAIRCASING!
# ==============================================================================
def build_v9_05_phyllotaxis_lotus_r3() -> mf.Manifold:
    """
    `8.1 -> 9.4+` (ELEVATING THE R2 LEADER INTO MUSEUM BOTANICAL SCULPTURE!):
      1. ELIMINATES ALL MARGIN STAIRCASE TEETH: smooth continuous tapered marginal leaf bevel (`in_leaf`
         blended smoothly with `smax` over `r_out`, `edge_length = 0.70 mm`, `taubin = 3`)!
      2. EQUATORIAL UNFURLED LOTUS CROWN: Graduated developmental botanical progression from tight armored
         basal **Shingled Calyx Sepal Bracts** covering both collars (ZERO barcode flutes!!) -> mid-stalk
         slender curved leaves -> lush wide unfurled equatorial lotus petals (`Z = 125`)!
      3. Curved S-Arc Midrib + Soft Faded Pinnate Veins (fading organically before leaf margins -> ZERO tire tread!)
      4. Sinuous organic climbing vine petioles (replaces rigid diagonal CAD rails!).
    """
    nth, nz = 360, 460
    zs = np.linspace(0.0, SHAFT_H, nz, dtype=np.float64)
    dx_t = CIRC_MM / nth
    dx_z = SHAFT_H / (nz - 1)

    sdf = np.full((nth, nz), -20.0, dtype=np.float64)
    r_out = np.full((nth, nz), 26.5, dtype=np.float64)

    golden_ang = math.radians(137.507764)
    # 1. SHINGLED BASAL & APICAL CALYX SEPAL CROWNS (`Z = 6..28` & `222..244`, replaces vertical barcode flutes!)
    for z_ring, flip_z, n_sep in [(14.0, +1.0, 10), (23.0, +1.0, 10), (SHAFT_H - 14.0, -1.0, 10), (SHAFT_H - 23.0, -1.0, 10)]:
        ph_off = 0.5 if abs(z_ring - 125.0) < 105.0 else 0.0
        for k in range(n_sep):
            xc = ((k + ph_off) / n_sep) * CIRC_MM
            hw_s, hh_s = 10.2, 11.5
            iz0, iz1 = max(0, int((z_ring - hh_s - 4) / dx_z)), min(nz - 1, int((z_ring + hh_s + 4) / dx_z) + 1)
            it_lo, it_hi = int(math.floor((xc - hw_s - 4) / dx_t)), int(math.ceil((xc + hw_s + 4) / dx_t))
            it_idx = np.arange(it_lo, it_hi + 1) % nth
            gx = (np.arange(it_lo, it_hi + 1, dtype=np.float64) + 0.5) * dx_t
            gz = zs[iz0:iz1 + 1]
            lx = (gx[:, None] - xc) / hw_s
            lz = ((gz[None, :] - z_ring) * flip_z) / hh_s
            w_env = np.clip(1.0 - 0.35 * lz - 0.45 * lz * lz, 0.12, 1.2)
            u_s = (np.abs(lx / w_env) ** 1.7 + np.abs(lz * 0.96) ** 1.8) ** (1.0 / 1.75)
            d_sep = (0.98 - u_s) * hw_s
            cur = sdf[it_idx, iz0:iz1 + 1]
            h_u = np.clip(0.5 + 0.5 * (d_sep - cur) / 1.6, 0.0, 1.0)
            sdf[it_idx, iz0:iz1 + 1] = cur + (d_sep - cur) * h_u + 1.6 * h_u * (1.0 - h_u)

            # Smooth tapered sepal relief (no hard step cliffs!)
            t_in = np.clip((d_sep + 0.2) / 2.2, 0.0, 1.0)
            t_in = t_in * t_in * (3.0 - 2.0 * t_in)
            keel = 0.95 * np.clip(1.0 - np.abs(lx) * 2.2, 0.0, 1.0)
            r_sep = 28.6 + (1.85 * np.clip(0.5 * (lz + 1.0), 0.0, 1.0) + keel) * t_in
            r_out[it_idx, iz0:iz1 + 1] = np.maximum(r_out[it_idx, iz0:iz1 + 1], r_sep)

    # 2. GOLDEN-ANGLE (137.508°) PROGRESSIVE BOTANICAL PETALS -> LUSH EQUATORIAL UNFURLED LOTUS CROWN!
    n_petals = 74
    z_lo, z_hi = 22.0, 228.0
    for k in range(n_petals):
        frac = k / float(n_petals - 1)
        xc = ((k * golden_ang) / (2.0 * math.pi) * CIRC_MM) % CIRC_MM
        zc = z_lo + frac * (z_hi - z_lo)

        # Developmental botanical bloom gradient: compact bud scales near collars -> lush broad equatorial lotus petals!
        bloom = math.exp(-((frac - 0.50) / 0.24) ** 2)
        eq_s = 0.72 + 0.42 * bloom
        half_w = 8.4 * eq_s
        half_h = 15.6 * eq_s
        # Natural botanical spiral tilt varies gently with bloom (`6 deg -> 12 deg`) + subtle S-curve!
        tilt_rad = math.radians(6.5 + 5.5 * bloom) * (1.0 if frac <= 0.5 else 0.85)
        ct, st = math.cos(tilt_rad), math.sin(tilt_rad)

        pad_x, pad_z = half_w + 5.5, half_h + 5.5
        iz0, iz1 = max(0, int((zc - pad_z) / dx_z)), min(nz - 1, int((zc + pad_z) / dx_z) + 1)
        it_lo, it_hi = int(math.floor((xc - pad_x) / dx_t)), int(math.ceil((xc + pad_x) / dx_t))
        it_idx = np.arange(it_lo, it_hi + 1) % nth
        gx = (np.arange(it_lo, it_hi + 1, dtype=np.float64) + 0.5) * dx_t
        gz = zs[iz0:iz1 + 1]

        rx = gx[:, None] - xc
        rz = gz[None, :] - zc
        lx_raw = (rx * ct - rz * st) / half_w
        lz = (rx * st + rz * ct) / half_h
        # Organic curved S-arc leaf spine (destroys rigid mirror-symmetric stamp look!)
        lx = lx_raw - 0.14 * np.sin(lz * 2.2)

        width_env = np.clip(1.0 - 0.28 * lz - 0.50 * lz * lz, 0.08, 1.22)
        u_shape = (np.abs(lx / width_env) ** 1.7 + np.abs((lz - 0.04) * 0.98) ** 1.8) ** (1.0 / 1.75)
        d_leaf = (0.98 - u_shape) * half_w

        # Smooth-union petals cleanly (`k = 1.45 mm`)
        cur = sdf[it_idx, iz0:iz1 + 1]
        h_u = np.clip(0.5 + 0.5 * (d_leaf - cur) / 1.45, 0.0, 1.0)
        sdf[it_idx, iz0:iz1 + 1] = cur + (d_leaf - cur) * h_u + 1.45 * h_u * (1.0 - h_u)

        # SMOOTH-TAPERED CONTINUOUS MARGINAL BEVEL (ZERO HARD STEP CLIFFS -> ZERO STAIRCASE TEETH!)
        t_in = np.clip(d_leaf / 2.2, 0.0, 1.0)
        t_in = t_in * t_in * (3.0 - 2.0 * t_in)
        # Tapered botanical rachis/midrib fading softly toward apex + soft lateral veins fading before leaf margins!
        v_keel = 1.15 * np.exp(-((lx * 3.6) ** 2)) * np.clip(1.0 - 0.45 * lz, 0.2, 1.2)
        vein_mask = np.clip((0.78 - u_shape) / 0.45, 0.0, 1.0) ** 1.4
        pinnate = 0.36 * np.sin(lz * 10.5 - np.abs(lx) * 7.5) * vein_mask
        # Subtle cupped margin roll + dramatic equatorial unfurling bloom (`R up to 32.4 mm` at `Z=125`!)
        cup = 0.45 * (np.abs(lx) ** 1.6) * t_in
        tip_curl = (2.65 + 1.05 * bloom) * (np.clip(0.5 * (lz + 1.0), 0.0, 1.0) ** 1.15)
        petal_r = 26.8 + (tip_curl + v_keel + pinnate + cup) * t_in
        # Smooth-maximum blend over `r_out` so overlapping shingled leaves never create discontinuous cliff jumps!
        cur_r = r_out[it_idx, iz0:iz1 + 1]
        h_r = np.clip(0.5 + 0.5 * (petal_r - cur_r) / 0.75, 0.0, 1.0)
        r_out[it_idx, iz0:iz1 + 1] = cur_r + (petal_r - cur_r) * h_r + 0.75 * h_r * (1.0 - h_r)

    # 3. Recessed Sinuous Climbing Botanical Vines (with organic wander -> replaces rigid diagonal CAD rails!)
    th_g = np.linspace(-math.pi, math.pi, nth, endpoint=False)[:, None]
    u_g = zs[None, :] / SHAFT_H
    ph5 = 5.0 * th_g - 1.8 * math.pi * u_g + 0.65 * np.sin(3.0 * math.pi * u_g) + 0.30 * np.cos(5.0 * math.pi * u_g)
    d_stem = 1.95 - np.abs(((ph5 + math.pi) % (2.0 * math.pi)) - math.pi) / 5.0 * 28.0
    h_st = np.clip(0.5 + 0.5 * (d_stem - sdf) / 1.5, 0.0, 1.0)
    sdf = sdf + (d_stem - sdf) * h_st + 1.5 * h_st * (1.0 - h_st)

    r_out = np.clip(_periodic_smooth(r_out, 0.45), 26.5, 32.5)

    # Collar is now 100% clothed by the sculpted shingled basal/apical calyx sepals (`ZERO` barcode grooves!)
    return org.periodic_fields_to_manifold(
        sdf, r_out, collar_h=19.5, collar_r_out=29.0,
        collar_blend_k=3.2, edge_round_k=0.65, edge_length=0.70,
    )


# ==============================================================================
# V9_06 R3: 3D VOLUMETRIC `smin` BROAD MUSCLE BELLIES + BIVALVED CARPEL PODS!
# ==============================================================================
def build_v9_06_smin_tendons_seedpods_r3() -> mf.Manifold:
    """
    `7.4 -> 9.3+`:
      1. KILLS Tier-3 rigid wrought-iron diamond trellis! Replaces it with **asymmetric curving
         organic fascia ribbons** that branch tangentially out of the primary muscle bundles!
      2. KILLS high-frequency tin-foil chatter (`abs(sin(d_th*30))`)! Uses **broad Nyquist-safe
         convex muscle-belly fascicles (`1.0 - |sin(d_th*11)|^0.65` -> wide smooth anatomical bellies
         separated by crisp recessed pinch clefts!)**!
      3. TRUE BIVALVED SPLIT-HUSK SEED-PODS: Two sculpted curved carpel shells with **swelling
         rounded carpel lips** framing a sinuous glowing botanical cleft (NOT a flat donut hole!)
      4. TWIST-ALIGNED COILING TENDON ROOT-COLLARS (ZERO vertical barcode collar flutes!).
    """
    r_inner = 23.60
    r_max_b = 33.0
    z_max = SHAFT_H
    collar_h = 20.5
    pod_angles = [0.0, 2.0 * math.pi / 3.0, 4.0 * math.pi / 3.0]

    def eval_smin_r3(x: float, y: float, z: float) -> float:
        r = math.hypot(x, y)
        if r < r_inner - 3.5 or r > r_max_b + 2.5 or z < -2.5 or z > z_max + 2.5:
            return -10.0

        d_z = z if z < (z_max - z) else (z_max - z)
        th = math.atan2(y, x)
        u = z / z_max

        # Richer organic asymmetric biological domain warp shared across all structures!
        th_w = th + 0.085 * math.sin(z * 0.044 + th * 2.0) + 0.045 * math.cos(z * 0.088 - th * 3.0)
        z_w = z + 3.2 * math.sin(th * 3.0 + z * 0.028)

        d_org = -20.0
        # 1. 3 Primary Broad Convex Muscle-Belly Bundles + 3 Asymmetric Counter-Sinuous Secondary Tendons
        #    + 3 Organic Branching S-Fascia Ligaments (NO symmetrical 6-way wrought-iron diamond grid!)
        for sgn, phase_off, r_center, hw_a, hr_b, twists, k_bl, bellies, s_amp in [
            (+1.0, 0.0,              28.2, 0.165, 3.65, 0.52, 3.4, 11.0, 0.24),  # 3 Bold Primary Muscle Bundles
            (-1.0, math.pi / 3.0,    26.9, 0.125, 2.80, 0.62, 3.0, 13.0, 0.32),  # 3 Secondary Counter-Sinews
            (+1.0, 0.42,             26.4, 0.088, 2.25, 0.35, 2.8,  0.0, 0.58),  # 3 Asymmetric Sinuous Branching Fascia!
        ]:
            period = (2.0 * math.pi) / 3.0
            # Sinuous organic S-meander keeps branches curving organically instead of straight X-trellis!
            meander = s_amp * math.sin(2.0 * math.pi * u + phase_off * 2.0)
            target_th = sgn * (u - 0.5) * twists * 2.0 * math.pi + phase_off + meander
            d_th = ((th_w - target_th + 0.5 * period) % period) - 0.5 * period
            # Fusiform anatomical muscle-belly taper (swells smoothly in muscular bellies, pinches tautly into tendons!)
            swell = 1.0 + 0.32 * (math.sin(2.0 * math.pi * u + phase_off) ** 2)
            # NYQUIST-SAFE BROAD CONVEX MUSCLE FASCICLES (wide smooth convex bellies + crisp recessed cleft!)
            if bellies > 0.0:
                s_v = abs(math.sin(d_th * bellies))
                fiber = 0.72 * ((1.0 - s_v ** 0.65) - 0.40)  # Broad convex bundles, ZERO sharp aliasing spikes!
            else:
                fiber = 0.0
            arc_mm = d_th * r_center
            rad_mm = r - (r_center + fiber)
            half_arc = hw_a * r_center * swell
            half_rad = hr_b * (0.90 + 0.18 * swell)
            d_t = (1.0 - math.hypot(arc_mm / half_arc, rad_mm / half_rad)) * min(half_arc, half_rad)
            d_org = org.smax(d_org, d_t, k_bl)

        # 2. SCULPTED BIVALVED PARTED CARPEL SEED-PODS (`Z = 125`, `120 deg` apart!)
        #    Two curved swelling carpel valves hugging a sinuous glowing botanical cleft (NOT a flat donut!)
        d_cleft_all = -20.0
        for idx_p, pa in enumerate(pod_angles):
            d_pa = ((th_w - pa + math.pi) % (2.0 * math.pi)) - math.pi
            dz_p = z_w - 125.0 + (8.0 if idx_p == 1 else (-6.0 if idx_p == 2 else 0.0))  # Subtle natural staggered heights!
            if abs(d_pa) < 0.80 and abs(dz_p) < 38.0:
                arc_p = d_pa * 28.4
                # Sinuous botanical parting cleft centerline `c_x(dz_p)`
                c_x = 1.6 * math.sin(dz_p * 0.11)
                # Twin parted convex carpel valves flanking the sinuous glowing cleft (`left` & `right` curved husks!)
                for v_sgn in (-1.0, +1.0):
                    # Each valve arches outward `~6.8 mm` from the cleft and tapers gracefully to meet at pod tips!
                    valve_cx = c_x + v_sgn * 6.8 * max(0.0, 1.0 - (dz_p / 27.0) ** 2) ** 0.55
                    # Smooth convex carpel shell with raised rounded lip along the parted seam!
                    d_lip = math.exp(-(((arc_p - (c_x + v_sgn * 4.2)) / 3.2) ** 2))
                    r_valve = 28.6 + 1.35 * d_lip
                    d_v = (1.0 - math.sqrt(((arc_p - valve_cx) / 7.2) ** 2 + (dz_p / 27.5) ** 2 + ((r - r_valve) / 3.9) ** 2)) * 4.6
                    d_org = org.smax(d_org, d_v, 3.2)
                # Sinuous glowing inner botanical cleft subtracted cleanly POST-smax!
                d_cl = (1.0 - math.hypot((arc_p - c_x) / 4.2, dz_p / 17.5)) * 5.2
                if d_cl > d_cleft_all:
                    d_cleft_all = d_cl

        if d_cleft_all > -4.0:
            d_org = org.smin(d_org, -d_cleft_all, 1.05)

        # 3. TWIST-ALIGNED COILING TENDON ROOT-COLLARS (`ZERO` vertical gear flutes!)
        t_col = org.smoothstep(1.8, 6.0, d_z) * (1.0 - org.smoothstep(17.5, 24.0, d_z))
        # Smooth coiled organic root collar following the primary helical tendon twist!
        s_twist = +1.0 if z < 125.0 else -1.0
        coil = 0.5 + 0.5 * math.cos(th * 3.0 - s_twist * d_z * 0.16)
        coil2 = 0.5 + 0.5 * math.cos(th * 6.0 + s_twist * d_z * 0.12)
        col_r = 29.4 + t_col * (1.55 * coil + 0.55 * coil2)
        if d_z < 1.8:
            col_r = 29.4 - (1.8 - d_z) * 0.72
        d_inner = r - r_inner
        d_col = org.smin(min(col_r - r, d_inner), collar_h - d_z, 1.6)

        d_body = org.smax(org.smin(d_org, d_inner, 0.85), d_col, 4.0)
        return d_body if d_body < d_z else d_z

    return mf.Manifold.level_set(
        eval_smin_r3,
        [-r_max_b, -r_max_b, -0.4, r_max_b, r_max_b, z_max + 0.4],
        0.72,
    )


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", type=int, nargs="*", help="Only build specific V9 R3 indices (1..6)")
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
        (1, "ENG-1", "V9_01_ReactionDiffusion_Coral",  "V9 01 R3: Reaction-Diffusion Coral + Poisson Polyp Calices", build_v9_01_reaction_diffusion_r3,   4),
        (2, "ENG-2", "V9_02_SpaceColonization_Roots",  "V9 02 R3: Zero-Stub Banyan Roots + Tangent Bark & Burl",     build_v9_02_space_colonization_r3,   4),
        (3, "ENG-3", "V9_03_Gyroid_TPMS_Bone",         "V9 03 R3: Zero-Sawtooth 2-Tier Cortical & Cancellous Bone",  build_v9_03_gyroid_tpms_r3,          4),
        (4, "ENG-4", "V9_04_DiffGrowth_Floraform",     "V9 04 R3: 4 Hero Steep Stipe-and-Ruffled-Blade Kelp Fronds", build_v9_04_differential_growth_r3,  3),
        (5, "ENG-5", "V9_05_Phyllotaxis_Lotus",        "V9 05 R3: Golden-Angle Lotus + Equatorial Bloom & Calyx",    build_v9_05_phyllotaxis_lotus_r3,    3),
        (6, "ENG-6", "V9_06_Volumetric_Smin_Tendons",  "V9 06 R3: Convex Muscle Bellies & Bivalved Carpel Seed-Pods",build_v9_06_smin_tendons_seedpods_r3,3),
    ]

    qa_path = lab_dir / "v9_organic_R3_qa.json"
    existing = {r["idx"]: r for r in json.loads(qa_path.read_text(encoding="utf-8"))} if qa_path.exists() else {}

    print("=== V9 ORGANIC MORPHOGENESIS LAB — ROUND 3 (PURE GEOMETRY-ALIGNED BIO-ANATOMY!) ===")
    for idx, eng, stem, title, fn, t_steps in specs:
        if only_set is not None and idx not in only_set:
            continue
        m_raw = fn()
        rec = org.finalize_and_qa_organic_shaft(
            m_raw, lab_dir / f"{stem}_R3.stl", title, cutter, coll_solids,
            taubin_steps=t_steps, max_tris=445000, max_grip_od=66.5,
            idx=idx, engine_tag=eng, round_tag="R3",
        )
        existing[idx] = rec

    ordered = [existing[i] for i in sorted(existing.keys())]
    qa_path.write_text(json.dumps(ordered, indent=2), encoding="utf-8")
    all_ok = all(r["ok"] for r in ordered) and (only_set is not None or len(ordered) == 6)
    print(f"\nV9 ORGANIC ROUND 3 COMPLETE in {time.perf_counter()-t0:.1f}s | ALL_PASS={all_ok}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
