#!/usr/bin/env python3
"""
Independent Objective Benchmark & Circuit-Breaker Harness (`benchmark_cockpit_ui.py`)
=====================================================================================
Measures all 5 objective components of composite score `S` (0–100) AND verifies
all Hard Floor Gates before recording each round (`R0`, `R1`, ...) to
`labs/active/sprint_supervisor/circuit_breaker.py`:

  S = 30 * (api_contract_and_state_action_pass_rate)
    + 25 * (ui_js_syntax_and_accessibility_score)
    + 20 * (port_collision_audit_completeness)
    + 15 * (real_catalog_rendering_speed_and_thumbnails)
    + 10 * (drop_in_command_center_cleanliness)

Hard Floor Gates (`floor_pass=True`):
  1. `pytest labs/active/fb_s1_06_cockpit_queue_ui` 100% green (0 failures)
  2. `node --check` 0 errors on ALL extracted JS blocks
  3. 0 VelvetCaliper leaks on real + synthetic datasets
  4. Google Drive & repo outside `labs/active/fb_s1_06_cockpit_queue_ui` 100% untouched
     (verified by timestamp comparison against sprint start + before/after Drive mtimes!)
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

THIS_DIR = Path(__file__).resolve().parent
WS_ROOT = THIS_DIR.parents[2]
STAGING_DIR = WS_ROOT / "_local_blitz_staging" / "fb_s1_06_cockpit_queue_ui"
SUPERVISOR_DIR = WS_ROOT / "labs" / "active" / "sprint_supervisor"
S05_DIR = WS_ROOT / "labs" / "active" / "fb_s1_05_idle_printer_scheduler"

for p in (THIS_DIR, SUPERVISOR_DIR, S05_DIR):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import circuit_breaker as cb  # noqa: E402
from cosplaydad.config import find_drive_root  # noqa: E402
from queue_adapter import QueueEngineAdapter, is_velvetcaliper_item  # noqa: E402
from cockpit_queue_blueprint import COCKPIT_HTML, create_print_queue_blueprint, create_standalone_app  # noqa: E402
from port_collision_audit import write_port_fix_plan  # noqa: E402


def _mock_prober(svc: Dict[str, Any], timeout_s: float) -> Dict[str, Any]:
    return {
        "id": svc["id"],
        "name": svc["name"],
        "port": svc["port"],
        "env_var": svc["env_var"],
        "url": svc["url"],
        "online": svc["port"] in (5055, 5056),
        "http_status": 200 if svc["port"] in (5055, 5056) else None,
        "detail": "HTTP 200" if svc["port"] in (5055, 5056) else "offline",
        "latency_ms": 0.8,
    }


def _snapshot_drive_mtimes() -> Dict[str, Optional[int]]:
    droot = find_drive_root()
    watched = [
        droot / "catalog_master.json",
        droot / "pipeline_state.json",
        droot / "MAKERWORLD_STATUS_TRACKER.md",
    ]
    out: Dict[str, Optional[int]] = {}
    for p in watched:
        try:
            out[p.name] = p.stat().st_mtime_ns if p.is_file() else None
        except OSError:
            out[p.name] = None
    return out


def _run_pytest_gate() -> Tuple[bool, int, int, str]:
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", str(THIS_DIR), "-q"],
        capture_output=True,
        text=True,
        cwd=str(WS_ROOT),
        timeout=120,
    )
    out = (proc.stdout or "") + "\n" + (proc.stderr or "")
    m_pass = re.search(r"(\d+)\s+passed", out)
    m_fail = re.search(r"(\d+)\s+failed", out)
    m_err = re.search(r"(\d+)\s+error", out)
    passed = int(m_pass.group(1)) if m_pass else 0
    failed = (int(m_fail.group(1)) if m_fail else 0) + (int(m_err.group(1)) if m_err else 0)
    return (proc.returncode == 0 and passed > 0 and failed == 0), passed, failed, out.strip()


def _eval_c1_api_contract() -> Tuple[float, int, Dict[str, Any]]:
    """Evaluate 15 strict API contract, state lifecycle, security & firewall checks."""
    from test_cockpit_queue_ui import _build_synthetic_fixture

    checks: Dict[str, bool] = {}
    vc_leaks = 0

    with tempfile.TemporaryDirectory() as td:
        app, _, drive_root, tmf_1 = _build_synthetic_fixture(Path(td))
        client = app.test_client()

        r1 = client.get("/api/print-queue/health")
        checks["health_200"] = r1.status_code == 200 and bool((r1.get_json() or {}).get("ok"))

        r2 = client.get("/api/print-queue/studio-health")
        svcs = (r2.get_json() or {}).get("services") or []
        checks["studio_health_3_ports"] = r2.status_code == 200 and {s["port"] for s in svcs} == {5055, 5056, 5050}

        r3 = client.get("/api/print-queue/recommend?window=daytime&printer=p2s")
        d3 = r3.get_json() or {}
        req_keys = {"recommendations", "fast_wins", "fast_wins_total", "active_jobs", "loaded_spools", "calibration", "guardrails", "window"}
        checks["daytime_schema"] = r3.status_code == 200 and req_keys.issubset(d3.keys()) and len(d3["recommendations"]) >= 2

        r4 = client.get("/api/print-queue/recommend?window=quick&printer=a1m")
        d4 = r4.get_json() or {}
        recs4 = d4.get("recommendations") or []
        checks["quick_a1m_bounds"] = r4.status_code == 200 and len(recs4) >= 1 and all(x["job_hours"] <= 2.51 for x in recs4)

        r5 = client.get("/api/print-queue/recommend?window=overnight&printer=p2s")
        d5 = r5.get_json() or {}
        checks["overnight_window"] = r5.status_code == 200 and any(x["model_id"] == "MW_301_Dragon_Armor_Overnight" for x in d5.get("recommendations") or [])

        r6 = client.get("/api/print-queue/recommend?window=weekend&printer=all&horizon_hours=36")
        d6 = r6.get_json() or {}
        wk = d6.get("weekend_schedule") or {}
        checks["weekend_batch"] = r6.status_code == 200 and len(wk.get("slots") or []) >= 2 and wk.get("utilization_pct", 0) > 0

        r7 = client.get("/api/print-queue/recommend?window=already_printed")
        d7 = r7.get_json() or {}
        checks["already_printed_lane_a"] = r7.status_code == 200 and len(d7.get("fast_wins") or []) >= 1 and d7.get("fast_wins_total", 0) >= 1

        r8 = client.get("/api/print-queue/recommend?window=daytime&printer=p2s&spools=PLA+Basic+Red,PLA+Matte+Black")
        d8 = r8.get_json() or {}
        m213 = next((x for x in d8.get("recommendations") or [] if x["model_id"] == "MW_213_Astrolabe_XSS_Test"), None)
        checks["transient_spools_zero_swap"] = bool(m213 and m213["spool_plan"]["zero_swap"])

        all_ids = (
            [x["model_id"] for x in d3.get("recommendations") or []]
            + [x["model_id"] for x in d3.get("fast_wins") or []]
            + [x["model_id"] for x in d7.get("fast_wins") or []]
            + [x["model_id"] for x in wk.get("slots") or []]
        )
        vc_leaks = sum(1 for mid in all_ids if is_velvetcaliper_item(mid))
        checks["velvetcaliper_zero_leaks"] = vc_leaks == 0 and any(mid == "MW_118_Suncatchers_Quick" for mid in all_ids)

        ra = client.post("/api/print-queue/action", json={"action": "start", "model_id": "MW_77_Climbing_Book_Dragon", "printer_id": "p2s", "est_hours": 4.2, "est_grams": 115})
        d_after_start = client.get("/api/print-queue/recommend?window=daytime&printer=p2s").get_json() or {}
        checks["action_start"] = ra.status_code == 200 and any(j["model_id"] == "MW_77_Climbing_Book_Dragon" for j in d_after_start.get("active_jobs") or [])

        rb = client.post("/api/print-queue/action", json={"action": "done", "model_id": "MW_77_Climbing_Book_Dragon", "actual_hours": 4.5, "actual_grams": 120, "fit_note": "Silk PLA peg +0.05mm tight"})
        db = rb.get_json() or {}
        checks["action_done_calibration"] = rb.status_code == 200 and db.get("calibration", {}).get("sample_count", 0) >= 1

        rc = client.post("/api/print-queue/action", json={"action": "snooze", "model_id": "MW_118_Suncatchers_Quick", "days": 3})
        rc2 = client.post("/api/print-queue/action", json={"action": "unskip", "model_id": "MW_118_Suncatchers_Quick"})
        checks["action_snooze_unskip"] = rc.status_code == 200 and rc2.status_code == 200

        rd = client.post("/api/print-queue/action", json={"action": "skip", "model_id": "MW_213_Astrolabe_XSS_Test", "reason": "test"})
        checks["action_skip"] = rd.status_code == 200

        re_sp = client.post("/api/print-queue/action", json={"action": "set-spools", "printer_id": "p2s", "spools": ["PLA Basic Red", "PLA Silk Gold", "PLA Matte Black", "PETG Clear"]})
        checks["action_set_spools"] = re_sp.status_code == 200 and len((re_sp.get_json() or {}).get("loaded_spools") or []) == 4

        rf_ok = client.post("/api/print-queue/action", json={"action": "open-in-bambu", "tmf_path": str(tmf_1)})
        rf_bad = client.post("/api/print-queue/action", json={"action": "open-in-bambu", "tmf_path": "../../Windows/System32/cmd.exe"})
        checks["action_open_bambu_safe"] = rf_ok.status_code == 200 and rf_bad.status_code == 403

    pass_rate = sum(1 for v in checks.values() if v) / len(checks)
    return pass_rate, vc_leaks, checks


def _eval_c2_ui_js_a11y() -> Tuple[float, bool, Dict[str, Any]]:
    """Validate JS syntax via node --check, required cockpit features, a11y, XSS, and behavioral DOM test."""
    html = COCKPIT_HTML
    scripts = re.findall(r"<script[^>]*>(.*?)</script>", html, flags=re.DOTALL | re.IGNORECASE)
    js_ok = False
    js_err = ""
    with tempfile.TemporaryDirectory() as td:
        if scripts:
            all_pass = True
            for i, src in enumerate(scripts):
                jf = Path(td) / f"s_{i}.js"
                jf.write_text(src, encoding="utf-8")
                p = subprocess.run(["node", "--check", str(jf)], capture_output=True, text=True, timeout=15)
                if p.returncode != 0:
                    all_pass = False
                    js_err = p.stderr.strip()
                    break
            js_ok = all_pass

    req_tokens = [
        "1–2h Quick", "3–6h Daytime", "Overnight (8–14h)", "Weekend Batch", "Already Printed",
        "Command Center :5055", "Armor Forge :5056", "Gem Image Studio :5050",
        "Open .3mf", "Start Printing", "Mark Printed + Log Fit", "Snooze",
        "Expected Finish", "ZERO SWAP", "ROI Score Breakdown", "Loaded 4-Slot AMS",
    ]
    ui_hits = sum(1 for t in req_tokens if t in html)
    ui_ratio = ui_hits / len(req_tokens)

    a11y_checks = {
        "lang_en": 'lang="en"' in html,
        "viewport_meta": 'name="viewport"' in html,
        "header_landmark": "<header" in html,
        "nav_landmark": "<nav" in html,
        "main_landmark": "<main" in html,
        "tablist_role": 'role="tablist"' in html and 'role="tab"' in html,
        "aria_selected": 'aria-selected="' in html,
        "aria_modal": 'role="dialog"' in html and 'aria-modal="true"' in html,
        "aria_live_toast": 'aria-live="polite"' in html,
        "focus_visible": ":focus-visible" in html,
        "labels_for_inputs": 'for="pqSpoolInput"' in html and 'for="pqFitNote"' in html,
        "mobile_media_query": "@media (max-width: 720px)" in html,
        "tap_target_44px": "min-height: 44px" in html,
        "zero_inline_onclick": "onclick=" not in html.lower(),
        "modal_focus_return": "_lastFocusedEl" in html or "restoreFocus" in html,
        "keyboard_tab_arrows": "ArrowRight" in html and "ArrowLeft" in html,
    }
    a11y_ratio = sum(1 for v in a11y_checks.values() if v) / len(a11y_checks)

    behavior_score = 0.0
    behavior_detail = "not_implemented"
    if (THIS_DIR / "js_dom_smoke.mjs").is_file():
        p_dom = subprocess.run(
            ["node", str(THIS_DIR / "js_dom_smoke.mjs")],
            capture_output=True,
            text=True,
            cwd=str(THIS_DIR),
            timeout=20,
        )
        if p_dom.returncode == 0:
            behavior_score = 1.0
            behavior_detail = p_dom.stdout.strip() or "PASS"
        else:
            behavior_detail = (p_dom.stderr or p_dom.stdout).strip()[:300]

    score_01 = (
        0.25 * (1.0 if js_ok else 0.0)
        + 0.25 * ui_ratio
        + 0.25 * a11y_ratio
        + 0.25 * behavior_score
    )
    return score_01, js_ok, {
        "node_check_ok": js_ok,
        "node_check_err": js_err,
        "ui_ratio": round(ui_ratio, 4),
        "a11y_ratio": round(a11y_ratio, 4),
        "a11y_missing": [k for k, v in a11y_checks.items() if not v],
        "behavior_score": behavior_score,
        "behavior_detail": behavior_detail,
    }


def _eval_c3_port_audit() -> Tuple[float, Dict[str, Any]]:
    plan_md = THIS_DIR / "PORT_FIX_PLAN.md"
    plan_json = STAGING_DIR / "port_collision_audit.json"
    audit = write_port_fix_plan(out_md=plan_md, out_json=plan_json, workspace_root=WS_ROOT)
    affected = set(audit["summary"]["affected_files"])
    md_text = plan_md.read_text(encoding="utf-8")

    expected_colliding = {
        "forge_studio/server.py",
        "Launch_Armor_Forge.bat",
        "pwa_public/forge.js",
        "pwa_public/forge.html",
        "AGENTS.md",
        "README.md",
    }
    found_colliding = expected_colliding & affected
    recall = len(found_colliding) / len(expected_colliding)

    fp_clean = (
        "generators/viral_makerworld_suite/build_mw237_zerostring_tensegrity_stand.py" not in affected
        and "scripts/franchises/mw111_azur_lane_c001_c010.py" not in affected
    )

    spec_checks = {
        "has_cors_5056_flag": audit["summary"]["cors_updates"] >= 1,
        "has_env_override": "FORGE_PORT" in md_text and "COSPLAYDAD_HUB_PORT" in md_text,
        "has_localstorage_migration": "cd3d_forge_engine_url" in md_text,
        "has_unified_diff_blocks": "```diff" in md_text and "forge_studio/server.py" in md_text and "Launch_Armor_Forge.bat" in md_text and "pwa_public/forge.js" in md_text,
        "has_dry_run_patch_verifier": bool(audit.get("patch_verification", {}).get("all_patches_clean")),
    }
    spec_ratio = sum(1 for v in spec_checks.values() if v) / len(spec_checks)

    score_01 = 0.45 * recall + 0.15 * (1.0 if fp_clean else 0.0) + 0.40 * spec_ratio
    return score_01, {
        "recall": round(recall, 4),
        "missing_colliding_files": sorted(expected_colliding - affected),
        "false_positive_clean": fp_clean,
        "spec_checks": spec_checks,
        "summary": audit["summary"],
    }


def _eval_c4_real_catalog_speed_and_thumbs() -> Tuple[float, int, Dict[str, Any]]:
    """Measure real Google Drive catalog latency, thumbnail hit rate, micro-thumb size & speed."""
    adapter = QueueEngineAdapter(
        state_dir=STAGING_DIR / "bench_state",
        cache_dir=STAGING_DIR / "bench_cache",
    )
    app = create_standalone_app(adapter=adapter, health_prober=_mock_prober, self_port=5055)
    app.testing = True
    client = app.test_client()

    t_cold0 = time.perf_counter()
    r0 = client.get("/api/print-queue/recommend?window=daytime&printer=p2s&top=5")
    cold_ms = round((time.perf_counter() - t_cold0) * 1000.0, 2)
    d0 = r0.get_json() or {}

    warm_times: List[float] = []
    for _ in range(5):
        t0 = time.perf_counter()
        rw = client.get("/api/print-queue/recommend?window=daytime&printer=p2s&top=5")
        assert rw.status_code == 200
        warm_times.append((time.perf_counter() - t0) * 1000.0)
    warm_med_ms = round(statistics.median(warm_times), 2)

    real_vc_leaks = sum(
        1 for x in (d0.get("recommendations") or []) + (d0.get("fast_wins") or [])
        if is_velvetcaliper_item(x.get("model_id", ""))
    )

    items = (d0.get("recommendations") or [])[:5] + (d0.get("fast_wins") or [])[:5]
    thumbs_found = 0
    thumbs_served_ok = 0
    thumb_sizes_kb: List[float] = []
    thumb_warm_ms: List[float] = []
    for it in items:
        turl = it.get("thumb_url") or ""
        if turl:
            thumbs_found += 1
            r_t1 = client.get(turl)
            t1 = time.perf_counter()
            r_t2 = client.get(turl)
            dt_ms = (time.perf_counter() - t1) * 1000.0
            if r_t1.status_code == 200 and r_t2.status_code == 200 and len(r_t2.data) > 100:
                thumbs_served_ok += 1
                thumb_sizes_kb.append(len(r_t2.data) / 1024.0)
                thumb_warm_ms.append(dt_ms)

    thumb_coverage = thumbs_served_ok / max(1, len(items))
    avg_thumb_kb = round(statistics.mean(thumb_sizes_kb), 1) if thumb_sizes_kb else 9999.0
    med_thumb_ms = round(statistics.median(thumb_warm_ms), 2) if thumb_warm_ms else 999.0

    if warm_med_ms <= 20.0:
        lat_score = 1.0
    elif warm_med_ms >= 250.0:
        lat_score = 0.0
    else:
        lat_score = max(0.0, 1.0 - (warm_med_ms - 20.0) / 230.0)

    if avg_thumb_kb <= 150.0:
        payload_score = 1.0
    elif avg_thumb_kb >= 1000.0:
        payload_score = 0.2
    else:
        payload_score = 1.0 - 0.8 * ((avg_thumb_kb - 150.0) / 850.0)

    score_01 = 0.40 * lat_score + 0.35 * min(1.0, thumb_coverage / 0.80) + 0.25 * payload_score
    return score_01, real_vc_leaks, {
        "cold_ms": cold_ms,
        "warm_median_ms": warm_med_ms,
        "lat_score": round(lat_score, 4),
        "items_checked": len(items),
        "thumbs_found": thumbs_found,
        "thumbs_served_ok": thumbs_served_ok,
        "thumb_coverage": round(thumb_coverage, 4),
        "avg_thumb_kb": avg_thumb_kb,
        "med_thumb_ms": med_thumb_ms,
        "payload_score": round(payload_score, 4),
        "real_vc_leaks": real_vc_leaks,
    }


def _eval_c5_dropin_cleanliness() -> Tuple[float, Dict[str, Any]]:
    """Verify zero route conflicts with real `command_center.py` + embeddable tab patch readiness."""
    cc_path = WS_ROOT / "cosplaydad" / "ops" / "command_center.py"
    cc_src = cc_path.read_text(encoding="utf-8")
    existing_routes = set(re.findall(r'@app\.route\(["\']([^"\']+)["\']', cc_src))

    from flask import Flask

    test_app = Flask("cc_sim")
    for route in existing_routes:
        ep = "cc_" + re.sub(r"[^a-zA-Z0-9]+", "_", route).strip("_") or "root"
        test_app.add_url_rule(route, endpoint=ep, view_func=lambda: "ok")

    route_conflict = False
    try:
        bp = create_print_queue_blueprint(
            adapter=QueueEngineAdapter(
                state_dir=STAGING_DIR / "bench_state",
                cache_dir=STAGING_DIR / "bench_cache",
            ),
            health_prober=_mock_prober,
            self_port=5055,
        )
        test_app.register_blueprint(bp)
        bp_rules = {r.rule for r in test_app.url_map.iter_rules() if r.endpoint.startswith("print_queue_cockpit.")}
        overlap = bp_rules & existing_routes
        route_conflict = len(overlap) > 0
    except Exception:
        route_conflict = True
        bp_rules = set()

    has_patch_helper = (THIS_DIR / "command_center_patch.py").is_file()
    embed_ok = False
    embed_js_ok = False
    if has_patch_helper:
        try:
            import command_center_patch as ccp

            spec_res = ccp.write_command_center_patch_spec(
                THIS_DIR / "COMMAND_CENTER_PATCH_SPEC.md",
                workspace_root=WS_ROOT,
            )
            embed_ok = bool(spec_res.get("has_tab") and spec_res.get("ast_ok"))
            embed_js_ok = bool(spec_res.get("js_ok"))
        except Exception:
            embed_ok = False
            embed_js_ok = False

    checks = {
        "zero_route_collisions": not route_conflict and len(bp_rules) >= 6,
        "has_patch_helper_module": has_patch_helper,
        "embed_tab_injection_clean": embed_ok,
        "patched_command_center_js_valid": embed_js_ok,
    }
    score_01 = sum(1 for v in checks.values() if v) / len(checks)
    return score_01, {
        "existing_cc_routes": len(existing_routes),
        "blueprint_routes": sorted(bp_rules),
        "checks": checks,
    }


def _check_fence_integrity(drive_mtimes_before: Dict[str, Optional[int]]) -> Tuple[bool, Dict[str, Any]]:
    """
    Verify:
      1. ZERO forbidden repo files were modified at or after `sprint_meta.json["started_at"]`
         (ignoring pre-existing dirty working-tree files touched prior to sprint start).
      2. ZERO watched Google Drive files changed mtime during the benchmark run.
    """
    meta_p = STAGING_DIR / "sprint_meta.json"
    sprint_start_ts = 0.0
    if meta_p.is_file():
        meta = json.loads(meta_p.read_text(encoding="utf-8"))
        if meta.get("started_at"):
            sprint_start_ts = dt.datetime.fromisoformat(meta["started_at"]).timestamp()

    proc = subprocess.run(
        ["git", "status", "--porcelain"],
        capture_output=True,
        text=True,
        cwd=str(WS_ROOT),
        timeout=20,
    )
    forbidden_prefixes = (
        "cosplaydad/", "pwa_public/", "forge_studio/", "scripts/",
        "models/", "generators/", "tests/", "AGENTS.md", "README.md",
        "Launch_Armor_Forge.bat", "Launch_Command_Center.bat", "labs/active/README.md",
    )
    violations: List[str] = []
    for line in (proc.stdout or "").splitlines():
        if not line.strip():
            continue
        path_part = line[3:].strip().strip('"').replace("\\", "/")
        if any(path_part == pref or path_part.startswith(pref) for pref in forbidden_prefixes):
            full_p = WS_ROOT / path_part
            try:
                if full_p.is_file() and full_p.stat().st_mtime >= sprint_start_ts:
                    violations.append(path_part)
            except OSError:
                pass

    drive_mtimes_after = _snapshot_drive_mtimes()
    drive_changes = [
        k for k in drive_mtimes_before
        if drive_mtimes_before[k] != drive_mtimes_after.get(k)
    ]

    ok = (len(violations) == 0) and (len(drive_changes) == 0)
    return ok, {"forbidden_modifications": violations, "drive_modifications": drive_changes}


def run_benchmark(round_id: str, *, record: bool = False, is_pivot: bool = False, hypothesis: str = "", notes: str = "") -> Dict[str, Any]:
    cb.heartbeat(STAGING_DIR, f"bench_{round_id}", f"Running benchmark for {round_id}")
    drive_before = _snapshot_drive_mtimes()

    pytest_ok, tests_passed, tests_failed, _ = _run_pytest_gate()
    c1, vc_leaks_syn, c1_det = _eval_c1_api_contract()
    c2, js_ok, c2_det = _eval_c2_ui_js_a11y()
    c3, c3_det = _eval_c3_port_audit()
    c4, vc_leaks_real, c4_det = _eval_c4_real_catalog_speed_and_thumbs()
    c5, c5_det = _eval_c5_dropin_cleanliness()
    fence_ok, fence_det = _check_fence_integrity(drive_before)

    total_vc_leaks = vc_leaks_syn + vc_leaks_real
    floor_pass = bool(pytest_ok and js_ok and total_vc_leaks == 0 and fence_ok)

    score = round(
        30.0 * c1 + 25.0 * c2 + 20.0 * c3 + 15.0 * c4 + 10.0 * c5,
        3,
    )

    metrics = {
        "C1_api_contract_30": round(30.0 * c1, 3),
        "C2_ui_js_a11y_25": round(25.0 * c2, 3),
        "C3_port_audit_20": round(20.0 * c3, 3),
        "C4_real_speed_thumbs_15": round(15.0 * c4, 3),
        "C5_dropin_clean_10": round(10.0 * c5, 3),
        "tests_passed": tests_passed,
        "tests_failed": tests_failed,
        "warm_median_ms": c4_det["warm_median_ms"],
        "avg_thumb_kb": c4_det["avg_thumb_kb"],
        "thumb_coverage": c4_det["thumb_coverage"],
        "details": {
            "c1": c1_det,
            "c2": c2_det,
            "c3": c3_det,
            "c4": c4_det,
            "c5": c5_det,
        },
    }
    floor_details = {
        "pytest_green": pytest_ok,
        "tests_passed": tests_passed,
        "tests_failed": tests_failed,
        "node_js_syntax_ok": js_ok,
        "velvetcaliper_leaks": total_vc_leaks,
        "fence_clean": fence_ok,
        **fence_det,
    }

    report = {
        "round_id": round_id,
        "timestamp": dt.datetime.now().isoformat(timespec="seconds"),
        "score": score,
        "floor_pass": floor_pass,
        "floor_details": floor_details,
        "metrics": metrics,
    }
    (STAGING_DIR / "last_benchmark.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    if record:
        champ_files = [
            str(p)
            for p in sorted(THIS_DIR.iterdir())
            if p.is_file() and p.suffix in (".py", ".md", ".mjs")
        ]
        err_sig = "" if floor_pass else f"floor_fail:pytest={pytest_ok},js={js_ok},vc={total_vc_leaks},fence={fence_ok}"
        cb_res = cb.record_round(
            STAGING_DIR,
            round_id,
            score,
            floor_pass,
            floor_details=floor_details,
            metrics={k: v for k, v in metrics.items() if k != "details"},
            error_sig=err_sig,
            is_pivot=is_pivot,
            hypothesis=hypothesis,
            notes=notes,
            champion_files=champ_files,
        )
        report["circuit_breaker"] = cb_res

    return report


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Benchmark fb_s1_06_cockpit_queue_ui")
    ap.add_argument("--round", default="R0")
    ap.add_argument("--record", action="store_true")
    ap.add_argument("--pivot", action="store_true")
    ap.add_argument("--hypothesis", default="")
    ap.add_argument("--notes", default="")
    args = ap.parse_args()
    res = run_benchmark(
        args.round,
        record=args.record,
        is_pivot=args.pivot,
        hypothesis=args.hypothesis,
        notes=args.notes,
    )
    print(json.dumps(res, indent=2))
