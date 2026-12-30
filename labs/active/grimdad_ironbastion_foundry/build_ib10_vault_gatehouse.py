#!/usr/bin/env python3
"""
IB10 Foundry Vault Gatehouse Ruin — MacroForge Iterative CAD (`build_ib10_vault_gatehouse.py`)
==============================================================================================
Unanimous Concept `IB10A` Champion (9.2 Flash / 8.9 Pro, Image 2 DNA):
  - L-shaped ruined cast-iron & ferrocrete factory gatehouse corner (`~192 x 118 x 134 mm`)
  - Hero fancy capsule/stadium industrial vault bulkhead door (concentric stepped cast-iron
    frame, clamping dogs, barrel hinges, 6-spoke rotary locking wheel & arched overhead conduit!)
  - Multi-pane industrial factory steel-mullion windows (2 crisp intact lower bays + shattered
    upper roofline steel sash mullions!) with `42 deg` chamfered transoms -> support-free!
  - Fluted cast-iron pilasters, riveted dentil frieze belt, recessed telemetry switchbox w/
    conduits, circular slatted exhaust vent & interior vaulted bolted manway/pipe courtyard
  - Flat-printed removable `3.00"` (`76.20 mm`) factory steel-grating upper floor deck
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
    build_flanged_valve_manifold,
    build_ribbed_bent_rebar,
)
from cosplaydad.cad.parts.foundry_factory_craft import (
    build_capsule_vault_bulkhead_door,
    build_circular_louver_vent,
    build_factory_dentil_frieze,
    build_factory_fluted_pilaster,
    build_factory_mullion_window,
    build_industrial_grating_deck,
    build_telemetry_switchbox,
)
from cosplaydad.cad.parts.terrain_forge import (
    box_xyz,
    clamp_z0_flat,
    extrude_yz_profile,
    keep_main_island,
)
from cosplaydad.cad.terrain_audit import TerrainAuditSpec, verify_vertical_extraction_sweep


IB10_MACRO_SHOTS: List[Dict[str, Any]] = [
    {
        "label": "S1. FANCY CAPSULE VAULT DOOR, WHEEL, DOGS & CONDUIT",
        "target": [-4.0, 56.0, 34.0],
        "az": -72.0, "el": 14.0, "dist": 158.0, "lens": 86.0, "rear_light": False,
    },
    {
        "label": "S2. MULTI-PANE FACTORY WINDOWS, PILASTERS & DENTIL FRIEZE",
        "target": [75.0, -4.0, 50.0],
        "az": -24.0, "el": 14.0, "dist": 176.0, "lens": 86.0, "rear_light": False,
    },
    {
        "label": "S3. TELEMETRY SWITCHBOX, RADIAL FAN VENT & BROKEN WING",
        "target": [151.0, -4.0, 42.0],
        "az": -28.0, "el": 16.0, "dist": 164.0, "lens": 86.0, "rear_light": False,
    },
    {
        "label": "S4. COURTYARD INTERIOR: MANWAY, VALVE/GAUGE & CORBELS",
        "target": [116.0, 22.0, 40.0],
        "az": 148.0, "el": 18.0, "dist": 176.0, "lens": 86.0, "rear_light": True,
    },
    {
        "label": "S5. 3in TWO-TIER STEEL GRATING, PATCHES & STEEL I-BEAMS",
        "target": [104.0, 62.0, 74.0],
        "az": 138.0, "el": 34.0, "dist": 170.0, "lens": 86.0, "rear_light": True,
    },
    {
        "label": "S6. SHATTERED UPPER WINDOW MULLIONS, ROOF CREST & REBAR",
        "target": [76.0, 0.0, 96.0],
        "az": -32.0, "el": 18.0, "dist": 168.0, "lens": 86.0, "rear_light": False,
    },
]

IB10_CONTEXT_SHOTS: List[Dict[str, Any]] = [
    {"label": "C1. FULL HERO 3/4 EXTERIOR GATEHOUSE, VAULT DOOR & WINDOWS", "target": [84.0, 44.0, 60.0], "az": -48.0, "el": 24.0, "dist": 385.0, "lens": 50.0, "rear_light": False},
    {"label": "C2. FULL HERO 3/4 INTERIOR COURT, MACHINERY & 3in GRATING", "target": [84.0, 44.0, 60.0], "az": 136.0, "el": 28.0, "dist": 385.0, "lens": 50.0, "rear_light": True},
    {"label": "C3. EXTERIOR OVERHANG HEATMAP (RED = >50 DEG)", "target": [84.0, 44.0, 60.0], "az": -42.0, "el": 10.0, "dist": 375.0, "lens": 50.0, "rear_light": False, "heatmap": True},
    {"label": "C4. INTERIOR OVERHANG HEATMAP (RED = >50 DEG)", "target": [84.0, 44.0, 60.0], "az": 140.0, "el": 10.0, "dist": 375.0, "lens": 50.0, "rear_light": True, "heatmap": True},
]


def _build_ib10_kit(cycle_num: int = 1) -> Dict[str, Any]:
    L_long = 186.0
    L_short = 114.0
    t_wall = 14.0
    H_deck = 76.20
    deck_t = 7.40
    z_ledge = H_deck - deck_t - 0.54  # 68.26 mm -> exact 76.20 mm seated deck w/ bulletproof VDB clearance!
    z_frieze = 70.0

    sky_long = [
        (0.0, 124.0), (26.0, 124.0), (62.0, 120.0), (90.0, 108.0),
        (124.0, 114.0), (144.0, 88.0), (164.0, 62.0), (L_long, 32.0),
    ]
    sky_short = [
        (0.0, 124.0), (34.0, 122.0), (76.0, 114.0), (94.0, 82.0), (L_short, 36.0),
    ]

    wing_long, segs_long = build_ruined_factory_wall_wing(
        0.0, L_long, t_wall=t_wall, skyline_xz=sky_long, z_frieze=z_frieze,
        bay_centers=(46.0, 104.0, 152.0), bay_width=36.0, seed=9201 + cycle_num,
    )
    wing_short_loc, _ = build_ruined_factory_wall_wing(
        0.0, L_short, t_wall=t_wall, skyline_xz=sky_short, z_frieze=z_frieze,
        bay_centers=(56.0,), bay_width=40.0, seed=9221 + cycle_num,
    )
    wing_short = wing_short_loc.mirror([1, 0, 0]).rotate([0.0, 0.0, -90.0])

    # Multi-pane factory window opening cutters (applied BEFORE Stream-1 VDB so embrasures sculpt organically!)
    win_cuts: List[mf.Manifold] = []
    win_mullions: List[mf.Manifold] = []
    # Lower intact factory windows (`X = 46, 104`, `Z = 18..58`) + shattered upper factory windows (`X = 46, 104`, `Z = 79..112`)!
    for wx, wz, wh, shat in [
        (46.0, 18.0, 40.0, False),
        (104.0, 18.0, 40.0, False),
        (46.0, 79.0, 34.0, True),
        (104.0, 79.0, 31.0, True),
    ]:
        wc, wm = build_factory_mullion_window(
            width_x=27.0, height_z=wh, wall_thick_y=t_wall, cols=4, rows=4 if not shat else 3,
            arched_top=False, shattered=shat, bar_t=2.0, axis="+Y", seed=9230 + int(wx + wz),
        )
        win_cuts.append(wc.translate([wx, 0.0, wz]))
        win_mullions.append(wm.translate([wx, 0.0, wz]))
    # Shattered upper window above the vault door on the short facade (`Y = 56, Z = 79..105`)!
    wc_s, wm_s = build_factory_mullion_window(
        width_x=23.0, height_z=26.0, wall_thick_y=t_wall, cols=4, rows=3,
        arched_top=False, shattered=True, bar_t=2.0, axis="+X", seed=9277,
    )
    win_cuts.append(wc_s.translate([0.0, 56.0, 79.0]))
    win_mullions.append(wm_s.translate([0.0, 56.0, 79.0]))

    corbel_long = extrude_yz_profile([
        (t_wall - 2.0, z_ledge - 18.0), (t_wall, z_ledge - 18.0),
        (t_wall + 11.2, z_ledge - 1.5), (t_wall + 11.2, z_ledge), (t_wall - 2.0, z_ledge),
    ], t_wall - 1.0, 154.0)
    corbel_short = extrude_yz_profile([
        (t_wall - 2.0, z_ledge - 18.0), (t_wall, z_ledge - 18.0),
        (t_wall + 11.2, z_ledge - 1.5), (t_wall + 11.2, z_ledge), (t_wall - 2.0, z_ledge),
    ], t_wall - 1.0, 98.0).mirror([1, 0, 0]).rotate([0.0, 0.0, -90.0])

    corbels: List[mf.Manifold] = [corbel_long, corbel_short]
    for ix in (75.0, 132.0, 150.0):
        corbels.append(build_interior_deck_corbel(ix, t_wall, z_ledge, width_x=6.8, reach_y=14.2))
    for iy in (30.0, 84.0):
        corbels.append(build_interior_deck_corbel(iy, t_wall, z_ledge, width_x=6.8, reach_y=14.2).mirror([1, 0, 0]).rotate([0.0, 0.0, -90.0]))

    rubble = [
        build_cleaved_rubble_mound(176.0, -9.0, span_x=26.0, span_y=14.0, max_h=11.0, n_large=4, n_med=7, n_small=9, y_min_clip=-17.0, seed=9241),
        build_cleaved_rubble_mound(-9.0, 104.0, span_x=14.0, span_y=22.0, max_h=10.0, n_large=4, n_med=6, n_small=8, y_min_clip=None, seed=9243),
    ]

    concrete_raw = batch_diff(batch_union([wing_long, wing_short] + corbels + rubble), win_cuts)
    concrete_vdb = sculpt_factory_ferrocrete_hull(
        concrete_raw,
        crumble_segments_xz=segs_long,
        crumble_boxes=[
            (152.0, L_long + 6.0, -14.0, t_wall + 4.0, 16.0, 74.0),
            (-14.0, t_wall + 4.0, 86.0, L_short + 6.0, 18.0, 76.0),
        ],
        protect_boxes=[
            (14.0, 156.0, t_wall + 0.5, t_wall + 16.5, z_ledge - 1.2, z_ledge + 2.0),
            (t_wall + 0.5, t_wall + 16.5, 14.0, 102.0, z_ledge - 1.2, z_ledge + 2.0),
            (-24.0, L_long + 6.0, -24.0, L_short + 6.0, 0.0, 1.8),
        ],
        tie_hole_xs=(24.0, 75.0, 132.0, 162.0),
        tie_hole_zs=(24.0, 50.0, 88.0),
        voxel_size=0.24,
        target_tris=210_000,
        intensity=0.54,
        seed=9209 + cycle_num,
    )

    # STREAM 2 PURE MANIFOLD3D INDUSTRIAL METALWORK
    hw: List[mf.Manifold] = list(win_mullions)

    # 1. Fluted cast-iron pilasters & segmented riveted dentil frieze belts strictly BETWEEN pilasters (`0` frieze/pilaster clashes!)
    for px, ph in [(14.0, 122.0), (75.0, 114.0), (132.0, 106.0)]:
        hw.append(build_factory_fluted_pilaster(height_z=ph, width_x=13.5, proud_y=5.6, z_frieze=z_frieze, axis="-Y").translate([px, 0.0, 0.0]))
    for py, ph in [(24.0, 118.0), (88.0, 86.0)]:
        hw.append(build_factory_fluted_pilaster(height_z=ph, width_x=13.5, proud_y=5.6, z_frieze=z_frieze, axis="-X").translate([0.0, py, 0.0]))
    hw.append(build_factory_fluted_pilaster(height_z=124.0, width_x=14.0, proud_y=6.2, z_frieze=z_frieze, axis="-Y").rotate([0.0, 0.0, -45.0]).translate([2.0, 2.0, 0.0]))
    for f_xc, f_len in [(44.5, 45.0), (103.5, 41.0), (150.0, 22.0)]:
        hw.append(build_factory_dentil_frieze(f_len, height_z=5.4, proud_y=2.6, axis="-Y").translate([f_xc, 0.0, z_frieze]))
    hw.append(build_factory_dentil_frieze(48.0, height_z=5.4, proud_y=2.6, axis="-X").translate([0.0, 56.0, z_frieze]))

    # 2. HERO FANCY CAPSULE / STADIUM INDUSTRIAL VAULT BULKHEAD DOOR (`Y=56` on `-X` short gatehouse facade!)
    hw.append(
        build_capsule_vault_bulkhead_door(
            width_x=30.0, height_z=56.0, proud_y=4.8, with_overhead_conduit=True, axis="-X",
        ).translate([-0.4, 56.0, 0.0])
    )

    # 3. Exterior Telemetry Switchbox (`X=151, Z=27`) symmetrically feeding upper 80-seg Radial Fan Vent (`X=151, Z=56`)!
    hw.append(build_telemetry_switchbox(width_x=13.0, height_z=15.0, proud_y=3.2, axis="-Y").translate([151.0, -0.5, 27.0]))
    hw.append(build_circular_louver_vent(radius=8.8, proud_y=3.0, n_slats=7, axis="-Y").translate([151.0, -0.5, 55.0]))

    # 4. Interior Courtyard Machinery (`S4`): Manway (`X=146, Z=32`) + Valve/Gauge (`X=76, Z=30`) + Rear Vault Bulkhead Hatch (`Y=56, Z=32`)!
    hw.append(
        build_bolted_manway_hatch(
            outer_r=8.6, depth_proud=4.5, axis="+Y", n_bolts=10, with_wheel=True, support_free_mount=True,
        ).translate([146.0, t_wall - 0.5, 32.0])
    )
    hw.append(
        build_bolted_manway_hatch(
            outer_r=8.2, depth_proud=4.2, axis="+X", n_bolts=8, with_wheel=True, support_free_mount=True,
        ).translate([t_wall - 0.5, 56.0, 32.0])
    )
    hw.append(
        build_flanged_valve_manifold(
            pipe_r=2.05, wheel_r=4.6, with_integrated_gauge=True, face_axis="+Y", mirror_x=True, pipe_span_x=9.6,
        ).translate([76.0, t_wall - 0.5, 30.0])
    )

    # 5. BOLD 8-Rod FDM-Rugged Corrugated Ruined Roofline Rebar Clusters right inside S6 (`X=54..104` + broken right wing!)
    sky_rebar = [
        [(56.0, 6.2, 114.0), (58.4, 5.2, 123.5), (61.4, 6.4, 130.5)],
        [(63.0, 8.2, 113.0), (65.2, 9.2, 122.0), (68.0, 10.6, 129.0)],
        [(70.0, 6.0, 110.0), (72.4, 4.8, 120.0), (75.4, 6.2, 127.0)],
        [(78.0, 8.2, 107.0), (80.2, 9.2, 116.5), (83.0, 10.8, 123.5)],
        [(85.0, 6.2, 104.0), (87.4, 5.2, 114.5), (90.4, 6.6, 122.5)],
        [(92.0, 8.2, 104.0), (94.2, 9.2, 113.5), (97.0, 10.8, 120.5)],
        [(138.0, 6.8, 86.0), (140.4, 5.6, 95.5), (143.6, 7.0, 103.0)],
        [(146.0, 7.8, 76.0), (148.2, 8.8, 85.0), (151.0, 10.2, 92.0)],
    ]
    for rp in sky_rebar:
        hw.append(build_ribbed_bent_rebar(rp, radius=1.15, rib_pitch=1.75, rib_proud=0.28, segs=24))

    boss_specs = [(60.0, t_wall + 7.2, 0.0), (118.0, t_wall + 7.2, 0.0), (t_wall + 7.2, 60.0, 90.0)]
    bosses = [
        build_drop_lock_v2_boss(base_len_mm=10.0, base_wid_mm=4.0, top_len_mm=7.4, top_wid_mm=2.0, height_mm=3.8)
        .rotate([0.0, 0.0, rz]).translate([bx, by, z_ledge])
        for bx, by, rz in boss_specs
    ]
    raw_w = batch_union([concrete_vdb] + hw + bosses)
    bb_w = raw_w.bounding_box()
    raw_w = raw_w ^ box_xyz(bb_w[0] - 2.0, bb_w[3] + 2.0, bb_w[1] - 2.0, bb_w[4] + 2.0, 0.0, bb_w[5] + 2.0)
    walls_final = keep_main_island(clamp_z0_flat(raw_w))

    # PART 2: Flat-Printed Removable `3.00"` TWO-TIER Factory Steel Grating Mezzanine Deck (`balcony_mm >= 60 mm`!)
    d_in = t_wall + 2.8
    deck_front = [(150.0, 64.0), (128.0, 84.0), (90.0, 84.0), (74.0, 98.0)]
    deck_outer_xy = [(d_in, d_in), (150.0, d_in)] + deck_front + [(d_in, 98.0)]
    deck_bed = build_industrial_grating_deck(
        deck_outer_xy,
        broken_front_pts_xy=deck_front,
        boss_specs=boss_specs,
        deck_t=deck_t,
        grate_cell_mm=5.0,
        bar_width_mm=1.34,
        slot_depth_mm=1.22,
        border_frame_mm=4.6,
        with_steel_joists=True,
        n_joists=3,
        checker_patches=[(94.0, 62.0, 18.0, 8.2, 0.0), (126.0, 44.0, 17.5, 7.8, 0.0)],
        rubble_corner_xy=(136.0, 28.0),
        cove_x_range=(98.0, 118.0),
        cove_y=84.0,
        mark_center_xy=(76.0, 50.0),
        mark_width_mm=36.0,
        seed=9291 + cycle_num,
    )

    deck_z = z_ledge + 0.54
    deck_seated = deck_bed.translate([0.0, 0.0, deck_z])
    d_clip = box_xyz(d_in - 1.5, 154.0, d_in - 1.5, 102.0, z_ledge - 2.0, 140.0)
    ext = verify_vertical_extraction_sweep(deck_seated, walls_final ^ d_clip, max_dz_mm=140.0, direction="+z")
    assert ext["extraction_pass"], f"IB10 deck extraction clash: {ext}"

    return {
        "walls": walls_final,
        "deck_bed": deck_bed,
        "deck_z": deck_z,
        "clashes": {"deck_mm3": float(ext["max_clash_mm3"])},
    }


def run_ib10_cycle(
    cycle_tag: str = "c1",
    *,
    cycle_num: int = 1,
    prev_blind_jpg: Optional[Path] = None,
    swap_ab: bool = False,
) -> Dict[str, Any]:
    built = _build_ib10_kit(cycle_num=cycle_num)
    return run_macro_cycle_export_and_render(
        kit_id="IB10",
        folder_name="IB10_Foundry_Vault_Gatehouse",
        cycle_tag=cycle_tag,
        parts_bed={"Walls_L": built["walls"], "Grating_Deck_3in": built["deck_bed"]},
        assembled_parts=[built["walls"], built["deck_bed"].translate([0.0, 0.0, built["deck_z"]])],
        part_specs={
            "Walls_L": TerrainAuditSpec(archetype="dense_ruin", bed="standard", max_overhang_gt52_pct=3.5),
            "Grating_Deck_3in": TerrainAuditSpec(archetype="deck_plate", bed="a1_mini", max_overhang_gt52_pct=3.5),
        },
        assembled_spec=TerrainAuditSpec(
            archetype="dense_ruin", bed="standard", allow_multi_body=True, support_free_required=False,
            expected_balcony_z_mm=76.2, min_balcony_base_mm=56.0,
        ),
        macro_shots=IB10_MACRO_SHOTS,
        context_shots=IB10_CONTEXT_SHOTS,
        clashes=built["clashes"],
        prev_blind_jpg=prev_blind_jpg,
        swap_ab=swap_ab,
    )


if __name__ == "__main__":
    tag = sys.argv[1] if len(sys.argv) > 1 else "c1"
    cnum = int(sys.argv[2]) if len(sys.argv) > 2 else int(tag.lstrip("c"))
    prev = Path(sys.argv[3]) if len(sys.argv) > 3 and sys.argv[3] else None
    swap = (len(sys.argv) > 4 and sys.argv[4].lower() == "swap")
    run_ib10_cycle(tag, cycle_num=cnum, prev_blind_jpg=prev, swap_ab=swap)
