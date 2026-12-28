"""Sprint 02 tests: kinematic sweeper, anisotropic stress solver, mech-LEGO primitives & coupon."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import manifold3d as mf
import numpy as np
import pytest

from cosplaydad.cad import kinematic_stress as ksl
from cosplaydad.cad.parts import mech_lego as ml


# ------------------------------------------------------------------------------------------
# Analyzer unit tests (analytic ground truth)
# ------------------------------------------------------------------------------------------
def test_classify_bands():
    assert ksl.classify_clearance(-1.0) == "COLLISION"
    assert ksl.classify_clearance(0.10) == "FUSE_RISK"
    assert ksl.classify_clearance(0.23) == "TIGHT_MARGINAL"
    assert ksl.classify_clearance(0.30) == "GOLDILOCKS"
    assert ksl.classify_clearance(0.50) == "LOOSE_MARGINAL"
    assert ksl.classify_clearance(0.80) == "SLOP_RISK"


def test_rectangle_section_properties_exact():
    pr = ksl.polygon_section_properties([np.array([[0, 0], [10, 0], [10, 4], [0, 4]], float)])
    assert pr["area"] == pytest.approx(40.0)
    assert pr["cx"] == pytest.approx(5.0) and pr["cy"] == pytest.approx(2.0)
    assert pr["Ixx"] == pytest.approx(10 * 4 ** 3 / 12.0)
    assert pr["Iyy"] == pytest.approx(4 * 10 ** 3 / 12.0)
    assert abs(pr["Ixy"]) < 1e-9
    Z, z_weak, _ = ksl.section_modulus_min(pr, [np.array([[0, 0], [10, 0], [10, 4], [0, 4]], float)], n_dirs=3600)
    zx, zy = 10 * 4 ** 2 / 6.0, 4 * 10 ** 2 / 6.0
    assert z_weak == pytest.approx(zx, rel=1e-6)
    # worst oblique load on a rectangle: 1/Z = sqrt(1/Zx^2 + 1/Zy^2)
    assert Z == pytest.approx(1.0 / math.sqrt(1 / zx ** 2 + 1 / zy ** 2), rel=1e-4)


def test_tube_slice_section_modulus_matches_closed_form():
    R, r = 13.0, 9.8
    tube = mf.Manifold.cylinder(30, R, R, 256) - mf.Manifold.cylinder(32, r, r, 256).translate([0, 0, -1])
    cs = [np.asarray(p, float) for p in tube.slice(15.0).to_polygons()]
    pr = ksl.polygon_section_properties(cs)
    assert pr["area"] == pytest.approx(math.pi * (R ** 2 - r ** 2), rel=2e-3)
    I = math.pi * (R ** 4 - r ** 4) / 4.0
    assert pr["Ixx"] == pytest.approx(I, rel=3e-3)
    Z, _, _ = ksl.section_modulus_min(pr, cs)
    assert Z == pytest.approx(I / R, rel=5e-3)


def test_tsai_hill_orientation_endpoints():
    assert ksl.tsai_hill_allowable(0.0) == pytest.approx(ksl.PLA_XY_YIELD_MPA)
    assert ksl.tsai_hill_allowable(90.0) == pytest.approx(ksl.PLA_Z_LAYER_MPA)
    assert ksl.PLA_Z_LAYER_MPA < ksl.tsai_hill_allowable(45.0) < ksl.PLA_XY_YIELD_MPA


def test_cantilever_root_stress_matches_beam_theory():
    beam = mf.Manifold.cube([100.0, 10.0, 4.0])  # lying flat, XY fibres
    case = ksl.StressCase(name="beam", axis=(1, 0, 0), root="min", tip_load_n=10.0, gravity_g=0.0,
                          tip_exclude_mm=0.0)
    r = ksl.solve_cantilever_stress(beam, case)
    first = r["profile"][0]
    M = 10.0 * (100.0 - first["s_mm"])
    zx, zy = 10 * 16 / 6.0, 4 * 100 / 6.0
    assert first["sigma_mpa"] == pytest.approx(M * math.sqrt(1 / zx ** 2 + 1 / zy ** 2), rel=2e-3)
    assert r["governing_mode"] == "XY_FIBRE" and r["phi_deg_from_bed"] == pytest.approx(0.0, abs=1e-6)
    upright = ksl.solve_cantilever_stress(beam.rotate([0, -90, 0]), ksl.StressCase(
        name="beam_up", axis=(0, 0, 1), root="min", tip_load_n=10.0, gravity_g=0.0, tip_exclude_mm=0.0))
    assert upright["governing_mode"] == "Z_LAYER_INTERLAYER"
    assert upright["min_sf"] < r["min_sf"] * 0.5  # Z-layer printing is >2x weaker


def test_reinforcement_suggestions_and_dowel_autoapply():
    rod = mf.Manifold.cylinder(120.0, 6.0, 6.0, 64)  # upright 12 mm rod -> Z-layer weak
    case = ksl.StressCase(name="rod", axis=(0, 0, 1), root="min", tip_load_n=40.0, lever_mm=100.0)
    r = ksl.solve_cantilever_stress(rod, case)
    sug = ksl.suggest_reinforcement(rod, case, r)
    kinds = {s["kind"] for s in sug["suggestions"]}
    assert {"reorient_flat", "internal_dowel_bore"} <= kinds
    assert all(s["gain"] > 1.0 for s in sug["suggestions"])
    d = [s for s in sug["suggestions"] if s["kind"] == "internal_dowel_bore"][0]["rod_d_mm"]
    m2, info = ksl.apply_dowel_reinforcement(rod, r, d)
    assert info["applied"] and m2.volume() < rod.volume()
    assert ksl.topology_report(m2, 1)["watertight_pass"]


def test_exact_gap_concentric_pin_and_bore():
    pin = mf.Manifold.cylinder(10, 2.0, 2.0, 128)
    sleeve = mf.Manifold.cylinder(10, 5.0, 5.0, 128) - mf.Manifold.cylinder(12, 2.3, 2.3, 128).translate([0, 0, -1])
    vol, gap = ksl.exact_pair_state(pin, sleeve, ksl.mat_identity(), ksl.mat_identity())
    assert vol == 0.0
    assert gap == pytest.approx(0.30, abs=0.003)


def test_sweep_detects_collision_and_witness():
    a = mf.Manifold.cube([10, 10, 10])
    b = mf.Manifold.cube([10, 10, 10]).translate([12, 0, 0])
    model = ksl.KinematicModel(name="slam", bodies={"a": a, "b": b},
                               pose_fn=lambda t: {"b": ksl.mat_translate(-4.0 * t, 0, 0)}, pairs=[("a", "b")])
    rep = ksl.sweep_kinematic_envelope(model, 21)
    assert rep["n_poses"] == 21
    assert not rep["collision_free"] and rep["pairs"][0]["max_interference_mm3"] > 1.0
    model2 = ksl.KinematicModel(name="near", bodies={"a": a, "b": b},
                                pose_fn=lambda t: {"b": ksl.mat_translate(-1.7 * t, 0, 0)}, pairs=[("a", "b")])
    rep2 = ksl.sweep_kinematic_envelope(model2, 21)
    pr = rep2["pairs"][0]
    assert rep2["collision_free"] and pr["d_min_mm"] == pytest.approx(0.30, abs=1e-3)
    assert pr["band"] == "GOLDILOCKS" and pr["worst_t"] == pytest.approx(1.0)
    assert pr["witness"]["point_a_mm"] is not None


def test_flex_solver_finds_minimum_deflection():
    block = mf.Manifold.cube([4, 4, 4]).translate([0, 0.2, 20])  # obstacle intruding at finger tip
    finger = mf.Manifold.cube([1.6, 4, 24]).translate([-1.7 - 0.3, 0.2, 0])  # tip 0.3 + 0.0 from obstacle face
    bump = mf.Manifold.cube([0.8, 4, 2]).translate([-0.4 - 0.3, 0.2, 21])
    f = finger + bump
    spec = ksl.FlexSpec(name="f", parent="p", against="o", pivot_local=(-1.2, 0, 0), axis_local=(0, -1, 0),
                        length_mm=22.0, thickness_mm=1.6, target_clearance_mm=0.3)
    dl, gap = ksl.solve_flex_deflection(spec, f, block, ksl.mat_identity(), ksl.mat_identity())
    assert dl > 0.2 and gap == pytest.approx(0.3, abs=0.015)
    assert ksl.flex_strain(22.0, 1.6, dl) < 0.02


def test_hinge_axis_inference_recovers_pip_hinge_axis():
    p = ml.HingeParams()
    prim = ml.pip_barrel_hinge(p)
    r = ksl.infer_hinge_rom(prim.model.bodies["leaf_A"], prim.model.bodies["leaf_B"], max_deg=200.0, step_deg=10.0)
    assert r["ok"] and r["axis_snapped"]
    assert abs(r["axis"][1]) == pytest.approx(1.0)  # pin runs along Y
    assert r["pivot_mm"][0] == pytest.approx(0.0, abs=0.08)
    assert r["pivot_mm"][2] == pytest.approx(p.knuckle_r - p.foot, abs=0.08)
    assert r["total_rom_deg"] >= 180.0


# ------------------------------------------------------------------------------------------
# Mech-LEGO primitives: watertight + 21-pose zero-collision + Goldilocks + strain
# ------------------------------------------------------------------------------------------
@pytest.fixture(scope="module")
def prims():
    return ml.build_all()


@pytest.fixture(scope="module")
def sweeps(prims):
    return {k: ksl.sweep_kinematic_envelope(p.model, 21, with_witness=False) for k, p in prims.items()}


@pytest.mark.parametrize("name", list(ml.PRIMITIVE_BUILDERS))
def test_primitive_watertight_expected_bodies(prims, name):
    p = prims[name]
    topo = ksl.topology_report(p.plate(), p.expected_bodies)
    assert topo["open_edges"] == 0 and topo["nonmanifold_edges"] == 0
    assert topo["bodies"] == p.expected_bodies, topo
    for m in p.print_parts:
        bb = m.bounding_box()
        assert bb[2] >= -1e-6 and bb[2] < 1e-3, f"{name}: print part not grounded at Z=0"
        assert bb[3] - bb[0] < 250 and bb[4] - bb[1] < 250 and bb[5] - bb[2] < 250


@pytest.mark.parametrize("name", list(ml.PRIMITIVE_BUILDERS))
def test_primitive_21_pose_zero_collision(sweeps, name):
    rep = sweeps[name]
    assert rep["n_poses"] >= 21
    assert rep["collision_free"], [(p["pair"], p["max_interference_mm3"]) for p in rep["pairs"]]
    for p in rep["pairs"]:
        assert max(p["interference_curve_mm3"]) <= ksl.COLLISION_TOL_MM3
        assert min(p["d_min_curve_mm"]) >= 0.0


@pytest.mark.parametrize("name", list(ml.PRIMITIVE_BUILDERS))
def test_primitive_flexures_never_bottom_out(sweeps, name):
    for f in sweeps[name]["flex"]:
        assert not f["bottomed_out"], f


def test_stress_solver_runs_on_every_primitive(prims):
    for name, p in prims.items():
        assert p.stress, name
        for member, case in p.stress:
            r = ksl.solve_cantilever_stress(member, case)
            assert r["ok"] and r["n_sections"] >= 3 and r["min_sf"] > 0
            assert r["weakest_neck"]["Zmin_mm3"] > 0


def test_twist_lock_and_bayonet_share_kernel(prims):
    a, b = prims["cam_lock_staff_coupler"], prims["bayonet_led_pod_lock"]
    assert a.params["n_lugs"] == 2 and b.params["n_lugs"] == 3
    assert a.params["rot_deg"] == b.params["rot_deg"] == 90.0


# ------------------------------------------------------------------------------------------
# Coupon
# ------------------------------------------------------------------------------------------
def test_tolerance_coupon(tmp_path):
    res = ml.build_tolerance_calibration_coupon(tmp_path / "coupon.stl")
    assert Path(res["stl"]).is_file()
    topo = res["topology"]
    assert topo["watertight_pass"] and topo["bodies"] == 7
    assert res["shield_holes"] >= 15, "COSPLAY / DAD 3D shield deboss missing"
    prim = res["primitive"]
    bb = prim.plate().bounding_box()
    assert bb[3] - bb[0] <= 110 and bb[4] - bb[1] <= 30 and bb[5] - bb[2] <= 5.0  # compact ~15 min coupon
    rep = ksl.sweep_kinematic_envelope(prim.model, 21, with_witness=False)
    assert rep["collision_free"]
    measured = sorted(p["d_min_mm"] for p in rep["pairs"])
    for want, got in zip(ml.COUPON_CLEARANCES_MM, measured):
        assert got == pytest.approx(want, abs=0.006)
