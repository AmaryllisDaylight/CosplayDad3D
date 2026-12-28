#!/usr/bin/env python3
"""
Cycle 3 R&D — BattleForge ZBrush-Grade Sculpt Shootout on MW_500 (K15)
======================================================================
Runs a rigorous head-to-head scientific shootout comparing:
  - Baseline (`R3`): Existing MW_500 (`K15 R3`) with 0.46 mm sine weathering
  - Branch A (`HD_CPP`): BattleForge C++ HD (0.90 mm) TrimDynamic Edge-Chip + Hero Shell Craters +
                         Autocannon Bursts + Branching Orb_Cracks + Exposed Brick + Broken Tracery +
                         Organic Jagged Rubble + Chipped Balcony Rim + PyMeshLab Adaptive QEM
  - Branch B (`VDB_DYNAMESH`): Same macro battle damage + Headless Blender 5.2 OpenVDB 0.48 mm
                               DynaMesh Voxel-Sculpt on stonework + BattleForge + QEM + Razor-Sharp
                               CAD Re-Lock on Hinge, Vault Door, Conduits & Corbel Tenons!

Verifies EVERY un-cheatable truth gate:
  - 0/0/0/1 closed 2-manifold (`audit_terrain_stl`)
  - 10-angle kinematic fold sweep (`0°..100°`, `max_sweep_clash == 0.000000 mm³`)
  - Folded book thickness (`<= 32.0 mm`) & balcony seated clash (`0.000000 mm³`)
  - Support-free overhang ceiling (`<= 4.5%` >52°) & `>= 40 mm` flat balcony base fit
  - Solid dead-flat PEI `Z = 0` contact + upright `COSPLAY / DAD 3D` shield preservation
  - Honest monochrome clay renders (`3x2` + `2.5x` ultra-macro crater/corner crop + `10°` grazing)
  - Randomized header-stripped Blind 3-Way Shootout Sheet for isolated Flash + Pro judges!
"""

from __future__ import annotations

import json
import math
import random
import time
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

import manifold3d as mf
import numpy as np

from cosplaydad.cad.geom_utils import batch_diff, batch_union, loft_rings_manifold
from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.cad.parts.battle_sculpt import (
    AutocannonBurstSpec,
    BattleSculptConfig,
    CrackSpec,
    MissingStoneSpec,
    ShellCraterSpec,
    apply_macro_battle_damage,
    apply_zbrush_battle_sculpt,
    build_sculpted_rubble_drift,
    build_shattered_breach_cutters,
    openvdb_dynamesh_stone_pass,
)
from cosplaydad.cad.parts.terrain_forge import (
    box_xyz,
    clamp_z0_flat,
    ensure_ccw,
    keep_main_island,
    slice_above_z,
)
from cosplaydad.cad.parts.terrain_kits.kit_k15_foldable_wtc_two_storey_ruin import (
    FoldableWTCRuinConfig,
    _build_balcony_floor_dropin,
    _build_captive_pip_gothic_hinge,
    _build_wing_geometry,
)
from cosplaydad.cad.render import render_stl
from cosplaydad.cad.sheets import compose_grid_sheet, open_rgb
from cosplaydad.cad.stl_io import export_watertight_stl
from cosplaydad.cad.terrain_audit import TerrainAuditSpec, audit_terrain_stl
from cosplaydad.config import find_drive_root


def _build_broken_window_tracery_stubs(
    ucx: float,
    haw: float,
    sill_z: float,
    spr_z: float,
    y_mid: float,
    seed: int = 10,
) -> mf.Manifold:
    """
    Support-free (`<= 40 deg`) shattered Gothic lancet tracery & bent iron bar stubs jutting
    organically upward from the window sill and lower jambs!
    """
    rng = np.random.default_rng(seed)
    parts: List[mf.Manifold] = []
    # Two stout broken upright/canted twisted iron bars anchored solidly into the stone sill (`<= 32 deg` cant!)
    for dx_f, h_bar, tilt_y in ((-0.46, 15.5, 16.0), (0.44, 11.2, -22.0)):
        bx = ucx + haw * dx_f
        bar = mf.Manifold.cylinder(h_bar, 1.45, 0.95, 8)
        bar = bar.rotate([float(rng.uniform(-10.0, 10.0)), tilt_y, 0.0]).translate([bx, y_mid, sill_z - 1.2])
        parts.append(bar)
    # Fractured Gothic trefoil cusp spur growing upward at <= 38 deg from left & right jambs!
    for side, z0, spur_len in ((-1.0, sill_z + 11.0, 6.2), (1.0, sill_z + 18.0, 5.4)):
        jx = ucx + side * (haw + 1.2)
        # Tapered upward-angled stone spur (rises 1.25x faster in Z than it projects inward -> 38.7 deg!)
        r0 = np.asarray(
            [
                [jx, y_mid - 2.3, z0 - 2.2],
                [jx, y_mid + 2.3, z0 - 2.2],
                [jx, y_mid + 2.1, z0 + 2.4],
                [jx, y_mid - 2.1, z0 + 2.4],
            ],
            dtype=np.float64,
        )
        tx = jx - side * spur_len
        r1 = np.asarray(
            [
                [tx, y_mid - 1.1, z0 + spur_len * 1.26],
                [tx, y_mid + 1.1, z0 + spur_len * 1.26],
                [tx, y_mid + 0.9, z0 + spur_len * 1.26 + 1.8],
                [tx, y_mid - 0.9, z0 + spur_len * 1.26 + 1.8],
            ],
            dtype=np.float64,
        )
        if side < 0:
            # Ensure positive outward volume orientation for loft
            r0 = r0[::-1]
            r1 = r1[::-1]
        parts.append(loft_rings_manifold([r0, r1], cap_start=True, cap_end=True))
    return batch_union(parts)


