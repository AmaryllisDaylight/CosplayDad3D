#!/usr/bin/env python3
"""
sprint_01_printcraft.benchmark_printcraft
=========================================
Objective composite-score harness for the PrintCraft optimizer on the REAL read-only benchmark
suite (4 Drive monoliths, copied read-only into staging) + 2 synthetic stress meshes.

S = 35 * zero_warning_pass_rate
  + 25 * dual_printer_p2s_and_a1m_fit_rate
  + 20 * mean_support_reduction_score
  + 10 * mean_bed_stability_score
  + 10 * seam_quality_and_key_clearance_score

Floor gates (besides pytest, run by `run_round.py`): every output STL watertight
(0 open / 0 non-manifold edges, 1 island) and every `.3mf` passes
`plate_audit.audit_3mf(..., render_3d=False)`.
"""

from __future__ import annotations

import json
import shutil
import sys
import time
import traceback
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np

try:
    from . import printcraft_optimizer as po
    from . import synthetic_meshes as sm
    from . import kit_packer as kp
except ImportError:  # pragma: no cover
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from sprint_01_printcraft import printcraft_optimizer as po  # type: ignore
    from sprint_01_printcraft import synthetic_meshes as sm  # type: ignore
    from sprint_01_printcraft import kit_packer as kp  # type: ignore

STAGING = kp.SPRINT_STAGING
DRIVE_MODELS = Path(r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models")
REAL_BENCH = {
    "MW10_Dagger": DRIVE_MODELS / "MW_10_Fantasy_Dagger" / "05_Final_STL_Under500k" / "MW10_Dragon_Wing_Fantasy_Dagger_Full_Ergonomic_mm.stl",
    "MW306_Chakram": DRIVE_MODELS / "MW_306_Aphelios_Spirit_Blossom_Chakram" / "05_Final_STL_Under500k" / "MW_306_00_Full_Chakram_Monolithic_Ref.stl",
    "MW310_Mask": DRIVE_MODELS / "MW_310_Genshin_Abyss_Mage_Mask" / "05_Final_STL_Under500k" / "01_Abyss_Mage_Mask_Adult_Wearable_mm.stl",
    "MW501_Stump": DRIVE_MODELS / "MW_501_Wilds_And_Trench_10pc_Scatter_Pack" / "05_Final_STL_Under500k" / "MW_501_S01_hollow_lightning_tree_stump.stl",
}
WEIGHTS = {"zero_warning": 35.0, "dual_fit": 25.0, "support_reduction": 20.0, "bed_stability": 10.0, "seam_quality": 10.0}


def bench_input(name: str) -> Path:
    """Local read-only copy (Drive originals are NEVER modified)."""
    src = REAL_BENCH[name]
    local = STAGING / "bench_inputs" / src.name
    if not local.is_file():
        local.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, local)
    return local


def bench_suite() -> List[Dict[str, Any]]:
    suite = [{"name": n, "src": "real", "input": bench_input(n), "opts": po.SplitOptions()} for n in REAL_BENCH]
    suite.append({"name": "SYN_TaperedProp", "src": "synthetic", "input": sm.tapered_long_prop(), "opts": po.SplitOptions(spine_rod_d_mm=8.0)})
    suite.append({"name": "SYN_OverhangBracket", "src": "synthetic", "input": sm.overhang_bracket(), "opts": po.SplitOptions()})
    return suite


# ---------------------------------------------------------------------------
# Component scorers (pure functions of the compile report -> unit-testable)
# ---------------------------------------------------------------------------
def kit_zero_warning(kit: Optional[Dict[str, Any]]) -> float:
    if not kit:
        return 0.0
    tele = kit.get("telemetry") or {}
    plates = tele.get("plates") or []
    if not plates or tele.get("return_code") not in (0, None):
        return 0.0
    clean = sum(1 for p in plates if not (p.get("warning_message") or "").strip())
    return clean / max(int(kit.get("plates", len(plates))), len(plates))


def kit_fit_ok(kit: Optional[Dict[str, Any]], printer: kp.PrinterProfile) -> bool:
    if not kit or not kit.get("audit", {}).get("passed"):
        return False
    for p in kit.get("parts", []):
        e = p.get("extents_mm") or [1e9, 1e9, 1e9]
        if e[2] > printer.bed[2] or min(e[0], e[1]) > min(printer.bed[:2]) or max(e[0], e[1]) > max(printer.bed[:2]) * 1.4143:
            return False
    tele = kit.get("telemetry") or {}
    return tele.get("return_code") == 0 and len(tele.get("plates") or []) == int(kit.get("plates", -1))


def piece_chosen_support_g(part: Dict[str, Any]) -> float:
    if str(part.get("preset", "")).startswith("zero_support"):
        return 0.0
    return float((part.get("slice_supported") or {}).get("support_g", 0.0))


