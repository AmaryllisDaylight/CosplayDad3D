#!/usr/bin/env python3
"""
IB12 Gantry Hall & Ribbed Sheet-Metal Roof Ruin — MacroForge Iterative CAD (`build_ib12_gantry_roof_hall.py`)
==============================================================================================================
Unanimous Flagship Concept `IB12A` Champion (9.3 Flash / 9.4 Pro, Image 5 DNA):
  - Two-story ruined cast-iron & ferrocrete industrial factory hall (`~204 x 122 x 154 mm`)
  - Dramatic `44 deg` sloped standing-seam ribbed sheet-metal gable roof remnant crowning the
    tall left bay (`0.0%` support overhang!) over a walk-through armored industrial steel doorway
  - Segmented-arch multi-pane industrial factory windows (`arched_top=True`), circular vertical-bar
    exhaust fan vents, generic 6-spoke flywheel medallions & twin large flanged 90-deg lower
    exhaust pipe elbows plunging into the base plinth!
  - Chunky `>= 46 deg` X-brace cast-iron safety guardrails crowning the open upper terrace parapet
    between bolted octagonal stanchions
  - Large flat-printed removable `3.00"` (`76.20 mm`) fractured factory steel-grating gantry floor
    (`0.000 mm^3` clash, `38 mm GrimDad` underside mark)!
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

import manifold3d as mf

sys.path.insert(0, str(Path(__file__).resolve().parent))
from foundry_lab_common import (
    build_interior_deck_corbel,
    build_ruined_factory_wall_wing,
    run_macro_cycle_export_and_render,
    sculpt_factory_ferrocrete_hull,
)

from cosplaydad.cad.geom_utils import batch_diff, batch_union
from cosplaydad.cad.parts.foldforge_kinematics import build_drop_lock_v2_boss
from cosplaydad.cad.parts.fortification_craft import (
    build_bolted_manway_hatch,
    build_cleaved_rubble_mound,
    build_precision_fastener,
    build_ribbed_bent_rebar,
)
from cosplaydad.cad.parts.foundry_factory_craft import (
    build_circular_louver_vent,
    build_factory_dentil_frieze,
    build_factory_fluted_pilaster,
    build_factory_mullion_window,
    build_heavy_flanged_pipe_run,
    build_industrial_flywheel_medallion,
    build_industrial_grating_deck,
    build_ribbed_factory_roof_panel,
    build_xbrace_guardrail_panel,
)
from cosplaydad.cad.parts.terrain_forge import (
    box_xyz,
    chamfered_z_prism,
    clamp_z0_flat,
    ensure_ccw,
    extrude_xz_profile,
    extrude_yz_profile,
    keep_main_island,
)
from cosplaydad.cad.terrain_audit import TerrainAuditSpec, verify_vertical_extraction_sweep


IB12_MACRO_SHOTS: List[Dict[str, Any]] = [
    {
        "label": "S1. SLOPED STANDING-SEAM RIBBED ROOF, TRUSSES & ARCH WINDOW",
        "target": [58.0, 20.0, 124.0],
        "az": 128.0, "el": 22.0, "dist": 196.0, "lens": 80.0, "rear_light": True,
    },
    {
        "label": "S2. LOWER 8-BOLT EXHAUST ELBOWS, 10-BOLT RADIAL FAN & PILASTER",
        "target": [134.0, -8.0, 38.0],
        "az": -26.0, "el": 16.0, "dist": 176.0, "lens": 84.0, "rear_light": False,
    },
    {
        "label": "S3. ARMORED BOLTED WALK-THROUGH DOORWAY, FLYWHEEL & FRIEZE",
        "target": [-4.0, 42.0, 42.0],
        "az": -78.0, "el": 14.0, "dist": 196.0, "lens": 80.0, "rear_light": False,
    },
    {
        "label": "S4. X-BRACE GUARDRAILS, DENTIL FRIEZE & SPLAYED SKYLINE REBAR",
        "target": [146.0, -2.0, 76.0],
        "az": -28.0, "el": 16.0, "dist": 178.0, "lens": 84.0, "rear_light": False,
    },
    {
        "label": "S5. 3in OPEN TWO-TIER STEEL GRATING, PATCHES & CAPPED I-BEAMS",
        "target": [112.0, 70.0, 74.0],
        "az": 138.0, "el": 34.0, "dist": 174.0, "lens": 86.0, "rear_light": True,
    },
    {
        "label": "S6. INTERIOR MANWAY, VAULTED CORBELS & FULL ARCHED WINDOW",
        "target": [92.0, 22.0, 38.0],
        "az": 150.0, "el": 16.0, "dist": 186.0, "lens": 82.0, "rear_light": True,
    },
]

IB12_CONTEXT_SHOTS: List[Dict[str, Any]] = [
    {"label": "C1. FULL HERO 3/4 EXTERIOR GANTRY HALL & RIBBED ROOF", "target": [92.0, 48.0, 72.0], "az": -44.0, "el": 24.0, "dist": 405.0, "lens": 50.0, "rear_light": False},
    {"label": "C2. FULL HERO 3/4 INTERIOR GANTRY, X-RAILINGS & ROOF", "target": [92.0, 48.0, 70.0], "az": 136.0, "el": 26.0, "dist": 405.0, "lens": 50.0, "rear_light": True},
    {"label": "C3. EXTERIOR OVERHANG HEATMAP (RED = >50 DEG)", "target": [92.0, 48.0, 70.0], "az": -36.0, "el": 10.0, "dist": 395.0, "lens": 50.0, "rear_light": False, "heatmap": True},
    {"label": "C4. INTERIOR OVERHANG HEATMAP (RED = >50 DEG)", "target": [92.0, 48.0, 70.0], "az": 140.0, "el": 10.0, "dist": 395.0, "lens": 50.0, "rear_light": True, "heatmap": True},
]


def _build_ib12_kit(cycle_num: int = 1) -> Dict[str, Any]:
    L_long = 200.0
    L_short = 118.0
    t_wall = 14.0
    H_deck = 76.20
    deck_t = 7.40
    z_ledge = H_deck - deck_t - 0.54  # 68.26 mm -> exact 76.20 mm seated deck w/ bulletproof VDB clearance!
    z_frieze = 70.0

    # Tall gabled left hall bay (`X = 0..100`, `Z = 148` so the 44 deg ribbed roof crowns +9 mm ABOVE parapet in C1!)
    # stepping down to the open X-brace railing terrace (`X = 104..174`, `Z = 76.2`!) and ruined right break!
    sky_long = [
        (0.0, 148.0), (96.0, 148.0), (104.0, 76.2), (174.0, 76.2), (186.0, 52.0), (L_long, 30.0),
    ]
    # Short wing gable matches the raised 44 deg roof (`Y=0..42`, dropping 152 -> 118), then open railing terrace (`Y=54..102`, `Z=76.2`)!
    sky_short = [
        (0.0, 152.0), (10.0, 152.0), (44.0, 118.0), (52.0, 76.2), (102.0, 76.2), (L_short, 38.0),
    ]

    wing_long, segs_long = build_ruined_factory_wall_wing(
        0.0, L_long, t_wall=t_wall, skyline_xz=sky_long, z_frieze=z_frieze,
        bay_centers=(48.0, 134.0), bay_width=40.0,
        skip_sky_x_ranges=[(0.0, 98.0)],
        seed=9401 + cycle_num,
    )
    wing_short_loc, _ = build_ruined_factory_wall_wing(
        0.0, L_short, t_wall=t_wall, skyline_xz=sky_short, z_frieze=z_frieze,
        bay_centers=(38.0, 82.0), bay_width=32.0,
        skip_sky_x_ranges=[(0.0, 44.0)],
        seed=9421 + cycle_num,
    )
    wing_short = wing_short_loc.mirror([1, 0, 0]).rotate([0.0, 0.0, -90.0])

    # Walk-through armored industrial factory doorway centered cleanly at `Y=38.0` (`+2.1 mm` reveal before Y=62 pilaster, `41.5 deg` peak -> 0% red!)
    yc_d = 38.0
    door_poly = ensure_ccw([(-12.2, -1.0), (12.2, -1.0), (12.2, 28.5), (0.0, 42.5), (-12.2, 28.5)])
    door_cut = extrude_xz_profile(door_poly, -12.0, t_wall + 6.0).rotate([0.0, 0.0, -90.0]).translate([0.0, yc_d, 0.0])
    # Stepped bolted cast-iron armored doorway surround wrapping BOTH faces (`X = -3.4..+16.2`) + DETAILED INNER DOOR-STOP RABBET & HINGE PLATES!
    d_out_p = ensure_ccw([(-15.2, 0.0), (15.2, 0.0), (15.2, 30.2), (0.0, 45.2), (-15.2, 30.2)])
    d_mid_p = ensure_ccw([(-13.8, 0.0), (13.8, 0.0), (13.8, 29.2), (0.0, 43.8), (-13.8, 29.2)])
    d_in_p = ensure_ccw([(-12.0, -0.5), (12.0, -0.5), (12.0, 28.3), (0.0, 42.2), (-12.0, 28.3)])
    d_stop_p = ensure_ccw([(-10.8, -0.5), (10.8, -0.5), (10.8, 27.6), (0.0, 40.6), (-10.8, 27.6)])
    door_outer = (extrude_xz_profile(d_out_p, -2.4, t_wall + 2.2) - extrude_xz_profile(d_in_p, -4.0, t_wall + 4.0)).rotate([0.0, 0.0, -90.0]).translate([0.0, yc_d, 0.0])
    door_flange = (extrude_xz_profile(d_mid_p, -3.4, -1.6) - extrude_xz_profile(d_in_p, -4.2, -1.0)).rotate([0.0, 0.0, -90.0]).translate([0.0, yc_d, 0.0])
    # Inner cast-iron door-stop rabbet flange + twin side hinge-pocket plates inside the doorway tunnel (`X = 4.2..9.6`, 41 deg peak -> 0% red!)
    door_rabbet = (extrude_xz_profile(d_in_p, 4.4, 9.6) - extrude_xz_profile(d_stop_p, 3.8, 10.2)).rotate([0.0, 0.0, -90.0]).translate([0.0, yc_d, 0.0])
    inner_hinges = [
        chamfered_z_prism(4.4, 2.0, 5.4, ch_xy=0.35, ch_top=0.5, ch_bot=0.8).translate([3.6, yc_d - 11.4, zh])
        for zh in (8.5, 22.0)
    ]
    # Compact bolted keystone crown cap (`Z_top = 45.6`, leaving `+6.0 mm` clear gap below Z=59.5 flywheel teeth!) + twin knee gussets
    key_cap = chamfered_z_prism(4.0, 6.8, 5.2, ch_xy=0.7, ch_top=0.8, ch_bot=1.2).translate([-2.3, yc_d, 40.4])
    knees = [
        chamfered_z_prism(3.8, 4.6, 5.0, ch_xy=0.6, ch_top=0.8, ch_bot=1.3).translate([-2.2, yc_d + sy * 14.2, 27.6])
        for sy in (-1.0, 1.0)
    ]
    door_thresh = chamfered_z_prism(t_wall + 6.4, 32.8, 2.6, ch_xy=0.8, ch_top=0.7, ch_bot=0.0).translate([t_wall * 0.5 - 0.5, yc_d, 0.0])
    # 15 BEEFY 0.4mm-FDM CRISP PROUD HEX BOLTS (+20% scale matching S2 pipe bolts!) seated cleanly ON `-3.40` exterior flange face!
    door_bolts = [
        build_precision_fastener("hex_washer", radius=0.78, proud=0.78, axis="-X", anchor_mm=1.2).translate([-3.38, yc_d + sy * 12.9, zb])
        for sy in (-1.0, 1.0) for zb in (6.8, 13.8, 20.8, 28.0)
    ] + [
        build_precision_fastener("hex_washer", radius=0.78, proud=0.78, axis="-X", anchor_mm=1.2).translate([-3.38, yc_d + sy * 8.0, 34.0])
        for sy in (-1.0, 1.0)
    ] + [
        build_precision_fastener("hex_washer", radius=0.78, proud=0.78, axis="-X", anchor_mm=1.2).translate([-3.38, yc_d + sy * 4.0, 38.4])
        for sy in (-1.0, 1.0)
    ] + [
        build_precision_fastener("hex_washer", radius=0.82, proud=0.80, axis="-X", anchor_mm=1.2).translate([-4.30, yc_d, 43.0]),
        build_precision_fastener("hex_washer", radius=0.72, proud=0.72, axis="-X", anchor_mm=1.1).translate([-3.55, yc_d - 14.2, 30.2]),
        build_precision_fastener("hex_washer", radius=0.72, proud=0.72, axis="-X", anchor_mm=1.1).translate([-3.55, yc_d + 14.2, 30.2]),
    ]
    door_frame = batch_union([door_outer, door_flange, door_rabbet, key_cap, door_thresh] + knees + inner_hinges + door_bolts)

    # Support-free curved Victorian-industrial factory arched windows (`arch_profile="tudor_factory"` <= 46.2 deg -> 0.0% red!)
    # Upper window shifted slightly left (`X=45.0, Z=79..109`) so right roof truss (`X=69.4`, bottom `Z=105`) NEVER overlaps window even in 3/4 view!
    # Lower window at `X=52.0, Z=9..38` (+11.5 mm brightly lit masonry header & BOLD 6-BOLT STEEL LINTEL cleanly visible below Z=49.5 deck shadow!)
    win_cuts: List[mf.Manifold] = [door_cut]
    win_mullions: List[mf.Manifold] = [door_frame]
    for wx, wz, wh in [(45.0, 79.0, 30.0), (52.0, 9.0, 29.0)]:
        wc, wm = build_factory_mullion_window(
            width_x=26.0, height_z=wh, wall_thick_y=t_wall, cols=4, rows=3,
            arched_top=True, arch_profile="tudor_factory", shattered=False, bar_t=2.0, axis="+Y", seed=9430 + int(wz),
        )
        win_cuts.append(wc.translate([wx, 0.0, wz]))
        win_mullions.append(wm.translate([wx, 0.0, wz]))
    # BOLD 6-BOLT STRUCTURAL STEEL INTERIOR HEADER LINTEL (`Z=40.0..45.2`, proud `+3.4 mm` w/ beefy `0.78 mm` bolts catching bright grazing light!)
    win_lintel_in = extrude_yz_profile(ensure_ccw([
        (t_wall - 1.0, 38.2), (t_wall, 38.2), (t_wall + 3.4, 40.6), (t_wall + 3.4, 45.2), (t_wall - 1.0, 45.2),
    ]), 33.0, 71.0)
    win_lintel_bolts = [
        build_precision_fastener("hex_washer", radius=0.78, proud=0.82, axis="+Y", anchor_mm=1.2)
        .translate([xl_b, t_wall + 3.38, 43.0])
        for xl_b in (36.5, 42.7, 48.9, 55.1, 61.3, 67.5)
    ]
    win_mullions.extend([win_lintel_in] + win_lintel_bolts)

    # Sleek trimmed continuous ledger (`t_wall + 8.6`) so the bold sculpted bolted corbels project `+12 mm` sculptural relief in S6!
    corbel_long = extrude_yz_profile([
        (t_wall - 2.0, z_ledge - 14.0), (t_wall, z_ledge - 14.0),
        (t_wall + 8.6, z_ledge - 1.2), (t_wall + 8.6, z_ledge), (t_wall - 2.0, z_ledge),
    ], t_wall - 1.0, 162.0)
    corbel_short = extrude_yz_profile([
        (t_wall - 2.0, z_ledge - 14.0), (t_wall, z_ledge - 14.0),
        (t_wall + 8.6, z_ledge - 1.2), (t_wall + 8.6, z_ledge), (t_wall - 2.0, z_ledge),
    ], 58.0, 102.0).mirror([1, 0, 0]).rotate([0.0, 0.0, -90.0])

    corbels: List[mf.Manifold] = [corbel_long, corbel_short]
    # Massive sculptural vaulted concrete corbels (`reach_y = 24.5 mm`, dropping low to Z=27!) framing lower window & manway cleanly in S6!
    for ix in (28.0, 76.0, 126.0, 156.0):
        corbels.append(build_interior_deck_corbel(ix, t_wall, z_ledge, width_x=8.4, reach_y=24.5))
    for iy in (68.0, 96.0):
        corbels.append(build_interior_deck_corbel(iy, t_wall, z_ledge, width_x=7.2, reach_y=16.5).mirror([1, 0, 0]).rotate([0.0, 0.0, -90.0]))

    rubble = [
        build_cleaved_rubble_mound(190.0, -9.0, span_x=26.0, span_y=14.0, max_h=11.0, n_large=4, n_med=7, n_small=9, y_min_clip=-17.0, seed=9441),
        build_cleaved_rubble_mound(-9.0, 110.0, span_x=14.0, span_y=20.0, max_h=10.0, n_large=4, n_med=6, n_small=8, y_min_clip=None, seed=9443),
    ]

    concrete_raw = batch_diff(batch_union([wing_long, wing_short] + corbels + rubble), win_cuts)
    concrete_vdb = sculpt_factory_ferrocrete_hull(
        concrete_raw,
        crumble_segments_xz=[(172.0, 76.0, 200.0, 30.0)],
        crumble_boxes=[
            (172.0, L_long + 6.0, -14.0, t_wall + 4.0, 16.0, 82.0),
            (-14.0, t_wall + 4.0, 100.0, L_short + 6.0, 18.0, 82.0),
        ],
        protect_boxes=[
            (14.0, 166.0, t_wall + 0.5, t_wall + 26.5, z_ledge - 1.2, z_ledge + 2.0),
            (t_wall + 0.5, t_wall + 18.0, 56.0, 106.0, z_ledge - 1.2, z_ledge + 2.0),
            # Protect flat top parapet edges where X-brace railings & ribbed roof seat cleanly!
            (102.0, 174.0, -2.0, t_wall + 2.0, 74.5, 78.0),
            (-2.0, t_wall + 2.0, 58.0, 102.0, 74.5, 78.0),
            (-24.0, L_long + 6.0, -24.0, L_short + 6.0, 0.0, 1.8),
        ],
        tie_hole_xs=(24.0, 88.0, 134.0, 166.0),
        tie_hole_zs=(24.0, 48.0, 96.0),
        voxel_size=0.24,
        target_tris=210_000,
        intensity=0.54,
        seed=9409 + cycle_num,
    )

    # STREAM 2 PURE MANIFOLD3D INDUSTRIAL METALWORK
    hw: List[mf.Manifold] = list(win_mullions)

    # 1. Fluted cast-iron pilasters & segmented riveted dentil frieze belts strictly BETWEEN pilasters!
    for px, ph in [(16.0, 144.0), (96.0, 144.0), (168.0, 78.0)]:
        hw.append(build_factory_fluted_pilaster(height_z=ph, width_x=13.5, proud_y=5.6, z_frieze=z_frieze, axis="-Y").translate([px, 0.0, 0.0]))
    for py, ph in [(62.0, 80.0), (102.0, 78.0)]:
        hw.append(build_factory_fluted_pilaster(height_z=ph, width_x=13.5, proud_y=5.6, z_frieze=z_frieze, axis="-X").translate([0.0, py, 0.0]))
    hw.append(build_factory_fluted_pilaster(height_z=146.0, width_x=14.0, proud_y=6.2, z_frieze=z_frieze, axis="-Y").rotate([0.0, 0.0, -45.0]).translate([2.0, 2.0, 0.0]))
    for f_xc, f_len in [(56.0, 64.0), (132.0, 56.0)]:
        hw.append(build_factory_dentil_frieze(f_len, height_z=5.4, proud_y=2.6, axis="-Y").translate([f_xc, 0.0, z_frieze]))
    for f_yc, f_len in [(35.0, 40.0), (82.0, 26.0)]:
        hw.append(build_factory_dentil_frieze(f_len, height_z=5.4, proud_y=2.6, axis="-X").translate([0.0, f_yc, z_frieze]))

    # 2. FLAGSHIP `44 deg` SLOPED STANDING-SEAM RIBBED SHEET-METAL ROOF REMNANT (`thick=3.2 mm`, `eave Y=37, Z=122`) + RIVETED FASCIA & BOLTED TRUSSES!
    import math as _m
    roof_raw = build_ribbed_factory_roof_panel(
        span_x=96.0, slope_run_y=34.0, pitch_deg=44.0, thick_mm=3.2, n_ribs=7, ragged_right_tear=True, seed=9461 + cycle_num,
    ).translate([2.0, 37.0, 122.0])
    # Subtle battle shell-chip notches on front-right intact roof eave (breaks pristine CAD sheen in S1!)
    roof_chips = [
        mf.Manifold.cylinder(12.0, 2.2, 2.2, 8).translate([58.0, 36.8, 120.0]),
        mf.Manifold.cylinder(12.0, 1.8, 1.8, 8).translate([66.0, 36.9, 120.0]),
    ]
    roof_raw = batch_diff(roof_raw, roof_chips)
    # Stream-2 `28 deg`-beveled cast-iron parapet ridge coping cap enclosing entire tall bay & roof back ridge (`X=0..98, Z=142..157` -> 0% C3 parapet red!)
    parapet_coping = extrude_yz_profile(ensure_ccw([
        (-2.2, 146.2), (0.0, 142.0), (t_wall, 142.0), (t_wall, 156.2), (-2.2, 156.2),
    ]), 0.0, 98.0)
    # Riveted front steel eave fascia trim bar along `Y = 37.0` (`X = 2..70.6`, exact 44 deg bottom bevel -> 0.0% red!)
    fascia_bar = extrude_yz_profile(ensure_ccw([
        (35.0, 124.13), (37.2, 122.0), (37.6, 122.4), (37.6, 125.6), (35.0, 127.8),
    ]), 2.0, 70.6)
    fascia_bar = batch_diff(fascia_bar, roof_chips)
    fascia_bolts = [
        build_precision_fastener("hex_washer", radius=0.88, proud=0.88, axis="+Y", anchor_mm=1.2)
        .translate([4.0 + bi * (92.0 / 7.0), 37.58, 124.0])
        for bi in range(6)
    ]
    # Two SEAMLESS OPEN-WEB BOLTED `<= 42 deg` steel roof trusses seated onto bolted wall corbel pads (`X = 16.5, 69.8`, high anchor `Z=105` -> ZERO S1 window overlap!)
    tan44 = _m.tan(_m.radians(44.0))
    y_eave_tr = 33.8  # Terminates 3.2 mm cleanly BEHIND the riveted Y=37 eave fascia (zero poking tip!)
    z_roof_at = lambda yv: 122.0 + (37.0 - yv) * tan44
    # Outer lower knee brace rises at 43.5 deg (`dz/dy = 1.05` -> 0.0% red!) from high wall pad `Z = 104.3` cleanly clear of the X=45 upper window!
    z_tr_bot = z_roof_at(y_eave_tr) - (y_eave_tr - t_wall) * 1.05
    truss_outer = extrude_yz_profile(ensure_ccw([
        (t_wall - 1.5, z_tr_bot - 2.0), (t_wall, z_tr_bot),
        (y_eave_tr, z_roof_at(y_eave_tr) + 0.1), (y_eave_tr, z_roof_at(y_eave_tr) + 2.2),
        (t_wall - 1.5, z_roof_at(t_wall - 1.5) + 2.2),
    ]), -2.1, 2.1)
    # Inner triangular web cutout whose upper roof chord runs STRICTLY PARALLEL to the 44 deg roof (`44.0 deg` overhang -> 0.0% C4 red!)
    y_h0, y_h1 = t_wall + 3.2, y_eave_tr - 5.2
    z_h0_bot = z_tr_bot + (y_h0 - t_wall) * 1.05 + 3.6
    z_h1_pt = z_roof_at(y_h1) - 3.6
    z_h0_top = z_h1_pt + (y_h1 - y_h0) * tan44
    truss_web = extrude_yz_profile(ensure_ccw([
        (y_h0, z_h0_bot), (y_h1, z_h1_pt), (y_h0, z_h0_top),
    ]), -3.0, 3.0)
    truss_open = truss_outer - truss_web
    # Dedicated bolted cast-iron wall anchor corbel pad (`30 deg` lower bevel -> 0% red!) + 6 crisp proud hex truss gusset bolts!
    truss_pad = extrude_yz_profile(ensure_ccw([
        (t_wall - 1.5, z_tr_bot - 6.8), (t_wall, z_tr_bot - 6.8), (t_wall + 3.0, z_tr_bot - 1.5),
        (t_wall + 3.0, z_tr_bot + 4.0), (t_wall - 1.5, z_tr_bot + 4.0),
    ]), -3.0, 3.0)
    truss_gus_bolts: List[mf.Manifold] = [truss_pad]
    for gy_t, gz_t in [(t_wall + 2.0, z_tr_bot + 2.4), (y_eave_tr - 2.2, z_roof_at(y_eave_tr - 2.2) - 0.6), (t_wall + 2.0, z_roof_at(t_wall + 2.0) - 2.0)]:
        for sx_t in (-1.0, 1.0):
            truss_gus_bolts.append(
                build_precision_fastener("hex_washer", radius=0.66, proud=0.64, axis="+X" if sx_t > 0 else "-X", anchor_mm=1.0)
                .translate([sx_t * 2.08, gy_t, gz_t])
            )
    for sx_p in (-2.2, 2.2):
        truss_gus_bolts.append(
            build_precision_fastener("hex_washer", radius=0.58, proud=0.58, axis="+Y", anchor_mm=1.0)
            .translate([sx_p, t_wall + 2.98, z_tr_bot + 1.2])
        )
    truss_unit = batch_union([truss_open] + truss_gus_bolts)
    trusses = [truss_unit.translate([xt, 0.0, 0.0]) for xt in (16.5, 69.8)]
    # Crisp Stream-2 bolted cast-iron steel reinforcement flanges & hex bolts on BOTH ±X cheeks of the 4 deep interior S6 deck corbels!
    corbel_steel_trim: List[mf.Manifold] = []
    for ix in (28.0, 76.0, 126.0, 156.0):
        # Bolted steel bracket gusset collar wrapping the deep concrete corbel (`reach_y = 25.4`, `30.5 deg` -> 0% red, clearly visible in S6!)
        c_rib = extrude_yz_profile(ensure_ccw([
            (t_wall - 0.5, z_ledge - 40.5), (t_wall + 3.6, z_ledge - 40.5),
            (t_wall + 25.4, z_ledge - 2.4), (t_wall + 25.4, z_ledge - 0.6), (t_wall - 0.5, z_ledge - 0.6),
        ]), ix - 1.65, ix + 1.65)
        corbel_steel_trim.append(c_rib)
        for sx_c in (-1.0, 1.0):
            for cy_b, cz_b in [(t_wall + 6.5, z_ledge - 30.0), (t_wall + 14.5, z_ledge - 16.5), (t_wall + 20.5, z_ledge - 6.0)]:
                corbel_steel_trim.append(
                    build_precision_fastener("hex_washer", radius=0.60, proud=0.56, axis="+X" if sx_c > 0 else "-X", anchor_mm=0.9)
                    .translate([ix + sx_c * 4.25, cy_b, cz_b])
                )
    hw.extend([roof_raw, parapet_coping, fascia_bar] + fascia_bolts + trusses + corbel_steel_trim)

    # 3. CHUNKY `>= 46 deg` X-BRACE IRON SAFETY GUARDRAILS nested cleanly BETWEEN pilasters on BOTH open upper terraces (`Z = 76.0`)!
    hw.append(
        build_xbrace_guardrail_panel(length_x=58.0, height_z=16.5, thick_y=2.8, n_bays=4, with_end_posts=True, axis="+Y")
        .translate([132.0, 4.5, 75.8])
    )
    hw.append(
        build_xbrace_guardrail_panel(length_x=30.0, height_z=16.5, thick_y=2.8, n_bays=2, with_end_posts=True, axis="+X")
        .translate([4.5, 82.0, 75.8])
    )

    # 4. TWIN LARGE 144x72 FLANGED 90-DEG LOWER EXHAUST ELBOWS (glass-smooth w/ mid-bend cast ring, cleared away from X=96 pilaster plinth!)
    for px_e in (120.5, 149.5):
        hw.append(
            build_heavy_flanged_pipe_run(kind="lower_wall_elbow", pipe_r=7.2, height_z=29.0, wall_offset_y=11.0, axis="-Y", segs=144)
            .translate([px_e, 0.0, 0.0])
        )
    hw.append(
        build_heavy_flanged_pipe_run(kind="lower_wall_elbow", pipe_r=7.2, height_z=28.0, wall_offset_y=11.0, axis="-X", segs=144)
        .translate([0.0, 82.0, 0.0])
    )

    # 5. 108-seg 10-Bolt Radial Exhaust Fans + Raised Flywheel (`Y=38, Z=59.5, R=7.0`) + Interior Manway w/ `32 deg` Valve Cradle & Tapered Conduit Unions!
    hw.append(build_circular_louver_vent(radius=8.4, proud_y=3.0, n_slats=7, axis="-Y").translate([134.0, -0.5, 56.5]))
    hw.append(build_circular_louver_vent(radius=8.2, proud_y=3.0, n_slats=7, axis="-X").translate([-0.5, 82.0, 56.0]))
    hw.append(build_industrial_flywheel_medallion(radius=7.0, proud_y=2.7, n_spokes=6, n_teeth=16, axis="-X").translate([-0.5, yc_d, 59.5]))
    hw.append(
        build_bolted_manway_hatch(
            outer_r=8.6, depth_proud=4.5, axis="+Y", n_bolts=10, with_wheel=True, support_free_mount=True,
        ).translate([104.0, t_wall - 0.5, 32.0])
    )
    # Bolted cast-iron stiffening rib & twin BOLD proud front `+Y` flange bolts seated OUTSIDE manway teardrop collar (unmistakable in S6!)
    hw.append(
        extrude_yz_profile(ensure_ccw([
            (t_wall - 1.0, 16.5), (t_wall, 16.5), (t_wall + 5.4, 23.6), (t_wall + 5.4, 25.0), (t_wall - 1.0, 25.0),
        ]), 102.5, 105.5)
    )
    for sx_mb in (-1.0, 1.0):
        hw.append(
            build_precision_fastener("hex_washer", radius=0.72, proud=0.78, axis="+Y", anchor_mm=1.2)
            .translate([104.0 + sx_mb * 3.6, t_wall + 4.2, 23.2])
        )
    # Interior steel conduit riser + 2 support-free `34 deg` tapered hex union glands + upper ledger collar flange (`0%` red!)
    hw.append(mf.Manifold.cylinder(30.5, 1.35, 1.35, 40).translate([104.0, t_wall + 1.4, 38.5]))
    for zc_p in (43.5, 55.5):
        hw.append(mf.Manifold.cylinder(2.2, 1.35, 2.25, 6).translate([104.0, t_wall + 1.4, zc_p - 2.2]))
        hw.append(mf.Manifold.cylinder(2.4, 2.25, 2.15, 6).translate([104.0, t_wall + 1.4, zc_p]))
        hw.append(extrude_yz_profile(ensure_ccw([(t_wall - 1.0, zc_p - 4.4), (t_wall, zc_p - 4.4), (t_wall + 3.4, zc_p), (t_wall + 3.4, zc_p + 2.4), (t_wall - 1.0, zc_p + 2.4)]), 100.8, 107.2))

    # 6. Ultra-Rugged Readable Curved Rebar (`radius=1.35 mm` snap-proof, 12-pt smooth curve, readable `6-7 mm` curved steel stubs!)
    def _smooth_rebar_pts(ctrl: List[tuple]) -> List[tuple]:
        pts = list(ctrl)
        for _ in range(2):
            nxt = [pts[0]]
            for idx_r in range(len(pts) - 1):
                p0, p1 = pts[idx_r], pts[idx_r + 1]
                nxt.append((0.75 * p0[0] + 0.25 * p1[0], 0.75 * p0[1] + 0.25 * p1[1], 0.75 * p0[2] + 0.25 * p1[2]))
                nxt.append((0.25 * p0[0] + 0.75 * p1[0], 0.25 * p0[1] + 0.75 * p1[1], 0.25 * p0[2] + 0.75 * p1[2]))
            nxt.append(pts[-1])
            pts = nxt
        return pts

    for rp in [
        [(172.0, 5.8, 70.5), (174.4, 4.6, 75.5), (177.2, 6.0, 80.2)],
        [(176.5, 8.2, 65.5), (179.4, 9.2, 70.5), (182.2, 8.4, 75.2)],
        [(182.0, 5.6, 56.5), (184.8, 4.5, 61.5), (187.4, 5.8, 66.2)],
        [(188.0, 8.0, 46.5), (186.8, 9.2, 51.5), (189.2, 10.2, 56.0)],
        [(193.0, 6.0, 36.5), (195.6, 5.0, 41.5), (197.8, 6.0, 45.8)],
    ]:
        hw.append(build_ribbed_bent_rebar(_smooth_rebar_pts(rp), radius=1.35, rib_pitch=2.25, rib_proud=0.09, segs=48))

    boss_specs = [(76.0, t_wall + 6.4, 0.0), (126.0, t_wall + 6.4, 0.0), (t_wall + 6.4, 96.0, 90.0)]
    bosses = [
        build_drop_lock_v2_boss(base_len_mm=10.0, base_wid_mm=4.0, top_len_mm=7.4, top_wid_mm=2.0, height_mm=3.8)
        .rotate([0.0, 0.0, rz]).translate([bx, by, z_ledge])
        for bx, by, rz in boss_specs
    ]
    raw_w = batch_union([concrete_vdb] + hw + bosses)
    bb_w = raw_w.bounding_box()
    raw_w = raw_w ^ box_xyz(bb_w[0] - 2.0, bb_w[3] + 2.0, bb_w[1] - 2.0, bb_w[4] + 2.0, 0.0, bb_w[5] + 2.0)
    walls_final = keep_main_island(clamp_z0_flat(raw_w))

    # PART 2: Flat-Printed Removable `3.00"` TWO-TIER Factory Steel Grating Gantry Deck (`balcony_mm >= 64 mm` open-sky!)
    d_in = t_wall + 2.8
    deck_front = [(164.0, 72.0), (140.0, 96.0), (92.0, 96.0), (76.0, 108.0)]
    deck_outer_xy = [(d_in, d_in), (164.0, d_in)] + deck_front + [(d_in, 108.0)]
    deck_bed = build_industrial_grating_deck(
        deck_outer_xy,
        broken_front_pts_xy=deck_front,
        boss_specs=boss_specs,
        deck_t=deck_t,
        grate_cell_mm=5.0,
        bar_width_mm=1.28,
        slot_depth_mm=1.22,
        border_frame_mm=4.6,
        with_steel_joists=True,
        n_joists=3,
        open_i_beam_ends=True,
        girder_fascia=True,
        checker_patches=[(92.0, 74.0, 18.0, 7.6, 0.0), (138.0, 54.0, 17.5, 7.4, 0.0)],
        rubble_corner_xy=(148.0, 26.0),
        cove_x_range=None,
        cove_y=96.0,
        mark_center_xy=(82.0, 54.0),
        mark_width_mm=36.0,
        seed=9491 + cycle_num,
    )

    deck_z = z_ledge + 0.54
    deck_seated = deck_bed.translate([0.0, 0.0, deck_z])
    d_clip = box_xyz(d_in - 1.5, 168.0, d_in - 1.5, 114.0, z_ledge - 2.0, 114.0)
    ext_lift = verify_vertical_extraction_sweep(deck_seated, walls_final ^ d_clip, max_dz_mm=15.0, direction="+z")
    assert ext_lift["extraction_pass"], f"IB12 deck lift clash: {ext_lift}"
    # Also verify free +Y horizontal slide-out at `dz = +6.0 mm` (clears 3.8 mm Drop-Lock bosses & stays 21 mm below roof!)
    slide_clashes = [
        float((deck_seated.translate([0.0, float(dy), 6.0]) ^ walls_final).volume())
        for dy in (0.0, 2.0, 5.0, 10.0, 18.0, 30.0, 48.0, 72.0, 100.0)
    ]
    max_slide_mm3 = max(slide_clashes)
    assert max_slide_mm3 <= 0.001, f"IB12 deck +Y slide-out clash: {slide_clashes}"

    return {
        "walls": walls_final,
        "deck_bed": deck_bed,
        "deck_z": deck_z,
        "clashes": {
            "lift_mm3": float(ext_lift["max_clash_mm3"]),
            "slide_mm3": max_slide_mm3,
        },
    }


def run_ib12_cycle(
    cycle_tag: str = "c1",
    *,
    cycle_num: int = 1,
    prev_blind_jpg: Optional[Path] = None,
    swap_ab: bool = False,
) -> Dict[str, Any]:
    built = _build_ib12_kit(cycle_num=cycle_num)
    return run_macro_cycle_export_and_render(
        kit_id="IB12",
        folder_name="IB12_Gantry_Hall_Ribbed_Roof",
        cycle_tag=cycle_tag,
        parts_bed={"Hall_Walls_Roof": built["walls"], "Grating_Deck_3in": built["deck_bed"]},
        assembled_parts=[built["walls"], built["deck_bed"].translate([0.0, 0.0, built["deck_z"]])],
        part_specs={
            "Hall_Walls_Roof": TerrainAuditSpec(archetype="dense_ruin", bed="standard", max_overhang_gt52_pct=3.5),
            "Grating_Deck_3in": TerrainAuditSpec(archetype="deck_plate", bed="a1_mini", max_overhang_gt52_pct=3.5),
        },
        assembled_spec=TerrainAuditSpec(
            archetype="dense_ruin", bed="standard", allow_multi_body=True, support_free_required=False,
            expected_balcony_z_mm=76.2, min_balcony_base_mm=56.0,
        ),
        macro_shots=IB12_MACRO_SHOTS,
        context_shots=IB12_CONTEXT_SHOTS,
        clashes=built["clashes"],
        prev_blind_jpg=prev_blind_jpg,
        swap_ab=swap_ab,
    )


if __name__ == "__main__":
    tag = sys.argv[1] if len(sys.argv) > 1 else "c1"
    cnum = int(sys.argv[2]) if len(sys.argv) > 2 else int(tag.lstrip("c"))
    prev = Path(sys.argv[3]) if len(sys.argv) > 3 and sys.argv[3] else None
    swap = (len(sys.argv) > 4 and sys.argv[4].lower() == "swap")
    run_ib12_cycle(tag, cycle_num=cnum, prev_blind_jpg=prev, swap_ab=swap)
