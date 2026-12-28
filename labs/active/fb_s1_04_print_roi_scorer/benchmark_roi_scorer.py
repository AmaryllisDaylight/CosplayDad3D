#!/usr/bin/env python3
"""
Objective Benchmark Harness for `print_roi_scorer.py` (`benchmark_roi_scorer.py`)
=================================================================================
Evaluates all 5 objective components of composite score `S` (0-100) + hard floor gates
against REAL Google Drive data (strictly READ-ONLY!):

  S = 25 * real_metadata_extraction_coverage_rate
    + 25 * empirical_traction_calibration_accuracy
    + 20 * lane_triage_precision_and_firewall_score
    + 15 * print_time_estimation_vs_sliced_3mf_accuracy
    + 15 * warm_runtime_and_explainability_score

Usage:
  python labs/active/fb_s1_04_print_roi_scorer/benchmark_roi_scorer.py --round R0
  python labs/active/fb_s1_04_print_roi_scorer/benchmark_roi_scorer.py --round R1 --record
"""

from __future__ import annotations

import argparse
import json
import math
import statistics
import subprocess
import sys
import time
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

WORKSPACE = Path(r"c:\P\CosplayDad3D")
SPRINT_CODE_DIR = WORKSPACE / "labs" / "active" / "fb_s1_04_print_roi_scorer"
STAGING_DIR = WORKSPACE / "_local_blitz_staging" / "fb_s1_04_print_roi_scorer"

if str(WORKSPACE) not in sys.path:
    sys.path.insert(0, str(WORKSPACE))
if str(SPRINT_CODE_DIR) not in sys.path:
    sys.path.insert(0, str(SPRINT_CODE_DIR))

from cosplaydad.config import find_drive_root
from labs.active.sprint_supervisor import circuit_breaker
import print_roi_scorer as prs


# ---------------------------------------------------------------------------
# Real Bambu Studio Ground-Truth Sliced Validation Set (100% Real Drive Data)
# ---------------------------------------------------------------------------
# Every entry below comes either directly from a pre-sliced `.3mf` `slice_info.config`
# on Drive OR from MakerWorld-verified Bambu Studio slice readouts recorded in
# `MakerWorld_Publish_Log.md` / `00_MAKERWORLD_UPLOAD_ANSWERS.docx` / `MODEL_LISTING.md`.

REAL_SLICED_3MF_PATHS: List[Tuple[str, float, float, int]] = [
    # (drive_rel_path, exact_hours, exact_grams, plates)
    (
        "04_MakerWorld_Models/MW_311A_Evangelion_Rei_Interface_Headset/MakerWorld_Ready/MW_311A_Rei_Interface_Headset_SingleColor_1Plate_Bambu_P2S.3mf",
        2.72,
        42.7,
        1,
    ),
    (
        "04_MakerWorld_Models/MW_311B_Evangelion_Asuka_Interface_Headset/MakerWorld_Ready/MW_311B_Asuka_Interface_Headset_SingleColor_1Plate_Bambu_P2S.3mf",
        2.66,
        42.5,
        1,
    ),
    (
        "04_MakerWorld_Models/MW_311A_Evangelion_Rei_Interface_Headset/06_Bambu_3MF_Profile/MW_311A_Rei_Interface_Headset_SinglePrint_3Color_AMS_Bambu_P2S.3mf",
        8.51,
        142.5,
        1,
    ),
    (
        "04_MakerWorld_Models/MW_311B_Evangelion_Asuka_Interface_Headset/06_Bambu_3MF_Profile/MW_311B_Asuka_Interface_Headset_SinglePrint_2Color_AMS_Bambu_P2S.3mf",
        7.11,
        113.0,
        1,
    ),
    (
        "04_MakerWorld_Models/MW_311A_Evangelion_Rei_Interface_Headset/06_Bambu_3MF_Profile/MW_311_Combined_Rei_And_Asuka_SinglePrint_4Color_AMS_Bambu_P2S.3mf",
        15.77,
        252.0,
        1,
    ),
]

