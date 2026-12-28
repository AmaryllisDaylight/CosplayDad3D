#!/usr/bin/env python3
"""
Pytest Verification Suite for GrimDad Miniature Calibration Plates (`test_mini_calibration_plates.py`)
======================================================================================================
Verifies:
  1. Watertightness (`0/0/0/1`, single island, Z=0 grounded) across all 19 generated STLs.
  2. Plate 1: 6 support-tuning sculptures (`T30, T38, T45, N4, N5, N6`) covering `30/38/45 deg`
     tilts & `0.40/0.50/0.60 mm` sacrificial nubs with crisp raised plinth labels.
  3. Plate 2: Exact radial clearances (`0.08, 0.10, 0.12, 0.15, 0.18, 0.22 mm`) verified via
     `cosplaydad.cad.kinematic_stress` with `0.000 mm^3` interference + wrong-way anti-rotation
     rejection for both `1.2 mm` D-key and `1.5 mm` cross-key.
  4. Plate 3: Official `GrimDad_Wordmark_Silhouette_Black_2000w.png` deboss swatch on 12 real
     `32 mm` & `40 mm` magnetic base pucks (`6.2 x 2.2 mm` pockets), exact V-groove depths
     (`0.36, 0.44, 0.56 mm`), upright PEI-flip readability, and `0.2 mm` / `0.4 mm` nozzle survival.
  5. Zero `GD` monograms anywhere (including explicit negative-guard on `text_to_shapely("GD")`),
     zero third-party game names, zero VelvetCaliper bleed, MakerWorld Exclusive OFF.
  6. Dual-printer P2S (`0.20mm Standard @BBL P2S`) + A1 Mini (`0.20mm Standard @BBL A1M`) `.3mf`
     verification: linked filament-slot arrays preserved, `plate_audit` (`0` fails), and real
     Bambu Studio CLI (`bambu_slice_qa`, `0` floating warnings).
  7. Print-Back Calibration Scorecard (`CALIBRATION_SCORECARD.md` + JSON) round-trip resolution.
"""

from __future__ import annotations

import json
import re
import zipfile
from pathlib import Path

import pytest

from cosplaydad.cad import plate_audit
from cosplaydad.cad.bambu_slice_qa import audit_3mf_bambu_warnings
from cosplaydad.cad.mesh_qa import audit_stl_watertight

from labs.active.fb_s2_a3_mini_calibration_plates.benchmark_calibration import (
    FORBIDDEN_GD_MONOGRAM_RE,
    FORBIDDEN_IP_AND_FIREWALL_PATTERNS,
    STAGING_DIR,
)
from labs.active.fb_s2_a3_mini_calibration_plates.mini_calibration_forge import (
    LISTING_METADATA,
    MAGNET_POCKET_DIA_MM,
    PLATE2_CLEARANCES_MM,
    build_full_calibration_suite,
    build_keyed_joint_pair,
    compute_house_profile_from_scorecard,
    verify_pair_kinematic_clearance,
)
from labs.active.fb_s2_a3_mini_calibration_plates.vector_text import text_to_shapely

BUILD_DIR = STAGING_DIR / "build"
MANIFEST_PATH = BUILD_DIR / "calibration_build_manifest.json"


@pytest.fixture(scope="session")
def build_manifest() -> dict:
    if MANIFEST_PATH.is_file():
        return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    return build_full_calibration_suite(BUILD_DIR, render_3d_audits=False)


def test_vector_text_rejects_gd_monogram():
    with pytest.raises(ValueError, match="GD"):
        text_to_shapely("GD")
    poly = text_to_shapely("T38")
    assert not poly.is_empty and poly.area > 1.0