def kit_support_reduction(kit: Optional[Dict[str, Any]]) -> float:
    if not kit:
        return 0.0
    chosen = base = 0.0
    n = 0
    for p in kit.get("parts", []):
        if p.get("kind") != "piece" or not p.get("baseline"):
            continue
        chosen += piece_chosen_support_g(p)
        base += float(p["baseline"].get("support_g", 0.0))
        n += 1
    if n == 0:
        return 0.0
    if chosen <= 0.25:
        return 1.0
    return float(np.clip(1.0 - chosen / max(base, 0.5), 0.0, 1.0))


def kit_bed_stability(kit: Optional[Dict[str, Any]]) -> float:
    if not kit:
        return 0.0
    tip_by_name: Dict[str, float] = {}
    for pl in (kit.get("telemetry") or {}).get("plates") or []:
        for st in pl.get("stability") or []:
            tip_by_name[str(st.get("name"))] = float(st.get("tip_angle_deg", 0.0))
    scores = []
    for p in kit.get("parts", []):
        if p.get("kind") != "piece":
            continue
        o = p.get("orientation") or {}
        tip = tip_by_name.get(p["name"], float(o.get("tip_angle_deg", 0.0)))
        fp = (o.get("footprint") or {}).get(kit.get("printer", ""), [50.0, 50.0])
        need = min(400.0, 0.25 * float(fp[0]) * float(fp[1]))
        contact = float(np.clip(float(o.get("z0_area_mm2", 0.0)) / max(need, 1.0), 0.0, 1.0))
        scores.append(0.6 * float(np.clip(tip / 35.0, 0.0, 1.0)) + 0.4 * contact)
    return float(np.mean(scores)) if scores else 0.0


def kit_seam_quality(kit: Optional[Dict[str, Any]]) -> Optional[float]:
    """None when the kit needed no seams (not applicable)."""
    if not kit:
        return 0.0
    seams = kit.get("seams") or []
    if not seams:
        return None
    keys = kit.get("keys") or []
    clr_ok = all(abs(float(k.get("measured_clearance_mm", 0.0)) - 0.30) <= 0.03 for k in keys) if keys else False
    vals = []
    for s in seams:
        key_ok = 1.0 if (int(s.get("keys", 0)) > 0 and clr_ok) else 0.0
        smooth = float(np.clip(1.0 - float(s.get("roughness", 1.0)) / 0.5, 0.0, 1.0))
        pmin = float(s.get("perim_min_fit", s.get("perimeter_mm", 1.0)) or 1.0)
        eff = float(np.clip(pmin / max(float(s.get("perimeter_mm", 1.0)), 1e-6), 0.0, 1.0))
        vals.append(0.5 * key_ok + 0.25 * smooth + 0.25 * eff)
    return float(np.mean(vals))


def floor_check(report: Dict[str, Any]) -> Dict[str, Any]:
    bad_stl: List[str] = []
    bad_3mf: List[str] = []
    n_stl = n_3mf = 0
    for kit in (report.get("kits") or {}).values():
        n_3mf += 1
        if not kit.get("audit", {}).get("passed"):
            bad_3mf.append(f"{Path(kit.get('3mf', '?')).name}: {kit.get('audit', {}).get('failures')}")
        for p in kit.get("parts", []):
            n_stl += 1
            if not (p.get("watertight") and int(p.get("open_edges", 1)) == 0 and int(p.get("nonmanifold_edges", 1)) == 0 and int(p.get("islands", 0)) == 1):
                bad_stl.append(Path(p.get("stl", "?")).name)
    return {"n_stl": n_stl, "n_3mf": n_3mf, "bad_stl": bad_stl, "bad_3mf": bad_3mf}