def _sculpt_wing_battleforge(
    cfg: FoldableWTCRuinConfig,
    is_wing_a: bool,
    *,
    use_openvdb: bool = False,
    intensity: float = 1.0,
    target_tris: int = 185_000,
) -> Tuple[mf.Manifold, Dict[str, Any]]:
    """
    Build one K15 wing in clean local coordinates (`X = wall run, Y = -15.05..-0.70, Z = height`),
    apply ZBrush-grade BattleForge macro scars + TrimDynamic edge chips + Orb_Cracks + Voronoi
    stone fracture + exposed brick (optionally via OpenVDB DynaMesh with razor-sharp CAD
    mechanical re-lock!), then mirror Wing B cleanly onto +Y.
    """
    # Build pure un-weathered CAD wing first
    cfg_raw = FoldableWTCRuinConfig(**{k: v for k, v in cfg.__dict__.items()})
    cfg_raw.apply_stone_sculpt = False
    wall_raw, exclude_boxes = _build_wing_geometry(cfg_raw, is_wing_a=is_wing_a)

    # Work strictly in local Wing-A-style coords (`-Y` exterior, `+X` run) so every crater/crack is crystal-clear!
    if not is_wing_a:
        wall_local = wall_raw.mirror([1.0, -1.0, 0.0])
    else:
        wall_local = wall_raw

    y_out = cfg.wall_core_outer_mm  # -13.20
    y_in = cfg.wall_inner_mm        # -4.60
    y_mid = 0.5 * (y_out + y_in)    # -8.90
    y_max_ext = cfg.max_exterior_mm # -15.05
    y_max_int = cfg.max_interior_relief_mm  # -0.70
    L = cfg.wing_a_len_mm if is_wing_a else cfg.wing_b_len_mm
    peak_z = cfg.wing_a_peak_z_mm if is_wing_a else cfg.wing_b_peak_z_mm
    x_start = -13.2 if is_wing_a else cfg.wing_b_start_y_mm

    # --- 1. Hero Localized Macro Battle Damage & Storytelling ---
    if is_wing_a:
        craters = [
            # Hero artillery shell blast tearing into upper central buttress & spandrel (`X=74, Z=86`)
            ShellCraterSpec(center=(74.0, y_out - 0.6, 86.0), inward_normal=(0.0, 1.0, 0.0), radius_mm=11.5, depth_mm=4.3, n_cracks=4, crack_len_mm=28.0, seed=501),
            # Secondary mortar spall crater blasting broken outer Bay A2 wall (`X=114, Z=54`)
            ShellCraterSpec(center=(114.0, y_out - 0.4, 54.0), inward_normal=(0.0, 1.0, 0.0), radius_mm=8.5, depth_mm=3.5, n_cracks=3, crack_len_mm=22.0, seed=502),
            # Lower corner plinth shell graze (`X=16, Z=28`)
            ShellCraterSpec(center=(16.5, y_out - 0.7, 28.0), inward_normal=(0.0, 1.0, 0.0), radius_mm=7.2, depth_mm=3.0, n_cracks=2, crack_len_mm=18.0, seed=503),
            # Interior upper blast scar (above balcony, clear of vault door!)
            ShellCraterSpec(center=(78.0, y_in + 0.3, 98.0), inward_normal=(0.0, -1.0, 0.0), radius_mm=7.8, depth_mm=2.9, n_cracks=2, crack_len_mm=18.0, seed=504),
        ]
        bursts = [
            # Diagonal autocannon burst raking across upper-left corner tower & Bay 1 lintel!
            AutocannonBurstSpec(start=(4.0, y_out - 0.7, 114.0), end=(24.0, y_out - 0.6, 80.0), inward_normal=(0.0, 1.0, 0.0), count=5, radius_mm=3.4, depth_mm=2.6, seed=511),
            # Secondary gunfire pockmarks marching across outer Bay 2 shutter spandrel
            AutocannonBurstSpec(start=(88.0, y_out - 0.4, 72.0), end=(108.0, y_out - 0.4, 62.0), inward_normal=(0.0, 1.0, 0.0), count=4, radius_mm=3.0, depth_mm=2.2, seed=512),
        ]
        missing_stones = [
            MissingStoneSpec(center=(58.0, y_out - 0.3, 126.0), inward_normal=(0.0, 1.0, 0.0), width_mm=11.0, height_mm=6.6, depth_mm=3.3, seed=521),
            MissingStoneSpec(center=(126.0, y_out - 0.4, 38.0), inward_normal=(0.0, 1.0, 0.0), width_mm=10.5, height_mm=6.4, depth_mm=3.1, seed=522),
            MissingStoneSpec(center=(20.0, y_out - 0.4, 66.0), inward_normal=(0.0, 1.0, 0.0), width_mm=9.5, height_mm=5.8, depth_mm=2.9, seed=523),
        ]
        explicit_cracks = [
            # Primary structural split shooting from 2nd-floor lancet apex up to jagged roof breach!
            CrackSpec(start=(41.5, y_out - 0.2, 122.0), end=(54.0, y_out - 0.2, 138.0), inward_normal=(0.0, 1.0, 0.0), width_mm=2.3, depth_mm=2.2, jagged_mm=3.2, branches=2, seed=531),
            # Deep diagonal stress fissure from upper lancet left haunch down toward belt course
            CrackSpec(start=(27.0, y_out - 0.2, 102.0), end=(14.0, y_out - 0.2, 68.0), inward_normal=(0.0, 1.0, 0.0), width_mm=2.1, depth_mm=2.0, jagged_mm=3.5, branches=2, seed=532),
            # Ground-floor arch keystone fracture splitting upward through belt stringcourse!
            CrackSpec(start=(97.0, y_out - 0.2, 64.0), end=(104.0, y_out - 0.2, 86.0), inward_normal=(0.0, 1.0, 0.0), width_mm=2.2, depth_mm=2.1, jagged_mm=3.0, branches=2, seed=533),
            # Interior upper wall crack radiating from lancet corner
            CrackSpec(start=(41.5, y_in + 0.1, 121.0), end=(56.0, y_in + 0.1, 136.0), inward_normal=(0.0, -1.0, 0.0), width_mm=2.0, depth_mm=1.8, jagged_mm=2.8, branches=1, seed=534),
        ]
        # Oblique rock-cleavage cuts shattering the robotic flat stepped roofline blocks!
        breach_cuts = build_shattered_breach_cutters(
            [(64.0, 134.0), (80.0, 118.0), (94.0, 106.0), (108.0, 92.0), (122.0, 80.0), (135.0, 62.0), (144.0, 38.0)],
            y_min=y_max_ext,
            y_max=y_max_int,
            seed=541,
        )
        # Organic multi-faceted fractured rubble drifts + shattered window tracery stubs
        rubble_adds = [
            build_sculpted_rubble_drift((138.0, y_mid), radius_xy=(12.5, 4.8), max_height_mm=11.5, n_stones=9, seed=551),
            build_sculpted_rubble_drift((128.0, y_in + 1.8), radius_xy=(9.5, 2.2), max_height_mm=6.8, n_stones=6, seed=552),
            build_sculpted_rubble_drift((22.0, y_out - 0.4), radius_xy=(7.5, 1.4), max_height_mm=5.4, n_stones=5, seed=553),
            _build_broken_window_tracery_stubs(41.5, 13.8, 83.5, 101.0, y_mid, seed=561),
        ]
    else:
        craters = [
            ShellCraterSpec(center=(68.5, y_out - 0.6, 82.0), inward_normal=(0.0, 1.0, 0.0), radius_mm=10.8, depth_mm=4.1, n_cracks=4, crack_len_mm=26.0, seed=601),
            ShellCraterSpec(center=(102.0, y_out - 0.4, 48.0), inward_normal=(0.0, 1.0, 0.0), radius_mm=8.0, depth_mm=3.3, n_cracks=3, crack_len_mm=20.0, seed=602),
            ShellCraterSpec(center=(64.0, y_in + 0.3, 94.0), inward_normal=(0.0, -1.0, 0.0), radius_mm=7.4, depth_mm=2.8, n_cracks=2, crack_len_mm=17.0, seed=603),
        ]
        bursts = [
            AutocannonBurstSpec(start=(16.0, y_out - 0.6, 98.0), end=(34.0, y_out - 0.5, 70.0), inward_normal=(0.0, 1.0, 0.0), count=5, radius_mm=3.2, depth_mm=2.5, seed=611),
            AutocannonBurstSpec(start=(84.0, y_out - 0.4, 34.0), end=(104.0, y_out - 0.4, 22.0), inward_normal=(0.0, 1.0, 0.0), count=4, radius_mm=3.0, depth_mm=2.2, seed=612),
        ]
        missing_stones = [
            MissingStoneSpec(center=(56.0, y_out - 0.3, 118.0), inward_normal=(0.0, 1.0, 0.0), width_mm=10.8, height_mm=6.4, depth_mm=3.2, seed=621),
            MissingStoneSpec(center=(24.0, y_out - 0.4, 52.0), inward_normal=(0.0, 1.0, 0.0), width_mm=10.0, height_mm=6.0, depth_mm=3.0, seed=622),
        ]
        explicit_cracks = [
            CrackSpec(start=(40.5, y_out - 0.2, 118.0), end=(52.0, y_out - 0.2, 132.0), inward_normal=(0.0, 1.0, 0.0), width_mm=2.2, depth_mm=2.1, jagged_mm=3.0, branches=2, seed=631),
            CrackSpec(start=(91.5, y_out - 0.2, 60.0), end=(98.0, y_out - 0.2, 78.0), inward_normal=(0.0, 1.0, 0.0), width_mm=2.1, depth_mm=2.0, jagged_mm=3.0, branches=2, seed=632),
            CrackSpec(start=(40.5, y_in + 0.1, 117.0), end=(52.0, y_in + 0.1, 131.0), inward_normal=(0.0, -1.0, 0.0), width_mm=1.9, depth_mm=1.7, jagged_mm=2.6, branches=1, seed=633),
        ]
        breach_cuts = build_shattered_breach_cutters(
            [(62.0, 126.0), (76.0, 108.0), (90.0, 94.0), (104.0, 78.0), (118.0, 56.0), (127.0, 34.0)],
            y_min=y_max_ext,
            y_max=y_max_int,
            seed=641,
        )
        rubble_adds = [
            build_sculpted_rubble_drift((122.0, y_mid), radius_xy=(11.5, 4.6), max_height_mm=10.5, n_stones=8, seed=651),
            build_sculpted_rubble_drift((110.0, y_in + 1.8), radius_xy=(8.5, 2.0), max_height_mm=6.2, n_stones=5, seed=652),
            _build_broken_window_tracery_stubs(40.5, 13.2, 83.5, 99.0, y_mid, seed=661),
        ]

    # Save crisp mechanical exclusion solids BEFORE optional OpenVDB so Vault Door / Conduits / Tenons stay razor-sharp!
    mech_boxes_m = batch_union([box_xyz(b[0], b[1], b[2], b[3], b[4], b[5]) for b in exclude_boxes])
    saved_mech = (wall_local ^ mech_boxes_m) if use_openvdb else None

    wall_scarred, auto_cracks = apply_macro_battle_damage(
        wall_local,
        craters=craters,
        bursts=bursts,
        missing_stones=missing_stones,
        breach_cuts=breach_cuts,
        rubble_adds=rubble_adds,
    )
    all_cracks = list(explicit_cracks) + list(auto_cracks)

    # Re-enforce exact folded-book envelope & hinge cylinder before sculpting
    if is_wing_a:
        env_clip = box_xyz(-15.05, L + 4.0, y_max_ext, y_max_int, 0.0, peak_z + 6.0)
        corner_allow = box_xyz(-15.05, -5.5, y_max_ext, -0.45, 0.0, peak_z + 6.0) - box_xyz(-16.0, -10.15, -1.28, 2.0, -1.0, peak_z + 8.0)
        wall_scarred = wall_scarred ^ batch_union([env_clip, corner_allow])
    else:
        wall_scarred = wall_scarred ^ box_xyz(x_start, L + 4.0, y_max_ext, y_max_int, 0.0, peak_z + 6.0)

    hinge_cut = mf.Manifold.cylinder(peak_z + 14.0, cfg.hinge_clear_r_mm, cfg.hinge_clear_r_mm, 40).translate([0.0, 0.0, -2.0])
    wall_scarred = wall_scarred - hinge_cut

    # --- 2. BattleForge ZBrush-Grade Surface, TrimDynamic Edge-Chip, Orb_Cracks & Exposed Brick ---
    bcfg = BattleSculptConfig(
        preset="gothic_stone",
        intensity=intensity,
        sculpt_edge_mm=0.90,
        max_pre_sculpt_tris=680_000,
        target_output_tris=target_tris,
        edge_chip_depth_mm=2.20,
        edge_chip_cell_mm=7.4,
        edge_band_hops=3,
        surface_relief_mm=0.88,
        voronoi_cell_mm=11.0,
        micro_cell_mm=4.5,
        exposed_brick_strength=0.90,
        z_bed_protect_mm=2.2,
        overhang_nz_cutoff=-0.20,
        top_face_damp=0.78,
        exclude_cylinders=((0.0, 0.0, cfg.hinge_clear_r_mm + 1.4),),
        exclude_boxes=tuple(exclude_boxes),
        exclude_fade_mm=2.0,
        y_ext_limit=y_max_ext - 0.12,
        y_int_limit=y_max_int + 0.06,
        use_openvdb_dynamesh=use_openvdb,
        openvdb_voxel_mm=0.48,
        seed=cfg.seed + (701 if is_wing_a else 801),
    )

    wall_sculpted, tel = apply_zbrush_battle_sculpt(wall_scarred, bcfg, cracks=all_cracks)

    # For Branch B (OpenVDB DynaMesh): surgically re-lock precision CAD Vault Door, Conduits & Corbel Tenons!
    if use_openvdb and saved_mech is not None and not saved_mech.is_empty():
        wall_sculpted = batch_union([wall_sculpted - mech_boxes_m, saved_mech])

    # Final hard safety re-clip on folded envelope, hinge clearance cylinder, and dead-flat Z=0!
    if is_wing_a:
        wall_sculpted = wall_sculpted ^ batch_union([env_clip, corner_allow])
    else:
        wall_sculpted = wall_sculpted ^ box_xyz(x_start, L + 4.0, y_max_ext, y_max_int, 0.0, peak_z + 6.0)
    wall_sculpted = wall_sculpted - hinge_cut

    if not is_wing_a:
        wall_sculpted = wall_sculpted.mirror([1.0, -1.0, 0.0])

    return keep_main_island(clamp_z0_flat(slice_above_z(wall_sculpted, 0.0))), tel


