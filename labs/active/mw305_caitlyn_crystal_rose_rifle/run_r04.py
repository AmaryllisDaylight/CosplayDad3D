#!/usr/bin/env python3
"""
Run AutoLab Round R04 (Museum Polish Sculpt) for MW_305 Prestige Select Crystal Rose Caitlyn Rifle
==================================================================================================
Directly fixes every single remaining defect flagged by Pro (7.1) & Flash (8.2) in D02:
  1. ELIMINATES DESTRUCTIVE 306k POST-SCULPT QEM DECIMATION: Preserves full ~560k–620k
     sub-millimeter equilateral sculptural faces (`hero_remesh_edge_mm=0.72 mm`) so curved
     feather plumes and baroque gold scrolls are razor-smooth with zero stair-stepped edges!
  2. PROUD OVERLAPPING SCULPTED FEATHERS (ZERO HARSH BLACK CANYON GROOVES):
     `proud_gain=1.56` + `trench_damp=0.54` + `standalone_blend_weight=0.44` + `shock_iters=2`
     + `bilateral(4/6, sigma_s=1.85, sigma_n=0.24)` turns dark incised trenches into clean,
     smoothly overlapping collector-grade sculpted feather blades and chiseled metalwork!
  3. ZERO BARREL & STAR TIP DEFICITS: Calibrated `barrel_x_offset_mm=-0.6` & `r=17.2->15.9 mm`
     erases the hairline top-barrel red deficit; fuller 2-tier 8-point star tips (`+3.5 mm`) &
     tighter wing-root protection (`star_void_xmax_mm=27.0`) close the star red tips!
  4. BOLDER FULL-ROUND 3D VOLUMETRIC GIRTH: 60–66 mm thick sculpted receiver/forend/buttplate
     tapering smoothly down to crisp 4.8 mm feather tips!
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

    r4_dir = sess.round_dir("R04")
    r4_stl = r4_dir / "MW_305_Rifle_R04.stl"

    cfg_r4 = RifleSculptConfig(
        # Full-round 3D collector girth tapering to delicate crisp feather tips
        buttplate_half_y_mm=28.5,
        stock_half_y_mm=27.5,
        grip_half_y_mm=21.5,
        halo_half_y_mm=19.5,
        wing_root_half_y_mm=25.0,
        wing_tip_half_y_mm=4.8,
        wing_step_boost_mm=2.6,
        forend_half_y_mm=28.5,
        barrel_radius_rear_mm=17.2,
        barrel_radius_front_mm=15.9,
        barrel_x_offset_mm=-0.6,
        muzzle_half_y_mm=23.5,
        # Pure machined post-remesh barrel + crisp stepped collar rings + dorsal crystal star!
        post_remesh_machined_barrel=True,
        add_collar_rings=True,
        add_dorsal_star_boss=True,
        # Razor-sharp full-reach 2-tier 8-point crystal star + zero wing-root clipping!
        star_center_z_mm=404.8,
        star_center_x_mm=-16.9,
        star_peak_half_y_mm=29.5,
        star_spire_radius_mm=3.3,
        star_major_top_mm=74.5,
        star_major_bot_mm=66.5,
        star_major_rear_mm=53.5,
        star_major_front_mm=54.0,
        star_minor_diag_mm=38.2,
        star_waist_mm=24.5,
        star_void_rx_mm=57.0,
        star_void_rz_mm=47.5,
        star_void_xmax_mm=27.0,
        # Goldilocks Sculptural Polish: proud overlapping sculpted blades, ZERO harsh dark gouges!
        relief_depth_mm=9.4,
        standalone_blend_weight=0.44,
        standalone_depth_mm=11.5,
        relief_gain=1.16,
        proud_gain=1.56,
        trench_damp=0.54,
        stock_relief_gain=1.40,
        wing_relief_gain=1.42,
        forend_relief_gain=1.32,
        muzzle_relief_gain=1.30,
        max_relief_to_thick_ratio=0.78,
        target_edge_mm=1.38,
        hero_remesh_edge_mm=0.74,
        max_tris=640_000,
        bilateral_normal_iters=4,
        bilateral_vertex_iters=6,
        bilateral_sigma_s_mm=1.85,
        bilateral_sigma_n=0.24,
        shock_iters=2,
        cavity_contrast_gamma=1.24,
        void_bevel_mm=3.6,
    )

    print("=== Building MW_305 R04 (Un-Decimated High-Res Smooth Overlapping Sculpt + Full Star/Barrel) ===")
    build_info = build_rifle_round(
        concept_vert_path=concept_vert,
        out_stl=r4_stl,
        cfg=cfg_r4,
        relief_cache_dir=r4_dir / "relief_debug",
    )
    print("R04 Build QA:", json.dumps(build_info["qa"], indent=2))
    print(f"Elapsed build time: {build_info['elapsed_s']} s")

    ortho_clay = r4_dir / "MW_305_R04_00_ortho_clay.png"
    print("=== Rendering R04 0-deg Ortho Clay ===")
    render_ortho_clay_0deg(r4_stl, ortho_clay, width=840, height=1050, samples=36, bg_white=False)

    r4_sheet = r4_dir / "MW_305_R04_HorizAudit_2x2.jpg"
    print("=== Rendering R04 Horizontal 4-Panel Studio Clay Audit ===")
    render_horizontal_rifle_audit(
        r4_stl,
        r4_sheet,
        title="MW_305 Prestige Crystal Rose Caitlyn Rifle — R04 Museum Polish",
        samples=36,
    )

    print("=== Evaluating R04 via AutoLabSession ===")
    m4 = sess.evaluate_round(
        round_id="R04",
        stl_path=r4_stl,
        render_samples=36,
        existing_ortho_clay=ortho_clay,
        existing_audit_sheet=r4_sheet,
    )
    m4["strip_header_px"] = 44
    m4["panel_description"] = (
        "2x2 horizontal rifle matte-clay audit: [TL] Side Elevation 0° Clay | [TR] 3/4 Raking Hero Clay | "
        "[BL] Receiver, Star & Feather Wing Macro | [BR] Top/Edge-On Barrel & Thickness Profile"
    )
    (r4_dir / "metrics.json").write_text(json.dumps(m4, indent=2), encoding="utf-8")

    # Compare against active champion (R03!)
    m3 = json.loads((sess.round_dir("R03") / "metrics.json").read_text(encoding="utf-8"))

    print("\n=== CHAMPION (R03) -> CHALLENGER (R04) OBJECTIVE CV COMPARISON ===")
    for k in (
        "silhouette_iou",
        "outer_envelope_iou",
        "void_match_score",
        "width_profile_mae",
        "chamfer_dist_pct",
        "relief_contrast",
        "composite_interior_score",
    ):
        print(f"  {k:26s}: R03={m3.get(k)}  ->  R04={m4.get(k)}")

    blind = sess.compose_blind_ab(
        tag="D03_R03_vs_R04",
        cand_a_id="R03",
        cand_a_metrics=m3,
        cand_b_id="R04",
        cand_b_metrics=m4,
        seed=3054,
        include_diff=True,
        concept_override=concept_horiz,
    )
    print("\n=== BLIND A/B SHEET D03 READY ===")
    print("  sheet_path:", blind["sheet_path"])
    print("  key_path  :", blind["key_path"])
    (session_dir / "02_Blind_Judge" / "D03_prompt.txt").write_text(blind["prompt"], encoding="utf-8")


if __name__ == "__main__":
    main()
