"""Fast offline unit tests for the graduated 2-Stream Industrial Surface Craft & CanForge SDK."""

from __future__ import annotations

import manifold3d as mf

from cosplaydad.cad import dfam, parts, sculpt
from cosplaydad.cad.parts.canforge_primitives import (
    CAN66_BORE_R,
    CAN66_RIB_TIP_R,
    CAN76_BORE_R,
    CAN76_RIB_TIP_R,
    build_bolted_armor_patch,
    build_bolted_base_anchor_lugs,
    build_canlock_dock_port,
    build_collar_locking_lugs,
    build_compliant_can_bore_with_ribs,
    build_corbel_gusset_bracket,
    build_gothic_archivolt_frame_x,
    build_industrial_stanchion_guardrail,
    build_recessed_louver_panel,
    build_split_clamp_flange_pair,
    build_spoked_turbine_hatch,
    build_stepped_buttress_pier,
    build_support_free_industrial_ladder,
    build_vaulted_cap_bore_cutter,
    double_bevel_box,
)
from cosplaydad.cad.parts.industrial_surface_craft import (
    IndustrialVDBConfig,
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


def _assert_watertight(m: mf.Manifold, label: str) -> None:
    assert not m.is_empty(), f"{label} produced an empty manifold"
    assert m.status() == mf.Error.NoError, f"{label} failed manifold check: {m.status()}"
    assert m.num_tri() > 0, f"{label} has zero triangles"


def test_lazy_facade_exports():
    assert sculpt.industrial_surface_craft.sculpt_industrial_openvdb is sculpt_industrial_openvdb
    assert dfam.industrial_surface_craft.IndustrialVDBConfig is IndustrialVDBConfig
    assert dfam.IndustrialVDBConfig is IndustrialVDBConfig
    assert dfam.sculpt_industrial_openvdb is sculpt_industrial_openvdb
    assert dfam.canforge_primitives.build_compliant_can_bore_with_ribs is build_compliant_can_bore_with_ribs
    assert dfam.build_compliant_can_bore_with_ribs is build_compliant_can_bore_with_ribs
    assert dfam.build_vaulted_cap_bore_cutter is build_vaulted_cap_bore_cutter
    assert dfam.build_canlock_dock_port is build_canlock_dock_port
    assert parts.sculpt_industrial_openvdb is sculpt_industrial_openvdb
    assert parts.IndustrialVDBConfig is IndustrialVDBConfig
    assert parts.build_detailed_pressure_gauge is build_detailed_pressure_gauge
    assert parts.build_hires_bulkhead_door is build_hires_bulkhead_door
    assert parts.CAN66_BORE_R == CAN66_BORE_R
    assert parts.CAN76_BORE_R == CAN76_BORE_R
    assert parts.build_industrial_stanchion_guardrail is build_industrial_stanchion_guardrail


def test_industrial_vdb_config_presets_and_protection():
    cfg_conc = IndustrialVDBConfig(
        preset="board_formed_concrete",
        voxel_size=0.23,
        intensity=1.05,
        protect_cylinders=[(0.0, 0.0, 37.0)],
        protect_z_bands=[(37.2, 40.0)],
    )
    cfg_steel = IndustrialVDBConfig(
        preset="cast_steel_armor",
        voxel_size=0.19,
        intensity=0.44,
        protect_boxes=[(-10.0, 10.0, -10.0, 10.0, 0.0, 4.0)],
    )
    assert cfg_conc.preset == "board_formed_concrete"
    assert len(cfg_conc.protect_cylinders) == 1
    assert len(cfg_conc.protect_z_bands) == 1
    assert cfg_steel.preset == "cast_steel_armor"
    assert 0.40 <= cfg_steel.intensity <= 0.50
    assert len(cfg_steel.protect_boxes) == 1


def test_stream2_forged_steel_hardware_watertight():
    for ax in ("+Z", "+X", "-Y"):
        _assert_watertight(build_washer_hex_bolt(r_nut=1.05, proud_mm=0.95, axis=ax), f"bolt_{ax}")

    _assert_watertight(
        build_weld_bead_seam([(0.0, 0.0, 10.0), (20.0, 0.0, 10.0), (20.0, 15.0, 10.0)], bead_r=0.8, pitch_mm=2.0),
        "weld_bead_seam",
    )
    # Continuous weld pitch clamping guarantees a single connected watertight fillet even if caller passes wide pitch!
    weld_ring = build_weld_ring_xy(r=22.0, z=12.0, bead_r=0.8, pitch_mm=3.0)
    _assert_watertight(weld_ring, "weld_ring_xy")
    assert weld_ring.num_tri() >= 400

    # Paired 2-bar checkerplate works cleanly both WITH and WITHOUT flat backing plate
    cp_backed = build_checkerplate_rect(-12.0, 12.0, -10.0, 10.0, z_top=4.0, pitch=4.2, with_backing_plate=True)
    cp_unbacked = build_checkerplate_rect(-12.0, 12.0, -10.0, 10.0, z_top=4.0, pitch=4.2, with_backing_plate=False)
    _assert_watertight(cp_backed, "checkerplate_rect_backed")
    _assert_watertight(cp_unbacked, "checkerplate_rect_unbacked")
    assert cp_backed.volume() > cp_unbacked.volume()

    _assert_watertight(build_checkerplate_annulus(12.0, 24.0, z_top=4.0, pitch=4.2, with_backing_plate=True), "checkerplate_annulus_backed")
    _assert_watertight(build_checkerplate_annulus(12.0, 24.0, z_top=4.0, pitch=4.2, with_backing_plate=False), "checkerplate_annulus_unbacked")

    # Pressure gauge sits entirely proud of its X=0 mounting plane so console walls never bury its open dial/needle
    gauge = build_detailed_pressure_gauge(bezel_r=4.6, depth_x=4.6, needle_deg=48.0)
    _assert_watertight(gauge, "pressure_gauge")
    assert gauge.bounding_box()[0] >= -0.05
    assert gauge.bounding_box()[3] >= 4.5

    _assert_watertight(build_hires_valve_wheel(radius_mm=6.4, rim_r=1.15, n_spokes=4), "hires_valve_wheel")

    elbow = build_hires_90deg_elbow_pipe(bend_r=12.0, pipe_r=4.2, z_center=12.0, grounded_to_z0=True)
    _assert_watertight(elbow, "hires_90deg_elbow_pipe")
    assert elbow.bounding_box()[2] >= -0.05

    stub = build_hires_side_pipe_stub(length_x=16.0, pipe_r=4.8, z_center=11.0)
    _assert_watertight(stub, "hires_side_pipe_stub")
    assert stub.bounding_box()[2] >= -0.05

    door = build_hires_bulkhead_door(width_y=26.0, height_z=32.0, depth_x=9.0, with_brow_visor=True, with_wheel=True)
    _assert_watertight(door, "hires_bulkhead_door")
    assert door.bounding_box()[2] >= -0.05


def test_canforge_primitives_container_standards_and_watertight():
    assert CAN66_BORE_R > CAN66_RIB_TIP_R > 32.0
    assert CAN76_BORE_R > CAN76_RIB_TIP_R > 37.0

    cutter, ribs = build_compliant_can_bore_with_ribs(CAN66_BORE_R, CAN66_RIB_TIP_R, z_start=12.0, z_end=38.0)
    _assert_watertight(cutter, "can66_bore_cutter")
    _assert_watertight(ribs, "can66_crush_ribs")

    vault = build_vaulted_cap_bore_cutter(CAN76_BORE_R, z_skirt_bot=0.0, z_stop_ledge=18.0, z_vault_top=32.0)
    _assert_watertight(vault, "vaulted_cap_bore_cutter")

    dock_body, dock_cut = build_canlock_dock_port(r_mount=44.0, z_deck=30.0, z_support_bot=10.0)
    _assert_watertight(dock_body, "canlock_dock_body")
    _assert_watertight(dock_cut, "canlock_dock_cutter")

    _assert_watertight(build_industrial_stanchion_guardrail((0.0, 0.0), (42.0, 0.0), z_base=20.0), "stanchion_guardrail")
    _assert_watertight(build_support_free_industrial_ladder(height_z=62.0, with_upper_cage=True), "cage_ladder")
    _assert_watertight(build_spoked_turbine_hatch(r_outer=22.0, r_hole=10.0, z_deck=32.0, with_center_hub=True), "turbine_hatch")
    _assert_watertight(build_split_clamp_flange_pair(r_collar=41.0, z_bot=8.0), "split_clamp_flange")
    _assert_watertight(build_bolted_base_anchor_lugs(r_skirt=42.0, n_lugs=6), "base_anchor_lugs")
    _assert_watertight(build_collar_locking_lugs(r_inner=35.0, r_outer=42.0, z_base=36.0, n_lugs=6), "collar_locking_lugs")
    _assert_watertight(build_stepped_buttress_pier(depth_x=20.0, width_y=15.0, height_z=30.0), "stepped_buttress")
    _assert_watertight(build_corbel_gusset_bracket(r_inner=38.0, r_outer=54.0, z_bot=6.0, z_top=26.0), "corbel_bracket")
    _assert_watertight(build_recessed_louver_panel(width_y=14.0, height_z=10.0), "louver_panel")
    _assert_watertight(build_bolted_armor_patch(width_y=16.0, height_z=12.0), "armor_patch")
    _assert_watertight(build_gothic_archivolt_frame_x(38.0, 44.0, 18.0, 0.0, 14.0, 26.0), "gothic_archivolt")
    _assert_watertight(double_bevel_box(8.0, 12.0, 10.0), "double_bevel_box")


def test_cd3d_sculpt_industrial_cli_help(capsys):
    from cosplaydad import cli

    rc = cli.main(["sculpt-industrial", "--help"])
    captured = capsys.readouterr()
    assert rc == 0
    assert "board_formed_concrete" in captured.out
    assert "cast_steel_armor" in captured.out
