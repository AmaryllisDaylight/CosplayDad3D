#!/usr/bin/env python3
"""
Machine-Enforced Diminishing-Returns Circuit Breaker & Champion Ratchet
=======================================================================
Shared by all parallel CosplayDad3D R&D sprint workers so no autonomous loop
ever burns quota polishing noise or thrashing on repeated errors.

Verdicts returned by `evaluate(...)`:
  - `CONTINUE`                  : Keep iterating on next targeted improvement.
  - `PIVOT_REQUIRED`            : 2 consecutive low/zero-gain rounds -> MUST execute
                                  1 distinct architectural pivot (no tiny constant tweaks).
  - `STOP_CONVERGED`            : Floor gates PASS, best_score >= target_score, and
                                  marginal gain < 2.0 pts. Lock champion & finish.
  - `STOP_DIMINISHING_RETURNS`  : Pivot also gained < min_gain (3 low/zero rounds total).
                                  Lock champion, write WHY_STOPPED.md, emit DONE.json.
  - `STOP_THRASH`               : Same error signature repeated 3 consecutive rounds.
  - `STOP_EARLY_BLOCKED`        : No green R0 baseline within baseline_timeout_min or
                                  3 consecutive failed attempts before first green R0.
  - `STOP_BUDGET_CAP`           : Hit max_rounds (default 8) or max_wall_hours (2.5h).
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import shutil
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional


DEFAULT_CONFIG: Dict[str, Any] = {
    "target_score": 90.0,
    "converged_min_gain": 2.0,
    "min_gain": 1.5,
    "max_rounds": 8,
    "max_wall_hours": 2.5,
    "baseline_timeout_min": 45.0,
    "max_pivots": 1,
    "thrash_repeat_limit": 3,
}


def _now_iso() -> str:
    return dt.datetime.now().isoformat(timespec="seconds")


def _parse_iso(ts: str) -> dt.datetime:
    return dt.datetime.fromisoformat(ts)


def _load_jsonl(path: Path) -> List[Dict[str, Any]]:
    if not path.is_file():
        return []
    rows: List[Dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = line.strip()
        if line:
            rows.append(json.loads(line))
    return rows


def init_sprint(sprint_dir: Path, sprint_id: str, config: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Initialize sprint scratch directory, meta.json, and heartbeat."""
    sdir = Path(sprint_dir)
    sdir.mkdir(parents=True, exist_ok=True)
    (sdir / "champion").mkdir(parents=True, exist_ok=True)
    meta_p = sdir / "sprint_meta.json"
    cfg = {**DEFAULT_CONFIG, **(config or {})}
    if meta_p.is_file():
        meta = json.loads(meta_p.read_text(encoding="utf-8"))
        meta["config"] = {**cfg, **meta.get("config", {})}
    else:
        meta = {
            "sprint_id": sprint_id,
            "started_at": _now_iso(),
            "config": cfg,
        }
    meta_p.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    heartbeat(sdir, "init", f"Initialized {sprint_id}")
    return meta


def heartbeat(sprint_dir: Path, stage: str, message: str = "") -> None:
    sdir = Path(sprint_dir)
    sdir.mkdir(parents=True, exist_ok=True)
    hb = {"timestamp": _now_iso(), "stage": stage, "message": message}
    (sdir / "heartbeat.json").write_text(json.dumps(hb, indent=2), encoding="utf-8")


