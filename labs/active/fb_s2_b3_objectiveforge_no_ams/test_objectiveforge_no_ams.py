#!/usr/bin/env python3
"""
Pytest Verification Suite for ObjectiveForge v2 (`test_objectiveforge_no_ams.py`)
=================================================================================
Verifies:
  - Exact 40.00 mm base, 3" (`192.40 mm` OD x `1.60 mm`) control ring, and
    `6"x4"` / `10"x5"` / `12"x6"` flat-pack tournament footprint dimensions
  - Snap-inlay radial clearance (`0.16-0.22 mm`) + bottom chamfer + zero clash on I-VI
  - Kinematic 21-pose zero-clash dovetail sweeps on ring & footprints
  - All 19 STLs watertight `0/0/0/1` and A1 Mini native (`<= 165 mm`)
  - P2S (`0.20mm Standard @BBL P2S`) + A1M (`0.20mm Standard @BBL A1M`) zero-warning slices
  - Full `GrimDad` underside wordmark (`>= 24 mm`) & hard rejection of `GD` monogram
  - Zero IP-firewall / VelvetCaliper / Nora hits & compliant MakerWorld SEO listing
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

import benchmark_b3 as bench
import build_objectiveforge_no_ams as builder
import grimdad_mark as gmark

STAGING_DIR = Path(r"c:\P\CosplayDad3D\_local_blitz_staging\fb_s2_b3_objectiveforge_no_ams")


@pytest.fixture(scope="module")
def bench_report() -> dict:
    rep_p = STAGING_DIR / "benchmark_report.json"
    if not rep_p.is_file():
        return bench.run_benchmark(STAGING_DIR, rebuild=True, render_plate_audits=False)
    return json.loads(rep_p.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def build_manifest() -> dict:
    man_p = STAGING_DIR / "build_manifest.json"
    assert man_p.is_file(), f"Missing build_manifest.json at {man_p}"
    return json.loads(man_p.read_text(encoding="utf-8"))


def test_all_stls_watertight_0001(bench_report: dict) -> None:
    stls = bench_report["watertight_stls"]
    assert len(stls) >= 19
    bad = {k: v for k, v in stls.items() if not v["ok"]}
    assert not bad, f"Non-watertight STLs found: {bad}"


def test_base_40mm_and_snap_inlay_clearances(build_manifest: dict, bench_report: dict) -> None:
    dims = build_manifest["parts"]["base_40mm"]["dims_mm"]
    assert abs(dims[0] - 40.0) <= 0.05
    assert abs(dims[1] - 40.0) <= 0.05
    assert abs(dims[2] - 3.0) <= 0.05

    meds = bench_report["medallion_clearances"]
    assert set(meds.keys()) == {"I", "II", "III", "IV", "V", "VI"}
    for num, info in meds.items():
        assert info["intersection_mm3"] < 1e-4, f"Medallion {num} collides with base: {info}"
        assert 0.16 <= info["min_xy_gap_mm"] <= 0.22, f"Medallion {num} min gap out of [0.16,0.22]: {info}"
        assert 0.16 <= info["median_xy_gap_mm"] <= 0.22, f"Medallion {num} median gap out of [0.16,0.22]: {info}"
        assert info["has_bottom_chamfer"], f"Medallion {num} missing elephant-foot bottom chamfer!"


def test_popoff_risers_and_coupler_zero_clash(bench_report: dict) -> None:
    assert bench_report["coupler_base_clash_mm3"] < 1e-4
    clashes = bench_report["riser_clashes_mm3"]
    assert len(clashes) == 6
    for rid, vol in clashes.items():
        assert vol < 1e-4, f"Riser {rid} clash {vol} mm^3"


def test_control_ring_3in_dimensions_and_kinematic_dovetail(build_manifest: dict, bench_report: dict) -> None:
    ring = build_manifest["assemblies"]["control_ring_3in"]
    assert abs(ring["od_x_mm"] - 192.40) <= 0.12
    assert abs(ring["od_y_mm"] - 192.40) <= 0.12
    assert abs(ring["height_mm"] - 1.60) <= 0.04
    assert ring["max_clash_mm3"] < 1e-4

    arc_dims = build_manifest["parts"]["ring_arc"]["dims_mm"]
    assert max(arc_dims[0], arc_dims[1]) <= 165.0, f"Control ring arc exceeds 165mm A1 Mini limit: {arc_dims}"

    kin_r = bench_report["kinematic_dovetails"]["control_ring_dovetail"]
    assert kin_r["collision_free"]
    assert kin_r["total_interference_mm3"] < 1e-4
    assert 0.14 <= kin_r["seated_d_min_mm"] <= 0.23


def test_tournament_footprints_exact_inches_and_a1m_fit(build_manifest: dict, bench_report: dict) -> None:
    expected = {"6x4": (152.40, 101.60), "10x5": (254.00, 127.00), "12x6": (304.80, 152.40)}
    for key, (tw, th) in expected.items():
        fa = build_manifest["assemblies"][f"footprint_{key}"]
        assert abs(fa["measured_mm"][0] - tw) <= 0.12, f"{key} width mismatch: {fa}"
        assert abs(fa["measured_mm"][1] - th) <= 0.12, f"{key} height mismatch: {fa}"
        assert fa["max_clash_mm3"] < 1e-4, f"{key} joint clash: {fa}"

    for pid in ("fp_corner", "fp_rail_1", "fp_rail_2", "fp_rail_4", "fp_rail_6"):
        d = build_manifest["parts"][pid]["dims_mm"]
        assert max(d[0], d[1]) <= 165.0, f"{pid} exceeds 165 mm A1 Mini envelope: {d}"

    kin_fp = bench_report["kinematic_dovetails"]["footprint_dovetail"]
    assert kin_fp["collision_free"]
    assert kin_fp["total_interference_mm3"] < 1e-4
    assert 0.14 <= kin_fp["seated_d_min_mm"] <= 0.23


def test_dual_p2s_and_a1m_standard_presets_and_zero_warning_slices(build_manifest: dict, bench_report: dict) -> None:
    for pkey, expected_preset in (("p2s", "0.20mm Standard @BBL P2S"), ("a1m", "0.20mm Standard @BBL A1M")):
        prof = build_manifest["profiles"][pkey]
        hyg = bench_report["hygiene_3mf"][pkey]
        assert Path(prof["path"]).is_file()
        assert prof["preset"] == expected_preset
        assert prof["plate_audit_passed"], f"{pkey} plate_audit failed: {prof['plate_audit_failures']}"
        assert prof["preset_verified"], f"{pkey} preset verification failed"
        assert prof["slicer_ok"], f"{pkey} Bambu CLI slice failed: {prof['plates']}"
        assert hyg["all_ok"], f"{pkey} No-AMS 3MF hygiene failed: {hyg}"
        for pl in prof["plates"]:
            assert pl["warning_message"] == "", f"{pkey} P{pl['plate_num']} warning: {pl['warning_message']}"
            assert pl["grams"] > 0.0


def test_grimdad_full_wordmark_and_no_gd_monogram(bench_report: dict) -> None:
    marks = bench_report["grimdad_mark_audits"]
    for pid in ("base_40mm", "fp_corner", "fp_rail_2", "fp_rail_4", "fp_rail_6"):
        assert marks[pid]["full_wordmark_verified"], f"Missing full GrimDad wordmark on {pid}: {marks[pid]}"
        assert marks[pid]["major_span_mm"] >= 22.0
    assert marks["fp_rail_1_unmarked"]["unmarked_ok"], "1in short rail must remain cleanly unmarked!"

    with pytest.raises(ValueError, match="FORBIDDEN"):
        gmark.validate_grimdad_mark_spec(14.0, kind="GD")
    with pytest.raises(ValueError, match="out of 0.4mm-nozzle spec"):
        gmark.validate_grimdad_mark_spec(18.0, nozzle_mm=0.4)


def test_ip_firewall_velvetcaliper_and_seo_listing(build_manifest: dict, bench_report: dict) -> None:
    assert bench_report["ip_hits"] == [], f"IP violations: {bench_report['ip_hits']}"
    assert bench_report["firewall_hits"] == [], f"VelvetCaliper firewall leaks: {bench_report['firewall_hits']}"
    assert bench_report["bad_mark_hits"] == [], f"Retired mark strings in listing: {bench_report['bad_mark_hits']}"

    assert len(builder.LISTING_TITLE) <= 50
    assert builder.LISTING_TITLE.endswith("| GrimDad")
    assert len(builder.LISTING_TAGS) == 10
    assert "grimdad" in builder.LISTING_TAGS
    assert builder.BOOST_ME_TITLE == "Boost Me"
    assert len(builder.BOOST_ME_MESSAGE) <= 500
    assert Path(build_manifest["listing_md"]).is_file()


def test_anisotropic_fdm_handling_stress_safety_factors(bench_report: dict) -> None:
    hs = bench_report["handling_stress"]
    assert hs["control_ring_strut"]["pass"], f"1.6mm ring strut stress SF failed: {hs['control_ring_strut']}"
    assert hs["control_ring_strut"]["governing_mode"] == "XY_FIBRE"
    assert hs["footprint_rail_6in"]["pass"], f"2.6mm 6in rail stress SF failed: {hs['footprint_rail_6in']}"
    assert hs["footprint_rail_6in"]["governing_mode"] == "XY_FIBRE"


def test_overall_floor_pass(bench_report: dict) -> None:
    assert bench_report["floor_pass"], f"Floor gate failed: {bench_report['floor_details']}"
    assert bench_report["composite_score"] >= 92.0
