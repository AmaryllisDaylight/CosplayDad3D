#!/usr/bin/env python3
"""
Single-Round Runner for the 7-Round Programmatic Cosplay Sword Lab (`run_round.py`)
===================================================================================
Builds all 4 benchmark swords for round `R01..R07`, runs exact watertight & sword-ergonomic QA,
batch-renders 3-panel Studio Cycles Audit sheets (`sword_audit`) + 3:4 Portrait Heroes (`sword_hero`)
in ONE Blender OPTIX call, and composes Concept-vs-CAD inspection strips on Google Drive.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
import time
from pathlib import Path
from typing import Dict, List, Tuple

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

from cosplaydad.cad.render import render_weapon_batch
import dev_rounds_engine as eng
import lab_utils as lu


# Map benchmark key -> (concept_id, filename, flip_vertical_to_match_tip_up)
BENCHMARK_CONCEPT_MAP: Dict[str, Tuple[str, str, bool]] = {
    "B1_CathedralGreatsword": ("C01", "C01_Cathedral_Reliquary_Greatsword.jpg", False),
    "B2_ClockworkRapier":     ("C03", "C03_Clockwork_Astrolabe_Swept_Rapier.jpg", False),
    "B3_KumikoKatana":        ("C04", "C04_Shogun_Kumiko_Dragon_Katana.jpg", False),
    "B4_AbyssalBoneWarblade": ("C05", "C05_Abyssal_Briar_Bone_Warblade.jpg", False),
}


def run_round(round_code: str, samples: int = 32) -> Dict[str, object]:
    t0 = time.perf_counter()
    drive_lab = lu.get_lab_drive_dir()
    concepts_dir = drive_lab / "Concepts_10"
    round_dir = drive_lab / "Dev_Rounds_R01_R07" / round_code
    round_dir.mkdir(parents=True, exist_ok=True)
    stl_dir = drive_lab / "STLs" / round_code
    stl_dir.mkdir(parents=True, exist_ok=True)
    flip_dir = drive_lab / "Flipbook"

    builders = eng.ROUND_BUILDERS[round_code]
    qa_results: Dict[str, dict] = {}
    render_jobs: List[dict] = []
    meta_list: List[Tuple[str, Path, bool, Path, Path, Path]] = []

    print(f"\n================ {round_code} PROGRAMMATIC SWORD BUILD ================")
    for key, fn in builders.items():
        tb = time.perf_counter()
        m = fn()
        stl_p = stl_dir / f"{round_code}_{key}.stl"
        lu.export_manifold_stl(m, stl_p, keep_largest_island=True, max_tris=460_000)
        qa = lu.audit_sword_stl(stl_p)
        qa_results[key] = qa
        dt = time.perf_counter() - tb
        print(
            f"  [{key}] {dt:.1f}s | {qa['dims_mm'][0]}x{qa['dims_mm'][1]}x{qa['dims_mm'][2]}mm | "
            f"{qa['triangles']:,} tris | open={qa['open_edges']} nm={qa['nonmanifold_edges']} "
            f"deg={qa['degenerate_tris']} isl={qa['islands']} | pass={qa['qa_pass']}"
        )

        audit_png = round_dir / f"{round_code}_{key}_Audit3P.png"
        hero_png = round_dir / f"{round_code}_{key}_Hero.png"
        render_jobs.append({
            "stl": str(stl_p),
            "out": str(audit_png),
            "preset": "sword_audit",
            "width": 1620,
            "height": 900,
            "samples": samples,
        })
        render_jobs.append({
            "stl": str(stl_p),
            "out": str(hero_png),
            "preset": "sword_hero",
            "width": 660,
            "height": 920,
            "samples": samples,
        })
        c_tag, c_fname, flip_v = BENCHMARK_CONCEPT_MAP[key]
        meta_list.append((key, concepts_dir / c_fname, flip_v, audit_png, hero_png, stl_p))

    tr = time.perf_counter()
    print(f"  [Cycles OPTIX] Batch rendering {len(render_jobs)} views in 1 Blender process...")
    render_weapon_batch(render_jobs, samples=samples)
    print(f"  [Cycles OPTIX] Done in {time.perf_counter() - tr:.1f}s")

    strips: List[Path] = []
    for key, concept_p, flip_v, audit_png, hero_png, stl_p in meta_list:
        strip_p = round_dir / f"{round_code}_{key}_ConceptVsCAD.jpg"
        lu.compose_concept_vs_cad_sheet(
            concept_p, audit_png, f"{round_code} — {key}", qa_results[key], strip_p, flip_concept_v=flip_v
        )
        strips.append(strip_p)

    stacked = round_dir / f"Round_{round_code}_Audit_Sheet.jpg"
    lu.stack_review_strips(
        strips,
        stacked,
        title=f"COSPLAYDAD3D SWORD FORGE LAB — {round_code} CONCEPT vs PROGRAMMATIC CAD AUDIT",
    )
    shutil.copy2(stacked, flip_dir / f"01_{round_code}_Audit_Sheet.jpg")

    report = {
        "round": round_code,
        "elapsed_sec": round(time.perf_counter() - t0, 1),
        "qa": qa_results,
        "audit_sheet": str(stacked),
    }
    (round_dir / f"{round_code}_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"  [SAVED] {stacked} ({report['elapsed_sec']}s total)")
    return report


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("round_code", choices=sorted(eng.ROUND_BUILDERS.keys()))
    ap.add_argument("--samples", type=int, default=32)
    args = ap.parse_args()
    run_round(args.round_code, samples=args.samples)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