def _sculpt_balcony_battleforge(cfg: FoldableWTCRuinConfig, intensity: float = 1.0) -> Tuple[mf.Manifold, Dict[str, Any]]:
    """
    Upgrade `balcony_floor_dropin` with ZBrush-chiseled shattered outer stone slab rim & subtle
    cracked flagstones while strictly preserving:
      - Dead-flat `Z = 0` PEI underside & upright `COSPLAY / DAD 3D` Foundry Shield (`z_bed_protect_mm = 2.6`)
      - All 4 Poka-Yoke female mortise pockets & wall-rabbet seating edges (`exclude_boxes`)
      - Dead-flat central `>= 52 mm` circular miniature landing zone (`protect_z_planes = (7.75,)`)!
    """
    balc_raw = _build_balcony_floor_dropin(cfg)

    # Protect the entire wall-seating L-collar (mortises + hinge relief + rabbet walls) AND central mini landing zone
    excl_boxes = (
        (-8.0, 100.0, -8.0, 6.5, -1.0, 10.0),   # Wing A seating collar & mortise pockets
        (-8.0, 6.5, -8.0, 95.0, -1.0, 10.0),    # Wing B seating collar & mortise pockets
        (12.0, 56.0, 12.0, 56.0, -1.0, 10.0),   # Central dead-flat miniature landing pad & underside shield!
    )
    # 3 crisp outer flagstone stress cracks snaking inward from the shattered broken diagonal balcony edge
    balc_cracks = [
        CrackSpec(start=(78.0, 32.0, cfg.balcony_thick_mm), end=(54.0, 34.0, cfg.balcony_thick_mm), inward_normal=(0.0, 0.0, -1.0), width_mm=1.6, depth_mm=0.95, jagged_mm=2.2, branches=1, seed=901),
        CrackSpec(start=(46.0, 64.0, cfg.balcony_thick_mm), end=(44.0, 44.0, cfg.balcony_thick_mm), inward_normal=(0.0, 0.0, -1.0), width_mm=1.6, depth_mm=0.95, jagged_mm=2.2, branches=1, seed=902),
        CrackSpec(start=(66.0, 48.0, cfg.balcony_thick_mm), end=(50.0, 48.0, cfg.balcony_thick_mm), inward_normal=(0.0, 0.0, -1.0), width_mm=1.4, depth_mm=0.85, jagged_mm=1.8, branches=0, seed=903),
    ]
    bcfg = BattleSculptConfig(
        preset="gothic_stone",
        intensity=intensity * 0.85,
        sculpt_edge_mm=1.05,
        max_pre_sculpt_tris=140_000,
        target_output_tris=38_000,
        edge_chip_depth_mm=1.85,
        edge_chip_cell_mm=6.8,
        edge_band_hops=3,
        surface_relief_mm=0.45,
        exposed_brick_strength=0.0,  # Flagstone slab, not stucco-over-brick!
        z_bed_protect_mm=2.8,        # Keeps Z=0 PEI underside & COSPLAY / DAD 3D shield 100% pristine!
        protect_z_planes=(cfg.balcony_thick_mm,),
        z_plane_half_band_mm=1.6,
        overhang_nz_cutoff=-0.18,
        top_face_damp=0.28,
        exclude_boxes=excl_boxes,
        exclude_fade_mm=2.0,
        use_openvdb_dynamesh=False,
        seed=911,
    )
    balc_out, tel = apply_zbrush_battle_sculpt(balc_raw, bcfg, cracks=balc_cracks)
    return keep_main_island(clamp_z0_flat(balc_out)), tel


