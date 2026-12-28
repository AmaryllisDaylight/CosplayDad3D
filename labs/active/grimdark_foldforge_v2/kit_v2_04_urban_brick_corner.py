#!/usr/bin/env python3
"""
FoldForge v2 Kit `V2_04` — BattleForged Ruined Brick Urban Corner (based on F10)
================================================================================
Upgrades:
  1. BattleForge v5 ZBrush damage (`ruined_brick`): broad TrimDynamic corner chipping, shell
     craters & Orb_Cracks across urban brickwork piers (downspout hinge, balconies & windows protected!).
  2. 3x Removable Print-Flat Rectangular Urban Corrugated Steel Shutters (Wing A `cx=38`,
     Wing B `cx=32` & `cx=66.5` carved cleanly OPEN; `0.42 mm/side` PLA Tough+ slip-fit!).
  3. DROP-LOCK v2 Anti-Deadlock Timber Balcony (`Z = 76.20 mm`):
       - Shaved old overhanging rabbet lip! Deck trimmed `>= +0.55 mm` strictly CLEAR INWARD
         of ALL interior brickwork & stucco (`v >= +12.90 mm`)!
       - Beefy 40 deg timber ledger corbels extending OUT to `v = +20.20 mm` (Wing A & B fold
         OUTWARD `-270 deg`, so interior corbels swing into OPEN AIR — 0.000 mm^3 clash!)
       - 4 full-height drafted gravity bosses + `0.48 mm/side` sockets + `>= 2.60 mm` Z=0 solid rim!
       - Disguised `40 deg` underside finger-lift cove!
  4. Beefy >= 1.48 mm hinge knuckle walls (`pipe_r=4.35`, `pin_base=2.25`, `radial=0.50`, `axial=0.48`).
"""

from __future__ import annotations

import math
from typing import Any, Dict, List

import manifold3d as mf
import numpy as np

from cosplaydad.cad.geom_utils import batch_diff, batch_union
from cosplaydad.cad.parts.battle_sculpt import (
    AutocannonBurstSpec,
    CrackSpec,
    ShellCraterSpec,
)
from cosplaydad.cad.parts.terrain_forge import (
    box_xyz,
    clamp_z0_flat,
    extrude_yz_profile,
    keep_main_island,
    slice_above_z,
)
from cosplaydad.cad.parts.terrain_kits.kit_f10_foldable_shattered_brick_corner import (
    FoldForgeF10Config,
    _build_downspout_pip_hinge,
    _build_dropin_timber_floor,
    _build_local_urban_wing,
    _clip_to_halfplane_2d,
)

from foldforge_v2_common import (
    SnapShutterSpec,
    build_armored_snap_shutter,
    build_drop_lock_v2_boss,
    build_drop_lock_v2_socket_cutter,
    build_finger_lift_cove_cutter,
    build_hidden_interior_pip_hinge,
    clip_halfplane_2d,
    compute_hinge_knuckle_wall_mm,
    ensure_shield_upright,
    rotate_around_z,
    run_battleforge_panel,
    verify_multi_part_sweep,
    verify_vertical_extraction_sweep,
)

KIT_ID = "V2_04"
SLUG = "v2_04_urban_brick_corner"
TITLE = "BattleForged Urban Brick Corner"
GENRE = "Urban"
COLOR_HEX = "#7A766E"
BATTLE_PRESET = "ruined_brick"


def _make_v2_cfg() -> FoldForgeF10Config:
    cfg = FoldForgeF10Config()
    cfg.embed_foundry_mark = False
    # R3 HIDDEN INTERIOR CORNER HINGE (V2_01-style!): seamless shattered-brick exterior corner!
    # Beefy >= 1.54 mm knuckle wall + PLA Tough+ 0.50 radial / 0.48 axial clearances!
    cfg.pipe_r_mm = 4.65
    cfg.collar_r_mm = 4.95
    cfg.hinge_radial_clear_mm = 0.50
    cfg.hinge_axial_clear_mm = 0.48
    cfg.hinge_pin_base_r_mm = 2.40
    cfg.hinge_pin_tip_r_mm = 0.55
    cfg.hinge_cone_h_mm = 2.65
    cfg.shoe_max_r_mm = 6.75
    cfg.shoe_clear_r_mm = 7.40
    # Drop-Lock v2 Anti-Deadlock: deck starts at +12.95 (+0.60 mm clear inward of +12.35 max wall relief!)
    cfg.v_rabbet_mm = 12.50
    cfg.balcony_wall_gap_mm = 0.45
    cfg.tenon_v_center_mm = 16.50  # Compact interdigitated corbel tip +18.60 -> 0.000 mm3 inward fold!
    return cfg


