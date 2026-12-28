#!/usr/bin/env python3
"""
End-to-End Pinterest & Social SEO Sprint Benchmark (`benchmark_pins.py`)
========================================================================
Runs one complete benchmark round (`R0`, `R1`, ...):
  1. Generates all 12 `1000x1500` Pinterest pins + compact `1600px` 3x4 contact sheet.
  2. Generates `pinterest_upload_pack.csv`, `PINTEREST_LAUNCH_KIT.md`, and
     `REDDIT_GOOGLE_SEO_PLAYBOOK.md`.
  3. Runs automated optical QA (`audit_pin_image`) and copy/URL/UTM/IP/firewall/privacy QA.
  4. Computes the objective composite score `S` (0-100):
       S = 30 * pin_optical_contrast_and_framing_score
         + 25 * gemini_blind_contact_sheet_visual_polish
         + 25 * url_utm_ip_and_firewall_compliance
         + 20 * csv_and_reddit_playbook_completeness
  5. Writes `benchmark_{round}.json` and optionally records the round to `circuit_breaker.py`
     (only after Gemini visually inspects the contact sheet and passes `--visual-score`).
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from dataclasses import asdict
from pathlib import Path
from typing import Any, Dict, List

SPRINT_DIR = Path(__file__).resolve().parent
STAGING_DIR = Path(r"c:\P\CosplayDad3D\_local_blitz_staging\seo_sprint_05_pinterest_social")
SUPERVISOR_DIR = SPRINT_DIR.parent / "sprint_supervisor"
if str(SPRINT_DIR) not in sys.path:
    sys.path.insert(0, str(SPRINT_DIR))
if str(SUPERVISOR_DIR) not in sys.path:
    sys.path.insert(0, str(SUPERVISOR_DIR))

import circuit_breaker
from pinterest_pin_factory import generate_all_pins
from social_seo_copygen import generate_all_social_assets


CHAMPION_CODE_FILES = [
    str(SPRINT_DIR / "pin_catalog.py"),
    str(SPRINT_DIR / "pinterest_pin_factory.py"),
    str(SPRINT_DIR / "social_seo_copygen.py"),
    str(SPRINT_DIR / "benchmark_pins.py"),
    str(SPRINT_DIR / "test_pinterest_social.py"),
]


def run_pytest_gate() -> Dict[str, Any]:
    """Run pytest strictly on this sprint's folder and return pass/fail counts."""
    res = subprocess.run(
        [sys.executable, "-m", "pytest", str(SPRINT_DIR), "-q"],
        capture_output=True,
        text=True,
        cwd=str(SPRINT_DIR.parent.parent.parent),
    )
    out = (res.stdout or "") + "\n" + (res.stderr or "")
    passed = 0
    failed = 0
    import re
    mp = re.search(r"(\d+)\s+passed", out)
    mf = re.search(r"(\d+)\s+failed", out)
    me = re.search(r"(\d+)\s+error", out)
    if mp:
        passed = int(mp.group(1))
    if mf:
        failed += int(mf.group(1))
    if me:
        failed += int(me.group(1))
    return {
        "returncode": res.returncode,
        "passed": passed,
        "failed": failed,
        "ok": res.returncode == 0 and passed > 0 and failed == 0,
        "output": out.strip()[-2000:],
    }


