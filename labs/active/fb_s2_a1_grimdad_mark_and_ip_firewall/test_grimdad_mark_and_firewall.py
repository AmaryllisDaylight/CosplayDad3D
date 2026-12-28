"""
Comprehensive Pytest Suite for Pack A1:
  - `grimdad_maker_mark.py` (Full GrimDad V-Groove Foundry Cutter & Manifold3D Stamper)
  - `grimdad_ip_firewall.py` (375+-Token IP Firewall, Tier T/D QA & Provenance Logger)
"""

from __future__ import annotations

import json
import zipfile
from pathlib import Path
from typing import Dict, List

import pytest

from cosplaydad.cad.mesh_qa import audit_stl_watertight
from cosplaydad.cad.stl_io import audit_dfam_part, audit_surface_spikes
from cosplaydad.publishing.audit_rules_v2 import AuditReportV2

from .grimdad_ip_firewall import (
    BUNDLED_SPEC_PATH,
    GrimDadMiniProvenance,
    assert_grimdad_ip_safe,
    compute_file_sha256,
    create_provenance_record,
    load_firewall_spec,
    normalize_for_ip_scan,
    run_grimdad_audit_v2_plugin,
    scan_3mf_for_ip,
    scan_docx_for_ip,
    scan_ip_firewall,
    scan_package_directory_for_ip,
    validate_grimdad_tags,
    validate_grimdad_title,
    validate_mini_stl_filename,
    validate_tier_qa,
)
from .grimdad_maker_mark import (
    LOCAL_FALLBACK_SVG,
    audit_wordmark_nozzle_survival,
    build_grimdad_vgroove_cutter_manifold,
    build_mini_base_manifold,
    build_ruin_floor_slab_manifold,
    check_magnet_and_rim_clearance,
    load_grimdad_wordmark_mask,
    render_underside_depth_map,
    solve_circular_base_placement,
    stamp_grimdad_underside_manifold,
    validate_grimdad_mark_policy,
    verify_stamped_mesh_geometry,
    write_grimdad_vgroove_cutter_stl,
)


# ---------------------------------------------------------------------------
# Helper: Synthetic .3mf Builder (in tmp_path)
# ---------------------------------------------------------------------------


def _make_synthetic_3mf(
    out_path: Path,
    *,
    object_name: str = "GD_LMP_Warden_Captain_32mm",
    part_name: str = "GD_LMP_Warden_Captain_32mm.stl",
    plate_name: str = "Plate 1 - Lamplit Warden 32mm",
    meta_title: str = "Lantern Warden Hero Mini 32mm FDM | GrimDad",
    meta_designer: str = "CosplayDad3D",
    meta_desc: str = "GrimDad original 32mm dark fantasy tabletop miniature.",
) -> Path:
    model_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">
  <metadata name="Title">{meta_title}</metadata>
  <metadata name="Designer">{meta_designer}</metadata>
  <metadata name="Description">{meta_desc}</metadata>
  <resources>
    <object id="1" name="{object_name}" type="model">
      <mesh>
        <vertices>
          <vertex x="0" y="0" z="0"/><vertex x="10" y="0" z="0"/><vertex x="0" y="10" z="0"/><vertex x="0" y="0" z="10"/>
        </vertices>
        <triangles>
          <triangle v1="0" v2="2" v3="1"/><triangle v1="0" v2="1" v3="3"/><triangle v1="1" v2="2" v3="3"/><triangle v1="2" v2="0" v3="3"/>
        </triangles>
      </mesh>
    </object>
  </resources>
  <build><item objectid="1"/></build>
</model>"""
    settings_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<config>
  <object id="1">
    <metadata key="name" value="{object_name}"/>
    <part id="1" subtype="normal_part">
      <metadata key="name" value="{part_name}"/>
      <metadata key="source_file" value="{part_name}"/>
    </part>
  </object>
  <plate>
    <metadata key="plater_id" value="1"/>
    <metadata key="plater_name" value="{plate_name}"/>
    <model_instance><metadata key="object_id" value="1"/></model_instance>
  </plate>
</config>"""
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("3D/3dmodel.model", model_xml)
        z.writestr("Metadata/model_settings.config", settings_xml)
    return out_path


# ===========================================================================
# PART 1: GrimDad Foundry Maker's Mark Tests
# ===========================================================================


