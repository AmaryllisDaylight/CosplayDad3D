#!/usr/bin/env python3
"""
MW_304A AutoLab Round Runner (`labs/active/mw304a_jester_mask/run_round.py`)
============================================================================
Builds a named AutoLab round from a JSON parameter spec (or default `R1`), exports
both canonical anatomical STL & 256mm diagonal print-bed STL, runs full `AutoLabSession`
evaluation (Watertight QA + DfAM + 2x2 Organic 360° Clay Render + Front Silhouette/Void Diff +
Interior Relief Diff + Side-Profile Diff + Mannequin Fit Audit), and logs to `experiment_ledger.jsonl`.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

from cosplaydad.cad.stl_io import export_binary_stl_from_manifold
from cosplaydad.config import find_drive_root
from cosplaydad.labs.autolab import (
    AutoLabSession,
    compare_stl_to_concept,
)

# Local lab import
sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_mw304a import (
    BP_JSON,
    JesterMask304A,
    MaskParams,
    SESSION_DIR,
    audit_mannequin_fit,
    orient_for_256_diagonal,
    orient_for_upright_print,
)


def make_session() -> AutoLabSession:
    concept_open = SESSION_DIR / "00_Blueprint" / "concept_front_open_eyes.png"
    return AutoLabSession(
        session_dir=SESSION_DIR,
        asset_id="MW_304A",
        concept_img=concept_open,
        domain="organic",
        target_height_mm=304.0,
    )


def run_single_round(
    round_id: str,
    params: MaskParams,
    is_baseline: bool = False,
    technique: str = "pure_parametric_v1",
    hypothesis: str = "Initial R1 3-view pure parametric Jester mask with sculpted nose, conical horns, deep grin & open eyes",
    render_samples: int = 36,
) -> dict:
    t0 = time.time()
    sess = make_session()
    sess.extract_blueprint()
    rdir = sess.round_dir(round_id)

    print(f"\n==========================================================================", flush=True)
    print(f"  AUTOLAB MW_304A — {round_id} ({technique})", flush=True)
    print(f"==========================================================================", flush=True)

    (rdir / "params.json").write_text(json.dumps(params.to_dict(), indent=2), encoding="utf-8")

    builder = JesterMask304A(params=params, bp_path=BP_JSON)
    m_anat, aud_anat = builder.build_mask_anatomical()

    # Check Adult Head Mannequin fit!
    man_fit = audit_mannequin_fit(m_anat)

    # Export canonical anatomical STL (centered in X/Y, min Z = 0 for clean rendering & vision_diff)
    # Note: Keep exact anatomical orientation (+Z up, -Y front!) for AutoLab renders & diffs!
    bb_a = m_anat.bounding_box()
    m_render = m_anat.translate([0.0, -0.5 * (bb_a[1] + bb_a[4]), -bb_a[2]])
    stl_anat = rdir / f"MW_304A_{round_id}_anat.stl"
    export_binary_stl_from_manifold(m_render, stl_anat)

    # Also export 256mm 45-deg diagonal bed STL & check Bambu 256x256x256 fit!
    m_bed = orient_for_256_diagonal(m_anat, recline_deg=44.0, shave_chin_mm=params.bed_shave_chin_mm)
    bb_b = m_bed.bounding_box()
    bed_ext = [round(bb_b[3] - bb_b[0], 2), round(bb_b[4] - bb_b[1], 2), round(bb_b[5] - bb_b[2], 2)]
    print(f"  [BED 256 DIAG] extents={bed_ext} mm (fits 256^3 = {all(e <= 254.0 for e in bed_ext)})", flush=True)
    stl_bed = rdir / f"MW_304A_{round_id}_bed256.stl"
    export_binary_stl_from_manifold(m_bed, stl_bed)

    # Run full AutoLabSession evaluation (QA + DfAM + 2x2 Organic Clay Render + Front Diff + Interior Relief Diff)
    res = sess.evaluate_round(
        round_id=round_id,
        stl_path=stl_anat,
        bed_stl_path=stl_bed,
        render_samples=render_samples,
    )

    # Also run Side-Profile CV Diff against ref_side.jpg (view_axis="X" matches left profile!)
    side_ref = SESSION_DIR / "ref_side.jpg"
    diff_side_img = rdir / f"{round_id}_diff_side.jpg"
    side_metrics = compare_stl_to_concept(
        stl_anat,
        side_ref,
        out_diff_img=diff_side_img,
        view_axis="X",
        allow_mirror_x=True,
        title=f"MW_304A {round_id} — Side Profile Diff",
    )

    res["side_profile"] = side_metrics
    res["side_iou"] = side_metrics.get("outer_envelope_iou")
    res["diff_side"] = str(diff_side_img)
    res["mannequin_fit"] = man_fit
    res["bed_256_extents_mm"] = bed_ext
    res["bed_256_fits"] = all(e <= 254.0 for e in bed_ext)
    res["params"] = params.to_dict()
    res["elapsed_s"] = round(time.time() - t0, 2)
    (rdir / "metrics.json").write_text(json.dumps(res, indent=2), encoding="utf-8")

    if is_baseline:
        sess.record_baseline(
            round_id=round_id,
            metrics=res,
            technique=technique,
            hypothesis=hypothesis,
        )

    print(
        f"\n  [SUMMARY {round_id}] Front Sil-IoU={res['silhouette_iou']:.2f}% | Outer-IoU={res['outer_envelope_iou']:.2f}% | "
        f"Eye Void={res['void_match_score']:.2f}% | Side-IoU={res['side_iou']:.2f}% | "
        f"Interior={res['composite_interior_score']} | Relief={res['relief_contrast']:.2f} | "
        f"MannequinClash={man_fit['mannequin_collision_vol_mm3']} mm3 | Bed256={bed_ext} | "
        f"Bottleneck={res['bottleneck'].get('stage')} ({res['elapsed_s']}s)",
        flush=True,
    )
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", required=True, help="Round ID, e.g. R1, R2")
    ap.add_argument("--baseline", action="store_true")
    ap.add_argument("--params-json", type=str, default=None, help="JSON string or file overriding MaskParams")
    ap.add_argument("--technique", type=str, default="pure_parametric_v1")
    ap.add_argument("--hypothesis", type=str, default="Parametric CAD build")
    ap.add_argument("--samples", type=int, default=36)
    args = ap.parse_args()

    overrides = {}
    if args.params_json:
        p = Path(args.params_json)
        overrides = json.loads(p.read_text(encoding="utf-8")) if p.is_file() else json.loads(args.params_json)

    params = MaskParams(**overrides)
    run_single_round(
        round_id=args.round,
        params=params,
        is_baseline=args.baseline,
        technique=args.technique,
        hypothesis=args.hypothesis,
        render_samples=args.samples,
    )


if __name__ == "__main__":
    main()
