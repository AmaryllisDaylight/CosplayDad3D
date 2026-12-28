#!/usr/bin/env python3
"""
Emit AutoLab Evolution Strip & Process Meta-Grader Scorecard (`finalize_scorecard.py`)
======================================================================================
"""

from __future__ import annotations

import json
from pathlib import Path

import cosplaydad  # noqa: F401
from cosplaydad.config import find_drive_root
from cosplaydad.labs.autolab import AutoLabSession

DRIVE_ROOT = find_drive_root()
PROJECT_DIR = DRIVE_ROOT / "05_Concept_Vault_And_Lookbooks" / "AutoLab_Sunna_ZZZ_Weapon"
BLUEPRINT_IMG = PROJECT_DIR / "concepts" / "04_Sunna_Hammer_AI_Ortho_Side_v2_blueprint.jpg"
SESSION_DIR = PROJECT_DIR / "autolab_hammer_session"
ASSET_ID = "Sunna_Mischief_Meteor_Hammer"


def main() -> None:
    sess = AutoLabSession(
        session_dir=SESSION_DIR,
        asset_id=ASSET_ID,
        concept_img=BLUEPRINT_IMG,
        domain="weapon",
        target_height_mm=1050.0,
    )

    stages = []
    for rdir in sorted(sess.rounds_dir.iterdir()):
        mp = rdir / "metrics.json"
        if not mp.is_file():
            continue
        m = json.loads(mp.read_text(encoding="utf-8"))
        img = m.get("ortho_clay") or m.get("audit_sheet")
        if img and Path(img).is_file():
            stages.append({
                "label": f"{rdir.name} (IoU {m.get('silhouette_iou', 0):.1f}% | Int {m.get('composite_interior_score', 0):.1f}%)",
                "img": img,
            })

    evo_path = sess.compose_evolution(stages, out_path=SESSION_DIR / f"{ASSET_ID}_Evolution.jpg")
    sc_path = SESSION_DIR / f"{ASSET_ID}_Process_Scorecard.png"
    grade = sess.grade(out_png=sc_path)
    print("EVOLUTION_STRIP:", evo_path)
    print("SCORECARD_PNG:", sc_path)
    print("GRADE_SUMMARY:", json.dumps({k: v for k, v in grade.items() if k != "entries"}, indent=2))


if __name__ == "__main__":
    main()
