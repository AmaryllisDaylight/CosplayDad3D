#!/usr/bin/env python3
"""Copy generated concepts to Drive suite & extract exact orthographic blueprints."""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

for _anc in Path(__file__).resolve().parents:
    if (_anc / "pyproject.toml").exists():
        if str(_anc) not in sys.path:
            sys.path.insert(0, str(_anc))
        break

from cosplaydad.config import find_drive_root
from cosplaydad.labs.autolab import extract_concept_blueprint

ART_DIR = Path(r"C:\Users\TUFGaming\.gemini\antigravity\brain\1841bbeb-5a1d-449e-80e5-db613fa9cfdc")
SUITE_DIR = find_drive_root() / "06_Parametric_Suites" / "17_AutoLab_V4_Arcane_Botanical"
CONCEPT_DIR = SUITE_DIR / "concepts"
CONCEPT_DIR.mkdir(parents=True, exist_ok=True)

ASSETS = {
    "P1_StaffHead": {
        "src": ART_DIR / "concept_p1_staff_head_1797859077271.jpg",
        "height_mm": 290.0,
    },
    "P2_ElvenLantern": {
        "src": ART_DIR / "concept_p2_elven_lantern_1797859076087.jpg",
        "height_mm": 290.0,
    },
    "P3_AstralScepter": {
        "src": ART_DIR / "concept_p3_astral_scepter_v3_1797859114513.jpg",
        "height_mm": 300.0,
    },
}

summary = {}
for aid, spec in ASSETS.items():
    dst = CONCEPT_DIR / f"{aid}_Concept.jpg"
    shutil.copy2(spec["src"], dst)
    bp = extract_concept_blueprint(dst, target_height_mm=spec["height_mm"], out_json=CONCEPT_DIR / f"{aid}_blueprint.json")
    summary[aid] = {
        "concept_path": str(dst),
        "target_height_mm": bp.get("target_height_mm"),
        "target_width_mm": bp.get("target_width_mm"),
        "aspect_w_over_h": bp.get("aspect_w_over_h"),
        "n_internal_voids": len(bp.get("internal_voids", [])),
    }
    print(f"[{aid}] {json.dumps(summary[aid])}")

(SUITE_DIR / "manifest_concepts.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
print("Saved concepts & blueprints to:", CONCEPT_DIR)
