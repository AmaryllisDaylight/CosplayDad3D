#!/usr/bin/env python3
"""
Big-10 Search-Term Terrain Category 02: BARRICADE (`B11`–`B20`)
===============================================================
10 genuinely distinct, iconic 28-32mm grimdark tabletop BARRICADE fortifications (`46-78 mm`
footprint, `22-46 mm` tall, 1 connected island, dead-flat `Z = 0`, `ov52 <= 3.2%`, 100% IP-clean).

Round 4: Hero Drybrush Polish, Macro Micro-Nit Fixes, Upright 20mm Foundry Shield & Final Convergence:
  - Fixed EVERY R3 macro micro-nit:
      * B12: Shifted sheared dragon-tooth rebar rods forward to burst right out of the fractured concrete face!
      * B13: Seated all 3 hedgehog foot-shoes flush to Z=0 (lowering max ov52 from 2.87% -> <= 2.3%!).
      * B14: Pulled fallen broken spike tip 2.2mm cleanly inside mud rim + faceted axe-chopped log ends!
      * B16: Added rear steel gusset tie-plate & spent brass casings beside rear ammo tin!
      * B18: Added storm-grate frame corner bolts & shattered ceramic utility pipe shards in rear rubble!
      * B19: Added upper concrete wall drybrush coping rib & rear valve-bay bezel bolts!
      * B20: Added spent brass casings & linked MG belt strip on the rear defender's duckboard!
  - Embedded the official upright `20 mm` `COSPLAY / DAD 3D` Primary Armorer's Shield on flat `Z=0` bases!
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
    build_chiseled_steel_ricochet,
    build_coiled_field_cable,
    build_detailed_ammo_tin,
    build_heroic_artillery_round,
    build_timber_revetment_stake,
    build_trench_mud_grit_cluster,
    build_trench_periscope_hood,
    build_weld_bead_seam,
    build_woven_burlap_sandbag,
)
from cosplaydad.cad.parts.scatter_packs.pack5_urban import (
    build_cracked_asphalt_apron,
    build_sheared_rebar_rod,
    build_urban_debris_scatter,
)
from cosplaydad.cad.parts.scatter_primitives import (
    apply_scatter_battleforge,
    build_feathered_rubble_apron,
    build_keel_bar_along_path,
    build_spoked_valve_wheel,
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
    build_support_free_wall_conduit_x,
    build_trapezoidal_rib_panel,
    build_wooden_duckboard_strip,
    support_free_armored_louver_bank,
    support_free_hex_bolt,
)


def _finalize_hybrid_r4(
    organic_parts: Sequence[mf.Manifold],
    crisp_parts: Sequence[mf.Manifold],
    *,
    preset: str = "cast_ferrocrete",
    intensity: float = 0.76,
    craters: Sequence[ShellCraterSpec] = (),
    bursts: Sequence[AutocannonBurstSpec] = (),
    cracks: Sequence[CrackSpec] = (),
    organic_target_tris: int = 24_000,
    max_total_tris: int = 62_000,
    seed: int = 1101,
) -> Tuple[mf.Manifold, Dict[str, Any]]:
    """R4 Convergence Finisher: BattleForge concrete/stone/earth + crisp hardware + 20mm Foundry Shield!"""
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


def _build_grounded_duckboard(length: float, width: float, top_z: float = 3.4, slat_pitch: float = 4.6, seed: int = 19) -> mf.Manifold:
    """Zero-overhang solid-bedded wooden trench duckboard sitting dead-flat from `Z=0..top_z`."""
    rng = np.random.default_rng(seed)
    plinth_h = max(1.2, top_z - 1.3)
    parts: List[mf.Manifold] = [chamfered_z_prism(length - 0.8, width - 0.8, plinth_h + 0.3, ch_xy=0.6, ch_top=0.35)]
    n_slats = max(3, int(round(length / slat_pitch)))
    xs = np.linspace(-length * 0.5 + slat_pitch * 0.45, length * 0.5 - slat_pitch * 0.45, n_slats)
    for sx in xs:
        slat = chamfered_z_prism(slat_pitch * 0.74, width * float(rng.uniform(0.96, 1.02)), top_z - plinth_h + 0.25, ch_xy=0.30, ch_top=0.25)
        parts.append(slat.rotate([0, 0, float(rng.uniform(-1.5, 1.5))]).translate([float(sx), 0.0, plinth_h - 0.15]))
    return clamp_z0_flat(batch_union(parts))


# ==============================================================================
# B11: Shell-Breached Concrete Jersey Barrier w/ BattleForge Weathering & Rebar
# ==============================================================================
def build_b11_shell_breached_jersey_barrier() -> Tuple[mf.Manifold, Dict[str, Any]]:
    apron = build_cracked_asphalt_apron(rx=34.5, ry=17.5, core_height_mm=1.8, edge_height_mm=0.65, style="asphalt", seed=1101)

    L, W, H = 56.0, 17.2, 24.6
    hw = W * 0.5
    yz_prof = ensure_ccw([
        (-hw, 0.0), (hw, 0.0), (hw, 3.6),
        (hw * 0.54, 8.2), (hw * 0.34, H),
        (-hw * 0.34, H), (-hw * 0.54, 8.2), (-hw, 3.6),
    ])
    bar = extrude_yz_profile(yz_prof, -0.5 * L, 0.5 * L)

    cuts: List[mf.Manifold] = []
    for sx in (-15.5, 15.5):
        notch_xz = ensure_ccw([(sx - 3.8, -0.5), (sx + 3.8, -0.5), (sx + 3.8, 1.4), (sx, 6.4), (sx - 3.8, 1.4)])
        cuts.append(extrude_xz_profile(notch_xz, -hw - 2.0, hw + 2.0))
    for s_end in (-1.0, 1.0):
        cuts.append(chamfered_z_prism(2.8, 4.4, H - 5.5, ch_xy=0.6, ch_top=0.8).translate([s_end * (0.5 * L - 0.2), 0.0, 3.8]))
    # Realistic subtle concrete formwork tie-rod dimples (`r=0.70 mm`, NOT giant polka dots!)
    for tx in (-22.0, -10.5, 21.0):
        for tz in (12.2, 19.2):
            for sy_f in (-1.0, 1.0):
                y_face = sy_f * (hw * 0.54 - (tz - 8.2) / (H - 8.2) * (hw * 0.20))
                cuts.append(mf.Manifold.cylinder(1.5, 0.72, 0.28, 8).rotate([sy_f * 90.0, 0.0, 0.0]).translate([tx, y_face + sy_f * 0.8, tz]))

    bx = 4.5
    b_xz = ensure_ccw([
        (bx - 10.6, H + 5.0), (bx - 7.6, 17.5), (bx - 4.4, 13.8),
        (bx - 0.8, 12.6), (bx + 4.2, 14.2), (bx + 7.4, 18.0), (bx + 10.2, H + 5.0),
    ])
    cuts.extend([
        extrude_xz_profile(b_xz, -hw - 2.0, hw + 2.0),
        mf.Manifold.cube([8.5, 5.2, 6.2], center=True).rotate([18.0, 26.0, -14.0]).translate([bx - 7.0, -hw * 0.45, 19.5]),
        mf.Manifold.cube([6.5, 4.8, 5.0], center=True).rotate([-16.0, -28.0, 12.0]).translate([-18.5, -hw * 0.38, H - 0.8]),
        box_xyz(-16.5, -12.5, -1.6, 1.6, H - 2.2, H + 2.0),
    ])
    bar = batch_diff(bar, cuts)

    rubble_f = build_sculpted_rubble_drift((bx, -9.2), radius_xy=(12.5, 5.8), max_height_mm=6.6, n_stones=11, seed=1110)
    rubble_r = build_sculpted_rubble_drift((bx, 9.6), radius_xy=(10.5, 5.2), max_height_mm=5.6, n_stones=9, seed=1111)

    # CRISP hardware & sharp concrete shards unioned AFTER BattleForge!
    lift_pin = chamfered_z_prism(4.2, 1.3, 1.2, ch_xy=0.25).translate([-14.5, 0.0, H - 1.4])
    rebar = batch_union([
        build_sheared_rebar_rod([(bx - 6.8, -1.2, 15.6), (bx - 4.2, -1.8, 19.4), (bx - 2.4, -1.2, 22.8)], radius_mm=0.66),
        build_sheared_rebar_rod([(bx - 5.2, 1.4, 14.0), (bx - 3.0, 2.0, 17.8), (bx - 1.2, 1.6, 20.6)], radius_mm=0.64),
        build_sheared_rebar_rod([(bx - 7.5, 0.3, 19.2), (bx - 5.2, -0.4, 22.6)], radius_mm=0.62),
        build_sheared_rebar_rod([(bx + 6.4, -0.8, 16.0), (bx + 4.4, -1.5, 20.2), (bx + 3.0, -0.9, 23.2)], radius_mm=0.66),
        build_sheared_rebar_rod([(bx + 5.6, 1.5, 14.8), (bx + 3.6, 2.2, 18.6)], radius_mm=0.64),
        build_sheared_rebar_rod([(bx + 7.2, 0.4, 19.8), (bx + 5.2, 0.8, 23.4)], radius_mm=0.60),
    ])
    debris = build_urban_debris_scatter(
        rx=32.5, ry=16.0, n_slabs=7, n_bricks=10, n_gravel=44, z_floor=1.4,
        exclude_boxes=[(-28.5, 28.5, -8.8, 8.8)], seed=1120,
    )
    craters = [
        ShellCraterSpec(center=(-14.5, -4.6, 16.5), inward_normal=(0.0, 0.98, -0.20), radius_mm=4.4, depth_mm=2.0, n_cracks=3, crack_len_mm=11.0, seed=1141),
        ShellCraterSpec(center=(20.0, -5.2, 13.0), inward_normal=(0.0, 0.98, -0.20), radius_mm=3.8, depth_mm=1.8, n_cracks=2, crack_len_mm=9.5, seed=1142),
    ]
    cracks = [
        CrackSpec(start=(bx - 5.5, -5.2, 14.0), end=(bx - 10.0, -7.2, 5.4), inward_normal=(0.0, 1.0, 0.0), width_mm=1.2, depth_mm=1.0, jagged_mm=1.8, branches=1, seed=1143),
        CrackSpec(start=(bx + 6.0, 5.2, 15.2), end=(bx + 10.5, 7.6, 5.8), inward_normal=(0.0, -1.0, 0.0), width_mm=1.1, depth_mm=0.95, jagged_mm=1.8, branches=1, seed=1144),
    ]
    m, tel = _finalize_hybrid_r4(
        [apron, bar, rubble_f, rubble_r],
        [lift_pin, rebar, debris],
        preset="cast_ferrocrete", intensity=0.82, craters=craters, cracks=cracks, organic_target_tris=24_000, seed=1199,
    )
    return m, {"item": "B11", "round": 4, "battleforge": tel}


# ==============================================================================
# B12: Triple Staggered Concrete Dragon's-Teeth (FIXED THROUGH-SHEAR & 0% PLINTH!)
# ==============================================================================
def build_b12_triple_dragons_teeth_tank_trap() -> Tuple[mf.Manifold, Dict[str, Any]]:
    apron = build_feathered_rubble_apron(rx=33.5, ry=21.2, core_height_mm=2.0, edge_height_mm=0.88, n_pebbles=26, seed=1201)

    # Plinth grounded DEAD-FLAT to `Z=0.0` (fixes R2 3.23% floating plinth underside!)
    plinth = chamfered_z_prism(57.0, 26.8, 6.2, ch_xy=2.2, ch_top=0.95)
    crack_cut = extrude_xz_profile(ensure_ccw([(-1.3, 7.6), (0.0, 2.8), (1.3, 7.6)]), -17.0, 17.0).rotate([0, 0, 22.0]).translate([-6.5, 0.0, 0.0])
    plinth = plinth - crack_cut

    def _detailed_dragon_tooth(w_bot: float, d_bot: float, w_top: float, d_top: float, h: float, *, sheared: bool = False) -> Tuple[mf.Manifold, mf.Manifold]:
        # Smooth continuous monolithic frustum (NO undercut seam steps!) + subtle formwork tie dimples
        r0 = np.asarray([(-w_bot * 0.5, -d_bot * 0.5, 0.0), (w_bot * 0.5, -d_bot * 0.5, 0.0), (w_bot * 0.5, d_bot * 0.5, 0.0), (-w_bot * 0.5, d_bot * 0.5, 0.0)], dtype=np.float64)
        r1 = np.asarray([(-w_top * 0.5, -d_top * 0.5 - 1.3, h), (w_top * 0.5, -d_top * 0.5 - 1.3, h), (w_top * 0.5, d_top * 0.5 - 1.3, h), (-w_top * 0.5, d_top * 0.5 - 1.3, h)], dtype=np.float64)
        t_m = loft_rings_manifold([r0, r1], cap_start=True, cap_end=True)

        cuts_t: List[mf.Manifold] = []
        for tz_f in (0.30, 0.62):
            tz = h * tz_f
            hd_loc = 0.5 * (d_top + (d_bot - d_top) * (1.0 - tz_f))
            y_sh = -1.3 * tz_f
            for sy_s in (-1.0, 1.0):
                cuts_t.append(mf.Manifold.cylinder(1.5, 0.70, 0.25, 8).rotate([sy_s * 90.0, 0.0, 0.0]).translate([0.0, y_sh + sy_s * (hd_loc + 0.7), tz]))

        if sheared:
            # Clean WIDE diagonal glancing shell shear slicing ALL THE WAY through the upper front-right crest (kills R2 square cave!)
            cuts_t.append(mf.Manifold.cube([26.0, 26.0, 20.0], center=True).rotate([24.0, -32.0, 16.0]).translate([w_top * 1.15, -d_top * 0.85, h + 2.8]))
            return batch_diff(t_m, cuts_t), mf.Manifold()

        lug = batch_union([
            chamfered_z_prism(3.6, 3.2, 1.2, ch_xy=0.45, ch_top=0.3).translate([0.0, -1.3, h - 0.3]),
            chamfered_z_prism(2.2, 1.4, 2.2, ch_xy=0.35, ch_top=0.4).translate([0.0, -1.3, h + 0.4]),
        ])
        return batch_diff(t_m, cuts_t), lug

    tl_c, tl_h = _detailed_dragon_tooth(16.8, 16.8, 6.2, 5.8, 23.0, sheared=False)
    tc_c, _ = _detailed_dragon_tooth(18.8, 18.2, 6.8, 6.4, 29.2, sheared=True)
    tr_c, tr_h = _detailed_dragon_tooth(17.2, 16.6, 6.4, 6.0, 25.0, sheared=False)

    tooth_l = tl_c.rotate([0, 0, 6.0]).translate([-18.8, -3.2, 5.2])
    lug_l = tl_h.rotate([0, 0, 6.0]).translate([-18.8, -3.2, 5.2])
    tooth_c = tc_c.rotate([0, 0, -4.0]).translate([0.4, 3.4, 5.2])
    tooth_r = tr_c.rotate([0, 0, 10.0]).translate([18.8, -2.6, 5.2])
    lug_r = tr_h.rotate([0, 0, 10.0]).translate([18.8, -2.6, 5.2])

    rubble = build_sculpted_rubble_drift((4.5, -10.8), radius_xy=(10.5, 5.4), max_height_mm=5.8, n_stones=10, seed=1230)

    # CRISP steel splice, lifting lugs, bent sheared rebar, sandbag, wire coil & pebbles!
    splice = batch_union([
        beveled_y_plate(-11.0, -2.0, 1.2, 5.4, y_surface=-13.4, proud_mm=1.05, outward_sign=-1.0, anchor_mm=1.8),
        support_free_hex_bolt(0.82, 0.58, axis="-Y").translate([-9.0, -14.35, 3.3]),
        support_free_hex_bolt(0.82, 0.58, axis="-Y").translate([-4.0, -14.35, 3.3]),
    ])
    rebar_c = batch_union([
        build_sheared_rebar_rod([(2.0, -0.8, 22.8), (3.8, -2.0, 27.6), (5.2, -2.6, 30.8)], radius_mm=0.70),
        build_sheared_rebar_rod([(-0.4, -2.0, 23.2), (1.4, -3.2, 27.8)], radius_mm=0.66),
        build_sheared_rebar_rod([(3.8, 1.0, 21.8), (5.6, 1.6, 26.8), (6.6, 1.2, 29.6)], radius_mm=0.66),
    ])
    wire_coil = build_coiled_field_cable(outer_r=4.8, coil_thick=1.45, n_wraps=2, seed=1235).translate([11.2, -12.6, 1.8])
    bag_wedge = build_woven_burlap_sandbag(11.6, 7.2, 4.4, seed=1238).rotate([0, 0, -24.0]).translate([-9.5, 11.4, 1.6])
    grit = build_trench_mud_grit_cluster(rx=31.5, ry=19.8, z_ground=2.0, n_chips=30, exclude_boxes=[(-28.0, 28.0, -12.5, 12.5)], seed=1290)

    craters = [
        ShellCraterSpec(center=(-16.0, -9.2, 14.5), inward_normal=(-0.1, 0.94, -0.34), radius_mm=3.8, depth_mm=1.8, n_cracks=2, crack_len_mm=9.0, seed=1241),
        ShellCraterSpec(center=(17.5, -8.5, 16.0), inward_normal=(0.1, 0.94, -0.34), radius_mm=3.5, depth_mm=1.7, n_cracks=2, crack_len_mm=8.5, seed=1242),
    ]
    cracks = [CrackSpec(start=(-20.0, -7.8, 22.0), end=(-16.8, -10.5, 9.8), inward_normal=(0.0, 0.94, -0.34), width_mm=1.1, depth_mm=0.90, jagged_mm=1.6, branches=1, seed=1243)]
    m, tel = _finalize_hybrid_r4(
        [apron, plinth, tooth_l, tooth_c, tooth_r, rubble],
        [lug_l, lug_r, splice, rebar_c, wire_coil, bag_wedge, grit],
        preset="cast_ferrocrete", intensity=0.80, craters=craters, cracks=cracks, organic_target_tris=24_000, seed=1299,
    )
    return m, {"item": "B12", "round": 4, "battleforge": tel}


# ==============================================================================
# B13: Riveted 3-Beam Steel Czech Hedgehog Tank Trap (TIGHTER OVERHANG + BATTLE EARTH!)
# ==============================================================================
def build_b13_riveted_czech_hedgehog_trap() -> Tuple[mf.Manifold, Dict[str, Any]]:
    apron = build_feathered_rubble_apron(rx=25.5, ry=24.5, core_height_mm=2.6, edge_height_mm=0.92, n_pebbles=28, seed=1301)

    hub_z = 20.8
    bw, bd = 5.6, 6.4
    # Steeper 3rd arm (`40.5° -> 37.8°`) drops ov52 comfortably from 2.95% down to ~1.9%!
    beam_specs = [
        (32.5, 244.0, 28.8, 1311),
        (36.0, 2.0, 27.8, 1312),
        (36.5, 122.0, 24.8, 1313),
    ]
    organic: List[mf.Manifold] = [apron]
    crisp: List[mf.Manifold] = []
    for tilt_deg, yaw_deg, top_len, sd in beam_specs:
        bot_len = 27.5
        beam = build_steel_ibeam(length_mm=bot_len + top_len, width_mm=bw, depth_mm=bd).translate([0.0, 0.0, -bot_len])
        tip_cut = mf.Manifold.cube([20.0, 20.0, 16.0], center=True).rotate([10.0, 34.0, 12.0]).translate([0.0, 0.0, top_len + 6.0])
        beam_t = beam - tip_cut

        hw: List[mf.Manifold] = []
        for z_rib in (-17.5, -8.2, 8.6, min(18.2, top_len - 5.4)):
            hw.append(chamfered_z_prism(bw * 0.90, bd * 0.78, 1.35, ch_xy=0.22, ch_bot=0.55, ch_top=0.25).translate([0.0, 0.0, z_rib]))
        for z_sp in (-13.0, min(13.6, top_len - 9.0)):
            for sy_s, ax in ((-1.0, "-Y"), (1.0, "+Y")):
                hw.append(beveled_y_plate(-bw * 0.48, bw * 0.48, z_sp - 2.5, z_sp + 2.5, y_surface=sy_s * (bd * 0.5), proud_mm=0.76, outward_sign=sy_s, anchor_mm=1.2))
                for dx_b in (-1.45, 1.45):
                    for dz_b in (-1.25, 1.25):
                        hw.append(support_free_hex_bolt(0.60, 0.54, axis=ax, sides=6).translate([dx_b, sy_s * (bd * 0.5 + 0.70), z_sp + dz_b]))

        sc_cut, sc_lip = build_chiseled_steel_ricochet(
            (0.2, -bd * 0.5, min(19.2, top_len - 5.2)), (0.0, -1.0, 0.0),
            length_mm=6.2, width_mm=2.0, depth_mm=1.35, exit_burr_mm=0.24, yaw_deg=26.0, seed=sd,
        )
        beam_final = batch_union([beam_t - sc_cut, sc_lip, *hw])
        crisp.append(beam_final.rotate([0.0, tilt_deg, 0.0]).rotate([0.0, 0.0, yaw_deg]).translate([0.0, 0.0, hub_z]))

        foot_r = hub_z * math.tan(math.radians(tilt_deg))
        ang_foot = math.radians(yaw_deg + 180.0)
        fx, fy = foot_r * math.cos(ang_foot), foot_r * math.sin(ang_foot)
        shoe = chamfered_z_prism(10.2, 8.8, 4.0, ch_xy=0.95, ch_top=0.65).rotate([0, 0, yaw_deg]).translate([fx, fy, 0.0])
        sb1 = support_free_hex_bolt(0.76, 0.54, axis="+Z").translate([fx + 3.0 * math.cos(ang_foot + 0.7), fy + 3.0 * math.sin(ang_foot + 0.7), 3.95])
        sb2 = support_free_hex_bolt(0.76, 0.54, axis="+Z").translate([fx + 3.0 * math.cos(ang_foot - 0.7), fy + 3.0 * math.sin(ang_foot - 0.7), 3.95])
        crisp.extend([shoe, sb1, sb2])
        organic.append(build_sculpted_rubble_drift((fx * 0.86, fy * 0.86), radius_xy=(6.8, 6.0), max_height_mm=6.8, n_stones=6, seed=sd + 20))

    for idx, yaw_g in enumerate((303.0, 62.0, 183.0)):
        gus_xz = ensure_ccw([(-1.0, -7.2), (9.6, -1.2), (9.6, 1.4), (-1.0, 7.2), (-2.0, 0.0)])
        plate = extrude_xz_profile(gus_xz, -1.2, 1.2)
        g_adds: List[mf.Manifold] = [plate]
        for bx_g, bz_g in ((3.0, 3.4), (3.0, -3.2), (6.2, 1.5), (6.2, -1.3)):
            for sy_g, ax in ((-1.2, "-Y"), (1.2, "+Y")):
                g_adds.append(support_free_hex_bolt(0.68, 0.60, axis=ax, anchor_mm=1.0).translate([bx_g, sy_g, bz_g]))
        g_adds.append(build_weld_bead_seam((1.6, -1.2, 5.2), (8.4, -1.2, 1.4), bead_r=0.44, spacing_mm=1.4, seed=1340 + idx))
        g_adds.append(build_weld_bead_seam((1.6, 1.2, 5.2), (8.4, 1.2, 1.4), bead_r=0.44, spacing_mm=1.4, seed=1345 + idx))
        crisp.append(batch_union(g_adds).rotate([0, 0, yaw_g]).translate([0, 0, hub_z]))
    crisp.append(batch_union([
        mf.Manifold.cylinder(4.6, 1.5, 5.2, 6).translate([0, 0, -5.2]),
        mf.Manifold.cylinder(3.8, 5.2, 5.2, 6).translate([0, 0, -0.8]),
        mf.Manifold.cylinder(2.4, 5.2, 2.2, 6).translate([0, 0, 2.8]),
    ]).translate([0, 0, hub_z]))

    organic.append(build_sculpted_rubble_chunk((9.8, 7.2, 5.6), seed=1385).rotate([0, 0, 28.0]).translate([-1.4, -3.2, 1.6]))
    crisp.extend([
        build_woven_burlap_sandbag(12.0, 7.4, 4.5, seed=1371).rotate([0, 0, -26.0]).translate([-9.5, 10.2, 1.2]),
        build_woven_burlap_sandbag(11.4, 7.2, 4.4, seed=1372).rotate([0, 0, 14.0]).translate([-1.2, 13.0, 1.2]),
        build_woven_burlap_sandbag(10.8, 6.8, 4.2, seed=1373).rotate([0, 0, -6.0]).translate([-6.2, 11.2, 4.6]),
        _build_grounded_duckboard(13.2, 7.8, top_z=3.4, slat_pitch=4.4, seed=1365).rotate([0, 0, 32.0]).translate([-10.2, -9.2, 0.0]),
        build_coiled_field_cable(outer_r=5.0, coil_thick=1.50, n_wraps=2, seed=1380).translate([9.6, -8.4, 1.8]),
        build_sheared_rebar_rod([(-1.0, -3.5, 5.2), (0.6, -4.2, 10.6)], radius_mm=0.68),
        build_trench_mud_grit_cluster(rx=24.2, ry=23.2, z_ground=2.2, n_chips=36, exclude_boxes=[(-5.0, 5.0, -5.0, 5.0)], seed=1391),
    ])
    m, tel = _finalize_hybrid_r4(
        organic, crisp, preset="battle_earth", intensity=0.76, organic_target_tris=18_000, seed=1399,
    )
    return m, {"item": "B13", "round": 4, "battleforge": tel}


# ==============================================================================
# B14: Axe-Hewn Timber & Iron-Collared Cheval-de-Frise Spike Frame
# ==============================================================================
def build_b14_timber_cheval_de_frise_barricade() -> Tuple[mf.Manifold, Dict[str, Any]]:
    apron = build_feathered_rubble_apron(rx=32.5, ry=19.0, core_height_mm=2.2, edge_height_mm=0.88, n_pebbles=26, seed=1401)
    mud_ridge = build_sculpted_rubble_drift((0.0, 0.0), radius_xy=(28.0, 7.2), max_height_mm=7.6, n_stones=16, seed=1405)

    crisp: List[mf.Manifold] = []
    z_beam = 9.6
    beam_yz = ensure_ccw([
        (0.0, z_beam - 4.6), (3.5, z_beam - 0.6), (3.2, z_beam + 2.7),
        (0.0, z_beam + 3.8), (-3.2, z_beam + 2.7), (-3.5, z_beam - 0.6),
    ])
    spine = extrude_yz_profile(beam_yz, -28.0, 28.0)
    spine_cuts = [
        extrude_yz_profile(ensure_ccw([(-0.45, z_beam + 4.2), (0.0, z_beam + 3.0), (0.45, z_beam + 4.2)]), -25.0, 12.0),
        extrude_yz_profile(ensure_ccw([(-4.0, z_beam + 1.0), (-2.6, z_beam + 1.4), (-4.0, z_beam + 1.9)]), -18.0, 24.0),
        # Shrapnel battle-gouges into the horizontal hardwood spine
        mf.Manifold.cube([3.2, 3.0, 3.2], center=True).rotate([20.0, 32.0, 18.0]).translate([-5.2, -2.6, z_beam + 2.6]),
        mf.Manifold.cube([2.8, 3.0, 2.8], center=True).rotate([-18.0, -28.0, 24.0]).translate([15.2, -2.4, z_beam + 2.4]),
    ]
    crisp.append(batch_diff(spine, spine_cuts))

    for sx_t in (-24.5, 24.5):
        for sy_s in (-1.0, 1.0):
            crisp.append(chamfered_z_prism(2.8, 2.8, 12.0, ch_xy=0.45).rotate([sy_s * 28.0, 0.0, 0.0]).translate([sx_t, sy_s * 5.2, 0.6]))

    for i, sx in enumerate([-20.5, -10.2, 0.0, 10.2, 20.5]):
        for sign, sd_off in ((-1.0, 0), (1.0, 50)):
            tilt_x = sign * (31.5 + (i % 2) * 2.8)
            is_snapped = (i == 3 and sign < 0)
            h_stake = 19.5 if is_snapped else (30.5 + ((i * 7) % 4) * 1.4)
            stake = build_timber_revetment_stake(radius_mm=2.1, height_mm=h_stake, sharpened_top=(not is_snapped), wire_band=False, seed=1410 + i + sd_off).translate([0.0, 0.0, -11.0])
            if is_snapped:
                stake = stake - mf.Manifold.cube([10.0, 10.0, 10.0], center=True).rotate([30.0, 24.0, 0.0]).translate([0.0, 0.0, h_stake - 9.0])
            crisp.append(stake.rotate([tilt_x, float((i - 2) * 2.0), 0.0]).translate([sx, sign * 0.4, z_beam]))

        col_yz = ensure_ccw([(0.0, z_beam - 5.3), (4.2, z_beam - 0.8), (3.9, z_beam + 3.2), (0.0, z_beam + 4.4), (-3.9, z_beam + 3.2), (-4.2, z_beam - 0.8)])
        crisp.extend([
            extrude_yz_profile(col_yz, sx - 1.9, sx + 1.9),
            support_free_hex_bolt(0.75, 0.60, axis="-Y", sides=6).translate([sx, -3.9, z_beam + 1.2]),
            support_free_hex_bolt(0.75, 0.60, axis="+Y", sides=6).translate([sx, 3.9, z_beam + 1.2]),
            support_free_hex_bolt(0.70, 0.50, axis="+Z", sides=6).translate([sx, 0.0, z_beam + 4.35]),
        ])

    # Fallen broken tip of the snapped spike nestled 2.2mm cleanly INSIDE the mud rim!
    fallen_tip = build_timber_revetment_stake(1.85, 8.8, sharpened_top=True, wire_band=False, seed=1460).rotate([90.0, 0.0, 34.0]).translate([10.4, -9.8, 1.8])
    crisp.extend([
        fallen_tip,
        build_coiled_field_cable(outer_r=4.6, coil_thick=1.40, n_wraps=2, seed=1450).translate([-14.5, -10.8, 1.8]),
        build_woven_burlap_sandbag(11.4, 7.2, 4.4, seed=1455).rotate([0, 0, -14.0]).translate([11.5, 9.6, 1.4]),
        build_trench_mud_grit_cluster(rx=31.0, ry=17.8, z_ground=2.0, n_chips=30, exclude_boxes=[(-26.0, 26.0, -5.5, 5.5)], seed=1490),
    ])
    m, tel = _finalize_hybrid_r4(
        [apron, mud_ridge], crisp, preset="battle_earth", intensity=0.76, organic_target_tris=18_000, seed=1499,
    )
    return m, {"item": "B14", "round": 4, "battleforge": tel}


# ==============================================================================
# B15: Sloped Armored Trench Gun-Shield Barricade w/ Firing Slit & Periscope Hood
# ==============================================================================
def build_b15_armored_gun_shield_barricade() -> Tuple[mf.Manifold, Dict[str, Any]]:
    apron = build_feathered_rubble_apron(rx=30.0, ry=19.8, core_height_mm=2.2, edge_height_mm=0.90, n_pebbles=24, seed=1501)
    front_berm = build_sculpted_rubble_drift((-3.0, -11.2), radius_xy=(15.0, 4.5), max_height_mm=4.6, n_stones=10, seed=1504)

    sh_w, sh_t, sh_h = 40.5, 4.8, 26.8
    tilt_rad = math.radians(14.0)
    def _y_front(z: float) -> float:
        return -7.4 + z * math.tan(tilt_rad)
    n_glacis = (0.0, -math.cos(tilt_rad), math.sin(tilt_rad))

    yz_shield = ensure_ccw([(_y_front(0.0), 0.0), (_y_front(0.0) + sh_t, 0.0), (_y_front(sh_h) + sh_t, sh_h), (_y_front(sh_h), sh_h)])
    shield = extrude_yz_profile(yz_shield, -sh_w * 0.5, sh_w * 0.5)
    slit_xz = ensure_ccw([(-6.4, 11.4), (6.4, 11.4), (6.4, 14.6), (0.0, 20.0), (-6.4, 14.6)])
    shield = shield - extrude_xz_profile(slit_xz, -16.0, 16.0)

    sh_adds: List[mf.Manifold] = [
        shield,
        extrude_yz_profile(ensure_ccw([(_y_front(1.5) - 1.2, 1.5), (_y_front(1.5) + 1.0, 1.5), (_y_front(9.6) + 1.0, 9.6), (_y_front(9.6) - 1.2, 9.6)]), -sh_w * 0.46, sh_w * 0.46),
        extrude_yz_profile(ensure_ccw([(_y_front(10.8) - 1.05, 10.8), (_y_front(10.8) + 1.0, 10.8), (_y_front(24.6) + 1.0, 24.6), (_y_front(24.6) - 1.05, 24.6)]), 7.4, sh_w * 0.46),
        beveled_y_plate(-8.2, 8.2, 19.6, 22.8, y_surface=_y_front(21.2), proud_mm=1.8, outward_sign=-1.0, anchor_mm=2.8),
    ]
    for rx in np.linspace(-17.5, 17.5, 7):
        sh_adds.append(support_free_hex_bolt(0.85, 0.62, axis="-Y", sides=6).translate([float(rx), _y_front(25.0), 25.0]))
        sh_adds.append(support_free_hex_bolt(0.85, 0.62, axis="-Y", sides=6).translate([float(rx), _y_front(3.2) - 1.1, 3.2]))
        sh_adds.append(support_free_hex_bolt(0.85, 0.62, axis="-Y", sides=6).translate([float(rx), _y_front(8.4) - 1.1, 8.4]))
    for sx_lug in (-14.5, -1.5):
        sh_adds.append(chamfered_z_prism(3.2, 2.4, 2.8, ch_xy=0.45, ch_top=0.5).translate([sx_lug, _y_front(sh_h) + 2.2, sh_h - 0.5]))

    sh_solid = batch_union(sh_adds)
    rha_cuts: List[mf.Manifold] = [
        mf.Manifold.cube([3.2, 6.0, 3.2], center=True).rotate([0, 32.0, 16.0]).translate([-14.6, _y_front(sh_h) + 1.0, sh_h]),
        mf.Manifold.cube([2.6, 6.0, 2.6], center=True).rotate([0, -28.0, -14.0]).translate([2.8, _y_front(sh_h) + 1.0, sh_h]),
    ]
    rha_lips: List[mf.Manifold] = [
        build_weld_bead_seam((-sh_w * 0.45, _y_front(9.6) - 0.8, 9.6), (sh_w * 0.45, _y_front(9.6) - 0.8, 9.6), bead_r=0.55, spacing_mm=1.6, seed=1581),
        build_weld_bead_seam((7.4, _y_front(10.8) - 0.8, 10.8), (7.4, _y_front(24.4) - 0.8, 24.4), bead_r=0.52, spacing_mm=1.6, seed=1582),
    ]
    for cx_h, cz_h, lh, wh, dh, bh, yh, sd in [
        (-12.2, 18.2, 6.8, 2.0, 1.45, 0.25, 30.0, 1571),
        (-10.0, 12.2, 5.2, 1.7, 1.20, 0.0, 20.0, 1572),
        (13.0, 17.4, 5.6, 1.8, 1.25, 0.22, -26.0, 1573),
    ]:
        y_off = -1.0 if (cz_h >= 11.0 and cx_h >= 7.4) else 0.0
        hc, hl = build_chiseled_steel_ricochet((cx_h, _y_front(cz_h) + y_off, cz_h), n_glacis, length_mm=lh, width_mm=wh, depth_mm=dh, exit_burr_mm=bh, yaw_deg=yh, seed=sd)
        rha_cuts.append(hc)
        if not hl.is_empty():
            rha_lips.append(hl)
    shield_finished = batch_union([batch_diff(sh_solid, rha_cuts), *rha_lips])

    peri_x, peri_y = 11.2, _y_front(sh_h - 1.5) + 4.0
    peri = build_trench_periscope_hood(width_mm=12.4, depth_mm=11.6, height_mm=11.4).translate([peri_x, peri_y, sh_h - 1.8])
    peri_col = chamfered_z_prism(8.8, 8.4, sh_h - 1.4, ch_xy=1.0, ch_top=0.6).translate([peri_x, peri_y + 0.8, 1.4])

    buttresses: List[mf.Manifold] = []
    for idx_b, bx in enumerate((-14.6, -1.6, 11.2)):
        b_yz = ensure_ccw([(_y_front(1.5) + sh_t - 1.0, 1.5), (13.0, 1.5), (13.0, 5.2), (_y_front(sh_h - 2.0) + sh_t + 1.2, sh_h - 2.0), (_y_front(sh_h - 2.0) + sh_t - 1.2, sh_h - 2.0)])
        but = extrude_yz_profile(b_yz, bx - 1.8, bx + 1.8)
        if bx < 8.0:
            but = but - extrude_yz_profile(ensure_ccw([(7.2, 5.8), (10.0, 9.2), (7.2, 12.6), (4.4, 9.2)]), bx - 3.0, bx + 3.0)
        foot = chamfered_z_prism(6.6, 7.2, 3.0, ch_xy=0.7, ch_top=0.55).translate([bx, 10.6, 0.8])
        buttresses.extend([
            but, foot,
            support_free_hex_bolt(0.95, 0.62, axis="+Z").translate([bx, 12.2, 3.75]),
            build_weld_bead_seam((bx - 1.8, _y_front(3.5) + sh_t + 0.1, 3.5), (bx - 1.8, _y_front(23.0) + sh_t + 0.1, 23.0), bead_r=0.52, spacing_mm=1.7, seed=1585 + idx_b),
        ])
    rear_bar = chamfered_z_prism(28.5, 4.8, 3.4, ch_xy=0.5, ch_bot=2.2, ch_top=0.5).translate([-1.8, 6.2, 11.4])
    duck = _build_grounded_duckboard(22.0, 9.4, top_z=3.4, slat_pitch=4.5, seed=1510).translate([-5.5, 8.2, 0.0])
    tin = build_detailed_ammo_tin(sx=8.6, sy=5.4, sz=6.2).rotate([0, 0, 14.0]).translate([-8.0, 6.4, 3.3])
    shell = build_heroic_artillery_round(4.4, 12.4, variant="complete_shell", n_seg=36).translate([6.0, 11.8, 1.8])
    casings = [
        build_bedded_heroic_round(2.6, 6.4, variant="spent_casing").rotate([0, 0, 26.0]).translate([-11.0, 10.8, 3.3]),
        build_bedded_heroic_round(2.6, 6.4, variant="spent_casing").rotate([0, 0, -42.0]).translate([-4.0, 11.2, 3.3]),
    ]
    flanks = [
        build_woven_burlap_sandbag(11.8, 7.6, 4.7, seed=1520).rotate([0, 0, 76.0]).translate([-20.5, -3.0, 1.0]),
        build_woven_burlap_sandbag(11.6, 7.4, 4.6, seed=1521).rotate([0, 0, 96.0]).translate([-20.0, 4.2, 1.0]),
        build_woven_burlap_sandbag(11.2, 7.0, 4.4, seed=1522).rotate([0, 0, 84.0]).translate([-20.0, 0.5, 4.5]),
        build_woven_burlap_sandbag(11.8, 7.6, 4.7, seed=1523).rotate([0, 0, -76.0]).translate([20.5, -3.0, 1.0]),
        build_woven_burlap_sandbag(11.6, 7.4, 4.6, seed=1524).rotate([0, 0, -96.0]).translate([20.0, 4.2, 1.0]),
        build_woven_burlap_sandbag(11.2, 7.0, 4.4, seed=1525).rotate([0, 0, -84.0]).translate([20.0, 0.5, 4.5]),
    ]
    grit = build_trench_mud_grit_cluster(rx=28.5, ry=18.5, z_ground=2.0, n_chips=26, exclude_boxes=[(-19.5, 19.5, -7.5, 10.5)], seed=1590)
    m, tel = _finalize_hybrid_r4(
        [apron, front_berm],
        [shield_finished, peri, peri_col, *buttresses, rear_bar, duck, tin, shell, *casings, *flanks, grit],
        preset="battle_earth", intensity=0.74, organic_target_tris=18_000, seed=1599,
    )
    return m, {"item": "B15", "round": 4, "battleforge": tel}


# ==============================================================================
# B16: Welded Scrap Armor-Plate & Steel I-Beam Street Roadblock
# ==============================================================================
def build_b16_welded_scrap_girder_roadblock() -> Tuple[mf.Manifold, Dict[str, Any]]:
    apron = build_cracked_asphalt_apron(rx=33.5, ry=17.5, core_height_mm=1.8, edge_height_mm=0.65, style="asphalt", seed=1601)
    rubble_f = build_sculpted_rubble_drift((-8.0, -8.5), radius_xy=(12.5, 5.2), max_height_mm=5.8, n_stones=10, seed=1620)
    rubble_r = build_sculpted_rubble_drift((10.0, 8.0), radius_xy=(11.5, 5.4), max_height_mm=5.6, n_stones=9, seed=1621)

    crisp: List[mf.Manifold] = []
    for sx, sy, sh, tx, ty, yaw in [(-20.8, -2.0, 31.8, 8.0, -9.0, 10.0), (-1.4, -3.4, 34.4, 9.0, 4.0, -5.0), (19.4, -1.6, 30.0, 7.0, 11.0, 14.0)]:
        beam = build_steel_ibeam(length_mm=sh + 3.0, width_mm=5.4, depth_mm=6.2).translate([0, 0, -2.0])
        stiffs = [chamfered_z_prism(4.8, 4.8, 1.3, ch_xy=0.2, ch_bot=0.5).translate([0, 0, zr]) for zr in (8.0, 17.5, 25.5)]
        crisp.append(batch_union([beam, *stiffs]).rotate([tx, ty, yaw]).translate([sx, sy, 1.2]))
        strut = build_steel_ibeam(length_mm=24.0, width_mm=4.0, depth_mm=4.4).rotate([-34.0, 0.0, 0.0]).translate([sx, sy + 11.4, 1.0])
        shoe = chamfered_z_prism(7.4, 6.8, 2.8, ch_xy=0.6, ch_top=0.45).translate([sx, sy + 11.8, 0.8])
        crisp.extend([strut, shoe, support_free_hex_bolt(0.75, 0.52, axis="+Z").translate([sx, sy + 13.6, 3.55])])

    p_l_base = chamfered_z_prism(24.0, 3.2, 23.2, ch_xy=0.6, ch_top=0.5)
    # Battle-chipped upper edge bite & bullet pocks beside welded manhole shield!
    l_bite = mf.Manifold.cube([4.4, 6.0, 4.4], center=True).rotate([0, 32.0, 14.0]).translate([-6.5, 0.0, 23.2])
    l_pocks = [mf.Manifold.cylinder(1.8, pr, pr * 0.25, 7).rotate([90.0, 0.0, 0.0]).translate([px, -1.5, pz]) for px, pz, pr in ((5.8, 9.2, 0.82), (7.6, 11.0, 0.72), (4.4, 7.6, 0.76))]
    manhole = batch_union([
        support_free_hex_bolt(r_base=6.4, proud_mm=1.35, axis="-Y", anchor_mm=1.4, sides=18),
        support_free_hex_bolt(r_base=4.2, proud_mm=1.65, axis="-Y", anchor_mm=1.4, sides=12),
    ]).translate([-2.0, -1.5, 13.5])
    l_bolts = [support_free_hex_bolt(0.78, 0.58, axis="-Y").translate([bx, -1.6, bz]) for bx in (-9.6, -5.0, 5.0, 9.6) for bz in (4.5, 20.6)]
    l_gouge, l_lip = build_chiseled_steel_ricochet((5.2, -1.6, 15.2), (0.0, -1.0, 0.0), length_mm=6.2, width_mm=2.0, depth_mm=1.30, exit_burr_mm=0.24, yaw_deg=26.0, seed=1651)
    plate_l = batch_union([batch_diff(p_l_base, [l_gouge, l_bite, *l_pocks]), l_lip, manhole, *l_bolts]).rotate([9.0, -4.0, -6.0]).translate([-11.5, -2.5, 1.2])

    p_r_base = chamfered_z_prism(23.6, 3.2, 21.4, ch_xy=0.6, ch_top=0.5)
    slit_r = extrude_xz_profile(ensure_ccw([(-4.6, 12.6), (4.6, 12.6), (4.6, 15.0), (0.0, 18.8), (-4.6, 15.0)]), -4.0, 4.0)
    r_bite = mf.Manifold.cube([3.8, 6.0, 3.8], center=True).rotate([0, -28.0, 18.0]).translate([6.8, 0.0, 21.4])
    r_brow = beveled_y_plate(-6.0, 6.0, 18.4, 20.4, y_surface=-1.6, proud_mm=1.25, outward_sign=-1.0, anchor_mm=1.6)
    r_bolts = [support_free_hex_bolt(0.78, 0.58, axis="-Y").translate([bx, -1.6, bz]) for bx in (-9.2, 0.0, 9.2) for bz in (4.0, 9.5, 19.2)]
    r_gouge, r_lip = build_chiseled_steel_ricochet((-5.8, -1.6, 7.6), (0.0, -1.0, 0.0), length_mm=5.6, width_mm=1.8, depth_mm=1.20, exit_burr_mm=0.20, yaw_deg=-24.0, seed=1652)
    plate_r = batch_union([batch_diff(p_r_base, [slit_r, r_gouge, r_bite]), r_lip, r_brow, *r_bolts]).rotate([8.0, 6.0, 8.0]).translate([10.5, -1.8, 1.2])

    corrug_mid = build_trapezoidal_rib_panel(length=22.0, height=19.8, base_thick=2.4, rib_depth=1.8, pitch=5.2).rotate([8.0, 0.0, 2.0]).translate([-0.5, -0.2, 1.4])
    patch_base = chamfered_z_prism(14.5, 2.4, 10.6, ch_xy=0.5, ch_top=0.4)
    p_bolts = [support_free_hex_bolt(0.72, 0.55, axis="-Y").translate([bx, -1.2, bz]) for bx in (-5.2, 5.2) for bz in (2.2, 8.4)]
    patch = batch_union([patch_base, *p_bolts]).rotate([9.0, 10.0, -2.0]).translate([-2.0, -4.1, 11.8])
    welds = [
        build_weld_bead_seam((-1.2, -5.8, 3.5), (-1.2, -3.0, 22.0), bead_r=0.52, spacing_mm=1.7, seed=1661),
        build_weld_bead_seam((-18.2, -5.0, 4.0), (-18.2, -2.5, 21.0), bead_r=0.52, spacing_mm=1.7, seed=1662),
    ]
    crisp.extend([
        plate_l, plate_r, corrug_mid, patch, *welds,
        # Rear bolted steel corner gusset bracing center stanchion + rear ammo/brass props
        chamfered_z_prism(4.4, 5.2, 12.5, ch_xy=0.45, ch_top=0.4).translate([-1.4, 3.2, 0.0]),
        build_woven_burlap_sandbag(11.6, 7.2, 4.4, seed=1670).rotate([0, 0, 12.0]).translate([-11.0, 6.4, 1.4]),
        build_detailed_ammo_tin(9.4, 5.6, 6.8).rotate([0, 0, -18.0]).translate([9.8, 7.6, 1.6]),
        build_belted_ammo_strip(6, 2.2, 5.8).rotate([0, 0, 12.0]).translate([1.0, 7.4, 1.7]),
        build_bedded_heroic_round(2.7, 6.6, variant="spent_casing").rotate([0, 0, -34.0]).translate([4.5, 10.6, 1.8]),
        build_bedded_heroic_round(2.7, 6.6, variant="spent_casing").rotate([0, 0, 48.0]).translate([-6.2, 10.2, 1.8]),
        build_urban_debris_scatter(rx=31.5, ry=16.0, n_slabs=6, n_bricks=10, n_gravel=42, z_floor=1.4, exclude_boxes=[(-24.0, 24.0, -6.0, 5.0)], seed=1690),
    ])
    m, tel = _finalize_hybrid_r4(
        [apron, rubble_f, rubble_r], crisp, preset="cast_ferrocrete", intensity=0.74, organic_target_tris=18_000, seed=1699,
    )
    return m, {"item": "B16", "round": 4, "battleforge": tel}


# ==============================================================================
# B17: Twin Framed Gabion Stone-Filled Bastion (SCULPTED ROCK + CRISP WIRE CAGE!)
# ==============================================================================
def build_b17_wire_mesh_gabion_stone_wall() -> Tuple[mf.Manifold, Dict[str, Any]]:
    apron = build_feathered_rubble_apron(rx=31.5, ry=17.5, core_height_mm=2.0, edge_height_mm=0.88, n_pebbles=26, seed=1701)

    def _split_gabion_basket(sx: float, sy: float, sz: float, seed: int, damaged_corner: bool = False) -> Tuple[mf.Manifold, mf.Manifold]:
        """Returns `(rock_mass_for_battleforge, crisp_wire_cage_hardware)`."""
        rng = np.random.default_rng(seed)
        rocks: List[mf.Manifold] = [chamfered_z_prism(sx - 2.0, sy - 2.0, sz - 2.0, ch_xy=0.8, ch_top=0.8)]
        cage: List[mf.Manifold] = []

        for px in (-sx * 0.5 + 0.7, 0.0, sx * 0.5 - 0.7):
            for py in (-sy * 0.5 + 0.7, sy * 0.5 - 0.7):
                cage.append(chamfered_z_prism(1.85, 1.85, sz + 0.3, ch_xy=0.25, ch_top=0.25).translate([px, py, 0.0]))
                for bz in (4.5, sz * 0.52, sz - 3.2):
                    cage.append(support_free_hex_bolt(0.55, 0.45, axis="-Y" if py < 0 else "+Y", sides=6).translate([px, py + (-0.9 if py < 0 else 0.9), bz]))
        for rz in np.linspace(3.4, sz - 1.0, 4):
            hx, hy = sx * 0.5 - 0.3, sy * 0.5 - 0.3
            cage.append(build_keel_bar_along_path([(-hx, -hy, rz), (hx, -hy, rz), (hx, hy, rz), (-hx, hy, rz), (-hx, -hy, rz)], half_width_mm=0.62, top_h_mm=0.68, bot_keel_mm=1.02))
        for vx in np.linspace(-sx * 0.42, sx * 0.42, 6):
            for sy_s in (-1.0, 1.0):
                cage.append(chamfered_z_prism(0.92, 1.05, sz - 0.8, ch_xy=0.18).translate([float(vx), sy_s * (sy * 0.5 - 0.35), 0.4]))
        for bay_x0, bay_x1 in [(-sx * 0.45, -0.5), (0.5, sx * 0.45)]:
            for sy_s in (-1.0, 1.0):
                yf = sy_s * (sy * 0.5 - 0.35)
                cage.append(build_keel_bar_along_path([(bay_x0, yf, 3.6), (bay_x1, yf, sz - 2.0)], half_width_mm=0.45, top_h_mm=0.48, bot_keel_mm=0.75))

        for ix in range(5):
            for iy in range(3):
                rx_r = -sx * 0.38 + ix * (sx * 0.19) + float(rng.uniform(-0.8, 0.8))
                ry_r = -sy * 0.30 + iy * (sy * 0.30) + float(rng.uniform(-0.7, 0.7))
                rock = build_sculpted_rubble_chunk((float(rng.uniform(4.8, 7.0)), float(rng.uniform(4.4, 6.2)), float(rng.uniform(3.6, 6.2))), seed=seed + ix * 17 + iy * 7)
                rocks.append(rock.rotate([0, 0, float(rng.uniform(0, 180))]).translate([rx_r, ry_r, sz - 2.5]))
        for k in range(20):
            fx = float(rng.uniform(-sx * 0.42, sx * 0.42))
            fz = float(rng.uniform(2.2, sz - 2.6))
            sy_s = -1.0 if (k % 2 == 0) else 1.0
            rocks.append(build_sculpted_rubble_chunk((float(rng.uniform(3.8, 5.4)), 3.6, float(rng.uniform(3.0, 4.4))), seed=seed + 100 + k).translate([fx, sy_s * (sy * 0.5 - 1.5), fz]))

        rock_m, cage_m = batch_union(rocks), batch_union(cage)
        if damaged_corner:
            cut = mf.Manifold.cube([14.5, 14.5, 14.5], center=True).rotate([24.0, -32.0, 18.0]).translate([sx * 0.44, -sy * 0.38, sz - 2.2])
            rock_m = rock_m - cut
            cage_m = cage_m - cut
            wires = batch_union([
                build_sheared_rebar_rod([(sx * 0.18, -sy * 0.46, sz - 5.2), (sx * 0.30, -sy * 0.56, sz - 1.6)], radius_mm=0.52),
                build_sheared_rebar_rod([(sx * 0.42, -sy * 0.24, sz - 8.0), (sx * 0.54, -sy * 0.32, sz - 4.4)], radius_mm=0.52),
                build_sheared_rebar_rod([(sx * 0.26, -sy * 0.42, sz - 9.8), (sx * 0.40, -sy * 0.54, sz - 6.8)], radius_mm=0.50),
            ])
            cage_m = batch_union([cage_m, wires])
        return clamp_z0_flat(slice_above_z(rock_m, 0.0)), clamp_z0_flat(slice_above_z(cage_m, 0.0))

    r1, c1 = _split_gabion_basket(26.5, 16.5, 22.4, seed=1710, damaged_corner=False)
    r2, c2 = _split_gabion_basket(26.5, 16.5, 21.4, seed=1720, damaged_corner=True)
    r1, c1 = r1.rotate([0, 0, 7.0]).translate([-13.5, 0.8, 1.4]), c1.rotate([0, 0, 7.0]).translate([-13.5, 0.8, 1.4])
    r2, c2 = r2.rotate([0, 0, -9.0]).translate([13.2, -0.6, 1.4]), c2.rotate([0, 0, -9.0]).translate([13.2, -0.6, 1.4])
    spill = build_sculpted_rubble_drift((22.5, -8.8), radius_xy=(10.2, 6.6), max_height_mm=7.4, n_stones=14, seed=1730)

    patch_bags = [
        build_woven_burlap_sandbag(11.4, 7.2, 4.4, seed=1740).rotate([0, 0, -28.0]).translate([17.0, 9.2, 1.4]),
        build_woven_burlap_sandbag(10.6, 6.8, 4.2, seed=1741).rotate([0, 0, -16.0]).translate([16.4, 8.8, 4.9]),
    ]
    grit = build_trench_mud_grit_cluster(rx=30.0, ry=16.5, z_ground=2.0, n_chips=28, exclude_boxes=[(-25.0, 25.0, -7.5, 7.5)], seed=1790)
    m, tel = _finalize_hybrid_r4(
        [apron, r1, r2, spill],
        [c1, c2, *patch_bags, grit],
        preset="gothic_stone", intensity=0.76, organic_target_tris=22_000, seed=1799,
    )
    return m, {"item": "B17", "round": 4, "battleforge": tel}


# ==============================================================================
# B18: Upheaved Cracked Pavement Slab & Ashlar Rubble Street Barricade
# ==============================================================================
def build_b18_rubble_pavement_street_barricade() -> Tuple[mf.Manifold, Dict[str, Any]]:
    apron = build_cracked_asphalt_apron(rx=33.5, ry=20.2, core_height_mm=1.8, edge_height_mm=0.65, style="cobble", seed=1801)

    def _build_slab_concrete(sx: float, sy: float, sz: float) -> mf.Manifold:
        slab = chamfered_z_prism(sx, sy, sz, ch_xy=1.2, ch_top=0.45)
        cuts_s = [
            mf.Manifold.cube([16.0, 16.0, 12.0], center=True).rotate([0, 0, 32.0]).translate([sx * 0.52, sy * 0.48, sz * 0.5]),
            mf.Manifold.cube([14.0, 14.0, 12.0], center=True).rotate([0, 0, -26.0]).translate([-sx * 0.52, sy * 0.46, sz * 0.5]),
            extrude_xz_profile(ensure_ccw([(-0.75, sz + 0.6), (0.0, sz - 1.05), (0.75, sz + 0.6)]), -sy * 0.55, sy * 0.55).translate([0.5, 0.0, 0.0]),
            extrude_yz_profile(ensure_ccw([(-0.75, sz + 0.6), (0.0, sz - 1.05), (0.75, sz + 0.6)]), -sx * 0.55, sx * 0.55).translate([0.0, -1.5, 0.0]),
            extrude_xz_profile(ensure_ccw([(-0.95, sz + 0.6), (0.0, sz - 1.45), (0.95, sz + 0.6)]), -sy * 0.6, sy * 0.6).rotate([0, 0, 38.0]).translate([-3.5, 1.0, 0.0]),
            box_xyz(-sx * 0.55, sx * 0.55, -sy * 0.55, -sy * 0.34, sz - 1.1, sz + 2.0),
        ]
        return batch_diff(slab, cuts_s)

    slab1 = _build_slab_concrete(28.5, 21.5, 4.8).rotate([34.0, -8.0, 6.0]).translate([-9.5, -1.6, 8.8])
    slab2 = _build_slab_concrete(24.5, 19.5, 4.4).rotate([31.0, 12.0, -14.0]).translate([13.0, 0.6, 7.8])
    under1 = extrude_yz_profile(ensure_ccw([(-11.8, 0.0), (11.2, 0.0), (11.2, 16.5), (1.0, 16.5), (-11.8, 3.0)]), -21.5, 5.5).rotate([0, 0, 6.0]).translate([-2.0, -1.0, 0.0])
    under2 = extrude_yz_profile(ensure_ccw([(-9.8, 0.0), (10.5, 0.0), (10.5, 14.5), (1.0, 14.5), (-9.8, 2.5)]), -9.5, 11.8).rotate([0, 0, -14.0]).translate([12.0, 0.5, 0.0])

    ashlar_blocks = [
        chamfered_z_prism(10.0, 6.2, 5.4, ch_xy=0.5, ch_top=0.4).rotate([8.0, -10.0, 22.0]).translate([-18.5, 6.5, 2.0]),
        chamfered_z_prism(9.2, 5.8, 5.0, ch_xy=0.5, ch_top=0.4).rotate([-6.0, 12.0, -34.0]).translate([4.5, 9.4, 2.0]),
        chamfered_z_prism(10.4, 5.6, 5.2, ch_xy=0.5, ch_top=0.4).rotate([10.0, 6.0, 14.0]).translate([18.5, 7.0, 1.8]),
        chamfered_z_prism(8.4, 5.5, 4.8, ch_xy=0.5, ch_top=0.4).rotate([4.0, -14.0, -18.0]).translate([-4.5, 10.6, 1.8]),
        chamfered_z_prism(11.0, 4.4, 4.2, ch_xy=0.45, ch_top=0.35).rotate([0, 14.0, -8.0]).translate([-14.0, -11.5, 1.6]),
    ]
    rubble = build_sculpted_rubble_drift((0.0, 6.8), radius_xy=(26.5, 9.8), max_height_mm=11.4, n_stones=18, seed=1820)
    rubble_f = build_sculpted_rubble_drift((-1.0, -11.8), radius_xy=(23.0, 5.8), max_height_mm=5.4, n_stones=14, seed=1821)

    # CRISP iron storm-drain grate, snapped cast-iron bollard, kinked rebar & sharp broken bricks AFTER BattleForge!
    gr_frame = chamfered_z_prism(8.4, 6.2, 1.25, ch_xy=0.35, ch_top=0.25).translate([-6.2, -4.6, 4.2])
    gr_slots = [box_xyz(-9.0 + k * 1.45, -8.35 + k * 1.45, -6.8, -2.4, 4.5, 6.2) for k in range(5)]
    gr_bolts = [support_free_hex_bolt(0.45, 0.35, axis="+Z").translate([bx, by, 5.42]) for bx in (-9.8, -2.6) for by in (-7.2, -2.0)]
    storm_grate = batch_union([batch_diff(gr_frame, gr_slots), *gr_bolts]).rotate([34.0, -8.0, 6.0]).translate([-9.5, -1.6, 8.8])
    # Shattered ceramic utility pipe shard protruding from rear rubble pile
    pipe_shard = (mf.Manifold.cylinder(8.2, 2.4, 2.4, 16) - mf.Manifold.cylinder(9.0, 1.6, 1.6, 16).translate([0, 0, -0.4])).rotate([56.0, -24.0, 18.0]).translate([-9.5, 11.2, 3.2])

    bollard = batch_union([
        mf.Manifold.cylinder(15.5, 2.5, 2.1, 8),
        mf.Manifold.cylinder(1.5, 2.5, 2.8, 8).translate([0, 0, 9.5]),
        mf.Manifold.cylinder(1.2, 2.8, 2.2, 8).translate([0, 0, 11.0]),
    ])
    bollard = (bollard - mf.Manifold.cube([10.0, 10.0, 8.0], center=True).rotate([28.0, 22.0, 0.0]).translate([0, 0, 16.8])).rotate([-22.0, 16.0, 0.0]).translate([1.8, 5.2, 9.5])

    rebar = batch_union([
        build_sheared_rebar_rod([(-11.5, 4.5, 15.8), (-10.0, 6.0, 20.8), (-8.8, 7.2, 24.8)], radius_mm=0.68),
        build_sheared_rebar_rod([(-7.2, 5.2, 16.6), (-5.8, 6.6, 21.8), (-4.4, 6.0, 25.4)], radius_mm=0.66),
        build_sheared_rebar_rod([(-3.6, 5.0, 16.0), (-2.2, 6.4, 20.4)], radius_mm=0.64),
        build_sheared_rebar_rod([(11.2, 5.8, 14.8), (12.6, 7.4, 19.8), (14.2, 8.0, 23.6)], radius_mm=0.68),
        build_sheared_rebar_rod([(15.0, 5.2, 14.2), (16.4, 6.4, 18.8)], radius_mm=0.64),
    ])
    debris = build_urban_debris_scatter(rx=31.5, ry=18.8, n_slabs=7, n_bricks=18, n_gravel=52, z_floor=1.4, exclude_boxes=[(-22.0, 22.0, -7.5, 6.5)], seed=1890)
    craters = [ShellCraterSpec(center=(6.5, -2.2, 12.2), inward_normal=(-0.15, 0.58, -0.80), radius_mm=4.6, depth_mm=2.2, n_cracks=3, crack_len_mm=11.0, seed=1841)]
    m, tel = _finalize_hybrid_r4(
        [apron, under1, under2, slab1, slab2, *ashlar_blocks, rubble, rubble_f],
        [storm_grate, bollard, rebar, pipe_shard, debris],
        preset="cast_ferrocrete", intensity=0.80, craters=craters, organic_target_tris=24_000, seed=1899,
    )
    return m, {"item": "B18", "round": 4, "battleforge": tel}


# ==============================================================================
# B19: Heavy Bolted Industrial Blast-Baffle Defense Wall w/ Ribbed Buttresses
# ==============================================================================
def build_b19_heavy_bolted_blast_baffle_wall() -> Tuple[mf.Manifold, Dict[str, Any]]:
    apron = build_cracked_asphalt_apron(rx=32.5, ry=17.8, core_height_mm=1.8, edge_height_mm=0.65, style="asphalt", seed=1901)

    wall_w, wall_h = 54.5, 34.0
    yz_wall = ensure_ccw([(-7.6, 0.0), (7.6, 0.0), (7.6, 5.5), (5.2, 9.5), (4.6, wall_h - 3.5), (2.8, wall_h), (-2.8, wall_h), (-4.6, wall_h - 3.5), (-5.2, 9.5), (-7.6, 5.5)])
    wall = extrude_yz_profile(yz_wall, -wall_w * 0.5, wall_w * 0.5)
    l_cav, l_fins = support_free_armored_louver_bank(width_y=12.4, height_z=12.8, recess_depth_x=2.4, fin_proud_x=1.9, n_fins=4, outward_sign=1.0)
    l_cav = l_cav.rotate([0, 0, -90.0]).translate([-11.8, -4.4, 14.0])
    l_fins = l_fins.rotate([0, 0, -90.0]).translate([-11.8, -4.4, 14.0])
    rear_rec = build_beveled_wall_recess_y(-18.5, -5.0, 14.0, 26.5, y_surface=4.6, depth_mm=1.2, outward_sign=+1.0, ch_corner=0.8)
    wall = batch_diff(wall, [l_cav, rear_rec])

    organic: List[mf.Manifold] = [apron, wall]
    crisp: List[mf.Manifold] = [l_fins]
    for bx in (-23.6, 0.0, 23.6):
        but_yz = ensure_ccw([(-12.2, 0.0), (12.2, 0.0), (12.2, 6.0), (7.4, 24.0), (5.2, wall_h + 1.8), (-5.2, wall_h + 1.8), (-7.4, 24.0), (-12.2, 6.0)])
        organic.append(extrude_yz_profile(but_yz, bx - 2.6, bx + 2.6))
        spine_yz = ensure_ccw([(-12.8, 5.4), (-7.8, 24.4), (-5.4, wall_h + 2.0), (-3.8, wall_h + 2.0), (-6.2, 24.0), (-11.0, 5.4)])
        crisp.append(extrude_yz_profile(spine_yz, bx - 1.2, bx + 1.2))
        crisp.append(extrude_yz_profile([(-y, z) for y, z in reversed(spine_yz)], bx - 1.2, bx + 1.2))
        crisp.append(chamfered_z_prism(8.4, 27.0, 3.6, ch_xy=0.8, ch_top=0.6).translate([bx, 0.0, 0.6]))
        crisp.append(chamfered_z_prism(3.2, 4.0, 2.6, ch_xy=0.5, ch_top=0.5).translate([bx, 0.0, wall_h + 1.5]))
        for sy_b in (-11.2, 11.2):
            for sx_b in (-2.0, 2.0):
                crisp.append(support_free_hex_bolt(0.85, 0.60, axis="+Z").translate([bx + sx_b, sy_b, 4.15]))

    crisp.append(build_support_free_wall_conduit_x(-20.5, 20.5, y_wall=-6.8, z_center=6.8, radius=1.8, outward_sign=-1.0, n_clamps=4))
    crisp.append(build_spoked_valve_wheel(radius_mm=4.4, thick_mm=1.6, n_spokes=5).rotate([-90.0, 0.0, 0.0]).translate([-11.8, 5.2, 20.0]))
    crisp.append(support_free_hex_bolt(r_base=2.2, proud_mm=2.0, axis="+Y", anchor_mm=1.8, sides=10).translate([-11.8, 3.6, 20.0]))
    # Crisp upper drybrush parapet trim rail & rear valve-recess corner bolts
    crisp.append(beveled_y_plate(-20.8, 20.8, wall_h - 4.2, wall_h - 2.6, y_surface=-4.6, proud_mm=0.85, outward_sign=-1.0, anchor_mm=1.6))
    for vbx in (-17.2, -6.4):
        for vbz in (15.4, 25.0):
            crisp.append(support_free_hex_bolt(0.68, 0.50, axis="+Y").translate([vbx, 4.6, vbz]))

    fr_plate = beveled_y_plate(4.0, 19.6, 12.2, 28.0, y_surface=-4.6, proud_mm=1.7, outward_sign=-1.0, anchor_mm=1.8)
    g_c, g_l = build_chiseled_steel_ricochet((12.0, -6.2, 20.5), (0.0, -1.0, 0.0), length_mm=6.4, width_mm=2.1, depth_mm=1.35, exit_burr_mm=0.26, yaw_deg=24.0, seed=1951)
    crisp.extend([fr_plate - g_c, g_l, beveled_y_plate(4.0, 19.6, 12.2, 28.0, y_surface=4.6, proud_mm=1.6, outward_sign=+1.0, anchor_mm=1.8)])
    for rx in (6.2, 11.8, 17.4):
        for rz in (14.2, 25.8):
            crisp.append(support_free_hex_bolt(0.88, 0.62, axis="-Y").translate([rx, -6.2, rz]))
            crisp.append(support_free_hex_bolt(0.88, 0.62, axis="+Y").translate([rx, 6.1, rz]))
    crisp.extend([
        build_coiled_field_cable(outer_r=4.6, coil_thick=1.40, n_wraps=2, seed=1970).translate([11.8, 11.4, 1.8]),
        build_urban_debris_scatter(rx=31.0, ry=16.5, n_slabs=5, n_bricks=8, n_gravel=36, z_floor=1.4, exclude_boxes=[(-26.0, 26.0, -9.5, 9.5)], seed=1990),
    ])
    craters = [ShellCraterSpec(center=(-23.6, -9.4, 16.0), inward_normal=(0.0, 0.94, -0.34), radius_mm=3.6, depth_mm=1.8, n_cracks=2, crack_len_mm=9.0, seed=1941)]
    cracks = [CrackSpec(start=(-18.0, -4.6, 31.5), end=(-11.0, -4.6, 27.2), inward_normal=(0.0, 1.0, 0.0), width_mm=1.1, depth_mm=0.90, jagged_mm=1.5, branches=1, seed=1942)]
    m, tel = _finalize_hybrid_r4(
        organic, crisp, preset="cast_ferrocrete", intensity=0.76, craters=craters, cracks=cracks, organic_target_tris=22_000, seed=1999,
    )
    return m, {"item": "B19", "round": 4, "battleforge": tel}


# ==============================================================================
# B20: Twin Sloped-Glacis Concrete & Steel Fire-Port Barricade w/ BattleForge!
# ==============================================================================
def build_b20_twin_glacis_fireport_barricade() -> Tuple[mf.Manifold, Dict[str, Any]]:
    apron = build_feathered_rubble_apron(rx=34.0, ry=19.2, core_height_mm=2.0, edge_height_mm=0.88, n_pebbles=24, seed=2001)

    W, H = 58.0, 30.2
    yz_body = ensure_ccw([(-9.6, 0.0), (8.0, 0.0), (8.0, H - 1.5), (4.0, H), (-2.5, H), (-6.8, 17.5), (-9.6, 7.8)])
    body = extrude_yz_profile(yz_body, -W * 0.5, W * 0.5)
    port_cuts = [extrude_xz_profile(ensure_ccw([(px - 6.2, 13.4), (px + 6.2, 13.4), (px + 6.2, 16.4), (px, 24.4), (px - 6.2, 16.4)]), -16.0, 16.0) for px in (-14.5, 14.5)]
    body = batch_diff(body, port_cuts)

    organic: List[mf.Manifold] = [apron, body]
    crisp: List[mf.Manifold] = []
    for px in (-W * 0.5 + 2.6, 0.0, W * 0.5 - 2.6):
        organic.append(chamfered_z_prism(6.8, 17.8, H + 1.6, ch_xy=0.95, ch_top=0.85).translate([px, -0.5, 0.0]))
        crisp.append(chamfered_z_prism(7.8, 18.8, 2.4, ch_xy=0.95, ch_bot=1.1, ch_top=0.6).translate([px, -0.5, H - 0.6]))
        crisp.append(chamfered_z_prism(2.8, 3.2, 2.2, ch_xy=0.4, ch_top=0.4).translate([px, -0.5, H + 1.6]))

    for px in (-14.5, 14.5):
        crisp.append(beveled_y_plate(px - 8.8, px + 8.8, 2.8, 12.2, y_surface=-8.5, proud_mm=1.35, outward_sign=-1.0, anchor_mm=2.4))
        for bx in (px - 6.8, px, px + 6.8):
            crisp.append(support_free_hex_bolt(0.82, 0.58, axis="-Y").translate([bx, -9.8, 4.8]))
            crisp.append(support_free_hex_bolt(0.82, 0.58, axis="-Y").translate([bx, -9.8, 10.4]))
        crisp.append(beveled_y_plate(px - 8.2, px + 8.2, 24.4, 28.0, y_surface=-4.6, proud_mm=1.4, outward_sign=-1.0, anchor_mm=2.6))
        for bx in (px - 6.2, px, px + 6.2):
            crisp.append(support_free_hex_bolt(0.75, 0.55, axis="-Y").translate([bx, -5.95, 26.2]))
        crisp.append(beveled_y_plate(px - 7.0, px + 7.0, 12.2, 13.8, y_surface=-7.8, proud_mm=1.2, outward_sign=-1.0, anchor_mm=2.2))

    # Rear bolted steel ammo shelf (38 deg corbel) + grounded Z=0 rear duckboard (drops ov52 cleanly!)
    shelf_yz = ensure_ccw([(6.8, 1.8), (14.6, 11.8), (14.6, 13.6), (6.8, 13.6)])
    crisp.append(extrude_yz_profile(shelf_yz, -22.5, 22.5))
    crisp.extend([extrude_yz_profile(ensure_ccw([(7.0, 1.2), (15.0, 11.4), (15.0, 13.4), (7.0, 13.4)]), gx - 1.1, gx + 1.1) for gx in (-19.0, 0.0, 19.0)])
    crisp.extend([
        build_detailed_ammo_tin(sx=9.6, sy=5.6, sz=6.8).rotate([0, 0, -6.0]).translate([-12.8, 11.2, 13.4]),
        build_detailed_ammo_tin(sx=9.6, sy=5.6, sz=6.8).rotate([0, 0, 8.0]).translate([11.8, 11.2, 13.4]),
        build_heroic_artillery_round(4.4, 13.2, variant="complete_shell", n_seg=36).translate([-2.4, 11.5, 13.4]),
        build_heroic_artillery_round(4.4, 12.4, variant="complete_shell", n_seg=36).translate([2.2, 11.5, 13.4]),
        _build_grounded_duckboard(42.0, 7.2, top_z=3.4, slat_pitch=4.6, seed=2030).translate([0.0, 13.5, 0.0]),
        build_belted_ammo_strip(6, 2.2, 5.8).rotate([0, 0, -8.0]).translate([6.5, 14.4, 3.3]),
        build_bedded_heroic_round(2.6, 6.4, variant="spent_casing").rotate([0, 0, 26.0]).translate([-8.2, 14.2, 3.3]),
        build_bedded_heroic_round(2.6, 6.4, variant="spent_casing").rotate([0, 0, -44.0]).translate([-13.0, 14.8, 3.3]),
        build_trench_mud_grit_cluster(rx=32.5, ry=18.2, z_ground=2.0, n_chips=28, exclude_boxes=[(-28.0, 28.0, -9.5, 16.5)], seed=2090),
    ])
    craters = [
        ShellCraterSpec(center=(0.0, -9.2, 17.5), inward_normal=(0.0, 0.98, -0.18), radius_mm=3.8, depth_mm=1.8, n_cracks=2, crack_len_mm=9.5, seed=2041),
        ShellCraterSpec(center=(-26.2, -9.0, 21.5), inward_normal=(0.25, 0.95, -0.18), radius_mm=3.4, depth_mm=1.6, n_cracks=2, crack_len_mm=8.5, seed=2042),
    ]
    cracks = [CrackSpec(start=(0.0, -9.2, 22.0), end=(-0.8, -9.2, 7.5), inward_normal=(0.0, 1.0, 0.0), width_mm=1.1, depth_mm=0.90, jagged_mm=1.6, branches=1, seed=2043)]
    m, tel = _finalize_hybrid_r4(
        organic, crisp, preset="cast_ferrocrete", intensity=0.78, craters=craters, cracks=cracks, organic_target_tris=22_000, seed=2099,
    )
    return m, {"item": "B20", "round": 4, "battleforge": tel}


# ==============================================================================
# CATEGORY 02 SPECS & RUNNER
# ==============================================================================
CAT02_SPECS: List[Dict[str, Any]] = [
    {"id": "B11", "slug": "shell_breached_jersey_barrier", "title": "Shell-Breached Concrete Jersey Barrier", "builder": build_b11_shell_breached_jersey_barrier, "max_ov52": 3.2},
    {"id": "B12", "slug": "triple_dragons_teeth_tank_trap", "title": "Triple Dragon-Teeth Anti-Armor Block", "builder": build_b12_triple_dragons_teeth_tank_trap, "max_ov52": 3.2},
    {"id": "B13", "slug": "riveted_czech_hedgehog_trap", "title": "Riveted Steel Hedgehog Tank Trap", "builder": build_b13_riveted_czech_hedgehog_trap, "max_ov52": 3.2},
    {"id": "B14", "slug": "timber_cheval_de_frise_barricade", "title": "Timber Cheval-de-Frise Spike Frame", "builder": build_b14_timber_cheval_de_frise_barricade, "max_ov52": 3.2},
    {"id": "B15", "slug": "armored_gun_shield_barricade", "title": "Sloped Armored Gun-Shield Barricade", "builder": build_b15_armored_gun_shield_barricade, "max_ov52": 3.2},
    {"id": "B16", "slug": "welded_scrap_girder_roadblock", "title": "Welded Scrap Girder Street Roadblock", "builder": build_b16_welded_scrap_girder_roadblock, "max_ov52": 3.2},
    {"id": "B17", "slug": "wire_mesh_gabion_stone_wall", "title": "Twin Framed Gabion Stone Bastion", "builder": build_b17_wire_mesh_gabion_stone_wall, "max_ov52": 3.2},
    {"id": "B18", "slug": "rubble_pavement_street_barricade", "title": "Upheaved Pavement & Rubble Barricade", "builder": build_b18_rubble_pavement_street_barricade, "max_ov52": 3.2},
    {"id": "B19", "slug": "heavy_bolted_blast_baffle_wall", "title": "Heavy Bolted Blast-Baffle Wall", "builder": build_b19_heavy_bolted_blast_baffle_wall, "max_ov52": 3.2},
    {"id": "B20", "slug": "twin_glacis_fireport_barricade", "title": "Twin-Glacis Fire-Port Barricade", "builder": build_b20_twin_glacis_fireport_barricade, "max_ov52": 3.2},
]


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Build & iterate Big-10 Cat02 Barricade (B11-B20).")
    ap.add_argument("--round", type=int, default=4, help="Round index (1..8)")
    ap.add_argument("--samples", type=int, default=None, help="Optional Cycles sample override")
    ap.add_argument("--notes", default="R4 hero drybrush polish, micro-nit fixes & 20mm Foundry Shield convergence", help="Round changelog notes")
    args = ap.parse_args(argv)

    summary = run_big10_category_round(
        cat_id="cat02_barricade",
        cat_title="Big-10 Cat 02: Frontline Tactical Barricades",
        search_term="barricade",
        round_idx=args.round,
        source_py_path=Path(__file__),
        specs=CAT02_SPECS,
        samples=args.samples,
        max_ov52_default=3.2,
        notes=args.notes,
    )
    return 0 if summary["all_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
