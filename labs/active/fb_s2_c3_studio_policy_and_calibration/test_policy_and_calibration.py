#!/usr/bin/env python3
"""
Unit & Integration Tests for Pack C3: `studio_policy` + `printback_calibration`
===============================================================================
Strictly fenced: uses only read-only repo inspection and `tmp_path` fixtures.
Never modifies Google Drive or any canonical package file.
"""

from __future__ import annotations

import copy
import datetime as dt
import json
import random
import sys
from pathlib import Path

import pytest
import yaml

SPRINT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SPRINT_DIR.parents[2]
if str(SPRINT_DIR) not in sys.path:
    sys.path.insert(0, str(SPRINT_DIR))
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import printback_calibration as pcal  # noqa: E402
import studio_policy as sp  # noqa: E402


# ---------------------------------------------------------------------------
# Studio Policy Schema & Runtime Enforcement Tests
# ---------------------------------------------------------------------------


def test_policy_yaml_loads_and_roundtrips():
    pol = sp.load_policy()
    raw = yaml.safe_load(sp.DEFAULT_POLICY_PATH.read_text(encoding="utf-8"))
    assert pol.makerworld.exclusive_allowed is False
    assert pol.makerworld.title_max_chars == 50
    assert pol.makerworld.exact_tag_count == 10
    assert pol.makerworld.boost_title_locked == "Boost Me"
    assert pol.makerworld.boost_message_max_chars == 500
    assert "0.20mm Standard @BBL P2S" in pol.presets.allowed_standard
    assert "0.20mm Standard @BBL A1M" in pol.presets.allowed_standard
    assert pol.maker_marks.cosplaydad3d.allowed_mark == "COSPLAY / DAD 3D"
    assert "CD3D" in pol.maker_marks.cosplaydad3d.banned_marks
    assert pol.maker_marks.grimdad.allowed_mark == "GrimDad"
    assert "GD" in pol.maker_marks.grimdad.banned_marks
    assert pol.grimdad.lockup.height_frac_target == pytest.approx(0.088)
    assert pol.grimdad.lockup.blue_only is True
    assert pol.grimdad.lockup.orange_allowed is False
    assert pol.covers.web_size_px == (2400, 1800)
    assert pol.covers.app_size_px == (1800, 2400)
    assert pol.covers.instagram_size_px == (1440, 1920)
    assert pol.ports.command_center == 5055
    assert pol.ports.forge_studio == 5056
    assert pol.ports.gem_image_studio == 5050

    dumped = yaml.safe_load(sp.dump_policy_yaml(pol))
    assert dumped == raw
    assert sp.validate_policy_dict(dumped) == pol
    assert sp.validate_policy_dict(json.loads(sp.dump_policy_json(pol))) == pol


@pytest.mark.parametrize(
    "mutator",
    [
        lambda d: d["makerworld"].__setitem__("exclusive_allowed", True),
        lambda d: d["makerworld"].__setitem__("title_max_chars", 55),
        lambda d: d["makerworld"].__setitem__("exact_tag_count", 12),
        lambda d: d["makerworld"].__setitem__("boost_title_locked", "Custom Boost"),
        lambda d: d["makerworld"].__setitem__("boost_message_max_chars", 700),
        lambda d: d["maker_marks"]["cosplaydad3d"].__setitem__("banned_marks", ["other"]),
        lambda d: d["maker_marks"]["grimdad"].__setitem__("banned_marks", ["other"]),
        lambda d: d["grimdad"]["lockup"].__setitem__("orange_allowed", True),
        lambda d: d["grimdad"]["lockup"].__setitem__("height_frac_target", 0.12),
        lambda d: d["grimdad"].__setitem__("banned_third_party_game_names", ["warhammer"]),
        lambda d: d["covers"].__setitem__("web_size_px", [1920, 1080]),
        lambda d: d["ports"].__setitem__("forge_studio", 9999),
        lambda d: d.__setitem__("unexpected_extra_root", {}),
    ],
)
def test_policy_rejects_invalid_mutations(mutator):
    raw = yaml.safe_load(sp.DEFAULT_POLICY_PATH.read_text(encoding="utf-8"))
    mutated = copy.deepcopy(raw)
    mutator(mutated)
    with pytest.raises(sp.PolicyValidationError):
        sp.validate_policy_dict(mutated)


