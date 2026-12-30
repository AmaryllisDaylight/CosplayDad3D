#!/usr/bin/env python3
"""
IB09 Boiler Stack & Pipeline Corner Ruin — MacroForge Iterative CAD (`build_ib09_boiler_stack.py`)
==================================================================================================
Hybrid champion of Concepts `IB09A` + `IB09B` (9.0 Flash / 9.0 Pro):
  - L-shaped ruined Victorian-brutalist cast-iron & board-formed ferrocrete factory corner
    (`~190 x 130 x 150 mm`) w/ fluted pilasters, riveted dentil frieze belt & stepped ruin crest
  - Towering 64-seg riveted vertical boiler silo (`OD=46 mm`, `H=146 mm`) nestled inside the L-corner
    w/ louvered domed pressure cap, bolted hoop bands, diagonal-stripe hazard firebox hatch facing
    the courtyard, twin vertical steam risers & pressure gauge
  - Massive exterior vertical flanged exhaust stack (`OD=18 mm`) w/ 3 bolted collars & 90-deg upper
    curved elbow plunging into the front factory wall (`IB09A` signature!)
  - Heavy ground-level flanged horizontal pipeline (`OD=18 mm`) bursting out of the short wall onto
    cleaved concrete rubble w/ integral `<= 38 deg` saddle cradles (`IB09B` signature!)
  - Removable flat-printed `3.00"` (`76.20 mm`) industrial steel-grating balcony floor wrapping cleanly
    around the boiler silo (`0.000 mm^3` vertical extraction clash!), with riveted frame, checkerplate
    repair patches, torn front cliff w/ 3 blast-sheared steel I-beams & `38 mm GrimDad` underside mark!
"""

from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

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
    add_steel_battle_scars,
    build_bolted_manway_hatch,
    build_cleaved_rubble_mound,
    build_precision_fastener,
    build_ribbed_bent_rebar,
    build_weld_bead_ribbon,
)
from cosplaydad.cad.parts.foundry_factory_craft import (
    build_circular_louver_vent,
    build_factory_dentil_frieze,
    build_factory_fluted_pilaster,
    build_heavy_flanged_pipe_run,
    build_industrial_grating_deck,
    build_riveted_boiler_silo,
    build_telemetry_switchbox,
)
from cosplaydad.cad.parts.terrain_forge import (
    box_xyz,
    clamp_z0_flat,
    ensure_ccw,
    extrude_yz_profile,
    keep_main_island,
)
from cosplaydad.cad.terrain_audit import TerrainAuditSpec, verify_vertical_extraction_sweep


# Pixel-locked 6-section macro cameras (`50-68 mm` FOV) + 4 context/heatmap views for IB09!
IB09_MACRO_SHOTS: List[Dict[str, Any]] = [
    {
        "label": "S1. EXTERIOR VERTICAL FLANGED PIPE, 90deg ELBOW & FRIEZE",
        "target": [86.0, -8.0, 72.0],
        "az": -26.0, "el": 16.0, "dist": 174.0, "lens": 84.0, "rear_light": False,
    },
    {
        "label": "S2. BOILER SILO LOUVERED DOME CAP, HOOPS & STEAM RISERS",
        "target": [41.0, 41.0, 128.0],
        "az": -44.0, "el": 22.0, "dist": 184.0, "lens": 84.0, "rear_light": False,
    },
    {
        "label": "S3. GROUND FLANGED PIPELINE, BLIND FLANGE, SLEEVE & RUBBLE",
        "target": [-22.0, 78.0, 22.0],
        "az": -62.0, "el": 24.0, "dist": 168.0, "lens": 86.0, "rear_light": False,
    },
    {
        "label": "S4. COURTYARD: BOILER HAZARD FIREBOX, GAUGE & MANWAY",
        "target": [74.0, 34.0, 34.0],
        "az": 144.0, "el": 18.0, "dist": 176.0, "lens": 84.0, "rear_light": True,
    },
    {
        "label": "S5. 3in TWO-TIER STEEL GRATING, BOILER CURB & I-BEAMS",
        "target": [104.0, 58.0, 74.0],
        "az": 138.0, "el": 34.0, "dist": 170.0, "lens": 86.0, "rear_light": True,
    },
    {
        "label": "S6. RUINED PARAPET CREST, RADIAL FAN VENT & BOLD REBAR",
        "target": [134.0, -2.0, 72.0],
        "az": -24.0, "el": 18.0, "dist": 170.0, "lens": 86.0, "rear_light": False,
    },
]

