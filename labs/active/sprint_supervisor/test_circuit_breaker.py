"""Unit tests for the machine-enforced diminishing-returns circuit breaker."""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

from labs.active.sprint_supervisor import circuit_breaker as cb


def test_converged_stop_and_monotonic_ratchet(tmp_path: Path) -> None:
    sdir = tmp_path / "s1"
    cb.init_sprint(sdir, "sprint_test")
    f1 = tmp_path / "v1.py"
    f1.write_text("# v1\n", encoding="utf-8")

    r0 = cb.record_round(sdir, "R0", 72.0, floor_pass=True, champion_files=[str(f1)])
    assert r0["entry"]["decision"] == "KEEP"
    assert r0["evaluation"]["verdict"] == "CONTINUE"

    # Regression must revert and preserve champion at 72.0
    r1 = cb.record_round(sdir, "R1", 68.0, floor_pass=True)
    assert r1["entry"]["decision"] == "REVERT"
    assert r1["evaluation"]["best_score"] == 72.0

    # Big jump to 91.5 -> KEEP, still CONTINUE because last gain >= 2.0
    r2 = cb.record_round(sdir, "R2", 91.5, floor_pass=True)
    assert r2["entry"]["decision"] == "KEEP"
    assert r2["evaluation"]["verdict"] == "CONTINUE"

    # Tiny polish +0.9 -> KEEP, triggers STOP_CONVERGED (>=90 and gain < 2.0)
    r3 = cb.record_round(sdir, "R3", 92.4, floor_pass=True)
    assert r3["entry"]["decision"] == "KEEP"
    assert r3["evaluation"]["verdict"] == "STOP_CONVERGED"
    assert r3["evaluation"]["should_stop"] is True


def test_diminishing_returns_requires_one_pivot_then_stops(tmp_path: Path) -> None:
    sdir = tmp_path / "s2"
    cb.init_sprint(sdir, "sprint_plateau")
    cb.record_round(sdir, "R0", 60.0, floor_pass=True)
    cb.record_round(sdir, "R1", 61.0, floor_pass=True)  # +1.0 (< 1.5)
    ev2 = cb.record_round(sdir, "R2", 61.4, floor_pass=True)["evaluation"]  # +0.4 (< 1.5)
    assert ev2["verdict"] == "PIVOT_REQUIRED"
    assert ev2["should_stop"] is False

    # Pivot also gains < 1.5 -> HARD STOP
    ev3 = cb.record_round(sdir, "R3", 62.1, floor_pass=True, is_pivot=True)["evaluation"]
    assert ev3["verdict"] == "STOP_DIMINISHING_RETURNS"
    assert ev3["should_stop"] is True


def test_thrash_and_early_blocked_and_done_sentinel(tmp_path: Path) -> None:
    sdir = tmp_path / "s3"
    cb.init_sprint(sdir, "sprint_thrash")
    cb.record_round(sdir, "R0", 55.0, floor_pass=True)
    cb.record_round(sdir, "R1", 0.0, floor_pass=False, error_sig="SLICER_FLOAT_ERR")
    cb.record_round(sdir, "R2", 0.0, floor_pass=False, error_sig="SLICER_FLOAT_ERR")
    ev = cb.record_round(sdir, "R3", 0.0, floor_pass=False, error_sig="SLICER_FLOAT_ERR")["evaluation"]
    assert ev["verdict"] == "STOP_THRASH"
    assert ev["best_score"] == 55.0

    done_p = cb.write_done(sdir, "sprint_thrash", ev["verdict"], "Stopped on thrash", tests_passed=5, tests_failed=0)
    done = json.loads(done_p.read_text(encoding="utf-8"))
    assert done["best_score"] == 55.0
    assert done["status"] == "STOP_THRASH"

    # Early blocked before R0
    sdir2 = tmp_path / "s4"
    cb.init_sprint(sdir2, "sprint_early")
    cb.record_round(sdir2, "R0a", 0.0, floor_pass=False, error_sig="ERR1")
    cb.record_round(sdir2, "R0b", 0.0, floor_pass=False, error_sig="ERR2")
    ev_early = cb.record_round(sdir2, "R0c", 0.0, floor_pass=False, error_sig="ERR3")["evaluation"]
    assert ev_early["verdict"] == "STOP_EARLY_BLOCKED"

    # Wall clock timeout
    sdir3 = tmp_path / "s5"
    cb.init_sprint(sdir3, "sprint_time", {"max_wall_hours": 1.0})
    meta_p = sdir3 / "sprint_meta.json"
    meta = json.loads(meta_p.read_text(encoding="utf-8"))
    meta["started_at"] = (dt.datetime.now() - dt.timedelta(hours=1.5)).isoformat(timespec="seconds")
    meta_p.write_text(json.dumps(meta), encoding="utf-8")
    cb.record_round(sdir3, "R0", 70.0, floor_pass=True)
    assert cb.evaluate(sdir3)["verdict"] == "STOP_BUDGET_CAP"
