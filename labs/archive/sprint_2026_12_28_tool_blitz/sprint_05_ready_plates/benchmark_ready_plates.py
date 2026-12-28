#!/usr/bin/env python3
"""
Objective Benchmark & Circuit-Breaker Runner (`benchmark_ready_plates.py`)
==========================================================================
Compiles, packs, slices in real Bambu Studio CLI, audits via `plate_audit`,
and generates `2400 x 1800` Plate-Index Graphics + BOMs across ALL 3 canonical
suites (`GRIMDAD_ROUND_BASES`, `GRIMDAD_CONVERTER_RINGS`, `COSPLAY_STRAP_HARDWARE`)
for BOTH **Bambu P2S (256mm)** AND **Bambu A1 Mini (180mm)** (6 packs, 42 plates!).

Fixed Objective Composite Score `S` (0-100):
  S = 30 * slicer_zero_warning_pass_rate
    + 25 * dual_p2s_and_a1m_plate_completeness
    + 25 * mean_plate_packing_efficiency_score
    + 20 * plate_index_graphic_and_bom_accuracy_score

Hard Floor Gates (ALL must pass for `floor_pass=True`):
  1. `pytest` on `sprint_05_ready_plates` passes with 0 failures.
  2. All 6 `.3mf` files pass `plate_audit.audit_3mf(..., render_3d=False)` with 0 failures.
  3. All 42 plates pass real Bambu Studio CLI `--slice 0` with `0` warnings and exact object counts.
  4. Zero inter-part overlaps (every pairwise clearance >= gap - 0.10mm) and inside bed bounds.
  5. 100% standard Bambu presets (`0.20mm Standard @BBL P2S` / `0.20mm Standard @BBL A1M`).
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

import numpy as np
from PIL import Image

SPRINT_CODE_DIR = Path(__file__).resolve().parent
SPRINT_STAGING_DIR = Path(r"c:\P\CosplayDad3D\_local_blitz_staging\sprint_05_ready_plates")
SUPERVISOR_DIR = SPRINT_CODE_DIR.parent / "sprint_supervisor"

for _p in (SPRINT_CODE_DIR, SUPERVISOR_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import circuit_breaker  # type: ignore
from presets import ALL_BENCHMARK_SUITES
from ready_plate_factory import (
    PRINTER_A1M,
    PRINTER_P2S,
    PackBuildResult,
    compile_ready_plate_suite,
)


def evaluate_results(
    all_results: List[PackBuildResult],
    expected_plate_total: int,
    pytest_passed: bool,
) -> Dict[str, Any]:
    """Compute the fixed 0-100 composite score `S` and strict Hard Floor Gates."""
    total_plates = sum(len(r.packed_plates) for r in all_results)
    slicer_clean_plates = sum(
        1
        for r in all_results
        for st in r.slicer_stats
        if st.passed and st.warning_message == ""
    )
    pa_passed_packs = sum(1 for r in all_results if bool(r.plate_audit_report.get("passed")))
    slicer_ok_packs = sum(1 for r in all_results if r.slicer_ok)
    preset_ok_packs = sum(1 for r in all_results if r.preset_verified)

    # Term 1 (30 pts): Slicer zero-warning & plate_audit pass rate across all plates
    if total_plates > 0:
        pa_plate_ok = 0
        for r in all_results:
            pa_by_pid = {int(p["plate_id"]): p for p in (r.plate_audit_report.get("plates") or [])}
            st_by_pid = {s.plate_num: s for s in r.slicer_stats}
            for pl in r.packed_plates:
                pa_pl = pa_by_pid.get(pl.plate_num, {})
                objs_ok = bool(pa_pl.get("objects")) and all(o.get("status") == "PASS" for o in pa_pl.get("objects", []))
                st = st_by_pid.get(pl.plate_num)
                if objs_ok and st is not None and st.passed and st.warning_message == "":
                    pa_plate_ok += 1
        slicer_zero_warning_pass_rate = pa_plate_ok / float(max(expected_plate_total, total_plates))
    else:
        slicer_zero_warning_pass_rate = 0.0

    # Term 2 (25 pts): Dual P2S & A1M plate completeness
    #   0.60 SKU coverage + 0.20 embedded 3MF thumbnails + 0.20 dual-profile preset & maker-mark integrity
    sku_cov = min(1.0, total_plates / float(max(1, expected_plate_total)))
    thumb_plates = sum(len(r.packed_plates) for r in all_results if r.thumbnails_embedded)
    thumb_frac = thumb_plates / float(max(1, total_plates))
    preset_frac = preset_ok_packs / float(max(1, len(all_results)))
    dual_p2s_and_a1m_plate_completeness = 0.60 * sku_cov + 0.20 * thumb_frac + 0.20 * preset_frac

    # Term 3 (25 pts): Mean plate packing efficiency score across all 42 plates
    all_effs = [pl.packing_efficiency for r in all_results for pl in r.packed_plates]
    mean_plate_packing_efficiency_score = float(np.mean(all_effs)) if all_effs else 0.0

    # Term 4 (20 pts): Plate-Index graphic & BOM accuracy score (4 objective sub-checks x 0.25)
    g_scores: List[float] = []
    for r in all_results:
        sub = 0.0
        # (a) 2400x1800 canvas, dark studio luminance, crisp contrast, zero card overlaps
        if r.cheat_sheet_png and r.cheat_sheet_png.is_file():
            with Image.open(r.cheat_sheet_png) as im:
                w, h = im.size
            gm = r.graphic_metrics
            canvas_ok = (
                w == 2400
                and h == 1800
                and gm.get("cards_drawn") == len(r.packed_plates)
                and gm.get("card_overlaps", 1) == 0
                and 10.0 <= float(gm.get("mean_luminance", 0.0)) <= 75.0
                and float(gm.get("p95_luminance", 0.0)) >= 120.0
            )
            if canvas_ok:
                sub += 0.25
        # (b) 100% exact BOM JSON reconciliation vs Bambu Studio slicer
        if r.bom_json_path and r.bom_json_path.is_file():
            bom = json.loads(r.bom_json_path.read_text(encoding="utf-8"))
            st_by_num = {s.plate_num: s for s in r.slicer_stats}
            bom_ok = (
                bom.get("plate_count") == len(r.packed_plates)
                and abs(float(bom.get("total_grams", -1)) - r.total_grams) < 0.15
                and abs(float(bom.get("total_print_time_min", -1)) - r.total_print_time_min) < 0.2
                and all(
                    abs(float(p["slicer_grams"]) - st_by_num[p["plate_num"]].grams) < 0.1
                    and abs(float(p["slicer_print_time_min"]) - st_by_num[p["plate_num"]].print_time_min) < 0.1
                    for p in bom.get("plates", [])
                    if p["plate_num"] in st_by_num
                )
            )
            if bom_ok:
                sub += 0.25
        # (c) True-geometry STL polygon/3D footprints rendered on scaled bed grids
        if r.graphic_metrics.get("true_geometry_footprints"):
            sub += 0.25
        # (d) Studio-grade brand styling + Markdown BOM companion table
        if r.graphic_metrics.get("brand_styled") and r.bom_md_path and r.bom_md_path.is_file():
            sub += 0.25
        g_scores.append(sub)

    plate_index_graphic_and_bom_accuracy_score = float(np.mean(g_scores)) if g_scores else 0.0

    S = (
        30.0 * slicer_zero_warning_pass_rate
        + 25.0 * dual_p2s_and_a1m_plate_completeness
        + 25.0 * mean_plate_packing_efficiency_score
        + 20.0 * plate_index_graphic_and_bom_accuracy_score
    )

    min_clearance = min((pl.min_clearance_mm for r in all_results for pl in r.packed_plates), default=0.0)
    floor_details = {
        "pytest_passed": bool(pytest_passed),
        "plate_audit_all_passed": pa_passed_packs == len(all_results) and len(all_results) == 6,
        "slicer_zero_warnings_all_plates": (
            slicer_ok_packs == len(all_results)
            and slicer_clean_plates == expected_plate_total
        ),
        "zero_overlaps_verified": min_clearance >= 2.90,
        "standard_presets_100pct": preset_ok_packs == len(all_results) and len(all_results) == 6,
    }
    floor_pass = all(floor_details.values())

    return {
        "composite_score": round(S, 3),
        "floor_pass": floor_pass,
        "floor_details": floor_details,
        "components": {
            "slicer_zero_warning_pass_rate": round(slicer_zero_warning_pass_rate, 4),
            "dual_p2s_and_a1m_plate_completeness": round(dual_p2s_and_a1m_plate_completeness, 4),
            "mean_plate_packing_efficiency_score": round(mean_plate_packing_efficiency_score, 4),
            "plate_index_graphic_and_bom_accuracy_score": round(plate_index_graphic_and_bom_accuracy_score, 4),
        },
        "weighted_points": {
            "slicer_30": round(30.0 * slicer_zero_warning_pass_rate, 2),
            "completeness_25": round(25.0 * dual_p2s_and_a1m_plate_completeness, 2),
            "packing_25": round(25.0 * mean_plate_packing_efficiency_score, 2),
            "graphic_bom_20": round(20.0 * plate_index_graphic_and_bom_accuracy_score, 2),
        },
        "summary": {
            "packs_built": len(all_results),
            "total_plates": total_plates,
            "slicer_clean_plates": slicer_clean_plates,
            "total_objects_packed": sum(pl.object_count for r in all_results for pl in r.packed_plates),
            "mean_buffered_coverage_pct": round(
                float(np.mean([pl.buffered_coverage_pct for r in all_results for pl in r.packed_plates])), 2
            ),
            "min_clearance_mm": round(min_clearance, 3),
            "total_compile_sec": round(sum(r.compile_time_sec for r in all_results) / 2.0, 2),
            "total_pack_sec": round(sum(r.pack_time_sec for r in all_results), 3),
            "total_slice_sec": round(sum(r.slice_time_sec for r in all_results), 2),
        },
    }


def run_benchmark(
    round_id: str,
    *,
    packing_strategy: str = "grid",
    use_cache: bool = False,
    parallel_compile: int = 1,
    inject_thumbnails: bool = False,
    graphic_style: str = "basic",
    write_bom_markdown: bool = False,
    record: bool = False,
    is_pivot: bool = False,
    hypothesis: str = "",
    notes: str = "",
) -> Dict[str, Any]:
    out_dir = SPRINT_STAGING_DIR / f"round_{round_id}"
    out_dir.mkdir(parents=True, exist_ok=True)
    cache_dir = SPRINT_STAGING_DIR / "stl_cache"

    circuit_breaker.heartbeat(SPRINT_STAGING_DIR, f"bench_{round_id}_start", f"Starting {round_id} ({packing_strategy})")
    t_all = time.perf_counter()

    all_results: List[PackBuildResult] = []
    expected_plates = sum(len(s.plates) for s in ALL_BENCHMARK_SUITES) * 2

    for suite in ALL_BENCHMARK_SUITES:
        circuit_breaker.heartbeat(SPRINT_STAGING_DIR, f"bench_{round_id}_{suite.suite_id}", f"Building {suite.suite_id}")
        res_map = compile_ready_plate_suite(
            suite,
            printers=(PRINTER_P2S, PRINTER_A1M),
            out_dir=out_dir,
            cache_dir=cache_dir if use_cache else None,
            use_cache=use_cache,
            parallel_compile=parallel_compile,
            packing_strategy=packing_strategy,
            inject_thumbnails=inject_thumbnails,
            graphic_style=graphic_style,
            write_bom_markdown=write_bom_markdown,
            run_slicer=True,
        )
        for pkey in ("p2s", "a1m"):
            r = res_map[pkey]
            all_results.append(r)
            eff_mean = float(np.mean([pl.packing_efficiency for pl in r.packed_plates]))
            cov_mean = float(np.mean([pl.buffered_coverage_pct for pl in r.packed_plates]))
            print(
                f"  [{suite.suite_id:23s} | {pkey.upper():3s}] "
                f"plates={len(r.packed_plates)} objs={sum(p.object_count for p in r.packed_plates):3d} "
                f"eff={eff_mean:.3f} cov={cov_mean:5.1f}% "
                f"PLA={r.total_grams:6.1f}g time={r.total_print_time_min:6.1f}m "
                f"slicer_ok={r.slicer_ok} pa_ok={r.plate_audit_report.get('passed')} thumbs={r.thumbnails_embedded}"
            )

    # Save latest round pointer so pytest integration checks inspect current round outputs cleanly
    (SPRINT_STAGING_DIR / "latest_round.txt").write_text(str(out_dir), encoding="utf-8")

    # Run sprint pytest suite
    circuit_breaker.heartbeat(SPRINT_STAGING_DIR, f"bench_{round_id}_pytest", "Running sprint pytest")
    pt = subprocess.run(
        [sys.executable, "-m", "pytest", str(SPRINT_CODE_DIR), "-v"],
        capture_output=True,
        text=True,
        timeout=300,
    )
    pytest_ok = pt.returncode == 0
    print("\n--- PYTEST SUMMARY ---")
    print("\n".join(pt.stdout.splitlines()[-15:]))
    if not pytest_ok:
        print(pt.stderr[-1000:])

    report = evaluate_results(all_results, expected_plates, pytest_passed=pytest_ok)
    report["round_id"] = round_id
    report["wall_sec"] = round(time.perf_counter() - t_all, 2)
    report["per_pack"] = [
        {
            "suite_id": r.suite_id,
            "printer": r.printer.key,
            "output_3mf": str(r.output_3mf),
            "cheat_sheet_png": str(r.cheat_sheet_png),
            "slicer_ok": r.slicer_ok,
            "preset_verified": r.preset_verified,
            "thumbnails_embedded": r.thumbnails_embedded,
            "total_grams": r.total_grams,
            "total_print_time_min": r.total_print_time_min,
            "plates": [
                {
                    "plate_num": pl.plate_num,
                    "plate_name": pl.plate_name,
                    "unit_count": pl.unit_count,
                    "object_count": pl.object_count,
                    "strategy": pl.strategy_used,
                    "eff": pl.packing_efficiency,
                    "math_bound": pl.math_upper_bound,
                    "buf_cov_pct": pl.buffered_coverage_pct,
                    "min_clear_mm": pl.min_clearance_mm,
                    "grams": st.grams,
                    "min": st.print_time_min,
                    "warn": st.warning_message,
                }
                for pl, st in zip(r.packed_plates, r.slicer_stats)
            ],
        }
        for r in all_results
    ]

    rep_path = out_dir / "benchmark_report.json"
    rep_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print("\n========================================================================")
    print(f"  ROUND {round_id} COMPOSITE SCORE S = {report['composite_score']:.3f} / 100.0  (floor_pass={report['floor_pass']})")
    print(f"  Breakdown: {report['weighted_points']}")
    print(f"  Summary  : {report['summary']}")
    print("========================================================================")

    if record:
        champ_files = [
            str(SPRINT_CODE_DIR / "ready_plate_factory.py"),
            str(SPRINT_CODE_DIR / "presets.py"),
            str(SPRINT_CODE_DIR / "benchmark_ready_plates.py"),
            str(SPRINT_CODE_DIR / "test_ready_plate_factory.py"),
        ]
        err_sig = ""
        if not report["floor_pass"]:
            failed = [k for k, v in report["floor_details"].items() if not v]
            err_sig = "FLOOR_FAIL:" + ",".join(sorted(failed))
        cb = circuit_breaker.record_round(
            SPRINT_STAGING_DIR,
            round_id=round_id,
            score=report["composite_score"],
            floor_pass=report["floor_pass"],
            floor_details=report["floor_details"],
            metrics={**report["weighted_points"], **report["summary"]},
            error_sig=err_sig,
            is_pivot=is_pivot,
            hypothesis=hypothesis,
            notes=notes,
            champion_files=champ_files,
        )
        print("\n--- CIRCUIT BREAKER VERDICT ---")
        print(json.dumps(cb["evaluation"], indent=2))
        report["circuit_breaker"] = cb

    return report


def main() -> int:
    ap = argparse.ArgumentParser(description="Benchmark sprint_05_ready_plates across all 3 suites x 2 printers")
    ap.add_argument("--round", required=True, help="Round ID (e.g. R0, R1, R2)")
    ap.add_argument("--strategy", default="grid", help="Packing strategy: grid | smart_hex | optimal")
    ap.add_argument("--cache", action="store_true", help="Enable content-hash STL cache")
    ap.add_argument("--parallel", type=int, default=1, help="Parallel compile worker threads")
    ap.add_argument("--thumbs", action="store_true", help="Embed 3D shaded Bambu plate thumbnails in .3mf")
    ap.add_argument("--graphic-style", default="basic", help="Cheat-sheet style: basic | footprints | studio_pro")
    ap.add_argument("--bom-md", action="store_true", help="Write Markdown BOM companion files")
    ap.add_argument("--record", action="store_true", help="Record round to circuit_breaker ledger")
    ap.add_argument("--pivot", action="store_true", help="Mark as architectural pivot round")
    ap.add_argument("--hypothesis", default="", help="Round engineering hypothesis")
    ap.add_argument("--notes", default="", help="Round summary notes")
    args = ap.parse_args()

    run_benchmark(
        args.round,
        packing_strategy=args.strategy,
        use_cache=args.cache,
        parallel_compile=args.parallel,
        inject_thumbnails=args.thumbs,
        graphic_style=args.graphic_style,
        write_bom_markdown=args.bom_md,
        record=args.record,
        is_pivot=args.pivot,
        hypothesis=args.hypothesis,
        notes=args.notes,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
