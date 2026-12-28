#!/usr/bin/env python3
"""
Unit & Integration Tests for `sprint_06_cyberbrick_conduit`
===========================================================
Verifies:
  1. Complete CyberBrick + EmberCore hardware catalog, USB-C >= 13.5x8.5mm clearance,
     1.64mm concentric diffuser law, and official Bambu Drive STL dimension match.
  2. 3D smooth teardrop conduit routing, curvature bounds (`R >= 6.0mm`), and
     ground-truth Virtual-Ball Passability (both PASS on clear conduit and FAIL on
     deliberately pinched conduit!).
  3. CyberBrick `.json` validation against Bambu's official `DataParser`, MicroPython
     `boot.py` `.zip` size compliance (`<= 800 kB` unzipped, `<= 250 kB` zipped),
     and `1920x1080` visual diagram generation with zero box overlap.
  4. Full end-to-end 3-rig co-design verification (watertight `0/0/1`, `0.0 mm^3`
     keep-out overlap, `100%` virtual-ball passability, full `>=20 mm` Foundry
     Maker's Mark).
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import manifold3d as mf
import numpy as np
import pytest
import trimesh

SPRINT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SPRINT_DIR.parent
for p in (REPO_ROOT, SPRINT_DIR):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from cosplaydad.cad.mechatronics.conduit_router import (
    ConduitSpaceField,
    ConduitSpec,
    PortEndpoint,
    route_conduit,
    verify_virtual_ball_passability,
)
from cosplaydad.cad.mechatronics.cyberbrick_docgen import (
    MAX_UNZIPPED_BYTES,
    MAX_ZIPPED_BYTES,
    ControlMapping,
    ManifestModule,
    MechatronicsProjectDoc,
    WireRouteDoc,
    build_cyberbrick_json_config,
    compute_makers_supply_bom,
    generate_micropython_bundle,
    render_wiring_and_control_diagram,
    validate_cyberbrick_json_official,
)
from cosplaydad.cad.mechatronics.hardware_envelopes import (
    EMBERCORE_DIFFUSER_WALL_MM,
    HARDWARE_CATALOG,
    build_concentric_diffuser_sleeve,
    get_hardware_spec,
    verify_catalog_against_official_drive_stls,
    verify_usbc_clearance_compliance,
)
from cosplaydad.cad.mechatronics import reference_rigs as bench


def test_hardware_catalog_complete_and_official_stl_verified():
    required = {
        "XA003", "XA004", "XA005", "XA003_XA004",
        "PG001", "PG002", "PG003",
        "LA002", "LA003", "LA008",
        "KB003", "XA006", "XA007", "PC003", "SLIP_RING_12P5",
        "ESP32_C3_XIAO", "ESP32_S3_DEV", "BATTERY_18650", "BATTERY_401520",
        "WS2812B_STRIP", "MH001_LAMP_PUCK", "TACTILE_SWITCH",
    }
    assert required.issubset(HARDWARE_CATALOG.keys())
    for sku in required:
        sp = get_hardware_spec(sku)
        nom = sp.build_nominal_solid()
        pkt = sp.build_pocket_solid()
        assert nom.status() == mf.Error.NoError and nom.volume() > 10.0
        assert pkt.status() == mf.Error.NoError and pkt.volume() > nom.volume()
        # Nominal hardware must fit 100% inside its pocket (`nom - pkt == 0`)
        assert (nom - pkt).volume() <= 1e-3

    usbc = verify_usbc_clearance_compliance()
    assert usbc["all_pass"] and len(usbc["checked"]) >= 3

    drive_ver = verify_catalog_against_official_drive_stls()
    if drive_ver["drive_mounted"]:
        assert drive_ver["checked_count"] >= 7
        assert drive_ver["passed_count"] == drive_ver["checked_count"], drive_ver


def test_concentric_diffuser_1p64mm_law():
    diff = build_concentric_diffuser_sleeve(outer_radius_mm=24.0, height_mm=40.0, wall_mm=EMBERCORE_DIFFUSER_WALL_MM)
    assert diff.status() == mf.Error.NoError
    assert len(diff.decompose()) == 1
    # Check exact analytical ring volume vs manifold volume (within polygon chord tolerance)
    r_o, r_i = 24.0, 24.0 - 1.64
    expected = math.pi * (r_o**2 - r_i**2) * 40.0
    assert abs(diff.volume() - expected) / expected < 0.02
    with pytest.raises(ValueError):
        build_concentric_diffuser_sleeve(outer_radius_mm=24.0, height_mm=40.0, wall_mm=1.0)


def test_virtual_ball_detects_clear_and_pinched_conduits():
    host = mf.Manifold.cube([80.0, 60.0, 50.0], center=True).translate([0.0, 0.0, 25.0])
    spec = ConduitSpec(
        name="test_s_bend",
        start=PortEndpoint("a", "p1", (-28.0, -14.0, 25.0), (1.0, 0.0, 0.0)),
        end=PortEndpoint("b", "p2", (+28.0, +14.0, 25.0), (-1.0, 0.0, 0.0)),
        conduit_diameter_mm=7.5,
        connector_ball_diameter_mm=5.5,
        min_bend_radius_mm=6.0,
        teardrop_roof=True,
    )
    routed = route_conduit(spec, host_shell=host)
    assert routed.min_bend_radius_mm >= 6.0
    carved = host - routed.solid
    aud_clear = verify_virtual_ball_passability(carved, routed, host_shell_mesh=host, min_required_wall_mm=1.6)
    assert aud_clear.passed, aud_clear
    assert aud_clear.collision_vol_mm3 == 0.0
    assert aud_clear.min_remaining_wall_mm >= 2.0

    # Deliberately add an obstructing pin inside the conduit midpoint -> verifier MUST FAIL!
    mid = routed.points[len(routed.points) // 2]
    pinch = mf.Manifold.cube([4.0, 4.0, 12.0], center=True).translate(mid.tolist())
    pinched_mesh = carved + pinch
    aud_pinch = verify_virtual_ball_passability(pinched_mesh, routed, host_shell_mesh=host, min_required_wall_mm=1.6)
    assert not aud_pinch.passed
    assert aud_pinch.collision_vol_mm3 > 1.0


def test_cyberbrick_docgen_parser_micropython_and_diagram(tmp_path: Path):
    doc = MechatronicsProjectDoc(
        project_id="CB_TEST_01",
        title="Test CyberBrick Prop",
        ecosystem="cyberbrick",
        modules=[
            ManifestModule("bat", "PC003", "Battery"),
            ManifestModule("sw", "XA007", "Power Switch"),
            ManifestModule("rx", "XA003_XA004", "Receiver"),
            ManifestModule("s1", "PG001", "180 Servo"),
            ManifestModule("hub", "XA006", "LED Hub"),
        ],
        wires=[
            WireRouteDoc("pwr1", "bat", "BAT_OUT", "sw", "BAT_IN", "power", "XH2.54_2P", 8.0, 6.5, 42.0, True),
            WireRouteDoc("pwr2", "sw", "PWR_OUT", "rx", "POWER_IN", "power", "XH2.54_2P", 8.0, 6.5, 38.0, True),
            WireRouteDoc("srv1", "rx", "S1", "s1", "SERVO_LEAD", "pwm", "SERVO_3P", 7.2, 5.5, 65.0, True),
            WireRouteDoc("led1", "rx", "D1", "hub", "SH1_IN", "led", "SH1.0_3P", 6.2, 4.5, 50.0, True),
        ],
        controls=[
            ControlMapping("R2 Right Stick Y", 4, "PWM1", "Open/Close Wing", "proportional", 20, 160, 90, "180"),
            ControlMapping("R3 3-Way Switch", 5, "LED1", "Cycle LED Themes", "event_3way"),
        ],
        remote_mode="ZK004",
    )
    bom = compute_makers_supply_bom(doc)
    assert bom["primary_kit"] == "ZK004"

    cfg = build_cyberbrick_json_config(doc)
    val = validate_cyberbrick_json_official(cfg)
    assert val["passed"], val

    mp = generate_micropython_bundle(doc, cfg, tmp_path / "bundle.zip")
    assert mp["within_bambu_limits"]
    assert mp["has_root_boot_py"] and mp["ast_valid"]
    assert mp["runtime_sim_passed"], mp
    assert mp["unzipped_bytes"] <= MAX_UNZIPPED_BYTES
    assert mp["zipped_bytes"] <= MAX_ZIPPED_BYTES

    diag = render_wiring_and_control_diagram(doc, tmp_path / "diag.png")
    assert diag["passed"]
    assert diag["resolution"] == [1920, 1080]
    assert diag["box_overlaps"] == 0
    assert diag["wire_oob_count"] == 0
    assert diag["all_modules_wired"]


def test_autonomous_obstacle_avoidance_bspline():
    """Place a large keep-out obstacle directly between two ports and prove autonomous SDF+B-spline avoidance."""
    host = mf.Manifold.cube([100.0, 80.0, 54.0], center=True).translate([0.0, 0.0, 27.0])
    blocker = mf.Manifold.cube([26.0, 26.0, 56.0], center=True).translate([0.0, 0.0, 27.0])
    spec = ConduitSpec(
        name="around_blocker",
        start=PortEndpoint("a", "p1", (-36.0, 0.0, 27.0), (1.0, 0.0, 0.0)),
        end=PortEndpoint("b", "p2", (+36.0, 0.0, 27.0), (-1.0, 0.0, 0.0)),
        conduit_diameter_mm=7.0,
        connector_ball_diameter_mm=5.2,
        min_bend_radius_mm=6.0,
        min_wall_mm=2.0,
        teardrop_roof=True,
    )
    routed = route_conduit(spec, host_shell=host, keepouts=[blocker])
    assert routed.autonomous_routed
    assert routed.min_bend_radius_mm >= 6.0, routed
    assert routed.start_tangent_err_deg <= 5.0 and routed.end_tangent_err_deg <= 5.0
    carved = host - blocker - routed.solid
    aud = verify_virtual_ball_passability(carved, routed, host_shell_mesh=host, min_required_wall_mm=1.6)
    assert aud.passed, aud
    assert aud.collision_vol_mm3 == 0.0
    assert aud.min_remaining_wall_mm >= 1.8


def test_end_to_end_three_benchmark_rigs_fast(tmp_path: Path):
    """End-to-end verification of all 3 benchmark rigs (fast geometric + doc + .3mf plate_audit)."""
    summary = bench.run_all_benchmarks(tmp_path / "rigs", run_bambu_slicer=False, render_plate_audit_3d=False)
    for rname, r in summary["rigs"].items():
        assert r["enclosure_watertight_001"], f"{rname} enclosure not 0/0/1 watertight"
        assert r["all_parts_watertight_001"], f"{rname} companion part not watertight"
        assert r["max_keepout_overlap_mm3"] <= 1e-4, f"{rname} keepout overlap={r['max_keepout_overlap_mm3']}"
        assert r["all_virtual_ball_pass"], f"{rname} virtual-ball fail: {r['virtual_ball_audits']}"
        for vb in r["virtual_ball_audits"]:
            assert vb["min_bend_radius_mm"] >= 6.0, f"{rname}/{vb['conduit_name']} Rmin={vb['min_bend_radius_mm']}"
        assert r["micropython_bundle"]["within_bambu_limits"], f"{rname} micropython size limit fail"
        assert r["micropython_bundle"]["runtime_sim_passed"], f"{rname} micropython sim fail"
        assert r["diagram_validation"]["passed"], f"{rname} diagram validation fail"
        assert r["diagram_validation"]["wire_oob_count"] == 0, f"{rname} OOB wires in diagram"
        assert r["diagram_validation"]["all_modules_wired"], f"{rname} unwired module in diagram"
        assert r["plate_audit_passed"], f"{rname} plate_audit fail"
        assert r["mark_holes"] >= 17, f"{rname} Foundry Maker's Mark missing ({r['mark_holes']} holes)"


def test_kit_bom_auto_selection_zk006_zk004_zk003_and_embercore():
    # 1. App-only build -> ZK006
    d6 = MechatronicsProjectDoc(
        "CB_APP", "App Only", "cyberbrick",
        [ManifestModule("rx", "XA003_XA004", "RX"), ManifestModule("b", "PC003", "Bat"), ManifestModule("s", "PG002", "360")],
        [], [], remote_mode="ZK006",
    )
    assert compute_makers_supply_bom(d6)["primary_kit"] == "ZK006"

    # 2. Switch XA007 or PG001 -> auto-upgrades from ZK006 to ZK004
    d4 = MechatronicsProjectDoc(
        "CB_SW", "With Switch", "cyberbrick",
        [ManifestModule("rx", "XA003_XA004", "RX"), ManifestModule("b", "PC003", "Bat"), ManifestModule("sw", "XA007", "Switch")],
        [], [], remote_mode="ZK006",
    )
    assert compute_makers_supply_bom(d4)["primary_kit"] == "ZK004"

    # 3. Dual receiver -> auto-upgrades to ZK003 Ultimate
    d3 = MechatronicsProjectDoc(
        "CB_DUAL", "Dual RX", "cyberbrick",
        [ManifestModule("rx1", "XA003_XA004", "RX1"), ManifestModule("rx2", "XA003_XA004", "RX2")],
        [], [], remote_mode="ZK004",
    )
    assert compute_makers_supply_bom(d3)["primary_kit"] == "ZK003"

    # 4. EmberCore DIY BOM
    dec = MechatronicsProjectDoc(
        "EC_DIY", "EmberCore", "embercore",
        [ManifestModule("mcu", "ESP32_S3_DEV", "MCU"), ManifestModule("puck", "MH001_LAMP_PUCK", "Lamp")],
        [], [], remote_mode="EmberCore",
    )
    bom_ec = compute_makers_supply_bom(dec)
    assert bom_ec["primary_kit"] == "EmberCore_ESP32_DIY" and bom_ec["est_total_usd"] > 10.0


def test_multi_conduit_sequential_sdf_separation():
    """Route two crossing conduits sequentially and verify >= 1.8 mm wall separation between them."""
    host = mf.Manifold.cube([90.0, 90.0, 60.0], center=True).translate([0.0, 0.0, 30.0])
    sf = ConduitSpaceField(host, voxel_size_mm=2.0)

    c1 = route_conduit(
        ConduitSpec(
            name="x_run",
            start=PortEndpoint("a", "p1", (-36.0, 0.0, 30.0), (1.0, 0.0, 0.0)),
            end=PortEndpoint("b", "p2", (+36.0, 0.0, 30.0), (-1.0, 0.0, 0.0)),
            conduit_diameter_mm=7.0,
            connector_ball_diameter_mm=5.0,
            min_bend_radius_mm=6.0,
            min_wall_mm=2.0,
        ),
        host_shell=host,
        space_field=sf,
    )
    sf.add_carved_obstacle(c1.solid)

    c2 = route_conduit(
        ConduitSpec(
            name="y_cross",
            start=PortEndpoint("c", "p1", (0.0, -36.0, 30.0), (0.0, 1.0, 0.0)),
            end=PortEndpoint("d", "p2", (0.0, +36.0, 30.0), (0.0, -1.0, 0.0)),
            conduit_diameter_mm=7.0,
            connector_ball_diameter_mm=5.0,
            min_bend_radius_mm=6.0,
            min_wall_mm=2.0,
        ),
        host_shell=host,
        space_field=sf,
    )
    # Conduits MUST NOT intersect each other in 3D!
    assert (c1.solid ^ c2.solid).volume() <= 1e-4
    carved = host - c1.solid - c2.solid
    a1 = verify_virtual_ball_passability(carved, c1, host_shell_mesh=host, min_required_wall_mm=1.6)
    a2 = verify_virtual_ball_passability(carved, c2, host_shell_mesh=host, min_required_wall_mm=1.6)
    assert a1.passed and a2.passed
    assert a1.min_remaining_wall_mm >= 1.8 and a2.min_remaining_wall_mm >= 1.8
    assert c1.min_bend_radius_mm >= 6.0 and c2.min_bend_radius_mm >= 6.0


