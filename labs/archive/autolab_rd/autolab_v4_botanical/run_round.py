#!/usr/bin/env python3
"""
AutoLab V4 Arcane Botanical Runner (`run_round.py`)
===================================================
Builds `P1_StaffHead`, `P2_ElvenLantern`, `P3_AstralScepter` for a given variant/round tag,
exports watertight STLs (Body, Solid Crystal, `1.64 mm` Printable Diffuser Shell, & Full CV Union),
enforces `<= 350k` triangles & closed-manifold QA, computes exact zero-quota CV Silhouette IoU
+ Red/Blue/Yellow Mass-Diff maps, and launches ONE GPU-locked Blender Cycles/OPTIX batch render!
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Dict, List

for _anc in Path(__file__).resolve().parents:
    if (_anc / "pyproject.toml").exists():
        if str(_anc) not in sys.path:
            sys.path.insert(0, str(_anc))
        break

from cosplaydad.cad.parts.arcane_botanical import batch_union
from cosplaydad.config import find_drive_root
from cosplaydad.labs.autolab import (
    audit_prop_stl,
    compare_stl_to_concept,
    export_manifold_stl,
)

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

from botanical_render import render_botanical_batch
from build_props import BUILDERS


def run_round(
    round_tag: str = "R1",
    assets: List[str] | None = None,
    samples: int = 36,
    render_standalone: bool = False,
    render_clay4: bool = True,
) -> Dict[str, object]:
    suite_dir = find_drive_root() / "06_Parametric_Suites" / "17_AutoLab_V4_Arcane_Botanical"
    round_dir = suite_dir / "rounds" / round_tag
    round_dir.mkdir(parents=True, exist_ok=True)
    concept_dir = suite_dir / "concepts"

    targets = assets or list(BUILDERS.keys())
    report: Dict[str, object] = {}
    render_jobs: List[Dict[str, object]] = []

    for aid in targets:
        spec = BUILDERS[aid]
        t0 = time.time()
        print(f"\n=== [{aid} | {round_tag}] Building CAD... ===")
        body_m, crys_m, diff_m = spec["fn"](variant=round_tag)
        full_m = batch_union([body_m, crys_m])

        # Center XY and ground Z identically across Body / Crystal / Diffuser using Full bounding box!
        bb = full_m.bounding_box()
        cx = 0.5 * (bb[0] + bb[3])
        cy = 0.5 * (bb[1] + bb[4])
        dz = -bb[2]
        body_m = body_m.translate([-cx, -cy, dz])
        crys_m = crys_m.translate([-cx, -cy, dz])
        diff_m = diff_m.translate([-cx, -cy, dz])
        full_m = full_m.translate([-cx, -cy, dz])

        prefix = round_dir / f"{aid}_{round_tag}"
        body_stl = prefix.with_name(f"{prefix.name}_Body.stl")
        crys_stl = prefix.with_name(f"{prefix.name}_Crystal.stl")
        diff_stl = prefix.with_name(f"{prefix.name}_Diffuser_1p64mm.stl")
        full_stl = prefix.with_name(f"{prefix.name}_FullCV.stl")

        export_manifold_stl(body_m, body_stl, keep_largest_island=True, max_tris=340_000, ground_z=False)
        export_manifold_stl(crys_m, crys_stl, keep_largest_island=True, max_tris=40_000, ground_z=False)
        export_manifold_stl(diff_m, diff_stl, keep_largest_island=True, max_tris=60_000, ground_z=False)
        export_manifold_stl(full_m, full_stl, keep_largest_island=True, max_tris=345_000, ground_z=False)

        qa_body = audit_prop_stl(body_stl, height_range_mm=(180.0, 420.0), max_width_mm=280.0, min_depth_mm=16.0)
        qa_crys = audit_prop_stl(crys_stl, height_range_mm=(30.0, 260.0), max_width_mm=120.0, min_depth_mm=12.0)
        qa_diff = audit_prop_stl(diff_stl, height_range_mm=(20.0, 260.0), max_width_mm=120.0, min_depth_mm=10.0)

        concept_img = concept_dir / f"{aid}_Concept.jpg"
        diff_img = prefix.with_name(f"{prefix.name}_CVDiff.png")
        cv = compare_stl_to_concept(
            stl_path=full_stl,
            concept_img_path=concept_img,
            out_diff_img=diff_img,
            clay_render_path=None,
        )

        dt_s = round(time.time() - t0, 1)
        print(
            f"  CAD {dt_s}s | BodyQA={qa_body['qa_pass']} (tris={qa_body['triangles']}, isl={qa_body['islands']}, "
            f"open={qa_body['open_edges']}, dims={qa_body['dims_mm']}) | Diff1.64QA={qa_diff['qa_pass']} "
            f"| Sil-IoU={cv.get('silhouette_iou'):.1f}% | Outer-IoU={cv.get('outer_envelope_iou'):.1f}% "
            f"| Void={cv.get('void_match_score'):.1f}% | Chamfer={cv.get('chamfer_dist_pct'):.2f}%"
        )

        report[aid] = {
            "round": round_tag,
            "build_s": dt_s,
            "body_stl": str(body_stl),
            "crystal_stl": str(crys_stl),
            "diffuser_stl": str(diff_stl),
            "full_stl": str(full_stl),
            "diff_img": str(diff_img),
            "concept_img": str(concept_img),
            "qa_body": qa_body,
            "qa_crystal": qa_crys,
            "qa_diffuser": qa_diff,
            "cv": {k: v for k, v in cv.items() if k != "regional_width_bias" or isinstance(v, dict)},
        }
        render_jobs.append({
            "body_stl": str(body_stl),
            "crystal_stl": str(crys_stl),
            "out_prefix": str(prefix),
            "hero_material": spec["hero_material"],
            "crystal_material": spec["crystal_material"],
            "macro_z_lo": spec["macro_z_lo"],
            "macro_z_hi": spec["macro_z_hi"],
            "macro_az": spec["macro_az"],
            "macro_el": spec["macro_el"],
            "split_angle_deg": spec["split_angle_deg"],
            "render_standalone": render_standalone,
            "render_clay4": render_clay4,
            "concept_img": str(concept_img),
        })

    print(f"\n=== Launching GPU-locked Blender Cycles/OPTIX batch ({len(render_jobs)} props, {samples} samples) ===")
    t_r0 = time.time()
    render_botanical_batch(render_jobs, samples=samples)
    print(f"=== Render batch complete in {time.time() - t_r0:.1f}s ===")

    (round_dir / f"metrics_{round_tag}.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", default="R1")
    ap.add_argument("--assets", nargs="*", default=None)
    ap.add_argument("--samples", type=int, default=36)
    ap.add_argument("--standalone", action="store_true")
    ap.add_argument("--no-clay4", action="store_true")
    args = ap.parse_args()
    run_round(args.round, args.assets, min(44, args.samples), args.standalone, not args.no_clay4)
