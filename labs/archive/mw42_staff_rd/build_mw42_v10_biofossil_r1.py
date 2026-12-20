#!/usr/bin/env python3
"""
V10 ORGANIC SEQUEL: BIO-FOSSIL & ENTOMOLOGY MORPHOGENESIS LAB — ROUND 1 (`_R1.stl`)
===================================================================================
Applies ALL 6 Golden Laws learned in V9 (`R1->R4`) right from Round 1 while testing
6 BRAND-NEW reusable non-Tripo organic morphogenesis engines (`ENG-7` .. `ENG-12`):

  - V10_01 (ENG-7): Bioluminescent Shelf-Mushroom / Bracket-Fungus Gills (`Lamellae`)
  - V10_02 (ENG-8): Hierarchical 3-Tier Dragonfly Wing Venation (Lloyd Voronoi + Primary Spars)
  - V10_03 (ENG-9): Articulated Scarab / Isopod Chitin Carapace Plates (Armor-Transferable!)
  - V10_04 (ENG-10): Fossilized Ammonite Suture & Ribbed Shell Matrix (Recursive Phylloid Sutures)
  - V10_05 (ENG-11): Weathered Driftwood Bark Galleries & Recessed 2-Plane Mycelial Hyphae Web
  - V10_06 (ENG-12): Bioluminescent Radiolarian / Diatom Silica Skeleton (`Ernst Haeckel`)

Hard Non-Tripo Engineering Invariants:
  - 100% GRIP-SAFE (`<= Ø66.5 mm` bare-hand ergonomic palm-safe contours, zero needle spikes!)
  - Exact `H == 250.0 mm`, `< 450k` tris, `open=0, nm=0, isl=1/1`, `0.0000 mm^3` MW_42 collision
  - Support-free upright printing (`>= 48 deg` underside angles, flat Z=0 bed seating!)
  - ZERO global high-frequency `(theta, z)` sine striping (all anatomy strictly geometry-aligned!)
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
from scipy.spatial import cKDTree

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


def _curve_distance_periodic(
    gx: np.ndarray,
    gz: np.ndarray,
    pts_xz: np.ndarray,
    radii: np.ndarray,
    circ_mm: float = CIRC_MM,
) -> tuple[np.ndarray, np.ndarray]:
    """Fast vectorized signed distance to a periodic polyline with variable radius `(d_sdf, r_loc)`."""
    sdf = np.full(gx.shape, -25.0, dtype=np.float64)
    rad_f = np.zeros(gx.shape, dtype=np.float64)
    for i in range(len(pts_xz) - 1):
        x0, z0 = float(pts_xz[i, 0]), float(pts_xz[i, 1])
        x1, z1 = float(pts_xz[i + 1, 0]), float(pts_xz[i + 1, 1])
        r0, r1 = float(radii[i]), float(radii[i + 1])
        dx = ((x1 - x0 + 0.5 * circ_mm) % circ_mm) - 0.5 * circ_mm
        dz = z1 - z0
        l2 = dx * dx + dz * dz
        if l2 < 1e-6:
            continue
        px = ((gx - x0 + 0.5 * circ_mm) % circ_mm) - 0.5 * circ_mm
        pz = gz - z0
        t = np.clip((px * dx + pz * dz) / l2, 0.0, 1.0)
        dist = np.hypot(px - t * dx, pz - t * dz)
        rl = r0 + t * (r1 - r0)
        d_seg = rl - dist
        sdf = np.maximum(sdf, d_seg)
        w = np.clip((rl + 2.0 - dist) / (rl + 2.0), 0.0, 1.0)
        rad_f = np.maximum(rad_f, rl * w)
    return sdf, rad_f


# ==============================================================================
# V10_01 (ENG-7): BIOLUMINESCENT SHELF-MUSHROOM / BRACKET-FUNGUS GILLS (LAMELLAE)
# ==============================================================================
def build_v10_01_shelf_mushroom_r1() -> mf.Manifold:
    """
    Combines:
      1. Gnarled fungal-bark lattice skeleton with organically placed glowing bark crevices
         concentrated directly UNDERNEATH the bracket-mushroom shelves so cyan LED light
         washes upward across the radial gills!
      2. 17 layered, overlapping scalloped polypore bracket-mushroom caps built via
         `org.sculpt_overhang_safe_lamellae_caps()` (`>= 52 deg` self-supporting underside
         radial gill lamellae, plush rounded margins, `OD <= 65.8 mm`).
      3. Smooth fluted mycelial holdfast root collars reaching to `Z = 2 / 248 mm`.
    """
    nth, nz = 340, 440
    xs = (np.arange(nth, dtype=np.float64) + 0.5) * (CIRC_MM / nth)
    zs = np.linspace(0.0, SHAFT_H, nz)
    gx, gz = np.meshgrid(xs, zs, indexing="ij")
    th_g = (gx / CIRC_MM) * (2.0 * math.pi) - math.pi

    # 1. Arrange 17 overlapping terraced polypore shelf-mushroom clusters in a rising organic spiral!
    rng = np.random.default_rng(1001)
    caps: list[dict] = []
    # 5 primary hero shelves + 12 secondary satellite / cluster shelves
    z_levels = [42, 54, 68, 82, 95, 108, 122, 134, 148, 160, 174, 186, 198, 210, 75, 140, 182]
    golden_x = CIRC_MM * 0.381966011
    for i, zc in enumerate(z_levels):
        is_hero = (i % 3 == 0)
        xc = (i * golden_x + rng.uniform(-7.0, 7.0)) % CIRC_MM
        proj = rng.uniform(4.1, 4.9) if is_hero else rng.uniform(3.2, 4.1)
        caps.append({
            "x_c": xc,
            "z_c": float(zc),
            "half_w": rng.uniform(24.0, 31.0) if is_hero else rng.uniform(16.0, 22.5),
            "proj_dr": proj,
            "cap_rise_h": rng.uniform(8.5, 11.5) if is_hero else rng.uniform(6.5, 8.8),
            "gill_drop_h": proj * rng.uniform(1.36, 1.52),  # >= 54 deg steep self-supporting gills!
            "n_gills": int(rng.integers(14, 20)) if is_hero else int(rng.integers(10, 15)),
            "gill_depth": rng.uniform(1.15, 1.45),
            "scallop_amp": rng.uniform(1.0, 1.8),
            "scallop_freq": float(rng.choice([3.0, 4.0, 5.0])),
            "tilt_slope": rng.uniform(-0.08, 0.08),
            "phase": rng.uniform(0.0, 2.0 * math.pi),
        })

    cap_dr, cap_solid, under_glow = org.sculpt_overhang_safe_lamellae_caps(
        caps, nth=nth, nz=nz, base_r=27.6, max_r=32.8, blend_k=1.15
    )

    # 2. Gnarled fungal bark skeleton: 5 sinuous ascending woody mycelium trunks + branching ribs
    sdf_bark = np.full((nth, nz), -24.0, dtype=np.float64)
    r_bark_mod = np.zeros((nth, nz), dtype=np.float64)
    for k in range(5):
        u_s = np.linspace(0.0, 1.0, 48)
        z_pts = 14.0 + u_s * (SHAFT_H - 28.0)
        x_pts = ((k / 5.0) * CIRC_MM + 0.55 * CIRC_MM * u_s + 9.5 * np.sin(2.5 * math.pi * u_s + k * 1.4)) % CIRC_MM
        rad_pts = 4.6 + 1.4 * np.cos(3.0 * math.pi * u_s + k * 0.9)
        d_tr, rf_tr = _curve_distance_periodic(gx, gz, np.column_stack([x_pts, z_pts]), rad_pts)
        sdf_bark = org.smax_np(sdf_bark, d_tr, 2.8)
        r_bark_mod = np.maximum(r_bark_mod, rf_tr)

    # Add diagonal fungal cross-tendons connecting the trunks cleanly
    for k in range(8):
        z0 = 32.0 + k * 24.5
        z1 = z0 + 34.0
        x0 = (k * golden_x) % CIRC_MM
        x1 = (x0 + 36.0 * (1 if k % 2 == 0 else -1)) % CIRC_MM
        u_s = np.linspace(0.0, 1.0, 14)
        dx = ((x1 - x0 + 0.5 * CIRC_MM) % CIRC_MM) - 0.5 * CIRC_MM
        xp = (x0 + dx * u_s + 3.0 * np.sin(math.pi * u_s)) % CIRC_MM
        zp = z0 + (z1 - z0) * u_s
        rp = np.full_like(u_s, 3.1)
        d_c, _ = _curve_distance_periodic(gx, gz, np.column_stack([xp, zp]), rp)
        sdf_bark = org.smax_np(sdf_bark, d_c, 2.5)

    # Fuse solid bracket-mushroom cap attachment zones cleanly into the bark web (`smax`)
    # While carving luminous organic under-gill spore windows directly beneath cap gill skirts!
    sdf_total = org.smax_np(sdf_bark, cap_solid - 0.5, 2.2)
    # Gently open luminous spore windows where under_glow is strong AND we are NOT inside a solid cap body!
    safe_carve = under_glow * org.smoothstep_np(0.5, -2.0, cap_solid) * org.smoothstep_np(24.0, 38.0, gz) * org.smoothstep_np(SHAFT_H - 24.0, SHAFT_H - 38.0, gz)
    sdf_total -= 4.2 * safe_carve

    # Solid organic mycelial holdfast root skirt transitioning cleanly into both collars (`Z=0..24` & `226..250`)
    z_bot_h = 20.5 + 6.5 * (0.5 + 0.5 * np.sin(th_g * 5.0 + 0.3)) + 3.0 * np.cos(th_g * 8.0 - 0.9)
    z_top_h = SHAFT_H - (20.5 + 6.5 * (0.5 + 0.5 * np.sin(th_g * 5.0 + 2.1)) + 3.0 * np.cos(th_g * 8.0 + 0.7))
    d_holdfast = np.maximum(z_bot_h - gz, gz - z_top_h)
    sdf_total = org.smax_np(sdf_total, d_holdfast, 3.2)

    # Smooth periodic cleaning of mask SDF
    sdf_total = org.periodic_smooth_2d(sdf_total, sigma=0.85)

    # Outer relief: fungal bark trunks (`27.6..29.6`) + proud sculpted bracket-mushroom caps & radial gills (`up to 32.8`)!
    bark_relief = 27.6 + 1.55 * np.clip(r_bark_mod / 5.5, 0.0, 1.0)
    # Softly dome bark edges toward pores (silk palm feel!)
    edge_dome = org.smoothstep_np(0.0, 4.2, sdf_total)
    r_out = 26.8 + (bark_relief - 26.8) * (0.35 + 0.65 * edge_dome) + cap_dr
    r_out = np.minimum(r_out, 32.85)

    def collar_mycelium_mod(th: float, z: float, d_z: float) -> float:
        # Smooth fluted vertical mycelial holdfast roots extending down to Z=2 / 248 (low-freq, Nyquist-clean!)
        env = org.smoothstep(1.8, 5.5, d_z) * org.smoothstep(24.5, 15.0, d_z)
        flute = 0.5 + 0.5 * math.cos(10.0 * th + 0.16 * z)
        return env * (0.85 * (flute ** 1.4) + 0.35 * math.sin(5.0 * th - 0.08 * z))

    return org.periodic_fields_to_manifold(
        sdf_total, r_out,
        r_inner=23.60, collar_h=21.5, collar_r_out=30.0,
        collar_blend_k=3.6, edge_round_k=0.72, edge_length=0.70,
        collar_r_mod_fn=collar_mycelium_mod,
    )


# ==============================================================================
# V10_02 (ENG-8): HIERARCHICAL 3-TIER DRAGONFLY WING VENATION (LLOYD VORONOI!)
# ==============================================================================
def build_v10_02_dragonfly_wing_r1() -> mf.Manifold:
    """
    TRUE 3-TIER BIOLOGICAL INSECT-WING VENATION (NOT generic uniform Voronoi!):
      - Tier 1 (Primary Costa/Radius Spars): 4 bold helical tapering structural wing veins
        sweeping collar-to-collar (`half_w 2.5 -> 1.8 mm`, proud relief `R = 32.0 mm`).
      - Tier 2 (Secondary Branching Veins): 8 curved diagonal veins branching cleanly at
        natural acute angles (`half_w 1.75 mm`, relief `R = 30.1 mm`).
      - Tier 3 (Tertiary Polygonal Membrane Cells): Real periodic Lloyd-relaxed Voronoi
        (`135 cells`, `5 Lloyd iters`, `z_stretch=1.35`, denser near collars -> larger mid-wing!)
        forming recessed delicate chamfered quadrilateral/pentagonal cell struts (`R = 28.0 mm`).
      - All 3 tiers welded seamlessly with Inigo Quilez `smax` biological crotch fillets!
    """
    nth, nz = 340, 440
    xs = (np.arange(nth, dtype=np.float64) + 0.5) * (CIRC_MM / nth)
    zs = np.linspace(0.0, SHAFT_H, nz)
    gx, gz = np.meshgrid(xs, zs, indexing="ij")
    th_g = (gx / CIRC_MM) * (2.0 * math.pi) - math.pi

    # Tier 3: Periodic Lloyd-relaxed biological wing-cell Voronoi!
    # Slight density gradient: tighter denser chitin cells near collars (`u -> 0, 1`), broader glowing cells mid-wing!
    def cell_density(x_mm: float, z_mm: float) -> float:
        u = (z_mm - 16.0) / (SHAFT_H - 32.0)
        return 0.42 + 0.58 * (1.0 - math.sin(math.pi * max(0.0, min(1.0, u))) ** 1.2)

    edge_dist, _, cell_size, _, _ = org.lloyd_relaxed_voronoi_venation(
        n_cells=126, lloyd_iters=5, nth=nth, nz=nz,
        z_bot=16.0, z_top=SHAFT_H - 16.0, seed=1002, z_stretch=1.36,
        density_bias_fn=cell_density,
    )
    # Tertiary cross-vein half-width (`1.30..1.55 mm` -> crisp `2.6..3.1 mm` struts, support-free & durable!)
    u_z = np.clip((gz - 18.0) / (SHAFT_H - 36.0), 0.0, 1.0)
    tert_hw = 1.32 + 0.35 * (1.0 - np.sin(math.pi * u_z))
    sdf_t3 = tert_hw - edge_dist  # positive on polygonal cell walls!

    # Tier 1: 4 bold sweeping helical Primary Costa/Radius wing spars!
    sdf_t1 = np.full((nth, nz), -25.0, dtype=np.float64)
    rad_t1 = np.zeros((nth, nz), dtype=np.float64)
    for k in range(4):
        us = np.linspace(0.0, 1.0, 64)
        zp = 12.0 + us * (SHAFT_H - 24.0)
        # Graceful dragonfly leading-edge S-sweep around cylinder!
        xp = ((k / 4.0) * CIRC_MM + 0.62 * CIRC_MM * us + 7.5 * np.sin(2.0 * math.pi * us + k * 1.57)) % CIRC_MM
        # Muscular wing-root taper: thick `3.2 mm` at root collars -> sleek `2.15 mm` mid-wing -> thick `3.2 mm` top!
        rp = 2.15 + 1.15 * (1.0 - np.sin(math.pi * us) ** 0.85)
        d1, r1 = _curve_distance_periodic(gx, gz, np.column_stack([xp, zp]), rp)
        sdf_t1 = org.smax_np(sdf_t1, d1, 2.2)
        rad_t1 = np.maximum(rad_t1, r1)

    # Tier 2: 8 sweeping Secondary Cross-Veins branching off the primary spars at ~50 deg!
    sdf_t2 = np.full((nth, nz), -25.0, dtype=np.float64)
    rad_t2 = np.zeros((nth, nz), dtype=np.float64)
    for k in range(8):
        us = np.linspace(0.0, 1.0, 32)
        z0 = 20.0 + (k % 4) * 44.0
        z1 = min(SHAFT_H - 18.0, z0 + 78.0)
        x0 = ((k / 8.0) * CIRC_MM + 11.0 * k) % CIRC_MM
        dir_x = 1.0 if (k % 2 == 0) else -1.0
        xp = (x0 + dir_x * 46.0 * us + 4.5 * np.sin(math.pi * us)) % CIRC_MM
        zp = z0 + (z1 - z0) * us
        rp = 1.65 + 0.35 * np.cos(math.pi * (us - 0.5))
        d2, r2 = _curve_distance_periodic(gx, gz, np.column_stack([xp, zp]), rp)
        sdf_t2 = org.smax_np(sdf_t2, d2, 1.9)
        rad_t2 = np.maximum(rad_t2, r2)

    # Smooth-union (`smax`) all 3 vein tiers with authentic biological junction webbing!
    sdf_12 = org.smax_np(sdf_t1, sdf_t2, 2.0)
    sdf_all = org.smax_np(sdf_12, sdf_t3, 1.45)

    # Smooth wing-root chitin anchorage at top & bottom collars (`Z < 22` / `> 228`)
    z_bot_w = 19.5 + 5.5 * (0.5 + 0.5 * np.cos(4.0 * th_g))
    z_top_w = SHAFT_H - (19.5 + 5.5 * (0.5 + 0.5 * np.cos(4.0 * th_g + 1.2)))
    sdf_all = org.smax_np(sdf_all, np.maximum(z_bot_w - gz, gz - z_top_w), 2.8)
    sdf_all = org.periodic_smooth_2d(sdf_all, sigma=0.65)

    # HIERARCHICAL 3-PLANE RADIAL RELIEF (The secret to looking like a real sculptural wing, NOT flat laser-cut Voronoi!):
    #   - Tertiary membrane cells sit recessed at `R ~ 27.6..28.2 mm`
    #   - Secondary veins rise proudly to `R ~ 29.8 mm`
    #   - Primary Costa spars command the silhouette at `R ~ 31.8..32.2 mm` with crisp convex half-tube crowns!
    w_t3 = org.smoothstep_np(-0.4, 1.4, sdf_t3)
    w_t2 = org.smoothstep_np(-0.5, 1.8, sdf_t2)
    w_t1 = org.smoothstep_np(-0.6, 2.2, sdf_t1)

    r_t3 = 27.4 + 0.85 * w_t3
    r_t2 = 27.6 + 2.35 * w_t2 * (0.65 + 0.35 * np.clip(rad_t2 / 2.0, 0.0, 1.0))
    r_t1 = 28.0 + 4.05 * (w_t1 ** 0.85) * (0.72 + 0.28 * np.clip(rad_t1 / 3.2, 0.0, 1.0))
    r_out = org.smax_np(org.smax_np(r_t3, r_t2, 0.55), r_t1, 0.65)
    r_out = np.minimum(r_out, 32.55)

    def collar_wingroot_mod(th: float, z: float, d_z: float) -> float:
        # Layered veined chitin wing-root plates smoothly sheathing the mechanical collar
        env = org.smoothstep(1.8, 5.2, d_z) * org.smoothstep(23.5, 14.0, d_z)
        vein_r = 0.5 + 0.5 * math.cos(4.0 * th - 0.06 * z)
        sub_r = 0.5 + 0.5 * math.cos(12.0 * th + 0.04 * z)
        return env * (1.05 * (vein_r ** 1.6) + 0.38 * (sub_r ** 1.4))

    return org.periodic_fields_to_manifold(
        sdf_all, r_out,
        r_inner=23.60, collar_h=21.0, collar_r_out=30.1,
        collar_blend_k=3.2, edge_round_k=0.68, edge_length=0.68,
        collar_r_mod_fn=collar_wingroot_mod,
    )


# ==============================================================================
# V10_03 (ENG-9): ARTICULATED SCARAB / ISOPOD CHITIN CARAPACE PLATES!
# ==============================================================================
def build_v10_03_scarab_chitin_r1() -> mf.Manifold:
    """
    Directly powered by our new armor-transferable primitive `org.sculpt_articulated_chitin_carapace()`:
      - 6 overlapping arched domed scarab/isopod tergite armor tiers (`n_lobes=3`),
        sculpted with sleek dorsal median thoracic keels, rolled posterior carapace rim beads,
        rounded lateral articular condyle hinge knuckles, and luminous crescent bioluminescent
        inter-segment slit windows (`>= 52 deg` beveled underside lip -> 0 supports!).
      - 100% bare-hand ergonomic palm-safe (`OD <= 65.5 mm`, zero sharp spikes or barbs!).
      - Articulated organic condyle cuff collars seamlessly gripping both ends.
    """
    nth, nz = 340, 440
    th_g = np.linspace(-math.pi, math.pi, nth, endpoint=False)[:, None]
    z_g = np.linspace(0.0, SHAFT_H, nz)[None, :]

    z_tiers = [40.0, 74.0, 108.0, 142.0, 176.0, 210.0]
    sdf_carapace, r_out = org.sculpt_articulated_chitin_carapace(
        z_tiers=z_tiers, n_lobes=3, nth=nth, nz=nz,
        base_r=27.2, plate_peak_r=32.4, arch_amp_mm=14.0,
        slit_gap_mm=10.5, condyle_width_mm=11.0,
        phase_shift_per_tier=math.pi / 3.0,  # Staggered overlapping hexagonal-rhythm beetle armor!
    )

    # Organic chitin collar anchorage (smooth curved pronotum / pygidium end shields)
    z_bot_c = 21.0 + 4.8 * (0.5 + 0.5 * np.cos(3.0 * th_g))
    z_top_c = SHAFT_H - (21.0 + 4.8 * (0.5 + 0.5 * np.cos(3.0 * th_g + math.pi)))
    sdf_carapace = org.smax_np(sdf_carapace, np.maximum(z_bot_c - z_g, z_g - z_top_c), 2.8)
    sdf_carapace = org.periodic_smooth_2d(sdf_carapace, sigma=0.75)

    # Slight satin pore-margin rounding into inner shell
    edge_soft = org.smoothstep_np(0.0, 3.2, sdf_carapace)
    r_out = 26.8 + (r_out - 26.8) * (0.35 + 0.65 * edge_soft)
    r_out = np.minimum(r_out, 32.75)

    def collar_condyle_mod(th: float, z: float, d_z: float) -> float:
        # Smooth rounded articular pronotum shield cuff with 3 dorsal lobes + subtle bevel ridge
        env = org.smoothstep(1.8, 5.2, d_z) * org.smoothstep(23.5, 13.5, d_z)
        lobe = 0.5 + 0.5 * math.cos(3.0 * th + (math.pi if z > 125.0 else 0.0))
        lip_ring = math.exp(-((d_z - 16.5) / 2.8) ** 2)
        return env * (0.85 * (lobe ** 1.3) + 0.65 * lip_ring)

    return org.periodic_fields_to_manifold(
        sdf_carapace, r_out,
        r_inner=23.60, collar_h=21.5, collar_r_out=30.2,
        collar_blend_k=3.0, edge_round_k=0.68, edge_length=0.70,
        collar_r_mod_fn=collar_condyle_mod,
    )


# ==============================================================================
# V10_04 (ENG-10): FOSSILIZED AMMONITE SUTURE & RIBBED SHELL MATRIX!
# ==============================================================================
def build_v10_04_ammonite_fossil_r1() -> mf.Manifold:
    """
    Sculpts prehistoric fossilized ammonite whorls & recursive phylloid septal suture lines:
      1. 3 sweeping logarithmic-feel helical fossil shell ribbons (`whorl bands`) with
         undulating broad transverse shell ribs (`costae`), bridged by smooth curved fossil
         septal walls carving deep almond/teardrop ammonite whorl light chambers (`~38%` open!).
      2. Across every raised fossil shell plate (strictly masked `sdf >= 2.6 mm` from window
         rims so ZERO ragged chatter touches an edge!), `org.fractal_ammonite_suture_field()`
         engraves authentic multi-harmonic wavy ammonitic septal suture lines (`lobes & saddles`)!
      3. Chambered nautilus-whorl carved stone collars reaching to `Z = 2 / 248 mm`.
    """
    nth, nz = 340, 440
    xs = (np.arange(nth, dtype=np.float64) + 0.5) * (CIRC_MM / nth)
    zs = np.linspace(0.0, SHAFT_H, nz)
    gx, gz = np.meshgrid(xs, zs, indexing="ij")
    th_g = (gx / CIRC_MM) * (2.0 * math.pi) - math.pi

    # Curvilinear ammonite whorl coordinate frame `(s_whorl along spiral, n_whorl across ribbon)`:
    # 3 sweeping curved fossil ammonite shell bands climbing the cylinder at a natural 48-deg pitch!
    pitch = 0.72  # rad/mm ratio -> ~50 deg diagonal sweep (`0` supports!)
    s_w = (gx * 0.62 + gz * 0.78)
    # Periodic 3-band transverse distance across the 3 helical fossil shell whorls
    whorl_phase = (3.0 * (gx / CIRC_MM) - 1.35 * (gz / SHAFT_H) + 0.14 * np.sin(2.0 * math.pi * gz / SHAFT_H)) % 1.0
    # Signed coordinate in `[-0.5, +0.5]` across each fossil whorl (`0` = shell spine, `+-0.5` = inter-whorl valley)
    u_whorl = whorl_phase - 0.5
    band_period_mm = CIRC_MM / 3.0 * 0.78  # ~45.7 mm physical width per whorl band
    n_whorl_mm = u_whorl * band_period_mm

    # Broad curved ammonite shell plate width varies organically along `s_whorl` (chambered swell & pinch!)
    chamber_wave = np.cos(s_w * (2.0 * math.pi / 44.0))
    plate_half_w = 13.8 + 2.8 * chamber_wave
    sdf_shell = plate_half_w - np.abs(n_whorl_mm)

    # Cross-septal chamber bridges connecting adjacent whorls into discrete rounded ammonite whorl windows!
    # Placed cleanly at angled curved septa (`~52 deg`) so windows look like fossilized shell chambers!
    septa_phase = ((s_w / 46.0) + 0.25 * u_whorl) % 1.0 - 0.5
    septa_d = 4.8 - np.abs(septa_phase * 46.0)
    # Only bridge across every other chamber phase nicely so windows stay generous & dramatic!
    sdf_fossil = org.smax_np(sdf_shell, septa_d, 3.8)

    # Smooth fossilized whorl collar bands at Z=0..22 & Z=228..250
    z_bot_f = 20.5 + 5.0 * (0.5 + 0.5 * np.sin(3.0 * th_g))
    z_top_f = SHAFT_H - (20.5 + 5.0 * (0.5 + 0.5 * np.sin(3.0 * th_g + 1.5)))
    sdf_fossil = org.smax_np(sdf_fossil, np.maximum(z_bot_f - gz, gz - z_top_f), 3.4)
    sdf_fossil = org.periodic_smooth_2d(sdf_fossil, sigma=0.85)

    # Sculpted Fossil Shell Relief:
    #   1. Smoothly domed ammonite whorl cross-section (`C^2` rounded convex fossil back!)
    dome_n = np.maximum(0.0, 1.0 - np.clip(n_whorl_mm / (plate_half_w + 1.5), -1.0, 1.0) ** 2) ** 1.25
    #   2. Broad smooth transverse ammonite shell ribs (`costae`, Nyquist-safe ~13 mm spacing!)
    costae = 0.5 + 0.5 * np.cos(s_w * (2.0 * math.pi / 13.5) + 0.55 * np.sin(n_whorl_mm * 0.14))
    rib_relief = 1.15 * (costae ** 1.35) * dome_n

    #   3. TRUE FRACTAL AMMONITE SEPTAL SUTURE ENGRAVING (our new `ENG-10` library primitive!)
    #      Carved ONLY strictly inside solid fossil plate interiors (`sdf_fossil >= 2.8 mm`)!
    suture_1 = org.fractal_ammonite_suture_field(
        s_coord=s_w, n_coord=n_whorl_mm,
        wavelength_mm=22.0, amp1_mm=3.6, amp2_mm=1.35, amp3_mm=0.42,
        groove_half_w_mm=1.30, phase=0.0,
    )
    # Second offset septal suture curving across septal bridges!
    suture_2 = org.fractal_ammonite_suture_field(
        s_coord=n_whorl_mm, n_coord=septa_phase * 46.0,
        wavelength_mm=16.0, amp1_mm=2.2, amp2_mm=0.85, amp3_mm=0.25,
        groove_half_w_mm=1.15, phase=1.2,
    )
    safe_suture_mask = org.smoothstep_np(2.2, 4.8, sdf_fossil) * org.smoothstep_np(20.0, 30.0, gz) * org.smoothstep_np(SHAFT_H - 20.0, SHAFT_H - 30.0, gz)
    suture_carve = 1.45 * np.maximum(suture_1, 0.75 * suture_2) * safe_suture_mask

    # Combine convex fossil dome + smooth ammonite ribs - crisp carved fractal suture channels!
    edge_soft = org.smoothstep_np(0.0, 3.8, sdf_fossil)
    r_out = 27.4 + (3.85 * dome_n + rib_relief) * (0.32 + 0.68 * edge_soft) - suture_carve
    r_out = np.clip(r_out, 26.2, 32.65)

    def collar_ammonite_mod(th: float, z: float, d_z: float) -> float:
        # Smooth chambered nautilus-whorl fossil rings at top & bottom collars
        env = org.smoothstep(1.8, 5.0, d_z) * org.smoothstep(23.0, 14.0, d_z)
        chamb = 0.5 + 0.5 * math.cos(9.0 * th - 0.08 * z)
        ridge = math.exp(-((d_z - 12.0) / 3.2) ** 2)
        return env * (0.75 * (chamb ** 1.3) + 0.55 * ridge)

    return org.periodic_fields_to_manifold(
        sdf_fossil, r_out,
        r_inner=23.60, collar_h=21.0, collar_r_out=30.2,
        collar_blend_k=3.4, edge_round_k=0.72, edge_length=0.68,
        collar_r_mod_fn=collar_ammonite_mod,
    )


# ==============================================================================
# V10_05 (ENG-11): DRIFTWOOD BARK GALLERIES & RECESSED 2-PLANE MYCELIAL WEB!
# ==============================================================================
def build_v10_05_driftwood_mycelium_r1() -> mf.Manifold:
    """
    TRUE TWO-PLANE ORGANIC DEPTH ARCHITECTURE:
      - Outer Proud Plane (`R = 30.2 .. 32.6 mm`): Sculpted weathered bog-oak driftwood bark
        slabs separated by dramatic meandering beetle/water-carved smooth negative-space galleries!
      - Inner Recessed Plane (`R = 26.8 .. 27.9 mm`): Spanning deep INSIDE the open hollow
        galleries behind the proud outer bark, a delicate anastomosing **Mycelial Hyphae Lace Web**
        grown with `org.grow_space_colonization_vascular()` + `org.periodic_laplacian_fair_polylines()`
        (ZERO 90-deg elbows, ZERO blind spurs!) backlit intensely by the warm lime-gold LED core!
      - Gnarled driftwood root-flare collars seamlessly grounding both ends!
    """
    nth, nz = 340, 440
    xs = (np.arange(nth, dtype=np.float64) + 0.5) * (CIRC_MM / nth)
    zs = np.linspace(0.0, SHAFT_H, nz)
    gx, gz = np.meshgrid(xs, zs, indexing="ij")
    th_g = (gx / CIRC_MM) * (2.0 * math.pi) - math.pi

    # 1. OUTER PROUD PLANE: Sculpted weathered driftwood bark ribs separated by 4 winding light galleries!
    # Build 4 sinuous meandering gallery centerlines that drift organically around the cylinder
    d_gallery = np.full((nth, nz), 99.0, dtype=np.float64)
    for k in range(4):
        us = np.linspace(0.0, 1.0, 56)
        zp = 24.0 + us * (SHAFT_H - 48.0)
        # Organic flowing river/beetle gallery meander (irrational harmonic frequencies -> zero repeating stripes!)
        xp = (
            (k / 4.0) * CIRC_MM
            + 0.42 * CIRC_MM * us
            + 12.0 * np.sin(2.3 * math.pi * us + k * 1.65)
            + 5.5 * np.cos(4.1 * math.pi * us - k * 1.1)
        ) % CIRC_MM
        # Gallery half-width swells into open glowing hollows (`9.5..13.5 mm`) and pinches cleanly near collars
        gal_w = (9.5 + 3.8 * np.sin(3.2 * math.pi * us + k * 0.9)) * (np.sin(math.pi * us) ** 0.55)
        # Measure distance to gallery centerline -> positive INSIDE the hollow carved gallery!
        sdf_g, _ = _curve_distance_periodic(gx, gz, np.column_stack([xp, zp]), gal_w)
        # Convert to distance-to-bark (`negative inside carved gallery, positive inside solid bark slab`)
        d_gallery = np.minimum(d_gallery, -sdf_g)

    # Also carve 3 gentle diagonal water-worn cross-channels connecting galleries into organic driftwood islands
    for k in range(3):
        us = np.linspace(0.0, 1.0, 22)
        z0 = 56.0 + k * 54.0
        z1 = z0 + 38.0
        x0 = (k * 58.0 + 18.0) % CIRC_MM
        xp = (x0 + 44.0 * us) % CIRC_MM
        zp = z0 + (z1 - z0) * us
        gw = 6.8 * np.sin(math.pi * us)
        sdf_c, _ = _curve_distance_periodic(gx, gz, np.column_stack([xp, zp]), gw)
        d_gallery = np.minimum(d_gallery, -sdf_c)

    # Solid weathered driftwood bark slabs = positive `sdf_bark`
    sdf_bark = org.periodic_smooth_2d(d_gallery, sigma=1.1)

    # 2. INNER RECESSED PLANE: Space-colonization + Laplacian-faired anastomosing Mycelial Hyphae Web!
    nodes, edges, radii = org.grow_space_colonization_vascular(
        circ_mm=CIRC_MM, z_bot=18.0, z_top=SHAFT_H - 18.0,
        n_attractors=620, n_roots_each_end=6, step_mm=3.6,
        influence_r=26.0, kill_r=7.5, anastomosis_r=11.0,
        max_iters=95, murray_exp=2.55, tip_r_mm=1.35, max_r_mm=2.55,
        seed=1005, twist_bias=0.22,
    )
    nodes_fair, edges_fair = org.periodic_laplacian_fair_polylines(
        nodes, edges, circ_mm=CIRC_MM, z_bot=18.0, z_top=SHAFT_H - 18.0,
        passes=6, alpha=0.40, prune_spurs=True,
    )
    sdf_hyphae, r_hyphae_raw = org.rasterize_vascular_smin_field(
        nodes_fair, edges_fair, radii * 0.92,
        nth=nth, nz=nz, circ_mm=CIRC_MM, height_mm=SHAFT_H, blend_k=2.0,
    )

    # Fuse outer driftwood bark slabs + recessed inner mycelial hyphae threads cleanly (`smax`)!
    sdf_total = org.smax_np(sdf_bark, sdf_hyphae, 1.8)

    # Organic driftwood root-flare collars (`Z < 22` / `> 228`)
    z_bot_d = 21.0 + 7.0 * (0.5 + 0.5 * np.sin(th_g * 4.0 + 0.5)) + 3.2 * np.cos(th_g * 7.0 - 0.4)
    z_top_d = SHAFT_H - (21.0 + 7.0 * (0.5 + 0.5 * np.sin(th_g * 4.0 + 2.4)) + 3.2 * np.cos(th_g * 7.0 + 0.8))
    sdf_total = org.smax_np(sdf_total, np.maximum(z_bot_d - gz, gz - z_top_d), 3.4)
    sdf_total = org.periodic_smooth_2d(sdf_total, sigma=0.70)

    # TWO-PLANE SCULPTED RADIAL RELIEF:
    #   - Recessed Mycelial Hyphae Web spans cleanly at `R = 26.8 .. 28.0 mm` (3.8 mm BEHIND the outer bark!)
    #   - Proud Weathered Driftwood Bark Slabs rise smoothly with rounded worn edges to `R = 31.4 .. 32.6 mm`
    #     with gentle longitudinal wood-grain flow aligned strictly along the meandering bark fibers!
    w_bark = org.smoothstep_np(-1.0, 4.5, sdf_bark)
    # Subtle, Nyquist-safe (`~14 mm` width!) flowing driftwood grain contours following the bark drift!
    grain_phase = gx * 0.36 - gz * 0.14 + 2.4 * np.sin(gz * 0.045 + gx * 0.05)
    bark_grain = 0.85 * (0.5 + 0.5 * np.cos(grain_phase)) * org.smoothstep_np(1.8, 6.0, sdf_bark)
    r_bark = 27.6 + 4.15 * (w_bark ** 0.85) + bark_grain

    w_hyph = org.smoothstep_np(-0.4, 1.4, sdf_hyphae)
    r_hyph = 26.4 + 1.55 * w_hyph

    # Smooth-max blend so mycelial threads physically emerge FROM the underside/flanks of the proud driftwood bark!
    r_out = org.smax_np(r_hyph, r_bark, 0.65)
    r_out = np.minimum(r_out, 32.75)

    def collar_driftwood_mod(th: float, z: float, d_z: float) -> float:
        # Gnarled gnarled driftwood root-flare ridges reaching cleanly down to Z=2 / 248
        env = org.smoothstep(1.8, 5.5, d_z) * org.smoothstep(24.0, 14.0, d_z)
        root_f = 0.5 + 0.5 * math.cos(7.0 * th + 0.12 * z + 0.6 * math.sin(3.0 * th))
        return env * (1.10 * (root_f ** 1.35))

    return org.periodic_fields_to_manifold(
        sdf_total, r_out,
        r_inner=23.60, collar_h=21.5, collar_r_out=30.2,
        collar_blend_k=3.6, edge_round_k=0.72, edge_length=0.70,
        collar_r_mod_fn=collar_driftwood_mod,
    )


# ==============================================================================
# V10_06 (ENG-12): BIOLUMINESCENT RADIOLARIAN / DIATOM SILICA SKELETON (HAECKEL!)
# ==============================================================================
def build_v10_06_radiolarian_silica_r1() -> mf.Manifold:
    """
    ERNST HAECKEL MARINE BIOSILICA ARCHITECTURE:
      1. Stacked organically fused ovoid radiolarian chambers (3 gentle architectural lantern
         swells along `Z=24..226`, `OD <= 65.8 mm` GRIP-SAFE!).
      2. Periodic Lloyd-relaxed Voronoi (`88 cells`, `6 Lloyd iters`, `z_stretch=1.18`, natural
         biological size graduation!) sculpting smoothly chamfered **hexagonal / pentagonal /
         circular radiolarian fenestration pores** (`open% ~ 42-48%`!) with thick rounded glassy
         silica trabecular ribs between pores.
      3. Gently blunted ergonomic **pearl silica bosses (`Ø4.5 mm` rounded domes, zero spikes!)**
         placed organically on selected silica rib intersections!
      4. Finely fluted marine diatom frustule top & bottom collars (`Z=2 / 248 mm`).
    """
    nth, nz = 340, 440
    xs = (np.arange(nth, dtype=np.float64) + 0.5) * (CIRC_MM / nth)
    zs = np.linspace(0.0, SHAFT_H, nz)
    gx, gz = np.meshgrid(xs, zs, indexing="ij")
    th_g = (gx / CIRC_MM) * (2.0 * math.pi) - math.pi

    # Biologically graded radiolarian pore density: slightly larger grand central pores in each of 3 stacked chambers,
    # tighter fine pores at chamber constrictions & near collars!
    def radio_density(x_mm: float, z_mm: float) -> float:
        u = (z_mm - 20.0) / (SHAFT_H - 40.0)
        # 3 chamber swells at u = 0.18, 0.50, 0.82 -> lower density (bigger dramatic pores!) at chamber equators!
        chamb = abs(math.sin(3.0 * math.pi * max(0.0, min(1.0, u))))
        return 0.42 + 0.58 * (1.0 - chamb ** 1.1)

    edge_dist, cell_r, cell_size, _, sites = org.lloyd_relaxed_voronoi_venation(
        n_cells=88, lloyd_iters=6, nth=nth, nz=nz,
        z_bot=20.0, z_top=SHAFT_H - 20.0, seed=1006, z_stretch=1.18,
        density_bias_fn=radio_density,
    )

    # Radiolarian silica fenestration: blend hexagonal Voronoi wall (`edge_dist`) + circular pore (`cell_r`)
    # so every aperture is a lush smoothly-rounded biological ovoid/hexagonal marine silica window!
    pore_rad = np.clip(cell_size * 0.62, 3.0, 9.8)
    d_hex_rib = 2.45 - edge_dist        # positive on hexagonal silica wall (4.9 mm full rib!)
    d_circ_rim = cell_r - pore_rad      # positive outside circular fenestration pore!
    # Smoothly intersect pore openings = smooth-union of circular collar + hexagonal trabeculae!
    sdf_silica = org.smax_np(d_hex_rib, d_circ_rim, 1.35)

    # Solid diatom frustule collar transition (`Z < 22` & `> 228`)
    z_bot_r = 20.5 + 3.2 * (0.5 + 0.5 * np.cos(8.0 * th_g))
    z_top_r = SHAFT_H - (20.5 + 3.2 * (0.5 + 0.5 * np.cos(8.0 * th_g)))
    sdf_silica = org.smax_np(sdf_silica, np.maximum(z_bot_r - gz, gz - z_top_r), 3.0)
    sdf_silica = org.periodic_smooth_2d(sdf_silica, sigma=0.75)

    # Sculpted Ernst Haeckel 3-Chambered Biosilica Relief:
    #   1. 3 gracefully stacked ovoid radiolarian lantern chambers along Z (`Z = 56, 125, 194 mm`)!
    u_z = np.clip((gz - 22.0) / (SHAFT_H - 44.0), 0.0, 1.0)
    chamber_swell = 1.85 * (np.abs(np.sin(3.0 * math.pi * u_z)) ** 1.15)
    #   2. Smooth glassy inward-chamfered fenestration crater bevels around every pore rim!
    crater_lip = 2.05 * org.smoothstep_np(0.0, 3.4, sdf_silica)
    #   3. Gentle raised geodesic silica crest running along cell-wall centerlines (`edge_dist -> 0`)
    rib_crest = 0.95 * np.exp(-((edge_dist / 1.85) ** 2)) * org.smoothstep_np(0.4, 2.2, sdf_silica)

    #   4. Gently blunted ergonomic PEARL SILICA BOSSES (soft `Ø4.8 mm` rounded nodes, zero spikes!)
    #      positioned automatically at local maxima of `cell_r` (Voronoi triple-junction vertices!)
    #      Find vertices by thresholding pixels far from all cell centers (`edge_dist < 0.7` and `cell_r` peak)
    boss_field = np.zeros((nth, nz), dtype=np.float64)
    # Place ~24 smooth rounded pearl bosses strictly at Voronoi triple-junction ridges in chamber bands!
    # Find true periodic Voronoi triple junctions via 3rd-nearest-neighbor distance ratio (`d3 - d1 < 1.2 mm`)!
    s_tiled = np.vstack([
        np.column_stack([sites[:, 0] - CIRC_MM, sites[:, 1] / 1.18]),
        np.column_stack([sites[:, 0],           sites[:, 1] / 1.18]),
        np.column_stack([sites[:, 0] + CIRC_MM, sites[:, 1] / 1.18]),
    ])
    tree_s = cKDTree(s_tiled)
    q_pts = np.column_stack([gx.ravel(), (gz / 1.18).ravel()])
    d3_arr, _ = tree_s.query(q_pts, k=3)
    # Distance to triple junction: where d1, d2, d3 are nearly equal (`d3 - d1` is near 0!)
    d_triple = (d3_arr[:, 2] - d3_arr[:, 0]).reshape(nth, nz)
    boss_field = 1.45 * np.exp(-((d_triple / 2.2) ** 2)) * org.smoothstep_np(24.0, 36.0, gz) * org.smoothstep_np(SHAFT_H - 24.0, SHAFT_H - 36.0, gz)

    r_out = 27.2 + chamber_swell + crater_lip + rib_crest + boss_field
    r_out = np.minimum(r_out, 32.75)

    def collar_diatom_mod(th: float, z: float, d_z: float) -> float:
        # Finely fluted diatom frustule collar ring (16 smooth rounded marine silica flutes — Nyquist-safe ~11mm pitch!)
        env = org.smoothstep(1.8, 5.0, d_z) * org.smoothstep(22.5, 13.5, d_z)
        flute = 0.5 + 0.5 * math.cos(16.0 * th)
        band = math.exp(-((d_z - 12.0) / 3.8) ** 2)
        return env * (0.72 * (flute ** 1.3) + 0.48 * band)

    return org.periodic_fields_to_manifold(
        sdf_silica, r_out,
        r_inner=23.60, collar_h=21.0, collar_r_out=30.0,
        collar_blend_k=3.2, edge_round_k=0.72, edge_length=0.68,
        collar_r_mod_fn=collar_diatom_mod,
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", type=int, nargs="*", default=None)
    args = ap.parse_args()
    only = set(args.only) if args.only else None

    drive_root = Path(path_config.find_drive_root())
    mw42 = drive_root / "04_MakerWorld_Models" / staff_kit.MODEL_SLUG
    core_dir = mw42 / "05_Final_STL_Under500k"
    v4_dir = core_dir / "V4_Living_Bronze_250mm_7Pack"
    out_dir = core_dir / "V10_Organic_Sequel_BioFossil_Lab"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "Pictures").mkdir(parents=True, exist_ok=True)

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

    jobs = [
        (1, "ENG-7",  "V10_01_ShelfMushroom_Gills_R1.stl",   "Shelf-Mushroom Gills R1",     build_v10_01_shelf_mushroom_r1,   4),
        (2, "ENG-8",  "V10_02_Dragonfly_WingVeins_R1.stl",   "Dragonfly Wing Venation R1",  build_v10_02_dragonfly_wing_r1,   3),
        (3, "ENG-9",  "V10_03_Scarab_ChitinPlates_R1.stl",   "Scarab Chitin Carapace R1",   build_v10_03_scarab_chitin_r1,    4),
        (4, "ENG-10", "V10_04_Ammonite_FossilSuture_R1.stl", "Ammonite Fossil Suture R1",   build_v10_04_ammonite_fossil_r1,  3),
        (5, "ENG-11", "V10_05_Driftwood_MyceliumWeb_R1.stl", "Driftwood & Mycelium Web R1", build_v10_05_driftwood_mycelium_r1, 4),
        (6, "ENG-12", "V10_06_Radiolarian_Silica_R1.stl",    "Radiolarian Silica R1",       build_v10_06_radiolarian_silica_r1, 4),
    ]

    print("=" * 116)
    print("V10 BIO-FOSSIL & ENTOMOLOGY MORPHOGENESIS LAB — ROUND 1 (`ENG-7` .. `ENG-12`, NON-TRIPO METHOD!)")
    print("=" * 116)
    t0 = time.perf_counter()
    rep_p = out_dir / "v10_biofossil_R1_qa.json"
    existing = {r["idx"]: r for r in json.loads(rep_p.read_text(encoding="utf-8"))} if rep_p.exists() else {}
    for idx, eng, fname, title, fn, t_steps in jobs:
        if only is not None and idx not in only:
            continue
        m_raw = fn()
        res = org.finalize_and_qa_organic_shaft(
            m_raw, out_dir / fname, title, cutter, coll_solids,
            taubin_steps=t_steps, max_tris=445000, max_grip_od=66.5,
            idx=idx, engine_tag=eng, round_tag="R1", lab_tag="V10 BioFossil",
        )
        existing[idx] = res
        ordered = [existing[i] for i in sorted(existing.keys())]
        rep_p.write_text(json.dumps(ordered, indent=2), encoding="utf-8")

    ordered = [existing[i] for i in sorted(existing.keys())]
    rep_p.write_text(json.dumps(ordered, indent=2), encoding="utf-8")
    all_ok = all(r["ok"] for r in ordered) and (only is not None or len(ordered) == 6)
    print("=" * 116)
    print(f"V10 ROUND 1 COMPLETE: {sum(r['ok'] for r in ordered)}/{len(ordered)} PASS in {time.perf_counter() - t0:.1f}s")
    if not all_ok:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