def test_all_19_stls_exist_and_watertight(build_manifest):
    stls = (
        [Path(r["stl_path"]) for r in build_manifest["plate1"]]
        + [Path(r["torso_stl"]) for r in build_manifest["plate2"]]
        + [Path(r["peg_stl"]) for r in build_manifest["plate2"]]
        + [Path(build_manifest["plate3"]["stl_path"])]
    )
    assert len(stls) == 19
    for sp in stls:
        assert sp.is_file(), f"Missing STL: {sp}"
        topo = audit_stl_watertight(sp)
        assert topo["is_closed_manifold"], f"Non-watertight STL {sp.name}: {topo}"
        assert topo["open_edges"] == 0
        assert topo["nonmanifold_edges"] == 0
        assert topo["degenerate_tris"] == 0
        assert topo["flipped_edges"] == 0


def test_plate1_support_matrix_specimens(build_manifest):
    p1 = build_manifest["plate1"]
    assert len(p1) == 6
    assert {r["code"] for r in p1} == {"T30", "T38", "T45", "N4", "N5", "N6"}
    assert {round(float(r["tilt_deg"]), 1) for r in p1} == {30.0, 38.0, 45.0}
    assert {round(float(r["nub_tip_mm"]), 2) for r in p1} == {0.40, 0.50, 0.60}
    for r in p1:
        assert len(r["sacrificial_nubs"]) == 4
        assert float(r["label_height_mm"]) >= 0.75
        assert set(r["features"]) >= {"hooded_chin_arch", "pleated_cape_hem", "outstretched_hand_weapon_blade"}


def test_plate2_exact_clearances_and_kinematic_zero_interference(build_manifest):
    p2 = build_manifest["plate2"]
    assert len(p2) == 6
    assert [r["label"] for r in p2] == ["08", "10", "12", "15", "18", "22"]
    for r, expected_c in zip(p2, PLATE2_CLEARANCES_MM):
        kin = r["kinematic"]
        assert kin["collision_free"], f"Collision detected on pair {r['label']}: {kin}"
        assert float(kin["total_interference_mm3"]) == 0.0
        assert abs(float(kin["measured_d_min_seated_mm"]) - expected_c) <= 0.010, (
            f"Pair {r['label']} clearance drift: measured={kin['measured_d_min_seated_mm']} vs {expected_c}"
        )
        assert kin["wrong_way_blocked"], f"Pair {r['label']} failed wrong-way anti-rotation rejection: {kin}"


def test_plate2_direct_parametric_spot_check():
    torso, peg, meta = build_keyed_joint_pair(0.12)
    kin = verify_pair_kinematic_clearance(torso, peg, meta, n_poses=21)
    assert kin["collision_free"]
    assert kin["total_interference_mm3"] == 0.0
    assert abs(kin["measured_d_min_seated_mm"] - 0.12) <= 0.008
    assert kin["wrong_way_blocked"]


def test_plate3_grimdad_deboss_swatch_and_magnets(build_manifest):
    p3 = build_manifest["plate3"]
    assert p3["uses_full_grimdad_wordmark_only"] is True
    assert p3["contains_gd_monogram"] is False
    assert Path(p3["wordmark_png_source"]).is_file()
    assert len(p3["cells"]) == 12
    assert {c["base_dia_mm"] for c in p3["cells"]} == {32.0, 40.0}
    assert {c["wordmark_width_mm"] for c in p3["cells"]} == {18.0, 22.0, 26.0, 32.0}
    assert {c["vgroove_depth_mm"] for c in p3["cells"]} == {0.36, 0.44, 0.56}
    # Fits comfortably inside A1 Mini 180x180 mm bed
    assert p3["dims_mm"][0] <= 168.0 and p3["dims_mm"][1] <= 168.0

    met = p3["metrology"]
    assert met["all_12_magnets_ok"], f"Magnet pocket check failed: {met}"
    assert met["max_magnet_dia_err_mm"] <= 0.12
    assert met["mean_depth_abs_err_mm"] <= 0.04
    assert met["mean_upright_corr"] >= 0.72, f"Underside wordmark orientation/readability too low: {met['mean_upright_corr']}"
    assert met["mean_02mm_survival_pct"] >= 75.0


