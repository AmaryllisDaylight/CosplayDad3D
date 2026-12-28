#!/usr/bin/env python3
"""
Pytest Verification Suite for `fb_s2_b4_geared_mini_paint_handle`
=================================================================
Tests real generated artifacts & live CAD geometry for:
  1. All 8 unique STLs watertight (`0/0/0/1`), grounded at Z=0, low overhang, clean surface
  2. 25, 28, 32, 40, 50 mm beveled + round miniature base clamping geometry & undercut lift lock
  3. 21-pose kinematic travel-envelope sweep (`0.000 mm^3` clash, Goldilocks clearances, detent strain < 2%)
  4. Anisotropic Z-layer torsional & cantilever strength (`SF >= 2.0`)
  5. 140 x 100 mm 6-zone drybrush texture palette (`surface_craft_v2` survival, distinctness, dock fit)
  6. P2S (`256 mm`) + A1 Mini (`180 mm`) `.3mf` `plate_audit` + Bambu CLI 0-warning slices + linked arrays
  7. Full `GrimDad` gothic wordmark deboss (`26 mm` handle, `36 mm` palette), `0` `GD`/`CD3D` marks
  8. GrimDad 375+-token IP firewall + VelvetCaliper firewall (`0` hits) + MakerWorld SEO compliance
  9. Blender OPTIX 4-panel studio proof sheet rendered & optically verified
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

_THIS_DIR = str(Path(__file__).resolve().parent)
if _THIS_DIR not in sys.path:
    sys.path.insert(0, _THIS_DIR)

from benchmark_b4 import STAGING_DIR, run_full_benchmark
from build_grimdad_paint_handle import LISTING_TAGS, LISTING_TITLE, SPEC, ZONE_NAMES, gmm

REPORT_PATH = STAGING_DIR / "benchmark_report.json"


@pytest.fixture(scope="session")
def bench_report() -> dict:
    if REPORT_PATH.is_file():
        return json.loads(REPORT_PATH.read_text(encoding="utf-8"))
    return run_full_benchmark(STAGING_DIR, render_samples=32)


def test_all_eight_stls_watertight_and_support_free(bench_report: dict) -> None:
    stl_qa = bench_report["stl_qa"]
    assert len(stl_qa) == 8
    for part_id, qa in stl_qa.items():
        assert Path(qa["stl"]).is_file(), f"Missing STL: {part_id}"
        assert qa["watertight"] is True, f"{part_id} not watertight!"
        assert qa["open_edges"] == 0, f"{part_id} has open edges: {qa['open_edges']}"
        assert qa["nonmanifold_edges"] == 0, f"{part_id} has nonmanifold edges"
        assert qa["islands"] == 1, f"{part_id} has {qa['islands']} islands (expected 1)"
        assert abs(qa["min_z_mm"]) <= 0.05, f"{part_id} floating at z={qa['min_z_mm']}"
        assert qa["z0_area_mm2"] >= 80.0, f"{part_id} tiny bed contact: {qa['z0_area_mm2']} mm2"
        assert qa["overhang_52_pct"] <= 5.0, f"{part_id} overhang > 5%: {qa['overhang_52_pct']}%"


def test_handle_and_palette_exact_target_dimensions(bench_report: dict) -> None:
    assert abs(SPEC.belly_radius * 2.0 - 42.0) <= 0.5
    assert abs(SPEC.grip_height - 82.0) <= 0.5
    dock_dims = bench_report["stl_qa"]["07a_Palette_Dock_Frame"]["dims_mm"]
    assert abs(dock_dims[0] - 140.0) <= 0.3, f"Palette length {dock_dims[0]} != 140 mm"
    assert abs(dock_dims[1] - 100.0) <= 0.3, f"Palette width {dock_dims[1]} != 100 mm"


def test_kinematic_21_pose_zero_collision_and_detent_strain(bench_report: dict) -> None:
    kin = bench_report["kinematic_sweep"]
    assert kin["n_poses"] >= 21
    assert kin["collision_free"] is True, f"Kinematic clash detected: {kin['pairs_summary']}"
    assert kin["total_interference_mm3"] <= 1e-4
    for p in kin["pairs_summary"]:
        assert p["max_interference_mm3"] <= 1e-4, f"Pair {p['pair']} collided: {p}"
        assert p["d_min_mm"] >= 0.18, f"Pair {p['pair']} fuse risk: d_min={p['d_min_mm']}"
    assert len(kin["flex"]) == 2
    for f in kin["flex"]:
        assert f["strain_pass"] is True, f"Flex {f['name']} strain {f['peak_strain_pct']}% >= 2.0%"
        assert f["bottomed_out"] is False


def test_dummy_base_clamping_25_to_50mm_and_dock_fit(bench_report: dict) -> None:
    cl = bench_report["base_clamping"]
    assert cl["d_min_mm"] <= 24.5
    assert cl["d_max_mm"] >= 52.0
    assert cl["range_ok"] is True
    assert cl["all_clamps_ok"] is True, f"Base clamp failure: {cl['sizes']}"
    for sz in ("25mm_beveled", "28mm_beveled", "32mm_beveled", "40mm_beveled", "50mm_beveled", "25mm_straight", "50mm_straight"):
        assert cl["sizes"][sz]["pass"] is True, f"Failed clamp check on {sz}: {cl['sizes'][sz]}"
        assert cl["sizes"][sz]["undercut_lift_lock"] is True, f"{sz} not captured by undercut lip"
    assert cl["bridge_clears_50mm_mini"] is True
    assert cl["dock_fit_ok"] is True


def test_anisotropic_z_layer_twist_torque_and_bending_strength(bench_report: dict) -> None:
    st = bench_report["anisotropic_strength"]
    assert st["handle_torsion_sf"] >= 2.0, f"Torsion SF too low: {st['handle_torsion_sf']}"
    assert st["handle_bending_sf"] >= 2.0, f"Handle bending SF too low: {st['handle_bending_sf']}"
    assert st["jaw_pin_zlayer_sf"] >= 2.0, f"Jaw pin Z-layer SF too low: {st['jaw_pin_zlayer_sf']}"
    assert st["bridge_xy_bending_sf"] >= 2.0, f"Finger bridge SF too low: {st['bridge_xy_bending_sf']}"
    assert st["all_sf_pass"] is True


def test_drybrush_6zone_palette_surface_craft_survival(bench_report: dict) -> None:
    ps = bench_report["palette_summary"]
    assert len(ps["zones"]) == 6
    assert ps["max_pairwise_correlation"] < 0.50, f"Zones too similar: max_corr={ps['max_pairwise_correlation']}"
    for zname in ZONE_NAMES:
        zr = ps["zones"][zname]
        assert zr["watertight"] is True
        assert zr["morph_survival_04mm"] >= 0.72, f"Zone {zname} 0.4mm nozzle survival too low: {zr['morph_survival_04mm']}"
        assert 0.60 <= zr["relief_span_mm"] <= 2.50, f"Zone {zname} relief span out of range: {zr['relief_span_mm']}"
        assert zr["ov50_flat_pct"] <= 1.5, f"Zone {zname} overhang too high: {zr['ov50_flat_pct']}%"


def test_dual_p2s_and_a1m_3mfs_pass_plate_audit_and_bambu_slicer(bench_report: dict) -> None:
    for key, expected_preset in [
        ("slicer_p2s", "0.20mm Standard @BBL P2S"),
        ("slicer_a1m", "0.20mm Standard @BBL A1M"),
    ]:
        sr = bench_report[key]
        assert Path(sr["path_3mf"]).is_file()
        assert sr["plate_audit_pass"] is True, f"{key} plate_audit failed: {sr['plate_audit_failures']}"
        assert sr["preset_ok"] is True, f"{key} preset mismatch: {sr['arrays']}"
        assert sr["slicer_ok"] is True, f"{key} Bambu CLI slicer failed: {sr['plates']}"
        assert sr["arrays"]["print_settings_id"] == expected_preset
        assert sr["arrays"]["enable_support"] == "0"
        assert sr["arrays"]["linked_arrays_ok"] is True
        assert sr["arrays"]["has_plate_thumbnails"] is True
        for pl in sr["plates"]:
            assert pl["passed"] is True, f"{key} plate failed: {pl}"
            assert pl["warning_message"] == "", f"{key} warning: {pl['warning_message']}"


def test_grimdad_full_wordmark_policy_and_zero_gd_marks(bench_report: dict) -> None:
    ms = bench_report["mark_ip_seo"]
    assert ms["mark_kind_ok"] is True
    assert ms["no_gd_or_cd3d"] is True
    assert ms["handle_mark_holes"] >= 5
    assert ms["palette_mark_holes"] >= 5
    assert ms["handle_mark_survival_pct"] >= 97.0
    assert ms["palette_mark_survival_pct"] >= 97.0
    # Verify policy actively rejects GD & CD3D if sibling A1 mark engine is loaded
    if gmm is not None:
        with pytest.raises(ValueError):
            gmm.validate_grimdad_mark_policy(kind="gd", width_mm=26.0, nozzle_mm=0.4)
        with pytest.raises(ValueError):
            gmm.validate_grimdad_mark_policy(kind="cd3d", width_mm=26.0, nozzle_mm=0.4)


def test_ip_firewall_velvetcaliper_and_seo_compliance(bench_report: dict) -> None:
    ms = bench_report["mark_ip_seo"]
    assert ms["ip_block_hits"] == 0, f"IP BLOCK hits: {ms['ip_hits_sample']}"
    assert ms["ip_review_hits"] == 0, f"IP REVIEW hits: {ms['ip_hits_sample']}"
    assert ms["velvetcaliper_leaks"] == [], f"VelvetCaliper leaks: {ms['velvetcaliper_leaks']}"
    assert ms["ip_clean"] is True
    assert len(LISTING_TITLE) <= 50
    assert len(LISTING_TAGS) == 10 and "grimdad" in LISTING_TAGS
    for k, v in ms["seo"].items():
        if k.endswith("_ok"):
            assert v is True, f"SEO check {k} failed!"


def test_blender_optix_proof_sheet_rendered_and_sharp(bench_report: dict) -> None:
    pv = bench_report["proof_sheet_visual"]
    assert pv["exists"] is True
    assert pv["pass"] is True, f"Proof sheet optical check failed: {pv}"
    assert (STAGING_DIR / "GrimDad_PaintHandle_Studio_ProofSheet.png").is_file()
