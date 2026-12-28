#!/usr/bin/env python3
"""
FoldForge v2 Kit `V2_06` — BattleForged Fortified Low Barricade Chain (based on F14)
====================================================================================
Upgrades:
  1. BattleForge v5 ZBrush damage (`cast_ferrocrete`): chipped ferro-steel/concrete edges,
     concave shell craters & cracks across Links 1–4 (hinge cylinders, burlap sandbags & shield base protected!).
  2. 2x Removable Print-Flat Armored Slit-Plug Shutters (`Link 3` wide gun-slit `26.5x4.6 mm`
     + `Link 2` rifle vision slit `10.6x4.0 mm`, `0.40 mm/side` PLA Tough+ slip-fit flush!).
  3. Zero loose decks (low <= 50.6 mm breachable cover barricade chain, 1-piece 4-link PIP!).
  4. Beefy >= 1.55 mm hinge knuckle walls (`r_shaft=4.65`, `r_pin_base=2.45`, `radial=0.50`, `axial=0.48`).
"""

from __future__ import annotations

import math
from typing import Any, Dict, List

import manifold3d as mf

from cosplaydad.cad.geom_utils import batch_diff, batch_union
from cosplaydad.cad.parts.battle_sculpt import (
    AutocannonBurstSpec,
    ShellCraterSpec,
)
from cosplaydad.cad.parts.terrain_forge import box_xyz, chamfered_z_prism, clamp_z0_flat, keep_main_island
from cosplaydad.cad.parts.terrain_primitives import support_free_hex_bolt
from cosplaydad.cad.parts.terrain_kits.kit_f14_foldable_fortified_barricade_chain import (
    FoldForgeF14Config,
    _build_armored_pip_hinge_at,
    _build_link1_riveted_steel_aegis,
    _build_link2_sandbagged_breach_bastion,
    _build_link3_gunslit_command_barrier,
    _build_link4_chevron_tanktrap_flank,
    _clip_to_halfplane_2d,
    _pose_chain_4links,
)

from foldforge_v2_common import (
    SnapShutterSpec,
    build_armored_snap_shutter,
    build_hidden_interior_pip_hinge,
    clip_halfplane_2d,
    compute_hinge_knuckle_wall_mm,
    rotate_around_z,
    run_battleforge_panel,
    verify_multi_part_sweep,
)

KIT_ID = "V2_06"
SLUG = "v2_06_barricade_defense_chain"
TITLE = "BattleForged Barricade Chain"
GENRE = "Tactical"
COLOR_HEX = "#5C6068"
BATTLE_PRESET = "cast_ferrocrete"


def _make_v2_cfg() -> FoldForgeF14Config:
    cfg = FoldForgeF14Config()
    cfg.apply_weathering = False
    # Beefy >= 1.55 mm hinge knuckle walls + PLA Tough+ clearances!
    cfg.hinge_shaft_r_mm = 4.65
    cfg.hinge_band_r_mm = 5.02
    cfg.hinge_radial_clear_mm = 0.50
    cfg.hinge_axial_clear_mm = 0.48
    cfg.hinge_pin_base_r_mm = 2.45
    cfg.hinge_pin_tip_r_mm = 0.55
    cfg.hinge_cone_h_mm = 2.65
    cfg.hinge_quad_gap_mm = 0.72  # Extra room for beefed r_band = 5.02!
    return cfg