def test_runtime_policy_validators():
    pol = sp.load_policy()
    assert sp.validate_title("Gothic Ruin Scatter 28-32mm | GrimDad", is_grimdad=True, policy=pol) == []
    assert sp.validate_title("Warhammer 40k Ruin 28mm | GrimDad", is_grimdad=True, policy=pol)
    assert sp.validate_title("Trench Crusade Bunker 32mm | GrimDad", is_grimdad=True, policy=pol)
    assert sp.validate_title("MORK BORG Shrine 28mm | GrimDad", is_grimdad=True, policy=pol)
    assert sp.validate_title("Gothic Ruin 28mm by GrimDad", is_grimdad=True, policy=pol)

    good_tags = [
        "tabletop terrain", "scatter terrain", "28mm terrain", "32mm terrain",
        "gothic ruin", "no supports", "a1 mini", "wargaming", "grimdark", "grimdad",
    ]
    assert sp.validate_tags(good_tags, is_grimdad=True, policy=pol) == []
    assert sp.validate_tags(good_tags[:9], is_grimdad=True, policy=pol)
    assert sp.validate_tags(good_tags[:-1] + ["opr"], is_grimdad=True, policy=pol)

    assert sp.validate_boost("Boost Me", "Free Tabletop Kit!\nSupports A1 Mini.", policy=pol) == []
    assert sp.validate_boost("My Custom Boost", "Hello", policy=pol)
    assert sp.validate_boost("Boost Me", "A" * 501, policy=pol)

    assert sp.validate_preset("0.20mm Standard @BBL P2S", policy=pol) == []
    assert sp.validate_preset("0.20mm Standard @BBL A1M", policy=pol) == []
    assert sp.validate_preset("0.08mm Extra Fine @BBL A1M", allow_mini_02mm=True, policy=pol) == []
    assert sp.validate_preset("0.16mm Optimal @BBL P2S", policy=pol)
    assert sp.validate_preset("0.12mm High Quality @BBL P2S", policy=pol)

    assert sp.validate_maker_mark("cosplaydad3d", "COSPLAY / DAD 3D", 25.0, policy=pol) == []
    assert sp.validate_maker_mark("cosplaydad3d", "CD3D", 16.0, policy=pol)
    assert sp.validate_maker_mark("cosplaydad3d", "COSPLAY / DAD 3D", 18.0, policy=pol)
    assert sp.validate_maker_mark("grimdad", "GrimDad", 32.0, nozzle_mm=0.4, policy=pol) == []
    assert sp.validate_maker_mark("grimdad", "GrimDad", 19.5, nozzle_mm=0.2, policy=pol) == []
    assert sp.validate_maker_mark("grimdad", "GD", 15.0, nozzle_mm=0.4, policy=pol)
    assert sp.validate_maker_mark("grimdad", "GrimDad", 14.0, nozzle_mm=0.2, policy=pol)

    assert sp.check_firewall_text("Follow VelvetCaliper on Cults3D (MW_104)!", policy=pol)
    assert sp.check_firewall_text("Printed on Bambu P2S in PLA Matte Black.", policy=pol) == []
    assert sp.is_velvetcaliper_code("MW_105_Blue_Archive", policy=pol) is True
    assert sp.is_velvetcaliper_code("MW_502_Gothic_Ruin", policy=pol) is False


def test_live_repo_drift_audit_detects_real_drifts_readonly():
    pol = sp.load_policy()
    rep = sp.audit_repo_policy_drift(REPO_ROOT, pol)
    assert len(rep.files_scanned) == 12
    assert not rep.files_missing
    rule_ids = {f.rule_id for f in rep.findings}
    # Real verified drifts currently present in live repo (pre-Wave-B):
    assert "drift_pack3mf_rejected_preset" in rule_ids
    assert "drift_primed_builder_tag_cap" in rule_ids
    assert "drift_maker_mark_min_width_guard" in rule_ids
    assert "drift_audit_v2_terrain_ip_redlist" in rule_ids
    # Real verified compliant items in live repo:
    assert "drift_forge_port_ok" in rep.checks_passed
    assert "drift_command_center_port_ok" in rep.checks_passed
    assert "drift_gem_studio_port_ok" in rep.checks_passed
    assert "grimdad_lockup.height_frac_target" in rep.checks_passed
    assert "grimdad_lockup.blue_only_rgb" in rep.checks_passed
    md = rep.to_markdown()
    assert "Repo Policy Drift Audit" in md


# ---------------------------------------------------------------------------
# Printback Calibration Tests
# ---------------------------------------------------------------------------