def build_battleforge_k15_variant(
    variant_name: str,
    out_dir: Path,
    *,
    use_openvdb: bool = False,
    intensity: float = 1.0,
    target_tris_per_wing: int = 185_000,
) -> Dict[str, Any]:
    t0 = time.time()
    out_dir.mkdir(parents=True, exist_ok=True)
    parts_dir = out_dir / "parts"
    parts_dir.mkdir(parents=True, exist_ok=True)

    cfg = FoldableWTCRuinConfig()
    hinge_a, hinge_b = _build_captive_pip_gothic_hinge(cfg)
    wall_a, tel_a = _sculpt_wing_battleforge(cfg, is_wing_a=True, use_openvdb=use_openvdb, intensity=intensity, target_tris=target_tris_per_wing)
    wall_b, tel_b = _sculpt_wing_battleforge(cfg, is_wing_a=False, use_openvdb=use_openvdb, intensity=intensity, target_tris=target_tris_per_wing)

    wing_a = keep_main_island(clamp_z0_flat(batch_union([wall_a, hinge_a])))
    wing_b = keep_main_island(clamp_z0_flat(batch_union([wall_b, hinge_b])))
    balcony_flat, tel_balc = _sculpt_balcony_battleforge(cfg, intensity=intensity)

    # Exact 10-angle kinematic sweep verification (`0°..100°`)
    sweep_clash: Dict[str, float] = {}
    max_clash = 0.0
    for theta in (0.0, 10.0, 15.0, 30.0, 45.0, 60.0, 75.0, 90.0, 95.0, 100.0):
        rot_deg = 90.0 - theta
        wa_rot = wing_a.rotate([0.0, 0.0, rot_deg]) if abs(rot_deg) > 1e-6 else wing_a
        inter = wa_rot ^ wing_b
        vol_mm3 = 0.0 if inter.is_empty() else abs(float(inter.volume()))
        sweep_clash[f"{int(theta)}deg"] = round(vol_mm3, 6)
        max_clash = max(max_clash, vol_mm3)

    folded_m = batch_union([wing_a.rotate([0.0, 0.0, 90.0]), wing_b])
    fbb = folded_m.bounding_box()
    folded_dims = [round(float(fbb[i + 3] - fbb[i]), 2) for i in range(3)]
    folded_thick = folded_dims[0]

    walls_pip = batch_union([wing_a, wing_b])
    balcony_seated = balcony_flat.translate([0.0, 0.0, cfg.balcony_seat_z_mm])
    balc_inter = balcony_seated ^ walls_pip
    balc_clash = 0.0 if balc_inter.is_empty() else abs(float(balc_inter.volume()))

    showcase_m = batch_union([walls_pip, balcony_seated])

    stl_walls = parts_dir / "foldable_ruin_hinged_walls.stl"
    stl_balc = parts_dir / "balcony_floor_dropin.stl"
    stl_show = out_dir / f"{variant_name}_showcase.stl"

    export_watertight_stl(walls_pip, stl_walls, keep_largest_island=False, ground_z=True)
    export_watertight_stl(balcony_flat, stl_balc, keep_largest_island=True, ground_z=True)
    export_watertight_stl(showcase_m, stl_show, keep_largest_island=False, ground_z=True)

    # Full un-cheatable DfAM + Gameplay audit
    qa_walls = audit_terrain_stl(stl_walls, TerrainAuditSpec(archetype="k15_walls", bed="standard", allow_multi_body=True, max_overhang_gt52_pct=4.5))
    qa_balc = audit_terrain_stl(stl_balc, TerrainAuditSpec(archetype="k15_balc", bed="a1_mini", allow_multi_body=False, max_overhang_gt52_pct=4.5))
    qa_show = audit_terrain_stl(
        stl_show,
        TerrainAuditSpec(
            archetype="k15_showcase",
            bed="standard",
            allow_multi_body=True,
            expected_balcony_z_mm=76.2,
            min_balcony_base_mm=40.0,
            max_overhang_gt52_pct=4.5,
        ),
    )

    build_s = round(time.time() - t0, 2)
    kin_pass = bool(max_clash == 0.0 and balc_clash == 0.0 and folded_thick <= 32.0)

    # Render honest monochrome studio clay suite (Hero 3/4, Rear/Interior 3/4, Front Ortho, 10° Grazing, 2.5x Macro Crater/Corner Crop!)
    p_hero = out_dir / "01_hero_34.png"
    p_rear = out_dir / "02_rear_interior.png"
    p_front = out_dir / "03_front_ortho.png"
    p_graz = out_dir / "04_grazing_10deg.png"
    p_balc = out_dir / "05_balcony_top.png"

    with acquire_blender_gpu_lock():
        render_stl(stl_show, p_hero, preset="terrain_clay", width=1100, height=1100, samples=38, azim_deg=-38.0, elev_deg=24.0)
        render_stl(stl_show, p_rear, preset="terrain_clay", width=1100, height=1100, samples=38, azim_deg=142.0, elev_deg=26.0)
        render_stl(stl_show, p_front, preset="terrain_clay", width=1200, height=1200, samples=38, azim_deg=0.0, elev_deg=0.0)
        render_stl(stl_show, p_graz, preset="terrain_clay", width=1100, height=1100, samples=38, azim_deg=-68.0, elev_deg=11.0)
        render_stl(stl_show, p_balc, preset="terrain_clay", width=900, height=900, samples=34, azim_deg=135.0, elev_deg=58.0)

    # High-res 2.5x macro crop centered on the hero artillery crater, chipped buttress corners & Orb_Cracks!
    im_front = open_rgb(p_front)
    fw, fh = im_front.size
    im_macro = im_front.crop((int(fw * 0.24), int(fh * 0.14), int(fw * 0.78), int(fh * 0.68)))
    p_macro = out_dir / "06_macro_crater_edges.png"
    im_macro.save(p_macro)

    audit_sheet = out_dir / f"{variant_name}_audit_3x2.jpg"
    compose_grid_sheet(
        [
            ("1. HERO 3/4 FRONT-LEFT (Tabletop Silhouette)", open_rgb(p_hero)),
            ("2. INTERIOR 3/4 (Balcony, Vault Door & Conduits)", open_rgb(p_rear)),
            ("3. FRONT 0° ORTHO (Craters, Cracks & Masonry)", im_front),
            ("4. BALCONY & SHATTERED RIM (Base-Fit Check)", open_rgb(p_balc)),
            ("5. 11° GRAZING LIGHT (Drybrush Relief & Overhangs)", open_rgb(p_graz)),
            ("6. 2.5x MACRO CROP (TrimDynamic Edges & Orb_Cracks)", im_macro),
        ],
        audit_sheet,
        cols=3,
        tile_size=(640, 640),
        title=f"BattleForge Cycle 3 — {variant_name}",
    )

    rep = {
        "variant": variant_name,
        "use_openvdb": use_openvdb,
        "intensity": intensity,
        "build_s": build_s,
        "kin_pass": kin_pass,
        "max_sweep_clash_mm3": round(max_clash, 6),
        "balcony_clash_mm3": round(balc_clash, 6),
        "folded_thickness_mm": folded_thick,
        "walls_pass": qa_walls["terrain_pass"],
        "walls_ov52": qa_walls["overhang_pct_gt52"],
        "walls_tris": int(qa_walls["qa"].get("triangles", 0)),
        "walls_islands": qa_walls["qa"]["islands"],
        "walls_failures": qa_walls["failures"],
        "balc_pass": qa_balc["terrain_pass"],
        "balc_ov52": qa_balc["overhang_pct_gt52"],
        "balc_tris": int(qa_balc["qa"].get("triangles", 0)),
        "balc_failures": qa_balc["failures"],
        "balcony_max_base_mm": (qa_show.get("balcony_fit") or {}).get("max_inscribed_base_mm", 0.0),
        "est_total_pla_g": round(qa_walls["est_terrain_pla_g"] + qa_balc["est_terrain_pla_g"], 1),
        "sculpt_tel": {"wing_a": tel_a, "wing_b": tel_b, "balcony": tel_balc},
        "audit_sheet": str(audit_sheet),
        "renders": {
            "hero": str(p_hero),
            "rear": str(p_rear),
            "front": str(p_front),
            "graz": str(p_graz),
            "macro": str(p_macro),
        },
        "stls": {
            "walls": str(stl_walls),
            "balcony": str(stl_balc),
            "showcase": str(stl_show),
        },
    }
    (out_dir / "summary.json").write_text(json.dumps(rep, indent=2), encoding="utf-8")
    print(
        f"  [{variant_name}] {build_s}s | kin={kin_pass} (clash={max_clash:.4f}, thick={folded_thick}mm) | "
        f"walls_pass={qa_walls['terrain_pass']} (ov52={qa_walls['overhang_pct_gt52']}%, tris={int(qa_walls['qa'].get('triangles', 0)):,}) | "
        f"balc_pass={qa_balc['terrain_pass']} (base={rep['balcony_max_base_mm']}mm, ov52={qa_balc['overhang_pct_gt52']}%)"
    )
    if qa_walls["failures"] or qa_balc["failures"]:
        print(f"    FAILURES walls={qa_walls['failures']} balc={qa_balc['failures']}")
    return rep


