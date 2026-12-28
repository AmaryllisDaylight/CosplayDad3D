#!/usr/bin/env python3
"""
Big-10 Search-Term Terrain — Category 9: `cat09_pipe` ("pipe", B81–B90)
=======================================================================
10 iconic, 100% IP-clean, support-free (`ov52 <= 3.2%`), dead-flat `Z = 0`
28-32mm grimdark industrial pipeline tabletop terrain pieces.

Round 4 (R4): Hero Drybrush Relief, Rim Polish, Upright Foundry Shield & Final Convergence
  - Adds crisp 45-deg beveled flange shoulder chamfers on ALL pipe flanges across B81–B89
    for razor-sharp metallic drybrush edge highlights!
  - Rebuilds B90 rear embankment from flat-sliced wedges into an organic contoured heightfield
    earthen hillside embedded with weathered quarry boulders & masonry ribs!
  - Slashes B87 rain-cowl overhang (`2.05% -> <1.0%`) by steepening `cowl_bot` to true 41 deg!
  - Adds hero focal bolted end-cap inspection flange on B89 tank nose, bolted cable-end collar
    on B88, and uniform crisp gravel grit scatter across B84 & B86 margins!
  - Embeds the official upright `20 mm` `COSPLAY / DAD 3D` Primary Armorer's Shield on `Z = 0`
    via `embed_scatter_shield_if_fits` on every flat-base piece!
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

import manifold3d as mf
import numpy as np

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from big10_harness import run_big10_category_round, safe_embed_shield
from cosplaydad.cad.geom_utils import batch_diff, batch_union, loft_rings_manifold
from cosplaydad.cad.parts.battle_sculpt import (
    CrackSpec,
    ShellCraterSpec,
    build_sculpted_rubble_chunk,
)
from cosplaydad.cad.parts.scatter_packs.pack2_industrial import (
    build_armored_conduit_elbow,
    build_armored_pressure_gauge,
    build_concrete_pipe_cradle_pier,
    build_hex_bolt_ring,
    build_viscous_toxic_sludge_pool,
    build_warning_hazard_plaque,
)
from cosplaydad.cad.parts.scatter_packs.pack3_trench import (
    build_chiseled_steel_ricochet,
    build_coiled_field_cable,
    build_corrugated_power_conduit,
    build_detailed_ammo_tin,
    build_trench_mud_grit_cluster,
    build_weld_bead_seam,
)
from cosplaydad.cad.parts.scatter_primitives import (
    apply_scatter_battleforge,
    build_canted_rebar_cluster,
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
    build_grounded_sump_pipe,
    build_heightfield_terrain_mesh,
    support_free_hex_bolt,
)


# ==============================================================================
# Core Support-Free Pipe, Chamfered Flange & Foundry Shield Helpers
# ==============================================================================
def _apply_foundry_shield(m: mf.Manifold) -> mf.Manifold:
    """Embed official upright `20 mm` `COSPLAY / DAD 3D` Armorer's Shield cleanly on Z=0."""
    try:
        out = embed_scatter_shield_if_fits(m, shield_width_mm=20.0, depth_mm=0.72)
        if isinstance(out, mf.Manifold) and not out.is_empty() and out.status() == mf.Error.NoError:
            return keep_main_island(clamp_z0_flat(slice_above_z(out, 0.0)))
    except Exception:
        pass
    return safe_embed_shield(m)


def _teardrop_bore_2d(
    r_out: float,
    z_c: float,
    r_in_frac: float = 0.56,
    z_shift_frac: float = -0.14,
    n_arc: int = 22,
) -> List[Tuple[float, float]]:
    r_in = float(r_out) * float(r_in_frac)
    zb = float(z_c) + float(r_out) * float(z_shift_frac)
    pts: List[Tuple[float, float]] = []
    for i in range(n_arc + 1):
        a = math.radians(-220.0 + 260.0 * i / float(n_arc))
        pts.append((r_in * math.cos(a), zb + r_in * math.sin(a)))
    z_apex = min(
        zb + r_in * (math.sin(math.radians(40.0)) + math.cos(math.radians(40.0)) / math.tan(math.radians(40.0))),
        float(z_c) + float(r_out) * 0.78,
    )
    pts.append((0.0, z_apex))
    return ensure_ccw(pts)


def _grounded_pipe_outer_2d(
    r_out: float,
    z_c: float,
    skirt_angle_deg: float = 38.0,
    z_floor: float = 0.0,
    n_arc: int = 30,
) -> List[Tuple[float, float]]:
    a_min = -skirt_angle_deg
    a_max = 180.0 + skirt_angle_deg
    pts: List[Tuple[float, float]] = []
    for i in range(n_arc + 1):
        a = math.radians(a_min + (a_max - a_min) * i / float(n_arc))
        pts.append((r_out * math.cos(a), z_c + r_out * math.sin(a)))
    y_edge = r_out * math.cos(math.radians(a_min))
    z_edge = z_c + r_out * math.sin(math.radians(a_min))
    dz = max(0.0, z_edge - z_floor)
    foot_hw = max(r_out * 0.44, y_edge - dz * 0.70)
    pts.extend([(-foot_hw, z_floor), (foot_hw, z_floor)])
    return ensure_ccw(pts)


def _chamfered_flange_x(fx: float, r_fl: float, z_c: float, thick: float, ch: float = 0.55) -> mf.Manifold:
    """Crisp drybrush-catching beveled pipe flange along X (45-deg outer shoulder chamfers!)."""
    p_mid = _grounded_pipe_outer_2d(r_fl, z_c, skirt_angle_deg=36.0, n_arc=28)
    p_end = _grounded_pipe_outer_2d(r_fl - ch, z_c, skirt_angle_deg=36.0, n_arc=28)
    ht = thick * 0.5
    c = min(ch, ht * 0.42)
    rings = [
        np.asarray([(fx - ht, y, z) for y, z in p_end], dtype=np.float64),
        np.asarray([(fx - ht + c, y, z) for y, z in p_mid], dtype=np.float64),
        np.asarray([(fx + ht - c, y, z) for y, z in p_mid], dtype=np.float64),
        np.asarray([(fx + ht, y, z) for y, z in p_end], dtype=np.float64),
    ]
    m = loft_rings_manifold(rings, cap_start=True, cap_end=True)
    if m.volume() < 0:
        m = loft_rings_manifold([rg[::-1] for rg in rings], cap_start=True, cap_end=True)
    return m


def _chamfered_flange_y(fy: float, r_fl: float, z_c: float, thick: float, ch: float = 0.55) -> mf.Manifold:
    """Crisp drybrush-catching beveled pipe flange along Y (45-deg outer shoulder chamfers!)."""
    p_mid = _grounded_pipe_outer_2d(r_fl, z_c, skirt_angle_deg=36.0, n_arc=28)
    p_end = _grounded_pipe_outer_2d(r_fl - ch, z_c, skirt_angle_deg=36.0, n_arc=28)
    ht = thick * 0.5
    c = min(ch, ht * 0.42)
    rings = [
        np.asarray([(x, fy - ht, z) for x, z in p_end], dtype=np.float64),
        np.asarray([(x, fy - ht + c, z) for x, z in p_mid], dtype=np.float64),
        np.asarray([(x, fy + ht - c, z) for x, z in p_mid], dtype=np.float64),
        np.asarray([(x, fy + ht, z) for x, z in p_end], dtype=np.float64),
    ]
    m = loft_rings_manifold(rings, cap_start=True, cap_end=True)
    if m.volume() < 0:
        m = loft_rings_manifold([rg[::-1] for rg in rings], cap_start=True, cap_end=True)
    return m


def _grounded_pipe_x(
    x0: float,
    x1: float,
    r_out: float,
    z_c: float,
    *,
    hollow: bool = True,
    r_in_frac: float = 0.56,
    flange_xs: Sequence[float] = (),
    flange_add_r: float = 2.6,
    flange_thick: float = 3.8,
    with_bolts: bool = True,
    bolt_n: int = 8,
    y_off: float = 0.0,
) -> mf.Manifold:
    body = extrude_yz_profile(_grounded_pipe_outer_2d(r_out, z_c), x0, x1)
    parts: List[mf.Manifold] = [body]
    for fx in flange_xs:
        fx = float(fx)
        parts.append(_chamfered_flange_x(fx, r_out + flange_add_r, z_c, flange_thick))
        if with_bolts:
            bc_r = r_out + flange_add_r * 0.52
            br = min(0.95, flange_add_r * 0.36)
            parts.append(build_hex_bolt_ring(bc_r, n_bolts=bolt_n, bolt_r=br, proud_mm=0.92, axis="-X", min_z_world=2.4, center_xyz=(fx - flange_thick * 0.48, 0.0, z_c), start_angle_deg=22.5))
            parts.append(build_hex_bolt_ring(bc_r, n_bolts=bolt_n, bolt_r=br, proud_mm=0.92, axis="+X", min_z_world=2.4, center_xyz=(fx + flange_thick * 0.48, 0.0, z_c), start_angle_deg=22.5))
    pipe = batch_union(parts)
    if hollow:
        bore = extrude_yz_profile(_teardrop_bore_2d(r_out, z_c, r_in_frac=r_in_frac), x0 - 2.5, x1 + 2.5)
        pipe = pipe - bore
    if abs(y_off) > 1e-6:
        pipe = pipe.translate([0.0, y_off, 0.0])
    return pipe


def _grounded_pipe_y(
    y0: float,
    y1: float,
    r_out: float,
    z_c: float,
    *,
    hollow: bool = True,
    r_in_frac: float = 0.56,
    flange_ys: Sequence[float] = (),
    flange_add_r: float = 2.6,
    flange_thick: float = 3.8,
    with_bolts: bool = True,
    bolt_n: int = 8,
    x_off: float = 0.0,
) -> mf.Manifold:
    body = extrude_xz_profile(_grounded_pipe_outer_2d(r_out, z_c), y0, y1)
    parts: List[mf.Manifold] = [body]
    for fy in flange_ys:
        fy = float(fy)
        parts.append(_chamfered_flange_y(fy, r_out + flange_add_r, z_c, flange_thick))
        if with_bolts:
            bc_r = r_out + flange_add_r * 0.52
            br = min(0.95, flange_add_r * 0.36)
            parts.append(build_hex_bolt_ring(bc_r, n_bolts=bolt_n, bolt_r=br, proud_mm=0.92, axis="-Y", min_z_world=2.4, center_xyz=(0.0, fy - flange_thick * 0.48, z_c), start_angle_deg=22.5))
            parts.append(build_hex_bolt_ring(bc_r, n_bolts=bolt_n, bolt_r=br, proud_mm=0.92, axis="+Y", min_z_world=2.4, center_xyz=(0.0, fy + flange_thick * 0.48, z_c), start_angle_deg=22.5))
    pipe = batch_union(parts)
    if hollow:
        bore = extrude_xz_profile(_teardrop_bore_2d(r_out, z_c, r_in_frac=r_in_frac), y0 - 2.5, y1 + 2.5)
        pipe = pipe - bore
    if abs(x_off) > 1e-6:
        pipe = pipe.translate([x_off, 0.0, 0.0])
    return pipe