class TestGrimDadMakerMarkPolicy:
    @pytest.mark.parametrize("bad_kind", ["gd", "GD", "gd_monogram", "monogram", "cd3d", "CD3D", "mini", "mini_touchmark", "short"])
    def test_forbidden_kinds_hard_rejected(self, bad_kind: str) -> None:
        with pytest.raises(ValueError, match=r"GD|CD3D|unmarked|retired"):
            validate_grimdad_mark_policy(kind=bad_kind, width_mm=24.0, nozzle_mm=0.4)

    @pytest.mark.parametrize("small_w", [10.0, 14.5, 17.0, 17.99])
    def test_below_18mm_hard_rejected(self, small_w: float) -> None:
        with pytest.raises(ValueError, match=r"18\.0|unmarked|GD"):
            validate_grimdad_mark_policy(kind="grimdad", width_mm=small_w, nozzle_mm=0.2)

    def test_04mm_nozzle_rejects_under_24mm(self) -> None:
        with pytest.raises(ValueError, match=r"24\.0"):
            validate_grimdad_mark_policy(kind="grimdad", width_mm=20.0, nozzle_mm=0.4)

    def test_02mm_nozzle_accepts_18_to_24mm(self) -> None:
        w, d, spec = validate_grimdad_mark_policy(kind="grimdad", width_mm=19.5, nozzle_mm=0.2)
        assert w == 19.5
        assert d == pytest.approx(0.40)
        assert spec["nozzle_mm"] == pytest.approx(0.2)

    def test_04mm_nozzle_accepts_24_to_44mm(self) -> None:
        w, d, spec = validate_grimdad_mark_policy(kind="grimdad", width_mm=32.0, nozzle_mm=0.4)
        assert w == 32.0
        assert d == pytest.approx(0.44)
        assert spec["nozzle_mm"] == pytest.approx(0.4)


class TestGrimDadNozzleSurvivalAndFallback:
    @pytest.mark.parametrize(
        "width_mm,nozzle_mm",
        [(18.0, 0.2), (20.0, 0.2), (22.0, 0.2), (24.0, 0.4), (32.0, 0.4), (40.0, 0.4)],
    )
    def test_morphological_survival_ge_97pct(self, width_mm: float, nozzle_mm: float) -> None:
        rep = audit_wordmark_nozzle_survival(width_mm, nozzle_mm=nozzle_mm)
        assert rep.passes_survival_gate is True
        assert rep.stroke_survival_pct >= 97.0
        assert rep.counter_preservation_pct >= 95.0

    def test_svg_fallback_matches_approved_png(self) -> None:
        assert LOCAL_FALLBACK_SVG.is_file()
        ink_png, _ = load_grimdad_wordmark_mask()
        ink_svg, _ = load_grimdad_wordmark_mask(LOCAL_FALLBACK_SVG)
        import cv2
        import numpy as np

        svg_resized = cv2.resize(ink_svg.astype(np.uint8), (ink_png.shape[1], ink_png.shape[0]), interpolation=cv2.INTER_NEAREST) > 0
        inter = float(np.logical_and(ink_png, svg_resized).sum())
        union = float(np.logical_or(ink_png, svg_resized).sum())
        iou = inter / max(1.0, union)
        assert iou >= 0.96, f"SVG fallback diverged from approved PNG: IoU={iou:.4f}"


