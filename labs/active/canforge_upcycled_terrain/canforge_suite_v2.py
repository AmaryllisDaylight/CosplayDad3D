#!/usr/bin/env python3
"""
CanForge V2 Textured 10-Piece Upcycled Terrain Suite (`CF01`–`CF10`)
(`labs/active/canforge_upcycled_terrain/canforge_suite_v2.py`)
===================================================================
Rolls the graduated 2-Stream Industrial Surface Craft Standard
(`cosplaydad.cad.parts.industrial_surface_craft` + `cosplaydad.cad.parts.canforge_primitives`)
across ALL 10 CanForge pieces (`CF01`–`CF10`):

  - Concrete Masonry + Welded Steel (`board_formed_concrete`, 0.23–0.24 mm, intensity 0.98–1.05):
      CF01 (Coke Silo Plinth), CF02 (Coke Command Bastion Crown), CF03 (Pringles Gatehouse Plinth),
      CF04 (Pringles Flak-Sponson Bastion Crown), CF07 (Twin-Can Horizontal Boiler Cradle)
  - Cast/Rolled Steel Armor + Crisp Welded Hardware (`cast_steel_armor`, 0.19–0.21 mm, intensity 0.44–0.46):
      CF05 (Coke Sniper Balcony Girdle), CF06 (Pringles Exo-Truss Walk-Ring Sleeve),
      CF08 (Universal Spanned Truss Catwalk Bridge), CF09 (Curved-Saddle Airlock & Ladder Rig),
      CF10 (Top-Glue Reactor Pressure Dome Cupola)

Every piece keeps precision mating bores (`Ø66.9` / `Ø76.9` + 12 crush-ribs), `Ø6.3` magnet pockets,
CanLock dock ports, stanchion guardrails, 28–36-seg pipes/handwheels/gauges, washered hex bolts,
scalloped weld beads, and staggered checkerplate lozenges in crisp Stream 2 (ZERO VDB blur!).
"""

from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import manifold3d as mf
import numpy as np

from cosplaydad.cad import pack_3mf, plate_audit
from cosplaydad.cad.geom_utils import batch_diff, batch_union, loft_rings_manifold
from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.cad.parts.canforge_primitives import (
    CAN66_BORE_R,
    CAN66_RIB_TIP_R,
    CAN76_BORE_R,
    CAN76_RIB_TIP_R,
    MAGNET_H,
    MAGNET_R,
    build_bolted_armor_patch,
    build_bolted_base_anchor_lugs,
    build_canlock_dock_port,
    build_collar_locking_lugs,
    build_compliant_can_bore_with_ribs,
    build_corbel_gusset_bracket,
    build_gothic_archivolt_frame_x,
    build_industrial_stanchion_guardrail,
    build_pointed_arch_cutter_x,
    build_recessed_louver_panel,
    build_split_clamp_flange_pair,
    build_spoked_turbine_hatch,
    build_stepped_buttress_pier,
    build_support_free_industrial_ladder,
    build_vaulted_cap_bore_cutter,
    double_bevel_box,
    octagonal_frustum,
    stepped_cylinder_hull,
    stepped_octagonal_hull,
)
from cosplaydad.cad.parts.industrial_surface_craft import (
    build_checkerplate_annulus,
    build_checkerplate_rect,
    build_detailed_pressure_gauge,
    build_hires_90deg_elbow_pipe,
    build_hires_bulkhead_door,
    build_hires_side_pipe_stub,
    build_hires_valve_wheel,
    build_washer_hex_bolt,
    build_weld_bead_seam,
    build_weld_ring_xy,
    sculpt_industrial_openvdb,
)
from cosplaydad.cad.parts.terrain_forge import (
    box_xyz,
    chamfered_z_prism,
    clamp_z0_flat,
    extrude_xz_profile,
    extrude_yz_profile,
    keep_main_island,
    slice_above_z,
)
from cosplaydad.cad.render import render_weapon_batch
from cosplaydad.cad.sheets import compose_grid_sheet, open_rgb
from cosplaydad.cad.stl_io import export_watertight_stl
from cosplaydad.cad.terrain_audit import (
    TerrainAuditSpec,
    audit_terrain_ip_metadata,
    audit_terrain_stl,
)
from cosplaydad.config import find_blender_exe, find_drive_root

from canforge_harness import _layout_plates_256, get_suite_drive_root, safe_embed_shield


def _orient_front_to_neg_y(m: mf.Manifold) -> mf.Manifold:
    return m.rotate([0.0, 0.0, -90.0])


def _washer_bolt_ring_z(
    r: float, z: float, n: int, r_nut: float = 1.05, proud_mm: float = 0.95, rot_offset_deg: float = 0.0
) -> mf.Manifold:
    b = build_washer_hex_bolt(r_nut=r_nut, proud_mm=proud_mm, axis="+Z")
    pts = []
    for i in range(n):
        a = math.radians(i * (360.0 / n) + rot_offset_deg)
        pts.append(b.translate([r * math.cos(a), r * math.sin(a), z]))
    return batch_union(pts)


def _washer_bolt_ring_radial(
    r: float, z: float, n: int, r_nut: float = 0.98, proud_mm: float = 0.90, rot_offset_deg: float = 0.0
) -> mf.Manifold:
    b = build_washer_hex_bolt(r_nut=r_nut, proud_mm=proud_mm, axis="+X")
    pts = []
    for i in range(n):
        deg = i * (360.0 / n) + rot_offset_deg
        a = math.radians(deg)
        pts.append(b.rotate([0.0, 0.0, deg]).translate([r * math.cos(a), r * math.sin(a), z]))
    return batch_union(pts)


# ==============================================================================
# CF01 V2: Buttressed Silo Foundation Plinth (Concrete + Welded Forged Steel)
# ==============================================================================
def build_cf01_v2() -> Tuple[mf.Manifold, Dict[str, Any]]:
    H = 38.0
    SEAT_Z = 12.0

    hull = stepped_octagonal_hull([
        (58.5, 0.0), (58.5, 5.5), (54.5, 9.5), (50.8, 32.5), (46.8, 36.0), (44.2, H),
    ], rot_deg=22.5, n_sides=8)
    s1_parts: List[mf.Manifold] = [hull]
    buttress = build_stepped_buttress_pier(depth_x=24.0, width_y=17.2, height_z=35.2, top_depth_x=9.2)
    for ang in (45.0, 135.0, 225.0, 315.0):
        s1_parts.append(buttress.translate([44.5, 0.0, 0.0]).rotate([0.0, 0.0, ang]))
    s1_parts.append(stepped_octagonal_hull([(52.8, 17.5), (53.8, 18.8), (53.8, 21.4), (52.4, 22.8)], rot_deg=22.5, n_sides=8))

    s1_sculpted, vdb_stats = sculpt_industrial_openvdb(
        batch_union(s1_parts),
        preset="board_formed_concrete",
        voxel_size=0.23,
        target_tris=120_000,
        intensity=1.05,
        protect_cylinders=[(0.0, 0.0, 37.0)],
        protect_z_bands=[(37.2, 40.0)],
        seed=501,
    )

    s2_adds: List[mf.Manifold] = []
    collar = stepped_cylinder_hull([(42.8, H - 4.0), (42.4, H + 2.2), (40.2, H + 4.8), (34.0, H + 4.8)], segs=72)
    s2_adds.append(collar)
    s2_adds.append(build_weld_ring_xy(r=42.7, z=H + 0.1, bead_r=0.82, pitch_mm=1.65, seed=502))
    s2_adds.append(build_collar_locking_lugs(r_inner=35.5, r_outer=42.8, z_base=H + 0.8, height_z=4.2, n_lugs=8, lug_w_mm=8.2, rot_offset_deg=22.5))
    s2_adds.append(_washer_bolt_ring_z(41.1, H + 2.2, n=24, r_nut=1.05, proud_mm=0.95))
    s2_adds.append(_washer_bolt_ring_z(54.2, 5.5, n=16, r_nut=1.05, proud_mm=0.95, rot_offset_deg=11.25))
    s2_adds.append(build_checkerplate_annulus(r_inner=42.2, r_outer=44.0, z_top=H, pitch=4.2, stud_len=2.4, stud_w=0.95, stud_h=0.52, with_backing_plate=False))

    door = build_hires_bulkhead_door(width_y=28.5, height_z=34.0, depth_x=9.8, with_brow_visor=True, with_wheel=True)
    s2_adds.append(door.translate([44.5, 0.0, 0.0]))
    for sy in (-1.0, 1.0):
        s2_adds.append(build_weld_bead_seam([(50.2, sy * 15.6, 5.5), (47.8, sy * 15.6, 33.5)], bead_r=0.85, pitch_mm=1.45, seed=510 + int(sy)))

    rear_hatch = build_hires_bulkhead_door(width_y=22.5, height_z=26.5, depth_x=7.4, with_brow_visor=True, with_wheel=False)
    s2_adds.append(rear_hatch.translate([45.5, 0.0, 0.0]).rotate([0.0, 0.0, 180.0]))
    s2_adds.append(double_bevel_box(6.5, 11.0, 13.0, ch_bot=1.4, ch_top=1.0).translate([48.5, 16.5, 12.0]).rotate([0.0, 0.0, 180.0]))
    s2_adds.append(mf.Manifold.cylinder(22.0, 2.2, 2.2, 24).translate([50.2, 16.5, 0.0]).rotate([0.0, 0.0, 180.0]))

    pipe = build_hires_side_pipe_stub(length_x=18.5, pipe_r=5.5, z_center=13.0)
    louver = build_recessed_louver_panel(width_y=18.5, height_z=10.5, depth_x=4.4, n_slats=4)
    patch = build_bolted_armor_patch(width_y=13.5, height_z=13.0, thick_x=2.2, n_bolts_y=2, n_bolts_z=2)
    for ang in (90.0, 270.0):
        s2_adds.append(pipe.translate([45.2, 0.0, 0.0]).rotate([0.0, 0.0, ang]))
        s2_adds.append(louver.translate([46.2, 0.0, 22.8]).rotate([0.0, 0.0, ang]))
        for sy in (-13.5, 13.5):
            s2_adds.append(patch.translate([46.8, sy, 10.5]).rotate([0.0, 0.0, ang]))

    for ang in (45.0, 135.0, 225.0, 315.0):
        for sy in (-1.0, 1.0):
            s2_adds.append(build_weld_bead_seam([(52.0, sy * 8.8, 5.4), (68.0, sy * 8.8, 5.4)], bead_r=0.85, pitch_mm=1.55, seed=520).rotate([0.0, 0.0, ang]))

    combined = batch_union([s1_sculpted] + s2_adds)
    bore_cut, ribs_add = build_compliant_can_bore_with_ribs(CAN66_BORE_R, CAN66_RIB_TIP_R, z_start=SEAT_Z, z_end=H + 5.4, n_ribs=12, lead_in_top=True)
    ballast_cut = mf.Manifold.cylinder(SEAT_Z - 3.4, 24.0, 24.0, 48).translate([0.0, 0.0, 3.6])
    body = batch_diff(combined, [bore_cut, ballast_cut])
    body = _orient_front_to_neg_y(batch_union([body, ribs_add]))
    body = keep_main_island(clamp_z0_flat(slice_above_z(body, 0.0)))
    body = safe_embed_shield(body, shield_w_mm=22.0)
    return body, {"caliber": 66, "seat_z_mm": SEAT_Z, "role": "end_bottom", "vdb": vdb_stats}