def score_reports(reports: Dict[str, Dict[str, Any]], errors: Dict[str, str]) -> Dict[str, Any]:
    zw: List[float] = []
    fit: List[float] = []
    sup: List[float] = []
    stab: List[float] = []
    seam: List[float] = []
    per_bench: Dict[str, Any] = {}
    for name, rep in reports.items():
        kits = rep.get("kits") or {}
        b = {}
        fv = 0.0
        for pk in ("P2S", "A1M"):
            kit = kits.get(pk)
            z = kit_zero_warning(kit)
            f = 1.0 if kit_fit_ok(kit, kp.PRINTERS[pk]) else 0.0
            s = kit_support_reduction(kit)
            st = kit_bed_stability(kit)
            sq = kit_seam_quality(kit)
            zw.append(z)
            sup.append(s)
            stab.append(st)
            if sq is not None:
                seam.append(sq)
            fv += 0.5 * f
            b[pk] = {"zero_warning": round(z, 3), "fit": f, "support_reduction": round(s, 3), "bed_stability": round(st, 3),
                     "seam_quality": None if sq is None else round(sq, 3),
                     "plates": kit.get("plates") if kit else None,
                     "pieces": sum(1 for p in (kit or {}).get("parts", []) if p.get("kind") == "piece"),
                     "keys": sum(1 for p in (kit or {}).get("parts", []) if p.get("kind") == "key"),
                     "support_g": round(sum(piece_chosen_support_g(p) for p in (kit or {}).get("parts", []) if p.get("kind") == "piece"), 2),
                     "baseline_support_g": round(sum(float((p.get("baseline") or {}).get("support_g", 0.0)) for p in (kit or {}).get("parts", []) if p.get("kind") == "piece"), 2),
                     "print_time_min": ((kit or {}).get("telemetry") or {}).get("totals", {}).get("print_time_min"),
                     "warnings": ((kit or {}).get("telemetry") or {}).get("warnings"),
                     "audit_failures": (kit or {}).get("audit", {}).get("failures")}
        fit.append(fv)
        per_bench[name] = b
    for name in errors:
        if name not in reports:
            zw.extend([0.0, 0.0])
            sup.extend([0.0, 0.0])
            stab.extend([0.0, 0.0])
            fit.append(0.0)
            per_bench[name] = {"error": errors[name]}
    comp = {
        "zero_warning": float(np.mean(zw)) if zw else 0.0,
        "dual_fit": float(np.mean(fit)) if fit else 0.0,
        "support_reduction": float(np.mean(sup)) if sup else 0.0,
        "bed_stability": float(np.mean(stab)) if stab else 0.0,
        "seam_quality": float(np.mean(seam)) if seam else 1.0,
    }
    S = sum(WEIGHTS[k] * comp[k] for k in WEIGHTS)
    return {"S": round(S, 3), "components": {k: round(v, 4) for k, v in comp.items()}, "per_bench": per_bench}


def run_benchmark(round_id: str, only: Optional[List[str]] = None, top_k: int = 2) -> Dict[str, Any]:
    out_root = STAGING / "bench" / round_id
    out_root.mkdir(parents=True, exist_ok=True)
    reports: Dict[str, Dict[str, Any]] = {}
    errors: Dict[str, str] = {}
    t0 = time.time()
    for b in bench_suite():
        if only and b["name"] not in only:
            continue
        po._heartbeat(f"bench_{round_id}", f"compiling {b['name']}")
        tb = time.time()
        try:
            rep = po.compile_kits(b["input"], b["name"], out_root / b["name"], opts=b["opts"], top_k=top_k)
            rep["wall_s"] = round(time.time() - tb, 1)
            reports[b["name"]] = rep
            print(f"[bench] {b['name']}: " + ", ".join(
                f"{pk} plates={k['plates']} audit={k['audit']['passed']} warn={len(k['telemetry'].get('warnings') or [])}"
                for pk, k in rep["kits"].items()) + f" ({rep['wall_s']}s)", flush=True)
        except Exception as e:  # noqa: BLE001
            errors[b["name"]] = f"{type(e).__name__}: {e}"
            (out_root / f"{b['name']}_ERROR.txt").write_text(traceback.format_exc(), encoding="utf-8")
            print(f"[bench] {b['name']}: ERROR {errors[b['name']]}", flush=True)
    sc = score_reports(reports, errors)
    floors = {"stl_3mf": {}, "errors": errors}
    agg = {"n_stl": 0, "n_3mf": 0, "bad_stl": [], "bad_3mf": []}
    for name, rep in reports.items():
        fc = floor_check(rep)
        for k in ("n_stl", "n_3mf"):
            agg[k] += fc[k]
        agg["bad_stl"] += fc["bad_stl"]
        agg["bad_3mf"] += fc["bad_3mf"]
    floors["stl_3mf"] = agg
    floor_geom_pass = not agg["bad_stl"] and not agg["bad_3mf"] and agg["n_3mf"] > 0
    summary = {
        "round": round_id, "S": sc["S"], "components": sc["components"], "per_bench": sc["per_bench"],
        "floor_geom_pass": floor_geom_pass, "floor": floors, "wall_s": round(time.time() - t0, 1),
    }
    (out_root / "benchmark_summary.json").write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
    return summary


def main(argv: Optional[List[str]] = None) -> int:
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--round", default="adhoc")
    ap.add_argument("--only", default="")
    ap.add_argument("--top-k", type=int, default=2)
    a = ap.parse_args(argv)
    s = run_benchmark(a.round, [x for x in a.only.split(",") if x] or None, a.top_k)
    print(json.dumps({k: s[k] for k in ("S", "components", "floor_geom_pass", "wall_s")}, indent=2))
    print(json.dumps(s["floor"], indent=2, default=str)[:3000])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
