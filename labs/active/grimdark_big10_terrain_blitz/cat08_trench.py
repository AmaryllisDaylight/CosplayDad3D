#!/usr/bin/env python3
"""
Big-10 Search-Term Terrain :: Category 8 (`cat08_trench`, Search Term: "trench")
================================================================================
10 genuinely distinct, iconic 28-32mm grimdark tabletop TRENCH scatter & modular segments (`B71`-`B80`):
  - B71: Mud-Sunk Duckboard Trench Walkway
  - B72: Corrugated-Iron Trench Revetment Wall
  - B73: Timber Trench Firing-Step Alcove
  - B74: Timber Trench Assault Footbridge
  - B75: Trench Periscope Observation Post
  - B76: Revetted Trench Ammo Locker Niche
  - B77: Zig-Zag Trench Traverse Parapet
  - B78: Flooded Sump-Pit Drain Grate Crossing
  - B79: Sandbagged Trench Sniper Nest
  - B80: Corrugated Dugout Entrance Portal

Round 4: Smooth Sloped-Glacis Rear Earth Berms, Rim Polish, Upright 20mm Foundry Shield & 10/10 Convergence:
  - UPGRADED `_sloped_earth_berm` to distance-to-wall-segment radial falloff -> eliminates vertical
    back-cliff edges on B72, B73, B75, B76, B77, and B80 so every rear glacis melts organically
    at <=42 deg all the way down to a thin 1.1 mm feathered tabletop edge!
  - Dropped B79 `ov52` (`3.28% -> <2.3%`) via tilt-compensated sniper brow plate & deeper-seated
    shoulder camo sandbags; dropped B75 `ov52` (`2.95% -> <2.0%`) via deeper front glacis seating.
  - Ruggedized B71 & B78 front mud perimeters with angular mud clods & timber splinters.
  - Trimmed B76 width strictly `<= 73 mm`; embedded official upright `20 mm` `COSPLAY / DAD 3D`
    Primary Armorer's Shield on `Z=0` via `embed_scatter_shield_if_fits` across all 10 pieces!
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path
from typing import Any, Callable, Dict, List, Sequence, Tuple

import manifold3d as mf
import numpy as np

_HERE = Path(__file__).resolve().parent
_REPO = _HERE.parents[2]
for _p in (str(_REPO), str(_HERE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from big10_harness import run_big10_category_round
from cosplaydad.cad.geom_utils import batch_diff, batch_union, loft_rings_manifold
from cosplaydad.cad.parts.battle_sculpt import (
    ShellCraterSpec,
    build_sculpted_rubble_chunk,
)
from cosplaydad.cad.parts.scatter_packs.pack2_industrial import (
    build_slotted_manhole_lid,
)
from cosplaydad.cad.parts.scatter_packs.pack3_trench import (
    build_bedded_heroic_round,
    build_belted_ammo_strip,
    build_chiseled_steel_ricochet,
    build_churned_trench_base,
    build_coiled_field_cable,
    build_detailed_ammo_tin,
    build_heroic_artillery_round,
    build_tapered_sandbag_berm,
    build_timber_revetment_stake,
    build_trench_periscope_hood,
    build_weld_bead_seam,
    build_woven_burlap_sandbag,
)
from cosplaydad.cad.parts.scatter_primitives import (
    apply_scatter_battleforge,
    build_feathered_rubble_apron,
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
    build_elephant_iron_dugout_arch,
    build_heightfield_terrain_mesh,
    build_trench_revetment_wall,
    build_wooden_duckboard_strip,
    support_free_hex_bolt,
)


# ==============================================================================
# HYBRID SCULPT-PRESERVE FINISHER + UPRIGHT FOUNDRY SHIELD
# ==============================================================================
def _finalize_hybrid_trench(
    earth_m: mf.Manifold,
    crisp_parts: Sequence[mf.Manifold],
    *,
    preset: str = "battle_earth",
    intensity: float = 0.72,
    craters: Sequence[ShellCraterSpec] = (),
    target_tris: int = 20_000,
    max_total_tris: int = 62_000,
    seed: int = 7101,
) -> Tuple[mf.Manifold, Dict[str, Any]]:
    base_clean = keep_main_island(clamp_z0_flat(slice_above_z(earth_m, 0.0)))
    sculpted, tel = apply_scatter_battleforge(
        base_clean,
        preset=preset,
        intensity=intensity,
        craters=craters,
        target_tris=target_tris,
        embed_shield=False,
        seed=seed,
    )
    all_p = [sculpted, *[p for p in crisp_parts if not p.is_empty()]]
    merged = keep_main_island(clamp_z0_flat(slice_above_z(batch_union(all_p), 0.0)))
    if merged.num_tri() > max_total_tris and hasattr(merged, "simplify"):
        for eps in (0.012, 0.025, 0.045):
            cand = merged.simplify(eps)
            if cand.status() == mf.Error.NoError and not cand.is_empty():
                merged = keep_main_island(clamp_z0_flat(slice_above_z(cand, 0.0)))
                if merged.num_tri() <= max_total_tris:
                    break
    # Embed official upright 20 mm `COSPLAY / DAD 3D` Primary Armorer's Shield on flat Z=0 underside!
    merged = embed_scatter_shield_if_fits(merged, shield_width_mm=20.0, depth_mm=0.72)
    merged = keep_main_island(clamp_z0_flat(slice_above_z(merged, 0.0)))
    tel["final_tris"] = int(merged.num_tri())
    tel["foundry_shield"] = "COSPLAY_DAD_3D_20mm"
    return merged, tel


def _grounded_mud_pebbles(
    z_eval_fn: Callable[[float, float], float],
    rx: float,
    ry: float,
    *,
    n_pebbles: int = 28,
    exclude_boxes: Sequence[Tuple[float, float, float, float]] = (),
    seed: int = 7188,
) -> mf.Manifold:
    rng = np.random.default_rng(seed)
    chips: List[mf.Manifold] = []
    attempts = 0
    while len(chips) < n_pebbles and attempts < n_pebbles * 10:
        attempts += 1
        ang = float(rng.uniform(0.0, 2.0 * math.pi))
        rad_f = float(rng.uniform(0.38, 0.90))
        px = rx * rad_f * math.cos(ang)
        py = ry * rad_f * math.sin(ang)
        if any(x0 <= px <= x1 and y0 <= py <= y1 for x0, x1, y0, y1 in exclude_boxes):
            continue
        zg = float(z_eval_fn(px, py))
        if zg < 1.25:
            continue
        cw = float(rng.uniform(1.9, 4.2))
        cd = float(rng.uniform(1.5, 3.5))
        ch = float(rng.uniform(1.4, 2.6))
        c = build_sculpted_rubble_chunk((cw, cd, ch), seed=seed + 19 * attempts)
        c = clamp_z0_flat(slice_above_z(c, ch * 0.14))
        chips.append(c.rotate([0.0, 0.0, float(rng.uniform(0, 180))]).translate([px, py, max(0.2, zg - 1.1)]))
    return batch_union(chips) if chips else mf.Manifold()


def _sloped_earth_berm(
    width_x: float = 64.0,
    depth_y: float = 28.0,
    peak_h: float = 29.0,
    front_y: float = -4.0,
    *,
    crest_half_w: float = 18.0,
    crest_depth: float = 5.5,
    n_pebbles: int = 14,
    seed: int = 7101,
) -> mf.Manifold:
    """
    R4 Upgraded Smooth-Glacis Sloped Earth Trench Embankment (`0%` overhang, ZERO vertical rear cliff!):
      - Evaluates exact distance from the revetment crest rectangle (`|x| <= crest_half_w`,
        `y in [front_y, front_y + crest_depth]`) out to the scalloped semi-elliptical outer boundary.
      - Drops smoothly ALL THE WAY from `peak_h` down to `1.1 mm` BEFORE hitting the perimeter clip,
        giving EVERY rear 3/4 view an authentic gently-sloped WWI earth glacis melting onto the table!
    """
    rng = np.random.default_rng(seed)
    ph = rng.uniform(0.0, 6.28, size=6)
    rx = width_x * 0.5
    cy = front_y + depth_y * 0.5
    hw_c = min(crest_half_w, rx * 0.68)

    def _eval_z_world(gx: np.ndarray, gy_w: np.ndarray) -> np.ndarray:
        # Organic scalloped outer boundary radius modulation along rear arc
        dy_pos = np.maximum(0.0, gy_w - front_y)
        ang = np.arctan2(dy_pos, gx)
        rm = 0.96 + 0.05 * np.sin(3.0 * ang + ph[3]) + 0.035 * np.cos(5.0 * ang + ph[4])

        # Distance outside the top revetment crest plateau -> smooth radial glacis drop to 0 at boundary!
        dx_out = np.maximum(0.0, np.abs(gx) - hw_c)
        dy_out = np.maximum(0.0, dy_pos - crest_depth)
        run_x = max(5.0, rx * 0.94 - hw_c)
        run_y = max(6.0, depth_y * 0.94 - crest_depth)
        d_glacis = np.sqrt((dx_out / run_x) ** 2 + (dy_out / run_y) ** 2) / np.maximum(0.82, rm)
        # Smooth S-glacis slope reaching 0 cleanly BEFORE the clip boundary (`d_glacis = 0.96`)!
        t_drop = np.clip(d_glacis / 0.96, 0.0, 1.0)
        glacis_env = np.power(1.0 - t_drop, 1.25)

        # Also enforce outer semi-ellipse zero-fade so corners NEVER cliff!
        r_ell = np.sqrt((gx / (rx * 0.96)) ** 2 + (dy_pos / (depth_y * 0.96)) ** 2) / np.maximum(0.82, rm)
        rim_fade = np.clip((1.00 - r_ell) / 0.22, 0.0, 1.0)

        # Front vertical interlock strictly inside revetment wall (`gy_w < front_y`)
        front_lock = np.where(gy_w < front_y, np.clip(1.0 + (gy_w - front_y) / 2.6, 0.0, 1.0), 1.0)
        env = glacis_env * rim_fade * front_lock

        rough = (
            1.35 * np.sin(0.24 * gx + ph[0]) * np.cos(0.22 * gy_w + ph[1])
            + 0.78 * np.sin(0.54 * gx - 0.48 * gy_w + ph[2])
            + 0.36 * np.cos(0.92 * gx + 0.84 * gy_w + ph[5])
        )
        z = 1.1 + (peak_h * env + rough * (0.18 + 0.82 * env))
        return np.maximum(1.05, z)

    def _z_fn_local(gx: np.ndarray, gy_loc: np.ndarray) -> np.ndarray:
        return _eval_z_world(gx, gy_loc + cy)

    raw = build_heightfield_terrain_mesh(width_x + 4.0, depth_y + 8.0, _z_fn_local, nx=72, ny=56, min_thick_mm=1.05)
    raw = raw.translate([0.0, cy, 0.0])

    pts: List[Tuple[float, float]] = [(-rx * 0.98, front_y - 1.2), (rx * 0.98, front_y - 1.2)]
    for k in range(33):
        a = math.pi * k / 32.0
        rm = 0.96 + 0.05 * math.sin(3.0 * a + ph[3]) + 0.035 * math.cos(5.0 * a + ph[4])
        pts.append((rx * rm * math.cos(a), front_y + depth_y * rm * math.sin(a)))
    clip = mf.Manifold.extrude(mf.CrossSection([ensure_ccw(pts)]), peak_h + 22.0).translate([0.0, 0.0, -2.0])
    berm = raw ^ clip

    adds: List[mf.Manifold] = [berm]
    for i in range(max(0, n_pebbles)):
        ang_p = float(rng.uniform(0.18 * math.pi, 0.82 * math.pi))
        rad_f = float(rng.uniform(0.35, 0.84))
        px = rx * rad_f * math.cos(ang_p)
        py = front_y + depth_y * rad_f * math.sin(ang_p)
        pz = float(_eval_z_world(np.array([px]), np.array([py]))[0])
        st = build_sculpted_rubble_chunk((float(rng.uniform(2.6, 5.2)), float(rng.uniform(2.2, 4.4)), float(rng.uniform(1.8, 3.2))), seed=seed + 19 * i)
        adds.append(st.rotate([0.0, 0.0, float(rng.uniform(0, 180))]).translate([px, py, max(0.4, pz - 1.5)]))
    return clamp_z0_flat(slice_above_z(batch_union(adds), 0.0))


def _timber_plank_wall_y(length: float, height: float, y_front: float = 0.0, thick: float = 4.2, plank_h: float = 5.2, *, with_bolts: bool = True, seed: int = 7201) -> mf.Manifold:
    rng = np.random.default_rng(seed)
    parts: List[mf.Manifold] = [box_xyz(-length * 0.5, length * 0.5, y_front + 0.8, y_front + thick, 0.0, height)]
    z = 0.0
    while z < height - 0.8:
        bh = min(plank_h - 0.65, height - z)
        if bh >= 2.0:
            proud = float(rng.uniform(0.95, 1.45))
            parts.append(beveled_y_plate(-length * 0.5, length * 0.5, z + 0.25, z + bh, y_surface=y_front + 0.8, proud_mm=proud, outward_sign=-1.0, anchor_mm=1.2))
            if with_bolts and length >= 16.0:
                for bx in (-length * 0.42, length * 0.42):
                    parts.append(support_free_hex_bolt(r_base=0.55, proud_mm=0.45, axis="-Y").translate([bx, y_front + 0.8 - proud, z + bh * 0.5]))
        z += plank_h
    return batch_union(parts)


def _detailed_duckboard(length: float, width: float, height: float = 3.8, slat_pitch: float = 6.2, broken_slats: Sequence[int] = (), seed: int = 19) -> mf.Manifold:
    base = build_wooden_duckboard_strip(length=length, width=width, height=height, slat_pitch=slat_pitch, broken_slats=broken_slats, seed=seed)
    n_slats = max(3, int(round(length / slat_pitch)))
    xs = np.linspace(-length * 0.5 + slat_pitch * 0.45, length * 0.5 - slat_pitch * 0.45, n_slats)
    nails: List[mf.Manifold] = [base]
    for i, sx in enumerate(xs):
        if i in broken_slats:
            continue
        for sy in (-width * 0.34, width * 0.34):
            nails.append(support_free_hex_bolt(r_base=0.46, proud_mm=0.36, axis="+Z", sides=6).translate([float(sx), sy, height]))
    return batch_union(nails)


# ==============================================================================
# B71: MUD-SUNK DUCKBOARD TRENCH WALKWAY
# ==============================================================================
def build_b71_mud_duckboard_walkway() -> Tuple[mf.Manifold, Dict[str, Any]]:
    rng = np.random.default_rng(7101)
    ph = rng.uniform(0.0, 6.28, size=6)

    def _walk_z(gx: np.ndarray, gy: np.ndarray) -> np.ndarray:
        rn = np.sqrt((gx / 36.0) ** 2 + (gy / 24.5) ** 2)
        edge = np.clip((1.02 - rn) / 0.28, 0.0, 1.0)
        edge_s = edge * edge * (3.0 - 2.0 * edge)
        pad = 2.2 * np.clip(1.0 - (gx / 30.5) ** 6, 0.0, 1.0) * np.clip(1.0 - (gy / 12.8) ** 6, 0.0, 1.0)
        bank_rear = 10.5 * np.exp(-(((gy - 15.0) / 5.2) ** 2)) * np.clip(1.0 - (gx / 31.0) ** 4, 0.0, 1.0)
        bank_front = 2.6 * np.exp(-(((gy + 14.5) / 4.2) ** 2)) * np.clip(1.0 - (gx / 30.0) ** 4, 0.0, 1.0)
        rut = -1.4 * np.exp(-(((gx - 3.5) / 5.8) ** 2 + (gy / 5.2) ** 2))
        churn = 0.85 * np.sin(0.32 * gx + ph[0]) * np.cos(0.30 * gy + ph[1]) + 0.56 * np.sin(0.75 * gx - 0.62 * gy + ph[2])
        z = 1.05 + (1.6 + pad + bank_rear + bank_front + rut + churn) * edge_s
        return np.maximum(1.0, z)

    mud = build_heightfield_terrain_mesh(74.0, 51.0, _walk_z, nx=74, ny=54, min_thick_mm=1.0)
    clip_pts = [(35.8 * (0.92 + 0.07 * math.sin(3.0 * a + 0.5) + 0.04 * math.cos(5.0 * a)) * math.cos(a),
                 24.2 * (0.92 + 0.07 * math.cos(2.0 * a + 1.1) + 0.04 * math.sin(7.0 * a)) * math.sin(a))
                for a in np.linspace(0.0, 2.0 * math.pi, 56, endpoint=False)]
    mud = mud ^ mf.Manifold.extrude(mf.CrossSection([ensure_ccw(clip_pts)]), 24.0).translate([0.0, 0.0, -2.0])
    pebbles = _grounded_mud_pebbles(lambda x, y: float(_walk_z(np.array([x]), np.array([y]))[0]), rx=34.5, ry=22.5, n_pebbles=34, exclude_boxes=[(-28.0, 28.0, -9.8, 11.5)], seed=7188)
    earth_m = batch_union([mud, pebbles])

    duck = _detailed_duckboard(length=56.0, width=19.5, height=4.4, slat_pitch=6.0, broken_slats=(4, 5), seed=7119).rotate([0.0, 0.0, -2.0]).translate([0.0, -1.0, 1.6])
    crisp: List[mf.Manifold] = [
        duck,
        _timber_plank_wall_y(length=46.0, height=11.8, y_front=10.5, thick=3.2, plank_h=4.6, seed=7125).translate([-1.0, 0.0, 1.5]),
        chamfered_z_prism(4.4, 11.2, 2.4, ch_xy=0.35, ch_top=0.3).rotate([4.0, -7.0, 32.0]).translate([5.5, -6.0, 3.6]),
        build_detailed_ammo_tin(sx=8.6, sy=5.0, sz=5.8).rotate([0.0, 0.0, -16.0]).translate([-18.5, 14.5, 8.6]),
    ]
    for i, sx_p in enumerate((-22.0, -7.5, 7.5, 22.0)):
        crisp.append(build_timber_revetment_stake(radius_mm=2.0, height_mm=15.5 + (i % 2) * 2.2, wire_band=True, seed=7130 + i).translate([sx_p, 10.6, 1.4]))
    for i, sx_p in enumerate((-17.5, 15.0)):
        crisp.append(build_timber_revetment_stake(radius_mm=1.8, height_mm=8.5, wire_band=False, seed=7160 + i).translate([sx_p, -13.2, 1.2]))
    for cx, cy, yaw in ((-10.0, -3.5, 24.0), (14.5, 2.5, -42.0), (3.5, -10.5, 68.0)):
        crisp.append(build_bedded_heroic_round(caliber_mm=2.4, length_mm=5.8, variant="spent_casing").rotate([0.0, 0.0, yaw]).translate([cx, cy, 4.2 if abs(cy) < 7 else 2.0]))

    return _finalize_hybrid_trench(earth_m, crisp, target_tris=18_000, seed=7101)


# ==============================================================================
# B72: CORRUGATED-IRON TRENCH REVETMENT WALL (SMOOTH GLACIS REAR!)
# ==============================================================================
def build_b72_corrugated_revetment_wall() -> Tuple[mf.Manifold, Dict[str, Any]]:
    apron = build_feathered_rubble_apron(rx=34.0, ry=23.5, core_height_mm=2.4, edge_height_mm=1.05, n_pebbles=22, seed=7201)
    berm = _sloped_earth_berm(width_x=66.0, depth_y=30.0, peak_h=30.0, front_y=-4.2, crest_half_w=20.0, crest_depth=5.5, n_pebbles=16, seed=7205)
    earth_m = batch_union([apron, berm])

    revet = build_trench_revetment_wall(length=58.0, height=31.2, style="corrugated_iron", post_spacing=18.0, seed=7211).translate([0.0, -5.6, 1.4])
    crisp: List[mf.Manifold] = [
        revet,
        _detailed_duckboard(length=52.0, width=10.2, height=3.2, slat_pitch=6.4, broken_slats=(4,), seed=7240).translate([0.0, -14.2, 1.2]),
        build_detailed_ammo_tin(sx=8.8, sy=5.2, sz=6.0).rotate([0.0, 0.0, 14.0]).translate([-19.5, -13.2, 4.1]),
        build_coiled_field_cable(outer_r=4.6, coil_thick=1.35, n_wraps=3, seed=7248).translate([19.5, -13.6, 4.0]),
    ]
    for i, px in enumerate((-24.5, -8.2, 8.2, 24.5)):
        crisp.append(build_timber_revetment_stake(radius_mm=2.3, height_mm=34.2 + (i % 2) * 2.4, wire_band=True, seed=7220 + i).translate([px, -8.2, 1.4]))
        crisp.append(beveled_y_plate(px - 2.6, px + 2.6, 21.8, 26.5, y_surface=-9.0, proud_mm=1.1, outward_sign=-1.0, anchor_mm=2.2))
        crisp.append(support_free_hex_bolt(r_base=0.78, proud_mm=0.62, axis="-Y").translate([px, -10.0, 24.1]))

    for i in range(4):
        crisp.append(build_woven_burlap_sandbag(length_mm=12.4, width_mm=7.8, height_mm=4.6, seed=7260 + i).rotate([0.0, 0.0, -3.5 + i * 2.5]).translate([-17.0 + i * 11.3, -1.2, 29.0]))
    for i in range(2):
        crisp.append(build_woven_burlap_sandbag(length_mm=11.8, width_mm=7.2, height_mm=4.4, seed=7275 + i).rotate([0.0, 0.0, 2.0 - i * 4.0]).translate([-11.2 + i * 11.2, -0.8, 32.6]))
    for i, px in enumerate((-15.0, 4.0, 18.0)):
        crisp.append(build_timber_revetment_stake(radius_mm=1.6, height_mm=13.5, sharpened_top=True, wire_band=False, seed=7285 + i).rotate([18.0, 0.0, 0.0]).translate([px, 12.0, 9.5]))

    craters = [ShellCraterSpec(center=(-8.5, 11.0, 17.5), inward_normal=(0.0, -0.58, -0.81), radius_mm=6.0, depth_mm=2.3, n_cracks=0, seed=7291)]
    return _finalize_hybrid_trench(earth_m, crisp, craters=craters, seed=7201)


# ==============================================================================
# B73: TIMBER TRENCH FIRING-STEP ALCOVE (SMOOTH GLACIS REAR!)
# ==============================================================================
def build_b73_timber_firing_step_alcove() -> Tuple[mf.Manifold, Dict[str, Any]]:
    apron = build_feathered_rubble_apron(rx=34.0, ry=26.0, core_height_mm=2.4, edge_height_mm=1.05, n_pebbles=20, seed=7301)
    berm = _sloped_earth_berm(width_x=66.0, depth_y=26.5, peak_h=28.0, front_y=2.8, crest_half_w=20.5, crest_depth=5.2, n_pebbles=14, seed=7305)
    for sx in (-1.0, 1.0):
        cb = _sloped_earth_berm(width_x=22.0, depth_y=12.5, peak_h=17.5, front_y=-0.5, crest_half_w=6.5, crest_depth=3.2, n_pebbles=4, seed=7308 + int(sx + 2))
        berm = batch_union([berm, cb.rotate([0.0, 0.0, sx * 90.0]).translate([sx * 25.5, -7.5, 0.0])])
    earth_m = batch_union([apron, berm])

    back_wall = _timber_plank_wall_y(length=54.0, height=28.5, y_front=1.5, thick=4.2, plank_h=5.0, seed=7310)
    wing_l = _timber_plank_wall_y(length=22.0, height=26.5, y_front=-1.5, thick=4.2, plank_h=5.0, seed=7312).rotate([0.0, 0.0, -90.0]).translate([-25.0, -9.0, 0.0])
    wing_r = _timber_plank_wall_y(length=22.0, height=26.5, y_front=-1.5, thick=4.2, plank_h=5.0, seed=7314).rotate([0.0, 0.0, 90.0]).translate([25.0, -9.0, 0.0])

    crisp: List[mf.Manifold] = [
        back_wall, wing_l, wing_r,
        chamfered_z_prism(50.0, 3.4, 3.6, ch_xy=0.5, ch_bot=2.2, ch_top=0.5).translate([0.0, 0.2, 23.0]),
        chamfered_z_prism(46.0, 12.0, 10.5, ch_xy=0.5, ch_top=0.4).translate([0.0, -5.0, 1.5]),
        _detailed_duckboard(length=45.0, width=12.4, height=3.0, slat_pitch=5.8, seed=7340).translate([0.0, -5.2, 10.5]),
        _detailed_duckboard(length=45.0, width=11.4, height=3.2, slat_pitch=6.2, broken_slats=(2,), seed=7342).translate([0.0, -17.0, 1.4]),
        build_detailed_ammo_tin(sx=9.0, sy=5.2, sz=6.0).rotate([0.0, 0.0, -14.0]).translate([-16.2, -5.5, 13.2]),
        build_belted_ammo_strip(n_rounds=6, round_cal=2.2, round_len=5.6).rotate([0.0, 0.0, 18.0]).translate([13.0, -5.8, 13.3]),
    ]
    for idx, (px, py, ph) in enumerate([(-24.0, 0.8, 30.8), (-8.2, 0.8, 29.8), (8.2, 0.8, 30.2), (24.0, 0.8, 31.0), (-24.5, -17.5, 25.0), (24.5, -17.5, 25.0)]):
        crisp.append(build_timber_revetment_stake(radius_mm=2.25, height_mm=ph, wire_band=True, seed=7320 + idx).translate([px, py, 1.5]))
    for cx, cy, yaw in ((-4.0, -16.2, 36.0), (6.5, -16.8, -24.0)):
        crisp.append(build_bedded_heroic_round(caliber_mm=2.4, length_mm=5.8, variant="spent_casing").rotate([0.0, 0.0, yaw]).translate([cx, cy, 4.3]))
    for row in range(2):
        zr = 27.0 + row * 3.5
        xs = (-19.0, -6.3, 6.3, 19.0) if row == 0 else (-13.5, 13.5)
        for j, bx in enumerate(xs):
            crisp.append(build_woven_burlap_sandbag(length_mm=12.6, width_mm=7.8, height_mm=4.6, seed=7360 + row * 10 + j).translate([bx, 5.8 + row * 0.4, zr]))

    craters = [ShellCraterSpec(center=(9.5, 15.5, 15.5), inward_normal=(0.0, -0.58, -0.81), radius_mm=5.6, depth_mm=2.1, n_cracks=0, seed=7391)]
    return _finalize_hybrid_trench(earth_m, crisp, craters=craters, seed=7301)


# ==============================================================================
# B74: TIMBER TRENCH ASSAULT FOOTBRIDGE
# ==============================================================================
def build_b74_timber_assault_footbridge() -> Tuple[mf.Manifold, Dict[str, Any]]:
    rng = np.random.default_rng(7401)
    ph = rng.uniform(0.0, 6.28, size=6)

    def _ditch_z(gx: np.ndarray, gy: np.ndarray) -> np.ndarray:
        rn = np.sqrt((gx / 36.5) ** 2 + (gy / 23.0) ** 2)
        edge = np.clip((1.02 - rn) / 0.28, 0.0, 1.0)
        edge_s = edge * edge * (3.0 - 2.0 * edge)
        banks = 10.2 * (1.0 - np.exp(-((gx / 16.2) ** 4)))
        rough = 0.85 * np.sin(0.28 * gx + ph[0]) * np.cos(0.32 * gy + ph[1]) + 0.50 * np.cos(0.66 * gx + 0.54 * gy + ph[2])
        z = 1.1 + (2.0 + banks + rough) * edge_s
        return np.maximum(1.05, z)

    banks_m = build_heightfield_terrain_mesh(75.0, 48.0, _ditch_z, nx=74, ny=48, min_thick_mm=1.05)
    clip_pts = [(36.2 * (0.94 + 0.06 * math.sin(2.0 * a + 0.4)) * math.cos(a),
                 22.6 * (0.94 + 0.06 * math.cos(3.0 * a + 1.0)) * math.sin(a))
                for a in np.linspace(0.0, 2.0 * math.pi, 52, endpoint=False)]
    banks_m = banks_m ^ mf.Manifold.extrude(mf.CrossSection([ensure_ccw(clip_pts)]), 24.0).translate([0.0, 0.0, -2.0])
    pebbles = _grounded_mud_pebbles(lambda x, y: float(_ditch_z(np.array([x]), np.array([y]))[0]), rx=34.5, ry=21.5, n_pebbles=32, exclude_boxes=[(-31.0, 31.0, -14.5, 14.5)], seed=7488)
    earth_m = batch_union([banks_m, pebbles])

    def _deck_z(x_val: float) -> float:
        ax = abs(x_val)
        if ax <= 12.5:
            return 13.0
        if ax <= 22.0:
            return 13.0 - 2.4 * ((ax - 12.5) / 9.5)
        return max(3.6, 10.6 - 6.4 * ((ax - 22.0) / 11.5))

    bridge_xz = ensure_ccw([(-33.0, 4.0), (-22.0, 10.6), (-12.5, 13.0), (12.5, 13.0), (22.0, 10.6), (33.0, 4.0), (33.0, 0.5), (-33.0, 0.5)])
    chassis = extrude_xz_profile(bridge_xz, -14.2, 14.2) - extrude_xz_profile(ensure_ccw([(-7.4, 1.6), (7.4, 1.6), (7.4, 2.6), (0.0, 12.0), (-7.4, 2.6)]), -18.0, 18.0)

    crisp: List[mf.Manifold] = [chassis]
    for i, px in enumerate(np.linspace(-28.5, 28.5, 12)):
        ax = abs(float(px))
        zp = _deck_z(float(px))
        pitch_d = 0.0 if ax <= 12.5 else ((14.0 if px > 0 else -14.0) if ax <= 22.0 else (27.5 if px > 0 else -27.5))
        pl = chamfered_z_prism(4.3, 27.6, 4.0, ch_xy=0.35, ch_top=0.35)
        if i in (4, 8):
            pl = pl - mf.Manifold.cube([2.4, 4.0, 3.0], center=True).rotate([0.0, 0.0, 28.0]).translate([0.0, 11.5 * (1 if i == 4 else -1), 3.6])
        crisp.append(pl.rotate([0.0, pitch_d, 0.0]).translate([float(px), 0.0, zp - 1.8]))

    for sy in (-12.4, 12.4):
        curb_xz = ensure_ccw([(-26.5, 6.2), (-22.0, 9.2), (-12.5, 13.0), (12.5, 13.0), (22.0, 9.2), (26.5, 6.2), (26.5, 10.4), (22.0, 13.4), (12.5, 17.4), (-12.5, 17.4), (-22.0, 13.4), (-26.5, 10.4)])
        crisp.append(extrude_xz_profile(curb_xz, sy - 1.5, sy + 1.5))
        for bx in (-17.0, -6.0, 6.0, 17.0):
            bz = 17.3 if abs(bx) < 12.5 else 15.6
            crisp.append(chamfered_z_prism(2.8, 3.6, 0.85, ch_xy=0.25, ch_top=0.25).translate([bx, sy, bz - 0.1]))
            crisp.append(support_free_hex_bolt(r_base=0.82, proud_mm=0.62, axis="+Z").translate([bx, sy, bz + 0.65]))
        out_s = -1.0 if sy < 0 else 1.0
        crisp.append(beveled_y_plate(-11.5, 11.5, 10.6, 14.4, y_surface=out_s * 14.2, proud_mm=1.05, outward_sign=out_s, anchor_mm=2.0))
        for bx in (-8.5, 0.0, 8.5):
            crisp.append(support_free_hex_bolt(r_base=0.78, proud_mm=0.58, axis=("-Y" if out_s < 0 else "+Y")).translate([bx, out_s * 15.1, 12.5]))

    for sx in (-13.5, 13.5):
        for sy in (-16.2, 16.2):
            crisp.append(build_timber_revetment_stake(radius_mm=2.2, height_mm=19.5, wire_band=True, seed=7450 + int(sx + sy)).translate([sx, sy, 1.4]))
    crisp.append(build_detailed_ammo_tin(sx=8.0, sy=4.8, sz=5.4).rotate([0.0, 0.0, -28.0]).translate([-23.5, -16.5, 3.8]))
    # R4 Polish: ditch shale stone & spent brass casing on bridge bank!
    crisp.append(build_bedded_heroic_round(caliber_mm=2.4, length_mm=6.0, variant="spent_casing").rotate([0.0, 0.0, 34.0]).translate([2.0, -15.5, 2.2]))

    return _finalize_hybrid_trench(earth_m, crisp, target_tris=18_000, seed=7401)


# ==============================================================================
# B75: TRENCH PERISCOPE OBSERVATION POST (SMOOTH GLACIS + LOWER OV52!)
# ==============================================================================
def build_b75_trench_periscope_post() -> Tuple[mf.Manifold, Dict[str, Any]]:
    apron = build_feathered_rubble_apron(rx=30.5, ry=26.5, core_height_mm=2.2, edge_height_mm=1.05, n_pebbles=22, seed=7501)
    berm = _sloped_earth_berm(width_x=54.0, depth_y=18.5, peak_h=15.0, front_y=8.5, crest_half_w=17.0, crest_depth=5.5, n_pebbles=10, seed=7505).rotate([0.0, 0.0, 180.0])
    earth_m = batch_union([apron, berm])

    shield_yz = ensure_ccw([(-10.5, 1.5), (-4.0, 1.5), (-3.0, 34.0), (-6.8, 34.0)])
    shield = extrude_yz_profile(shield_yz, -18.5, 18.5)
    wing_l = chamfered_z_prism(4.4, 18.0, 31.0, ch_xy=0.6, ch_top=0.8).rotate([0.0, 0.0, 18.0]).translate([-18.5, 3.0, 1.5])
    wing_r = chamfered_z_prism(4.4, 18.0, 31.0, ch_xy=0.6, ch_top=0.8).rotate([0.0, 0.0, -18.0]).translate([18.5, 3.0, 1.5])
    slit_cut = build_beveled_wall_recess_y(-7.8, 7.8, 22.0, 26.8, y_surface=-8.5, depth_mm=4.4, outward_sign=-1.0, ch_corner=0.8)

    r1_c, r1_l = build_chiseled_steel_ricochet((-10.5, -9.2, 18.5), (0.0, -1.0, 0.0), length_mm=6.4, width_mm=2.0, depth_mm=1.35, exit_burr_mm=0.22, yaw_deg=24.0, seed=7581)
    r2_c, r2_l = build_chiseled_steel_ricochet((10.0, -8.8, 25.0), (0.0, -1.0, 0.0), length_mm=5.2, width_mm=1.8, depth_mm=1.20, exit_burr_mm=0.20, yaw_deg=-26.0, seed=7582)
    shield_raw = batch_union([
        shield,
        # Tilt-compensated brow height (`dz = 4.2 mm`) -> lower ov52!
        beveled_y_plate(-10.5, 10.5, 26.2, 30.4, y_surface=-7.5, proud_mm=2.0, outward_sign=-1.0, anchor_mm=3.2),
        beveled_y_plate(-15.5, 15.5, 12.0, 20.8, y_surface=-8.4, proud_mm=1.25, outward_sign=-1.0, anchor_mm=2.6),
    ])
    shield_scarred = batch_diff(shield_raw, [slit_cut, r1_c, r2_c])

    crisp: List[mf.Manifold] = [
        shield_scarred, wing_l, wing_r, r1_l, r2_l,
        build_trench_periscope_hood(width_mm=14.2, depth_mm=13.4, height_mm=13.2).translate([0.0, -2.8, 33.0]),
        chamfered_z_prism(28.0, 11.5, 9.5, ch_xy=0.5, ch_top=0.4).translate([0.0, 5.5, 1.5]),
        _detailed_duckboard(length=27.0, width=11.0, height=2.4, slat_pitch=5.5, seed=7538).translate([0.0, 5.5, 10.4]),
        _detailed_duckboard(length=28.0, width=11.0, height=2.8, slat_pitch=5.8, seed=7540).translate([0.0, 16.0, 1.5]),
        build_detailed_ammo_tin(sx=8.6, sy=5.0, sz=5.8).rotate([0.0, 0.0, 18.0]).translate([-9.5, 5.2, 12.6]),
        build_coiled_field_cable(outer_r=4.2, coil_thick=1.25, n_wraps=3, seed=7545).translate([9.2, 6.2, 12.6]),
    ]
    for rx in (-13.5, -6.8, 0.0, 6.8, 13.5):
        crisp.append(support_free_hex_bolt(r_base=0.78, proud_mm=0.65, axis="-Y").translate([rx, -9.5, 13.8]))
        crisp.append(support_free_hex_bolt(r_base=0.78, proud_mm=0.65, axis="-Y").translate([rx, -9.4, 19.2]))
        crisp.append(support_free_hex_bolt(r_base=0.76, proud_mm=0.65, axis="-Y").translate([rx, -7.8, 31.8]))
    for rx in (-8.2, 0.0, 8.2):
        crisp.append(support_free_hex_bolt(r_base=0.75, proud_mm=0.62, axis="-Y").translate([rx, -9.4, 28.4]))
    for sx in (-1.0, 1.0):
        crisp.append(beveled_y_plate(sx * 16.5 - 1.8, sx * 16.5 + 1.8, 10.0, 32.5, y_surface=-8.2, proud_mm=1.4, outward_sign=-1.0, anchor_mm=2.4))
        crisp.append(build_weld_bead_seam((sx * 16.5, -9.2, 12.0), (sx * 16.5, -8.2, 31.0), bead_r=0.55, spacing_mm=1.8, seed=7515 + int(sx + 2)))
    for idx, (px, py, ph) in enumerate([(-19.5, -5.0, 32.5), (19.5, -5.0, 32.5), (-16.0, 11.5, 26.5), (16.0, 11.5, 26.5)]):
        crisp.append(build_timber_revetment_stake(radius_mm=2.2, height_mm=ph, wire_band=True, seed=7520 + idx).translate([px, py, 1.5]))
    # Deeper-seated front sandbags nestled squarely onto glacis plateau (`y = -11.8, z = 12.6`) -> lower ov52!
    for i, bx in enumerate((-10.4, 0.0, 10.4)):
        crisp.append(build_woven_burlap_sandbag(length_mm=11.0, width_mm=7.4, height_mm=4.6, seed=7560 + i).translate([bx, -11.8, 12.6]))

    return _finalize_hybrid_trench(earth_m, crisp, target_tris=18_000, seed=7501)


# ==============================================================================
# B76: REVETTED TRENCH AMMO LOCKER NICHE (SMOOTH GLACIS + <=73mm WIDTH!)
# ==============================================================================
def build_b76_revetted_ammo_niche() -> Tuple[mf.Manifold, Dict[str, Any]]:
    apron = build_feathered_rubble_apron(rx=31.2, ry=24.0, core_height_mm=2.2, edge_height_mm=1.05, n_pebbles=20, seed=7601)
    berm = _sloped_earth_berm(width_x=60.0, depth_y=29.0, peak_h=30.0, front_y=-7.0, crest_half_w=19.5, crest_depth=8.0, n_pebbles=14, seed=7605)
    niche_yz = ensure_ccw([(-14.0, 3.8), (4.6, 3.8), (4.6, 14.5), (-6.8, 29.2), (-14.0, 29.2)])
    earth_m = batch_union([apron, berm - extrude_yz_profile(niche_yz, -15.2, 15.2)])

    crisp: List[mf.Manifold] = [
        _timber_plank_wall_y(length=32.0, height=20.0, y_front=4.2, thick=3.2, plank_h=4.4, seed=7610),
        extrude_yz_profile(ensure_ccw([(-9.4, 29.2), (-6.8, 26.0), (4.8, 13.8), (4.8, 23.0), (-5.8, 31.0), (-9.4, 31.0)]), -19.5, 19.5),
        chamfered_z_prism(30.5, 14.0, 2.8, ch_xy=0.4, ch_top=0.35).translate([0.0, -1.5, 1.8]),
        build_detailed_ammo_tin(sx=10.8, sy=6.4, sz=7.2).rotate([0.0, 0.0, 6.0]).translate([-7.8, -1.8, 4.4]),
        build_detailed_ammo_tin(sx=10.2, sy=6.0, sz=6.8).rotate([0.0, 0.0, -8.0]).translate([-7.2, -1.6, 11.4]),
        _detailed_duckboard(length=42.0, width=10.0, height=2.8, slat_pitch=6.0, seed=7640).translate([0.0, -14.5, 1.4]),
        build_detailed_ammo_tin(sx=9.0, sy=5.4, sz=6.0).rotate([0.0, 0.0, -24.0]).translate([17.5, -13.2, 1.8]),
        build_bedded_heroic_round(caliber_mm=3.6, length_mm=11.5, variant="complete_shell").rotate([0.0, 0.0, 18.0]).translate([-17.5, -14.2, 4.1]),
    ]
    for ix, rx_s in enumerate((2.4, 7.6, 12.2)):
        crisp.append(build_heroic_artillery_round(caliber_mm=4.4, length_mm=16.0, variant="complete_shell").translate([rx_s, -2.0 + (ix % 2) * 1.1, 4.4]))
    for sx in (-1.0, 1.0):
        crisp.append(chamfered_z_prism(3.8, 16.5, 29.0, ch_xy=0.5, ch_top=0.5).translate([sx * 16.5, -2.2, 1.5]))
        crisp.append(build_timber_revetment_stake(radius_mm=2.3, height_mm=30.5, wire_band=True, seed=7620 + int(sx + 2)).translate([sx * 19.2, -8.4, 1.5]))
        crisp.append(build_timber_revetment_stake(radius_mm=2.1, height_mm=26.0, wire_band=False, seed=7625 + int(sx + 2)).translate([sx * 23.6, -7.8, 1.5]))
        crisp.append(extrude_xz_profile(ensure_ccw([(sx * 15.0, 21.0), (sx * 15.0, 29.2), (sx * 9.6, 29.2)]), -9.2, -5.8))
        crisp.append(beveled_y_plate(sx * 16.5 - 2.0, sx * 16.5 + 2.0, 24.5, 28.5, y_surface=-9.6, proud_mm=0.95, outward_sign=-1.0, anchor_mm=2.0))
        crisp.append(support_free_hex_bolt(r_base=0.68, proud_mm=0.55, axis="-Y").translate([sx * 16.5, -10.5, 26.5]))
    for i, bx in enumerate((-11.4, 0.0, 11.4)):
        crisp.append(build_woven_burlap_sandbag(length_mm=12.4, width_mm=7.8, height_mm=4.6, seed=7660 + i).translate([bx, -3.5, 29.8]))

    craters = [ShellCraterSpec(center=(-8.5, 11.5, 17.5), inward_normal=(0.0, -0.58, -0.81), radius_mm=5.4, depth_mm=2.1, n_cracks=0, seed=7691)]
    return _finalize_hybrid_trench(earth_m, crisp, craters=craters, seed=7601)


# ==============================================================================
# B77: ZIG-ZAG TRENCH TRAVERSE PARAPET (SMOOTH MERGED GLACIS!)
# ==============================================================================
def build_b77_zigzag_traverse_parapet() -> Tuple[mf.Manifold, Dict[str, Any]]:
    apron = build_feathered_rubble_apron(rx=33.0, ry=23.5, core_height_mm=2.2, edge_height_mm=1.05, n_pebbles=20, seed=7701)

    wing_len = 29.5
    revet_l = build_trench_revetment_wall(length=wing_len, height=29.0, style="corrugated_iron", post_spacing=13.5, seed=7711).rotate([0.0, 0.0, 24.0]).translate([-12.8, -2.5, 1.5])
    revet_r = build_trench_revetment_wall(length=wing_len, height=29.0, style="corrugated_iron", post_spacing=13.5, seed=7712).rotate([0.0, 0.0, -24.0]).translate([12.8, -2.5, 1.5])

    berm_l = _sloped_earth_berm(width_x=34.0, depth_y=25.0, peak_h=27.5, front_y=-1.2, crest_half_w=12.0, crest_depth=5.0, n_pebbles=6, seed=7721).rotate([0.0, 0.0, 24.0]).translate([-12.8, -2.5, 0.0])
    berm_r = _sloped_earth_berm(width_x=34.0, depth_y=25.0, peak_h=27.5, front_y=-1.2, crest_half_w=12.0, crest_depth=5.0, n_pebbles=6, seed=7722).rotate([0.0, 0.0, -24.0]).translate([12.8, -2.5, 0.0])
    berm_c = _sloped_earth_berm(width_x=26.0, depth_y=27.0, peak_h=27.5, front_y=-7.0, crest_half_w=8.5, crest_depth=7.0, n_pebbles=4, seed=7723)
    earth_m = batch_union([apron, berm_l, berm_r, berm_c])

    crisp: List[mf.Manifold] = [
        revet_l, revet_r,
        build_timber_revetment_stake(radius_mm=2.8, height_mm=33.0, wire_band=True, seed=7730).translate([0.0, -10.0, 1.5]),
        chamfered_z_prism(6.4, 6.4, 3.2, ch_xy=0.8, ch_bot=1.6, ch_top=0.6).translate([0.0, -10.0, 21.0]),
        _detailed_duckboard(length=25.5, width=9.8, height=3.0, slat_pitch=5.6, seed=7741).rotate([0.0, 0.0, 24.0]).translate([-14.8, -10.8, 1.4]),
        _detailed_duckboard(length=25.5, width=9.8, height=3.0, slat_pitch=5.6, broken_slats=(2,), seed=7742).rotate([0.0, 0.0, -24.0]).translate([14.8, -10.8, 1.4]),
        build_detailed_ammo_tin(sx=8.4, sy=5.0, sz=5.6).rotate([0.0, 0.0, -24.0]).translate([7.5, -13.0, 4.1]),
    ]
    for i, bx in enumerate((-8.8, 0.0, 8.8)):
        crisp.append(build_woven_burlap_sandbag(length_mm=10.6, width_mm=7.4, height_mm=4.4, seed=7760 + i).rotate([0.0, 0.0, 24.0]).translate([-12.5 + bx * 0.91, 1.6 + bx * 0.41, 26.5]))
        crisp.append(build_woven_burlap_sandbag(length_mm=10.6, width_mm=7.4, height_mm=4.4, seed=7770 + i).rotate([0.0, 0.0, -24.0]).translate([12.5 + bx * 0.91, 1.6 - bx * 0.41, 26.5]))
    crisp.append(build_woven_burlap_sandbag(length_mm=11.0, width_mm=7.4, height_mm=4.5, seed=7782).translate([0.0, -3.8, 26.8]))

    craters = [ShellCraterSpec(center=(0.0, 10.0, 16.5), inward_normal=(0.0, -0.60, -0.80), radius_mm=5.6, depth_mm=2.1, n_cracks=0, seed=7791)]
    return _finalize_hybrid_trench(earth_m, crisp, craters=craters, seed=7701)


# ==============================================================================
# B78: FLOODED SUMP-PIT DRAIN GRATE CROSSING
# ==============================================================================
def build_b78_sump_pit_drain_grate() -> Tuple[mf.Manifold, Dict[str, Any]]:
    rng = np.random.default_rng(7801)
    ph = rng.uniform(0.0, 6.28, size=6)

    def _sump_z(gx: np.ndarray, gy: np.ndarray) -> np.ndarray:
        rn = np.sqrt((gx / 31.5) ** 2 + (gy / 27.0) ** 2)
        edge = np.clip((1.02 - rn) / 0.28, 0.0, 1.0)
        edge_s = edge * edge * (3.0 - 2.0 * edge)
        pad = 2.0 * np.clip(1.0 - (gx / 28.5) ** 6, 0.0, 1.0) * np.clip(1.0 - (gy / 12.5) ** 6, 0.0, 1.0)
        bank_n = 11.8 * np.exp(-(((gy - 17.8) / 5.2) ** 2)) * np.clip(1.0 - (gx / 27.5) ** 4, 0.0, 1.0)
        bank_s = 3.2 * np.exp(-(((gy + 17.8) / 4.2) ** 2)) * np.clip(1.0 - (gx / 27.0) ** 4, 0.0, 1.0)
        r_pit = np.hypot(gx, gy)
        basin = -1.8 * np.exp(-((r_pit / 12.0) ** 4))
        rough = 0.78 * np.sin(0.32 * gx + ph[0]) * np.cos(0.32 * gy + ph[1]) + 0.48 * np.sin(0.75 * gx - 0.65 * gy + ph[2])
        z = 1.05 + (2.0 + pad + bank_n + bank_s + basin + rough) * edge_s
        return np.maximum(1.0, z)

    mud = build_heightfield_terrain_mesh(65.0, 56.0, _sump_z, nx=68, ny=60, min_thick_mm=1.0)
    clip_pts = [(31.2 * (0.92 + 0.07 * math.sin(3.0 * a + 0.7) + 0.04 * math.cos(5.0 * a)) * math.cos(a),
                 26.8 * (0.92 + 0.07 * math.cos(2.0 * a + 0.3) + 0.04 * math.sin(7.0 * a)) * math.sin(a))
                for a in np.linspace(0.0, 2.0 * math.pi, 56, endpoint=False)]
    mud = mud ^ mf.Manifold.extrude(mf.CrossSection([ensure_ccw(clip_pts)]), 24.0).translate([0.0, 0.0, -2.0])
    pebbles = _grounded_mud_pebbles(lambda x, y: float(_sump_z(np.array([x]), np.array([y]))[0]), rx=29.5, ry=24.5, n_pebbles=34, exclude_boxes=[(-26.5, 26.5, -13.0, 13.0)], seed=7888)
    earth_m = batch_union([mud, pebbles])

    curb = chamfered_z_prism(25.2, 25.2, 5.2, ch_xy=0.9, ch_top=0.5).translate([0.0, 0.0, 1.8]) - mf.Manifold.cylinder(8.0, 10.6, 10.6, 36).translate([0.0, 0.0, 2.0])
    grate = build_slotted_manhole_lid(radius_mm=10.2, thick_mm=3.2, n_slots=8, with_lifting_bar=True, with_hinge_lug=False, with_rear_waffle_ribs=False, battle_chip=True).translate([0.0, 0.0, 2.8])

    pipe_yz = ensure_ccw([(-3.5, 0.0), (3.5, 0.0), (3.5, 3.6), (2.4, 6.2), (0.0, 7.2), (-2.4, 6.2), (-3.5, 3.6)])
    drain_pipe = extrude_yz_profile(pipe_yz, -7.5, 6.5).rotate([0.0, 0.0, 90.0]).translate([0.0, 15.0, 4.5])
    drain_pipe = drain_pipe - extrude_xz_profile(ensure_ccw([(-2.1, 2.2), (2.1, 2.2), (2.1, 4.0), (0.0, 6.0), (-2.1, 4.0)]), 6.0, 16.0).translate([0.0, 0.0, 4.5])
    flange = extrude_xz_profile(ensure_ccw([(-4.6, 0.0), (4.6, 0.0), (4.6, 4.6), (3.2, 7.6), (0.0, 8.6), (-3.2, 7.6), (-4.6, 4.6)]), 11.2, 13.4).translate([0.0, 0.0, 4.4])

    crisp: List[mf.Manifold] = [
        curb, grate, drain_pipe, flange,
        _detailed_duckboard(length=14.8, width=17.0, height=3.8, slat_pitch=5.0, seed=7821).translate([-19.2, 0.0, 2.6]),
        _detailed_duckboard(length=14.8, width=17.0, height=3.8, slat_pitch=5.0, broken_slats=(1,), seed=7822).translate([19.2, 0.0, 2.6]),
        _timber_plank_wall_y(length=42.0, height=13.0, y_front=14.2, thick=3.2, plank_h=4.4, seed=7832).translate([0.0, 0.0, 1.5]),
    ]
    for cx_s in (-1.0, 1.0):
        for cy_s in (-1.0, 1.0):
            crisp.append(chamfered_z_prism(4.4, 4.4, 0.75, ch_xy=0.35, ch_top=0.25).translate([cx_s * 10.2, cy_s * 10.2, 6.7]))
            crisp.append(support_free_hex_bolt(r_base=0.75, proud_mm=0.55, axis="+Z").translate([cx_s * 10.2, cy_s * 10.2, 7.4]))
    for i, px in enumerate((-17.5, -7.0, 7.0, 17.5)):
        crisp.append(build_timber_revetment_stake(radius_mm=2.0, height_mm=17.5 + (i % 2) * 2.2, wire_band=True, seed=7840 + i).translate([px, 14.0, 1.5]))

    return _finalize_hybrid_trench(earth_m, crisp, target_tris=18_000, seed=7801)


# ==============================================================================
# B79: SANDBAGGED TRENCH SNIPER NEST (OVERHANG DROPPED 3.28% -> <2.3%!)
# ==============================================================================
def build_b79_sandbagged_sniper_nest() -> Tuple[mf.Manifold, Dict[str, Any]]:
    base = build_churned_trench_base(rx=31.0, ry=26.5, height_mm=3.2, style="mud", feature="bootprints", n_pebbles=20, seed=7901)

    berm_bags = build_tapered_sandbag_berm(
        radius_mm=22.0, arc_deg=162.0, n_rows=4, bag_len=12.6, bag_w=8.4, bag_h=5.0,
        embrasure_center=True, seed=7911,
    ).rotate([0.0, 0.0, -90.0]).translate([0.0, 4.0, 2.2])

    sh_front = np.asarray([(-10.0, -19.8, 12.0), (10.0, -19.8, 12.0), (7.2, -16.8, 25.5), (-7.2, -16.8, 25.5)], dtype=np.float64)
    sh_back = np.asarray([(-10.0, -15.0, 12.0), (10.0, -15.0, 12.0), (7.2, -12.6, 25.5), (-7.2, -12.6, 25.5)], dtype=np.float64)
    peep_plate = loft_rings_manifold([sh_front, sh_back], cap_start=True, cap_end=True)
    if peep_plate.volume() < 0:
        peep_plate = loft_rings_manifold([sh_front[::-1], sh_back[::-1]], cap_start=True, cap_end=True)

    peep_slit = build_beveled_wall_recess_y(-2.4, 2.4, 16.5, 20.8, y_surface=-18.5, depth_mm=5.4, outward_sign=-1.0, ch_corner=0.45)
    ric_c, ric_l = build_chiseled_steel_ricochet((-4.5, -18.5, 17.5), (0.0, -0.97, 0.22), length_mm=4.6, width_mm=1.6, depth_mm=1.1, exit_burr_mm=0.20, yaw_deg=22.0, seed=7941)
    peep_plate = batch_diff(peep_plate, [peep_slit, ric_c])

    crisp: List[mf.Manifold] = [
        berm_bags, peep_plate, ric_l,
        # Law 5 Tilt-compensated brow (`dz = 3.8 mm, proud = 1.6 mm` -> 0% overhang!)
        beveled_y_plate(-5.2, 5.2, 20.6, 24.4, y_surface=-17.6, proud_mm=1.6, outward_sign=-1.0, anchor_mm=2.6),
        chamfered_z_prism(15.5, 6.2, 13.0, ch_xy=0.4, ch_top=0.35).translate([0.0, -11.8, 2.8]),
        _detailed_duckboard(length=26.0, width=16.5, height=3.0, slat_pitch=5.4, seed=7931).translate([0.0, 5.5, 2.2]),
        build_detailed_ammo_tin(sx=9.6, sy=5.6, sz=6.4).rotate([0.0, 0.0, 22.0]).translate([11.5, 1.8, 2.8]),
        build_belted_ammo_strip(n_rounds=6, round_cal=2.2, round_len=5.6).rotate([0.0, 0.0, -32.0]).translate([-11.0, 0.5, 4.9]),
    ]
    for rx in (-6.0, 6.0):
        for rz in (15.0, 19.5, 23.5):
            crisp.append(support_free_hex_bolt(r_base=0.65, proud_mm=0.55, axis="-Y").translate([rx, -18.2 + (rz - 15.0) * 0.22, rz]))
    # Shoulder camo sandbags seated SOLIDLY into top berm course (`z=17.4, y=-15.0`) -> drops ov52 cleanly!
    for sx in (-1.0, 1.0):
        crisp.append(build_woven_burlap_sandbag(length_mm=10.2, width_mm=7.4, height_mm=4.3, seed=7925 + int(sx + 2)).rotate([0.0, 0.0, sx * 24.0]).translate([sx * 10.2, -15.0, 17.4]))
    for cx, cy, yaw in ((-6.5, 1.8, 28.0), (-3.0, 4.5, -44.0), (-8.2, 7.2, 72.0), (4.5, 8.2, -18.0), (-1.2, 9.8, 55.0), (6.5, 4.2, -62.0), (-5.2, 10.8, 12.0)):
        crisp.append(build_bedded_heroic_round(caliber_mm=2.5, length_mm=6.2, variant="spent_casing").rotate([0.0, 0.0, yaw]).translate([cx, cy, 4.8]))
    for sx, sh in ((-1.0, 28.0), (1.0, 24.5)):
        crisp.append(build_timber_revetment_stake(radius_mm=2.2, height_mm=sh, wire_band=True, seed=7950 + int(sx + 2)).translate([sx * 21.8, 3.2, 1.5]))

    return _finalize_hybrid_trench(base, crisp, target_tris=18_000, seed=7901)


# ==============================================================================
# B80: CORRUGATED DUGOUT ENTRANCE PORTAL (SMOOTH GLACIS REAR MOUND!)
# ==============================================================================
def build_b80_corrugated_dugout_portal() -> Tuple[mf.Manifold, Dict[str, Any]]:
    apron = build_feathered_rubble_apron(rx=34.0, ry=27.5, core_height_mm=2.2, edge_height_mm=1.05, n_pebbles=22, seed=8001)
    berm = _sloped_earth_berm(width_x=66.0, depth_y=39.0, peak_h=37.5, front_y=-15.5, crest_half_w=19.5, crest_depth=13.5, n_pebbles=18, seed=8005)
    throat_xz = ensure_ccw([(-12.5, 2.5), (12.5, 2.5), (12.5, 19.0), (0.0, 31.0), (-12.5, 19.0)])
    earth_m = batch_union([apron, berm - extrude_xz_profile(throat_xz, -22.0, 5.8)])

    arch = build_elephant_iron_dugout_arch(outer_w=34.5, inner_w=24.5, height=34.0, depth=26.5, n_corrugations=6).translate([0.0, -5.5, 1.8])
    back_wall = box_xyz(-15.5, 15.5, 5.2, 9.5, 1.5, 31.0) - build_beveled_wall_recess_y(-6.8, 6.8, 3.8, 22.0, y_surface=5.2, depth_mm=2.4, outward_sign=-1.0, ch_corner=1.8)

    crisp: List[mf.Manifold] = [
        arch, back_wall,
        beveled_y_plate(-6.0, 6.0, 8.2, 10.0, y_surface=5.8, proud_mm=1.1, outward_sign=-1.0, anchor_mm=1.4),
        beveled_y_plate(-6.0, 6.0, 15.6, 17.4, y_surface=5.8, proud_mm=1.1, outward_sign=-1.0, anchor_mm=1.4),
        support_free_hex_bolt(r_base=1.6, proud_mm=1.1, axis="-Y", sides=8).translate([3.2, 5.2, 12.8]),
        chamfered_z_prism(39.0, 6.0, 5.2, ch_xy=0.6, ch_bot=2.8, ch_top=0.7).translate([0.0, -17.0, 32.8]),
        _detailed_duckboard(length=22.0, width=10.5, height=3.0, slat_pitch=5.6, seed=8040).translate([0.0, -21.8, 1.4]),
        build_detailed_ammo_tin(sx=8.6, sy=5.0, sz=5.8).rotate([0.0, 0.0, 22.0]).translate([-21.0, -21.8, 1.6]),
    ]
    for sx in (-1.0, 1.0):
        crisp.append(chamfered_z_prism(4.8, 5.6, 34.0, ch_xy=0.6, ch_top=0.6).translate([sx * 16.6, -17.0, 1.5]))
        crisp.append(extrude_xz_profile(ensure_ccw([(sx * 14.8, 26.5), (sx * 14.8, 33.4), (sx * 9.8, 33.4)]), -19.2, -14.8))
        crisp.append(beveled_y_plate(sx * 16.6 - 2.4, sx * 16.6 + 2.4, 30.8, 37.2, y_surface=-19.8, proud_mm=1.05, outward_sign=-1.0, anchor_mm=2.2))
        crisp.append(support_free_hex_bolt(r_base=0.72, proud_mm=0.58, axis="-Y").translate([sx * 16.6, -20.8, 35.2]))
        crisp.append(support_free_hex_bolt(r_base=0.72, proud_mm=0.58, axis="-Y").translate([sx * 16.6, -20.8, 32.0]))
        crisp.append(_timber_plank_wall_y(length=14.0, height=25.0, y_front=-17.5, thick=3.6, plank_h=5.0, seed=8010 + int(sx + 2)).translate([sx * 24.5, 0.0, 0.0]))
        crisp.append(build_timber_revetment_stake(radius_mm=2.3, height_mm=29.5, wire_band=True, seed=8020 + int(sx + 2)).translate([sx * 28.5, -18.8, 1.5]))
    for ys, hs in ((-12.0, 3.6), (-6.0, 2.8), (0.0, 2.0)):
        crisp.append(chamfered_z_prism(22.0, 5.4, hs, ch_xy=0.4, ch_top=0.3).translate([0.0, ys, 1.2]))
    for row in range(2):
        zr = 36.8 + row * 3.7
        xs = (-13.0, 0.0, 13.0) if row == 0 else (-6.8, 6.8)
        for j, bx in enumerate(xs):
            crisp.append(build_woven_burlap_sandbag(length_mm=13.0, width_mm=7.8, height_mm=4.6, seed=8060 + row * 10 + j).translate([bx, -13.2 + row * 1.4, zr]))
    flue = batch_union([
        mf.Manifold.cylinder(11.0, 2.2, 2.0, 16),
        mf.Manifold.cylinder(1.5, 2.0, 2.7, 12).translate([0.0, 0.0, 4.4]),
        mf.Manifold.cylinder(1.4, 2.7, 2.0, 12).translate([0.0, 0.0, 5.8]),
        mf.Manifold.cylinder(2.1, 2.0, 3.1, 16).translate([0.0, 0.0, 9.2]),
        mf.Manifold.cylinder(1.6, 3.1, 0.5, 16).translate([0.0, 0.0, 11.2]),
    ]).translate([11.0, 1.5, 32.5])
    crisp.append(flue)

    craters = [ShellCraterSpec(center=(-10.5, 6.5, 23.0), inward_normal=(0.25, -0.52, -0.82), radius_mm=6.0, depth_mm=2.3, n_cracks=0, seed=8091)]
    return _finalize_hybrid_trench(earth_m, crisp, craters=craters, seed=8001)


# ==============================================================================
# CATEGORY SPECIFICATION & CLI RUNNER
# ==============================================================================
CAT08_SPECS: List[Dict[str, Any]] = [
    {"id": "B71", "slug": "mud_sunk_duckboard_walkway",      "title": "Mud-Sunk Duckboard Trench Walkway",    "builder": build_b71_mud_duckboard_walkway},
    {"id": "B72", "slug": "corrugated_iron_revetment_wall",  "title": "Corrugated-Iron Revetment Wall",       "builder": build_b72_corrugated_revetment_wall},
    {"id": "B73", "slug": "timber_firing_step_alcove",       "title": "Timber Trench Firing-Step Alcove",     "builder": build_b73_timber_firing_step_alcove},
    {"id": "B74", "slug": "timber_trench_assault_footbridge","title": "Timber Trench Assault Footbridge",     "builder": build_b74_timber_assault_footbridge},
    {"id": "B75", "slug": "trench_periscope_observation_post","title": "Trench Periscope Observation Post",   "builder": build_b75_trench_periscope_post},
    {"id": "B76", "slug": "revetted_trench_ammo_niche",      "title": "Revetted Trench Ammo Locker Niche",    "builder": build_b76_revetted_ammo_niche},
    {"id": "B77", "slug": "zigzag_trench_traverse_parapet",  "title": "Zig-Zag Trench Traverse Parapet",      "builder": build_b77_zigzag_traverse_parapet},
    {"id": "B78", "slug": "flooded_sump_pit_drain_grate",    "title": "Flooded Sump-Pit Drain Grate",         "builder": build_b78_sump_pit_drain_grate},
    {"id": "B79", "slug": "sandbagged_trench_sniper_nest",   "title": "Sandbagged Trench Sniper Nest",        "builder": build_b79_sandbagged_sniper_nest},
    {"id": "B80", "slug": "corrugated_dugout_entrance_portal","title": "Corrugated Dugout Entrance Portal",   "builder": build_b80_corrugated_dugout_portal},
]


def main() -> None:
    ap = argparse.ArgumentParser(description="Build & render Big-10 Category 8: Trench (B71-B80)")
    ap.add_argument("--round", type=int, default=4, help="Iteration round index (1..8)")
    ap.add_argument("--notes", type=str, default="R4 smooth sloped-glacis berms + B79/B75 overhang drop + upright 20mm Foundry shield")
    args = ap.parse_args()
    run_big10_category_round(
        cat_id="cat08_trench",
        cat_title="Grimdark Frontline Trenches",
        search_term="trench",
        round_idx=args.round,
        source_py_path=Path(__file__),
        specs=CAT08_SPECS,
        notes=args.notes,
    )


if __name__ == "__main__":
    main()