IB09_CONTEXT_SHOTS: List[Dict[str, Any]] = [
    {"label": "C1. FULL HERO 3/4 EXTERIOR BOILER STACK & PIPELINE RUIN", "target": [86.0, 46.0, 68.0], "az": -44.0, "el": 24.0, "dist": 395.0, "lens": 50.0, "rear_light": False},
    {"label": "C2. FULL HERO 3/4 COURTYARD, BOILER FIREBOX & GRATING DECK", "target": [86.0, 46.0, 66.0], "az": 136.0, "el": 28.0, "dist": 395.0, "lens": 50.0, "rear_light": True},
    {"label": "C3. EXTERIOR OVERHANG HEATMAP (RED = >50 DEG)", "target": [86.0, 46.0, 66.0], "az": -36.0, "el": 10.0, "dist": 385.0, "lens": 50.0, "rear_light": False, "heatmap": True},
    {"label": "C4. COURTYARD OVERHANG HEATMAP (RED = >50 DEG)", "target": [86.0, 46.0, 66.0], "az": 140.0, "el": 10.0, "dist": 385.0, "lens": 50.0, "rear_light": True, "heatmap": True},
]


def _build_ib09_kit(cycle_num: int = 1) -> Dict[str, Any]:
    L_long = 186.0
    L_short = 116.0
    t_wall = 14.0
    H_deck = 76.20
    deck_t = 7.40
    z_ledge = H_deck - deck_t - 0.54  # 68.26 mm -> seated deck top = exact 76.20 mm (3.00 in) w/ bulletproof VDB clearance!
    z_frieze = 70.0

    # Stepped brutalist ruined factory skylines framing the towering vertical corner boiler silo!
    sky_long = [
        (0.0, 122.0), (22.0, 122.0), (42.0, 114.0), (62.0, 118.0),
        (98.0, 112.0), (118.0, 96.0), (144.0, 92.0), (160.0, 64.0), (174.0, 48.0), (L_long, 30.0),
    ]
    sky_short = [
        (0.0, 122.0), (24.0, 118.0), (54.0, 108.0), (74.0, 86.0), (96.0, 56.0), (L_short, 32.0),
    ]

    wing_long, segs_long = build_ruined_factory_wall_wing(
        0.0, L_long, t_wall=t_wall, skyline_xz=sky_long, z_frieze=z_frieze,
        bay_centers=(30.0, 86.0, 142.0), bay_width=36.0, seed=9101 + cycle_num,
    )
    wing_short_loc, _ = build_ruined_factory_wall_wing(
        0.0, L_short, t_wall=t_wall, skyline_xz=sky_short, z_frieze=z_frieze,
        bay_centers=(30.0, 78.0), bay_width=32.0, seed=9121 + cycle_num,
    )
    wing_short = wing_short_loc.mirror([1, 0, 0]).rotate([0.0, 0.0, -90.0])

    # Interior vaulted ferrocrete deck corbel ledge + pilasters (`58..154`, clean smooth straight beam edge in S4!)
    corbel_long = extrude_yz_profile([
        (t_wall - 2.0, z_ledge - 18.0), (t_wall, z_ledge - 18.0),
        (t_wall + 11.2, z_ledge - 1.5), (t_wall + 11.2, z_ledge), (t_wall - 2.0, z_ledge),
    ], 58.0, 154.0)
    corbel_short = extrude_yz_profile([
        (t_wall - 2.0, z_ledge - 18.0), (t_wall, z_ledge - 18.0),
        (t_wall + 11.2, z_ledge - 1.5), (t_wall + 11.2, z_ledge), (t_wall - 2.0, z_ledge),
    ], 58.0, 102.0).mirror([1, 0, 0]).rotate([0.0, 0.0, -90.0])

    corbels: List[mf.Manifold] = [corbel_long, corbel_short]
    for ix in (76.0, 118.0, 148.0):
        corbels.append(build_interior_deck_corbel(ix, t_wall, z_ledge, width_x=6.8, reach_y=14.2))
    for iy in (78.0, 96.0):
        corbels.append(build_interior_deck_corbel(iy, t_wall, z_ledge, width_x=6.8, reach_y=14.2).mirror([1, 0, 0]).rotate([0.0, 0.0, -90.0]))

    # Cleaved concrete talus rubble anchoring broken ends & ground pipeline apron!
    rubble = [
        build_cleaved_rubble_mound(178.0, -9.0, span_x=26.0, span_y=14.0, max_h=11.0, n_large=4, n_med=7, n_small=9, y_min_clip=-17.0, seed=9141),
        build_cleaved_rubble_mound(-24.0, 76.0, span_x=26.0, span_y=28.0, max_h=8.2, n_large=4, n_med=7, n_small=9, y_min_clip=None, seed=9143),
        build_cleaved_rubble_mound(-9.0, 108.0, span_x=14.0, span_y=22.0, max_h=9.5, n_large=3, n_med=6, n_small=8, y_min_clip=None, seed=9147),
    ]

    # STREAM 1 OPENVDB: World-space `0.24 mm` `fortified_ferrocrete` on concrete ruined walls & rubble!
    concrete_raw = batch_union([wing_long, wing_short] + corbels + rubble)
    concrete_vdb = sculpt_factory_ferrocrete_hull(
        concrete_raw,
        crumble_segments_xz=segs_long,
        crumble_boxes=[
            (156.0, L_long + 6.0, -14.0, t_wall + 4.0, 16.0, 72.0),
            (-14.0, t_wall + 4.0, 86.0, L_short + 6.0, 18.0, 70.0),
        ],
        protect_boxes=[
            (56.0, 156.0, t_wall + 0.5, t_wall + 16.5, z_ledge - 1.2, z_ledge + 2.0),
            (t_wall + 0.5, t_wall + 16.5, 56.0, 104.0, z_ledge - 1.2, z_ledge + 2.0),
            (-40.0, L_long + 6.0, -24.0, L_short + 6.0, 0.0, 1.8),
        ],
        tie_hole_xs=(18.0, 42.0, 74.0, 102.0, 130.0, 154.0),
        tie_hole_zs=(24.0, 46.0, 88.0),
        voxel_size=0.24,
        target_tris=210_000,
        intensity=0.54,
        seed=9109 + cycle_num,
    )

    # STREAM 2 PURE MANIFOLD3D INDUSTRIAL METALWORK (Crisp Scarred Rolled Steel Law — ZERO VDB mush!)
    hw: List[mf.Manifold] = []

    # 1. Fluted cast-iron pilasters & riveted dentil frieze belts (split cleanly around X=86 vertical pipe -> ZERO dentil overlap!)
    for px, ph in [(6.0, 120.0), (58.0, 114.0), (114.0, 96.0), (164.0, 58.0)]:
        hw.append(build_factory_fluted_pilaster(height_z=ph, width_x=13.5, proud_y=5.6, z_frieze=z_frieze, axis="-Y").translate([px, 0.0, 0.0]))
    for py, ph in [(56.0, 106.0), (104.0, 46.0)]:
        hw.append(build_factory_fluted_pilaster(height_z=ph, width_x=13.5, proud_y=5.6, z_frieze=z_frieze, axis="-X").translate([0.0, py, 0.0]))
    hw.append(build_factory_fluted_pilaster(height_z=122.0, width_x=14.0, proud_y=6.2, z_frieze=z_frieze, axis="-Y").rotate([0.0, 0.0, -45.0]).translate([2.0, 2.0, 0.0]))
    for f_xc, f_len in [(32.0, 36.0), (66.5, 5.5), (105.5, 5.5), (138.0, 32.0)]:
        hw.append(build_factory_dentil_frieze(f_len, height_z=5.4, proud_y=2.6, axis="-Y").translate([f_xc, 0.0, z_frieze]))
    for f_yc, f_len in [(30.0, 34.0), (80.0, 32.0)]:
        hw.append(build_factory_dentil_frieze(f_len, height_z=5.4, proud_y=2.6, axis="-X").translate([0.0, f_yc, z_frieze]))

    # 2. Towering 128-seg Riveted Vertical Boiler Silo nestled inside the L-corner (`(41, 41)`, `R=22.5`, `H=146 mm`!)
    #    Firebox at `52 deg`, Twin Steam Risers + Eye-Level 96-seg Pressure Gauge at `-10 deg` (`62 deg` separation -> front & center in S4!)
    silo_xy = (41.0, 41.0)
    silo_r = 22.5
    silo = build_riveted_boiler_silo(
        radius=silo_r, height=146.0, segs=128,
        with_hazard_firebox=True, firebox_angle_deg=52.0,
        with_riser_pipes=True, riser_angle_deg=-10.0,
        with_louver_cap=True, cap_style="domed_louver",
        n_bands=3, battle_scars=True, seed=9155 + cycle_num,
    ).translate([silo_xy[0], silo_xy[1], 0.0])
    hw.append(silo)
    hw.append(box_xyz(t_wall - 2.0, silo_xy[0], silo_xy[1] - 8.0, silo_xy[1] + 8.0, 0.0, 96.0))
    hw.append(box_xyz(silo_xy[0] - 8.0, silo_xy[0] + 8.0, t_wall - 2.0, silo_xy[1], 0.0, 96.0))

    # 3. Massive 108-seg Exterior Flanged Vertical Exhaust Pipe Stack w/ Sweeping 90-deg Upper Elbow, Escutcheon & Saddle Clamps!
    hw.append(
        build_heavy_flanged_pipe_run(
            kind="vertical_wall_elbow", pipe_r=8.6, height_z=92.0, wall_offset_y=12.5, n_collars=3, axis="-Y",
        ).translate([86.0, 0.0, 0.0])
    )

    # 4. Heavy 108-seg Ground-Level Flanged Horizontal Pipeline (`n_collars=2` -> clean visible pipe barrel runs between flanges!)
    hw.append(
        build_heavy_flanged_pipe_run(
            kind="ground_pipeline", pipe_r=8.6, length_y=46.0, n_collars=2, axis="-X",
        ).translate([0.0, 78.0, 0.0])
    )

    # 5. Exterior 108-seg 10-Bolt Radial Exhaust Fan Vent (`X=137, Z=52`, clear of plinth & pilasters!) + Switchbox + Steel Patch
    hw.append(build_circular_louver_vent(radius=10.2, proud_y=3.4, n_slats=7, axis="-Y").translate([137.0, -0.5, 52.0]))
    hw.append(build_telemetry_switchbox(width_x=13.0, height_z=16.5, proud_y=3.2, axis="-Y").translate([30.0, -0.5, 40.0]))
    p_yz = ensure_ccw([(1.5, 13.0), (-0.5, 13.0), (-3.8, 17.6), (-3.8, 31.0), (-0.5, 31.8), (1.5, 31.8)])
    patch = extrude_yz_profile(p_yz, 128.0, 152.0)
    scab_yz = ensure_ccw([(-3.2, 18.8), (-4.7, 21.0), (-4.7, 28.4), (-3.2, 29.0)])
    scab = extrude_yz_profile(scab_yz, 134.0, 146.5)
    patch_comb = add_steel_battle_scars(
        batch_union([patch, scab]),
        ricochets=[(131.5, -3.8, 27.0, 1.65), (142.0, -4.7, 24.5, 1.45)],
        gouges=[(139.0, -4.7, 25.4, 5.8, 16.0)],
        tilt_x_deg=0.0,
    )
    hw.append(patch_comb)
    hw.append(build_weld_bead_ribbon(
        [(133.9, -4.05, 21.2), (133.9, -4.05, 28.3), (146.6, -4.05, 28.3), (146.6, -4.05, 21.2)],
        bead_r=0.42, pitch_mm=0.88, seed=9181,
    ))
    for bx_p in (130.5, 140.0, 149.5):
        for bz_p in (19.6, 29.0):
            hw.append(build_precision_fastener("hex_washer", radius=0.68, proud=0.68, axis="-Y").translate([bx_p, -3.75, bz_p]))

    # 6. Interior Courtyard Bolted Circular Manway Hatch (`X=92, Z=33`) + Courtyard Floor Rubble/Expansion Apron (`S4`)!
    hw.append(
        build_bolted_manway_hatch(
            outer_r=8.6, depth_proud=4.5, axis="+Y", n_bolts=10, with_wheel=True, support_free_mount=True,
        ).translate([92.0, t_wall - 0.5, 33.0])
    )

    # 7. BOLD Multi-Rod FDM-Rugged (`2.30 mm` dia, `<= 30 deg` -> 0% red!) Corrugated Bent Skyline Rebar Cluster (`S6` hero!)
    sky_rebar = [
        [(120.0, 5.5, 92.0), (122.4, 4.4, 103.5), (125.6, 5.6, 113.0)],
        [(126.0, 7.8, 91.0), (128.4, 9.0, 101.5), (131.6, 10.6, 109.5)],
        [(133.0, 5.8, 90.0), (135.4, 4.6, 100.5), (138.8, 6.0, 108.5)],
        [(140.0, 8.2, 88.0), (142.4, 9.4, 98.0), (145.6, 10.8, 105.0)],
        [(148.0, 6.2, 74.0), (150.4, 5.0, 85.0), (153.8, 6.4, 93.0)],
        [(154.0, 7.8, 66.0), (156.2, 9.0, 76.0), (159.4, 10.4, 83.0)],
        [(74.0, 6.5, 110.0), (76.2, 5.6, 119.5), (79.0, 6.8, 126.5)],
    ]
    for rp in sky_rebar:
        hw.append(build_ribbed_bent_rebar(rp, radius=1.15, rib_pitch=1.75, rib_proud=0.28, segs=24))

    # 8. Drop-Lock v2 Deck Bosses (`3.8 mm` tall)
    boss_specs = [(84.0, t_wall + 7.2, 0.0), (132.0, t_wall + 7.2, 0.0), (t_wall + 7.2, 84.0, 90.0)]
    bosses = [
        build_drop_lock_v2_boss(base_len_mm=10.0, base_wid_mm=4.0, top_len_mm=7.4, top_wid_mm=2.0, height_mm=3.8)
        .rotate([0.0, 0.0, rz]).translate([bx, by, z_ledge])
        for bx, by, rz in boss_specs
    ]
    raw_w = batch_union([concrete_vdb] + hw + bosses)
    bb_w = raw_w.bounding_box()
    raw_w = raw_w ^ box_xyz(bb_w[0] - 2.0, bb_w[3] + 2.0, bb_w[1] - 2.0, bb_w[4] + 2.0, 0.0, bb_w[5] + 2.0)
    walls_final = keep_main_island(clamp_z0_flat(raw_w))

    # PART 2: Flat-Printed Removable `3.00"` TWO-TIER Factory Steel Grating Balcony Deck w/ Bolted Circular Boiler Curb!
    d_in = t_wall + 2.8
    deck_front = [(152.0, 66.0), (132.0, 86.0), (96.0, 86.0), (76.0, 102.0)]
    deck_outer_xy = [(d_in, d_in), (152.0, d_in)] + deck_front + [(d_in, 102.0)]
    deck_bed = build_industrial_grating_deck(
        deck_outer_xy,
        broken_front_pts_xy=deck_front,
        boss_specs=boss_specs,
        deck_t=deck_t,
        grate_cell_mm=5.0,
        bar_width_mm=1.42,
        slot_depth_mm=1.20,
        border_frame_mm=4.6,
        with_steel_joists=True,
        n_joists=3,
        checker_patches=[(98.0, 74.0, 18.0, 7.6, 0.0), (134.0, 44.0, 17.0, 7.4, 0.0)],
        curb_cutouts=[(silo_xy[0], silo_xy[1], silo_r + 7.8)],
        rubble_corner_xy=(138.0, 28.0),
        cove_x_range=(102.0, 122.0),
        cove_y=86.0,
        mark_center_xy=(104.0, 48.0),
        mark_width_mm=36.0,
        seed=9191 + cycle_num,
    )

    deck_z = z_ledge + 0.54
    deck_seated = deck_bed.translate([0.0, 0.0, deck_z])
    d_clip = box_xyz(d_in - 1.5, 156.0, d_in - 1.5, 106.0, z_ledge - 2.0, 160.0)
    ext = verify_vertical_extraction_sweep(deck_seated, walls_final ^ d_clip, max_dz_mm=160.0, direction="+z")
    assert ext["extraction_pass"], f"IB09 deck extraction clash: {ext}"

    return {
        "walls": walls_final,
        "deck_bed": deck_bed,
        "deck_z": deck_z,
        "clashes": {"deck_mm3": float(ext["max_clash_mm3"])},
    }