def record_round(
    sprint_dir: Path,
    round_id: str,
    score: float,
    floor_pass: bool,
    *,
    floor_details: Optional[Dict[str, Any]] = None,
    metrics: Optional[Dict[str, Any]] = None,
    error_sig: str = "",
    is_pivot: bool = False,
    hypothesis: str = "",
    notes: str = "",
    champion_files: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """
    Append one benchmarked round to `ledger.jsonl`, update the monotonic `champion.json`
    ratchet when this round strictly beats best_score with floor_pass=True, and return
    the circuit-breaker evaluation verdict.
    """
    sdir = Path(sprint_dir)
    sdir.mkdir(parents=True, exist_ok=True)
    ledger_p = sdir / "ledger.jsonl"
    champ_p = sdir / "champion.json"

    prev_champ: Optional[Dict[str, Any]] = (
        json.loads(champ_p.read_text(encoding="utf-8")) if champ_p.is_file() else None
    )
    prev_best = float(prev_champ["score"]) if prev_champ else -1.0
    score_f = round(float(score), 3)

    if floor_pass and (prev_champ is None or score_f > prev_best):
        decision = "KEEP"
        delta = round(score_f - prev_best, 3) if prev_champ is not None else score_f
    else:
        decision = "REVERT"
        delta = round(score_f - prev_best, 3) if prev_champ is not None else 0.0

    entry = {
        "timestamp": _now_iso(),
        "round_id": str(round_id),
        "score": score_f,
        "prev_best": prev_best if prev_champ is not None else None,
        "delta": delta,
        "floor_pass": bool(floor_pass),
        "decision": decision,
        "is_pivot": bool(is_pivot),
        "error_sig": str(error_sig or "").strip(),
        "hypothesis": str(hypothesis or "").strip(),
        "notes": str(notes or "").strip(),
        "floor_details": floor_details or {},
        "metrics": metrics or {},
    }
    with open(ledger_p, "a", encoding="utf-8") as fp:
        fp.write(json.dumps(entry) + "\n")

    if decision == "KEEP":
        saved_files: List[str] = []
        champ_dir = sdir / "champion"
        champ_dir.mkdir(parents=True, exist_ok=True)
        for src_str in champion_files or []:
            src = Path(src_str)
            if src.is_file():
                dst = champ_dir / src.name
                if src.resolve() != dst.resolve():
                    shutil.copy2(src, dst)
                saved_files.append(str(dst))
        champ_state = {
            "round_id": str(round_id),
            "score": score_f,
            "updated_at": entry["timestamp"],
            "metrics": metrics or {},
            "floor_details": floor_details or {},
            "saved_files": saved_files,
            "notes": entry["notes"],
        }
        champ_p.write_text(json.dumps(champ_state, indent=2), encoding="utf-8")

    verdict = evaluate(sdir)
    heartbeat(sdir, f"round_{round_id}", f"{decision} S={score_f:.2f} -> {verdict['verdict']}")
    return {"entry": entry, "evaluation": verdict}


def evaluate(sprint_dir: Path, config_override: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Deterministically evaluate Rules 1-5 on `ledger.jsonl` + `sprint_meta.json`."""
    sdir = Path(sprint_dir)
    meta_p = sdir / "sprint_meta.json"
    meta = json.loads(meta_p.read_text(encoding="utf-8")) if meta_p.is_file() else {}
    cfg = {**DEFAULT_CONFIG, **meta.get("config", {}), **(config_override or {})}

    rows = _load_jsonl(sdir / "ledger.jsonl")
    started_at = _parse_iso(meta["started_at"]) if meta.get("started_at") else dt.datetime.now()
    elapsed_min = max(0.0, (dt.datetime.now() - started_at).total_seconds() / 60.0)

    kept_rows = [r for r in rows if r.get("decision") == "KEEP"]
    best_row = kept_rows[-1] if kept_rows else None
    best_score = float(best_row["score"]) if best_row else 0.0
    best_round = str(best_row["round_id"]) if best_row else None
    rounds_completed = len(rows)
    pivots_used = sum(1 for r in rows if r.get("is_pivot"))

    # Count consecutive low/zero-gain rounds AFTER the first baseline R0 KEEP
    consec_low = 0
    if best_row is not None and rounds_completed >= 2:
        for r in reversed(rows[1:]):
            gain = float(r.get("delta", 0.0)) if r.get("decision") == "KEEP" else 0.0
            if gain < float(cfg["min_gain"]):
                consec_low += 1
            else:
                break

    # Count consecutive identical non-empty error signatures
    consec_same_err = 0
    last_err = ""
    if rows:
        last_err = str(rows[-1].get("error_sig") or "").strip()
        if last_err:
            for r in reversed(rows):
                if str(r.get("error_sig") or "").strip() == last_err:
                    consec_same_err += 1
                else:
                    break

    verdict = "CONTINUE"
    reason = "Proceed to next targeted improvement round."

    # Rule 5 (Fail-fast baseline): no green R0 within timeout or 3 failed pre-R0 attempts
    if best_row is None and (elapsed_min >= float(cfg["baseline_timeout_min"]) or rounds_completed >= 3):
        verdict = "STOP_EARLY_BLOCKED"
        reason = (
            f"No passing R0 baseline after {rounds_completed} attempts / {elapsed_min:.1f} min. "
            f"Last error: {last_err or 'floor_pass=False'}."
        )
    # Rule 3 (Thrash kill): same failure signature repeated 3x consecutively
    elif consec_same_err >= int(cfg["thrash_repeat_limit"]):
        verdict = "STOP_THRASH"
        reason = f"Same failure signature repeated {consec_same_err}x consecutively: {last_err!r}."
    # Rule 4 (Hard caps): max rounds or max wall-clock hours
    elif rounds_completed >= int(cfg["max_rounds"]) or elapsed_min >= float(cfg["max_wall_hours"]) * 60.0:
        verdict = "STOP_BUDGET_CAP"
        reason = (
            f"Reached hard budget cap (rounds={rounds_completed}/{cfg['max_rounds']}, "
            f"elapsed={elapsed_min:.1f}/{float(cfg['max_wall_hours']) * 60.0:.0f} min)."
        )
    # Rule 1 (Converged): target score met + marginal gain < converged_min_gain
    elif (
        best_row is not None
        and rounds_completed >= 2
        and best_score >= float(cfg["target_score"])
        and (
            rows[-1].get("decision") == "REVERT"
            or float(rows[-1].get("delta", 0.0)) < float(cfg["converged_min_gain"])
        )
    ):
        verdict = "STOP_CONVERGED"
        reason = (
            f"Target score reached ({best_score:.2f} >= {cfg['target_score']}) with "
            f"last marginal gain < {cfg['converged_min_gain']} pts."
        )
    # Rule 2 (Plateau + 1 mandatory architectural pivot -> diminishing returns stop)
    elif best_row is not None and rounds_completed >= 3 and consec_low >= 2:
        if pivots_used < int(cfg["max_pivots"]):
            verdict = "PIVOT_REQUIRED"
            reason = (
                f"{consec_low} consecutive rounds gained < +{cfg['min_gain']} pts. "
                f"Execute 1 architectural pivot (distinct algorithm/approach, is_pivot=True)."
            )
        elif consec_low >= 3 or (rows[-1].get("is_pivot") and (
            rows[-1].get("decision") == "REVERT" or float(rows[-1].get("delta", 0.0)) < float(cfg["min_gain"])
        )):
            verdict = "STOP_DIMINISHING_RETURNS"
            reason = (
                f"Diminishing returns after {pivots_used} pivot(s) and {consec_low} consecutive "
                f"rounds gaining < +{cfg['min_gain']} pts (peak champion={best_score:.2f} @ {best_round})."
            )

    return {
        "verdict": verdict,
        "should_stop": verdict.startswith("STOP_"),
        "reason": reason,
        "best_score": round(best_score, 3),
        "best_round": best_round,
        "rounds_completed": rounds_completed,
        "consecutive_low_gain": consec_low,
        "consecutive_same_error": consec_same_err,
        "pivots_used": pivots_used,
        "elapsed_min": round(elapsed_min, 2),
        "config": cfg,
    }


def write_done(
    sprint_dir: Path,
    sprint_id: str,
    status: str,
    summary: str,
    *,
    owned_files: Optional[List[str]] = None,
    tests_passed: int = 0,
    tests_failed: int = 0,
) -> Path:
    """Emit the canonical `DONE.json` sentinel consumed by the rolling supervisor."""
    sdir = Path(sprint_dir)
    ev = evaluate(sdir)
    champ_p = sdir / "champion.json"
    champ = json.loads(champ_p.read_text(encoding="utf-8")) if champ_p.is_file() else None
    done_payload = {
        "sprint_id": sprint_id,
        "finished_at": _now_iso(),
        "status": status,
        "verdict": ev["verdict"],
        "reason": ev["reason"],
        "best_score": ev["best_score"],
        "best_round": ev["best_round"],
        "rounds_completed": ev["rounds_completed"],
        "elapsed_min": ev["elapsed_min"],
        "tests_passed": int(tests_passed),
        "tests_failed": int(tests_failed),
        "owned_files": owned_files or [],
        "champion": champ,
        "summary": summary,
    }
    done_p = sdir / "DONE.json"
    done_p.write_text(json.dumps(done_payload, indent=2), encoding="utf-8")
    heartbeat(sdir, "done", f"Finished ({status}) best={ev['best_score']}")
    return done_p


def _cli() -> int:
    ap = argparse.ArgumentParser(description="Sprint Circuit Breaker CLI")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init")
    p_init.add_argument("--dir", required=True)
    p_init.add_argument("--id", required=True)
    p_init.add_argument("--target", type=float, default=90.0)
    p_init.add_argument("--max-rounds", type=int, default=8)
    p_init.add_argument("--max-hours", type=float, default=2.5)

    p_rec = sub.add_parser("record")
    p_rec.add_argument("--dir", required=True)
    p_rec.add_argument("--round", required=True)
    p_rec.add_argument("--score", type=float, required=True)
    p_rec.add_argument("--floor-pass", action="store_true")
    p_rec.add_argument("--pivot", action="store_true")
    p_rec.add_argument("--error-sig", default="")
    p_rec.add_argument("--hypothesis", default="")
    p_rec.add_argument("--notes", default="")

    p_ev = sub.add_parser("eval")
    p_ev.add_argument("--dir", required=True)

    p_done = sub.add_parser("done")
    p_done.add_argument("--dir", required=True)
    p_done.add_argument("--id", required=True)
    p_done.add_argument("--status", required=True)
    p_done.add_argument("--summary", required=True)
    p_done.add_argument("--tests-passed", type=int, default=0)
    p_done.add_argument("--tests-failed", type=int, default=0)

    args = ap.parse_args()
    if args.cmd == "init":
        res = init_sprint(
            Path(args.dir),
            args.id,
            {"target_score": args.target, "max_rounds": args.max_rounds, "max_wall_hours": args.max_hours},
        )
    elif args.cmd == "record":
        res = record_round(
            Path(args.dir),
            args.round,
            args.score,
            args.floor_pass,
            error_sig=args.error_sig,
            is_pivot=args.pivot,
            hypothesis=args.hypothesis,
            notes=args.notes,
        )
    elif args.cmd == "eval":
        res = evaluate(Path(args.dir))
    else:
        p = write_done(
            Path(args.dir),
            args.id,
            args.status,
            args.summary,
            tests_passed=args.tests_passed,
            tests_failed=args.tests_failed,
        )
        res = {"done_path": str(p)}
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(_cli())