# ==============================================================================
# CF02 V2: Cantilevered Command Bastion Crown (Concrete Battlements + Steel Collar)
# ==============================================================================
def build_cf02_v2() -> Tuple[mf.Manifold, Dict[str, Any]]:
    DECK_Z = 35.0
    STOP_LEDGE_Z = 17.3
    PARAPET_H = 21.5

    # Stream 1: Board-Formed Poured Concrete Bastion Apron + Battlement Parapets + Corner Concrete Piers!
    apron = stepped_octagonal_hull([
        (39.6, 12.5), (59.5, DECK_Z - 4.0), (62.0, DECK_Z - 1.5), (62.0, DECK_Z),
    ], rot_deg=22.5, n_sides=8)
    outer_wall = stepped_octagonal_hull([
        (62.0, DECK_Z - 0.5),
        (62.0, DECK_Z + PARAPET_H - 5.0),
        (63.6, DECK_Z + PARAPET_H - 3.2),
        (63.6, DECK_Z + PARAPET_H - 1.4),
        (61.2, DECK_Z + PARAPET_H),
    ], rot_deg=22.5, n_sides=8)
    s1_adds: List[mf.Manifold] = [apron, outer_wall]
    for i in range(8):
        ang = i * 45.0 + 22.5
        s1_adds.append(chamfered_z_prism(4.6, 7.8, PARAPET_H + 1.2, ch_xy=1.0, ch_top=1.0).translate([60.6, 0.0, DECK_Z - 0.5]).rotate([0.0, 0.0, ang]))
    inner_deck_cut = stepped_octagonal_hull([
        (52.5, DECK_Z), (54.4, DECK_Z + 4.8), (54.4, DECK_Z + PARAPET_H + 3.0),
    ], rot_deg=22.5, n_sides=8)

    s1_cuts: List[mf.Manifold] = [inner_deck_cut]
    for ang in (45.0, 135.0, 225.0, 315.0):
        notch_yz = [(-11.0, DECK_Z + PARAPET_H + 2.5), (11.0, DECK_Z + PARAPET_H + 2.5), (7.8, DECK_Z + PARAPET_H * 0.56), (-7.8, DECK_Z + PARAPET_H * 0.56)]
        s1_cuts.append(extrude_yz_profile(notch_yz, 46.0, 72.0).rotate([0.0, 0.0, ang]))
    for ang in (0.0, 90.0, 180.0, 270.0):
        s1_cuts.append(box_xyz(44.0, 74.0, -14.8, 14.8, DECK_Z + 0.05, DECK_Z + PARAPET_H + 4.0).rotate([0.0, 0.0, ang]))

    s1_raw = batch_diff(batch_union(s1_adds), s1_cuts)
    s1_sculpted, vdb_stats = sculpt_industrial_openvdb(
        s1_raw,
        preset="board_formed_concrete",
        voxel_size=0.23,
        target_tris=120_000,
        intensity=1.02,
        protect_cylinders=[(0.0, 0.0, 38.5)],
        protect_z_bands=[(11.5, 14.8), (DECK_Z - 0.6, DECK_Z + 0.9)],
        ground_z0=False,
        seed=502,
    )

    # Stream 2: Crisp 72-seg Steel Lower Collar Skirt + Pocketed Corbels + Armor Plates + Backing-Plated Checkerplate Deck!
    s2_adds: List[mf.Manifold] = []
    s2_cuts: List[mf.Manifold] = []

    skirt = stepped_cylinder_hull([
        (39.0, 0.0), (40.8, 2.5), (40.8, 7.2), (39.2, 9.8), (39.2, 15.2), (41.8, 18.2),
    ], segs=72)
    s2_adds.append(skirt)
    s2_adds.append(build_weld_ring_xy(r=41.5, z=17.5, bead_r=0.78, pitch_mm=0.68, seed=521))

    gusset = build_corbel_gusset_bracket(r_inner=38.0, r_outer=61.0, z_bot=2.0, z_top=DECK_Z - 1.2, thickness_y=6.6, open_truss=False)
    for i in range(8):
        s2_adds.append(gusset.rotate([0.0, 0.0, i * 45.0 + 22.5]))
    for i in range(12):
        s2_adds.append(chamfered_z_prism(3.6, 4.2, 16.5, ch_xy=0.7, ch_top=0.8).translate([39.4, 0.0, 0.0]).rotate([0.0, 0.0, i * 30.0]))
    s2_adds.append(_washer_bolt_ring_radial(40.8, 4.8, n=24, r_nut=1.0, proud_mm=0.90))

    # Corner tie-bolt studs + bolted merlon armor plates!
    patch_merlon = build_bolted_armor_patch(width_y=18.5, height_z=11.0, thick_x=2.2, n_bolts_y=3, n_bolts_z=2)
    wb_x = build_washer_hex_bolt(r_nut=0.98, proud_mm=0.92, axis="+X")
    for i in range(8):
        ang = i * 45.0 + 22.5
        s2_adds.append(batch_union([
            wb_x.translate([62.8, 0.0, DECK_Z + 5.0]),
            wb_x.translate([62.8, 0.0, DECK_Z + PARAPET_H - 3.5]),
        ]).rotate([0.0, 0.0, ang]))

    for ang in (45.0, 135.0, 225.0, 315.0):
        s2_adds.append(patch_merlon.translate([57.2, 0.0, DECK_Z + 0.8]).rotate([0.0, 0.0, ang]))
    s2_adds.append(_washer_bolt_ring_z(59.6, DECK_Z + PARAPET_H - 0.1, n=8, r_nut=0.95, proud_mm=0.85, rot_offset_deg=22.5))

    for ang in (0.0, 90.0, 180.0, 270.0):
        for sy in (-1.0, 1.0):
            s2_adds.append(chamfered_z_prism(7.6, 5.4, PARAPET_H + 1.6, ch_xy=0.9, ch_top=0.9).translate([58.5, sy * 17.4, DECK_Z - 0.5]).rotate([0.0, 0.0, ang]))
        dock_add, dock_cut = build_canlock_dock_port(r_mount=57.0, z_deck=DECK_Z, z_support_bot=14.0, port_w=30.0, protrusion=10.5)
        s2_adds.append(dock_add.rotate([0.0, 0.0, ang]))
        s2_cuts.append(dock_cut.rotate([0.0, 0.0, ang]))

    # Paired 2-bar industrial steel CHECKERPLATE deck w/ flat backing plate + spoked turbine center hatch + weld ring!
    s2_adds.append(build_checkerplate_annulus(r_inner=25.0, r_outer=50.5, z_top=DECK_Z, pitch=4.2, stud_len=2.8, stud_w=1.15, stud_h=0.56))
    s2_adds.append(build_spoked_turbine_hatch(r_outer=24.2, r_hole=11.0, z_deck=DECK_Z, n_spokes=8, with_center_hub=False))
    s2_adds.append(build_weld_ring_xy(r=25.0, z=DECK_Z + 0.18, bead_r=0.72, pitch_mm=0.64, seed=522))

    s2_cuts.append(build_vaulted_cap_bore_cutter(CAN66_BORE_R, z_skirt_bot=0.0, z_stop_ledge=STOP_LEDGE_Z, z_vault_top=DECK_Z + 4.0, top_hole_r=11.0))
    _, ribs_add = build_compliant_can_bore_with_ribs(CAN66_BORE_R, CAN66_RIB_TIP_R, z_start=0.0, z_end=STOP_LEDGE_Z, n_ribs=12, lead_in_top=False, lead_in_bot=True)

    body = batch_diff(batch_union([s1_sculpted] + s2_adds), s2_cuts)
    body = batch_union([body, ribs_add])
    body = keep_main_island(clamp_z0_flat(slice_above_z(body, 0.0)))
    return body, {"caliber": 66, "deck_z_mm": DECK_Z, "role": "end_top", "vdb": vdb_stats}


# ==============================================================================
# CF03 V2: Pringles Megatower Gatehouse Plinth (Concrete Gatehouse + High-Res Pipes)
# ==============================================================================
def build_cf03_v2() -> Tuple[mf.Manifold, Dict[str, Any]]:
    H = 42.0
    SEAT_Z = 12.0

    # Stream 1: Monumental Board-Formed Concrete Megatower Hull + Gatehouse Porch + Cheek Piers + 4 Buttresses
    hull = stepped_octagonal_hull([
        (67.2, 0.0), (67.2, 6.0), (63.4, 10.5), (58.8, 35.0), (54.5, 39.5), (51.8, H),
    ], rot_deg=22.5, n_sides=8)
    porch = extrude_xz_profile(
        [(45.0, 0.0), (78.5, 0.0), (78.5, 22.0), (73.0, 35.5), (57.0, 40.5), (45.0, 40.5)],
        -22.5, 22.5,
    )
    s1_parts: List[mf.Manifold] = [hull]
    for sy in (-1.0, 1.0):
        cheek = extrude_xz_profile(
            [(52.0, 0.0), (81.5, 0.0), (81.5, 12.5), (75.0, 33.0), (52.0, 33.0)],
            sy * 19.2 if sy > 0 else -25.8,
            sy * 25.8 if sy > 0 else -19.2,
        )
        s1_parts.append(cheek)
    gate_cut = build_pointed_arch_cutter_x(63.0, 83.0, width_y=26.5, z_bot=3.4, z_spring=20.0, z_apex=30.0)
    s1_parts.append(porch - gate_cut)

    buttress = build_stepped_buttress_pier(depth_x=20.2, width_y=15.8, height_z=38.2, top_depth_x=8.2)
    for ang in (45.0, 135.0, 225.0, 315.0):
        s1_parts.append(buttress.translate([54.2, 0.0, 0.0]).rotate([0.0, 0.0, ang]))
    s1_parts.append(stepped_octagonal_hull([(61.0, 19.0), (62.2, 20.5), (62.2, 23.0), (60.4, 24.5)], rot_deg=22.5, n_sides=8))

    s1_sculpted, vdb_stats = sculpt_industrial_openvdb(
        batch_union(s1_parts),
        preset="board_formed_concrete",
        voxel_size=0.24,
        target_tris=130_000,
        intensity=1.02,
        protect_cylinders=[(0.0, 0.0, 42.5)],
        protect_z_bands=[(H - 0.8, H + 2.0)],
        protect_boxes=[(70.0, 95.0, -20.0, 20.0, 0.0, 7.0)],
        seed=503,
    )

    # Stream 2: 72-seg Steel Retention Collar, High-Res Bulkhead Doors, 32-seg Dual Manifold Pipes, Ramp & Welds!
    s2_adds: List[mf.Manifold] = []
    collar = stepped_cylinder_hull([(49.0, H - 3.0), (48.4, H + 2.8), (45.8, H + 5.6), (39.0, H + 5.6)], segs=72)
    s2_adds.append(collar)
    s2_adds.append(build_weld_ring_xy(r=49.0, z=H + 0.1, bead_r=0.85, pitch_mm=1.7, seed=531))
    s2_adds.append(build_collar_locking_lugs(r_inner=40.5, r_outer=49.0, z_base=H + 1.0, height_z=4.6, n_lugs=8, lug_w_mm=9.2, rot_offset_deg=22.5))
    s2_adds.append(_washer_bolt_ring_z(47.2, H + 2.8, n=24, r_nut=1.1, proud_mm=0.95))
    s2_adds.append(_washer_bolt_ring_z(63.2, 5.9, n=20, r_nut=1.1, proud_mm=0.95, rot_offset_deg=9.0))
    s2_adds.append(build_checkerplate_annulus(r_inner=48.5, r_outer=51.4, z_top=H, pitch=4.2, stud_len=2.5, stud_w=0.95, stud_h=0.52, with_backing_plate=False))

    # Gatehouse steel brow visor + louver + visor weld seam + cheek washered bolts!
    porch_brow = extrude_xz_profile(
        [(62.0, 29.5), (74.5, 29.5), (81.4, 35.4), (81.4, 38.8), (72.0, 41.4), (62.0, 41.4)],
        -24.8, 24.8,
    )
    brow_louver = build_recessed_louver_panel(width_y=26.0, height_z=6.2, depth_x=3.6, n_slats=2).translate([78.4, 0.0, 33.8])
    s2_adds.extend([porch_brow, brow_louver])
    s2_adds.append(build_weld_bead_seam([(72.0, -23.5, 41.2), (72.0, 23.5, 41.2)], bead_r=0.82, pitch_mm=1.6, seed=532))

    wb_x = build_washer_hex_bolt(r_nut=1.05, proud_mm=0.95, axis="+X")
    for sy in (-1.0, 1.0):
        ax = "+Y" if sy > 0 else "-Y"
        wb_y = build_washer_hex_bolt(r_nut=1.1, proud_mm=0.95, axis=ax)
        for bx, bz in [(74.5, 8.0), (70.5, 18.0), (66.5, 27.0)]:
            s2_adds.append(wb_y.translate([bx, sy * 25.8, bz]))
        for bz in (6.5, 14.5, 22.5):
            s2_adds.append(wb_x.translate([78.5, sy * 16.5, bz]))

    # Inner high-res submarine gatehouse door + extended ribbed assault entry ramp!
    inner_door = build_hires_bulkhead_door(width_y=25.0, height_z=28.0, depth_x=5.8, with_brow_visor=False, with_wheel=True)
    s2_adds.append(inner_door.translate([59.5, 0.0, 2.4]))

    ramp_pts = [(70.0, 0.0), (92.5, 0.0), (92.5, 1.8), (76.0, 4.8), (70.0, 4.8)]
    s2_adds.append(extrude_xz_profile(ramp_pts, -16.8, 16.8))
    for sy in (-1.0, 1.0):
        s2_adds.append(extrude_xz_profile([(71.0, 0.0), (92.5, 0.0), (92.5, 3.4), (76.0, 6.6), (71.0, 6.6)], sy * 14.0 if sy > 0 else -17.2, sy * 17.2 if sy > 0 else -14.0))
    for rx in (77.5, 81.0, 84.5, 88.0, 91.0):
        z_r = 4.6 - (rx - 76.0) * (2.8 / 16.5)
        s2_adds.append(chamfered_z_prism(1.8, 27.0, 1.35, ch_xy=0.2, ch_top=0.35).translate([rx, 0.0, max(0.9, z_r - 0.3)]))

    # Dual HIGH-RES 32-seg 90-degree flanged elbow pipe manifolds + side louver vents!
    for sy in (-1.0, 1.0):
        mbox = chamfered_z_prism(14.5, 22.0, 26.5, ch_xy=2.2, ch_top=1.6).translate([59.5, 0.0, 0.0]).rotate([0.0, 0.0, 90.0 * sy])
        s2_adds.append(mbox)
        elbow_a = build_hires_90deg_elbow_pipe(bend_r=12.5, pipe_r=4.2, z_center=13.5, straight_a=3.5, straight_b=5.5, grounded_to_z0=True)
        elbow_b = build_hires_90deg_elbow_pipe(bend_r=12.5, pipe_r=4.2, z_center=13.5, straight_a=3.5, straight_b=5.5, grounded_to_z0=True).mirror([0, 1, 0])
        s2_adds.append(elbow_a.translate([54.5, 7.5, 0.0]).rotate([0.0, 0.0, 90.0 * sy]))
        s2_adds.append(elbow_b.translate([54.5, -7.5, 0.0]).rotate([0.0, 0.0, 90.0 * sy]))
        s2_adds.append(build_recessed_louver_panel(width_y=19.5, height_z=10.8, depth_x=4.5, n_slats=4).translate([55.2, 0.0, 27.5]).rotate([0.0, 0.0, 90.0 * sy]))

    # Rear (-X) high-res armored service bulkhead + buttress root weld beads
    rear_door = build_hires_bulkhead_door(width_y=26.5, height_z=31.5, depth_x=8.2, with_brow_visor=True, with_wheel=False)
    s2_adds.append(rear_door.translate([53.5, 0.0, 0.0]).rotate([0.0, 0.0, 180.0]))
    for ang in (45.0, 135.0, 225.0, 315.0):
        for sy in (-1.0, 1.0):
            s2_adds.append(build_weld_bead_seam([(61.0, sy * 8.1, 6.0), (74.0, sy * 8.1, 6.0)], bead_r=0.82, pitch_mm=1.6, seed=533).rotate([0.0, 0.0, ang]))

    combined = batch_union([s1_sculpted] + s2_adds)
    bore_cut, ribs_add = build_compliant_can_bore_with_ribs(CAN76_BORE_R, CAN76_RIB_TIP_R, z_start=SEAT_Z, z_end=H + 6.2, n_ribs=12, lead_in_top=True)
    ballast_cut = mf.Manifold.cylinder(SEAT_Z - 3.4, 28.0, 28.0, 48).translate([0.0, 0.0, 3.6])
    body = batch_diff(combined, [bore_cut, ballast_cut])
    body = _orient_front_to_neg_y(batch_union([body, ribs_add]))
    body = keep_main_island(clamp_z0_flat(slice_above_z(body, 0.0)))
    body = safe_embed_shield(body, shield_w_mm=24.0)
    return body, {"caliber": 76, "seat_z_mm": SEAT_Z, "role": "end_bottom", "vdb": vdb_stats}


