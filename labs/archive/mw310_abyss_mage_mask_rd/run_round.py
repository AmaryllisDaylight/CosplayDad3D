#!/usr/bin/env python3
"""
AutoLab Round Runner — Abyss Mage Mask (Genshin Impact)
=======================================================
Executes one complete AutoLab iteration:
  1. Builds anatomical 3D mask shell + upright print-bed STL via `AbyssMageMaskBuilder`
  2. Runs quantitative Adult Head Mannequin fit & collision audit
  3. Runs full `AutoLabSession.evaluate_round` (Watertight QA + DfAM + 2x2 Organic 360-deg Clay Render +
     Front 0-deg Silhouette/Void Diff + Interior Relief Diff)
  4. Runs 90-deg Side-Profile Silhouette CV Diff against `concept_side_90deg.png`
  5. Logs baseline or returns complete metrics JSON for fail-closed blind A/B judging
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

from cosplaydad.cad.stl_io import export_binary_stl_from_manifold
from cosplaydad.labs.autolab import AutoLabSession, compare_stl_to_concept

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_abyss_mage_mask import (
    BP_JSON,
    BP_JSON_PLAGUE,
    SESSION_DIR,
    AbyssMageMaskBuilder,
    MaskParams,
    audit_mannequin_fit,
    orient_for_print,
)


def make_session() -> AutoLabSession:
    front_img = SESSION_DIR / "00_Blueprint" / "concept_front_0deg.png"
    return AutoLabSession(
        session_dir=SESSION_DIR,
        asset_id="Abyss_Mage_Mask_Genshin_Impact",
        concept_img=front_img,
        domain="organic",
        target_height_mm=196.0,
    )


def run_single_round(
    round_id: str,
    params: MaskParams,
    is_baseline: bool = False,
    technique: str = "pure_parametric_v1",
    hypothesis: str = "Initial R1 2-view pure parametric Abyss Mage Mask shell with hyperbolic central ridge & beveled oval eyes",
    render_samples: int = 36,
) -> dict:
    t0 = time.time()
    sess = make_session()
    sess.extract_blueprint()
    rdir = sess.round_dir(round_id)

    print(f"\n==========================================================================", flush=True)
    print(f"  AUTOLAB ABYSS MAGE MASK — {round_id} ({technique})", flush=True)
    print(f"==========================================================================", flush=True)

    (rdir / "params.json").write_text(json.dumps(params.to_dict(), indent=2), encoding="utf-8")

    bp_use = BP_JSON_PLAGUE if params.use_plague_blueprint else BP_JSON
    builder = AbyssMageMaskBuilder(params=params, bp_path=bp_use)
    m_anat, aud_anat = builder.build_mask_anatomical()
    man_fit = audit_mannequin_fit(m_anat)

    # Export canonical anatomical STL (centered X/Y, min Z = 0, -Y front, +Z up) for studio renders & CV diffs
    bb_a = m_anat.bounding_box()
    m_render = m_anat.translate([0.0, -0.5 * (bb_a[1] + bb_a[4]), -bb_a[2]])
    stl_anat = rdir / f"AbyssMage_{round_id}_anat.stl"
    export_binary_stl_from_manifold(m_render, stl_anat)

    # Export upright reclined bed STL for real printability / DfAM audit
    m_bed = orient_for_print(m_anat, recline_deg=params.bed_recline_deg, shave_mm=params.bed_shave_mm)
    bb_b = m_bed.bounding_box()
    bed_ext = [round(bb_b[3] - bb_b[0], 2), round(bb_b[4] - bb_b[1], 2), round(bb_b[5] - bb_b[2], 2)]
    stl_bed = rdir / f"AbyssMage_{round_id}_bed.stl"
    export_binary_stl_from_manifold(m_bed, stl_bed)
    print(f"  [BED 256] extents={bed_ext} mm (fits 256^3 = {all(e <= 254.0 for e in bed_ext)})", flush=True)

    # Also save raw mannequin-coordinate anatomical STL for 6-panel mannequin render later
    stl_man = rdir / f"AbyssMage_{round_id}_mannequin_coords.stl"
    export_binary_stl_from_manifold(m_anat, stl_man)

    res = sess.evaluate_round(
        round_id=round_id,
        stl_path=stl_anat,
        bed_stl_path=stl_bed,
        render_samples=render_samples,
    )

    # 90-degree Side-Profile CV diff against matching side concept
    side_fname = "concept_side_90deg_plague.png" if params.use_plague_blueprint else "concept_side_90deg.png"
    side_ref = SESSION_DIR / "00_Blueprint" / side_fname
    diff_side_img = rdir / f"{round_id}_diff_side.jpg"
    side_metrics = compare_stl_to_concept(
        stl_anat,
        side_ref,
        out_diff_img=diff_side_img,
        view_axis="X",
        allow_mirror_x=True,
        title=f"Abyss Mage Mask {round_id} — Side 90° Profile Diff",
    )

    res["side_profile"] = side_metrics
    res["side_iou"] = side_metrics.get("outer_envelope_iou")
    res["diff_side"] = str(diff_side_img)
    res["mannequin_fit"] = man_fit
    res["mannequin_stl"] = str(stl_man)
    res["bed_extents_mm"] = bed_ext
    res["bed_fits_256"] = all(e <= 254.0 for e in bed_ext)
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
        f"MannequinClash={man_fit['mannequin_collision_vol_mm3']} mm3 | EarClear={man_fit['ear_front_clearance_y_mm']}mm | "
        f"Bottleneck={res['bottleneck'].get('stage')} ({res['elapsed_s']}s)",
        flush=True,
    )
    return res


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", required=True)
    ap.add_argument("--baseline", action="store_true")
    ap.add_argument("--params-json", type=str, default=None)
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
