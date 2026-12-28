"""
Persistent Queue State, Printer Fleet & Print-Back Calibration Ledger
=====================================================================
Manages strictly LOCAL state files (never touching Google Drive):
  - `printer_fleet.json`       : Configured printers, beds, standard presets & AMS spools
  - `queue_state.json`         : Active in-progress jobs, completed IDs, snoozed & skipped items
  - `print_feedback.jsonl`     : Append-only empirical print-back log (actual vs est hours/grams, fit notes)
  - `calibration_summary.json` : Derived time/gram multipliers & material clearance offsets

Supports full lifecycle operations:
  `start`, `done`, `snooze`, `skip`, `unskip`, `set_spools`, `get_calibration`, `calibrate_estimate`.
"""

from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from filament_engine import normalize_filament, normalize_spool_list
from schemas import CalibrationSummary, PrinterSpec, default_printer_fleet


def default_state_dir() -> Path:
    """
    Resolve a safe local state directory strictly inside the sprint staging sandbox
    (never inside Google Drive or forbidden repo directories during Wave A).
    """
    here = Path(__file__).resolve()
    ws_root = here.parents[3]
    staging = ws_root / "_local_blitz_staging" / "fb_s1_05_idle_printer_scheduler" / "state"
    staging.mkdir(parents=True, exist_ok=True)
    return staging


# Natural-language clearance note parser (R0 regex baseline; expanded in R3)
_CLEARANCE_NUM_RE = re.compile(
    r"(?P<sign>[+-])?\s*(?P<val>\d+(?:\.\d+)?)\s*mm\b",
    re.IGNORECASE,
)
_TIGHT_RE = re.compile(r"\b(tight|snug|binding|binds|stiff|too\s+small|won'?t\s+fit|forced)\b", re.I)
_LOOSE_RE = re.compile(r"\b(loose|sloppy|rattl\w*|wobbl\w*|too\s+big|falls\s+out)\b", re.I)
_JOINT_RE = re.compile(r"\b(peg|pin|dowel|snap|thread|screw|hinge|lid|cap|socket|magnet|clip|joint)\b", re.I)


def parse_fit_note(fit_note: str, default_material: str = "PLA") -> Optional[Dict[str, Any]]:
    """
    Extract structured clearance feedback from a real print fit note like:
      - "Silk PLA peg +0.05mm tight"
      - "Matte PLA snap loose -0.04mm"
      - "PETG thread tight"
    Positive `recommended_clearance_delta_mm` means ADD clearance (was tight).
    Negative `recommended_clearance_delta_mm` means REDUCE clearance (was loose).
    """
    note = str(fit_note or "").strip()
    if not note:
        return None

    fil = normalize_filament(note)
    # Use material + finish key (e.g., "PLA Silk", "PLA Matte", "PETG")
    mat_key = f"{fil.material} {fil.finish}" if fil.finish in ("Silk", "Matte", "Tough") else fil.material
    if not re.search(r"\b(pla|petg|abs|asa|tpu|silk|matte|tough)\b", note, re.I):
        mat_key = default_material

    joint_m = _JOINT_RE.search(note)
    joint = joint_m.group(1).lower() if joint_m else "general"

    is_tight = bool(_TIGHT_RE.search(note))
    is_loose = bool(_LOOSE_RE.search(note))

    num_m = _CLEARANCE_NUM_RE.search(note)
    if num_m:
        mag = float(num_m.group("val"))
        sign_str = num_m.group("sign") or ""
        if is_tight and not is_loose:
            delta = abs(mag)
        elif is_loose and not is_tight:
            delta = -abs(mag)
        elif sign_str == "-":
            delta = -abs(mag)
        else:
            delta = abs(mag)
    elif is_tight:
        delta = 0.04
    elif is_loose:
        delta = -0.04
    else:
        return None

    return {
        "material_key": mat_key,
        "joint": joint,
        "direction": "tight" if delta > 0 else "loose",
        "recommended_clearance_delta_mm": round(delta, 4),
        "raw_note": note,
    }