def test_calibration_cold_start_priors_and_clamping():
    eng = pcal.PrintbackCalibrationEngine()
    c_silk = eng.get_calibrated_clearance(0.20, printer="p2s", material="PLA Silk", joint_type="dovetail")
    c_matte = eng.get_calibrated_clearance(0.20, printer="p2s", material="PLA Matte", joint_type="dovetail")
    c_petg = eng.get_calibrated_clearance(0.20, printer="p2s", material="PETG", joint_type="dovetail")
    assert c_silk > 0.20
    assert c_matte < 0.20
    assert c_petg > 0.20

    assert pcal.get_calibrated_clearance(0.20, printer="p2s", material="PLA Silk", joint_type="dovetail") == c_silk
    assert pcal.get_calibrated_print_time(4.0, printer="p2s") == pytest.approx(4.0)
    assert pcal.get_calibrated_grams(100.0, printer="p2s") == pytest.approx(100.0)

    # Hard clamping on extreme inputs
    assert pcal.get_calibrated_clearance(0.01, printer="p2s", material="PLA Matte", joint_type="dovetail") >= 0.12
    assert pcal.get_calibrated_clearance(2.00, printer="p2s", material="PLA Silk", joint_type="dovetail") <= 0.45

    # dfam clearance profile covers all studio joints
    prof = pcal.dfam_clearance_profile(printer="p2s", material="PLA Silk", nozzle_mm=0.4)
    for jt in ("dovetail", "press_fit", "slip_fit", "snap_fit", "peg", "thread", "hinge_pip", "magnet_pocket", "lid"):
        assert jt in prof
        assert 0.06 <= prof[jt] <= 0.60


def test_calibration_huber_outlier_resistance():
    rng = random.Random(123)
    t0 = dt.datetime(2026, 12, 1, 9, 0, 0)
    rows = []
    for i in range(25):
        outlier = i in (2, 7, 13, 18, 22)
        rows.append(
            {
                "timestamp": (t0 + dt.timedelta(days=i)).isoformat(timespec="seconds"),
                "printer_id": "p2s_1",
                "nozzle_mm": 0.4,
                "material": "PLA Silk",
                "est_hours": 2.0,
                "actual_hours": 2.0 * (9.0 if outlier and i % 2 == 0 else 0.15 if outlier else rng.gauss(1.12, 0.02)),
                "est_grams": 100.0,
                "actual_grams": 100.0 * (4.5 if outlier and i % 2 == 0 else 0.2 if outlier else rng.gauss(1.06, 0.015)),
                "fit_note": (
                    "PLA Silk dovetail +0.90mm tight"
                    if (outlier and i % 2 == 0)
                    else "PLA Silk dovetail -0.80mm loose"
                    if outlier
                    else f"PLA Silk dovetail +{abs(rng.gauss(0.06, 0.006)):.3f}mm tight"
                ),
                "success": True,
            }
        )
    eng = pcal.PrintbackCalibrationEngine().fit(rows)
    b = eng.get_bucket("p2s", 0.4, "PLA Silk")
    assert abs(b.time_multiplier - 1.12) <= 0.03
    assert abs(b.grams_multiplier - 1.06) <= 0.025
    assert abs(b.clearance_offset_mm - 0.06) <= 0.012


def test_calibration_ewma_regime_shift_adaptation():
    t0 = dt.datetime(2026, 9, 1, 8, 0, 0)
    rows = []
    for i in range(20):
        rows.append(
            {
                "timestamp": (t0 + dt.timedelta(days=3 * i)).isoformat(timespec="seconds"),
                "printer_id": "p2s",
                "nozzle_mm": 0.4,
                "material": "PLA Silk",
                "est_hours": 4.0,
                "actual_hours": 4.0 * 1.24,
                "est_grams": 100.0,
                "actual_grams": 100.0,
                "fit_note": "PLA Silk dovetail +0.020mm tight",
                "success": True,
            }
        )
    for i in range(10):
        rows.append(
            {
                "timestamp": (t0 + dt.timedelta(days=70 + 2 * i)).isoformat(timespec="seconds"),
                "printer_id": "p2s",
                "nozzle_mm": 0.4,
                "material": "PLA Silk",
                "est_hours": 4.0,
                "actual_hours": 4.0 * 0.94,
                "est_grams": 100.0,
                "actual_grams": 100.0,
                "fit_note": "PLA Silk dovetail +0.085mm tight",
                "success": True,
            }
        )
    eng = pcal.PrintbackCalibrationEngine().fit(rows)
    b = eng.get_bucket("p2s", 0.4, "PLA Silk")
    assert abs(b.time_multiplier - 0.94) <= 0.04
    assert abs(b.clearance_offset_mm - 0.085) <= 0.015


