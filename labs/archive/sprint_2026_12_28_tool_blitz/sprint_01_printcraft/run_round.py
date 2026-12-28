#!/usr/bin/env python3
"""
Round runner: pytest (sprint dir) + real benchmark harness -> composite S + floor_pass ->
`circuit_breaker.record_round(...)` with champion snapshots. Prints the verdict JSON.

    python labs/active/sprint_01_printcraft/run_round.py --round R0 --hypothesis "baseline"
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from sprint_supervisor import circuit_breaker as cb  # noqa: E402
from sprint_01_printcraft import benchmark_printcraft as bp  # noqa: E402

STAGING = Path(r"c:\P\CosplayDad3D\_local_blitz_staging\sprint_01_printcraft")


def run_pytest() -> dict:
    cb.heartbeat(STAGING, "pytest", "running sprint pytest")
    proc = subprocess.run([sys.executable, "-m", "pytest", str(HERE), "-q", "-p", "no:cacheprovider"],
                          capture_output=True, text=True, timeout=3600)
    tail = (proc.stdout or "")[-3000:]
    passed = sum(int(x) for x in re.findall(r"(\d+) passed", tail))
    failed = sum(int(x) for x in re.findall(r"(\d+) failed", tail)) + sum(int(x) for x in re.findall(r"(\d+) error", tail))
    return {"rc": proc.returncode, "passed": passed, "failed": failed, "tail": tail[-1500:]}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", required=True)
    ap.add_argument("--hypothesis", default="")
    ap.add_argument("--notes", default="")
    ap.add_argument("--pivot", action="store_true")
    ap.add_argument("--top-k", type=int, default=2)
    ap.add_argument("--skip-pytest", action="store_true")
    ap.add_argument("--no-record", action="store_true")
    ap.add_argument("--from-summary", action="store_true", help="Re-use bench/<round>/benchmark_summary.json + pytest_result.json")
    ap.add_argument("--champion-dir", default="", help="Snapshot dir holding the exact code that produced this round")
    a = ap.parse_args()

    sum_p = STAGING / "bench" / a.round / "benchmark_summary.json"
    pt_p = STAGING / "bench" / a.round / "pytest_result.json"
    if a.from_summary:
        summ = json.loads(sum_p.read_text(encoding="utf-8"))
        pt = json.loads(pt_p.read_text(encoding="utf-8"))
    else:
        pt = {"rc": 0, "passed": 0, "failed": 0, "tail": "skipped"} if a.skip_pytest else run_pytest()
        print(f"[round {a.round}] pytest rc={pt['rc']} passed={pt['passed']} failed={pt['failed']}", flush=True)
        summ = bp.run_benchmark(a.round, top_k=a.top_k)
        pt_p.write_text(json.dumps(pt), encoding="utf-8")
    pytest_ok = pt["rc"] == 0 and pt["failed"] == 0 and (pt["passed"] > 0 or a.skip_pytest)
    floor_pass = bool(pytest_ok and summ["floor_geom_pass"])
    err_bits = []
    if not pytest_ok:
        err_bits.append(f"pytest_failed={pt['failed']}")
    if summ["floor"]["stl_3mf"]["bad_stl"]:
        err_bits.append(f"bad_stl={len(summ['floor']['stl_3mf']['bad_stl'])}")
    if summ["floor"]["stl_3mf"]["bad_3mf"]:
        err_bits.append(f"bad_3mf={len(summ['floor']['stl_3mf']['bad_3mf'])}")
    if summ["floor"]["errors"]:
        err_bits.append("bench_errors=" + ",".join(sorted(summ["floor"]["errors"])))
    error_sig = ";".join(err_bits)
    metrics = {"components": summ["components"], "per_bench": summ["per_bench"], "pytest": {k: pt[k] for k in ("passed", "failed")},
               "wall_s": summ["wall_s"]}
    floor_details = {"pytest_ok": pytest_ok, **summ["floor"]["stl_3mf"], "errors": summ["floor"]["errors"]}
    print(json.dumps({"S": summ["S"], "components": summ["components"], "floor_pass": floor_pass, "error_sig": error_sig}, indent=2), flush=True)
    if a.no_record:
        return 0
    src_dir = Path(a.champion_dir) if a.champion_dir else HERE
    champ = [str(p) for p in sorted(src_dir.glob("*.py"))]
    res = cb.record_round(STAGING, a.round, summ["S"], floor_pass, floor_details=floor_details, metrics=metrics,
                          error_sig=error_sig, is_pivot=a.pivot, hypothesis=a.hypothesis, notes=a.notes, champion_files=champ)
    print(json.dumps({"decision": res["entry"]["decision"], "delta": res["entry"]["delta"], **{k: res["evaluation"][k] for k in ("verdict", "reason", "best_score", "best_round", "rounds_completed", "elapsed_min")}}, indent=2))
    if not pytest_ok:
        print(pt["tail"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