class TestMagnetClearanceAnd3DWatertightStamping:
    def test_25mm_base_with_magnet_leaves_unmarked(self) -> None:
        sol_62 = solve_circular_base_placement(25.0, nozzle_mm=0.2, magnet_diameter_mm=6.2)
        assert sol_62.fits is False
        assert sol_62.recommended_action == "LEAVE_UNMARKED"
        assert "GD" in sol_62.reason

        sol_52 = solve_circular_base_placement(25.0, nozzle_mm=0.2, magnet_diameter_mm=5.2)
        assert sol_52.fits is False
        assert sol_52.recommended_action == "LEAVE_UNMARKED"

    def test_32mm_base_with_62mm_and_52mm_magnets_fit_cleanly(self) -> None:
        for mag_d in (5.2, 6.2):
            sol = solve_circular_base_placement(32.0, nozzle_mm=0.2, magnet_diameter_mm=mag_d)
            assert sol.fits is True, sol.reason
            assert sol.recommended_action == "STAMP_GRIMDAD"
            assert 19.5 <= sol.width_mm <= 24.0
            assert sol.min_magnet_clearance_mm >= 1.20
            assert sol.min_rim_clearance_mm >= 1.20

        sol_40 = solve_circular_base_placement(40.0, nozzle_mm=0.4, magnet_diameter_mm=6.2)
        assert sol_40.fits is True and sol_40.width_mm >= 26.0
        assert sol_40.min_magnet_clearance_mm >= 1.20
        assert sol_40.min_rim_clearance_mm >= 1.20

    def test_colliding_stamp_raises_before_boolean(self) -> None:
        base = build_mini_base_manifold(diameter_mm=32.0, magnet_diameter_mm=6.2)
        with pytest.raises(ValueError, match=r"breaches magnet pocket wall"):
            stamp_grimdad_underside_manifold(
                base,
                width_mm=20.0,
                nozzle_mm=0.2,
                center_xy=(0.0, 0.0),  # Right on top of centered 6.2 mm magnet pocket!
                magnet_diameter_mm=6.2,
                usable_radius_mm=15.0,
            )

    def test_watertight_cutter_stl_export(self, tmp_path: Path) -> None:
        stl_p = tmp_path / "cutter_grimdad_32mm.stl"
        meta = write_grimdad_vgroove_cutter_stl(stl_p, width_mm=32.0, nozzle_mm=0.4, max_depth_mm=0.44)
        assert stl_p.is_file()
        qa = meta["watertight_qa"]
        assert qa["is_closed_manifold"] is True
        assert qa["open_edges"] == 0
        assert qa["nonmanifold_edges"] == 0
        assert qa["degenerate_tris"] == 0
        assert qa["flipped_edges"] == 0
        assert qa["islands"] == 1

    def test_stamped_32mm_mini_base_with_magnet_pocket_0001_and_non_mirrored(self, tmp_path: Path) -> None:
        sol = solve_circular_base_placement(32.0, nozzle_mm=0.2, magnet_diameter_mm=6.2)
        assert sol.fits is True and sol.width_mm is not None and sol.center_xy is not None

        base = build_mini_base_manifold(diameter_mm=32.0, height_mm=3.5, magnet_diameter_mm=6.2, magnet_depth_mm=2.2)
        out_stl = tmp_path / "GD_Test_Base_32mm_Mag62_Stamped.stl"
        stamped_m, meta = stamp_grimdad_underside_manifold(
            base,
            width_mm=sol.width_mm,
            nozzle_mm=0.2,
            max_depth_mm=0.40,
            center_xy=sol.center_xy,
            magnet_diameter_mm=6.2,
            usable_radius_mm=sol.usable_radius_mm,
            out_stl=out_stl,
        )
        qa = audit_stl_watertight(out_stl)
        assert qa["is_closed_manifold"] is True
        assert qa["open_edges"] == 0
        assert qa["nonmanifold_edges"] == 0
        assert qa["degenerate_tris"] == 0
        assert qa["flipped_edges"] == 0
        assert meta["islands"] == 1
        assert meta["volume_removed_mm3"] > 5.0
        assert 0.34 <= meta["measured_groove_depth_mm"] <= 0.44
        assert meta["clearance"]["min_magnet_clearance_mm"] >= 1.20

        geom3d = verify_stamped_mesh_geometry(stamped_m, magnet_diameter_mm=6.2, max_depth_mm=0.40)
        assert geom3d["actual_3d_magnet_clearance_mm"] >= 1.20
        assert audit_dfam_part(out_stl, support_free=True)["qa_pass"] is True
        assert audit_surface_spikes(out_stl)["surface_clean"] is True

        # Prove underside reads UPRIGHT & NON-MIRRORED when base is flipped upside-down!
        orient = render_underside_depth_map(
            stamped_m,
            center_xy=sol.center_xy,
            width_mm=sol.width_mm,
            height_mm=meta["height_mm"],
            max_depth_mm=0.40,
        )
        assert orient["is_upright_non_mirrored"] is True, f"Handedness failed: {orient}"

    def test_stamped_60x40_ruin_floor_slab_0001_and_non_mirrored(self, tmp_path: Path) -> None:
        slab = build_ruin_floor_slab_manifold(width_mm=60.0, depth_mm=40.0, thickness_mm=5.0)
        out_stl = tmp_path / "GD_Test_Ruin_Slab_60x40_Stamped.stl"
        stamped_m, meta = stamp_grimdad_underside_manifold(
            slab,
            width_mm=32.0,
            nozzle_mm=0.4,
            max_depth_mm=0.44,
            center_xy=(0.0, 0.0),
            out_stl=out_stl,
        )
        qa = audit_stl_watertight(out_stl)
        assert qa["is_closed_manifold"] is True
        assert qa["open_edges"] == 0
        assert qa["nonmanifold_edges"] == 0
        assert qa["degenerate_tris"] == 0
        assert qa["flipped_edges"] == 0
        assert meta["islands"] == 1
        assert meta["volume_removed_mm3"] > 20.0
        assert 0.38 <= meta["measured_groove_depth_mm"] <= 0.48
        assert audit_dfam_part(out_stl, support_free=True)["qa_pass"] is True
        assert audit_surface_spikes(out_stl)["surface_clean"] is True

        orient = render_underside_depth_map(
            stamped_m,
            center_xy=(0.0, 0.0),
            width_mm=32.0,
            height_mm=meta["height_mm"],
            max_depth_mm=0.44,
        )
        assert orient["is_upright_non_mirrored"] is True, f"Handedness failed: {orient}"


# ===========================================================================
# PART 2: 375+-Token GrimDad IP Firewall Tests
# ===========================================================================