def test_calibration_empirical_overhang_and_min_wall_learning():
    prior = pcal.PrintbackCalibrationEngine().get_bucket("p2s", 0.4, "PETG")
    rows = [
        {
            "timestamp": "2026-12-20T10:00:00",
            "printer_id": "p2s",
            "nozzle_mm": 0.4,
            "material": "PETG",
            "fit_note": "PETG 48 deg overhang drooped; 0.90mm wall cracked",
            "success": False,
        },
        {
            "timestamp": "2026-12-21T10:00:00",
            "printer_id": "p2s",
            "nozzle_mm": 0.4,
            "material": "PETG",
            "overhang_tested_deg": 40.0,
            "overhang_passed": True,
            "min_wall_tested_mm": 1.40,
            "min_wall_passed": True,
            "success": True,
        },
    ]
    eng = pcal.PrintbackCalibrationEngine().fit(rows)
    after = eng.get_bucket("p2s", 0.4, "PETG")
    assert after.overhang_safe_deg < prior.overhang_safe_deg
    assert 35.0 <= after.overhang_safe_deg <= 45.0
    assert after.min_wall_mm > prior.min_wall_mm
    assert after.min_wall_mm >= 1.30


def test_disjoint_eb_no_double_counting_on_single_sample():
    """Verify leave-one-bucket-out parent priors never double-count a single observation."""
    eng = pcal.PrintbackCalibrationEngine().fit(
        [
            {
                "timestamp": "2026-12-22T10:00:00",
                "printer_id": "p2s",
                "nozzle_mm": 0.4,
                "material": "PLA Basic",
                "est_hours": 2.0,
                "actual_hours": 3.0,  # 1.50x single noisy print
                "est_grams": 100.0,
                "actual_grams": 140.0,
                "clearance_delta_mm": 0.15,
                "joint_type": "dovetail",
                "success": True,
            }
        ]
    )
    b = eng.get_bucket("p2s", 0.4, "PLA Basic")
    # Single sample must move < 50% of distance from prior (exact Bayes: 1/(2.5+1) = 28.6%)
    assert 1.05 < b.time_multiplier < 1.25
    assert 1.05 < b.grams_multiplier < 1.20
    assert 0.02 < b.clearance_offset_mm < 0.075
    detail = eng.get_calibrated_clearance_detail(0.20, "p2s", "PLA Basic", "dovetail")
    assert 0.21 < detail.calibrated_mm < 0.275


def test_stage1_scheduler_adapter_end_to_end(tmp_path: Path):
    from cosplaydad.ops.scheduler import (
        CalibrationSummary,
        IdlePrinterScheduler,
        PrintCandidate,
        QueueSnapshot,
        SchedulerStateStore,
    )

    store = SchedulerStateStore(state_dir=tmp_path)
    t0 = dt.datetime(2026, 12, 15, 10, 0, 0)
    for i in range(6):
        store.mark_started(f"MW_60{i}", "p2s", est_hours=2.0, est_grams=60.0, material="PLA Silk", now=t0 + dt.timedelta(days=i))
        store.mark_done(
            f"MW_60{i}",
            printer_id="p2s",
            est_hours=2.0,
            actual_hours=2.3,
            est_grams=60.0,
            actual_grams=65.0,
            material="PLA Silk",
            fit_note="Silk PLA dovetail +0.06mm tight",
            now=t0 + dt.timedelta(days=i, hours=2, minutes=18),
        )

    adapter = pcal.CalibratedStateStoreAdapter(store)
    summary = adapter.rebuild_calibration_summary()
    assert isinstance(summary, CalibrationSummary)
    assert summary.method == "hierarchical_eb_ewma_huber_v1"
    assert summary.sample_count == 6
    assert summary.global_time_ratio > 1.05

    cand = PrintCandidate(
        model_id="MW_699_Test_Ruin",
        code="MW_699",
        title="Test Ruin 28-32mm | GrimDad",
        stage="needs_print",
        series_band="tabletop_terrain",
        roi_score=90.0,
        tmf_path="test.3mf",
        est_hours=3.0,
        est_grams=100.0,
        filaments=["PLA Silk Gold"],
        material_family="PLA",
        max_obj_dims_mm=(100.0, 100.0, 80.0),
        plate_footprint_mm=(100.0, 100.0, 80.0),
    )
    sched = IdlePrinterScheduler(QueueSnapshot(candidates=[cand], fast_wins=[]), state_store=adapter)
    rec = sched.recommend_next(window="daytime", printer_id="p2s", now=t0 + dt.timedelta(days=10))
    assert len(rec["recommendations"]) == 1
    top = rec["recommendations"][0]
    assert top["job_hours"] > 3.10
    assert top["est_grams"] > 103.0
    assert top["clearance_advisories"]


