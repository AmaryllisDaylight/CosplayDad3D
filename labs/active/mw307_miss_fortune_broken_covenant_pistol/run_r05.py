#!/usr/bin/env python3
"""Run AutoLab Round R05 (V5 CCW-Fixed Bold Twin-Chevron + Faceted Barrel Panes + Domed Trefoil) and compose D04."""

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
    concept_horiz = session_dir / "00_MW307_Concept_Horiz_Clean.png"

    sess = AutoLabSession(
        session_dir=session_dir,
        asset_id="MW_307_Miss_Fortune_Broken_Covenant_Prestige_Pistol",
        concept_img=concept_vert,
        domain="weapon",
        target_height_mm=370.0,
    )

    rdir = sess.round_dir("R05")
    stl_path = rdir / "MW_307_Pistol_R05.stl"
    cfg = PistolSculptConfig(version=5)

    print("=== Building MW_307 R05 (V5 CCW-Fixed Twin-Chevron Crown + Stepped Faceted Barrel Panes + Plump Domed Trefoil) ===")
    info = build_pistol_round(out_vert_stl=stl_path, cfg=cfg)
    print("Build QA:", json.dumps(info["qa"], indent=2))
    print(f"Elapsed build time: {info['elapsed_s']} s | gun bbox: {info['bbox_gun_mm']}")

    ortho_clay = rdir / "MW_307_R05_00_ortho_clay.png"
    print("=== Rendering 0-deg Ortho Clay ===")
    render_ortho_clay_0deg(stl_path, ortho_clay, width=840, height=1050, samples=36, bg_white=False)

    horiz_sheet = rdir / "MW_307_R05_HorizAudit_2x2.jpg"
    print("=== Rendering Horizontal 4-Panel Studio Clay Audit ===")
    render_horizontal_pistol_audit(
        stl_path,
        horiz_sheet,
        title="MW_307 Miss Fortune Broken Covenant Prestige Pistol — R05 Sculpted Facets & Trefoil",
        samples=36,
    )

    print("=== Evaluating R05 via AutoLabSession ===")
    metrics = sess.evaluate_round(
        round_id="R05",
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

    print("\n=== R05 AUTOLAB SUMMARY ===")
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

    # Compose randomized blind duel D04 (Active Champion R02 vs Challenger R05)!
    m2 = json.loads((sess.round_dir("R02") / "metrics.json").read_text(encoding="utf-8"))
    duel = sess.compose_blind_ab(
        tag="D04_R02_vs_R05",
        cand_a_id="R02",
        cand_a_metrics=m2,
        cand_b_id="R05",
        cand_b_metrics=metrics,
        seed=3075,
        include_diff=True,
        concept_override=concept_horiz,
    )
    print("\n=== BLIND DUEL D04 COMPOSED ===")
    print("  sheet_path:", duel["sheet_path"])
    print("  key_path  :", duel["key_path"])


if __name__ == "__main__":
    main()
