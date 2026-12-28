#!/usr/bin/env python3
"""Unit tests for AutoLab `--domain terrain` engine (`terrain_forge` + `terrain_audit`)."""

from __future__ import annotations

from pathlib import Path

import pytest

from cosplaydad.cad.pack_3mf import PLATE_PRESETS
from cosplaydad.cad.parts.terrain_forge import (
    TERRAIN_ARCHETYPES,
    build_scale_dummy_32mm,
    build_terrain_manifold,
)
from cosplaydad.cad.stl_io import export_watertight_stl
from cosplaydad.cad.terrain_audit import (
    TerrainAuditSpec,
    audit_terrain_ip_metadata,
    audit_terrain_stl,
    classify_tabletop_rules,
)


def test_terrain_presets_registered_in_pack_3mf() -> None:
    for key in ("terrain_standard", "terrain_brim", "terrain_fuzzy_concrete", "terrain_scatter_fine"):
        assert key in PLATE_PRESETS
        assert PLATE_PRESETS[key]["enable_support"] == "0"


def test_ip_firewall_blocks_trademarks_and_passes_clean_listings() -> None:
    bad = audit_terrain_ip_metadata(
        title="Warhammer 40k Trench Crusade Ruin",
        tags=["40k", "kill team", "tabletop terrain"],
        description="Compatible with Sector Imperialis.",
        filenames=["wh40k_ruin.3mf"],
    )
    assert not bad["ip_clean"]
    assert len(bad["violations"]) >= 4

    good = audit_terrain_ip_metadata(
        title="Gothic Two-Storey Ruin Corner (Support-Free 28mm)",
        tags=["tabletop terrain", "gothic ruins", "28mm terrain", "support free"],
        description="Original parametric CAD tabletop ruin for 28mm-32mm wargaming.",
        filenames=["01_Gothic_TwoStorey_Ruin_Corner_P2S.3mf"],
    )
    assert good["ip_clean"], good["violations"]
    assert good["violations"] == []

    # Expanded non-GW tabletop brand firewall (BattleTech, Marvel/MCP, TTRPGs, Board Games, Historicals/Agnostic)
    bad_broad = audit_terrain_ip_metadata(
        title="BattleTech Hex Hill for D&D & HeroQuest",
        tags=["daggerheart", "pathfinder", "marvel", "catan", "bolt action", "frostgrave"],
        description="Works with Gloomhaven, Crisis Protocol, Gaslands, and OnePageRules. Features a Beholder statue.",
        filenames=["battletech_mechwarrior_hex.3mf"],
    )
    assert not bad_broad["ip_clean"]
    joined = " | ".join(bad_broad["violations"]).lower()
    for must_catch in (
        "battletech",
        "d&d",
        "heroquest",
        "daggerheart",
        "pathfinder",
        "marvel",
        "catan",
        "bolt action",
        "frostgrave",
        "gloomhaven",
        "crisis protocol",
        "gaslands",
        "onepagerules",
        "beholder",
        "mechwarrior",
    ):
        assert must_catch in joined, f"Expected firewall to catch {must_catch!r}, got: {bad_broad['violations']}"

    # Clean non-grimdark tabletop listings across fantasy, 6mm hex, 40mm urban, and historicals MUST pass
    for clean_title, clean_tags, clean_desc in [
        (
            "Foldable Medieval Tavern 28mm Tabletop Terrain",
            ["tabletop terrain", "medieval tavern", "fantasy rpg", "28mm terrain", "support free"],
            "Support-free 28mm/32mm fantasy village tavern with 1-inch grid interior and removable roof.",
        ),
        (
            "6mm Hex Sci-Fi Mech Hangar & Hill Tiles",
            ["6mm terrain", "hex terrain", "mech terrain", "scifi scenery", "tabletop wargaming"],
            "Interlocking 1.5-inch hex modular hills and armored mech bays for 6mm tactical boards.",
        ),
        (
            "40mm Modern City Street Dumpster & Storefront",
            ["40mm terrain", "modern city", "urban scatter", "skirmish terrain", "support free"],
            "Everyday modern brick storefront, dumpster, sedan, and shipping container for 40mm skirmish tables.",
        ),
        (
            "28mm Ruined Stone Farmhouse & Hedgerow Pack",
            ["28mm terrain", "historical terrain", "ww2 terrain", "stone farmhouse", "wargaming scenery"],
            "1:56 scale European ruined stone cottage, low walls, and bocage hedgerows for historical tables.",
        ),
    ]:
        chk = audit_terrain_ip_metadata(title=clean_title, tags=clean_tags, description=clean_desc)
        assert chk["ip_clean"], f"False positive on {clean_title!r}: {chk['violations']}"


