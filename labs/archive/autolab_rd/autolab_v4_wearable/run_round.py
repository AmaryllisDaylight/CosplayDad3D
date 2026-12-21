#!/usr/bin/env python3
"""
AutoLab V4 Wearable Armor Round Runner (`run_round.py`)
=======================================================
Builds any subset of `[H1, P1, M1]` at round `R<N>`, runs strict real-mannequin
ergonomics QA (`wearable_armor.audit_wearable_fit`), exports watertight STLs &
half-section cutaways, renders Cycles OPTIX plates under the shared Windows GPU
file lock (`cd3d_blender_gpu.lock`), and writes BOTH:
  - Full Studio + Fit Audit Plate (`*_AuditPlate.jpg`)
  - Unlabeled Un-Anchored Blind Jury Plate (`*_BlindJury.jpg`)
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

for _anc in Path(__file__).resolve().parents:
    if (_anc / "pyproject.toml").exists():
        if str(_anc) not in sys.path:
            sys.path.insert(0, str(_anc))
        break

_LAB = Path(__file__).resolve().parent
if str(_LAB) not in sys.path:
    sys.path.insert(0, str(_LAB))

from cosplaydad.cad.parts import wearable_armor as wa
from cosplaydad.config import find_drive_root, find_mannequins_dir
import dwarven_barbute as mod_h1
import elven_halfmask as mod_m1
import gothic_pauldron as mod_p1
import gpu_render as gr

BUILDERS = {
    "H1": (mod_h1.build_dwarven_barbute, "H1_Dwarven_Barbute_Concept.jpg", 2.8, 3.0),
    "P1": (mod_p1.build_gothic_pauldron, "P1_Gothic_Pauldron_Concept.jpg", 2.8, 3.0),
    "M1": (mod_m1.build_elven_halfmask, "M1_Elven_HalfMask_Concept.jpg", 2.8, 2.5),
}


def get_drive_base() -> Path:
    base = find_drive_root() / "06_Parametric_Suites" / "14_AutoLab_V4_Wearable_Armor"
    for sub in ("00_Concepts", "01_Rounds", "02_Champions", "03_Reports"):
        (base / sub).mkdir(parents=True, exist_ok=True)
    return base


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", type=int, default=1)
    ap.add_argument("--pieces", nargs="+", default=["H1", "P1", "M1"])
    ap.add_argument("--samples", type=int, default=36)
    ap.add_argument("--no-render", action="store_true")
    args = ap.parse_args()

    base = get_drive_base()
    md = find_mannequins_dir()
    rdir = base / "01_Rounds" / f"R{args.round}"
    rdir.mkdir(parents=True, exist_ok=True)

    render_jobs: List[Dict[str, Any]] = []
    summaries: List[Dict[str, Any]] = []

    for pid in args.pieces:
        builder, concept_name, min_wall, min_clr = BUILDERS[pid]
        t0 = time.time()
        print(f"\n=== Building {pid} R{args.round} ===", flush=True)
        manifold, meta = builder(round_level=args.round)
        dt_build = time.time() - t0

        stl_path = rdir / f"{meta['name']}_R{args.round}.stl"
        cut_path = rdir / f"{meta['name']}_R{args.round}_cutaway.stl"
        wa.export_binary_stl_from_manifold(manifold, stl_path, keep_largest_island=True, max_tris=330_000)
        wa.export_mannequin_cutaway_stl(
            stl_path, cut_path, axis=meta["cutaway_axis"], cut_pos=meta["cutaway_pos"], keep_side=meta["cutaway_keep"],
            manifold_override=manifold,
        )

        # Mannequin ROI filter for closest-vertex distance check
        roi_fn = (lambda pts: (pts[:, 0] > 65.0) & (pts[:, 2] > 1220.0) & (pts[:, 2] < 1540.0)) if meta["mannequin"] == "upper_body" else None
        qa = wa.audit_wearable_fit(
            stl_path,
            mannequin_kind=meta["mannequin"],
            origin=meta["origin"],
            min_wall_req_mm=min_wall,
            min_clearance_req_mm=min_clr,
            max_tris=350_000,
            mannequin_roi_fn=roi_fn,
        )
        qa["build_s"] = round(dt_build, 2)
        qa["genus"] = meta["genus"]
        qa["round"] = args.round
        qa["piece"] = pid

        qa_path = rdir / f"{meta['name']}_R{args.round}_qa.json"
        qa_path.write_text(json.dumps(qa, indent=2), encoding="utf-8")
        print(
            f"[{pid} R{args.round}] build={dt_build:.1f}s tris={qa['triangles']:,} "
            f"open/nm/isl={qa['open_edges']}/{qa['nonmanifold_edges']}/{qa['islands']} "
            f"clash={qa['intersection_mm3']:.4f}mm3 clr_min={qa['min_covered_clearance_mm']:.2f}mm "
            f"wall_p01/med={qa['wall_thickness']['p01_mm']:.2f}/{qa['wall_thickness']['median_mm']:.2f}mm "
            f"genus={meta['genus']} PASS={qa['ergonomics_pass']} issues={qa['issues']}",
            flush=True,
        )
        summaries.append(qa)

        mann_stl = md / wa.MANNEQUIN_FILES[meta["mannequin"]]
        cut_mann_stl = None
        if meta.get("cutaway_slice_mannequin"):
            cut_mann_path = rdir / f"{meta['name']}_R{args.round}_mannequin_cutaway.stl"
            wa.export_mannequin_cutaway_stl(
                mann_stl, cut_mann_path, axis=meta["cutaway_axis"], cut_pos=meta["cutaway_pos"], keep_side=meta["cutaway_keep"]
            )
            cut_mann_stl = str(cut_mann_path)
        pref = rdir / f"{meta['name']}_R{args.round}"
        render_jobs.append({
            "pid": pid,
            "name": meta["name"],
            "concept": str(base / "00_Concepts" / concept_name),
            "qa": qa,
            "armor_stl": str(stl_path),
            "cutaway_stl": str(cut_path),
            "mannequin_stl": str(mann_stl),
            "cutaway_mannequin_stl": cut_mann_stl,
            "material": meta["material"],
            "out_prefix": str(pref),
            "center": meta["center"],
            "extent": meta["extent"],
            "front_az": meta.get("front_az", 0.0),
            "hero_34_az": meta.get("hero_34_az", -34.0),
            "cutaway_cam_az": meta.get("cutaway_cam_az", -90.0),
            "cutaway_cam_el": meta.get("cutaway_cam_el", 5.0),
            "fit_inner_az": meta.get("fit_inner_az", 180.0),
            "fit_inner_el": meta.get("fit_inner_el", -24.0),
            "view_size": [600, 600],
        })

    if not args.no_render and render_jobs:
        gr.render_wearable_jobs(render_jobs, samples=args.samples)
        for job in render_jobs:
            pref = Path(job["out_prefix"])
            gr.compose_wearable_audit_plate(
                pref,
                rdir / f"{job['name']}_R{args.round}_AuditPlate.jpg",
                title=f"{job['name']}  —  ROUND {args.round} MUSEUM + FIT AUDIT",
                target_concept_img=Path(job["concept"]),
                qa_json=job["qa"],
            )
            gr.compose_blind_wearable_jury_plate(
                pref,
                rdir / f"{job['name']}_R{args.round}_BlindJury.jpg",
                target_concept_img=Path(job["concept"]),
            )
            print(f"[PLATES] Saved Audit + BlindJury for {job['pid']} R{args.round}", flush=True)


if __name__ == "__main__":
    main()
