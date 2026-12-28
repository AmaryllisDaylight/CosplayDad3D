#!/usr/bin/env python3
"""
Round Benchmark Runner for `seo_sprint_02_pwa_ssr`
==================================================
Compiles real `pwa_public/` into staging preview, runs pytest + `seo_html_validator`,
optionally executes the Node.js live hydration verification harness, and records
the round via `circuit_breaker.record_round(...)`.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

WS_ROOT = Path(r"c:\P\CosplayDad3D")
SPRINT_CODE = WS_ROOT / "labs" / "active" / "seo_sprint_02_pwa_ssr"
SPRINT_STAGING = WS_ROOT / "_local_blitz_staging" / "seo_sprint_02_pwa_ssr"
PREVIEW_DIR = SPRINT_STAGING / "preview_pwa"
PWA_SRC = WS_ROOT / "pwa_public"

sys.path.insert(0, str(WS_ROOT))
sys.path.insert(0, str(WS_ROOT / "labs" / "active" / "sprint_supervisor"))

import circuit_breaker  # noqa: E402
from labs.active.seo_sprint_02_pwa_ssr.pwa_seo_compiler import DEFAULT_SITE_ORIGIN, compile_pwa_seo  # noqa: E402
from labs.active.seo_sprint_02_pwa_ssr.seo_html_validator import validate_compiled_pwa  # noqa: E402


def run_live_hydration_harness() -> bool:
    harness = SPRINT_CODE / "hydration_smoke.mjs"
    if not harness.is_file():
        return False
    proc = subprocess.run(
        ["node", str(harness), str(PWA_SRC), str(PREVIEW_DIR)],
        capture_output=True,
        text=True,
        timeout=30,
    )
    if proc.returncode != 0:
        print("Hydration harness stderr:", proc.stderr, file=sys.stderr)
        return False
    return True


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", required=True)
    ap.add_argument("--hypothesis", default="")
    ap.add_argument("--notes", default="")
    ap.add_argument("--pivot", action="store_true")
    args = ap.parse_args()

    circuit_breaker.heartbeat(SPRINT_STAGING, f"round_{args.round}_compile", "Compiling preview_pwa")
    compile_pwa_seo(PWA_SRC, PREVIEW_DIR, site_origin=DEFAULT_SITE_ORIGIN)

    circuit_breaker.heartbeat(SPRINT_STAGING, f"round_{args.round}_pytest", "Running pytest suite")
    pt = subprocess.run(
        [sys.executable, "-m", "pytest", str(SPRINT_CODE), "-q"],
        capture_output=True,
        text=True,
    )
    pytest_ok = pt.returncode == 0
    print(pt.stdout)
    if pt.stderr:
        print(pt.stderr, file=sys.stderr)

    js_ok = run_live_hydration_harness()
    rep = validate_compiled_pwa(PWA_SRC, PREVIEW_DIR, DEFAULT_SITE_ORIGIN, js_hydration_verified=js_ok)

    floor_pass = bool(pytest_ok and rep.floor_pass)
    error_sig = ""
    if not pytest_ok:
        error_sig = "pytest_failed"
    elif not rep.floor_pass:
        error_sig = "|".join(rep.floor_failures[:2])

    champ_files = [
        str(p)
        for p in sorted(SPRINT_CODE.glob("*"))
        if p.is_file() and p.suffix in (".py", ".mjs", ".md")
    ]

    report_out = SPRINT_STAGING / f"validation_{args.round}.json"
    report_out.write_text(json.dumps(rep.to_dict(), indent=2), encoding="utf-8")

    rec = circuit_breaker.record_round(
        SPRINT_STAGING,
        args.round,
        rep.composite_score,
        floor_pass,
        floor_details={"pytest_ok": pytest_ok, "floor_failures": rep.floor_failures, "js_hydration_ok": js_ok},
        metrics={
            "sub_scores": rep.sub_scores,
            "stats": rep.stats,
            "passed_checks": sum(1 for c in rep.checks if c.passed),
            "total_checks": len(rep.checks),
            "failed_check_ids": [c.check_id for c in rep.checks if not c.passed],
        },
        error_sig=error_sig,
        is_pivot=args.pivot,
        hypothesis=args.hypothesis,
        notes=args.notes,
        champion_files=champ_files,
    )
    print(json.dumps({"validation": rep.to_dict(), "circuit_breaker": rec}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