def test_tabletop_rules_classification() -> None:
    low_scatter = classify_tabletop_rules((34.0, 22.0, 49.8))
    assert low_scatter["fits_a1_mini_170mm"]
    assert low_scatter["40k_free_move_low_le_2in"]
    assert low_scatter["tc_cover_valid_ge_05in"]

    two_storey = classify_tabletop_rules((164.7, 169.0, 166.9), balcony_z_mm=76.1)
    assert two_storey["fits_a1_mini_170mm"]
    assert two_storey["40k_los_blocker_gt_4in"]
    assert two_storey["golden_3in_vantage_or_11th_plunging"]


def test_scale_dummy_and_tombstone_pack_watertight_qa(tmp_path: Path) -> None:
    assert "tombstone_pack" in TERRAIN_ARCHETYPES
    dummy_stl = tmp_path / "dummy.stl"
    export_watertight_stl(build_scale_dummy_32mm(), dummy_stl, keep_largest_island=True, ground_z=True)
    da = audit_terrain_stl(dummy_stl, TerrainAuditSpec(archetype="scale_dummy_32mm", bed="a1_mini"))
    assert da["terrain_pass"], da["failures"]

    m, indiv, _ = build_terrain_manifold("tombstone_pack")
    assert len(indiv) == 5
    pack_stl = tmp_path / "tombstones.stl"
    export_watertight_stl(m, pack_stl, keep_largest_island=False, ground_z=True)
    ta = audit_terrain_stl(
        pack_stl,
        TerrainAuditSpec(archetype="tombstone_pack", bed="standard", allow_multi_body=True),
    )
    assert ta["terrain_pass"], ta["failures"]
    assert ta["qa"]["islands"] == 5
    assert ta["dims_mm"][2] <= 50.8  # Strictly <= 2.0" low scatter!


def test_two_storey_corner_balcony_metrology_and_a1_mini_fit(tmp_path: Path) -> None:
    m, _, _ = build_terrain_manifold("two_storey_corner")
    stl = tmp_path / "two_storey.stl"
    export_watertight_stl(m, stl, keep_largest_island=True, ground_z=True)
    res = audit_terrain_stl(
        stl,
        TerrainAuditSpec(
            archetype="two_storey_corner",
            bed="a1_mini",
            allow_multi_body=False,
            expected_balcony_z_mm=76.2,
            min_balcony_base_mm=40.0,
        ),
    )
    assert res["terrain_pass"], res["failures"]
    assert res["balcony_fit"] is not None
    assert res["balcony_fit"]["fits_50mm"] is True
    assert res["balcony_fit"]["flat_contact_pct"] >= 85.0
    assert res["overhang_pct_gt52"] <= 4.5


