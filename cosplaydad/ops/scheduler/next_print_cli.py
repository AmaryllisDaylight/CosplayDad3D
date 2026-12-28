#!/usr/bin/env python3
"""
Crisp CLI for Zero-Idle Printer Scheduler (`next_print_cli.py`)
===============================================================
Designed for direct drop-in wiring into `cosplaydad/cli.py` as:
  - `cd3d next-print`
  - `cd3d queue`

Examples:
  python next_print_cli.py                                # Clock-aware Top 3 PRINT NOW + Top 3 FAST WINS
  python next_print_cli.py --window overnight             # Best 7-14h unattended overnight hero
  python next_print_cli.py --finish-by 22:00              # Fit exact clock deadline
  python next_print_cli.py --window weekend --hours 48    # 48h multi-job swap-minimized batch
  python next_print_cli.py --json                         # Structured JSON for Command Center UI
  python next_print_cli.py --open                         # Open top .3mf in OS / Explorer
  python next_print_cli.py queue start MW_203... --printer p2s
  python next_print_cli.py queue done MW_203... --actual-hours 2.1 --actual-grams 64 --fit-note "Silk PLA peg +0.05mm tight"
  python next_print_cli.py queue snooze MW_10... --days 7
  python next_print_cli.py queue skip MW_11... --reason "Needs H2S split first"
  python next_print_cli.py spools set p2s "PLA Matte Black" "PLA Basic Grey" "PLA Silk Gold" "PLA Basic White"
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable, Dict, Optional, Sequence

from cosplaydad.ops.scheduler.catalog_scanner import scan_catalog_snapshot
from cosplaydad.ops.scheduler.idle_printer_scheduler import IdlePrinterScheduler
from cosplaydad.ops.scheduler.state_ledger import SchedulerStateStore


def _open_file_os(path_str: str) -> bool:
    p = Path(path_str)
    if not p.exists():
        return False
    if os.name == "nt":
        os.startfile(str(p))  # type: ignore[attr-defined]
        return True
    subprocess.Popen(["xdg-open", str(p)])
    return True


def _format_human_next_print(res: Dict[str, Any]) -> str:
    lines: list[str] = []
    win = res["window"]
    lines.append("=" * 78)
    lines.append(f"  @CosplayDad3D ZERO-IDLE PRINT PICKER  |  Window: {win['name'].upper()} (max {win['max_hours']:.1f}h)")
    lines.append(f"  {win['description']}")
    lines.append("=" * 78)

    for pid, pr in res.get("printers", {}).items():
        spools_fmt = " | ".join(f"[{i+1}] {s}" for i, s in enumerate(pr.get("loaded_spools") or []))
        busy_tag = " [BUSY]" if pid in (res.get("busy_printers") or {}) else " [IDLE]"
        lines.append(f"  Printer {pid.upper()}{busy_tag}: {pr['display_name']}")
        lines.append(f"    AMS Spools: {spools_fmt}")
        lines.append(f"    Preset    : {pr['standard_preset']}")

    recs = res.get("recommendations") or []
    lines.append(f"\n>>> PRINT RIGHT NOW (Top {len(recs)} of {res['candidates_eligible']} eligible):")
    if not recs:
        lines.append("  (No unprinted .3mf candidates fit this window & printer constraints.)")
    for r in recs:
        sp = r["spool_plan"]
        lines.append(
            f"  #{r['rank']} [{r['printer_id'].upper()}] {r['title']} ({r['code']})"
        )
        lines.append(
            f"      Time   : {r['job_hours']:.2f}h ({r['plate_note']})  |  Finishes: {r['finish_label']}  |  Fill: {r['window_fill_pct']:.0f}%"
        )
        lines.append(
            f"      Score  : Composite {r['composite_score']:.1f} (ROI {r['roi_score']:.1f})  |  ~{r['est_grams']:.0f}g  |  Cal x{r['calibration_factor']:.2f}"
        )
        lines.append(f"      AMS    : {sp['match_summary']}")
        lines.append(f"      .3MF   : {r['tmf_path']}")
        if r.get("fit_check_notes"):
            lines.append(f"      Notes  : {'; '.join(r['fit_check_notes'])}")
        if r.get("clearance_advisories"):
            lines.append(f"      FitTip : {'; '.join(r['clearance_advisories'])}")

    fws = res.get("fast_wins") or []
    lines.append(f"\n>>> ALREADY PRINTED — ZERO-PRINT FAST WINS (Top {len(fws)}):")
    if not fws:
        lines.append("  (None currently pending upload.)")
    for fw in fws:
        lines.append(
            f"  #{fw['rank']} [{fw['stage'].upper()}] {fw['title']} ({fw['code']}) — ROI {fw['roi_score']:.1f} | {fw['real_photos']} photos"
        )
        lines.append(f"      Action : {fw['next_action']}")
        lines.append(f"      Folder : {fw['folder_path']}")

    lines.append(
        f"\n  [Catalog: {res['candidates_evaluated']} printable scanned | Calibration samples: {res['calibration_samples']}]"
    )
    return "\n".join(lines)


def _format_human_weekend(sched: Dict[str, Any]) -> str:
    lines: list[str] = []
    lines.append("=" * 78)
    lines.append(
        f"  @CosplayDad3D WEEKEND BATCH SCHEDULE ({sched['horizon_hours']:.0f}h | Printers: {', '.join(p.upper() for p in sched['printer_ids'])})"
    )
    lines.append(
        f"  Utilization: {sched['utilization_pct']:.1f}% ({sched['total_print_hours']:.1f}h / {sched['available_hours']:.1f}h)  |  "
        f"Total ROI: {sched['total_roi']:.1f}  |  Spool Swaps: {sched['total_spool_swaps']} ({sched['zero_swap_jobs']} zero-swap jobs)"
    )
    lines.append("=" * 78)
    for s in sched.get("slots") or []:
        lines.append(
            f"  {s['seq']:2d}. [{s['printer_id'].upper()} | {s['slot_type']:<9}] {s['title']} ({s['job_hours']:.1f}h, ~{s['est_grams']:.0f}g, ROI {s['roi_score']:.1f})"
        )
        lines.append(f"      Window : {s['start_time']} -> {s['finish_time']}")
        lines.append(f"      AMS    : {s['spool_plan']['match_summary']}")
        lines.append(f"      .3MF   : {s['tmf_path']}")
    return "\n".join(lines)


def _build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        prog="cd3d next-print",
        description="Zero-Idle Printer Scheduler, AMS Spool Minimizer & Print-Back Telemetry CLI",
    )
    ap.add_argument("--state-dir", type=Path, default=None, help="Local state directory (never on Drive)")
    ap.add_argument("--drive-root", type=Path, default=None, help="Override read-only Drive root")
    ap.add_argument("--catalog-json", type=Path, default=None, help="Override read-only catalog_master.json path")
    ap.add_argument("--roi-json", type=Path, default=None, help="Ingest external print_roi_scorer JSON output")
    ap.add_argument("--no-roi-scorer", action="store_true", help="Disable live print_roi_scorer enrichment (heuristic-only offline mode)")
    ap.add_argument("--now", type=str, default=None, help="Override current ISO datetime (for simulation/testing)")
    ap.add_argument("--json", action="store_true", help="Output structured JSON for Command Center UI")

    # Top-level next-print flags (work directly without subcommand!)
    ap.add_argument(
        "--window",
        default="auto",
        choices=("auto", "quick", "daytime", "overnight", "weekend", "custom"),
        help="Target time window preset",
    )
    ap.add_argument("--max-hours", type=float, default=None, help="Hard max print duration in hours")
    ap.add_argument("--finish-by", type=str, default=None, help="Hard finish clock deadline HH:MM (24h)")
    ap.add_argument("--hours", type=float, default=36.0, help="Weekend horizon in hours (24–48h)")
    ap.add_argument("--printer", default="p2s", help="Printer ID (p2s, a1m, or all)")
    ap.add_argument("--top", type=int, default=3, help="Number of top recommendations to display")
    ap.add_argument("--whole-kit", action="store_true", help="Require full multi-plate kit to fit window")
    ap.add_argument(
        "--include-velvetcaliper",
        action="store_true",
        help="Opt-in to include Nora/VelvetCaliper MW_100-117 kits (filtered out by default)",
    )
    ap.add_argument("--open", dest="open_top", action="store_true", help="Open top recommended .3mf file")

    sub = ap.add_subparsers(dest="subcmd")

    # `queue` subcommand
    p_q = sub.add_parser("queue", help="Manage persistent print queue state & telemetry")
    q_sub = p_q.add_subparsers(dest="q_action", required=True)

    p_start = q_sub.add_parser("start", help="Mark a model as currently printing")
    p_start.add_argument("model_id")
    p_start.add_argument("--printer", default="p2s")
    p_start.add_argument("--est-hours", type=float, default=0.0)
    p_start.add_argument("--est-grams", type=float, default=0.0)
    p_start.add_argument("--material", default="PLA")
    p_start.add_argument("--band", default="hero_cosplay")

    p_done = q_sub.add_parser("done", help="Mark a print finished & log empirical print-back telemetry")
    p_done.add_argument("model_id")
    p_done.add_argument("--printer", default=None)
    p_done.add_argument("--actual-hours", type=float, default=None)
    p_done.add_argument("--actual-grams", type=float, default=None)
    p_done.add_argument("--est-hours", type=float, default=None)
    p_done.add_argument("--est-grams", type=float, default=None)
    p_done.add_argument("--material", default=None)
    p_done.add_argument("--band", default=None)
    p_done.add_argument("--fit-note", default="")
    p_done.add_argument("--failed", action="store_true")

    p_snooze = q_sub.add_parser("snooze", help="Temporarily hide a model from recommendations")
    p_snooze.add_argument("model_id")
    p_snooze.add_argument("--days", type=float, default=7.0)
    p_snooze.add_argument("--reason", default="")

    p_skip = q_sub.add_parser("skip", help="Skip a model with a recorded reason")
    p_skip.add_argument("model_id")
    p_skip.add_argument("--reason", default="")

    q_sub.add_parser("status", help="Show active in-progress, snoozed, skipped & completed counts")
    q_sub.add_parser("calibration", help="Show empirical print-back calibration summary")

    # `spools` subcommand
    p_sp = sub.add_parser("spools", help="Inspect or update loaded AMS spools")
    sp_sub = p_sp.add_subparsers(dest="sp_action", required=True)
    sp_sub.add_parser("show", help="Show loaded AMS spools for all printers")
    p_set = sp_sub.add_parser("set", help="Set loaded AMS spools for a printer")
    p_set.add_argument("printer_id")
    p_set.add_argument("spools", nargs="+")

    # `fleet` subcommand
    p_fl = sub.add_parser("fleet", help="Inspect configured printer fleet")
    fl_sub = p_fl.add_subparsers(dest="fl_action", required=True)
    fl_sub.add_parser("show", help="Show printer fleet")

    return ap


def main(
    argv: Optional[Sequence[str]] = None,
    *,
    open_hook: Optional[Callable[[str], bool]] = None,
) -> int:
    ap = _build_parser()
    args = ap.parse_args(list(argv) if argv is not None else None)
    now_dt = dt.datetime.fromisoformat(args.now) if args.now else None
    store = SchedulerStateStore(state_dir=args.state_dir)

    # Queue / Spools / Fleet management commands (instant — no Drive scan required!)
    if args.subcmd == "spools":
        if args.sp_action == "show":
            fleet = store.load_fleet()
            out = {k: v.loaded_spools for k, v in fleet.items()}
            if args.json:
                print(json.dumps(out, indent=2))
            else:
                for pid, sp in out.items():
                    print(f"{pid.upper()}: " + " | ".join(f"[{i+1}] {s}" for i, s in enumerate(sp)))
            return 0
        if args.sp_action == "set":
            pr = store.set_spools(args.printer_id, args.spools)
            if args.json:
                print(json.dumps(pr.to_dict(), indent=2))
            else:
                print(f"Updated {pr.printer_id.upper()} AMS spools: " + " | ".join(f"[{i+1}] {s}" for i, s in enumerate(pr.loaded_spools)))
            return 0

    if args.subcmd == "fleet":
        fleet = store.load_fleet()
        if args.json:
            print(json.dumps({k: v.to_dict() for k, v in fleet.items()}, indent=2))
        else:
            for pid, pr in fleet.items():
                bx, by, bz = pr.bed_mm
                print(f"{pid.upper():<5} {pr.display_name} | Bed {bx:.0f}x{by:.0f}x{bz:.0f}mm | AMS {pr.ams_slots} slots | {pr.standard_preset}")
        return 0

    if args.subcmd == "queue":
        if args.q_action == "start":
            rec = store.mark_started(
                args.model_id,
                args.printer,
                est_hours=args.est_hours,
                est_grams=args.est_grams,
                material=args.material,
                series_band=args.band,
                now=now_dt,
            )
            print(json.dumps(rec, indent=2) if args.json else f"Started {rec['model_id']} on {rec['printer_id'].upper()} at {rec['started_at']}")
            return 0
        if args.q_action == "done":
            rec, cal = store.mark_done(
                args.model_id,
                printer_id=args.printer,
                actual_hours=args.actual_hours,
                actual_grams=args.actual_grams,
                est_hours=args.est_hours,
                est_grams=args.est_grams,
                material=args.material,
                series_band=args.band,
                fit_note=args.fit_note,
                success=not args.failed,
                now=now_dt,
            )
            payload = {"record": rec, "calibration": cal.to_dict()}
            if args.json:
                print(json.dumps(payload, indent=2))
            else:
                print(
                    f"Completed {rec['model_id']} on {rec['printer_id'].upper()} "
                    f"(actual={rec['actual_hours']}h / {rec['actual_grams']}g) -> "
                    f"Global cal: time x{cal.global_time_ratio:.3f}, grams x{cal.global_gram_ratio:.3f} (n={cal.sample_count})"
                )
            return 0
        if args.q_action == "snooze":
            rec = store.mark_snooze(args.model_id, days=args.days, reason=args.reason, now=now_dt)
            print(json.dumps(rec, indent=2) if args.json else f"Snoozed {rec['model_id']} until {rec['until']}")
            return 0
        if args.q_action == "skip":
            rec = store.mark_skip(args.model_id, reason=args.reason, now=now_dt)
            print(json.dumps(rec, indent=2) if args.json else f"Skipped {rec['model_id']} ({rec['reason'] or 'no reason'})")
            return 0
        if args.q_action == "status":
            st = store.load_queue_state()
            print(json.dumps(st, indent=2) if args.json else (
                f"In Progress: {len(st['in_progress'])} | Completed: {len(st['completed'])} | "
                f"Snoozed: {len(st['snoozed'])} | Skipped: {len(st['skipped'])}"
            ))
            return 0
        if args.q_action == "calibration":
            cal = store.load_calibration_summary()
            print(json.dumps(cal.to_dict(), indent=2) if args.json else (
                f"Calibration ({cal.method}, n={cal.sample_count}): "
                f"global time x{cal.global_time_ratio:.3f}, grams x{cal.global_gram_ratio:.3f}, "
                f"clearance advisories: {len(cal.clearance_offsets_mm)}"
            ))
            return 0

    # Default scheduling query (`next-print` or `weekend`)
    snap = scan_catalog_snapshot(
        drive_root=args.drive_root,
        catalog_path=args.catalog_json,
        roi_scorer_json=args.roi_json,
        include_velvetcaliper=args.include_velvetcaliper,
        cache_dir=store.state_dir / "cache",
        use_roi_scorer=not bool(args.no_roi_scorer),
    )
    sched = IdlePrinterScheduler(snap, state_store=store)

    if args.window == "weekend":
        if str(args.printer).strip().lower() == "all":
            plan = sched.plan_fleet_weekend_batch(
                horizon_hours=args.hours,
                whole_kit=args.whole_kit,
                include_velvetcaliper=args.include_velvetcaliper,
                now=now_dt,
            )
        else:
            plan = sched.plan_weekend_batch(
                horizon_hours=args.hours,
                printer_id=args.printer,
                whole_kit=args.whole_kit,
                include_velvetcaliper=args.include_velvetcaliper,
                now=now_dt,
            )
        payload = plan.to_dict()
        print(json.dumps(payload, indent=2) if args.json else _format_human_weekend(payload))
        return 0

    res = sched.recommend_next(
        window=args.window,
        max_hours=args.max_hours,
        finish_by=args.finish_by,
        printer_id=args.printer,
        top_n=args.top,
        whole_kit=args.whole_kit,
        include_velvetcaliper=args.include_velvetcaliper,
        now=now_dt,
    )

    if args.open_top and res.get("recommendations"):
        top_path = res["recommendations"][0]["tmf_path"]
        opener = open_hook or _open_file_os
        res["opened_path"] = top_path if opener(top_path) else ""

    if args.json:
        print(json.dumps(res, indent=2))
    else:
        print(_format_human_next_print(res))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
