#!/usr/bin/env python3
"""Live end-to-end stress test of Cycle 2 `terrain_compiler` + `terrain_weathering` on 4 unseen photos."""

from __future__ import annotations

import json
from pathlib import Path

from cosplaydad.config import find_drive_root
from cosplaydad.labs.autolab.pipelines import TerrainPipelineConfig, build_terrain_from_concept
from cosplaydad.labs.autolab.terrain_compiler import compile_terrain_blueprint

root = find_drive_root() / "Grim Dark" / "04_Visual_Reference_Library"
out_dir = find_drive_root() / "Grim Dark" / "08_Cycle2_AutoLab_v2_KillZone" / "00_Compiler_Unseen_Photo_Tests"
out_dir.mkdir(parents=True, exist_ok=True)

tests = [
    ("unseen_01_cathedral", root / "02_MakerWorld_Top_Models" / "09_Wernstrom_Imperial_Cathedral_Ruin_Wargame_Terrain.jpg", ""),
    ("unseen_02_trench", root / "02_MakerWorld_Top_Models" / "27_udos3dworld_Trench_Terrain_Updated.jpg", ""),
    ("unseen_03_casemate", root / "04_Gothic_Brutalist_Ruins_References" / "09_Brutalist_Atlantic_Wall_Batterie_Todt_Casemate.jpg", "concrete bunker platform"),
    ("unseen_04_l_ruin", root / "02_MakerWorld_Top_Models" / "05_TwoGoblins_Imperial_Sector_L_Shaped_Ruins.jpg", ""),
]

results = []
for tag, img, hint in tests:
    bp = compile_terrain_blueprint(img, hint_text=hint or None, out_json=out_dir / f"{tag}_blueprint.json")
    ip_ok = bp.ip_audit["ip_clean"]
    print(
        f"\n[{tag}] -> archetype={bp.archetype} (conf={bp.confidence}) | bed={bp.bed} | "
        f"weather={bp.weathering_material} (post={bp.apply_post_weathering}, amp={bp.weathering_amp_mm}) | ip_clean={ip_ok}"
    )
    print("   top3:", [(c["archetype"], c["total_score"]) for c in bp.top_candidates])
    rec = {"tag": tag, "blueprint": bp.to_dict()}

    # End-to-end auto-build + C++ weathering + terrain_audit + underside shield verification on 3 diverse unseen photos!
    if tag in ("unseen_01_cathedral", "unseen_02_trench", "unseen_03_casemate"):
        res = build_terrain_from_concept(
            img,
            out_dir / f"{tag}_auto.stl",
            work_dir=out_dir / f"{tag}_parts",
            cfg=TerrainPipelineConfig(archetype="auto", bed="auto", weathering_material="auto", hint_text=hint),
        )
        ov = res["terrain_audit"]["overhang_pct_gt52"]
        sh_ok = res["underside_foundry_shield"]["verified"]
        sh_f = res["underside_foundry_shield"]["carved_faces"]
        print(
            f"   AUTO-BUILD: pass={res['terrain_pass']} | arch={res['archetype']} | "
            f"weather={res['weathering_material']} (applied={res['weathering_applied']}) | "
            f"dims={res['terrain_audit']['dims_mm']} | ov52={ov}% | shield={sh_ok} ({sh_f}f) | {res['elapsed_s']}s"
        )
        if res["terrain_audit"]["failures"]:
            print("   FAILURES:", res["terrain_audit"]["failures"])
        rec["build"] = {
            "terrain_pass": res["terrain_pass"],
            "archetype": res["archetype"],
            "weathering_applied": res["weathering_applied"],
            "weathering_material": res["weathering_material"],
            "dims_mm": res["terrain_audit"]["dims_mm"],
            "ov52": ov,
            "shield_verified": sh_ok,
            "shield_faces": sh_f,
            "elapsed_s": res["elapsed_s"],
            "stl": res["stl"],
            "failures": res["terrain_audit"]["failures"],
        }
    results.append(rec)

(out_dir / "compiler_live_test_results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
print("\nSaved compiler live test results ->", out_dir / "compiler_live_test_results.json")
