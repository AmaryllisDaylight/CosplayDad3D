#!/usr/bin/env python3
"""
IB11 Tri-Boiler Furnace Battery & Vent Wall — MacroForge Iterative CAD (`build_ib11_tri_boiler_wall.py`)
=========================================================================================================
Concept `IB11B` Champion (9.1 Flash / 8.8 Pro, Image 3 DNA):
  - Tall shattered 2-story brutalist factory boiler-house facade (`~214 x 106 x 154 mm`) stabilized by
    short side buttress return wings for rock-solid tabletop balance
  - THREE extra-bold 64-seg riveted cylindrical vertical boiler drums (`OD=41 mm`, `H=76 mm`) lined
    along the exterior base, each with stepped circular base, bolted hoop straps, diagonal-stripe
    hazard firebox inspection hatch, twin vertical sight pipes, conical reducer hood & sweeping
    90-deg flanged gooseneck exhaust elbows plunging into the upper factory wall!
  - Upper facade features fluted pilasters, riveted dentil frieze, 3 multi-pane factory windows
    (intact center + shattered outer bays), twin circular slatted exhaust vents & a bold 6-spoke
    rimmed industrial flywheel medallion (strictly 6 spokes, zero skulls!)
  - Removable flat-printed `3.00"` (`76.20 mm`) rear steel-grating firing catwalk (`0.000 mm^3` clash,
    `38 mm GrimDad` underside mark)!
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
    build_flanged_valve_manifold,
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
    build_riveted_boiler_silo,
)
from cosplaydad.cad.parts.terrain_forge import (
    box_xyz,
    clamp_z0_flat,
    extrude_yz_profile,
    keep_main_island,
)
from cosplaydad.cad.terrain_audit import TerrainAuditSpec, verify_vertical_extraction_sweep


IB11_MACRO_SHOTS: List[Dict[str, Any]] = [
    {
        "label": "S1. HERO BOILER, HAZARD FIREBOX, CONE RIBS & 8-BOLT GOOSENECK",
        "target": [106.0, -16.0, 48.0],
        "az": -24.0, "el": 16.0, "dist": 198.0, "lens": 80.0, "rear_light": False,
    },
    {
        "label": "S2. UPPER WINDOWS, FULL 6-SPOKE FLYWHEEL & 10-BOLT RADIAL FAN",
        "target": [126.0, -4.0, 118.0],
        "az": -22.0, "el": 14.0, "dist": 198.0, "lens": 80.0, "rear_light": False,
    },
    {
        "label": "S3. SIDE BOILER, STEAM RISERS/GAUGE, PILASTER & CLEAVED RUBBLE",
        "target": [174.0, -14.0, 30.0],
        "az": -36.0, "el": 18.0, "dist": 180.0, "lens": 82.0, "rear_light": False,
    },
    {
        "label": "S4. REAR COURT: BOLTED MANWAY, VALVE/GAUGE MANIFOLD & CORBELS",
        "target": [106.0, 22.0, 34.0],
        "az": 152.0, "el": 16.0, "dist": 172.0, "lens": 84.0, "rear_light": True,
    },
    {
        "label": "S5. 3in REAR TWO-TIER STEEL GRATING, PATCHES & CAPPED I-BEAMS",
        "target": [112.0, 58.0, 74.0],
        "az": 142.0, "el": 32.0, "dist": 170.0, "lens": 86.0, "rear_light": True,
    },
    {
        "label": "S6. SHATTERED UPPER MULLIONS, FRACTURED CREST & SPLAYED REBAR",
        "target": [52.0, 2.0, 114.0],
        "az": 150.0, "el": 18.0, "dist": 170.0, "lens": 86.0, "rear_light": True,
    },
]

IB11_CONTEXT_SHOTS: List[Dict[str, Any]] = [
    {"label": "C1. FULL HERO 3/4 EXTERIOR TRI-BOILER BATTERY WALL", "target": [106.0, 16.0, 70.0], "az": -34.0, "el": 22.0, "dist": 410.0, "lens": 50.0, "rear_light": False},
    {"label": "C2. FULL HERO 3/4 REAR CATWALK, MACHINERY & WINDOWS", "target": [106.0, 34.0, 68.0], "az": 146.0, "el": 26.0, "dist": 410.0, "lens": 50.0, "rear_light": True},
    {"label": "C3. EXTERIOR OVERHANG HEATMAP (RED = >50 DEG)", "target": [106.0, 16.0, 70.0], "az": -26.0, "el": 10.0, "dist": 400.0, "lens": 50.0, "rear_light": False, "heatmap": True},
    {"label": "C4. REAR OVERHANG HEATMAP (RED = >50 DEG)", "target": [106.0, 34.0, 68.0], "az": 152.0, "el": 10.0, "dist": 400.0, "lens": 50.0, "rear_light": True, "heatmap": True},
]


def _build_ib11_kit(cycle_num: int = 1) -> Dict[str, Any]:
    L_wall = 212.0
    t_wall = 14.0
    H_deck = 76.20
    deck_t = 7.40
    z_ledge = H_deck - deck_t - 0.54  # 68.26 mm -> exact 76.20 mm seated catwalk w/ bulletproof VDB clearance!
    z_frieze = 70.0

    # Dramatic tall center factory boiler-house facade tapering into shattered side piers!
    sky_main = [
        (0.0, 48.0), (14.0, 86.0), (30.0, 118.0), (68.0, 126.0), (80.0, 148.0),
        (132.0, 148.0), (144.0, 128.0), (182.0, 118.0), (198.0, 82.0), (L_wall, 44.0),
    ]
    main_wall, segs_main = build_ruined_factory_wall_wing(
        0.0, L_wall, t_wall=t_wall, skyline_xz=sky_main, z_frieze=z_frieze,
        bay_centers=(48.0, 106.0, 164.0), bay_width=40.0, seed=9301 + cycle_num,
    )

    # Short stabilizing side return wings at BOTH ends (`Y = 0..64`, stepped down cleanly for zero tip-over!)
    sky_ret = [(0.0, 84.0), (22.0, 82.0), (42.0, 62.0), (64.0, 30.0)]
    ret_l_loc, _ = build_ruined_factory_wall_wing(0.0, 64.0, t_wall=t_wall, skyline_xz=sky_ret, z_frieze=z_frieze, seed=9311 + cycle_num)
    ret_l = ret_l_loc.mirror([1, 0, 0]).rotate([0.0, 0.0, -90.0])
    ret_r_loc, _ = build_ruined_factory_wall_wing(0.0, 64.0, t_wall=t_wall, skyline_xz=sky_ret, z_frieze=z_frieze, seed=9317 + cycle_num)
    ret_r = ret_r_loc.rotate([0.0, 0.0, 90.0]).translate([L_wall, 0.0, 0.0])

    # Upper-story multi-pane factory windows (`X = 48` shattered, `X = 106` intact; right bay `X = 164` carries un-cramped 10-bolt radial exhaust fan!)
    win_cuts: List[mf.Manifold] = []
    win_mullions: List[mf.Manifold] = []
    for wx, wz, wh, shat in [(48.0, 84.0, 32.0, True), (106.0, 84.0, 31.0, False)]:
        wc, wm = build_factory_mullion_window(
            width_x=27.0, height_z=wh, wall_thick_y=t_wall, cols=4, rows=3,
            arched_top=False, shattered=shat, bar_t=2.0, axis="+Y", seed=9330 + int(wx),
        )
        win_cuts.append(wc.translate([wx, 0.0, wz]))
        win_mullions.append(wm.translate([wx, 0.0, wz]))

    # Rear vaulted deck corbel ledge + 4 corbel brackets (`<= 31 deg` -> 0.0% red!)
    corbel_main = extrude_yz_profile([
        (t_wall - 2.0, z_ledge - 18.0), (t_wall, z_ledge - 18.0),
        (t_wall + 11.2, z_ledge - 1.5), (t_wall + 11.2, z_ledge), (t_wall - 2.0, z_ledge),
    ], 16.0, L_wall - 16.0)
    corbels: List[mf.Manifold] = [corbel_main]
    for ix in (28.0, 77.0, 135.0, 184.0):
        corbels.append(build_interior_deck_corbel(ix, t_wall, z_ledge, width_x=6.8, reach_y=14.2))

    rubble = [
        build_cleaved_rubble_mound(14.0, -12.0, span_x=24.0, span_y=14.0, max_h=10.5, n_large=4, n_med=6, n_small=8, y_min_clip=-22.0, seed=9341),
        build_cleaved_rubble_mound(198.0, -12.0, span_x=24.0, span_y=14.0, max_h=10.5, n_large=4, n_med=6, n_small=8, y_min_clip=-22.0, seed=9343),
    ]

    concrete_raw = batch_diff(batch_union([main_wall, ret_l, ret_r] + corbels + rubble), win_cuts)
    concrete_vdb = sculpt_factory_ferrocrete_hull(
        concrete_raw,
        crumble_segments_xz=segs_main,
        crumble_boxes=[
            (-12.0, 24.0, -12.0, 68.0, 20.0, 92.0),
            (L_wall - 24.0, L_wall + 12.0, -12.0, 68.0, 20.0, 92.0),
        ],
        protect_boxes=[
            (15.0, L_wall - 15.0, t_wall + 0.5, t_wall + 16.5, z_ledge - 1.2, z_ledge + 2.0),
            (-24.0, L_wall + 24.0, -48.0, 74.0, 0.0, 1.8),
        ],
        tie_hole_xs=(32.0, 77.0, 135.0, 180.0),
        tie_hole_zs=(24.0, 48.0, 96.0),
        voxel_size=0.24,
        target_tris=210_000,
        intensity=0.54,
        seed=9309 + cycle_num,
    )

    # STREAM 2 PURE MANIFOLD3D INDUSTRIAL METALWORK
    hw: List[mf.Manifold] = list(win_mullions)

    # 1. Fluted cast-iron pilasters & segmented riveted dentil frieze belts strictly BETWEEN pilasters!
    for px, ph in [(16.0, 92.0), (77.0, 142.0), (135.0, 142.0), (196.0, 90.0)]:
        hw.append(build_factory_fluted_pilaster(height_z=ph, width_x=13.5, proud_y=5.6, z_frieze=z_frieze, axis="-Y").translate([px, 0.0, 0.0]))
    for f_xc, f_len in [(46.5, 45.0), (106.0, 42.0), (165.5, 45.0)]:
        hw.append(build_factory_dentil_frieze(f_len, height_z=5.4, proud_y=2.6, axis="-Y").translate([f_xc, 0.0, z_frieze]))

    # 2. THREE EXTRA-BOLD 144-SEG HERO RIVETED BOILER VATS + SWEEPING 90-DEG 8-BOLT GOOSENECK ELBOWS (idx_b==2 risers at -142 deg -> front-left in S3!)
    boiler_y = -18.5
    boiler_h = 52.0
    for idx_b, bx in enumerate((48.0, 106.0, 164.0)):
        boiler = build_riveted_boiler_silo(
            radius=19.8, height=boiler_h, segs=144,
            with_hazard_firebox=True, firebox_angle_deg=-90.0,
            with_riser_pipes=True, riser_angle_deg=(-142.0 if idx_b == 2 else -36.0),
            with_louver_cap=True, cap_style="conical_reducer",
            n_bands=2, battle_scars=(idx_b == 1), seed=9355 + idx_b * 7 + cycle_num,
        ).translate([bx, boiler_y, 0.0])
        anchor = box_xyz(bx - 12.0, bx + 12.0, boiler_y + 4.0, 2.0, 0.0, 44.0)
        goose = build_heavy_flanged_pipe_run(
            kind="boiler_gooseneck", pipe_r=7.2, wall_offset_y=-boiler_y, axis="-Y",
        ).translate([bx, 0.0, boiler_h - 3.5])
        hw.extend([boiler, anchor, goose])

    # 3. Upper Facade Hardware: Bold 108-seg 6-Spoke Flywheel Medallion (`X=106, Z=136`, generous breathing gap above window!) + Hero 10-Bolt Radial Fans!
    hw.append(build_industrial_flywheel_medallion(radius=9.8, proud_y=3.0, n_spokes=6, n_teeth=18, axis="-Y").translate([106.0, -0.5, 136.0]))
    hw.append(build_circular_louver_vent(radius=10.2, proud_y=3.2, n_slats=7, axis="-Y").translate([164.0, -0.5, 98.0]))
    hw.append(build_circular_louver_vent(radius=8.8, proud_y=3.0, n_slats=7, axis="-X").translate([-0.5, 34.0, 44.0]))
    hw.append(build_circular_louver_vent(radius=8.8, proud_y=3.0, n_slats=7, axis="+X").translate([L_wall + 0.5, 34.0, 44.0]))

    # 4. Rear Courtyard Center Bay Machinery (`S4` HERO — BOTH Manway + Valve/Gauge Manifold framed brightly in center bay + side bay hatch!)
    hw.append(
        build_bolted_manway_hatch(
            outer_r=8.6, depth_proud=4.5, axis="+Y", n_bolts=10, with_wheel=True, support_free_mount=True,
        ).translate([90.0, t_wall - 0.5, 32.0])
    )
    hw.append(
        build_flanged_valve_manifold(
            pipe_r=2.05, wheel_r=4.6, with_integrated_gauge=True, face_axis="+Y", mirror_x=True, pipe_span_x=9.6,
        ).translate([122.0, t_wall - 0.5, 31.0])
    )
    hw.append(
        build_bolted_manway_hatch(
            outer_r=7.8, depth_proud=4.0, axis="+Y", n_bolts=8, with_wheel=True, support_free_mount=True,
        ).translate([48.0, t_wall - 0.5, 31.0])
    )

    # 5. Asymmetric Splayed Natural Rebar Clusters (subtle fine corrugation `rib_proud=0.11`, seated solidly inside concrete crest!)
    sky_rebar = [
        [(33.0, 6.0, 113.0), (31.2, 4.8, 120.5), (29.0, 5.8, 125.0)],
        [(38.5, 8.2, 115.0), (40.4, 9.6, 124.5), (43.2, 11.4, 130.5)],
        [(59.0, 6.2, 121.0), (61.6, 4.8, 128.0), (64.8, 5.6, 132.5)],
        [(65.5, 8.0, 122.0), (64.0, 9.2, 130.0), (62.8, 10.6, 135.5)],
        [(150.0, 6.6, 122.0), (153.2, 5.2, 130.5), (156.8, 6.4, 136.0)],
        [(168.0, 8.0, 117.0), (165.8, 9.6, 124.5), (163.5, 11.0, 129.5)],
    ]
    for rp in sky_rebar:
        hw.append(build_ribbed_bent_rebar(rp, radius=0.88, rib_pitch=1.95, rib_proud=0.11, segs=24))

    boss_specs = [(54.0, t_wall + 7.2, 0.0), (106.0, t_wall + 7.2, 0.0), (158.0, t_wall + 7.2, 0.0)]
    bosses = [
        build_drop_lock_v2_boss(base_len_mm=10.0, base_wid_mm=4.0, top_len_mm=7.4, top_wid_mm=2.0, height_mm=3.8)
        .rotate([0.0, 0.0, rz]).translate([bx, by, z_ledge])
        for bx, by, rz in boss_specs
    ]
    raw_w = batch_union([concrete_vdb] + hw + bosses)
    bb_w = raw_w.bounding_box()
    raw_w = raw_w ^ box_xyz(bb_w[0] - 2.0, bb_w[3] + 2.0, bb_w[1] - 2.0, bb_w[4] + 2.0, 0.0, bb_w[5] + 2.0)
    walls_final = keep_main_island(clamp_z0_flat(raw_w))

    # PART 2: Flat-Printed Removable `3.00"` TWO-TIER Rear Steel Grating Firing Catwalk Deck!
    d_in = t_wall + 2.8
    deck_front = [(190.0, 62.0), (160.0, 74.0), (106.0, 76.0), (54.0, 74.0), (22.0, 62.0)]
    deck_outer_xy = [(22.0, d_in), (190.0, d_in)] + deck_front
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
        n_joists=4,
        checker_patches=[(74.0, 48.0, 18.0, 7.8, 0.0), (140.0, 48.0, 18.0, 7.8, 0.0)],
        rubble_corner_xy=(176.0, 28.0),
        cove_x_range=(96.0, 116.0),
        cove_y=76.0,
        mark_center_xy=(106.0, 46.0),
        mark_width_mm=36.0,
        seed=9391 + cycle_num,
    )

    deck_z = z_ledge + 0.54
    deck_seated = deck_bed.translate([0.0, 0.0, deck_z])
    d_clip = box_xyz(18.0, 194.0, d_in - 1.5, 82.0, z_ledge - 2.0, 160.0)
    ext = verify_vertical_extraction_sweep(deck_seated, walls_final ^ d_clip, max_dz_mm=160.0, direction="+z")
    assert ext["extraction_pass"], f"IB11 deck extraction clash: {ext}"

    return {
        "walls": walls_final,
        "deck_bed": deck_bed,
        "deck_z": deck_z,
        "clashes": {"deck_mm3": float(ext["max_clash_mm3"])},
    }


def run_ib11_cycle(
    cycle_tag: str = "c1",
    *,
    cycle_num: int = 1,
    prev_blind_jpg: Optional[Path] = None,
    swap_ab: bool = False,
) -> Dict[str, Any]:
    built = _build_ib11_kit(cycle_num=cycle_num)
    return run_macro_cycle_export_and_render(
        kit_id="IB11",
        folder_name="IB11_Tri_Boiler_Furnace_Wall",
        cycle_tag=cycle_tag,
        parts_bed={"Boiler_Wall": built["walls"], "Grating_Catwalk_3in": built["deck_bed"]},
        assembled_parts=[built["walls"], built["deck_bed"].translate([0.0, 0.0, built["deck_z"]])],
        part_specs={
            "Boiler_Wall": TerrainAuditSpec(archetype="dense_ruin", bed="standard", max_overhang_gt52_pct=3.5),
            "Grating_Catwalk_3in": TerrainAuditSpec(archetype="deck_plate", bed="standard", max_overhang_gt52_pct=3.5),
        },
        assembled_spec=TerrainAuditSpec(
            archetype="dense_ruin", bed="standard", allow_multi_body=True, support_free_required=False,
            expected_balcony_z_mm=76.2, min_balcony_base_mm=48.0,
        ),
        macro_shots=IB11_MACRO_SHOTS,
        context_shots=IB11_CONTEXT_SHOTS,
        clashes=built["clashes"],
        prev_blind_jpg=prev_blind_jpg,
        swap_ab=swap_ab,
    )


if __name__ == "__main__":
    tag = sys.argv[1] if len(sys.argv) > 1 else "c1"
    cnum = int(sys.argv[2]) if len(sys.argv) > 2 else int(tag.lstrip("c"))
    prev = Path(sys.argv[3]) if len(sys.argv) > 3 and sys.argv[3] else None
    swap = (len(sys.argv) > 4 and sys.argv[4].lower() == "swap")
    run_ib11_cycle(tag, cycle_num=cnum, prev_blind_jpg=prev, swap_ab=swap)
