#!/usr/bin/env python3
"""
Grimdark Terrain AutoLab 4-Piece Stress Test Runner
===================================================
Builds, audits (`audit_terrain_stl`), and renders 3x2 honest matte-clay + grazing macro
studio audit sheets for all 4 test archetypes:
  1. two_storey_corner     (Compact Two-Storey Gothic Ruined Corner)
  2. tombstone_pack        (5-Piece Grimdark Funerary Tombstone Pack)
  3. single_storey_corners (3-Piece Jagged Single-Storey Ruin Corners)
  4. scrap_substation      (Industrial Scrap Power Substation)
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

from cosplaydad.config import find_drive_root
from cosplaydad.labs.autolab.pipelines import (
    TerrainPipelineConfig,
    build_terrain_from_concept,
    render_audit_bundle,
)

BENCH_ROOT = find_drive_root() / "Grim Dark" / "06_AutoLab_Test_Bench"

UPLOADED_REFS = {
    "01_TwoStorey_Corner": Path(
        r"C:/Users/TUFGaming/.gemini/antigravity/brain/2f52502a-0333-42dc-be4d-afd81aed7efe/.user_uploaded/media_1798236278645_5729c278.jpg"
    ),
    "02_Tombstone_Pack": Path(
        r"C:/Users/TUFGaming/.gemini/antigravity/brain/2f52502a-0333-42dc-be4d-afd81aed7efe/.user_uploaded/media_1798236289151_4d31357b.png"
    ),
    "03_SingleStorey_Corners": Path(
        r"C:/Users/TUFGaming/.gemini/antigravity/brain/2f52502a-0333-42dc-be4d-afd81aed7efe/.user_uploaded/media_1798236295760_9a5cc288.jpg"
    ),
    "04_Scrap_Substation": Path(
        r"C:/Users/TUFGaming/.gemini/antigravity/brain/2f52502a-0333-42dc-be4d-afd81aed7efe/.user_uploaded/media_1798236324704_8d372423.jpg"
    ),
}

JOBS = [
    ("01_TwoStorey_Corner", "two_storey_corner", "a1_mini"),
    ("02_Tombstone_Pack", "tombstone_pack", "a1_mini"),
    ("03_SingleStorey_Corners", "single_storey_corners", "a1_mini"),
    ("04_Scrap_Substation", "scrap_substation", "a1_mini"),
]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", default="r1", help="Round tag (e.g. r1, r2, r3)")
    ap.add_argument("--only", nargs="*", default=None, help="Optional subset of job names or archetypes")
    ap.add_argument("--samples", type=int, default=28, help="Blender Cycles samples per view")
    ap.add_argument("--skip-render", action="store_true")
    args = ap.parse_args()

    ref_dir = BENCH_ROOT / "00_Reference_Inputs"
    ref_dir.mkdir(parents=True, exist_ok=True)
    for name, src in UPLOADED_REFS.items():
        if src.is_file():
            dst = ref_dir / f"{name}_ref{src.suffix}"
            if not dst.exists():
                shutil.copy2(src, dst)

    summary = {}
    for name, arch, bed in JOBS:
        if args.only and (name not in args.only and arch not in args.only):
            continue
        rdir = BENCH_ROOT / name / args.round
        rdir.mkdir(parents=True, exist_ok=True)
        out_stl = rdir / f"{name}_{args.round}.stl"
        ref_img = UPLOADED_REFS.get(name)

        print(f"\n==================== {name} ({arch}) [{args.round}] ====================", flush=True)
        cfg = TerrainPipelineConfig(archetype=arch, bed=bed, seed=101)
        res = build_terrain_from_concept(ref_img, out_stl, work_dir=rdir / "parts", cfg=cfg)

        ta = res["terrain_audit"]
        qa = res["qa"]
        print(
            f"BUILD {res['elapsed_s']}s | terrain_pass={res['terrain_pass']} | "
            f"dims={ta['dims_mm']}mm | min_z={ta['min_z_mm']} | "
            f"manifold={qa['is_closed_manifold']} islands={qa['islands']} tris={qa['triangles']} "
            f"cliff={qa['cliff_area_pct']}% | ov52={ta['overhang_pct_gt52']}% | est_pla={ta['est_terrain_pla_g']}g",
            flush=True,
        )
        if ta.get("balcony_fit"):
            print(f"  balcony_fit={ta['balcony_fit']}", flush=True)
        if ta["failures"]:
            print(f"  SHOWCASE FAILURES: {ta['failures']}", flush=True)
        if ta["warnings"]:
            print(f"  SHOWCASE WARNINGS: {ta['warnings']}", flush=True)
        for pn, pa in res["individual_audits"].items():
            if not pa["terrain_pass"] or pa["warnings"]:
                print(
                    f"  PART {pn}: pass={pa['terrain_pass']} dims={pa['dims_mm']} "
                    f"ov52={pa['overhang_pct_gt52']}% fail={pa['failures']} warn={pa['warnings']}",
                    flush=True,
                )

        if not args.skip_render:
            print(f"  Rendering 3x2 studio clay audit sheet ({args.samples} samples)...", flush=True)
            ren = render_audit_bundle(
                out_stl,
                out_dir=rdir,
                domain="terrain",
                stem=f"{name}_{args.round}",
                title=f"{name} — {args.round.upper()} (AutoLab Grimdark Terrain)",
                samples=args.samples,
            )
            res["render"] = ren
            print(f"  Audit Sheet: {ren['audit_sheet']}", flush=True)

        (rdir / f"{name}_{args.round}_report.json").write_text(
            json.dumps(res, indent=2), encoding="utf-8"
        )
        summary[name] = {
            "round": args.round,
            "terrain_pass": res["terrain_pass"],
            "dims_mm": ta["dims_mm"],
            "overhang_pct_gt52": ta["overhang_pct_gt52"],
            "cliff_area_pct": qa["cliff_area_pct"],
            "est_pla_g": ta["est_terrain_pla_g"],
            "balcony_fit": ta.get("balcony_fit"),
            "failures": ta["failures"],
            "warnings": ta["warnings"],
            "part_failures": {pn: pa["failures"] for pn, pa in res["individual_audits"].items() if pa["failures"]},
            "audit_sheet": res.get("render", {}).get("audit_sheet"),
        }

    sum_path = BENCH_ROOT / f"summary_{args.round}.json"
    sum_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"\nALL DONE -> {sum_path}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