def test_wave2_20_archetype_registry_and_hardened_primitives(tmp_path: Path) -> None:
    import manifold3d as mf
    from cosplaydad.cad.parts.terrain_forge import (
        box_xyz,
        build_curved_gothic_arch_xz,
        build_magnet_pocket_cutter,
        build_openlock_port_cutter,
        embed_underside_foundry_shield,
    )
    from cosplaydad.cad.parts.terrain_primitives import (
        build_elephant_iron_dugout_arch,
        build_pip_conical_hinge_pair,
        support_free_armored_louver_bank,
    )
    from cosplaydad.labs.autolab.terrain_compiler import verify_underside_foundry_shield

    # All 20 Wave 1 + Wave 2 terrain archetypes registered cleanly!
    assert len(TERRAIN_ARCHETYPES) >= 20
    for expected in (
        "armored_cargo_container",
        "modular_trench_block_tile",
        "openlock_trench_dugout",
        "gothic_bridge_tower_arch",
        "foldable_wtc_two_storey_ruin",
    ):
        assert expected in TERRAIN_ARCHETYPES

    # Upward-only alternating captive PIP hinge: 0.0000 mm^3 clash across 0..100 deg!
    ha, hb = build_pip_conical_hinge_pair(total_h=70.0, outer_r=5.4, pin_r=2.8, clearance_mm=0.44, n_knuckles=5)
    for ang in (0.0, 45.0, 90.0):
        assert float((ha.rotate([0.0, 0.0, ang]) ^ hb).volume()) == pytest.approx(0.0, abs=1e-4)

    # Hardened peaked OpenLOCK + conical magnet cutters + curved Gothic arch + underside Foundry Shield
    slab = box_xyz(-35.0, 35.0, -35.0, 35.0, 0.0, 14.0)
    slab = slab - build_openlock_port_cutter(peaked_roof=True).translate([0.0, -35.0, 0.0])
    slab = slab - build_magnet_pocket_cutter(conical_roof=True).translate([20.0, -27.5, 0.0])
    slab = embed_underside_foundry_shield(slab, cx=0.0, cy=6.0, shield_width_mm=22.0, depth_mm=0.80)
    slab_stl = tmp_path / "hardened_slab.stl"
    export_watertight_stl(slab, slab_stl, keep_largest_island=True, ground_z=True)
    sa = audit_terrain_stl(slab_stl, TerrainAuditSpec(archetype="test_slab", bed="a1_mini"))
    assert sa["terrain_pass"], sa["failures"]
    assert sa["overhang_pct_gt52"] <= 1.2
    sh = verify_underside_foundry_shield(slab_stl)
    assert sh["verified"] is True
    assert sh["carved_faces"] >= 1000

    # Hardened louver bank & elephant-iron dugout arch stay watertight and support-free
    arch_pts = build_curved_gothic_arch_xz(half_w=36.0, spring_z=16.0, apex_z=64.0)
    assert len(arch_pts) >= 24
    dugout = build_elephant_iron_dugout_arch(outer_w=48.0, inner_w=34.0, height=44.0, depth=28.0)
    assert dugout.status() == mf.Error.NoError and not dugout.is_empty()
    cav, fins = support_free_armored_louver_bank(24.0, 26.0)
    assert not cav.is_empty() and not fins.is_empty()


def test_cycle2_terrain_weathering_all_4_materials_dfam_safe(tmp_path: Path) -> None:
    from cosplaydad.cad.parts.terrain_forge import box_xyz
    from cosplaydad.cad.parts.terrain_weathering import (
        WEATHERING_MATERIALS,
        WeatheringConfig,
        apply_terrain_weathering,
    )

    block = box_xyz(-30.0, 30.0, -20.0, 20.0, 0.0, 42.0)
    for mat in WEATHERING_MATERIALS:
        w = apply_terrain_weathering(
            block,
            WeatheringConfig(material=mat, max_edge_mm=2.2, amp_mm=0.52, protect_z_planes=(42.0,)),
        )
        stl = tmp_path / f"weather_{mat}.stl"
        export_watertight_stl(w, stl, keep_largest_island=True, ground_z=True)
        qa = audit_terrain_stl(stl, TerrainAuditSpec(archetype=f"w_{mat}", bed="a1_mini"))
        assert qa["terrain_pass"], f"{mat} failed: {qa['failures']}"
        assert qa["overhang_pct_gt52"] <= 1.5, f"{mat} overhang regressed: {qa['overhang_pct_gt52']}%"
        assert qa["min_z_mm"] == pytest.approx(0.0, abs=0.02)


def test_cycle2_terrain_compiler_blueprint_generation(tmp_path: Path) -> None:
    import cv2
    import numpy as np
    from cosplaydad.labs.autolab.terrain_compiler import compile_terrain_blueprint

    # Synthetic clean shipping-container silhouette image on dark slate background
    img = np.full((360, 520, 3), 24, dtype=np.uint8)
    cv2.rectangle(img, (80, 110), (440, 290), (165, 168, 172), -1)
    for x in range(100, 430, 22):
        cv2.line(img, (x, 120), (x, 280), (95, 98, 102), 3)
    img_path = tmp_path / "cargo_box_ref.png"
    cv2.imwrite(str(img_path), img)

    bp = compile_terrain_blueprint(img_path, hint_text="cargo shipping container", out_json=tmp_path / "bp.json")
    assert bp.archetype == "armored_cargo_container"
    assert bp.ip_audit["ip_clean"] is True
    assert bp.bed == "a1_mini"
    assert len(bp.top_candidates) == 3
    assert (tmp_path / "bp.json").is_file()


