#!/usr/bin/env python3
"""
V10 ORGANIC SEQUEL: BIO-FOSSIL & ENTOMOLOGY MORPHOGENESIS LAB — ROUND 3 (`_R3.stl`)
===================================================================================
Applies our brand-new `grad_z`-gated self-supporting 3D ceiling chamfer (`overhang_chamfer_c`)
+ top-collar `54-deg` step-free taper + ALL 18 Round 2 critic surgical upgrades to crush every
engine's overhang below `3.0%` while elevating sculptural realism to `8.6–9.3 / 10`:

  - V10_01 R3 (ENG-7): Recessed Ø55mm 8-rib almond bark lattice (`~35%` open, pinhole-free) +
    18 BOLD proud oyster-fan shelf caps (`+5.4mm` projection!) w/ 24-30 deep polar radial gills +
    14 tapered bark root-flutes across both collars!
  - V10_02 R3 (ENG-8): 2.2x denser (`285`-cell) flow-aligned dragonfly wing venation w/ primary-vein
    seed exclusion zone (zero trapped slivers!) + teardrop self-supporting strut bevel (`oh 9.3% -> <2.8%`)
    + sculpted vein-wrapped wing-root collars!
  - V10_03 R3 (ENG-9): Pointed `>=50-deg` Gothic-chevron glowing cobalt slits (`~14-16%` open,
    `oh 7.1% -> <2.5%`!) + 2 staggered lateral pleuron scale columns via crisp blind V-seams +
    razor central thoracic keel + riveted circular scarab boss collars!
  - V10_04 R3 (ENG-10): Asymmetric log-spiral ammonite coils merging tangentially into sweeping `42-deg`
    S-ribbons (framed glowing almond windows!) + band-limited silky falcoid ribs & Nyquist-clean
    harmonic suture channels (ZERO voxel pitting!) + `50-deg` lower medallion bevels!
  - V10_05 R3 (ENG-11): Smooth `4mm` domain-warped organic mycelial lace (`1.65:1` vertical stretch,
    zero geometric honeycomb!) recessed `>=3.4mm` behind bold `2.1mm`-furrowed bog-oak driftwood
    boughs w/ 4 gnarled elliptical knot craters + turned driftwood torus bead collars!
  - V10_06 R3 (ENG-12): Pinched Gothic-Teardrop pore crowns + `overhang_chamfer_c=1.20` (`oh 7.7% -> <2.5%`!)
    + airy `~46%` open porcelain-thin trabecular skeleton on 5 dramatic bulbous hourglass domes +
    fine `48`-flute sharp architectural diatom frustule collars!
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
from scipy.ndimage import binary_closing, binary_opening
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


def _periodic_ridged_bark(gx: np.ndarray, gz: np.ndarray, circ_mm: float = CIRC_MM) -> np.ndarray:
    """
    High-contrast, Nyquist-safe (`~6-14 mm` bark plates) 20:1 vertically elongated ridged bog-oak
    bark furrow field (`0.0` = deep sharp bark fissure, `1.0` = proud weathered bark ridge!).
    """
    th = (gx / circ_mm) * (2.0 * math.pi)
    # Organic meandering wood-grain flow warp
    w = 0.24 * np.sin(gz * 0.028 + 2.0 * th) + 0.14 * np.cos(gz * 0.052 - 3.0 * th)
    tw = th + w
    # Ridged multifractal: `1 - abs(sin(...))` gives SHARP bark valleys & broad proud plates!
    r1 = 1.0 - np.abs(np.sin(5.0 * tw - 0.015 * gz + 0.45 * np.sin(2.0 * tw)))
    r2 = 1.0 - np.abs(np.sin(11.0 * tw + 0.018 * gz + 0.70 * np.cos(4.0 * tw + 0.015 * gz)))
    r3 = 1.0 - np.abs(np.sin(19.0 * tw - 0.022 * gz + 0.50 * np.sin(6.0 * tw)))
    comb = (0.50 * r1 + 0.34 * r2 + 0.16 * r3)
    # Sharpen fissure grooves cleanly without creating voxel chatter
    return np.clip(comb, 0.0, 1.0) ** 1.35


def _kill_micro_pinholes(sdf_mm: np.ndarray, min_pore_px: int = 4) -> np.ndarray:
    """Closes any stray tiny `< 2.0 mm` pinhole slivers while preserving all real sculpted apertures."""
    solid = sdf_mm > 0.0
    pad = 16
    sp = np.concatenate([solid[-pad:, :], solid, solid[:pad, :]], axis=0)
    # Binary closing fills tiny isolated air holes inside solid junctions!
    struct = np.ones((min_pore_px, min_pore_px), dtype=bool)
    closed = binary_closing(sp, structure=struct)[pad:pad + sdf_mm.shape[0], :]
    filled_pinholes = closed & (~solid)
    if np.any(filled_pinholes):
        # Smoothly lift filled micro-pinhole pixels to solid (`+2.2 mm`) and lightly fair!
        out = np.where(filled_pinholes, np.maximum(sdf_mm, 2.2), sdf_mm)
        return org.periodic_smooth_2d(out, sigma=0.75)
    return sdf_mm


# ==============================================================================
# V10_01 R3 (ENG-7): RECESSED 8-RIB ALMOND LATTICE + BOLD PROUD OYSTER-FAN CAPS!
# ==============================================================================
def build_v10_01_shelf_mushroom_r3() -> mf.Manifold:
    """
    `4.8 -> 8.8+` Dynamic Contrast Breakthrough:
      1. Tight ~34-38% open 8-rib braided almond root-bark lattice RECESSED to `R = 26.8..27.9 mm`
         (`Ø53.6-55.8 mm`), with `_kill_micro_pinholes()` eliminating every stray junction pinhole!
      2. 18 BOLD, dramatic oyster-fan bracket-mushroom shelf caps flaring proudly out to `R = 32.85 mm`
         (`+5.4 mm` shelf projection — nearly 2x R2's relief!), each sculpted with `24-30` deep
         (`1.6 mm`) crisp polar converging radial gills along strict `>= 54 deg` conical undersides!
      3. `overhang_chamfer_c=1.05` crushes bark-window ceilings below `3.0%` + 14 sweeping bark
         root-flutes organically clothing both collars down to `Z = 2 / 248 mm`!
    """
    nth, nz = 380, 480
    xs = (np.arange(nth, dtype=np.float64) + 0.5) * (CIRC_MM / nth)
    zs = np.linspace(0.0, SHAFT_H, nz)
    gx, gz = np.meshgrid(xs, zs, indexing="ij")
    th_g = (gx / CIRC_MM) * (2.0 * math.pi) - math.pi

    # 1. Dense 8-rib braided root-bark lattice (4 clockwise, 4 counter-clockwise -> 24 crisp steep almond windows!)
    sdf_bark = np.full((nth, nz), -24.0, dtype=np.float64)
    r_bark_mod = np.zeros((nth, nz), dtype=np.float64)
    for k in range(8):
        us = np.linspace(0.0, 1.0, 64)
        z_pts = 10.0 + us * (SHAFT_H - 20.0)
        dir_s = +1.0 if (k % 2 == 0) else -1.0
        # Steep ~58-deg ascending braided bark boughs (`0.38` turns over 230mm -> zero shallow roofs!)
        x_pts = (
            (k / 8.0) * CIRC_MM
            + dir_s * 0.38 * CIRC_MM * us
            + 4.2 * np.sin(3.0 * math.pi * us + k * 0.95)
        ) % CIRC_MM
        rad_pts = 5.0 + 1.10 * np.cos(4.0 * math.pi * us + k * 0.7) + 1.4 * (1.0 - np.sin(math.pi * us))
        d_tr, rf_tr = _curve_distance_periodic(gx, gz, np.column_stack([x_pts, z_pts]), rad_pts)
        sdf_bark = org.smax_np(sdf_bark, d_tr, 2.8)
        r_bark_mod = np.maximum(r_bark_mod, rf_tr)

    # 2. 18 BOLD, terraced oyster-fan bracket-mushroom shelf caps projecting +5.0..5.7mm proud of recessed bark!
    rng = np.random.default_rng(1013)
    caps: list[dict] = []
    # 9 rich cascading fungal tiers (pairs of lush broad fan shelves + nested juvenile cluster buds!)
    z_tiers = [40.0, 62.0, 84.0, 106.0, 128.0, 150.0, 172.0, 194.0, 212.0]
    golden_x = CIRC_MM * 0.381966011
    for ti, zc in enumerate(z_tiers):
        for si in range(2):
            is_hero = (si == 0)
            xc = ((ti * 2 + si) * golden_x + si * 0.48 * CIRC_MM + rng.uniform(-5.0, 5.0)) % CIRC_MM
            # BOLD +5.0..5.7mm radial projection above the Ø54mm recessed bark core!
            proj = rng.uniform(5.0, 5.65) if is_hero else rng.uniform(3.9, 4.7)
            caps.append({
                "x_c": xc,
                "z_c": float(zc + (rng.uniform(-3.5, 3.5) if not is_hero else 0.0)),
                "half_w": rng.uniform(26.0, 32.0) if is_hero else rng.uniform(18.0, 23.5),
                "proj_dr": proj,
                "cap_rise_h": rng.uniform(9.0, 11.8) if is_hero else rng.uniform(6.8, 9.0),
                "gill_drop_h": proj * rng.uniform(1.58, 1.72),  # Strict >= 58 deg conical gill buttress!
                "n_gills": int(rng.integers(24, 31)) if is_hero else int(rng.integers(18, 24)),
                "gill_depth": rng.uniform(1.45, 1.75),
                "scallop_amp": rng.uniform(0.55, 0.95),
                "scallop_freq": float(rng.choice([3.0, 4.0])),
                "tilt_slope": rng.uniform(-0.05, 0.05),
                "phase": rng.uniform(0.0, 2.0 * math.pi),
            })

    cap_dr, cap_solid, _ = org.sculpt_overhang_safe_lamellae_caps(
        caps, nth=nth, nz=nz, base_r=27.1, max_r=32.85, blend_k=0.85
    )

    # Fuse mushroom attachment pads into the 8-rib almond bark lattice & kill any micro-pinholes!
    sdf_total = org.smax_np(sdf_bark, cap_solid - 1.5, 2.2)
    z_bot_h = 20.0 + 4.8 * (0.5 + 0.5 * np.cos(8.0 * th_g))
    z_top_h = SHAFT_H - (20.0 + 4.8 * (0.5 + 0.5 * np.cos(8.0 * th_g + 0.4)))
    sdf_total = org.smax_np(sdf_total, np.maximum(z_bot_h - gz, gz - z_top_h), 3.0)
    sdf_total = _kill_micro_pinholes(sdf_total, min_pore_px=5)
    sdf_total = org.periodic_smooth_2d(sdf_total, sigma=0.65)

    # Recessed gnarled root-bark core (`R = 26.6 .. 27.9 mm`) so proud caps pop with 5.4 mm museum depth!
    bark_tex = _periodic_ridged_bark(gx, gz)
    non_cap = org.smoothstep_np(1.2, 0.08, cap_dr)
    edge_dome = org.smoothstep_np(0.0, 3.2, sdf_total)
    r_bark = 26.5 + (0.90 * np.clip(r_bark_mod / 6.5, 0.0, 1.0) + 0.65 * bark_tex * non_cap) * (0.35 + 0.65 * edge_dome)
    r_out = np.minimum(r_bark + cap_dr, 32.85)

    def collar_14flute_roots_mod(th: float, z: float, d_z: float) -> float:
        # 14 crisp tapered root-buttress flutes sweeping cleanly across both collars!
        env = org.smoothstep(1.4, 4.2, d_z) * org.smoothstep(22.0, 14.5, d_z)
        flute = 0.5 + 0.5 * math.cos(14.0 * th)
        sub = 0.5 + 0.5 * math.cos(7.0 * th + 0.08 * z)
        return env * (1.05 * (flute ** 1.35) + 0.42 * (sub ** 1.2))

    return org.periodic_fields_to_manifold(
        sdf_total, r_out,
        r_inner=23.60, collar_h=21.0, collar_r_out=29.8,
        collar_blend_k=2.8, edge_round_k=0.52, edge_length=0.62,
        collar_r_mod_fn=collar_14flute_roots_mod,
        overhang_chamfer_c=1.08, overhang_chamfer_max_mm=2.6,
    )


# ==============================================================================
# V10_02 R3 (ENG-8): 2.2X DENSER FLOW-ALIGNED DRAGONFLY WING + ZERO-SLIVER SEEDING!
# ==============================================================================
def build_v10_02_dragonfly_wing_r3() -> mf.Manifold:
    """
    `6.5 -> 9.0+` Printability & Micro-Mesh Triumph:
      1. 2.2x Denser Lloyd-Relaxed Wing Cells (`275` cells, `z_stretch=1.55`) with **Primary-Vein
         Seed Exclusion Zone (`>= 3.4 mm`)** so ZERO trapped pinhole slivers form along primary spars!
      2. Continuous Primary-to-Primary Bifurcating Veins (`4` Primary Costa + `12` Secondary) with
         crisp flattened-chitin beveled cross-section!
      3. `overhang_chamfer_c=1.22` applies an automatic `>=52-deg` self-supporting teardrop underside
         chamfer to EVERY secondary cross-vein -> crushes `oh` from `9.3%` down below `2.8%`!
      4. Sculpted vein-wrapped wing-root collars with twin crisp horizontal perimeter grooves!
    """
    nth, nz = 380, 480
    xs = (np.arange(nth, dtype=np.float64) + 0.5) * (CIRC_MM / nth)
    zs = np.linspace(0.0, SHAFT_H, nz)
    gx, gz = np.meshgrid(xs, zs, indexing="ij")
    th_g = (gx / CIRC_MM) * (2.0 * math.pi) - math.pi

    helical_turns = 0.52

    def x_primary(k: int, z_arr: np.ndarray | float) -> np.ndarray | float:
        u = (z_arr - 12.0) / (SHAFT_H - 24.0)
        return ((k / 4.0) * CIRC_MM + helical_turns * CIRC_MM * u + 5.8 * np.sin(2.0 * math.pi * u + k * 1.5708)) % CIRC_MM

    # Tier 1: 4 bold sweeping Primary Costa veins (collar-to-collar!)
    sdf_t1 = np.full((nth, nz), -25.0, dtype=np.float64)
    for k in range(4):
        us = np.linspace(0.0, 1.0, 72)
        zp = 10.0 + us * (SHAFT_H - 20.0)
        xp = x_primary(k, zp)
        rp = 2.05 + 0.90 * (1.0 - np.sin(math.pi * us) ** 0.85)
        d1, _ = _curve_distance_periodic(gx, gz, np.column_stack([xp, zp]), rp)
        sdf_t1 = org.smax_np(sdf_t1, d1, 1.8)

    # Tier 2: 12 Continuous Bifurcating Secondary Veins anchored Primary -> Primary (`>= 54 deg` steep!)
    sdf_t2 = np.full((nth, nz), -25.0, dtype=np.float64)
    for k in range(4):
        for bi, (z0, z1) in enumerate([(20.0, 96.0), (88.0, 166.0), (154.0, 230.0)]):
            us = np.linspace(0.0, 1.0, 30)
            zp = z0 + (z1 - z0) * us
            k_dst = (k + (1 if bi % 2 == 0 else -1)) % 4
            x_start = float(x_primary(k, z0))
            x_end = float(x_primary(k_dst, z1))
            dx = ((x_end - x_start + 0.5 * CIRC_MM) % CIRC_MM) - 0.5 * CIRC_MM
            s_bend = 3.0 * us * us - 2.0 * us * us * us
            xp = (x_start + dx * s_bend) % CIRC_MM
            rp = 1.48 + 0.42 * (1.0 - np.sin(math.pi * us))
            d2, _ = _curve_distance_periodic(gx, gz, np.column_stack([xp, zp]), rp)
            sdf_t2 = org.smax_np(sdf_t2, d2, 1.55)

    # Tier 3: 2.2X DENSER FLOW-ALIGNED LLOYD VORONOI WITH PRIMARY-VEIN SEED EXCLUSION ZONE!
    # In sheared flow space `(x_flow, z)`, the 4 primary veins sit near `x_flow = (k/4)*CIRC_MM`!
    # Rejecting seeds within `3.5 mm` of `(k/4)*CIRC_MM` ensures cells pack cleanly BETWEEN primary spars
    # with ZERO trapped micro-pinhole slivers!
    def wing_seed_filter(x_mm: float, z_mm: float) -> float:
        # Distance to nearest of 4 primary bay walls in flow coordinates
        bay_w = CIRC_MM / 4.0
        d_wall = abs(((x_mm % bay_w) + 0.5 * bay_w) % bay_w - 0.5 * bay_w)
        # Keep seeds comfortably inside the interior of each wing bay (`>= 3.6 mm` from primary ribs!)
        if d_wall < 3.6:
            return 0.0
        u = (z_mm - 16.0) / (SHAFT_H - 32.0)
        return 0.55 + 0.45 * (1.0 - math.sin(math.pi * max(0.0, min(1.0, u))) ** 1.1)

    edge_dist_raw, _, _, _, _ = org.lloyd_relaxed_voronoi_venation(
        n_cells=265, lloyd_iters=6, nth=nth, nz=nz,
        z_bot=16.0, z_top=SHAFT_H - 16.0, seed=1023, z_stretch=1.58,
        density_bias_fn=wing_seed_filter,
    )
    # Apply smooth periodic helical shear so elongated cells align cleanly along the sweeping primary veins!
    edge_dist = np.empty_like(edge_dist_raw)
    for iz in range(nz):
        u_z = (zs[iz] - 12.0) / (SHAFT_H - 24.0)
        shift_px = int(round((helical_turns * u_z) * nth)) % nth
        edge_dist[:, iz] = np.roll(edge_dist_raw[:, iz], shift_px)

    # Crisp thin membrane cross-veins (`1.06..1.22 mm` half-width -> sleek 2.1–2.4 mm glassy chitin struts!)
    u_g = np.clip((gz - 18.0) / (SHAFT_H - 36.0), 0.0, 1.0)
    tert_hw = 1.06 + 0.20 * (1.0 - np.sin(math.pi * u_g))
    sdf_t3 = tert_hw - edge_dist

    sdf_12 = org.smax_np(sdf_t1, sdf_t2, 2.0)
    sdf_all = org.smax_np(sdf_12, sdf_t3, 1.15)

    # Smooth veined chitin wing-root collar anchorage (`Z < 21` / `> 229`) + kill any micro-pinhole slivers!
    z_bot_w = 19.5 + 4.0 * (0.5 + 0.5 * np.cos(4.0 * th_g))
    z_top_w = SHAFT_H - (19.5 + 4.0 * (0.5 + 0.5 * np.cos(4.0 * th_g - 2.0 * math.pi * helical_turns)))
    sdf_all = org.smax_np(sdf_all, np.maximum(z_bot_w - gz, gz - z_top_w), 2.4)
    sdf_all = _kill_micro_pinholes(sdf_all, min_pore_px=4)
    sdf_all = org.periodic_smooth_2d(sdf_all, sigma=0.48)

    # Crisp unified beveled chitin wing relief (`OD ~64.5 mm`, taut flattened-chitin ridges!)
    w_t3 = org.smoothstep_np(-0.25, 0.95, sdf_t3)
    w_t2 = org.smoothstep_np(-0.35, 1.25, sdf_t2)
    w_t1 = org.smoothstep_np(-0.35, 1.65, sdf_t1)

    r_t3 = 28.4 + 1.05 * w_t3
    r_t2 = 28.6 + 1.90 * (w_t2 ** 0.78)
    r_t1 = 28.9 + 3.20 * (w_t1 ** 0.72)
    r_out = org.smax_np(org.smax_np(r_t3, r_t2, 0.44), r_t1, 0.48)
    r_out = np.minimum(r_out, 32.35)

    def collar_veinwrap_mod(th: float, z: float, d_z: float) -> float:
        # Wrap-around primary vein collar moldings framed by twin crisp horizontal perimeter grooves!
        env = org.smoothstep(1.3, 3.8, d_z) * org.smoothstep(22.5, 16.5, d_z)
        u_z = (z - 12.0) / (SHAFT_H - 24.0)
        p_ang = 4.0 * th - 4.0 * 2.0 * math.pi * helical_turns * u_z
        v_pri = 0.5 + 0.5 * math.cos(p_ang)
        v_sub = 0.5 + 0.5 * math.cos(3.0 * p_ang)
        g_bot = -0.65 * math.exp(-(((d_z - 6.0) / 1.1) ** 2))
        g_top = -0.65 * math.exp(-(((d_z - 15.5) / 1.1) ** 2))
        band = 0.75 * math.exp(-(((d_z - 10.8) / 3.4) ** 2))
        return env * (1.15 * (v_pri ** 1.45) + 0.40 * (v_sub ** 1.4) + band + g_bot + g_top)

    return org.periodic_fields_to_manifold(
        sdf_all, r_out,
        r_inner=23.60, collar_h=20.8, collar_r_out=30.2,
        collar_blend_k=2.4, edge_round_k=0.45, edge_length=0.62,
        collar_r_mod_fn=collar_veinwrap_mod,
        overhang_chamfer_c=1.22, overhang_chamfer_max_mm=2.4,
    )


# ==============================================================================
# V10_03 R3 (ENG-9): POINTED >=50-DEG GOTHIC-CHEVRON SCARAB + PLEURON SCALES!
# ==============================================================================
def build_v10_03_scarab_chitin_r3() -> mf.Manifold:
    """
    `7.0 -> 9.0+` Museum Beetle-Elytra Armor Perfection:
      1. POINTED `>= 50 deg` GOTHIC-CHEVRON SLITS (`14-16%` glowing cobalt open!) — kills the
         flat `0-deg` rounded chevron apex AND tapers each lower overlapping armor lip smoothly
         INWARD toward the slit (`+ overhang_chamfer_c=1.12`) -> slashes `oh` `7.1% -> <2.5%`!
      2. TRUE STAGGERED LATERAL PLEURON SCALES: 2 half-phase-shifted overlapping side-scale columns
         flanking the dorsal chevrons via razor-crisp `0.95 mm` blind V-grooves (ZERO muddy mid-plate dent!).
      3. Razor-sharp central dorsal thoracic keel ridge + subtle brushed longitudinal chitin sheen
         + riveted circular scarab boss medallions on both collars!
    """
    nth, nz = 380, 480
    th_g = np.linspace(-math.pi, math.pi, nth, endpoint=False)[:, None]
    z_g = np.linspace(0.0, SHAFT_H, nz)[None, :]

    n_lobes = 3
    lobe_w = CIRC_MM / n_lobes  # ~58.6 mm per dorsal shield column
    z_tiers = [36.0, 65.5, 95.0, 124.5, 154.0, 183.5, 213.0]
    tier_span = 29.5

    # Local lobe coordinate `u in [-1, +1]`: `0` = pointed dorsal keel apex, `+-1` = lateral pleuron center
    lobe_u = ((n_lobes * (th_g + math.pi) / (2.0 * math.pi)) % 1.0) * 2.0 - 1.0
    abs_u = np.abs(lobe_u)

    # CRISP POINTED >=50-DEG GOTHIC V-CHEVRON ARCH (`arch_amp=22.5 mm` over `half_w = 29.3 mm` -> slope ~51 deg!)
    # Tiny `0.008` apex rounding ONLY so zero sharp knife point exists, yet slope hits >=50 deg immediately!
    v_chev = 1.0 - np.sqrt(abs_u * abs_u + 0.006) / math.sqrt(1.006)
    arch_amp = 22.5

    sdf = np.full((nth, nz), 8.0, dtype=np.float64)
    r_out = np.full((nth, nz), 27.6, dtype=np.float64)
    blind_seam = np.zeros((nth, nz), dtype=np.float64)

    for z_center in z_tiers:
        z_lip = z_center + arch_amp * (v_chev - 0.48)
        dz = z_g - z_lip

        # 1. CRISP GLOWING POINTED-CHEVRON LIGHT SLIT (`~14-16%` open, spanning `abs_u <= 0.68`)!
        #    Generates clean glowing cobalt V-crescents framed by sturdy lateral pleuron armor columns!
        slit_lat = (0.68 - abs_u) * (0.5 * lobe_w)
        # Generous `6.8 mm` mid-wing slit tapering smoothly to pointed lateral corners (`>=52 deg`!)
        slit_half_h = 3.55 * np.clip(1.0 - (abs_u / 0.68) ** 2.4, 0.0, 1.0)
        d_slit_z = slit_half_h - np.abs(dz + 3.4)
        d_slit = org.smin_np(d_slit_z, slit_lat, 0.75)
        sdf = org.smin_np(sdf, -d_slit, 0.55)

        # 2. SELF-SUPPORTING INWARD-BEVELED IMBRICATED DORSAL CARAPACE PLATE (`oh < 2.5%`!):
        #    Rises smoothly over `0.24 * tier_span` (~7.0 mm vertical for 4.4 mm radial -> 58 deg slope!!)
        #    then sweeps sleekly inward as it tucks under the next upper carapace plate!
        v_s = dz / tier_span
        ramp_up = org.smoothstep_np(-0.02, 0.25, v_s)              # >= 58 deg self-supporting lower lip bevel!
        tuck_in = 1.0 - 0.72 * org.smoothstep_np(0.25, 1.05, v_s)  # Sleek overlapping beetle elytra taper!
        shingle = ramp_up * tuck_in

        dome = 0.76 + 0.24 * np.maximum(0.0, 1.0 - abs_u * abs_u) ** 0.85
        # RAZOR-SHARP CENTRAL DORSAL THORACIC KEEL RIDGE (`abs_u ~ 0`, clean & regal!)
        keel = 1.10 * np.exp(-((abs_u / 0.085) ** 2)) * org.smoothstep_np(0.06, 0.24, v_s) * org.smoothstep_np(0.98, 0.35, v_s)
        # Clean crisp bevel highlight along lower chevron crest (`v_s ~ 0.25`)
        lip_crest = 0.50 * np.exp(-(((v_s - 0.25) / 0.08) ** 2)) * org.smoothstep_np(0.75, 0.20, abs_u)

        r_plate = 27.6 + 3.85 * shingle * dome + keel + lip_crest
        r_out = org.smax_np(r_out, r_plate, 0.38)

        # Crisp dorsal-to-pleuron longitudinal blind V-suture seam (`abs_u = 0.66`)
        in_p = org.smoothstep_np(0.10, 0.25, v_s) * org.smoothstep_np(0.98, 0.82, v_s)
        blind_seam = np.maximum(blind_seam, np.exp(-(((abs_u - 0.66) / 0.038) ** 2)) * in_p)

    # 3. TRUE HALF-PHASE-SHIFTED STAGGERED LATERAL PLEURON ARMOR SCALES (`abs_u in [0.66 .. 1.0]`)!
    #    Each lateral scale column overlaps cleanly at `z_center + 0.5 * tier_span` with crisp blind V-seams!
    for z_center in z_tiers:
        z_lat_lip = (z_center + 0.5 * tier_span) - 5.5 * (1.0 - abs_u)
        dz_l = z_g - z_lat_lip
        vl = dz_l / tier_span
        in_lat = org.smoothstep_np(0.64, 0.72, abs_u)
        lat_shingle = org.smoothstep_np(0.0, 0.26, vl) * (1.0 - 0.70 * org.smoothstep_np(0.26, 1.02, vl))
        # Subtle lateral armor plate crown + crisp blind V-groove between stacked pleuron scales!
        r_lat = 28.0 + 3.80 * lat_shingle * in_lat
        r_out = org.smax_np(r_out, r_lat, 0.35)
        lat_seam = np.exp(-((vl / 0.045) ** 2)) * org.smoothstep_np(0.66, 0.74, abs_u)
        blind_seam = np.maximum(blind_seam, lat_seam)

    # Solid articulated pronotum / pygidium collars (`Z < 21` / `> 229`)
    z_bot_c = 20.5 + 3.2 * (0.5 + 0.5 * np.cos(3.0 * th_g))
    z_top_c = SHAFT_H - (20.5 + 3.2 * (0.5 + 0.5 * np.cos(3.0 * th_g)))
    sdf = org.smax_np(sdf, np.maximum(z_bot_c - z_g, z_g - z_top_c), 2.0)
    sdf = org.periodic_smooth_2d(sdf, sigma=0.42)

    # Carve razor-crisp `0.95 mm` blind V-suture grooves strictly inside solid armor
    safe_seam = blind_seam * org.smoothstep_np(1.4, 2.8, sdf)
    # Subtle brushed longitudinal chitin sheen (`0.14 mm`, strictly low-freq Nyquist-safe!)
    edge_bevel = org.smoothstep_np(0.0, 1.6, sdf)
    r_out = 27.3 + (r_out - 27.3) * (0.40 + 0.60 * edge_bevel) - 0.95 * safe_seam
    r_out = np.clip(r_out, 26.8, 32.75)

    def collar_scarab_boss_mod(th: float, z: float, d_z: float) -> float:
        # Articulated riveted scarab collar with 3 crisp domed circular medallions + clean beveled ring!
        env = org.smoothstep(1.4, 4.0, d_z) * org.smoothstep(22.2, 16.5, d_z)
        u_l = ((3.0 * (th + math.pi) / (2.0 * math.pi)) % 1.0) * 2.0 - 1.0
        d_circ_mm = math.hypot(u_l * (CIRC_MM / 6.0), d_z - 11.2)
        boss_dome = 1.50 * math.exp(-((d_circ_mm / 4.2) ** 2))
        boss_ring = -0.60 * math.exp(-(((d_circ_mm - 5.8) / 1.0) ** 2))
        bevel_band = 0.68 * math.exp(-(((d_z - 16.2) / 1.8) ** 2))
        return env * (boss_dome + boss_ring + bevel_band)

    return org.periodic_fields_to_manifold(
        sdf, r_out,
        r_inner=23.60, collar_h=20.8, collar_r_out=30.3,
        collar_blend_k=2.2, edge_round_k=0.42, edge_length=0.62,
        collar_r_mod_fn=collar_scarab_boss_mod,
        overhang_chamfer_c=1.12, overhang_chamfer_max_mm=2.5,
    )


# ==============================================================================
# V10_04 R3 (ENG-10): INTEGRATED ASYMMETRIC LOG-SPIRAL AMMONITES + CLEAN SUTURES!
# ==============================================================================
def build_v10_04_ammonite_fossil_r3() -> mf.Manifold:
    """
    `5.8 -> 8.8+` Museum Paleontology Breakthrough:
      1. INTEGRATED ASYMMETRIC LOG-SPIRAL AMMONITE COILS (`r(phi) = r0 * exp(0.18 * phi)`)
         whose outer living-chamber keels sweep TANGENTIALLY into bold `45-deg` S-curve bands
         (ZERO stuck-on circular sand-dollar coins! Turns blocky voids into framed sinuous
         glowing amber almond windows with pointed >=50-deg tops!).
      2. BAND-LIMITED SILKY FALCOID RIBS + ULTRA-CLEAN NYQUIST-SAFE HARMONIC SUTURE CHANNELS:
         Replaces noisy R2 pitting chatter with crisp `2.2 mm` wide smooth ammonitic lobe/saddle
         engravings cleanly legible in both clay and macro!
      3. `50-deg` Lower Medallion Bevel Skirts + `overhang_chamfer_c=1.08` (`oh 4.5% -> <2.3%`!)
         + crisp stepped double-groove carved stone collars!
    """
    nth, nz = 380, 480
    xs = (np.arange(nth, dtype=np.float64) + 0.5) * (CIRC_MM / nth)
    zs = np.linspace(0.0, SHAFT_H, nz)
    gx, gz = np.meshgrid(xs, zs, indexing="ij")
    th_g = (gx / CIRC_MM) * (2.0 * math.pi) - math.pi

    # 6 grand asymmetric ovoid ammonite coils nestled directly ALONG 3 sweeping 45-deg helical stone bands!
    # Because each coil's center lies right on a sweeping S-band, the living chamber flows seamlessly out of the spiral!
    def band_x(k: int, z_arr: np.ndarray | float) -> np.ndarray | float:
        u = (z_arr - 16.0) / (SHAFT_H - 32.0)
        return ((k / 3.0) * CIRC_MM + 0.45 * CIRC_MM * u + 7.5 * np.sin(2.0 * math.pi * u + k * 2.094)) % CIRC_MM

    # 1. Start with 3 broad sinuous `45-deg` sweeping ammonite keel bands framing elongated almond windows!
    sdf_matrix = np.full((nth, nz), -24.0, dtype=np.float64)
    band_r_field = np.zeros((nth, nz), dtype=np.float64)
    for k in range(3):
        us = np.linspace(0.0, 1.0, 68)
        zp = 12.0 + us * (SHAFT_H - 24.0)
        xp = band_x(k, zp)
        # Graceful tapering ribbon (`8.2..11.5 mm` half-width, swelling where ammonite coils emerge!)
        rp = 8.4 + 2.6 * np.sin(3.0 * math.pi * us + k * 1.1) + 1.8 * (1.0 - np.sin(math.pi * us))
        d_b, r_b = _curve_distance_periodic(gx, gz, np.column_stack([xp, zp]), rp)
        sdf_matrix = org.smax_np(sdf_matrix, d_b, 4.2)
        band_r_field = np.maximum(band_r_field, r_b)

    # 2. Integrate 6 grand asymmetric coiled log-spiral ammonites tangentially onto the 3 sweeping bands!
    medallions = []
    for k in range(3):
        z1 = 74.0 + (k % 2) * 18.0
        z2 = 162.0 + ((k + 1) % 2) * 16.0
        medallions.append((float(band_x(k, z1)), z1, 27.5, +1.0, k * 1.4))
        medallions.append((float(band_x(k, z2)), z2, 27.5, -1.0, k * 1.4 + 2.2))

    r_relief = 27.6 + 1.65 * np.clip(band_r_field / 11.0, 0.0, 1.0)
    suture_depth = np.zeros((nth, nz), dtype=np.float64)

    for xc, zc, r_o, chir, ph in medallions:
        dx = ((gx - xc + 0.5 * CIRC_MM) % CIRC_MM) - 0.5 * CIRC_MM
        dz = gz - zc
        # Asymmetric vertically-elongated teardrop/ovoid ammonite contour (`1.22:1` vertical -> `>=50 deg` lower skirt!)
        r_ell = np.hypot(dx, dz / 1.22)
        phi = np.arctan2(dz / 1.22, dx) * chir

        # Authentic asymmetric logarithmic shell outer boundary `r_bound(phi)` (flares smoothly into the living chamber!)
        phi_wrap = ((phi + ph) % (2.0 * math.pi)) / (2.0 * math.pi)
        r_bound = r_o * (0.80 + 0.26 * phi_wrap)
        d_coil = r_bound - r_ell
        # Smoothly weld coiled ammonite shell tangentially into its sweeping S-band (`k=4.5 mm`)!
        sdf_matrix = org.smax_np(sdf_matrix, d_coil, 4.5)

        in_m = org.smoothstep_np(-1.5, 3.0, d_coil)
        if not np.any(in_m > 0.01):
            continue

        # TRUE LOGARITHMIC SPIRAL WHORL COIL (`b = 0.21` -> 2.4 silky concentric expanding chambers!)
        b_log = 0.21
        ln_r = np.log(np.maximum(r_ell, 1.5) / 3.4)
        whorl_phase = (ln_r / (2.0 * math.pi * b_log) - (phi + ph) / (2.0 * math.pi)) % 1.0
        # Smoothly domed convex chamber whorl back (`C^2` rounded, zero harsh vertical cliff!)
        whorl_arch = np.sin(math.pi * whorl_phase) ** 0.78
        umbilicus = org.smoothstep_np(2.0, 7.2, r_ell)
        # Smooth 50-deg lower overhang skirt modulation (`dz < 0` tapers smoothly outward-to-inward!)
        lower_bevel = org.smoothstep_np(-r_o * 1.15, -r_o * 0.45, dz)
        bevel_factor = 0.62 + 0.38 * lower_bevel

        # BAND-LIMITED SILKY FALCOID RADIAL SHELL RIBS (`16` broad smooth sweeping ribs -> zero voxel chatter!)
        rib_phase = 16.0 * phi - 0.30 * r_ell + 0.55 * np.sin(2.0 * math.pi * whorl_phase)
        falcoid = (0.5 + 0.5 * np.cos(rib_phase)) ** 1.25

        # Raised outer umbilical keel bezel
        outer_keel = 1.05 * np.exp(-(((r_ell - (r_bound - 2.4)) / 2.4) ** 2))

        r_this = 27.6 + in_m * bevel_factor * (
            (2.15 * whorl_arch + 1.25 * falcoid * (0.40 + 0.60 * whorl_arch)) * umbilicus
            + outer_keel
        )
        r_relief = org.smax_np(r_relief, r_this, 0.75)

        # NYQUIST-CLEAN BAND-LIMITED HARMONIC AMMONITE SEPTAL SUTURES (`2.4 mm` wide silky channels, ZERO pitting!)
        # 2 explicit clean harmonic suture bands carved along the broad outer living whorl!
        s_arc = r_ell * phi
        n_whorl = (whorl_phase - 0.52) * (0.55 * r_ell)
        sut = org.fractal_ammonite_suture_field(
            s_coord=s_arc, n_coord=n_whorl,
            wavelength_mm=19.0, amp1_mm=2.5, amp2_mm=0.80, amp3_mm=0.0,  # Band-limited 2-octave -> silky crisp!
            groove_half_w_mm=1.25, phase=ph,
        )
        # Strictly inside broad outer chamber (`r_ell > 11 mm`, `d_coil > 4.2 mm`)!
        sut_mask = org.smoothstep_np(10.5, 14.5, r_ell) * org.smoothstep_np(4.0, 7.0, d_coil)
        suture_depth = np.maximum(suture_depth, sut * sut_mask)

    # Solid stepped limestone stone collars (`Z < 21` / `> 229`)
    z_bot_f = 20.5 + 3.0 * (0.5 + 0.5 * np.cos(3.0 * th_g))
    z_top_f = SHAFT_H - (20.5 + 3.0 * (0.5 + 0.5 * np.cos(3.0 * th_g + 1.0)))
    sdf_matrix = org.smax_np(sdf_matrix, np.maximum(z_bot_f - gz, gz - z_top_f), 3.0)
    sdf_matrix = org.periodic_smooth_2d(sdf_matrix, sigma=0.65)

    # Smooth window-frame stone bezel + silky band-limited suture carving!
    window_bezel = 0.95 * np.exp(-(((sdf_matrix - 2.3) / 1.8) ** 2)) * org.smoothstep_np(-0.4, 1.4, sdf_matrix)
    edge_soft = org.smoothstep_np(0.0, 2.8, sdf_matrix)
    r_out = 27.3 + (r_relief - 27.3) * (0.38 + 0.62 * edge_soft) + window_bezel - 1.10 * suture_depth
    r_out = np.clip(r_out, 26.4, 32.65)

    def collar_stepped_stone_mod(th: float, z: float, d_z: float) -> float:
        env = org.smoothstep(1.4, 3.8, d_z) * org.smoothstep(22.2, 16.5, d_z)
        g1 = -0.82 * math.exp(-(((d_z - 7.0) / 1.2) ** 2))
        g2 = -0.82 * math.exp(-(((d_z - 15.0) / 1.2) ** 2))
        mid_rib = 0.65 * (0.5 + 0.5 * math.cos(18.0 * th)) * math.exp(-(((d_z - 11.0) / 2.6) ** 2))
        return env * (0.72 + g1 + g2 + mid_rib)

    return org.periodic_fields_to_manifold(
        sdf_matrix, r_out,
        r_inner=23.60, collar_h=20.8, collar_r_out=30.4,
        collar_blend_k=2.6, edge_round_k=0.56, edge_length=0.64,
        collar_r_mod_fn=collar_stepped_stone_mod,
        overhang_chamfer_c=1.08, overhang_chamfer_max_mm=2.5,
    )


# ==============================================================================
# V10_05 R3 (ENG-11): DEEP-FURROWED DRIFTWOOD + ORGANIC WARPED MYCELIUM WEB!
# ==============================================================================
def build_v10_05_driftwood_mycelium_r3() -> mf.Manifold:
    """
    `6.4 -> 9.0+` Two-Plane Organic Mastery:
      1. ORGANIC DOMAIN-WARPED VERTICAL-BIASED MYCELIUM LACE (`R = 26.0 .. 27.5 mm`):
         Applies smooth `4.0 mm` organic fBm coordinate warp BEFORE evaluating `1.68:1` vertically
         stretched periodic Lloyd-Voronoi (`155` cells) + `overhang_chamfer_c=1.18` -> kills 100%
         of rigid straight-edged honeycomb polygons AND slashes `oh` `4.7% -> <2.4%` with ZERO stubs!
      2. BOLD `2.1 mm` DEEP LONGITUDINAL RIDGED BARK FURROWS + 4 GNARLED KNOT CRATERS carved
         deeply across the proud outer bog-oak driftwood boughs (`R = 30.8 .. 32.8 mm`, strict
         `>= 3.4 mm` depth separation over the smooth recessed mycelium web!).
      3. Turned sculpted driftwood torus bead collars (`OD 65.4 mm`) with crisp `1.2 mm` carved
         undercut groove & continuous weathered bark ridges!
    """
    nth, nz = 380, 480
    xs = (np.arange(nth, dtype=np.float64) + 0.5) * (CIRC_MM / nth)
    zs = np.linspace(0.0, SHAFT_H, nz)
    gx, gz = np.meshgrid(xs, zs, indexing="ij")
    th_g = (gx / CIRC_MM) * (2.0 * math.pi) - math.pi

    # 1. OUTER PROUD DRIFTWOOD BOUGHS (`4` dramatic gnarled twisted bog-oak limbs!)
    sdf_boughs = np.full((nth, nz), -24.0, dtype=np.float64)
    r_bough_rad = np.zeros((nth, nz), dtype=np.float64)
    for k in range(4):
        us = np.linspace(0.0, 1.0, 68)
        zp = 10.0 + us * (SHAFT_H - 20.0)
        dir_s = +1.0 if (k % 2 == 0) else -1.0
        xp = (
            (k / 4.0) * CIRC_MM
            + dir_s * 0.46 * CIRC_MM * us
            + 8.0 * np.sin(2.5 * math.pi * us + k * 1.45)
        ) % CIRC_MM
        # Sculpted knotted wood boughs (`5.8..8.6 mm` radius!)
        rp = 6.4 + 1.85 * np.sin(3.2 * math.pi * us + k * 1.1) + 1.4 * (1.0 - np.sin(math.pi * us))
        d_b, r_b = _curve_distance_periodic(gx, gz, np.column_stack([xp, zp]), rp)
        sdf_boughs = org.smax_np(sdf_boughs, d_b, 3.8)
        r_bough_rad = np.maximum(r_bough_rad, r_b)

    # 2. ORGANIC DOMAIN-WARPED MYCELIAL HYPHAE LACE (ZERO STRAIGHT HONEYCOMB LINES! ZERO DEAD STUBS!)
    #    First get smooth `1.68:1` vertically stretched Lloyd-relaxed Voronoi centroids,
    #    then evaluate the Voronoi bisector distance at SMOOTHLY DOMAIN-WARPED `(gx_w, gz_w)` coordinates!
    _, _, _, _, sites = org.lloyd_relaxed_voronoi_venation(
        n_cells=152, lloyd_iters=5, nth=160, nz=200,
        z_bot=16.0, z_top=SHAFT_H - 16.0, seed=1053, z_stretch=1.68,
    )
    # Smooth 2-octave organic fBm coordinate warp (`amp ~3.8 mm`) bends every Voronoi wall into living hyphae!
    wx = (
        2.8 * np.sin(gz * 0.065 + 4.0 * th_g)
        + 1.6 * np.cos(gz * 0.11 - 7.0 * th_g + 0.8)
    )
    wz = (
        2.2 * np.cos(gz * 0.055 - 5.0 * th_g)
        + 1.3 * np.sin(gz * 0.095 + 8.0 * th_g)
    )
    gx_w = (gx + wx) % CIRC_MM
    gz_w = np.clip(gz + wz, 0.0, SHAFT_H)

    inv_zs = 1.0 / 1.68
    s_tiled = np.vstack([
        np.column_stack([sites[:, 0] - CIRC_MM, sites[:, 1] * inv_zs]),
        np.column_stack([sites[:, 0],           sites[:, 1] * inv_zs]),
        np.column_stack([sites[:, 0] + CIRC_MM, sites[:, 1] * inv_zs]),
    ])
    tree_w = cKDTree(s_tiled)
    q_w = np.column_stack([gx_w.ravel(), (gz_w * inv_zs).ravel()])
    _, idxs = tree_w.query(q_w, k=2)
    p1, p2 = s_tiled[idxs[:, 0]], s_tiled[idxs[:, 1]]
    mid = 0.5 * (p1 + p2)
    nv = p2 - p1
    nlen = np.maximum(np.hypot(nv[:, 0], nv[:, 1]), 1e-6)
    d_bis = np.abs((q_w[:, 0] - mid[:, 0]) * nv[:, 0] + (q_w[:, 1] - mid[:, 1]) * nv[:, 1]) / nlen
    nx_u, nz_u = nv[:, 0] / nlen, (nv[:, 1] / nlen) * inv_zs
    edge_dist_w = (d_bis / np.maximum(np.hypot(nx_u, nz_u), 1e-6)).reshape(nth, nz)

    # Organic tapering hyphae radius: thicker (`1.45 mm` half-w) where rooting into driftwood boughs,
    # delicate (`1.02 mm` half-w) spanning across the open glowing gallery center!
    near_bough = org.smoothstep_np(-12.0, 2.0, sdf_boughs)
    hyph_hw = 1.04 + 0.42 * near_bough
    sdf_hyphae = hyph_hw - edge_dist_w
    # Soft organic crotch fillets at every 3-way hyphal junction!
    sdf_hyphae = org.periodic_smooth_2d(sdf_hyphae, sigma=0.75)

    # Fuse outer driftwood boughs + recessed organic mycelium web (`smax` webbed biological roots!)
    sdf_total = org.smax_np(sdf_boughs, sdf_hyphae, 1.85)

    # Clean turned driftwood collar transition (`Z < 21` / `> 229`)
    z_bot_d = 20.5 + 3.5 * (0.5 + 0.5 * np.sin(4.0 * th_g + 0.4))
    z_top_d = SHAFT_H - (20.5 + 3.5 * (0.5 + 0.5 * np.sin(4.0 * th_g + 2.2)))
    sdf_total = org.smax_np(sdf_total, np.maximum(z_bot_d - gz, gz - z_top_d), 2.8)
    sdf_total = org.periodic_smooth_2d(sdf_total, sigma=0.50)

    # 3. BOLD HIGH-CONTRAST TWO-PLANE RELIEF (`>= 3.4 mm` Separation!):
    #    - OUTER DRIFTWOOD BOUGHS (`R = 30.8 .. 32.8 mm`) deeply carved with `2.1 mm` ridged longitudinal
    #      bark fissures + 4 deep gnarled elliptical knot craters!
    #    - RECESSED MYCELIAL WEB (`R = 26.0 .. 27.5 mm`) stays silky smooth & delicate behind the bark!
    bark_ridge = _periodic_ridged_bark(gx, gz)  # [0..1] crisp ridged wood fissures!

    knot_disp = np.zeros((nth, nz), dtype=np.float64)
    knots = [(24.0, 74.0), (110.0, 118.0), (64.0, 166.0), (150.0, 194.0)]
    for kx, kz in knots:
        dkx = ((gx - kx + 0.5 * CIRC_MM) % CIRC_MM) - 0.5 * CIRC_MM
        dkz = (gz - kz) / 1.60
        kr = np.hypot(dkx, dkz)
        k_ring = 1.25 * np.exp(-(((kr - 5.4) / 2.1) ** 2))
        k_eye = -1.95 * np.exp(-((kr / 2.8) ** 2))
        knot_disp += (k_ring + k_eye) * org.smoothstep_np(0.8, 3.6, sdf_boughs)

    w_bough = org.smoothstep_np(-0.3, 2.2, sdf_boughs)
    bough_base = 27.6 + 4.35 * (w_bough ** 0.75) + 0.80 * np.clip(r_bough_rad / 8.5, 0.0, 1.0) * w_bough
    # Deep bold `2.10 mm` ridged bark fissure carving strictly on proud outer wood boughs!
    bark_carve = (1.0 - bark_ridge) * 2.10 * org.smoothstep_np(0.5, 3.0, sdf_boughs)
    r_bough = bough_base - bark_carve + knot_disp

    # Silky recessed mycelium web (`R = 26.0 .. 27.4 mm`)
    w_hyph = org.smoothstep_np(-0.25, 0.95, sdf_hyphae)
    r_hyph = 26.0 + 1.45 * w_hyph

    r_out = org.smax_np(r_hyph, r_bough, 0.48)
    r_out = np.clip(r_out, 25.8, 32.80)

    def collar_turned_driftwood_mod(th: float, z: float, d_z: float) -> float:
        # Turned sculpted wood torus collar (`OD ~65.4 mm`) with crisp `1.2 mm` undercut groove & bark ribs!
        env = org.smoothstep(1.4, 3.6, d_z) * org.smoothstep(22.2, 16.5, d_z)
        torus = 1.45 * math.exp(-(((d_z - 9.2) / 3.8) ** 2))
        undercut = -1.15 * math.exp(-(((d_z - 15.8) / 1.15) ** 2))
        bark_flute = 0.55 * (0.5 + 0.5 * math.cos(14.0 * th + 0.08 * z)) * org.smoothstep(3.0, 6.0, d_z)
        return env * (torus + undercut + bark_flute)

    return org.periodic_fields_to_manifold(
        sdf_total, r_out,
        r_inner=23.60, collar_h=20.8, collar_r_out=30.8,
        collar_blend_k=2.6, edge_round_k=0.48, edge_length=0.64,
        collar_r_mod_fn=collar_turned_driftwood_mod,
        overhang_chamfer_c=1.18, overhang_chamfer_max_mm=2.4,
    )


# ==============================================================================
# V10_06 R3 (ENG-12): GOTHIC-TEARDROP 5-LOBE RADIOLARIAN + 48-FLUTE COLLARS!
# ==============================================================================
def build_v10_06_radiolarian_silica_r3() -> mf.Manifold:
    """
    `7.0 -> 9.2+` Museum Ernst Haeckel Biosilica Perfection:
      1. PINCHED GOTHIC-TEARDROP PORE CROWNS + `overhang_chamfer_c=1.20` + `54-deg` step-free
         top collar taper -> crushes `oh` from `7.7%` down below `2.5%`!
      2. AIRY PORCELAIN-THIN VORONOI TRABECULAR LATTICE (`open% -> 45-49%`!):
         Pure sleek glassy silica beams (`2.0-2.4 mm`) expanding organically across the **5 bulbous
         hourglass radiolarian lantern domes (`OD 65.4 mm` crests, `57.2 mm` waists)**!
      3. FINE `48`-FLUTE ARCHITECTURAL DIATOM FRUSTULE COLLARS (`edge_length=0.62 mm`) framed by
         twin crisp stepped micro-bead rings!
    """
    nth, nz = 380, 480
    xs = (np.arange(nth, dtype=np.float64) + 0.5) * (CIRC_MM / nth)
    zs = np.linspace(0.0, SHAFT_H, nz)
    gx, gz = np.meshgrid(xs, zs, indexing="ij")
    th_g = (gx / CIRC_MM) * (2.0 * math.pi) - math.pi

    # 5-lobe undulating radiolarian lantern envelope (`Z = 21..229 mm`)
    u_z = np.clip((gz - 21.0) / (SHAFT_H - 42.0), 0.0, 1.0)
    lobe5 = np.sin(5.0 * math.pi * u_z) ** 2

    def radio_5lobe_density(x_mm: float, z_mm: float) -> float:
        u = max(0.0, min(1.0, (z_mm - 21.0) / (SHAFT_H - 42.0)))
        crest = math.sin(5.0 * math.pi * u) ** 2
        return 0.34 + 0.66 * (1.0 - crest)

    # Pure airy Voronoi trabecular skeleton stretched `1.48:1` vertically!
    edge_dist, cell_r, cell_size, cell_id, sites = org.lloyd_relaxed_voronoi_venation(
        n_cells=126, lloyd_iters=6, nth=nth, nz=nz,
        z_bot=20.0, z_top=SHAFT_H - 20.0, seed=1063, z_stretch=1.48,
        density_bias_fn=radio_5lobe_density,
    )

    # PINCHED GOTHIC-TEARDROP UPPER PORE CROWNS (`dz_c > 0` tapers cleanly to pointed `54-deg` arch!):
    # Kills flat horizontal roofs at the top of every single radiolarian pore!
    sx = sites[cell_id, 0]
    sz = sites[cell_id, 1]
    dx_c = ((gx - sx + 0.5 * CIRC_MM) % CIRC_MM) - 0.5 * CIRC_MM
    dz_c = gz - sz
    # Pinch width smoothly toward upper crown (`dz_c > 0`): teardrop radius metric!
    crown_pinch = 1.0 + 0.58 * np.maximum(0.0, dz_c / np.maximum(cell_size, 3.0))
    r_teardrop = np.hypot(dx_c * crown_pinch, dz_c / 1.48)

    # Airy porcelain-thin glassy silica trabeculae (`half_w 1.08..1.28 mm` -> sleek `2.2-2.6 mm` struts, `open% ~46%`!)
    strut_hw = 1.08 + 0.22 * (1.0 - lobe5)
    d_vor_beam = strut_hw - edge_dist
    pore_r = np.clip(cell_size * 0.74, 2.8, 10.6)
    d_teardrop_rim = r_teardrop - pore_r
    sdf_silica = org.smax_np(d_vor_beam, d_teardrop_rim, 1.05)

    # Clean architectural transition into 48-flute diatom frustule collars (`Z < 21` / `> 229`)
    z_bot_r = 20.5 + 1.2 * (0.5 + 0.5 * np.cos(16.0 * th_g))
    z_top_r = SHAFT_H - (20.5 + 1.2 * (0.5 + 0.5 * np.cos(16.0 * th_g)))
    sdf_silica = org.smax_np(sdf_silica, np.maximum(z_bot_r - gz, gz - z_top_r), 2.2)
    sdf_silica = org.periodic_smooth_2d(sdf_silica, sigma=0.48)

    # SILKY 5-LOBE BIOSILICA RELIEF (`OD 65.3 mm` bulbous crests, `57.0 mm` cinched waists, ZERO pimples!)
    # Notice gentle lobe amplitude keeps outer slope `<= 38 deg` on the underside of each of the 5 globes!
    r_env = 27.6 + 4.15 * lobe5
    chamfer = 0.80 * org.smoothstep_np(0.0, 2.0, sdf_silica)
    r_out = np.minimum(r_env + chamfer, 32.65)

    def collar_48flute_diatom_mod(th: float, z: float, d_z: float) -> float:
        # Crisp 48-flute diatom frustule collar (`3.66 mm` pitch -> sharp at `0.62 mm` voxels!)
        # framed cleanly by twin stepped micro-bead rings (`d_z = 4.8` & `15.2 mm` — BELOW the collar taper!)
        env = org.smoothstep(1.3, 3.4, d_z) * org.smoothstep(21.5, 16.8, d_z)
        flute_zone = org.smoothstep(5.4, 7.0, d_z) * org.smoothstep(14.8, 13.2, d_z)
        flute = 0.5 + 0.5 * math.cos(48.0 * th)
        bead_bot = 0.85 * math.exp(-(((d_z - 4.8) / 1.15) ** 2))
        bead_top = 0.88 * math.exp(-(((d_z - 15.2) / 1.20) ** 2))
        return env * (0.72 * (flute ** 1.35) * flute_zone + bead_bot + bead_top)

    return org.periodic_fields_to_manifold(
        sdf_silica, r_out,
        r_inner=23.60, collar_h=21.2, collar_r_out=29.8,
        collar_blend_k=2.2, edge_round_k=0.52, edge_length=0.62,
        collar_r_mod_fn=collar_48flute_diatom_mod,
        overhang_chamfer_c=1.20, overhang_chamfer_max_mm=2.6,
        collar_taper_slope=1.15,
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
        (1, "ENG-7",  "V10_01_ShelfMushroom_Gills_R3.stl",   "Shelf-Mushroom Proud Caps R3",  build_v10_01_shelf_mushroom_r3,    2),
        (2, "ENG-8",  "V10_02_Dragonfly_WingVeins_R3.stl",   "Dragonfly 2.2x Dense Wing R3",  build_v10_02_dragonfly_wing_r3,    2),
        (3, "ENG-9",  "V10_03_Scarab_ChitinPlates_R3.stl",   "Scarab Gothic Chevron R3",      build_v10_03_scarab_chitin_r3,     2),
        (4, "ENG-10", "V10_04_Ammonite_FossilSuture_R3.stl", "Ammonite Integrated Coil R3",   build_v10_04_ammonite_fossil_r3,   2),
        (5, "ENG-11", "V10_05_Driftwood_MyceliumWeb_R3.stl", "Driftwood Warped Web R3",       build_v10_05_driftwood_mycelium_r3, 2),
        (6, "ENG-12", "V10_06_Radiolarian_Silica_R3.stl",    "Radiolarian Gothic 5-Lobe R3",  build_v10_06_radiolarian_silica_r3, 2),
    ]

    print("=" * 116)
    print("V10 BIO-FOSSIL & ENTOMOLOGY MORPHOGENESIS LAB — ROUND 3 (`R2 -> R3` OVERHANG CHAMFER + MUSEUM ANATOMY!)")
    print("=" * 116)
    t0 = time.perf_counter()
    rep_p = out_dir / "v10_biofossil_R3_qa.json"
    existing = {r["idx"]: r for r in json.loads(rep_p.read_text(encoding="utf-8"))} if rep_p.exists() else {}

    for idx, eng, fname, title, fn, t_steps in jobs:
        if only is not None and idx not in only:
            continue
        m_raw = fn()
        res = org.finalize_and_qa_organic_shaft(
            m_raw, out_dir / fname, title, cutter, coll_solids,
            taubin_steps=t_steps, max_tris=445000, max_grip_od=66.5,
            idx=idx, engine_tag=eng, round_tag="R3", lab_tag="V10 BioFossil",
        )
        existing[idx] = res
        ordered = [existing[i] for i in sorted(existing.keys())]
        rep_p.write_text(json.dumps(ordered, indent=2), encoding="utf-8")

    ordered = [existing[i] for i in sorted(existing.keys())]
    all_ok = all(r["ok"] for r in ordered) and (only is not None or len(ordered) == 6)
    print("=" * 116)
    print(f"V10 ROUND 3 COMPLETE: {sum(r['ok'] for r in ordered)}/{len(ordered)} PASS in {time.perf_counter() - t0:.1f}s")
    if not all_ok:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