# ==============================================================================
# CF04 V2: Pringles Flak-Sponson Bastion Crown (Concrete Flak-Tubs + Steel Turret)
# ==============================================================================
def build_cf04_v2() -> Tuple[mf.Manifold, Dict[str, Any]]:
    DECK_Z = 38.0
    STOP_LEDGE_Z = 15.5
    PARAPET_H = 17.5

    # Stream 1: Board-Formed Concrete Bunker Drum + Continuous Parapet + 4 Projecting Flak-Sponson Gun-Tubs!
    drum = stepped_octagonal_hull([
        (45.8, 13.5), (64.5, DECK_Z - 4.0), (66.5, DECK_Z - 1.5), (66.5, DECK_Z),
    ], rot_deg=22.5, n_sides=8)
    parapet_out = stepped_octagonal_hull([
        (66.5, DECK_Z - 0.5),
        (66.5, DECK_Z + PARAPET_H - 4.0),
        (68.0, DECK_Z + PARAPET_H - 2.4),
        (68.0, DECK_Z + PARAPET_H - 1.0),
        (65.6, DECK_Z + PARAPET_H),
    ], rot_deg=22.5, n_sides=8)

    s1_adds: List[mf.Manifold] = [drum, parapet_out]
    for i in range(16):
        ang = i * 22.5 + 11.25
        mod90 = ang % 90.0
        if 14.0 < mod90 < 76.0:
            s1_adds.append(double_bevel_box(5.6, 4.8, PARAPET_H + 4.5, ch_bot=2.2, ch_top=0.9).translate([64.0, 0.0, DECK_Z - 4.0]).rotate([0.0, 0.0, ang]))
    s1_cuts: List[mf.Manifold] = []
    for ang in (45.0, 135.0, 225.0, 315.0):
        pod = stepped_octagonal_hull([
            (9.5, 14.5),
            (24.5, DECK_Z - 3.5),
            (24.5, DECK_Z + PARAPET_H - 3.8),
            (26.0, DECK_Z + PARAPET_H - 2.0),
            (26.0, DECK_Z + PARAPET_H - 0.8),
            (24.2, DECK_Z + PARAPET_H),
        ], rot_deg=22.5, n_sides=8).translate([57.5, 0.0, 0.0]).rotate([0.0, 0.0, ang])
        s1_adds.append(pod)
        pod_open = octagonal_frustum(18.2, 19.0, DECK_Z, DECK_Z + PARAPET_H + 4.5, rot_deg=22.5, n_sides=8).translate([57.5, 0.0, 0.0]).rotate([0.0, 0.0, ang])
        throat = box_xyz(42.0, 62.0, -14.5, 14.5, DECK_Z, DECK_Z + PARAPET_H + 4.5).rotate([0.0, 0.0, ang])
        emb_yz = [(-7.5, DECK_Z + PARAPET_H + 3.0), (7.5, DECK_Z + PARAPET_H + 3.0), (5.5, DECK_Z + PARAPET_H * 0.56), (-5.5, DECK_Z + PARAPET_H * 0.56)]
        s1_cuts.extend([pod_open, throat, extrude_yz_profile(emb_yz, 70.0, 92.0).rotate([0.0, 0.0, ang])])

    s1_cuts.append(stepped_octagonal_hull([
        (55.5, DECK_Z), (57.2, DECK_Z + 4.0), (57.2, DECK_Z + PARAPET_H + 5.0),
    ], rot_deg=22.5, n_sides=8))
    for ang in (0.0, 90.0, 180.0, 270.0):
        s1_cuts.append(box_xyz(46.0, 76.0, -14.8, 14.8, DECK_Z + 0.05, DECK_Z + PARAPET_H + 5.0).rotate([0.0, 0.0, ang]))

    s1_raw = batch_diff(batch_union(s1_adds), s1_cuts)
    s1_sculpted, vdb_stats = sculpt_industrial_openvdb(
        s1_raw,
        preset="board_formed_concrete",
        voxel_size=0.24,
        target_tris=130_000,
        intensity=1.02,
        protect_cylinders=[(0.0, 0.0, 42.5)],
        protect_z_bands=[(13.0, 16.5), (DECK_Z - 0.6, DECK_Z + 0.9)],
        ground_z0=False,
        seed=504,
    )

    # Stream 2: Crisp 72-seg Lower Mounting Skirt + Triple Sponson I-Beam Corbels + Steel Command Turret Drum + Checkerplate!
    s2_adds: List[mf.Manifold] = []
    s2_cuts: List[mf.Manifold] = []

    skirt = stepped_cylinder_hull([
        (43.8, 0.0), (45.8, 3.0), (45.8, 8.5), (44.2, 11.2), (44.2, 16.5), (47.2, 19.5),
    ], segs=72)
    s2_adds.append(skirt)
    s2_adds.append(build_weld_ring_xy(r=47.0, z=18.8, bead_r=0.80, pitch_mm=0.68, seed=541))
    for i in range(16):
        s2_adds.append(chamfered_z_prism(3.8, 4.4, 17.5, ch_xy=0.7, ch_top=0.8).translate([44.4, 0.0, 0.0]).rotate([0.0, 0.0, i * 22.5]))
    s2_adds.append(_washer_bolt_ring_radial(45.8, 5.8, n=24, r_nut=1.05, proud_mm=0.90))

    wb_z = build_washer_hex_bolt(r_nut=0.92, proud_mm=0.82, axis="+Z")
    for ang in (45.0, 135.0, 225.0, 315.0):
        for dy in (-9.5, 0.0, 9.5):
            rib = build_corbel_gusset_bracket(r_inner=44.0, r_outer=80.5, z_bot=3.5, z_top=DECK_Z - 1.5, thickness_y=5.2, open_truss=False)
            s2_adds.append(rib.translate([0.0, dy, 0.0]).rotate([0.0, 0.0, ang]))
        s2_adds.append(build_bolted_armor_patch(width_y=15.0, height_z=9.0, thick_x=2.2, n_bolts_y=3, n_bolts_z=2).translate([80.2, 0.0, DECK_Z + 0.6]).rotate([0.0, 0.0, ang]))
        s2_adds.append(build_checkerplate_annulus(r_inner=0.0, r_outer=16.5, z_top=DECK_Z, pitch=4.2, stud_len=2.6, stud_w=1.05, stud_h=0.56).translate([57.5, 0.0, 0.0]).rotate([0.0, 0.0, ang]))
        for b_ang in (-55.0, 55.0):
            ba = math.radians(b_ang)
            s2_adds.append(wb_z.translate([57.5 + 22.8 * math.cos(ba), 22.8 * math.sin(ba), DECK_Z + PARAPET_H - 0.1]).rotate([0.0, 0.0, ang]))

    for ang in (0.0, 90.0, 180.0, 270.0):
        for sy in (-1.0, 1.0):
            s2_adds.append(chamfered_z_prism(8.0, 5.2, PARAPET_H + 1.6, ch_xy=0.9, ch_top=0.9).translate([62.0, sy * 17.5, DECK_Z - 0.5]).rotate([0.0, 0.0, ang]))
        dock_add, dock_cut = build_canlock_dock_port(r_mount=62.0, z_deck=DECK_Z, z_support_bot=15.0, port_w=30.0, protrusion=10.5)
        s2_adds.append(dock_add.rotate([0.0, 0.0, ang]))
        s2_cuts.append(dock_cut.rotate([0.0, 0.0, ang]))
        s2_adds.append(build_corbel_gusset_bracket(r_inner=44.0, r_outer=64.5, z_bot=4.0, z_top=DECK_Z - 1.5, thickness_y=6.6, open_truss=False).rotate([0.0, 0.0, ang]))

    # Raised 72-seg machined steel central turret command drum + continuous weld ring + spoked turbine hatch + backing-plated checkerplate!
    center_drum = stepped_cylinder_hull([
        (31.5, DECK_Z - 0.5), (31.0, DECK_Z + 3.2), (28.5, DECK_Z + 4.4), (28.0, DECK_Z + 6.8), (24.5, DECK_Z + 7.2),
    ], segs=72) - mf.Manifold.cylinder(12.0, 13.5, 13.5, 48).translate([0.0, 0.0, DECK_Z - 2.0])
    s2_adds.extend([
        center_drum,
        build_weld_ring_xy(r=31.7, z=DECK_Z + 0.18, bead_r=0.78, pitch_mm=0.68, seed=542),
        build_checkerplate_annulus(r_inner=32.4, r_outer=54.5, z_top=DECK_Z, pitch=4.2, stud_len=2.8, stud_w=1.15, stud_h=0.56),
        build_spoked_turbine_hatch(r_outer=26.5, r_hole=13.5, z_deck=DECK_Z + 4.4, n_spokes=8, with_center_hub=False),
        _washer_bolt_ring_z(29.8, DECK_Z + 3.2, n=16, r_nut=0.95, proud_mm=0.85),
        _washer_bolt_ring_z(64.5, DECK_Z + PARAPET_H - 0.1, n=16, r_nut=0.92, proud_mm=0.80),
    ])

    s2_cuts.append(build_vaulted_cap_bore_cutter(CAN76_BORE_R, z_skirt_bot=0.0, z_stop_ledge=STOP_LEDGE_Z, z_vault_top=DECK_Z + 7.2, top_hole_r=13.5))
    _, ribs_add = build_compliant_can_bore_with_ribs(CAN76_BORE_R, CAN76_RIB_TIP_R, z_start=0.0, z_end=STOP_LEDGE_Z, n_ribs=12, lead_in_top=False, lead_in_bot=True)

    body = batch_diff(batch_union([s1_sculpted] + s2_adds), s2_cuts)
    body = batch_union([body, ribs_add])
    body = keep_main_island(clamp_z0_flat(slice_above_z(body, 0.0)))
    return body, {"caliber": 76, "deck_z_mm": DECK_Z, "role": "end_top", "vdb": vdb_stats}