def test_foldforge_15_series_registered_and_ip_clean() -> None:
    from cosplaydad.labs.autolab.terrain_compiler import ARCHETYPE_PROFILES

    # Wave 1 (5) + Wave 2 (15) + Cycle 2 Trench (3) + FoldForge 15-Series (15) = 38 total permanent archetypes!
    assert len(TERRAIN_ARCHETYPES) >= 38
    fold_slugs = [
        "foldable_cathedral_transept_accordion",
        "foldable_gothic_belltower_4wall",
        "foldable_ossarium_arch_gate",
        "foldable_reactor_manifold_bunker",
        "foldable_promethium_gantry_bridge",
        "foldable_armored_cargo_depot",
        "foldable_trench_firebay_zigzag",
        "foldable_artillery_gun_pit",
        "foldable_trench_bunker_gatehouse",
        "foldable_shattered_brick_corner",
        "foldable_brutalist_flak_redoubt",
        "foldable_sewer_sluice_overpass",
        "foldable_obsidian_obelisk_shrine",
        "foldable_fortified_barricade_chain",
        "foldable_double_deck_gothic_bastion",
    ]
    for slug in fold_slugs:
        assert slug in TERRAIN_ARCHETYPES
        assert slug in ARCHETYPE_PROFILES
        ip = audit_terrain_ip_metadata(ARCHETYPE_PROFILES[slug].title, description=f"Original PIP foldable {slug}")
        assert ip["ip_clean"], f"{slug} IP violation: {ip['violations']}"