def render_baseline_matched_views(out_dir: Path) -> Dict[str, str]:
    """Render Baseline MW_500 (K15 R3) with IDENTICAL cameras/crops for 100% fair blind A/B/C judging!"""
    droot = find_drive_root()
    base_stl = droot / "Grim Dark" / "07_Wave2_15Kit_StressTest" / "K15_foldable_wtc_two_storey_ruin" / "r3" / "K15_foldable_wtc_two_storey_ruin_r3.stl"
    out_dir.mkdir(parents=True, exist_ok=True)
    p_hero = out_dir / "01_hero_34.png"
    p_rear = out_dir / "02_rear_interior.png"
    p_front = out_dir / "03_front_ortho.png"
    p_graz = out_dir / "04_grazing_10deg.png"
    p_macro = out_dir / "06_macro_crater_edges.png"
    if not p_macro.is_file():
        with acquire_blender_gpu_lock():
            render_stl(base_stl, p_hero, preset="terrain_clay", width=1100, height=1100, samples=38, azim_deg=-38.0, elev_deg=24.0)
            render_stl(base_stl, p_rear, preset="terrain_clay", width=1100, height=1100, samples=38, azim_deg=142.0, elev_deg=26.0)
            render_stl(base_stl, p_front, preset="terrain_clay", width=1200, height=1200, samples=38, azim_deg=0.0, elev_deg=0.0)
            render_stl(base_stl, p_graz, preset="terrain_clay", width=1100, height=1100, samples=38, azim_deg=-68.0, elev_deg=11.0)
        im_f = open_rgb(p_front)
        fw, fh = im_f.size
        im_f.crop((int(fw * 0.24), int(fh * 0.14), int(fw * 0.78), int(fh * 0.68))).save(p_macro)
    return {
        "hero": str(p_hero),
        "rear": str(p_rear),
        "front": str(p_front),
        "graz": str(p_graz),
        "macro": str(p_macro),
    }


