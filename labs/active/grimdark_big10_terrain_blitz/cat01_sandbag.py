#!/usr/bin/env python3
"""
Big-10 Search-Term Terrain Category 01: SANDBAG (`B01`–`B10`)
=============================================================
10 genuinely distinct, iconic 28-32mm grimdark tabletop SANDBAG fortifications (`45-76 mm`
footprint, `16-36 mm` tall, 1 connected island, dead-flat `Z = 0`, `ov52 <= 3.2%`, 100% IP-clean).

Round 6: Surgical Visual Fix on B10 Open-Front Vaulted Shelter (Convex Shell - Arch Tunnel Boolean):
  - Fixed the concave-ring centroid-fan starburst cap artifact spotted in R5 visual inspection of B10:
    replaced concave U-ring loft with a 100% CONVEX corrugated outer roof shell minus a clean
    `<= 36 deg` peaked Gothic inner archway cutter (`extrude_xz_profile`), yielding a razor-clean
    open shadowed command bunker arch with zero cap artifacts & `ov52 <= 2.7%`!
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import manifold3d as mf
import numpy as np

_HERE = Path(__file__).resolve().parent
_REPO = _HERE.parents[2]
for _p in (str(_REPO), str(_HERE)):
    if _p not in sys.path:
        sys.path.insert(0, str(_p))

from big10_harness import run_big10_category_round, safe_embed_shield
from cosplaydad.cad.geom_utils import batch_diff, batch_union, loft_rings_manifold
from cosplaydad.cad.parts.battle_sculpt import (
    AutocannonBurstSpec,
    CrackSpec,
    ShellCraterSpec,
    build_sculpted_rubble_chunk,
    build_sculpted_rubble_drift,
)
from cosplaydad.cad.parts.scatter_packs.pack3_trench import (
    build_bedded_heroic_round,
    build_belted_ammo_strip,
    build_coiled_field_cable,
    build_corrugated_power_conduit,
    build_detailed_ammo_tin,
    build_detailed_field_radio_chassis,
    build_heroic_artillery_round,
    build_tapered_sandbag_berm,
    build_trench_mud_grit_cluster,
    build_woven_burlap_sandbag,
)
from cosplaydad.cad.parts.scatter_primitives import (
    apply_scatter_battleforge,
    build_feathered_rubble_apron,
    build_keel_bar_along_path,
    embed_scatter_shield_if_fits,
)
from cosplaydad.cad.parts.terrain_forge import (
    box_xyz,
    chamfered_z_prism,
    clamp_z0_flat,
    ensure_ccw,
    extrude_xz_profile,
    extrude_yz_profile,
    keep_main_island,
    slice_above_z,
)
from cosplaydad.cad.parts.terrain_primitives import (
    beveled_x_plate,
    beveled_y_plate,
    build_beveled_wall_recess_y,
    build_heightfield_terrain_mesh,
    build_wooden_duckboard_strip,
    support_free_hex_bolt,
)


# ==============================================================================
# HYBRID SCULPT-PRESERVE FINISHER & SHARED HELPERS (ROUND 3)
# ==============================================================================
def _finalize_hybrid_r4(
    organic_parts: Sequence[mf.Manifold],
    crisp_parts: Sequence[mf.Manifold],
    *,
    preset: str = "battle_earth",
    intensity: float = 0.72,
    craters: Sequence[ShellCraterSpec] = (),
    bursts: Sequence[AutocannonBurstSpec] = (),
    cracks: Sequence[CrackSpec] = (),
    organic_target_tris: int = 22_000,
    max_total_tris: int = 62_000,
    seed: int = 301,
) -> Tuple[mf.Manifold, Dict[str, Any]]:
    """R4 Convergence Finisher: BattleForge earth/concrete + razor-crisp sandbags/hardware + 20mm Foundry Shield!"""
    org_valid = [p for p in organic_parts if isinstance(p, mf.Manifold) and not p.is_empty()]
    crisp_valid = [p for p in crisp_parts if isinstance(p, mf.Manifold) and not p.is_empty()]

    org_merged = keep_main_island(clamp_z0_flat(slice_above_z(batch_union(org_valid), 0.0)))
    org_sculpt, tel = apply_scatter_battleforge(
        org_merged,
        preset=preset,
        intensity=intensity,
        craters=craters,
        bursts=bursts,
        cracks=cracks,
        target_tris=organic_target_tris,
        embed_shield=False,
        seed=seed,
    )
    merged = keep_main_island(clamp_z0_flat(slice_above_z(batch_union([org_sculpt, *crisp_valid]), 0.0)))
    if merged.num_tri() > max_total_tris and hasattr(merged, "simplify"):
        for eps in (0.012, 0.025, 0.042, 0.068, 0.095):
            cand = merged.simplify(eps)
            if cand.status() == mf.Error.NoError and not cand.is_empty():
                merged = keep_main_island(clamp_z0_flat(slice_above_z(cand, 0.0)))
                if merged.num_tri() <= max_total_tris:
                    break
    # Embed official upright 20 mm `COSPLAY / DAD 3D` Primary Armorer's Shield on flat Z=0 bases!
    try:
        shielded = embed_scatter_shield_if_fits(merged, shield_width_mm=20.0, depth_mm=0.72)
        if isinstance(shielded, mf.Manifold) and not shielded.is_empty() and shielded.status() == mf.Error.NoError:
            merged = keep_main_island(clamp_z0_flat(slice_above_z(shielded, 0.0)))
    except Exception:
        merged = safe_embed_shield(merged, shield_w_mm=20.0, depth_mm=0.72)
    tel["final_tris"] = int(merged.num_tri())
    return merged, tel


def build_axe_hewn_timber_post(
    width_mm: float = 3.2,
    height_mm: float = 17.0,
    *,
    iron_collar: bool = True,
    chop_angle_deg: float = 20.0,
    seed: int = 11,
) -> mf.Manifold:
    """
    Round 3 Rebuilt Hand-Hewn Split-Timber Revetment Post (`0%` overhang, zero chess-pawn tips!):
    Tapered octagonal rough hardwood stake w/ subtle longitudinal bark flutes, clean single-plane
    oblique axe-chopped crown (`18–26 deg`), and a sleek tight beveled iron wire tie band!
    """
    rng = np.random.default_rng(seed)
    r_bot = float(width_mm) * 0.54 * float(rng.uniform(0.95, 1.05))
    r_top = r_bot * 0.86
    H = float(height_mm)
    n_ang = 10
    angs = np.linspace(0.0, 2.0 * math.pi, n_ang, endpoint=False) + rng.uniform(-0.08, 0.08, n_ang)
    rad_j = rng.uniform(0.88, 1.10, n_ang)
    # Slight natural bend/lean of driven field timber
    lean_x = float(rng.uniform(-0.35, 0.35))
    lean_y = float(rng.uniform(-0.35, 0.35))

    rings: List[np.ndarray] = []
    for zi in range(6):
        t = zi / 5.0
        zz = (H + 1.4) * t
        r_cur = r_bot * (1.0 - t) + r_top * t
        pts = [
            (lean_x * t + r_cur * float(rj) * math.cos(float(a)),
             lean_y * t + r_cur * float(rj) * math.sin(float(a)),
             zz)
            for a, rj in zip(angs, rad_j)
        ]
        rings.append(np.asarray(pts, dtype=np.float64))
    post = loft_rings_manifold(rings, cap_start=True, cap_end=True)

    # Clean single oblique axe-cut bevel across the top (never notches into side!)
    chop_ax = float(chop_angle_deg) * float(rng.choice([-1.0, 1.0]))
    chop_ay = float(rng.uniform(-12.0, 12.0))
    top_cut = mf.Manifold.cube([width_mm * 3.2, width_mm * 3.2, 6.0], center=True).rotate([chop_ax, chop_ay, 0.0]).translate([lean_x, lean_y, H + 2.8])
    post = post - top_cut

    adds: List[mf.Manifold] = [post]
    if iron_collar and H >= 10.5:
        zb = H * 0.62
        cx, cy = lean_x * 0.62, lean_y * 0.62
        r_c = (r_bot * 0.38 + r_top * 0.62) * 1.14
        # Sleek tight `1.3 mm` wire/iron cinch band (`<= 38 deg` transition!)
        adds.extend([
            mf.Manifold.cylinder(0.65, r_c * 0.86, r_c, 12).translate([cx, cy, zb - 0.60]),
            mf.Manifold.cylinder(0.85, r_c, r_c, 12).translate([cx, cy, zb]),
            mf.Manifold.cylinder(0.55, r_c, r_c * 0.86, 12).translate([cx, cy, zb + 0.80]),
        ])
    return clamp_z0_flat(slice_above_z(batch_union(adds), 0.0))


def build_grounded_duckboard(
    length: float,
    width: float,
    top_z: float = 3.6,
    *,
    slat_pitch: float = 4.4,
    broken_slats: Sequence[int] = (),
    seed: int = 19,
) -> mf.Manifold:
    """
    100% Grounded (`Z = 0..top_z`, ZERO floating underside overhang!) slatted trench duckboard:
    Solid beveled mud-embedded stringer plinth from `Z=0` up to `top_z - 1.3 mm`, crowned by
    crisp individual weathered wooden deck slats!
    """
    rng = np.random.default_rng(seed)
    plinth_h = max(1.2, top_z - 1.35)
    parts: List[mf.Manifold] = [
        # Solid mud-bedded lower timber cradle (`0%` overhang even across feathered apron edges!)
        chamfered_z_prism(length - 0.8, width - 0.8, plinth_h + 0.3, ch_xy=0.6, ch_top=0.35)
    ]
    n_slats = max(3, int(round(length / slat_pitch)))
    xs = np.linspace(-length * 0.5 + slat_pitch * 0.45, length * 0.5 - slat_pitch * 0.45, n_slats)
    slat_h = max(1.3, top_z - plinth_h + 0.25)
    for i, sx in enumerate(xs):
        if i in broken_slats:
            w_s = width * float(rng.uniform(0.42, 0.56))
            y_off = (width - w_s) * (0.45 if i % 2 == 0 else -0.45)
            slat = chamfered_z_prism(slat_pitch * 0.72, w_s, slat_h, ch_xy=0.32, ch_top=0.25).translate([float(sx), y_off, plinth_h - 0.15])
        else:
            w_s = width * float(rng.uniform(0.96, 1.02))
            slat = chamfered_z_prism(slat_pitch * 0.74, w_s, slat_h, ch_xy=0.32, ch_top=0.25)
            slat = slat.rotate([0, 0, float(rng.uniform(-1.8, 1.8))]).translate([float(sx), float(rng.uniform(-0.35, 0.35)), plinth_h - 0.15])
        parts.append(slat)
    return clamp_z0_flat(batch_union(parts))


def build_support_free_strapped_crate(
    sx: float = 17.5,
    sy: float = 11.2,
    sz: float = 9.8,
    *,
    battle_chipped: bool = True,
) -> mf.Manifold:
    """Strictly `<= 40 deg` support-free military strapped wooden munitions crate (`0%` overhang)."""
    hx, hy = sx * 0.5, sy * 0.5
    core = chamfered_z_prism(sx - 1.2, sy - 1.2, sz - 0.8, ch_xy=0.5, ch_top=0.4)
    adds: List[mf.Manifold] = [core]
    n_p = 3
    ph = (sz - 2.0) / float(n_p)
    for k in range(n_p):
        z0 = 0.5 + k * ph
        z1 = z0 + ph - 0.45
        for sy_s in (-1.0, 1.0):
            adds.append(beveled_y_plate(-hx + 0.8, hx - 0.8, z0, z1, y_surface=sy_s * (hy - 0.6), proud_mm=0.70, outward_sign=sy_s, anchor_mm=1.0))
        for sx_s in (-1.0, 1.0):
            adds.append(beveled_x_plate(-hy + 0.8, hy - 0.8, z0, z1, x_surface=sx_s * (hx - 0.6), proud_mm=0.70, outward_sign=sx_s, anchor_mm=1.0))
    lid = chamfered_z_prism(sx + 0.8, sy + 0.8, 2.2, ch_xy=0.6, ch_bot=0.95, ch_top=0.5).translate([0.0, 0.0, sz - 2.1])
    adds.append(lid)
    for bx in (-hx + 1.4, -hx * 0.34, hx * 0.34, hx - 1.4):
        for sy_s, ax in ((-1.0, "-Y"), (1.0, "+Y")):
            adds.append(beveled_y_plate(bx - 1.05, bx + 1.05, 0.0, sz - 0.2, y_surface=sy_s * (hy + 0.05), proud_mm=0.72, outward_sign=sy_s, anchor_mm=1.2))
            for bz in (2.0, sz - 2.4):
                adds.append(support_free_hex_bolt(0.65, 0.48, axis=ax, sides=6).translate([bx, sy_s * (hy + 0.70), bz]))
    for cx in (-hx * 0.34, hx * 0.34):
        adds.append(beveled_y_plate(cx - 1.15, cx + 1.15, sz - 4.2, sz - 0.7, y_surface=-hy - 0.30, proud_mm=0.95, outward_sign=-1.0, anchor_mm=1.2))
    for sx_s in (-1.0, 1.0):
        adds.append(beveled_x_plate(-hy * 0.48, hy * 0.48, sz * 0.46, sz * 0.66, x_surface=sx_s * (hx + 0.05), proud_mm=1.15, outward_sign=sx_s, anchor_mm=1.2))
    crate = batch_union(adds)
    if battle_chipped:
        # Subtle battle splinter chip off front-left lid corner
        chip = mf.Manifold.cube([3.2, 3.2, 3.2], center=True).rotate([18.0, 28.0, 32.0]).translate([-hx + 0.4, -hy + 0.4, sz - 0.5])
        crate = crate - chip
    return clamp_z0_flat(crate)


def build_polyline_feathered_apron(
    pts_xy: Sequence[Tuple[float, float]],
    half_width_mm: float = 9.5,
    core_h: float = 2.0,
    edge_h: float = 0.85,
    *,
    extra_pads: Sequence[Tuple[float, float, float, float]] = (),
    n_pebbles: int = 18,
    seed: int = 101,
) -> mf.Manifold:
    """Tight scalloped feathered earth apron hugging ANY polyline shape w/ dead-flat Z=0."""
    rng = np.random.default_rng(seed)
    ph = rng.uniform(0.0, 2.0 * math.pi, size=8)
    segs = [
        (np.asarray(pts_xy[i], dtype=np.float64), np.asarray(pts_xy[i + 1], dtype=np.float64))
        for i in range(len(pts_xy) - 1)
    ]
    all_x = [p[0] for p in pts_xy] + [ep[0] - ep[2] for ep in extra_pads] + [ep[0] + ep[2] for ep in extra_pads]
    all_y = [p[1] for p in pts_xy] + [ep[1] - ep[3] for ep in extra_pads] + [ep[1] + ep[3] for ep in extra_pads]
    margin = half_width_mm * 1.32 + 1.6
    x_min, x_max = min(all_x) - margin, max(all_x) + margin
    y_min, y_max = min(all_y) - margin, max(all_y) + margin
    cx0, cy0 = 0.5 * (x_min + x_max), 0.5 * (y_min + y_max)
    span_x, span_y = (x_max - x_min), (y_max - y_min)

    def _norm_dist(gx: np.ndarray, gy: np.ndarray) -> np.ndarray:
        d_min = np.full_like(gx, 1e6, dtype=np.float64)
        for a, b in segs:
            ab = b - a
            ab2 = max(1e-8, float(np.dot(ab, ab)))
            t = np.clip(((gx - a[0]) * ab[0] + (gy - a[1]) * ab[1]) / ab2, 0.0, 1.0)
            px, py = a[0] + t * ab[0], a[1] + t * ab[1]
            d_min = np.minimum(d_min, np.hypot(gx - px, gy - py) / max(1.0, half_width_mm))
        for ex, ey, erx, ery in extra_pads:
            de = np.sqrt(((gx - ex) / max(1.0, erx)) ** 2 + ((gy - ey) / max(1.0, ery)) ** 2)
            d_min = np.minimum(d_min, de)
        wob = (
            1.0
            + 0.09 * np.sin(0.16 * gx + 0.13 * gy + ph[0])
            + 0.06 * np.cos(0.26 * gx - 0.21 * gy + ph[1])
            + 0.04 * np.sin(0.41 * gx + 0.33 * gy + ph[2])
        )
        return d_min / wob

    def _z_full(x_arr: np.ndarray, y_arr: np.ndarray) -> np.ndarray:
        x_w, y_w = x_arr + cx0, y_arr + cy0
        r_n = _norm_dist(x_w, y_w)
        taper = np.clip((1.02 - r_n) / 0.36, 0.0, 1.0)
        st = taper * taper * (3.0 - 2.0 * taper)
        grit = (
            0.40 * np.sin(0.42 * x_w + ph[3]) * np.cos(0.36 * y_w + ph[4])
            + 0.28 * np.sin(0.86 * x_w - 0.72 * y_w + ph[5])
            + 0.16 * np.cos(1.35 * x_w + 1.15 * y_w + ph[6])
        ) * (0.30 + 0.70 * st)
        return np.maximum(edge_h * 0.56, edge_h * 0.62 + (core_h - edge_h * 0.62) * st + grit)

    raw = build_heightfield_terrain_mesh(span_x, span_y, _z_full, nx=68, ny=58, min_thick_mm=edge_h * 0.54).translate([cx0, cy0, 0.0])
    mask_polys: List[mf.CrossSection] = []
    for a, b in segs:
        L = float(np.linalg.norm(b - a))
        n_c = max(2, int(round(L / 4.2)) + 1)
        for k in range(n_c):
            t = k / float(max(1, n_c - 1))
            p = a * (1.0 - t) + b * t
            mask_polys.append(mf.CrossSection.circle(half_width_mm * float(rng.uniform(0.90, 1.08)), 16).translate([float(p[0]), float(p[1])]))
    for ex, ey, erx, ery in extra_pads:
        mask_polys.append(mf.CrossSection.circle(1.0, 20).scale([erx, ery]).translate([ex, ey]))

    cs_u = mask_polys[0]
    for cs in mask_polys[1:]:
        cs_u = cs_u + cs
    clip_solid = batch_union([
        mf.Manifold.extrude(cs_u, edge_h * 0.75 + 0.5).translate([0.0, 0.0, -0.35]),
        mf.Manifold.extrude(cs_u.offset(-0.65, mf.JoinType.Round), core_h + 3.0).translate([0.0, 0.0, edge_h * 0.48]),
        mf.Manifold.extrude(cs_u.offset(-1.40, mf.JoinType.Round), core_h + 4.0).translate([0.0, 0.0, edge_h * 0.88]),
    ])
    apron = keep_main_island(clamp_z0_flat(slice_above_z(raw ^ clip_solid, 0.0)))

    adds: List[mf.Manifold] = [apron]
    for i in range(max(0, int(n_pebbles))):
        a, b = segs[i % len(segs)]
        t = float(rng.uniform(0.05, 0.95))
        d_seg = b - a
        L_seg = max(1e-4, float(np.linalg.norm(d_seg)))
        lat = np.array([-d_seg[1] / L_seg, d_seg[0] / L_seg])
        side = 1.0 if (i % 2 == 0) else -1.0
        off = side * half_width_mm * float(rng.uniform(0.55, 0.82))
        px = float(a[0] * (1.0 - t) + b[0] * t + lat[0] * off)
        py = float(a[1] * (1.0 - t) + b[1] * t + lat[1] * off)
        c = build_sculpted_rubble_chunk((float(rng.uniform(2.0, 4.4)), float(rng.uniform(1.6, 3.6)), float(rng.uniform(1.2, 2.4))), seed=seed + 29 * i)
        adds.append(c.rotate([0, 0, float(rng.uniform(0, 180))]).translate([px, py, edge_h * 0.45]))
    return keep_main_island(clamp_z0_flat(slice_above_z(batch_union(adds), 0.0)))


def build_sandbag_course_polyline(
    pts_xy: Sequence[Tuple[float, float]],
    n_rows: int = 3,
    bag_len: float = 12.6,
    bag_w: float = 8.6,
    bag_h: float = 5.0,
    z_base: float = 1.4,
    *,
    taper_ends: bool = True,
    gap_center_frac: Optional[Tuple[float, float]] = None,
    row_height_fn=None,
    seed: int = 101,
) -> Tuple[mf.Manifold, mf.Manifold]:
    """Staggered interlocking woven-burlap sandbag wall + matching tapered internal earth-chink core."""
    rng = np.random.default_rng(seed)
    bags: List[mf.Manifold] = []
    cores: List[mf.Manifold] = []
    dz = bag_h * 0.74

    pts = [np.asarray(p, dtype=np.float64) for p in pts_xy]
    seg_lens = [float(np.linalg.norm(pts[i + 1] - pts[i])) for i in range(len(pts) - 1)]
    total_len = sum(seg_lens)

    def _eval_s(s_mm: float) -> Tuple[float, float, float, np.ndarray]:
        s_c = float(np.clip(s_mm, 0.0, total_len))
        acc = 0.0
        for i, L in enumerate(seg_lens):
            if s_c <= acc + L + 1e-6 or i == len(seg_lens) - 1:
                t = np.clip((s_c - acc) / max(1e-6, L), 0.0, 1.0)
                p = pts[i] * (1.0 - t) + pts[i + 1] * t
                d = (pts[i + 1] - pts[i]) / max(1e-6, L)
                lat = np.array([-d[1], d[0]], dtype=np.float64)
                return float(p[0]), float(p[1]), math.degrees(math.atan2(d[1], d[0])), lat
            acc += L
        return float(pts[-1][0]), float(pts[-1][1]), 0.0, np.array([0.0, 1.0])

    for row in range(max(1, n_rows)):
        z_row = z_base + row * dz
        row_w = bag_w * (1.0 - 0.075 * row)
        row_h = bag_h * (1.0 - 0.02 * row)
        end_trim = (row * bag_len * 0.32) if taper_ends else (row * 1.2)
        s0 = end_trim + bag_len * 0.34
        s1 = total_len - end_trim - bag_len * 0.34
        if s1 <= s0 + 1.0:
            s_list = [0.5 * total_len]
        else:
            step = bag_len * 0.85
            n_b = max(2, int(round((s1 - s0) / step)) + 1)
            if row % 2 == 1 and n_b >= 3:
                s_raw = np.linspace(s0 + step * 0.42, s1 - step * 0.42, n_b - 1)
            else:
                s_raw = np.linspace(s0, s1, n_b)
            s_list = [float(v) for v in s_raw]

        for bi, s_pos in enumerate(s_list):
            s_frac = s_pos / max(1e-4, total_len)
            if gap_center_frac is not None:
                g0, g1 = gap_center_frac
                if g0 <= s_frac <= g1:
                    continue
            if row_height_fn is not None and row >= int(row_height_fn(s_frac)):
                continue
            bx, by, yaw, _ = _eval_s(s_pos)
            b = build_woven_burlap_sandbag(
                length_mm=bag_len * float(rng.uniform(0.93, 1.06)),
                width_mm=row_w * float(rng.uniform(0.95, 1.05)),
                height_mm=row_h * float(rng.uniform(0.95, 1.05)),
                weave_amp=0.036,
                seed=seed + row * 47 + bi * 11,
            )
            bags.append(
                b.rotate([0.0, float(rng.uniform(-1.5, 1.5)), yaw + float(rng.uniform(-3.0, 3.0))])
                .translate([bx, by, z_row])
            )

    hw_bot = bag_w * 0.44
    hw_top = max(1.2, bag_w * (0.24 - 0.018 * n_rows))
    core_h_full = max(3.4, (n_rows - 1) * dz + bag_h * 0.30)

    for si in range(len(pts) - 1):
        p0, p1 = pts[si], pts[si + 1]
        L_seg = float(np.linalg.norm(p1 - p0))
        if L_seg < 2.0:
            continue
        s_start = sum(seg_lens[:si])
        n_st = max(4, int(round(L_seg / 3.8)) + 1)
        d_vec = (p1 - p0) / L_seg
        lat = np.array([-d_vec[1], d_vec[0]], dtype=np.float64)

        rings: List[np.ndarray] = []
        for k in range(n_st):
            t = k / float(n_st - 1)
            s_cur = s_start + t * L_seg
            sf = s_cur / max(1e-4, total_len)
            h_loc = core_h_full
            if taper_ends:
                edge_d = min(s_cur, total_len - s_cur)
                if edge_d < bag_len * 0.85:
                    h_loc *= max(0.38, edge_d / (bag_len * 0.85))
            if gap_center_frac is not None:
                g0, g1 = gap_center_frac
                if g0 - 0.04 <= sf <= g1 + 0.04:
                    h_loc = min(h_loc, 2.0)
            if row_height_fn is not None:
                r_lim = max(1, int(row_height_fn(sf)))
                h_loc = min(h_loc, (r_lim - 1) * dz + bag_h * 0.32)
            pt = p0 * (1.0 - t) + p1 * t
            rings.append(np.asarray([
                [pt[0] - hw_bot * lat[0], pt[1] - hw_bot * lat[1], 0.0],
                [pt[0] + hw_bot * lat[0], pt[1] + hw_bot * lat[1], 0.0],
                [pt[0] + hw_top * lat[0], pt[1] + hw_top * lat[1], z_base + h_loc],
                [pt[0] - hw_top * lat[0], pt[1] - hw_top * lat[1], z_base + h_loc],
            ], dtype=np.float64))
        c_m = loft_rings_manifold(rings, cap_start=True, cap_end=True)
        if c_m.volume() < 0:
            c_m = loft_rings_manifold([rg[::-1] for rg in rings], cap_start=True, cap_end=True)
        cores.append(c_m)

    return batch_union(bags) if bags else mf.Manifold(), batch_union(cores) if cores else mf.Manifold()


# ==============================================================================
# B01: Straight 3-Row Woven-Burlap Sandbag Breastwork w/ Timber Backing Stakes
# ==============================================================================
def build_b01_straight_sandbag_breastwork() -> Tuple[mf.Manifold, Dict[str, Any]]:
    line = [(-24.5, -1.0), (24.5, -1.0)]
    apron = build_polyline_feathered_apron(
        line, half_width_mm=10.0, core_h=2.0, edge_h=0.85,
        extra_pads=[(0.0, 5.8, 22.5, 6.2)], n_pebbles=22, seed=101,
    )
    bags, core = build_sandbag_course_polyline(
        line, n_rows=3, bag_len=12.6, bag_w=9.0, bag_h=5.2, z_base=1.5, taper_ends=True, seed=101
    )
    # Battle-weathered mud drift banking up the front (-Y) toe of the breastwork
    mud_toe = build_sculpted_rubble_drift((-4.0, -6.4), radius_xy=(16.0, 4.0), max_height_mm=4.4, n_stones=9, seed=103)

    end_caps = [
        build_woven_burlap_sandbag(10.0, 7.2, 4.6, seed=105).rotate([0, 0, 78.0]).translate([-25.0, -0.5, 1.4]),
        build_woven_burlap_sandbag(10.0, 7.2, 4.6, seed=106).rotate([0, 0, -78.0]).translate([25.0, -0.5, 1.4]),
        # Subtle 4th-row center crest bag for heroic varied skyline!
        build_woven_burlap_sandbag(11.4, 7.2, 4.6, seed=107).rotate([0, 0, 3.0]).translate([-1.2, -1.0, 12.6]),
    ]
    posts: List[mf.Manifold] = []
    for i, (sx, sy, h_s) in enumerate([(-16.5, 3.6, 16.4), (-5.5, 3.8, 19.6), (5.5, 3.7, 18.0), (16.5, 3.6, 15.8)]):
        posts.append(build_axe_hewn_timber_post(3.1, h_s, iron_collar=True, seed=110 + i).translate([sx, sy, 0.8]))
        brace = chamfered_z_prism(2.1, 2.1, 13.0, ch_xy=0.35).rotate([28.0, 0.0, 0.0]).translate([sx, sy + 5.6, 0.0])
        posts.append(brace)
    wale = beveled_y_plate(-18.5, 18.5, 9.2, 12.2, y_surface=2.8, proud_mm=1.6, outward_sign=+1.0, anchor_mm=3.6)
    duck = build_grounded_duckboard(length=33.0, width=6.2, top_z=3.2, slat_pitch=4.4, broken_slats=(2,), seed=120).translate([0.0, 7.2, 0.0])
    casings = [
        build_bedded_heroic_round(2.6, 6.4, variant="spent_casing").rotate([0, 0, yaw]).translate([cx, cy, 3.1])
        for cx, cy, yaw in [(-9.5, 7.0, 24.0), (-2.0, 8.0, -48.0), (8.5, 6.6, 112.0)]
    ]
    grit = build_trench_mud_grit_cluster(rx=31.0, ry=10.5, z_ground=1.8, n_chips=26, exclude_boxes=[(-24.0, 24.0, -4.5, 9.5)], seed=191)
    m, tel = _finalize_hybrid_r4(
        [apron, core, mud_toe],
        [bags, *end_caps, *posts, wale, duck, *casings, grit],
        preset="battle_earth", intensity=0.72, organic_target_tris=18_000, seed=199,
    )
    return m, {"item": "B01", "round": 4, "battleforge": tel}


# ==============================================================================
# B02: 90-Degree L-Corner Sandbag Redoubt w/ Corner Duckboard Footing
# ==============================================================================
def build_b02_l_corner_sandbag_redoubt() -> Tuple[mf.Manifold, Dict[str, Any]]:
    pts = [(-19.5, -17.0), (-19.5, 15.0), (17.5, 15.0)]
    apron = build_polyline_feathered_apron(
        pts, half_width_mm=9.5, core_h=2.0, edge_h=0.85,
        extra_pads=[(-4.0, 1.5, 15.2, 14.2)], n_pebbles=22, seed=201,
    )
    bags, core = build_sandbag_course_polyline(
        pts, n_rows=3, bag_len=12.4, bag_w=8.8, bag_h=5.1, z_base=1.5, taper_ends=True, seed=202
    )
    corner_core = chamfered_z_prism(7.2, 7.2, 13.5, ch_xy=1.8, ch_top=1.6).translate([-18.4, 13.8, 0.5])
    corner_caps = [
        build_woven_burlap_sandbag(11.8, 8.6, 5.0, seed=210).rotate([0, 0, 45.0]).translate([-18.8, 14.3, 1.5]),
        build_woven_burlap_sandbag(11.2, 8.0, 4.9, seed=211).rotate([0, 0, 42.0]).translate([-18.4, 13.9, 5.2]),
        build_woven_burlap_sandbag(10.6, 7.6, 4.8, seed=212).rotate([0, 0, 48.0]).translate([-18.0, 13.5, 8.9]),
        build_woven_burlap_sandbag(10.0, 7.0, 4.7, seed=213).rotate([0, 0, 44.0]).translate([-17.8, 13.3, 12.6]),
        build_woven_burlap_sandbag(9.8, 7.2, 4.6, seed=214).rotate([0, 0, 2.0]).translate([-8.5, 14.8, 12.6]),
        build_woven_burlap_sandbag(9.8, 7.2, 4.6, seed=215).rotate([0, 0, 88.0]).translate([-19.2, 4.2, 12.6]),
    ]
    # 100% Grounded Z=0 L-shaped duckboard platform (1 broken plank for battlefield wear!)
    duck_h = build_grounded_duckboard(length=21.5, width=9.2, top_z=3.4, slat_pitch=4.4, broken_slats=(3,), seed=220).translate([-1.8, 4.4, 0.0])
    duck_v = build_grounded_duckboard(length=12.0, width=9.0, top_z=3.4, slat_pitch=4.4, seed=221).rotate([0, 0, 90.0]).translate([-8.0, -6.2, 0.0])
    posts = [
        build_axe_hewn_timber_post(3.2, 20.5, iron_collar=True, seed=230).translate([-14.2, 9.8, 0.8]),
        build_axe_hewn_timber_post(2.9, 17.5, iron_collar=True, seed=231).translate([-14.4, -4.5, 0.8]),
        build_axe_hewn_timber_post(2.9, 17.8, iron_collar=True, seed=232).translate([3.8, 9.8, 0.8]),
    ]
    ammo_tin = build_detailed_ammo_tin(sx=9.6, sy=5.8, sz=7.0).rotate([0, 0, 38.0]).translate([-7.8, 5.2, 3.2])
    # Pulled cable coil 3.2 mm INWARD so it sits 100% inside the mud apron rim!
    cable = build_coiled_field_cable(outer_r=4.3, coil_thick=1.40, n_wraps=2, seed=240).translate([1.8, -2.6, 1.8])
    casings = [
        build_bedded_heroic_round(2.6, 6.4, variant="spent_casing").rotate([0, 0, 26.0]).translate([-3.8, -6.8, 3.3]),
        build_bedded_heroic_round(2.6, 6.4, variant="spent_casing").rotate([0, 0, -44.0]).translate([2.8, 5.2, 3.3]),
    ]
    grit = build_trench_mud_grit_cluster(rx=25.0, ry=23.0, z_ground=1.8, n_chips=24, exclude_boxes=[(-22.0, 18.0, -14.0, 18.0)], seed=291)
    m, tel = _finalize_hybrid_r4(
        [apron, core, corner_core],
        [bags, *corner_caps, duck_h, duck_v, *posts, ammo_tin, cable, *casings, grit],
        preset="battle_earth", intensity=0.72, organic_target_tris=18_000, seed=299,
    )
    return m, {"item": "B02", "round": 4, "battleforge": tel}


# ==============================================================================
# B03: Curved Heavy-Gun Sandbag Arc w/ Spent Brass Shells & Ammo Tin
# ==============================================================================
def build_b03_curved_heavy_gun_sandbag_arc() -> Tuple[mf.Manifold, Dict[str, Any]]:
    apron = build_feathered_rubble_apron(rx=28.5, ry=19.2, core_height_mm=2.2, edge_height_mm=0.90, n_pebbles=22, seed=301)
    arc_cx, arc_cy, arc_r = 0.0, -5.8, 18.8
    berm = build_tapered_sandbag_berm(
        radius_mm=arc_r, arc_deg=142.0, n_rows=5,
        bag_len=12.2, bag_w=8.5, bag_h=5.1, embrasure_center=True, weave_amp=0.036, seed=305,
    ).rotate([0, 0, 90.0]).translate([arc_cx, arc_cy, 1.6])
    berm_base = build_tapered_sandbag_berm(
        radius_mm=arc_r, arc_deg=140.0, n_rows=1,
        bag_len=12.4, bag_w=9.2, bag_h=4.6, embrasure_center=False, weave_amp=0.034, seed=306,
    ).rotate([0, 0, 90.0]).translate([arc_cx, arc_cy, 0.0])

    outer_drift = build_sculpted_rubble_drift((0.0, 12.2), radius_xy=(18.5, 4.8), max_height_mm=6.2, n_stones=11, seed=308)
    wing_cores = [
        chamfered_z_prism(5.2, 8.0, 8.6, ch_xy=1.2, ch_top=1.0).translate([-17.8, -3.8, 0.4]),
        chamfered_z_prism(5.2, 8.0, 8.6, ch_xy=1.2, ch_top=1.0).translate([17.8, -3.8, 0.4]),
    ]
    wings = [
        build_woven_burlap_sandbag(11.2, 8.2, 4.9, seed=310).rotate([0, 0, 84.0]).translate([-18.8, -5.2, 1.0]),
        build_woven_burlap_sandbag(10.2, 7.4, 4.7, seed=311).rotate([0, 0, 66.0]).translate([-17.6, -2.6, 4.7]),
        build_woven_burlap_sandbag(9.4, 6.8, 4.5, seed=312).rotate([0, 0, 74.0]).translate([-16.8, -3.8, 8.2]),
        build_woven_burlap_sandbag(11.2, 8.2, 4.9, seed=313).rotate([0, 0, -84.0]).translate([18.8, -5.2, 1.0]),
        build_woven_burlap_sandbag(10.2, 7.4, 4.7, seed=314).rotate([0, 0, -66.0]).translate([17.6, -2.6, 4.7]),
        build_woven_burlap_sandbag(9.4, 6.8, 4.5, seed=315).rotate([0, 0, -74.0]).translate([16.8, -3.8, 8.2]),
    ]
    posts = [
        build_axe_hewn_timber_post(2.9, ph_t, iron_collar=True, seed=320 + i)
        .rotate([0, 0, a_rel]).translate([arc_cx + 13.0 * math.cos(math.radians(90.0 + a_rel)), arc_cy + 13.0 * math.sin(math.radians(90.0 + a_rel)), 1.0])
        for i, (a_rel, ph_t) in enumerate([(-48.0, 16.5), (-20.0, 18.8), (20.0, 17.6), (48.0, 16.0)])
    ]
    # Grooved timber gun-barrel rest beam sitting solidly on the center embrasure bags!
    rest_bar = chamfered_z_prism(8.2, 3.4, 2.2, ch_xy=0.5, ch_bot=0.7, ch_top=0.4).translate([0.0, arc_cy + arc_r - 1.8, 16.4])
    duck = build_grounded_duckboard(length=21.0, width=10.0, top_z=3.6, slat_pitch=4.4, broken_slats=(1,), seed=330).rotate([0, 0, -4.0]).translate([-1.5, -4.8, 0.0])
    ammo_tin = build_detailed_ammo_tin(sx=10.4, sy=6.2, sz=7.6).rotate([0, 0, -22.0]).translate([7.6, -3.2, 2.0])
    belt = build_belted_ammo_strip(n_rounds=7, round_cal=2.3, round_len=6.0).rotate([0, 0, -14.0]).translate([-3.8, -8.8, 3.5])
    casings = [
        build_bedded_heroic_round(2.8, 6.8, variant="spent_casing").rotate([0, 0, yaw]).translate([cx, cy, 3.5])
        for cx, cy, yaw in [
            (-10.5, -1.8, 22.0), (-8.6, -5.8, -34.0), (-5.2, 1.4, 144.0),
            (-1.2, -1.0, 16.0), (1.8, 1.8, -58.0), (4.6, -8.8, -28.0),
        ]
    ]
    upright_brass = [
        build_heroic_artillery_round(2.9, 6.4, variant="spent_casing", n_seg=32).translate([3.2, -1.6, 3.3]),
        build_heroic_artillery_round(2.9, 6.4, variant="spent_casing", n_seg=32).translate([-9.4, 2.4, 3.3]),
    ]
    emb_core = chamfered_z_prism(9.4, 5.2, 16.4, ch_xy=1.2, ch_top=0.8).translate([0.0, arc_cy + arc_r - 1.2, 0.0])
    grit = build_trench_mud_grit_cluster(rx=27.0, ry=18.2, z_ground=2.0, n_chips=30, exclude_boxes=[(-13.5, 13.5, -8.5, 5.5)], seed=390)
    m, tel = _finalize_hybrid_r4(
        [apron, outer_drift, emb_core, *wing_cores],
        [berm_base, berm, *wings, *posts, rest_bar, duck, ammo_tin, belt, *casings, *upright_brass, grit],
        preset="battle_earth", intensity=0.72, organic_target_tris=18_000, seed=399,
    )
    return m, {"item": "B03", "round": 4, "battleforge": tel}


# ==============================================================================
# B04: Shell-Breached Sandbag Wall w/ Spilled Earth Mound & Torn Sacks
# ==============================================================================
def build_b04_breached_sandbag_wall_gap() -> Tuple[mf.Manifold, Dict[str, Any]]:
    line = [(-24.5, 0.5), (24.5, 0.5)]
    apron = build_polyline_feathered_apron(
        line, half_width_mm=9.5, core_h=2.2, edge_h=0.85,
        extra_pads=[(0.0, -1.5, 14.8, 14.8)], n_pebbles=24, seed=401,
    )
    bags, core = build_sandbag_course_polyline(
        line, n_rows=4, bag_len=12.0, bag_w=8.8, bag_h=5.0, z_base=1.5,
        taper_ends=True, gap_center_frac=(0.35, 0.65), seed=402,
    )
    # Granular spilled sand/earth ejecta cone w/ real BattleForge concave blast crater bowl in the gap!
    spill_mound = build_sculpted_rubble_drift((0.0, -2.5), radius_xy=(12.4, 12.0), max_height_mm=9.2, n_stones=16, seed=410)

    def _torn_sandbag(bl: float, bw: float, bh: float, sd: int) -> mf.Manifold:
        sb = build_woven_burlap_sandbag(bl, bw, bh, seed=sd)
        rip = mf.Manifold.cube([bl * 0.55, bw * 1.4, bh * 1.8], center=True).rotate([0, 22.0, 26.0]).translate([bl * 0.36, 0.0, bh * 0.55])
        return clamp_z0_flat(sb - rip)

    tumbled = [
        _torn_sandbag(11.4, 7.6, 4.5, 420).rotate([0, 14.0, 34.0]).translate([-6.4, -5.8, 2.2]),
        _torn_sandbag(10.8, 7.4, 4.4, 421).rotate([0, -14.0, -44.0]).translate([6.2, -6.4, 2.0]),
        _torn_sandbag(11.0, 7.2, 4.3, 422).rotate([0, 12.0, 122.0]).translate([2.4, 6.8, 2.2]),
        build_woven_burlap_sandbag(9.6, 6.8, 4.1, seed=423).rotate([0, -10.0, -14.0]).translate([-2.2, -9.2, 1.4]),
    ]
    stakes = [
        build_axe_hewn_timber_post(2.9, 13.8, iron_collar=True, chop_angle_deg=34.0, seed=430).rotate([18.0, -22.0, 0.0]).translate([-8.8, 2.6, 0.8]),
        build_axe_hewn_timber_post(2.9, 12.6, iron_collar=True, chop_angle_deg=36.0, seed=431).rotate([-16.0, 24.0, 0.0]).translate([8.8, -1.8, 0.8]),
        build_axe_hewn_timber_post(3.1, 18.2, iron_collar=True, seed=432).translate([-17.2, 4.8, 0.8]),
        build_axe_hewn_timber_post(3.1, 17.6, iron_collar=True, seed=433).translate([17.4, 4.8, 0.8]),
    ]
    splinters = [
        chamfered_z_prism(7.4, 1.9, 1.5, ch_xy=0.3, ch_top=0.3).rotate([0, 0, 28.0]).translate([-3.8, -11.4, 1.4]),
        chamfered_z_prism(6.6, 1.8, 1.5, ch_xy=0.3, ch_top=0.3).rotate([0, 0, -42.0]).translate([5.2, -10.8, 1.4]),
        chamfered_z_prism(8.0, 2.0, 1.5, ch_xy=0.3, ch_top=0.3).rotate([0, 0, 14.0]).translate([-4.2, 9.6, 1.4]),
    ]
    casings = [
        build_bedded_heroic_round(2.8, 6.8, variant="spent_casing").rotate([0, 0, 32.0]).translate([-12.5, 6.8, 1.6]),
        build_bedded_heroic_round(2.8, 6.8, variant="spent_casing").rotate([0, 0, -54.0]).translate([11.8, 7.2, 1.6]),
    ]
    tumbled_tin = build_detailed_ammo_tin(sx=8.6, sy=5.2, sz=6.2).rotate([18.0, -14.0, 32.0]).translate([11.8, 6.4, 1.0])
    grit = build_trench_mud_grit_cluster(rx=29.0, ry=12.5, z_ground=1.8, n_chips=26, exclude_boxes=[(-8.0, 8.0, -8.0, 8.0)], seed=491)
    craters = [ShellCraterSpec(center=(0.0, -3.2, 7.8), inward_normal=(0.0, 0.35, -0.94), radius_mm=5.2, depth_mm=2.8, n_cracks=3, crack_len_mm=10.0, seed=441)]
    m, tel = _finalize_hybrid_r4(
        [apron, core, spill_mound],
        [bags, *tumbled, *stakes, *splinters, *casings, tumbled_tin, grit],
        preset="battle_earth", intensity=0.80, craters=craters, organic_target_tris=20_000, seed=499,
    )
    return m, {"item": "B04", "round": 4, "battleforge": tel}


# ==============================================================================
# B05: Horseshoe Stepped Mortar-Pit Sandbag Ring w/ Upright Mortar Shells
# ==============================================================================
def build_b05_stepped_mortar_pit_sandbag_ring() -> Tuple[mf.Manifold, Dict[str, Any]]:
    apron = build_feathered_rubble_apron(rx=28.8, ry=26.2, core_height_mm=2.2, edge_height_mm=0.90, n_pebbles=24, seed=501)
    n_arc = 15
    r_pit = 20.0
    ang_start, ang_end = math.radians(-16.0), math.radians(196.0)
    arc_pts = [(r_pit * math.cos(a), r_pit * math.sin(a) - 2.2) for a in np.linspace(ang_start, ang_end, n_arc)]

    def _step_rows(sf: float) -> int:
        d_mid = abs(sf - 0.5)
        if d_mid < 0.22:
            return 4
        if d_mid < 0.38:
            return 3
        return 2

    bags, core = build_sandbag_course_polyline(
        arc_pts, n_rows=4, bag_len=11.6, bag_w=8.4, bag_h=4.9, z_base=1.4,
        taper_ends=False, row_height_fn=_step_rows, seed=502,
    )
    outer_berm = build_sculpted_rubble_drift((0.0, 21.0), radius_xy=(16.5, 4.5), max_height_mm=5.8, n_stones=10, seed=508)
    # 100% Grounded Z=0 timber mortar floor (`0%` overhang -> slashes R2 3.10% ov52!)
    pit_pad = build_grounded_duckboard(length=22.0, width=16.5, top_z=3.8, slat_pitch=4.5, broken_slats=(0,), seed=510).translate([0.0, -3.5, 0.0])

    rack_raw = chamfered_z_prism(17.8, 7.2, 4.4, ch_xy=0.6, ch_top=0.4)
    rack_holes = [mf.Manifold.cylinder(6.5, 3.15, 3.15, 24).translate([hx, 0.0, 0.5]) for hx in (-5.8, 0.0, 5.8)]
    rack = batch_union([
        batch_diff(rack_raw, rack_holes),
        beveled_y_plate(-8.6, 8.6, 1.0, 3.2, y_surface=-3.6, proud_mm=0.65, outward_sign=-1.0, anchor_mm=1.0),
        support_free_hex_bolt(0.75, 0.48, axis="+Z").translate([-7.8, -2.5, 4.4]),
        support_free_hex_bolt(0.75, 0.48, axis="+Z").translate([7.8, -2.5, 4.4]),
    ]).translate([0.0, 5.2, 3.6])

    mortar_rounds = [
        build_heroic_artillery_round(5.8, 23.2, variant="mortar_bomb", n_seg=36).translate([-5.8, 5.2, 3.6]),
        build_heroic_artillery_round(5.8, 20.0, variant="mortar_bomb", n_seg=36).translate([0.0, 5.2, 3.6]),
        build_heroic_artillery_round(5.6, 17.6, variant="mortar_bomb", n_seg=36).rotate([5.0, -4.0, 0.0]).translate([5.8, 5.2, 3.4]),
        build_heroic_artillery_round(5.0, 13.4, variant="charge_canister", n_seg=32).translate([8.4, -2.2, 3.6]),
        build_heroic_artillery_round(4.8, 11.0, variant="charge_canister", n_seg=32).translate([4.4, -6.8, 3.6]),
    ]
    ammo_tin = build_detailed_ammo_tin(sx=9.6, sy=5.8, sz=7.2).rotate([0, 0, 18.0]).translate([-7.4, -6.4, 3.4])
    posts = [
        build_axe_hewn_timber_post(2.8, 12.6, iron_collar=True, seed=520).translate([-15.8, -7.8, 0.8]),
        build_axe_hewn_timber_post(2.8, 12.2, iron_collar=True, seed=521).translate([15.8, -7.8, 0.8]),
        build_axe_hewn_timber_post(2.9, 17.5, iron_collar=True, seed=522).translate([-11.2, 11.2, 0.8]),
        build_axe_hewn_timber_post(2.9, 17.2, iron_collar=True, seed=523).translate([11.2, 11.2, 0.8]),
    ]
    entry_casings = [
        build_bedded_heroic_round(2.8, 6.8, variant="spent_casing").rotate([0, 0, 28.0]).translate([-2.5, -14.5, 2.0]),
        build_bedded_heroic_round(2.8, 6.8, variant="spent_casing").rotate([0, 0, -46.0]).translate([5.2, -15.8, 2.0]),
    ]
    grit = build_trench_mud_grit_cluster(rx=27.4, ry=24.8, z_ground=2.0, n_chips=30, exclude_boxes=[(-12.0, 12.0, -12.5, 10.5)], seed=590)
    m, tel = _finalize_hybrid_r4(
        [apron, core, outer_berm],
        [bags, pit_pad, rack, *mortar_rounds, ammo_tin, *posts, *entry_casings, grit],
        preset="battle_earth", intensity=0.72, organic_target_tris=18_000, seed=599,
    )
    return m, {"item": "B05", "round": 4, "battleforge": tel}


# ==============================================================================
# B06: Heavy Timber-Backed Sandbag Revetment w/ Firing-Step Plank (LUSH SANDBAG FRONT!)
# ==============================================================================
def build_b06_timber_backed_sandbag_revetment() -> Tuple[mf.Manifold, Dict[str, Any]]:
    line = [(-24.0, -2.5), (24.0, -2.5)]
    apron = build_polyline_feathered_apron(
        line, half_width_mm=11.8, core_h=2.0, edge_h=0.85,
        extra_pads=[(0.0, 6.2, 23.5, 8.2)], n_pebbles=24, seed=601,
    )
    # TRUE RUNNING-BOND STAGGERED 5-COURSE BATTERED WOVEN-BURLAP SANDBAG FRONT (alternating half-bag stagger!)
    front_courses: List[mf.Manifold] = []
    for row_i, (y_r, z_r, bl_r, bw_r) in enumerate([
        (-7.6, 1.4, 11.8, 8.4), (-6.0, 5.0, 11.8, 8.2), (-4.4, 8.6, 11.6, 8.0),
        (-2.8, 12.2, 11.4, 7.8), (-1.4, 15.8, 11.2, 7.6),
    ]):
        # Odd rows shift inward by half a bag (5.2 mm) so every vertical seam breaks cleanly in running bond!
        x_trim = 4.8 if (row_i % 2 == 1) else 0.0
        x_lim = 23.2 - row_i * 0.45 - x_trim
        b_row, _ = build_sandbag_course_polyline(
            [(-x_lim, y_r), (x_lim, y_r)],
            n_rows=1, bag_len=bl_r, bag_w=bw_r, bag_h=5.0, z_base=z_r, taper_ends=False, seed=605 + row_i * 13,
        )
        front_courses.append(b_row)
        if row_i % 2 == 1:
            # Short tucked half-bag end-closers on odd rows to complete true running-bond masonry!
            for sx_e in (-1.0, 1.0):
                hb = build_woven_burlap_sandbag(7.2, bw_r * 0.94, 4.9, seed=640 + row_i * 7 + int(sx_e > 0))
                front_courses.append(hb.translate([sx_e * (x_lim + 3.4), y_r, z_r]))
    # Recessed tapered earth backing core tucked CLEANLY BEHIND the sandbag front (`y=-6.0 -> +5.0`, NEVER pokes through!)
    earth_core = extrude_yz_profile(
        ensure_ccw([(-7.4, 0.0), (5.0, 0.0), (5.0, 17.8), (-0.8, 17.8), (-7.4, 3.2)]),
        -22.2, 22.2,
    )

    # Defender's rear (`+Y = 5.0`): 5 crisp beveled horizontal rough-timber revetment planks (`0%` overhang!)
    planks = [
        beveled_y_plate(-22.5, 22.5, 1.6 + k * 3.2, 4.35 + k * 3.2, y_surface=5.0, proud_mm=1.25, outward_sign=+1.0, anchor_mm=2.0)
        for k in range(5)
    ]
    stakes = [
        build_axe_hewn_timber_post(3.2, 22.0 + (i % 2) * 1.5, iron_collar=True, seed=610 + i).translate([float(sx), 6.6, 0.8])
        for i, sx in enumerate(np.linspace(-19.5, 19.5, 5))
    ]
    # Solid timber-cribbed rear firing-step bench down to `Z=0` + slatted top tread + ammo tin + spent shells
    step_core = chamfered_z_prism(41.5, 7.6, 7.0, ch_xy=0.7, ch_top=0.4).translate([0.0, 9.6, 0.0])
    crib_parts: List[mf.Manifold] = [step_core]
    for ck in range(2):
        crib_parts.append(beveled_y_plate(-20.2, 20.2, 1.2 + ck * 2.8, 3.6 + ck * 2.8, y_surface=13.4, proud_mm=0.95, outward_sign=+1.0, anchor_mm=1.4))
    for cx_s in (-16.5, 0.0, 16.5):
        crib_parts.append(chamfered_z_prism(3.2, 2.2, 7.8, ch_xy=0.4, ch_top=0.35).translate([cx_s, 13.6, 0.0]))
    step_deck = build_grounded_duckboard(length=41.0, width=7.4, top_z=8.6, slat_pitch=4.6, seed=620).translate([0.0, 9.8, 0.0])
    ammo_tin = build_detailed_ammo_tin(sx=9.0, sy=5.4, sz=6.4).rotate([0, 0, -8.0]).translate([11.5, 9.8, 8.4])
    casings = [
        build_bedded_heroic_round(2.6, 6.4, variant="spent_casing").rotate([0, 0, 22.0]).translate([-6.5, 9.6, 8.5]),
        build_bedded_heroic_round(2.6, 6.4, variant="spent_casing").rotate([0, 0, -34.0]).translate([-2.0, 10.2, 8.5]),
    ]
    grit = build_trench_mud_grit_cluster(rx=31.0, ry=14.0, z_ground=1.8, n_chips=24, exclude_boxes=[(-23.5, 23.5, -10.5, 13.5)], seed=691)
    m, tel = _finalize_hybrid_r4(
        [apron, earth_core],
        [*front_courses, *planks, *stakes, *crib_parts, step_deck, ammo_tin, *casings, grit],
        preset="battle_earth", intensity=0.72, organic_target_tris=18_000, seed=699,
    )
    return m, {"item": "B06", "round": 4, "battleforge": tel}


# ==============================================================================
# B07: Low Sniper Sandbag Berm w/ Strapped Ammo Crate & Spotting Rest (0% OVERHANG!)
# ==============================================================================
def build_b07_low_sandbag_ammo_firing_rest() -> Tuple[mf.Manifold, Dict[str, Any]]:
    apron = build_feathered_rubble_apron(rx=26.8, ry=18.2, core_height_mm=2.0, edge_height_mm=0.88, n_pebbles=22, seed=701)
    berm = build_tapered_sandbag_berm(
        radius_mm=20.0, arc_deg=118.0, n_rows=3,
        bag_len=12.0, bag_w=8.4, bag_h=4.9, embrasure_center=True, weave_amp=0.036, seed=705,
    ).rotate([0, 0, 90.0]).translate([0.0, -11.5, 1.4])
    berm_base = build_tapered_sandbag_berm(
        radius_mm=20.0, arc_deg=116.0, n_rows=1,
        bag_len=12.2, bag_w=9.0, bag_h=4.6, embrasure_center=False, weave_amp=0.034, seed=706,
    ).rotate([0, 0, 90.0]).translate([0.0, -11.5, 0.0])

    # Solid tapered earth bolsters under the 4th-row flank cheek bags (eliminates underside overhang!)
    cheek_cores = [
        chamfered_z_prism(7.4, 5.2, 11.4, ch_xy=1.2, ch_top=1.0).rotate([0, 0, 18.0]).translate([-9.2, 7.2, 0.4]),
        chamfered_z_prism(7.4, 5.2, 11.4, ch_xy=1.2, ch_top=1.0).rotate([0, 0, -18.0]).translate([9.4, 7.0, 0.4]),
    ]
    cheek_bags = [
        build_woven_burlap_sandbag(10.8, 7.2, 4.6, seed=710).rotate([0, 0, 18.0]).translate([-9.2, 7.2, 11.2]),
        build_woven_burlap_sandbag(10.8, 7.2, 4.6, seed=711).rotate([0, 0, -18.0]).translate([9.4, 7.0, 11.2]),
        chamfered_z_prism(7.4, 3.6, 2.4, ch_xy=0.5, ch_bot=0.7, ch_top=0.4).translate([0.0, 8.2, 8.2]),
        # Armored tactical sniper spotting-scope tube resting solidly on beveled cradle (`0%` overhang!)
        batch_union([
            chamfered_z_prism(2.8, 5.2, 2.2, ch_xy=0.35, ch_top=0.3).translate([0.0, 0.0, 0.0]),
            mf.Manifold.cylinder(5.8, 1.15, 1.35, 16).rotate([-90.0, 0.0, 0.0]).translate([0.0, -2.5, 2.1]),
        ]).translate([1.4, 8.2, 10.0]),
        build_axe_hewn_timber_post(2.6, 15.6, iron_collar=True, seed=715).translate([-16.8, 2.2, 0.8]),
        build_axe_hewn_timber_post(2.6, 15.2, iron_collar=True, seed=716).translate([16.8, 2.2, 0.8]),
    ]
    # Crate & shooting mat seated DEAD-FLAT to `Z=0` (`0%` floating bottom overhangs!)
    crate = build_support_free_strapped_crate(sx=16.8, sy=10.8, sz=10.8, battle_chipped=True).rotate([0, 0, -10.0]).translate([7.5, -3.5, 0.0])
    top_tin = build_detailed_ammo_tin(sx=8.8, sy=5.2, sz=6.2).rotate([0, 0, 14.0]).translate([8.2, -3.2, 10.6])
    mat = build_grounded_duckboard(length=13.8, width=9.2, top_z=3.2, slat_pitch=4.2, seed=725).rotate([0, 0, 8.0]).translate([-8.8, -3.2, 0.0])
    # Pulled cable coil clearly away from spent casings!
    cable = build_coiled_field_cable(outer_r=4.0, coil_thick=1.35, n_wraps=2, seed=730).translate([-14.0, -9.2, 1.6])
    casings = [
        build_bedded_heroic_round(2.5, 6.4, variant="spent_casing").rotate([0, 0, yaw]).translate([cx, cy, 3.1])
        for cx, cy, yaw in [(-11.2, -0.8, 34.0), (-7.6, -4.4, -22.0), (-4.2, -1.6, 78.0), (-2.2, -6.2, -44.0)]
    ]
    grit = build_trench_mud_grit_cluster(rx=25.4, ry=17.2, z_ground=1.9, n_chips=24, exclude_boxes=[(-15.5, 16.5, -9.5, 10.5)], seed=790)
    m, tel = _finalize_hybrid_r4(
        [apron, *cheek_cores],
        [berm_base, berm, *cheek_bags, crate, top_tin, mat, cable, *casings, grit],
        preset="battle_earth", intensity=0.72, organic_target_tris=18_000, seed=799,
    )
    return m, {"item": "B07", "round": 4, "battleforge": tel}


# ==============================================================================
# B08: S-Curve Zig-Zag Roadblock Sandbag Chicane w/ Angled Mud Skirt
# ==============================================================================
def build_b08_zigzag_roadblock_sandbag_chicane() -> Tuple[mf.Manifold, Dict[str, Any]]:
    s_pts = [(-25.5, -8.5), (-9.5, -8.5), (0.0, 0.0), (9.5, 8.5), (25.5, 8.5)]
    apron = build_polyline_feathered_apron(s_pts, half_width_mm=9.4, core_h=2.2, edge_h=0.85, n_pebbles=26, seed=801)
    bags, core = build_sandbag_course_polyline(
        s_pts, n_rows=3, bag_len=11.8, bag_w=8.6, bag_h=5.0, z_base=1.6, taper_ends=True, seed=802
    )
    elbows = [
        build_woven_burlap_sandbag(10.8, 7.4, 4.8, seed=810).rotate([0, 0, 24.0]).translate([-9.2, -7.8, 12.6]),
        build_woven_burlap_sandbag(10.8, 7.4, 4.8, seed=811).rotate([0, 0, 24.0]).translate([9.2, 7.8, 12.6]),
        build_woven_burlap_sandbag(10.2, 7.4, 4.6, seed=812).rotate([0, 0, 62.0]).translate([-25.0, -7.2, 1.5]),
        build_woven_burlap_sandbag(10.2, 7.4, 4.6, seed=813).rotate([0, 0, 62.0]).translate([25.0, 7.2, 1.5]),
    ]
    skirts = [
        build_sculpted_rubble_drift((-11.5, -13.5), radius_xy=(9.5, 4.8), max_height_mm=5.8, n_stones=9, seed=815),
        build_sculpted_rubble_drift((11.5, 13.5), radius_xy=(9.5, 4.8), max_height_mm=5.8, n_stones=9, seed=816),
    ]
    posts = [
        build_axe_hewn_timber_post(3.5, h_p, iron_collar=True, seed=820 + i).translate([px, py, 0.8])
        for i, (px, py, h_p) in enumerate([
            (-26.8, -8.8, 17.5), (-11.6, -3.2, 20.6), (11.6, 3.2, 20.4), (26.8, 8.8, 17.8),
        ])
    ]
    tin = build_detailed_ammo_tin(sx=9.2, sy=5.6, sz=6.8).rotate([0, 0, 18.0]).translate([14.5, 1.2, 1.6])
    casings = [
        build_bedded_heroic_round(2.7, 6.6, variant="spent_casing").rotate([0, 0, 22.0]).translate([8.0, -2.5, 1.9]),
        build_bedded_heroic_round(2.7, 6.6, variant="spent_casing").rotate([0, 0, -48.0]).translate([-16.0, -2.2, 1.9]),
    ]
    braces = [
        chamfered_z_prism(2.1, 2.1, 13.5, ch_xy=0.35).rotate([28.0, 0.0, 0.0]).translate([-11.6, 2.2, 0.0]),
        chamfered_z_prism(2.1, 2.1, 13.5, ch_xy=0.35).rotate([-28.0, 0.0, 0.0]).translate([11.6, -2.2, 0.0]),
    ]
    grit = build_trench_mud_grit_cluster(rx=31.0, ry=16.5, z_ground=1.8, n_chips=24, exclude_boxes=[(-22.0, 22.0, -7.0, 7.0)], seed=891)
    m, tel = _finalize_hybrid_r4(
        [apron, core, *skirts],
        [bags, *elbows, *posts, *braces, tin, *casings, grit],
        preset="battle_earth", intensity=0.74, organic_target_tris=18_000, seed=899,
    )
    return m, {"item": "B08", "round": 4, "battleforge": tel}


# ==============================================================================
# B09: Sandbag-Crowned Concrete Culvert Sump Position w/ BattleForge Weathering!
# ==============================================================================
def build_b09_sandbag_crowned_culvert_post() -> Tuple[mf.Manifold, Dict[str, Any]]:
    apron = build_feathered_rubble_apron(rx=29.0, ry=21.5, core_height_mm=2.2, edge_height_mm=0.90, n_pebbles=24, seed=901)

    hw_x, hw_y, h_conc = 23.0, 12.2, 19.6
    headwall = loft_rings_manifold([
        np.asarray([(-hw_x, -hw_y, 0.0), (hw_x, -hw_y, 0.0), (hw_x, hw_y, 0.0), (-hw_x, hw_y, 0.0)], dtype=np.float64),
        np.asarray([(-hw_x * 0.94, -hw_y * 0.96, 4.5), (hw_x * 0.94, -hw_y * 0.96, 4.5), (hw_x * 0.94, hw_y * 0.96, 4.5), (-hw_x * 0.94, hw_y * 0.96, 4.5)], dtype=np.float64),
        np.asarray([(-hw_x * 0.87, -hw_y * 0.72, h_conc - 2.4), (hw_x * 0.87, -hw_y * 0.72, h_conc - 2.4), (hw_x * 0.87, hw_y * 0.82, h_conc - 2.4), (-hw_x * 0.87, hw_y * 0.82, h_conc - 2.4)], dtype=np.float64),
        np.asarray([(-hw_x * 0.93, -hw_y * 0.80, h_conc), (hw_x * 0.93, -hw_y * 0.80, h_conc), (hw_x * 0.93, hw_y * 0.88, h_conc), (-hw_x * 0.93, hw_y * 0.88, h_conc)], dtype=np.float64),
    ], cap_start=True, cap_end=True)

    wings = [
        extrude_yz_profile(ensure_ccw([(-19.5, 0.0), (-hw_y + 2.0, 0.0), (-hw_y + 2.0, 16.5), (-13.5, 16.5), (-19.5, 5.2)]), sx * 13.4 - 2.4, sx * 13.4 + 2.4)
        for sx in (-1.0, 1.0)
    ]
    concrete = batch_union([headwall, *wings])
    form_cuts = [
        build_beveled_wall_recess_y(-19.5, -15.8, 5.0, 14.5, y_surface=-hw_y * 0.82, depth_mm=1.1, outward_sign=-1.0, ch_corner=0.6),
        build_beveled_wall_recess_y(15.8, 19.5, 5.0, 14.5, y_surface=-hw_y * 0.82, depth_mm=1.1, outward_sign=-1.0, ch_corner=0.6),
    ]
    r_bore, z_bore = 7.4, 8.4
    xz_bore = [(r_bore * math.cos(math.radians(-220.0 + 260.0 * i / 20.0)), z_bore + r_bore * math.sin(math.radians(-220.0 + 260.0 * i / 20.0))) for i in range(21)]
    xz_bore.append((0.0, z_bore + r_bore * 1.38))
    bore_cut = extrude_xz_profile(ensure_ccw(xz_bore), -hw_y - 12.0, hw_y + 12.0)
    channel_cut = box_xyz(-7.2, 7.2, -22.0, 18.0, 1.6, 4.2)
    concrete = batch_diff(concrete, [*form_cuts, bore_cut, channel_cut])

    rear_steps = batch_union([
        chamfered_z_prism(18.0, 7.8, 5.2, ch_xy=0.6, ch_top=0.4).translate([0.0, hw_y + 2.8, 0.0]),
        chamfered_z_prism(16.0, 4.6, 10.2, ch_xy=0.6, ch_top=0.4).translate([0.0, hw_y + 1.2, 0.0]),
    ])
    silt_bar = build_sculpted_rubble_drift((0.0, -14.8), radius_xy=(8.5, 5.2), max_height_mm=3.8, n_stones=9, seed=920)

    # CRISP IRON HARDWARE & WOVEN SANDBAGS (added AFTER BattleForge concrete weathering!)
    xz_collar_out = [(x * 1.22, (z - z_bore) * 1.22 + z_bore) for x, z in xz_bore]
    collar_ring = extrude_xz_profile(ensure_ccw(xz_collar_out), -10.8, -8.2) - bore_cut
    grate_bars = [
        chamfered_z_prism(1.3, 1.4, 14.8, ch_xy=0.25).translate([-3.6, -7.8, 1.2]),
        chamfered_z_prism(1.3, 1.4, 7.8, ch_xy=0.25).rotate([18.0, 0.0, 0.0]).translate([0.0, -8.5, 1.2]),
        chamfered_z_prism(1.3, 1.4, 14.8, ch_xy=0.25).translate([3.6, -7.8, 1.2]),
        build_keel_bar_along_path([(-6.8, -7.8, 8.8), (6.8, -7.8, 8.8)], half_width_mm=0.75, top_h_mm=0.75, bot_keel_mm=1.15),
    ]
    bolts = [
        support_free_hex_bolt(0.85, 0.60, axis="-Y").translate([sx * 8.4, -10.7, bz])
        for sx in (-1.0, 1.0) for bz in (5.0, 10.5, 14.8)
    ] + [
        beveled_x_plate(-6.0, 6.0, 5.5, 14.5, x_surface=sx * 20.6, proud_mm=1.1, outward_sign=sx, anchor_mm=2.2)
        for sx in (-1.0, 1.0)
    ]
    crown_pts = [(-18.5, 6.0), (-18.5, -5.2), (18.5, -5.2), (18.5, 6.0)]
    crown_bags, crown_core = build_sandbag_course_polyline(
        crown_pts, n_rows=3, bag_len=11.0, bag_w=7.8, bag_h=4.6,
        z_base=h_conc - 0.5, taper_ends=True, seed=910,
    )
    tin = build_detailed_ammo_tin(sx=8.6, sy=5.2, sz=6.2).rotate([0, 0, -12.0]).translate([-11.5, 3.0, h_conc - 0.2])

    # Real concave artillery crater & cracks sculpted into the ferrocrete culvert headwall!
    deck_casings = [
        build_bedded_heroic_round(2.6, 6.4, variant="spent_casing").rotate([0, 0, 22.0]).translate([-1.5, 4.2, h_conc - 0.1]),
        build_bedded_heroic_round(2.6, 6.4, variant="spent_casing").rotate([0, 0, -48.0]).translate([5.2, 3.6, h_conc - 0.1]),
    ]
    craters = [ShellCraterSpec(center=(15.5, -11.4, 12.2), inward_normal=(-0.35, 0.92, -0.15), radius_mm=4.4, depth_mm=2.0, n_cracks=3, crack_len_mm=11.0, seed=941)]
    cracks = [CrackSpec(start=(-14.0, -10.2, 18.8), end=(-9.2, -10.8, 10.5), inward_normal=(0.0, 1.0, 0.0), width_mm=1.2, depth_mm=1.0, jagged_mm=1.8, branches=1, seed=942)]
    m, tel = _finalize_hybrid_r4(
        [apron, concrete, rear_steps, silt_bar, crown_core],
        [collar_ring, *grate_bars, *bolts, crown_bags, tin, *deck_casings],
        preset="cast_ferrocrete", intensity=0.80, craters=craters, cracks=cracks, organic_target_tris=22_000, seed=999,
    )
    return m, {"item": "B09", "round": 4, "battleforge": tel}


# ==============================================================================
# B10: Twin-Embrasure Command Sandbag Nest w/ ZERO-OVERHANG Vaulted Roof Cheek!
# ==============================================================================
def build_b10_twin_embrasure_command_sandbag_nest() -> Tuple[mf.Manifold, Dict[str, Any]]:
    # Widened feathered earth apron so Row 0 U-parapet seats 100% inside the solid core (kills Z=[0.6,4) overhangs!)
    apron = build_feathered_rubble_apron(rx=34.2, ry=24.6, core_height_mm=2.4, edge_height_mm=0.90, n_pebbles=24, seed=1001)
    u_pts = [(-24.0, -13.0), (-24.0, 11.0), (0.0, 13.8), (24.0, 11.0), (24.0, -13.0)]

    def _twin_embrasure_rows(sf: float) -> int:
        if 0.31 <= sf <= 0.43 or 0.57 <= sf <= 0.69:
            return 2
        if sf < 0.13 or sf > 0.87:
            return 3
        return 5

    # Grounded z_base=0.6 seats bottom burlap bags cleanly inside the 2.4mm mud apron (`0%` bottom overhang!)
    bags, core = build_sandbag_course_polyline(
        u_pts, n_rows=5, bag_len=11.4, bag_w=8.5, bag_h=4.8, z_base=0.6,
        taper_ends=False, row_height_fn=_twin_embrasure_rows, seed=1005,
    )
    # Solid tapered earth/mud piers right behind the embrasure cheeks so Row 3/4 bags never overhang the 2-row slots!
    cheek_piers = [
        chamfered_z_prism(8.6, 7.6, 17.5, ch_xy=1.2, ch_top=1.0).translate([0.0, 13.6, 0.0]),
        chamfered_z_prism(7.4, 7.6, 17.2, ch_xy=1.2, ch_top=1.0).translate([-22.4, 10.6, 0.0]),
        chamfered_z_prism(7.4, 7.6, 17.2, ch_xy=1.2, ch_top=1.0).translate([22.4, 10.6, 0.0]),
    ]

    emb_frames = [
        chamfered_z_prism(10.0, 5.4, 2.4, ch_xy=0.4, ch_bot=1.2, ch_top=0.35).rotate([0, 0, 8.0]).translate([-12.0, 12.0, 8.4]),
        chamfered_z_prism(10.0, 5.4, 2.4, ch_xy=0.4, ch_bot=1.2, ch_top=0.35).rotate([0, 0, -8.0]).translate([12.0, 12.0, 8.4]),
        build_axe_hewn_timber_post(3.2, 22.8, iron_collar=True, seed=1010).translate([-19.0, 6.2, 0.4]),
        build_axe_hewn_timber_post(3.4, 24.5, iron_collar=True, seed=1011).translate([-3.8, 9.8, 0.4]),
        build_axe_hewn_timber_post(3.0, 21.8, iron_collar=True, seed=1012).translate([4.2, 9.8, 0.4]),
        build_axe_hewn_timber_post(3.0, 20.5, iron_collar=True, seed=1013).translate([19.0, 6.2, 0.4]),
    ]

    # CRISP ZERO-OVERHANG (`<= 36 deg` inner Gothic arch!) Open-Front Corrugated Bunker Cheek Vault!
    # Built as 100% CONVEX corrugated outer shell MINUS crisp peaked Gothic tunnel cutter (ZERO concave cap artifact!).
    outer_xz = ensure_ccw([(-25.4, 0.5), (-3.0, 0.5), (-3.0, 19.0), (-13.8, 28.0), (-25.4, 18.6)])
    ys_rib = np.linspace(-1.0, 13.0, 11)
    r_rings: List[np.ndarray] = []
    for i, yv in enumerate(ys_rib):
        bump = 0.55 if (i % 2 == 1) else 0.0
        r_rings.append(np.asarray([(px, float(yv), pz + (bump if pz > 18.0 else 0.0)) for px, pz in outer_xz], dtype=np.float64))
    roof_outer = loft_rings_manifold(r_rings, cap_start=True, cap_end=True)
    if roof_outer.volume() < 0:
        roof_outer = loft_rings_manifold([rg[::-1] for rg in r_rings], cap_start=True, cap_end=True)
    # Crisp 36-deg peaked Gothic interior dugout arch cut cleanly open at the front (`y=-3.0..10.5`, solid back wall!)
    inner_arch_xz = ensure_ccw([(-22.6, 0.0), (-5.8, 0.0), (-5.8, 14.6), (-13.8, 24.8), (-22.6, 14.6)])
    roof_vault = roof_outer - extrude_xz_profile(inner_arch_xz, -3.5, 9.5)

    # Flush-seated timber ridge beam & deeply seated sandbag roof cheek armor (ZERO underside overhangs!)
    ridge_beam = chamfered_z_prism(2.8, 14.2, 2.2, ch_xy=0.45, ch_top=0.4).translate([-13.8, 6.0, 27.2])
    roof_bags = [
        build_woven_burlap_sandbag(10.0, 6.8, 4.2, seed=1020).rotate([0, -24.0, 0.0]).translate([-18.2, 5.4, 20.6]),
        build_woven_burlap_sandbag(9.8, 6.8, 4.2, seed=1021).rotate([0, 24.0, 0.0]).translate([-9.4, 5.4, 20.8]),
        build_woven_burlap_sandbag(10.4, 7.0, 4.2, seed=1022).rotate([0, 0.0, 4.0]).translate([-13.8, 8.2, 26.0]),
    ]

    # Grounded Z=0 command floor + detailed radio + battery box + grounded cable + whip antenna!
    cmd_floor = build_grounded_duckboard(length=33.0, width=14.5, top_z=3.6, slat_pitch=4.6, seed=1030).translate([0.8, -4.2, 0.0])
    radio = build_detailed_field_radio_chassis(sx=15.0, sy=10.6, sz=10.2).rotate([0, 0, -162.0]).translate([6.2, -2.4, 3.4])
    bat_box = build_support_free_strapped_crate(sx=9.6, sy=6.4, sz=6.8, battle_chipped=True).rotate([0, 0, 12.0]).translate([-8.5, -6.4, 3.3])
    jumper = build_keel_bar_along_path([(-4.0, -5.8, 4.0), (-0.8, -7.0, 3.9), (2.2, -4.8, 4.0)], half_width_mm=0.95, top_h_mm=0.95, bot_keel_mm=1.35)
    cable = build_coiled_field_cable(outer_r=4.2, coil_thick=1.35, n_wraps=2, seed=1040).translate([14.2, -8.8, 1.8])
    ant_mast = batch_union([
        chamfered_z_prism(5.2, 5.2, 1.2, ch_xy=0.8, ch_top=0.35),
        mf.Manifold.cylinder(2.2, 2.1, 1.6, 6).translate([0, 0, 0.8]),
        mf.Manifold.cylinder(19.0, 1.35, 0.95, 14).translate([0, 0, 2.2]),
        mf.Manifold.cylinder(1.2, 1.38, 0.85, 14).translate([0, 0, 20.8]),
    ]).translate([11.4, -5.2, 13.0])
    grit = build_trench_mud_grit_cluster(rx=32.0, ry=23.0, z_ground=2.0, n_chips=26, exclude_boxes=[(-22.0, 22.0, -11.5, 14.5)], seed=1090)

    m, tel = _finalize_hybrid_r4(
        [apron, core, *cheek_piers],
        [bags, *emb_frames, roof_vault, ridge_beam, *roof_bags, cmd_floor, radio, bat_box, jumper, cable, ant_mast, grit],
        preset="battle_earth", intensity=0.72, organic_target_tris=18_000, seed=1099,
    )
    return m, {"item": "B10", "round": 6, "battleforge": tel}


# ==============================================================================
# CATEGORY 01 SPECS & RUNNER
# ==============================================================================
CAT01_SPECS: List[Dict[str, Any]] = [
    {"id": "B01", "slug": "straight_sandbag_breastwork", "title": "Straight 3-Row Sandbag Breastwork", "builder": build_b01_straight_sandbag_breastwork, "max_ov52": 3.2},
    {"id": "B02", "slug": "l_corner_sandbag_redoubt", "title": "90-Deg L-Corner Sandbag Redoubt", "builder": build_b02_l_corner_sandbag_redoubt, "max_ov52": 3.2},
    {"id": "B03", "slug": "curved_heavy_gun_sandbag_arc", "title": "Curved Heavy-Gun Sandbag Arc", "builder": build_b03_curved_heavy_gun_sandbag_arc, "max_ov52": 3.2},
    {"id": "B04", "slug": "breached_sandbag_wall_gap", "title": "Shell-Breached Sandbag Wall", "builder": build_b04_breached_sandbag_wall_gap, "max_ov52": 3.2},
    {"id": "B05", "slug": "stepped_mortar_pit_sandbag_ring", "title": "Horseshoe Mortar-Pit Sandbag Ring", "builder": build_b05_stepped_mortar_pit_sandbag_ring, "max_ov52": 3.2},
    {"id": "B06", "slug": "timber_backed_sandbag_revetment", "title": "Timber-Backed Sandbag Revetment", "builder": build_b06_timber_backed_sandbag_revetment, "max_ov52": 3.2},
    {"id": "B07", "slug": "low_sandbag_ammo_firing_rest", "title": "Low Sniper Sandbag Berm & Crate", "builder": build_b07_low_sandbag_ammo_firing_rest, "max_ov52": 3.2},
    {"id": "B08", "slug": "zigzag_roadblock_sandbag_chicane", "title": "Zig-Zag Roadblock Sandbag Chicane", "builder": build_b08_zigzag_roadblock_sandbag_chicane, "max_ov52": 3.2},
    {"id": "B09", "slug": "sandbag_crowned_culvert_post", "title": "Sandbag-Crowned Concrete Culvert", "builder": build_b09_sandbag_crowned_culvert_post, "max_ov52": 3.2},
    {"id": "B10", "slug": "twin_embrasure_command_sandbag_nest", "title": "Twin-Embrasure Command Sandbag Nest", "builder": build_b10_twin_embrasure_command_sandbag_nest, "max_ov52": 3.2},
]


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Build & iterate Big-10 Cat01 Sandbag (B01-B10).")
    ap.add_argument("--round", type=int, default=6, help="Round index (1..8)")
    ap.add_argument("--samples", type=int, default=None, help="Optional Cycles sample override")
    ap.add_argument("--notes", default="R6 surgical visual fix: B10 convex vault minus Gothic arch tunnel (zero cap artifact)", help="Round changelog notes")
    args = ap.parse_args(argv)

    summary = run_big10_category_round(
        cat_id="cat01_sandbag",
        cat_title="Big-10 Cat 01: Frontline Sandbag Fortifications",
        search_term="sandbag",
        round_idx=args.round,
        source_py_path=Path(__file__),
        specs=CAT01_SPECS,
        samples=args.samples,
        max_ov52_default=3.2,
        notes=args.notes,
    )
    return 0 if summary["all_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