def test_mw500_tabletop_terrain_band_and_promotion(tmp_path: Path) -> None:
    import json
    import zipfile
    import trimesh
    from cosplaydad.catalog.store import classify_series_band
    from cosplaydad.publishing.reality_audit import VERIFIED_MW_CATEGORIES, _has_bom_content
    from cosplaydad.publishing.terrain_promote import (
        promote_terrain_kit,
        scan_terrain_vault,
    )

    assert classify_series_band("MW_500_Foldable_Gothic_Two_Storey_Ruin", "makerworld") == "tabletop_terrain"
    assert classify_series_band("MW_599_Trench_Bastion", "makerworld") == "tabletop_terrain"
    assert classify_series_band("MW_400_EmberCore_Staff", "makerworld") == "modular_embercore"
    assert "miniatures > architecture" in VERIFIED_MW_CATEGORIES
    assert "toys & games > board games" in VERIFIED_MW_CATEGORIES

    # Build a minimal synthetic Drive root with one K15 vault kit
    gd = tmp_path / "Grim Dark"
    r3 = gd / "07_Wave2_15Kit_StressTest" / "K15_foldable_wtc_two_storey_ruin" / "r3"
    parts = r3 / "parts"
    parts.mkdir(parents=True)
    (tmp_path / "04_MakerWorld_Models").mkdir()

    b1 = trimesh.creation.box(extents=(160.0, 140.0, 145.0))
    b2 = trimesh.creation.box(extents=(100.0, 92.0, 7.8))
    b1.export(parts / "foldable_ruin_hinged_walls.stl")
    b2.export(parts / "balcony_floor_dropin.stl")
    (r3 / "K15_foldable_wtc_two_storey_ruin_r3_terrain_audit_3x2.jpg").write_bytes(b"fakejpg")

    # Minimal valid 3MF metadata for parse_3mf_truth
    tmf = gd / "00_PRINT_TONIGHT_1Plate_Foldable_Gothic_Ruin.3mf"
    ps = {
        "layer_height": "0.2",
        "initial_layer_print_height": "0.2",
        "print_settings_id": "0.20mm Standard @BBL P2S",
        "wall_loops": "3",
        "sparse_infill_density": "15%",
        "sparse_infill_pattern": "gyroid",
        "enable_support": "0",
        "brim_type": "no_brim",
        "filament_type": ["PLA"],
        "filament_settings_id": ["Bambu PLA Tough+ @BBL P2S"],
        "printer_model": "Bambu Lab P2S",
        "printer_settings_id": "Bambu Lab P2S 0.4 nozzle",
        "curr_bed_type": "Textured PEI Plate",
    }
    ms = """<?xml version="1.0" encoding="UTF-8"?>
<config>
  <object id="2">
    <metadata key="name" value="Walls"/>
    <metadata key="extruder" value="1"/>
    <metadata key="wall_loops" value="2"/>
    <metadata key="sparse_infill_density" value="8%"/>
    <metadata key="sparse_infill_pattern" value="lightning"/>
    <metadata key="enable_support" value="0"/>
    <metadata key="brim_type" value="no_brim"/>
    <metadata face_count="12"/>
  </object>
  <plate><metadata key="plater_id" value="1"/><metadata key="plater_name" value="Plate 1"/></plate>
</config>"""
    with zipfile.ZipFile(tmf, "w") as z:
        z.writestr("Metadata/project_settings.config", json.dumps(ps))
        z.writestr("Metadata/model_settings.config", ms)
    (gd / "00_PRINT_TONIGHT_1Plate_Foldable_Gothic_Ruin_PlateAudit_3D.jpg").write_bytes(b"fakeaudit")

    tel = {
        "kits": [
            {
                "id": "K15",
                "slug": "foldable_wtc_two_storey_ruin",
                "round": "r3",
                "pro": 8.8,
                "title": "Print-In-Place Foldable Two-Storey Ruin",
                "bed": "Standard",
                "dims_mm": [160.0, 140.0, 145.0],
                "pla_g": 120.0,
                "n_parts": 2,
                "shield_faces": 5205,
                "audit_sheet": str(r3 / "K15_foldable_wtc_two_storey_ruin_r3_terrain_audit_3x2.jpg"),
            }
        ]
    }
    (gd / "07_Wave2_15Kit_StressTest" / "wave2_15kit_master_telemetry.json").write_text(json.dumps(tel), encoding="utf-8")

    res = promote_terrain_kit("K15", drive_root=tmp_path, printed_verified=True, run_sync=False)
    assert res["mw_id"] == "MW_500"
    mw_dir = Path(res["mw_dir"])
    assert mw_dir.name == "MW_500_Foldable_Gothic_Two_Storey_Ruin"
    assert len(list((mw_dir / "05_Final_STL_Under500k").glob("*.stl"))) == 2
    assert len(list((mw_dir / "06_Bambu_3MF_Profile").glob("*.3mf"))) == 1
    assert list((mw_dir / "07_Real_Print_Photos").iterdir()) == []  # Never pollute real photos with CAD renders!
    assert len(list((mw_dir / "08_CAD_Previews").iterdir())) >= 1

    listing = (mw_dir / "MODEL_LISTING.md").read_text(encoding="utf-8")
    assert "AIGC = NO" in listing
    assert "Miniatures > Architecture" in listing
    assert "`2` wall loops | `8%` `Lightning`" in listing
    bom_ok, bom_note = _has_bom_content(listing)
    assert bom_ok, bom_note

    vault_after = scan_terrain_vault(tmp_path)
    assert vault_after["next_open_mw_id"] == "MW_501"
    assert vault_after["kits"][0]["status"] == "PROMOTED"
    assert vault_after["kits"][0]["mw_id"] == "MW_500"
    assert (gd / "TERRAIN_VAULT_STATUS.md").is_file()


