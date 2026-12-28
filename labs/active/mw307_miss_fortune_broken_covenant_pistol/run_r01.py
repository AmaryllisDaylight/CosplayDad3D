#!/usr/bin/env python3
"""Run AutoLab Round R01 (Baseline) for MW_307 Miss Fortune Broken Covenant Prestige Pistol."""

from __future__ import annotations

import json
from pathlib import Path

from cosplaydad.cad.parts.hybrid_relief_fusion import render_ortho_clay_0deg
from cosplaydad.config import find_drive_root
from cosplaydad.labs.autolab import AutoLabSession

from pistol_engine import PistolSculptConfig, build_pistol_round, render_horizontal_pistol_audit


def main() -> None:
    drive = Path(find_drive_root())
    session_dir = drive / "05_Concept_Vault_And_Lookbooks" / "MW_307_Miss_Fortune_Pistol_AutoLab"
    concept_vert = session_dir / "00_MW307_Concept_Vertical.png"

    sess = AutoLabSession(
        session_dir=session_dir,
        asset_id="MW_307_Miss_Fortune_Broken_Covenant_Prestige_Pistol",
        concept_img=concept_vert,
        domain="weapon",
        target_height_mm=370.0,
    )

    rdir = sess.round_dir("R01")
    stl_path = rdir / "MW_307_Pistol_R01.stl"
    cfg = PistolSculptConfig()

    print("=== Building MW_307 R01 (Baseline Pure Parametric Gothic Pistol) ===")
    info = build_pistol_round(out_vert_stl=stl_path, cfg=cfg)
    print("Build QA:", json.dumps(info["qa"], indent=2))
    print(f"Elapsed build time: {info['elapsed_s']} s | gun bbox: {info['bbox_gun_mm']}")

    ortho_clay = rdir / "MW_307_R01_00_ortho_clay.png"
    print("=== Rendering 0-deg Ortho Clay ===")
    render_ortho_clay_0deg(stl_path, ortho_clay, width=840, height=1050, samples=36, bg_white=False)

    horiz_sheet = rdir / "MW_307_R01_HorizAudit_2x2.jpg"
    print("=== Rendering Horizontal 4-Panel Studio Clay Audit ===")
    render_horizontal_pistol_audit(
        stl_path,
        horiz_sheet,
        title="MW_307 Miss Fortune Broken Covenant Prestige Pistol — R01 Baseline",
        samples=36,
    )

    print("=== Evaluating R01 via AutoLabSession ===")
    metrics = sess.evaluate_round(
        round_id="R01",
        stl_path=stl_path,
        render_samples=36,
        existing_ortho_clay=ortho_clay,
        existing_audit_sheet=horiz_sheet,
    )
    metrics["strip_header_px"] = 44
    metrics["panel_description"] = (
        "2x2 horizontal pistol matte-clay audit: [TL] Side Elevation 0° Clay | "
        "[TR] 3/4 Muzzle & Barrel Hero Clay | [BL] Trefoil Drum, Cowl & Grip Macro | "
        "[BR] Top 3/4 Dorsal Cowl & Thickness"
    )
    (rdir / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    sess.record_baseline(
        round_id="R01",
        metrics=metrics,
        technique="pure_parametric_manifold_barrel_cowl_trefoil_grip",
        hypothesis=(
            "Establish watertight 370 mm pure parametric CAD baseline with revolved flared blunderbuss barrel, "
            "deep hollow bore, surface-conformal stained-glass ribs, multi-layered dorsal cowl & lower cradle, "
            "sculpted 3-lobed gothic trefoil breech drum, angular trigger guard, and curved ribbed flintlock grip."
        ),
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
