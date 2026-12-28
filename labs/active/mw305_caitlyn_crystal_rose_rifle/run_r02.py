#!/usr/bin/env python3
"""
Run AutoLab Round R02 for MW_305 Prestige Select Crystal Rose Caitlyn Rifle
===========================================================================
Targeted R02 surgical upgrades directly from R01 CV Diff & Visual Audit:
  1. Blueprint-matched fuller 8-point faceted cyan star core (waist 11.5 -> 22.8 mm,
     secondary diagonal rays 25.5 -> 36.2 mm, exact EDT center) closing the red star gap
     and boosting Silhouette IoU & Void Match!
  2. Lush Macro+Mid+Fine Sculpted Relief Fusion (standalone_blend_weight=0.58,
     proud_gain=1.32, trench_damp=0.68, shock_iters=1) transforming thin etched lines
     into broad, smooth, pillowy 3D feather plumes, baroque scrolls & sapphire stock facets!
  3. Higher sculptural mesh density (hero_remesh_edge_mm=0.88 mm, max_tris=540k) +
     cleaner SIGGRAPH bilateral normal fairing (sigma_s=1.80, sigma_n=0.25).
  4. Camera-identical unclipped macro refresh on R01 + randomized header-stripped Blind A/B
     duel sheet ready for isolated dual-tier Flash + Pro blind judging!
"""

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
    concept_horiz = session_dir / "00_MW305_Concept_Horiz_MainBody.png"

    sess = AutoLabSession(
        session_dir=session_dir,
        asset_id="MW_305_Caitlyn_Crystal_Rose_Rifle",
        concept_img=concept_vert,
        domain="weapon",
        target_height_mm=1320.0,
    )

    # Refresh R01's horizontal audit sheet with the identical unclipped macro camera so Blind A/B is 100% fair!
    r1_dir = sess.round_dir("R01")
    r1_stl = r1_dir / "MW_305_Rifle_R01.stl"
    r1_sheet = r1_dir / "MW_305_R01_HorizAudit_2x2.jpg"
    print("=== Refreshing R01 Horizontal Audit (Identical Camera Framing for Fair Blind A/B) ===")
    render_horizontal_rifle_audit(
        r1_stl,
        r1_sheet,
        title="MW_305 Prestige Crystal Rose Caitlyn Rifle — R01 Baseline",
        samples=36,
    )

    # Build R02 with targeted sculptural upgrades
    r2_dir = sess.round_dir("R02")
    r2_stl = r2_dir / "MW_305_Rifle_R02.stl"
    cfg_r2 = RifleSculptConfig(
        buttplate_half_y_mm=23.0,
        stock_half_y_mm=21.5,
        wing_root_half_y_mm=19.5,
        wing_tip_half_y_mm=5.0,
        wing_step_boost_mm=1.6,
        # Exact blueprint-matched fuller 8-point faceted star crystal
        star_center_z_mm=404.8,
        star_center_x_mm=-16.9,
        star_peak_half_y_mm=25.0,
        star_spire_radius_mm=3.1,
        star_major_top_mm=69.0,
        star_major_bot_mm=62.0,
        star_major_rear_mm=49.0,
        star_major_front_mm=49.5,
        star_minor_diag_mm=36.2,
        star_waist_mm=22.8,
        # Lush broad sculpted macro+mid+fine relief (eliminates dark thin gouge lines!)
        relief_depth_mm=7.6,
        standalone_blend_weight=0.58,
        standalone_depth_mm=10.5,
        relief_gain=1.12,
        proud_gain=1.32,
        trench_damp=0.68,
        stock_relief_gain=1.38,
        wing_relief_gain=1.35,
        forend_relief_gain=1.25,
        muzzle_relief_gain=1.22,
        target_edge_mm=1.60,
        hero_remesh_edge_mm=0.88,
        max_tris=540_000,
        bilateral_normal_iters=3,
        bilateral_vertex_iters=5,
        bilateral_sigma_s_mm=1.80,
        bilateral_sigma_n=0.25,
        shock_iters=1,
        cavity_contrast_gamma=1.18,
    )

    print("=== Building MW_305 R02 (Full Star + Lush Macro/Mid Sculpted Relief) ===")
    build_info = build_rifle_round(
        concept_vert_path=concept_vert,
        out_stl=r2_stl,
        cfg=cfg_r2,
        relief_cache_dir=r2_dir / "relief_debug",
    )
    print("R02 Build QA:", json.dumps(build_info["qa"], indent=2))
    print(f"Elapsed build time: {build_info['elapsed_s']} s")

    ortho_clay = r2_dir / "MW_305_R02_00_ortho_clay.png"
    print("=== Rendering R02 0-deg Ortho Clay ===")
    render_ortho_clay_0deg(r2_stl, ortho_clay, width=840, height=1050, samples=36, bg_white=False)

    r2_sheet = r2_dir / "MW_305_R02_HorizAudit_2x2.jpg"
    print("=== Rendering R02 Horizontal 4-Panel Studio Clay Audit ===")
    render_horizontal_rifle_audit(
        r2_stl,
        r2_sheet,
        title="MW_305 Prestige Crystal Rose Caitlyn Rifle — R02 Lush Sculpt",
        samples=36,
    )

    print("=== Evaluating R02 via AutoLabSession ===")
    m2 = sess.evaluate_round(
        round_id="R02",
        stl_path=r2_stl,
        render_samples=36,
        existing_ortho_clay=ortho_clay,
        existing_audit_sheet=r2_sheet,
    )
    m2["strip_header_px"] = 44
    m2["panel_description"] = (
        "2x2 horizontal rifle matte-clay audit: [TL] Side Elevation 0° Clay | [TR] 3/4 Raking Hero Clay | "
        "[BL] Receiver, Star & Feather Wing Macro | [BR] Top/Edge-On Barrel & Thickness Profile"
    )
    (r2_dir / "metrics.json").write_text(json.dumps(m2, indent=2), encoding="utf-8")

    m1 = json.loads((r1_dir / "metrics.json").read_text(encoding="utf-8"))

    print("\n=== R01 -> R02 OBJECTIVE CV COMPARISON ===")
    for k in (
        "silhouette_iou",
        "outer_envelope_iou",
        "void_match_score",
        "width_profile_mae",
        "chamfer_dist_pct",
        "relief_contrast",
        "composite_interior_score",
    ):
        print(f"  {k:26s}: R01={m1.get(k)}  ->  R02={m2.get(k)}")

    # Compose randomized header-stripped Blind A/B sheet using HORIZONTAL target concept so judges see 1:1 wide alignment!
    blind = sess.compose_blind_ab(
        tag="D01_R01_vs_R02",
        cand_a_id="R01",
        cand_a_metrics=m1,
        cand_b_id="R02",
        cand_b_metrics=m2,
        seed=3051,
        include_diff=True,
        concept_override=concept_horiz,
    )
    print("\n=== BLIND A/B SHEET READY ===")
    print("  sheet_path:", blind["sheet_path"])
    print("  key_path  :", blind["key_path"])
    # Save prompt to file so subagent judges get the exact canonical blind prompt
    (session_dir / "02_Blind_Judge" / "D01_prompt.txt").write_text(blind["prompt"], encoding="utf-8")


if __name__ == "__main__":
    main()
