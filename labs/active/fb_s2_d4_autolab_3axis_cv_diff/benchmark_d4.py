#!/usr/bin/env python3
"""
ForgeBlitz Stage 2 Pack-D Benchmark Harness (`benchmark_d4.py`)
===============================================================
Executes real headless Blender OPTIX 3-axis calibration, adversarial 3D
distortion trap detection, and full end-to-end AutoLab V10 Concept-to-Kit
Autopilot benchmarks against the 3 real READ-ONLY Google Drive models:

  1. 3D Curved Mask:   MW_304B Jester Mask (`wearable`)
  2. 3D Weapon/Dagger: MW_10 Dragon Wing Fantasy Dagger (`weapon`)
  3. 3D Terrain Ruin:  MW_500 Foldable Gothic Two-Storey Ruin (`terrain`)

Writes ALL scratch outputs, STLs, `.3mf`s, renders, manifests, and benchmark
reports strictly inside:
  `c:\\P\\CosplayDad3D\\_local_blitz_staging\\fb_s2_d4_autolab_3axis_cv_diff`
Google Drive is treated as 100% READ-ONLY and verified untouched!
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

from PIL import Image

# Ensure sandbox + repo root import cleanly
SANDBOX_DIR = Path(__file__).resolve().parent
REPO_ROOT = SANDBOX_DIR.parents[2]
for p in (str(REPO_ROOT), str(SANDBOX_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from cosplaydad.ops.forgeblitz_breaker import heartbeat, record_round

from autolab_v10_autopilot import (
    AutopilotConfig,
    AutoLabV10Mixin,
    run_autolab_v10_autopilot,
)
from multiview_3axis_cv_diff import (
    AXES,
    ThreeAxisRenderConfig,
    compare_3axis_bundles,
    generate_adversarial_3d_traps,
    render_3axis_calibration_sheet,
    render_3axis_ortho_batch,
    verify_blender_ortho_calibration,
)


STAGING_DIR = Path(r"c:\P\CosplayDad3D\_local_blitz_staging\fb_s2_d4_autolab_3axis_cv_diff")

DRIVE_BENCHMARKS: Dict[str, Dict[str, Any]] = {
    "mw304b_mask": {
        "stl": Path(
            r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_304B_Jester_Mask_Only"
            r"\05_Final_STL_Under500k\01B_Jester_Mask_V2_IntegratedHorns_Upright_mm.stl"
        ),
        "domain": "wearable",
        "title": "Jester Mask Integrated Horns Cosplay",
    },
    "mw10_dagger": {
        "stl": Path(
            r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_10_Fantasy_Dagger"
            r"\05_Final_STL_Under500k\MW10_Dragon_Wing_Fantasy_Dagger_Full_Ergonomic_mm.stl"
        ),
        "domain": "weapon",
        "title": "Dragon Wing Fantasy Dagger Cosplay Prop",
    },
    "mw500_ruin": {
        "stl": Path(
            r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_500_Foldable_Gothic_Two_Storey_Ruin"
            r"\05_Final_STL_Under500k\MW_500_foldable_ruin_hinged_walls.stl"
        ),
        "domain": "terrain",
        "title": "Foldable Gothic Two Storey Ruin 28mm | GrimDad",
    },
}


def _snapshot_drive_mtimes() -> Dict[str, Tuple[int, int]]:
    snap: Dict[str, Tuple[int, int]] = {}
    for k, info in DRIVE_BENCHMARKS.items():
        p = info["stl"]
        st = p.stat()
        snap[k] = (int(st.st_size), int(st.st_mtime_ns))
    return snap


def _run_pytest_sandbox() -> Tuple[bool, int, int, str]:
    res = subprocess.run(
        [sys.executable, "-m", "pytest", str(SANDBOX_DIR), "-q"],
        capture_output=True,
        text=True,
        timeout=300,
    )
    out = (res.stdout or "") + "\n" + (res.stderr or "")
    passed = 0
    failed = 0
    import re

    mp = re.search(r"(\d+)\s+passed", out)
    mf = re.search(r"(\d+)\s+failed", out)
    if mp:
        passed = int(mp.group(1))
    if mf:
        failed = int(mf.group(1))
    return (res.returncode == 0 and passed > 0 and failed == 0), passed, failed, out[-1200:]


def run_benchmark(
    round_id: str = "R0",
    *,
    record_to_breaker: bool = False,
    is_pivot: bool = False,
    hypothesis: str = "",
    notes: str = "",
    resolution: int = 640,
    clay_samples: int = 24,
    run_reel: bool = True,
) -> Dict[str, Any]:
    t0 = time.time()
    STAGING_DIR.mkdir(parents=True, exist_ok=True)
    drive_before = _snapshot_drive_mtimes()
    heartbeat(STAGING_DIR, f"{round_id}_start", "Starting Pack-D 3-Axis CV + V10 Autopilot benchmark")

    # =========================================================================
    # PART 1 & 2: 3 Real Drive Benchmarks + Full 15-Case Adversarial Trap Suite
    #             Rendered in ONE batched headless Blender OPTIX session!
    # =========================================================================
    cal_root = STAGING_DIR / "01_drive_3axis_calibration"
    traps_root = STAGING_DIR / "02_adversarial_3d_traps"
    cal_root.mkdir(parents=True, exist_ok=True)
    traps_root.mkdir(parents=True, exist_ok=True)

    heartbeat(STAGING_DIR, f"{round_id}_traps_gen", "Generating adversarial 3D distortion traps in staging")
    all_traps: Dict[str, Dict[str, Dict[str, Any]]] = {}
    render_jobs: List[Dict[str, Any]] = []
    job_index: List[Tuple[str, str]] = []  # (model_key, "ref" | trap_id)

    for mkey, minfo in DRIVE_BENCHMARKS.items():
        render_jobs.append(
            {
                "stl": minfo["stl"],
                "out_dir": cal_root / mkey / "renders",
                "resolution": resolution,
                "clay_samples": clay_samples,
            }
        )
        job_index.append((mkey, "ref"))

        mtraps = generate_adversarial_3d_traps(minfo["stl"], traps_root / mkey / "stls")
        all_traps[mkey] = mtraps
        for tid, tinfo in mtraps.items():
            render_jobs.append(
                {
                    "stl": Path(tinfo["stl"]),
                    "out_dir": traps_root / mkey / "renders" / tid,
                    "resolution": resolution,
                    "clay_samples": max(16, clay_samples - 4),
                }
            )
            job_index.append((mkey, tid))

    # Re-use already-rendered 3-axis OPTIX bundles in staging when present & matching resolution
    # (only re-render missing jobs) so R1..Rn focus compute on new code upgrades!
    jobs_to_render: List[Dict[str, Any]] = []
    cached_metas: Dict[Tuple[str, str], Dict[str, Any]] = {}
    for (mkey, kind), job in zip(job_index, render_jobs):
        mp = Path(job["out_dir"]) / "three_axis_meta.json"
        if mp.is_file():
            try:
                m_prev = json.loads(mp.read_text(encoding="utf-8"))
                if (
                    int(m_prev.get("resolution", 0)) == int(job["resolution"])
                    and all(Path(m_prev["axes"][ax]["clay"]).is_file() for ax in AXES)
                    and all(Path(m_prev["axes"][ax]["normal"]).is_file() for ax in AXES)
                    and all(Path(m_prev["axes"][ax]["depth"]).is_file() for ax in AXES)
                ):
                    cached_metas[(mkey, kind)] = m_prev
                    continue
            except Exception:
                pass
        jobs_to_render.append(job)

    t_bl = time.time()
    if jobs_to_render:
        heartbeat(
            STAGING_DIR,
            f"{round_id}_blender_3axis",
            f"Rendering {len(jobs_to_render)} STLs in 1 OPTIX batch ({len(cached_metas)} cached)",
        )
        new_metas = render_3axis_ortho_batch(
            jobs_to_render,
            cfg=ThreeAxisRenderConfig(resolution=resolution, clay_samples=clay_samples),
        )
        by_out = {str(Path(j["out_dir"]).resolve()): m for j, m in zip(jobs_to_render, new_metas)}
    else:
        by_out = {}
    blender_batch_s = round(time.time() - t_bl, 2)

    ref_metas: Dict[str, Dict[str, Any]] = {}
    trap_metas: Dict[str, Dict[str, Dict[str, Any]]] = {k: {} for k in DRIVE_BENCHMARKS}
    for (mkey, kind), job in zip(job_index, render_jobs):
        meta = cached_metas.get((mkey, kind)) or by_out[str(Path(job["out_dir"]).resolve())]
        if kind == "ref":
            ref_metas[mkey] = meta
        else:
            trap_metas[mkey][kind] = meta

    # Verify calibration on all 3 real Drive benchmarks
    heartbeat(STAGING_DIR, f"{round_id}_calibration", "Verifying Blender 3-axis calibration vs analytical STL")
    cal_reports: Dict[str, Dict[str, Any]] = {}
    cal_sheets: List[str] = []
    for mkey, rmeta in ref_metas.items():
        crep = verify_blender_ortho_calibration(rmeta)
        csheet = cal_root / mkey / f"{mkey}_3axis_calibration.jpg"
        render_3axis_calibration_sheet(rmeta, crep, csheet, title=f"3-AXIS CALIBRATION — {DRIVE_BENCHMARKS[mkey]['title']}")
        crep["calibration_sheet"] = str(csheet)
        cal_reports[mkey] = crep
        cal_sheets.append(str(csheet))

    # Evaluate all 15 adversarial 3D distortion traps (3 Drive models x 5 cases)
    heartbeat(STAGING_DIR, f"{round_id}_trap_eval", "Evaluating 15 adversarial 3D distortion trap cases")
    trap_results: Dict[str, Dict[str, Any]] = {}
    trap_sheets: List[str] = []
    total_traps = 0
    correct_traps = 0
    pancake_bloat_total = 0
    pancake_bloat_caught = 0
    pancake_bloat_front_fooled = 0

    for mkey in DRIVE_BENCHMARKS:
        trap_results[mkey] = {}
        for tid, tinfo in all_traps[mkey].items():
            total_traps += 1
            # Emit visual diagnostic sheets for hero traps (mask pancake/bloat/shear/twist + dagger pancake + ruin bloat)
            emit_sheet = (
                mkey == "mw304b_mask"
                or tid in ("pancake_025", "bloat_200")
            )
            sheet_p = (traps_root / mkey / f"{mkey}__{tid}_3axis_diff.jpg") if emit_sheet else None
            diff = compare_3axis_bundles(
                ref_metas[mkey],
                trap_metas[mkey][tid],
                scale_mode="physical_mm",
                out_sheet=sheet_p,
                title=f"3-AXIS TRAP: {mkey.upper()} — {tid.upper()}",
            )
            if sheet_p is not None and sheet_p.is_file():
                trap_sheets.append(str(sheet_p))

            expect_pass = bool(tinfo["expect_pass"])
            expect_spoof = bool(tinfo["expect_spoof"])

            if expect_spoof:
                # Spoof MUST fool front-only (front_iou >= 0.96; > 0.98 for pancake/bloat) AND be caught by 3-axis!
                front_fooled = diff.front_iou >= (0.98 if tid in ("pancake_025", "bloat_200") else 0.96)
                side_or_top_dropped = min(diff.side_iou, diff.top_iou) < 0.80
                ok_case = (not diff.three_axis_pass) and diff.spoof_detected and front_fooled and side_or_top_dropped
            else:
                ok_case = diff.three_axis_pass and (not diff.spoof_detected)

            if ok_case:
                correct_traps += 1
            if tid in ("pancake_025", "bloat_200"):
                pancake_bloat_total += 1
                if diff.front_iou > 0.98:
                    pancake_bloat_front_fooled += 1
                if (not diff.three_axis_pass) and diff.spoof_detected and min(diff.side_iou, diff.top_iou) < 0.80:
                    pancake_bloat_caught += 1

            trap_results[mkey][tid] = {
                "case_correct": ok_case,
                "expect_pass": expect_pass,
                "expect_spoof": expect_spoof,
                "front_iou": diff.front_iou,
                "side_iou": diff.side_iou,
                "top_iou": diff.top_iou,
                "mean_chamfer_mm": diff.mean_chamfer_mm,
                "depth_scale_ratio": diff.depth_scale_ratio,
                "depth_thickness_ratio_error": diff.depth_thickness_ratio_error,
                "bilateral_x_symmetry_drift": diff.bilateral_x_symmetry_drift,
                "mean_interior_ssim": diff.mean_interior_ssim,
                "mean_edge_f1": diff.mean_edge_f1,
                "mean_normal_cos_sim": diff.mean_normal_cos_sim,
                "composite_3axis_score": diff.composite_3axis_score,
                "front_only_would_pass": diff.front_only_would_pass,
                "three_axis_pass": diff.three_axis_pass,
                "spoof_detected": diff.spoof_detected,
                "spoof_type": diff.spoof_type,
                "diagnostic_sheet": diff.diagnostic_sheet,
            }

    trap_accuracy = correct_traps / max(1, total_traps)

    # =========================================================================
    # PART 3: End-to-End AutoLab V10 Concept-to-Kit Autopilot Runs
    #   Run A: MW_10 Fantasy Dagger (weapon, full dual-bed split + keys + 4:3 + 9:16 + MP4 reel!)
    #   Run B: MW_500 Foldable Gothic Ruin (GrimDad terrain, intact PIP dual-bed P2S+A1M + 4:3 + 9:16!)
    # =========================================================================
    auto_root = STAGING_DIR / "03_v10_autopilot_runs"
    auto_root.mkdir(parents=True, exist_ok=True)

    heartbeat(STAGING_DIR, f"{round_id}_autopilot_dagger", "Running full V10 Autopilot on MW_10 Dagger")
    dagger_res = run_autolab_v10_autopilot(
        DRIVE_BENCHMARKS["mw10_dagger"]["stl"],
        auto_root / "MW_10_Fantasy_Dagger",
        AutopilotConfig(
            asset_id="MW_10_Fantasy_Dagger",
            title=DRIVE_BENCHMARKS["mw10_dagger"]["title"],
            domain="weapon",
            printers=("P2S", "A1M"),
            run_slicer=True,
            compile_kits=True,
            render_exploded_suite=True,
            render_reel=run_reel,
            render_cutaway=False,
            render_plate_audit_3d=True,
            top_k_orient=1,
            three_axis_resolution=resolution,
            three_axis_samples=clay_samples,
        ),
        precomputed_3axis_meta=ref_metas["mw10_dagger"],
        heartbeat_cb=lambda st, msg: heartbeat(STAGING_DIR, st, msg),
    )

    heartbeat(STAGING_DIR, f"{round_id}_autopilot_ruin", "Running full V10 Autopilot on MW_500 Foldable Ruin")
    ruin_res = run_autolab_v10_autopilot(
        DRIVE_BENCHMARKS["mw500_ruin"]["stl"],
        auto_root / "MW_500_Foldable_Gothic_Ruin",
        AutopilotConfig(
            asset_id="MW_500_Foldable_Gothic_Ruin",
            title=DRIVE_BENCHMARKS["mw500_ruin"]["title"],
            domain="terrain",
            printers=("P2S", "A1M"),
            run_slicer=True,
            compile_kits=True,
            render_exploded_suite=True,
            render_reel=False,  # Dagger already proves full H.264 MP4 reel; Ruin renders 4:3 + 9:16 stills!
            render_cutaway=False,
            render_plate_audit_3d=True,
            preserve_pip_multi_body=True,
            three_axis_resolution=resolution,
            three_axis_samples=clay_samples,
        ),
        precomputed_3axis_meta=ref_metas["mw500_ruin"],
        heartbeat_cb=lambda st, msg: heartbeat(STAGING_DIR, st, msg),
    )

    # =========================================================================
    # PART 4: Visual Proof Hygiene, AutoLab Integration & Drive Integrity Check
    # =========================================================================
    heartbeat(STAGING_DIR, f"{round_id}_pytest_and_audit", "Running pytest & Drive read-only verification")
    pytest_ok, tests_passed, tests_failed, pytest_tail = _run_pytest_sandbox()

    drive_after = _snapshot_drive_mtimes()
    drive_untouched = drive_before == drive_after

    # Verify every proof sheet <= 1600 px wide & valid image
    proof_sheets = list(cal_sheets) + list(trap_sheets)
    for r in (dagger_res, ruin_res):
        vs = r.outputs.get("visual_summary_sheet")
        if vs:
            proof_sheets.append(vs)

    sheet_checks: List[Dict[str, Any]] = []
    for sp_str in proof_sheets:
        sp = Path(sp_str)
        ok_im = False
        dims = (0, 0)
        if sp.is_file():
            with Image.open(sp) as im:
                dims = im.size
                ok_im = (dims[0] <= 1600 and dims[0] >= 600 and dims[1] >= 400)
        sheet_checks.append({"path": str(sp), "size": list(dims), "valid_compact": ok_im})

    all_sheets_compact = bool(sheet_checks) and all(c["valid_compact"] for c in sheet_checks)

    # Verify AutoLabSession mixin integration cleanly in memory
    mixin_ok = hasattr(AutoLabV10Mixin, "evaluate_round_3axis") and hasattr(AutoLabV10Mixin, "run_v10_autopilot")

    # =========================================================================
    # COMPOSITE SCORE S (0-100) & HARD FLOOR GATES
    # =========================================================================
    # Term 1 (35 pts): three_axis_distortion_trap_detection_accuracy
    s_traps = 35.0 * trap_accuracy

    # Term 2 (25 pts): real_drive_3model_multiview_calibration
    cal_pass_frac = sum(1 for r in cal_reports.values() if r["calibration_pass"]) / len(cal_reports)
    mean_cal_iou = sum(r["min_axis_cal_iou"] for r in cal_reports.values()) / len(cal_reports)
    max_dim_err = max(r["max_dim_err_pct"] for r in cal_reports.values())
    dim_factor = max(0.0, min(1.0, 1.0 - max(0.0, max_dim_err - 0.5) / 5.0))
    cal_norm = 0.50 * cal_pass_frac + 0.35 * min(1.0, mean_cal_iou / 0.985) + 0.15 * dim_factor
    s_cal = 25.0 * cal_norm

    # Term 3 (25 pts): v10_end_to_end_autopilot_pipeline_pass
    all_auto_stages = list(dagger_res.stages.values()) + list(ruin_res.stages.values())
    stage_pass_frac = sum(1 for st in all_auto_stages if st.get("passed")) / max(1, len(all_auto_stages))
    reel_ok = (not run_reel) or bool(
        (dagger_res.stages.get("exploded_reel_studio", {}).get("data", {}).get("reel_probe") or {}).get("valid")
    )
    auto_overall_frac = 0.5 * (int(dagger_res.overall_pass) + int(ruin_res.overall_pass))
    auto_norm = 0.50 * stage_pass_frac + 0.35 * auto_overall_frac + 0.15 * (1.0 if reel_ok else 0.0)
    s_auto = 25.0 * auto_norm

    # Term 4 (15 pts): visual_proof_and_autolab_integration_cleanliness
    clean_checks = [
        all_sheets_compact,
        mixin_ok,
        drive_untouched,
        pytest_ok,
        bool(dagger_res.outputs.get("audit_rules_v2_manifest") and Path(dagger_res.outputs["audit_rules_v2_manifest"]).is_file()),
        bool(ruin_res.outputs.get("audit_rules_v2_manifest") and Path(ruin_res.outputs["audit_rules_v2_manifest"]).is_file()),
    ]
    s_clean = 15.0 * (sum(1 for c in clean_checks if c) / len(clean_checks))

    composite_s = round(s_traps + s_cal + s_auto + s_clean, 3)

    floor_details = {
        "pytest_100_green": pytest_ok,
        "tests_passed": tests_passed,
        "tests_failed": tests_failed,
        "pancake_bloat_spoofs_caught_100pct": (pancake_bloat_caught == pancake_bloat_total and pancake_bloat_total == 6),
        "pancake_bloat_front_fooled_gt098": (pancake_bloat_front_fooled == pancake_bloat_total and pancake_bloat_total == 6),
        "all_3_drive_3axis_renders_pass": all(r["calibration_pass"] for r in cal_reports.values()),
        "v10_autopilot_end_to_end_pass": bool(dagger_res.overall_pass and ruin_res.overall_pass),
        "drive_untouched": drive_untouched,
        "all_proof_sheets_le_1600px": all_sheets_compact,
    }
    floor_pass = all(
        bool(floor_details[k])
        for k in (
            "pytest_100_green",
            "pancake_bloat_spoofs_caught_100pct",
            "pancake_bloat_front_fooled_gt098",
            "all_3_drive_3axis_renders_pass",
            "v10_autopilot_end_to_end_pass",
            "drive_untouched",
        )
    )

    summary_payload = {
        "round_id": round_id,
        "score": composite_s,
        "floor_pass": floor_pass,
        "floor_details": floor_details,
        "score_breakdown": {
            "three_axis_distortion_trap_detection_accuracy_35": round(s_traps, 3),
            "real_drive_3model_multiview_calibration_25": round(s_cal, 3),
            "v10_end_to_end_autopilot_pipeline_pass_25": round(s_auto, 3),
            "visual_proof_and_autolab_integration_cleanliness_15": round(s_clean, 3),
        },
        "trap_summary": {
            "correct": correct_traps,
            "total": total_traps,
            "accuracy": round(trap_accuracy, 4),
            "pancake_bloat_caught": pancake_bloat_caught,
            "pancake_bloat_front_fooled": pancake_bloat_front_fooled,
            "pancake_bloat_total": pancake_bloat_total,
        },
        "blender_batch_18models_s": blender_batch_s,
        "calibration_reports": cal_reports,
        "trap_results": trap_results,
        "autopilot_dagger": {
            "overall_pass": dagger_res.overall_pass,
            "elapsed_s": dagger_res.elapsed_s,
            "outputs": dagger_res.outputs,
            "failures": dagger_res.failures,
        },
        "autopilot_ruin": {
            "overall_pass": ruin_res.overall_pass,
            "elapsed_s": ruin_res.elapsed_s,
            "outputs": ruin_res.outputs,
            "failures": ruin_res.failures,
        },
        "sheet_checks": sheet_checks,
        "pytest_tail": pytest_tail,
        "total_elapsed_s": round(time.time() - t0, 2),
    }

    rep_path = STAGING_DIR / f"benchmark_{round_id}.json"
    rep_path.write_text(json.dumps(summary_payload, indent=2), encoding="utf-8")

    if record_to_breaker:
        champ_files = [
            str(SANDBOX_DIR / "multiview_3axis_cv_diff.py"),
            str(SANDBOX_DIR / "autolab_v10_autopilot.py"),
            str(SANDBOX_DIR / "benchmark_d4.py"),
            str(SANDBOX_DIR / "test_3axis_cv_and_autopilot.py"),
        ]
        err_sig = "" if floor_pass else ";".join(k for k, v in floor_details.items() if isinstance(v, bool) and not v)
        br = record_round(
            STAGING_DIR,
            round_id,
            composite_s,
            floor_pass,
            floor_details=floor_details,
            metrics=summary_payload["score_breakdown"],
            error_sig=err_sig,
            is_pivot=is_pivot,
            hypothesis=hypothesis,
            notes=notes,
            champion_files=champ_files,
        )
        summary_payload["breaker"] = br

    return summary_payload


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Pack-D 3-Axis CV Diff & AutoLab V10 Autopilot Benchmark")
    ap.add_argument("--round", default="R0")
    ap.add_argument("--record", action="store_true", help="Record round into forgeblitz_breaker")
    ap.add_argument("--pivot", action="store_true")
    ap.add_argument("--hypothesis", default="")
    ap.add_argument("--notes", default="")
    ap.add_argument("--resolution", type=int, default=640)
    ap.add_argument("--samples", type=int, default=24)
    ap.add_argument("--no-reel", action="store_true")
    args = ap.parse_args(argv)

    res = run_benchmark(
        round_id=args.round,
        record_to_breaker=args.record,
        is_pivot=args.pivot,
        hypothesis=args.hypothesis,
        notes=args.notes,
        resolution=args.resolution,
        clay_samples=args.samples,
        run_reel=not args.no_reel,
    )
    print(json.dumps({
        "round_id": res["round_id"],
        "score": res["score"],
        "floor_pass": res["floor_pass"],
        "floor_details": res["floor_details"],
        "score_breakdown": res["score_breakdown"],
        "trap_summary": res["trap_summary"],
        "breaker": res.get("breaker", {}).get("evaluation"),
        "total_elapsed_s": res["total_elapsed_s"],
    }, indent=2))
    return 0 if res["floor_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