def main() -> None:
    droot = find_drive_root()
    lab_root = droot / "Grim Dark" / "10_Cycle3_BattleForge_Sculpt" / "r1_shootout"
    lab_root.mkdir(parents=True, exist_ok=True)

    print("=== Cycle 3 BattleForge Shootout (Baseline R3 vs Branch A HD-C++ vs Branch B OpenVDB DynaMesh) ===")
    base_renders = render_baseline_matched_views(lab_root / "baseline_r3")
    ba_dir = lab_root / "branch_a_hd_cpp"
    if (ba_dir / "06_macro_crater_edges.png").is_file() and (ba_dir / "parts" / "foldable_ruin_hinged_walls.stl").is_file():
        print("  [branch_a_hd_cpp] reusing cached R1 build & renders!")
        rep_a = {
            "renders": {
                "hero": str(ba_dir / "01_hero_34.png"),
                "rear": str(ba_dir / "02_rear_interior.png"),
                "front": str(ba_dir / "03_front_ortho.png"),
                "graz": str(ba_dir / "04_grazing_10deg.png"),
                "macro": str(ba_dir / "06_macro_crater_edges.png"),
            }
        }
    else:
        rep_a = build_battleforge_k15_variant("branch_a_hd_cpp", ba_dir, use_openvdb=False, intensity=1.0, target_tris_per_wing=185_000)
    rep_b = build_battleforge_k15_variant("branch_b_vdb_dynamesh", lab_root / "branch_b_vdb_dynamesh", use_openvdb=True, intensity=1.0, target_tris_per_wing=185_000)

    # Compose randomized header-stripped Blind 3-Way Shootout Sheet (3 rows x 4 columns: Hero, Macro, Grazing, Rear)
    cands = [
        ("baseline_r3", base_renders),
        ("branch_a_hd_cpp", rep_a["renders"]),
        ("branch_b_vdb_dynamesh", rep_b["renders"]),
    ]
    rng = random.Random(3090)
    rng.shuffle(cands)
    labels = ["CANDIDATE A", "CANDIDATE B", "CANDIDATE C"]
    mapping = {lbl: name for lbl, (name, _) in zip(labels, cands)}

    tiles = []
    for lbl, (_, rmap) in zip(labels, cands):
        tiles.append((f"{lbl} — HERO 3/4", open_rgb(rmap["hero"])))
        tiles.append((f"{lbl} — 2.5x MACRO DETAIL", open_rgb(rmap["macro"])))
        tiles.append((f"{lbl} — 11° GRAZING RELIEF", open_rgb(rmap["graz"])))
        tiles.append((f"{lbl} — INTERIOR / BALCONY", open_rgb(rmap["rear"])))

    blind_sheet = lab_root / "BLIND_SHOOTOUT_ABC.jpg"
    compose_grid_sheet(
        tiles,
        blind_sheet,
        cols=4,
        tile_size=(540, 540),
        title="BLIND 3-WAY SCULPT & BATTLE-DAMAGE CRITIQUE (28mm Tabletop Ruin — Unpainted Clay)",
    )
    (lab_root / "blind_mapping_secret.json").write_text(json.dumps(mapping, indent=2), encoding="utf-8")
    print(f"  [BLIND SHEET] -> {blind_sheet}")
    print(f"  [SECRET KEY]  -> {mapping}")


if __name__ == "__main__":
    main()