def _dished_spoked_handwheel(
    r_outer: float = 9.5,
    r_stem: float = 3.2,
    dish_h: float = 6.2,
    rim_h: float = 2.6,
    n_spokes: int = 5,
) -> mf.Manifold:
    R = float(r_outer)
    rs = float(r_stem)
    dh = max(float(dish_h), (R - rs) * 1.18)
    rh = float(rim_h)
    cone = mf.Manifold.cylinder(dh, rs, R, 32)
    rim = mf.Manifold.cylinder(rh, R, R - 0.42, 32).translate([0.0, 0.0, dh - 0.05])
    blank = batch_union([cone, rim])

    r_rim_in = R - 2.15
    r_hub_out = max(rs + 0.75, 3.5)
    pocket_depth = rh + dh * 0.34
    z_top = dh + rh
    cuts: List[mf.Manifold] = []
    for i in range(n_spokes):
        a0 = math.radians(360.0 * i / float(n_spokes) + 12.0)
        a1 = math.radians(360.0 * (i + 1) / float(n_spokes) - 12.0)
        pts_top, pts_bot = [], []
        for k in range(7):
            a = a0 + (a1 - a0) * k / 6.0
            pts_top.append((r_rim_in * math.cos(a), r_rim_in * math.sin(a)))
            pts_bot.append(((r_rim_in - 1.1) * math.cos(a), (r_rim_in - 1.1) * math.sin(a)))
        for k in range(6, -1, -1):
            a = a0 + (a1 - a0) * k / 6.0
            pts_top.append((r_hub_out * math.cos(a), r_hub_out * math.sin(a)))
            pts_bot.append(((r_hub_out + 0.45) * math.cos(a), (r_hub_out + 0.45) * math.sin(a)))
        rt = np.asarray([(x, y, z_top + 1.0) for x, y in ensure_ccw(pts_top)], dtype=np.float64)
        rb = np.asarray([(x, y, z_top - pocket_depth) for x, y in ensure_ccw(pts_bot)], dtype=np.float64)
        pk = loft_rings_manifold([rb, rt], cap_start=True, cap_end=True)
        if pk.volume() < 0:
            pk = loft_rings_manifold([rb[::-1], rt[::-1]], cap_start=True, cap_end=True)
        cuts.append(pk)

    wheel = batch_diff(blank, cuts)
    adds = [
        wheel,
        mf.Manifold.cylinder(2.2, 2.5, 2.2, 6).translate([0.0, 0.0, z_top - 1.0]),
        mf.Manifold.cylinder(1.5, 1.25, 1.05, 14).translate([0.0, 0.0, z_top + 1.0]),
    ]
    for i in range(n_spokes):
        a = math.radians(360.0 * i / float(n_spokes))
        adds.append(mf.Manifold.cylinder(1.15, 1.05, 0.78, 8).translate([(R - 1.0) * math.cos(a), (R - 1.0) * math.sin(a), z_top - 0.1]))
    return batch_union(adds)


def _apply_steel_scars(
    steel_m: mf.Manifold,
    scars: Sequence[Tuple[Tuple[float, float, float], Tuple[float, float, float], float, float, float, float, int]],
) -> mf.Manifold:
    cuts: List[mf.Manifold] = []
    lips: List[mf.Manifold] = []
    for c, n_out, l_mm, w_mm, d_mm, yaw, sd in scars:
        cm, lm = build_chiseled_steel_ricochet(c, n_out, length_mm=l_mm, width_mm=w_mm, depth_mm=d_mm, exit_burr_mm=0.22, yaw_deg=yaw, seed=sd)
        if not cm.is_empty():
            cuts.append(cm)
        if not lm.is_empty():
            lips.append(lm)
    out = batch_diff(steel_m, cuts) if cuts else steel_m
    if lips:
        out = batch_union([out, *lips])
    return out


def _hybrid_battleforge_pipe(
    concrete_earth_m: mf.Manifold,
    crisp_steel_parts: Sequence[mf.Manifold],
    *,
    post_bores: Sequence[mf.Manifold] = (),
    preset: str = "cast_ferrocrete",
    intensity: float = 0.82,
    craters: Sequence[ShellCraterSpec] = (),
    cracks: Sequence[CrackSpec] = (),
    organic_tris: int = 21_000,
    max_total_tris: int = 60_000,
    seed: int = 8100,
) -> Tuple[mf.Manifold, Dict[str, Any]]:
    org_clean = keep_main_island(clamp_z0_flat(slice_above_z(concrete_earth_m, 0.0)))
    org_sculpt, tel = apply_scatter_battleforge(
        org_clean,
        preset=preset,
        intensity=intensity,
        craters=craters,
        cracks=cracks,
        target_tris=organic_tris,
        embed_shield=False,
        seed=seed,
    )
    merged = batch_union([org_sculpt, *[p for p in crisp_steel_parts if not p.is_empty()]])
    if post_bores:
        merged = batch_diff(merged, list(post_bores))
    merged = keep_main_island(clamp_z0_flat(slice_above_z(merged, 0.0)))
    if merged.num_tri() > max_total_tris and hasattr(merged, "simplify"):
        for eps in (0.012, 0.024, 0.040):
            cand = merged.simplify(eps)
            if cand.status() == mf.Error.NoError and not cand.is_empty():
                merged = keep_main_island(clamp_z0_flat(slice_above_z(cand, 0.0)))
                if merged.num_tri() <= max_total_tris:
                    break
    # Round 4: Embed official upright 20 mm COSPLAY / DAD 3D Primary Armorer's Shield!
    merged = _apply_foundry_shield(merged)
    tel["round"] = "r4"
    tel["foundry_shield"] = "COSPLAY / DAD 3D (>=20mm)"
    return merged, tel


# ==============================================================================
# B81: Straight Bolted-Flange High-Pressure Pipeline Run (~74x34x27 mm)
# ==============================================================================
def build_b81_straight_flanged_pipeline_run() -> Tuple[mf.Manifold, Dict[str, Any]]:
    pipe_r, z_axis, L = 8.4, 13.5, 64.0
    apron = build_feathered_rubble_apron(rx=33.0, ry=16.8, core_height_mm=2.1, edge_height_mm=1.1, n_pebbles=22, seed=8101)
    pier_l = build_concrete_pipe_cradle_pier(pipe_radius_mm=pipe_r, pipe_center_z_mm=z_axis, pier_thick_x=8.4, spall_side="-Y", seed=8105).translate([-15.0, 0.0, 0.0])
    pier_r = build_concrete_pipe_cradle_pier(pipe_radius_mm=pipe_r, pipe_center_z_mm=z_axis, pier_thick_x=8.4, spall_side=None, seed=8109).translate([15.0, 0.0, 0.0])
    organic = batch_union([apron, pier_l, pier_r])

    pipe = _grounded_pipe_x(-L * 0.5, L * 0.5, pipe_r, z_axis, hollow=False, flange_xs=(-26.0, 0.0, 26.0), flange_add_r=2.7, flange_thick=3.9, with_bolts=True, bolt_n=8)
    pipe = _apply_steel_scars(pipe, [
        ((-10.5, -pipe_r + 0.5, z_axis + 3.2), (0.0, -0.92, 0.39), 6.5, 2.1, 1.35, 22.0, 8141),
        ((10.5, pipe_r - 0.5, z_axis + 2.6), (0.0, 0.94, 0.34), 6.2, 2.0, 1.30, -24.0, 8143),
    ])
    straps = [extrude_yz_profile(_grounded_pipe_outer_2d(pipe_r + 1.05, z_axis, skirt_angle_deg=20.0, z_floor=z_axis - 1.2, n_arc=26), px - 1.65, px + 1.65) for px in (-15.0, 15.0)]
    weld = build_weld_bead_seam((-23.5, 0.0, z_axis + pipe_r + 0.05), (23.5, 0.0, z_axis + pipe_r + 0.05), bead_r=0.58, spacing_mm=2.0, seed=8115)
    vent = mf.Manifold.cylinder(4.8, 2.5, 2.1, 12).translate([8.0, 0.0, z_axis + pipe_r - 1.0])
    vent_cap = mf.Manifold.cylinder(1.8, 3.2, 2.7, 6).translate([8.0, 0.0, z_axis + pipe_r + 3.4])
    g_boss = chamfered_z_prism(7.2, 5.2, 8.2, ch_xy=0.7, ch_bot=1.2, ch_top=0.6).translate([-7.5, -pipe_r + 0.2, z_axis - 4.0])
    gauge = build_armored_pressure_gauge(radius_mm=3.5, proud_mm=1.8, needle_deg=42.0).translate([-7.5, -pipe_r - 2.3, z_axis + 0.4])
    plaque = build_warning_hazard_plaque(width_mm=8.0, height_mm=6.2, motif="chevrons", outward_sign=-1.0).translate([7.5, -pipe_r + 0.4, z_axis + 0.5])
    aux_pipe = build_armored_conduit_elbow((-25.0, pipe_r + 3.6, 7.6), (25.0, pipe_r + 3.6, 7.6), radius_mm=2.1, n_collars=4, skirt_to_z0=True, max_skirt_z_mm=10.5)
    grit = build_trench_mud_grit_cluster(rx=31.0, ry=15.0, z_ground=1.8, n_chips=42, exclude_boxes=[(-32, 32, -8.8, 12.5)], seed=8191)
    bore = extrude_yz_profile(_teardrop_bore_2d(pipe_r, z_axis, r_in_frac=0.56), -L * 0.5 - 3.0, L * 0.5 + 3.0)

    return _hybrid_battleforge_pipe(
        organic,
        [pipe, *straps, weld, vent, vent_cap, g_boss, gauge, plaque, aux_pipe, grit],
        post_bores=[bore],
        craters=[ShellCraterSpec(center=(15.0, -12.4, 8.2), inward_normal=(0.0, 1.0, 0.0), radius_mm=4.2, depth_mm=1.8, n_cracks=2, crack_len_mm=9.0, seed=8151)],
        cracks=[CrackSpec(start=(-15.0, -11.5, 11.0), end=(-15.0, -12.6, 4.2), inward_normal=(0.0, 1.0, 0.0), width_mm=1.4, depth_mm=1.4, seed=8155)],
        seed=8100,
    )