# Geometry-only validation benchmark (models evaluated with slice_info & doc overrides IGNORED)
REAL_BAMBU_GROUND_TRUTH_MODELS: List[Dict[str, Any]] = [
    {"id": "MW_311A_Evangelion_Rei_Interface_Headset", "hours": 2.72, "grams": 42.7, "plates": 1},
    {"id": "MW_311B_Evangelion_Asuka_Interface_Headset", "hours": 2.66, "grams": 42.5, "plates": 1},
    {"id": "MW_39AL_Winged_Demoness_Barbed_Vine_Bracer", "hours": 13.10, "grams": 171.0, "plates": 1},
    {"id": "MW_212_Topological_Truss_Clamp_Headphone_And_Cable_Dock", "hours": 5.08, "grams": 152.0, "plates": 1},
    {"id": "MW_225_High_Rise_Invasion_Sniper_Mask", "hours": 8.85, "grams": 233.5, "plates": 3},
    {"id": "MW_250_Six_Layer_Spiral_Lotus_Passthrough_Cone", "hours": 15.03, "grams": 169.5, "plates": 2},
    {"id": "MW_265_Stealth_Feline_Filigree_Coasters_And_Caddy", "hours": 6.47, "grams": 140.2, "plates": 1},
    {"id": "MW_501_Wilds_And_Trench_10pc_Scatter_Pack", "hours": 8.38, "grams": 102.3, "plates": 1},
    {"id": "MW_502_Industrial_Pipes_And_Drums_10pc_Scatter_Pack", "hours": 7.65, "grams": 106.4, "plates": 1},
    {"id": "MW_503_Gothic_Sanctuary_And_Urban_10pc_Scatter_Pack", "hours": 7.05, "grams": 90.5, "plates": 1},
    {"id": "MW_60_Flins_Lantern_Wall_Hook", "hours": 14.27, "grams": 348.0, "plates": 1},
    {"id": "MW_97_Armored_Chainmail_Tread_Roller_Fidget", "hours": 4.07, "grams": 73.1, "plates": 1},
]


