#!/usr/bin/env python3
"""
ForgeBlitz Stage 2 — Pack D Benchmark Driver (`benchmark_d2.py`)
================================================================
Runs the full closed-loop benchmark for `fb_s2_d2_autolab_wearable_armor_suite`:
  1. Builds the complete Adult M Matched 4-Piece Dark-Fantasy Gothic Armor Suite + 4 Fit Rings
  2. Executes `WearableAutoLabEvaluator` (mannequin clearances, `0°->110°` 3-lame pauldron
     flexion, real `mask_ergonomics` FOV/glasses/wall audit, blind 1" strap walls, Goldilocks
     dovetail keys, `COSPLAY / DAD 3D` inner shield, FDM surface survival, real Bambu Studio CLI
     P2S + A1 Mini `.3mf` slicing, Blender Cycles OPTIX 6-panel mannequin proof sheet,
     and full Adult S -> XL + Custom Asymmetric scaling sweep!)
  3. Executes `pytest` on `labs/active/fb_s2_d2_autolab_wearable_armor_suite`
  4. Computes the exact objective composite score `S` (0-100) + `floor_pass`
  5. Records the round into `cosplaydad.ops.forgeblitz_breaker` and prints the verdict!
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from autolab_wearable_armor_suite import (
    GothicRibbedDNA,
    WearableAutoLabEvaluator,
    generate_wearable_armor_suite,
)
from cosplaydad.ops.forgeblitz_breaker import heartbeat, record_round

SPRINT_ID = "fb_s2_d2_autolab_wearable_armor_suite"
STAGING_DIR = Path(r"c:\P\CosplayDad3D\_local_blitz_staging\fb_s2_d2_autolab_wearable_armor_suite")
CODE_DIR = HERE


def run_pytest_gate() -> tuple[bool, int, int, str]:
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", str(CODE_DIR), "-v", "--tb=short"],
        capture_output=True,
        text=True,
        timeout=600,
    )
    out = proc.stdout + "\n" + proc.stderr
    passed = 0
    failed = 0
    for line in out.splitlines():
        if " passed" in line or " failed" in line:
            import re

            mp = re.search(r"(\d+)\s+passed", line)
            mf = re.search(r"(\d+)\s+failed", line)
            if mp:
                passed = int(mp.group(1))
            if mf:
                failed = int(mf.group(1))
    return (proc.returncode == 0 and failed == 0 and passed > 0), passed, failed, out


def main() -> int:
    ap = argparse.ArgumentParser(description="Benchmark & Record Round for Pack D2 Wearable Armor Suite")
    ap.add_argument("--round", default="R0", help="Round ID (e.g. R0, R1, R2)")
    ap.add_argument("--hypothesis", default="Baseline matched 4-piece Gothic armor suite + Plate-1 fit rings + dual P2S/A1M slicer + OPTIX proof")
    ap.add_argument("--notes", default="")
    ap.add_argument("--pivot", action="store_true")
    ap.add_argument("--no-record", action="store_true")
    args = ap.parse_args()

    t0 = time.time()
    round_dir = STAGING_DIR / f"round_{args.round}"
    round_dir.mkdir(parents=True, exist_ok=True)

    heartbeat(STAGING_DIR, f"{args.round}_build", f"Building Adult M armor suite for {args.round}")
    print(f"\n=== [{SPRINT_ID}] Running Benchmark {args.round} ===")
    suite = generate_wearable_armor_suite("Adult M", GothicRibbedDNA(), out_dir=round_dir, export_stls=True)
    print(f"  Built Adult M suite in {suite['build_elapsed_s']}s | watertight_all={suite['all_watertight_0001']} | STLs={len(suite['exported_qa'])}")

    heartbeat(STAGING_DIR, f"{args.round}_evaluate", "Running WearableAutoLabEvaluator (flexion, P2S+A1M Bambu CLI, OPTIX proof, S-XL sweep)")
    ev = WearableAutoLabEvaluator()
    eval_rep = ev.evaluate_suite(
        suite,
        work_dir=round_dir,
        run_slicer=True,
        run_blender=True,
        run_s_to_xl=True,
        slicer_timeout_s=240,
    )

    heartbeat(STAGING_DIR, f"{args.round}_pytest", "Running pytest regression suite")
    pt_ok, pt_passed, pt_failed, pt_out = run_pytest_gate()
    (round_dir / "pytest_output.txt").write_text(pt_out, encoding="utf-8")

    hard_floor = {**eval_rep["hard_floor"], "pytest_green": pt_ok}
    all_failures = list(eval_rep["failures"])
    if not pt_ok:
        all_failures.append(f"PYTEST_FAILED: passed={pt_passed} failed={pt_failed}")

    floor_pass = bool(all(hard_floor.values()) and len(all_failures) == 0)
    composite_s = float(eval_rep["composite_S"])
    if not pt_ok:
        composite_s = min(composite_s, 45.0)

    summary_payload = {
        "round_id": args.round,
        "composite_S": composite_s,
        "floor_pass": floor_pass,
        "pytest": {"ok": pt_ok, "passed": pt_passed, "failed": pt_failed},
        "hard_floor": hard_floor,
        "axis_scores": eval_rep["axis_scores"],
        "failures": all_failures,
        "clearances": eval_rep["clearances"],
        "pauldron_flexion": {
            "flexion_pass": eval_rep["pauldron_flexion"]["flexion_pass"],
            "max_l2l_mm3": eval_rep["pauldron_flexion"]["max_lame_to_lame_collision_mm3"],
            "max_l2b_mm3": eval_rep["pauldron_flexion"]["max_lame_to_limb_collision_mm3"],
            "min_clr_mm": eval_rep["pauldron_flexion"]["min_limb_clearance_mm"],
            "max_gap_deg": eval_rep["pauldron_flexion"]["max_exposed_gap_deg"],
        },
        "mask_ergo_summary": {
            "combined_fov_pct": (eval_rep["mask_ergonomics"].get("fov") or {}).get("combined_fov_pct"),
            "downward_nav_fov_pct": (eval_rep["mask_ergonomics"].get("fov") or {}).get("downward_nav_fov_pct"),
            "breathing_vent_open_pct": eval_rep["mask_ergonomics"].get("breathing_vent_open_pct"),
            "eyeglasses_compatible": eval_rep["mask_ergonomics"].get("eyeglasses_compatible"),
            "wall_uniformity": eval_rep["mask_ergonomics"].get("wall_uniformity"),
        },
        "strap_min_wall_mm": eval_rep["strap_slots"]["min_outer_wall_mm"],
        "maker_mark": eval_rep["maker_mark"],
        "dovetails": eval_rep["dovetails"],
        "kits_summary": {
            pk: {
                "preset": kd["preset"],
                "plates": kd["plates"],
                "plate_audit_pass": kd["plate_audit"]["passed"],
                "slicer_ok": kd["slicer"].get("ok"),
                "slicer_warnings": kd["slicer"].get("warnings"),
                "plate1_model_min": kd["plate1_fit_rings_model_min"],
                "plate1_fil_g": kd["plate1_fit_rings_filament_g"],
                "totals": kd["totals"],
                "kit_pass": kd["kit_pass"],
            }
            for pk, kd in eval_rep["kits"].items()
        },
        "surface_craft": eval_rep["surface_craft"],
        "proof_sheet": eval_rep["proof_sheet"],
        "scaling_sweep": eval_rep["scaling_sweep"],
        "total_elapsed_s": round(time.time() - t0, 2),
    }

    report_json = round_dir / f"benchmark_{args.round}.json"
    report_json.write_text(json.dumps(summary_payload, indent=2), encoding="utf-8")

    # Also copy latest proof sheet to top-level staging path for easy inspection
    if eval_rep.get("proof_sheet") and Path(eval_rep["proof_sheet"]["proof_sheet_png"]).is_file():
        import shutil

        shutil.copy2(
            eval_rep["proof_sheet"]["proof_sheet_png"],
            STAGING_DIR / f"proof_sheet_{args.round}.png",
        )

    print(json.dumps({
        "round": args.round,
        "composite_S": composite_s,
        "floor_pass": floor_pass,
        "axis_scores": eval_rep["axis_scores"],
        "pytest": {"ok": pt_ok, "passed": pt_passed, "failed": pt_failed},
        "failures": all_failures,
        "kits_summary": summary_payload["kits_summary"],
        "proof_sheet": eval_rep["proof_sheet"]["proof_sheet_png"] if eval_rep.get("proof_sheet") else None,
        "elapsed_s": summary_payload["total_elapsed_s"],
    }, indent=2))

    if not args.no_record:
        err_sig = all_failures[0][:120] if all_failures else ""
        rec = record_round(
            STAGING_DIR,
            args.round,
            composite_s,
            floor_pass,
            floor_details=hard_floor,
            metrics=summary_payload["axis_scores"],
            error_sig=err_sig,
            is_pivot=bool(args.pivot),
            hypothesis=args.hypothesis,
            notes=args.notes or f"pytest={pt_passed}/{pt_passed + pt_failed}, failures={len(all_failures)}",
            champion_files=[
                str(CODE_DIR / "autolab_wearable_armor_suite.py"),
                str(CODE_DIR / "test_wearable_armor_suite.py"),
                str(CODE_DIR / "benchmark_d2.py"),
                str(report_json),
            ],
        )
        print("\n=== CIRCUIT BREAKER VERDICT ===")
        print(json.dumps(rec["evaluation"], indent=2))
    return 0 if floor_pass else 1


if __name__ == "__main__":
    raise SystemExit(main())
