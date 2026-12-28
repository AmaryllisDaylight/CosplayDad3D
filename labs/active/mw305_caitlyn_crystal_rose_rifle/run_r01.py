#!/usr/bin/env python3
"""Run AutoLab Round R01 (Baseline) for MW_305 Prestige Select Crystal Rose Caitlyn Rifle."""

from __future__ import annotations

import json
from pathlib import Path

from cosplaydad.cad.parts.hybrid_relief_fusion import render_ortho_clay_0deg
from cosplaydad.config import find_drive_root
from cosplaydad.labs.autolab import AutoLabSession

from rifle_engine import RifleSculptConfig, build_rifle_round, render_horizontal_rifle_audit


def main() -> None:
    drive = Path(find_drive_root())
    session_dir = drive / "05_Concept_Vault_And_Lookbooks" / "MW_305_Caitlyn_Rifle_AutoLab"
    concept_vert = session_dir / "00_MW305_Concept_Vertical_MainBody.png"

    sess = AutoLabSession(
        session_dir=session_dir,
        asset_id="MW_305_Caitlyn_Crystal_Rose_Rifle",
        concept_img=concept_vert,
        domain="weapon",
        target_height_mm=1320.0,
    )

    rdir = sess.round_dir("R01")
    stl_path = rdir / "MW_305_Rifle_R01.stl"
    cfg = RifleSculptConfig()

    print("=== Building MW_305 R01 (Baseline Zoned Parametric + V8 Relief Rifle) ===")
    build_info = build_rifle_round(
        concept_vert_path=concept_vert,
        out_stl=stl_path,
        cfg=cfg,
        relief_cache_dir=rdir / "relief_debug",
    )
    print("Build QA:", json.dumps(build_info["qa"], indent=2))
    print(f"Elapsed build time: {build_info['elapsed_s']} s")

    # Render exact 0-deg vertical ortho clay (for objective AutoLab interior CV diff!)
    ortho_clay = rdir / "MW_305_R01_00_ortho_clay.png"
    print("=== Rendering 0-deg Ortho Clay ===")
    render_ortho_clay_0deg(stl_path, ortho_clay, width=840, height=1050, samples=36, bg_white=False)

    # Render wide horizontal 4-panel studio matte-clay audit board (primary audit sheet for blind duels!)
    horiz_sheet = rdir / "MW_305_R01_HorizAudit_2x2.jpg"
    print("=== Rendering Horizontal 4-Panel Studio Clay Audit ===")
    render_horizontal_rifle_audit(
        stl_path,
        horiz_sheet,
        title="MW_305 Prestige Crystal Rose Caitlyn Rifle — R01 Baseline",
        samples=36,
    )

    # Run full AutoLabSession evaluation (watertight QA, silhouette CV diff, interior relief CV diff, bottleneck!)
    print("=== Evaluating R01 via AutoLabSession ===")
    metrics = sess.evaluate_round(
        round_id="R01",
        stl_path=stl_path,
        render_samples=36,
        existing_ortho_clay=ortho_clay,
        existing_audit_sheet=horiz_sheet,
    )
    # Record custom strip_header_px & panel description for horizontal 2x2 sheet
    metrics["strip_header_px"] = 44
    metrics["panel_description"] = (
        "2x2 horizontal rifle matte-clay audit: [TL] Side Elevation 0° Clay | [TR] 3/4 Raking Hero Clay | "
        "[BL] Receiver, Star & Feather Wing Macro | [BR] Top/Edge-On Barrel & Thickness Profile"
    )
    (rdir / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    # Register R01 as AutoLab starting baseline champion
    sess.record_baseline(
        round_id="R01",
        metrics=metrics,
        technique="zoned_3d_chassis_plus_v8_relief_and_analytical_star_barrel",
        hypothesis="Establish watertight 1320 mm full-scale hybrid rifle baseline with true cylindrical barrel, faceted 4-point star crystal, open receiver void, and V8 bilateral scrollwork/wing relief.",
    )

    print("\n=== R01 AUTOLAB SUMMARY ===")
    for k in (
        "silhouette_iou",
        "outer_envelope_iou",
        "void_match_score",
        "width_profile_mae",
        "chamfer_dist_pct",
        "relief_contrast",
        "composite_interior_score",
    ):
        print(f"  {k:26s}: {metrics.get(k)}")
    print("  bottleneck:", json.dumps(metrics.get("bottleneck"), indent=2))
    print("  horiz_sheet:", horiz_sheet)
    print("  diff_sil:", metrics.get("diff_sil"))
    print("  diff_interior:", metrics.get("diff_interior"))


if __name__ == "__main__":
    main()
