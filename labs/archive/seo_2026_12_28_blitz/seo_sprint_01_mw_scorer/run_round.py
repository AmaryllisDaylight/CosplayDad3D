#!/usr/bin/env python3
"""Run one sprint round: pytest + benchmark -> composite S -> circuit_breaker.record_round."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent
REPO_ROOT = LAB_DIR.parents[2]
STAGING = REPO_ROOT / "_local_blitz_staging" / "seo_sprint_01_mw_scorer"
sys.path.insert(0, str(LAB_DIR))
sys.path.insert(0, str(REPO_ROOT / "labs" / "active" / "sprint_supervisor"))

import circuit_breaker as cb  # noqa: E402

CHAMPION_FILES = [
    str(LAB_DIR / n)
    for n in ("mw_seo_engine.py", "seo_audit_plugin.py", "seo_fixtures.py", "benchmark_mw_seo.py",
              "test_mw_seo_engine.py", "run_round.py")
]


def run_pytest() -> dict:
    p = subprocess.run([sys.executable, "-m", "pytest", str(LAB_DIR), "-q", "-p", "no:cacheprovider"],
                       capture_output=True, text=True, cwd=str(REPO_ROOT))
    tail = (p.stdout or "")[-3000:]
    passed = int(m.group(1)) if (m := re.search(r"(\d+) passed", tail)) else 0
    failed = int(m.group(1)) if (m := re.search(r"(\d+) failed", tail)) else 0
    errors = int(m.group(1)) if (m := re.search(r"(\d+) error", tail)) else 0
    return {"returncode": p.returncode, "passed": passed, "failed": failed, "errors": errors, "tail": tail[-1500:]}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", required=True)
    ap.add_argument("--hypothesis", default="")
    ap.add_argument("--notes", default="")
    ap.add_argument("--pivot", action="store_true")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()

    cb.heartbeat(STAGING, f"round_{a.round}", "running pytest")
    pt = run_pytest()
    cb.heartbeat(STAGING, f"round_{a.round}", f"pytest passed={pt['passed']} failed={pt['failed']}; running benchmark")
    import benchmark_mw_seo as bm

    r = bm.run_benchmark(write_outputs=True)
    tests_green = pt["returncode"] == 0 and pt["failed"] == 0 and pt["errors"] == 0 and pt["passed"] > 0
    floor = {
        "pytest_green": tests_green,
        "pytest_passed": pt["passed"],
        "pytest_failed": pt["failed"] + pt["errors"],
        "drive_unchanged": bool(r["drive_unchanged"]),
        "gold_zero_fp_fail": bool(r["gold_zero_fp"]),
    }
    floor_pass = all(v for k, v in floor.items() if isinstance(v, bool))
    metrics = {k: r[k] for k in ("S", "adversarial_recall", "gold_rate", "live_component", "dropin_score", "live_count")}
    metrics.update({
        "raw_recall": r["adversarial"]["raw_recall"],
        "specificity": r["adversarial"]["specificity"],
        "adv_fixtures": r["adversarial"]["fixtures"],
        "auc": r["live_summary"]["auc_gold_vs_weak"],
        "margin_rate": r["live_summary"]["margin_separation_rate"],
        "rewrite_validity": r["live_summary"]["rewrite_validity_rate"],
        "per_listing_ms": r["dropin"]["per_listing_ms"],
    })
    print(json.dumps({"floor": floor, "metrics": metrics}, indent=2))
    if not tests_green:
        print(pt["tail"])
    if a.dry:
        return 0
    err = "" if floor_pass else ("pytest_failed" if not tests_green else "floor_gate_failed")
    out = cb.record_round(STAGING, a.round, r["S"], floor_pass, floor_details=floor, metrics=metrics, error_sig=err,
                          is_pivot=a.pivot, hypothesis=a.hypothesis, notes=a.notes, champion_files=CHAMPION_FILES)
    ev = out["evaluation"]
    print(json.dumps({"decision": out["entry"]["decision"], "delta": out["entry"]["delta"], "verdict": ev["verdict"],
                      "reason": ev["reason"], "best": ev["best_score"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