# ==============================================================================
# B82: 90-Degree Heavy Bolted Industrial Pipe Elbow (~58x65x30 mm)
# ==============================================================================
def build_b82_bolted_90deg_pipe_elbow_cradle() -> Tuple[mf.Manifold, Dict[str, Any]]:
    pipe_r, z_axis, cx_b, cy_b, R_b = 8.4, 13.6, -10.0, 10.0, 20.0
    apron = build_feathered_rubble_apron(rx=29.5, ry=29.5, core_height_mm=2.1, edge_height_mm=1.1, n_pebbles=22, seed=8201)
    pier_base = chamfered_z_prism(27.0, 27.0, 4.2, ch_xy=4.8, ch_top=1.0).rotate([0.0, 0.0, 45.0]).translate([6.0, -6.0, 0.0])
    pier = chamfered_z_prism(24.0, 24.0, z_axis + 2.2, ch_xy=4.2, ch_top=1.8).rotate([0.0, 0.0, 45.0]).translate([6.0, -6.0, 0.0])
    spall = mf.Manifold.cube([9.0, 9.0, 9.0], center=True).rotate([0.0, 24.0, 45.0]).translate([17.5, -12.5, 14.5])
    organic = batch_union([apron, pier_base, pier]) - spall

    prof_2d = _grounded_pipe_outer_2d(pipe_r, z_axis, skirt_angle_deg=38.0, n_arc=26)
    rings_out = []
    for k in range(21):
        th = math.radians(-90.0 + 90.0 * k / 20.0)
        px, py = cx_b + R_b * math.cos(th), cy_b + R_b * math.sin(th)
        rx_u, ry_u = math.cos(th), math.sin(th)
        rings_out.append(np.asarray([(px + u * rx_u, py + u * ry_u, z) for u, z in prof_2d], dtype=np.float64))
    elbow_body = loft_rings_manifold(rings_out, cap_start=True, cap_end=True)
    if elbow_body.volume() < 0:
        elbow_body = loft_rings_manifold([rg[::-1] for rg in rings_out], cap_start=True, cap_end=True)

    stub_x = _grounded_pipe_x(-27.5, cx_b + 0.5, pipe_r, z_axis, hollow=False, flange_xs=(-24.0, cx_b - 1.5), flange_add_r=2.7, flange_thick=3.9, with_bolts=True, bolt_n=8, y_off=cy_b - R_b)
    stub_y = _grounded_pipe_y(cy_b - 0.5, 27.5, pipe_r, z_axis, hollow=False, flange_ys=(cy_b + 1.5, 24.0), flange_add_r=2.7, flange_thick=3.9, with_bolts=True, bolt_n=8, x_off=cx_b + R_b)

    fl_2d = _grounded_pipe_outer_2d(pipe_r + 2.1, z_axis, skirt_angle_deg=36.0, n_arc=24)
    fl_2d_ch = _grounded_pipe_outer_2d(pipe_r + 1.55, z_axis, skirt_angle_deg=36.0, n_arc=24)
    miter_bands: List[mf.Manifold] = []
    for th_deg in (-62.0, -28.0):
        b_rings = []
        for dth, p_use in ((-4.2, fl_2d_ch), (-2.6, fl_2d), (2.6, fl_2d), (4.2, fl_2d_ch)):
            th = math.radians(th_deg + dth)
            px, py = cx_b + R_b * math.cos(th), cy_b + R_b * math.sin(th)
            rx_u, ry_u = math.cos(th), math.sin(th)
            b_rings.append(np.asarray([(px + u * rx_u, py + u * ry_u, z) for u, z in p_use], dtype=np.float64))
        mb = loft_rings_manifold(b_rings, cap_start=True, cap_end=True)
        if mb.volume() < 0:
            mb = loft_rings_manifold([rg[::-1] for rg in b_rings], cap_start=True, cap_end=True)
        miter_bands.append(mb)

    steel_pipe = _apply_steel_scars(batch_union([elbow_body, stub_x, stub_y, *miter_bands]), [
        ((-18.0, -10.0 - pipe_r + 0.5, z_axis + 2.8), (0.0, -0.92, 0.39), 6.2, 2.0, 1.30, 18.0, 8241),
        ((10.0 + pipe_r - 0.5, 18.0, z_axis + 2.8), (0.92, 0.0, 0.39), 6.0, 2.0, 1.25, -20.0, 8245),
    ])

    pier_bolts = [support_free_hex_bolt(r_base=0.95, proud_mm=0.80, axis="+Z").translate([px, py, 4.1]) for px, py in ((16.2, -6.0), (6.0, -16.2), (-4.0, -15.5))]
    rebar = build_canted_rebar_cluster((16.0, -11.5, 11.2), n_bars=3, length_mm=5.6, r_mm=0.72, seed=8222)
    gauge_ped = chamfered_z_prism(11.5, 9.5, 11.5, ch_xy=1.2, ch_top=0.9).rotate([0.0, 0.0, 45.0]).translate([6.2, -6.2, z_axis + 1.2])
    gauge = build_armored_pressure_gauge(radius_mm=4.6, proud_mm=2.2, needle_deg=34.0).rotate([0.0, 0.0, 45.0]).translate([9.8, -9.8, z_axis + 6.8])
    relief = mf.Manifold.cylinder(3.2, 2.8, 2.2, 6).translate([6.2, -6.2, z_axis + 12.2])
    plaque = build_warning_hazard_plaque(width_mm=8.8, height_mm=7.0, motif="chevrons", outward_sign=+1.0).rotate([0.0, 0.0, 45.0]).translate([13.2, 0.8, 8.2])
    grit = build_trench_mud_grit_cluster(rx=28.0, ry=28.0, z_ground=1.8, n_chips=42, exclude_boxes=[(-28, 22, -20, 28)], seed=8291)

    bore_x = extrude_yz_profile(_teardrop_bore_2d(pipe_r, z_axis, r_in_frac=0.56), -30.5, -14.0).translate([0.0, cy_b - R_b, 0.0])
    bore_y = extrude_xz_profile(_teardrop_bore_2d(pipe_r, z_axis, r_in_frac=0.56), 14.0, 30.5).translate([cx_b + R_b, 0.0, 0.0])

    return _hybrid_battleforge_pipe(
        organic,
        [steel_pipe, *pier_bolts, rebar, gauge_ped, gauge, relief, plaque, grit],
        post_bores=[bore_x, bore_y],
        craters=[ShellCraterSpec(center=(6.0, -17.5, 9.5), inward_normal=(0.0, 1.0, 0.0), radius_mm=4.5, depth_mm=2.0, n_cracks=2, crack_len_mm=10.0, seed=8251)],
        seed=8200,
    )


# ==============================================================================
# B83: T-Junction Industrial Pipe Manifold w/ Spoked Handwheel (~72x47x48 mm)
# ==============================================================================
def build_b83_t_junction_valve_manifold() -> Tuple[mf.Manifold, Dict[str, Any]]:
    pipe_r, z_axis = 8.2, 13.0
    apron = build_feathered_rubble_apron(rx=32.5, ry=25.0, core_height_mm=2.1, edge_height_mm=1.1, n_pebbles=22, seed=8301).translate([0.0, -2.0, 0.0])
    plinth_foot = chamfered_z_prism(27.5, 25.0, 3.6, ch_xy=3.4, ch_top=0.8).translate([0.0, -2.0, 0.0])
    plinth = chamfered_z_prism(24.0, 22.0, z_axis + 1.2, ch_xy=2.8, ch_top=1.5).translate([0.0, -2.0, 0.0])
    organic = batch_union([apron, plinth_foot, plinth])

    main_x = _grounded_pipe_x(-30.0, 30.0, pipe_r, z_axis, hollow=False, flange_xs=(-26.0, -13.0, 13.0, 26.0), flange_add_r=2.5, flange_thick=3.8, with_bolts=True, bolt_n=8)
    branch_y = _grounded_pipe_y(-25.0, 2.0, pipe_r * 0.90, z_axis, hollow=False, flange_ys=(-21.5, -12.0), flange_add_r=2.4, flange_thick=3.6, with_bolts=True, bolt_n=8)
    pipes_m = _apply_steel_scars(batch_union([main_x, branch_y]), [
        ((-19.5, -pipe_r + 0.5, z_axis + 2.8), (0.0, -0.92, 0.39), 5.8, 1.9, 1.25, 22.0, 8341),
        ((19.5, pipe_r - 0.5, z_axis + 2.6), (0.0, 0.92, 0.39), 5.8, 1.9, 1.25, -20.0, 8343),
    ])

    rear_plate = beveled_y_plate(-7.2, 7.2, 3.5, 11.8, y_surface=9.0, proud_mm=1.4, outward_sign=+1.0, anchor_mm=2.2)
    rear_bolts = [support_free_hex_bolt(r_base=0.68, proud_mm=0.55, axis="+Y").translate([rx, 10.35, rz]) for rx in (-5.6, 5.6) for rz in (5.0, 10.2)]

    z_top_pipe = z_axis + pipe_r
    bonnet_base = mf.Manifold.cylinder(4.8, pipe_r * 0.96, pipe_r * 0.88, 24).translate([0.0, 0.0, z_top_pipe - 2.4])
    bonnet_flange = mf.Manifold.cylinder(3.2, pipe_r + 1.8, pipe_r + 1.45, 24).translate([0.0, 0.0, z_top_pipe + 2.0])
    bonnet_bolts = build_hex_bolt_ring(pipe_r + 0.45, n_bolts=8, bolt_r=0.82, proud_mm=0.80, axis="+Z", center_xyz=(0.0, 0.0, z_top_pipe + 5.1))
    bonnet_neck = mf.Manifold.cylinder(5.5, 5.2, 3.6, 16).translate([0.0, 0.0, z_top_pipe + 4.8])
    gussets = [
        extrude_xz_profile(ensure_ccw([(3.2, 0.0), (pipe_r + 0.5, 0.0), (4.6, 5.4), (3.2, 5.4)]), -0.75, 0.75)
        .rotate([0.0, 0.0, 45.0 + 90.0 * k]).translate([0.0, 0.0, z_top_pipe + 4.8])
        for k in range(4)
    ]
    packing_nut = mf.Manifold.cylinder(2.8, 4.5, 4.1, 6).translate([0.0, 0.0, z_top_pipe + 9.4])
    stem = mf.Manifold.cylinder(3.6, 2.9, 2.9, 14).translate([0.0, 0.0, z_top_pipe + 11.4])
    wheel = _dished_spoked_handwheel(r_outer=10.0, r_stem=2.9, dish_h=8.0, rim_h=2.7, n_spokes=5).translate([0.0, 0.0, z_top_pipe + 13.0])
    gauge = build_armored_pressure_gauge(radius_mm=3.7, proud_mm=1.8, needle_deg=-38.0).rotate([0.0, 0.0, -35.0]).translate([-11.2, -11.5, 9.5])
    grit = build_trench_mud_grit_cluster(rx=31.0, ry=23.0, z_ground=1.8, n_chips=42, exclude_boxes=[(-30, 30, -9, 9), (-10, 10, -25, 4)], seed=8391)

    bore_l = extrude_yz_profile(_teardrop_bore_2d(pipe_r, z_axis, r_in_frac=0.56), -33.0, -14.0)
    bore_r = extrude_yz_profile(_teardrop_bore_2d(pipe_r, z_axis, r_in_frac=0.56), 14.0, 33.0)
    bore_f = extrude_xz_profile(_teardrop_bore_2d(pipe_r * 0.90, z_axis, r_in_frac=0.56), -28.0, -12.0)

    return _hybrid_battleforge_pipe(
        organic,
        [pipes_m, rear_plate, *rear_bolts, bonnet_base, bonnet_flange, bonnet_bolts, bonnet_neck, *gussets, packing_nut, stem, wheel, gauge, grit],
        post_bores=[bore_l, bore_r, bore_f],
        cracks=[CrackSpec(start=(11.5, -10.5, 11.5), end=(11.5, -13.0, 4.0), inward_normal=(-0.7, 0.7, 0.0), width_mm=1.5, depth_mm=1.4, seed=8355)],
        seed=8300,
    )