def _spearman_rho(xs: List[float], ys: List[float]) -> float:
    """Compute exact Spearman rank correlation with tie averaging."""
    n = len(xs)
    if n < 3:
        return 0.0

    def _ranks(vals: List[float]) -> List[float]:
        indexed = sorted(enumerate(vals), key=lambda kv: kv[1])
        ranks = [0.0] * n
        i = 0
        while i < n:
            j = i
            while j + 1 < n and indexed[j + 1][1] == indexed[i][1]:
                j += 1
            avg_rank = 0.5 * (i + j) + 1.0
            for k in range(i, j + 1):
                ranks[indexed[k][0]] = avg_rank
            i = j + 1
        return ranks

    rx = _ranks(xs)
    ry = _ranks(ys)
    mx = statistics.mean(rx)
    my = statistics.mean(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den_x = math.sqrt(sum((a - mx) ** 2 for a in rx))
    den_y = math.sqrt(sum((b - my) ** 2 for b in ry))
    if den_x == 0.0 or den_y == 0.0:
        return 0.0
    return num / (den_x * den_y)


# ---------------------------------------------------------------------------
# Component Evaluators
# ---------------------------------------------------------------------------

def eval_metadata_coverage(result: Dict[str, Any], catalog_models: List[Dict[str, Any]], meta_map: Dict[str, prs.PrintMetadata]) -> Tuple[float, Dict[str, Any]]:
    """
    Component 1 (weight 25): Real metadata extraction coverage across all printable models.
    Checks 6 real extracted signals per printable model:
      bbox_mm > 0, est_print_hours > 0, est_filament_g > 0, plate_count >= 1,
      filament_colors_or_materials non-empty, real_photo_count >= 0 & primary file found.
    """
    printable_ids = []
    field_scores = []
    missing_details: List[Tuple[str, List[str]]] = []

    for m in catalog_models:
        mid = m["id"]
        pm = meta_map[mid]
        counts = m.get("counts", {})
        is_printable = bool(pm.has_3mf or pm.has_stl or counts.get("stls", 0) > 0 or counts.get("profiles_3mf", 0) > 0)
        if not is_printable:
            continue
        printable_ids.append(mid)
        checks = {
            "bbox": max(pm.bbox_mm) > 0.0,
            "hours": pm.est_print_hours > 0.0,
            "grams": pm.est_filament_g > 0.0,
            "plates": pm.plate_count >= 1,
            "filament_hint": len(pm.filament_colors_or_materials) > 0 and pm.filament_colors_or_materials != ["PLA Matte/Silk (Standard)"],
            "primary_file": bool(pm.primary_3mf_rel or pm.primary_stl_rel),
        }
        # Give partial 0.5 credit for fallback filament hint vs real parsed filament hint
        score_i = (
            (1.0 if checks["bbox"] else 0.0)
            + (1.0 if checks["hours"] else 0.0)
            + (1.0 if checks["grams"] else 0.0)
            + (1.0 if checks["plates"] else 0.0)
            + (1.0 if checks["filament_hint"] else (0.4 if pm.filament_colors_or_materials else 0.0))
            + (1.0 if checks["primary_file"] else 0.0)
        ) / 6.0
        field_scores.append(score_i)
        misses = [k for k, v in checks.items() if not v]
        if misses:
            missing_details.append((mid, misses))

    rate = float(statistics.mean(field_scores)) if field_scores else 0.0
    return round(rate, 4), {
        "printable_models_evaluated": len(printable_ids),
        "full_6of6_models": sum(1 for s in field_scores if s >= 0.999),
        "coverage_rate": round(rate, 4),
        "sample_gaps": missing_details[:10],
    }


def eval_empirical_traction_calibration(
    droot: Path,
    catalog_models: List[Dict[str, Any]],
    meta_map: Dict[str, prs.PrintMetadata],
    tracking: Dict[str, Any],
) -> Tuple[float, Dict[str, Any]]:
    """
    Component 2 (weight 25): Honest Leave-One-Out Cross-Validation (LOOCV) on all 52 real
    published models in `CosplayDad3D_Social_Tracking_Log.xlsx`.
    Zero leakage: each model is predicted by a model fit ONLY on the other 51 rows!
    """
    rows = tracking.get("latest_models", [])
    n = len(rows)
    if n < 10:
        return 0.0, {"error": "insufficient_tracked_rows"}

    # Sub-metric A (30%): Excel-to-catalog join rate
    join_rate = tracking["matched_count"] / max(1, tracking["total_tracked"])

    # Sub-metric B (45%): LOOCV Spearman rank correlation + Top-10 Hit Rate
    obs_vals: List[float] = []
    pred_vals: List[float] = []
    for i in range(n):
        train = rows[:i] + rows[i + 1 :]
        test_row = rows[i]
        # Pass meta_map if supported by EmpiricalTractionModel
        try:
            tm = prs.EmpiricalTractionModel(train, meta_map=meta_map)  # type: ignore[call-arg]
        except TypeError:
            tm = prs.EmpiricalTractionModel(train)
        cid = test_row.get("catalog_id", "")
        pm = meta_map.get(cid)
        pred = tm.predict_demand_score(test_row["category"], meta=pm, title=test_row["title"])
        obs = prs.compute_observed_traction(test_row)
        pred_vals.append(pred)
        obs_vals.append(obs)

    rho = _spearman_rho(obs_vals, pred_vals)
    # Also measure Top-12 overlap (how many of the real top-12 performers land in predicted top-18)
    real_top12 = {idx for idx, _ in sorted(enumerate(obs_vals), key=lambda kv: -kv[1])[:12]}
    pred_top18 = {idx for idx, _ in sorted(enumerate(pred_vals), key=lambda kv: -kv[1])[:18]}
    top_recall = len(real_top12 & pred_top18) / 12.0

    # Map LOOCV rho honestly: rho=0.0 -> 0.15, rho=0.35 -> 0.65, rho=0.55 -> 0.90, rho>=0.65 -> 1.0
    rho_score = max(0.0, min(1.0, (rho + 0.10) / 0.72))
    rank_score = 0.70 * rho_score + 0.30 * top_recall

    # Sub-metric C (25%): Calibration accuracy (1 - NMAE on LOOCV predictions, scaled cleanly)
    mae = statistics.mean(abs(o - p) for o, p in zip(obs_vals, pred_vals))
    obs_std = statistics.stdev(obs_vals) if len(obs_vals) > 1 else 20.0
    cal_score = max(0.0, min(1.0, 1.0 - (mae / max(1.0, obs_std * 1.45))))

    total = 0.30 * join_rate + 0.45 * rank_score + 0.25 * cal_score
    return round(total, 4), {
        "tracked_rows": n,
        "excel_join_rate": round(join_rate, 4),
        "loocv_spearman_rho": round(rho, 4),
        "loocv_top12_in_top18_recall": round(top_recall, 4),
        "loocv_mae_pts": round(mae, 2),
        "obs_std_pts": round(obs_std, 2),
        "calibration_score": round(cal_score, 4),
        "combined_score": round(total, 4),
    }


def eval_lane_triage_and_firewall(result: Dict[str, Any], catalog_models: List[Dict[str, Any]]) -> Tuple[float, Dict[str, Any]]:
    """
    Component 3 (weight 20): Lane triage precision, 100% printed-unshipped coverage,
    VelvetCaliper firewall (real + synthetic injection), Overnight bucket separation,
    and MakerWorld Exclusive = OFF compliance.
    """
    checks: Dict[str, bool] = {}

    # 1. All 235 catalog models accounted for in all_models_index
    idx = result.get("all_models_index", {})
    checks["all_235_scored"] = len(idx) == len(catalog_models)

    # 2. Lane A captures 100% of actionable printed-unshipped models (0 FN, 0 FP)
    expected_lane_a = set()
    expected_verifying = set()
    for m in catalog_models:
        st = m["stage"]
        pub_st = str(m.get("publish_status") or "").upper()
        fl = m.get("flags", {})
        printed = bool(fl.get("printed") or m.get("counts", {}).get("real_photos", 0) > 0)
        if st in ("published", "withdrawn", "shelved", "restricted") or pub_st in ("LIVE", "WITHDRAWN", "SHELVED", "DIRECT_WEB_ONLY", "RESTRICTED"):
            continue
        if st == "verifying" or pub_st == "VERIFYING":
            expected_verifying.add(m["id"])
            continue
        if printed and not prs.is_velvet_caliper_model(m):
            expected_lane_a.add(m["id"])

    actual_lane_a = {x["model_id"] for x in result["lane_a_fast_wins"]}
    actual_verifying = {x["model_id"] for x in result["in_flight_verifying"]}
    checks["lane_a_exact_match"] = actual_lane_a == expected_lane_a
    checks["verifying_separated"] = actual_verifying == expected_verifying

    # 3. Lane A sorted monotonically by est_minutes_to_live
    mins_a = [x["est_minutes_to_live"] for x in result["lane_a_fast_wins"]]
    checks["lane_a_sorted_minutes"] = mins_a == sorted(mins_a)

    # 4. Lane B sorted monotonically by roi_per_hour desc & contains zero printed/excluded/cad_wip
    rois_b = [x["roi_per_hour"] for x in result["lane_b_high_roi_prints"]]
    checks["lane_b_sorted_roi"] = rois_b == sorted(rois_b, reverse=True)
    checks["lane_b_all_printable"] = all(
        (x["has_3mf"] or x["has_stl"]) and (not x["printed"]) and x["stage"] != "cad_wip"
        for x in result["lane_b_high_roi_prints"] + result["lane_b_overnight_hero_prints"]
    )
    checks["overnight_bucket_populated"] = len(result["lane_b_overnight_hero_prints"]) >= 1

    # 5. Zero VelvetCaliper leaks in any public lane + synthetic injection verification
    public_items = (
        result["lane_a_fast_wins"]
        + result["lane_b_high_roi_prints"]
        + result["lane_b_overnight_hero_prints"]
        + result["lane_c_hold_backlog"]
    )
    leaks = [
        x["model_id"]
        for x in public_items
        if prs.is_velvet_caliper_model({"id": x["model_id"], "code": x["code"], "title": x["title"], "drive_rel_path": x["drive_rel_path"]})
    ]
    checks["zero_velvet_leaks_real"] = len(leaks) == 0

    # Synthetic VelvetCaliper detection test (MW_100, MW_109, MW_117, VC_01, VelvetCaliper -> True; MW_118 -> False)
    synth_ok = (
        prs.is_velvet_caliper_model({"id": "MW_100_Genshin_Accessories", "code": "MW_100", "title": "Genshin"})
        and prs.is_velvet_caliper_model({"id": "MW_109_Clair_Obscur", "code": "MW_109", "title": "Expedition 33"})
        and prs.is_velvet_caliper_model({"id": "MW_117_Warframe", "code": "MW_117", "title": "Warframe"})
        and prs.is_velvet_caliper_model({"id": "VC_04_Hair_Pin", "code": "VC_04", "title": "VelvetCaliper Pin"})
        and not prs.is_velvet_caliper_model({"id": "MW_118_Suncatchers", "code": "MW_118", "title": "Suncatchers"})
    )
    checks["synthetic_firewall_exact"] = synth_ok

    # 6. MakerWorld Exclusive = OFF everywhere in guardrails & next actions
    checks["exclusive_off_guardrail"] = result.get("guardrails", {}).get("makerworld_exclusive") == "OFF"

    # 7. Lane C captures R&D labs & cad_wip cleanly
    lane_c_ids = {x["model_id"] for x in result["lane_c_hold_backlog"]}
    checks["lane_c_captures_labs"] = any("AutoLab" in x for x in lane_c_ids) and "MW_36_EmberCore_Double_VRib_Filigree_Bracer" in lane_c_ids

    score = sum(1.0 for v in checks.values() if v) / len(checks)
    return round(score, 4), {
        "checks": checks,
        "lane_a_expected": len(expected_lane_a),
        "lane_a_actual": len(actual_lane_a),
        "lane_a_missing": sorted(expected_lane_a - actual_lane_a),
        "lane_a_extra": sorted(actual_lane_a - expected_lane_a),
        "velvet_leaks": leaks,
    }


def eval_print_time_accuracy(droot: Path, catalog_models: List[Dict[str, Any]]) -> Tuple[float, Dict[str, Any]]:
    """
    Component 4 (weight 15):
      - 30% Exact `slice_info.config` parsing on all 5 real pre-sliced `.3mf` files on Drive.
      - 70% Geometry-only estimation accuracy (`ignore_slice_info=True`) across 12 diverse
            real Bambu Studio sliced ground-truth models (`MW_311A`, `MW_311B`, `MW_39AL`,
            `MW_212`, `MW_225`, `MW_250`, `MW_265`, `MW_501`, `MW_502`, `MW_503`, `MW_60`, `MW_97`).
    """
    # Part A: Exact slice_info.config parsing
    slice_hits = 0
    slice_total = 0
    for rel, exp_h, exp_g, exp_p in REAL_SLICED_3MF_PATHS:
        fp = droot / rel
        if not fp.is_file():
            continue
        slice_total += 1
        with zipfile.ZipFile(fp, "r") as zf:
            si = prs.parse_slice_info_config(zf.read("Metadata/slice_info.config").decode("utf-8", errors="ignore"))
        if si and abs(si["total_hours"] - exp_h) <= 0.05 and abs(si["total_grams"] - exp_g) <= 0.5 and si["plate_count"] == exp_p:
            slice_hits += 1
    slice_parse_acc = (slice_hits / slice_total) if slice_total else 0.0

    # Part B: Geometry-only estimation vs real Bambu Studio ground truth (strictly ignoring slice_info!)
    by_id = {m["id"]: m for m in catalog_models}
    ape_h: List[float] = []
    ape_g: List[float] = []
    per_model: List[Dict[str, Any]] = []
    for gt in REAL_BAMBU_GROUND_TRUTH_MODELS:
        m = by_id.get(gt["id"])
        if not m:
            continue
        pm = prs.extract_model_metadata(m, droot, ignore_slice_info=True)
        err_h = abs(pm.est_print_hours - gt["hours"]) / max(0.25, gt["hours"])
        err_g = abs(pm.est_filament_g - gt["grams"]) / max(5.0, gt["grams"])
        ape_h.append(err_h)
        ape_g.append(err_g)
        per_model.append(
            {
                "id": gt["id"],
                "true_h": gt["hours"],
                "pred_h": pm.est_print_hours,
                "ape_h": round(err_h, 3),
                "true_g": gt["grams"],
                "pred_g": pm.est_filament_g,
                "ape_g": round(err_g, 3),
                "src": pm.estimate_source,
            }
        )

    med_h = statistics.median(ape_h) if ape_h else 1.0
    mean_h = statistics.mean(ape_h) if ape_h else 1.0
    med_g = statistics.median(ape_g) if ape_g else 1.0
    mean_g = statistics.mean(ape_g) if ape_g else 1.0

    # Blend median (60%) + capped mean (40%) so both typical accuracy and worst outliers matter
    eff_err_h = 0.60 * med_h + 0.40 * min(1.0, mean_h)
    eff_err_g = 0.60 * med_g + 0.40 * min(1.0, mean_g)
    geom_acc = 0.55 * max(0.0, 1.0 - eff_err_h) + 0.45 * max(0.0, 1.0 - eff_err_g)

    total = 0.30 * slice_parse_acc + 0.70 * geom_acc
    return round(total, 4), {
        "slice_info_exact": f"{slice_hits}/{slice_total}",
        "slice_parse_acc": round(slice_parse_acc, 4),
        "median_ape_hours": round(med_h, 4),
        "mean_ape_hours": round(mean_h, 4),
        "median_ape_grams": round(med_g, 4),
        "mean_ape_grams": round(mean_g, 4),
        "geom_acc": round(geom_acc, 4),
        "per_model": per_model,
    }


def eval_runtime_and_explainability(
    droot: Path,
    out_dir: Path,
    cold_s: float,
    warm_s: float,
    res1: Dict[str, Any],
    res2: Dict[str, Any],
    md_path: Path,
    json_path: Path,
) -> Tuple[float, Dict[str, Any]]:
    """
    Component 5 (weight 15): Warm speed (<5s), Cold speed (<30s), deterministic ranking
    stability, and Decision Card explainability completeness.
    """
    # Warm runtime score (35%): <=2.0s = 1.0, 2..5s decays to 0.7, >5s decays to 0 by 10s
    if warm_s <= 2.0:
        warm_score = 1.0
    elif warm_s <= 5.0:
        warm_score = 1.0 - 0.30 * ((warm_s - 2.0) / 3.0)
    else:
        warm_score = max(0.0, 0.70 * (1.0 - (warm_s - 5.0) / 5.0))

    # Cold runtime score (20%): <=20s = 1.0, 20..30s decays to 0.75, >30s decays to 0 by 60s
    if cold_s <= 20.0:
        cold_score = 1.0
    elif cold_s <= 30.0:
        cold_score = 1.0 - 0.25 * ((cold_s - 20.0) / 10.0)
    else:
        cold_score = max(0.0, 0.75 * (1.0 - (cold_s - 30.0) / 30.0))

    # Determinism (20%)
    top25_1 = [x["model_id"] for x in res1["lane_b_high_roi_prints"][:25]]
    top25_2 = [x["model_id"] for x in res2["lane_b_high_roi_prints"][:25]]
    la_1 = [x["model_id"] for x in res1["lane_a_fast_wins"]]
    la_2 = [x["model_id"] for x in res2["lane_a_fast_wins"]]
    deterministic = (top25_1 == top25_2) and (la_1 == la_2)

    # Explainability completeness (25%)
    cards = res1["lane_a_fast_wins"] + res1["lane_b_high_roi_prints"][:15]
    complete_cards = 0
    for c in cards:
        ok = (
            len(str(c.get("why_it_won", ""))) >= 40
            and bool(c.get("primary_print_file"))
            and bool(c.get("next_action_after_print"))
            and len(c.get("missing_to_publish", [])) >= 1
            and len(c.get("filament_colors_or_materials", [])) >= 1
        )
        if ok:
            complete_cards += 1
    card_rate = (complete_cards / len(cards)) if cards else 0.0
    exports_ok = json_path.is_file() and md_path.is_file() and md_path.stat().st_size > 2000
    explain_score = (0.80 * card_rate) + (0.20 if exports_ok else 0.0)

    total = 0.35 * warm_score + 0.20 * cold_score + 0.20 * (1.0 if deterministic else 0.0) + 0.25 * explain_score
    return round(total, 4), {
        "cold_seconds": round(cold_s, 3),
        "warm_seconds": round(warm_s, 3),
        "deterministic": deterministic,
        "complete_cards": f"{complete_cards}/{len(cards)}",
        "exports_ok": exports_ok,
        "combined_score": round(total, 4),
    }


def run_benchmark(round_id: str, record: bool = False, is_pivot: bool = False, hypothesis: str = "", notes: str = "") -> Dict[str, Any]:
    circuit_breaker.heartbeat(STAGING_DIR, f"bench_{round_id}", f"Running full benchmark for {round_id}")
    droot = find_drive_root()

    # Drive read-only pre-check
    cat_path = droot / "catalog_master.json"
    pre_mtime = cat_path.stat().st_mtime

    # 1. Cold run (force_refresh=True)
    t_cold = time.perf_counter()
    res_cold = prs.score_and_triage_catalog(drive_root=droot, cache_dir=STAGING_DIR, force_refresh=True)
    cold_s = time.perf_counter() - t_cold

    # 2. Warm run (cached)
    t_warm = time.perf_counter()
    res_warm = prs.score_and_triage_catalog(drive_root=droot, cache_dir=STAGING_DIR, force_refresh=False)
    warm_s = time.perf_counter() - t_warm

    json_path, md_path = prs.export_outputs(res_warm, STAGING_DIR)

    # Drive read-only post-check
    post_mtime = cat_path.stat().st_mtime
    drive_untouched = abs(post_mtime - pre_mtime) < 1e-6

    # Load raw objects for component audits
    catalog = prs.load_catalog(droot)
    catalog_models = catalog["models"]
    live_links = prs.load_live_links(droot)
    tracking = prs.load_social_tracking_excel(droot, catalog_models, live_links)
    meta_map, _ = prs.extract_all_metadata_cached(catalog_models, droot, cache_path=STAGING_DIR / "metadata_cache.json")

    c1, d1 = eval_metadata_coverage(res_warm, catalog_models, meta_map)
    c2, d2 = eval_empirical_traction_calibration(droot, catalog_models, meta_map, tracking)
    c3, d3 = eval_lane_triage_and_firewall(res_warm, catalog_models)
    c4, d4 = eval_print_time_accuracy(droot, catalog_models)
    c5, d5 = eval_runtime_and_explainability(droot, STAGING_DIR, cold_s, warm_s, res_cold, res_warm, md_path, json_path)

    composite = round(25.0 * c1 + 25.0 * c2 + 20.0 * c3 + 15.0 * c4 + 15.0 * c5, 3)

    # Run pytest gate
    pt = subprocess.run(
        [sys.executable, "-m", "pytest", str(SPRINT_CODE_DIR), "-q"],
        capture_output=True,
        text=True,
        cwd=str(WORKSPACE),
    )
    pytest_ok = pt.returncode == 0

    floor_details = {
        "pytest_pass": pytest_ok,
        "drive_untouched": drive_untouched,
        "zero_velvet_leaks": len(d3["velvet_leaks"]) == 0 and d3["checks"]["synthetic_firewall_exact"],
        "all_235_scored": d3["checks"]["all_235_scored"],
        "lane_a_exact_match": d3["checks"]["lane_a_exact_match"],
    }
    floor_pass = all(floor_details.values())

    report = {
        "round_id": round_id,
        "composite_score": composite,
        "floor_pass": floor_pass,
        "floor_details": floor_details,
        "components": {
            "c1_metadata_coverage_25": {"rate": c1, "pts": round(25.0 * c1, 2), "details": d1},
            "c2_empirical_traction_25": {"rate": c2, "pts": round(25.0 * c2, 2), "details": d2},
            "c3_triage_firewall_20": {"rate": c3, "pts": round(20.0 * c3, 2), "details": d3},
            "c4_print_time_accuracy_15": {"rate": c4, "pts": round(15.0 * c4, 2), "details": d4},
            "c5_runtime_explainability_15": {"rate": c5, "pts": round(15.0 * c5, 2), "details": d5},
        },
        "pytest_tail": (pt.stdout or pt.stderr).strip().splitlines()[-3:],
    }

    (STAGING_DIR / f"benchmark_{round_id}.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    if record:
        cb_res = circuit_breaker.record_round(
            STAGING_DIR,
            round_id,
            composite,
            floor_pass,
            floor_details=floor_details,
            metrics={
                "c1_pts": round(25.0 * c1, 2),
                "c2_pts": round(25.0 * c2, 2),
                "c3_pts": round(20.0 * c3, 2),
                "c4_pts": round(15.0 * c4, 2),
                "c5_pts": round(15.0 * c5, 2),
                "loocv_rho": d2["loocv_spearman_rho"],
                "med_ape_h": d4["median_ape_hours"],
                "med_ape_g": d4["median_ape_grams"],
                "cold_s": round(cold_s, 2),
                "warm_s": round(warm_s, 2),
            },
            is_pivot=is_pivot,
            hypothesis=hypothesis,
            notes=notes,
            champion_files=[
                str(SPRINT_CODE_DIR / "print_roi_scorer.py"),
                str(SPRINT_CODE_DIR / "benchmark_roi_scorer.py"),
                str(SPRINT_CODE_DIR / "test_print_roi_scorer.py"),
            ],
        )
        report["circuit_breaker"] = cb_res

    return report


def main() -> int:
    ap = argparse.ArgumentParser(description="Benchmark print_roi_scorer.py")
    ap.add_argument("--round", required=True, help="Round label e.g. R0, R1")
    ap.add_argument("--record", action="store_true", help="Record round to circuit_breaker ledger")
    ap.add_argument("--pivot", action="store_true", help="Mark as architectural pivot")
    ap.add_argument("--hypothesis", default="")
    ap.add_argument("--notes", default="")
    args = ap.parse_args()

    rep = run_benchmark(args.round, record=args.record, is_pivot=args.pivot, hypothesis=args.hypothesis, notes=args.notes)
    print(json.dumps(rep, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
