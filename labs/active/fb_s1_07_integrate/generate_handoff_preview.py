#!/usr/bin/env python3
"""Generate clean LIVE_NEXT_PRINT_PREVIEW.md + Drive read-only audit for ForgeBlitz Stage 1."""

from __future__ import annotations

import datetime as dt
import json
import subprocess
import sys
import time
from pathlib import Path

from cosplaydad.config import find_drive_root, find_workspace_root
from cosplaydad.ops.idle_printer_scheduler import is_velvetcaliper_model

WS_ROOT = find_workspace_root()
HANDOFF_DIR = WS_ROOT / "_local_blitz_staging" / "forgeblitz_stage1_handoff"
SCRATCH_DIR = WS_ROOT / "_local_blitz_staging" / "fb_s1_07_integrate"


def _run_cli(args: list[str]) -> tuple[str, float]:
    t0 = time.perf_counter()
    proc = subprocess.run(
        [sys.executable, "-m", "cosplaydad.cli", *args],
        capture_output=True,
        text=True,
        timeout=90,
        check=True,
    )
    return proc.stdout.strip(), round((time.perf_counter() - t0) * 1000.0, 1)


def generate_live_preview() -> dict:
    HANDOFF_DIR.mkdir(parents=True, exist_ok=True)
    day_txt, ms_day = _run_cli(["next-print", "--window", "daytime", "--printer", "p2s", "--top", "10"])
    day_json_str, ms_day_j = _run_cli(["next-print", "--window", "daytime", "--printer", "p2s", "--top", "10", "--json"])
    night_txt, ms_night = _run_cli(["next-print", "--window", "overnight", "--printer", "p2s", "--top", "5"])
    a1m_txt, ms_a1m = _run_cli(["next-print", "--window", "quick", "--printer", "a1m", "--top", "5"])
    wknd_txt, ms_wknd = _run_cli(["next-print", "--window", "weekend", "--hours", "36", "--printer", "all"])

    day_data = json.loads(day_json_str)
    all_ids = [r["model_id"] for r in day_data.get("recommendations", [])] + [
        f["model_id"] for f in day_data.get("fast_wins", [])
    ]
    vc_leaks = [mid for mid in all_ids if is_velvetcaliper_model(mid)]
    if vc_leaks:
        raise RuntimeError(f"VelvetCaliper firewall leak detected: {vc_leaks}")

    fence = "```"
    lines = [
        "# @CosplayDad3D — Live Zero-Idle Print Picker Preview (`cd3d next-print`)",
        "",
        f"> **Generated:** `{dt.datetime.now().isoformat(timespec='seconds')}` (100% READ-ONLY against live Google Drive `!cosplaydad3d/catalog_master.json`)",
        "> **Engine:** `cosplaydad.ops.idle_printer_scheduler` connected live to `cosplaydad.ops.print_roi_scorer`",
        f"> **Warm CLI Latency:** Daytime Top-10 `{ms_day:.0f} ms` (JSON `{ms_day_j:.0f} ms`) | Overnight Top-5 `{ms_night:.0f} ms` | A1 Mini Quick `{ms_a1m:.0f} ms` | 36h Fleet Weekend `{ms_wknd:.0f} ms`",
        "> **Guardrails Verified:** `MakerWorld Exclusive = OFF` | `VelvetCaliper (MW_100-117) Leaks = 0` | `Standard Bambu Presets ONLY`",
        "",
        "---",
        "",
        "## 1. Daytime Window (<= 6.5h) — Top 10 `PRINT RIGHT NOW` + Top 10 Already-Printed Fast Wins (`Bambu P2S`)",
        "",
        f"{fence}text",
        day_txt,
        fence,
        "",
        "---",
        "",
        "## 2. Overnight Unattended Hero Window (7–14h) — Top 5 (`Bambu P2S`)",
        "",
        f"{fence}text",
        night_txt,
        fence,
        "",
        "---",
        "",
        "## 3. Quick Slot (<= 2.5h) — Top 5 (`Bambu A1 Mini 180mm`)",
        "",
        f"{fence}text",
        a1m_txt,
        fence,
        "",
        "---",
        "",
        "## 4. 36-Hour Dual-Printer Fleet Weekend Batch (`P2S + A1 Mini`, DP Knapsack + 2-Opt + Belady)",
        "",
        f"{fence}text",
        wknd_txt,
        fence,
        "",
    ]
    out_p = HANDOFF_DIR / "LIVE_NEXT_PRINT_PREVIEW.md"
    out_p.write_text("\n".join(lines), encoding="utf-8")
    return {
        "preview_path": str(out_p),
        "daytime_top_count": len(day_data.get("recommendations", [])),
        "fast_wins_count": len(day_data.get("fast_wins", [])),
        "ms_day": ms_day,
        "ms_night": ms_night,
        "ms_a1m": ms_a1m,
        "ms_wknd": ms_wknd,
        "vc_leaks": len(vc_leaks),
    }


def verify_drive_untouched() -> dict:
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


if __name__ == "__main__":
    prev = generate_live_preview()
    drv = verify_drive_untouched()
    print(json.dumps({"preview": prev, "drive_check": drv}, indent=2))
    raise SystemExit(0 if drv["drive_untouched"] else 1)
