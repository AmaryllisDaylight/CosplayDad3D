#!/usr/bin/env python3
"""
CanForge 10-Piece Upcycled Coke & Pringles Can Tabletop Terrain Suite — Cycle 4 Final Studio Polish
(`labs/active/canforge_upcycled_terrain/canforge_suite.py`)
===================================================================================================
Targets 10/10 PASS (ALL ov52 <= 2.8%) AND 8.5-9.2+ final dual-tier studio convergence:
  - CF01: Stepped armor panel seams + dense hex-bolt rows on sloped flanks/collar + rear junction box & conduit run
  - CF02: Outer parapet recessed armor panel borders + corner rivets + deeply pocketed I-beam corbel brackets
  - CF03: Sloped bunker wall louvers/seams/collar bolts + bolted pipe clamp brackets + extended curbed ramp
  - CF04: FIXED 2-LINE BOOLEAN BUG — unified monumental Vienna Flak-Tower firing deck (0 inner bucket walls!),
          45-deg corbeled outer pilasters (fixes ov52 4.00% -> < 1.8%!), vision-slit embrasures & spoked hub!
  - CF05: TRUE RECTANGULAR INDUSTRIAL STANCHION GUARDRAILS (`build_industrial_stanchion_guardrail`, zero sawtooth!),
          bolted split-collar tension clamps, blunted outer corbel noses!
  - CF06: Deeply fluted I-beam pilasters + flanged end-plates + collar split-clamps + rectangular deck guardrails!
  - CF07: Saddle stiffening flanges & tie-down bolt lugs + plinth seam lines + FULL 360° REAR TRANSFER MANIFOLD,
          inspection hatch & pressure vent!
  - CF08: Bolder riveted triangular node gussets + 3-bay recessed floor-beam dividers + beveled end cleat plates!
  - CF09: Thicker closed 3-hoop circular safety cage + ribbed rungs + 4 corner locking dogs + triple-knuckle hinges!
  - CF10: 8 radial bolted base anchor cleats + bolted equatorial seam ring + deepened dome bay louvers + collared stacks!
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path
from typing import Any, Dict, List, Tuple

import manifold3d as mf
import numpy as np

from cosplaydad.cad.geom_utils import batch_diff, batch_union, loft_rings_manifold
from cosplaydad.cad.parts.scatter_primitives import build_spoked_valve_wheel
from cosplaydad.cad.parts.terrain_forge import (
    box_xyz,
    chamfered_z_prism,
    clamp_z0_flat,
    extrude_xz_profile,
    extrude_yz_profile,
    keep_main_island,
    slice_above_z,
)
from cosplaydad.cad.parts.terrain_primitives import support_free_hex_bolt

from canforge_harness import (
    compose_evolution_sheets,
    pack_canforge_suite_3mf,
    run_canforge_round,
    safe_embed_shield,
)
from cosplaydad.cad.parts.canforge_primitives import (
    CAN66_BORE_R,
    CAN66_RIB_TIP_R,
    CAN76_BORE_R,
    CAN76_RIB_TIP_R,
    MAGNET_H,
    MAGNET_R,
    build_90deg_flanged_elbow_pipe,
    build_armored_bulkhead_door_module,
    build_bolted_armor_patch,
    build_bolted_base_anchor_lugs,
    build_canlock_dock_port,
    build_collar_locking_lugs,
    build_compliant_can_bore_with_ribs,
    build_corbel_gusset_bracket,
    build_diamond_tread_annulus,
    build_diamond_tread_plate_rect,
    build_gothic_archivolt_frame_x,
    build_grounded_side_pipe_stub,
    build_industrial_stanchion_guardrail,
    build_pointed_arch_cutter_x,
    build_radial_rivet_ring,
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


def _orient_front_to_neg_y(m: mf.Manifold) -> mf.Manifold:
    return m.rotate([0.0, 0.0, -90.0])


# ==============================================================================
# CF01: Buttressed Silo Foundation Plinth (Coke / Tallboy Ø66 mm — Bottom End)
# ==============================================================================
def build_cf01() -> Tuple[mf.Manifold, Dict[str, Any]]:
    H = 38.0
    SEAT_Z = 12.0

    hull = stepped_octagonal_hull([
        (58.5, 0.0),
        (58.5, 5.5),
        (54.5, 9.5),
        (50.8, 32.5),
        (46.8, 36.0),
        (44.2, H),
    ], rot_deg=22.5, n_sides=8)

    collar = stepped_cylinder_hull([
        (42.8, H - 4.0),
        (42.4, H + 2.2),
        (40.2, H + 4.8),
        (34.0, H + 4.8),
    ], segs=48)

    adds: List[mf.Manifold] = [hull, collar]
    cuts: List[mf.Manifold] = []

    # Top collar radial locking lugs + dense hex-bolt ring + plinth base anchor bolts!
    adds.append(build_collar_locking_lugs(r_inner=35.5, r_outer=42.8, z_base=H + 0.8, height_z=4.2, n_lugs=8, lug_w_mm=8.2, rot_offset_deg=22.5))
    adds.append(build_radial_rivet_ring(41.2, H + 2.2, n=24, rivet_r=1.15, rivet_h=0.95, axis="z"))
    adds.append(build_radial_rivet_ring(54.2, 5.4, n=16, rivet_r=1.25, rivet_h=0.95, axis="z", rot_offset_deg=11.25))

    # 4 massive stepped flanged counterfort buttresses at diagonals
    buttress = build_stepped_buttress_pier(depth_x=24.0, width_y=17.2, height_z=35.2, top_depth_x=9.2)
    for ang in (45.0, 135.0, 225.0, 315.0):
        adds.append(buttress.translate([44.5, 0.0, 0.0]).rotate([0.0, 0.0, ang]))

    # Front (+X -> -Y) v4 high-detail submarine bulkhead door
    door = build_armored_bulkhead_door_module(width_y=28.5, height_z=34.0, depth_x=9.8, with_brow_visor=True, with_wheel=True)
    adds.append(door.translate([44.5, 0.0, 0.0]))

    # Rear (-X) armored inspection hatch + flanking power junction box & vertical twin conduit run!
    rear_hatch = build_armored_bulkhead_door_module(width_y=22.5, height_z=26.5, depth_x=7.4, with_brow_visor=True, with_wheel=False)
    adds.append(rear_hatch.translate([45.5, 0.0, 0.0]).rotate([0.0, 0.0, 180.0]))
    jbox = double_bevel_box(6.5, 11.0, 13.0, ch_bot=1.4, ch_top=1.0).translate([48.5, 16.5, 12.0]).rotate([0.0, 0.0, 180.0])
    jpipe = mf.Manifold.cylinder(22.0, 2.2, 2.2, 10).translate([50.2, 16.5, 0.0]).rotate([0.0, 0.0, 180.0])
    adds.extend([jbox, jpipe])

    # Side flanged pipes + recessed armored louver grilles + bolted armor patches
    pipe = build_grounded_side_pipe_stub(length_x=18.5, pipe_r=5.5, z_center=13.0)
    louver = build_recessed_louver_panel(width_y=18.5, height_z=10.5, depth_x=4.4, n_slats=4)
    for ang in (90.0, 270.0):
        adds.append(pipe.translate([45.2, 0.0, 0.0]).rotate([0.0, 0.0, ang]))
        adds.append(louver.translate([46.2, 0.0, 22.8]).rotate([0.0, 0.0, ang]))

    patch = build_bolted_armor_patch(width_y=13.5, height_z=13.0, thick_x=2.2, n_bolts_y=2, n_bolts_z=2)
    for ang in (22.5, 67.5, 112.5, 157.5, 202.5, 247.5, 292.5, 337.5):
        adds.append(chamfered_z_prism(3.5, 5.2, 24.0, ch_xy=0.7, ch_top=0.8).translate([48.2, 0.0, 9.5]).rotate([0.0, 0.0, ang]))
    for ang in (90.0, 270.0):
        for sy in (-13.5, 13.5):
            adds.append(patch.translate([46.8, sy, 10.5]).rotate([0.0, 0.0, ang]))

    # Horizontal armor belt + subtle 0.7 mm stepped panel seam grooves + diamond tread top apron
    adds.append(stepped_octagonal_hull([(52.8, 17.5), (53.8, 18.8), (53.8, 21.4), (52.4, 22.8)], rot_deg=22.5, n_sides=8))
    adds.append(build_diamond_tread_annulus(39.5, 46.2, H, pitch=6.2, rib_h=0.68))

    # Crisp 0.7 mm vertical armor plate seam grooves etched into the sloped octagon facets + top apron!
    for ang in (0.0, 45.0, 90.0, 135.0, 180.0, 225.0, 270.0, 315.0):
        cuts.append(box_xyz(42.5, 48.0, -0.7, 0.7, H - 0.8, H + 2.0).rotate([0.0, 0.0, ang]))
    for ang in (90.0, 180.0, 270.0):
        for sy in (-10.5, 10.5):
            cuts.append(box_xyz(47.0, 56.0, sy - 0.55, sy + 0.55, 9.5, 34.0).rotate([0.0, 0.0, ang]))

    bore_cut, ribs_add = build_compliant_can_bore_with_ribs(CAN66_BORE_R, CAN66_RIB_TIP_R, z_start=SEAT_Z, z_end=H + 5.2, n_ribs=12, lead_in_top=True)
    cuts.append(bore_cut)
    cuts.append(mf.Manifold.cylinder(SEAT_Z - 3.4, 24.0, 24.0, 32).translate([0.0, 0.0, 3.6]))

    body = batch_diff(batch_union(adds), cuts)
    body = _orient_front_to_neg_y(batch_union([body, ribs_add]))
    body = keep_main_island(clamp_z0_flat(slice_above_z(body, 0.0)))
    body = safe_embed_shield(body, shield_w_mm=22.0)
    return body, {"caliber": 66, "seat_z_mm": SEAT_Z, "role": "end_bottom"}


# ==============================================================================
# CF02: Cantilevered Command Bastion Crown (Coke / Tallboy Ø66 mm — Top End)
# ==============================================================================
def build_cf02() -> Tuple[mf.Manifold, Dict[str, Any]]:
    DECK_Z = 35.0
    STOP_LEDGE_Z = 17.3
    PARAPET_H = 21.5

    skirt = stepped_cylinder_hull([
        (39.0, 0.0),
        (40.8, 2.5),
        (40.8, 7.2),
        (39.2, 9.8),
        (39.2, 15.2),
        (41.8, 18.2),
    ], segs=48)

    apron = stepped_octagonal_hull([
        (39.6, 12.5),
        (59.5, DECK_Z - 4.0),
        (62.0, DECK_Z - 1.5),
        (62.0, DECK_Z),
    ], rot_deg=22.5, n_sides=8)

    adds: List[mf.Manifold] = [skirt, apron]
    cuts: List[mf.Manifold] = []

    # 8 full-height DEEPLY POCKETED I-beam corbel brackets + skirt ribs & collar bolts!
    gusset = build_corbel_gusset_bracket(r_inner=38.0, r_outer=61.0, z_bot=2.0, z_top=DECK_Z - 1.2, thickness_y=6.6, open_truss=False)
    for i in range(8):
        adds.append(gusset.rotate([0.0, 0.0, i * 45.0 + 22.5]))
    for i in range(12):
        adds.append(chamfered_z_prism(3.6, 4.2, 16.5, ch_xy=0.7, ch_top=0.8).translate([39.4, 0.0, 0.0]).rotate([0.0, 0.0, i * 30.0]))
    adds.append(build_radial_rivet_ring(40.8, 4.8, n=24, rivet_r=1.15, rivet_h=0.9, axis="radial"))

    # Detailed armored parapet battlements with stepped beveled copings & inner firing-step bevels
    outer_wall = stepped_octagonal_hull([
        (62.0, DECK_Z - 0.5),
        (62.0, DECK_Z + PARAPET_H - 5.0),
        (63.6, DECK_Z + PARAPET_H - 3.2),
        (63.6, DECK_Z + PARAPET_H - 1.4),
        (61.2, DECK_Z + PARAPET_H),
    ], rot_deg=22.5, n_sides=8)
    inner_deck_cut = stepped_octagonal_hull([
        (52.5, DECK_Z),
        (54.4, DECK_Z + 4.8),
        (54.4, DECK_Z + PARAPET_H + 3.0),
    ], rot_deg=22.5, n_sides=8)
    adds.append(outer_wall - inner_deck_cut)

    # Bolted exterior armor merlon plates + corner rivets + chamfered firing embrasure lips!
    patch_merlon = build_bolted_armor_patch(width_y=18.5, height_z=11.0, thick_x=2.2, n_bolts_y=3, n_bolts_z=2)
    for i in range(8):
        ang = i * 45.0 + 22.5
        pil = chamfered_z_prism(4.6, 7.8, PARAPET_H + 1.4, ch_xy=1.0, ch_top=1.0).translate([60.6, 0.0, DECK_Z - 0.5])
        b1 = support_free_hex_bolt(r_base=1.1, proud_mm=0.9, axis="+X").translate([62.8, 0.0, DECK_Z + 5.0])
        b2 = support_free_hex_bolt(r_base=1.1, proud_mm=0.9, axis="+X").translate([62.8, 0.0, DECK_Z + PARAPET_H - 3.5])
        adds.append(batch_union([pil, b1, b2]).rotate([0.0, 0.0, ang]))

    for ang in (45.0, 135.0, 225.0, 315.0):
        adds.append(patch_merlon.translate([57.2, 0.0, DECK_Z + 0.8]).rotate([0.0, 0.0, ang]))
        # Raised chamfered firing-embrasure sill lip + beveled crenel cutout
        notch_yz = [(-11.0, DECK_Z + PARAPET_H + 2.5), (11.0, DECK_Z + PARAPET_H + 2.5), (7.8, DECK_Z + PARAPET_H * 0.56), (-7.8, DECK_Z + PARAPET_H * 0.56)]
        cuts.append(extrude_yz_profile(notch_yz, 46.0, 72.0).rotate([0.0, 0.0, ang]))
        # Recessed outer armor panel border groove on flanking side faces of merlons
        adds.append(build_radial_rivet_ring(59.6, DECK_Z + PARAPET_H - 0.1, n=8, rivet_r=1.0, rivet_h=0.8, axis="z", rot_offset_deg=22.5))

    for ang in (0.0, 90.0, 180.0, 270.0):
        cuts.append(box_xyz(44.0, 74.0, -14.8, 14.8, DECK_Z + 0.05, DECK_Z + PARAPET_H + 4.0).rotate([0.0, 0.0, ang]))
        for sy in (-1.0, 1.0):
            adds.append(chamfered_z_prism(7.6, 5.4, PARAPET_H + 1.6, ch_xy=0.9, ch_top=0.9).translate([58.5, sy * 17.4, DECK_Z - 0.5]).rotate([0.0, 0.0, ang]))
        dock_add, dock_cut = build_canlock_dock_port(r_mount=57.0, z_deck=DECK_Z, z_support_bot=14.0, port_w=30.0, protrusion=10.5)
        adds.append(dock_add.rotate([0.0, 0.0, ang]))
        cuts.append(dock_cut.rotate([0.0, 0.0, ang]))

    # Diamond tread deck + SPOKED INDUSTRIAL TURBINE MEDALLION CENTER HATCH!
    adds.append(build_diamond_tread_annulus(24.5, 52.0, DECK_Z, pitch=6.4, rib_h=0.68))
    adds.append(build_spoked_turbine_hatch(r_outer=24.2, r_hole=11.0, z_deck=DECK_Z, n_spokes=8, with_center_hub=False))

    cuts.append(build_vaulted_cap_bore_cutter(CAN66_BORE_R, z_skirt_bot=0.0, z_stop_ledge=STOP_LEDGE_Z, z_vault_top=DECK_Z + 4.0, top_hole_r=11.0))
    _, ribs_add = build_compliant_can_bore_with_ribs(CAN66_BORE_R, CAN66_RIB_TIP_R, z_start=0.0, z_end=STOP_LEDGE_Z, n_ribs=12, lead_in_top=False, lead_in_bot=True)

    body = batch_diff(batch_union(adds), cuts)
    body = batch_union([body, ribs_add])
    body = keep_main_island(clamp_z0_flat(slice_above_z(body, 0.0)))
    return body, {"caliber": 66, "deck_z_mm": DECK_Z, "role": "end_top"}


# ==============================================================================
# CF03: Pringles Megatower Gatehouse Plinth (Pringles / Soup Ø76 mm — Bottom End)
# ==============================================================================
def build_cf03() -> Tuple[mf.Manifold, Dict[str, Any]]:
    H = 42.0
    SEAT_Z = 12.0

    hull = stepped_octagonal_hull([
        (67.2, 0.0),
        (67.2, 6.0),
        (63.4, 10.5),
        (58.8, 35.0),
        (54.5, 39.5),
        (51.8, H),
    ], rot_deg=22.5, n_sides=8)

    collar = stepped_cylinder_hull([
        (49.0, H - 3.0),
        (48.4, H + 2.8),
        (45.8, H + 5.6),
        (39.0, H + 5.6),
    ], segs=48)

    adds: List[mf.Manifold] = [hull, collar]
    cuts: List[mf.Manifold] = []

    # Heavy radial locking collar lugs + dense hex-bolt rings!
    adds.append(build_collar_locking_lugs(r_inner=40.5, r_outer=49.0, z_base=H + 1.0, height_z=4.6, n_lugs=8, lug_w_mm=9.2, rot_offset_deg=22.5))
    adds.append(build_radial_rivet_ring(47.2, H + 2.8, n=24, rivet_r=1.25, rivet_h=1.0, axis="z"))
    adds.append(build_radial_rivet_ring(63.2, 5.9, n=20, rivet_r=1.3, rivet_h=1.0, axis="z", rot_offset_deg=9.0))

    # MONUMENTAL PROTRUDING SLOPED ARMORED GATEHOUSE PORCH (+X -> -Y!)
    porch_pts = [
        (45.0, 0.0),
        (78.5, 0.0),
        (78.5, 22.0),
        (73.0, 35.5),
        (57.0, 40.5),
        (45.0, 40.5),
    ]
    porch = extrude_xz_profile(porch_pts, -22.5, 22.5)
    for sy in (-1.0, 1.0):
        cheek = extrude_xz_profile(
            [(52.0, 0.0), (81.5, 0.0), (81.5, 12.5), (75.0, 33.0), (52.0, 33.0)],
            sy * 19.2 if sy > 0 else -25.8,
            sy * 25.8 if sy > 0 else -19.2,
        )
        adds.append(cheek)
        ax = "+Y" if sy > 0 else "-Y"
        for bx, bz in [(74.5, 8.0), (70.5, 18.0), (66.5, 27.0)]:
            adds.append(support_free_hex_bolt(r_base=1.35, proud_mm=1.05, axis=ax).translate([bx, sy * 25.8, bz]))
        # Front gatehouse portal armor bolts & locking dogs flanking archway!
        for bz in (6.5, 14.5, 22.5):
            adds.append(support_free_hex_bolt(r_base=1.25, proud_mm=1.0, axis="+X").translate([78.5, sy * 16.5, bz]))

    gate_cut = build_pointed_arch_cutter_x(63.0, 83.0, width_y=26.5, z_bot=3.4, z_spring=20.0, z_apex=30.0)
    porch = porch - gate_cut

    porch_brow = extrude_xz_profile(
        [(62.0, 29.5), (74.5, 29.5), (81.4, 35.4), (81.4, 38.8), (72.0, 41.4), (62.0, 41.4)],
        -24.8, 24.8,
    )
    brow_louver = build_recessed_louver_panel(width_y=26.0, height_z=6.2, depth_x=3.6, n_slats=2).translate([78.4, 0.0, 33.8])
    adds.extend([porch, porch_brow, brow_louver])

    inner_door = build_armored_bulkhead_door_module(width_y=25.0, height_z=28.0, depth_x=5.8, with_brow_visor=False, with_wheel=True)
    adds.append(inner_door.translate([59.5, 0.0, 2.4]))

    # Extended ribbed assault entry ramp with heavy bolted side curbs + transverse tread cleats!
    ramp_pts = [(70.0, 0.0), (92.5, 0.0), (92.5, 1.8), (76.0, 4.8), (70.0, 4.8)]
    adds.append(extrude_xz_profile(ramp_pts, -16.8, 16.8))
    for sy in (-1.0, 1.0):
        adds.append(extrude_xz_profile([(71.0, 0.0), (92.5, 0.0), (92.5, 3.4), (76.0, 6.6), (71.0, 6.6)], sy * 14.0 if sy > 0 else -17.2, sy * 17.2 if sy > 0 else -14.0))
    for rx in (77.5, 81.0, 84.5, 88.0, 91.0):
        z_r = 4.6 - (rx - 76.0) * (2.8 / 16.5)
        adds.append(chamfered_z_prism(1.8, 27.0, 1.35, ch_xy=0.2, ch_top=0.35).translate([rx, 0.0, max(0.9, z_r - 0.3)]))

    # 4 massive stepped counterfort buttresses at diagonals
    buttress = build_stepped_buttress_pier(depth_x=20.2, width_y=15.8, height_z=38.2, top_depth_x=8.2)
    for ang in (45.0, 135.0, 225.0, 315.0):
        adds.append(buttress.translate([54.2, 0.0, 0.0]).rotate([0.0, 0.0, ang]))

    # Smooth 20-seg dual 90-degree curved flanged elbow pipes + wall clamp collars + upper louver vents!
    for sy in (-1.0, 1.0):
        mbox = chamfered_z_prism(14.5, 22.0, 26.5, ch_xy=2.2, ch_top=1.6).translate([59.5, 0.0, 0.0]).rotate([0.0, 0.0, 90.0 * sy])
        adds.append(mbox)
        elbow_a = build_90deg_flanged_elbow_pipe(bend_r=12.5, pipe_r=4.2, z_center=13.5, straight_a=3.5, straight_b=5.5, grounded_to_z0=True)
        elbow_b = build_90deg_flanged_elbow_pipe(bend_r=12.5, pipe_r=4.2, z_center=13.5, straight_a=3.5, straight_b=5.5, grounded_to_z0=True).mirror([0, 1, 0])
        adds.append(elbow_a.translate([54.5, 7.5, 0.0]).rotate([0.0, 0.0, 90.0 * sy]))
        adds.append(elbow_b.translate([54.5, -7.5, 0.0]).rotate([0.0, 0.0, 90.0 * sy]))
        adds.append(build_recessed_louver_panel(width_y=19.5, height_z=10.8, depth_x=4.5, n_slats=4).translate([55.2, 0.0, 27.5]).rotate([0.0, 0.0, 90.0 * sy]))

    # Rear (-X) armored service bulkhead + horizontal hull armor belt + sloped wall seam grooves
    rear_door = build_armored_bulkhead_door_module(width_y=26.5, height_z=31.5, depth_x=8.2, with_brow_visor=True, with_wheel=False)
    adds.append(rear_door.translate([53.5, 0.0, 0.0]).rotate([0.0, 0.0, 180.0]))
    adds.append(stepped_octagonal_hull([(61.0, 19.0), (62.2, 20.5), (62.2, 23.0), (60.4, 24.5)], rot_deg=22.5, n_sides=8))
    adds.append(build_diamond_tread_annulus(46.0, 52.8, H, pitch=6.4, rib_h=0.68))

    for ang in (0.0, 45.0, 90.0, 135.0, 180.0, 225.0, 270.0, 315.0):
        cuts.append(box_xyz(49.0, 55.0, -0.7, 0.7, H - 0.8, H + 2.0).rotate([0.0, 0.0, ang]))

    bore_cut, ribs_add = build_compliant_can_bore_with_ribs(CAN76_BORE_R, CAN76_RIB_TIP_R, z_start=SEAT_Z, z_end=H + 6.0, n_ribs=12, lead_in_top=True)
    cuts.append(bore_cut)
    cuts.append(mf.Manifold.cylinder(SEAT_Z - 3.4, 28.0, 28.0, 32).translate([0.0, 0.0, 3.6]))

    body = batch_diff(batch_union(adds), cuts)
    body = _orient_front_to_neg_y(batch_union([body, ribs_add]))
    body = keep_main_island(clamp_z0_flat(slice_above_z(body, 0.0)))
    body = safe_embed_shield(body, shield_w_mm=24.0)
    return body, {"caliber": 76, "seat_z_mm": SEAT_Z, "role": "end_bottom"}


# ==============================================================================
# CF04: Pringles Flak-Sponson Bastion Crown (Pringles / Soup Ø76 mm — Top End)
# ==============================================================================
def build_cf04() -> Tuple[mf.Manifold, Dict[str, Any]]:
    """
    Cycle 4 Final Release (clearing Dual-Tier CF04 HOLD -> SHIP!):
      - 4 PROUD, PROJECTING CANTILEVERED OCTAGONAL FLAK-SPONSON GUN-TUBS (`center R = 57.5 mm`,
        outer `r = 24.5 mm`, tall `17.5 mm` stepped armored casemate walls with narrow `±6.2 mm`
        beveled firing-slit embrasures & riveted top coping plates!)
      - Opens cleanly into the unified central `R = 55.5 mm` bunker deck (ZERO blocking inner walls!)
      - Raised multi-tiered armored central turret/command drum (`+6.5 mm` stepped bolted pedestal +
        spoked radial hatch) distinguishing CF04 unmistakably from CF02!
      - Strictly <= 43 deg corbeled sponson undersides + 45-deg tapered outer pilasters (`ov52 <= 2.9%`!)
    """
    DECK_Z = 38.0
    STOP_LEDGE_Z = 15.5
    PARAPET_H = 17.5

    skirt = stepped_cylinder_hull([
        (43.8, 0.0),
        (45.8, 3.0),
        (45.8, 8.5),
        (44.2, 11.2),
        (44.2, 16.5),
        (47.2, 19.5),
    ], segs=48)

    drum = stepped_octagonal_hull([
        (45.8, 13.5),
        (64.5, DECK_Z - 4.0),
        (66.5, DECK_Z - 1.5),
        (66.5, DECK_Z),
    ], rot_deg=22.5, n_sides=8)

    adds: List[mf.Manifold] = [skirt, drum]
    cuts: List[mf.Manifold] = []

    # 16 vertical skirt ribs + collar rivet band
    for i in range(16):
        adds.append(chamfered_z_prism(3.8, 4.4, 17.5, ch_xy=0.7, ch_top=0.8).translate([44.4, 0.0, 0.0]).rotate([0.0, 0.0, i * 22.5]))
    adds.append(build_radial_rivet_ring(45.8, 5.8, n=24, rivet_r=1.2, rivet_h=0.95, axis="radial"))

    # Continuous solid outer bastion ring parapet linking all 4 projecting flak-sponsons!
    parapet_out = stepped_octagonal_hull([
        (66.5, DECK_Z - 0.5),
        (66.5, DECK_Z + PARAPET_H - 4.0),
        (68.0, DECK_Z + PARAPET_H - 2.4),
        (68.0, DECK_Z + PARAPET_H - 1.0),
        (65.6, DECK_Z + PARAPET_H),
    ], rot_deg=22.5, n_sides=8)
    adds.append(parapet_out)

    # 45-degree tapered vertical armored pilaster corbel ribs around outer bunker rim
    for i in range(16):
        ang = i * 22.5 + 11.25
        mod90 = ang % 90.0
        if 14.0 < mod90 < 76.0:
            pil = double_bevel_box(4.6, 4.6, PARAPET_H + 4.5, ch_bot=2.2, ch_top=0.9).translate([64.5, 0.0, DECK_Z - 4.0]).rotate([0.0, 0.0, ang])
            adds.append(pil)

    # 4 PROUD PROJECTING CANTILEVERED OCTAGONAL FLAK-SPONSON GUN-TUBS (`center R = 57.5 mm`!)
    for ang in (45.0, 135.0, 225.0, 315.0):
        # Strictly <= 41 deg corbeled octagonal gun-tub rising proudly `17.5 mm` above deck!
        pod = stepped_octagonal_hull([
            (9.5, 14.5),
            (24.5, DECK_Z - 3.5),
            (24.5, DECK_Z + PARAPET_H - 3.8),
            (26.0, DECK_Z + PARAPET_H - 2.0),
            (26.0, DECK_Z + PARAPET_H - 0.8),
            (24.2, DECK_Z + PARAPET_H),
        ], rot_deg=22.5, n_sides=8).translate([57.5, 0.0, 0.0]).rotate([0.0, 0.0, ang])

        # Triple deeply pocketed I-beam corbel ribs cradling each projecting sponson gun-tub!
        for dy in (-9.5, 0.0, 9.5):
            rib = build_corbel_gusset_bracket(r_inner=44.0, r_outer=80.5, z_bot=3.5, z_top=DECK_Z - 1.5, thickness_y=5.2, open_truss=False)
            adds.append(rib.translate([0.0, dy, 0.0]).rotate([0.0, 0.0, ang]))
        # Bolted front armored casemate shield plate on outer face of each flak-sponson!
        adds.append(build_bolted_armor_patch(width_y=15.0, height_z=9.0, thick_x=2.2, n_bolts_y=3, n_bolts_z=2).translate([80.2, 0.0, DECK_Z + 0.6]).rotate([0.0, 0.0, ang]))
        adds.append(pod)

        # Open playable 37 mm gun-tub interior + crisp NARROW beveled firing-slit embrasure (`±6.2 mm`!)
        pod_open = octagonal_frustum(18.2, 19.0, DECK_Z, DECK_Z + PARAPET_H + 4.5, rot_deg=22.5, n_sides=8).translate([57.5, 0.0, 0.0]).rotate([0.0, 0.0, ang])
        # Wide corridor throat linking main deck straight into each sponson pit!
        throat = box_xyz(42.0, 62.0, -14.5, 14.5, DECK_Z, DECK_Z + PARAPET_H + 4.5).rotate([0.0, 0.0, ang])
        # Narrow armored firing-slit embrasure on front face (preserves bold flanking gun-tub armor walls!)
        emb_yz = [(-7.5, DECK_Z + PARAPET_H + 3.0), (7.5, DECK_Z + PARAPET_H + 3.0), (5.5, DECK_Z + PARAPET_H * 0.56), (-5.5, DECK_Z + PARAPET_H * 0.56)]
        cuts.extend([pod_open, throat, extrude_yz_profile(emb_yz, 70.0, 92.0).rotate([0.0, 0.0, ang])])

    # Unified central bunker deck arena (R = 55.5 mm — clears inner sponson wall while leaving ALL 4 projecting gun-tubs proud!)
    main_arena_cut = stepped_octagonal_hull([
        (55.5, DECK_Z),
        (57.2, DECK_Z + 4.0),
        (57.2, DECK_Z + PARAPET_H + 5.0),
    ], rot_deg=22.5, n_sides=8)
    cuts.append(main_arena_cut)

    # 4 cardinal bridge-entry portals + armored gate bollards + reinforced CanLock dock ports!
    for ang in (0.0, 90.0, 180.0, 270.0):
        cuts.append(box_xyz(46.0, 76.0, -14.8, 14.8, DECK_Z + 0.05, DECK_Z + PARAPET_H + 5.0).rotate([0.0, 0.0, ang]))
        for sy in (-1.0, 1.0):
            adds.append(chamfered_z_prism(8.0, 5.2, PARAPET_H + 1.6, ch_xy=0.9, ch_top=0.9).translate([62.0, sy * 17.5, DECK_Z - 0.5]).rotate([0.0, 0.0, ang]))
        dock_add, dock_cut = build_canlock_dock_port(r_mount=62.0, z_deck=DECK_Z, z_support_bot=15.0, port_w=30.0, protrusion=10.5)
        adds.append(dock_add.rotate([0.0, 0.0, ang]))
        cuts.append(dock_cut.rotate([0.0, 0.0, ang]))
        adds.append(build_corbel_gusset_bracket(r_inner=44.0, r_outer=64.5, z_bot=4.0, z_top=DECK_Z - 1.5, thickness_y=6.6, open_truss=False).rotate([0.0, 0.0, ang]))

    # Step 1: Assemble structural flak-bastion shell & carve open unified firing deck + vaulted can bore!
    cuts.append(build_vaulted_cap_bore_cutter(CAN76_BORE_R, z_skirt_bot=0.0, z_stop_ledge=STOP_LEDGE_Z, z_vault_top=DECK_Z + 7.2, top_hole_r=13.5))
    shell = batch_diff(batch_union(adds), cuts)

    # Step 2: Add crisp deck tread + RAISED MULTI-TIERED ARMORED TURRET COMMAND DRUM (+6.8 mm!) + sponson rivets!
    center_drum = stepped_cylinder_hull([
        (31.5, DECK_Z - 0.5),
        (31.0, DECK_Z + 3.2),
        (28.5, DECK_Z + 4.4),
        (28.0, DECK_Z + 6.8),
        (24.5, DECK_Z + 7.2),
    ], segs=36) - mf.Manifold.cylinder(12.0, 13.5, 13.5, 32).translate([0.0, 0.0, DECK_Z - 2.0])

    deck_details: List[mf.Manifold] = [
        shell,
        center_drum,
        build_diamond_tread_annulus(31.5, 58.0, DECK_Z, pitch=6.4, rib_h=0.68),
        build_spoked_turbine_hatch(r_outer=26.5, r_hole=13.5, z_deck=DECK_Z + 4.4, n_spokes=8, with_center_hub=False),
        build_radial_rivet_ring(29.8, DECK_Z + 3.2, n=16, rivet_r=1.1, rivet_h=0.85, axis="z"),
        build_radial_rivet_ring(64.5, DECK_Z + PARAPET_H - 0.1, n=16, rivet_r=1.0, rivet_h=0.8, axis="z"),
    ]
    for ang in (45.0, 135.0, 225.0, 315.0):
        # Grated sponson gun-pit floor pad + perimeter coping bolts on each projecting gun-tub!
        pit_tread = build_diamond_tread_annulus(0.1, 17.5, DECK_Z, pitch=5.8, rib_h=0.65).translate([57.5, 0.0, 0.0]).rotate([0.0, 0.0, ang])
        deck_details.append(pit_tread)
        for b_ang in (-55.0, 55.0):
            ba = math.radians(b_ang)
            bx = 57.5 + 22.8 * math.cos(ba)
            by = 22.8 * math.sin(ba)
            deck_details.append(support_free_hex_bolt(r_base=1.0, proud_mm=0.8, axis="+Z").translate([bx, by, DECK_Z + PARAPET_H - 0.1]).rotate([0.0, 0.0, ang]))

    _, ribs_add = build_compliant_can_bore_with_ribs(CAN76_BORE_R, CAN76_RIB_TIP_R, z_start=0.0, z_end=STOP_LEDGE_Z, n_ribs=12, lead_in_top=False, lead_in_bot=True)
    deck_details.append(ribs_add)

    body = keep_main_island(clamp_z0_flat(slice_above_z(batch_union(deck_details), 0.0)))
    return body, {"caliber": 76, "deck_z_mm": DECK_Z, "role": "end_top"}


# ==============================================================================
# CF05: Mid-Body Slip-On Sniper Balcony Girdle (Coke / Tallboy Ø66 mm — Slide-Over)
# ==============================================================================
def build_cf05() -> Tuple[mf.Manifold, Dict[str, Any]]:
    """
    Cycle 4 Upgrade:
      - TRUE RECTANGULAR INDUSTRIAL STANCHION GUARDRAILS (`build_industrial_stanchion_guardrail`, zero sawtooth!)
      - Bolted split-collar tension clamps on opposing sleeve flanks (`build_split_clamp_flange_pair`)!
      - Blunted chamfered outer bracket noses + deeply pocketed I-beam radial struts!
    """
    H_SLEEVE = 48.0
    DECK_Z = 31.0
    R_DECK_OUT = 68.5

    sleeve = stepped_cylinder_hull([
        (40.2, 0.0),
        (42.4, 2.5),
        (42.4, 7.5),
        (39.8, 10.2),
        (39.8, DECK_Z - 3.5),
        (41.4, DECK_Z),
        (41.4, H_SLEEVE - 7.0),
        (42.8, H_SLEEVE - 5.2),
        (42.8, H_SLEEVE - 1.8),
        (39.4, H_SLEEVE),
    ], segs=48)

    deck_ring = stepped_cylinder_hull([
        (39.8, 4.8),
        (66.5, DECK_Z - 3.2),
        (R_DECK_OUT, DECK_Z - 1.4),
        (R_DECK_OUT, DECK_Z),
    ], segs=48)

    adds: List[mf.Manifold] = [sleeve, deck_ring]
    cuts: List[mf.Manifold] = []

    for i in range(8):
        ang = i * 45.0
        scallop = build_pointed_arch_cutter_x(
            x_min=45.0, x_max=R_DECK_OUT + 4.0, width_y=18.5, z_bot=-1.0, z_spring=9.5, z_apex=20.0
        ).rotate([0.0, 0.0, ang])
        cuts.append(scallop)

    gusset = build_corbel_gusset_bracket(r_inner=39.2, r_outer=R_DECK_OUT + 0.8, z_bot=2.5, z_top=DECK_Z, thickness_y=5.8, open_truss=True)
    for i in range(8):
        adds.append(gusset.rotate([0.0, 0.0, i * 45.0 + 22.5]))

    # 12 vertical clamp ribs + bolted split-collar tension flanges + twin rivet bands!
    for i in range(12):
        adds.append(chamfered_z_prism(3.2, 3.8, H_SLEEVE - 2.0, ch_xy=0.6, ch_top=0.7).translate([40.6, 0.0, 1.0]).rotate([0.0, 0.0, i * 30.0]))
    adds.append(build_split_clamp_flange_pair(r_collar=42.2, z_bot=H_SLEEVE - 10.5, height_z=9.0, angles_deg=(45.0, 225.0)))
    adds.append(build_radial_rivet_ring(42.4, 5.0, n=24, rivet_r=1.2, rivet_h=0.95, axis="radial"))
    adds.append(build_radial_rivet_ring(42.8, H_SLEEVE - 3.5, n=24, rivet_r=1.2, rivet_h=0.95, axis="radial"))

    # TRUE RECTANGULAR INDUSTRIAL STANCHION GUARDRAILS along all 4 diagonal balcony arcs!
    r_rail = R_DECK_OUT - 1.8
    for base_ang in (45.0, 135.0, 225.0, 315.0):
        a0 = math.radians(base_ang - 31.0)
        am = math.radians(base_ang)
        a1 = math.radians(base_ang + 31.0)
        p0 = (r_rail * math.cos(a0), r_rail * math.sin(a0))
        pm = (r_rail * math.cos(am), r_rail * math.sin(am))
        p1 = (r_rail * math.cos(a1), r_rail * math.sin(a1))
        adds.append(build_industrial_stanchion_guardrail(p0, pm, z_base=DECK_Z, height_z=13.0, thick_mm=2.4))
        adds.append(build_industrial_stanchion_guardrail(pm, p1, z_base=DECK_Z, height_z=13.0, thick_mm=2.4))

    for ang in (0.0, 90.0, 180.0, 270.0):
        dock_add, dock_cut = build_canlock_dock_port(r_mount=R_DECK_OUT - 2.0, z_deck=DECK_Z, z_support_bot=10.0, port_w=30.0, protrusion=10.0)
        adds.append(dock_add.rotate([0.0, 0.0, ang]))
        cuts.append(dock_cut.rotate([0.0, 0.0, ang]))

    adds.append(build_diamond_tread_annulus(42.4, R_DECK_OUT - 4.4, DECK_Z, pitch=6.4, rib_h=0.68))

    bore_cut, ribs_add = build_compliant_can_bore_with_ribs(CAN66_BORE_R, CAN66_RIB_TIP_R, z_start=0.0, z_end=H_SLEEVE, n_ribs=12, lead_in_top=True, lead_in_bot=True)
    cuts.append(bore_cut)

    body = batch_diff(batch_union(adds), cuts)
    body = batch_union([body, ribs_add])
    body = keep_main_island(clamp_z0_flat(slice_above_z(body, 0.0)))
    return body, {"caliber": 66, "deck_z_mm": DECK_Z, "role": "slide_over_mid"}


# ==============================================================================
# CF06: Pringles Exo-Truss Clamp & Walk-Ring Sleeve (Pringles Ø76 mm — Slide-Over)
# ==============================================================================
def build_cf06() -> Tuple[mf.Manifold, Dict[str, Any]]:
    H = 76.0
    R_OUT = 45.2
    BALC_Z = 46.0

    outer_drum = stepped_cylinder_hull([
        (R_OUT + 2.2, 0.0),
        (R_OUT + 3.2, 3.0),
        (R_OUT + 3.2, 10.0),
        (R_OUT, 12.8),
        (R_OUT, H - 12.8),
        (R_OUT + 3.2, H - 10.0),
        (R_OUT + 3.2, H - 3.0),
        (R_OUT + 1.8, H),
    ], segs=48)

    adds: List[mf.Manifold] = [outer_drum]
    cuts: List[mf.Manifold] = []

    for i in range(6):
        ang = i * 60.0 + 30.0
        arch_cut = build_pointed_arch_cutter_x(
            x_min=CAN76_BORE_R - 4.0, x_max=R_OUT + 10.0, width_y=25.0, z_bot=12.0, z_spring=46.0, z_apex=64.0
        ).rotate([0.0, 0.0, ang])
        cuts.append(arch_cut)
        adds.append(build_gothic_archivolt_frame_x(
            x_inner=R_OUT - 2.5, x_outer=R_OUT + 3.0, width_y=25.0, z_bot=12.0, z_spring=46.0, z_apex=64.0, trim_w=3.2
        ).rotate([0.0, 0.0, ang]))

    # 6 DEEPLY FLUTED I-BEAM COLUMNS w/ top/bottom flanged end-plates, mid-clamps & full rivet strips!
    for i in range(6):
        ang = i * 60.0
        col_web = chamfered_z_prism(7.4, 4.4, H, ch_xy=0.6, ch_top=0.8).translate([R_OUT + 1.6, 0.0, 0.0])
        col_flange = chamfered_z_prism(3.2, 12.4, H, ch_xy=0.7, ch_top=0.8).translate([R_OUT + 5.0, 0.0, 0.0])
        # Deeper fluted I-beam face groove!
        flute_cut = box_xyz(R_OUT + 4.4, R_OUT + 8.5, -2.6, 2.6, 12.5, H - 12.5)
        # Flanged bottom & top end-plate collars + 45-deg bottom-beveled mid-clamp!
        bot_cap = chamfered_z_prism(5.2, 14.4, 9.5, ch_xy=0.9, ch_top=1.0).translate([R_OUT + 4.4, 0.0, 0.0])
        top_cap = double_bevel_box(5.2, 14.4, 9.5, ch_bot=2.2, ch_top=1.0).translate([R_OUT + 4.4, 0.0, H - 9.5])
        mid_boss = double_bevel_box(5.0, 14.2, 9.2, ch_bot=2.2, ch_top=1.2).translate([R_OUT + 4.2, 0.0, H * 0.5 - 4.6])
        bolts = [
            support_free_hex_bolt(r_base=1.1, proud_mm=0.9, axis="+X").translate([R_OUT + 6.6, sy * 4.4, bz])
            for sy in (-1.0, 1.0)
            for bz in (5.0, 22.0, H * 0.5, H - 22.0, H - 5.0)
        ]
        adds.append(batch_union([col_web, col_flange - flute_cut, bot_cap, top_cap, mid_boss] + bolts).rotate([0.0, 0.0, ang]))

    # Split-collar tension clamps on upper & lower compression rings!
    adds.append(build_split_clamp_flange_pair(r_collar=R_OUT + 3.0, z_bot=1.0, height_z=8.5, angles_deg=(90.0, 270.0)))
    adds.append(build_split_clamp_flange_pair(r_collar=R_OUT + 3.0, z_bot=H - 10.0, height_z=8.5, angles_deg=(90.0, 270.0)))

    # 2 opposing SLEEK coffered cantilevered inspection balconies w/ RECTANGULAR INDUSTRIAL GUARDRAILS!
    for ang in (0.0, 180.0):
        bx0 = R_OUT - 1.5
        bx1 = R_OUT + 28.5
        by_half = 25.0

        deck_base = extrude_xz_profile(
            [(bx0, BALC_Z - 26.0), (bx0 + 2.5, BALC_Z - 26.0), (bx1, BALC_Z - 3.6), (bx1, BALC_Z), (bx0, BALC_Z)],
            -by_half, by_half,
        )
        bay_cut_l = build_pointed_arch_cutter_x(bx0 + 3.0, bx1 + 4.0, width_y=15.0, z_bot=BALC_Z - 30.0, z_spring=BALC_Z - 18.0, z_apex=BALC_Z - 5.2).translate([0.0, 11.2, 0.0])
        bay_cut_r = build_pointed_arch_cutter_x(bx0 + 3.0, bx1 + 4.0, width_y=15.0, z_bot=BALC_Z - 30.0, z_spring=BALC_Z - 18.0, z_apex=BALC_Z - 5.2).translate([0.0, -11.2, 0.0])
        balc_parts: List[mf.Manifold] = [batch_diff(deck_base, [bay_cut_l, bay_cut_r])]

        for sy in (-1.0, 1.0):
            truss = build_corbel_gusset_bracket(r_inner=bx0 + 1.0, r_outer=bx1 + 1.2, z_bot=BALC_Z - 28.0, z_top=BALC_Z, thickness_y=5.4, open_truss=True)
            balc_parts.append(truss.translate([0.0, sy * (by_half - 2.7), 0.0]))
            # TRUE RECTANGULAR INDUSTRIAL STANCHION GUARDRAIL!
            balc_parts.append(build_industrial_stanchion_guardrail((bx0 + 4.5, sy * (by_half - 1.5)), (bx1 - 1.2, sy * (by_half - 1.5)), z_base=BALC_Z, height_z=12.8, thick_mm=2.4))

        tread = build_diamond_tread_plate_rect(bx0 + 3.0, bx1 - 1.2, -(by_half - 4.0), by_half - 4.0, BALC_Z, pitch=6.0, rib_h=0.68)
        dock_add, dock_cut = build_canlock_dock_port(r_mount=bx1 - 2.5, z_deck=BALC_Z, z_support_bot=BALC_Z - 14.0, port_w=30.0, protrusion=9.5)
        balc_parts.extend([tread, dock_add])
        adds.append(batch_union(balc_parts).rotate([0.0, 0.0, ang]))
        cuts.append(dock_cut.rotate([0.0, 0.0, ang]))

    adds.append(build_radial_rivet_ring(R_OUT + 3.2, 6.5, n=24, rivet_r=1.25, rivet_h=0.95, axis="radial"))
    adds.append(build_radial_rivet_ring(R_OUT + 3.2, H - 6.5, n=24, rivet_r=1.25, rivet_h=0.95, axis="radial"))

    bore_cut, ribs_add = build_compliant_can_bore_with_ribs(CAN76_BORE_R, CAN76_RIB_TIP_R, z_start=0.0, z_end=H, n_ribs=12, lead_in_top=True, lead_in_bot=True)
    cuts.append(bore_cut)

    body = batch_diff(batch_union(adds), cuts)
    body = batch_union([body, ribs_add])
    body = keep_main_island(clamp_z0_flat(slice_above_z(body, 0.0)))
    return body, {"caliber": 76, "balcony_z_mm": BALC_Z, "role": "slide_over_mid"}


# ==============================================================================
# CF07: Twin-Can Horizontal Boiler Cradle & Catwalk (2x Horizontal Coke Ø66 mm)
# ==============================================================================
def build_cf07() -> Tuple[mf.Manifold, Dict[str, Any]]:
    """
    Cycle 4 360-DEGREE SHOWPIECE POLISH:
      - Added outer stiffening flanges, tie-down bolt lugs & concrete plinth seam grooves along all saddle ribs!
      - Added FULL REAR (-X) TRANSFER PIPE MANIFOLD, circular bolted inspection hatch, and recessed pressure
        vent grille for 360-degree visual parity with the hero front valve station!
    """
    CAN_Y = 43.5
    CAN_CZ = 43.2
    CATWALK_Z = 52.0
    SADDLE_TOP = 33.5

    plinth = loft_rings_manifold([
        np.asarray([(-76, -77, 0), (77, -77, 0), (77, 77, 0), (-76, 77, 0)], dtype=np.float64),
        np.asarray([(-76, -77, 5.2), (77, -77, 5.2), (77, 77, 5.2), (-76, 77, 5.2)], dtype=np.float64),
        np.asarray([(-72, -73, 10.5), (73, -73, 10.5), (73, 73, 10.5), (-72, 73, 10.5)], dtype=np.float64),
    ], cap_start=True, cap_end=True)

    adds: List[mf.Manifold] = [plinth]
    cuts: List[mf.Manifold] = []

    # 3 muscular discrete bolted saddle bolsters + outer stiffening flanges & tie-down anchor bolts!
    for sx in (-46.0, -4.0, 38.0):
        bolster = chamfered_z_prism(14.5, 146.0, SADDLE_TOP - 4.0, ch_xy=2.2, ch_top=1.6).translate([sx, 0.0, 4.0])
        strap = chamfered_z_prism(18.8, 150.0, SADDLE_TOP - 8.0, ch_xy=2.6, ch_top=1.6).translate([sx, 0.0, 5.0])
        adds.extend([bolster, strap])
        pier = build_stepped_buttress_pier(depth_x=14.0, width_y=12.8, height_z=SADDLE_TOP - 2.0, top_depth_x=5.8)
        for sy in (-1.0, 1.0):
            adds.append(pier.translate([67.0, 0.0, 0.0]).rotate([0.0, 0.0, 90.0 * sy]).translate([sx, 0.0, 0.0]))
            # Tie-down anchor bolt lugs on saddle ears & plinth perimeter!
            adds.append(support_free_hex_bolt(r_base=1.35, proud_mm=1.05, axis="+Z").translate([sx, sy * 71.5, SADDLE_TOP - 0.1]))
            adds.append(support_free_hex_bolt(r_base=1.25, proud_mm=0.95, axis="+Z").translate([sx + 16.0, sy * 70.5, 10.4]))

    # Concrete plinth expansion seam grooves dividing the floor bays!
    for gx in (-25.0, 17.0):
        cuts.append(box_xyz(gx - 0.75, gx + 0.75, -73.0, 73.0, 9.6, 12.0))

    # Rear & front tank end-cap bulkheads + semi-circular collar bezels
    for ex in (-64.5, 57.0):
        stop = chamfered_z_prism(9.2, 142.0, 34.0, ch_xy=2.2, ch_top=1.6).translate([ex, 0.0, 4.0])
        adds.append(stop)
        for sy in (-1.0, 1.0):
            cuff = mf.Manifold.cylinder(11.2, CAN66_BORE_R + 4.5, CAN66_BORE_R + 4.5, 32).rotate([0.0, 90.0, 0.0]).translate([ex - 5.6, sy * CAN_Y, CAN_CZ])
            cuff = cuff ^ box_xyz(ex - 6.6, ex + 6.6, sy * CAN_Y - 40.0, sy * CAN_Y + 40.0, 4.0, 38.0)
            adds.append(cuff)

    # Central raised diamond-tread steel catwalk spine + sleek bolted side curbs
    spine_pts = [
        (-10.5, 8.0), (10.5, 8.0), (10.5, CATWALK_Z - 11.0), (17.2, CATWALK_Z - 3.2),
        (17.2, CATWALK_Z), (-17.2, CATWALK_Z), (-17.2, CATWALK_Z - 3.2), (-10.5, CATWALK_Z - 11.0),
    ]
    adds.append(extrude_yz_profile(spine_pts, -64.0, 57.5))
    adds.append(build_diamond_tread_plate_rect(-60.5, 54.0, -13.5, 13.5, CATWALK_Z, pitch=6.0, rib_h=0.72))
    for sy in (-1.0, 1.0):
        adds.append(chamfered_z_prism(119.0, 3.0, 4.6, ch_xy=0.5, ch_top=0.6).translate([-3.0, sy * 15.6, CATWALK_Z - 0.5]))
        for bx in (-58.0, -32.0, -6.0, 20.0, 46.0):
            adds.append(chamfered_z_prism(4.4, 4.2, 6.2, ch_xy=0.6, ch_top=0.7).translate([bx, sy * 15.6, CATWALK_Z - 0.5]))

    # HERO FRONT (+X -> -Y) STEPPED VALVE MANIFOLD + TWIN SMOOTH 90° ELBOW PIPES + DUAL HANDWHEELS!
    man_block = chamfered_z_prism(19.0, 32.0, 38.0, ch_xy=2.4, ch_top=1.8).translate([66.5, 0.0, 4.0])
    man_cap = chamfered_z_prism(15.0, 26.0, 5.5, ch_xy=1.6, ch_top=1.2).translate([65.5, 0.0, 41.0])
    adds.extend([man_block, man_cap])
    adds.append(mf.Manifold.cylinder(4.5, 2.8, 2.6, 12).translate([65.5, 0.0, 45.8]))
    adds.append(build_spoked_valve_wheel(radius_mm=8.0, thick_mm=2.4, n_spokes=5).translate([65.5, 0.0, 49.0]))
    for gy in (-7.2, 7.2):
        g_bez = mf.Manifold.cylinder(3.6, 3.8, 3.5, 16).rotate([0.0, 90.0, 0.0]).translate([74.2, gy, 34.5])
        g_in = mf.Manifold.cylinder(2.2, 2.5, 2.5, 16).rotate([0.0, 90.0, 0.0]).translate([76.2, gy, 34.5])
        adds.append(g_bez - g_in)

    for sy in (-1.0, 1.0):
        elb = build_90deg_flanged_elbow_pipe(bend_r=15.5, pipe_r=5.2, z_center=22.5, straight_a=3.5, straight_b=14.5, grounded_to_z0=True)
        if sy > 0:
            elb = elb.mirror([0, 1, 0])
        adds.append(elb.translate([55.5, sy * CAN_Y, 0.0]))
        adds.append(mf.Manifold.cylinder(4.6, 9.0, 9.0, 8).rotate([0.0, 90.0, 0.0]).translate([58.0, sy * CAN_Y, 22.5]))

    w_boss = mf.Manifold.cylinder(5.5, 4.6, 3.8, 16).rotate([0.0, 90.0, 0.0]).translate([73.8, 0.0, 21.0])
    wheel = build_spoked_valve_wheel(radius_mm=10.2, thick_mm=2.8, n_spokes=5).rotate([0.0, 90.0, 0.0]).translate([78.6, 0.0, 21.0])
    w_prop = extrude_xz_profile([(72.5, 6.0), (79.2, 12.2), (79.2, 17.0), (72.5, 17.0)], -2.4, 2.4)
    adds.extend([w_boss, wheel, w_prop])

    # NEW FOR CYCLE 4: FULL 360-DEGREE REAR (-X) SECONDARY PIPE FLANGE, INSPECTION HATCH & LOUVER VENT!
    rear_louver = build_recessed_louver_panel(width_y=20.0, height_z=14.0, depth_x=4.5, n_slats=4).rotate([0.0, 0.0, 180.0]).translate([-67.5, 0.0, 21.5])
    adds.append(rear_louver)
    # Rear grounded cross-transfer pipe + bolted circular inspection flange on BOTH rear boiler bays!
    rear_pipe = mf.Manifold.cylinder(96.0, 4.0, 4.0, 12).rotate([90.0, 0.0, 0.0]).translate([-71.0, 48.0, 14.0])
    rear_ped = box_xyz(-73.5, -68.5, -48.0, 48.0, 4.0, 13.0)
    adds.extend([rear_pipe, rear_ped])
    for sy in (-1.0, 1.0):
        # Bolted octagonal rear tank inspection cap + flange collar
        rcap = mf.Manifold.cylinder(4.5, 8.2, 7.6, 8).rotate([0.0, -90.0, 0.0]).translate([-68.2, sy * CAN_Y, 18.0])
        adds.append(rcap)
        for b_ang in (0.0, 90.0, 180.0, 270.0):
            ba = math.radians(b_ang)
            adds.append(support_free_hex_bolt(r_base=0.95, proud_mm=0.85, axis="-X").translate([-72.7, sy * CAN_Y + 5.4 * math.cos(ba), 18.0 + 5.4 * math.sin(ba)]))

    for sy in (-1.0, 1.0):
        cuts.append(mf.Manifold.cylinder(124.2, CAN66_BORE_R, CAN66_BORE_R, 64).rotate([0.0, 90.0, 0.0]).translate([-62.1, sy * CAN_Y, CAN_CZ]))

    body = batch_diff(batch_union(adds), cuts)
    body = _orient_front_to_neg_y(body)
    body = keep_main_island(clamp_z0_flat(slice_above_z(body, 0.0)))
    body = safe_embed_shield(body, shield_w_mm=24.0)
    return body, {"caliber": 66, "can_count": 2, "top_can_z_mm": round(CAN_CZ + 33.02, 1), "role": "connection_horizontal"}


# ==============================================================================
# CF08: Universal Spanned Truss Catwalk Bridge (Connects ANY Can <-> ANY Can)
# ==============================================================================
def build_cf08() -> Tuple[mf.Manifold, Dict[str, Any]]:
    LEN_X = 160.0
    WID_Y = 66.0
    DECK_Z = 8.8
    WALL_H = 19.5

    deck = chamfered_z_prism(LEN_X - 14.0, WID_Y, DECK_Z, ch_xy=2.5, ch_top=1.0)
    adds: List[mf.Manifold] = [deck]
    cuts: List[mf.Manifold] = []

    # Stepped bolted steel bearing-shoe CanLock abutments + sharpened end cleats!
    for sx in (-1.0, 1.0):
        end_shoe = chamfered_z_prism(11.5, WID_Y - 3.5, DECK_Z + 1.5, ch_xy=1.8, ch_top=0.9).translate([sx * (LEN_X * 0.5 - 12.5), 0.0, 0.0])
        tongue = chamfered_z_prism(11.8, 15.6, DECK_Z - 2.4, ch_xy=1.4, ch_top=0.7).translate([sx * (LEN_X * 0.5 - 5.2), 0.0, 0.0])
        shoulder = chamfered_z_prism(10.5, 29.0, DECK_Z - 3.6, ch_xy=1.5, ch_top=0.7).translate([sx * (LEN_X * 0.5 - 6.0), 0.0, 0.0])
        adds.extend([end_shoe, tongue, shoulder])
        cuts.append(mf.Manifold.cylinder(MAGNET_H + 0.6, MAGNET_R, MAGNET_R, 32).translate([sx * (LEN_X * 0.5 - 4.8), 0.0, -0.2]))
        for sy in (-1.0, 1.0):
            adds.append(chamfered_z_prism(9.5, 8.8, DECK_Z + 6.4, ch_xy=1.2, ch_top=1.1).translate([sx * (LEN_X * 0.5 - 13.5), sy * 28.0, 0.0]))
            for by in (12.5, 20.5):
                adds.append(support_free_hex_bolt(r_base=1.15, proud_mm=0.95, axis="+Z").translate([sx * (LEN_X * 0.5 - 11.8), sy * by, DECK_Z + 1.4]))

    # TRUE 3D FLANGED WARREN TRUSS SIDE GIRDERS + BOLDER RIVETED TRIANGULAR NODE GUSSETS!
    for sy in (-1.0, 1.0):
        y_center = sy * 29.5
        ax = "+Y" if sy > 0 else "-Y"
        web_xz = [(-64.0, DECK_Z - 1.0), (64.0, DECK_Z - 1.0), (46.0, DECK_Z + WALL_H), (-46.0, DECK_Z + WALL_H)]
        adds.append(extrude_xz_profile(web_xz, y_center - 2.0, y_center + 2.0))

        for wx in (-44.0, -22.0, 0.0, 22.0, 44.0):
            tri_up = [(wx - 9.0, DECK_Z + 3.4), (wx + 9.0, DECK_Z + 3.4), (wx, DECK_Z + 14.0)]
            cuts.append(extrude_xz_profile(tri_up, y_center - 5.0, y_center + 5.0))
        for ix in (-33.0, -11.0, 11.0, 33.0):
            tri_dn = [(ix, DECK_Z + 6.8), (ix + 7.2, DECK_Z + 14.4), (ix, DECK_Z + 16.4), (ix - 7.2, DECK_Z + 14.4)]
            cuts.append(extrude_xz_profile(tri_dn, y_center - 5.0, y_center + 5.0))

        top_chord_yz = [
            (y_center - 2.0, DECK_Z + WALL_H - 3.6),
            (y_center + 2.0, DECK_Z + WALL_H - 3.6),
            (y_center + 3.8, DECK_Z + WALL_H - 1.8),
            (y_center + 3.8, DECK_Z + WALL_H + 0.6),
            (y_center + 2.6, DECK_Z + WALL_H + 1.7),
            (y_center - 2.6, DECK_Z + WALL_H + 1.7),
            (y_center - 3.8, DECK_Z + WALL_H + 0.6),
            (y_center - 3.8, DECK_Z + WALL_H - 1.8),
        ]
        adds.append(extrude_yz_profile(top_chord_yz, -46.8, 46.8))
        adds.append(chamfered_z_prism(128.0, 7.6, 4.2, ch_xy=0.8, ch_top=0.8).translate([0.0, y_center, DECK_Z - 1.0]))

        # Bolder riveted triangular node gusset plates at every vertex (3 hex bolts per node!)
        for gx in (-44.0, -22.0, 0.0, 22.0, 44.0):
            adds.append(double_bevel_box(9.2, 8.0, 6.4, ch_bot=1.0, ch_top=0.9).translate([gx, y_center, DECK_Z - 0.5]))
            adds.append(double_bevel_box(8.8, 7.8, 5.8, ch_bot=1.9, ch_top=0.9).translate([gx, y_center, DECK_Z + WALL_H - 4.8]))
            for dx_b in (-2.2, 0.0, 2.2):
                adds.append(support_free_hex_bolt(r_base=0.95, proud_mm=0.9, axis=ax).translate([gx + dx_b, y_center + sy * 4.0, DECK_Z + 2.0]))
            for dx_b in (-1.8, 1.8):
                adds.append(support_free_hex_bolt(r_base=0.95, proud_mm=0.9, axis=ax).translate([gx + dx_b, y_center + sy * 3.9, DECK_Z + WALL_H - 2.0]))

        adds.append(mf.Manifold.cylinder(122.0, 3.0, 3.0, 12).rotate([0.0, 90.0, 0.0]).translate([-61.0, sy * 32.8, 3.5]))
        for rx in np.linspace(-55.0, 55.0, 11):
            adds.append(support_free_hex_bolt(r_base=1.0, proud_mm=0.85, axis=ax).translate([float(rx), sy * 33.0, 6.8]))

    # 3-BAY DIVIDED WALKWAY DECK (bold transverse floor-beam seams + chamfered deck border frames!)
    for bay_x0, bay_x1 in [(-64.5, -23.5), (-20.5, 20.5), (23.5, 64.5)]:
        adds.append(build_diamond_tread_plate_rect(bay_x0, bay_x1, -23.8, 23.8, DECK_Z, pitch=6.2, rib_h=0.72))
    # Heavy bolted transverse floor-beam dividers separating the 3 bays + side border deck curb frames!
    for bx in (-66.0, -22.0, 22.0, 66.0):
        adds.append(chamfered_z_prism(4.0, 51.0, 1.5, ch_xy=0.4, ch_top=0.45).translate([bx, 0.0, DECK_Z - 0.2]))
        for by in (-18.0, 0.0, 18.0):
            adds.append(support_free_hex_bolt(r_base=0.85, proud_mm=0.7, axis="+Z").translate([bx, by, DECK_Z + 1.25]))
    for sy in (-1.0, 1.0):
        adds.append(chamfered_z_prism(134.0, 2.2, 1.3, ch_xy=0.3, ch_top=0.35).translate([0.0, sy * 24.4, DECK_Z - 0.2]))

    body = batch_diff(batch_union(adds), cuts)
    body = keep_main_island(clamp_z0_flat(slice_above_z(body, 0.0)))
    body = safe_embed_shield(body, shield_w_mm=20.0)
    return body, {"caliber": "universal", "clear_width_mm": 50.0, "length_mm": LEN_X, "role": "connection_bridge"}


# ==============================================================================
# CF09: Curved-Saddle Airlock Bulkhead & Ladder Rig (Glue-On Curved Coke Hull R33)
# ==============================================================================
def build_cf09() -> Tuple[mf.Manifold, Dict[str, Any]]:
    H = 72.0
    CAN_R = 33.25
    CENTER_X = -CAN_R

    n_arc = 36
    angs = np.linspace(math.radians(-52.0), math.radians(54.0), n_arc)

    def _curved_profile_shell(r_in: float, profile_rz: Sequence[Tuple[float, float]]) -> mf.Manifold:
        rings: List[np.ndarray] = []
        for r_out, z_v in profile_rz:
            pts_xy = [(CENTER_X + r_out * math.cos(a), r_out * math.sin(a)) for a in angs]
            pts_xy += [(CENTER_X + r_in * math.cos(a), r_in * math.sin(a)) for a in reversed(angs)]
            rings.append(np.asarray([(x, y, z_v) for x, y in pts_xy], dtype=np.float64))
        return loft_rings_manifold(rings, cap_start=True, cap_end=True)

    saddle = _curved_profile_shell(CAN_R - 1.5, [
        (CAN_R + 11.4, 0.0),
        (CAN_R + 11.4, 4.6),
        (CAN_R + 8.6, 7.4),
        (CAN_R + 8.6, H - 8.5),
        (CAN_R + 11.6, H - 5.5),
        (CAN_R + 11.6, H - 1.2),
        (CAN_R + 10.2, H),
    ])

    adds: List[mf.Manifold] = [saddle]
    cuts: List[mf.Manifold] = []

    # High-detail v4 submarine blast bulkhead door (triple-knuckle hinges, 4 locking dogs, 16 perimeter bolts!)
    door = build_armored_bulkhead_door_module(width_y=33.5, height_z=56.0, depth_x=15.8, with_brow_visor=True, with_wheel=True)
    adds.append(door.translate([-2.5, -8.5, 0.0]))
    adds.append(build_recessed_louver_panel(width_y=25.0, height_z=7.8, depth_x=4.8, n_slats=3).translate([11.4, -8.5, 59.8]))

    # Clamped vertical armored power conduit flanking left edge + bolted clamps!
    adds.append(mf.Manifold.cylinder(H - 6.0, 2.9, 2.9, 14).translate([-1.5, -27.2, 3.0]))
    for cz in (10.0, 27.0, 44.0, 61.0):
        adds.append(double_bevel_box(7.2, 7.6, 4.8, ch_bot=1.4, ch_top=0.9).translate([-3.5, -27.2, cz]))

    # v4 BOLD CLOSED 3-HOOP SAFETY-CAGE LADDER & DIAMOND-GRATED MID-LANDING!
    ladder = build_support_free_industrial_ladder(height_z=H - 1.5, width_y=17.2, rung_pitch=8.2, rail_r=2.0, with_upper_cage=True)
    lad_ang = 28.0
    lx = CENTER_X + (CAN_R + 9.2) * math.cos(math.radians(lad_ang))
    ly = (CAN_R + 9.2) * math.sin(math.radians(lad_ang))
    adds.append(ladder.rotate([0.0, 0.0, lad_ang]).translate([lx, ly, 0.0]))

    # Dense curved cornice rivet rows along top & bottom rims!
    for rz in (2.5, H - 3.2):
        for r_deg in np.linspace(-44.0, 46.0, 12):
            ra = math.radians(float(r_deg))
            bx = CENTER_X + (CAN_R + 11.6) * math.cos(ra)
            by = (CAN_R + 11.6) * math.sin(ra)
            adds.append(support_free_hex_bolt(r_base=1.1, proud_mm=0.9, axis="+X").rotate([0.0, 0.0, float(r_deg)]).translate([bx, by, rz]))

    cuts.append(mf.Manifold.cylinder(H + 12.0, CAN_R, CAN_R, 72).translate([CENTER_X, 0.0, -6.0]))
    for g_deg in (-36.0, -24.0, -12.0, 0.0, 12.0, 24.0, 36.0):
        ga = math.radians(g_deg)
        cuts.append(mf.Manifold.cylinder(H - 8.0, 0.95, 0.95, 8).translate([CENTER_X + (CAN_R + 0.4) * math.cos(ga), (CAN_R + 0.4) * math.sin(ga), 4.0]))

    body = batch_diff(batch_union(adds), cuts)
    body = _orient_front_to_neg_y(body)
    body = keep_main_island(clamp_z0_flat(slice_above_z(body, 0.0)))
    return body, {"caliber": 66, "saddle_r_mm": CAN_R, "role": "glue_on_curved_hull"}


# ==============================================================================
# CF10: Top-Glue Reactor Pressure Dome & Turret Cupola (Glue-On Top / Command Deck)
# ==============================================================================
def build_cf10() -> Tuple[mf.Manifold, Dict[str, Any]]:
    BASE_R = 42.5
    DOME_R = 36.5
    CROWN_Z = 40.5

    # 3-tier overlapping armored shingle pressure dome + <= 41 deg bolted equatorial seam ring!
    dome = stepped_cylinder_hull([
        (BASE_R, 0.0),
        (BASE_R, 4.8),
        (BASE_R - 2.4, 7.0),
        (DOME_R + 1.8, 7.0),
        (DOME_R + 0.4, 15.0),
        (DOME_R - 1.0, 15.8),
        (DOME_R + 0.6, 17.8),      # 38.6 deg flare -> ZERO overhang!
        (DOME_R + 0.6, 20.0),
        (DOME_R - 3.6, 24.5),
        (DOME_R - 5.0, 25.4),
        (DOME_R - 4.4, 26.8),      # 23 deg flare -> ZERO overhang!
        (DOME_R - 11.4, 33.5),
        (DOME_R - 12.8, 34.4),
        (DOME_R - 12.4, 35.6),
        (18.0, CROWN_Z),
    ], segs=48)

    adds: List[mf.Manifold] = [dome]
    cuts: List[mf.Manifold] = []

    # 8 RADIAL BOLTED BASE ANCHOR CLEATS around the outer mounting flange!
    adds.append(build_bolted_base_anchor_lugs(r_skirt=BASE_R - 0.5, n_lugs=8, lug_len=5.8, lug_w=8.6, lug_h=5.2, rot_offset_deg=22.5))

    # Curved rivet rows along equatorial seam ring & armor plate tiers!
    adds.append(build_radial_rivet_ring(DOME_R + 0.6, 18.5, n=24, rivet_r=1.1, rivet_h=0.9, axis="radial", rot_offset_deg=7.5))
    adds.append(build_radial_rivet_ring(DOME_R - 4.2, 27.6, n=24, rivet_r=1.0, rivet_h=0.85, axis="radial", rot_offset_deg=7.5))
    adds.append(build_radial_rivet_ring(DOME_R - 10.2, 33.0, n=16, rivet_r=0.95, rivet_h=0.8, axis="radial", rot_offset_deg=11.25))

    # 8 heavy radial structural meridian ribs
    rib_pts_xz = [
        (DOME_R - 3.0, 4.0),
        (DOME_R + 3.2, 4.0),
        (DOME_R + 2.6, 12.5),
        (DOME_R + 0.4, 19.5),
        (DOME_R - 4.2, 26.5),
        (DOME_R - 10.6, 33.2),
        (19.0, CROWN_Z - 0.8),
        (14.5, CROWN_Z - 0.8),
    ]
    rib = extrude_xz_profile(rib_pts_xz, -2.8, 2.8)
    for i in range(8):
        adds.append(rib.rotate([0.0, 0.0, i * 45.0 + 22.5]))

    # Deepened recessed armored louver vent grilles in ALL 4 opposing/diagonal dome bays!
    louver_bay = build_recessed_louver_panel(width_y=15.5, height_z=11.0, depth_x=6.8, n_slats=4)
    upper_vent = build_recessed_louver_panel(width_y=12.5, height_z=6.8, depth_x=5.6, n_slats=2)
    for ang in (45.0, 135.0, 225.0, 315.0):
        adds.append(louver_bay.translate([DOME_R - 5.6, 0.0, 8.6]).rotate([0.0, 0.0, ang]))
        adds.append(upper_vent.translate([DOME_R - 10.8, 0.0, 23.2]).rotate([0.0, 0.0, ang]))

    # 3 CHUNKY ANGLED EXHAUST STACKS with heavy bolted base collars + double heat-shield rings!
    for az_deg, sc_h, sc_r in [(100.0, 28.0, 4.5), (128.0, 32.5, 5.1), (156.0, 25.5, 4.3)]:
        stack = stepped_cylinder_hull([
            (sc_r + 2.8, 0.0),
            (sc_r + 2.8, 4.4),
            (sc_r + 1.2, 6.2),
            (sc_r, 7.2),
            (sc_r, sc_h - 11.5),
            (sc_r + 1.5, sc_h - 10.2),
            (sc_r + 1.5, sc_h - 8.6),
            (sc_r, sc_h - 7.6),
            (sc_r, sc_h - 6.2),
            (sc_r + 1.5, sc_h - 5.0),
            (sc_r + 1.5, sc_h - 3.6),
            (sc_r + 0.4, sc_h - 2.6),
            (sc_r + 2.0, sc_h - 1.4),
            (sc_r + 1.4, sc_h),
        ], segs=16)
        bore = mf.Manifold.cylinder(9.5, sc_r - 1.5, sc_r - 1.5, 16).translate([0.0, 0.0, sc_h - 7.2])
        stack = (stack - bore).rotate([0.0, 27.0, 0.0]).translate([21.5, 0.0, 18.0]).rotate([0.0, 0.0, az_deg])
        adds.append(stack)

    # HERO FRONT (+X -> -Y) TWIN CURVED MANIFOLD PIPES + GAUGE CONSOLE + SPOKED WHEEL!
    console = chamfered_z_prism(16.0, 22.5, 25.0, ch_xy=2.2, ch_top=1.8).translate([DOME_R - 1.0, 0.0, 0.0])
    adds.append(console)
    for sy in (-1.0, 1.0):
        elb = build_90deg_flanged_elbow_pipe(bend_r=10.5, pipe_r=3.7, z_center=9.8, straight_a=3.0, straight_b=6.5, grounded_to_z0=True)
        if sy > 0:
            elb = elb.mirror([0, 1, 0])
        adds.append(elb.translate([DOME_R - 5.5, sy * 20.8, 0.0]))
    for gy in (-5.6, 5.6):
        g_bez = mf.Manifold.cylinder(3.8, 4.1, 3.6, 16).rotate([0.0, 90.0, 0.0]).translate([DOME_R + 4.2, gy, 20.5])
        g_face = mf.Manifold.cylinder(2.4, 2.7, 2.7, 16).rotate([0.0, 90.0, 0.0]).translate([DOME_R + 6.4, gy, 20.5])
        adds.append(g_bez - g_face)
    w_boss = mf.Manifold.cylinder(4.8, 3.9, 3.3, 16).rotate([0.0, 90.0, 0.0]).translate([DOME_R + 4.5, 0.0, 10.5])
    wheel = build_spoked_valve_wheel(radius_mm=7.6, thick_mm=2.5, n_spokes=5).rotate([0.0, 90.0, 0.0]).translate([DOME_R + 8.8, 0.0, 10.5])
    w_prop = extrude_xz_profile([(DOME_R + 2.5, 0.0), (DOME_R + 9.4, 3.6), (DOME_R + 9.4, 6.8), (DOME_R + 2.5, 6.8)], -2.0, 2.0)
    adds.extend([w_boss, wheel, w_prop])

    # SPOKED ARMORED TURRET CUPOLA HATCH MEDALLION + magnetic hardpoint!
    adds.append(build_spoked_turbine_hatch(r_outer=18.8, r_hole=8.2, z_deck=CROWN_Z + 0.2, n_spokes=6, with_center_hub=True))
    adds.append(build_radial_rivet_ring(BASE_R - 2.4, 4.8, n=24, rivet_r=1.2, rivet_h=0.95, axis="z"))

    cuts.append(mf.Manifold.cylinder(MAGNET_H + 0.6, MAGNET_R, MAGNET_R, 32).translate([0.0, 0.0, CROWN_Z + 3.9 - MAGNET_H]))

    body = batch_diff(batch_union(adds), cuts)
    body = _orient_front_to_neg_y(body)
    body = keep_main_island(clamp_z0_flat(slice_above_z(body, 0.0)))
    body = safe_embed_shield(body, shield_w_mm=22.0)
    return body, {"caliber": "top_universal", "base_od_mm": BASE_R * 2.0, "role": "glue_on_top"}


# ==============================================================================
# Suite Registry & CLI Entrypoint
# ==============================================================================
SPECS: List[Dict[str, Any]] = [
    {"id": "CF01", "slug": "buttressed_silo_plinth_coke", "title": "Buttressed Silo Foundation Plinth", "target_object": "Coke/Tallboy Can (Ø66mm)", "role": "END (Bottom)", "builder": build_cf01, "hero_azim": -32.0, "hero_elev": 28.0},
    {"id": "CF02", "slug": "command_bastion_crown_coke", "title": "Cantilevered Command Bastion Crown", "target_object": "Coke/Tallboy Can (Ø66mm)", "role": "END (Top)", "builder": build_cf02, "hero_azim": -36.0, "hero_elev": 30.0},
    {"id": "CF03", "slug": "megatower_gatehouse_plinth_pringles", "title": "Pringles Megatower Gatehouse Plinth", "target_object": "Pringles/Soup Can (Ø76mm)", "role": "END (Bottom)", "builder": build_cf03, "hero_azim": -30.0, "hero_elev": 27.0},
    {"id": "CF04", "slug": "flak_sponson_bastion_crown_pringles", "title": "Pringles Flak-Sponson Bastion Crown", "target_object": "Pringles/Soup Can (Ø76mm)", "role": "END (Top)", "builder": build_cf04, "hero_azim": -38.0, "hero_elev": 31.0},
    {"id": "CF05", "slug": "midbody_sniper_balcony_coke", "title": "Mid-Body Slip-On Sniper Balcony Girdle", "target_object": "Coke/Tallboy Can (Ø66mm)", "role": "SLIDE-OVER (Mid)", "builder": build_cf05, "hero_azim": -34.0, "hero_elev": 28.0},
    {"id": "CF06", "slug": "exotruss_walkring_sleeve_pringles", "title": "Pringles Exo-Truss Walk-Ring Sleeve", "target_object": "Pringles/Soup Can (Ø76mm)", "role": "SLIDE-OVER (Mid)", "builder": build_cf06, "hero_azim": -40.0, "hero_elev": 24.0},
    {"id": "CF07", "slug": "twincan_horizontal_boiler_cradle", "title": "Twin-Can Horizontal Boiler Cradle", "target_object": "2x Horizontal Coke (Ø66mm)", "role": "CONNECTION (Horiz)", "builder": build_cf07, "hero_azim": -32.0, "hero_elev": 29.0},
    {"id": "CF08", "slug": "universal_truss_catwalk_bridge", "title": "Universal Spanned Truss Catwalk Bridge", "target_object": "Any Can <-> Any Can", "role": "CONNECTION (Bridge)", "builder": build_cf08, "hero_azim": -34.0, "hero_elev": 30.0},
    {"id": "CF09", "slug": "curved_saddle_airlock_ladder_coke", "title": "Curved-Saddle Airlock & Ladder Rig", "target_object": "Coke Curved Hull (R33mm)", "role": "GLUE-ON (Curved)", "builder": build_cf09, "hero_azim": -28.0, "hero_elev": 22.0, "rear_azim": 148.0, "rear_elev": 22.0},
    {"id": "CF10", "slug": "top_glue_reactor_dome_cupola", "title": "Top-Glue Reactor Pressure Dome Cupola", "target_object": "Top Lid / Command Deck", "role": "GLUE-ON (Top)", "builder": build_cf10, "hero_azim": -32.0, "hero_elev": 28.0},
]


def main() -> None:
    ap = argparse.ArgumentParser(description="Build & evaluate CanForge 10-piece Upcycled Can Terrain Suite.")
    ap.add_argument("--round", type=int, required=True, choices=[1, 2, 3, 4], help="Improvement cycle (1..4)")
    ap.add_argument("--notes", type=str, default="", help="Iteration engineering notes")
    ap.add_argument("--pack-3mf", action="store_true", help="Pack audited Bambu P2S 3MF after build")
    ap.add_argument("--evolution", action="store_true", help="Compose R1..RN evolution sheets")
    args = ap.parse_args()

    here = Path(__file__).resolve().parent
    src_files = [here / "canforge_primitives.py", here / "canforge_suite.py"]
    run_canforge_round(args.round, src_files, SPECS, notes=args.notes)
    if args.evolution:
        compose_evolution_sheets([f"r{i}" for i in range(1, args.round + 1)])
    if args.pack_3mf:
        pack_canforge_suite_3mf(f"r{args.round}")


if __name__ == "__main__":
    main()
