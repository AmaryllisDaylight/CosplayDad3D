#!/usr/bin/env python3
"""
Wave-B Integration Verifier & Composite Scorer (`verify_wave_b.py`)
===================================================================
Deterministically checks all Hard Floor Gates and computes Composite Score `S` (0-100):
  S = 35 * full_pytest_pass_rate
    + 25 * all_6_champions_promoted_and_wired_rate
    + 20 * live_next_print_and_cli_smoke_score
    + 10 * port_fix_and_cockpit_ui_pass
    + 10 * forgeblitz_docs_and_handoff_completeness
"""

from __future__ import annotations

import importlib
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List

from cosplaydad.config import find_drive_root, find_workspace_root
from cosplaydad.ops import print_roi_scorer as prs
from cosplaydad.ops.idle_printer_scheduler import is_velvetcaliper_model

WS_ROOT = find_workspace_root()
STAGING_ROOT = WS_ROOT / "_local_blitz_staging"
SCRATCH_DIR = STAGING_ROOT / "fb_s1_07_integrate"
HANDOFF_DIR = STAGING_ROOT / "forgeblitz_stage1_handoff"


def collect_wave_a_done() -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    for d in sorted(STAGING_ROOT.glob("fb_s1_0[1-6]*")):
        dp = d / "DONE.json"
        if dp.is_file():
            data = json.loads(dp.read_text(encoding="utf-8"))
            rows.append(
                {
                    "sprint_id": data.get("sprint_id", d.name),
                    "status": data.get("status"),
                    "best_score": data.get("best_score"),
                    "rounds_completed": data.get("rounds_completed"),
                    "tests_passed": data.get("tests_passed"),
                    "tests_failed": data.get("tests_failed"),
                    "elapsed_min": data.get("elapsed_min"),
                }
            )
    return rows


def verify_roi_meter_fix() -> Dict[str, Any]:
    cache_dir = WS_ROOT / ".local_cache" / "print_roi_scorer"
    res = prs.score_and_triage_catalog(cache_dir=cache_dir, force_refresh=False)
    top10 = res["lane_b_high_roi_prints"][:10]
    tiny_ghosts = [x["code"] for x in top10 if x["est_print_hours"] <= 0.3 and x["est_filament_g"] <= 4.0]
    return {
        "total_models": res["summary"]["total_catalog_models"],
        "lane_a": len(res["lane_a_fast_wins"]),
        "lane_b": len(res["lane_b_high_roi_prints"]),
        "lane_b_overnight": len(res["lane_b_overnight_hero_prints"]),
        "lane_c": len(res["lane_c_hold_backlog"]),
        "tiny_meter_ghosts_in_top10": tiny_ghosts,
        "top5_lane_b": [
            {
                "rank": x["rank_in_lane"],
                "code": x["code"],
                "title": x["title"][:56],
                "roi_per_hour": x["roi_per_hour"],
                "demand_score": x["demand_score"],
                "hours": x["est_print_hours"],
                "grams": x["est_filament_g"],
                "source": x["estimate_source"],
            }
            for x in top10[:5]
        ],
    }


def verify_drive_untouched() -> Dict[str, Any]:
    base_p = SCRATCH_DIR / "drive_baseline.json"
    baseline = json.loads(base_p.read_text(encoding="utf-8"))
    d = find_drive_root()
    diffs = []
    cur_top = {}
    for p in sorted(d.iterdir()):
        try:
            st = p.stat()
            cur_top[p.name] = {"is_dir": p.is_dir(), "mtime_ns": st.st_mtime_ns, "size": st.st_size}
        except OSError:
            pass
    if cur_top != baseline["top_entries"]:
        diffs.append("top_entries_changed")
    for rel in (
        "catalog_master.json",
        "11_Muse_Antigravity_Exchange/SHARED_STATE.md",
        "11_Muse_Antigravity_Exchange/INBOX_FOR_ANTIGRAVITY.md",
        "11_Muse_Antigravity_Exchange/INBOX_FOR_MUSE.md",
    ):
        fp = d / rel
        if rel in baseline:
            st = fp.stat()
            if st.st_mtime_ns != baseline[rel]["mtime_ns"] or st.st_size != baseline[rel]["size"]:
                diffs.append(f"modified:{rel}")
    return {"drive_untouched": len(diffs) == 0, "diffs": diffs}


