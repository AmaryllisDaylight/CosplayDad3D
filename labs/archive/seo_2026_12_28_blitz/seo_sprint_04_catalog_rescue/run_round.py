#!/usr/bin/env python3
"""Run one sprint round: pytest + objective benchmark + circuit_breaker.record_round."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
STAGING = REPO / "_local_blitz_staging" / "seo_sprint_04_catalog_rescue"

sys.path.insert(0, str(REPO / "labs" / "active" / "sprint_supervisor"))
sys.path.insert(0, str(HERE))

import benchmark_catalog_rescue as bench  # noqa: E402
import circuit_breaker as cb  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", required=True)
    ap.add_argument("--hypothesis", default="")
    ap.add_argument("--notes", default="")
    ap.add_argument("--pivot", action="store_true")
    args = ap.parse_args()

    cb.heartbeat(STAGING, f"round_{args.round}_start", f"Running pytest + benchmark for {args.round}")
    p = subprocess.run(
        [sys.executable, "-m", "pytest", str(HERE), "-q", "--tb=short"],
        capture_output=True,
        text=True,
        cwd=str(REPO),
    )
    pytest_ok = p.returncode == 0
    bm = bench.run_benchmark()
    floor_pass = pytest_ok and bool(bm["floor_pass"])
    err_sig = ""
    if not pytest_ok:
        failed_lines = [ln.strip() for ln in p.stdout.splitlines() if ln.startswith("FAILED ")]
        err_sig = f"pytest_fail:{len(failed_lines)}:" + ",".join(ln.split("::")[-1].split()[0] for ln in failed_lines[:5])
    elif not bm["floor_pass"]:
        bad_floors = [k for k, v in bm["floors"].items() if not v]
        err_sig = "floor_fail:" + ",".join(bad_floors)

    champ_files = [
        str(HERE / "catalog_seo_rescuer.py"),
        str(HERE / "keyword_bank.json"),
        str(HERE / "rescue_briefs.json"),
        str(HERE / "benchmark_catalog_rescue.py"),
        str(HERE / "test_catalog_seo_rescuer.py"),
    ]
    rec = cb.record_round(
        STAGING,
        args.round,
        bm["score"],
        floor_pass,
        floor_details={"pytest_ok": pytest_ok, **bm["floors"]},
        metrics={"weighted": bm["weighted"], "components": bm["components"], "details": bm["details"]},
        error_sig=err_sig,
        is_pivot=args.pivot,
        hypothesis=args.hypothesis,
        notes=args.notes,
        champion_files=champ_files,
    )
    out = {
        "round": args.round,
        "pytest_ok": pytest_ok,
        "pytest_tail": p.stdout.splitlines()[-5:] if p.stdout else p.stderr.splitlines()[-5:],
        "score": bm["score"],
        "weighted": bm["weighted"],
        "floor_pass": floor_pass,
        "failed_floors": [k for k, v in bm["floors"].items() if not v],
        "verdict": rec["evaluation"]["verdict"],
        "reason": rec["evaluation"]["reason"],
        "best_score": rec["evaluation"]["best_score"],
        "details": bm["details"],
    }
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
