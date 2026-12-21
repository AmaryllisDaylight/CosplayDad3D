#!/usr/bin/env python3
"""
AutoLab V4 Mechanisms — Ledger, Process Meta-Grader, Evolution Strips & Dark-Mode Gallery (`finalize_report.py`)
=================================================================================================================
Reads verified round QA JSONs + blind judge outcomes from `final_results.json`, builds:
  - `05_Scorecards/experiment_ledger.jsonl`
  - `05_Scorecards/process_scorecard.json` & `process_scorecard.png`
  - `05_Scorecards/{prop}_evolution.jpg` (3 strips!)
  - `index.html` (dark-mode museum gallery on Drive!)
  - Copies compact summary JPGs to `<artifact_dir>` if passed via `--artifact-dir`.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path
from typing import Any, Dict, List

THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

from cosplaydad.config import find_drive_root
from cosplaydad.labs.autolab import AutoLabLedger, grade_process, render_process_scorecard_image

import mech_judge as mj

SUITE_ROOT = find_drive_root() / "06_Parametric_Suites" / "16_AutoLab_V4_Mechanisms"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--results-json", required=True)
    ap.add_argument("--artifact-dir", default="")
    args = ap.parse_args()

    res = json.loads(Path(args.results_json).read_text(encoding="utf-8"))
    sc_dir = SUITE_ROOT / "05_Scorecards"
    sc_dir.mkdir(parents=True, exist_ok=True)
    ledger_p = sc_dir / "experiment_ledger.jsonl"
    if ledger_p.exists():
        ledger_p.unlink()
    ledger = AutoLabLedger(ledger_p)

    # Record every round honestly into AutoLabLedger
    for row in res["ledger_entries"]:
        ledger.append(row)

    scorecard = grade_process(ledger_p, out_json=sc_dir / "process_scorecard.json")
    sc_png = render_process_scorecard_image(scorecard, sc_dir / "process_scorecard.png")
    print(f"[SCORECARD] Process Grade = {scorecard.get('process_grade_out_of_10')}/10 -> {sc_png}")

    # Build evolution strips + summary cards for HTML gallery
    gallery_props: List[Dict[str, Any]] = []
    flash_scores = []
    pro_scores = []
    qa_pass_cnt = 0

    for p in res["props"]:
        pid = p["prop_id"]
        champ_r = p["champion_round"]
        concept_img = SUITE_ROOT / "00_Concepts" / f"{pid}_concept.jpg"
        evo_out = sc_dir / f"{pid}_evolution.jpg"
        stages = []
        for st in p["stages"]:
            hero_p = SUITE_ROOT / "01_Renders" / f"{pid}_{st['round']}" / f"{pid}_{st['round']}_p2_open_hero.png"
            stages.append({
                "label": st["round"],
                "hero_img": hero_p,
                "decision": st["decision"],
                "score_line": st["score_line"],
                "note": st["note"],
            })
        mj.compose_mech_evolution_strip(concept_img, stages, evo_out, title=f"{pid} — {p['title']} EVOLUTION (R1 -> {champ_r})")

        qa_path = SUITE_ROOT / "02_STLs" / f"{pid}_{champ_r}" / f"{pid}_{champ_r}_qa.json"
        qa_data = json.loads(qa_path.read_text(encoding="utf-8"))
        if qa_data.get("qa_pass"):
            qa_pass_cnt += 1
        flash_scores.append(float(p["flash_score"]))
        pro_scores.append(float(p["pro_score"]))

        gallery_props.append({
            "prop_id": pid,
            "title": p["title"],
            "dims_note": p["dims_note"],
            "bodies": qa_data["total_sub_bodies"],
            "tris": qa_data["total_triangles"],
            "poses_checked": qa_data["total_poses_checked"],
            "qa_pass": qa_data["qa_pass"],
            "clearances": qa_data["clearances"],
            "flash_score": float(p["flash_score"]),
            "pro_score": float(p["pro_score"]),
            "avg_score": 0.5 * (float(p["flash_score"]) + float(p["pro_score"])),
            "confirmation_rel": f"03_Blind_Judge/{pid}_{champ_r}_confirmation_plate.jpg",
            "final_sheet_rel": f"01_Renders/{pid}_{champ_r}/{pid}_{champ_r}_audit_4panel.jpg",
            "evolution_rel": f"05_Scorecards/{pid}_evolution.jpg",
        })

    summary = {
        "props": gallery_props,
        "mean_flash": sum(flash_scores) / max(1, len(flash_scores)),
        "mean_pro": sum(pro_scores) / max(1, len(pro_scores)),
        "qa_pass_count": qa_pass_cnt,
        "process_grade": float(scorecard.get("process_grade_out_of_10", 0.0)),
        "scorecard_rel": "05_Scorecards/process_scorecard.png",
    }
    html_p = mj.write_dark_mode_gallery(SUITE_ROOT, summary)
    print(f"[GALLERY] Wrote dark-mode Drive gallery -> {html_p}")

    if args.artifact_dir:
        ad = Path(args.artifact_dir)
        ad.mkdir(parents=True, exist_ok=True)
        copies = [sc_png, SUITE_ROOT / "04_Cutaways" / "V4_Mechanisms_Cutaways_3up.jpg"]
        for p in res["props"]:
            pid = p["prop_id"]
            cr = p["champion_round"]
            copies.extend([
                SUITE_ROOT / "03_Blind_Judge" / f"{pid}_{cr}_confirmation_plate.jpg",
                SUITE_ROOT / "01_Renders" / f"{pid}_{cr}" / f"{pid}_{cr}_audit_4panel.jpg",
                sc_dir / f"{pid}_evolution.jpg",
            ])
        for src in copies:
            if src.is_file():
                dst = ad / src.name
                shutil.copy2(src, dst)
                print(f"[ARTIFACT] Copied {dst.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
