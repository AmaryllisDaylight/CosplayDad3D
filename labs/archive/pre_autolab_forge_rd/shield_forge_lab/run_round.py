#!/usr/bin/env python3
"""
Single-Round Runner for the 7-Round Programmatic Cosplay Shield Lab (`run_round.py`)
====================================================================================
Builds all 4 contrasting benchmark shields for round `R01..R07`, runs exact watertight &
ergonomic QA, batch-renders 4-panel Studio Cycles Audit sheets + 3:4 Portrait Heroes in
ONE headless Blender OPTIX process, and composes side-by-side Concept-vs-CAD inspection
sheets on Google Drive (`!cosplaydad3d/06_Parametric_Suites/09_Cosplay_Shield_Forge_Lab`).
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


BENCHMARK_CONCEPT_MAP: Dict[str, Tuple[str, str]] = {
    "B1_CathedralKite": ("C01", "C01_Cathedral_Reliquary_Kite.jpg"),
    "B2_NorseRound": ("C02", "C02_Norse_Runic_Viking_Round.jpg"),
    "B3_ClockworkBuckler": ("C03", "C03_Aether_Clockwork_Buckler.jpg"),
    "B4_AbyssalCarapace": ("C04", "C04_Abyssal_Bone_Coral.jpg"),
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
    meta_list: List[Tuple[str, Path, Path, Path, Path]] = []

    print(f"\n================ {round_code} PROGRAMMATIC SHIELD BUILD ================")
    for key, fn in builders.items():
        tb = time.perf_counter()
        m = fn()
        stl_p = stl_dir / f"{round_code}_{key}.stl"
        lu.export_manifold_stl(m, stl_p, keep_largest_island=True, max_tris=440_000)
        qa = lu.audit_shield_stl(stl_p)
        qa_results[key] = qa
        dt = time.perf_counter() - tb
        print(
            f"  [{key}] {dt:.1f}s | {qa['dims_mm'][0]}W x {qa['dims_mm'][1]}D x {qa['dims_mm'][2]}H mm | "
            f"{qa['triangles']:,} tris | open={qa['open_edges']} nm={qa['nonmanifold_edges']} "
            f"deg={qa['degenerate_tris']} isl={qa['islands']} | pass={qa['qa_pass']}"
        )

        audit_png = round_dir / f"{round_code}_{key}_Audit4P.png"
        hero_png = round_dir / f"{round_code}_{key}_Hero.png"
        render_jobs.append({
            "stl": str(stl_p),
            "out": str(audit_png),
            "preset": "shield_audit",
            "width": 1840,
            "height": 620,
            "samples": samples,
        })
        render_jobs.append({
            "stl": str(stl_p),
            "out": str(hero_png),
            "preset": "shield_hero",
            "width": 680,
            "height": 820,
            "samples": samples,
        })
        _, c_fname = BENCHMARK_CONCEPT_MAP[key]
        meta_list.append((key, concepts_dir / c_fname, audit_png, hero_png, stl_p))

    tr = time.perf_counter()
    print(f"  [Cycles OPTIX] Batch rendering {len(render_jobs)} views in 1 Blender process...")
    render_weapon_batch(render_jobs, samples=samples)
    print(f"  [Cycles OPTIX] Done in {time.perf_counter() - tr:.1f}s")

    strips: List[Path] = []
    for key, concept_p, audit_png, hero_png, stl_p in meta_list:
        strip_p = round_dir / f"{round_code}_{key}_ConceptVsCAD.jpg"
        lu.compose_concept_vs_cad_sheet(
            concept_p, audit_png, f"{round_code} — {key}", qa_results[key], strip_p
        )
        strips.append(strip_p)

    stacked = round_dir / f"Round_{round_code}_Audit_Sheet.jpg"
    lu.stack_review_strips(
        strips,
        stacked,
        title=f"COSPLAYDAD3D SHIELD FORGE LAB — {round_code} CONCEPT vs PROGRAMMATIC CAD AUDIT",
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