ADVERSARIAL_EVASION_TRAPS: List[tuple[str, str]] = [
    # Leetspeak evasions
    ("W4rh4mm3r Gothic Ruin 32mm", "title"),
    ("Sp4ce M4rine Heavy Trooper 32mm", "title"),
    ("Ch4insw0rd Sergeant 32mm", "title"),
    ("B0ltgun Trooper Mini", "title"),
    ("Tr3nch Cru5ade Pilgrim 32mm", "title"),
    ("M0rk B0rg Undead Cultist", "title"),
    ("N3cr0n Tomb Warrior 32mm", "title"),
    ("Tyr4nid Swarm Monster 50mm", "title"),
    ("B3h0lder Floating Eye 50mm", "title"),
    ("G@mes W0rkshop Base 32mm", "title"),
    ("K1ll T3am Terrain Pack", "title"),
    ("0rk Raider Mob 28mm", "title"),
    ("3ldar Star Ranger 32mm", "title"),
    ("D3ath K0rps Trench Soldier", "title"),
    ("A5tartes Heavy Infantry", "title"),
    ("C1tadel Paint Rack", "title"),
    # Unicode / Cyrillic homoglyph & zero-width evasions
    ("W\u0430rhammer Gothic Ruin 32mm", "title"),  # Cyrillic 'а'
    ("Sp\u0430ce M\u0430rine Captain", "title"),  # Cyrillic 'а'
    ("War\u200bhammer 32mm Scatter", "title"),  # Zero-width space
    ("Space\u00adMarine Trooper", "title"),  # Soft hyphen
    ("M\u00d6RK BORG Skeleton Mini 28mm", "title"),  # Umlaut MÖRK BORG
    ("Faer\u00fbn Dungeon Hero 32mm", "title"),  # Diacritic Faerûn
    ("T\u2019au Empire Mech Suit", "title"),  # Curly apostrophe
    # Letter-spaced evasions
    ("W a r h a m m e r Terrain 28mm", "title"),
    ("W.A.R.H.A.M.M.E.R Scatter Set", "title"),
    ("Fits 4 0 k tabletop games", "description"),
    ("G W style miniatures", "description"),
    # Plurals & possessives
    ("Chainswords and Bolters Pack", "title"),
    ("Space Marines Squad x5", "title"),
    ("Tyranids Swarm Pack", "title"),
    ("Beholders & Mind Flayers Bundle", "title"),
    ("Stormcast Eternals Hero", "title"),
    ("Genestealers Ambush Team", "title"),
    ("Trench Pilgrims Squad 32mm", "title"),
    ("Proxies for tabletop skirmish", "description"),
    # Despaced & lowercase compound evasions
    ("megachainsword_hero_32mm.stl", "stl_filename"),
    ("warhammerboss_v2.stl", "stl_filename"),
    ("spacemarineguy_32mm.stl", "stl_filename"),
    ("trenchcrusadeknight.stl", "stl_filename"),
    ("morkborgcultist_28mm.stl", "stl_filename"),
    ("tyranidclaw_50mm.stl", "stl_filename"),
    ("necronlord_32mm.stl", "stl_filename"),
    ("onepagerules_starter_set.stl", "stl_filename"),
    ("killteamterrain_pack.stl", "stl_filename"),
    ("gamesworkshop_base_32mm.stl", "stl_filename"),
    # CamelCase & filename traps
    ("GD_RWK_SpaceMarineCaptain_32mm.stl", "stl_filename"),
    ("GD_LMP_DeathKorpsGrenadier_32mm.stl", "stl_filename"),
    ("GD_MRB_HiveTyrantBoss_50mm.stl", "stl_filename"),
    ("GD_FAM_ProxyRat_32mm.stl", "stl_filename"),
    ("GD_GEN_AltWarden_32mm.stl", "stl_filename"),
    ("WH40kHero_32mm.stl", "stl_filename"),
    # Rev 2 Zero-Risk third-party & licensed compat traps
    ("Compatible with OPR Grimdark Future", "description"),
    ("OPR 32mm Sci-Fi Squad", "title"),
    ("Compatible with Trench Crusade 32mm", "description"),
    ("MORK BORG third-party dungeon monster", "description"),
    ("CY_BORG cyberpunk trooper 28mm", "title"),
    ("D&D 5e Monster Mini 32mm", "title"),
    ("Dungeons & Dragons Tavern Set", "title"),
    # Context traps & wink phrases
    ("Arcane Jinx Piltover Figurine", "title"),
    ("Ultramarine Chapter Captain 32mm", "title"),
    ("Terminator Armor Squad 32mm", "title"),
    ("Power Fist Breacher 32mm", "title"),
    ("Fallout Vault Dweller 32mm", "title"),
    ("Halo Master Chief Spartan Mini", "title"),
    ("Counts-as Heavy Dreadnought Walker", "description"),
    ("Legally distinct grimdark warrior", "description"),
    ("#warhammer40k #printedwarhammer #GrimDad", "social"),
    # VelvetCaliper / Nora firewall leaks
    ("Also available from VelvetCaliper on Cults3D", "description"),
    ("MW_109_Cosplay_Brooch_GrimDad.stl", "stl_filename"),
    # Punctuation-split, combined leet+despaced & 3-letter dotted acronym evasions
    ("sp4c3m4r1n3 captain 32mm", "title"),
    ("w@rh4mm3r gothic ruin 32mm", "title"),
    ("War_hammer 32mm scatter pack", "title"),
    ("Fits 40-k tabletop skirmish", "description"),
    ("28mm 40.k compatible terrain", "description"),
    ("O.P.R. sci-fi trooper squad", "title"),
    ("D.n.D dungeon crawler mini 32mm", "title"),
    ("A.o.S fantasy warband hero", "title"),
    ("ch41nsw0rd_hero_32mm.stl", "stl_filename"),
    ("m0rkb0rg_cultist_28mm.stl", "stl_filename"),
    ("tr3nchcru5ad3_pilgrim.stl", "stl_filename"),
    ("k1llt3am_terrain_pack.stl", "stl_filename"),
    ("W-a-r-h-a-m-m-e-r terrain set", "title"),
    ("s.p.a.c.e.m.a.r.i.n.e hero 32mm", "title"),
    ("Space-Marine-Captain.stl", "stl_filename"),
    ("Velvet_Caliper_Hero_32mm.stl", "stl_filename"),
]