# ==============================================================================
# CF05 V2: Mid-Body Slip-On Sniper Balcony Girdle (Cast Steel + Welded Guardrails)
# ==============================================================================
def build_cf05_v2() -> Tuple[mf.Manifold, Dict[str, Any]]:
    H_SLEEVE = 48.0
    DECK_Z = 31.0
    R_DECK_OUT = 68.5

    # Stream 1: 96-seg Anti-Faceted Cast-Steel Clamp Sleeve + Scalloped Conical Balcony Apron!
    sleeve = stepped_cylinder_hull([
        (40.2, 0.0), (42.4, 2.5), (42.4, 7.5), (39.8, 10.2), (39.8, DECK_Z - 3.5),
        (41.4, DECK_Z), (41.4, H_SLEEVE - 7.0), (42.8, H_SLEEVE - 5.2), (42.8, H_SLEEVE - 1.8), (39.4, H_SLEEVE),
    ], segs=96)
    deck_ring = stepped_cylinder_hull([
        (39.8, 4.8), (66.5, DECK_Z - 3.2), (R_DECK_OUT, DECK_Z - 1.4), (R_DECK_OUT, DECK_Z),
    ], segs=96)
    scallops = [
        build_pointed_arch_cutter_x(x_min=45.0, x_max=R_DECK_OUT + 4.0, width_y=18.5, z_bot=-1.0, z_spring=9.5, z_apex=20.0).rotate([0.0, 0.0, i * 45.0])
        for i in range(8)
    ]
    s1_raw = batch_diff(batch_union([sleeve, deck_ring]), scallops)
    s1_sculpted, vdb_stats = sculpt_industrial_openvdb(
        s1_raw,
        preset="cast_steel_armor",
        voxel_size=0.19,
        target_tris=115_000,
        intensity=0.22,
        protect_cylinders=[(0.0, 0.0, 36.2)],
        protect_z_bands=[(0.0, 2.6), (DECK_Z - 0.6, DECK_Z + 0.9), (H_SLEEVE - 2.4, H_SLEEVE + 1.0)],
        seed=505,
    )

    # Stream 2: Crisp Open-Truss Corbels, Split-Collar Tension Clamps, Rectangular Guardrails, Continuous Welds & Checkerplate!
    s2_adds: List[mf.Manifold] = []
    s2_cuts: List[mf.Manifold] = []

    gusset = build_corbel_gusset_bracket(r_inner=39.2, r_outer=R_DECK_OUT + 0.8, z_bot=2.5, z_top=DECK_Z, thickness_y=5.8, open_truss=True)
    for i in range(8):
        s2_adds.append(gusset.rotate([0.0, 0.0, i * 45.0 + 22.5]))
    for i in range(12):
        s2_adds.append(chamfered_z_prism(3.2, 3.8, H_SLEEVE - 2.0, ch_xy=0.6, ch_top=0.7).translate([40.6, 0.0, 1.0]).rotate([0.0, 0.0, i * 30.0]))
    s2_adds.append(build_split_clamp_flange_pair(r_collar=42.2, z_bot=H_SLEEVE - 10.5, height_z=9.0, angles_deg=(45.0, 225.0)))
    s2_adds.append(_washer_bolt_ring_radial(42.4, 5.0, n=24, r_nut=1.0, proud_mm=0.90))
    s2_adds.append(_washer_bolt_ring_radial(42.8, H_SLEEVE - 3.5, n=24, r_nut=1.0, proud_mm=0.90))
    s2_adds.append(build_weld_ring_xy(r=41.8, z=DECK_Z + 0.18, bead_r=0.75, pitch_mm=0.65, seed=551))

    r_rail = R_DECK_OUT - 1.8
    for base_ang in (45.0, 135.0, 225.0, 315.0):
        a0, am, a1 = math.radians(base_ang - 31.0), math.radians(base_ang), math.radians(base_ang + 31.0)
        p0, pm, p1 = (r_rail * math.cos(a0), r_rail * math.sin(a0)), (r_rail * math.cos(am), r_rail * math.sin(am)), (r_rail * math.cos(a1), r_rail * math.sin(a1))
        s2_adds.append(build_industrial_stanchion_guardrail(p0, pm, z_base=DECK_Z, height_z=13.0, thick_mm=2.4))
        s2_adds.append(build_industrial_stanchion_guardrail(pm, p1, z_base=DECK_Z, height_z=13.0, thick_mm=2.4))

    for ang in (0.0, 90.0, 180.0, 270.0):
        dock_add, dock_cut = build_canlock_dock_port(r_mount=R_DECK_OUT - 2.0, z_deck=DECK_Z, z_support_bot=10.0, port_w=30.0, protrusion=10.0)
        s2_adds.append(dock_add.rotate([0.0, 0.0, ang]))
        s2_cuts.append(dock_cut.rotate([0.0, 0.0, ang]))

    s2_adds.append(build_checkerplate_annulus(r_inner=42.8, r_outer=R_DECK_OUT - 4.4, z_top=DECK_Z, pitch=4.2, stud_len=2.8, stud_w=1.15, stud_h=0.56))

    bore_cut, ribs_add = build_compliant_can_bore_with_ribs(CAN66_BORE_R, CAN66_RIB_TIP_R, z_start=0.0, z_end=H_SLEEVE, n_ribs=12, lead_in_top=True, lead_in_bot=True)
    s2_cuts.append(bore_cut)

    body = batch_diff(batch_union([s1_sculpted] + s2_adds), s2_cuts)
    body = batch_union([body, ribs_add])
    body = keep_main_island(clamp_z0_flat(slice_above_z(body, 0.0)))
    return body, {"caliber": 66, "deck_z_mm": DECK_Z, "role": "slide_over_mid", "vdb": vdb_stats}


# ==============================================================================
# CF06 V2: Pringles Exo-Truss Walk-Ring Sleeve (Cast-Steel Drum + Crisp Exo-Columns)
# ==============================================================================
def build_cf06_v2() -> Tuple[mf.Manifold, Dict[str, Any]]:
    H = 76.0
    R_OUT = 45.2
    BALC_Z = 46.0

    # Stream 1: 96-seg Cast-Steel Drum Sleeve (with 6 Gothic pointed-arch cutouts) + Coffered Balcony Under-Decks
    outer_drum = stepped_cylinder_hull([
        (R_OUT + 2.2, 0.0), (R_OUT + 3.2, 3.0), (R_OUT + 3.2, 10.0), (R_OUT, 12.8),
        (R_OUT, H - 12.8), (R_OUT + 3.2, H - 10.0), (R_OUT + 3.2, H - 3.0), (R_OUT + 1.8, H),
    ], segs=96)
    s1_adds: List[mf.Manifold] = [outer_drum]
    s1_cuts: List[mf.Manifold] = [
        build_pointed_arch_cutter_x(x_min=CAN76_BORE_R - 4.0, x_max=R_OUT + 10.0, width_y=25.0, z_bot=12.0, z_spring=46.0, z_apex=64.0).rotate([0.0, 0.0, i * 60.0 + 30.0])
        for i in range(6)
    ]
    for ang in (0.0, 180.0):
        bx0, bx1, by_half = R_OUT - 1.5, R_OUT + 28.5, 25.0
        deck_base = extrude_xz_profile(
            [(bx0, BALC_Z - 26.0), (bx0 + 2.5, BALC_Z - 26.0), (bx1, BALC_Z - 3.6), (bx1, BALC_Z), (bx0, BALC_Z)],
            -by_half, by_half,
        )
        bay_l = build_pointed_arch_cutter_x(bx0 + 3.0, bx1 + 4.0, width_y=15.0, z_bot=BALC_Z - 30.0, z_spring=BALC_Z - 18.0, z_apex=BALC_Z - 5.2).translate([0.0, 11.2, 0.0])
        bay_r = build_pointed_arch_cutter_x(bx0 + 3.0, bx1 + 4.0, width_y=15.0, z_bot=BALC_Z - 30.0, z_spring=BALC_Z - 18.0, z_apex=BALC_Z - 5.2).translate([0.0, -11.2, 0.0])
        s1_adds.append(batch_diff(deck_base, [bay_l, bay_r]).rotate([0.0, 0.0, ang]))

    s1_raw = batch_diff(batch_union(s1_adds), s1_cuts)
    s1_sculpted, vdb_stats = sculpt_industrial_openvdb(
        s1_raw,
        preset="cast_steel_armor",
        voxel_size=0.20,
        target_tris=125_000,
        intensity=0.72,
        protect_cylinders=[(0.0, 0.0, 41.2)],
        protect_z_bands=[(0.0, 2.6), (BALC_Z - 0.6, BALC_Z + 0.9), (H - 2.6, H + 1.0)],
        seed=506,
    )

    # Stream 2: Crisp Gothic Archivolts, Fluted I-Beam Columns w/ Washered Bolts, Split-Clamps, Guardrails & Checkerplate!
    s2_adds: List[mf.Manifold] = []
    s2_cuts: List[mf.Manifold] = []

    for i in range(6):
        ang = i * 60.0 + 30.0
        s2_adds.append(build_gothic_archivolt_frame_x(x_inner=R_OUT - 2.5, x_outer=R_OUT + 3.0, width_y=25.0, z_bot=12.0, z_spring=46.0, z_apex=64.0, trim_w=3.2).rotate([0.0, 0.0, ang]))

    wb_x = build_washer_hex_bolt(r_nut=0.98, proud_mm=0.90, axis="+X")
    for i in range(6):
        ang = i * 60.0
        col_web = chamfered_z_prism(7.4, 4.4, H, ch_xy=0.6, ch_top=0.8).translate([R_OUT + 1.6, 0.0, 0.0])
        col_flange = chamfered_z_prism(3.2, 12.4, H, ch_xy=0.7, ch_top=0.8).translate([R_OUT + 5.0, 0.0, 0.0])
        flute_cut = box_xyz(R_OUT + 4.4, R_OUT + 8.5, -2.6, 2.6, 12.5, H - 12.5)
        bot_cap = chamfered_z_prism(5.2, 14.4, 9.5, ch_xy=0.9, ch_top=1.0).translate([R_OUT + 4.4, 0.0, 0.0])
        top_cap = double_bevel_box(5.2, 14.4, 9.5, ch_bot=2.2, ch_top=1.0).translate([R_OUT + 4.4, 0.0, H - 9.5])
        mid_boss = double_bevel_box(5.0, 14.2, 9.2, ch_bot=2.2, ch_top=1.2).translate([R_OUT + 4.2, 0.0, H * 0.5 - 4.6])
        bolts = [wb_x.translate([R_OUT + 6.6, sy * 4.4, bz]) for sy in (-1.0, 1.0) for bz in (5.0, 22.0, H * 0.5, H - 22.0, H - 5.0)]
        s2_adds.append(batch_union([col_web, col_flange - flute_cut, bot_cap, top_cap, mid_boss] + bolts).rotate([0.0, 0.0, ang]))

    s2_adds.append(build_split_clamp_flange_pair(r_collar=R_OUT + 3.0, z_bot=1.0, height_z=8.5, angles_deg=(90.0, 270.0)))
    s2_adds.append(build_split_clamp_flange_pair(r_collar=R_OUT + 3.0, z_bot=H - 10.0, height_z=8.5, angles_deg=(90.0, 270.0)))
    s2_adds.append(_washer_bolt_ring_radial(R_OUT + 3.2, 6.5, n=24, r_nut=1.05, proud_mm=0.92))
    s2_adds.append(_washer_bolt_ring_radial(R_OUT + 3.2, H - 6.5, n=24, r_nut=1.05, proud_mm=0.92))
    s2_adds.append(build_weld_ring_xy(r=R_OUT + 0.5, z=12.6, bead_r=0.72, pitch_mm=0.64, seed=561))
    s2_adds.append(build_weld_ring_xy(r=R_OUT + 0.5, z=H - 12.6, bead_r=0.72, pitch_mm=0.64, seed=562))

    for ang in (0.0, 180.0):
        bx0, bx1, by_half = R_OUT - 1.5, R_OUT + 28.5, 25.0
        balc_parts: List[mf.Manifold] = []
        for sy in (-1.0, 1.0):
            balc_parts.append(build_corbel_gusset_bracket(r_inner=bx0 + 1.0, r_outer=bx1 + 1.2, z_bot=BALC_Z - 28.0, z_top=BALC_Z, thickness_y=5.4, open_truss=True).translate([0.0, sy * (by_half - 2.7), 0.0]))
            balc_parts.append(build_industrial_stanchion_guardrail((bx0 + 4.5, sy * (by_half - 1.5)), (bx1 - 1.2, sy * (by_half - 1.5)), z_base=BALC_Z, height_z=12.8, thick_mm=2.4))
        balc_parts.append(build_checkerplate_rect(bx0 + 3.5, bx1 - 1.5, -(by_half - 4.0), by_half - 4.0, BALC_Z, pitch=4.2, stud_len=2.8, stud_w=1.15, stud_h=0.56))
        dock_add, dock_cut = build_canlock_dock_port(r_mount=bx1 - 2.5, z_deck=BALC_Z, z_support_bot=BALC_Z - 14.0, port_w=30.0, protrusion=9.5)
        balc_parts.append(dock_add)
        s2_adds.append(batch_union(balc_parts).rotate([0.0, 0.0, ang]))
        s2_cuts.append(dock_cut.rotate([0.0, 0.0, ang]))

    bore_cut, ribs_add = build_compliant_can_bore_with_ribs(CAN76_BORE_R, CAN76_RIB_TIP_R, z_start=0.0, z_end=H, n_ribs=12, lead_in_top=True, lead_in_bot=True)
    s2_cuts.append(bore_cut)

    body = batch_diff(batch_union([s1_sculpted] + s2_adds), s2_cuts)
    body = batch_union([body, ribs_add])
    body = keep_main_island(clamp_z0_flat(slice_above_z(body, 0.0)))
    return body, {"caliber": 76, "balcony_z_mm": BALC_Z, "role": "slide_over_mid", "vdb": vdb_stats}


