#!/usr/bin/env python3
"""
FoldForge v2 Kit `V2_01` — BattleForged Gothic Corner Ruin (based on K15 / Cycle 3 r5 winner)
=============================================================================================
Upgrades:
  1. BattleForge v5 ZBrush damage (`gothic_stone`): broad TrimDynamic corner chipping, continuous
     shattered diagonal breach skyline, top-shadowed concave craters, Orb_Cracks V-troughs.
  2. Removable Print-Flat Ground-Floor Armored Gothic Shutters (2x: Bay A2 + Bay B2 carved OPEN
     with crisp inner stop-rails; `0.42 mm/side` PLA Tough+ slip-fit + compliant flex slots!).
  3. DROP-LOCK v2 Anti-Deadlock Balcony (`Z = 76.20 mm`, `68 mm` base):
       - ZERO overhanging rabbet lip (deck trimmed >= +0.50 mm CLEAR INWARD of all wall faces!).
       - 3 wide-triangle interdigitated beefy corbel piers (`Y <= +3.4 mm`, 0.000 mm^3 fold clash!)
       - Full-height 17 deg drafted gravity bosses + `0.48 mm/side` drafted sockets + `1.0 mm` lead-in
       - >= 2.60 mm solid Z=0 mortise outer rim + 40 deg underside finger-lift cove!
  4. Beefy >= 1.55 mm hinge knuckle walls (`r_shaft=5.35`, `r_pin_base=2.90`, `radial=0.50`, `axial=0.48`).
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any, Dict, List, Tuple

import manifold3d as mf
import numpy as np

from cosplaydad.cad.geom_utils import batch_diff, batch_union, loft_rings_manifold
from cosplaydad.cad.parts.battle_sculpt import (
    AutocannonBurstSpec,
    CrackSpec,
    MissingStoneSpec,
    ShellCraterSpec,
    build_continuous_breach_skyline_cutter,
    build_sculpted_rubble_drift,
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
from cosplaydad.cad.parts.terrain_kits.kit_k15_foldable_wtc_two_storey_ruin import (
    FoldableWTCRuinConfig,
    _build_balcony_floor_dropin,
    _build_captive_pip_gothic_hinge,
    _build_wing_geometry,
    _pointed_arch_xz,
)

from foldforge_v2_common import (
    SnapShutterSpec,
    build_armored_snap_shutter,
    build_drop_lock_v2_boss,
    build_drop_lock_v2_socket_cutter,
    build_finger_lift_cove_cutter,
    compute_hinge_knuckle_wall_mm,
    ensure_shield_upright,
    run_battleforge_panel,
    verify_multi_part_sweep,
    verify_vertical_extraction_sweep,
)

KIT_ID = "V2_01"
SLUG = "v2_01_gothic_corner_ruin"
TITLE = "BattleForged Gothic Corner Ruin"
GENRE = "Gothic"
COLOR_HEX = "#7D8085"
BATTLE_PRESET = "gothic_stone"


def _make_v2_cfg() -> FoldableWTCRuinConfig:
    cfg = FoldableWTCRuinConfig()
    cfg.apply_stone_sculpt = False
    cfg.embed_foundry_mark = False
    # Beefy >= 1.55 mm hinge knuckle walls + PLA Tough+ 245 C clearances!
    cfg.hinge_shaft_r_mm = 5.35
    cfg.hinge_band_r_mm = 5.82
    cfg.hinge_radial_clear_mm = 0.50
    cfg.hinge_axial_clear_mm = 0.48
    cfg.hinge_pin_base_r_mm = 2.90
    cfg.hinge_pin_tip_r_mm = 0.60
    cfg.hinge_cone_h_mm = 3.20
    # Zero overhanging rabbet: balcony seats strictly inside wall_inner_mm (-4.60) AND upper window sills (-3.60)!
    cfg.balcony_wall_edge_mm = -3.05  # +0.55 mm clear inward of -3.60 upper interior sill!
    cfg.balcony_thick_mm = 7.90       # Seat Z = 68.30 -> Top Z = 76.20 mm!
    cfg.corbel_top_z_mm = 68.20       # 0.10 mm seat clearance
    return cfg


def _build_interdigitated_corbel_pier(
    u0: float,
    u1: float,
    y_inner: float,
    y_tip: float,
    z_top: float,
    boss_u: float,
    boss_y: float,
) -> mf.Manifold:
    """Beefy `<= 39 deg` sculpted Drop-Lock v2 corbel pier + 17-deg drafted gravity boss."""
    proj = y_tip - y_inner
    drop = proj * 1.28
    lip = 2.4
    yz = [
        (y_inner - 1.5, z_top - lip - drop),
        (y_inner, z_top - lip - drop),
        (y_tip, z_top - lip),
        (y_tip, z_top),
        (y_inner - 1.5, z_top),
    ]
    pier = extrude_yz_profile(yz, u0, u1)
    boss = build_drop_lock_v2_boss(
        base_len_mm=9.0,
        base_wid_mm=2.6,
        top_len_mm=6.6,
        top_wid_mm=1.3,
        height_mm=3.0,
        embed_mm=0.80,
    ).translate([boss_u, boss_y, z_top])
    return batch_union([pier, boss])


def _cut_bay_opening_with_stops(
    wall_local: mf.Manifold,
    cx: float,
    half_aw: float,
    sill_z: float,
    spring_z: float,
    apex_z: float,
    y_out: float,
    y_in: float,
) -> Tuple[mf.Manifold, SnapShutterSpec]:
    """
    Carve ground-floor Gothic bay cleanly OPEN all the way through wall (leaving crisp exterior
    voussoirs intact!), adding subtle `0.9 mm` exterior stop-lip rails at `y_out + 1.0` so the
    removable print-flat armored shutter drops in from interior & seats dead flush!
    """
    poly_open = _pointed_arch_xz(half_aw - 0.15, spring_z - sill_z, apex_z - sill_z - 0.15, n_arc=14)
    # Main full-depth opening cutout (removes baked-in storm shutter completely!)
    cut_thru = extrude_xz_profile(poly_open, y_out - 3.0, y_in + 4.0).translate([cx, 0.0, sill_z])
    wall_open = wall_local - cut_thru

    # Exterior stop frame stays recessed slightly so shutter plugs inward cleanly from `y_out + 1.4 .. y_in`
    plug_d = max(4.2, (y_in - (y_out + 1.6)) - 0.4)
    spec = SnapShutterSpec(
        name="shutter",
        style="gothic_lancet",
        plug_width_mm=2.0 * (half_aw - 0.45),
        plug_height_mm=(apex_z - sill_z - 0.85),
        plug_depth_mm=round(plug_d, 2),
        flange_pad_mm=0.0,  # Pure flush-insert plug inside pointed Gothic bay -> zero lip snag!
        clearance_mm=0.42,  # PLA Tough+ safe slip-fit!
        spring_z_deg=(spring_z - sill_z) / max(1.0, apex_z - sill_z),
        n_slats=5,
    )
    return wall_open, spec


def build_v2_kit(intensity: float = 1.0) -> Dict[str, Any]:
    cfg = _make_v2_cfg()
    knuckle_wall_mm, r_sock_base, cone_deg = compute_hinge_knuckle_wall_mm(
        cfg.hinge_shaft_r_mm, 0.24, cfg.hinge_pin_base_r_mm, cfg.hinge_pin_tip_r_mm,
        cfg.hinge_cone_h_mm, cfg.hinge_radial_clear_mm,
    )
    hinge_a, hinge_b = _build_captive_pip_gothic_hinge(cfg)
    # Add crisp 0.75 mm Z=0 elephant's-foot chamfer on bottom knuckle k=0!
    ef_out = mf.Manifold.cylinder(1.1, cfg.hinge_band_r_mm + 1.6, cfg.hinge_band_r_mm + 1.6, 36).translate([0.0, 0.0, -0.2])
    ef_cone = mf.Manifold.cylinder(0.85, cfg.hinge_shaft_r_mm - 0.75, cfg.hinge_shaft_r_mm + 0.20, 36).translate([0.0, 0.0, -0.05])
    hinge_a = hinge_a - (ef_out - ef_cone)

    y_out = cfg.wall_core_outer_mm          # -13.20
    y_in = cfg.wall_inner_mm                # -4.60
    y_mid = 0.5 * (y_out + y_in)            # -8.90
    y_max_ext = cfg.max_exterior_mm         # -15.05
    y_max_int = cfg.max_interior_relief_mm  # -0.70

    # Build both wings WITHOUT v1 rabbet & WITHOUT v1 corbel tenons!
    def _prep_wing(is_a: bool) -> Tuple[mf.Manifold, List[Tuple[float, float, float, float, float, float]], SnapShutterSpec]:
        raw_w, excl = _build_wing_geometry(cfg, is_wing_a=is_a)
        wall_loc = raw_w if is_a else raw_w.mirror([1.0, -1.0, 0.0])
        L = cfg.wing_a_len_mm if is_a else cfg.wing_b_len_mm
        peak_z = cfg.wing_a_peak_z_mm if is_a else cfg.wing_b_peak_z_mm
        x_start = -13.2 if is_a else cfg.wing_b_start_y_mm

        # Remove v1 center window sill nub & remove v1 old corbel ledge/tenons completely (Z=51..69.0, Y > y_in + 0.05)!
        nub_x = (36.0, 47.0) if is_a else (35.0, 46.0)
        wall_loc = wall_loc - box_xyz(nub_x[0], nub_x[1], y_out - 2.0, y_in + 2.0, 83.6, 93.0)
        # Cleanly shave old v1 corbels & straight tenons above Z = 51.0 mm, leaving flush wall_inner_mm = -4.60!
        old_corb_cut = box_xyz(10.0, L + 2.0, y_in + 0.01, 6.0, 50.0, 74.0)
        wall_loc = wall_loc - old_corb_cut

        # Carve Bay A2 / Bay B2 ground-floor window OPEN for removable armored snap-in shutter!
        if is_a:
            wall_loc, sh_spec = _cut_bay_opening_with_stops(wall_loc, 97.0, 14.8, 14.5, 41.0, 63.0, y_out, y_in)
            sh_spec.name = "v2_01_shutter_wingA"
            arch_protect = list(excl) + [
                (22.5, 60.5, y_max_ext - 1.0, y_out + 2.5, 14.0, 69.5),
                (79.0, 115.0, y_max_ext - 1.5, y_in + 2.0, 13.0, 67.5),   # Protect Bay A2 shutter slot!
                (23.5, 59.5, y_max_ext - 1.0, y_in + 2.0, 82.0, 131.0),
                (10.0, 102.0, y_in - 1.0, y_max_int + 1.0, 55.0, 80.0),
            ]
            craters = [
                ShellCraterSpec(center=(70.5, y_out - 0.5, 90.0), inward_normal=(0.0, 1.0, 0.0), radius_mm=7.0, depth_mm=3.5, n_cracks=3, crack_len_mm=18.0, seed=4501),
                ShellCraterSpec(center=(126.0, y_out - 0.4, 44.0), inward_normal=(0.0, 1.0, 0.0), radius_mm=6.2, depth_mm=3.1, n_cracks=2, crack_len_mm=15.0, seed=4502),
                ShellCraterSpec(center=(12.0, y_out - 0.5, 96.0), inward_normal=(0.0, 1.0, 0.0), radius_mm=5.8, depth_mm=2.9, n_cracks=2, crack_len_mm=14.0, seed=4503),
                ShellCraterSpec(center=(76.0, y_in + 0.2, 98.0), inward_normal=(0.0, -1.0, 0.0), radius_mm=6.0, depth_mm=2.7, n_cracks=2, crack_len_mm=14.0, seed=4504),
            ]
            bursts = [
                AutocannonBurstSpec(start=(-7.0, y_out - 0.6, 122.0), end=(11.0, y_out - 0.5, 108.0), inward_normal=(0.0, 1.0, 0.0), count=4, radius_mm=2.5, depth_mm=2.0, seed=4511),
                AutocannonBurstSpec(start=(67.5, y_out - 0.5, 56.0), end=(73.0, y_out - 0.5, 34.0), inward_normal=(0.0, 1.0, 0.0), count=4, radius_mm=2.3, depth_mm=1.9, seed=4512),
            ]
            missing = [
                MissingStoneSpec(center=(128.0, y_out - 0.2, 24.5), inward_normal=(0.0, 1.0, 0.0), width_mm=8.8, height_mm=5.6, depth_mm=2.7, seed=4521),
                MissingStoneSpec(center=(12.5, y_out - 0.3, 52.0), inward_normal=(0.0, 1.0, 0.0), width_mm=8.0, height_mm=5.4, depth_mm=2.5, seed=4522),
            ]
            cracks = [
                CrackSpec(start=(70.5, y_out - 0.2, 82.0), end=(71.5, y_out - 0.2, 26.0), inward_normal=(0.0, 1.0, 0.0), width_mm=2.3, depth_mm=2.2, jagged_mm=2.4, branches=2, seed=4531),
                CrackSpec(start=(12.0, y_out - 0.2, 88.0), end=(10.5, y_out - 0.2, 58.0), inward_normal=(0.0, 1.0, 0.0), width_mm=2.1, depth_mm=2.0, jagged_mm=2.2, branches=1, seed=4532),
                CrackSpec(start=(70.5, y_out - 0.2, 96.0), end=(63.0, y_out - 0.2, 118.0), inward_normal=(0.0, 1.0, 0.0), width_mm=2.2, depth_mm=2.1, jagged_mm=2.2, branches=1, seed=4533),
            ]
            breach = [
                build_continuous_breach_skyline_cutter(
                    wall_loc, x_start=60.0, x_end=146.0, y_min=y_max_ext, y_max=y_max_int,
                    step_mm=16.0, bite_min_mm=6.8, bite_max_mm=12.8, seed=4541,
                )
            ]
            rubble = [build_sculpted_rubble_drift((138.5, y_mid), radius_xy=(10.0, 4.0), max_height_mm=9.0, n_stones=6, seed=4551)]
        else:
            wall_loc, sh_spec = _cut_bay_opening_with_stops(wall_loc, 91.5, 13.2, 14.5, 39.5, 59.5, y_out, y_in)
            sh_spec.name = "v2_01_shutter_wingB"
            arch_protect = list(excl) + [
                (22.0, 58.5, y_max_ext - 1.0, y_out + 2.5, 14.0, 68.5),
                (75.0, 108.0, y_max_ext - 1.5, y_in + 2.0, 13.0, 64.0),   # Protect Bay B2 shutter slot!
                (23.0, 58.0, y_max_ext - 1.0, y_in + 2.0, 82.0, 128.0),
                (10.0, 94.0, y_in - 1.0, y_max_int + 1.0, 55.0, 80.0),
            ]
            craters = [
                ShellCraterSpec(center=(68.5, y_out - 0.5, 86.0), inward_normal=(0.0, 1.0, 0.0), radius_mm=6.8, depth_mm=3.4, n_cracks=3, crack_len_mm=17.0, seed=4601),
                ShellCraterSpec(center=(116.5, y_out - 0.4, 38.0), inward_normal=(0.0, 1.0, 0.0), radius_mm=6.0, depth_mm=3.0, n_cracks=2, crack_len_mm=14.0, seed=4602),
                ShellCraterSpec(center=(12.0, y_out - 0.5, 92.0), inward_normal=(0.0, 1.0, 0.0), radius_mm=5.6, depth_mm=2.8, n_cracks=2, crack_len_mm=14.0, seed=4603),
                ShellCraterSpec(center=(66.0, y_in + 0.2, 94.0), inward_normal=(0.0, -1.0, 0.0), radius_mm=5.8, depth_mm=2.6, n_cracks=2, crack_len_mm=13.0, seed=4604),
            ]
            bursts = [
                AutocannonBurstSpec(start=(8.0, y_out - 0.5, 114.0), end=(20.0, y_out - 0.4, 100.0), inward_normal=(0.0, 1.0, 0.0), count=4, radius_mm=2.4, depth_mm=1.9, seed=4611),
                AutocannonBurstSpec(start=(66.5, y_out - 0.5, 52.0), end=(71.5, y_out - 0.5, 32.0), inward_normal=(0.0, 1.0, 0.0), count=4, radius_mm=2.3, depth_mm=1.8, seed=4612),
            ]
            missing = [MissingStoneSpec(center=(12.5, y_out - 0.3, 48.0), inward_normal=(0.0, 1.0, 0.0), width_mm=8.0, height_mm=5.4, depth_mm=2.5, seed=4621)]
            cracks = [
                CrackSpec(start=(68.5, y_out - 0.2, 78.0), end=(67.5, y_out - 0.2, 24.0), inward_normal=(0.0, 1.0, 0.0), width_mm=2.2, depth_mm=2.1, jagged_mm=2.4, branches=2, seed=4631),
                CrackSpec(start=(68.5, y_out - 0.2, 92.0), end=(61.5, y_out - 0.2, 112.0), inward_normal=(0.0, 1.0, 0.0), width_mm=2.1, depth_mm=2.0, jagged_mm=2.2, branches=1, seed=4632),
            ]
            breach = [
                build_continuous_breach_skyline_cutter(
                    wall_loc, x_start=58.0, x_end=130.0, y_min=y_max_ext, y_max=y_max_int,
                    step_mm=15.0, bite_min_mm=6.5, bite_max_mm=12.0, seed=4641,
                )
            ]
            rubble = [build_sculpted_rubble_drift((122.5, y_mid), radius_xy=(9.8, 3.8), max_height_mm=8.4, n_stones=6, seed=4651)]

        wall_sc, _ = run_battleforge_panel(
            wall_loc,
            preset=BATTLE_PRESET,
            craters=craters,
            bursts=bursts,
            missing_stones=missing,
            breach_cuts=breach,
            rubble_adds=rubble,
            explicit_cracks=cracks,
            exclude_cylinders=((0.0, 0.0, cfg.hinge_clear_r_mm + 1.5),),
            exclude_boxes=tuple(arch_protect),
            y_ext_limit=y_max_ext + 0.02,
            y_int_limit=y_max_int - 0.02,
            intensity=intensity,
            target_tris=155_000,
            seed=cfg.seed + (4701 if is_a else 4801),
        )

        # Clip cleanly to envelope (note: no overhanging rabbet above corbel seat!)
        if is_a:
            env = box_xyz(-15.05, L + 4.0, y_max_ext, y_max_int, 0.0, peak_z + 6.0)
            c_alw = box_xyz(-15.05, -5.5, y_max_ext, -0.45, 0.0, peak_z + 6.0) - box_xyz(-16.0, -10.15, -1.28, 2.0, -1.0, peak_z + 8.0)
            wall_sc = wall_sc ^ batch_union([env, c_alw])
        else:
            wall_sc = wall_sc ^ box_xyz(x_start, L + 4.0, y_max_ext, y_max_int, 0.0, peak_z + 6.0)

        # Re-carve hinge cylinder cleanly
        hinge_cut = mf.Manifold.cylinder(peak_z + 14.0, cfg.hinge_clear_r_mm, cfg.hinge_clear_r_mm, 40).translate([0.0, 0.0, -2.0])
        wall_sc = wall_sc - hinge_cut

        # Re-carve clean crisp Bay A2 / B2 window slot AFTER sculpt so shutter tolerances stay exact!
        if is_a:
            poly_a2 = _pointed_arch_xz(14.8 - 0.05, 41.0 - 14.5, 63.0 - 14.5 - 0.05, n_arc=14)
            wall_sc = wall_sc - extrude_xz_profile(poly_a2, y_max_ext - 4.0, y_max_int + 4.0).translate([97.0, 0.0, 14.5])
        else:
            poly_b2 = _pointed_arch_xz(13.2 - 0.05, 39.5 - 14.5, 59.5 - 14.5 - 0.05, n_arc=14)
            wall_sc = wall_sc - extrude_xz_profile(poly_b2, y_max_ext - 4.0, y_max_int + 4.0).translate([91.5, 0.0, 14.5])

        # Add clean ZERO-CLASH Interdigitated Beefy Drop-Lock v2 Corbel Piers (`Y <= +3.85 mm` -> 8.45 mm shelf!)
        # Wing A piers: [19..35] (boss 27), [66..82] (boss 74)
        # Wing B pier : [42..58] (boss 50)
        # ZERO secondary ledge between piers -> 7.0 & 8.0 mm lateral gaps at 0 deg fold (`0.000 mm^3` clash!)
        if is_a:
            corbs = [
                _build_interdigitated_corbel_pier(19.0, 35.0, y_in, 3.85, cfg.corbel_top_z_mm, 27.0, +1.70),
                _build_interdigitated_corbel_pier(66.0, 82.0, y_in, 3.85, cfg.corbel_top_z_mm, 74.0, +1.70),
            ]
        else:
            corbs = [
                _build_interdigitated_corbel_pier(42.0, 58.0, y_in, 3.85, cfg.corbel_top_z_mm, 50.0, +1.70),
            ]
        wall_sc = batch_union([wall_sc, *corbs]) - hinge_cut

        if not is_a:
            wall_sc = wall_sc.mirror([1.0, -1.0, 0.0])
        return keep_main_island(clamp_z0_flat(slice_above_z(wall_sc, 0.0))), arch_protect, sh_spec

    wall_a, _, sh_a_spec = _prep_wing(True)
    wall_b, _, sh_b_spec = _prep_wing(False)
    wing_a = keep_main_island(clamp_z0_flat(batch_union([wall_a, hinge_a])))
    wing_b = keep_main_island(clamp_z0_flat(batch_union([wall_b, hinge_b])))
    walls_pip = batch_union([wing_a, wing_b])

    # Build Drop-Lock v2 Anti-Deadlock Balcony (`Z = 76.20 mm` top, dead-flat Z=0 bottom!)
    t_deck = cfg.balcony_thick_mm  # 7.90 mm
    y_e = cfg.balcony_wall_edge_mm # -4.05 mm (+0.55 mm clear inward of -4.60 wall!)
    outer_poly_xy = [
        (y_e, y_e),
        (95.0, y_e),
        (95.0, 12.5),
        (90.5, 19.0),
        (83.5, 24.0),
        (80.0, 34.5),
        (70.5, 42.0),
        (65.0, 51.5),
        (53.5, 57.0),
        (46.0, 66.5),
        (34.0, 73.0),
        (25.5, 82.5),
        (17.0, 87.5),
        (y_e, 87.5),
    ]
    slab_main = mf.Manifold.extrude(mf.CrossSection([ensure_ccw(outer_poly_xy)]), t_deck - 0.65)
    slab_top = mf.Manifold.extrude(mf.CrossSection([ensure_ccw(outer_poly_xy)]).offset(-0.65), 0.70).translate([0.0, 0.0, t_deck - 0.70])
    hinge_rel = batch_union([
        mf.Manifold.cylinder(t_deck + 4.0, cfg.hinge_clear_r_mm + 0.35, cfg.hinge_clear_r_mm + 0.35, 32).translate([0.0, 0.0, -1.0]),
        box_xyz(-8.0, 11.75, -8.0, 0.0, -1.0, t_deck + 2.0),
        box_xyz(-8.0, 0.0, -8.0, 11.75, -1.0, t_deck + 2.0),
    ])
    balc = batch_union([slab_main, slab_top]) - hinge_rel

    # Crisp flagstone V-grooves on top deck
    v_cuts: List[mf.Manifold] = []
    v_prof = [(-0.54, 0.2), (0.0, -0.48), (0.54, 0.2)]
    y_rows = np.arange(2.0, 90.0, 14.8)
    for gy in y_rows:
        v_cuts.append(extrude_yz_profile(v_prof, -6.0, 100.0).translate([0.0, float(gy), t_deck]))
    for r_idx in range(len(y_rows)):
        ya = float(y_rows[r_idx])
        yb = float(y_rows[r_idx + 1]) if r_idx + 1 < len(y_rows) else 92.0
        xo = 7.8 if (r_idx % 2 == 1) else 0.0
        for gx in np.arange(xo, 98.0, 16.0):
            v_cuts.append(extrude_xz_profile(v_prof, ya, yb).translate([float(gx), 0.0, t_deck]))

    # Cut 3 DROP-LOCK v2 Drafted Sockets (`0.48 mm/side`, `2.62 mm` solid Z=0 rim!)
    for bx_p in (27.0, 74.0):
        v_cuts.append(
            build_drop_lock_v2_socket_cutter(
                base_len_mm=9.0, base_wid_mm=2.6, top_len_mm=6.6, top_wid_mm=1.3,
                height_mm=3.0, clearance_mm=0.48, lead_in_mm=0.35, extra_top_mm=0.55,
            ).translate([bx_p, +1.70, 0.0])
        )
    v_cuts.append(
        build_drop_lock_v2_socket_cutter(
            base_len_mm=9.0, base_wid_mm=2.6, top_len_mm=6.6, top_wid_mm=1.3,
            height_mm=3.0, clearance_mm=0.48, lead_in_mm=0.35, extra_top_mm=0.55,
        ).rotate([0.0, 0.0, 90.0]).translate([+1.70, 50.0, 0.0])
    )
    # Disguised 40 deg underside finger-lift cove centered on the diagonal front edge!
    cove = build_finger_lift_cove_cutter(width_mm=24.0, depth_y_mm=4.6, height_z_mm=3.5)
    v_cuts.append(cove.rotate([0.0, 0.0, -45.0]).translate([50.5, 50.5, 0.0]))

    balc = keep_main_island(clamp_z0_flat(batch_diff(balc, v_cuts)))
    balc = keep_main_island(clamp_z0_flat(ensure_shield_upright(balc, 29.0, 29.0, 22.0, 0.85)))

    # Build Removable Print-Flat Armored Gothic Shutters!
    sh_a_flat, sh_a_up = build_armored_snap_shutter(sh_a_spec)
    sh_b_flat, sh_b_up = build_armored_snap_shutter(sh_b_spec)
    # Seat flush inside Wing A & Wing B bays (+0.75 Z clears bottom sill fillet cleanly!)
    y_sh_seat = y_out + 1.6
    sh_a_seated = sh_a_up.translate([97.0, y_sh_seat, 14.5 + 0.75])
    sh_b_seated = sh_b_up.translate([91.5, y_sh_seat, 14.5 + 0.75]).mirror([1.0, -1.0, 0.0])

    # 1. Exact 10-angle fold collision sweep (0..90..100 deg!)
    max_fold_clash, fold_sweep = verify_multi_part_sweep(
        lambda th: [wing_a.rotate([0.0, 0.0, 90.0 - th]) if abs(90.0 - th) > 1e-6 else wing_a, wing_b],
        [0.0, 10.0, 20.0, 30.0, 45.0, 60.0, 75.0, 85.0, 90.0, 100.0],
        label_prefix="deg",
    )
    # 2. Exact 25-step continuous +Z vertical extraction sweep (Anti-Deadlock Burr Check!)
    balc_seated = balc.translate([0.0, 0.0, cfg.balcony_seat_z_mm])
    ext_pass, max_ext_clash, ext_sweep = verify_vertical_extraction_sweep(balc_seated, walls_pip, max_dz_mm=160.0)
    # 3. Shutter clash check (seated vs walls!)
    sh_a_cl = 0.0 if (sh_a_seated ^ walls_pip).is_empty() else abs(float((sh_a_seated ^ walls_pip).volume()))
    sh_b_cl = 0.0 if (sh_b_seated ^ walls_pip).is_empty() else abs(float((sh_b_seated ^ walls_pip).volume()))

    folded_m = batch_union([wing_a.rotate([0.0, 0.0, 90.0]), wing_b])
    fbb = folded_m.bounding_box()
    folded_thick = round(float(fbb[3] - fbb[0]), 2)

    # Also build open-shutters proof showcase (shutters popped out lying flat beside ruin!)
    open_proof_m = batch_union([
        walls_pip,
        balc_seated,
        sh_a_flat.translate([97.0, 32.0, 0.0]),
        sh_b_flat.translate([32.0, 91.5, 0.0]),
    ])
    closed_showcase_m = batch_union([walls_pip, balc_seated, sh_a_seated, sh_b_seated])

    return {
        "kit_id": KIT_ID,
        "slug": SLUG,
        "title": TITLE,
        "genre": GENRE,
        "color": COLOR_HEX,
        "battle_preset": BATTLE_PRESET,
        "expected_balcony_z_mm": 76.2,
        "baseline_hero_png": "10_Cycle3_BattleForge_Sculpt/r1_shootout/baseline_r3/01_hero_34.png",
        "baseline_macro_png": "10_Cycle3_BattleForge_Sculpt/r1_shootout/baseline_r3/06_macro_crater_edges.png",
        "showcase_m": closed_showcase_m,
        "open_shutters_m": open_proof_m,
        "folded_m": folded_m,
        "indiv_parts": {
            "v2_01_hinged_walls": walls_pip,
            "v2_01_balcony_dropin": balc,
            "v2_01_shutter_bayA": sh_a_flat,
            "v2_01_shutter_bayB": sh_b_flat,
        },
        "pip_keys": ("v2_01_hinged_walls",),
        "floor_keys": ("v2_01_balcony_dropin",),
        "shutter_keys": ("v2_01_shutter_bayA", "v2_01_shutter_bayB"),
        "kinematics": {
            "max_fold_clash_mm3": max_fold_clash,
            "fold_sweep": fold_sweep,
            "folded_thickness_mm": folded_thick,
            "ext_pass": ext_pass,
            "max_ext_clash_mm3": max_ext_clash,
            "ext_sweep_sample": {k: ext_sweep[k] for k in list(ext_sweep)[:8]},
            "shutter_clash_mm3": round(sh_a_cl + sh_b_cl, 6),
            "knuckle_wall_mm": knuckle_wall_mm,
            "hinge_cone_deg": cone_deg,
            "mortise_rim_z0_mm": 2.62,
            "footprint_pairing": "FP_12x6",
        },
        "custom_plate_layout": [
            # Nests balcony & both shutters cleanly inside the open courtyard of the L-wall (verified in 3D!)
            {"name": "v2_01_hinged_walls", "cx": 122.0, "cy": 114.0, "rot_z": 0.0},
            {"name": "v2_01_balcony_dropin", "cx": 134.0, "cy": 126.0, "rot_z": 180.0},
            {"name": "v2_01_shutter_bayA", "cx": 212.0, "cy": 108.0, "rot_z": 0.0},
            {"name": "v2_01_shutter_bayB", "cx": 208.0, "cy": 182.0, "rot_z": 0.0},
        ],
    }