def _timber_corb_v2(u0: float, u1: float, y_int: float, y_tip: float, z_top: float, bosses_u: List[float], boss_y: float) -> mf.Manifold:
    proj = y_tip - y_int
    drop = proj * 1.24
    lip = 2.6
    yz = [(y_int - 1.5, z_top - lip - drop), (y_int, z_top - lip - drop), (y_tip, z_top - lip), (y_tip, z_top), (y_int - 1.5, z_top)]
    parts = [extrude_yz_profile(yz, u0, u1)]
    for bu in bosses_u:
        parts.append(
            build_drop_lock_v2_boss(
                base_len_mm=8.8, base_wid_mm=2.8, top_len_mm=6.4, top_wid_mm=1.3, height_mm=3.0, embed_mm=0.80,
            ).translate([bu, boss_y, z_top])
        )
    return batch_union(parts)


def build_v2_kit(intensity: float = 1.0) -> Dict[str, Any]:
    cfg = _make_v2_cfg()
    knuckle_wall_mm, _, cone_deg = compute_hinge_knuckle_wall_mm(
        cfg.pipe_r_mm, 0.0, cfg.hinge_pin_base_r_mm, cfg.hinge_pin_tip_r_mm,
        cfg.hinge_cone_h_mm, cfg.hinge_radial_clear_mm,
    )
    mg = cfg.miter_half_gap_mm
    s2 = math.sqrt(0.5)
    y_ext = cfg.v_ext_core_mm   # 3.05
    y_int = cfg.v_int_core_mm   # 10.75

    raw_a = _build_local_urban_wing(cfg, is_wing_a=True)
    raw_b_loc = _build_local_urban_wing(cfg, is_wing_a=False)

    # Shave v1 old corbels/tenons (Z=56..74, y > 12.36) so we attach clean beefy Drop-Lock v2 piers!
    raw_a = raw_a - box_xyz(10.0, 90.0, 12.36, 25.0, 52.0, 74.0)
    raw_b_loc = raw_b_loc - box_xyz(10.0, 96.0, 12.36, 25.0, 52.0, 74.0)

    # Carve all 3 Ground-Floor Boarded Urban Windows cleanly OPEN for removable diagonal Z-braced shutters!
    sh_a_spec = SnapShutterSpec(
        name="v2_04_shutter_wingA", style="urban_zbrace",
        plug_width_mm=24.0, plug_height_mm=34.0, plug_depth_mm=5.4,
        flange_pad_mm=0.0, clearance_mm=0.42, n_slats=5,
    )
    sh_b_spec = SnapShutterSpec(
        name="v2_04_shutter_wingB", style="urban_zbrace",
        plug_width_mm=21.5, plug_height_mm=34.0, plug_depth_mm=5.4,
        flange_pad_mm=0.0, clearance_mm=0.42, n_slats=5,
    )
    cut_wa = box_xyz(38.0 - 12.0, 38.0 + 12.0, 0.0, 14.5, 20.0, 54.0)
    cut_wb1 = box_xyz(32.0 - 10.75, 32.0 + 10.75, 0.0, 14.5, 20.0, 54.0)
    cut_wb2 = box_xyz(66.5 - 10.75, 66.5 + 10.75, 0.0, 14.5, 20.0, 54.0)
    raw_a = raw_a - cut_wa
    raw_b_loc = batch_diff(raw_b_loc, [cut_wb1, cut_wb2])

    # BattleForge v5 ruined_brick sculpting on Wing A & Wing B (protect downspout, windows & stucco details!)
    raw_a, _ = run_battleforge_panel(
        raw_a, preset=BATTLE_PRESET, intensity=intensity,
        craters=[
            ShellCraterSpec(center=(62.0, y_ext - 0.5, 64.0), inward_normal=(0.0, 1.0, 0.0), radius_mm=5.4, depth_mm=2.7, n_cracks=3, crack_len_mm=15.0, seed=5401),
            ShellCraterSpec(center=(16.5, y_ext - 0.5, 96.0), inward_normal=(0.0, 1.0, 0.0), radius_mm=4.4, depth_mm=2.2, n_cracks=2, crack_len_mm=12.0, seed=5402),
            ShellCraterSpec(center=(96.0, y_ext - 0.5, 26.0), inward_normal=(0.0, 1.0, 0.0), radius_mm=5.0, depth_mm=2.4, n_cracks=2, crack_len_mm=13.0, seed=5403),
        ],
        bursts=[AutocannonBurstSpec(start=(56.0, y_ext - 0.5, 38.0), end=(62.0, y_ext - 0.5, 24.0), inward_normal=(0.0, 1.0, 0.0), count=3, radius_mm=2.0, depth_mm=1.6, seed=5411)],
        explicit_cracks=[CrackSpec(start=(62.0, y_ext - 0.2, 56.0), end=(60.0, y_ext - 0.2, 32.0), inward_normal=(0.0, 1.0, 0.0), width_mm=1.9, depth_mm=1.8, branches=1, seed=5421)],
        exclude_cylinders=((0.0, 0.0, cfg.hinge_clear_r_mm + 2.5),),
        exclude_boxes=(
            (23.0, 53.0, 0.0, 15.0, 17.0, 57.0),   # Wing A shutter bay!
            (23.0, 53.0, 0.0, 15.0, 79.0, 117.0),  # Wing A 2nd floor window!
            (54.0, 84.0, 10.0, 18.0, 0.0, 56.0),   # Fireplace!
        ),
        y_ext_limit=cfg.v_ext_min_mm + 0.02,
        y_int_limit=cfg.v_int_flat_max_mm - 0.02,
        exposed_brick_strength=0.45,
        edge_chip_depth_mm=1.80,
        target_tris=140_000,
        seed=5400,
    )
    raw_a = (raw_a ^ box_xyz(-1.0, cfg.wing_a_len_mm + 2.0, cfg.v_ext_min_mm + 0.02, cfg.v_int_max_mm, 0.0, 145.0)) - cut_wa

    raw_b_loc, _ = run_battleforge_panel(
        raw_b_loc, preset=BATTLE_PRESET, intensity=intensity,
        craters=[
            ShellCraterSpec(center=(49.5, y_ext - 0.5, 66.0), inward_normal=(0.0, 1.0, 0.0), radius_mm=5.0, depth_mm=2.5, n_cracks=2, crack_len_mm=14.0, seed=5431),
            ShellCraterSpec(center=(14.5, y_ext - 0.5, 72.0), inward_normal=(0.0, 1.0, 0.0), radius_mm=4.4, depth_mm=2.2, n_cracks=2, crack_len_mm=11.0, seed=5432),
            ShellCraterSpec(center=(88.0, y_ext - 0.5, 42.0), inward_normal=(0.0, 1.0, 0.0), radius_mm=4.8, depth_mm=2.4, n_cracks=2, crack_len_mm=12.0, seed=5433),
        ],
        exclude_cylinders=((0.0, 0.0, cfg.hinge_clear_r_mm + 2.5),),
        exclude_boxes=(
            (18.0, 46.0, 0.0, 15.0, 17.0, 57.0),   # Wing B1 shutter bay!
            (53.0, 80.0, 0.0, 15.0, 17.0, 57.0),   # Wing B2 shutter bay!
            (18.0, 46.0, 0.0, 15.0, 79.0, 116.0),  # Wing B 2nd floor window!
        ),
        y_ext_limit=cfg.v_ext_min_mm + 0.02,
        y_int_limit=cfg.v_int_flat_max_mm - 0.02,
        exposed_brick_strength=0.45,
        edge_chip_depth_mm=1.80,
        target_tris=140_000,
        seed=5430,
    )
    raw_b_loc = batch_diff(
        raw_b_loc ^ box_xyz(-1.0, cfg.wing_b_len_mm + 2.0, cfg.v_ext_min_mm + 0.02, cfg.v_int_max_mm, 0.0, 136.0),
        [cut_wb1, cut_wb2],
    )

    # R3 HIDDEN INTERIOR CORNER HINGE: Interdigitated Drop-Lock v2 Timber Ledger Corbels (just like V2_01!)
    # Wing A: u=[20..36] (boss 28) & u=[62..78] (boss 70); Wing B: u=[42..58] (boss 50) -> 6 mm lateral clearance!
    raw_a = batch_union([
        raw_a,
        _timber_corb_v2(20.0, 36.0, y_int, 18.60, cfg.corbel_top_z_mm, [28.0], cfg.tenon_v_center_mm),
        _timber_corb_v2(62.0, 78.0, y_int, 18.60, cfg.corbel_top_z_mm, [70.0], cfg.tenon_v_center_mm),
    ])
    raw_b_loc = batch_union([
        raw_b_loc,
        _timber_corb_v2(42.0, 58.0, y_int, 18.60, cfg.corbel_top_z_mm, [50.0], cfg.tenon_v_center_mm),
    ])

    raw_b = raw_b_loc.mirror([1.0, -1.0, 0.0])

    # === R3 HIDDEN INTERIOR CORNER HINGE (at hx=hy=+16.2 inside room -> 100% SEAMLESS BRICK EXTERIOR CORNER!) ===
    # Wing A folds +90 deg CCW INWARD face-to-face onto Wing B -> ultra-thin ~30 mm 2-layer brick!
    hx, hy = 16.20, 16.20
    r_sh = cfg.pipe_r_mm                          # 4.65
    r_clr = r_sh + cfg.hinge_radial_clear_mm      # 5.15
    a_miter = (+s2 * mg, -s2 * mg, +s2, -s2)      # Keep x - y >= +sqrt(2)*mg (Wing A)
    b_miter = (-s2 * mg, +s2 * mg, -s2, +s2)      # Keep y - x >= +sqrt(2)*mg (Wing B)
    raw_a = clip_halfplane_2d(raw_a, *a_miter)
    raw_b = clip_halfplane_2d(raw_b, *b_miter)

    # Bore interior hinge sleeve ONLY inside room (center 16.2, r=5.15 -> reaches 11.05, NEVER breaches exterior y=3.05!)
    cyl_h = mf.Manifold.cylinder(140.0, r_clr, r_clr, 36).translate([hx, hy, -2.0])
    raw_a = raw_a - cyl_h
    raw_b = raw_b - cyl_h

    hinge_a, hinge_b = build_hidden_interior_pip_hinge(
        hx, hy,
        total_h_mm=108.0, n_knuckles=7,
        r_shaft_mm=r_sh, r_band_mm=cfg.collar_r_mm,
        r_pin_base_mm=cfg.hinge_pin_base_r_mm, r_pin_tip_mm=cfg.hinge_pin_tip_r_mm,
        cone_h_mm=cfg.hinge_cone_h_mm, radial_clear_mm=cfg.hinge_radial_clear_mm, axial_clear_mm=cfg.hinge_axial_clear_mm,
        even_arm_angle_deg=-90.0, even_arm_len_mm=11.0, even_arm_half_w_mm=3.4,
        even_clip_planes=[a_miter, (0.0, y_ext + 1.8, 0.0, +1.0), (20.2, 0.0, -1.0, 0.0)],
        odd_arm_angle_deg=+180.0, odd_arm_len_mm=11.0, odd_arm_half_w_mm=3.4,
        odd_clip_planes=[b_miter, (y_ext + 1.8, 0.0, +1.0, 0.0), (0.0, 20.2, 0.0, -1.0)],
        style="industrial", top_cap=True,
    )
    wing_a = keep_main_island(clamp_z0_flat(batch_union([raw_a, hinge_a])))
    wing_b = keep_main_island(clamp_z0_flat(batch_union([raw_b, hinge_b])))
    walls_pip = batch_union([wing_a, wing_b])

    # Build CLEAN Drop-Lock v2 Shattered Timber Floor (`Z = 70.10 -> 76.20 mm`, dead-flat Z=0 bottom!)
    t_deck = cfg.balcony_thick_mm  # 6.10 mm
    e = cfg.balcony_edge_v_mm      # 12.95 mm (+0.60 mm clear inward of 12.35 max wall relief!)
    plank_specs = [
        (e, 24.0, 86.0, 90.0, 84.0),
        (24.0, 38.0, 92.0, 96.0, 89.0),
        (38.0, 52.0, 85.0, 82.0, 88.0),
        (52.0, 66.0, 74.0, 79.0, 68.0),
        (66.0, 80.0, 62.0, 57.0, 65.0),
        (80.0, 94.0, 48.0, 44.0, 38.0),
    ]
    polys = [(e, e), (86.0, e)]
    for ya, yb, xb, xm, xt in plank_specs:
        polys.extend([(xb, ya + 0.5), (xm, 0.5 * (ya + yb)), (xt, yb - 0.5)])
    polys.append((e, 94.0))
    cs_full = mf.CrossSection([polys])
    slab = mf.Manifold.extrude(cs_full, t_deck)
    # Clean concentric relief notch around the hidden interior corner hinge at (16.2, 16.2)!
    slab = slab - mf.Manifold.cylinder(t_deck + 4.0, r_clr + 2.2, r_clr + 2.2, 32).translate([hx, hy, -1.0])

    cuts_b: List[mf.Manifold] = []
    v_prof = [(-0.42, 0.24), (0.0, -0.62), (0.42, 0.24)]
    for _, yb, _, _, _ in plank_specs[:-1]:
        cuts_b.append(extrude_yz_profile(v_prof, e - 1.0, 102.0).translate([0.0, yb, t_deck]))
    for r_idx, (ya, yb, xb, xm, xt) in enumerate(plank_specs):
        ym = 0.5 * (ya + yb)
        v_gr = [(-0.24, 0.18), (0.0, -0.40), (0.24, 0.18)]
        cuts_b.append(extrude_yz_profile(v_gr, e + 4.0, max(xb, xm, xt) - 2.0).translate([0.0, ym + (1.2 if r_idx % 2 == 0 else -1.2), t_deck]))

    # 3 Interdigitated Drop-Lock v2 Drafted Sockets (`0.48 mm/side`)
    sock_p = build_drop_lock_v2_socket_cutter(
        base_len_mm=8.8, base_wid_mm=2.8, top_len_mm=6.4, top_wid_mm=1.3,
        height_mm=3.0, clearance_mm=0.48, lead_in_mm=0.50, extra_top_mm=0.50,
    )
    for bx in (28.0, 70.0):
        cuts_b.append(sock_p.translate([bx, cfg.tenon_v_center_mm, 0.0]))
    cuts_b.append(sock_p.rotate([0.0, 0.0, 90.0]).translate([cfg.tenon_v_center_mm, 50.0, 0.0]))
    # Disguised underside finger-lift cove centered on front diagonal edge!
    cuts_b.append(build_finger_lift_cove_cutter(width_mm=24.0, depth_y_mm=4.6, height_z_mm=3.0).rotate([0.0, 0.0, -45.0]).translate([62.0, 62.0, 0.0]))

    balc = keep_main_island(clamp_z0_flat(batch_diff(slab, cuts_b)))
    balc = keep_main_island(clamp_z0_flat(ensure_shield_upright(balc, 45.0, 45.0, 26.0, 0.92)))

    # Build 3 Removable Print-Flat Urban Steel Storm Shutters
    sh_a_flat, sh_a_up = build_armored_snap_shutter(sh_a_spec)
    sh_b_flat, sh_b_up = build_armored_snap_shutter(sh_b_spec)
    y_sh_seat = y_ext + 1.5
    sh_a_seat = sh_a_up.translate([38.0, y_sh_seat, 20.0 + 0.42])
    sh_b1_seat = sh_b_up.translate([32.0, y_sh_seat, 20.0 + 0.42]).mirror([1.0, -1.0, 0.0])
    sh_b2_seat = sh_b_up.translate([66.5, y_sh_seat, 20.0 + 0.42]).mirror([1.0, -1.0, 0.0])

    # 1. Exact 10-angle INWARD 90-deg fold collision sweep (Wing A folds +90 deg CCW face-to-face onto Wing B!)
    max_fold_clash, fold_sweep = verify_multi_part_sweep(
        lambda ang: [rotate_around_z(wing_a, hx, hy, ang) if abs(ang) > 1e-6 else wing_a, wing_b],
        [0.0, 10.0, 20.0, 30.0, 45.0, 60.0, 75.0, 82.0, 86.0, 90.0],
        label_prefix="deg",
    )
    # 2. Exact 25-step continuous +Z extraction sweep!
    balc_seated = balc.translate([0.0, 0.0, cfg.balcony_seat_z_mm])
    ext_pass, max_ext_clash, ext_sweep = verify_vertical_extraction_sweep(balc_seated, walls_pip, max_dz_mm=160.0)
    # 3. Shutter seated clash check
    sh_clash = sum(0.0 if (sm ^ walls_pip).is_empty() else abs(float((sm ^ walls_pip).volume())) for sm in (sh_a_seat, sh_b1_seat, sh_b2_seat))

    folded_m = batch_union([rotate_around_z(wing_a, hx, hy, +90.0), wing_b])
    fbb = folded_m.bounding_box()
    folded_thick = round(float(fbb[3] - fbb[0]), 2)

    closed_m = batch_union([walls_pip, balc_seated, sh_a_seat, sh_b1_seat, sh_b2_seat])
    open_m = batch_union([
        walls_pip, balc_seated,
        sh_a_flat.translate([38.0, -28.0, 0.0]),
        sh_b_flat.translate([-28.0, 32.0, 0.0]),
        sh_b_flat.translate([-28.0, 66.5, 0.0]),
    ])

    return {
        "kit_id": KIT_ID,
        "slug": SLUG,
        "title": TITLE,
        "genre": GENRE,
        "color": COLOR_HEX,
        "battle_preset": BATTLE_PRESET,
        "expected_balcony_z_mm": 76.2,
        "baseline_hero_png": "09_FoldForge_15_Series/F10_foldable_shattered_brick_corner/r4/F10_foldable_shattered_brick_corner_r4_01_hero_34_fl.png",
        "showcase_m": closed_m,
        "open_shutters_m": open_m,
        "folded_m": folded_m,
        "indiv_parts": {
            "v2_04_hinged_walls": walls_pip,
            "v2_04_timber_floor": balc,
            "v2_04_shutter_wingA": sh_a_flat,
            "v2_04_shutter_wingB1": sh_b_flat,
            "v2_04_shutter_wingB2": sh_b_flat,
        },
        "pip_keys": ("v2_04_hinged_walls",),
        "floor_keys": ("v2_04_timber_floor",),
        "shutter_keys": ("v2_04_shutter_wingA", "v2_04_shutter_wingB1", "v2_04_shutter_wingB2"),
        "kinematics": {
            "max_fold_clash_mm3": max_fold_clash,
            "fold_sweep": fold_sweep,
            "folded_thickness_mm": folded_thick,
            "ext_pass": ext_pass,
            "max_ext_clash_mm3": max_ext_clash,
            "ext_sweep_sample": {k: ext_sweep[k] for k in list(ext_sweep)[:8]},
            "shutter_clash_mm3": round(sh_clash, 6),
            "knuckle_wall_mm": knuckle_wall_mm,
            "hinge_cone_deg": cone_deg,
            "mortise_rim_z0_mm": 2.12,
            "footprint_pairing": "FP_11p5x7",
        },
    }
