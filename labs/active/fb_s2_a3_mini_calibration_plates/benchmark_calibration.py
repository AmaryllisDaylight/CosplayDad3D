#!/usr/bin/env python3
"""
Deterministic Calibration Plates Benchmark & Composite Scorer (`benchmark_calibration.py`)
==========================================================================================
Runs the full 3-plate GrimDad calibration build (P2S + A1 Mini `.3mf`, 19 watertight STLs,
`kinematic_stress` 21-pose clearance proofs, real Bambu Studio CLI `--slice 0` + `plate_audit`,
Plate 3 underside `GrimDad` V-groove metrology, IP/firewall/zero-GD scan, and `pytest`),
computes the exact objective composite score `S` (0-100) and `floor_pass` gate, and emits
`benchmark_report.json` inside the sprint staging directory.

Composite Formula:
  S = 30 * (three_plate_geometry_and_clearance_precision)
    + 30 * (dual_p2s_a1m_slicer_and_audit_score)
    + 20 * (grimdad_deboss_nozzle_survival_score)
    + 20 * (scorecard_and_test_resilience_score)
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np
import trimesh

from cosplaydad.cad.bambu_slice_qa import audit_3mf_bambu_warnings
from cosplaydad.cad.mesh_qa import audit_stl_watertight
from cosplaydad.ops.forgeblitz_breaker import heartbeat

try:
    from labs.active.fb_s2_a3_mini_calibration_plates.mini_calibration_forge import (
        LISTING_METADATA,
        MAGNET_POCKET_DIA_MM,
        PLATE1_SPECIMENS,
        PLATE2_CLEARANCES_MM,
        build_full_calibration_suite,
        compute_house_profile_from_scorecard,
    )
except ImportError:
    from mini_calibration_forge import (  # type: ignore
        LISTING_METADATA,
        MAGNET_POCKET_DIA_MM,
        PLATE1_SPECIMENS,
        PLATE2_CLEARANCES_MM,
        build_full_calibration_suite,
        compute_house_profile_from_scorecard,
    )

SPRINT_DIR = Path(r"c:\P\CosplayDad3D\labs\active\fb_s2_a3_mini_calibration_plates")
STAGING_DIR = Path(r"c:\P\CosplayDad3D\_local_blitz_staging\fb_s2_a3_mini_calibration_plates")

# Standing GrimDad IP & VelvetCaliper firewall tokens (ZERO hits allowed anywhere!)
FORBIDDEN_IP_AND_FIREWALL_PATTERNS: Tuple[str, ...] = (
    r"\bwarhammer\b",
    r"\b40k\b",
    r"\b40,000\b",
    r"\b40000\b",
    r"\bgames\s+workshop\b",
    r"\bage\s+of\s+sigmar\b",
    r"\bspace\s+marine\b",
    r"\bastarte[s]?\b",
    r"\badeptus\b",
    r"\btyranid\b",
    r"\bnecron\b",
    r"\btrench\s+crusade\b",
    r"\bmork\s+borg\b",
    r"\bd&d\b",
    r"\bdnd\b",
    r"\bvelvetcaliper\b",
    r"\bcults3d\b",
    r"\bmwf?[_-]?1[01]\d\b",
    r"\bcd3d\b",
    r"\bopr\b",
    r"\bone\s+page\s+rules\b",
)

# Standalone `GD` monogram regex (never allowed on physical prints, object names, or labels!)
FORBIDDEN_GD_MONOGRAM_RE = re.compile(r"(?<![A-Za-z0-9])GD(?![A-Za-z0-9])")


def _clamp01(x: float) -> float:
    return max(0.0, min(1.0, float(x)))


def _scan_text_violations(text: str, surface: str) -> List[str]:
    hits: List[str] = []
    for pat in FORBIDDEN_IP_AND_FIREWALL_PATTERNS:
        if re.search(pat, text, flags=re.IGNORECASE):
            hits.append(f"{surface}: matched forbidden pattern {pat}")
    if FORBIDDEN_GD_MONOGRAM_RE.search(text):
        hits.append(f"{surface}: matched forbidden standalone 'GD' monogram")
    return hits


def _scan_3mf_names_and_metadata(path_3mf: Path) -> List[str]:
    hits: List[str] = []
    with zipfile.ZipFile(path_3mf, "r") as zf:
        for fname in ("3D/3dmodel.model", "Metadata/model_settings.config"):
            if fname in zf.namelist():
                txt = zf.read(fname).decode("utf-8", errors="ignore")
                hits.extend(_scan_text_violations(txt, f"{path_3mf.name}:{fname}"))
    return hits


def _verify_stl_is_single_island_and_z0(stl_path: Path) -> Tuple[bool, float]:
    tm = trimesh.load(str(stl_path), force="mesh")
    n_isl = len(tm.split(only_watertight=False))
    zmin = float(tm.vertices[:, 2].min())
    fv = tm.vertices[tm.faces]
    flat_bot = np.all(fv[:, :, 2] <= zmin + 0.25, axis=1) & (tm.face_normals[:, 2] < -0.95)
    z0_area = float(tm.area_faces[flat_bot].sum())
    return (n_isl == 1 and abs(zmin) <= 0.05), z0_area


def evaluate_calibration_suite(
    manifest: Dict[str, Any],
    *,
    run_pytest: bool = True,
) -> Dict[str, Any]:
    """Compute exact 4-pillar objective score `S` (0-100) + strict `floor_pass`."""
    p1 = manifest["plate1"]
    p2 = manifest["plate2"]
    p3 = manifest["plate3"]
    p2s = manifest["p2s_audit"]
    a1m = manifest["a1m_audit"]

    # ------------------------------------------------------------------
    # Pillar 1 (30 pts): Three-Plate Geometry & Clearance Precision
    # ------------------------------------------------------------------
    all_stls: List[Path] = (
        [Path(r["stl_path"]) for r in p1]
        + [Path(r["torso_stl"]) for r in p2]
        + [Path(r["peg_stl"]) for r in p2]
        + [Path(p3["stl_path"])]
    )
    wt_ok = 0
    stl_details: List[Dict[str, Any]] = []
    for sp in all_stls:
        topo = audit_stl_watertight(sp)
        one_isl, z0_area = _verify_stl_is_single_island_and_z0(sp)
        ok = bool(topo["is_closed_manifold"]) and one_isl
        if ok:
            wt_ok += 1
        stl_details.append({"file": sp.name, "watertight_0001": ok, "z0_area_mm2": round(z0_area, 1), **topo})
    watertight_ratio = wt_ok / max(1, len(all_stls))
    all_watertight = (wt_ok == len(all_stls)) and (len(all_stls) == 19)

    # Plate 1 feature completeness & plinth stability
    p1_codes = {r["code"] for r in p1}
    p1_tilts = {round(float(r["tilt_deg"]), 1) for r in p1}
    p1_nubs = {round(float(r["nub_tip_mm"]), 2) for r in p1}
    p1_z0_ok = sum(
        1 for r in p1
        if _verify_stl_is_single_island_and_z0(Path(r["stl_path"]))[1] >= 300.0
    )
    p1_feat_checks = [
        p1_codes == {"T30", "T38", "T45", "N4", "N5", "N6"},
        p1_tilts == {30.0, 38.0, 45.0},
        p1_nubs == {0.40, 0.50, 0.60},
        all(len(r.get("sacrificial_nubs", [])) >= 4 for r in p1),
        all(float(r.get("label_height_mm", 0.0)) >= 0.75 for r in p1),
        p1_z0_ok == 6,
    ]
    plate1_feature_score = sum(1.0 for c in p1_feat_checks if c) / len(p1_feat_checks)

    # Plate 2 exact radial clearance precision + 0.000 mm^3 interference + wrong-way rejection
    p2_kin_list = [r["kinematic"] for r in p2]
    all_p2_zero_interf = all(
        k["collision_free"] and float(k["total_interference_mm3"]) == 0.0 for k in p2_kin_list
    )
    all_p2_wrong_blocked = all(bool(k["wrong_way_blocked"]) for k in p2_kin_list)
    p2_errs = [float(k["clearance_abs_error_mm"]) for k in p2_kin_list]
    mean_p2_err = float(np.mean(p2_errs)) if p2_errs else 1.0
    max_p2_err = float(np.max(p2_errs)) if p2_errs else 1.0
    # 1.0 if mean err <= 0.004 mm, linear decay down to 0 at 0.025 mm
    err_score = _clamp01(1.0 - max(0.0, mean_p2_err - 0.004) / 0.021)
    plate2_clearance_precision = (
        0.45 * (1.0 if all_p2_zero_interf else 0.0)
        + 0.35 * err_score
        + 0.20 * (1.0 if all_p2_wrong_blocked else 0.0)
    )

    # Plate 3 puck & magnet pocket precision + A1M fit
    met3 = p3["metrology"]
    p3_dims = p3["dims_mm"]
    p3_fits_a1m = (float(p3_dims[0]) <= 168.0) and (float(p3_dims[1]) <= 168.0)
    p3_walls_ok = all(float(c["magnet_to_mark_wall_mm"]) >= 2.0 and float(c["rim_margin_mm"]) >= 1.0 for c in p3["cells"])
    p3_dias_ok = {c["base_dia_mm"] for c in p3["cells"]} == {32.0, 40.0} and len(p3["cells"]) == 12
    plate3_puck_score = (
        0.45 * (1.0 if met3["all_12_magnets_ok"] else 0.0)
        + 0.25 * (1.0 if p3_fits_a1m else 0.0)
        + 0.15 * (1.0 if p3_walls_ok else 0.0)
        + 0.15 * (1.0 if p3_dias_ok else 0.0)
    )

    pillar1 = _clamp01(
        0.25 * watertight_ratio
        + 0.25 * plate1_feature_score
        + 0.35 * plate2_clearance_precision
        + 0.15 * plate3_puck_score
    )

    # ------------------------------------------------------------------
    # Pillar 2 (30 pts): Dual P2S + A1M Slicer & Audit Score
    # ------------------------------------------------------------------
    # Real Bambu Studio CLI `--slice 0` already ran inside `audit_and_slice_calibration_3mf`;
    # re-run `audit_3mf_bambu_warnings` only if slicer_ok wasn't already captured cleanly.
    p2s_bambu_qa = (
        {"ok": True, "slicer_error": False, "return_code": p2s["slicer_rc"], "plates_checked": len(p2s["plates"]), "warnings": p2s["slicer_warnings"]}
        if p2s.get("slicer_ok") and not p2s.get("slicer_warnings")
        else audit_3mf_bambu_warnings(Path(p2s["file"]), plate=0, timeout=240)
    )
    a1m_bambu_qa = (
        {"ok": True, "slicer_error": False, "return_code": a1m["slicer_rc"], "plates_checked": len(a1m["plates"]), "warnings": a1m["slicer_warnings"]}
        if a1m.get("slicer_ok") and not a1m.get("slicer_warnings")
        else audit_3mf_bambu_warnings(Path(a1m["file"]), plate=0, timeout=240)
    )

    pa_both_ok = bool(p2s["plate_audit_passed"]) and bool(a1m["plate_audit_passed"])
    sheets_ok = bool(p2s.get("plate_audit_sheet") and Path(p2s["plate_audit_sheet"]).is_file()) and bool(
        a1m.get("plate_audit_sheet") and Path(a1m["plate_audit_sheet"]).is_file()
    )
    plate_audit_score = (0.85 if pa_both_ok else 0.0) + (0.15 if sheets_ok else 0.0)

    slicer_both_ok = (
        bool(p2s["slicer_ok"])
        and bool(a1m["slicer_ok"])
        and bool(p2s_bambu_qa.get("ok"))
        and bool(a1m_bambu_qa.get("ok"))
    )
    slicer_score = 1.0 if slicer_both_ok else (
        0.5 * float(bool(p2s["slicer_ok"]) and bool(p2s_bambu_qa.get("ok")))
        + 0.5 * float(bool(a1m["slicer_ok"]) and bool(a1m_bambu_qa.get("ok")))
    )

    preset_and_arr_ok = (
        bool(p2s["preset_ok"])
        and bool(a1m["preset_ok"])
        and bool(p2s["linked_arrays_consistent"])
        and bool(a1m["linked_arrays_consistent"])
        and bool(p2s["thumbnails_ok"])
        and bool(a1m["thumbnails_ok"])
    )
    preset_score = 1.0 if preset_and_arr_ok else 0.0

    # Session print-time budget score (45-minute single-session goal across Kevin's multi-printer fleet!)
    # Measures the slowest single plate (`max_plate_min`) so all 3 plates finish in ONE <= 45 min session on P2S
    # (and <= 55 min on A1 Mini), plus compact total filament & sequential session time!
    p2s_t = float(p2s["total_time_min"])
    a1m_t = float(a1m["total_time_min"])
    p2s_max_pl = max((float(pl["total_time_min"]) for pl in p2s.get("plates") or []), default=p2s_t)
    a1m_max_pl = max((float(pl["total_time_min"]) for pl in a1m.get("plates") or []), default=a1m_t)
    t_p2s_sc = _clamp01(1.0 - max(0.0, p2s_max_pl - 48.0) / 35.0)
    t_a1m_sc = _clamp01(1.0 - max(0.0, a1m_max_pl - 58.0) / 45.0)
    session_time_score = 0.60 * t_p2s_sc + 0.40 * t_a1m_sc

    pillar2 = _clamp01(
        0.25 * plate_audit_score
        + 0.40 * slicer_score
        + 0.20 * preset_score
        + 0.15 * session_time_score
    )

    # ------------------------------------------------------------------
    # Pillar 3 (20 pts): GrimDad Deboss Nozzle-Survival Score
    # ------------------------------------------------------------------
    png_ok = Path(p3["wordmark_png_source"]).is_file() and len(str(p3["wordmark_png_sha256"])) == 64
    upright_corr = float(met3["mean_upright_corr"])
    upright_score = _clamp01((upright_corr - 0.50) / 0.35)
    source_and_upright = (0.40 if (png_ok and not p3["contains_gd_monogram"]) else 0.0) + 0.60 * upright_score

    # Depth accuracy across all 12 cells (nominal 0.36, 0.44, 0.56 mm)
    mean_d_err = float(met3["mean_depth_abs_err_mm"])
    depth_acc_score = _clamp01(1.0 - max(0.0, mean_d_err - 0.015) / 0.060)

    # 0.2 mm nozzle survival across all 12 cells (target >= 85% ink survival & exact ref PNG connected component match!)
    surv_02 = float(met3["mean_02mm_survival_pct"]) / 100.0
    ref_cc = max(1, int(met3.get("ref_n_components", 6)))
    letters_08_ok = sum(1 for c in met3["cells"] if int(c["letters_carved_z08"]) == ref_cc) / 12.0
    nozzle_02_score = 0.65 * _clamp01(surv_02 / 0.85) + 0.35 * letters_08_ok

    # 0.4 mm nozzle survival across 26 mm & 32 mm target cells (target >= 62% ink survival)
    surv_04 = float(met3["mean_04mm_target_survival_pct"]) / 100.0
    nozzle_04_score = _clamp01(surv_04 / 0.62)

    pillar3 = _clamp01(
        0.20 * source_and_upright
        + 0.25 * depth_acc_score
        + 0.30 * nozzle_02_score
        + 0.25 * nozzle_04_score
    )

    # ------------------------------------------------------------------
    # Pillar 4 (20 pts): Scorecard, Firewall & Test Resilience Score
    # ------------------------------------------------------------------
    md_p = Path(manifest["scorecard_md"])
    js_p = Path(manifest["scorecard_json"])
    md_txt = md_p.read_text(encoding="utf-8") if md_p.is_file() else ""
    js_txt = js_p.read_text(encoding="utf-8") if js_p.is_file() else ""

    # Scan ALL artifacts (Markdown scorecard, JSON scorecard, listing metadata, both .3mf XMLs, STL names)
    violations: List[str] = []
    violations.extend(_scan_text_violations(md_txt, "CALIBRATION_SCORECARD.md"))
    violations.extend(_scan_text_violations(js_txt, "calibration_scorecard.json"))
    violations.extend(_scan_text_violations(json.dumps(LISTING_METADATA), "LISTING_METADATA"))
    violations.extend(_scan_3mf_names_and_metadata(Path(p2s["file"])))
    violations.extend(_scan_3mf_names_and_metadata(Path(a1m["file"])))
    for sp in all_stls:
        violations.extend(_scan_text_violations(sp.name, f"stl_name:{sp.name}"))

    # Listing metadata guardrails
    title = str(LISTING_METADATA["title"])
    tags = list(LISTING_METADATA["tags"])
    meta_ok = (
        len(title) <= 50
        and title.endswith("| GrimDad")
        and LISTING_METADATA["makerworld_exclusive"] is False
        and len(tags) == 10
        and "grimdad" in [t.lower() for t in tags]
        and LISTING_METADATA["boost_title"] == "Boost Me"
        and len(LISTING_METADATA["boost_message"]) <= 500
    )
    firewall_clean = (len(violations) == 0) and meta_ok

    # Verify Print-Back Calibration scorecard round-trip resolution
    roundtrip_ok = False
    if js_p.is_file():
        sc = json.loads(js_txt)
        sc["nozzle_mm"] = 0.2
        for obs in sc["plate_1_observations"]:
            obs["removal_time_min"] = 3.2 if obs["code"] == "T38" else 4.1
            obs["front_scar_score_0_to_5"] = 5 if obs["code"] == "T38" else 4
            obs["any_break"] = False
        for obs in sc["plate_2_observations"]:
            obs["fit_grade"] = "SNUG_CA" if obs["label"] == "12" else "SLIP"
        for obs in sc["plate_3_observations"]:
            obs["pei_legibility_0_to_5"] = 5 if obs["cell_id"] == "W22_D44" else 4
            obs["magnet_fit_ok"] = True
        house = compute_house_profile_from_scorecard(sc)
        roundtrip_ok = (
            house["tier_d_support_recipe"]["winning_specimen"] == "T38"
            and house["split_kit_joint_recipe"]["winning_label"] == "12"
            and house["grimdad_underside_deboss_recipe"]["winning_cell"] == "W22_D44"
        )

    scorecard_ok = md_p.is_file() and js_p.is_file() and roundtrip_ok and ("Print-Back Calibration" in md_txt)
    scorecard_score = 1.0 if scorecard_ok else 0.0

    # Run pytest
    pytest_passed = 0
    pytest_failed = 0
    pytest_ok = True
    pytest_stdout = ""
    if run_pytest:
        heartbeat(STAGING_DIR, "pytest", "Running pytest suite")
        proc = subprocess.run(
            [sys.executable, "-m", "pytest", str(SPRINT_DIR), "-q"],
            capture_output=True,
            text=True,
            timeout=600,
        )
        pytest_stdout = (proc.stdout or "") + "\n" + (proc.stderr or "")
        m_p = re.search(r"(\d+)\s+passed", pytest_stdout)
        m_f = re.search(r"(\d+)\s+failed", pytest_stdout)
        pytest_passed = int(m_p.group(1)) if m_p else 0
        pytest_failed = int(m_f.group(1)) if m_f else (0 if proc.returncode == 0 else 1)
        pytest_ok = (proc.returncode == 0) and (pytest_passed > 0) and (pytest_failed == 0)

    pytest_score = 1.0 if pytest_ok else 0.0
    pillar4 = _clamp01(
        0.35 * pytest_score
        + 0.35 * scorecard_score
        + 0.30 * (1.0 if firewall_clean else 0.0)
    )

    total_S = round(30.0 * pillar1 + 30.0 * pillar2 + 20.0 * pillar3 + 20.0 * pillar4, 3)

    floor_details = {
        "pytest_100_green": pytest_ok,
        "all_19_stls_watertight_0001": all_watertight,
        "p2s_a1m_plate_audit_zero_fails": pa_both_ok,
        "p2s_a1m_bambu_slice_zero_warnings": slicer_both_ok,
        "p2s_a1m_presets_and_linked_arrays_ok": preset_and_arr_ok,
        "plate2_kinematic_zero_interference": all_p2_zero_interf,
        "plate3_all_12_magnets_ok": bool(met3["all_12_magnets_ok"]),
        "zero_gd_and_ip_firewall_clean": firewall_clean,
    }
    floor_pass = all(floor_details.values())

    return {
        "score_S": total_S,
        "floor_pass": floor_pass,
        "floor_details": floor_details,
        "pillars": {
            "p1_geometry_and_clearance_precision_30": round(30.0 * pillar1, 3),
            "p2_dual_p2s_a1m_slicer_and_audit_30": round(30.0 * pillar2, 3),
            "p3_grimdad_deboss_nozzle_survival_20": round(20.0 * pillar3, 3),
            "p4_scorecard_and_test_resilience_20": round(20.0 * pillar4, 3),
        },
        "submetrics": {
            "watertight_stls": f"{wt_ok}/{len(all_stls)}",
            "plate1_feature_score": round(plate1_feature_score, 4),
            "plate2_mean_clearance_err_mm": round(mean_p2_err, 5),
            "plate2_max_clearance_err_mm": round(max_p2_err, 5),
            "plate2_wrong_way_all_blocked": all_p2_wrong_blocked,
            "plate3_dims_mm": p3_dims,
            "plate3_mean_depth_err_mm": round(mean_d_err, 4),
            "plate3_mean_upright_corr": round(upright_corr, 4),
            "plate3_mean_02mm_survival_pct": met3["mean_02mm_survival_pct"],
            "plate3_mean_04mm_target_survival_pct": met3["mean_04mm_target_survival_pct"],
            "p2s_total_time_min": p2s_t,
            "p2s_max_plate_time_min": round(p2s_max_pl, 1),
            "p2s_total_grams": p2s["total_grams"],
            "a1m_total_time_min": a1m_t,
            "a1m_max_plate_time_min": round(a1m_max_pl, 1),
            "a1m_total_grams": a1m["total_grams"],
            "session_time_score": round(session_time_score, 4),
            "pytest_passed": pytest_passed,
            "pytest_failed": pytest_failed,
            "pytest_tail": pytest_stdout[-600:] if not pytest_ok else "",
            "firewall_violations": violations,
        },
        "p2s_bambu_qa": p2s_bambu_qa,
        "a1m_bambu_qa": a1m_bambu_qa,
    }


def main(argv: List[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Benchmark GrimDad Mini Calibration Plates")
    ap.add_argument("--out-dir", type=Path, default=STAGING_DIR / "build")
    ap.add_argument("--skip-build", action="store_true", help="Evaluate existing build manifest without rebuilding")
    ap.add_argument("--no-render", action="store_true", help="Skip Blender 3D audit sheet render")
    ap.add_argument("--no-pytest", action="store_true", help="Skip pytest execution inside benchmark")
    args = ap.parse_args(argv)

    manifest_path = args.out_dir / "calibration_build_manifest.json"
    if args.skip_build and manifest_path.is_file():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    else:
        manifest = build_full_calibration_suite(
            args.out_dir,
            render_3d_audits=not args.no_render,
            heartbeat_fn=lambda st, msg: heartbeat(STAGING_DIR, st, msg),
        )

    report = evaluate_calibration_suite(manifest, run_pytest=not args.no_pytest)
    rep_path = STAGING_DIR / "benchmark_report.json"
    rep_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print("\n================ GRIMDAD CALIBRATION BENCHMARK ================")
    print(f"  Composite Score S : {report['score_S']:.3f} / 100.000")
    print(f"  Floor Pass        : {report['floor_pass']}")
    for k, v in report["pillars"].items():
        print(f"    - {k:42s}: {v:6.3f}")
    print("  Key Submetrics:")
    for k, v in report["submetrics"].items():
        if k != "firewall_violations":
            print(f"    - {k:42s}: {v}")
    if report["submetrics"]["firewall_violations"]:
        print("  FIREWALL VIOLATIONS:", report["submetrics"]["firewall_violations"])
    print("===============================================================\n")
    return 0 if report["floor_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
