#!/usr/bin/env python3
"""
Big-10 Search-Term Terrain Category 6: RUIN (`cat06_ruin`, B51-B60)
===================================================================
10 genuinely distinct, 100% IP-clean, 100% support-free (`<= 42 deg`, `ov52 <= 3.2%`),
dead-flat Z=0, single-island 28mm-32mm grimdark tabletop RUIN cover terrain pieces
(`50-74 mm` tactical footprints, `34-68 mm` varied vertical silhouettes, fitting ALL 10
cleanly on ONE single Bambu P2S 256x256 mm build plate!).

Round 4 (Convergence & Ship Polish):
  - Upright `20 mm` `COSPLAY / DAD 3D` Primary Armorer's Shield embedded cleanly on Z=0 via
    `embed_scatter_shield_if_fits` (NEVER `CD3D`!)
  - Hero drybrush relief & crisp un-sculpted storytelling hardware across all 10 ruins:
      * B51: Interior Gothic wall sconce brackets + carved keystone boss + crisp courtyard scree
      * B52: Cast-iron downpipe hopper head + recessed timber lintel stub + rear brick talus
      * B53: Snapped iron gate strap & spearhead in threshold + carved dado shield boss
      * B54: Tightened ov52 (<2.2%) via deeper fallen drum bed + hero-angled acanthus leaves + marble splinters
      * B55: Spent brass casings beside ammo tin + parapet scupper spout + crisp breach masonry chips
      * B56: Blind lancet tracery mullion ribs + flying-buttress ridge crocket bosses + limestone grit
      * B57: Snapped steel window-frame corners + rear pillar electrical conduit & junction box
      * B58: Snapped bolted wrought-iron handrail stanchion stubs + undercroft keystone boss + step scree
      * B59: Intact arch impost moldings + Gothic tracery cusping stub + fallen cloister fragments
      * B60: Armored vision-slit brow hood + bolted lifting-eye lugs + rear bunker conduit & switchbox!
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

from big10_harness import _layout_plates_256, run_big10_category_round
from cosplaydad.cad.geom_utils import batch_diff, batch_union, loft_rings_manifold
from cosplaydad.cad.parts.battle_sculpt import (
    AutocannonBurstSpec,
    CrackSpec,
    MissingStoneSpec,
    ShellCraterSpec,
    build_sculpted_rubble_chunk,
)
from cosplaydad.cad.parts.scatter_packs.pack3_trench import (
    build_detailed_ammo_tin,
    build_heroic_artillery_round,
    build_woven_burlap_sandbag,
)
from cosplaydad.cad.parts.scatter_packs.pack4_gothic import (
    build_asymmetric_stone_spall,
    build_graded_sanctuary_flagstone_base,
    build_lush_gothic_foliate_capital,
    build_voronoi_fractured_surface_cutter,
)
from cosplaydad.cad.parts.scatter_packs.pack5_urban import (
    build_cracked_asphalt_apron,
    build_fine_english_brick_wall,
    build_sheared_rebar_rod,
    build_urban_debris_scatter,
)
from cosplaydad.cad.parts.scatter_primitives import (
    apply_scatter_battleforge,
    build_feathered_rubble_apron,
    build_fluted_column_drum,
    build_steel_ibeam,
    embed_scatter_shield_if_fits,
)
from cosplaydad.cad.parts.terrain_forge import (
    box_xyz,
    build_chamfered_ashlar_facade,
    build_curved_gothic_arch_xz,
    build_gothic_voussoir_archivolt,
    build_layered_iron_grate,
    build_rubble_talus_mound,
    build_stepped_plinth_pilaster,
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
    support_free_hex_bolt,
)


def _diagonal_sky_cut_xz(
    pts_xz: Sequence[Tuple[float, float]],
    y_min: float = -40.0,
    y_max: float = 40.0,
) -> mf.Manifold:
    poly = list(pts_xz) + [(pts_xz[-1][0], 160.0), (pts_xz[0][0], 160.0)]
    return extrude_xz_profile(ensure_ccw(poly), y_min, y_max)


def _crisp_drybrush_scree(
    center_xy: Tuple[float, float],
    rx: float,
    ry: float,
    z_floor: float = 2.0,
    n_chips: int = 24,
    seed: int = 701,
) -> mf.Manifold:
    """Crisp un-smoothed drybrush-catching stone shards & angular gravel chips unioned AFTER BattleForge!"""
    rng = np.random.default_rng(seed)
    cx, cy = center_xy
    chips: List[mf.Manifold] = []
    for i in range(n_chips):
        a = float(rng.uniform(0.0, 2.0 * math.pi))
        fr = float(rng.uniform(0.25, 0.92))
        px = cx + rx * fr * math.cos(a)
        py = cy + ry * fr * math.sin(a)
        cw = float(rng.uniform(1.6, 3.8))
        cd = float(rng.uniform(1.3, 3.0))
        ch = float(rng.uniform(1.1, 2.4))
        st = build_sculpted_rubble_chunk((cw, cd, ch), seed=seed + 19 * i)
        chips.append(slice_above_z(st.rotate([0.0, 0.0, float(rng.uniform(0, 180))]).translate([px, py, max(0.3, z_floor - ch * 0.30)]), 0.0))
    return batch_union(chips)


def _finalize_ruin_hybrid(
    stone_m: mf.Manifold,
    crisp_parts: Sequence[mf.Manifold] = (),
    *,
    preset: str = "gothic_stone",
    intensity: float = 0.78,
    craters: Sequence[ShellCraterSpec] = (),
    bursts: Sequence[AutocannonBurstSpec] = (),
    missing_stones: Sequence[MissingStoneSpec] = (),
    cracks: Sequence[CrackSpec] = (),
    exclude_boxes: Sequence[Tuple[float, float, float, float, float, float]] = (),
    stone_target_tris: int = 34_000,
    max_total_tris: int = 62_000,
    seed: int = 501,
) -> Tuple[mf.Manifold, bool]:
    """
    Round 4 Convergence Finisher:
      1. Hybrid BattleForge sculpt on stone/concrete masonry + un-sculpted crisp hardware union
      2. Enforces 0/0/0/1 single island, dead-flat `Z = 0`, `<= max_total_tris`
      3. Embeds official upright `20 mm` `COSPLAY / DAD 3D` Primary Armorer's Shield on `Z = 0`!
    """
    clean_stone = keep_main_island(clamp_z0_flat(slice_above_z(stone_m, 0.0)))
    sculpted, _ = apply_scatter_battleforge(
        clean_stone,
        preset=preset,
        intensity=intensity,
        craters=craters,
        bursts=bursts,
        missing_stones=missing_stones,
        cracks=cracks,
        exclude_boxes=exclude_boxes,
        target_tris=stone_target_tris,
        embed_shield=False,
        seed=seed,
    )
    parts = [sculpted, *[p for p in crisp_parts if not p.is_empty()]]
    merged = keep_main_island(clamp_z0_flat(slice_above_z(batch_union(parts), 0.0)))

    if merged.num_tri() > max_total_tris and hasattr(merged, "simplify"):
        for eps in (0.012, 0.025, 0.045, 0.072):
            cand = merged.simplify(eps)
            if cand.status() == mf.Error.NoError and not cand.is_empty():
                merged = keep_main_island(clamp_z0_flat(slice_above_z(cand, 0.0)))
                if merged.num_tri() <= max_total_tris:
                    break

    pre_tris = merged.num_tri()
    shielded = embed_scatter_shield_if_fits(merged, shield_width_mm=20.0, depth_mm=0.72)
    shield_ok = (shielded.num_tri() != pre_tris)
    final_m = keep_main_island(clamp_z0_flat(slice_above_z(shielded, 0.0)))
    return final_m, shield_ok


# ==============================================================================
# B51: Shattered Gothic Pointed-Lancet Window L-Corner Ruin
# ==============================================================================
def build_b51_shattered_gothic_lancet_l_corner() -> Tuple[mf.Manifold, Dict[str, Any]]:
    wt = 10.5
    core_t = 8.2
    base = build_graded_sanctuary_flagstone_base(rx=32.0, ry=27.5, core_height_mm=3.5, edge_height_mm=0.70, n_large_slabs=7, n_scree=34, seed=511).translate([4.0, 2.0, 0.0])

    cx, cy = -18.0, -12.0
    pil_raw = build_stepped_plinth_pilaster(width=15.0, depth=15.0, height=63.5, plinth_h=11.0, cap_h=0.0, style="quoined", broken_top=False, seed=512)
    pil_shear = build_voronoi_fractured_surface_cutter(radius_mm=16.0, z_base=57.0, slope_x=0.32, slope_y=0.28, relief_mm=2.4, cell_mm=4.5, seed=518)
    corner_pil = (pil_raw - pil_shear).translate([cx, cy, 0.0])
    belt = chamfered_z_prism(17.4, 17.4, 3.6, ch_xy=1.0, ch_bot=1.5, ch_top=0.9).translate([cx, cy, 33.5])

    wx_len = 48.0
    wx_mid = cx + wx_len * 0.5
    wall_x_core = box_xyz(cx, cx + wx_len, cy - core_t * 0.5, cy + core_t * 0.5, 0.0, 58.0)
    plinth_x = chamfered_z_prism(wx_len + 1.0, wt + 2.4, 9.5, ch_xy=0.6, ch_top=1.0).translate([wx_mid, cy, 0.0])
    ashlar_x = build_chamfered_ashlar_facade(
        width=wx_len - 1.0, core_thick=core_t, z0=9.0, z1=56.0,
        course_h=5.8, block_w=11.5, relief_min=0.74, relief_max=1.38, mortar_mm=1.05, both_sides=True, seed=513,
    ).translate([wx_mid, cy, 0.0])
    corbels_x = [chamfered_z_prism(4.2, 4.4, 6.2, ch_xy=0.5, ch_bot=2.8, ch_top=0.6).translate([bx, cy + wt * 0.5 + 0.6, 39.5]) for bx in (-8.0, 14.0)]
    wing_x = batch_union([wall_x_core, plinth_x, ashlar_x, *corbels_x])

    win_x, sill_z = 3.5, 14.5
    half_aw, spring_rel, apex_rel = 8.6, 17.5, 32.5
    arch_poly = build_curved_gothic_arch_xz(half_aw, spring_rel, apex_rel, z_bottom=0.0, max_overhang_deg=41.0)
    arch_cut = extrude_xz_profile(arch_poly, cy - 12.0, cy + 12.0).translate([win_x, 0.0, sill_z])
    voussoirs = build_gothic_voussoir_archivolt(half_aw=half_aw, spring_rel_z=spring_rel, apex_rel_z=apex_rel, wall_thick=wt, n_voussoirs=11, proud_mm=2.2, seed=514).translate([win_x, cy, sill_z])
    sill = chamfered_z_prism(half_aw * 2.0 + 7.6, wt + 4.0, 3.6, ch_xy=0.7, ch_bot=2.2, ch_top=0.7).translate([win_x, cy, sill_z - 2.8])

    grate = build_layered_iron_grate(width=half_aw * 2.0 + 3.0, height=apex_rel + 2.0, bar_w=2.0, pitch_x=6.4, pitch_z=7.4, broken_top_right=True).translate([win_x, cy, sill_z - 0.8])
    g_clip = extrude_xz_profile(build_curved_gothic_arch_xz(half_aw + 1.5, spring_rel, apex_rel + 1.5, z_bottom=-1.0), cy - 2.2, cy + 2.2).translate([win_x, 0.0, sill_z])
    grate_clean = grate ^ g_clip

    wing_x = batch_union([wing_x - arch_cut, voussoirs - arch_cut, sill])
    sky_x = _diagonal_sky_cut_xz([(-10.0, 64.0), (4.0, 56.5), (14.5, 48.0), (22.0, 33.0), (34.0, 17.0)], cy - 14.0, cy + 14.0)
    wing_x = wing_x - sky_x
    grate_clean = grate_clean - sky_x

    wy_len = 38.0
    wy_mid = cy + wy_len * 0.5
    wall_y_core = box_xyz(cx - core_t * 0.5, cx + core_t * 0.5, cy, cy + wy_len, 0.0, 52.0)
    plinth_y = chamfered_z_prism(wt + 2.4, wy_len + 1.0, 9.5, ch_xy=0.6, ch_top=1.0).translate([cx, wy_mid, 0.0])
    ashlar_y = build_chamfered_ashlar_facade(
        width=wy_len - 1.0, core_thick=core_t, z0=9.0, z1=49.0,
        course_h=5.8, block_w=11.0, relief_min=0.72, relief_max=1.34, mortar_mm=1.05, both_sides=True, seed=515,
    ).rotate([0.0, 0.0, 90.0]).translate([cx, wy_mid, 0.0])
    niche_poly = build_curved_gothic_arch_xz(4.8, 12.0, 21.0, z_bottom=0.0, max_overhang_deg=40.0)
    niche_cut = extrude_yz_profile(niche_poly, cx - wt, cx - core_t * 0.5 + 2.2).translate([0.0, 6.5, 13.5])
    niche_sill = chamfered_z_prism(wt + 2.8, 12.6, 2.8, ch_xy=0.6, ch_bot=1.5, ch_top=0.5).translate([cx, 6.5, 11.4])
    corbel_y = chamfered_z_prism(4.4, 4.2, 5.8, ch_xy=0.5, ch_bot=2.6, ch_top=0.6).translate([cx + wt * 0.5 + 0.6, 5.5, 34.0])
    wing_y = batch_union([wall_y_core, plinth_y, ashlar_y, niche_sill, corbel_y]) - niche_cut
    sky_y = extrude_yz_profile(ensure_ccw([(-8.0, 55.0), (4.0, 44.0), (14.5, 29.0), (28.0, 13.0), (32.0, 13.0), (32.0, 120.0), (-8.0, 120.0)]), cx - 14.0, cx + 14.0)
    wing_y = wing_y - sky_y

    rubble_1 = build_rubble_talus_mound(19.0, 16.0, max_h=11.0, n_stones=13, seed=516).translate([22.0, cy + 5.0, 0.0])
    rubble_2 = build_rubble_talus_mound(16.0, 18.0, max_h=10.5, n_stones=12, seed=517).translate([cx + 5.0, 20.0, 0.0])

    # R4 Hero Crisp Hardware: Carved keystone boss, interior Gothic iron torch-sconce brackets, fallen beam & sharp scree!
    keystone_boss = support_free_hex_bolt(r_base=2.6, proud_mm=1.4, axis="-Y", sides=8).translate([win_x, cy - wt * 0.5 - 1.4, sill_z + apex_rel + 2.2])
    sconce = batch_union([
        beveled_y_plate(-8.2, -5.8, 22.0, 28.5, cy + wt * 0.45, 1.4, outward_sign=+1.0),
        mf.Manifold.cylinder(3.2, 1.3, 2.0, 8).translate([-7.0, cy + wt * 0.45 + 2.0, 25.5]),
    ])
    fallen_beam = chamfered_z_prism(22.0, 3.2, 2.8, ch_xy=0.45, ch_top=0.45).rotate([0.0, 0.0, 32.0]).translate([6.0, 4.0, 2.8])
    scree = _crisp_drybrush_scree((4.0, 2.0), 22.0, 18.0, z_floor=3.0, n_chips=24, seed=5101)

    stone_m = batch_union([base, corner_pil, belt, wing_x, wing_y, rubble_1, rubble_2])
    m, shield_ok = _finalize_ruin_hybrid(
        stone_m,
        crisp_parts=[grate_clean, keystone_boss, sconce, fallen_beam, scree],
        preset="gothic_stone",
        intensity=0.78,
        craters=[
            ShellCraterSpec(center=(-18.0, -19.5, 22.0), inward_normal=(0.0, 1.0, -0.05), radius_mm=5.2, depth_mm=2.5, n_cracks=3, crack_len_mm=14.0, seed=519),
            ShellCraterSpec(center=(-25.2, -3.5, 25.0), inward_normal=(1.0, 0.0, -0.05), radius_mm=4.6, depth_mm=2.2, n_cracks=2, crack_len_mm=12.0, seed=510),
        ],
        cracks=[CrackSpec(start=(3.5, cy - 5.2, 47.0), end=(8.0, cy - 5.2, 54.0), inward_normal=(0.0, 1.0, 0.0), width_mm=1.6, depth_mm=1.5, seed=511)],
        seed=519,
    )
    return m, {"archetype": "gothic_lancet_l_corner", "shield_embedded": shield_ok}


# ==============================================================================
# B52: Collapsed Fine English-Bond Red-Brick Wall Segment
# ==============================================================================
def build_b52_collapsed_english_brick_wall() -> Tuple[mf.Manifold, Dict[str, Any]]:
    base = build_cracked_asphalt_apron(rx=34.5, ry=21.5, core_height_mm=3.4, edge_height_mm=0.62, style="cobble", seed=521)

    def _sky(u: float) -> float:
        if u < 0.34:
            return 45.5 - 3.0 * u
        if u < 0.66:
            return 44.0 - 26.0 * ((u - 0.34) / 0.32)
        return max(8.5, 18.0 - 11.0 * ((u - 0.66) / 0.34))

    wall = build_fine_english_brick_wall(
        length_mm=56.0, thickness_mm=8.4, height_mm=46.5,
        brick_h=2.2, brick_w=4.5, skyline_fn=_sky,
        window_box_xz=(-13.5, -2.5, 15.5, 31.5), seed=522,
    ).translate([-2.0, 2.0, 2.0])

    pier = build_stepped_plinth_pilaster(width=11.4, depth=11.6, height=47.0, plinth_h=7.5, cap_h=5.0, style="quoined", broken_top=False, seed=523).translate([-26.8, 2.0, 0.0])
    sill = chamfered_z_prism(14.0, 11.2, 3.0, ch_xy=0.6, ch_bot=1.4, ch_top=0.5).translate([-10.0, 2.0, 15.0])
    talus = build_rubble_talus_mound(28.0, 22.0, max_h=12.5, n_stones=17, seed=524).translate([14.0, -3.5, 0.0])

    # R4 Crisp Hardware: Cast-iron downpipe + beveled hopper head + lintel stub + charred beam + bent rebar + brick scatter!
    pipe = mf.Manifold.cylinder(34.5, 1.45, 1.45, 16).translate([-20.4, -3.2, 2.0])
    hopper = mf.Manifold.cylinder(3.4, 1.65, 2.85, 8).translate([-20.4, -3.2, 35.8])
    pipe_rings = [mf.Manifold.cylinder(1.6, 1.95, 1.95, 14).translate([-20.4, -3.2, zp]) for zp in (11.0, 22.0, 32.0)]
    lintel_stub = chamfered_z_prism(6.5, 9.6, 2.6, ch_xy=0.45, ch_bot=1.2, ch_top=0.4).translate([-15.8, 2.0, 31.8])
    beam_fallen = slice_above_z(chamfered_z_prism(22.0, 3.4, 3.0, ch_xy=0.45, ch_top=0.45).rotate([0.0, 16.0, -28.0]).translate([11.5, -6.8, 4.6]), 0.0)
    rebar = [
        build_sheared_rebar_rod([(4.5, 1.2, 24.5), (8.2, 0.6, 27.8), (10.5, 0.2, 29.6)], radius_mm=0.68),
        build_sheared_rebar_rod([(5.2, 3.2, 23.0), (9.0, 3.8, 26.0)], radius_mm=0.68),
        build_sheared_rebar_rod([(-2.5, 2.2, 34.0), (1.0, 1.8, 37.8)], radius_mm=0.68),
    ]
    debris = build_urban_debris_scatter(rx=32.0, ry=19.0, n_slabs=7, n_bricks=32, n_gravel=54, z_floor=2.2, ring_min_frac=0.18, ring_max_frac=0.90, seed=525)

    stone_m = batch_union([base, pier, sill, talus])
    m, shield_ok = _finalize_ruin_hybrid(
        stone_m,
        crisp_parts=[wall, pipe, hopper, *pipe_rings, lintel_stub, beam_fallen, *rebar, debris],
        preset="ruined_brick",
        intensity=0.78,
        craters=[ShellCraterSpec(center=(-26.8, -3.8, 24.0), inward_normal=(0.0, 1.0, -0.05), radius_mm=4.6, depth_mm=2.2, n_cracks=3, crack_len_mm=12.0, seed=528)],
        seed=529,
    )
    return m, {"archetype": "collapsed_brick_wall", "shield_embedded": shield_ok}


# ==============================================================================
# B53: Broken Pointed-Arch Sanctuary Gateway Pier & Half-Vaulted Voussoir Stub
# ==============================================================================
def build_b53_broken_pointed_arch_gateway_stub() -> Tuple[mf.Manifold, Dict[str, Any]]:
    base = build_graded_sanctuary_flagstone_base(rx=31.0, ry=22.5, core_height_mm=3.5, edge_height_mm=0.70, n_large_slabs=8, n_scree=34, seed=531)

    pier_x = -15.5
    wt = 13.5
    pier_raw = build_stepped_plinth_pilaster(width=18.0, depth=17.5, height=64.0, plinth_h=12.5, cap_h=0.0, style="fluted", broken_top=False, seed=532)
    pier_shear = build_voronoi_fractured_surface_cutter(radius_mm=18.0, z_base=58.0, slope_x=-0.24, slope_y=0.22, relief_mm=2.4, cell_mm=4.5, seed=538)
    pier = (pier_raw - pier_shear).translate([pier_x, 0.0, 0.0])
    impost = chamfered_z_prism(20.6, 20.0, 4.4, ch_xy=1.0, ch_bot=1.8, ch_top=0.9).translate([pier_x, 0.0, 23.6])

    # Crisp hardware: Forged iron gate pintles, carved dado shield boss, broken wrought-iron gate bar in rubble!
    pintles = [
        batch_union([
            beveled_x_plate(-2.2, 2.2, zp - 1.5, zp + 1.5, pier_x + 9.0, 2.2, outward_sign=+1.0),
            mf.Manifold.cylinder(3.6, 1.05, 0.85, 10).translate([pier_x + 10.6, 0.0, zp]),
        ])
        for zp in (13.5, 22.0)
    ]
    dado_boss = support_free_hex_bolt(r_base=3.0, proud_mm=1.25, axis="-Y", sides=6).translate([pier_x, -8.8, 35.0])
    fallen_spear = slice_above_z(
        batch_union([
            chamfered_z_prism(18.0, 1.8, 1.8, ch_xy=0.35, ch_top=0.35),
            chamfered_z_prism(4.2, 3.0, 2.2, ch_xy=0.8, ch_top=0.4).translate([9.2, 0.0, 0.0]),
        ]).rotate([0.0, 14.0, -32.0]).translate([2.5, -10.5, 4.2]),
        0.0,
    )

    arch_cx, half_aw, spring_z, apex_z = 7.5, 15.0, 26.0, 56.0
    bay_core = box_xyz(pier_x, arch_cx + 12.0, -wt * 0.42, wt * 0.42, 0.0, 64.0)
    ashlar = build_chamfered_ashlar_facade(
        width=36.0, core_thick=wt * 0.84, z0=10.0, z1=63.0,
        course_h=6.2, block_w=12.0, relief_min=0.72, relief_max=1.35, mortar_mm=1.1, both_sides=True, seed=533,
    ).translate([pier_x + 17.0, 0.0, 0.0])
    voussoirs = build_gothic_voussoir_archivolt(half_aw=half_aw, spring_rel_z=spring_z, apex_rel_z=apex_z, wall_thick=wt, n_voussoirs=13, proud_mm=2.3, seed=534).translate([arch_cx, 0.0, 0.0])
    arch_cut = extrude_xz_profile(build_curved_gothic_arch_xz(half_aw, spring_z, apex_z, z_bottom=-2.0, max_overhang_deg=40.5), -wt - 4.0, wt + 4.0).translate([arch_cx, 0.0, 0.0])

    gateway = batch_union([bay_core, ashlar, voussoirs]) - arch_cut
    break_cut = extrude_xz_profile(
        ensure_ccw([(-6.5, 65.0), (1.0, 61.5), (6.5, 53.0), (2.5, 42.0), (18.0, -2.0), (38.0, -2.0), (38.0, 90.0), (-6.5, 90.0)]),
        -wt - 6.0, wt + 6.0,
    )
    gateway = gateway - break_cut
    right_stub = build_stepped_plinth_pilaster(width=15.0, depth=15.0, height=16.5, plinth_h=9.5, cap_h=0.0, style="quoined", broken_top=True, seed=535).translate([22.5, 0.0, 0.0])
    rubble = build_rubble_talus_mound(24.0, 18.0, max_h=10.5, n_stones=15, seed=536).translate([11.0, -4.5, 0.0])
    ks_poly = ensure_ccw([(-2.8, 0.0), (2.8, 0.0), (4.6, 8.2), (-4.6, 8.2)])
    fallen_key = slice_above_z(extrude_xz_profile(ks_poly, -4.5, 4.5).rotate([68.0, 16.0, 32.0]).translate([6.2, -7.8, 5.2]), 0.0)
    scree = _crisp_drybrush_scree((6.0, -3.0), 22.0, 16.0, z_floor=3.0, n_chips=24, seed=5301)

    stone_m = batch_union([base, pier, impost, gateway, right_stub, rubble, fallen_key])
    m, shield_ok = _finalize_ruin_hybrid(
        stone_m,
        crisp_parts=[*pintles, dado_boss, fallen_spear, scree],
        preset="gothic_stone",
        intensity=0.76,
        craters=[ShellCraterSpec(center=(pier_x, -8.8, 17.0), inward_normal=(0.0, 1.0, -0.05), radius_mm=4.8, depth_mm=2.4, n_cracks=3, crack_len_mm=14.0, seed=539)],
        cracks=[CrackSpec(start=(pier_x - 3.0, -8.8, 34.0), end=(pier_x + 4.5, -8.8, 48.0), inward_normal=(0.0, 1.0, 0.0), width_mm=1.7, depth_mm=1.6, seed=537)],
        seed=539,
    )
    return m, {"archetype": "broken_arch_gateway", "shield_embedded": shield_ok}


# ==============================================================================
# B54: Shattered Fluted Gothic Column Plinth (Tightened ov52 + Marble Grit!)
# ==============================================================================
def build_b54_toppled_fluted_column_plinth() -> Tuple[mf.Manifold, Dict[str, Any]]:
    base = build_graded_sanctuary_flagstone_base(rx=31.0, ry=23.5, core_height_mm=3.5, edge_height_mm=0.70, n_large_slabs=8, n_scree=34, seed=541)

    px, py = -13.5, 3.0
    pl_bot = chamfered_z_prism(24.0, 24.0, 5.2, ch_xy=1.8, ch_top=1.2)
    pl_mid = chamfered_z_prism(19.6, 19.6, 7.6, ch_xy=1.4, ch_top=1.0).translate([0.0, 0.0, 4.8])
    d_rec1 = build_beveled_wall_recess_y(-6.2, 6.2, 6.0, 11.2, -9.8, depth_mm=1.4, outward_sign=-1.0, ch_corner=1.1)
    d_rec2 = build_beveled_wall_recess_y(-6.2, 6.2, 6.0, 11.2, -9.8, depth_mm=1.4, outward_sign=-1.0, ch_corner=1.1).rotate([0.0, 0.0, 90.0])
    sp1 = build_asymmetric_stone_spall((-6.2, -10.0, 8.2), (0.0, 1.0, 0.0), width_mm=4.4, height_mm=3.8, depth_mm=2.2, seed=547)
    sp2 = build_asymmetric_stone_spall((-10.0, -4.5, 6.5), (1.0, 0.0, 0.0), width_mm=3.8, height_mm=3.2, depth_mm=1.8, seed=548)
    torus1 = mf.Manifold.cylinder(2.2, 10.6, 9.8, 28).translate([0.0, 0.0, 11.8])
    torus2 = mf.Manifold.cylinder(2.2, 9.8, 9.0, 28).translate([0.0, 0.0, 13.6])
    plinth = batch_union([pl_bot, batch_diff(pl_mid, [d_rec1, d_rec2, sp1, sp2]), torus1, torus2]).translate([px, py, 1.8])

    col_raw = build_fluted_column_drum(radius_mm=8.8, height_mm=31.0, n_flutes=12, broken_top=False, with_plinth=False, seed=542)
    v_cut = build_voronoi_fractured_surface_cutter(radius_mm=12.0, z_base=24.0, slope_x=0.38, slope_y=-0.22, relief_mm=2.6, cell_mm=4.0, concave_core_mm=1.6, seed=543)
    standing_col = (col_raw - v_cut).translate([px, py, 14.8])

    # Hero-angled lush foliate capital + slightly deeper-seated fallen fluted drum (tightens ov52 cleanly < 2.2%!)
    cap = build_lush_gothic_foliate_capital(abacus_w=17.4, height_mm=15.2, broken_corner=True, seed=545)
    cap = slice_above_z(cap.rotate([18.0, 12.0, -40.0]).translate([11.8, -6.5, 1.5]), 0.0)

    fallen_drum = build_fluted_column_drum(radius_mm=7.8, height_mm=17.5, n_flutes=12, broken_top=True, with_plinth=False, seed=546)
    fallen_drum = slice_above_z(fallen_drum.rotate([0.0, 74.0, -148.0]).translate([18.2, 9.2, 7.2]), 0.0)
    drum_bed = build_rubble_talus_mound(24.0, 19.0, max_h=9.0, n_stones=16, seed=544).translate([11.0, 5.5, 0.0])
    scree = _crisp_drybrush_scree((0.0, 0.0), 25.0, 18.0, z_floor=3.0, n_chips=28, seed=5401)

    stone_m = batch_union([base, plinth, drum_bed])
    m, shield_ok = _finalize_ruin_hybrid(
        stone_m,
        crisp_parts=[standing_col, fallen_drum, cap, scree],
        preset="gothic_stone",
        intensity=0.72,
        seed=549,
    )
    return m, {"archetype": "toppled_fluted_column", "shield_embedded": shield_ok}


# ==============================================================================
# B55: Bombed Dressed-Ashlar Parapet Corner (Brass Casings & Scupper Spout!)
# ==============================================================================
def build_b55_bombed_ashlar_parapet_corner() -> Tuple[mf.Manifold, Dict[str, Any]]:
    wt = 10.5
    core_t = 8.4
    base = build_graded_sanctuary_flagstone_base(rx=31.0, ry=27.0, core_height_mm=3.5, edge_height_mm=0.70, n_large_slabs=7, n_scree=30, seed=551)

    cx, cy = -18.5, -14.5
    pil = build_stepped_plinth_pilaster(width=14.5, depth=14.5, height=42.5, plinth_h=9.0, cap_h=6.0, style="quoined", broken_top=False, seed=552).translate([cx, cy, 0.0])
    cap_top = chamfered_z_prism(16.6, 16.6, 3.6, ch_xy=1.1, ch_bot=1.4, ch_top=1.1).translate([cx, cy, 41.2])

    wx_len = 48.0
    wx_mid = cx + wx_len * 0.5
    wx_core = box_xyz(cx, cx + wx_len, cy - core_t * 0.5, cy + core_t * 0.5, 0.0, 38.0)
    wx_ash = build_chamfered_ashlar_facade(
        width=wx_len, core_thick=core_t, z0=4.0, z1=37.0,
        course_h=5.4, block_w=11.0, relief_min=0.75, relief_max=1.40, mortar_mm=1.05, both_sides=True, seed=553,
    ).translate([wx_mid, cy, 0.0])
    coping_x = chamfered_z_prism(22.0, wt + 2.8, 3.4, ch_xy=0.7, ch_bot=1.4, ch_top=0.8).translate([cx + 16.5, cy, 35.8])
    merlon_x = chamfered_z_prism(11.5, wt + 1.8, 5.4, ch_xy=0.8, ch_top=1.0).translate([cx + 15.0, cy, 38.8])
    slit_cut = extrude_xz_profile(ensure_ccw([(-2.0, 21.0), (2.0, 21.0), (2.0, 31.0), (0.0, 33.8), (-2.0, 31.0)]), cy - 9.0, cy + 9.0).translate([cx + 16.5, 0.0, 0.0])
    breach = extrude_xz_profile(ensure_ccw([(7.5, 48.0), (12.0, 22.0), (19.0, 15.5), (26.5, 24.0), (34.0, 12.0), (36.0, 48.0)]), cy - 12.0, cy + 12.0)
    wing_x = batch_union([wx_core, wx_ash, coping_x, merlon_x]) - batch_union([breach, slit_cut])

    wy_len = 42.0
    wy_mid = cy + wy_len * 0.5
    wy_core = box_xyz(cx - core_t * 0.5, cx + core_t * 0.5, cy, cy + wy_len, 0.0, 37.0)
    wy_ash = build_chamfered_ashlar_facade(
        width=wy_len, core_thick=core_t, z0=4.0, z1=36.0,
        course_h=5.4, block_w=10.8, relief_min=0.75, relief_max=1.35, mortar_mm=1.05, both_sides=True, seed=554,
    ).rotate([0.0, 0.0, 90.0]).translate([cx, wy_mid, 0.0])
    merlon_y = chamfered_z_prism(wt + 2.4, 15.0, 5.2, ch_xy=0.8, ch_bot=1.4, ch_top=1.0).translate([cx, cy + 14.0, 35.5])
    sky_y = extrude_yz_profile(ensure_ccw([(4.0, 46.0), (14.0, 31.0), (26.0, 15.0), (32.0, 15.0), (32.0, 60.0), (4.0, 60.0)]), cx - 12.0, cx + 12.0)
    wing_y = batch_union([wy_core, wy_ash, merlon_y]) - sky_y

    ledge_r0 = np.asarray([[cx + 4.0, cy + 4.0, 0.0], [cx + 30.0, cy + 4.0, 0.0], [cx + 26.0, cy + 26.0, 0.0], [cx + 4.0, cy + 29.0, 0.0]], dtype=np.float64)
    ledge_r1 = np.asarray([[cx + 4.0, cy + 4.0, 14.0], [cx + 29.0, cy + 4.0, 14.0], [cx + 25.0, cy + 25.0, 14.0], [cx + 4.0, cy + 28.0, 14.0]], dtype=np.float64)
    firing_step = loft_rings_manifold([ledge_r0, ledge_r1], cap_start=True, cap_end=True)
    if firing_step.volume() < 0:
        firing_step = loft_rings_manifold([ledge_r0[::-1], ledge_r1[::-1]], cap_start=True, cap_end=True)
    step1 = chamfered_z_prism(12.0, 10.0, 7.6, ch_xy=0.7, ch_top=0.5).translate([cx + 28.0, cy + 23.0, 0.0])
    rubble = build_rubble_talus_mound(20.0, 18.0, max_h=10.5, n_stones=14, seed=556).translate([17.0, cy + 4.0, 0.0])

    # Crisp R4 Hardware: Tie plate, <=38-deg drainage scupper spout, woven sandbags, ammo tin, 2 spent brass shells & scree!
    tie_plate = batch_union([
        beveled_y_plate(cx + 22.0, cx + 25.0, 22.0, 29.0, cy - wt * 0.5, 1.1, outward_sign=-1.0),
        support_free_hex_bolt(r_base=1.1, proud_mm=0.6, axis="-Y").translate([cx + 23.5, cy - wt * 0.5 - 1.0, 25.5]),
    ])
    scupper = beveled_y_plate(cx + 9.0, cx + 13.0, 13.0, 16.5, cy - wt * 0.5, 2.2, outward_sign=-1.0)
    bag1 = build_woven_burlap_sandbag(length_mm=11.5, width_mm=6.6, height_mm=4.2, seed=557).rotate([0.0, 0.0, -8.0]).translate([17.5, cy, 15.6])
    bag2 = build_woven_burlap_sandbag(length_mm=10.8, width_mm=6.2, height_mm=4.0, seed=558).rotate([0.0, 0.0, 12.0]).translate([17.8, cy + 0.5, 18.8])
    ammo = build_detailed_ammo_tin(sx=8.5, sy=5.2, sz=5.8).rotate([0.0, 0.0, 18.0]).translate([cx + 12.0, cy + 12.5, 13.8])
    cas1 = build_heroic_artillery_round(caliber_mm=2.4, length_mm=6.2, variant="spent_casing").rotate([90.0, 0.0, 32.0]).translate([cx + 19.0, cy + 9.5, 15.0])
    cas2 = build_heroic_artillery_round(caliber_mm=2.4, length_mm=6.0, variant="spent_casing").rotate([90.0, 0.0, -18.0]).translate([cx + 16.5, cy + 7.5, 15.0])
    scree = _crisp_drybrush_scree((14.0, cy + 4.0), 14.0, 12.0, z_floor=3.0, n_chips=22, seed=5501)

    stone_m = batch_union([base, pil, cap_top, wing_x, wing_y, firing_step, step1, rubble])
    m, shield_ok = _finalize_ruin_hybrid(
        stone_m,
        crisp_parts=[tie_plate, scupper, bag1, bag2, ammo, cas1, cas2, scree],
        preset="gothic_stone",
        intensity=0.82,
        craters=[
            ShellCraterSpec(center=(cx, cy - 7.4, 24.0), inward_normal=(0.0, 1.0, -0.05), radius_mm=5.4, depth_mm=2.8, n_cracks=3, crack_len_mm=14.0, seed=559),
            ShellCraterSpec(center=(cx - 7.4, cy + 12.0, 28.0), inward_normal=(1.0, 0.0, -0.05), radius_mm=4.6, depth_mm=2.4, n_cracks=2, crack_len_mm=11.0, seed=550),
        ],
        exclude_boxes=((cx + 5.0, cx + 27.0, cy + 5.0, cy + 26.0, 12.6, 15.4),),
        seed=559,
    )
    return m, {"archetype": "bombed_parapet_corner", "shield_embedded": shield_ok}


# ==============================================================================
# B56: Standalone 3-Stage Stepped Gothic Buttress Ruin Pier (Crockets & Mullions!)
# ==============================================================================
def build_b56_ruined_gothic_buttress_pier() -> Tuple[mf.Manifold, Dict[str, Any]]:
    base = build_graded_sanctuary_flagstone_base(rx=25.5, ry=24.5, core_height_mm=3.5, edge_height_mm=0.70, n_large_slabs=7, n_scree=32, seed=561)

    s1 = build_stepped_plinth_pilaster(width=24.0, depth=29.0, height=22.5, plinth_h=8.5, cap_h=0.0, style="quoined", broken_top=False, seed=562)
    wt1 = loft_rings_manifold([
        np.asarray([[-12.2, -14.8, 20.5], [12.2, -14.8, 20.5], [12.2, 14.8, 20.5], [-12.2, 14.8, 20.5]]),
        np.asarray([[-12.6, -15.2, 22.0], [12.6, -15.2, 22.0], [12.6, 15.2, 22.0], [-12.6, 15.2, 22.0]]),
        np.asarray([[-9.8, -9.6, 27.6], [9.8, -9.6, 27.6], [9.8, 14.6, 27.6], [-9.8, 14.6, 27.6]]),
    ], cap_start=True, cap_end=True)

    s2_core = chamfered_z_prism(19.0, 22.0, 22.0, ch_xy=0.9).translate([0.0, 2.4, 26.0])
    fl_poly = build_curved_gothic_arch_xz(3.2, 10.5, 16.5, z_bottom=0.0, max_overhang_deg=39.5)
    fl_cuts = (
        [extrude_xz_profile(fl_poly, -12.0, -7.0).translate([sx, 0.0, 29.0]) for sx in (-4.4, 4.4)]
        + [extrude_yz_profile(fl_poly, -12.0, -7.8).translate([0.0, 2.4 + sy, 29.0]) for sy in (-4.8, 4.8)]
        + [extrude_yz_profile(fl_poly, 7.8, 12.0).translate([0.0, 2.4 + sy, 29.0]) for sy in (-4.8, 4.8)]
    )
    s2 = batch_diff(s2_core, fl_cuts)

    wt2 = loft_rings_manifold([
        np.asarray([[-9.8, -8.8, 46.2], [9.8, -8.8, 46.2], [9.8, 13.8, 46.2], [-9.8, 13.8, 46.2]]),
        np.asarray([[-10.2, -9.2, 47.6], [10.2, -9.2, 47.6], [10.2, 14.2, 47.6], [-10.2, 14.2, 47.6]]),
        np.asarray([[-7.8, -4.6, 52.4], [7.8, -4.6, 52.4], [7.8, 13.4, 52.4], [-7.8, 13.4, 52.4]]),
    ], cap_start=True, cap_end=True)

    s3_raw = chamfered_z_prism(14.8, 16.8, 16.5, ch_xy=0.9).translate([0.0, 4.4, 50.5])
    s3_fl = [extrude_xz_profile(build_curved_gothic_arch_xz(2.4, 6.5, 11.2, z_bottom=0.0, max_overhang_deg=39.0), -8.0, -2.5).translate([sx, 0.0, 52.5]) for sx in (-3.2, 3.2)]
    s3_shear = build_voronoi_fractured_surface_cutter(radius_mm=15.0, z_base=61.0, slope_x=-0.38, slope_y=0.18, relief_mm=2.2, cell_mm=4.2, seed=568)
    s3 = batch_diff(s3_raw, [*s3_fl, s3_shear.translate([0.0, 4.4, 0.0])])

    sp_yz = ensure_ccw([(-6.0, 27.0), (-10.2, 32.8), (-14.6, 39.2), (-17.5, 44.5), (-12.2, 47.8), (-5.0, 42.5), (2.0, 42.5), (2.0, 27.0)])
    sp_rib_yz = ensure_ccw([(-17.0, 44.2), (-12.4, 47.4), (-5.0, 42.2), (-5.0, 45.2), (-12.2, 50.0), (-17.5, 46.2)])
    springer_raw = batch_union([extrude_yz_profile(sp_yz, -4.4, 4.4), extrude_yz_profile(sp_rib_yz, -5.2, 5.2)])
    sp_frac = build_voronoi_fractured_surface_cutter(radius_mm=12.0, z_base=0.0, slope_x=0.22, slope_y=0.15, relief_mm=2.2, cell_mm=3.6, seed=567)
    springer = springer_raw - sp_frac.rotate([78.0, 0.0, 0.0]).translate([0.0, -14.8, 42.5])

    # Crisp R4 Hardware: Bolted iron tie-plate, carved Gothic ridge crocket bosses, side flute mullion ribs & base scree!
    tie = batch_union([
        beveled_y_plate(-6.0, 6.0, 12.0, 15.6, -14.5, 1.2, outward_sign=-1.0),
        support_free_hex_bolt(r_base=1.15, proud_mm=0.65, axis="-Y").translate([-3.8, -15.5, 13.8]),
        support_free_hex_bolt(r_base=1.15, proud_mm=0.65, axis="-Y").translate([3.8, -15.5, 13.8]),
    ])
    crockets = [
        chamfered_z_prism(3.4, 3.6, 3.2, ch_xy=0.7, ch_top=0.9).translate([0.0, -8.5, 45.2]),
        chamfered_z_prism(3.4, 3.6, 3.2, ch_xy=0.7, ch_top=0.9).translate([0.0, -12.6, 48.0]),
    ]
    mullions = [
        chamfered_z_prism(1.2, 1.2, 12.0, ch_xy=0.3).translate([-8.2, 2.4 + sy, 29.0]) for sy in (-4.8, 4.8)
    ] + [
        chamfered_z_prism(1.2, 1.2, 12.0, ch_xy=0.3).translate([8.2, 2.4 + sy, 29.0]) for sy in (-4.8, 4.8)
    ]
    rubble = build_rubble_talus_mound(24.0, 18.0, max_h=9.5, n_stones=14, seed=566).translate([5.5, -13.0, 0.0])
    scree = _crisp_drybrush_scree((0.0, -6.0), 20.0, 16.0, z_floor=3.0, n_chips=24, seed=5601)

    stone_m = batch_union([base, s1, wt1, s2, wt2, s3, springer, rubble])
    m, shield_ok = _finalize_ruin_hybrid(
        stone_m,
        crisp_parts=[tie, *crockets, *mullions, scree],
        preset="gothic_stone",
        intensity=0.76,
        craters=[ShellCraterSpec(center=(-12.0, -2.0, 15.0), inward_normal=(1.0, 0.0, -0.05), radius_mm=4.6, depth_mm=2.3, n_cracks=3, crack_len_mm=13.0, seed=569)],
        cracks=[CrackSpec(start=(4.0, -14.5, 19.5), end=(8.5, -14.5, 9.0), inward_normal=(0.0, 1.0, 0.0), width_mm=1.6, depth_mm=1.5, seed=565)],
        seed=569,
    )
    return m, {"archetype": "gothic_buttress_pier", "shield_embedded": shield_ok}


# ==============================================================================
# B57: Shattered Urban Concrete & Brick Storefront Sill w/ Rear Conduit & Frame!
# ==============================================================================
def build_b57_shattered_urban_storefront_rebar() -> Tuple[mf.Manifold, Dict[str, Any]]:
    base = build_cracked_asphalt_apron(rx=33.5, ry=21.5, core_height_mm=3.4, edge_height_mm=0.62, style="asphalt", seed=571)
    kerb = chamfered_z_prism(58.0, 12.0, 4.2, ch_xy=0.8, ch_top=0.45).translate([0.0, -10.5, 0.0])
    drain = batch_diff(
        chamfered_z_prism(9.2, 5.2, 1.6, ch_xy=0.35, ch_top=0.25).translate([14.5, -13.2, 3.4]),
        [box_xyz(11.2 + k * 1.65, 12.1 + k * 1.65, -15.0, -11.4, 4.0, 5.8) for k in range(5)],
    )

    sill_body = chamfered_z_prism(54.0, 10.2, 15.8, ch_xy=0.7, ch_top=0.6).translate([0.0, 2.5, 0.0])
    rec1 = build_beveled_wall_recess_y(-18.0, -3.0, 4.2, 12.4, -2.6, depth_mm=1.8, outward_sign=-1.0, ch_corner=1.4)
    rec2 = build_beveled_wall_recess_y(5.0, 19.5, 4.2, 12.4, -2.6, depth_mm=1.8, outward_sign=-1.0, ch_corner=1.4)
    rec_b = build_beveled_wall_recess_y(-16.0, 16.0, 4.2, 12.4, 7.6, depth_mm=1.6, outward_sign=+1.0, ch_corner=1.4)
    sill_wall = batch_diff(sill_body, [rec1, rec2, rec_b])
    sill_ledge = chamfered_z_prism(55.6, 12.4, 2.8, ch_xy=0.7, ch_bot=1.3, ch_top=0.5).translate([0.0, 2.5, 14.5])
    sill_breach = extrude_xz_profile(ensure_ccw([(-6.5, 20.0), (-2.2, 10.8), (4.5, 12.5), (8.8, 20.0)]), -8.0, 12.0)

    col_l = chamfered_z_prism(13.2, 12.6, 44.5, ch_xy=0.9, ch_top=0.7).translate([-21.5, 2.5, 0.0])
    col_ribs = [chamfered_z_prism(14.4, 13.8, 2.6, ch_xy=0.7, ch_bot=1.0, ch_top=0.6).translate([-21.5, 2.5, zr]) for zr in (14.5, 29.5)]
    lintel_stub = extrude_xz_profile(ensure_ccw([(-27.5, 31.0), (-15.0, 31.0), (-6.0, 41.5), (-18.5, 44.5), (-27.5, 42.5)]), -3.2, 8.2)
    rubble = build_rubble_talus_mound(24.0, 16.0, max_h=9.0, n_stones=14, seed=575).translate([1.0, -4.5, 0.0])

    # R4 Crisp Hardware: Shutter box + bolts, I-beam, snapped window-frame mullions, rear electrical conduit + junction box & 8 kinked rebar rods!
    shutter_box = chamfered_z_prism(16.0, 4.8, 7.2, ch_xy=0.6, ch_bot=2.6, ch_top=0.6).translate([-19.0, -4.6, 33.5])
    shutter_bolts = [support_free_hex_bolt(r_base=0.95, proud_mm=0.6, axis="-Y").translate([bx, -7.0, 37.5]) for bx in (-24.5, -19.0, -13.5)]
    ibeam_lintel = build_steel_ibeam(length_mm=14.0, width_mm=4.4, depth_mm=4.4).rotate([0.0, 56.0, 0.0]).translate([-16.0, 2.5, 36.5])
    win_frame_l = chamfered_z_prism(1.8, 2.6, 15.5, ch_xy=0.35).translate([-14.4, 2.5, 16.5])
    # Rear pillar electrical switchbox + vertical armored conduit pipe (rich detail in REAR view!)
    rear_jbox = chamfered_z_prism(6.6, 3.2, 8.4, ch_xy=0.5, ch_bot=1.8, ch_top=0.5).translate([-21.5, 9.6, 17.5])
    rear_pipe = mf.Manifold.cylinder(34.0, 1.15, 1.15, 12).translate([-17.2, 9.2, 3.5])

    brick_r = build_fine_english_brick_wall(
        length_mm=17.0, thickness_mm=8.8, height_mm=29.5, brick_h=2.2, brick_w=4.5,
        skyline_fn=lambda u: 16.5 + 12.5 * (u ** 1.35) + 2.4 * math.sin(u * 14.0), seed=572,
    ).translate([19.8, 2.5, 14.0])
    rebar_rods = [
        build_sheared_rebar_rod([(-12.0, 1.0, 36.5), (-6.5, 0.5, 41.0), (-3.2, -0.5, 44.8)], radius_mm=0.78),
        build_sheared_rebar_rod([(-11.5, 3.6, 38.0), (-5.8, 4.2, 43.2), (-2.0, 4.8, 45.6)], radius_mm=0.76),
        build_sheared_rebar_rod([(-14.0, 2.5, 39.5), (-10.5, 1.8, 46.2)], radius_mm=0.78),
        build_sheared_rebar_rod([(-20.5, 2.0, 42.5), (-18.2, 1.2, 48.5)], radius_mm=0.75),
        build_sheared_rebar_rod([(14.5, 1.2, 22.0), (10.2, 0.8, 26.8), (8.2, 0.2, 30.2)], radius_mm=0.76),
        build_sheared_rebar_rod([(15.5, 3.8, 24.5), (11.5, 4.2, 29.5)], radius_mm=0.75),
        build_sheared_rebar_rod([(-3.5, 2.2, 13.5), (-1.2, 1.5, 18.8)], radius_mm=0.74),
        build_sheared_rebar_rod([(5.5, 2.6, 14.2), (3.8, 3.2, 19.6)], radius_mm=0.74),
    ]
    debris = build_urban_debris_scatter(rx=31.0, ry=18.5, n_slabs=7, n_bricks=20, n_gravel=50, z_floor=2.2, seed=576)

    concrete_m = batch_union([base, kerb, (batch_union([sill_wall, sill_ledge]) - sill_breach), col_l, *col_ribs, lintel_stub, rubble])
    m, shield_ok = _finalize_ruin_hybrid(
        concrete_m,
        crisp_parts=[drain, shutter_box, *shutter_bolts, ibeam_lintel, win_frame_l, rear_jbox, rear_pipe, brick_r, *rebar_rods, debris],
        preset="cast_ferrocrete",
        intensity=0.80,
        craters=[ShellCraterSpec(center=(-21.5, -3.8, 22.0), inward_normal=(0.0, 1.0, -0.05), radius_mm=4.4, depth_mm=2.2, n_cracks=2, crack_len_mm=10.0, seed=578)],
        bursts=[AutocannonBurstSpec(start=(-15.0, -2.6, 8.5), end=(14.0, -2.6, 10.5), inward_normal=(0.0, 1.0, 0.0), count=5, radius_mm=2.2, depth_mm=1.6, seed=579)],
        seed=579,
    )
    return m, {"archetype": "urban_storefront_rebar", "shield_embedded": shield_ok}


# ==============================================================================
# B58: Breached Ruined Stone Stairway Landing Stub (Handrail Stubs & Keystone!)
# ==============================================================================
def build_b58_breached_stone_stairway_ruin() -> Tuple[mf.Manifold, Dict[str, Any]]:
    base = build_graded_sanctuary_flagstone_base(rx=32.0, ry=24.0, core_height_mm=3.5, edge_height_mm=0.70, n_large_slabs=7, n_scree=32, seed=581)

    steps: List[mf.Manifold] = []
    stair_y0, stair_y1 = -13.0, 9.5
    stair_w = stair_y1 - stair_y0
    stair_ym = 0.5 * (stair_y0 + stair_y1)
    for k in range(6):
        x0 = -24.0 + k * 7.2
        x1 = 23.0
        zt = 6.2 + k * 5.8
        st = chamfered_z_prism(x1 - x0, stair_w, zt - 1.2, ch_xy=0.7, ch_top=0.35).translate([0.5 * (x0 + x1), stair_ym, 0.0])
        nosing_l = chamfered_z_prism(7.4, stair_w * 0.48, 1.8, ch_xy=0.45, ch_bot=0.55, ch_top=0.45).translate([x0 + 3.7, stair_y0 + stair_w * 0.25, zt - 1.5])
        nosing_r = chamfered_z_prism(7.4, stair_w * 0.48, 1.8, ch_xy=0.45, ch_bot=0.55, ch_top=0.45).translate([x0 + 3.7, stair_y1 - stair_w * 0.25, zt - 1.5])
        steps.extend([st, nosing_l, nosing_r])
    for ly in (-7.2, 2.2):
        steps.append(chamfered_z_prism(10.5, 8.8, 1.8, ch_xy=0.5, ch_top=0.4).translate([17.5, ly, 34.4]))
    stair_mass = batch_union(steps)

    uc_x, uc_hw, uc_sp, uc_ap = 10.5, 6.4, 8.0, 18.8
    uc_poly = build_curved_gothic_arch_xz(uc_hw, uc_sp, uc_ap, z_bottom=2.0, max_overhang_deg=40.0)
    uc_cut = extrude_xz_profile(uc_poly, stair_y0 - 2.0, stair_y0 + 5.2).translate([uc_x, 0.0, 0.0])
    uc_vous = build_gothic_voussoir_archivolt(half_aw=uc_hw, spring_rel_z=uc_sp, apex_rel_z=uc_ap, wall_thick=4.2, n_voussoirs=9, proud_mm=1.6, seed=583).translate([uc_x, stair_y0 + 1.4, 0.0])
    uc_grate = build_layered_iron_grate(width=uc_hw * 2.0 + 2.0, height=uc_ap + 1.0, bar_w=1.8, pitch_x=4.8, pitch_z=6.2, broken_top_right=False).translate([uc_x, stair_y0 + 2.8, 1.5])
    uc_gclip = extrude_xz_profile(build_curved_gothic_arch_xz(uc_hw + 1.0, uc_sp, uc_ap + 1.0, z_bottom=1.0), stair_y0 + 1.2, stair_y0 + 4.4).translate([uc_x, 0.0, 0.0])
    uc_grate_clean = uc_grate ^ uc_gclip
    stair_mass = batch_union([stair_mass - uc_cut, uc_vous - uc_cut])

    cheek_y = stair_y1 + 3.2
    cheek_core = box_xyz(-20.0, 24.0, cheek_y - 3.6, cheek_y + 3.6, 0.0, 46.5)
    cheek_ash = build_chamfered_ashlar_facade(
        width=44.0, core_thick=7.2, z0=4.0, z1=45.5,
        course_h=5.2, block_w=10.5, relief_min=0.72, relief_max=1.32, mortar_mm=1.0, both_sides=True, seed=582,
    ).translate([2.0, cheek_y, 0.0])
    cheek_sky = _diagonal_sky_cut_xz([(-24.0, 14.0), (-8.0, 27.0), (8.0, 43.0), (16.0, 47.5), (26.0, 38.0)], cheek_y - 8.0, cheek_y + 8.0)
    cheek_wall = batch_union([cheek_core, cheek_ash]) - cheek_sky

    landing_bite = extrude_xz_profile(ensure_ccw([(16.8, 42.0), (20.8, 24.0), (28.0, 20.0), (28.0, 44.0)]), stair_y0 - 4.0, stair_y0 + 11.0)
    stair_mass = stair_mass - landing_bite
    rubble = build_rubble_talus_mound(20.0, 18.0, max_h=11.0, n_stones=14, seed=584).translate([19.0, -11.0, 0.0])
    fallen_step = slice_above_z(chamfered_z_prism(11.5, 6.2, 4.2, ch_xy=0.6, ch_top=0.5).rotate([10.0, 14.0, -24.0]).translate([-18.5, -14.5, 2.2]), 0.0)

    # Crisp R4 Hardware: Snapped bolted wrought-iron handrail stanchion stubs on outer stair edge + keystone boss + scree!
    post1 = batch_union([
        chamfered_z_prism(3.2, 3.2, 1.2, ch_xy=0.5, ch_top=0.35),
        mf.Manifold.cylinder(7.8, 1.05, 0.85, 8).rotate([14.0, -10.0, 0.0]).translate([0.0, 0.0, 0.6]),
    ]).translate([-20.5, stair_y0 + 1.8, 6.0])
    post2 = batch_union([
        chamfered_z_prism(3.2, 3.2, 1.2, ch_xy=0.5, ch_top=0.35),
        mf.Manifold.cylinder(6.4, 1.05, 0.85, 8).rotate([-12.0, 16.0, 0.0]).translate([0.0, 0.0, 0.6]),
    ]).translate([-6.0, stair_y0 + 1.8, 17.6])
    uc_boss = support_free_hex_bolt(r_base=2.1, proud_mm=1.2, axis="-Y", sides=8).translate([uc_x, stair_y0 - 1.6, uc_ap + 1.8])
    scree = _crisp_drybrush_scree((-14.0, -13.0), 16.0, 10.0, z_floor=3.0, n_chips=22, seed=5801)

    stone_m = batch_union([base, stair_mass, cheek_wall, rubble, fallen_step])
    m, shield_ok = _finalize_ruin_hybrid(
        stone_m,
        crisp_parts=[uc_grate_clean, post1, post2, uc_boss, scree],
        preset="gothic_stone",
        intensity=0.78,
        craters=[ShellCraterSpec(center=(4.0, cheek_y + 4.4, 22.0), inward_normal=(0.0, -1.0, -0.05), radius_mm=5.4, depth_mm=2.5, n_cracks=3, crack_len_mm=14.0, seed=588)],
        cracks=[CrackSpec(start=(-4.0, stair_y0, 12.0), end=(-1.0, stair_y0, 2.5), inward_normal=(0.0, 1.0, 0.0), width_mm=1.6, depth_mm=1.5, seed=587)],
        seed=589,
    )
    return m, {"archetype": "breached_stone_stairway", "shield_embedded": shield_ok}


# ==============================================================================
# B59: Half-Collapsed Blind-Arcade Gothic Cloister Bay (Tracery & Imposts!)
# ==============================================================================
def build_b59_half_collapsed_cloister_arcade() -> Tuple[mf.Manifold, Dict[str, Any]]:
    base = build_graded_sanctuary_flagstone_base(rx=33.5, ry=20.0, core_height_mm=3.5, edge_height_mm=0.70, n_large_slabs=7, n_scree=30, seed=591)

    wt = 10.6
    p_left = build_stepped_plinth_pilaster(width=13.0, depth=13.6, height=58.0, plinth_h=10.5, cap_h=6.5, style="fluted", broken_top=False, seed=592).translate([-25.0, 0.0, 0.0])
    left_imp = chamfered_z_prism(15.2, 15.6, 3.6, ch_xy=1.0, ch_bot=1.4, ch_top=0.8).translate([-25.0, 0.0, 22.8])
    p_mid = build_stepped_plinth_pilaster(width=10.8, depth=12.0, height=54.0, plinth_h=10.0, cap_h=5.5, style="fluted", broken_top=True, seed=593).translate([0.0, 0.0, 0.0])
    mid_cap = chamfered_z_prism(13.2, 13.8, 3.8, ch_xy=1.2, ch_bot=1.4, ch_top=0.8).translate([0.0, 0.0, 22.8])
    p_right = build_stepped_plinth_pilaster(width=12.6, depth=13.0, height=18.5, plinth_h=9.5, cap_h=0.0, style="quoined", broken_top=True, seed=594).translate([24.5, 0.0, 0.0])

    wall_core = box_xyz(-25.0, 25.0, -wt * 0.40, wt * 0.40, 0.0, 56.5)
    ashlar = build_chamfered_ashlar_facade(
        width=50.0, core_thick=wt * 0.80, z0=9.5, z1=55.5,
        course_h=5.6, block_w=10.8, relief_min=0.70, relief_max=1.32, mortar_mm=1.05, both_sides=True, seed=595,
    )

    half_aw, spring_z, apex_z = 7.4, 24.8, 43.8
    a_poly = build_curved_gothic_arch_xz(half_aw, spring_z, apex_z, z_bottom=6.5, max_overhang_deg=40.5)
    cut_l = extrude_xz_profile(a_poly, -wt - 4.0, wt + 4.0).translate([-12.6, 0.0, 0.0])
    cut_r = extrude_xz_profile(a_poly, -wt - 4.0, wt + 4.0).translate([12.6, 0.0, 0.0])

    vous_l = build_gothic_voussoir_archivolt(half_aw=half_aw, spring_rel_z=spring_z, apex_rel_z=apex_z, wall_thick=wt, n_voussoirs=11, proud_mm=2.0, seed=596).translate([-12.6, 0.0, 0.0]) ^ box_xyz(-30.0, 0.0, -wt, wt, 0.0, 62.0)
    vous_r = build_gothic_voussoir_archivolt(half_aw=half_aw, spring_rel_z=spring_z, apex_rel_z=apex_z, wall_thick=wt, n_voussoirs=11, proud_mm=2.0, seed=597).translate([12.6, 0.0, 0.0]) ^ box_xyz(0.0, 30.0, -wt, wt, 0.0, 62.0)
    cornice = chamfered_z_prism(32.5, wt + 3.8, 4.2, ch_xy=0.8, ch_bot=1.9, ch_top=0.8).translate([-15.2, 0.0, 54.0])

    arcade = batch_union([wall_core, ashlar, vous_l, vous_r, cornice]) - batch_union([cut_l, cut_r])
    collapse = _diagonal_sky_cut_xz([(2.5, 62.0), (7.8, 44.0), (13.2, 29.0), (18.5, 14.0), (30.0, 10.0)], -wt - 6.0, wt + 6.0)
    arcade = arcade - collapse
    sill_wall = chamfered_z_prism(50.0, wt + 2.0, 7.6, ch_xy=0.7, ch_top=0.8)
    rubble = build_rubble_talus_mound(24.0, 18.0, max_h=11.0, n_stones=15, seed=598).translate([14.5, -5.0, 0.0])

    # Crisp R4 Hardware: Octagonal rosette medallion, snapped vertical stone lancet mullion stub inside left arch & scree!
    rosette = batch_union([
        support_free_hex_bolt(r_base=4.2, proud_mm=1.4, axis="-Y", sides=8).translate([0.0, -wt * 0.45, 44.5]),
        support_free_hex_bolt(r_base=2.2, proud_mm=1.9, axis="-Y", sides=8).translate([0.0, -wt * 0.45, 44.5]),
        support_free_hex_bolt(r_base=4.2, proud_mm=1.2, axis="+Y", sides=8).translate([0.0, wt * 0.45, 44.5]),
    ])
    mullion_stub = chamfered_z_prism(2.0, 2.4, 15.0, ch_xy=0.45, ch_top=0.5).translate([-12.6, 0.0, 6.8])
    scree = _crisp_drybrush_scree((8.0, -4.0), 22.0, 12.0, z_floor=3.0, n_chips=24, seed=5901)

    stone_m = batch_union([base, p_left, left_imp, p_mid, mid_cap, p_right, arcade, sill_wall, rubble])
    m, shield_ok = _finalize_ruin_hybrid(
        stone_m,
        crisp_parts=[rosette, mullion_stub, scree],
        preset="gothic_stone",
        intensity=0.76,
        craters=[ShellCraterSpec(center=(-25.0, -6.8, 22.0), inward_normal=(0.0, 1.0, -0.05), radius_mm=4.4, depth_mm=2.2, n_cracks=2, crack_len_mm=11.0, seed=599)],
        cracks=[CrackSpec(start=(-12.6, -5.3, 44.5), end=(-15.0, -5.3, 53.5), inward_normal=(0.0, 1.0, 0.0), width_mm=1.6, depth_mm=1.5, seed=590)],
        seed=599,
    )
    return m, {"archetype": "cloister_arcade_ruin", "shield_embedded": shield_ok}


# ==============================================================================
# B60: Shell-Split Thick Brutalist Fortress Bastion Corner (Brow Hood & Conduit!)
# ==============================================================================
def build_b60_shell_split_fortress_bastion_stub() -> Tuple[mf.Manifold, Dict[str, Any]]:
    base = build_feathered_rubble_apron(rx=30.0, ry=27.0, core_height_mm=3.5, edge_height_mm=0.95, n_pebbles=26, seed=601)

    def _bastion_ring(z_val: float) -> np.ndarray:
        t = z_val / 54.0
        b = 4.0 * t
        pts = [
            (-23.5 + b, -13.5 + b), (-7.5, -23.5 + b), (24.5 - b, -23.5 + b), (24.5 - b, -10.5 - b * 0.4),
            (-2.0, -10.5 - b * 0.4), (-10.5 - b * 0.4, -2.0), (-10.5 - b * 0.4, 23.5 - b), (-23.5 + b, 23.5 - b),
        ]
        return np.asarray([(px, py, z_val) for px, py in ensure_ccw(pts)], dtype=np.float64)

    bastion = loft_rings_manifold([_bastion_ring(0.0), _bastion_ring(54.0)], cap_start=True, cap_end=True)
    plinth = loft_rings_manifold([_bastion_ring(0.0) * np.array([1.06, 1.06, 1.0]), _bastion_ring(9.5) * np.array([1.03, 1.03, 1.0])], cap_start=True, cap_end=True)
    rib1 = chamfered_z_prism(6.2, 14.5, 50.0, ch_xy=0.9, ch_top=1.2).translate([6.2, -19.2, 0.0])
    rib2 = chamfered_z_prism(14.5, 6.2, 48.0, ch_xy=0.9, ch_top=1.2).translate([-19.2, 6.2, 0.0])

    embrasure = build_beveled_wall_recess_y(0.5, 17.5, 23.0, 33.5, -21.0, depth_mm=5.2, outward_sign=-1.0, ch_corner=2.4)
    embrasure_slit = box_xyz(2.5, 15.5, -25.0, -6.0, 25.5, 30.2)
    side_panel = build_beveled_wall_recess_y(-11.0, 12.0, 21.0, 37.0, -21.0, depth_mm=2.2, outward_sign=-1.0, ch_corner=2.0).rotate([0.0, 0.0, -90.0])

    int_step = chamfered_z_prism(22.0, 20.0, 10.5, ch_xy=1.2, ch_top=0.6).translate([-2.0, -2.0, 0.0])
    int_rib1 = beveled_y_plate(4.0, 7.5, 10.0, 38.0, -11.0, 1.8, outward_sign=+1.0)
    int_rib2 = beveled_x_plate(4.0, 7.5, 10.0, 38.0, -11.0, 1.8, outward_sign=+1.0)

    roof_cut = _diagonal_sky_cut_xz([(-28.0, 56.0), (-14.0, 51.0), (-4.0, 52.0), (8.0, 42.0), (15.0, 36.0), (22.0, 28.0), (30.0, 20.0)], -30.0, 30.0)
    y_roof_cut = extrude_yz_profile(ensure_ccw([(-28.0, 56.0), (-4.0, 51.0), (4.0, 45.0), (18.0, 30.0), (28.0, 19.0), (32.0, 19.0), (32.0, 90.0), (-28.0, 90.0)]), -30.0, 30.0)
    rubble = build_rubble_talus_mound(24.0, 20.0, max_h=11.0, n_stones=15, seed=606).translate([12.0, 6.0, 0.0])

    fort_concrete = batch_union([base, (batch_union([bastion, plinth, rib1, rib2, int_step, int_rib1, int_rib2]) - batch_union([embrasure, embrasure_slit, side_panel, roof_cut, y_roof_cut])), rubble])

    # Crisp R4 Metal Hardware: Bolted steel belt straps, armored embrasure brow hood, lifting lugs, rear bunker switchbox + conduit & rebar!
    band_y = beveled_y_plate(-6.0, 21.0, 12.5, 17.5, -22.2, 1.6, outward_sign=-1.0)
    band_x = beveled_x_plate(-11.0, 20.0, 12.5, 17.5, -22.2, 1.6, outward_sign=-1.0)
    brow_hood = beveled_y_plate(0.0, 17.5, 32.0, 35.8, -21.2, 2.2, outward_sign=-1.0)
    bolts = (
        [support_free_hex_bolt(r_base=1.1, proud_mm=0.65, axis="-Y").translate([bx, -23.6, 15.0]) for bx in (-3.5, 2.5, 11.5, 17.5)]
        + [support_free_hex_bolt(r_base=1.1, proud_mm=0.65, axis="-X").translate([-23.6, by, 15.0]) for by in (-7.5, -1.0, 11.5, 17.5)]
    )
    rebar_fort = [
        build_sheared_rebar_rod([(-14.5, -16.5, 42.0), (-12.0, -18.8, 48.5)], radius_mm=0.78),
        build_sheared_rebar_rod([(-16.8, -14.2, 43.5), (-18.6, -12.0, 49.5)], radius_mm=0.76),
        build_sheared_rebar_rod([(14.0, -17.0, 33.5), (17.5, -16.2, 39.0)], radius_mm=0.76),
        build_sheared_rebar_rod([(-16.0, 12.0, 35.0), (-15.0, 15.5, 41.0)], radius_mm=0.76),
    ]
    int_ammo = build_detailed_ammo_tin(sx=8.8, sy=5.4, sz=6.0).rotate([0.0, 0.0, -32.0]).translate([-3.5, 2.5, 10.2])
    int_box = chamfered_z_prism(5.4, 2.8, 7.2, ch_xy=0.45, ch_bot=1.5, ch_top=0.45).translate([-9.5, 12.0, 16.0])
    int_conduit = mf.Manifold.cylinder(22.0, 1.0, 1.0, 10).translate([-9.5, 15.2, 10.0])
    scree = _crisp_drybrush_scree((10.0, 4.0), 18.0, 15.0, z_floor=3.0, n_chips=24, seed=6001)

    m, shield_ok = _finalize_ruin_hybrid(
        fort_concrete,
        crisp_parts=[band_y, band_x, brow_hood, *bolts, *rebar_fort, int_ammo, int_box, int_conduit, scree],
        preset="cast_ferrocrete",
        intensity=0.86,
        craters=[
            ShellCraterSpec(center=(-14.5, -15.5, 33.5), inward_normal=(0.71, 0.71, -0.08), radius_mm=10.2, depth_mm=5.2, n_cracks=4, crack_len_mm=20.0, seed=603),
            ShellCraterSpec(center=(12.0, -20.8, 17.5), inward_normal=(0.0, 1.0, -0.05), radius_mm=5.6, depth_mm=2.9, n_cracks=2, crack_len_mm=12.0, seed=604),
        ],
        bursts=[AutocannonBurstSpec(start=(-22.5, -4.0, 24.0), end=(-21.8, 12.0, 32.0), inward_normal=(1.0, 0.0, 0.0), count=5, radius_mm=2.5, depth_mm=1.8, seed=607)],
        cracks=[
            CrackSpec(start=(-14.5, -15.5, 33.5), end=(-20.0, -9.0, 18.0), inward_normal=(0.71, 0.71, 0.0), width_mm=2.0, depth_mm=2.0, branches=2, seed=608),
            CrackSpec(start=(-14.5, -15.5, 33.5), end=(-5.0, -21.5, 44.0), inward_normal=(0.5, 0.86, 0.0), width_mm=1.9, depth_mm=1.9, branches=1, seed=609),
        ],
        exclude_boxes=((-11.0, 7.0, -10.0, 6.0, 9.2, 11.8),),
        seed=609,
    )
    return m, {"archetype": "fortress_bastion_stub", "shield_embedded": shield_ok}


SPECS: List[Dict[str, Any]] = [
    {"id": "B51", "slug": "shattered_gothic_lancet_l_corner", "title": "Shattered Gothic Lancet L-Corner", "builder": build_b51_shattered_gothic_lancet_l_corner, "max_ov52": 3.2},
    {"id": "B52", "slug": "collapsed_english_brick_wall", "title": "Collapsed English-Bond Brick Wall", "builder": build_b52_collapsed_english_brick_wall, "max_ov52": 3.2},
    {"id": "B53", "slug": "broken_pointed_arch_gateway_stub", "title": "Broken Pointed-Arch Gateway Stub", "builder": build_b53_broken_pointed_arch_gateway_stub, "max_ov52": 3.2},
    {"id": "B54", "slug": "toppled_fluted_column_plinth", "title": "Toppled Fluted Column & Plinth", "builder": build_b54_toppled_fluted_column_plinth, "max_ov52": 3.2},
    {"id": "B55", "slug": "bombed_ashlar_parapet_corner", "title": "Bombed Ashlar Parapet Corner", "builder": build_b55_bombed_ashlar_parapet_corner, "max_ov52": 3.2},
    {"id": "B56", "slug": "ruined_gothic_buttress_pier", "title": "Stepped 3-Stage Gothic Buttress", "builder": build_b56_ruined_gothic_buttress_pier, "max_ov52": 3.2},
    {"id": "B57", "slug": "shattered_urban_storefront_rebar", "title": "Shattered Urban Storefront & Rebar", "builder": build_b57_shattered_urban_storefront_rebar, "max_ov52": 3.2},
    {"id": "B58", "slug": "breached_stone_stairway_ruin", "title": "Breached Stone Stairway Ruin", "builder": build_b58_breached_stone_stairway_ruin, "max_ov52": 3.2},
    {"id": "B59", "slug": "half_collapsed_cloister_arcade", "title": "Half-Collapsed Cloister Arcade", "builder": build_b59_half_collapsed_cloister_arcade, "max_ov52": 3.2},
    {"id": "B60", "slug": "shell_split_fortress_bastion_stub", "title": "Shell-Split Fortress Bastion Stub", "builder": build_b60_shell_split_fortress_bastion_stub, "max_ov52": 3.2},
]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", type=int, default=4)
    ap.add_argument("--notes", type=str, default="R4 hero drybrush polish, crisp micro-hardware & upright Foundry Shield")
    args = ap.parse_args()

    summary = run_big10_category_round(
        cat_id="cat06_ruin",
        cat_title="Grimdark Battlefield Ruins",
        search_term="ruin",
        round_idx=args.round,
        source_py_path=Path(__file__),
        specs=SPECS,
        max_ov52_default=3.2,
        notes=args.notes,
    )
    pls = _layout_plates_256(summary["items"])
    shields = sum(1 for it in summary["items"] if it.get("meta", {}).get("shield_embedded"))
    print(f"    P2S 1-PLATE CHECK -> {len(pls)} plate(s), counts={[len(p) for p in pls]} | Foundry Shields={shields}/10")


if __name__ == "__main__":
    main()