def test_cross_printer_independence_and_determinism():
    """H2S time ratio must not be biased upward by unrelated slow P2S runs, and fit() must be deterministic."""
    t0 = dt.datetime(2026, 12, 1, 8, 0, 0)
    rows = []
    for i in range(12):
        rows.append(
            {
                "timestamp": (t0 + dt.timedelta(days=i)).isoformat(timespec="seconds"),
                "printer_id": "p2s_1",
                "nozzle_mm": 0.4,
                "material": "PLA Silk",
                "est_hours": 3.0,
                "actual_hours": 3.75,  # 1.25x slow P2S
                "est_grams": 100.0,
                "actual_grams": 110.0,
                "success": True,
            }
        )
    for i in range(8):
        rows.append(
            {
                "timestamp": (t0 + dt.timedelta(days=i)).isoformat(timespec="seconds"),
                "printer_id": "h2s",
                "nozzle_mm": 0.4,
                "material": "PLA Basic",
                "est_hours": 3.0,
                "actual_hours": 2.85,  # 0.95x fast H2S
                "est_grams": 100.0,
                "actual_grams": 101.0,
                "success": True,
            }
        )
    e1 = pcal.PrintbackCalibrationEngine().fit(rows)
    e2 = pcal.PrintbackCalibrationEngine().fit(rows)
    b_h2s_1 = e1.get_bucket("h2s", 0.4, "PLA Basic")
    b_h2s_2 = e2.get_bucket("h2s", 0.4, "PLA Basic")
    assert b_h2s_1 == b_h2s_2
    assert 0.93 <= b_h2s_1.time_multiplier <= 0.98


def test_joint_subbucket_differentiation():
    """Different joint types on the same printer+material learn distinct calibrated clearances."""
    t0 = dt.datetime(2026, 12, 10, 9, 0, 0)
    rows = []
    for i in range(8):
        rows.append(
            {
                "timestamp": (t0 + dt.timedelta(days=i)).isoformat(timespec="seconds"),
                "printer_id": "p2s",
                "nozzle_mm": 0.4,
                "material": "PLA Basic",
                "fit_note": "PLA Basic thread +0.080mm tight",
                "success": True,
            }
        )
        rows.append(
            {
                "timestamp": (t0 + dt.timedelta(days=i)).isoformat(timespec="seconds"),
                "printer_id": "p2s",
                "nozzle_mm": 0.4,
                "material": "PLA Basic",
                "fit_note": "PLA Basic press_fit -0.020mm loose",
                "success": True,
            }
        )
    eng = pcal.PrintbackCalibrationEngine().fit(rows)
    c_thread = eng.get_calibrated_clearance(0.25, "p2s", "PLA Basic", "thread")
    c_press = eng.get_calibrated_clearance(0.25, "p2s", "PLA Basic", "press_fit")
    assert c_thread > 0.30
    assert c_press < 0.25
    assert c_thread - c_press > 0.06


def test_cli_entrypoints_execute_cleanly(tmp_path: Path):
    import subprocess

    r_pol = subprocess.run(
        [sys.executable, str(SPRINT_DIR / "studio_policy.py"), "--audit-drift", "--markdown"],
        capture_output=True,
        text=True,
        timeout=15,
    )
    assert r_pol.returncode == 0
    assert "Repo Policy Drift Audit" in r_pol.stdout

    fb = tmp_path / "print_feedback.jsonl"
    fb.write_text(
        json.dumps(
            {
                "timestamp": "2026-12-27T12:00:00",
                "printer_id": "p2s",
                "nozzle_mm": 0.4,
                "material": "PLA Silk",
                "est_hours": 2.0,
                "actual_hours": 2.2,
                "fit_note": "PLA Silk dovetail +0.05mm tight",
                "success": True,
            }
        )
        + "\n",
        encoding="utf-8",
    )
    r_cal = subprocess.run(
        [sys.executable, str(SPRINT_DIR / "printback_calibration.py"), "--feedback", str(fb), "--json"],
        capture_output=True,
        text=True,
        timeout=15,
    )
    assert r_cal.returncode == 0
    parsed = json.loads(r_cal.stdout)
    assert parsed["printer"] == "p2s"
    assert parsed["dovetail"] > 0.20