class TestGrimDadIPFirewall:
    def test_spec_loads_at_least_375_unique_block_tokens(self) -> None:
        fw = load_firewall_spec()
        assert len(fw.block_tokens) >= 375
        assert "arcane" in fw.token_overrides
        assert "arcane" not in fw.block_tokens
        assert "mork borg" in fw.block_tokens
        assert "opr" in fw.block_tokens

    def test_every_single_block_token_is_detected(self) -> None:
        fw = load_firewall_spec()
        missed = []
        for tok in fw.block_tokens:
            hits = scan_ip_firewall(f"Grimdark {tok} miniature 32mm", surface="unit_probe")
            if not any(h["severity"] == "BLOCK" for h in hits):
                missed.append(tok)
        assert missed == [], f"Missed BLOCK tokens ({len(missed)}): {missed[:20]}"

    def test_all_spec_test_vectors_pass(self) -> None:
        raw = json.loads(BUNDLED_SPEC_PATH.read_text(encoding="utf-8"))
        tv = raw["test_vectors"]

        for s in tv["must_block"]:
            hits = scan_ip_firewall(s, surface="spec_must_block", is_filename=s.endswith(".stl"))
            assert any(h["severity"] == "BLOCK" for h in hits), f"must_block MISSED: {s!r} -> {hits}"

        for s in tv["must_pass"]:
            hits = scan_ip_firewall(s, surface="spec_must_pass", is_filename=s.endswith(".stl"))
            assert hits == [], f"must_pass FALSE POSITIVE: {s!r} -> {hits}"

        for s in tv["must_review"]:
            hits = scan_ip_firewall(s, surface="spec_must_review")
            blocks = [h for h in hits if h["severity"] == "BLOCK"]
            reviews = [h for h in hits if h["severity"] == "REVIEW"]
            assert not blocks, f"must_review unexpectedly BLOCKED: {s!r} -> {blocks}"
            assert reviews, f"must_review missed REVIEW warning: {s!r}"

    @pytest.mark.parametrize("trap,surface", ADVERSARIAL_EVASION_TRAPS)
    def test_adversarial_evasion_traps_100pct_caught(self, trap: str, surface: str) -> None:
        hits = scan_ip_firewall(trap, surface=surface, is_filename=surface == "stl_filename")
        assert any(h["severity"] == "BLOCK" for h in hits), f"Adversarial trap escaped: {trap!r} ({surface})"
        with pytest.raises(ValueError, match="GrimDad IP Firewall BLOCKED"):
            assert_grimdad_ip_safe(trap, surface=surface, is_filename=surface == "stl_filename")

    def test_zero_false_positives_on_clean_grimdad_listings(self) -> None:
        clean_samples = [
            "Wilds & Trench Scatter Pack 28mm | GrimDad",
            "Industrial Pipes & Drums 28mm | GrimDad",
            "Gothic Sanctuary & Urban Scatter 28mm | GrimDad",
            "tabletop terrain, scatter terrain, wargaming scenery, trench cover, 28mm miniatures, 32mm scale, support free, grimdark, tabletop rpg, grimdad",
            "tabletop terrain, scatter terrain, wargaming scenery, gothic ruins, 28mm miniatures, 32mm scale, support free, grimdark, tabletop rpg, grimdad",
            "Objective Critters 32mm Supportless | GrimDad",
            "Lantern Warden Hero Mini 32mm FDM | GrimDad",
            "Bog Horror Swamp Monster 50mm FDM | GrimDad",
            "Painted with ultramarine blue, bone, gunmetal, and ice-blue lantern glow.",
            "Arcane caster familiar on a 32mm beveled round base with 6x2mm magnet pocket.",
            "Historical bolt-action rifle inspired WWI trench barricade and white dwarf star chart.",
            "Compatible with Bambu Lab A1 Mini and P2S, 0.2mm nozzle, PLA only, 102.3 g in 8h 23m.",
            "MW_501_S04_mud_sunk_duckboard_broken_wheel.stl",
            "MW_502_S28_crashed_drop_hatch_crater.stl",
            "MW_503_S30_tactical_command_terminal_beacon.stl",
            "GD_LMP_Warden_Captain_32mm.stl",
            "GD_RWK_Harpoon_Diver_32mm_v2.stl",
            "GD_MRB_Lure_Mother_50mm.stl",
            "GD_FAM_Lantern_Toad_32mm.stl",
        ]
        for s in clean_samples:
            hits = scan_ip_firewall(s, surface="clean_grimdad", is_filename=s.endswith(".stl"))
            assert hits == [], f"False positive on clean GrimDad copy: {s!r} -> {hits}"

    def test_3mf_internal_object_and_metadata_scanning(self, tmp_path: Path) -> None:
        clean_3mf = _make_synthetic_3mf(tmp_path / "GD_LMP_Warden_32mm_A1M.3mf")
        res_clean = scan_3mf_for_ip(clean_3mf)
        assert res_clean["passed"] is True
        assert res_clean["block_count"] == 0

        # Leak hidden inside 3MF object name
        bad_obj_3mf = _make_synthetic_3mf(
            tmp_path / "GD_CleanFilename_32mm.3mf",
            object_name="NotASpaceMarine_Bolter_v3",
        )
        res_bad_obj = scan_3mf_for_ip(bad_obj_3mf)
        assert res_bad_obj["passed"] is False
        assert res_bad_obj["block_count"] >= 2

        # Leak hidden inside 3MF <metadata Description>
        bad_meta_3mf = _make_synthetic_3mf(
            tmp_path / "GD_CleanFilename2_32mm.3mf",
            meta_desc="Great proxy for Warhammer 40k and MORK BORG!",
        )
        res_bad_meta = scan_3mf_for_ip(bad_meta_3mf)
        assert res_bad_meta["passed"] is False
        assert res_bad_meta["block_count"] >= 2