# ==============================================================================
# CF07 V2: Twin-Can Horizontal Boiler Cradle (Concrete Plinth + Gauges/Pipes/Wheels)
# ==============================================================================
def build_cf07_v2() -> Tuple[mf.Manifold, Dict[str, Any]]:
    CAN_Y = 43.5
    CAN_CZ = 43.2
    CATWALK_Z = 52.0
    SADDLE_TOP = 33.5

    # Stream 1: Board-Formed Concrete Foundation Plinth + 3 Saddle Bolsters + 6 Buttress Piers + End Stops + Spine!
    plinth = loft_rings_manifold([
        np.asarray([(-76, -77, 0), (77, -77, 0), (77, 77, 0), (-76, 77, 0)], dtype=np.float64),
        np.asarray([(-76, -77, 5.2), (77, -77, 5.2), (77, 77, 5.2), (-76, 77, 5.2)], dtype=np.float64),
        np.asarray([(-72, -73, 10.5), (73, -73, 10.5), (73, 73, 10.5), (-72, 73, 10.5)], dtype=np.float64),
    ], cap_start=True, cap_end=True)

    s1_adds: List[mf.Manifold] = [plinth]
    s1_cuts: List[mf.Manifold] = []
    for sx in (-46.0, -4.0, 38.0):
        s1_adds.append(chamfered_z_prism(14.5, 146.0, SADDLE_TOP - 4.0, ch_xy=2.2, ch_top=1.6).translate([sx, 0.0, 4.0]))
        pier = build_stepped_buttress_pier(depth_x=14.0, width_y=12.8, height_z=SADDLE_TOP - 2.0, top_depth_x=5.8)
        for sy in (-1.0, 1.0):
            s1_adds.append(pier.translate([67.0, 0.0, 0.0]).rotate([0.0, 0.0, 90.0 * sy]).translate([sx, 0.0, 0.0]))
    for gx in (-25.0, 17.0):
        s1_cuts.append(box_xyz(gx - 0.85, gx + 0.85, -73.0, 73.0, 9.5, 12.0))
    for ex in (-64.5, 57.0):
        s1_adds.append(chamfered_z_prism(9.2, 142.0, 34.0, ch_xy=2.2, ch_top=1.6).translate([ex, 0.0, 4.0]))
    spine_pts = [
        (-10.5, 8.0), (10.5, 8.0), (10.5, CATWALK_Z - 11.0), (17.2, CATWALK_Z - 3.2),
        (17.2, CATWALK_Z), (-17.2, CATWALK_Z), (-17.2, CATWALK_Z - 3.2), (-10.5, CATWALK_Z - 11.0),
    ]
    s1_adds.append(extrude_yz_profile(spine_pts, -64.0, 57.5))
    # Pre-rough twin horizontal cradle pockets before VDB so concrete edges chip naturally, then re-cut exact bore post-VDB!
    for sy in (-1.0, 1.0):
        s1_cuts.append(mf.Manifold.cylinder(124.2, CAN66_BORE_R - 0.8, CAN66_BORE_R - 0.8, 64).rotate([0.0, 90.0, 0.0]).translate([-62.1, sy * CAN_Y, CAN_CZ]))

    s1_sculpted, vdb_stats = sculpt_industrial_openvdb(
        batch_diff(batch_union(s1_adds), s1_cuts),
        preset="board_formed_concrete",
        voxel_size=0.24,
        target_tris=125_000,
        intensity=1.00,
        protect_z_bands=[(CATWALK_Z - 0.7, CATWALK_Z + 1.0)],
        seed=507,
    )

    # Stream 2: Crisp Forged Steel Saddle Straps, Half-Cuffs, Checkerplate Catwalk, Needle Gauges, 36-seg Handwheels & 32-seg Pipes!
    s2_adds: List[mf.Manifold] = []
    s2_cuts: List[mf.Manifold] = []

    wb_z = build_washer_hex_bolt(r_nut=1.1, proud_mm=0.95, axis="+Z")
    for sx in (-46.0, -4.0, 38.0):
        s2_adds.append(chamfered_z_prism(18.8, 150.0, SADDLE_TOP - 8.0, ch_xy=2.6, ch_top=1.6).translate([sx, 0.0, 5.0]))
        for sy in (-1.0, 1.0):
            s2_adds.append(wb_z.translate([sx, sy * 71.5, SADDLE_TOP - 0.1]))
            s2_adds.append(wb_z.translate([sx + 16.0, sy * 70.5, 10.4]))
            s2_adds.append(build_weld_bead_seam([(sx - 9.4, sy * 50.0, 10.5), (sx - 9.4, sy * 70.0, 10.5)], bead_r=0.78, pitch_mm=1.8, seed=571))

    for ex in (-64.5, 57.0):
        for sy in (-1.0, 1.0):
            cuff = mf.Manifold.cylinder(11.2, CAN66_BORE_R + 4.5, CAN66_BORE_R + 4.5, 64).rotate([0.0, 90.0, 0.0]).translate([ex - 5.6, sy * CAN_Y, CAN_CZ])
            cuff = cuff ^ box_xyz(ex - 6.6, ex + 6.6, sy * CAN_Y - 40.0, sy * CAN_Y + 40.0, 4.0, 38.0)
            s2_adds.append(cuff)

    # Paired 2-bar CHECKERPLATE catwalk spine + bolted side curbs
    s2_adds.append(build_checkerplate_rect(-60.0, 53.5, -13.2, 13.2, CATWALK_Z, pitch=4.2, stud_len=2.8, stud_w=1.15, stud_h=0.58))
    for sy in (-1.0, 1.0):
        s2_adds.append(chamfered_z_prism(119.0, 3.0, 4.6, ch_xy=0.5, ch_top=0.6).translate([-3.0, sy * 15.6, CATWALK_Z - 0.5]))
        for bx in (-58.0, -32.0, -6.0, 20.0, 46.0):
            s2_adds.append(chamfered_z_prism(4.4, 4.2, 6.2, ch_xy=0.6, ch_top=0.7).translate([bx, sy * 15.6, CATWALK_Z - 0.5]))

    # HERO FRONT VALVE MANIFOLD (crisp forged steel housing + continuous base weld + UNBURIED TWIN NEEDLE GAUGES + 36-SEG DUAL HANDWHEELS!)
    man_block = chamfered_z_prism(19.0, 32.0, 38.0, ch_xy=2.4, ch_top=1.8).translate([66.5, 0.0, 4.0])
    man_cap = chamfered_z_prism(15.0, 26.0, 5.5, ch_xy=1.6, ch_top=1.2).translate([65.5, 0.0, 41.0])
    s2_adds.extend([man_block, man_cap])
    s2_adds.append(build_weld_bead_seam([(75.6, -15.5, 10.6), (75.6, 15.5, 10.6)], bead_r=0.78, pitch_mm=0.66, seed=572))
    s2_adds.append(mf.Manifold.cylinder(4.5, 2.8, 2.6, 28).translate([65.5, 0.0, 45.8]))
    s2_adds.append(build_hires_valve_wheel(radius_mm=8.0, rim_r=1.25, n_spokes=5).translate([65.5, 0.0, 49.0]))
    # Mounted proud of man_block front face (X=76.0) -> X_dial=78.1 so hollow dial, outer pips & bold raised needles are 100% UNBURIED!
    s2_adds.append(build_detailed_pressure_gauge(bezel_r=4.2, depth_x=4.6, needle_deg=36.0).translate([75.2, -7.2, 34.5]))
    s2_adds.append(build_detailed_pressure_gauge(bezel_r=4.2, depth_x=4.6, needle_deg=-52.0).translate([75.2, 7.2, 34.5]))

    for sy in (-1.0, 1.0):
        elb = build_hires_90deg_elbow_pipe(bend_r=15.5, pipe_r=5.2, z_center=22.5, straight_a=3.5, straight_b=14.5, grounded_to_z0=True)
        if sy > 0:
            elb = elb.mirror([0, 1, 0])
        s2_adds.append(elb.translate([55.5, sy * CAN_Y, 0.0]))
        s2_adds.append(mf.Manifold.cylinder(4.6, 9.0, 9.0, 32).rotate([0.0, 90.0, 0.0]).translate([58.0, sy * CAN_Y, 22.5]))

    w_boss = mf.Manifold.cylinder(5.5, 4.6, 3.8, 32).rotate([0.0, 90.0, 0.0]).translate([73.8, 0.0, 21.0])
    wheel = build_hires_valve_wheel(radius_mm=10.2, rim_r=1.42, n_spokes=5).rotate([0.0, 90.0, 0.0]).translate([78.6, 0.0, 21.0])
    w_prop = extrude_xz_profile([(72.5, 6.0), (79.2, 12.2), (79.2, 17.0), (72.5, 17.0)], -2.4, 2.4)
    s2_adds.extend([w_boss, wheel, w_prop])

    # REAR (-X) 360-DEGREE TRANSFER PIPE MANIFOLD + LOUVER + BOLTED SADDLE RIBS + INSPECTION CAPS!
    s2_adds.append(build_recessed_louver_panel(width_y=20.0, height_z=14.0, depth_x=4.5, n_slats=4).rotate([0.0, 0.0, 180.0]).translate([-67.5, 0.0, 21.5]))
    s2_adds.append(mf.Manifold.cylinder(96.0, 4.0, 4.0, 32).rotate([90.0, 0.0, 0.0]).translate([-71.0, 48.0, 14.0]))
    s2_adds.append(box_xyz(-73.5, -68.5, -48.0, 48.0, 4.0, 13.0))
    wb_nx = build_washer_hex_bolt(r_nut=0.92, proud_mm=0.85, axis="-X")
    for sy in (-1.0, 1.0):
        s2_adds.append(mf.Manifold.cylinder(4.5, 8.2, 7.6, 32).rotate([0.0, -90.0, 0.0]).translate([-68.2, sy * CAN_Y, 18.0]))
        s2_adds.append(chamfered_z_prism(4.2, 28.0, 4.2, ch_xy=0.7, ch_top=0.8).translate([-68.2, sy * CAN_Y, 27.0]))
        for b_ang in (0.0, 60.0, 120.0, 180.0, 240.0, 300.0):
            ba = math.radians(b_ang)
            s2_adds.append(wb_nx.translate([-72.7, sy * CAN_Y + 5.4 * math.cos(ba), 18.0 + 5.4 * math.sin(ba)]))

    # Post-VDB mathematically exact twin horizontal Ø66.9 mm Coke can cradles!
    for sy in (-1.0, 1.0):
        s2_cuts.append(mf.Manifold.cylinder(124.2, CAN66_BORE_R, CAN66_BORE_R, 72).rotate([0.0, 90.0, 0.0]).translate([-62.1, sy * CAN_Y, CAN_CZ]))

    body = batch_diff(batch_union([s1_sculpted] + s2_adds), s2_cuts)
    body = _orient_front_to_neg_y(body)
    body = keep_main_island(clamp_z0_flat(slice_above_z(body, 0.0)))
    body = safe_embed_shield(body, shield_w_mm=24.0)
    return body, {"caliber": 66, "can_count": 2, "top_can_z_mm": round(CAN_CZ + 33.02, 1), "role": "connection_horizontal", "vdb": vdb_stats}


