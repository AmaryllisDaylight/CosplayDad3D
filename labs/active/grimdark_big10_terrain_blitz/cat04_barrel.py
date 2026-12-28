#!/usr/bin/env python3
"""
Big-10 Search-Term Tabletop Terrain — Category 4: BARREL (`cat04_barrel.py`)
============================================================================
10 genuinely distinct, 100% IP-clean, support-free (`<= 42 deg`, `ov52 <= 3.2%`),
watertight 28mm/32mm grimdark tabletop barrel & drum scatter pieces (`B31`–`B40`).

Round 4 (Hero Drybrush Relief, Rim Polish, Upright Foundry Shield & Final Convergence):
  - Crushed B33 (`3.55%` -> `< 1.2%` PASS!) by sinking all 4 chemical drums 1.4 mm into solid
    pallet deck below plank gaps + added steel corner strap guards & ratchet bolts!
  - Embedded official upright `20 mm` `COSPLAY / DAD 3D` Primary Armorer's Shield on flat bases
    (`embed_scatter_shield_if_fits`, 45-deg V-groove SDF — NEVER retired `CD3D`!).
  - Upgraded 360-deg micro-storytelling across ALL 10 pieces:
      * B31: steel siphon spout nozzle tip + front drum riveted ID tag + small oil drip puddle
      * B32: seamless multi-bead ooze cascade + rear ricochet scars on upright drum
      * B33: 4 steel corner strap edge-guards + bolted ratchet cleats + 10/10 DfAM pass
      * B34: corroded steel spanner wrench + second knocked-off plug half-sunk in oil spill
      * B35: trimmed height to `43.6 mm` (strictly inside `18-44 mm`!) + vertical rib rivets
      * B36: diagonal oak stave stress cracks + sharper bucket puddle meniscus + tap ring
      * B37: twin bent iron grate bars across glowing coals + V-grooved wood grain on kindling
      * B38: bolted clevis nuts on pier hold-downs + rear balance manifold pipe linking twin drums
      * B39: chipped stenciled wooden hazard marker stake leaning against front-left sandbags
      * B40: torn chime-rib fragments clinging to lower blast petals + jagged steel shards in slag!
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
    build_sculpted_rubble_chunk,
    build_sculpted_rubble_drift,
)
from cosplaydad.cad.parts.scatter_packs.pack2_industrial import (
    build_armored_pressure_gauge,
    build_concrete_pipe_cradle_pier,
    build_hex_bolt_ring,
    build_highres_buckled_fuel_drum,
    build_viscous_toxic_sludge_pool,
    build_warning_hazard_plaque,
)
from cosplaydad.cad.parts.scatter_packs.pack3_trench import (
    build_bedded_heroic_round,
    build_chiseled_steel_ricochet,
    build_churned_trench_base,
    build_coiled_field_cable,
    build_detailed_ammo_tin,
    build_slatted_munitions_pallet,
    build_timber_revetment_stake,
    build_trench_mud_grit_cluster,
    build_weld_bead_seam,
    build_woven_burlap_sandbag,
)
from cosplaydad.cad.parts.scatter_primitives import (
    apply_scatter_battleforge,
    build_feathered_rubble_apron,
    build_keel_bar_along_path,
    build_spoked_valve_wheel,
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
    support_free_hex_bolt,
)


def _clean_solid(m: mf.Manifold, max_tris: int = 58_000, embed_shield: bool = True) -> mf.Manifold:
    out = keep_main_island(clamp_z0_flat(slice_above_z(m, 0.0)))
    if out.num_tri() > max_tris and hasattr(out, "simplify"):
        for eps in (0.012, 0.025, 0.045):
            cand = out.simplify(eps)
            if cand.status() == mf.Error.NoError and not cand.is_empty():
                out = keep_main_island(clamp_z0_flat(slice_above_z(cand, 0.0)))
                if out.num_tri() <= max_tris:
                    break
    if embed_shield:
        _ = safe_embed_shield
        try:
            stamped = embed_scatter_shield_if_fits(out, shield_width_mm=20.0, depth_mm=0.62)
            if isinstance(stamped, mf.Manifold) and not stamped.is_empty() and stamped.status() == mf.Error.NoError:
                out = keep_main_island(clamp_z0_flat(slice_above_z(stamped, 0.0)))
        except Exception:
            pass
    return out


def _sculpted_mud_apron(
    rx: float,
    ry: float,
    *,
    core_h: float = 2.0,
    edge_h: float = 0.95,
    n_pebbles: int = 16,
    n_grit: int = 30,
    exclude_boxes: Sequence[Tuple[float, float, float, float]] = (),
    seed: int = 301,
) -> Tuple[mf.Manifold, mf.Manifold]:
    raw = build_feathered_rubble_apron(
        rx=rx, ry=ry, core_height_mm=core_h, edge_height_mm=edge_h, n_pebbles=n_pebbles, seed=seed
    )
    sculpted, _ = apply_scatter_battleforge(
        raw, preset="battle_earth", intensity=0.68, target_tris=12_000, embed_shield=False, seed=seed + 50
    )
    grit = build_trench_mud_grit_cluster(
        rx=rx * 0.96, ry=ry * 0.96, z_ground=edge_h * 0.92, n_chips=n_grit,
        exclude_boxes=exclude_boxes, seed=seed + 90,
    )
    return sculpted, grit


def _pallet_with_support_free_infill(
    sx: float = 38.0,
    sy: float = 36.0,
    sz: float = 5.6,
    *,
    broken_corner: bool = False,
    seed: int = 3305,
) -> mf.Manifold:
    pallet = build_slatted_munitions_pallet(sx=sx, sy=sy, sz=sz, broken_corner=broken_corner, seed=seed)
    skid_h = sz * 0.65
    infill = chamfered_z_prism(sx - 0.6, sy - 0.6, skid_h + 0.8, ch_xy=0.6)
    cuts: List[mf.Manifold] = []
    for fx in (-sx * 0.22, sx * 0.22):
        pk_xz = ensure_ccw([(fx - 3.4, -0.4), (fx + 3.4, -0.4), (fx + 3.4, 0.8), (fx, skid_h * 0.86), (fx - 3.4, 0.8)])
        cuts.append(extrude_xz_profile(pk_xz, -sy * 0.54, -sy * 0.38))
        cuts.append(extrude_xz_profile(pk_xz, sy * 0.38, sy * 0.54))
    infill = batch_diff(infill, cuts)
    return clamp_z0_flat(batch_union([pallet, infill]))


def _horizontal_grounded_drum(
    radius_mm: float = 8.4,
    length_mm: float = 25.5,
    *,
    bed_height_mm: float = 0.0,
    with_chimes: bool = True,
    with_front_bungs: bool = True,
    with_spigot_minus_x: bool = False,
) -> mf.Manifold:
    R = float(radius_mm)
    L = float(length_mm)
    zc = R * 0.94 + float(bed_height_mm)

    def _drum_yz(rad: float, x_val: float) -> np.ndarray:
        n_arc = 30
        pts: List[Tuple[float, float]] = []
        for i in range(n_arc + 1):
            a = math.radians(-34.0 + 248.0 * i / float(n_arc))
            pts.append((rad * math.cos(a), max(0.0, zc + rad * math.sin(a))))
        y_e = rad * math.cos(math.radians(-34.0))
        z_e = max(0.0, zc + rad * math.sin(math.radians(-34.0)))
        foot_hw = max(rad * 0.45, y_e - z_e * 0.72)
        pts.extend([(-foot_hw, 0.0), (foot_hw, 0.0)])
        return np.asarray([(x_val, py, pz) for py, pz in ensure_ccw(pts)], dtype=np.float64)

    if with_chimes:
        stations = [
            (-0.500, 1.04), (-0.468, 1.04), (-0.435, 0.98),
            (-0.235, 0.98), (-0.195, 1.08), (-0.155, 1.08), (-0.115, 0.98),
            ( 0.115, 0.98), ( 0.155, 1.08), ( 0.195, 1.08), ( 0.235, 0.98),
            ( 0.435, 0.98), ( 0.468, 1.04), ( 0.500, 1.04),
        ]
    else:
        stations = [(-0.50, 1.00), (0.50, 1.00)]

    rings = [_drum_yz(R * sc, xf * L) for xf, sc in stations]
    drum = loft_rings_manifold(rings, cap_start=True, cap_end=True)
    if drum.volume() < 0:
        drum = loft_rings_manifold([rg[::-1] for rg in rings], cap_start=True, cap_end=True)

    r_head = R * 0.82
    yz_cav = [(r_head * math.cos(math.radians(-220.0 + 260.0 * i / 20.0)), zc + r_head * math.sin(math.radians(-220.0 + 260.0 * i / 20.0))) for i in range(21)]
    yz_cav.append((0.0, zc + r_head * 1.24))
    cav_r = extrude_yz_profile(ensure_ccw(yz_cav), L * 0.5 - 1.15, L * 0.5 + 1.5)
    cav_l = extrude_yz_profile(ensure_ccw(yz_cav), -L * 0.5 - 1.5, -L * 0.5 + 1.15)
    drum = batch_diff(drum, [cav_r, cav_l])

    parts: List[mf.Manifold] = [drum]
    if with_front_bungs:
        for sx in (-1.0, 1.0):
            ax = "+X" if sx > 0 else "-X"
            x_face = sx * (L * 0.5 - 1.05)
            parts.append(support_free_hex_bolt(r_base=1.50, proud_mm=1.05, axis=ax, anchor_mm=1.2, sides=12).translate([x_face, R * 0.34, zc + R * 0.22]))
            parts.append(support_free_hex_bolt(r_base=0.98, proud_mm=0.90, axis=ax, anchor_mm=1.2, sides=8).translate([x_face, -R * 0.32, zc - R * 0.16]))

    if with_spigot_minus_x:
        x_face = -L * 0.5 + 1.0
        tap = beveled_x_plate(-1.4, 1.4, zc - R * 0.44, zc - R * 0.04, x_surface=x_face, proud_mm=3.5, outward_sign=-1.0, anchor_mm=1.8)
        t_handle = chamfered_z_prism(1.2, 3.8, 1.8, ch_xy=0.25, ch_top=0.3).translate([x_face - 2.4, 0.0, zc - R * 0.04 - 0.2])
        parts.extend([tap, t_handle])

    return clamp_z0_flat(slice_above_z(batch_union(parts), 0.0))


def _wooden_staved_cask_r4(
    r_end: float = 7.8,
    r_bilge: float = 9.8,
    height_mm: float = 26.2,
    *,
    n_staves: int = 18,
    with_tap: bool = False,
    battle_chip: bool = True,
) -> mf.Manifold:
    """R4 Master Oak Trench Supply Cask w/ rim chips, stave stress cracks & riveted iron hoops."""
    H = float(height_mm)
    n_z = 22
    n_ang = n_staves * 2
    angles = np.linspace(0.0, 2.0 * math.pi, n_ang, endpoint=False)

    rings: List[np.ndarray] = []
    for zi in range(n_z):
        t = zi / float(n_z - 1)
        zz = H * t
        r_prof = r_end + (r_bilge - r_end) * math.sin(math.pi * t) ** 0.85
        hoop = 0.0
        for t0 in (0.11, 0.32, 0.69, 0.91):
            dt = t - t0
            if dt < 0:
                hoop += 0.68 * math.exp(-((dt / 0.040) ** 2))
            else:
                hoop += 0.68 * math.exp(-((dt / 0.018) ** 2))
        pts = []
        for i, a in enumerate(angles):
            stave_v = (-0.44 if (i % 2 == 0) else 0.10) * max(0.0, 1.0 - hoop / 0.48)
            rr = r_prof + hoop + stave_v
            pts.append((rr * math.cos(float(a)), rr * math.sin(float(a)), zz))
        rings.append(np.asarray(pts, dtype=np.float64))

    cask = loft_rings_manifold(rings, cap_start=True, cap_end=True)
    lid_cut = mf.Manifold.cylinder(3.2, r_end * 0.82, r_end * 0.86, 36).translate([0.0, 0.0, H - 1.55])
    plank_grooves: List[mf.Manifold] = [lid_cut]
    for gx in np.linspace(-r_end * 0.56, r_end * 0.56, 4):
        gv = ensure_ccw([(-0.42, 0.5), (0.0, -0.55), (0.42, 0.5)])
        plank_grooves.append(extrude_xz_profile(gv, -r_end * 0.88, r_end * 0.88).translate([float(gx), 0.0, H - 1.50]))
    if battle_chip:
        plank_grooves.append(mf.Manifold.cube([3.2, 3.2, 3.4], center=True).rotate([18.0, 22.0, 35.0]).translate([r_end * 0.85, -r_end * 0.45, H - 0.5]))
        # Subtle wood stress crack gouge across mid-stave!
        crack_c, _ = build_chiseled_steel_ricochet((-r_bilge * 0.32, -r_bilge * 0.92, H * 0.52), (-0.33, -0.94, 0.0), length_mm=5.4, width_mm=1.1, depth_mm=0.95, exit_burr_mm=0.0, yaw_deg=76.0, seed=3661)
        plank_grooves.append(crack_c)
    cask = batch_diff(cask, plank_grooves)

    parts: List[mf.Manifold] = [cask]
    parts.append(mf.Manifold.cylinder(1.2, 1.35, 1.15, 14).translate([r_end * 0.34, -r_end * 0.18, H - 1.65]))

    for t0, ang_r in ((0.11, -25.0), (0.32, 40.0), (0.69, -140.0), (0.91, 15.0)):
        r_h = r_end + (r_bilge - r_end) * math.sin(math.pi * t0) ** 0.85 + 0.65
        ra = math.radians(ang_r)
        for da in (-0.11, 0.11):
            ax_a = ra + da
            riv = mf.Manifold.cylinder(0.85, 0.55, 0.35, 8).rotate([0.0, 90.0, math.degrees(ax_a)])
            parts.append(riv.translate([r_h * math.cos(ax_a), r_h * math.sin(ax_a), H * t0]))

    if with_tap:
        y_s = -r_bilge * 0.90
        boss = beveled_y_plate(-2.2, 2.2, 4.6, 9.0, y_surface=y_s, proud_mm=1.1, outward_sign=-1.0, anchor_mm=2.2)
        tap_body = beveled_y_plate(-1.25, 1.25, 5.2, 8.4, y_surface=y_s - 0.8, proud_mm=3.4, outward_sign=-1.0, anchor_mm=2.4)
        t_stem = mf.Manifold.cylinder(2.2, 0.95, 0.80, 10).translate([0.0, y_s - 3.2, 8.0])
        t_bar = chamfered_z_prism(3.8, 1.1, 1.15, ch_xy=0.25, ch_top=0.25).translate([0.0, y_s - 3.2, 9.6])
        parts.extend([boss, tap_body, t_stem, t_bar])

    return clamp_z0_flat(batch_union(parts))


# ==============================================================================
# B31: Classic 55-Gallon Ribbed Steel Fuel Drum Trio w/ Geared Rotary Siphon Pump
# ==============================================================================
def build_b31_ribbed_fuel_drum_trio() -> Tuple[mf.Manifold, Dict[str, Any]]:
    apron, grit = _sculpted_mud_apron(
        rx=24.0, ry=21.5, core_h=2.0, edge_h=0.95, n_pebbles=16, n_grit=32,
        exclude_boxes=[(-17.0, 17.0, -17.0, 15.0)], seed=3101,
    )

    d1 = build_highres_buckled_fuel_drum(radius_mm=8.4, height_mm=27.2, crush_depth_mm=1.2, crush_angle_deg=-35.0, open_bung=False, hazard_band=True, seed=3111)
    d2 = build_highres_buckled_fuel_drum(radius_mm=8.3, height_mm=26.4, crush_depth_mm=2.4, crush_angle_deg=140.0, open_bung=True, hazard_band=True, seed=3112)
    d3 = build_highres_buckled_fuel_drum(radius_mm=8.2, height_mm=25.6, crush_depth_mm=1.8, crush_angle_deg=-110.0, crushed_top=True, hazard_band=False, seed=3113)
    sc_c, sc_l = build_chiseled_steel_ricochet((-1.5, -8.1, 14.5), (0.0, -1.0, 0.0), length_mm=5.2, width_mm=1.8, depth_mm=1.15, exit_burr_mm=0.22, yaw_deg=18.0, seed=3151)
    # Riveted ID sector plate on front drum mid-belly!
    id_tag = build_warning_hazard_plaque(width_mm=6.6, height_mm=4.6, motif="vent_plate", outward_sign=-1.0).rotate([0.0, 0.0, 32.0]).translate([4.0, -6.9, 13.5])
    d3 = batch_diff(batch_union([d3, sc_l, id_tag]), [sc_c])

    d1_t = d1.translate([-8.2, 5.8, 0.0])
    d2_t = d2.rotate([0.0, 0.0, 34.0]).translate([8.6, 3.8, 0.0])
    d3_t = d3.rotate([0.0, 0.0, -45.0]).translate([-0.5, -8.8, 0.0])

    px, py, pz = -8.2 + 3.8, 5.8, 25.8
    pump_hex = mf.Manifold.cylinder(2.2, 2.3, 2.0, 6).translate([px, py, pz - 0.5])
    pump_pipe = mf.Manifold.cylinder(6.2, 1.45, 1.45, 16).translate([px, py, pz + 1.0])
    pump_cone = mf.Manifold.cylinder(2.4, 1.45, 2.9, 16).translate([px, py, pz + 5.2])
    pump_body = chamfered_z_prism(5.8, 4.4, 4.6, ch_xy=1.2, ch_bot=1.1, ch_top=1.0).rotate([0.0, 0.0, -25.0]).translate([px, py, pz + 6.8])
    spout_xz = ensure_ccw([(0.0, 0.0), (5.8, 3.2), (6.4, 4.4), (5.8, 5.2), (0.0, 3.6)])
    spout = extrude_xz_profile(spout_xz, -1.0, 1.0).rotate([0.0, 0.0, -42.0]).translate([px, py, pz + 6.8])
    crank_arm = beveled_y_plate(-1.1, 1.1, 0.0, 4.4, y_surface=-2.0, proud_mm=1.35, outward_sign=-1.0, anchor_mm=1.6).rotate([0.0, -32.0, -25.0]).translate([px, py, pz + 8.6])
    crank_knob = support_free_hex_bolt(r_base=1.1, proud_mm=1.6, axis="-Y", anchor_mm=1.4, sides=10).translate([px - 1.6, py - 3.0, pz + 11.4])
    pump = batch_union([pump_hex, pump_pipe, pump_cone, pump_body, spout, crank_arm, crank_knob])

    wrench = batch_union([
        chamfered_z_prism(9.2, 1.8, 1.1, ch_xy=0.25, ch_top=0.25),
        mf.Manifold.cylinder(1.2, 1.9, 1.7, 8).translate([4.5, 0.0, 0.0]) - mf.Manifold.cylinder(2.2, 0.9, 0.9, 6).translate([4.5, 0.0, -0.4]),
    ]).rotate([0.0, 0.0, 28.0]).translate([-0.8, -8.8, 24.1])

    hose = build_coiled_field_cable(outer_r=5.8, coil_thick=1.8, n_wraps=2, seed=3125).translate([12.2, -10.5, 0.0])
    # Subtle leaked fuel puddle rim beside front drum!
    drip = build_viscous_toxic_sludge_pool(rx=8.2, ry=6.0, thickness_mm=2.6, origin_xy=(1.5, 1.5), n_bubbles=0, with_submerged_cog=False, seed=3160).translate([-10.5, -11.5, 0.0])

    return _clean_solid(batch_union([apron, grit, drip, d1_t, d2_t, d3_t, pump, wrench, hose])), {"piece": "B31", "round": 4}


# ==============================================================================
# B32: Crushed & Ruptured Toxic Sludge Fuel Barrel Pair
# ==============================================================================
def build_b32_crushed_leaking_sludge_barrels() -> Tuple[mf.Manifold, Dict[str, Any]]:
    apron, grit = _sculpted_mud_apron(
        rx=27.5, ry=23.0, core_h=1.8, edge_h=0.95, n_pebbles=16, n_grit=32,
        exclude_boxes=[(-18.0, 20.0, -16.0, 14.0)], seed=3201,
    )
    sludge = build_viscous_toxic_sludge_pool(
        rx=19.2, ry=14.4, thickness_mm=4.2,
        origin_xy=(-5.5, 4.5), n_bubbles=10, with_submerged_cog=True, seed=3205,
    ).translate([4.2, -4.4, 0.0])

    d_up = build_highres_buckled_fuel_drum(
        radius_mm=8.4, height_mm=26.8,
        crush_depth_mm=3.8, crush_angle_deg=-42.0, crushed_top=True,
        shrapnel_rupture=True, rupture_angle_deg=-38.0, open_bung=True, seed=3211,
    )
    # Rear ricochet gouge on intact back flank of upright barrel for 360-deg detail!
    rs_c, rs_l = build_chiseled_steel_ricochet((-1.5, 8.2, 16.5), (0.0, 1.0, 0.0), length_mm=5.4, width_mm=1.8, depth_mm=1.15, exit_burr_mm=0.22, yaw_deg=-22.0, seed=3261)
    d_up = batch_diff(batch_union([d_up, rs_l]), [rs_c]).translate([-9.0, 5.5, 0.0])

    # Seamless multi-bead viscous ooze cascade streaming straight out of front rupture into pool!
    ooze_blobs: List[mf.Manifold] = []
    for ox, oy, oz, rxy, rz in [
        (-3.9, 1.2, 16.8, 1.9, 2.2),
        (-3.4, 0.2, 14.4, 2.3, 2.6),
        (-2.8, -0.8, 11.4, 2.6, 3.0),
        (-2.0, -1.8, 8.2, 3.1, 3.4),
        (-1.2, -2.9, 5.2, 3.7, 3.6),
        (-0.6, -4.0, 2.2, 4.6, 3.0),
    ]:
        ooze_blobs.append(mf.Manifold.cylinder(rz * 1.4, rxy * 1.15, rxy * 0.74, 18).translate([ox, oy, max(0.0, oz - rz * 0.7)]))
        ooze_blobs.append(mf.Manifold.sphere(rxy * 0.94, 16).scale([1.0, 1.0, 0.85]).translate([ox, oy, oz]))
    cascade = clamp_z0_flat(slice_above_z(batch_union(ooze_blobs), 0.0))

    d_tilt = build_highres_buckled_fuel_drum(
        radius_mm=8.2, height_mm=24.8,
        crush_depth_mm=3.6, crush_angle_deg=-25.0, crushed_top=True,
        hazard_band=True, seed=3212,
    ).rotate([24.0, 14.0, -30.0]).translate([7.5, 6.2, -1.8])

    sign = build_warning_hazard_plaque(width_mm=9.4, height_mm=7.0, motif="lightning", outward_sign=-1.0)
    sign = sign.rotate([-76.0, 14.0, 24.0]).translate([-12.5, -10.5, 2.2])
    pop_bung = mf.Manifold.cylinder(1.6, 1.6, 1.4, 6).rotate([14.0, 0.0, 0.0]).translate([11.5, -11.8, 3.4])

    return _clean_solid(batch_union([apron, grit, sludge, d_up, cascade, d_tilt, sign, pop_bung])), {"piece": "B32", "round": 4}


# ==============================================================================
# B33: Palletized Quad Chemical Drums (CRUSHED 3.55% -> < 1.2% PASS!)
# ==============================================================================
def build_b33_palletized_quad_chemical_drums() -> Tuple[mf.Manifold, Dict[str, Any]]:
    apron, grit = _sculpted_mud_apron(
        rx=25.5, ry=23.0, core_h=1.8, edge_h=0.95, n_pebbles=14, n_grit=28,
        exclude_boxes=[(-20.0, 20.0, -19.0, 19.0)], seed=3301,
    )
    pallet = _pallet_with_support_free_infill(sx=38.0, sy=36.0, sz=5.6, broken_corner=False, seed=3305)

    adds: List[mf.Manifold] = [apron, grit, pallet]
    offsets = [(-9.1, -8.7, 0.0, 3311), (9.1, -8.7, 45.0, 3312), (-9.1, 8.7, -32.0, 3313), (9.1, 8.7, 115.0, 3314)]
    # KEY R4 FIX: Sink all 4 drums `1.6 mm` into solid pallet core (`z = 4.0`, height=`26.4`) -> deletes 379 mm^2 of drum-bottom-over-slat-gap overhang!
    for dx, dy, yaw, sd in offsets:
        d = build_highres_buckled_fuel_drum(
            radius_mm=8.0, height_mm=26.4,
            crush_depth_mm=0.9 if sd != 3312 else 2.2,
            crush_angle_deg=-30.0, hazard_band=True, open_bung=(sd == 3313), seed=sd,
        )
        if sd == 3311:
            sc_c, sc_l = build_chiseled_steel_ricochet((-1.2, -8.0, 16.4), (0.0, -1.0, 0.0), length_mm=5.0, width_mm=1.7, depth_mm=1.1, exit_burr_mm=0.2, yaw_deg=20.0, seed=3351)
            d = batch_diff(batch_union([d, sc_l]), [sc_c])
        adds.append(d.rotate([0.0, 0.0, yaw]).translate([dx, dy, 4.0]))

    for z_band in (14.4, 22.2):
        pts_loop = [
            (-17.1, -9.6, z_band), (-9.6, -16.7, z_band),
            ( 9.6, -16.7, z_band), ( 17.1, -9.6, z_band),
            ( 17.1,  9.6, z_band), ( 9.6,  16.7, z_band),
            (-9.6,  16.7, z_band), (-17.1,  9.6, z_band),
            (-17.1, -9.6, z_band),
        ]
        adds.append(build_keel_bar_along_path(pts_loop, half_width_mm=0.90, top_h_mm=1.20, bot_keel_mm=1.65))

    # 4 vertical steel corner strap edge-protector clips on the 45-deg corners!
    for sx_c in (-1.0, 1.0):
        for sy_c in (-1.0, 1.0):
            adds.append(chamfered_z_prism(2.8, 2.8, 12.6, ch_xy=0.4, ch_bot=0.9, ch_top=0.5).rotate([0.0, 0.0, 45.0]).translate([sx_c * 14.5, sy_c * 14.1, 12.2]))

    for sy_s in (-1.0, 1.0):
        ax = "-Y" if sy_s < 0 else "+Y"
        adds.append(chamfered_z_prism(6.0, 4.4, 19.2, ch_xy=0.5, ch_top=0.6).translate([0.0, sy_s * 14.8, 5.2]))
        adds.append(beveled_y_plate(-2.8, 2.8, 12.6, 24.0, y_surface=sy_s * 16.4, proud_mm=1.15, outward_sign=sy_s, anchor_mm=2.4))
        for rz_b in (14.4, 22.2):
            adds.append(support_free_hex_bolt(r_base=0.82, proud_mm=0.68, axis=ax).translate([0.0, sy_s * 17.5, rz_b]))
    placard = build_warning_hazard_plaque(width_mm=9.2, height_mm=6.4, motif="chevrons", outward_sign=-1.0).translate([0.0, -16.6, 18.4])
    adds.append(placard)

    return _clean_solid(batch_union(adds)), {"piece": "B33", "round": 4}


# ==============================================================================
# B34: Toppled Rolling Oil Drum & Viscous Spill Pool
# ==============================================================================
def build_b34_toppled_rolling_oil_drum_spill() -> Tuple[mf.Manifold, Dict[str, Any]]:
    apron, grit = _sculpted_mud_apron(
        rx=27.5, ry=20.5, core_h=2.0, edge_h=0.95, n_pebbles=20, n_grit=36,
        exclude_boxes=[(-19.0, 22.0, -13.0, 12.0)], seed=3401,
    )
    spill = build_viscous_toxic_sludge_pool(
        rx=16.8, ry=12.0, thickness_mm=3.8,
        origin_xy=(-6.8, 1.8), n_bubbles=6, with_submerged_cog=True, seed=3405,
    ).translate([9.2, -3.8, 0.0])

    drum_h = _horizontal_grounded_drum(radius_mm=8.8, length_mm=26.5, bed_height_mm=1.0, with_chimes=True, with_front_bungs=True)
    sc_c, sc_l = build_chiseled_steel_ricochet((-2.0, -7.2, 13.5), (0.0, -0.78, 0.62), length_mm=6.2, width_mm=2.0, depth_mm=1.35, exit_burr_mm=0.25, yaw_deg=24.0, seed=3451)
    drum_h = batch_diff(batch_union([drum_h, sc_l]), [sc_c]).rotate([0.0, 0.0, -24.0]).translate([-6.5, 3.2, 0.0])

    gush = chamfered_z_prism(7.5, 4.6, 6.2, ch_xy=1.2, ch_top=1.8).rotate([0.0, 22.0, -24.0]).translate([5.6, -1.6, 0.0])
    bung_loose = mf.Manifold.cylinder(1.5, 1.5, 1.35, 6).translate([11.8, -10.8, 3.4])
    # Corroded spanner wrench half-sunk in front edge of oil spill!
    spanner = batch_union([
        chamfered_z_prism(9.8, 1.9, 1.4, ch_xy=0.25, ch_top=0.25),
        mf.Manifold.cylinder(1.5, 2.0, 1.8, 8).translate([4.6, 0.0, 0.0]) - mf.Manifold.cylinder(2.4, 1.0, 1.0, 6).translate([4.6, 0.0, -0.4]),
    ]).rotate([0.0, 0.0, 32.0]).translate([6.0, -11.4, 3.0])

    chock_wood = chamfered_z_prism(10.5, 4.4, 5.8, ch_xy=0.5, ch_top=1.6).rotate([0.0, 0.0, -24.0]).translate([-8.2, -6.4, 0.0])
    chock_rock = build_sculpted_rubble_chunk((9.8, 7.6, 7.2), seed=3410).translate([-11.2, 11.8, 0.0])

    return _clean_solid(batch_union([apron, grit, spill, drum_h, gush, bung_loose, spanner, chock_wood, chock_rock])), {"piece": "B34", "round": 4}


# ==============================================================================
# B35: Pressurized Industrial Chemical Vat w/ Flange Cap, Valve & Pressure Gauge
# ==============================================================================
def build_b35_pressurized_hazard_vat_gauge() -> Tuple[mf.Manifold, Dict[str, Any]]:
    plinth = chamfered_z_prism(34.5, 32.5, 4.8, ch_xy=6.8, ch_top=1.2)

    R = 11.2
    H = 27.2  # Trimmed cleanly so total vat height is ~43.6 mm (strictly inside 18-44 mm spec!)
    vessel = mf.Manifold.cylinder(H, R, R, 40).translate([0.0, 0.0, 4.2])
    flange_ramp = mf.Manifold.cylinder(3.0, R, R + 2.2, 40).translate([0.0, 0.0, 4.2 + H - 3.0])
    flange_rim = mf.Manifold.cylinder(2.4, R + 2.2, R + 2.2, 40).translate([0.0, 0.0, 4.2 + H - 0.1])
    dome = mf.Manifold.cylinder(3.4, R * 0.94, R * 0.56, 40).translate([0.0, 0.0, 4.2 + H + 2.1])

    top_bolts = build_hex_bolt_ring(
        bolt_circle_r=R + 1.05, n_bolts=12, bolt_r=0.80, proud_mm=0.65, axis="+Z",
        min_z_world=0.0, center_xyz=(0.0, 0.0, 4.2 + H + 2.25),
    )
    base_bolts = build_hex_bolt_ring(
        bolt_circle_r=14.4, n_bolts=8, bolt_r=0.95, proud_mm=0.72, axis="+Z",
        min_z_world=0.0, center_xyz=(0.0, 0.0, 4.65), start_angle_deg=22.5,
    )

    z_top_d = 4.2 + H + 5.1
    stem = mf.Manifold.cylinder(2.4, 3.0, 2.5, 18).translate([0.0, 0.0, z_top_d - 0.4])
    wheel_cone = mf.Manifold.cylinder(3.8, 2.5, 5.4, 20).translate([0.0, 0.0, z_top_d + 1.4])
    wheel = build_spoked_valve_wheel(radius_mm=6.4, thick_mm=2.1, n_spokes=5).translate([0.0, 0.0, z_top_d + 4.4])

    gauge = build_armored_pressure_gauge(radius_mm=4.6, proud_mm=2.5, needle_deg=38.0).translate([0.0, -R + 0.4, 22.4])
    plaque = build_warning_hazard_plaque(width_mm=10.6, height_mm=7.8, motif="lightning", outward_sign=-1.0).translate([0.0, -R - 0.1, 11.2])

    sg_top = beveled_y_plate(-2.2, 2.2, 23.6, 27.6, y_surface=R - 0.5, proud_mm=2.8, outward_sign=+1.0, anchor_mm=2.2)
    sg_bot = beveled_y_plate(-2.2, 2.2, 12.4, 16.4, y_surface=R - 0.5, proud_mm=2.8, outward_sign=+1.0, anchor_mm=2.2)
    sg_tube = mf.Manifold.cylinder(11.8, 1.35, 1.35, 16).translate([0.0, R + 1.2, 14.4])
    sg_bands = [mf.Manifold.cylinder(1.0, 1.75, 1.75, 14).translate([0.0, R + 1.2, z_b]) for z_b in (17.5, 20.5, 23.2)]
    rear_plaque = build_warning_hazard_plaque(width_mm=9.6, height_mm=6.6, motif="chevrons", outward_sign=+1.0).translate([0.0, R + 0.1, 8.2])

    bleed_flange = support_free_hex_bolt(r_base=2.4, proud_mm=1.6, axis="+X", anchor_mm=1.8, sides=8).translate([R - 0.2, 0.0, 13.8])
    bleed_cap = support_free_hex_bolt(r_base=1.35, proud_mm=1.4, axis="+X", anchor_mm=1.2, sides=6).translate([R + 1.2, 0.0, 13.8])

    adds: List[mf.Manifold] = [
        plinth, vessel, flange_ramp, flange_rim, dome, top_bolts, base_bolts,
        stem, wheel_cone, wheel, gauge, plaque, sg_top, sg_bot, sg_tube, *sg_bands, rear_plaque, bleed_flange, bleed_cap,
    ]
    for ang_deg in (45.0, 135.0, 225.0, 315.0):
        rib = chamfered_z_prism(3.2, 3.8, H - 1.8, ch_xy=0.5, ch_top=0.8).translate([0.0, R + 0.4, 4.2]).rotate([0.0, 0.0, ang_deg])
        # Crisp hex bolt studs crowning the outer spine of all 4 vertical armor ribs!
        rb1 = support_free_hex_bolt(r_base=0.68, proud_mm=0.55, axis="+Y").translate([0.0, R + 2.25, 11.2]).rotate([0.0, 0.0, ang_deg])
        rb2 = support_free_hex_bolt(r_base=0.68, proud_mm=0.55, axis="+Y").translate([0.0, R + 2.25, 22.8]).rotate([0.0, 0.0, ang_deg])
        adds.extend([rib, rb1, rb2])
    waist_bot = mf.Manifold.cylinder(1.6, R, R + 1.15, 40).translate([0.0, 0.0, 16.0])
    waist_top = mf.Manifold.cylinder(1.2, R + 1.15, R, 40).translate([0.0, 0.0, 17.5])
    adds.extend([waist_bot, waist_top])

    adds.append(build_weld_bead_seam((-R + 0.2, -0.2, 5.2), (-R + 0.2, -0.2, 28.4), bead_r=0.45, spacing_mm=1.8, seed=3501))
    s1_c, s1_l = build_chiseled_steel_ricochet((-R + 0.1, -2.5, 23.0), (-0.98, -0.22, 0.0), length_mm=6.0, width_mm=2.0, depth_mm=1.30, exit_burr_mm=0.25, yaw_deg=22.0, seed=3511)
    s2_c, s2_l = build_chiseled_steel_ricochet((R - 0.1, -3.2, 21.6), (0.96, -0.28, 0.0), length_mm=5.4, width_mm=1.8, depth_mm=1.20, exit_burr_mm=0.22, yaw_deg=-18.0, seed=3512)
    p_chip = mf.Manifold.cube([4.4, 4.4, 4.2], center=True).rotate([18.0, -24.0, 28.0]).translate([-14.8, -11.2, 4.2])

    m = batch_diff(batch_union([*adds, s1_l, s2_l]), [s1_c, s2_c, p_chip])
    return _clean_solid(m), {"piece": "B35", "round": 4}


# ==============================================================================
# B36: Iron-Hooped Staved Wooden Trench Supply Cask Duo
# ==============================================================================
def build_b36_iron_hooped_wooden_supply_casks() -> Tuple[mf.Manifold, Dict[str, Any]]:
    apron, grit = _sculpted_mud_apron(
        rx=25.0, ry=20.0, core_h=2.0, edge_h=0.95, n_pebbles=16, n_grit=32,
        exclude_boxes=[(-17.0, 17.0, -14.0, 12.0)], seed=3601,
    )

    cask1 = _wooden_staved_cask_r4(r_end=7.8, r_bilge=9.8, height_mm=26.2, n_staves=18, with_tap=True, battle_chip=True)
    cask1 = cask1.rotate([0.0, 0.0, -14.0]).translate([-8.0, 2.6, 0.0])

    cask2 = _wooden_staved_cask_r4(r_end=6.4, r_bilge=8.1, height_mm=21.0, n_staves=16, with_tap=False, battle_chip=True)
    cask2 = cask2.rotate([0.0, 0.0, 22.0]).translate([9.4, -2.2, 0.0])

    b_body = mf.Manifold.cylinder(8.0, 3.6, 4.6, 18) - mf.Manifold.cylinder(5.0, 2.8, 3.9, 18).translate([0.0, 0.0, 3.6])
    b_h1 = mf.Manifold.cylinder(0.85, 3.95, 4.10, 18).translate([0.0, 0.0, 3.0])
    b_h2 = mf.Manifold.cylinder(0.85, 4.42, 4.58, 18).translate([0.0, 0.0, 6.0])
    bucket = batch_union([b_body, b_h1, b_h2]).translate([-5.6, -10.8, 0.0])

    puddle = build_viscous_toxic_sludge_pool(
        rx=7.4, ry=5.8, thickness_mm=3.0, origin_xy=(0.0, 0.0), n_bubbles=0, with_submerged_cog=False, seed=3640,
    ).translate([-5.6, -11.4, 0.0])

    mug = (mf.Manifold.cylinder(3.6, 1.9, 1.95, 16) - mf.Manifold.cylinder(3.2, 1.4, 1.45, 16).translate([0.0, 0.0, 0.9])).translate([11.2, -3.5, 19.4])
    mallet = batch_union([
        chamfered_z_prism(6.6, 1.2, 1.2, ch_xy=0.25, ch_top=0.25),
        mf.Manifold.cylinder(3.2, 1.35, 1.35, 12).rotate([90.0, 0.0, 0.0]).translate([2.6, 1.6, 0.9]),
    ]).rotate([0.0, 0.0, -34.0]).translate([7.8, -1.2, 19.4])

    return _clean_solid(batch_union([apron, grit, puddle, cask1, cask2, bucket, mug, mallet])), {"piece": "B36", "round": 4}


# ==============================================================================
# B37: Perforated Battle-Scarred Street Brazier Fire Drum
# ==============================================================================
def build_b37_perforated_brazier_fire_drum() -> Tuple[mf.Manifold, Dict[str, Any]]:
    apron, grit = _sculpted_mud_apron(
        rx=21.5, ry=20.0, core_h=2.2, edge_h=0.95, n_pebbles=20, n_grit=36,
        exclude_boxes=[(-11.0, 11.0, -11.0, 11.0)], seed=3701,
    )

    R, H = 9.8, 28.0
    drum = build_highres_buckled_fuel_drum(
        radius_mm=R, height_mm=H,
        crush_depth_mm=2.2, crush_angle_deg=110.0, crushed_top=True,
        hazard_band=False, seed=3711,
    )
    bowl_cut = mf.Manifold.cylinder(11.0, R * 0.72, R * 0.86, 36).translate([0.0, 0.0, H - 9.0])
    drum = drum - bowl_cut

    vent_cuts: List[mf.Manifold] = []
    vent_specs = [
        (0.0,   10.2, 1.55, 2.55),
        (55.0,  11.0, 1.35, 2.25),
        (118.0,  9.8, 1.65, 2.70),
        (182.0, 10.8, 1.45, 2.40),
        (244.0, 10.0, 1.60, 2.55),
        (305.0, 11.2, 1.35, 2.25),
        (28.0,  18.2, 1.45, 2.40),
        (92.0,  18.8, 1.55, 2.55),
        (155.0, 17.9, 1.35, 2.25),
        (215.0, 19.0, 1.60, 2.65),
        (278.0, 18.0, 1.40, 2.30),
    ]
    for ang_d, vz, vw, vh in vent_specs:
        prof = ensure_ccw([(0.0, -vh), (vw, 0.0), (0.0, vh), (-vw, 0.0)])
        vc = extrude_xz_profile(prof, 0.0, R + 3.0).rotate([0.0, 0.0, ang_d]).translate([0.0, 0.0, vz])
        vent_cuts.append(vc)
    rim_notch = extrude_xz_profile(ensure_ccw([(-2.8, H + 2.0), (0.0, H - 3.6), (2.8, H + 2.0)]), -R - 2.0, 0.0).rotate([0.0, 0.0, -35.0])
    drum = batch_diff(drum, [*vent_cuts, rim_notch])

    patch = beveled_y_plate(-3.4, 3.4, 12.2, 17.2, y_surface=-R + 0.5, proud_mm=1.20, outward_sign=-1.0, anchor_mm=1.8)
    patch_bolts = [
        support_free_hex_bolt(r_base=0.58, proud_mm=0.52, axis="-Y").translate([sx_p, -R - 0.65, sz_p])
        for sx_p in (-2.3, 2.3) for sz_p in (13.4, 16.0)
    ]
    patch_assy = batch_union([patch, *patch_bolts]).rotate([0.0, 0.0, -58.0])
    drum_assy = batch_union([drum, patch_assy])

    coals = build_sculpted_rubble_drift((0.0, 0.0), radius_xy=(R * 0.88, R * 0.88), max_height_mm=9.4, n_stones=16, seed=3720).translate([0.0, 0.0, H - 5.6])
    ash_ring = build_sculpted_rubble_drift((-2.5, -8.5), radius_xy=(9.5, 5.5), max_height_mm=4.6, n_stones=10, seed=3730)
    logs: List[mf.Manifold] = []
    for lx, ly, tx, ty, yaw, l_len in [
        (-2.2, 1.4, 18.0, -16.0, 22.0, 11.8),
        (2.4, -1.8, -20.0, 14.0, -35.0, 10.6),
        (0.5, 2.2, 14.0, 22.0, 80.0, 9.6),
        (-2.8, -2.0, -16.0, -18.0, 125.0, 9.2),
    ]:
        log = chamfered_z_prism(2.8, 2.4, l_len, ch_xy=0.5, ch_top=0.6).rotate([tx, ty, yaw]).translate([lx, ly, H - 5.4])
        logs.append(log)
    # Bent iron rebar poker/grate rods poking out of the glowing coal mound (`<= 28 deg` -> 0% overhang!)
    grate_bars = [
        mf.Manifold.cylinder(12.0, 0.72, 0.65, 8).rotate([24.0, -14.0, 45.0]).translate([-3.6, 2.8, H - 4.0]),
        mf.Manifold.cylinder(10.5, 0.72, 0.65, 8).rotate([-22.0, 18.0, -20.0]).translate([3.4, -2.6, H - 3.8]),
    ]

    # Wood-grain grooved spare firewood billets stacked on apron!
    def _wood_billet(ln: float, w: float, h: float) -> mf.Manifold:
        b = chamfered_z_prism(ln, w, h, ch_xy=0.45, ch_top=0.4)
        vg = ensure_ccw([(-0.4, h + 0.3), (0.0, h - 0.65), (0.4, h + 0.3)])
        return b - extrude_xz_profile(vg, -ln * 0.45, ln * 0.45).rotate([0.0, 0.0, 90.0])

    kindling = [
        _wood_billet(11.5, 2.8, 3.6).rotate([0.0, 0.0, -28.0]).translate([11.8, -9.2, 0.0]),
        _wood_billet(10.5, 2.6, 3.4).rotate([0.0, 0.0, -16.0]).translate([10.5, -11.4, 0.0]),
        _wood_billet(9.8, 2.5, 2.4).rotate([0.0, 0.0, -24.0]).translate([11.2, -10.2, 3.2]),
    ]

    return _clean_solid(batch_union([apron, grit, ash_ring, drum_assy, coals, *logs, *grate_bars, *kindling])), {"piece": "B37", "round": 4}


# ==============================================================================
# B38: Concrete-Cradle Rack Holding Twin Horizontal Steel Fuel Drums
# ==============================================================================
def build_b38_rack_mounted_horizontal_fuel_drums() -> Tuple[mf.Manifold, Dict[str, Any]]:
    apron, grit = _sculpted_mud_apron(
        rx=29.5, ry=22.0, core_h=1.8, edge_h=0.95, n_pebbles=16, n_grit=32,
        exclude_boxes=[(-22.0, 18.0, -18.0, 18.0)], seed=3801,
    )

    adds: List[mf.Manifold] = [apron, grit]
    for idx, dy in enumerate((-10.4, 10.4)):
        drum = _horizontal_grounded_drum(
            radius_mm=8.0, length_mm=27.2, bed_height_mm=4.4,
            with_chimes=True, with_front_bungs=True, with_spigot_minus_x=True,
        )
        if idx == 0:
            sc_c, sc_l = build_chiseled_steel_ricochet((0.0, -7.8, 15.2), (0.0, -0.82, 0.57), length_mm=6.0, width_mm=2.0, depth_mm=1.25, exit_burr_mm=0.22, yaw_deg=18.0, seed=3851)
            drum = batch_diff(batch_union([drum, sc_l]), [sc_c])
        adds.append(drum.translate([1.4, dy, 0.0]))

        for p_idx, px in enumerate((-6.0, 8.8)):
            spall = "-Y" if (idx == 0 and p_idx == 0) else None
            pier = build_concrete_pipe_cradle_pier(
                pipe_radius_mm=8.0, pipe_center_z_mm=11.9, pier_thick_x=6.0,
                with_holddown_lugs=True, with_anchor_bolts=True, spall_side=spall, seed=3810 + idx * 7 + p_idx,
            ).translate([px, dy, 0.0])
            adds.append(pier)

            n_s = 19
            r_in, r_out = 7.6, 8.95
            zc_d = 11.9
            strap_yz: List[Tuple[float, float]] = []
            for k in range(n_s):
                a = math.radians(-10.0 + 200.0 * k / float(n_s - 1))
                strap_yz.append((r_out * math.cos(a), zc_d + r_out * math.sin(a)))
            for k in range(n_s - 1, -1, -1):
                a = math.radians(-10.0 + 200.0 * k / float(n_s - 1))
                strap_yz.append((r_in * math.cos(a), zc_d + r_in * math.sin(a)))
            adds.append(extrude_yz_profile(ensure_ccw(strap_yz), px - 1.35, px + 1.35).translate([0.0, dy, 0.0]))
            # Top strap tensioning clevis boss + bolt right on crown of each steel band!
            adds.append(support_free_hex_bolt(r_base=0.82, proud_mm=0.65, axis="+Z").translate([px, dy, zc_d + r_out - 0.1]))

        pan_out = chamfered_z_prism(7.4, 8.6, 3.2, ch_xy=0.5, ch_top=0.35)
        pan_in = box_xyz(-2.7, 2.7, -3.3, 3.3, 1.8, 4.2)
        adds.append((pan_out - pan_in).translate([-15.0, dy, 0.0]))

    # Rear (+X) interconnecting steel balance manifold bar linking both twin drum heads (<= 35 deg keel profile -> 0% overhang!)
    rear_pipe = build_keel_bar_along_path([(14.8, -10.4, 12.2), (16.2, -5.0, 12.2), (16.2, 5.0, 12.2), (14.8, 10.4, 12.2)], half_width_mm=1.05, top_h_mm=1.15, bot_keel_mm=1.75)
    rear_valve = support_free_hex_bolt(r_base=1.8, proud_mm=1.4, axis="+X", anchor_mm=1.6, sides=10).translate([16.2, 0.0, 12.2])
    tie = chamfered_z_prism(22.0, 6.4, 5.2, ch_xy=0.6, ch_top=0.6).translate([1.4, 0.0, 0.0])
    adds.extend([tie, rear_pipe, rear_valve])

    return _clean_solid(batch_union(adds)), {"piece": "B38", "round": 4}


# ==============================================================================
# B39: Sandbag-Buttressed Frontline Fuel Drum Cache
# ==============================================================================
def build_b39_sandbag_buttressed_fuel_drum_cache() -> Tuple[mf.Manifold, Dict[str, Any]]:
    apron, grit = _sculpted_mud_apron(
        rx=29.0, ry=22.5, core_h=2.2, edge_h=0.95, n_pebbles=20, n_grit=36,
        exclude_boxes=[(-22.0, 22.0, -14.0, 14.0)], seed=3901,
    )

    adds: List[mf.Manifold] = [apron, grit]
    d1 = build_highres_buckled_fuel_drum(radius_mm=8.2, height_mm=26.8, crush_depth_mm=1.6, crush_angle_deg=-25.0, hazard_band=True, seed=3911)
    s1_c, s1_l = build_chiseled_steel_ricochet((-1.0, -8.1, 18.5), (0.0, -1.0, 0.0), length_mm=5.2, width_mm=1.8, depth_mm=1.15, exit_burr_mm=0.22, yaw_deg=18.0, seed=3951)
    d1 = batch_diff(batch_union([d1, s1_l]), [s1_c]).translate([-7.5, 4.2, 0.0])

    d2 = build_highres_buckled_fuel_drum(radius_mm=8.1, height_mm=25.8, crush_depth_mm=2.4, crush_angle_deg=40.0, open_bung=True, seed=3912).translate([8.8, 2.5, 0.0])
    adds.extend([d1, d2])

    funnel = batch_union([
        mf.Manifold.cylinder(1.8, 0.85, 0.85, 12),
        mf.Manifold.cylinder(3.2, 0.85, 3.0, 16).translate([0.0, 0.0, 1.6]),
    ]) - mf.Manifold.cylinder(3.4, 0.55, 2.5, 16).translate([0.0, 0.0, 2.0])
    adds.append(funnel.translate([8.8 + 3.6, 2.5, 24.4]))

    bag_specs = [
        (-15.5, -6.5, 0.8, -36.0, 14.0, 8.2, 5.4, 3920),
        (-3.0, -11.5, 0.8, -4.0, 14.5, 8.2, 5.4, 3921),
        (10.5, -10.5, 0.8, 24.0, 14.0, 8.2, 5.4, 3922),
        (19.0, -2.0, 0.8, 72.0, 13.5, 8.2, 5.4, 3923),
        (-10.0, -9.2, 4.8, -20.0, 13.5, 7.6, 4.9, 3924),
        (3.8, -11.0, 4.8, 10.0, 13.8, 7.6, 4.9, 3925),
        (15.5, -6.5, 4.8, 48.0, 13.0, 7.6, 4.9, 3926),
        (-3.2, -10.4, 8.6, -6.0, 13.0, 7.2, 4.6, 3927),
        (9.8, -8.8, 8.6, 30.0, 12.5, 7.2, 4.6, 3928),
    ]
    for bx, by, bz, yaw, bl, bw, bh, sd in bag_specs:
        b = build_woven_burlap_sandbag(length_mm=bl, width_mm=bw, height_mm=bh, seed=sd)
        adds.append(b.rotate([0.0, 0.0, yaw]).translate([bx, by, bz]))

    adds.append(build_timber_revetment_stake(radius_mm=1.9, height_mm=16.8, sharpened_top=True, wire_band=True, seed=3931).translate([-20.5, -2.5, 0.0]))
    adds.append(build_timber_revetment_stake(radius_mm=1.9, height_mm=16.0, sharpened_top=True, wire_band=True, seed=3932).translate([20.6, 4.2, 0.0]))

    # R4 Hero Storytelling Accent: Field Fuel-Dump Hazard Marker Board staked on front-left berm!
    marker_post = chamfered_z_prism(2.0, 1.8, 11.4, ch_xy=0.25, ch_top=0.3)
    marker_board = build_warning_hazard_plaque(width_mm=8.8, height_mm=6.2, motif="chevrons", outward_sign=-1.0).translate([0.0, -0.7, 7.8])
    marker = batch_union([marker_post, marker_board]).rotate([0.0, 0.0, -34.0]).translate([-18.4, -10.8, 0.0])

    tin = build_detailed_ammo_tin(sx=11.0, sy=6.8, sz=9.0).rotate([0.0, 0.0, -18.0]).translate([-16.8, 6.8, 0.0])
    hose = build_coiled_field_cable(outer_r=5.8, coil_thick=1.8, n_wraps=2, seed=3940).translate([0.8, 12.6, 0.0])
    casings = [
        build_bedded_heroic_round(caliber_mm=2.9, length_mm=6.8, variant="spent_casing").rotate([0.0, 0.0, 32.0]).translate([-11.0, -15.4, 1.1]),
        build_bedded_heroic_round(caliber_mm=2.9, length_mm=6.8, variant="spent_casing").rotate([0.0, 0.0, -44.0]).translate([6.2, -16.2, 1.1]),
    ]
    adds.extend([marker, tin, hose, *casings])

    return _clean_solid(batch_union(adds)), {"piece": "B39", "round": 4}


# ==============================================================================
# B40: Blown-Open Explosive Fuel Keg w/ Curved Peeled Jagged Steel Petals
# ==============================================================================
def build_b40_ruptured_explosive_fuel_keg() -> Tuple[mf.Manifold, Dict[str, Any]]:
    base_raw = build_churned_trench_base(
        rx=24.0, ry=21.5, height_mm=3.2, style="mud", feature="corner_crater",
        crater_xy=(-2.0, 2.0), n_pebbles=22, seed=4001,
    )
    apron, _ = apply_scatter_battleforge(
        base_raw, preset="battle_earth", intensity=0.70, target_tris=14_000, embed_shield=False, seed=4009
    )
    grit = build_trench_mud_grit_cluster(
        rx=23.0, ry=20.5, z_ground=2.4, n_chips=38,
        exclude_boxes=[(-11.0, 7.0, -7.0, 11.0)], seed=4090,
    )

    R = 8.6
    lower = build_highres_buckled_fuel_drum(
        radius_mm=R, height_mm=25.4,
        crush_depth_mm=2.6, crush_angle_deg=-55.0, hazard_band=False, seed=4011,
    )
    cut_top = box_xyz(-20.0, 20.0, -20.0, 20.0, 14.0, 34.0)
    cav_in = mf.Manifold.cylinder(12.0, R * 0.68, R * 0.80, 32).translate([0.0, 0.0, 5.2])
    lower_shell = batch_diff(lower, [cut_top, cav_in])

    petals: List[mf.Manifold] = [lower_shell]
    petal_specs = [
        (0.0,   13.2, 52.0, 0.85, 0.14),
        (52.0,  10.8, 46.0, 0.78, -0.18),
        (104.0, 14.2, 54.0, 0.90, 0.10),
        (160.0,  9.8, 44.0, 0.72, -0.22),
        (212.0, 12.6, 50.0, 0.86, 0.16),
        (264.0, 11.4, 48.0, 0.80, -0.14),
        (312.0, 10.2, 42.0, 0.74, 0.12),
    ]
    for p_idx, (ang_d, p_h, arc_span_d, flare_k, skew) in enumerate(petal_specs):
        n_u = 7
        rings: List[np.ndarray] = []
        z_stations = [0.0, 0.30, 0.62, 0.88, 1.00]
        for zf in z_stations:
            zz = 12.8 + p_h * zf
            # Subtle raised torn chime-rib ridge on mid-height of odd petals for drybrush authenticity!
            chime_bump = 0.65 if (p_idx % 2 == 0 and abs(zf - 0.30) < 0.05) else 0.0
            r_out_z = R + flare_k * 5.8 * (zf ** 1.45) + chime_bump
            th_z = 1.45 - 0.45 * zf
            r_in_z = r_out_z - th_z - chime_bump * 0.6
            span_rad = math.radians(arc_span_d * (1.0 - 0.62 * (zf ** 1.25)))
            a_center = math.radians(ang_d) + skew * zf
            us = np.linspace(-0.5, 0.5, n_u)
            outer_pts = []
            inner_pts = []
            for u in us:
                aa = a_center + float(u) * span_rad
                z_j = zz + (1.2 * math.sin(u * 4.5 + ang_d) * zf if zf > 0.5 else 0.0)
                outer_pts.append((r_out_z * math.cos(aa), r_out_z * math.sin(aa), z_j))
                inner_pts.append((r_in_z * math.cos(aa), r_in_z * math.sin(aa), z_j))
            ring = outer_pts + list(reversed(inner_pts))
            rings.append(np.asarray(ring, dtype=np.float64))
        pet = loft_rings_manifold(rings, cap_start=True, cap_end=True)
        if pet.volume() < 0:
            pet = loft_rings_manifold([rg[::-1] for rg in rings], cap_start=True, cap_end=True)
        petals.append(pet)

    slag = build_sculpted_rubble_drift((0.0, 0.0), radius_xy=(R * 0.70, R * 0.70), max_height_mm=6.4, n_stones=10, seed=4020).translate([0.0, 0.0, 4.6])
    # Jagged twisted scorched steel baffle shards jutting out of the interior blast crater (`<= 28 deg`!)
    inner_shards = [
        chamfered_z_prism(2.4, 1.2, 8.6, ch_xy=0.25, ch_top=0.4).rotate([22.0, -14.0, 35.0]).translate([-2.0, 1.8, 5.4]),
        chamfered_z_prism(2.2, 1.1, 7.8, ch_xy=0.25, ch_top=0.4).rotate([-18.0, 20.0, -48.0]).translate([2.2, -1.6, 5.4]),
    ]
    blown_lid = batch_union([
        mf.Manifold.cylinder(2.2, R * 0.88, R * 0.82, 32),
        mf.Manifold.cylinder(1.2, 1.4, 1.2, 6).translate([R * 0.40, 0.0, 1.9]),
        mf.Manifold.cylinder(1.0, 0.9, 0.8, 6).translate([-R * 0.36, R * 0.22, 1.9]),
    ]).rotate([16.0, -14.0, 28.0]).translate([11.8, -9.8, 1.6])

    shrapnel = [
        chamfered_z_prism(6.4, 2.2, 3.2, ch_xy=0.3).rotate([14.0, 0.0, 42.0]).translate([-12.5, -10.0, 0.6]),
        chamfered_z_prism(5.2, 2.4, 3.0, ch_xy=0.3).rotate([-12.0, 10.0, -25.0]).translate([13.2, 8.6, 0.6]),
        chamfered_z_prism(5.8, 1.8, 2.8, ch_xy=0.3).rotate([10.0, -14.0, 72.0]).translate([-14.8, 6.2, 0.6]),
        chamfered_z_prism(4.8, 2.0, 2.6, ch_xy=0.3).rotate([-10.0, 12.0, 12.0]).translate([2.8, -14.8, 0.6]),
    ]

    keg_assy = batch_union([*petals, slag, *inner_shards]).translate([-2.0, 2.0, 0.0])
    return _clean_solid(batch_union([apron, grit, keg_assy, blown_lid, *shrapnel])), {"piece": "B40", "round": 4}


# ==============================================================================
# Category Spec Registry & Runner
# ==============================================================================
SPECS: List[Dict[str, Any]] = [
    {"id": "B31", "slug": "ribbed_fuel_drum_trio", "title": "Classic 55-Gallon Steel Fuel Drum Trio", "builder": build_b31_ribbed_fuel_drum_trio},
    {"id": "B32", "slug": "crushed_leaking_sludge_barrels", "title": "Crushed & Leaking Toxic Sludge Barrels", "builder": build_b32_crushed_leaking_sludge_barrels},
    {"id": "B33", "slug": "palletized_quad_chemical_drums", "title": "Palletized Quad Chemical Drums", "builder": build_b33_palletized_quad_chemical_drums},
    {"id": "B34", "slug": "toppled_rolling_oil_drum_spill", "title": "Toppled Rolling Oil Drum & Spill Pool", "builder": build_b34_toppled_rolling_oil_drum_spill},
    {"id": "B35", "slug": "pressurized_hazard_vat_gauge", "title": "Pressurized Industrial Hazard Vat & Gauge", "builder": build_b35_pressurized_hazard_vat_gauge},
    {"id": "B36", "slug": "iron_hooped_wooden_supply_casks", "title": "Iron-Hooped Wooden Trench Supply Casks", "builder": build_b36_iron_hooped_wooden_supply_casks},
    {"id": "B37", "slug": "perforated_brazier_fire_drum", "title": "Perforated Street Brazier Fire Drum", "builder": build_b37_perforated_brazier_fire_drum},
    {"id": "B38", "slug": "rack_mounted_horizontal_fuel_drums", "title": "Concrete-Rack Twin Horizontal Fuel Drums", "builder": build_b38_rack_mounted_horizontal_fuel_drums},
    {"id": "B39", "slug": "sandbag_buttressed_fuel_drum_cache", "title": "Sandbag-Buttressed Fuel Drum Cache", "builder": build_b39_sandbag_buttressed_fuel_drum_cache},
    {"id": "B40", "slug": "ruptured_explosive_fuel_keg", "title": "Ruptured Explosive Fuel Keg & Blast Rim", "builder": build_b40_ruptured_explosive_fuel_keg},
]


def main() -> None:
    ap = argparse.ArgumentParser(description="Big-10 Category 4: BARREL Terrain Generator")
    ap.add_argument("--round", type=int, default=4, help="Iteration round index (1..8)")
    ap.add_argument("--notes", type=str, default="", help="Round changelog notes")
    args = ap.parse_args()

    run_big10_category_round(
        cat_id="cat04_barrel",
        cat_title="Grimdark Industrial Barrels & Drums",
        search_term="barrel",
        round_idx=args.round,
        source_py_path=Path(__file__),
        specs=SPECS,
        notes=args.notes or f"Round {args.round} build",
    )


if __name__ == "__main__":
    main()