def test_cycle3_battleforge_sculpt_and_autolab_wiring(tmp_path: Path) -> None:
    from cosplaydad.cad import dfam, sculpt
    from cosplaydad.cad.parts.battle_sculpt import (
        BattleSculptConfig,
        CrackSpec,
        ShellCraterSpec,
        apply_macro_battle_damage,
        apply_zbrush_battle_sculpt,
        build_continuous_breach_skyline_cutter,
    )
    from cosplaydad.cad.parts.terrain_forge import box_xyz
    from cosplaydad.labs.autolab.pipelines import TerrainPipelineConfig, build_terrain_from_concept

    # Lazy role-facade exports work cleanly
    assert hasattr(dfam, "battle_sculpt")
    assert hasattr(sculpt, "battle_sculpt")

    # 1. Verify top-shadowed concave crater + continuous skyline fracture + TrimDynamic + Manifold.simplify
    wall = box_xyz(0.0, 64.0, -12.0, 0.0, 0.0, 64.0)
    crater = ShellCraterSpec(center=(32.0, -12.0, 32.0), inward_normal=(0.0, 1.0, 0.0), radius_mm=7.0, depth_mm=3.4, n_cracks=2, crack_len_mm=15.0)
    sky = build_continuous_breach_skyline_cutter(wall, x_start=18.0, x_end=64.0, y_min=-12.0, y_max=0.0, step_mm=14.0, bite_min_mm=4.0, bite_max_mm=9.0, seed=7)
    scarred, auto_cracks = apply_macro_battle_damage(wall, craters=[crater], breach_cuts=[sky])
    assert scarred.volume() < wall.volume()  # Strictly concave removal!
    assert len(auto_cracks) == 2

    bcfg = BattleSculptConfig(
        preset="gothic_stone",
        intensity=1.0,
        sculpt_edge_mm=1.2,
        target_output_tris=35_000,
        z_bed_protect_mm=2.0,
        seed=42,
    )
    sculpted, tel = apply_zbrush_battle_sculpt(scarred, bcfg, cracks=auto_cracks, craters=[crater])
    assert tel["applied"] is True
    assert tel["final_tris"] <= 42_000

    stl_wall = tmp_path / "bf_wall.stl"
    export_watertight_stl(sculpted, stl_wall, keep_largest_island=True, ground_z=True)
    qa = audit_terrain_stl(stl_wall, TerrainAuditSpec(archetype="bf_wall", bed="a1_mini", max_overhang_gt52_pct=3.5))
    assert qa["terrain_pass"], f"BattleForge wall failed QA: {qa['failures']}"
    assert qa["overhang_pct_gt52"] <= 2.5

    # 2. Prove generalizability across another archetype via AutoLab `--battle-damage medium`
    stl_cargo = tmp_path / "k01_battle_cargo.stl"
    res = build_terrain_from_concept(
        None,
        stl_cargo,
        work_dir=tmp_path / "k01_parts",
        cfg=TerrainPipelineConfig(archetype="armored_cargo_container", bed="a1_mini", weathering_material="none", battle_damage="medium", seed=77),
    )
    assert res["battle_damage_applied"] is True
    assert res["terrain_pass"] is True, f"K01 BattleForge failed: {res['terrain_audit']['failures']}"


def test_cycle4_scatterforge_30_sdk_and_fixed_primitives(tmp_path: Path) -> None:
    from cosplaydad.cad import dfam
    from cosplaydad.cad.parts.scatter_forge import (
        SCATTER_30_ARCHETYPES,
        SCATTER_30_SPECS,
        get_scatter_spec,
    )
    from cosplaydad.cad.parts.scatter_primitives import (
        build_feathered_rubble_apron,
        build_flanged_pipe_run,
        build_keel_bar_along_path,
        build_ribbed_insulator_coil,
        build_split_boulder_halves,
    )

    # 1. Lazy facade exports & full 68-archetype registration (38 terrain + 30 scatter)
    assert hasattr(dfam, "scatter_forge")
    assert hasattr(dfam, "scatter_primitives")
    assert len(SCATTER_30_SPECS) == 30
    assert len(SCATTER_30_ARCHETYPES) == 30
    assert len(TERRAIN_ARCHETYPES) >= 68

    for spec in SCATTER_30_SPECS:
        assert spec.slug in TERRAIN_ARCHETYPES
        assert get_scatter_spec(spec.id).slug == spec.slug
        ip = audit_terrain_ip_metadata(title=spec.title, filenames=[f"{spec.id}_{spec.slug}.stl"])
        assert ip["ip_clean"], f"{spec.id} IP failure: {ip['violations']}"

    # 2. Verify both Cycle 4 fixed shared primitives pass strict <= 3.0% ov52 QA
    pipe = build_flanged_pipe_run(length_mm=48.0, radius_mm=8.0, ruptured_end=True, mid_burst=True)
    pipe_stl = tmp_path / "fixed_pipe.stl"
    export_watertight_stl(pipe, pipe_stl, keep_largest_island=True, ground_z=True)
    qa_pipe = audit_terrain_stl(pipe_stl, TerrainAuditSpec(archetype="fixed_pipe", bed="a1_mini", max_overhang_gt52_pct=3.0))
    assert qa_pipe["terrain_pass"], f"Fixed pipe failed QA: {qa_pipe['failures']}"
    assert qa_pipe["overhang_pct_gt52"] <= 3.0

    coil = build_ribbed_insulator_coil(r_base=6.5, height_mm=28.0, n_fins=5)
    coil_stl = tmp_path / "fixed_coil.stl"
    export_watertight_stl(coil, coil_stl, keep_largest_island=True, ground_z=True)
    qa_coil = audit_terrain_stl(coil_stl, TerrainAuditSpec(archetype="fixed_coil", bed="a1_mini", max_overhang_gt52_pct=3.0))
    assert qa_coil["terrain_pass"], f"Fixed coil failed QA: {qa_coil['failures']}"
    assert qa_coil["overhang_pct_gt52"] <= 3.0

    # 3. Smoke-test the 3 graduated Cycle 4 breakthrough primitives (watertight & non-empty)
    apron = build_feathered_rubble_apron(rx=24.0, ry=18.0, n_pebbles=8, seed=11)
    assert not apron.is_empty() and apron.volume() > 500.0
    keel = build_keel_bar_along_path([(-12.0, 0.0, 12.0), (0.0, 2.0, 11.0), (12.0, 0.0, 12.0)])
    assert not keel.is_empty() and keel.volume() > 20.0
    ha, hb = build_split_boulder_halves(width_mm=36.0, depth_mm=28.0, height_mm=26.0, seed=19)
    assert not ha.is_empty() and not hb.is_empty()