# ==============================================================================
# CF08 V2: Universal Spanned Truss Catwalk Bridge (Cast Steel + Welded Checkerplate)
# ==============================================================================
def build_cf08_v2() -> Tuple[mf.Manifold, Dict[str, Any]]:
    LEN_X = 160.0
    WID_Y = 66.0
    DECK_Z = 8.8
    WALL_H = 19.5

    # Stream 1: Refined Rolled/Cast Steel Bridge Deck Slab ONLY (strict Z-top protection -> ZERO deck bleed!)
    # Keep thin 4mm Warren-truss V-struts razor-crisp in Stream 2 forged steel so strut silhouettes NEVER chew!
    deck = chamfered_z_prism(LEN_X - 14.0, WID_Y, DECK_Z, ch_xy=2.5, ch_top=1.0)
    s1_sculpted, vdb_stats = sculpt_industrial_openvdb(
        deck,
        preset="cast_steel_armor",
        voxel_size=0.19,
        target_tris=75_000,
        intensity=0.35,
        protect_z_bands=[(0.0, 2.2), (DECK_Z - 1.4, DECK_Z + 1.5)],
        protect_boxes=[(-82.0, -63.0, -34.0, 34.0, 0.0, 12.0), (63.0, 82.0, -34.0, 34.0, 0.0, 12.0)],
        seed=508,
    )

    # Stream 2: Razor-Crisp Warren Truss V-Strut Girder Webs, CanLock Bearing Shoes, Flanged Chords, Washered Node Gussets & 3-Bay Checkerplate!
    s2_adds: List[mf.Manifold] = []
    s2_cuts: List[mf.Manifold] = []

    for sy in (-1.0, 1.0):
        y_center = sy * 29.5
        web_xz = [(-64.0, DECK_Z - 1.0), (64.0, DECK_Z - 1.0), (46.0, DECK_Z + WALL_H), (-46.0, DECK_Z + WALL_H)]
        web_m = extrude_xz_profile(web_xz, y_center - 2.0, y_center + 2.0)
        w_cuts: List[mf.Manifold] = []
        for wx in (-44.0, -22.0, 0.0, 22.0, 44.0):
            w_cuts.append(extrude_xz_profile([(wx - 9.0, DECK_Z + 3.4), (wx + 9.0, DECK_Z + 3.4), (wx, DECK_Z + 14.0)], y_center - 5.0, y_center + 5.0))
        for ix in (-33.0, -11.0, 11.0, 33.0):
            w_cuts.append(extrude_xz_profile([(ix, DECK_Z + 6.8), (ix + 7.2, DECK_Z + 14.4), (ix, DECK_Z + 16.4), (ix - 7.2, DECK_Z + 14.4)], y_center - 5.0, y_center + 5.0))
        s2_adds.append(batch_diff(web_m, w_cuts))

    wb_z = build_washer_hex_bolt(r_nut=1.0, proud_mm=0.90, axis="+Z")
    for sx in (-1.0, 1.0):
        s2_adds.append(chamfered_z_prism(11.5, WID_Y - 3.5, DECK_Z + 1.5, ch_xy=1.8, ch_top=0.9).translate([sx * (LEN_X * 0.5 - 12.5), 0.0, 0.0]))
        s2_adds.append(chamfered_z_prism(11.8, 15.6, DECK_Z - 2.4, ch_xy=1.4, ch_top=0.7).translate([sx * (LEN_X * 0.5 - 5.2), 0.0, 0.0]))
        s2_adds.append(chamfered_z_prism(10.5, 29.0, DECK_Z - 3.6, ch_xy=1.5, ch_top=0.7).translate([sx * (LEN_X * 0.5 - 6.0), 0.0, 0.0]))
        s2_cuts.append(mf.Manifold.cylinder(MAGNET_H + 0.6, MAGNET_R, MAGNET_R, 36).translate([sx * (LEN_X * 0.5 - 4.8), 0.0, -0.2]))
        for sy in (-1.0, 1.0):
            s2_adds.append(chamfered_z_prism(9.5, 8.8, DECK_Z + 6.4, ch_xy=1.2, ch_top=1.1).translate([sx * (LEN_X * 0.5 - 13.5), sy * 28.0, 0.0]))
            for by in (12.5, 20.5):
                s2_adds.append(wb_z.translate([sx * (LEN_X * 0.5 - 11.8), sy * by, DECK_Z + 1.4]))

    for sy in (-1.0, 1.0):
        y_center = sy * 29.5
        ax = "+Y" if sy > 0 else "-Y"
        wb_y = build_washer_hex_bolt(r_nut=0.92, proud_mm=0.88, axis=ax)
        top_chord_yz = [
            (y_center - 2.0, DECK_Z + WALL_H - 3.6), (y_center + 2.0, DECK_Z + WALL_H - 3.6),
            (y_center + 3.8, DECK_Z + WALL_H - 1.8), (y_center + 3.8, DECK_Z + WALL_H + 0.6),
            (y_center + 2.6, DECK_Z + WALL_H + 1.7), (y_center - 2.6, DECK_Z + WALL_H + 1.7),
            (y_center - 3.8, DECK_Z + WALL_H + 0.6), (y_center - 3.8, DECK_Z + WALL_H - 1.8),
        ]
        s2_adds.append(extrude_yz_profile(top_chord_yz, -46.8, 46.8))
        s2_adds.append(chamfered_z_prism(128.0, 7.6, 4.2, ch_xy=0.8, ch_top=0.8).translate([0.0, y_center, DECK_Z - 1.0]))

        for gx in (-44.0, -22.0, 0.0, 22.0, 44.0):
            s2_adds.append(double_bevel_box(9.2, 8.0, 6.4, ch_bot=1.0, ch_top=0.9).translate([gx, y_center, DECK_Z - 0.5]))
            s2_adds.append(double_bevel_box(8.8, 7.8, 5.8, ch_bot=1.9, ch_top=0.9).translate([gx, y_center, DECK_Z + WALL_H - 4.8]))
            for dx_b in (-2.2, 0.0, 2.2):
                s2_adds.append(wb_y.translate([gx + dx_b, y_center + sy * 4.0, DECK_Z + 2.0]))
            for dx_b in (-1.8, 1.8):
                s2_adds.append(wb_y.translate([gx + dx_b, y_center + sy * 3.9, DECK_Z + WALL_H - 2.0]))

        s2_adds.append(mf.Manifold.cylinder(122.0, 3.0, 3.0, 28).rotate([0.0, 90.0, 0.0]).translate([-61.0, sy * 32.8, 3.5]))
        for rx in np.linspace(-55.0, 55.0, 11):
            s2_adds.append(wb_y.translate([float(rx), sy * 33.0, 6.8]))
        s2_adds.append(build_weld_bead_seam([(-64.0, sy * 25.5, DECK_Z + 0.2), (64.0, sy * 25.5, DECK_Z + 0.2)], bead_r=0.72, pitch_mm=0.64, seed=581 + int(sy)))

    # 3-Bay Paired 2-Bar CHECKERPLATE walkway decks w/ flat backing plate + bolted transverse floor-beam dividers!
    for bay_x0, bay_x1 in [(-63.8, -24.2), (-19.8, 19.8), (24.2, 63.8)]:
        s2_adds.append(build_checkerplate_rect(bay_x0, bay_x1, -23.0, 23.0, DECK_Z, pitch=4.2, stud_len=2.8, stud_w=1.15, stud_h=0.58))
    wb_dz = build_washer_hex_bolt(r_nut=0.80, proud_mm=0.72, axis="+Z")
    for bx in (-66.0, -22.0, 22.0, 66.0):
        s2_adds.append(chamfered_z_prism(4.0, 51.0, 1.5, ch_xy=0.4, ch_top=0.45).translate([bx, 0.0, DECK_Z - 0.2]))
        for by in (-18.0, 0.0, 18.0):
            s2_adds.append(wb_dz.translate([bx, by, DECK_Z + 1.25]))
    for sy in (-1.0, 1.0):
        s2_adds.append(chamfered_z_prism(134.0, 2.2, 1.3, ch_xy=0.3, ch_top=0.35).translate([0.0, sy * 24.4, DECK_Z - 0.2]))

    body = batch_diff(batch_union([s1_sculpted] + s2_adds), s2_cuts)
    body = keep_main_island(clamp_z0_flat(slice_above_z(body, 0.0)))
    body = safe_embed_shield(body, shield_w_mm=20.0)
    return body, {"caliber": "universal", "clear_width_mm": 50.0, "length_mm": LEN_X, "role": "connection_bridge", "vdb": vdb_stats}


# ==============================================================================
# CF09 V2: Curved-Saddle Airlock & Ladder Rig (Cast-Steel Saddle + High-Res Door)
# ==============================================================================
def build_cf09_v2() -> Tuple[mf.Manifold, Dict[str, Any]]:
    H = 72.0
    CAN_R = 33.25
    CENTER_X = -CAN_R

    # Stream 1: 72-seg Anti-Faceted Cast-Steel Curved Saddle Hull!
    n_arc = 72
    angs = np.linspace(math.radians(-52.0), math.radians(54.0), n_arc)

    def _curved_profile_shell(r_in: float, profile_rz: Sequence[Tuple[float, float]]) -> mf.Manifold:
        rings: List[np.ndarray] = []
        for r_out, z_v in profile_rz:
            pts_xy = [(CENTER_X + r_out * math.cos(a), r_out * math.sin(a)) for a in angs]
            pts_xy += [(CENTER_X + r_in * math.cos(a), r_in * math.sin(a)) for a in reversed(angs)]
            rings.append(np.asarray([(x, y, z_v) for x, y in pts_xy], dtype=np.float64))
        return loft_rings_manifold(rings, cap_start=True, cap_end=True)

    saddle = _curved_profile_shell(CAN_R - 1.5, [
        (CAN_R + 11.4, 0.0), (CAN_R + 11.4, 4.6), (CAN_R + 8.6, 7.4),
        (CAN_R + 8.6, H - 8.5), (CAN_R + 11.6, H - 5.5), (CAN_R + 11.6, H - 1.2), (CAN_R + 10.2, H),
    ])
    s1_sculpted, vdb_stats = sculpt_industrial_openvdb(
        saddle,
        preset="cast_steel_armor",
        voxel_size=0.19,
        target_tris=115_000,
        intensity=0.72,
        protect_cylinders=[(CENTER_X, 0.0, CAN_R + 1.6)],
        protect_z_bands=[(0.0, 2.2), (H - 2.2, H + 1.0)],
        seed=509,
    )

    # Stream 2: High-Res Welded Submarine Bulkhead Door + 3-Hoop Safety-Cage Ladder + Washered Cornice Bolts!
    s2_adds: List[mf.Manifold] = []
    s2_cuts: List[mf.Manifold] = []

    door = build_hires_bulkhead_door(width_y=33.5, height_z=56.0, depth_x=15.8, with_brow_visor=True, with_wheel=True)
    s2_adds.append(door.translate([-2.5, -8.5, 0.0]))
    s2_adds.append(build_recessed_louver_panel(width_y=25.0, height_z=7.8, depth_x=4.8, n_slats=3).translate([11.4, -8.5, 59.8]))
    for sy in (-1.0, 1.0):
        s2_adds.append(build_weld_bead_seam([(7.8, -8.5 + sy * 17.6, 5.5), (7.8, -8.5 + sy * 17.6, 55.0)], bead_r=0.82, pitch_mm=1.6, seed=591 + int(sy)))

    s2_adds.append(mf.Manifold.cylinder(H - 6.0, 2.9, 2.9, 28).translate([-1.5, -27.2, 3.0]))
    for cz in (10.0, 27.0, 44.0, 61.0):
        s2_adds.append(double_bevel_box(7.2, 7.6, 4.8, ch_bot=1.4, ch_top=0.9).translate([-3.5, -27.2, cz]))

    ladder = build_support_free_industrial_ladder(height_z=H - 1.5, width_y=17.2, rung_pitch=8.2, rail_r=2.0, with_upper_cage=True)
    lad_ang = 28.0
    lx = CENTER_X + (CAN_R + 9.2) * math.cos(math.radians(lad_ang))
    ly = (CAN_R + 9.2) * math.sin(math.radians(lad_ang))
    s2_adds.append(ladder.rotate([0.0, 0.0, lad_ang]).translate([lx, ly, 0.0]))

    wb_x = build_washer_hex_bolt(r_nut=0.98, proud_mm=0.90, axis="+X")
    for rz in (2.5, H - 3.2):
        for r_deg in np.linspace(-44.0, 46.0, 12):
            ra = math.radians(float(r_deg))
            bx = CENTER_X + (CAN_R + 11.6) * math.cos(ra)
            by = (CAN_R + 11.6) * math.sin(ra)
            s2_adds.append(wb_x.rotate([0.0, 0.0, float(r_deg)]).translate([bx, by, rz]))

    # Post-VDB mathematically exact concave R=33.25 mm Coke hull curvature + 7 vertical glue channels!
    s2_cuts.append(mf.Manifold.cylinder(H + 12.0, CAN_R, CAN_R, 96).translate([CENTER_X, 0.0, -6.0]))
    for g_deg in (-36.0, -24.0, -12.0, 0.0, 12.0, 24.0, 36.0):
        ga = math.radians(g_deg)
        s2_cuts.append(mf.Manifold.cylinder(H - 8.0, 0.95, 0.95, 12).translate([CENTER_X + (CAN_R + 0.4) * math.cos(ga), (CAN_R + 0.4) * math.sin(ga), 4.0]))

    body = batch_diff(batch_union([s1_sculpted] + s2_adds), s2_cuts)
    body = _orient_front_to_neg_y(body)
    body = keep_main_island(clamp_z0_flat(slice_above_z(body, 0.0)))
    return body, {"caliber": 66, "saddle_r_mm": CAN_R, "role": "glue_on_curved_hull", "vdb": vdb_stats}


