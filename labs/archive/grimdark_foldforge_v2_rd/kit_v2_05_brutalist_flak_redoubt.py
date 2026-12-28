#!/usr/bin/env python3
"""
FoldForge v2 Kit `V2_05` — BattleForged Brutalist Flak Redoubt (based on F11)
=============================================================================
Upgrades:
  1. BattleForge v5 ZBrush damage (`cast_ferrocrete`): bold concrete shell craters, chipped
     buttress edges & structural Orb_Cracks (rain hoods, flak slits, bolts & hinges protected!).
  2. 3x Removable Print-Flat Armored Flak Embrasure Blast Shutters (`1x` wide Center `49x7.4 mm`
     + `2x` flanking `26x7.0 mm`, `0.42 mm/side` PLA Tough+ slip-fit flush inside firing slits!).
  3. DROP-LOCK v2 Anti-Deadlock AA Roof Deck (`Z = 76.20 mm`, Ø 55.2 mm flat pad!):
       - Zero upward rub -> deck trimmed cleanly inward `+0.60 mm` clear of ALL upper wall plates!
       - Full-height drafted gravity bosses + `0.48 mm/side` sockets + `40 deg` underside finger-lift cove!
  4. Beefy >= 1.65 mm hinge knuckle walls (`r_outer=5.20`, `r_pin=2.90`, `radial=0.50`, `axial=0.48`).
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
from cosplaydad.cad.parts.terrain_kits.kit_f11_foldable_brutalist_flak_redoubt import (
    FoldForgeF11Config,
    _build_armored_pip_hinge_at,
    _build_dropin_flak_roof_deck,
    _build_local_flak_wall_panel,
    _clip_to_halfplane_2d,
    _rotate_around_z_point,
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

KIT_ID = "V2_05"
SLUG = "v2_05_brutalist_flak_redoubt"
TITLE = "BattleForged Flak Redoubt"
GENRE = "Brutalist"
COLOR_HEX = "#707479"
BATTLE_PRESET = "cast_ferrocrete"


def _make_v2_cfg() -> FoldForgeF11Config:
    cfg = FoldForgeF11Config()
    cfg.apply_weathering = False
    cfg.embed_foundry_mark = False
    # Beefy >= 1.65 mm hinge knuckle walls + PLA Tough+ clearances!
    cfg.hinge_outer_r_mm = 5.25
    cfg.hinge_band_r_mm = 5.60
    cfg.hinge_pin_r_mm = 2.90
    cfg.hinge_radial_clear_mm = 0.50
    cfg.hinge_axial_clear_mm = 0.48
    # Clear inward of ALL interior wall plates/bolts (`v_par_in=+0.80`, plates/bolts up to +1.55)
    cfg.deck_wall_gap_mm = 1.35
    cfg.v_corbel_tip_mm = +9.40
    cfg.tenon_v_center_mm = +6.10
    return cfg


def build_v2_kit(intensity: float = 1.0) -> Dict[str, Any]:
    cfg = _make_v2_cfg()
    knuckle_wall_mm, _, cone_deg = compute_hinge_knuckle_wall_mm(
        cfg.hinge_outer_r_mm, 0.0, cfg.hinge_pin_r_mm, 0.60, 2.85, cfg.hinge_radial_clear_mm,
    )
    c30 = cfg.cos30
    hx_L, hy_L = cfg.hinge_left_xy
    hx_R, hy_R = cfg.hinge_right_xy
    p_ext_L = (-cfg.center_ext_half_w_mm, cfg.v_ext_core_mm)
    p_ext_R = (+cfg.center_ext_half_w_mm, cfg.v_ext_core_mm)
    mg = cfg.miter_half_gap_mm

    raw_center = _build_local_flak_wall_panel(cfg, -cfg.center_ext_half_w_mm, +cfg.center_ext_half_w_mm, role="center")
    raw_left_loc = _build_local_flak_wall_panel(cfg, -cfg.wing_ext_len_mm, 0.0, role="left_wing")
    raw_right_loc = _build_local_flak_wall_panel(cfg, 0.0, cfg.wing_ext_len_mm, role="right_wing")

    # Shave old v1 corbels/tenons (Z=56..73, v > +3.62) so we add clean beefy Drop-Lock v2 corbels!
    raw_center = raw_center - box_xyz(-cfg.center_ext_half_w_mm, cfg.center_ext_half_w_mm, 3.62, 12.0, 56.0, 73.5)
    raw_left_loc = raw_left_loc - box_xyz(-cfg.wing_ext_len_mm, 0.0, 3.62, 12.0, 56.0, 73.5)
    raw_right_loc = raw_right_loc - box_xyz(0.0, cfg.wing_ext_len_mm, 3.62, 12.0, 56.0, 73.5)

    # BattleForge v5 cast_ferrocrete sculpting (flak slits, bolts, hinges & hood visors protected!)
    raw_center, _ = run_battleforge_panel(
        raw_center, preset=BATTLE_PRESET, intensity=intensity,
        craters=[
            ShellCraterSpec(center=(-42.8, -6.2, 22.0), inward_normal=(0.0, 1.0, 0.0), radius_mm=5.2, depth_mm=2.5, n_cracks=2, crack_len_mm=12.0, seed=5501),
            ShellCraterSpec(center=(+42.8, -5.8, 56.0), inward_normal=(0.0, 1.0, 0.0), radius_mm=4.8, depth_mm=2.4, n_cracks=2, crack_len_mm=11.0, seed=5502),
            ShellCraterSpec(center=(-21.6, -6.0, 16.0), inward_normal=(0.0, 1.0, 0.0), radius_mm=4.2, depth_mm=2.1, n_cracks=2, crack_len_mm=10.0, seed=5503),
        ],
        bursts=[AutocannonBurstSpec(start=(+14.0, -4.6, 26.0), end=(+24.0, -4.6, 15.0), inward_normal=(0.0, 1.0, 0.0), count=3, radius_mm=1.9, depth_mm=1.6, seed=5511)],
        explicit_cracks=[CrackSpec(start=(-42.8, -5.9, 28.0), end=(-41.0, -5.9, 48.0), inward_normal=(0.0, 1.0, 0.0), width_mm=2.0, depth_mm=1.8, branches=1, seed=5521)],
        exclude_boxes=(
            (-54.0, -40.0, -10.0, 10.0, 0.0, 92.0),
            (40.0, 54.0, -10.0, 10.0, 0.0, 92.0),
            (-36.0, 36.0, -8.5, 5.0, 36.0, 65.0),  # Protect panoramic flak embrasure & hood!
            (-16.0, 16.0, -8.5, 4.0, 6.0, 30.0),   # Protect lower louver!
        ),
        y_ext_limit=cfg.v_ext_min_mm + 0.02,
        y_int_limit=cfg.v_int_flat_max_mm - 0.02,
        edge_chip_depth_mm=1.85,
        surface_relief_mm=0.15,
        target_tris=125_000,
        seed=5500,
    )
    raw_center = raw_center ^ box_xyz(-cfg.center_ext_half_w_mm - 4.0, cfg.center_ext_half_w_mm + 4.0, cfg.v_ext_min_mm + 0.02, cfg.v_int_flat_max_mm - 0.02, 0.0, 92.0)

    raw_left_loc, _ = run_battleforge_panel(
        raw_left_loc, preset=BATTLE_PRESET, intensity=intensity,
        craters=[ShellCraterSpec(center=(-64.0, -5.8, 30.0), inward_normal=(0.0, 1.0, 0.0), radius_mm=4.6, depth_mm=2.2, n_cracks=2, crack_len_mm=11.0, seed=5531)],
        exclude_boxes=(
            (-16.0, 2.0, -10.0, 10.0, 0.0, 92.0),
            (-57.0, -17.0, -8.5, 5.0, 36.0, 65.0),
        ),
        y_ext_limit=cfg.v_ext_min_mm + 0.02,
        y_int_limit=cfg.v_int_flat_max_mm - 0.02,
        edge_chip_depth_mm=1.85,
        surface_relief_mm=0.15,
        target_tris=105_000,
        seed=5530,
    )
    raw_left_loc = raw_left_loc ^ box_xyz(-cfg.wing_ext_len_mm - 4.5, 4.0, cfg.v_ext_min_mm + 0.02, cfg.v_int_flat_max_mm - 0.02, 0.0, 92.0)

    raw_right_loc, _ = run_battleforge_panel(
        raw_right_loc, preset=BATTLE_PRESET, intensity=intensity,
        craters=[ShellCraterSpec(center=(+64.0, -5.8, 42.0), inward_normal=(0.0, 1.0, 0.0), radius_mm=4.6, depth_mm=2.2, n_cracks=2, crack_len_mm=11.0, seed=5551)],
        exclude_boxes=(
            (-2.0, 16.0, -10.0, 10.0, 0.0, 92.0),
            (17.0, 57.0, -8.5, 5.0, 36.0, 65.0),
        ),
        y_ext_limit=cfg.v_ext_min_mm + 0.02,
        y_int_limit=cfg.v_int_flat_max_mm - 0.02,
        edge_chip_depth_mm=1.85,
        surface_relief_mm=0.15,
        target_tris=105_000,
        seed=5550,
    )
    raw_right_loc = raw_right_loc ^ box_xyz(-4.0, cfg.wing_ext_len_mm + 4.5, cfg.v_ext_min_mm + 0.02, cfg.v_int_flat_max_mm - 0.02, 0.0, 92.0)

    # Add Beefy Drop-Lock v2 Steel Corbels + 17-deg Drafted Gravity Bosses!
    # Keep corbel tip compact (+8.80 mm) so folded Left Wing clears folded Right Wing with 0.000 mm^3 clash!
    v_corb_tip_v5 = +8.80
    v_boss_v5 = +6.10
    def _corb_f11(u0: float, u1: float, boss_u: float) -> mf.Manifold:
        v_in = cfg.v_int_core_mm     # +3.60
        proj = v_corb_tip_v5 - v_in
        drop = proj * 1.24
        yz = [(v_in - 1.5, cfg.ledge_z_mm - drop - 2.6), (v_in, cfg.ledge_z_mm - drop - 2.6), (v_corb_tip_v5, cfg.ledge_z_mm - 2.6), (v_corb_tip_v5, cfg.ledge_z_mm), (v_in - 1.5, cfg.ledge_z_mm)]
        pier = extrude_yz_profile(yz, u0, u1)
        boss = build_drop_lock_v2_boss(base_len_mm=9.0, base_wid_mm=2.6, top_len_mm=6.6, top_wid_mm=1.2, height_mm=3.0, embed_mm=0.80).translate([boss_u, v_boss_v5, cfg.ledge_z_mm])
        return batch_union([pier, boss])

    raw_center = batch_union([raw_center, _corb_f11(-38.0, -20.0, -29.0), _corb_f11(+20.0, +38.0, +29.0)])
    raw_left_loc = batch_union([raw_left_loc, _corb_f11(-63.0, -45.0, -54.0)])
    raw_right_loc = batch_union([raw_right_loc, _corb_f11(+38.0, +60.0, +49.0)])

    # === R3 HIDDEN INTERIOR HINGES (OFFSET-JOG INTERIOR H_L + INTERIOR CORNER H_R!) ===
    # BOTH exterior 120-deg Brutalist corners become 100% SEAMLESS MONOLITHIC FERROCRETE!
    u_cut_L = -22.5    # Cleanly behind Left Wing flak firing slit [-49.5..-24.5]!
    v_hL = +8.60       # Tucked INSIDE room -> folded LW corbel (+8.80) clears RW exterior (+21.1) everywhere!
    seam_g = 0.32
    raw_left_stub_loc = clip_halfplane_2d(raw_left_loc, u_cut_L + seam_g, 0.0, +1.0, 0.0)
    raw_left_mov_loc = clip_halfplane_2d(raw_left_loc, u_cut_L - seam_g, 0.0, -1.0, 0.0)

    def _lw_to_world(m: mf.Manifold) -> mf.Manifold:
        return m.translate([0.0, -cfg.v_ext_core_mm, 0.0]).rotate([0.0, 0.0, -60.0]).translate([p_ext_L[0], p_ext_L[1], 0.0])

    raw_left_stub = _lw_to_world(raw_left_stub_loc)
    raw_left_moving = _lw_to_world(raw_left_mov_loc)
    raw_right = raw_right_loc.translate([0.0, -cfg.v_ext_core_mm, 0.0]).rotate([0.0, 0.0, +60.0]).translate([p_ext_R[0], p_ext_R[1], 0.0])

    hx_R, hy_R = +45.20, +6.40
    a_m60 = math.radians(-60.0)
    hx_L = p_ext_L[0] + u_cut_L * math.cos(a_m60) - (v_hL - cfg.v_ext_core_mm) * math.sin(a_m60)
    hy_L = p_ext_L[1] + u_cut_L * math.sin(a_m60) + (v_hL - cfg.v_ext_core_mm) * math.cos(a_m60)

    raw_center_L = batch_union([raw_center, raw_left_stub])
    c_miter_R = (p_ext_R[0] - c30 * mg, p_ext_R[1] - 0.5 * mg, -c30, -0.5)
    r_miter_R = (p_ext_R[0] + c30 * mg, p_ext_R[1] + 0.5 * mg, +c30, +0.5)
    raw_center_cut = clip_halfplane_2d(raw_center_L, *c_miter_R)
    raw_right_cut = clip_halfplane_2d(raw_right, *r_miter_R)

    r_sh = cfg.hinge_outer_r_mm   # 5.25
    r_clr = r_sh + cfg.hinge_radial_clear_mm  # 5.75
    cyl_L = mf.Manifold.cylinder(cfg.center_clamp_top_z_mm + 12.0, r_clr, r_clr, 36).translate([hx_L, hy_L, -2.0])
    cyl_R = mf.Manifold.cylinder(cfg.center_clamp_top_z_mm + 12.0, r_clr, r_clr, 36).translate([hx_R, hy_R, -2.0])
    raw_center_cut = batch_diff(raw_center_cut, [cyl_L, cyl_R])
    raw_left_moving = raw_left_moving - cyl_L
    raw_right_cut = raw_right_cut - cyl_R

    t_par_l = cfg.v_parapet_in_mm - cfg.v_ext_core_mm
    pl_par_x = p_ext_L[0] + c30 * t_par_l
    pl_par_y = p_ext_L[1] + 0.5 * t_par_l

    # Build H_L in Left Wing local coords then transform identically to world!
    hLc_loc, hLw_loc = build_hidden_interior_pip_hinge(
        u_cut_L, v_hL,
        total_h_mm=78.0, n_knuckles=7,
        r_shaft_mm=r_sh, r_band_mm=cfg.hinge_band_r_mm,
        r_pin_base_mm=cfg.hinge_pin_r_mm, r_pin_tip_mm=0.60,
        cone_h_mm=2.85, radial_clear_mm=cfg.hinge_radial_clear_mm, axial_clear_mm=cfg.hinge_axial_clear_mm,
        even_arm_angle_deg=-60.0, even_arm_len_mm=12.0, even_arm_half_w_mm=3.8,
        even_clip_planes=[(u_cut_L + seam_g, 0.0, +1.0, 0.0), (0.0, cfg.v_ext_core_mm + 1.8, 0.0, +1.0)],
        odd_arm_angle_deg=-120.0, odd_arm_len_mm=12.0, odd_arm_half_w_mm=3.8,
        odd_clip_planes=[(u_cut_L - seam_g, 0.0, -1.0, 0.0), (0.0, cfg.v_ext_core_mm + 1.8, 0.0, +1.0), (-25.0, 0.0, +1.0, 0.0)],
        style="industrial", top_cap=True,
    )
    hLc, hLw = _lw_to_world(hLc_loc), _lw_to_world(hLw_loc)

    hRc, hRw = build_hidden_interior_pip_hinge(
        hx_R, hy_R,
        total_h_mm=78.0, n_knuckles=7,
        r_shaft_mm=r_sh, r_band_mm=cfg.hinge_band_r_mm,
        r_pin_base_mm=cfg.hinge_pin_r_mm, r_pin_tip_mm=0.60,
        cone_h_mm=2.85, radial_clear_mm=cfg.hinge_radial_clear_mm, axial_clear_mm=cfg.hinge_axial_clear_mm,
        even_arm_angle_deg=-105.0, even_arm_len_mm=12.0, even_arm_half_w_mm=3.8,
        even_clip_planes=[c_miter_R, (0.0, cfg.v_ext_core_mm + 1.8, 0.0, +1.0), (0.0, hy_R - 0.35, 0.0, -1.0)],
        odd_arm_angle_deg=-5.0, odd_arm_len_mm=12.0, odd_arm_half_w_mm=3.8,
        odd_clip_planes=[r_miter_R, (p_ext_R[0] - 1.6, p_ext_R[1], -c30, +0.5)],
        style="industrial", top_cap=True,
    )

    center_wall = keep_main_island(clamp_z0_flat(batch_union([raw_center_cut, hLc, hRc])))
    left_wing = keep_main_island(clamp_z0_flat(batch_union([raw_left_moving, hLw])))
    right_wing = keep_main_island(clamp_z0_flat(batch_union([raw_right_cut, hRw])))
    walls_pip = batch_union([left_wing, center_wall, right_wing])

    # Build CLEAN Drop-Lock v2 Flak AA Command Deck (`Z = 68.70 -> 76.20 mm`, Ø 55.2 mm pad!)
    t_deck = cfg.deck_thick_mm
    deck_v1 = _build_dropin_flak_roof_deck(cfg)
    # Plug old v1 mortises cleanly solid from Z = 0 .. 6.2 mm + re-cut Drop-Lock v2 sockets + finger cove!
    # Re-clip deck slightly inward by +0.15 from deck_wall_gap=1.35 to guarantee 0.000 mm^3 on +Z sweep!
    # Plug old v1 mortises cleanly strictly inside deck_v1's own XY hull + trim strictly inside v_parapet + 1.35 mm!
    plug_c = box_xyz(-42.0, +42.0, +2.8, +9.4, 0.0, 6.2)
    plug_l = box_xyz(-62.0, -35.0, +2.8, +9.4, 0.0, 6.2).translate([0.0, -cfg.v_ext_core_mm, 0.0]).rotate([0.0, 0.0, -60.0]).translate([p_ext_L[0], p_ext_L[1], 0.0])
    plug_r = box_xyz(+35.0, +62.0, +2.8, +9.4, 0.0, 6.2).translate([0.0, -cfg.v_ext_core_mm, 0.0]).rotate([0.0, 0.0, +60.0]).translate([p_ext_R[0], p_ext_R[1], 0.0])
    plug_all = batch_union([plug_c, plug_l, plug_r])
    # Clip plugs to the deck_v1 base slice so zero plug ever pokes outside the deck perimeter!
    v1_footprint = mf.Manifold.extrude(deck_v1.slice(0.5), 6.2)
    deck_f = batch_union([deck_v1, plug_all ^ v1_footprint])
    # Trim strictly inside v_parapet + 1.35 mm!
    deck_f = _clip_to_halfplane_2d(deck_f, 0.0, cfg.v_parapet_in_mm + 1.35, 0.0, +1.0)
    deck_f = _clip_to_halfplane_2d(deck_f, pl_par_x + c30 * 1.35, pl_par_y + 0.5 * 1.35, +c30, +0.5)
    pr_par_x = p_ext_R[0] - c30 * t_par_l
    pr_par_y = p_ext_R[1] + 0.5 * t_par_l
    deck_f = _clip_to_halfplane_2d(deck_f, pr_par_x - c30 * 1.35, pr_par_y + 0.5 * 1.35, -c30, +0.5)

    sock_p = build_drop_lock_v2_socket_cutter(
        base_len_mm=9.2, base_wid_mm=2.8, top_len_mm=6.8, top_wid_mm=1.3,
        height_mm=3.0, clearance_mm=0.48, lead_in_mm=0.45, extra_top_mm=0.55,
    )
    cuts_d = [
        sock_p.translate([-29.0, v_boss_v5, 0.0]),
        sock_p.translate([+29.0, v_boss_v5, 0.0]),
        sock_p.translate([-54.0, v_boss_v5 - cfg.v_ext_core_mm, 0.0]).rotate([0.0, 0.0, -60.0]).translate([p_ext_L[0], p_ext_L[1], 0.0]),
        sock_p.translate([+49.0, v_boss_v5 - cfg.v_ext_core_mm, 0.0]).rotate([0.0, 0.0, +60.0]).translate([p_ext_R[0], p_ext_R[1], 0.0]),
        mf.Manifold.cylinder(t_deck + 18.0, r_clr + 2.4, r_clr + 2.4, 32).translate([hx_L, hy_L, -1.0]),
        _lw_to_world(box_xyz(u_cut_L - 10.0, u_cut_L + 10.0, 0.0, v_hL + 1.5, -1.0, t_deck + 18.0)),
        mf.Manifold.cylinder(t_deck + 18.0, r_clr + 2.4, r_clr + 2.4, 32).translate([hx_R, hy_R, -1.0]),
        # Disguised underside finger-lift cove centered at rear deck rim (`y = +67.5`)!
        build_finger_lift_cove_cutter(width_mm=24.0, depth_y_mm=4.6, height_z_mm=3.5).translate([0.0, cfg.deck_rear_y_mm, 0.0]),
    ]
    deck = keep_main_island(clamp_z0_flat(batch_diff(deck_f, cuts_d)))
    deck = keep_main_island(clamp_z0_flat(ensure_shield_upright(deck, 0.0, cfg.gun_ring_center_y_mm, 28.0, 0.96)))

    # 3x Removable Print-Flat Armored Flak Embrasure Blast Shutters!
    sh_c_spec = SnapShutterSpec(
        name="v2_05_shutter_center", style="flak_slit",
        plug_width_mm=48.0, plug_height_mm=6.2, plug_depth_mm=4.2,
        flange_pad_mm=0.0, clearance_mm=0.46, n_slats=1,
    )
    sh_s_spec = SnapShutterSpec(
        name="v2_05_shutter_flank", style="flak_slit",
        plug_width_mm=25.0, plug_height_mm=5.8, plug_depth_mm=4.2,
        flange_pad_mm=0.0, clearance_mm=0.46, n_slats=1,
    )
    sh_c_flat, sh_c_up = build_armored_snap_shutter(sh_c_spec)
    sh_s_flat, sh_s_up = build_armored_snap_shutter(sh_s_spec)
    sh_c_seat = sh_c_up.translate([0.0, -2.5, 44.6 + 0.46])
    sh_l_seat = sh_s_up.translate([-37.0, -2.5, 44.8 + 0.46]).translate([0.0, -cfg.v_ext_core_mm, 0.0]).rotate([0.0, 0.0, -60.0]).translate([p_ext_L[0], p_ext_L[1], 0.0])
    sh_r_seat = sh_s_up.translate([+37.0, -2.5, 44.8 + 0.46]).translate([0.0, -cfg.v_ext_core_mm, 0.0]).rotate([0.0, 0.0, +60.0]).translate([p_ext_R[0], p_ext_R[1], 0.0])

    # 1. Exact 10-step Sequential Inward 3-Layer Stack Fold Sweep (Right +120 deg, then Left -120 deg OVER Right!)
    def _fold_pose(step_idx: float) -> List[mf.Manifold]:
        t_r = min(1.0, max(0.0, step_idx / 45.0))
        t_l = min(1.0, max(0.0, (step_idx - 45.0) / 45.0))
        return [
            rotate_around_z(left_wing, hx_L, hy_L, -120.0 * t_l),
            center_wall,
            rotate_around_z(right_wing, hx_R, hy_R, +120.0 * t_r),
        ]

    max_fold_clash, fold_sweep = verify_multi_part_sweep(
        _fold_pose,
        [0.0, 10.0, 20.0, 30.0, 45.0, 55.0, 65.0, 75.0, 82.0, 90.0],
        label_prefix="step",
    )
    # 2. Exact 25-step continuous +Z extraction sweep!
    deck_seated = deck.translate([0.0, 0.0, cfg.deck_seat_z_mm])
    ext_pass, max_ext_clash, ext_sweep = verify_vertical_extraction_sweep(deck_seated, walls_pip, max_dz_mm=160.0)
    # 3. Shutter seated clash check
    sh_clash = sum(0.0 if (sm ^ walls_pip).is_empty() else abs(float((sm ^ walls_pip).volume())) for sm in (sh_c_seat, sh_l_seat, sh_r_seat))

    folded_m = batch_union([
        rotate_around_z(left_wing, hx_L, hy_L, -120.0),
        center_wall,
        rotate_around_z(right_wing, hx_R, hy_R, +120.0),
    ])
    fbb = folded_m.bounding_box()
    folded_thick = round(float(fbb[4] - fbb[1]), 2)

    closed_m = batch_union([walls_pip, deck_seated, sh_c_seat, sh_l_seat, sh_r_seat])
    open_m = batch_union([
        walls_pip, deck_seated,
        sh_c_flat.translate([0.0, -28.0, 0.0]),
        sh_s_flat.translate([-42.0, -28.0, 0.0]),
        sh_s_flat.translate([+42.0, -28.0, 0.0]),
    ])

    return {
        "kit_id": KIT_ID,
        "slug": SLUG,
        "title": TITLE,
        "genre": GENRE,
        "color": COLOR_HEX,
        "battle_preset": BATTLE_PRESET,
        "expected_balcony_z_mm": 76.2,
        "baseline_hero_png": "09_FoldForge_15_Series/F11_foldable_brutalist_flak_redoubt/r3/F11_foldable_brutalist_flak_redoubt_r3_01_hero_34_fl.png",
        "showcase_m": closed_m,
        "open_shutters_m": open_m,
        "folded_m": folded_m,
        "indiv_parts": {
            "v2_05_hinged_walls": walls_pip,
            "v2_05_roof_deck": deck,
            "v2_05_shutter_center": sh_c_flat,
            "v2_05_shutter_flankL": sh_s_flat,
            "v2_05_shutter_flankR": sh_s_flat,
        },
        "pip_keys": ("v2_05_hinged_walls",),
        "floor_keys": ("v2_05_roof_deck",),
        "shutter_keys": ("v2_05_shutter_center", "v2_05_shutter_flankL", "v2_05_shutter_flankR"),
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
            "mortise_rim_z0_mm": 2.60,
            "footprint_pairing": "FP_12x6",
        },
    }