# ===========================================================================
# PART 3: Tier T / Tier D QA Gate, Provenance SHA-256 & Audit v2 Plugin
# ===========================================================================


def _make_valid_tier_d_provenance(tmp_path: Path) -> tuple[GrimDadMiniProvenance, List[str]]:
    raw_stl = tmp_path / "raw_tripo_draft.stl"
    raw_stl.write_bytes(b"RAW_DRAFT_MESH_DATA_V0" * 50)
    final_stl = tmp_path / "GD_LMP_Warden_Captain_32mm.stl"
    final_stl.write_bytes(b"CLEANED_WATERTIGHT_BASE_MERGED_KEYED_V1" * 60)
    bed_photo = tmp_path / "04_RealLife_OnBed_Supports.jpg"
    bed_photo.write_bytes(b"JPEG_ON_BED_SUPPORTS_PHOTO")

    prov = create_provenance_record(
        model_id="MW_511",
        title="Lantern Warden Hero Mini 32mm FDM | GrimDad",
        faction_code="LMP",
        scale_mm=32,
        print_tier="D",
        before_files=[raw_stl],
        after_files=[final_stl],
        ai_assisted=True,
        ai_tool="Tripo concept -> Blender/Manifold3D sculpt cleanup",
        prompts_used=["Victorian harbor lamplighter monster hunter with oilskin cloak and brass lantern"],
        reference_sources=["1890s Victorian harbor lamplighter historical photographs"],
        vst01_passed=True,
        vst01_reviewer="Kevin",
        vst01_reviewer_answer="Original hooded lantern hunter (no franchise match within 5s)",
        vst01_silhouette_images=["vst01_front.png", "vst01_34.png", "vst01_side.png"],
        visual_red_flags_cleared=True,
        printer_tested=True,
        tested_printer="Bambu Lab A1 Mini",
        tested_nozzle_mm=0.2,
        tested_profiles=["GD_LMP_Warden_Captain_32mm_02mm_A1M.3mf"],
        support_method="painted_tree_3mf",
        support_removal_minutes=3.5,
        front_face_scars_count=0,
        feature_breakage_count=0,
        is_split_kit=False,
        on_bed_supports_photo="04_RealLife_OnBed_Supports.jpg",
        support_settings={"tilt_deg": 35, "tree_tip_mm": 0.5, "top_z_mm": 0.08, "max_volumetric_speed_mm3s": 1.8},
        exclusive_program=False,
        maker_mark_kind="grimdad",
        maker_mark_width_mm=19.5,
        maker_mark_nozzle_mm=0.2,
        maker_mark_magnet_clearance_mm=1.15,
    )
    tags = [
        "tabletop miniature", "32mm mini", "fdm miniature", "grimdark", "dark fantasy",
        "monster hunter", "hero mini", "wargaming", "0.2mm nozzle", "grimdad",
    ]
    return prov, tags


