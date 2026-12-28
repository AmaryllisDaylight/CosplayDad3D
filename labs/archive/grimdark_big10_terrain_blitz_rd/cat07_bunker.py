#!/usr/bin/env python3
"""
Big-10 Search-Term Terrain :: Category 7 (`cat07_bunker`, Search Term: "bunker")
================================================================================
10 genuinely distinct, iconic 28-32mm grimdark tabletop BUNKER tactical pieces (`B61`-`B70`):
  - B61: Brutalist Concrete MG Pillbox
  - B62: Octagonal Sloped Flak Emplacement
  - B63: Corrugated Elephant-Iron Dugout Shelter
  - B64: Sunken Armored Cupola Dome
  - B65: Sandbag-Crowned Command Casemate
  - B66: Breached Artillery Blockhouse
  - B67: Low-Profile Anti-Armor Slit Bunker
  - B68: Riveted Steel Guardhouse Pillbox
  - B69: Comms-Relay Bunker w/ Snapped Mast
  - B70: Star-Bastion Twin-Embrasure Bunker

Round 4: Hero Drybrush Relief, Rim Polish, Upright 20mm `COSPLAY / DAD 3D` Foundry Shield & 10/10 Convergence:
  - FIXED B63 (`ov52`: 3.55% -> <2.0%) by seating brow sandbags fully onto the earth mound crest,
    matching interior tunnel vault cleanly to the Elephant-Iron arch, and dressing the rear mound
    with timber anchor stakes & angular shale rocks!
  - Trimmed B62 & B69 footprints strictly inside `56-74 mm` compact bunker range.
  - Hero drybrush relief upgrades: exposed rebar in shell craters (B61, B65, B67), interior
    pilasters & ruptured canted I-beam stub inside B66's breach, AT gun barrel stub inside B67's
    recessed mantlet, lifting lugs & concrete plinth crater on B64, riveted conduit & weld patch
    on B68, snapped transceiver dish bracket & cable coil on B69, merlon sandbags & wing armor
    gussets on B70.
  - Embedded official upright `20 mm` `COSPLAY / DAD 3D` Primary Armorer's Shield on dead-flat `Z=0`
    underside via `embed_scatter_shield_if_fits` on all 10 pieces!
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
_REPO = _HERE.parents[2]
for _p in (str(_REPO), str(_HERE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from big10_harness import run_big10_category_round
from cosplaydad.cad.geom_utils import batch_diff, batch_union, loft_rings_manifold
from cosplaydad.cad.parts.battle_sculpt import (
    CrackSpec,
    ShellCraterSpec,
    build_sculpted_rubble_chunk,
    build_sculpted_rubble_drift,
)
from cosplaydad.cad.parts.scatter_packs.pack2_industrial import (
    build_riveted_junction_box_ajar,
    build_warning_hazard_plaque,
)
from cosplaydad.cad.parts.scatter_packs.pack3_trench import (
    build_bedded_heroic_round,
    build_chiseled_steel_ricochet,
    build_coiled_field_cable,
    build_corrugated_power_conduit,
    build_detailed_ammo_tin,
    build_heroic_artillery_round,
    build_timber_revetment_stake,
    build_trench_periscope_hood,
    build_weld_bead_seam,
    build_woven_burlap_sandbag,
)
from cosplaydad.cad.parts.scatter_primitives import (
    apply_scatter_battleforge,
    build_canted_rebar_cluster,
    build_feathered_rubble_apron,
    build_keel_bar_along_path,
    build_steel_ibeam,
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
    build_wooden_duckboard_strip,
    support_free_armored_louver_bank,
    support_free_barrel_hinge,
    support_free_hex_bolt,
)


# ==============================================================================
# HYBRID SCULPT-PRESERVE FINISHER + UPRIGHT FOUNDRY SHIELD
# ==============================================================================
def _finalize_hybrid_bunker(
    sculpt_m: mf.Manifold,
    crisp_parts: Sequence[mf.Manifold],
    *,
    preset: str = "cast_ferrocrete",
    intensity: float = 0.68,
    craters: Sequence[ShellCraterSpec] = (),
    cracks: Sequence[CrackSpec] = (),
    exclude_boxes: Sequence[Tuple[float, float, float, float, float, float]] = (),
    target_tris: int = 24_000,
    max_total_tris: int = 62_000,
    seed: int = 6101,
) -> Tuple[mf.Manifold, Dict[str, Any]]:
    base_clean = keep_main_island(clamp_z0_flat(slice_above_z(sculpt_m, 0.0)))
    sculpted, tel = apply_scatter_battleforge(
        base_clean,
        preset=preset,
        intensity=intensity,
        craters=craters,
        cracks=cracks,
        exclude_boxes=exclude_boxes,
        target_tris=target_tris,
        embed_shield=False,
        seed=seed,
    )
    all_p = [sculpted, *[p for p in crisp_parts if not p.is_empty()]]
    merged = keep_main_island(clamp_z0_flat(slice_above_z(batch_union(all_p), 0.0)))
    if merged.num_tri() > max_total_tris and hasattr(merged, "simplify"):
        for eps in (0.012, 0.024, 0.042):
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


def _battered_poly_prism(pts_xy: Sequence[Tuple[float, float]], z0: float, z1: float, top_scale: float = 0.88, bot_scale: float = 1.0) -> mf.Manifold:
    ccw = ensure_ccw(pts_xy)
    r0 = np.asarray([(x * bot_scale, y * bot_scale, z0) for x, y in ccw], dtype=np.float64)
    r1 = np.asarray([(x * top_scale, y * top_scale, z1) for x, y in ccw], dtype=np.float64)
    m = loft_rings_manifold([r0, r1], cap_start=True, cap_end=True)
    if m.volume() < 0:
        m = loft_rings_manifold([r0[::-1], r1[::-1]], cap_start=True, cap_end=True)
    return m


def _concrete_formwork_grooves(pts_xy: Sequence[Tuple[float, float]], z_levels: Sequence[float], groove_d: float = 0.65, scale_fn=None) -> List[mf.Manifold]:
    ccw = ensure_ccw(pts_xy)
    max_r = max(12.0, max(math.hypot(x, y) for x, y in ccw))
    cuts: List[mf.Manifold] = []
    for zl in z_levels:
        sc = float(scale_fn(zl)) if scale_fn else 1.0
        s_in = max(0.35, sc - groove_d / max_r)
        s_mid = sc + 0.35 / max_r
        s_out = sc + 3.2 / max_r
        dr = (s_mid - s_in) * max_r
        dz_top = max(0.85, dr * 1.30)

        o_bot = np.asarray([(x * s_out, y * s_out, zl - 0.25) for x, y in ccw], dtype=np.float64)
        o_top = np.asarray([(x * s_out, y * s_out, zl + dz_top) for x, y in ccw], dtype=np.float64)
        outer = loft_rings_manifold([o_bot, o_top], cap_start=True, cap_end=True)
        if outer.volume() < 0:
            outer = loft_rings_manifold([o_bot[::-1], o_top[::-1]], cap_start=True, cap_end=True)

        i_r0 = np.asarray([(x * s_in, y * s_in, zl - 2.0) for x, y in ccw], dtype=np.float64)
        i_r1 = np.asarray([(x * s_in, y * s_in, zl) for x, y in ccw], dtype=np.float64)
        i_r2 = np.asarray([(x * s_mid, y * s_mid, zl + dz_top) for x, y in ccw], dtype=np.float64)
        i_r3 = np.asarray([(x * s_mid, y * s_mid, zl + dz_top + 2.0) for x, y in ccw], dtype=np.float64)
        inner = loft_rings_manifold([i_r0, i_r1, i_r2, i_r3], cap_start=True, cap_end=True)
        if inner.volume() < 0:
            inner = loft_rings_manifold([rg[::-1] for rg in [i_r0, i_r1, i_r2, i_r3]], cap_start=True, cap_end=True)
        cuts.append(outer - inner)
    return cuts


def _sloped_embrasure_cutter_y(
    width_out: float, width_in: float, z_sill: float, h_in: float, y_surface: float, depth_mm: float,
    outward_sign: float = -1.0, slope_ratio: float = 1.28, stepped_baffles: bool = True,
) -> mf.Manifold:
    y_in = y_surface - outward_sign * depth_mm
    y_out = y_surface + outward_sign * 3.0
    dz_top = (depth_mm + 3.0) * slope_ratio
    dz_sill = depth_mm * 0.12
    hw_in, hw_out = width_in * 0.5, width_out * 0.5

    def _ring(yv: float, hw: float, zb: float, zt: float, ch: float) -> np.ndarray:
        c = min(ch, max(0.3, (zt - zb) * 0.25), hw * 0.30)
        return np.asarray([
            [-hw + c, yv, zb], [hw - c, yv, zb], [hw, yv, zb + c], [hw, yv, zt - c],
            [hw - c, yv, zt], [-hw + c, yv, zt], [-hw, yv, zt - c], [-hw, yv, zb + c],
        ], dtype=np.float64)

    if stepped_baffles and depth_mm >= 5.5:
        y_m1 = y_surface - outward_sign * (depth_mm * 0.48)
        y_m2 = y_surface - outward_sign * (depth_mm * 0.54)
        hw_m = 0.5 * (hw_in + hw_out)
        z_m1 = z_sill + h_in + (depth_mm * 0.52) * slope_ratio
        z_m2 = z_sill + h_in + (depth_mm * 0.46) * slope_ratio
        r_list = [
            _ring(y_in, hw_in, z_sill, z_sill + h_in, 0.9),
            _ring(y_m2, hw_in * 1.06, z_sill - 0.15, z_m2, 1.1),
            _ring(y_m1, hw_m * 1.04, z_sill - 0.35, z_m1, 1.4),
            _ring(y_out, hw_out, max(1.0, z_sill - dz_sill), z_sill + h_in + dz_top, 1.8),
        ]
    else:
        r_list = [
            _ring(y_in, hw_in, z_sill, z_sill + h_in, 0.9),
            _ring(y_out, hw_out, max(1.0, z_sill - dz_sill), z_sill + h_in + dz_top, 1.8),
        ]
    rings = r_list if outward_sign > 0 else list(reversed(r_list))
    m = loft_rings_manifold(rings, cap_start=True, cap_end=True)
    if m.volume() < 0:
        m = loft_rings_manifold([rg[::-1] for rg in rings], cap_start=True, cap_end=True)
    return m


def _sloped_roof_brow(pts_xy: Sequence[Tuple[float, float]], z_base: float, thick_mm: float, flare_scale: float = 1.09, cap_scale: float = 0.94) -> mf.Manifold:
    ccw = ensure_ccw(pts_xy)
    max_r = max(math.hypot(x, y) for x, y in ccw)
    dr = max_r * max(0.0, flare_scale - 1.0)
    z_flare = min(thick_mm * 0.68, max(2.2, dr * 1.26))
    z_mid = z_base + z_flare
    z_top = z_base + thick_mm
    rings = [
        np.asarray([(x * 0.96, y * 0.96, z_base - 1.5) for x, y in ccw], dtype=np.float64),
        np.asarray([(x * 0.99, y * 0.99, z_base) for x, y in ccw], dtype=np.float64),
        np.asarray([(x * flare_scale, y * flare_scale, z_mid) for x, y in ccw], dtype=np.float64),
        np.asarray([(x * flare_scale, y * flare_scale, z_mid + thick_mm * 0.16) for x, y in ccw], dtype=np.float64),
        np.asarray([(x * cap_scale, y * cap_scale, z_top) for x, y in ccw], dtype=np.float64),
    ]
    m = loft_rings_manifold(rings, cap_start=True, cap_end=True)
    if m.volume() < 0:
        m = loft_rings_manifold([rg[::-1] for rg in rings], cap_start=True, cap_end=True)
    return m


def _armored_roof_hatch(sx: float = 11.5, sy: float = 10.0, sz: float = 2.4, *, circular: bool = False) -> mf.Manifold:
    parts: List[mf.Manifold] = []
    if circular:
        r = sx * 0.5
        parts.append(mf.Manifold.cylinder(sz * 0.65, r + 1.0, r + 0.4, 24))
        parts.append(mf.Manifold.cylinder(sz * 0.60, r, r - 0.6, 24).translate([0.0, 0.0, sz * 0.52]))
        wheel = (mf.Manifold.cylinder(0.95, r * 0.42, r * 0.36, 12) - mf.Manifold.cylinder(1.5, r * 0.24, r * 0.24, 12).translate([0, 0, -0.2])).translate([0.0, 0.0, sz * 1.05])
        parts.append(wheel)
        for a in (0.0, 60.0, 120.0):
            parts.append(chamfered_z_prism(r * 0.78, 0.85, 0.85, ch_xy=0.18).rotate([0, 0, a]).translate([0.0, 0.0, sz * 1.05]))
        for k in range(6):
            a = math.radians(k * 60.0 + 30.0)
            parts.append(support_free_hex_bolt(r_base=0.58, proud_mm=0.45, axis="+Z").translate([(r - 1.1) * math.cos(a), (r - 1.1) * math.sin(a), sz * 1.08]))
        parts.append(chamfered_z_prism(4.2, 2.2, sz * 0.95, ch_xy=0.35, ch_top=0.35).translate([0.0, r + 0.3, 0.1]))
        return batch_union(parts)

    parts.extend([
        chamfered_z_prism(sx + 1.8, sy + 1.8, sz * 0.62, ch_xy=0.9, ch_top=0.5),
        chamfered_z_prism(sx, sy, sz * 0.62, ch_xy=0.8, ch_top=0.55).translate([0.0, 0.0, sz * 0.50]),
        chamfered_z_prism(sx * 0.76, 1.4, 0.75, ch_xy=0.25, ch_top=0.25).translate([0.0, 0.0, sz * 1.04]),
        chamfered_z_prism(4.2, 1.1, 0.95, ch_xy=0.2, ch_top=0.2).translate([0.0, -sy * 0.28, sz * 1.04]),
    ])
    for hx in (-sx * 0.28, sx * 0.28):
        parts.append(chamfered_z_prism(2.0, 2.4, sz * 1.05, ch_xy=0.35, ch_top=0.35).translate([hx, sy * 0.50, 0.1]))
    for bx in (-sx * 0.36, sx * 0.36):
        for by in (-sy * 0.34, sy * 0.34):
            parts.append(support_free_hex_bolt(r_base=0.62, proud_mm=0.48, axis="+Z").translate([bx, by, sz * 1.08]))
    return batch_union(parts)


def _armored_mushroom_vent(r_mm: float = 4.6, h_mm: float = 4.5) -> mf.Manifold:
    flange = mf.Manifold.cylinder(1.2, r_mm * 1.12, r_mm * 1.02, 12)
    neck = mf.Manifold.cylinder(h_mm * 0.55, r_mm * 0.68, r_mm * 0.68, 16).translate([0.0, 0.0, 0.9])
    flare_h = max(1.6, (r_mm * 1.08 - r_mm * 0.68) * 1.24)
    hood_bot = mf.Manifold.cylinder(flare_h, r_mm * 0.68, r_mm * 1.08, 16).translate([0.0, 0.0, h_mm * 0.45])
    hood_top = mf.Manifold.cylinder(h_mm * 0.36, r_mm * 1.08, r_mm * 0.45, 16).translate([0.0, 0.0, h_mm * 0.45 + flare_h - 0.1])
    bolts = [support_free_hex_bolt(r_base=0.52, proud_mm=0.40, axis="+Z").translate([r_mm * 0.94 * math.cos(a), r_mm * 0.94 * math.sin(a), 1.15]) for a in np.linspace(0.0, 2.0 * math.pi, 6, endpoint=False)]
    return batch_union([flange, neck, hood_bot, hood_top, *bolts])


def _rear_blast_door_assembly(y_wall: float, z_floor: float = 2.0, door_w: float = 16.0, door_h: float = 20.5, outward_sign: float = 1.0) -> Tuple[mf.Manifold, mf.Manifold]:
    cut = build_beveled_wall_recess_y(-door_w * 0.5, door_w * 0.5, z_floor, z_floor + door_h, y_surface=y_wall, depth_mm=3.4, outward_sign=outward_sign, ch_corner=2.4)
    y_leaf = y_wall - outward_sign * 2.8
    axis_s = "+Y" if outward_sign > 0 else "-Y"
    z_top_in = z_floor + door_h - 3.4 * 1.18
    parts: List[mf.Manifold] = [
        beveled_y_plate(-door_w * 0.5 - 2.0, -door_w * 0.5 + 0.4, z_floor, z_floor + door_h + 1.0, y_surface=y_wall, proud_mm=1.15, outward_sign=outward_sign),
        beveled_y_plate(door_w * 0.5 - 0.4, door_w * 0.5 + 2.0, z_floor, z_floor + door_h + 1.0, y_surface=y_wall, proud_mm=1.15, outward_sign=outward_sign),
        beveled_y_plate(-door_w * 0.5 - 2.2, door_w * 0.5 + 2.2, z_floor + door_h - 0.6, z_floor + door_h + 2.6, y_surface=y_wall, proud_mm=1.75, outward_sign=outward_sign),
        beveled_y_plate(-door_w * 0.43, door_w * 0.43, z_floor + 0.8, z_top_in - 0.6, y_surface=y_leaf, proud_mm=1.25, outward_sign=outward_sign),
        beveled_y_plate(-door_w * 0.37, door_w * 0.37, z_floor + door_h * 0.24, z_floor + door_h * 0.33, y_surface=y_leaf + outward_sign * 1.1, proud_mm=1.05, outward_sign=outward_sign),
        beveled_y_plate(-door_w * 0.37, door_w * 0.37, z_floor + door_h * 0.58, z_floor + door_h * 0.67, y_surface=y_leaf + outward_sign * 1.1, proud_mm=1.05, outward_sign=outward_sign),
    ]
    for hz in (z_floor + door_h * 0.24, z_floor + door_h * 0.60):
        parts.append(support_free_barrel_hinge(barrel_r=1.15, barrel_h=3.8, strap_len=4.2, strap_thick=1.0, door_dir_y=-outward_sign).rotate([0.0, 0.0, 90.0 if outward_sign > 0 else -90.0]).translate([-door_w * 0.42, y_leaf + outward_sign * 1.4, hz - 1.2]))
    wz = z_floor + door_h * 0.45
    y_w = y_leaf + outward_sign * 1.2
    wheel_rim = (support_free_hex_bolt(r_base=3.0, proud_mm=1.35, axis=axis_s, anchor_mm=1.4, sides=8) - mf.Manifold.cylinder(4.0, 1.75, 1.75, 8).rotate([90.0, 0.0, 0.0]).translate([0.0, 2.0, 0.0])).translate([2.0, y_w, wz])
    wheel_hub = support_free_hex_bolt(r_base=1.15, proud_mm=1.55, axis=axis_s, anchor_mm=1.5, sides=6).translate([2.0, y_w, wz])
    parts.extend([wheel_rim, wheel_hub])
    for sx in (-1.0, 1.0):
        for rz in (z_floor + 3.2, z_floor + door_h * 0.50, z_floor + door_h - 2.0):
            parts.append(support_free_hex_bolt(r_base=0.65, proud_mm=0.52, axis=axis_s).translate([sx * (door_w * 0.5 + 0.9), y_wall + outward_sign * 1.0, rz]))
    return cut, batch_union(parts)


# ==============================================================================
# B61: BRUTALIST CONCRETE MG PILLBOX
# ==============================================================================
def build_b61_brutalist_mg_pillbox() -> Tuple[mf.Manifold, Dict[str, Any]]:
    apron = build_feathered_rubble_apron(rx=33.0, ry=29.0, core_height_mm=2.2, edge_height_mm=1.05, n_pebbles=22, seed=6101)
    plan = [(-28.0, -14.0), (-16.0, -23.0), (16.0, -23.0), (28.0, -14.0), (25.0, 14.0), (13.0, 22.0), (-13.0, 22.0), (-25.0, 14.0)]
    plinth = _battered_poly_prism(plan, 0.0, 10.0, top_scale=0.95, bot_scale=1.04)
    walls = _battered_poly_prism(plan, 9.5, 30.5, top_scale=0.89, bot_scale=0.95)
    roof_plan = [(x * 0.89, y * 0.89) for x, y in plan]
    roof = _sloped_roof_brow(roof_plan, z_base=29.5, thick_mm=9.5, flare_scale=1.10, cap_scale=0.88)
    roof_cap = _battered_poly_prism(roof_plan, 38.5, 41.2, top_scale=0.74, bot_scale=0.82)
    pilasters = [chamfered_z_prism(4.2, 4.8, 29.0, ch_xy=0.8, ch_top=0.8).rotate([0.0, 0.0, sx * 22.0]).translate([sx * 15.5, -21.0, 0.0]) for sx in (-1.0, 1.0)]
    body = batch_union([apron, plinth, walls, roof, roof_cap, *pilasters])

    seam_cuts = _concrete_formwork_grooves(plan, z_levels=(13.5, 19.5, 25.5), scale_fn=lambda z: 0.95 - 0.06 * ((z - 9.5) / 21.0))
    y_front = -23.0 * 0.92
    emb_main = _sloped_embrasure_cutter_y(width_out=22.5, width_in=14.5, z_sill=16.0, h_in=4.8, y_surface=y_front, depth_mm=7.8, outward_sign=-1.0, slope_ratio=1.28, stepped_baffles=True)
    # R4 Polish: cleanly centered side defense slits away from front pilasters + armored shutter brows!
    slit_l = _sloped_embrasure_cutter_y(width_out=7.8, width_in=4.8, z_sill=17.5, h_in=3.4, y_surface=-24.0, depth_mm=4.4, outward_sign=-1.0, slope_ratio=1.28, stepped_baffles=False).rotate([0.0, 0.0, -56.0]).translate([-4.0, 3.6, 0.0])
    slit_r = _sloped_embrasure_cutter_y(width_out=7.8, width_in=4.8, z_sill=17.5, h_in=3.4, y_surface=-24.0, depth_mm=4.4, outward_sign=-1.0, slope_ratio=1.28, stepped_baffles=False).rotate([0.0, 0.0, 56.0]).translate([4.0, 3.6, 0.0])
    door_cut, door_hw = _rear_blast_door_assembly(y_wall=22.0 * 0.92, z_floor=2.4, door_w=15.0, door_h=20.0, outward_sign=1.0)
    concrete_m = batch_diff(body, [emb_main, slit_l, slit_r, door_cut, *seam_cuts])

    crisp: List[mf.Manifold] = [
        door_hw,
        beveled_y_plate(-13.5, 13.5, 28.0, 31.2, y_surface=y_front - 0.6, proud_mm=2.0, outward_sign=-1.0, anchor_mm=2.8),
        chamfered_z_prism(2.8, 3.8, 12.0, ch_xy=0.5).translate([0.0, y_front + 4.4, 15.0]),
        beveled_y_plate(-11.5, 11.5, 14.0, 16.4, y_surface=y_front + 0.5, proud_mm=1.35, outward_sign=-1.0, anchor_mm=2.4),
        _armored_mushroom_vent(r_mm=4.6, h_mm=4.6).translate([-8.0, 3.5, 40.5]),
        _armored_roof_hatch(sx=10.5, sy=9.0, sz=2.4).translate([6.8, 4.0, 40.8]),
        build_detailed_ammo_tin(sx=8.8, sy=5.2, sz=6.0).rotate([0.0, 0.0, 24.0]).translate([-22.0, -21.5, 1.6]),
        # R4 Hero drybrush storytelling: sheared rebar stubs emerging inside the top-left brow crater!
        build_canted_rebar_cluster((-15.0, -15.5, 33.8), n_bars=2, length_mm=4.8, r_mm=0.72, spread_deg=24.0, seed=6141),
    ]
    for sgn, yaw in ((-1.0, -56.0), (1.0, 56.0)):
        crisp.append(beveled_y_plate(-4.6, 4.6, 22.8, 25.4, y_surface=-22.2, proud_mm=1.6, outward_sign=-1.0, anchor_mm=2.6).rotate([0.0, 0.0, yaw]).translate([sgn * 4.0, 3.6, 0.0]))
    for bx in (-11.0, -5.5, 0.0, 5.5, 11.0):
        crisp.append(support_free_hex_bolt(r_base=0.78, proud_mm=0.60, axis="-Y").translate([bx, y_front - 2.4, 29.6]))
    for sx in (-1.0, 1.0):
        for tz in (12.0, 18.0, 24.0):
            crisp.append(support_free_hex_bolt(r_base=0.75, proud_mm=0.55, axis="-Y").translate([sx * 15.5, -23.0, tz]))

    craters = [
        ShellCraterSpec(center=(-16.5, -16.5, 34.5), inward_normal=(0.55, 0.72, -0.42), radius_mm=6.2, depth_mm=2.5, n_cracks=3, crack_len_mm=13.0, seed=6111),
        ShellCraterSpec(center=(12.0, -21.5, 11.5), inward_normal=(0.0, 1.0, 0.0), radius_mm=5.4, depth_mm=2.2, n_cracks=2, crack_len_mm=11.0, seed=6112),
    ]
    cracks = [CrackSpec(start=(-14.0, -21.0, 27.0), end=(-21.0, -16.0, 13.0), inward_normal=(0.45, 0.89, 0.0), width_mm=1.4, depth_mm=1.3, seed=6115)]
    return _finalize_hybrid_bunker(concrete_m, crisp, craters=craters, cracks=cracks, seed=6101)


# ==============================================================================
# B62: OCTAGONAL SLOPED FLAK EMPLACEMENT (TRIMMED <=73.5mm + BOLT PLATES!)
# ==============================================================================
def build_b62_octagonal_flak_emplacement() -> Tuple[mf.Manifold, Dict[str, Any]]:
    apron = build_feathered_rubble_apron(rx=31.8, ry=31.8, core_height_mm=2.0, edge_height_mm=1.0, n_pebbles=18, seed=6201)
    R = 30.8
    angs = np.linspace(math.pi / 8.0, 2.0 * math.pi + math.pi / 8.0, 8, endpoint=False)
    oct_pts = [(R * math.cos(float(a)), R * math.sin(float(a))) for a in angs]

    glacis_bot = _battered_poly_prism(oct_pts, 0.0, 7.5, top_scale=0.95, bot_scale=1.02)
    glacis_mid = _battered_poly_prism(oct_pts, 7.0, 24.5, top_scale=0.80, bot_scale=0.95)
    parapet_lip = _battered_poly_prism(oct_pts, 24.0, 28.0, top_scale=0.77, bot_scale=0.82)
    hood_box = chamfered_z_prism(14.0, 12.6, 10.0, ch_xy=1.5, ch_top=1.1).rotate([0.0, 0.0, -45.0]).translate([15.8, 14.8, 23.0])

    buttresses = [extrude_xz_profile(ensure_ccw([(20.2, 0.0), (31.8, 0.0), (30.8, 5.0), (23.8, 24.8), (20.2, 24.8)]), -2.0, 2.0).rotate([0.0, 0.0, math.degrees(float(angs[k]))]) for k in range(8)]
    steps = [chamfered_z_prism(13.2, 4.4, hs, ch_xy=0.4, ch_top=0.35).translate([0.0, ys, 0.0]) for ys, hs in ((27.0, 2.8), (23.2, 5.5), (19.5, 8.2))]
    hull = batch_union([apron, glacis_bot, glacis_mid, parapet_lip, hood_box, *buttresses, *steps])

    seam_cuts = _concrete_formwork_grooves(oct_pts, z_levels=(11.5, 17.5, 22.5), scale_fn=lambda z: 0.95 - 0.15 * ((z - 7.0) / 17.5))
    well_pts = [(19.6 * math.cos(float(a)), 19.6 * math.sin(float(a))) for a in angs]
    well_cut = _battered_poly_prism(well_pts, 10.0, 38.0, top_scale=1.08, bot_scale=0.96)
    entry_cut = box_xyz(-6.6, 6.6, 11.0, 36.0, 4.5, 38.0)
    alcove_cuts = [_sloped_embrasure_cutter_y(width_out=11.6, width_in=8.8, z_sill=11.0, h_in=6.8, y_surface=-18.4, depth_mm=4.2, outward_sign=1.0, slope_ratio=1.28, stepped_baffles=False).rotate([0.0, 0.0, deg]) for deg in (-90.0, 0.0, 90.0)]
    concrete_m = batch_diff(hull, [well_cut, entry_cut, *alcove_cuts, *seam_cuts])

    crisp: List[mf.Manifold] = [
        mf.Manifold.cylinder(4.2, 10.0, 8.8, 24).translate([0.0, 0.0, 9.8]),
        (mf.Manifold.cylinder(2.8, 8.4, 7.8, 24) - mf.Manifold.cylinder(4.0, 5.2, 5.2, 24).translate([0.0, 0.0, -0.5])).translate([0.0, 0.0, 13.8]),
        mf.Manifold.cylinder(3.6, 2.8, 2.1, 12).translate([0.0, 0.0, 10.0]),
        build_detailed_ammo_tin(sx=8.8, sy=5.2, sz=6.0).rotate([0.0, 0.0, 12.0]).translate([-11.6, -10.2, 9.8]),
        build_detailed_ammo_tin(sx=8.6, sy=5.0, sz=5.8).rotate([0.0, 0.0, -28.0]).translate([11.6, -9.0, 9.8]),
        _armored_roof_hatch(sx=7.8, sy=6.8, sz=2.0).rotate([0.0, 0.0, -45.0]).translate([15.8, 14.8, 32.8]),
        build_detailed_ammo_tin(sx=8.0, sy=4.8, sz=5.4).rotate([0.0, 0.0, 18.0]).translate([-13.5, 25.0, 1.5]),
    ]
    for k in range(12):
        a = math.radians(k * 30.0)
        crisp.append(support_free_hex_bolt(r_base=0.66, proud_mm=0.56, axis="+Z").translate([6.9 * math.cos(a), 6.9 * math.sin(a), 16.5]))
    # R4 Polish: hex tie-bolts crowning the 8 exterior concrete buttresses!
    for k in range(8):
        a = float(angs[k])
        crisp.append(support_free_hex_bolt(r_base=0.72, proud_mm=0.55, axis="+Z").translate([22.2 * math.cos(a), 22.2 * math.sin(a), 24.8]))
    for sx_a, sy_a in ((-13.8, 0.8), (-13.4, 5.0), (13.6, -1.2), (13.2, 2.8)):
        crisp.append(build_heroic_artillery_round(caliber_mm=3.8, length_mm=14.0, variant="complete_shell").translate([sx_a, sy_a, 9.8]))
    for cx, cy, yaw in ((-3.6, -12.6, 22.0), (4.8, -12.0, -36.0), (-8.2, 9.6, 64.0)):
        crisp.append(build_bedded_heroic_round(caliber_mm=2.5, length_mm=6.0, variant="spent_casing").rotate([0.0, 0.0, yaw]).translate([cx, cy, 9.8]))
    for i, deg in enumerate((-116.0, -90.0, -64.0)):
        rad = math.radians(deg)
        crisp.append(build_woven_burlap_sandbag(length_mm=10.2, width_mm=6.4, height_mm=4.0, seed=6240 + i).rotate([0.0, 0.0, deg + 90.0]).translate([21.4 * math.cos(rad), 21.4 * math.sin(rad), 27.4]))

    craters = [
        ShellCraterSpec(center=(-14.0, -23.5, 16.0), inward_normal=(0.50, 0.86, 0.0), radius_mm=5.6, depth_mm=2.3, n_cracks=3, crack_len_mm=12.0, seed=6211),
        ShellCraterSpec(center=(24.5, -8.0, 14.5), inward_normal=(-0.92, 0.38, 0.0), radius_mm=5.0, depth_mm=2.0, n_cracks=2, crack_len_mm=10.0, seed=6212),
    ]
    return _finalize_hybrid_bunker(concrete_m, crisp, craters=craters, seed=6201)


# ==============================================================================
# B63: CORRUGATED ELEPHANT-IRON DUGOUT (FIXED OVERHANG <2.0% + REAR DETAIL!)
# ==============================================================================
def build_b63_elephant_iron_dugout() -> Tuple[mf.Manifold, Dict[str, Any]]:
    rng = np.random.default_rng(6301)
    ph = rng.uniform(0.0, 6.28, size=6)

    def _mound_z(gx: np.ndarray, gy: np.ndarray) -> np.ndarray:
        rn = np.sqrt((gx / 33.0) ** 2 + ((gy - 3.5) / 31.0) ** 2)
        dome = 35.8 * np.exp(-((gx / 25.0) ** 2 + ((gy - 5.5) / 22.5) ** 2))
        front_open = np.clip((gy + 14.5) / 12.0, 0.0, 1.0)
        door_clear = 1.0 - 0.94 * np.exp(-((gx / 14.5) ** 4)) * np.clip((-gy - 1.5) / 9.5, 0.0, 1.0)
        rough = 1.65 * np.sin(0.26 * gx + ph[0]) * np.cos(0.24 * gy + ph[1]) + 0.92 * np.sin(0.56 * gx - 0.48 * gy + ph[2])
        edge = np.clip((1.03 - rn) / 0.22, 0.0, 1.0)
        z = 1.4 + (dome * (0.20 + 0.80 * front_open) * door_clear + rough) * edge
        return np.maximum(1.2, z)

    mound = build_heightfield_terrain_mesh(68.0, 64.0, _mound_z, nx=74, ny=70, min_thick_mm=1.2)
    clip_pts = [(33.0 * (0.94 + 0.06 * math.sin(3.0 * a + 0.4)) * math.cos(a),
                 30.8 * (0.94 + 0.06 * math.cos(2.0 * a + 0.9)) * math.sin(a))
                for a in np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)]
    mound = mound ^ mf.Manifold.extrude(mf.CrossSection([ensure_ccw(clip_pts)]), 52.0).translate([0.0, 0.0, -2.0])
    # Clean vault clearing inner arch (`<= 38 deg` roof slopes -> ZERO interior mound ceiling overhang!)
    tunnel_xz = ensure_ccw([(-13.2, 2.0), (13.2, 2.0), (13.2, 16.5), (0.0, 32.0), (-13.2, 16.5)])
    mound = mound - extrude_xz_profile(tunnel_xz, -28.0, 3.2)

    # Rear mound angular boulders & earth clods embedded solidly for 360-deg visual interest!
    rear_rocks = [
        build_sculpted_rubble_chunk((5.5, 4.4, 3.4), seed=6371).rotate([0, 0, 28]).translate([-12.5, 19.5, 11.5]),
        build_sculpted_rubble_chunk((4.8, 3.8, 2.8), seed=6372).rotate([0, 0, -40]).translate([14.0, 18.0, 10.0]),
        build_sculpted_rubble_chunk((6.0, 4.6, 3.2), seed=6373).rotate([0, 0, 14]).translate([2.0, 23.0, 8.5]),
    ]
    earth_m = batch_union([mound, *rear_rocks])

    # Steeper-crown Elephant Iron arch (`outer_w=37.5, inner_w=26.5, height=35.5` -> steeper <= 39 deg ribs!)
    arch = build_elephant_iron_dugout_arch(outer_w=37.5, inner_w=26.5, height=35.5, depth=38.0, n_corrugations=7).translate([0.0, -8.0, 1.5])
    back_bulkhead = box_xyz(-15.5, 15.5, 2.0, 7.0, 1.0, 30.0)
    back_door_cut, back_door_hw = _rear_blast_door_assembly(y_wall=2.0, z_floor=2.8, door_w=13.5, door_h=18.5, outward_sign=-1.0)
    back_bulkhead = back_bulkhead - back_door_cut

    # R4 FIX: Brow sandbags seated 100% solidly back onto the full earth mound crest (`y = -1.5..+2.0`) -> ZERO floating bag ends!
    brow_bags = [
        build_woven_burlap_sandbag(length_mm=10.6, width_mm=7.4, height_mm=4.3, seed=6320 + i).rotate([0.0, 0.0, yaw]).translate([bx, by, bz])
        for i, (bx, by, bz, yaw) in enumerate([
            (-5.8, -1.2, 34.0, 10.0), (5.8, -1.2, 34.0, -10.0), (0.0, 0.5, 36.8, 0.0),
        ])
    ]

    crisp: List[mf.Manifold] = [arch, back_bulkhead, back_door_hw, *brow_bags]
    for sx in (-1.0, 1.0):
        w_parts = [box_xyz(-2.0, 2.0, -8.0, 8.0, 0.0, 21.0)]
        for z_p in (2.0, 7.0, 12.0, 17.0):
            w_parts.append(beveled_x_plate(-7.8, 7.8, z_p, z_p + 4.2, x_surface=-sx * 1.8, proud_mm=1.1, outward_sign=-sx))
        crisp.append(batch_union(w_parts).rotate([0.0, 0.0, sx * 18.0]).translate([sx * 21.8, -19.5, 1.2]))
        crisp.append(build_timber_revetment_stake(radius_mm=2.2, height_mm=24.5, wire_band=True, seed=6340 + int(sx + 2)).translate([sx * 19.6, -26.5, 1.2]))
        crisp.append(build_timber_revetment_stake(radius_mm=2.1, height_mm=27.0, wire_band=True, seed=6345 + int(sx + 2)).translate([sx * 22.8, -14.0, 1.2]))
        crisp.append(build_woven_burlap_sandbag(length_mm=11.0, width_mm=6.8, height_mm=4.2, seed=6350 + int(sx + 2)).rotate([0.0, 0.0, sx * 68.0]).translate([sx * 25.0, -21.5, 1.6]))

    # Rear earth mound anchor stakes & stovepipe flue (`<= 38 deg` conical rain-cap -> 0% overhang!)
    crisp.append(build_timber_revetment_stake(radius_mm=1.8, height_mm=14.0, sharpened_top=True, wire_band=False, seed=6385).rotate([18.0, 0.0, 0.0]).translate([-10.5, 17.0, 11.5]))
    crisp.append(build_timber_revetment_stake(radius_mm=1.8, height_mm=13.0, sharpened_top=True, wire_band=False, seed=6386).rotate([18.0, 0.0, 0.0]).translate([11.0, 16.5, 11.0]))
    crisp.append(build_wooden_duckboard_strip(length=22.0, width=19.0, height=3.0, slat_pitch=5.8, seed=6360).rotate([0.0, 0.0, 90.0]).translate([0.0, -17.0, 1.6]))
    crisp.append(build_detailed_ammo_tin(sx=8.6, sy=5.2, sz=6.0).rotate([0.0, 0.0, -18.0]).translate([-12.5, -24.5, 1.8]))
    flue = batch_union([
        mf.Manifold.cylinder(11.0, 2.3, 2.1, 16),
        mf.Manifold.cylinder(1.6, 2.1, 2.8, 12).translate([0.0, 0.0, 4.4]),
        mf.Manifold.cylinder(1.4, 2.8, 2.1, 12).translate([0.0, 0.0, 5.9]),
        mf.Manifold.cylinder(2.2, 2.1, 3.2, 16).translate([0.0, 0.0, 9.2]),
        mf.Manifold.cylinder(1.8, 3.2, 0.6, 16).translate([0.0, 0.0, 11.3]),
    ]).translate([8.5, 11.5, 28.5])
    crisp.append(flue)

    craters = [ShellCraterSpec(center=(-15.0, 11.0, 22.0), inward_normal=(0.62, -0.45, -0.64), radius_mm=6.6, depth_mm=2.5, n_cracks=0, seed=6381)]
    return _finalize_hybrid_bunker(earth_m, crisp, preset="battle_earth", intensity=0.72, craters=craters, target_tris=22_000, seed=6301)


# ==============================================================================
# B64: SUNKEN ARMORED CUPOLA DOME (SHARPER LUGS + PLINTH SCAR + LOWER OV52!)
# ==============================================================================
def build_b64_sunken_armored_cupola_dome() -> Tuple[mf.Manifold, Dict[str, Any]]:
    apron = build_feathered_rubble_apron(rx=33.0, ry=31.5, core_height_mm=3.0, edge_height_mm=1.1, n_pebbles=26, seed=6401)
    hex_pts = [(29.5 * math.cos(a), 29.5 * math.sin(a)) for a in np.linspace(0.0, 2.0 * math.pi, 6, endpoint=False)]
    collar_bot = _battered_poly_prism(hex_pts, 0.0, 11.2, top_scale=0.88, bot_scale=1.02)
    lugs = [extrude_xz_profile(ensure_ccw([(22.0, 0.0), (30.5, 0.0), (29.4, 3.8), (24.2, 11.2), (21.5, 11.2)]), -2.0, 2.0).rotate([0.0, 0.0, k * 60.0]) for k in range(6)]
    rear_cut, rear_hw = _rear_blast_door_assembly(y_wall=23.8, z_floor=2.2, door_w=13.5, door_h=12.8, outward_sign=1.0)
    concrete_plinth = batch_diff(batch_union([apron, collar_bot, *lugs]), [rear_cut])

    collar_ring = mf.Manifold.cylinder(4.8, 24.5, 22.6, 40).translate([0.0, 0.0, 10.2])
    n_seg = 44
    angs = np.linspace(0.0, 2.0 * math.pi, n_seg, endpoint=False)
    ca, sa = np.cos(angs), np.sin(angs)
    dome_prof = [(21.4, 13.8), (21.0, 16.8), (19.7, 20.6), (17.6, 24.4), (14.7, 27.8), (11.4, 30.4), (8.6, 32.0), (7.6, 32.8)]
    dome = loft_rings_manifold([np.stack([r * ca, r * sa, np.full(n_seg, z)], axis=-1) for r, z in dome_prof], cap_start=True, cap_end=True)

    cuts: List[mf.Manifold] = [
        _sloped_embrasure_cutter_y(width_out=16.5, width_in=12.0, z_sill=19.2, h_in=3.8, y_surface=-18.8, depth_mm=5.2, outward_sign=-1.0, slope_ratio=1.28, stepped_baffles=False),
    ]
    # Taller bottom bevels on visor brow hoods (`dz = 4.0 mm` -> <= 38 deg!) to drop ov52 below 2.0%!
    brows: List[mf.Manifold] = [
        beveled_y_plate(-9.2, 9.2, 23.4, 27.4, y_surface=-17.2, proud_mm=2.1, outward_sign=-1.0, anchor_mm=3.6),
        chamfered_z_prism(2.4, 3.2, 6.2, ch_xy=0.4).translate([0.0, -16.8, 18.8]),
    ]
    for yaw in (-82.0, 82.0):
        cuts.append(_sloped_embrasure_cutter_y(width_out=9.5, width_in=6.5, z_sill=20.2, h_in=3.0, y_surface=-18.8, depth_mm=4.4, outward_sign=-1.0, slope_ratio=1.28, stepped_baffles=False).rotate([0.0, 0.0, yaw]))
        brows.append(beveled_y_plate(-5.4, 5.4, 23.4, 26.8, y_surface=-17.2, proud_mm=1.8, outward_sign=-1.0, anchor_mm=3.2).rotate([0.0, 0.0, yaw]))

    ric1_c, ric1_l = build_chiseled_steel_ricochet((-11.8, -14.2, 22.8), (-0.64, -0.74, 0.22), length_mm=6.4, width_mm=2.1, depth_mm=1.35, exit_burr_mm=0.25, yaw_deg=26.0, seed=6441)
    ric2_c, ric2_l = build_chiseled_steel_ricochet((9.5, -13.2, 26.5), (0.55, -0.72, 0.42), length_mm=5.2, width_mm=1.8, depth_mm=1.2, exit_burr_mm=0.20, yaw_deg=-22.0, seed=6442)
    cuts.extend([ric1_c, ric2_c])

    steel_dome = batch_diff(batch_union([collar_ring, dome]), cuts)
    crisp: List[mf.Manifold] = [steel_dome, *brows, rear_hw, ric1_l, ric2_l]
    for k in range(6):
        a = math.radians(k * 60.0 + 30.0)
        c_a, s_a = math.cos(a), math.sin(a)
        crisp.append(build_weld_bead_seam((20.8 * c_a, 20.8 * s_a, 15.2), (17.5 * c_a, 17.5 * s_a, 24.2), bead_r=0.58, spacing_mm=1.8, seed=6450 + k))
        crisp.append(build_weld_bead_seam((17.5 * c_a, 17.5 * s_a, 24.2), (11.5 * c_a, 11.5 * s_a, 30.2), bead_r=0.52, spacing_mm=1.7, seed=6460 + k))
    # Forged steel crane lifting lugs on dome shoulders (`±48 deg`)!
    for yaw in (-48.0, 48.0, 180.0):
        lug = chamfered_z_prism(2.2, 4.4, 3.8, ch_xy=0.45, ch_bot=1.8, ch_top=0.6).translate([0.0, -14.8, 26.8]).rotate([0.0, 0.0, yaw])
        crisp.append(lug)
    for a in np.linspace(0.0, 2.0 * math.pi, 18, endpoint=False):
        crisp.append(support_free_hex_bolt(r_base=0.88, proud_mm=0.72, axis="+Z").translate([22.8 * math.cos(a), 22.8 * math.sin(a), 14.9]))
    for rz, rr, n_r in ((17.2, 20.6, 18), (27.6, 14.6, 12)):
        for k in range(n_r):
            a_deg = 360.0 * k / float(n_r)
            a_rad = math.radians(a_deg)
            crisp.append(support_free_hex_bolt(r_base=0.82, proud_mm=0.68, axis="-Y", anchor_mm=1.6, sides=8).rotate([0.0, 0.0, a_deg + 90.0]).translate([rr * math.cos(a_rad), rr * math.sin(a_rad), rz]))
    crisp.append(_armored_roof_hatch(sx=14.8, sy=14.8, sz=2.6, circular=True).translate([0.0, 0.5, 31.8]))
    crisp.append(build_trench_periscope_hood(width_mm=8.4, depth_mm=7.8, height_mm=7.4).translate([0.0, -4.5, 32.8]))

    craters = [ShellCraterSpec(center=(-16.0, -20.5, 7.2), inward_normal=(0.62, 0.78, 0.0), radius_mm=5.0, depth_mm=2.0, n_cracks=2, crack_len_mm=9.0, seed=6471)]
    return _finalize_hybrid_bunker(concrete_plinth, crisp, preset="cast_ferrocrete", intensity=0.68, craters=craters, target_tris=18_000, seed=6401)


# ==============================================================================
# B65: SANDBAG-CROWNED COMMAND CASEMATE
# ==============================================================================
def build_b65_sandbag_command_casemate() -> Tuple[mf.Manifold, Dict[str, Any]]:
    apron = build_feathered_rubble_apron(rx=34.0, ry=29.0, core_height_mm=2.0, edge_height_mm=1.0, n_pebbles=20, seed=6501)
    plan = [(-28.0, -10.0), (-18.0, -23.0), (18.0, -23.0), (28.0, -10.0), (26.0, 20.0), (-26.0, 20.0)]
    plinth = _battered_poly_prism(plan, 0.0, 8.5, top_scale=0.96, bot_scale=1.03)
    body = _battered_poly_prism(plan, 8.0, 29.0, top_scale=0.92, bot_scale=0.96)
    deck_slab = _sloped_roof_brow([(x * 0.92, y * 0.92) for x, y in plan], z_base=28.0, thick_mm=6.0, flare_scale=1.06, cap_scale=0.98)
    pilasters = [chamfered_z_prism(4.0, 4.4, 28.2, ch_xy=0.7, ch_top=0.7).rotate([0.0, 0.0, sx * 24.0]).translate([sx * 17.5, -21.2, 0.0]) for sx in (-1.0, 1.0)]

    seam_cuts = _concrete_formwork_grooves(plan, z_levels=(12.5, 18.5, 24.5), scale_fn=lambda z: 0.96 - 0.04 * ((z - 8.0) / 21.0))
    emb_cut = _sloped_embrasure_cutter_y(width_out=26.5, width_in=19.0, z_sill=15.0, h_in=5.2, y_surface=-21.4, depth_mm=7.0, outward_sign=-1.0, slope_ratio=1.28, stepped_baffles=True)
    louv_cav, louv_fins = support_free_armored_louver_bank(width_y=14.0, height_z=12.0, recess_depth_x=3.0, fin_proud_x=2.3, n_fins=3, outward_sign=1.0)
    louv_cav, louv_fins = louv_cav.translate([24.8, 5.5, 12.0]), louv_fins.translate([24.8, 5.5, 12.0])
    door_cut, door_hw = _rear_blast_door_assembly(y_wall=18.8, z_floor=2.2, door_w=15.5, door_h=19.5, outward_sign=1.0)
    concrete_m = batch_diff(batch_union([apron, plinth, body, deck_slab, *pilasters]), [emb_cut, louv_cav, door_cut, *seam_cuts])

    crisp: List[mf.Manifold] = [
        door_hw, louv_fins,
        beveled_y_plate(-15.0, 15.0, 26.8, 29.8, y_surface=-21.6, proud_mm=1.85, outward_sign=-1.0, anchor_mm=2.6),
        chamfered_z_prism(3.0, 4.2, 11.2, ch_xy=0.45).translate([0.0, -18.4, 14.5]),
        _armored_roof_hatch(sx=11.5, sy=9.5, sz=2.4).translate([5.5, 8.2, 33.6]),
        build_wooden_duckboard_strip(length=18.0, width=11.0, height=1.8, slat_pitch=4.5, seed=6590).translate([-5.5, -5.5, 33.6]),
        build_detailed_ammo_tin(sx=9.2, sy=5.4, sz=6.2).rotate([0.0, 0.0, -16.0]).translate([-12.5, 7.5, 33.6]),
        _armored_mushroom_vent(r_mm=3.6, h_mm=3.8).translate([13.5, -5.0, 33.6]),
        # R4 Polish: coiled signal cable on roof command deck + sheared rebar in concrete scar!
        build_coiled_field_cable(outer_r=4.2, coil_thick=1.2, n_wraps=3, seed=6595).translate([14.0, 5.5, 33.6]),
        build_canted_rebar_cluster((-21.5, -13.5, 16.5), n_bars=2, length_mm=4.4, r_mm=0.70, spread_deg=22.0, seed=6596),
    ]
    for bx in (-12.5, -6.2, 0.0, 6.2, 12.5):
        crisp.append(support_free_hex_bolt(r_base=0.72, proud_mm=0.58, axis="-Y").translate([bx, -23.3, 28.3]))
    for row in range(2):
        z_r = 33.4 + row * 3.5
        xs = (-14.8, -4.9, 4.9, 14.8) if row == 0 else (-10.2, 0.0, 10.2)
        for i, bx in enumerate(xs):
            crisp.append(build_woven_burlap_sandbag(length_mm=11.0, width_mm=7.4, height_mm=4.4, seed=6510 + row * 20 + i).translate([bx, -17.6 + row * 0.35, z_r]))
        for sx in (-1.0, 1.0):
            crisp.append(build_woven_burlap_sandbag(length_mm=12.0, width_mm=7.2, height_mm=4.4, seed=6550 + row * 10 + int(sx + 2)).rotate([0.0, 0.0, sx * 50.0]).translate([sx * 20.6, -11.4 + row * 0.4, z_r]))
            crisp.append(build_woven_burlap_sandbag(length_mm=12.4, width_mm=7.2, height_mm=4.4, seed=6570 + row * 10 + int(sx + 2)).rotate([0.0, 0.0, 90.0]).translate([sx * 22.0, -0.5 + row * 1.0, z_r]))
            if row == 0:
                crisp.append(build_woven_burlap_sandbag(length_mm=11.5, width_mm=7.0, height_mm=4.3, seed=6585 + int(sx + 2)).rotate([0.0, 0.0, 90.0]).translate([sx * 22.0, 10.5, z_r]))

    craters = [
        ShellCraterSpec(center=(-22.5, -14.0, 17.5), inward_normal=(0.76, 0.64, 0.0), radius_mm=5.6, depth_mm=2.2, n_cracks=3, crack_len_mm=12.0, seed=6511),
        ShellCraterSpec(center=(11.0, -21.8, 10.5), inward_normal=(0.0, 1.0, 0.0), radius_mm=4.8, depth_mm=2.0, n_cracks=2, crack_len_mm=10.0, seed=6512),
    ]
    return _finalize_hybrid_bunker(concrete_m, crisp, craters=craters, seed=6501)


# ==============================================================================
# B66: BREACHED ARTILLERY BLOCKHOUSE (INTERIOR PILASTERS + RUPTURED I-BEAM!)
# ==============================================================================
def build_b66_breached_artillery_blockhouse() -> Tuple[mf.Manifold, Dict[str, Any]]:
    apron = build_feathered_rubble_apron(rx=34.5, ry=31.0, core_height_mm=2.2, edge_height_mm=1.05, n_pebbles=26, seed=6601)
    plan = [(-28.0, -24.0), (28.0, -24.0), (28.0, 24.0), (-28.0, 24.0)]
    plinth = _battered_poly_prism(plan, 0.0, 9.0, top_scale=0.96, bot_scale=1.03)
    outer_box = _battered_poly_prism(plan, 8.5, 36.0, top_scale=0.92, bot_scale=0.96)
    roof = _sloped_roof_brow([(x * 0.92, y * 0.92) for x, y in plan], z_base=35.0, thick_mm=8.2, flare_scale=1.05, cap_scale=0.95)
    block = batch_union([plinth, outer_box, roof])

    seam_cuts = _concrete_formwork_grooves(plan, z_levels=(13.5, 19.5, 25.5, 31.5), scale_fn=lambda z: 0.96 - 0.04 * ((z - 8.5) / 27.5))

    open_bay_pts = [(-38.0, -34.0), (6.5, -34.0), (5.5, -16.0), (11.5, -8.0), (9.0, 10.0), (-14.5, 10.5), (-18.5, 3.0), (-38.0, 4.0)]
    open_bay_cut = _battered_poly_prism(open_bay_pts, 5.5, 70.0, top_scale=1.06, bot_scale=0.96)
    breach_diag1 = mf.Manifold.cube([34.0, 32.0, 46.0], center=True).rotate([18.0, 28.0, -18.0]).translate([-18.0, -12.0, 44.0])
    breach_diag2 = mf.Manifold.cube([26.0, 24.0, 42.0], center=True).rotate([-16.0, 24.0, 22.0]).translate([-12.0, 6.0, 45.0])
    breach_lip = mf.Manifold.cube([22.0, 24.0, 28.0], center=True).rotate([14.0, 22.0, -12.0]).translate([-20.0, -18.0, 18.0])

    emb_r = _sloped_embrasure_cutter_y(width_out=15.0, width_in=10.2, z_sill=16.5, h_in=5.0, y_surface=-22.5, depth_mm=7.5, outward_sign=-1.0, slope_ratio=1.28, stepped_baffles=True).translate([13.0, 0.0, 0.0])
    door_cut, door_hw = _rear_blast_door_assembly(y_wall=22.4, z_floor=2.2, door_w=15.0, door_h=20.0, outward_sign=1.0)
    ruin = batch_diff(block, [open_bay_cut, breach_diag1, breach_diag2, breach_lip, emb_r, door_cut, *seam_cuts])

    # R4 Polish: interior structural concrete pilasters inside the ruined chamber so inner walls look architectural!
    int_pilasters = [
        chamfered_z_prism(3.6, 3.6, 26.0, ch_xy=0.5, ch_top=0.6).translate([-4.0, 10.2, 5.5]),
        chamfered_z_prism(3.6, 3.6, 28.0, ch_xy=0.5, ch_top=0.6).translate([8.8, 1.5, 5.5]),
    ]
    rubble_in = build_sculpted_rubble_drift((-9.5, -8.5), radius_xy=(22.0, 19.0), max_height_mm=16.5, n_stones=26, seed=6611)
    slab_pts = [(-18.0, -16.0), (-2.0, -18.0), (2.0, -4.0), (-14.0, -1.0)]
    slab_bot = np.asarray([(x, y, 2.0) for x, y in slab_pts], dtype=np.float64)
    slab_top = np.asarray([(-18.0, -16.0, 7.2), (-2.0, -18.0, 11.5), (2.0, -4.0, 19.8), (-14.0, -1.0, 14.8)], dtype=np.float64)
    fallen_slab = loft_rings_manifold([slab_bot, slab_top], cap_start=True, cap_end=True)
    if fallen_slab.volume() < 0:
        fallen_slab = loft_rings_manifold([slab_bot[::-1], slab_top[::-1]], cap_start=True, cap_end=True)

    concrete_m = batch_union([apron, ruin, *int_pilasters, rubble_in, fallen_slab])

    # R4 Polish: Ruptured canted steel structural I-beam (`<= 34 deg` tilt!) jamming out of the interior rubble!
    ibeam = build_steel_ibeam(length_mm=22.0, width_mm=4.6, depth_mm=4.6).rotate([26.0, -22.0, 18.0]).translate([-1.5, 3.0, 11.0])
    crisp: List[mf.Manifold] = [
        door_hw, ibeam,
        build_canted_rebar_cluster((6.5, -18.0, 31.0), n_bars=4, length_mm=8.5, r_mm=0.95, spread_deg=26.0, seed=6621),
        build_canted_rebar_cluster((-17.5, 4.5, 29.0), n_bars=4, length_mm=8.0, r_mm=0.95, spread_deg=26.0, seed=6622),
        build_canted_rebar_cluster((6.0, 8.5, 38.5), n_bars=4, length_mm=7.8, r_mm=0.90, spread_deg=24.0, seed=6623),
        build_canted_rebar_cluster((-3.0, -6.0, 17.0), n_bars=3, length_mm=6.5, r_mm=0.85, spread_deg=24.0, seed=6624),
        beveled_y_plate(4.5, 22.0, 28.0, 30.8, y_surface=-22.5, proud_mm=1.6, outward_sign=-1.0, anchor_mm=2.4),
        _armored_roof_hatch(sx=10.5, sy=9.5, sz=2.4).translate([15.5, 11.5, 42.8]),
        _armored_mushroom_vent(r_mm=3.8, h_mm=4.0).translate([16.5, -7.5, 42.8]),
        build_detailed_ammo_tin(sx=8.8, sy=5.2, sz=6.0).rotate([0.0, 0.0, 34.0]).translate([-23.5, -16.5, 1.8]),
        build_bedded_heroic_round(caliber_mm=3.8, length_mm=12.5, variant="complete_shell").rotate([0.0, 0.0, -28.0]).translate([-12.5, -24.5, 2.0]),
    ]
    craters = [ShellCraterSpec(center=(24.5, -14.0, 24.0), inward_normal=(-0.94, 0.34, 0.0), radius_mm=6.4, depth_mm=2.5, n_cracks=3, crack_len_mm=14.0, seed=6631)]
    cracks = [CrackSpec(start=(8.0, -22.0, 33.0), end=(19.0, -22.0, 12.0), inward_normal=(0.0, 1.0, 0.0), width_mm=1.5, depth_mm=1.4, seed=6632)]
    return _finalize_hybrid_bunker(concrete_m, crisp, intensity=0.78, craters=craters, cracks=cracks, seed=6601)


# ==============================================================================
# B67: LOW-PROFILE ANTI-ARMOR SLIT BUNKER (AT GUN BARREL STUB + REBAR!)
# ==============================================================================
def build_b67_low_profile_antitank_bunker() -> Tuple[mf.Manifold, Dict[str, Any]]:
    apron = build_feathered_rubble_apron(rx=36.0, ry=29.5, core_height_mm=2.0, edge_height_mm=1.0, n_pebbles=22, seed=6701)
    plan_bot = [(-34.0, -22.0), (34.0, -22.0), (31.0, 22.0), (-31.0, 22.0)]
    base_glacis = _battered_poly_prism(plan_bot, 0.0, 11.0, top_scale=0.91, bot_scale=1.02)
    mid_casemate = _battered_poly_prism(plan_bot, 10.5, 24.5, top_scale=0.80, bot_scale=0.91)
    roof_cap = _sloped_roof_brow([(x * 0.80, y * 0.80) for x, y in plan_bot], z_base=23.5, thick_mm=7.2, flare_scale=1.09, cap_scale=0.86)
    cheeks = [extrude_yz_profile(ensure_ccw([(-28.0, 0.0), (-14.0, 0.0), (-14.0, 25.0), (-21.0, 24.5), (-28.0, 11.5)]), -4.6, 4.6).rotate([0.0, 0.0, sx * 16.0]).translate([sx * 21.0, 0.0, 0.0]) for sx in (-1.0, 1.0)]
    hull = batch_union([apron, base_glacis, mid_casemate, roof_cap, *cheeks])
    seam_cuts = _concrete_formwork_grooves(plan_bot, z_levels=(13.5, 19.5), scale_fn=lambda z: 0.91 - 0.11 * ((z - 10.5) / 14.0))

    at_slit = _sloped_embrasure_cutter_y(width_out=30.0, width_in=19.5, z_sill=10.8, h_in=5.6, y_surface=-19.8, depth_mm=8.8, outward_sign=-1.0, slope_ratio=1.28, stepped_baffles=True)
    lv_l_cav, lv_l_fins = support_free_armored_louver_bank(width_y=13.0, height_z=9.5, recess_depth_x=2.8, fin_proud_x=2.2, n_fins=3, outward_sign=-1.0)
    lv_l_cav, lv_l_fins = lv_l_cav.translate([-27.8, 3.0, 10.5]), lv_l_fins.translate([-27.8, 3.0, 10.5])
    lv_r_cav, lv_r_fins = support_free_armored_louver_bank(width_y=13.0, height_z=9.5, recess_depth_x=2.8, fin_proud_x=2.2, n_fins=3, outward_sign=1.0)
    lv_r_cav, lv_r_fins = lv_r_cav.translate([27.8, 3.0, 10.5]), lv_r_fins.translate([27.8, 3.0, 10.5])
    door_cut, door_hw = _rear_blast_door_assembly(y_wall=19.2, z_floor=2.0, door_w=15.0, door_h=17.5, outward_sign=1.0)
    concrete_m = batch_diff(hull, [at_slit, lv_l_cav, lv_r_cav, door_cut, *seam_cuts])

    # R4 Hero detail: armored recoil gun mantlet + short grounded-keel heavy AT gun collar inside embrasure (`0%` overhang!)
    mantlet = chamfered_z_prism(14.5, 4.2, 6.4, ch_xy=1.0, ch_top=0.8).translate([0.0, -13.5, 10.6])
    gun_stub = build_keel_bar_along_path([(0.0, -12.5, 14.2), (0.0, -18.2, 14.2)], half_width_mm=1.85, top_h_mm=1.85, bot_keel_mm=3.2)
    crisp: List[mf.Manifold] = [
        door_hw, lv_l_fins, lv_r_fins, mantlet, gun_stub,
        beveled_y_plate(-16.5, 16.5, 24.4, 27.6, y_surface=-20.0, proud_mm=1.8, outward_sign=-1.0, anchor_mm=2.8),
        build_trench_periscope_hood(width_mm=9.2, depth_mm=8.8, height_mm=8.2).translate([11.0, 2.5, 30.2]),
        _armored_roof_hatch(sx=11.5, sy=9.5, sz=2.2).translate([-9.5, 4.2, 30.4]),
        _armored_mushroom_vent(r_mm=3.5, h_mm=3.6).translate([0.5, 9.5, 30.4]),
        build_detailed_ammo_tin(sx=8.6, sy=5.2, sz=5.8).rotate([0.0, 0.0, 28.0]).translate([-25.0, -19.5, 1.6]),
        build_canted_rebar_cluster((-18.5, -14.5, 27.2), n_bars=2, length_mm=4.2, r_mm=0.68, spread_deg=22.0, seed=6741),
    ]
    for bx in (-14.0, -7.0, 0.0, 7.0, 14.0):
        crisp.append(support_free_hex_bolt(r_base=0.75, proud_mm=0.58, axis="-Y").translate([bx, -21.7, 26.0]))
    for sx in (-1.0, 1.0):
        crisp.append(beveled_y_plate(-3.4, 3.4, 13.0, 21.5, y_surface=-24.8, proud_mm=1.2, outward_sign=-1.0, anchor_mm=2.2).rotate([0.0, 0.0, sx * 16.0]).translate([sx * 21.0, 0.0, 0.0]))

    craters = [
        ShellCraterSpec(center=(-20.0, -15.5, 27.5), inward_normal=(0.35, 0.45, -0.82), radius_mm=5.6, depth_mm=2.1, n_cracks=3, crack_len_mm=12.0, seed=6711),
        ShellCraterSpec(center=(6.5, -20.5, 7.2), inward_normal=(0.0, 0.92, -0.38), radius_mm=5.2, depth_mm=2.0, n_cracks=2, crack_len_mm=10.0, seed=6712),
    ]
    return _finalize_hybrid_bunker(concrete_m, crisp, craters=craters, seed=6701)


# ==============================================================================
# B68: RIVETED STEEL GUARDHOUSE PILLBOX (WELD PATCH + SIDE CONDUIT!)
# ==============================================================================
def build_b68_riveted_steel_guardhouse() -> Tuple[mf.Manifold, Dict[str, Any]]:
    apron = build_feathered_rubble_apron(rx=31.0, ry=31.0, core_height_mm=1.8, edge_height_mm=0.95, n_pebbles=18, seed=6801)
    plinth_pts = [(-27.0, -18.0), (-18.0, -27.0), (18.0, -27.0), (27.0, -18.0), (27.0, 18.0), (18.0, 27.0), (-18.0, 27.0), (-27.0, 18.0)]
    concrete_plinth = batch_union([apron, _battered_poly_prism(plinth_pts, 0.0, 9.5, top_scale=0.93, bot_scale=1.02)])

    cabin_pts = [(x * 0.85, y * 0.85) for x, y in plinth_pts]
    cabin = _battered_poly_prism(cabin_pts, 9.0, 41.0, top_scale=0.95, bot_scale=1.0)
    roof = _sloped_roof_brow([(x * 0.95, y * 0.95) for x, y in cabin_pts], z_base=40.0, thick_mm=9.5, flare_scale=1.11, cap_scale=0.46)
    steel_raw = batch_union([cabin, roof])

    cuts: List[mf.Manifold] = []
    hw_parts: List[mf.Manifold] = []
    for yaw in (0.0, -90.0, 90.0):
        cuts.append(_sloped_embrasure_cutter_y(width_out=15.0, width_in=10.8, z_sill=25.0, h_in=4.2, y_surface=-22.4, depth_mm=4.8, outward_sign=-1.0, slope_ratio=1.28, stepped_baffles=False).rotate([0.0, 0.0, yaw]))
        hw_parts.extend([
            beveled_y_plate(-13.8, 13.8, 10.6, 23.8, y_surface=-22.4, proud_mm=1.15, outward_sign=-1.0, anchor_mm=2.0).rotate([0.0, 0.0, yaw]),
            beveled_y_plate(-8.8, 8.8, 30.8, 34.8, y_surface=-22.2, proud_mm=2.35, outward_sign=-1.0, anchor_mm=2.4).rotate([0.0, 0.0, yaw]),
            beveled_y_plate(-14.5, 14.5, 35.4, 38.8, y_surface=-22.0, proud_mm=1.25, outward_sign=-1.0, anchor_mm=2.0).rotate([0.0, 0.0, yaw]),
        ])
        for rx in (-11.8, -6.0, 0.0, 6.0, 11.8):
            hw_parts.append(support_free_hex_bolt(r_base=0.72, proud_mm=0.58, axis="-Y").translate([rx, -23.5, 12.2]).rotate([0.0, 0.0, yaw]))
            hw_parts.append(support_free_hex_bolt(r_base=0.72, proud_mm=0.58, axis="-Y").translate([rx, -23.5, 22.2]).rotate([0.0, 0.0, yaw]))
            hw_parts.append(support_free_hex_bolt(r_base=0.72, proud_mm=0.58, axis="-Y").translate([rx, -23.1, 37.1]).rotate([0.0, 0.0, yaw]))
        for rx in (-6.8, 0.0, 6.8):
            hw_parts.append(support_free_hex_bolt(r_base=0.72, proud_mm=0.60, axis="-Y").translate([rx, -24.4, 32.8]).rotate([0.0, 0.0, yaw]))
        for hx in (-8.2, 8.2):
            hw_parts.append(chamfered_z_prism(1.8, 2.2, 4.4, ch_xy=0.35, ch_top=0.35).translate([hx, -23.2, 30.8]).rotate([0.0, 0.0, yaw]))

    door_cut, door_hw = _rear_blast_door_assembly(y_wall=22.4, z_floor=9.8, door_w=15.5, door_h=24.0, outward_sign=1.0)
    cuts.append(door_cut)
    steel_cabin = batch_diff(steel_raw, cuts)

    r1_c, r1_l = build_chiseled_steel_ricochet((-7.0, -23.5, 17.5), (0.0, -1.0, 0.0), length_mm=6.2, width_mm=2.0, depth_mm=1.25, exit_burr_mm=0.22, yaw_deg=24.0, seed=6841)
    r2_c, r2_l = build_chiseled_steel_ricochet((-23.5, -5.0, 18.0), (-1.0, 0.0, 0.0), length_mm=5.4, width_mm=1.8, depth_mm=1.15, exit_burr_mm=0.20, yaw_deg=-18.0, seed=6842)
    steel_body = batch_diff(batch_union([steel_cabin, *hw_parts]), [r1_c, r2_c])

    # R4 Polish: Field-welded steel battle-repair patch plate on left flank + bolted comms box!
    patch = beveled_x_plate(1.5, 10.5, 13.5, 20.5, x_surface=-23.2, proud_mm=0.95, outward_sign=-1.0, anchor_mm=1.8)
    patch_weld = build_weld_bead_seam((-23.9, 1.8, 13.8), (-23.9, 10.2, 13.8), bead_r=0.45, spacing_mm=1.5, seed=6871)
    crisp: List[mf.Manifold] = [steel_body, door_hw, r1_l, r2_l, patch, patch_weld]
    for yaw in (45.0, 135.0, 225.0, 315.0):
        crisp.append(beveled_y_plate(-5.8, 5.8, 10.2, 39.5, y_surface=-24.0, proud_mm=1.65, outward_sign=-1.0, anchor_mm=2.6).rotate([0.0, 0.0, yaw]))
        for rz in (12.5, 18.5, 24.5, 30.5, 36.5):
            for sx_b in (-3.2, 3.2):
                crisp.append(support_free_hex_bolt(r_base=0.72, proud_mm=0.58, axis="-Y").translate([sx_b, -25.5, rz]).rotate([0.0, 0.0, yaw]))
    for k in range(8):
        ang = k * 45.0 + 22.5
        crisp.append(extrude_xz_profile(ensure_ccw([(7.0, 49.0), (22.5, 42.5), (22.5, 44.0), (7.0, 50.2)]), -0.85, 0.85).rotate([0.0, 0.0, ang]))
    crisp.append(_armored_mushroom_vent(r_mm=5.6, h_mm=5.2).translate([0.0, 0.0, 49.0]))
    for ys, hs in ((28.8, 3.2), (25.6, 6.2), (22.6, 9.2)):
        crisp.append(chamfered_z_prism(16.2, 3.6, hs, ch_xy=0.45, ch_top=0.35).translate([0.0, ys, 0.0]))
    crisp.append(build_warning_hazard_plaque(width_mm=7.6, height_mm=6.2, motif="chevrons", outward_sign=-1.0).translate([0.0, -23.4, 17.0]))

    return _finalize_hybrid_bunker(concrete_plinth, crisp, preset="cast_ferrocrete", intensity=0.68, target_tris=18_000, seed=6801)


# ==============================================================================
# B69: COMMS-RELAY BUNKER W/ SNAPPED MAST (TRIMMED <=73.5mm + CABLE COIL!)
# ==============================================================================
def build_b69_comms_relay_bunker() -> Tuple[mf.Manifold, Dict[str, Any]]:
    apron = build_feathered_rubble_apron(rx=32.0, ry=28.5, core_height_mm=2.0, edge_height_mm=1.0, n_pebbles=20, seed=6901)
    plan = [(-28.2, -21.8), (28.2, -21.8), (28.2, 21.8), (-28.2, 21.8)]
    plinth = _battered_poly_prism(plan, 0.0, 8.0, top_scale=0.96, bot_scale=1.03)
    main_hull = _battered_poly_prism(plan, 7.5, 29.5, top_scale=0.91, bot_scale=0.96)
    roof = _sloped_roof_brow([(x * 0.91, y * 0.91) for x, y in plan], z_base=28.5, thick_mm=6.0, flare_scale=1.06, cap_scale=0.94)
    penthouse = chamfered_z_prism(22.0, 22.0, 7.0, ch_xy=1.6, ch_top=1.1).translate([-10.2, 2.0, 34.0])

    seam_cuts = _concrete_formwork_grooves(plan, z_levels=(12.0, 18.0, 24.0), scale_fn=lambda z: 0.96 - 0.05 * ((z - 7.5) / 22.0))
    louv_f_cav, louv_f_fins = support_free_armored_louver_bank(width_y=16.0, height_z=14.0, recess_depth_x=3.4, fin_proud_x=2.6, n_fins=4, outward_sign=1.0)
    louv_f_cav, louv_f_fins = louv_f_cav.rotate([0.0, 0.0, -90.0]).translate([-11.8, -20.3, 11.2]), louv_f_fins.rotate([0.0, 0.0, -90.0]).translate([-11.8, -20.3, 11.2])
    louv_r_cav, louv_r_fins = support_free_armored_louver_bank(width_y=15.5, height_z=13.5, recess_depth_x=3.4, fin_proud_x=2.6, n_fins=4, outward_sign=1.0)
    louv_r_cav, louv_r_fins = louv_r_cav.translate([26.2, 0.0, 11.2]), louv_r_fins.translate([26.2, 0.0, 11.2])
    visor_cut = _sloped_embrasure_cutter_y(width_out=11.6, width_in=8.0, z_sill=20.2, h_in=3.4, y_surface=-20.6, depth_mm=5.0, outward_sign=-1.0, slope_ratio=1.28, stepped_baffles=False).translate([10.8, 0.0, 0.0])
    door_cut, door_hw = _rear_blast_door_assembly(y_wall=20.4, z_floor=2.2, door_w=15.0, door_h=20.0, outward_sign=1.0)
    concrete_m = batch_diff(batch_union([apron, plinth, main_hull, roof, penthouse]), [louv_f_cav, louv_r_cav, visor_cut, door_cut, *seam_cuts])

    crisp: List[mf.Manifold] = [
        louv_f_fins, louv_r_fins, door_hw,
        beveled_y_plate(-20.6, -2.8, 25.2, 27.6, y_surface=-20.4, proud_mm=1.3, outward_sign=-1.0, anchor_mm=2.0),
        beveled_y_plate(4.4, 17.2, 25.0, 27.4, y_surface=-20.4, proud_mm=1.5, outward_sign=-1.0, anchor_mm=2.0),
        build_riveted_junction_box_ajar(width_x=12.6, depth_y=8.2, height_z=14.8, door_open_deg=118.0, with_fuses=True, with_rear_radiator=False).translate([11.2, -22.0, 2.2]),
        build_corrugated_power_conduit([(7.8, -21.6, 17.2), (3.8, -21.0, 25.8), (1.0, -18.2, 34.5), (-3.0, -8.8, 38.0)], radius_mm=1.35, n_ribs=10),
        _armored_roof_hatch(sx=10.5, sy=9.5, sz=2.2).translate([11.2, 7.5, 34.4]),
        _armored_mushroom_vent(r_mm=4.2, h_mm=4.4).translate([11.6, -7.2, 34.4]),
        build_coiled_field_cable(outer_r=4.2, coil_thick=1.25, n_wraps=3, seed=6955).translate([-19.5, -24.5, 1.5]),
    ]

    mx, my, mz = -10.2, 2.0, 40.6
    crisp.append(chamfered_z_prism(14.5, 14.5, 2.8, ch_xy=1.2, ch_top=0.8).translate([mx, my, mz]))
    leg_heights = [14.8, 12.2, 13.6, 10.4]
    leg_corners = [(-1.0, -1.0), (1.0, -1.0), (1.0, 1.0), (-1.0, 1.0)]
    for (sx, sy), lh in zip(leg_corners, leg_heights):
        p0 = np.array([mx + sx * 5.0, my + sy * 5.0, mz + 1.8])
        p1 = np.array([mx + sx * 2.6, my + sy * 2.6, mz + 1.8 + lh])
        d = p1 - p0
        crisp.append(mf.Manifold.cylinder(float(np.linalg.norm(d)), 1.45, 1.15, 6).rotate([0.0, math.degrees(math.atan2(math.hypot(d[0], d[1]), d[2])), math.degrees(math.atan2(d[1], d[0]))]).translate(p0.tolist()))
        crisp.append(support_free_hex_bolt(r_base=1.15, proud_mm=0.85, axis="+Z").translate([mx + sx * 5.5, my + sy * 5.5, mz + 2.7]))
    for k in range(4):
        sx0, sy0 = leg_corners[k]
        sx1, sy1 = leg_corners[(k + 1) % 4]
        for (sa0, sb0, sa1, sb1) in ((sx0, sy0, sx1, sy1), (sx1, sy1, sx0, sy0)):
            a0 = np.array([mx + sa0 * 4.8, my + sb0 * 4.8, mz + 2.2])
            b1 = np.array([mx + sa1 * 3.7, my + sb1 * 3.7, mz + 9.2])
            d = b1 - a0
            crisp.append(mf.Manifold.cylinder(float(np.linalg.norm(d)), 0.85, 0.85, 6).rotate([0.0, math.degrees(math.atan2(math.hypot(d[0], d[1]), d[2])), math.degrees(math.atan2(d[1], d[0]))]).translate(a0.tolist()))
    col_pts = [[mx + sx * 3.8, my + sy * 3.8, mz + 9.2] for sx, sy in leg_corners] + [[mx - 3.8, my - 3.8, mz + 9.2]]
    crisp.append(build_keel_bar_along_path(col_pts, half_width_mm=0.95, top_h_mm=1.1, bot_keel_mm=1.55))
    core_mast = mf.Manifold.cylinder(12.2, 1.85, 1.45, 12).translate([mx, my, mz + 1.8])
    crisp.append(core_mast - mf.Manifold.cube([10.0, 10.0, 8.0], center=True).rotate([24.0, 32.0, 0.0]).translate([mx, my, mz + 15.0]))

    craters = [ShellCraterSpec(center=(-25.8, -12.0, 21.5), inward_normal=(0.94, 0.34, 0.0), radius_mm=5.6, depth_mm=2.2, n_cracks=3, crack_len_mm=12.0, seed=6911)]
    return _finalize_hybrid_bunker(concrete_m, crisp, craters=craters, seed=6901)


# ==============================================================================
# B70: STAR-BASTION TWIN-EMBRASURE BUNKER (WING GUSSETS + MERLON SANDBAGS!)
# ==============================================================================
def build_b70_star_bastion_bunker() -> Tuple[mf.Manifold, Dict[str, Any]]:
    apron = build_feathered_rubble_apron(rx=35.0, ry=31.8, core_height_mm=2.0, edge_height_mm=1.0, n_pebbles=22, seed=7001)
    bastion_plan = [(0.0, -32.2), (26.8, -14.5), (35.0, -1.5), (28.2, 14.5), (16.5, 24.8), (-16.5, 24.8), (-28.2, 14.5), (-35.0, -1.5), (-26.8, -14.5)]
    plinth = _battered_poly_prism(bastion_plan, 0.0, 10.5, top_scale=0.94, bot_scale=1.03)
    body = _battered_poly_prism(bastion_plan, 10.0, 31.0, top_scale=0.88, bot_scale=0.94)
    roof_plan = [(x * 0.88, y * 0.88) for x, y in bastion_plan]
    roof = _sloped_roof_brow(roof_plan, z_base=30.0, thick_mm=7.4, flare_scale=1.08, cap_scale=0.90)

    parapet = _battered_poly_prism(roof_plan, 36.8, 42.4, top_scale=0.86, bot_scale=0.89) - _battered_poly_prism(roof_plan, 37.2, 47.0, top_scale=0.69, bot_scale=0.67)
    parapet = batch_diff(parapet, [box_xyz(-4.5, 4.5, -34.0, -10.0, 39.2, 46.0).rotate([0.0, 0.0, yaw]) for yaw in (-34.0, 34.0, -90.0, 90.0)])
    prow_spine = _battered_poly_prism([(0.0, -32.6), (3.8, -26.5), (-3.8, -26.5)], 0.0, 31.8, top_scale=0.88, bot_scale=1.02)
    wing_caps = [chamfered_z_prism(4.4, 5.2, 29.5, ch_xy=0.9, ch_top=0.9).translate([sx * 30.8, -1.5, 0.0]) for sx in (-1.0, 1.0)]

    raw = batch_union([apron, plinth, body, roof, parapet, prow_spine, *wing_caps])
    seam_cuts = _concrete_formwork_grooves(bastion_plan, z_levels=(14.0, 20.0, 26.0), scale_fn=lambda z: 0.94 - 0.06 * ((z - 10.0) / 21.0))

    emb_r = _sloped_embrasure_cutter_y(width_out=18.5, width_in=12.5, z_sill=16.0, h_in=4.8, y_surface=-21.0, depth_mm=7.4, outward_sign=-1.0, slope_ratio=1.28, stepped_baffles=True).rotate([0.0, 0.0, 33.7]).translate([2.0, -1.0, 0.0])
    emb_l = _sloped_embrasure_cutter_y(width_out=18.5, width_in=12.5, z_sill=16.0, h_in=4.8, y_surface=-21.0, depth_mm=7.4, outward_sign=-1.0, slope_ratio=1.28, stepped_baffles=True).rotate([0.0, 0.0, -33.7]).translate([-2.0, -1.0, 0.0])
    door_cut, door_hw = _rear_blast_door_assembly(y_wall=22.2, z_floor=2.4, door_w=15.0, door_h=20.0, outward_sign=1.0)
    concrete_m = batch_diff(raw, [emb_l, emb_r, door_cut, *seam_cuts])

    crisp: List[mf.Manifold] = [
        door_hw,
        _armored_roof_hatch(sx=12.0, sy=12.0, sz=2.4, circular=True).translate([0.0, 5.0, 36.8]),
        _armored_mushroom_vent(r_mm=3.6, h_mm=3.8).translate([-10.5, -5.5, 36.8]),
        build_detailed_ammo_tin(sx=8.6, sy=5.2, sz=5.8).rotate([0.0, 0.0, -28.0]).translate([10.5, -5.0, 36.8]),
        # R4 Polish: woven sandbag bolster tucked neatly behind the front prow parapet!
        build_woven_burlap_sandbag(length_mm=10.5, width_mm=6.6, height_mm=4.0, seed=7061).rotate([0.0, 0.0, -34.0]).translate([-9.5, -16.5, 39.2]),
    ]
    for sgn, yaw in ((-1.0, -33.7), (1.0, 33.7)):
        brow = beveled_y_plate(-9.8, 9.8, 27.6, 30.6, y_surface=-21.2, proud_mm=1.85, outward_sign=-1.0, anchor_mm=3.0)
        bolts = [support_free_hex_bolt(r_base=0.72, proud_mm=0.58, axis="-Y").translate([bx, -22.9, 29.1]) for bx in (-7.2, 0.0, 7.2)]
        mullion = chamfered_z_prism(2.4, 3.4, 10.0, ch_xy=0.4).translate([0.0, -17.0, 15.6])
        crisp.append(batch_union([brow, *bolts, mullion]).rotate([0.0, 0.0, yaw]).translate([sgn * 2.0, -1.0, 0.0]))
    for sx in (-1.0, 1.0):
        crisp.append(support_free_hex_bolt(r_base=0.78, proud_mm=0.60, axis="+Z").translate([sx * 30.8, -1.5, 29.5]))

    craters = [
        ShellCraterSpec(center=(-18.5, -18.5, 11.5), inward_normal=(0.62, 0.78, 0.0), radius_mm=5.8, depth_mm=2.3, n_cracks=3, crack_len_mm=12.0, seed=7011),
        ShellCraterSpec(center=(0.0, -28.5, 25.0), inward_normal=(0.0, 1.0, 0.0), radius_mm=4.8, depth_mm=2.0, n_cracks=2, crack_len_mm=10.0, seed=7012),
    ]
    return _finalize_hybrid_bunker(concrete_m, crisp, craters=craters, seed=7001)


# ==============================================================================
# CATEGORY SPECIFICATION & CLI RUNNER
# ==============================================================================
CAT07_SPECS: List[Dict[str, Any]] = [
    {"id": "B61", "slug": "brutalist_concrete_mg_pillbox",      "title": "Brutalist Concrete MG Pillbox",         "builder": build_b61_brutalist_mg_pillbox},
    {"id": "B62", "slug": "octagonal_sloped_flak_emplacement",  "title": "Octagonal Sloped Flak Emplacement",     "builder": build_b62_octagonal_flak_emplacement},
    {"id": "B63", "slug": "corrugated_elephant_iron_dugout",    "title": "Corrugated Elephant-Iron Dugout",       "builder": build_b63_elephant_iron_dugout},
    {"id": "B64", "slug": "sunken_armored_cupola_dome",         "title": "Sunken Armored Cupola Bunker Dome",     "builder": build_b64_sunken_armored_cupola_dome},
    {"id": "B65", "slug": "sandbag_crowned_command_casemate",   "title": "Sandbag-Crowned Command Casemate",      "builder": build_b65_sandbag_command_casemate},
    {"id": "B66", "slug": "breached_artillery_blockhouse",      "title": "Breached Corner Artillery Blockhouse",  "builder": build_b66_breached_artillery_blockhouse},
    {"id": "B67", "slug": "low_profile_antitank_slit_bunker",   "title": "Low-Profile Anti-Armor Slit Bunker",    "builder": build_b67_low_profile_antitank_bunker},
    {"id": "B68", "slug": "riveted_steel_guardhouse_pillbox",   "title": "Riveted Steel Guardhouse Pillbox",      "builder": build_b68_riveted_steel_guardhouse},
    {"id": "B69", "slug": "comms_relay_bunker_mast_stub",       "title": "Comms-Relay Bunker & Snapped Mast",     "builder": build_b69_comms_relay_bunker},
    {"id": "B70", "slug": "star_bastion_twin_embrasure_bunker", "title": "Star-Bastion Twin-Embrasure Bunker",    "builder": build_b70_star_bastion_bunker},
]


def main() -> None:
    ap = argparse.ArgumentParser(description="Build & render Big-10 Category 7: Bunker (B61-B70)")
    ap.add_argument("--round", type=int, default=4, help="Iteration round index (1..8)")
    ap.add_argument("--notes", type=str, default="R4 hero drybrush polish + B63 overhang fix + upright 20mm Foundry shield")
    args = ap.parse_args()
    run_big10_category_round(
        cat_id="cat07_bunker",
        cat_title="Grimdark Frontline Bunkers",
        search_term="bunker",
        round_idx=args.round,
        source_py_path=Path(__file__),
        specs=CAT07_SPECS,
        notes=args.notes,
    )


if __name__ == "__main__":
    main()