def run_ib09_cycle(
    cycle_tag: str = "c1",
    *,
    cycle_num: int = 1,
    prev_blind_jpg: Optional[Path] = None,
    swap_ab: bool = False,
) -> Dict[str, Any]:
    built = _build_ib09_kit(cycle_num=cycle_num)
    return run_macro_cycle_export_and_render(
        kit_id="IB09",
        folder_name="IB09_Boiler_Stack_Corner_Ruin",
        cycle_tag=cycle_tag,
        parts_bed={"Walls_L": built["walls"], "Grating_Deck_3in": built["deck_bed"]},
        assembled_parts=[built["walls"], built["deck_bed"].translate([0.0, 0.0, built["deck_z"]])],
        part_specs={
            "Walls_L": TerrainAuditSpec(archetype="dense_ruin", bed="standard", max_overhang_gt52_pct=3.5),
            "Grating_Deck_3in": TerrainAuditSpec(archetype="deck_plate", bed="a1_mini", max_overhang_gt52_pct=3.5),
        },
        assembled_spec=TerrainAuditSpec(
            archetype="dense_ruin", bed="standard", allow_multi_body=True, support_free_required=False,
            expected_balcony_z_mm=76.2, min_balcony_base_mm=48.0,
        ),
        macro_shots=IB09_MACRO_SHOTS,
        context_shots=IB09_CONTEXT_SHOTS,
        clashes=built["clashes"],
        prev_blind_jpg=prev_blind_jpg,
        swap_ab=swap_ab,
    )


if __name__ == "__main__":
    tag = sys.argv[1] if len(sys.argv) > 1 else "c1"
    cnum = int(sys.argv[2]) if len(sys.argv) > 2 else int(tag.lstrip("c"))
    prev = Path(sys.argv[3]) if len(sys.argv) > 3 and sys.argv[3] else None
    swap = (len(sys.argv) > 4 and sys.argv[4].lower() == "swap")
    run_ib09_cycle(tag, cycle_num=cnum, prev_blind_jpg=prev, swap_ab=swap)