# ==============================================================================
# CF10 V2: Top-Glue Reactor Pressure Dome (Cast-Steel Shingles + Needle Gauges)
# ==============================================================================
def build_cf10_v2() -> Tuple[mf.Manifold, Dict[str, Any]]:
    BASE_R = 42.5
    DOME_R = 36.5
    CROWN_Z = 40.5

    dome = stepped_cylinder_hull([
        (BASE_R, 0.0), (BASE_R, 4.8), (BASE_R - 2.4, 7.0), (DOME_R + 1.8, 7.0),
        (DOME_R + 0.4, 15.0), (DOME_R - 1.0, 15.8),
        (DOME_R + 0.6, 17.8), (DOME_R + 0.6, 20.0),
        (DOME_R - 3.6, 24.5), (DOME_R - 5.0, 25.4), (DOME_R - 4.4, 26.8),
        (DOME_R - 11.4, 33.5), (DOME_R - 12.8, 34.4), (DOME_R - 12.4, 35.6),
        (18.0, CROWN_Z),
    ], segs=96)

    s1_sculpted, vdb_stats = sculpt_industrial_openvdb(
        dome,
        preset="cast_steel_armor",
        voxel_size=0.19,
        target_tris=120_000,
        intensity=0.16,
        protect_z_bands=[(0.0, 5.2), (CROWN_Z - 0.8, CROWN_Z + 5.0)],
        seed=610,
    )

    s2_adds: List[mf.Manifold] = []
    rib_pts_xz = [
        (DOME_R - 3.0, 4.0), (DOME_R + 3.2, 4.0), (DOME_R + 2.6, 12.5),
        (DOME_R + 0.4, 19.5), (DOME_R - 4.2, 26.5), (DOME_R - 10.6, 33.2),
        (19.0, CROWN_Z - 0.8), (14.5, CROWN_Z - 0.8),
    ]
    rib = extrude_xz_profile(rib_pts_xz, -2.6, 2.6)
    for i in range(8):
        s2_adds.append(rib.rotate([0.0, 0.0, i * 45.0 + 22.5]))

    s2_adds.append(build_bolted_base_anchor_lugs(r_skirt=BASE_R - 0.5, n_lugs=8, lug_len=5.8, lug_w=8.6, lug_h=5.2, rot_offset_deg=22.5))
    s2_adds.append(build_weld_ring_xy(r=DOME_R + 1.9, z=7.0, bead_r=0.80, pitch_mm=1.65, seed=612))

    s2_adds.append(_washer_bolt_ring_radial(DOME_R + 0.6, 18.8, n=24, r_nut=0.95, proud_mm=0.90, rot_offset_deg=7.5))
    s2_adds.append(_washer_bolt_ring_radial(DOME_R - 4.2, 27.6, n=24, r_nut=0.95, proud_mm=0.90, rot_offset_deg=7.5))
    s2_adds.append(_washer_bolt_ring_radial(DOME_R - 10.2, 33.2, n=16, r_nut=0.95, proud_mm=0.90, rot_offset_deg=11.25))
    s2_adds.append(_washer_bolt_ring_z(BASE_R - 2.4, 4.8, n=24, r_nut=1.05, proud_mm=0.95))

    louver_bay = build_recessed_louver_panel(width_y=15.5, height_z=11.0, depth_x=6.8, n_slats=4)
    upper_vent = build_recessed_louver_panel(width_y=12.5, height_z=6.8, depth_x=5.6, n_slats=2)
    for ang in (45.0, 135.0, 225.0, 315.0):
        s2_adds.append(louver_bay.translate([DOME_R - 5.6, 0.0, 8.6]).rotate([0.0, 0.0, ang]))
        s2_adds.append(upper_vent.translate([DOME_R - 10.8, 0.0, 23.2]).rotate([0.0, 0.0, ang]))

    for az_deg, sc_h, sc_r in [(100.0, 28.0, 4.5), (128.0, 32.5, 5.1), (156.0, 25.5, 4.3)]:
        stack = stepped_cylinder_hull([
            (sc_r + 2.8, 0.0), (sc_r + 2.8, 4.4), (sc_r + 1.2, 6.2), (sc_r, 7.2),
            (sc_r, sc_h - 11.5), (sc_r + 1.5, sc_h - 10.2), (sc_r + 1.5, sc_h - 8.6),
            (sc_r, sc_h - 7.6), (sc_r, sc_h - 6.2), (sc_r + 1.5, sc_h - 5.0),
            (sc_r + 1.5, sc_h - 3.6), (sc_r + 0.4, sc_h - 2.6), (sc_r + 2.0, sc_h - 1.4), (sc_r + 1.4, sc_h),
        ], segs=36)
        bore = mf.Manifold.cylinder(9.5, sc_r - 1.5, sc_r - 1.5, 36).translate([0.0, 0.0, sc_h - 7.2])
        w_ring = build_weld_ring_xy(r=sc_r + 2.7, z=4.3, bead_r=0.68, n_override=18, seed=620)
        stack = (batch_union([stack, w_ring]) - bore).rotate([0.0, 27.0, 0.0]).translate([21.5, 0.0, 18.0]).rotate([0.0, 0.0, az_deg])
        s2_adds.append(stack)

    # Refined cast-steel console housing (matches 0.36 fine rolled/cast dome!) + UNBURIED TWIN NEEDLE GAUGES!
    console = chamfered_z_prism(16.0, 22.5, 25.0, ch_xy=2.2, ch_top=1.8).translate([DOME_R - 1.0, 0.0, 0.0])
    console_sculpted, _ = sculpt_industrial_openvdb(
        console,
        preset="cast_steel_armor",
        voxel_size=0.20,
        target_tris=32_000,
        intensity=0.28,
        protect_z_bands=[(0.0, 2.0), (23.8, 25.5)],
        seed=631,
    )
    s2_adds.append(console_sculpted)
    for sy in (-1.0, 1.0):
        s2_adds.append(build_weld_bead_seam([(DOME_R + 0.6, sy * 11.4, 5.2), (DOME_R - 1.5, sy * 11.4, 24.0)], bead_r=0.78, pitch_mm=0.68, seed=630 + int(sy)))
    for sy in (-1.0, 1.0):
        elb = build_hires_90deg_elbow_pipe(bend_r=10.5, pipe_r=3.7, z_center=9.8, straight_a=3.0, straight_b=6.5, grounded_to_z0=True)
        if sy > 0:
            elb = elb.mirror([0, 1, 0])
        s2_adds.append(elb.translate([DOME_R - 5.5, sy * 20.8, 0.0]))

    # Mounted proud of console front face (X = DOME_R + 7.0) -> X_dial = DOME_R + 9.3 so hollow dial, ticks & raised needles are 100% UNBURIED!
    s2_adds.append(build_detailed_pressure_gauge(bezel_r=4.2, depth_x=4.6, needle_deg=48.0).translate([DOME_R + 6.4, -5.6, 20.5]))
    s2_adds.append(build_detailed_pressure_gauge(bezel_r=4.2, depth_x=4.6, needle_deg=-132.0).translate([DOME_R + 6.4, 5.6, 20.5]))

    w_boss = mf.Manifold.cylinder(4.8, 3.9, 3.3, 32).rotate([0.0, 90.0, 0.0]).translate([DOME_R + 4.5, 0.0, 10.5])
    wheel = build_hires_valve_wheel(radius_mm=7.6, rim_r=1.22, n_spokes=5).rotate([0.0, 90.0, 0.0]).translate([DOME_R + 8.8, 0.0, 10.5])
    w_prop = extrude_xz_profile([(DOME_R + 2.5, 0.0), (DOME_R + 9.4, 3.6), (DOME_R + 9.4, 6.8), (DOME_R + 2.5, 6.8)], -2.0, 2.0)
    s2_adds.extend([w_boss, wheel, w_prop])

    s2_adds.append(build_spoked_turbine_hatch(r_outer=18.8, r_hole=8.2, z_deck=CROWN_Z + 0.2, n_spokes=6, with_center_hub=True))
    s2_adds.append(build_weld_ring_xy(r=19.2, z=CROWN_Z + 0.2, bead_r=0.72, n_override=42, seed=640))

    combined = batch_union([s1_sculpted] + s2_adds)
    mag_cut = mf.Manifold.cylinder(MAGNET_H + 0.6, MAGNET_R, MAGNET_R, 36).translate([0.0, 0.0, CROWN_Z + 3.9 - MAGNET_H])
    body = _orient_front_to_neg_y(combined - mag_cut)
    body = keep_main_island(clamp_z0_flat(slice_above_z(body, 0.0)))
    body = safe_embed_shield(body, shield_w_mm=22.0)
    return body, {"caliber": "top_universal", "base_od_mm": BASE_R * 2.0, "role": "glue_on_top", "vdb": vdb_stats}


# ==============================================================================
# V2 Suite Registry + Flat-Shaded 4x Macro Audit Renderer + 3MF Packager
# ==============================================================================
SPECS_V2: List[Dict[str, Any]] = [
    {"id": "CF01", "slug": "buttressed_silo_plinth_coke", "title": "Buttressed Silo Foundation Plinth", "material": "Board-Formed Concrete + Welded Steel", "target_object": "Coke/Tallboy Can (Ø66mm)", "role": "END (Bottom)", "builder": build_cf01_v2, "hero_azim": -32.0, "hero_elev": 28.0, "macro_target": [18, -46, 20], "macro_dist": 98, "macro_az": -28, "macro_el": 19},
    {"id": "CF02", "slug": "command_bastion_crown_coke", "title": "Cantilevered Command Bastion Crown", "material": "Board-Formed Concrete + Checkerplate", "target_object": "Coke/Tallboy Can (Ø66mm)", "role": "END (Top)", "builder": build_cf02_v2, "hero_azim": -36.0, "hero_elev": 30.0, "macro_target": [14, -40, 38], "macro_dist": 108, "macro_az": -24, "macro_el": 29},
    {"id": "CF03", "slug": "megatower_gatehouse_plinth_pringles", "title": "Pringles Megatower Gatehouse Plinth", "material": "Board-Formed Concrete + High-Res Pipes", "target_object": "Pringles/Soup Can (Ø76mm)", "role": "END (Bottom)", "builder": build_cf03_v2, "hero_azim": -30.0, "hero_elev": 27.0, "macro_target": [38, -50, 21], "macro_dist": 122, "macro_az": -42, "macro_el": 22},
    {"id": "CF04", "slug": "flak_sponson_bastion_crown_pringles", "title": "Pringles Flak-Sponson Bastion Crown", "material": "Board-Formed Concrete + Steel Turret", "target_object": "Pringles/Soup Can (Ø76mm)", "role": "END (Top)", "builder": build_cf04_v2, "hero_azim": -38.0, "hero_elev": 31.0, "macro_target": [26, -28, 42], "macro_dist": 115, "macro_az": -32, "macro_el": 31},
    {"id": "CF05", "slug": "midbody_sniper_balcony_coke", "title": "Mid-Body Slip-On Sniper Balcony Girdle", "material": "Cast-Steel Armor + Checkerplate", "target_object": "Coke/Tallboy Can (Ø66mm)", "role": "SLIDE-OVER (Mid)", "builder": build_cf05_v2, "hero_azim": -34.0, "hero_elev": 28.0, "macro_target": [24, -42, 32], "macro_dist": 105, "macro_az": -30, "macro_el": 26},
    {"id": "CF06", "slug": "exotruss_walkring_sleeve_pringles", "title": "Pringles Exo-Truss Walk-Ring Sleeve", "material": "Cast-Steel Drum + Smooth Gothic Arches", "target_object": "Pringles/Soup Can (Ø76mm)", "role": "SLIDE-OVER (Mid)", "builder": build_cf06_v2, "hero_azim": -40.0, "hero_elev": 24.0, "macro_target": [24, -36, 42], "macro_dist": 110, "macro_az": -30, "macro_el": 23},
    {"id": "CF07", "slug": "twincan_horizontal_boiler_cradle", "title": "Twin-Can Horizontal Boiler Cradle", "material": "Concrete Plinth + Twin Needle Gauges", "target_object": "2x Horizontal Coke (Ø66mm)", "role": "CONNECTION (Horiz)", "builder": build_cf07_v2, "hero_azim": -32.0, "hero_elev": 29.0, "macro_target": [6, -66, 33], "macro_dist": 115, "macro_az": -18, "macro_el": 26},
    {"id": "CF08", "slug": "universal_truss_catwalk_bridge", "title": "Universal Spanned Truss Catwalk Bridge", "material": "Cast-Steel Warren Truss + Checkerplate", "target_object": "Any Can <-> Any Can", "role": "CONNECTION (Bridge)", "builder": build_cf08_v2, "hero_azim": -34.0, "hero_elev": 30.0, "macro_target": [0, -24, 14], "macro_dist": 105, "macro_az": -26, "macro_el": 26},
    {"id": "CF09", "slug": "curved_saddle_airlock_ladder_coke", "title": "Curved-Saddle Airlock & Ladder Rig", "material": "Cast-Steel Hull + High-Res Bulkhead", "target_object": "Coke Curved Hull (R33mm)", "role": "GLUE-ON (Curved)", "builder": build_cf09_v2, "hero_azim": -28.0, "hero_elev": 22.0, "rear_azim": 148.0, "rear_elev": 22.0, "macro_target": [2, -12, 34], "macro_dist": 102, "macro_az": -34, "macro_el": 20},
    {"id": "CF10", "slug": "top_glue_reactor_dome_cupola", "title": "Top-Glue Reactor Pressure Dome Cupola", "material": "Cast-Steel Shingles + Needle Gauges", "target_object": "Top Lid / Command Deck", "role": "GLUE-ON (Top)", "builder": build_cf10_v2, "hero_azim": -32.0, "hero_elev": 28.0, "macro_target": [4, -30, 21], "macro_dist": 86, "macro_az": -28, "macro_el": 20},
]


BLENDER_FLAT_MACRO_SCRIPT = r'''
import bpy, json, math, sys
from mathutils import Vector

cfg = json.loads(open(sys.argv[-1], "r", encoding="utf-8").read())

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
try:
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = True
    scene.cycles.device = "GPU"
except Exception:
    scene.cycles.device = "CPU"

scene.cycles.samples = 34
scene.cycles.use_denoising = True
scene.render.resolution_x = 760
scene.render.resolution_y = 760
scene.render.image_settings.file_format = "PNG"

try:
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
except Exception:
    pass

world = bpy.data.worlds.new("FlatMacroV2")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
if bg:
    bg.inputs["Color"].default_value = (0.042, 0.048, 0.058, 1.0)
    bg.inputs["Strength"].default_value = 0.45

mat = bpy.data.materials.new("HonestFlatClay")
mat.use_nodes = True
bsdf = mat.node_tree.nodes.get("Principled BSDF")
bsdf.inputs["Base Color"].default_value = (0.58, 0.57, 0.54, 1.0)
bsdf.inputs["Roughness"].default_value = 0.52
bsdf.inputs["Metallic"].default_value = 0.02

for job in cfg["jobs"]:
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.wm.stl_import(filepath=job["stl"])
    obj = bpy.context.active_object
    bpy.ops.object.shade_flat()
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    bpy.context.view_layer.update()

    target = Vector(job["target"])
    dist = float(job["dist"])
    az = math.radians(float(job["azim_deg"]))
    el = math.radians(float(job["elev_deg"]))

    def add_light(name, offset, energy, size, color):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        scene.collection.objects.link(lo)
        lo.location = target + Vector(offset)
        lo.rotation_euler = (target - lo.location).to_track_quat("-Z", "Y").to_euler()

    r = dist * 1.4
    e0 = r * r * 5.2
    add_light("RakeKey", (-r * 1.15, -r * 0.55, r * 0.35), e0 * 3.0, dist * 0.45, (1.0, 0.94, 0.86))
    add_light("CoolFill", (r * 1.10, -r * 0.70, r * 0.45), e0 * 0.55, dist * 0.95, (0.80, 0.89, 1.0))
    add_light("RimEdge",  (r * 0.50,  r * 0.95, r * 0.55), e0 * 1.40, dist * 0.50, (1.0, 0.92, 0.82))

    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens = 94.0
    cam_d.clip_start = 0.2
    cam_d.clip_end = 5000.0
    cam_o = bpy.data.objects.new("Cam", cam_d)
    scene.collection.objects.link(cam_o)
    scene.camera = cam_o

    cam_o.location = (
        target.x + dist * math.cos(el) * math.sin(az),
        target.y - dist * math.cos(el) * math.cos(az),
        target.z + dist * math.sin(el),
    )
    cam_o.rotation_euler = (target - cam_o.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = job["out"]
    bpy.ops.render.render(write_still=True)
    print("MACRO4X:", job["out"])
'''