def run_round(
    round_id: str,
    staging_dir: Path = STAGING_DIR,
    visual_score: float | None = None,
    visual_notes: str = "",
    record: bool = False,
    is_pivot: bool = False,
    hypothesis: str = "",
    skip_generate: bool = False,
) -> Dict[str, Any]:
    """Generate/audit assets for `round_id`, compute composite `S`, and optionally record to circuit breaker."""
    staging_dir = Path(staging_dir)
    staging_dir.mkdir(parents=True, exist_ok=True)
    circuit_breaker.heartbeat(staging_dir, f"{round_id}_start", f"Starting benchmark {round_id}")

    bench_path = staging_dir / f"benchmark_{round_id}.json"

    if skip_generate and bench_path.is_file():
        payload = json.loads(bench_path.read_text(encoding="utf-8"))
        optical_avg = float(payload["subscores"]["pin_optical_contrast_and_framing_score"])
        compliance_score = float(payload["subscores"]["url_utm_ip_and_firewall_compliance"])
        completeness_score = float(payload["subscores"]["csv_and_reddit_playbook_completeness"])
        optical_floor = bool(payload["floor_details"]["optical_floor"])
        copy_floor = bool(payload["floor_details"]["copy_floor"])
        sheet_path = Path(payload["contact_sheet"])
        audits_dicts = payload["pin_audits"]
        copy_rep_dict = payload["copy_compliance"]
    else:
        circuit_breaker.heartbeat(staging_dir, f"{round_id}_pins", "Rendering 12 Pinterest pins + contact sheet")
        audits, sheet_path = generate_all_pins(staging_dir, round_label=round_id)

        circuit_breaker.heartbeat(staging_dir, f"{round_id}_copy", "Generating CSV, Launch Kit & Reddit Playbook")
        csv_p, kit_p, red_p, copy_rep = generate_all_social_assets(staging_dir)

        optical_avg = round(sum(a.optical_score for a in audits) / max(1, len(audits)), 4)
        optical_floor = all(
            a.exact_size_ok and a.contrast_pass and a.thumb120_pass and a.framing_pass and a.brand_pass
            for a in audits
        )
        compliance_score = copy_rep.compliance_score
        completeness_score = copy_rep.completeness_score
        copy_floor = copy_rep.floor_pass
        audits_dicts = [asdict(a) for a in audits]
        copy_rep_dict = asdict(copy_rep)

    # Write preliminary benchmark JSON BEFORE pytest so test_pinterest_social.py reads this round's fresh telemetry!
    vis_inspected = visual_score is not None
    vis_val = round(float(visual_score), 4) if visual_score is not None else 0.0
    vis_val = max(0.0, min(1.0, vis_val))

    composite_s = round(
        30.0 * optical_avg
        + 25.0 * vis_val
        + 25.0 * compliance_score
        + 20.0 * completeness_score,
        3,
    )

    pre_payload: Dict[str, Any] = {
        "round_id": round_id,
        "contact_sheet": str(sheet_path),
        "composite_score": composite_s,
        "floor_pass": False,
        "floor_details": {
            "pytest_pass": False,
            "tests_passed": 0,
            "tests_failed": 0,
            "optical_floor": optical_floor,
            "copy_floor": copy_floor,
            "contact_sheet_inspected": vis_inspected,
        },
        "subscores": {
            "pin_optical_contrast_and_framing_score": optical_avg,
            "gemini_blind_contact_sheet_visual_polish": vis_val,
            "url_utm_ip_and_firewall_compliance": compliance_score,
            "csv_and_reddit_playbook_completeness": completeness_score,
        },
        "weighted_points": {
            "optical_30": round(30.0 * optical_avg, 2),
            "visual_25": round(25.0 * vis_val, 2),
            "compliance_25": round(25.0 * compliance_score, 2),
            "completeness_20": round(20.0 * completeness_score, 2),
        },
        "visual_notes": visual_notes,
        "pytest": {},
        "pin_audits": audits_dicts,
        "copy_compliance": copy_rep_dict,
    }
    bench_path.write_text(json.dumps(pre_payload, indent=2), encoding="utf-8")

    # Run pytest gate against freshly written benchmark + generated assets
    circuit_breaker.heartbeat(staging_dir, f"{round_id}_pytest", "Running sprint pytest suite")
    pytest_res = run_pytest_gate()

    floor_details = {
        "pytest_pass": pytest_res["ok"],
        "tests_passed": pytest_res["passed"],
        "tests_failed": pytest_res["failed"],
        "optical_floor": optical_floor,
        "copy_floor": copy_floor,
        "contact_sheet_inspected": vis_inspected,
    }
    floor_pass = bool(
        pytest_res["ok"] and optical_floor and copy_floor and vis_inspected
    )

    payload = {
        **pre_payload,
        "floor_pass": floor_pass,
        "floor_details": floor_details,
        "pytest": pytest_res,
    }
    bench_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    if record:
        if not vis_inspected:
            raise ValueError("Cannot record round without visual inspection (--visual-score required)!")
        err_sig = ""
        if not floor_pass:
            fails = [k for k, v in floor_details.items() if k.endswith(("pass", "floor", "inspected")) and not v]
            err_sig = "floor_fail:" + ",".join(fails)
        cb_res = circuit_breaker.record_round(
            staging_dir,
            round_id,
            composite_s,
            floor_pass,
            floor_details=floor_details,
            metrics=payload["subscores"],
            error_sig=err_sig,
            is_pivot=is_pivot,
            hypothesis=hypothesis,
            notes=visual_notes,
            champion_files=CHAMPION_CODE_FILES + [str(sheet_path)],
        )
        payload["circuit_breaker"] = cb_res
        bench_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    return payload


def main() -> int:
    ap = argparse.ArgumentParser(description="Benchmark & Record a Pinterest/Social SEO Sprint Round")
    ap.add_argument("--round", required=True, help="Round label, e.g. R0, R1, R2")
    ap.add_argument("--staging-dir", default=str(STAGING_DIR))
    ap.add_argument("--visual-score", type=float, default=None, help="Honest 0.0-1.0 contact-sheet visual polish score")
    ap.add_argument("--visual-notes", default="")
    ap.add_argument("--record", action="store_true", help="Record round to circuit_breaker.py")
    ap.add_argument("--pivot", action="store_true", help="Mark round as architectural pivot")
    ap.add_argument("--hypothesis", default="")
    ap.add_argument("--skip-generate", action="store_true", help="Score & record existing round artifacts after visual read")
    args = ap.parse_args()

    res = run_round(
        round_id=args.round,
        staging_dir=Path(args.staging_dir),
        visual_score=args.visual_score,
        visual_notes=args.visual_notes,
        record=args.record,
        is_pivot=args.pivot,
        hypothesis=args.hypothesis,
        skip_generate=args.skip_generate,
    )
    summary = {
        "round_id": res["round_id"],
        "composite_score": res["composite_score"],
        "floor_pass": res["floor_pass"],
        "floor_details": res["floor_details"],
        "weighted_points": res["weighted_points"],
        "contact_sheet": res["contact_sheet"],
        "pin_summary": [
            {
                "id": a["pin_id"],
                "code": a["model_code"],
                "min_cr": a["min_text_contrast_ratio"],
                "hero_h": a["hero_height_frac"],
                "t_sharp": a["thumb120_sharpness"],
                "opt": a["optical_score"],
                "notes": a["notes"],
            }
            for a in res["pin_audits"]
        ],
        "copy_violations": {
            "ip": res["copy_compliance"]["ip_violations"],
            "firewall": res["copy_compliance"]["firewall_violations"],
            "privacy": res["copy_compliance"]["privacy_violations"],
            "designer_speak": res["copy_compliance"]["designer_speak_violations"],
        },
    }
    if "circuit_breaker" in res:
        summary["circuit_breaker"] = res["circuit_breaker"]["evaluation"]
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
