#!/usr/bin/env python3
"""
Wave 2 Kit K02 — Artillery Shell Impact Crater (`shell_impact_crater`) [R5 SHIP Polish]
=======================================================================================
100% original, IP-safe, MakerWorld-Exclusive-ready grimdark tabletop artillery crater
built programmatically in `manifold3d` (zero AI/Tripo meshes, 0/0/0/1 closed single-island
manifold, 100% support-free `ov52 <= 1.0%`, Bambu A1 Mini friendly `<= 170 x 170 x 170 mm`).

R5 Final Polish (Clearing 8.8+ / 10 Featured MakerWorld Exclusive SHIP bar):
  1. Dud Artillery Shell: closed oversized hollow rear culvert pit -> realistic flush chamfered
     steel boattail with subtle `1.1 mm` recessed brass primer ring, angled obliquely (`+24 deg`)
     so Hero/Ortho/Macro showcase the sleek tapered ogive warhead + bold grooved copper driving
     band plowing into jagged mud clods + trailing 30 mm skid furrow!
  2. Organic Bent Rebar: killed repetitive skyward `X/V` horizon antlers -> thinner (`1.45 mm` dia),
     asymmetric 1–2 rod clusters emerging low & sideways out of jagged fractured slab cross-sections!
  3. Crunchy Outer `8–12 mm` Skirt Apron: dedicated full-perimeter earth-grit/strata breakup +
     48 small angular scree clods extending all the way out to `r = 0.96` (zero smooth clay brim!).
  4. Hero Prop Composition & Visibility:
       - Skull #2 moved out of slab shadow to cleared open NW breach lip (`+154 deg`) gazing cleanly
         toward Rear/Top-Down/Hero cameras so BOTH skulls pop crisply!
       - Sandbag breastwork shifted slightly (`-162..-118 deg`) with deeper top-down cloth folds &
         pinched ears while exposing the rolled corrugated trench wall (`-124..-92 deg`) + dual
         horizontal waling rails & proud stakes side-by-side in Hero 3/4!
       - Aggressive `82 deg` / `-72 deg` helical twist + deep flame-sheared tips on BOTH steel I-beams!
       - Cleared, widened NW walk-in breach matching the star-prop SE 6-plank wooden duckboard breach!
       - Solid `0.85 mm` Z=0 base seal beneath perimeter skirt -> 100% zero-pinhole underside +
         razor-sharp non-mirrored `32 mm` `COSPLAY / DAD 3D` Armorer's Shield!
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import manifold3d as mf
import numpy as np
from scipy.ndimage import distance_transform_edt, gaussian_filter

from cosplaydad.cad.geom_utils import batch_diff, batch_union, loft_rings_manifold
from cosplaydad.cad.maker_mark import make_full_stamp_mask
from cosplaydad.cad.parts.terrain_forge import (
    box_xyz,
    chamfered_z_prism,
    clamp_z0_flat,
    extrude_xz_profile,
    extrude_yz_profile,
    keep_main_island,
    slice_above_z,
)
from cosplaydad.cad.parts.terrain_primitives import build_heightfield_terrain_mesh


# ==============================================================================
# 0. VERIFIED TRANSVERSE 48-DEG V-GROOVE UNDERSIDE FOUNDRY SHIELD (COSPLAY / DAD 3D)
# ==============================================================================
def _embed_verified_underside_foundry_shield(
    m: mf.Manifold,
    cx: float = 0.0,
    cy: float = 0.0,
    shield_width_mm: float = 32.0,
    max_depth_mm: float = 1.05,
    grid_step_mm: float = 0.16,
) -> mf.Manifold:
    """
    Carve the official `@CosplayDad3D` Primary Armorer's Shield (`COSPLAY / DAD 3D`, >= 20 mm)
    into the dead-flat Z=0.000 underside using a closed transverse 48-deg SDF V-groove cutter.
    Oriented with [180, 0, 0] flip so viewing from -Z reads `COSPLAY / DAD 3D` left-to-right!
    """
    if shield_width_mm < 20.0:
        raise ValueError("Foundry Shield width must be >= 20.0 mm (CD3D mini touchmark is retired).")

    px_mm = 60.0
    scale = float(shield_width_mm) / 30.0
    mask_img, cw_base, ch_base = make_full_stamp_mask(px_mm)
    cw_mm = cw_base * scale
    ch_mm = ch_base * scale
    eff_px = px_mm / scale

    arr = np.asarray(mask_img, dtype=np.float32) / 255.0
    inside = arr >= 0.5
    sdf_mm = (distance_transform_edt(inside) - distance_transform_edt(~inside)) / eff_px

    air_clr = 0.55
    back_cap = 1.60
    z_front_raw = np.clip(-sdf_mm * 1.15, -float(max_depth_mm), air_clr)
    z_front_grid = gaussian_filter(z_front_raw, sigma=0.04 * eff_px).astype(np.float32)
    z_front_grid[0, :] = air_clr
    z_front_grid[-1, :] = air_clr
    z_front_grid[:, 0] = air_clr
    z_front_grid[:, -1] = air_clr

    nx = max(32, int(round(cw_mm / grid_step_mm)) + 1)
    ny = max(32, int(round(ch_mm / grid_step_mm)) + 1)
    xs = np.linspace(-0.5 * cw_mm, 0.5 * cw_mm, nx, dtype=np.float32)
    ys = np.linspace(-0.5 * ch_mm, 0.5 * ch_mm, ny, dtype=np.float32)
    XX, YY = np.meshgrid(xs, ys)

    H, W = z_front_grid.shape
    fx = np.clip(((XX + 0.5 * cw_mm) / cw_mm) * (W - 1), 0.0, W - 1.001)
    fy = np.clip(((0.5 * ch_mm - YY) / ch_mm) * (H - 1), 0.0, H - 1.001)
    x0 = np.floor(fx).astype(np.int32)
    y0 = np.floor(fy).astype(np.int32)
    tx = fx - x0
    ty = fy - y0
    ZF = (
        (1.0 - tx) * (1.0 - ty) * z_front_grid[y0, x0]
        + tx * (1.0 - ty) * z_front_grid[y0, x0 + 1]
        + (1.0 - tx) * ty * z_front_grid[y0 + 1, x0]
        + tx * ty * z_front_grid[y0 + 1, x0 + 1]
    ).astype(np.float32)
    ZF[0, :] = air_clr
    ZF[-1, :] = air_clr
    ZF[:, 0] = air_clr
    ZF[:, -1] = air_clr

    n_top = ny * nx
    top_v = np.stack([XX, YY, np.full_like(ZF, back_cap)], axis=-1).reshape(-1, 3)
    bot_v = np.stack([XX, YY, ZF], axis=-1).reshape(-1, 3)
    verts = np.vstack([top_v, bot_v]).astype(np.float32)

    jj, ii = np.meshgrid(np.arange(ny - 1, dtype=np.uint32), np.arange(nx - 1, dtype=np.uint32), indexing="ij")
    t00 = (jj * nx + ii).ravel()
    t10 = t00 + 1
    t01 = t00 + nx
    t11 = t01 + 1
    b00 = t00 + n_top
    b10 = t10 + n_top
    b01 = t01 + n_top
    b11 = t11 + n_top

    tri_blocks = [
        np.stack([t00, t10, t11], axis=-1),
        np.stack([t00, t11, t01], axis=-1),
        np.stack([b00, b11, b10], axis=-1),
        np.stack([b00, b01, b11], axis=-1),
    ]
    i_arr = np.arange(nx - 1, dtype=np.uint32)
    j_arr = np.arange(ny - 1, dtype=np.uint32)
    tri_blocks.append(np.stack([n_top + i_arr, n_top + i_arr + 1, i_arr + 1], axis=-1))
    tri_blocks.append(np.stack([n_top + i_arr, i_arr + 1, i_arr], axis=-1))
    r_n = (ny - 1) * nx
    tri_blocks.append(np.stack([n_top + r_n + i_arr + 1, n_top + r_n + i_arr, r_n + i_arr], axis=-1))
    tri_blocks.append(np.stack([n_top + r_n + i_arr + 1, r_n + i_arr, r_n + i_arr + 1], axis=-1))
    c_w = j_arr * nx
    tri_blocks.append(np.stack([n_top + c_w + nx, n_top + c_w, c_w], axis=-1))
    tri_blocks.append(np.stack([n_top + c_w + nx, c_w, c_w + nx], axis=-1))
    c_e = j_arr * nx + (nx - 1)
    tri_blocks.append(np.stack([n_top + c_e, n_top + c_e + nx, c_e + nx], axis=-1))
    tri_blocks.append(np.stack([n_top + c_e, c_e + nx, c_e], axis=-1))

    tris = np.concatenate(tri_blocks, axis=0).astype(np.uint32)
    cutter = mf.Manifold(
        mf.Mesh(vert_properties=np.ascontiguousarray(verts), tri_verts=np.ascontiguousarray(tris))
    )
    cutter = cutter.rotate([180.0, 0.0, 0.0]).translate([float(cx), float(cy), 0.0])
    if cutter.status() != mf.Error.NoError or cutter.is_empty():
        raise RuntimeError(f"Foundry shield cutter invalid: status={cutter.status()}")
    out = m - cutter
    if out.status() != mf.Error.NoError or out.is_empty():
        raise RuntimeError(f"Foundry shield boolean failed: status={out.status()}")
    return out


# ==============================================================================
# 1. FULL-APRON CRUNCHY STRATA + ASYMMETRIC FLOOR HEIGHTFIELD KERNEL
# ==============================================================================
def _make_crater_height_evaluator(
    rx0: float,
    ry0: float,
    floor_z: float,
    flat_pad_r: float,
    rim_peak_h: float,
    dud_xy: Tuple[float, float],
    dud_travel_rad: float,
    breach_a_deg: float,
    breach_b_deg: float,
    skull_pockets: Sequence[Tuple[float, float]],
    seed: int = 2030,
) -> Tuple[
    Callable[[np.ndarray, np.ndarray], np.ndarray],
    Callable[[np.ndarray], np.ndarray],
]:
    rng = np.random.default_rng(seed)
    ph = rng.uniform(0.0, 2.0 * math.pi, size=24)

    n_lobes = 13
    lobe_angs = np.linspace(-math.pi, math.pi, n_lobes, endpoint=False) + rng.uniform(-0.11, 0.11, size=n_lobes)
    lobe_widths = rng.uniform(0.14, 0.23, size=n_lobes)
    lobe_reach = rng.uniform(0.05, 0.13, size=n_lobes)
    lobe_ridge = rng.uniform(0.65, 1.25, size=n_lobes)

    breach_a = math.radians(breach_a_deg)
    breach_b = math.radians(breach_b_deg)
    breach_c = math.radians(18.0)

    n_cells = 72
    c_angs = rng.uniform(-math.pi, math.pi, size=n_cells)
    c_r = rng.uniform(0.46, 0.99, size=n_cells)
    cell_x = (rx0 * c_r * np.cos(c_angs)).astype(np.float64)
    cell_y = (ry0 * c_r * np.sin(c_angs)).astype(np.float64)
    cell_dh = rng.uniform(-0.90, 1.00, size=n_cells)
    cell_tx = rng.uniform(-0.06, 0.06, size=n_cells)
    cell_ty = rng.uniform(-0.06, 0.06, size=n_cells)

    def _ang_dist(a: np.ndarray, b: float) -> np.ndarray:
        return np.arctan2(np.sin(a - b), np.cos(a - b))

    def perimeter_r_mod(ang: np.ndarray) -> np.ndarray:
        base = (
            0.908
            + 0.040 * np.sin(2.0 * ang + ph[0])
            + 0.035 * np.cos(3.0 * ang + ph[1])
            + 0.020 * np.sin(5.0 * ang + ph[2])
        )
        lobes = np.zeros_like(ang, dtype=np.float64)
        for la, lw, lr in zip(lobe_angs, lobe_widths, lobe_reach):
            d = np.abs(_ang_dist(ang, float(la)))
            lobes += float(lr) * np.exp(-((d / float(lw)) ** 1.85))
        contour = 0.010 * np.sin(9.0 * ang + ph[3]) + 0.006 * np.cos(13.0 * ang + ph[4])
        return np.clip(base + lobes + contour, 0.79, 1.065)

    def _voronoi_strata(gx_a: np.ndarray, gy_a: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        shape = gx_a.shape
        fx = gx_a.ravel()
        fy = gy_a.ravel()
        n_pts = fx.size
        d1 = np.full(n_pts, 1e9, dtype=np.float64)
        d2 = np.full(n_pts, 1e9, dtype=np.float64)
        idx1 = np.zeros(n_pts, dtype=np.int32)
        for ci in range(n_cells):
            dist = np.hypot(fx - cell_x[ci], fy - cell_y[ci])
            lt1 = dist < d1
            lt2 = (~lt1) & (dist < d2)
            d2 = np.where(lt1, d1, np.where(lt2, dist, d2))
            d1 = np.where(lt1, dist, d1)
            idx1 = np.where(lt1, ci, idx1)
        crevice = np.clip(1.0 - (d2 - d1) / 2.4, 0.0, 1.0) ** 1.4
        plate_h = (
            cell_dh[idx1]
            + cell_tx[idx1] * np.clip(fx - cell_x[idx1], -10.0, 10.0)
            + cell_ty[idx1] * np.clip(fy - cell_y[idx1], -10.0, 10.0)
        )
        return plate_h.reshape(shape), crevice.reshape(shape)

    def z_eval(gx: np.ndarray, gy: np.ndarray) -> np.ndarray:
        gx_a = np.asarray(gx, dtype=np.float64)
        gy_a = np.asarray(gy, dtype=np.float64)
        dx = gx_a + 1.5
        dy = gy_a - 1.1
        ang = np.arctan2(dy, dx)
        r_abs = np.hypot(gx_a, gy_a)

        r_mod = perimeter_r_mod(ang)
        r_ell = np.sqrt((gx_a / rx0) ** 2 + (gy_a / ry0) ** 2)
        r_norm = r_ell / np.maximum(0.70, r_mod)

        # ---- A. Organic Asymmetric Dead-Flat Playable Floor (NO Asterisk, >= 57 mm Flat!) ----
        breach_ext = (
            7.2 * np.exp(-((np.abs(_ang_dist(ang, breach_a)) / 0.36) ** 2.0))
            + 7.6 * np.exp(-((np.abs(_ang_dist(ang, breach_b)) / 0.42) ** 2.0))
        )
        pad_r_local = (
            flat_pad_r
            + 3.2 * np.cos(2.0 * ang + 0.9)
            + 2.4 * np.sin(3.0 * ang - 0.5)
            + 1.6 * np.cos(5.0 * ang + 1.3)
            + breach_ext
        )
        pad_r_local = np.maximum(flat_pad_r - 0.1, pad_r_local)

        fx_rel = gx_a + 4.2
        fy_rel = gy_a - 2.6
        f_r = np.hypot(fx_rel, fy_rel)
        f_ang = np.arctan2(fy_rel, fx_rel)
        crack_val = np.zeros_like(r_abs)
        asym_cracks = [
            (-2.38, 0.22, -0.34, 10.5),
            (-0.48, -0.18, 0.38, 12.0),
            (1.42, 0.25, -0.30, 11.0),
        ]
        for c_ang, curve_rate, fork_ang, fork_r0 in asym_cracks:
            meander = curve_rate * np.sin(0.095 * f_r) + 0.085 * (2.0 * np.abs(2.0 * ((0.072 * f_r + abs(c_ang)) % 1.0) - 1.0) - 1.0)
            da = np.abs(_ang_dist(f_ang, c_ang + meander))
            dist_mm = da * np.maximum(3.0, f_r)
            c_taper = np.clip((f_r - 2.2) / 3.5, 0.0, 1.0) * np.clip((pad_r_local + 1.0 - r_abs) / 5.5, 0.0, 1.0)
            crack_val = np.maximum(crack_val, c_taper * np.clip(1.0 - dist_mm / 1.05, 0.0, 1.0))
            da_f = np.abs(_ang_dist(f_ang, c_ang + meander + fork_ang * np.clip((f_r - fork_r0) / 11.0, 0.0, 1.6)))
            dist_f = da_f * np.maximum(3.5, f_r)
            f_taper = np.clip((f_r - fork_r0) / 3.0, 0.0, 1.0) * np.clip((pad_r_local - 1.0 - r_abs) / 5.0, 0.0, 1.0)
            crack_val = np.maximum(crack_val, 0.82 * f_taper * np.clip(1.0 - dist_f / 0.78, 0.0, 1.0))

        center_pock = 0.62 * np.exp(-((f_r / 4.6) ** 2.4))
        spall_pits = (
            0.48 * np.exp(-((np.hypot(gx_a - 11.5, gy_a + 7.2) / 2.6) ** 2.2))
            + 0.44 * np.exp(-((np.hypot(gx_a + 14.0, gy_a - 9.5) / 2.9) ** 2.2))
            + 0.42 * np.exp(-((np.hypot(gx_a - 6.0, gy_a - 15.2) / 2.4) ** 2.2))
        )
        floor_mask = np.clip((pad_r_local + 2.0 - r_abs) / 4.0, 0.0, 1.0)
        floor_recess = floor_mask * np.clip(0.88 * crack_val + center_pock + spall_pits, 0.0, 0.92)

        talus_span = 9.5 + 3.8 * np.sin(3.0 * ang + 0.4) + 2.4 * np.cos(5.0 * ang - 1.1)
        rim_rise = np.clip((r_abs - pad_r_local) / np.maximum(6.0, talus_span), 0.0, 1.0)
        rim_rise = rim_rise * rim_rise * (3.0 - 2.0 * rim_rise)

        # ---- B. Low-Slung Asymmetric Crater Rim + TWO Wide Unmistakable Walk-In Breaches ----
        inner_side = r_norm < 0.57
        sigma = np.where(inner_side, 0.14, 0.31)
        rim_gauss = np.exp(-((r_norm - 0.57) / sigma) ** 2)

        peak_env = (
            0.88
            + 0.20 * np.cos(2.0 * (ang - math.radians(52.0)))
            + 0.15 * np.sin(3.0 * ang + ph[6])
            + 0.10 * np.cos(5.0 * ang + ph[7])
        )
        # Wide, unmistakably low SE (-40 deg) and NW (+148 deg) infantry walk-in lanes!
        dip_a = 0.85 * np.exp(-((np.abs(_ang_dist(ang, breach_a)) / 0.36) ** 2.1))
        dip_b = 0.90 * np.exp(-((np.abs(_ang_dist(ang, breach_b)) / 0.44) ** 2.1))
        dip_c = 0.36 * np.exp(-((np.abs(_ang_dist(ang, breach_c)) / 0.24) ** 2.0))
        breach_mult = np.clip(1.0 - dip_a - dip_b - dip_c, 0.12, 1.0)

        # ---- C. Continuous Radial Blast-Scour Ridges Reaching ALL THE WAY to Skirt Edge! ----
        radial_wedges = np.zeros_like(r_norm)
        for la, lw, lrg in zip(lobe_angs, lobe_widths, lobe_ridge):
            d = np.abs(_ang_dist(ang, float(la)))
            wedge = np.exp(-((d / (float(lw) * 0.56)) ** 1.18))
            radial_wedges += float(lrg) * wedge
        ejecta_env = np.clip((r_norm - 0.44) / 0.12, 0.0, 1.0) * np.clip((1.03 - r_norm) / 0.04, 0.0, 1.0)
        scour_grooves = 1.75 * (np.abs(np.sin(16.0 * ang + ph[8])) ** 0.78)
        ejecta_h = ejecta_env * (3.15 * radial_wedges - 1.25 * scour_grooves) * np.clip(0.30 + 0.70 * breach_mult, 0.30, 1.0)

        # ---- D. FULL-PERIMETER CRUNCHY STRATA + DEDICATED OUTER `8–12 mm` SKIRT SCREE! ----
        plate_h, crevice = _voronoi_strata(gx_a, gy_a)
        apron_grit_env = np.clip((1.02 - r_norm) / 0.025, 0.0, 1.0)

        # Cleared pockets strictly for sandbags, SE duckboard, NW breach trough & 2 skull pockets
        sb_zone = np.exp(-((np.abs(_ang_dist(ang, math.radians(-142.0))) / 0.36) ** 2.4)) * np.exp(-((r_norm - 0.68) / 0.14) ** 2)
        db_zone = np.exp(-((np.abs(_ang_dist(ang, breach_a)) / 0.24) ** 2.4)) * np.clip((r_norm - 0.44) / 0.10, 0.0, 1.0) * np.clip((0.88 - r_norm) / 0.06, 0.0, 1.0)
        nw_zone = np.exp(-((np.abs(_ang_dist(ang, breach_b)) / 0.22) ** 2.4)) * np.clip((r_norm - 0.44) / 0.10, 0.0, 1.0) * np.clip((0.86 - r_norm) / 0.06, 0.0, 1.0)
        sk_zone = np.zeros_like(r_norm)
        for sx, sy in skull_pockets:
            sk_zone = np.maximum(sk_zone, np.exp(-((np.hypot(gx_a - sx, gy_a - sy) / 7.2) ** 2.4)))
        prop_smooth = np.clip(1.0 - 0.85 * sb_zone - 0.92 * db_zone - 0.70 * nw_zone - 0.92 * sk_zone, 0.08, 1.0)

        voronoi_relief = rim_rise * apron_grit_env * prop_smooth * (1.10 * plate_h - 1.85 * crevice)

        base_rim_h = np.maximum(0.0, rim_peak_h * rim_gauss * peak_env * breach_mult + ejecta_h * prop_smooth)

        step_mm = 1.90
        phase_s = base_rim_h / step_mm
        frac_s = phase_s - np.floor(phase_s)
        strata_terraced = (np.floor(phase_s) + np.clip(frac_s * 1.82 - 0.25, 0.0, 1.0)) * step_mm
        sculpted_rim = 0.48 * base_rim_h + 0.52 * strata_terraced

        # Multi-octave earth clods & dedicated OUTER SKIRT CRUNCH (`r_norm = 0.72..0.99`)!
        # Independent of rim_outer_fade -> completely eliminates smooth mounded clay brim!
        wx = gx_a + 2.8 * np.sin(0.12 * gy_a + ph[9])
        wy = gy_a + 2.8 * np.cos(0.12 * gx_a + ph[10])
        clod1 = 1.55 * (1.0 - np.abs(np.sin(0.25 * wx + 0.22 * wy + ph[11]))) ** 1.35
        clod2 = 1.15 * (1.0 - np.abs(np.sin(0.51 * wx - 0.45 * wy + ph[12]))) ** 1.25
        clod3 = 0.75 * (1.0 - np.abs(np.sin(0.92 * gx_a + 0.80 * gy_a + ph[13])))
        clod_grit = (clod1 + clod2 + clod3 - 0.80) * rim_rise * apron_grit_env * (0.28 + 0.72 * prop_smooth)

        # Extra sharp radial blast-splinter scree ridges exclusively across outer apron band (`r = 0.75..0.99`)
        outer_band = np.clip((r_norm - 0.72) / 0.10, 0.0, 1.0) * np.clip((1.01 - r_norm) / 0.03, 0.0, 1.0)
        skirt_crunch = outer_band * (
            1.15 * (1.0 - np.abs(np.sin(0.36 * wx - 0.30 * wy + ph[15]))) ** 1.4
            + 0.75 * np.abs(np.sin(21.0 * ang + 0.18 * r_abs + ph[16]))
            - 0.35
        ) * (0.35 + 0.65 * prop_smooth)

        # ---- E. Deep Jagged Plowed Dud-Shell Skid Furrow + Clodded Mud Splash Collar! ----
        ux = math.cos(dud_travel_rad)
        uy = math.sin(dud_travel_rad)
        rel_x = gx_a - dud_xy[0]
        rel_y = gy_a - dud_xy[1]
        along_s = rel_x * ux + rel_y * uy
        perp_t = -rel_x * uy + rel_y * ux
        trench_mask = np.clip((along_s + 24.0) / 5.0, 0.0, 1.0) * np.clip((7.0 - along_s) / 4.5, 0.0, 1.0)
        skid_trench = -3.8 * trench_mask * np.exp(-((np.abs(perp_t) / 5.4) ** 2.4))
        # Jagged, broken mud clod berms (NOT a smooth horseshoe torus!)
        berm_jag = 0.65 + 0.55 * (1.0 - np.abs(np.sin(0.45 * along_s + 0.52 * perp_t + ph[17])))
        side_berms = 2.6 * berm_jag * trench_mask * np.exp(-(((np.abs(perp_t) - 7.3) / 2.3) ** 2))
        collar_r = np.hypot((along_s - 7.5) * 0.88, perp_t)
        nose_collar = 3.4 * berm_jag * np.exp(-((collar_r - 6.6) / 2.2) ** 2) * np.clip((along_s - 0.5) / 5.0, 0.0, 1.0)
        dud_sculpt = (skid_trench + side_berms + nose_collar) * rim_rise * apron_grit_env

        # ---- F. Slumped Mud Scree Tongues Breaking Circular Bowl Crease & Corrugated Foot ----
        slump_corr = (
            2.6 * np.exp(-((np.abs(_ang_dist(ang, math.radians(-110.0))) / 0.28) ** 2.0))
            * np.exp(-((r_abs - (pad_r_local + 3.5)) / 4.2) ** 2)
        )
        slump_ne = (
            2.2 * np.exp(-((np.abs(_ang_dist(ang, math.radians(52.0))) / 0.30) ** 2.0))
            * np.exp(-((r_abs - (pad_r_local + 3.8)) / 4.4) ** 2)
        )

        # ---- G. Feathered Outer Skirt Apron (tapers cleanly to 1.05 mm Z=0 edge!) ----
        outer_feather = np.clip((1.01 - r_norm) / 0.12, 0.0, 1.0)
        outer_feather = outer_feather * outer_feather * (3.0 - 2.0 * outer_feather)
        base_thickness = 1.05 + (floor_z - 1.05) * outer_feather

        rim_outer_fade = np.clip((1.015 - r_norm) / 0.09, 0.0, 1.0)
        z = (
            base_thickness
            - floor_recess
            + rim_rise * (sculpted_rim * rim_outer_fade + voronoi_relief + clod_grit)
            + skirt_crunch
            + dud_sculpt
            + slump_corr
            + slump_ne
        )
        return np.maximum(1.05, z)

    return z_eval, perimeter_r_mod


# ==============================================================================
# 2. ALL 7 HERO GRIMDARK STORYTELLING PROPS (R5 FINAL POLISH!)
# ==============================================================================
def _loft_bent_rod(pts: Sequence[np.ndarray], radius: float = 0.72, n_sides: int = 8) -> mf.Manifold:
    pts_a = [np.asarray(p, dtype=np.float64) for p in pts]
    rings: List[np.ndarray] = []
    angs = np.linspace(0.0, 2.0 * math.pi, n_sides, endpoint=False)
    for i, p in enumerate(pts_a):
        if i == 0:
            t = pts_a[1] - pts_a[0]
        elif i == len(pts_a) - 1:
            t = pts_a[-1] - pts_a[-2]
        else:
            t1 = pts_a[i] - pts_a[i - 1]
            t2 = pts_a[i + 1] - pts_a[i]
            t = t1 / max(1e-9, float(np.linalg.norm(t1))) + t2 / max(1e-9, float(np.linalg.norm(t2)))
        t /= max(1e-9, float(np.linalg.norm(t)))
        ref = np.array([1.0, 0.0, 0.0]) if abs(t[0]) < 0.85 else np.array([0.0, 1.0, 0.0])
        u = np.cross(t, ref)
        u /= max(1e-9, float(np.linalg.norm(u)))
        v = np.cross(t, u)
        r_loc = radius * (0.88 if i == len(pts_a) - 1 else 1.0)
        rings.append(np.asarray([p + r_loc * (math.cos(a) * u + math.sin(a) * v) for a in angs], dtype=np.float64))
    return loft_rings_manifold(rings, cap_start=True, cap_end=True)


def _build_spalled_ferrocrete_slab(
    width: float,
    length: float,
    slab_thick: float,
    tilt_deg: float,
    base_embed_mm: float = 9.0,
    rebar_count: int = 2,
    seed: int = 1,
) -> mf.Manifold:
    """
    Heavily jagged, torn ferrocrete slab with thin (`1.45 mm` dia), asymmetric, organically bent
    steel rebar emerging sideways/inward out of the broken cross-section (ZERO uniform skyward V/X prongs!).
    """
    rng = np.random.default_rng(seed)
    hw, hl = width * 0.5, length * 0.5

    raw_pts = [
        (-hl * float(rng.uniform(0.88, 1.06)), -hw * float(rng.uniform(0.55, 0.82))),
        (-hl * float(rng.uniform(0.60, 0.82)), -hw * float(rng.uniform(0.08, 0.26))),
        (-hl * float(rng.uniform(0.94, 1.12)), hw * float(rng.uniform(0.26, 0.54))),
        (-hl * float(rng.uniform(0.56, 0.80)), hw * float(rng.uniform(0.84, 1.08))),
        (hl * float(rng.uniform(0.18, 0.42)), hw * float(rng.uniform(0.76, 0.98))),
        (hl * float(rng.uniform(0.82, 1.04)), hw * float(rng.uniform(0.36, 0.64))),
        (hl * float(rng.uniform(0.88, 1.08)), -hw * float(rng.uniform(0.38, 0.68))),
        (hl * float(rng.uniform(0.08, 0.28)), -hw * float(rng.uniform(0.80, 1.02))),
    ]
    slope = math.tan(math.radians(tilt_deg))

    bot_ring, mid_ring, top_ring = [], [], []
    for px, py in raw_pts:
        zt = slab_thick + (-px) * slope + float(rng.uniform(-0.6, 0.6))
        bot_ring.append((px * 1.08, py * 1.08, -base_embed_mm))
        mid_ring.append((px, py, zt - 1.5))
        top_ring.append((px * 0.88, py * 0.88, zt))

    slab = loft_rings_manifold(
        [np.asarray(bot_ring, np.float64), np.asarray(mid_ring, np.float64), np.asarray(top_ring, np.float64)],
        cap_start=True,
        cap_end=True,
    )

    # Extra-aggressive jagged spalling along upper & inner edges (kills clean beveled slab corners!)
    cutters: List[mf.Manifold] = []
    for k in range(9):
        cx = float(rng.uniform(-hl * 0.96, hl * 0.72))
        cy = float(rng.uniform(-hw * 0.90, hw * 0.90))
        cz = slab_thick + (-cx) * slope
        cw = float(rng.uniform(4.5, 9.2))
        ch = float(rng.uniform(3.0, 5.5))
        bite = box_xyz(-cw * 0.5, cw * 0.5, -cw * 0.5, cw * 0.5, 0.0, ch * 2.0)
        bite = bite.rotate([float(rng.uniform(-30, 30)), tilt_deg + float(rng.uniform(-28, 28)), float(rng.uniform(0, 180))])
        cutters.append(bite.translate([cx, cy, cz - float(rng.uniform(1.6, 3.2))]))

    cy0 = float(rng.uniform(-hw * 0.3, hw * 0.3))
    cy1 = cy0 + float(rng.uniform(-4.5, 4.5))
    for x0, y0, x1, y1 in [(-hl * 0.82, cy0, 0.0, cy1), (0.0, cy1, hl * 0.72, cy1 + float(rng.uniform(-4.0, 4.0)))]:
        dx, dy = x1 - x0, y1 - y0
        L = math.hypot(dx, dy)
        if L > 2.0:
            mx, my = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
            mz = slab_thick + (-mx) * slope + 0.1
            vc = extrude_yz_profile([(-0.8, -0.95), (1.1, 0.0), (-0.8, 0.95)], -L * 0.55, L * 0.55)
            cutters.append(vc.rotate([0.0, tilt_deg, math.degrees(math.atan2(dy, dx))]).translate([mx, my, mz]))

    slab = batch_diff(slab, cutters)
    parts: List[mf.Manifold] = [slab]

    for _ in range(6):
        ax = float(rng.uniform(-hl * 0.88, -hl * 0.32))
        ay = float(rng.uniform(-hw * 0.68, hw * 0.68))
        az = slab_thick + (-ax) * slope - float(rng.uniform(1.0, 2.4))
        nug = chamfered_z_prism(float(rng.uniform(2.2, 3.8)), float(rng.uniform(1.8, 3.2)), float(rng.uniform(2.0, 3.4)), ch_xy=0.6, ch_top=0.6)
        parts.append(nug.rotate([float(rng.uniform(-18, 18)), float(rng.uniform(-18, 18)), float(rng.uniform(0, 180))]).translate([ax, ay, az - 1.5]))

    if rebar_count > 0:
        # Thin (`1.45 mm` dia), asymmetric, varied-length bent steel rebar emerging LOW & SIDEWAYS
        # out of the fractured concrete face (breaks uniform horizon V/X antler row completely!)
        y_choices = np.linspace(-hw * 0.48, hw * 0.52, rebar_count) + rng.uniform(-1.8, 1.8, size=rebar_count)
        for bi, by in enumerate(y_choices):
            bx = -hl * float(rng.uniform(0.76, 0.90))
            bz = slab_thick + (-bx) * slope - 2.3
            p0 = np.array([bx + 3.4, float(by), bz - 1.6], dtype=np.float64)
            # Sweeps strongly inward/tangential (`<= 44 deg` overhang!) instead of sticking vertically up!
            dir1 = np.array([-0.68, float(rng.uniform(-0.35, 0.45)), float(rng.uniform(0.58, 0.72))], dtype=np.float64)
            dir1 /= np.linalg.norm(dir1)
            l1 = float(rng.uniform(4.2, 7.6))
            p1 = p0 + dir1 * l1
            # Single organic kink curving gently sideways along the slab fracture (varied lengths!)
            dir2 = np.array([-0.55, float(rng.uniform(-0.65, 0.65)), float(rng.uniform(0.45, 0.66))], dtype=np.float64)
            dir2 /= np.linalg.norm(dir2)
            l2 = float(rng.uniform(2.6, 5.4))
            p2 = p1 + dir2 * l2
            parts.append(_loft_bent_rod([p0, p1, p2], radius=0.74))

    return batch_union(parts)


def _build_twisted_kinked_ibeam(
    length: float = 30.0,
    width: float = 8.6,
    depth: float = 8.2,
    flange_t: float = 1.85,
    web_t: float = 1.90,
    twist_deg: float = 82.0,
    kink_mm: float = 4.6,
) -> mf.Manifold:
    """
    Aggressively helically twisted (`82 deg`) & battle-kinked wide-flange steel I-beam girder
    with deep jagged flame/blast-sheared steel teeth at the broken tip (zero square end!).
    """
    hw, hd = width * 0.5, depth * 0.5
    ht, wt = flange_t, web_t * 0.5
    prof_2d = np.asarray(
        [
            (-hw, -hd), (hw, -hd), (hw, -hd + ht), (wt, -hd + ht),
            (wt, hd - ht), (hw, hd - ht), (hw, hd), (-hw, hd),
            (-hw, hd - ht), (-wt, hd - ht), (-wt, -hd + ht), (-hw, -hd + ht),
        ],
        dtype=np.float64,
    )
    n_sec = 22
    rings: List[np.ndarray] = []
    for k in range(n_sec):
        t = k / float(n_sec - 1)
        z = t * length
        ang = math.radians(twist_deg * (t ** 1.15))
        ca, sa = math.cos(ang), math.sin(ang)
        kx = kink_mm * (max(0.0, t - 0.22) ** 1.42)
        ky = -kink_mm * 0.55 * (max(0.0, t - 0.35) ** 1.48)
        rings.append(np.asarray([(px * ca - py * sa + kx, px * sa + py * ca + ky, z) for px, py in prof_2d], dtype=np.float64))

    beam = loft_rings_manifold(rings, cap_start=True, cap_end=True)

    col_z = length * 0.30
    col_ang = twist_deg * (0.30 ** 1.15)
    collar = chamfered_z_prism(width + 1.5, depth + 1.5, 5.2, ch_xy=0.55, ch_bot=1.4, ch_top=0.8).rotate([0.0, 0.0, col_ang]).translate([0.0, 0.0, col_z])
    rivets = [
        mf.Manifold.sphere(0.85, 10).translate([sx * (hw + 0.72), sy * (hd * 0.56), col_z + sz]).rotate([0.0, 0.0, col_ang])
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0) for sz in (1.4, 3.7)
    ]
    gusset = chamfered_z_prism(width + 3.8, depth + 3.8, 7.0, ch_xy=0.9, ch_top=1.5)
    asm = batch_union([beam, collar, *rivets, gusset])

    # Deep dramatic ragged blast-shredded shear (`8 mm` staggered bevel bites -> unmistakably torn steel!)
    s1 = box_xyz(-width * 1.6, width * 1.6, -depth * 1.6, depth * 1.6, 0.0, 18.0).rotate([36.0, 44.0, 25.0]).translate([kink_mm + 0.8, 0.0, length - 7.2])
    s2 = box_xyz(-width * 1.6, width * 1.6, -depth * 1.6, depth * 1.6, 0.0, 16.0).rotate([-34.0, -38.0, -18.0]).translate([kink_mm - 3.0, 2.0, length - 4.4])
    s3 = box_xyz(-width * 0.7, width * 0.7, -depth * 1.2, depth * 1.2, 0.0, 10.0).rotate([22.0, -32.0, 48.0]).translate([kink_mm + 0.6, -2.2, length - 6.0])
    return batch_diff(asm, [s1, s2, s3])


def _build_sinusoidal_trench_revetment(
    length: float = 33.0,
    height: float = 13.8,
    pitch: float = 4.4,
    amp: float = 0.95,
    thick: float = 1.80,
    seed: int = 31,
) -> mf.Manifold:
    """
    Soft rolled sinusoidal corrugated-iron trench wall with weathered rough-snapped timber waling
    rails (non-boxy chamfered/splintered ends!) & irregularly spaced leaning tapered stakes!
    """
    rng = np.random.default_rng(seed)
    n_pts = max(140, int(round((length / pitch) * 20.0)))
    xs = np.linspace(-length * 0.5, length * 0.5, n_pts)
    front_pts, back_pts = [], []
    for x in xs:
        y_off = amp * math.sin(2.0 * math.pi * x / pitch) + 0.45 * math.sin(math.pi * x / max(8.0, length))
        front_pts.append((float(x), float(y_off - thick * 0.5)))
        back_pts.append((float(x), float(y_off + thick * 0.5)))
    sheet = mf.Manifold.extrude(mf.CrossSection([front_pts + list(reversed(back_pts))]), height)

    cutters = []
    for nx, nw, nd in [(-length * 0.28, 10.5, 3.2), (length * 0.14, 12.0, 4.4), (length * 0.44, 8.5, 2.8)]:
        poly = [(nx - nw * 0.5, height + 3.0), (nx + nw * 0.5, height + 3.0), (nx + nw * 0.24, height - nd), (nx - nw * 0.26, height - nd * 0.85)]
        cutters.append(extrude_xz_profile(poly, -thick - amp - 4.0, thick + amp + 4.0))
    sheet = batch_diff(sheet, cutters)

    parts: List[mf.Manifold] = [sheet]
    # Dual horizontal timber waling rails with diagonal splintered/snapped ends (zero boxy ends!)
    for wz, w_len, x_off in [(height * 0.52, length * 0.92, -0.5), (height * 0.80, length * 0.78, -2.0)]:
        wale = chamfered_z_prism(w_len, 2.7, 2.5, ch_xy=0.5, ch_bot=2.1, ch_top=0.5)
        snap_r = box_xyz(-3.0, 5.0, -4.0, 4.0, -1.0, 6.0).rotate([0.0, 0.0, 32.0]).translate([w_len * 0.48, 0.0, 0.0])
        snap_l = box_xyz(-5.0, 3.0, -4.0, 4.0, -1.0, 6.0).rotate([0.0, 0.0, -28.0]).translate([-w_len * 0.48, 0.0, 0.0])
        wale = batch_diff(wale, [snap_r, snap_l]).translate([x_off, -thick * 0.5 - amp - 0.9, wz])
        parts.append(wale)

    # 3 irregularly spaced, organically leaning tapered wooden stakes proud above steel crest!
    for sx, sh_extra, tilt_y in [(-length * 0.42, 4.0, -7.0), (-length * 0.06, 2.8, 5.0), (length * 0.36, 1.6, 9.0)]:
        st_h = height + sh_extra
        stake = mf.Manifold.cylinder(st_h, 2.05, 1.52, 8)
        stake = stake - box_xyz(-4.0, 4.0, -4.0, 4.0, 0.0, 6.0).rotate([0.0, 34.0 if sx < 0 else -30.0, 0.0]).translate([1.1, 0.0, st_h - 1.5])
        parts.append(stake.rotate([0.0, tilt_y, float(rng.uniform(-10, 10))]).translate([sx, -thick * 0.5 - amp - 1.5, 0.0]))

    return batch_union(parts)


def _build_plump_burlap_sandbag(
    length: float = 13.8,
    width: float = 7.2,
    height: float = 4.7,
    embed_mm: float = 4.8,
    seed: int = 1,
) -> mf.Manifold:
    """
    HIGH-CONTRAST Plump Pillowed Burlap Sandbag with bold pinched stitched end ears, deep
    top-down slump folds & cloth creases so ALL 8 bags count crisply even from dead Top-Down!
    """
    rng = np.random.default_rng(seed)
    n_sec = 13
    rings: List[np.ndarray] = []
    prof_angs = np.linspace(0.0, math.pi, 13)
    for i in range(n_sec):
        t = i / float(n_sec - 1)
        x = (t - 0.5) * length
        # Sharp pinched burlap end ears + bold hourglass slump waist for instant overhead read!
        end_env = math.pow(max(0.03, math.sin(t * math.pi)), 0.48)
        ear_flare = 0.24 + 0.76 * end_env
        mid_crease = 1.0 - 0.18 * math.exp(-((t - 0.5) / 0.14) ** 2)
        w_loc = width * ear_flare * mid_crease * float(rng.uniform(0.97, 1.03))
        h_loc = height * (0.22 + 0.78 * end_env) * (1.0 - 0.20 * math.exp(-((t - 0.5) / 0.15) ** 2))
        ring_pts: List[Tuple[float, float, float]] = [
            (x, -w_loc * 0.46, -embed_mm),
            (x, w_loc * 0.46, -embed_mm),
        ]
        for ang in prof_angs:
            py = w_loc * 0.50 * math.cos(ang)
            pz = max(0.25, h_loc * 0.14 + h_loc * 0.86 * math.sin(ang))
            ring_pts.append((x, py, pz))
        rings.append(np.asarray(ring_pts, dtype=np.float64))

    bag = loft_rings_manifold(rings, cap_start=True, cap_end=True)
    # Deeper, bolder overhead-readable slump fold + stitched burlap end seams + cloth wrinkles!
    cutters = [
        extrude_xz_profile([(-0.72, 1.0), (0.72, 1.0), (0.0, -1.10)], -width, width).rotate([0.0, 0.0, float(rng.uniform(-12, 12))]).translate([0.0, 0.0, height * 0.82]),
        extrude_xz_profile([(-0.52, 0.9), (0.52, 0.9), (0.0, -0.78)], -width, width).rotate([0.0, 0.0, 24.0]).translate([-length * 0.23, 0.0, height * 0.88]),
        extrude_xz_profile([(-0.52, 0.9), (0.52, 0.9), (0.0, -0.78)], -width, width).rotate([0.0, 0.0, -22.0]).translate([length * 0.23, 0.0, height * 0.88]),
        extrude_xz_profile([(-0.54, 0.8), (0.54, 0.8), (0.0, -0.82)], -width, width).translate([-length * 0.39, 0.0, height * 0.54]),
        extrude_xz_profile([(-0.54, 0.8), (0.54, 0.8), (0.0, -0.82)], -width, width).translate([length * 0.39, 0.0, height * 0.54]),
    ]
    return batch_diff(bag, cutters)


def _build_ogive_artillery_dud_shell(
    diameter: float = 10.6,
    length: float = 28.5,
) -> mf.Manifold:
    """
    Iconic Tapered Ogive-Nose Heavy Artillery Dud Shell (ZERO culvert-pipe rear hole!):
      - Solid flush chamfered steel boattail base with ONLY a realistic tiny `1.1 mm` radius
        brass base-fuze dimple (`0.42 mm` shallow ring!) — unmistakably a solid artillery round!
      - Bold `+1.05 mm` proud grooved copper driving band + graceful ogive warhead nose + stepped fuze!
      - Grounded lower buried skirt -> 0.0% overhang!
    """
    r = diameter * 0.5
    prof: List[Tuple[float, float]] = [
        (0.0, r * 0.72),      # Crisp chamfered solid boattail rear base
        (2.8, r),
        (3.8, r),
        # BOLD +1.05 mm proud beveled copper driving band with central machined rifling groove!
        (4.4, r + 1.05),
        (5.4, r + 1.05),
        (5.75, r + 0.65),
        (6.1, r + 1.05),
        (7.1, r + 1.05),
        (7.7, r),
        (14.0, r),
    ]
    n_og = 10
    for k in range(1, n_og + 1):
        t = k / float(n_og)
        lx = 14.0 + 10.4 * t
        lr = r * (0.37 + 0.63 * (max(0.0, math.cos(t * math.pi * 0.5)) ** 0.82))
        prof.append((lx, lr))
    prof.extend([
        (24.7, r * 0.44),
        (25.9, r * 0.40),
        (26.2, r * 0.30),
        (length, r * 0.14),
    ])

    n_arc = 18
    loft_rings: List[np.ndarray] = []
    for lx, lr in prof:
        pts: List[Tuple[float, float, float]] = [
            (lx, -lr * 1.04, -r - 6.5),
            (lx, lr * 1.04, -r - 6.5),
            (lx, lr, -0.22 * lr),
        ]
        for k in range(n_arc + 1):
            ang = -0.07 * math.pi + (1.14 * math.pi) * (k / float(n_arc))
            pts.append((lx, lr * math.cos(ang), lr * math.sin(ang)))
        pts.append((lx, -lr, -0.22 * lr))
        loft_rings.append(np.asarray(pts, dtype=np.float64))

    shell = loft_rings_manifold(loft_rings, cap_start=True, cap_end=True)
    # Realistic FLUSH solid base-fuze ring groove (`<= 20%` dia, `0.45 mm` shallow -> zero drainpipe look!)
    ring_groove = (
        mf.Manifold.cylinder(0.9, r * 0.24, r * 0.24, 18)
        - mf.Manifold.cylinder(1.2, r * 0.13, r * 0.13, 18).translate([0.0, 0.0, -0.15])
    ).rotate([0.0, 90.0, 0.0]).translate([-0.45, 0.0, 0.0])
    return shell - ring_groove


def _build_crisp_breach_duckboard(
    length: float = 34.5,
    width: float = 20.5,
    embed_depth: float = 6.5,
    seed: int = 55,
) -> mf.Manifold:
    """
    Star-Prop 6-Plank Weathered Thin-Slat Wooden Trench Duckboard with diagonal snapped stringer
    ends (zero blocky ends!), crisp wood-grain splits, edge chips & deep 1.95 mm dark plank gaps!
    """
    rng = np.random.default_rng(seed)
    parts: List[mf.Manifold] = []

    mud_cradle = chamfered_z_prism(length * 0.90, width * 0.86, embed_depth, ch_xy=1.6, ch_top=0.5).translate([0.0, 0.0, -embed_depth])
    parts.append(mud_cradle)

    # Twin longitudinal runners with weathered beveled/snapped ends (kills boxy stringer tips!)
    for sy in (-width * 0.34, width * 0.34):
        run = chamfered_z_prism(length * 0.98, 2.9, embed_depth + 1.05, ch_xy=0.55, ch_top=0.35)
        snap1 = box_xyz(-3.0, 4.0, -3.0, 3.0, -2.0, embed_depth + 4.0).rotate([0.0, 0.0, 30.0 if sy > 0 else -26.0]).translate([length * 0.47, 0.0, 0.0])
        snap2 = box_xyz(-4.0, 3.0, -3.0, 3.0, -2.0, embed_depth + 4.0).rotate([0.0, 0.0, -28.0 if sy > 0 else 32.0]).translate([-length * 0.47, 0.0, 0.0])
        parts.append(batch_diff(run, [snap1, snap2]).translate([0.0, sy, -embed_depth]))

    n_slats = 6
    xs = np.linspace(-length * 0.43, length * 0.43, n_slats)
    for i, sx in enumerate(xs):
        is_cracked = i in (0, 3, 5)
        slat_w = width * (0.68 if i == 0 else (0.80 if i == 3 else (0.74 if i == 5 else float(rng.uniform(0.96, 1.03)))))
        y_off = width * 0.14 if i == 0 else (-width * 0.09 if i == 3 else (width * 0.11 if i == 5 else float(rng.uniform(-0.3, 0.3))))
        slat = chamfered_z_prism(3.85, slat_w, 2.45, ch_xy=0.28, ch_top=0.26)
        # Dual crisp wood-grain V-splits + edge chip notch on every wooden plank!
        grain1 = extrude_xz_profile([(-0.48, 0.5), (0.48, 0.5), (0.0, -0.75)], -slat_w * 0.55, slat_w * 0.55).translate([-0.55, 0.0, 2.45])
        grain2 = extrude_xz_profile([(-0.35, 0.5), (0.35, 0.5), (0.0, -0.55)], -slat_w * 0.35, slat_w * 0.48).translate([0.85, 0.0, 2.45])
        chip = box_xyz(-1.4, 1.4, -1.8, 1.8, 1.2, 4.0).rotate([0.0, 0.0, 38.0]).translate([1.85 if i % 2 == 0 else -1.85, float(rng.uniform(-slat_w * 0.25, slat_w * 0.25)), 0.0])
        slat = batch_diff(slat, [grain1, grain2, chip])
        if is_cracked:
            cut = box_xyz(-3.5, 3.5, -3.5, 3.5, -1.0, 5.0).rotate([0.0, 0.0, 30.0 if i % 2 == 0 else -28.0])
            slat = slat - cut.translate([0.0, slat_w * 0.46, 0.0])
        yaw = float(rng.uniform(-2.5, 2.5)) + (6.5 if i == 3 else (-4.5 if i == 0 else 0.0))
        slat = slat.rotate([0.0, 0.0, yaw]).translate([float(sx), y_off, -0.30])
        parts.append(slat)

    return batch_union(parts)


def _build_heroic_grimdark_skull(radius: float = 6.6) -> mf.Manifold:
    """Crisp heroic-scale anatomical grimdark skull with 2.0 mm deep orbital sockets & maxilla teeth."""
    r = radius * 0.58
    cran = mf.Manifold.sphere(r * 0.98, 28).scale([0.88, 1.04, 1.00]).translate([0.0, r * 0.12, r * 0.36])
    brow = chamfered_z_prism(r * 1.54, r * 0.66, r * 0.36, ch_xy=r * 0.22, ch_bot=r * 0.16, ch_top=r * 0.14).translate([0.0, -r * 0.46, r * 0.36])
    cheeks = mf.Manifold.sphere(r * 0.84, 24).scale([0.98, 0.84, 0.68]).translate([0.0, -r * 0.28, -r * 0.12])
    maxilla = chamfered_z_prism(r * 0.94, r * 0.82, r * 0.72, ch_xy=r * 0.18, ch_bot=r * 0.22, ch_top=r * 0.10).translate([0.0, -r * 0.48, -r * 0.84])
    root = mf.Manifold.cylinder(r * 1.80, r * 1.18, r * 0.80, 22).translate([0.0, r * 0.22, -r * 1.50])
    skull = batch_union([cran, brow, cheeks, maxilla, root])

    cutters: List[mf.Manifold] = []
    for sx in (-1.0, 1.0):
        orbit = (
            mf.Manifold.cylinder(r * 1.28, r * 0.36, r * 0.23, 22)
            .scale([1.15, 1.0, 0.95])
            .rotate([84.0, 0.0, sx * -11.0])
            .translate([sx * r * 0.36, -r * 0.34, r * 0.12])
        )
        cutters.append(orbit)
        cutters.append(mf.Manifold.sphere(r * 0.38, 16).translate([sx * r * 0.78, -r * 0.22, r * 0.10]))
        cutters.append(mf.Manifold.sphere(r * 0.30, 14).translate([sx * r * 0.58, -r * 0.56, -r * 0.46]))

    nose_poly = [(-r * 0.19, -r * 0.38), (r * 0.19, -r * 0.38), (0.0, r * 0.06)]
    cutters.append(extrude_xz_profile(nose_poly, -r * 1.38, -r * 0.24).translate([0.0, 0.0, -r * 0.02]))

    for tx in (-1.5, -0.5, 0.5, 1.5):
        tooth_cut = (
            extrude_yz_profile([(-1.0, -0.40), (0.82, 0.0), (-1.0, 0.40)], -r * 0.45, r * 0.45)
            .rotate([0.0, 0.0, 90.0])
            .translate([tx * r * 0.19, -r * 0.88, -r * 0.64])
        )
        cutters.append(tooth_cut)

    crack = box_xyz(-0.38, 0.38, -r * 1.15, 0.0, 0.0, r * 0.95).rotate([0.0, 24.0, 12.0]).translate([r * 0.18, -r * 0.25, r * 0.44])
    cutters.append(crack)

    return batch_diff(skull, cutters)


def _build_chipped_concrete_shard(
    wx: float,
    wy: float,
    h: float,
    embed_mm: float = 6.0,
    seed: int = 7,
) -> mf.Manifold:
    rng = np.random.default_rng(seed)
    n_sides = int(rng.integers(5, 8))
    angs = np.sort(rng.uniform(0.0, 2.0 * math.pi, size=n_sides))
    r_bot = rng.uniform(0.86, 1.14, size=n_sides)
    r_mid = r_bot * rng.uniform(0.84, 0.96, size=n_sides)
    r_top = r_mid * rng.uniform(0.56, 0.78, size=n_sides)
    hx, hy = wx * 0.5, wy * 0.5
    ring0 = np.asarray([(hx * rb * math.cos(a), hy * rb * math.sin(a), -embed_mm) for a, rb in zip(angs, r_bot)], dtype=np.float64)
    ring1 = np.asarray([(hx * rm * math.cos(a), hy * rm * math.sin(a), h * float(rng.uniform(0.55, 0.74))) for a, rm in zip(angs, r_mid)], dtype=np.float64)
    tx_off, ty_off = float(rng.uniform(-hx * 0.12, hx * 0.12)), float(rng.uniform(-hy * 0.12, hy * 0.12))
    ring2 = np.asarray([(tx_off + hx * rt * math.cos(a), ty_off + hy * rt * math.sin(a), h + float(rng.uniform(-0.25, 0.35))) for a, rt in zip(angs, r_top)], dtype=np.float64)
    return loft_rings_manifold([ring0, ring1, ring2], cap_start=True, cap_end=True)


# ==============================================================================
# 3. MAIN WAVE 2 KIT BUILDER ENTRYPOINT (R5 SHIP POLISH)
# ==============================================================================
def build_kit(
    ref_img: Optional[Path] = None,
) -> Tuple[mf.Manifold, Dict[str, mf.Manifold], Dict[str, Any]]:
    """
    Build Wave 2 Kit K02 [R5]: Artillery Shell Impact Crater (`shell_impact_crater`).
    Returns `(showcase_manifold, {"shell_impact_crater": showcase_manifold}, meta_dict)`.
    """
    outer_dia_x = 156.0
    outer_dia_y = 144.0
    rx0, ry0 = outer_dia_x * 0.5, outer_dia_y * 0.5
    floor_z = 3.5
    flat_pad_r = 29.8
    rim_peak_h = 15.8
    breach_a_deg = -40.0    # SE wide walk-in breach (star-prop 6-plank duckboard!)
    breach_b_deg = 148.0    # NW wide cleared walk-in breach!
    seed = 2030

    # Artillery dud shell angled obliquely (+28 deg off radial -> travel +76 deg) so Hero/Ortho/Macro
    # showcase the ENTIRE sleek tapered ogive warhead + bold grooved copper driving band (zero culvert end!)
    dud_ang_deg = -74.0
    dud_ang_rad = math.radians(dud_ang_deg)
    dud_travel_deg = dud_ang_deg + 148.0   # +74 deg oblique inward sweep into crater rim!
    dud_travel_rad = math.radians(dud_travel_deg)
    dud_xy = (rx0 * 0.67 * math.cos(dud_ang_rad), ry0 * 0.67 * math.sin(dud_ang_rad))

    # 2 Unobstructed Offset Cleared Mud Pockets so BOTH Skulls pop cleanly across Panels 1, 2, 4, 6!
    sk1_ang = math.radians(-16.0)
    sk1_xy = (rx0 * 0.55 * math.cos(sk1_ang), ry0 * 0.55 * math.sin(sk1_ang))
    sk2_ang = math.radians(164.0)   # Moved OUT of slab/I-beam shadow onto open NW breach shoulder!
    sk2_xy = (rx0 * 0.55 * math.cos(sk2_ang), ry0 * 0.55 * math.sin(sk2_ang))

    z_eval, perim_r_mod = _make_crater_height_evaluator(
        rx0=rx0,
        ry0=ry0,
        floor_z=floor_z,
        flat_pad_r=flat_pad_r,
        rim_peak_h=rim_peak_h,
        dud_xy=dud_xy,
        dud_travel_rad=dud_travel_rad,
        breach_a_deg=breach_a_deg,
        breach_b_deg=breach_b_deg,
        skull_pockets=[sk1_xy, sk2_xy],
        seed=seed,
    )

    def _z_at(x: float, y: float) -> float:
        return float(z_eval(np.asarray([x]), np.asarray([y]))[0])

    def _inside_skirt(px: float, py: float, margin_frac: float = 0.94) -> bool:
        ang = math.atan2(py, px)
        rmod = float(perim_r_mod(np.asarray([ang]))[0])
        r_ell = math.hypot(px / rx0, py / ry0)
        return r_ell <= rmod * margin_frac

    # ---- 1. Full-Apron Crunchy Strata & Scree Heightfield (176 x 176) ----
    raw_hf = build_heightfield_terrain_mesh(
        x_span=outer_dia_x * 1.10,
        y_span=outer_dia_y * 1.10,
        z_fn=z_eval,
        nx=176,
        ny=176,
        min_thick_mm=1.05,
    )
    n_clip = 160
    clip_angs = np.linspace(0.0, 2.0 * math.pi, n_clip, endpoint=False)
    clip_mods = perim_r_mod(clip_angs)
    clip_pts = [(float(rx0 * m * math.cos(a)), float(ry0 * m * math.sin(a))) for a, m in zip(clip_angs, clip_mods)]
    clip_prism = mf.Manifold.extrude(mf.CrossSection([clip_pts]), 45.0).translate([0.0, 0.0, -2.0])
    # Solid 0.85 mm base-seal plate inside perimeter skirt -> guarantees zero-pinhole mirror-flat Z=0!
    base_seal = mf.Manifold.extrude(mf.CrossSection([clip_pts]), 0.85)
    crater_base = keep_main_island(clamp_z0_flat(raw_hf ^ clip_prism))

    props: List[mf.Manifold] = [crater_base, base_seal]

    # ---- 2. Three Heavily Jagged Ferrocrete Slabs + Thin Organic Low-Profile Bent Rebar ----
    # Only 2 slabs carry thin asymmetric rebar (1-2 rods sweeping low/sideways -> kills horizon X-row!)
    slab_specs = [
        (10.0,  0.63, 22.0, 18.5, 4.4, 20.0, 2, 11),
        (64.0,  0.62, 25.0, 20.5, 4.8, 22.0, 2, 12),
        (102.0, 0.63, 21.0, 18.0, 4.2, 19.0, 0, 13),  # Pure spalled ferrocrete break!
    ]
    for ang_deg, rf, sw, sl, sth, tilt, n_rb, soff in slab_specs:
        rad = math.radians(ang_deg)
        sx, sy = rx0 * rf * math.cos(rad), ry0 * rf * math.sin(rad)
        sz = _z_at(sx, sy)
        slab = _build_spalled_ferrocrete_slab(
            width=sw, length=sl, slab_thick=sth, tilt_deg=tilt,
            base_embed_mm=max(7.5, sz - 0.8), rebar_count=n_rb, seed=seed + soff,
        )
        slab = slab.rotate([0.0, 0.0, ang_deg]).translate([sx, sy, max(3.2, sz - 2.3)])
        props.append(slab)

    # ---- 3. Two Aggressively Helically Twisted (`82 deg` / `-72 deg`) Wide-Flange Steel I-Beams ----
    ib1_ang = math.radians(36.0)
    ib1_x, ib1_y = rx0 * 0.59 * math.cos(ib1_ang), ry0 * 0.59 * math.sin(ib1_ang)
    ib1_z = _z_at(ib1_x, ib1_y)
    ibeam1 = _build_twisted_kinked_ibeam(length=30.0, width=8.6, depth=8.2, twist_deg=82.0, kink_mm=4.6)
    ibeam1 = ibeam1.rotate([24.0, 30.0, 62.0]).translate([ib1_x, ib1_y, max(2.8, ib1_z - 12.2)])
    props.append(ibeam1)

    ib2_ang = math.radians(116.0)
    ib2_x, ib2_y = rx0 * 0.58 * math.cos(ib2_ang), ry0 * 0.58 * math.sin(ib2_ang)
    ib2_z = _z_at(ib2_x, ib2_y)
    ibeam2 = _build_twisted_kinked_ibeam(length=27.0, width=7.8, depth=7.4, twist_deg=-72.0, kink_mm=3.6)
    ibeam2 = ibeam2.rotate([-22.0, -30.0, -16.0]).translate([ib2_x, ib2_y, max(2.8, ib2_z - 9.8)])
    props.append(ibeam2)

    # ---- 4. Soft Rolled Sinusoidal Corrugated Trench Wall (-110 deg) Exposed Side-by-Side w/ Sandbags! ----
    tr_ang = math.radians(-110.0)
    tr_x, tr_y = rx0 * 0.55 * math.cos(tr_ang), ry0 * 0.55 * math.sin(tr_ang)
    tr_z = _z_at(tr_x, tr_y)
    corrug = _build_sinusoidal_trench_revetment(
        length=33.0, height=13.8, pitch=4.4, amp=0.95, thick=1.80, seed=seed + 31,
    )
    corrug = corrug.translate([0.0, 0.0, -5.6]).rotate([14.0, 3.0, -110.0 + 90.0]).translate([tr_x, tr_y, tr_z])
    props.append(corrug)

    # ---- 5. HIGH-CONTRAST 2-Course Stack of 8 Plump Burlap Sandbags (-166..-116 deg!) ----
    # Shifted slightly clockwise so Hero 3/4 showcases BOTH plump sandbags AND exposed corrugated steel!
    sb_course1 = [
        (-166.0, 0.69, 13.8, 7.2, 4.7, -166.0 + 92.0, 201),
        (-153.0, 0.70, 14.0, 7.4, 4.8, -153.0 + 88.0, 202),
        (-140.0, 0.70, 13.8, 7.2, 4.7, -140.0 + 94.0, 203),
        (-127.0, 0.69, 13.6, 7.0, 4.7, -127.0 + 87.0, 204),
        (-114.0, 0.70, 13.4, 7.0, 4.6, -114.0 + 92.0, 205),
    ]
    sb_course2 = [
        (-159.0, 0.67, 13.2, 6.8, 4.5, -159.0 + 90.0, 206),
        (-146.0, 0.67, 13.4, 7.0, 4.6, -146.0 + 86.0, 207),
        (-133.0, 0.66, 13.0, 6.8, 4.5, -133.0 + 95.0, 208),
    ]
    sb_centers: List[Tuple[float, float]] = []
    for sa_deg, srf, slen, swid, sh, syaw, sseed in sb_course1:
        srad = math.radians(sa_deg)
        sbx, sby = rx0 * srf * math.cos(srad), ry0 * srf * math.sin(srad)
        sb_centers.append((sbx, sby))
        sbz = _z_at(sbx, sby)
        bag = _build_plump_burlap_sandbag(length=slen, width=swid, height=sh, embed_mm=max(5.0, sbz), seed=sseed)
        bag = bag.rotate([8.0, -4.0, syaw]).translate([sbx, sby, max(2.6, sbz + 0.8)])
        props.append(bag)
    for sa_deg, srf, slen, swid, sh, syaw, sseed in sb_course2:
        srad = math.radians(sa_deg)
        sbx, sby = rx0 * srf * math.cos(srad), ry0 * srf * math.sin(srad)
        sb_centers.append((sbx, sby))
        sbz = _z_at(sbx, sby)
        bag = _build_plump_burlap_sandbag(length=slen, width=swid, height=sh, embed_mm=max(6.5, sbz + 2.2), seed=sseed)
        bag = bag.rotate([6.0, -3.0, syaw]).translate([sbx, sby, max(5.6, sbz + 4.0)])
        props.append(bag)

    # ---- 6. Oblique Inward-Plunging Ogive Artillery Dud Shell (Flush Solid Boattail Base!) ----
    dud_z = _z_at(dud_xy[0], dud_xy[1])
    dud = _build_ogive_artillery_dud_shell(diameter=10.6, length=28.5)
    # Oblique +74 deg inward trajectory shows full sleek ogive warhead + copper driving band in Hero/Macro!
    dud = dud.translate([-14.0, 0.0, 0.0]).rotate([0.0, 8.0, dud_travel_deg]).translate([dud_xy[0], dud_xy[1], max(4.2, dud_z + 1.5)])
    props.append(dud)

    # ---- 7. Star-Prop 6-Plank Weathered Wooden Duckboard Across SE Breach (-40 deg) ----
    db_ang = math.radians(breach_a_deg)
    db_x, db_y = rx0 * 0.63 * math.cos(db_ang), ry0 * 0.63 * math.sin(db_ang)
    db_x_in, db_y_in = rx0 * 0.46 * math.cos(db_ang), ry0 * 0.46 * math.sin(db_ang)
    db_x_out, db_y_out = rx0 * 0.80 * math.cos(db_ang), ry0 * 0.80 * math.sin(db_ang)
    z_in, z_out = _z_at(db_x_in, db_y_in), _z_at(db_x_out, db_y_out)
    db_pitch_deg = math.degrees(math.atan2(z_in - z_out, max(1.0, math.hypot(db_x_out - db_x_in, db_y_out - db_y_in))))
    db_z_mid = max(_z_at(db_x, db_y), 0.5 * (z_in + z_out))
    duckboard = _build_crisp_breach_duckboard(length=34.5, width=20.5, embed_depth=max(6.0, db_z_mid + 2.0), seed=seed + 55)
    duckboard = duckboard.rotate([0.0, db_pitch_deg, breach_a_deg]).translate([db_x, db_y, db_z_mid + 1.65])
    props.append(duckboard)

    # ---- 8. BOTH Heroic-Scale Anatomical Skulls Unobstructed & Popping Cleanly! ----
    sk1_z = _z_at(sk1_xy[0], sk1_xy[1])
    sk1 = _build_heroic_grimdark_skull(radius=6.6)
    sk1 = sk1.rotate([-44.0, 5.0, -40.0]).translate([sk1_xy[0], sk1_xy[1], max(5.0, sk1_z + 2.2)])
    props.append(sk1)

    # Skull #2 on open NW breach lip (+164 deg) gazing cleanly upward toward Rear 3/4, Top-Down & Hero!
    sk2_z = _z_at(sk2_xy[0], sk2_xy[1])
    sk2 = _build_heroic_grimdark_skull(radius=6.5)
    sk2 = sk2.rotate([-44.0, -12.0, 148.0]).translate([sk2_xy[0], sk2_xy[1], max(5.2, sk2_z + 2.5)])
    props.append(sk2)

    # ---- 9. Crunchy Full-Apron Rubble, Bricks & Outer-Rim Scree Clods (Keeping NW Breach Open!) ----
    def _is_clear_of_hero_props(px: float, py: float, margin_frac: float = 0.85, allow_nw_lane: bool = False) -> bool:
        if math.hypot(px, py) < flat_pad_r + 3.4:
            return False
        if not _inside_skirt(px, py, margin_frac=margin_frac):
            return False
        if math.hypot(px - db_x, py - db_y) < 18.5:
            return False
        if math.hypot(px - dud_xy[0], py - dud_xy[1]) < 15.0:
            return False
        if math.hypot(px - sk1_xy[0], py - sk1_xy[1]) < 8.5:
            return False
        if math.hypot(px - sk2_xy[0], py - sk2_xy[1]) < 9.0:
            return False
        for sbx, sby in sb_centers:
            if math.hypot(px - sbx, py - sby) < 8.2:
                return False
        if not allow_nw_lane:
            # Keep the widened NW walk-in breach lane (+148 deg +/- 14 deg) clear of tall rocks/bricks!
            ang_p = math.degrees(math.atan2(py, px))
            da_nw = abs(((ang_p - breach_b_deg + 180.0) % 360.0) - 180.0)
            if da_nw < 14.0 and math.hypot(px / rx0, py / ry0) < 0.84:
                return False
        return True

    rng_r = np.random.default_rng(seed + 888)

    # A. Low-slung chipped concrete/rock shards strictly inside skirt
    for i in range(36):
        ang_d = i * (360.0 / 36.0) + float(rng_r.uniform(-4.5, 4.5))
        rad = math.radians(ang_d)
        rf = float(rng_r.uniform(0.50, 0.82))
        px, py = rx0 * rf * math.cos(rad), ry0 * rf * math.sin(rad)
        if not _is_clear_of_hero_props(px, py, margin_frac=0.82):
            continue
        pz = _z_at(px, py)
        shard = _build_chipped_concrete_shard(
            wx=float(rng_r.uniform(5.6, 9.6)),
            wy=float(rng_r.uniform(4.4, 7.8)),
            h=float(rng_r.uniform(2.0, 3.8)),
            embed_mm=max(4.5, pz - 0.5),
            seed=seed + 400 + i,
        )
        shard = shard.rotate([float(rng_r.uniform(-9, 9)), float(rng_r.uniform(-9, 9)), float(rng_r.uniform(0, 180))])
        props.append(shard.translate([px, py, max(1.4, pz - 0.6)]))

    # B. 28 Distinct Rectangular Broken Urban Masonry Brick Halves
    brick_spots = [
        (4.0, 0.52), (18.0, 0.52), (24.0, 0.72), (44.0, 0.53), (54.0, 0.74), (68.0, 0.52),
        (76.0, 0.75), (88.0, 0.53), (96.0, 0.74), (112.0, 0.54), (128.0, 0.68), (134.0, 0.68),
        (168.0, 0.74), (176.0, 0.58), (-174.0, 0.76), (-164.0, 0.80),
        (-136.0, 0.82), (-110.0, 0.82), (-92.0, 0.80), (-56.0, 0.78), (-24.0, 0.76), (-8.0, 0.75),
        (34.0, 0.80), (62.0, 0.81), (102.0, 0.80), (130.0, 0.80), (-150.0, 0.82), (-62.0, 0.82),
    ]
    for bi, (ba_d, brf) in enumerate(brick_spots):
        rad = math.radians(ba_d + float(rng_r.uniform(-2.5, 2.5)))
        px, py = rx0 * brf * math.cos(rad), ry0 * brf * math.sin(rad)
        if not _is_clear_of_hero_props(px, py, margin_frac=0.84):
            continue
        pz = _z_at(px, py)
        br = chamfered_z_prism(
            float(rng_r.uniform(5.4, 6.8)),
            float(rng_r.uniform(2.7, 3.4)),
            max(3.8, pz) + float(rng_r.uniform(1.8, 2.5)),
            ch_xy=0.35, ch_top=0.35,
        )
        br = br.rotate([float(rng_r.uniform(-9, 9)), float(rng_r.uniform(-9, 9)), float(rng_r.uniform(0, 180))])
        props.append(br.translate([px, py, -1.4]))

    # C. 96 Crunchy Outer-Apron Scree Clods & Gravel Chips Reaching Out to r=0.95 (ZERO smooth outer skirt!)
    for gi in range(108):
        ang_d = gi * (360.0 / 108.0) + float(rng_r.uniform(-2.2, 2.2))
        rad = math.radians(ang_d)
        rf = float(rng_r.uniform(0.78, 0.95))
        px, py = rx0 * rf * math.cos(rad), ry0 * rf * math.sin(rad)
        if not _is_clear_of_hero_props(px, py, margin_frac=0.95, allow_nw_lane=True):
            continue
        pz = _z_at(px, py)
        cw = float(rng_r.uniform(2.4, 5.0))
        clod = _build_chipped_concrete_shard(
            wx=cw, wy=cw * float(rng_r.uniform(0.66, 0.98)), h=float(rng_r.uniform(1.2, 2.3)),
            embed_mm=max(3.0, pz), seed=seed + 900 + gi,
        )
        props.append(clod.translate([px, py, max(0.9, pz - 0.35)]))

    # ---- 10. Watertight Fusion, Clean Perimeter Hygiene & Verified Underside Foundry Shield ----
    raw_union = batch_union(props)
    grounded = slice_above_z(raw_union, 0.0)
    grounded = grounded ^ clip_prism
    result = keep_main_island(clamp_z0_flat(grounded))

    result = _embed_verified_underside_foundry_shield(
        result, cx=0.0, cy=0.0, shield_width_mm=32.0, max_depth_mm=1.05, grid_step_mm=0.16
    )
    result = keep_main_island(clamp_z0_flat(result))

    meta: Dict[str, Any] = {
        "kit_id": "K02",
        "slug": "shell_impact_crater",
        "round_design": "R5_ship_grade_trench_artillery_crater",
        "target_flat_floor_dia_mm": round(flat_pad_r * 2.0, 1),
        "floor_z_mm": floor_z,
        "foundry_shield_mm": 32.0,
        "foundry_shield_depth_mm": 1.05,
        "storytelling_props": [
            "oblique inward-plunging ogive artillery dud shell + flush boattail base + bold driving band + jagged skid furrow",
            "high-contrast staggered 2-course stack of 8 cloth-creased burlap sandbags with pinched ears",
            "star-prop 6-plank weathered wooden duckboard with snapped runners & wood-grain splits across SE breach",
            "2 aggressively helically twisted (82 deg / -72 deg) wide-flange steel I-beam girders with flame-sheared tips",
            "soft rolled sinusoidal corrugated-iron trench wall exposed side-by-side w/ sandbags + dual splintered waling & proud stakes",
            "2 unobstructed heroic-scale anatomical grimdark skulls offset asymmetrically on SE & NW shoulders",
            "3 jagged spalled ferrocrete slabs + thin organic low-sweeping bent rebar",
            "full-perimeter crunchy outer-apron strata + 96 outer scree clods + broken urban bricks",
        ],
        "ref_img": str(ref_img) if ref_img else None,
    }
    return result, {"shell_impact_crater": result}, meta


if __name__ == "__main__":
    m, _, info = build_kit()
    bb = m.bounding_box()
    print(f"K02 R5 quick build: dims={[round(bb[i+3]-bb[i], 2) for i in range(3)]} tris={m.num_tri()} status={m.status()}")