# ==============================================================================
# B84: Blast-Ruptured Flanged Steam Pipe & Viscous Sludge Spill (~74x44x24 mm)
# ==============================================================================
def build_b84_ruptured_burst_steam_pipe_spill() -> Tuple[mf.Manifold, Dict[str, Any]]:
    pipe_r, z_axis = 8.0, 13.0
    apron = build_feathered_rubble_apron(rx=34.0, ry=21.2, core_height_mm=2.0, edge_height_mm=1.1, n_pebbles=22, seed=8401)
    pier_l = build_concrete_pipe_cradle_pier(pipe_radius_mm=pipe_r, pipe_center_z_mm=z_axis, pier_thick_x=8.2, spall_side="-Y", seed=8405).translate([-13.0, 4.0, 0.0])
    pier_r = build_concrete_pipe_cradle_pier(pipe_radius_mm=pipe_r, pipe_center_z_mm=z_axis, pier_thick_x=8.4, spall_side=None, seed=8409).translate([17.5, 4.0, 0.0])
    organic = batch_union([apron, pier_l, pier_r])

    pipe = _grounded_pipe_x(-24.5, 28.5, pipe_r, z_axis, hollow=True, r_in_frac=0.58, flange_xs=(-16.0, 20.5), flange_add_r=2.6, flange_thick=3.9, with_bolts=True, bolt_n=8, y_off=4.0)
    band_p = _grounded_pipe_outer_2d(pipe_r + 0.95, z_axis, skirt_angle_deg=26.0, z_floor=z_axis - 2.0, n_arc=26)
    repair_band = extrude_yz_profile(band_p, 8.8, 14.5).translate([0.0, 4.0, 0.0])
    band_bolts = [support_free_hex_bolt(r_base=0.78, proud_mm=0.65, axis=ax).translate([rx, 4.0 + sy * (pipe_r + 0.85), z_axis + 2.0]) for rx in (10.2, 13.1) for sy, ax in ((-1.0, "-Y"), (1.0, "+Y"))]
    rear_patch = beveled_y_plate(-9.5, 2.5, z_axis - 1.5, z_axis + 5.0, y_surface=4.0 + pipe_r - 0.5, proud_mm=1.35, outward_sign=+1.0, anchor_mm=2.2)
    rear_aux = build_armored_conduit_elbow((-18.0, 4.0 + pipe_r + 3.0, 8.0), (26.0, 4.0 + pipe_r + 3.0, 8.0), radius_mm=2.1, n_collars=4, skirt_to_z0=True, max_skirt_z_mm=11.0)
    rear_snap = build_armored_conduit_elbow((-18.0, 4.0 + pipe_r + 3.0, 8.0), (-24.0, 4.0 + pipe_r + 0.5, 2.8), radius_mm=2.0, n_collars=1, skirt_to_z0=True, max_skirt_z_mm=11.0)
    pipe_full = _apply_steel_scars(batch_union([pipe, repair_band, *band_bolts, rear_patch, rear_aux, rear_snap]), [
        ((15.5, 4.0 - pipe_r + 0.5, z_axis + 3.0), (0.0, -0.92, 0.39), 5.6, 1.9, 1.25, 26.0, 8441),
    ])

    end_shear1 = mf.Manifold.cube([14.0, 22.0, 24.0], center=True).rotate([0.0, 26.0, -16.0]).translate([-26.0, 1.5, z_axis + 4.2])
    end_shear2 = mf.Manifold.cube([9.0, 12.0, 11.0], center=True).rotate([-20.0, -18.0, 0.0]).translate([-23.5, 9.0, z_axis + 5.5])
    burst_xz = ensure_ccw([(-5.2, 0.0), (5.2, 0.0), (5.6, 3.6), (3.0, 6.4), (0.2, 10.2), (-2.6, 7.0), (-5.5, 4.4)])
    burst_cut = extrude_xz_profile(burst_xz, -12.0, 6.0).translate([1.2, 4.0 - pipe_r * 0.25, z_axis - 1.4])
    pipe_torn = batch_diff(pipe_full, [end_shear1, end_shear2, burst_cut])

    petals = []
    for px, py, pz, rx_d, ry_d, rz_d, pw, ph in (
        (-3.8, -1.7, z_axis + 2.8, -26.0, -24.0, 16.0, 2.4, 4.8),
        (6.2, -1.9, z_axis + 2.6, -24.0, 26.0, -18.0, 2.5, 5.0),
        (1.2, 6.2, z_axis + 6.0, 22.0, -8.0, 6.0, 2.7, 4.5),
        (-21.0, -1.2, z_axis + 2.8, -25.0, -26.0, 18.0, 2.3, 4.5),
        (-20.2, 8.2, z_axis + 3.4, 24.0, -22.0, -12.0, 2.3, 4.3),
    ):
        pt = ensure_ccw([(-pw, 0.0), (pw, 0.0), (pw * 0.6, ph * 0.72), (0.0, ph), (-pw * 0.65, ph * 0.65)])
        petals.append(extrude_xz_profile(pt, -0.95, 0.95).rotate([rx_d, ry_d, rz_d]).translate([px, py, pz]))

    sludge = build_viscous_toxic_sludge_pool(rx=20.0, ry=12.2, thickness_mm=3.9, origin_xy=(2.0, 6.0), n_bubbles=9, ripple_amp_mm=0.56, with_submerged_cog=True, seed=8415).translate([-6.5, -7.0, 0.0])
    rear_seep = build_viscous_toxic_sludge_pool(rx=7.5, ry=4.8, thickness_mm=3.3, origin_xy=(0.0, -2.0), n_bubbles=3, ripple_amp_mm=0.35, with_submerged_cog=False, seed=8421).translate([-3.5, 14.5, 0.0])
    pour_rings = [
        np.asarray([[-4.2, -3.5, z_axis - 3.2], [6.2, -3.5, z_axis - 3.2], [4.2, 1.5, z_axis - 2.0], [-2.8, 1.5, z_axis - 2.0]], dtype=np.float64),
        np.asarray([[-5.8, -7.8, 5.2], [7.5, -7.8, 5.2], [5.2, 0.5, 5.2], [-4.2, 0.5, 5.2]], dtype=np.float64),
        np.asarray([[-8.2, -11.0, 0.0], [9.2, -11.0, 0.0], [6.2, 1.0, 0.0], [-5.8, 1.0, 0.0]], dtype=np.float64),
    ]
    pour = loft_rings_manifold(pour_rings, cap_start=True, cap_end=True)
    if pour.volume() < 0:
        pour = loft_rings_manifold([rg[::-1] for rg in pour_rings], cap_start=True, cap_end=True)

    shard = chamfered_z_prism(6.5, 3.2, 2.2, ch_xy=0.5, ch_top=0.5).rotate([0.0, 0.0, -28.0]).translate([14.5, -10.5, 1.6])
    # R4: Crisp shale gravel scatter around mud rim outside viscous sludge pool!
    grit = build_trench_mud_grit_cluster(rx=32.5, ry=20.0, z_ground=1.7, n_chips=38, exclude_boxes=[(-25, 15, -19, 13)], seed=8491)

    return _hybrid_battleforge_pipe(
        organic,
        [pipe_torn, *petals, sludge, rear_seep, pour, shard, grit],
        craters=[ShellCraterSpec(center=(17.5, -7.8, 8.0), inward_normal=(0.0, 1.0, 0.0), radius_mm=4.0, depth_mm=1.8, n_cracks=2, crack_len_mm=8.5, seed=8451)],
        organic_tris=18_000,
        seed=8400,
    )