@pytest.mark.parametrize("printer_key,expected_preset,expected_bed", [
    ("p2s", "0.20mm Standard @BBL P2S", "256x256"),
    ("a1m", "0.20mm Standard @BBL A1M", "180x180"),
])
def test_dual_3mf_presets_plate_audit_and_bambu_slice_qa(build_manifest, printer_key, expected_preset, expected_bed):
    audit = build_manifest[f"{printer_key}_audit"]
    tmf = Path(audit["file"])
    assert tmf.is_file()

    # Verify standard preset + exact linked filament-slot & nozzle-mode array preservation + thumbnails
    with zipfile.ZipFile(tmf, "r") as zf:
        names = set(zf.namelist())
        ps = json.loads(zf.read("Metadata/project_settings.config").decode("utf-8"))
    assert ps["print_settings_id"] == expected_preset
    assert expected_bed in (ps.get("printable_area") or [])
    n_slots = len(ps["filament_colour"])
    assert n_slots >= 1
    n_modes = len(ps["outer_wall_speed"]) if isinstance(ps.get("outer_wall_speed"), list) else 1
    for key in ("filament_settings_id", "filament_density", "filament_ids", "filament_type", "textured_plate_temp"):
        if isinstance(ps.get(key), list):
            assert len(ps[key]) == n_slots, f"Per-slot array length mismatch on {key}"
    for key in ("nozzle_temperature", "nozzle_temperature_initial_layer", "filament_max_volumetric_speed"):
        if isinstance(ps.get(key), list):
            assert len(ps[key]) == n_slots * n_modes, f"Per-(slot x mode) array length mismatch on {key}"
    # Confirm real standard Bambu outer wall speed (>= 180 mm/s) & machine accel (>= 10000 mm/s^2, never throttled!)
    ow_sp = float(ps["outer_wall_speed"][0] if isinstance(ps["outer_wall_speed"], list) else ps["outer_wall_speed"])
    assert ow_sp >= 180.0, f"Expected true 0.20mm Standard outer_wall_speed >= 180 mm/s, got {ow_sp}"
    mx_acc = float(ps["machine_max_acceleration_x"][0] if isinstance(ps["machine_max_acceleration_x"], list) else ps["machine_max_acceleration_x"])
    assert mx_acc >= 10000.0, f"Expected official machine_max_acceleration_x >= 10000 mm/s^2, got {mx_acc}"
    for i in (1, 2, 3):
        assert f"Metadata/plate_{i}.png" in names

    # Verify plate_audit passes with 0 failures and exact clickable object counts [6, 12, 1]
    pa = plate_audit.audit_3mf(tmf, render_3d=False, run_slicer_qa=False)
    assert pa["passed"], f"plate_audit failed on {tmf.name}: {pa['failures']}"
    assert [len(pl["objects"]) for pl in pa["plates"]] == [6, 12, 1]

    # Verify real Bambu Studio CLI zero-warning slice (with retries for concurrent multi-worker lock safety)
    bambu_qa = audit_3mf_bambu_warnings(tmf, plate=0, timeout=300, retries=3)
    assert bambu_qa["ok"], f"Bambu CLI slicer warnings on {tmf.name}: {bambu_qa}"
    assert bambu_qa["plates_checked"] == 3


def test_plate1_sacrificial_nub_geometry_and_z_clearance(build_manifest):
    for rec in build_manifest["plate1"]:
        nubs = rec["sacrificial_nubs"]
        assert len(nubs) == 4
        zones = {n["zone"] for n in nubs}
        assert zones == {"cape_hem_left", "cape_hem_right", "hand_underside", "blade_pommel"}
        for n in nubs:
            assert abs(float(n["tip_dia_mm"]) - float(rec["nub_tip_mm"])) < 1e-4
            # Every nub tip sits cleanly above the plinth top so tree supports reach it unimpeded
            assert float(n["tip_xyz_mm"][2]) >= 2.2


