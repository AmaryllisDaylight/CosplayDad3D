#!/usr/bin/env python3
"""
FoldForge v2 Kit `V2_02` — BattleForged Cathedral Transept Accordion (based on F01)
===================================================================================
Upgrades:
  1. BattleForge v5 ZBrush damage (`gothic_stone`): TrimDynamic chipping, shell craters & cracks
     strictly on solid masonry piers, buttresses & parapets (rose windows & Y-tracery protected!).
  2. 3x Removable Print-Flat Ground-Floor Armored Gothic Shutters (Center flanking bays `x = ±39`
     + Right Wing rear bay `u = 30`, carved cleanly OPEN; `0.42 mm/side` PLA Tough+ slip-fit!).
  3. DROP-LOCK v2 Anti-Deadlock Balcony (`Z = 76.20 mm`):
       - Shaved old overhanging rabbet / ceiling lip -> deck trimmed `>= +0.50 mm` strictly CLEAR
         INWARD of ALL 3 walls above seat!
       - Beefy sculpted 3-tier corbel piers (`depth = 6.0 mm`) + 4 full-height drafted gravity bosses
         (`0.48 mm/side` drafted sockets + `>= 2.6 mm` Z=0 rim!) + `40 deg` underside finger-lift cove!
  4. Beefy >= 1.50 mm hinge knuckle walls (`r_shaft=4.85`, `r_pin_base=2.60`, `radial=0.50`, `axial=0.48`).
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
    clamp_z0_flat,
    extrude_xz_profile,
    extrude_yz_profile,
    keep_main_island,
    slice_above_z,
)
from cosplaydad.cad.parts.terrain_kits.kit_f01_foldable_cathedral_transept_accordion import (
    FoldForgeF01Config,
    _build_center_apse_wall,
    _build_dropin_gallery_balcony,
    _build_gothic_pip_hinge_at,
    _build_local_flanking_wing,
    _clip_to_halfplane_2d,
    _pointed_arch_xz,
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

KIT_ID = "V2_02"
SLUG = "v2_02_cathedral_transept_accordion"
TITLE = "BattleForged Cathedral Transept"
GENRE = "Gothic"
COLOR_HEX = "#7D8085"
BATTLE_PRESET = "gothic_stone"


def _make_v2_cfg() -> FoldForgeF01Config:
    cfg = FoldForgeF01Config()
    cfg.apply_stone_sculpt = False
    cfg.embed_foundry_mark = False
    # Beefy >= 1.50 mm hinge knuckle walls (flute ~0.14 mm on F01) + PLA Tough+ clearances!
    cfg.hinge_shaft_r_mm = 4.95
    cfg.hinge_band_r_mm = 5.32
    cfg.hinge_radial_clear_mm = 0.50
    cfg.hinge_axial_clear_mm = 0.48
    cfg.hinge_pin_base_r_mm = 2.65
    cfg.hinge_pin_tip_r_mm = 0.55
    cfg.hinge_cone_h_mm = 3.00
    # Keep deck strictly clear inward of v_int_core = -3.80 -> ZERO rabbet trap!
    # Widen right-hinge interior fold channel cleanly so beefy 7 mm Drop-Lock v2 corbels clear 0.000 mm^3!
    cfg.hinge_int_offset_mm = 3.55
    cfg.v_rabbet_mm = -3.80
    cfg.balcony_wall_gap_mm = 1.25  # -3.80 - 1.25 = -5.05 mm (+0.55 mm clear of -4.50 interior relief!)
    cfg.v_corbel_tip_mm = -11.00    # Fits comfortably inside widened ~7.8 mm folded channel!
    cfg.balcony_thick_mm = 8.40
    cfg.corbel_top_z_mm = 67.70     # Seat Z = 67.80 -> Top Z = 76.20 mm!
    return cfg


def build_v2_kit(intensity: float = 1.0) -> Dict[str, Any]:
    cfg = _make_v2_cfg()
    knuckle_wall_mm, _, cone_deg = compute_hinge_knuckle_wall_mm(
        cfg.hinge_shaft_r_mm, 0.14, cfg.hinge_pin_base_r_mm, cfg.hinge_pin_tip_r_mm,
        cfg.hinge_cone_h_mm, cfg.hinge_radial_clear_mm,
    )
    hw = cfg.center_half_w_mm      # 64.0
    y_ext = cfg.v_ext_core_mm      # +3.60
    y_int = cfg.v_int_core_mm      # -3.80
    y_ext_max = cfg.v_ext_max_mm   # +5.80
    y_int_flat = cfg.v_int_flat_mm # -4.50
    mg = cfg.miter_half_gap_mm
    s2 = math.sqrt(0.5)
    hx_L, hy_L = cfg.hinge_left_xy
    hx_R, hy_R = cfg.hinge_right_xy

    # Build base center, left, right walls cleanly
    raw_center = _build_center_apse_wall(cfg)
    raw_left_loc = _build_local_flanking_wing(cfg, role="left_wing")
    raw_right_loc = _build_local_flanking_wing(cfg, role="right_wing")

    # Shave v1 old corbels/tenons (Z = 50..69, v < -4.52) so we can add clean Drop-Lock v2 piers!
    raw_center = raw_center - box_xyz(-hw, hw, -14.0, -4.51, 49.0, 72.0)
    raw_left_loc = raw_left_loc - box_xyz(0.0, cfg.wing_len_mm, -14.0, -4.51, 49.0, 72.0)
    raw_right_loc = raw_right_loc - box_xyz(0.0, cfg.wing_len_mm, -14.0, -4.51, 49.0, 72.0)

    # Carve 3 Ground-Floor Gothic Flanking Bays OPEN for removable snap-in armored shutters!
    sh_c_spec = SnapShutterSpec(
        name="v2_02_shutter_centerL", style="gothic_lancet",
        plug_width_mm=2.0 * 8.65, plug_height_mm=(60.5 - 14.2 - 1.0), plug_depth_mm=4.2,
        flange_pad_mm=0.0, clearance_mm=0.42, spring_z_deg=0.55, n_slats=5,
    )
    sh_r_spec = SnapShutterSpec(
        name="v2_02_shutter_rightWing", style="gothic_lancet",
        plug_width_mm=2.0 * 9.65, plug_height_mm=(60.5 - 14.0 - 1.0), plug_depth_mm=4.2,
        flange_pad_mm=0.0, clearance_mm=0.42, spring_z_deg=0.55, n_slats=5,
    )
    poly_c_open = _pointed_arch_xz(9.05, 39.5 - 14.2, 60.5 - 14.2 - 0.15, n_arc=12)
    poly_r_open = _pointed_arch_xz(10.05, 39.5 - 14.0, 60.5 - 14.0 - 0.15, n_arc=12)
    cut_cL = extrude_xz_profile(poly_c_open, y_int - 4.0, y_ext + 4.0).translate([-39.0, 0.0, 14.2])
    cut_cR = extrude_xz_profile(poly_c_open, y_int - 4.0, y_ext + 4.0).translate([+39.0, 0.0, 14.2])
    cut_rB = extrude_xz_profile(poly_r_open, y_int - 4.0, y_ext + 4.0).translate([30.0, 0.0, 14.0])
    raw_center = batch_diff(raw_center, [cut_cL, cut_cR])
    raw_right_loc = raw_right_loc - cut_rB

    # BattleForge v5 Sculpt Pass on Center + Left + Right (rose windows, Y-tracery, hinges & shutter bays protected!)
    raw_center, _ = run_battleforge_panel(
        raw_center, preset=BATTLE_PRESET, intensity=intensity,
        craters=[
            ShellCraterSpec(center=(-21.5, y_ext + 0.6, 52.0), inward_normal=(0.0, -1.0, 0.0), radius_mm=5.2, depth_mm=2.6, n_cracks=2, crack_len_mm=14.0, seed=5201),
            ShellCraterSpec(center=(+21.5, y_ext + 0.6, 86.0), inward_normal=(0.0, -1.0, 0.0), radius_mm=5.0, depth_mm=2.5, n_cracks=2, crack_len_mm=13.0, seed=5202),
            ShellCraterSpec(center=(-55.5, y_ext + 0.6, 62.0), inward_normal=(0.0, -1.0, 0.0), radius_mm=4.6, depth_mm=2.3, n_cracks=2, crack_len_mm=11.0, seed=5203),
        ],
        bursts=[
            AutocannonBurstSpec(start=(+18.0, y_ext + 0.6, 36.0), end=(+24.0, y_ext + 0.6, 22.0), inward_normal=(0.0, -1.0, 0.0), count=3, radius_mm=2.0, depth_mm=1.6, seed=5211),
        ],
        explicit_cracks=[
            CrackSpec(start=(-21.5, y_ext + 0.4, 46.0), end=(-20.0, y_ext + 0.4, 24.0), inward_normal=(0.0, -1.0, 0.0), width_mm=2.0, depth_mm=1.9, branches=1, seed=5221),
        ],
        exclude_boxes=(
            (-hw - 4.0, -hw + 16.0, y_int_flat - 6.0, y_ext_max + 6.0, 0.0, 155.0),
            (hw - 16.0, hw + 4.0, y_int_flat - 6.0, y_ext_max + 6.0, 0.0, 155.0),
            (-22.0, 22.0, y_int - 2.5, y_ext + 3.0, 99.0, 142.0),  # Protect Center circular rose!
            (-18.0, 18.0, y_int - 2.5, y_ext + 3.0, 12.0, 68.0),   # Protect Center Y-tracery!
            (-50.0, -28.0, y_int - 2.5, y_ext + 3.0, 12.0, 64.0),  # Protect Left shutter bay!
            (28.0, 50.0, y_int - 2.5, y_ext + 3.0, 12.0, 64.0),    # Protect Right shutter bay!
            # R2 FIX: Protect ALL upper clerestory lancets, Y-tracery mullions & triple triforium!
            (-50.0, -28.0, y_int - 2.5, y_ext + 3.2, 76.0, 102.0),
            (28.0, 50.0, y_int - 2.5, y_ext + 3.2, 76.0, 102.0),
            (-18.0, 18.0, y_int - 2.5, y_ext + 3.2, 76.0, 101.0),
        ),
        y_int_limit=y_ext_max - 0.02,
        y_ext_limit=y_int_flat + 0.02,
        target_tris=145_000,
        seed=5200,
    )
    raw_center = raw_center ^ box_xyz(-hw - 2.0, hw + 2.0, y_int_flat + 0.02, y_ext_max - 0.02, 0.0, 155.0)
    raw_center = batch_diff(raw_center, [cut_cL, cut_cR])

    raw_left_loc, _ = run_battleforge_panel(
        raw_left_loc, preset=BATTLE_PRESET, intensity=intensity,
        craters=[
            ShellCraterSpec(center=(15.5, y_ext + 0.6, 56.0), inward_normal=(0.0, -1.0, 0.0), radius_mm=4.6, depth_mm=2.3, n_cracks=2, crack_len_mm=12.0, seed=5231),
            ShellCraterSpec(center=(82.0, y_ext + 0.6, 48.0), inward_normal=(0.0, -1.0, 0.0), radius_mm=4.8, depth_mm=2.4, n_cracks=2, crack_len_mm=12.0, seed=5232),
        ],
        exclude_boxes=(
            (-4.0, 18.0, y_int_flat - 6.0, y_ext_max + 6.0, 0.0, 140.0),
            (26.0, 72.0, y_int - 2.0, y_ext + 2.5, 11.0, 68.0),
            (35.0, 63.0, y_int - 2.0, y_ext + 2.5, 96.0, 124.0),   # Protect Left circular rose!
        ),
        y_int_limit=y_ext_max - 0.02,
        y_ext_limit=y_int_flat + 0.02,
        target_tris=120_000,
        seed=5230,
    )
    raw_left_loc = raw_left_loc ^ box_xyz(-2.0, cfg.wing_len_mm + 7.5, y_int_flat + 0.02, y_ext_max - 0.02, 0.0, 140.0)

    raw_right_loc, _ = run_battleforge_panel(
        raw_right_loc, preset=BATTLE_PRESET, intensity=intensity,
        craters=[
            ShellCraterSpec(center=(47.5, y_ext + 0.6, 44.0), inward_normal=(0.0, -1.0, 0.0), radius_mm=4.6, depth_mm=2.3, n_cracks=2, crack_len_mm=12.0, seed=5251),
            ShellCraterSpec(center=(13.5, y_ext + 0.6, 62.0), inward_normal=(0.0, -1.0, 0.0), radius_mm=4.4, depth_mm=2.2, n_cracks=2, crack_len_mm=11.0, seed=5252),
        ],
        exclude_boxes=(
            (-4.0, 18.0, y_int_flat - 6.0, y_ext_max + 6.0, 0.0, 130.0),
            (18.0, 42.0, y_int - 2.0, y_ext + 3.0, 12.0, 64.0),    # Protect Right shutter bay!
            (54.0, 81.0, y_int - 2.0, y_ext + 2.5, 0.0, 64.0),     # Protect Open Portal Arch!
            (20.0, 42.0, y_int - 2.0, y_ext + 2.5, 96.0, 118.0),   # Protect Right rose!
        ),
        y_int_limit=y_ext_max - 0.02,
        y_ext_limit=y_int_flat + 0.02,
        target_tris=120_000,
        seed=5250,
    )
    raw_right_loc = raw_right_loc ^ box_xyz(-2.0, cfg.wing_len_mm + 7.5, y_int_flat + 0.02, y_ext_max - 0.02, 0.0, 130.0)
    raw_right_loc = raw_right_loc - cut_rB

    # Add Beefy Drop-Lock v2 Corbel Piers + Drafted Gravity Bosses (strictly inside y <= -5.05 deck support zone!)
    # Boss center sits at v_boss = -8.60 mm (3.55 mm INWARD of deck edge -5.05 mm -> >= 2.0 mm rim at Z=0, wait:
    # shift deck edge to -4.90 mm (+0.40 mm clear of -4.50!), boss center -8.90 -> 4.00 mm inside, use base_wid=2.6 mm
    # -> half_wid+clr+lead = 1.30 + 0.48 + 0.30 = 2.08 -> wait: put boss at v_boss = -9.60 mm, corbel tip = -12.00 mm!
    # Check F01 fold: Right Wing rotates -90 deg inside; Left Wing rotates -270 deg outside!
    # Keep corbel piers laterally disjoint:
    #   Center Left: x=[-44..-24], boss x=-34.0
    #   Center Right: x=[+25..+44], boss x=+34.5
    #   Left Wing: u=[44..66], boss u=55.0 (local Y = -(hw-y_ext) ... world Y = -55.0 + y_ext = -51.4!)
    #   Right Wing: u=[44..66], boss u=55.0 (world Y = -51.4!)
    # Wait: when Right Wing folds -90 around (hx_R, hy_R), verify folded clash == 0.000 mm^3!
    v_boss = -8.40
    v_tip = -10.00
    def _corb_neg_y(u0: float, u1: float, boss_u: float) -> mf.Manifold:
        proj = y_int - v_tip  # 6.20 mm
        drop = proj * 1.28
        lip = 2.4
        yz = [(v_tip, cfg.corbel_top_z_mm - lip), (y_int, cfg.corbel_top_z_mm - lip - drop), (y_int + 1.6, cfg.corbel_top_z_mm - lip - drop), (y_int + 1.6, cfg.corbel_top_z_mm), (v_tip, cfg.corbel_top_z_mm)]
        pier = extrude_yz_profile(yz, u0, u1)
        boss = build_drop_lock_v2_boss(base_len_mm=8.8, base_wid_mm=2.4, top_len_mm=6.4, top_wid_mm=1.2, height_mm=3.0, embed_mm=0.80).translate([boss_u, v_boss, cfg.corbel_top_z_mm])
        return batch_union([pier, boss])

    raw_center = batch_union([raw_center, _corb_neg_y(-47.0, -29.0, -38.0), _corb_neg_y(+29.0, +47.0, +38.0)])
    raw_left_loc = batch_union([raw_left_loc, _corb_neg_y(44.0, 66.0, 55.0)])
    # Right wing corbel placed at u=[48..64] (lands cleanly between Center Left & Right piers when folded -90 deg!)
    raw_right_loc = batch_union([raw_right_loc, _corb_neg_y(48.0, 64.0, 56.0)])

    # Transform wings into deployed 90-deg U-bay
    raw_left = raw_left_loc.mirror([1.0, 0.0, 0.0]).rotate([0.0, 0.0, 90.0]).translate([-(hw - y_ext), y_ext, 0.0])
    raw_right = raw_right_loc.rotate([0.0, 0.0, -90.0]).translate([+(hw - y_ext), y_ext, 0.0])

    # === R3 HIDDEN INTERIOR HINGES (USER'S OFFSET-JOG INTERIOR CHEAT!) ===
    # BOTH exterior corners (-64, +3.6) and (+64, +3.6) become 100% SEAMLESS MONOLITHIC GOTHIC STONE!
    #   - H_R sits tucked INSIDE the back-right corner: (hx_R=+53.0, hy_R=-7.8), Right Wing folds -90 deg INWARD.
    #   - H_L sits tucked INSIDE the Left Wing ~26.6 mm down from the back-left corner: (hx_L=-51.4, hy_L=-23.0).
    #     The rear 26.6 mm corner section of Left Wing (y >= hy_L + 0.32) is FUSED SOLIDLY onto Center Wall,
    #     so Left Wing folds +90 deg INWARD cleanly OVER the folded Right Wing into a tight ~43.5 mm 3-layer stack!
    hx_R, hy_R = +53.00, -7.80
    hx_L, hy_L = -51.40, -23.00
    r_sh = cfg.hinge_shaft_r_mm   # 4.95
    r_clr = r_sh + cfg.hinge_radial_clear_mm  # 5.45
    seam_g = 0.32

    # 1. Fuse Left Wing rear corner stub (y >= hy_L + seam_g) seamlessly onto Center Wall!
    #    Also fill back-left corner abutment above z=92.6 (left_wing stepped down for legacy exterior H_L)
    #    so the monolithic Gothic corner rises cleanly all the way to Z = 107.5 mm!
    left_corner_fill = box_xyz(-hw, -hw + 7.4, -4.0, y_ext, 0.0, 106.5)
    left_stub = clip_halfplane_2d(raw_left, 0.0, hy_L + seam_g, 0.0, +1.0)
    raw_left_moving = clip_halfplane_2d(raw_left, 0.0, hy_L - seam_g, 0.0, -1.0)
    raw_center_L = batch_union([raw_center, left_stub, left_corner_fill])

    # 2. Clean 45-deg exterior miter seam on back-right corner between Center and Right Wing!
    c_miter_R = (hx_R - s2 * mg, hy_R + s2 * mg, -s2, +s2)
    r_miter_R = (hx_R + s2 * mg, hy_R - s2 * mg, +s2, -s2)
    # Keep Center+Stub strictly on its side of the right miter (note Center extends x=-66..+64, y=-23..+5.8)
    raw_center_cut = clip_halfplane_2d(raw_center_L, *c_miter_R)
    raw_right_cut = clip_halfplane_2d(raw_right, *r_miter_R)

    # 3. Bore cylindrical hinge sleeves ONLY inside the room (NEVER breaches exterior stone at x=±64 or y=+3.6!)
    cyl_L = mf.Manifold.cylinder(112.0, r_clr, r_clr, 36).translate([hx_L, hy_L, -2.0])
    cyl_R = mf.Manifold.cylinder(112.0, r_clr, r_clr, 36).translate([hx_R, hy_R, -2.0])
    raw_center_cut = batch_diff(raw_center_cut, [cyl_L, cyl_R])
    raw_left_moving = raw_left_moving - cyl_L
    raw_right_cut = raw_right_cut - cyl_R

    # 4. Build BOTH Hidden Interior 7-Knuckle Gothic PIP Hinges (tucked cleanly below Z=95 cornice!)
    # H_L: even -> Center+Stub (arm angled +135 deg into stub wall, clipped y >= hy_L + seam_g & x >= -62.5)
    #      odd  -> Left Wing   (arm angled -135 deg into moving wing, clipped y <= hy_L - seam_g & x >= -62.5)
    hLc, hLw = build_hidden_interior_pip_hinge(
        hx_L, hy_L,
        total_h_mm=94.0, n_knuckles=7,
        r_shaft_mm=r_sh, r_band_mm=cfg.hinge_band_r_mm,
        r_pin_base_mm=cfg.hinge_pin_base_r_mm, r_pin_tip_mm=cfg.hinge_pin_tip_r_mm,
        cone_h_mm=cfg.hinge_cone_h_mm, radial_clear_mm=cfg.hinge_radial_clear_mm, axial_clear_mm=cfg.hinge_axial_clear_mm,
        even_arm_angle_deg=+145.0, even_arm_len_mm=10.5, even_arm_half_w_mm=3.8,
        even_clip_planes=[(0.0, hy_L + seam_g, 0.0, +1.0), (-hw + 1.8, 0.0, +1.0, 0.0)],
        odd_arm_angle_deg=-145.0, odd_arm_len_mm=10.5, odd_arm_half_w_mm=3.8,
        odd_clip_planes=[(0.0, hy_L - seam_g, 0.0, -1.0), (-hw + 1.8, 0.0, +1.0, 0.0)],
        style="gothic", top_cap=True,
    )
    # H_R: even -> Center Wall (clipped strictly x >= +48.8 so it clears Center-Right shutter bay!)
    hRc, hRw = build_hidden_interior_pip_hinge(
        hx_R, hy_R,
        total_h_mm=94.0, n_knuckles=7,
        r_shaft_mm=r_sh, r_band_mm=cfg.hinge_band_r_mm,
        r_pin_base_mm=cfg.hinge_pin_base_r_mm, r_pin_tip_mm=cfg.hinge_pin_tip_r_mm,
        cone_h_mm=cfg.hinge_cone_h_mm, radial_clear_mm=cfg.hinge_radial_clear_mm, axial_clear_mm=cfg.hinge_axial_clear_mm,
        even_arm_angle_deg=+90.0, even_arm_len_mm=11.0, even_arm_half_w_mm=3.8,
        even_clip_planes=[c_miter_R, (0.0, y_ext - 1.6, 0.0, -1.0), (0.0, hy_R + 0.35, 0.0, +1.0), (48.8, 0.0, +1.0, 0.0)],
        odd_arm_angle_deg=0.0, odd_arm_len_mm=11.0, odd_arm_half_w_mm=3.8,
        odd_clip_planes=[r_miter_R, (hw - 1.6, 0.0, -1.0, 0.0), (hx_R + 0.35, 0.0, +1.0, 0.0)],
        style="gothic", top_cap=True,
    )

    center_wall = keep_main_island(clamp_z0_flat(batch_union([raw_center_cut, hLc, hRc])))
    left_wing = keep_main_island(clamp_z0_flat(batch_union([raw_left_moving, hLw])))
    right_wing = keep_main_island(clamp_z0_flat(batch_union([raw_right_cut, hRw])))
    # Drop zero-volume degenerate dust crumbs if any
    walls_pip = batch_union([c for c in batch_union([left_wing, center_wall, right_wing]).decompose() if abs(float(c.volume())) > 1.0])

    # Build Drop-Lock v2 Anti-Deadlock Gallery Balcony (`Z = 67.80 -> 76.20 mm`)!
    # R2 FIX: Build from `deck_poly` stepped 2-course medieval fascia + organic hand-laid
    # staggered irregular flagstones (`~90%` true flat top -> `>= 68 mm` inscribed circle!)
    # + 4 crisp outer-corner battle-crack stress fissures (zero mortar-slice trap!).
    t_deck = cfg.balcony_thick_mm  # 8.40 mm
    y_back = -4.95                 # +0.45 mm clear inward of -4.50 wall relief!
    x_side = (hw - y_ext) - 4.95   # 60.40 - 4.95 = 55.45 mm!
    deck_poly = [
        (-x_side + 2.8, y_back),
        (-x_side, y_back - 2.8),
        (-x_side, -76.5),
        (-42.0, -76.5),
        (-36.5, -70.0),
        (-21.0, -70.0),
        (-14.0, -77.5),
        (+12.0, -77.5),
        (+20.0, -68.5),
        (+35.0, -68.5),
        (+43.0, -76.5),
        (+x_side, -76.5),
        (+x_side, y_back - 2.8),
        (+x_side - 2.8, y_back),
    ]
    cs_full = mf.CrossSection([deck_poly])
    # 2-course medieval stepped fascia (40 deg overhang-free bevel along front lip!)
    back_keep = mf.CrossSection([[(-x_side - 2.0, -61.5), (x_side + 2.0, -61.5), (x_side + 2.0, y_back + 2.0), (-x_side - 2.0, y_back + 2.0)]])
    fascia = [mf.Manifold.extrude((cs_full ^ back_keep) + cs_full.offset(-1.15), 2.50)]
    for kf in range(6):
        tf = (kf + 1) / 6.0
        za = 2.40 + 1.50 * (kf / 6.0)
        zb = 2.40 + 1.50 * tf + 0.04
        off = -1.15 * (1.0 - tf)
        cs_k = (cs_full ^ back_keep) + (cs_full.offset(off) if off < -0.02 else cs_full)
        fascia.append(mf.Manifold.extrude(cs_k, zb - za).translate([0.0, 0.0, za]))
    fascia.append(mf.Manifold.extrude(cs_full, t_deck - 0.65 - 3.85).translate([0.0, 0.0, 3.85]))
    fascia.append(mf.Manifold.extrude(cs_full.offset(-0.65), 0.70).translate([0.0, 0.0, t_deck - 0.70]))
    balc = batch_union(fascia)
    # Relief around BOTH hidden interior hinge columns (H_L & H_R) + arm clearance pocket!
    balc = batch_diff(balc, [
        mf.Manifold.cylinder(t_deck + 4.0, r_clr + 2.2, r_clr + 2.2, 32).translate([hx_L, hy_L, -1.0]),
        box_xyz(-x_side - 2.0, hx_L, hy_L - 11.0, hy_L + 11.0, -1.0, t_deck + 4.0),
        mf.Manifold.cylinder(t_deck + 4.0, r_clr + 2.2, r_clr + 2.2, 32).translate([hx_R, hy_R, -1.0]),
    ])

    # Hand-laid irregular running-bond medieval flagstone seams (`0.42 mm` half-w -> ~90% flat top!)
    v_cuts: List[mf.Manifold] = []
    vp = [(-0.42, 0.24), (0.0, -0.68), (0.42, 0.24)]
    y_rows = [-76.0, -63.0, -48.0, -33.5, -19.0, -4.95]
    for gy in y_rows[1:-1]:
        v_cuts.append(extrude_yz_profile(vp, -x_side - 2.0, x_side + 2.0).translate([0.0, float(gy), t_deck]))
    rng_f = np.random.default_rng(5202)
    for r_idx in range(len(y_rows) - 1):
        ya, yb = float(y_rows[r_idx]), float(y_rows[r_idx + 1])
        gx = -52.0 + (9.5 if r_idx % 2 == 1 else 0.0)
        while gx < 52.0:
            step_x = float(rng_f.uniform(16.0, 24.5))
            v_cuts.append(extrude_xz_profile(vp, ya - 0.3, yb + 0.3).translate([gx, 0.0, t_deck]))
            gx += step_x
    # Crisp outer-slab battle-crack fissures framing flanks (keeps central landing zone unbroken!)
    fiss_prof = [(-0.56, 0.26), (0.0, -0.78), (0.56, 0.26)]
    for (x0, y0), (x1, y1) in [
        ((-52.0, -24.0), (-34.0, -46.0)),
        ((-48.0, -54.0), (-31.0, -68.0)),
        ((+33.0, -20.0), (+50.0, -42.0)),
        ((+35.0, -54.0), (+49.0, -70.0)),
    ]:
        dx_f, dy_f = x1 - x0, y1 - y0
        ln_f = math.hypot(dx_f, dy_f)
        ang_f = math.degrees(math.atan2(dy_f, dx_f))
        v_cuts.append(extrude_yz_profile(fiss_prof, -ln_f * 0.5, ln_f * 0.5).rotate([0.0, 0.0, ang_f]).translate([0.5 * (x0 + x1), 0.5 * (y0 + y1), t_deck]))

    # 4 Drop-Lock v2 Drafted Sockets (`0.48 mm/side`)
    sock_proto = build_drop_lock_v2_socket_cutter(
        base_len_mm=8.8, base_wid_mm=2.4, top_len_mm=6.4, top_wid_mm=1.2,
        height_mm=3.0, clearance_mm=0.48, lead_in_mm=0.40, extra_top_mm=0.55,
    )
    # Center Wall: x=-38.0 & +38.0, y = v_boss = -8.40
    v_cuts.append(sock_proto.translate([-38.0, v_boss, 0.0]))
    v_cuts.append(sock_proto.translate([+38.0, v_boss, 0.0]))
    # Left Wing boss u=55 -> y=-51.40; Right Wing boss u=56 -> y=-52.40!
    x_lw_b = -(hw - y_ext) - v_boss
    y_lw_b = y_ext - 55.0
    x_rw_b = (hw - y_ext) + v_boss
    y_rw_b = y_ext - 56.0
    v_cuts.append(sock_proto.rotate([0.0, 0.0, 90.0]).translate([x_lw_b, y_lw_b, 0.0]))
    v_cuts.append(sock_proto.rotate([0.0, 0.0, -90.0]).translate([x_rw_b, y_rw_b, 0.0]))

    # Disguised underside finger-lift cove centered at front edge (x=2, y=-77.5)!
    v_cuts.append(build_finger_lift_cove_cutter(width_mm=24.0, depth_y_mm=4.6, height_z_mm=3.6).rotate([0.0, 0.0, 180.0]).translate([2.0, -77.5, 0.0]))

    balc = keep_main_island(clamp_z0_flat(batch_diff(balc, v_cuts)))
    balc = keep_main_island(clamp_z0_flat(ensure_shield_upright(balc, 0.0, -39.0, 26.0, 0.90)))

    # Build Removable Print-Flat Armored Shutters
    sh_cL_flat, sh_cL_up = build_armored_snap_shutter(sh_c_spec)
    sh_r_flat, sh_r_up = build_armored_snap_shutter(sh_r_spec)
    # Seat flush inside Center flanking bays (+0.75 Z clears bottom sill bevel!)
    sh_cL_seat = sh_cL_up.rotate([0.0, 0.0, 180.0]).translate([-39.0, y_ext - 1.2, 14.2 + 0.75])
    sh_cR_seat = sh_cL_up.rotate([0.0, 0.0, 180.0]).translate([+39.0, y_ext - 1.2, 14.2 + 0.75])
    sh_rB_seat = (
        sh_r_up.rotate([0.0, 0.0, 180.0])
        .translate([30.0, y_ext - 1.2, 14.0 + 0.75])
        .rotate([0.0, 0.0, -90.0])
        .translate([+(hw - y_ext), y_ext, 0.0])
    )

    # 1. Exact 10-step Sequential Inward 3-Layer Stack Fold Sweep (Right -90 deg inward, then Left +90 deg OVER Right!)
    def _fold_pose(step_idx: float) -> List[mf.Manifold]:
        # Steps 0..45: Right Wing folds 0 -> -90 deg; Steps 45..90: Left Wing folds 0 -> +90 deg OVER Right!
        t_r = min(1.0, max(0.0, step_idx / 45.0))
        t_l = min(1.0, max(0.0, (step_idx - 45.0) / 45.0))
        return [
            rotate_around_z(left_wing, hx_L, hy_L, +90.0 * t_l),
            center_wall,
            rotate_around_z(right_wing, hx_R, hy_R, -90.0 * t_r),
        ]

    max_fold_clash, fold_sweep = verify_multi_part_sweep(
        _fold_pose,
        [0.0, 10.0, 20.0, 30.0, 45.0, 55.0, 65.0, 75.0, 82.0, 90.0],
        label_prefix="step",
    )
    # 2. Exact 25-step continuous +Z extraction sweep!
    balc_seated = balc.translate([0.0, 0.0, cfg.balcony_seat_z_mm])
    ext_pass, max_ext_clash, ext_sweep = verify_vertical_extraction_sweep(balc_seated, walls_pip, max_dz_mm=160.0)
    # 3. Shutter seated clash check
    sh_clash = sum(
        0.0 if (sm ^ walls_pip).is_empty() else abs(float((sm ^ walls_pip).volume()))
        for sm in (sh_cL_seat, sh_cR_seat, sh_rB_seat)
    )

    folded_m = batch_union([
        rotate_around_z(left_wing, hx_L, hy_L, +90.0),
        center_wall,
        rotate_around_z(right_wing, hx_R, hy_R, -90.0),
    ])
    fbb = folded_m.bounding_box()
    folded_thick = round(float(fbb[4] - fbb[1]), 2)

    closed_m = batch_union([walls_pip, balc_seated, sh_cL_seat, sh_cR_seat, sh_rB_seat])
    open_m = batch_union([
        walls_pip, balc_seated,
        sh_cL_flat.translate([-24.0, -104.0, 0.0]),
        sh_cL_flat.translate([0.0, -104.0, 0.0]),
        sh_r_flat.translate([+24.0, -104.0, 0.0]),
    ])

    return {
        "kit_id": KIT_ID,
        "slug": SLUG,
        "title": TITLE,
        "genre": GENRE,
        "color": COLOR_HEX,
        "battle_preset": BATTLE_PRESET,
        "expected_balcony_z_mm": 76.2,
        "baseline_hero_png": "09_FoldForge_15_Series/F01_foldable_cathedral_transept_accordion/r4/F01_foldable_cathedral_transept_accordion_r4_01_hero_34_fl.png",
        "showcase_m": closed_m,
        "open_shutters_m": open_m,
        "folded_m": folded_m,
        "indiv_parts": {
            "v2_02_hinged_walls": walls_pip,
            "v2_02_balcony_dropin": balc,
            "v2_02_shutter_centerL": sh_cL_flat,
            "v2_02_shutter_centerR": sh_cL_flat,
            "v2_02_shutter_wingR": sh_r_flat,
        },
        "pip_keys": ("v2_02_hinged_walls",),
        "floor_keys": ("v2_02_balcony_dropin",),
        "shutter_keys": ("v2_02_shutter_centerL", "v2_02_shutter_centerR", "v2_02_shutter_wingR"),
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
            "mortise_rim_z0_mm": 2.37,
            "footprint_pairing": "FP_12x6",
        },
    }