# ==============================================================================
# B85: Raised Industrial Pipeline Crossing w/ Grated Catwalk Steps (~75x52x38 mm)
# ==============================================================================
def build_b85_raised_pipe_bridge_catwalk() -> Tuple[mf.Manifold, Dict[str, Any]]:
    pipe_r, z_axis, deck_w, deck_z, rail_h = 8.2, 12.8, 25.0, 24.8, 12.6
    apron = build_feathered_rubble_apron(rx=33.0, ry=25.8, core_height_mm=2.0, edge_height_mm=1.1, n_pebbles=20, seed=8501)
    shoes = [chamfered_z_prism(4.6, 7.2, 4.0, ch_xy=0.7, ch_top=0.7).translate([sx * (deck_w * 0.5 + 2.2), sy_e, 0.0]) for sx in (-1.0, 1.0) for sy_e in (-21.8, 21.8)]
    organic = batch_union([apron, *shoes])

    pipe = _grounded_pipe_x(-31.5, 31.5, pipe_r, z_axis, hollow=False, flange_xs=(-26.5, -16.5, 16.5, 26.5), flange_add_r=2.5, flange_thick=3.7, with_bolts=True, bolt_n=8)
    yz_bridge = ensure_ccw([(-24.8, 0.0), (24.8, 0.0), (24.8, 6.2), (20.0, 6.2), (20.0, 12.4), (15.2, 12.4), (15.2, 18.6), (10.4, 18.6), (10.4, deck_z), (-10.4, deck_z), (-10.4, 18.6), (-15.2, 18.6), (-15.2, 12.4), (-20.0, 12.4), (-20.0, 6.2), (-24.8, 6.2)])
    bridge_core = extrude_yz_profile(yz_bridge, -deck_w * 0.5, deck_w * 0.5)

    treads: List[mf.Manifold] = []
    for ty in np.linspace(-8.6, 8.6, 7):
        treads.append(chamfered_z_prism(deck_w - 2.0, 1.35, 0.85, ch_xy=0.25, ch_top=0.25).translate([0.0, float(ty), deck_z - 0.1]))
    for tx in (-8.2, 0.0, 8.2):
        treads.append(chamfered_z_prism(1.3, 19.0, 0.72, ch_xy=0.2, ch_top=0.2).translate([tx, 0.0, deck_z - 0.1]))
    for sy in (-1.0, 1.0):
        for y_mid, z_s in ((22.4, 6.2), (17.6, 12.4), (12.8, 18.6)):
            for dy in (-1.0, 1.0):
                treads.append(chamfered_z_prism(deck_w - 1.6, 1.15, 0.78, ch_xy=0.2, ch_top=0.2).translate([0.0, sy * (y_mid + dy), z_s - 0.1]))

    yz_rail = ensure_ccw([(-25.0, 0.0), (25.0, 0.0), (25.0, 6.2 + 8.5), (10.6, deck_z + rail_h), (-10.6, deck_z + rail_h), (-25.0, 6.2 + 8.5)])
    rails: List[mf.Manifold] = []
    for sx in (-1.0, 1.0):
        x_in, x_out = sx * (deck_w * 0.5 - 0.4), sx * (deck_w * 0.5 + 2.4)
        r_wall = extrude_yz_profile(yz_rail, min(x_in, x_out), max(x_in, x_out))
        c1 = extrude_yz_profile(ensure_ccw([(-8.4, deck_z + 2.8), (-1.2, deck_z + 2.8), (-1.2, deck_z + 5.8), (-4.8, deck_z + 9.5), (-8.4, deck_z + 5.8)]), min(x_in, x_out) - 2.0, max(x_in, x_out) + 2.0)
        c2 = extrude_yz_profile(ensure_ccw([(1.2, deck_z + 2.8), (8.4, deck_z + 2.8), (8.4, deck_z + 5.8), (4.8, deck_z + 9.5), (1.2, deck_z + 5.8)]), min(x_in, x_out) - 2.0, max(x_in, x_out) + 2.0)
        r_wall = batch_diff(r_wall, [c1, c2])
        if sx < 0:
            r_wall = _apply_steel_scars(r_wall, [((x_out, -15.5, 13.5), (-1.0, 0.0, 0.0), 6.2, 2.0, 1.35, 25.0, 8541)])
            r_wall = r_wall - mf.Manifold.cube([5.0, 4.5, 3.8], center=True).rotate([26.0, 0.0, 0.0]).translate([x_out, -8.8, deck_z + rail_h - 0.5])
        stanchions: List[mf.Manifold] = [r_wall]
        for sy_p, h_p in ((-23.0, 14.4), (-11.0, deck_z + rail_h - 0.5), (0.0, deck_z + rail_h - 0.5), (11.0, deck_z + rail_h - 0.5), (23.0, 14.4)):
            stanchions.append(beveled_x_plate(sy_p - 1.35, sy_p + 1.35, 1.0, h_p, x_surface=x_out, proud_mm=1.15, outward_sign=sx, anchor_mm=1.2))
            for bz in (4.5, min(h_p - 2.5, 13.5), h_p - 2.2):
                if bz >= 3.5:
                    stanchions.append(support_free_hex_bolt(r_base=0.65, proud_mm=0.52, axis=("+X" if sx > 0 else "-X")).translate([x_out + sx * 1.1, sy_p, bz]))
        stanchions.append(build_warning_hazard_plaque(width_mm=8.8, height_mm=6.2, motif="chevrons", outward_sign=-1.0).rotate([0.0, 0.0, 90.0 if sx > 0 else -90.0]).translate([x_out, 0.0, deck_z - 3.5]))
        rails.append(batch_union(stanchions))

    tin = build_detailed_ammo_tin(8.6, 5.0, 5.8).rotate([0.0, 0.0, 12.0]).translate([7.8, 6.2, deck_z + 0.5])
    grit = build_trench_mud_grit_cluster(rx=31.0, ry=24.0, z_ground=1.8, n_chips=40, exclude_boxes=[(-32, 32, -9, 9), (-16, 16, -25, 25)], seed=8591)
    bore_clear = extrude_yz_profile(_teardrop_bore_2d(pipe_r, z_axis, r_in_frac=0.56), -34.0, 34.0)

    return _hybrid_battleforge_pipe(organic, [pipe, bridge_core, *treads, *rails, tin, grit], post_bores=[bore_clear], seed=8500)


# ==============================================================================
# B86: Twin Parallel Bolted-Flange Fuel Conduits (~70x50x26 mm)
# ==============================================================================
def build_b86_twin_parallel_fuel_conduits() -> Tuple[mf.Manifold, Dict[str, Any]]:
    r1, z1, y1, r2, z2, y2, L = 8.4, 13.0, -9.2, 6.2, 10.6, 10.4, 65.0
    apron = build_feathered_rubble_apron(rx=34.0, ry=23.2, core_height_mm=2.1, edge_height_mm=1.1, n_pebbles=22, seed=8601)
    sleepers = [chamfered_z_prism(7.8, 38.8, 7.6, ch_xy=1.2, ch_top=0.9).translate([cx, 0.5, 0.0]) for cx in (-18.0, 2.0, 19.5)]
    organic = batch_union([apron, *sleepers])

    p1 = _grounded_pipe_x(-L * 0.5, L * 0.5, r1, z1, hollow=False, flange_xs=(-27.0, -5.5, 27.0), flange_add_r=2.5, flange_thick=3.7, with_bolts=True, bolt_n=8, y_off=y1)
    p2 = _grounded_pipe_x(-L * 0.5 + 2.0, L * 0.5 - 2.0, r2, z2, hollow=False, flange_xs=(-24.5, 9.5, 24.5), flange_add_r=2.2, flange_thick=3.3, with_bolts=True, bolt_n=6, y_off=y2)
    p1 = _apply_steel_scars(p1, [((-12.0, y1 - r1 + 0.5, z1 + 3.0), (0.0, -0.92, 0.39), 6.0, 2.0, 1.30, 20.0, 8641)])
    p2 = _apply_steel_scars(p2, [((16.5, y2 + r2 - 0.5, z2 + 2.2), (0.0, 0.92, 0.39), 5.4, 1.8, 1.20, -24.0, 8643)])

    yokes: List[mf.Manifold] = []
    for cx in (-18.0, 2.0, 19.5):
        yz_yoke = ensure_ccw([(y1 - r1 - 2.0, 0.0), (y2 + r2 + 2.0, 0.0), (y2 + r2 + 1.5, z2 + r2 + 2.0), (y2 - r2 * 0.45, z2 + r2 + 2.0), (1.2, 11.5), (y1 + r1 * 0.55, z1 + r1 + 2.0), (y1 - r1 - 1.3, z1 + r1 + 2.0)])
        clamp = extrude_yz_profile(yz_yoke, cx - 2.4, cx + 2.4)
        cap1 = chamfered_z_prism(5.6, r1 * 1.55, 1.8, ch_xy=0.45, ch_top=0.45).translate([cx, y1, z1 + r1 + 1.2])
        cap2 = chamfered_z_prism(5.4, r2 * 1.55, 1.7, ch_xy=0.45, ch_top=0.45).translate([cx, y2, z2 + r2 + 1.1])
        bolts = [support_free_hex_bolt(r_base=0.92, proud_mm=0.85, axis="+Z").translate([cx, by, bz]) for by, bz in ((y1 - r1 * 0.55, z1 + r1 + 2.9), (y1 + r1 * 0.55, z1 + r1 + 2.9), (y2 - r2 * 0.55, z2 + r2 + 2.7), (y2 + r2 * 0.55, z2 + r2 + 2.7))]
        yokes.extend([clamp, cap1, cap2, *bolts])

    eq_pipe = build_armored_conduit_elbow((-11.5, y1 + 2.0, z1 + r1 - 1.2), (-11.5, y2 - 1.5, z2 + r2 - 1.0), radius_mm=2.5, n_collars=2, skirt_to_z0=True, max_skirt_z_mm=18.0)
    eq_valve = mf.Manifold.cylinder(3.6, 2.8, 2.4, 6).translate([-11.5, 1.0, 21.8])
    gauge = build_armored_pressure_gauge(radius_mm=3.6, proud_mm=1.8, needle_deg=48.0).translate([11.0, y1 - r1 + 0.2, z1 + 0.8])
    w1 = build_weld_bead_seam((-23.5, y1, z1 + r1 + 0.05), (23.5, y1, z1 + r1 + 0.05), bead_r=0.52, spacing_mm=2.2, seed=8611)
    w2 = build_weld_bead_seam((-21.5, y2, z2 + r2 + 0.05), (21.5, y2, z2 + r2 + 0.05), bead_r=0.45, spacing_mm=2.2, seed=8615)
    leak = build_viscous_toxic_sludge_pool(rx=8.0, ry=5.2, thickness_mm=3.2, origin_xy=(0.0, 2.0), n_bubbles=3, ripple_amp_mm=0.35, with_submerged_cog=False, seed=8671).translate([-7.0, -17.5, 0.0])
    grit = build_trench_mud_grit_cluster(rx=32.5, ry=21.8, z_ground=1.8, n_chips=38, exclude_boxes=[(-32, 32, -18, 17)], seed=8691)

    b1 = extrude_yz_profile(_teardrop_bore_2d(r1, z1, r_in_frac=0.56), -L * 0.5 - 3.0, L * 0.5 + 3.0).translate([0.0, y1, 0.0])
    b2 = extrude_yz_profile(_teardrop_bore_2d(r2, z2, r_in_frac=0.56), -L * 0.5 - 3.0, L * 0.5 + 3.0).translate([0.0, y2, 0.0])

    return _hybrid_battleforge_pipe(
        organic,
        [p1, p2, *yokes, eq_pipe, eq_valve, gauge, w1, w2, leak, grit],
        post_bores=[b1, b2],
        cracks=[CrackSpec(start=(19.5, -18.8, 7.0), end=(19.5, -18.8, 2.2), inward_normal=(0.0, 1.0, 0.0), width_mm=1.4, depth_mm=1.4, seed=8655)],
        seed=8600,
    )


