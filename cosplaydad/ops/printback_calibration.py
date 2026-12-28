#!/usr/bin/env python3
"""
Empirical Printer & Filament Clearance Calibration Engine (`printback_calibration.py`)
======================================================================================
Closes the empirical print-back hardware calibration loop by ingesting Stage-1
`print_feedback.jsonl` (written by `SchedulerStateStore.mark_done`) and computing
**Hierarchical Empirical Bayes + Time-Decayed EWMA + Robust Huber/Tukey M-Estimator**
calibrated multipliers, clearance offsets, and safe geometric limits per
`(printer, nozzle_mm, material_family)` (and joint sub-buckets):

  - `time_multiplier`      : actual vs sliced print duration ratio (outlier & abort proof)
  - `grams_multiplier`     : actual vs sliced filament grams ratio
  - `clearance_offset_mm`  : printer + nozzle + material + joint clearance offset
  - `overhang_safe_deg`    : conservative empirical support-free overhang angle limit
  - `min_wall_mm`          : empirical minimum safe wall thickness (>= 2 * nozzle_mm floor)

Public APIs for `dfam`, `printcraft_optimizer`, and `idle_printer_scheduler`:
  - `get_calibrated_clearance(base_mm, printer="p2s", material="PLA Silk", joint_type="dovetail")`
  - `get_calibrated_print_time(est_hours, printer="p2s", material="PLA Basic", nozzle_mm=0.4)`
  - `get_calibrated_grams(est_grams, printer="p2s", material="PLA Basic", nozzle_mm=0.4)`
  - `get_empirical_limits(printer="p2s", nozzle_mm=0.4, material="PLA Basic")`
  - `dfam_clearance_profile(printer="p2s", material="PLA Basic", nozzle_mm=0.4)`
  - `CalibratedStateStoreAdapter` (zero-breakage drop-in for Stage-1 `IdlePrinterScheduler`)

Wave-B Graduation Target: `cosplaydad/ops/printback_calibration.py` + wired into
`cosplaydad/ops/scheduler/state_ledger.py` and `cosplaydad/cad/dfam.py`.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple, Union

try:
    from cosplaydad.ops.scheduler.filament_engine import normalize_filament as _stage1_norm_filament
    from cosplaydad.ops.scheduler.schemas import CalibrationSummary
except Exception:  # pragma: no cover
    _stage1_norm_filament = None
    CalibrationSummary = None  # type: ignore

__all__ = [
    "TIME_MULT_CLAMP",
    "GRAMS_MULT_CLAMP",
    "CLEARANCE_OFFSET_CLAMP_MM",
    "FINAL_CLEARANCE_CLAMP_MM",
    "OVERHANG_SAFE_CLAMP_DEG",
    "MIN_WALL_CLAMP_MM",
    "MATERIAL_PRIOR_CLEARANCE_OFFSET_MM",
    "MATERIAL_PRIOR_OVERHANG_DEG",
    "MATERIAL_PRIOR_MIN_WALL_MM",
    "JOINT_TYPE_SPECS",
    "BucketCalibration",
    "ClearanceRecommendation",
    "PrintbackCalibrationEngine",
    "CalibratedStateStoreAdapter",
    "canonical_printer_id",
    "canonical_printer_family",
    "canonical_nozzle_mm",
    "canonical_material_family",
    "canonical_joint_type",
    "parse_extended_fit_note",
    "get_calibrated_clearance",
    "get_calibrated_print_time",
    "get_calibrated_grams",
    "get_empirical_limits",
    "dfam_clearance_profile",
]


# ---------------------------------------------------------------------------
# Physical Priors & Hard Safety Clamps (Studio Empirics)
# ---------------------------------------------------------------------------

TIME_MULT_CLAMP: Tuple[float, float] = (0.65, 1.65)
GRAMS_MULT_CLAMP: Tuple[float, float] = (0.75, 1.45)
CLEARANCE_OFFSET_CLAMP_MM: Tuple[float, float] = (-0.12, 0.18)
FINAL_CLEARANCE_CLAMP_MM: Tuple[float, float] = (0.06, 0.85)
OVERHANG_SAFE_CLAMP_DEG: Tuple[float, float] = (35.0, 60.0)
MIN_WALL_CLAMP_MM: Tuple[float, float] = (0.60, 2.40)

MATERIAL_PRIOR_CLEARANCE_OFFSET_MM: Dict[str, float] = {
    "PLA Basic": 0.00,
    "PLA": 0.00,
    "PLA Matte": -0.015,
    "PLA Silk": 0.040,
    "PLA Tough": 0.010,
    "PLA Translucent": 0.025,
    "PETG": 0.045,
    "PETG Translucent": 0.045,
    "ABS": 0.030,
    "ASA": 0.030,
    "TPU": 0.060,
}

MATERIAL_PRIOR_OVERHANG_DEG: Dict[str, float] = {
    "PLA Basic": 50.0,
    "PLA": 50.0,
    "PLA Matte": 50.0,
    "PLA Silk": 45.0,
    "PLA Tough": 48.0,
    "PLA Translucent": 46.0,
    "PETG": 44.0,
    "PETG Translucent": 44.0,
    "ABS": 44.0,
    "ASA": 44.0,
    "TPU": 42.0,
}

MATERIAL_PRIOR_MIN_WALL_MM: Dict[str, float] = {
    "PLA Basic": 1.20,
    "PLA": 1.20,
    "PLA Matte": 1.20,
    "PLA Silk": 1.60,
    "PLA Tough": 1.20,
    "PLA Translucent": 1.60,
    "PETG": 1.20,
    "ABS": 1.20,
    "ASA": 1.20,
    "TPU": 1.20,
}

# Joint-type Goldilocks baseline clearances + hard safety envelopes
JOINT_TYPE_SPECS: Dict[str, Dict[str, float]] = {
    "dovetail": {"default_base_mm": 0.20, "min_mm": 0.12, "max_mm": 0.45, "scale": 1.00},
    "press_fit": {"default_base_mm": 0.12, "min_mm": 0.06, "max_mm": 0.30, "scale": 1.00},
    "slip_fit": {"default_base_mm": 0.25, "min_mm": 0.14, "max_mm": 0.48, "scale": 1.00},
    "snap_fit": {"default_base_mm": 0.20, "min_mm": 0.12, "max_mm": 0.42, "scale": 1.00},
    "peg": {"default_base_mm": 0.18, "min_mm": 0.10, "max_mm": 0.40, "scale": 1.00},
    "pin": {"default_base_mm": 0.18, "min_mm": 0.10, "max_mm": 0.40, "scale": 1.00},
    "dowel": {"default_base_mm": 0.20, "min_mm": 0.12, "max_mm": 0.42, "scale": 1.00},
    "thread": {"default_base_mm": 0.28, "min_mm": 0.15, "max_mm": 0.55, "scale": 1.15},
    "hinge_pip": {"default_base_mm": 0.32, "min_mm": 0.22, "max_mm": 0.55, "scale": 1.10},
    "hinge": {"default_base_mm": 0.32, "min_mm": 0.22, "max_mm": 0.55, "scale": 1.10},
    "magnet_pocket": {"default_base_mm": 0.15, "min_mm": 0.08, "max_mm": 0.32, "scale": 0.85},
    "magnet": {"default_base_mm": 0.15, "min_mm": 0.08, "max_mm": 0.32, "scale": 0.85},
    "lid": {"default_base_mm": 0.22, "min_mm": 0.12, "max_mm": 0.45, "scale": 1.00},
    "socket": {"default_base_mm": 0.20, "min_mm": 0.12, "max_mm": 0.45, "scale": 1.00},
    "general": {"default_base_mm": 0.20, "min_mm": 0.08, "max_mm": 0.60, "scale": 1.00},
}


# ---------------------------------------------------------------------------
# Normalization Helpers
# ---------------------------------------------------------------------------


def canonical_printer_id(printer: str) -> str:
    raw = str(printer or "p2s").strip().lower().replace("-", "_").replace(" ", "_")
    if raw in ("p2s", "bambu_p2s", "bambu_lab_p2s"):
        return "p2s"
    if raw in ("a1m", "a1_mini", "a1mini", "bambu_a1_mini", "bambu_a1m"):
        return "a1m"
    if raw in ("h2s", "bambu_h2s", "bambu_lab_h2s"):
        return "h2s"
    if raw in ("h2d", "bambu_h2d"):
        return "h2d"
    return raw


def canonical_printer_family(printer: str) -> str:
    pid = canonical_printer_id(printer)
    m = re.match(r"^([a-z0-9]+)_\d+$", pid)
    return m.group(1) if m else pid


def canonical_nozzle_mm(nozzle_mm: Any) -> float:
    try:
        v = float(nozzle_mm)
    except (TypeError, ValueError):
        return 0.4
    if v <= 0.25:
        return 0.2
    if v <= 0.50:
        return 0.4
    if v <= 0.70:
        return 0.6
    return 0.8


def canonical_material_family(material: str) -> str:
    raw = str(material or "PLA Basic").strip()
    if not raw:
        return "PLA Basic"
    if _stage1_norm_filament is not None:
        cf = _stage1_norm_filament(raw)
        if cf.material == "PLA":
            if cf.finish in ("Silk", "Matte", "Tough", "Translucent"):
                return f"PLA {cf.finish}"
            return "PLA Basic"
        if cf.finish == "Translucent" and cf.material == "PETG":
            return "PETG Translucent"
        return cf.material
    low = raw.lower()
    if "petg" in low:
        return "PETG Translucent" if "trans" in low or "clear" in low else "PETG"
    if "abs" in low:
        return "ABS"
    if "asa" in low:
        return "ASA"
    if "tpu" in low:
        return "TPU"
    if "silk" in low:
        return "PLA Silk"
    if "matte" in low:
        return "PLA Matte"
    if "tough" in low or "pla+" in low or "pro" in low:
        return "PLA Tough"
    if "translucent" in low or "clear" in low:
        return "PLA Translucent"
    return "PLA Basic"


def canonical_joint_type(joint_type: str) -> str:
    raw = str(joint_type or "general").strip().lower().replace("-", "_").replace(" ", "_")
    aliases = {
        "hex_key": "dovetail",
        "key": "dovetail",
        "bowtie": "dovetail",
        "press": "press_fit",
        "slip": "slip_fit",
        "snap": "snap_fit",
        "screw": "thread",
        "threads": "thread",
        "pip": "hinge_pip",
        "pip_hinge": "hinge_pip",
        "living_hinge": "hinge_pip",
        "magnet": "magnet_pocket",
        "cap": "lid",
    }
    raw = aliases.get(raw, raw)
    return raw if raw in JOINT_TYPE_SPECS else "general"


def _clamp(val: float, lo: float, hi: float) -> Tuple[float, bool]:
    if val < lo:
        return lo, True
    if val > hi:
        return hi, True
    return val, False


def _parse_ts(ts_val: Any) -> Optional[dt.datetime]:
    if not ts_val:
        return None
    try:
        return dt.datetime.fromisoformat(str(ts_val).replace("Z", "+00:00")).replace(tzinfo=None)
    except Exception:
        return None


# ---------------------------------------------------------------------------
# Fit-Note & Geometric-Limit Natural-Language Parser
# ---------------------------------------------------------------------------

_CLEARANCE_NUM_RE = re.compile(r"(?P<sign>[+-])?\s*(?P<val>\d+(?:\.\d+)?)\s*mm\b", re.I)
_TIGHT_RE = re.compile(r"\b(tight|snug|binding|binds|stiff|too\s+small|won'?t\s+fit|forced|fused)\b", re.I)
_LOOSE_RE = re.compile(r"\b(loose|sloppy|rattl\w*|wobbl\w*|too\s+big|falls\s+out)\b", re.I)
_JOINT_RE = re.compile(
    r"\b(dovetail|press[\s_-]?fit|slip[\s_-]?fit|snap[\s_-]?fit|hinge[\s_-]?pip|peg|pin|dowel|snap|thread|screw|hinge|lid|cap|socket|magnet|clip|joint)\b",
    re.I,
)
_OVERHANG_RE = re.compile(
    r"(?P<deg>\d{2}(?:\.\d+)?)\s*(?:deg|°|degree)?\s*overhang\s*(?P<state>droop\w*|sag\w*|curl\w*|fail\w*|rough|clean|ok|pass\w*|crisp)?",
    re.I,
)
_WALL_RE = re.compile(
    r"(?P<mm>\d+(?:\.\d+)?)\s*mm\s*wall\s*(?P<state>crack\w*|split\w*|break\w*|broke|snap\w*|delam\w*|fail\w*|thin|solid|ok|pass\w*|strong)?",
    re.I,
)


def parse_extended_fit_note(fit_note: str, default_material: str = "PLA Basic") -> Optional[Dict[str, Any]]:
    """
    Parse clearance, overhang, and min-wall signals from a natural-language print note.
    100% compatible with Stage-1 `parse_fit_note` keys (`material_key`, `joint`,
    `direction`, `recommended_clearance_delta_mm`, `raw_note`).
    """
    note = str(fit_note or "").strip()
    if not note:
        return None

    mat_key = (
        canonical_material_family(note)
        if re.search(r"\b(pla|petg|abs|asa|tpu|silk|matte|tough)\b", note, re.I)
        else canonical_material_family(default_material)
    )
    jm = _JOINT_RE.search(note)
    joint = canonical_joint_type(jm.group(1)) if jm else "general"

    # Extract overhang & wall signals first so we don't confuse wall mm with clearance mm!
    overhang_obs: Optional[Tuple[float, bool]] = None
    om = _OVERHANG_RE.search(note)
    if om:
        deg = float(om.group("deg"))
        st = (om.group("state") or "").lower()
        passed = not any(k in st for k in ("droop", "sag", "curl", "fail", "rough"))
        overhang_obs = (deg, passed)

    wall_obs: Optional[Tuple[float, bool]] = None
    wm = _WALL_RE.search(note)
    if wm:
        wmm = float(wm.group("mm"))
        st = (wm.group("state") or "").lower()
        passed = not any(k in st for k in ("crack", "split", "break", "broke", "snap", "delam", "fail", "thin"))
        wall_obs = (wmm, passed)

    # Strip matched wall phrase before searching for clearance mm delta
    clr_scope = _WALL_RE.sub(" ", note)
    is_tight = bool(_TIGHT_RE.search(clr_scope))
    is_loose = bool(_LOOSE_RE.search(clr_scope))
    nm = _CLEARANCE_NUM_RE.search(clr_scope)

    delta: Optional[float] = None
    if nm and (is_tight or is_loose or nm.group("sign") is not None or jm is not None):
        mag = float(nm.group("val"))
        sign_s = nm.group("sign") or ""
        if is_tight and not is_loose:
            delta = abs(mag)
        elif is_loose and not is_tight:
            delta = -abs(mag)
        elif sign_s == "-":
            delta = -abs(mag)
        else:
            delta = abs(mag)
    elif is_tight:
        delta = 0.04
    elif is_loose:
        delta = -0.04

    if delta is None and overhang_obs is None and wall_obs is None:
        return None

    return {
        "material_key": mat_key,
        "joint": joint,
        "direction": ("tight" if delta > 0 else "loose") if delta is not None else "limit",
        "recommended_clearance_delta_mm": round(delta, 4) if delta is not None else None,
        "overhang_obs": overhang_obs,
        "wall_obs": wall_obs,
        "raw_note": note,
    }


# ---------------------------------------------------------------------------
# Robust Weighted Statistics: EWMA + Weighted Median/MAD + Huber-Tukey IRLS
# ---------------------------------------------------------------------------


def _weighted_median(values: Sequence[float], weights: Sequence[float]) -> float:
    pairs = sorted(zip(values, weights), key=lambda p: p[0])
    tot = sum(w for _, w in pairs)
    if tot <= 0:
        return pairs[len(pairs) // 2][0]
    half = 0.5 * tot
    acc = 0.0
    for val, w in pairs:
        acc += w
        if acc >= half:
            return val
    return pairs[-1][0]


def _robust_ewma_estimate(
    obs: Sequence[Tuple[float, float]],
    *,
    prior_mean: float,
    kappa: float,
    scale_floor: float,
    huber_k: float = 1.345,
    tukey_c: float = 4.5,
) -> Tuple[float, float]:
    """
    Compute robust posterior mean & effective sample weight from `(value, ewma_weight)` pairs:
      1. Weighted median & weighted MAD (scaled by 1.4826, floored at `scale_floor`).
      2. 4-iteration Huber-Tukey IRLS (downweights mild residuals via Huber `k`,
         near-zeros extreme `> tukey_c * sigma` corrupt outliers when `len(obs) >= 4`).
      3. Conjugate Normal-Normal Bayesian shrinkage toward `prior_mean` with prior strength `kappa`.
    Returns `(posterior_mean, effective_weight)`.
    """
    if not obs:
        return prior_mean, 0.0

    vals = [float(v) for v, _ in obs]
    base_w = [max(1e-6, float(w)) for _, w in obs]
    n = len(vals)

    if n == 1:
        w0 = base_w[0]
        post = (kappa * prior_mean + w0 * vals[0]) / (kappa + w0)
        return post, w0

    loc = _weighted_median(vals, base_w)
    abs_dev = [abs(v - loc) for v in vals]
    mad = _weighted_median(abs_dev, base_w)
    scale = max(scale_floor, 1.4826 * mad)

    eff_w = list(base_w)
    for _ in range(4):
        num = 0.0
        den = 0.0
        next_w: List[float] = []
        for v, bw in zip(vals, base_w):
            r = abs(v - loc)
            u = r / scale
            if n >= 4 and u > tukey_c:
                # Severe gross outlier (> 4.5 sigma): redescend aggressively
                rw = 0.015 / (u * u)
            elif u > huber_k:
                # Moderate outlier: classic Huber weight
                rw = huber_k / u
            else:
                rw = 1.0
            w_tot = bw * rw
            next_w.append(w_tot)
            num += w_tot * v
            den += w_tot
        eff_w = next_w
        if den > 1e-9:
            loc = num / den
        # Re-estimate scale safely on second pass if enough samples
        if n >= 5:
            mad2 = _weighted_median([abs(v - loc) for v in vals], base_w)
            scale = max(scale_floor, 1.4826 * mad2)

    w_sum = sum(eff_w)
    w_mean = sum(v * w for v, w in zip(vals, eff_w)) / max(1e-9, w_sum)
    # James-Stein / Empirical Bayes prior-precision relaxation for sustained real bias (n >= 4):
    # preserves full shrinkage restraint on small samples (n < 4) while eliminating persistent
    # shrinkage bias once >= 4 inlier observations clearly diverge from the prior.
    if n >= 4 and w_sum >= 2.5:
        z = abs(w_mean - prior_mean) / max(1e-6, scale)
        kappa_eff = max(0.30 * kappa, kappa / (1.0 + 0.35 * z * z))
    else:
        kappa_eff = kappa
    post = (kappa_eff * prior_mean + w_sum * w_mean) / (kappa_eff + w_sum)
    return post, w_sum


# ---------------------------------------------------------------------------
# Dataclasses
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class BucketCalibration:
    printer: str
    nozzle_mm: float
    material_family: str
    time_multiplier: float
    grams_multiplier: float
    clearance_offset_mm: float
    overhang_safe_deg: float
    min_wall_mm: float
    n_time: int = 0
    n_grams: int = 0
    n_clearance: int = 0
    effective_weight_time: float = 0.0
    effective_weight_clearance: float = 0.0
    confidence: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class ClearanceRecommendation:
    base_mm: float
    calibrated_mm: float
    offset_mm: float
    prior_offset_mm: float
    empirical_offset_mm: float
    printer: str
    nozzle_mm: float
    material_family: str
    joint_type: str
    effective_samples: float
    clamped: bool
    confidence: float
    advisory: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


# ---------------------------------------------------------------------------
# Hierarchical Empirical Bayes + EWMA + Huber Calibration Engine
# ---------------------------------------------------------------------------


class PrintbackCalibrationEngine:
    """
    Ingests `print_feedback.jsonl` records and computes robust EWMA + Hierarchical
    Empirical Bayes calibrated multipliers, clearance offsets, and safe geometric limits
    per `(printer, nozzle_mm, material_family)` (plus joint-type sub-buckets).
    """

    def __init__(
        self,
        *,
        half_life_days: float = 14.0,
        seq_decay: float = 0.90,
        kappa_global: float = 2.5,
        kappa_time: float = 2.5,
        kappa_grams: float = 2.5,
        kappa_clearance: float = 2.2,
        kappa_joint: float = 3.0,
    ) -> None:
        self.half_life_days = max(1.0, float(half_life_days))
        self.seq_decay = max(0.5, min(1.0, float(seq_decay)))
        self.kappa_global = float(kappa_global)
        self.kappa_time = float(kappa_time)
        self.kappa_grams = float(kappa_grams)
        self.kappa_clearance = float(kappa_clearance)
        self.kappa_joint = float(kappa_joint)

        self.records: List[Dict[str, Any]] = []
        self._fitted: bool = False
        self._global_time: float = 1.0
        self._global_grams: float = 1.0
        self._printer_time: Dict[str, Tuple[float, int, float]] = {}
        self._printer_grams: Dict[str, Tuple[float, int, float]] = {}
        self._mat_time: Dict[str, Tuple[float, int, float]] = {}
        self._mat_grams: Dict[str, Tuple[float, int, float]] = {}
        self._mat_clr: Dict[str, Tuple[float, int, float]] = {}
        self._time_by_bucket: Dict[Tuple[str, float, str], Tuple[float, int, float]] = {}
        self._grams_by_bucket: Dict[Tuple[str, float, str], Tuple[float, int, float]] = {}
        self._clr_by_bucket: Dict[Tuple[str, float, str], Tuple[float, int, float]] = {}
        self._clr_by_joint: Dict[Tuple[str, float, str, str], Tuple[float, int, float]] = {}
        self._joints_seen_by_mat: Dict[str, set[str]] = {}
        self._latest_note_by_mat: Dict[str, str] = {}
        self._overhang_by_bucket: Dict[Tuple[str, float, str], float] = {}
        self._min_wall_by_bucket: Dict[Tuple[str, float, str], float] = {}

    def ingest_jsonl(self, path: Union[str, Path]) -> "PrintbackCalibrationEngine":
        p = Path(path)
        rows: List[Dict[str, Any]] = []
        if p.is_file():
            for line in p.read_text(encoding="utf-8", errors="ignore").splitlines():
                line = line.strip()
                if line:
                    try:
                        rows.append(json.loads(line))
                    except Exception:
                        continue
        return self.fit(rows)

    def _compute_ewma_weights(self, items: Sequence[Tuple[Optional[dt.datetime], int]]) -> List[float]:
        """Compute recency EWMA weights in (0, 1] using timestamp half-life with sequence fallback."""
        valid_ts = [ts for ts, _ in items if ts is not None]
        t_max = max(valid_ts) if valid_ts else None
        idx_max = max((idx for _, idx in items), default=0)
        ln2 = math.log(2.0)
        weights: List[float] = []
        for ts, idx in items:
            if t_max is not None and ts is not None:
                age_days = max(0.0, (t_max - ts).total_seconds() / 86400.0)
                w = math.exp(-ln2 * age_days / self.half_life_days)
            else:
                age_steps = max(0, idx_max - idx)
                w = self.seq_decay ** age_steps
            weights.append(max(1e-4, w))
        return weights

    def fit(self, records: Sequence[Dict[str, Any]]) -> "PrintbackCalibrationEngine":
        self.records = [dict(r) for r in records]
        self._printer_time.clear()
        self._printer_grams.clear()
        self._mat_time.clear()
        self._mat_grams.clear()
        self._mat_clr.clear()
        self._time_by_bucket.clear()
        self._grams_by_bucket.clear()
        self._clr_by_bucket.clear()
        self._clr_by_joint.clear()
        self._joints_seen_by_mat.clear()
        self._latest_note_by_mat.clear()
        self._overhang_by_bucket.clear()
        self._min_wall_by_bucket.clear()

        # Raw observations tagged with (timestamp, seq_idx, value)
        t_all_raw: List[Tuple[Optional[dt.datetime], int, float]] = []
        g_all_raw: List[Tuple[Optional[dt.datetime], int, float]] = []
        t_by_pr_raw: Dict[str, List[Tuple[Optional[dt.datetime], int, float]]] = {}
        g_by_pr_raw: Dict[str, List[Tuple[Optional[dt.datetime], int, float]]] = {}
        t_by_mat_raw: Dict[str, List[Tuple[Optional[dt.datetime], int, float]]] = {}
        g_by_mat_raw: Dict[str, List[Tuple[Optional[dt.datetime], int, float]]] = {}
        t_bucket_raw: Dict[Tuple[str, float, str], List[Tuple[Optional[dt.datetime], int, float]]] = {}
        g_bucket_raw: Dict[Tuple[str, float, str], List[Tuple[Optional[dt.datetime], int, float]]] = {}

        c_mat_raw: Dict[str, List[Tuple[Optional[dt.datetime], int, float]]] = {}
        c_bucket_raw: Dict[Tuple[str, float, str], List[Tuple[Optional[dt.datetime], int, float]]] = {}
        c_joint_raw: Dict[Tuple[str, float, str, str], List[Tuple[Optional[dt.datetime], int, float]]] = {}

        oh_bucket_raw: Dict[Tuple[str, float, str], List[Tuple[Optional[dt.datetime], int, float, bool]]] = {}
        mw_bucket_raw: Dict[Tuple[str, float, str], List[Tuple[Optional[dt.datetime], int, float, bool]]] = {}

        for seq_idx, r in enumerate(self.records):
            ts = _parse_ts(r.get("timestamp"))
            pfam = canonical_printer_family(str(r.get("printer_id") or "p2s"))
            noz = canonical_nozzle_mm(r.get("nozzle_mm", 0.4))
            mat = canonical_material_family(str(r.get("material") or "PLA Basic"))
            bkey = (pfam, noz, mat)
            note_str = str(r.get("fit_note") or "").strip()
            parsed_ext = parse_extended_fit_note(note_str, mat) if note_str else None

            # 1. Empirical overhang & min-wall observations (EVEN from success=False failure prints!)
            oh_deg = r.get("overhang_tested_deg")
            oh_pass = r.get("overhang_passed")
            if oh_deg is not None and oh_pass is not None:
                oh_bucket_raw.setdefault(bkey, []).append((ts, seq_idx, float(oh_deg), bool(oh_pass)))
            elif parsed_ext and parsed_ext.get("overhang_obs") is not None:
                od, op = parsed_ext["overhang_obs"]
                oh_bucket_raw.setdefault(bkey, []).append((ts, seq_idx, float(od), bool(op)))

            mw_val = r.get("min_wall_tested_mm")
            mw_pass = r.get("min_wall_passed")
            if mw_val is not None and mw_pass is not None:
                mw_bucket_raw.setdefault(bkey, []).append((ts, seq_idx, float(mw_val), bool(mw_pass)))
            elif parsed_ext and parsed_ext.get("wall_obs") is not None:
                wd, wp = parsed_ext["wall_obs"]
                mw_bucket_raw.setdefault(bkey, []).append((ts, seq_idx, float(wd), bool(wp)))

            # 2. Time, grams & clearance ratios ONLY from completed (success=True) prints!
            if not r.get("success", True):
                continue

            eh, ah = r.get("est_hours"), r.get("actual_hours")
            if eh and ah and float(eh) > 0 and float(ah) > 0:
                ratio = max(0.45, min(2.20, float(ah) / float(eh)))
                item = (ts, seq_idx, ratio)
                t_all_raw.append(item)
                t_by_pr_raw.setdefault(pfam, []).append(item)
                t_by_mat_raw.setdefault(mat, []).append(item)
                t_bucket_raw.setdefault(bkey, []).append(item)

            eg, ag = r.get("est_grams"), r.get("actual_grams")
            if eg and ag and float(eg) > 0 and float(ag) > 0:
                ratio = max(0.45, min(2.20, float(ag) / float(eg)))
                item = (ts, seq_idx, ratio)
                g_all_raw.append(item)
                g_by_pr_raw.setdefault(pfam, []).append(item)
                g_by_mat_raw.setdefault(mat, []).append(item)
                g_bucket_raw.setdefault(bkey, []).append(item)

            # Clearance delta (explicit field -> Stage-1 parsed_clearance -> extended fit_note)
            delta = r.get("clearance_delta_mm")
            joint = canonical_joint_type(str(r.get("joint_type") or "general"))
            mat_c = mat
            if delta is None:
                pc = r.get("parsed_clearance")
                if isinstance(pc, dict) and pc.get("recommended_clearance_delta_mm") is not None:
                    delta = float(pc["recommended_clearance_delta_mm"])
                    mat_c = canonical_material_family(str(pc.get("material_key") or mat))
                    joint = canonical_joint_type(str(pc.get("joint") or joint))
                elif parsed_ext and parsed_ext.get("recommended_clearance_delta_mm") is not None:
                    delta = float(parsed_ext["recommended_clearance_delta_mm"])
                    mat_c = canonical_material_family(str(parsed_ext.get("material_key") or mat))
                    joint = canonical_joint_type(str(parsed_ext.get("joint") or joint))
            if delta is not None:
                # Keep raw observation within wide physical sanity window so Huber detects outliers cleanly
                d_val = max(-0.50, min(0.50, float(delta)))
                bkey_c = (pfam, noz, mat_c)
                c_item = (ts, seq_idx, d_val)
                c_mat_raw.setdefault(mat_c, []).append(c_item)
                c_bucket_raw.setdefault(bkey_c, []).append(c_item)
                c_joint_raw.setdefault((pfam, noz, mat_c, joint), []).append(c_item)
                self._joints_seen_by_mat.setdefault(mat_c, set()).add(joint)
                if note_str:
                    self._latest_note_by_mat[mat_c] = note_str

        def _fit_group(
            raw_items: Sequence[Tuple[Optional[dt.datetime], int, float]],
            prior_mean: float,
            kappa: float,
            scale_floor: float,
            clamp_bounds: Tuple[float, float],
        ) -> Tuple[float, int, float]:
            if not raw_items:
                return round(_clamp(prior_mean, *clamp_bounds)[0], 4), 0, 0.0
            ew = self._compute_ewma_weights([(ts, idx) for ts, idx, _ in raw_items])
            obs = [(val, w) for (_, _, val), w in zip(raw_items, ew)]
            post, w_eff = _robust_ewma_estimate(
                obs, prior_mean=prior_mean, kappa=kappa, scale_floor=scale_floor
            )
            clamped, _ = _clamp(post, *clamp_bounds)
            return round(clamped, 4), len(raw_items), round(w_eff, 4)

        # Level 0: Global posteriors
        gt_val, _, _ = _fit_group(t_all_raw, 1.0, self.kappa_global, 0.035, TIME_MULT_CLAMP)
        gg_val, _, _ = _fit_group(g_all_raw, 1.0, self.kappa_global, 0.030, GRAMS_MULT_CLAMP)
        self._global_time = gt_val
        self._global_grams = gg_val

        # Level 1: Printer-family & Material-family posteriors
        for pfam, items in t_by_pr_raw.items():
            self._printer_time[pfam] = _fit_group(items, self._global_time, self.kappa_time, 0.035, TIME_MULT_CLAMP)
        for pfam, items in g_by_pr_raw.items():
            self._printer_grams[pfam] = _fit_group(items, self._global_grams, self.kappa_grams, 0.030, GRAMS_MULT_CLAMP)
        for mat, items in t_by_mat_raw.items():
            self._mat_time[mat] = _fit_group(items, self._global_time, self.kappa_time, 0.035, TIME_MULT_CLAMP)
        for mat, items in g_by_mat_raw.items():
            self._mat_grams[mat] = _fit_group(items, self._global_grams, self.kappa_grams, 0.030, GRAMS_MULT_CLAMP)
        for mat, items in c_mat_raw.items():
            prior_c = MATERIAL_PRIOR_CLEARANCE_OFFSET_MM.get(mat, 0.0)
            self._mat_clr[mat] = _fit_group(items, prior_c, self.kappa_clearance, 0.014, CLEARANCE_OFFSET_CLAMP_MM)

        # Level 2: (printer_family, nozzle_mm, material_family) buckets shrunk toward
        # DISJOINT (leave-one-bucket-out) same-printer-family parent ONLY (never cross-pollute
        # distinct printer hardware like H2S vs P2S, and never double-count observations!).
        for bkey, items in t_bucket_raw.items():
            other_same_pr = [
                it for k, grp in t_bucket_raw.items() if k != bkey and k[0] == bkey[0] for it in grp
            ]
            if other_same_pr:
                parent, _, _ = _fit_group(other_same_pr, 1.0, self.kappa_global, 0.035, TIME_MULT_CLAMP)
            else:
                parent = 1.0
            self._time_by_bucket[bkey] = _fit_group(items, parent, self.kappa_time, 0.035, TIME_MULT_CLAMP)

        for bkey, items in g_bucket_raw.items():
            other_same_pr = [
                it for k, grp in g_bucket_raw.items() if k != bkey and k[0] == bkey[0] for it in grp
            ]
            if other_same_pr:
                parent, _, _ = _fit_group(other_same_pr, 1.0, self.kappa_global, 0.030, GRAMS_MULT_CLAMP)
            else:
                parent = 1.0
            self._grams_by_bucket[bkey] = _fit_group(items, parent, self.kappa_grams, 0.030, GRAMS_MULT_CLAMP)

        for bkey, items in c_bucket_raw.items():
            prior_c = MATERIAL_PRIOR_CLEARANCE_OFFSET_MM.get(bkey[2], 0.0)
            other_same_mat = [
                it for k, grp in c_bucket_raw.items() if k != bkey and k[2] == bkey[2] for it in grp
            ]
            if other_same_mat:
                parent_c, _, _ = _fit_group(
                    other_same_mat, prior_c, self.kappa_clearance, 0.014, CLEARANCE_OFFSET_CLAMP_MM
                )
            else:
                parent_c = prior_c
            self._clr_by_bucket[bkey] = _fit_group(items, parent_c, self.kappa_clearance, 0.014, CLEARANCE_OFFSET_CLAMP_MM)

        # Level 3: Joint-specific clearance sub-buckets shrunk toward DISJOINT parent of other joints in bucket
        for jkey, items in c_joint_raw.items():
            bkey = (jkey[0], jkey[1], jkey[2])
            prior_c = MATERIAL_PRIOR_CLEARANCE_OFFSET_MM.get(jkey[2], 0.0)
            other_joints = [
                it for k, grp in c_joint_raw.items() if k != jkey and k[:3] == bkey for it in grp
            ]
            if other_joints:
                parent_j, _, _ = _fit_group(
                    other_joints, prior_c, self.kappa_clearance, 0.014, CLEARANCE_OFFSET_CLAMP_MM
                )
            else:
                parent_j = prior_c
            self._clr_by_joint[jkey] = _fit_group(items, parent_j, self.kappa_joint, 0.014, CLEARANCE_OFFSET_CLAMP_MM)

        # Level 2B: Conservative empirical overhang_safe_deg & min_wall_mm survival bounds
        for bkey, oh_items in oh_bucket_raw.items():
            _, noz, mat = bkey
            prior_oh = MATERIAL_PRIOR_OVERHANG_DEG.get(mat, 48.0) + (2.0 if noz <= 0.25 else 0.0)
            fails = [deg for _, _, deg, ok in oh_items if not ok]
            passes = [deg for _, _, deg, ok in oh_items if ok]
            est_oh = prior_oh
            if fails:
                min_fail = min(fails)
                # Conservative ceiling 4 deg below lowest observed droop/failure, blended with highest safe pass
                safe_cap = min_fail - 4.0
                if passes:
                    max_safe_pass = max((p for p in passes if p < min_fail), default=safe_cap)
                    target = 0.5 * safe_cap + 0.5 * max_safe_pass
                else:
                    target = safe_cap
                est_oh = min(est_oh, 0.35 * prior_oh + 0.65 * target)
            elif passes:
                max_pass = max(passes)
                if max_pass > prior_oh:
                    est_oh = prior_oh + 0.45 * min(6.0, max_pass - prior_oh - 1.0)
            self._overhang_by_bucket[bkey] = round(_clamp(est_oh, *OVERHANG_SAFE_CLAMP_DEG)[0], 1)

        for bkey, mw_items in mw_bucket_raw.items():
            _, noz, mat = bkey
            mw_floor = max(MIN_WALL_CLAMP_MM[0], round(2.0 * noz, 2))
            prior_mw = max(mw_floor, MATERIAL_PRIOR_MIN_WALL_MM.get(mat, 1.20) * (noz / 0.4))
            fails = [w for _, _, w, ok in mw_items if not ok]
            passes = [w for _, _, w, ok in mw_items if ok]
            est_mw = prior_mw
            if fails:
                max_fail = max(fails)
                safe_min = max_fail + 0.45
                if passes:
                    min_safe_pass = min((p for p in passes if p > max_fail), default=safe_min)
                    target = max(safe_min, min_safe_pass)
                else:
                    target = safe_min
                est_mw = max(est_mw, 0.30 * prior_mw + 0.70 * target)
            elif passes:
                min_pass = min(passes)
                if min_pass < prior_mw and min_pass >= mw_floor:
                    est_mw = prior_mw - 0.30 * (prior_mw - min_pass)
            self._min_wall_by_bucket[bkey] = round(_clamp(est_mw, mw_floor, MIN_WALL_CLAMP_MM[1])[0], 2)

        self._fitted = True
        return self

    def get_bucket(self, printer: str = "p2s", nozzle_mm: float = 0.4, material: str = "PLA Basic") -> BucketCalibration:
        pfam = canonical_printer_family(printer)
        noz = canonical_nozzle_mm(nozzle_mm)
        mat = canonical_material_family(material)
        bkey = (pfam, noz, mat)

        if bkey in self._time_by_bucket:
            t_m, n_t, w_t = self._time_by_bucket[bkey]
        elif pfam in self._printer_time:
            t_m, n_t, w_t = self._printer_time[pfam]
        else:
            t_m, n_t, w_t = round(_clamp(self._global_time, *TIME_MULT_CLAMP)[0], 4), 0, 0.0

        if bkey in self._grams_by_bucket:
            g_m, n_g, _ = self._grams_by_bucket[bkey]
        elif pfam in self._printer_grams:
            g_m, n_g, _ = self._printer_grams[pfam]
        else:
            g_m, n_g, _ = round(_clamp(self._global_grams, *GRAMS_MULT_CLAMP)[0], 4), 0, 0.0

        prior_c = MATERIAL_PRIOR_CLEARANCE_OFFSET_MM.get(mat, 0.0)
        if bkey in self._clr_by_bucket:
            c_off, n_c, w_c = self._clr_by_bucket[bkey]
        elif mat in self._mat_clr:
            c_off, n_c, w_c = self._mat_clr[mat]
        else:
            c_off, n_c, w_c = round(prior_c, 4), 0, 0.0

        oh_prior = MATERIAL_PRIOR_OVERHANG_DEG.get(mat, 48.0) + (2.0 if noz <= 0.25 else 0.0)
        oh, _ = _clamp(self._overhang_by_bucket.get(bkey, oh_prior), *OVERHANG_SAFE_CLAMP_DEG)

        mw_floor = max(MIN_WALL_CLAMP_MM[0], round(2.0 * noz, 2))
        mw_prior = max(mw_floor, MATERIAL_PRIOR_MIN_WALL_MM.get(mat, 1.20) * (noz / 0.4))
        mw, _ = _clamp(self._min_wall_by_bucket.get(bkey, mw_prior), mw_floor, MIN_WALL_CLAMP_MM[1])

        conf = min(1.0, (w_t + w_c) / 10.0)
        return BucketCalibration(
            printer=pfam,
            nozzle_mm=noz,
            material_family=mat,
            time_multiplier=t_m,
            grams_multiplier=g_m,
            clearance_offset_mm=c_off,
            overhang_safe_deg=round(oh, 1),
            min_wall_mm=round(mw, 2),
            n_time=n_t,
            n_grams=n_g,
            n_clearance=n_c,
            effective_weight_time=round(w_t, 3),
            effective_weight_clearance=round(w_c, 3),
            confidence=round(conf, 3),
        )

    def get_calibrated_clearance_detail(
        self,
        base_mm: float,
        printer: str = "p2s",
        material: str = "PLA Silk",
        joint_type: str = "dovetail",
        *,
        nozzle_mm: float = 0.4,
    ) -> ClearanceRecommendation:
        b = self.get_bucket(printer, nozzle_mm, material)
        jt = canonical_joint_type(joint_type)
        jspec = JOINT_TYPE_SPECS[jt]
        prior_off = MATERIAL_PRIOR_CLEARANCE_OFFSET_MM.get(b.material_family, 0.0)

        jkey = (b.printer, b.nozzle_mm, b.material_family, jt)
        if jkey in self._clr_by_joint:
            emp_off, _, j_weff = self._clr_by_joint[jkey]
            eff_n = max(b.effective_weight_clearance, j_weff)
        else:
            emp_off = b.clearance_offset_mm
            eff_n = b.effective_weight_clearance

        scaled_off = emp_off * jspec["scale"]
        raw_cal = float(base_mm) + scaled_off
        lo = max(FINAL_CLEARANCE_CLAMP_MM[0], jspec["min_mm"])
        hi = min(FINAL_CLEARANCE_CLAMP_MM[1], jspec["max_mm"])
        cal, clamped = _clamp(raw_cal, lo, hi)
        adv = (
            f"{b.printer}/{b.nozzle_mm}mm/{b.material_family}/{jt}: "
            f"{base_mm:.3f}mm -> {cal:.3f}mm (offset {scaled_off:+.3f}mm, n_eff={eff_n:.1f})"
        )
        return ClearanceRecommendation(
            base_mm=round(float(base_mm), 4),
            calibrated_mm=round(cal, 4),
            offset_mm=round(scaled_off, 4),
            prior_offset_mm=round(prior_off, 4),
            empirical_offset_mm=round(emp_off, 4),
            printer=b.printer,
            nozzle_mm=b.nozzle_mm,
            material_family=b.material_family,
            joint_type=jt,
            effective_samples=round(eff_n, 3),
            clamped=clamped,
            confidence=b.confidence,
            advisory=adv,
        )

    def get_calibrated_clearance(
        self,
        base_mm: float,
        printer: str = "p2s",
        material: str = "PLA Silk",
        joint_type: str = "dovetail",
        *,
        nozzle_mm: float = 0.4,
    ) -> float:
        return self.get_calibrated_clearance_detail(
            base_mm, printer=printer, material=material, joint_type=joint_type, nozzle_mm=nozzle_mm
        ).calibrated_mm

    def get_calibrated_print_time(
        self,
        est_hours: float,
        printer: str = "p2s",
        *,
        material: str = "PLA Basic",
        nozzle_mm: float = 0.4,
    ) -> float:
        if float(est_hours) <= 0:
            return 0.0
        b = self.get_bucket(printer, nozzle_mm, material)
        return round(max(0.05, float(est_hours) * b.time_multiplier), 3)

    def get_calibrated_grams(
        self,
        est_grams: float,
        printer: str = "p2s",
        *,
        material: str = "PLA Basic",
        nozzle_mm: float = 0.4,
    ) -> float:
        if float(est_grams) <= 0:
            return 0.0
        b = self.get_bucket(printer, nozzle_mm, material)
        return round(max(1.0, float(est_grams) * b.grams_multiplier), 2)

    def dfam_clearance_profile(
        self,
        printer: str = "p2s",
        material: str = "PLA Basic",
        nozzle_mm: float = 0.4,
    ) -> Dict[str, Any]:
        """Return calibrated clearance profile for dfam & printcraft_optimizer across all standard joints."""
        b = self.get_bucket(printer, nozzle_mm, material)
        joints_out: Dict[str, float] = {}
        for jt in ("dovetail", "press_fit", "slip_fit", "snap_fit", "peg", "thread", "hinge_pip", "magnet_pocket", "lid"):
            base_mm = JOINT_TYPE_SPECS[jt]["default_base_mm"]
            joints_out[jt] = self.get_calibrated_clearance(
                base_mm, printer=printer, material=material, joint_type=jt, nozzle_mm=nozzle_mm
            )
        return {
            **joints_out,
            "printer": b.printer,
            "nozzle_mm": b.nozzle_mm,
            "material_family": b.material_family,
            "clearance_offset_mm": b.clearance_offset_mm,
            "overhang_safe_deg": b.overhang_safe_deg,
            "min_wall_mm": b.min_wall_mm,
            "time_multiplier": b.time_multiplier,
            "grams_multiplier": b.grams_multiplier,
            "confidence": b.confidence,
        }

    def to_calibration_summary(self) -> Any:
        """Export 100% Stage-1 compatible `cosplaydad.ops.scheduler.schemas.CalibrationSummary`."""
        by_printer: Dict[str, Dict[str, Any]] = {}
        for pfam, (tm, nt, _) in self._printer_time.items():
            gm, ng, _ = self._printer_grams.get(pfam, (self._global_grams, 0, 0.0))
            by_printer[pfam] = {"n_time": nt, "time_ratio": tm, "n_grams": ng, "gram_ratio": gm}

        by_material: Dict[str, Dict[str, Any]] = {}
        for mat, (tm, nt, _) in self._mat_time.items():
            gm, ng, _ = self._mat_grams.get(mat, (self._global_grams, 0, 0.0))
            by_material[mat] = {"n_time": nt, "time_ratio": tm, "n_grams": ng, "gram_ratio": gm}

        by_pm: Dict[str, Dict[str, Any]] = {}
        for (pfam, noz, mat), (tm, nt, _) in self._time_by_bucket.items():
            gm, ng, _ = self._grams_by_bucket.get((pfam, noz, mat), (self._global_grams, 0, 0.0))
            key = f"{pfam}::{mat}" if abs(noz - 0.4) < 0.05 else f"{pfam}@{noz:.1f}mm::{mat}"
            by_pm[key] = {"n_time": nt, "time_ratio": tm, "n_grams": ng, "gram_ratio": gm}

        clearance_offsets: Dict[str, Dict[str, Any]] = {}
        for mat, (coff, nc, w_eff) in self._mat_clr.items():
            joints = sorted(self._joints_seen_by_mat.get(mat, {"general"}))
            clearance_offsets[mat] = {
                "samples": nc,
                "effective_samples": round(w_eff, 3),
                "recommended_clearance_delta_mm": coff,
                "joints": joints,
                "latest_note": self._latest_note_by_mat.get(mat, ""),
                "advisory": (
                    f"{mat}: adjust {'/'.join(joints)} clearance by {coff:+.3f}mm "
                    f"(Huber-EWMA EB, n={nc}, n_eff={w_eff:.1f})"
                ),
            }

        kwargs = dict(
            updated_at=dt.datetime.now().isoformat(timespec="seconds"),
            sample_count=sum(1 for r in self.records if r.get("success", True)),
            global_time_ratio=round(_clamp(self._global_time, *TIME_MULT_CLAMP)[0], 4),
            global_gram_ratio=round(_clamp(self._global_grams, *GRAMS_MULT_CLAMP)[0], 4),
            by_printer=by_printer,
            by_material=by_material,
            by_series_band={},
            by_printer_material=by_pm,
            clearance_offsets_mm=clearance_offsets,
            method="hierarchical_eb_ewma_huber_v1",
        )
        if CalibrationSummary is not None:
            return CalibrationSummary(**kwargs)
        return kwargs


# ---------------------------------------------------------------------------
# Stage-1 Zero-Breakage Drop-In Adapter for `SchedulerStateStore`
# ---------------------------------------------------------------------------


class CalibratedStateStoreAdapter:
    """
    Wraps a Stage-1 `SchedulerStateStore` so `IdlePrinterScheduler` automatically
    receives Huber-EWMA-EB calibrated multipliers & clearance advisories without
    modifying `cosplaydad/ops/scheduler/state_ledger.py` during Wave A.
    """

    def __init__(self, store: Any, engine: Optional[PrintbackCalibrationEngine] = None) -> None:
        self._store = store
        self.engine = engine or PrintbackCalibrationEngine()
        self.refresh_calibration()

    def __getattr__(self, name: str) -> Any:
        return getattr(self._store, name)

    def refresh_calibration(self) -> Any:
        self.engine.ingest_jsonl(self._store.feedback_path)
        return self.engine.to_calibration_summary()

    def rebuild_calibration_summary(self) -> Any:
        summary = self.refresh_calibration()
        if hasattr(summary, "to_dict"):
            self._store.calibration_path.write_text(json.dumps(summary.to_dict(), indent=2), encoding="utf-8")
        return summary

    def load_calibration_summary(self) -> Any:
        return self.refresh_calibration()

    def get_calibration_multipliers(
        self,
        printer_id: str,
        material: str,
        series_band: str = "hero_cosplay",
        summary: Optional[Any] = None,
        nozzle_mm: float = 0.4,
    ) -> Tuple[float, float, List[str]]:
        b = self.engine.get_bucket(printer_id, nozzle_mm, material)
        cal = summary or self.engine.to_calibration_summary()
        advisories: List[str] = []
        mat_canon = canonical_material_family(material).lower()
        clr_map = cal.clearance_offsets_mm if hasattr(cal, "clearance_offsets_mm") else cal.get("clearance_offsets_mm", {})
        for mkey, info in clr_map.items():
            if mkey.lower() == mat_canon or mkey.lower() in mat_canon or mat_canon in mkey.lower():
                adv = str(info.get("advisory") or "")
                if adv:
                    advisories.append(adv)
        return b.time_multiplier, b.grams_multiplier, advisories


# ---------------------------------------------------------------------------
# Module-Level Convenience API (Required by dfam / printcraft / scheduler)
# ---------------------------------------------------------------------------


def _resolve_engine(
    calibration: Optional[PrintbackCalibrationEngine] = None,
    feedback_path: Optional[Union[str, Path]] = None,
) -> PrintbackCalibrationEngine:
    if calibration is not None:
        return calibration
    eng = PrintbackCalibrationEngine()
    if feedback_path is not None:
        eng.ingest_jsonl(feedback_path)
    return eng


def get_calibrated_clearance(
    base_mm: float,
    printer: str = "p2s",
    material: str = "PLA Silk",
    joint_type: str = "dovetail",
    *,
    nozzle_mm: float = 0.4,
    calibration: Optional[PrintbackCalibrationEngine] = None,
    feedback_path: Optional[Union[str, Path]] = None,
) -> float:
    return _resolve_engine(calibration, feedback_path).get_calibrated_clearance(
        base_mm, printer=printer, material=material, joint_type=joint_type, nozzle_mm=nozzle_mm
    )


def get_calibrated_print_time(
    est_hours: float,
    printer: str = "p2s",
    *,
    material: str = "PLA Basic",
    nozzle_mm: float = 0.4,
    calibration: Optional[PrintbackCalibrationEngine] = None,
    feedback_path: Optional[Union[str, Path]] = None,
) -> float:
    return _resolve_engine(calibration, feedback_path).get_calibrated_print_time(
        est_hours, printer=printer, material=material, nozzle_mm=nozzle_mm
    )


def get_calibrated_grams(
    est_grams: float,
    printer: str = "p2s",
    *,
    material: str = "PLA Basic",
    nozzle_mm: float = 0.4,
    calibration: Optional[PrintbackCalibrationEngine] = None,
    feedback_path: Optional[Union[str, Path]] = None,
) -> float:
    return _resolve_engine(calibration, feedback_path).get_calibrated_grams(
        est_grams, printer=printer, material=material, nozzle_mm=nozzle_mm
    )


def get_empirical_limits(
    printer: str = "p2s",
    nozzle_mm: float = 0.4,
    material: str = "PLA Basic",
    *,
    calibration: Optional[PrintbackCalibrationEngine] = None,
    feedback_path: Optional[Union[str, Path]] = None,
) -> BucketCalibration:
    return _resolve_engine(calibration, feedback_path).get_bucket(
        printer=printer, nozzle_mm=nozzle_mm, material=material
    )


def dfam_clearance_profile(
    printer: str = "p2s",
    material: str = "PLA Basic",
    nozzle_mm: float = 0.4,
    *,
    calibration: Optional[PrintbackCalibrationEngine] = None,
    feedback_path: Optional[Union[str, Path]] = None,
) -> Dict[str, Any]:
    return _resolve_engine(calibration, feedback_path).dfam_clearance_profile(
        printer=printer, material=material, nozzle_mm=nozzle_mm
    )


def _cli() -> int:
    ap = argparse.ArgumentParser(description="@CosplayDad3D Empirical Printback Calibration Engine")
    ap.add_argument("--feedback", default=None, help="Path to print_feedback.jsonl")
    ap.add_argument("--printer", default="p2s")
    ap.add_argument("--nozzle", type=float, default=0.4)
    ap.add_argument("--material", default="PLA Silk")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    eng = _resolve_engine(feedback_path=args.feedback)
    prof = eng.dfam_clearance_profile(printer=args.printer, material=args.material, nozzle_mm=args.nozzle)
    if args.json:
        print(json.dumps(prof, indent=2))
    else:
        for k, v in prof.items():
            print(f"{k}: {v}")
    return 0


if __name__ == "__main__":
    raise SystemExit(_cli())