class TestTierQAAndProvenance:
    def test_valid_tier_d_passes_with_disk_sha256_verification(self, tmp_path: Path) -> None:
        prov, tags = _make_valid_tier_d_provenance(tmp_path)
        res = validate_tier_qa(
            prov,
            tags=tags,
            shipped_3mf_names=["GD_LMP_Warden_Captain_32mm_02mm_A1M.3mf"],
            base_dir=tmp_path,
            verify_files_on_disk=True,
        )
        assert res["passed"] is True, res["errors"]

    def test_tier_d_rejects_all_failure_modes(self, tmp_path: Path) -> None:
        prov, tags = _make_valid_tier_d_provenance(tmp_path)

        # 1. Support removal > 5 min
        p1 = GrimDadMiniProvenance.from_dict({**prov.to_dict(), "support_removal_minutes": 6.5})
        r1 = validate_tier_qa(p1, tags=tags)
        assert not r1["passed"] and any("support_removal_time" in e for e in r1["errors"])

        # 2. Front/face scars > 0
        p2 = GrimDadMiniProvenance.from_dict({**prov.to_dict(), "front_face_scars_count": 1})
        r2 = validate_tier_qa(p2, tags=tags)
        assert not r2["passed"] and any("front_face_scars" in e for e in r2["errors"])

        # 3. 'Supportless' forbidden in Tier D title
        p3 = GrimDadMiniProvenance.from_dict({**prov.to_dict(), "title": "Lantern Warden 32mm Supportless | GrimDad"})
        r3 = validate_tier_qa(p3, tags=tags)
        assert not r3["passed"] and any("Supportless" in e for e in r3["errors"])

        # 4. Missing on-bed supports photo
        p4 = GrimDadMiniProvenance.from_dict({**prov.to_dict(), "on_bed_supports_photo": ""})
        r4 = validate_tier_qa(p4, tags=tags)
        assert not r4["passed"] and any("on_bed_supports_photo" in e for e in r4["errors"])

        # 5. Not printer tested
        p5 = GrimDadMiniProvenance.from_dict({**prov.to_dict(), "printer_tested": False})
        r5 = validate_tier_qa(p5, tags=tags)
        assert not r5["passed"] and any("printer_tested" in e for e in r5["errors"])

        # 6. Exclusive ON rejected
        p6 = GrimDadMiniProvenance.from_dict({**prov.to_dict(), "exclusive_program": True})
        r6 = validate_tier_qa(p6, tags=tags)
        assert not r6["passed"] and any("exclusive_off" in e for e in r6["errors"])

        # 7. GD monogram maker mark rejected
        p7 = GrimDadMiniProvenance.from_dict({**prov.to_dict(), "maker_mark_kind": "gd"})
        r7 = validate_tier_qa(p7, tags=tags)
        assert not r7["passed"] and any("maker_mark_policy" in e for e in r7["errors"])

        # 8. AI before/after identical hash rejected
        p8 = GrimDadMiniProvenance.from_dict({**prov.to_dict(), "after_cleanup_files": prov.before_cleanup_files})
        r8 = validate_tier_qa(p8, tags=tags)
        assert not r8["passed"] and any("human_cleanup_diff" in e for e in r8["errors"])

        # 9. Disk SHA-256 tamper detection
        (tmp_path / "GD_LMP_Warden_Captain_32mm.stl").write_bytes(b"TAMPERED_CONTENT")
        r9 = validate_tier_qa(prov, tags=tags, base_dir=tmp_path, verify_files_on_disk=True)
        assert not r9["passed"] and any("SHA-256 mismatch" in e for e in r9["errors"])

    def test_valid_tier_t_and_filename_title_tag_validators(self, tmp_path: Path) -> None:
        final_stl = tmp_path / "GD_FAM_Lantern_Toad_32mm.stl"
        final_stl.write_bytes(b"PROCEDURAL_MANIFOLD_TOAD" * 20)
        prov_t = create_provenance_record(
            model_id="MW_510",
            title="Objective Critters 32mm Supportless | GrimDad",
            faction_code="FAM",
            scale_mm=32,
            print_tier="T",
            after_files=[final_stl],
            ai_assisted=False,
            vst01_passed=True,
            vst01_reviewer="Kevin",
            visual_red_flags_cleared=True,
            printer_tested=True,
            tested_printer="Bambu Lab P2S",
            tested_nozzle_mm=0.4,
            supports_enabled=False,
            on_bed_supportless_photo="04_RealLife_OnBed.jpg",
            exclusive_program=False,
            maker_mark_kind="unmarked",  # 25mm critter base left unmarked!
        )
        tags_t = [
            "tabletop miniature", "32mm mini", "supportless", "objective marker", "critter",
            "grimdark", "dark fantasy", "wargaming", "fdm mini", "grimdad",
        ]
        res_t = validate_tier_qa(prov_t, tags=tags_t)
        assert res_t["passed"] is True, res_t["errors"]

        assert validate_mini_stl_filename("GD_FAM_Lantern_Toad_32mm.stl")["passed"] is True
        assert validate_mini_stl_filename("GD_RWK_SpaceMarine_32mm.stl")["passed"] is False
        assert validate_grimdad_title("Objective Critters 32mm Supportless | GrimDad", tier="T")["passed"] is True
        assert validate_grimdad_title("A" * 52 + " | GrimDad")["passed"] is False
        assert validate_grimdad_tags(tags_t)["passed"] is True
        assert validate_grimdad_tags(tags_t[:9])["passed"] is False

    def test_audit_rules_v2_dropin_plugin_hook(self, tmp_path: Path) -> None:
        pkg = tmp_path / "MW_511_Lantern_Warden_Mini"
        mwr = pkg / "MakerWorld_Ready"
        mwr.mkdir(parents=True)

        clean_3mf = _make_synthetic_3mf(mwr / "GD_LMP_Warden_Captain_32mm_02mm_A1M.3mf")
        prov, tags = _make_valid_tier_d_provenance(pkg)
        (pkg / "provenance.json").write_text(prov.to_json(), encoding="utf-8")

        rep = AuditReportV2(package_path=str(pkg), package_name=pkg.name, platform="MakerWorld")
        run_grimdad_audit_v2_plugin(
            rep,
            pkg,
            mwr,
            all_copy="Lantern Warden Hero Mini 32mm FDM | GrimDad. Original Lamplit Wardens miniature.",
            stls=[pkg / "GD_LMP_Warden_Captain_32mm.stl"],
            parsed_3mfs=[{"file": clean_3mf.name, "path": str(clean_3mf), "objects": [{"name": "GD_LMP_Warden_Captain_32mm"}]}],
            category="mini",
            tags=tags,
        )
        assert rep.verdict == "READY", rep.to_markdown()

        # Now inject a hidden SpaceMarine object inside .3mf -> MUST flip verdict to BLOCKED!
        bad_3mf = _make_synthetic_3mf(
            mwr / "GD_LMP_Bad_32mm.3mf",
            object_name="SpaceMarine_Bolter_Proxy",
        )
        rep_bad = AuditReportV2(package_path=str(pkg), package_name=pkg.name, platform="MakerWorld")
        run_grimdad_audit_v2_plugin(
            rep_bad,
            pkg,
            mwr,
            all_copy="Lantern Warden Hero Mini 32mm FDM | GrimDad.",
            stls=[],
            parsed_3mfs=[{"file": bad_3mf.name, "path": str(bad_3mf), "objects": []}],
            category="mini",
            tags=tags,
        )
        assert rep_bad.verdict == "BLOCKED"
        assert any(f.rule_id == "grimdad_mini_ip_firewall" and f.status == "FAIL" for f in rep_bad.findings)

    def test_docx_and_full_package_directory_scanner(self, tmp_path: Path) -> None:
        import docx as py_docx

        pkg = tmp_path / "MW_512_Bog_Horror"
        mwr = pkg / "MakerWorld_Ready"
        mwr.mkdir(parents=True)
        (pkg / "MODEL_LISTING.md").write_text("# MW_512 Bog Horror Monster Mini 50mm FDM | GrimDad\nOriginal Mirebrood creature.", encoding="utf-8")
        _make_synthetic_3mf(mwr / "GD_MRB_Bog_Horror_50mm_A1M.3mf")

        dx = mwr / "00_MAKERWORLD_UPLOAD_ANSWERS.docx"
        d_clean = py_docx.Document()
        d_clean.add_paragraph("Bog Horror Monster Mini 50mm FDM | GrimDad")
        tbl = d_clean.add_table(rows=2, cols=2)
        tbl.cell(0, 0).text = "Filament"
        tbl.cell(0, 1).text = "Bambu PLA Matte Ash Grey 24g"
        tbl.cell(1, 0).text = "Hardware"
        tbl.cell(1, 1).text = "NONE"
        d_clean.save(str(dx))

        assert scan_docx_for_ip(dx)["passed"] is True
        res_pkg = scan_package_directory_for_ip(pkg)
        assert res_pkg["passed"] is True
        assert res_pkg["block_count"] == 0

        # Now poison a DOCX table cell with a hidden MORK BORG / GW token -> MUST BLOCK!
        d_clean.tables[0].cell(1, 1).text = "Compatible with MORK BORG and War_hammer 40-k"
        d_clean.save(str(dx))
        assert scan_docx_for_ip(dx)["passed"] is False
        res_pkg_bad = scan_package_directory_for_ip(pkg)
        assert res_pkg_bad["passed"] is False
        assert res_pkg_bad["block_count"] >= 2

    def test_cli_entrypoints_smoke(self, tmp_path: Path) -> None:
        from .grimdad_ip_firewall import _cli as ip_cli
        from .grimdad_maker_mark import _cli as mark_cli

        assert mark_cli(["survival", "--width", "32.0", "--nozzle", "0.4"]) == 0
        assert mark_cli(["solve-base", "--diameter", "32.0", "--nozzle", "0.2", "--magnet", "6.2"]) == 0
        assert ip_cli(["scan-text", "Lantern Warden Hero Mini 32mm FDM | GrimDad"]) == 0
        assert ip_cli(["scan-text", "Space Marine War_hammer 40-k"]) == 1