def verify_all_checks(pytest_passed: int = 0, pytest_failed: int = 0) -> Dict[str, Any]:
    # 1. Champions promoted & importable
    promoted_targets = [
        "cosplaydad.labs.autolab.ferrari_verifiers",
        "cosplaydad.labs.autolab.ferrari_bridge",
        "cosplaydad.publishing.ferrari_packager",
        "cosplaydad.cad.suite_plate_bridge",
        "cosplaydad.cad.ready_plates_cli",
        "cosplaydad.ops.print_roi_scorer",
        "cosplaydad.ops.idle_printer_scheduler",
        "cosplaydad.ops.cockpit_queue_blueprint",
        "cosplaydad.ops.queue_adapter",
        "cosplaydad.ops.forgeblitz_breaker",
    ]
    imported_ok = 0
    for m in promoted_targets:
        try:
            importlib.import_module(m)
            imported_ok += 1
        except Exception:
            pass
    champ_rate = imported_ok / len(promoted_targets)

    # 2. CLI smoke checks + live next-print JSON VC check
    cli_cmds = [
        ["next-print", "--help"],
        ["queue", "--help"],
        ["pack-ferrari", "--help"],
        ["ready-plates", "--help"],
        ["autolab", "--help"],
        ["autolab", "verify-ferrari", "--help"],
    ]
    cli_ok = 0
    for argv in cli_cmds:
        p = subprocess.run([sys.executable, "-m", "cosplaydad.cli", *argv], capture_output=True, text=True, timeout=25)
        if p.returncode == 0:
            cli_ok += 1

    live_p = subprocess.run(
        [sys.executable, "-m", "cosplaydad.cli", "next-print", "--window", "daytime", "--top", "10", "--json"],
        capture_output=True,
        text=True,
        timeout=45,
    )
    live_ok = live_p.returncode == 0
    vc_leaks = 0
    if live_ok:
        jd = json.loads(live_p.stdout)
        ids = [r["model_id"] for r in jd.get("recommendations", [])] + [f["model_id"] for f in jd.get("fast_wins", [])]
        vc_leaks = sum(1 for mid in ids if is_velvetcaliper_model(mid))
        if len(jd.get("recommendations", [])) < 10:
            live_ok = False
    cli_score_rate = ((cli_ok / len(cli_cmds)) * 0.6 + (1.0 if (live_ok and vc_leaks == 0) else 0.0) * 0.4)

    # 3. Port fix & Cockpit UI check
    from cosplaydad.ops import command_center as cc

    routes = {r.rule for r in cc.app.url_map.iter_rules()}
    cockpit_ok = all(
        r in routes
        for r in ("/print-queue", "/api/print-queue/health", "/api/print-queue/recommend", "/api/print-queue/action")
    )
    forge_srv = (WS_ROOT / "forge_studio" / "server.py").read_text(encoding="utf-8")
    bat_txt = (WS_ROOT / "Launch_Armor_Forge.bat").read_text(encoding="utf-8")
    forge_js = (WS_ROOT / "pwa_public" / "forge.js").read_text(encoding="utf-8")
    port_ok = (
        'os.environ.get("FORGE_PORT", "5056")' in forge_srv
        and "set FORGE_PORT=5056" in bat_txt
        and ":5055" not in bat_txt
        and 'return "http://127.0.0.1:5056";' in forge_js
    )
    node = shutil.which("node")
    dom_ok = True
    if node:
        dp = subprocess.run(
            [node, str(WS_ROOT / "labs/active/fb_s1_06_cockpit_queue_ui/js_dom_smoke.mjs"), str(WS_ROOT / "cosplaydad/ops/cockpit_queue_blueprint.py")],
            capture_output=True,
            text=True,
            timeout=20,
        )
        dom_ok = dp.returncode == 0
    port_cockpit_rate = (int(cockpit_ok) + int(port_ok) + int(dom_ok)) / 3.0

    # 4. Docs & handoff completeness
    agents_txt = (WS_ROOT / "AGENTS.md").read_text(encoding="utf-8")
    docs_checks = [
        "ForgeBlitz Autonomous R&D Protocol" in agents_txt,
        "FORGE_PORT=5056" in agents_txt,
        (WS_ROOT / "cosplaydad" / "ops" / "forgeblitz_breaker.py").is_file(),
        (HANDOFF_DIR / "LIVE_NEXT_PRINT_PREVIEW.md").is_file(),
        (HANDOFF_DIR / "HANDOFF.md").is_file(),
        (WS_ROOT / "labs" / "active" / "fb_s1_07_integrate" / "REPORT.md").is_file(),
    ]
    docs_rate = sum(int(x) for x in docs_checks) / len(docs_checks)

    # 5. Drive untouched
    drv = verify_drive_untouched()

    # 6. Full pytest pass rate
    total_tests = pytest_passed + pytest_failed
    pytest_rate = (pytest_passed / total_tests) if total_tests > 0 else 0.0

    floor_pass = bool(
        total_tests > 0
        and pytest_failed == 0
        and champ_rate == 1.0
        and cli_ok == len(cli_cmds)
        and live_ok
        and vc_leaks == 0
        and drv["drive_untouched"]
    )
    score = round(
        35.0 * pytest_rate
        + 25.0 * champ_rate
        + 20.0 * cli_score_rate
        + 10.0 * port_cockpit_rate
        + 10.0 * docs_rate,
        3,
    )
    return {
        "score": score,
        "floor_pass": floor_pass,
        "breakdown": {
            "pytest_pts": round(35.0 * pytest_rate, 3),
            "champions_pts": round(25.0 * champ_rate, 3),
            "cli_and_live_pts": round(20.0 * cli_score_rate, 3),
            "port_and_cockpit_pts": round(10.0 * port_cockpit_rate, 3),
            "docs_and_handoff_pts": round(10.0 * docs_rate, 3),
        },
        "metrics": {
            "pytest_passed": pytest_passed,
            "pytest_failed": pytest_failed,
            "promoted_imported": f"{imported_ok}/{len(promoted_targets)}",
            "cli_smoke": f"{cli_ok}/{len(cli_cmds)}",
            "live_next_print_ok": live_ok,
            "velvetcaliper_leaks": vc_leaks,
            "cockpit_ok": cockpit_ok,
            "port_ok": port_ok,
            "dom_smoke_ok": dom_ok,
            "docs_checks": docs_checks,
            "drive_untouched": drv["drive_untouched"],
            "drive_diffs": drv["diffs"],
        },
    }


if __name__ == "__main__":
    p_pass = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    p_fail = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    out = {
        "wave_a_done": collect_wave_a_done(),
        "roi_meter_check": verify_roi_meter_fix(),
        "score_check": verify_all_checks(p_pass, p_fail),
    }
    print(json.dumps(out, indent=2))