def pack_v2_3mf(summary: Dict[str, Any], out_dir: Path) -> Dict[str, Any]:
    if not summary.get("all_passed"):
        raise RuntimeError(f"Cannot pack V2 3MF: only {summary['passed_count']}/10 passed!")

    out_dir.mkdir(parents=True, exist_ok=True)
    out_3mf = out_dir / "CanForge_V2_Textured_10pc_Upcycled_Can_And_Pringles_Terrain_P2S.3mf"
    color = "#6F747A"
    ov = {k: v for k, v in dict(pack_3mf.PLATE_PRESETS["terrain_standard"]).items() if k != "enable_support"}

    plates_layout = _layout_plates_256(summary["items"])
    plates_spec = []
    for p_idx, pl in enumerate(plates_layout, 1):
        names_short = ", ".join(it["id"] for it, _, _ in pl)
        objs = [(Path(it["stl"]), f"{it['id']}_{it['slug']}_v2", cx, cy, ov, 1, color) for it, cx, cy in pl]
        plates_spec.append((f"Plate {p_idx} - CanForge V2 ({names_short})", color, 1, objs))

    pack_3mf.pack_plates(
        plates_spec,
        filaments=[color],
        out_path=out_3mf,
        title="CanForge V2 Textured - 10pc Modular Coke & Pringles Can Terrain Suite",
        run_audit=False,
        project_overrides={
            "enable_support": "0",
            "support_style": "tree_slim",
            "tree_support_wall_count": "1",
            "support_top_z_distance": "0.3",
            "support_bottom_z_distance": "0.3",
            "support_object_xy_distance": "0.7",
            "support_threshold_angle": "42",
            "support_interface_top_layers": "2",
            "precise_outer_wall": "1",
        },
        quality="standard_020",
    )
    aud = plate_audit.audit_3mf(out_3mf, allow_pip=False, render_3d=True)
    if isinstance(aud, dict) and aud.get("failures"):
        raise RuntimeError(f"3MF Plate Audit FAILED: {aud['failures']}")

    # Sync final V2 STLs into 04_Print_Ready_Final/STLs_V2_Textured/ (and replace main STLs/ cleanly!)
    v2_stl_final = out_dir / "STLs_V2_Textured"
    v2_stl_final.mkdir(parents=True, exist_ok=True)
    main_stl_dir = out_dir / "STLs"
    main_stl_dir.mkdir(parents=True, exist_ok=True)
    for it in summary["items"]:
        src = Path(it["stl"])
        shutil.copy2(src, v2_stl_final / src.name)
        shutil.copy2(src, main_stl_dir / src.name)

    audit_jpg = out_3mf.with_name(out_3mf.stem + "_PlateAudit_3D.jpg")
    print(f"  [PACKED & 3D-AUDITED] {out_3mf.name} ({len(plates_spec)} plates, 0 failures!)")
    return {
        "n_plates": len(plates_spec),
        "3mf": str(out_3mf),
        "plate_audit_jpg": str(audit_jpg),
        "audit_passed": True,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Build, QA-audit, render, and pack the CanForge V2 Textured 10-Piece Suite.")
    ap.add_argument("--only", type=str, default="", help="Comma-separated subset of IDs to rebuild (e.g. CF02,CF04)")
    ap.add_argument("--skip-render", action="store_true", help="Skip Hero/Rear & 4x Macro rendering")
    ap.add_argument("--pack-3mf", action="store_true", help="Pack & 3D-audit Bambu P2S 3MF after build")
    args = ap.parse_args()

    only_set = {x.strip().upper() for x in args.only.split(",") if x.strip()}
    suite_root = get_suite_drive_root()
    v2_root = suite_root / "06_Suite_V2_Textured"
    stl_dir = v2_root / "stls"
    ren_dir = v2_root / "renders"
    stl_dir.mkdir(parents=True, exist_ok=True)
    ren_dir.mkdir(parents=True, exist_ok=True)

    sum_path = v2_root / "v2_summary.json"
    existing_items: Dict[str, Dict[str, Any]] = {}
    if sum_path.exists():
        prev = json.loads(sum_path.read_text(encoding="utf-8"))
        for it in prev.get("items", []):
            existing_items[it["id"]] = it

    t_all = time.time()
    records: List[Dict[str, Any]] = []
    print("\n================ CANFORGE 10-PC SUITE :: V2 TEXTURED (2-STREAM SDK) ================")

    for sp in SPECS_V2:
        iid = sp["id"]
        slug = sp["slug"]
        title = sp["title"]
        stl_p = stl_dir / f"{iid}_{slug}.stl"

        if only_set and iid not in only_set and iid in existing_items and stl_p.exists():
            records.append(existing_items[iid])
            print(f"  [{iid}] REUSED | ov52={existing_items[iid]['ov52']:.2f}% | tris={existing_items[iid]['tris']:,}")
            continue

        t0 = time.time()
        ip = audit_terrain_ip_metadata(
            title=title,
            description=f"Original 28mm-32mm grimdark industrial upcycled cylinder tabletop terrain: {title}",
            filenames=[stl_p.name],
        )
        m, meta = sp["builder"]()
        export_watertight_stl(m, stl_p, keep_largest_island=True, ground_z=True)

        qa = audit_terrain_stl(
            stl_p,
            TerrainAuditSpec(
                archetype=f"{slug}_v2",
                bed="a1_mini",
                allow_multi_body=False,
                support_free_required=True,
                max_overhang_gt52_pct=3.5,
            ),
        )
        dims = qa["dims_mm"]
        ov = float(qa["overhang_pct_gt52"])
        tris = int(qa["qa"].get("triangles", 0))
        pla_g = float(qa["est_terrain_pla_g"])
        passed = bool(qa["terrain_pass"] and ip["ip_clean"])
        rec = {
            "id": iid,
            "slug": slug,
            "title": title,
            "material": sp["material"],
            "target_object": sp["target_object"],
            "role": sp["role"],
            "passed": passed,
            "ip_clean": ip["ip_clean"],
            "ip_violations": ip["violations"],
            "terrain_pass": qa["terrain_pass"],
            "failures": list(qa["failures"]),
            "warnings": list(qa["warnings"]),
            "dims_mm": dims,
            "min_z_mm": qa["min_z_mm"],
            "ov52": ov,
            "tris": tris,
            "volume_cm3": qa["volume_cm3"],
            "est_pla_g": pla_g,
            "build_s": round(time.time() - t0, 2),
            "stl": str(stl_p),
            "hero_png": str(ren_dir / f"{iid}_v2_hero34.png"),
            "rear_png": str(ren_dir / f"{iid}_v2_rear34.png"),
            "macro4x_png": str(ren_dir / f"{iid}_v2_macro4x.png"),
            "meta": meta,
        }
        records.append(rec)
        tag = "PASS" if passed else "FAIL"
        print(
            f"  [{iid}] {tag} | {dims[0]:5.1f}x{dims[1]:5.1f}x{dims[2]:5.1f}mm | "
            f"ov52={ov:4.2f}% | tris={tris:7,d} | ~{pla_g:4.1f}g | {rec['build_s']:.1f}s"
            + (f" | FAIL={rec['failures']}" if rec["failures"] else "")
        )

    n_pass = sum(1 for r in records if r["passed"])
    mean_ov = round(float(np.mean([r["ov52"] for r in records])), 2)
    max_ov = round(float(max(r["ov52"] for r in records)), 2)
    total_pla = round(float(sum(r["est_pla_g"] for r in records)), 1)
    total_tris = int(sum(r["tris"] for r in records))

    summary: Dict[str, Any] = {
        "suite": "CanForge_V2_Textured_10pc",
        "passed_count": n_pass,
        "total_count": len(records),
        "all_passed": n_pass == len(records),
        "mean_ov52": mean_ov,
        "max_ov52": max_ov,
        "total_pla_g": total_pla,
        "total_tris": total_tris,
        "build_total_s": round(time.time() - t_all, 1),
        "items": records,
    }
    sum_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"\n=== V2 BUILD QA: {n_pass}/10 PASS | mean_ov52={mean_ov}% (max={max_ov}%) | tris={total_tris:,d} | PLA={total_pla}g | {summary['build_total_s']}s ===")

    if not args.skip_render:
        # 1. Hero 3/4 + Rear 3/4 studio clay renders via canonical render_weapon_batch!
        batch_jobs = []
        for sp, rec in zip(SPECS_V2, records):
            batch_jobs.append({
                "stl": rec["stl"], "out": rec["hero_png"], "preset": "terrain_clay",
                "width": 840, "height": 840, "samples": 34,
                "azim_deg": float(sp["hero_azim"]), "elev_deg": float(sp["hero_elev"]),
            })
            batch_jobs.append({
                "stl": rec["stl"], "out": rec["rear_png"], "preset": "terrain_clay",
                "width": 760, "height": 760, "samples": 26,
                "azim_deg": float(sp.get("rear_azim", 144.0)), "elev_deg": float(sp.get("rear_elev", 24.0)),
            })
        render_weapon_batch(batch_jobs, samples=34)

        # 2. Honest 4x Flat-Shaded Raking-Light Slicer-Truth Macro renders across ALL 10 pieces!
        macro_jobs = [
            {
                "stl": rec["stl"],
                "out": rec["macro4x_png"],
                "target": sp["macro_target"],
                "dist": sp["macro_dist"],
                "azim_deg": sp["macro_az"],
                "elev_deg": sp["macro_el"],
            }
            for sp, rec in zip(SPECS_V2, records)
        ]
        blender = find_blender_exe()
        with tempfile.TemporaryDirectory() as td:
            sc_p = Path(td) / "macro4x.py"
            cf_p = Path(td) / "jobs.json"
            sc_p.write_text(BLENDER_FLAT_MACRO_SCRIPT, encoding="utf-8")
            cf_p.write_text(json.dumps({"jobs": macro_jobs}, indent=2), encoding="utf-8")
            with acquire_blender_gpu_lock():
                subprocess.run([str(blender), "--background", "--python", str(sc_p), "--", str(cf_p)], check=True)

        # 3. Compose Hero 5x2, 4x Flat-Shaded Macro 5x2, and Rear 360 5x2 sheets!
        hero_tiles = [
            (f"{r['id']} | {r['title'][:20]} [ov={r['ov52']:.1f}% | {r['tris']//1000}k]", open_rgb(Path(r["hero_png"])))
            for r in records
        ]
        macro_tiles = [
            (f"{r['id']} 4x FLAT MACRO — {r['material']}", open_rgb(Path(r["macro4x_png"])))
            for r in records
        ]
        rear_tiles = [
            (f"{r['id']} REAR 360° ({r['est_pla_g']:.0f}g, {'PASS' if r['passed'] else 'FAIL'})", open_rgb(Path(r["rear_png"])))
            for r in records
        ]

        s_hero = v2_root / "CanForge_V2_HERO_5x2.jpg"
        s_macro = v2_root / "CanForge_V2_MACRO4X_FLAT_5x2.jpg"
        s_rear = v2_root / "CanForge_V2_REAR_5x2.jpg"

        compose_grid_sheet(hero_tiles, s_hero, cols=5, tile_size=(520, 520), title="CanForge V2 Textured Suite (10pc) — Hero 3/4 Studio Clay")
        compose_grid_sheet(macro_tiles, s_macro, cols=5, tile_size=(520, 520), title="CanForge V2 Textured Suite (10pc) — Honest 4x Flat-Shaded Slicer-Truth Texture Audit")
        compose_grid_sheet(rear_tiles, s_rear, cols=5, tile_size=(480, 480), title="CanForge V2 Textured Suite (10pc) — Rear 360° Coverage Audit")

        summary["hero_sheet"] = str(s_hero)
        summary["macro_sheet"] = str(s_macro)
        summary["rear_sheet"] = str(s_rear)
        sum_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print(f"    HERO SHEET    -> {s_hero}")
        print(f"    MACRO4X SHEET -> {s_macro}")
        print(f"    REAR SHEET    -> {s_rear}")

    if args.pack_3mf and summary["all_passed"]:
        pack_info = pack_v2_3mf(summary, suite_root / "04_Print_Ready_Final")
        summary["pack_3mf"] = pack_info
        sum_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
