#!/usr/bin/env python3
"""
Step 2: Objective Computer Vision Baseline Audit of Old Lab (`R01 -> R07`)
==========================================================================
Measures `B1_Cathedral` and `B4_AbyssalBone` across all 7 Old Lab rounds using
`cosplaydad.labs.autolab.vision_diff` — zero LLM guessing, pure pixel/geometry truth!
Also extracts structured `blueprint.json` + mask verification previews for both targets.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from cosplaydad.config import find_drive_root
from cosplaydad.labs.autolab import compare_stl_to_concept, extract_concept_blueprint


def main() -> int:
    drive = find_drive_root()
    old_lab = drive / "06_Parametric_Suites" / "07_Cosplay_Dagger_Forge_Lab"
    autolab_dir = drive / "06_Parametric_Suites" / "08_AutoLab_V1_Engine_Proof"
    base_dir = autolab_dir / "01_OldLab_Baseline_CV"
    bp_dir = autolab_dir / "00_Blueprints"
    base_dir.mkdir(parents=True, exist_ok=True)
    bp_dir.mkdir(parents=True, exist_ok=True)

    targets = {
        "B1_Cathedral": {
            "concept": old_lab / "Concepts_10" / "C01_Cathedral_Reliquary.jpg",
            "flip_v": True,
            "target_h_mm": 405.0,
        },
        "B4_AbyssalBone": {
            "concept": old_lab / "Concepts_10" / "C07_Abyssal_Bone_Coral.jpg",
            "flip_v": False,
            "target_h_mm": 405.0,
        },
    }

    summary = {}
    for asset_id, cfg in targets.items():
        print(f"\n=== Extracting Concept Blueprint: {asset_id} ===")
        bp = extract_concept_blueprint(
            cfg["concept"],
            target_height_mm=cfg["target_h_mm"],
            flip_v=cfg["flip_v"],
            out_json=bp_dir / f"{asset_id}_blueprint.json",
            out_preview_img=bp_dir / f"{asset_id}_blueprint_mask.jpg",
        )
        print(
            f"  Target dims: {bp['target_width_mm']} x {bp['target_height_mm']} mm "
            f"(aspect={bp['aspect_ratio']:.3f}) | peak_w={bp['peak_width_mm']}mm @ z={bp['peak_width_z_mm']}mm "
            f"({bp['peak_width_z_frac']*100:.0f}%) | void_ratio={bp['void_ratio']*100:.1f}% | "
            f"void_boxes={len(bp['void_boxes'])}"
        )
        for vb in bp["void_boxes"][:5]:
            print(f"    void: z=[{vb['z_min_mm']}..{vb['z_max_mm']}] x=[{vb['x_min_mm']}..{vb['x_max_mm']}] ({vb['width_mm']}x{vb['height_mm']}mm, {vb['area_mm2']}mm2)")

        rows = []
        print(f"--- Old Lab R01..R07 Objective CV Trajectory ({asset_id}) ---")
        for r_idx in range(1, 8):
            rc = f"R0{r_idx}"
            stl_p = old_lab / "STLs" / rc / f"{rc}_{asset_id}.stl"
            audit_p = old_lab / "Dev_Rounds_R01_R07" / rc / f"{rc}_{asset_id}_Audit3P.png"
            diff_p = base_dir / f"{asset_id}_{rc}_diff.jpg"
            m = compare_stl_to_concept(
                stl_p,
                cfg["concept"],
                flip_v=cfg["flip_v"],
                clay_render_path=audit_p if audit_p.is_file() else None,
                out_diff_img=diff_p if r_idx in (1, 4, 7) else None,
                title=f"OLD LAB {rc} — {asset_id}",
                allow_mirror_x=False,
            )
            m["round"] = rc
            rows.append(m)
            rb = m["regional_width_bias"]
            print(
                f"  {rc}: Sil-IoU={m['silhouette_iou']:5.1f}% | Out-IoU={m['outer_envelope_iou']:5.1f}% | "
                f"Void={m['void_match_score']:5.1f}% (fill={m['void_filled_pct']:.1f}%) | "
                f"Chamf={m['chamfer_dist_pct']:.2f}% | W-MAE={m['width_profile_mae']:.3f} | "
                f"Relief={m['relief_contrast']} | CV={m['composite_cv_score']:.1f} | "
                f"Bias[Q1={rb['Q1_Bottom_0_25']*100:+.1f} Q2={rb['Q2_LowerMid_25_50']*100:+.1f} "
                f"Q3={rb['Q3_UpperMid_50_75']*100:+.1f} Q4={rb['Q4_Top_75_100']*100:+.1f}]"
            )
        summary[asset_id] = {"blueprint_summary": {k: v for k, v in bp.items() if k != "stations"}, "rounds": rows}

    out_sum = base_dir / "old_lab_cv_baseline.json"
    out_sum.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"\n[SAVED] {out_sum}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