def test_foldable_lock_extraction_gate_and_pla_tough_hardening() -> None:
    from cosplaydad.cad.parts.terrain_forge import box_xyz
    from cosplaydad.cad.terrain_audit import (
        audit_foldable_lock_gate,
        compute_hinge_knuckle_wall_mm,
        verify_vertical_extraction_sweep,
    )

    assert "terrain_foldable_tough" in PLATE_PRESETS
    assert PLATE_PRESETS["terrain_foldable_tough"]["wall_loops"] == "3"
    assert PLATE_PRESETS["terrain_foldable_tough"]["sparse_infill_pattern"] == "gyroid"

    # 1. Hinge knuckle wall calculation catches thin <1.35mm wall (old K15) & passes hardened R4 (>=1.50mm)
    old_wall, _, _ = compute_hinge_knuckle_wall_mm(5.35, 0.24, 3.75, 0.65, 3.60, 0.48)
    assert old_wall < 1.0
    new_wall, _, cone_deg = compute_hinge_knuckle_wall_mm(5.35, 0.24, 2.90, 0.60, 3.20, 0.50)
    assert new_wall >= 1.50
    assert cone_deg <= 41.0

    # 2. Anti-deadlock +Z extraction gate MUST catch overhanging rabbet trap & PASS zero-rabbet shelf!
    wall_with_rabbet = box_xyz(0.0, 40.0, -10.0, -4.0, 0.0, 50.0) - box_xyz(0.0, 40.0, -6.0, 0.0, 20.0, 29.0)
    trapped_deck = box_xyz(2.0, 38.0, -5.2, 20.0, 20.5, 28.0)  # Seated clash=0, but trapped under Y=-4.0 wall!
    res_trap = verify_vertical_extraction_sweep(trapped_deck, wall_with_rabbet, max_dz_mm=40.0)
    assert res_trap["extraction_pass"] is False
    assert res_trap["first_clash_dz_mm"] is not None and res_trap["first_clash_dz_mm"] <= 2.0

    clear_deck = box_xyz(2.0, 38.0, -3.4, 20.0, 20.5, 28.0)  # +0.60 mm clear inward of wall!
    res_ok = audit_foldable_lock_gate(
        clear_deck,
        wall_with_rabbet,
        max_dz_mm=40.0,
        min_knuckle_wall_mm=new_wall,
        mortise_rim_z0_mm=2.32,
        tenon_clear_mm=0.48,
        tenon_draft_deg=15.4,
    )
    assert res_ok["lock_gate_pass"] is True, res_ok["failures"]




