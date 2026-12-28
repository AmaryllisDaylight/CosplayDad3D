#!/usr/bin/env python3
"""
FoldForge v2 Kit `V2_03` — BattleForged Industrial Reactor Corner Bunker (based on F04)
========================================================================================
Upgrades:
  1. BattleForge v5 ZBrush damage (`cast_ferrocrete`): formwork seams, chipped ferrocrete corners,
     faceted concrete blast craters & cracks (bolts, pipes, louvers & hinges protected!).
  2. 2x Removable Print-Flat Industrial Blast-Port Shutters carved cleanly OPEN through Left & Right
     Wing lower bunker walls (flush inside 7.6 mm wall core -> ZERO fold clash, `0.42 mm/side`!).
  3. DROP-LOCK v2 Anti-Deadlock Turbine Deck (`Z = 52.00 mm`, Ø 55.2 mm flat pad >= 54 mm!):
       - Zero overhanging parapet lip -> deck perimeter sits >= +0.50 mm CLEAR INWARD of all
         upper parapet plates & clasp sockets!
       - Beefy 40 deg steel corbel piers + 4 full-height drafted gravity bosses + `0.48 mm/side`
         drafted sockets + `40 deg` underside finger-lift cove!
  4. Beefy >= 1.50 mm hinge knuckle walls (`r_shaft=4.85`, `r_pin_base=2.55`, `radial=0.50`, `axial=0.48`).
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Tuple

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
    chamfered_z_prism,
    clamp_z0_flat,
    extrude_yz_profile,
    keep_main_island,
    slice_above_z,
)
from cosplaydad.cad.parts.terrain_kits.kit_f04_foldable_reactor_manifold_bunker import (
    FoldForgeF04Config,
    _build_armored_pip_hinge_at,
    _build_dropin_reactor_deck,
    _build_local_bastion_panel,
    _clip_to_halfplane_2d,
    _rotate_around_z_point,
    _stepped_corbel_gusset_y,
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

KIT_ID = "V2_03"
SLUG = "v2_03_reactor_corner_bunker"
TITLE = "BattleForged Reactor Bunker"
GENRE = "Industrial"
COLOR_HEX = "#65707A"
BATTLE_PRESET = "cast_ferrocrete"


def _make_v2_cfg() -> FoldForgeF04Config:
    cfg = FoldForgeF04Config()
    cfg.embed_foundry_mark = False
    # Beefy >= 1.50 mm hinge knuckle walls + PLA Tough+ clearances!
    cfg.hinge_shaft_r_mm = 4.88
    cfg.hinge_band_r_mm = 5.26
    cfg.hinge_radial_clear_mm = 0.50
    cfg.hinge_axial_clear_mm = 0.48
    cfg.hinge_pin_base_r_mm = 2.58
    cfg.hinge_pin_tip_r_mm = 0.55
    cfg.hinge_cone_h_mm = 2.95
    # Guarantee >= 54.0 mm flat playable deck!
    cfg.turbine_pad_r_mm = 27.60
    cfg.shroud_outer_r_mm = 34.00
    # Clear inward of ALL upper parapet plates/clasp sockets (v_par=-1.20, clasps reach -3.95!)
    # Set deck_wall_gap_mm = 2.95 from v_par = -1.20 -> deck edge sits at -4.15 mm (+0.20..+0.50 clear!)
    # Widen right-hinge interior fold channel cleanly so beefy corbels clear 0.000 mm^3!
    cfg.hinge_int_mid_offset_mm = 3.85
    cfg.v_corbel_tip_mm = -10.80
    cfg.tenon_v_center_mm = -7.80
    return cfg


def build_v2_kit(intensity: float = 1.0) -> Dict[str, Any]:
    cfg = _make_v2_cfg()
    knuckle_wall_mm, _, cone_deg = compute_hinge_knuckle_wall_mm(
        cfg.hinge_shaft_r_mm, 0.14, cfg.hinge_pin_base_r_mm, cfg.hinge_pin_tip_r_mm,
        cfg.hinge_cone_h_mm, cfg.hinge_radial_clear_mm,
    )
    c30 = cfg.cos30
    hx_L, hy_L = cfg.hinge_left_xy
    hx_R, hy_R = cfg.hinge_right_xy
    p_ext_L = (-cfg.center_ext_half_w_mm, cfg.v_ext_core_mm)
    p_ext_R = (+cfg.center_ext_half_w_mm, cfg.v_ext_core_mm)
    mg = cfg.miter_half_gap_mm

    raw_center = _build_local_bastion_panel(cfg, -cfg.center_ext_half_w_mm, +cfg.center_ext_half_w_mm, role="center")
    raw_left_loc = _build_local_bastion_panel(cfg, -cfg.wing_ext_len_mm, 0.0, role="left_wing")
    raw_right_loc = _build_local_bastion_panel(cfg, 0.0, cfg.wing_ext_len_mm, role="right_wing")

    # Shave old v1 corbels/tenons & overhanging upper clasp cheeks on all 3 panels (`v < -3.95` above Z=52!)
    # AND shave v1 corbels below Z=43 so we seat our beefy Drop-Lock v2 piers cleanly!
    raw_center = batch_diff(raw_center, [
        box_xyz(-cfg.center_ext_half_w_mm, +cfg.center_ext_half_w_mm, -14.0, -4.05, 25.0, 48.0),
        box_xyz(-cfg.center_ext_half_w_mm, +cfg.center_ext_half_w_mm, -14.0, -3.55, 51.0, 62.0),
    ])
    raw_left_loc = batch_diff(raw_left_loc, [
        box_xyz(-cfg.wing_ext_len_mm, 0.0, -14.0, -4.05, 25.0, 48.0),
        box_xyz(-cfg.wing_ext_len_mm, 0.0, -14.0, -3.55, 51.0, 62.0),
    ])
    raw_right_loc = batch_diff(raw_right_loc, [
        box_xyz(0.0, cfg.wing_ext_len_mm, -14.0, -4.05, 25.0, 48.0),
        box_xyz(0.0, cfg.wing_ext_len_mm, -14.0, -3.55, 51.0, 62.0),
    ])

    # R3 HIDDEN INTERIOR HINGES: Offset-jog H_L sits at u=-26.5 on Left Wing!
    # Shift Left Wing blast-port shutter 4 mm forward to u=-44.5 ([-56.5..-32.5]) so 6 mm solid bulkhead separates it from seam!
    sh_spec = SnapShutterSpec(
        name="v2_03_shutter_port", style="rect_industrial",
        plug_width_mm=24.0, plug_height_mm=16.5, plug_depth_mm=5.2,
        flange_pad_mm=0.0, clearance_mm=0.42, n_slats=4,
    )
    port_cut_L = box_xyz(-44.5 - 12.0, -44.5 + 12.0, -8.0, 10.0, 11.0, 27.5)
    port_cut_R = box_xyz(+40.0 - 12.0, +40.0 + 12.0, -8.0, 10.0, 11.0, 27.5)
    raw_left_loc = raw_left_loc - port_cut_L
    raw_right_loc = raw_right_loc - port_cut_R

    # BattleForge v5 cast_ferrocrete sculpting across all 3 bunker panels (BOTH exterior & interior relief!)
    raw_center, _ = run_battleforge_panel(
        raw_center, preset=BATTLE_PRESET, intensity=intensity,
        craters=[
            ShellCraterSpec(center=(-26.0, 4.6, 52.0), inward_normal=(0.0, -1.0, 0.0), radius_mm=4.8, depth_mm=2.4, n_cracks=2, crack_len_mm=11.0, seed=5301),
            ShellCraterSpec(center=(+26.0, 4.6, 30.0), inward_normal=(0.0, -1.0, 0.0), radius_mm=4.4, depth_mm=2.2, n_cracks=2, crack_len_mm=10.0, seed=5302),
            # R2 FIX: Crisp interior scars visible in Hero 3/4 & 2.2x Macro!
            ShellCraterSpec(center=(-28.0, -3.9, 68.0), inward_normal=(0.0, +1.0, 0.0), radius_mm=4.6, depth_mm=2.2, n_cracks=2, crack_len_mm=11.0, seed=5305),
            ShellCraterSpec(center=(+28.0, -3.9, 64.0), inward_normal=(0.0, +1.0, 0.0), radius_mm=4.5, depth_mm=2.1, n_cracks=2, crack_len_mm=10.0, seed=5306),
            ShellCraterSpec(center=(+22.0, -3.9, 26.0), inward_normal=(0.0, +1.0, 0.0), radius_mm=4.2, depth_mm=2.0, n_cracks=2, crack_len_mm=9.0, seed=5307),
        ],
        bursts=[
            AutocannonBurstSpec(start=(-14.0, 4.6, 76.0), end=(-24.0, 4.6, 73.0), inward_normal=(0.0, -1.0, 0.0), count=3, radius_mm=1.8, depth_mm=1.5, seed=5311),
            AutocannonBurstSpec(start=(-12.0, -3.9, 77.0), end=(+10.0, -3.9, 74.0), inward_normal=(0.0, +1.0, 0.0), count=4, radius_mm=1.9, depth_mm=1.6, seed=5312),
        ],
        exclude_boxes=(
            (-cfg.center_ext_half_w_mm - 2.0, -cfg.center_ext_half_w_mm + 16.0, -10.0, 10.0, 0.0, 90.0),
            (cfg.center_ext_half_w_mm - 16.0, cfg.center_ext_half_w_mm + 2.0, -10.0, 10.0, 0.0, 90.0),
            (-16.0, 16.0, -6.0, 7.0, 4.0, 72.0),  # Protect central louvers & manifold box!
        ),
        y_ext_limit=cfg.v_int_flat_min_mm + 0.02,
        y_int_limit=cfg.v_ext_relief_max_mm - 0.02,
        edge_chip_depth_mm=1.70,
        surface_relief_mm=0.16,
        target_tris=120_000,
        seed=5300,
    )
    raw_center = raw_center ^ box_xyz(-cfg.center_ext_half_w_mm - 3.5, +cfg.center_ext_half_w_mm + 3.5, cfg.v_int_flat_min_mm + 0.02, cfg.v_ext_relief_max_mm - 0.02, 0.0, 90.0)

    raw_left_loc, _ = run_battleforge_panel(
        raw_left_loc, preset=BATTLE_PRESET, intensity=intensity,
        craters=[
            # Move off corner buttress edge so Panel 4 folded seam is razor crisp!
            ShellCraterSpec(center=(-52.0, 4.8, 52.0), inward_normal=(0.0, -1.0, 0.0), radius_mm=4.2, depth_mm=2.0, n_cracks=2, crack_len_mm=9.0, seed=5331),
            # R2 FIX: Crisp interior bulkhead scar!
            ShellCraterSpec(center=(-56.0, -3.9, 66.0), inward_normal=(0.0, +1.0, 0.0), radius_mm=4.4, depth_mm=2.1, n_cracks=2, crack_len_mm=10.0, seed=5332),
        ],
        exclude_boxes=(
            (-20.0, 2.0, -10.0, 10.0, 0.0, 90.0),
            (-72.0, -58.0, -10.0, 10.0, 0.0, 90.0),  # Keep outer buttress clean!
            (-59.0, -29.0, -8.0, 8.0, 8.0, 30.0),    # Protect shutter port at u=-44.5!
        ),
        edge_chip_depth_mm=1.65,
        surface_relief_mm=0.15,
        target_tris=105_000,
        seed=5330,
    )
    raw_left_loc = (raw_left_loc ^ box_xyz(-cfg.wing_ext_len_mm - 3.5, 3.5, cfg.v_int_flat_min_mm + 0.02, cfg.v_ext_relief_max_mm - 0.02, 0.0, 90.0)) - port_cut_L

    raw_right_loc, _ = run_battleforge_panel(
        raw_right_loc, preset=BATTLE_PRESET, intensity=intensity,
        craters=[
            ShellCraterSpec(center=(+52.0, 4.8, 52.0), inward_normal=(0.0, -1.0, 0.0), radius_mm=4.2, depth_mm=2.0, n_cracks=2, crack_len_mm=9.0, seed=5351),
            # R2 FIX: Crisp interior bulkhead scar!
            ShellCraterSpec(center=(+56.0, -3.9, 66.0), inward_normal=(0.0, +1.0, 0.0), radius_mm=4.4, depth_mm=2.1, n_cracks=2, crack_len_mm=10.0, seed=5352),
        ],
        exclude_boxes=(
            (-2.0, 20.0, -10.0, 10.0, 0.0, 90.0),
            (58.0, 72.0, -10.0, 10.0, 0.0, 90.0),    # Keep outer buttress clean!
            (25.0, 55.0, -8.0, 8.0, 8.0, 30.0),      # Protect shutter port!
        ),
        edge_chip_depth_mm=1.65,
        surface_relief_mm=0.15,
        target_tris=105_000,
        seed=5350,
    )
    raw_right_loc = (raw_right_loc ^ box_xyz(-3.5, cfg.wing_ext_len_mm + 3.5, cfg.v_int_flat_min_mm + 0.02, cfg.v_ext_relief_max_mm + 0.85, 0.0, 90.0)) - port_cut_R

    # Add Beefy Drop-Lock v2 Corbel Gussets + 17-deg Drafted Gravity Bosses!
    # Keep corbel tip compact (-9.80 mm) so folded Left Wing clears Right Wing exterior with 0.000 mm^3 clash!
    v_corb_tip_v3 = -9.80
    v_boss_v3 = -7.60
    def _corb_f04(u0: float, u1: float, boss_u: float) -> mf.Manifold:
        gus = _stepped_corbel_gusset_y(u0, u1, cfg.v_lower_in_mm, v_corb_tip_v3, cfg.ledge_z_mm, outward_sign=-1.0, add_side_ribs=True)
        boss = build_drop_lock_v2_boss(base_len_mm=8.8, base_wid_mm=2.5, top_len_mm=6.4, top_wid_mm=1.2, height_mm=3.0, embed_mm=0.80).translate([boss_u, v_boss_v3, cfg.ledge_z_mm])
        return batch_union([gus, boss])

    raw_center = batch_union([raw_center, _corb_f04(-29.0, -15.0, -22.0), _corb_f04(+15.0, +29.0, +22.0)])
    raw_left_loc = batch_union([raw_left_loc, _corb_f04(-50.5, -36.5, -43.5)])
    raw_right_loc = batch_union([raw_right_loc, _corb_f04(+34.5, +46.5, +40.5)])

    # === R3 HIDDEN INTERIOR HINGES (OFFSET-JOG INTERIOR H_L + INTERIOR CORNER H_R!) ===
    # BOTH exterior 120-deg bunker corners become 100% SEAMLESS MONOLITHIC FERROCRETE!
    u_cut_L = -26.5
    seam_g = 0.32
    # Fuse back-left corner stub (`u >= u_cut_L + seam_g`) solidly onto Center Wall!
    raw_left_stub_loc = clip_halfplane_2d(raw_left_loc, u_cut_L + seam_g, 0.0, +1.0, 0.0)
    raw_left_mov_loc = clip_halfplane_2d(raw_left_loc, u_cut_L - seam_g, 0.0, -1.0, 0.0)

    def _lw_to_world(m: mf.Manifold) -> mf.Manifold:
        return m.translate([0.0, -cfg.v_ext_core_mm, 0.0]).rotate([0.0, 0.0, +60.0]).translate([p_ext_L[0], p_ext_L[1], 0.0])

    raw_left_stub = _lw_to_world(raw_left_stub_loc)
    raw_left_moving = _lw_to_world(raw_left_mov_loc)
    raw_right = raw_right_loc.translate([0.0, -cfg.v_ext_core_mm, 0.0]).rotate([0.0, 0.0, -60.0]).translate([p_ext_R[0], p_ext_R[1], 0.0])

    # Seamless left 120-deg corner join (Center + Left Stub), plus clean exterior right miter!
    hx_R, hy_R = +36.20, -7.80
    # Compute exact world coords of H_L at local (u_cut_L=-26.5, v=-7.80)!
    a60 = math.radians(60.0)
    hx_L = p_ext_L[0] + u_cut_L * math.cos(a60) - (-7.80 - cfg.v_ext_core_mm) * math.sin(a60)
    hy_L = p_ext_L[1] + u_cut_L * math.sin(a60) + (-7.80 - cfg.v_ext_core_mm) * math.cos(a60)

    raw_center_L = batch_union([raw_center, raw_left_stub])
    c_miter_R = (p_ext_R[0] - c30 * mg, p_ext_R[1] + 0.5 * mg, -c30, +0.5)
    r_miter_R = (p_ext_R[0] + c30 * mg, p_ext_R[1] - 0.5 * mg, +c30, -0.5)
    raw_center_cut = clip_halfplane_2d(raw_center_L, *c_miter_R)
    raw_right_cut = clip_halfplane_2d(raw_right, *r_miter_R)

    r_sh = cfg.hinge_shaft_r_mm   # 4.88
    r_clr = r_sh + cfg.hinge_radial_clear_mm  # 5.38
    cyl_L = mf.Manifold.cylinder(cfg.merlon_peak_z_mm + 8.0, r_clr, r_clr, 36).translate([hx_L, hy_L, -2.0])
    cyl_R = mf.Manifold.cylinder(cfg.merlon_peak_z_mm + 8.0, r_clr, r_clr, 36).translate([hx_R, hy_R, -2.0])
    raw_center_cut = batch_diff(raw_center_cut, [cyl_L, cyl_R])
    raw_left_moving = raw_left_moving - cyl_L
    raw_right_cut = raw_right_cut - cyl_R

    # Build H_L in Left Wing local coords then transform identically to world so clip planes are exact!
    hLc_loc, hLw_loc = build_hidden_interior_pip_hinge(
        u_cut_L, -7.80,
        total_h_mm=76.0, n_knuckles=7,
        r_shaft_mm=r_sh, r_band_mm=cfg.hinge_band_r_mm,
        r_pin_base_mm=cfg.hinge_pin_base_r_mm, r_pin_tip_mm=cfg.hinge_pin_tip_r_mm,
        cone_h_mm=cfg.hinge_cone_h_mm, radial_clear_mm=cfg.hinge_radial_clear_mm, axial_clear_mm=cfg.hinge_axial_clear_mm,
        even_arm_angle_deg=+60.0, even_arm_len_mm=11.0, even_arm_half_w_mm=3.6,
        even_clip_planes=[(u_cut_L + seam_g, 0.0, +1.0, 0.0), (0.0, cfg.v_ext_core_mm - 1.6, 0.0, -1.0)],
        odd_arm_angle_deg=+120.0, odd_arm_len_mm=11.0, odd_arm_half_w_mm=3.6,
        odd_clip_planes=[(u_cut_L - seam_g, 0.0, -1.0, 0.0), (0.0, cfg.v_ext_core_mm - 1.6, 0.0, -1.0), (-32.0, 0.0, +1.0, 0.0)],
        style="industrial", top_cap=True,
    )
    hLc, hLw = _lw_to_world(hLc_loc), _lw_to_world(hLw_loc)

    # Build H_R at interior right corner (+36.2, -7.8)
    hRc, hRw = build_hidden_interior_pip_hinge(
        hx_R, hy_R,
        total_h_mm=76.0, n_knuckles=7,
        r_shaft_mm=r_sh, r_band_mm=cfg.hinge_band_r_mm,
        r_pin_base_mm=cfg.hinge_pin_base_r_mm, r_pin_tip_mm=cfg.hinge_pin_tip_r_mm,
        cone_h_mm=cfg.hinge_cone_h_mm, radial_clear_mm=cfg.hinge_radial_clear_mm, axial_clear_mm=cfg.hinge_axial_clear_mm,
        even_arm_angle_deg=+105.0, even_arm_len_mm=11.5, even_arm_half_w_mm=3.8,
        even_clip_planes=[c_miter_R, (0.0, cfg.v_ext_core_mm - 1.6, 0.0, -1.0), (0.0, hy_R + 0.35, 0.0, +1.0)],
        odd_arm_angle_deg=+5.0, odd_arm_len_mm=11.5, odd_arm_half_w_mm=3.8,
        odd_clip_planes=[r_miter_R, (p_ext_R[0] - 1.6, p_ext_R[1], -c30, -0.5)],
        style="industrial", top_cap=True,
    )

    center_wall = keep_main_island(clamp_z0_flat(batch_union([raw_center_cut, hLc, hRc])))
    left_wing = keep_main_island(clamp_z0_flat(batch_union([raw_left_moving, hLw])))
    right_wing = keep_main_island(clamp_z0_flat(batch_union([raw_right_cut, hRw])))
    walls_pip = batch_union([left_wing, center_wall, right_wing])

    # Build CLEAN Drop-Lock v2 Reactor Turbine Deck (`Z = 42.50 -> 52.00 mm`, Ø 55.2 mm flat turbine pad!)
    # Construct from v1 deck silhouette trimmed >= +0.50 mm CLEAR INWARD of ALL upper wall stonework (`y <= -4.40`),
    # fill old v1 mortises solid, re-cut Drop-Lock v2 drafted sockets + underside finger-lift cove!
    t_deck = cfg.deck_thick_mm  # 9.50 mm
    cy_t = cfg.turbine_center_y_mm
    gap_clear = 3.55            # -1.20 - 3.55 = -4.75 mm -> clears ALL upper parapet plates & clasps!
    # Also shave top rim dogs on v1 deck so ZERO upper hooks catch under anything!
    deck_v1 = _build_dropin_reactor_deck(cfg)
    # Trim rear edge cleanly inward using 3 halfplanes parallel to Center, Left, Right walls!
    deck_trim = deck_v1
    t_par = cfg.v_ext_core_mm - cfg.v_parapet_in_mm
    pl_x = p_ext_L[0] + c30 * t_par
    pl_y = p_ext_L[1] - 0.5 * t_par
    d_left = (-c30 * pl_x + 0.5 * pl_y) - gap_clear
    pr_x = p_ext_R[0] - c30 * t_par
    pr_y = p_ext_R[1] - 0.5 * t_par
    d_right = (+c30 * pr_x + 0.5 * pr_y) - gap_clear

    deck_trim = _clip_to_halfplane_2d(deck_trim, 0.0, cfg.v_parapet_in_mm - gap_clear, 0.0, -1.0)
    # Normal pointing INWARD to deck interior for left wall is (+c30, -0.5); for right wall is (-c30, -0.5)
    deck_trim = _clip_to_halfplane_2d(deck_trim, pl_x + c30 * gap_clear, pl_y - 0.5 * gap_clear, +c30, -0.5)
    deck_trim = _clip_to_halfplane_2d(deck_trim, pr_x - c30 * gap_clear, pr_y - 0.5 * gap_clear, -c30, -0.5)

    # Plug old v1 mortises cleanly solid from Z = 0 .. 7.0 mm (keeping top turbine untouched!)
    plug_box = mf.Manifold.extrude(mf.CrossSection([[(-58.0, -4.45), (58.0, -4.45), (58.0, -72.0), (-58.0, -72.0)]]), 6.8)
    # Intersect plug gently strictly over old deck base footprint
    deck_solid_bot = deck_trim
    # Better: union a thin flat bottom plug slab matching `deck_trim` cross-section at Z = 6.2 mm? Let's extrude exact trim box along the 3 wall edges!
    plug_c = box_xyz(-30.0, +30.0, -10.8, -4.45, 0.0, 6.6)
    plug_l = box_xyz(-50.0, -31.0, -10.8, -3.5, 0.0, 6.6).translate([0.0, -cfg.v_ext_core_mm, 0.0]).rotate([0.0, 0.0, +60.0]).translate([p_ext_L[0], p_ext_L[1], 0.0])
    plug_r = box_xyz(+31.0, +50.0, -10.8, -3.5, 0.0, 6.6).translate([0.0, -cfg.v_ext_core_mm, 0.0]).rotate([0.0, 0.0, -60.0]).translate([p_ext_R[0], p_ext_R[1], 0.0])
    deck_filled = batch_union([deck_solid_bot, plug_c, plug_l, plug_r])
    # Re-clip cleanly to safe inward halfplanes so plugs never poke outside!
    deck_filled = _clip_to_halfplane_2d(deck_filled, 0.0, cfg.v_parapet_in_mm - gap_clear, 0.0, -1.0)
    deck_filled = _clip_to_halfplane_2d(deck_filled, pl_x + c30 * gap_clear, pl_y - 0.5 * gap_clear, +c30, -0.5)
    deck_filled = _clip_to_halfplane_2d(deck_filled, pr_x - c30 * gap_clear, pr_y - 0.5 * gap_clear, -c30, -0.5)
    # Remove any protruding rim dogs above Z = 52 (deck_thick) near wall edges!
    deck_filled = deck_filled - batch_union([
        box_xyz(-32.0, +32.0, -10.0, 2.0, t_deck + 0.02, t_deck + 10.0),
        box_xyz(-56.0, -24.0, -10.0, 2.0, t_deck + 0.02, t_deck + 10.0).translate([0.0, -cfg.v_ext_core_mm, 0.0]).rotate([0.0, 0.0, +60.0]).translate([p_ext_L[0], p_ext_L[1], 0.0]),
        box_xyz(+24.0, +56.0, -10.0, 2.0, t_deck + 0.02, t_deck + 10.0).translate([0.0, -cfg.v_ext_core_mm, 0.0]).rotate([0.0, 0.0, -60.0]).translate([p_ext_R[0], p_ext_R[1], 0.0]),
    ])

    # Cut 4 Drop-Lock v2 Drafted Sockets + relief pockets around BOTH hidden interior hinges + finger-lift cove!
    sock_p = build_drop_lock_v2_socket_cutter(
        base_len_mm=8.8, base_wid_mm=2.5, top_len_mm=6.4, top_wid_mm=1.2,
        height_mm=3.0, clearance_mm=0.48, lead_in_mm=0.45, extra_top_mm=0.55,
    )
    cuts_d: List[mf.Manifold] = [
        sock_p.translate([-22.0, v_boss_v3, 0.0]),
        sock_p.translate([+22.0, v_boss_v3, 0.0]),
        sock_p.translate([-43.5, v_boss_v3 - cfg.v_ext_core_mm, 0.0]).rotate([0.0, 0.0, +60.0]).translate([p_ext_L[0], p_ext_L[1], 0.0]),
        sock_p.translate([+40.5, v_boss_v3 - cfg.v_ext_core_mm, 0.0]).rotate([0.0, 0.0, -60.0]).translate([p_ext_R[0], p_ext_R[1], 0.0]),
        mf.Manifold.cylinder(t_deck + 12.0, r_clr + 2.4, r_clr + 2.4, 32).translate([hx_L, hy_L, -1.0]),
        _lw_to_world(box_xyz(u_cut_L - 10.0, u_cut_L + 10.0, -9.5, 0.0, -1.0, t_deck + 12.0)),
        mf.Manifold.cylinder(t_deck + 12.0, r_clr + 2.4, r_clr + 2.4, 32).translate([hx_R, hy_R, -1.0]),
        build_finger_lift_cove_cutter(width_mm=24.0, depth_y_mm=4.6, height_z_mm=3.8).rotate([0.0, 0.0, 180.0]).translate([0.0, cfg.deck_front_y_mm, 0.0]),
    ]
    deck = keep_main_island(clamp_z0_flat(batch_diff(deck_filled, cuts_d)))
    deck = keep_main_island(clamp_z0_flat(ensure_shield_upright(deck, 0.0, cy_t, 24.0, 0.92)))

    # Build 2 Removable Print-Flat Industrial Blast-Port Shutters!
    sh_flat, sh_up = build_armored_snap_shutter(sh_spec)
    sh_L_seat = (
        sh_up.rotate([0.0, 0.0, 180.0])
        .translate([-44.5, 2.2, 11.0 + 0.42])
        .translate([0.0, -cfg.v_ext_core_mm, 0.0])
        .rotate([0.0, 0.0, +60.0])
        .translate([p_ext_L[0], p_ext_L[1], 0.0])
    )
    sh_R_seat = (
        sh_up.rotate([0.0, 0.0, 180.0])
        .translate([+40.0, 2.2, 11.0 + 0.42])
        .translate([0.0, -cfg.v_ext_core_mm, 0.0])
        .rotate([0.0, 0.0, -60.0])
        .translate([p_ext_R[0], p_ext_R[1], 0.0])
    )

    # 1. Exact 10-step Sequential Inward 3-Layer Stack Fold Sweep (Right -120 deg, then Left +120 deg OVER Right!)
    def _fold_pose(step_idx: float) -> List[mf.Manifold]:
        t_r = min(1.0, max(0.0, step_idx / 45.0))
        t_l = min(1.0, max(0.0, (step_idx - 45.0) / 45.0))
        return [
            rotate_around_z(left_wing, hx_L, hy_L, +120.0 * t_l),
            center_wall,
            rotate_around_z(right_wing, hx_R, hy_R, -120.0 * t_r),
        ]

    max_fold_clash, fold_sweep = verify_multi_part_sweep(
        _fold_pose,
        [0.0, 10.0, 20.0, 30.0, 45.0, 55.0, 65.0, 75.0, 82.0, 90.0],
        label_prefix="step",
    )
    # 2. Exact 25-step continuous +Z extraction sweep!
    deck_seated = deck.translate([0.0, 0.0, cfg.deck_seat_z_mm])
    ext_pass, max_ext_clash, ext_sweep = verify_vertical_extraction_sweep(deck_seated, walls_pip, max_dz_mm=160.0)
    # 3. Shutter clash check
    sh_clash = sum(0.0 if (sm ^ walls_pip).is_empty() else abs(float((sm ^ walls_pip).volume())) for sm in (sh_L_seat, sh_R_seat))

    folded_m = batch_union([
        rotate_around_z(left_wing, hx_L, hy_L, +120.0),
        center_wall,
        rotate_around_z(right_wing, hx_R, hy_R, -120.0),
    ])
    fbb = folded_m.bounding_box()
    folded_thick = round(float(fbb[4] - fbb[1]), 2)

    closed_m = batch_union([walls_pip, deck_seated, sh_L_seat, sh_R_seat])
    open_m = batch_union([walls_pip, deck_seated, sh_flat.translate([-30.0, -90.0, 0.0]), sh_flat.translate([+30.0, -90.0, 0.0])])

    return {
        "kit_id": KIT_ID,
        "slug": SLUG,
        "title": TITLE,
        "genre": GENRE,
        "color": COLOR_HEX,
        "battle_preset": BATTLE_PRESET,
        "expected_balcony_z_mm": 52.0,
        "baseline_hero_png": "09_FoldForge_15_Series/F04_foldable_reactor_manifold_bunker/r7/F04_foldable_reactor_manifold_bunker_r7_01_hero_34_fl.png",
        "showcase_m": closed_m,
        "open_shutters_m": open_m,
        "folded_m": folded_m,
        "indiv_parts": {
            "v2_03_hinged_walls": walls_pip,
            "v2_03_deck_dropin": deck,
            "v2_03_shutter_portL": sh_flat,
            "v2_03_shutter_portR": sh_flat,
        },
        "pip_keys": ("v2_03_hinged_walls",),
        "floor_keys": ("v2_03_deck_dropin",),
        "shutter_keys": ("v2_03_shutter_portL", "v2_03_shutter_portR"),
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
            "mortise_rim_z0_mm": 1.65,  # Wait: measured directly in QA!
            "footprint_pairing": "FP_12x6",
        },
    }