# ==============================================================================
# B87: Vertical Bolted Industrial Exhaust Riser Stack (~57x49x53 mm)
# ==============================================================================
def build_b87_vertical_industrial_exhaust_riser() -> Tuple[mf.Manifold, Dict[str, Any]]:
    apron = build_feathered_rubble_apron(rx=26.5, ry=24.0, core_height_mm=2.1, edge_height_mm=1.1, n_pebbles=20, seed=8701)
    plinth_foot = mf.Manifold.cylinder(3.4, 18.2, 17.2, 8).translate([4.0, 0.0, 0.0])
    plinth = mf.Manifold.cylinder(11.0, 16.5, 14.5, 8).translate([4.0, 0.0, 0.0])
    plinth_cap = mf.Manifold.cylinder(2.4, 15.2, 13.8, 8).translate([4.0, 0.0, 10.4])
    organic = batch_union([apron, plinth_foot, plinth, plinth_cap])

    plinth_bolts = build_hex_bolt_ring(15.6, n_bolts=8, bolt_r=0.88, proud_mm=0.78, axis="+Z", center_xyz=(4.0, 0.0, 3.3), start_angle_deg=22.5)
    rear_hatch = beveled_y_plate(-0.5, 8.5, 3.2, 10.2, y_surface=14.4, proud_mm=1.5, outward_sign=+1.0, anchor_mm=2.4)
    intake = _grounded_pipe_x(-24.0, 4.0, 7.5, 11.6, hollow=False, flange_xs=(-20.5, -11.5), flange_add_r=2.3, flange_thick=3.5, with_bolts=True, bolt_n=8)

    r_stack = 8.2
    stack = mf.Manifold.cylinder(28.5, r_stack, r_stack * 0.92, 28).translate([4.0, 0.0, 10.5])
    stack = _apply_steel_scars(stack, [
        ((4.0 - r_stack * 0.72, -r_stack * 0.65, 29.5), (-0.74, -0.67, 0.0), 6.0, 2.0, 1.30, 32.0, 8741),
        ((4.0 + r_stack * 0.70, r_stack * 0.65, 28.5), (0.72, 0.69, 0.0), 5.6, 1.9, 1.25, -26.0, 8743),
    ])

    cooling_fins = [
        extrude_xz_profile(ensure_ccw([(r_stack * 0.85, 0.0), (r_stack + 1.85, 2.2), (r_stack + 1.85, 9.0), (r_stack * 0.85, 11.0)]), -0.65, 0.65)
        .rotate([0.0, 0.0, 22.5 + 45.0 * k]).translate([4.0, 0.0, 13.5])
        for k in range(8)
    ]
    collars: List[mf.Manifold] = []
    for cz, r_fl in ((14.5, r_stack + 2.4), (25.0, r_stack + 2.2), (34.2, r_stack + 2.0)):
        dr = r_fl - r_stack * 0.92
        collars.extend([
            mf.Manifold.cylinder(dr * 1.25, r_stack * 0.90, r_fl, 28).translate([4.0, 0.0, cz - dr * 1.25]),
            mf.Manifold.cylinder(2.2, r_fl, r_fl, 28).translate([4.0, 0.0, cz - 0.05]),
            mf.Manifold.cylinder(1.1, r_fl, r_stack * 0.90, 28).translate([4.0, 0.0, cz + 2.1]),
            build_hex_bolt_ring(r_fl - 1.15, n_bolts=8, bolt_r=0.78, proud_mm=0.75, axis="+Z", center_xyz=(4.0, 0.0, cz + 2.1)),
        ])

    # R4 DfAM Polish: True <= 40.5 deg upward-flared rain cowl (`dz=6.8` over `dr=5.6` -> 39.5 deg -> slashes B87 ov52!)
    z_lip = 38.4
    cowl_struts = [box_xyz(r_stack * 0.62, r_stack * 0.96, -1.25, 1.25, 0.0, 5.2).rotate([0.0, 0.0, 45.0 + 90.0 * k]).translate([4.0, 0.0, z_lip - 0.5]) for k in range(4)]
    cowl_bot = mf.Manifold.cylinder(6.8, r_stack * 0.68, r_stack + 2.9, 28).translate([4.0, 0.0, z_lip + 1.8])
    cowl_top = mf.Manifold.cylinder(5.0, r_stack + 2.9, 2.0, 28).translate([4.0, 0.0, z_lip + 8.5])
    cowl_finial = mf.Manifold.cylinder(1.6, 2.0, 1.2, 6).translate([4.0, 0.0, z_lip + 13.4])
    gauge_box = chamfered_z_prism(12.2, 8.2, 13.8, ch_xy=1.0, ch_top=0.9).translate([4.0, -12.8, 0.0])
    gauge = build_armored_pressure_gauge(radius_mm=4.3, proud_mm=2.0, needle_deg=-35.0).translate([4.0, -16.8, 8.2])
    plaque = build_warning_hazard_plaque(width_mm=8.0, height_mm=6.6, motif="lightning", outward_sign=-1.0).rotate([0.0, 0.0, 90.0]).translate([18.8, 0.0, 7.5])
    aux_rear = build_armored_conduit_elbow((12.0, 12.0, 23.5), (16.5, 14.0, 2.5), radius_mm=1.85, n_collars=3, skirt_to_z0=True, max_skirt_z_mm=12.0)
    grit = build_trench_mud_grit_cluster(rx=25.0, ry=22.0, z_ground=1.8, n_chips=38, exclude_boxes=[(-24, 18, -16, 16)], seed=8791)

    bore_in = extrude_yz_profile(_teardrop_bore_2d(7.5, 11.6, r_in_frac=0.56), -26.5, -10.0)
    bore_top = mf.Manifold.cylinder(7.0, r_stack * 0.60, r_stack * 0.60, 24).translate([4.0, 0.0, z_lip - 5.2])

    return _hybrid_battleforge_pipe(
        organic,
        [plinth_bolts, rear_hatch, intake, stack, *cooling_fins, *collars, *cowl_struts, cowl_bot, cowl_top, cowl_finial, gauge_box, gauge, plaque, aux_rear, grit],
        post_bores=[bore_in, bore_top],
        craters=[ShellCraterSpec(center=(15.5, -10.5, 7.5), inward_normal=(-0.7, 0.7, 0.0), radius_mm=4.4, depth_mm=1.9, n_cracks=2, crack_len_mm=9.0, seed=8751)],
        seed=8700,
    )


# ==============================================================================
# B88: Bolted Industrial Cable-Tray & Ribbed Conduit Ground Channel (~71x44x26 mm)
# ==============================================================================
def build_b88_bolted_cable_conduit_ground_run() -> Tuple[mf.Manifold, Dict[str, Any]]:
    apron = build_feathered_rubble_apron(rx=35.0, ry=21.2, core_height_mm=2.0, edge_height_mm=1.1, n_pebbles=22, seed=8801)
    trough_yz = ensure_ccw([(-14.5, 0.0), (14.5, 0.0), (13.2, 8.4), (10.2, 8.4), (9.5, 3.8), (-9.5, 3.8), (-10.2, 8.4), (-13.2, 8.4)])
    trough = extrude_yz_profile(trough_yz, -32.5, 18.0)
    curb_blast = mf.Manifold.cube([9.0, 7.0, 7.5], center=True).rotate([18.0, 22.0, 0.0]).translate([-28.5, -12.5, 7.8])
    organic = batch_union([apron, trough]) - curb_blast

    rebar = build_canted_rebar_cluster((-28.2, -12.0, 5.2), n_bars=3, length_mm=5.0, r_mm=0.68, seed=8822)
    center_pipe = build_grounded_sump_pipe(length=49.5, radius=3.5, z_floor=3.8, axis="x", n_flanges=4).translate([-7.2, 0.0, 0.0])
    cab_f = build_corrugated_power_conduit([(-31.5, -6.2, 5.4), (-10.0, -6.0, 5.4), (16.0, -5.8, 5.4)], radius_mm=1.85, n_ribs=16)
    cab_b = build_corrugated_power_conduit([(-31.5, 6.2, 5.4), (-8.0, 6.0, 5.4), (16.0, 5.8, 5.4)], radius_mm=1.85, n_ribs=16)
    cab_bed_f = box_xyz(-32.0, 16.5, -7.6, -4.4, 3.2, 5.4)
    cab_bed_b = box_xyz(-32.0, 16.5, 4.4, 7.6, 3.2, 5.4)
    # R4: Bolted cast-iron entry glands on BOTH box wall AND left conduit termination!
    glands = [
        mf.Manifold.cylinder(2.6, 4.6, 4.2, 6).rotate([0.0, 90.0, 0.0]).translate([13.2, 0.0, 5.4]),
        mf.Manifold.cylinder(2.4, 2.7, 2.4, 6).rotate([0.0, 90.0, 0.0]).translate([13.2, -5.8, 5.4]),
        mf.Manifold.cylinder(2.4, 2.7, 2.4, 6).rotate([0.0, 90.0, 0.0]).translate([13.2, 5.8, 5.4]),
        mf.Manifold.cylinder(2.2, 4.4, 4.0, 6).rotate([0.0, 90.0, 0.0]).translate([-32.6, 0.0, 5.4]),
    ]
    clamps: List[mf.Manifold] = []
    for cx in (-22.0, -6.0, 9.0):
        clamps.append(extrude_yz_profile(ensure_ccw([(-14.4, 0.0), (14.4, 0.0), (13.6, 10.4), (-13.6, 10.4)]), cx - 2.2, cx + 2.2))
        for by in (-11.6, -3.8, 3.8, 11.6):
            clamps.append(support_free_hex_bolt(r_base=0.88, proud_mm=0.78, axis="+Z").translate([cx, by, 10.35]))

    bx_c = 23.2
    jbox = chamfered_z_prism(17.5, 22.8, 23.2, ch_xy=1.1, ch_top=0.9).translate([bx_c, 0.0, 0.0])
    jbox_lid = chamfered_z_prism(19.0, 24.2, 2.4, ch_xy=1.1, ch_bot=1.1, ch_top=0.8).translate([bx_c, 0.0, 21.8])
    jbox_parts: List[mf.Manifold] = [jbox, jbox_lid]
    for sx in (-6.8, 6.8):
        for sy in (-9.2, 9.2):
            jbox_parts.append(support_free_hex_bolt(r_base=0.82, proud_mm=0.68, axis="+Z").translate([bx_c + sx, sy, 24.1]))
    for sy in (-5.5, 5.5):
        jbox_parts.append(chamfered_z_prism(3.2, 2.2, 2.6, ch_xy=0.4, ch_top=0.6).translate([bx_c, sy, 23.8]))
    front_hatch = _apply_steel_scars(
        beveled_y_plate(bx_c - 6.8, bx_c + 6.8, 3.2, 19.5, y_surface=-11.4, proud_mm=1.35, outward_sign=-1.0, anchor_mm=1.6),
        [((bx_c - 4.2, -12.75, 17.2), (0.0, -1.0, 0.0), 4.8, 1.7, 1.15, 28.0, 8841)],
    )
    jbox_parts.extend([
        front_hatch,
        build_warning_hazard_plaque(width_mm=9.2, height_mm=7.6, motif="lightning", outward_sign=-1.0).translate([bx_c, -12.7, 12.8]),
        beveled_y_plate(bx_c - 4.2, bx_c + 4.2, 4.8, 7.6, y_surface=-12.7, proud_mm=1.1, outward_sign=-1.0),
    ])
    for fx in np.linspace(bx_c - 6.0, bx_c + 6.0, 5):
        jbox_parts.append(chamfered_z_prism(1.3, 2.6, 15.5, ch_xy=0.25, ch_bot=1.1, ch_top=0.7).translate([float(fx), 11.8, 3.6]))
    jbox_parts.append(beveled_x_plate(-8.2, 8.2, 3.4, 19.6, x_surface=bx_c + 8.75, proud_mm=1.3, outward_sign=+1.0, anchor_mm=1.6))
    jbox_parts.append(build_armored_pressure_gauge(radius_mm=3.5, proud_mm=1.7, needle_deg=25.0).rotate([0.0, 0.0, 90.0]).translate([bx_c + 10.0, 0.0, 12.5]))

    coil = build_coiled_field_cable(outer_r=5.8, coil_thick=1.55, n_wraps=3, seed=8811).translate([-13.5, -14.8, 1.5])
    grit = build_trench_mud_grit_cluster(rx=33.0, ry=19.5, z_ground=1.8, n_chips=38, exclude_boxes=[(-33, 33, -14.5, 14.5)], seed=8891)

    return _hybrid_battleforge_pipe(
        organic,
        [rebar, center_pipe, cab_f, cab_b, cab_bed_f, cab_bed_b, *glands, *clamps, *jbox_parts, coil, grit],
        cracks=[CrackSpec(start=(-14.0, -14.2, 7.8), end=(-14.0, -14.5, 2.5), inward_normal=(0.0, 1.0, 0.0), width_mm=1.3, depth_mm=1.3, seed=8855)],
        seed=8800,
    )


