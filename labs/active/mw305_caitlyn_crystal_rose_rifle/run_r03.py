#!/usr/bin/env python3
"""
Run AutoLab Round R03 for MW_305 Prestige Select Crystal Rose Caitlyn Rifle
===========================================================================
Directly addresses EVERY defect flagged by BOTH Flash and Pro blind judges in D01:
  1. BOLD 3D SCULPTURAL GIRTH: Stock/forend/buttplate half-thickness increased ~30%
     (25-27 mm half-Y = 50-54 mm full 3D depth) + proud 2-tier faceted crystal star
     peaking at ±29.5 mm so Top/Edge-On & 3/4 views read as a true museum rifle!
  2. RAZOR-STRAIGHT POST-REMESH MACHINED CYLINDRICAL BARREL + CHAMFERED COLLAR RINGS:
     Eliminates all clay waviness along the sniper barrel (pure 72-seg tapered cylinder
     unioned AFTER remeshing + crisp beveled forend & muzzle collar steps!).
  3. ZERO RED STAR/RING DEFICIT: Tighter protected `in_star_void` (xmax=33.5 mm) keeps
     the sweeping wing-root inner crescent 100% intact while our bold 2-tier 8-point
     faceted star fills the concept star silhouette!
  4. DEEP, RAZOR-CRISP STEPPED ARCHITECTURAL RELIEF (`relief_depth_mm=10.8 mm`,
     `shock_iters=2`, `proud_gain=1.38`, `trench_damp=1.12`, `standalone_blend=0.28`)
     + sharp analytical faceted dorsal star emblem!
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

    r3_dir = sess.round_dir("R03")
    r3_stl = r3_dir / "MW_305_Rifle_R03.stl"

    cfg_r3 = RifleSculptConfig(
        # Bold collector-grade 3D sculptural girth (eliminates flat edge-on read!)
        buttplate_half_y_mm=26.5,
        stock_half_y_mm=25.5,
        grip_half_y_mm=20.5,
        halo_half_y_mm=18.5,
        wing_root_half_y_mm=23.0,
        wing_tip_half_y_mm=5.4,
        wing_step_boost_mm=2.2,
        forend_half_y_mm=26.5,
        barrel_radius_rear_mm=16.8,
        barrel_radius_front_mm=15.4,
        muzzle_half_y_mm=22.0,
        # Razor-straight machined post-remesh barrel + stepped collar rings + dorsal crystal star!
        post_remesh_machined_barrel=True,
        add_collar_rings=True,
        add_dorsal_star_boss=True,
        # Bold 2-tier faceted 8-point crystal star + protected wing-root crescent!
        star_center_z_mm=404.8,
        star_center_x_mm=-16.9,
        star_peak_half_y_mm=27.5,
        star_spire_radius_mm=3.4,
        star_major_top_mm=71.0,
        star_major_bot_mm=63.5,
        star_major_rear_mm=51.0,
        star_major_front_mm=51.5,
        star_minor_diag_mm=37.5,
        star_waist_mm=23.8,
        star_void_rx_mm=58.0,
        star_void_rz_mm=48.0,
        star_void_xmax_mm=33.5,
        # Deep, chiseled stepped architectural relief (best of R01 crisp walls + 2x depth + soft macro volume!)
        relief_depth_mm=10.8,
        standalone_blend_weight=0.28,
        standalone_depth_mm=11.0,
        relief_gain=1.18,
        proud_gain=1.38,
        trench_damp=1.12,
        stock_relief_gain=1.42,
        wing_relief_gain=1.38,
        forend_relief_gain=1.30,
        muzzle_relief_gain=1.28,
        max_relief_to_thick_ratio=0.76,
        target_edge_mm=1.55,
        hero_remesh_edge_mm=0.86,
        max_tris=560_000,
        bilateral_normal_iters=3,
        bilateral_vertex_iters=5,
        bilateral_sigma_s_mm=1.55,
        bilateral_sigma_n=0.21,
        shock_iters=2,
        cavity_contrast_gamma=1.32,
        void_bevel_mm=3.4,
    )

    print("=== Building MW_305 R03 (Machined Barrel + Bold 3D Girth + Deep Chiseled Relief + 2-Tier Star) ===")
    build_info = build_rifle_round(
        concept_vert_path=concept_vert,
        out_stl=r3_stl,
        cfg=cfg_r3,
        relief_cache_dir=r3_dir / "relief_debug",
    )
    print("R03 Build QA:", json.dumps(build_info["qa"], indent=2))
    print(f"Elapsed build time: {build_info['elapsed_s']} s")

    ortho_clay = r3_dir / "MW_305_R03_00_ortho_clay.png"
    print("=== Rendering R03 0-deg Ortho Clay ===")
    render_ortho_clay_0deg(r3_stl, ortho_clay, width=840, height=1050, samples=36, bg_white=False)

    r3_sheet = r3_dir / "MW_305_R03_HorizAudit_2x2.jpg"
    print("=== Rendering R03 Horizontal 4-Panel Studio Clay Audit ===")
    render_horizontal_rifle_audit(
        r3_stl,
        r3_sheet,
        title="MW_305 Prestige Crystal Rose Caitlyn Rifle — R03 Sculpted Master",
        samples=36,
    )

    print("=== Evaluating R03 via AutoLabSession ===")
    m3 = sess.evaluate_round(
        round_id="R03",
        stl_path=r3_stl,
        render_samples=36,
        existing_ortho_clay=ortho_clay,
        existing_audit_sheet=r3_sheet,
    )
    m3["strip_header_px"] = 44
    m3["panel_description"] = (
        "2x2 horizontal rifle matte-clay audit: [TL] Side Elevation 0° Clay | [TR] 3/4 Raking Hero Clay | "
        "[BL] Receiver, Star & Feather Wing Macro | [BR] Top/Edge-On Barrel & Thickness Profile"
    )
    (r3_dir / "metrics.json").write_text(json.dumps(m3, indent=2), encoding="utf-8")

    # Compare against active champion (R01 after D01 REVERT!)
    m1 = json.loads((sess.round_dir("R01") / "metrics.json").read_text(encoding="utf-8"))

    print("\n=== CHAMPION (R01) -> CHALLENGER (R03) OBJECTIVE CV COMPARISON ===")
    for k in (
        "silhouette_iou",
        "outer_envelope_iou",
        "void_match_score",
        "width_profile_mae",
        "chamfer_dist_pct",
        "relief_contrast",
        "composite_interior_score",
    ):
        print(f"  {k:26s}: R01={m1.get(k)}  ->  R03={m3.get(k)}")

    blind = sess.compose_blind_ab(
        tag="D02_R01_vs_R03",
        cand_a_id="R01",
        cand_a_metrics=m1,
        cand_b_id="R03",
        cand_b_metrics=m3,
        seed=3053,
        include_diff=True,
        concept_override=concept_horiz,
    )
    print("\n=== BLIND A/B SHEET D02 READY ===")
    print("  sheet_path:", blind["sheet_path"])
    print("  key_path  :", blind["key_path"])
    (session_dir / "02_Blind_Judge" / "D02_prompt.txt").write_text(blind["prompt"], encoding="utf-8")


if __name__ == "__main__":
    main()