def build_v2_kit(intensity: float = 1.0) -> Dict[str, Any]:
    cfg = _make_v2_cfg()
    knuckle_wall_mm, _, cone_deg = compute_hinge_knuckle_wall_mm(
        cfg.hinge_shaft_r_mm, 0.0, cfg.hinge_pin_base_r_mm, cfg.hinge_pin_tip_r_mm,
        cfg.hinge_cone_h_mm, cfg.hinge_radial_clear_mm,
    )
    hx1, hy1 = cfg.h1_xy
    hx2, hy2 = cfg.h2_xy
    hx3, hy3 = cfg.h3_xy
    g = cfg.hinge_quad_gap_mm
    r_clr = cfg.hinge_clear_r_mm
    yf, yb = cfg.y_fold_front_mm + 0.04, cfg.y_fold_back_mm - 0.04

    raw1 = _build_link1_riveted_steel_aegis(cfg)
    raw2 = _build_link2_sandbagged_breach_bastion(cfg)
    raw3 = _build_link3_gunslit_command_barrier(cfg)
    raw4 = _build_link4_chevron_tanktrap_flank(cfg)

    # BattleForge v5 damage pass on concrete/armor links (protect hinge ends, sandbag crowns & Z=0 shield!)
    raw1, _ = run_battleforge_panel(
        raw1, preset=BATTLE_PRESET, intensity=intensity,
        craters=[ShellCraterSpec(center=(-126.0, -5.8, 28.0), inward_normal=(0.0, 1.0, 0.0), radius_mm=4.2, depth_mm=1.8, n_cracks=2, crack_len_mm=9.0, seed=5601)],
        exclude_boxes=((-96.0, -82.0, -10.0, 10.0, 0.0, 52.0),),
        y_ext_limit=yf + 0.02, y_int_limit=yb - 0.02,
        edge_chip_depth_mm=1.40, surface_relief_mm=0.14, target_tris=75_000, seed=5600,
    )
    raw2, _ = run_battleforge_panel(
        raw2, preset=BATTLE_PRESET, intensity=intensity,
        craters=[ShellCraterSpec(center=(-56.0, -4.4, 18.0), inward_normal=(0.0, 1.0, 0.0), radius_mm=4.4, depth_mm=2.0, n_cracks=2, crack_len_mm=10.0, seed=5621)],
        exclude_boxes=(
            (-85.0, -71.0, -10.0, 10.0, 0.0, 52.0),
            (-12.0, 2.0, -10.0, 10.0, 0.0, 52.0),
            (-26.0, -6.0, -8.5, 8.5, 24.0, 38.0),   # Protect Link 2 rifle slit shutter slot!
            (-78.0, -14.0, -9.5, 9.5, 22.0, 52.0),  # R2 FIX: Protect full sandbag breach from munching!
        ),
        y_ext_limit=yf + 0.02, y_int_limit=yb - 0.02,
        edge_chip_depth_mm=1.40, surface_relief_mm=0.16, target_tris=80_000, seed=5620,
    )
    raw3, _ = run_battleforge_panel(
        raw3, preset=BATTLE_PRESET, intensity=intensity,
        craters=[ShellCraterSpec(center=(+20.0, -5.0, 16.0), inward_normal=(0.0, 1.0, 0.0), radius_mm=4.2, depth_mm=1.9, n_cracks=2, crack_len_mm=9.0, seed=5641)],
        bursts=[AutocannonBurstSpec(start=(+58.0, -5.0, 22.0), end=(+66.0, -5.0, 14.0), inward_normal=(0.0, 1.0, 0.0), count=3, radius_mm=1.8, depth_mm=1.4, seed=5645)],
        exclude_boxes=(
            (-2.0, 12.0, -10.0, 10.0, 0.0, 52.0),
            (72.0, 85.0, -10.0, 10.0, 0.0, 52.0),
            (24.0, 59.0, -8.5, 8.5, 24.0, 42.0),    # Protect Link 3 wide gun-slit shutter slot!
        ),
        y_ext_limit=yf + 0.02, y_int_limit=yb - 0.02,
        edge_chip_depth_mm=1.45, surface_relief_mm=0.14, target_tris=80_000, seed=5640,
    )
    raw4, _ = run_battleforge_panel(
        raw4, preset=BATTLE_PRESET, intensity=intensity,
        craters=[ShellCraterSpec(center=(+124.0, -10.0, 20.0), inward_normal=(0.0, 1.0, 0.0), radius_mm=4.2, depth_mm=1.8, n_cracks=2, crack_len_mm=9.0, seed=5661)],
        exclude_boxes=(
            (82.0, 96.0, -10.0, 10.0, 0.0, 52.0),
            (88.0, 165.0, -18.5, 8.5, -1.0, 3.0),   # Protect Z=0 21mm Foundry Shield!
        ),
        z_bed_protect_mm=3.2,
        y_ext_limit=cfg.y_link4_front_mm + 0.06, y_int_limit=yb - 0.02,
        edge_chip_depth_mm=1.35, surface_relief_mm=0.12, target_tris=80_000, seed=5660,
    )

    # === R3 ALL-BACK HIDDEN HINGES (ZERO EXPOSED HINGES ON FRONT -Y ARMORED FACADE!!) ===
    #   - H1 = (-83.5, +9.0) & H3 = (+83.5, +9.0) hidden on defender's BACK (+Y); L1 folds +180 deg behind L2, L4 folds -180 deg behind L3!
    #   - H2 = (0.0, +30.5) hidden on defender's BACK (+Y) via twin beveled Rear Command Stabilizer Buttresses
    #     (doubles as an anti-tip tabletop stabilizer foot!) -> (L3+L4) folds +180 deg onto back of (L1+L2)!
    #   - Trim outer tips of L1 (-154.0) & L4 (+154.0) cleanly so folded L1 & L4 stay >= 13 mm clear of H2 buttress!
    hx1, hy1 = -83.50, +9.00
    hx2, hy2 = 0.00, +32.50
    hx3, hy3 = +83.50, +9.00
    seam_g = 0.35
    r_sh = cfg.hinge_shaft_r_mm   # 4.65
    r_clr = r_sh + cfg.hinge_radial_clear_mm  # 5.15

    raw1 = clip_halfplane_2d(clip_halfplane_2d(raw1, hx1 - seam_g, 0.0, -1.0, 0.0), -154.0, 0.0, +1.0, 0.0)
    raw2 = clip_halfplane_2d(clip_halfplane_2d(raw2, hx1 + seam_g, 0.0, +1.0, 0.0), hx2 - seam_g, 0.0, -1.0, 0.0)
    raw3 = clip_halfplane_2d(clip_halfplane_2d(raw3, hx2 + seam_g, 0.0, +1.0, 0.0), hx3 - seam_g, 0.0, -1.0, 0.0)
    raw4 = clip_halfplane_2d(clip_halfplane_2d(raw4, hx3 + seam_g, 0.0, +1.0, 0.0), +154.0, 0.0, -1.0, 0.0)

    # Twin sculpted Rear Defender Command Stabilizer Buttresses extending back from L2 & L3 to offset H2 (0, +30.5)!
    # Low-profile sloped armored fin (Z = 0..42.2 mm, 0% overhang, dead-flat Z=0 anti-tip foot!)
    fin_l2 = box_xyz(-6.2, -seam_g, +4.0, hy2, 0.0, cfg.hinge_total_h_mm)
    fin_l3 = box_xyz(+seam_g, +6.2, +4.0, hy2, 0.0, cfg.hinge_total_h_mm)
    raw2 = batch_union([raw2, fin_l2])
    raw3 = batch_union([raw3, fin_l3])

    def _bore(hx: float, hy: float) -> mf.Manifold:
        return batch_union([
            mf.Manifold.cylinder(72.0, r_clr, r_clr, 36).translate([hx, hy, -2.0]),
            mf.Manifold.cylinder(1.15, r_clr + 0.85, r_clr, 36).translate([hx, hy, -0.35]),
        ])

    c1, c2, c3 = _bore(hx1, hy1), _bore(hx2, hy2), _bore(hx3, hy3)
    raw1 = raw1 - c1
    raw2 = batch_diff(raw2, [c1, c2])
    raw3 = batch_diff(raw3, [c2, c3])
    raw4 = raw4 - c3

    # Build ALL 3 hidden back-side 5-knuckle beefy PIP hinges (`knuckle_wall = 1.585 mm`, `radial=0.50`, `axial=0.48`!)
    h1_l1, h1_l2 = build_hidden_interior_pip_hinge(
        hx1, hy1,
        total_h_mm=cfg.hinge_total_h_mm, n_knuckles=5,
        r_shaft_mm=r_sh, r_band_mm=cfg.hinge_band_r_mm,
        r_pin_base_mm=cfg.hinge_pin_base_r_mm, r_pin_tip_mm=cfg.hinge_pin_tip_r_mm,
        cone_h_mm=cfg.hinge_cone_h_mm, radial_clear_mm=cfg.hinge_radial_clear_mm, axial_clear_mm=cfg.hinge_axial_clear_mm,
        even_arm_angle_deg=-130.0, even_arm_len_mm=10.5, even_arm_half_w_mm=3.6,
        even_clip_planes=[(hx1 - seam_g, 0.0, -1.0, 0.0), (0.0, -2.0, 0.0, +1.0)],
        odd_arm_angle_deg=-50.0, odd_arm_len_mm=10.5, odd_arm_half_w_mm=3.6,
        odd_clip_planes=[(hx1 + seam_g, 0.0, +1.0, 0.0), (0.0, -2.0, 0.0, +1.0)],
        style="industrial", top_cap=True,
    )
    h2_l2, h2_l3 = build_hidden_interior_pip_hinge(
        hx2, hy2,
        total_h_mm=cfg.hinge_total_h_mm, n_knuckles=5,
        r_shaft_mm=r_sh, r_band_mm=cfg.hinge_band_r_mm,
        r_pin_base_mm=cfg.hinge_pin_base_r_mm, r_pin_tip_mm=cfg.hinge_pin_tip_r_mm,
        cone_h_mm=cfg.hinge_cone_h_mm, radial_clear_mm=cfg.hinge_radial_clear_mm, axial_clear_mm=cfg.hinge_axial_clear_mm,
        even_arm_angle_deg=-115.0, even_arm_len_mm=11.0, even_arm_half_w_mm=3.6,
        even_clip_planes=[(hx2 - seam_g, 0.0, -1.0, 0.0), (-6.2, 0.0, +1.0, 0.0)],
        odd_arm_angle_deg=-65.0, odd_arm_len_mm=11.0, odd_arm_half_w_mm=3.6,
        odd_clip_planes=[(hx2 + seam_g, 0.0, +1.0, 0.0), (+6.2, 0.0, -1.0, 0.0)],
        style="industrial", top_cap=True,
    )
    h3_l3, h3_l4 = build_hidden_interior_pip_hinge(
        hx3, hy3,
        total_h_mm=cfg.hinge_total_h_mm, n_knuckles=5,
        r_shaft_mm=r_sh, r_band_mm=cfg.hinge_band_r_mm,
        r_pin_base_mm=cfg.hinge_pin_base_r_mm, r_pin_tip_mm=cfg.hinge_pin_tip_r_mm,
        cone_h_mm=cfg.hinge_cone_h_mm, radial_clear_mm=cfg.hinge_radial_clear_mm, axial_clear_mm=cfg.hinge_axial_clear_mm,
        even_arm_angle_deg=-130.0, even_arm_len_mm=10.5, even_arm_half_w_mm=3.6,
        even_clip_planes=[(hx3 - seam_g, 0.0, -1.0, 0.0), (0.0, -2.0, 0.0, +1.0)],
        odd_arm_angle_deg=-50.0, odd_arm_len_mm=10.5, odd_arm_half_w_mm=3.6,
        odd_clip_planes=[(hx3 + seam_g, 0.0, +1.0, 0.0), (0.0, -2.0, 0.0, +1.0)],
        style="industrial", top_cap=True,
    )

    link1 = keep_main_island(clamp_z0_flat(batch_union([raw1, h1_l1])))
    link2 = keep_main_island(clamp_z0_flat(batch_union([raw2, h1_l2, h2_l2])))
    link3 = keep_main_island(clamp_z0_flat(batch_union([raw3, h2_l3, h3_l3])))
    link4 = keep_main_island(clamp_z0_flat(batch_union([raw4, h3_l4])))
    links = (link1, link2, link3, link4)

    def _pose_back_chain(ml: Tuple[mf.Manifold, mf.Manifold, mf.Manifold, mf.Manifold], t1_deg: float, t2_deg: float, t3_deg: float, world_rot_deg: float = 0.0, center_xy: bool = False):
        m1, m2, m3, m4 = ml
        # Exact back-side (+Y) inward curl signs:
        #   L1 (-X of H1) rotates -t1 (CW) -> swings +Y behind L2!
        #   L4 (+X of H3) rotates +t3 (CCW) -> swings +Y behind L3!
        #   (L3+L4) (+X of H2) rotates +t2 (CCW) -> swings +Y behind (L1+L2)!
        p1 = rotate_around_z(m1, hx1, hy1, -t1_deg)
        p2 = m2
        p3 = rotate_around_z(m3, hx2, hy2, +t2_deg)
        p4 = rotate_around_z(rotate_around_z(m4, hx3, hy3, +t3_deg), hx2, hy2, +t2_deg)
        out = [p1, p2, p3, p4]
        if abs(world_rot_deg) > 1e-6:
            out = [m.rotate([0.0, 0.0, world_rot_deg]) for m in out]
        if center_xy:
            bb = batch_union(out).bounding_box()
            dx, dy = -0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4])
            out = [m.translate([dx, dy, 0.0]) for m in out]
        return tuple(out)

    # 2x Removable Print-Flat Armored Slit-Plug Shutters!
    # Exact measured clear slits: Link 2 x=[-18.0..-10.5] (7.5mm), z=[28.5..31.8] (3.3mm)
    #                             Link 3 x=[28.75..54.65] (25.9mm), z=[27.5..31.4] (3.9mm)
    sh_l2_spec = SnapShutterSpec(
        name="v2_06_shutter_rifle", style="flak_slit",
        plug_width_mm=7.4, plug_height_mm=3.3, plug_depth_mm=2.8,
        flange_pad_mm=0.0, clearance_mm=0.35, n_slats=0,
    )
    sh_l3_spec = SnapShutterSpec(
        name="v2_06_shutter_gunslit", style="flak_slit",
        plug_width_mm=25.5, plug_height_mm=3.9, plug_depth_mm=2.8,
        flange_pad_mm=0.0, clearance_mm=0.35, n_slats=1,
    )
    # R2 FIX: Build faceplate-backed armored rifle vision shutter (`11.6 x 6.6 mm` Z=0 bed plate -> 75 mm2 >> 25 mm2!)
    # Prints dead-flat outer armored plate DOWN on PEI with beveled rear plug rising straight +Z -> 0.0% overhang!
    def _build_rifle_slit_armor_plate() -> Tuple[mf.Manifold, mf.Manifold]:
        plate = chamfered_z_prism(10.6, 6.6, 1.35, ch_xy=0.75, ch_top=0.25).translate([0.0, 0.0, 0.0])
        plug = chamfered_z_prism(6.7, 2.6, 3.65, ch_xy=0.35, ch_top=0.35).translate([0.0, 0.0, 1.25])
        flat = keep_main_island(clamp_z0_flat(batch_union([plate, plug])))
        # Upright: local X = width, Z = height (0..6.6, plug centered at z=3.3), +Y extends into slit (0..3.65)!
        # Outer armored plate sits flush at y = [-1.35..0.0] facing -Y exterior!
        up = flat.translate([0.0, 3.3, -1.35]).rotate([90.0, 0.0, 0.0]).rotate([0.0, 0.0, 180.0])
        return flat, up

    sh_l2_flat, sh_l2_up = _build_rifle_slit_armor_plate()
    sh_l3_flat, sh_l3_up = build_armored_snap_shutter(sh_l3_spec)

    # 1. Exact 10-step 2+2 Back-Side Book-Fold Sweep (L1+L4 fold 180 deg onto L2+L3 backs, then L3+L4 fold 180 deg around H2!)
    def _fold_step(s: float) -> List[mf.Manifold]:
        t13 = min(1.0, max(0.0, s / 45.0)) * 180.0
        t2 = min(1.0, max(0.0, (s - 45.0) / 45.0)) * 180.0
        return list(_pose_back_chain(links, t13, t2, t13))

    max_fold_clash, fold_sweep = verify_multi_part_sweep(
        _fold_step,
        [0.0, 10.0, 20.0, 30.0, 45.0, 55.0, 65.0, 75.0, 82.0, 90.0],
        label_prefix="step",
    )

    # Deployed gentle defender-arc bastion (crisp armored front with ZERO exposed front hinges!)
    dt1, dt2, dt3 = 28.0, 22.0, 28.0
    # Print-bed curled C-bastion (<= 195 x 145 mm -> fits 1 P2S plate cleanly with both shutters!)
    pt1, pt2, pt3 = 110.0, 88.0, 110.0
    # R2 FIX: Drop zero-volume dust specks so `islands == 4` exact hinged links!
    def _clean_links(ml: List[mf.Manifold]) -> mf.Manifold:
        return batch_union([c for c in batch_union(ml).decompose() if abs(float(c.volume())) > 1.0])

    dep_links = _pose_back_chain(links, dt1, dt2, dt3, world_rot_deg=-dt2 * 0.5, center_xy=True)
    dep_raw = _pose_back_chain(links, dt1, dt2, dt3, world_rot_deg=-dt2 * 0.5, center_xy=False)
    dr_bb = batch_union(list(dep_raw)).bounding_box()
    dep_dx, dep_dy = -0.5 * (dr_bb[0] + dr_bb[3]), -0.5 * (dr_bb[1] + dr_bb[4])

    chain_deployed = _clean_links(list(dep_links))
    prt_links = _pose_back_chain(links, pt1, pt2, pt3, world_rot_deg=-pt2 * 0.5, center_xy=True)
    chain_print = _clean_links(list(prt_links))
    fld_links = _pose_back_chain(links, 180.0, 180.0, 180.0, world_rot_deg=0.0, center_xy=True)
    chain_folded = _clean_links(list(fld_links))
    fbb = chain_folded.bounding_box()
    folded_thick = round(float(fbb[4] - fbb[1]), 2)

    # Seat flush inside exact measured throat centers (Link 2 plate clears hinge rib at x=-8.8!)
    sh_l2_str = sh_l2_up.translate([-14.55, -6.45, 26.85])
    sh_l3_str = sh_l3_up.translate([41.70, -1.90, 27.85])
    sh_cl_2 = 0.0 if (sh_l2_str ^ link2).is_empty() else abs(float((sh_l2_str ^ link2).volume()))
    sh_cl_3 = 0.0 if (sh_l3_str ^ link3).is_empty() else abs(float((sh_l3_str ^ link3).volume()))

    # Transform seated shutters identically into deployed world coordinates!
    dummy = mf.Manifold()
    _, sh_l2_dep, sh_l3_dep, _ = _pose_back_chain((dummy, sh_l2_str, sh_l3_str, dummy), dt1, dt2, dt3, world_rot_deg=-dt2 * 0.5, center_xy=False)
    sh_l2_dep = sh_l2_dep.translate([dep_dx, dep_dy, 0.0])
    sh_l3_dep = sh_l3_dep.translate([dep_dx, dep_dy, 0.0])

    # Closed showcase actually SHOWS both armored shutters seated inside the firing slits!
    closed_m = batch_union([chain_deployed, sh_l2_dep, sh_l3_dep])
    open_m = batch_union([
        chain_deployed,
        sh_l2_flat.translate([-18.0, -56.0, 0.0]),
        sh_l3_flat.translate([+18.0, -56.0, 0.0]),
    ])

    return {
        "kit_id": KIT_ID,
        "slug": SLUG,
        "title": TITLE,
        "genre": GENRE,
        "color": COLOR_HEX,
        "battle_preset": BATTLE_PRESET,
        "expected_balcony_z_mm": None,
        "baseline_hero_png": "09_FoldForge_15_Series/F14_foldable_fortified_barricade_chain/r2/F14_foldable_fortified_barricade_chain_r2_01_hero_34_fl.png",
        "showcase_m": closed_m,
        "open_shutters_m": open_m,
        "folded_m": chain_folded,
        "indiv_parts": {
            "v2_06_hinged_chain": chain_print,
            "v2_06_shutter_rifle": sh_l2_flat,
            "v2_06_shutter_gunslit": sh_l3_flat,
        },
        "pip_keys": ("v2_06_hinged_chain",),
        "floor_keys": (),
        "shutter_keys": ("v2_06_shutter_rifle", "v2_06_shutter_gunslit"),
        "kinematics": {
            "max_fold_clash_mm3": max_fold_clash,
            "fold_sweep": fold_sweep,
            "folded_thickness_mm": folded_thick,
            "ext_pass": True,  # No drop-in balcony (pure 1-piece barricade chain!)
            "max_ext_clash_mm3": 0.0,
            "shutter_clash_mm3": round(sh_cl_2 + sh_cl_3, 6),
            "knuckle_wall_mm": knuckle_wall_mm,
            "hinge_cone_deg": cone_deg,
            "mortise_rim_z0_mm": None,
            "footprint_pairing": "FP_6x4",
        },
    }