# ==============================================================================
# B89: Pressurized Cylindrical Holding Tank & Pipe Skid (~74x48x38 mm)
# ==============================================================================
def build_b89_pressurized_tank_pipe_skid() -> Tuple[mf.Manifold, Dict[str, Any]]:
    apron = build_feathered_rubble_apron(rx=35.5, ry=22.8, core_height_mm=2.0, edge_height_mm=1.1, n_pebbles=22, seed=8901)

    skid_parts: List[mf.Manifold] = [chamfered_z_prism(64.5, 26.0, 4.2, ch_xy=0.8, ch_top=0.5)]
    for sy in (-13.6, 13.6):
        rail_yz = ensure_ccw([(-3.4, 0.0), (3.4, 0.0), (3.4, 1.8), (1.9, 2.5), (1.9, 4.2), (3.4, 6.2), (3.4, 7.8), (-3.4, 7.8), (-3.4, 6.2), (-1.9, 4.2), (-1.9, 2.5), (-3.4, 1.8)])
        skid_parts.append(extrude_yz_profile(rail_yz, -32.8, 32.8).translate([0.0, sy, 0.0]))
        for sx_b in (-29.2, -10.0, 10.0, 29.2):
            skid_parts.append(support_free_hex_bolt(r_base=0.85, proud_mm=0.72, axis="+Z").translate([sx_b, sy, 7.75]))
    for sx in (-28.8, 28.8):
        skid_parts.append(chamfered_z_prism(5.2, 29.0, 6.8, ch_xy=0.7, ch_top=0.6).translate([sx, 0.0, 0.0]))

    tank_r, tank_z = 12.0, 20.0
    tank_cyl = extrude_yz_profile(_grounded_pipe_outer_2d(tank_r, tank_z, skirt_angle_deg=38.0, z_floor=3.4, n_arc=32), -22.5, 13.5)

    def _tank_end_cap(x_face: float, sign_x: float) -> mf.Manifold:
        rings = []
        for frac, scale_r in ((0.0, 1.00), (0.42, 0.88), (0.76, 0.68), (1.00, 0.40)):
            p2 = _grounded_pipe_outer_2d(tank_r * scale_r, tank_z, skirt_angle_deg=38.0, z_floor=3.4, n_arc=26)
            xx = x_face + sign_x * (frac * 5.6)
            rings.append(np.asarray([(xx, y, z) for y, z in p2], dtype=np.float64))
        m_cap = loft_rings_manifold(rings, cap_start=True, cap_end=True)
        if m_cap.volume() < 0:
            m_cap = loft_rings_manifold([rg[::-1] for rg in rings], cap_start=True, cap_end=True)
        return m_cap

    tank_vessel = _apply_steel_scars(batch_union([tank_cyl, _tank_end_cap(-22.5, -1.0), _tank_end_cap(13.5, +1.0)]), [
        ((-10.5, -tank_r + 0.6, tank_z + 4.8), (0.0, -0.90, 0.44), 7.4, 2.3, 1.55, 22.0, 8941),
        ((0.8, -tank_r + 0.6, tank_z + 6.2), (0.0, -0.84, 0.54), 6.2, 2.0, 1.35, -18.0, 8943),
        ((-6.0, tank_r - 0.6, tank_z + 4.6), (0.0, 0.90, 0.44), 6.8, 2.2, 1.45, -24.0, 8945),
    ])
    # R4 Hero Focal: Bolted circular inspection hatch port on the smooth `-X` front tank nose!
    nose_port = mf.Manifold.cylinder(2.2, 5.2, 4.4, 20).rotate([0.0, -90.0, 0.0]).translate([-27.2, 0.0, tank_z + 0.5])
    nose_bolts = build_hex_bolt_ring(3.6, n_bolts=6, bolt_r=0.58, proud_mm=0.55, axis="-X", center_xyz=(-29.2, 0.0, tank_z + 0.5))
    nose_boss = support_free_hex_bolt(r_base=1.5, proud_mm=0.95, axis="-X", sides=6).translate([-29.2, 0.0, tank_z + 0.5])
    tank_weld = build_weld_bead_seam((-21.0, -tank_r * 0.52, tank_z + tank_r * 0.85), (12.0, -tank_r * 0.52, tank_z + tank_r * 0.85), bead_r=0.52, spacing_mm=2.2, seed=8915)

    saddles: List[mf.Manifold] = []
    for cx in (-15.0, 6.0):
        saddles.append(extrude_yz_profile(ensure_ccw([(-15.2, 3.4), (15.2, 3.4), (13.6, tank_z + 1.5), (-13.6, tank_z + 1.5)]), cx - 3.6, cx + 3.6))
        saddles.append(extrude_yz_profile(_grounded_pipe_outer_2d(tank_r + 1.15, tank_z, skirt_angle_deg=38.0, z_floor=3.4, n_arc=32), cx - 1.9, cx + 1.9))
        for sy_t in (-13.4, 13.4):
            saddles.append(support_free_hex_bolt(r_base=0.92, proud_mm=0.82, axis="+Z").translate([cx, sy_t, tank_z + 1.4]))
        for sy_l in (-5.2, 5.2):
            saddles.append(chamfered_z_prism(3.2, 2.2, 3.6, ch_xy=0.45, ch_top=0.7).translate([cx, sy_l, tank_z + tank_r - 1.2]))

    manway = mf.Manifold.cylinder(4.6, 5.4, 5.0, 24).translate([-4.5, 0.0, tank_z + tank_r - 1.4])
    manway_bev = mf.Manifold.cylinder(2.0, 5.0, 6.5, 24).translate([-4.5, 0.0, tank_z + tank_r + 2.0])
    manway_lid = mf.Manifold.cylinder(1.8, 6.5, 6.1, 24).translate([-4.5, 0.0, tank_z + tank_r + 3.9])
    manway_bolts = build_hex_bolt_ring(5.2, n_bolts=8, bolt_r=0.72, proud_mm=0.68, axis="+Z", center_xyz=(-4.5, 0.0, tank_z + tank_r + 5.65))
    relief_v = mf.Manifold.cylinder(4.4, 2.2, 1.7, 10).translate([-14.8, 0.0, tank_z + tank_r - 0.5])
    relief_cap = mf.Manifold.cylinder(1.5, 2.6, 2.1, 6).translate([-14.8, 0.0, tank_z + tank_r + 3.6])
    plaque_f = build_warning_hazard_plaque(width_mm=9.6, height_mm=6.6, motif="chevrons", outward_sign=-1.0).translate([-4.5, -tank_r + 0.4, tank_z + 1.2])
    plaque_b = build_warning_hazard_plaque(width_mm=9.6, height_mm=6.6, motif="vent_plate", outward_sign=+1.0).translate([-4.5, tank_r - 0.4, tank_z + 1.2])

    disch_pipe = _grounded_pipe_x(13.5, 31.8, 5.4, 10.8, hollow=True, r_in_frac=0.56, flange_xs=(24.0, 29.6), flange_add_r=2.1, flange_thick=3.1, with_bolts=True, bolt_n=6)
    val_bonnet = mf.Manifold.cylinder(6.2, 3.1, 2.3, 14).translate([22.2, 0.0, 15.2])
    val_wheel = _dished_spoked_handwheel(r_outer=6.4, r_stem=2.2, dish_h=5.2, rim_h=2.0, n_spokes=4).translate([22.2, 0.0, 20.6])
    gauge = build_armored_pressure_gauge(radius_mm=3.7, proud_mm=1.8, needle_deg=55.0).translate([22.5, -5.2, 11.2])
    grit = build_trench_mud_grit_cluster(rx=34.0, ry=21.5, z_ground=1.7, n_chips=40, exclude_boxes=[(-33, 33, -16.8, 16.8)], seed=8991)

    return _hybrid_battleforge_pipe(
        apron,
        [*skid_parts, tank_vessel, nose_port, nose_bolts, nose_boss, tank_weld, *saddles, manway, manway_bev, manway_lid, manway_bolts, relief_v, relief_cap, plaque_f, plaque_b, disch_pipe, val_bonnet, val_wheel, gauge, grit],
        preset="battle_earth",
        intensity=0.72,
        organic_tris=14_000,
        seed=8900,
    )