class SchedulerStateStore:
    """Manages persistent local queue state, fleet config, and empirical calibration."""

    def __init__(self, state_dir: Optional[Path] = None) -> None:
        self.state_dir = Path(state_dir) if state_dir else default_state_dir()
        self.state_dir.mkdir(parents=True, exist_ok=True)
        self.fleet_path = self.state_dir / "printer_fleet.json"
        self.queue_path = self.state_dir / "queue_state.json"
        self.feedback_path = self.state_dir / "print_feedback.jsonl"
        self.calibration_path = self.state_dir / "calibration_summary.json"

    # ------------------------------------------------------------------
    # Printer Fleet & AMS Spools
    # ------------------------------------------------------------------

    def load_fleet(self) -> Dict[str, PrinterSpec]:
        if not self.fleet_path.is_file():
            fleet = default_printer_fleet()
            self.save_fleet(fleet)
            return fleet
        raw = json.loads(self.fleet_path.read_text(encoding="utf-8"))
        printers_raw = raw.get("printers") if isinstance(raw, dict) and "printers" in raw else raw
        fleet: Dict[str, PrinterSpec] = {}
        if isinstance(printers_raw, dict):
            for k, v in printers_raw.items():
                if isinstance(v, dict):
                    v.setdefault("printer_id", k)
                    fleet[k.lower()] = PrinterSpec.from_dict(v)
        return fleet or default_printer_fleet()

    def save_fleet(self, fleet: Dict[str, PrinterSpec]) -> Path:
        payload = {
            "schema_version": "1.0",
            "updated_at": dt.datetime.now().isoformat(timespec="seconds"),
            "printers": {k.lower(): v.to_dict() for k, v in fleet.items()},
        }
        self.fleet_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return self.fleet_path

    def set_spools(self, printer_id: str, spools: Sequence[str]) -> PrinterSpec:
        fleet = self.load_fleet()
        pid = printer_id.strip().lower()
        if pid not in fleet:
            raise KeyError(f"Unknown printer '{printer_id}'. Available: {sorted(fleet.keys())}")
        printer = fleet[pid]
        norm = normalize_spool_list(spools, max_slots=printer.ams_slots)
        if not norm:
            raise ValueError("Must specify at least 1 spool.")
        printer.loaded_spools = norm
        self.save_fleet(fleet)
        return printer

    # ------------------------------------------------------------------
    # Persistent Queue State (`queue_state.json`)
    # ------------------------------------------------------------------

    def load_queue_state(self) -> Dict[str, Any]:
        if not self.queue_path.is_file():
            return {
                "schema_version": "1.0",
                "updated_at": dt.datetime.now().isoformat(timespec="seconds"),
                "in_progress": {},
                "completed": {},
                "snoozed": {},
                "skipped": {},
            }
        data = json.loads(self.queue_path.read_text(encoding="utf-8"))
        for key in ("in_progress", "completed", "snoozed", "skipped"):
            data.setdefault(key, {})
        return data

    def save_queue_state(self, state: Dict[str, Any]) -> Path:
        state["updated_at"] = dt.datetime.now().isoformat(timespec="seconds")
        self.queue_path.write_text(json.dumps(state, indent=2), encoding="utf-8")
        return self.queue_path

    def mark_started(
        self,
        model_id: str,
        printer_id: str = "p2s",
        *,
        est_hours: float = 0.0,
        est_grams: float = 0.0,
        material: str = "PLA",
        series_band: str = "hero_cosplay",
        plate_index: int = 1,
        now: Optional[dt.datetime] = None,
    ) -> Dict[str, Any]:
        ts = now or dt.datetime.now()
        state = self.load_queue_state()
        entry = {
            "model_id": model_id,
            "printer_id": printer_id.strip().lower(),
            "started_at": ts.isoformat(timespec="seconds"),
            "est_hours": round(float(est_hours), 3),
            "est_grams": round(float(est_grams), 2),
            "material": material,
            "series_band": series_band,
            "plate_index": int(plate_index),
        }
        state["in_progress"][model_id] = entry
        state["snoozed"].pop(model_id, None)
        state["skipped"].pop(model_id, None)
        self.save_queue_state(state)
        return entry

    def mark_done(
        self,
        model_id: str,
        *,
        printer_id: Optional[str] = None,
        actual_hours: Optional[float] = None,
        actual_grams: Optional[float] = None,
        est_hours: Optional[float] = None,
        est_grams: Optional[float] = None,
        material: Optional[str] = None,
        series_band: Optional[str] = None,
        fit_note: str = "",
        success: bool = True,
        now: Optional[dt.datetime] = None,
    ) -> Tuple[Dict[str, Any], CalibrationSummary]:
        ts = now or dt.datetime.now()
        state = self.load_queue_state()
        active = state["in_progress"].pop(model_id, None) or {}

        pid = (printer_id or active.get("printer_id") or "p2s").strip().lower()
        e_hrs = float(est_hours if est_hours is not None else active.get("est_hours", 0.0) or 0.0)
        e_g = float(est_grams if est_grams is not None else active.get("est_grams", 0.0) or 0.0)
        mat = str(material or active.get("material") or "PLA")
        band = str(series_band or active.get("series_band") or "hero_cosplay")

        # If actual_hours wasn't explicitly passed but job was started earlier, derive elapsed hours
        a_hrs = actual_hours
        if a_hrs is None and active.get("started_at"):
            try:
                dt_start = dt.datetime.fromisoformat(active["started_at"])
                elapsed = (ts - dt_start).total_seconds() / 3600.0
                if elapsed > 0.05:
                    a_hrs = round(elapsed, 3)
            except Exception:
                pass

        done_record = {
            "timestamp": ts.isoformat(timespec="seconds"),
            "model_id": model_id,
            "printer_id": pid,
            "material": mat,
            "series_band": band,
            "est_hours": round(e_hrs, 3) if e_hrs > 0 else None,
            "actual_hours": round(float(a_hrs), 3) if a_hrs is not None and a_hrs > 0 else None,
            "est_grams": round(e_g, 2) if e_g > 0 else None,
            "actual_grams": round(float(actual_grams), 2) if actual_grams is not None and actual_grams > 0 else None,
            "fit_note": str(fit_note or "").strip(),
            "parsed_clearance": parse_fit_note(fit_note, default_material=mat),
            "success": bool(success),
        }

        state["completed"][model_id] = {
            "completed_at": done_record["timestamp"],
            "printer_id": pid,
            "actual_hours": done_record["actual_hours"],
            "actual_grams": done_record["actual_grams"],
            "fit_note": done_record["fit_note"],
            "success": bool(success),
        }
        state["snoozed"].pop(model_id, None)
        state["skipped"].pop(model_id, None)
        self.save_queue_state(state)

        with open(self.feedback_path, "a", encoding="utf-8") as fp:
            fp.write(json.dumps(done_record) + "\n")

        summary = self.rebuild_calibration_summary()
        return done_record, summary

    def mark_snooze(
        self,
        model_id: str,
        days: float = 7.0,
        reason: str = "",
        now: Optional[dt.datetime] = None,
    ) -> Dict[str, Any]:
        ts = now or dt.datetime.now()
        until = ts + dt.timedelta(days=float(days))
        state = self.load_queue_state()
        entry = {
            "model_id": model_id,
            "snoozed_at": ts.isoformat(timespec="seconds"),
            "until": until.isoformat(timespec="seconds"),
            "days": float(days),
            "reason": str(reason or "").strip(),
        }
        state["snoozed"][model_id] = entry
        self.save_queue_state(state)
        return entry

    def mark_skip(
        self,
        model_id: str,
        reason: str = "",
        now: Optional[dt.datetime] = None,
    ) -> Dict[str, Any]:
        ts = now or dt.datetime.now()
        state = self.load_queue_state()
        entry = {
            "model_id": model_id,
            "skipped_at": ts.isoformat(timespec="seconds"),
            "reason": str(reason or "").strip(),
        }
        state["skipped"][model_id] = entry
        state["in_progress"].pop(model_id, None)
        self.save_queue_state(state)
        return entry

    def active_suppressed_ids(self, now: Optional[dt.datetime] = None) -> Dict[str, str]:
        """Return `{model_id: reason}` for models currently excluded from next-print picking."""
        ts = now or dt.datetime.now()
        state = self.load_queue_state()
        suppressed: Dict[str, str] = {}
        for mid, info in state.get("in_progress", {}).items():
            suppressed[mid] = f"in_progress on {info.get('printer_id', '?')}"
        for mid, info in state.get("completed", {}).items():
            if info.get("success", True):
                suppressed[mid] = "completed"
        for mid, info in state.get("skipped", {}).items():
            suppressed[mid] = f"skipped ({info.get('reason') or 'no reason'})"
        for mid, info in state.get("snoozed", {}).items():
            until_str = info.get("until")
            if until_str:
                try:
                    if dt.datetime.fromisoformat(until_str) > ts:
                        suppressed[mid] = f"snoozed until {until_str}"
                except Exception:
                    pass
        return suppressed

    def busy_printers(self) -> Dict[str, Dict[str, Any]]:
        """Map `printer_id -> active job info` for currently printing machines."""
        state = self.load_queue_state()
        busy: Dict[str, Dict[str, Any]] = {}
        for mid, info in state.get("in_progress", {}).items():
            pid = str(info.get("printer_id") or "").lower()
            if pid:
                busy[pid] = {**info, "model_id": mid}
        return busy

    # ------------------------------------------------------------------
    # Print-Back Telemetry & Calibration (`print_feedback.jsonl` -> `calibration_summary.json`)
    # ------------------------------------------------------------------

    def load_feedback_records(self) -> List[Dict[str, Any]]:
        if not self.feedback_path.is_file():
            return []
        rows: List[Dict[str, Any]] = []
        for line in self.feedback_path.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = line.strip()
            if line:
                try:
                    rows.append(json.loads(line))
                except Exception:
                    continue
        return rows

    def rebuild_calibration_summary(self) -> CalibrationSummary:
        """
        Aggregate real print outcomes into `calibration_summary.json`.
        R0 uses clamped sample mean per bucket; upgraded to Hierarchical Empirical Bayes
        shrinkage in R3 for tighter small-sample stability and faster convergence.
        """
        rows = [r for r in self.load_feedback_records() if r.get("success", True)]

        def _agg(subset: List[Dict[str, Any]]) -> Dict[str, Any]:
            t_ratios: List[float] = []
            g_ratios: List[float] = []
            for r in subset:
                eh, ah = r.get("est_hours"), r.get("actual_hours")
                if eh and ah and float(eh) > 0 and float(ah) > 0:
                    ratio = max(0.4, min(2.5, float(ah) / float(eh)))
                    t_ratios.append(ratio)
                eg, ag = r.get("est_grams"), r.get("actual_grams")
                if eg and ag and float(eg) > 0 and float(ag) > 0:
                    ratio = max(0.4, min(2.5, float(ag) / float(eg)))
                    g_ratios.append(ratio)
            return {
                "n_time": len(t_ratios),
                "time_ratio": round(sum(t_ratios) / len(t_ratios), 4) if t_ratios else 1.0,
                "n_grams": len(g_ratios),
                "gram_ratio": round(sum(g_ratios) / len(g_ratios), 4) if g_ratios else 1.0,
            }

        glob = _agg(rows)
        by_printer: Dict[str, Dict[str, Any]] = {}
        by_material: Dict[str, Dict[str, Any]] = {}
        by_band: Dict[str, Dict[str, Any]] = {}
        by_pm: Dict[str, Dict[str, Any]] = {}

        for key_name, target, fn in (
            ("printer_id", by_printer, lambda r: str(r.get("printer_id") or "p2s").lower()),
            ("material", by_material, lambda r: str(r.get("material") or "PLA").strip()),
            ("series_band", by_band, lambda r: str(r.get("series_band") or "hero_cosplay").strip()),
            ("pm", by_pm, lambda r: f"{str(r.get('printer_id') or 'p2s').lower()}::{str(r.get('material') or 'PLA').strip()}"),
        ):
            groups: Dict[str, List[Dict[str, Any]]] = {}
            for r in rows:
                groups.setdefault(fn(r), []).append(r)
            for gk, grp in groups.items():
                target[gk] = _agg(grp)

        # Aggregate clearance notes per material_key
        clearance_buckets: Dict[str, List[Dict[str, Any]]] = {}
        for r in rows:
            pc = r.get("parsed_clearance") or parse_fit_note(r.get("fit_note", ""), str(r.get("material") or "PLA"))
            if pc:
                clearance_buckets.setdefault(pc["material_key"], []).append(pc)

        clearance_offsets: Dict[str, Dict[str, Any]] = {}
        for mkey, items in clearance_buckets.items():
            deltas = [float(x["recommended_clearance_delta_mm"]) for x in items]
            avg_d = round(sum(deltas) / len(deltas), 4)
            joints = sorted({x["joint"] for x in items})
            clearance_offsets[mkey] = {
                "samples": len(items),
                "recommended_clearance_delta_mm": avg_d,
                "joints": joints,
                "latest_note": items[-1]["raw_note"],
                "advisory": (
                    f"{mkey}: adjust {'/'.join(joints)} clearance by {avg_d:+.3f}mm "
                    f"(based on {len(items)} print{'s' if len(items) != 1 else ''})"
                ),
            }

        summary = CalibrationSummary(
            updated_at=dt.datetime.now().isoformat(timespec="seconds"),
            sample_count=len(rows),
            global_time_ratio=glob["time_ratio"],
            global_gram_ratio=glob["gram_ratio"],
            by_printer=by_printer,
            by_material=by_material,
            by_series_band=by_band,
            by_printer_material=by_pm,
            clearance_offsets_mm=clearance_offsets,
            method="sample_mean_r0",
        )
        self.calibration_path.write_text(json.dumps(summary.to_dict(), indent=2), encoding="utf-8")
        return summary

    def load_calibration_summary(self) -> CalibrationSummary:
        if self.calibration_path.is_file():
            try:
                raw = json.loads(self.calibration_path.read_text(encoding="utf-8"))
                return CalibrationSummary(
                    updated_at=str(raw.get("updated_at") or ""),
                    sample_count=int(raw.get("sample_count", 0)),
                    global_time_ratio=float(raw.get("global_time_ratio", 1.0)),
                    global_gram_ratio=float(raw.get("global_gram_ratio", 1.0)),
                    by_printer=dict(raw.get("by_printer") or {}),
                    by_material=dict(raw.get("by_material") or {}),
                    by_series_band=dict(raw.get("by_series_band") or {}),
                    by_printer_material=dict(raw.get("by_printer_material") or {}),
                    clearance_offsets_mm=dict(raw.get("clearance_offsets_mm") or {}),
                    method=str(raw.get("method") or "sample_mean_r0"),
                )
            except Exception:
                pass
        return self.rebuild_calibration_summary()

    def get_calibration_multipliers(
        self,
        printer_id: str,
        material: str,
        series_band: str = "hero_cosplay",
        summary: Optional[CalibrationSummary] = None,
    ) -> Tuple[float, float, List[str]]:
        """Return `(time_multiplier, gram_multiplier, clearance_advisories)`."""
        cal = summary or self.load_calibration_summary()
        pid = printer_id.strip().lower()
        mat = str(material or "PLA").strip()
        pm_key = f"{pid}::{mat}"

        # R0 hierarchy: printer+material -> material -> printer -> global
        t_mult = cal.global_time_ratio
        g_mult = cal.global_gram_ratio
        if pm_key in cal.by_printer_material and cal.by_printer_material[pm_key].get("n_time", 0) >= 2:
            t_mult = float(cal.by_printer_material[pm_key]["time_ratio"])
        elif mat in cal.by_material and cal.by_material[mat].get("n_time", 0) >= 2:
            t_mult = float(cal.by_material[mat]["time_ratio"])
        elif pid in cal.by_printer and cal.by_printer[pid].get("n_time", 0) >= 2:
            t_mult = float(cal.by_printer[pid]["time_ratio"])

        if pm_key in cal.by_printer_material and cal.by_printer_material[pm_key].get("n_grams", 0) >= 2:
            g_mult = float(cal.by_printer_material[pm_key]["gram_ratio"])
        elif mat in cal.by_material and cal.by_material[mat].get("n_grams", 0) >= 2:
            g_mult = float(cal.by_material[mat]["gram_ratio"])
        elif pid in cal.by_printer and cal.by_printer[pid].get("n_grams", 0) >= 2:
            g_mult = float(cal.by_printer[pid]["gram_ratio"])

        advisories: List[str] = []
        mat_low = mat.lower()
        for mkey, info in cal.clearance_offsets_mm.items():
            if mkey.lower() in mat_low or mat_low in mkey.lower():
                advisories.append(str(info.get("advisory") or ""))
        return round(t_mult, 4), round(g_mult, 4), [a for a in advisories if a]