def test_dual_3mf_print_time_session_budget(build_manifest):
    p2s_max_plate = max(float(p["total_time_min"]) for p in build_manifest["p2s_audit"]["plates"])
    a1m_max_plate = max(float(p["total_time_min"]) for p in build_manifest["a1m_audit"]["plates"])
    assert p2s_max_plate <= 65.0, f"P2S slowest plate too slow ({p2s_max_plate:.1f} min)"
    assert a1m_max_plate <= 85.0, f"A1M slowest plate too slow ({a1m_max_plate:.1f} min)"


def test_ip_firewall_zero_gd_and_scorecard_roundtrip(build_manifest):
    # Listing metadata guardrails
    assert len(LISTING_METADATA["title"]) <= 50
    assert LISTING_METADATA["title"].endswith("| GrimDad")
    assert LISTING_METADATA["makerworld_exclusive"] is False
    assert len(LISTING_METADATA["tags"]) == 10
    assert "grimdad" in LISTING_METADATA["tags"]
    assert LISTING_METADATA["boost_title"] == "Boost Me"
    assert len(LISTING_METADATA["boost_message"]) <= 500

    # Scan scorecard MD, JSON, and both 3MFs for zero IP/firewall/GD violations
    md_p = Path(build_manifest["scorecard_md"])
    js_p = Path(build_manifest["scorecard_json"])
    assert md_p.is_file() and js_p.is_file()

    surfaces = [
        ("CALIBRATION_SCORECARD.md", md_p.read_text(encoding="utf-8")),
        ("calibration_scorecard.json", js_p.read_text(encoding="utf-8")),
        ("LISTING_METADATA", json.dumps(LISTING_METADATA)),
    ]
    for key in ("p2s_audit", "a1m_audit"):
        tmf = Path(build_manifest[key]["file"])
        with zipfile.ZipFile(tmf, "r") as zf:
            surfaces.append((f"{tmf.name}:3dmodel", zf.read("3D/3dmodel.model").decode("utf-8", errors="ignore")))
            surfaces.append((f"{tmf.name}:model_settings", zf.read("Metadata/model_settings.config").decode("utf-8", errors="ignore")))

    for name, txt in surfaces:
        for pat in FORBIDDEN_IP_AND_FIREWALL_PATTERNS:
            assert not re.search(pat, txt, flags=re.IGNORECASE), f"Forbidden pattern {pat} hit in {name}"
        assert not FORBIDDEN_GD_MONOGRAM_RE.search(txt), f"Forbidden standalone 'GD' monogram hit in {name}"

    # Verify Print-Back Calibration resolver round-trip
    sc = json.loads(js_p.read_text(encoding="utf-8"))
    sc["nozzle_mm"] = 0.2
    for obs in sc["plate_1_observations"]:
        obs["removal_time_min"] = 2.8 if obs["code"] == "T38" else 4.2
        obs["front_scar_score_0_to_5"] = 5 if obs["code"] == "T38" else 4
        obs["any_break"] = False
    for obs in sc["plate_2_observations"]:
        obs["fit_grade"] = "SNUG_CA" if obs["label"] == "12" else "SLIP"
    for obs in sc["plate_3_observations"]:
        obs["pei_legibility_0_to_5"] = 5 if obs["cell_id"] == "W22_D44" else 3
        obs["magnet_fit_ok"] = True
    house = compute_house_profile_from_scorecard(sc)
    assert house["tier_d_support_recipe"]["winning_specimen"] == "T38"
    assert house["split_kit_joint_recipe"]["winning_label"] == "12"
    assert house["grimdad_underside_deboss_recipe"]["winning_cell"] == "W22_D44"
    assert house["grimdad_underside_deboss_recipe"]["wordmark_mode"] == "full_grimdad_wordmark_only"