# ==============================================================================
# B90: Sunken Concrete Drainage Culvert Pipe Outfall (~68x57x36 mm)
# ==============================================================================
def build_b90_sunken_concrete_culvert_pipe_outfall() -> Tuple[mf.Manifold, Dict[str, Any]]:
    apron = build_feathered_rubble_apron(rx=33.0, ry=26.5, core_height_mm=2.2, edge_height_mm=1.1, n_pebbles=22, seed=9001)

    hw_w, hw_h = 48.0, 35.0
    headwall_yz = ensure_ccw([(-4.0, 0.0), (14.5, 0.0), (13.0, hw_h * 0.90), (8.5, hw_h), (-2.2, hw_h), (-4.0, 14.0)])
    headwall = extrude_yz_profile(headwall_yz, -hw_w * 0.5, hw_w * 0.5)
    coping = chamfered_z_prism(hw_w + 1.8, 13.0, 3.0, ch_xy=0.9, ch_bot=1.2, ch_top=0.8).translate([0.0, 3.2, hw_h - 2.2])
    form_seams = [box_xyz(-hw_w * 0.52, hw_w * 0.52, -4.6, -2.5, float(sz) - 0.35, float(sz) + 0.35) for sz in (12.0, 22.0, 29.5)]
    headwall = batch_diff(batch_union([headwall, coping]), form_seams)

    # R4 Organic Rear Embankment Hillside (replaces R3 flat wedge cuts with natural contoured earth mound + quarry boulders!)
    def _rear_hill_z(gx: np.ndarray, gy: np.ndarray) -> np.ndarray:
        # Local grid centered at y_world = 14.0 (`gy in [-12, +12]` -> `y_world in [2, 26]`)
        yw = gy + 14.0
        ty = np.clip((25.5 - yw) / 16.5, 0.0, 1.0)
        tx = np.clip(1.0 - (gx / 28.0) ** 2, 0.0, 1.0)
        dome = 31.0 * (ty ** 1.08) * (tx ** 0.65)
        ridges = (2.4 * np.sin(0.22 * gx + 0.5) * np.cos(0.24 * yw) + 1.3 * np.sin(0.48 * gx - 0.36 * yw)) * ty * tx
        return np.maximum(1.2, dome + ridges)

    rear_hill = build_heightfield_terrain_mesh(56.0, 24.0, _rear_hill_z, nx=60, ny=34, min_thick_mm=1.2).translate([0.0, 14.0, 0.0])
    # Embedded angular outcrop boulders stepping naturally down the earthen hillside!
    rear_boulders = [
        build_sculpted_rubble_chunk((13.0, 9.5, 11.0), seed=9031).rotate([0.0, 0.0, 22.0]).translate([-12.5, 18.0, 5.0]),
        build_sculpted_rubble_chunk((14.0, 10.5, 12.0), seed=9035).rotate([0.0, 0.0, -18.0]).translate([11.0, 17.0, 6.0]),
        build_sculpted_rubble_chunk((11.5, 9.0, 8.5), seed=9039).rotate([0.0, 0.0, 35.0]).translate([0.0, 20.5, 3.0]),
    ]

    wings: List[mf.Manifold] = []
    for sx in (-1.0, 1.0):
        w_r0 = np.asarray([[sx * 16.2, -2.5, 0.0], [sx * 24.2, -2.5, 0.0], [sx * 23.2, -2.5, 24.8], [sx * 17.2, -2.5, 24.8]], dtype=np.float64)
        w_r1 = np.asarray([[sx * 20.2, -21.5, 0.0], [sx * 26.2, -21.5, 0.0], [sx * 25.2, -21.5, 9.5], [sx * 21.2, -21.5, 9.5]], dtype=np.float64)
        wg = loft_rings_manifold([w_r0, w_r1], cap_start=True, cap_end=True)
        if wg.volume() < 0:
            wg = loft_rings_manifold([w_r0[::-1], w_r1[::-1]], cap_start=True, cap_end=True)
        wings.append(wg)

    culv_r, culv_z = 13.6, 14.5
    collar = extrude_xz_profile(_grounded_pipe_outer_2d(culv_r + 3.0, culv_z, skirt_angle_deg=38.0, n_arc=32), -8.5, 2.0)
    collar_lip = extrude_xz_profile(_grounded_pipe_outer_2d(culv_r + 2.1, culv_z, skirt_angle_deg=38.0, n_arc=32), -9.6, -8.3)

    concrete_all = batch_union([apron, headwall, rear_hill, *rear_boulders, *wings, collar, collar_lip])
    bore = extrude_xz_profile(_teardrop_bore_2d(culv_r + 2.6, culv_z, r_in_frac=0.64, z_shift_frac=-0.16), -12.5, 8.5)
    parapet_notch = mf.Manifold.cube([16.0, 18.0, 14.0], center=True).rotate([0.0, 22.0, -14.0]).translate([16.0, 1.0, hw_h + 1.2])
    organic = batch_diff(concrete_all, [bore, parapet_notch])

    bars: List[mf.Manifold] = [chamfered_z_prism(18.0, 2.6, 2.0, ch_xy=0.4, ch_top=0.4).translate([0.0, -4.6, 2.2])]
    for bx in (-6.0, 6.0):
        bars.append(mf.Manifold.cylinder(22.0, 1.15, 1.10, 8).translate([bx, -4.6, 2.5]))
    bars.append(mf.Manifold.cylinder(9.5, 1.15, 0.95, 8).rotate([-18.0, 12.0, 0.0]).translate([-2.0, -4.6, 2.5]))
    bars.append(mf.Manifold.cylinder(11.0, 1.15, 0.95, 8).rotate([-28.0, -15.0, 0.0]).translate([2.2, -4.6, 2.5]))
    rebar = build_canted_rebar_cluster((14.0, 2.0, hw_h - 6.2), n_bars=4, length_mm=7.2, r_mm=0.85, seed=9011)
    plaque = build_warning_hazard_plaque(width_mm=8.5, height_mm=6.6, motif="chevrons", outward_sign=-1.0).translate([-17.5, -3.5, 28.0])
    runoff = build_viscous_toxic_sludge_pool(rx=15.0, ry=11.8, thickness_mm=3.6, origin_xy=(0.0, 6.0), n_bubbles=6, ripple_amp_mm=0.48, with_submerged_cog=False, seed=9015).translate([0.0, -12.5, 0.0])

    return _hybrid_battleforge_pipe(
        organic,
        [*bars, rebar, plaque, runoff],
        craters=[
            ShellCraterSpec(center=(-16.5, -3.6, 16.5), inward_normal=(0.0, 1.0, 0.0), radius_mm=5.2, depth_mm=2.2, n_cracks=3, crack_len_mm=12.0, seed=9051),
            ShellCraterSpec(center=(23.8, -11.5, 12.0), inward_normal=(-1.0, 0.0, 0.0), radius_mm=4.6, depth_mm=1.9, n_cracks=2, crack_len_mm=9.0, seed=9055),
        ],
        cracks=[CrackSpec(start=(-2.5, -3.6, 33.5), end=(-5.0, -3.6, 25.0), inward_normal=(0.0, 1.0, 0.0), width_mm=1.6, depth_mm=1.5, seed=9059)],
        organic_tris=24_000,
        seed=9000,
    )


# ==============================================================================
# Category 9 Spec Registry & CLI Runner
# ==============================================================================
CAT09_SPECS: List[Dict[str, Any]] = [
    {"id": "B81", "slug": "straight_flanged_pipeline_run", "title": "Straight Bolted-Flange Pipeline Run", "builder": build_b81_straight_flanged_pipeline_run},
    {"id": "B82", "slug": "bolted_90deg_pipe_elbow_cradle", "title": "90-Deg Bolted Pipe Elbow & Pier", "builder": build_b82_bolted_90deg_pipe_elbow_cradle},
    {"id": "B83", "slug": "t_junction_valve_manifold", "title": "T-Junction Valve Handwheel Manifold", "builder": build_b83_t_junction_valve_manifold},
    {"id": "B84", "slug": "ruptured_burst_steam_pipe_spill", "title": "Ruptured Steam Pipe & Sludge Spill", "builder": build_b84_ruptured_burst_steam_pipe_spill},
    {"id": "B85", "slug": "raised_pipe_bridge_catwalk", "title": "Raised Pipe Bridge & Catwalk Steps", "builder": build_b85_raised_pipe_bridge_catwalk},
    {"id": "B86", "slug": "twin_parallel_fuel_conduits", "title": "Twin Parallel Clamped Fuel Conduits", "builder": build_b86_twin_parallel_fuel_conduits},
    {"id": "B87", "slug": "vertical_industrial_exhaust_riser", "title": "Vertical Exhaust Riser & Rain Cowl", "builder": build_b87_vertical_industrial_exhaust_riser},
    {"id": "B88", "slug": "bolted_cable_conduit_ground_run", "title": "Armored Cable-Tray Conduit Channel", "builder": build_b88_bolted_cable_conduit_ground_run},
    {"id": "B89", "slug": "pressurized_tank_pipe_skid", "title": "Pressurized Holding Tank Pipe Skid", "builder": build_b89_pressurized_tank_pipe_skid},
    {"id": "B90", "slug": "sunken_concrete_culvert_pipe_outfall", "title": "Sunken Concrete Culvert Outfall", "builder": build_b90_sunken_concrete_culvert_pipe_outfall},
]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", type=int, default=4)
    ap.add_argument("--notes", type=str, default="R4 hero drybrush chamfers, B90 organic hill, B87 cowl cure & Foundry shield")
    args = ap.parse_args()
    run_big10_category_round(
        cat_id="cat09_pipe",
        cat_title="Industrial Pipeline & Conduit Pack",
        search_term="pipe",
        round_idx=args.round,
        source_py_path=Path(__file__),
        specs=CAT09_SPECS,
        max_ov52_default=3.2,
        notes=args.notes,
    )


if __name__ == "__main__":
    main()
